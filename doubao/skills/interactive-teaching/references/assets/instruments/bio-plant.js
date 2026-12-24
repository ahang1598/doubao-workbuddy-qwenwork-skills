// @requires instruments/biology.js instruments/lab.js
/* 器材 · 生物 · 植物的生活与实验：sporePlant（藻类、苔藓、蕨类），seedGermination（种子萌发的过程），germinationJars（种子萌发的环境条件），
 * fruitFormation（受精与果实、种子的形成），starchLeafTest（绿叶在光下制造有机物），seedRespiration（种子的呼吸作用），woodlouseTray（光对鼠妇分布的影响）。
 * 依赖 biology.js 的 plantFinish、bioCurve 等公用函数和 lab.js 的玻璃仪器，接口同 flower、seed：scale、highlight、hidden、labels，
 * 每个结构一个 data-part 组，返回 { parts, box, ... }。实验装置的名称（甲、乙、瓶号、「关闭」「打开」）照教材直接写在图上，不受 labels 控制。 */

// —— 本文件的小工具（nbp 前缀） ——

var NBP_UID = 0;
function nbpId(pre) { return 'bd-nbp-' + pre + '-' + (++NBP_UID); }

// 裁剪路径：d 是 g 自己坐标里的路径，返回 clip-path 属性值。evenodd 为真时按奇偶规则（外框里挖掉一块，裁出「除去这块」的部分）
function nbpClip(g, d, evenodd) {
  var id = nbpId('clip'), cp = svgEl(g, 'clipPath', { id: id });
  svgEl(cp, 'path', evenodd ? { d: d, 'clip-rule': 'evenodd' } : { d: d });
  return 'url(#' + id + ')';
}

// 整图的两层组：root 放名称（画布坐标，字号不缩放），g 放图形（原点在 (x, y)，按 s 缩放）。P 把 g 里的点换成画布坐标。
function nbpStage(parent, x, y, s) {
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  return { root: root, g: g, P: function (p) { return [x + p[0] * s, y + p[1] * s]; } };
}

// 局部坐标的锚点表、外框换成画布坐标，交给 plantFinish
function nbpFinish(st, A, opts, box, groups, braced) {
  var anchors = {}, k;
  for (k in A) anchors[k] = st.P(A[k]);
  var a = st.P([box[0], box[1]]), b = st.P([box[2], box[3]]);
  return plantFinish(st.root, anchors, opts, [a[0], a[1], b[0], b[1]], (a[0] + b[0]) / 2, groups || {}, braced || []);
}

function nbpClamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
function nbpEase(u) { u = nbpClamp(u, 0, 1); return u * u * (3 - 2 * u); }

// 种子堆：在 cavity（路径）里、top 以下按六角形排满半径 r 的圆粒；缝隙铺暗一档的底色。boiled 为真时用煮熟种子的淡色。返回种子堆的 <g>。
function nbpSeedPile(g, cavity, box, top, r, boiled) {
  var pile = svgEl(g, 'g', { 'clip-path': nbpClip(g, cavity) });
  svgEl(pile, 'rect', { x: box[0], y: top + r, width: box[2] - box[0], height: box[3] - top - r }, boiled ? 'bd-nbp-seedbed-boiled' : 'bd-nbp-seedbed');
  var dy = r * Math.sqrt(3), row = 0, cls = boiled ? 'bd-nbp-seed-boiled' : 'bd-nbp-seed';
  for (var yy = box[3] - r * 0.5; yy > top + r * 0.4; yy -= dy, row++) {
    for (var xx = box[0] + (row % 2 ? r : 0); xx < box[2] + r; xx += 2 * r) svgEl(pile, 'circle', { cx: bioR(xx), cy: bioR(yy), r: r - 1 }, cls);
  }
  return pile;
}

// 玻璃导管：沿折线 pts 画，转角圆滑（半径 rr）。先画墨线再压管芯。
function nbpTube(g, pts, rr) {
  var d = 'M ' + bioPt(pts[0]);
  for (var i = 1; i < pts.length - 1; i++) {
    var p = pts[i], a = pts[i - 1], b = pts[i + 1];
    var la = Math.hypot(p[0] - a[0], p[1] - a[1]), lb = Math.hypot(b[0] - p[0], b[1] - p[1]), r = Math.min(rr, la / 2, lb / 2);
    var p1 = [p[0] - (p[0] - a[0]) / la * r, p[1] - (p[1] - a[1]) / la * r], p2 = [p[0] + (b[0] - p[0]) / lb * r, p[1] + (b[1] - p[1]) / lb * r];
    d += ' L ' + bioPt(p1) + ' Q ' + bioPt(p) + ' ' + bioPt(p2);
  }
  d += ' L ' + bioPt(pts[pts.length - 1]);
  svgEl(g, 'path', { d: d }, 'bd-nbp-tube-ink');
  svgEl(g, 'path', { d: d }, 'bd-nbp-tube');
  return d;
}

// 箭头：从 a 到 b 的粗线，b 端画三角箭头。cls 是线的类（默认焦点色的气体流向），箭头用 cls + '-head'
function nbpArrow(g, a, b, cls) {
  var ang = Math.atan2(b[1] - a[1], b[0] - a[0]), L = 22, W = 13;
  var e = [b[0] - Math.cos(ang) * L * 0.7, b[1] - Math.sin(ang) * L * 0.7];
  svgEl(g, 'path', { d: 'M ' + bioPt(a) + ' L ' + bioPt(e) }, cls || 'bd-nbp-flow');
  var l = [b[0] - Math.cos(ang) * L + Math.sin(ang) * W, b[1] - Math.sin(ang) * L - Math.cos(ang) * W];
  var r = [b[0] - Math.cos(ang) * L - Math.sin(ang) * W, b[1] - Math.sin(ang) * L + Math.cos(ang) * W];
  svgEl(g, 'path', { d: 'M ' + bioPt(b) + ' L ' + bioPt(l) + ' L ' + bioPt(r) + ' Z' }, (cls || 'bd-nbp-flow') + '-head');
}

// 竖直温度计：玻璃泡在 (x, yb)，刻度 lo 在 y0、hi 在 y1（y1 在上），每 1 °C 一格、每 5 °C 标数字。数字画在 root 的画布坐标里（P 换算），不随图缩放。
// g 是温度计的组（玻璃管、液柱、玻璃泡），刻度线画在 tg（组外面）：高亮时光圈只描玻璃管的外形，不包住刻度。
function nbpThermo(g, tg, root, P, x, yb, y0, y1, lo, hi, v) {
  var Y = function (t) { return y0 + (t - lo) / (hi - lo) * (y1 - y0); };
  var stem = 'M ' + (x - 7) + ' ' + (yb - 8) + ' V ' + (y1 - 30) + ' A 7 7 0 0 1 ' + (x + 7) + ' ' + (y1 - 30) + ' V ' + (yb - 8);
  svgEl(g, 'path', { d: stem }, 'bd-glass-fill');
  svgEl(g, 'rect', { x: x - 3, y: bioR(Y(nbpClamp(v, lo, hi))), width: 6, height: bioR(yb - Y(nbpClamp(v, lo, hi))) }, 'bd-dot-observe');
  svgEl(g, 'path', { d: stem }, 'bd-glass');
  svgEl(g, 'circle', { cx: x, cy: yb, r: 11 }, 'bd-dot-observe');
  svgEl(g, 'circle', { cx: x, cy: yb, r: 11 }, 'bd-glass');
  for (var t = lo; t <= hi; t++) {
    var major = (t - lo) % 5 === 0, yy = bioR(Y(t));
    svgEl(tg, 'line', { x1: x + 9, y1: yy, x2: x + (major ? 30 : 19), y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    if (major) { var q = P([x + 38, yy]); svgEl(root, 'text', { x: bioR(q[0]), y: bioR(q[1] + 9) }, 'bd-label bd-tick', String(t)); }
  }
  return Y(v);
}

// 一行字，画在画布坐标 p（中心对齐）
function nbpText(root, p, s, cls) {
  return svgEl(root, 'text', { x: bioR(p[0]), y: bioR(p[1]), 'text-anchor': 'middle' }, cls || 'bd-label', s);
}

// ======== 种子的呼吸作用 ========

// 种子的呼吸作用：人教版七上第三单元第五章第二节的三个演示实验。(x, y) 是桌面上装置的中心，scale 1 时约 560 宽、700 高。
// opts = { test（'heat' 暖水瓶插温度计，默认 | 'co2' 瓶中气体通入澄清的石灰水 | 'o2' 燃烧的蜡烛放入瓶中）,
//          seeds（[甲, 乙]：'germinating' 萌发的种子 | 'boiled' 煮熟的种子，默认 ['germinating', 'boiled']；co2 只有一个瓶，用 seeds[0]）,
//          t（heat：装瓶后的小时数，默认 24，萌发的种子一瓶温度升高；co2：打开阀门后的进度 0…1，石灰水逐渐变浑浊；o2：0 时两瓶塞着木塞，大于 0 时拔掉木塞、蜡烛放下去的进度 0…1）,
//          open（co2：阀门打开，往漏斗里注入清水，瓶内气体进入试管；默认关闭）, 以及共用 opts }。
// 结构：heat 暖水瓶、温度计、萌发的种子、煮熟的种子；co2 萌发的种子、棉花、阀门、澄清的石灰水；o2 蜡烛、萌发的种子、煮熟的种子。
// 只有萌发的种子进行呼吸作用：放热（温度升高）、放出二氧化碳（石灰水变浑浊）、消耗氧气（蜡烛熄灭）。煮熟的种子都没有变化。
// 另返回 temps（heat：[甲, 乙] 的温度 °C）、turbid（co2：浑浊程度 0…1）、burning（o2：[甲, 乙] 蜡烛是否还在燃烧）。
function seedRespiration(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, test = opts.test === 'co2' || opts.test === 'o2' ? opts.test : 'heat';
  var seeds = opts.seeds || ['germinating', 'boiled'], st = nbpStage(parent, x, y, s), g = st.g, A = {}, out;
  var live = function (i) { return seeds[i] !== 'boiled'; }, name = function (i) { return live(i) ? '萌发的种子' : '煮熟的种子'; };
  if (test === 'heat') {
    var hours = opts.t == null ? 24 : Math.max(0, +opts.t), temps = [];
    [-150, 150].forEach(function (cx, i) {
      var bg = svgEl(g, 'g', { 'data-part': '暖水瓶' }), look = art(bg, 'nbp-thermos', cx, 0);
      var cavity = 'M ' + cx + ' -51 C ' + (cx + 38) + ' -51 ' + (cx + 61) + ' -62 ' + (cx + 61) + ' -88 V -294 C ' + (cx + 61) + ' -317 ' + (cx + 38) + ' -328 ' + (cx + 21) + ' -340 V -394 H ' + (cx - 21) +
        ' V -340 C ' + (cx - 38) + ' -328 ' + (cx - 61) + ' -317 ' + (cx - 61) + ' -294 V -88 C ' + (cx - 61) + ' -62 ' + (cx - 38) + ' -51 ' + cx + ' -51 Z';
      nbpSeedPile(svgEl(g, 'g', { 'data-part': name(i) }), cavity, [cx - 62, -340, cx + 62, -50], look.anchors.fill[1], 9, !live(i));
      var T = 20 + (live(i) ? 9 * (1 - Math.exp(-hours / 12)) : 0);
      temps.push(Math.round(T * 10) / 10);
      nbpThermo(svgEl(g, 'g', { 'data-part': '温度计' }), svgEl(g, 'g', {}), st.root, st.P, cx, -214, -450, -650, 15, 35, T);
      look.front();
      nbpText(st.root, st.P([cx, 50]), i ? '乙' : '甲');
      A[name(i)] = [cx - 30, -150]; A[name(i) + '.右'] = [cx + 30, -150];
    });
    A['暖水瓶'] = [-238, -200]; A['暖水瓶.右'] = [238, -200]; A['温度计'] = [-150, -560]; A['温度计.左'] = [-150, -560];
    out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '温度计': 'left' } }), [-250, -680, 250, 20]);
    out.temps = temps;
    return out;
  }
  if (test === 'co2') {
    var open = !!opts.open, u = open ? nbpClamp(opts.t == null ? 1 : +opts.t, 0, 1) : 0, gas = live(0);
    var bx = 70, tx = -250, body = 'M ' + (bx - 70) + ' -350 V -320 C ' + (bx - 70) + ' -302 ' + (bx - 120) + ' -298 ' + (bx - 120) + ' -264 V -18 Q ' + (bx - 120) + ' 0 ' + (bx - 102) + ' 0 H ' + (bx + 102) +
      ' Q ' + (bx + 120) + ' 0 ' + (bx + 120) + ' -18 V -264 C ' + (bx + 120) + ' -298 ' + (bx + 70) + ' -302 ' + (bx + 70) + ' -320 V -350 Z';
    var bottle = art(svgEl(g, 'g', {}), 'nbp-bottle', bx, 0);
    nbpSeedPile(svgEl(g, 'g', { 'data-part': name(0) }), body, [bx - 120, -300, bx + 120, 0], -220, 11, !gas);
    if (u > 0) {   // 注入的清水沉到瓶底，把瓶里的气体挤出去
      var wl = -16 - 90 * u;
      svgEl(svgEl(g, 'g', { 'clip-path': nbpClip(g, body) }), 'rect', { x: bx - 120, y: bioR(wl), width: 240, height: bioR(-wl) }, 'bd-nbp-water');
    }
    // 长颈漏斗：颈伸到种子里，漏斗口里塞棉花
    var fx = bx + 34, apex = -520;
    nbpTube(g, [[fx, -150], [fx, apex]], 0);
    var cone = 'M ' + (fx - 66) + ' ' + (apex - 82) + ' L ' + (fx - 8) + ' ' + apex + ' H ' + (fx + 8) + ' L ' + (fx + 66) + ' ' + (apex - 82) + ' Z';
    svgEl(g, 'path', { d: cone }, 'bd-glass-fill');
    if (u > 0 && u < 1) svgEl(svgEl(g, 'g', { 'clip-path': nbpClip(g, cone) }), 'rect', { x: fx - 70, y: apex - 40, width: 140, height: 40 }, 'bd-nbp-water');
    svgEl(g, 'path', { d: cone }, 'bd-glass');
    var cot = svgEl(g, 'g', { 'data-part': '棉花' });
    svgEl(cot, 'path', { d: bioCurve([[fx - 16, apex - 8], [fx - 20, apex - 24], [fx - 8, apex - 34], [fx + 6, apex - 32], [fx + 20, apex - 24], [fx + 16, apex - 8], [fx, apex - 2]], true) }, 'bd-nbp-cotton');
    // 导管：从瓶里经木塞上去，横过来接阀门，再下到试管的石灰水里
    var gx = bx - 36, ty = -470, outlet = -70;
    nbpTube(g, [[gx, -300], [gx, ty], [tx, ty], [tx, outlet]], 26);
    art(g, 'nbp-cork', bx, 0);   // 木塞下半段塞在瓶颈里，瓶的前层（瓶颈轮廓、瓶口外沿）压在它上面
    bottle.front();
    // 阀门：手柄和导管平行是打开，垂直是关闭
    var vx = (gx + tx) / 2, vg = svgEl(g, 'g', { 'data-part': '阀门' });
    svgEl(vg, 'rect', { x: vx - 13, y: ty - 16, width: 26, height: 32, rx: 5 }, 'bd-nbp-valve');
    svgEl(vg, 'rect', open ? { x: vx - 30, y: ty - 26, width: 60, height: 9, rx: 4 } : { x: vx - 4.5, y: ty - 58, width: 9, height: 44, rx: 4 }, 'bd-nbp-valve');
    nbpText(st.root, st.P([vx, ty - 74]), open ? '打开' : '关闭');
    // 试管和石灰水；浑浊程度随打开后的进度增加（只有萌发的种子放出二氧化碳）
    var turbid = gas ? nbpEase(u * 1.25) : 0, lg = svgEl(g, 'g', { 'data-part': '澄清的石灰水' });
    var tt = testTube(lg, tx, -300, { length: 280, fill: 0.62, liquidCls: 'bd-nbp-lime' });
    if (turbid > 0) {
      var inner = 'M ' + (tx - 20) + ' ' + bioR(tt.surface) + ' V ' + (-300 + 280 - 22) + ' A 20 20 0 0 0 ' + (tx + 20) + ' ' + (-300 + 280 - 22) + ' V ' + bioR(tt.surface) + ' Z';
      svgEl(lg, 'path', { d: inner, style: 'fill-opacity: ' + bioR(turbid) }, 'bd-nbp-milky');
    }
    nbpTube(g, [[tx, ty + 40], [tx, outlet]], 0);
    if (u > 0 && u < 1) {   // 气泡从导管口冒出
      for (var k = 0; k < 3; k++) {
        var by = outlet - 14 - ((u * 400 + k * 46) % 130);
        if (by > tt.surface + 10) svgEl(g, 'circle', { cx: tx + (k % 2 ? 6 : -6), cy: bioR(by), r: 5 }, 'bd-nbp-bubble');
      }
      nbpArrow(g, [tx - 44, ty + 30], [tx - 44, ty + 120]);
    }
    A[name(0)] = [bx + 70, -100]; A['棉花'] = [fx + 12, apex - 20]; A['阀门'] = [vx - 14, ty - 14]; A['阀门.左'] = [vx - 14, ty - 14];
    A['澄清的石灰水'] = [tx - 10, -80]; A['澄清的石灰水.左'] = [tx - 10, -80];
    out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '阀门': 'left', '澄清的石灰水': 'left', '棉花': 'right' } }), [tx - 40, -620, bx + 140, 10]);
    out.turbid = Math.round(turbid * 100) / 100;
    return out;
  }
  // o2：两个广口瓶。t = 0 时用木塞塞紧（放一昼夜）；t > 0 时打开木塞，燃烧的蜡烛用铁丝吊着放进瓶里
  var v = nbpClamp(opts.t == null ? 1 : +opts.t, 0, 1), burning = [];   // burning：t = 0 时还没放蜡烛，记作 true
  [-150, 150].forEach(function (cx, i) {
    var bs = svgEl(g, 'g', { transform: 'translate(' + cx + ',0) scale(0.8)' });
    var bt = art(bs, 'nbp-bottle', 0, 0);
    var body = 'M -70 -350 V -320 C -70 -302 -120 -298 -120 -264 V -18 Q -120 0 -102 0 H 102 Q 120 0 120 -18 V -264 C 120 -298 70 -302 70 -320 V -350 Z';
    nbpSeedPile(svgEl(bs, 'g', { 'data-part': name(i) }), body, [-120, -300, 120, 0], -200, 11, !live(i));
    // 蜡烛：底在 yc（瓶的坐标），t 0 时在瓶口上方，0.5 时到瓶中种子上方
    if (v <= 0) {
      art(bs, 'nbp-cork', 0, 0);
      burning.push(true);
      bt.front();
      nbpText(st.root, st.P([cx, 50]), i ? '乙' : '甲');
      A[name(i)] = [cx - 50, -80]; A[name(i) + '.右'] = [cx + 50, -80];
      return;
    }
    var yc = -470 + 230 * nbpEase(v * 2), cg = svgEl(bs, 'g', { 'data-part': '蜡烛' });
    var out2 = live(i) && v > 0.5, k = out2 ? 1 - nbpEase((v - 0.5) / 0.25) : 1;
    metalWire(cg, 'M -22 ' + bioR(yc + 4) + ' H 22 M 22 ' + bioR(yc + 4) + ' V ' + bioR(-520) + ' L 70 -580', 3);
    svgEl(cg, 'rect', { x: -12, y: bioR(yc - 52), width: 24, height: 52, rx: 3 }, 'bd-wax');
    svgEl(cg, 'path', { d: 'M 0 ' + bioR(yc - 52) + ' V ' + bioR(yc - 60) }, 'bd-ink bd-thin');
    if (k > 0.05) art(cg, 'flame', 0, yc - 58, { scale: 0.62 * k });
    else [[-6, 0], [8, 10]].forEach(function (q) {
      svgEl(cg, 'path', { d: 'M ' + q[0] + ' ' + bioR(yc - 66) + ' C ' + (q[0] - 14) + ' ' + bioR(yc - 90) + ' ' + (q[0] + 14) + ' ' + bioR(yc - 104 - q[1]) + ' ' + q[0] + ' ' + bioR(yc - 130 - q[1]) }, 'bd-nbp-smoke');
    });
    burning.push(k > 0.05);
    bt.front();
    nbpText(st.root, st.P([cx, 50]), i ? '乙' : '甲');
    A[name(i)] = [cx - 50, -80]; A[name(i) + '.右'] = [cx + 50, -80];
  });
  A['蜡烛'] = [150, (-470 + 230 * nbpEase(v * 2) - 26) * 0.8]; A['蜡烛.左'] = [-150, (-470 + 230 * nbpEase(v * 2) - 26) * 0.8];
  out = nbpFinish(st, A, bioWith(opts, { elbow: true }), [-250, -480, 250, 20]);
  out.burning = burning;
  return out;
}

