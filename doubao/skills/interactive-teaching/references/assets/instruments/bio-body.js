// @requires instruments/biology.js instruments/lab.js
/* 器材 · 生物·人体结构：bellJarModel（钟罩模型），salivaTest（馒头在口腔中的变化），digestionMolecules（营养物质的消化），
 * intestineVillus（小肠的皱襞和绒毛），fertilization（排卵、受精和胚泡发育），reproductiveSystem（男性、女性生殖系统）。
 * 结构图守 biology.js 的共用接口（data-part、scale、highlight、hidden、labels，返回 { parts, box }），公用部件 bioFinish、bioFlow、bioZoom 来自 biology.js，
 * 试管、温度计来自 lab.js。 */

// 钟罩模型：人教版七下「演示实验」。玻璃罩模拟胸廓，玻璃管模拟气管、支气管，气球模拟肺，橡皮膜模拟膈。(x, y) 是罩口底边中心，scale 1 时约 360 宽、650 高。
// opts = { pull（−1…1：−1 向上推橡皮膜，0 放松，1 向下拉；向下拉时罩内容积变大，气球胀大，同吸气）,
//          t（写了画气流颗粒沿玻璃管进出气球；页面把 t 设为 k × pull 的变化量，下拉时颗粒进气球，上推时退出来）, 以及共用 opts }。
// 结构：玻璃罩、玻璃管、气球、橡皮膜。labels 为 true 时每个名称下面写它模拟的结构（教材原话：玻璃罩模拟胸廓……）。
// 另返回 airway = { left, right }（画布坐标折线：管口 → 分叉 → 气球中心，给 bioFlow）、balloons（两个气球的中心）、membrane（橡皮膜中央拉手，放拖动点）。
function bellJarModel(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, pull = Math.max(-1, Math.min(1, +opts.pull || 0)), k = (pull + 1) / 2, d = 64 * pull;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'bell-jar', 0, 0), A = {};
  svgEl(g, 'g', { 'data-part': '玻璃罩' }).appendChild(g.firstChild);   // 罩的后层（玻璃底色）
  // 橡皮膜：两端绷在罩口的箍上，中央随 pull 下凹或上凸；中央粘一个拉手
  // 两端压在箍下（y = 6），放松时中央略下垂到 16，露在箍下面
  var mc = 16 + d, mem = svgEl(g, 'g', { 'data-part': '橡皮膜' }), md = 'M -176 6 Q 0 ' + (2 * mc - 6) + ' 176 6';
  svgEl(mem, 'path', { d: md, style: 'stroke-width: 13px' }, 'bd-bio-tube-ink');
  svgEl(mem, 'path', { d: md, style: 'stroke-width: 7px' }, 'bd-body-membrane');
  svgEl(mem, 'path', { d: 'M 0 ' + (mc + 4) + ' V ' + (mc + 24) }, 'bd-ink');
  svgEl(mem, 'rect', { x: -22, y: mc + 22, width: 44, height: 16, rx: 8 }, 'bd-body-grip');
  // 玻璃管：从塞子上面插进罩里，在罩中部分成两支短管（同教材，气球几乎直接扎在分叉口上）；先画墨线再压管腔色，分叉处连成一体
  var NX = 24, NY = -300;   // 两个管口
  var tube = 'M 0 -500 V -320 L ' + -NX + ' ' + NY + ' M 0 -320 L ' + NX + ' ' + NY;
  var tg = svgEl(g, 'g', { 'data-part': '玻璃管' });
  svgEl(tg, 'path', { d: tube, style: 'stroke-width: 18px' }, 'bd-bio-tube-ink');
  svgEl(tg, 'path', { d: tube, style: 'stroke-width: 12px' }, 'bd-body-glass-tube');
  // 气球：扎在两个管口上；瘪时细长、几乎竖直挂在分叉下面，胀大时变圆、向两侧斜开
  var bg = svgEl(g, 'g', { 'data-part': '气球' }), w = 24 + 32 * k, h = 112 + 40 * k, centers = [];
  [-1, 1].forEach(function (side) {
    var ang = side * (18 + 22 * k), rad = ang * Math.PI / 180, nx = side * NX, ny = NY;
    var one = svgEl(bg, 'g', { transform: 'translate(' + nx + ',' + ny + ') rotate(' + bioR(-ang) + ')' });
    var b0 = 12;
    svgEl(one, 'path', { d: 'M -9 ' + b0 + ' C -9 ' + (b0 + 10) + ' ' + bioR(-w) + ' ' + bioR(b0 + h * 0.12) + ' ' + bioR(-w) + ' ' + bioR(b0 + h * 0.46) +
      ' C ' + bioR(-w) + ' ' + bioR(b0 + h * 0.84) + ' ' + bioR(-w * 0.56) + ' ' + bioR(b0 + h) + ' 0 ' + bioR(b0 + h) +
      ' C ' + bioR(w * 0.56) + ' ' + bioR(b0 + h) + ' ' + bioR(w) + ' ' + bioR(b0 + h * 0.84) + ' ' + bioR(w) + ' ' + bioR(b0 + h * 0.46) +
      ' C ' + bioR(w) + ' ' + bioR(b0 + h * 0.12) + ' 9 ' + (b0 + 10) + ' 9 ' + b0 + ' Z' }, 'bd-body-balloon');
    svgEl(one, 'rect', { x: -11, y: -4, width: 22, height: 16, rx: 4 }, 'bd-body-tie');
    var cy = b0 + h * 0.52;
    centers.push([nx - Math.sin(-rad) * cy, ny + Math.cos(-rad) * cy]);
  });
  svgEl(g, 'g', { 'data-part': '玻璃罩' }).appendChild(look.front());   // 罩的墨线、塞子、箍和反光
  var cap = svgEl(g, 'g', { 'data-part': '玻璃管' });   // 塞子上面露出的一截管子，管口画成一个开口的小椭圆
  svgEl(cap, 'path', { d: 'M 0 -536 V -510', style: 'stroke-width: 18px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(cap, 'path', { d: 'M 0 -536 V -510', style: 'stroke-width: 12px' }, 'bd-body-glass-tube');
  svgEl(cap, 'ellipse', { cx: 0, cy: -536, rx: 8, ry: 3 }, 'bd-body-tube-mouth');
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var way = function (i) { return [[0, -536], [0, -320], [(i ? NX : -NX), NY], centers[i]].map(P); };
  if (opts.t != null) [0, 1].forEach(function (i) { bioFlow(root, way(i), +opts.t, { count: 4, r: 7 * s }); });
  var memY = function (xx) { var u = (xx + 176) / 352; return 6 + 4 * (mc - 6) * u * (1 - u); };
  A['玻璃罩'] = [170, -170]; A['玻璃罩.左'] = [-170, -170]; A['玻璃管'] = [9, -420]; A['玻璃管.左'] = [-9, -420];
  A['气球'] = centers[0]; A['气球.右'] = centers[1]; A['橡皮膜'] = [-110, memY(-110)]; A['橡皮膜.右'] = [110, memY(110)];
  var anchors = {};
  for (var n in A) anchors[n] = P(A[n]);
  var notes = opts.labels ? { 玻璃罩: '模拟胸廓', 玻璃管: '模拟气管、支气管', 气球: '模拟肺', 橡皮膜: '模拟膈' } : null;
  var out = bioFinish(root, anchors, bioWith(opts, { elbow: true, notes: notes, pitch: 96 }), [x - 182 * s, y - 560 * s, x + 182 * s, y + Math.max(40, mc + 40) * s], x);
  out.airway = { left: way(0), right: way(1) };
  out.balloons = centers.map(P);
  out.membrane = P([0, mc + 30]);
  return out;
}

// 馒头在口腔中的变化：人教版七下「探究」、苏教版七下「食物在口腔内的化学性消化」。三支试管放进温水的大烧杯里，旁边插温度计。(x, y) 是烧杯底面中心，scale 1 时约 550 宽、400 高。
// opts = { tubes（最多三支，默认教材的①②③：[{ food: 'crumb' 碎屑 | 'block' 馒头块, liquid: 'saliva' 唾液 | 'water' 清水, stir: true / false }]，各加 2 mL）,
//          temp（水浴温度 ℃，默认 37）, t（在水浴里放了几分钟，默认 10）, iodine（true：已滴加碘液，按剩下的淀粉显色）, labels（true：烧杯下面写每支试管的处理）, 以及 scale、highlight（'①' '②' '③'） }。
// 淀粉分解的快慢：清水不分解；唾液在 37 ℃ 最快，低于 5 ℃ 或高于 60 ℃ 几乎不分解；馒头块、不搅拌都慢得多。教材的①②③在 37 ℃ 放 5—10 分钟后，①不变蓝，②③变蓝。
// 剩下的淀粉多于一半显深蓝，一成半到一半显浅蓝，再少不变蓝（碘液的棕黄色）。
// 返回 { parts, box, tubes: [{ mouth, bottom, starch（剩下的淀粉 0…1）, blue（滴碘液后是否变蓝） }] }。
function salivaTest(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, temp = opts.temp == null ? 37 : +opts.temp, mins = opts.t == null ? 10 : Math.max(0, +opts.t);
  var list = (opts.tubes || [{ food: 'crumb', liquid: 'saliva', stir: true }, { food: 'crumb', liquid: 'water', stir: true }, { food: 'block', liquid: 'saliva', stir: false }]).slice(0, 3);
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'saliva-bath', 0, 0), WL = -166;
  svgEl(g, 'path', { d: 'M -260 ' + WL + ' V -16 Q -260 0 -244 0 H 244 Q 260 0 260 -16 V ' + WL + ' Z' }, 'bd-body-bath');
  svgEl(g, 'path', { d: 'M -260 ' + WL + ' H 260' }, 'bd-body-bath-line');
  // 唾液淀粉酶的活性：37 ℃ 为 1，向两侧下降，5 ℃ 以下、60 ℃ 以上为 0
  var act = Math.max(0, temp <= 37 ? 1 - Math.pow((37 - temp) / 32, 2) : 1 - Math.pow((temp - 37) / 23, 2));
  var mark = ['①', '②', '③'], res = [], anchors = {};
  list.forEach(function (tb, i) {
    var cx = -170 + 100 * i, top = -330, by = top + 300;
    var rate = tb.liquid === 'saliva' ? act * (tb.food === 'block' ? 0.35 : 1) * (tb.stir ? 1 : 0.6) : 0;
    var left = 1 - Math.min(1, rate * mins / 5), tone = left > 0.5 ? 'blue' : left > 0.15 ? 'weak' : 'none';
    var tg = svgEl(g, 'g', { 'data-part': mark[i] });
    if ((opts.highlight || []).indexOf(mark[i]) >= 0) {   // 玻璃是半透明的，焦点光圈不用滤镜，沿管壁外描一圈
      var ring = 'M ' + (cx - 31) + ' ' + (top - 2) + ' V ' + (by - 22) + ' A 31 31 0 0 0 ' + (cx + 31) + ' ' + (by - 22) + ' V ' + (top - 2) + ' Z';
      svgEl(tg, 'path', { d: ring }, 'bd-body-ring');
    }
    var tt = testTube(tg, cx, top, { length: 300, fill: 0.27, liquidCls: opts.iodine ? 'bd-body-iodine-' + tone : 'bd-body-clear' });
    var sh = tg.querySelectorAll('.bd-shine');   // 管壁反光只留在液面以上，不压到液体和馒头上
    sh[sh.length - 1].setAttribute('d', 'M ' + (cx - 14) + ' ' + (top + 24) + ' V ' + bioR(tt.surface - 12));
    // 馒头：碎屑堆在管底，馒头块是贴着管底的一整块；滴碘液后有淀粉的地方变蓝
    var fc = 'bd-body-bread' + (opts.iodine && tone !== 'none' ? '-' + tone : '');
    if (tb.food === 'block') {
      svgEl(tg, 'path', { d: 'M ' + (cx - 16) + ' ' + (by - 44) + ' V ' + (by - 22) + ' A 16 16 0 0 0 ' + (cx + 16) + ' ' + (by - 22) + ' V ' + (by - 44) +
        ' Q ' + (cx + 16) + ' ' + (by - 50) + ' ' + (cx + 10) + ' ' + (by - 50) + ' H ' + (cx - 10) + ' Q ' + (cx - 16) + ' ' + (by - 50) + ' ' + (cx - 16) + ' ' + (by - 44) + ' Z' }, fc);
    } else {
      SALIVA_CRUMBS.forEach(function (c) { svgEl(tg, 'rect', { x: -6, y: -5, width: 12, height: 10, rx: 3, transform: 'translate(' + (cx + c[0]) + ',' + (by - c[1]) + ') rotate(' + c[2] + ')' }, fc); });
    }
    svgEl(g, 'text', { x: cx, y: top - 26, 'text-anchor': 'middle' }, 'bd-label', mark[i]);
    if (opts.labels) [tb.food === 'block' ? '馒头块' : '碎屑', tb.liquid === 'water' ? '清水' : '唾液', tb.stir ? '搅拌' : '不搅拌'].forEach(function (txt, j) {
      svgEl(g, 'text', { x: cx, y: 50 + 36 * j, 'text-anchor': 'middle' }, 'bd-label bd-callout-note', txt);
    });
    anchors[mark[i]] = [x + cx * s, y + (top + 150) * s];
    res.push({ mouth: [x + cx * s, y + top * s], bottom: [x + cx * s, y + by * s], starch: bioR(left * 100) / 100, blue: tone !== 'none' });
  });
  thermometer(g, 150, -44, { min: 0, max: 100, minor: 5, major: 20, value: Math.max(0, Math.min(100, temp)), height: 220 });
  look.front();
  var out = bioFinish(root, anchors, bioWith(opts, { labels: false, highlight: [] }), [x - 276 * s, y - 380 * s, x + 276 * s, y + (opts.labels ? 130 : 10) * s]);
  out.tubes = res;
  return out;
}
// 管底一堆馒头碎屑：[距管中线, 离管底的高, 转角]，都在管内壁以内
var SALIVA_CRUMBS = [[-7, 9, 12], [7, 9, -18], [-13, 21, -8], [0, 20, 24], [13, 21, 6], [-8, 32, 30], [7, 32, -10], [-14, 43, 4], [1, 43, -26], [14, 44, 16]];

