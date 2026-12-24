// @requires instruments/biology.js
/* 器材 · 生物（动物的类群、生殖发育、遗传、生命起源）：insect（蝗虫、蜂），birdFlight（鸟适于飞行的形态结构），insectCycle（昆虫的变态发育），
 * egg（鸡卵的结构），geneticCross（遗传图解），millerApparatus（米勒实验装置）。
 * 依赖 biology.js 的 bioFinish、bioWith、bioCurve、lifeRoot 等，结构图接口与 cell、heart 相同（见 biology.js 开头）。
 * 教材把一些名称写在图的上方或下方、引线竖直（蝗虫的头部、胸部、腹部，鸡卵的卵黄、胚盘），这几个名称由 animVert 画，其余照常用 callouts 画在两侧。 */

// 昆虫的外部形态。(x, y) 是身体中部。opts = { type（'locust' 蝗虫，默认；'bee' 蜂）, wings（false：不画翅；蝗虫在胸部背面画一片翅芽、头相对放大，即若虫）, 以及共用 opts }。线宽不随 scale 变：缩小时外轮廓仍是 3、内部线是 2。
// 蝗虫：人教版八上图 5-16，侧视、头朝右，scale 1 时约 850×520（含触角）。身体分头部、胸部、腹部三部分，图上用两条竖虚线分开。
//   结构：头部、胸部、腹部、触角、单眼、复眼、口器、翅、前足、中足、后足、气门。远侧的三条足画得深一些，和近侧的同名。
//   labels 为 true 时照教材：头部、胸部、腹部写在上方两条虚线之间；触角、单眼、复眼、口器在右；翅、后足在左；气门、中足、前足在下方。
// 蜂：苏教版八上图 14-16（中华土蜂模式图），背视、头朝上，scale 1 时约 560×450。结构：头部、胸部、腹部、前翅、后翅、前足、中足、后足；
//   labels 为 true 时照教材，前翅、后翅、前足、中足、后足在右；头部、胸部、腹部在左（教材这张图不标，并排比较「三部分、两对翅、三对足」时加上）。
function insect(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, bee = opts.type === 'bee', name = bee ? 'insect-bee' : 'insect-locust';
  var root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  g.style.setProperty('--an-k', String(1 / s));   // 线宽不随 scale 变细
  var look = art(g, name, 0, 0), A = {}, k;
  look.front();
  if (opts.wings === false) {
    [].forEach.call(g.querySelectorAll('[data-part="翅"], [data-part="前翅"], [data-part="后翅"]'), function (e) { e.parentNode.removeChild(e); });
    // 若虫只有翅芽：前胸背板后面一片短小的翅，压在近侧后足下面
    var legs = g.querySelectorAll('[data-part="后足"]'), near = legs[legs.length - 1];
    if (!bee && near) {
      var bud = svgEl(near.parentNode, 'g', { 'data-part': '翅芽' });
      near.parentNode.insertBefore(bud, near);
      svgEl(bud, 'path', { d: bioCurve([[154, -93], [113, -81], [72, -62], [79, -51], [120, -64], [156, -75]], true) }, 'bd-an-wing');
    }
  }
  for (k in look.anchors) A[k] = look.anchors[k];
  // 若虫的头相对身体大：头上的几个结构绕头后缘放大 1.3 倍
  if (!bee && opts.wings === false) {
    var hc = [262, -70], hs = 1.3, ht = 'translate(' + hc[0] + ' ' + hc[1] + ') scale(' + hs + ') translate(' + -hc[0] + ' ' + -hc[1] + ')';
    ['头部', '复眼', '单眼', '触角', '口器'].forEach(function (n) {
      [].forEach.call(g.querySelectorAll('[data-part="' + n + '"]'), function (e) { e.setAttribute('transform', ht); });
      if (A[n]) A[n] = [hc[0] + (A[n][0] - hc[0]) * hs, hc[1] + (A[n][1] - hc[1]) * hs];
    });
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var box, sides, vert = [];
  if (bee) {
    box = [x - 280 * s, y - 232 * s, x + 280 * s, y + 232 * s];
    sides = { '前翅': 'right', '后翅': 'right', '前足': 'right', '中足': 'right', '后足': 'right', '头部': 'left', '胸部': 'left', '腹部': 'left' };
  } else {
    box = [x - 430 * s, y - 290 * s, x + 416 * s, y + 232 * s];
    sides = { '触角': 'right', '单眼': 'right', '复眼': 'right', '口器': 'right', '翅': 'left', '后足': 'left' };
    var ly = box[1] + 32, by = box[3] + 50;
    // 两条分界虚线：从名称一行下面竖直画到身体
    if (opts.labels) [A['分界1'], A['分界3']].forEach(function (p) { svgEl(root, 'path', { d: 'M ' + bioR(x + p[0] * s) + ' ' + bioR(ly + 30) + ' V ' + bioR(y + p[1] * s) }, 'bd-an-divider'); });
    vert = [['腹部', -98], ['胸部', 128], ['头部', 290]].map(function (q) { return { name: q[0], at: anchors[q[0]], x: x + q[1] * s, y: ly, bare: true }; })
      .concat(['气门', '中足', '前足'].map(function (n) { return { name: n, at: anchors[n], x: anchors[n][0], y: by }; }));   // 引线竖直、不折
  }
  return animFinish(root, anchors, opts, box, sides, vert);
}

// 鸟适于飞行的形态结构：人教版八上「探究 鸟适于飞行的形态结构特点」（鸟的外形、翼和羽毛、胸肌、骨骼）和苏教版八上图 17-4。
// 家鸽侧视、头朝左，飞行中、翼上举（照人教「鸟的胸肌」图的姿势）。(x, y) 是身体中部，scale 1 时约 710×460（翼下拍时下方再多约 160）。
// 身体呈流线型（纺锤形，体高约为体长的 0.45），头小、颈部收窄；前肢变成翼，翼根在肩部；胸肌发达，一端附着在胸骨上，另一端向肩部收拢连到翼；
// 骨骼轻、长骨中空，胸骨很大，向腹侧突出成刀片状的龙骨突。
// opts = { layer（'outline' 外形，默认；'feather' 翼和羽毛，翼上的飞羽一根根画出、各有一条羽轴，标「羽毛」；'muscle' 剖开胸部看胸肌；'skeleton' 骨骼）,
//          flap（0…1：0 翼上举到最高，1 下拍到最低，绕肩部转 80°）, 以及共用 opts }。
// 结构：翼（各层都有；feather 层时只含覆羽）、羽毛（feather 层的飞羽）、胸肌（muscle 层）、胸骨（muscle、skeleton 层）。
// labels 为 true 时照教材：胸肌、胸骨在左，翼、羽毛在右。另返回 tip（翼尖，画布坐标，振翅时给页面画轨迹）。
function birdFlight(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, L = ['outline', 'feather', 'muscle', 'skeleton'].indexOf(opts.layer) >= 0 ? opts.layer : 'outline';
  var flap = Math.max(0, Math.min(1, +opts.flap || 0)), th = flap * 80, S = [-100, -80];   // S：肩关节，翼绕它转
  var root = lifeRoot(parent), A = {}, i, j;
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var rot = function (p) { var a = th * Math.PI / 180, dx = p[0] - S[0], dy = p[1] - S[1]; return [S[0] + dx * Math.cos(a) - dy * Math.sin(a), S[1] + dx * Math.sin(a) + dy * Math.cos(a)]; };
  var ghost = L === 'muscle' ? 'bd-an-bird-white' : L === 'skeleton' ? 'bd-an-bird-ghost' : 'bd-an-bird-body';
  var plume = L === 'muscle' ? 'bd-an-bird-white' : L === 'skeleton' ? 'bd-an-bird-ghost' : 'bd-an-bird-tail';
  // 尾羽：从尾基（136, 40）展开成扇形，五根，每根画外缘；上面的压住下面的
  var tg = svgEl(g, 'g', {}), tails = [26, 18, 10, 2, -6].map(function (deg) { var a = deg * Math.PI / 180; return birdFeather([136, 40], [136 + 232 * Math.cos(a), 40 + 232 * Math.sin(a)], 17); });
  birdPlumes(tg, tails, plume, L === 'skeleton');
  if (L === 'feather') svgEl(tg, 'path', { d: [26, 18, 10, 2, -6].map(function (deg) { var a = deg * Math.PI / 180; return bioPoly([[136 + 70 * Math.cos(a), 40 + 70 * Math.sin(a)], [136 + 222 * Math.cos(a), 40 + 222 * Math.sin(a)]]); }).join(' ') }, 'bd-an-rachis');
  // 腿：飞行时垂在腹下（照教材），上段藏在身体里
  if (L !== 'skeleton') birdLeg(g, [[44, 90], [30, 150], [12, 196]], 'bd-bio-bird-leg');
  // 身体：在人教「鸟的胸肌」图上量头、颈、胸、尾基的上下边界（教材坐标 tx, ty → 画布 (tx − 190) × 2, (ty − 175) × 2）
  var body = [[-280, -156], [-252, -174], [-208, -160], [-176, -122], [-120, -96], [-30, -56], [70, -10], [144, 22], [152, 58], [90, 94], [-20, 126], [-130, 118], [-204, 62], [-240, -20], [-264, -78], [-280, -110]];
  var bd = bioCurve(body, true);
  svgEl(g, 'path', { d: bd }, ghost);
  var beak = 'M -284 -146 Q -308 -140 -332 -128 Q -308 -122 -284 -120 Z';
  if (L !== 'skeleton') {
    svgEl(g, 'path', { d: beak }, 'bd-an-beak');
    svgEl(g, 'path', { d: 'M -286 -146 Q -274 -152 -266 -144 Q -276 -138 -286 -139 Z' }, 'bd-bio-cere');
    svgEl(g, 'circle', { cx: -254, cy: -144, r: 9 }, 'bd-bio-bird-eye');
    svgEl(g, 'circle', { cx: -255, cy: -144, r: 4 }, 'bd-bio-pupil');
  }
  // 翼：前缘、后缘各取 7 点（肩 → 翼尖），翼根收在肩部一点；覆羽盖住飞羽基部，飞羽一根根叠压。整只翼绕肩部转 th 度
  var lead = [[-100, -80], [-72, -138], [-24, -212], [40, -276], [130, -290], [220, -280], [300, -258]];
  var trail = [[-50, -66], [20, -84], [90, -118], [165, -158], [232, -196], [276, -226], [306, -250]];
  var LS = bioSample(lead, false, 2), TS = bioSample(trail, false, 2), n = LS.length;
  var wg = svgEl(g, 'g', { transform: 'rotate(' + th + ' ' + S[0] + ' ' + S[1] + ')' }), wing = svgEl(wg, 'g', { 'data-part': '翼' });
  var fea = L === 'feather' ? svgEl(wg, 'g', { 'data-part': '羽毛' }) : wing;
  if (fea !== wing) wg.insertBefore(fea, wing);   // 飞羽在下、覆羽在上
  var lerp = function (a, b, u) { return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u]; };
  var cov = LS.map(function (p, k) { return lerp(p, TS[k], 0.42); });
  var flights = [], axes = [];
  for (j = n - 1; j >= 1; j--) {
    var tp = TS[j], bs = lerp(LS[j], TS[j], 0.3), sp = Math.hypot(TS[j][0] - TS[j - 1][0], TS[j][1] - TS[j - 1][1]);
    flights.push(birdFeather(bs, tp, Math.max(8, sp * 0.55)));
    axes.push(bioPoly([lerp(bs, tp, 0.3), lerp(bs, tp, 0.94)]));
  }
  var wcls = L === 'muscle' ? 'bd-an-bird-white' : L === 'skeleton' ? 'bd-an-bird-ghost' : 'bd-an-bird-flight';
  var sil = bioCurve(LS, false) + ' L ' + bioCurve(TS.slice().reverse(), false).slice(2) + ' Z';   // 整只翼的外形
  if (L === 'skeleton') {
    // 骨骼层只留翼的外轮廓：整只翼一块，不画羽毛的内线
    svgEl(fea, 'path', { d: sil }, 'bd-an-bird-ghost');
  } else {
    // 底色：后缘向里收一点，羽端之间的缺口仍露出来
    svgEl(fea, 'path', { d: bioCurve(LS, false) + ' L ' + bioCurve(TS.map(function (p, k) { return lerp(p, LS[k], 0.12); }).reverse(), false).slice(2) + ' Z' }, wcls + ' bd-an-noline');
    birdPlumes(fea, flights, wcls, false);
    if (L === 'feather') svgEl(fea, 'path', { d: axes.join(' ') }, 'bd-an-rachis');
    // 覆羽：盖在飞羽基部，下缘一排小圆弧
    var cd = bioCurve(LS, false) + ' L ' + bioPt(cov[n - 1]);
    for (j = n - 1; j > 0; j--) { var q0 = cov[j], q1 = cov[j - 1], mq = lerp(q0, q1, 0.5), oq = [TS[j][0] - LS[j][0], TS[j][1] - LS[j][1]], oql = Math.hypot(oq[0], oq[1]) || 1; cd += ' Q ' + bioPt([mq[0] + oq[0] / oql * 8, mq[1] + oq[1] / oql * 8]) + ' ' + bioPt(q1); }
    svgEl(wing, 'path', { d: cd + ' Z' }, L === 'muscle' ? 'bd-an-bird-white' : 'bd-an-covert');
  }
  // 肩部：用身体轮廓把翼根盖住（裁成身体的形状，只描外缘那一段），翼不论转到哪里都从肩部羽毛下面伸出
  //   肩部羽毛的下缘只在压住翼的地方描一道线（裁成翼的形状），看得出翼是从它下面伸出来的
  var edge = 'C -40 -26 -80 -8 -112 -8 C -140 -8 -158 -24 -162 -40', Q = 'M -196 -160 L -20 -92 L -8 -50 ' + edge + ' L -196 -100 Z';
  var cb = bioUid('bd-an-clip'), cq = bioUid('bd-an-clip'), cw = bioUid('bd-an-clip');
  svgEl(svgEl(g, 'clipPath', { id: cb }), 'path', { d: bd });
  svgEl(svgEl(g, 'clipPath', { id: cq }), 'path', { d: Q });
  svgEl(svgEl(g, 'clipPath', { id: cw }), 'path', { d: sil, transform: 'rotate(' + th + ' ' + S[0] + ' ' + S[1] + ')' });
  svgEl(g, 'path', { d: Q, 'clip-path': 'url(#' + cb + ')' }, ghost + ' bd-an-noline');
  svgEl(g, 'path', { d: bd, 'clip-path': 'url(#' + cq + ')' }, L === 'skeleton' ? 'bd-an-bird-ghost bd-an-nofill' : 'bd-an-bird-edge');
  svgEl(g, 'path', { d: 'M -8 -50 ' + edge, 'clip-path': 'url(#' + cw + ')' }, L === 'skeleton' ? 'bd-an-bird-ghost bd-an-nofill' : 'bd-an-shoulder');
  // 胸部剖开：胸骨（刀片状向腹侧突出，腹缘是龙骨的棱）和压在上面的胸肌（下端附着在胸骨上，肌纤维向肩部汇聚）
  if (L === 'muscle') {
    birdSternum(g, A);
    var mg = svgEl(g, 'g', { 'data-part': '胸肌' });
    var mus = [[-100, -82], [-124, -70], [-162, -44], [-196, -6], [-206, 24], [-190, 46], [-160, 60], [-110, 68], [-50, 70], [4, 62], [-14, 30], [-40, -4], [-68, -44], [-88, -70]];
    svgEl(mg, 'path', { d: bioCurve(mus, true) }, 'bd-an-pectoral');
    var fib = '', bot = bioSample([[-198, 32], [-164, 54], [-110, 64], [-50, 66], [-4, 58]], false, 3), ap = [-98, -74];
    for (i = 1; i < bot.length - 1; i++) { var e0 = lerp(bot[i], ap, 0.06), e1 = lerp(bot[i], ap, 0.8), mid = lerp(e0, e1, 0.5); fib += 'M ' + bioPt(e0) + ' Q ' + bioPt([mid[0] - 8, mid[1] + 4]) + ' ' + bioPt(e1) + ' '; }
    svgEl(mg, 'path', { d: fib }, 'bd-an-pectoral-fiber');
    A['胸肌'] = [-130, 20];
  }
  if (L === 'skeleton') {
    birdSkeleton(g, A);
    birdWingBones(svgEl(g, 'g', { transform: 'rotate(' + th + ' ' + S[0] + ' ' + S[1] + ')' }));
  }
  A['翼'] = rot(L === 'skeleton' ? [120, -262] : lerp(LS[Math.round(n * 0.45)], cov[Math.round(n * 0.45)], 0.5));
  if (L === 'feather') A['羽毛'] = rot(lerp(cov[Math.round(n * 0.7)], TS[Math.round(n * 0.7)], 0.6));
  var tip = rot(lead[6]);
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {}, k;
  for (k in A) anchors[k] = P(A[k]);
  var xs = [-340, 380], ys = [-182, 210];
  LS.concat(TS).forEach(function (p) { var r = rot(p); xs.push(r[0] + (r[0] > 0 ? 14 : -14)); ys.push(r[1] + (r[1] > 0 ? 14 : -14)); });
  var bx = [x + Math.min.apply(null, xs) * s, y + Math.min.apply(null, ys) * s, x + Math.max.apply(null, xs) * s, y + Math.max.apply(null, ys) * s];
  var out = animFinish(root, anchors, opts, bx, { '胸肌': 'left', '胸骨': 'left', '翼': 'right', '羽毛': 'right' }, []);
  out.tip = P(tip);
  return out;
}
// 一根羽毛：从 b（基部）到 t（羽端）的长叶形，半宽 hw，羽端圆，基部收窄
function birdFeather(b, t, hw) {
  var dx = t[0] - b[0], dy = t[1] - b[1], l = Math.hypot(dx, dy) || 1, nx = -dy / l, ny = dx / l;
  var at = function (u, w) { return [b[0] + dx * u + nx * w, b[1] + dy * u + ny * w]; };
  return bioCurve([at(0, hw * 0.45), at(0.35, hw), at(0.82, hw), at(0.96, hw * 0.5), at(1, 0), at(0.96, -hw * 0.5), at(0.82, -hw), at(0.35, -hw), at(0, -hw * 0.45)], true);
}
// 一组叠压的羽毛：按顺序画，后画的压住先画的。merge 为真时只留整组的外轮廓（先描粗线，再用不描线的同色块盖住里面的线）
function birdPlumes(g, list, cls, merge) {
  list.forEach(function (d) { svgEl(g, 'path', { d: d }, cls); });
  if (merge) list.forEach(function (d) { svgEl(g, 'path', { d: d }, cls + ' bd-an-noline'); });
}
// 腿：一段胫、一段跗跖（先描墨线再压颜色），末端三趾向前、一趾向后
function birdLeg(g, pts, cls) {
  var e = pts[pts.length - 1], d = bioPoly(pts) + ' M ' + bioPt(e) + ' l -30 6 M ' + bioPt(e) + ' l -22 18 M ' + bioPt(e) + ' l 4 20 M ' + bioPt(e) + ' l 16 -6';
  svgEl(g, 'path', { d: d, style: 'stroke-width: 13px' }, 'bd-bio-tube-ink');
  svgEl(g, 'path', { d: d, style: 'stroke-width: 7px' }, cls);
}
// 胸骨：一块大骨板，向腹侧突出成刀片状的龙骨突。前缘从乌喙骨关节斜向前下到龙骨尖，腹缘是龙骨的棱；骨板和龙骨之间画一道棱线
function birdSternum(g, A) {
  var kg = svgEl(g, 'g', { 'data-part': '胸骨' });
  // 前缘：乌喙骨关节（-178, 16）斜向前下到龙骨尖（-198, 62），是一个尖角；腹缘（龙骨的棱）从龙骨尖向后弯到胸骨后端
  var keel = 'M -178 16 Q -192 36 -198 62 C -186 92 -150 110 -100 112 C -50 113 0 104 38 80 C 10 68 -40 54 -90 42 C -130 32 -160 22 -178 16 Z';
  svgEl(kg, 'path', { d: keel }, 'bd-an-bone');
  svgEl(kg, 'path', { d: 'M -186 44 C -140 54 -60 66 24 80' }, 'bd-an-bone-edge');   // 胸骨板和龙骨突的分界
  svgEl(kg, 'path', { d: 'M -190 64 C -178 88 -146 103 -100 104 C -52 105 -6 97 26 80' }, 'bd-an-keel');   // 龙骨的棱
  svgEl(kg, 'path', { d: keel }, 'bd-an-bird-edge');
  A['胸骨'] = [-150, 88];
}
// 骨骼（身体部分）：颅骨（大眼眶）和上下喙、颈椎、脊柱、肋骨、乌喙骨和叉骨、胸骨、腰带（髋臼接出股骨）、尾椎和尾综骨、后肢。长骨画成空心的管
function birdSkeleton(g, A) {
  var sk = svgEl(g, 'g', {});
  svgEl(sk, 'path', { d: 'M -284 -150 Q -308 -142 -332 -128 Q -306 -132 -284 -133 Z' }, 'bd-an-bone');
  svgEl(sk, 'path', { d: 'M -284 -127 Q -306 -126 -326 -123 Q -304 -118 -284 -116 Z' }, 'bd-an-bone');
  svgEl(sk, 'path', { d: bioCurve([[-286, -150], [-276, -164], [-256, -174], [-232, -172], [-212, -160], [-204, -142], [-212, -128], [-232, -120], [-256, -116], [-286, -122]], true) }, 'bd-an-bone');
  svgEl(sk, 'circle', { cx: -250, cy: -146, r: 15 }, 'bd-an-orbit');
  var neck = bioMeasure(bioSample([[-206, -138], [-176, -128], [-150, -114], [-112, -102]], false, 4));
  for (var i = 0; i < 6; i++) { var q = bioAt(neck, (i + 0.5) / 6); svgEl(sk, 'rect', { x: bioR(q.p[0] - 9), y: bioR(q.p[1] - 8), width: 18, height: 16, rx: 5, transform: 'rotate(' + bioR(q.angle * 180 / Math.PI) + ' ' + bioR(q.p[0]) + ' ' + bioR(q.p[1]) + ')' }, 'bd-an-bone'); }
  var spine = [[-112, -102], [-40, -76], [40, -42], [110, -6], [146, 14]];
  svgEl(sk, 'path', { d: bioCurve(spine, false) }, 'bd-an-bone-ink');
  svgEl(sk, 'path', { d: bioCurve(spine, false) }, 'bd-an-bone-line');
  // 肋骨：从脊柱斜向前下到胸骨上缘
  var ribs = '';
  [[-84, -90, -150, 30], [-58, -80, -110, 40], [-32, -70, -70, 48], [-6, -60, -30, 56], [20, -48, 4, 64]].forEach(function (r) { ribs += 'M ' + r[0] + ' ' + r[1] + ' Q ' + bioR((r[0] + r[2]) / 2 - 14) + ' ' + bioR((r[1] + r[3]) / 2) + ' ' + r[2] + ' ' + r[3] + ' '; });
  svgEl(sk, 'path', { d: ribs }, 'bd-an-bone-ink');
  svgEl(sk, 'path', { d: ribs }, 'bd-an-bone-line');
  // 腰带：脊柱后段上一块长骨板，腹缘有髋臼；后面两节尾椎、尾端的尾综骨（犁头形）
  svgEl(sk, 'path', { d: bioCurve([[6, -50], [60, -34], [118, -8], [146, 12], [134, 28], [104, 26], [80, 18], [50, 4], [24, -14], [6, -34]], true) }, 'bd-an-bone');
  [[152, 18], [162, 24]].forEach(function (p) { svgEl(sk, 'rect', { x: p[0] - 6, y: p[1] - 6, width: 12, height: 12, rx: 4 }, 'bd-an-bone'); });
  svgEl(sk, 'path', { d: bioCurve([[166, 22], [188, 6], [206, 30], [196, 44], [172, 40]], true) }, 'bd-an-bone');
  // 胸骨，乌喙骨（肩关节到胸骨前端）和叉骨
  birdSternum(g, A);
  var ci = svgEl(g, 'g', {});
  svgEl(ci, 'path', { d: 'M -98 -84 L -186 18 M -108 -90 Q -170 -40 -200 44' }, 'bd-an-bone-ink');
  svgEl(ci, 'path', { d: 'M -98 -84 L -186 18 M -108 -90 Q -170 -40 -200 44' }, 'bd-an-bone-line');
  // 后肢：股骨从髋臼接出，胫跗骨、跗跖骨，垂在腹下
  birdLeg(g, [[64, 2], [40, 64], [30, 150], [12, 196]], 'bd-an-bone-leg');
  svgEl(g, 'circle', { cx: 64, cy: 2, r: 9 }, 'bd-an-bone');
}
// 翼的骨骼：肱骨（中空）、桡骨和尺骨、腕掌骨和指骨，沿翼的前缘
function birdWingBones(g) {
  var bones = [[[-96, -84], [-34, -170]], [[-34, -170], [34, -258]], [[-26, -166], [42, -252]], [[36, -260], [124, -276]], [[124, -276], [204, -270]]];
  bones.forEach(function (b, i) {
    var d = bioPoly(b);
    svgEl(g, 'path', { d: d, style: 'stroke-width: ' + (i === 0 ? 22 : i < 3 ? 12 : 14) + 'px' }, 'bd-an-bone-ink');
    svgEl(g, 'path', { d: d, style: 'stroke-width: ' + (i === 0 ? 16 : i < 3 ? 7 : 9) + 'px' }, 'bd-an-bone-line');
  });
  svgEl(g, 'path', { d: bioPoly(bones[0]), style: 'stroke-width: 6px' }, 'bd-an-marrow');   // 长骨中空
}

