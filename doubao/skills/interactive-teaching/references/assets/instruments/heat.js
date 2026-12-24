/* 器材 · 热学实验与热机：boilingWater（观察水沸腾的装置），engine（四冲程汽油机）。
 * 依赖 components.js 的 svgEl，art.js 的 art()、artDefs()、metalWire()、callouts()。约定见 instruments.md。 */

// 观察水沸腾的装置（人教版八上图 3.3-2）：不锈钢铁架台，下面的铁圈放陶土网，矮宽的烧杯装大半杯水、盖硬纸板；
// 温度计用细线吊在上面的横杆上，穿过纸板中心的孔插进水里，玻璃泡离杯底约 1/5 杯高；酒精灯放在底座上，焰尖碰到陶土网。
// (x, y) 是底座底面、烧杯轴线上的点，scale 1 时约 580 宽、960 高（铁杆在 x − 230）；实验区放不下时给 scale（如 0.85）。
// 温度计照教材画成细杆，刻度刻在管上，数字只标在水面和纸板以上，字小，只示意；读数另用一支大温度计（thermometer）给全班看。
// opts = { temp（水温，°C，默认 90）, bp（沸点，默认 100）, lit（酒精灯点燃，默认 true；false 时盖上灯帽）, lid（盖硬纸板，默认 true）,
//          t（0…1，气泡和白气上升的相位，页面按时间循环给）, scale }。
// 温度计取 20…110 °C、分度值 1 °C。水温达到沸点且在加热时沸腾：杯底中部冒出成列的气泡，上升时变大，到水面破裂，纸板的出气孔（不盖纸板时是水面）冒「白气」；
// 沸腾前（60 °C 以上）气泡从杯底产生，上升时变小，没到水面就消失；停止加热（lit false）沸腾停止，水里没有气泡。
// 返回 { boiling, reading: 温度计液柱顶端, bulb: 玻璃泡中心, surface: 水面中心, rim: 杯口中心, gauze: 陶土网中心, flame: 外焰加热处, vent: 白气冒出处, clamp: 细线挂在横杆上的点 }。
function boilingWater(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, temp = opts.temp == null ? 90 : +opts.temp, bp = opts.bp == null ? 100 : +opts.bp, lit = opts.lit !== false;
  var lid = opts.lid !== false, t = (((+opts.t || 0) % 1) + 1) % 1, boiling = lit && temp >= bp - 1e-9;
  var g = svgEl(parent, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  // 竖直位置（底面为 0）与 boiling.svg 一致：杯底中心 -360，杯口 -566，水面中心 -526；水面椭圆半高 20（烧杯半宽的 0.2）
  var yb = -360, rim = -566, sy = -526, bulb = -402;
  var stand = art(g, 'boil-stand', 0, 0);
  art(g, 'boil-lamp', 0, 0);
  var fl = art(g, lit ? 'boil-flame' : 'boil-lamp-cap', 0, 0);
  art(g, 'boil-gauze', 0, 0);
  var cup = art(g, 'boil-beaker', 0, 0);
  svgEl(g, 'path', { d: 'M -100 ' + sy + ' V ' + yb + ' A 100 20 0 0 0 100 ' + yb + ' V ' + sy + ' A 100 20 0 0 0 -100 ' + sy + ' Z' }, 'bd-liquid');
  svgEl(g, 'ellipse', { cx: 0, cy: sy, rx: 100, ry: 20 }, 'bd-pm-surface');
  heatBubbles(g, sy + 4, yb + 4, temp, bp, lit, boiling, t);
  cup.front();
  var L = lid ? art(g, 'boil-lid', 0, 0) : null;
  // 刻度数字只标在纸板后沿（不盖时是水面后沿）以上，水里和纸板下面不标
  var th = heatThermo(g, 0, bulb, temp, lid ? rim - 34 : sy - 20);
  if (L) L.front();
  var hang = stand.anchors.hang;
  svgEl(g, 'path', { d: 'M 0 ' + hang[1] + ' V ' + (th.top - 10) }, 'bd-pm-thread');
  svgEl(g, 'circle', { cx: 0, cy: th.top - 5, r: 5 }, 'bd-pm-thread');
  var vent = L ? L.anchors.vent : [66, sy - 12];
  if (boiling) heatSteam(g, vent[0], vent[1] - 6, t);
  function P(q) { return [x + q[0] * s, y + q[1] * s]; }
  return {
    boiling: boiling, reading: P([0, th.y(Math.max(20, Math.min(110, temp)))]), bulb: P([0, bulb]), surface: P([0, sy]), rim: P([0, rim]),
    gauze: P([0, yb]), flame: P(lit ? fl.anchors.outer : [0, -345]), vent: P(vent), clamp: P(hang),
  };
}

// 内部：吊在装置里的细温度计。管宽 12（烧杯宽的 6%），玻璃泡是比管略粗的长圆（宽 16、长 36），(x, by) 是泡心。
// 20 °C 在泡顶上方 16，每 1 °C 4.4；刻度线刻在管内液柱右侧，数字紧贴管的右边，只标纵坐标小于 numTop 的。返回 { y: 温度换算成纵坐标, top: 管顶 }。
function heatThermo(g, x, by, temp, numTop) {
  var y20 = by - 34, k = 4.4, top = y20 - 90 * k - 14;
  function Y(v) { return y20 - (v - 20) * k; }
  var glass = 'M ' + (x - 6) + ' ' + (top + 6) + ' A 6 6 0 0 1 ' + (x + 6) + ' ' + (top + 6) + ' V ' + (by - 22) + ' Q ' + (x + 8) + ' ' + (by - 18) + ' ' + (x + 8) + ' ' + (by - 12) +
    ' V ' + (by + 10) + ' A 8 8 0 0 1 ' + (x - 8) + ' ' + (by + 10) + ' V ' + (by - 12) + ' Q ' + (x - 8) + ' ' + (by - 18) + ' ' + (x - 6) + ' ' + (by - 22) + ' Z';
  svgEl(g, 'path', { d: glass }, 'bd-pm-thermo');
  var v = Math.max(20, Math.min(110, temp));
  svgEl(g, 'rect', { x: x - 1, y: top + 8, width: 2, height: Y(v) - top - 8 }, 'bd-pm-capillary');
  svgEl(g, 'path', { d: 'M ' + (x - 5) + ' ' + (by - 10) + ' A 5 5 0 0 1 ' + (x + 5) + ' ' + (by - 10) + ' V ' + (by + 10) + ' A 5 5 0 0 1 ' + (x - 5) + ' ' + (by + 10) + ' Z' }, 'bd-dot-observe');
  svgEl(g, 'rect', { x: x - 1.5, y: Y(v), width: 3, height: by - 10 - Y(v) }, 'bd-dot-observe');
  var minor = '', major = '';
  for (var c = 20; c <= 110; c++) {
    if (c % 10) minor += ' M ' + (x + 2) + ' ' + Y(c).toFixed(1) + ' H ' + (x + 4.5);
    else major += ' M ' + (x + 2) + ' ' + Y(c) + ' H ' + (x + 6);
  }
  svgEl(g, 'path', { d: minor }, 'bd-pm-thermo-minor');
  svgEl(g, 'path', { d: major }, 'bd-pm-thermo-major');
  for (c = 20; c <= 110; c += 10) if (Y(c) - 8 < numTop) svgEl(g, 'text', { x: x + 11, y: Y(c) + 6 }, 'bd-pm-thermo-num', String(c));
  return { y: Y, top: top };
}

// 内部：烧杯里的气泡。从杯底中部成列上升（避开中间的温度计），每列几个，高度随 t 循环上升。u 是离杯底的比例（0 杯底，1 水面）。
// 沸腾时气泡下小上大，到水面附近最大；沸腾前越往上越小，升到一半左右消失。不到 60 °C 或不加热时不画。
function heatBubbles(g, top, bottom, temp, bp, lit, boiling, t) {
  if (!lit || temp < 60) return;
  var cols = [-58, -30, 30, 58], per = boiling ? 5 : 3, D = bottom - top;
  var warm = boiling ? 1 : Math.min(1, (temp - 60) / (bp - 60));
  cols.forEach(function (cx, i) {
    if (!boiling && i % 2 && warm < 0.6) return;   // 刚开始只有一半的列冒气泡
    for (var k = 0; k < per; k++) {
      var u = (k / per + t + i * 0.29) % 1;
      var r = boiling ? 3 + 9 * u : (2 + 4 * warm) * (1 - u / 0.55);
      if (r < 2 || (boiling && u > 0.96)) continue;
      var yy = Math.max(bottom - u * D, top + r + 2), xx = cx + (i < 2 ? -1 : 1) * 4 * u;   // 上升时略向外散开
      svgEl(g, 'circle', { cx: xx.toFixed(1), cy: yy.toFixed(1), r: r.toFixed(1) }, 'bd-pm-bubble');
    }
  });
}

// 内部：「白气」，从 (cx, cy) 向上、略向右散开的三团，越高越大越淡。每团是三个叠在一起的圆，不描边。
function heatSteam(g, cx, cy, t) {
  for (var i = 0; i < 3; i++) {
    var u = (i / 3 + t) % 1, r = 8 + 14 * u, px = cx + 6 + 26 * u, py = cy - 12 - u * 120;
    var puff = svgEl(g, 'g', { style: 'opacity: ' + (0.9 - 0.55 * u).toFixed(2) }, 'bd-pm-steam');
    [[-0.7, 0.2, 0.75], [0, -0.25, 1], [0.7, 0.2, 0.75]].forEach(function (c) { svgEl(puff, 'circle', { cx: (px + c[0] * r).toFixed(1), cy: (py + c[1] * r).toFixed(1), r: (c[2] * r).toFixed(1) }); });
  }
}

// 四冲程汽油机剖面（人教版九年级图 14.1-3、14.1-4）：侧置气门，进气门在左、排气门在右，火花塞在缸盖正中，活塞经连杆带动曲轴。
// (x, y) 是曲轴中心，scale 1 时约 525 宽、1020 高（火花塞导线顶到曲轴箱底），放进实验区一般给 scale 0.8。
// opts = { angle（曲轴转角，0…720°，0 是吸气冲程开始、活塞在上止点；曲轴顺时针转，和教材的箭头一致）,
//          stroke（'吸气' / '压缩' / '做功' / '排气'，取这个冲程的中间时刻；给了 angle 时按 angle）,
//          diesel（柴油机：缸盖上画喷油嘴，不画火花塞）, arrows（默认 true：活塞运动方向、曲轴转向、进气或排气的气流）,
//          以及结构图共用的 scale、highlight、hidden、labels（true / 'left' / 'right' / 名称数组） }。
// 每转半圈一个冲程：吸气 0–180（进气门开）、压缩 180–360（两门都关）、做功 360–540（两门都关，360° 时火花塞点火）、排气 540–720（排气门开）。
// 做功冲程前一段（360–460°）画电火花（柴油机画喷出的雾状柴油）。
// 结构：汽缸、进气门、排气门、火花塞（柴油机是喷油嘴）、活塞、连杆、曲轴。labels 为 true 时按教材图 14.1-3：进气门、活塞、曲轴在左，汽缸、火花塞、排气门、连杆在右。
// labels 为 'left' / 'right' 时其余名称都放这一侧，只有另一侧的气门（'left' 时的排气门、'right' 时的进气门）留在自己那侧，引线不横穿燃烧室。
// 返回 { parts, box, angle, stroke（'吸气冲程' …）, valves: { 进气门, 排气门 }（'开' / '关'）, energy（压缩冲程 '机械能转化为内能'，做功冲程 '内能转化为机械能'，吸气、排气冲程没有这一项）,
//        piston: 活塞顶面中点, pin: 曲柄销中心 }。
function engine(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, names = ['吸气', '压缩', '做功', '排气'], si = names.indexOf(String(opts.stroke || '').replace('冲程', ''));
  var th = opts.angle != null ? +opts.angle : si >= 0 ? 90 + 180 * si : 0;
  th = ((th % 720) + 720) % 720;
  var k = Math.floor(th / 180) % 4, R = 105, Lr = 290, VX = 140, lift = 26, a = th * Math.PI / 180;
  var pin = [R * Math.sin(a), -R * Math.cos(a)], py = pin[1] - Math.sqrt(Lr * Lr - pin[0] * pin[0]), top = py - 108;
  var open = { 进气门: k === 0 ? Math.sin(a) : 0, 排气门: k === 3 ? -Math.sin(a) : 0 };
  var root = svgEl(parent, 'g', {});
  artDefs(root);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  art(g, 'engine-case', 0, 0);
  // 凸轮：凸轮轴转速是曲轴的一半，尖顶朝上时气门开得最大
  heatCam(g, -VX, -130, -135 + th / 2, lift);
  heatCam(g, VX, -130, -45 + th / 2, lift);
  var cyl = svgEl(g, 'g', { 'data-part': '汽缸' });
  art(cyl, 'engine-block', 0, 0);
  // 曲轴：平衡块是半圆，和曲柄销分在轴的两侧；虚线圆是主轴颈
  var crank = svgEl(g, 'g', { 'data-part': '曲轴' }), cg = svgEl(crank, 'g', { transform: 'rotate(' + th + ')' });
  svgEl(cg, 'path', { d: 'M -92 0 A 92 92 0 0 0 92 0 Z' }, 'bd-pm-crank');
  svgEl(cg, 'path', { d: 'M -40 0 V ' + (-R) + ' A 40 40 0 0 1 40 ' + (-R) + ' V 0 Z' }, 'bd-pm-crank');
  svgEl(cg, 'circle', { cx: 0, cy: 0, r: 34 }, 'bd-pm-journal');
  svgEl(crank, 'circle', { cx: pin[0], cy: pin[1], r: 38 }, 'bd-pm-crank');   // 曲柄销，从连杆大头的圆环里露出来
  // 连杆：小头套在活塞销上，大头是套住曲柄销的圆环，杆身中间开一道槽
  var rod = svgEl(g, 'g', { 'data-part': '连杆' }), ang = Math.atan2(-pin[0], pin[1] - py) * 180 / Math.PI, len = Lr;
  var rg = svgEl(rod, 'g', { transform: 'translate(' + pin[0].toFixed(2) + ',' + pin[1].toFixed(2) + ') rotate(' + ang.toFixed(2) + ')' });
  svgEl(rg, 'path', { d: 'M -15 -46 L -11 ' + (-len) + ' H 11 L 15 -46 Z' }, 'bd-pm-rod');   // 杆身下端压在大头圆环下面
  svgEl(rg, 'path', { d: 'M -52 0 A 52 52 0 1 0 52 0 A 52 52 0 1 0 -52 0 Z M -38 0 A 38 38 0 1 1 38 0 A 38 38 0 1 1 -38 0 Z', 'fill-rule': 'evenodd' }, 'bd-pm-rod');
  svgEl(rg, 'circle', { cx: 0, cy: -len, r: 18 }, 'bd-pm-rod');
  svgEl(rg, 'path', { d: 'M -4 -64 L -3 ' + (34 - len) + ' H 3 L 4 -64 Z' }, 'bd-pm-slot');
  // 活塞：顶部四道活塞环（照教材图 14.1-3，占活塞高的上 1/4），下部是活塞销；在上止点时活塞顶离燃烧室底面 2
  var pis = svgEl(g, 'g', { 'data-part': '活塞' });
  svgEl(pis, 'rect', { x: -68, y: top, width: 136, height: 140, rx: 4 }, 'bd-pm-piston');
  svgEl(pis, 'path', { d: [10, 18, 26, 34].map(function (d) { return 'M -68 ' + (top + d) + ' H 68'; }).join(' ') }, 'bd-pm-ring');
  svgEl(pis, 'circle', { cx: 0, cy: py, r: 10 }, 'bd-pm-pin');
  // 气门：头朝上坐在气门座上，开时整根向上顶起；弹簧在缸体下面，一头顶着缸体，一头顶着杆上的弹簧座
  ['进气门', '排气门'].forEach(function (n, i) {
    var vx = i ? VX : -VX, h = lift * open[n], yh = -505 - h, vg = svgEl(g, 'g', { 'data-part': n });
    var foot = -144 - h, seat = -244 - h;
    metalWire(vg, heatZigzag(vx, -330, seat, 16, 6), 3, true);
    svgEl(vg, 'path', { d: 'M ' + (vx - 4) + ' ' + (yh + 22) + ' V ' + foot + ' H ' + (vx + 4) + ' V ' + (yh + 22) + ' Z' }, 'bd-pm-valve');
    svgEl(vg, 'path', { d: 'M ' + (vx - 34) + ' ' + yh + ' H ' + (vx + 34) + ' L ' + (vx + 31) + ' ' + (yh + 6) + ' Q ' + (vx + 8) + ' ' + (yh + 12) + ' ' + (vx + 5) + ' ' + (yh + 30) +
      ' H ' + (vx - 5) + ' Q ' + (vx - 8) + ' ' + (yh + 12) + ' ' + (vx - 31) + ' ' + (yh + 6) + ' Z' }, 'bd-pm-valve');
    svgEl(vg, 'rect', { x: vx - 20, y: seat - 3, width: 40, height: 8, rx: 2 }, 'bd-pm-valve');
    svgEl(vg, 'rect', { x: vx - 12, y: foot - 2, width: 24, height: 6, rx: 2 }, 'bd-pm-valve');
  });
  var diesel = !!opts.diesel, plugName = diesel ? '喷油嘴' : '火花塞', plug = svgEl(g, 'g', { 'data-part': plugName });
  var tip = art(plug, diesel ? 'engine-injector' : 'engine-plug', 0, 0).anchors.tip;
  if (th >= 360 && th < 460) heatIgnite(g, tip, diesel);
  if (opts.arrows !== false) heatArrows(g, th, top, open);
  // 名称：锚点按教材图 14.1-3 的引线落点。汽缸指燃烧室中间、活塞顶上方的空白处，偏向名称一侧，和火花塞、排气门的引线错开
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; };
  var dir = opts.labels === 'left' ? -1 : 1;
  var anchors = { 汽缸: P([dir * 56, -546]), 进气门: P([-VX - 24, -505 - lift * open.进气门 + 3]), 排气门: P([VX + 24, -505 - lift * open.排气门 + 3]),
    活塞: P([opts.labels === 'right' ? 40 : -40, top + 80]) };
  // 连杆：杆身上离开曲轴平衡块（半径 92）、也不在活塞里的一点，尽量取杆身中间
  var rodAt = [pin[0] * 0.55, pin[1] + (py - pin[1]) * 0.45], gap = Infinity;
  for (var u = 0.1; u <= 0.9; u += 0.05) {
    var q = [pin[0] * (1 - u), pin[1] + (py - pin[1]) * u];
    if (Math.hypot(q[0], q[1]) > 104 && q[1] > top + 154 && Math.abs(u - 0.45) < gap) { gap = Math.abs(u - 0.45); rodAt = q; }
  }
  anchors.连杆 = P(rodAt);
  // 曲轴：落在半圆平衡块里（离轴 68，在虚线主轴颈外），平衡块在曲柄销的反方向。在背向曲柄销 ±70° 内取点：
  // 先要引线（从点水平引向名称一侧）不穿过连杆大头和杆身，再取最靠近名称一侧的
  var cw = opts.labels === 'right' ? 1 : -1, phi = Math.atan2(-pin[1], -pin[0]), best = null, bestHit = true;
  for (var d = -70; d <= 70; d += 5) {
    var c = [68 * Math.cos(phi + d * Math.PI / 180), 68 * Math.sin(phi + d * Math.PI / 180)];
    var big = Math.abs(c[1] - pin[1]) < 60 && cw * (pin[0] - c[0]) > -60;
    var k = (c[1] - pin[1]) / (py - pin[1]), shaft = k > 0 && k < 1 && cw * (pin[0] * (1 - k) - c[0]) > 0;
    var hit = big || shaft;
    if (!best || (bestHit && !hit) || (hit === bestHit && cw * c[0] > cw * best[0] + 1e-6)) { best = c; bestHit = hit; }
  }
  anchors.曲轴 = P(best);
  anchors[plugName] = P([12, -716]);
  var box = [x - 264 * s, y - 806 * s, x + 264 * s, y + 214 * s];
  var out = heatFinish(root, anchors, opts, box, { 进气门: 'left', 活塞: 'left', 曲轴: 'left', 汽缸: 'right', 火花塞: 'right', 喷油嘴: 'right', 排气门: 'right', 连杆: 'right' },
    opts.labels === 'left' ? { 排气门: 'right' } : opts.labels === 'right' ? { 进气门: 'left' } : null);
  out.angle = th;
  out.stroke = names[k] + '冲程';
  out.valves = { 进气门: open.进气门 > 0 ? '开' : '关', 排气门: open.排气门 > 0 ? '开' : '关' };
  if (k === 1 || k === 2) out.energy = k === 1 ? '机械能转化为内能' : '内能转化为机械能';
  out.piston = P([0, top]);
  out.pin = P(pin);
  return out;
}

