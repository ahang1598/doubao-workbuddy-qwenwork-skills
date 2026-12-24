// 知识短片引擎：时间轴、画布与画幅、主题、数学工具、文字排版与质检登记、通用素材与图元、字幕、收尾、逐帧接口。
// 约定：画面只由时间 t 决定（不读系统时间、不用无种子随机数、不联网），同一时刻永远画出同一帧。
// 片子的 film.html 先放 <script id="timeline" type="application/json">，再按顺序加载本文件和其他插件。
'use strict';

/* ───────── 时间轴与画幅 ───────── */
const TL = JSON.parse(document.getElementById('timeline').textContent);
const [W, H] = TL.size || [1920, 1080];
const cv = document.getElementById('c');
if (cv.width !== W) cv.width = W;
if (cv.height !== H) cv.height = H;
cv.style.aspectRatio = `${W} / ${H}`;
cv.style.width = `min(100vw, ${((100 * W) / H).toFixed(3)}vh)`;
cv.style.height = 'auto';
const ctx = cv.getContext('2d', { alpha: false, willReadFrequently: true });   // 固定走 CPU 光栅化，逐帧结果可复现
// 坐标换算：按 1920×1080 设计的数值换到当前画幅（16:9 下原样不变）
const sx = v => (v * W) / 1920, sy = v => (v * H) / 1080, sr = v => (v * Math.max(W, H)) / 1920;

// 版式：安全区（文字，四边 5%）、取景框（frame：地图取景用，沿用原来的边距，取景和地形范围不变）、字幕位置与字号、每句字数上限，随画幅换算；时间轴里的 layout 可以逐项改写
const LAYOUT = (() => {
  const r = W / H;
  const base = r >= 1.5
    ? { kind: '16:9', safe: { x0: 96, x1: W - 96, y0: 54, y1: H - 54 }, frame: { x0: 64, x1: W - 64, y0: 40, y1: H - 40 }, subX: W / 2, subY: H - 134, enY: H - 84, subSize: 52, enSize: 30, maxChars: 18 }
    : r <= 0.7   // 竖屏：上方让出状态栏，下方让出抖音的文案区，右侧让出点赞、评论按钮
      ? { kind: '9:16', safe: { x0: 72, x1: W - 150, y0: 220, y1: H - 400 }, frame: { x0: 72, x1: W - 150, y0: 220, y1: H - 400 }, subX: (72 + W - 150) / 2, subY: H - 520, enY: H - 470, subSize: 54, enSize: 30, maxChars: 14 }
      : { kind: '3:4', safe: { x0: Math.round(W * 0.05), x1: W - Math.round(W * 0.05), y0: 60, y1: H - 60 }, frame: { x0: 64, x1: W - 64, y0: 60, y1: H - 60 }, subX: W / 2, subY: H - 150, enY: H - 100, subSize: 52, enSize: 30, maxChars: 16 };
  const o = TL.layout || {};
  return { ...base, ...o, safe: { ...base.safe, ...(o.safe || {}) } };
})();

// 活停（统一片子里默认开，单独用引擎时默认关）：内容层缓慢推拉，字幕、年份框、片头片尾不动。
// 24 秒一个来回推近 DRIFT（3%），同时左右挪一点，任何时刻都在动，不会“只换字幕、画面僵住”。时间轴写 drift: 0 关掉
const DRIFT = TL.drift ?? (TL.embedded ? 0.03 : 0);
const driftTri = x => { x -= Math.floor(x); return x < 0.5 ? 2 * x : 2 - 2 * x; };
function driftOn(t) {
  if (!DRIFT) return false;
  const z = 1 + DRIFT * driftTri(t / 24), px = DRIFT * 400 * (driftTri(t / 24 + 0.25) - 0.5);
  ctx.save(); ctx.translate(W / 2 + px, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2);
  return true;
}
function driftOff(on) { if (on) ctx.restore(); }

/* ───────── 数学工具 ───────── */
const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
const lerp = (a, b, u) => a + (b - a) * u;
const ramp = (t, a, b) => clamp((t - a) / (b - a));
const sm = u => u * u * (3 - 2 * u);
const eio = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const eo = u => 1 - Math.pow(1 - u, 3);
const eoExpo = u => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));
// 一段时间内的显隐：a 之前、b 之后为 0，fi 秒淡入、fo 秒淡出
function env(t, a, b, fi = 0.6, fo = 0.6) {
  if (t <= a || t >= b) return 0;
  return Math.min(sm(ramp(t, a, a + fi)), 1 - sm(ramp(t, b - fo, b)));
}
// 带种子的随机数（mulberry32）：同一个种子永远给出同一串数
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// 关键帧插值：keys = [[t, v], …]，两帧之间用 ease 过渡，v 可以是数或数组
function keyed(keys, t, ease = eio) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1], [t1, v1] = keys[i], u = ease(ramp(t, t0, t1));
      return Array.isArray(v0) ? v0.map((x, k) => lerp(x, v1[k], u)) : lerp(v0, v1, u);
    }
  }
  return keys[keys.length - 1][1];
}

