// @requires instruments/lab.js
/* 器材 · 测量实验装置：incline（测平均速度的斜面、木块、金属片和小车），weightBox（砝码盒、砝码和镊子），immersedSolid（量筒排水法测固体体积）。
 * 依赖 components.js 的 svgEl、tickText，art.js 的 art()、artDefs()、shine()，lab.js 的 cylinder()。约定见 instruments.md。 */

// 测量平均速度的斜面（人教版八上图 1.4-1）：长板一端用木块垫起，左低右高；小车车头朝左，从顶端滑下，撞到金属片停住。
// (x, y) 是长板低端着桌面的点（板的左下角）。板长 length × unit 像素，板厚 20；带刻度时板厚 44，前侧面贴路程刻度（每 1 cm 一小格，每 10 cm 标数字，0 在低端）。
// opts = { length（板长，cm，默认 100）, unit（每厘米的像素，默认 12）, height（木块把板垫起的高度，cm，默认 6，坡度很小）,
//          plate（金属片离低端的路程，cm，默认 0；不画写 null）, car（小车车头离低端的路程，cm；默认停在顶端，不画写 false）,
//          ticks（画路程刻度，默认 true）, table（画桌面，默认 true） }。
// 小车车头碰到金属片就停在金属片上（hit 为真）。路程都沿板面量，和教材「用刻度尺测出小车将要通过的路程」一致。
// 返回 { at(cm): 板面上离低端 cm 处的点, angle: 倾角（度）, bottom、top: 板面低端、高端, plate: 金属片和板面的交点, car: { front, back, top }, hit }。
function incline(parent, x, y, opts) {
  opts = opts || {};
  var L = opts.length || 100, u = opts.unit || 12, Lp = L * u, ticks = opts.ticks !== false, T = ticks ? 44 : 20;
  var us = Lp - 80, hpx = Math.max(0, Math.min(Lp * 0.5, (opts.height == null ? 6 : +opts.height) * u)), a = Math.asin(hpx / us), deg = a * 180 / Math.PI;
  var c = Math.cos(a), s = Math.sin(a);
  function B(p, q) { return [x + p * c + q * s, y - p * s + q * c]; }   // 板坐标：p 沿板从低端向高端，q 垂直板面向下（0 是板底面）
  function at(cm) { return B(cm * u, -T); }
  artDefs(parent);
  if (opts.table !== false) svgEl(parent, 'rect', { x: x - 60, y: y, width: Lp * c + 140, height: 28 }, 'bd-pm-table');
  // 木块：托住板底，顶面和板底面在 us 处相接
  var sx = B(us, 0)[0], bw = 120;
  svgEl(parent, 'rect', { x: sx - bw / 2, y: y - hpx, width: bw, height: hpx }, 'bd-wood');
  if (hpx > 30) {   // 木纹：几条等距的平行横线，左右错开一点
    var n = hpx > 90 ? 3 : 2, grain = '';
    for (var gi = 1; gi <= n; gi++) grain += ' M ' + (sx - bw / 2 + (gi % 2 ? 16 : 30)) + ' ' + (y - hpx * gi / (n + 1)).toFixed(1) + ' H ' + (sx + bw / 2 - (gi % 2 ? 30 : 16));
    svgEl(parent, 'path', { d: grain }, 'bd-pm-grain');
  }
  var g = svgEl(parent, 'g', { transform: 'translate(' + x + ',' + y + ') rotate(' + (-deg).toFixed(3) + ')' });   // 板坐标系：x 沿板，y 向下，原点是板的左下角
  svgEl(g, 'rect', { x: 0, y: -T, width: Lp, height: T }, 'bd-metal');   // 长板：浅灰的铝合金板，和木色的小车、木块分得开
  shine(g, 'M 14 ' + (-T + 5) + ' H 140', 3);
  if (ticks) {
    for (var i = 0; i <= L; i++) {
      var len = i % 10 === 0 ? 16 : i % 5 === 0 ? 12 : 7;
      svgEl(g, 'line', { x1: i * u, y1: -T, x2: i * u, y2: -T + len }, 'bd-scale' + (i % 10 === 0 ? ' bd-scale-major' : ''));
      if (i % 10 === 0 && i > 0 && i < L) svgEl(g, 'text', { x: i * u, y: -5, 'text-anchor': 'middle', style: 'stroke: var(--metal)' }, 'bd-label bd-tick', String(i));
    }
    svgEl(g, 'text', { x: L * u - 8, y: -5, 'text-anchor': 'end', style: 'stroke: var(--metal)' }, 'bd-label bd-tick', 'cm');
  }
  var out = { at: at, angle: deg, bottom: at(0), top: at(L), hit: false };
  var pl = opts.plate === null ? null : Math.max(0, Math.min(L, +opts.plate || 0));
  if (pl != null) out.plate = at(pl);
  if (opts.car !== false) {
    // 小车车身长 220；碰到金属片时车头的墨线正好贴住金属片右侧面的墨线（金属片厚 8，两条墨线各 3）
    var carLen = 220 / u, f = opts.car == null ? L - carLen - 2 : +opts.car, lo = pl == null ? 0 : pl + 7 / u;
    f = Math.max(lo, Math.min(L - carLen, f));
    out.hit = pl != null && f <= lo + 1e-9;
    var cx = f * u + 110;
    art(svgEl(g, 'g', { transform: 'translate(' + cx + ',' + (-T) + ')' }), 'incline-car', 0, 0);
    out.car = { front: B(f * u, -T - 48), back: B(f * u + 220, -T - 48), top: B(cx, -T - 78) };
  }
  if (pl != null) svgEl(g, 'rect', { x: pl * u - 4, y: -T - 96, width: 8, height: 100 }, 'bd-steel');   // 金属片：竖在板面上的薄钢片，下端插进板面，画在小车前面
  return out;
}