// 内部：凸轮，桃形：基圆（半径 14，圆心是凸轮轴）、尖端的小圆（半径 5）和两条外公切线围成。(cx, cy) 是凸轮轴，deg 是尖端的方向（度，0 朝右、顺时针为正），
// h 是尖端比基圆高出的量（气门的最大升程）：尖端朝上时正好把气门顶到最高。
function heatCam(g, cx, cy, deg, h) {
  var R0 = 14, r = 5, c = R0 + h - r, q = deg * Math.PI / 180, b = Math.acos((R0 - r) / c);
  function pt(cx0, cy0, rr, a) { return (cx0 + rr * Math.cos(a)).toFixed(1) + ' ' + (cy0 + rr * Math.sin(a)).toFixed(1); }
  var nx = cx + c * Math.cos(q), ny = cy + c * Math.sin(q);
  var d = 'M ' + pt(cx, cy, R0, q + b) + ' A ' + R0 + ' ' + R0 + ' 0 1 1 ' + pt(cx, cy, R0, q - b) + ' L ' + pt(nx, ny, r, q - b) +
    ' A ' + r + ' ' + r + ' 0 0 1 ' + pt(nx, ny, r, q + b) + ' Z';
  svgEl(g, 'path', { d: d }, 'bd-pm-cam');
  svgEl(g, 'circle', { cx: cx, cy: cy, r: 4 }, 'bd-dot-wire');
}

