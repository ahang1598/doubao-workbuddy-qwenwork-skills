/* 器材 · 地理图表：climograph（气温曲线降水柱状图）。依赖 components.js 的 svgEl、textWidth。 */

// 气温曲线降水柱状图：12 个月的降水柱和气温折线，左纵轴气温（℃）、右纵轴降水量（mm），两轴共用一套横格线，最下一条格线是最低气温刻度和 0 mm。
// 照人教版选择性必修 1 图 3.21、图 4.12：降水柱天蓝、气温曲线和刻度品红，月份只标 1、4、7、10。
// (x, y) 是图框左上角。
// opts = { temp（12 个月气温 ℃）, prec（12 个月降水量 mm）, name（地点，写在图框下方；没有 type 时写在上方）, type（气候类型，写在图框上方）,
//          width（图框宽，默认 480）, height（图框高，默认 432）, cells（横格数，默认 6）,
//          tempRange（[最低, 最高] ℃）, precRange（[0, 最高] mm）：不给时按数据取整到 5、10、15、20 ℃ 和 25、50、100、150、200 mm 一格；给了但除不尽格数时，最高值放大到每格是整数,
//          hide（true 时气候类型换成空白框，判读题用）, month（1–12：这一月加荧光底，气温点放大）,
//          stations（几地并排比较：[{ name, type, temp, prec }]，用同一套纵轴；只在最左一张写气温刻度、最右一张写降水刻度）, gap（并排间距，默认 40）,
//          focus（并排时突出第几张，0 起；其余淡出） }
// 超出纵轴范围的降水柱顶在图框上；气温点和折线可以画到图框下方一格（同图 3.21 的东方站），上方和左右裁在图框外 12 处。返回 { box: [x0, y0, x1, y1], X(月) → 柱中心 x, T(℃) → y, P(mm) → y, at（有 month 时：这月气温点 [x, y]）}；
// 并排时另有 boxes（每张的图框）和 panels（每张的返回值）。
function climograph(parent, x, y, opts) {
  opts = opts || {};
  var list = opts.stations || [{ name: opts.name, type: opts.type, temp: opts.temp, prec: opts.prec }];
  var W = opts.width || 480, H = opts.height || 432, n = opts.cells || 6, gap = opts.gap == null ? 40 : opts.gap;
  var ranges = climoRanges(list, n, opts.tempRange, opts.precRange);
  var panels = list.map(function (st, i) {
    var g = svgEl(parent, 'g', {}, opts.focus != null && opts.focus !== i ? 'bd-dim' : null);
    return climoPanel(g, x + i * (W + gap), y, W, H, n, ranges, st, {
      left: i === 0, right: i === list.length - 1, hide: opts.hide, month: opts.month,
    });
  });
  if (!opts.stations) return panels[0];
  return { box: [x, y, x + list.length * (W + gap) - gap, y + H], boxes: panels.map(function (p) { return p.box; }), panels: panels };
}

// 纵轴范围：给了就用；没给时按全部地点的数据取整，横格数 n
function climoRanges(list, n, tr, pr) {
  var temps = [], precs = [0];
  list.forEach(function (st) {
    (st.temp || []).forEach(function (v) { if (isFinite(v) && v !== null) temps.push(+v); });
    (st.prec || []).forEach(function (v) { if (isFinite(v) && v !== null) precs.push(+v); });
  });
  if (!tr) {
    var hi = temps.length ? Math.max.apply(null, temps) : 30, lo = temps.length ? Math.min.apply(null, temps) : 0;
    // 最高气温不压在图框上：顶格取高于最高值的整格
    var up = function (s) { return (Math.floor(hi / s) + 1) * s; };
    var step = [5, 10, 15, 20].find(function (s) { return up(s) - n * s <= lo; }) || Math.ceil((hi - lo) / n / 10) * 10;
    var top = up(step);
    tr = [top - n * step, top];
  }
  if (!pr) {
    var pmax = Math.max.apply(null, precs);
    var ps = [25, 50, 100, 150, 200].find(function (s) { return s * n >= pmax; }) || Math.ceil(pmax / n / 100) * 100;
    pr = [0, ps * n];
  }
  return { t: climoSnap(tr, n), p: climoSnap(pr, n) };
}
// 给定的范围按格数取整：每格取 1、2、2.5、5 乘 10 的幂里不小于（最高 − 最低）/ 格数的最小值，最低值不变、最高值随之放大，
// 刻度不出现小数（[0, 100] 分 6 格 → [0, 120]，每格 20）
function climoSnap(rg, n) {
  var lo = +rg[0], st = (+rg[1] - lo) / n;
  if (!(st > 0) || Math.abs(st - Math.round(st)) < 1e-9) return [lo, +rg[1]];
  var e = Math.pow(10, Math.floor(Math.log10(st))), nice = [1, 2, 2.5, 5, 10].map(function (k) { return k * e; }).filter(function (v) { return v >= st - 1e-9 && Math.abs(v - Math.round(v)) < 1e-9; })[0] || Math.ceil(st);
  return [lo, lo + nice * n];
}