// 砝码的外形：[圆柱宽, 圆柱高]，柱顶有细颈和圆钮，像教材图 6.3-3 那样银白色。
var MEASURE_WEIGHT = { 100: [60, 56], 50: [50, 46], 20: [40, 38], 10: [34, 32], 5: [28, 26] };

// 内部：一个砝码，从前上方看的圆柱：顶面和底面是椭圆（半高取半宽的 0.32，和砝码盒的圆坑一样），盒里、盘里、镊子夹着的都是这一个外形。
// (cx, by) 是底面椭圆的中心。well 给了 [坑心 x, 坑心 y, 坑口半宽] 时砝码嵌在坑里：只画坑口前沿以上的部分，下半截被坑的前沿挡住。
// 返回 { top: 圆钮顶点, neck: 细颈中点 }。
function measureWeight(g, cx, by, m, well) {
  var w = MEASURE_WEIGHT[m][0], h = MEASURE_WEIGHT[m][1], rx = w / 2, ry = rx * 0.32, yt = by - h, nk = Math.round(w * 0.28), kr = Math.round(w * 0.2);
  var host = g;
  if (well) {
    var id = 'bd-pm-wclip-' + (measureWeight.n = (measureWeight.n || 0) + 1), cp = svgEl(g, 'clipPath', { id: id }), wr = well[2], wry = wr * 0.32;
    svgEl(cp, 'path', { d: 'M ' + (well[0] - wr) + ' ' + well[1] + ' V ' + (yt - 80) + ' H ' + (well[0] + wr) + ' V ' + well[1] + ' A ' + wr + ' ' + wry + ' 0 0 1 ' + (well[0] - wr) + ' ' + well[1] + ' Z' });
    host = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
  }
  svgEl(host, 'path', { d: 'M ' + (cx - rx) + ' ' + yt + ' V ' + by + ' A ' + rx + ' ' + ry.toFixed(1) + ' 0 0 0 ' + (cx + rx) + ' ' + by + ' V ' + yt + ' Z' }, 'bd-pm-weight');
  svgEl(host, 'ellipse', { cx: cx, cy: yt, rx: rx, ry: ry.toFixed(1) }, 'bd-pm-weight-top');
  svgEl(host, 'path', { d: 'M ' + (cx - nk / 2) + ' ' + yt + ' V ' + (yt - 8) + ' H ' + (cx + nk / 2) + ' V ' + yt }, 'bd-pm-weight');
  svgEl(host, 'circle', { cx: cx, cy: yt - 8 - kr * 0.8, r: kr }, 'bd-pm-weight');
  return { top: [cx, yt - 8 - kr * 1.8], neck: [cx, yt - 4] };
}