// ======== 种子萌发的环境条件 ========

// 种子萌发的环境条件：人教版七上第三单元第二章第一节［探究］。罐头瓶放倒，瓶底垫餐巾纸，各撒 10 粒种子，过几天看哪个瓶里的种子长成了幼苗。
// (x, y) 是一排容器在桌面上的中点。罐头瓶 scale 1 时每个约 310 宽、190 高，相邻间隔 340；培养皿每个约 300 宽，间隔 340。
// opts = { jars（每个容器的条件，从左到右：{ water: 0 不洒水 | 1 洒少量水使纸潮湿 | 2 加水淹没种子, temp: 'room' 室温（默认）| 'cold' 放进冰箱, acid: true 用「酸雨」浸润 }；
//            默认教材四个瓶：1 号不洒水，2 号洒少量水，3 号洒少量水放进冰箱，4 号加水淹没种子）,
//          vessel（'jar' 罐头瓶，默认 | 'dish' 培养皿：铺湿滤纸，数萌发的种子算发芽率，或一皿清水、一皿「酸雨」对照）,
//          seeds（每个容器的种子粒数，默认 10）, t（天数，默认 0：只有水分适量、温度适宜、空气充足的种子萌发，第 2 天起陆续萌发，到第 8 天长成幼苗）,
//          rate（条件都满足时最终萌发的比例，默认 0.9：总有少数种子的胚已死亡或在休眠）, 以及共用 opts }。
// 瓶号写在瓶上的标签纸上；冰箱里的瓶画在冰箱格里；培养皿有「酸雨」时在皿下写「清水」「“酸雨”」。
// 结构：罐头瓶（培养皿）、餐巾纸（滤纸）、种子、幼苗（培养皿里是胚根；有萌发的种子时才有）、水（有淹没种子的瓶时）。名称引到第一个画了这个结构的容器上；
// 罐头瓶里的「幼苗」不在最左一个瓶时，名称写在那个瓶的上方，引线从幼苗竖直向上再横折，不穿过别的瓶。
// 另返回 germinated（各容器已萌发的粒数）、vessels（各容器中心 [x, y]）。
function germinationJars(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, dish = opts.vessel === 'dish', st = nbpStage(parent, x, y, s), g = st.g, A = {};
  var jars = opts.jars || [{ water: 0 }, { water: 1 }, { water: 1, temp: 'cold' }, { water: 2 }];
  var n = Math.max(1, Math.round(opts.seeds || 10)), t = Math.max(0, +opts.t || 0), rate = opts.rate == null ? 0.9 : nbpClamp(+opts.rate, 0, 1);
  var acidAny = jars.some(function (c) { return c.acid; }), counts = [], centers = [], sproutJar = -1, sproutTop = null;
  var keep = function (k, p) { if (!A[k]) A[k] = p; };
  var pos = dish ? nbpScatter(n) : [];
  if (!dish) for (var i = 0; i < n; i++) pos.push([-112 + 204 * i / Math.max(1, n - 1), i % 2 ? -40 : -45]);
  jars.forEach(function (c, j) {
    var cx = (j - (jars.length - 1) / 2) * 340, ok = c.water === 1 && c.temp !== 'cold' && !c.acid, cnt = 0;
    var vg = svgEl(g, 'g', { transform: 'translate(' + cx + ',0)' });
    if (!dish && c.temp === 'cold') {
      svgEl(vg, 'rect', { x: -170, y: -250, width: 346, height: 262, rx: 10 }, 'bd-nbp-fridge');
      nbpText(st.root, st.P([cx - 120, -212]), '冰箱');
    }
    var look = art(svgEl(vg, 'g', { 'data-part': dish ? '培养皿' : '罐头瓶' }), dish ? 'nbp-dish' : 'nbp-jar', 0, 0);
    keep(dish ? '培养皿' : '罐头瓶', [cx - 150, dish ? -40 : -100]);
    var wet = c.water >= 1, paper = svgEl(vg, 'g', { 'data-part': dish ? '滤纸' : '餐巾纸' });
    if (dish) svgEl(paper, 'ellipse', { cx: 0, cy: -46, rx: 136, ry: 44 }, wet ? 'bd-nbp-paper-wet' : 'bd-nbp-paper');
    else svgEl(paper, 'path', { d: 'M -134 -20 L -124 -36 H 96 L 106 -20 Z' }, wet ? 'bd-nbp-paper-wet' : 'bd-nbp-paper');
    keep(dish ? '滤纸' : '餐巾纸', [cx + (dish ? 110 : 80), dish ? -40 : -28]);
    var yg = null, top = null;
    pos.forEach(function (p, i) {
      var day = 2 + ((i * 7) % 10) / 10 * 2.2, alive = ((i * 3) % 10) < Math.round(rate * 10), gr = ok && alive ? nbpClamp((t - day) / 4, 0, 1) : 0;
      if (ok && alive && t >= day) cnt++;
      if (gr > 0) {
        if (!yg) yg = svgEl(vg, 'g', { 'data-part': dish ? '胚根' : '幼苗' });
        var tip = nbpSprout(yg, p, gr, dish, i);
        if (dish) keep('胚根', [cx + p[0] + 14 * (i % 2 ? -1 : 1), p[1] + 8]);
        else if (!top || tip[1] < top[1]) top = tip;
      }
    });
    if (top && sproutJar < 0) { sproutJar = j; sproutTop = [cx + top[0], top[1]]; A['幼苗'] = sproutTop; }
    // 种子画在幼苗茎的下端上面：每粒豆子都看得见，茎从豆子里长出
    var sg = svgEl(vg, 'g', { 'data-part': '种子' });
    pos.forEach(function (p, i) {
      var at = { cx: bioR(p[0]), cy: bioR(p[1]), rx: dish ? 9 : 7.5, ry: dish ? 6.5 : 6 };
      if (dish) at.transform = 'rotate(' + ((i * 47) % 60 - 30) + ' ' + at.cx + ' ' + at.cy + ')';   // 皿里的种子朝向各不相同
      svgEl(sg, 'ellipse', at, 'bd-nbp-bean');
    });
    keep('种子', [cx + pos[0][0], pos[0][1]]);
    if (c.water === 2) {
      var wg = svgEl(vg, 'g', { 'data-part': '水' });
      if (dish) svgEl(wg, 'ellipse', { cx: 0, cy: -46, rx: 140, ry: 46 }, 'bd-nbp-water');
      else svgEl(svgEl(wg, 'g', { 'clip-path': nbpClip(vg, 'M 96 -186 H -120 Q -150 -186 -150 -156 V -44 Q -150 -14 -120 -14 H 96 C 110 -14 118 -24 118 -34 V -166 C 118 -176 110 -186 96 -186 Z') }), 'rect', { x: -150, y: -96, width: 270, height: 96 }, 'bd-nbp-water');
      keep('水', [cx + 60, -80]);
    }
    look.front();
    if (!dish) { var tg = look.anchors.tag; nbpText(st.root, st.P([cx + tg[0], tg[1] + 12]), String(c.label || j + 1)); }
    else if (acidAny) nbpText(st.root, st.P([cx, 70]), c.label || (c.acid ? '“酸雨”' : '清水'));
    counts.push(cnt); centers.push(st.P([cx, dish ? -46 : -100]));
  });
  var half = (jars.length - 1) / 2 * 340 + 180, box = [-half, dish ? -110 : -260, half, dish ? 20 : 12];
  // 幼苗的名称在它的瓶子上方（瓶子不在最左边时），其余名称照常排在两侧
  var above = !dish && sproutJar > 0 && opts.labels && !Array.isArray(opts.labels) && opts.labels !== 'left' && opts.labels !== 'right', o2 = opts;
  if (above) o2 = bioWith(opts, { labels: Object.keys(A).filter(function (k) { return k !== '幼苗'; }) });
  var out = nbpFinish(st, A, bioWith(o2, { elbow: true }), box);
  if (above) nbpTopLabel(st, out, '幼苗', sproutTop, -222, opts);
  out.germinated = counts;
  out.vessels = centers;
  return out;
}

// 培养皿里的种子位置：在滤纸的椭圆里不规则地散开，彼此不重叠（相邻两粒的中心横向至少 22、纵向至少 15 才算分开）。位置由固定的伪随机数算出，每次一样。
function nbpScatter(n) {
  var out = [], seed = 7, rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (var k = 0; k < 4000 && out.length < n; k++) {
    var p = [(rnd() * 2 - 1) * 116, -46 + (rnd() * 2 - 1) * 32];
    if (Math.pow(p[0] / 116, 2) + Math.pow((p[1] + 46) / 32, 2) > 1) continue;
    if (out.every(function (q) { return Math.pow((p[0] - q[0]) / 22, 2) + Math.pow((p[1] - q[1]) / 15, 2) >= 1; })) out.push(p);
  }
  return out;
}

