// 编译并检查剧本：story.json → story.data.js（播放器读的数据）+ film.html（时间轴和脚本引用）。不到 1 秒。
// 用法：node story.mjs <片子目录> [--draft]
// 字幕时长、每幕起止、行军时刻都在这里按字幕自动算；地名、图片、数字出处在这里先查一遍，查出问题就不往下渲染。
// --draft：质检没过、用户同意照样出片时由 make.mjs --force 加上，画面右上角一直标“未准出草稿”。
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { localImageProblem } from './safe.mjs';
import { hantInStory } from './hans.mjs';
import { shots, project } from './map/views.mjs';

const draft = process.argv.includes('--draft');
const pendingOk = process.argv.includes('--pending-ok');   // 只跑 check 时由 make.mjs 加上：剧本里写了 pic、还没生成的图先只提醒（质检、出片时照样拦）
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
    err(f, `JSON 写错了${pos >= 0 ? `（第 ${lines.length} 行第 ${lines[lines.length - 1].length + 1} 列附近）` : ''}：${e.message}。常见原因：最后一项后面多了逗号、用了中文引号、写了注释`);
    return null;
  }
}
const story = readJSON('story.json');
const EMBED = !!story.embedded;   // 嵌在统一剧本（film.json）里的一段：片名、片尾、钩子、片长这些整片要求由统一流程查
if (!story) finish();
{ // 模板里的占位字没替换
  const raw = readFileSync(P('story.json'), 'utf8'), left = [...new Set(raw.match(/（(替换|一个字|assets\.json|作品名|藏处|项目|小说里|史书里|12 字|每列不超过|从右往左|《书名)[^）]*）/g) || [])];
  const hant = hantInStory(story);   // 引文、书名、地名常照抄维基文库的繁体
  if (hant.length) warn('繁体字', `剧本里 ${hant.length} 处有繁体（如「${hant.slice(0, 3).map(x => x.slice(0, 16)).join('」「')}」）：画面上的字要用简体，跑 hans.mjs <目录> 一次转好（facts.md 照录原文，不动）；只有讲字形本身才保留繁体，在那一项写 "hant": "保留的理由"`);
  if (left.length) err('story.json', `还有模板占位没替换：${left.slice(0, 6).join('、')}${left.length > 6 ? ` 等 ${left.length} 处` : ''}`);
}

/* ───────── 颜色、主题 ───────── */
const THEMES = ['ink', 'gold', 'paper', 'ice', 'blueprint', 'qinglv', 'cinema'];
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

