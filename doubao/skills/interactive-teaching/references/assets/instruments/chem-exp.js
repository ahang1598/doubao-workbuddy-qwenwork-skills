// @requires instruments/lab.js instruments/mechanics.js
/* 器材 · 化学实验装置：filterSetup（过滤）、pourLiquid（倾倒液体）、oxygenContentSetup（测定空气里氧气的含量）、
 * conservationSetup（质量守恒实验）、electrolyzer（电解水）、combustionCondition（燃烧的条件）。
 * 每个函数画一整套教材装置，单件器材用 lab.js（beaker、flask、gasBottle、testTube、ironStand、alcoholLamp）
 * 和 mechanics.js 的 mechRot（托盘天平照化学教材另画，见 cexpBalance），第一行 @requires 把它们拼在前面。
 * 依赖 components.js 的 svgEl，art.js 的 art()、shine()、rod()、metalWire()、callouts()。约定见 instruments.md。
 * 现象（燃不燃、进水多少、天平偏不偏）由页面的 model 定；函数给出教材的默认结果，opts 可以改。 */

// —— 内部工具（cexp 前缀） ——

// 玻璃管、玻璃棒：沿路径 d 画墨线，中间压一道浅色，总宽 w（默认 14）。liquid 为真时中间是液体色（导管里有水）。
// flat 为真时两端是平口（导管口）：管壁两条线在端口不连起来；玻璃棒用圆头。
function cexpTube(g, d, w, liquid, flat) {
  w = w || 14;
  var f = flat ? ' bd-cexp-flat' : '';
  svgEl(g, 'path', { d: d, style: 'stroke-width: ' + w + 'px' }, 'bd-ink' + f);
  return svgEl(g, 'path', { d: d, style: 'stroke-width: ' + (w - 6) + 'px' }, 'bd-cexp-tube-core' + (liquid ? ' bd-cexp-tube-water' : '') + f);
}
// 点列 → 闭合或不闭合的路径
function cexpPath(pts, close) {
  return pts.map(function (p, i) { return (i ? 'L ' : 'M ') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join(' ') + (close ? ' Z' : '');
}
// 名称：教材的引线横平竖直。items = [[名称, [x, y]], …]，side 指定放哪侧（可选）。
function cexpLabels(g, items, box, opts) {
  if (!opts.labels) return {};
  var only = Array.isArray(opts.labels) ? opts.labels : null;
  var list = items.filter(function (it) { return !only || only.indexOf(it[0]) >= 0; }).map(function (it) { return { name: it[0], at: it[1], side: it[2] }; });
  return callouts(g, list, box, { elbow: true, highlight: opts.highlight, hidden: opts.hidden, side: opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null });
}
// 液体的竖直一股：从 a 流到 b，宽 w
function cexpStream(g, a, b, w, cls) {
  return svgEl(g, 'path', { d: 'M ' + a[0] + ' ' + a[1] + ' L ' + b[0] + ' ' + b[1], style: 'stroke-width: ' + (w || 6) + 'px' }, 'bd-cexp-stream ' + (cls || ''));
}

// —— 过滤 ——

// 过滤（人教版九上图 4-15、图 4-16）：铁架台的铁圈上放漏斗，漏斗里是折好的滤纸；玻璃棒斜靠在三层滤纸一边，
// 盛浑浊液体的烧杯尖口靠着玻璃棒倒入；漏斗下端紧靠下方烧杯的内壁，滤液沿杯壁流下。(x, y) 是铁架台底座底面中心。
// 「一贴二低三靠」：滤纸紧贴漏斗内壁；滤纸边缘低于漏斗口，液面低于滤纸边缘；烧杯尖口靠玻璃棒，玻璃棒末端靠三层滤纸一边，漏斗下端靠烧杯内壁。
// opts = { pour（倾倒进程 0…1：0 还没倒，1 倒完）, errors（错误操作数组，见下）, labels, highlight, hidden,
//          fold（0…3：不画装置，只画过滤器准备的第 Ⅰ…Ⅳ 步，(x, y) 是这一步图形的中心） }。
// errors：'loose' 滤纸没贴紧（纸和漏斗壁之间有气泡）、'high' 液面高于滤纸边缘（浑浊液体从纸和漏斗之间流下，滤液浑浊）、
//         'noRod' 没用玻璃棒引流（液体直接倒进漏斗，溅出）、'stem' 漏斗下端没靠烧杯内壁（滤液滴落溅起）。
// 返回 { mouth: 漏斗口中心, tip: 漏斗下端, rodTip: 玻璃棒末端, spout: 倾倒烧杯的尖口, surface: 漏斗里的液面纵坐标（没有液体时是漏斗口纵坐标）,
//        turbid: 滤液是否浑浊 }；fold 时返回 { center }。
function filterSetup(parent, x, y, opts) {
  if (opts.fold != null) return cexpFold(parent, x, y, Math.max(0, Math.min(3, Math.round(opts.fold))));
  var err = opts.errors || [], pour = Math.max(0, Math.min(1, opts.pour || 0));
  function has(e) { return err.indexOf(e) >= 0; }
  // 漏斗口中心 (x, fy)；铁圈在口下 21，正好卡住锥面。漏斗下端在烧杯口以下约 1/4 杯高处
  var g = svgEl(parent, 'g'), fy = y - 507, ry = 0.19;
  var stand = ironStand(g, x, y, { height: 840, ringY: y - fy - 21 });
  // 接滤液的小烧杯放在铁架台底座上（照图 4-16：杯宽约为漏斗口宽的 0.8，杯高约为锥高的 1.3 倍）。
  // 漏斗下端（斜口长的一侧）贴住烧杯左内壁；没贴时烧杯往右放，漏斗下端悬在杯里
  var bx = has('stem') ? x + 40 : x + 76, turbid = has('high');
  var low = cexpSmallBeaker(g, bx, y - 30, 0.36 * pour, turbid ? 'bd-cexp-muddy' : 'bd-liquid');
  // 漏斗后层、滤纸、漏斗里的液体、漏斗前层
  var F = art(g, 'cexp-funnel', x, fy), tip = F.anchors.tip;
  var inset = has('loose') ? 10 : 3;
  function R(yy) { return 104 - 92 * (yy - fy) / 146 - inset; }   // 滤纸锥面在高度 yy 处的半径（漏斗半径减去缝隙）
  var py = fy + 14, pr = R(py), apex = fy + 150;
  svgEl(g, 'path', { d: 'M ' + (x - pr) + ' ' + py + ' A ' + pr + ' ' + pr * ry + ' 0 0 1 ' + (x + pr) + ' ' + py + ' L ' + (x + 6) + ' ' + (fy + 144) + ' Q ' + x + ' ' + apex + ' ' + (x - 6) + ' ' + (fy + 144) + ' Z' }, 'bd-cexp-paper');
  svgEl(g, 'path', { d: 'M ' + (x - pr) + ' ' + py + ' A ' + pr + ' ' + pr * ry + ' 0 0 0 ' + (x + pr) + ' ' + py }, 'bd-ink bd-thin');   // 滤纸口沿朝前的半圈
  svgEl(g, 'path', { d: 'M ' + (x + 26) + ' ' + (py + pr * ry - 1) + ' L ' + x + ' ' + (apex - 4) }, 'bd-ink bd-thin');   // 折痕：右边是三层的一边
  var surface = null, flowing = pour > 0 && pour < 1;
  if (pour > 0) {
    var ly = has('high') ? fy + 8 : pour < 1 ? py + 34 : fy + 104, lr = has('high') ? 104 - 92 * 8 / 146 - 2 : R(ly);
    svgEl(g, 'path', { d: 'M ' + (x - lr) + ' ' + ly + ' A ' + lr + ' ' + lr * ry + ' 0 0 0 ' + (x + lr) + ' ' + ly + ' L ' + (x + 6) + ' ' + (fy + 144) + ' Q ' + x + ' ' + apex + ' ' + (x - 6) + ' ' + (fy + 144) + ' Z' }, 'bd-cexp-muddy');
    svgEl(g, 'ellipse', { cx: x, cy: ly, rx: lr, ry: lr * ry }, 'bd-cexp-muddy bd-cexp-surface' + (has('high') ? ' bd-cexp-surface-alert' : ''));
    surface = ly;
  }
  if (has('loose')) [[44, 6], [78, 5], [110, 4]].forEach(function (b) {   // 纸和漏斗壁之间的气泡
    var yy = fy + b[0], r = 104 - 92 * b[0] / 146 - 5;
    svgEl(g, 'circle', { cx: x - r, cy: yy, r: b[1] }, 'bd-cexp-bubble');
  });
  F.front();
  // 铁圈朝前的半圈压在漏斗前面
  var ringY = stand.ring[1];
  ['bd-cexp-ring-ink', 'bd-cexp-ring'].forEach(function (c) { svgEl(g, 'path', { d: 'M ' + (x - 96) + ' ' + ringY + ' A 96 18 0 0 0 ' + (x + 96) + ' ' + ringY }, c); });
  // 滤液：贴壁时沿烧杯内壁流下；没贴时一滴滴落下
  if (flowing) {
    if (has('stem')) {
      [14, 44].forEach(function (d) { cexpDrop(g, tip[0] + 4, tip[1] + d, turbid ? 'bd-cexp-muddy' : 'bd-liquid'); });
    } else {
      cexpStream(g, [tip[0] + 4, tip[1] - 2], [tip[0] + 4, low.surface], 4, turbid ? 'bd-cexp-muddy' : 'bd-liquid');
    }
  }
  // 玻璃棒：下端轻靠在三层滤纸一边，向左上斜出；倾倒的烧杯尖口靠在棒上
  var rodTip = [x + 28, fy + 64], k = Math.PI / 180, ra = 22 * k, rodTop = [rodTip[0] - 400 * Math.sin(ra), rodTip[1] - 400 * Math.cos(ra)];
  var touch = [rodTip[0] - 150 * Math.sin(ra), rodTip[1] - 150 * Math.cos(ra)];
  if (!has('noRod')) cexpTube(g, 'M ' + rodTip[0] + ' ' + rodTip[1] + ' L ' + rodTop[0] + ' ' + rodTop[1], 12);
  var spoutAt = has('noRod') ? [x + 60, fy - 120] : [touch[0] + 8, touch[1]];
  // 还没倒时烧杯倾斜得少，液面低于尖口；倒的过程中尖口压低到液面
  var spout = cexpPourBeaker(g, spoutAt, pour > 0 ? -78 : -58, pour > 0 ? 1 - pour : 0.7);
  if (flowing) {
    if (has('noRod')) {   // 直接倒：液流落进漏斗，冲破滤纸、溅出
      svgEl(g, 'path', { d: 'M ' + spout[0] + ' ' + spout[1] + ' Q ' + (spout[0] - 6) + ' ' + (spout[1] + 40) + ' ' + (x + 20) + ' ' + (fy + 40), style: 'stroke-width: 6px' }, 'bd-cexp-stream bd-cexp-muddy');
      [[-118, 46], [118, 64]].forEach(function (d) { cexpDrop(g, x + d[0], fy + d[1], 'bd-cexp-muddy'); });   // 从漏斗口外沿溢出、落下的液滴
    } else {   // 沿玻璃棒流下
      svgEl(g, 'path', { d: 'M ' + spout[0] + ' ' + spout[1] + ' L ' + (rodTip[0] + 2) + ' ' + (rodTip[1] - 4), style: 'stroke-width: 5px' }, 'bd-cexp-stream bd-cexp-muddy');
    }
  }
  var box = [x - 190, rodTop[1], Math.max(bx + 100, x + 190), y];
  cexpLabels(g, [['玻璃棒', [rodTop[0] + 60 * Math.sin(ra), rodTop[1] + 60 * Math.cos(ra)], 'left'], ['漏斗', [x + 2, fy + 236], 'right'], ['滤纸', [x + 40, fy + 40], 'right'],
    ['烧杯', [bx + 60, y - 100], 'right'], ['铁架台', [x - 140, y - 300], 'left']], box, opts);
  return { mouth: [x, fy], tip: tip, rodTip: rodTip, spout: spout, surface: surface == null ? fy : surface, turbid: turbid };
}

// 接滤液的小烧杯（cexp-beaker-small，半宽 84、高 190，不画刻度）：(x, y) 是杯底中心，fill 是液体占内腔的比例。返回 { surface, rim }。
function cexpSmallBeaker(g, x, y, fill, cls) {
  var hw = 84, r = 16, rim = y - 190, surface = y;
  var inner = [[x - hw, rim], [x - hw, y - r]].concat(labQuad([x - hw, y - r], [x - hw, y], [x - hw + r, y], 4), [[x + hw - r, y]], labQuad([x + hw - r, y], [x + hw, y], [x + hw, y - r], 4), [[x + hw, rim]]);
  var A = art(g, 'cexp-beaker-small', x, y);
  if (fill > 0) { surface = labLevel(inner, labArea(inner) * fill); labLiquid(g, inner, surface, cls, false); }
  A.front();
  return { surface: surface, rim: rim };
}

// 一滴落下的液滴，(x, y) 是液滴顶端
function cexpDrop(g, x, y, cls) {
  var d = 'M ' + x + ' ' + y + ' C ' + (x + 3) + ' ' + (y + 10) + ' ' + (x + 9) + ' ' + (y + 14) + ' ' + (x + 9) + ' ' + (y + 20) + ' A 9 9 0 0 1 ' + (x - 9) + ' ' + (y + 20) +
    ' C ' + (x - 9) + ' ' + (y + 14) + ' ' + (x - 3) + ' ' + (y + 10) + ' ' + x + ' ' + y + ' Z';
  svgEl(g, 'path', { d: d }, cls);
  svgEl(g, 'path', { d: d }, 'bd-glass bd-thin');
}

// 倾斜的烧杯（倒液体用）：beaker 的外形（半宽 110、高 300、底角 18、尖口在左上）缩小到 0.7，转 deg 度（负值杯口转向左），尖口落在 spout 点。
// 缩小的杯子墨线照常粗（.bd-cexp-s70 把 --outline 放大回去）。fill 是剩下的液体占「到杯口最低处为止能装的量」的比例；液面在画布上保持水平。
// 高光画在朝上的右壁（杯口转向左时右壁在上面），不压液体。返回尖口坐标。
function cexpPourBeaker(g, spout, deg, fill) {
  var s = 0.7, lip = mechRot(0, 0, deg, -128 * s, -312 * s), ox = spout[0] - lip[0], oy = spout[1] - lip[1];
  var r = 18, inner = [[-110, -296], [-110, -r]].concat(labQuad([-110, -r], [-110, 0], [-110 + r, 0], 4), [[110 - r, 0]], labQuad([110 - r, 0], [110, 0], [110, -r], 4), [[110, -300]]);
  var world = inner.map(function (p) { return mechRot(ox, oy, deg, p[0] * s, p[1] * s); });
  var inG = svgEl(g, 'g', { transform: 'translate(' + ox + ',' + oy + ') rotate(' + deg + ') scale(' + s + ')' }, 'bd-cexp-s70');
  var A = art(inG, 'cexp-pour-beaker', 0, 0);
  var rimY = Math.max(world[0][1], world[world.length - 1][1]), most = labArea(labBelow(world, rimY));
  if (fill > 0.02) {
    var ys = labLevel(world, most * Math.min(1, fill)), liq = labBelow(world, ys);
    var back = function (p) { var q = mechRot(0, 0, -deg, p[0] - ox, p[1] - oy); return [q[0] / s, q[1] / s]; };
    svgEl(inG, 'path', { d: cexpPath(liq.map(back), true) }, 'bd-cexp-muddy');
    var xs = liq.filter(function (p) { return Math.abs(p[1] - ys) < 0.01; });
    if (xs.length > 1) svgEl(inG, 'path', { d: cexpPath([back(xs[0]), back(xs[xs.length - 1])]) }, 'bd-main bd-observe');
  }
  A.front();
  shine(inG, 'M 96 -270 V -60', 8);
  return spout;
}

// 过滤器的准备（图 4-15）：Ⅰ 圆形滤纸；Ⅱ 对折成半圆；Ⅲ 再对折成扇形；Ⅳ 展开成圆锥（一边三层、一边一层），放进漏斗。
// 俯视画Ⅰ…Ⅲ，虚线是折过去的部分；Ⅱ、Ⅲ 下面一层稍稍错开，从弧边露出，表示折叠后的层数。Ⅳ 画在虚线漏斗里。
// (x, y) 是图形中心；四步图形的上沿都在 y − 110，序号的基线都在 y + 200。
function cexpFold(parent, x, y, step) {
  var g = svgEl(parent, 'g'), r = 110;
  if (step === 0) svgEl(g, 'circle', { cx: x, cy: y, r: r }, 'bd-cexp-paper bd-cexp-paper-edge');
  if (step === 1) {
    var semi = 'M ' + (x - r) + ' ' + y + ' A ' + r + ' ' + r + ' 0 0 1 ' + (x + r) + ' ' + y + ' Z';
    svgEl(g, 'path', { d: 'M ' + (x - r) + ' ' + y + ' A ' + r + ' ' + r + ' 0 0 0 ' + (x + r) + ' ' + y }, 'bd-aux bd-subject bd-dash');
    svgEl(g, 'path', { d: semi, transform: 'rotate(-5 ' + (x + r) + ' ' + y + ')' }, 'bd-cexp-paper bd-cexp-paper-edge');   // 下层：左端错开，从弧边下方露出
    svgEl(g, 'path', { d: semi }, 'bd-cexp-paper bd-cexp-paper-edge');
  }
  if (step === 2) {
    var sector = 'M ' + x + ' ' + y + ' H ' + (x - r) + ' A ' + r + ' ' + r + ' 0 0 1 ' + x + ' ' + (y - r) + ' Z';
    svgEl(g, 'path', { d: 'M ' + (x - r) + ' ' + y + ' A ' + r + ' ' + r + ' 0 1 0 ' + x + ' ' + (y - r) }, 'bd-aux bd-subject bd-dash');
    svgEl(g, 'path', { d: sector, transform: 'rotate(-8 ' + x + ' ' + y + ')' }, 'bd-cexp-paper bd-cexp-paper-edge');   // 下层：下边错开
    svgEl(g, 'path', { d: sector }, 'bd-cexp-paper bd-cexp-paper-edge');
  }
  if (step === 3) {
    var top = y - 80, rr = 96, ry = rr * 0.19, ap = y + 80;
    // 虚线漏斗：口沿椭圆、两条锥面线、两条颈壁线，同一线宽、同一虚线间隔
    svgEl(g, 'path', { d: 'M ' + (x - 112) + ' ' + (top - 8) + ' L ' + (x - 7) + ' ' + (ap + 12) + ' V ' + (ap + 78) + ' M ' + (x + 112) + ' ' + (top - 8) + ' L ' + (x + 7) + ' ' + (ap + 12) + ' V ' + (ap + 78) }, 'bd-aux bd-subject bd-dash');
    svgEl(g, 'ellipse', { cx: x, cy: top - 8, rx: 112, ry: 22 }, 'bd-aux bd-subject bd-dash');
    svgEl(g, 'path', { d: 'M ' + (x - rr) + ' ' + top + ' A ' + rr + ' ' + ry + ' 0 0 1 ' + (x + rr) + ' ' + top + ' L ' + x + ' ' + ap + ' Z' }, 'bd-cexp-paper bd-cexp-paper-edge');
    svgEl(g, 'path', { d: 'M ' + (x - rr) + ' ' + top + ' A ' + rr + ' ' + ry + ' 0 0 0 ' + (x + rr) + ' ' + top }, 'bd-ink bd-thin');
    svgEl(g, 'path', { d: 'M ' + x + ' ' + (top - ry) + ' V ' + (top + ry) + ' L ' + x + ' ' + ap }, 'bd-ink bd-thin');   // 三层一边的折边
    svgEl(g, 'path', { d: 'M ' + (x + 24) + ' ' + (top + ry - 1) + ' L ' + x + ' ' + ap }, 'bd-ink bd-thin');
  }
  svgEl(g, 'text', { x: x, y: y + 200, 'text-anchor': 'middle' }, 'bd-label', ['Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ'][step]);
  return { center: [x, y] };
}

// —— 倾倒液体 ——

// 倾倒液体（人教版九上图 1-25）：细口瓶的瓶塞倒放在桌上，瓶口紧挨试管口，标签朝向手心，液体沿试管内壁缓慢流下。
// (x, y) 是试管口中心。不画手：标签朝上（握瓶的手心在上方）表示标签朝手心。
// opts = { angle（瓶底抬起的角度，默认 15，还没倒（pour 0）时默认 0；越倒越抬高）, pour（倾倒进程 0…1，试管里的液体从 0 到容积的 1/3）, errors（错误操作数组）, labels, highlight, hidden }。
// 没在倒（pour 为 0 或 1）时瓶里的液面不超过瓶口下沿。
// errors：'stopperUp' 瓶塞正放，'labelOut' 标签朝下（残留的液体流下来腐蚀标签），'gap' 瓶口离开试管口（液体洒到外面）。
// 返回 { mouth: 试管口, lip: 瓶口流出液体的一点, surface: 试管里的液面纵坐标, stopper: 瓶塞底面中心, bottom: 试管底 }。
function pourLiquid(parent, x, y, opts) {
  var err = opts.errors || [], pour = Math.max(0, Math.min(1, opts.pour == null ? 0.5 : opts.pour)), deg = -(opts.angle == null ? (pour > 0 ? 15 : 0) : opts.angle);
  function has(e) { return err.indexOf(e) >= 0; }
  var g = svgEl(parent, 'g'), ta = 12, flowing = pour > 0 && pour < 1;
  var tube = testTube(g, x, y, { angle: ta, length: 300, fill: pour / 3 });
  // 瓶口下沿（瓶身坐标 (0, 18)）靠在试管口右缘外 2；瓶口离开时抬高、右移
  var c = Math.cos(ta * Math.PI / 180), s = Math.sin(ta * Math.PI / 180), rim = [x + 24 * c, y + 24 * s];
  var touch = has('gap') ? [rim[0] + 70, rim[1] - 90] : rim, lip0 = mechRot(0, 0, deg, 0, 18), ox = touch[0] - lip0[0], oy = touch[1] - lip0[1];
  function W(u, v) { return mechRot(ox, oy, deg, u, v); }
  // 瓶的内腔（与 cexp-bottle 外形相同），算倾斜后的水平液面
  var half = [[0, 13], [40, 13]], k;
  for (k = 1; k <= 8; k++) { var t = k / 8, u = 1 - t; half.push([u * u * u * 40 + 3 * u * u * t * 62 + 3 * u * t * t * 66 + t * t * t * 104, u * u * u * 13 + 3 * u * u * t * 13 + 3 * u * t * t * 70 + t * t * t * 70]); }
  half = half.concat([[236, 70]], labQuad([236, 70], [250, 70], [250, 56], 3));
  var inner = half.concat(half.slice().reverse().map(function (p) { return [p[0], -p[1]]; })).map(function (p) { return W(p[0], p[1]); });
  var bg = svgEl(g, 'g', { transform: 'translate(' + ox + ',' + oy + ') rotate(' + deg + ')' }), B = art(bg, 'cexp-bottle', 0, 0);
  var want = labArea(inner) * (0.12 + 0.3 * (1 - pour));
  if (!flowing) want = Math.min(want, 0.9 * labArea(labBelow(inner, Math.max(W(0, 13)[1], W(0, -13)[1]))));
  var ys = labLevel(inner, want), liq = labBelow(inner, ys);
  var local = function (p) { return mechRot(0, 0, -deg, p[0] - ox, p[1] - oy); };
  svgEl(bg, 'path', { d: cexpPath(liq.map(local), true) }, 'bd-liquid');
  var xs = liq.filter(function (p) { return Math.abs(p[1] - ys) < 0.01; });
  if (xs.length > 1) svgEl(bg, 'path', { d: cexpPath([local(xs[0]), local(xs[xs.length - 1])]) }, 'bd-main bd-observe');
  // 标签：朝手心（瓶身上侧）；朝下时在下侧，口沿残留的液体沿瓶外壁流到标签上
  var lv = has('labelOut') ? [30, 68] : [-68, -30];
  svgEl(bg, 'rect', { x: 124, y: lv[0], width: 92, height: lv[1] - lv[0], rx: 4 }, 'bd-cexp-label');
  svgEl(bg, 'rect', { x: 124, y: has('labelOut') ? lv[1] - 12 : lv[0], width: 92, height: 12 }, 'bd-cexp-label-band');
  B.front();
  // 标签朝下：瓶口残留的液体从口沿外流出，沿瓶颈、瓶肩的外壁流到标签下沿
  if (has('labelOut')) svgEl(bg, 'path', { d: 'M 3 27 Q 14 27 19 19 H 40 C 62 19 66 76 104 76 H 150', style: 'stroke-width: 5px' }, 'bd-cexp-stream bd-liquid');
  // 液流：瓶口紧挨试管口时沿试管内壁流下；离开时从空中落下，一部分洒在管外
  var lip = W(0, 18);
  if (flowing) {
    if (has('gap')) {
      svgEl(g, 'path', { d: 'M ' + lip[0] + ' ' + lip[1] + ' Q ' + (lip[0] - 10) + ' ' + (lip[1] + 40) + ' ' + (x + 6) + ' ' + (y + 4), style: 'stroke-width: 6px' }, 'bd-cexp-stream bd-liquid');
      cexpDrop(g, x + 46, y + 60, 'bd-liquid');
      cexpDrop(g, x + 58, y + 150, 'bd-liquid');
    } else {
      var wall = [x + 14 * c, y + 14 * s], end = [wall[0] - (tube.surface - wall[1]) * Math.tan(ta * Math.PI / 180), tube.surface];
      cexpStream(g, [lip[0] - 4, lip[1]], wall, 5, 'bd-liquid');
      cexpStream(g, wall, end, 5, 'bd-liquid');
    }
  }
  // 瓶塞放在桌上，和试管底一样高
  var st = [x + 300, tube.bottom[1]];
  art(g, has('stopperUp') ? 'cexp-stopper-up' : 'cexp-stopper-down', st[0], st[1]);
  var box = [Math.min(tube.bottom[0], x) - 30, Math.min(W(250, -70)[1], W(104, -70)[1]) - 10, Math.max(W(250, 70)[0], st[0] + 40), st[1]];
  cexpLabels(g, [['试管', [tube.bottom[0] + 20, tube.bottom[1] - 120], 'left'], ['细口瓶', W(180, 0), 'right'], ['标签', W(200, (lv[0] + lv[1]) / 2), 'right'], ['瓶塞', [st[0], st[1] - 30], 'right']], box, opts);
  return { mouth: [x, y], lip: lip, surface: tube.surface, stopper: st, bottom: tube.bottom };
}

// —— 测定空气里氧气的含量 ——

// 带导管的橡胶塞：上宽下窄的梯形，(x, top) 是塞顶中心，h 高，w 上底半宽。返回塞子。
function cexpStopper(g, x, top, h, w, taper) {
  var t = taper == null ? 10 : taper, d = 'M ' + (x - w) + ' ' + top + ' H ' + (x + w) + ' L ' + (x + w - t) + ' ' + (top + h) + ' H ' + (x - w + t) + ' Z';
  return svgEl(g, 'path', { d: d }, 'bd-cexp-stopper');
}
// 燃烧匙：从 top 竖直下来的铜丝，下端一个小勺。返回勺心 [x, y]。
function cexpSpoon(g, x, top, bottom) {
  metalWire(g, 'M ' + x + ' ' + top + ' V ' + (bottom - 4), 3);
  svgEl(g, 'path', { d: 'M ' + (x - 26) + ' ' + (bottom - 6) + ' Q ' + (x - 24) + ' ' + (bottom + 18) + ' ' + x + ' ' + (bottom + 18) + ' Q ' + (x + 24) + ' ' + (bottom + 18) + ' ' + (x + 26) + ' ' + (bottom - 6) + ' Z' }, 'bd-brass');
  return [x, bottom - 6];
}
// 一小堆颗粒（碳酸钠粉末、氧化镁）：底宽 2w、高 h 的圆顶，(x, y) 是底边中点
function cexpHeap(g, x, y, w, h, cls) {
  return svgEl(g, 'path', { d: 'M ' + (x - w) + ' ' + y + ' Q ' + (x - w * 0.8) + ' ' + (y - h) + ' ' + x + ' ' + (y - h) + ' Q ' + (x + w * 0.8) + ' ' + (y - h) + ' ' + (x + w) + ' ' + y + ' Z' }, cls);
}
// 红磷：暗红色粉末堆成的扁锥形小堆（图 7-5），和块状的白磷靠形状区分。(x, y) 是底边中点，底宽 2w、高 h
function cexpRedP(g, x, y, w, h) {
  return svgEl(g, 'path', { d: 'M ' + (x - w) + ' ' + y + ' L ' + (x - 4) + ' ' + (y - h + 1) + ' Q ' + x + ' ' + (y - h - 1) + ' ' + (x + 4) + ' ' + (y - h + 1) + ' L ' + (x + w) + ' ' + y + ' Z' }, 'bd-cexp-red-p');
}

// 测定空气里氧气的含量（人教版九上图 2-3）：集气瓶里加少量水，水面以上分成 5 等份；燃烧匙里的红磷点燃后伸入瓶中塞紧，
// 导管经胶皮管（弹簧夹夹紧）通到烧杯的水里。红磷熄灭、冷却后打开弹簧夹，水进入瓶中约 1/5。(x, y) 是集气瓶瓶底中心，烧杯在右边。
// opts = { stage（0 点燃前，1 燃烧：火焰和大量白烟，2 熄灭冷却，3 打开弹簧夹）, inflow（进水占水面以上空间的比例，默认按教材结果：
//          足量、不漏气、冷却后打开约 1/5；phosphorus 为 false（红磷不足）、leak（漏气，塞子没塞紧）、early（没冷却就打开）时约 1/8）,
//          phosphorus, leak, early, labels, highlight, hidden }。
// 返回 { mouth: 瓶口, surface: 瓶里水面纵坐标, marks: 5 等份刻线的纵坐标（自下而上 4 条）, inflow, clip: 弹簧夹, spoon: 燃烧匙勺心, beaker: 烧杯液面纵坐标 }。
function oxygenContentSetup(parent, x, y, opts) {
  var stage = Math.max(0, Math.min(3, Math.round(opts.stage || 0))), g = svgEl(parent, 'g');
  var weak = opts.phosphorus === false || opts.leak || opts.early;
  var inflow = stage < 3 ? 0 : Math.max(0, Math.min(1, opts.inflow == null ? (weak ? 0.125 : 0.2) : opts.inflow));
  var inner = cexpInner(g, function (t) { gasBottle(t, x, y, {}); }), plugY = y - 266, total = labArea(labBelow(inner, plugY));
  var w0 = labArea(inner) * 0.1, wy0 = labLevel(inner, w0), wy = labLevel(inner, w0 + inflow * (total - w0)), marks = [];
  for (var k = 1; k <= 4; k++) marks.push(labLevel(inner, w0 + k * (total - w0) / 5));
  // 水画在玻璃下面；白烟（燃烧时充满水面以上的空间）盖在玻璃底色上面，比玻璃白，再补画瓶壁墨线
  svgEl(g, 'path', { d: cexpPath(labBelow(inner, wy), true) }, 'bd-liquid');
  var B = gasBottle(g, x, y, {});
  if (stage === 1) {
    svgEl(g, 'path', { d: cexpPath(labBelow(inner, plugY).map(function (p) { return [p[0], Math.min(p[1], wy)]; }), true) }, 'bd-cexp-smoke');
    svgEl(g, 'path', { d: cexpPath(inner) }, 'bd-glass');
  }
  var ws = labBelow(inner, wy).filter(function (p) { return Math.abs(p[1] - wy) < 0.01; }).map(function (p) { return p[0]; });
  svgEl(g, 'line', { x1: Math.min.apply(null, ws), y1: wy, x2: Math.max.apply(null, ws), y2: wy }, 'bd-main bd-observe');
  marks.forEach(function (m) { svgEl(g, 'line', { x1: x - 90, y1: m, x2: x - 66, y2: m }, 'bd-scale bd-scale-major'); });
  // 燃烧匙和红磷
  var sx = x - 24, spoon = cexpSpoon(g, sx, y - 560, y - 150), left = stage < 2 || opts.phosphorus !== false;
  if (left) cexpRedP(g, sx, spoon[1] + 2, stage < 2 ? 20 : 13, stage < 2 ? 14 : 8);
  if (stage === 1) art(g, 'flame', sx, spoon[1] - 6, { scale: 0.8 });
  var lift = opts.leak ? 12 : 0;
  // 导管：塞子 → 上方 → 右 → 烧杯里；中段是胶皮管和弹簧夹
  var bx = x + 340, ty = y - 420, ra = 22, tx = x + 30, ex = bx + 40, cx0 = (tx + ex) / 2;
  var inBeaker = beaker(svgEl(g, 'g', {}, 'bd-cexp-plain'), bx, y, { volume: 190 - 300 * inflow });
  var wet = stage === 3;
  // 导管两端是平口：瓶里一端刚露出塞子下沿，另一端在烧杯底上方
  cexpTube(g, 'M ' + tx + ' ' + (y - 254 - lift) + ' V ' + (ty + ra) + ' Q ' + tx + ' ' + ty + ' ' + (tx + ra) + ' ' + ty + ' H ' + (cx0 - 40), 12, wet, true);
  cexpTube(g, 'M ' + (cx0 + 40) + ' ' + ty + ' H ' + (ex - ra) + ' Q ' + ex + ' ' + ty + ' ' + ex + ' ' + (ty + ra) + ' V ' + (y - 40), 12, wet, true);
  if (!wet) svgEl(g, 'path', { d: 'M ' + ex + ' ' + (inBeaker.surface) + ' V ' + (y - 40), style: 'stroke-width: 6px' }, 'bd-cexp-tube-core bd-cexp-tube-water bd-cexp-flat');   // 烧杯里那段导管灌着水
  svgEl(g, 'path', { d: 'M ' + (cx0 - 56) + ' ' + ty + ' H ' + (cx0 + 56) }, 'bd-cexp-hose-ink');
  svgEl(g, 'path', { d: 'M ' + (cx0 - 56) + ' ' + ty + ' H ' + (cx0 + 56) }, 'bd-cexp-hose');
  var clip = cexpClip(g, cx0, ty, stage < 3);
  // 橡胶塞盖住穿过它的导管和燃烧匙柄（漏气时没塞紧），瓶口厚边压在塞子前面；塞子下沿留在瓶颈里（瓶颈 y − 290…y − 262）
  cexpStopper(g, x, y - 316 - lift, 50, 68, 14);
  art(g, 'gas-bottle', x, y - 285).front();
  var box = [x - 100, y - 560, bx + 120, y];
  cexpLabels(g, [['燃烧匙', [sx, y - 480], 'left'], ['红磷', [sx - 10, spoon[1] - 4], 'left'], ['弹簧夹', [cx0, ty - 30], 'right'], ['水', [bx + 60, y - 60], 'right']], box, opts);
  return { mouth: B.mouth, surface: wy, marks: marks, inflow: inflow, clip: clip, spoon: spoon, beaker: inBeaker.surface };
}

// 弹簧夹（图 2-3）：两片夹爪夹住胶皮管，上方两个水滴形捏手从同一个轴点对称张开，下方一个小环。
// closed 为真时捏手张开 40°、夹爪压住胶皮管；打开时捏手收拢到 24°（两只只在轴点相接、不交叉），夹爪离开胶皮管。返回夹子中心。
function cexpClip(g, x, y, closed) {
  var gap = closed ? 5 : 17, pv = y - gap - 20, th = closed ? 40 : 24;
  svgEl(g, 'path', { d: 'M ' + x + ' ' + (y - gap - 8) + ' V ' + pv + ' M ' + x + ' ' + (y + gap + 8) + ' V ' + (y + gap + 16) }, 'bd-ink bd-thin');
  [-1, 1].forEach(function (sg) {
    svgEl(g, 'rect', { x: x - 6, y: sg < 0 ? y - gap - 8 : y + gap, width: 12, height: 8, rx: 2 }, 'bd-metal bd-thin');
    svgEl(g, 'path', { d: 'M 0 0 C -4 -10 -8 -38 0 -38 C 8 -38 4 -10 0 0 Z', transform: 'translate(' + x + ',' + pv + ') rotate(' + sg * th + ')' }, 'bd-ink bd-thin');
  });
  svgEl(g, 'circle', { cx: x, cy: pv, r: 4 }, 'bd-metal bd-thin');   // 轴点
  svgEl(g, 'circle', { cx: x, cy: y + gap + 22, r: 6 }, 'bd-ink bd-thin');
  return [x, y];
}

// —— 质量守恒 ——

// 器材的内腔：用 draw(tmp) 把器材画在临时组里，取它的玻璃底色多边形（.bd-glass-fill），再删掉临时组。
function cexpInner(g, draw) {
  var tmp = svgEl(g, 'g');
  draw(tmp);
  var n = (tmp.querySelector('.bd-glass-fill').getAttribute('d').match(/-?[\d.]+/g) || []).map(Number), pts = [];
  for (var i = 0; i + 1 < n.length; i += 2) pts.push([n[i], n[i + 1]]);
  g.removeChild(tmp);
  return pts;
}
// 一串上升的小气泡：从 (x, y) 往上，n 个，间隔 gap
function cexpBubbles(g, x, y, n, gap, r) {
  for (var i = 0; i < n; i++) svgEl(g, 'circle', { cx: x + (i % 2 ? 6 : -6), cy: y - i * gap, r: (r || 5) + (i % 3 === 0 ? 1 : 0) }, 'bd-cexp-bubble');
}
// 铁钉：从 a 到 b，钉帽在 a。copper 为真时表面析出红色的铜。
function cexpNail(g, a, b, copper) {
  var d = 'M ' + a[0] + ' ' + a[1] + ' L ' + b[0] + ' ' + b[1], len = Math.hypot(b[0] - a[0], b[1] - a[1]), ux = (b[0] - a[0]) / len, uy = (b[1] - a[1]) / len;
  svgEl(g, 'path', { d: d, style: 'stroke-width: 12px' }, 'bd-ink');
  svgEl(g, 'path', { d: 'M ' + a[0] + ' ' + a[1] + ' L ' + (b[0] - ux * 6) + ' ' + (b[1] - uy * 6), style: 'stroke-width: 6px' }, copper ? 'bd-cexp-nail-cu' : 'bd-cexp-nail');
  svgEl(g, 'path', { d: 'M ' + (a[0] - uy * 12) + ' ' + (a[1] + ux * 12) + ' L ' + (a[0] + uy * 12) + ' ' + (a[1] - ux * 12), style: 'stroke-width: 7px' }, 'bd-ink');
}

// 托盘天平（照人教版九上图 5-2、图 5-5 画）：浅绿色底座，支柱顶上是分度盘，指针从横梁支点向上指到分度盘。(x, y) 是底座底边中点。
// tilt 是横梁倾角（度，正值右盘下沉，限位 ±10）。横梁、标尺、平衡螺母和指针固定在一起，绕支点 (x, y − 200) 转同一个角度：
// 右盘下沉时横梁顺时针转，指针上端偏向右边。托盘和支杆只上下移动、保持水平。
// 标尺 0…5 g，每 1 g 分 5 小格；数字在刻度线下方，游码是骑在刻度上方的黄铜块，读左边缘（焦点色），停在 0 时也不盖住数字。
// 返回 { leftPan, rightPan: 托盘盘底中点（放东西的位置）, rider: 游码左边缘 }。
function cexpBalance(g, x, y, tilt, rider) {
  tilt = Math.max(-10, Math.min(10, tilt)); rider = Math.max(0, Math.min(5, rider || 0));
  var P = [x, y - 200], S = 300, sx0 = -S / 2, arm = 204, k;
  art(g, 'cexp-balance', x, y);   // 底座、支柱、分度盘
  for (k = -5; k <= 5; k++) {   // 分度盘：每 2° 一格，中线加长
    var a = mechRot(P[0], P[1], 2 * k, 0, k ? -222 : -216), b = mechRot(P[0], P[1], 2 * k, 0, k ? -232 : -238);
    svgEl(g, 'line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1] }, 'bd-scale' + (k ? '' : ' bd-scale-major'));
  }
  // 托盘：支杆从底座伸上来托住盘底，随横梁两端上下移动
  var pans = [-1, 1].map(function (sg) {
    var e = mechRot(P[0], P[1], tilt, sg * arm, 0), py = e[1] - 116;
    rod(g, e[0], py + 16, e[0], y - 140, 14, 'bd-steel');
    art(g, 'cexp-balance-pan', e[0], py);
    return [e[0], py];
  });
  // 横梁：金属梁、平衡螺母、标尺、游码随横梁一起转
  var beam = svgEl(g, 'g', { transform: 'rotate(' + tilt + ' ' + P[0] + ' ' + P[1] + ')' });
  var B = art(beam, 'cexp-balance-beam', P[0], P[1]);
  for (k = 0; k <= 25; k++) {
    var tx = P[0] + sx0 + k * S / 25, major = k % 5 === 0;
    svgEl(beam, 'line', { x1: tx, y1: P[1] - 35, x2: tx, y2: P[1] - 35 + (major ? 14 : 8) }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
    if (major) svgEl(beam, 'text', { x: tx, y: P[1] + 4, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-cexp-nohalo', String(k / 5));
  }
  svgEl(beam, 'text', { x: P[0] + sx0 + S + 18, y: P[1] + 4, 'text-anchor': 'start' }, 'bd-label bd-tick bd-cexp-nohalo', 'g');
  B.front();   // 支点轴盖
  var rx = P[0] + sx0 + rider / 5 * S;
  svgEl(beam, 'rect', { x: rx, y: P[1] - 42, width: 14, height: 24, rx: 2 }, 'bd-brass');
  svgEl(beam, 'line', { x1: rx, y1: P[1] - 42, x2: rx, y2: P[1] - 18 }, 'bd-main bd-focus bd-observe');
  // 指针：从轴盖上沿向上，和横梁一起转
  var p0 = mechRot(P[0], P[1], tilt, 0, -10), tip = mechRot(P[0], P[1], tilt, 0, -242);
  svgEl(g, 'line', { x1: p0[0], y1: p0[1], x2: tip[0], y2: tip[1] }, 'bd-main bd-focus bd-observe');
  return { leftPan: pans[0], rightPan: pans[1], rider: mechRot(P[0], P[1], tilt, rx - P[0], 0) };
}

// 锥形瓶的橡胶塞（flask 的瓶口画好以后再画）：塞子上半露在瓶口上面，下沿和瓶口口沿同宽，口沿轮廓接着塞子轮廓；
// 下半塞在瓶颈里，隔着瓶颈玻璃看得见。坐标是 flask 自己的（瓶口口沿 y −342…−328，瓶颈内半宽 34）。返回塞顶纵坐标。
function cexpFlaskStopper(m) {
  svgEl(m, 'path', { d: 'M -31 -328 V -306 H 31 V -328' }, 'bd-cexp-stopper');
  svgEl(m, 'path', { d: 'M -50 -372 H 50 L 44 -342 H -44 Z' }, 'bd-cexp-stopper');
  return -372;
}

// 质量守恒定律的实验（人教版九上图 5-2、图 5-3、图 5-5、实验 5-2）：托盘天平左盘放反应装置，右盘放砝码。(x, y) 是天平底座底边中点。
// opts = { setup：'P-balloon' 锥形瓶里红磷燃烧（细沙上放红磷，橡胶塞上插玻璃管，管口套气球）；'Fe-CuSO4' 铁钉与硫酸铜溶液（塞好橡胶塞的锥形瓶）；
//          'HCl-Na2CO3' 小烧杯里放碳酸钠粉末，盛盐酸的小试管斜放在烧杯里；'Mg' 陶土网上的镁条（坩埚钳夹住点燃）,
//          stage（0 反应前，1 反应中，2 反应后）, closed（是否密闭；默认红磷、铁钉密闭，盐酸、镁条敞口）,
//          delta（左盘减右盘的质量差，克；默认按教材结果：密闭装置为 0；敞口时盐酸与碳酸钠反应生成的气体逸出、镁条燃烧的白烟逸散，反应后左盘轻；
//          红磷燃烧时气球胀大受浮力，左盘略轻）, rider（游码示数）, labels, highlight, hidden }。
// 天平是照教材画的托盘天平（cexpBalance）。左盘上的锥形瓶、烧杯按 0.6 缩小放进托盘，墨线照常粗；镁条和陶土网按原大，认得出。
// 天平横梁倾角按 delta 换算（每克 6°，限位 ±10°）。
// 返回 { delta, tilt, balanced, leftPan, rightPan, top: 左盘装置的最高点, balloon: 气球中心（只有 P-balloon） }。
function conservationSetup(parent, x, y, opts) {
  var setup = opts.setup || 'P-balloon', stage = Math.max(0, Math.min(2, Math.round(opts.stage || 0)));
  var closed = opts.closed == null ? setup === 'P-balloon' || setup === 'Fe-CuSO4' : !!opts.closed;
  var def = !closed && stage === 2 ? -1 : setup === 'P-balloon' && closed && stage === 1 ? -0.2 : 0;
  var delta = opts.delta == null ? def : opts.delta, tilt = Math.max(-10, Math.min(10, -delta * 6)), g = svgEl(parent, 'g');
  var B = cexpBalance(g, x, y, tilt, opts.rider || 0), L = B.leftPan, R = B.rightPan, out = {};
  var s = setup === 'Mg' ? 1 : 0.6;
  // 右盘：一大一小两个砝码（用镊子夹取，左物右码）
  art(g, 'cexp-mass-big', R[0] - 26, R[1]);
  art(g, 'cexp-mass-small', R[0] + 40, R[1]);
  // 左盘：装置画在缩放的组里，组内坐标原点在盘底中点
  var ox = L[0] + (setup === 'Fe-CuSO4' && stage === 0 ? -36 : 0), m = svgEl(g, 'g', { transform: 'translate(' + ox + ',' + L[1] + ') scale(' + s + ')' }, s < 1 ? 'bd-cexp-s60' : '');
  function W(p) { return [ox + p[0] * s, L[1] + p[1] * s]; }
  var names = [], top = -334;
  if (setup === 'P-balloon' || setup === 'Fe-CuSO4') {
    var cu = setup === 'Fe-CuSO4', inner = cexpInner(m, function (t) { flask(t, 0, 0, {}); });
    if (!cu) svgEl(m, 'path', { d: 'M -104 -2 Q -70 -26 0 -28 Q 70 -26 104 -2 Z' }, 'bd-cexp-sand');   // 瓶底铺的细沙
    flask(m, 0, 0, cu ? { volume: 90, liquidCls: stage === 2 ? 'bd-cexp-feso4' : 'bd-cexp-cuso4' } : {});
    if (!cu) {
      if (stage === 1) {   // 白烟充满细沙以上的瓶内空间，比玻璃白；补画瓶壁墨线
        svgEl(m, 'path', { d: cexpPath(labBelow(inner, -306).map(function (p) { return [p[0], Math.min(p[1], -26)]; }), true) }, 'bd-cexp-smoke');
        svgEl(m, 'path', { d: cexpPath(inner) }, 'bd-glass');
      }
      if (stage < 2) cexpRedP(m, 0, -26, 26, 16);
      if (stage === 1) art(m, 'flame', 0, -34, { scale: 1.1 });
      names.push(['细沙', W([80, -10]), 'left'], ['红磷', W([-10, -34]), 'left']);
    } else if (stage > 0) {
      cexpNail(m, [-40, -150], [-10, -22], stage === 2);
      cexpNail(m, [36, -140], [8, -24], stage === 2);
      names.push(['铁钉', W([-30, -110]), 'left']);
    }
    if (cu) names.push([stage === 2 ? '硫酸亚铁溶液' : '硫酸铜溶液', W([60, -40]), 'left']);
    if (closed) {
      if (!cu) {   // 玻璃管：下端灼烧至红热后伸入瓶里点燃红磷，上端套气球
        cexpTube(m, 'M 0 -34 V -420', 12);
        var br = [30, 70, 18][stage], bc = [0, -420 - br - 8];
        svgEl(m, 'path', { d: 'M -8 -416 V -428 Q -8 ' + (bc[1] + br * 0.6) + ' ' + (-br * 0.9) + ' ' + bc[1] + ' A ' + br + ' ' + br + ' 0 1 1 ' + (br * 0.9) + ' ' + bc[1] + ' Q 8 ' + (bc[1] + br * 0.6) + ' 8 -428 V -416 Z' }, 'bd-cexp-balloon');
        svgEl(m, 'path', { d: 'M -10 -418 H 10' }, 'bd-ink');   // 扎口的线
        top = bc[1] - br;
        out.balloon = W(bc);
        names.push(['气球', W([br * 0.8, bc[1]]), 'left'], ['玻璃管', W([0, -260]), 'left']);
      }
      top = Math.min(top, cexpFlaskStopper(m));
    }
    if (cu && stage === 0) {   // 铁钉先放在托盘上、锥形瓶旁边一起称，整根落在盘面上
      cexpNail(m, [130, -12], [226, -12], false);
      cexpNail(m, [138, -34], [230, -30], false);
      names.push(['铁钉', W([180, -24]), 'right']);
    }
  } else if (setup === 'HCl-Na2CO3') {
    var bk = beaker(svgEl(m, 'g', {}, 'bd-cexp-plain'), 0, 0, { volume: stage === 0 ? 0 : 36, liquidCls: 'bd-liquid' });
    if (stage < 2) cexpHeap(m, 20, -2, 70, 26, 'bd-cexp-powder');   // 碳酸钠粉末
    if (stage === 1) [-30, 10, 44].forEach(function (bxx) { cexpBubbles(m, bxx, -30, 3, 22, 5); });
    // 盛盐酸的小试管：管底在杯底，管口靠在烧杯右内壁上（反应前斜立；倾斜烧杯让盐酸流出后放得更平），整支留在杯里
    var ta = stage === 0 ? 45 : 64, L2 = 186, a = ta * Math.PI / 180, mouth = [106 - 22 * Math.cos(a), -10 - L2 * Math.cos(a)];
    testTube(m, mouth[0], mouth[1], { angle: ta, length: L2, fill: stage === 0 ? 0.4 : 0.04 });
    top = -312;
    names.push(['盐酸', W([mouth[0] - 90 * Math.sin(a), mouth[1] + 90 * Math.cos(a)]), 'left'], ['碳酸钠粉末', W([40, -12]), 'left']);
    if (stage === 2) names.pop();
    if (bk.over) top = -320;
  } else {   // 镁条：陶土网上，坩埚钳夹住点燃，发出耀眼的白光、冒白烟，反应后留下白色固体（图 5-6）
    art(m, 'iron-gauze', 0, 0);
    if (stage === 0) svgEl(m, 'rect', { x: -90, y: -20, width: 180, height: 8, rx: 2 }, 'bd-cexp-mg');
    if (stage === 1) {
      // 坩埚钳：两根钳臂从左上方伸来，在轴点交叉，钳口夹住镁条上端；镁条斜垂向下，下端在陶土网上方燃烧
      var jaw = [-96, -206], end = [24, -78];
      metalWire(m, 'M -246 -318 L -118 -226 Q -106 -216 -100 -208', 4);
      metalWire(m, 'M -228 -336 L -118 -226 Q -104 -222 -90 -212', 4);
      svgEl(m, 'circle', { cx: -118, cy: -226, r: 5 }, 'bd-metal bd-thin');
      svgEl(m, 'path', { d: 'M ' + jaw[0] + ' ' + jaw[1] + ' L ' + end[0] + ' ' + end[1], style: 'stroke-width: 12px' }, 'bd-ink');
      svgEl(m, 'path', { d: 'M ' + jaw[0] + ' ' + jaw[1] + ' L ' + end[0] + ' ' + end[1], style: 'stroke-width: 6px' }, 'bd-cexp-mg-line');
      // 燃烧端：浅黄的光晕里一团白色强光焰（外层白、内层浅黄），焰底包住镁条下端
      svgEl(m, 'ellipse', { cx: end[0], cy: end[1] - 36, rx: 76, ry: 84, style: 'fill: url(#bd-g-glow)' }, 'bd-glow-pulse');
      var fl = svgEl(m, 'g', { transform: 'translate(' + end[0] + ',' + (end[1] + 14) + ') scale(1.6)' });   // 火焰的摇动动画用 transform，位置放在外层组上
      svgEl(fl, 'path', { d: 'M 0 -70 C 8 -48 22 -26 18 -12 A 18 18 0 0 1 -18 -12 C -22 -26 -8 -48 0 -70 Z' }, 'bd-cexp-mg-light bd-flicker');
      svgEl(fl, 'path', { d: 'M 0 -44 C 5 -31 11 -20 9 -10 A 9 9 0 0 1 -9 -10 C -11 -20 -5 -31 0 -44 Z' }, 'bd-cexp-mg-core bd-flicker-fast');
      names.push(['坩埚钳', W([-180, -270]), 'left']);
      top = -336;
    }
    if (stage === 2) cexpHeap(m, 0, -12, 70, 18, 'bd-cexp-mgo');
    names.push([stage === 2 ? '氧化镁' : '镁条', W(stage === 1 ? [-50, -168] : [-40, -16]), 'left'], ['陶土网', W([-96, -6]), 'left']);
    if (stage !== 1) top = -24;
  }
  var box = [x - 350, Math.min(W([0, top])[1], R[1] - 60), x + 350, y];
  cexpLabels(g, names, box, opts);
  out.delta = delta; out.tilt = tilt; out.balanced = Math.abs(delta) < 1e-9; out.leftPan = L; out.rightPan = R; out.top = W([0, top]);
  return out;
}

// —— 电解水 ——

// 木条：从 a（手持端）到 b（点燃端），点燃端画火焰，big 为真时火焰更旺（氧气使木条燃烧更旺）。
function cexpSplint(g, a, b, big) {
  cexpTube(g, 'M ' + a[0] + ' ' + a[1] + ' L ' + b[0] + ' ' + b[1], 14).setAttribute('class', 'bd-cexp-wood-core');
  art(g, 'flame', b[0], b[1] + 4, { scale: big ? 1.3 : 0.7 });
}

// 电解水（人教版九上图 4-25 照片，按霍夫曼电解器归纳成线描）：两支带刻度的玻璃管下端连通，上端有活塞和尖嘴；
// 中间的长管顶上是贮水球，球颈有开口的口沿；两管下端插电极，接直流电源，负极在左、正极在右。
// 铁架台的铁夹在刻度以下夹住中间的管（铁夹臂从两支刻度管后面穿过），铁杆顶端低于刻度，尖嘴口周围不挡木条。
// 通电前两管里的水一直满到活塞下面（0 刻度紧挨活塞下的管肩）。
// 通电后两极都有气泡，负极（氢气）与正极（氧气）的体积比约 2∶1；切断电源后打开活塞，用燃着的木条在尖嘴口检验：
// 负极端的气体能燃烧，产生淡蓝色火焰；正极端的气体使木条燃烧得更旺。(x, y) 是铁架台底座底面中心，也是中间管所在的横坐标。
// opts = { t（通电时间 0…1，负极端气体从 0 到 10 mL，正极端是它的一半）, powered（通电，默认 t 在 0…1 之间时为真）,
//          test（'none' | 'neg' | 'pos'：打开哪一端的活塞检验）, labels, highlight, hidden }。玻璃管刻度从活塞下向下 0…10 mL。
// 返回 { negTip, posTip: 尖嘴口, negGas, posGas: 两管气体体积（mL）, negSurface, posSurface: 两管液面纵坐标, supply: 电源中心 }。
function electrolyzer(parent, x, y, opts) {
  var t = Math.max(0, Math.min(1, opts.t || 0)), powered = opts.powered == null ? t > 0 && t < 1 : !!opts.powered, test = opts.test || 'none';
  var g = svgEl(parent, 'g'), mm = 30, y0 = y - 580, yb = y - 170, xs = [x - 84, x + 84], hw = 16;
  var gas = [10 * t, 5 * t], surf = [y0 + gas[0] * mm, y0 + gas[1] * mm];
  ironStand(g, x, y, { height: 300, clampY: 250 });   // 先画，铁夹臂在玻璃后面
  // 玻璃：两支刻度管（上接活塞和尖嘴）、下端的连通管、中间的长管和贮水球
  var bulbY = y - 806, bulbR = 40, hc = 9;

  // 外轮廓一笔画：左管 → 尖嘴 → 连通管上沿 → 中间管和贮水球（顶上开口）→ 右管；连通管下沿另画，接口处不画线
  function nozzle(cx, up) {
    var p = [[cx - hw, y0 - 8], [cx - 5, y0 - 32], [cx - 5, y0 - 62], [cx - 2, y0 - 72], [cx + 2, y0 - 72], [cx + 5, y0 - 62], [cx + 5, y0 - 32], [cx + hw, y0 - 8]];
    return (up ? p : p.reverse()).map(function (q) { return 'L ' + q[0] + ' ' + q[1]; }).join(' ');
  }
  var ry = Math.sqrt(bulbR * bulbR - hc * hc), ny = Math.sqrt(bulbR * bulbR - 100), neck = bulbY - bulbR - 14;
  var outline = 'M ' + (xs[0] - hw) + ' ' + (yb + 30) + ' ' + nozzle(xs[0], true) + ' V ' + (yb - 14) + ' H ' + (x - hc) + ' V ' + (bulbY + ry) +
    ' A ' + bulbR + ' ' + bulbR + ' 0 0 1 ' + (x - 10) + ' ' + (bulbY - ny) + ' V ' + neck + ' M ' + (x + 10) + ' ' + neck + ' V ' + (bulbY - ny) +
    ' A ' + bulbR + ' ' + bulbR + ' 0 0 1 ' + (x + hc) + ' ' + (bulbY + ry) + ' V ' + (yb - 14) + ' H ' + (xs[1] - hw) + ' ' + nozzle(xs[1], true) + ' V ' + (yb + 30);
  var under = 'M ' + (xs[0] + hw) + ' ' + (yb + 30) + ' V ' + (yb + 14) + ' H ' + (xs[1] - hw) + ' V ' + (yb + 30);
  svgEl(g, 'path', { d: outline.replace(' M ' + (x + 10) + ' ' + neck, ' H ' + (x + 10)) + ' H ' + (xs[1] - hw) + ' V ' + (yb + 14) + ' H ' + (xs[0] + hw) + ' V ' + (yb + 30) + ' Z' }, 'bd-glass-fill');
  // 水：两管液面以下、连通管、中间管；两管气体排出的水升进贮水球
  var rise = (gas[0] + gas[1]) * mm * 0.12, level = bulbY + bulbR * 0.7 - rise;
  xs.forEach(function (cx, i) {   // 还没有气体时水满到活塞
    var d = gas[i] > 0 ? cexpPath([[cx - hw, surf[i]], [cx + hw, surf[i]], [cx + hw, yb + 30], [cx - hw, yb + 30]], true)
      : cexpPath([[cx - 5, y0 - 44], [cx + 5, y0 - 44], [cx + 5, y0 - 32], [cx + hw, y0 - 8], [cx + hw, yb + 30], [cx - hw, yb + 30], [cx - hw, y0 - 8], [cx - 5, y0 - 32]], true);
    svgEl(g, 'path', { d: d }, 'bd-liquid');
  });
  svgEl(g, 'rect', { x: xs[0], y: yb - 14, width: xs[1] - xs[0], height: 28 }, 'bd-liquid');
  svgEl(g, 'rect', { x: x - hc, y: bulbY + ry - 2, width: 2 * hc, height: yb - 12 - (bulbY + ry) }, 'bd-liquid');
  var lw = Math.sqrt(Math.max(0, bulbR * bulbR - (level - bulbY) * (level - bulbY)));
  svgEl(g, 'path', { d: 'M ' + (x - lw) + ' ' + level + ' A ' + bulbR + ' ' + bulbR + ' 0 ' + (level < bulbY ? 1 : 0) + ' 0 ' + (x + lw) + ' ' + level + ' Z' }, 'bd-liquid');
  svgEl(g, 'line', { x1: x - lw, y1: level, x2: x + lw, y2: level }, 'bd-main bd-observe');
  // 电极和气泡：通电时负极气泡多、正极少
  xs.forEach(function (cx, i) {
    svgEl(g, 'path', { d: 'M ' + cx + ' ' + (yb + 30) + ' V ' + (yb - 40) }, 'bd-cexp-electrode');
    if (powered) cexpBubbles(g, cx, yb - 56, i ? 3 : 5, i ? 44 : 26, 4);
  });
  // 墨线
  svgEl(g, 'path', { d: outline }, 'bd-glass');
  svgEl(g, 'path', { d: under }, 'bd-glass');
  svgEl(g, 'path', { d: 'M ' + (x - 10) + ' ' + neck + ' Q ' + (x - 10) + ' ' + (neck - 6) + ' ' + (x - 17) + ' ' + (neck - 8) + ' M ' + (x + 10) + ' ' + neck + ' Q ' + (x + 10) + ' ' + (neck - 6) + ' ' + (x + 17) + ' ' + (neck - 8) }, 'bd-glass');   // 球颈口沿向外翻
  shine(g, 'M ' + (xs[0] - 9) + ' ' + (y0 + 20) + ' V ' + (yb - 30), 5);
  // 液面线、刻度：0 在活塞下，向下每 1 mL 一格，每 2 mL 标数字，都标在管的右侧
  xs.forEach(function (cx, i) {
    var dir = 1;
    for (var k = 0; k <= 10; k++) {
      var yy = y0 + k * mm, major = k % 2 === 0;
      svgEl(g, 'line', { x1: cx + dir * hw, y1: yy, x2: cx + dir * (hw - (major ? 14 : 8)), y2: yy }, 'bd-scale' + (major ? ' bd-scale-major' : ''));
      if (major) svgEl(g, 'text', { x: cx + dir * (hw + 10), y: yy + 9, 'text-anchor': 'start' }, 'bd-label bd-tick', String(k));
    }
    if (gas[i] > 0) svgEl(g, 'line', { x1: cx - hw, y1: surf[i], x2: cx + hw, y2: surf[i] }, 'bd-main bd-observe');
  });
  // 活塞：检验时打开（把手顺着管），否则关闭（把手横着）
  xs.forEach(function (cx, i) {
    var open = test === (i ? 'pos' : 'neg'), cy = y0 - 44;
    svgEl(g, 'rect', open ? { x: cx - 5, y: cy - 26, width: 10, height: 52, rx: 4 } : { x: cx - 30, y: cy - 5, width: 60, height: 10, rx: 4 }, 'bd-device bd-thin');
    svgEl(g, 'circle', { cx: cx, cy: cy, r: 11 }, 'bd-device');
  });
  // 下端橡胶塞、导线、直流电源（负极接左管、正极接右管）
  xs.forEach(function (cx) { svgEl(g, 'rect', { x: cx - hw - 4, y: yb + 30, width: 2 * hw + 8, height: 26, rx: 4 }, 'bd-rubber'); });
  var sx = x - 360, sy = y, S = art(g, 'cexp-dc-supply', sx, sy), neg = [sx + 24, sy - 64], pos = [sx + 70, sy - 64];
  svgEl(g, 'path', { d: 'M ' + xs[0] + ' ' + (yb + 56) + ' V ' + (y - 76) + ' Q ' + xs[0] + ' ' + (y - 100) + ' ' + (xs[0] - 24) + ' ' + (y - 100) + ' H ' + (neg[0] + 24) + ' Q ' + neg[0] + ' ' + (y - 100) + ' ' + neg[0] + ' ' + neg[1] }, 'bd-wire');
  svgEl(g, 'path', { d: 'M ' + xs[1] + ' ' + (yb + 56) + ' V ' + (y - 70) + ' Q ' + xs[1] + ' ' + (y - 50) + ' ' + (xs[1] - 24) + ' ' + (y - 50) + ' H ' + (pos[0] + 24) + ' Q ' + pos[0] + ' ' + (y - 50) + ' ' + pos[0] + ' ' + (pos[1] + 4) }, 'bd-wire');
  knob(g, neg[0], neg[1], 14, 'neg');
  knob(g, pos[0], pos[1], 14, 'pos');
  // 极性符号在面板内框里：负极在负接线柱左边，正极在正接线柱右边，避开从上方、下方接来的导线
  svgEl(g, 'text', { x: neg[0] - 24, y: neg[1] + 9, 'text-anchor': 'middle' }, 'bd-label bd-cexp-nohalo', '−');
  svgEl(g, 'text', { x: pos[0] + 23, y: pos[1] + 8, 'text-anchor': 'middle' }, 'bd-label bd-cexp-nohalo', '+');
  // 检验：燃着的木条放在打开的尖嘴口
  var tips = xs.map(function (cx) { return [cx, y0 - 72]; });
  if (test === 'neg') {
    svgEl(g, 'path', { d: 'M ' + tips[0][0] + ' ' + (tips[0][1] - 44) + ' C ' + (tips[0][0] + 6) + ' ' + (tips[0][1] - 28) + ' ' + (tips[0][0] + 12) + ' ' + (tips[0][1] - 16) + ' ' + (tips[0][0] + 10) + ' ' + (tips[0][1] - 6) + ' A 10 10 0 0 1 ' + (tips[0][0] - 10) + ' ' + (tips[0][1] - 6) + ' C ' + (tips[0][0] - 12) + ' ' + (tips[0][1] - 16) + ' ' + (tips[0][0] - 6) + ' ' + (tips[0][1] - 28) + ' ' + tips[0][0] + ' ' + (tips[0][1] - 44) + ' Z' }, 'bd-cexp-h2-flame');
    cexpSplint(g, [tips[0][0] - 160, tips[0][1] + 50], [tips[0][0] - 24, tips[0][1] - 6], false);
  }
  if (test === 'pos') cexpSplint(g, [tips[1][0] + 170, tips[1][1] + 30], [tips[1][0] + 8, tips[1][1] - 6], true);
  var box = [sx - 120, neck - 8, x + 140, y];
  cexpLabels(g, [['负极端的玻璃管', [xs[0] - hw, y0 + 200], 'left'], ['正极端的玻璃管', [xs[1] + hw, y0 + 200], 'right'], ['活塞', [xs[0] - 28, y0 - 44], 'left'], ['尖嘴口', [tips[1][0] + 3, tips[1][1] + 4], 'right'], ['直流电源', [sx, sy - 110], 'left']], box, opts);
  return { negTip: tips[0], posTip: tips[1], negGas: gas[0], posGas: gas[1], negSurface: surf[0], posSurface: surf[1], supply: [sx, sy - 60] };
}

// —— 燃烧的条件 ——

// 白磷：一小块蜡状固体，(x, y) 是底面中点
function cexpWhiteP(g, x, y) {
  return svgEl(g, 'path', { d: 'M ' + (x - 16) + ' ' + y + ' Q ' + (x - 18) + ' ' + (y - 18) + ' ' + x + ' ' + (y - 18) + ' Q ' + (x + 18) + ' ' + (y - 18) + ' ' + (x + 16) + ' ' + y + ' Z' }, 'bd-cexp-white-p');
}
// 薄铜片：(x, y) 是上表面中点，半宽 w，厚 h（默认 9）
function cexpPlate(g, x, y, w, h) {
  svgEl(g, 'rect', { x: x - w, y: y, width: 2 * w, height: h || 9, rx: 2 }, 'bd-cexp-copper');
  return [x, y];
}

// 燃烧的条件（人教版九上图 7-5、实验活动 3 图 7-44）。
// variant 'phosphorus'（默认，图 7-5）：烧杯里是热水，杯口盖薄铜片，铜片上一边放白磷、一边放红磷，水底放一块白磷。(x, y) 是烧杯底中心。
//   铜片上的白磷燃烧、红磷不燃（温度没到红磷的着火点），水中的白磷不燃（没有氧气）；oxygen 为真时拿掉铜片（图 7-5 Ⅱ），
//   用导管向水中的白磷通氧气，白磷在水下燃烧。
// variant 'copper-plate'（图 7-44）：三脚架上放薄铜片，两侧分别放乒乓球碎片和滤纸碎片，用酒精灯加热铜片中部。(x, y) 是桌面上灯座底面中心。
//   heat（加热进程 0…1）到 0.35 乒乓球碎片先燃烧，到 0.75 滤纸碎片也燃烧（乒乓球碎片的着火点低）。
//   照图 7-44：三脚架高约为酒精灯的 1.7 倍，灯焰缩到约灯身一半高，焰尖在铜片中部下面。
// opts = { variant, oxygen, heat, burning（要燃烧的物体名数组，给了就不按教材结果判断）, labels, highlight, hidden }。
// 名称照教材：白磷、红磷、热水、氧气；乒乓球碎片、滤纸碎片、薄铜片。
// 返回 { burning: { 名称: 是否燃烧 }，各物体位置（[x, y]）, plate: 铜片上表面中点（有铜片时） }。
function combustionCondition(parent, x, y, opts) {
  var g = svgEl(parent, 'g'), out = { burning: {} }, items = [];
  function burns(name, def) { var b = opts.burning ? opts.burning.indexOf(name) >= 0 : def; out.burning[name] = b; return b; }
  if (opts.variant === 'copper-plate') {
    var heat = Math.max(0, Math.min(1, opts.heat == null ? 0.5 : opts.heat)), ph = y - 275, fs = 0.42;
    // 三脚架：铁圈和三条腿。后面那条腿在灯后，下到瓷灯芯管的圆盘后面就被灯挡住
    rod(g, x + 8, ph + 10, x + 10, y - 146, 10, 'bd-iron');
    var lamp = alcoholLamp(g, x, y, { lit: heat > 0, fuel: 0.5 });
    if (heat > 0) g.lastChild.setAttribute('transform', 'translate(' + x + ',' + (y - 166) + ') scale(' + fs + ') translate(0,166)');   // 灯焰（连同光晕）以灯芯为原点缩小
    [-1, 1].forEach(function (sg) {
      svgEl(g, 'path', { d: 'M ' + (x + sg * 128) + ' ' + (ph + 10) + ' L ' + (x + sg * 150) + ' ' + (y - 6) + ' L ' + (x + sg * 176) + ' ' + (y - 6) }, 'bd-cexp-leg-ink');
      svgEl(g, 'path', { d: 'M ' + (x + sg * 128) + ' ' + (ph + 10) + ' L ' + (x + sg * 150) + ' ' + (y - 6) + ' L ' + (x + sg * 176) + ' ' + (y - 6) }, 'bd-cexp-leg');
    });
    ['bd-cexp-ring-ink', 'bd-cexp-ring'].forEach(function (c) { svgEl(g, 'ellipse', { cx: x, cy: ph + 12, rx: 128, ry: 14 }, c); });
    out.plate = cexpPlate(g, x, ph - 6, 176);
    // 乒乓球碎片（弯的薄片）和滤纸碎片（平的薄片），同样大小，分放铜片两侧
    var pp = [x - 118, ph - 6], fp = [x + 118, ph - 6];
    svgEl(g, 'path', { d: 'M ' + (pp[0] - 24) + ' ' + pp[1] + ' Q ' + pp[0] + ' ' + (pp[1] - 22) + ' ' + (pp[0] + 24) + ' ' + pp[1] + ' L ' + (pp[0] + 18) + ' ' + pp[1] + ' Q ' + pp[0] + ' ' + (pp[1] - 14) + ' ' + (pp[0] - 18) + ' ' + pp[1] + ' Z' }, 'bd-cexp-pingpong');
    svgEl(g, 'rect', { x: fp[0] - 24, y: fp[1] - 6, width: 48, height: 6 }, 'bd-cexp-paper');
    if (burns('乒乓球碎片', heat >= 0.35)) art(g, 'flame', pp[0], pp[1] - 12, { scale: 0.9 });
    if (burns('滤纸碎片', heat >= 0.75)) art(g, 'flame', fp[0], fp[1] - 8, { scale: 0.9 });
    out['乒乓球碎片'] = pp; out['滤纸碎片'] = fp; out.flame = [x, y - 166 - 204 * fs];
    // 薄铜片的引线从铜片右端伸出铁圈的一段竖直向下，再水平引到右边，和滤纸碎片的引线上下错开
    var cu = [x + 164, ph - 1.5], bend = [cu[0], ph + 64];
    items = [['乒乓球碎片', [pp[0] - 10, pp[1] - 8], 'left'], ['滤纸碎片', [fp[0] - 10, fp[1] - 3], 'right'], ['薄铜片', bend, 'right'], ['酒精灯', [x - 70, y - 60], 'left']];
    var tags = cexpLabels(g, items, [x - 190, ph - 90, x + 190, y], opts);
    if (tags['薄铜片']) {
      Array.prototype.forEach.call(tags['薄铜片'].querySelectorAll('path'), function (pa) { var d = pa.getAttribute('d'); pa.setAttribute('d', 'M ' + cu[0] + ' ' + cu[1] + ' V ' + bend[1] + ' ' + d.slice(d.indexOf('H'))); });
      var dot = tags['薄铜片'].querySelector('circle');
      if (dot) dot.setAttribute('cy', cu[1]);
    }
    return out;
  }
  var oxy = !!opts.oxygen, bk = beaker(svgEl(g, 'g', {}, 'bd-cexp-plain'), x, y, { volume: 125 }), rim = bk.rim;
  // 热水上方的水蒸气：几条规则的竖波纹
  for (var i = 0; i < 5; i++) {
    var sx = x - 72 + i * 36, top = rim + 26 + (i % 2) * 14, d = 'M ' + sx + ' ' + (bk.surface - 14);
    for (var yy = bk.surface - 14, k = 0; yy > top + 1; k++) { var ny = Math.max(top, yy - 26); d += ' Q ' + (sx + (k % 2 ? -8 : 8)) + ' ' + (yy - 13) + ' ' + sx + ' ' + ny; yy = ny; }
    svgEl(g, 'path', { d: d }, 'bd-cexp-steam');
  }
  // 水底的白磷；通氧气时在水下燃烧，冒气泡
  var wp = [x, y - 10];
  cexpWhiteP(g, wp[0], wp[1]);
  out['水中的白磷'] = wp;
  items.push(['热水', [x + 60, bk.surface + 40], 'right'], ['白磷', [wp[0] + 14, wp[1] - 8], 'right']);
  if (oxy) {   // 导管从左边伸进水里，管口正对白磷上方；水平段短，烧杯留在画面中间，「氧气」写在箭头上方
    cexpTube(g, 'M ' + (x - 130) + ' ' + (rim - 40) + ' H ' + (x - 18) + ' Q ' + x + ' ' + (rim - 40) + ' ' + x + ' ' + (rim - 22) + ' V ' + (wp[1] - 40), 12, false, true);
    cexpBubbles(g, x + 28, wp[1] - 56, 3, 24, 5);
    svgEl(g, 'path', { d: 'M ' + (x - 206) + ' ' + (rim - 40) + ' H ' + (x - 146) }, 'bd-main bd-guide');
    svgEl(g, 'path', { d: 'M ' + (x - 158) + ' ' + (rim - 50) + ' L ' + (x - 142) + ' ' + (rim - 40) + ' L ' + (x - 158) + ' ' + (rim - 30) + ' Z' }, 'bd-dot-guide');
    svgEl(g, 'text', { x: x - 176, y: rim - 62, 'text-anchor': 'middle' }, 'bd-label', '氧气');
  } else {   // 杯口盖薄铜片（厚 12，盖住杯嘴），白磷在左、红磷在右
    out.plate = cexpPlate(g, x, rim - 14, 150, 12);
    var tp = [x - 90, rim - 14], rp = [x + 90, rim - 14];
    cexpWhiteP(g, tp[0], tp[1]);
    cexpRedP(g, rp[0], rp[1], 26, 14);
    if (burns('铜片上的白磷', true)) art(g, 'flame', tp[0], tp[1] - 16, { scale: 0.9 });
    if (burns('红磷', false)) art(g, 'flame', rp[0], rp[1] - 14, { scale: 0.9 });
    out['铜片上的白磷'] = tp; out['红磷'] = rp;
    items.push(['白磷', [tp[0] - 10, tp[1] - 10], 'left'], ['红磷', [rp[0] + 10, rp[1] - 8], 'right']);
  }
  if (burns('水中的白磷', oxy)) art(g, 'flame', wp[0], wp[1] - 16, { scale: 0.8 });
  cexpLabels(g, items, [x - 160, rim - 90, x + 160, y], opts);
  return out;
}
