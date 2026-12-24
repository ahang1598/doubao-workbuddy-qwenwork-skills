// 编译并检查剧本：story.json → story.data.js（播放器读的数据）+ film.html（时间轴和脚本引用）。不到 1 秒。
// 用法：node story.mjs <片子目录> [--quiet] [--draft]（--draft：编成“未准出草稿”版，画面右上角一直有标记；make.mjs --force 时用）
// - 字幕时长、每幕起止按字幕自动算；
// - vars 里的算式在这里算好；字幕、标注里的 {名字|格式} 换成算出来的数，并登记成计算类事实，质检逐条核对；作者自己写的阿拉伯数字要在 facts.md 里原样出现；
// - 公式（tex）在这里先查写法；函数图像取样、装箱、模拟都在这里用固定种子算好，渲染时每一帧都一样。
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import vm from 'node:vm';
import { evaluate, format } from './calc.mjs';
import { localImageProblem } from './safe.mjs';
import { hantInStory } from './hans.mjs';
import { texMark, ANGLE_TEX, POINT_TEX, TEX_FIX } from './texmark.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const quiet = process.argv.includes('--quiet');   // make.mjs 在出画面的步骤前自动编译时用：只报问题，不打印分镜表
const draftBuild = process.argv.includes('--draft');
const dir = path.resolve(process.argv.slice(2).find(a => !a.startsWith('--')) || '.');
const P = f => path.join(dir, f);
const errs = [], warns = [];
const err = (where, msg) => errs.push(`${where}：${msg}`), warn = (where, msg) => warns.push(`${where}：${msg}`);
function readJSON(f, need = true) {
  if (!existsSync(P(f))) { if (need) err(f, '文件不存在'); return null; }
  const s = readFileSync(P(f), 'utf8');
  try { return JSON.parse(s); } catch (e) {
    const m = e.message.match(/position (\d+)/), pos = m ? Number(m[1]) : -1;
    const lines = pos >= 0 ? s.slice(0, pos).split('\n') : [];
    err(f, `JSON 写错了${pos >= 0 ? `（第 ${lines.length} 行第 ${lines[lines.length - 1].length + 1} 列附近）` : ''}：${e.message}。常见原因：最后一项后面多了逗号、用了中文引号、公式里的反斜杠只写了一个（JSON 里要写 \\\\frac）`);
    return null;
  }
}
const story = readJSON('story.json');
if (!story) finish();
{ // 模板里的占位字没替换
  const raw = readFileSync(P('story.json'), 'utf8'), left = [...new Set(raw.match(/（(替换|作品名|藏处|一句话|每列不超过|从右往左|《书名)[^）]*）/g) || [])];
  if (left.length) err('story.json', `还有模板占位没替换：${left.slice(0, 6).join('、')}${left.length > 6 ? ` 等 ${left.length} 处` : ''}`);
}
{ // 画面上的字一律用简体：引《九章算术》、刘徽、祖冲之的原文时常照抄繁体
  const hant = hantInStory(story);
  if (hant.length) warn('繁体字', `剧本里 ${hant.length} 处有繁体（如「${hant.slice(0, 3).map(x => x.slice(0, 16)).join('」「')}」）：画面上的字要用简体，跑 node <skill>/tools/hans.mjs <片子目录> 一次转好（facts.md 照录原文，不动）；只有讲字形本身才保留繁体，在那一项写 "hant": "保留的理由"`);
}
// 公式解析器和播放器用同一份（engine/tex.js），这里只用来查写法
const texCtx = vm.createContext({});
vm.runInContext(`${readFileSync(path.join(here, '../engine/tex.js'), 'utf8')}\n;globalThis.texParse = texParse;`, texCtx);
const texParse = texCtx.texParse;

/* ───────── 主题、颜色 ───────── */
const THEMES = ['gold', 'blueprint', 'ice', 'paper', 'ink', 'qinglv', 'cinema'];
const theme = story.theme || 'gold';
if (!THEMES.includes(theme)) err('theme', `只能是 ${THEMES.join(' / ')}`);
const light = theme === 'ink' || theme === 'paper';
const PALETTE = light
  ? { red: '#9C2A22', blue: '#1F4E79', green: '#3A6436', purple: '#6A3D7A', gold: '#6E500E', teal: '#276262' }   // 浅色主题：标注的字也用这些颜色，在宣纸底上淡入到 95% 时对比度也要 ≥ 4.5（10-22 金色原来只有 3.2）
  : { red: '#F07A5F', blue: '#7FC4F0', green: '#8FD18A', purple: '#B38BD6', gold: '#E2BE6A', teal: '#5FD1C6' };
const color = (c, where) => {
  if (!c) return undefined;
  if (/^#[0-9a-f]{6}$/i.test(c)) return c;
  if (PALETTE[c]) return PALETTE[c];
  err(where, `颜色 ${c} 不认识，用 ${Object.keys(PALETTE).join(' / ')} 或 #RRGGBB`);
  return undefined;
};

/* ───────── 图片、事实账本 ───────── */
const assets = readJSON('assets.json', false)?.assets || [];
const factsMd = existsSync(P('facts.md')) ? readFileSync(P('facts.md'), 'utf8').replace(/(\d),(?=\d{3})/g, '$1') : null;
if (!factsMd) err('facts.md', '没有事实账本：片中作者自己写的数（365 天、23 人这类前提和常数）都要登记口径和出处');
const images = {};
function useImage(id, where, forPerson = false, imagined = false) {
  if (!id) return null;
  const a = assets.find(x => x.id === id || x.file === id || path.basename(x.file) === id);
  if (!a) { err(where, `图片 ${id} 没有登记在 assets.json（用 tools/image/ingest.mjs 登记）`); return null; }
  const bad = localImageProblem(dir, a.file);   // 只认片子目录里的本地图片：网址、绝对路径、..、指到目录外的链接、内容和扩展名对不上、超过 30 MB 都不行
  if (bad) { err(where, bad); return null; }
  if (a.ai && a.evidence === true) err(where, `${a.file} 是 AI 图，assets.json 里 evidence 要写 false`);
  if (forPerson && a.ai && !imagined) err(where, `${a.file} 是 AI 图，不能当真实人物的画像；改用搜来的真图，或者写 "imagined": true（会标“AI 想象”）`);
  images[a.id] = { file: a.file, ai: !!a.ai, cap: a.cap || (a.ai ? null : a.attribution || null), cap2: a.cap2 || null };
  return a.id;
}
const numbersIn = s => (String(s).match(/\d+(?:[.,]\d+)*/g) || []).map(n => n.replace(/(\d),(?=\d{3})/g, '$1'));
function ledger(s, where) {
  if (!factsMd) return;
  for (const n of numbersIn(s)) {
    const re = new RegExp(`(?<![\\d.])${n.replace(/\./g, '\\.')}(?!\\d|\\.\\d)`);
    if (!re.test(factsMd)) err(where, `「${s.trim()}」里的 ${n} 没有登记在 facts.md（算出来的数写成 {变量|格式} 就不用登记；作者自己定的前提、常数要写口径和出处）`);
  }
}

/* ───────── 变量：算式在这里算好 ───────── */
const VARS = {};
const FACTS = [], factKeys = new Set(), ticks = [];
for (const [name, expr] of Object.entries(story.vars || {})) {
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)) { err(`vars.${name}`, '变量名只用英文字母、数字、下划线，字母开头'); continue; }
  if (name in Object.prototype || ['pi', 'e', 'u', 't'].includes(name)) { err(`vars.${name}`, `${name} 是保留的名字（常数 pi、e，几何里的 u、t，或者 JavaScript 的内部名字），换一个`); continue; }
  try { VARS[name] = evaluate(String(expr), VARS); } catch (e) { err(`vars.${name}`, e.message); }
}
const valueOf = (body, where) => { // 变量名或算式
  const b = String(body).trim();
  try { return Object.prototype.hasOwnProperty.call(VARS, b) ? VARS[b] : evaluate(b, VARS); } catch (e) { err(where, `{${b}}：${e.message}`); return NaN; }
};
// 把 {名字|格式} 换成算出来的数：text 是换好的；plain 去掉了换进去的数（账本只查作者自己写的数）
function fill(str, where) {
  if (str === undefined || str === null) return { text: '', plain: '' };
  const marked = String(str).replace(/\{=?([^{}|]+?)(?:\|([^{}]*))?\}/g, (m, body, fmt) => {
    const v = valueOf(body, where);
    if (!Number.isFinite(v)) return m;
    let r;
    try { r = format(v, fmt || ''); } catch (e) { err(where, e.message); return m; }
    const key = `${body.trim()}|${fmt || ''}`;
    if (!factKeys.has(key)) { factKeys.add(key); FACTS.push({ say: `${body.trim()}${fmt ? `（${fmt}）` : ''} = ${r.text}`, calc: r.calc, shown: r.shown }); }
    return `\u0001${r.text}\u0002`;
  });
  return { text: marked.replace(/[\u0001\u0002]/g, ''), plain: marked.replace(/\u0001[^\u0002]*\u0002/g, ' ') };
}
// texOk：这一处按公式排的条件（几何角的标注），满足就不算露出公式记号
const say = (s, where, texOk) => {
  const f = fill(s, where); ledger(f.plain, where);
  const m = texOk && texOk.test(f.text) ? null : texMark(f.text);
  if (m) err(where, `「${f.text}」里的 ${m} 是公式记号，这里按普通文字显示，会原样露在画面上：${TEX_FIX}${texOk === ANGLE_TEX ? '（角的标注只有字母、数字、小数点和记号时才按公式排，别夹中文和 °）' : ''}`);
  return f.text;
};
// 公式：\val{名字|格式} 换成算出来的数（% 自动转义），再查写法
function texOf(src, where) {
  if (!src) return null;
  const s = String(src).replace(/\\val\{([^{}|]+?)(?:\|([^{}]*))?\}/g, (m, body, fmt) => {
    const f = fill(`{${body}${fmt ? '|' + fmt : ''}}`, where);
    return f.text.replace(/%/g, '\\%').replace(/,/g, '{,}');   // 千分位逗号写成 {,}，不当标点加空隙
  });
  try { texParse(s); } catch (e) { err(where, e.message); }
  return s;
}

