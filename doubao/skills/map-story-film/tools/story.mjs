// 编译并检查剧本：story.json → story.data.js（播放器读的数据）+ film.html（时间轴和脚本引用）。不到 1 秒。
// 用法：node story.mjs <片子目录> [--draft]
// 字幕时长、每幕起止、行军时刻都在这里按字幕自动算；地名、图片、数字出处在这里先查一遍，查出问题就不往下渲染。
// --draft：质检没过、用户同意照样出片时由 make.mjs --force 加上，画面右上角一直标“未准出草稿”。
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { localImageProblem } from './safe.mjs';
import { hantInStory } from './hans.mjs';
import { shots, project } from './map/views.mjs';

const draft = process.argv.includes('--draft');
const dir = path.resolve(process.argv.slice(2).find(a => a !== '--draft') || '.');
const P = f => path.join(dir, f);
const errs = [], warns = [];
const err = (where, msg) => errs.push(`${where}：${msg}`), warn = (where, msg) => warns.push(`${where}：${msg}`);
function readJSON(f, need = true) {
  if (!existsSync(P(f))) { if (need) err(f, '文件不存在'); return null; }
  const s = readFileSync(P(f), 'utf8');
  try { return JSON.parse(s); } catch (e) {
    const m = e.message.match(/position (\d+)/), pos = m ? Number(m[1]) : -1;
    const lines = pos >= 0 ? s.slice(0, pos).split('\n') : [];
    err(f, `JSON 写错了${pos >= 0 ? `（第 ${lines.length} 行第 ${lines[lines.length - 1].length + 1} 列附近）` : ''}：${e.message}。常见原因：最后一项后面多了逗号、用了中文引号、写了注释`);
    return null;
  }
}
const story = readJSON('story.json');
if (!story) finish();
{ // 模板里的占位字没替换
  const raw = readFileSync(P('story.json'), 'utf8'), left = [...new Set(raw.match(/（(替换|一个字|assets\.json|作品名|藏处|项目|小说里|史书里|12 字|每列不超过|从右往左|《书名)[^）]*）/g) || [])];
  const hant = hantInStory(story);   // 引文、书名、地名常照抄维基文库的繁体
  if (hant.length) warn('繁体字', `剧本里 ${hant.length} 处有繁体（如「${hant.slice(0, 3).map(x => x.slice(0, 16)).join('」「')}」）：画面上的字要用简体，跑 hans.mjs <目录> 一次转好（facts.md 照录原文，不动）；只有讲字形本身才保留繁体，在那一项写 "hant": "保留的理由"`);
  if (left.length) err('story.json', `还有模板占位没替换：${left.slice(0, 6).join('、')}${left.length > 6 ? ` 等 ${left.length} 处` : ''}`);
}

/* ───────── 颜色、主题 ───────── */
const THEMES = ['ink', 'gold', 'paper', 'ice', 'blueprint'];
const theme = story.theme || 'ink';
if (!THEMES.includes(theme)) err('theme', `只能是 ${THEMES.join(' / ')}`);
const light = theme === 'ink' || theme === 'paper';
const PALETTE = light
  ? { red: '#9C2A22', blue: '#2C5A84', green: '#3E6B3A', purple: '#6A3D7A', gold: '#A0711C', teal: '#2D6E6E', brown: '#6B4A2E', black: '#1E1913' }
  : { red: '#E0533A', blue: '#5AA9E6', green: '#7BC67E', purple: '#B38BD6', gold: '#E2BE6A', teal: '#5FD1C6', brown: '#C9A27A', white: '#EEE7D8' };
