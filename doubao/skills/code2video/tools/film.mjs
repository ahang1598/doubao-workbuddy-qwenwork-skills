// 统一剧本 film.json 的流水线（make.mjs 见到片子目录里有 film.json 就转到这里）。
// 一部片子 = 一串幕，每幕选一种镜头：card 字卡、free 自由画面、map 地图（地图预设引擎）、derive 推导（数理预设引擎）。
// 三套引擎各画各的幕（子目录 .shots/<引擎>/），按统一时间轴拼帧；配音、配乐、字幕时刻全片一套。
//   node make.mjs F build                 配音 → 拆子剧本、各引擎编译 → 排时间轴 → 配乐、混音（out/timeline.json、out/mix.wav）
//   node make.mjs F sheet [--every 2]     拼板（统一时刻，每格标时刻和字幕）→ out/sheet.jpg（多页 _2、_3…）
//   node make.mjs F stills 3.5 40         这几个时刻的 PNG → out/stills/
//   node make.mjs F check                 各引擎自己的质检 + 全片检查 → out/check.md；同一问题第 3 次出现就挪到“先放下的”，出片、写进交付说明
//   node make.mjs F film [--workers N]    逐帧渲染、拼帧、编码 → out/<片名>.mp4
//   node make.mjs F voices                列出每句要配的音（在豆包工作里用平台配音时看这个），写 voice/todo.json
//   node make.mjs F map <步骤…>           把步骤交给地图引擎（places 查坐标、map 准备地形 --yes-under 20、qa、fix…）
//   node make.mjs F derive <步骤…>        把步骤交给推导引擎（check 看变量的值、qa…）
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync, copyFileSync, readdirSync, statSync, rmSync, linkSync, cpSync, renameSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { availableParallelism } from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { speak, mix, ttsEngine, readWav, writeWav, asWav, aiLabelCuts, stripAiLabels, labelFree, sameOpenings } from '../engine/audio.mjs';
import { createSynth } from '../engine/synth.mjs';
import { writeFilm } from '../engine/film.mjs';
import { launch, uses3d } from './cdp.mjs';
import { evaluate, format as fmtNum } from '../presets/stem/tools/calc.mjs';

const here = path.dirname(fileURLToPath(import.meta.url)), SKILL = path.resolve(here, '..');
const ENGINES = { map: path.join(SKILL, 'presets/map'), derive: path.join(SKILL, 'presets/stem') };
const FPS = 30, W = 1920, H = 1080;
const CARD_TYPES = ['title', 'question', 'points', 'summary', 'quote', 'stat', 'ask', 'end', 'image', 'words', 'count', 'reveal', 'steps', 'vocab', 'timeline', 'poem', 'chart', 'compare', 'quiz', 'problem', 'column', 'segments', 'presenter', 'photos', 'screens', 'lyrics'];
const STYLES = ['vangogh', 'pixel', 'woodcut', 'halftone', 'cyanotype'];   // 画风滤镜（kits/brush.js）：梵高笔触、像素、版画、漫画网点、蓝晒
const SFX_KINDS = ['swish', 'tick', 'ping', 'boom', 'pluck', 'riser', 'pop', 'ding', 'click', 'coin', 'clap', 'heartbeat', 'thunder', 'rain', 'typing', 'shutter', 'correct', 'wrong', 'snore', 'chirp', 'drop', 'whistle', 'bubble'];
// 风格卡（film.json 的 look）：配色、字体、底纹、积木画法、配乐路子，见 kits/looks.json 和 references/looks.md
export const LOOKS = Object.fromEntries(Object.entries(JSON.parse(readFileSync(path.join(SKILL, 'kits/looks.json'), 'utf8'))).filter(([k]) => !k.startsWith('_')).map(([k, v]) => [k, { id: k, ...v }]));
// 场景脚本里用到哪个积木就自动带上（按挂在 KIT 上的名字认）；流体之类认不出的写进 film.json 的 kits
const KITS = { 'cards.js': /KIT\.cards\b/, 'character2d.js': /KIT\.character2d\b/, 'hands2d.js': /KIT\.hands\b/, 'fold3d.js': /KIT\.fold3d\b/, human3d: /human3d/,
  'type.js': /KIT\.type\b/, 'fx.js': /KIT\.fx\b/, 'nature.js': /KIT\.nature\b/, 'icons.js': /KIT\.icons\b/, 'paper.js': /KIT\.paper\b/, 'people.js': /KIT\.people\b/,
  'bio.js': /KIT\.bio\b/, 'lab.js': /KIT\.lab\b/, 'phys.js': /KIT\.phys\b/,
  'astro.js': /KIT\.astro\b/, 'timeline.js': /KIT\.timeline\b/, 'flow.js': /KIT\.flow\b/, 'ui.js': /KIT\.ui\b/, 'chart.js': /KIT\.chart\b/, 'music.js': /KIT\.music\b/,
  'aids.js': /KIT\.aids\b/, 'sports.js': /KIT\.sports\b/, 'pixel.js': /KIT\.pixel\b/,
  'chem.js': /KIT\.chem\b/, 'mech.js': /KIT\.mech\b/, 'algo.js': /KIT\.algo\b/, 'section.js': /KIT\.section\b/, 'quiz.js': /KIT\.quiz\b/, 'silhouette.js': /KIT\.silhouette\b/,
  'construct.js': /KIT\.construct\b/, 'comic.js': /KIT\.comic\b/, 'shanshui.js': /KIT\.shanshui\b/, 'ink.js': /KIT\.ink\b/, 'iso.js': /KIT\.iso\b/, 'annot.js': /KIT\.annot\b/,
  'column.js': /KIT\.column\b/, 'segment.js': /KIT\.seg\b/, 'rig2d.js': /KIT\.rig\b/, 'body2d.js': /KIT\.body\b/ };
