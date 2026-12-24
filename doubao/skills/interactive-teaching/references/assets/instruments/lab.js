/* 器材 · 热学与化学实验室：thermometer（温度计）、beaker（烧杯）、cylinder（量筒）、testTube（试管）、
 * flask（锥形瓶）、alcoholLamp（酒精灯）、ironStand（铁架台）、dropper（胶头滴管）、gasBottle（集气瓶）。
 * 依赖 canvas.js 的 fmt，components.js 的 svgEl、tickText，art.js 的 art()、shine()、rod()。约定见 instruments.md。
 * 玻璃仪器的液体统一用 opts.liquidCls 上色，默认 bd-liquid；页面给指示剂溶液换色时传入别的类。 */

// 温度计：竖直液柱。(x, y) 是玻璃泡中心。
// opts = { min, max, minor（分度值）, major（标数字的间隔）, value, height（刻度段长度，默认 480）, clinical（画成体温计） }。
// 实验室温度计 −20…110 °C、分度值 1，刻度很密，演示时取用到的一段，如 0…50、height 600。
// 体温计 35…42 °C、分度值 0.1，传 clinical: true：玻璃泡细长，泡上方有缩口（毛细管在这里变细，外壁先收后鼓），离开人体后液柱在缩口处断开，读数不变。
// 小格间距不到 6 时小刻度线画细，刻度不糊成一片。
// 返回 { y: 温度换算成纵坐标, over, under }。超出量程时液柱停在刻度端点。
function thermometer(parent, x, y, opts) {
  var cl = !!opts.clinical, H = opts.height || 480, y0 = y - (cl ? 100 : 56), w = 26, end = Y(opts.max) - 24, stem = cl ? 88 : 46;
  function Y(v) { return y0 - (v - opts.min) / (opts.max - opts.min) * H; }
  // 外层玻璃：管（半宽 13）圆顶。实验室温度计下端收窄成长胶囊形的玻璃泡（半宽 11）；
  // 体温计管下端先收成缩口（半宽 9）、再鼓回管宽，然后收成细长的玻璃泡（半宽 8）。泡里的液体由 art() 画
  function side(k) {   // 管下端到泡底的一侧轮廓，k = 1 右侧（向下画），k = -1 左侧（向上画）
    var X = function (d) { return x + k * d; };
    return k > 0 ? (cl ? ' Q ' + X(13) + ' ' + (y - 84) + ' ' + X(9) + ' ' + (y - 80) + ' Q ' + X(13) + ' ' + (y - 76) + ' ' + X(13) + ' ' + (y - 68) +
      ' V ' + (y - 48) + ' Q ' + X(13) + ' ' + (y - 40) + ' ' + X(8) + ' ' + (y - 34) + ' V ' + (y + 26) : ' L ' + X(11) + ' ' + (y - 36) + ' V ' + (y + 30))
      : (cl ? ' V ' + (y - 34) + ' Q ' + X(13) + ' ' + (y - 40) + ' ' + X(13) + ' ' + (y - 48) + ' V ' + (y - 68) + ' Q ' + X(13) + ' ' + (y - 76) + ' ' + X(9) + ' ' + (y - 80) +
      ' Q ' + X(13) + ' ' + (y - 84) + ' ' + X(13) + ' ' + (y - stem) : ' V ' + (y - 36) + ' L ' + X(13) + ' ' + (y - 46));
  }
  var rb = cl ? 8 : 11, glass = 'M ' + (x - 13) + ' ' + (y - stem) + ' V ' + end + ' A 13 13 0 0 1 ' + (x + 13) + ' ' + end + ' V ' + (y - stem) +
    side(1) + ' A ' + rb + ' ' + rb + ' 0 0 1 ' + (x - rb) + ' ' + (y + (cl ? 26 : 30)) + side(-1) + ' Z';
  svgEl(parent, 'path', { d: glass }, 'bd-glass-fill');
  svgEl(parent, 'rect', { x: x - 1.5, y: end - 6, width: 3, height: y - (cl ? 76 : 36) - end, style: 'fill: var(--glass-line)' });   // 毛细管
  art(parent, cl ? 'thermometer-clinical' : 'thermometer', x, y);   // 玻璃泡里的液体（体温计连同缩口里细的一段）
  var top = Y(Math.max(opts.min, Math.min(opts.max, opts.value)));
  svgEl(parent, 'rect', { x: x - 4, y: top, width: 8, height: y - (cl ? 86 : 40) - top }, 'bd-dot-observe');
  svgEl(parent, 'path', { d: glass }, 'bd-glass');
  svgEl(parent, 'circle', { cx: x, cy: end - 19, r: 8, style: 'fill: var(--glass-tint); stroke-width: 2.5px' }, 'bd-glass');   // 管顶的小圆头
  shine(parent, 'M ' + (x - 8) + ' ' + (end + 4) + ' V ' + (y - stem - 6), 4);
  var n = Math.round((opts.max - opts.min) / opts.minor), every = Math.round(opts.major / opts.minor), thin = H / n < 6;
  for (var i = 0; i <= n; i++) {
    var v = opts.min + i * opts.minor, yy = Y(v), major = i % every === 0, half = every % 2 === 0 && i % (every / 2) === 0;
    var tick = svgEl(parent, 'line', { x1: x + w / 2 + 6, y1: yy, x2: x + w / 2 + 6 + (major ? 28 : half ? 20 : 12), y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    if (thin && !major) tick.style.strokeWidth = half ? '1.5px' : '1px';
    if (major) svgEl(parent, 'text', { x: x + w / 2 + 44, y: yy + 10 }, 'bd-label bd-tick', fmt(v, opts.major < 1 ? 1 : 0));
  }
  return { y: Y, over: opts.value > opts.max, under: opts.value < opts.min };
}

// —— 本文件内部的几何工具（lab 前缀）：内腔是多边形，液体是内腔在一条水平线以下的部分，不用 clipPath ——
function labPath(pts, close) {
  var d = '';
  for (var i = 0; i < pts.length; i++) d += (i ? ' L ' : 'M ') + pts[i][0].toFixed(1) + ' ' + pts[i][1].toFixed(1);
  return close ? d + ' Z' : d;
}
// 二次贝塞尔取点（不含起点），画圆角、弯肩用
function labQuad(p0, c, p1, n) {
  var out = [];
  for (var i = 1; i <= n; i++) {
    var t = i / n, u = 1 - t;
    out.push([u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1]]);
  }
  return out;
}
// 多边形在水平线 ys 以下（y ≥ ys）的部分
function labBelow(pts, ys) {
  var out = [];
  for (var i = 0; i < pts.length; i++) {
    var p = pts[i], q = pts[(i + 1) % pts.length], pin = p[1] >= ys, qin = q[1] >= ys;
    if (pin) out.push(p);
    if (pin !== qin) out.push([p[0] + (q[0] - p[0]) * (ys - p[1]) / (q[1] - p[1]), ys]);
  }
  return out;
}
function labArea(pts) {
  var s = 0;
  for (var i = 0; i < pts.length; i++) { var p = pts[i], q = pts[(i + 1) % pts.length]; s += p[0] * q[1] - q[0] * p[1]; }
  return Math.abs(s) / 2;
}
// 液面纵坐标：水平线以下的面积等于 area
function labLevel(pts, area) {
  var lo = Infinity, hi = -Infinity;
  pts.forEach(function (p) { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); });
  for (var k = 0; k < 40; k++) { var m = (lo + hi) / 2; if (labArea(labBelow(pts, m)) > area) lo = m; else hi = m; }
  return (lo + hi) / 2;
}
// 画液体和液面线：液面线贴两侧内壁，越界时换 bd-alert。液体只填色不描边（带描边的液体类会把描边露到墨线外）；
// 装满（液面到内腔最高处）或 noLine 为真时不画液面线
function labLiquid(parent, pts, ys, cls, alert, noLine) {
  var liq = labBelow(pts, ys), xs = [], top = Infinity;
  if (liq.length < 3) return;
  svgEl(parent, 'path', { d: labPath(liq, true), style: 'stroke: none' }, cls);
  pts.forEach(function (p) { top = Math.min(top, p[1]); });
  if (noLine || ys <= top + 1) return;
  liq.forEach(function (p) { if (Math.abs(p[1] - ys) < 0.01) xs.push(p[0]); });
  if (xs.length > 1) svgEl(parent, 'line', { x1: Math.min.apply(null, xs) + 2, y1: ys, x2: Math.max.apply(null, xs) - 2, y2: ys }, 'bd-main ' + (alert ? 'bd-alert' : 'bd-observe'));   // 两端各缩 2，圆头藏在墨线下
}
// 玻璃上的一道反光：从 p0 到 p1 的直线；液面（纵坐标 lo…hi，省略 hi 即一条线）上下 9 以内断开，不压住液面线
function labShine(parent, p0, p1, w, lo, hi) {
  var g = 9, dx = p1[0] - p0[0], dy = p1[1] - p0[1], len = Math.hypot(dx, dy), keep = [[0, 1]];
  if (lo != null) {
    if (hi == null) hi = lo;
    if (Math.abs(dy) < 1e-6) keep = p0[1] < lo - g || p0[1] > hi + g ? keep : [];
    else {
      var ta = (lo - g - p0[1]) / dy, tb = (hi + g - p0[1]) / dy, t0 = Math.min(ta, tb), t1 = Math.max(ta, tb);
      if (t0 < 1 && t1 > 0) keep = [[0, t0], [t1, 1]];
    }
  }
  keep.forEach(function (k) {
    var a = Math.max(0, k[0]), b = Math.min(1, k[1]);
    if ((b - a) * len < 14) return;
    shine(parent, 'M ' + (p0[0] + dx * a).toFixed(1) + ' ' + (p0[1] + dy * a).toFixed(1) + ' L ' + (p0[0] + dx * b).toFixed(1) + ' ' + (p0[1] + dy * b).toFixed(1), w);
  });
}
// 流出的液体：从 from 先向外、再向下落到 to，越往下越细，只填色不描边。puddle 为真时在 to 处积一摊（to 选在器皿底外面，液滩不压住底座）
function labSpill(parent, from, to, cls, puddle) {
  var dx = to[0] - from[0], dy = to[1] - from[1], c1 = [from[0] + dx * 0.35, from[1]], c2 = [to[0], from[1] + dy * 0.3], l = [], r = [];
  for (var i = 0; i <= 24; i++) {
    var t = i / 24, u = 1 - t, w = 5 * u + (puddle ? 2.5 : 1) * t;   // 半宽：上 5，下 2.5（悬空的细到 1）
    var px = u * u * u * from[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t * t * t * to[0];
    var py = u * u * u * from[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t * t * t * to[1];
    var tx = 3 * u * u * (c1[0] - from[0]) + 6 * u * t * (c2[0] - c1[0]) + 3 * t * t * (to[0] - c2[0]);
    var ty = 3 * u * u * (c1[1] - from[1]) + 6 * u * t * (c2[1] - c1[1]) + 3 * t * t * (to[1] - c2[1]), m = Math.hypot(tx, ty) || 1;
    l.push([px - ty / m * w, py + tx / m * w]); r.unshift([px + ty / m * w, py - tx / m * w]);
  }
  svgEl(parent, 'path', { d: labPath(l.concat(r), true), style: 'stroke: none' }, cls);
  if (puddle) svgEl(parent, 'ellipse', { cx: to[0], cy: to[1], rx: 32, ry: 6, style: 'stroke: none' }, cls);
}

// 烧杯：(x, y) 是杯底中心，杯口左侧有杯嘴。
// opts = { capacity（标称容积，默认 250 mL）, volume（mL）, step（刻度间隔，默认 50 mL）, liquidCls }。
// 烧杯的刻度只表示大约的容积，每 50 mL 一条并标数字，最上一条是标称容积；准确量取液体用量筒。
// 液体超过标称容积 over 为真，液面照实画在最上一条刻度以上；多到杯口就从杯嘴溢出，流到桌面。
// 返回 { surface: 液面纵坐标, rim: 杯口纵坐标, over }。
function beaker(parent, x, y, opts) {
  var cap = opts.capacity || 250, step = opts.step || 50, v = Math.max(0, opts.volume || 0), cls = opts.liquidCls || 'bd-liquid';
  var hw = 100, H = 300, Hc = H * 0.82, r = 14, rim = y - H, xl = x - hw, xr = x + hw;   // 高 : 宽 = 1.5，照教材
  function Y(ml) { return y - ml / cap * Hc; }
  var inner = [[xl, rim], [xl, y - r]].concat(labQuad([xl, y - r], [xl, y], [xl + r, y], 4), [[xr - r, y]], labQuad([xr - r, y], [xr, y], [xr, y - r], 4), [[xr, rim]]);
  var surface = Math.max(rim, Y(v)), over = v > cap, A = art(parent, 'beaker', x, y);   // 玻璃杯身
  if (v > 0) labLiquid(parent, inner, surface, cls, over);
  if (Y(v) < rim) labSpill(parent, [xl - 21, rim - 1], [xl - 42, y - 5], cls, true);   // 从杯嘴落下，液滩在杯底左外侧
  for (var i = 1; i * step <= cap + 1e-9; i++) {
    var yy = Y(i * step);
    svgEl(parent, 'line', { x1: xl + 26, y1: yy, x2: xl + 60, y2: yy }, 'bd-scale bd-scale-major');
    svgEl(parent, 'text', { x: xl + 64, y: yy - 7 }, 'bd-label bd-tick', tickText(i * step) + ((i + 1) * step > cap + 1e-9 ? ' mL' : ''));   // 数字在刻度线右端、略高于线，液面线从数字下面过，不穿过数字
  }
  labShine(parent, [xl + 12, rim + 30], [xl + 12, y - 40], 8, v > 0 ? surface : null);
  A.front();   // 墨线轮廓、口沿、杯嘴、厚杯底
  return { surface: surface, rim: rim, over: over };
}

// 量筒：(x, y) 是底座底面中心，筒口左侧有倾液嘴。
// opts = { capacity（量程：10、50 或 100 mL，默认 100）, volume（mL）, meniscus（'concave' 凹液面，如水，读最低处，默认；'convex' 凸液面，如水银，读最高处）,
//          height（0 到满刻度的长度，默认 500）, liquidCls }。
// 刻度按教材：10 mL 量筒分度值 0.2 mL、每 1 mL 标数字；50 mL、100 mL 量筒分度值 1 mL、每 10 mL 标数字、5 mL 处线长一些。没有 0 刻度线。
// 默认 height 500 时 100 mL 量筒每小格 5 px，10 mL、50 mL 量筒每小格 10 px。
// 液面中段平直，正好压在 volume 那条刻度线上；贴管壁处凹液面向上弯、凸液面向下弯。
// 超过满刻度 over 为真，液面照实画在满刻度以上；多到筒口就从倾液嘴溢出，流到桌面。
// 返回 { reading: 读数线（volume 刻度线）纵坐标, surface: 液面贴管壁处的纵坐标, over }。页面用 reading 画视线，讲俯视、仰视的读数偏差。
function cylinder(parent, x, y, opts) {
  var cap = opts.capacity || 100, v = Math.max(0, opts.volume || 0), cls = opts.liquidCls || 'bd-liquid', convex = opts.meniscus === 'convex';
  var H = opts.height || 500, hw = { 10: 24, 50: 30, 100: 34 }[cap] || 34, y0 = y - 34, rim = y0 - H * 1.1, xl = x - hw, xr = x + hw;
  var div = cap === 10 ? 0.2 : 1, label = cap === 10 ? 5 : 10, mid = cap === 10 ? 0 : 5, m = 10, rr = Math.min(16, hw * 0.6);
  function Y(ml) { return y0 - ml / cap * H; }
  var reading = Y(v), surface = reading, over = v > cap;
  svgEl(parent, 'rect', { x: xl, y: rim, width: 2 * hw, height: y - 14 - rim }, 'bd-glass-fill');
  art(parent, 'cylinder-foot', x, y);   // 底座
  if (v > 0) {
    if ((convex ? reading : reading - m) < rim) {   // 到筒口：液面停在筒口，多出的从倾液嘴流下
      surface = reading = rim;
      svgEl(parent, 'rect', { x: xl, y: rim, width: 2 * hw, height: y0 - rim, style: 'stroke: none' }, cls);
      labSpill(parent, [xl - 17, rim - 3], [x - 126, y - 5], cls, true);   // 从倾液嘴落下，液滩在底座左外侧
      svgEl(parent, 'line', { x1: xl + 3, y1: rim, x2: xr - 3, y2: rim }, 'bd-main bd-alert');
    } else {
      surface = Math.min(y0, convex ? reading + m : reading - m);
      var top = function (a, b) { return ' Q ' + b + ' ' + reading + ' ' + (xr - rr) + ' ' + reading + ' H ' + (xl + rr) + ' Q ' + a + ' ' + reading + ' ' + a + ' ' + surface; };
      svgEl(parent, 'path', { d: 'M ' + xl + ' ' + y0 + ' H ' + xr + ' V ' + surface + top(xl, xr) + ' Z', style: 'stroke: none' }, cls);
      svgEl(parent, 'path', { d: 'M ' + (xr - 3) + ' ' + surface + top(xl + 3, xr - 3) }, 'bd-main ' + (over ? 'bd-alert' : 'bd-observe'));   // 两端各缩 3，圆头藏在筒壁墨线下
    }
  }
  var n = Math.round(cap / div);
  for (var i = 1; i <= n; i++) {
    var yy = Y(i * div), major = i % label === 0, half = mid && i % mid === 0, len = major ? 36 : half ? 26 : 16;
    svgEl(parent, 'line', { x1: xr, y1: yy, x2: xr - len, y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    if (major) svgEl(parent, 'text', { x: xr + 14, y: yy + 10 }, 'bd-label bd-tick', tickText(i * div));
  }
  svgEl(parent, 'text', { x: xr + 14, y: Y(cap) - 40 }, 'bd-label bd-tick', 'mL');
  svgEl(parent, 'line', { x1: xl, y1: y0, x2: xr, y2: y0 }, 'bd-scale');   // 厚筒底的上表面
  // 筒身墨线：左侧筒口拉出倾液嘴，右侧口沿略外翻，顶上一道口沿线；筒底以内凹的圆角接到底座
  svgEl(parent, 'path', { d: 'M ' + (xl - 16) + ' ' + (rim - 3) + ' Q ' + xl + ' ' + rim + ' ' + xl + ' ' + (rim + 18) + ' V ' + (y - 30) + ' Q ' + xl + ' ' + (y - 14) + ' ' + (xl - 14) + ' ' + (y - 14) +
    ' M ' + (xr + 14) + ' ' + (y - 14) + ' Q ' + xr + ' ' + (y - 14) + ' ' + xr + ' ' + (y - 30) + ' V ' + (rim + 8) + ' Q ' + xr + ' ' + rim + ' ' + (xr + 5) + ' ' + (rim - 3) +
    ' M ' + (xl - 16) + ' ' + (rim - 3) + ' Q ' + (xl - 20) + ' ' + (rim - 7) + ' ' + (xl - 12) + ' ' + (rim - 7) + ' H ' + (xr + 2) + ' Q ' + (xr + 8) + ' ' + (rim - 7) + ' ' + (xr + 5) + ' ' + (rim - 3) }, 'bd-glass');
  labShine(parent, [xl + 8, rim + 30], [xl + 8, y0 - 14], 6, v > 0 ? Math.min(reading, surface) : null, Math.max(reading, surface));
  return { reading: reading, surface: surface, over: over };
}

// 试管：(x, y) 是管口中心。
// opts = { length（管长，默认 300）, angle（管身偏离竖直的角度，默认 0；正角度管底偏向左下、管口朝右上，负角度相反）, fill（液体占容积的比例 0…1）, liquidCls }。
// 给试管里的液体加热：液体不超过容积的 1/3，angle 取 45。管身怎么倾斜液面都保持水平。
// 管口最低处低于液面时液体流出：液面停在管口最低处，管口画一道流下的液体，over 为真。
// 返回 { bottom: 管底最外点 [x, y], mouth: [x, y], surface: 液面纵坐标, over }。
function testTube(parent, x, y, opts) {
  var L = opts.length || 300, deg = opts.angle || 0, a = deg * Math.PI / 180, r = 22, cls = opts.liquidCls || 'bd-liquid';
  var c = Math.cos(a), s = Math.sin(a);
  function P(u, v) { return [x + u * c - v * s, y + u * s + v * c]; }   // 管身坐标：u 横向，v 从管口指向管底
  var inner = [P(-r, 0)];
  for (var k = 0; k <= 12; k++) { var t = Math.PI * k / 12; inner.push(P(-r * Math.cos(t), L - r + r * Math.sin(t))); }
  inner.push(P(r, 0));
  var low = Math.max(inner[0][1], inner[inner.length - 1][1]), keep = labArea(labBelow(inner, low));
  var want = labArea(inner) * Math.max(0, Math.min(1, opts.fill || 0)), over = want > keep + 0.5;
  var surface = over ? low : labLevel(inner, want), rot = { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' };
  function tube(y1) { return 'M ' + (x - r) + ' ' + y1 + ' V ' + (y + L - r) + ' A ' + r + ' ' + r + ' 0 0 0 ' + (x + r) + ' ' + (y + L - r) + ' V ' + y1; }
  svgEl(svgEl(parent, 'g', rot), 'path', { d: tube(y) }, 'bd-glass-fill');   // 玻璃在液体下面，墨线在液体上面，两组按同一角度旋转
  if (want > 0) labLiquid(parent, inner, surface, cls, over, over);   // 流出时不画液面线，改画管口流下的一道液体
  var g = svgEl(parent, 'g', rot);
  svgEl(g, 'path', { d: tube(y + 8) }, 'bd-glass');   // 管口 8 以内的墨线由卷边画
  var hu = c + s >= 0 ? -r + 8 : r - 8;   // 反光画在朝左上方的一侧管壁，经过液面处断开
  labShine(parent, P(hu, 24), P(hu, L - r - 8), 6, want > 0 ? surface : null);
  art(g, 'test-tube', x, y).front();   // 管口卷边
  if (over) {   // 从管口较低的一侧流出，先向外再落下
    var lip = P(inner[0][1] > inner[inner.length - 1][1] ? -r - 3 : r + 3, 0), out = s > 0 ? 1 : -1;
    labSpill(parent, lip, [lip[0] + out * 22, lip[1] + 80], cls, false);
  }
  return { bottom: P(0, L), mouth: [x, y], surface: surface, over: over };
}

// 锥形瓶：(x, y) 是瓶底中心。
// opts = { capacity（标称容积，默认 250 mL，即锥形瓶身装到瓶颈处）, volume（mL）, liquidCls }。
// 液面高度按旋转体体积换算：瓶身下宽上窄，同样多的液体越往上液面升得越快。
// 液体多到瓶口就从瓶口溢出、落到桌面，over 为真。
// 返回 { mouth: 瓶口中心 [x, y], surface: 液面纵坐标, over }。
function flask(parent, x, y, opts) {
  var cap = opts.capacity || 250, v = Math.max(0, opts.volume || 0), cls = opts.liquidCls || 'bd-liquid';
  var Rb = 118, rn = 40, Hb = 260, Hn = 90, top = y - Hb - Hn;   // 比例照教材：底半径 : 锥高 ≈ 0.45，颈半径 : 底半径 ≈ 1 : 3
  function R(h) { return h >= Hb ? rn : Rb - (Rb - rn) * h / Hb; }
  function vol(h) {   // 瓶底到高 h 的容积（未乘 π），锥体段用圆台公式
    var hb = Math.min(h, Hb), rh = R(hb);
    return hb * (Rb * Rb + Rb * rh + rh * rh) / 3 + Math.max(0, h - Hb) * rn * rn;
  }
  var k = cap / vol(Hb), over = v > vol(Hb + Hn) * k, lo = 0, hi = Hb + Hn;
  for (var i = 0; i < 40; i++) { var md = (lo + hi) / 2; if (vol(md) * k < v) lo = md; else hi = md; }
  var surface = y - lo;
  var left = [[x - rn, top], [x - rn, y - Hb - 10]].concat(labQuad([x - rn, y - Hb - 10], [x - rn, y - Hb], [x - R(Hb - 14), y - Hb + 14], 8), [[x - R(20), y - 20]], labQuad([x - R(20), y - 20], [x - Rb, y], [x - Rb + 22, y], 10));
  var inner = left.concat(left.map(function (p) { return [2 * x - p[0], p[1]]; }).reverse());
  svgEl(parent, 'path', { d: labPath(inner) }, 'bd-glass-fill');
  if (v > 0) labLiquid(parent, inner, surface, cls, over);
  if (over) labSpill(parent, [x - rn - 11, top - 2], [x - Rb - 42, y - 5], cls, true);   // 从瓶口落下，离开瓶壁，液滩在瓶底左外侧
  svgEl(parent, 'path', { d: labPath([[x - rn - 7, top - 5]].concat(inner, [[x + rn + 7, top - 5]])) }, 'bd-glass');
  var ys = v > 0 ? surface : null;   // 一道反光：瓶颈一段、锥壁一段，在同一条光线上
  labShine(parent, [x - 28, y - 332], [x - 28, y - 284], 8, ys);
  labShine(parent, [x - 41, y - 228], [x - 90, y - 64], 8, ys);
  art(parent, 'flask', x, y).front();   // 瓶口
  return { mouth: [x, top], surface: surface, over: over };
}

// 酒精灯：(x, y) 是灯座底面中心。
// opts = { lit（点燃）, fuel（酒精占灯壶容积的比例 0…1）, liquidCls }。
// 点燃时画外焰、内焰、焰心三层，外焰温度最高，加热用外焰；熄灭时盖着灯帽（用灯帽盖灭，不用嘴吹）。
// 教材要求酒精不超过灯壶容积的 2/3、不少于 1/4：多了 over 为真，少了 under 为真，液面线换 bd-alert。
// 返回 { flameTop: 火焰顶端, outerFlame: 加热的位置（外焰中、内焰顶端稍上）, innerFlame: 内焰中部, flameCore: 焰心, wick: 灯芯顶端, over, under }，
// 坐标都是 [x, y]，熄灭时也给出点燃后的位置，页面用它放试管底、画外焰内焰焰心的标注线。
function alcoholLamp(parent, x, y, opts) {
  var fuel = Math.max(0, Math.min(1, opts.fuel || 0)), cls = opts.liquidCls || 'bd-liquid', yw = y - 172;
  function P(dx, dy) { return [x + dx, y + dy]; }
  // 灯壶内腔右半，与灯壶外形 art('alcohol-lamp') 同一组点；厚玻璃底的上表面在 -12
  var right = [P(62, -12)].concat(labQuad(P(62, -12), P(62, -18), P(57, -22), 3), [P(86, -80)], labQuad(P(86, -80), P(91, -90), P(83, -96), 4),
    labQuad(P(83, -96), P(56, -120), P(30, -124), 8), labQuad(P(30, -124), P(26, -126), P(26, -132), 3), [P(26, -158)]);
  var body = right.map(function (p) { return [2 * x - p[0], p[1]]; }).reverse().concat(right);
  var over = fuel > 2 / 3, under = fuel < 1 / 4, A = art(parent, 'alcohol-lamp', x, y), ys = fuel > 0 ? labLevel(body, labArea(body) * fuel) : null;   // 灯壶
  if (fuel > 0) labLiquid(parent, body, ys, cls, over || under);
  var C = opts.lit ? null : art(parent, 'alcohol-lamp-cap', x, y);   // 灯帽的玻璃色垫在瓶颈和瓷管下面，瓷管仍是瓷色
  A.front();   // 灯芯、墨线、瓷灯芯管
  if (C) C.front();   // 灯帽墨线、下沿厚边、灯帽上的反光
  else {
    labShine(parent, [x - 72, y - 76], [x - 58, y - 46], 7, ys);   // 灯壶左侧斜壁的反光
    art(parent, 'alcohol-flame', x, y);   // 外焰、内焰、焰心三层
  }
  return { flameTop: [x, yw - 166], outerFlame: [x, yw - 128], innerFlame: [x, yw - 85], flameCore: [x, yw - 32], wick: [x, yw], over: over, under: under };
}

// 铁架台：(x, y) 是底座底面中心。铁杆立在底座左侧，铁夹、铁圈向右伸到底座中心正上方。
// opts = { height（铁杆高，默认 640）, clampY（铁夹离底面的高度，省略不画）, ringY（铁圈离底面的高度，省略不画）,
//          gauze（铁圈上放陶土网；给烧杯、烧瓶加热时要垫）}。
// 返回 { clamp: 铁夹夹持中心 [x, y], ring: 铁圈中心 [x, y]（没有陶土网时烧杯放在这个高度；有陶土网时放在 ring[1] − 12）, rodTop: 铁杆顶端 [x, y] }，没画的部件不返回。
function ironStand(parent, x, y, opts) {
  var H = opts.height || 640, xr = x - 140, out = { rodTop: [xr, y - H] }, A = art(parent, 'iron-stand', x, y);   // 底座
  rod(parent, xr, y - H, xr, y - 40, 14, 'bd-metal');   // 不锈钢铁杆，插在底座顶面上的凸台里
  shine(parent, 'M ' + (xr - 3) + ' ' + (y - H + 10) + ' V ' + (y - 60), 3);
  A.front();
  if (opts.ringY != null) {
    var yr = y - opts.ringY;
    art(parent, 'iron-ring', x, yr);   // 双顶丝、横臂、铁圈
    if (opts.gauze) {
      art(parent, 'iron-gauze', x, yr);
      yr -= 12;
    }
    out.ring = [x, yr];
  }
  if (opts.clampY != null) {
    var yc = y - opts.clampY;
    art(parent, 'iron-clamp', x, yc);   // 双顶丝、横臂、夹爪
    out.clamp = [x, yc];
  }
  return out;
}

// 胶头滴管：(x, y) 是尖嘴。
// opts = { angle（偏离竖直的角度，默认 0；正角度胶头偏向右上）, drop（尖嘴下方画一滴正在落下的液滴）, liquidCls }。
// 教材要求滴管竖直悬空在容器口正上方，不伸入容器、不碰器壁，所以默认竖直；倾斜只用来演示错误操作。液滴总是竖直下落。
// 返回 { bulb: 胶头中心 [x, y] }。
function dropper(parent, x, y, opts) {
  var deg = opts.angle || 0, a = deg * Math.PI / 180, cls = opts.liquidCls || 'bd-liquid';
  var g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' }), A = art(g, 'dropper', x, y, { flip: Math.cos(a) + Math.sin(a) < 0 });   // 玻璃管、橡胶胶头；左右翻转让反光朝左上方
  svgEl(g, 'path', { d: 'M ' + (x - 1.5) + ' ' + y + ' L ' + (x - 4) + ' ' + (y - 40) + ' H ' + (x + 4) + ' L ' + (x + 1.5) + ' ' + y + ' Z' }, cls);   // 尖嘴里的液体
  A.front();
  if (opts.drop) {
    var d = 'M ' + x + ' ' + (y + 16) + ' C ' + (x + 2) + ' ' + (y + 24) + ' ' + (x + 6) + ' ' + (y + 28) + ' ' + (x + 6) + ' ' + (y + 32) +
      ' A 6 6 0 0 1 ' + (x - 6) + ' ' + (y + 32) + ' C ' + (x - 6) + ' ' + (y + 28) + ' ' + (x - 2) + ' ' + (y + 24) + ' ' + x + ' ' + (y + 16) + ' Z';
    svgEl(parent, 'path', { d: d }, cls);
    svgEl(parent, 'path', { d: d }, 'bd-glass');
  }
  return { bulb: [x + 360 * Math.sin(a), y - 360 * Math.cos(a)] };
}

// 集气瓶：(x, y) 是瓶底中心。
// opts = { covered（瓶口盖玻璃片）, fill（水占容积的比例 0…1）, inverted（倒立，瓶口朝下）, liquidCls }。
// 排水法：瓶里装满水（fill 1）盖上玻璃片，倒立在水槽里（inverted），气体从瓶底一侧聚起，水被排出，fill 随收集变小。
// 倒立时 (x, y) 仍是瓶底中心，这时在上方；水在瓶口一侧，液面照样水平。
// 返回 { mouth: 瓶口中心 [x, y] }。
function gasBottle(parent, x, y, opts) {
  var s = opts.inverted ? 1 : -1, cls = opts.liquidCls || 'bd-liquid', fill = Math.max(0, Math.min(1, opts.fill || 0));
  function P(dx, h) { return [x + dx, y + s * h]; }   // h 是离瓶底的高度
  // 照教材：瓶身直壁（半宽 81），圆肩；瓶颈向上外斜（颈根半宽约 43、颈口半宽 51，h 220…282，约占总高 0.21），颈根以圆角接到肩上，颈口一圈厚边（art）
  var left = [P(-51, 282), P(-44, 234)].concat(labQuad(P(-44, 234), P(-42, 220), P(-56, 216), 6), labQuad(P(-56, 216), P(-81, 211), P(-81, 188), 10),
    [P(-81, 22)], labQuad(P(-81, 22), P(-81, 0), P(-59, 0), 8));
  var inner = left.concat(left.map(function (p) { return [2 * x - p[0], p[1]]; }).reverse());
  svgEl(parent, 'path', { d: labPath(inner, true) }, 'bd-glass-fill');
  var ys = fill > 0 ? labLevel(inner, labArea(inner) * fill) : null;
  if (fill > 0) labLiquid(parent, inner, ys, cls, false);
  svgEl(parent, 'path', { d: labPath([P(-70, 12), P(70, 12)]), style: 'stroke-width: 2px; stroke-linecap: round' }, 'bd-glass');   // 厚玻璃底的上表面
  svgEl(parent, 'path', { d: labPath(inner) }, 'bd-glass');
  labShine(parent, P(-68, 36), P(-68, 176), 8, ys);
  art(parent, 'gas-bottle', x, y + s * 285).front();   // 瓶口厚边
  if (opts.covered) {   // 玻璃片
    var plate = { x: x - 70, y: opts.inverted ? y + 290 : y - 298, width: 140, height: 8 };
    svgEl(parent, 'rect', plate, 'bd-glass-dense');
    svgEl(parent, 'rect', plate, 'bd-glass');
  }
  return { mouth: P(0, 290) };
}
