// 自动修质检里的“重点地名被挡”“人物标记被挡”，分两步：
//   1. 挡住它的是写了 dx、dy 的小注：去掉这条小注的 dx、dy，交给自动避让（会躲开地名、人物标记、年份框、图例、卡片和别的小注）；
//   2. 重新质检后还被人物标记、别的地名挡着的重点地名：在那一幕给它换标签方位（上、下、左、右挨个试）。
// 每改一处就重新编译、只质检那一幕（形势图只查出图那一刻）；问题没了、那一幕也没多出别的问题才留下，不然改回去，列给人改。
// 上一轮测评里，agent 为一个被挡的地名来回试了十几分钟，为形势图里看不见的人物标记写了十几个调试脚本；这一步交给工具。
// 用法：node fix.mjs <片子目录>（make.mjs <目录> fix 会先跑全片质检；改动前的剧本存在 out/story.before-fix.json）
import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync, copyFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const dir = path.resolve(process.argv[2] || '.');
const P = f => path.join(dir, f);
const run = (script, args) => spawnSync(process.execPath, [path.join(here, script), ...args], { encoding: 'utf8' });
const J = f => JSON.parse(readFileSync(P(f), 'utf8'));
const compiled = () => JSON.parse(readFileSync(P('story.data.js'), 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, ''));
const poster = () => J('story.json').format === 'poster';
// 限时：每试一次都要重新质检那一段（云电脑上一次 5 秒左右），问题多时会很久。到点就停，没试的列出来，再跑一次 fix 接着试
const BUDGET = Number(process.env.MSF_FIX_SECONDS || 180) * 1000, t0 = Date.now();
const late = () => Date.now() - t0 > BUDGET;
const qaCache = new Map();   // 剧本没变、同一段：不重复质检
const qaRange = (from, to) => { // 只质检一段（形势图只查出图那一刻），返回结构化结果
  const key = `${from}|${to}|${readFileSync(P('story.data.js'), 'utf8').length}|${readFileSync(P('story.json'), 'utf8')}`;
  if (qaCache.has(key)) return qaCache.get(key);
  run('qa.mjs', [P('film.html'), P('out/qa_fix.md'), ...(poster() ? [] : ['--from', String(from), '--to', String(to)])]);
  const q = J('out/qa_fix.json'); qaCache.set(key, q); return q;
};
const say = m => console.log(`  [${((Date.now() - t0) / 1000).toFixed(0)}s] ${m}`);   // 边试边打印：后台跑时看得到进度
const save = story => { writeFileSync(P('story.json'), JSON.stringify(story, null, 2) + '\n'); return run('story.mjs', [dir]).status === 0; };

if (!existsSync(P('out/qa.json'))) { console.error('先跑一次全片质检：make.mjs <目录> qa'); process.exit(2); }
const noteOf = by => (String(by || '').match(/^小注「(.+)」$/) || [])[1];
const what = k => (k.kind === 'tok' ? `人物标记「${k.name}」` : `「${k.name}」`);
const still = (q, k) => (k.kind === 'tok' ? q.tokhid || [] : q.keyhid || []).some(x => x.name === k.name);
const items = q => [...(q.keyhid || []).map(k => ({ ...k, kind: 'key' })), ...(q.tokhid || []).map(k => ({ ...k, kind: 'tok' }))];
const span = k => `${k.a.toFixed(1)}–${k.b.toFixed(1)} 秒`;
const hint = k => {
  const note = noteOf(k.by), n = note && J('story.json').scenes.flatMap(sc => sc.notes || []).find(x => x.text === note);
  if (n && (n.dx !== undefined || n.dy !== undefined)) return `${what(k)}（${span(k)}）被${k.by}挡住，去掉它的 dx、dy 也没变好：换一个 dx、dy 挪到空地方，或者删掉这条小注`;
  if (note) return `${what(k)}（${span(k)}）被${k.by}挡住，这条小注已经是自动摆放、附近太挤：删掉几条小注，或者取景放大（frame、minKm）`;
  if (/卡片|图片/.test(k.by)) return `${what(k)}（${span(k)}）被${k.by}挡住：卡片换一侧（side），或者取景（frame）留出位置`;
  if (k.kind === 'tok' && /^人物/.test(k.by)) return `${what(k)}（${span(k)}）和${k.by}挨得太近，被让掉了：给其中一支写 park（停在哪：[dx, dy] 像素），或者换取景把两处拉开`;
  if (k.by === '画面边缘') return `${what(k)}（${span(k)}）离画面边缘太近：取景往里收（frame），或者写 park 往里挪`;
  return `${what(k)}（${span(k)}）被${k.by || '别的元素'}挡住：按 out/qa.md 的说明改`;
};