// 昆虫的生殖和发育：人教版八下「观察与思考」（家蚕各阶段）和图 7-5（蝗虫的生殖和发育过程）。几个阶段排在一圈上，箭头首尾相连，箭头旁写这一步发生了什么。
// (x, y) 是圈心，scale 1 时约 840×860。
// opts = { type（'silkworm' 家蚕，完全变态：卵 → 幼虫 → 蛹 → 成虫，默认；'locust' 蝗虫，不完全变态：卵 → 若虫 → 成虫）,
//          stage（0…1：按阶段数等分，当前阶段亮起，其余淡出；不写时都不淡出）, center（false：圈心不画当前阶段的放大图）,
//          compare（true：家蚕、蝗虫两圈左右并排，各写标题「完全变态」「不完全变态」，(x, y) 是两圈中间，约 1700 宽；圈心不画）, 以及共用 opts（scale、highlight） }。
// 结构：各阶段名（卵、幼虫、蛹、成虫 / 卵、若虫、成虫）。compare 时两圈同名的阶段合成一个结构（点「成虫」两圈的成虫一起亮）。
// 另返回 phase（当前阶段名，没写 stage 时没有；compare 时是两圈的阶段名）、cycles（compare 时两圈各自的返回值）。
function insectCycle(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  if (opts.compare) {
    var a = insectCycle(parent, x - 440 * s, y, bioWith(opts, { compare: false, type: 'silkworm', center: false, title: '家蚕：完全变态' }));
    var b = insectCycle(parent, x + 440 * s, y, bioWith(opts, { compare: false, type: 'locust', center: false, title: '蝗虫：不完全变态' }));
    var parts = {};
    [a, b].forEach(function (o) {
      Object.keys(o.parts).forEach(function (n) {
        if (!parts[n]) {
          parts[n] = { anchor: o.parts[n].anchor };
          Object.defineProperty(parts[n], 'el', { value: o.parts[n].el });
          Object.defineProperty(parts[n], 'els', { value: [] });
          Object.defineProperty(parts[n], 'labels', { value: [] });
          if (o.parts[n].label) Object.defineProperty(parts[n], 'label', { value: o.parts[n].label });
        }
        o.parts[n].els.forEach(function (e) { parts[n].els.push(e); });
        if (o.parts[n].label) parts[n].labels.push(o.parts[n].label);
      });
    });
    var both = { parts: parts, box: [a.box[0], a.box[1], b.box[2], b.box[3]], cycles: [a, b] };
    if (a.phase) both.phase = [a.phase, b.phase];
    return both;
  }
  var T = CYCLE_TYPES[opts.type] || CYCLE_TYPES.silkworm, n = T.stages.length;
  var st = opts.stage == null ? null : Math.max(0, Math.min(1, +opts.stage || 0)), cur = st == null ? -1 : Math.min(n - 1, Math.floor(st * n));
  var root = lifeRoot(parent), R = 250 * s, PR = 96 * s, hl = opts.highlight || [];
  var at = function (i) { var t = (-90 + i * 360 / n) * Math.PI / 180; return [x + R * Math.cos(t), y + R * Math.sin(t)]; };
  // 圈上的箭头：相邻两阶段之间一段弧，弧外侧写这一步（孵化、蜕皮……）
  var ag = svgEl(root, 'g', {}), gap = Math.asin(Math.min(1, (PR + 18 * s) / R));
  for (var i = 0; i < n; i++) {
    var t0 = (-90 + i * 360 / n) * Math.PI / 180 + gap, t1 = (-90 + (i + 1) * 360 / n) * Math.PI / 180 - gap, p0 = [x + R * Math.cos(t0), y + R * Math.sin(t0)], p1 = [x + R * Math.cos(t1), y + R * Math.sin(t1)];
    svgEl(ag, 'path', { d: 'M ' + bioPt(p0) + ' A ' + bioR(R) + ' ' + bioR(R) + ' 0 0 1 ' + bioPt(p1) }, 'bd-bio-cycle');
    var ta = t1 + Math.PI / 2, c = Math.cos(ta), si = Math.sin(ta);
    svgEl(ag, 'path', { d: 'M ' + bioPt([p1[0] - c * 20 - si * 12, p1[1] - si * 20 + c * 12]) + ' L ' + bioPt(p1) + ' L ' + bioPt([p1[0] - c * 20 + si * 12, p1[1] - si * 20 - c * 12]) }, 'bd-bio-cycle');
    var tm = (t0 + t1) / 2, lp = [x + (R + 30 * s) * Math.cos(tm), y + (R + 30 * s) * Math.sin(tm)], cx = Math.cos(tm);
    svgEl(ag, 'text', { x: bioR(lp[0]), y: bioR(lp[1] + 10), 'text-anchor': Math.abs(cx) < 0.3 ? 'middle' : cx > 0 ? 'start' : 'end' }, 'bd-label bd-an-note', T.steps[i]);
  }
  var names = [];
  T.stages.forEach(function (q, j) {
    var c = at(j), g = svgEl(root, 'g', { 'data-part': q[0] });
    svgEl(g, 'circle', { cx: bioR(c[0]), cy: bioR(c[1]), r: bioR(PR) }, 'bd-bio-plate');
    q[1](g, c, s, root);
    // 阶段名写在圈外侧（上方的写在上面，左右的写在两边），不和弧上的字、箭头撞
    var ta = (-90 + j * 360 / n) * Math.PI / 180, ca = Math.cos(ta), sa = Math.sin(ta), np = [c[0] + ca * (PR + 22 * s), c[1] + sa * (PR + 22 * s)];
    names.push(svgEl(root, 'text', { x: bioR(np[0]), y: bioR(np[1] + 11 + sa * 22), 'text-anchor': Math.abs(ca) < 0.3 ? 'middle' : ca > 0 ? 'start' : 'end' }, 'bd-label', q[0]));
    if (cur >= 0 && j !== cur) { g.classList.add('bd-dim'); names[j].classList.add('bd-dim'); }
  });
  var hi = hl.length ? hl : cur >= 0 ? [T.stages[cur][0]] : [];
  var box = [x - R - PR - 110 * s, y - R - PR - 60 - (opts.title ? 60 : 0), x + R + PR + 110 * s, y + R + PR + 60];
  var out = bioFinish(root, {}, { highlight: hi }, box);
  T.stages.forEach(function (q, j) { names[j].classList.add('bd-bio-part'); Object.defineProperty(out.parts[q[0]], 'label', { value: names[j] }); });
  if (opts.title) svgEl(root, 'text', { x: x, y: y - R - PR - 84, 'text-anchor': 'middle' }, 'bd-label bd-an-title', opts.title);
  if (opts.center !== false && cur >= 0) T.stages[cur][1](svgEl(root, 'g', {}), [x, y], s * 1.5, root);
  if (cur >= 0) out.phase = T.stages[cur][0];
  return out;
}