const color = (c, where) => {
  if (!c) return undefined;
  if (/^#[0-9a-f]{6}$/i.test(c)) return c;
  if (PALETTE[c]) return PALETTE[c];
  err(where, `颜色 ${c} 不认识，用 ${Object.keys(PALETTE).join(' / ')} 或 #RRGGBB`);
  return undefined;
};

/* ───────── 地名、图片、事实账本 ───────── */
const places = readJSON('places.json', false);
const placeList = places?.places || [];
let mapdata = null;
if (existsSync(P('mapdata.js'))) {
  try { mapdata = JSON.parse(readFileSync(P('mapdata.js'), 'utf8').replace(/^[\s\S]*?window\.MAPDATA\s*=\s*/, '').replace(/;\s*$/, '')); } catch { warn('mapdata.js', '读不出来，重新跑 make.mjs <目录> map'); }
}
const known = new Map([...placeList.map(p => [p.id, p]), ...((mapdata?.places || []).map(p => [p.id, p]))]);
for (const p of [...placeList, ...(mapdata?.places || [])]) if (/^CHGIS\b/.test(String(p.src || '')))   // CHGIS 只能拿来核对（数据不许商用），坐标要换成维基数据、OpenStreetMap 或今地名的
  err(`places.json ${p.id}`, `坐标取自 CHGIS（${String(p.src).slice(0, 40)}）。CHGIS 只能用来核对和写出处，不能当片子里的坐标：places.mjs 审核单里换一个维基数据或 OpenStreetMap 的候选（--pick），或查今地名手填`);
const assets = readJSON('assets.json', false)?.assets || [];
const factsMd = existsSync(P('facts.md')) ? readFileSync(P('facts.md'), 'utf8').replace(/(\d),(?=\d{3})/g, '$1') : null;
if (!factsMd) err('facts.md', '没有事实账本：片中每个数字、年份、引文都要登记出处');

const kind = story.kind || (story.person ? 'journey' : 'battle');
if (!['journey', 'battle'].includes(kind)) err('kind', '只能是 journey（人物行程、一生）或 battle（战役）');
const person = story.person ? { name: story.person.name, token: story.person.token || [...(story.person.name || '人')][0], born: story.person.born, color: color(story.person.color || 'red', 'person.color') || PALETTE.red } : null;
if (kind === 'journey' && !person) err('person', 'journey 要写主角：{ "name": "玄奘", "token": "奘", "born": 602, "color": "red" }');
if (person && [...person.token].length !== 1) err('person.token', '人物标记只能是一个字');
const sides = {};
for (const [id, sd] of Object.entries(story.sides || {})) sides[id] = { name: sd.name || id, color: color(sd.color, `sides.${id}.color`) || PALETTE.red };
if (kind === 'battle' && !Object.keys(sides).length) err('sides', 'battle 要写交战各方：{ "shu": { "name": "刘备（蜀）", "color": "red" }, … }');
const sideColor = (sd, where) => { if (!sd) return person?.color || PALETTE.red; if (sides[sd]) return sides[sd].color; return color(sd, where) || PALETTE.red; };

const images = {};
function useImage(id, where, forPerson = false, imagined = false) {
  if (!id) return null;
  const a = assets.find(x => x.id === id || x.file === id || path.basename(String(x.file)) === id);
  if (!a) { err(where, `图片 ${id} 没有登记在 assets.json（用 tools/image/ingest.mjs 登记）`); return null; }
  const bad = localImageProblem(dir, a.file);   // 只认片子目录里的本地图片：网址、绝对路径、..、目录外的链接、不是图片的文件都不行
  if (bad) { err(where, bad); return null; }
  if (a.ai && a.evidence === true) err(where, `${a.file} 是 AI 图，assets.json 里 evidence 要写 false`);
  if (forPerson && a.ai && !imagined) err(where, `${a.file} 是 AI 图，不能当真实人物的画像；改用搜来的古画，或者在卡片里写 "imagined": true（会标“AI 想象”，只在用户坚持时用）`);
  images[a.id] = { file: a.file, ai: !!a.ai, cap: a.cap || (a.ai ? null : a.attribution || null), cap2: a.cap2 || null };
  return a.id;
}
const numbersIn = s => (String(s).match(/\d+(?:[.,]\d+)*/g) || []).map(n => n.replace(/(\d),(?=\d{3})/g, '$1'));
// 地名标签放在点的哪一侧：top / bottom / left / right 或 [dx, dy, 对齐]（全片 labels 和单幕 labels 共用）
function labelSpec(id, v, where) {
  return Array.isArray(v) ? v : ({ top: [0, -18, 'center'], bottom: [0, 40, 'center'], left: [-16, 10, 'right'], right: [16, 10, 'left'] })[v]
    || (err(where, `${id} 写 top / bottom / left / right 或 [dx, dy, 对齐]`), [0, -18, 'center']);
}
function ledger(s, where) {
  if (!factsMd) return;
  for (const n of numbersIn(s)) {
    const re = new RegExp(`(?<![\\d.])${n.replace(/\./g, '\\.')}(?!\\d|\\.\\d)`);
    if (!re.test(factsMd)) err(where, `「${s}」里的 ${n} 没有登记在 facts.md（照字幕原样写进账本，并写出处）`);
  }
}
const R = 6371, rad = Math.PI / 180;
const km = (a, b) => { const A = known.get(a), B = known.get(b); const h = Math.sin(((B.lat - A.lat) * rad) / 2) ** 2 + Math.cos(A.lat * rad) * Math.cos(B.lat * rad) * Math.sin(((B.lon - A.lon) * rad) / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(h)); };
const packed = new Set((mapdata?.places || []).map(p => p.id));
let stale = false;
const checkPlace = (id, where) => {
  if (!known.has(id)) { err(where, `地名 ${id} 不在 places.json${mapdata ? ' / mapdata.js' : ''} 里`); return false; }
  if (mapdata && !packed.has(id) && !stale) { stale = true; err('mapdata.js', `地图数据是旧的（没有 ${id} 等地名）：地名表改过之后要重新运行 make.mjs <目录> map`); }
  return true;
};

/* ───────── 字幕与时间 ───────── */
const MAXC = 18;
function parseLine(l, where) {
  let zh, en, dur;
  if (typeof l === 'string') zh = l;
  else if (Array.isArray(l)) [zh, en] = l;
  else if (l && typeof l === 'object') ({ zh, en, dur } = l);
  if (!zh) { err(where, '字幕是空的'); zh = '…'; }
  const hl = [];
  zh = zh.replace(/【([^】]+)】/g, (_, w) => { hl.push(w); return w; });
  const chars = [...zh.replace(/\s/g, '')].length;
  if (chars > MAXC) err(where, `「${zh}」${chars} 字，超过 ${MAXC} 字，拆成两句`);
  if (/TODO|XXX|待填|（替换/.test(zh)) err(where, `「${zh}」还是模板里的占位字`);
  ledger(zh, where);
  return { zh, en: en || undefined, hl, dur: dur ?? Math.min(6, Math.max(2.8, Math.round((1.2 + 0.2 * chars) * 10) / 10)) };
}
const PRE = { hook: 0.6, map: 0.5, image: 0.4, quote: 0.6, compare: 0.6, stat: 0.6, end: 0.6, custom: 0.4, title: 0 };
const POST = { hook: 0.5, map: 0.6, image: 0.5, quote: 0.8, compare: 0.9, stat: 0.8, end: 1.6, custom: 0.5, title: 0 };
const TYPES = Object.keys(PRE);
// format：film（默认，短片）或 poster（只出一张图：形势图、路线图，一幕地图、不放字幕，用 make.mjs <目录> poster 出 PNG）
const format = story.format || 'film', poster = format === 'poster';
if (!['film', 'poster'].includes(format)) err('format', 'format 只能是 film（短片，默认）或 poster（一张图）');
const scenesIn = (story.scenes || []).map(x => (poster && x.type === 'map' && x.dur === undefined ? { ...x, dur: 6 } : x));   // 形势图：行军、小注在 6 秒里走完、出齐，取最后一刻
if (!scenesIn.length) err('scenes', '一幕也没有');
if (poster) {
  if (scenesIn.length !== 1 || scenesIn[0].type !== 'map') err('scenes', '形势图（"format": "poster"）只写一幕 { "type": "map", … }：行军 moves、驻军 units、行程 go、小注 notes、年份 year、卡片 card 都写在这一幕里');
  if (scenesIn.some(x => (x.lines || []).length)) err('scenes', '形势图不放字幕：要说明的写成小注 notes（12 字以内）或 info 卡片');
  if (!(story.refs || []).length) err('refs', '形势图底下要写参考出处：refs 写史料书名、卷次');
} else {
  if (!scenesIn.some(x => x.type === 'title')) err('scenes', '缺片名幕（{ "type": "title" }），配乐的重拍落在这里');
  if (scenesIn[scenesIn.length - 1]?.type !== 'end') err('scenes', '最后一幕要是 { "type": "end" }（片尾参考和留题）');
  if (scenesIn[0] && scenesIn[0].type !== 'hook') warn('scenes', '第一幕建议是 hook（钩子），先抛问题再出片名');
}

let t = 0, prevYear = null;
const hasMapScenes = scenesIn.some(x => x.type === 'map' || (x.type === 'hook' && !x.image && x.bg !== 'plain'));
const out = [], subs = [], FACTS = [];
// park：人物标记停在地名圆点旁边的哪儿（[dx, dy] 像素）；不写就自动停在地名标签的对面
const parkOf = (v, where) => {
  if (v === undefined) return null;
  if (Array.isArray(v) && v.length === 2 && v.every(x => Number.isFinite(x) && Math.abs(x) <= 400)) return v.map(x => Math.round(x));
  err(where, 'park 写 [dx, dy]（像素，相对终点地名的圆点；比如 [0, -60] 停在上面），不写就自动停在地名标签的对面');
  return null;
};
const legsAll = [], movesAll = [];   // 走过的行程、行军（结尾 "trail": "all" 回顾全程时用）
scenesIn.forEach((s0, i) => {
  const W = `第 ${i + 1} 幕（${s0.type || '?'}${s0.id ? ' ' + s0.id : ''}）`;
  if (!TYPES.includes(s0.type)) { err(W, `type 只能是 ${TYPES.join(' / ')}`); return; }
  const type = s0.type, s = { i, id: s0.id || `s${i + 1}`, type }, mvStart = movesAll.length;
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
    if (n === undefined) return null;
    if (!Number.isInteger(n) || n < 1 || n > s.lines.length) { err(where, `第 ${n} 句不存在（这一幕有 ${s.lines.length} 句）`); return s.t0; }
    return end ? s.lines[n - 1].b : s.lines[n - 1].a;
  };
  const span = (o, where) => { // { line } 或 { lines: [n, m] } → [起, 止]；都没写就是整幕
    if (o.lines) return [lineAt(o.lines[0], where) + 0.2, lineAt(o.lines[1], where, true) - 0.3];
    if (o.line) return [lineAt(o.line, where) + 0.2, lineAt(o.line, where, true) - 0.3];
    return [(s.lines[0]?.a ?? s.t0 + 0.3) + 0.2, (s.lines[s.lines.length - 1]?.b ?? s.t1 - 0.5) - 0.3];
  };

  // 背景：图片 > 写明的 bg > 按类型（地图幕、钩子、数字幕默认地图；片名、引文、自定义跟着上一幕；对照、片尾是素底）
  const prevOut = out[out.length - 1];
  if (s0.image) s.image = useImage(s0.image, `${W}image`, false);
  if (s0.bg && !['map', 'plain'].includes(s0.bg)) err(`${W}bg`, 'bg 只能是 map 或 plain（要图片背景就写 "image": "图片 id"）');
  s.bg = s.image ? 'image' : s0.bg ? s0.bg
    : ['map', 'hook', 'stat'].includes(type) ? (hasMapScenes ? 'map' : 'plain')
    : ['title', 'quote', 'custom'].includes(type) ? (prevOut ? (prevOut.bg === 'map' ? 'map' : 'plain') : (hasMapScenes ? 'map' : 'plain'))
    : 'plain';
  if (type === 'image' && !s.image) err(W, 'image 幕要写 "image": "图片 id"');
  if (s0.fit !== undefined) { if (!['cover', 'contain'].includes(s0.fit)) err(`${W}fit`, 'fit 只能是 cover（铺满，默认）或 contain（整幅放进画面，竖幅画像、长卷用）'); else if (s.image) s.fit = s0.fit; }
  if (s.image && s0.move) s.kb = ({ in: { from: { zoom: 1.02 }, to: { zoom: 1.14 } }, out: { from: { zoom: 1.14 }, to: { zoom: 1.02 } },
    left: { from: { zoom: 1.12, fx: 0.62 }, to: { zoom: 1.12, fx: 0.38 } }, right: { from: { zoom: 1.12, fx: 0.38 }, to: { zoom: 1.12, fx: 0.62 } },
    up: { from: { zoom: 1.12, fy: 0.62 }, to: { zoom: 1.12, fy: 0.38 } }, down: { from: { zoom: 1.12, fy: 0.38 }, to: { zoom: 1.12, fy: 0.62 } } })[s0.move]
    || (err(`${W}move`, 'move 只能是 in / out / left / right / up / down'), undefined);
  if (type === 'quote' || type === 'compare' || (type === 'custom' && s0.dim)) s.dim = s.bg === 'plain' ? 0 : (s0.dim ?? 0.8);
  if (s0.accent) s.accent = true;
  if (s0.custom) s.custom = s0.custom;
  if (type === 'custom' && !s0.custom) err(W, 'custom 幕要写 "custom": "函数名"，函数写在片子目录的 custom.js 里');

  // 地图内容（片名、引文、自定义幕叠在地图上时没有自己的地图内容，循环后沿用前一幕的镜头和地名）
  if (s.bg === 'map' && ['map', 'hook', 'stat'].includes(type)) {
    const m = { show: [], notes: [], moves: [], units: [] };
    const showIds = new Map();
    const addShow = (id, pri, where, extra = {}) => { if (!checkPlace(id, where)) return; const o = showIds.get(id) || { id, pri: 1 }; o.pri = Math.max(o.pri, pri); Object.assign(o, extra); showIds.set(id, o); };
    for (const x of s0.show || []) typeof x === 'string' ? addShow(x, 1, `${W}show`) : addShow(x.id, x.pri ?? 1, `${W}show`, { sub: !!x.sub, color: color(x.color, `${W}show`) });
    for (const id of s0.key || []) addShow(id, 2, `${W}key`, { key: true });
    for (const id of s0.sub || []) addShow(id, 1, `${W}sub`, { sub: true });
    if (type === 'stat' && Array.isArray(s0.km)) for (const id of s0.km) addShow(id, 2, `${W}km`);
    if (s0.go) {
      if (kind !== 'journey') warn(`${W}go`, 'go 是人物行程用的；战役里军队走动用 moves');
      let ids = (s0.go || []).filter(id => checkPlace(id, `${W}go`));
      const last = legsAll[legsAll.length - 1];
      if (last && ids.length && ids[0] !== last.ids[last.ids.length - 1]) ids = [last.ids[last.ids.length - 1], ...ids];   // 从上一段的终点接着走
      if (ids.length >= 2) {
        const [a, b] = span(s0.goLines ? { lines: s0.goLines } : {}, `${W}goLines`);
        m.go = { ids, a: +a.toFixed(2), b: +b.toFixed(2), dashed: !!s0.goDashed };
        legsAll.push(m.go);
        ids.forEach((id, k) => addShow(id, 2, `${W}go`));
      } else if (ids.length === 1 && !last) warn(`${W}go`, 'go 至少要两个地名（出发、到达）');
    }
    for (const [k, mv] of (s0.moves || []).entries()) {
      const where = `${W}第 ${k + 1} 支军队`;
      if (!mv.ch || [...mv.ch].length !== 1) err(where, 'ch 要写一个字（如“备”）');
      const ids = (mv.path || []).filter(id => checkPlace(id, where));
      if (ids.length < 2) { err(where, 'path 至少两个地名'); continue; }
      const [a, b] = span(mv, where), d = ids.slice(1).map((id, j) => km(ids[j], id)), tot = d.reduce((p, q) => p + q, 0) || 1;
      let acc = 0;
      const path_ = ids.map((id, j) => { if (j) acc += d[j - 1]; return [+(a + (b - a) * (acc / tot)).toFixed(2), id]; });
      const dies = mv.dies ? +lineAt(mv.dies, where).toFixed(2) : null;
      const park = parkOf(mv.park, where);
      if (dies !== null && dies < b - 0.05) warn(where, `dies 在第 ${mv.dies} 句，军队还没走到终点就倒下了（一般写走到之后的那句）`);
      movesAll.push({ ids, color: sideColor(mv.side, where), dashed: !!mv.retreat });
      m.moves.push({ ch: mv.ch, ch2: mv.ch2, color: sideColor(mv.side, where), path: path_, until: +(dies !== null ? dies + 0.6 : mv.stay === false ? b + 1.5 : s.t1 + 0.3).toFixed(2),
        dashed: !!mv.retreat, keep: mv.keep ?? 0, ...(dies !== null ? { dies } : {}), ...(park ? { park } : {}) });
      ids.forEach(id => addShow(id, 1, where));
    }
    for (const [k, u] of (s0.units || []).entries()) {
      const where = `${W}第 ${k + 1} 个驻军标记`;
      if (!checkPlace(u.at, where)) continue;
      const a = u.line ? lineAt(u.line, where) : s.t0 + 0.4;
      const b = u.until === undefined || u.until === 'end' ? s.t1 : typeof u.until === 'number' ? lineAt(u.until, where, true) : s.t1;
      const park = parkOf(u.park, where);
      m.units.push({ ch: u.ch, color: sideColor(u.side, where), at: u.at, a: +a.toFixed(2), b: +b.toFixed(2), ...(u.dies ? { dies: +lineAt(u.dies, where).toFixed(2) } : {}), ...(park ? { park } : {}) });
      addShow(u.at, 1, where);
    }
    for (const [k, n] of (s0.notes || []).entries()) {
      const where = `${W}第 ${k + 1} 条小注`;
      if (!checkPlace(n.at, where)) continue;
      if ([...(n.text || '')].length > 12) err(where, `「${n.text}」太长，小注不超过 12 字`);
      ledger(n.text || '', where);
      m.notes.push({ at: n.at, text: n.text, t: +((n.line ? lineAt(n.line, where) : s.t0 + 0.5) + 0.3).toFixed(2), kind: n.kind, color: color(n.color, where), ...(n.until ? { until: lineAt(n.until, where, true) } : {}),
        ...(n.dx !== undefined ? { dx: n.dx } : {}), ...(n.dy !== undefined ? { dy: n.dy } : {}) });
      addShow(n.at, 1, where, { key: true });   // 小注讲的地方，地名本身也要看得见
    }
    if (s0.river) { const r = typeof s0.river === 'string' ? { name: s0.river } : s0.river; m.river = { name: r.name, part: r.part || 0, a: r.line ? lineAt(r.line, `${W}river`) : s.t0, b: s.t1, color: color(r.color, `${W}river`) }; }
    if (s0.trail === 'all') { m.trail = 'all'; if (mvStart) m.trailMoves = movesAll.slice(0, mvStart); }   // 战役：前面各幕的行军线也一起画出来
    if (s0.labels) { m.labels = {}; for (const [id, v] of Object.entries(s0.labels)) if (checkPlace(id, `${W}labels`)) m.labels[id] = labelSpec(id, v, `${W}labels`); }
    // 取景
    if (!s0.frame && (s0.trail === 'all' || s0.km === 'journey')) for (const ids of [...legsAll.map(L => L.ids), ...(s0.trail === 'all' ? movesAll.map(M => M.ids) : [])])
      for (const id of ids) if (!showIds.has(id)) showIds.set(id, { id, pri: known.get(id)?.kind === 'feature' ? 0 : 1 });   // 全程：框住走过的所有地名
    const frame = s0.frame || [...showIds.keys()].filter(id => !(known.get(id)?.auto));
    frame.forEach(id => checkPlace(id, `${W}frame`));
    if (!frame.length) err(W, '地图幕至少要有一个地名（show、go、moves 或 frame）');
    m.frame = frame;
    if (s0.minKm) m.minKm = s0.minKm;
    if (s0.pad) m.pad = s0.pad;
    m.steps = (s0.focus || []).map((f, k) => { (f.frame || []).forEach(id => checkPlace(id, `${W}focus`)); return { t: +(lineAt(f.line, `${W}第 ${k + 1} 个 focus`) - 0.2).toFixed(2), frame: f.frame, move: f.move }; });
    const stagger = [...showIds.values()];
    m.show = stagger.map((o, k) => ({ ...o, t: +(s.t0 + 0.15 + Math.min(k, 8) * 0.12).toFixed(2) }));
    s.map = m;
    if (showIds.size > 12 && s0.trail !== 'all' && s0.km !== 'journey') warn(W, `同屏 ${showIds.size} 个地名，太挤；只留这一幕讲到的`);
    // 年份
    if (s0.year === false) prevYear = null;
    else {
      const y = s0.year === undefined ? prevYear : typeof s0.year === 'number' ? { year: s0.year } : s0.year;
      if (y) {
        if (typeof y.year !== 'number') err(`${W}year`, 'year 写数字（公元前写负数）');
        ledger(String(y.year), `${W}year`);
        const age = person?.born !== undefined && y.age !== false && story.age !== false ? y.year - person.born + 1 : null;
        if (age !== null) ledger(String(age), `${W}年龄（${y.year} − ${person.born} + 1，虚岁）`);
        s.year = { year: y.year, era: y.era, month: y.month, note: y.note, ...(age !== null ? { age } : {}) };
        prevYear = y;
      }
    }
  } else if (s0.show || s0.go || s0.moves) err(W, '只有地图幕（map、hook、stat）才能写 show、go、moves');

  // 卡片
  if (s0.card) {
    const c = s0.card, where = `${W}card`, side = c.side || 'right';
    const ct = +((c.line ? lineAt(c.line, where) : (s.lines[0]?.a ?? s.t0)) + 0.2).toFixed(2);
    if (c.type === 'quote') {
      if (!Array.isArray(c.text) || !c.text.length) err(where, 'quote 卡片要写 text：["第一列", "第二列"]（每列不超过 10 字，从右往左读）');
      else if (c.text.some(x => [...x].length > 10)) err(where, '竖排引文每列不超过 10 字');
      if (!c.src) err(where, '引文要写出处 src（如“《三國志·法正傳》”）');
      s.card = { type: 'quote', side, t: ct, cols: c.text || [], src: c.src || '', seal: c.seal };
    } else if (c.type === 'portrait' || c.type === 'picture') {
      const id = useImage(c.image, where, c.type === 'portrait', !!c.imagined);
      if (c.type === 'portrait' && !c.cap) err(where, '画像要写图注 cap（如“清人绘诸葛武侯（后人所绘）”）');
      s.card = { type: c.type, side, t: ct, image: id, cap: c.cap, cap2: c.cap2, ...(c.imagined ? { aiTag: 'AI 想象' } : {}) };
    } else if (c.type === 'info') {
      (c.lines || []).forEach(x => { if ([...x].length > 14) err(where, `「${x}」超过 14 字`); ledger(x, where); });
      s.card = { type: 'info', side, t: ct, title: c.title, lines: c.lines || [] };
    } else err(where, 'card.type 只能是 quote / portrait / picture / info');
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
    if (!rows.length) err(W, 'compare 幕要写 rows：[["出发", "小说里的说法", "史书里的说法"], …]');
    s.compare = { left: s0.left || '小说', right: s0.right || '史书', rows: rows.map((r, k) => {
      const [label, l, rr] = r.length === 3 ? r : ['', r[0], r[1]];
      [l, rr].forEach(x => { if ([...(x || '')].length > 14) err(`${W}第 ${k + 1} 行`, `「${x}」超过 14 字`); ledger(x || '', `${W}第 ${k + 1} 行`); });
      return { label, l, r: rr, t: +((s.lines[k] ? s.lines[k].a : s.t0 + 0.6 + k * 0.8) + 0.2).toFixed(2) };
    }) };
  }
  if (type === 'stat') {
    const where = `${W}stat`, value = String(s0.value ?? '');
    if (!value) err(where, 'stat 幕要写 value（大字显示的数）');
    ledger(value, where);
    const st = { value, unit: s0.unit || '', label: s0.label || '', t: +((s.lines[0]?.a ?? s.t0) + 0.3).toFixed(2), side: s0.side || 'right' };
    if (s0.km) {
      let calc = null;
      if (s0.km === 'journey') calc = legsAll.reduce((p, L) => p + L.ids.slice(1).reduce((q, id, j) => q + km(L.ids[j], id), 0), 0);
      else if (Array.isArray(s0.km) && s0.km.length === 2 && s0.km.every(id => known.has(id))) { calc = km(s0.km[0], s0.km[1]); st.km = s0.km; }
      else err(where, 'km 写两个地名 ["a", "b"]，或者 "journey"（人物走过的全部路程）');
      const shown = Number(value.replace(/[^\d.]/g, ''));
      if (calc !== null) {
        if (!/公里|千米|km/i.test(st.unit)) err(where, 'km 只核对“公里”，unit 写“公里”');
        else if (!(Math.abs(shown - calc) / calc <= 0.06)) err(where, `写的是 ${value} 公里，按地名表坐标算出来约 ${Math.round(calc)} 公里（直线），差得太多`);
        FACTS.push({ say: `${st.label || '直线距离'}：${value}${st.unit}`, calc: +calc.toFixed(1), shown: String(shown), approx: 0.06 });
      }
    }
    s.stat = st;
  }
  if (type === 'end') {
    const imgCredits = Object.values(images).filter(x => !x.ai && x.cap).map(x => x.cap);
    const aiN = Object.values(images).filter(x => x.ai).length;
    s.end = { ask: s0.ask, refs: (story.refs || []).slice(0, 6), credits: [...(imgCredits.length ? [`图：${imgCredits.slice(0, 3).join('；')}`] : []), ...(aiN ? [`AI 生成配图 ${aiN} 张（示意）`] : [])], note: s0.note };
    if (!(story.refs || []).length) err('refs', '片尾参考是空的：写史料出处（书名、卷次）');
    if (s0.ask) ledger(s0.ask, `${W}ask`);
  }
  for (const l of s.lines) subs.push({ a: l.a, b: l.b, zh: l.zh, ...(l.en ? { en: l.en } : {}), hl: l.hl, ...(s.bg === 'image' ? { plate: true } : {}) });
  out.push(s);
});