// 砝码盒（人教版八上图 6.1-2）：从前上方看，盒盖向后打开，托板上一个圆坑放一个砝码，前沿长槽里放镊子。(x, y) 是盒子前侧板底边中点，盒宽 420、高 466。
// 盒里按教材一套：100 g、50 g、20 g、20 g、10 g、5 g（10 g 以下用游码）。
// opts = { taken（已经夹出的砝码，如 [50, 20, 5]；两个 20 g 写两次）, pan（托盘上表面中点 [x, y]，取 balance 返回的 rightPan；给了就把夹出的砝码按先大后小摆在盘里）,
//          tweezers（镊子尖的位置 [x, y]；不写放在盒里的槽中）, hold（镊子夹着的砝码质量，镊子不在盒里时才画，镊子尖夹住提钮下面的细颈） }。
// 盘里一排放得下（托盘宽 192，留边 16）就排一排，砝码之间留 8；放不下就把最大的几个移到后排，后排也留间隙、底边比前排靠后 6，前排挡住它们的下半截。
// 返回 { slots: { 质量: [坑心 …] }, onPan: [{ mass, top: 圆钮顶点 }], total: 盘中砝码总质量（g）, tweezers: 镊子尖 }。
function weightBox(parent, x, y, opts) {
  opts = opts || {};
  artDefs(parent);
  art(parent, 'weight-box', x, y);
  // 坑心：后排 −188，前排 −138；坑口半宽比砝码大 6。后排的提钮最高到 −243，不越过盒口后沿（−250）
  var set = [[50, -112, -188], [100, 6, -188], [20, 118, -188], [5, -132, -138], [10, -36, -138], [20, 92, -138]];
  var left = (opts.taken || []).slice(), slots = {}, out = { onPan: [], total: 0 };
  set.forEach(function (sl) {
    var m = sl[0], cx = x + sl[1], cy = y + sl[2], wr = MEASURE_WEIGHT[m][0] / 2 + 6, k = left.indexOf(m);
    (slots[m] = slots[m] || []).push([cx, cy]);
    svgEl(parent, 'ellipse', { cx: cx, cy: cy, rx: wr, ry: (wr * 0.32).toFixed(1) }, 'bd-pm-hole');
    if (k >= 0) { left.splice(k, 1); return; }
    measureWeight(parent, cx, cy + 0.55 * MEASURE_WEIGHT[m][1], m, [cx, cy, wr]);   // 露出上面 45%
    svgEl(parent, 'path', { d: 'M ' + (cx - wr) + ' ' + cy + ' A ' + wr + ' ' + (wr * 0.32).toFixed(1) + ' 0 0 0 ' + (cx + wr) + ' ' + cy }, 'bd-pm-hole-lip');
  });
  out.slots = slots;
  var inBox = !opts.tweezers;
  svgEl(parent, 'path', { d: 'M ' + (x - 176) + ' ' + (y - 106) + ' H ' + (x + 60) }, 'bd-pm-groove');
  out.tweezers = inBox ? [x - 168, y - 106] : opts.tweezers;
  measureTweezers(parent, out.tweezers, inBox ? 0 : -50, inBox ? null : opts.hold);
  var onPan = (opts.taken || []).filter(function (m) { return MEASURE_WEIGHT[m]; }).sort(function (a, b) { return b - a; });
  out.total = onPan.reduce(function (s, m) { return s + m; }, 0);
  if (opts.pan) {
    var gap = 8, back = [], front = onPan.slice();
    var width = function (list) { return list.reduce(function (s, m) { return s + MEASURE_WEIGHT[m][0] + gap; }, -gap); };
    while (front.length > 1 && width(front) > 176) back.push(front.shift());
    [[back, 6], [front, 0]].forEach(function (row) {
      var px = opts.pan[0] - width(row[0]) / 2;
      row[0].forEach(function (m) {
        var w = MEASURE_WEIGHT[m][0];
        out.onPan.push({ mass: m, top: measureWeight(parent, px + w / 2, opts.pan[1] - w / 2 * 0.32 - row[1], m).top });
        px += w + gap;
      });
    });
  }
  return out;
}