const story = J('story.json');
copyFileSync(P('story.json'), P('out/story.before-fix.json'));
const done = [], manual = [];
const sceneRange = i => { const sc = compiled().scenes.find(s => s.i === i); return sc ? [Math.max(0, sc.t0 - 0.4), sc.t1 + 0.4] : [0, 1e9]; };

/* 1. 挡住东西的、写了 dx、dy 的小注：改成自动摆放。挪一条，别的小注就可能有地方了，所以一轮挪完重新质检再来一轮（最多三轮） */
let qa = J('out/qa.json');
for (let pass = 0; pass < 3; pass++) {
  let changed = false;
  const tried = new Set();
  for (const k of items(qa).filter(k => noteOf(k.by))) {
    const text = noteOf(k.by), i = story.scenes.findIndex(sc => (sc.notes || []).some(n => n.text === text));
    if (i < 0 || tried.has(text)) continue;
    tried.add(text);
    const n = story.scenes[i].notes.find(x => x.text === text);
    if (n.dx === undefined && n.dy === undefined) continue;   // 已经是自动摆放：第 2 步之后还挡着的列给人改
    if (late()) break;
    say(`小注「${text}」压住了${what(k)}：试试去掉它的 dx、dy`);
    const [from, to] = sceneRange(i), base = qaRange(from, to);
    if (!still(base, k)) continue;
    const old = { dx: n.dx, dy: n.dy };
    delete n.dx; delete n.dy;
    const q = save(story) ? qaRange(from, to) : null;
    if (q && q.total < base.total) { changed = true; done.push(`小注「${text}」（第 ${i + 1} 幕）去掉了 dx、dy，改成自动避让（原来压住了${what(k)}）`); }
    else { Object.assign(n, Object.fromEntries(Object.entries(old).filter(([, v]) => v !== undefined))); save(story); }
  }
  if (!changed) break;
  run('qa.mjs', [P('film.html'), P('out/qa.md')]);   // 重新质检，拿最新的问题清单
  qa = J('out/qa.json');
}

/* 2. 还被人物标记、别的地名挡着的重点地名：换标签方位 */
const places = J('places.json').places || [];
// 四个预设方位离圆点只有十几到四十像素，被停在圆点上的人物标记（半径 24）罩着时逃不出去，再试四个远一点的位置
const SIDES = ['top', 'bottom', 'left', 'right', [0, -64, 'center'], [0, 86, 'center'], [-62, 10, 'right'], [62, 10, 'left']], pending = [];
for (const k of items(qa)) {
  if (k.kind !== 'key' || noteOf(k.by) || /卡片|图片/.test(k.by)) { pending.push(k); continue; }
  if (late()) { manual.push(`${what(k)}（${span(k)}）：这次没来得及试，再跑一次 make.mjs <目录> fix`); continue; }
  say(`${what(k)}被${k.by}挡住：试标签方位`);
  const ids = places.filter(p => p.name === k.name).map(p => p.id);
  const sc = compiled().scenes.find(s => s.map && k.a < s.t1 && k.b > s.t0 && (s.map.show || []).some(o => ids.includes(o.id)));
  if (!sc || !story.scenes[sc.i]) { manual.push(`「${k.name}」${span(k)}：找不到是哪一幕，手改`); continue; }
  const id = sc.map.show.find(o => ids.includes(o.id)).id, sj = story.scenes[sc.i], before = sj.labels ? { ...sj.labels } : null;
  const cur = (before || {})[id] ?? (story.labels || {})[id] ?? 'top';
  const from = Math.max(0, sc.t0 - 0.4), to = sc.t1 + 0.4, base = qaRange(from, to);
  if (!still(base, k)) { done.push(`「${k.name}」（第 ${sc.i + 1} 幕）已经不挡了`); continue; }
  let fixed = null;
  for (const side of SIDES.filter((x, j) => (j < 4 || /^人物/.test(k.by)) && JSON.stringify(x) !== JSON.stringify(cur))) {   // 远的四个只在被人物标记罩住时试
    sj.labels = { ...(before || {}), [id]: side };
    if (!save(story)) continue;
    const q = qaRange(from, to);
    if (!still(q, k) && q.total < base.total) { fixed = side; break; }
  }
  if (fixed) { const v = JSON.stringify(fixed); done.push(`「${k.name}」（第 ${sc.i + 1} 幕）标签改到 ${typeof fixed === 'string' ? fixed : v}（这一幕的 "labels": { "${id}": ${v} }）`); continue; }
  if (before) sj.labels = before; else delete sj.labels;
  save(story);
  pending.push(k);
}