/* ───────── 主题：配色、背景、收尾参数（时间轴里写 "theme"） ───────── */
// 颜色名沿用暗金主题的叫法：gold / goldHi / goldDeep 是“强调色”，在别的主题里不一定是金色
const THEMES = {
  gold: { name: '暗金电影', col: { bg: '#0A0A1E', gold: '#E2BE6A', goldHi: '#F8E6AE', goldDeep: '#A9823A', ink: '#EEE7D8', dim: '#A9A7BD' },
    qaBg: '#1A1A3A', fade: '#000', grain: 0.06, vignette: true, glowColor: 'rgba(226,190,106,0.6)',
    panel: { fill: 'rgba(16,16,40,0.9)', fillA: 0.92, stroke: 'rgba(226,190,106,0.45)', strokeA: 0.6, r: 12, lw: 1.5, bg: '#101028' } },
  ink: { name: '宣纸水墨', col: { bg: '#E7DCC3', ink: '#1E1913', dim: '#4C443A', gold: '#9C2A22', goldHi: '#A8322A', goldDeep: '#7A2219' },
    qaBg: '#E7DCC3', fade: '#1a1712', grain: 0, vignette: false, glowColor: 'rgba(156,42,34,0.35)',
    panel: { fill: 'rgba(236,227,205,0.92)', fillA: 0.9, stroke: 'rgba(120,95,60,0.6)', strokeA: 0.5, r: 10, lw: 1.5, bg: '#ECE3CD' } },
  qinglv: { name: '青绿古舆图', col: { bg: '#E6D9BA', ink: '#2A251F', dim: '#5B5246', gold: '#B23A26', goldHi: '#C4472F', goldDeep: '#8A2C1C' },
    qaBg: '#E6D9BA', fade: '#1f1b15', grain: 0, vignette: false, glowColor: 'rgba(178,58,38,0.32)',
    panel: { fill: 'rgba(240,231,208,0.93)', fillA: 0.92, stroke: 'rgba(46,95,120,0.55)', strokeA: 0.55, r: 6, lw: 1.8, bg: '#F0E7D0' } },
  ice: { name: '冰蓝夜色', col: { bg: '#071322', ink: '#EAF4FA', dim: '#9DB3C4', gold: '#6FD3FF', goldHi: '#D6F3FF', goldDeep: '#2E86C1' },
    qaBg: '#0B1A2E', fade: '#000', grain: 0.05, vignette: true, glowColor: 'rgba(79,195,255,0.55)',
    panel: { fill: 'rgba(11,26,46,0.92)', fillA: 0.92, stroke: 'rgba(127,216,255,0.45)', strokeA: 0.6, r: 14, lw: 1.5, bg: '#0B1A2E' } },
  paper: { name: '米色纸本', col: { bg: '#F2EBDD', ink: '#23262F', dim: '#585C68', gold: '#B83D28', goldHi: '#C9502F', goldDeep: '#8E2E1E' },
    qaBg: '#F2EBDD', fade: '#2a2620', grain: 0, vignette: false, glowColor: 'rgba(184,61,40,0.3)',
    panel: { fill: 'rgba(255,251,242,0.94)', fillA: 0.95, stroke: 'rgba(35,38,47,0.35)', strokeA: 0.6, r: 12, lw: 1.5, bg: '#FFFBF2' } },
  cinema: { name: '电影感暗场', col: { bg: '#0B0A0E', gold: '#E9C47C', goldHi: '#FFE9B8', goldDeep: '#A47F3E', ink: '#F3EEE4', dim: '#A39E94' },
    qaBg: '#17151B', fade: '#000', grain: 0.07, vignette: true, glowColor: 'rgba(233,196,124,0.65)',
    panel: { fill: 'rgba(20,18,24,0.88)', fillA: 0.9, stroke: 'rgba(233,196,124,0.4)', strokeA: 0.6, r: 10, lw: 1.4, bg: '#141218' } },
  blueprint: { name: '蓝图', col: { bg: '#0E2A47', ink: '#EAF2FA', dim: '#A8BED3', gold: '#FFC857', goldHi: '#FFE3A3', goldDeep: '#C9962E' },
    qaBg: '#123356', fade: '#06121f', grain: 0.04, vignette: true, glowColor: 'rgba(255,200,87,0.5)',
    panel: { fill: 'rgba(10,32,56,0.92)', fillA: 0.92, stroke: 'rgba(168,190,211,0.5)', strokeA: 0.6, r: 6, lw: 1.5, bg: '#0A2038' } },
};
// hex 颜色加透明度：rgba('#E2BE6A', 0.5) → 'rgba(226,190,106,0.5)'
function rgba(hex, a) {
  const h = hex.replace('#', ''), f = h.length === 3 ? [...h].map(c => c + c).join('') : h;
  return `rgba(${parseInt(f.slice(0, 2), 16)},${parseInt(f.slice(2, 4), 16)},${parseInt(f.slice(4, 6), 16)},${a})`;
}
// 两个 hex 颜色按比例混合：mixHex('#B83D28', '#FFFFFF', 0.45)
function mixHex(a, b, u) {
  const p = h => { const f = h.replace('#', ''); return [0, 2, 4].map(i => parseInt(f.slice(i, i + 2), 16)); };
  const [x, y] = [p(a), p(b)];
  return '#' + x.map((v, i) => Math.round(lerp(v, y[i], u)).toString(16).padStart(2, '0')).join('');
}
const THEME_NAME = TL.theme || 'gold';
// 统一片子写了风格卡（lookBg）：推导幕的底、面板、压暗跟风格卡走，不然黑板片子一到推导幕就跳成基底主题的深蓝
const LB = TL.lookBg || null, PB = LB ? mixHex(LB.bg, '#000000', 0.22) : null;
const THEME = LB && THEMES[THEME_NAME] ? { ...THEMES[THEME_NAME], vignette: false, grain: 0, fade: LB.bg, qaBg: LB.bg, panel: { ...THEMES[THEME_NAME].panel, fill: rgba(PB, 0.92), stroke: rgba(LB.ink, 0.35), bg: PB } } : THEMES[THEME_NAME];
if (!THEME) throw new Error(`没有这个主题：${THEME_NAME}（可选 ${Object.keys(THEMES).join(' / ')}）`);
const COL = { ...THEME.col };
// 参考图配色（film.json 的 palette）：底色、正文、次要字、强调色换成从参考图里取的颜色，其余跟主题走
if (TL.palette) { const p = TL.palette; if (p.bg) COL.bg = p.bg; if (p.ink) COL.ink = p.ink; if (p.dim) COL.dim = p.dim; if (p.accent) { COL.gold = p.accent; COL.goldHi = mixHex(p.accent, '#FFFFFF', 0.4); COL.goldDeep = mixHex(p.accent, '#000000', 0.3); } }
const PANEL_BG = THEME.panel.bg;
// 发光条（hbar）的配色：暗金主题沿用原来的奶油色亮端，其余主题从强调色推出来；浅色主题光晕弱一些
const LIGHT_THEME = THEME_NAME === 'ink' || THEME_NAME === 'paper' || THEME_NAME === 'qinglv';
const BAR = THEME_NAME === 'gold' ? { from: 'rgba(169,130,58,0.9)', to: 'rgba(255,242,208,1)', shadow: 'rgba(226,190,106,0.6)' }
  : { from: rgba(COL.goldDeep, 0.9), to: rgba(COL.goldHi, 1), shadow: rgba(COL.gold, LIGHT_THEME ? 0.25 : 0.6) };   // 字放在 panel() 上时，txt 传 bg: PANEL_BG，质检按这个底色算对比度
