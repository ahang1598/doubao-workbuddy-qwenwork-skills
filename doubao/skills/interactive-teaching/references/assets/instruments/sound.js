/* 器材 · 声现象：tuningFork（音叉、共鸣箱、橡皮锤、悬挂的乒乓球），waveform（示波器方格屏上的声音波形）。
 * 依赖 components.js 的 svgEl，art.js 的 art()、artDefs()、shine()。约定见 instruments.md。 */

// 音叉（人教版八上图 2.2-2、2.2-3）：钢制 U 形叉，柄插在共鸣箱顶的木座上。正面看，两根叉股竖直向上。
// (x, y) 带共鸣箱时是箱底中点（箱宽 360，音叉顶在 y − 482）；不带时是叉柄下端（音叉高 296）。
// opts = { box（共鸣箱，默认 true）, freq（频率，如 256，写在箱顶右侧的小铭牌上）, amplitude（振幅 0…1，0 不振动）, t（0…1 振动相位，页面按时间循环给）,
//          ball（乒乓球摆角，度：0 是细线竖直、球刚好贴着左叉股，越大弹得越开，负值按 0；不写不画球）, hammer（在右叉股旁画橡皮锤，表示敲击） }。
// 振动时两根叉股同时向外或向内弯，叉尖偏离最多 10 × amplitude；每个叉尖上方画一支焦点色的短弧形双箭头表示来回振动，振幅越大箭头越长。
// 乒乓球挂在 pivot 正下方，细线长 220；页面在 pivot 放铁架台的铁夹（ironStand 的 clamp 落在这一点）。
// 返回 { base: 叉柄下端, tips: { left, right }: 两个叉尖（当前相位）, ball: 球心, pivot: 细线上端, contact: 球贴叉股的点 }。没画的不返回。
function tuningFork(parent, x, y, opts) {
  opts = opts || {};
  artDefs(parent);
  var box = opts.box !== false, base = [x, y], out = {};
  if (box) {
    var b = art(parent, 'tuning-fork-box', x, y);
    base = b.anchors.socket;
    if (opts.freq) {   // 铭牌：箱顶面右侧的一小块铜牌
      var pl = b.anchors.plate;
      svgEl(parent, 'path', { d: 'M ' + (pl[0] - 44) + ' ' + (pl[1] - 14) + ' H ' + (pl[0] + 42) + ' L ' + (pl[0] + 46) + ' ' + (pl[1] + 14) + ' H ' + (pl[0] - 42) + ' Z' }, 'bd-pm-plate');
      svgEl(parent, 'text', { x: pl[0] + 1, y: pl[1] + 9, 'text-anchor': 'middle' }, 'bd-pm-plate-text', opts.freq + ' Hz');
    }
  }
  var A = Math.max(0, Math.min(1, +opts.amplitude || 0)), d = A * 10 * Math.sin(2 * Math.PI * (+opts.t || 0));
  var bx = base[0], cy = base[1] - 96, Lp = 200;
  svgEl(parent, 'path', { d: forkOutline(bx, base[1], cy, Lp, d) }, 'bd-steel');
  if (A > 0) [-1, 1].forEach(function (k) { soundSwing(parent, bx + k * (26 + d), cy - Lp - 18, 12 + 14 * A); });
  shine(parent, 'M ' + (bx - 27) + ' ' + (cy - 16) + ' L ' + (bx - 27 - d * 0.8) + ' ' + (cy - Lp + 20), 3);
  out.base = base;
  out.tips = { left: [bx - 26 - d, cy - Lp], right: [bx + 26 + d, cy - Lp] };
  if (opts.ball != null) {
    var R = 22, Ls = 220, cyb = cy - 0.72 * Lp, cxb = bx - 32 - R - d * 0.52, a = Math.max(0, +opts.ball || 0) * Math.PI / 180;
    var pivot = [cxb, cyb - Ls], c = [pivot[0] - Ls * Math.sin(a), pivot[1] + Ls * Math.cos(a)];
    svgEl(parent, 'path', { d: 'M ' + pivot[0] + ' ' + pivot[1] + ' L ' + c[0].toFixed(1) + ' ' + (c[1] - R).toFixed(1) }, 'bd-pm-thread');
    svgEl(parent, 'circle', { cx: c[0], cy: c[1], r: R }, 'bd-pm-ball');
    svgEl(parent, 'circle', { cx: c[0] - 8, cy: c[1] - 8, r: 5, fill: '#FFFFFF', 'fill-opacity': 0.7 });
    out.ball = c; out.pivot = pivot; out.contact = [cxb + R, cyb];
  }
  if (opts.hammer) art(parent, 'rubber-hammer', bx + 34 + d * 0.7, cy - 0.6 * Lp);
  return out;
}