const KIT_DEPS = { 'people.js': ['type.js', 'icons.js'], 'bio.js': ['fx.js'], 'phys.js': ['fx.js'], 'flow.js': ['icons.js'], 'ui.js': ['icons.js'], 'chart.js': ['icons.js'], 'comic.js': ['type.js'] };   // 积木之间的依赖：用到前者自动带上后者
const CARD_KITS = { reveal: ['fx.js'], count: ['fx.js'], words: ['type.js'], timeline: ['timeline.js'], chart: ['chart.js', 'icons.js'], vocab: ['type.js'], quiz: ['quiz.js'], column: ['column.js'], segments: ['segment.js'], presenter: ['people.js'] };
// 名字的稳定散列：没写配色套数时按片名挑一套（同一片名每次一样）
const hashStr = s => { let h = 2166136261; for (const ch of String(s)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
const die = (msg, code = 2) => { console.error(msg); process.exit(code); };
const node = (args, opts = {}) => spawnSync(process.execPath, args, { stdio: 'inherit', ...opts });
const readJSON = (f, what) => {
  const s = readFileSync(f, 'utf8');
  try { return JSON.parse(s); } catch (e) {
    const m = String(e.message).match(/position (\d+)/), p = m ? +m[1] : 0, line = s.slice(0, p).split('\n').length;
    die(`${what} 不是合法 JSON（第 ${line} 行附近）：${e.message}\n常见原因：注释、最后一项后面多了逗号、中文引号。`);
  }
};
// 剧本里的数：derive.vars（或顶层 vars）先算好，所有镜头的字幕和配音里 {名字|格式}、{=算式|格式} 都换成算出来的数
// （11-03 讲题测试：以前只有推导镜头会换，字卡、自由画面的字幕原样露出 {lack}，配音把变量名念出来）
let VARS = {};
const fillVars = s => String(s).replace(/\{=?([^{}|]+?)(?:\|([^{}]*))?\}/g, (m, body, fmt) => { let v; try { v = evaluate(body.trim(), VARS); } catch { return m; } if (!Number.isFinite(v)) return m; try { return fmtNum(v, fmt || '').text; } catch { return m; } });
const rawTextOf = l => (typeof l === 'string' ? l : l.zh || '');
const textOf = l => fillVars(rawTextOf(l));
// 字数：【】不算；{变量|格式} 按换进去的数算 3 个字（不然 {rabbit} 这种名字会被当成 8 个字）
const han = s => [...String(s).replace(/【|】/g, '').replace(/\{[^}]*\}/g, '000')].length;

// ───────── 读剧本、补 id、基本检查 ─────────
export function loadFilm(F) {
  const f = path.join(F, 'film.json');
  if (!existsSync(f)) die('片子目录里没有 film.json');
  const film = readJSON(f, 'film.json');
  const errs = [];
  VARS = {}; for (const [k, e] of Object.entries((film.derive && film.derive.vars) || film.vars || {})) { try { VARS[k] = evaluate(String(e), VARS); } catch (er) { errs.push(`vars.${k}：${er.message}`); } }
  if (!film.title) errs.push('缺 title（片名）');
  if (!Array.isArray(film.scenes) || !film.scenes.length) errs.push('scenes 是空的');
  film.theme = film.theme || 'paper';
  if (!['paper', 'ink', 'gold', 'qinglv', 'cinema'].includes(film.theme)) errs.push(`theme 只能是 paper / ink / gold / qinglv（青绿古舆图）/ cinema（电影感暗场），现在是 ${film.theme}；别的风格用 look（references/looks.md）`);
  if (film.look != null) {   // 风格卡：写名字（"卡" 或 "卡:配色"），或 { "preset": 名字, "variant": 配色, 再覆盖 pal / font / style / music }
    const raw = typeof film.look === 'string' ? film.look : film.look.preset, [id, vShort] = String(raw || '').split(':'), d = LOOKS[id];
    if (!d) errs.push(`look 没有「${id}」：现在有 ${Object.keys(LOOKS).join(' / ')}（各自适合什么见 references/looks.md）`);
    else {
      const over = typeof film.look === 'object' ? film.look : {}, vs = d.variants || {}, names = Object.keys(vs);
      let variant = over.variant ?? vShort;
      if (variant != null && variant !== 'default' && !vs[variant]) errs.push(`look ${id} 没有「${variant}」这套配色：可选 default${names.length ? ' / ' + names.join(' / ') : ''}`);
      if (variant == null) variant = names.length ? ['default', ...names][hashStr(film.title || '') % (names.length + 1)] : 'default';   // 没写就按片名挑一套，同卡的片子颜色不撞
      film.lookDef = { ...d, variant, pal: { ...d.pal, ...((variant !== 'default' && vs[variant]) || {}), ...(over.pal || {}) }, ...(over.font ? { font: { ...d.font, ...over.font } } : {}), ...(over.style ? { style: over.style } : {}), ...(over.music ? { music: over.music } : {}) };
      film.theme = d.base;   // 地图、推导镜头用基底主题加这张卡的配色
      const MUSIC = ['default', 'musicbox', 'pulse', 'ambient', 'chiptune', 'guqin', 'epic', 'piano'];
      if (!MUSIC.includes(film.lookDef.music || 'default')) errs.push(`look 的 music「${film.lookDef.music}」没有：可选 ${MUSIC.join(' / ')}`);
      const lp = film.lookDef.pal;
      film.palette = { bg: lp.bg, ink: lp.ink, dim: lp.dim, accent: lp.gold, ...(film.palette || {}) };
    }
  }
  if (film.music != null) {   // 用户给的歌曲或配乐（教唱、歌曲 MV、指定配乐）：{ file: 'assets/…', start（从音频第几秒用起）, gain（音量倍数） }
    const M = film.music;
    if (typeof M !== 'object' || !M.file) errs.push('music 要写成 { "file": "assets/歌曲.mp3" }（用户给的音频；不写就用程序合成的配乐）');
    else if (!existsSync(path.join(F, M.file))) errs.push(`music 的音频 ${M.file} 不存在（放在片子目录的 assets/ 里）`);
    if (M && M.start != null && !(M.start >= 0)) errs.push('music.start 写从音频第几秒开始用（≥ 0）');
  }
  if (film.palette != null) {
    const P = film.palette, hex = v => typeof v === 'string' && /^#[0-9a-fA-F]{6}$/.test(v);
    for (const k of Object.keys(P)) if (!['bg', 'ink', 'dim', 'accent', 'from'].includes(k)) errs.push(`palette 里不认识「${k}」：只能写 bg（底色）、ink（正文）、dim（次要字）、accent（强调色），都是 #RRGGBB；from 写参考图路径`);
    for (const k of ['bg', 'ink', 'dim', 'accent']) if (P[k] != null && !hex(P[k])) errs.push(`palette.${k} 要写 #RRGGBB，现在是 ${P[k]}`);
  }
  if (film.rules != null) {
    const R = film.rules, strs = k => R[k] == null || (Array.isArray(R[k]) && R[k].every(x => typeof x === 'string' && x.trim())), pair = k => R[k] == null || (Array.isArray(R[k]) && R[k].length === 2 && R[k].every(Number.isFinite) && R[k][0] <= R[k][1]);
    const known = ['must', 'must_say', 'must_show', 'never', 'order', 'length', 'scenes', 'max_line', 'cps', 'note'];
    for (const k of Object.keys(R)) if (!known.includes(k)) errs.push(`rules 里不认识「${k}」：能写 ${known.join(' / ')}（机器查不了的约束写进 note，交付时逐条自查）`);
    for (const k of ['must', 'must_say', 'must_show', 'never', 'order']) if (!strs(k)) errs.push(`rules.${k} 要写成一串文字：["…", "…"]`);
    for (const k of ['length', 'scenes']) if (!pair(k)) errs.push(`rules.${k} 要写成 [最少, 最多]`);
    for (const k of ['max_line', 'cps']) if (R[k] != null && !(R[k] > 0)) errs.push(`rules.${k} 要写正数`);
  }
  if (film.loudness != null && !(film.loudness >= -24 && film.loudness <= -9)) errs.push(`loudness 是全片响度（LUFS），写 -24 到 -9 之间的数（默认 -14；投电视写 -24），现在是 ${film.loudness}`);
  if (film.aspect != null && !['16:9', '9:16'].includes(film.aspect)) errs.push(`aspect 只能是 "16:9"（横屏，默认）或 "9:16"（竖屏），现在是 ${film.aspect}`);
  if (film.aspect === '9:16') { const bad = (film.scenes || []).filter(sc => sc.shot === 'map' || sc.shot === 'derive'); if (bad.length) errs.push(`竖屏（aspect 9:16）现在只支持字卡和自由画面幕；第 ${bad.map(b => film.scenes.indexOf(b) + 1).join('、')} 幕是 ${[...new Set(bad.map(b => b.shot))].join('、')}：改成横屏，或把这几幕改成字卡、自由画面`); }
  for (const [i, sc] of (film.scenes || []).entries()) for (const e of sc.sfx || []) if (!SFX_KINDS.includes(e.kind)) errs.push(`第 ${i + 1} 幕 sfx 的 kind「${e.kind}」不认识：可选 ${SFX_KINDS.join(' / ')}`);
  if (film.style && !STYLES.includes(film.style)) errs.push(`style（画风）现在只有 ${STYLES.join(' / ')}，写的是 ${film.style}；别的画风见 SKILL.md“风格”一节`);
  const ids = new Set();
  (film.scenes || []).forEach((s, i) => {
    const where = `第 ${i + 1} 幕`;
    if (!['card', 'free', 'map', 'derive'].includes(s.shot)) errs.push(`${where}：shot 要写 card / free / map / derive，现在是 ${JSON.stringify(s.shot)}`);
    s.id = s.id || `${s.shot}${i + 1}`;
    if (ids.has(s.id)) errs.push(`${where}：id “${s.id}” 重复了`); ids.add(s.id);
    if (s.shot === 'card' && !CARD_TYPES.includes(s.type)) errs.push(`${where}：字卡 type 要写 ${CARD_TYPES.join(' / ')}，现在是 ${JSON.stringify(s.type)}`);
    if ((s.shot === 'map' || s.shot === 'derive') && !s.type) errs.push(`${where}：${s.shot} 幕要写 type（见 references/shots.md）`);
    s.lines = s.lines || [];
    s.lines.forEach((l, j) => {
      const t = textOf(l);
      if (!t) errs.push(`${where} 第 ${j + 1} 句是空的`);
      else if (/\{[^{}]*\}/.test(t) && s.shot !== 'derive') errs.push(`${where} 第 ${j + 1} 句里的 ${t.match(/\{[^{}]*\}/)[0]} 没算出来：名字写在 derive.vars 里（算式写法见 presets/stem/references/formulas.md）`);
      else if (han(t) > 18) errs.push(`${where} 第 ${j + 1} 句 ${han(t)} 字，超过 18 字，拆成两句：${t}`);
      if (typeof l === 'object' && l.who && !(film.cast || {})[l.who]) errs.push(`${where} 第 ${j + 1} 句的角色“${l.who}”没在 cast 里登记声音`);
    });
    if (s.shot === 'card' && s.type === 'count' && !s.dur) { const B = film.bpm ? 60 / film.bpm : 0, st = B ? Math.max(1, Math.round((s.beat || 1) / B)) * B : (s.beat || 1); s.dur = +((Math.abs((s.from ?? 5) - (s.to ?? 1)) + 1) * st + (s.then ? 1.6 : 0.6) + (B || 0)).toFixed(2); }
    if (s.shot === 'card' && s.type === 'words' && !s.dur && !s.lines.length) s.dur = +(0.3 + (Array.isArray(s.words) ? s.words.length : String(s.words || '').split(/[\s｜|]+/).length) * (s.beat || 0.5) + 1.2).toFixed(2);
    if (s.shot === 'card' && s.type === 'reveal' && !s.dur && !s.lines.length) s.dur = 4;
    // 没写旁白也没写时长的新字卡：按内容多少给个够看的时长（有旁白时跟旁白走）
    if (s.shot === 'card' && !s.dur && !s.lines.length) {
      if (s.type === 'timeline') s.dur = +(1.6 + (s.events || []).length * (s.step || 1.4) + 1).toFixed(2);
      if (s.type === 'poem') { const n = (Array.isArray(s.verses) ? s.verses : String(s.text || '').split('\n')).length; s.dur = +(1.5 + n * 1.2 + 1).toFixed(2); }
      if (s.type === 'vocab') s.dur = 6;
      if (s.type === 'chart') s.dur = 6;
      if (s.type === 'compare') s.dur = +(2.4 + Math.max((s.left?.items || []).length, (s.right?.items || []).length) * 1.2).toFixed(2);
    }
    // 讲题字卡：原题卡、竖式、线段图（forms/solve.md）
    if (s.shot === 'card' && s.type === 'problem') {
      const opts = s.options || [], oi = v => (typeof v === 'string' ? 'ABCDEF'.indexOf(v.trim().toUpperCase()) : v), nl = s.lines.length;
      if (!s.stem) errs.push(`${where}：原题卡要写 stem（题干，照原题一字不差）`);
      if (opts.length > 6) errs.push(`${where}：选项最多 6 个`);
      for (const h of s.hl || []) { if (!h.w || !String(s.stem || '').includes(h.w)) errs.push(`${where}：hl 里的「${h.w}」在题干里找不到（要和题干一字不差）`); if (h.line != null && (h.line < 1 || h.line > nl)) errs.push(`${where}：hl「${h.w}」的 line ${h.line} 超出了这一幕的句数（${nl}）`); }
      for (const q of s.strike || []) { const i = oi(q.i); if (!(i >= 0 && i < opts.length)) errs.push(`${where}：strike 的 i「${q.i}」指不到选项`); if (q.line != null && (q.line < 1 || q.line > nl)) errs.push(`${where}：strike 的 line ${q.line} 超出了这一幕的句数（${nl}）`); if (q.why && [...String(q.why)].length > 16) errs.push(`${where}：strike「${q.i}」的理由「${q.why}」超过 16 个字，选项右边一行放不下，删短一点`); }
      if (s.answer != null) { const a = typeof s.answer === 'object' ? s.answer : { i: s.answer }, i = oi(a.i); if (opts.length && !(i >= 0 && i < opts.length)) errs.push(`${where}：answer「${a.i}」指不到选项`); if ((s.strike || []).some(q => oi(q.i) === i)) errs.push(`${where}：答案「${a.i}」也被 strike 划掉了`); }
      if (s.figure && !existsSync(path.join(F, s.figure))) errs.push(`${where}：题图 ${s.figure} 不存在（放在片子目录的 assets/ 里）`);
      if (!nl && !s.dur) s.dur = +(2 + [...String(s.stem || '')].length / 7 + opts.length * 0.8 + (s.strike || []).length * 1.6 + (s.answer != null ? 2 : 0)).toFixed(2);
    }
    if (s.shot === 'card' && s.type === 'column') {
      const op = ({ '*': '×', x: '×', X: '×', '/': '÷', '−': '-' })[s.op] || s.op;
      if (!['+', '-', '×', '÷'].includes(op)) errs.push(`${where}：竖式 op 写 + - × ÷，现在是 ${JSON.stringify(s.op)}`);
      if (!Number.isInteger(+s.a) || !Number.isInteger(+s.b) || +s.a < 0 || +s.b < 0) errs.push(`${where}：竖式的 a、b 要写非负整数（小数竖式还不支持）`);
      if (op === '÷' && +s.b === 0) errs.push(`${where}：除数不能是 0`);
      if (op === '-' && +s.a < +s.b) errs.push(`${where}：减法竖式要大数减小数`);
      const n = op === '÷' ? String(+s.a).length : op === '×' ? (String(+s.b).length > 1 ? String(+s.b).length + 1 : 1) : Math.max(String(+s.a).length, String(+s.b).length, String(+s.a + +s.b).length);
      if (!s.lines.length && !s.dur) s.dur = +(2.6 + n * 1.6).toFixed(2);
    }
    if (s.shot === 'card' && s.type === 'segments') {
      const rows = s.rows || [];
      if (!rows.length) errs.push(`${where}：线段图要写 rows（每行一条量）`);
      rows.forEach((r, k) => { if (!(r.parts || []).length) errs.push(`${where}：线段图第 ${k + 1} 行没有 parts`); (r.parts || []).forEach((p, j) => { if (!(+p.v > 0)) errs.push(`${where}：线段图第 ${k + 1} 行第 ${j + 1} 段的 v 要写正数（按它定长）`); }); });
      if (!s.lines.length && !s.dur) s.dur = +(2.6 + rows.reduce((q, r) => q + (r.parts || []).length, 0) * 1.3).toFixed(2);
    }
    // 测验：题目、选项要对得上；有旁白时默认在旁白后留 3.5 秒（倒计时想一想 + 揭晓），没旁白按选项多少给时长
    if (s.shot === 'card' && s.type === 'quiz') {
      const opts = s.options, kind = Array.isArray(opts) ? 'choice' : typeof s.answer === 'boolean' ? 'tf' : 'blank';
      if (!s.q) errs.push(`${where}：测验卡要写 q（题目）`);
      if (kind === 'choice') { const ai = typeof s.answer === 'string' ? 'ABCDEF'.indexOf(s.answer.toUpperCase()) : s.answer; if (opts.length < 2 || opts.length > 4) errs.push(`${where}：选择题写 2–4 个选项（现在 ${opts.length} 个）`); if (!(ai >= 0 && ai < opts.length)) errs.push(`${where}：answer 要指到一个选项（0 起的下标或 'A'/'B'…），现在是 ${JSON.stringify(s.answer)}`); }
      else if (kind === 'blank') { if (!/_{2,}/.test(s.q || '')) errs.push(`${where}：填空题的 q 里用 ___ 标出空；判断题 answer 写 true/false；选择题写 options`); if (s.answer == null || s.answer === '') errs.push(`${where}：填空题要写 answer`); }
      if (s.lines.length && s.hold == null && s.at == null) s.hold = 3.5;
      if (!s.lines.length && !s.dur) s.dur = +(2 + (kind === 'choice' ? opts.length * 0.4 : 0.8) + 4 + 2.5).toFixed(2);
    }
    // 讲师卡（代替数字人口播）、照片按节拍、截图教程、歌词卡：素材要在、字段要对得上
    const asset = (f, what) => { if (typeof f !== 'string' || !f) errs.push(`${where}：${what}要写图片路径（assets/…）`); else if (!existsSync(path.join(F, f))) errs.push(`${where}：${what} ${f} 不存在（放在片子目录的 assets/ 里）`); };
    if (s.shot === 'card' && s.type === 'presenter') {
      if (!(s.items || []).length && !s.figure && !s.title) errs.push(`${where}：讲师卡要写 items（板书要点，一句一条）、figure（板书上的图）或 title`);
      if ((s.items || []).length > 6) errs.push(`${where}：讲师卡的板书最多 6 条`);
      if (s.figure) asset(s.figure, '板书的图');
      if (s.side != null && !['left', 'right'].includes(s.side)) errs.push(`${where}：讲师卡 side 写 left 或 right`);
      if (!s.lines.length && !s.dur) s.dur = +(2.5 + (s.items || []).length * 2.5).toFixed(2);
    }
    if (s.shot === 'card' && s.type === 'photos') {
      if (!(s.images || []).length) errs.push(`${where}：照片卡要写 images（用户给的照片，assets/…）`);
      (s.images || []).forEach((f, k) => asset(f, `第 ${k + 1} 张照片`));
      if (s.fx != null && !['fade', 'cut', 'slide', 'flash', 'black', 'ink', 'fog'].includes(s.fx)) errs.push(`${where}：照片卡 fx 写 fade / cut / slide / flash（闪白）/ black（闪黑）/ ink（水墨晕开）/ fog（雾化）`);
      if (!s.lines.length && !s.dur) s.dur = +((s.images || []).length * (s.each || 2.5)).toFixed(2);
    }
    if (s.shot === 'card' && s.type === 'screens') {
      if (!(s.steps || []).length) errs.push(`${where}：截图教程卡要写 steps（每一步一张截图）`);
      (s.steps || []).forEach((st, k) => { asset(st.img, `第 ${k + 1} 步的截图`); for (const key of ['click', 'box']) if (st[key] != null && !(Array.isArray(st[key]) && st[key].every(Number.isFinite) && st[key].length === (key === 'click' ? 2 : 4))) errs.push(`${where}：第 ${k + 1} 步的 ${key} 要写 ${key === 'click' ? '[x, y]' : '[x, y, 宽, 高]'}（截图上的像素）`); });
      if (!s.lines.length && !s.dur) s.dur = +((s.steps || []).length * 3.5).toFixed(2);
    }
    if (s.shot === 'card' && s.type === 'lyrics') {
      if (!(s.items || []).length) errs.push(`${where}：歌词卡要写 items（一行一句歌词）`);
      if (s.times && s.times.length !== (s.items || []).length) errs.push(`${where}：歌词卡 times 要和 items 一样多（每句从这一幕第几秒开始）`);
      if (!s.lines.length && !s.dur) s.dur = +(s.times ? s.times[s.times.length - 1] + 3.5 : (s.items || []).length * 3.2).toFixed(2);
    }
    if (!s.lines.length && !s.dur) errs.push(`${where}：没有字幕的幕要写 dur（秒）`);
  });
  if (errs.length) die('film.json 有问题：\n- ' + errs.join('\n- '));
  return film;
}

// ───────── 配音：每句一个音频，量时长；读音替换只改念的字，不改字幕 ─────────
function voiceFiles(F) {
  const m = path.join(F, 'voice/manifest.json');
  if (!existsSync(m)) return {};
  const list = readJSON(m, 'voice/manifest.json'), out = {};
  for (const e of list) if (e.text && e.file) out[(e.who || '') + '|' + e.text] = { file: path.resolve(F, 'voice', e.file), nolabel: !!e.nolabel };   // nolabel：开头没有平台的 AI 标识语音（voices split 切好的、老师自己录的）
  return out;
}
function applyPron(text, pron) { let s = text.replace(/【|】/g, ''); for (const [k, v] of Object.entries(pron)) s = s.split(k).join(v); return s; }
// 配音清单：还没有声音的句子，按“哪一幕、谁说”分成一项一项（一项是同一个声音连着说的几句，用平台配音工具一次配成一段）。
// 已经配好的句子按原文记在 voice/manifest.json，拆幕、并幕、改幕名、调顺序都不用重配；只有改了字的句子会重新列出来
function writeTodo(F, film) {
  const VD = path.join(F, 'voice'), V = film.voice || {};
  mkdirSync(VD, { recursive: true });
  const descOf = who => (who ? film.cast[who].desc || film.cast[who].voice : V.desc || '温和清楚的讲解老师，普通话，语速适中');
  const have = voiceFiles(F), todo = [], pron = existsSync(path.join(F, 'pron.json')) ? readJSON(path.join(F, 'pron.json'), 'pron.json') : {};
  for (const s of film.scenes) {
    const miss = s.lines.map(l => ({ who: typeof l === 'object' ? l.who || '' : '', text: textOf(l) })).filter(l => !(have[l.who + '|' + l.text] && existsSync(have[l.who + '|' + l.text].file)));
    const whos = [...new Set(miss.map(l => l.who))];
    whos.forEach((who, k) => {
      const ls = miss.filter(l => l.who === who);
      todo.push({ scene: s.id, who, save: `voice/scenes/${s.id}${whos.length > 1 ? '-' + (k + 1) : ''}.mp3`, voice: descOf(who), text: ls.map(l => applyPron(l.text, pron)).join('（停顿一秒）'), lines: ls.map(l => ({ ...l, voice: descOf(who) })) });
    });
  }
  writeFileSync(path.join(VD, 'todo.json'), JSON.stringify(todo, null, 1));
  return todo;
}
const VOICE_HOW = `做法（豆包工作里用 seed-audio 的配音工具，细节见 SKILL.md“配音”）：
  1. text_to_audio_plus 先配一段约 5 秒的样音定下声线（音色描述在 todo.json 的 voice 里）；
  2. todo.json 里每一项配成一段（一项是同一个人连着说的几句，换人说话已经分开了，不用自己拼）：text 原样照抄（句间已写好“停顿一秒”），用 audio_to_audio_plus 以样音为参考（样音短链没有后缀会被拒：先 curl 下载存成 voice/ref/旁白.wav，用上传文件工具传上去，再 curl -s -o /dev/null -w '%{url_effective}' -L 新短链，拿以 .wav 结尾的直链当参考音），实在不行用 text_to_audio_plus 写同一段音色描述；下载存到这一项的 save 路径；
  3. node make.mjs $F voices split（按字数估句界、在停顿处切回一句一个文件，按句子原文登记进 voice/manifest.json），再 build。
  配好的句子按原文认：之后拆幕、并幕、改幕名都不用重配，也别删 voice/manifest.json；改了字的句子 build 会重新列进 todo.json，只补那几句。
  某一项切不开：那几句一句一配，文件放 voice/，在 voice/manifest.json 登记 [{ "text": 原句, "who": 角色或空, "file": 文件名 }]。`;

function voiceAll(F, film) {
  const pron = existsSync(path.join(F, 'pron.json')) ? readJSON(path.join(F, 'pron.json'), 'pron.json') : {};
  const files = voiceFiles(F), V = film.voice || {}, rate = V.rate || 170, narrator = V.narrator || 'tingting', mute = film.voice === false;
  const rows = [];
  for (const s of film.scenes) for (const l of s.lines) {
    const text = textOf(l), who = typeof l === 'object' ? l.who || '' : '';
    const voice = who ? (film.cast[who].voice || narrator) : narrator, r = who ? (film.cast[who].rate || rate) : rate;
    rows.push({ scene: s.id, text, who, voice, r, said: applyPron(text, pron), f: files[who + '|' + text], skip: -1 });
  }
  // 每句录音都拿平台标识的录音样本比一遍波形（engine/audio.mjs 的 labelFree），比到就去掉。voices split 切好的（nolabel）里还比得到，
  // 说明切串了或者被手工切过（11-04 鸡兔同笼成片念了 3 次标识）：去掉后记在 stray 里，check 报出来让这句重配
  for (const o of rows) if (o.f && existsSync(o.f.file)) { const lf = labelFree(o.f.file); if (lf.spans.length) { o.clean = lf.file; if (o.f.nolabel) o.stray = lf.spans; } }
  // 登记进来、不是 voices split 切好的、波形也没比到的录音：再按开头的指纹认（平台换了标识录音时兜底，各种声线放一起认）。本机没有配音（云电脑）时登记的就是平台配的，按“应该有”认
  const idx = rows.map((o, i) => o.f && !o.f.nolabel && !o.clean ? i : -1).filter(i => i >= 0);
  if (idx.length) {
    const cuts = aiLabelCuts(idx.map(i => { const { sr, chs } = readWav(asWav(rows[i].f.file)); return { x: chs[0], sr, text: rows[i].said }; }), { expect: ttsEngine() === 'none' });
    idx.forEach((i, k) => { rows[i].skip = cuts[k]; });
  }
  return rows.map(o => {
    const sp = speak(o.said, { voice: o.voice, rate: o.r, file: o.clean || (o.f && o.f.file), mute: mute && !o.f, skip: o.clean ? 0 : Math.max(0, o.skip) });
    return { scene: o.scene, text: o.text, who: o.who, sp, dur: +(Math.max(sp.len + 0.3, 1.4)).toFixed(2), label: !!o.clean || o.skip > 0, stray: o.stray || null };
  });
}

// 一段录音里有 n 句：在句间停顿处切回一句一段。
// 不能只挑最长的 n-1 段停顿：古诗文、长句里句内停顿常比句间还长（11-02 豆包工作的峨眉山月歌、岳阳楼记都切错过）。
// 做法：从左往右，按剩下的字数估下一个句界在哪（按有声时长算，句内停顿不占时间；每切一刀重新估，语速变了也跟得上），
// 在估计点前后约 1/3 句的窗口里挑最长的停顿；切完核对每段的有声时长和字数相称。哪一步不成就返回 { fail: 原因 }，这一幕改成一句一配
const spoken = t => [...String(t).replace(/[\s【】“”"'‘’，。、；：！？,.;:!?（）()《》·—…\-]/g, '')].length;
function splitBySilence({ sr, x }, texts) {   // x：已经去掉平台 AI 标识语音的整段录音
  const n = texts.length, hop = Math.round(sr * 0.02), rms = [];
  for (let i = 0; i + hop <= x.length; i += hop) { let s = 0; for (let j = i; j < i + hop; j++) s += x[j] * x[j]; rms.push(Math.sqrt(s / hop)); }
  const loud = rms.filter(r => r > 0.01).sort((a, b) => a - b), thr = Math.max(0.006, (loud[Math.floor(loud.length / 2)] || 0.05) * 0.12);
  let a = rms.findIndex(r => r > thr), z = rms.length - 1; while (z > a && rms[z] <= thr) z--;
  if (a < 0) return { fail: '录音里没有声音' };
  const vc = new Int32Array(rms.length + 1);   // vc[i]：第 i 帧之前有声的帧数（20 毫秒一帧）
  for (let i = 0; i < rms.length; i++) vc[i + 1] = vc[i] + (i >= a && i <= z && rms[i] > thr ? 1 : 0);
  const gaps = []; let g0 = -1;
  for (let i = a; i <= z + 1; i++) { if (i <= z && rms[i] <= thr) { if (g0 < 0) g0 = i; } else if (g0 >= 0) { if (i - g0 >= 6) gaps.push({ s: g0, e: i, len: i - g0, v: vc[g0] }); g0 = -1; } }   // 至少 0.12 秒
  const w = texts.map(t => Math.max(1, spoken(t))), V = vc[z + 1], cuts = [];
  const cps = w.reduce((p, q) => p + q, 0) / Math.max(0.01, V * hop / sr);   // 有声时间里每秒几个字，正常 3–9
  if (cps < 1.6 || cps > 14) return { fail: `录音长短和字数差太多（有声部分每秒 ${cps.toFixed(1)} 字）：是不是配的不是清单里这几句` };
  let done = 0, after = a;
  for (let j = 1; j < n; j++) {
    const unit = (V - done) / w.slice(j - 1).reduce((p, q) => p + q, 0), E = done + w[j - 1] * unit, R = Math.max(0.35 * Math.min(w[j - 1], w[j]) * unit, 12);
    const cand = gaps.filter(g => g.s >= after && Math.abs(g.v - E) <= R).sort((p, q) => q.len - p.len || Math.abs(p.v - E) - Math.abs(q.v - E));
    if (!cand.length) return { fail: `第 ${j} 句和第 ${j + 1} 句之间没有停顿` };
    cuts.push(cand[0]); done = cand[0].v; after = cand[0].e;
  }
  const bounds = [0, ...cuts.map(g => g.v), V], unit = V / w.reduce((p, q) => p + q, 0);
  for (let k = 0; k < n; k++) {
    const r = (bounds[k + 1] - bounds[k]) / (w[k] * unit), [lo, hi] = w[k] <= 3 ? [0.33, 3] : [0.5, 2];
    if (r < lo || r > hi) return { fail: `切出来第 ${k + 1} 句的长短和字数对不上（${r.toFixed(2)} 倍）` };
  }
  const edges = [Math.max(0, a - 1) * hop, ...cuts.map(g => Math.round((g.s + g.e) / 2) * hop), Math.min(rms.length, z + 2) * hop];
  return edges.slice(0, -1).map((e, i) => ({ sr, x: x.slice(e, edges[i + 1]) }));
}

// ───────── 拆子剧本 ─────────
const GAP_JS = `\n;(function(){ window.CUSTOM = window.CUSTOM || {}; window.CUSTOM.__gap = function (t, s, A) { ctx.save(); ctx.globalAlpha = A; ctx.fillStyle = COL.bg; ctx.fillRect(0, 0, W, H); ctx.restore(); }; })();\n`;
function syncFiles(F, dir, prefix) {
  mkdirSync(dir, { recursive: true });
  for (const f of ['facts.md', 'places.list.txt', 'places.json', 'mapdata.js', 'assets.json', 'pron.json']) if (existsSync(path.join(F, f))) copyFileSync(path.join(F, f), path.join(dir, f));
  for (const d of ['assets', 'sources']) if (existsSync(path.join(F, d))) cpSync(path.join(F, d), path.join(dir, d), { recursive: true });
  const own = path.join(F, `${prefix}.custom.js`);
  return existsSync(own) ? readFileSync(own, 'utf8') : '';
}
function subStory(F, film, eng, voiced) {
  const scenes = film.scenes, mine = scenes.filter(s => s.shot === eng);
  if (!mine.length) return null;
  const dir = path.join(F, '.shots', eng), custom = syncFiles(F, dir, eng);
  cpSync(path.join(ENGINES[eng], 'engine'), path.join(dir, 'engine'), { recursive: true });   // 引擎跟着 skill 走，每次同步
  const out = [], durs = Object.fromEntries(voiced.map((v, i) => [i, v]));
  let k = 0, prevIdx = -2, gaps = 0; const propFns = [];
  const byScene = {}; voiced.forEach(v => (byScene[v.scene] = byScene[v.scene] || []).push(v));
  scenes.forEach((s, idx) => {
    if (s.shot !== eng) return;
    if (eng === 'map' && out.length && idx !== prevIdx + 1) out.push({ type: 'custom', id: `__gap${++gaps}`, custom: '__gap', dur: 1.4 });
    const { shot, hold, ...fields } = s;
    const vs = byScene[s.id] || [];
    fields.lines = s.lines.map((l, j) => ({ ...(typeof l === 'object' ? l : {}), zh: eng === 'derive' ? rawTextOf(l) : textOf(l), dur: vs[j] ? +(vs[j].dur + (j === s.lines.length - 1 ? (hold || 0) : 0)).toFixed(2) : undefined }));
    for (const l of fields.lines) delete l.who;
    if (eng === 'map' && Array.isArray(fields.props) && fields.props.length) {   // 地图道具：追击、同行、烽燧、事件图标 → 叠加层
      const name = `__p_${s.id}`.replace(/[^\w]/g, '_'), own = fields.custom;
      propFns.push(`window.CUSTOM[${JSON.stringify(name)}] = function (t, s, A, c, api) { ${own ? `if (window.CUSTOM[${JSON.stringify(own)}]) window.CUSTOM[${JSON.stringify(own)}](t, s, A, c, api); ` : ''}window.MAPPROPS.draw(${JSON.stringify(fields.props)}, t, s, A, c, api); };`);
      fields.custom = name;
    }
    delete fields.props;
    out.push(fields); prevIdx = idx; k++;
  });
  const g = film[eng] || {};
  const lp = film.lookDef && film.lookDef.pal;   // 风格卡的底给推导幕（地图幕有自己的底图，不用）
  const story = { ...g, title: film.title, subtitle: film.subtitle || '', theme: film.theme, embedded: true, ...(film.drift != null ? { drift: film.drift } : {}), ...(film.palette ? { palette: film.palette } : {}), ...(lp && eng !== 'map' ? { lookBg: { id: film.lookDef.id, bg: lp.bg, bg2: lp.bg2 || lp.bg, ink: lp.ink } } : {}), refs: film.refs || g.refs || [], scenes: out };
  if (eng === 'map' && !story.question) story.question = film.question || film.title;
  writeFileSync(path.join(dir, 'story.json'), JSON.stringify(story, null, 1));
  const props = propFns.length ? `\n${readFileSync(path.join(SKILL, 'kits/mapprops.js'), 'utf8')}\n;(function(){ window.CUSTOM = window.CUSTOM || {};\n${propFns.join('\n')}\n})();\n` : '';
  writeFileSync(path.join(dir, 'custom.js'), custom + (eng === 'map' ? GAP_JS + props : ''));
  return dir;
}
function compiled(dir) {
  const src = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), m = src.match(/=\s*(\{[\s\S]*\})\s*;?\s*$/);
  return JSON.parse(m[1]);
}
function engineMake(eng, dir, steps, extra = []) {
  const r = node([path.join(ENGINES[eng], 'tools/make.mjs'), dir, ...steps, ...extra]);
  return r.status ?? 1;
}

// ───────── 自由画面页：字卡幕 + 自由画面幕 ─────────
function freePage(F, film, voiced) {
  const shots = [], subs = [];
  const byScene = {}; voiced.forEach(v => (byScene[v.scene] = byScene[v.scene] || []).push(v));
  let t = 0;
  for (const s of film.scenes) {
    if (s.shot !== 'card' && s.shot !== 'free') continue;
    const vs = byScene[s.id] || [], lead = s.lead ?? 0.6, tail = s.tail ?? 0.7;
    const body = vs.length ? vs.reduce((a, v) => a + v.dur, 0) : 0;
    const len = +(Math.max(s.dur || 0, lead + body + tail + (s.hold || 0))).toFixed(2);
    let a = t + lead;
    for (const v of vs) { subs.push({ a: +a.toFixed(2), b: +(a + v.dur - 0.25).toFixed(2), zh: v.text, who: v.who, scene: s.id, env: (v.sp.env || []).slice(Math.floor((v.sp.start || 0) * FPS)) }); a += v.dur; }
    const { shot, lines, ...rest } = s;
    shots.push({ ...rest, id: s.id, kind: s.shot, at: +t.toFixed(2), len, ...(s.shot === 'card' ? { card: { ...rest } } : {}) });
    t += len;
  }
  if (!shots.length) return null;
  const dir = path.join(F, '.shots', 'free');
  mkdirSync(dir, { recursive: true });
  const sceneSrc = existsSync(path.join(F, 'scene.js')) ? readFileSync(path.join(F, 'scene.js'), 'utf8') : '';
  let kits = ['shots.js', ...(film.lookDef ? ['looks.js', ...(film.lookDef.kits || [])] : []), ...Object.keys(KITS).filter(k => KITS[k].test(sceneSrc)), ...(film.kits || [])];
  for (const sc of film.scenes) if (sc.shot === 'card') kits.push(...(CARD_KITS[sc.type] || []));
  for (let i = 0; i < kits.length; i++) for (const d of KIT_DEPS[kits[i]] || []) if (!kits.includes(d)) kits.push(d);
  // 加载顺序：底层积木先（type、icons、fx、paper、nature），再人物、学科积木，最后 cards 这类老积木
  const ORDER = ['shots.js', 'looks.js', 'type.js', 'icons.js', 'fx.js', 'paper.js', 'nature.js', 'people.js', 'bio.js', 'lab.js', 'phys.js', 'astro.js', 'timeline.js', 'flow.js', 'ui.js', 'chart.js', 'music.js', 'aids.js', 'sports.js', 'pixel.js', 'chem.js', 'mech.js', 'algo.js', 'section.js', 'quiz.js', 'silhouette.js', 'construct.js', 'comic.js', 'shanshui.js', 'iso.js', 'annot.js', 'column.js', 'segment.js', 'rig2d.js', 'body2d.js', 'ink.js'];
  kits = [...new Set(kits)].sort((a, b) => (ORDER.indexOf(a) + 1 || 99) - (ORDER.indexOf(b) + 1 || 99));
  const filt = film.style || (film.lookDef && film.lookDef.filter);   // 画风滤镜：用户写的 style 优先，没写用风格卡自带的（像素卡带 pixel）
  if (filt) kits.push('brush.js');
  const three = film.three || /from ['"]three['"]|human3d/.test(sceneSrc);
  if (sceneSrc) writeFileSync(path.join(dir, 'scene.js'), sceneSrc);
  else writeFileSync(path.join(dir, 'scene.js'), '// 这部片子没有自由画面幕\n');
  if (existsSync(path.join(F, 'assets'))) cpSync(path.join(F, 'assets'), path.join(dir, 'assets'), { recursive: true });
  writeFilm({ dir, title: film.title, timeline: { duration: +t.toFixed(2), fps: FPS, width: W, height: H, theme: film.theme, shots, subs, title: film.title, ...(film.aspect === '9:16' ? { vertical: true, vtag: film.subtitle || '' } : {}), ...(film.lookDef ? { look: film.lookDef.id, lookDef: film.lookDef } : {}), ...(film.bpm ? { bpm: film.bpm } : {}), ...(filt ? { style: filt } : {}), ...(film.drift != null ? { drift: film.drift } : {}), ...(film.palette ? { palette: film.palette } : {}), images: film.images || [] }, kits: [...new Set(kits)], scene: 'scene.js', three, avatar: film.avatar ? path.resolve(F, film.avatar) : null });
  return { dir, shots, subs };
}

// ───────── 统一时间轴 ─────────
function buildTimeline(F, film, voiced, free, eng) {
  const segs = [], lines = [];
  let uf = 0;
  const comp = {};
  for (const e of ['map', 'derive']) if (eng[e]) comp[e] = compiled(eng[e]);
  const byScene = {}; voiced.forEach(v => (byScene[v.scene] = byScene[v.scene] || []).push(v));
  for (const s of film.scenes) {
    let w0, w1, ls = [], e;
    if (s.shot === 'card' || s.shot === 'free') {
      e = 'free'; const sh = free.shots.find(x => x.id === s.id); w0 = sh.at; w1 = sh.at + sh.len;
      ls = free.subs.filter(l => l.scene === s.id).map(l => ({ a: l.a, b: l.b }));
    } else {
      e = s.shot; const scs = comp[e].scenes, i = scs.findIndex(x => x.id === s.id);
      if (i < 0) die(`${e} 引擎编译出来的时间表里找不到幕 ${s.id}`);
      const c = scs[i]; w0 = c.t0; w1 = c.t1;
      if (scs[i - 1] && String(scs[i - 1].id).startsWith('__gap')) w0 = Math.max(scs[i - 1].t0 + 0.2, w0 - 0.45);
      if (scs[i + 1] && String(scs[i + 1].id).startsWith('__gap')) w1 = Math.min(scs[i + 1].t1 - 0.2, w1 + 0.45);
      ls = (c.lines || []).map(l => ({ a: l.a, b: l.b }));
    }
    const f0 = Math.round(w0 * FPS), f1 = Math.round(w1 * FPS), u0 = uf / FPS;
    segs.push({ id: s.id, shot: s.shot, engine: e, f0, f1, uf0: uf });
    const vs = byScene[s.id] || [];
    ls.forEach((l, j) => { const v = vs[j]; lines.push({ scene: s.id, at: +(u0 + l.a - f0 / FPS).toFixed(3), b: +(u0 + l.b - f0 / FPS).toFixed(3), text: v ? v.text : '', who: v ? v.who : '', vi: v ? voiced.indexOf(v) : -1, rec: !!(v && v.sp && v.sp.file) }); });
    uf += f1 - f0;
  }
  return { duration: +(uf / FPS).toFixed(3), fps: FPS, frames: uf, segs, lines };
}

// 配乐：按体裁定一个调子，轻垫底 + 稀疏琴声，每幕开头轻轻一下；人声出来自动让路（mix 里的 duck）
function music(F, film, TL) {
  if (film.music && film.music.file) {   // 用户给的歌曲：截到片长、尾部淡出，转成 48 kHz 立体声；人声出来时照样自动压低（mix 的 duck）
    const out = path.join(F, 'out/music.wav'), M = film.music, end = TL.duration + 0.5;
    mkdirSync(path.dirname(out), { recursive: true });
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', String(M.start || 0), '-i', path.join(F, M.file), '-t', String(end),
      '-af', `volume=${M.gain ?? 1},afade=t=out:st=${Math.max(0, TL.duration - 1.5).toFixed(2)}:d=1.5,apad=whole_dur=${end.toFixed(2)}`, '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', out]);
    if (r.status !== 0) throw new Error(`music 的音频转不成 WAV（要 ffmpeg）：${M.file} ${String(r.stderr || '').slice(0, 200)}`);
    return out;
  }
  const syn = createSynth({ duration: TL.duration + 0.5, seed: [...film.title].reduce((a, c) => a + c.charCodeAt(0), 0) % 997 });
  const moods = {
    story: [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]],
    mood: [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 60]],
    default: [[53, 60, 65, 69], [50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64]],
  };
  const how = (film.lookDef && film.lookDef.music) || 'default', mixT = { PAD: 0.1, KEYS: 0.05, BASS: 0, DRUM: 0, SHIM: 0.02 };
  if (how === 'musicbox') {   // 八音盒：高音区的拨弦琶音，轻垫底（剪纸绘本、方块小人）
    const ch = [[72, 76, 79, 84], [69, 72, 76, 81], [65, 69, 72, 77], [67, 71, 74, 79]], bar = 3.2;
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = ch[i % 4]; c.forEach((m, j) => syn.padNote(t, t + bar + 0.2, m - 24, 0.32, 1.0, 1.4, (j - 1.5) * 0.3));
      for (let k = 0; k < 8; k++) if (t + k * bar / 8 < TL.duration - 1.5) syn.pluck(t + k * bar / 8, c[[0, 2, 1, 3, 2, 1, 3, 2][k]] + 12 * (k % 4 === 3), 0.32 + 0.12 * (k === 0), (k % 2 ? 0.3 : -0.3), 2.2, 0.9);
    }
    Object.assign(mixT, { PAD: 0.07, KEYS: 0.07 });
  } else if (how === 'pulse') {   // 鼓点：每拍一下低鼓、强拍贝斯（预告片、动态字），拍子和字卡的 bpm 一致
    const B = 60 / (film.bpm || 100), ch = [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 55]], bar = B * 4;
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = ch[i % 4]; c.forEach((m, j) => syn.padNote(t, t + bar + 0.1, m + 12, 0.36, 0.4, 0.8, (j - 1.5) * 0.35));
      syn.bass(t, t + bar * 0.95, c[0] - 12, 0.5);
      for (let k = 0; k < 4; k++) if (t + k * B < TL.duration - 1) { syn.kick(t + k * B, k === 0 ? 0.9 : 0.6); if (k % 2) syn.tick(t + k * B, 0.18); }
    }
    Object.assign(mixT, { PAD: 0.08, KEYS: 0.03, BASS: 0.07, DRUM: 0.08 });
  } else if (how === 'chiptune') {   // 8-bit：方波琶音主旋律、方波贝斯、噪声鼓（像素 RPG），拍子跟 bpm
    const B = 60 / (film.bpm || 120), ch = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]], bar = B * 4, mel = [0, 2, 1, 3, 2, 1, 0, 2];
    for (let i = 0, t = 0; t < TL.duration - 1; i++, t += bar) {
      const c = ch[i % 4];
      for (let k = 0; k < 8; k++) { const tk = t + k * B / 2; if (tk < TL.duration - 1.2) syn.square(tk, c[mel[(k + i) % 8]] + 12, B * 0.45, 0.16, (k % 2 ? 0.25 : -0.25), 0.25); }
      for (let k = 0; k < 4; k++) { const tk = t + k * B; if (tk < TL.duration - 1.2) { syn.square(tk, c[0] - 12, B * 0.8, 0.2, 0, 0.5); syn.chipHit(tk, k % 2 ? 0.35 : 0.2, k % 2 ? 0.12 : 0.05, k % 2 ? 1 : 3); } }
    }
    Object.assign(mixT, { PAD: 0, KEYS: 0.09, BASS: 0, DRUM: 0.06 });
  } else if (how === 'ambient') {   // 氛围：长垫底加闪烁的高音（课件线框、程序化自然）
    const ch = [[50, 57, 62, 69], [46, 53, 58, 65], [48, 55, 62, 67], [45, 52, 57, 64]], bar = 6;
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = ch[i % 4]; c.forEach((m, j) => syn.padNote(t, t + bar + 0.6, m, 0.42, 2.2, 2.4, (j - 1.5) * 0.4));
      if (t + 1 < TL.duration - 2) syn.shimmer(t + 1, 0.25, c.map(m => m + 24));
      [0.5, 2.5, 4].forEach((d, j) => { if (t + d < TL.duration - 2) syn.ping(t + d, c[(j + 2) % 4] + 12, 0.12, (j - 1) * 0.5, 1.6); });
    }
    Object.assign(mixT, { PAD: 0.11, KEYS: 0.03, SHIM: 0.035 });
  } else if (how === 'guqin') {   // 古琴：五声音阶稀疏拨弦、低音持续（水墨、夜蓝剪影、国风）
    const pent = [50, 52, 54, 57, 59, 62, 64, 66, 69, 71, 74], bar = 5.2; let r = 7;
    const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647;
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      [38, 45].forEach((m, j) => syn.padNote(t, t + bar + 0.8, m, 0.3, 2.4, 2.6, (j - 0.5) * 0.4));
      const n = 3 + Math.floor(rnd() * 3); let tk = t + 0.4 + rnd() * 0.6;
      for (let k = 0; k < n && tk < TL.duration - 2; k++) { const m = pent[Math.floor(rnd() * 7) + (k === n - 1 ? 3 : 0)]; syn.pluck(tk, m, 0.42 - k * 0.04, (rnd() - 0.5) * 0.6, 3.6, 0.35); if (rnd() < 0.3) syn.pluck(tk + 0.18, m + 12, 0.2, 0.2, 2.5, 0.3); tk += 0.6 + rnd() * 1.1; }
    }
    Object.assign(mixT, { PAD: 0.06, KEYS: 0.085 });
  } else if (how === 'epic') {   // 鼓和埙：慢大鼓、低音垫底、长音旋律（剪影夕照、红色木刻）
    const B = 60 / (film.bpm || 72), bar = B * 4, ch = [[38, 45, 50, 53], [34, 41, 46, 50], [36, 43, 48, 52], [33, 40, 45, 48]], mel = [62, 65, 67, 69, 72, 69, 67, 65];
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = ch[i % 4]; c.forEach((m, j) => syn.padNote(t, t + bar + 0.4, m, 0.36, 1.2, 1.8, (j - 1.5) * 0.35));
      [0, 2, 2.5].forEach((b, k) => { const tk = t + b * B; if (tk < TL.duration - 1.5) syn.taiko(tk, k === 0 ? 0.9 : 0.55, (k - 1) * 0.2); });
      if (i % 2 === 1 && t + bar < TL.duration - 2) syn.padNote(t + B * 0.5, t + bar * 0.95, mel[(i >> 1) % mel.length], 0.22, 0.35, 1.2, 0.15);
      if (i % 4 === 0 && t > 0) syn.boom(t, 0.25);
    }
    Object.assign(mixT, { PAD: 0.09, KEYS: 0.02, DRUM: 0.09 });
  } else if (how === 'piano') {   // 钢琴：慢分解和弦加柔垫底（治愈黄昏、暗调叙事、水彩、白描）
    const ch = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]], bar = 4.4, pat = [0, 2, 1, 3, 2, 1];
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = ch[i % 4]; c.forEach((m, j) => syn.padNote(t, t + bar + 0.6, m, 0.22, 1.6, 2.0, (j - 1.5) * 0.3));
      if (t < TL.duration - 2) syn.key(t, c[0] - 12, 0.32, -0.2, 4.5);
      pat.forEach((q, k) => { const tk = t + 0.55 + k * 0.62; if (tk < TL.duration - 2) syn.key(tk, c[q] + 12, 0.24 + (k === 0 ? 0.06 : 0), (k % 2 ? 0.25 : -0.25), 3.2); });
    }
    Object.assign(mixT, { PAD: 0.06, KEYS: 0.085 });
  } else {
    const chords = moods[film.form] || moods.default, bar = film.form === 'story' ? 3.2 : 4;
    for (let i = 0, t = 0; t < TL.duration; i++, t += bar) {
      const c = chords[i % 4];
      c.forEach((m, j) => syn.padNote(t, t + bar + 0.2, m, 0.45, 1.0, 1.4, (j - 1.5) * 0.3));
      [0, bar * 0.375, bar * 0.625].forEach((d, j) => { if (t + d < TL.duration - 2) syn.key(t + d, c[(j + 1) % 4] + 12, film.form === 'story' ? 0.4 : 0.3, (j - 1) * 0.4); });
    }
  }
  // 动态字卡自带音效：蹦字每个词轻敲一下，倒计时每个数“嘀”一下、数完一声重音（时刻和页面里的拍点算法一样）
  const beatsAt = (n, sc, A) => { const beat = sc.beat || (sc.type === 'count' ? 1 : 0.5), at0 = sc.at0 ?? (sc.type === 'count' ? 0.2 : 0.3), B = film.bpm ? 60 / film.bpm : 0;
    if (!B) return Array.from({ length: n }, (_, i) => at0 + i * beat);
    const step = Math.max(1, Math.round(beat / B)) * B, first = Math.ceil((A + Math.max(0.15, at0)) / B - 1e-6) * B - A;   // 和 kits/shots.js 的 beatTimes 一样
    return Array.from({ length: n }, (_, i) => first + i * step); };
  for (const seg of TL.segs) {
    const sc = film.scenes.find(x => x.id === seg.id), A = seg.uf0 / FPS; if (!sc || sc.shot !== 'card') continue;
    if (sc.type === 'words') { const ws = (Array.isArray(sc.words) ? sc.words : String(sc.words || '').split(/[\s｜|]+/)).filter(Boolean); beatsAt(ws.length, sc, A).forEach(t => syn.tick(A + t, 0.22, 900, 1400)); }
    if (sc.type === 'count') { const n = Math.abs((sc.from ?? 5) - (sc.to ?? 1)) + 1, ts = beatsAt(n + 1, sc, A); ts.slice(0, n).forEach(t => syn.ping(A + t, 81, 0.22)); if (sc.then) syn.boom(A + ts[n], 0.5); }
    if (sc.type === 'reveal') syn.riser(A, A + 1.6, 0.3);
  }
  for (const s of TL.segs.slice(1)) syn.ping(s.uf0 / FPS, 76, 0.18);
  // 音效：幕里写 sfx: [{ "at": 这一幕里的秒数, "kind": 名字, "gain": 0–1 }]，动作发生那一刻响一下（名字见 SFX_KINDS）
  const FX = { swish: (t, g) => syn.swish(t, 0.5, g), tick: (t, g) => syn.tick(t, g), ping: (t, g) => syn.ping(t, 79, g), boom: (t, g) => syn.boom(t, g), pluck: (t, g) => syn.pluck(t, 67, g), riser: (t, g) => syn.riser(Math.max(0, t - 1.2), t, g), ...syn.SFX };
  for (const seg of TL.segs) {
    const sc = film.scenes.find(x => x.id === seg.id);
    for (const e of sc?.sfx || []) { const f = FX[e.kind]; if (f) f(seg.uf0 / FPS + (e.at || 0), e.gain ?? 0.4); }
  }
  const out = path.join(F, 'out/music.wav');
  syn.mixdown({ outPath: out, targets: mixT, lufsTarget: -26, fadeOut: 1.5 });
  return out;
}