// 内部：镊子。tip 是两片尖端合拢处，deg 是镊子从尖端指向尾部的方向（度，0 朝右，负值向右上）。hold 是夹着的砝码质量：镊子尖夹住提钮下面的细颈。
// 两片钢片在尾部连在一起，各在离尖端约 1/3 处弯折一下，弯折以前向尖端收细。
function measureTweezers(g, tip, deg, hold) {
  var open = 1.5;
  if (hold && MEASURE_WEIGHT[hold]) {
    var h = MEASURE_WEIGHT[hold][1], nk = Math.round(MEASURE_WEIGHT[hold][0] * 0.28);
    measureWeight(g, tip[0], tip[1] + 4 + h, hold);   // 细颈中点在镊子尖上
    open = nk / 2 + 1.5;
  }
  var t = svgEl(g, 'g', { transform: 'translate(' + tip[0] + ',' + tip[1] + ') rotate(' + deg + ')' });
  [-1, 1].forEach(function (k) {
    var o = k * open;
    svgEl(t, 'path', { d: 'M 0 ' + o + ' L 64 ' + (o + k * 7) + ' L 196 ' + (k * 12) + ' Q 208 ' + (k * 7) + ' 200 0 L 196 ' + (k * 4) + ' L 66 ' + (o + k * 1) + ' L 2 ' + (o - k * 1.5) + ' Z' }, 'bd-steel bd-pm-tweezer');
  });
}

// 量筒排水法测不规则固体的体积（人教版八上图 6.3-2）：量筒里先装适量的水，读出 V1；用细线系住石块慢慢放入水中直到浸没，读出 V2，石块体积 V = V2 − V1。
// (x, y) 是量筒底座底面中心，量筒用 lab.js 的 cylinder 画（刻度、凹液面、读数线都一样）。
// opts = { capacity（量程，默认 100 mL）, water（放石块前水的体积 V1，mL，默认 50）, solid（石块体积，cm³，默认 10）,
//          drop（0…1：0 石块挂在水面上方，1 沉到筒底，默认 1）, thread（画细线，默认 true）, height（同 cylinder，默认 500） }。
// 石块是宽大于高的不规则扁块（宽:高 1.45），按体积定大小：剖面积 = 它排开的水柱（体积对应的液面升高 × 筒内径）的 0.65；
// 体积大时先加宽，宽到筒内径的 0.88 后再加高。浸入水中的那部分体积把水面抬高，液面读数 = V1 + 浸入的体积；浸没以后再往下放读数不变。
// 刻度刻在量筒玻璃上，画在石块和水的前面。水多到筒口时从倾液嘴沿外壁流下一股细水，在底座左边积一小滩，液面线仍用焦点色。
// 返回 { reading（cylinder 的读数线纵坐标）, volume: 当前读数（mL）, immersed: 浸入的比例 0…1, stone: 石块中心, thread: 细线上端, over }。
function immersedSolid(parent, x, y, opts) {
  opts = opts || {};
  var cap = opts.capacity || 100, H = opts.height || 500, hw = { 10: 26, 50: 34, 100: 40 }[cap] || 40, y0 = y - 34, k = cap / H;
  var V1 = Math.max(0, opts.water == null ? 50 : +opts.water), Vs = Math.max(0.5, opts.solid == null ? 10 : +opts.solid);
  var A = Vs / k * 2 * hw * 0.65, hs = Math.sqrt(A / 1.45), ws = 1.45 * hs;
  if (ws > 1.76 * hw) { ws = 1.76 * hw; hs = A / ws; }
  var drop = Math.max(0, Math.min(1, opts.drop == null ? 1 : +opts.drop));
  var l1 = V1 / k, b = (1 - drop) * (l1 + 24), f, Lv;
  if (l1 <= b) { f = 0; Lv = l1; }
  else if ((V1 + Vs) / k >= b + hs) { f = 1; Lv = (V1 + Vs) / k; }
  else { Lv = (V1 - Vs * b / hs) / (k - Vs / hs); f = (Lv - b) / hs; }
  var V = V1 + Vs * f, rim = y0 - H * 1.1, brim = (y0 - rim - 10) * k, full = V > brim;
  var mark = parent.lastChild, cyl = cylinder(parent, x, y, { capacity: cap, volume: Math.min(V, brim - 1e-6), height: H });
  // 刻度在玻璃上：石块、细线、水下罩色都插在量筒的第一条刻度线前面
  var tick = mark ? mark.nextSibling : parent.firstChild;
  while (tick && !(tick.classList && tick.classList.contains('bd-scale'))) tick = tick.nextSibling;
  var gs = svgEl(parent, 'g', {});
  if (tick) parent.insertBefore(gs, tick);
  // 超过满刻度时 cylinder 把液面线画成临界色；这里液面线仍是观察对象，换回焦点色
  for (var el = mark ? mark.nextSibling : parent.firstChild; el; el = el.nextSibling) if (el.classList && el.classList.contains('bd-alert')) el.classList.replace('bd-alert', 'bd-observe');
  var sb = y0 - b, sc = [x, sb - hs / 2], top = [x, rim - 90];
  if (opts.thread !== false) svgEl(gs, 'path', { d: 'M ' + top[0] + ' ' + top[1] + ' V ' + (sb - hs + 4) }, 'bd-pm-thread');
  var stone = measureStone(x, sc[1], ws / 2, hs / 2);
  svgEl(gs, 'path', { d: stone }, 'bd-pm-stone');
  if (f > 0) {   // 浸在水里的那一截罩一层水色
    var id = 'bd-pm-clip-' + (measureStone.n = (measureStone.n || 0) + 1), cp = svgEl(gs, 'clipPath', { id: id });
    svgEl(cp, 'rect', { x: x - hw, y: cyl.reading, width: 2 * hw, height: y0 - cyl.reading });
    svgEl(gs, 'path', { d: stone, 'clip-path': 'url(#' + id + ')' }, 'bd-pm-underwater');
  }
  if (f > 0 && f < 1) svgEl(parent, 'line', { x1: x - hw + 14, y1: cyl.reading, x2: x + hw - 14, y2: cyl.reading }, 'bd-main bd-observe');   // 水面线压在石块前面
  if (full) {   // 溢出：一股细水从倾液嘴流出，贴着筒外壁落到底座左边，积一小滩
    var xl = x - hw;
    svgEl(parent, 'path', { d: 'M ' + (xl - 18) + ' ' + (rim - 10) + ' C ' + (xl - 18) + ' ' + (rim + 8) + ' ' + (xl - 6) + ' ' + (rim + 18) + ' ' + (xl - 6) + ' ' + (rim + 40) + ' V ' + (y - 26) +
      ' Q ' + (xl - 6) + ' ' + (y - 16) + ' ' + (x - 94) + ' ' + (y - 6) }, 'bd-pm-spill');
    svgEl(parent, 'ellipse', { cx: x - 112, cy: y - 3, rx: 34, ry: 5 }, 'bd-liquid');
  }
  var out = { reading: cyl.reading, volume: V, immersed: f, stone: sc, over: V > cap };
  if (opts.thread !== false) out.thread = top;
  return out;
}

