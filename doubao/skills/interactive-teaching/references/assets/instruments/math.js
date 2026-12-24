/* 器材 · 数学：作图工具 protractor（量角器）、setSquare（三角板）、compass（圆规）；坐标系 axes、plot、mark；
 * rng（带种子的随机数）；微积分 secant、riemann、area；长方体展开图 boxNet。
 * 依赖 components.js 的 svgEl，art.js 的 art()、shine()。约定见 instruments.md。 */

// 量角器：半圆，分度值 1°，每 10° 标数字，内外两圈数字方向相反（外圈从右往左 0→180，内圈从左往右）。
// (x, y) 是中心点，量角时对准角的顶点。opts = { radius（默认 380）, angle（整体旋转角，度，逆时针为正，默认 0） }。
// 半径小于 380 时 10° 之间放不下两圈 28 px 的数字。返回 { center, at(deg, r)：从 0° 刻度线逆时针 deg 度、距中心 r 的点 }。
function protractor(parent, x, y, opts) {
  var R = opts.radius || 380, rot = (opts.angle || 0) * Math.PI / 180;
  function at(deg, r) { var a = -deg * Math.PI / 180 - rot; return [x + r * Math.cos(a), y + r * Math.sin(a)]; }
  var p0 = at(0, R), p1 = at(180, R), b0 = at(0, R + 16), b1 = at(180, R + 16), dn = at(270, 40);
  var q0 = [p0[0] + dn[0] - x, p0[1] + dn[1] - y], q1 = [p1[0] + dn[0] - x, p1[1] + dn[1] - y];   // 0° 线下方的直边
  // 透明塑料板，中间半圆镂空（半径 R − 150，下沿在 0° 线上方 30，留出中心标记）
  var Ri = R - 150, th = Math.asin(30 / Ri) * 180 / Math.PI;
  svgEl(parent, 'path', { d: 'M ' + p0 + ' A ' + R + ' ' + R + ' 0 0 0 ' + p1 + ' L ' + q1 + ' L ' + q0 + ' Z' +
    ' M ' + at(th, Ri) + ' A ' + Ri + ' ' + Ri + ' 0 0 0 ' + at(180 - th, Ri) + ' Z', 'fill-rule': 'evenodd' }, 'bd-plastic');
  shine(parent, 'M ' + at(124, Ri + 16) + ' A ' + (Ri + 16) + ' ' + (Ri + 16) + ' 0 0 0 ' + at(150, Ri + 16), 6);   // 高光在内圈数字和镂空之间
  for (var d = 0; d <= 180; d++) {
    var len = d % 10 === 0 ? 30 : d % 5 === 0 ? 20 : 12, p = at(d, R), q = at(d, R - len);
    svgEl(parent, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-scale' + (d % 10 === 0 ? ' bd-scale-major' : ''));
    if (d % 10 === 0) {
      [[R - 52, d], [R - 100, 180 - d]].forEach(function (row) {
        var t = at(d, row[0]), up = d === 0 || d === 180 ? at(90, 24) : [x, y];   // 数字正立，后排好认；0 和 180 抬到 0° 线上方
        svgEl(parent, 'text', { x: t[0] + up[0] - x, y: t[1] + up[1] - y, 'text-anchor': 'middle', 'dominant-baseline': 'central' }, 'bd-label bd-tick', String(row[1]));
      });
    }
  }
  var c1 = at(90, 24), c2 = at(270, 0);
  svgEl(parent, 'line', { x1: c1[0], y1: c1[1], x2: c2[0], y2: c2[1] }, 'bd-scale bd-scale-major');
  svgEl(parent, 'line', { x1: b0[0], y1: b0[1], x2: b1[0], y2: b1[1] }, 'bd-scale');
  svgEl(parent, 'circle', { cx: x, cy: y, r: 6 }, 'bd-dot-subject');
  return { center: [x, y], at: at };
}

// 三角板：opts.type 为 '30'（30°、60°、90°）或 '45'（45°、45°、90°），opts.size 是一条直角边长（30° 板指较长直角边，默认 480），
// opts.angle 整体旋转（度，逆时针为正），opts.unit 给出时沿较长直角边画厘米刻度（每厘米像素，分度值 1 mm）。
// (x, y) 是直角顶点，默认两条直角边向右、向上。返回 { right, a（横边端点）, b（竖边端点） }。
function setSquare(parent, x, y, opts) {
  var L = opts.size || 480, H = opts.type === '45' ? L : L / Math.sqrt(3), rot = (opts.angle || 0) * Math.PI / 180;
  function pt(u, v) { return [x + u * Math.cos(rot) + v * Math.sin(rot), y - u * Math.sin(rot) + v * Math.cos(rot)]; }
  var a = pt(L, 0), b = pt(0, -H);
  // 透明塑料板，中间镂空（教材的三角尺都有）：以内心为中心把外三角形缩小，内外边距 72；小板边距取内切圆半径的一半，
  // 带刻度时边距不缩，免得镂空压到刻度和数字（小板带刻度就不镂空）
  var ri = (L + H - Math.hypot(L, H)) / 2, s = (ri - (opts.unit ? 72 : Math.min(72, ri / 2))) / ri, d = 'M ' + [x, y] + ' L ' + a + ' L ' + b + ' Z';
  if (s > 0.15) {
    var inner = [[0, 0], [L, 0], [0, -H]].map(function (v) { return pt(ri + s * (v[0] - ri), -ri + s * (v[1] + ri)); });
    d += ' M ' + inner[0] + ' L ' + inner[1] + ' L ' + inner[2] + ' Z';
  }
  svgEl(parent, 'path', { d: d, 'fill-rule': 'evenodd' }, 'bd-plastic');
  // 高光：外法线最朝左上的那条边，向里收 16，取中间一段
  var vs = [[x, y], a, b], c = pt(ri, -ri), best = -2, sh;
  for (var k = 0; k < 3; k++) {
    var p0 = vs[k], p1 = vs[(k + 1) % 3], mx = (p0[0] + p1[0]) / 2 - c[0], my = (p0[1] + p1[1]) / 2 - c[1], el = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
    var nx = (p1[1] - p0[1]) / el, ny = -(p1[0] - p0[0]) / el;
    if (nx * mx + ny * my < 0) { nx = -nx; ny = -ny; }   // 指向板外
    if (-(nx + ny) > best) {
      best = -(nx + ny);
      sh = [0.3, 0.62].map(function (t) { return [p0[0] + (p1[0] - p0[0]) * t - nx * 16, p0[1] + (p1[1] - p0[1]) * t - ny * 16]; });
    }
  }
  shine(parent, 'M ' + sh[0] + ' L ' + sh[1], 6);
  if (opts.unit) {
    var u0 = 32;   // 零刻度离直角顶点 32，数字不压竖边
    for (var i = 0; u0 + i * opts.unit / 10 <= L - 8; i++) {
      var u = u0 + i * opts.unit / 10, len = i % 10 === 0 ? 28 : i % 5 === 0 ? 20 : 12, p = pt(u, 0), q = pt(u, -len);
      if (len > H * (1 - u / L) - 10) break;   // 刻度线离斜边不到 10 就停，不穿出板边
      svgEl(parent, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-scale' + (i % 10 === 0 ? ' bd-scale-major' : ''));
      if (i % 10 === 0 && H * (1 - u / L) > 80) {   // 斜边离数字足够远才标
        var t = pt(u, -48); svgEl(parent, 'text', { x: t[0], y: t[1] + 10, 'text-anchor': 'middle' }, 'bd-label bd-tick', String(i / 10)); }
    }
  }
  return { right: [x, y], a: a, b: b };
}

// 圆规：针尖在 (x, y)，两脚张开到 opts.radius（作图半径），opts.angle 是笔尖相对针尖的方向（度，0 指向右，逆时针为正），
// opts.height 是铰链离纸面的高度（默认 260）。返回 { pencil：笔尖坐标, hinge }，页面拖笔尖画弧。
function compass(parent, x, y, opts) {
  var r = opts.radius, a = (opts.angle || 0) * Math.PI / 180, h = opts.height || 260;
  var px = x + r * Math.cos(a), py = y - r * Math.sin(a), mx = (x + px) / 2, my = (y + py) / 2;
  var hx = mx - h * Math.sin(a), hy = my - h * Math.cos(a);   // 铰链在两脚中垂线上，朝纸面外（画面上方）
  mathLeg(parent, hx, hy, x, y, false);    // 针脚
  mathLeg(parent, hx, hy, px, py, true);   // 笔脚
  var head = svgEl(parent, 'g', { transform: 'translate(' + hx + ',' + hy + ') rotate(' + (-a * 180 / Math.PI) + ')' });
  art(head, 'compass-head', 0, 0);   // 铰链圆盘和滚花手柄，手柄沿两脚中垂线朝外
  svgEl(parent, 'circle', { cx: px, cy: py, r: 6 }, 'bd-dot-observe');   // 笔尖，画弧从这里开始
  return { pencil: [px, py], hinge: [hx, hy] };
}

// 圆规的一只脚：从铰链 (hx, hy) 到脚尖 (tx, ty)。在本地坐标里画，x 轴沿脚的方向，脚尖在 (n, 0)；
// scale(1, -1) 让金属渐变的亮面朝画面左上。针脚：金属脚、夹头、钢针；笔脚：金属脚、铁夹、木铅笔、削尖的笔头、铅芯。
function mathLeg(parent, hx, hy, tx, ty, pencil) {
  var n = Math.hypot(tx - hx, ty - hy), e = n - (pencil ? 96 : 34);
  var g = svgEl(parent, 'g', { transform: 'translate(' + hx + ',' + hy + ') rotate(' + Math.atan2(ty - hy, tx - hx) * 180 / Math.PI + ') scale(1,-1)' });
  svgEl(g, 'path', { d: 'M 0 -8 L ' + e + ' -4.5 V 4.5 L 0 8 Z' }, 'bd-steel');
  if (!pencil) {
    svgEl(g, 'path', { d: 'M ' + (n - 30) + ' 0 H ' + n }, 'bd-ink');
    svgEl(g, 'rect', { x: n - 40, y: -6, width: 12, height: 12, rx: 2 }, 'bd-iron bd-thin');
    return;
  }
  svgEl(g, 'rect', { x: n - 86, y: -7, width: 58, height: 14 }, 'bd-wood bd-thin');
  svgEl(g, 'path', { d: 'M ' + (n - 30) + ' -7 L ' + (n - 10) + ' -2.6 V 2.6 L ' + (n - 30) + ' 7 Z' }, 'bd-ceramic bd-thin');
  svgEl(g, 'path', { d: 'M ' + (n - 10) + ' -2.6 L ' + n + ' 0 L ' + (n - 10) + ' 2.6 Z', style: 'fill: var(--grip); stroke: var(--grip); stroke-width: 1.5px; stroke-linejoin: round' });
  svgEl(g, 'rect', { x: n - 102, y: -10, width: 18, height: 20, rx: 3 }, 'bd-iron bd-thin');
}

/* ---------- 坐标系与函数图像：axes、plot、mark ----------
 * 位置来自页面的 fit()，所以签名是 (parent, L, …)，不是器材的 (parent, x, y, opts)。
 * axes() 返回的坐标系 A 带着刻度框和已画曲线，后面的 plot()、mark() 传 A 就能互相避让。
 * 思路借自 Mafs（自动刻度、按 π 标刻度）、function-plot（采样断开）、manim（到两轴的虚线、割线、黎曼和），代码是重写的。 */

// 不依赖 DOM 的 fit()：把模型范围 bounds 放进 box（[left, top, width, height] 或 fit() 返回的 area），四周留 pad（默认 96）。
// 返回和 fit() 同样的 { unit, X, Y, view, area }。opts.stretch：横纵轴各自缩放，撑满整个区域（n–频率、U–I 这类两轴单位不同的数据图），
// 页面写 L = fitBox(fit(svg, bounds).area, bounds, { stretch: true })；此时 unit 是横轴的。
function fitBox(box, bounds, opts) {
  opts = opts || {};
  var pad = opts.pad == null ? 96 : opts.pad;
  var a = box.length ? { x: box[0], y: box[1], w: box[2], h: box[3] } : box;
  var ux = Math.max(1e-6, (a.w - 2 * pad) / (bounds[2] - bounds[0])), uy = Math.max(1e-6, (a.h - 2 * pad) / (bounds[3] - bounds[1]));
  if (!opts.stretch) ux = uy = Math.min(ux, uy);
  var cx = (bounds[0] + bounds[2]) / 2, cy = (bounds[1] + bounds[3]) / 2, mx = a.x + a.w / 2, my = a.y + a.h / 2;
  var hx = (a.w / 2 - pad) / ux, hy = (a.h / 2 - pad) / uy;
  return { unit: ux, X: function (x) { return mx + (x - cx) * ux; }, Y: function (y) { return my - (y - cy) * uy; }, view: [cx - hx, cy - hy, cx + hx, cy + hy], area: a, W: a.w, H: a.h };
}

// 坐标系：网格、两轴带箭头、轴名斜体在箭头旁、原点标 O、刻度数字（L4）。
// opts：x、y（模型范围，默认 L.view），step（数或 [横, 纵]，不给时自动在 1、2、5 × 10ⁿ 里取最小的、相邻数字空得开的步长），
// grid（默认 true，步长 2、5 时网格加密到 1），names（默认 ['x', 'y']），labels: 'pi'（横轴按 π 标）。
// 0 不在范围内时，轴画在最近的边上。返回坐标系 A：L 的全部字段，加 x、y（范围）、step、ticks [{ v, axis, box, el }]、boxes（文字和轴占的框）、curves。
function axes(parent, L, opts) {
  opts = opts || {};
  var X = L.X, Y = L.Y, ux = Math.abs(X(1) - X(0)), uy = Math.abs(Y(1) - Y(0)), v = L.view, A = {};
  for (var k in L) A[k] = L[k];
  var xr = opts.x || [v[0], v[2]], yr = opts.y || [v[1], v[3]], pi = opts.labels === 'pi';
  var ox = Math.max(xr[0], Math.min(xr[1], 0)), oy = Math.max(yr[0], Math.min(yr[1], 0));
  var st = opts.step == null ? [] : [].concat(opts.step);
  var sx = st[0] || axisStep(xr, ux, pi, true), sy = st[1] || st[0] || axisStep(yr, uy, false, false);
  A.x = xr; A.y = yr; A.step = [sx, sy]; A.ticks = []; A.boxes = []; A.curves = [];
  // 网格：步长 2、5 时加密到 1 格（间距不小于 32）。横线只画到最外两条竖线为止、竖线只画到最外两条横线为止，网格四边整齐，不留短头
  if (opts.grid !== false) {
    var lines = [[sx, xr, ux], [sy, yr, uy]].map(function (g) {
      var s = g[0], m = Math.round(s / Math.pow(10, Math.floor(Math.log10(s)) + 1e-9) * 10) / 10, sub = pi ? 1 : m === 2 ? 2 : m === 5 ? 5 : 1;
      if (g[2] * s / sub < 32) sub = 1;
      var gs = s / sub, out = [];
      for (var i = Math.ceil(g[1][0] / gs - 1e-9); i * gs <= g[1][1] + 1e-9; i++) out.push(i * gs);
      return out;
    });
    var gx = lines[0], gy = lines[1];
    if (gx.length && gy.length) {
      gx.forEach(function (c) { svgEl(parent, 'line', { x1: X(c), y1: Y(gy[0]), x2: X(c), y2: Y(gy[gy.length - 1]) }, 'bd-grid'); });
      gy.forEach(function (c) { svgEl(parent, 'line', { x1: X(gx[0]), y1: Y(c), x2: X(gx[gx.length - 1]), y2: Y(c) }, 'bd-grid'); });
      A.clip = [gx[0], gy[0], gx[gx.length - 1], gy[gy.length - 1]];   // plot() 把曲线裁在网格以内，不伸出网格边线
    }
  }
  // 两轴：超出范围 40 画箭头
  var ay = Y(oy), ax = X(ox), tipX = X(xr[1]) + 40, tipY = Y(yr[1]) - 40;
  svgEl(parent, 'line', { x1: X(xr[0]), y1: ay, x2: tipX - 14, y2: ay }, 'bd-aux bd-guide');
  svgEl(parent, 'line', { x1: ax, y1: Y(yr[0]), x2: ax, y2: tipY + 14 }, 'bd-aux bd-guide');
  svgEl(parent, 'path', { d: 'M' + tipX + ',' + ay + ' l-24,-11 v22 Z' }, 'bd-dot-guide');
  svgEl(parent, 'path', { d: 'M' + ax + ',' + tipY + ' l-11,24 h22 Z' }, 'bd-dot-guide');
  A.boxes.push([X(xr[0]), ay - 6, tipX, ay + 6], [ax - 6, tipY, ax + 6, Y(yr[0])]);
  A.axisAt = [ax, ay];
  // 文字放一组：之后 plot()、mark() 把它挪到上面，页面在中间画的辅助线（对称轴等）不压刻度数字
  var tg = A.tickLayer = svgEl(parent, 'g', {}), names = opts.names || ['x', 'y'];
  var nx = axisName(tg, tipX, ay + 48, names[0], { 'text-anchor': 'end' });
  var ny = axisName(tg, ax + 24, tipY + 14, names[1], {});
  var nbx = textBox(nx, 'end'), nby = textBox(ny, 'start');
  nbx.name = nby.name = true;   // placeLabel() 让别的文字离轴名远一些，不和轴名读成一串
  A.boxes.push(nbx, nby);
  // 原点 O 默认在左下；曲线经过时 ticksAvoid() 在四个角里另选一处
  if (ox === 0 && oy === 0) {
    var o = svgEl(tg, 'text', { x: ax - 12, y: ay + 36, 'text-anchor': 'end', 'font-style': 'italic' }, 'bd-label bd-tick', 'O');
    A.origin = { el: o, box: textBox(o, 'end', 28), pos: [[ax - 12, ay + 36, 'end'], [ax + 12, ay + 36, 'start'], [ax - 12, ay - 14, 'end'], [ax + 12, ay - 14, 'start']] };
    A.boxes.push(A.origin.box);
  }
  // 刻度数字：与轴名、轴线相交的不标
  [[sx, xr, ox, true], [sy, yr, oy, false]].forEach(function (g) {
    var s = g[0];
    for (var i = Math.ceil(g[1][0] / s - 1e-9); i * s <= g[1][1] + 1e-9; i++) {
      var c = i * s;
      if (Math.abs(c - g[2]) < s / 1e3) continue;
      var t = g[3] ? svgEl(tg, 'text', { x: X(c), y: ay + 40, 'text-anchor': 'middle' }, 'bd-label bd-tick', axisLabel(c, s, pi && g[3]))
        : svgEl(tg, 'text', { x: ax - 14, y: Y(c) + 10, 'text-anchor': 'end' }, 'bd-label bd-tick', axisLabel(c, s, false));
      var b = textBox(t, g[3] ? 'middle' : 'end', 28);
      if (boxHit(b, g[3] ? nbx : nby) || (A.origin && boxHit(b, [A.origin.box[0] - 8, A.origin.box[1], A.origin.box[2] + 8, A.origin.box[3]])) || (g[3] && (b[0] < ax + 8 && b[2] > ax - 8)) || (!g[3] && b[1] < ay + 8 && b[3] > ay - 8)) { t.remove(); continue; }
      b.tick = true;
      // pos：数字的两处位置，[0] 横轴下方 / 纵轴左边，[1] 横轴上方 / 纵轴右边
      A.ticks.push({ v: c, axis: g[3] ? 'x' : 'y', box: b, el: t, pos: g[3] ? [[X(c), ay + 40, 'middle'], [X(c), ay - 20, 'middle']] : [[ax - 14, Y(c) + 10, 'end'], [ax + 20, Y(c) + 10, 'start']] });
      A.boxes.push(b);
      // 刻度短线：横轴上朝上、纵轴上朝右，长 8（教材画法）
      svgEl(parent, 'line', g[3] ? { x1: X(c), y1: ay - 8, x2: X(c), y2: ay } : { x1: ax, y1: Y(c), x2: ax + 8, y2: Y(c) }, 'bd-aux bd-guide');
    }
  });
  return A;
}
// 轴名：「/」后面是单位，正体，如 'U/V'
function axisName(parent, x, y, name, attrs) {
  var i = name.indexOf('/'), t = svgMath(parent, x, y, i < 0 ? name : name.slice(0, i), 'bd-label', attrs);
  if (i >= 0) svgEl(t, 'tspan', {}, 'bd-math', name.slice(i));
  return t;
}
function ticksUp(L) { var g = L.tickLayer; if (g && g.parentNode) g.parentNode.appendChild(g); }
// 曲线压住的刻度数字挪到轴的另一侧，免得数字的白边把曲线切出缺口。同一条半轴（如横轴负半轴）的数字一起挪，统一在轴的同一侧；
// 两侧都压线的那几个不标。原点 O 在四个角里选一处不压线的，都压线就不标。每画一条曲线重新判断一次。
function ticksAvoid(L) {
  if (!L.ticks || !L.axisAt) return;
  function hit(b) {
    return L.curves.some(function (pts) { return pts.some(function (q) { return q[0] > b[0] - 4 && q[0] < b[2] + 4 && q[1] > b[1] - 4 && q[1] < b[3] + 4; }); });
  }
  function put(t, k) {
    var q = t.pos[k];
    t.el.setAttribute('x', q[0]); t.el.setAttribute('y', q[1]); t.el.setAttribute('text-anchor', q[2]);
    var b = textBox(t.el, q[2], 28);
    for (var i = 0; i < 4; i++) t.box[i] = b[i];
  }
  function avoid(group) {
    var mine = group.map(function (t) { return t.box; }), best = null;
    function bad(t) { return hit(t.box) || L.boxes.some(function (o) { return !o.off && mine.indexOf(o) < 0 && boxHit(o, t.box); }); }
    for (var k = 0; k < group[0].pos.length; k++) {
      group.forEach(function (t) { put(t, k); });
      var n = group.filter(bad).length;
      if (!best || n < best.n) best = { k: k, n: n };
      if (!n) break;
    }
    group.forEach(function (t) {
      put(t, best.k);
      var off = t.gone || bad(t);
      t.el.setAttribute('visibility', off ? 'hidden' : 'visible');
      t.box.off = off;
    });
  }
  var groups = {};
  L.ticks.forEach(function (t) { if (!t.gone) (groups[t.axis + (t.v < 0 ? '-' : '+')] = groups[t.axis + (t.v < 0 ? '-' : '+')] || []).push(t); });
  for (var k in groups) avoid(groups[k]);
  if (L.origin) avoid([L.origin]);
}
function axisStep(r, u, pi, horiz) {
  var cands = [];
  if (pi) cands = [1 / 6, 1 / 4, 1 / 3, 1 / 2, 1, 2, 4].map(function (k) { return k * Math.PI; });
  else for (var e = -3; e <= 6; e++) [1, 2, 5].forEach(function (m) { cands.push(m * Math.pow(10, e)); });
  for (var i = 0; i < cands.length; i++) {
    var s = cands[i], need = 28 + 24;   // 纵轴：数字高 28，上下空 24
    if (horiz) {
      var w = Math.max(axisLabel(Math.round(r[0] / s) * s, s, pi).length, axisLabel(Math.round(r[1] / s) * s, s, pi).length);
      need = w * 15 + 24;   // 横轴：数字宽（L4 约 15 一个字符）+ 24
    }
    if (u * s >= need) return s;
  }
  return cands[cands.length - 1];
}
function axisLabel(v, s, pi) {
  if (pi) {
    var den;
    for (den = 1; den <= 6 && Math.abs(Math.round(v / Math.PI * den) - v / Math.PI * den) > 1e-6; den++);
    var n = Math.round(v / Math.PI * den), g = gcd(Math.abs(n), den);
    n /= g; den /= g;
    return (n < 0 ? '−' : '') + (Math.abs(n) === 1 ? '' : Math.abs(n)) + 'π' + (den > 1 ? '/' + den : '');
  }
  var d = s < 1 ? Math.ceil(-Math.log10(s) - 1e-9) : 0;
  return String(+v.toFixed(d)).replace('-', '−');
}
function gcd(a, b) { return b ? gcd(b, a % b) : a; }
// 文字框 [左, 上, 右, 下]（viewBox 坐标）；h 是字号
function textBox(t, anchor, h) {
  h = h || 32;
  var x = +t.getAttribute('x'), y = +t.getAttribute('y'), w = textWidth(t, String(t.textContent).length * h * 0.5);
  var l = anchor === 'end' ? x - w : anchor === 'middle' ? x - w / 2 : x;
  return [l, y - h * 0.8, l + w, y + h * 0.25];
}
function boxHit(a, b) { return a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; }
function boxArea(a, b) { return Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1])); }