// 叠在地图上、自己没有地图内容的幕：沿用最近一个地图幕的取景和地名（先找前面的，没有再找后面的）
out.forEach((s, k) => {
  if (s.bg !== 'map' || s.map) return;
  const src = [...out.slice(0, k)].reverse().find(x => x.map) || out.slice(k + 1).find(x => x.map);
  if (!src) { s.bg = 'plain'; return; }
  s.map = { frame: src.map.frame, minKm: src.map.minKm, pad: src.map.pad, steps: [], notes: [], moves: [], units: [], ...(src.map.labels ? { labels: src.map.labels } : {}),
    show: src.map.show.map(o => ({ ...o, key: false, t: +(s.t0 + 0.1).toFixed(2) })) };   // 叠着片名、引文时地名只是背景，不算重点
});
const duration = +(t + 0.6).toFixed(2);
const titleSc = out.find(s => s.type === 'title');
const drop = poster ? 0 : titleSc ? +(titleSc.t0 + 0.25).toFixed(2) : 12;
const accents = out.filter(s => s.accent).map(s => +((s.lines[0]?.a ?? s.t0) + 0.05).toFixed(2));
if (duration > 180) warn('片长', `${duration.toFixed(0)} 秒，超过 3 分钟；砍掉次要的幕`);
if (duration < 80 && !poster) warn('片长', `${duration.toFixed(0)} 秒，偏短`);
if (titleSc && (drop < 6 || drop > 24)) warn('片名', `片名在 ${drop} 秒出现，常见在 10–18 秒（钩子 2–4 句）`);
if (out.some(s => s.bg === 'map') && !mapdata) warn('mapdata.js', '还没有地图数据：运行 make.mjs <目录> map');
const labels = {};
for (const [id, v] of Object.entries(story.labels || {})) {
  if (!known.has(id)) { err('labels', `地名 ${id} 不存在`); continue; }
  labels[id] = labelSpec(id, v, 'labels');
}

