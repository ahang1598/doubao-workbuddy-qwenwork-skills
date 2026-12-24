// 新建一条数理科普片：建目录，放剧本模板、事实账本、素材清单、自定义画面模板，拷一份引擎（skill 以后升级不影响做好的片子）。
// 用法：node new.mjs <片子目录> --title 片名 [--theme gold|blueprint|ice|paper|ink]
//       node new.mjs <片子目录> --engine      只把 skill 里的引擎重新拷进已有的片子目录（skill 升级后，用新版式、新检查时）
// 目录里已经有的文件不覆盖。
import { mkdirSync, copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const ei = argv.indexOf('--engine'), engineOnly = ei >= 0;
if (engineOnly) argv.splice(ei, 1);
const title = flag('--title'), theme = flag('--theme', 'gold');
const [dirArg] = argv;
const ENGINE = ['core.js', 'tex.js', 'image.js', 'viz.js', 'geo.js', 'three3d.js', 'player.js', 'vendor/three.min.js', 'vendor/LICENSE-three.txt'];   // vendor：three.js（MIT），只在有 3D 镜头的片子里载入
if (engineOnly) {
  if (!dirArg || !existsSync(path.join(dirArg, 'story.json'))) { console.error('用法：node new.mjs <已有的片子目录> --engine'); process.exit(2); }
  mkdirSync(path.join(dirArg, 'engine', 'vendor'), { recursive: true });
  for (const f of ENGINE) copyFileSync(path.join(root, 'engine', f), path.join(dirArg, 'engine', f));
  console.log(`已把 skill 里的引擎（${ENGINE.join('、')}）拷进 ${path.resolve(dirArg)}/engine/`);
  process.exit(0);
}
if (!dirArg || !title) { console.error('用法：node new.mjs <片子目录> --title 片名 [--theme gold|blueprint|ice|paper|ink]'); process.exit(2); }
if (!['gold', 'blueprint', 'ice', 'paper', 'ink'].includes(theme)) { console.error('--theme 只能是 gold / blueprint / ice / paper / ink'); process.exit(2); }
const dir = path.resolve(dirArg), P = f => path.join(dir, f), T = f => path.join(root, 'templates', f);
// 会话号少打一位时，mkdir 会照样建出一个错目录，整部片子就做在里面（10-22 泛化测试 20 次里 2 次）：路径里的会话目录不存在就停下
const sess = dir.match(/^(.*\/chats\/\d{12,})(?=\/|$)/);
if (sess && !existsSync(sess[1])) { console.error(`会话目录 ${sess[1]} 不存在：多半是会话号打错了一位。照系统给的当前会话目录，整段复制会话号再跑；不要去列共用的 chats 目录找。`); process.exit(2); }
if (existsSync(P('story.json'))) { console.error(`${dir} 里已经有 story.json，不覆盖`); process.exit(1); }
for (const d of ['engine/vendor', 'out', 'assets/img', 'assets/src', 'sources']) mkdirSync(P(d), { recursive: true });
for (const f of ENGINE) copyFileSync(path.join(root, 'engine', f), P(`engine/${f}`));
const today = new Date().toISOString().slice(0, 10);
const story = JSON.parse(readFileSync(T('story.json'), 'utf8'));
story.title = title; story.theme = theme;
writeFileSync(P('story.json'), JSON.stringify(story, null, 2) + '\n');
const made = ['story.json'];
const put = (f, text) => { if (!existsSync(P(f))) { writeFileSync(P(f), text); made.push(f); } };
put('facts.md', readFileSync(T('facts.md'), 'utf8').replaceAll('__TITLE__', title).replaceAll('__DATE__', today));
put('assets.json', readFileSync(T('assets.json'), 'utf8'));
put('custom.js', readFileSync(T('custom.js'), 'utf8'));
console.log(`新建 ${dir}（主题 ${theme}）
  写了：${made.join('、')}；引擎拷贝在 engine/
写文件时直接复制下面的完整路径（目录名里的会话号很长，手打容易错一位）：
  事实账本 ${P('facts.md')}
  剧本     ${P('story.json')}
下一步（照 SKILL.md 的顺序）：
  1. 把前提、常数、出处写进 facts.md；要算的数写进 story.json 的 vars，先试算：node ${path.join(root, 'tools/calc.mjs')} "算式"
  2. 改 story.json（模板里的“（替换…）”都要换掉），node ${path.join(root, 'tools/make.mjs')} ${dir} check`);