const images = {}, pending = [];
// 第一视角的图：写了 pov，或者 pic 是“从……望 / 看……”（从当事人的位置看出去）
const isPov = o => !!o && (o.pov === true || /^从[^，。]{1,24}(望|看|眺|远眺|回望)/.test(o.pic || ''));
// 讲到关键地形的字眼：江面、渡口、峡谷、关隘、沼泽、沙漠……（这一幕要推近到地形看得清）
const TERRAIN_RE = /(江面|水面|渡口|渡河|渡江|过江|过河|江心|峡谷|三峡|峡口|山谷|河谷|谷口|山口|隘口|关隘|天险|险要|栈道|蜀道|沼泽|泥泞|沙漠|流沙|戈壁|雪山|冰川|草地|浅滩|背水|水源|汲水|居高临下|悬崖|峭壁|狭道|夹道)/;
function useImage(id, where, forPerson = false, imagined = false, pic = null) {
  if (!id) return null;
  const a = assets.find(x => x.id === id || x.file === id || path.basename(String(x.file)) === id);
  if (!a && pic && pendingOk) { if (!pending.includes(id)) pending.push(id); return null; }
  if (!a && pic) { err(where, `图片 ${id} 还没生成：跑 tools/image/plan.mjs <目录> 出生图清单，按清单生成后用 ingest.mjs <目录> --url ${id}=<链接> 下载登记`); return null; }
  if (!a) { err(where, `图片 ${id} 没有登记在 assets.json（用 tools/image/ingest.mjs 登记）`); return null; }
  const bad = localImageProblem(dir, a.file);   // 只认片子目录里的本地图片：网址、绝对路径、..、目录外的链接、不是图片的文件都不行
  if (bad) { err(where, bad); return null; }
  if (a.ai && a.evidence === true) err(where, `${a.file} 是 AI 图，assets.json 里 evidence 要写 false`);
  if (forPerson && a.ai && !imagined && !a.imagined) err(where, `${a.file} 是 AI 图：当人物画像要在卡片里写 "imagined": true（画面标“AI 想象”）；有古画画像时优先用古画`);
  if (!a.ai && !a.fit && !noFit.has(a.id)) { noFit.add(a.id); warn(where, `真图 ${a.id} 没写为什么合适：先看说明和缩略图，确认画的是这个人、这件事，是史书不是小说，年代身份对，看得清，放在这一刻合适，再在 assets.json 这一条写 "fit": "画的是什么、用在哪一幕、为什么合适"（不合适就换图、改用 AI 图或不配）`); }
  images[a.id] = { file: a.file, ai: !!a.ai, ...(a.ai && a.imagined ? { imagined: true } : {}), cap: a.cap || (a.ai ? null : a.attribution || null), cap2: a.cap2 || null, ...(!a.ai && a.fit ? { fit: a.fit } : {}) };
  return a.id;
}
const noFit = new Set();   // 没写 fit 的真图只提醒一次
// 人物标记用头像：person.avatar 写了就用（古画画像裁成圆形、或 AI 定妆像）；没写但登记过定妆像 look，就用它
// 将旗：moves、units 写了 name（主将名字，1–4 字）就画成一面竖旗，旗上写名字
const bannerOf = (o, where) => {
  if (o.name === undefined) return null;
  if (typeof o.name !== 'string' || ![...o.name].length || [...o.name].length > 4) { err(where, 'name 写主将的名字（1–4 字，如“周瑜”），画成一面将旗'); return null; }
  return o.name;
};
const avatarOf = (id, where) => { const a = useImage(id, where, true, true); if (a && images[a].ai) images[a].imagined = true; return a; };
if (person && (story.person.avatar || assets.some(x => x.id === 'look'))) {
  person.avatar = avatarOf(story.person.avatar || 'look', 'person.avatar');
  for (const k of ['avatarFx', 'avatarFy']) if (story.person[k] !== undefined) person[k] = story.person[k];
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
const R = 6371, rad = Math.PI / 180, clamp = (x, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
// 路线怎么走的：每种画法不同（引擎 MODE），走着的时候路线旁边挂这个标签。没写 by 时按字幕里的词猜，按这个先后（流放优先于舟行：押着坐船也是流放）
const BY = { walk: '游历', ride: '骑行', boat: '舟行', march: '行军', exile: '流放', flee: '避乱', summon: '奉诏' };
const BY_RE = [['exile', /流放|长流|发配|贬谪|贬为|贬到|谪居|押解|押送|被押|囚/], ['flee', /避乱|避难|逃难|逃亡|出逃|出奔|奔逃|躲避/],
  ['march', /行军|进军|出兵|出征|征讨|北伐|东征|西征|南征|勤王|从军|率军|领兵|大军/], ['summon', /奉诏|应诏|应召|召入|征召|赴召|赴任|上任/],
  ['boat', /舟|船|帆|顺流|逆流|溯江|溯流|东下|下江|三峡|渡江|渡河|泛舟|江行|水路|运河/], ['ride', /骑|策马|驰马|驿马|快马/]];
const inferBy = text => (BY_RE.find(([, re]) => re.test(text)) || ['walk'])[0];
const TER = { marsh: '沼泽', mountain: '山地', forest: '林地', plain: '平原', water: '水泽', desert: '沙漠' };   // 地形区域
const MK = { fire: '火攻', ships: '战船', camp: '营寨', ambush: '伏兵', flood: '水淹', clash: '交战' };          // 战场标记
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
  if (!EMBED && !scenesIn.some(x => x.type === 'title')) err('scenes', '缺片名幕（{ "type": "title" }），配乐的重拍落在这里');
  if (!EMBED && scenesIn[scenesIn.length - 1]?.type !== 'end') err('scenes', '最后一幕要是 { "type": "end" }（片尾参考和留题）');
  if (!EMBED && scenesIn[0] && scenesIn[0].type !== 'hook') warn('scenes', '第一幕建议是 hook（钩子），先抛问题再出片名');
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
  // 字幕说到哪，画面就到哪：在这一幕的字幕里找一个词，返回第几句（从 0 数）和它在句中的位置；找不到返回 null
  const said = word => { if (!word) return null; for (const [k, l] of s.lines.entries()) { const pos = l.zh.indexOf(word); if (pos >= 0) return { k, pos, len: [...l.zh].length }; } return null; };
  const lcs = (x, y) => { let best = 0; for (let i = 0; i < x.length; i++) for (let j = 0; j < y.length; j++) { let n = 0; while (x[i + n] && x[i + n] === y[j + n]) n++; if (n > best) best = n; } return best; };
  const lineLike = text => { // 和哪一句字幕最像（至少有两个字连着一样）
    let best = 1, k = null;
    for (const [i, l] of s.lines.entries()) { const n = lcs(String(text || ''), l.zh); if (n > best) { best = n; k = i; } }
    return k;
  };
  const nameOf = id => known.get(id)?.name || id;
  // 路线每一站什么时候到：字幕里说到哪个地名，就在那一句走到那里（同一句里按说到的先后）；最后几站没说到的，在上一个说到的地方的下一句走完
  // （一个都没说到就在第 1 句走完，后面几句停在目的地讲那里的事）；中间没说到的站按距离分时间。每站之间至少走 0.8 秒
  const stopTimes = (ids, a0) => {
    const n = ids.length - 1, at = new Array(n + 1).fill(null), L = s.lines, end = s.t1 - 0.5;
    // 镜头从上一幕推过来要一会儿（和引擎一样：0.7–1.8 秒）：等镜头到位再走，人物标记的移动不和镜头的移动叠在一起
    const prev = out[out.length - 1], settle = prev && prev.bg === 'map' ? s.t0 + Math.min(1.8, Math.max(0.7, 0.3 * (s.t1 - s.t0))) : s.t0;
    at[0] = Math.max(a0, settle);
    for (let j = 1; j <= n; j++) {
      const nm = nameOf(ids[j]), h = said(nm);
      if (h) { const l = L[h.k], f = clamp(0.35 + 0.5 * ((h.pos + [...nm].length) / h.len), 0.35, 0.85); at[j] = l.a + f * (l.b - l.a); }
    }
    let lastK = -1;
    for (let j = 1; j <= n; j++) if (at[j] !== null) lastK = Math.max(lastK, L.findIndex(l => at[j] <= l.b + 0.25));
    if (at[n] === null) { const l = L[Math.min(lastK + 1, L.length - 1)]; at[n] = l.b - 0.3; }
    const d = [0]; for (let j = 1; j <= n; j++) d.push(d[j - 1] + km(ids[j - 1], ids[j]));
    for (let j = 1; j < n; j++) if (at[j] === null) { // 中间没说到的：在前后两个已定的站之间按距离分
      let q = j + 1; while (at[q] === null) q++;
      const p = j - 1; at[j] = at[p] + (at[q] - at[p]) * ((d[j] - d[p]) / Math.max(1e-9, d[q] - d[p]));
    }
    // 每一段至少走多久：按这一段占画面的比例（横穿整个画面的一段至少 2.8 秒）。走得太快，人物标记会被按速度淡掉、一停又亮，看着像闪；
    // 说到的先后和路线顺序对不上时也往后顺。真不够就晚一点到
    const pl = [...new Set([...ids, ...(s0.show || []).map(x => (typeof x === 'string' ? x : x.id)), ...(s0.frame || []), ...(s0.key || [])])].map(id => known.get(id)).filter(p => p && p.lat !== undefined);
    const midLat = pl.reduce((m, p) => m + p.lat, 0) / Math.max(1, pl.length);
    const spanKm = Math.max(200, R * rad * Math.max((Math.max(...pl.map(p => p.lon)) - Math.min(...pl.map(p => p.lon))) * Math.cos(midLat * rad), (Math.max(...pl.map(p => p.lat)) - Math.min(...pl.map(p => p.lat))) * 16 / 9));
    for (let j = 1; j <= n; j++) at[j] = Math.max(at[j], at[j - 1] + clamp(0.8 + 2 * (d[j] - d[j - 1]) / spanKm, 0.8, 3));
    if (at[n] > end) return null;   // 这一幕太短、路太长，排不下：照旧整幕匀着走（不等镜头，路线一气走完）
    return at;
  };

  // 背景：图片 > 写明的 bg > 按类型（地图幕、钩子、数字幕默认地图；片名、引文、自定义跟着上一幕；对照、片尾是素底）
  const prevOut = out[out.length - 1];
  if (s0.image) s.image = useImage(s0.image, `${W}image`, false, false, s0.pic);
  // 第一视角：写了 "pov": true，或者 pic 写成“从……望 / 看……”（整屏图、插图卡都算；有详有略的提醒要看高潮里有没有）
  if ((s0.image && isPov(s0)) || (s0.card && s0.card.type === 'scene' && isPov(s0.card))) s.pov = true;
  if (s0.bg && !['map', 'plain'].includes(s0.bg)) err(`${W}bg`, 'bg 只能是 map 或 plain（要图片背景就写 "image": "图片 id"）');
  s.bg = s.image || pending.includes(s0.image) ? 'image' : s0.bg ? s0.bg
    : ['map', 'hook', 'stat'].includes(type) ? (hasMapScenes ? 'map' : 'plain')
    : ['title', 'quote', 'custom'].includes(type) ? (prevOut ? (prevOut.bg === 'map' ? 'map' : 'plain') : (hasMapScenes ? 'map' : 'plain'))
    : 'plain';
  if (type === 'image' && !s.image && !pending.includes(s0.image)) err(W, 'image 幕要写 "image": "图片 id"');
  if (s0.fit !== undefined) { if (!['cover', 'contain'].includes(s0.fit)) err(`${W}fit`, 'fit 只能是 cover（铺满，默认）或 contain（整幅放进画面，竖幅画像、长卷用）'); else if (s.image) s.fit = s0.fit; }
  if (s.image && s0.move) s.kb = ({ in: { from: { zoom: 1.02 }, to: { zoom: 1.14 } }, out: { from: { zoom: 1.14 }, to: { zoom: 1.02 } },
    left: { from: { zoom: 1.12, fx: 0.62 }, to: { zoom: 1.12, fx: 0.38 } }, right: { from: { zoom: 1.12, fx: 0.38 }, to: { zoom: 1.12, fx: 0.62 } },
    up: { from: { zoom: 1.12, fy: 0.62 }, to: { zoom: 1.12, fy: 0.38 } }, down: { from: { zoom: 1.12, fy: 0.38 }, to: { zoom: 1.12, fy: 0.62 } } })[s0.move]
    || (err(`${W}move`, 'move 只能是 in / out / left / right / up / down'), undefined);
  if (type === 'quote' || type === 'compare' || (type === 'custom' && s0.dim)) s.dim = s.bg === 'plain' ? 0 : (s0.dim ?? 0.8);
  if (s0.accent) s.accent = true;
  if (s0.climax) s.climax = true;   // 高潮那几幕：放慢讲足、镜头推近（有详有略，见 SKILL.md 第 5 步）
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
        const at = s0.goLines || !s.lines.length ? null : stopTimes(ids, a);   // 写了 goLines 就照旧铺满那几句
        // 怎么走的：剧本写了 by 就照写的；没写就看这一幕的字幕（说到“长流夜郎”是流放，“奉诏入京”是奉诏，“顺流东下”是舟行……）
        const by = s0.by ?? inferBy(s.lines.map(l => l.zh).join('，'));
        if (!BY[by]) err(`${W}by`, `by 只能是 ${Object.entries(BY).map(([k, v]) => `${k}（${v}）`).join('、')}`);
        const how = s0.how === false ? null : s0.how !== undefined ? String(s0.how) : by === 'walk' ? null : BY[by] || null;   // 游历默认不挂标签（点线就是游历），别的挂“舟行”“流放”……
        if (how && [...how].length > 8) err(`${W}how`, `「${how}」太长，路线标签不超过 8 字`);
        if (how) ledger(how, `${W}how`);
        m.go = { ids, a: +a.toFixed(2), b: +(at ? at[at.length - 1] : b).toFixed(2), ...(at ? { at: at.map(x => +x.toFixed(2)) } : {}), dashed: !!s0.goDashed, by, ...(how ? { how } : {}) };
        legsAll.push(m.go);
        ids.forEach((id, k) => addShow(id, 2, `${W}go`));
      } else if (ids.length === 1 && !last) warn(`${W}go`, 'go 至少要两个地名（出发、到达）');
    }
    for (const [k, mv] of (s0.moves || []).entries()) {
      const where = `${W}第 ${k + 1} 支军队`;
      const ban = bannerOf(mv, where), ban2 = mv.name2 !== undefined ? bannerOf({ name: mv.name2 }, `${where}name2`) : null;
      if (!ban && (!mv.ch || [...mv.ch].length !== 1)) err(where, 'ch 要写一个字（如“备”），或者写 name（主将的名字，画成一面将旗）');
      const ids = (mv.path || []).filter(id => checkPlace(id, where));
      if (ids.length < 2) { err(where, 'path 至少两个地名'); continue; }
      const [a, b] = span(mv, where), d = ids.slice(1).map((id, j) => km(ids[j], id)), tot = d.reduce((p, q) => p + q, 0) || 1;
      let acc = 0;
      const path_ = ids.map((id, j) => { if (j) acc += d[j - 1]; return [+(a + (b - a) * (acc / tot)).toFixed(2), id]; });
      const dies = mv.dies ? +lineAt(mv.dies, where).toFixed(2) : null;
      const park = parkOf(mv.park, where);
      if (dies !== null && dies < b - 0.05) warn(where, `dies 在第 ${mv.dies} 句，军队还没走到终点就倒下了（一般写走到之后的那句）`);
      movesAll.push({ ids, color: sideColor(mv.side, where), dashed: !!mv.retreat });
      m.moves.push({ ch: mv.ch || [...(ban || '?')][0], ch2: mv.ch2, ...(ban && !mv.avatar ? { banner: ban } : {}), ...(ban2 ? { banner2: ban2 } : {}),
        color: sideColor(mv.side, where), path: path_, until: +(dies !== null ? dies + 0.6 : mv.stay === false ? b + 1.5 : s.t1 + 0.3).toFixed(2),
        dashed: !!mv.retreat, keep: mv.keep ?? 0, ...(dies !== null ? { dies } : {}), ...(park ? { park } : {}), ...(mv.river === false ? { river: false } : {}),
        ...(mv.avatar ? { avatar: avatarOf(mv.avatar, `${where}avatar`) } : {}), ...(mv.avatar2 ? { avatar2: avatarOf(mv.avatar2, `${where}avatar2`) } : {}) });
      ids.forEach(id => addShow(id, 1, where));
    }
    for (const [k, u] of (s0.units || []).entries()) {
      const where = `${W}第 ${k + 1} 个驻军标记`;
      if (!checkPlace(u.at, where)) continue;
      const ban = bannerOf(u, where);
      if (!ban && (!u.ch || [...u.ch].length !== 1)) err(where, 'ch 要写一个字（如“仁”），或者写 name（守将的名字，画成一面将旗）');
      const a = u.line ? lineAt(u.line, where) : s.t0 + 0.4;
      const b = u.until === undefined || u.until === 'end' ? s.t1 : typeof u.until === 'number' ? lineAt(u.until, where, true) : s.t1;
      const park = parkOf(u.park, where);
      m.units.push({ ch: u.ch || [...(ban || '?')][0], ...(ban && !u.avatar ? { banner: ban } : {}), color: sideColor(u.side, where), at: u.at, a: +a.toFixed(2), b: +b.toFixed(2), ...(u.dies ? { dies: +lineAt(u.dies, where).toFixed(2) } : {}), ...(park ? { park } : {}),
        ...(u.avatar ? { avatar: avatarOf(u.avatar, `${where}avatar`) } : {}) });
      addShow(u.at, 1, where);
    }
    const arrive = id => { const g = m.go; if (!g) return null; const j = g.ids.lastIndexOf(id); return j < 1 ? null : g.at ? g.at[j] : g.b; };   // 人物走到这个地方的时刻
    const whenSaid = (word, id) => { const h = said(word); return h ? s.lines[h.k].a : arrive(id); };   // 字幕说到它的那一句；没说到就等人物走到那里
    for (const [k, n] of (s0.notes || []).entries()) {
      const where = `${W}第 ${k + 1} 条小注`;
      if (!checkPlace(n.at, where)) continue;
      if ([...(n.text || '')].length > 12) err(where, `「${n.text}」太长，小注不超过 12 字`);
      ledger(n.text || '', where);
      m.notes.push({ at: n.at, text: n.text, t: +((n.line ? lineAt(n.line, where) : (whenSaid(nameOf(n.at), n.at) ?? s.t0 + 0.5)) + 0.3).toFixed(2), kind: n.kind, color: color(n.color, where), ...(n.until ? { until: lineAt(n.until, where, true) } : {}),
        ...(n.dx !== undefined ? { dx: n.dx } : {}), ...(n.dy !== undefined ? { dy: n.dy } : {}) });
      addShow(n.at, 1, where, { key: true });   // 小注讲的地方，地名本身也要看得见
    }
    // 地形区域：打仗时地形要看得出来——这一片是沼泽、山地、林地、平原、水泽还是沙漠（淡色一片 + 纹样 + 名字）
    for (const [k, a] of (s0.terrain || []).entries()) {
      const where = `${W}第 ${k + 1} 块地形`;
      if (!TER[a.type]) { err(where, `type 只能是 ${Object.entries(TER).map(([x, y]) => `${x}（${y}）`).join('、')}`); continue; }
      if (!checkPlace(a.at, where)) continue;
      const lab = a.label === false ? null : a.label ?? (['feature', 'lake', 'marsh', 'mountain'].includes(known.get(a.at)?.kind) ? known.get(a.at).name : null);   // at 是山、湖、泽这类地名时，默认就写它的名字
      if (lab && [...lab].length > 10) err(where, `「${lab}」太长，不超过 10 字`);
      if (lab) ledger(lab, where);
      if (!(+(a.r ?? 40) > 0 && +(a.r ?? 40) <= 400)) err(where, 'r 是这片地形的半径（公里，1–400）');
      if (a.stretch !== undefined && !(a.stretch >= 0.4 && a.stretch <= 4)) err(where, 'stretch 是东西拉长几倍（0.4–4，大于 1 东西长、小于 1 南北长）');
      (m.terrain ||= []).push({ type: a.type, at: a.at, r: +(a.r ?? 40), label: lab, t: +((a.line ? lineAt(a.line, where) : s.t0 + 0.3) + 0.2).toFixed(2), ...(a.until ? { until: lineAt(a.until, where, true) } : {}),
        ...(a.stretch !== undefined ? { stretch: +a.stretch } : {}) });
    }
    // 战场标记：火攻、战船（自动摆到最近的河上）、营寨、伏兵、水淹、交战
    for (const [k, x] of (s0.marks || []).entries()) {
      const where = `${W}第 ${k + 1} 个战场标记`;
      if (!MK[x.type]) { err(where, `type 只能是 ${Object.entries(MK).map(([a, b]) => `${a}（${b}）`).join('、')}`); continue; }
      if (!checkPlace(x.at, where)) continue;
      if (x.label && [...x.label].length > 8) err(where, `「${x.label}」太长，不超过 8 字`);
      if (x.label) ledger(x.label, where);
      const like = x.line ? null : lineLike(`${x.label || ''}${MK[x.type]}`);
      const mt = +((x.line ? lineAt(x.line, where) : like !== null ? s.lines[like].a : s.t0 + 0.5) + 0.2).toFixed(2), mu = x.until ? lineAt(x.until, where, true) : null;
      // 没写 line 时按标签对字幕，可能对到 until 之后的那句：出来之前就该收了，一直看不见（10-27 郑和“宝船”对到了“停掉宝船”那句）
      if (mu !== null && mu <= mt) err(where, `从第 ${s.lines.findIndex(l => l.a + 0.2 >= mt - 0.01) + 1} 句才出来，until 却在第 ${x.until} 句结束，一直看不见：写 "line": 1（或别的句号）定什么时候出来`);
      (m.marks ||= []).push({ type: x.type, at: x.at, color: sideColor(x.side, where), label: x.label ?? null,
        t: mt, ...(mu !== null ? { until: mu } : {}),
        ...(x.r ? { r: +x.r } : {}), ...(x.n ? { n: Math.min(12, Math.max(1, +x.n)) } : {}), ...(x.chained ? { chained: true } : {}) });
      addShow(x.at, 1, where);
    }
    // 州名、势力名：淡淡的大字铺在那一带（只是字：不画边界、不涂疆域），比如“荆州”“江东”，或者“曹军”“孙刘联军”
    for (const [k, g] of (s0.regions || []).entries()) {
      const where = `${W}第 ${k + 1} 个州名`;
      if (!g.name || [...g.name].length > 4) { err(where, 'name 写州名或势力名（不超过 4 字，如“荆州”“江东”）'); continue; }
      if (!checkPlace(g.at, where)) continue;
      ledger(g.name, where);
      (m.regions ||= []).push({ name: g.name, at: g.at, ...(g.side ? { color: sideColor(g.side, where) } : g.color ? { color: color(g.color, where) } : {}),
        ...(g.dx !== undefined ? { dx: +g.dx } : {}), ...(g.dy !== undefined ? { dy: +g.dy } : {}), t: +((g.line ? lineAt(g.line, where) : s.t0) + 0.2).toFixed(2), ...(g.until ? { until: lineAt(g.until, where, true) } : {}) });
    }
    for (const [k, v] of (s0.avatars || []).entries()) {   // 头像：人物出场、相逢时挂在地名旁边（画的都是真人：AI 图一律标“AI 想象”）
      const where = `${W}第 ${k + 1} 个头像`;
      if (!checkPlace(v.at, where)) continue;
      if (!v.name || [...v.name].length > 8) err(where, '头像要写 name：这个人叫什么（不超过 8 字）');
      if (!v.image) { err(where, '头像要写 image（这张图的 id）和 pic（画谁、什么神情）'); continue; }
      const id = useImage(v.image, where, false, true, v.pic);
      if (id && images[id].ai) images[id].imagined = true;
      if (v.name) ledger(v.name, where);
      const who = String(v.name || '').replace(/（.*?）|\(.*?\)/g, '');   // “李白（后人所绘）”按“李白”找
      if (id || pending.includes(v.image)) (s.avatars ||= []).push({ image: id, name: v.name, at: v.at, t: +((v.line ? lineAt(v.line, where) : (whenSaid(who, v.at) ?? s.t0 + 0.5)) + 0.2).toFixed(2),
        ...(v.until ? { until: lineAt(v.until, where, true) } : {}), ...(id && images[id].ai ? { aiTag: 'AI 想象' } : {}),
        ...(v.fx !== undefined ? { fx: v.fx } : {}), ...(v.fy !== undefined ? { fy: v.fy } : {}), ...(v.zoom ? { zoom: v.zoom } : {}) });
      addShow(v.at, 1, where);   // 头像挂在哪个地名旁边，那个地名要显示（不升成重点：人物到站时照常让路）
    }
    if (s0.river) { // 高亮一条河；between 两个地名：只提亮这两地之间的一段（如赤壁到乌林的长江），label 在这一段旁边写字
      const r = typeof s0.river === 'string' ? { name: s0.river } : s0.river;
      if (r.between && !(Array.isArray(r.between) && r.between.length === 2 && r.between.every(id => checkPlace(id, `${W}river.between`)))) err(`${W}river.between`, 'between 写两个地名：["chibi", "wulin"]');
      if (r.label && [...r.label].length > 6) err(`${W}river.label`, `「${r.label}」太长，不超过 6 字`);
      if (r.label && !r.between) warn(`${W}river.label`, 'label 要和 between 一起写（写在两地之间那一段旁边）；只写 label 不会显示');
      if (r.label) ledger(r.label, `${W}river`);
      m.river = { name: r.name, part: r.part ?? null, a: r.line ? lineAt(r.line, `${W}river`) : s.t0, b: s.t1, color: color(r.color, `${W}river`), ...(r.between ? { between: r.between } : {}), ...(r.label ? { label: r.label } : {}) };
    }
    if (s0.riverNames === false) m.riverNames = false;   // 只这一幕不自动写河名（全片关掉写在顶层）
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
    m.steps = (s0.focus || []).map((f, k) => { // 幕中推镜头：frame 不写就是这一幕的取景；minKm 推近后画面宽多少公里（一句句往近里推）
      (f.frame || []).forEach(id => checkPlace(id, `${W}focus`));
      if (f.minKm !== undefined && !(f.minKm > 0)) err(`${W}第 ${k + 1} 个 focus`, 'minKm 写推近后画面宽多少公里（正数，如 12）');
      // 第 1 句的 focus 就当这一幕的取景：换幕时镜头本来就要推 0.7–1.8 秒，第 1 句再推会把那段推移截成半秒，镜头一跳、地名一闪（10-27 官渡放火那一幕）
      if (f.line === 1 && f.move === undefined) { m.frame = f.frame || frame; if (f.minKm > 0) m.minKm = f.minKm; return null; }
      // 后面拉回来、没写 minKm 的：用这一幕原来的宽度（第 1 句的推近改了这一幕的 minKm）
      const mk = f.minKm > 0 ? f.minKm : m.minKm !== s0.minKm ? (s0.minKm || 160) : null;
      return { t: +(lineAt(f.line, `${W}第 ${k + 1} 个 focus`) - 0.2).toFixed(2), frame: f.frame || frame, move: f.move, ...(mk ? { minKm: mk } : {}) };
    }).filter(Boolean);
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
        if (s0.year && s.lines.length > 1) { const h = said(y.era) || said(String(y.year)); if (h && h.k > 0) s.year.t = s.lines[h.k].a; }   // 前几句还在讲之前的事：说到这一年时年份框再翻
        prevYear = y;
      }
    }
  } else if (s0.show || s0.go || s0.moves) err(W, '只有地图幕（map、hook、stat）才能写 show、go、moves');

  // 卡片
  if (s0.card) {
    const c = s0.card, where = `${W}card`, side = c.side || 'right';
    const like = c.line ? null : lineLike([c.cap, c.cap2, c.pic, c.title, ...(c.text || []), ...(c.lines || [])].filter(Boolean).join(''));
    const reach = !c.line && like === null && c.type === 'scene' && s.map?.go ? s.map.go.b - 0.2 : null;   // 插图多半画的是到了目的地以后的事
    const ct = +((c.line ? lineAt(c.line, where) : like !== null ? s.lines[like].a : Math.max(reach ?? 0, s.lines[0]?.a ?? s.t0)) + 0.2).toFixed(2);
    if (c.type === 'quote') {
      if (!Array.isArray(c.text) || !c.text.length) err(where, 'quote 卡片要写 text：["第一列", "第二列"]（每列不超过 10 字，从右往左读）');
      else if (c.text.some(x => [...x].length > 10)) err(where, '竖排引文每列不超过 10 字');
      if (!c.src) err(where, '引文要写出处 src（如“《三國志·法正傳》”）');
      s.card = { type: 'quote', side, t: ct, cols: c.text || [], src: c.src || '', seal: c.seal };
    } else if (c.type === 'portrait' || c.type === 'picture') {
      const id = useImage(c.image, where, c.type === 'portrait', !!c.imagined);
      if (c.type === 'portrait' && !c.cap) err(where, '画像要写图注 cap（如“清人绘诸葛武侯（后人所绘）”）');
      s.card = { type: c.type, side, t: ct, image: id, cap: c.cap, cap2: c.cap2, ...(c.imagined || images[id]?.imagined ? { aiTag: 'AI 想象' } : {}) };
    } else if (c.type === 'scene') { // 插图卡（画中画）：地图一侧弹出这件事的插图
      const id = useImage(c.image, where, false, !!c.imagined, c.pic);
      if (c.cap && [...c.cap].length > 16) err(where, `图注「${c.cap}」超过 16 字`);
      if (c.cap) ledger(c.cap, where);
      s.card = { type: 'scene', side, t: ct, image: id, cap: c.cap, ...(c.imagined || images[id]?.imagined ? { aiTag: 'AI 想象' } : {}) };
    } else if (c.type === 'info') {
      (c.lines || []).forEach(x => { if ([...x].length > 14) err(where, `「${x}」超过 14 字`); ledger(x, where); });
      // 清单一行对一句字幕：每行等和它最像的那句字幕（卡片出现以后、不早于上一行）说到时再亮；对不上的跟在上一行后面；一行都对不上就照旧一下亮完
      const rowT = [];
      let kPrev = Math.max(0, s.lines.findIndex(l => l.a + 0.2 >= ct - 0.01)), kLast = -1, tLast = ct, hit = 0;
      for (const x of c.lines || []) {
        let best = 1, kk = null;
        for (let i = kPrev; i < s.lines.length; i++) { const n = lcs(String(x), s.lines[i].zh); if (n > best) { best = n; kk = i; } }
        let tr = kk === null ? tLast + 0.5 : kk === kLast ? tLast + 0.6 : Math.max(ct + 0.3, s.lines[kk].a + 0.2);   // 两行对着同一句：第二行跟在后面
        tr = Math.max(tr, tLast + 0.3);
        if (kk !== null) { hit++; kPrev = kLast = kk; }
        rowT.push(+tr.toFixed(2)); tLast = tr;
      }
      s.card = { type: 'info', side, t: ct, title: c.title, lines: c.lines || [], ...(hit >= 2 ? { rowT } : {}) };
    } else err(where, 'card.type 只能是 quote / portrait / picture / scene / info');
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
    // 真图出处全列上；同一出处的合并写：“曹操像、诸葛亮像（明《三才图会》）”（以前只列前 3 张、拼成一行，画像一多就出画）
    const groups = new Map();
    for (const cap of [...new Set(Object.values(images).filter(x => !x.ai && x.cap).map(x => x.cap))]) {
      const m = cap.match(/^(.+?)[（(](.+)[）)]$/) || cap.match(/^(.+?) · (.+)$/), key = m ? m[2] : cap;
      if (!groups.has(key)) groups.set(key, { names: [], tail: m ? (cap.includes('（') || cap.includes('(') ? `（${m[2]}）` : ` · ${m[2]}`) : '' });
      if (m) groups.get(key).names.push(m[1]); else groups.get(key).whole = cap;
    }
    const imgCredits = [...groups.values()].map(g => g.whole || `${g.names.join('、')}${g.tail}`);
    const aiN = Object.values(images).filter(x => x.ai).length;
    s.end = { ask: s0.ask, refs: (story.refs || []).slice(0, 6), credits: [...(imgCredits.length ? [`图：${imgCredits.join('；')}`] : []), ...(aiN ? [`AI 生成配图 ${aiN} 张（${Object.values(images).some(x => x.ai && x.imagined) ? '人物为想象，非真实画像' : '示意'}）`] : [])], note: s0.note };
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
if (!out.some(s => s.accent)) { const c = out.find(s => s.climax); if (c) c.accent = true; }   // 没另写重拍时，重拍落在高潮的第一幕
const accents = out.filter(s => s.accent).map(s => +((s.lines[0]?.a ?? s.t0) + 0.05).toFixed(2));
if (duration > 180) warn('片长', `${duration.toFixed(0)} 秒，超过 3 分钟；砍掉次要的幕`);
if (duration < 80 && !poster && !EMBED) warn('片长', `${duration.toFixed(0)} 秒，偏短`);
if (titleSc && (drop < 6 || drop > 24)) warn('片名', `片名在 ${drop} 秒出现，常见在 10–18 秒（钩子 2–4 句）`);
if (out.some(s => s.bg === 'map') && !mapdata) warn('mapdata.js', '还没有地图数据：运行 make.mjs <目录> map');
// 画面单一：连着好几幕都只有地图（没有插图、画像、引文卡、自定义画面），观众会看腻
if (!poster) {
  const bare = s => s.bg === 'map' && s.type !== 'title' && !s.custom && !s.stat && !(s.card && s.card.type !== 'info') && !(s.avatars || []).length;
  const runs = [];
  out.forEach((s, k) => { if (!bare(s)) return; const r = runs[runs.length - 1]; if (r && r.b === k - 1) { r.b = k; r.sec += s.t1 - s.t0; } else runs.push({ a: k, b: k, sec: s.t1 - s.t0 }); });
  // 有详有略：高潮要标出来，时间给够（交代背景的并一并、一幕两三句）
  const body = out.filter(s => !['hook', 'title', 'end'].includes(s.type)), bodySec = body.reduce((a, s) => a + s.t1 - s.t0, 0);
  const climax = out.filter(s => s.climax), cSec = climax.reduce((a, s) => a + s.t1 - s.t0, 0);
  if (body.filter(s => s.bg === 'map').length >= 4) {
    if (!climax.length && !EMBED) warn('有详有略', '没有标出高潮：在决定胜负（战役）或人物命运转折（行程）的那一两幕写 "climax": true，放慢、拆开讲、镜头推近，一般占正文三分之一；交代背景的几件事并成一两幕、一幕两三句（见 SKILL.md 第 5 步）');
    else if (cSec < 0.25 * bodySec) warn('有详有略', `高潮（第 ${climax.map(s => s.i + 1).join('、')} 幕）只有 ${cSec.toFixed(0)} 秒，占正文 ${Math.round((100 * cSec) / bodySec)}%：把史料里的细节拆开讲，一句一个画面变化；交代背景的几幕并一并、每幕两三句。高潮一般占正文三分之一`);
  }
  // 第一视角：高潮里（第一幕到最后一幕之间，连同夹在中间的整屏图）至少一张从当事人的位置看出去的画面
  if (climax.length) {
    const a = out.indexOf(climax[0]), b = out.indexOf(climax[climax.length - 1]);
    if (!out.slice(a, b + 1).some(s => s.pov)) warn('第一视角', '高潮里还没有第一视角的画面：配一两张从当事人的位置看出去的整屏图或插图卡（写 "pov": true，pic 写“从……望向……”），比如从黄盖的船头望北岸连成一片的曹军战船、马谡在山头望见魏军截断水道、玄奘在沙漠里四顾无人；没有生图工具时用引文卡代替');
  }
  // 讲清楚（学生视角）：一部片围着一个问题讲、结尾回答；点名的人少、出场交代身份；字幕用白话；每幕说清为什么（SKILL.md 第 5 步“先定问题”）
  if (body.length >= 4) {
    const Q = typeof story.question === 'string' && !/（替换|TODO/.test(story.question) ? story.question.trim() : '', s0 = s => story.scenes[s.i] || {};
    const hook = out.find(s => s.type === 'hook');
    if (!Q) warn('讲清楚', '没写这部片要回答的问题：story.json 顶层写 "question"（战役：弱的一方凭什么赢、强的为什么输；人物：他想要什么、为什么没得到或怎么得到；事件：为什么开始、为什么停下）。钩子最后一句把它问出来，结尾“回到开头”回答');
    else {
      if (hook && !hook.lines.some(l => /[？?]/.test(l.zh))) warn('讲清楚', `钩子没把问题抛出来：钩子最后一句问“${Q}”`);
      if (!body.slice(-3).some(s => s0(s).answer || s.type === 'compare' || (s.card && s.card.type === 'info')))
        if (!EMBED) warn('讲清楚', `结尾没回答开头的问题（${Q}）：最后一两幕“回到开头”，用对照（compare）或清单卡（card.type 写 info）把原因列成 2–4 条，那一幕写 "answer": true`);
    }
    const lines = out.flatMap(s => s.lines.map(l => ({ s, zh: l.zh })));
    if (!Array.isArray(story.cast) || story.cast.some(c => /（替换|TODO/.test(`${c?.name}${c?.who || ''}`))) warn('讲清楚', '没写人物表：顶层写 "cast": [{ "name": "许攸", "who": "袁绍的谋士" }]，家喻户晓的加 "famous": true。点名的人一般不超过五个，其余写身份（“攻营的袁军大将”“新皇帝”）；第一次出场那句或下一句交代他是谁、站哪边');
    else {
      const minor = story.cast.filter(c => c && c.name && !c.famous);
      if (minor.length > 5) warn('人物太多', `点名的人有 ${minor.length} 个（${minor.map(c => c.name).join('、')}）：学生三分钟里记不住这么多，只留推动因果的几个，其余写身份`);
      for (const c of minor) {
        const k = lines.findIndex(x => x.zh.includes(c.name));
        if (k < 0) continue;
        const near = lines.slice(Math.max(0, k - 1), k + 2).map(x => x.zh).join('');   // 前一句、这一句、后一句里交代了都算
        const role = String(c.who || '').split(/[，,、的\s（）()；;：:／/]+/).filter(Boolean).pop() || '';   // 身份里最后那个角色词：谋士、宦官、降将、宰相……
        const keys = [String(c.who || ''), role, ...([...role].length >= 4 ? [role.slice(-2)] : [])].filter(w => [...w].length >= 2);
        if (!c.who) warn('人物交代', `cast 里「${c.name}」没写 who（他是谁、站哪边）`);
        else if (!keys.some(w => near.includes(w))) warn('人物交代', `「${c.name}」第一次出现在第 ${lines[k].s.i + 1} 幕「${lines[k].zh}」，前后句都没交代他是谁（${c.who}）`);
      }
    }
    // 文言词：原话放引文卡、字幕用白话说（引号里的原话、诗句不算）
    const WEN = /乃|遂|焉|矣|哉|曰|汝|吾|弗|毋|亦|皆|斫|跣|羸|衔枚|辎重|(?<!劝)谏|遁|薨|殁|卒于|诛|戮/g;
    const wen = lines.map(x => ({ ...x, w: [...new Set(x.zh.replace(/「[^」]*」|“[^”]*”|"[^"]*"/g, '').match(WEN) || [])] })).filter(x => x.w.length);
    if (wen.length) warn('白话', `${wen.slice(0, 6).map(x => `第 ${x.s.i + 1} 幕「${x.zh}」（${x.w.join('、')}）`).join('；')}${wen.length > 6 ? ` 等 ${wen.length} 句` : ''}：字幕用初中生听得懂的白话，史书原话放进引文卡，字幕再用白话说一遍`);
    // 因果：一幕三句以上，却一句都没说为什么、结果怎样（只有“发生了什么”的清单）
    const WHY = /因为|所以|于是|结果|可是|(?:^|[，：])可(?!以|能|爱)|却|但|只好|只能|为了|怕|想|原来|偏偏|要不是|如果|否则|由于|趁|才|不然|好让|就会|就能|，[^，]{0,8}就|一[^，]{0,6}就|说中|应验|料定|预言|听说|得知|导致|使得|逼得|不得不|原因|理由|目的|为的是|难怪|为什么|？/;
    const flat = body.filter(s => ['map', 'image'].includes(s.type) && s.lines.length >= 3 && !s.lines.some(l => WHY.test(l.zh)));
    if (flat.length) warn('因果', `${flat.map(s => `第 ${s.i + 1} 幕（「${s.lines[0].zh}」…）`).join('、')}几句都只说发生了什么：至少一句交代为什么、结果怎样（因为、于是、怕、想、可是、结果……），和这件事无关的细节删掉`);
  }
  // 画面停住：一个画面最多停两句（约 8 秒）。要有东西在动或新出现：镜头推拉、人物或军队走、小注、标记、卡片、清单一行行亮、头像、图；只换字幕不算。
  // 讲道理的段落没有地点可走，最容易停住（10-26 GSB：本机样片停住 6 秒以上的时间占全片 45–63%，第 9 轮有 AI 图的成片 16–36%）
  {
    const busy = [], add = (a, b) => { if (Number.isFinite(a) && Number.isFinite(b) && b > a) busy.push([a, b]); };
    const same = (p, s) => !!(p && p.map && s.map && JSON.stringify(p.map.frame) === JSON.stringify(s.map.frame) && (p.map.minKm || 0) === (s.map.minKm || 0)
      && !(p.map.steps || []).length && (p.card ? p.card.side : '') === (s.card ? s.card.side : ''));   // 同一个取景接着讲：换幕时镜头不动
    // 走得太短（不到画面宽度的十分之一，比如推近到浔阳、庐山再走几十公里）看着跟没动一样：只算到站时荡开的那一圈
    const frameKm = m => { const ids = m.frame || []; let d = 0; for (const a of ids) for (const b of ids) if (a < b) d = Math.max(d, km(a, b)); return Math.max(m.minKm || 160, d * 1.25); };
    const walk = (m, ids, a, b) => { let d = 0; for (let j = 1; j < ids.length; j++) d += km(ids[j - 1], ids[j]); if (d >= 0.1 * frameKm(m)) add(a, b); else add(b - 0.2, b + 1.2); };
    let prev = null;
    for (const s of out) {
      const m = s.map;
      if (s.type === 'end') break;
      if (s.image || ['image', 'title', 'custom'].includes(s.type) || s.custom) add(s.t0 - 0.6, s.t1 + 0.6);   // 整屏图慢推、片名动画、自定义画面：当作一直在动
      else if (s.type === 'quote') add(s.t0 - 0.6, s.t0 + 1.2);
      else if (s.type === 'compare') { add(s.t0 - 0.6, s.t0 + 1); for (const r of s.compare.rows) add(r.t, r.t + 0.8); }
      if (m && s.bg === 'map' && ['map', 'hook', 'stat'].includes(s.type)) {
        if (!same(prev, s)) add(s.t0 - 0.6, s.t0 + Math.min(1.8, Math.max(0.7, 0.3 * (s.t1 - s.t0))));
        for (const st of m.steps || []) add(st.t, st.t + (st.move ?? 1.4));
        if (m.go) walk(m, m.go.ids, m.go.a, m.go.b);
        for (const mv of m.moves || []) { walk(m, mv.path.map(p => p[1]), mv.path[0][0], mv.path[mv.path.length - 1][0]); if (mv.dies) add(mv.dies, mv.dies + 1.4); }
        for (const u of m.units || []) { add(u.a, u.a + 0.8); if (u.dies) add(u.dies, u.dies + 1.4); }
        for (const n of m.notes || []) add(n.t, n.t + (n.kind ? 1.4 : 0.8));
        for (const a of [...(m.terrain || []), ...(m.regions || [])]) add(a.t, a.t + 1);
        for (const k of m.marks || []) add(k.t, ['fire', 'clash'].includes(k.type) ? (k.until ?? s.t1) : k.t + 1);
        if (m.river) add(m.river.a, m.river.a + 1.5);
        if (m.trail === 'all') add(s.t0, s.t0 + 3.5);
      }
      for (const v of s.avatars || []) add(v.t, v.t + 0.8);
      if (s.stat) add(s.stat.t, s.stat.t + 1.5);
      if (s.card) { add(s.card.t, s.card.t + (s.card.type === 'scene' ? 9 : 0.8)); for (const r of s.card.rowT || []) add(r, r + 0.6); }
      prev = s;
    }
    busy.sort((p, q) => p[0] - q[0]);
    const endSc = out.find(s => s.type === 'end'), T1 = endSc ? endSc.t0 : out[out.length - 1].t1, ms = x => `${Math.floor(x / 60)}:${String(Math.round(x % 60)).padStart(2, '0')}`;
    let cur = out[0].t0;
    const gaps = [];
    for (const [a, b] of [...busy, [T1, T1]]) { if (a - cur > 8 && cur < T1) gaps.push([cur, Math.min(a, T1)]); cur = Math.max(cur, b); }
    for (const [a, b] of gaps.filter(g => g[1] - g[0] > 8)) {
      const s = out.find(x => x.t1 > a + 0.5) || out[out.length - 1], l = s.lines.find(x => x.b > a + 0.3) || s.lines[0];
      warn('画面停住', `第 ${s.i + 1} 幕 ${ms(a)}–${ms(b)}，${(b - a).toFixed(0)} 秒画面没有变化，只在换字幕（「${l ? l.zh : ''}」…）：一个画面最多停两句（约 8 秒）。这几句里加一样变化：focus 推近或拉远、小注、标记（火攻、战船、交战）、人或队伍走过去（送信、派使者、来降写成 moves，ch 写一个字）、卡片（清单卡一行对一句字幕）、头像或插图；或者拆成两幕换个取景`);
    }
  }
  for (const r of runs.filter(x => x.sec > 25)) warn('画面单一',`第 ${r.a + 1}–${r.b + 1} 幕连续 ${r.sec.toFixed(0)} 秒只有地图：看看这几幕里有没有观众该“看见”的人或场面（人物出场用头像，关键的事用插图卡，最重要的场面用整屏图）；没有就用引文卡、小注或推近镜头换换画面，不用为了凑图去生成（配图见 references/images.md）`);
}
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
  const allShots = shots({ scenes: out, kind, sides, maxScale: story.maxScale }, known, z), soft = allShots.filter(sh => sh.k > 2.5 && !covered(sh));
  // 有详有略：高潮那几幕的镜头要比别的幕近（推得最近的那一下，比别的幕一般的放大倍数大一半以上）
  const climaxNo = new Set(out.filter(s => s.climax).map(s => s.i + 1));
  const kOf = new Map(); for (const sh of allShots) kOf.set(sh.scene, Math.max(kOf.get(sh.scene) || 0, sh.k));   // 每幕推得最近的那一下放大几倍
  // 关键地形：字幕讲到江面、渡口、峡谷、关隘、沼泽、沙漠这类地形的幕，镜头要推近到地形看得清
  if (!poster && kOf.size >= 3) {
    const all = [...kOf.values()].sort((a, b) => a - b), med = all[Math.floor(all.length / 2)], far = [];
    for (const s of out) {
      const k = kOf.get(s.i + 1), m = k ? (story.scenes[s.i].lines || []).join('').match(TERRAIN_RE) : null;
      if (m && k < 1.5 * med) far.push(`第 ${s.i + 1} 幕（“${m[1]}”）`);
    }
    if (far.length) warn('关键地形', `${far.join('、')}讲到起作用的地形，镜头还是全景：推近到这块地形看得清（这一幕的 minKm 调小，或 focus 推近），把它画出来——大河 river.between 描亮，山地、沼泽、沙漠写 terrain，关隘、渡口写进地名表的类型——字幕交代它为什么要紧（宽、窄、险、缺水、陷马）`);
  }
  if (climaxNo.size && !poster) {
    const ck = Math.max(0, ...[...climaxNo].map(n => kOf.get(n) || 0)), others = [...kOf].filter(([n]) => !climaxNo.has(n)).map(([, k]) => k).sort((a, b) => a - b);
    const med = others.length ? others[Math.floor(others.length / 2)] : 0;
    if (ck > 0 && med > 0 && ck < 1.5 * med) warn('有详有略', `高潮那几幕的镜头没比别的幕近（最近放大 ${ck.toFixed(1)} 倍，别的幕一般 ${med.toFixed(1)} 倍）：这几幕的 minKm 调小，或用 focus 一句句推近（focus 里也能写 minKm）`);
  }
  if (soft.length) {
    const ks = soft.map(x => x.k);
    warn('地图', `第 ${[...new Set(soft.map(x => x.scene))].join('、')} 幕推得很近（底图放大 ${Math.min(...ks).toFixed(1)}–${Math.max(...ks).toFixed(1)} 倍），底图会发糊：`
      + '再跑一次 make.mjs <目录> map，会给这几幕补清楚的地形（要下载的话先问用户；不下载就加 --cached，只用缓存里有的）；或者把这几幕的 minKm 调大');
  }
}

if (pending.length) warn('配图', `还有 ${pending.length} 张图没生成：${pending.join('、')}。跑 tools/image/plan.mjs <目录> 出生图清单，生成后用 ingest.mjs <目录> --url id=<链接> 下载登记；没生成好之前质检、出片都不放行`);

function finish() {
  if (warns.length) console.log(`提醒（${warns.length}）：\n  - ${warns.join('\n  - ')}`);
  if (errs.length) { console.log(`剧本有 ${errs.length} 个问题，改完再跑：\n  - ${errs.join('\n  - ')}`); process.exit(1); }
}
finish();

/* ───────── 写出 ───────── */
const posterCredits = poster ? [...Object.values(images).filter(x => !x.ai && x.cap).map(x => `图：${x.cap}`).slice(0, 1), ...(Object.values(images).some(x => x.ai) ? ['含 AI 生成配图（示意）'] : [])] : undefined;
const STORY = { kind, format, title: story.title, subtitle: story.subtitle, theme, person, sides, labels, images, drop, facts: FACTS, ...(poster ? { refs: story.refs.slice(0, 3), posterCredits } : {}),
  geoNames: story.geoNames, terrainFeather: story.terrainFeather, maxScale: story.maxScale, routeBend: story.routeBend, aiTone: story.aiTone, riverNames: story.riverNames, scenes: out };
writeFileSync(P('story.data.js'), `// 由 tools/story.mjs 从 story.json 生成，不要手改\nwindow.STORY = ${JSON.stringify(STORY)};\n`);
// 通读稿：写完剧本按初一学生的知识读一遍（SKILL.md 第 5 步），问三件事：这个人是谁？为什么会这样？和上一句什么关系？
if (!poster) {
  const castLine = Array.isArray(story.cast) ? story.cast.map(c => `${c.name}${c.who ? `（${c.who}）` : ''}`).join('、') : '（没写 cast）';
  const read = [`# ${story.title} 通读稿`, '', `问题：${story.question || '（没写 question）'}`, `人物：${castLine}`, '',
    '读法：按初一学生的知识一句句读，问三件事：这个人是谁？为什么会这样？和上一句什么关系？答不上来的句子就改；和问题无关的事删掉。', '',
    ...out.flatMap(s => s.lines.length ? [`## 第 ${s.i + 1} 幕（${s.type}${s.climax ? '，高潮' : ''}${story.scenes[s.i]?.answer ? '，回答' : ''}）`, ...s.lines.map((l, k) => `${k + 1}. ${l.zh}`), ''] : [])];
  mkdirSync(P('out'), { recursive: true });
  writeFileSync(P('out/通读.md'), read.join('\n'));
}
const TL = { ...(EMBED ? { embedded: true } : {}), ...(story.drift != null ? { drift: story.drift } : {}), ...(story.palette ? { palette: story.palette } : {}), title: story.title, theme, size: [1920, 1080], duration, fps: 30, drop, accents, subs, subStyle: { en: subs.some(x => x.en) }, ...(draft ? { draft: true } : {}),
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
else console.log(`剧本没问题：${out.length} 幕、${subs.length} 句字幕，片长 ${mmss(duration)}，片名在 ${drop} 秒${accents.length ? `，重拍 ${accents.join('、')} 秒` : ''}；通读稿 out/通读.md`);
for (const s of out) console.log(`  ${String(s.i + 1).padStart(2)} ${s.type.padEnd(7)} ${mmss(s.t0)}–${mmss(s.t1)} ${s.bg.padEnd(5)} ${s.lines[0] ? s.lines[0].zh : ''}${s.lines.length > 1 ? ` …（${s.lines.length} 句）` : ''}`);