// 字体：macOS 系统字体在前，其他系统的常见字体在后兜底（商业发布前确认字体授权，见 references/engine-api.md）
const FONT = {
  serif: '"Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", serif',
  sans: '"PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", sans-serif',
  latin: '"Avenir Next", "Helvetica Neue", "Segoe UI", Roboto, sans-serif',
  didot: 'Didot, "Bodoni 72", "Bodoni MT", serif',
  bask: 'Baskerville, "Baskerville Old Face", serif',
};

/* ───────── 等待项：图片解码、字体加载，渲染工具会先等 __ready ───────── */
const READY = [];
let AI_USED = !!TL.aiLabel;
const IMAGES = [];
// 用片子目录里的字体文件（可选）：loadFont('Noto Serif SC', 'fonts/NotoSerifSC.otf', { weight: '700' })
function loadFont(family, url, desc = {}) {
  const f = new FontFace(family, `url(${url})`, desc);
  READY.push(f.load().then(ff => document.fonts.add(ff)));
  return family;
}
// 载入图片素材；AI 生成的图写 { ai: true }，片头会自动加“AI 生成”标识，质检也会对照 assets.json
// 只认片子目录里的本地文件（相对路径、不带协议、不含 ..）：网上的图先下载、登记，再引用
function loadImage(path, o = {}) {
  if (typeof path !== 'string' || /^[a-z][a-z0-9+.-]*:|^[\\/]|(^|[\\/])\.\.([\\/]|$)/i.test(path)) throw new Error(`图片只能用片子目录里的本地文件（相对路径、不含 ..）：${String(path).slice(0, 80)}`);
  const im = new Image();
  im.src = path;
  im.__ai = !!o.ai;
  READY.push(im.decode().catch(() => { throw new Error(`图片载入失败：${path}`); }));
  IMAGES.push({ path, ai: !!o.ai });
  if (o.ai) AI_USED = true;
  return im;
}
// 片子里既有 AI 图又有真图（古画、文物、照片）：AI 图上要单独标“AI 示意”，免得被当成真图（image.js 自动加）
const MIXED_IMAGES = () => IMAGES.some(i => i.ai) && IMAGES.some(i => !i.ai);

/* ───────── 文字与登记（质检用） ───────── */
let REG = { texts: [], shapes: [], yields: [] };
// 登记一个亮物体或图片区域：字压在 lum ≥ 0.3 的区域上又没有描边衬底或底色，质检会报；a 是这块区域的不透明度（地图标签避让时用）
function shape(id, x, y, w, h, lum, a = 1, extra) { REG.shapes.push({ id, x, y, w, h, lum, a, ...(extra || {}) }); }
// 每帧开头、收尾时要跑的插件钩子（地图的标签避让在收尾时统一画）
const FRAME_BEGIN = [], FRAME_END = [];
function setFont(o) {
  ctx.font = `${o.style || 'normal'} ${o.wt || 400} ${o.size || 40}px ${o.fam || FONT.sans}`;
  ctx.letterSpacing = (o.ls || 0) + 'px';
}
function advance(s, o) { ctx.save(); setFont(o); const w = ctx.measureText(s).width; ctx.restore(); return w; }
// 不画，只算 txt 会登记的包围盒（同样的字体、对齐、字距、缩放）
function measure(s, x, y, o = {}) {
  if (!s) return { x, y, w: 0, h: 0 };
  ctx.save(); setFont(o); ctx.textAlign = o.align || 'left'; ctx.textBaseline = 'alphabetic';
  const m = ctx.measureText(s); ctx.restore();
  const sc = o.scale ?? 1, lsFix = (o.ls || 0) * (o.align === 'center' ? 0.5 : o.align === 'right' ? 1 : 0);
  return { x: x + (lsFix - m.actualBoundingBoxLeft) * sc, y: y - m.actualBoundingBoxAscent * sc,
    w: (m.actualBoundingBoxLeft + m.actualBoundingBoxRight) * sc, h: (m.actualBoundingBoxAscent + m.actualBoundingBoxDescent) * sc };
}
function goldGrad(y0, y1) {
  const g = ctx.createLinearGradient(0, y0, 0, y1);
  g.addColorStop(0, COL.goldHi); g.addColorStop(0.55, COL.gold); g.addColorStop(1, COL.goldDeep);
  return g;
}
// 写一段字并登记包围盒。o：size wt fam style color a align ls scale glow glowColor grad halo haloW bg role group regBox（登记给质检的框，带底色的小标签按整块底色登记）
// role：title 片名、sub 字幕、label 标注、year 年份、quote 引文、map 地名、end 片尾、decor 装饰（不参与质检）
function txt(s, x, y, o = {}) {
  const a = o.a ?? 1;
  if (!s || a <= 0.004) return { x, y, w: 0, h: 0 };
  ctx.save();
  setFont(o);
  ctx.textAlign = o.align || 'left';
  ctx.textBaseline = 'alphabetic';
  const m = ctx.measureText(s);
  const sc = o.scale ?? 1;
  const lsFix = (o.ls || 0) * (o.align === 'center' ? 0.5 : o.align === 'right' ? 1 : 0);
  const asc = m.actualBoundingBoxAscent, desc = m.actualBoundingBoxDescent;
  ctx.translate(x, y);
  if (sc !== 1) ctx.scale(sc, sc);
  ctx.globalAlpha = a;
  if (o.glow) { ctx.shadowColor = o.glowColor || THEME.glowColor; ctx.shadowBlur = o.glow; }
  if (o.halo) { // 描边衬底：字压在地图、图片上时用，默认不启用
    ctx.save(); ctx.shadowBlur = 0; ctx.lineJoin = 'round'; ctx.miterLimit = 2;
    ctx.strokeStyle = o.halo; ctx.lineWidth = o.haloW || 7; ctx.strokeText(s, lsFix, 0); ctx.restore();
  }
  ctx.fillStyle = o.grad ? goldGrad(-asc, desc) : (o.color || COL.ink);
  ctx.fillText(s, lsFix, 0);
  ctx.restore();
  const box = {
    x: x + (lsFix - m.actualBoundingBoxLeft) * sc, y: y - asc * sc,
    w: (m.actualBoundingBoxLeft + m.actualBoundingBoxRight) * sc, h: (asc + desc) * sc,
  };
  REG.texts.push({ s, size: (o.size || 40) * sc, color: o.grad ? COL.gold : (o.color || COL.ink), a,
    role: o.role || 'label', group: o.group || null, ...(o.bg ? { bg: o.bg } : {}), ...(o.halo ? { halo: o.halo } : {}), ...(o.regBox || box) });   // halo 登记颜色：质检拿描边的颜色当这段字的底色算对比度
  return box;
}
// 一串带上标的文字，如 2ⁿ、10²¹；tokens: [{s, sup, it, color}]
function seq(tokens, cx, y, o) {
  const size = o.size || 40;
  const supK = o.supScale ?? (size < 60 ? 0.7 : 0.56);   // 小字号的上标放大些，保证 ≥ 28px
  const parts = tokens.map(tk => {
    const po = { ...o, size: tk.sup ? size * supK : size, style: tk.it ? 'italic' : (o.style || 'normal'),
      color: tk.color || o.color };
    return { tk, po, w: advance(tk.s, po) };
  });
  const total = parts.reduce((p, q) => p + q.w, 0);
  let x = o.align === 'left' ? cx : cx - total / 2;
  for (const { tk, po, w } of parts) {
    txt(tk.s, x, tk.sup ? y - size * (supK > 0.6 ? 0.36 : 0.42) : y, { ...po, align: 'left', group: o.group || 'seq' });
    x += w;
  }
  return total;
}
// 字幕：整行居中，关键词换强调色
function richLine(s, hl, cx, y, o) {
  const segs = [];
  let i = 0;
  while (i < s.length) {
    let best = null;
    for (const h of hl || []) {
      const j = s.indexOf(h, i);
      if (j >= 0 && (best === null || j < best.j)) best = { j, h };
    }
    if (!best) { segs.push([s.slice(i), false]); break; }
    if (best.j > i) segs.push([s.slice(i, best.j), false]);
    segs.push([best.h, true]);
    i = best.j + best.h.length;
  }
  const widths = segs.map(([p]) => advance(p, o));
  const total = widths.reduce((p, q) => p + q, 0);
  let x = cx - total / 2;
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  segs.forEach(([p, h], k) => {
    const b = txt(p, x, y, { ...o, color: h ? (o.hlColor || COL.gold) : o.color, role: 'sub', group: 'sub' });
    if (b.w) { x0 = Math.min(x0, b.x); x1 = Math.max(x1, b.x + b.w); y0 = Math.min(y0, b.y); y1 = Math.max(y1, b.y + b.h); }
    x += widths[k];
  });
  if (x1 > x0) REG.texts.push({ s, size: o.size, color: o.color, a: o.a, role: 'subline', group: 'subline', x: x0, y: y0, w: x1 - x0, h: y1 - y0 });
}
// 竖排引文，从右往左读：cols 每列一串字
function vquote(cols, xRight, yTop, a, size = 42, gap = 56, o = {}) {
  cols.forEach((s, ci) => [...s].forEach((ch, k) => {
    txt(ch, xRight - ci * gap, yTop + k * (size + 8) + size, { size, fam: FONT.serif, wt: 700, color: COL.ink, align: 'center', a, role: 'quote', group: 'vq' + xRight, ...o });
  }));
}