function climoNum(v) { v = +(+v).toFixed(1); return v < 0 ? '−' + (-v) : String(v); }

function climoPanel(g, x, y, W, H, n, R, st, o) {
  var cw = W / 12, tl = R.t[0], th = R.t[1], pl = R.p[0], ph = R.p[1];
  var X = function (m) { return x + (m - 0.5) * cw; };
  var T = function (v) { return y + H - (v - tl) / (th - tl) * H; };
  var P = function (v) { return y + H - (v - pl) / (ph - pl) * H; };
  svgEl(g, 'rect', { x: x, y: y, width: W, height: H }, 'bd-ge-frame');
  if (o.month >= 1 && o.month <= 12) svgEl(g, 'rect', { x: x + (o.month - 1) * cw, y: y, width: cw, height: H }, 'bd-ge-focus');
  for (var k = 1; k < n; k++) svgEl(g, 'line', { x1: x, y1: y + k * H / n, x2: x + W, y2: y + k * H / n }, 'bd-ge-gridline');
  var clip = 'bd-ge-clip-' + (climoPanel.n = (climoPanel.n || 0) + 1);
  svgEl(svgEl(svgEl(g, 'defs', {}), 'clipPath', { id: clip }), 'rect', { x: x - 12, y: y - 12, width: W + 24, height: H + 12 + H / n });
  var inner = svgEl(g, 'g', { 'clip-path': 'url(#' + clip + ')' });
  var prec = st.prec || [], temp = st.temp || [], bw = cw * 0.72;
  for (var m = 1; m <= 12; m++) {
    var pv = prec[m - 1];
    if (pv == null || !isFinite(pv) || pv <= pl) continue;
    var top = Math.max(y, P(pv));   // 超出纵轴的降水柱顶在图框上
    svgEl(inner, 'rect', { x: X(m) - bw / 2, y: top, width: bw, height: y + H - top }, 'bd-ge-rain');
  }
  var pts = [];
  for (m = 1; m <= 12; m++) { var tv = temp[m - 1]; if (tv != null && isFinite(tv)) pts.push([X(m), T(+tv), m]); }
  if (pts.length > 1) svgEl(inner, 'polyline', { points: pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, 'bd-ge-temp');
  var at = null;
  pts.forEach(function (p) {
    var big = p[2] === o.month;
    if (big) at = [p[0], p[1]];
    svgEl(inner, 'circle', { cx: p[0], cy: p[1], r: big ? 11 : 6 }, 'bd-dot-ge-temp');
  });
  svgEl(g, 'rect', { x: x, y: y, width: W, height: H, style: 'fill: none' }, 'bd-ge-frame');
  // 纵轴刻度：气温在左、降水在右；两侧名称在图框上方
  for (k = 0; k <= n; k++) {
    var gy = y + H - k * H / n;
    if (o.left) svgEl(g, 'text', { x: x - 12, y: gy + 10, 'text-anchor': 'end' }, 'bd-label bd-tick bd-ge-temp-text', climoNum(tl + k * (th - tl) / n));
    if (o.right) svgEl(g, 'text', { x: x + W + 12, y: gy + 10, 'text-anchor': 'start' }, 'bd-label bd-tick bd-ge-rain-text', climoNum(pl + k * (ph - pl) / n));
  }
  if (o.left) svgEl(g, 'text', { x: x, y: y - 18, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-ge-temp-text', '气温/℃');
  if (o.right) svgEl(g, 'text', { x: x + W, y: y - 18, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-ge-rain-text', '降水量/mm');
  // 月份：1、4、7、10；图框宽时「月份」写在 10 月右边，窄时写在下一行
  [1, 4, 7, 10].forEach(function (mm) {
    svgEl(g, 'line', { x1: X(mm), y1: y + H, x2: X(mm), y2: y + H + 10 }, 'bd-ge-gridline');
    svgEl(g, 'text', { x: X(mm), y: y + H + 40, 'text-anchor': 'middle' }, 'bd-label bd-tick', String(mm));
  });
  var wide = W >= 400, below = y + H + 40;
  if (wide) svgEl(g, 'text', { x: x + W, y: below, 'text-anchor': 'end' }, 'bd-label bd-tick', '月份');
  else { below += 36; svgEl(g, 'text', { x: x + W / 2, y: below, 'text-anchor': 'middle' }, 'bd-label bd-tick', '月份'); }
  var title = st.type || st.name, foot = st.type ? st.name : null, ty = y - 66;
  if (title) {
    if (o.hide && st.type) svgEl(g, 'rect', { x: x + W / 2 - 112, y: ty - 36, width: 224, height: 48, rx: 8 }, 'bd-ge-blank');
    else svgEl(g, 'text', { x: x + W / 2, y: ty, 'text-anchor': 'middle' }, 'bd-label', title);
  }
  if (foot) svgEl(g, 'text', { x: x + W / 2, y: below + 48, 'text-anchor': 'middle' }, 'bd-label', foot);
  var ret = { box: [x, y, x + W, y + H], X: X, T: T, P: P };
  if (at) ret.at = at;
  return ret;
}