// 内部：振动的短弧形双箭头，(cx, cy) 是弧的中点，半宽 w，弧向上拱 5，两端各一个箭头。
function soundSwing(g, cx, cy, w) {
  svgEl(g, 'path', { d: 'M ' + (cx - w) + ' ' + (cy + 3) + ' Q ' + cx + ' ' + (cy - 7) + ' ' + (cx + w) + ' ' + (cy + 3) }, 'bd-pm-swing');
  [-1, 1].forEach(function (k) {
    var ex = cx + k * w, ey = cy + 3, ux = k * 0.9, uy = 0.44, L = 11, W = 6;
    svgEl(g, 'path', { d: 'M ' + (ex + ux * 4).toFixed(1) + ' ' + (ey + uy * 4).toFixed(1) + ' L ' + (ex - ux * L - uy * W).toFixed(1) + ' ' + (ey - uy * L + ux * W).toFixed(1) +
      ' L ' + (ex - ux * L + uy * W).toFixed(1) + ' ' + (ey - uy * L - ux * W).toFixed(1) + ' Z' }, 'bd-pm-swing-head');
  });
}

// 内部：音叉的轮廓。叉柄宽 12、长 64，U 形弯外半径 32、内半径 20（叉股宽 12、两股间隙 40），弯的圆心在 (cx, cy)，叉股从圆心高度再向上 Lp。
// dt 是叉尖向外偏离的量（负值向内），叉股按悬臂梁弯曲：离根部 s（0…1）处偏 dt × s²。
function forkOutline(cx, by, cy, Lp, dt) {
  var P = [], i, n = 12, yb = cy + Math.sqrt(32 * 32 - 36);
  function arc(r, a0, a1) { for (var k = 0; k <= n; k++) { var a = (a0 + (a1 - a0) * k / n) * Math.PI / 180; P.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); } }
  function edge(x0, s0, s1, sgn) { for (var k = 0; k <= n; k++) { var s = s0 + (s1 - s0) * k / n; P.push([cx + x0 + sgn * dt * s * s, cy - s * Lp]); } }
  P.push([cx - 6, by], [cx - 6, yb]);
  arc(32, 100.8, 180);
  edge(-32, 0, 1, -1);
  edge(-20, 1, 0, -1);
  arc(20, 180, 0);
  edge(20, 0, 1, 1);
  edge(32, 1, 0, 1);
  arc(32, 0, 79.2);
  P.push([cx + 6, yb], [cx + 6, by]);
  var d = '';
  for (i = 0; i < P.length; i++) d += (i ? ' L ' : 'M ') + P[i][0].toFixed(1) + ' ' + P[i][1].toFixed(1);
  return d + ' Z';
}