// 一个名称写在结构上方：引线从 at 竖直向上到 yTop（g 的坐标），再横折向右到名称。和 callouts 的名称一样能高亮、换成空白框，并登记为这个结构的名称。
function nbpTopLabel(st, out, name, at, yTop, opts) {
  var hl = (opts.highlight || []).indexOf(name) >= 0, blank = (opts.hidden || []).indexOf(name) >= 0;
  var a = st.P(at), yy = st.P([0, yTop])[1], tx = a[0] + 40;
  var cg = svgEl(st.root, 'g', { 'data-part': name }, 'bd-callout bd-bio-part' + (hl ? ' bd-callout-focus bd-bio-focus' : ''));
  var d = 'M ' + bioPt(a) + ' V ' + bioR(yy) + ' H ' + bioR(tx - 10);
  svgEl(cg, 'path', { d: d }, 'bd-callout-halo');
  svgEl(cg, 'path', { d: d }, 'bd-callout-line');
  svgEl(cg, 'circle', { cx: bioR(a[0]), cy: bioR(a[1]), r: 6 }, 'bd-callout-dot');
  if (blank) svgEl(cg, 'rect', { x: bioR(tx), y: bioR(yy - 24), width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
  else {
    var tag = hl ? svgEl(cg, 'rect', { y: bioR(yy - 26), height: 52, rx: 8 }, 'bd-callout-tag') : null;
    var tt = svgEl(cg, 'text', { x: bioR(tx), y: bioR(yy + 11), 'text-anchor': 'start' }, 'bd-label', name);
    if (tag) { var w = textWidth(tt, 32 * name.length) + 24; tag.setAttribute('x', bioR(tx - 12)); tag.setAttribute('width', bioR(w)); }
  }
  if (out.parts[name]) Object.defineProperty(out.parts[name], 'label', { value: cg });
}

// 一粒萌发的种子：p 是种子中心，gr 是生长程度 0…1。先长出胚根（贴着纸面弯向一侧），罐头瓶里随后胚轴向上伸长、顶着两片子叶长成幼苗；培养皿里只画胚根。
// 茎和根是细的浅色带子（填色加细墨线），下端连着种子。i 是种子的序号：胚根左右交替，幼苗高矮、朝向错开，相邻两株的子叶不在同一高度。返回幼苗顶端（子叶处）的点。
function nbpSprout(g, p, gr, dish, i) {
  var d0 = dish && i % 2 ? -1 : 1, rl = d0 * (8 + (dish ? 14 : 20) * Math.min(1, gr * 2));
  svgEl(g, 'path', { d: nbpRibbon(nbpQuadPts(p, [p[0] + d0 * 4, p[1] + 9], [p[0] + rl, p[1] + 8], 8), 4, 1.5) }, 'bd-nbp-radicle');
  if (dish || gr < 0.25) return p;
  var u = (gr - 0.25) / 0.75, f = 0.5 + 0.5 * ((i * 7) % 5) / 4, h = (14 + 60 * u) * f, lean = ((i % 3) - 1) * 6 * u;
  var top = [p[0] + lean, p[1] - h], stem = nbpQuadPts([p[0], p[1] - 2], [p[0] - lean * 0.3, p[1] - h * 0.55], top, 10);
  svgEl(g, 'path', { d: nbpRibbon(stem, 4.5, 3.5) }, 'bd-nbp-sprout');
  var L = 5 + 4 * u;
  [-1, 1].forEach(function (d) {
    var a = top, b = [top[0] + d * L * 1.6, top[1] - L * 0.6];
    svgEl(g, 'path', { d: 'M ' + bioPt(a) + ' Q ' + bioR(a[0] + d * L * 0.4) + ' ' + bioR(a[1] - L * 1.1) + ' ' + bioPt(b) + ' Q ' + bioR(a[0] + d * L * 1.1) + ' ' + bioR(a[1] + L * 0.2) + ' ' + bioPt(a) + ' Z' }, 'bd-nbp-coty');
  });
  return [top[0], top[1] - L * 0.5];
}

// ======== 光对鼠妇分布的影响 ========

// 鼠妇探究装置：人教版七上第一单元第二章第一节［探究］「实验装置图」。铁盘里铺一层湿土，以横轴中线为界，后一半盖纸板、前一半盖玻璃板，两侧各放等量鼠妇。
// 斜二测，从前上方看（与教材同一视角）。(x, y) 是铁盘前面底边中点，scale 1 时约 760 宽、360 高。
// opts = { variable（'light' 光照，默认：一半阴暗、一半明亮，土都是湿的 | 'moisture' 水分：两半都盖玻璃板，一半湿土、一半干土）,
//          cover（light：纸板盖在哪一半，'back' 后一半，默认 | 'front' 前一半）, wet（moisture：湿土在哪一半，'back' 默认 | 'front'）,
//          count（鼠妇只数，默认 10，两半各一半）, t（0…1：开始时两半各放一半，鼠妇陆续爬到阴暗、潮湿的一半，1 时都在那一半）, 以及共用 opts }。
// 纸板盖住的一半整体压暗（只降低亮度，不改变土的颜色），鼠妇画在压暗的一层上面，两半各有几只一眼看得清；教材图上的纸板不透明。
// 两半的土都是同一种湿土的颜色（光照实验只改变光），水分实验才分干土和湿土。鼠妇都在土面以内，离盘壁和中线留出半个身长，彼此不重叠。
// 结构：铁盘、湿土（moisture 时另有干土）、纸板（light 时）、玻璃板、鼠妇。
// 另返回 count（各一半的只数：light 为 { 阴暗, 明亮 }，moisture 为 { 湿土, 干土 }，页面每隔一段时间读一次填表）、mid（中线两端的画布坐标）。
function woodlouseTray(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, moist = opts.variable === 'moisture', st = nbpStage(parent, x, y, s), g = st.g, A = {};
  var good = (moist ? opts.wet : opts.cover) === 'front' ? 'front' : 'back';   // 鼠妇喜欢的一半
  var n = Math.max(0, Math.round(opts.count == null ? 10 : +opts.count)), t = nbpClamp(+opts.t || 0, 0, 1);
  var P = function (u, w, dz) { return [-260 + 520 * u + 100 * w, -50 - 220 * w + (dz || 0)]; };
  var quad = function (u0, u1, w0, w1, dz) { return bioPoly([P(u0, w0, dz), P(u1, w0, dz), P(u1, w1, dz), P(u0, w1, dz)]) + ' Z'; };
  var look = art(svgEl(g, 'g', { 'data-part': '铁盘' }), 'nbp-tray', 0, 0);
  // 土面比盘沿低 20，裁在盘内
  var soil = svgEl(g, 'g', { 'clip-path': nbpClip(g, quad(0.025, 0.975, 0.06, 0.94)) }), half = function (side) { return side === 'back' ? [0.5, 1] : [0, 0.5]; };
  ['back', 'front'].forEach(function (side) {
    var dry = moist && side !== good, h = half(side);
    svgEl(svgEl(soil, 'g', { 'data-part': dry ? '干土' : '湿土' }), 'path', { d: quad(0, 1, h[0], h[1], 20) }, dry ? 'bd-nbp-soil-dry' : 'bd-nbp-soil');
  });
  A['湿土'] = P(0.06, good === 'back' ? 0.56 : 0.44, 20);
  if (moist) A['干土'] = P(0.06, good === 'back' ? 0.44 : 0.56, 20);
  // 鼠妇：开始时两半各一半，排成错开的两行；不在适宜一半的陆续爬过中线
  // 一半里的 m 个位置：排成两三行，行间错开；u 是左右、w 是前后（盘面坐标）。u 在 0.1…0.9；土面比盖板低 20，看上去往前挪了，所以后一半的 w 从 0.7 起，前一半到 0.38 止，从前上方看鼠妇都不压在中线和盘壁上
  var lay = function (m, side) {
    var w0 = side === 'back' ? 0.7 : 0.2, w1 = side === 'back' ? 0.86 : 0.38, rows = m > 12 ? 3 : m > 1 ? 2 : 1, out = [], base = Math.floor(m / rows), extra = m % rows;
    for (var r = 0, i = 0; r < rows; r++) {
      var c = base + (r < extra ? 1 : 0), sh = rows > 1 && c > 1 ? (r % 2 ? 1 : -1) * 0.18 / (c - 1) : 0;   // 相邻两行错开半个间距
      for (var j = 0; j < c; j++, i++) out.push([0.14 + 0.72 * (c > 1 ? j / (c - 1) : 0.5) + sh, w0 + (w1 - w0) * (rows > 1 ? r / (rows - 1) : 0.5)]);
    }
    return out;
  };
  var bad = good === 'back' ? 'front' : 'back', m0 = Math.ceil(n / 2), m1 = n - m0, slots = lay(n, good), from = lay(m1, bad), lice = [], inGood = 0, k;
  for (k = 0; k < m0; k++) lice.push({ a: slots[Math.min(n - 1, 2 * k)], b: null });
  for (k = 0; k < m1; k++) {
    var t0 = 0.08 + 0.62 * (m1 > 1 ? k / (m1 - 1) : 0);
    lice.push({ a: from[k], b: slots[2 * k + 1], u: nbpEase((t - t0) / 0.28) });
  }
  look.front();
  // 盖板：比铁盘大一圈，搭在盘沿上。纸板一半先铺一层中性的暗色（压暗，不改色相），玻璃板一半铺很淡的玻璃色；鼠妇画在上面看得清，最后描板的轮廓
  var plates = [];
  ['back', 'front'].forEach(function (side) {
    var board = !moist && side === good, w0 = side === 'back' ? 0.5 : -0.16, w1 = side === 'back' ? 1.14 : 0.5;
    var pg = svgEl(g, 'g', { 'data-part': board ? '纸板' : '玻璃板' }), d = quad(-0.08, 1.08, w0, w1, -4);
    svgEl(pg, 'path', { d: d }, board ? 'bd-nbp-board' : 'bd-nbp-glass');
    plates.push({ g: pg, d: d, board: board, w0: w0 });
    A[board ? '纸板' : '玻璃板'] = P(board ? 1.02 : -0.04, (w0 + w1) / 2, -4);
  });
  var lg = svgEl(g, 'g', { 'data-part': '鼠妇' }), placed = lice.map(function (L, i) {
    var p = L.b ? [L.a[0] + (L.b[0] - L.a[0]) * L.u, L.a[1] + (L.b[1] - L.a[1]) * L.u] : L.a;
    var dir = L.b && L.u > 0 && L.u < 1 ? Math.atan2(P(L.b[0], L.b[1])[1] - P(L.a[0], L.a[1])[1], P(L.b[0], L.b[1])[0] - P(L.a[0], L.a[1])[0]) : [0.3, 2.9, -0.25, 3.4, 0.15, 2.7][i % 6];
    if ((p[1] >= 0.5) === (good === 'back')) inGood++;
    return { p: p, dir: dir };
  }).sort(function (q, r) { return r.p[1] - q.p[1]; });
  placed.forEach(function (q) { nbpLouse(lg, P(q.p[0], q.p[1], 20), q.dir); });
  if (placed.length) A['鼠妇'] = P(placed[placed.length - 1].p[0], placed[placed.length - 1].p[1], 20);
  plates.forEach(function (q) {
    svgEl(q.g, 'path', { d: q.d }, q.board ? 'bd-nbp-board-line' : 'bd-nbp-plate-line');
    if (!q.board && q.w0 < 0) shine(q.g, bioPoly([P(0.02, q.w0 + 0.12, -4), P(0.2, q.w0 + 0.12, -4)]), 5);
  });
  var a0 = P(-0.08, 0.5, -4), a1 = P(1.08, 0.5, -4), sides = { '铁盘': 'left' };
  A['铁盘'] = [-250, -24];
  var out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: sides }), [-310, -300, 410, 10]);
  var cnt = {};
  cnt[moist ? '湿土' : '阴暗'] = inGood; cnt[moist ? '干土' : '明亮'] = n - inGood;
  out.count = cnt;
  out.mid = [st.P(a0), st.P(a1)];
  return out;
}

// 一只鼠妇（俯视）：c 是身体中心，dir 是头的朝向（弧度）。身体是背面隆起的长卵圆形，背上七道横纹分节；头小，嵌在第一节下面，只露出前缘；
// 一对触角从头前向前伸、稍向外弯；尾端一对很短的尾肢。
function nbpLouse(g, c, dir) {
  var lg = svgEl(g, 'g', { transform: 'translate(' + bioR(c[0]) + ',' + bioR(c[1]) + ') rotate(' + bioR(dir * 180 / Math.PI) + ')' });
  svgEl(lg, 'path', { d: 'M 20 -2.5 Q 27 -4 33 -8 M 20 2.5 Q 27 4 33 8 M -18 -3 L -23 -4.5 M -18 3 L -23 4.5' }, 'bd-nbp-louse-leg');
  svgEl(lg, 'ellipse', { cx: 18, cy: 0, rx: 4, ry: 5 }, 'bd-nbp-louse');
  svgEl(lg, 'ellipse', { cx: 0, cy: 0, rx: 19, ry: 10.5 }, 'bd-nbp-louse');
  for (var i = -3; i <= 3; i++) {
    var xx = i * 4.6 + 1, hh = 10.5 * Math.sqrt(1 - Math.pow(xx / 19, 2)) - 1.5;
    svgEl(lg, 'path', { d: 'M ' + bioR(xx) + ' ' + bioR(-hh) + ' Q ' + bioR(xx + 2) + ' 0 ' + bioR(xx) + ' ' + bioR(hh) }, 'bd-nbp-louse-seg');
  }
}

// ======== 种子萌发的过程 ========

// 沿折线 pts 的一条带子（根、胚轴、叶柄）：宽度从 w0 线性变到 w1，两端平头；w1 为 0 时是尖头。返回闭合路径。
function nbpRibbon(pts, w0, w1) {
  return nbpBand(pts, function (u) { return w0 + (w1 - w0) * u; }).d;
}

// 同上，宽度按沿线长度的比例 u（0…1）由 wf(u) 给出。返回 { d（闭合路径）, L, R（两条边的点）}：只描两条边、不描端头时用 L、R。
function nbpBand(pts, wf) {
  var L = [], R = [], n = pts.length, line = bioMeasure(pts);
  for (var i = 0; i < n; i++) {
    var a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
    var w = wf(line.len ? line.cum[i] / line.len : 0) / 2, nx = -dy / m * w, ny = dx / m * w;
    L.push([pts[i][0] + nx, pts[i][1] + ny]); R.push([pts[i][0] - nx, pts[i][1] - ny]);
  }
  return { d: bioPoly(L.concat(R.slice().reverse())) + ' Z', L: L, R: R };
}

// 二次贝塞尔 a → c → b 上均匀取 k + 1 个点
function nbpQuadPts(a, c, b, k) {
  var out = [];
  for (var i = 0; i <= k; i++) { var u = i / k, v = 1 - u; out.push([v * v * a[0] + 2 * u * v * c[0] + u * u * b[0], v * v * a[1] + 2 * u * v * c[1] + u * u * b[1]]); }
  return out;
}

// 一条根：从 p0 沿方向 ang（弧度，0 朝右、π/2 朝下）长 L，中线是一条平滑的缓弯曲线，宽从 w0 收到 2.5。长到 60 以上后长出侧根。
// 侧根是细的尖带子，起点在主根中线稍偏自己一侧，先画侧根再画主根，侧根的根部收在主根墨线以内。
// o = { side（侧根只长在哪一侧：1 / −1，默认两侧交替）, lat（侧根最长，默认 86）, step（侧根间距，默认 34）, bend（中线弯的幅度，默认 1）, open（上端不描横线） }
function nbpRoot(g, p0, ang, L, w0, cls, o) {
  if (L < 2) return;
  o = o || {};
  var dx = Math.cos(ang), dy = Math.sin(ang), nx = -dy, ny = dx, b = Math.min(10, L * 0.04) * (o.bend == null ? 1 : o.bend), ctrl = [];
  [[0, 0], [0.3, 0.7], [0.62, -0.5], [1, 0.3]].forEach(function (q) { ctrl.push([p0[0] + dx * L * q[0] + nx * b * q[1], p0[1] + dy * L * q[0] + ny * b * q[1]]); });
  var line = bioMeasure(bioSample(ctrl, false, 10)), len = line.len, wAt = function (s) { return w0 + (2.5 - w0) * s / len; };
  for (var d = 46, j = 0; d < len - 24; d += o.step || 34, j++) {
    var f = d / len, q = bioAt(line, f), sgn = o.side || (j % 2 ? 1 : -1), ll = Math.min(o.lat || 86, (len - d) * 0.5) * (1 - 0.4 * f);
    var n2 = [-Math.sin(q.angle), Math.cos(q.angle)], st = [q.p[0] + n2[0] * sgn * wAt(d) * 0.3, q.p[1] + n2[1] * sgn * wAt(d) * 0.3];
    var a2 = q.angle + sgn * 0.95, e = [st[0] + Math.cos(a2) * ll, st[1] + Math.sin(a2) * ll], c = [st[0] + Math.cos(a2 - sgn * 0.35) * ll * 0.5, st[1] + Math.sin(a2 - sgn * 0.35) * ll * 0.5];
    svgEl(g, 'path', { d: nbpRibbon(nbpQuadPts(st, c, e, 8), Math.min(4.5, wAt(d) * 0.7), 1.2) }, cls);
  }
  var axis = [];
  for (var s = 0; s <= len; s += 6) axis.push(bioAt(line, s / len).p);
  axis.push(ctrl[3]);
  var band = nbpBand(axis, function (u) { return w0 + (2.5 - w0) * u; });
  if (!o.open) { svgEl(g, 'path', { d: band.d }, cls); return; }
  // 上端接着别的结构（菜豆的胚轴）：填色不描边，只描两条边和根尖，接口处没有横线
  svgEl(g, 'path', { d: band.d, style: 'stroke: none' }, cls);
  svgEl(g, 'path', { d: bioPoly(band.L.concat(band.R.slice().reverse())) }, 'bd-nbp-edge');
}

// 菜豆的一片真叶的外形：基部在 (0, 0)，叶尖朝 +x，长 L、宽 W
function nbpLeafShape(L, W) {
  return bioCurve([[0, 0], [L * 0.18, -W * 0.42], [L * 0.52, -W * 0.5], [L * 0.86, -W * 0.26], [L, 0], [L * 0.86, W * 0.26], [L * 0.52, W * 0.5], [L * 0.18, W * 0.42]], true);
}

// 菜豆的一片子叶（豆瓣）：着生点在 (0, 0)，朝 +x 长 72，里侧（−y）平直、背面（+y）鼓起，厚实的半个肾形。k 缩放，flip 为真时上下翻转（左边一片）。
function nbpCotyShape(k, flip) {
  return bioCurve([[0, -2], [12, -9], [36, -12], [58, -10], [72, -1], [70, 12], [56, 24], [34, 28], [12, 22], [2, 10]].map(function (p) { return [p[0] * k, p[1] * k * (flip ? -1 : 1)]; }), true);
}