// 推得很近的镜头：底图放大超过 2.5 倍、又没有细地形补上的，会发糊
if (mapdata?.z && !errs.length) {
  const z = mapdata.z, det = mapdata.detail || [];
  const covered = sh => det.some(d => {
    const [x0, y1] = project(sh.box[0], sh.box[1], z), [x1, y0] = project(sh.box[2], sh.box[3], z);
    const iw = Math.max(0, Math.min(x1, d.X0 + d.w) - Math.max(x0, d.X0)), ih = Math.max(0, Math.min(y1, d.Y0 + d.h) - Math.max(y0, d.Y0));
    return iw * ih >= 0.85 * (x1 - x0) * (y1 - y0) && sh.k / 2 ** (d.z - z) <= 3.2;
  });
  const soft = shots({ scenes: out, kind, sides, maxScale: story.maxScale }, known, z).filter(sh => sh.k > 2.5 && !covered(sh));
  if (soft.length) {
    const ks = soft.map(x => x.k);
    warn('地图', `第 ${[...new Set(soft.map(x => x.scene))].join('、')} 幕推得很近（底图放大 ${Math.min(...ks).toFixed(1)}–${Math.max(...ks).toFixed(1)} 倍），底图会发糊：`
      + '再跑一次 make.mjs <目录> map，会给这几幕补清楚的地形（要下载的话先问用户；不下载就加 --cached，只用缓存里有的）；或者把这几幕的 minKm 调大');
  }
}

