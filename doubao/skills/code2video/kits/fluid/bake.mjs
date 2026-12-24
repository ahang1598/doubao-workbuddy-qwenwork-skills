// 把两杯的墨水模拟按每帧算好，存成带透明度的 PNG（sim/A_00000.png、sim/B_00000.png），页面只负责贴图。
// 用法：node simbake.mjs（读 film.html 里的时间轴：时长、帧率、滴墨时刻）
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { deflateSync } from 'node:zlib';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
vm.runInThisContext(readFileSync(path.join(dir, 'sim.js'), 'utf8'));
const html = readFileSync(path.join(dir, 'film.html'), 'utf8');
const TL = JSON.parse(html.match(/<script id="timeline" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const P = { alpha: 6, gamma: 1.1, K: 90, iters: 40, conf: 10, damp: 0.05, drop: TL.drop, splash: 45, iface: 0.34 };
const GAIN = { A: 55, B: 30 }, INK = { A: [196, 30, 38], B: [32, 72, 196] };
const out = path.join(dir, 'sim');
rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });

const crcT = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc = buf => { let c = ~0; for (const x of buf) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
const chunk = (type, data) => { const b = Buffer.alloc(12 + data.length); b.writeUInt32BE(data.length, 0); b.write(type, 4); data.copy(b, 8); b.writeUInt32BE(crc(b.subarray(4, 8 + data.length)), 8 + data.length); return b; };
function pngRGBA(file, w, h, px) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; px.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw, { level: 6 })), chunk('IEND', Buffer.alloc(0))]));
}

const t0 = Date.now(), NF = Math.ceil(TL.duration * TL.fps) + 1, SUB = 2, dt = 1 / (TL.fps * SUB);
const mass = { A: [], B: [] }; // 每帧墨水总量：数值耗散丢掉的那部分，页面里补成整杯均匀的淡色
for (const [mode, seed] of [['A', 5], ['B', 9]]) {
  const s = EVSIM.makeSim(mode, seed, P), { NX, NY } = s, px = Buffer.alloc(NX * NY * 4);
  let t = -3;
  while (t < 0) { s.step(dt, t); t += dt; }
  for (let f = 0; f < NF; f++) {
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      const c = i + j * NX, k = ((NY - 1 - j) * NX + i) * 4, a = 1 - Math.exp(-GAIN[mode] * s.D[c]);
      px[k] = INK[mode][0] * (1 - 0.3 * a); px[k + 1] = INK[mode][1]; px[k + 2] = INK[mode][2]; px[k + 3] = Math.round(Math.min(1, a) * 240);
    }
    pngRGBA(path.join(out, `${mode}_${String(f).padStart(5, '0')}.png`), NX, NY, px);
    let m = 0; for (let c = 0; c < NX * NY; c++) m += s.D[c]; mass[mode].push(+(m / (NX * NY)).toFixed(6));
    for (let k = 0; k < SUB; k++) { s.step(dt, t); t += dt; }
  }
  console.log(mode, '完成', NF, '帧', ((Date.now() - t0) / 1000).toFixed(0), '秒');
}
writeFileSync(path.join(out, 'meta.json'), JSON.stringify({ NF, P, GAIN, mass }));