// 种子萌发的过程：人教版七上图 3-15（玉米）、图 3-16（菜豆），侧面看，土剖开。(x, y) 是种子正上方的土面，种子埋在土面下 100。
// scale 1 时土块 400 宽、470 深；菜豆幼苗长到土面上约 270，玉米约 420。
// opts = { type（'bean' 菜豆，默认 | 'corn' 玉米）, t（0…1 萌发进度：吸水后胚根先突破种皮、向下长成根；
//            菜豆的胚轴伸长、弯成钩，钩顶连着裹在种皮里的子叶，把子叶拉出土面，再伸直，子叶张开、变绿、逐渐变小，胚芽长成茎和叶；
//            玉米的子叶和胚乳留在土里，胚芽卷成尖筒向上钻出土面，叶从里面一片片展开，叶基的叶鞘包住茎，根是须根）,
//          soil（默认 true：画土块；false 只画植株，页面自己画土）, map（true：胚根与根、胚轴、胚芽与茎和叶、子叶各用一种分类色，同色的是同一个结构发育来的）, 以及共用 opts }。
// 页面按 t = 0、0.2、0.4…1 并排画几株，就是教材的连续图；拖动 t 看连续变化。
// 结构（随 t 出现）：菜豆 种皮、胚根→根、胚轴、子叶、胚芽→茎和叶；玉米 种子、胚根→根、胚芽→茎和叶。名称在胚根长到 70、胚芽伸出 30 以后换成「根」「茎和叶」。
// 另返回 names（当前画出的结构名）、ground（土面的画布 y）。
function seedGermination(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, corn = opts.type === 'corn', t = nbpClamp(+opts.t || 0, 0, 1), map = !!opts.map, st = nbpStage(parent, x, y, s), g = st.g, A = {};
  var C = map ? { root: 'bd-nbp-map-root', hypo: '--cat-4-fill', shoot: 'bd-nbp-map-shoot', leaf: 'bd-nbp-map-shoot', coty: 'bd-nbp-map-coty' }
    : { root: 'bd-nbp-root', hypo: '--nbp-hypo', shoot: 'bd-nbp-shoot', leaf: 'bd-nbp-leaf', coty: t > 0.66 ? 'bd-nbp-coty-green' : 'bd-nbp-coty-flesh' };
  if (opts.soil !== false) svgEl(g, 'path', { d: 'M -200 0 H 200 V 450 Q 200 470 180 470 H -180 Q -200 470 -200 450 Z' }, 'bd-nbp-bed');
  var E = nbpEase, part = function (n) { return svgEl(g, 'g', { 'data-part': n }); };
  var rootL = 320 * E((t - 0.08) / 0.62), rootName = rootL < 70 ? '胚根' : '根', sides = {};
  if (corn) {
    // 根：先长胚根，再从种子基部陆续长出几条须根，呈扇形散开；侧根短，只长在各条须根的外侧，彼此不交叉
    if (rootL > 0) {
      var rg = part(rootName);
      [[0, 0.08, 320], [-0.48, 0.3, 250], [0.48, 0.34, 250], [-0.95, 0.55, 190], [0.95, 0.6, 190]].forEach(function (r) {
        nbpRoot(rg, [r[0] * 14, 126], Math.PI / 2 + r[0], r[2] * E((t - r[1]) / 0.62), r[0] ? 8 : 10, C.root, { side: r[0] < 0 ? -1 : r[0] > 0 ? 1 : 0, lat: r[0] ? 34 : 18, step: 30, bend: 0.6 });
      });
      A[rootName] = [3, 128 + Math.max(20, rootL * 0.5)];
    }
    // 胚芽：先是一根卷着的尖筒向上钻出土面；出土后叶从筒里一片片展开（左右交替），每片叶的叶鞘包住茎，叶片向外弯垂。
    // 老叶在外：先画顶上卷着的新叶，再从新到老画各片叶的叶片和叶鞘，下面的叶鞘压住上面叶的基部，茎完全包在叶鞘里。
    var Hs = 470 * E((t - 0.15) / 0.75), top = 70 - Hs, shootName = Hs < 100 ? '胚芽' : '茎和叶';
    if (Hs > 4) {
      var sg = part(shootName);
      // 卷着的新叶：出土前是胚芽的尖筒（尖头）；展叶后露在最上一片叶鞘外的一段是钝头、略向一侧弯的卷筒
      var lf0 = t >= 0.42, wt = lf0 ? 0.93 : 1, whorl = bioSample([[0, 70], [0, 70 - Hs * 0.6 * wt], [lf0 ? 4 : 2, 70 - Hs * 0.86 * wt], [lf0 ? 14 : 4, 70 - Hs * wt]], false, 8);
      svgEl(sg, 'path', { d: nbpBand(whorl, function (u) { return 15 * Math.pow(Math.min(1, (1 - u) * (lf0 ? 7 : 3.2)), lf0 ? 0.45 : 1); }).d }, C.shoot);
      // [出现的 t, 叶鞘基部、叶鞘顶端在胚芽上的位置, 叶片朝哪侧, 叶片长]
      [[0.74, 0.44, 0.76, -1, 240], [0.58, 0.22, 0.56, 1, 230], [0.42, 0, 0.34, -1, 190]].forEach(function (lf, k) {
        var Lb = lf[4] * E((t - lf[0]) / 0.2);
        if (Lb < 6) return;
        var yN = 70 - Hs * lf[1], yC = 70 - Hs * lf[2], d = lf[3], hw = 9 + 2 * k;
        var blade = nbpQuadPts([d * 1, yC + 12], [d * Lb * 0.18, yC - Lb * 0.7], [d * Lb * 0.76, yC - Lb * 0.42], 24);   // 叶片基部和叶鞘一样宽，藏在叶鞘里
        svgEl(sg, 'path', { d: nbpBand(blade, function (u) { return (2 * hw - 2) * Math.min(1, (1 - u) * 2.4); }).d }, C.leaf);
        svgEl(sg, 'path', { d: bioPoly(blade.slice(3, 18)) }, 'bd-nbp-vein');
        var yl = d > 0 ? yC - 12 : yC + 2, yr = d > 0 ? yC + 2 : yC - 12;
        svgEl(sg, 'path', { d: 'M -7 ' + bioR(yN) + ' Q ' + (-hw) + ' ' + bioR(yN - 2) + ' ' + (-hw) + ' ' + bioR(yN - 16) + ' V ' + bioR(yl) + ' L ' + hw + ' ' + bioR(yr) + ' V ' + bioR(yN - 16) + ' Q ' + hw + ' ' + bioR(yN - 2) + ' 7 ' + bioR(yN) + ' Z' }, C.shoot);
      });
      A[shootName] = Hs < 100 ? [5, (70 + top) / 2] : t >= 0.42 ? [12, 70 - Hs * 0.22] : [5, 70 - Hs * 0.5];
    }
    // 玉米粒：子叶和胚乳留在土里，营养转运出去后变小
    var k = 1 - 0.14 * E((t - 0.7) / 0.3), gg = part('种子');
    svgEl(gg, 'path', { d: bioCurve([[0, 100 - 34 * k], [24 * k, 100 - 26 * k], [27 * k, 100 + 2 * k], [14 * k, 100 + 26 * k], [0, 100 + 33 * k], [-14 * k, 100 + 26 * k], [-27 * k, 100 + 2 * k], [-24 * k, 100 - 26 * k]], true) }, 'bd-nbp-grain');
    svgEl(gg, 'ellipse', { cx: 0, cy: bioR(100 + 6 * k), rx: bioR(11 * k), ry: bioR(19 * k) }, 'bd-nbp-grain-embryo');
    A['种子'] = [-16, 96];
  } else {
    // 胚轴：先伸长弯成钩（钩端连着裹在种皮里的子叶，豆粒倒挂），钩顶出土后伸直。hook 是钩弯的程度。
    // 胚轴和根是同一条平滑的中线，交界处宽度连续（都是 12），颜色在交界上下各 18 内渐变过去，不描横线。
    var H = 180 * E((t - 0.25) / 0.35) + 50 * E((t - 0.6) / 0.4), hook = E((t - 0.25) / 0.1) * (1 - E((t - 0.5) / 0.12)), r = 26, B = [0, 128];
    var axis = [[0, B[1] + 18]];
    for (var yy = B[1]; yy > 128 - H; yy -= 8) axis.push([0, yy]);
    axis.push([0, 128 - H]);
    for (var i = 1; i <= 24; i++) { var th = Math.PI * hook * i / 24; axis.push([r - r * Math.cos(th), 128 - H - r * Math.sin(th)]); }
    var end = axis[axis.length - 1], th1 = Math.PI * hook, dir = [Math.sin(th1), -Math.cos(th1)], phi = Math.atan2(dir[1], dir[0]);
    if (rootL > 0) { nbpRoot(part(rootName), [0, 126], Math.PI / 2, rootL, 12, C.root, { bend: 0.8, open: true }); A[rootName] = [0, 128 + Math.max(16, rootL * 0.55)]; }
    if (H > 6) {
      var hg = part('胚轴'), gid = nbpId('hypo'), gr = svgEl(svgEl(hg, 'defs', {}), 'linearGradient', { id: gid, gradientUnits: 'userSpaceOnUse', x1: 0, y1: B[1] - (map ? 0 : 18), x2: 0, y2: B[1] + (map ? 1 : 18) });
      svgEl(gr, 'stop', { offset: 0, style: 'stop-color: var(' + C.hypo + ')' });
      svgEl(gr, 'stop', { offset: 1, style: 'stop-color: var(' + C.hypo + '); stop-opacity: 0' });
      var band = nbpBand(axis, function (u) { return 12 - 2 * u; });
      svgEl(hg, 'path', { d: band.d, fill: 'url(#' + gid + ')' });
      svgEl(hg, 'path', { d: bioPoly(band.L.slice(1)) + ' ' + bioPoly(band.R.slice(1)) }, 'bd-nbp-edge');
      A['胚轴'] = [-6, 128 - H * 0.5]; A['胚轴.左'] = [-6, 128 - H * 0.5]; sides['胚轴'] = 'left';
    }
    var open = E((t - 0.56) / 0.12), shrink = 1 - 0.45 * E((t - 0.75) / 0.25);
    if (open <= 0) {
      // 种皮包着两片子叶：肾形的豆粒，种脐一侧朝着胚轴，压住胚轴的钩端
      var sg2 = part('种皮'), cx = end[0] + dir[0] * 14, cy = end[1] + dir[1] * 14;
      svgEl(sg2, 'path', { d: nbpBean(cx, cy, dir) }, 'bd-nbp-testa');
      A['种皮'] = [cx + 30, cy];
    } else {
      // 子叶张开：两片肥厚的豆瓣绕钩端向两侧转开，随 t 变绿、变小，形状一直是厚实的半个肾形；胚芽从两片子叶之间长出，先是一对小叶，再长成茎和叶
      var cg = part('子叶'), sp = (10 + 56 * open) * Math.PI / 180;
      [-1, 1].forEach(function (d) {
        svgEl(cg, 'path', { d: nbpCotyShape(0.95 * shrink, d < 0), transform: 'translate(' + bioR(end[0]) + ',' + bioR(end[1]) + ') rotate(' + bioR((phi + d * sp) * 180 / Math.PI) + ')' }, C.coty);
      });
      A['子叶'] = [end[0] + Math.cos(phi + sp) * 40 * shrink, end[1] + Math.sin(phi + sp) * 40 * shrink];
      var Le = 120 * E((t - 0.6) / 0.3), Ll = 14 + 84 * E((t - 0.62) / 0.3), pn = Le < 30 ? '胚芽' : '茎和叶', pg = part(pn), ptop = [end[0], end[1] - Le];
      if (Le > 2) svgEl(pg, 'path', { d: nbpRibbon([end, [end[0], end[1] - Le / 2], ptop], 8, 7) }, C.shoot);
      [-1, 1].forEach(function (d) {
        var a = -Math.PI / 2 + d * (0.25 + 0.75 * E((t - 0.62) / 0.25));
        svgEl(pg, 'path', { d: nbpLeafShape(Ll, Ll * 0.66), transform: 'translate(' + bioR(ptop[0]) + ',' + bioR(ptop[1]) + ') rotate(' + bioR(a * 180 / Math.PI) + ')' }, C.leaf);
        if (Ll > 30) svgEl(pg, 'path', { d: 'M ' + bioPt(ptop) + ' L ' + bioPt([ptop[0] + Math.cos(a) * Ll * 0.85, ptop[1] + Math.sin(a) * Ll * 0.85]) }, 'bd-nbp-vein');
      });
      A[pn] = [ptop[0] + Ll * 0.45, ptop[1] - Ll * 0.3];
    }
  }
  var names = Object.keys(A).filter(function (n) { return n.indexOf('.') < 0; }), above = corn ? -420 : -300;
  var out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: sides }), [-200, above, 200, 470]);
  out.names = names;
  out.ground = y;
  return out;
}

// 菜豆豆粒（肾形）：中心 (cx, cy)，长 70、宽 48。dir 是从胚轴指向豆粒的单位向量，凹进去的种脐朝着胚轴。
function nbpBean(cx, cy, dir) {
  var px = -dir[1], py = dir[0];
  return bioCurve([[-35, 2], [-30, -14], [-14, -22], [0, -15], [14, -22], [30, -14], [35, 2], [27, 20], [10, 26], [-10, 26], [-27, 20]].map(function (q) {
    return [cx + q[0] * px + q[1] * dir[0], cy + q[0] * py + q[1] * dir[1]];
  }), true);
}

// ======== 受精与果实、种子的形成 ========

// 雌蕊纵剖的外形（原点是子房腔中心，单位同 fruitFormation 的 scale 1）：右半边从柱头顶到子房基部，左半边对称。
// 量自人教版七上图 3-25：柱头顶到子房基部 640，花柱宽 44，子房最宽 252。
var NBP_PISTIL = (function () {
  var R = [[0, -486], [26, -480], [42, -460], [36, -434], [22, -416], [22, -220], [45, -176], [99, -113], [126, -14], [117, 68], [81, 126], [36, 150], [36, 162]];
  return R.concat([[-36, 162]], R.slice(1, -1).reverse().map(function (p) { return [-p[0], p[1]]; }));
})();
// 子房外形，从顶端（接花柱处）顺时针 18 个点：上端就是雌蕊在花柱基部以下的轮廓（NBP_PISTIL 的 (22, −200)、(45, −176)），基部收窄成 ±24 宽的颈，插进花托。
// NBP_PEACH 是长成的桃（同样 18 个点，一一对应，果实长大时逐点插值）：量自人教版七上图 3-26，宽高比约 1 : 1，心形，两肩对称，
// 顶尖偏向右侧（离中线约 0.09 个果宽），尖的左边是缝合线处的凹。先按对称画出 2…16，再加顶尖 0、1、17。
var NBP_OVARY = [[0, -204], [22, -200], [45, -176], [99, -113], [124, -40], [124, 30], [108, 90], [72, 136], [24, 162], [0, 170], [-24, 162], [-72, 136], [-108, 90], [-124, 30], [-124, -40], [-99, -113], [-45, -176], [-22, -200]];
var NBP_PEACH = [[30, -258], [58, -226], [110, -204], [170, -160], [208, -80], [216, 10], [200, 100], [150, 168], [64, 208], [0, 212], [-64, 208], [-150, 168], [-200, 100], [-216, 10], [-208, -80], [-170, -160], [-110, -204], [-24, -222]];

// 椭圆 (rx, ry) 上的一段宽 w 的带子，两端圆头：θ 从 th0 到 th1（θ = 0 在顶上，±π 在底下，正向朝右）。点是 (rx sin θ, −ry cos θ)。返回闭合路径。
function nbpArcBand(rx, ry, w, th0, th1) {
  var E = function (r1, r2, th) { return [r1 * Math.sin(th), -r2 * Math.cos(th)]; }, h = w / 2, out = [], inn = [], n = 40;
  for (var i = 0; i <= n; i++) { var th = th0 + (th1 - th0) * i / n; out.push(E(rx + h, ry + h, th)); inn.push(E(rx - h, ry - h, th)); }
  var cap = function (a, b, dirSign, thE) {   // a → b 的半圆，向带子走向（dirSign）外凸
    var m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], r = Math.hypot(a[0] - m[0], a[1] - m[1]), tx = rx * Math.cos(thE) * dirSign, ty = ry * Math.sin(thE) * dirSign, tl = Math.hypot(tx, ty) || 1, pts = [];
    for (var j = 1; j < 8; j++) { var be = Math.PI * j / 8; pts.push([m[0] + (a[0] - m[0]) * Math.cos(be) + tx / tl * r * Math.sin(be), m[1] + (a[1] - m[1]) * Math.cos(be) + ty / tl * r * Math.sin(be)]); }
    return pts;
  };
  var pts = out.concat(cap(out[n], inn[n], 1, th1), inn.slice().reverse(), cap(inn[0], out[0], -1, th0));
  return bioPoly(pts) + ' Z';
}