function finish() {
  if (warns.length) console.log(`提醒（${warns.length}）：\n  - ${warns.join('\n  - ')}`);
  if (errs.length) { console.log(`剧本有 ${errs.length} 个问题，改完再跑：\n  - ${errs.join('\n  - ')}`); process.exit(1); }
}
finish();

/* ───────── 写出 ───────── */
const posterCredits = poster ? [...Object.values(images).filter(x => !x.ai && x.cap).map(x => `图：${x.cap}`).slice(0, 1), ...(Object.values(images).some(x => x.ai) ? ['含 AI 生成配图（示意）'] : [])] : undefined;
const STORY = { kind, format, title: story.title, subtitle: story.subtitle, theme, person, sides, labels, images, drop, facts: FACTS, ...(poster ? { refs: story.refs.slice(0, 3), posterCredits } : {}),
  geoNames: story.geoNames, terrainFeather: story.terrainFeather, maxScale: story.maxScale, scenes: out };
writeFileSync(P('story.data.js'), `// 由 tools/story.mjs 从 story.json 生成，不要手改\nwindow.STORY = ${JSON.stringify(STORY)};\n`);
const TL = { title: story.title, theme, size: [1920, 1080], duration, fps: 30, drop, accents, subs, subStyle: { en: subs.some(x => x.en) }, ...(draft ? { draft: true } : {}),
  ...(poster ? { poster: { t: +(out[0].t1 - 0.45).toFixed(2) } } : {}) };   // 形势图取这一幕淡出之前的最后一刻：行军走完、小注出齐