// 图上公式：字母斜体，数字、运算符正体（Times），汉字照常；^2 上标（L4 字号），- 换成 −。cls 默认 'bd-label'。
function svgMath(parent, x, y, src, cls, attrs) {
  var a = { x: x, y: y };
  for (var k in attrs) a[k] = attrs[k];
  var t = svgEl(parent, 'text', a, cls || 'bd-label'), s = String(src), i = 0, up = false;
  function put(text, c, dy) {
    var e = svgEl(t, 'tspan', dy ? { dy: dy } : {}, c, text);
    return e;
  }
  while (i < s.length) {
    var c = s[i], m = TEX_FUNCS.exec(s.slice(i)), dy = up ? 12 : 0;
    if (c === '^') {
      var j = s[i + 1] === '{' ? s.indexOf('}', i) : i + 1, sup = s[i + 1] === '{' ? s.slice(i + 2, j) : s[i + 1];
      put(sup.replace(/-/g, '−'), 'bd-math', -12 + (up ? 12 : 0)).style.fontSize = 'var(--size-l4)';   // 上标用 L4，不小于全班可读的下限
      up = true; i = j + 1; continue;
    }
    up = false;
    if (m && !/[A-Za-z]/.test(s[i + m[1].length] || '')) { put(m[1], 'bd-math', dy); i += m[1].length; continue; }
    if (/[A-Za-z]/.test(c)) put(c, 'bd-var', dy);
    else if (/[一-鿿]/.test(c)) { var r = /^[一-鿿]+/.exec(s.slice(i))[0]; put(r, null, dy); i += r.length; continue; }
    else put(c === '-' ? '−' : c, 'bd-math', dy);
    i++;
  }
  return t;
}