// 声音波形（人教版八上图 2.2-4、2.4-1）：示波器方格屏，横向 10 格、纵向 8 格，网格全是细虚线（中线也一样），外框细实线；波形用焦点色。(x, y) 是屏幕左上角。
// opts = { kind（'fork' 音叉的正弦波，默认；'piano' 钢琴；'flute' 长笛；'noise' 噪声）, periods（屏宽内的周期数，表示音调：越多频率越高，默认 4.3，同教材）,
//          amp（振幅，占半屏高的比例 0…1，表示响度，默认 0.8）, cell（每格边长，默认 40，屏幕 400 × 320）, t（0…1 波形向左平移的相位）,
//          label（屏幕下方的名称，如 '甲  音叉'）, cls（曲线颜色类，默认 'bd-observe'） }。
// 同一组比较图用同样的 periods 表示音调相同、同样的 amp 表示响度相同；钢琴、长笛的波形和音叉疏密相同、形状不同，表示音色不同。
// 噪声按固定的随机种子生成，没有周期，每次画出来一样：每格 7 根竖的尖刺，高低不一，包络平稳，amp 0.9 时尖刺最高约屏高的 ±30%。
// 返回 { box: [x0, y0, x1, y1], mid: 中线纵坐标, period: 一个周期的宽度（噪声没有） }。
function waveform(parent, x, y, opts) {
  opts = opts || {};
  var c = opts.cell || 40, W = 10 * c, H = 8 * c, mid = y + H / 2, kind = opts.kind || 'fork';
  var amp = Math.max(0, Math.min(1, opts.amp == null ? 0.8 : +opts.amp)), per = +opts.periods || 4.3, T = W / per, t = +opts.t || 0;
  svgEl(parent, 'rect', { x: x, y: y, width: W, height: H }, 'bd-pm-screen');
  var grid = '';
  for (var i = 1; i < 10; i++) grid += ' M ' + (x + i * c) + ' ' + y + ' V ' + (y + H);
  for (var j = 1; j < 8; j++) grid += ' M ' + x + ' ' + (y + j * c) + ' H ' + (x + W);
  svgEl(parent, 'path', { d: grid }, 'bd-pm-grid');
  var f = soundShape(kind), d = '';
  for (var k = 0, N = kind === 'noise' ? 140 : W; k <= N; k++) {
    var px = x + k * W / N, v = kind === 'noise' ? soundNoise(k + Math.round(t * N)) : f(2 * Math.PI * ((k * W / N) / T + t));
    d += (k ? ' L ' : 'M ') + px.toFixed(1) + ' ' + (mid - v * amp * H / 2).toFixed(1);
  }
  svgEl(parent, 'path', { d: d }, 'bd-main ' + (opts.cls || 'bd-observe') + (kind === 'noise' ? ' bd-pm-noise' : ''));   // 噪声的尖刺很密，线细一些
  svgEl(parent, 'rect', { x: x, y: y, width: W, height: H }, 'bd-pm-screen-frame');
  if (opts.label) svgEl(parent, 'text', { x: x + W / 2, y: y + H + 48, 'text-anchor': 'middle' }, 'bd-label', opts.label);
  var r = { box: [x, y, x + W, y + H], mid: mid };
  if (kind !== 'noise') r.period = T;
  return r;
}

// 内部：一个周期的波形 v(φ)，取值在 −1…1。钢琴和长笛是前 6 个谐波之和，[振幅, 相位] 按教材图 2.2-4 的曲线做傅里叶分解得到：
// 钢琴每个周期一个又高又尖的峰，其余时间在低处带几个小起伏；长笛一个高峰、一个深谷，中间夹一个较低的峰。
var SOUND_HARMONICS = {
  piano: [[0.564, 1.97], [0.476, 1.19], [0.301, 1.12], [0.122, 1.01], [0.061, 0.44], [0.066, 2.87]],
  flute: [[0.575, 2.39], [0.593, 1.41], [0.068, 0.59], [0.037, 0.84], [0.042, -1.05], [0.045, -1.65]],
};
function soundShape(kind) {
  var h = SOUND_HARMONICS[kind];
  if (!h) return Math.sin;
  function raw(p) { var s = 0; h.forEach(function (q, n) { s += q[0] * Math.sin((n + 1) * p + q[1]); }); return s; }
  var lo = Infinity, hi = -Infinity;
  for (var i = 0; i < 360; i++) { var v = raw(i * Math.PI / 180); lo = Math.min(lo, v); hi = Math.max(hi, v); }
  return function (p) { return 2 * (raw(p) - lo) / (hi - lo) - 1; };
}

// 内部：噪声的第 k 个采样，−0.65…0.65。整数哈希当随机数（同一个 k 总是同一个值），相邻采样一上一下，画出来是示波器上一根根竖的尖刺；
// 每根的高低随机（最高的 0.65，最低约它的 1/3），包络平稳，不忽大忽小。
function soundNoise(k) {
  function hash(n) { var h = Math.imul(n ^ 0x9E3779B9, 0x85EBCA6B); h ^= h >>> 13; h = Math.imul(h, 0xC2B2AE35); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
  return (k % 2 ? 1 : -1) * 0.65 * (0.35 + 0.65 * hash(k));
}
