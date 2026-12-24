// 构建：旁白 → 时间轴 → film.html → 配乐、滴水声 → 混音。
// 示例需求：对比正常大气和逆温：一杯热水滴墨水会翻滚混匀，一杯下冷上热时墨水悬浮不扩散。
// 两处按“符合现实原理”改了画法，交付说明里写明：
//   1. A 杯要“下热上冷”才是正常大气的样子，画成杯底加热（只倒热水、不加热，对流主要靠水面散热，不够像）；
//   2. 冰块会浮起来，压不在杯底，B 杯画成先用冰水垫底、再沿杯壁缓慢倒热水。
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { speak, mix } from '../../engine/audio.mjs';
import { writeFilm } from '../../engine/film.mjs';
import { createSynth } from '../../engine/synth.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
const V = { voice: 'tingting', rate: 150 };
const L0 = speak('两杯水，各滴一滴墨水。', V);
const L1 = speak('左杯下热上冷，像正常大气：热的上升、冷的下沉，对流像搅拌机。', V);
const L2 = speak('右杯下冷上热，像逆温：对流被冻住，墨水停在冷热交界。', V);

const a0 = 0.4, drop = 2.8;
const focusA = drop + 0.8, a1 = focusA + 0.2;
const focusB = a1 + L1.len + 0.4, a2 = focusB + 0.4;
const both = a2 + L2.len + 0.4;
const duration = +(both + 2.8).toFixed(2);
const TL = { duration, fps: 30, width: 1920, height: 1080, drop, focusA, focusB, both,
  lines: [[a0, L0.len, L0.text], [a1, L1.len, L1.text], [a2, L2.len, L2.text]] };
console.log('时长', duration, '秒；旁白', TL.lines.map(l => `${l[0].toFixed(1)}+${l[1].toFixed(1)}`).join('，'));

writeFilm({ dir, title: '逆温对流', timeline: TL, kits: [], three: false });

const syn = createSynth({ duration, seed: 118 });
const chords = [[57, 64, 69, 72], [53, 60, 65, 69], [55, 62, 67, 71], [52, 59, 64, 67]];
for (let i = 0, t = 0; t < duration; i++, t += 4) {
  const c = chords[i % 4];
  c.forEach((m, j) => syn.padNote(t, t + 4.2, m, 0.5, 1.4, 1.6, (j - 1.5) * 0.3));
  [0.5, 2.0, 3.0].forEach((d, j) => { if (t + d < duration - 2) syn.pluck(t + d, c[(j + 2) % 4] + 12, 0.25, (j - 1) * 0.5, 2.5, 0.35); });
}
syn.ping(drop + 0.28, 84, 0.5, -0.5, 0.5); syn.ping(drop + 0.31, 86, 0.5, 0.5, 0.5);
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.1, KEYS: 0.05, BASS: 0, DRUM: 0, SHIM: 0 }, lufsTarget: -25, fadeOut: 2 });
mix({ out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'),
  voices: [{ line: L0, at: a0 }, { line: L1, at: a1 }, { line: L2, at: a2 }], duck: 0.4, target: 0.1 });
console.log('ok');