// ───────── 出图：统一时刻 → 各引擎本地时刻 ─────────
function locate(TL, t) {
  const f = Math.min(TL.frames - 1, Math.max(0, Math.round(t * FPS)));
  const s = TL.segs.find(x => f >= x.uf0 && f < x.uf0 + (x.f1 - x.f0)) || TL.segs[TL.segs.length - 1];
  return { seg: s, local: (s.f0 + (f - s.uf0)) / FPS };
}
function pageOf(F, e) { return path.join(F, '.shots', e === 'free' ? 'free' : e, 'film.html'); }
async function grab(F, TL, times, { q = 0.9 } = {}) {   // 只取 JPEG：整张 PNG 编成文本会超过浏览器驱动单条消息的上限
  const groups = {};
  times.forEach((t, i) => { const { seg, local } = locate(TL, t); (groups[seg.engine] = groups[seg.engine] || []).push({ i, local }); });
  const imgs = new Array(times.length);
  for (const [e, list] of Object.entries(groups)) {
    const film = pageOf(F, e), browser = await launch({ webgl: uses3d(film) });
    try {
      const page = await browser.open(pathToFileURL(film).href);
      await page.run('window.__ready');
      for (const { i, local } of list) imgs[i] = await page.run(`__frame(${local.toFixed(4)}, 'image/jpeg', ${q})`);
    } finally { await browser.close(); }
  }
  return imgs;
}
async function sheetPages(F, TL, times, out) {
  const imgs = await grab(F, TL, times);
  const labels = times.map(t => { const l = TL.lines.find(x => t >= x.at && t <= x.b); return `${t.toFixed(1)}s ${l ? (l.who ? l.who + '：' : '') + l.text : ''}`; });
  const dir = path.join(F, 'out', '_sheet'); rmSync(dir, { recursive: true, force: true }); mkdirSync(dir, { recursive: true });
  imgs.forEach((d, i) => writeFileSync(path.join(dir, `i${i}.jpg`), Buffer.from(d.slice(d.indexOf(',') + 1), 'base64')));
  const per = 16, pages = [];
  for (let p = 0; p * per < times.length; p++) {
    const idx = times.map((_, i) => i).slice(p * per, (p + 1) * per);
    const html = `<!doctype html><meta charset="utf-8"><body><script>
window.__sheet = Promise.all(${JSON.stringify(idx)}.map(i => new Promise(r => { const im = new Image(); im.onload = () => r(im); im.onerror = () => r(null); im.src = 'i' + i + '.jpg'; }))).then(ims => {
  const cols = ${TL.vertical ? 6 : 4}, tw = ${TL.vertical ? 270 : 480}, th = ${TL.vertical ? 480 : 270}, cap = 34, rows = Math.ceil(ims.length / cols), c = document.createElement('canvas'); c.width = cols * tw; c.height = rows * (th + cap);
  const g = c.getContext('2d'); g.fillStyle = '#111'; g.fillRect(0, 0, c.width, c.height); const L = ${JSON.stringify(idx.map(i => labels[i]))};
  ims.forEach((im, k) => { const x = (k % cols) * tw, y = Math.floor(k / cols) * (th + cap); if (im) g.drawImage(im, x, y, tw, th); g.fillStyle = '#fff'; g.font = '600 18px "PingFang SC",sans-serif'; g.textBaseline = 'middle'; g.fillText(L[k].slice(0, 24), x + 8, y + th + cap / 2, tw - 16); });
  return c.toDataURL('image/jpeg', 0.85); });
</script>`;
    writeFileSync(path.join(dir, `p${p}.html`), html);
    const browser = await launch({});
    try { const page = await browser.open(pathToFileURL(path.join(dir, `p${p}.html`)).href); const d = await page.run('window.__sheet'); const o = p ? out.replace(/\.jpg$/, `_${p + 1}.jpg`) : out; writeFileSync(o, Buffer.from(d.slice(d.indexOf(',') + 1), 'base64')); pages.push(o); }
    finally { await browser.close(); }
  }
  return pages;
}

