// 构建：分角色配音（旁白婷婷、小熊 Shelley、熊奶奶 Grandma）→ 按台词排时间、定各场起止 → film.html → 配乐和音效 → 混音。
// 示例需求：幼儿园科学活动“小熊过河，糖不见了”做成故事短片（溶解）。
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { speak, mix } from '../../engine/audio.mjs';
import { writeFilm } from '../../engine/film.mjs';
import { createSynth } from '../../engine/synth.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
const VO = { narr: { voice: 'tingting', rate: 150 }, cub: { voice: 'shelley', rate: 168 }, grandma: { voice: 'grandma', rate: 150 } };
const script = [
  ['narr', '小熊要去看熊奶奶。'],
  ['narr', '它的小包里，装着三块方方的糖。'],
  ['narr', '前面有一条小河，小熊踩着石头过河。', { scene: 'river', gap: 0.9 }],
  ['narr', '哎呀，脚下一滑！'],
  ['cub', '我的小包掉进水里啦！', { gap: 0.7 }],
  ['narr', '小熊捞起湿湿的小包，继续往前走。'],
  ['cub', '奶奶，我给您带糖来啦！', { scene: 'house', gap: 2.4 }],
  ['narr', '可是打开小包一看——'],
  ['narr', '糖不见了！', { gap: 0.6 }],
  ['cub', '我的糖去哪儿了？'],
  ['grandma', '别着急，你舔舔小包。'],
  ['cub', '咦，甜甜的！', { gap: 1.6 }],
  ['narr', '原来，糖碰到水，会变成很小很小的颗粒，小到我们看不见，悄悄藏进了水里。', { scene: 'explain', gap: 1.6 }],
  ['narr', '这就叫溶解。'],
  ['narr', '小朋友，你还知道什么东西放进水里，也会不见呢？', { scene: 'ask', gap: 1.0 }],
];
let t = 1.0;
const lines = [], at = [], sceneStart = { walk: 0 };
script.forEach(([who, str, opt = {}], i) => {
  const sp = speak(str, { ...VO[who], fps: 30 });
  t += i === 0 ? 0 : (opt.gap ?? 0.45);
  if (opt.scene) { sceneStart[opt.scene] = t - Math.min(0.8, (opt.gap ?? 0.45) * 0.6); }
  lines.push([+t.toFixed(3), +sp.len.toFixed(3), who, str, sp.env.slice(Math.floor(sp.start * 30))]);
  at.push({ line: sp, at: t, who });
  t += sp.len;
});
const duration = +(t + 2.4).toFixed(2);
const order = ['walk', 'river', 'house', 'explain', 'ask'];
const scenes = {};
order.forEach((k, i) => { scenes[k] = [sceneStart[k], i < order.length - 1 ? sceneStart[order[i + 1]] : duration]; });
const L = i => lines[i];
const TL = {
  duration, fps: 30, width: 1920, height: 1080, scenes, lines,
  bagIn: L(1)[0], slip: L(3)[0], fish: L(5)[0], openBag: L(7)[0], lick: L(11)[0] - 1.4, happy: L(11)[0] - 0.1, solveLine: 13,
};
TL.hop = (TL.slip - scenes.river[0]) / 2.6;
console.log('时长', duration, '秒；各场', Object.entries(scenes).map(([k, v]) => `${k} ${v[0].toFixed(1)}–${v[1].toFixed(1)}`).join('，'));

writeFilm({ dir, title: '小熊过河：糖不见了', timeline: TL, kits: [], three: false });

// 配乐：C 大调，轻快的拨弦和垫底；跳石头每落一次脚轻敲一下，落水一声“扑通”，说到“溶解”叮一下
const syn = createSynth({ duration, seed: 3 });
const prog = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]];
for (let i = 0, x = 0; x < duration; i++, x += 2.4) {
  const c = prog[i % 4];
  c.forEach((m, j) => syn.padNote(x, x + 2.5, m - 12, 0.4, 0.6, 1.0, (j - 1.5) * 0.3));
  [0, 0.6, 1.2, 1.8].forEach((d, j) => { if (x + d < duration - 1.5) syn.pluck(x + d, c[(j * 2 + i) % 4] + 12, 0.32, (j - 1.5) * 0.4, 1.6, 0.55); });
}
for (let k = 1; k <= 3; k++) { const land = scenes.river[0] + TL.hop * k; if (land < TL.slip) syn.tick(land, 0.5, 900, 1400); }
syn.boom(TL.slip + 0.35, 0.6); syn.swish(TL.slip + 0.3, 0.9, 0.8);
syn.ping(L(13)[0], 88, 0.6, 0, 1.2);
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.08, KEYS: 0.06, BASS: 0, DRUM: 0.03, SHIM: 0 }, lufsTarget: -24, fadeOut: 2 });
mix({ out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'),
  voices: at.map(v => ({ line: v.line, at: v.at, gain: v.who === 'narr' ? 1 : 1.05, pan: v.who === 'cub' ? -0.15 : v.who === 'grandma' ? 0.2 : 0 })), duck: 0.45, target: 0.1 });
console.log('ok');
