// 配乐合成库：乐器、混音、响度归一（ITU-R BS.1770，-14 LUFS）、限幅、写 WAV。
// 每条片子在 films/<片名>/music.mjs 里写编曲，调用这里的乐器；全部用带种子的随机数，结果可复现。
import { readFileSync, writeFileSync } from 'node:fs';

export function readTimeline(filmPath) {
  const html = readFileSync(filmPath, 'utf8');
  return JSON.parse(html.match(/<script id="timeline" type="application\/json">([\s\S]*?)<\/script>/)[1]);
}
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const sm = u => u * u * (3 - 2 * u);
export const eio = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
export const mtof = m => 440 * Math.pow(2, (m - 69) / 12);
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export class SVF { // Zavalishin TPT 状态变量滤波器
  constructor(sr = 48000) { this.a = 0; this.b = 0; this.sr = sr; }
  run(x, fc, q) {
    const SR = this.sr;
    const g = Math.tan((Math.PI * Math.min(fc, SR * 0.45)) / SR), k = 1 / q;
    const a1 = 1 / (1 + g * (g + k)), a2 = g * a1, a3 = g * a2;
    const v3 = x - this.b, v1 = a1 * this.a + a2 * v3, v2 = this.b + a2 * this.a + a3 * v3;
    this.a = 2 * v1 - this.a; this.b = 2 * v2 - this.b;
    return { lp: v2, bp: v1, hp: x - k * v1 - v2 };
  }
}
function polyblep(t, dt) {
  if (t < dt) { t /= dt; return t + t - t * t - 1; }
  if (t > 1 - dt) { t = (t - 1) / dt; return t * t + t + t + 1; }
  return 0;
}
const panLR = p => [Math.cos(((p + 1) * Math.PI) / 4), Math.sin(((p + 1) * Math.PI) / 4)];

