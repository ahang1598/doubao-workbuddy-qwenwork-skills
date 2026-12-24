// 构建：旁白 → 时间轴 → film.html → 配乐和气泡声 → 混音。之后用 stem-story-film 的 render.mjs、encode.mjs 出片。
// 示例需求：等量的碳酸钠、碳酸氢钠分别与稀盐酸反应，比较气球膨胀快慢（3D 模拟，旁白放慢）。
// 前面写盐酸、旁白写醋酸，前后不一致。按教材（人教版必修一）用稀盐酸，旁白跟着改，交付说明里写明。
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { speak, mix } from '../../engine/audio.mjs';
import { writeFilm } from '../../engine/film.mjs';
import { createSynth } from '../../engine/synth.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
const V = { voice: 'tingting', rate: 138 };   // 旁白放慢
const L1 = speak('等质量的碳酸钠和碳酸氢钠，分别和同样多的稀盐酸反应。', V);
const L2 = speak('碳酸氢钠这一边，气球鼓得更快，也更大。', V);
const L3 = speak('同样质量的碳酸氢钠，放出二氧化碳更快。', V);

const lift = [4.4, 5.5];   // 第一句念到“分别与稀盐酸反应”时把气球提起来
const react = lift[1] + 0.15;
const a1 = 0.5;
const compare = Math.max(a1 + L1.len + 0.5, react + 2.6);   // 差距最大的时候说“相同时间内……更大”
const a3 = compare + L2.len + 0.5;
const duration = +(a3 + L3.len + 1.4).toFixed(2);
const TL = { duration, fps: 30, width: 1920, height: 1080, react, lift, compare,
  lines: [[a1, L1.len, L1.text], [compare, L2.len, L2.text], [a3, L3.len, L3.text]] };
console.log('时长', duration, '秒；旁白', TL.lines.map(l => `${l[0].toFixed(1)}+${l[1].toFixed(1)}`).join('，'));

writeFilm({ dir, title: '碳酸钠与碳酸氢钠', timeline: TL, kits: [], three: true });

// 配乐：很轻的垫底和稀疏钢琴，F 大调，给旁白让路
const syn = createSynth({ duration, seed: 110 });
const chords = [[53, 60, 65, 69], [50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64]];
for (let i = 0, t = 0; t < duration; i++, t += 4) {
  const c = chords[i % 4];
  c.forEach((m, j) => syn.padNote(t, t + 4.2, m, 0.5, 1.2, 1.5, (j - 1.5) * 0.3));
  [0, 1.5, 2.5].forEach((d, j) => { if (t + d < duration - 2) syn.key(t + d, c[(j + 1) % 4] + 12, 0.35, (j - 1) * 0.4); });
}
syn.swish(lift[0] + 0.2, 0.7, 0.4);
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.1, KEYS: 0.05, BASS: 0, DRUM: 0, SHIM: 0 }, lufsTarget: -26, fadeOut: 1.5 });

// 气泡声：每只瓶子按放气速率生成细碎的“滋滋”声，左右分开
const SR = 48000, N = Math.ceil(duration * SR);
const VMAX = { c: 0.63e-3, b: 0.80e-3 };
const vol = (k, t) => { const u = t - react; if (u <= 0) return 0; return k === 'b' ? VMAX.b * (1 - Math.exp(-u / 1.4)) : VMAX.c * (1 - Math.exp(-Math.max(0, u - 0.9) / 3.2)); };
const rate = (k, t) => (vol(k, t + 0.05) - vol(k, t - 0.05)) / 0.1;
function fizz(k, seed) {
  let s = seed; const R = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  const y = new Float32Array(N); let lp = 0, hp = 0;
  for (let i = 0; i < N; i++) {
    const t = i / SR, r = Math.min(1, rate(k, t) / 4e-4);
    if (r > 0.01 && R() < r * 0.004) { const len = 40 + Math.floor(R() * 160), a = (0.3 + R() * 0.7) * r; for (let j = 0; j < len && i + j < N; j++) y[i + j] += a * Math.sin(j * (0.6 + R() * 0.2)) * Math.exp(-j / (len / 3)); }
    const n = (R() * 2 - 1) * r * 0.08; lp += (n - lp) * 0.5; hp = lp - hp * 0.9; y[i] += hp * 0.5;
  }
  return y;
}
const fc = fizz('c', 3), fb = fizz('b', 5), zero = new Float32Array(N);
mix({
  out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'),
  voices: [{ line: L1, at: a1 }, { line: L2, at: compare }, { line: L3, at: a3 }],
  sfx: [{ L: fc.map(x => x * 0.8), R: fc.map(x => x * 0.3), at: 0, gain: 0.35 }, { L: fb.map(x => x * 0.3), R: fb.map(x => x * 0.8), at: 0, gain: 0.35 }],
  duck: 0.4, target: 0.1,
});
console.log('ok', zero.length > 0);
