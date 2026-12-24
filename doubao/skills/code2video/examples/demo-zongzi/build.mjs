// 构建：七句配音按动作排进 10 秒，各步动画时刻跟着配音走 → film.html → 配乐和音效 → 混音。
// 示例需求：10 秒教学短片，示范包粽子，配合培智语文课文《端午粽》。
// 课文（统编一年级下册第 10 课）写粽子用箬竹叶包、里面是糯米、枣在中间，没写包法；包法按真实做法：两片叶从中间折成漏斗，
// 糯米、红枣、再盖糯米，长叶子折下来盖住，捏成三角，棉线绑紧。
// 节奏有详有略：折漏斗、折叶捏三角放慢推近；放米放枣三下很快，第二勺米只演不说；最后留半秒看成品。
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { speak, mix } from '../../engine/audio.mjs';
import { writeFilm } from '../../engine/film.mjs';
import { createSynth } from '../../engine/synth.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
const VO = { voice: 'tingting', rate: 150 };
const duration = 10;
// [字幕, 开口时刻]；字幕和配音同一句
const script = [
  ['两片箬竹叶，', 0.3],
  ['折成漏斗。', 1.85],
  ['放糯米，', 3.15],
  ['放红枣，', 3.98],
  ['叶子折下来，', 5.35],
  ['捏成三角，', 6.8],
  ['棉线绑紧。', 8.15],
];
const lines = [], voices = [];
script.forEach(([s, at], i) => {
  const sp = speak(s, VO);
  if (i < script.length - 1 && at + sp.len > script[i + 1][1] - 0.05) throw new Error(`第 ${i + 1} 句和下一句挤在一起：${s} ${sp.len.toFixed(2)} 秒`);
  lines.push([at, +sp.len.toFixed(3), s]);
  voices.push({ line: sp, at });
});
if (lines.at(-1)[0] + lines.at(-1)[1] > duration - 0.4) throw new Error('最后一句离结尾太近');
// 各步时刻（秒）
const steps = {
  curl: [0.9, 2.85], tuck: [2.45, 2.9],
  rice1: [2.95, 3.75], pour1: [3.38, 3.72],
  date: [3.75, 4.55], rice2: [4.55, 5.3], pour2: [4.95, 5.27],
  fold: [5.35, 6.65], pinch: [6.75, 7.95], tie: [8.0, 9.3], done: 9.35,
};
const labels = [['箬竹叶', 0.35, 2.35], ['糯米', 3.2, 4.05], ['红枣', 3.98, 4.85], ['棉线', 8.05, 9.05], ['粽子', 9.35, 10.2]];
const TL = { duration, fps: 30, width: 1920, height: 1080, lines, steps, labels };
console.log('配音', lines.map(l => `${l[2]} ${l[0]}–${(l[0] + l[1]).toFixed(2)}`).join(' '));

writeFilm({ dir, title: '包粽子', timeline: TL, kits: [], three: false });

// 配乐：C 宫五声音阶的弹拨（近似古筝）加轻垫底；音效：叶子沙沙、米粒细碎、枣落“咚”、折叶沙沙、捏一下、绕绳、完成“叮”
const syn = createSynth({ duration, seed: 18 });
const mel = [72, 74, 76, 79, 76, 74, 72, 69, 72, 74, 76, 79, 81, 79, 76, 74, 76, 72];
mel.forEach((m, i) => { const at = 0.2 + i * 0.5; if (at < duration - 1.0) syn.pluck(at, m, i % 4 === 0 ? 0.36 : 0.26, (i % 2 ? 0.25 : -0.25), 2.4, 0.5); });
[[0, [60, 67, 72]], [2.5, [57, 64, 69]], [5, [53, 60, 65]], [7.5, [55, 62, 67]]].forEach(([at, ch]) => ch.forEach((m, j) => syn.padNote(at, at + 2.7, m - 12, 0.35, 0.5, 1.2, (j - 1) * 0.4)));
const r = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(7);
syn.swish(steps.curl[0] + 0.1, 1.5, 0.75);
for (const [a, b] of [steps.pour1, steps.pour2]) for (let k = 0; k < 12; k++) syn.tick(a + r() * (b - a), 0.12 + 0.1 * r(), 2600, 4200);
syn.tick(steps.date[0] + 0.72, 0.7, 380, 700);
syn.swish(steps.fold[0] + 0.15, 1.1, 0.75);
syn.swish(steps.pinch[0] + 0.2, 0.5, 0.4);
syn.swish(steps.tie[0] + 0.1, 0.5, 0.45); syn.swish(steps.tie[0] + 0.65, 0.5, 0.45);
syn.ping(steps.done + 0.02, 84, 0.5, 0, 1.4); syn.ping(steps.done + 0.16, 91, 0.32, 0.2, 1.2);
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.05, KEYS: 0.065, BASS: 0, DRUM: 0.05, SHIM: 0 }, lufsTarget: -23, fadeOut: 0.8 });
mix({ out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'), voices, duck: 0.5, target: 0.1 });
console.log('ok');
