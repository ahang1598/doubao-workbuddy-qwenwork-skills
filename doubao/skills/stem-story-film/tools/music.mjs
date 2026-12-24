// 自动配乐：按剧本的时间轴编曲，片名（drop）和重拍（accents）打鼓，公式每出一步、模拟出结果的地方轻敲一下（剧本数据里的 ticks）；不用每条片子手写。
// 用法：node music.mjs <film.html> <out.wav>（make.mjs 会自动调用；片子目录里有自己的 music.mjs 时用那个）
// 数理片统一用钢琴 + 底鼓（浅色主题轻一些）。程序合成，-14 LUFS，没人试听过。
import { readFileSync } from 'node:fs';
import { readTimeline, createSynth, clamp } from '../engine/synth.mjs';

const [film, outPath] = process.argv.slice(2);
if (!film || !outPath) { console.error('用法：node music.mjs <film.html> <out.wav>'); process.exit(2); }
const TL = readTimeline(film);
const html = readFileSync(film, 'utf8');
const dataPath = film.replace(/film\.html$/, 'story.data.js');
let ST = null;
try { ST = JSON.parse(readFileSync(dataPath, 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, '')); } catch { /* 没有剧本数据也能编：只按 drop 和 accents */ }
const light = false, soft = ['ink', 'paper'].includes(TL.theme) ? 0.8 : 1;   // 数理片不用五声拨弦；浅色主题整体轻一些
const S = createSynth({ duration: TL.duration, seed: [...(TL.title || 'x')].reduce((p, c) => p + c.charCodeAt(0), 0) % 997 });
const drop = TL.drop ?? 12, accents = (TL.accents || []).filter(a => a > drop + 4 && a < TL.duration - 4);
// 速度约 72 BPM；有重拍时把小节长度微调到第一个重拍正好落在小节线上
let BAR = (4 * 60) / 72;
if (accents.length) { const n = Math.max(1, Math.round((accents[0] - drop) / BAR)); BAR = (accents[0] - drop) / n; }
const BEAT = BAR / 4, barT = k => drop + k * BAR;
// 段落：片名前（intro）→ 每到一个重拍换一段，越往后越紧 → 片尾（outro）
const marks = [drop, ...accents];
const endT = ST ? (ST.scenes.find(s => s.type === 'end')?.t0 ?? TL.duration - 6) : TL.duration - 6;
const section = t => (t < drop ? -1 : t >= endT ? 99 : marks.filter(m => t >= m - 1e-6).length - 1);
const SCALE = [57, 60, 62, 64, 67, 69, 72, 74, 76], sc = i => SCALE[clamp(i, 0, SCALE.length - 1)];
const CH = light
  ? [{ pad: [45, 52, 55, 60], bass: 45, root: 0 }, { pad: [48, 55, 62, 64], bass: 48, root: 1 }, { pad: [43, 50, 57, 64], bass: 43, root: 4 }, { pad: [52, 57, 62, 64], bass: 40, root: 3 }]
  : [{ pad: [57, 60, 64, 71], bass: 45, root: 0 }, { pad: [53, 57, 60, 64], bass: 41, root: 1 }, { pad: [48, 55, 62, 64], bass: 48, root: 2 }, { pad: [55, 59, 62, 67], bass: 43, root: 4 }];
const first = -Math.ceil(drop / BAR), last = Math.ceil((TL.duration - drop) / BAR);
for (let k = first; k <= last; k++) {
  const t0 = Math.max(0, barT(k)), t1 = barT(k + 1);
  if (t0 >= TL.duration) break;
  const sec = section(t0 + 0.01), ch = CH[((k % 4) + 4) % 4], r0 = ch.root, lvl = sec < 0 ? 0 : sec >= 99 ? -1 : Math.min(sec, 3);
  ch.pad.forEach((m, i) => S.padNote(t0, t1, m, sec < 0 || sec >= 99 ? 0.15 : 0.16 + 0.01 * lvl, k === first ? 3.0 : 0.8, 1.6, (i / (ch.pad.length - 1)) * 1.2 - 0.6));
  if (sec >= 0 && sec < 99) S.bass(t0, t1 - 0.1, ch.bass, 0.16 + 0.02 * lvl);
  if (light) {
    if (sec < 0 && k >= first + 2) [0, 2].forEach(b => S.pluck(t0 + b * BEAT, sc(r0 + (b ? 4 : 2)), 0.5, b ? 0.3 : -0.3, 3.5));
    else if (sec >= 99) [0, 2].forEach(b => S.pluck(t0 + b * BEAT, sc(r0 + (b ? 4 : 2) + (k % 2)), 0.36, b ? 0.25 : -0.25, 4.0));
    else if (lvl === 0) [0, 1, 2, 3].forEach(b => S.pluck(t0 + b * BEAT, sc(r0 + [0, 2, 4, 2][b]), b ? 0.42 : 0.56, (b - 1.5) * 0.25, 3.0));
    else for (let e = 0; e < (lvl >= 2 ? 8 : 6); e++) S.pluck(t0 + (e * BEAT) / 2, sc(r0 + [0, 2, 1, 3, 2, 4, 3, 1][e]), e % 2 ? 0.3 : 0.42, ((e % 4) - 1.5) * 0.3, 2.2);
    if (sec >= 0 && sec < 99) { S.taiko(t0, 0.36 + 0.06 * lvl); if (lvl >= 1) S.taiko(t0 + 2 * BEAT, 0.3 + 0.04 * lvl); }
  } else {
    const tones = ch.pad.map(m => m + 12).sort((p, q) => p - q);
    if (sec < 0) S.key(t0, tones[tones.length - 1], 0.45, 0.2, 4);
    else if (sec >= 99) S.key(t0, tones[k % tones.length], 0.34, 0, 4);
    else for (let b = 0; b < 4; b++) S.key(t0 + b * BEAT, tones[(b + k) % tones.length], (b ? 0.34 : 0.44) * soft, (b - 1.5) * 0.25, 3);
    if (sec >= 0 && sec < 99) { S.kick(t0, (0.42 + 0.03 * lvl) * soft); S.kick(t0 + 2 * BEAT, 0.34 * soft); }
  }
}
// 重拍：片名一次，每个 accent 一次
S.riser(Math.max(0, drop - 3.6), drop, 0.22); S.boom(drop, 0.85); S.shimmer(drop, 0.42, [57, 60, 64]);
for (const a of accents) { S.riser(Math.max(0, a - 3), a, 0.22); S.boom(a, 0.78); S.shimmer(a, 0.4, [57, 62, 64]); }
// 公式出一步、模拟出结果、柱子长到头：轻敲一下（时刻由剧本编译时算好，放在 STORY.ticks）
if (ST) for (const t of ST.ticks || []) if (t > 0.5 && t < TL.duration - 1) S.tick(t, 0.05, 1100, 1650);
const hits = [drop, ...accents];
const cutoffAt = t => {
  if (t < drop) return 600 + 900 * clamp(t / drop);
  const hit = hits.reduce((m, a) => (t >= a ? Math.max(m, Math.exp(-(t - a) * 0.8)) : m), 0);
  return (1700 + 1200 * hit) * (1 - 0.5 * clamp((t - (TL.duration - 6)) / 6));
};
S.mixdown({ outPath, cutoffAt, ...(light ? { targets: { PAD: 0.11, KEYS: 0.042, BASS: 0.065, DRUM: 0.03, SHIM: 0.03 }, fxPeak: 0.4 } : {}), fadeOut: 4.5,
  extra: { bpm: +(60 / BEAT).toFixed(2), drop, accents } });
