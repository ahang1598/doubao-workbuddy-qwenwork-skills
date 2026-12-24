// 声音：旁白合成（三种来源，见下）、读写 WAV、旁白和配乐混音（配乐给人声让路）、按帧算口型包络。
// 旁白来源按顺序选（也可以用环境变量 C2V_TTS 指定 say / cmd / none）：
//   say  —— macOS 自带的 say（本机打样用）；
//   cmd  —— 环境变量 C2V_TTS_CMD 指向的一个可执行程序：参数是 <输出 wav 路径> <声音> <语速>，文字从标准输入给（不经过 shell，接云端配音用）；
//   none —— 没有配音：按字数估时长，返回静音的一句（file 为 null），片子靠字幕承载旁白，节拍和动画照样按时长排。
// 缓存放在用户缓存目录，不写 skill 目录。
import { execFileSync, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { homedir, platform, tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CACHE = path.join(process.env.XDG_CACHE_HOME || (existsSync(homedir()) ? path.join(homedir(), '.cache') : tmpdir()), 'code2video', 'tts');

// macOS 声音名要写全称：Flo、Eddy 这类名字同时有中文和英文版本，写短名会选错
export const VOICES = {
  tingting: 'Tingting', flo: 'Flo (中文（中国大陆）)', eddy: 'Eddy (中文（中国大陆）)', reed: 'Reed (中文（中国大陆）)',
  grandma: 'Grandma (中文（中国大陆）)', grandpa: 'Grandpa (中文（中国大陆）)', sandy: 'Sandy (中文（中国大陆）)', shelley: 'Shelley (中文（中国大陆）)',
  rocko: 'Rocko (中文（中国大陆）)', samantha: 'Samantha',
};

let ENGINE;
export function ttsEngine() {
  if (ENGINE) return ENGINE;
  const want = process.env.C2V_TTS;
  if (want === 'none' || want === 'say' || want === 'cmd') return (ENGINE = want);
  if (process.env.C2V_TTS_CMD && existsSync(process.env.C2V_TTS_CMD)) return (ENGINE = 'cmd');
  if (platform() === 'darwin' && spawnSync('which', ['say']).status === 0) return (ENGINE = 'say');
  return (ENGINE = 'none');
}

export function readWav(file) {
  const b = readFileSync(file);
  if (b.toString('ascii', 0, 4) !== 'RIFF') throw new Error('不是 WAV：' + file);
  let p = 12, fmt, data;
  while (p < b.length) {
    const id = b.toString('ascii', p, p + 4), size = b.readUInt32LE(p + 4);
    if (id === 'fmt ') fmt = { ch: b.readUInt16LE(p + 10), sr: b.readUInt32LE(p + 12), bits: b.readUInt16LE(p + 22) };
    if (id === 'data') data = b.subarray(p + 8, p + 8 + size);
    p += 8 + size + (size & 1);
  }
  if (!fmt || !data || fmt.bits !== 16) throw new Error('只支持 16 位 PCM：' + file);
  const n = data.length / 2 / fmt.ch, chs = Array.from({ length: fmt.ch }, () => new Float32Array(n));
  for (let i = 0; i < n; i++) for (let c = 0; c < fmt.ch; c++) chs[c][i] = data.readInt16LE((i * fmt.ch + c) * 2) / 32768;
  return { sr: fmt.sr, chs };
}

export function writeWav(file, sr, L, R = L) {
  const n = L.length, b = Buffer.alloc(44 + n * 4);
  b.write('RIFF', 0); b.writeUInt32LE(36 + n * 4, 4); b.write('WAVE', 8); b.write('fmt ', 12);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) {
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i])) * 32767), 44 + i * 4);
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i])) * 32767), 46 + i * 4);
  }
  writeFileSync(file, b);
}

// 没有配音时估一句话的时长：中文约每字 0.24 秒，标点停顿另算
const estimate = (text, rate) => { const han = (text.match(/[一-鿿]/g) || []).length, other = text.replace(/[一-鿿\s]/g, '').length, pause = (text.match(/[，。！？；、,.!?;]/g) || []).length; return (han * 0.24 + other * 0.08 + pause * 0.12) * 160 / rate + 0.2; };