/* ───────── 通用素材 ───────── */
function makeCanvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
function radialSprite(stops, size = 128) {
  const c = makeCanvas(size, size), g = c.getContext('2d');
  const rg = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [p, col] of stops) rg.addColorStop(p, col);
  g.fillStyle = rg; g.fillRect(0, 0, size, size);
  return c;
}
const SPR_GOLD = radialSprite([[0, 'rgba(255,238,190,1)'], [0.18, 'rgba(240,204,120,0.62)'], [0.5, 'rgba(226,190,106,0.14)'], [1, 'rgba(226,190,106,0)']]);
const SPR_SOFT = radialSprite([[0, 'rgba(255,246,222,0.9)'], [0.35, 'rgba(240,214,150,0.35)'], [1, 'rgba(226,190,106,0)']], 256);
const SPR_ICE = radialSprite([[0, 'rgba(225,246,255,1)'], [0.2, 'rgba(140,210,255,0.62)'], [0.5, 'rgba(90,170,230,0.14)'], [1, 'rgba(90,170,230,0)']]);
const SPR_BLUE = radialSprite([[0, 'rgba(190,235,255,0.95)'], [0.35, 'rgba(79,195,255,0.4)'], [1, 'rgba(40,120,200,0)']], 256);
// 背景：每个主题一张，片子每帧先画 BG
const BG = (() => {
  const c = makeCanvas(W, H), g = c.getContext('2d');
  const area = (W * H) / (1920 * 1080);
  if (LB) { // 风格卡的底：中间略亮、四周到 bg2、细颗粒；黑板再加没擦净的粉笔印和木框（同 kits/looks.js 的 chalk）
    const gr = g.createRadialGradient(sx(960), sy(486), 0, sx(960), sy(540), sr(1440));
    gr.addColorStop(0, mixHex(LB.bg, LB.ink, 0.05)); gr.addColorStop(1, LB.bg2 || LB.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H);
    const r = rng(101);
    for (let i = 0, n = Math.round(9000 * area); i < n; i++) { g.fillStyle = r() < 0.5 ? rgba(LB.ink, 0.015 + r() * 0.03) : `rgba(0,0,0,${(0.03 + r() * 0.04).toFixed(3)})`; g.fillRect(r() * W, r() * H, sr(1.3), sr(1.3)); }
    if (LB.id === 'chalk') {
      g.lineCap = 'round';
      for (let i = 0; i < 9; i++) { const x = r() * W, y = r() * H * 0.85, w = sr(180 + r() * 420); g.strokeStyle = rgba(LB.ink, 0.025 + r() * 0.03); g.lineWidth = sr(30 + r() * 50); g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w / 2, y + sr(-40 + r() * 80), x + w, y + sr((r() - 0.5) * 60)); g.stroke(); }
      const fw = sr(14); g.fillStyle = '#6B4A2E'; g.fillRect(0, 0, W, fw); g.fillRect(0, H - fw, W, fw); g.fillRect(0, 0, fw, H); g.fillRect(W - fw, 0, fw, H);
      g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(fw, fw, W - 2 * fw, sr(3));
    }
  } else if (THEME_NAME === 'ink' || THEME_NAME === 'qinglv') { // 宣纸（青绿古舆图同一种绢纸底）：底色、晕斑、纤维、四周压暗
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
    const r = rng(321);
    for (let i = 0, n = Math.round(60 * area); i < n; i++) {
      const x = r() * W, y = r() * H, rad = 80 + r() * 260, dark = r() < 0.5;
      const rg = g.createRadialGradient(x, y, 0, x, y, rad);
      rg.addColorStop(0, dark ? 'rgba(150,120,80,0.05)' : 'rgba(255,250,235,0.08)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = rg; g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
    }
    g.lineCap = 'round';
    for (let i = 0, n = Math.round(2600 * area); i < n; i++) {
      const x = r() * W, y = r() * H, len = 6 + r() * 26, ang = r() * Math.PI;
      g.strokeStyle = `rgba(120,95,60,${0.03 + r() * 0.06})`; g.lineWidth = 0.6 + r() * 0.8;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len); g.stroke();
    }
    const vg = g.createRadialGradient(sx(960), sy(520), sr(520), sx(960), sy(540), sr(1250));
    vg.addColorStop(0, 'rgba(90,60,30,0)'); vg.addColorStop(1, 'rgba(90,60,30,0.28)');
    g.fillStyle = vg; g.fillRect(0, 0, W, H);
  } else if (THEME_NAME === 'ice') { // 夜空：上深下浅，中间一团冷光
    let gr = g.createLinearGradient(0, 0, 0, H);
    gr.addColorStop(0, '#040A14'); gr.addColorStop(1, '#0B1A2E');
    g.fillStyle = gr; g.fillRect(0, 0, W, H);
    gr = g.createRadialGradient(sx(960), sy(420), 0, sx(960), sy(420), sr(1100));
    gr.addColorStop(0, 'rgba(40,90,140,0.25)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, W, H);
  } else if (THEME_NAME === 'paper') { // 米色纸：平涂底色、极淡的纸斑、四角微暖
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
    const r = rng(511);
    for (let i = 0, n = Math.round(40 * area); i < n; i++) {
      const x = r() * W, y = r() * H, rad = 120 + r() * 320;
      const rg = g.createRadialGradient(x, y, 0, x, y, rad);
      rg.addColorStop(0, r() < 0.5 ? 'rgba(170,140,100,0.035)' : 'rgba(255,255,250,0.06)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = rg; g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
    }
    const vg = g.createRadialGradient(sx(960), sy(540), sr(600), sx(960), sy(540), sr(1300));
    vg.addColorStop(0, 'rgba(120,90,50,0)'); vg.addColorStop(1, 'rgba(120,90,50,0.14)');
    g.fillStyle = vg; g.fillRect(0, 0, W, H);
  } else if (THEME_NAME === 'blueprint') { // 蓝图：深蓝底、细网格、粗网格
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
    const rg = g.createRadialGradient(sx(960), sy(480), 0, sx(960), sy(480), sr(1200));
    rg.addColorStop(0, 'rgba(40,90,140,0.35)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
    for (const [step, a] of [[40, 0.05], [200, 0.11]]) {
      g.strokeStyle = `rgba(168,190,211,${a})`; g.lineWidth = 1;
      g.beginPath();
      for (let x = 0.5; x < W; x += step) { g.moveTo(x, 0); g.lineTo(x, H); }
      for (let y = 0.5; y < H; y += step) { g.moveTo(0, y); g.lineTo(W, y); }
      g.stroke();
    }
  } else if (THEME_NAME === 'cinema') { // 电影感暗场：近黑暖底，上方一束柔光，左下一点冷色反光，四周压得很暗（暗角和颗粒在收尾时加）
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
    let rg = g.createRadialGradient(sx(960), sy(360), 0, sx(960), sy(360), sr(1000));
    rg.addColorStop(0, 'rgba(120,92,52,0.30)'); rg.addColorStop(0.5, 'rgba(60,46,30,0.12)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
    rg = g.createRadialGradient(sx(240), sy(1000), 0, sx(240), sy(1000), sr(640));
    rg.addColorStop(0, 'rgba(40,60,90,0.12)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
  } else { // 暗金：深蓝黑底，中间一团暖光，左下角一点余晖
    g.fillStyle = COL.bg; g.fillRect(0, 0, W, H);
    let rg = g.createRadialGradient(sx(960), sy(470), 0, sx(960), sy(470), sr(1150));
    rg.addColorStop(0, 'rgba(40,38,88,0.55)'); rg.addColorStop(0.55, 'rgba(20,20,52,0.22)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
    rg = g.createRadialGradient(sx(260), sy(980), 0, sx(260), sy(980), sr(700));
    rg.addColorStop(0, 'rgba(120,90,40,0.10)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, H);
  }
  return c;
})();
const VIG = (() => {
  const c = makeCanvas(W, H), g = c.getContext('2d');
  const rg = g.createRadialGradient(sx(960), sy(540), sr(430), sx(960), sy(540), sr(1250));
  rg.addColorStop(0, 'rgba(0,0,0,0)'); rg.addColorStop(1, 'rgba(0,0,0,0.6)');
  g.fillStyle = rg; g.fillRect(0, 0, W, H);
  return c;
})();
const GRAIN = [0, 1, 2, 3].map(k => {
  const c = makeCanvas(256, 256), g = c.getContext('2d');
  const id = g.createImageData(256, 256), r = rng(1000 + k);
  for (let i = 0; i < 256 * 256; i++) {
    const v = 128 + (r() - 0.5) * 150;
    id.data[i * 4] = id.data[i * 4 + 1] = id.data[i * 4 + 2] = v; id.data[i * 4 + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  return c;
});
const DUST = (() => {
  const r = rng(7), a = [];
  for (let i = 0; i < 170; i++) a.push({ x: r() * W, y: r() * H, z: 0.25 + r() * 0.75, ph: r() * 6.283, sp: 0.4 + r() * 0.9 });
  return a;
})();

/* ───────── 通用绘制 ───────── */
function glow(x, y, size, a, spr = SPR_SOFT) {
  if (a <= 0.003) return;
  ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = a;
  ctx.drawImage(spr, x - size / 2, y - size / 2, size, size);
  ctx.restore();
}
// 漂浮的光尘；pull 往中心收拢，burst 从中心炸开（片名重拍时用）
function drawDust(t, alpha, pull, burst, spr = SPR_GOLD) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  for (const p of DUST) {
    let x = ((p.x + t * 9 * p.z * p.sp) % (W + 60) + (W + 60)) % (W + 60) - 30;
    let y = ((p.y - t * 6 * p.z * p.sp) % (H + 60) + (H + 60)) % (H + 60) - 30;
    if (pull || burst) {
      const dx = x - W / 2, dy = y - sy(500), d = Math.hypot(dx, dy) + 1;
      x += -dx * pull * 0.45 + (dx / d) * burst * (90 + 240 * p.z);
      y += -dy * pull * 0.45 + (dy / d) * burst * (90 + 240 * p.z);
    }
    const tw = 0.55 + 0.45 * Math.sin(t * 1.1 * p.sp + p.ph);
    const s = 3 + 7 * p.z * p.z;
    ctx.globalAlpha = alpha * tw * (0.18 + 0.5 * p.z);
    ctx.drawImage(spr, x - s, y - s, s * 2, s * 2);
  }
  ctx.restore();
}
// 线稿图标的描边：强调色、圆角、淡淡的光晕
function goldStroke(a, w = 3) {
  ctx.strokeStyle = rgba(COL.gold, a); ctx.lineWidth = w;
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.shadowColor = rgba(COL.gold, LIGHT_THEME ? 0.2 : 0.5); ctx.shadowBlur = 8;
}
function roundRect(x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.arcTo(x + w, y, x + w, y + r, r);
  ctx.lineTo(x + w, y + h - r); ctx.arcTo(x + w, y + h, x + w - r, y + h, r);
  ctx.lineTo(x + r, y + h); ctx.arcTo(x, y + h, x, y + h - r, r);
  ctx.lineTo(x, y + r); ctx.arcTo(x, y, x + r, y, r); ctx.closePath();
}
// 卡片底板：颜色取主题的 panel，可逐项改写；上面的字传 bg: PANEL_BG
function panel(x, y, w, h, a, o = {}) {
  if (a <= 0.003) return;
  const p = { ...THEME.panel, ...o };
  ctx.save(); ctx.globalAlpha = a * p.fillA; ctx.fillStyle = p.fill; roundRect(x, y, w, h, p.r); ctx.fill();
  ctx.globalAlpha = a * p.strokeA; ctx.strokeStyle = p.stroke; ctx.lineWidth = p.lw; ctx.stroke(); ctx.restore();
  shape('panel', x, y, w, h, 0, a);   // 卡片区域：地图标签、人物标记会自动让开
}
function line(x0, y0, x1, y1, color, a, w = 2, dash = null) {
  if (a <= 0.003) return;
  ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round';
  if (dash) ctx.setLineDash(dash);
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.restore();
}
function arrow(x0, y0, x1, y1, color, a, w = 3.5, head = 14) {
  if (a <= 0.003) return;
  const ang = Math.atan2(y1 - y0, x1 - x0);
  ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.fillStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1 - Math.cos(ang) * head * 0.6, y1 - Math.sin(ang) * head * 0.6); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x1, y1);
  ctx.lineTo(x1 - Math.cos(ang - 0.45) * head, y1 - Math.sin(ang - 0.45) * head);
  ctx.lineTo(x1 - Math.cos(ang + 0.45) * head, y1 - Math.sin(ang + 0.45) * head); ctx.closePath(); ctx.fill();
  ctx.restore();
}
// 红色印章白字：两字以内竖排一列，三四字排成两列
function seal(chars, x, y, size, a, color = COL.gold, ink) {
  if (a <= 0.003) return;
  if (!ink) { // 印章底色浅（暗色主题的金色）时用深色字，底色深（宣纸主题的朱红）时用米色字
    const m = /^#([0-9a-f]{6})$/i.exec(color), v = m ? [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16) / 255) : [0.5, 0.5, 0.5];
    ink = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.45 ? '#2A1E0A' : '#F6EEDC';
  }
  const n = chars.length, w = size * (n > 2 ? 2 : 1) + 18, h = size * Math.ceil(n / (n > 2 ? 2 : 1)) + 18;
  ctx.save(); ctx.globalAlpha = a * 0.92; ctx.fillStyle = color; roundRect(x - w / 2, y - h / 2, w, h, 6); ctx.fill(); ctx.restore();
  [...chars].forEach((ch, i) => {
    const col = n > 2 ? 1 - Math.floor(i / 2) : 0, row = n > 2 ? i % 2 : i;
    txt(ch, x + (n > 2 ? (col - 0.5) * size : 0), y - h / 2 + 9 + size * (row + 0.86), { size, fam: FONT.serif, wt: 700, color: ink, align: 'center', a, role: 'seal', group: 'seal' + x, bg: color });
  });
}
function hbar(x, y, len, h, a) {
  if (a <= 0.003 || len <= 0) return;
  ctx.save(); ctx.globalAlpha = a;
  const g = ctx.createLinearGradient(x, 0, x + len, 0);
  g.addColorStop(0, BAR.from); g.addColorStop(1, BAR.to);
  ctx.fillStyle = g; ctx.shadowColor = BAR.shadow; ctx.shadowBlur = 16;
  roundRect(x, y - h / 2, len, h, Math.min(h / 2, len / 2)); ctx.fill();
  ctx.restore();
}
function dashLine(x0, y0, x1, y1, a, dash = [10, 10], w = 2) {
  if (a <= 0.003) return;
  ctx.save(); ctx.globalAlpha = a; ctx.setLineDash(dash); ctx.strokeStyle = COL.gold; ctx.lineWidth = w;
  ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.restore();
}
// 左上角的年份计数器：从 y0 滚到 y1（ta → tb），note 是一行小注；o.x、o.y 改位置
function drawYear(t, A, y0, y1, ta, tb, note, o = {}) {
  if (A <= 0.003) return;
  const X = o.x ?? 112, Y = o.y ?? 104;
  const yv = Math.round(lerp(y0, y1, eio(ramp(t, ta, tb))));
  txt(yv < 0 ? '公元前' : '公元', X, Y, { size: 28, color: COL.dim, a: A, role: 'year' });
  ctx.save(); ctx.globalAlpha = A * 0.6; ctx.strokeStyle = COL.gold; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(X, Y + 18); ctx.lineTo(X + 198, Y + 18); ctx.stroke(); ctx.restore();
  txt(String(Math.abs(yv)), X - 4, Y + 92, { size: 76, fam: FONT.didot, color: COL.goldHi, a: A, glow: 10, role: 'year' });
  if (note) txt(note, X, Y + 140, { size: 28, color: COL.dim, a: A * sm(ramp(t, tb - 0.2, tb + 0.6)), role: 'year' });
}

// 脉冲圈：t0 时刻从 r0 扩到 r1 并淡出（地名易手、托孤、三顾这类“发生了一件事”的提示）
function pulse(x, y, t, t0, a, color = COL.gold, r0 = 10, r1 = 46, dur = 1.2) {
  const u = ramp(t, t0, t0 + dur);
  if (u <= 0 || u >= 1 || a <= 0.003) return;
  ctx.save(); ctx.globalAlpha = a * (1 - u); ctx.strokeStyle = color; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(x, y, lerp(r0, r1, eo(u)), 0, Math.PI * 2); ctx.stroke(); ctx.restore();
}
// 竖排引文卡：卡片 + 印章 + 竖排原文（从右往左）+ 出处。x、y 是卡片左上角；返回卡片宽高，方便排版
function quoteCard(cols, x, y, a, src, sealText, o = {}) {
  const size = o.size || 46, gap = size + 22, n = Math.max(...cols.map(s => [...s].length));
  const w = Math.max(cols.length * gap + 90, advance(src || '', { size: 28 }) + 60), h = n * (size + 8) + 190;   // 出处比竖排字宽时，卡片跟着放宽
  if (a <= 0.003) return { w, h };
  panel(x, y, w, h, a);
  seal(sealText, x + w / 2, y + 52, 32, a);
  vquote(cols, x + w / 2 + ((cols.length - 1) * gap) / 2, y + 96, a, size, gap, { group: 'q' + x });
  txt(src, x + w / 2, y + h - 30, { size: 28, color: COL.dim, align: 'center', a, role: 'label', group: 'q' + x });
  return { w, h };
}
// 年份框（人物片用）：spans = [[开始, 结束, 年份], …]；o.born 出生年（给了就加一行年龄，按虚岁），o.name 人名，o.x、o.y 位置
function yearPanel(t, spans, o = {}) {
  const x0 = o.x ?? W / 2 - 200, y0 = o.y ?? 36;
  for (const [a, b, y] of spans) {
    const A = env(t, a, b, 0.5, 0.5);
    if (A <= 0.003) continue;
    panel(x0, y0, 400, 150, A);
    txt(y < 0 ? '公元前' : '公元', x0 + 30, y0 + 50, { size: 28, color: COL.dim, a: A, role: 'year', bg: PANEL_BG });
    txt(String(Math.abs(y)), x0 + 26, y0 + 120, { size: 66, fam: FONT.didot, color: COL.gold, a: A, role: 'year', bg: PANEL_BG });
    if (o.born !== undefined) {
      txt(`${o.name ? o.name + ' ' : ''}${y - o.born + 1} 岁`, x0 + 200, y0 + 96, { size: 36, fam: FONT.serif, wt: 700, color: COL.ink, a: A, role: 'year', bg: PANEL_BG });
      txt('（虚岁）', x0 + 200, y0 + 132, { size: 28, color: COL.dim, a: A, role: 'year', bg: PANEL_BG });
    }
  }
}

/* ───────── 字幕：读时间轴里的 subs ───────── */
// TL.subStyle 可写 { en: false 不画英文行, plate: true 字幕下垫一条渐变暗底（压在图片上时用）, size, color, hlColor }
function drawSubs(t) {
  const st = TL.subStyle || {};
  const L = LAYOUT, size = st.size || L.subSize;
  const lightOnPlate = st.plate && LIGHT_THEME;   // 浅色主题垫了暗底，字幕换成浅色字
  const fg = st.color || (lightOnPlate ? '#F4F1EA' : COL.ink), hl = st.hlColor || (lightOnPlate ? mixHex(COL.gold, '#FFFFFF', 0.45) : COL.gold);
  const enColor = lightOnPlate ? '#CFCBC2' : COL.dim;
  for (const s of TL.subs) {
    const a = env(t, s.a, s.b, 0.3, 0.3);
    if (!a) continue;
    const rise = (1 - sm(ramp(t, s.a, s.a + 0.3))) * 8;
    let bg;
    if (st.plate) { // 底条：上下渐隐的半透明暗底，字幕的对比度按底条颜色算
      const top = L.subY - size * 1.6, bot = (st.en === false || !s.en ? L.subY + size * 0.9 : L.enY + 40);
      const g = ctx.createLinearGradient(0, top, 0, bot);
      g.addColorStop(0, 'rgba(8,8,12,0)'); g.addColorStop(0.3, 'rgba(8,8,12,0.62)'); g.addColorStop(0.7, 'rgba(8,8,12,0.62)'); g.addColorStop(1, 'rgba(8,8,12,0)');
      ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fillRect(0, top, W, bot - top); ctx.restore();
      bg = '#2a2a30';
    }
    richLine(s.zh, s.hl, L.subX, L.subY + rise, { size, fam: FONT.sans, wt: 500, color: fg, a, ...(hl !== COL.gold ? { hlColor: hl } : {}), ...(bg ? { bg } : {}) });
    if (st.en !== false && s.en) txt(s.en, L.subX, L.enY + rise, { size: L.enSize, fam: FONT.latin, wt: 500, color: enColor, align: 'center', a: a * 0.95, role: 'sub', group: 'sub', ...(bg ? { bg } : {}) });
  }
}

/* ───────── 每帧开头：清空质检登记、复位画布状态、铺背景 ───────── */
function beginFrame(bg = BG) {
  REG = { texts: [], shapes: [], yields: [] };
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.shadowBlur = 0;
  if (bg) ctx.drawImage(bg, 0, 0);
  for (const f of FRAME_BEGIN) f();
}

/* ───────── 收尾：暗角、胶片颗粒、片头片尾淡入淡出、AI 标识 ───────── */
// o 可改写 vignette（是否压暗角）、grain（颗粒强度）、fade（淡入淡出的颜色）、fadeIn、fadeOut（秒）
function finishFrame(t, o = {}) {
  for (const f of FRAME_END) f(t);
  const p = { vignette: THEME.vignette, grain: THEME.grain, fade: THEME.fade, fadeIn: TL.embedded ? 0 : 0.8, fadeOut: TL.embedded ? 0 : 1.4, ...o };   // 嵌在统一片子里时不做片头片尾黑场
  if (p.vignette) ctx.drawImage(VIG, 0, 0);
  if (p.grain > 0) {
    const fi = Math.floor(t * TL.fps + 1e-6), r = rng(fi * 7919 + 13);
    ctx.save(); ctx.globalAlpha = p.grain; ctx.globalCompositeOperation = 'overlay';
    ctx.translate(-Math.floor(r() * 256), -Math.floor(r() * 256));
    ctx.fillStyle = ctx.createPattern(GRAIN[fi % 4], 'repeat'); ctx.fillRect(0, 0, W + 256, H + 256);
    ctx.restore();
  }
  const fade = Math.max(1 - sm(ramp(t, 0, p.fadeIn)), sm(ramp(t, TL.duration - p.fadeOut, TL.duration)));
  if (fade > 0) { ctx.save(); ctx.globalAlpha = fade; ctx.fillStyle = p.fade; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  if (AI_USED) aiLabel(t);
  if (TL.draft) draftMark();
}
// 质检没过、照样出的片子（make.mjs --force）：右上角一直标“未准出草稿”，免得被当成终稿发出去
function draftMark() {
  const s = '未准出草稿', size = 34, x = LAYOUT.safe.x1 - 10, y = LAYOUT.safe.y0 + size + 16;
  ctx.save(); ctx.font = `700 ${size}px ${FONT.sans}`; ctx.textAlign = 'right';
  const w = ctx.measureText(s).width;
  ctx.globalAlpha = 0.82; ctx.fillStyle = '#B3261E'; roundRect(x - w - 22, y - size - 10, w + 44, size + 26, 8); ctx.fill();
  ctx.globalAlpha = 1; ctx.fillStyle = '#FFFFFF'; ctx.fillText(s, x + 1, y);
  ctx.restore();
}
// 《人工智能生成合成内容标识办法》：起始画面显著位置标“AI 生成”，字高不低于画面短边的 5%，显示不少于 2 秒
function aiLabel(t) {
  const hold = TL.aiLabelHold ?? 4;
  const a = 1 - sm(ramp(t, hold - 0.5, hold));
  if (a <= 0.004) return;
  const size = Math.ceil(Math.min(W, H) * 0.062);   // 字号略大于 5%，保证字的实际高度过线
  const x = LAYOUT.safe.x0 + 8, y = LAYOUT.safe.y0 + size + 24;
  ctx.save(); ctx.globalAlpha = a * 0.72; ctx.fillStyle = '#000'; roundRect(x - 18, y - size - 14, advance('AI 生成', { size, wt: 600 }) + 36, size + 34, 10); ctx.fill(); ctx.restore();
  txt('AI 生成', x, y, { size, wt: 600, color: '#FFFFFF', a, role: 'ailabel', bg: '#000000' });
}

/* ───────── 对外接口：逐帧导出、质检、预览 ───────── */
// opts：assets 额外要等的 Promise；facts 计算类事实（质检逐条核对）；sources 画面上必须出现的数据来源（统计图表旁标的“数据：…”）
// facts 每条：{ say: '片中说法', calc: 算出来的值, shown: '画面/字幕上写的值', approx: 相对误差上限（可选） }
//          或 { say: '片中说法', check: true/false }（直接给出判断结果）
function exposeFilm(render, opts = {}) {
  if (Array.isArray(opts)) opts = { assets: opts };
  window.__ready = Promise.all([...READY, ...(opts.assets || [])]).then(() => true);
  window.__timeline = TL;
  window.__meta = () => ({
    size: [W, H], layout: LAYOUT, theme: THEME_NAME, qaBg: THEME.qaBg, images: IMAGES, ai: AI_USED,
    sources: opts.sources || [], facts: (opts.facts || []).map(f => ({ ...f, shown: f.shown === undefined ? undefined : String(f.shown) })),
  });
  window.__frame = (t, type = 'image/jpeg', q = 0.95) => { render(t); return cv.toDataURL(type, q); };
  window.__qa = t => { render(t); return REG; };
  // 拼板：每格一帧，格子下面写时刻和这句字幕的开头（labels），字要大到缩小看图时也认得出
  window.__contact = (times, cols = 4, tw = 480, labels = []) => {
    const th = Math.round((tw * H) / W), rows = Math.ceil(times.length / cols), cap = 46;
    const sheet = makeCanvas(cols * tw, rows * (th + cap)), g = sheet.getContext('2d');
    g.fillStyle = '#000'; g.fillRect(0, 0, sheet.width, sheet.height);
    times.forEach((t, i) => {
      render(t);
      const x = (i % cols) * tw, y = Math.floor(i / cols) * (th + cap);
      g.drawImage(cv, x, y, tw, th);
      g.fillStyle = '#fff'; g.font = `600 26px ${FONT.sans}`; g.fillText(`${t.toFixed(1)}s`, x + 8, y + th + 33);
      if (labels[i]) {
        const tx = x + 8 + g.measureText(`${t.toFixed(1)}s`).width + 12;
        g.fillStyle = '#bbb'; g.font = `400 24px ${FONT.sans}`;
        let s = labels[i];
        while (s.length > 1 && g.measureText(s).width > x + tw - 8 - tx) s = s.slice(0, -1);
        g.fillText(s === labels[i] ? s : s.slice(0, -1) + '…', tx, y + th + 33);
      }
    });
    return sheet.toDataURL('image/jpeg', 0.9);
  };
  window.__ready.then(() => {
    if (location.hash === '#play') { // 浏览器里实时预览（只为看效果，导出不走这里）
      const t0 = performance.now();
      const loop = () => { const t = (performance.now() - t0) / 1000; render(t % TL.duration); requestAnimationFrame(loop); };
      requestAnimationFrame(loop);
    } else {
      render(Number(new URLSearchParams(location.search).get('t') || 18));
    }
  });
}