// 一个倒生胚珠（人教版七上图 3-22、3-25）：c 中心，rot 倾斜角（度），k 缩放；zygote 为真时卵细胞已和精子结合成受精卵。
// 胚珠的珠孔一端朝下：两层珠被从上端（合点）包下来，末端在卵细胞一端分开，留出珠孔；珠柄沿胚珠左侧弯下来，接到子房壁上（base，g 的坐标）。
// 里面淡黄的是胚囊：上端三个细胞，中间两个极核，下端卵细胞和两旁两个细胞。线宽不随 k 缩放：墨线一律 2。
// parts = { ovule（胚珠的组）, integ（珠被另作一个结构时的名称）, cavity（子房腔的路径，珠柄裁在里面） }。
// 返回 { egg, micropyle（珠孔）, gate（珠孔外一点，花粉管从这里进去）, integ, side（右侧外珠被）, left（左上外珠被）, sac }（g 的坐标）。
function nbpOvule(g, c, rot, k, zygote, base, parts) {
  var a = rot * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), sw = 'stroke-width: ' + bioR(2 / k) + 'px';
  var W = function (p) { return [c[0] + (p[0] * ca - p[1] * sa) * k, c[1] + (p[0] * sa + p[1] * ca) * k]; };
  var pg = parts.ovule;
  if (base) {   // 珠柄：贴着外珠被的左侧下来，到胚珠下端弯向子房壁，裁在子房腔里，和壁接成一体
    var fp = bioSample([W([-50, -12]), W([-56, 28]), W([-48, 68]), base], false, 8);
    svgEl(svgEl(pg, 'g', { 'clip-path': nbpClip(g, parts.cavity) }), 'path', { d: nbpBand(fp, function (u) { return (20 + 4 * u) * k; }).d }, 'bd-nbp-integ');
  }
  var og = svgEl(pg, 'g', { transform: 'translate(' + bioR(c[0]) + ',' + bioR(c[1]) + ') rotate(' + rot + ') scale(' + k + ')' });
  var ig = parts.integ ? svgEl(og, 'g', { 'data-part': parts.integ }) : og;
  svgEl(ig, 'path', { d: nbpArcBand(54, 80, 11, -(Math.PI - 0.5), Math.PI - 0.4), style: sw }, 'bd-nbp-integ');
  svgEl(ig, 'path', { d: nbpArcBand(41, 67, 10, -(Math.PI - 0.42), Math.PI - 0.42), style: sw }, 'bd-nbp-integ-in');
  svgEl(og, 'ellipse', { cx: 0, cy: -4, rx: 30, ry: 58, style: sw }, 'bd-nbp-sac');
  [[0, -48], [-11, -38], [11, -38]].forEach(function (p) { svgEl(og, 'circle', { cx: p[0], cy: p[1], r: 7.5, style: sw }, 'bd-nbp-cell-blue'); });
  [[-6, -8], [6, 0]].forEach(function (p) { svgEl(og, 'circle', { cx: p[0], cy: p[1], r: 4.5 }, 'bd-nbp-polar'); });
  [[-12, 42], [12, 42]].forEach(function (p) { svgEl(og, 'circle', { cx: p[0], cy: p[1], r: 8, style: sw }, 'bd-nbp-cell-blue'); });
  var eg = svgEl(og, 'g', { 'data-part': zygote ? '受精卵' : '卵细胞' });
  svgEl(eg, 'circle', { cx: 0, cy: 34, r: 11.5, style: 'stroke-width: ' + bioR((zygote ? 4 : 2) / k) + 'px' }, zygote ? 'bd-nbp-zygote' : 'bd-nbp-egg');
  return { egg: W([0, 34]), micropyle: W([0, 72]), gate: W([0, 100]), integ: W([42, -50]), side: W([54, 0]), left: W([-39, -56]), sac: W([0, -24]) };
}

// 受精与果实、种子的形成：人教版七上图 3-22（子房内胚珠）、图 3-25（受精过程）、图 3-26（从花到形成果实）。
// opts = { stage（'ovule' 子房里的胚珠放大，默认 | 'fertilize' 雌蕊纵剖，花粉管从柱头长到胚珠 | 'fruit' 子房发育成果实）,
//          t（fertilize：0…1，花粉落在柱头上长出花粉管，穿过花柱进入子房腔，沿右壁下行、在底下打弯，从珠孔进去，0.85 时到达卵细胞旁，随后一个精子和卵细胞结合，1 时形成受精卵；
//             fruit：0…1，柱头、花柱凋落，子房膨大成桃：子房壁发育成果皮（果肉和果核的壳），胚珠发育成种子，受精卵发育成胚；0.5 起结构换成果实里的名称，花托随后脱去，只留果柄）,
//          map（fruit：true 时画教材的对照图：左边子房、右边果实，中间「子房 → 果实」「子房壁 → 果皮」「胚珠 → 种子」「受精卵 → 胚」，引线连到两边的结构，t 不起作用）, 以及共用 opts }。
// (x, y)：ovule 是胚珠中心（scale 1 时是半径 300 的圆形视野）；fertilize 和 fruit 是子房腔中心，雌蕊 scale 1 时约 260 宽、680 高，长成的桃约 430 宽、450 高；map 是两图中间。
// 结构：ovule 子房壁、珠被、胚珠、卵细胞；fertilize 柱头、花柱、子房、胚珠、卵细胞（1 时是受精卵）、花粉、花粉管、精子（两个）；fruit 子房壁 / 果皮、胚珠 / 种子、受精卵 / 胚（另有柱头、花柱，凋落前）。
// 另返回 tube（fertilize：花粉管路径的画布坐标折线）、egg（卵细胞或受精卵中心）。
function fruitFormation(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, stage = opts.stage === 'fertilize' || opts.stage === 'fruit' ? opts.stage : 'ovule', t = nbpClamp(+opts.t || 0, 0, 1);
  var st = nbpStage(parent, x, y, s), g = st.g, A = {}, part = function (n, under) { return svgEl(under || g, 'g', n ? { 'data-part': n } : {}); }, out;
  if (stage === 'ovule') {
    // 圆形视野：子房壁（外圈）、子房腔，胚珠放大 2.2 倍，珠柄接在视野左下方的子房壁上
    var field = 'M -300 0 A 300 300 0 1 0 300 0 A 300 300 0 1 0 -300 0 Z', inner = svgEl(g, 'g', { 'clip-path': nbpClip(g, field) });
    svgEl(part('子房壁', inner), 'path', { d: field }, 'bd-nbp-ovary');
    var cav = 'M -226 10 A 236 266 0 1 0 246 10 A 236 266 0 1 0 -226 10 Z';
    svgEl(inner, 'path', { d: cav }, 'bd-nbp-locule');
    var o = nbpOvule(inner, [10, -16], -18, 2.2, false, [-200, 240], { ovule: part('胚珠', inner), integ: '珠被', cavity: cav });
    svgEl(g, 'path', { d: field }, 'bd-nbp-field');
    A['子房壁'] = [266, -100]; A['珠被'] = o.integ; A['胚珠'] = o.left; A['卵细胞'] = o.egg; A['卵细胞.左'] = o.egg;
    out = nbpFinish(st, A, bioWith(opts, { elbow: true }), [-300, -300, 300, 300]);
    out.egg = st.P(o.egg);
    return out;
  }
  if (stage === 'fertilize') {
    var pistil = bioCurve(NBP_PISTIL, true);
    [['柱头', -999, -418], ['花柱', -418, -176], ['子房', -176, 999]].forEach(function (b) {
      svgEl(part(b[0]), 'path', { d: pistil, 'clip-path': nbpClip(g, 'M -200 ' + b[1] + ' H 200 V ' + b[2] + ' H -200 Z') }, 'bd-nbp-ovary-fill');
    });
    svgEl(g, 'path', { d: pistil }, 'bd-nbp-ovary-line');
    svgEl(g, 'ellipse', { cx: 0, cy: 180, rx: 96, ry: 22 }, 'bd-nbp-recept');
    var cav = 'M -100 0 C -100 -84 -56 -128 0 -130 C 56 -128 100 -84 100 0 C 100 84 62 132 0 134 C -62 132 -100 84 -100 0 Z';
    svgEl(g, 'path', { d: cav }, 'bd-nbp-locule');
    // 胚珠靠在子房腔左侧，珠孔朝右下
    var done = t >= 1, ov = nbpOvule(g, [-12, -14], -20, 1, done, [-86, 92], { ovule: part('胚珠'), cavity: cav });
    // 花粉管：从柱头上的花粉粒沿花柱中线向下，进子房腔后沿右壁（在腔里）下行，在腔底打弯，从珠孔进去，末端到卵细胞旁
    var TUBE = [[0, -476], [2, -420], [4, -300], [6, -220], [10, -160], [32, -118], [62, -88], [80, -44], [84, 0], [78, 56], [58, 96], [34, 102], ov.gate, ov.micropyle, ov.egg];
    var line = bioMeasure(bioSample(TUBE, false, 6)), grow = nbpClamp(t / 0.85, 0, 1), pts = [];
    for (var i = 0; i <= 80; i++) pts.push(bioAt(line, grow * i / 80).p);
    if (t > 0) { svgEl(part('花粉管'), 'path', { d: bioPoly(pts) }, 'bd-main bd-observe'); A['花粉管'] = bioAt(line, grow * 0.45).p; }
    svgEl(part('花粉'), 'circle', { cx: 0, cy: -488, r: 17 }, 'bd-bio-pollen');
    A['花粉'] = [10, -496];
    if (t > 0.08 && !done) {
      // 两个精子跟在管尖后面；管尖到卵细胞旁以后，前面一个精子和卵细胞结合
      var lead = bioAt(line, Math.max(0, grow - 0.025)).p, back = bioAt(line, Math.max(0, grow - 0.09)).p, sg = part('精子');
      var e = t > 0.85 ? nbpEase((t - 0.85) / 0.15) : 0, p1 = [lead[0] + (ov.egg[0] - lead[0]) * e, lead[1] + (ov.egg[1] - lead[1]) * e];
      svgEl(sg, 'ellipse', { cx: bioR(p1[0]), cy: bioR(p1[1]), rx: 7, ry: 10 }, 'bd-bio-sperm');
      svgEl(sg, 'ellipse', { cx: bioR(back[0]), cy: bioR(back[1]), rx: 7, ry: 10 }, 'bd-bio-sperm');
      A['精子'] = back;
    }
    A['柱头'] = [-30, -450]; A['柱头.左'] = [-30, -450]; A['花柱'] = [-14, -300]; A['花柱.左'] = [-14, -300];
    A['子房'] = [-110, -40]; A['子房.左'] = [-110, -40]; A['胚珠'] = ov.left; A['胚珠.左'] = ov.left;
    A[done ? '受精卵' : '卵细胞'] = ov.egg;
    out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '柱头': 'left', '花柱': 'left', '子房': 'left', '胚珠': 'left', '卵细胞': 'right', '受精卵': 'right' } }), [-130, -510, 130, 205]);
    out.tube = pts.map(st.P);
    out.egg = st.P(ov.egg);
    return out;
  }
  if (opts.map) {
    // 教材图 3-26 的对照：左边子房（受精后），右边长成的果实，中间一行一对。引线横平竖直，从结构横着出来，竖折到这一行，再横到名称外侧。
    var L = nbpFruit(g, [-430, 40], 0, { wall: '子房壁', ovule: '胚珠', egg: '受精卵' }, 0.9);
    var R = nbpFruit(g, [520, 0], 1, { wall: '果皮', ovule: '种子', egg: '胚' }, 0.9);
    A['子房壁'] = L.wall; A['胚珠'] = L.ovule; A['受精卵'] = L.egg; A['柱头'] = L.stigma; A['花柱'] = L.style;
    A['果皮'] = R.wall; A['种子'] = R.ovule; A['胚'] = R.egg;
    var rows = [['子房', '果实', L.outline, R.outline], ['子房壁', '果皮', L.wall, R.wall], ['胚珠', '种子', L.ovule, R.ovule], ['受精卵', '胚', L.egg, R.egg]];
    var ys = [-130, -50, 30, 110];
    // 竖折的位置：名称上移的几条，越靠下的折得离名称越近；下移的几条，越靠上的离名称越近，竖段和横段就不交叉。竖折都在这一侧最长的名称外面
    ['left', 'right'].forEach(function (side) {
      var col = side === 'left' ? 2 : 3, dir = side === 'left' ? -1 : 1, up = [], down = [], rank = {}, items = [];
      rows.forEach(function (r, j) { (ys[j] < r[col][1] ? up : down).push(j); });
      up.forEach(function (j, i) { rank[j] = up.length - 1 - i; });
      down.forEach(function (j, i) { rank[j] = i; });
      rows.forEach(function (r, j) {
        var cg = svgEl(st.root, 'g', {}, 'bd-callout'), name = r[side === 'left' ? 0 : 1], tx = st.P([dir * 138, ys[j]]);
        var tt = svgEl(cg, 'text', { x: bioR(tx[0]), y: bioR(tx[1] + 11), 'text-anchor': side === 'left' ? 'end' : 'start' }, 'bd-label', name);
        items.push({ g: cg, tt: tt, at: st.P(r[col]), y: tx[1], end: tx[0] + dir * (textWidth(tt, 32 * name.length) + 10), rank: rank[j] });
      });
      var edge = items.reduce(function (m, q) { return dir > 0 ? Math.max(m, q.end) : Math.min(m, q.end); }, items[0].end);
      items.forEach(function (q) {
        var xe = edge + dir * (12 + 16 * q.rank) * s, d = 'M ' + bioPt(q.at) + ' H ' + bioR(xe) + ' V ' + bioR(q.y) + ' H ' + bioR(q.end);
        q.g.insertBefore(svgEl(q.g, 'path', { d: d }, 'bd-callout-line'), q.tt);
        q.g.insertBefore(svgEl(q.g, 'path', { d: d }, 'bd-callout-halo'), q.g.firstChild);
        svgEl(q.g, 'circle', { cx: bioR(q.at[0]), cy: bioR(q.at[1]), r: 6 }, 'bd-callout-dot');
      });
    });
    rows.forEach(function (r, j) { var a0 = st.P([-110, ys[j]]), a1 = st.P([110, ys[j]]); nbpArrow(st.root, [a0[0] + 10 * s, a0[1]], [a1[0] - 10 * s, a1[1]], 'bd-nbp-dev'); });
    out = nbpFinish(st, A, bioWith(opts, { labels: false }), [-560, -470, 720, 230]);
    return out;
  }
  var F = nbpFruit(g, [0, 0], t, t < 0.5 ? { wall: '子房壁', ovule: '胚珠', egg: '受精卵' } : { wall: '果皮', ovule: '种子', egg: '胚' }, 1);
  A[t < 0.5 ? '子房壁' : '果皮'] = F.wall; A[t < 0.5 ? '胚珠' : '种子'] = F.ovule; A[t < 0.5 ? '受精卵' : '胚'] = F.egg;
  if (F.style) { A['柱头'] = F.stigma; A['花柱'] = F.style; }
  out = nbpFinish(st, A, bioWith(opts, { elbow: true }), [-215, -500, 215, 225]);
  out.egg = st.P(F.egg);
  return out;
}

