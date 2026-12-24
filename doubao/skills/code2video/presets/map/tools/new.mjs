// 新建一条地图片：建目录，放剧本模板、事实账本、地名名单、素材清单，拷一份引擎（skill 以后升级不影响做好的片子）。
// 用法：node new.mjs <片子目录> --title 片名 --kind journey|battle [--theme ink|gold|paper] [--format poster]
//   journey：人物行程、一生（玄奘西行、诸葛亮一生、张骞……）；battle：战役（汉中之战、赤壁……）
//   --format poster：只要一张图（形势图、路线图），剧本只有一幕地图，用 make.mjs <目录> poster 出 PNG
// 目录里已经有的文件（比如先写好的 places.list.txt）不覆盖。
import { mkdirSync, copyFileSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const title = flag('--title'), kind = flag('--kind', 'journey'), theme = flag('--theme', 'ink'), format = flag('--format', 'film');
const [dirArg] = argv;
if (!dirArg || !title) { console.error('用法：node new.mjs <片子目录> --title 片名 --kind journey|battle [--theme ink|gold|paper]'); process.exit(2); }
if (!['journey', 'battle'].includes(kind)) { console.error('--kind 只能是 journey 或 battle'); process.exit(2); }
if (!['ink', 'gold', 'paper', 'ice', 'blueprint'].includes(theme)) { console.error('--theme 只能是 ink / gold / paper / ice / blueprint'); process.exit(2); }
if (!['film', 'poster'].includes(format)) { console.error('--format 只能是 film（短片，默认）或 poster（一张图）'); process.exit(2); }
const dir = path.resolve(dirArg), P = f => path.join(dir, f), T = f => path.join(root, 'templates', f);
if (existsSync(P('story.json'))) { console.error(`${dir} 里已经有 story.json，不覆盖`); process.exit(1); }
for (const d of ['engine', 'out', 'assets/img', 'assets/src', 'sources']) mkdirSync(P(d), { recursive: true });
for (const f of ['core.js', 'map.js', 'image.js', 'player.js']) copyFileSync(path.join(root, 'engine', f), P(`engine/${f}`));
const today = new Date().toISOString().slice(0, 10);
const story = JSON.parse(readFileSync(T(format === 'poster' ? `story-poster-${kind}.json` : `story-${kind}.json`), 'utf8'));
story.title = title; story.theme = theme;
writeFileSync(P('story.json'), JSON.stringify(story, null, 2) + '\n');
const made = ['story.json'];
const put = (f, text) => { if (!existsSync(P(f))) { writeFileSync(P(f), text); made.push(f); } };
put('facts.md', readFileSync(T('facts.md'), 'utf8').replaceAll('__TITLE__', title).replaceAll('__DATE__', today));
put('places.list.txt', '# 地名名单：id | 片中名 | 查询词（今地名、维基条目名，分号隔开） | 年份（中原州县写） | 今地说明 | 类型（山、湖、沙漠写 feature）\n# 例：guazhou | 瓜州 | 瓜州; 锁阳城 | 629 | 今甘肃瓜州县东南\n');
put('assets.json', readFileSync(T('assets.json'), 'utf8'));
put('custom.js', readFileSync(T('custom.js'), 'utf8'));
console.log(`新建 ${dir}（${kind === 'journey' ? '人物行程' : '战役'}，主题 ${theme}）
  写了：${made.join('、')}；引擎拷贝在 engine/
下一步（照 SKILL.md 的顺序）：
  1. 查史料：node ${path.join(root, 'tools/research/wikisource.mjs')} get "书名/卷01" --out ${P('sources')}，原句写进 facts.md
  2. 写 places.list.txt，再 node ${path.join(root, 'tools/make.mjs')} ${dir} places
  3. node ${path.join(root, 'tools/make.mjs')} ${dir} map（第一次要下载地形，先问用户）
  4. 改 story.json，node ${path.join(root, 'tools/make.mjs')} ${dir} ${format === 'poster' ? 'poster（只出一张图：check → 质检 → out/图名.png）' : 'check'}`);