// 内部：竖直的螺旋弹簧，画成左右来回的折线。从 y0 到 y1，半宽 w，n 圈。
function heatZigzag(cx, y0, y1, w, n) {
  var d = 'M ' + cx + ' ' + y0, step = (y1 - y0) / (2 * n);
  for (var i = 0; i < 2 * n; i++) d += ' L ' + (cx + (i % 2 ? w : -w)) + ' ' + (y0 + step * (i + 0.5)).toFixed(1);
  return d + ' L ' + cx + ' ' + y1;
}

// 内部：点火。汽油机在火花塞电极下画一圈放射的电火花，柴油机在喷嘴下画雾状柴油喷成的扇形。
function heatIgnite(g, tip, diesel) {
  if (diesel) {
    svgEl(g, 'path', { d: 'M ' + tip[0] + ' ' + tip[1] + ' L ' + (tip[0] - 46) + ' ' + (tip[1] + 40) + ' Q ' + tip[0] + ' ' + (tip[1] + 54) + ' ' + (tip[0] + 46) + ' ' + (tip[1] + 40) + ' Z' }, 'bd-pm-spray');
    return;
  }
  var d = '';
  for (var i = 0; i < 10; i++) {
    var q = Math.PI * (i + 0.5) / 10, c = Math.cos(q), sn = Math.sin(q);
    d += ' M ' + (tip[0] + 12 * c).toFixed(1) + ' ' + (tip[1] + 6 + 12 * sn).toFixed(1) + ' L ' + (tip[0] + 34 * c).toFixed(1) + ' ' + (tip[1] + 6 + 34 * sn).toFixed(1);
  }
  svgEl(g, 'path', { d: d }, 'bd-pm-spark');
  svgEl(g, 'circle', { cx: tip[0], cy: tip[1] + 6, r: 8 }, 'bd-pm-spark-core');
}

