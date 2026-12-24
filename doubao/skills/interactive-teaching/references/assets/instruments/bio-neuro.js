// @requires instruments/biology.js
/* 器材 · 生物 · 神经与激素调节：eyeMyopia（近视成像与矫正），nervousSystem（神经系统的组成），brain（脑的纵剖面、大脑皮层功能区），
 * endocrineGlands（人体主要的内分泌腺）。依赖 biology.js 的 bioFinish、plantFinish、bioCurve 等，接口同 cell、heart（见 biology.js 开头）：
 *   scale、highlight、hidden、labels（true / 'left' / 'right' / 名称数组），每个结构一个 data-part 组，返回 { parts, box, ... }。 */

// 脑：苏教版七下图 12-9（脑的纵剖面）、图 12-10（大脑皮层的主要功能区域），人教版七下图 4-53。额叶在左。(x, y) 是大脑中部，scale 1 时约 600 宽、540 高（大脑顶到脑干下端）。
// opts = { view（'section' 正中纵剖面，默认 / 'cortex' 大脑外侧面和功能区）, 以及共用 opts }。
// section 的结构：大脑、小脑、脑干。大脑的剖面里画出胼胝体和间脑，不单列。
// cortex 的结构：大脑、小脑、脑干，大脑皮层上的运动中枢、感觉中枢、语言中枢、听觉中枢、视觉中枢（用字同苏教图 12-10，感觉中枢该图涂色未标名）。
// labels 为 true 时 section 的名称全在右侧（同图 12-9）；cortex 的大脑、运动中枢、听觉中枢在左，其余在右。
// labels 'left' / 'right' 时只把引线不横穿别的结构的名称放到那一侧，其余照 true：section 的小脑总在右；cortex 的运动中枢、听觉中枢总在左，感觉、语言、视觉中枢和小脑总在右。
// 另返回 activity（cortex：{ 中枢名: 苏教图 12-10 配的活动 }，点功能区时页面用它显示「打篮球」这类说明）。
function brain(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, view = opts.view === 'cortex' ? 'cortex' : 'section';
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, 'brain-' + view, x, y, { scale: s });
  var box = [x - 292 * s, y - 212 * s, x + 300 * s, y + 322 * s];
  var o = view === 'section' ? neuroSides(opts, { 大脑: 'right', 小脑: 'right', 脑干: 'right' }, { left: ['大脑', '脑干'], right: ['大脑', '小脑', '脑干'] }) :
    neuroSides(opts, { 大脑: 'left', 运动中枢: 'left', 听觉中枢: 'left', 感觉中枢: 'right', 语言中枢: 'right', 视觉中枢: 'right', 小脑: 'right', 脑干: 'right' },
      { left: ['大脑', '运动中枢', '听觉中枢', '脑干'], right: ['大脑', '感觉中枢', '语言中枢', '视觉中枢', '小脑', '脑干'] });
  var out = bioFinish(root, look.anchors, o, box, x + 40 * s);
  if (view === 'cortex') out.activity = { 运动中枢: '打篮球', 语言中枢: '诗朗诵', 听觉中枢: '听电话', 视觉中枢: '看乐谱' };
  return out;
}