// 两种昆虫：各阶段 [名称, 画法(g, 中心, 缩放, root)]，steps 是第 i 段箭头旁写的字（第 i 阶段 → 下一阶段）
var CYCLE_TYPES = {
  silkworm: { stages: [['卵', cycSilkEgg], ['幼虫', cycLarva], ['蛹', cycPupa], ['成虫', cycMoth]], steps: ['孵化', '吐丝结茧', '羽化', '交尾、产卵'] },
  locust: { stages: [['卵', cycPod], ['若虫', cycNymph], ['成虫', cycLocust]], steps: ['孵化', '蜕皮 5 次', '交尾、产卵'] },
};
// 家蚕的卵：一小片扁圆形的卵，排列整齐
function cycSilkEgg(g, c, k) {
  [[-36, -18], [0, -18], [36, -18], [-54, 12], [-18, 12], [18, 12], [54, 12], [-36, 42], [0, 42], [36, 42]].forEach(function (p) {
    svgEl(g, 'ellipse', { cx: bioR(c[0] + p[0] * k), cy: bioR(c[1] + (p[1] - 12) * k), rx: bioR(15 * k), ry: bioR(12 * k) }, 'bd-an-silk-egg');
  });
}
// 家蚕的幼虫：侧视，头朝右。两端圆钝、粗细均匀的圆柱体（体长约 5 倍体宽），一节节的节线上下都碰到轮廓；
// 头小，在前端下方、画在身体轮廓里面；胸部三对短小的分节胸足，腹部四对圆垫状的腹足，末端一对尾足，背上靠后一个小尾角
function cycLarva(g, c, k) {
  var P = function (p) { return [c[0] + p[0] * k, c[1] + p[1] * k]; }, R = 17, x0 = -70, x1 = 54, i;
  // 腹足、尾足：圆垫，先画，身体压住上半
  [-8, -21, -34, -47, -76].forEach(function (xx) { var p = P([xx, R + 1]); svgEl(g, 'ellipse', { cx: bioR(p[0]), cy: bioR(p[1]), rx: bioR(6 * k), ry: bioR(5 * k) }, 'bd-an-silk-leg'); });
  // 胸足：两小节，向前下方
  var tl = '';
  [22, 32, 42].forEach(function (xx) { tl += bioPoly([P([xx, R - 2]), P([xx + 1, R + 5]), P([xx + 5, R + 9])]) + ' '; });
  svgEl(g, 'path', { d: tl }, 'bd-an-silk-tleg');
  svgEl(g, 'path', { d: bioPoly([P([-64, -R + 1]), P([-60, -R - 8]), P([-55, -R + 1])]) + ' Z' }, 'bd-an-silkworm');   // 尾角
  var a = P([x0, -R]), b = P([x1, -R]), d = P([x1, R]), e = P([x0, R]), rr = bioR(R * k);
  svgEl(g, 'path', { d: 'M ' + bioPt(a) + ' L ' + bioPt(b) + ' A ' + rr + ' ' + rr + ' 0 0 1 ' + bioPt(d) + ' L ' + bioPt(e) + ' A ' + rr + ' ' + rr + ' 0 0 1 ' + bioPt(a) + ' Z' }, 'bd-an-silkworm');
  var cut = '';
  for (i = 0; i < 11; i++) { var xx = x0 + 4 + i * 11.5; cut += 'M ' + bioPt(P([xx, -R])) + ' Q ' + bioPt(P([xx - 4, 0])) + ' ' + bioPt(P([xx, R])) + ' '; }
  svgEl(g, 'path', { d: cut }, 'bd-an-silk-line');
  var h = P([x1 + 6, 4]);
  svgEl(g, 'ellipse', { cx: bioR(h[0]), cy: bioR(h[1]), rx: bioR(9 * k), ry: bioR(10 * k) }, 'bd-an-silk-head');
}
// 蛹：茧剖开。茧是一层有厚度的壳（白色），壳里的空腔里一个蚕蛹，头朝右：头端圆钝、侧面可见翅芽的轮廓，腹部的节环集中在后半段、向尾端收尖
function cycPupa(g, c, k) {
  var P = function (p) { return [c[0] + p[0] * k, c[1] + p[1] * k]; };
  var ring = function (rx, ry) { var a = P([-rx, 0]), b = P([rx, 0]), sx = bioR(rx * k), sy = bioR(ry * k); return 'M ' + bioPt(a) + ' A ' + sx + ' ' + sy + ' 0 1 1 ' + bioPt(b) + ' A ' + sx + ' ' + sy + ' 0 1 1 ' + bioPt(a) + ' Z'; };
  // 壳厚约 16，空腔刚好容下蛹
  svgEl(g, 'path', { d: ring(86, 50) + ' ' + ring(68, 33), 'fill-rule': 'evenodd' }, 'bd-an-cocoon');
  svgEl(g, 'path', { d: ring(68, 33) }, 'bd-an-cocoon-in');
  var body = [[60, -1], [56, -15], [42, -25], [18, -28], [-8, -25], [-30, -19], [-48, -10], [-62, 0], [-48, 9], [-30, 16], [-6, 23], [20, 27], [44, 22], [57, 12]].map(function (p) { return P([p[0] * 1.02, p[1] * 1.02]); });
  svgEl(g, 'path', { d: bioCurve(body, true) }, 'bd-an-pupa');
  var rings = '';
  [[-6, -25, 23], [-18, -22, 20], [-30, -19, 16], [-42, -13, 12]].forEach(function (q) { rings += 'M ' + bioPt(P([q[0] + 2, q[1] + 1])) + ' Q ' + bioPt(P([q[0] - 4, 0])) + ' ' + bioPt(P([q[0] + 2, q[2] - 1])) + ' '; });
  svgEl(g, 'path', { d: rings }, 'bd-an-pupa-line');
  // 翅芽：从头后沿体侧向后下方，到腹面；头和胸之间一道弧
  svgEl(g, 'path', { d: 'M ' + bioPt(P([38, -25])) + ' Q ' + bioPt(P([10, -4])) + ' ' + bioPt(P([8, 25])) + ' M ' + bioPt(P([50, -18])) + ' Q ' + bioPt(P([43, 0])) + ' ' + bioPt(P([50, 17])) }, 'bd-an-pupa-line');
}
// 成虫（蚕蛾）：背视，白色。身体粗短、多毛（胸部外缘一圈短毛），翅相对身体小，前翅顶端略呈钩状；一对羽状触角
function cycMoth(g, c, k) {
  var P = function (p) { return [c[0] + p[0] * k, c[1] + p[1] * k]; }, M = function (p) { return [c[0] - p[0] * k, c[1] + p[1] * k]; };
  var fw = [[12, -30], [34, -42], [58, -48], [72, -46], [69, -40], [63, -32], [61, -20], [44, -10], [16, -10]], hw = [[14, -8], [40, -8], [56, 4], [52, 22], [32, 30], [14, 20]];
  [P, M].forEach(function (Q) {
    svgEl(g, 'path', { d: bioCurve(hw.map(Q), true) }, 'bd-an-moth');
    svgEl(g, 'path', { d: bioCurve(fw.map(Q), true) }, 'bd-an-moth');
    svgEl(g, 'path', { d: bioCurve([[30, -38], [40, -26], [38, -14]].map(Q), false) + ' ' + bioCurve([[30, -2], [38, 10], [34, 22]].map(Q), false) }, 'bd-an-moth-line');
    var ant = [[5, -50], [14, -64], [30, -72]].map(Q), comb = '', line = bioMeasure(bioSample(ant, false, 4));
    for (var i = 1; i <= 6; i++) { var q = bioAt(line, i / 7), ca = Math.cos(q.angle - 1.1), sa = Math.sin(q.angle - 1.1); comb += 'M ' + bioPt(q.p) + ' l ' + bioR(ca * 7 * k) + ' ' + bioR(sa * 7 * k) + ' '; }
    svgEl(g, 'path', { d: bioCurve(ant, false) + ' ' + comb }, 'bd-an-moth-ant');
  });
  // 腹部粗短，节间几道弧
  svgEl(g, 'ellipse', { cx: c[0], cy: bioR(c[1] + 18 * k), rx: bioR(17 * k), ry: bioR(30 * k) }, 'bd-an-moth-body');
  var seg = '';
  [8, 20, 32].forEach(function (yy) { var w = yy > 30 ? 13 : 16; seg += 'M ' + bioPt(P([-w, yy])) + ' Q ' + bioPt(P([0, yy + 5])) + ' ' + bioPt(P([w, yy])) + ' '; });
  svgEl(g, 'path', { d: seg }, 'bd-an-moth-line');
  // 胸部：外缘一圈短毛（小圆齿）
  var fur = '', n = 14, F = function (t, r) { return P([Math.cos(t) * r * 0.95, -22 + Math.sin(t) * r]); };
  for (var j = 0; j < n; j++) { var t0 = Math.PI * 2 * j / n, t1 = Math.PI * 2 * (j + 1) / n; fur += (j ? ' ' : 'M ' + bioPt(F(t0, 18))) + ' Q ' + bioPt(F((t0 + t1) / 2, 24)) + ' ' + bioPt(F(t1, 18)); }
  svgEl(g, 'path', { d: fur + ' Z' }, 'bd-an-moth-body');
  svgEl(g, 'circle', { cx: c[0], cy: bioR(c[1] - 46 * k), r: bioR(10 * k) }, 'bd-an-moth-body');
}
// 蝗虫的卵：土里的卵囊，里面一排排长圆形的黄色卵
function cycPod(g, c, k) {
  var tr = 'rotate(-24 ' + bioR(c[0]) + ' ' + bioR(c[1]) + ')';
  svgEl(g, 'ellipse', { cx: c[0], cy: c[1], rx: bioR(74 * k), ry: bioR(30 * k), transform: tr }, 'bd-an-pod');
  var eg = svgEl(g, 'g', { transform: tr });
  for (var i = 0; i < 5; i++) [-1, 1].forEach(function (d) {
    svgEl(eg, 'ellipse', { cx: bioR(c[0] + (-48 + i * 24) * k), cy: bioR(c[1] + d * 10 * k), rx: bioR(11 * k), ry: bioR(7 * k) }, 'bd-an-locust-egg');
  });
}
// 若虫、成虫：用 insect() 的蝗虫。若虫没有翅、只有翅芽，身体明显小（约成虫的 0.55 倍），头相对身体大
function cycNymph(g, c, k, root) { cycQuiet(insect(g, c[0] - 6 * k, c[1] + 6 * k, { scale: 0.12 * k, wings: false })); }
function cycLocust(g, c, k, root) { cycQuiet(insect(g, c[0] + 4 * k, c[1] + 10 * k, { scale: 0.215 * k })); }
// 嵌进别的图里的小图：去掉它的结构登记，只留外形
function cycQuiet(out) { Object.keys(out.parts).forEach(function (n) { out.parts[n].els.forEach(function (e) { e.removeAttribute('data-part'); e.classList.remove('bd-bio-part'); }); }); }