// 现成的音频文件（平台配音生成的 wav / mp3 / m4a）：不是 16 位 WAV 就用 ffmpeg 转成 24 kHz 单声道放进缓存
export function asWav(given) {
  if (!existsSync(given)) throw new Error('找不到配音文件：' + given);
  try { readWav(given); return given; } catch { /* 往下转码 */ }
  mkdirSync(CACHE, { recursive: true });
  const out = path.join(CACHE, createHash('sha1').update(`conv|${given}|${statSync(given).size}`).digest('hex').slice(0, 16) + '.wav');
  if (!existsSync(out)) {
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', given, '-ac', '1', '-ar', '24000', '-c:a', 'pcm_s16le', out]);
    if (r.status !== 0) throw new Error(`配音文件转不成 WAV（要 ffmpeg）：${given}`);
  }
  return out;
}

// 平台配音每段开头会自动拼一句“内容由豆包 AI 生成”（AI 生成内容的语音标识）。片子按幕配音，每段都带，成片里就反复出现，
// 还会把按字数估的句界整体推错。全片的 AI 标识改在画面上写“本片由 AI 合成”（tools/encode.mjs），片尾说明照留；语音里的认出来跳过。
// 它是同一段录好的音：0.335 秒静音 + 1.91 秒人声，2.245 秒处开始停顿。11-03 在豆包工作实测五段（text_to_audio_plus 四种声线、
// audio_to_audio_plus 克隆声线），停顿开始的时刻一模一样（silencedetect 都是 2.24503 秒）。按这个指纹认，不靠猜
const PLATFORM_LABEL = { on: 0.335, len: 1.91, tol: 0.06 };
const spokenN = t => [...String(t).replace(/[\s【】“”"'‘’，。、；：！？,.;:!?（）()《》·—…\-]/g, '')].length;
// 一段：开头是不是平台的语音标识。是就返回正文前的位置（采样数），不是 -1。
// loose：开头的静音可能被剪掉或变长（转过格式、自己处理过），只看那段人声是不是 1.91 秒、后面跟着停顿
export function aiLabelCut(x, sr, { loose = false } = {}) {
  if (process.env.C2V_KEEP_AI_LABEL === '1') return -1;
  const L = PLATFORM_LABEL, hop = Math.round(sr * 0.01), thr = 0.0126, n = Math.min(Math.floor(x.length / hop), 400), rms = [];   // 10 毫秒一帧，-38 dB 算静音（和实测一样）；只看开头 4 秒
  for (let f = 0; f < n; f++) { let s = 0; for (let j = f * hop; j < (f + 1) * hop; j++) s += x[j] * x[j]; rms.push(Math.sqrt(s / hop)); }
  const on = rms.findIndex(r => r > thr);
  if (on < 0 || (loose ? on * 0.01 > 0.6 : Math.abs(on * 0.01 - L.on) > L.tol)) return -1;
  let s0 = -1, f = on;
  for (; f < n; f++) { if (rms[f] <= thr) { if (s0 < 0) s0 = f; } else { if (s0 >= 0 && f - s0 >= 10) break; s0 = -1; } }   // 第一个 ≥0.1 秒的停顿
  if (s0 < 0 || f >= n || Math.abs((s0 - on) * 0.01 - L.len) > L.tol) return -1;
  let v = 0; for (let k = on; k < s0; k++) if (rms[k] > thr) v++;
  return v >= 0.8 * (s0 - on) ? Math.max(s0, f - 8) * hop : -1;   // 标识是连着说的；切在正文前 80 毫秒，正文开头的轻音不碰
}
// 几段一起认，返回每段要跳过的秒数（没有 -1）。clips：[{ x, sr, text }]。
// expect：已知是平台配音（todo.json 一项一项配的）：指纹对上就去，开头静音变了的也算。
// 不 expect（登记进来的也可能是老师自己录的）：要么指纹完全对上，要么六成以上的段都对上（宽松的也算）。
// 平台哪天换了标识、指纹全对不上时：三段以上开头都有一段一样长的话，各段第一小句却长短不一，就当成新的标识
export function aiLabelCuts(clips, { expect = false } = {}) {
  if (process.env.C2V_KEEP_AI_LABEL === '1') return clips.map(() => -1);
  const exact = clips.map(c => aiLabelCut(c.x, c.sr)), loose = clips.map((c, i) => exact[i] >= 0 ? exact[i] : aiLabelCut(c.x, c.sr, { loose: true }));
  const N = clips.length, hit = loose.filter(k => k >= 0).length, sec = (k, i) => k >= 0 ? k / clips[i].sr : -1;
  if (hit) return (expect || hit >= Math.max(2, Math.ceil(N * 0.6)) ? loose : exact).map(sec);
  if (N < 3) return clips.map(() => -1);
  const first = clips.map(c => {   // 每段开口后第一个 ≥0.16 秒的停顿：离开口几秒、停顿后从哪接着说
    const hop = Math.round(c.sr * 0.02), rms = [];
    for (let i = 0; i + hop <= c.x.length && rms.length < 250; i += hop) { let s = 0; for (let j = i; j < i + hop; j++) s += c.x[j] * c.x[j]; rms.push(Math.sqrt(s / hop)); }
    const on = rms.findIndex(r => r > 0.0126); if (on < 0) return null;
    let s0 = -1; for (let f = on; f < rms.length; f++) { if (rms[f] <= 0.0126) { if (s0 < 0) s0 = f; } else { if (s0 >= 0 && f - s0 >= 8) return { t: (s0 - on) * 0.02, e: Math.max(s0, f - 4) * hop / c.sr }; s0 = -1; } }
    return null;
  });
  const ts = first.filter(Boolean).map(g => g.t).sort((a, b) => a - b), mid = ts[Math.floor(ts.length / 2)];
  const same = first.map(g => g && g.t >= 0.8 && g.t <= 3.6 && Math.abs(g.t - mid) <= 0.05), c1 = clips.filter((c, i) => same[i]).map(c => spokenN(String(c.text).split(/[，。！？；：、,.!?;:]/)[0]));
  return same.filter(Boolean).length >= Math.ceil(N * 0.8) && Math.max(...c1) >= 1.3 * Math.min(...c1) ? first.map((g, i) => same[i] ? g.e : -1) : clips.map(() => -1);
}

// 比波形认标识（11-04 加，先于上面的指纹）。11-04 豆包工作的鸡兔同笼：5 段平台录音有 2 段标识后面紧接正文、没有停顿，指纹对不上；
// 模型又按“标识在末尾”手工重切，成片念了 3 次标识，check 只看时长没查出来。标识每次是同一段录音（成片里三处互相比对相关度 0.80–0.98，
// 不同句子 0.2 左右），所以拿录音样本 engine/assets/ai-label.wav（16 kHz 单声道 1.88 秒，从那部成片里三处对齐平均取出）滑着比：
// 不看后面有没有停顿，开头、末尾、中间都找得到。降到 8 kHz 用 FFT 算归一化互相关，相关 ≥ 0.6 算一处
const LABEL_WAV = path.join(path.dirname(fileURLToPath(import.meta.url)), 'assets', 'ai-label.wav');
const R8 = 8000, LABEL_TAIL = 0.07;   // 样本从开口前 0.02 秒取到开口后 1.86 秒，标识人声还剩约 0.07 秒的尾音
function down8k(x, sr) {   // 先两遍滑动平均挡一下混叠，再线性插值到 8 kHz
  const k = Math.max(1, Math.round(sr / R8)); let y = x;
  if (k > 1) for (let pass = 0; pass < 2; pass++) { const z = new Float32Array(y.length); let s = 0; for (let i = 0; i < y.length; i++) { s += y[i]; if (i >= k) s -= y[i - k]; z[i] = s / Math.min(i + 1, k); } y = z; }
  return resample(y, sr, R8);
}
function fft(re, im, inv = false) {   // 原地复数 FFT，长度是 2 的幂
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } }
  for (let len = 2; len <= n; len <<= 1) {
    const a = (inv ? 2 : -2) * Math.PI / len, wr = Math.cos(a), wi = Math.sin(a);
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let j = 0; j < len / 2; j++) {
        const p = i + j, q = p + len / 2, tr = re[q] * cr - im[q] * ci, ti = re[q] * ci + im[q] * cr;
        re[q] = re[p] - tr; im[q] = im[p] - ti; re[p] += tr; im[p] += ti;
        const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
  if (inv) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
}
// t 在 x 里每个位置的归一化互相关（-1…1），长 x.length - t.length + 1；t 太安静或 x 太短返回空
function ncc(x, t) {
  const N = x.length, M = t.length; if (M < 16 || N < M) return new Float32Array(0);
  let mt = 0; for (let i = 0; i < M; i++) mt += t[i]; mt /= M;
  let nt = 0; for (let i = 0; i < M; i++) nt += (t[i] - mt) ** 2; nt = Math.sqrt(nt); if (nt < 1e-6) return new Float32Array(0);
  let n = 1; while (n < N + M) n <<= 1;
  const xr = new Float64Array(n), xi = new Float64Array(n), tr = new Float64Array(n), ti = new Float64Array(n);
  for (let i = 0; i < N; i++) xr[i] = x[i];
  for (let i = 0; i < M; i++) tr[i] = t[M - 1 - i] - mt;   // 反过来做卷积就是互相关
  fft(xr, xi); fft(tr, ti);
  for (let i = 0; i < n; i++) { const a = xr[i] * tr[i] - xi[i] * ti[i], b = xr[i] * ti[i] + xi[i] * tr[i]; xr[i] = a; xi[i] = b; }
  fft(xr, xi, true);
  const S = new Float64Array(N + 1), Q = new Float64Array(N + 1);
  for (let i = 0; i < N; i++) { S[i + 1] = S[i] + x[i]; Q[i + 1] = Q[i] + x[i] * x[i]; }
  const r = new Float32Array(N - M + 1);
  for (let k = 0; k <= N - M; k++) { const s = S[k + M] - S[k], v = Q[k + M] - Q[k] - s * s / M; r[k] = v > 1e-9 ? xr[k + M - 1] / (nt * Math.sqrt(v)) : 0; }
  return r;
}
let TPL;
function labelSample() {
  if (TPL === undefined) { try { const { sr, chs } = readWav(LABEL_WAV); TPL = down8k(chs[0], sr); } catch { TPL = null; } }
  return TPL;
}
// 一段录音里的平台标识：[{ a, b, r }]（秒；a 是样本对上的起点，b 是标识说完的时刻），按时间排。没有就空
export function findAiLabels(x, sr, { min = 0.6 } = {}) {
  const t = labelSample();
  if (process.env.C2V_KEEP_AI_LABEL === '1' || !t) return [];
  const r = ncc(down8k(x, sr), t), M = t.length, out = [];
  const used = new Uint8Array(r.length);
  for (;;) {   // 取最高的一处，把它前后一个样本长的位置划掉，再找下一处
    let k = -1, best = min;
    for (let i = 0; i < r.length; i++) if (!used[i] && r[i] >= best) { best = r[i]; k = i; }
    if (k < 0) break;
    out.push({ a: k / R8, b: (k + M) / R8 + LABEL_TAIL, r: +best.toFixed(3) });
    for (let i = Math.max(0, k - M); i < Math.min(r.length, k + M); i++) used[i] = 1;
  }
  return out.sort((p, q) => p.a - q.a);
}
// 去掉录音里的平台标识：连同后面的停顿一起去（停顿留 0.08 秒，正文开头的轻音不碰）；标识后面紧接正文就切在标识说完处。
// 在开头的从 0 切起，在末尾的切到底。返回 { x, spans }，spans 是去掉的几段（秒）
export function stripAiLabels(x, sr) {
  const found = findAiLabels(x, sr); if (!found.length) return { x, spans: [] };
  const hop = Math.round(sr * 0.01), quiet = i => { let s = 0; for (let j = i; j < Math.min(x.length, i + hop); j++) s += x[j] * x[j]; return Math.sqrt(s / hop) <= 0.0126; };
  const spans = found.map(f => {
    let s0 = Math.max(0, Math.round(f.a * sr)), s1 = Math.min(x.length, Math.round(f.b * sr));
    let i = s1 - 5 * hop, q0 = -1;   // 标识说完前后 0.05 秒内开始的停顿：一直跳到下一次开口
    for (; i < Math.min(x.length, s1 + Math.round(0.8 * sr)); i += hop) { if (quiet(i)) { if (q0 < 0) q0 = i; } else if (q0 >= 0) break; else if (i > s1 + 10 * hop) break; }
    if (q0 >= 0 && q0 <= s1 + 10 * hop) s1 = Math.max(s1, i - 8 * hop);
    if (f.a < 1.0) s0 = 0;
    if (x.length - s1 < 0.3 * sr) s1 = x.length;
    return [s0, s1];
  });
  const keep = []; let at = 0;
  for (const [s0, s1] of spans) { if (s0 > at) keep.push(x.subarray(at, s0)); at = Math.max(at, s1); }
  if (at < x.length) keep.push(x.subarray(at));
  const y = new Float32Array(keep.reduce((n, k) => n + k.length, 0)); let o = 0; for (const k of keep) { y.set(k, o); o += k.length; }
  return { x: y, spans: spans.map(([s0, s1], i) => ({ a: +(s0 / sr).toFixed(2), b: +(s1 / sr).toFixed(2), r: found[i].r })) };
}
// 一个配音文件去掉平台标识：去掉后的声音存进缓存，返回新路径；没有标识原样返回
export function labelFree(file) {
  const w = asWav(file), { sr, chs } = readWav(w), st = stripAiLabels(chs[0], sr);
  if (!st.spans.length) return { file: w, spans: [] };
  mkdirSync(CACHE, { recursive: true });
  const out = path.join(CACHE, createHash('sha1').update(`nolabel|${w}|${statSync(w).size}|${statSync(w).mtimeMs}`).digest('hex').slice(0, 16) + '.wav');
  if (!existsSync(out)) writeWav(out, sr, st.x);
  return { file: out, spans: st.spans };
}
// 不同的句子开头是同一段录音：多半是平台标识没去掉（平台哪天换了标识、样本比不上时也查得出）。
// items：[{ x, sr, text }]，x 是这句实际播放的那段。拿每句开口后 1.5 秒，到别的句子开口前后比，相关 ≥ 0.9 算同一段录音（标识在混了配乐的成片里两两比
// 也有 0.94–0.97）；同一句话（同一个文件）不算。只给平台配的录音用：本机 say 合成是确定的，两句开头五六个字一样时波形也一样
export function sameOpenings(items) {
  const W = Math.round(1.5 * R8), h = 80, out = [];
  const segs = items.map(o => {
    const x = down8k(o.x, o.sr);
    for (let i = 0; i + h <= x.length; i += h) {
      let s = 0; for (let j = i; j < i + h; j++) s += x[j] * x[j];
      if (Math.sqrt(s / h) > 0.01) return i + W <= x.length ? { open: x.subarray(i, i + W), near: x.subarray(Math.max(0, i - 0.2 * R8), Math.min(x.length, i + 1.9 * R8)) } : null;
    }
    return null;
  });
  const best = (x, t) => { let r = 0; for (const v of ncc(x, t)) if (v > r) r = v; return r; };
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) {
    if (!segs[i] || !segs[j] || items[i].text === items[j].text) continue;
    const r = Math.max(best(segs[j].near, segs[i].open), best(segs[i].near, segs[j].open));
    if (r >= 0.9) out.push({ i, j, r: +r.toFixed(2) });
  }
  return out;
}

// 一句旁白：返回 { text, file, sr, start, end, len, env, silent }。env 是每帧（1/fps 秒）的响度包络 0–1，用来对口型
// file：现成的配音文件（豆包工作里用平台配音生成的），给了就不合成；skip：开头跳过几秒（平台的 AI 标识语音，aiLabelCuts 认出来的）
export function speak(text, { voice = 'tingting', rate = 160, fps = 30, file: given = null, mute = false, skip = 0 } = {}) {
  const eng = mute ? 'none' : ttsEngine();
  let file;
  if (given) file = asWav(given);
  else {
    if (eng === 'none') { const len = estimate(text, rate); return { text, file: null, sr: 24000, start: 0, end: len, len, env: [], silent: true }; }
    mkdirSync(CACHE, { recursive: true });
    const v = eng === 'say' ? (VOICES[voice] || voice) : voice;
    const key = createHash('sha1').update(`${eng}|${v}|${rate}|${text}`).digest('hex').slice(0, 16);
    file = path.join(CACHE, key + '.wav');
    if (!existsSync(file)) {
      if (eng === 'say') execFileSync('say', ['-v', v, '-r', String(rate), '--file-format=WAVE', '--data-format=LEI16@24000', '-o', file, text]);
      else { const r = spawnSync(process.env.C2V_TTS_CMD, [file, v, String(rate)], { input: text, timeout: 60000 }); if (r.status !== 0 || !existsSync(file)) throw new Error('配音命令失败：' + (r.stderr || '').toString().slice(0, 300)); }
    }
  }
  const { sr, chs } = readWav(file);
  const x = chs[0], dur = x.length / sr;
  // 去掉首尾静音，时长按有声部分算，句间空白才可控
  const thr = 0.01; let a = given && skip > 0 ? Math.min(x.length - 1, Math.round(skip * sr)) : 0, z = x.length - 1;
  while (a < x.length && Math.abs(x[a]) < thr) a++;
  while (z > a && Math.abs(x[z]) < thr) z--;
  const start = Math.max(0, a / sr - 0.02), end = Math.min(dur, z / sr + 0.06);
  const env = [], hop = sr / fps;
  for (let f = 0; f * hop < x.length; f++) {
    let s = 0; const i0 = Math.floor(f * hop), i1 = Math.min(x.length, Math.floor((f + 1) * hop));
    for (let i = i0; i < i1; i++) s += x[i] * x[i];
    env.push(Math.sqrt(s / Math.max(1, i1 - i0)));
  }
  const pk = Math.max(1e-6, ...env);
  return { text, file, sr, start, end, len: end - start, env: env.map(e => +Math.min(1, e / pk * 1.4).toFixed(3)), silent: false };
}

function resample(x, from, to) {
  if (from === to) return x;
  const n = Math.floor(x.length * to / from), y = new Float32Array(n), k = from / to;
  for (let i = 0; i < n; i++) { const p = i * k, j = Math.floor(p), f = p - j; y[i] = (x[j] || 0) * (1 - f) + (x[j + 1] || 0) * f; }
  return y;
}

// 响度（ITU-R BS.1770，和 ffmpeg ebur128、广电响度表同一算法）：48 kHz 两级 K 加权，400 ms 一块、每 100 ms 挪一次，
// 先去掉 -70 LUFS 以下的块，再去掉比平均低 10 LU 以上的块，剩下的平均。L、R 是同一采样率的两声道，返回 LUFS
export function loudness(L, R, sr = 48000) {
  const kw = x => {
    let cur = x;
    for (const [b0, b1, b2, a1, a2] of [[1.53512485958697, -2.69169618940638, 1.19839281085285, -1.69065929318241, 0.73248077421585], [1, -2, 1, -1.99004745483398, 0.99007225036621]]) {
      const y = new Float32Array(cur.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
      for (let i = 0; i < cur.length; i++) { const xi = cur[i], v = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2; x2 = x1; x1 = xi; y2 = y1; y1 = v; y[i] = v; }
      cur = y;
    }
    return cur;
  };
  const l = kw(sr === 48000 ? L : resample(L, sr, 48000)), r = kw(sr === 48000 ? R : resample(R, sr, 48000)), blk = 19200, step = 4800;
  const P = new Float64Array(l.length + 1); for (let i = 0; i < l.length; i++) P[i + 1] = P[i] + l[i] * l[i] + r[i] * r[i];
  const lk = v => -0.691 + 10 * Math.log10(Math.max(v, 1e-12)), z = [];
  for (let s = 0; s + blk <= l.length; s += step) z.push((P[s + blk] - P[s]) / blk);
  const g1 = z.filter(v => lk(v) > -70); if (!g1.length) return -99;
  const rel = lk(g1.reduce((a, b) => a + b, 0) / g1.length) - 10, g2 = g1.filter(v => lk(v) > rel);
  return lk(g2.reduce((a, b) => a + b, 0) / g2.length);
}

// 混音：配乐（立体声 WAV）+ 多句旁白（{ line, at, gain, pan }，没有配音的静音句自动跳过）+ 音效（{ L, R, at, gain }）。
// 人声出现时配乐压到 duck 倍。给了 lufs 就按 BS.1770 响度对齐（默认 -14，国标 GY/T 377 网络视听 -15±2 以内），
// 峰值软限幅在 -1.5 dBFS（真峰值不超过 -1 dBTP）；没给 lufs 时按 RMS 大致对到 target（老办法）。
export function mix({ out, duration, music, voices = [], sfx = [], duck = 0.35, target = 0.12, lufs = null, sr = 48000 }) {
  const N = Math.ceil(duration * sr), L = new Float32Array(N), R = new Float32Array(N), Vx = new Float32Array(N);
  for (const v of voices) {
    if (!v.line.file) continue;
    const { sr: s0, chs } = readWav(v.line.file);
    const x = resample(chs[0], s0, sr), off = Math.round(v.line.start * sr);
    const at = Math.round(v.at * sr), g = v.gain ?? 1, pan = v.pan ?? 0;
    const gl = Math.cos((pan + 1) * Math.PI / 4), gr = Math.sin((pan + 1) * Math.PI / 4), len = Math.round(v.line.len * sr);
    for (let i = 0; i < len && at + i < N; i++) { const s = (x[off + i] || 0) * g; Vx[at + i] += Math.abs(s); L[at + i] += s * gl * 1.414; R[at + i] += s * gr * 1.414; }
  }
  const env = new Float32Array(N); let e = 0; // 人声包络（50 ms 起、300 ms 落），配乐跟着压低
  for (let i = 0; i < N; i++) { const tgt = Vx[i] > 0.01 ? 1 : 0; e += (tgt - e) * (tgt > e ? 1 / (0.05 * sr) : 1 / (0.3 * sr)); env[i] = e; }
  if (music) {
    const { sr: s0, chs } = readWav(music);
    const mL = resample(chs[0], s0, sr), mR = resample(chs[1] || chs[0], s0, sr);
    for (let i = 0; i < N; i++) { const g = 1 - (1 - duck) * env[i]; L[i] += (mL[i] || 0) * g; R[i] += (mR[i] || 0) * g; }
  }
  for (const s of sfx) { const at = Math.round(s.at * sr), g = s.gain ?? 1; for (let i = 0; i < s.L.length && at + i < N; i++) { L[at + i] += s.L[i] * g; R[at + i] += (s.R || s.L)[i] * g; } }
  let ss = 0; for (let i = 0; i < N; i++) ss += (L[i] * L[i] + R[i] * R[i]) / 2;
  const rms = Math.sqrt(ss / N);
  if (lufs == null) {
    const k = target / Math.max(1e-6, rms);
    for (let i = 0; i < N; i++) { L[i] = Math.tanh(L[i] * k * 1.1) / 1.1; R[i] = Math.tanh(R[i] * k * 1.1) / 1.1; }
    writeWav(out, sr, L, R);
    return { rms, gain: k };
  }
  const ceil = 10 ** (-1.5 / 20), oL = new Float32Array(N), oR = new Float32Array(N);
  const apply = k => { for (let i = 0; i < N; i++) { oL[i] = ceil * Math.tanh(L[i] * k / ceil); oR[i] = ceil * Math.tanh(R[i] * k / ceil); } return loudness(oL, oR, sr); };
  const l0 = loudness(L, R, sr);
  let k = l0 > -98 ? 10 ** ((lufs - l0) / 20) : 1, got = apply(k);
  if (got > -98 && Math.abs(got - lufs) > 0.2) { k *= 10 ** ((lufs - got) / 20); got = apply(k); }   // 限幅压掉一点响度，再补一次
  writeWav(out, sr, oL, oR);
  return { rms, gain: k, lufs: +got.toFixed(1) };
}

// 按顺序排一串旁白：[[文字, 开口时刻或间隔, 选项], …] → { lines, voices, end }。
// at 写数字是绝对时刻；写 '+0.4' 是接在上一句后面 0.4 秒。lines 写进时间轴给字幕和口型用
export function lineup(script, { voice = 'tingting', rate = 160, fps = 30, start = 0.4 } = {}) {
  let t = start; const lines = [], voices = [];
  script.forEach(([text, at, opt = {}]) => {
    const sp = speak(text, { voice: opt.voice || voice, rate: opt.rate || rate, fps });
    const t0 = typeof at === 'number' ? at : t + (typeof at === 'string' ? parseFloat(at) : 0.35);
    lines.push({ at: +t0.toFixed(3), len: +sp.len.toFixed(3), text, who: opt.who || '', env: sp.env.slice(Math.floor(sp.start * fps)) });
    voices.push({ line: sp, at: t0, gain: opt.gain, pan: opt.pan });
    t = t0 + sp.len;
  });
  return { lines, voices, end: t };
}