// 近视成像与矫正：苏教版七下图 12-18、人教版七下图 4-50，成像照图 4-48。眼球画成简化的水平切面，角膜朝左，光从左边平行射来。
// (x, y) 是正常眼球的中心，scale 1 时眼球直径 300，连同左边的光线约 630 宽；三种状态上下排时行距约 340（同苏教图 12-18）。
// opts = { state（'normal' 正常眼，默认 / 'myopia' 近视眼 / 'corrected' 近视眼配戴凹透镜）,
//          cause（'axial' 眼球前后径过长，默认，同苏教图：眼球向后拉长，虚线是正常眼球的后壁 / 'lens' 晶状体曲度过大：晶状体变厚，眼球大小不变）,
//          image（true 时左边画一个直立的物体，画它上端射来的两条光线，在会聚处画倒立的物像；不写时画三条平行光）, 以及共用 opts }。
// 近视眼的光线会聚在视网膜前方，过了会聚点又散开落到视网膜上；配戴凹透镜后光线先发散，会聚点退回视网膜上。
// 结构：角膜、晶状体、玻璃体、视网膜、物像（会聚处）；corrected 另有凹透镜，image 另有物体。名称默认角膜、晶状体、凹透镜、物体在左，其余在右；
//   labels 'left' 时全在左（视网膜、玻璃体、物像用眼球上半、下半的备选点，引线不横穿眼球）；'right' 时同 true（左边几个结构往右引会横穿眼球）。
// 另返回 focus（会聚点）、retina（眼球轴线和视网膜的交点）、ahead（会聚点在视网膜前方多远，画布单位；正常眼和矫正后为 0），坐标都在画布上。
function eyeMyopia(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, st = opts.state === 'myopia' || opts.state === 'corrected' ? opts.state : 'normal';
  var axial = opts.cause !== 'lens', sick = st !== 'normal', R = 150, ext = sick && axial ? 40 : 0;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  artDefs(root);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  // 外形：后面是半径 R 的圆（前后径过长时向后拉长 ext），前面接角膜（圆心 C、半径 RC 的弧）。inset 是往里收的距离
  var C = [-70, 0], RC = 100;
  var wall = function (inset, a0, a1, grow) {
    var pts = [], r = R - inset;
    for (var i = 0; i <= 60; i++) { var a = a0 + (a1 - a0) * i / 60, c = Math.cos(a); pts.push([c * (c > 0 && grow !== false ? r + ext : r), Math.sin(a) * r]); }
    return pts;
  };
  var joint = function (ri, rc) {   // 眼球壁的圆（半径 ri）和角膜的圆（半径 rc）上面那个交点：在两圆上的角度
    var jx = (rc * rc - ri * ri - C[0] * C[0]) / (-2 * C[0]), jy = -Math.sqrt(ri * ri - jx * jx);
    return { eye: Math.atan2(jy, jx), cor: Math.atan2(jy, jx - C[0]) };
  };
  var j0 = joint(R, RC), j1 = joint(R - 8, RC - 6);
  var corOut = eyeMyopiaArc(C, RC, j0.cor), corIn = eyeMyopiaArc(C, RC - 6, j1.cor);
  var shape = bioPoly(wall(0, j0.eye, -j0.eye).concat(corOut.slice(1, -1))) + ' Z';
  var cavity = bioPoly(wall(8, j1.eye, -j1.eye).concat(corIn.slice(1, -1))) + ' Z';
  svgEl(g, 'path', { d: shape }, 'bd-bio-sclera');
  svgEl(svgEl(g, 'g', { 'data-part': '玻璃体' }), 'path', { d: cavity }, 'bd-bio-vitreous bd-nn-cavity');
  svgEl(svgEl(g, 'g', { 'data-part': '角膜' }), 'path', { d: bioPoly(corOut.concat(corIn.slice().reverse())) + ' Z' }, 'bd-nn-cornea');
  // 视网膜：眼球后部内壁上的一层
  svgEl(svgEl(g, 'g', { 'data-part': '视网膜' }), 'path', { d: bioPoly(wall(8, -1.9, 1.9).concat(wall(15, -1.9, 1.9).reverse())) + ' Z' }, 'bd-bio-retina');
  svgEl(g, 'path', { d: shape }, 'bd-ink');
  if (ext) svgEl(g, 'path', { d: bioPoly(wall(0, -Math.PI / 2, Math.PI / 2, false)) }, 'bd-ink bd-thin bd-dash');
  // 晶状体：双凸，后面比前面凸；晶状体曲度过大时更厚
  var thick = sick && !axial, L = { x: -100, f: thick ? 24 : 15, b: thick ? 30 : 21, h: 64 };
  svgEl(svgEl(g, 'g', { 'data-part': '晶状体' }), 'path', { d: 'M ' + L.x + ' ' + (-L.h) + ' A ' + L.f + ' ' + L.h + ' 0 0 0 ' + L.x + ' ' + L.h + ' A ' + L.b + ' ' + L.h + ' 0 0 0 ' + L.x + ' ' + (-L.h) + ' Z' }, 'bd-bio-lens');
  // 会聚点：视网膜内表面在轴上 x = R − 15 + ext。近视眼会聚在视网膜前方：前后径过长时还在正常眼的位置，晶状体曲度过大时前移 60
  var retX = R - 15 + ext, fx = st === 'myopia' ? (axial ? R - 15 : retX - 60) : retX, F = [fx, 0];
  var lensAt = function (side, h) { var r = side < 0 ? L.f : L.b; return [L.x + side * r * Math.sqrt(Math.max(0, 1 - h * h / (L.h * L.h))), h]; };
  var corAt = function (h) { return [C[0] - Math.sqrt(RC * RC - h * h), h]; };
  var hitRetina = function (a, e) {   // 从 a 经 e 延长，碰到视网膜内表面的点
    var dx = e[0] - a[0], dy = e[1] - a[1], n = Math.hypot(dx, dy), rx = retX, ry = R - 15, p = e;
    for (var t = 1; t < 300; t++) { p = [e[0] + dx / n * t, e[1] + dy / n * t]; if (p[0] > 0 && p[0] * p[0] / (rx * rx) + p[1] * p[1] / (ry * ry) >= 1) break; }
    return p;
  };
  var rays = svgEl(g, 'g', {}), lens = st === 'corrected', LX = -262, X0 = -470;
  var chevron = function (a, b) {
    var m = [a[0] + (b[0] - a[0]) * 0.5, a[1] + (b[1] - a[1]) * 0.5], an = Math.atan2(b[1] - a[1], b[0] - a[0]);
    var w = function (dl, dw) { return [m[0] + Math.cos(an) * dl - Math.sin(an) * dw, m[1] + Math.sin(an) * dl + Math.cos(an) * dw]; };
    svgEl(rays, 'path', { d: 'M ' + bioPt(w(-14, -10)) + ' L ' + bioPt(m) + ' L ' + bioPt(w(-14, 10)) }, 'bd-main bd-observe');
  };
  // 一条光线：从 src 平行射来；戴凹透镜时在透镜处折向外，到角膜时高度变成 1.16 倍。经角膜、晶状体两次折射射向 target，没落到视网膜上的再延长到视网膜
  var trace = function (src, target) {
    var h = src[1], pts = [src];
    if (lens) { pts.push([LX, h]); h *= 1.16; }
    pts.push(corAt(h), lensAt(-1, h * 0.9), lensAt(1, h * 0.78), target);
    if (target[0] < retX - 1) pts.push(hitRetina(pts[pts.length - 2], target));
    svgEl(rays, 'path', { d: bioPoly(pts) }, 'bd-main bd-observe');
    chevron(pts[0], pts[1]);
  };
  var box = [X0, -R - 4, R + ext + 4, R + 4], A = {}, oh = 30, iy = 0, onRet = fx >= retX - 1;
  if (opts.image) {
    // 物体：直立的箭头，上下端离轴各 oh（同人教图 4-48）。从上下两端各画一条过晶状体中心、不偏折的光线，两条在晶状体处交叉，物像倒立在会聚处。
    // 物像落在视网膜上时，箭杆沿视网膜内表面往里收 13 的弧画，箭头不压视网膜；落在视网膜前方时是会聚处的一根竖杆
    iy = oh * (fx - L.x) / (L.x - X0);
    var rxI = retX - 13, ryI = R - 28;
    var onArc = function (sy) {   // 过晶状体中心的光线和物像弧的交点
      var dx = L.x - X0, dy = -sy * oh, a = dx * dx / (rxI * rxI) + dy * dy / (ryI * ryI), b = 2 * L.x * dx / (rxI * rxI), c = L.x * L.x / (rxI * rxI) - 1;
      var t = (-b + Math.sqrt(b * b - 4 * a * c)) / (2 * a);
      return [L.x + dx * t, dy * t];
    };
    var arrowD = function (ax, y0, y1) { var dy = y1 > y0 ? -16 : 16; return 'M ' + ax + ' ' + bioR(y0) + ' V ' + bioR(y1) + ' M ' + (ax - 11) + ' ' + bioR(y1 + dy) + ' L ' + ax + ' ' + bioR(y1) + ' L ' + (ax + 11) + ' ' + bioR(y1 + dy); };
    svgEl(svgEl(g, 'g', { 'data-part': '物体' }), 'path', { d: arrowD(X0, oh, -oh) }, 'bd-nn-object');
    [-1, 1].forEach(function (sy) {
      var k = function (px) { return sy * oh * (1 - (px - X0) / (L.x - X0)); }, cx = corAt(k(corAt(k(-160))[0]))[0];
      var I = onRet ? onArc(sy) : [fx, -sy * iy], chief = [[X0, sy * oh], [cx, k(cx)], [L.x, 0], I];
      if (fx < retX - 1) chief.push(hitRetina([L.x, 0], I));
      svgEl(rays, 'path', { d: bioPoly(chief) }, 'bd-main bd-observe');
      chevron(chief[0], chief[1]);
    });
    var ig = svgEl(g, 'g', { 'data-part': '物像' }), imgD, top;
    if (onRet) {
      var t0 = onArc(1), t1 = onArc(-1), a0 = Math.atan2(t0[1] / ryI, t0[0] / rxI), a1 = Math.atan2(t1[1] / ryI, t1[0] / rxI), arc = [];
      for (var i = 0; i <= 12; i++) { var an = a0 + (a1 - a0) * i / 12; arc.push([rxI * Math.cos(an), ryI * Math.sin(an)]); }
      var tg = [-rxI * Math.sin(a1), ryI * Math.cos(a1)], tl = Math.hypot(tg[0], tg[1]), u = [tg[0] / tl, tg[1] / tl], e = arc[arc.length - 1];
      var barb = function (sd) { return [e[0] - u[0] * 13 + sd * u[1] * 8, e[1] - u[1] * 13 - sd * u[0] * 8]; };
      imgD = bioPoly(arc) + ' M ' + bioPt(barb(1)) + ' L ' + bioPt(e) + ' L ' + bioPt(barb(-1));
      top = t0; A['物像'] = [rxI, 0];
    } else {
      imgD = arrowD(fx, -iy, iy); top = [fx, -iy]; A['物像'] = [fx, 0];
    }
    svgEl(ig, 'path', { d: imgD }, 'bd-nn-image-ink');
    svgEl(ig, 'path', { d: imgD }, 'bd-nn-image');
    A['物体'] = [X0, -oh / 2]; A['物像.左.起'] = top;
    box[0] = X0 - 14;
  } else {
    [-30, 0, 30].forEach(function (h) { trace([X0, h], F); });
    svgEl(svgEl(g, 'g', { 'data-part': '物像' }), 'circle', { cx: fx, cy: 0, r: 7 }, 'bd-nn-focus');
    // 会聚在视网膜前方时，过了会聚点的光线占着水平方向：引线从会聚点先斜向上到光线外面，再水平引出
    A['物像'] = onRet ? F : [fx - 6, -24];
    if (!onRet) A['物像.起'] = F;
    A['物像.左.起'] = F;
  }
  if (lens) {
    var H = 44, te = 30, tc = 10, d = 'M ' + (LX - te / 2) + ' ' + (-H) + ' Q ' + (LX - tc + te / 2) + ' 0 ' + (LX - te / 2) + ' ' + H + ' L ' + (LX + te / 2) + ' ' + H + ' Q ' + (LX + tc - te / 2) + ' 0 ' + (LX + te / 2) + ' ' + (-H) + ' Z';
    var cl = svgEl(g, 'g', { 'data-part': '凹透镜' });
    svgEl(cl, 'path', { d: d }, 'bd-glass-dense');
    svgEl(cl, 'path', { d: d }, 'bd-glass');
    A['凹透镜'] = [LX, -40];
  }
  // 引线点：角膜、晶状体取下半，引线从凹透镜（半高 44，高亮时外圈到 55）、物体（半高 30）和光线下面向左引出；凹透镜的引线在物体箭头上方。
  // 视网膜、玻璃体、物像在左侧时取眼球上半、下半的点，向左只穿过眼球壁：视网膜取它前端（上方），物像的引线先斜到玻璃体上部
  A['角膜'] = corAt(68); A['晶状体'] = [L.x, 58]; A['玻璃体'] = [40, 96]; A['玻璃体.左'] = [-20, 100];
  A['视网膜'] = [Math.cos(-0.62) * (R - 11 + ext), Math.sin(-0.62) * (R - 11)]; A['视网膜.左'] = [Math.cos(-1.8) * (R - 11.5), Math.sin(-1.8) * (R - 11.5)];
  A['物像.左'] = [40, -105];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {}, n;
  for (n in A) anchors[n] = P(A[n]);
  var sides = { 角膜: 'left', 晶状体: 'left', 凹透镜: 'left', 物体: 'left', 玻璃体: 'right', 视网膜: 'right', 物像: 'right' };
  var out = bioFinish(root, anchors, neuroSides(opts, sides, { left: Object.keys(sides), right: ['玻璃体', '视网膜', '物像'] }),
    [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s], x);
  // 引线穿过眼球壁、视网膜，不加白边，免得在视网膜和巩膜上切出白缝
  [].slice.call(root.querySelectorAll('.bd-callout-halo')).forEach(function (el) { el.parentNode.removeChild(el); });
  out.focus = P(F);
  out.retina = P([retX, 0]);
  out.ahead = bioR((retX - fx) * s);
  return out;
}