// 子房发育成果实的一帧：c 是子房腔中心，u 0…1 发育进度，names 是三个结构此时的名称，k 整体缩放。返回各结构上放引线的点（g 的坐标）和外形上一点 outline。
// 子房基部的颈插在花托上；u 到 0.55 时花托脱去，桃下面只留一段短的褐色果柄。
function nbpFruit(g, c, u, names, k) {
  var e = nbpEase(u), dy = (170 - 212) * e, fg = svgEl(g, 'g', { transform: 'translate(' + c[0] + ',' + c[1] + ') scale(' + k + ')' });
  var W = function (p) { return [c[0] + p[0] * k, c[1] + p[1] * k]; }, res = {};
  if (u < 0.55) svgEl(fg, 'ellipse', { cx: 0, cy: 182, rx: 96 - 30 * e, ry: 22 - 4 * e }, 'bd-nbp-recept');
  else svgEl(fg, 'path', { d: 'M -8 150 V 204 Q -8 210 -2 210 H 2 Q 8 210 8 204 V 150 Z' }, 'bd-nbp-stalk');
  var wall = NBP_OVARY.map(function (p, i) { var q = NBP_PEACH[i]; return [p[0] + (q[0] - p[0]) * e, p[1] + (q[1] - p[1]) * e + dy]; });
  var wallG = svgEl(fg, 'g', { 'data-part': names.wall });
  svgEl(wallG, 'path', { d: bioCurve(wall, true) }, u < 0.35 ? 'bd-nbp-ovary' : u < 0.6 ? 'bd-nbp-fruit-young' : 'bd-nbp-flesh');
  // 柱头和花柱：受精后萎蔫变褐、缩短，u 到 0.25 时脱落。和子房是同一条外轮廓：花柱的填色向下伸进子房顶，墨线只描到花柱基部 (±22, −200)，接上子房的轮廓
  if (u < 0.25) {
    var w = 1 - u * 1.6, tf = 'translate(0,' + bioR(-200 * (1 - w)) + ') scale(1,' + bioR(w) + ')', fill = u > 0 ? 'bd-nbp-wither-fill' : 'bd-nbp-ovary-fill';
    var pd = bioCurve(NBP_PISTIL, true);
    svgEl(svgEl(fg, 'g', { 'data-part': '柱头' }), 'path', { d: pd, transform: tf, 'clip-path': nbpClip(fg, 'M -200 -999 H 200 V -418 H -200 Z') }, fill);
    var sgp = svgEl(fg, 'g', { 'data-part': '花柱' });
    svgEl(sgp, 'path', { d: pd, transform: tf, 'clip-path': nbpClip(fg, 'M -200 -418 H 200 V -186 H -200 Z') }, fill);
    svgEl(sgp, 'path', { d: pd, transform: tf, 'clip-path': nbpClip(fg, 'M -200 -999 H 200 V -200 H -200 Z') }, 'bd-nbp-ovary-line');
    res.stigma = W([-30, -450 * w - 200 * (1 - w)]); res.style = W([-14, -300 * w - 200 * (1 - w)]);
  }
  res.outline = W(wall[u < 0.5 ? 3 : 15]); res.wall = W(u < 0.5 ? [112, -60] : [-150, -60 + dy * 0.5]);
  var cy = -10 * e + dy * 0.3;
  if (u < 0.5) {
    // 子房腔：随子房长大，胚珠也长大、竖起来
    var rx = 100 + 10 * e, ry = 132 + 20 * e, cav = 'M ' + bioR(-rx) + ' ' + bioR(cy) + ' A ' + bioR(rx) + ' ' + bioR(ry) + ' 0 1 0 ' + bioR(rx) + ' ' + bioR(cy) + ' A ' + bioR(rx) + ' ' + bioR(ry) + ' 0 1 0 ' + bioR(-rx) + ' ' + bioR(cy) + ' Z';
    svgEl(fg, 'path', { d: cav }, 'bd-nbp-locule');
    var o = nbpOvule(fg, [-12 * (1 - e), cy - 14 * (1 - e)], -20 * (1 - e), 1 + 0.3 * e, true, [-86 - 10 * e, cy + 92 + 14 * e], { ovule: svgEl(fg, 'g', { 'data-part': names.ovule }), cavity: cav });
    res.ovule = W(o.side); res.egg = W(o.egg);
    return res;
  }
  // 果核（果皮最里面一层，木质）裹着种子；剖开看到种子，种子里是胚
  var v = (u - 0.5) / 0.5, sk = 0.75 + 0.25 * v, stone = function (k2) { return bioCurve([[0, -112], [44, -78], [72, -6], [64, 62], [34, 100], [0, 108], [-34, 100], [-64, 62], [-72, -6], [-44, -78]].map(function (p) { return [p[0] * k2 * sk, cy + p[1] * k2 * sk]; }), true); };
  svgEl(wallG, 'path', { d: stone(1) }, 'bd-nbp-stone');
  var sg = svgEl(fg, 'g', { 'data-part': names.ovule });
  svgEl(sg, 'path', { d: stone(0.7) }, 'bd-nbp-seedcoat');
  var eg = svgEl(fg, 'g', { 'data-part': names.egg });
  svgEl(eg, 'path', { d: bioCurve([[0, -60], [28, -36], [36, 4], [24, 44], [0, 58], [-24, 44], [-36, 4], [-28, -36]].map(function (p) { return [p[0] * sk * (0.4 + 0.6 * v), cy + 6 + p[1] * sk * (0.4 + 0.6 * v)]; }), true) }, 'bd-nbp-embryo');
  res.ovule = W([-44 * sk, cy + 6]); res.egg = W([0, cy + 30]);
  return res;
}

// ======== 绿叶在光下制造有机物 ========

// 天竺葵叶片的外形（人教版七上 p124 照片③⑥）：肾形，边缘一圈浅圆齿，基部一道 V 形凹缺，叶柄接在凹缺底 (0, NBP_SINUS × R)，叶脉从凹缺底呈掌状散开。
// 叶心在 (0, 0)，叶片半径 R。盆栽上的叶和培养皿里的叶都用这个外形。
var NBP_SINUS = 0.38;
function nbpGeraniumPath(R) {
  var pts = [[0, NBP_SINUS * R]], f0 = 14, N = 9;
  for (var f = f0; f <= 360 - f0; f += 2) {
    var u = (f - f0) / (360 - 2 * f0), r = R * (0.92 + 0.08 * Math.abs(Math.cos(N * u * Math.PI))) * (f < 40 || f > 320 ? 0.9 + 0.1 * Math.min(1, Math.min(f - f0, 360 - f0 - f) / (40 - f0)) : 1);
    var th = (90 + f) * Math.PI / 180;
    pts.push([Math.cos(th) * r, Math.sin(th) * r]);
  }
  return bioPoly(pts) + ' Z';
}

// 一片天竺葵叶：叶心 c、半径 R，叶柄从 base（茎的中线上）接到叶基的凹缺底，末端伸进叶片 6，由叶片压住。cls 是叶面的类；
// petG 是放叶柄的组（默认和叶片同组；盆栽里先画叶柄、再画茎、最后画叶片，叶柄两头都藏起来）。返回叶片的 <g>（已旋转到叶柄方向，坐标是叶自己的）。
function nbpGeranium(g, c, R, base, cls, veins, petG) {
  var rot = base ? Math.atan2(base[1] - c[1], base[0] - c[0]) * 180 / Math.PI - 90 : 0;
  if (base) {
    var a = (rot + 90) * Math.PI / 180, jr = NBP_SINUS * R - 6, joint = [c[0] + Math.cos(a) * jr, c[1] + Math.sin(a) * jr], d = 'M ' + bioPt(base) + ' L ' + bioPt(joint);
    svgEl(petG || g, 'path', { d: d }, 'bd-nbp-stem-ink');
    svgEl(petG || g, 'path', { d: d }, 'bd-nbp-petiole');
  }
  var lg = svgEl(g, 'g', { transform: 'translate(' + bioR(c[0]) + ',' + bioR(c[1]) + ') rotate(' + bioR(rot) + ')' });
  svgEl(lg, 'path', { d: nbpGeraniumPath(R) }, cls);
  if (veins !== false) [45, 95, 140, 180, 220, 265, 315].forEach(function (f) {
    var th = (90 + f) * Math.PI / 180;
    svgEl(lg, 'path', { d: 'M 0 ' + bioR(NBP_SINUS * R) + ' L ' + bioR(Math.cos(th) * 0.8 * R) + ' ' + bioR(Math.sin(th) * 0.8 * R) }, veins || 'bd-nbp-vein');
  });
  return lg;
}

// 小烧杯（不画刻度）：(cx, by) 是杯底中心，宽 w、高 h。fill 0…1 是液面高度占杯高的比例，cls 是液体的类。返回 { inner（杯内路径）, surface, front() }。
function nbpBeaker(g, cx, by, w, h, fill, cls) {
  var l = cx - w / 2, r = cx + w / 2, top = by - h, k = 10;
  var inner = 'M ' + l + ' ' + top + ' V ' + (by - k) + ' Q ' + l + ' ' + by + ' ' + (l + k) + ' ' + by + ' H ' + (r - k) + ' Q ' + r + ' ' + by + ' ' + r + ' ' + (by - k) + ' V ' + top + ' Z';
  svgEl(g, 'path', { d: inner }, 'bd-glass-fill');
  var sy = by - h * fill;
  if (fill > 0) svgEl(svgEl(g, 'g', { 'clip-path': nbpClip(g, inner) }), 'rect', { x: l, y: bioR(sy), width: w, height: bioR(by - sy) }, cls);
  return {
    inner: inner, surface: sy, front: function () {
      svgEl(g, 'path', { d: 'M ' + (l - 12) + ' ' + (top - 8) + ' Q ' + l + ' ' + (top - 4) + ' ' + l + ' ' + (top + 10) + ' V ' + (by - k) + ' Q ' + l + ' ' + by + ' ' + (l + k) + ' ' + by + ' H ' + (r - k) + ' Q ' + r + ' ' + by + ' ' + r + ' ' + (by - k) + ' V ' + top }, 'bd-glass');
      shine(g, 'M ' + (l + 9) + ' ' + (top + 16) + ' V ' + (by - 18), 5);
    }
  };
}

// 盆栽天竺葵：(0, 0) 是花盆底面中心。几根茎从盆土里长出，叶柄上各一片圆叶；右边一片（叶心 NBP_TEST_LEAF）是做实验的叶片，单独一组。
var NBP_TEST_LEAF = [204, -384, 64];
function nbpPlant(g, leafCls, paper, mask) {
  var pg = svgEl(g, 'g', { 'data-part': '天竺葵' }), petG = svgEl(pg, 'g', {}), stemG = svgEl(pg, 'g', {});
  var stems = [[[-20, -196], [-58, -320], [-82, -424]], [[0, -196], [10, -360], [0, -474]], [[18, -196], [68, -296], [112, -364]]];
  var on = function (i, u) { var q = stems[i], v = 1 - u; return [v * v * q[0][0] + 2 * u * v * q[1][0] + u * u * q[2][0], v * v * q[0][1] + 2 * u * v * q[1][1] + u * u * q[2][1]]; };
  stems.forEach(function (q) { svgEl(stemG, 'path', { d: nbpRibbon(nbpQuadPts(q[0], q[1], q[2], 10), 14, 9) }, 'bd-nbp-stem'); });
  // 每片叶：[叶心, 半径, 长在哪根茎上, 茎上的位置 0…1]。先画叶柄，再画茎，最后画叶片：叶柄从茎的中线长出，两头都不露
  [[[-152, -446], 54, 0, 0.97], [[-172, -322], 50, 0, 0.55], [[-12, -546], 58, 1, 0.97], [[84, -458], 52, 1, 0.55], [[-122, -234], 46, 0, 0.18], [[120, -262], 44, 2, 0.3]].forEach(function (L) {
    nbpGeranium(pg, L[0], L[1], on(L[2], L[3]), leafCls, null, petG);
  });
  svgEl(pg, 'path', { d: 'M -104 -168 H 104 L 78 0 H -78 Z' }, 'bd-nbp-pot');
  svgEl(pg, 'rect', { x: -118, y: -198, width: 236, height: 32, rx: 6 }, 'bd-nbp-pot');
  var tg = svgEl(g, 'g', { 'data-part': '叶片' }), T = NBP_TEST_LEAF, lg = nbpGeranium(tg, [T[0], T[1]], T[2], on(2, 0.97), leafCls, null, petG);   // 叶柄都在茎下面，茎压住叶柄的根部
  if (paper) {
    var R = T[2], pp = svgEl(g, 'g', { 'data-part': '黑纸片', transform: lg.getAttribute('transform') });
    svgEl(pp, 'rect', { x: bioR(mask[0] * R), y: bioR(mask[1] * R), width: bioR((mask[2] - mask[0]) * R), height: bioR((mask[3] - mask[1]) * R), rx: 3 }, 'bd-nbp-paper-black');
    metalWire(pp, 'M ' + bioR(mask[0] * R + 12) + ' ' + bioR(mask[1] * R + 26) + ' V ' + bioR(mask[1] * R - 8) + ' Q ' + bioR(mask[0] * R + 20) + ' ' + bioR(mask[1] * R - 18) + ' ' + bioR(mask[0] * R + 28) + ' ' + bioR(mask[1] * R - 8) + ' V ' + bioR(mask[1] * R + 18), 2.5);
  }
  return { test: [T[0], T[1]] };
}