export function createSynth({ duration, sr = 48000, seed = 2026 }) {
  const SR = sr, DUR = duration, N = Math.ceil(SR * DUR);
  const R = rng(seed);
  const bus = () => ({ L: new Float32Array(N), R: new Float32Array(N) });
  const PAD = bus(), KEYS = bus(), BASS = bus(), DRUM = bus(), FX = bus(), SHIM = bus();

  /* ───── 乐器 ───── */
  function padNote(t0, t1, midi, amp, attack, release, pan) {
    const f = mtof(midi);
    const n0 = Math.max(0, Math.floor(t0 * SR)), n1 = Math.min(N, Math.floor((t1 + release) * SR));
    [-7, 0, 7].forEach((cents, vi) => {
      const dt = (f * Math.pow(2, cents / 1200)) / SR;
      let ph = R();
      const [gl, gr] = panLR(clamp(pan + (vi - 1) * 0.3, -1, 1));
      for (let i = n0; i < n1; i++) {
        const t = i / SR;
        const e = sm(clamp((t - t0) / attack)) * (t > t1 ? sm(clamp(1 - (t - t1) / release)) : 1);
        const s = ((2 * ph - 1 - polyblep(ph, dt)) * amp * e) / 3;
        PAD.L[i] += s * gl; PAD.R[i] += s * gr;
        ph += dt; if (ph >= 1) ph -= 1;
      }
    });
  }
  function key(t0, midi, vel, pan = 0, dur = 3.5) { // 毛毡钢琴
    const f0 = mtof(midi), n0 = Math.floor(t0 * SR), n1 = Math.min(N, n0 + Math.floor(dur * SR));
    const amps = [1, 0.42, 0.2, 0.11, 0.06, 0.035, 0.02];
    const parts = [];
    for (let k = 1; k <= 7; k++) {
      const fk = f0 * k * Math.sqrt(1 + 0.00035 * k * k);
      if (fk > 8000) break;
      parts.push({ w: (2 * Math.PI * fk) / SR, a: amps[k - 1], tau: (2.4 / Math.pow(k, 0.85)) * (1 - clamp((midi - 60) / 70, 0, 0.5)) });
    }
    const [gl, gr] = panLR(pan);
    for (let i = n0; i < n1; i++) {
      const j = i - n0, t = j / SR;
      let s = 0;
      for (const p of parts) s += p.a * Math.sin(p.w * j) * Math.exp(-t / p.tau);
      s *= vel * (1 - Math.exp(-t / 0.006)) * Math.min(1, (n1 - i) / (0.08 * SR));
      KEYS.L[i] += s * gl; KEYS.R[i] += s * gr;
    }
  }
  function pluck(t0, midi, vel, pan = 0, dur = 3.0, bright = 0.5) { // 弹拨（Karplus-Strong，近似筝、琵琶的拨弦）
    const f = mtof(midi), n0 = Math.floor(t0 * SR), n1 = Math.min(N, n0 + Math.floor(dur * SR));
    const len = Math.max(2, Math.round(SR / f)), buf = new Float32Array(len), r = rng(Math.floor(t0 * 1000) + midi);
    let lp = 0;
    for (let i = 0; i < len; i++) { const x = r() * 2 - 1; lp += (x - lp) * (0.25 + 0.6 * bright); buf[i] = lp; }
    { // 初始噪声去直流、按有效值归一并软削峰，避免拨弦的瞬时尖峰顶到限幅器
      let m = 0; for (const v of buf) m += v; m /= len;
      let e = 0; for (let i = 0; i < len; i++) { buf[i] -= m; e += buf[i] * buf[i]; }
      const k = 0.35 / Math.sqrt(e / len + 1e-12);
      for (let i = 0; i < len; i++) buf[i] = Math.tanh(buf[i] * k * 1.4) / 1.4;
    }
    const [gl, gr] = panLR(pan);
    const decay = 0.996 - 0.0015 * clamp((midi - 60) / 24, 0, 1);
    let idx = 0, prev = 0;
    for (let i = n0; i < n1; i++) {
      const cur = buf[idx];
      const nxt = decay * 0.5 * (cur + prev);
      prev = cur; buf[idx] = nxt;
      if (++idx >= len) idx = 0;
      const t = (i - n0) / SR;
      const s = cur * vel * 0.6 * Math.min(1, (n1 - i) / (0.05 * SR)) * (1 - Math.exp(-t / 0.004)) * (1 + 0.15 * Math.sin(2 * Math.PI * 5.5 * t) * clamp((t - 0.25) / 0.4));
      KEYS.L[i] += s * gl; KEYS.R[i] += s * gr;
    }
  }
  function bass(t0, t1, midi, amp) {
    const w = (2 * Math.PI * mtof(midi)) / SR;
    const n0 = Math.floor(t0 * SR), n1 = Math.min(N, Math.floor((t1 + 0.35) * SR));
    for (let i = n0; i < n1; i++) {
      const t = i / SR, x = w * (i - n0);
      const e = sm(clamp((t - t0) / 0.05)) * (t > t1 ? sm(clamp(1 - (t - t1) / 0.35)) : 1) * (0.7 + 0.3 * Math.exp(-(t - t0) / 0.7));
      const s = (Math.sin(x) + 0.3 * Math.sin(2 * x) + 0.1 * Math.sin(3 * x)) * amp * e;
      BASS.L[i] += s; BASS.R[i] += s;
    }
  }
  function kick(t0, amp) {
    const n0 = Math.floor(t0 * SR), len = Math.floor(0.5 * SR);
    let ph = 0;
    for (let i = 0; i < len && n0 + i < N; i++) {
      const t = i / SR;
      ph += (2 * Math.PI * (46 + 70 * Math.exp(-t / 0.035))) / SR;
      const s = Math.sin(ph) * Math.exp(-t / 0.25) * amp * (1 - Math.exp(-t / 0.002));
      DRUM.L[n0 + i] += s; DRUM.R[n0 + i] += s;
    }
  }
  function taiko(t0, amp, pan = 0) { // 大鼓：低频衰减加鼓皮噪声
    const n0 = Math.floor(t0 * SR), len = Math.floor(1.2 * SR), r = rng(Math.floor(t0 * 7919));
    let ph = 0, lp = 0;
    const [gl, gr] = panLR(pan);
    for (let i = 0; i < len && n0 + i < N; i++) {
      const t = i / SR;
      ph += (2 * Math.PI * (52 + 60 * Math.exp(-t / 0.06))) / SR;
      lp += (r() * 2 - 1 - lp) * 0.08;
      const s = (Math.sin(ph) * Math.exp(-t / 0.45) + 0.9 * lp * Math.exp(-t / 0.05)) * amp * (1 - Math.exp(-t / 0.0015));
      DRUM.L[n0 + i] += s * gl; DRUM.R[n0 + i] += s * gr;
    }
  }
  function boom(t0, amp) {
    const n0 = Math.floor(t0 * SR), len = Math.floor(5.5 * SR), r = rng(Math.floor(t0 * 1000));
    let p1 = 0, p2 = 0, lp = 0;
    for (let i = 0; i < len && n0 + i < N; i++) {
      const t = i / SR;
      p1 += (2 * Math.PI * (30 + 42 * Math.exp(-t / 0.5))) / SR;
      p2 += (2 * Math.PI * (45 + 60 * Math.exp(-t / 0.35))) / SR;
      lp += (r() * 2 - 1 - lp) * 0.02;
      const s = (Math.sin(p1) * Math.exp(-t / 1.9) + 0.5 * Math.sin(p2) * Math.exp(-t / 0.9) + 1.8 * lp * Math.exp(-t / 0.45)) * amp * (1 - Math.exp(-t / 0.004));
      FX.L[n0 + i] += s; FX.R[n0 + i] += s;
    }
  }
  function shimmer(t0, amp, notes) {
    const r = rng(Math.floor(t0 * 977));
    for (let k = 0; k < 14; k++) {
      const midi = notes[k % notes.length] + 24 + 12 * Math.floor(r() * 2);
      const w = (2 * Math.PI * mtof(midi)) / SR, start = t0 + r() * 0.6, tau = 2.5 + r() * 3;
      const n0 = Math.floor(start * SR), len = Math.floor(tau * 3 * SR), [gl, gr] = panLR(r() * 2 - 1);
      const a = (amp * (0.4 + 0.6 * r())) / 8;
      for (let i = 0; i < len && n0 + i < N; i++) {
        const t = i / SR;
        const s = Math.sin(w * i + 0.25 * Math.sin(2 * Math.PI * 4.5 * t)) * a * Math.exp(-t / tau) * (1 - Math.exp(-t / 0.08));
        SHIM.L[n0 + i] += s * gl; SHIM.R[n0 + i] += s * gr;
      }
    }
  }
  function riser(t0, t1, amp) {
    const n0 = Math.floor(t0 * SR), n1 = Math.min(N, Math.floor(t1 * SR)), r = rng(Math.floor(t0 * 331));
    const fL = new SVF(SR), fR = new SVF(SR);
    for (let i = n0; i < n1; i++) {
      const u = (i - n0) / (n1 - n0), fc = 250 * Math.pow(6000 / 250, u), a = amp * Math.pow(u, 2.2);
      FX.L[i] += fL.run(r() * 2 - 1, fc, 2.2).bp * a;
      FX.R[i] += fR.run(r() * 2 - 1, fc, 2.2).bp * a;
    }
  }
  function swish(t0, dur, amp) { // 折纸、翻页一类的沙沙声
    const n0 = Math.floor(t0 * SR), n = Math.floor(dur * SR), r = rng(Math.floor(t0 * 71));
    const fL = new SVF(SR), fR = new SVF(SR);
    for (let i = 0; i < n && n0 + i < N; i++) {
      const u = i / n, e = Math.pow(Math.sin(Math.PI * Math.pow(u, 0.7)), 2), fc = 1800 + 2600 * u;
      FX.L[n0 + i] += fL.run(r() * 2 - 1, fc, 0.9).bp * e * amp;
      FX.R[n0 + i] += fR.run(r() * 2 - 1, fc, 0.9).bp * e * amp;
    }
  }
  function tick(t0, amp, f1 = 2100, f2 = 3300) {
    const n0 = Math.floor(t0 * SR), len = Math.floor(0.06 * SR);
    for (let i = 0; i < len && n0 + i < N; i++) {
      const t = i / SR;
      const s = (0.6 * Math.sin(2 * Math.PI * f1 * t) + 0.3 * Math.sin(2 * Math.PI * f2 * t)) * Math.exp(-t / 0.012) * amp;
      FX.L[n0 + i] += s; FX.R[n0 + i] += s;
    }
  }
  function ping(t0, midi, amp, pan = 0, tau = 0.9) { // 清脆的“叮”：探测器亮起、数据点出现
    const w = (2 * Math.PI * mtof(midi)) / SR, n0 = Math.floor(t0 * SR), len = Math.floor(tau * 4 * SR), [gl, gr] = panLR(pan);
    for (let i = 0; i < len && n0 + i < N; i++) {
      const t = i / SR;
      const s = (Math.sin(w * i) + 0.25 * Math.sin(2.01 * w * i) * Math.exp(-t / (tau * 0.3))) * amp * Math.exp(-t / tau) * (1 - Math.exp(-t / 0.003));
      SHIM.L[n0 + i] += s * gl; SHIM.R[n0 + i] += s * gr;
    }
  }
  function crackle(t0, t1, amp) { // 火：低沉的燃烧声加噼啪声
    const n0 = Math.floor(t0 * SR), n1 = Math.min(N, Math.floor(t1 * SR)), r = rng(Math.floor(t0 * 523));
    const fL = new SVF(SR), fR = new SVF(SR), cL = new SVF(SR), cR = new SVF(SR);
    let popL = 0, popR = 0;
    for (let i = n0; i < n1; i++) {
      const u = (i - n0) / Math.max(1, n1 - n0), env = sm(clamp(u / 0.15)) * sm(clamp((1 - u) / 0.25));
      const roarL = fL.run(r() * 2 - 1, 380, 0.6).lp, roarR = fR.run(r() * 2 - 1, 380, 0.6).lp;
      if (r() < 0.0009) popL = 0.9 + r() * 0.6;
      if (r() < 0.0009) popR = 0.9 + r() * 0.6;
      popL *= 0.985; popR *= 0.985;
      const cl = cL.run((r() * 2 - 1) * popL, 3200, 1.4).bp, cr = cR.run((r() * 2 - 1) * popR, 3200, 1.4).bp;
      FX.L[i] += (roarL * 2.2 + cl) * amp * env;
      FX.R[i] += (roarR * 2.2 + cr) * amp * env;
    }
  }

  /* ───── 混音与母带 ───── */
  const rms = (b, thr = 1e-4) => { let s = 0, n = 0; for (const c of ['L', 'R']) for (const x of b[c]) if (Math.abs(x) > thr) { s += x * x; n++; } return Math.sqrt(s / Math.max(1, n)); };
  const scaleBus = (b, k) => { for (const c of ['L', 'R']) for (let i = 0; i < N; i++) b[c][i] *= k; };
  function freeverb(inL, inR, room = 0.84, damp = 0.35) {
    const sc = SR / 44100, fb = room * 0.28 + 0.7, d1 = damp * 0.4, d2 = 1 - d1;
    const combT = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617], apT = [556, 441, 341, 225];
    const mono = new Float32Array(N);
    for (let i = 0; i < N; i++) mono[i] = (inL[i] + inR[i]) * 0.5;
    const proc = off => {
      const combs = combT.map(t => ({ b: new Float32Array(Math.round((t + off) * sc)), i: 0, s: 0 }));
      const aps = apT.map(t => ({ b: new Float32Array(Math.round((t + off) * sc)), i: 0 }));
      const out = new Float32Array(N);
      for (let n = 0; n < N; n++) {
        const x = mono[n] * 0.015;
        let s = 0;
        for (const c of combs) { const y = c.b[c.i]; c.s = y * d2 + c.s * d1; c.b[c.i] = x + c.s * fb; if (++c.i >= c.b.length) c.i = 0; s += y; }
        for (const a of aps) { const bv = a.b[a.i]; const y = bv - s; a.b[a.i] = s + bv * 0.5; if (++a.i >= a.b.length) a.i = 0; s = y; }
        out[n] = s;
      }
      return out;
    };
    return { L: proc(0), R: proc(23) };
  }
  function biquad(x, b0, b1, b2, a1, a2) {
    const y = new Float64Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
    for (let i = 0; i < x.length; i++) { const v = b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; }
    return y;
  }
  function lufs(L, Rr) {
    const kw = x => biquad(biquad(x, 1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585), 1.0, -2.0, 1.0, -1.99004745483398, 0.99007225036621);
    const kl = kw(L), kr = kw(Rr), blk = Math.round(0.4 * SR), hop = Math.round(0.1 * SR), z = [];
    for (let s = 0; s + blk <= L.length; s += hop) {
      let a = 0, b = 0;
      for (let i = s; i < s + blk; i++) { a += kl[i] * kl[i]; b += kr[i] * kr[i]; }
      z.push((a + b) / blk);
    }
    const loud = v => -0.691 + 10 * Math.log10(v);
    const abs = z.filter(v => loud(v) > -70);
    const rel = loud(abs.reduce((p, q) => p + q, 0) / abs.length) - 10;
    const gated = abs.filter(v => loud(v) > rel);
    return loud(gated.reduce((p, q) => p + q, 0) / gated.length);
  }
  // cutoffAt：pad 低通截止频率随时间变化；targets：各乐器组的有效响度
  function mixdown({ outPath, cutoffAt = () => 2000, targets = { PAD: 0.1, KEYS: 0.075, BASS: 0.07, DRUM: 0.05, SHIM: 0.03 },
    fxPeak = 0.45, sends = { PAD: 0.35, KEYS: 0.45, SHIM: 0.9, FX: 0.22, BASS: 0.04, DRUM: 0.06 }, wetRatio = 0.38, fadeOut = 3.5, lufsTarget = -14, extra = {} }) {
    for (const c of ['L', 'R']) {
      const f = new SVF(SR);
      let fc = 1000;
      for (let i = 0; i < N; i++) { if (i % 64 === 0) fc = cutoffAt(i / SR); PAD[c][i] = f.run(PAD[c][i], fc, 0.7).lp; }
    }
    const buses = { PAD, KEYS, BASS, DRUM, SHIM };
    for (const [name, b] of Object.entries(buses)) { const r = rms(b); if (r > 0 && targets[name]) scaleBus(b, targets[name] / r); }
    let peakFx = 0; for (const c of ['L', 'R']) for (const x of FX[c]) peakFx = Math.max(peakFx, Math.abs(x));
    if (peakFx > 0) scaleBus(FX, fxPeak / peakFx);
    if (extra.debug) { // 各组峰值与有效值，用来找是谁顶到了限幅器
      for (const [name, b] of Object.entries({ PAD, KEYS, BASS, DRUM, SHIM, FX })) {
        let pk = 0; for (const c of ['L', 'R']) for (const x of b[c]) pk = Math.max(pk, Math.abs(x));
        console.log(name.padEnd(5), 'peak', pk.toFixed(3), 'rms', rms(b).toFixed(4), 'crest', (pk / Math.max(1e-9, rms(b))).toFixed(1));
      }
    }
    const SEND = bus();
    const all = { PAD, KEYS, SHIM, FX, BASS, DRUM };
    const sendAmt = Object.entries(sends).map(([k, v]) => [all[k], v]);
    for (const c of ['L', 'R']) for (let i = 0; i < N; i++) { let s = 0; for (const [b, k] of sendAmt) s += b[c][i] * k; SEND[c][i] = s; }
    const WET = freeverb(SEND.L, SEND.R);
    const DRY = bus();
    for (const c of ['L', 'R']) for (let i = 0; i < N; i++) DRY[c][i] = PAD[c][i] + KEYS[c][i] + BASS[c][i] + DRUM[c][i] + FX[c][i] + SHIM[c][i] * 0.6;
    const wetGain = (wetRatio * rms(DRY)) / Math.max(1e-9, rms(WET));
    const OUT = bus();
    for (const c of ['L', 'R']) {
      const hp = new SVF(SR);
      for (let i = 0; i < N; i++) {
        const t = i / SR;
        let x = DRY[c][i] + WET[c][i] * wetGain;
        x = hp.run(x, 28, 0.7).hp;
        x *= sm(clamp(t / 0.3)) * sm(clamp((DUR - t) / fadeOut));
        OUT[c][i] = x;
      }
    }
    const before = lufs(OUT.L, OUT.R);
    const gain = Math.pow(10, (lufsTarget - before) / 20);
    const ceil = Math.pow(10, -1.5 / 20), look = Math.round(0.005 * SR), relK = Math.exp(-1 / (0.08 * SR));
    const peakAhead = new Float32Array(N);
    for (let i = N - 1, dq = []; i >= 0; i--) {
      const v = Math.max(Math.abs(OUT.L[i]), Math.abs(OUT.R[i])) * gain;
      while (dq.length && dq[dq.length - 1][0] <= v) dq.pop();
      dq.push([v, i]);
      while (dq[0][1] > i + look) dq.shift();
      peakAhead[i] = dq[0][0];
    }
    let g = 1, reduced = 0;
    for (let i = 0; i < N; i++) {
      const want = peakAhead[i] > ceil ? ceil / peakAhead[i] : 1;
      g = want < g ? want : want + (g - want) * relK;
      if (g < 0.999) reduced++;
      OUT.L[i] *= gain * g; OUT.R[i] *= gain * g;
    }
    const after = lufs(OUT.L, OUT.R);
    let peak = 0; for (const c of ['L', 'R']) for (const x of OUT[c]) peak = Math.max(peak, Math.abs(x));
    const buf = Buffer.alloc(44 + N * 4);
    buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVE', 8); buf.write('fmt ', 12);
    buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24);
    buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
    const dr = rng(99);
    for (let i = 0; i < N; i++) {
      for (const [c, off] of [['L', 0], ['R', 2]]) {
        const v = Math.round(clamp(OUT[c][i] * 32767 + (dr() - dr()), -32768, 32767));
        buf.writeInt16LE(v, 44 + i * 4 + off);
      }
    }
    writeFileSync(outPath, buf);
    const stats = { out: outPath, seconds: DUR, lufsBefore: +before.toFixed(2), lufs: +after.toFixed(2), samplePeakDb: +(20 * Math.log10(peak)).toFixed(2), limitedPct: +((100 * reduced) / N).toFixed(2), ...extra };
    console.log(JSON.stringify(stats, null, 1));
    return stats;
  }

  return { SR, N, DUR, R, padNote, key, pluck, bass, kick, taiko, boom, shimmer, riser, swish, tick, ping, crackle, mixdown };
}