// 在点 p（viewBox 坐标）旁放文字，从 order 列出的方位里选一处：不压曲线、不压也不贴着 A.boxes 里的文字和轴，和轴名左右隔开 96，不出图框；
// 紧挨着的都不行时，同样的方位再往外挪 28、56 试。刻度数字可以让位：压住的少的一处优先，选定后压住的刻度数字不标。方位：ne 右上、nw 左上、se 右下、sw 左下、n、s、e、w。
// 几个候选点时 p 写成点的数组、order 写成各点方位的数组。key 给色名时文字前加同色短线（标明是哪条线）。
// strict 为真时，哪一处都压曲线就不标（返回的 el、box 为 null）。返回 { el, box }。
function placeLabel(parent, A, p, src, order, gap, key, strict) {
  var g = svgEl(parent, 'g', {}), t = svgMath(g, 0, 0, src, 'bd-label'), w = textWidth(t, String(src).length * 18), kw = key ? 48 : 0;
  var W = w + kw, H = 40, best = null, n = 0;
  var area = A.area ? [A.area.x, A.area.y, A.area.x + A.area.w, A.area.y + A.area.h] : null;
  var tries = [];
  [0, 28, 56].forEach(function (more) {
    if (typeof p[0] === 'number') order.forEach(function (o) { tries.push([p, o, gap + more]); });
    else p.forEach(function (q, i) { order[i].forEach(function (o) { tries.push([q, o, gap + more]); }); });
  });
  tries.forEach(function (tr) {
    var q = tr[0], o = tr[1], gp = tr[2];
    var l = /e/.test(o) ? q[0] + gp : /w/.test(o) ? q[0] - gp - W : q[0] - W / 2;
    var tp = /n/.test(o) ? q[1] - gp - H : /s/.test(o) ? q[1] + gp : q[1] - H / 2;
    var b = [l, tp, l + W, tp + H], m = [l - 6, tp - 6, l + W + 6, tp + H + 6], curve = 0, near = 0, ticks = 0;
    (A.boxes || []).forEach(function (o2) {
      if (o2.off) return;
      if (o2.tick) ticks += boxArea(m, o2);
      else if (boxHit(o2.name ? [l - 96, tp - 6, l + W + 96, tp + H + 6] : m, o2)) near++;
    });
    (A.curves || []).forEach(function (pts) { pts.forEach(function (q2) { if (q2[0] > m[0] && q2[0] < m[2] && q2[1] > m[1] && q2[1] < m[3]) curve++; }); });
    var score = (curve + near) * 1e6 + (area ? W * H - boxArea(b, area) : 0) * 1e3 + ticks * 20 + (gp - gap) * 1e3 + n++;   // 同分时按先后
    if (!best || score < best.score) best = { score: score, box: b, curve: curve };
  });
  if (strict && best.curve) { g.remove(); return { el: null, box: null }; }
  var b = best.box;
  (A.ticks || []).forEach(function (tk) {
    if (!tk.box.off && boxHit(tk.box, b)) { tk.gone = true; tk.box.off = true; tk.el.setAttribute('visibility', 'hidden'); }
  });
  if (key) svgEl(g, 'line', { x1: b[0] + 4, y1: b[1] + 20, x2: b[0] + 36, y2: b[1] + 20 }, 'bd-key-' + key);
  t.setAttribute('x', b[0] + kw);
  t.setAttribute('y', b[1] + 31);
  if (A.boxes) A.boxes.push(b);
  return { el: g, box: b };
}