const hasMap = out.some(s => s.bg === 'map');
const scripts = [...(hasMap && existsSync(P('mapdata.js')) ? ['mapdata.js'] : []), 'engine/core.js', ...(hasMap ? ['engine/map.js'] : []), 'engine/image.js', 'story.data.js',
  ...(existsSync(P('custom.js')) ? ['custom.js'] : []), 'engine/player.js'];
const esc = x => String(x).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const inline = o => JSON.stringify(o).replace(/</g, '\\u003c');   // 放进 <script> 里的 JSON：字幕里写了 </script> 也跑不出去
writeFileSync(P('film.html'), `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(story.title || '片子')}</title>
<style>html, body { margin: 0; height: 100%; background: #000; } body { display: flex; align-items: center; justify-content: center; } canvas { display: block; }</style>
</head>
<body>
<!-- 由 tools/story.mjs 生成，不要手改：改 story.json 后重新运行 make.mjs <目录> check -->
<canvas id="c"></canvas>
<script id="timeline" type="application/json">${inline(TL)}</script>
${scripts.map(s => `<script src="${s}"></script>`).join('\n')}
</body>
</html>
`);

/* ───────── 分镜表 ───────── */
const mmss = x => `${Math.floor(x / 60)}:${(x % 60).toFixed(1).padStart(4, '0')}`;
if (poster) console.log(`剧本没问题：形势图（一张图），取 ${TL.poster.t} 秒那一刻；出图：make.mjs <目录> poster`);
else console.log(`剧本没问题：${out.length} 幕、${subs.length} 句字幕，片长 ${mmss(duration)}，片名在 ${drop} 秒${accents.length ? `，重拍 ${accents.join('、')} 秒` : ''}`);
for (const s of out) console.log(`  ${String(s.i + 1).padStart(2)} ${s.type.padEnd(7)} ${mmss(s.t0)}–${mmss(s.t1)} ${s.bg.padEnd(5)} ${s.lines[0] ? s.lines[0].zh : ''}${s.lines.length > 1 ? ` …（${s.lines.length} 句）` : ''}`);