// 营养物质的消化：人教版七下图 4-21「淀粉分解成麦芽糖」、苏教版七下图 9-13「消化酶的作用」、图 9-14。消化酶画成剪刀，把大分子剪成小分子。
// 淀粉是一串六边形（葡萄糖单位），蛋白质是一串彩色小球（氨基酸），脂肪是一大滴，被胆汁乳化成脂肪微粒，再分解成甘油（短棒）和脂肪酸（折线）。
// (x, y) 是图的中心。opts = { nutrient（'starch' | 'protein' | 'fat' | 'all'，默认 'all'：三行从上到下是淀粉、蛋白质、脂肪）,
//   site（不写时画全过程：每行三个阶段，箭头上写酶和部位，约 1600 宽；写 'mouth' 口腔 | 'stomach' 胃 | 'intestine' 小肠 时每行只画这一处的变化，约 1100 宽）,
//   t（site 写了时有用：0…1 这一处的分解进度，前一半剪断，后一半散开；默认 1）, hidden（名称数组：这几个名称换成空白框）, highlight（行名：'淀粉' '蛋白质' '脂肪'，整行铺荧光底）, scale }。
// 各处的变化按教材：口腔里淀粉只有一小部分分解成麦芽糖；胃里蛋白质初步分解；小肠里淀粉、蛋白质、脂肪都彻底分解成葡萄糖、氨基酸、甘油和脂肪酸，脂肪先被胆汁乳化。
// 返回 { parts（每行一个），box, rows: { 行名: 行中心 } }。
function digestionMolecules(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, site = { mouth: 0, stomach: 1, intestine: 2 }[opts.site], t = Math.max(0, Math.min(1, opts.t == null ? 1 : +opts.t));
  var keys = { starch: ['淀粉'], protein: ['蛋白质'], fat: ['脂肪'] }[opts.nutrient] || ['淀粉', '蛋白质', '脂肪'];
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var hid = opts.hidden || [], rows = {}, anchors = {}, half = site == null ? 800 : 560, H = 230;
  var name = function (parentG, cx, cy, txt) {
    if (hid.indexOf(txt) >= 0) return svgEl(parentG, 'rect', { x: cx - 64, y: cy - 34, width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
    return svgEl(parentG, 'text', { x: cx, y: cy, 'text-anchor': 'middle' }, 'bd-label', txt);
  };
  keys.forEach(function (key, r) {
    var cy = (r - (keys.length - 1) / 2) * H, rg = svgEl(g, 'g', { 'data-part': key }), D = DIGEST[key];
    if ((opts.highlight || []).indexOf(key) >= 0) svgEl(rg, 'rect', { x: -half, y: cy - 100, width: 2 * half, height: 236, rx: 24 }, 'bd-body-rowband');   // 高亮一行：整行铺荧光底
    rows[key] = [x, y + cy * s];
    anchors[key] = [x - half * s, y + cy * s];
    if (site == null) {
      // 全过程：三个阶段，中间两个箭头；箭头上方写酶，下方写部位
      [-600, 0, 600].forEach(function (cx, j) {
        digestDraw(rg, D, D.stages[j], D.stages[j], 0, cx, cy);
        name(rg, cx, cy + 112, D.names[j]);
      });
      D.steps.forEach(function (st, j) {
        var x0 = -400 + 600 * j, x1 = -200 + 600 * j, xm = (x0 + x1) / 2;
        svgEl(rg, 'path', { d: 'M ' + x0 + ' ' + cy + ' H ' + (x1 - 4) }, 'bd-body-step');
        svgEl(rg, 'path', { d: 'M ' + (x1 - 16) + ' ' + (cy - 9) + ' L ' + x1 + ' ' + cy + ' L ' + (x1 - 16) + ' ' + (cy + 9) + ' Z' }, 'bd-body-step-head');
        if (st[2]) art(rg, 'enzyme-scissors', xm - 6, cy);
        else svgEl(rg, 'path', { d: 'M ' + xm + ' ' + (cy - 20) + ' C ' + (xm + 4) + ' ' + (cy - 11) + ' ' + (xm + 11) + ' ' + (cy - 5) + ' ' + (xm + 11) + ' ' + (cy + 3) +
          ' A 11 11 0 0 1 ' + (xm - 11) + ' ' + (cy + 3) + ' C ' + (xm - 11) + ' ' + (cy - 5) + ' ' + (xm - 4) + ' ' + (cy - 11) + ' ' + xm + ' ' + (cy - 20) + ' Z' }, 'bd-body-bile');   // 胆汁不是酶：画一滴胆汁，上尖下圆
        name(rg, xm, cy - 32, st[0]);
        svgEl(rg, 'text', { x: xm, y: cy + 54, 'text-anchor': 'middle' }, 'bd-label bd-callout-note', st[1]);
      });
    } else {
      // 一处的变化：行名在左，分子居中，右边写这一处起作用的酶；分子下面写它现在的名称，和行名相同时省去
      var ch = D.at[site], mid = digestDraw(rg, D, ch[0], ch[1], ch[2] ? t : 0, 0, cy), now = ch[2] ? (t < 0.5 ? ch[4] : ch[5]) : ch[4];
      if (hid.indexOf(key) >= 0) svgEl(rg, 'rect', { x: -458, y: cy - 23, width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
      else svgEl(rg, 'text', { x: -330, y: cy + 11, 'text-anchor': 'end' }, 'bd-label', key);
      svgEl(rg, 'text', { x: 330, y: cy + 11 }, 'bd-label bd-callout-note', ch[2] || '不被消化');
      if (ch[3] && mid) art(svgEl(rg, 'g', { transform: 'rotate(90 ' + bioR(mid[0]) + ' ' + bioR(mid[1]) + ')' }), 'enzyme-scissors', mid[0] - 30, mid[1]);   // 刀尖朝下，夹住正在剪的键
      if (now !== key) name(rg, 0, cy + 112, now);
    }
  });
  var n = keys.length, out = bioFinish(root, anchors, bioWith(opts, { labels: false, highlight: [] }), [x - half * s, y - (n * H / 2) * s, x + half * s, y + (n * H / 2) * s]);
  out.rows = rows;
  return out;
}

// 画一行分子：从状态 a 变到状态 b，进度 t（0…1）。状态是分段：[[单位序号…], …]，同一段里的单位连在一起；脂肪的状态是 'drop' 一大滴、'micro' 脂肪微粒、'parts' 甘油和脂肪酸。
// 前一半按顺序剪断 a 有、b 没有的键，后一半各段从 a 的位置移到 b 的位置。返回正在剪的那个键的中点（没有在剪时 null），放剪刀用。
function digestDraw(parent, D, a, b, t, cx, cy) {
  if (D.fat) return digestFat(parent, a, b, t, cx, cy);
  var pa = digestLayout(a, D.pitch, D.r), pb = digestLayout(b, D.pitch, D.r), u = Math.max(0, Math.min(1, (t - 0.5) / 0.5)), e = u * u * (3 - 2 * u);
  var inA = {}, inB = {};
  a.forEach(function (p) { for (var i = 1; i < p.length; i++) inA[p[i]] = 1; });
  b.forEach(function (p) { for (var i = 1; i < p.length; i++) inB[p[i]] = 1; });
  var cut = Object.keys(inA).filter(function (k) { return !inB[k]; }).map(Number).sort(function (p, q) { return p - q; });
  var done = Math.min(cut.length, Math.floor(Math.min(1, t / 0.5) * (cut.length + 0.001)));
  var pos = pa.map(function (p, i) { return [cx + p[0] + (pb[i][0] - p[0]) * e, cy + p[1] + (pb[i][1] - p[1]) * e]; });
  var bonds = svgEl(parent, 'g', {}), units = svgEl(parent, 'g', {});
  Object.keys(inA).map(Number).forEach(function (k) {
    if (!inB[k] && cut.indexOf(k) < done) return;
    svgEl(bonds, 'path', { d: 'M ' + bioPt(pos[k - 1]) + ' L ' + bioPt(pos[k]) }, 'bd-body-bond');
  });
  pos.forEach(function (p, i) {
    if (D.hex) svgEl(units, 'path', { d: digestHex(p, D.r) }, 'bd-body-sugar');
    else svgEl(units, 'circle', { cx: bioR(p[0]), cy: bioR(p[1]), r: D.r }, 'bd-body-aa' + (DIGEST_AA[i % DIGEST_AA.length]));
  });
  if (t <= 0 || t >= 0.5 || done >= cut.length) return null;
  var k = cut[done];
  return [(pos[k - 1][0] + pos[k][0]) / 2, (pos[k - 1][1] + pos[k][1]) / 2];
}
// 各段排成一行，宽过 340 时分成两行，居中：段内单位相距 pitch，段与段之间空 26，两行相距 60
function digestLayout(pieces, pitch, r) {
  var widths = pieces.map(function (p) { return (p.length - 1) * pitch + 2 * r; }), total = widths.reduce(function (q, w) { return q + w; }, 0) + 26 * (pieces.length - 1);
  var lines = total > 340 ? 2 : 1, target = total / lines, rowsOf = [[]], acc = 0, out = [];
  pieces.forEach(function (p, i) {
    if (lines > 1 && rowsOf.length < lines && rowsOf[rowsOf.length - 1].length && acc + widths[i] / 2 > target) { rowsOf.push([]); acc = 0; }
    rowsOf[rowsOf.length - 1].push(i); acc += widths[i] + 26;
  });
  rowsOf.forEach(function (row, ri) {
    var w = row.reduce(function (q, i) { return q + widths[i]; }, 0) + 26 * (row.length - 1), x0 = -w / 2, yy = (ri - (rowsOf.length - 1) / 2) * 60;
    row.forEach(function (i) { pieces[i].forEach(function (unit, j) { out[unit] = [x0 + r + j * pitch, yy]; }); x0 += widths[i] + 26; });
  });
  return out;
}
// 六边形（左右两个顶点在横线上，同教材图 4-21）
function digestHex(c, r) {
  var pts = [];
  for (var i = 0; i < 6; i++) { var a = Math.PI / 3 * i; pts.push([c[0] + r * Math.cos(a), c[1] + r * Math.sin(a)]); }
  return bioPoly(pts) + ' Z';
}
// 脂肪：大滴 → 脂肪微粒（胆汁乳化，没有剪刀）→ 甘油和脂肪酸。v 是连续的阶段（0 大滴，1 微粒，2 甘油和脂肪酸），从 a 走到 b
function digestFat(parent, a, b, t, cx, cy) {
  var idx = { drop: 0, micro: 1, parts: 2 }, v = idx[a] + (idx[b] - idx[a]) * t, gl = svgEl(parent, 'g', {});
  if (v < 1) {   // 乳化：大滴缩小，微粒从里面分出来
    svgEl(gl, 'circle', { cx: cx, cy: cy, r: bioR(60 - 42 * v) }, 'bd-body-fat');
    if (v > 0) DIGEST_DROPS.slice(1).forEach(function (p) { svgEl(gl, 'circle', { cx: cx + p[0], cy: cy + p[1], r: bioR(18 * v) }, 'bd-body-fat'); });
    return null;
  }
  // 微粒在 w = 0…0.8 里缩小到没有，甘油和脂肪酸在 w = 0.3…0.8 里淡入：两段重叠，拖动 t 时任何时刻都看得见其中一样
  var w = v - 1;
  if (w < 0.8) DIGEST_DROPS.forEach(function (p) { svgEl(gl, 'circle', { cx: cx + p[0], cy: cy + p[1], r: bioR(18 * (1 - w / 0.8)) }, 'bd-body-fat'); });
  if (w <= 0.3) return null;
  var pg = svgEl(parent, 'g', { opacity: bioR(Math.min(1, (w - 0.3) / 0.5)) });
  DIGEST_PARTS.glycerol.forEach(function (p) { svgEl(pg, 'rect', { x: cx + p[0] - 8, y: cy + p[1] - 22, width: 16, height: 44, rx: 6 }, 'bd-body-glycerol'); });
  DIGEST_PARTS.acids.forEach(function (p) {
    var d = 'M ' + (cx + p[0] - 30) + ' ' + (cy + p[1]);
    for (var i = 1; i <= 6; i++) d += ' L ' + (cx + p[0] - 30 + i * 10) + ' ' + (cy + p[1] + (i % 2 ? -7 : 7));
    svgEl(pg, 'path', { d: d, style: 'stroke-width: 9px' }, 'bd-bio-tube-ink');
    svgEl(pg, 'path', { d: d, style: 'stroke-width: 4px' }, 'bd-body-acid');
  });
  return null;
}
var DIGEST_AA = [1, 2, 3, 4];
var DIGEST_DROPS = [[0, 0], [-46, -26], [0, -52], [46, -26], [46, 26], [0, 52], [-46, 26]];
var DIGEST_PARTS = { glycerol: [[-100, 0], [100, 0]], acids: [[-56, -38], [-56, 6], [-56, 48], [56, -48], [56, -6], [56, 38]] };
// 每行的数据：stages 全过程的三个阶段，names 阶段名，steps 两步 [酶或胆汁, 部位, 是不是酶]；at[口腔、胃、小肠] = [进来时, 出去时, 起作用的酶, 画剪刀, 进来时的名称, 出去时的名称]
var DIGEST = (function () {
  var seq = function (n) { var a = []; for (var i = 0; i < n; i++) a.push(i); return a; };
  var singles = function (n) { return seq(n).map(function (i) { return [i]; }); };
  var pairs = [[0, 1], [2, 3], [4, 5], [6, 7]];
  var mouthStarch = [[0, 1, 2, 3], [4, 5], [6, 7]], peptides = [[0, 1, 2], [3, 4, 5], [6, 7]];
  return {
    淀粉: { hex: true, r: 17, pitch: 46, stages: [[seq(8)], pairs, singles(8)], names: ['淀粉', '麦芽糖', '葡萄糖'],
      steps: [['唾液淀粉酶', '口腔', true], ['肠液、胰液', '小肠', true]],
      at: [[[seq(8)], mouthStarch, '唾液淀粉酶', true, '淀粉', '淀粉、麦芽糖'], [mouthStarch, mouthStarch, null, false, '淀粉、麦芽糖'], [mouthStarch, singles(8), '肠液、胰液', true, '淀粉、麦芽糖', '葡萄糖']] },
    蛋白质: { r: 16, pitch: 38, stages: [[seq(8)], peptides, singles(8)], names: ['蛋白质', '多肽', '氨基酸'],
      steps: [['胃蛋白酶', '胃', true], ['肠液、胰液', '小肠', true]],
      at: [[[seq(8)], [seq(8)], null, false, '蛋白质'], [[seq(8)], peptides, '胃蛋白酶', true, '蛋白质', '多肽'], [peptides, singles(8), '肠液、胰液', true, '多肽', '氨基酸']] },
    脂肪: { fat: true, stages: ['drop', 'micro', 'parts'], names: ['脂肪', '脂肪微粒', '甘油、脂肪酸'],
      steps: [['胆汁', '小肠', false], ['肠液、胰液', '小肠', true]],
      at: [['drop', 'drop', null, false, '脂肪'], ['drop', 'drop', null, false, '脂肪'], ['drop', 'parts', '胆汁，肠液、胰液', false, '脂肪', '甘油、脂肪酸']] },
  };
})();

// 小肠的皱襞和绒毛：人教版七下「资料分析」、苏教版七下图 9-15「小肠结构示意图」。三级放大，一级一张图，用 bioZoom 接起来。
// opts = { level（'tube' 一段小肠，前壁剖开看内表面的环形皱襞；'fold' 小肠壁纵切，一条皱襞，表面密布绒毛；'villus' 一根绒毛纵切。默认 'villus'）,
//          t（level 为 'villus' 时有用：写了画营养物质颗粒从肠腔穿过绒毛壁进入毛细血管和毛细淋巴管，每增加 1 走一趟）,
//          clip（半径，画布单位：裁成以 (x, y) 为心的圆，放进 bioZoom 的放大圈；这时 fold 整体上移 150 × scale，让皱襞和顶上的绒毛居中、整根留在圈里）, 以及共用 opts }。
// (x, y)：tube 是管的中心，约 800 × 260；fold 是皱襞底部中点（clip 时是皱襞中部），约 840 × 420；villus 是绒毛的中心，约 460 × 640。
// 结构：tube 有小肠、皱襞；fold 有皱襞、小肠绒毛；villus 有小肠绒毛、上皮细胞、毛细血管、毛细淋巴管。绒毛壁、毛细血管壁都只有一层上皮细胞。
// 另返回 spot（下一级放大的位置：tube 里一条皱襞，fold 里皱襞顶上一根绒毛），villus 还返回 flow = { blood, lymph }（画布坐标折线，给 bioFlow）。
function intestineVillus(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, level = opts.level === 'tube' || opts.level === 'fold' ? opts.level : 'villus';
  var root = svgEl(parent, 'g', {}, 'bd-bio'), host = root;
  if (opts.clip) {
    var id = bioUid('bd-bio-clip');
    svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: x, cy: y, r: opts.clip });
    host = svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
  }
  var oy = opts.clip && level === 'fold' ? 150 : 0;   // 裁成圆时皱襞居中
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + (y + oy * s) + ') scale(' + s + ')' });
  artDefs(root);   // 高亮滤镜
  var P = function (p) { return [x + p[0] * s, y + (p[1] + oy) * s]; };
  var r = level === 'tube' ? villTube(g) : level === 'fold' ? villFold(g, !!opts.clip) : villVillus(g, opts.t);
  var anchors = {};
  for (var k in r.A) anchors[k] = P(r.A[k]);
  var b = r.box, box = opts.clip ? [x - opts.clip, y - opts.clip, x + opts.clip, y + opts.clip] : [P(b)[0], P(b)[1], P([b[2], b[3]])[0], P([b[2], b[3]])[1]];
  var out = bioFinish(root, anchors, bioWith(opts, { elbow: true }), box, x);
  if (r.spot) out.spot = P(r.spot);
  if (r.flow) out.flow = { blood: r.flow.blood.map(P), lymph: r.flow.lymph.map(P) };
  return out;
}