// 函数图像：f(x) 按屏幕每 2 设计像素取样。值不是有限数、超出纵轴范围、跳变（渐近线、分段函数）处断开，边界处插入交点，所以图形不会越出坐标框。
// 数据点：f 写成 { rows, x, y }，rows 是数组或对象数组，x、y 是列名（默认 0、1），与数据表共用同一组 rows。
// opts：color（色名，默认 'observe'），focus（默认 true，线宽用焦点档），dash，cls（追加的类，如 'bd-dim'），domain [a, b]，ends ['closed' | 'open', …]（定义域端点实心 / 空心），
// label（标在可见部分右端，前面带同色短线），trail（留痕：保留最近 k 条与当前差得开的旧曲线，淡出；同页几条留痕曲线用 id 区分），
// 数据点另有 dots（默认 true）、join（连成折线）、fit：'origin'（过原点的直线）/ 'line'（最小二乘直线）。
// 返回 { segments（viewBox 坐标的各段折线）, at(x)，数据点另有 fit: { k, b } }。
var PLOT_TRAILS = {};
function plot(parent, L, f, opts) {
  opts = opts || {};
  var color = opts.color || 'observe', cls = 'bd-main bd-' + color + (opts.focus === false ? '' : ' bd-focus') + (opts.dash ? ' bd-dash' : '') + (opts.cls ? ' ' + opts.cls : '');
  var xr = L.x || [L.view[0], L.view[2]], yr = L.y || [L.view[1], L.view[3]], lo = Math.min(yr[0], yr[1]), hi = Math.max(yr[0], yr[1]);
  if (L.clip) { xr = [L.clip[0], L.clip[2]]; lo = L.clip[1]; hi = L.clip[3]; }   // 有网格时曲线只画到网格边线
  var toScreen = function (seg) { return seg.map(function (q) { return [L.X(q[0]), L.Y(q[1])]; }); };
  if (typeof f !== 'function') return plotRows(parent, L, f, opts, cls, color, lo, hi, toScreen);
  var d = opts.domain || [-Infinity, Infinity], x0 = Math.max(xr[0], d[0]), x1 = Math.min(xr[1], d[1]);
  var segs = x1 > x0 ? plotSample(f, x0, x1, lo, hi, 2 / Math.abs(L.X(1) - L.X(0)), Math.abs(L.Y(1) - L.Y(0))) : [];
  if (opts.trail) plotTrail(parent, L, segs, opts, color, toScreen);
  var out = segs.map(toScreen);
  out.forEach(function (s) { svgEl(parent, 'path', { d: 'M' + s.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') }, cls); });
  (opts.ends || []).forEach(function (e, i) {
    var x = d[i], y = f(x);
    if (!e || !isFinite(y) || x < xr[0] || x > xr[1] || y < lo || y > hi) return;
    svgEl(parent, 'circle', { cx: L.X(x), cy: L.Y(y), r: 10, style: e === 'open' ? 'fill: var(--surface)' : null }, e === 'open' ? 'bd-aux bd-' + color : 'bd-dot-' + color);
  });
  if (L.curves) L.curves.push([].concat.apply([], out));
  ticksUp(L);
  ticksAvoid(L);
  // 名称写在曲线末端旁的空白处：先试最后一段的右端、第一段的左端，再试其余各段的两端。不放在端点正左、正右，
  // 免得色样短线接在曲线末端上，读成曲线拐成了横线
  if (opts.label && out.length) {
    var ends = [], dirs = [];
    out.slice().reverse().forEach(function (sg, i) {
      ends.push(sg[sg.length - 1], sg[0]);
      dirs.push(['se', 'ne', 'sw', 'nw', 's', 'n'], ['sw', 'nw', 'se', 'ne', 's', 'n']);
      if (!i && out.length > 1) { ends.push(out[0][0]); dirs.push(['sw', 'nw', 'se', 'ne', 's', 'n']); }
    });
    placeLabel(parent, L, ends, opts.label, dirs, 16, color);
  }
  return { segments: out, at: function (x) { return f(x); } };
}
function plotSample(f, x0, x1, lo, hi, dx, unit) {
  var segs = [], cur = null, n = Math.max(1, Math.ceil((x1 - x0) / dx)), tol = (hi - lo) * 1e-4, prev = null;
  function val(x) { var y = f(x); return typeof y === 'number' && isFinite(y) ? y : NaN; }
  function ok(y) { return y === y && y >= lo && y <= hi; }
  // 在好点 a 和坏点 b 之间二分，返回最靠近 b 的好点
  function edge(a, b) {
    for (var k = 0; k < 48; k++) { var m = (a + b) / 2; if (ok(val(m))) a = m; else b = m; }
    var y = val(a);
    return [a, Math.abs(y - hi) < tol ? hi : Math.abs(y - lo) < tol ? lo : y];
  }
  // 两个好点之间跳变：一直二分，差值不随区间缩小就是断点；返回断点两侧的点
  function jump(a, fa, b, fb) {
    if (Math.abs(fb - fa) * unit <= 6) return null;
    for (var k = 0; k < 60; k++) {
      var m = (a + b) / 2, fm = val(m);
      if (!ok(fm)) return [edge(a, m), edge(b, m)];
      if (Math.abs(fm - fa) > Math.abs(fb - fm)) { b = m; fb = fm; } else { a = m; fa = fm; }
      if (Math.abs(fb - fa) < tol) return null;
    }
    return [[a, fa], [b, fb]];
  }
  for (var i = 0; i <= n; i++) {
    var x = x0 + (x1 - x0) * i / n, y = val(x), good = ok(y);
    if (prev && good && prev.good) {
      var J = jump(prev.x, prev.y, x, y);
      if (J) { cur.push(J[0]); cur = [J[1]]; segs.push(cur); }
    } else if (prev && good && !prev.good) { cur = [edge(x, prev.x)]; segs.push(cur); }
    else if (prev && !good && prev.good) { cur.push(edge(prev.x, x)); cur = null; }
    if (good) { if (!cur) { cur = []; segs.push(cur); } cur.push([x, y]); }
    prev = { x: x, y: y, good: good };
  }
  return segs.filter(function (s) { return s.length > 1; });
}
// 留痕：快照存模型坐标；与当前曲线最远处差 24 设计像素以上才算新的一条。重置时清空。
function plotTrail(parent, L, segs, opts, color, toScreen) {
  var id = opts.id || 'plot', T = PLOT_TRAILS[id];
  if (!T) {
    T = PLOT_TRAILS[id] = { snaps: [] };
    if (typeof onReset === 'function') onReset(function () { T.snaps = []; });
  }
  var flat = [].concat.apply([], segs);
  function far(snap) {
    if (!flat.length || !snap.length) return flat.length !== snap.length;
    for (var i = 0; i < flat.length; i += 8) {
      var x = flat[i][0], y = flat[i][1], j = 0;
      while (j < snap.length - 1 && snap[j + 1][0] < x) j++;
      var q = snap[j], r = snap[Math.min(j + 1, snap.length - 1)];
      if (x < snap[0][0] - 1e-9 || x > snap[snap.length - 1][0] + 1e-9) return true;
      var sy = r[0] === q[0] ? q[1] : q[1] + (r[1] - q[1]) * (x - q[0]) / (r[0] - q[0]);
      if (Math.abs(sy - y) * Math.abs(L.Y(1) - L.Y(0)) > 24) return true;
    }
    return false;
  }
  T.snaps.forEach(function (s) {
    if (!far(s.flat)) return;
    s.segs.map(toScreen).forEach(function (q) { svgEl(parent, 'path', { d: 'M' + q.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join('L') }, 'bd-aux bd-' + color + ' bd-dim'); });
  });
  if (!T.snaps.length || far(T.snaps[T.snaps.length - 1].flat)) {
    T.snaps.push({ segs: segs, flat: flat });
    if (T.snaps.length > opts.trail + 1) T.snaps.shift();
  }
}
function plotRows(parent, L, spec, opts, cls, color, lo, hi, toScreen) {
  var rows = Array.isArray(spec) ? spec : spec.rows || [], kx = spec.x == null ? 0 : spec.x, ky = spec.y == null ? 1 : spec.y;
  var xr = L.x || [L.view[0], L.view[2]];
  if (L.clip) { xr = [L.clip[0], L.clip[2]]; lo = L.clip[1]; hi = L.clip[3]; }
  var pts = rows.map(function (r) { return [Number(r[kx]), Number(r[ky])]; });
  var inside = function (q) { return isFinite(q[0]) && isFinite(q[1]) && q[0] >= xr[0] && q[0] <= xr[1] && q[1] >= lo && q[1] <= hi; };
  var fitted = null, segs = [], cur = null;
  if (opts.fit) {
    var data = pts.filter(function (q) { return isFinite(q[0]) && isFinite(q[1]); }), sx = 0, sy = 0, sxx = 0, sxy = 0, n = data.length;
    data.forEach(function (q) { sx += q[0]; sy += q[1]; sxx += q[0] * q[0]; sxy += q[0] * q[1]; });
    if (opts.fit === 'origin' && sxx > 0) fitted = { k: sxy / sxx, b: 0 };
    if (opts.fit === 'line' && n > 1 && n * sxx - sx * sx > 1e-12) { var k = (n * sxy - sx * sy) / (n * sxx - sx * sx); fitted = { k: k, b: (sy - k * sx) / n }; }
    if (fitted) plot(parent, L, function (x) { return fitted.k * x + fitted.b; }, { color: color, focus: false, label: opts.label });
  }
  if (opts.join) {
    pts.forEach(function (q) { if (inside(q)) { if (!cur) { cur = []; segs.push(cur); } cur.push(q); } else cur = null; });
    segs = segs.filter(function (s) { return s.length > 1; });
  }
  var out = segs.map(toScreen);
  out.forEach(function (s) { svgEl(parent, 'path', { d: 'M' + s.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') }, cls); });
  if (opts.dots !== false) pts.forEach(function (q) { if (inside(q)) svgEl(parent, 'circle', { cx: L.X(q[0]), cy: L.Y(q[1]), r: 10 }, 'bd-dot-' + color); });
  if (L.curves) L.curves.push([].concat.apply([], out).concat(pts.filter(inside).map(function (q) { return [L.X(q[0]), L.Y(q[1])]; })));
  var shown = pts.filter(inside);
  if (opts.label && !fitted && shown.length) { ticksUp(L); var e = shown[shown.length - 1]; placeLabel(parent, L, [L.X(e[0]), L.Y(e[1])], opts.label, ['ne', 'se', 'e', 'nw', 'sw', 'w'], 16, color); }   // 有拟合线时标在线上
  var sorted = pts.filter(function (q) { return isFinite(q[0]) && isFinite(q[1]); }).sort(function (a, b) { return a[0] - b[0]; });
  return {
    segments: out, fit: fitted,
    at: function (x) {
      for (var i = 0; i + 1 < sorted.length; i++) if (x >= sorted[i][0] && x <= sorted[i + 1][0]) { var a = sorted[i], b = sorted[i + 1]; return b[0] === a[0] ? a[1] : a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); }
      return sorted.length === 1 && x === sorted[0][0] ? sorted[0][1] : NaN;
    },
  };
}

// 关键点：实心点 bd-dot-*，opts.drop 画到两轴的虚线，坐标标签在右上、左上、右下、左下里选不压刻度、轴、曲线和别的标签的一处。
// p = [x, y] 由页面 model() 用公式算出（顶点 −b/2a、求根公式），不要数值搜索。点在坐标范围外时什么也不画，返回 null（页面在读数里说明）。
// opts：color（默认 'observe'），open（空心点），drop，name（标签前缀，如 '顶点 '），label（自定标签；false 不标），digits（默认 2），prefer（方位顺序，默认 ['ne', 'nw', 'se', 'sw']）。
// 同一点只标一次，先标的为准。返回 { at: [x, y]（viewBox 坐标）, box（标签框） }。先 plot 再 mark，标签才能避开曲线。
function mark(parent, L, p, opts) {
  opts = opts || {};
  var color = opts.color || 'observe', xr = L.x || [L.view[0], L.view[2]], yr = L.y || [L.view[1], L.view[3]];
  var x = p[0], y = p[1], e = 1e-9;
  if (!isFinite(x) || !isFinite(y) || x < xr[0] - e || x > xr[1] + e || y < Math.min(yr[0], yr[1]) - e || y > Math.max(yr[0], yr[1]) + e) return null;
  var sx = L.X(x), sy = L.Y(y), seen = (L.marked || []).filter(function (r) { return Math.abs(r.at[0] - sx) + Math.abs(r.at[1] - sy) < 2; })[0];
  if (seen) return seen;   // 同一点只标一次，先标的为准（顶点和截距重合时只留「顶点」）
  ticksUp(L);
  if (opts.drop) {
    var ox = L.X(Math.max(xr[0], Math.min(xr[1], 0))), oy = L.Y(Math.max(yr[0], Math.min(yr[1], 0)));
    if (Math.abs(oy - sy) > 1) svgEl(parent, 'line', { x1: sx, y1: sy, x2: sx, y2: oy }, 'bd-aux bd-guide bd-dash');
    if (Math.abs(ox - sx) > 1) svgEl(parent, 'line', { x1: sx, y1: sy, x2: ox, y2: sy }, 'bd-aux bd-guide bd-dash');
    if (L.boxes) L.boxes.push([sx - 3, Math.min(sy, oy), sx + 3, Math.max(sy, oy)], [Math.min(sx, ox), sy - 3, Math.max(sx, ox), sy + 3]);
  }
  svgEl(parent, 'circle', { cx: sx, cy: sy, r: 10, style: opts.open ? 'fill: var(--surface)' : null }, opts.open ? 'bd-aux bd-' + color : 'bd-dot-' + color);
  // 点压住的刻度数字不标；点在轴上时，这条轴上同一个数也不标，坐标标签里已经写了
  var onX = L.axisAt && Math.abs(sy - L.axisAt[1]) < 1, onY = L.axisAt && Math.abs(sx - L.axisAt[0]) < 1;
  (L.ticks || []).forEach(function (t) {
    var same = (t.axis === 'x' && onX && Math.abs(t.v - x) < 1e-9) || (t.axis === 'y' && onY && Math.abs(t.v - y) < 1e-9);
    if (same || boxHit(t.box, [sx - 14, sy - 14, sx + 14, sy + 14])) { t.gone = true; t.box.off = true; t.el.setAttribute('visibility', 'hidden'); }
  });
  var box = null;
  if (opts.label !== false) {
    var text = opts.label != null ? opts.label : (opts.name || '') + '(' + markNum(x, opts.digits) + ', ' + markNum(y, opts.digits) + ')';
    box = placeLabel(parent, L, [sx, sy], text, opts.prefer || ['ne', 'nw', 'se', 'sw', 'e', 'w', 'n', 's'], 14, null, true).box;   // 哪一处都压曲线就不标
  } else if (L.boxes) L.boxes.push([sx - 12, sy - 12, sx + 12, sy + 12]);
  var res = { at: [sx, sy], box: box };
  if (L.boxes) (L.marked = L.marked || []).push(res);
  return res;
}
function markNum(v, digits) {
  var d = digits == null ? 2 : digits;
  return Math.abs(v - Math.round(v)) < 1e-9 ? fmt(v, 0) : String(+v.toFixed(d)).replace('-', '−');
}

// 带种子的随机数（mulberry32）：rng(seed) 返回 () → [0, 1)。同一种子每次得到同一串数，重置后可复现；「换一批」才换种子。
function rng(seed) {
  var a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    var t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ---------- 微积分小件：secant、riemann、area（照 manim 坐标系同名函数的输出） ---------- */
// 割线：过 (x, f(x)) 和 (x + dx, f(x + dx))，画满坐标框；dx = 0 时是切线。opts.color 默认 'compare'，opts.legs（默认 true）画 Δx、Δy 两条直角边。
// 返回 { slope, p, q }（p、q 是模型坐标）。
function secant(parent, L, f, x, dx, opts) {
  opts = opts || {};
  var color = opts.color || 'compare', y = f(x), h = 1e-5;
  var k = dx ? (f(x + dx) - y) / dx : (f(x + h) - f(x - h)) / (2 * h);
  if (!isFinite(k) || !isFinite(y)) return { slope: NaN, p: [x, y], q: [x + dx, NaN] };
  plot(parent, L, function (t) { return y + k * (t - x); }, { color: color, focus: false });
  var q = [x + dx, y + k * dx];
  if (dx && opts.legs !== false) {
    svgEl(parent, 'path', { d: 'M' + L.X(x) + ',' + L.Y(y) + 'H' + L.X(q[0]) + 'V' + L.Y(q[1]) }, 'bd-aux bd-guide bd-dash');
    if (L.boxes) L.boxes.push([Math.min(L.X(x), L.X(q[0])), L.Y(y) - 3, Math.max(L.X(x), L.X(q[0])), L.Y(y) + 3]);
    placeLabel(parent, L, [(L.X(x) + L.X(q[0])) / 2, L.Y(y)], 'Δx', ['s', 'n'], 10);
    placeLabel(parent, L, [L.X(q[0]), (L.Y(y) + L.Y(q[1])) / 2], 'Δy', ['e', 'w'], 12);
  }
  mark(parent, L, [x, y], { color: color, label: false });
  if (dx) mark(parent, L, q, { color: color, label: false });
  return { slope: k, p: [x, y], q: q };
}
// 黎曼和：[a, b] 分成 n 个矩形，rule 取 'left'（默认）、'right'、'mid'；矩形高度夹在纵轴范围内。opts.color 默认 'subject'。返回 { sum, width }。
function riemann(parent, L, f, range, n, opts) {
  opts = opts || {};
  var a = range[0], w = (range[1] - a) / n, sum = 0, yr = L.y || [L.view[1], L.view[3]];
  var lo = Math.min(yr[0], yr[1]), hi = Math.max(yr[0], yr[1]), off = opts.rule === 'right' ? 1 : opts.rule === 'mid' ? 0.5 : 0;
  var base = Math.max(lo, Math.min(hi, 0));
  for (var i = 0; i < n; i++) {
    var y = f(a + (i + off) * w);
    if (!isFinite(y)) continue;
    sum += y * w;
    var top = Math.max(lo, Math.min(hi, y)), x0 = L.X(a + i * w), x1 = L.X(a + (i + 1) * w);
    svgEl(parent, 'rect', { x: Math.min(x0, x1), y: Math.min(L.Y(top), L.Y(base)), width: Math.abs(x1 - x0), height: Math.abs(L.Y(top) - L.Y(base)), style: 'stroke-width: 2px' }, 'bd-fill-' + (opts.color || 'subject'));
  }
  return { sum: sum, width: w };
}
// 曲线与横轴在 [a, b] 间围成的区域，填充色 opts.color（默认 'observe'），先画面积再 plot 曲线。返回 { value }（辛普森法，有正负）。
function area(parent, L, f, range, opts) {
  opts = opts || {};
  var a = range[0], b = range[1], yr = L.y || [L.view[1], L.view[3]], lo = Math.min(yr[0], yr[1]), hi = Math.max(yr[0], yr[1]);
  var base = Math.max(lo, Math.min(hi, 0)), n = Math.max(2, Math.ceil(Math.abs(L.X(b) - L.X(a)) / 2)), pts = [[L.X(a), L.Y(base)]], sum = 0;
  for (var i = 0; i <= n; i++) {
    var x = a + (b - a) * i / n, y = f(x);
    if (!isFinite(y)) y = 0;
    pts.push([L.X(x), L.Y(Math.max(lo, Math.min(hi, y)))]);
  }
  pts.push([L.X(b), L.Y(base)]);
  var m = 200, hs = (b - a) / m;
  for (var j = 0; j <= m; j++) { var v = f(a + j * hs); if (isFinite(v)) sum += v * (j === 0 || j === m ? 1 : j % 2 ? 4 : 2); }
  svgEl(parent, 'path', { d: 'M' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') + 'Z', style: 'stroke: none' }, 'bd-fill-' + (opts.color || 'observe'));
  return { value: sum * hs / 3 };
}

// 函数小图：(x, y) 是图框左上角，opts 全是 JSON，函数写成 x 的表达式字符串（可用 Math 的函数，如 'sin(x)'）。图鉴用它把
// axes → area / riemann → plot → secant → mark 整条流程画一遍；页面里画在器材旁的小图也可以用。
// opts：w、h（默认 960 × 640），range [x0, y0, x1, y1]，pad（默认 72），stretch（两轴各自缩放），axes（axes 的 opts），curves [{ f 或 rows, …plot opts }]，
// area { f, range }，riemann { f, range, n, rule }，secant { f, x, dx }，marks [{ at: [x, y], …mark opts }]。返回 { origin, marks }。
function graph(parent, x, y, opts) {
  var fn = function (s) { return typeof s === 'function' ? s : new Function('x', 'with (Math) { return (' + s + '); }'); };
  var L = fitBox([x, y, opts.w || 960, opts.h || 640], opts.range || [-5, -4, 5, 4], { pad: opts.pad == null ? 72 : opts.pad, stretch: opts.stretch });
  var r = opts.range || [-5, -4, 5, 4], ao = {};
  for (var k in opts.axes || {}) ao[k] = opts.axes[k];
  if (!ao.x) ao.x = [r[0], r[2]];   // 坐标轴只画 range 给的范围，图框里多出的地方留白
  if (!ao.y) ao.y = [r[1], r[3]];
  var A = axes(parent, L, ao);
  if (opts.area) area(parent, A, fn(opts.area.f), opts.area.range, opts.area);
  if (opts.riemann) riemann(parent, A, fn(opts.riemann.f), opts.riemann.range, opts.riemann.n, opts.riemann);
  (opts.curves || []).forEach(function (c) { plot(parent, A, c.f != null ? fn(c.f) : c, c); });
  if (opts.secant) secant(parent, A, fn(opts.secant.f), opts.secant.x, opts.secant.dx, opts.secant);
  var marks = (opts.marks || []).map(function (m) { var r = mark(parent, A, m.at, m); return r ? r.at : [x, y]; });
  return { origin: [A.X(0), A.Y(0)], marks: marks };
}

/* ---------- 长方体展开图：boxNetModel、boxNet ----------
 * 6 个面、12 条棱，每条棱连两个面。剪开一些棱后能展开成一片，当且仅当没剪的棱正好 5 条、并把 6 个面连成一片（生成树）。
 * 展开时从下面出发沿没剪的棱广度优先，每个面绕它和父面的公共棱转 t × 90°（同 GeoGebra Net 的进度数）。 */
var NET_FACES = ['下', '上', '前', '后', '左', '右'];
var NET_EDGES = ['下前', '下后', '下左', '下右', '上前', '上后', '上左', '上右', '前左', '前右', '后左', '后右'];
// 纯模型：cut 是剪开的棱名数组。返回 { cut, uncut, pieces（连成几片）, ok, reason, parent（面 → [父面, 棱名]）, order（展开顺序，不含下面） }。
function boxNetModel(cut) {
  var cs = {}, root = {};
  (cut || []).forEach(function (e) { cs[e] = true; });
  NET_FACES.forEach(function (f) { root[f] = f; });
  function find(f) { return root[f] === f ? f : (root[f] = find(root[f])); }
  var kept = NET_EDGES.filter(function (e) { return !cs[e]; });
  kept.forEach(function (e) { root[find(e[0])] = find(e[1]); });
  var pieces = NET_FACES.filter(function (f) { return find(f) === f; }).length, ok = pieces === 1 && kept.length === 5;
  var reason = ok ? '' : pieces > 1 ? '散成 ' + pieces + ' 片' : '没剪开的棱有 ' + kept.length + ' 条，多于 5 条，展不平';
  var parent = {}, order = [], queue = ['下'], seen = { '下': true };
  while (queue.length) {
    var f = queue.shift();
    kept.forEach(function (e) {
      var g = e[0] === f ? e[1] : e[1] === f ? e[0] : null;
      if (g && !seen[g]) { seen[g] = true; parent[g] = [f, e]; order.push(g); queue.push(g); }
    });
  }
  return { cut: NET_EDGES.length - kept.length, uncut: kept.length, pieces: pieces, ok: ok, reason: reason, parent: parent, order: order };
}

// 长方体展开图（立体，平行投影）：(x, y) 是下面中心的投影位置。
// opts：size [长, 宽, 高]（模型单位），unit（每单位像素，默认 80）或 radius（整张图不超出的半径，像素，给了就不用 unit），cut（剪开的棱名数组），t（0 是长方体，1 是完全展开），
// sequential（true 时一个面一个面展开，t 平分给 5 个面：子面先于父面，单独的侧面先放平，带着别的面的最后，已经展开的面不会被立着的面挡住），
// yaw、pitch（视角，弧度，默认 −0.8、1.0：从右前上方看，看不见的顶点落在上面的中间，三条虚线在面内交汇；
// 长方体和半展开、全展开时都没有侧对视线、只剩一条线的面），focus（高亮的面名），names（默认 true，标面名）。
// 不能展成一片时（ok 为 false）保持长方体，只标出剪开的棱，页面用 reason 写 bd-alert。看不见的棱画虚线，剪开的棱用焦点色。
// 棱的点击区带 data-edge="棱名"，页面在 svg 上监听 click 切换剪开。面名直接写在投影位置上，不贴在面上，不会镜像反字。
// 面按朝向分三级明暗：朝上的浅，朝前的中，朝侧面的深，前后层次靠明暗分开。
// 返回 { ok, pieces, cut, uncut, reason, overlap（展平后有面重叠）, order（sequential 时各面展开的先后）, faces: { 面名: 投影中心 }, edges: { 棱名: 投影中点 } }。
function boxNet(parent, x, y, opts) {
  var sz = opts.size || [4, 3, 2], l = sz[0] / 2, w = sz[1] / 2, h = sz[2], u = opts.unit || 80, reach = 0;
  var M = boxNetModel(opts.cut), cut = {};
  (opts.cut || []).forEach(function (e) { cut[e] = true; });
  // 面的静止位置：中心和两条半轴（x 向右、y 向后、z 向上，下面在 z = 0）
  var F = {
    '下': [[0, 0, 0], [l, 0, 0], [0, w, 0]], '上': [[0, 0, h], [l, 0, 0], [0, w, 0]],
    '前': [[0, -w, h / 2], [l, 0, 0], [0, 0, h / 2]], '后': [[0, w, h / 2], [l, 0, 0], [0, 0, h / 2]],
    '左': [[-l, 0, h / 2], [0, w, 0], [0, 0, h / 2]], '右': [[l, 0, h / 2], [0, w, 0], [0, 0, h / 2]],
  };
  var add = function (a, b, s) { return [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s]; };
  var sub = function (a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; };
  var dot = function (a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; };
  var cross3 = function (a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; };
  var rest = {};
  NET_FACES.forEach(function (f) { var c = F[f][0], a = F[f][1], b = F[f][2]; rest[f] = [add(add(c, a, -1), b, -1), add(add(c, a, 1), b, -1), add(add(c, a, 1), b, 1), add(add(c, a, -1), b, 1)]; });
  function rot(q, p, d, th) {   // 绕过 p、方向 d（单位向量）的轴转 th（罗德里格斯公式）
    var v = sub(q, p), c = Math.cos(th), s = Math.sin(th), k = dot(d, v) * (1 - c), cr = cross3(d, v);
    return [p[0] + v[0] * c + cr[0] * s + d[0] * k, p[1] + v[1] * c + cr[1] * s + d[1] * k, p[2] + v[2] * c + cr[2] * s + d[2] * k];
  }
  function same(g, a) { return rest[g].some(function (b) { return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) < 1e-9; }); }   // 面 g 有顶点 a
  function hinge(f, g) { return rest[f].filter(function (a) { return same(g, a); }); }   // 两面的公共棱：两个公共顶点
  // 每个面的展开转角：绕和父面的公共棱，朝远离父面的方向转
  var axis = {};
  M.order.forEach(function (f) {
    var g = M.parent[f][0], e = hinge(f, g), d = sub(e[1], e[0]), n = Math.hypot(d[0], d[1], d[2]);
    d = [d[0] / n, d[1] / n, d[2] / n];
    var mid = add(e[0], d, n / 2), cg = F[g][0];
    var sign = dot(sub(rot(F[f][0], e[0], d, Math.PI / 2), mid), sub(cg, mid)) < 0 ? 1 : -1;
    axis[f] = [e[0], d, sign];
  });
  // sequential 的先后：子面先于父面；连着别的面少的先展开（单独一片的侧面先放平，带着盖子的面最后），同样多时离下面远的先
  var size = {}, depth = {};
  M.order.forEach(function (f) { depth[f] = (depth[M.parent[f][0]] || 0) + 1; });
  M.order.forEach(function (f) { for (var g = f; g !== '下'; g = M.parent[g][0]) size[g] = (size[g] || 0) + 1; });
  var seq = M.order.slice().sort(function (a, b) { return size[a] - size[b] || depth[b] - depth[a] || M.order.indexOf(a) - M.order.indexOf(b); });
  function progress(f) {
    if (!M.ok) return 0;
    var t = Math.max(0, Math.min(1, opts.t || 0));
    return opts.sequential ? Math.max(0, Math.min(1, t * 5 - seq.indexOf(f))) : t;
  }
  function place(f, q, full) {   // 静止位置的点 q 随面 f 及其祖先一起转
    for (var g = f; M.parent[g]; g = M.parent[g][0]) { var a = axis[g]; q = rot(q, a[0], a[1], a[2] * Math.PI / 2 * (full ? 1 : progress(g))); }
    return q;
  }
  // opts.radius（像素）：按完全展开时离下面中心最远的顶点定 unit，展开和旋转时大小不变、不出这个半径
  NET_FACES.forEach(function (f) { rest[f].forEach(function (q) { var p = place(f, q, true); reach = Math.max(reach, Math.hypot(p[0], p[1], p[2])); }); });
  if (opts.radius) u = opts.radius / reach;
  var yaw = opts.yaw == null ? -0.8 : opts.yaw, pitch = opts.pitch == null ? 1.0 : opts.pitch;
  function view(q) {   // 绕竖轴转 yaw，再前倾 pitch；返回 [屏幕 x, 屏幕 y, 深度（越大越远）]
    var cx = q[0] * Math.cos(yaw) - q[1] * Math.sin(yaw), cy = q[0] * Math.sin(yaw) + q[1] * Math.cos(yaw);
    var dy = cy * Math.cos(pitch) - q[2] * Math.sin(pitch), dz = cy * Math.sin(pitch) + q[2] * Math.cos(pitch);
    return [x + cx * u, y - dz * u, dy];
  }
  var V = {};
  NET_FACES.forEach(function (f) { V[f] = rest[f].map(function (q) { return view(place(f, q)); }); });
  // 某点是否被别的面挡住：屏幕上落在面内，且面在该处更近
  function hidden(p, own) {
    return NET_FACES.some(function (f) {
      if (own.indexOf(f) >= 0) return false;
      var P = V[f], n = cross3(sub(P[1], P[0]), sub(P[3], P[0]));
      if (Math.abs(n[2]) < 1e-6) return false;   // 侧对视线的面不挡
      var inside = true;
      for (var i = 0; i < 4 && inside; i++) {
        var a = P[i], b = P[(i + 1) % 4], c = ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / (Math.hypot(b[0] - a[0], b[1] - a[1]) || 1);
        if (c * (n[2] > 0 ? 1 : -1) < 1) inside = false;   // 离面边不到 1 像素不算在面内，棱贴着面边时不算挡住
      }
      if (!inside) return false;
      var depth = P[0][2] - (n[0] * (p[0] - P[0][0]) + n[1] * (p[1] - P[0][1])) / n[2];
      return depth < p[2] - 1e-3;
    });
  }
  // 面：远的先画
  var fill = svgEl(parent, 'g', {}), lines = svgEl(parent, 'g', {}), hits = svgEl(parent, 'g', {}), labels = svgEl(parent, 'g', {});
  // 明暗：面的法线（翻到朝观察者一侧）和左前上方来的光的夹角
  var eye = [-Math.sin(yaw) * Math.cos(pitch), -Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)], light = [-0.35, -0.55, 0.76];
  function shade(f) {
    var P = rest[f].map(function (q) { return place(f, q); }), n = cross3(sub(P[1], P[0]), sub(P[3], P[0])), k = Math.hypot(n[0], n[1], n[2]) || 1;
    if (dot(n, eye) < 0) k = -k;
    var lit = dot(n, light) / k;
    return lit >= 0.65 ? ' bd-rcm-face-up' : lit >= 0.3 ? '' : ' bd-rcm-face-side';
  }
  NET_FACES.slice().sort(function (a, b) { return mean(V[b]) - mean(V[a]); }).forEach(function (f) {
    svgEl(fill, 'path', { d: 'M' + V[f].map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join('L') + 'Z', style: 'stroke: none', 'data-face': f }, opts.focus === f ? 'bd-fill-observe' : 'bd-fill-subject' + shade(f));
  });
  function mean(P) { return (P[0][2] + P[1][2] + P[2][2] + P[3][2]) / 4; }
  // 棱：每个面四条边；没剪开的公共棱只画一次。逐段判断看得见（实线）还是被挡（虚线）
  var edges = {}, done = {};
  NET_FACES.forEach(function (f) {
    for (var i = 0; i < 4; i++) {
      var a = rest[f][i], b = rest[f][(i + 1) % 4], g = NET_FACES.filter(function (o) { return o !== f && same(o, a) && same(o, b); })[0];
      var id = NET_EDGES.filter(function (e) { return e.indexOf(f) >= 0 && e.indexOf(g) >= 0; })[0], isCut = !!cut[id];
      if (!isCut && done[id]) continue;
      done[id] = true;
      var pa = V[f][i], pb = V[f][(i + 1) % 4], own = isCut ? [f] : [f, g], N = 24, runs = [];
      for (var k = 0; k < N; k++) {
        var s = (k + 0.5) / N, q = [pa[0] + (pb[0] - pa[0]) * s, pa[1] + (pb[1] - pa[1]) * s, pa[2] + (pb[2] - pa[2]) * s], hd = hidden(q, own);
        if (!runs.length || runs[runs.length - 1].hd !== hd) runs.push({ hd: hd, s0: k / N, s1: (k + 1) / N }); else runs[runs.length - 1].s1 = (k + 1) / N;
      }
      runs.forEach(function (r) {
        var p0 = [pa[0] + (pb[0] - pa[0]) * r.s0, pa[1] + (pb[1] - pa[1]) * r.s0], p1 = [pa[0] + (pb[0] - pa[0]) * r.s1, pa[1] + (pb[1] - pa[1]) * r.s1];
        svgEl(lines, 'line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1] }, isCut ? (r.hd ? 'bd-aux bd-observe bd-dash' : 'bd-main bd-observe') : (r.hd ? 'bd-ink bd-thin bd-dash' : 'bd-ink'));
      });
      svgEl(hits, 'line', { x1: pa[0], y1: pa[1], x2: pb[0], y2: pb[1], 'data-edge': id, style: 'stroke: transparent; stroke-width: 40px; cursor: pointer' });
      if (!edges[id]) edges[id] = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2];
    }
  });
  // 面名：写在面中心的投影处。中心被别的面挡住，或四周（沿两条半轴各 0.3）有两点以上被挡住就不写，面名不会落在挡在前面的面上
  var faces = {};
  NET_FACES.forEach(function (f) {
    var c = view(place(f, F[f][0])), a = F[f][1], b = F[f][2], vis = function (k) { return !hidden(view(place(f, add(add(F[f][0], a, k[0]), b, k[1]))), [f]); };
    faces[f] = [c[0], c[1]];
    var seen = vis([0, 0]) && [[0.3, 0], [-0.3, 0], [0, 0.3], [0, -0.3]].filter(vis).length >= 3;
    if (opts.names !== false && seen) svgEl(labels, 'text', { x: c[0], y: c[1] + 11, 'text-anchor': 'middle' }, 'bd-label', f + '面');
  });
  // 展平后各面是否重叠：完全展开时所有面落在 z = 0 上，比较矩形
  var overlap = false;
  if (M.ok) {
    var flat = NET_FACES.map(function (f) {
      var P = rest[f].map(function (q) { return place(f, q, true); });
      return [Math.min.apply(null, P.map(function (q) { return q[0]; })), Math.min.apply(null, P.map(function (q) { return q[1]; })), Math.max.apply(null, P.map(function (q) { return q[0]; })), Math.max.apply(null, P.map(function (q) { return q[1]; }))];
    });
    for (var i = 0; i < 6; i++) for (var j = i + 1; j < 6; j++) if (boxArea(flat[i], flat[j]) > 1e-6) overlap = true;
  }
  return { ok: M.ok && !overlap, pieces: M.pieces, cut: M.cut, uncut: M.uncut, reason: overlap ? '展开后有面重叠' : M.reason, overlap: overlap, order: opts.sequential ? seq : M.order, faces: faces, edges: edges };
}