// 神经系统的组成：苏教版七下图 12-6（人教版七下图 4-53）。人体背面，头顶到大腿上段，脑在颅腔内，脊髓在椎管内，神经从脑和脊髓发出、遍布全身。
// (x, y) 是正中线上颈根的高度，scale 1 时约 400 宽、780 高（头顶在 y − 262，指尖在 y + 436，以下的大腿淡出到 y + 514）。opts 只有共用 opts。
// 结构：脑、脊髓、神经（脑神经和脊神经画在一起，同两版教材的图）。组：中枢神经系统 =（脑、脊髓），周围神经系统 =（神经），
//   highlight、labels 里写组名等于写全部成员，名称标注时组名画大括号（同 plantFinish）。
// labels 为 true 时名称全在右侧（同图 12-6）。另返回 impulse（画布坐标的折线：脑 → 脊髓 → 臂丛 → 图右手臂中线的神经 → 中指，给 bioFlow 跑神经冲动）。
function nervousSystem(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  art(root, 'nn-body', x, y, { scale: s });
  var look = art(root, 'nervous', x, y, { scale: s });
  var o = bioWith(opts, { elbow: true, labels: opts.labels === true ? 'right' : opts.labels });
  var groups = { 中枢神经系统: ['脑', '脊髓'], 周围神经系统: ['神经'] };
  var out = plantFinish(root, look.anchors, o, [x - 198 * s, y - 262 * s, x + 198 * s, y + 514 * s], x, groups, ['中枢神经系统', '周围神经系统']);
  out.impulse = NN_IMPULSE.map(function (p) { return [x + p[0] * s, y + p[1] * s]; });
  return out;
}
var NN_IMPULSE = [[0, -150], [0, -100], [0, -40], [6, -40], [60, -24], [112, 0], [140, 40], [157, 90], [163, 160], [167, 240], [170, 318], [174, 350], [176, 390], [176, 422]];