// 一段小肠：左边一截完整的管子，右边剖去前壁，露出后壁的内表面，上面一道道环形皱襞（后半圈，向左弯）。管半径 110，壁厚 16
function villTube(g) {
  var R = 110, ri = 94, ex = 34, xa = -380, xc = -130, xb = 380;
  var tg = svgEl(g, 'g', { 'data-part': '小肠' });
  // 剖开部分：后壁内表面，上下两条剖面（壁的厚度），右端是后半圈管壁的剖面
  svgEl(tg, 'path', { d: 'M ' + xc + ' ' + -ri + ' H ' + xb + ' Q ' + (xb + ex * 0.8) + ' 0 ' + xb + ' ' + ri + ' H ' + xc + ' Z' }, 'bd-body-mucosa');
  svgEl(tg, 'path', { d: 'M ' + xc + ' ' + -R + ' H ' + xb + ' Q ' + (xb + ex * 1.33) + ' 0 ' + xb + ' ' + R + ' H ' + xc + ' V ' + ri + ' H ' + xb + ' Q ' + (xb + ex * 0.8) + ' 0 ' + xb + ' ' + -ri + ' H ' + xc + ' Z' }, 'bd-body-cut');
  var fg = svgEl(g, 'g', { 'data-part': '皱襞' }), folds = '';
  for (var fx = xc + 44; fx < xb - 10; fx += 46) folds += 'M ' + fx + ' ' + -ri + ' Q ' + (fx - 40) + ' 0 ' + fx + ' ' + ri + ' Q ' + (fx - 22) + ' 0 ' + fx + ' ' + -ri + ' Z ';
  svgEl(fg, 'path', { d: folds }, 'bd-body-fold');
  // 完整的一截：外表面，左端管口，右端是前壁的剖口（前半圈，向右弯）
  var cg = svgEl(g, 'g', { 'data-part': '小肠' });
  svgEl(cg, 'path', { d: 'M ' + xa + ' ' + -R + ' H ' + xc + ' Q ' + (xc + ex * 1.33) + ' 0 ' + xc + ' ' + R + ' H ' + xa + ' Z' }, 'bd-body-gut');
  svgEl(cg, 'path', { d: 'M ' + xc + ' ' + -R + ' Q ' + (xc + ex * 1.33) + ' 0 ' + xc + ' ' + R + ' Q ' + (xc + ex * 0.9) + ' 0 ' + xc + ' ' + -R + ' Z' }, 'bd-body-cut');
  svgEl(cg, 'ellipse', { cx: xa, cy: 0, rx: ex, ry: R }, 'bd-body-gut');
  svgEl(cg, 'ellipse', { cx: xa, cy: 0, rx: ex - 7, ry: ri }, 'bd-body-mucosa-ink');
  svgEl(g, 'path', { d: 'M ' + xa + ' ' + -R + ' H ' + xb + ' Q ' + (xb + ex * 1.33) + ' 0 ' + xb + ' ' + R + ' H ' + xa }, 'bd-ink');
  return { A: { 小肠: [-250, -56], '小肠.右': [300, 102], 皱襞: [xc + 90 + 46 * 3, -60], '皱襞.左': [xc + 90, 40] }, box: [xa - ex - 6, -R - 6, xb + ex + 6, R + 6], spot: [xc + 90 + 46 * 2, 0] };
}