/* ───────── 模拟：在这里用固定种子跑完，片子里只是播放结果 ───────── */
function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const SIMS = {
  birthday: (o, R) => { const days = o.days ?? 365, n = o.n ?? 23, seen = new Set(); for (let k = 0; k < n; k++) { const d = Math.floor(R() * days); if (seen.has(d)) return 1; seen.add(d); } return 0; },
  coin: (o, R) => +(R() < (o.p ?? 0.5)),
  dice: (o, R) => { const n = o.n ?? 2, need = o.sum ?? 7; let s = 0; for (let k = 0; k < n; k++) s += 1 + Math.floor(R() * 6); return +(s === need); },
  pi: (o, R) => { const x = R() * 2 - 1, y = R() * 2 - 1; return +(x * x + y * y <= 1); },
};
for (const [i, s0] of (story.scenes || []).entries()) { // 先把模拟跑完：后面任何一幕的字幕都能引用结果
  if (s0.type !== 'sim') continue;
  const where = `第 ${i + 1} 幕（sim）`, kind = s0.kind || 'birthday';
  if (!SIMS[kind]) { err(where, `kind 只能是 ${Object.keys(SIMS).join(' / ')}`); continue; }
  const trials = s0.trials ?? 1000, R = rng(s0.seed ?? 7);
  if (trials > 5000) err(where, 'trials 最多 5000（画面上一格一次）');
  s0._results = Array.from({ length: trials }, () => SIMS[kind](s0, R));
  const hits = s0._results.reduce((p, q) => p + q, 0), rate = kind === 'pi' ? (4 * hits) / trials : hits / trials;
  s0._rate = rate;
  if (s0.result) { if (Object.prototype.hasOwnProperty.call(VARS, s0.result)) err(where, `result 的名字 ${s0.result} 和 vars 重名`); else VARS[s0.result] = rate; }
}

/* ───────── 字幕与时间 ───────── */
const MAXC = 18;
function parseLine(l, where) {
  let zh, en, dur;
  if (typeof l === 'string') zh = l;
  else if (Array.isArray(l)) [zh, en] = l;
  else if (l && typeof l === 'object') ({ zh, en, dur } = l);
  if (!zh) { err(where, '字幕是空的'); zh = '…'; }
  const f = fill(zh, where);
  ledger(f.plain.replace(/[【】]/g, ''), where);
  const hl = [];
  zh = f.text.replace(/【([^】]+)】/g, (_, w) => { hl.push(w); return w; });
  const chars = [...zh.replace(/\s/g, '')].length;
  if (chars > MAXC) err(where, `「${zh}」${chars} 字，超过 ${MAXC} 字，拆成两句`);
  if (/TODO|XXX|待填|（替换/.test(zh)) err(where, `「${zh}」还是模板里的占位字`);
  for (const s of [zh, en]) { const m = s && texMark(s); if (m) err(where, `字幕「${s}」里的 ${m} 是公式记号，字幕按普通文字显示，会原样露在画面上：${TEX_FIX}`); }
  return { zh, en: en || undefined, hl, dur: dur ?? Math.min(6, Math.max(2.8, Math.round((1.2 + 0.2 * chars) * 10) / 10)) };
}
const PRE = { three: 0.6, hook: 0.6, formula: 0.5, plot: 0.6, bins: 0.5, pairs: 0.5, sim: 0.5, bars: 0.5, ladder: 0.6, geo: 0.5, image: 0.4, quote: 0.6, compare: 0.6, stat: 0.6, end: 0.6, custom: 0.4, title: 0 };
const POST = { three: 1.0, hook: 0.5, formula: 0.9, plot: 1.0, bins: 0.8, pairs: 0.9, sim: 1.0, bars: 1.0, ladder: 1.0, geo: 1.0, image: 0.5, quote: 0.8, compare: 0.9, stat: 0.8, end: 1.6, custom: 0.5, title: 0 };
const DERIV = ['formula', 'plot', 'bins', 'pairs', 'sim', 'ladder', 'geo', 'three'];   // 推导、演示类的幕：前提（assume）默认在这些幕的左上角上屏
const TYPES = Object.keys(PRE);
const scenesIn = story.scenes || [];
const EMBED = !!story.embedded;   // 嵌在统一剧本（film.json）里的一段：片名、片尾、钩子、片长这些整片要求由统一流程查
if (!scenesIn.length) err('scenes', '一幕也没有');
if (!EMBED && !scenesIn.some(s => s.type === 'title')) err('scenes', '缺片名幕（{ "type": "title" }），配乐的重拍落在这里');
if (!EMBED && scenesIn[scenesIn.length - 1]?.type !== 'end') err('scenes', '最后一幕要是 { "type": "end" }（留题和参考）');
if (!EMBED && scenesIn[0] && scenesIn[0].type !== 'hook' && !scenesIn[0].guess && !scenesIn[0].big) warn('scenes', '第一幕建议是 hook（钩子），先抛问题再出片名');   // 3D 开场带猜题、大字的也算钩子

/* ───────── 前提、教材口径 ───────── */
if (story.assume !== undefined && !Array.isArray(story.assume)) err('assume', '写成数组：["一年按 365 天", "每天出生的可能性一样"]');
const assume = Array.isArray(story.assume) ? story.assume.map((a, k) => say(a, `assume 第 ${k + 1} 条`)) : [];
assume.forEach(a => { if ([...a].length > 20) err('assume', `「${a}」超过 20 字：前提写短句，细节写进卡片或 facts.md`); });
if (assume.length && [...`前提：${assume.join(' · ')}`].length > 58) err('assume', `前提一共 ${[...assume.join('')].length} 字，一行放不下：挑最要紧的两三条，其余放进讲边界那一幕的卡片`);
if (story.assume === undefined && Object.keys(story.vars || {}).length)
  warn('assume', '算出来的数靠哪些前提（一年几天、取什么近似、在什么条件下成立）？写进 "assume": [...]，会在推导、演示的幕左上角上屏；纯数学推导没有前提就写 "assume": []');
if (story.textbook !== undefined && typeof story.textbook !== 'string') err('textbook', '写一句教材口径，如 "人教版《数学》七年级上册 2.3 有理数的乘方"');
const textbook = typeof story.textbook === 'string' ? story.textbook : '';
const SOURCES = [];   // 统计图表旁标的数据来源：质检查它们在画面上出现过，交付说明列出来

const niceStep = span => { const r = span / 5, p = 10 ** Math.floor(Math.log10(r)), m = r / p; return (m < 1.5 ? 1 : m < 3 ? 2 : m < 7 ? 5 : 10) * p; };
const ticksOf = (a, b, step) => { const out = [], s = step || niceStep(b - a); for (let v = Math.ceil(a / s - 1e-9) * s; v <= b + 1e-9; v += s) out.push(+v.toFixed(10)); return out; };