/* 3. 挡住东西的是人物标记（停在地名上、和别的标记挤在一起）：给人物标记换个停靠位置 park */
const PARKS = [[0, -64], [0, 64], [-64, 0], [64, 0], [0, -100], [0, 100], [-100, 0], [100, 0]];
for (const k of pending) {
  const by = (String(k.by || '').match(/^人物「(.+)」$/) || [])[1];
  if (!by) { manual.push(hint(k)); continue; }
  if (late()) { manual.push(`${what(k)}（${span(k)}）：这次没来得及试，再跑一次 make.mjs <目录> fix`); continue; }
  say(`${what(k)}被${k.by}挡住：试人物标记的停靠位置`);
  const ch = k.kind === 'tok' ? k.name : by;   // 地名被人物挡：挪挡它的那个；人物被人物挡：挪被挡的这个
  const cands = compiled().scenes.filter(s => s.map && k.a < s.t1 + 0.5 && k.b > s.t0 - 0.5 && story.scenes[s.i])
    .flatMap(s => ['moves', 'units'].flatMap(list => (story.scenes[s.i][list] || []).map((e, j) => ({ s, list, j, e })).filter(x => x.e.ch === ch)));
  let fixed = null;
  for (const { s, list, j, e } of cands) {
    const from = Math.max(0, s.t0 - 0.4), to = s.t1 + 0.4, base = qaRange(from, to);
    if (!still(base, k)) { fixed = '已经不挡了'; break; }
    const old = e.park;
    for (const p of PARKS) {
      e.park = p;
      if (!save(story)) continue;
      const q = qaRange(from, to);
      if (!still(q, k) && q.total < base.total) { fixed = `人物标记「${ch}」（第 ${s.i + 1} 幕 ${list === 'moves' ? '行军' : '驻军'}第 ${j + 1} 个）改停在 [${p}]（"park": [${p}]）`; break; }
    }
    if (fixed) break;
    if (old === undefined) delete e.park; else e.park = old;
    save(story);
  }
  if (fixed) done.push(`${what(k)}：${fixed}`);
  else manual.push(k.kind === 'key' ? `「${k.name}」（${span(k)}，被${k.by}挡住）：换标签方位、给人物标记换停靠位置都不行：改取景（frame、minKm）把两处拉开，或把挡它的地名从这一幕拿掉` : hint(k));
}
save(story);
console.log(`自动修：${done.length} 处${done.length ? `\n  - ${done.join('\n  - ')}` : ''}`);
if (manual.length) console.log(`要手改：${manual.length} 处\n  - ${manual.join('\n  - ')}`);
console.log('改动前的剧本存在 out/story.before-fix.json；接着跑 make.mjs <目录> qa contact 确认全片');
process.exit(manual.length ? 1 : 0);