// 小肠壁纵切：底下是肌肉层，上面一条皱襞隆起，皱襞和肠壁的内表面都密布指状的绒毛。绒毛垂直于表面，等距排开
function villFold(g, clipped) {
  var top = function (xx) { return -230 * Math.exp(-Math.pow(xx / 120, 4)); }, pts = [];
  for (var xx = -420; xx <= 420; xx += 4) pts.push([xx, top(xx)]);
  var line = bioMeasure(pts), villi = [], tips = [];
  // 从皱襞顶部中线向左每隔 36 排一根，再左右镜像，两边对称；凹处法线收拢，绒毛尖离上一根太近时跳过
  var one = function (p, tx, ty) {
    var nx = ty, ny = -tx, L = 64, w = 11, b0 = [p[0] - tx * w - nx * 6, p[1] - ty * w - ny * 6], b1 = [p[0] + tx * w - nx * 6, p[1] + ty * w - ny * 6];
    var e0 = [b0[0] + nx * (L - w + 6), b0[1] + ny * (L - w + 6)], e1 = [b1[0] + nx * (L - w + 6), b1[1] + ny * (L - w + 6)];
    villi.push('M ' + bioPt(b0) + ' L ' + bioPt(e0) + ' A ' + w + ' ' + w + ' 0 0 1 ' + bioPt(e1) + ' L ' + bioPt(b1) + ' Z');
    tips.push([p[0] + nx * 52, p[1] + ny * 52]);
  };
  var last = null;
  for (var l = line.len / 2; l > 12; l -= 36) {
    var q = bioAt(line, l / line.len), tx = Math.cos(q.angle), ty = Math.sin(q.angle), tip = [q.p[0] + ty * 52, q.p[1] - tx * 52];
    if (last && Math.hypot(tip[0] - last[0], tip[1] - last[1]) < 30) continue;
    last = tip;
    one(q.p, tx, ty);
    if (Math.abs(q.p[0]) > 1) one([-q.p[0], q.p[1]], tx, -ty);
  }
  var body = bioPoly(pts) + ' L 420 110 L -420 110 Z';
  // 先画加粗的墨线层，再压填色，绒毛和肠壁的轮廓连成一体
  var vg = svgEl(g, 'g', { 'data-part': '小肠绒毛' });
  villi.forEach(function (d) { svgEl(vg, 'path', { d: d }, 'bd-body-mucosa-pass'); });
  var fg = svgEl(g, 'g', { 'data-part': '皱襞' });
  svgEl(fg, 'path', { d: body }, 'bd-body-mucosa-pass');
  villi.forEach(function (d) { svgEl(vg, 'path', { d: d }, 'bd-body-mucosa'); });
  svgEl(fg, 'path', { d: body }, 'bd-body-mucosa');
  // 剖面：黏膜下面是黏膜下层（皱襞的芯），最下面是肌肉层
  var inner = pts.map(function (p, i) {
    var a = pts[Math.max(0, i - 1)], c = pts[Math.min(pts.length - 1, i + 1)], dx = c[0] - a[0], dy = c[1] - a[1], n = Math.hypot(dx, dy);
    return [p[0] - dy / n * 26, p[1] + dx / n * 26];
  }).filter(function (p) { return p[0] > -420 && p[0] < 420 && p[1] < 70; });
  svgEl(fg, 'path', { d: bioPoly([[-420, inner[0][1]]].concat(inner, [[420, inner[inner.length - 1][1]], [420, 70], [-420, 70]])) + ' Z' }, 'bd-body-cut-ink');
  svgEl(fg, 'path', { d: 'M -420 70 H 420 V 110 H -420 Z' }, 'bd-body-gut-ink');
  // tips[0] 是顶上中间一根，之后左、右成对；取图左平处靠外的一根和它的镜像（裁成圆时两侧被裁掉，改取顶上紧挨中间的一对）
  var far = tips.length - 6, lf = clipped ? 1 : far % 2 ? far : far - 1;
  return { A: { 皱襞: [-60, -120], '皱襞.右': [60, -120], 小肠绒毛: tips[lf], '小肠绒毛.右': tips[lf + 1] }, box: [-424, -306, 424, 114], spot: tips[0] };
}