// ───────── 整片体检（美的标准 v1.1）：每 1/3 秒取一帧缩成 64×36，算画面停住、对比度、色彩度、运动量；同时记下画面上每一处字 ─────────
// 在页面里跑：钩住 fillText / strokeText 记下字的内容和屏幕上的框（按当前变换算，自由画面去掉运行时的缓慢推拉），画完一帧缩小取亮度和颜色。
// 描边记下粗细和字号之比：填色之后再描（sw）会盖住笔画中间的空隙，小字就糊；先描后填（sb）是衬底，粗一点也行
// segs = [[幕名, 本页开始秒, 本页结束秒], …]；返回 frames [幕序号, 秒, 对比度, 色彩度, 运动量]、runs 停住段 [幕序号, 起, 止]、texts 每种字的出现范围
function PROBE(segs, step) {
  const cv = (window.FILM && window.FILM.out) || document.querySelector('canvas');
  const draw = window.__qa ? t => window.__qa(t, true) : t => window.FILM.draw(t);
  const c = document.createElement('canvas'); c.width = 64; c.height = 36; const g = c.getContext('2d', { willReadFrequently: true });
  const P = CanvasRenderingContext2D.prototype, of = P.fillText, os = P.strokeText, seen = new Map(), W = cv.width, H = cv.height; let now = 0, si = 0, fi = 0, lastFill = null;
  const seq = []; let cur = [];   // 每一帧画面上的字按画的先后拼成一串（同一个字在别处出现过也照记），变了才记一条
  const hook = (orig, stroke) => function (str, x, y) {
    const s = String(str).trim();
    if (s && this.canvas === cv && this.globalAlpha > 0.15) {
      const D = window.FILM && window.FILM.__drift, T0 = this.getTransform(), T = D ? D.inverse().multiply(T0) : T0;
      const m = this.measureText(String(str)), l = x - m.actualBoundingBoxLeft, r = x + m.actualBoundingBoxRight, tp = y - m.actualBoundingBoxAscent, b = y + m.actualBoundingBoxDescent;
      const xs = [[l, tp], [r, tp], [l, b], [r, b]].map(([px, py]) => T.a * px + T.c * py + T.e), ys = [[l, tp], [r, tp], [l, b], [r, b]].map(([px, py]) => T.b * px + T.d * py + T.f);
      const k = si + '|' + s, e = seen.get(k) || { seg: si, s, t0: now, t1: now, x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9, out: 0, of: -1, ob: null, sz: 0, sw: 0, sb: 0 };
      e.t1 = now; e.x0 = Math.min(e.x0, ...xs); e.y0 = Math.min(e.y0, ...ys); e.x1 = Math.max(e.x1, ...xs); e.y1 = Math.max(e.y1, ...ys);
      if (e.of !== fi && (Math.min(...xs) < W * 0.045 || Math.min(...ys) < H * 0.045 || Math.max(...xs) > W * 0.955 || Math.max(...ys) > H * 0.955)) { e.out++; e.of = fi; e.ob = e.ob || [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)].map(Math.round); }   // 出安全区的帧数（一帧只算一次），记下第一次出界时的框
      const sc = Math.sqrt(Math.abs(T.a * T.d - T.b * T.c)), px = (+(/(\d+(?:\.\d+)?)px/.exec(this.font) || [0, 0])[1]) * sc;
      e.sz = Math.max(e.sz, px);
      if (stroke && px > 0) { const after = lastFill && lastFill.s === s && lastFill.x === x && lastFill.y === y && lastFill.fi === fi, q = this.lineWidth * sc / px; if (after) e.sw = Math.max(e.sw, q); else e.sb = Math.max(e.sb, q); }
      if (!stroke) { lastFill = { s, x, y, fi }; cur.push(s); }
      seen.set(k, e);
    }
    return orig.apply(this, arguments);
  };
  P.fillText = hook(of, false); P.strokeText = hook(os, true);
  const frames = [], runs = [];
  try {
    segs.forEach(([id, a, b], i) => {
      si = i; let prev = null, base = null, bt = a, lt = a;
      for (let t = a; t < b - 1e-6; t += step) {
        now = t; fi++; cur = []; draw(t); g.drawImage(cv, 0, 0, 64, 36);
        { const str = cur.join(''), last = seq[seq.length - 1]; if (str && !(last && last[0] === i && last[2] === str)) seq.push([i, +t.toFixed(2), str]); }
        const d = g.getImageData(0, 0, 64, 36).data, n = 64 * 36, L = new Float32Array(n);
        let s1 = 0, s2 = 0, a1 = 0, a2 = 0, b1 = 0, b2 = 0;
        for (let k = 0; k < n; k++) { const R = d[k * 4], G = d[k * 4 + 1], B = d[k * 4 + 2], v = 0.2126 * R + 0.7152 * G + 0.0722 * B, rg = R - G, yb = 0.5 * (R + G) - B; L[k] = v; s1 += v; s2 += v * v; a1 += rg; a2 += rg * rg; b1 += yb; b2 += yb * yb; }
        const mu = s1 / n, ma = a1 / n, mb = b1 / n;
        const con = Math.sqrt(Math.max(0, s2 / n - mu * mu)), col = Math.sqrt(Math.max(0, a2 / n - ma * ma) + Math.max(0, b2 / n - mb * mb)) + 0.3 * Math.hypot(ma, mb);
        let mot = 0; if (prev) { for (let k = 0; k < n; k++) mot += Math.abs(L[k] - prev[k]); mot /= n; }
        frames.push([i, +t.toFixed(2), +con.toFixed(1), +col.toFixed(1), +mot.toFixed(2)]);
        const top = L.subarray(0, 64 * 29);   // 去掉下面 20% 的字幕带：只换字幕不算动
        if (!base) { base = top.slice(); bt = t; }
        else { let mx = 0; for (let k = 0; k < top.length; k++) { const dd = Math.abs(top[k] - base[k]); if (dd > mx) mx = dd; } if (mx >= 6) { if (lt + step - bt >= 2) runs.push([i, +bt.toFixed(2), +(lt + step).toFixed(2)]); base = top.slice(); bt = t; } }
        lt = t; prev = L;
      }
      if (base && lt + step - bt >= 2) runs.push([i, +bt.toFixed(2), +(lt + step).toFixed(2)]);
    });
  } finally { P.fillText = of; P.strokeText = os; }
  return { frames, runs, seq, texts: [...seen.values()].map(e => ({ ...e, x0: Math.round(e.x0), y0: Math.round(e.y0), x1: Math.round(e.x1), y1: Math.round(e.y1), sz: Math.round(e.sz), sw: +e.sw.toFixed(2), sb: +e.sb.toFixed(2) })) };
}
async function probeFilm(F, TL) {
  const step = 1 / 3, out = { frames: [], runs: [], texts: [], seq: [] };
  for (const e of ['free', 'map', 'derive']) {
    const segs = TL.segs.filter(s => s.engine === e && !s.id.startsWith('__gap'));
    if (!segs.length) continue;
    const page_ = e === 'free' ? pageOf(F, 'free') : path.join(F, '.shots', e, 'film.html');
    if (!existsSync(page_)) continue;
    const browser = await launch({ webgl: uses3d(page_) });
    try {
      const page = await browser.open(pathToFileURL(page_).href);
      await page.run('window.__ready');
      const r = await page.run(`(${PROBE.toString()})(${JSON.stringify(segs.map(s => [s.id, s.f0 / FPS, s.f1 / FPS]))}, ${step})`);
      const U = (i, t) => +((segs[i].uf0 + Math.round(t * FPS) - segs[i].f0) / FPS).toFixed(2);   // 本页秒数 → 整片秒数
      for (const [i, t, con, col, mot] of r.frames) out.frames.push({ seg: segs[i].id, t: U(i, t), con, col, mot });
      for (const [i, a, b] of r.runs) out.runs.push({ seg: segs[i].id, a: U(i, a), b: U(i, b) });
      for (const x of r.texts) out.texts.push({ ...x, engine: e, seg: segs[x.seg].id, t0: U(x.seg, x.t0), t1: U(x.seg, x.t1) });
      for (const [i, t, str] of r.seq || []) out.seq.push({ seg: segs[i].id, t: U(i, t), s: str });
    } finally { await browser.close(); }
  }
  out.frames.sort((a, b) => a.t - b.t); out.seq.sort((a, b) => a.t - b.t);
  return out;
}