// 鸡卵的结构：人教版八下「观察鸡卵的结构」。(x, y) 是卵的中心。
// opts = { view（'section' 纵剖结构图，默认：钝端朝右，scale 1 时约 640×470；
//                'shell' 第 1 步，整枚鸡卵竖放、钝端朝上；'open' 第 2 步，敲开钝端、除去卵壳和外壳膜，看到气室；
//                'dish' 第 3 步，剪破内壳膜，卵白和卵黄倒进培养皿，俯视，scale 1 时约 600×600）, 以及共用 opts }。
// 结构（section）：卵壳、卵壳膜、气室、卵白、卵黄、卵黄膜、胚盘、系带。labels 为 true 时照教材：卵黄、胚盘、卵白在上方，卵壳膜、卵壳、系带在左，气室、卵黄膜在右。
// shell：卵壳；open：卵壳、卵壳膜（内壳膜）、气室；dish：卵白、卵黄、卵黄膜、胚盘、系带。另返回 disc（胚盘中心，讲「将来发育成雏鸟」时放光圈）。
function egg(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, view = opts.view || 'section';
  var root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {}, top = [], box, disc;
  if (view === 'dish') {
    disc = eggDish(g, A);
    box = [-300, -300, 300, 300];
  } else if (view === 'shell' || view === 'open') {
    eggUpright(g, A, view === 'open');
    box = [-180, -250, 180, 240];
  } else {
    disc = eggSection(g, A);
    top = ['卵黄', '胚盘', '卵白'].map(function (n) { return { name: n, at: A[n], x: A[n][0] }; });   // 名称在结构正上方，引线竖直
    box = [-322, -236, 322, 236];
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {}, k;
  for (k in A) anchors[k] = P(A[k]);
  var sides = { '卵壳膜': 'left', '卵壳': 'left', '系带': 'left', '气室': 'right', '卵黄膜': 'right' };
  if (view === 'dish') sides = { '系带': 'left', '卵黄膜': 'left', '卵黄': 'right', '胚盘': 'right', '卵白': 'right' };
  var bx = [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s];
  var out = animFinish(root, anchors, opts, bx, sides, top.map(function (q) { return { name: q.name, at: P(q.at), x: x + q.x * s, y: bx[1] - 56 }; }));
  if (disc) out.disc = P(disc);
  return out;
}

// 卵的外形：长轴 2a、短轴 2b，k > 0 时 +x 一端（钝端）宽。t 是参数角，返回 [x, y]。
function eggAt(a, b, k, t) { return [a * Math.cos(t), b * Math.sin(t) * (1 + k * Math.cos(t))]; }
function eggPath(a, b, k, t0, t1, n) {
  var pts = [];
  for (var i = 0; i <= n; i++) pts.push(eggAt(a, b, k, t0 + (t1 - t0) * i / n));
  return pts;
}

// 纵剖：卵壳（厚 20）→ 卵壳膜（白色一层，厚 10，到钝端分成内外两层，中间是气室）→ 卵白 → 卵黄（外面一层卵黄膜，顶上是胚盘），卵黄两端各一条系带。
function eggSection(g, A) {
  var a = 320, b = 228, k = 0.14, T = 0.5, sh = 20, mb = 10;   // k：钝端（右）比尖端宽，照教材量两端的曲率
  var full = function (d) { return bioCurve(eggPath(a - d, b - d, k, 0, Math.PI * 2, 72).slice(0, -1), true); };
  // 钝端：内壳膜在 ±T 处离开外壳膜，向里弯成一道弧，弧和外壳膜之间是气室
  var ring = function (d) { return eggPath(a - d, b - d, k, T, Math.PI * 2 - T, 60); };
  var bow = function (d, pull) { var p = eggAt(a - d, b - d, k, -T); return ' Q ' + bioPt([p[0] - pull, 0]) + ' ' + bioPt(eggAt(a - d, b - d, k, T)) + ' Z'; };
  var shell = svgEl(g, 'g', { 'data-part': '卵壳' });
  svgEl(shell, 'path', { d: full(0) + ' ' + full(sh), 'fill-rule': 'evenodd' }, 'bd-an-shell');
  var mem = svgEl(g, 'g', { 'data-part': '卵壳膜' });
  svgEl(mem, 'path', { d: full(sh) }, 'bd-an-membrane');
  var air = svgEl(g, 'g', { 'data-part': '气室' }), ia = eggPath(a - sh - mb, b - sh - mb, k, -T, T, 18);
  svgEl(air, 'path', { d: bioCurve(ia, false) + ' Q ' + bioPt([ia[0][0] - 56, 0]) + ' ' + bioPt(ia[0]) + ' Z' }, 'bd-an-air');
  // 卵白：内壳膜（白色一层，厚 mb）里面
  var wh = svgEl(g, 'g', { 'data-part': '卵白' });
  svgEl(wh, 'path', { d: bioCurve(ring(sh + mb), false) + bow(sh + mb, 56 + 2 * mb) }, 'bd-an-albumen');
  // 系带：卵黄两端各一条拧成绳状的白色带子，伸向卵的两端，一节节斜向排列表示扭转
  var yc = [0, -8], yr = 138, cg = svgEl(g, 'g', { 'data-part': '系带' });
  animRope(cg, [-yr - 2, yc[1]], [-250, yc[1]], 13, 7);
  animRope(cg, [yr + 2, yc[1]], [208, yc[1]], 13, 5);
  // 卵黄：外面一圈淡色的卵黄膜，顶上贴着乳白色的胚盘
  var vm = svgEl(g, 'g', { 'data-part': '卵黄膜' });
  svgEl(vm, 'circle', { cx: yc[0], cy: yc[1], r: yr + 6 }, 'bd-an-vm');
  var yk = svgEl(g, 'g', { 'data-part': '卵黄' });
  svgEl(yk, 'circle', { cx: yc[0], cy: yc[1], r: yr }, 'bd-an-yolk');
  var dg = svgEl(g, 'g', { 'data-part': '胚盘' }), dc = [4, yc[1] - yr + 4];
  svgEl(dg, 'path', { d: 'M ' + bioPt([dc[0] - 26, dc[1] - 1]) + ' Q ' + bioPt([dc[0], dc[1] - 16]) + ' ' + bioPt([dc[0] + 26, dc[1] - 1]) + ' Q ' + bioPt([dc[0], dc[1] + 12]) + ' ' + bioPt([dc[0] - 26, dc[1] - 1]) + ' Z' }, 'bd-an-disc');
  shine(g, bioCurve(eggPath(a - 10, b - 10, k, -2.55, -2.0, 6), false), 5);
  svgEl(g, 'path', { d: full(0) }, 'bd-ink');
  var at = function (d, t) { return eggAt(a - d, b - d, k, t); };
  A['卵壳'] = at(sh / 2, -2.75); A['卵壳膜'] = at(sh + mb / 2, -2.3); A['系带'] = [-206, yc[1]];
  A['气室'] = [a - sh - mb - 22, 0]; A['卵黄膜'] = [yc[0] + (yr + 3) * 0.72, yc[1] + (yr + 3) * 0.69];
  A['卵黄'] = [-112, yc[1] - 32]; A['胚盘'] = [dc[0], dc[1] - 2]; A['卵白'] = [196, -92];
  return dc;
}

// 竖放的鸡卵（钝端朝上）。open 为真时钝端的卵壳和外壳膜已除去：破口边缘参差，里面是浅浅的气室，底是白色的内壳膜。
function eggUpright(g, A, open) {
  var a = 228, b = 162, k = 0.14;
  var out = eggPath(a, b, k, 0, Math.PI * 2, 72).slice(0, -1).map(function (p) { return [p[1], -p[0]]; });   // 钝端转到上方
  var shell = svgEl(g, 'g', { 'data-part': '卵壳' }), d = bioCurve(out, true);
  if (!open) {
    svgEl(shell, 'path', { d: d }, 'bd-an-shell');
    svgEl(g, 'path', { d: d }, 'bd-ink');
    shine(g, bioCurve([[-118, -96], [-138, -30], [-136, 30]], false), 7);
    A['卵壳'] = [120, 40]; A['卵壳.左'] = [-120, 40];
    return;
  }
  // 破口在 y = cut，口沿是扁椭圆（rx = 该处卵的半宽，ry = 26）。口里：卵壳内面 → 气室 → 底上的内壳膜；卵壳只留口沿前半圈以下的部分，前半圈参差起伏
  var cut = -150, w = 0, ry = 32, i;
  out.forEach(function (p) { if (Math.abs(p[1] - cut) < 12) w = Math.max(w, Math.abs(p[0])); });
  w -= 2;
  var mem = svgEl(g, 'g', { 'data-part': '卵壳膜' }), air = svgEl(g, 'g', { 'data-part': '气室' });
  // 口沿里面一圈白色的卵壳膜（贴着卵壳内面），膜下方是气室的空腔
  svgEl(mem, 'ellipse', { cx: 0, cy: cut, rx: w, ry: ry }, 'bd-an-membrane-in');
  svgEl(air, 'ellipse', { cx: 0, cy: cut + 3, rx: w - 14, ry: ry - 9 }, 'bd-an-air bd-an-air-hole');
  var front = [];
  var jag = [0, 4, -1, 5, 1, 3, -1, 5, 0, 4, 1, 6, -1, 3, 1, 5, 0];
  for (i = 0; i <= 16; i++) { var t = Math.PI * i / 16, j = jag[i]; front.push([-w * Math.cos(t), cut + (ry + j) * Math.sin(t)]); }
  var id = bioUid('bd-an-clip'), rim = bioPoly(front);
  svgEl(svgEl(g, 'clipPath', { id: id }), 'path', { d: rim + ' H 300 V 260 H -300 V ' + cut + ' Z' });
  svgEl(shell, 'path', { d: d, 'clip-path': 'url(#' + id + ')' }, 'bd-an-shell');
  svgEl(g, 'path', { d: d, 'clip-path': 'url(#' + id + ')' }, 'bd-ink');
  svgEl(g, 'path', { d: rim }, 'bd-ink');
  shine(g, bioCurve([[-118, -66], [-138, -10], [-136, 40]], false), 7);
  A['卵壳'] = [130, 60]; A['卵壳.左'] = [-130, 60]; A['卵壳膜'] = [w - 6, cut]; A['卵壳膜.左'] = [-(w - 6), cut];
  A['气室'] = [-(w - 48), cut + 4]; A['气室.右'] = [w - 48, cut + 4];
}

// 倒进培养皿（俯视）：卵白摊开，卵黄在中间、上面一个乳白色小圆点是胚盘，卵黄两侧各一条系带
function eggDish(g, A) {
  svgEl(g, 'circle', { r: 296 }, 'bd-glass-fill');
  var wh = svgEl(g, 'g', { 'data-part': '卵白' }), blob = [];
  for (var i = 0; i < 24; i++) {
    var t = i / 24 * Math.PI * 2, r = 226 + 14 * Math.cos(2 * t + 0.6) + 8 * Math.cos(3 * t);
    blob.push([r * Math.cos(t) * 1.04, r * Math.sin(t) * 0.94]);
  }
  svgEl(wh, 'path', { d: bioCurve(blob, true) }, 'bd-an-albumen-ink');
  var cg = svgEl(g, 'g', { 'data-part': '系带' });
  animRope(cg, [-110, 0], [-200, 6], 11, 6);
  animRope(cg, [110, 0], [196, -8], 11, 6);
  var vm = svgEl(g, 'g', { 'data-part': '卵黄膜' });
  svgEl(vm, 'circle', { r: 112 }, 'bd-an-vm');
  var yk = svgEl(g, 'g', { 'data-part': '卵黄' });
  svgEl(yk, 'circle', { r: 106 }, 'bd-an-yolk');
  var dg = svgEl(g, 'g', { 'data-part': '胚盘' });
  svgEl(dg, 'circle', { cx: 22, cy: -26, r: 15 }, 'bd-an-disc');
  svgEl(g, 'circle', { r: 296 }, 'bd-glass');
  svgEl(g, 'circle', { r: 282 }, 'bd-an-dish-rim');
  shine(g, 'M -250 -100 A 270 270 0 0 1 -120 -238', 7);
  A['卵白'] = [150, 120]; A['卵黄'] = [-30, 40]; A['胚盘'] = [22, -26]; A['系带'] = [-160, 0]; A['卵黄膜'] = [-78, -76];
  return [22, -26];
}

// 遗传图解：人教版八下图 7-13「生殖过程中染色体的变化」、「想一想，议一议」（AA × aa）和第四节练习 2（性别遗传）。
// 从左到右四列：亲代的体细胞（一对染色体，上面一对基因）→ 产生精子、卵细胞（只有成对基因中的一个）→ 精子和卵细胞随机结合成受精卵 → 子代的性状。
// 父方的线蓝色、母方的线橙色（照练习 2），染色体按来自哪一方填同样的颜色。(x, y) 是图中心，scale 1 时约 1000×640，打开 draws 时下方再加约 120 高的统计条。
// opts = { trait（'pea' 豌豆的高茎、矮茎，基因 D、d；'tongue' 能不能卷舌，A、a；'sex' 性别，性染色体 X、Y）,
//          parents（[父方, 母方] 的基因组成，默认 pea ['Dd', 'Dd']、tongue ['AA', 'aa']、sex ['XY', 'XX']）,
//          blanks（这几列的字母和性状换成空白框，做填图：'亲代' / '生殖细胞' / '受精卵' / '子代'）,
//          draws（模拟实验「精子与卵细胞随机结合」抽取的次数：按固定的随机序列抽，图下方画累计的子代个数，最后一次抽到的那对连线亮起；不写不画）,
//          以及共用 opts（scale、highlight；labels 不用：列名写在各列上方） }。
// 结构：亲代、生殖细胞、受精卵、子代（各是一列）。另返回 zygotes（受精卵的基因组成，按父方 × 母方的生殖细胞排列，每种结合机会相等）、
// ratio（{ 性状: 份数 }，如 { 高茎: 3, 矮茎: 1 }）、tally（draws 时：{ 性状: 抽到的次数 }）。
function geneticCross(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, trait = GENE_TRAITS[opts.trait] ? opts.trait : 'pea', T = GENE_TRAITS[trait];
  var par = (opts.parents || T.parents).map(function (p, i) { return geneSplit(p, T, i); });
  var blank = opts.blanks || [], root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var gam = par.map(function (p) { return p.filter(function (q, i) { return p.indexOf(q) === i; }); });
  var zy = [], zsrc = [];   // zsrc：受精卵里每条染色体来自哪一方（0 父方，1 母方）
  gam[0].forEach(function (a) { gam[1].forEach(function (b) { var q = geneOrder([a, b], T); zy.push(q); zsrc.push(q[0] === a ? [0, 1] : [1, 0]); }); });
  var X = [-520, -120, 150, 400], R = 70, sp = Math.min(150, 520 / Math.max(1, zy.length - 1)), ZY = zy.map(function (q, i) { return (i - (zy.length - 1) / 2) * sp; });
  var GY = [-150, 150].map(function (c, k) { return gam[k].map(function (q, i) { return c + (i - (gam[k].length - 1) / 2) * 118; }); });
  // 模拟实验：固定的随机序列，次数相同时结果相同，次数增加时接着往下抽
  var draws = Math.max(0, Math.floor(+opts.draws || 0)), tally = null, last = null;
  if (opts.draws != null) {
    var rnd = humRand(7), names = {};
    zy.forEach(function (q) { names[T.look(q).n] = 0; });
    tally = names;
    for (var d = 0; d < draws; d++) {
      var i0 = Math.floor(rnd() * par[0].length), j0 = Math.floor(rnd() * par[1].length);
      last = [gam[0].indexOf(par[0][i0]), gam[1].indexOf(par[1][j0])];
      tally[T.look(geneOrder([par[0][i0], par[1][j0]], T)).n]++;
    }
  }
  var cols = ['亲代', '生殖细胞', '受精卵', '子代'].map(function (n) { return svgEl(g, 'g', { 'data-part': n }); }), heads = [];
  // 连线在最下层：亲代 → 生殖细胞（分叉，线上写「产生精子」「产生卵细胞」），生殖细胞 → 受精卵（交叉），受精卵 → 子代
  var lines = svgEl(g, 'g', {});
  [0, 1].forEach(function (k) {
    var py = k ? 150 : -150, fork = X[1] - 160, cls = k ? 'bd-an-line-m' : 'bd-an-line-f';
    svgEl(lines, 'path', { d: 'M ' + (X[0] + R) + ' ' + py + ' H ' + fork }, cls);
    GY[k].forEach(function (gy) { geneArrow(lines, [fork, py], [X[1] - (k ? 62 : 96), gy], cls); });
    svgEl(lines, 'text', { x: (X[0] + R + fork) / 2, y: py - 14, 'text-anchor': 'middle' }, 'bd-label bd-an-note', k ? '产生卵细胞' : '产生精子');
  });
  zy.forEach(function (q, n) {
    var i = Math.floor(n / gam[1].length), j = n % gam[1].length, on = last && last[0] === i && last[1] === j;
    geneArrow(lines, [X[1] + 56, GY[0][i]], [X[2] - 66, ZY[n] - 8], 'bd-an-line-f' + (on ? ' bd-an-line-on' : ''));
    geneArrow(lines, [X[1] + 56, GY[1][j]], [X[2] - 66, ZY[n] + 8], 'bd-an-line-m' + (on ? ' bd-an-line-on' : ''));
    geneArrow(lines, [X[2] + 66, ZY[n]], [X[3] - 76, ZY[n]], 'bd-an-line');
  });
  // 亲代：体细胞里一对染色体，下面写是谁、什么性状
  par.forEach(function (p, k) {
    var c = [X[0], k ? 150 : -150], hide = blank.indexOf('亲代') >= 0;
    svgEl(cols[0], 'circle', { cx: c[0], cy: c[1], r: R }, k ? 'bd-an-cell-m' : 'bd-an-cell-f');
    geneChromos(cols[0], c, p, T, 74, hide, [k, k]);
    var who = trait === 'sex' ? (k ? '母亲' : '父亲') : (k ? '母方' : '父方') + (hide ? '' : '（' + T.look(geneOrder(p, T)).n + '）');
    svgEl(cols[0], 'text', { x: c[0], y: c[1] + R + 38, 'text-anchor': 'middle' }, 'bd-label bd-an-note', who);
  });
  // 生殖细胞：各带成对基因中的一个。卵细胞是大的圆（直径 100）；精子小，梨形的头（长约卵细胞直径的 1/3）里一条染色体，后面一条长尾，字母写在头的右边
  gam.forEach(function (list, k) {
    list.forEach(function (q, i) {
      var c = [X[1], GY[k][i]], hide = blank.indexOf('生殖细胞') >= 0, x0 = c[0], y0 = c[1];
      if (k === 0) {
        svgEl(cols[1], 'path', { d: 'M ' + (x0 - 14) + ' ' + y0 + ' c -9 -8 -14 8 -22 0 s -14 8 -22 0 s -14 8 -22 0 s -10 6 -16 0' }, 'bd-an-tail');
        svgEl(cols[1], 'path', { d: 'M ' + (x0 - 16) + ' ' + y0 + ' C ' + (x0 - 14) + ' ' + (y0 - 9) + ' ' + (x0 - 2) + ' ' + (y0 - 14) + ' ' + (x0 + 6) + ' ' + (y0 - 14) + ' C ' + (x0 + 16) + ' ' + (y0 - 14) + ' ' + (x0 + 22) + ' ' + (y0 - 7) + ' ' + (x0 + 22) + ' ' + y0 + ' C ' + (x0 + 22) + ' ' + (y0 + 7) + ' ' + (x0 + 16) + ' ' + (y0 + 14) + ' ' + (x0 + 6) + ' ' + (y0 + 14) + ' C ' + (x0 - 2) + ' ' + (y0 + 14) + ' ' + (x0 - 14) + ' ' + (y0 + 9) + ' ' + (x0 - 16) + ' ' + y0 + ' Z' }, 'bd-an-cell-f');
        geneChromos(cols[1], c, [q], T, 18, hide, [0], { w: 8, dx: 5, tx: x0 + 40 });
      } else {
        svgEl(cols[1], 'circle', { cx: x0, cy: y0, r: 50 }, 'bd-an-cell-m');
        geneChromos(cols[1], c, [q], T, 44, hide, [1]);
      }
    });
  });
  // 受精卵：又成对
  zy.forEach(function (q, n) {
    var c = [X[2], ZY[n]];
    svgEl(cols[2], 'circle', { cx: c[0], cy: c[1], r: 62 }, 'bd-an-zygote');
    geneChromos(cols[2], c, q, T, 64, blank.indexOf('受精卵') >= 0, zsrc[n]);
  });
  // 子代：性状的小图和名称
  zy.forEach(function (q, n) {
    var c = [X[3] + 40, ZY[n]], look = T.look(q);
    if (blank.indexOf('子代') >= 0) {
      svgEl(cols[3], 'rect', { x: c[0] - 64, y: c[1] - 24, width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
      return;
    }
    T.draw(cols[3], [c[0] - 30, c[1]], look.v, sp / 150);
    svgEl(cols[3], 'text', { x: c[0] + 22, y: c[1] + 11 }, 'bd-label', look.n);
  });
  ['亲代', '生殖细胞', '受精卵', '子代'].forEach(function (n, i) { heads.push(svgEl(g, 'text', { x: i === 3 ? X[3] + 40 : X[i], y: -330, 'text-anchor': 'middle' }, 'bd-label bd-an-head', n)); });
  var ratio = {};
  zy.forEach(function (q) { var n = T.look(q).n; ratio[n] = (ratio[n] || 0) + 1; });
  // 统计条：每种子代一行，长度按抽到的次数
  var h = 330;
  if (tally) {
    var keys = Object.keys(tally), tg = svgEl(g, 'g', {});
    svgEl(tg, 'text', { x: X[1] - 20, y: h + 10 }, 'bd-label bd-an-note', '模拟抽取 ' + draws + ' 次');
    keys.forEach(function (n, i) {
      var yy = h + 50 + i * 44, w = draws ? 520 * tally[n] / draws : 0;
      svgEl(tg, 'text', { x: X[1] - 40, y: yy + 10, 'text-anchor': 'end' }, 'bd-label bd-an-note', n);
      svgEl(tg, 'rect', { x: X[1] - 20, y: yy - 14, width: 520, height: 28, rx: 6 }, 'bd-an-bar-back');
      if (w > 0) svgEl(tg, 'rect', { x: X[1] - 20, y: yy - 14, width: bioR(w), height: 28, rx: 6 }, 'bd-an-bar');
      svgEl(tg, 'text', { x: X[1] + 516, y: yy + 10 }, 'bd-label bd-an-note', String(tally[n]));
    });
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  ['亲代', '生殖细胞', '受精卵', '子代'].forEach(function (n, i) { anchors[n] = P([i === 3 ? X[3] + 40 : X[i], -340]); });
  var b0 = P([X[0] - R - 10, -360]), b1 = P([X[3] + 200, tally ? h + 60 + Object.keys(tally).length * 44 : 290]);
  var out = bioFinish(root, anchors, { highlight: opts.highlight }, [b0[0], b0[1], b1[0], b1[1]]);
  ['亲代', '生殖细胞', '受精卵', '子代'].forEach(function (n, i) {
    heads[i].classList.add('bd-bio-part');
    if ((opts.highlight || []).indexOf(n) >= 0) heads[i].classList.add('bd-an-head-on');
    Object.defineProperty(out.parts[n], 'label', { value: heads[i] });
  });
  out.zygotes = zy.map(function (q) { return q.join(''); });
  out.ratio = ratio;
  if (tally) out.tally = tally;
  return out;
}

// 三种性状：基因字母、默认亲代、由基因组成定性状（look 返回 { n: 名称, v: 小图的样子 }）、子代小图
var GENE_TRAITS = {
  pea: { big: 'D', parents: ['Dd', 'Dd'], look: function (q) { return q.indexOf('D') >= 0 ? { n: '高茎', v: 1 } : { n: '矮茎', v: 0 }; }, draw: genePea },
  tongue: { big: 'A', parents: ['AA', 'aa'], look: function (q) { return q.indexOf('A') >= 0 ? { n: '能卷舌', v: 1 } : { n: '不能卷舌', v: 0 }; }, draw: geneTongue },
  sex: { big: 'X', parents: ['XY', 'XX'], look: function (q) { return q.indexOf('Y') >= 0 ? { n: '男孩', v: 1 } : { n: '女孩', v: 0 }; }, draw: geneKid },
};
// 'Dd' → ['D', 'd']；写错或不是两个字母时用默认值
function geneSplit(p, T, i) {
  var q = String(p || '').replace(/\s/g, '').split('');
  var ok = T.big === 'X' ? q.length === 2 && q.every(function (c) { return c === 'X' || c === 'Y'; }) : q.length === 2 && q.every(function (c) { return c.toUpperCase() === T.big; });
  return ok ? q : T.parents[i].split('');
}
// 显性在前（Dd，不写 dD），性染色体 X 在前
function geneOrder(q, T) { return q.slice().sort(function (a, b) { return T.big === 'X' ? (a === 'X' ? -1 : 1) - (b === 'X' ? -1 : 1) : (a === T.big ? -1 : 1) - (b === T.big ? -1 : 1); }); }

// 细胞里的染色体：每条一根圆头的竖条，上面一道横带是基因的位置，字母写在竖条外侧、和竖条隔开固定的间距。Y 染色体短一些。hide 时字母换成空白框。
// src 是每条染色体的来源（0 父方，蓝；1 母方，橙）。o = { w（竖条宽，默认 16）, dx（只有一条时竖条相对 c 的横向位置，默认 −12）, tx（只有一条时字母中心的横坐标） }
function geneChromos(g, c, q, T, h, hide, src, o) {
  o = o || {};
  var w = o.w || 16, gap = 7, half = 12;   // half：字母半宽
  q.forEach(function (gene, i) {
    var one = q.length === 1, side = one ? 1 : i ? 1 : -1, cx = c[0] + (one ? (o.dx == null ? -12 : o.dx) : side * 14), hh = gene === 'Y' ? h * 0.62 : h, y0 = c[1] - hh / 2;
    svgEl(g, 'rect', { x: cx - w / 2, y: bioR(y0), width: w, height: bioR(hh), rx: w / 2 }, 'bd-an-chromo ' + (src[i] ? 'bd-an-chromo-m' : 'bd-an-chromo-f'));
    svgEl(g, 'rect', { x: cx - w / 2, y: bioR(y0 + hh * 0.3), width: w, height: bioR(Math.max(4, w * 0.44)) }, 'bd-an-locus');
    var tx = one && o.tx != null ? o.tx : cx + side * (w / 2 + gap + half);
    if (hide) svgEl(g, 'rect', { x: tx - 11, y: c[1] - 17, width: 22, height: 34, rx: 5 }, 'bd-an-blank');
    else svgEl(g, 'text', { x: tx, y: c[1] + 12, 'text-anchor': 'middle' }, 'bd-an-gene', gene);
  });
}
// 带箭头的连线
function geneArrow(g, a, b, cls) {
  var ang = Math.atan2(b[1] - a[1], b[0] - a[0]), c = Math.cos(ang), si = Math.sin(ang), e = [b[0] - c * 14, b[1] - si * 14];
  svgEl(g, 'path', { d: 'M ' + bioPt(a) + ' L ' + bioPt(e) }, cls);
  svgEl(g, 'path', { d: bioPoly([b, [e[0] + si * 9, e[1] - c * 9], [e[0] - si * 9, e[1] + c * 9]]) + ' Z' }, cls + ' bd-an-head-tip');
}
// 豌豆植株（图 7-16）：v 为 1 高茎、0 矮茎。c 是植株中心，k 缩放。茎在节上略折，每节一片羽状复叶（两对小叶、顶端一条卷须），顶上一朵蝶形花。
// 高茎、矮茎节数一样，矮茎只是节间短、叶密
function genePea(g, c, v, k) {
  var P = function (x, y) { return [c[0] + x * k, c[1] + y * k]; }, base = 62, step = v ? 27 : 10, n = 4, i;
  svgEl(g, 'path', { d: 'M ' + bioPt(P(-26, base)) + ' H ' + bioR(c[0] + 26 * k) }, 'bd-an-soil');
  var nodes = [[0, base]];
  for (i = 1; i <= n; i++) nodes.push([i % 2 ? 2 : -2, base - step * i]);
  var top = [0, base - step * n - 12];
  svgEl(g, 'path', { d: bioPoly(nodes.concat([top]).map(function (p) { return P(p[0], p[1]); })) }, 'bd-an-stem');
  var leaves = '', curls = '';
  nodes.slice(1).forEach(function (p, j) {
    var d = j % 2 ? 1 : -1, end = [p[0] + d * 24, p[1] - 9], ux = (end[0] - p[0]) / 25.6, uy = (end[1] - p[1]) / 25.6;
    leaves += 'M ' + bioPt(P(p[0], p[1])) + ' L ' + bioPt(P(end[0], end[1])) + ' ';
    [0.42, 0.8].forEach(function (u) {
      var q = [p[0] + (end[0] - p[0]) * u, p[1] + (end[1] - p[1]) * u], ang = Math.atan2(uy, ux) * 180 / Math.PI;
      [-1, 1].forEach(function (s2) {
        var lc = P(q[0] - uy * 5 * s2, q[1] + ux * 5 * s2);
        svgEl(g, 'ellipse', { cx: bioR(lc[0]), cy: bioR(lc[1]), rx: bioR(5.5 * k), ry: bioR(3.4 * k), transform: 'rotate(' + bioR(ang + s2 * 40) + ' ' + bioR(lc[0]) + ' ' + bioR(lc[1]) + ')' }, 'bd-an-leaf');
      });
    });
    var e1 = P(end[0] + d * 6, end[1] - 4);
    curls += 'M ' + bioPt(P(end[0], end[1])) + ' Q ' + bioPt(P(end[0] + d * 6, end[1] + 2)) + ' ' + bioPt(e1) + ' q ' + bioR(d * 3 * k) + ' ' + bioR(-5 * k) + ' ' + bioR(-d * 2 * k) + ' ' + bioR(-6 * k) + ' ';
  });
  svgEl(g, 'path', { d: leaves }, 'bd-an-petiole');
  svgEl(g, 'path', { d: curls }, 'bd-an-tendril');
  // 顶上：一条卷须和一朵蝶形花（大的旗瓣在上，翼瓣、龙骨瓣在下）
  var tp = P(top[0], top[1]), fl = P(top[0] + 7, top[1] - 6);
  svgEl(g, 'path', { d: 'M ' + bioPt(tp) + ' q ' + bioR(-6 * k) + ' ' + bioR(-4 * k) + ' ' + bioR(-5 * k) + ' ' + bioR(-10 * k) + ' q ' + bioR(4 * k) + ' ' + bioR(-3 * k) + ' ' + bioR(5 * k) + ' ' + bioR(1 * k) }, 'bd-an-tendril');
  svgEl(g, 'path', { d: 'M ' + bioPt(tp) + ' L ' + bioPt(fl) }, 'bd-an-petiole');
  svgEl(g, 'ellipse', { cx: bioR(fl[0] + 3 * k), cy: bioR(fl[1] + 3 * k), rx: bioR(6 * k), ry: bioR(3.5 * k), transform: 'rotate(20 ' + bioR(fl[0] + 3 * k) + ' ' + bioR(fl[1] + 3 * k) + ')' }, 'bd-an-pea-flower');
  svgEl(g, 'path', { d: 'M ' + bioPt([fl[0] - 2 * k, fl[1] + 2 * k]) + ' C ' + bioPt([fl[0] - 6 * k, fl[1] - 8 * k]) + ' ' + bioPt([fl[0] + 6 * k, fl[1] - 14 * k]) + ' ' + bioPt([fl[0] + 10 * k, fl[1] - 6 * k]) + ' Q ' + bioPt([fl[0] + 8 * k, fl[1]]) + ' ' + bioPt([fl[0] - 2 * k, fl[1] + 2 * k]) + ' Z' }, 'bd-an-pea-flower');
}
// 舌（正面看张开的嘴，舌尖伸出）：v 为 1 能卷舌，舌两侧向上卷起成 U 形、中间一道深槽；0 不能卷舌，舌面平、宽
function geneTongue(g, c, v, k) {
  k *= 1.25;
  var x0 = c[0], y0 = c[1] - 6 * k, R = function (v2) { return bioR(v2 * k); };
  svgEl(g, 'ellipse', { cx: x0, cy: y0, rx: R(30), ry: R(19) }, 'bd-an-lip');
  svgEl(g, 'ellipse', { cx: x0, cy: y0, rx: R(21), ry: R(10) }, 'bd-an-mouth');
  if (v) {
    svgEl(g, 'path', { d: 'M ' + bioR(x0 - 6 * k) + ' ' + y0 + ' V ' + bioR(y0 + 18 * k) + ' A ' + R(6) + ' ' + R(6) + ' 0 0 0 ' + bioR(x0 + 6 * k) + ' ' + bioR(y0 + 18 * k) + ' V ' + y0 + ' Z' }, 'bd-an-groove');
    // 外缘 U 形，里面的槽也是 U 形，两侧壁厚
    svgEl(g, 'path', { d: 'M ' + bioR(x0 - 14 * k) + ' ' + y0 + ' V ' + bioR(y0 + 20 * k) + ' A ' + R(14) + ' ' + R(14) + ' 0 0 0 ' + bioR(x0 + 14 * k) + ' ' + bioR(y0 + 20 * k) + ' V ' + y0 + ' H ' + bioR(x0 + 6 * k) + ' V ' + bioR(y0 + 18 * k) + ' A ' + R(6) + ' ' + R(6) + ' 0 0 1 ' + bioR(x0 - 6 * k) + ' ' + bioR(y0 + 18 * k) + ' V ' + y0 + ' Z' }, 'bd-an-tongue');
  } else {
    svgEl(g, 'path', { d: 'M ' + bioR(x0 - 19 * k) + ' ' + y0 + ' V ' + bioR(y0 + 18 * k) + ' Q ' + bioR(x0 - 19 * k) + ' ' + bioR(y0 + 30 * k) + ' ' + x0 + ' ' + bioR(y0 + 30 * k) + ' Q ' + bioR(x0 + 19 * k) + ' ' + bioR(y0 + 30 * k) + ' ' + bioR(x0 + 19 * k) + ' ' + bioR(y0 + 18 * k) + ' V ' + y0 + ' Z' }, 'bd-an-tongue');
    svgEl(g, 'path', { d: 'M ' + x0 + ' ' + bioR(y0 + 8 * k) + ' V ' + bioR(y0 + 20 * k) }, 'bd-an-tongue-line');
  }
}
// 孩子的头像：v 为 1 男孩（短发），0 女孩（两侧扎辫）
function geneKid(g, c, v, k) {
  var x0 = c[0], y0 = c[1], r = 30 * k;
  if (!v) [-1, 1].forEach(function (d) { svgEl(g, 'circle', { cx: bioR(x0 + d * r * 1.05), cy: bioR(y0 - r * 0.2), r: bioR(r * 0.34) }, 'bd-an-hair'); });
  svgEl(g, 'circle', { cx: x0, cy: y0, r: bioR(r) }, 'bd-an-face');
  svgEl(g, 'path', { d: 'M ' + bioR(x0 - r) + ' ' + bioR(y0 - r * 0.05) + ' A ' + bioR(r) + ' ' + bioR(r) + ' 0 0 1 ' + bioR(x0 + r) + ' ' + bioR(y0 - r * 0.05) + (v ? ' Q ' + x0 + ' ' + bioR(y0 - r * 0.62) + ' ' : ' Q ' + bioR(x0 + r * 0.2) + ' ' + bioR(y0 - r * 0.75) + ' ') + bioR(x0 - r) + ' ' + bioR(y0 - r * 0.05) + ' Z' }, 'bd-an-hair');
  [-1, 1].forEach(function (d) { svgEl(g, 'circle', { cx: bioR(x0 + d * r * 0.36), cy: bioR(y0 + r * 0.12), r: bioR(r * 0.09) }, 'bd-bio-pupil'); });
  svgEl(g, 'path', { d: 'M ' + bioR(x0 - r * 0.28) + ' ' + bioR(y0 + r * 0.42) + ' Q ' + x0 + ' ' + bioR(y0 + r * 0.62) + ' ' + bioR(x0 + r * 0.28) + ' ' + bioR(y0 + r * 0.42) }, 'bd-an-smile');
}

// 米勒实验装置：人教版八下「米勒设计的实验装置示意图」。(x, y) 是图中心，scale 1 时约 650 宽、930 高（含酒精灯）。
// 左下烧瓶里是沸水（模拟原始海洋），下面加热；水蒸气沿左管上升，横过顶部进入右上的大球形容器，和甲烷、氨、氢气等气体混合（模拟原始大气），
// 两个电极之间火花放电（模拟闪电）；气体向下经冷凝器冷却成液体，流进底部的弯管，经弯管回到烧瓶，一直循环。打开取样活塞可以取出含有机物的溶液。
// opts = { t（循环的时刻：每增加 1，颗粒沿管路走完一圈；溶液里的有机物随 t 增多，t ≥ 3 时最多；不写时不画颗粒、有机物按 t = 0）,
//          spark（true：电极间画电火花）, model（true：容器里的字换成模拟的对象：原始大气、原始海洋，电火花旁写「模拟闪电」）, 以及共用 opts }。
// 结构：正电极、负电极、气体、沸水、冷凝器、冷却水、取样活塞、含有机物的溶液。气体、沸水的名称照教材写在容器里；其余 labels 为 true 时：正电极在左，其余在右。
// 另返回 gas（颗粒路径：烧瓶 → 左管 → 顶管 → 球形容器 → 冷凝器，画布坐标）、spark（两电极尖端）、sample（取样活塞下的出口）。
function millerApparatus(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = opts.t == null ? null : +opts.t || 0, org = Math.max(0, Math.min(1, (t || 0) / 3));
  var root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var S = [150, -176], SR = 156, F = [-204, 182], FR = 118, W = 196, A = {};   // 大球形容器、烧瓶的中心和半径；W 是水面（弯管里的液面同高）
  var loop = [[-204, F[1] - FR + 4], [-204, -428], [150, -428], [150, S[1] - SR]];   // 烧瓶顶 → 左管 → 顶管 → 球顶
  var drop = [[150, S[1] + SR], [150, 262]], ubend = [[56, 262], [-14, 262], [-14, 222], [F[0] + FR - 30, 222]];
  // 管子：先画粗墨线，再压玻璃色；弯管里水面以下压液体色。右管和底部的弯管是一条连续的路径，转角处墨线闭合、液体在墨线以内
  var tubes = svgEl(g, 'g', {}), all = 'M ' + loop.map(bioPt).join(' L ') + ' M ' + drop.concat(ubend).map(bioPt).join(' L ');
  svgEl(tubes, 'path', { d: all }, 'bd-an-tube-ink');
  svgEl(tubes, 'path', { d: all }, 'bd-an-tube');
  svgEl(tubes, 'path', { d: 'M 150 ' + W + ' V 262 H -14 V 222 H ' + (F[0] + FR - 30) }, 'bd-an-tube-liquid');
  // 冷凝器：右管外面套一段夹套，冷却水从下口进、上口出
  var cg = svgEl(g, 'g', { 'data-part': '冷凝器' });
  svgEl(cg, 'rect', { x: 118, y: 30, width: 64, height: 104, rx: 8 }, 'bd-an-jacket');
  svgEl(cg, 'path', { d: 'M 150 26 V 138' }, 'bd-an-tube-ink');
  svgEl(cg, 'path', { d: 'M 150 26 V 138' }, 'bd-an-tube');
  var wg = svgEl(g, 'g', { 'data-part': '冷却水' });
  [[42, 1], [122, -1]].forEach(function (q) {
    svgEl(wg, 'path', { d: 'M 182 ' + q[0] + ' H 236' }, 'bd-an-port-ink');
    svgEl(wg, 'path', { d: 'M 182 ' + q[0] + ' H 236' }, 'bd-an-port');
    var tx = q[1] > 0 ? 222 : 200;   // 上口向外（出水）、下口向里（进水）
    svgEl(wg, 'path', { d: bioPoly([[tx - 5 * q[1], q[0] - 4], [tx + 5 * q[1], q[0]], [tx - 5 * q[1], q[0] + 4]]) + ' Z' }, 'bd-an-flow-tip');
  });
  // 取样活塞：弯管底上一个旋塞，下面一根滴管通到小烧瓶
  var vg = svgEl(g, 'g', { 'data-part': '取样活塞' });
  svgEl(vg, 'path', { d: 'M 56 274 V 336', style: 'stroke-width: 12px' }, 'bd-an-tube-ink');
  svgEl(vg, 'path', { d: 'M 56 274 V 336', style: 'stroke-width: 7px' }, 'bd-an-tube');
  svgEl(vg, 'path', { d: 'M 40 238 H 72 L 66 286 H 46 Z' }, 'bd-an-cock');
  svgEl(vg, 'rect', { x: 30, y: 226, width: 52, height: 14, rx: 5 }, 'bd-an-cock');
  // 小烧瓶：收集到的溶液，有机物随 t 增多
  var sg = svgEl(g, 'g', { 'data-part': '含有机物的溶液' }), SF = [56, 400];
  svgEl(sg, 'path', { d: 'M 44 320 V 364 A 44 44 0 1 0 68 364 V 320' }, 'bd-an-glass-fill');
  svgEl(sg, 'path', { d: 'M ' + (SF[0] - 42) + ' ' + (SF[1] + 4) + ' A 44 44 0 0 0 ' + (SF[0] + 42) + ' ' + (SF[1] + 4) + ' Z' }, 'bd-an-sample');
  var nOrg = Math.round(6 * org);
  [[-20, 18], [10, 26], [24, 12], [-6, 34], [-24, 10], [18, 38]].slice(0, nOrg).forEach(function (p) { svgEl(sg, 'circle', { cx: SF[0] + p[0], cy: SF[1] + p[1], r: 5 }, 'bd-an-organic'); });
  svgEl(sg, 'path', { d: 'M 38 316 H 44 V 364 A 44 44 0 1 0 68 364 V 316 H 74' }, 'bd-glass');
  g.insertBefore(sg, vg);   // 出口管画在瓶颈前面
  // 烧瓶：下半是沸水，水里冒着几个气泡
  svgEl(g, 'circle', { cx: F[0], cy: F[1], r: FR }, 'bd-an-glass-fill');
  var fg = svgEl(g, 'g', { 'data-part': '沸水' });
  var hw = Math.sqrt(FR * FR - (W - F[1]) * (W - F[1]));
  svgEl(fg, 'path', { d: 'M ' + bioPt([F[0] - hw, W]) + ' A ' + FR + ' ' + FR + ' 0 ' + (W > F[1] ? 0 : 1) + ' 0 ' + bioPt([F[0] + hw, W]) + ' Z' }, 'bd-liquid');
  [[-44, 236, 8], [6, 220, 10], [46, 250, 7], [-14, 268, 6], [28, 280, 6]].forEach(function (b) { svgEl(fg, 'circle', { cx: F[0] + b[0], cy: b[1], r: b[2] }, 'bd-an-bubble'); });
  svgEl(g, 'circle', { cx: F[0], cy: F[1], r: FR }, 'bd-glass');
  svgEl(g, 'path', { d: 'M ' + bioPt([F[0] - hw, W]) + ' H ' + bioR(F[0] + hw) }, 'bd-an-surface');
  // 大球形容器：甲烷、氨、氢气等气体（淡黄），两个电极从左上、右上斜着伸进去
  var gg = svgEl(g, 'g', { 'data-part': '气体' });
  svgEl(gg, 'circle', { cx: S[0], cy: S[1], r: SR }, 'bd-an-gas');
  svgEl(g, 'circle', { cx: S[0], cy: S[1], r: SR }, 'bd-glass');
  var tip = {};
  [['正电极', -1], ['负电极', 1]].forEach(function (q) {
    var eg = svgEl(g, 'g', { 'data-part': q[0] }), a = (-90 + q[1] * 46) * Math.PI / 180;
    var p0 = [S[0] + Math.cos(a) * (SR + 46), S[1] + Math.sin(a) * (SR + 46)], p1 = [S[0] + Math.cos(a) * SR * 0.52, S[1] + Math.sin(a) * SR * 0.52];
    svgEl(eg, 'path', { d: 'M ' + bioPt(p0) + ' L ' + bioPt(p1) }, 'bd-an-electrode');
    tip[q[0]] = p1;
    A[q[0]] = [S[0] + Math.cos(a) * (SR + 26), S[1] + Math.sin(a) * (SR + 26)];
  });
  if (opts.spark) {
    var a0 = tip['正电极'], a1 = tip['负电极'], zz = [a0];
    [[0.2, -16], [0.38, 14], [0.55, -14], [0.72, 12], [0.86, -8]].forEach(function (k) { zz.push([a0[0] + (a1[0] - a0[0]) * k[0], a0[1] + k[1]]); });
    zz.push(a1);
    svgEl(g, 'path', { d: bioPoly(zz) }, 'bd-an-spark-glow');
    svgEl(g, 'path', { d: bioPoly(zz) }, 'bd-an-spark');
  }
  shine(g, 'M ' + bioPt([S[0] - SR * 0.78, S[1] - SR * 0.2]) + ' A ' + bioR(SR * 0.8) + ' ' + bioR(SR * 0.8) + ' 0 0 1 ' + bioPt([S[0] - SR * 0.42, S[1] - SR * 0.68]), 7);
  // 流动方向（教材的红色小箭头）：左管向上、顶管向右、冷凝器向下
  [[[-204, -150], [-204, -210]], [[-30, -428], [30, -428]], [[150, 0], [150, 20]]].forEach(function (q) { geneArrow(g, q[0], q[1], 'bd-an-dir'); });
  // 加热：烧瓶下一盏点燃的酒精灯
  var lamp = art(g, 'alcohol-lamp', F[0], 520, { scale: 0.6 });
  lamp.front();
  art(g, 'alcohol-flame', F[0], 520, { scale: 0.6 });
  // 容器里的字
  var model = !!opts.model, texts = {};
  texts['气体'] = model ? ['模拟原始大气'] : ['甲烷、氨、氢气', '等气体'];
  texts['沸水'] = model ? ['模拟原始海洋'] : ['沸水'];
  var inner = {}, hl = opts.highlight || [], hid = opts.hidden || [];
  [['气体', [S[0], S[1] + 28]], ['沸水', [F[0], F[1] - 50]]].forEach(function (q) {
    var lg = svgEl(g, 'g', { 'data-part': q[0] }, 'bd-callout' + (hl.indexOf(q[0]) >= 0 ? ' bd-callout-focus' : '')), lines = texts[q[0]];
    if (opts.labels && hid.indexOf(q[0]) >= 0) svgEl(lg, 'rect', { x: q[1][0] - 90, y: q[1][1] - 26, width: 180, height: 48, rx: 8 }, 'bd-callout-blank');
    else if (opts.labels) lines.forEach(function (l, i) { svgEl(lg, 'text', { x: q[1][0], y: q[1][1] + (i - (lines.length - 1) / 2) * 40 + 10, 'text-anchor': 'middle' }, 'bd-label bd-an-inner', l); });
    inner[q[0]] = lg;
  });
  if (model && opts.spark && opts.labels) svgEl(g, 'text', { x: S[0], y: S[1] - SR * 0.72, 'text-anchor': 'middle' }, 'bd-label bd-an-inner', '模拟闪电');
  A['冷凝器'] = [172, 64]; A['冷却水'] = [226, 122];   // 冷却水落在进水口管内；两个端点上下错开一行，引线水平
  A['取样活塞'] = [74, 246]; A['含有机物的溶液'] = [92, 414];
  A['气体'] = [S[0] + 80, S[1] + 60]; A['沸水'] = [F[0], 250];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {}, k;
  for (k in A) anchors[k] = P(A[k]);
  var sides = { '冷却水': 'right', '冷凝器': 'right', '取样活塞': 'right', '含有机物的溶液': 'right' };
  var top = ['正电极', '负电极'].map(function (n) { return { name: n, at: anchors[n], x: anchors[n][0], y: y - 372 * s }; });   // 名称在电极正上方，引线竖直
  var out = animFinish(root, anchors, opts, [x - 330 * s, y - 446 * s, x + 312 * s, y + 524 * s], sides, top);
  ['气体', '沸水'].forEach(function (n) { if (opts.labels) { inner[n].classList.add('bd-bio-part'); Object.defineProperty(out.parts[n], 'label', { value: inner[n] }); } });
  out.gas = loop.concat([[150, S[1]], drop[0], [150, W]]).map(P);
  out.spark = [P(tip['正电极']), P(tip['负电极'])];
  out.sample = P([56, 336]);
  out.organic = org;
  if (t != null) bioFlow(root, out.gas, t, { count: 10, cls: 'bd-an-vapor', r: 3.5 * s });   // 颗粒直径是管内径的一半，在管内
  return out;
}

// —— 本文件公用 ——

// 拧成绳的一条带子（鸡卵的系带）：从 a 到 b，粗 w、越往 b 越细，每隔一节收窄一次，看得出是拧着的；n 是节数
function animRope(g, a, b, w, n) {
  var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy), nx = -dy / L, ny = dx / L, up = [], dn = [];
  for (var i = 0; i <= n * 6; i++) {
    var u = i / (n * 6), ww = w * (1 - 0.4 * u) * (0.62 + 0.38 * Math.abs(Math.cos(Math.PI * u * n))), c = [a[0] + dx * u, a[1] + dy * u];
    up.push([c[0] + nx * ww, c[1] + ny * ww]); dn.push([c[0] - nx * ww, c[1] - ny * ww]);
  }
  svgEl(g, 'path', { d: bioCurve(up, false) + ' L ' + bioCurve(dn.reverse(), false).slice(2) + ' Z' }, 'bd-an-chalaza');
}

// 登记结构、画名称：两侧的名称交给 bioFinish（按 sides 定侧，横平竖直的引线），上方、下方的名称由 animVert 画。
// vert = [{ name, at（结构上的点）, x（名称中心的横坐标）, y（名称中心的纵坐标） }]，画布坐标。labels 为 'left' / 'right' 时两侧的名称全放这一侧，上下的不变。
function animFinish(root, anchors, opts, box, sides, vert) {
  var only = Array.isArray(opts.labels) ? opts.labels : null, one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null;
  var vnames = vert.map(function (q) { return q.name; }), side = {}, names = [];
  Object.keys(sides).forEach(function (n) { if (vnames.indexOf(n) < 0 && (!only || only.indexOf(n) >= 0)) { names.push(n); side[n] = one || sides[n]; } });
  var o = bioWith(opts, { labels: opts.labels && names.length ? names : false, sides: side, elbow: true });
  var out = bioFinish(root, anchors, o, box);
  if (opts.labels) animVert(root, out.parts, vert.filter(function (q) { return !only || only.indexOf(q.name) >= 0; }), opts);
  return out;
}

// 上方或下方的名称：从结构上的点竖直引到名称（名称不在点的正上方时，在名称下 20 处横折一下）。和 callouts 用同一套样式，高亮、填空也一样。
// q.bare 为真时不画引线（蝗虫的头部、胸部、腹部，名称写在分界虚线之间）。
function animVert(root, parts, list, opts) {
  var hl = opts.highlight || [], hid = opts.hidden || [];
  list.forEach(function (q) {
    if (!parts[q.name]) return;
    var focus = hl.indexOf(q.name) >= 0, up = q.y < q.at[1], e = q.y + (up ? 26 : -26), bend = e + (up ? 20 : -20);
    var lab = svgEl(root, 'g', { 'data-part': q.name }, 'bd-callout bd-bio-part' + (focus ? ' bd-callout-focus bd-bio-focus' : ''));
    var d = 'M ' + bioPt(q.at) + (Math.abs(q.x - q.at[0]) < 1 ? '' : ' V ' + bioR(bend) + ' H ' + bioR(q.x)) + ' V ' + bioR(e);
    if (!q.bare) {
      svgEl(lab, 'path', { d: d }, 'bd-callout-halo');
      svgEl(lab, 'path', { d: d }, 'bd-callout-line');
      svgEl(lab, 'circle', { cx: bioR(q.at[0]), cy: bioR(q.at[1]), r: 6 }, 'bd-callout-dot');
    }
    if (hid.indexOf(q.name) >= 0) {
      svgEl(lab, 'rect', { x: bioR(q.x - 64), y: bioR(q.y - 24), width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
    } else {
      var w = 32 * q.name.length + 24;
      if (focus) svgEl(lab, 'rect', { x: bioR(q.x - w / 2), y: bioR(q.y - 26), width: w, height: 52, rx: 8 }, 'bd-callout-tag');
      svgEl(lab, 'text', { x: bioR(q.x), y: bioR(q.y + 11), 'text-anchor': 'middle' }, 'bd-label', q.name);
    }
    Object.defineProperty(parts[q.name], 'label', { value: lab });
    parts[q.name].anchor = q.at;
  });
}