// 人体主要的内分泌腺：人教版七下图 4-59（苏教版七下图 12-2）。人体正面，图的左侧是人体的右侧。(x, y) 是正中线上颈根的高度，scale 1 时同 nervousSystem。
// opts = { sex（不写：卵巢画在身体里、睾丸画在会阴下的小框里，同两版教材 / 'female' 只画卵巢 / 'male' 只画睾丸）,
//          hormone（true 时名称后面写分泌的激素，用字同人教图 4-59，如「垂体（分泌生长激素等）」）, 以及共用 opts }。
// 结构：垂体、甲状腺、胸腺、肾上腺、胰岛、卵巢、睾丸。胰岛画成胰腺里大小不一的几个小团，高亮、名称只指这几团；胰腺平涂作底，脑（侧面轮廓）、肾、子宫和输卵管画虚线作参照，都不单列。
// labels 为 true 时名称全在右侧（同图 4-59）。另返回 hormones（{ 腺体: 激素说明 }，页面写讲解用）。
function endocrineGlands(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  art(root, 'nn-body', x, y, { scale: s });
  var look = art(root, 'endocrine', x, y, { scale: s });
  if (opts.sex === 'male' || opts.sex === 'female') {
    [].slice.call(root.querySelectorAll('[data-sex]')).forEach(function (el) { if (el.getAttribute('data-sex') !== opts.sex) el.parentNode.removeChild(el); });
  }
  var o = bioWith(opts, { elbow: true, labels: opts.labels === true ? 'right' : opts.labels });
  var out = bioFinish(root, look.anchors, o, [x - 198 * s, y - 262 * s, x + 198 * s, y + 514 * s], x);
  out.hormones = {};
  Object.keys(out.parts).forEach(function (n) {
    out.hormones[n] = NN_HORMONE[n];
    var lab = out.parts[n].label, t = lab && lab.querySelector('text');
    if (!opts.hormone || !t) return;
    svgEl(t, 'tspan', {}, 'bd-nn-note', '（' + NN_HORMONE[n] + '）');
    var tag = lab.querySelector('.bd-callout-tag');
    if (tag) {
      var w = textWidth(t, 32 * t.textContent.length) + 24, right = t.getAttribute('text-anchor') !== 'end', tx = +t.getAttribute('x');
      tag.setAttribute('width', w); tag.setAttribute('x', right ? tx - 12 : tx - w + 12);
    }
  });
  return out;
}
var NN_HORMONE = { 垂体: '分泌生长激素等', 甲状腺: '分泌甲状腺激素等', 胸腺: '分泌胸腺激素等', 肾上腺: '分泌肾上腺素等', 胰岛: '位于胰腺中，分泌胰岛素等', 卵巢: '分泌雌性激素等', 睾丸: '分泌雄性激素等' };

// 角膜弧上的点：圆心 c、半径 r，从下端（角度 −a0）经最左点到上端（角度 2π + a0），a0 是上端的角度（−π 到 −π/2 之间）
function eyeMyopiaArc(c, r, a0) {
  var pts = [];
  for (var i = 0; i <= 24; i++) { var a = -a0 + (2 * Math.PI + 2 * a0) * i / 24; pts.push([c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r]); }
  return pts;
}

// 名称的侧别：sides 是 labels 为 true 时各结构放哪侧；labels 是 'left' / 'right' 时，只把 reach[那一侧] 里的结构（往那侧引线不横穿别的结构）挪过去，其余不动
function neuroSides(opts, sides, reach) {
  var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, out = {}, n;
  for (n in sides) out[n] = one && reach[one].indexOf(n) >= 0 ? one : sides[n];
  return bioWith(opts, { elbow: true, labels: one ? true : opts.labels, sides: out });
}