// 内部：方向箭头。活塞上画运动方向（在上、下止点附近不画），曲轴箱底画曲轴转向，进气门开时进气道里画进气，排气门开时排气道里画排气。
function heatArrows(g, th, top, open) {
  var r = th % 360;
  if (r > 4 && r < 176) heatArrow(g, 'M 0 ' + (top + 44) + ' V ' + (top + 70), 'bd-pm-arrow');
  if (r > 184 && r < 356) heatArrow(g, 'M 0 ' + (top + 88) + ' V ' + (top + 62), 'bd-pm-arrow');
  heatArrow(g, 'M 60 158 A 168 168 0 0 1 -60 158', 'bd-pm-arrow');
  if (open.进气门 > 0.15) heatArrow(g, 'M -250 -415 C -210 -415 -176 -440 -150 -470 Q -126 -500 -86 -520', 'bd-pm-arrow');
  if (open.排气门 > 0.15) heatArrow(g, 'M 86 -520 Q 126 -500 150 -470 C 176 -440 210 -415 250 -415', 'bd-pm-arrow');
}

// 内部：沿路径 d 画一支箭头，箭头在终点，方向取路径最后一段
function heatArrow(g, d, cls) {
  var p = svgEl(g, 'path', { d: d }, cls), n = p.getTotalLength(), e = p.getPointAtLength(n), b = p.getPointAtLength(Math.max(0, n - 12));
  var ux = e.x - b.x, uy = e.y - b.y, m = Math.hypot(ux, uy) || 1, L = 20, W = 11;
  ux /= m; uy /= m;
  svgEl(g, 'path', { d: 'M ' + (e.x + ux * 6).toFixed(1) + ' ' + (e.y + uy * 6).toFixed(1) + ' L ' + (e.x - ux * L - uy * W).toFixed(1) + ' ' + (e.y - uy * L + ux * W).toFixed(1) +
    ' L ' + (e.x - ux * L + uy * W).toFixed(1) + ' ' + (e.y - uy * L - ux * W).toFixed(1) + ' Z' }, cls + '-head');
}