/* ───────── 几何作图（geo）：点、线段、射线、直线、多边形、圆和圆弧、角和直角记号、等长记号、曲线、文字；动点由 u（0→1）带着走 ───────── */
// 直线写 through（"line" 已经用来写第几句字幕出现）
const GEO_KINDS = ['seg', 'ray', 'through', 'poly', 'circle', 'arc', 'angle', 'right', 'ticks', 'curve', 'text', 'point'];
const GEO_POS = ['above', 'below', 'left', 'right', 'ne', 'nw', 'se', 'sw'];
function geoOf(s0, s, W, { at, lineAt, span }) {
  const where = W, US = Array.from({ length: 121 }, (_, k) => k / 120);
  const mv = s0.move ? span(s0.move, `${where}move`) : null;
  const hasU = e => typeof e === 'string' && /(^|[^A-Za-z0-9_.])u(?![A-Za-z0-9_(])/.test(e);
  const num = (e, w2, extra) => {
    if (typeof e === 'number') return e;
    try { const v = evaluate(String(e), { ...VARS, ...(extra || {}) }); if (!Number.isFinite(v)) throw new Error(`算出来是 ${v}`); return v; }
    catch (er) { err(w2, `「${e}」：${er.message}`); return NaN; }
  };
  const sample = (ex, ey, w2) => { const out = []; for (const u of US) { const x = num(ex, w2, { u }), y = num(ey, w2, { u }); if (!Number.isFinite(x) || !Number.isFinite(y)) return null; out.push([+x.toFixed(5), +y.toFixed(5)]); } return out; };
  // 点
  const pts = {};
  for (const [name, def] of Object.entries(s0.points || {})) {
    const w2 = `${where}点 ${name}`, o = Array.isArray(def) ? { at: def } : (def || {});
    if (!/^[A-Za-z][A-Za-z0-9_]*['′]*$/.test(name)) err(w2, '点名用英文字母开头，如 A、B1、O′');
    if (!Array.isArray(o.at) || o.at.length !== 2) { err(w2, '写成 [x, y]，或 { "at": [x, y], "label": "O′", "pos": "below", "hide": true }'); continue; }
    if (o.pos && !GEO_POS.includes(o.pos)) err(w2, `pos 只能是 ${GEO_POS.join(' / ')}`);
    const moving = o.at.some(hasU);
    if (moving && !mv) err(w2, '坐标里用了 u（动点）：这一幕要写 "move": { "lines": [起, 止] }，u 在这几句字幕里从 0 走到 1');
    if (typeof o.label === 'string' && /[{}]/.test(o.label)) err(w2, `label「${o.label}」：点的 label 只写点名，不替换 {变量}；要在点旁边写数，加一个文字 { "text": "${o.label}", "at": "${name}", "pos": "above" }`);
    else if (typeof o.label === 'string' && !POINT_TEX.test(o.label) && texMark(o.label)) err(w2, `label「${o.label}」里的 ${texMark(o.label)} 是公式记号，点名只有 A、B1、A_1、O′ 这种简单写法按公式排，别的会原样露在画面上：${TEX_FIX}`);
    const p = { label: o.label === undefined ? name.replace(/'/g, '′') : String(o.label), pos: o.pos || null, hide: !!o.hide };
    if (moving) { const path = sample(o.at[0], o.at[1], w2); if (path) p.path = path; else continue; }
    else { const xy = [num(o.at[0], w2), num(o.at[1], w2)]; if (!xy.every(Number.isFinite)) continue; p.xy = xy; }
    pts[name] = p;
  }
  const need = (n, w2) => { if (!(n in pts)) { err(w2, `点 ${n} 没有在 points 里定义`); return false; } return true; };
  const radius = (r, w2) => Array.isArray(r) ? (need(r[0], w2) && need(r[1], w2) && pts[r[0]].xy && pts[r[1]].xy ? Math.hypot(pts[r[0]].xy[0] - pts[r[1]].xy[0], pts[r[0]].xy[1] - pts[r[1]].xy[1]) : (err(w2, 'r 写两点时，两个点都要是定点'), NaN)) : num(r, w2);
  // 图形
  const shapes = (s0.shapes || []).map((g, k) => {
    const w2 = `${where}第 ${k + 1} 个图形`, kind = GEO_KINDS.find(x => x in g);
    if (!kind) { err(w2, `要写其中一种：${GEO_KINDS.join(' / ')}（如 { "seg": ["A", "B"], "line": 1 }）`); return null; }
    const o = { kind, t: at(g.line, w2), dur: g.dur ?? ({ circle: 1.4, arc: 1.0, curve: 1.6, poly: 1.2 }[kind] || 0.8), color: color(g.color, `${w2}.color`), hl: !!g.hl, dash: !!g.dash, w: g.width };
    if (g.until) o.until = +(lineAt(g.until, w2) - 0.1).toFixed(2);
    const two = ['seg', 'ray', 'through', 'ticks'], three = ['angle', 'right'];
    if (two.includes(kind)) { const v = g[kind]; if (!Array.isArray(v) || v.length !== 2) { err(w2, `${kind} 写两个点：["A", "B"]`); return null; } if (!v.every(n => need(n, w2))) return null; o.p = v; }
    if (three.includes(kind)) { const v = g[kind]; if (!Array.isArray(v) || v.length !== 3) { err(w2, `${kind} 写三个点，顶点在中间：["B", "A", "C"]`); return null; } if (!v.every(n => need(n, w2))) return null; o.p = v; }
    if (kind === 'poly') { const v = g.poly; if (!Array.isArray(v) || v.length < 3) { err(w2, 'poly 至少写三个点'); return null; } if (!v.every(n => need(n, w2))) return null; o.p = v; if (g.fill) o.fill = g.fill === true ? true : color(g.fill, `${w2}.fill`); }
    if (kind === 'circle' || kind === 'arc') {
      if (!need(g[kind], w2)) return null;
      o.c = g[kind]; o.r = radius(g.r, w2);
      if (!(o.r > 0)) { err(w2, 'r 写正数、算式，或两个点 ["O", "A"]（取两点的距离）'); return null; }
      if (kind === 'arc') { o.from = num(g.from ?? 0, w2); o.to = num(g.to ?? 90, w2); }
    }
    if (kind === 'ticks') o.n = Math.max(1, Math.min(3, g.n || 1));
    if (kind === 'curve') {
      const c = g.curve || {}, tr = c.t || [0, 1];
      if (!c.x || !c.y) { err(w2, 'curve 写 { "x": "算式", "y": "算式", "t": [起, 止] }，算式里的参数用 t'); return null; }
      const a = num(tr[0], w2), b = num(tr[1], w2), out = [];
      for (let i = 0; i <= 240; i++) { const tv = a + ((b - a) * i) / 240, x = num(c.x, w2, { t: tv }), y = num(c.y, w2, { t: tv }); if (!Number.isFinite(x) || !Number.isFinite(y)) return null; out.push([+x.toFixed(5), +y.toFixed(5)]); }
      o.pts = out; if (g.fill) o.fill = g.fill === true ? true : color(g.fill, `${w2}.fill`);
    }
    if (kind === 'text' || kind === 'point') {
      const atp = kind === 'point' ? g.point : g.at;
      if (typeof atp === 'string') { if (!need(atp, w2)) return null; o.at = atp; }
      else if (Array.isArray(atp) && atp.length === 2) o.xy = [num(atp[0], w2), num(atp[1], w2)];
      else { err(w2, kind === 'point' ? 'point 写点名："A"' : 'text 要写 at：点名 "A" 或坐标 [x, y]'); return null; }
      if (kind === 'text') { o.text = say(g.text || '', w2); if ([...o.text].length > 14) err(w2, `「${o.text}」超过 14 字`); o.size = g.size; }
      o.pos = g.pos || (kind === 'text' ? 'above' : null);
      if (o.pos && !GEO_POS.includes(o.pos)) err(w2, `pos 只能是 ${GEO_POS.join(' / ')}`);
    }
    if (kind === 'angle' && g.pos) { if (!['inside', 'outside'].includes(g.pos)) err(w2, '角的标注 pos 只能是 inside（角里）/ outside（顶点外侧）；不写就自动挑'); else o.pos = g.pos; }
    if (g.label !== undefined) { o.label = say(String(g.label), `${w2}.label`, kind === 'angle' ? ANGLE_TEX : null); if ([...o.label].length > 14) err(w2, `标注「${o.label}」超过 14 字`); }
    if (g.side) { if (!['left', 'right', 'above', 'below'].includes(g.side)) err(w2, 'side 只能是 left / right / above / below'); o.side = g.side; }
    if (g.trail) { if (kind !== 'seg' || !o.p.some(n => pts[n]?.path)) err(w2, 'trail 只给端点在动的线段用（画出它扫过的地方）'); else o.trail = true; }
    ticks.push(+(o.t + o.dur).toFixed(2));
    return o;
  }).filter(Boolean);
  if (!shapes.length) err(where, 'geo 幕要写 shapes：[{ "seg": ["A", "B"], "line": 1 }, …]（写法见 references/story-format.md 的“几何作图”）');
  // 取景：所有点、动点走过的地方、曲线、圆，四周留一点边；也可以手写 view: [x0, x1, y0, y1]
  let view = s0.view;
  if (view !== undefined && !(Array.isArray(view) && view.length === 4 && view.every(v => Number.isFinite(num(v, `${where}view`))))) { err(`${where}view`, '写成 [x0, x1, y0, y1]'); view = undefined; }
  if (view) view = view.map(v => num(v, `${where}view`));
  else {
    const xs = [], ys = [], add = ([x, y]) => { xs.push(x); ys.push(y); };
    for (const p of Object.values(pts)) (p.path || [p.xy]).forEach(add);
    for (const g of shapes) { if (g.pts) g.pts.forEach(add); if (g.xy) add(g.xy); if (g.r && pts[g.c]?.xy) { const [cx, cy] = pts[g.c].xy; add([cx - g.r, cy - g.r]); add([cx + g.r, cy + g.r]); } }
    if (xs.length) {
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), pad = 0.08 * Math.max(x1 - x0, y1 - y0, 1e-9);
      view = [x0 - pad, x1 + pad, y0 - pad, y1 + pad];
    } else view = [0, 1, 0, 1];
  }
  if (!(view[1] > view[0] && view[3] > view[2])) err(`${where}view`, '范围是空的：点都叠在一起了？');
  else { // 看得见的图只占取景不到四成时提醒（10-22 Ge1B 方井口只有约 120 像素宽）：取景被没用上的隐藏点、或者手写的大 view 撑大了
    const used = new Set(shapes.flatMap(g => [...(g.p || []), g.c, g.at].filter(n => typeof n === 'string')));
    const xs = [], ys = [], add = ([x, y]) => { xs.push(x); ys.push(y); };
    for (const [n, p] of Object.entries(pts)) if (!p.hide || used.has(n)) (p.path || [p.xy]).forEach(add);
    for (const g of shapes) { if (g.pts) g.pts.forEach(add); if (g.xy) add(g.xy); if (g.r && pts[g.c]?.xy) { const [cx, cy] = pts[g.c].xy; add([cx - g.r, cy - g.r]); add([cx + g.r, cy + g.r]); } }
    const fill = xs.length ? Math.max((Math.max(...xs) - Math.min(...xs)) / (view[1] - view[0]), (Math.max(...ys) - Math.min(...ys)) / (view[3] - view[2])) : 1;
    if (fill < 0.4) {
      const spare = Object.entries(pts).filter(([n, p]) => p.hide && !used.has(n)).map(([n]) => n);
      warn(`${where}取景`, `看得见的图只占取景的 ${Math.round(fill * 100)}%，画出来会很小：${s0.view ? '手写的 view 比图大很多，收小到刚好框住图' : `没被图形用到的隐藏点 ${spare.join('、')} 把取景撑大了，删掉或挪近`}（取景要框住这一幕所有的点）`);
    }
  }
  const note = s0.note ? say(s0.note, `${where}note`) : '';
  return { pts, shapes, view, note, move: mv ? [+mv[0].toFixed(2), +mv[1].toFixed(2)] : null, ease: s0.move?.ease || 'inout' };
}

/* ───────── 3D（three）：天空、地面、太阳、人、光线、轴线、光锥、彩虹带、雨滴、球、折线、角度弧、标注；镜头和太阳按字幕走关键帧 ───────── */
const T3_KINDS = ['person', 'rays', 'axis', 'cone', 'bow', 'rain', 'sphere', 'line3', 'arc', 'orbit', 'mark', 'text'];
const T3_SKY = ['dusk', 'day', 'space'];
function threeOf(s0, s, W, { at, lineAt, span }) {
  const where = W, US = Array.from({ length: 121 }, (_, k) => k / 120);
  const mv = s0.move ? span(s0.move, `${where}move`) : null;
  const hasU = e => typeof e === 'string' && /(^|[^A-Za-z0-9_.])u(?![A-Za-z0-9_(])/.test(e);
  const num = (e, w2, extra) => {
    if (typeof e === 'number') return e;
    try { const v = evaluate(String(e), { ...VARS, ...(extra || {}) }); if (!Number.isFinite(v)) throw new Error(`算出来是 ${v}`); return v; }
    catch (er) { err(w2, `「${e}」：${er.message}`); return NaN; }
  };
  const vec = (v, w2) => {
    if (!Array.isArray(v) || v.length !== 3) { err(w2, '写成 [x, y, z]'); return [0, 0, 0]; }
    if (v.some(hasU)) { // 动点：坐标里用了 u，u 在 move 那几句字幕里从 0 走到 1（月亮绕地球、东西落下）
      if (!mv) { err(w2, '坐标里用了 u（动点）：这一幕要写 "move": { "lines": [起, 止] }，u 在这几句字幕里从 0 走到 1'); return [0, 0, 0]; }
      return { path: US.map(u => v.map(x => +num(x, w2, { u }).toFixed(4))) };
    }
    return v.map(x => num(x, w2));
  };
  const dir = (d, w2) => {
    if (d === 'antisun' || d === 'sun') return d;
    if (Array.isArray(d)) { const v = vec(d, w2); if (Math.hypot(...v) < 1e-9) err(w2, '方向不能是 [0, 0, 0]'); return v; }
    err(w2, '方向写 antisun（背向太阳）、sun（朝太阳）或 [x, y, z]'); return 'antisun';
  };
  const names = new Set(Object.keys(s0.points || {}));
  for (const o of s0.objects || []) if (o && typeof o.person === 'string') names.add(o.person);
  const ref = (r, w2) => { // 点：[x, y, z]、点名、人名，或 { "from": 点, "dir": 方向, "len": 长度 }
    if (Array.isArray(r)) return vec(r, w2);
    if (typeof r === 'string') { if (!names.has(r)) err(w2, `点 ${r} 没有定义：写进 points，或者是某个 person 的名字`); return r; }
    if (r && typeof r === 'object' && r.from !== undefined) return { from: ref(r.from, w2), dir: dir(r.dir ?? 'antisun', w2), len: num(r.len ?? 10, w2) };
    err(w2, '点写成 [x, y, z]、点名，或 { "from": "你", "dir": "antisun", "len": 60 }'); return [0, 0, 0];
  };
  const pts = {};
  for (const [k, v] of Object.entries(s0.points || {})) pts[k] = ref(v, `${where}点 ${k}`);
  // 关键帧：第一帧不写 line（起点）；后面的写 line，从这句字幕开始变，到这句结束（或 dur 秒后）变到位
  const keys = (list, w2, pick) => (list || []).map((k, i) => {
    const w3 = `${w2}第 ${i + 1} 个关键帧`;
    if (i === 0 && k.line) err(w3, '第一个关键帧是起点，不写 line');
    if (i > 0 && !k.line) err(w3, '要写 line（从第几句字幕开始变）');
    const t0 = i === 0 ? -1 : lineAt(k.line, w3) ?? s.t0, t1 = i === 0 ? -1 : (k.dur ? t0 + k.dur : (lineAt(k.line, w3, true) ?? t0 + 2));
    return { t0: +t0.toFixed(2), t1: +Math.max(t0 + 0.3, t1).toFixed(2), ...pick(k, w3) };
  });
  const sunIn = Array.isArray(s0.sun) ? s0.sun : [s0.sun || { elev: 20 }];
  const sun = keys(sunIn, `${where}sun `, (k, w3) => ({ elev: num(k.elev ?? 20, w3), az: num(k.az ?? 0, w3) }));
  if (!Array.isArray(s0.camera) || !s0.camera.length) err(where, '要写 camera：[{ "pos": [x, y, z], "look": [x, y, z], "fov": 55 }, { "line": 2, "pos": …, "look": … }]');
  const cam = keys(s0.camera, `${where}camera `, (k, w3) => ({ pos: ref(k.pos ?? [0, 2, 10], w3), look: ref(k.look ?? [0, 0, 0], w3), fov: num(k.fov ?? 55, w3) }));
  const sky = typeof s0.sky === 'string' || !s0.sky ? { preset: s0.sky || 'dusk' } : { preset: s0.sky.preset || 'dusk', top: s0.sky.top, hor: s0.sky.hor };
  if (!T3_SKY.includes(sky.preset)) err(`${where}sky`, `sky 只能是 ${T3_SKY.join(' / ')}，或 { "top": "#RRGGBB", "hor": "#RRGGBB" }`);
  const ground = s0.ground === false ? null : { color: s0.ground?.color, opacity: s0.ground?.opacity ?? 1 };
  const objs = [];
  (s0.objects || []).forEach((o, k) => {
    const w2 = `${where}第 ${k + 1} 个物体`;
    const kinds = T3_KINDS.filter(x => o && o[x] !== undefined);
    if (kinds.length !== 1) { err(w2, `要写其中一种：${T3_KINDS.join(' / ')}`); return; }
    const kind = kinds[0], v = o[kind], g = { kind, t: at(o.line, w2, s.t0 + 0.3) };
    if (o.until !== undefined) { const u = lineAt(o.until, w2); if (u !== null && u <= g.t) err(w2, `until 写的第 ${o.until} 句不在出现的那句之后`); g.until = u; }
    if (o.color) g.color = color(o.color, w2);
    if (o.opacity !== undefined) g.opacity = num(o.opacity, w2);
    if (o.label) g.label = say(o.label, w2);
    if (o.labelLine) { g.labelLine = o.labelLine; g.labelT = at(o.labelLine, w2); }
    if (o.pos) { if (!['above', 'below', 'left', 'right'].includes(o.pos)) err(w2, 'pos 只能是 above / below / left / right'); g.pos = o.pos; }
    if (o.size) g.size = num(o.size, w2);
    if (o.clip) { if (o.clip !== 'ground') err(w2, 'clip 只能写 "ground"（切掉地面以下的部分）'); g.clip = 'ground'; }
    if (o.ghost) g.ghost = num(o.ghost, w2);
    if (o.ghostUntil) { if (!o.ghost) err(w2, 'ghostUntil 要和 ghost 一起写'); g.ghostUntil = lineAt(o.ghostUntil, w2); }
    if (o.width) g.width = num(o.width, w2);
    if (o.draw) { const d = o.draw.lines ? [lineAt(o.draw.lines[0], w2), lineAt(o.draw.lines[1], w2, true)] : [lineAt(o.draw.line, w2), lineAt(o.draw.line, w2, true)]; g.draw = [+(d[0] + 0.2).toFixed(2), +(d[1] - 0.2).toFixed(2)]; }
    if (kind === 'person') { if (typeof v !== 'string') err(w2, 'person 写人的名字，如 "你"；脚的位置写 at'); g.name = v; g.at = vec(o.at ?? [0, 0, 0], w2); if (o.height) g.height = num(o.height, w2); }
    else if (kind === 'rays') { g.n = Math.max(1, Math.min(15, Math.round(num(v, w2)))); g.around = ref(o.around ?? [0, 1, 0], w2); g.spread = num(o.spread ?? 4, w2); g.len = num(o.len ?? 60, w2); }
    else if (kind === 'axis') { g.from = ref(v.from, w2); g.dir = dir(v.dir ?? 'antisun', w2); g.len = num(v.len ?? 50, w2); g.dash = v.dash ?? true; }
    else if (kind === 'cone') { g.apex = ref(v.apex, w2); g.axis = dir(v.axis ?? 'antisun', w2); g.angle = num(v.angle, w2); g.len = num(v.len ?? 50, w2); if (!(g.angle > 0 && g.angle < 90)) err(w2, 'angle 是半顶角，在 0–90 度之间'); }
    else if (kind === 'bow') { g.apex = ref(v.apex, w2); g.axis = dir(v.axis ?? 'antisun', w2); g.inner = num(v.inner, w2); g.outer = num(v.outer, w2); g.dist = num(v.dist ?? 50, w2); if (!(g.outer > g.inner)) err(w2, 'outer 要比 inner 大（度）'); }
    else if (kind === 'rain') {
      g.n = Math.round(num(v.n ?? 4000, w2)); if (!(g.n >= 1 && g.n <= 30000)) err(w2, 'n（雨滴个数）在 1–30000 之间');
      g.box = Array.isArray(v.box) && v.box.length === 6 ? v.box.map(x => num(x, w2)) : (err(w2, 'box 写成 [x0, x1, y0, y1, z0, z1]'), [0, 1, 0, 1, 0, 1]);
      g.seed = num(v.seed ?? 7, w2); if (v.size) g.size = num(v.size, w2); if (v.dim !== undefined) g.dim = num(v.dim, w2);
      g.glow = (Array.isArray(o.glow) ? o.glow : o.glow ? [o.glow] : []).map((gl, j) => {
        const w3 = `${w2}glow 第 ${j + 1} 个`;
        const r = { apex: ref(gl.apex, w3), axis: dir(gl.axis ?? 'antisun', w3), inner: num(gl.inner, w3), outer: num(gl.outer, w3), t: at(gl.line, w3, g.t) };
        if (gl.until !== undefined) r.until = lineAt(gl.until, w3);
        if (gl.color) r.color = color(gl.color, w3);
        if (!(r.outer > r.inner)) err(w3, 'outer 要比 inner 大（度）');
        return r;
      });
    }
    else if (kind === 'sphere') { g.at = ref(v, w2); g.r = num(o.r ?? 1, w2); }
    else if (kind === 'line3') { if (!Array.isArray(v) || v.length < 2) err(w2, 'line3 写两个以上的点：["A", "B"]'); g.points = (v || []).map(p => ref(p, w2)); }
    else if (kind === 'arc') { g.at = ref(v.at, w2); g.axis = dir(v.axis ?? 'antisun', w2); g.angle = num(v.angle, w2); g.r = num(v.r ?? 5, w2); }
    else if (kind === 'orbit') { g.center = ref(v.center, w2); g.normal = dir(v.normal ?? [0, 1, 0], w2); g.r = num(v.r ?? 5, w2); if (!(g.r > 0)) err(w2, 'r（半径）要大于 0'); }
    else if (kind === 'mark') g.at = ref(v, w2);
    else if (kind === 'text') { g.text = say(v, w2); g.at = ref(o.at, w2); }
    objs.push(g);
  });
  if (!objs.length) warn(where, 'three 幕里一个物体也没有');
  const note = s0.note ? say(s0.note, `${where}note`) : '';
  if (!note) warn(where, '3D 镜头要写 note（如“示意图，未按比例”）：3D 画得再像也是示意，观众会把它当成真的样子');
  return { sky, ground, fog: s0.fog ? vec([...s0.fog, 0], `${where}fog`).slice(0, 2) : undefined, sun, cam, pts, objs, note, custom3d: s0.custom3d || null,
    move: mv ? { t0: +mv[0].toFixed(2), t1: +mv[1].toFixed(2), ease: s0.move.ease || 'inout' } : null };
}

let t = 0;
const out = [], subs = [];
scenesIn.forEach((s0, i) => {
  const W = `第 ${i + 1} 幕（${s0.type || '?'}${s0.id ? ' ' + s0.id : ''}）`;
  if (!TYPES.includes(s0.type)) { err(W, `type 只能是 ${TYPES.join(' / ')}`); return; }
  const type = s0.type, s = { i, id: s0.id || `s${i + 1}`, type };
  const lines = (s0.lines || []).map((l, k) => parseLine(l, `${W}第 ${k + 1} 句字幕`));
  if (type === 'title' && lines.length) warn(W, '片名幕不放字幕，重拍时让画面说话');
  if (!lines.length && !['title', 'end'].includes(type) && !s0.dur) err(W, '没有字幕时要写 dur（这一幕几秒）');
  s.t0 = t;
  let cur = i === 0 ? 0.8 : t + PRE[type];
  s.lines = lines.map(l => { const a = cur, b = cur + l.dur; cur = b + 0.25; return { a: +a.toFixed(2), b: +b.toFixed(2), zh: l.zh, en: l.en, hl: l.hl }; });
  const body = lines.length ? cur - 0.25 - t : 0;
  const dur = type === 'title' ? (s0.dur ?? 4.2) : Math.max(s0.dur ?? (type === 'end' ? 7 : 0), body + POST[type] + (s0.hold ?? 0));
  s.t1 = +(t + dur).toFixed(2);
  t = s.t1;
  const lineAt = (n, where, end = false) => { // 第 n 句字幕开始（end：结束）的时刻
    if (n === undefined || n === null) return null;
    if (!Number.isInteger(n) || n < 1 || n > s.lines.length) { err(where, `第 ${n} 句不存在（这一幕有 ${s.lines.length} 句）`); return s.t0; }
    return end ? s.lines[n - 1].b : s.lines[n - 1].a;
  };
  const span = (o, where) => { // { line } 或 { lines: [n, m] } → [起, 止]；都没写就是整幕的字幕
    if (o && o.lines) return [lineAt(o.lines[0], where) + 0.2, lineAt(o.lines[1], where, true) - 0.3];
    if (o && o.line) return [lineAt(o.line, where) + 0.2, lineAt(o.line, where, true) - 0.3];
    return [(s.lines[0]?.a ?? s.t0 + 0.3) + 0.2, (s.lines[s.lines.length - 1]?.b ?? s.t1 - 0.5) - 0.3];
  };
  const at = (n, where, dflt) => +((n ? lineAt(n, where) : dflt ?? (s.lines[0]?.a ?? s.t0 + 0.3)) + 0.15).toFixed(2);
  if (s0.image) s.image = useImage(s0.image, `${W}image`, false);
  s.bg = s.image ? 'image' : 'plain';
  if (s0.kb) s.kb = s0.kb;
  if (s0.accent) s.accent = true;
  if (s0.custom) s.custom = s0.custom;
  if (type === 'custom' && !s0.custom) err(W, 'custom 幕要写 "custom": "函数名"，函数写在片子目录的 custom.js 里');
  if (type === 'quote' || type === 'compare') s.dim = s.bg === 'image' ? 0.8 : 0;
  if (assume.length && (s0.assume ?? DERIV.includes(type)) && type !== 'title') s.assume = true;   // 左上角挂一行“前提：…”

  // until（到第几句收起）要在出现的那句之后，不然这样东西一出来就没了，或者根本看不见
  for (const [k, o0] of [['tex', s0.tex], ['big', s0.big], ['guess', s0.guess], ['crowd', s0.crowd], ['card', s0.card]]) {
    const o = o0 && typeof o0 === 'object' ? o0 : null;
    if (o && o.until !== undefined && Number.isInteger(o.until) && o.until <= (o.line || 1)) err(`${W}${k}`, `until 写的第 ${o.until} 句不在出现的那句（第 ${o.line || 1} 句）之后：它一出来就会收起。until 至少写第 ${(o.line || 1) + 1} 句，不用收起就删掉 until`);
  }
  // 任何一幕都能带：一行公式（tex，放在画面上方）、一句大字（big）、一张卡片（card）、一道猜题（guess）
  if (s0.tex) {
    const o = typeof s0.tex === 'string' ? { tex: s0.tex } : s0.tex;
    s.tex = { src: texOf(o.tex, `${W}tex`), t: at(o.line, `${W}tex`), pos: o.pos || 'top', ...(o.until ? { until: +(lineAt(o.until, `${W}tex`) - 0.1).toFixed(2) } : {}) };
    ticks.push(s.tex.t);
  }
  if (s0.big) {
    const o = typeof s0.big === 'string' ? { text: s0.big } : s0.big, text = say(o.text, `${W}big`);
    if ([...text].length > 14) err(`${W}big`, `「${text}」超过 14 字`);
    s.big = { text, sub: o.sub ? say(o.sub, `${W}big.sub`) : '', t: at(o.line, `${W}big`), color: color(o.color, `${W}big.color`), ...(o.until ? { until: +(lineAt(o.until, `${W}big`) - 0.1).toFixed(2) } : {}) };
  }
  if (s0.guess) {
    const g = s0.guess, where = `${W}guess`, opts = g.options || [];
    if (opts.length < 2 || opts.length > 4) err(where, 'options 写 2–4 个选项');
    if (!Number.isInteger(g.answer) || g.answer < 1 || g.answer > opts.length) err(where, `answer 写第几个选项是对的（1–${opts.length}）`);
    s.guess = { q: say(g.q || '', where), options: opts.map(o => say(o, where)), answer: g.answer, t: at(g.line, where), reveal: g.reveal ? at(g.reveal, where) : null, ...(g.until ? { until: +(lineAt(g.until, where) - 0.1).toFixed(2) } : {}) };
    opts.forEach(o => { if ([...say(o, where)].length > 8) err(where, `选项「${o}」超过 8 字`); });
    if (s.guess.reveal) ticks.push(s.guess.reveal);
  }
  if (s0.crowd) { // 一群人：钩子里“一个班 50 个人”
    const c = typeof s0.crowd === 'number' ? { n: s0.crowd } : s0.crowd, where = `${W}crowd`;
    if (!(c.n >= 2 && c.n <= 100)) err(where, 'n 写 2–100 个人');
    s.crowd = { n: c.n, t: at(c.line, where), top: !!s0.guess, moveAt: s0.guess ? at(s0.guess.line, where) : null, dim: c.dimLine ? at(c.dimLine, where) : null, ...(c.until ? { until: +(lineAt(c.until, where) - 0.1).toFixed(2) } : {}) };
  }
  if (s0.card) {
    const c = s0.card, where = `${W}card`, side = c.side || 'right', ct = at(c.line, where);
    if (!['left', 'right', 'center'].includes(side)) err(where, 'side 只能是 left / right / center（center 只给 info 卡）');
    if (c.type === 'quote') {
      if (!Array.isArray(c.text) || !c.text.length) err(where, 'quote 卡片要写 text：["第一列", "第二列"]（每列不超过 10 字，从右往左读）');
      else if (c.text.some(x => [...x].length > 10)) err(where, '竖排引文每列不超过 10 字');
      if (!c.src) err(where, '引文要写出处 src');
      s.card = { type: 'quote', side, t: ct, cols: c.text || [], src: c.src || '', seal: c.seal };
    } else if (c.type === 'portrait' || c.type === 'picture') {
      const id = useImage(c.image, where, c.type === 'portrait', !!c.imagined);
      if (c.type === 'portrait' && !c.cap) err(where, '画像要写图注 cap（人名、作者、藏处）');
      s.card = { type: c.type, side, t: ct, image: id, cap: c.cap, cap2: c.cap2, ...(c.imagined ? { aiTag: 'AI 想象' } : {}) };
    } else if (c.type === 'info') {
      const ls = (c.lines || []).map(x => say(x, where));
      ls.forEach(x => { if ([...x].length > 16) err(where, `「${x}」超过 16 字`); });
      s.card = { type: 'info', side, t: ct, title: say(c.title || '', where), lines: ls };
      if (c.until) s.card.until = +(lineAt(c.until, where) - 0.1).toFixed(2);   // 到第几句收起（腾出画面给后面的大字）
    } else err(where, 'card.type 只能是 quote / portrait / picture / info');
  }

  // 各类画面
  if (type === 'formula' || (type === 'geo' && s0.steps)) {
    const steps = s0.steps || [];
    if (!steps.length) err(W, 'formula 幕要写 steps：[{ "tex": "…", "line": 1 }, …]');
    if (steps.length > 6) err(W, '一幕最多 6 步推导；多了拆成两幕');
    s.formula = { mode: s0.mode === 'replace' ? 'replace' : 'stack', steps: steps.map((st, k) => {
      const where = `${W}第 ${k + 1} 步`, o = typeof st === 'string' ? { tex: st } : st;
      const tt = o.line ? at(o.line, where) : +((s.lines[Math.min(k, s.lines.length - 1)]?.a ?? s.t0 + 0.4 + k) + 0.15).toFixed(2);
      ticks.push(tt);
      return { tex: texOf(o.tex, where), t: tt, note: o.note ? say(o.note, where) : '', size: o.size };
    }) };
    // 推导的节奏：每一步擦出来以后，至少要单独停 1.5 秒（最后一步 2 秒）观众才看得清；同一句字幕里接连出两步就太赶了
    const fs = s.formula.steps, LEAD = 0.6, REVEAL = 0.7;
    fs.forEach((st, k) => {
      const last = k === fs.length - 1, end = last ? s.t1 - 0.35 : fs[k + 1].t - LEAD, show = end - (st.t + REVEAL), need = last ? 2 : 1.5;
      if (show + 1e-9 < need) err(`${W}第 ${k + 1} 步`, `完整显示只有 ${Math.max(0, show).toFixed(1)} 秒就${last ? '换场了' : '被下一步顶开'}（至少 ${need} 秒才看得清）。`
        + (last ? '这一步后面再配一句字幕，或者这一幕加 "hold": 1.5' : (fs[k + 1].t - st.t < 0.5 ? '它和下一步在同一句字幕里出现：给下一步单独配一句（line 写后一句），或者把两步合成一行' : '这句字幕太短：多说半句，或者给下一步换到后一句')));
    });
  }
  if (type === 'geo') s.geo = geoOf(s0, s, W, { at, lineAt, span });
  if (type === 'three') s.three = threeOf(s0, s, W, { at, lineAt, span });
  if (type === 'plot') {
    const where = `${W}plot`, v = s0.var || 'x', pnum = (e, w2) => { if (typeof e === 'number') return e; try { return evaluate(String(e), VARS); } catch (er) { err(w2, `「${e}」：${er.message}`); return NaN; } };
    const from = pnum(s0.from ?? 0, where), to = pnum(s0.to ?? 10, where);   // 起止和标记的 x 能写变量、算式（如彩虹最亮那一点的入射高度）
    if (!s0.f) err(where, 'plot 要写 f（关于 var 的算式，如 "1 - prod(k=0..n-1, (365-k)/365)"）');
    if (!(to > from)) err(where, 'to 要比 from 大');
    const discrete = s0.discrete ?? (Number.isInteger(from) && Number.isInteger(to) && to - from <= 400 && v === 'n');
    const xs = discrete ? Array.from({ length: to - from + 1 }, (_, k) => from + k) : Array.from({ length: 241 }, (_, k) => from + ((to - from) * k) / 240);
    const curve = (expr, w2) => xs.map(x => { let y = NaN; try { y = evaluate(String(expr), { ...VARS, [v]: x }); } catch (e) { if (!s._bad) { err(w2, e.message); s._bad = 1; } } return [x, y]; });
    const pts = s0.f ? curve(s0.f, where) : [], pts2 = s0.f2 ? curve(s0.f2, `${where}.f2`) : null;
    const ys = [...pts, ...(pts2 || [])].map(p => p[1]).filter(Number.isFinite);
    const fmtY = s0.yFmt || '';
    let y0 = s0.ymin ?? Math.min(0, ...ys), y1 = s0.ymax ?? (fmtY.startsWith('%') && Math.max(...ys) <= 1 ? 1 : Math.max(...ys));
    if (s0.ymax === undefined && !(fmtY.startsWith('%') && y1 === 1)) { const st = niceStep(y1 - y0); y1 = Math.ceil(y1 / st) * st; }
    const draw = span(s0.draw || (s.lines.length ? { line: 1 } : null), `${where}.draw`);
    s.plot = { v, discrete, pts, pts2, x0: from, x1: to, y0, y1, xLabel: say(s0.xLabel || '', where), yLabel: say(s0.yLabel || '', where), yFmt: fmtY, xFmt: s0.xFmt || '',
      xTicks: s0.xTicks || ticksOf(from, to), yTicks: s0.yTicks || ticksOf(y0, y1), draw: [+draw[0].toFixed(2), +(draw[1] + 0.2).toFixed(2)],
      f2Label: s0.f2Label ? say(s0.f2Label, where) : '', fLabel: s0.fLabel ? say(s0.fLabel, where) : '',
      hlines: (Array.isArray(s0.hline) ? s0.hline : s0.hline !== undefined ? [s0.hline] : []).map((h, k) => {
        const o = typeof h === 'number' ? { y: h } : h;
        return { y: Number(o.y), label: o.label ? say(o.label, `${where}.hline`) : '', t: at(o.line, `${where}.hline`, draw[0] - 0.15) };
      }),
      marks: (s0.marks || []).map((m, k) => {
        const w2 = `${where}第 ${k + 1} 个标记`, x = pnum(m.x, w2);
        let y = NaN; try { y = evaluate(String(s0.f), { ...VARS, [v]: x }); } catch (e) { err(w2, e.message); }
        const tt = at(m.line, w2, draw[1]);
        ticks.push(tt);
        return { x, y, label: say(m.label || '', w2), t: tt, color: color(m.color, w2) };
      }) };
    if (s.plot.marks.some(m => m.x < from || m.x > to)) err(where, '标记的 x 超出了 from–to');
  }
  if (type === 'bins') {
    const where = `${W}bins`, n = s0.bins ?? 365, k = s0.items ?? 23;
    let seed = s0.seed ?? 7, assign = null, hitAt = -1;
    for (let tries = 0; tries < 2000; tries++, seed++) {
      const R = rng(seed), a = Array.from({ length: k }, () => Math.floor(R() * n)), seen = new Map();
      hitAt = a.findIndex((b, j) => { if (seen.has(b)) return true; seen.set(b, j); return false; });
      if (!s0.collide || (hitAt >= 0 && hitAt >= (s0.hitAfter ?? 0) - 1)) { assign = a; break; }   // hitAfter：第几个人以后才撞上（好和字幕对上）
    }
    if (!assign) err(where, `collide: true 但 2000 个种子里找不到${s0.hitAfter ? `第 ${s0.hitAfter} 个人以后才` : ''}撞上的；items 太少或 hitAfter 太大？`);
    const fillSpan = span(s0.fill || null, `${where}.fill`), step = (fillSpan[1] - fillSpan[0]) / Math.max(1, k);
    const times = (assign || []).map((_, j) => +(fillSpan[0] + j * step).toFixed(2));
    const first = new Map();
    s.bins = { n, layout: s0.layout || (n === 365 ? 'calendar' : 'grid'), cols: s0.cols, itemLabel: s0.itemLabel || '人', seed,
      items: (assign || []).map((b, j) => { const hit = first.has(b) ? first.get(b) : -1; if (!first.has(b)) first.set(b, j); return { b, t: times[j], hit }; }) };
    s.bins.items.filter(x => x.hit >= 0).forEach(x => ticks.push(x.t));
    if (s0.collide && hitAt >= 0) s.bins.firstHit = hitAt;
  }
  if (type === 'pairs') {
    const where = `${W}pairs`, n = s0.n ?? 23;
    if (n < 3 || n > 40) err(where, 'n 写 3–40');
    const you = s0.you !== false;
    const yS = you ? span(s0.youLine ? { line: s0.youLine } : { line: 1 }, where) : null, aS = span(s0.allLine ? { line: s0.allLine } : (s.lines.length > 1 ? { line: 2 } : { line: 1 }), where);
    s.pairs = { n, you, youT: yS ? [+yS[0].toFixed(2), +yS[1].toFixed(2)] : null, allT: [+aS[0].toFixed(2), +aS[1].toFixed(2)], youLabel: s0.youLabel || '你' };
    FACTS.push({ say: `${n} 个点两两连线`, calc: (n * (n - 1)) / 2, shown: String((n * (n - 1)) / 2) });
    ticks.push(s.pairs.allT[1]);
  }
  if (type === 'sim') {
    const where = `${W}sim`, run = span(s0.run || null, `${where}.run`);
    const theory = s0.theory !== undefined ? valueOf(s0.theory, `${where}.theory`) : null;
    s.sim = { kind: s0.kind || 'birthday', seed: s0.seed ?? 7, results: s0._results || [], rate: s0._rate, t0: +run[0].toFixed(2), t1: +run[1].toFixed(2), theory: Number.isFinite(theory) ? theory : null,
      label: say(s0.label || '', where), unit: s0.unit || '次', hitLabel: s0.hitLabel || '成功' };
    ticks.push(s.sim.t1);
  }
  if (type === 'ladder') {
    const where = `${W}ladder`, v = s0.var || 'n', from = Number(s0.from ?? 0), to = Number(s0.to ?? 10);
    if (!s0.f) err(where, 'ladder 要写 f（第 n 步的值，如 "0.1e-3 * 2^n"，单位和 unit 一致）');
    if (!(Number.isInteger(from) && Number.isInteger(to) && to > from && to - from <= 200)) err(where, 'from、to 写整数步数，to 比 from 大，最多 200 步');
    const vals = [];
    for (let n = from; n <= to && s0.f; n++) { let y = NaN; try { y = evaluate(String(s0.f), { ...VARS, [v]: n }); } catch (e) { err(where, e.message); break; } if (!(y > 0)) { err(where, `第 ${n} 步的值是 ${y}：对数刻度只能画正数`); break; } vals.push([n, y]); }
    const refs = (s0.refs || []).map((r, k) => { const w2 = `${where}第 ${k + 1} 个参照物`, val = valueOf(r.v, w2); if (!(val > 0)) err(w2, 'v 要是正数（单位和 unit 一致）'); return { label: say(r.label || '', w2), v: val, icon: r.icon, ...(r.text ? { text: say(r.text, w2) } : {}) }; });
    const run = span(s0.run || null, `${where}.run`);
    s.ladder = { vals, from, to, t0: +run[0].toFixed(2), t1: +run[1].toFixed(2), ease: s0.ease || 'linear', unit: s0.unit ?? 'm', fmt: s0.fmt || '', step: s0.step || '第 {n} 步', refs, pxPerDecade: s0.pxPerDecade };
    // at：让第几步在第几句字幕时正好到，字幕说到哪一步，计数就停在哪一步。[[14, 2], [27, 3]] 是第 14 步在第 2 句、第 27 步在第 3 句
    // 到了就停住，这句字幕快结束时再往下一个点名的步数爬（至少爬 0.8 秒）；只到点不停的话，字幕还写着第 19 次，计数已经走到第 25 次
    if (s0.at !== undefined) {
      const named = [];   // [到的时刻, 步数, 这句字幕结束的时刻]
      if (!Array.isArray(s0.at) || !s0.at.every(x => Array.isArray(x) && x.length === 2 && Number.isInteger(x[0]) && Number.isInteger(x[1]))) err(`${where}.at`, '写成 [[步数, 第几句], …]，如 [[14, 2], [27, 3]]：第 14 步在第 2 句时到');
      else for (const [n, line] of s0.at) {
        if (n < from || n > to) { err(`${where}.at`, `第 ${n} 步不在 from–to（${from}–${to}）里`); continue; }
        const tt = lineAt(line, `${where}.at`) + 0.15;
        // 第一个点名落在阶梯开始的那一句：计数还没从 from 爬上来就要到点，做不到。说清楚怎么改（样片测评里 agent 为这个去读了两次源码）
        if (!named.length && tt <= run[0] + 0.05) { err(`${where}.at`, `[${n}, ${line}]：第一个点名不能放在阶梯开始的那一句（计数要先从第 ${from} 步爬上来）。在前面加一句开场，如“开始对折，厚度一格一格往上跳”，点名从第 ${line + 1} 句起；或者把 run 写早一句`); continue; }
        const [pt, pn] = named.length ? named[named.length - 1] : [run[0], from];
        if (!(tt > pt && n >= pn)) { err(`${where}.at`, `[${n}, ${line}]：步数和句子都要从前往后排（第 ${n} 步在第 ${line} 句，比前一个早了）`); continue; }
        named.push([tt, n, lineAt(line, `${where}.at`, true)]);
      }
      const keys = [[run[0], from]];
      named.forEach(([tt, n, end], i) => {
        keys.push([tt, n]);
        const next = i + 1 < named.length ? named[i + 1][0] : n < to && tt < run[1] ? run[1] : null;
        if (next === null) return;
        const go = Math.min(Math.max(end - 0.3, tt + 0.3), next - 0.8);   // 开始往上爬的时刻
        if (go > tt + 0.05) keys.push([go, n]);
      });
      if (keys[keys.length - 1][0] < run[1] && keys[keys.length - 1][1] < to) keys.push([run[1], to]);
      s.ladder.keys = keys.map(([a, b]) => [+a.toFixed(2), b]);
    }
    const timeOfStep = n => { // 第 n 步到达的时刻（有 at 时按关键帧插值，没有时按缓动反推）
      if (s.ladder.keys) { const K = s.ladder.keys; for (let i = 1; i < K.length; i++) if (n <= K[i][1]) { const [ta, na] = K[i - 1], [tb, nb] = K[i]; return nb === na ? tb : ta + ((tb - ta) * (n - na)) / (nb - na); } return K[K.length - 1][0]; }
      const u = (n - from) / (to - from), uu = s.ladder.ease === 'in' ? Math.pow(u, 1 / 1.6) : u;
      return run[0] + (run[1] - run[0]) * uu;
    };
    // 越过每个参照物的时刻轻敲一下
    for (const r of refs) {
      const n = vals.find(([, y]) => y >= r.v)?.[0];
      if (n === undefined) continue;
      ticks.push(+timeOfStep(n).toFixed(2));
    }
    // 字幕点名“第 N 次……某参照物”时，N 要正好是第一次不小于它的那一步（first() 算出来的）。
    // 早一步，画面上的量还没到（测评里“第 14 次，到一个人高”：1.64 米，人高标 1.7 米）；晚一步，“第 N 次越过”就说错了
    const plain = x => String(x || '').replace(/[\u0001\u0002\s]/g, '');
    s.lines.forEach((ln, k) => {
      const text = plain(ln.zh), m = text.match(/第(\d+)[次步]/);
      if (!m) return;
      for (const r of refs) {
        const name = plain(r.label), firstN = vals.find(([, y]) => y >= r.v)?.[0];
        if (!name || !text.includes(name) || firstN === undefined || +m[1] === firstN) continue;
        warn('阶梯点名', `${where} 第 ${k + 1} 句「${text}」：第一次到「${name}」是第 ${firstN} 步，字幕写的是第 ${m[1]} 步。把字幕里的步数写成 vars 里用 first() 算出来的数，或者改说法（如“差不多一人高”）`);
      }
    });
  }
  if (type === 'bars') {
    const where = `${W}bars`, items = s0.items || [];
    if (!items.length || items.length > 5) err(where, 'items 写 1–5 根柱子');
    const vals = items.map((it, k) => valueOf(it.value, `${where}第 ${k + 1} 根`));
    // 直接写数的柱子是查来的数据（统计、实测）：图旁要标数据来源；由 vars 算出来的不用
    const literal = items.filter(it => typeof it.value === 'number' || /^\s*-?[\d.]+(e-?\d+)?\s*$/i.test(String(it.value)));
    if (literal.length && !s0.source) err(where, `${literal.map(it => `「${it.label || it.value}」`).join('、')}直接写了数，是查来的数据：写 "source": "数据来源（机构、年份）"，会标在图旁边；是算出来的就写成 vars 里的变量`);
    for (const it of literal) ledger(String(it.value), `${where}「${it.label || it.value}」`);
    if (s0.source) { s.barsSource = say(s0.source, `${where}.source`); SOURCES.push(s.barsSource); }
    s.bars = { max: s0.max !== undefined ? valueOf(s0.max, where) : Math.max(...vals.filter(Number.isFinite)), source: s.barsSource || '', items: items.map((it, k) => {
      const w2 = `${where}第 ${k + 1} 根`, v = vals[k], txt = fill(`{${it.value}|${it.fmt || s0.fmt || ''}}`, w2).text;
      const tt = at(it.line ?? (k + 1 <= s.lines.length ? k + 1 : null), w2);
      ticks.push(tt + 1.0);
      const unit = it.unit ?? s0.unit ?? '';
      return { label: say(it.label || '', w2), v, text: unit ? `${txt}${/^[\u4e00-\u9fff]/.test(unit) && / (万亿|万|亿)$/.test(txt) ? '' : ' '}${unit}` : txt, t: tt, color: color(it.color, w2), hl: !!it.hl };
    }) };
  }
  if (type === 'quote') {
    const q = s0.quote || s0;
    if (!Array.isArray(q.text) || !q.text.length) err(W, 'quote 幕要写 text：["第一列", …]（每列不超过 12 字）');
    else if (q.text.some(x => [...x].length > 12)) err(W, '竖排引文每列不超过 12 字');
    if (!q.src) err(W, '引文要写出处 src');
    s.quote = { cols: q.text || [], src: q.src || '', seal: q.seal };
  }
  if (type === 'compare') {
    const rows = s0.rows || [];
    if (!rows.length) err(W, 'compare 幕要写 rows：[["项目", "左边", "右边"], …]');
    s.compare = { left: say(s0.left || '直觉', W), right: say(s0.right || '实际', W), rows: rows.map((r, k) => {
      const [label, l, rr] = r.length === 3 ? r : ['', r[0], r[1]], w2 = `${W}第 ${k + 1} 行`;
      const L = say(l || '', w2), Rr = say(rr || '', w2);
      [L, Rr].forEach(x => { if ([...x].length > 14) err(w2, `「${x}」超过 14 字`); });
      return { label: say(label || '', w2), l: L, r: Rr, t: +((s.lines[k] ? s.lines[k].a : s.t0 + 0.6 + k * 0.8) + 0.2).toFixed(2) };
    }) };
  }
  if (type === 'stat') {
    const where = `${W}stat`, value = say(String(s0.value ?? ''), where);
    if (!value) err(where, 'stat 幕要写 value（大字显示的数，算出来的写 {变量|格式}）');
    s.stat = { value, unit: s0.unit || '', label: say(s0.label || '', where), t: at(s0.line, where), side: s0.side || 'center', source: s0.source ? say(s0.source, `${where}.source`) : '' };
    if (s.stat.source) SOURCES.push(s.stat.source);
    ticks.push(s.stat.t + 1.2);
  }
  if (type === 'end') {
    const imgCredits = Object.values(images).filter(x => !x.ai && x.cap).map(x => x.cap);
    const aiN = Object.values(images).filter(x => x.ai).length;
    s.end = { ask: s0.ask ? say(s0.ask, `${W}ask`) : '', refs: (story.refs || []).slice(0, 6), credits: [...(imgCredits.length ? [`图：${imgCredits.slice(0, 3).join('；')}`] : []), ...(aiN ? [`AI 生成配图 ${aiN} 张（示意）`] : [])], note: s0.note };
    if (!(story.refs || []).length) err('refs', '片尾参考是空的：写出处（教材章节、论文、权威网站）');
    if ([s.end.ask, ...s.lines.map(l => l.zh)].some(x => /评论区/.test(x || ''))) warn('片尾', '结尾写了“评论区”：课堂、作业用的片子换成“拿起笔算一算”“下节课对答案”；发到视频平台的科普片可以留着');
  }
  for (const l of s.lines) subs.push({ a: l.a, b: l.b, zh: l.zh, ...(l.en ? { en: l.en } : {}), hl: l.hl, ...(s.bg === 'image' || s.three ? { plate: true } : {}) });
  out.push(s);
});

const duration = +(t + 0.6).toFixed(2);
const titleSc = out.find(s => s.type === 'title');
const drop = titleSc ? +(titleSc.t0 + 0.25).toFixed(2) : 12;
const accents = out.filter(s => s.accent).map(s => +((s.lines[0]?.a ?? s.t0) + 0.05).toFixed(2));
if (duration > 180) warn('片长', `${duration.toFixed(0)} 秒，超过 3 分钟；砍掉次要的幕`);
const sec3d = out.filter(x => x.three).reduce((m, x) => m + (x.t1 - x.t0), 0);
if (sec3d > 90) warn('3D', `3D 镜头合计 ${sec3d.toFixed(0)} 秒，超过 90 秒：出片会慢很多（示例《彩虹》3D 约 75 秒，本机出片从 2 分钟变成 5.5 分钟，云电脑更慢）。只把要“换个角度、绕着看”的关键步骤留在 3D，其余换成 2D 版式`);
if (duration < 80 && !EMBED) warn('片长', `${duration.toFixed(0)} 秒，偏短`);
if (titleSc && (drop < 6 || drop > 24)) warn('片名', `片名在 ${drop} 秒出现，常见在 10–18 秒（钩子 2–4 句）`);
const subtitleText = story.subtitle ? say(story.subtitle, 'subtitle') : '';

if (/人教/.test(textbook)) { // 人教版的记号：只提醒（学生用的版本写法不同，就照学生的教材）
  const allTex = JSON.stringify(out.map(x => [x.tex?.src, x.formula?.steps.map(st => st.tex)]));
  const hint = [];
  if (/\\\\binom/.test(allTex)) hint.push('组合数写 \\mathrm{C}_{n}^{m}（不用 \\binom）');
  if (/\\\\(le|leq|ge|geq)(?![a-z])/.test(allTex)) hint.push('不等号印成 ⩽ ⩾：写 \\leqslant \\geqslant');
  if (/\\\\sim(?![a-z])/.test(allTex)) hint.push('相似写 \\backsim（∽）');
  if (hint.length) warn('教材口径', `剧本写的是人教版：${hint.join('；')}。见 references/textbook.md`);
}
{ // 公式里的 pH：课本印正体，写成 pH 会排成斜体（10-22 Ch2B）
  const texts = out.flatMap(x => [x.tex?.src, ...((x.formula?.steps) || []).map(st => st.tex)]).filter(Boolean).map(s => String(s).replace(/\\(mathrm|text|textrm|operatorname|ce)\{[^{}]*\}/g, ' '));
  if (texts.some(s => /(^|[^A-Za-z\\])pH(?![A-Za-z])/.test(s))) warn('公式', 'pH 在公式里会排成斜体：写 \\mathrm{pH}（课本里 pH 是正体）');
}
{ // 八、九年级换了新版（2025、2026 年秋），章节号没核实就别写：测评里 3 部有 2 部照旧版写了章号。facts.md 里有一行写着这个章号和目录出处（链接）的，算核实过
  const cites = [textbook, ...(Array.isArray(story.refs) ? story.refs : [])].filter(x => typeof x === 'string');
  for (const c of cites) {
    if (!/[八九]年级|[八九][上下]册/.test(c)) continue;
    const m = c.match(/第[一二三四五六七八九十百零〇\d]+[章单元]|(?<![\d.])\d{1,2}\.\d{1,2}(?![\d.])/);
    if (!m) continue;
    const checked = factsMd && factsMd.split('\n').some(l => l.includes(m[0]) && /https?:\/\//.test(l));
    if (!checked) { warn('教材章节号', `「${c}」写了八、九年级的章节号“${m[0]}”：人教版八年级 2025 年秋、九年级 2026 年秋换了新版，章节号要先查现行目录（查到了在 facts.md 写一行：章节号 + 目录出处链接），查不到就只写章名，如“人教版初中数学 九年级 概率初步”。见 references/textbook.md`); break; }
  }
}
{ // 说法核对：片中的定性结论（比较、倍数和基准、因果、“越……越……”、术语、仪器用法、近似值）和数字一样要有依据。
  // 测评里数字全对，错都出在说法上：倍数基准、“越躺平跑得越快”说反、“越落越重”、托盘天平“读数”、近似值说“分毫不差”
  const sec = factsMd ? (factsMd.match(/^##\s*说法核对[^\n]*\n([\s\S]*?)(?=^##\s|(?![\s\S]))/m) || [])[1] : null;
  // 表格一行一条，或者“- ”开头的列表一条一项（统一剧本的 facts.md 模板用列表）
  const rows = sec ? sec.split('\n').filter(l => ((/^\|/.test(l) && !/^\|\s*-/.test(l)) || /^\s*[-*]\s+\S/.test(l)) && !/片中说法/.test(l) && !/（例）/.test(l)) : [];
  if (factsMd && !rows.length) warn('说法核对', `facts.md 的“说法核对”${sec === null || sec === undefined ? '还没有这一节' : '是空的'}：片中的定性结论（比较、倍数和它的基准、因果、“越……越……”、术语、仪器用法、近似值）逐条登记依据（算式、两组数验算、教材原话或出处），交付说明会列给老师复核。格式见 templates/facts.md`);
}
{ // 片子目录里的引擎是 new.mjs 拷进去的；skill 升级以后，新版式要用新引擎
  const stale = ['core.js', 'tex.js', 'image.js', 'viz.js', 'geo.js', 'player.js', ...(out.some(x => x.three) ? ['three3d.js', 'vendor/three.min.js'] : [])].filter(f => existsSync(path.join(here, '../engine', f))
    && (!existsSync(P(`engine/${f}`)) || readFileSync(P(`engine/${f}`), 'utf8') !== readFileSync(path.join(here, '../engine', f), 'utf8')));
  if (stale.length) (out.some(x => x.geo || x.assume || x.bars?.source || x.stat?.source) ? err : warn)('engine', `片子目录里的引擎拷贝和 skill 里的不一样（${stale.join('、')}）：跑 node ${path.join(here, 'new.mjs')} ${dir} --engine 同步一下${out.some(x => x.geo) ? '（几何作图要用新引擎）' : ''}`);
}

function finish() {
  if (warns.length) console.log(`提醒（${warns.length}）：\n  - ${warns.join('\n  - ')}`);
  if (errs.length) { console.log(`剧本有 ${errs.length} 个问题，改完再跑：\n  - ${errs.join('\n  - ')}`); process.exit(1); }
}
finish();

/* ───────── 写出 ───────── */
const STORY = { title: story.title, subtitle: subtitleText, theme, vars: VARS, images, drop, facts: FACTS, ticks: [...new Set(ticks.map(x => +x.toFixed(2)))].sort((p, q) => p - q), scenes: out,
  assume, textbook, sources: [...new Set(SOURCES)], refs: (story.refs || []).slice(0, 6) };
writeFileSync(P('story.data.js'), `// 由 tools/story.mjs 从 story.json 生成，不要手改\nwindow.STORY = ${JSON.stringify(STORY)};\n`);
const TL = { ...(EMBED ? { embedded: true } : {}), ...(story.drift != null ? { drift: story.drift } : {}), ...(story.palette ? { palette: story.palette } : {}), ...(story.lookBg ? { lookBg: story.lookBg } : {}), title: story.title, theme, size: [1920, 1080], duration, fps: 30, drop, accents, subs, subStyle: { en: subs.some(x => x.en) }, ...(draftBuild ? { draft: true } : {}) };
const has3d = out.some(x => x.three);   // 有 3D 镜头才载入 three.js（730 KB）；render、qa 看到 three3d.js 就给浏览器开软件显卡
const scripts = ['engine/core.js', 'engine/tex.js', 'engine/image.js', 'engine/viz.js', ...(existsSync(P('engine/geo.js')) ? ['engine/geo.js'] : []), ...(has3d ? ['engine/vendor/three.min.js', 'engine/three3d.js'] : []), 'story.data.js', ...(existsSync(P('custom.js')) ? ['custom.js'] : []), 'engine/player.js'];
writeFileSync(P('film.html'), `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${story.title || '片子'}</title>
<style>html, body { margin: 0; height: 100%; background: #000; } body { display: flex; align-items: center; justify-content: center; } canvas { display: block; }</style>
</head>
<body>
<!-- 由 tools/story.mjs 生成，不要手改：改 story.json 后重新运行 make.mjs <目录> check -->
<canvas id="c"></canvas>
<script id="timeline" type="application/json">${JSON.stringify(TL)}</script>
${scripts.map(x => `<script src="${x}"></script>`).join('\n')}
</body>
</html>
`);

/* ───────── 分镜表 ───────── */
const mmss = x => `${Math.floor(x / 60)}:${(x % 60).toFixed(1).padStart(4, '0')}`;
if (quiet) { console.log(`剧本没问题（${out.length} 幕、${subs.length} 句字幕，片长 ${duration.toFixed(1)} 秒）`); process.exit(0); }
if (Object.keys(VARS).length) console.log(`变量：${Object.entries(VARS).map(([k, v]) => `${k} = ${Number.isInteger(v) ? v : +v.toPrecision(10)}`).join('，')}`);
console.log(`剧本没问题：${out.length} 幕、${subs.length} 句字幕，片长 ${mmss(duration)}，片名在 ${drop} 秒${accents.length ? `，重拍 ${accents.join('、')} 秒` : ''}；计算类事实 ${FACTS.length} 条${sec3d ? `；3D 镜头 ${out.filter(x => x.three).length} 幕、共 ${sec3d.toFixed(0)} 秒` : ''}`);
for (const s of out) console.log(`  ${String(s.i + 1).padStart(2)} ${s.type.padEnd(8)} ${mmss(s.t0)}–${mmss(s.t1)} ${s.lines[0] ? s.lines[0].zh : ''}${s.lines.length > 1 ? ` …（${s.lines.length} 句）` : ''}`);
{ // 只有字（公式、字卡、表格、大数字）连着的最长一段：关键步骤落在这里就该配会动的图。测评里 10 部有 4 部关键步骤只有字；只打一行，不算问题
  const textOnly = s => ['formula', 'hook', 'compare', 'stat', 'quote'].includes(s.type) && !s.custom && !s.crowd && !s.image;
  let run = null, best = null;
  for (const s of out) {
    if (!textOnly(s)) { run = null; continue; }
    run = run ? { a: run.a, b: s } : { a: s, b: s };
    if (!best || run.b.t1 - run.a.t0 > best.b.t1 - best.a.t0) best = run;
  }
  if (best && best.b.t1 - best.a.t0 >= 30) {
    const scs = out.slice(best.a.i, best.b.i + 1);
    console.log(`只有字的最长一段：第 ${best.a.i + 1}${best.b.i > best.a.i ? `–${best.b.i + 1}` : ''} 幕（${scs.map(s => s.type).join('、')}），${mmss(best.a.t0)}–${mmss(best.b.t1)}，${Math.round(best.b.t1 - best.a.t0)} 秒。关键步骤落在这一段的话，配一个会动的图（references/story-format.md 第 4 节开头的对照表）`);
  }
}