// 内部：石块的轮廓，宽大于高的不规则扁块，底面较平。以 (cx, cy) 为中心、半宽 rx、半高 ry：在略方的椭圆（超椭圆，指数 2.5）上取 11 个点，
// 按一组固定的系数向内外推一点（左上低、右上高，像一块随手捡来的石子），底下几点压平；相邻两点的中点之间用二次曲线连。
function measureStone(cx, cy, rx, ry) {
  var k = [1.04, 0.82, 1.06, 0.9, 0.78, 1.02, 0.95, 1.05, 0.86, 1.08, 0.9], P = [], d = '', n = 11;
  for (var i = 0; i < n; i++) {
    var a = 2 * Math.PI * i / n + 0.3, c = Math.cos(a), sn = Math.sin(a), r = Math.pow(Math.pow(Math.abs(c), 2.5) + Math.pow(Math.abs(sn), 2.5), -1 / 2.5);
    var px = cx + rx * Math.min(1, r * k[i]) * c, py = cy + ry * Math.min(1, r * k[i]) * sn;
    if (sn > 0.6) py = cy + ry * (0.94 + 0.06 * Math.min(1, k[i]));
    P.push([px, py]);
  }
  for (i = 0; i < n; i++) {
    var p = P[i], q = P[(i + 1) % n], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    if (!i) { var z = P[n - 1]; d = 'M ' + ((z[0] + p[0]) / 2).toFixed(1) + ' ' + ((z[1] + p[1]) / 2).toFixed(1); }
    d += ' Q ' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ' ' + m[0].toFixed(1) + ' ' + m[1].toFixed(1);
  }
  return d + ' Z';
}