// 绿叶在光下制造有机物：人教版七上第三单元第四章［实验］的方法步骤 ①—⑥（教材是照片，这里画成示意图），和探究「二氧化碳是光合作用必需的原料吗」的玻璃罩变式。
// opts = { step（'dark' 盆栽天竺葵放到黑暗处一昼夜，默认 | 'cover' 用黑纸片把一片叶的一部分从上下两面遮盖起来 | 'light' 移到阳光下照射几小时 |
//                'decolor' 摘下叶片放进盛酒精的小烧杯，水浴加热，叶绿素溶解到酒精中 | 'rinse' 清水漂洗后放进培养皿 | 'iodine' 向叶片滴加碘液 | 'result' 冲掉碘液，观察叶色）,
//          t（decolor：0…1，叶片由绿变成黄白色、酒精变绿；iodine：0…1，碘液从滴落处向四周铺开，铺到的见光部分变蓝；默认 1）,
//          mask（黑纸片遮住的区域，叶片坐标 [x0, y0, x1, y1]，以叶片半径为 1、叶心为原点，默认 [0.15, −0.55, 1.15, 0.35]：盖住叶片右边一块，伸出叶缘）,
//          bath（decolor：默认 true 隔水加热；false 画成把小烧杯直接放在陶土网上加热——酒精易燃，这是错误的做法，小烧杯加警示光圈）,
//          co2（'normal' 玻璃罩里放清水 | 'absorbed' 放氢氧化钠溶液吸收二氧化碳；给了就不用黑纸片，result 时整片叶变蓝或不变蓝）, 以及共用 opts }。
// (x, y)：dark、cover、light 是花盆底面中心（scale 1 时约 620 宽、660 高）；decolor 是铁架台底座底面中心（约 300 宽、600 高）；rinse、iodine、result 是培养皿中心（俯视，直径 380）。
// 结构：dark、cover、light 天竺葵、叶片、黑纸片（cover、light）、玻璃罩和清水或氢氧化钠溶液（co2）；decolor 叶片、酒精、小烧杯、大烧杯（里面是水）、酒精灯；
//       rinse 叶片、清水、培养皿；iodine、result 见光部分、遮光部分（co2 时是叶片）、培养皿、碘液（iodine）。
// 另返回 blue（见光部分是否已变蓝：iodine、result 时有）、leaf（叶片中心的画布坐标）。
function starchLeafTest(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, st = nbpStage(parent, x, y, s), g = st.g, A = {}, out, step = opts.step || 'dark';
  var co2 = opts.co2 === 'normal' || opts.co2 === 'absorbed' ? opts.co2 : null, mask = co2 ? null : opts.mask || [0.15, -0.55, 1.15, 0.35];
  var t = nbpClamp(opts.t == null ? 1 : +opts.t, 0, 1), T = NBP_TEST_LEAF;
  if (step === 'dark' || step === 'cover' || step === 'light') {
    var dark = step === 'dark', wide = co2 ? 300 : 0;
    if (dark) {
      svgEl(g, 'rect', { x: -320 - wide * 0.1, y: -700, width: 640 + wide * 0.2 + 30, height: 720, rx: 16 }, 'bd-nbp-dark');
      svgEl(st.root, 'text', { x: bioR(st.P([-296, 0])[0]), y: bioR(st.P([0, -650])[1]) }, 'bd-label bd-on-dark', '黑暗处');
    }
    if (step === 'light') {
      var sun = svgEl(g, 'g', {}, 'bd-nbp-sun-g');
      var sx = co2 ? -380 : -300, sy = co2 ? -680 : -640;
      for (var i = 0; i < 12; i++) { var a = i * Math.PI / 6; svgEl(sun, 'path', { d: 'M ' + bioPt([sx + Math.cos(a) * 56, sy + Math.sin(a) * 56]) + ' L ' + bioPt([sx + Math.cos(a) * 80, sy + Math.sin(a) * 80]) }, 'bd-nbp-ray'); }
      svgEl(sun, 'circle', { cx: sx, cy: sy, r: 44 }, 'bd-nbp-sun');
    }
    if (co2) {   // 玻璃罩罩住盆栽和一小杯溶液，下面垫玻璃板
      var sol = co2 === 'absorbed' ? '氢氧化钠溶液' : '清水', bk = nbpBeaker(svgEl(g, 'g', { 'data-part': sol }), -196, 0, 92, 120, 0.6, 'bd-liquid');
      bk.front();
      A[sol] = [-230, -40];
    }
    var pl = nbpPlant(g, 'bd-nbp-leaf', !!mask && !dark, mask || [0, 0, 0, 0]);
    if (co2) {
      var jar = 'M -290 0 V -520 Q -290 -680 0 -680 Q 290 -680 290 -520 V 0', jg = svgEl(g, 'g', { 'data-part': '玻璃罩' });
      svgEl(jg, 'path', { d: jar + ' Z' }, 'bd-glass-fill');
      svgEl(jg, 'path', { d: jar }, 'bd-glass');
      svgEl(jg, 'rect', { x: -26, y: -702, width: 52, height: 24, rx: 10 }, 'bd-glass-fill');
      svgEl(jg, 'rect', { x: -26, y: -702, width: 52, height: 24, rx: 10 }, 'bd-glass');
      shine(jg, 'M -268 -60 V -500', 8);
      svgEl(g, 'rect', { x: -320, y: 0, width: 640, height: 12, rx: 4 }, 'bd-glass-dense');
      svgEl(g, 'rect', { x: -320, y: 0, width: 640, height: 12, rx: 4 }, 'bd-glass');
      A['玻璃罩'] = [290, -300];
    }
    A['天竺葵'] = [-172, -322]; A['叶片'] = [T[0] + 30, T[1] - 30];
    if (mask && !dark) A['黑纸片'] = [T[0] + 40, T[1] + 10];
    out = nbpFinish(st, A, bioWith(opts, { elbow: true }), [co2 ? -460 : -380, -760, co2 ? 330 : 300, co2 ? 14 : 4]);
    out.leaf = st.P(pl.test);
    return out;
  }
  if (step === 'decolor') {
    var bath = opts.bath !== false, stand = ironStand(svgEl(g, 'g', {}), 0, 0, { height: 580, ringY: 270, gauze: true });
    var lamp = svgEl(g, 'g', { 'data-part': '酒精灯' });
    alcoholLamp(lamp, 0, 0, { lit: true, fuel: 0.5 });
    // 火焰缩到灯身高度的一半左右（人教版七上 p124 照片④），以灯芯为不动点缩小；铁圈放低，焰尖刚到陶土网下面
    var flame = lamp.lastElementChild;
    flame.setAttribute('transform', 'translate(0,-166) scale(0.45) translate(0,166)');
    var by = stand.ring[1];
    A['酒精灯'] = [100, -60];
    if (bath) { beaker(svgEl(g, 'g', { 'data-part': '大烧杯' }), 0, by, { capacity: 250, step: 1000, volume: 120 }); A['大烧杯'] = [110, by - 220]; }
    // 小烧杯坐在大烧杯的内底（杯底厚 8）上；直接加热时坐在陶土网上，外面加警示光圈：光圈画在一块不透明的杯形底片上，玻璃里透不出来
    var sb = bath ? by - 10 : by;
    if (!bath) svgEl(svgEl(g, 'g', {}, 'bd-bio-alert'), 'path', { d: 'M -51.5 ' + (sb - 160) + ' V ' + (sb - 10) + ' Q -51.5 ' + (sb + 1.5) + ' -40 ' + (sb + 1.5) + ' H 40 Q 51.5 ' + (sb + 1.5) + ' 51.5 ' + (sb - 10) + ' V ' + (sb - 160) + ' Z' }, 'bd-nbp-alert-base');
    var small = svgEl(g, 'g', { 'data-part': '小烧杯' }), kb = nbpBeaker(small, 0, sb, 100, 160, 0, '');
    var ag = svgEl(svgEl(g, 'g', { 'data-part': '酒精' }), 'g', { 'clip-path': nbpClip(g, kb.inner) }), asf = sb - 90;
    svgEl(ag, 'rect', { x: -50, y: asf, width: 100, height: 90 }, 'bd-nbp-alcohol');
    if (t > 0) svgEl(ag, 'rect', { x: -50, y: asf, width: 100, height: 90, style: 'fill-opacity: ' + bioR(t) }, 'bd-nbp-alcohol-green');
    var leafG = svgEl(g, 'g', { 'data-part': '叶片' }), lc = [0, sb - 46];
    var l1 = nbpGeranium(leafG, lc, 32, null, 'bd-nbp-leaf', 'bd-nbp-vein');
    l1.setAttribute('transform', l1.getAttribute('transform') + ' rotate(-20)');
    if (t > 0) { var l2 = nbpGeranium(leafG, lc, 32, null, 'bd-nbp-leaf-pale', 'bd-nbp-vein-pale'); l2.setAttribute('transform', l1.getAttribute('transform')); l2.setAttribute('style', 'opacity: ' + bioR(t)); }
    kb.front();
    // 名称都在右边：左边是铁架台的立杆，引线不穿过它
    A['小烧杯'] = [50, sb - 130]; A['酒精'] = [36, sb - 14]; A['叶片'] = [lc[0] + 20, lc[1] - 10];
    out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '大烧杯': 'right', '小烧杯': 'right', '叶片': 'right', '酒精': 'right', '酒精灯': 'right' } }), [-160, -620, 130, 4]);
    out.leaf = st.P(lc);
    return out;
  }
  // 培养皿（俯视）和平放在里面的叶片
  var dish = svgEl(g, 'g', { 'data-part': '培养皿' });
  svgEl(dish, 'circle', { cx: 0, cy: 0, r: 190 }, 'bd-glass-fill');
  A['培养皿'] = [-180, 60];
  if (step === 'rinse') { svgEl(svgEl(g, 'g', { 'data-part': '清水' }), 'circle', { cx: 0, cy: 0, r: 176 }, 'bd-nbp-water'); A['清水'] = [-150, -60]; }
  var lc2 = [0, -6], R2 = 128, leafPath = nbpGeraniumPath(R2), clipLeaf = nbpClip(g, leafPath), lt = 'translate(' + lc2[0] + ',' + lc2[1] + ')';
  var stained = step === 'result' ? 1 : step === 'iodine' ? t : 0, blue = co2 ? co2 === 'normal' : true;
  var mk = mask ? 'M ' + bioR(mask[0] * R2) + ' ' + bioR(mask[1] * R2) + ' H ' + bioR(mask[2] * R2) + ' V ' + bioR(mask[3] * R2) + ' H ' + bioR(mask[0] * R2) + ' Z' : null;
  var drawLeaf = function (name, clipD, inverse) {
    var pg = svgEl(g, 'g', { 'data-part': name }), lg = svgEl(pg, 'g', { transform: lt });
    var hold = clipD ? svgEl(lg, 'g', { 'clip-path': nbpClip(lg, inverse ? 'M -400 -400 H 400 V 400 H -400 Z ' + clipD : clipD, inverse) }) : lg;
    svgEl(hold, 'path', { d: leafPath }, 'bd-nbp-leaf-pale');
    var on = blue && !(name === '遮光部分');
    if (stained > 0) svgEl(hold, 'path', { d: leafPath, style: 'fill-opacity: ' + bioR(stained) }, on ? 'bd-nbp-leaf-blue' : 'bd-nbp-leaf-iodine');
    [45, 95, 140, 180, 220, 265, 315].forEach(function (f) {
      var th = (90 + f) * Math.PI / 180;
      svgEl(hold, 'path', { d: 'M 0 ' + bioR(NBP_SINUS * R2) + ' L ' + bioR(Math.cos(th) * 0.8 * R2) + ' ' + bioR(Math.sin(th) * 0.8 * R2) }, 'bd-nbp-vein-pale');
    });
    return pg;
  };
  if (mk && stained > 0) {
    drawLeaf('见光部分', mk, true);
    drawLeaf('遮光部分', mk, false);
    A['见光部分'] = [-60, -40]; A['遮光部分'] = [R2 * 0.7, -20];
  } else { drawLeaf('叶片'); A['叶片'] = [-60, -40]; }
  svgEl(g, 'path', { d: leafPath, transform: lt }, 'bd-nbp-leaf-line');
  if (step === 'iodine') {
    var ig = svgEl(g, 'g', { 'data-part': '碘液' });
    dropper(ig, 30, -120, { drop: true, liquidCls: 'bd-nbp-iodine-drop' });
    A['碘液'] = [30, -200];
  }
  svgEl(dish, 'circle', { cx: 0, cy: 0, r: 190 }, 'bd-glass');
  svgEl(g, 'circle', { cx: 0, cy: 0, r: 176 }, 'bd-nbp-dish-rim');
  shine(g, 'M -150 -96 A 178 178 0 0 1 -60 -168', 6);
  out = nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '培养皿': 'left' } }), [-195, step === 'iodine' ? -400 : -195, 195, 195]);
  out.leaf = st.P(lc2);
  if (stained > 0) out.blue = blue && stained >= 1;
  return out;
}

// ======== 孢子植物 ========

// 衣藻（单细胞）：人教版七上图 3-1。细胞卵圆形，前端两条细鞭毛；外面一层薄的细胞壁，杯状叶绿体紧贴在壁里面，细胞核在杯口里，眼点红色在前端一侧，杯底一个蛋白核。
// c 是细胞中心，k 缩放，rot 旋转（度）；parts 为真时各结构分组（data-part）。返回结构上放引线的点（g 的坐标）。
var NBP_CHLAMY = [[0, -160], [64, -128], [104, -40], [108, 50], [78, 130], [0, 164], [-78, 130], [-108, 50], [-104, -40], [-64, -128]];
function nbpChlamy(g, c, k, rot, parts) {
  var cg = svgEl(g, 'g', { transform: 'translate(' + bioR(c[0]) + ',' + bioR(c[1]) + ') rotate(' + (rot || 0) + ') scale(' + k + ')' });
  var P = function (n) { return parts ? svgEl(cg, 'g', { 'data-part': n }) : cg; };
  var sc = function (p, f) { return [p[0] * f, p[1] * f + 6 * (1 - f)]; };
  var body = function (f) { return bioCurve(NBP_CHLAMY.map(function (p) { return sc(p, f); }), true); };
  var fl = P('鞭毛');
  [-1, 1].forEach(function (d) {
    svgEl(fl, 'path', { d: 'M ' + d * 8 + ' -158 C ' + d * 18 + ' -240 ' + d * 8 + ' -300 ' + d * 60 + ' -330 S ' + d * 150 + ' -350 ' + d * 210 + ' -330' }, 'bd-nbp-flag');
  });
  // 细胞壁是一圈细的橙边：壁的外缘 1.0，细胞质从 0.96 起
  svgEl(P('细胞壁'), 'path', { d: body(1) }, 'bd-nbp-chl-wall');
  svgEl(cg, 'path', { d: body(0.96) }, 'bd-nbp-chl-cyto');
  // 杯状叶绿体：外缘就是细胞质的外缘（从左上沿壁绕过杯底到右上），内缘是杯口里的 U 形
  var rim = [9, 8, 7, 6, 5, 4, 3, 2, 1].map(function (i) { return sc(NBP_CHLAMY[i], 0.96); });
  var cup = bioSample(rim, false, 8).concat(bioSample([[44, -114], [42, -40], [36, 36], [0, 80], [-36, 36], [-42, -40], [-44, -114]], false, 8));
  svgEl(P('叶绿体'), 'path', { d: bioPoly(cup) + ' Z' }, 'bd-nbp-chl-plast');
  svgEl(cg, 'circle', { cx: 0, cy: 112, r: 13 }, 'bd-nbp-pyrenoid');
  svgEl(P('细胞核'), 'circle', { cx: 0, cy: -20, r: 30 }, 'bd-bio-nucleus-sm');
  svgEl(P('眼点'), 'ellipse', { cx: -70, cy: -86, rx: 9, ry: 14, transform: 'rotate(28 -70 -86)' }, 'bd-nbp-eyespot');
  var a = (rot || 0) * Math.PI / 180, W = function (p) { return [c[0] + (p[0] * Math.cos(a) - p[1] * Math.sin(a)) * k, c[1] + (p[0] * Math.sin(a) + p[1] * Math.cos(a)) * k]; };
  // 鞭毛的点放在右鞭毛竖直的一段上，名称在右边，引线向右离开鞭毛
  return { '鞭毛': W([14, -222]), '眼点': W([-70, -86]), '叶绿体': W([-80, 40]), '叶绿体.右': W([80, 40]), '细胞核': W([0, -20]), '细胞核.右': W([20, -20]), '细胞壁': W([105, -40]), '细胞壁.左': W([-105, -40]), cell: W([0, 0]) };
}