// 内部：结构图收尾：登记 data-part 组、套高亮、用 callouts 画名称（横平竖直的引线）。sides 是教材里每个名称放的一侧；
// keep 是 labels 指定一侧时仍留在自己那侧的名称（{ 名称: 'left' / 'right' }）。
function heatFinish(root, anchors, opts, box, sides, keep) {
  var parts = {}, hl = opts.highlight || [], only = Array.isArray(opts.labels) ? opts.labels : null;
  var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null;
  [].forEach.call(root.querySelectorAll('[data-part]'), function (el) {
    var n = el.getAttribute('data-part');
    el.classList.add('bd-pm-part');
    if (hl.indexOf(n) >= 0) el.classList.add('bd-pm-focus');
    parts[n] = { anchor: anchors[n] };
    Object.defineProperty(parts[n], 'el', { value: el });
  });
  if (opts.labels) {
    var items = Object.keys(parts).filter(function (n) { return !only || only.indexOf(n) >= 0; }).map(function (n) { return { name: n, at: anchors[n], side: (keep && keep[n]) || one || sides[n] }; });
    var labs = callouts(root, items, box, { highlight: hl, hidden: opts.hidden, elbow: true });
    Object.keys(labs).forEach(function (n) { labs[n].classList.add('bd-pm-part'); Object.defineProperty(parts[n], 'label', { value: labs[n] }); });
  }
  return { parts: parts, box: box };
}
