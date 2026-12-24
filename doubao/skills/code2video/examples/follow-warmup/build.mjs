// 跟练片示例（热身徒手操）构建：开场两句 → 每节“准备 12 拍（报节名、讲要点、慢动作示范两遍）+ 4×8 拍跟做报数” → 结束语；
// 写 film.html（three.js 模块版，示范人是骨骼人体模型），配乐、混音。
// 示例需求：体育与健康课的准备活动，热身徒手操 8 节、每节 4×8 拍，做成跟着做的动画。
import { mkdirSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { speak, mix } from '../../engine/audio.mjs';
import { writeFilm } from '../../engine/film.mjs';
import { createSynth } from '../../engine/synth.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
mkdirSync(path.join(dir, 'out'), { recursive: true });
const bpm = 120, BEAT = 60 / bpm, PREP = 12;
const SECS = [
  ['头部运动', '叉腰，低头抬头，左右歪头。'],
  ['肩关节运动', '双手搭肩，向前绕，再向后绕。'],
  ['膝关节运动', '膝盖并拢，双手扶膝画圈。'],
  ['踝关节运动', '叉腰，脚尖点地转脚踝。'],
  ['拉伸大小腿内侧', '侧弓步，压腿四次换边。'],
  ['开合跳', '跳开举手，跳回放下。'],
  ['后踢腿跳', '原地小跳，脚跟踢屁股。'],
  ['胯下击掌', '抬腿，在腿下拍手。'],
];
const cn = ['一', '二', '三', '四', '五', '六', '七', '八'];
const COACH = { voice: 'tingting', rate: 180 }, COUNT = { voice: 'tingting', rate: 230 };
const voices = [], lines = [];
const say = (str, at, gain = 1) => { const sp = speak(str, COACH); voices.push({ line: sp, at, gain }); lines.push([+at.toFixed(3), +sp.len.toFixed(3), str]); return at + sp.len; };
let t = 0.5;
t = say('准备活动，热身徒手操。', t) + 0.3;
t = say('镜面示范，跟着画面同一边做。', t) + 0.6;
const introEnd = +t.toFixed(3);
const nums = cn.map(c => speak(c, COUNT));
const sections = [];
SECS.forEach(([nm, tip], i) => {
  const prep = t, start = t + PREP * BEAT;
  const e1 = say(`第${cn[i]}节，${nm}。`, prep + 0.15);
  const e2 = say(tip, e1 + 0.2);
  if (e2 > start - 0.25) throw new Error(`第 ${i + 1} 节准备段放不下：${(e2 - prep).toFixed(2)} 秒`);
  for (let k = 0; k < 32; k++) { const pos = k % 8, eight = Math.floor(k / 8); voices.push({ line: pos === 0 ? nums[eight] : nums[pos], at: start + k * BEAT, gain: pos === 0 ? 1.1 : 0.95 }); }
  sections.push({ name: nm, prep: +prep.toFixed(3), start: +start.toFixed(3) });
  t = start + 32 * BEAT;
});
const outro = +t.toFixed(3);
say('热身结束，放松一下。', outro + 0.6);
const duration = +(outro + 4.2).toFixed(2);
const TL = { duration, fps: 30, width: 1920, height: 1080, bpm, prepBeats: PREP, introEnd, outro, sections, lines };
console.log('时长', duration, '秒；开场到', introEnd, '；结束语', outro);

// 人物模型不随 skill 分发（授权）：放在 assets/avatar.glb，或用环境变量 C2V_AVATAR 指到一个 Mixamo 骨骼的 .glb
const avatar = process.env.C2V_AVATAR || path.join(dir, 'assets/avatar.glb');
if (!existsSync(avatar)) throw new Error('缺人物模型：把 Mixamo 骨骼的 .glb 放到 assets/avatar.glb，或设 C2V_AVATAR');
writeFilm({ dir, title: '热身徒手操', timeline: TL, kits: ['human3d'], three: true, avatar });

// 配乐：120 拍。跟做段每拍底鼓、反拍轻敲、贝斯走根音；准备段只有垫底和轻敲，让口令听得清
const syn = createSynth({ duration, seed: 193 });
const prog = [[57, 64, 69], [53, 60, 65], [60, 64, 67], [55, 62, 67]];
for (let bar = 0, x = 0; x < duration; bar++, x += 4 * BEAT) prog[bar % 4].forEach((m, j) => syn.padNote(x, x + 4 * BEAT + 0.1, m, 0.4, 0.3, 0.6, (j - 1) * 0.4));
for (const s of sections) {
  for (let k = -PREP; k < 0; k += 2) syn.tick(s.start + k * BEAT, 0.18);
  for (let k = 0; k < 32; k++) {
    const at = s.start + k * BEAT, bar = Math.floor(k / 4);
    syn.kick(at, k % 8 === 0 ? 1 : 0.75); syn.tick(at + BEAT / 2, 0.32);
    if (k % 2 === 0) syn.bass(at, at + BEAT * 0.9, prog[bar % 4][0] - 24, 0.8);
  }
}
syn.mixdown({ outPath: path.join(dir, 'out/music.wav'), targets: { PAD: 0.06, KEYS: 0, BASS: 0.07, DRUM: 0.09, SHIM: 0 }, lufsTarget: -22, fadeOut: 2.5 });
mix({ out: path.join(dir, 'out/audio.wav'), duration, music: path.join(dir, 'out/music.wav'), voices, duck: 0.6, target: 0.11 });
console.log('ok');