// 螺旋带状的叶绿体（侧面看）：中线是正弦 o = −amp·cos θ，θ 每走 2π 前进一个螺距 pitch。θ 在 [2kπ, (2k+1)π] 的半圈在前面（从上缘斜到下缘，深绿），
// 另半圈在后面（浅绿），先画后面再画前面；带宽 w，两条边各一道墨线，转弯处前后两段的墨线接成一条。map(s, o) 把沿丝的长度 s、横向偏移 o 换成坐标。
function nbpHelix(g, map, s0, s1, pitch, amp, w, cls) {
  var segs = { back: [], front: [] }, half = pitch / 2;
  for (var k = 0; s0 + k * half < s1; k++) {
    var pts = [], L = [], R = [], e = (k % 2 + 2) % 2 ? 0.12 : 0;   // 后半圈两头各多画一点，压在前半圈下面，接缝不露底
    for (var i = 0; i <= 16; i++) {
      var th = (k - e + (1 + 2 * e) * i / 16) * Math.PI;
      pts.push([s0 + pitch * th / (2 * Math.PI), -amp * Math.cos(th)]);
    }
    pts.forEach(function (p, i) {
      var a = pts[Math.max(0, i - 1)], b = pts[Math.min(16, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
      L.push(map(p[0] - dy / m * w / 2, p[1] + dx / m * w / 2)); R.push(map(p[0] + dy / m * w / 2, p[1] - dx / m * w / 2));
    });
    segs[(k % 2 + 2) % 2 === 0 ? 'front' : 'back'].push([L, R]);
  }
  ['back', 'front'].forEach(function (side) {
    segs[side].forEach(function (q) {
      svgEl(g, 'path', { d: bioPoly(q[0].concat(q[1].slice().reverse())) + ' Z' }, side === 'front' ? cls[0] : cls[1]);
      svgEl(g, 'path', { d: bioPoly(q[0]) + ' ' + bioPoly(q[1]) }, 'bd-nbp-spi-edge');
    });
  });
}

// 水绵的一段（多细胞，细胞连成丝）：苏教版八上图 14-2。从 (x0, yc) 起向右 n 个细胞，每个长 L、宽 H（教材一个细胞长约为丝宽的 3 倍）。
// 细胞壁外一层，细胞膜贴着壁，中间是大液泡，带状叶绿体螺旋盘绕（每个细胞两圈），细胞核在中央。返回第 wantCell 个细胞上各结构的点。
function nbpSpiro(g, x0, yc, n, L, H, parts, wantCell) {
  var P = function (name) { return parts ? svgEl(g, 'g', { 'data-part': name }) : g; }, out = {};
  var wall = P('细胞壁'), mem = P('细胞膜'), vac = P('液泡'), pl = P('叶绿体'), nu = P('细胞核'), x1 = x0 + n * L, w = 7, pitch = L / 2;
  var inner = H / 2 - w - 4, bw = H * 0.17, amp = inner - bw / 2 - 3;
  svgEl(wall, 'rect', { x: x0, y: yc - H / 2, width: n * L, height: H, rx: 6 }, 'bd-nbp-spi-wall');
  for (var i = 0; i < n; i++) {
    var cx = x0 + i * L;
    svgEl(mem, 'rect', { x: cx + w, y: yc - H / 2 + w, width: L - 2 * w, height: H - 2 * w, rx: 4 }, 'bd-nbp-spi-mem');
    svgEl(vac, 'rect', { x: cx + w + 4, y: yc - H / 2 + w + 4, width: L - 2 * w - 8, height: H - 2 * w - 8, rx: 3 }, 'bd-nbp-spi-vac');
    var hc = svgEl(pl, 'g', { 'clip-path': nbpClip(g, 'M ' + (cx + w + 2) + ' ' + (yc - H / 2) + ' H ' + (cx + L - w - 2) + ' V ' + (yc + H / 2) + ' H ' + (cx + w + 2) + ' Z') });
    nbpHelix(hc, function (s, o) { return [s, yc + o]; }, cx + w, cx + L - w, pitch, amp, bw, ['bd-nbp-spi-plast', 'bd-nbp-spi-plast-back']);
    svgEl(nu, 'ellipse', { cx: cx + L / 2, cy: yc, rx: 12, ry: 9 }, 'bd-nbp-spi-nucleus');
    if (i) svgEl(wall, 'path', { d: 'M ' + cx + ' ' + (yc - H / 2) + ' V ' + (yc + H / 2) }, 'bd-nbp-spi-septum');
    if (i === (wantCell || 0)) {
      // 叶绿体的点在第二圈前半圈的下段（θ = 0.75π），液泡的点在右端带子下面的空处
      out = { '细胞壁': [cx + L - 3, yc - H * 0.3], '细胞膜': [cx + L - w - 1, yc - H * 0.18], '细胞核': [cx + L / 2, yc],
        '叶绿体': [cx + w + pitch * 1.375, yc + amp * 0.71], '液泡': [cx + L - w - 20, yc + inner - 6] };
    }
  }
  svgEl(wall, 'rect', { x: x0, y: yc - H / 2, width: n * L, height: H, rx: 6 }, 'bd-nbp-spi-line');
  out.end = [x1, yc];
  return out;
}

// 低倍视野里的一条水绵丝：沿过 ctrl 各点的平滑曲线，宽 H，每隔 3H 一道横壁，丝里一条螺旋带。返回丝中线的量度（bioAt 取点用）。
function nbpFilament(g, ctrl, H) {
  var line = bioMeasure(bioSample(ctrl, false, 12)), len = line.len, axis = [];
  for (var s = 0; s <= len; s += 6) axis.push(bioAt(line, s / len).p);
  axis.push(ctrl[ctrl.length - 1]);
  var map = function (s2, o) { var q = bioAt(line, s2 / len), a = q.angle; return [q.p[0] - Math.sin(a) * o, q.p[1] + Math.cos(a) * o]; };
  var tube = nbpRibbon(axis, H, H), fg = svgEl(g, 'g', {});
  svgEl(fg, 'path', { d: tube }, 'bd-nbp-spi-wall');
  svgEl(fg, 'path', { d: nbpRibbon(axis, H - 6, H - 6) }, 'bd-nbp-spi-vac');
  nbpHelix(svgEl(fg, 'g', { 'clip-path': nbpClip(g, tube) }), map, 0, len, H * 1.5, H / 2 - 7, 5, ['bd-nbp-spi-plast', 'bd-nbp-spi-plast-back']);
  for (s = 3 * H; s < len - 10; s += 3 * H) svgEl(fg, 'path', { d: bioPoly([map(s, -H / 2), map(s, H / 2)]) }, 'bd-nbp-spi-septum');
  svgEl(fg, 'path', { d: tube }, 'bd-nbp-spi-thin');
  return line;
}

// 葫芦藓的一株：(0, 0) 是植株基部（地面）。量自人教版七上「观察与思考」葫芦藓：茎矮小直立，叶小而尖、螺旋着生，在茎顶簇生成莲座状；
// 基部一丛细的须状假根；茎顶长出细长的红色蒴柄（约为植株高的 5 倍），顶端弯下，挂一个长梨形（葫芦形）的孢蒴，
// 孢蒴长约为宽的 2.9 倍，近蒴柄一端细（蒴颈），远端粗圆，顶上罩着蒴帽，蒴帽伸出一个细长的尖，孢蒴轴线向下倾约 15°。
function nbpMoss(g, A) {
  var rg = svgEl(g, 'g', { 'data-part': '假根' });
  [[-3, 0, -18, 30, -30, 66], [0, 0, 2, 40, -6, 84], [3, 0, 18, 32, 28, 68], [-1, 4, -10, 34, -16, 78], [1, 4, 10, 38, 12, 80]].forEach(function (r) {
    svgEl(rg, 'path', { d: 'M ' + r[0] + ' ' + r[1] + ' Q ' + r[2] + ' ' + r[3] + ' ' + r[4] + ' ' + r[5] }, 'bd-nbp-rhizoid');
  });
  [[-20, 34, -34, 46], [-5, 52, 6, 64], [22, 44, 36, 52]].forEach(function (b) {
    svgEl(rg, 'path', { d: 'M ' + b[0] + ' ' + b[1] + ' L ' + b[2] + ' ' + b[3] }, 'bd-nbp-rhizoid');
  });
  A['假根'] = [-24, 50];
  // 叶：茎下部几片小叶贴着茎斜生；茎顶十来片较长的尖叶向四周展开，簇生成莲座状。转到茎后面的叶先画、颜色浅一档。[偏离竖直的角度（度，右正左负）, 长, 着生高度, 在后面]
  var leaves = [[-40, 16, -18, 1], [42, 18, -30, 0], [-44, 20, -44, 0], [40, 22, -56, 1],
    [-18, 40, -100, 1], [22, 42, -98, 1], [-55, 38, -88, 1], [58, 40, -86, 1], [-80, 30, -72, 1], [80, 30, -70, 1],
    [-36, 46, -92, 0], [38, 46, -90, 0], [-66, 36, -78, 0], [68, 36, -76, 0], [4, 34, -104, 0]].map(function (q) { return { ang: -90 + q[0], L: q[1], y: q[2], back: !!q[3] }; });
  var lg = svgEl(g, 'g', { 'data-part': '叶' }), leaf = function (q) {
    svgEl(this, 'path', { d: bioCurve([[0, 0], [q.L * 0.25, -q.L * 0.14], [q.L * 0.6, -q.L * 0.11], [q.L, 0], [q.L * 0.6, q.L * 0.11], [q.L * 0.25, q.L * 0.14]], true), transform: 'translate(0,' + bioR(q.y) + ') rotate(' + bioR(q.ang) + ')' }, q.back ? 'bd-nbp-moss-leaf-back' : 'bd-nbp-moss-leaf');
  };
  leaves.filter(function (q) { return q.back; }).forEach(leaf, lg);
  var sg = svgEl(g, 'g', { 'data-part': '茎' });
  svgEl(sg, 'path', { d: nbpRibbon([[0, 4], [0, -50], [0, -104]], 8, 6) }, 'bd-nbp-moss-stem');
  A['茎'] = [0, -14]; A['叶'] = [18, -83];
  // 蒴柄和孢蒴
  var seta = bioSample([[0, -100], [-4, -380], [4, -600], [24, -662], [44, -668]], false, 8), end = seta[seta.length - 1];
  svgEl(g, 'path', { d: nbpRibbon(seta, 6, 5) }, 'bd-nbp-seta');
  leaves.filter(function (q) { return !q.back; }).forEach(leaf, svgEl(g, 'g', { 'data-part': '叶' }));   // 前面的叶压住蒴柄的基部
  var rot = 15, cpg = svgEl(g, 'g', { 'data-part': '孢蒴', transform: 'translate(' + bioR(end[0] - 3) + ',' + bioR(end[1]) + ') rotate(' + rot + ')' });
  svgEl(cpg, 'path', { d: bioCurve([[0, -4], [26, -8], [60, -19], [92, -22], [116, -15], [126, 0], [116, 15], [92, 22], [60, 19], [26, 8], [0, 4]], true) }, 'bd-nbp-capsule');
  svgEl(cpg, 'path', { d: 'M 110 -16 C 122 -14 130 -8 138 -3 L 204 0 L 138 3 C 130 8 122 14 110 16 C 116 6 116 -6 110 -16 Z' }, 'bd-nbp-calyptra');
  var ra = rot * Math.PI / 180, W = function (p) { return [end[0] - 3 + p[0] * Math.cos(ra) - p[1] * Math.sin(ra), end[1] + p[0] * Math.sin(ra) + p[1] * Math.cos(ra)]; };
  A['孢蒴'] = W([62, -19]);   // 上沿：引线向右走在孢蒴和蒴帽上方
}

// 一片蕨叶（羽状复叶）：叶柄从 base 弯着长到 tip，两侧羽片向叶尖渐小。back 为真时看的是叶背面，每片羽片沿中脉两侧各一列褐色的孢子囊群（人教版七上图 3-8），
// 点的直径和间距按羽片长缩放，裁在羽片轮廓里；太小的羽片不画。返回中段两侧羽片上的点 pinna（右侧）、pinnaL（左侧）。
function nbpFrond(g, base, ctrl, tip, n, Lmax, back) {
  var axis = nbpQuadPts(base, ctrl, tip, 40), res = {};
  for (var i = 2; i <= n; i++) {
    var u = 0.12 + 0.86 * i / n, k = Math.round(u * 40), p = axis[Math.min(40, k)], q = axis[Math.min(40, k + 1)] || p, r0 = axis[Math.max(0, k - 1)];
    var ang = Math.atan2(q[1] - r0[1], q[0] - r0[0]) * 180 / Math.PI, L = Lmax * Math.min(1, 1.25 * (1 - u)) * (u < 0.3 ? 0.7 + u : 1);
    [-1, 1].forEach(function (d) {
      var a = ang + d * 62, pg = svgEl(g, 'g', { transform: 'translate(' + bioR(p[0]) + ',' + bioR(p[1]) + ') rotate(' + bioR(a) + ')' }), shape = nbpLeafShape(L, L * 0.3);
      svgEl(pg, 'path', { d: shape }, back ? 'bd-nbp-fern-back' : 'bd-nbp-fern');
      svgEl(pg, 'path', { d: 'M 2 0 H ' + bioR(L * 0.85) }, 'bd-nbp-vein');
      if (back && L >= 34) {
        var r = L * 0.034, m = Math.max(2, Math.floor(L * 0.5 / (r * 3.2)) + 1), sg = svgEl(pg, 'g', { 'clip-path': nbpClip(pg, shape) });
        for (var j = 0; j < m; j++) [-1, 1].forEach(function (e) {
          svgEl(sg, 'circle', { cx: bioR(L * (0.22 + 0.5 * j / (m - 1))), cy: bioR(e * L * 0.068), r: bioR(r) }, 'bd-nbp-sorus');
        });
      }
      if (i === Math.round(n * 0.45)) { var aa = a * Math.PI / 180; res[d === 1 ? 'pinna' : 'pinnaL'] = [p[0] + Math.cos(aa) * L * 0.45, p[1] + Math.sin(aa) * L * 0.45]; }
    });
  }
  svgEl(g, 'path', { d: nbpRibbon(axis, 7, 2) }, 'bd-nbp-rachis');
  res.mid = axis[12];
  return res;
}

// 孢子植物：藻类（衣藻、水绵）、苔藓（葫芦藓）、蕨类。人教版七上图 3-1（淡水藻类）、苏教版八上图 14-1、14-2（衣藻、水绵及其细胞结构）、人教版七上「观察与思考」葫芦藓、图 3-7、3-8（蕨和孢子囊群）。
// opts = { type（'chlamydomonas' 衣藻，默认 | 'spirogyra' 水绵 | 'moss' 葫芦藓 | 'fern' 蕨）,
//          zoom（衣藻、水绵：默认 true 画一个细胞放大（水绵画相连的三个细胞）；false 画显微镜低倍视野里的样子：几个游动的衣藻、几条交错的水绵丝）, 以及共用 opts }。
// (x, y)：衣藻、水绵是细胞（视野）中心；葫芦藓、蕨是植株基部的地面。scale 1 时衣藻细胞约 220×330（含鞭毛约 440×500），水绵三个细胞约 810×96，
// 视野是半径 300 的圆；葫芦藓约 260 宽、780 高（含孢蒴和假根）；蕨约 560 宽、640 高（地上 460，地下 180）。
// 结构：衣藻 鞭毛、眼点、叶绿体、细胞核、细胞壁；水绵 细胞壁、细胞膜、细胞核、叶绿体、液泡；葫芦藓 孢蒴、叶、茎、假根；蕨 叶、茎（地下）、根、孢子囊群（右边一片叶画背面）。
// 低倍视野只有一个结构「衣藻」或「水绵」。三类并排比较：藻类没有根、茎、叶的分化；苔藓有类似茎和叶的分化，根是假根，没有输导组织；蕨有根、茎、叶，有输导组织。
function sporePlant(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, type = ['spirogyra', 'moss', 'fern'].indexOf(opts.type) >= 0 ? opts.type : 'chlamydomonas', zoom = opts.zoom !== false;
  var st = nbpStage(parent, x, y, s), g = st.g, A = {}, box, k;
  if ((type === 'chlamydomonas' || type === 'spirogyra') && !zoom) {
    var field = 'M -300 0 A 300 300 0 1 0 300 0 A 300 300 0 1 0 -300 0 Z', fg = svgEl(g, 'g', { 'clip-path': nbpClip(g, field) });
    svgEl(fg, 'path', { d: field }, 'bd-nbp-water-field');
    var name = type === 'spirogyra' ? '水绵' : '衣藻', pg = svgEl(fg, 'g', { 'data-part': name });
    if (type === 'spirogyra') {
      // 三条丝，从后往前画：后面的丝被前面的丝压住，交叉处后面那条的墨线断开（人教版七上图 3-1 的水绵丝也是这样交错）
      var lines = [
        [[-340, -170], [-120, -110], [100, -150], [340, -90]],
        [[-330, 190], [-80, 60], [120, -40], [330, -230]],
        [[-250, -300], [-150, -60], [10, 140], [170, 330]]
      ].map(function (c) { return nbpFilament(pg, c, 30); });
      A['水绵'] = bioAt(lines[1], 0.3).p;
    } else {
      [[-150, -120, 20], [120, -150, -30], [-40, 60, 160], [170, 90, 70], [-190, 150, -60]].forEach(function (c) { nbpChlamy(pg, [c[0], c[1]], 0.22, c[2], false); });
      A['衣藻'] = [-150, -110];
    }
    svgEl(g, 'path', { d: field }, 'bd-nbp-field');
    return nbpFinish(st, A, bioWith(opts, { elbow: true }), [-300, -300, 300, 300]);
  }
  if (type === 'chlamydomonas') {
    var ch = nbpChlamy(g, [0, 0], 1, 0, true);
    for (k in ch) if (k !== 'cell') A[k] = ch[k];
    box = [-215, -350, 215, 170];
    return nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '鞭毛': 'right', '眼点': 'left', '细胞核': 'right', '叶绿体': 'left', '细胞壁': 'right' } }), box);
  }
  if (type === 'spirogyra') {
    var sp = nbpSpiro(g, -405, 0, 3, 270, 96, true, 2);
    ['细胞壁', '细胞膜', '细胞核', '叶绿体', '液泡'].forEach(function (n) { A[n] = sp[n]; });
    return nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '细胞壁': 'right', '细胞膜': 'right', '细胞核': 'right', '叶绿体': 'right', '液泡': 'right' } }), [-405, -48, 405, 48]);
  }
  if (type === 'moss') {
    nbpMoss(g, A);
    return nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '孢蒴': 'right', '叶': 'right', '茎': 'left', '假根': 'left' } }), [-70, -700, 240, 92]);
  }
  // 蕨：地下横走的茎，下面长出须状的根，地上几片羽状复叶
  svgEl(g, 'path', { d: 'M -280 0 H 280 V 160 Q 280 180 260 180 H -260 Q -280 180 -280 160 Z' }, 'bd-nbp-bed');
  var rg = svgEl(g, 'g', { 'data-part': '根' });
  for (var i = 0; i < 9; i++) nbpRoot(rg, [-200 + i * 50, 60], Math.PI / 2 + [-0.35, 0.2, -0.1, 0.4, -0.3, 0.1, 0.35, -0.2, 0.3][i], [96, 70, 108, 80, 100, 74, 104, 86, 92][i], 6, 'bd-nbp-fern-rootfill', { lat: 40 });
  A['根'] = [-150, 100];
  svgEl(svgEl(g, 'g', { 'data-part': '茎' }), 'path', { d: nbpRibbon(nbpQuadPts([-230, 56], [0, 30], [230, 52], 16), 26, 20) }, 'bd-nbp-rhizome');
  A['茎'] = [-200, 54];
  var lg = svgEl(g, 'g', { 'data-part': '叶' });
  var f1 = nbpFrond(lg, [-120, 50], [-170, -200], [-250, -380], 14, 92, false);
  nbpFrond(lg, [-10, 44], [0, -240], [40, -460], 16, 104, false);
  var bg = svgEl(g, 'g', { 'data-part': '孢子囊群' }), f3 = nbpFrond(bg, [110, 46], [180, -180], [260, -350], 13, 96, true);
  A['叶'] = f1.pinnaL; A['孢子囊群'] = f3.pinna;   // 名称在哪侧，点就放在哪侧最外面一片叶的外侧羽片上，引线不穿过别的叶
  return nbpFinish(st, A, bioWith(opts, { elbow: true, sides: { '叶': 'left', '孢子囊群': 'right', '根': 'left', '茎': 'left' } }), [-290, -470, 300, 182]);
}