// 一根绒毛纵切：外面一层柱状上皮细胞，里面中央是毛细淋巴管（盲端），两侧毛细血管从动脉端（图左，红）上行，绕过顶端，从静脉端（图右，蓝紫）下行
function villVillus(g, t) {
  var out = 'M -94 260 C -94 60 -88 -110 -86 -150 A 86 86 0 0 1 86 -150 C 88 -110 94 60 94 260';
  var vg = svgEl(g, 'g', { 'data-part': '小肠绒毛' });
  svgEl(vg, 'path', { d: out + ' Z' }, 'bd-body-core');
  // 毛细淋巴管：中央一条，上端是盲端，画在毛细血管后面
  var lg = svgEl(g, 'g', { 'data-part': '毛细淋巴管' });
  svgEl(lg, 'path', { d: 'M -15 260 V -170 A 15 15 0 0 1 15 -170 V 260' }, 'bd-body-lymph');
  // 毛细血管：左侧红、右侧蓝紫，几道横支从淋巴管前面跨过，把红、蓝两侧连成网（同教材）。
  // 每道横支是一条三次曲线，在中点（x = 0）分成红、蓝两半；先画全部墨线，再压颜色，横支和两侧血管连成一体
  var cap = svgEl(g, 'g', { 'data-part': '毛细血管' }), ya = 260, yt = -160;
  var red = 'M -50 ' + ya + ' V ' + yt + ' A 50 50 0 0 1 0 ' + (yt - 50), blue = 'M 50 ' + ya + ' V ' + yt + ' A 50 50 0 0 0 0 ' + (yt - 50), ink = red + ' ' + blue;
  for (var ly = 170; ly > -130; ly -= 70) {
    ink += ' M -50 ' + ly + ' C -20 ' + (ly - 6) + ' 20 ' + (ly - 30) + ' 50 ' + (ly - 36);
    red += ' M -50 ' + ly + ' C -35 ' + (ly - 3) + ' -17.5 ' + (ly - 10.5) + ' 0 ' + (ly - 18);
    blue += ' M 0 ' + (ly - 18) + ' C 17.5 ' + (ly - 25.5) + ' 35 ' + (ly - 33) + ' 50 ' + (ly - 36);
  }
  svgEl(cap, 'path', { d: ink, style: 'stroke-width: 13px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(cap, 'path', { d: red, style: 'stroke-width: 7px; stroke-linecap: butt' }, 'bd-hum-artery');
  svgEl(cap, 'path', { d: blue, style: 'stroke-width: 7px; stroke-linecap: butt' }, 'bd-hum-vein');
  // 上皮细胞：沿外缘一圈柱状细胞，每个细胞一个核，都只有一层
  var eg = svgEl(g, 'g', { 'data-part': '上皮细胞' }), band = [], k;
  var outer = [[-94, 260], [-93, 160], [-91, 60], [-89, -40], [-87, -110], [-86, -150]];
  for (k = 1; k < 12; k++) { var a = Math.PI + Math.PI * k / 12; outer.push([86 * Math.cos(a), -150 + 86 * Math.sin(a)]); }
  outer = outer.concat([[86, -150], [87, -110], [89, -40], [91, 60], [93, 160], [94, 260]]);
  var line = bioMeasure(bioSample(outer, false, 6)), cells = '', nuclei = [];
  var at = function (u, off) { var q = bioAt(line, u), nx = -Math.sin(q.angle), ny = Math.cos(q.angle); return [q.p[0] + nx * off, q.p[1] + ny * off]; };
  for (k = 0; k <= 60; k++) band.push(at(k / 60, 0));
  for (k = 60; k >= 0; k--) band.push(at(k / 60, 28));
  svgEl(eg, 'path', { d: bioPoly(band) + ' Z' }, 'bd-body-epi');
  var n = Math.round(line.len / 24);
  for (k = 1; k < n; k++) { var c0 = at(k / n, 0), c1 = at(k / n, 28); cells += 'M ' + bioPt(c0) + ' L ' + bioPt(c1) + ' '; }
  for (k = 0; k < n; k++) nuclei.push(at((k + 0.5) / n, 18));
  svgEl(eg, 'path', { d: cells }, 'bd-body-epi-line');
  nuclei.forEach(function (p) { svgEl(eg, 'circle', { cx: bioR(p[0]), cy: bioR(p[1]), r: 4.5 }, 'bd-body-epi-nucleus'); });
  svgEl(eg, 'path', { d: bioPoly(band) + ' Z' }, 'bd-body-epi-edge');
  svgEl(vg, 'path', { d: out }, 'bd-ink');
  svgEl(g, 'path', { d: 'M -94 260 H 94' }, 'bd-body-epi-edge');   // 绒毛基部的切口
  var flow = { blood: [[230, -60], [94, -60], [50, -60], [50, 260]], lymph: [[-230, 20], [-94, 20], [0, 20], [0, 260]] };
  if (t != null) {
    bioFlow(g, flow.blood, +t, { count: 4, cls: 'bd-hum-glucose', r: 9 });
    bioFlow(g, flow.lymph, +t + 0.5, { count: 4, cls: 'bd-body-fat', r: 9 });
  }
  return { A: { 上皮细胞: [-80, -20], '上皮细胞.右': [80, -20], 毛细血管: [-50, 120], '毛细血管.右': [50, 120], 毛细淋巴管: [-8, 60], '毛细淋巴管.右': [8, 60], 小肠绒毛: [60, -170], '小肠绒毛.左': [-60, -170] },
    box: [-236, -240, 236, 266], flow: flow };
}

// 排卵、受精和胚泡发育：人教版七下图 4-9。正面剖开，图左是一侧的卵巢和输卵管，图右是子宫（剖开看到子宫内膜和子宫腔）。(x, y) 是图的中心，
// scale 1 时约 700 宽、500 高（不含放大圈；放大圈和说明在上方、左方和右下，整图约 1200 × 820）。
// 输卵管是一个 C 形的钩：从子宫角向左上拱起，绕到最左，再向下弯回，伞端张开对着卵巢；卵巢在钩的里面，用一条韧带连着子宫。
// 卵细胞从卵巢排出，进入输卵管；精子在输卵管里与卵细胞结合成受精卵；受精卵一边分裂（2 个、4 个、更多细胞）一边移向子宫，发育成胚泡，附着在子宫内膜上。
// opts = { t（不写时照教材画全程：沿路排出各阶段的细胞；写了只画 t 时刻的一个细胞，0 卵巢排卵 … 0.25 受精 … 0.85 进入子宫 … 0.92 起附着在子宫内膜上）,
//          zoom（true：画放大圈。全程时四个圈：受精、细胞分裂、胚泡形成、胚泡附着，每圈旁写教材的说明；写了 t 时一个圈，看当时的细胞，圈的位置同全程里这一阶段的圈）, 以及共用 opts }。
// 结构：卵巢、输卵管、子宫、子宫内膜。labels 为 true 时卵巢、输卵管在左，子宫、子宫内膜在右（同教材）；写 'left' / 'right' 全放一侧时，有的引线要横穿子宫或输卵管，所以用 true。
// 另返回 path（画布坐标折线：卵巢 → 输卵管 → 子宫内膜，细胞走的路）、stage（写了 t 时：'卵细胞' | '受精卵' | '细胞分裂' | '胚泡' | '胚泡附着'）、cell（写了 t 时细胞的中心）。
function fertilization(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, F = FERT, has = opts.t != null, t = has ? Math.max(0, Math.min(1, +opts.t)) : 0, OX = F.ox;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + (x + OX * s) + ',' + y + ') scale(' + s + ')' });
  artDefs(root);   // 高亮滤镜
  var P = function (p) { return [x + (p[0] + OX) * s, y + p[1] * s]; };
  // 卵巢韧带：卵巢到子宫侧壁的一条细带，画在卵巢和子宫下面
  svgEl(g, 'path', { d: F.ligament, style: 'stroke-width: 16px' }, 'bd-bio-tube-ink');
  svgEl(g, 'path', { d: F.ligament, style: 'stroke-width: 10px' }, 'bd-body-ligament');
  // 卵巢：椭圆，里面几个大小不同的卵泡
  var og = svgEl(g, 'g', { 'data-part': '卵巢' }), O = F.ovary;
  svgEl(og, 'ellipse', { cx: O[0], cy: O[1], rx: O[2], ry: O[3], transform: 'rotate(-6 ' + O[0] + ' ' + O[1] + ')' }, 'bd-body-ovary');
  F.follicles.forEach(function (f) { svgEl(og, 'circle', { cx: f[0], cy: f[1], r: f[2] }, 'bd-body-follicle'); });
  // 输卵管：先画墨线，再压管壁色和管腔；伞端最后画
  var tg = svgEl(g, 'g', { 'data-part': '输卵管' }), td = bioCurve(F.tube, false);
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 40px' }, 'bd-bio-tube-ink');
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 34px' }, 'bd-body-oviduct');
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 12px' }, 'bd-body-oviduct-lumen');
  bodyFimbria(tg, F.tube[F.tube.length - 1], F.mouth, 17, 1, 12);
  // 子宫：肌肉壁，里面倒三角形的子宫腔，腔外一层子宫内膜；下面是子宫颈和颈管
  var ug = svgEl(g, 'g', { 'data-part': '子宫' });
  svgEl(ug, 'path', { d: F.uterus }, 'bd-body-uterus');
  svgEl(ug, 'path', { d: 'M 244 116 V 256 M 256 116 V 256' }, 'bd-body-epi-edge');
  svgEl(ug, 'rect', { x: 245, y: 116, width: 10, height: 139 }, 'bd-body-cavity');
  var eg = svgEl(g, 'g', { 'data-part': '子宫内膜' });
  svgEl(eg, 'path', { d: F.endo }, 'bd-body-endo');
  svgEl(eg, 'path', { d: F.cavity }, 'bd-body-cavity-ink');
  // 输卵管穿过子宫壁、在子宫角通进子宫腔：管腔两边的墨线停在腔边，管腔色伸进腔里，盖住内膜和腔的轮廓，开出口子
  var pg = svgEl(g, 'g', { 'data-part': '子宫' });
  svgEl(pg, 'path', { d: F.passage, style: 'stroke-width: 16px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(pg, 'path', { d: F.passageIn, style: 'stroke-width: 12px; stroke-linecap: butt' }, 'bd-body-oviduct-lumen');
  // 细胞走的路和各阶段的位置
  var pts = bioSample(F.path, false, 6), line = bioMeasure(pts);
  var keyU = F.keys.map(function (i) { return line.cum[i * 6] / line.len; }), keyT = [0, 0.12, 0.25, 0.85, 0.92, 1];
  var posAt = function (tt) {
    for (var i = 1; i < keyT.length; i++) if (tt <= keyT[i]) return bioAt(line, keyU[i - 1] + (keyU[i] - keyU[i - 1]) * (tt - keyT[i - 1]) / (keyT[i] - keyT[i - 1])).p;
    return pts[pts.length - 1];
  };
  var stageAt = function (tt) { return tt < 0.25 ? 'egg' : tt < 0.32 ? 'zygote' : tt < 0.45 ? '2' : tt < 0.58 ? '4' : tt < 0.72 ? 'morula' : tt < 0.92 ? 'blast' : 'implant'; };
  var cg = svgEl(g, 'g', {}), zooms = [], cell = null;
  if (has) {
    cell = posAt(t);
    fertCell(cg, cell, 13, stageAt(t));
    if (opts.zoom) {   // 圈放在全程里这一阶段的圈的位置；卵细胞还没进输卵管时放在卵巢左下
      var st = stageAt(t), slot = st === 'egg' ? (t < 0.12 ? F.eggSlot : F.zooms[0][1]) : st === 'zygote' ? F.zooms[0][1] : st === 'blast' ? F.zooms[2][1] : st === 'implant' || t >= 0.85 ? F.zooms[3][1] : F.zooms[1][1];
      zooms.push([cell, slot, st, null]);
    }
  } else {
    // 箭头标出受精卵移向子宫的方向；精子只画在放大圈里（同教材）
    [0.33, 0.58, 0.7].forEach(function (tt) { var a = bioAt(line, keyU[2] + (keyU[3] - keyU[2]) * (tt - 0.25) / 0.6), r = a.angle; svgEl(cg, 'path', { d: 'M ' + bioPt([a.p[0] + 7 * Math.cos(r), a.p[1] + 7 * Math.sin(r)]) + ' L ' + bioPt([a.p[0] - 5 * Math.cos(r) - 6 * Math.sin(r), a.p[1] - 5 * Math.sin(r) + 6 * Math.cos(r)]) + ' L ' + bioPt([a.p[0] - 5 * Math.cos(r) + 6 * Math.sin(r), a.p[1] - 5 * Math.sin(r) - 6 * Math.cos(r)]) + ' Z' }, 'bd-body-step-head'); });
    F.stages.forEach(function (st) { fertCell(cg, posAt(st[0]), 13, st[1]); });
    if (opts.zoom) F.zooms.forEach(function (z) { zooms.push([posAt(z[0]), z[1], z[2], z[3]]); });
  }
  // 放大圈：画在原图上面，圈里是放大的细胞，说明写在圈外（一行或两行）
  zooms.forEach(function (z) {
    var zr = 82, zm = bioZoom(g, [z[0][0], z[0][1], 22], [z[1][0], z[1][1], zr]), id = bioUid('bd-bio-clip');
    svgEl(svgEl(g, 'clipPath', { id: id }), 'circle', { cx: z[1][0], cy: z[1][1], r: zm.inner });
    var inner = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
    if (z[2] === 'implant') svgEl(inner, 'path', { d: 'M ' + (z[1][0] - zr) + ' ' + (z[1][1] + 18) + ' Q ' + z[1][0] + ' ' + (z[1][1] + 6) + ' ' + (z[1][0] + zr) + ' ' + (z[1][1] + 18) + ' V ' + (z[1][1] + zr) + ' H ' + (z[1][0] - zr) + ' Z' }, 'bd-body-endo');
    if (z[2] === 'zygote') fertSperms(inner, z[1], 50, 1);
    fertCell(inner, z[2] === 'implant' ? [z[1][0], z[1][1] - 6] : z[1], 50, z[2]);
    if (z[2] === 'zygote') fertSpermIn(inner, z[1], 50);
    if (z[3]) z[3][0].forEach(function (txt, i) { svgEl(g, 'text', { x: z[3][1], y: z[3][2] + 34 * i, 'text-anchor': 'middle' }, 'bd-label bd-callout-note', txt); });
  });
  if (!has && opts.zoom) svgEl(g, 'text', { x: F.eggNote[0], y: F.eggNote[1], 'text-anchor': 'middle' }, 'bd-label bd-callout-note', '卵巢排出卵细胞');
  var anchors = {};
  for (var k in F.anchors) anchors[k] = P(F.anchors[k]);
  var sides = { 卵巢: 'left', 输卵管: 'left', 子宫: 'right', 子宫内膜: 'right' }, b = F.box;
  var out = bioFinish(root, anchors, bioWith(opts, { elbow: true, sides: sides }), P(b).concat(P([b[2], b[3]])), x);
  out.path = pts.map(P);
  if (has) { out.cell = P(cell); out.stage = { egg: '卵细胞', zygote: '受精卵', 2: '细胞分裂', 4: '细胞分裂', morula: '细胞分裂', blast: '胚泡', implant: '胚泡附着' }[stageAt(t)]; }
  return out;
}

// 输卵管伞端：管口张开成喇叭状，口沿一圈细而长短交错的流苏，开口朝着卵巢。受精图、女性生殖系统图共用。
// e 管的中线终点，deg 开口朝向（度，画布坐标，0 朝右、90 朝下），hw 管壁色的半宽，k 大小（受精图 1），lumen 管腔色的线宽（不写不画管腔）
function bodyFimbria(gp, e, deg, hw, k, lumen) {
  var a = deg * Math.PI / 180, ax = [Math.cos(a), Math.sin(a)], nv = [-Math.sin(a), Math.cos(a)];
  var pt = function (u, v) { return [e[0] + ax[0] * u + nv[0] * v, e[1] + ax[1] * u + nv[1] * v]; };
  var L = 36 * k, mw = 40 * k, hs = hw + 1.5, fw = Math.max(2, 3 * k), fr = '', n = FERT_FRINGE.length;
  FERT_FRINGE.forEach(function (len, i) {   // 流苏从口沿伸出，朝向从口沿一端（偏 −70°）到另一端（偏 +45°）扇形散开
    var u = i / (n - 1), v = -mw * 0.9 + 1.8 * mw * u, off = (-70 + 115 * u) * Math.PI / 180;
    var d = [Math.cos(a + off), Math.sin(a + off)], b0 = pt(L - 4 * k, v), e1 = [b0[0] + d[0] * len * k, b0[1] + d[1] * len * k];
    var bend = (i % 2 ? 3 : -3) * k, c = [(b0[0] + e1[0]) / 2 - d[1] * bend, (b0[1] + e1[1]) / 2 + d[0] * bend];
    fr += 'M ' + bioPt(b0) + ' Q ' + bioPt(c) + ' ' + bioPt(e1) + ' ';
  });
  svgEl(gp, 'path', { d: fr, style: 'stroke-width: ' + (fw + 3) + 'px' }, 'bd-bio-tube-ink');
  svgEl(gp, 'path', { d: fr, style: 'stroke-width: ' + fw + 'px' }, 'bd-body-oviduct');
  var s0 = pt(-6 * k, -hs), s1 = pt(L * 0.55, -hs), r0 = pt(L, -mw), r1 = pt(L, mw), t1 = pt(L * 0.55, hs), t0 = pt(-6 * k, hs);
  svgEl(gp, 'path', { d: 'M ' + bioPt(s0) + ' Q ' + bioPt(s1) + ' ' + bioPt(r0) + ' L ' + bioPt(r1) + ' Q ' + bioPt(t1) + ' ' + bioPt(t0) + ' Z' }, 'bd-body-oviduct-fill');
  svgEl(gp, 'path', { d: 'M ' + bioPt(s0) + ' Q ' + bioPt(s1) + ' ' + bioPt(r0) + ' M ' + bioPt(r1) + ' Q ' + bioPt(t1) + ' ' + bioPt(t0) }, 'bd-ink');
  var m = pt(L, 0);
  if (lumen) svgEl(gp, 'path', { d: 'M ' + bioPt(pt(-8 * k, 0)) + ' L ' + bioPt(m), style: 'stroke-width: ' + lumen + 'px; stroke-linecap: butt' }, 'bd-body-oviduct-lumen');
  svgEl(gp, 'ellipse', { cx: bioR(m[0]), cy: bioR(m[1]), rx: bioR(4 * k + 1), ry: bioR(mw - 2), transform: 'rotate(' + bioR(deg) + ' ' + bioR(m[0]) + ' ' + bioR(m[1]) + ')' }, 'bd-body-cavity-ink');
}
// 伞端流苏的长度（k = 1 时），长短交错
var FERT_FRINGE = [16, 30, 20, 38, 26, 42, 28, 34, 20, 24, 12];

// 一个细胞（或细胞团）：c 中心，R 半径（原图上 13，放大圈里 50）。stage：egg 卵细胞，zygote 受精卵，'2' '4' 分裂成 2、4 个细胞，morula 更多细胞，blast 胚泡，implant 附着的胚泡。
// 原图上和放大圈里画法一样：分裂期是外面一层膜里的一团小圆细胞，只是原图上的细胞小，不画细胞核
function fertCell(g, c, R, stage) {
  var big = R > 20, cx = c[0], cy = c[1];
  var cellAt = function (dx, dy, r, cls) {
    svgEl(g, 'circle', { cx: bioR(cx + dx), cy: bioR(cy + dy), r: bioR(r) }, cls || (big ? 'bd-body-egg' : 'bd-body-egg-sm'));
    if (big) svgEl(g, 'circle', { cx: bioR(cx + dx), cy: bioR(cy + dy), r: bioR(r * 0.28) }, 'bd-body-egg-nucleus');
  };
  if (stage === 'egg' || stage === 'zygote') { cellAt(0, 0, R); if (!big) svgEl(g, 'circle', { cx: bioR(cx), cy: bioR(cy), r: 3.5 }, 'bd-body-egg-nucleus'); return; }
  if (stage === 'blast' || stage === 'implant') {
    svgEl(g, 'circle', { cx: bioR(cx), cy: bioR(cy), r: R }, big ? 'bd-body-blasto' : 'bd-body-egg-sm');
    if (!big) { svgEl(g, 'circle', { cx: bioR(cx), cy: bioR(cy), r: R * 0.55 }, 'bd-body-blasto-sm'); return; }
    for (var i = 0; i < 18; i++) { var a = Math.PI * 2 * i / 18; svgEl(g, 'circle', { cx: bioR(cx + Math.cos(a) * R * 0.86), cy: bioR(cy + Math.sin(a) * R * 0.86), r: bioR(R * 0.15) }, 'bd-body-egg'); }
    [[-0.2, -0.45], [0.2, -0.45], [0, -0.3], [-0.36, -0.27], [0.36, -0.27]].forEach(function (p) { svgEl(g, 'circle', { cx: bioR(cx + p[0] * R), cy: bioR(cy + p[1] * R), r: bioR(R * 0.18) }, 'bd-body-egg'); });
    return;
  }
  svgEl(g, 'circle', { cx: bioR(cx), cy: bioR(cy), r: R }, big ? 'bd-body-zona' : 'bd-body-zona-sm');
  var L = stage === '2' ? [[-0.47, 0, 0.47], [0.47, 0, 0.47]] : stage === '4' ? [[-0.44, -0.44, 0.42], [0.44, -0.44, 0.42], [-0.44, 0.44, 0.42], [0.44, 0.44, 0.42]] : [[0, 0, 0.3]].concat([0, 1, 2, 3, 4, 5].map(function (i) { var a = Math.PI / 3 * i; return [Math.cos(a) * 0.6, Math.sin(a) * 0.6, 0.3]; }));
  L.forEach(function (p) { cellAt(p[0] * R, p[1] * R, p[2] * R, big ? null : 'bd-body-egg-xs'); });
}

// 精子：围着卵细胞，头朝着卵；k 是大小（放大圈里 1）
function fertSperms(g, c, R, k) {
  var angs = [205, 245, 290, 150, 115, 335];
  angs.forEach(function (deg, i) {
    var a = deg * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), hd = R + 9 * k, h = [c[0] + ca * hd, c[1] + sa * hd];
    var tail = 'M ' + bioPt([h[0] + ca * 7 * k, h[1] + sa * 7 * k]);
    for (var j = 1; j <= 4; j++) { var r = (7 + 10 * j) * k, w = (j % 2 ? 5 : -5) * k; tail += ' Q ' + bioPt([h[0] + ca * (r - 5 * k) - sa * w, h[1] + sa * (r - 5 * k) + ca * w]) + ' ' + bioPt([h[0] + ca * r, h[1] + sa * r]); }
    svgEl(g, 'path', { d: tail, style: 'stroke-width: ' + (k < 1 ? 1.5 : 2) + 'px' }, 'bd-body-sperm-tail');
    svgEl(g, 'ellipse', { cx: bioR(h[0]), cy: bioR(h[1]), rx: bioR(7 * k), ry: bioR(4.5 * k), transform: 'rotate(' + bioR(deg) + ' ' + bioR(h[0]) + ' ' + bioR(h[1]) + ')' }, 'bd-body-sperm');
  });
}
// 已经进入卵细胞的那个精子的头，画在卵细胞上面
function fertSpermIn(g, c, R) {
  svgEl(g, 'ellipse', { cx: bioR(c[0] + R * 0.5), cy: bioR(c[1] + R * 0.36), rx: 7, ry: 4.5, transform: 'rotate(30 ' + bioR(c[0] + R * 0.5) + ' ' + bioR(c[1] + R * 0.36) + ')' }, 'bd-body-sperm');
}

// 受精图的几何（子宫中线 x = 250；整图向左平移 ox，让图的中心落在 (x, y)）。
// 关键点在人教图 4-9 上量（图上子宫宽约 470 像素，换成画布 300，比例 0.64；以子宫左上角、输卵管进子宫处对齐）：
//   输卵管进子宫 (112, −118)，钩的最高点 (−117, −196)，最左点 (−246, −118)，伞端管口 (−188, −2)；
//   输卵管水平跨度约 360，是子宫宽度的 1.2 倍；卵巢在钩里，中心 (−36, 36)，约 170 × 104，左端挨着伞端的流苏，右端由韧带连到子宫侧壁。
var FERT = (function () {
  var tube = [[112, -118], [60, -132], [23, -142], [-53, -175], [-117, -196], [-181, -190], [-225, -163], [-246, -118], [-240, -73], [-226, -36], [-210, -14], [-188, -2]];
  var N = tube.length, fertAt = 8;   // 受精在 tube[8]：钩左侧下行的一段（靠近伞端）
  return {
    ox: -71,
    tube: tube, mouth: 28,
    ovary: [-36, 36, 84, 52], follicles: [[-66, 28, 15], [-10, 48, 19], [10, 16, 10], [-46, 60, 8]],
    ligament: 'M 32 26 Q 70 4 112 -46',
    uterus: 'M 100 -118 C 100 -192 400 -192 400 -118 C 400 -40 352 60 310 146 L 300 240 Q 298 256 282 256 L 218 256 Q 202 256 200 240 L 190 146 C 148 60 100 -40 100 -118 Z',
    endo: 'M 150 -114 Q 250 -142 350 -114 Q 322 0 264 142 L 236 142 Q 178 0 150 -114 Z',
    cavity: 'M 174 -102 Q 250 -122 326 -102 Q 300 -8 254 118 L 246 118 Q 200 -8 174 -102 Z',
    passage: 'M 98 -119 Q 136 -114 176 -102', passageIn: 'M 98 -119 Q 138 -113.5 184 -99.5',
    // 细胞走的路：卵巢左端 → 伞端口沿 → 管口 → 输卵管（倒着走）→ 子宫腔 → 子宫内膜上（腔的右壁）
    path: [[-118, 34], [-156, 15], [-188, -2]].concat(tube.slice(0, -1).reverse(), [[176, -100], [232, -54], [286, -18], [303, -8]]),
    // path 的序号：0 排卵，1 进伞端，受精处，N + 2 进子宫腔，N + 4 开始附着，N + 5 终点
    keys: [0, 1, 3 + (N - 2 - fertAt), N + 2, N + 4, N + 5],
    stages: [[0.1, 'egg'], [0.27, 'zygote'], [0.4, '2'], [0.52, '4'], [0.64, 'morula'], [0.76, 'blast'], [0.97, 'implant']],
    // 放大圈 [t, 圈心, 阶段, [说明的行, 说明 x, 第一行 y]]：受精在钩的左边，细胞分裂、胚泡形成在钩的上方，胚泡附着在子宫右下（同教材，连接线不经过别的结构）
    zooms: [[0.27, [-420, -190], 'zygote', [['精子进入卵', '细胞，受精'], -420, -330]], [0.52, [-200, -370], '4', [['细胞分裂'], -200, -474]],
      [0.76, [130, -370], 'blast', [['胚泡形成'], 130, -474]], [0.97, [540, 70], 'implant', [['胚泡附着在', '子宫内膜上'], 540, 194]]],
    eggSlot: [-300, 230], eggNote: [-200, 118],
    anchors: { 卵巢: [-40, 76], '卵巢.右': [20, 62], 输卵管: [-224, -30], '输卵管.右': [-117, -196], 子宫: [392, -110], '子宫.左': [118, -60], 子宫内膜: [328, -60], '子宫内膜.左': [172, -60] },
    box: [-270, -220, 412, 262],
  };
})();

// 男性、女性生殖系统：人教版七下图 4-5（男性，正面）、图 4-7（女性，正面）。躯干下部正面，器官画在身体轮廓里。(x, y) 是躯干的中心，scale 1 时约 600 宽、680 高。
// opts = { sex（'male' 默认 | 'female'）, notes（true：名称下面写功能，照教材括号里的话，如睾丸「产生精子，分泌雄性激素」）, 以及共用 opts }。
// 男性结构：膀胱、精囊腺、前列腺、输精管、尿道、阴茎、附睾、阴囊、睾丸。输精管从附睾下端向上，从输尿管前面跨过到膀胱后面，在前列腺处通入尿道；阴囊剖开，看得到里面的睾丸和附睾。
// 女性结构：卵巢、输卵管、子宫、阴道。子宫剖开，看得到倒三角形的子宫腔；两侧输卵管的伞端罩在卵巢旁边。
// labels 为 true 时：男性的膀胱、精囊腺、前列腺、输精管在右，其余在左；女性全在右（同教材）。
function reproductiveSystem(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, male = opts.sex !== 'female', R = REPRO;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, male ? 'repro-male' : 'repro-female', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  var tube = function (gp, d, w, cls) {
    svgEl(gp, 'path', { d: d, style: 'stroke-width: ' + (w + 6) + 'px' }, 'bd-bio-tube-ink');
    svgEl(gp, 'path', { d: d, style: 'stroke-width: ' + w + 'px' }, cls);
  };
  var part = function (n) { return svgEl(g, 'g', { 'data-part': n }); };
  if (male) {
    // 输尿管（泌尿系统，只画进膀胱的一段）、精囊腺、输精管画在膀胱后面。输精管从阴囊上缘沿膀胱外侧上行，在膀胱顶上方从输尿管前面跨过，
    // 再到膀胱后面下行，从膀胱下缘露出来，经过精囊腺旁边通进前列腺
    tube(g, R.ureter, 8, 'bd-hum-ureter');
    var sg = part('精囊腺');
    R.vesicle.forEach(function (d) { svgEl(sg, 'path', { d: d }, 'bd-body-vesicle'); });
    tube(part('输精管'), R.vas, 8, 'bd-body-vas');
    svgEl(part('膀胱'), 'path', { d: R.bladder }, 'bd-hum-bladder');
    svgEl(part('阴囊'), 'path', { d: R.scrotum }, 'bd-body-scrotum');
    // 阴囊剖开：附睾是贴在睾丸外上缘的逗号形，上端粗、下端细，内缘压在睾丸下面；输精管从附睾下端发出，沿外侧上行出阴囊（这一段画在阴囊前面）
    var eg = part('附睾'), tg = part('睾丸'), vs = part('输精管'), epi = reproEpididymis();
    [-1, 1].forEach(function (side) {
      var m = 'scale(' + side + ',1)';
      svgEl(eg, 'path', { d: epi.d, transform: m }, 'bd-body-epididymis');
      svgEl(tg, 'ellipse', { cx: 52 * side, cy: 198, rx: 25, ry: 42 }, 'bd-body-testis');
      // 上端平切，停在阴囊上缘的墨线上，接上画在阴囊后面的那一段
      var low = 'M ' + bioPt(epi.tail) + ' C 78 238 92 228 92 208 V 141', lg = svgEl(vs, 'g', { transform: m });
      svgEl(lg, 'path', { d: low, style: 'stroke-width: 14px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
      svgEl(lg, 'path', { d: low, style: 'stroke-width: 8px; stroke-linecap: butt' }, 'bd-body-vas');
    });
    svgEl(part('阴茎'), 'path', { d: R.penis }, 'bd-body-penis');
    svgEl(part('前列腺'), 'path', { d: R.prostate }, 'bd-body-prostate');   // 盖住阴茎根部
    tube(part('尿道'), 'M 0 -66 V 246', 4, 'bd-hum-ureter');
    A['膀胱'] = [44, -190]; A['膀胱.左'] = [-44, -190];
    A['精囊腺'] = [84, -88]; A['精囊腺.左'] = [-84, -88];
    A['前列腺'] = [22, -48]; A['前列腺.左'] = [-22, -48];
    A['输精管'] = [99, 20]; A['输精管.左'] = [-99, 20];
    A['尿道'] = [0, 120]; A['尿道.右'] = [0, 120];
    A['阴茎'] = [-22, 40]; A['阴茎.右'] = [22, 40];
    A['附睾'] = [-epi.mid[0], epi.mid[1]]; A['附睾.右'] = epi.mid;
    A['睾丸'] = [-52, 214]; A['睾丸.右'] = [52, 214];
    A['阴囊'] = [-44, 254]; A['阴囊.右'] = [44, 254];
  } else {
    var ovg = part('卵巢'), otg = part('输卵管');
    [-1, 1].forEach(function (side) {
      var m = 'scale(' + side + ',1)';
      svgEl(ovg, 'ellipse', { cx: side * 160, cy: -86, rx: 30, ry: 17, transform: 'rotate(' + side * 14 + ' ' + side * 160 + ' -86)' }, 'bd-body-ovary');
      var og = svgEl(otg, 'g', { transform: m });
      svgEl(og, 'path', { d: R.oviduct, style: 'stroke-width: 18px' }, 'bd-bio-tube-ink');
      svgEl(og, 'path', { d: R.oviduct, style: 'stroke-width: 12px' }, 'bd-body-oviduct');
      bodyFimbria(og, [208, -88], 120, 6, 0.45);   // 开口顺着管端的切线，朝卵巢
    });
    svgEl(part('阴道'), 'path', { d: R.vagina }, 'bd-body-vagina');
    var ug = part('子宫');
    svgEl(ug, 'path', { d: R.uterus }, 'bd-body-uterus');
    svgEl(ug, 'path', { d: R.cavity }, 'bd-body-endo');
    svgEl(ug, 'path', { d: 'M 0 -2 V 26' }, 'bd-body-epi-edge');
    A['输卵管'] = [104, -114]; A['输卵管.左'] = [-104, -114];
    A['卵巢'] = [166, -84]; A['卵巢.左'] = [-166, -84];
    A['子宫'] = [30, -64]; A['子宫.左'] = [-30, -64];
    A['阴道'] = [14, 100]; A['阴道.左'] = [-14, 100];
  }
  look.front();
  var anchors = {};
  for (k in A) anchors[k] = [x + A[k][0] * s, y + A[k][1] * s];
  var sides = male ? { 膀胱: 'right', 精囊腺: 'right', 前列腺: 'right', 输精管: 'right', 尿道: 'left', 阴茎: 'left', 附睾: 'left', 阴囊: 'left', 睾丸: 'left' }
    : { 卵巢: 'right', 输卵管: 'right', 子宫: 'right', 阴道: 'right' };
  var notes = opts.notes ? REPRO_NOTES : null;
  return bioFinish(root, anchors, bioWith(opts, { elbow: true, sides: sides, notes: notes, pitch: notes ? 96 : 56 }), [x - 300 * s, y - 340 * s, x + 300 * s, y + 340 * s], x);
}
// 教材图 4-5、图 4-7 名称后括号里的功能
var REPRO_NOTES = { 精囊腺: '分泌黏液', 前列腺: '分泌黏液', 输精管: '输送精子', 尿道: '排出精液和尿液', 附睾: '贮存和输送精子', 阴囊: '保护睾丸和附睾', 睾丸: '产生精子，分泌雄性激素',
  输卵管: '输送卵细胞', 卵巢: '产生卵细胞，分泌雌性激素', 子宫: '胚胎发育的场所', 阴道: '精子进入和胎儿产出的通道' };
// 生殖系统的几何（原点是躯干中心，比例照教材图 4-5、图 4-7）
var REPRO = (function () {
  return {
    ureter: 'M -78 -334 C -80 -290 -72 -248 -60 -212 M 78 -334 C 80 -290 72 -248 60 -212',
    // 输精管（阴囊以上）：外侧上行 → 膀胱顶外上方的弧，在 (±76, −268) 从输尿管前面跨过 → 膀胱后面下行 → 膀胱下缘露出，经精囊腺旁通进前列腺
    vas: 'M -92 170 V 126 C -94 60 -98 0 -100 -60 C -102 -120 -112 -200 -106 -240 C -102 -268 -82 -276 -66 -264 C -52 -252 -44 -220 -44 -180 C -44 -140 -66 -126 -64 -104 C -62 -84 -44 -70 -22 -62' +
      ' M 92 170 V 126 C 94 60 98 0 100 -60 C 102 -120 112 -200 106 -240 C 102 -268 82 -276 66 -264 C 52 -252 44 -220 44 -180 C 44 -140 66 -126 64 -104 C 62 -84 44 -70 22 -62',
    vesicle: ['M -28 -84 C -48 -110 -96 -108 -96 -88 C -96 -72 -64 -66 -28 -76 Z', 'M 28 -84 C 48 -110 96 -108 96 -88 C 96 -72 64 -66 28 -76 Z'],
    // 膀胱：上缘较平，下部收窄成颈接前列腺；宽 180、高 150（教材图 4-5 宽约是高的 1.1–1.2 倍）
    bladder: 'M -22 -76 C -60 -84 -90 -112 -90 -160 C -90 -206 -56 -226 0 -226 C 56 -226 90 -206 90 -160 C 90 -112 60 -84 22 -76 Z',
    prostate: 'M 0 -78 C 24 -78 36 -62 34 -46 C 32 -30 18 -22 0 -22 C -18 -22 -32 -30 -34 -46 C -36 -62 -24 -78 0 -78 Z',
    scrotum: 'M -60 134 C -108 146 -114 232 -90 258 C -68 278 -28 270 0 254 C 28 270 68 278 90 258 C 114 232 108 146 60 134 C 38 126 -38 126 -60 134 Z',
    penis: 'M -31 -44 C -34 40 -34 150 -34 214 C -34 244 -18 256 0 256 C 18 256 34 244 34 214 C 34 150 34 40 31 -44 Z',
    uterus: 'M -50 -104 C -50 -128 50 -128 50 -104 C 50 -62 26 -22 22 12 Q 20 28 0 28 Q -20 28 -22 12 C -26 -22 -50 -62 -50 -104 Z',
    cavity: 'M -32 -100 Q 0 -108 32 -100 Q 16 -46 4 -2 L -4 -2 Q -16 -46 -32 -100 Z',
    vagina: 'M -24 16 C -26 60 -28 110 -26 144 Q -24 160 -10 160 H 10 Q 24 160 26 144 C 28 110 26 60 24 16 Z',
    // 输卵管：从子宫角向外，在卵巢外上方弯下来，管端朝左下（切线 120°），伞端张开罩向卵巢
    oviduct: 'M 44 -108 C 80 -114 120 -122 160 -122 C 192 -122 222 -112 208 -88',
  };
})();
// 图右一侧的附睾：沿睾丸椭圆（中心 (52, 198)，半轴 25 × 42）外上缘从 θ = −115° 到 55° 的一条带，外缘宽度从上端 16.5 收到下端 3.5，内缘伸进睾丸 2，
// 上端补半圆。返回 { d, tail（下端，接输精管）, mid（带中间一点，放名称的引线） }
function reproEpididymis() {
  var outer = [], inner = [], n = 40, t0 = -115 * Math.PI / 180, t1 = 55 * Math.PI / 180, mid = null;
  var at = function (th) { return [52 + 25 * Math.cos(th), 198 + 42 * Math.sin(th)]; };
  var nrm = function (th) { var a = Math.cos(th) / 25, b = Math.sin(th) / 42, l = Math.hypot(a, b); return [a / l, b / l]; };
  for (var i = 0; i <= n; i++) {
    var u = i / n, th = t0 + (t1 - t0) * u, p = at(th), q = nrm(th), w = 3.5 + 13 * Math.pow(1 - u, 1.6);
    outer.push([p[0] + q[0] * w, p[1] + q[1] * w]); inner.push([p[0] - q[0] * 2, p[1] - q[1] * 2]);
    if (i === Math.round(n * 0.44)) mid = [bioR(p[0] + q[0] * w / 2), bioR(p[1] + q[1] * w / 2)];
  }
  var p0 = at(t0), q0 = nrm(t0), w0 = 16.5, c = [p0[0] + q0[0] * (w0 - 2) / 2, p0[1] + q0[1] * (w0 - 2) / 2], r = (w0 + 2) / 2, tg = [q0[1], -q0[0]], cap = [];
  for (var k = 1; k < 12; k++) { var f = Math.PI * k / 12; cap.push([c[0] + r * (Math.cos(f) * q0[0] + Math.sin(f) * tg[0]), c[1] + r * (Math.cos(f) * q0[1] + Math.sin(f) * tg[1])]); }
  var last = outer.length - 1, tail = [(outer[last][0] + inner[last][0]) / 2, (outer[last][1] + inner[last][1]) / 2];
  return { d: bioPoly(outer.concat(inner.reverse(), cap.reverse())) + ' Z', tail: tail, mid: mid };
}