// ───────── 检查（含熔断：同一问题第 3 次出现就挪到“先放下的”，不再算要处理的） ─────────
async function check(F, film, TL) {
  const issues = [], notes = [];
  const add = (key, msg) => issues.push({ key, msg });
  // 自由画面页：页面报错、缺画面的幕、画面停住
  if (existsSync(pageOf(F, 'free'))) {
    const film_ = pageOf(F, 'free'), browser = await launch({ webgl: uses3d(film_) });
    try {
      const page = await browser.open(pathToFileURL(film_).href);
      await page.run('window.__ready');
      const shots = await page.run('window.__shots ? __shots() : []');
      for (const s of shots) if (s.missing) add(`missing:${s.id}`, `幕 ${s.id} 是自由画面，但 scene.js 里没有 FILM.scene('${s.id}', …)`);
      for (const seg of TL.segs.filter(x => x.engine === 'free' && x.shot === 'free')) {
        const mv = await page.run(`__motion(0.5, ${seg.f0 / FPS}, ${seg.f1 / FPS})`);
        let run = 0, from = null;
        for (const [t, d] of mv) { if (d < 0.25) { run += 0.5; from = from ?? t; if (run >= 4) { add(`still:${seg.id}`, `幕 ${seg.id} 从本幕 ${(from - seg.f0 / FPS).toFixed(1)} 秒起画面停住超过 4 秒：加一个动作、推近，或缩短`); break; } } else { run = 0; from = null; } }
      }
      for (const err of page.errors) add('pageerr', '自由画面页报错：' + String(err).slice(0, 200));
      for (const w of await page.run('window.__warns ? __warns() : []')) add('warn:' + w.slice(0, 40), '积木调用写错：' + w);
    } finally { await browser.close(); }
  }
  // 各引擎自己的质检
  for (const e of ['map', 'derive']) {
    if (!TL.segs.some(s => s.engine === e)) continue;
    const r = spawnSync(process.execPath, [path.join(ENGINES[e], 'tools/make.mjs'), path.join(F, '.shots', e), 'qa'], { encoding: 'utf8' });
    const txt = (r.stdout || '') + (r.stderr || '');
    if (r.status !== 0) add(`qa:${e}`, `${e === 'map' ? '地图' : '推导'}引擎质检没过（退出码 ${r.status}），摘要：\n${txt.split('\n').filter(l => /✗|没过|问题|错|warn|挡/.test(l)).slice(0, 12).join('\n') || txt.slice(-800)}`);
    else notes.push(`${e === 'map' ? '地图' : '推导'}引擎质检通过`);
  }
  // 骨架里的占位文字没改掉
  film.scenes.forEach((s, i) => { const t = JSON.stringify(s); if (/（一句旁白|（台词）|（要点|（开头的问题）|（留给学生|TODO/.test(t)) add(`placeholder:${s.id}`, `第 ${i + 1} 幕（${s.id}）还有骨架里的占位文字，换成真内容`); });
  if (existsSync(path.join(F, 'scene.js')) && /TODO：画这一幕/.test(readFileSync(path.join(F, 'scene.js'), 'utf8'))) add('placeholder:scene', 'scene.js 里还有没画的幕（TODO）');
  // 全片：时长、字幕停留、配音来源
  const want = film.length ? Number(String(film.length).replace(/[^\d.]/g, '')) : null;
  if (want && Math.abs(TL.duration - want) / want > 0.2) add('length', `片长 ${TL.duration.toFixed(1)} 秒，要求约 ${want} 秒，差了 ${Math.round(Math.abs(TL.duration - want) / want * 100)}%：删句、合并幕或改 hold`);
  // 字速只数念出来的字（标点、引号不算），按这句有声的时长算；报的时候把字数和秒数写出来，省得再去翻代码
  // 吞字、漏读：同一个声音的句子语速差不多，某句明显比他平时快，多半是配音漏了字（平台配音偶尔吞字，11-03 地震波一条有 3 句）；明显慢的可能多读、拖音。
  // 只看有录音、念出来 5 个字以上的句子，同一个声音至少 4 句才有基准。代替“转写核对”（转写会在用户飞书里生成文档）
  const byWho = {};
  for (const l of TL.lines) { const n = spoken(l.text), d = Math.max(0.1, l.b - l.at); if (l.rec && n >= 5) (byWho[l.who || ''] = byWho[l.who || ''] || []).push({ l, n, d, cps: n / d }); }
  for (const arr of Object.values(byWho)) {
    if (arr.length < 4) continue; const m = arr.map(o => o.cps).sort((a, b) => a - b)[Math.floor(arr.length / 2)];
    for (const o of arr) {
      const short = o.n / m - o.d, who = o.l.who ? `${o.l.who}的` : '旁白';
      if (o.cps > m * 1.35 && short >= 0.6) add(`skip:${o.l.scene}:${o.l.at}`, `“${o.l.text}” 只念了 ${o.d.toFixed(1)} 秒，按${who}平时语速（每秒 ${m.toFixed(1)} 字）该念 ${(o.n / m).toFixed(1)} 秒：可能吞字或漏读，听一下这句，漏了就只重配这一句`);
      else if (o.cps < m * 0.6 && -short >= 1.0) add(`drag:${o.l.scene}:${o.l.at}`, `“${o.l.text}” 念了 ${o.d.toFixed(1)} 秒，按${who}平时语速该念 ${(o.n / m).toFixed(1)} 秒：可能多读、拖音或混进了别的声音，听一下这句`);
    }
  }
  for (const l of TL.lines) { const n = spoken(l.text), d = Math.max(0.1, l.b - l.at), cps = n / d; if (cps > 7.5) add(`fast:${l.scene}`, `“${l.text}” 每秒 ${cps.toFixed(1)} 字（${n} 字 / ${d.toFixed(2)} 秒），字幕来不及看：拆句或放慢语速`); }
  // 配音里还有平台 AI 标识（11-04 鸡兔同笼：两段没认出，又被手工切串，成片念了 3 次标识，9 句配音晚字幕一句）。只看时长查不出来，按波形查
  for (const s of (TL.voice && TL.voice.stray) || []) add(`voice:label:${s.scene}:${s.text.slice(0, 12)}`, `“${s.text}” 的录音里有平台 AI 标识语音（“内容由豆包 AI 生成”，在这句的 ${s.at.join('、')} 秒处）。build 已经跳过这段，但这句多半切串了，声音和字幕对不上：这句一句一配重新配（登记进 voice/manifest.json）；别用 ffmpeg 手工切`);
  for (const d of (TL.voice && TL.voice.same) || []) add(`voice:same:${d.a.slice(0, 8)}:${d.b.slice(0, 8)}`, `“${d.a}” 和 “${d.b}” 开头是同一段录音（相关 ${d.r}）：多半是平台 AI 标识没去掉。这两句一句一配重新配；别用 ffmpeg 手工切`);
  if (TL.voice && TL.voice.silent && !TL.voice.off) add('voice', `还有 ${TL.voice.silent} 句没有配音（这台机器没有合成语音）：照 SKILL.md“配音”用平台配音工具配好（豆包工作里是 seed-audio 的 text_to_audio_plus），清单在 voice/todo.json，配完 make.mjs F voices split 再 build。用户要纯字幕版时在 film.json 写 "voice": false`);
  else if (TL.voice && TL.voice.off) notes.push('按用户要求不配音（voice: false）：交付时说明片子只有字幕和配乐');
  // 整片体检（美的标准 v1.1，reports/美的标准v1_专业视频标准调研.md）：画面停住、强度起伏、配色、文字出安全区、响度
  let probe = null; const report = [];
  try { probe = await probeFilm(F, TL); } catch (e) { notes.push('整片体检没跑成：' + String(e).slice(0, 160)); }
  if (probe && probe.frames.length) {
    writeFileSync(path.join(F, 'out/probe.json'), JSON.stringify(probe));
    const D = TL.duration, still = probe.runs.reduce((a, r) => a + r.b - r.a, 0), pct = 100 * still / D;
    if (pct > 10) {
      const by = {}; for (const r of probe.runs) by[r.seg] = (by[r.seg] || 0) + r.b - r.a;
      const worst = Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 4);
      add('still:film', `画面停住 ${pct.toFixed(0)}%（连续 2 秒以上画面不动的时间占全片的比例，标准 ≤10%，抖音头部作品中位 0%）。停得最多：${worst.map(([id, x]) => `${id} ${x.toFixed(1)} 秒`).join('、')}。这几幕加一样变化：推近、新东西出现、人或物在动；别把 drift 关掉`);
    }
    report.push(`画面停住 ${pct.toFixed(1)}%（标准 ≤10%）`);
    const fr = probe.frames, avg = (a, k) => a.reduce((x, f) => x + f[k], 0) / Math.max(1, a.length), M = { con: avg(fr, 'con'), col: avg(fr, 'col'), mot: avg(fr, 'mot') };
    const idx = TL.segs.filter(x => !x.id.startsWith('__gap')).map(x => ({ id: x.id, a: x.uf0 / FPS, b: (x.uf0 + x.f1 - x.f0) / FPS })).map(x => {
      const f = fr.filter(y => y.t >= x.a && y.t < x.b);
      return f.length ? { ...x, v: (avg(f, 'con') / Math.max(1e-6, M.con) + avg(f, 'col') / Math.max(1e-6, M.col) + avg(f, 'mot') / Math.max(1e-6, M.mot)) / 3 } : null;
    }).filter(Boolean);
    if (idx.length > 2) {
      const vs = idx.map(x => x.v), mu = vs.reduce((a, b) => a + b, 0) / vs.length, cv = Math.sqrt(vs.reduce((a, b) => a + (b - mu) ** 2, 0) / vs.length) / mu;
      const head = idx.filter(x => x.a < D * 0.15), tail = idx.filter(x => x.b > D * 0.85);
      const hk = head.length ? Math.max(...head.map(x => x.v)) / mu : 0, en = tail.length ? tail.reduce((a, x) => a + x.v, 0) / tail.length / mu : 0;
      report.push(`强度起伏 ${cv.toFixed(2)}（各幕强度的变异系数，抖音头部中位 0.44）；开头 15% 最强 ${hk.toFixed(2)}、结尾 ${en.toFixed(2)}（全片平均 = 1）；各幕：${idx.map(x => `${x.id} ${(x.v / mu).toFixed(2)}`).join(' · ')}`);
      if (cv < 0.15) notes.push(`强度太平（变异系数 ${cv.toFixed(2)}）：铺垫收着，高潮那几幕明暗、色彩、运动一起加强（美的标准 C2）`);
      if (hk < 1) notes.push('开头 15% 没有一幕比全片平均强：开头放一个强画面当钩子（反常识的数字、大场面、一个问题）');
      if (en > 1.15) notes.push(`结尾比全片平均还强（${en.toFixed(2)}）：结尾收一收，留白、慢下来`);
    }
    report.push(`色彩度 ${M.col.toFixed(0)}（抖音头部中位 12，45 以上算满）`);
    // 闪白：对比度掉到全片中位数一半以下、又在 1 秒内回来的抽帧（切换时闪白、淡出）。长段的暗场、雾景是刻意的，不算
    const cons = fr.map(f => f.con).sort((a, b) => a - b), med = cons[Math.floor(cons.length / 2)] || 0;
    if (med >= 12) {
      let n = 0, runs = 0; const at = [];
      // 换幕时运行时自己会淡到底纹再淡入（字卡的字也是从无到有），这不是闪：离幕界 0.6 秒以内的不算
      const cuts = (TL.segs || []).map(sg => sg.uf0 / FPS), nearCut = t => cuts.some(b => t >= b - 0.6 && t <= b + 0.6);
      for (let i = 0; i < fr.length;) { if (fr[i].con < med * 0.45) { let j = i; while (j < fr.length && fr[j].con < med * 0.45) j++; if (j - i <= 3 && !nearCut(fr[i].t)) { n += j - i; runs++; at.push(fr[i].t); } i = j; } else i++; }
      const share = 100 * n / fr.length, perMin = runs / (D / 60);
      report.push(`闪白或闪黑 ${perMin.toFixed(1)} 次/分钟、占 ${share.toFixed(0)}%（对比度突然掉到一半以下、1 秒内回来）`);
      if (share > 10 || perMin > 8) add('flash', `画面频繁闪白或闪黑：${perMin.toFixed(1)} 次/分钟，${share.toFixed(0)}% 的时间画面发白（${at.slice(0, 5).map(t => t.toFixed(1) + ' 秒').join('、')}……）。切换别每次都闪：常规切换用硬切或 0.2 秒内的交叉淡化，闪白只给重音，每 10 秒最多一次`);
    }
    // 描边太粗的小字：填色之后再描粗边（或衬底粗到字号的 4 成）会把笔画中间的空隙填死，字糊成一团
    const blur = probe.texts.filter(x => x.sz > 0 && x.sz < 64 && (x.sw > 0.12 || x.sb > 0.4));
    for (const x of blur.slice(0, 6)) add(`stroke:${x.seg}:${x.s.slice(0, 8)}`, `幕 ${x.seg} 的字「${x.s.slice(0, 16)}」${x.sz} 像素，描边 ${((x.sw || x.sb) * x.sz).toFixed(0)} 像素（${x.sw > 0.12 ? '填色后再描' : '衬底'}）：字会糊。小字先描边后填色，描边不超过字号的 1/8；要粗描边的漫画感，只给 64 像素以上的大字`);
    if (M.col > 45 && !film.style) notes.push(`色彩太满（色彩度 ${M.col.toFixed(0)}）：大面积用低饱和色，鲜艳色只给焦点（美的标准 C8）`);
    // 出安全区：自由画面和字卡里，同一段字有 1 秒以上（3 次抽帧）在四边 4.5% 以外（地图、推导镜头由它们自己的质检查，镜头推移时地名进出画面是正常的）
    const outside = probe.texts.filter(x => x.engine === 'free' && x.out >= 3);
    for (const x of outside.slice(0, 8)) { const b = x.ob || [x.x0, x.y0, x.x1, x.y1]; add(`safe:${x.seg}:${x.s.slice(0, 8)}`, `幕 ${x.seg} ${x.t0.toFixed(1)} 秒的字「${x.s.slice(0, 16)}」出了安全区（第一次出界时的框 ${b[0]},${b[1]}–${b[2]},${b[3]}，按不推拉时的位置算）：四边各留 5%，字放在 x 96–1824、y 54–1026 里`); }
    report.push(`文字出安全区 ${outside.length} 处`);
  }
  report.push(`响度 ${TL.lufs ?? '—'} LUFS（目标 ${film.loudness ?? -14}，国标 GY/T 377 网络视听 -15±2）`);
  // 内容约束：film.json 的 rules（用户原话记在 constraints.md），逐条核对旁白、字幕和画面上的字
  const rulesOut = [];
  if (film.rules) {
    const R = film.rules, norm = x => String(x).replace(/[\s【】“”"'‘’，。、；：！？,.;:!?（）()《》·—…\-]/g, '');
    // 画面上的字按幕、按画的先后拼起来再找（字卡一个字一个字画，词组会被拆开）
    const scr = probe ? probe.texts : [], bySeg = new Map();
    for (const x of scr) { const g = bySeg.get(x.seg) || { t: x.t0, s: '' }; g.t = Math.min(g.t, x.t0); g.s += norm(x.s); bySeg.set(x.seg, g); }
    const segTxt = [...bySeg.entries()].map(([seg, g]) => ({ seg, t: g.t, s: g.s })).sort((a, b) => a.t - b.t);
    // 画面上的字：每一帧按画的先后拼成的串为准（字卡、打字机一个字一个字画，同一个字在别的词里先出现过也拼得回来），再并上按幕拼的
    const frameTxt = (probe && probe.seq ? probe.seq : []).map(x => ({ seg: x.seg, t: x.t, s: norm(x.s) }));
    const sayAll = norm(TL.lines.map(l => l.text).join('|')), scrAll = segTxt.map(g => g.s).join('|') + '|' + frameTxt.map(x => x.s).join('|');
    // 一个词第一次出现的时刻：旁白按那句的开头；画面按同一幕里的字依画出的先后累加、这个词凑齐的那一刻
    // （以前取整幕最早一个字的时刻，同一幕里先后出现的两个词会算成同时，先后顺序判不过）。同一时刻再比在句子里的位置
    const scrSeq = new Map();
    for (const x of scr) { const a = scrSeq.get(x.seg) || []; a.push({ t: x.t0, s: norm(x.s) }); scrSeq.set(x.seg, a); }
    for (const a of scrSeq.values()) a.sort((p, q) => p.t - q.t);
    const firstAt = w => {
      const n = norm(w); let best = { t: Infinity, p: 0 };
      const l = TL.lines.find(l => norm(l.text).includes(n)); if (l) best = { t: l.at, p: norm(l.text).indexOf(n) };
      for (const a of scrSeq.values()) { let acc = ''; for (const it of a) { acc += it.s; if (acc.includes(n)) { if (it.t < best.t) best = { t: it.t, p: acc.indexOf(n) }; break; } } }
      const f = frameTxt.find(x => x.s.includes(n)); if (f && f.t < best.t) best = { t: f.t, p: f.s.indexOf(n) };
      return best;
    };
    const rule = (name, pass, detail = '') => { rulesOut.push({ rule: name, pass, detail }); if (!pass) add(`rule:${name}`, `内容约束没做到：${name}${detail ? '（' + detail + '）' : ''}`); };
    for (const w of R.must || []) { const n = norm(w), a = sayAll.includes(n), b = scrAll.includes(n); rule(`必须出现「${w}」`, a || b, a ? '旁白里有' : b ? '画面上有' : '旁白和画面上都没有'); }
    for (const w of R.must_say || []) rule(`旁白必须说到「${w}」`, sayAll.includes(norm(w)));
    for (const w of R.must_show || []) rule(`画面上必须出现「${w}」`, scrAll.includes(norm(w)), probe ? '' : '体检没跑成，查不了画面');
    for (const w of R.never || []) {
      const n = norm(w), hs = TL.lines.filter(l => norm(l.text).includes(n)), hv = [...new Set([...segTxt.filter(g => g.s.includes(n)), ...frameTxt.filter(x => x.s.includes(n))].map(g => g.seg))].map(seg => ({ seg }));
      rule(`不能出现「${w}」`, !hs.length && !hv.length, [...hs.slice(0, 2).map(l => `旁白“${l.text}”`), ...hv.slice(0, 2).map(g => `幕 ${g.seg} 的画面上`)].join('、'));
    }
    if ((R.order || []).length > 1) { const ts = R.order.map(firstAt), bad = ts.some((x, i) => !Number.isFinite(x.t) || (i > 0 && !(x.t > ts[i - 1].t || (x.t === ts[i - 1].t && x.p > ts[i - 1].p)))); rule(`先后顺序：${R.order.join(' → ')}`, !bad, ts.map((x, i) => `${R.order[i]} ${Number.isFinite(x.t) ? x.t.toFixed(1) + ' 秒' : '没出现'}`).join('，')); }
    if (R.length) rule(`片长 ${R.length[0]}–${R.length[1]} 秒`, TL.duration >= R.length[0] && TL.duration <= R.length[1], `现在 ${TL.duration.toFixed(1)} 秒`);
    if (R.scenes) rule(`${R.scenes[0]}–${R.scenes[1]} 幕`, film.scenes.length >= R.scenes[0] && film.scenes.length <= R.scenes[1], `现在 ${film.scenes.length} 幕`);
    if (R.max_line) { const x = TL.lines.filter(l => han(l.text) > R.max_line); rule(`每句不超过 ${R.max_line} 字`, !x.length, x.slice(0, 2).map(l => `“${l.text}”`).join('、')); }
    if (R.cps) { const x = TL.lines.map(l => ({ l, n: spoken(l.text), d: Math.max(0.1, l.b - l.at) })).filter(o => o.n / o.d > R.cps); rule(`字速不超过每秒 ${R.cps} 字（只数念出来的字，按有声时长算）`, !x.length, x.slice(0, 2).map(o => `“${o.l.text}” ${o.n} 字 / ${o.d.toFixed(2)} 秒 = 每秒 ${(o.n / o.d).toFixed(1)} 字`).join('、')); }
    writeFileSync(path.join(F, 'out/rules.json'), JSON.stringify(rulesOut, null, 1));
  }
  // 熔断
  const memF = path.join(F, 'out/issues.json'), mem = existsSync(memF) ? readJSON(memF, 'out/issues.json') : {};
  // 同一个问题改了 3 次还在，就挪到“先放下的”：不再算要处理的，出片，交付说明里写一句（11-04 四渡赤水一条地名被挡反复改了 7 轮，片子做了 110 分钟）
  const lines = [], parked = [];
  for (const it of issues) {
    mem[it.key] = (mem[it.key] || 0) + 1;
    const hard = /^(missing:|pageerr|placeholder:|voice|rule:|warn:)/.test(it.key);   // 缺画面、页面报错、占位没改、没配音、内容约束、积木写错：再多次也得改
    if (mem[it.key] >= 3 && !hard) parked.push(`- ${it.msg}（第 ${mem[it.key]} 次）`); else lines.push(`- ${it.msg}`);
  }
  writeFileSync(memF, JSON.stringify(mem, null, 1));
  const md = `# 自查（${new Date().toLocaleString('zh-CN')}）\n\n片长 ${TL.duration.toFixed(1)} 秒，${TL.segs.length} 幕，${TL.lines.length} 句。\n\n${parked.length ? `## 先放下的（${parked.length}）\n同一个问题改了 3 次还在：别再调参数，直接出片，在交付说明里写一句“哪一幕还有什么问题”。真要改就换写法（换成字卡、换镜头、删掉这一句）。\n${parked.join('\n')}\n\n` : ''}${lines.length ? `## 要处理的（${lines.length}）\n${lines.join('\n')}\n` : parked.length ? '## 要处理的：没有了\n' : '## 没发现问题\n'}\n${notes.map(n => '- ' + n).join('\n')}\n${report.length ? `\n## 体检（美的标准 v1.1）\n${report.map(r => '- ' + r).join('\n')}\n` : ''}${rulesOut.length ? `\n## 内容约束（${rulesOut.filter(r => r.pass).length}/${rulesOut.length} 条做到）\n${rulesOut.map(r => `- ${r.pass ? '✓' : '✗'} ${r.rule}${r.detail ? '：' + r.detail : ''}`).join('\n')}\n` : ''}`;
  writeFileSync(path.join(F, 'out/check.md'), md);
  console.log(md);
  return lines.length;
}

// ───────── 出片：各引擎逐帧渲染 → 拼帧 → 编码 ─────────
function renderEngine(F, e, workers) {
  const dir = path.join(F, '.shots', e), frames = path.join(dir, 'frames');
  const tool = e === 'free' ? path.join(SKILL, 'tools/render.mjs') : path.join(ENGINES[e], 'tools/render.mjs');
  const r = node([tool, 'frames', path.join(dir, 'film.html'), frames, '--workers', String(workers)]);
  if (r.status !== 0) die(`${e} 引擎渲染失败`, 1);
  return frames;
}
function assemble(F, TL, framesOf) {
  const out = path.join(F, 'out/frames'); rmSync(out, { recursive: true, force: true }); mkdirSync(out, { recursive: true });
  for (const s of TL.segs) for (let k = 0; k < s.f1 - s.f0; k++) {
    const src = path.join(framesOf[s.engine], `f_${String(s.f0 + k).padStart(5, '0')}.jpg`);
    const dst = path.join(out, `f_${String(s.uf0 + k).padStart(5, '0')}.jpg`);
    if (!existsSync(src)) die(`缺帧：${src}（${s.engine} 引擎的帧没渲全）`, 1);
    try { linkSync(src, dst); } catch { copyFileSync(src, dst); }
  }
  return out;
}

// ───────── 入口 ─────────
export async function run(F, cmd, rest, flags = {}) {
  F = path.resolve(F);
  const OUT = path.join(F, 'out'); mkdirSync(OUT, { recursive: true });
  const tlFile = path.join(OUT, 'timeline.json');
  const needTL = () => { if (!existsSync(tlFile)) die('还没有 out/timeline.json：先跑 make.mjs F build'); return readJSON(tlFile, 'out/timeline.json'); };
  if (cmd === 'map' || cmd === 'derive') {
    const film = loadFilm(F), voiced = voiceAll(F, film), dir = subStory(F, film, cmd, voiced);
    if (!dir) die(`film.json 里没有 ${cmd} 幕`);
    const code = engineMake(cmd, dir, rest.length ? rest : ['check']);
    for (const f of ['places.json', 'mapdata.js', 'places.preview.png']) if (existsSync(path.join(dir, f))) copyFileSync(path.join(dir, f), path.join(F, f));   // 查好的坐标、地形放回片子目录，下次 build 还在
    process.exit(code);
  }
  if (cmd === 'voices') {
    const film = loadFilm(F), VD = path.join(F, 'voice');
    mkdirSync(VD, { recursive: true });
    if (rest[0] === 'split') {
      // 照 todo.json 一项一项找录音（voice/scenes/<save 的名字>.wav|mp3|m4a），按句间停顿切回一句一个文件，按句子原文登记进 manifest.json。
      // 没有 todo 项对应、但有整幕录音 voice/scenes/<幕名>.* 的，按这一幕全部句子切（自己拼好整幕的老办法）。
      // 切好的录音挪进 voice/scenes/used/，再跑 split 不会拿旧录音切新清单；切出的文件按原文起名，换幕名、拆幕不会互相覆盖
      const man = existsSync(path.join(VD, 'manifest.json')) ? readJSON(path.join(VD, 'manifest.json'), 'voice/manifest.json') : [];
      const todo = existsSync(path.join(VD, 'todo.json')) ? readJSON(path.join(VD, 'todo.json'), 'voice/todo.json') : [];
      const SD = path.join(VD, 'scenes'), findSrc = base => ['wav', 'mp3', 'm4a', 'WAV', 'MP3'].map(x => path.join(SD, `${base}.${x}`)).find(existsSync);
      const jobs = [], used = new Set();
      for (const it of todo) { const base = path.basename(String(it.save || ''), path.extname(String(it.save || ''))), src = base && findSrc(base); if (src) { jobs.push({ name: base, src, plat: true, lines: it.lines.map(l => ({ who: l.who || '', text: l.text })) }); used.add(src); } }
      for (const sc of film.scenes) { const src = findSrc(sc.id); if (src && !used.has(src) && sc.lines.length) jobs.push({ name: sc.id, src, lines: sc.lines.map(l => ({ who: typeof l === 'object' ? l.who || '' : '', text: textOf(l) })) }); }
      // 平台 AI 标识（engine/audio.mjs）：先拿录音样本比波形，开头、末尾、中间都找，不看后面有没有停顿；比不到的再按开头的指纹认
      // （平台换了标识录音时兜底：todo.json 的项是平台配的，按“应该有”认；自己拼的整幕录音可能是老师录的，从严）
      const aud = jobs.map(job => { const { sr, chs } = readWav(asWav(job.src)); return { sr, x: chs[0] }; });
      const st = aud.map(a => stripAiLabels(a.x, a.sr)), skip = jobs.map(() => -1);
      for (const plat of [true, false]) {
        const idx = jobs.map((job, i) => !!job.plat === plat && !st[i].spans.length ? i : -1).filter(i => i >= 0); if (!idx.length) continue;
        const cs = aiLabelCuts(idx.map(i => ({ ...aud[i], text: jobs[i].lines.map(l => l.text).join('，') })), { expect: plat });
        idx.forEach((i, k) => { skip[i] = cs[k]; });
      }
      const done = [], found = [], missed = [];
      for (const [i, job] of jobs.entries()) {
        const { sr } = aud[i], len = aud[i].x.length / sr, x = st[i].spans.length ? st[i].x : skip[i] > 0 ? aud[i].x.subarray(Math.round(skip[i] * sr)) : aud[i].x;
        const pieces = splitBySilence({ sr, x }, job.lines.map(l => l.text));
        if (pieces.fail) { console.log(`${job.name}：没切开（${pieces.fail}），这几句改成一句一配（每句一个文件，登记进 voice/manifest.json）`); continue; }
        pieces.forEach((p, j) => {
          const l = job.lines[j], file = `line-${createHash('sha1').update(l.who + '|' + l.text).digest('hex').slice(0, 10)}.wav`;
          writeWav(path.join(VD, file), p.sr, p.x);
          const k = man.findIndex(e => e.text === l.text && (e.who || '') === l.who);
          const e = { text: l.text, who: l.who, file, nolabel: true }; if (k >= 0) man[k] = e; else man.push(e);
        });
        mkdirSync(path.join(SD, 'used'), { recursive: true });
        renameSync(job.src, path.join(SD, 'used', `${new Date().toISOString().replace(/[-:T]/g, '').slice(0, 14)}-${path.basename(job.src)}`));
        done.push(job.name);
        if (st[i].spans.length) found.push(`${job.name}（${st[i].spans.map(s => s.a < 1 ? '开头' : s.b >= len - 0.05 ? '末尾' : `${s.a} 秒处`).join('、')}）`);
        else if (skip[i] > 0) found.push(`${job.name}（开头，按停顿认的）`);
        else if (job.plat) missed.push(job.name);
      }
      writeFileSync(path.join(VD, 'manifest.json'), JSON.stringify(man, null, 1));
      console.log(done.length ? `切好了：${done.join('、')}（录音已挪进 voice/scenes/used/）；再跑 build` : '没找到要切的录音：按 voice/todo.json 每一项的 save 路径存（voice/scenes/<名字>.wav|mp3）');
      if (found.length) console.log(`平台 AI 标识语音（“内容由豆包 AI 生成”）去掉了 ${found.length} 项：${found.join('、')}；片头画面会写“本片由 AI 合成”`);
      if (missed.length) console.log(`这几项没找到平台的 AI 标识语音：${missed.join('、')}（平台这次可能没加）。build 会把每句录音再比一遍，check 发现哪句里还有标识会报出来，到时那句一句一配重配；别用 ffmpeg 手工切配音`);
      return;
    }
    const todo = writeTodo(F, film);
    console.log(`要配 ${todo.reduce((a, s) => a + s.lines.length, 0)} 句（${todo.length} 项），清单在 voice/todo.json。\n` + VOICE_HOW);
    return;
  }
  if (cmd === 'build') {
    const film = loadFilm(F);
    const t0 = Date.now(), voiced = voiceAll(F, film);
    const given = voiced.filter(v => v.sp.file && voiceFiles(F)[(v.who || '') + '|' + v.text]).length, mute = voiced.filter(v => !v.sp.file).length, lab = voiced.filter(v => v.label).length;
    console.log(`配音：${voiced.length} 句——现成音频 ${given} 句（voice/manifest.json）、合成 ${voiced.length - given - mute} 句（${ttsEngine()}）、没有声音 ${mute} 句，${((Date.now() - t0) / 1000).toFixed(1)} 秒` + (lab ? `；${lab} 句开头的平台 AI 标识语音已跳过` : ''));
    const eng = {};
    for (const e of ['map', 'derive']) {
      const dir = subStory(F, film, e, voiced);
      if (!dir) continue;
      if (e === 'map' && !existsSync(path.join(dir, 'mapdata.js'))) die('地图幕要先准备地名和地形：\n  node make.mjs F map places\n  node make.mjs F map map --yes-under 20   （用户同意下载时；不下载用 --cached）\n然后再 build。', 2);
      const code = engineMake(e, dir, ['check']);
      if (code !== 0) die(`${e === 'map' ? '地图' : '推导'}引擎编译没过（见上面的报错），改 film.json 里对应的幕再 build`, 2);
      eng[e] = dir;
    }
    const free = freePage(F, film, voiced) || { shots: [], subs: [] };
    const TL = buildTimeline(F, film, voiced, free, eng);
    if (film.aspect === '9:16') TL.vertical = true;   // 竖屏：静帧、拼板、成片都按 1080×1920 出
    const mus = music(F, film, TL);
    const mx = mix({ out: path.join(OUT, 'mix.wav'), duration: TL.duration, music: mus, voices: TL.lines.filter(l => l.vi >= 0 && voiced[l.vi].sp.file).map(l => ({ line: voiced[l.vi].sp, at: l.at })), duck: 0.3, lufs: film.loudness ?? -14 });
    TL.lufs = mx.lufs;
    const silent = voiced.filter(v => !v.sp.file).length;
    // 配音体检，check 报出来：切好的句子里还有平台标识（切串了、手工切过）；不同的句子开头是同一段录音（标识没去掉）
    const stray = voiced.filter(v => v.stray).map(v => ({ scene: v.scene, text: v.text, at: v.stray.map(s => s.a) }));
    const reg = voiceFiles(F), recs = voiced.filter(v => v.sp.file && reg[(v.who || '') + '|' + v.text]);   // 只查登记进来的录音（平台配的），本机合成的不查
    const same = sameOpenings(recs.map(v => { const { sr, chs } = readWav(v.sp.file); return { sr, x: chs[0].subarray(Math.round(v.sp.start * sr), Math.round((v.sp.start + v.sp.len) * sr)), text: v.text }; })).map(d => ({ a: recs[d.i].text, b: recs[d.j].text, r: d.r }));
    TL.voice = { engine: ttsEngine(), lines: voiced.length, silent, off: film.voice === false, stray, same };
    writeFileSync(tlFile, JSON.stringify(TL, null, 1));
    if (silent && film.voice !== false) {
      const todo = writeTodo(F, film);
      console.log(`\n━━ 还差配音：${silent} 句没有声音（这台机器没有合成语音，豆包工作的云电脑就是这样）━━\n片子要配音才能交。先用无声版接着看画面（sheet、stills、check 都能跑），出片前必须配好：\n清单 voice/todo.json（${todo.length} 项）。\n` + VOICE_HOW + `\n真的没有任何配音工具、或用户要纯字幕版时，在 film.json 写 "voice": false，交付时说明。`);
    }
    console.log(`\n片长 ${TL.duration.toFixed(1)} 秒，响度 ${mx.lufs} LUFS（目标 ${film.loudness ?? -14}）${film.lookDef ? `，风格卡 ${film.lookDef.id}（${film.lookDef.name}，${film.lookDef.variant} 配色${film.lookDef.variants ? '；可换 ' + ['default', ...Object.keys(film.lookDef.variants)].filter(v => v !== film.lookDef.variant).join(' / ') : ''}）` : ''}\n` + TL.segs.map(s => `${(s.uf0 / FPS).toFixed(1).padStart(6)}–${((s.uf0 + s.f1 - s.f0) / FPS).toFixed(1).padEnd(6)} ${s.shot.padEnd(6)} ${s.id}`).join('\n'));
    console.log('\n下一步：make.mjs F sheet 看拼板 → make.mjs F check → make.mjs F film');
    return;
  }
  // 改了剧本或画面、没重新 build 就看图出片，看到的是旧的（11-03 豆包工作里改完 scene.js 直接 stills，报错还是旧代码）：先自动 build
  if (['sheet', 'stills', 'check', 'film'].includes(cmd) && existsSync(tlFile)) {
    const built = statSync(tlFile).mtimeMs;
    const newer = readdirSync(F).filter(f => /\.(json|js|mjs)$/.test(f)).map(f => path.join(F, f)).concat([path.join(F, 'voice/manifest.json')]).filter(f => existsSync(f) && statSync(f).mtimeMs > built + 1);
    if (newer.length) { console.log(`（${newer.map(f => path.relative(F, f)).join('、')} 比上次 build 新，先自动 build）`); await run(F, 'build', [], flags); }
  }
  const TL = needTL();
  if (cmd === 'sheet') {
    const every = Number(flags.every || 0) || Math.max(1, Math.round(TL.duration / 32)), times = [];
    for (let t = Math.min(every / 2, TL.duration / 2); t < TL.duration; t += every) times.push(+t.toFixed(2));
    const pages = await sheetPages(F, TL, times, path.join(OUT, 'sheet.jpg'));
    console.log('拼板：' + pages.join('、') + '（用 Read 一页页看）');
  } else if (cmd === 'stills') {
    const times = rest.map(Number).filter(x => !isNaN(x)), imgs = await grab(F, TL, times, { q: 0.95 });
    mkdirSync(path.join(OUT, 'stills'), { recursive: true });
    imgs.forEach((d, i) => writeFileSync(path.join(OUT, 'stills', `t_${times[i].toFixed(2).padStart(7, '0')}.jpg`), Buffer.from(d.slice(d.indexOf(',') + 1), 'base64')));
    console.log(`出了 ${imgs.length} 张 → out/stills/`);
  } else if (cmd === 'check') {
    const film = loadFilm(F), n = await check(F, film, TL);
    process.exitCode = n ? 1 : 0;
  } else if (cmd === 'film') {
    if (TL.voice && TL.voice.silent && !TL.voice.off && !flags.mute) die(`还有 ${TL.voice.silent} 句没有配音，不出无声版：先照 SKILL.md“配音”配好（清单 voice/todo.json，豆包工作里用 seed-audio 的 text_to_audio_plus），make.mjs F voices split，再 build、film。用户要纯字幕版时在 film.json 写 "voice": false`, 2);
    const film = loadFilm(F), runsF = path.join(OUT, 'runs.json'), runs = existsSync(runsF) ? readJSON(runsF, 'out/runs.json') : { film: 0 };
    runs.film++; writeFileSync(runsF, JSON.stringify(runs));
    if (runs.film > 2) console.log(`（这是第 ${runs.film} 次整片渲染。改动小的话先用 sheet / stills 看，确认了再出整片。）`);
    const workers = Number(flags.workers || Math.max(2, Math.min(8, availableParallelism() - 1)));
    const framesOf = {};
    for (const e of [...new Set(TL.segs.map(s => s.engine))]) framesOf[e] = renderEngine(F, e, workers);
    const frames = assemble(F, TL, framesOf);
    const mp4 = path.join(OUT, `${film.title.replace(/[\\/:*?"<>|\s]+/g, '_')}.mp4`);
    const label = film.aiLabel === false ? null : (typeof film.aiLabel === 'string' && film.aiLabel.trim() ? film.aiLabel.trim() : '本片由 AI 合成');   // 片头右上角的 AI 标识（画面和配音都是 AI 做的）
    const r = node([path.join(SKILL, 'tools/encode.mjs'), frames, String(FPS), path.join(OUT, 'mix.wav'), mp4, ...(label ? ['--label', label] : [])]);
    if (r.status !== 0) die('编码失败', 1);
    console.log(`成片：${mp4}（${TL.duration.toFixed(1)} 秒）`);
  } else die(`不认识的步骤：${cmd}（build / sheet / stills / check / film / voices / map / derive）`);
}
