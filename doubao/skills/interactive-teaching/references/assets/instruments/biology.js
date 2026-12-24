/* 器材 · 生物：microscope（光学显微镜），cell（植物细胞、动物细胞），heart（心脏结构），respiratory（呼吸系统），alveolus（肺泡与毛细血管）；
 * 公用 bioFlow（沿路径走的颗粒）、bioZoom（放大镜：原图一圈连到放大处一圈）。
 * 依赖 components.js 的 svgEl、textWidth，art.js 的 art()、knob()、callouts()。约定见 instruments.md。
 *
 * 结构图共用一套接口。每个结构是 <g data-part="名称" class="bd-bio-part">，页面可以加 .bd-dim 淡出、加 .bd-bio-focus 高亮、绑点击。
 * 共用 opts：
 *   scale      整图缩放，默认 1。名称字号不随它变。
 *   highlight  名称数组：结构外加一圈焦点色光圈，名称加荧光黄底。
 *   hidden     名称数组：名称画成空白框（识图填空），引线照画。要和 labels 一起用。
 *   labels     true：名称分在图两侧，按锚点离哪边近；'left' / 'right'：全放一侧（两张图并排时朝外放）。
 * 共用返回：{ parts: { 名称: { el, els, anchor, label } }, box }。
 *   el 是结构的 <g>；els 是同名的全部 <g>（血管伸进心腔的一段画在心肌上面，和心外的一段分在两个组），淡出、绑点击时用它；
 *   anchor 是引线碰到结构的点；label 是名称的 <g>（没画名称时没有，点名称也算点结构时给它绑事件）。
 *   box 是图形外接框 [x0, y0, x1, y1]，不含名称。名称在 box 左右外侧，最长的「粗准焦螺旋」约占 260 宽，排版时留出来。
 * el、els、label 不可枚举，JSON 和图鉴遍历返回值时只看到坐标。 */

// 光学显微镜：人教版七上，镜筒升降式，侧视。按教材新旧两版，镜臂在左，载物台、反光镜朝右。(x, y) 是镜座底面中心，scale 1 时约 420 宽、760 高。
// opts = { tube（镜筒高度 0…1：0 时高倍物镜离玻片最近，1 时升高 110；由粗准焦螺旋带动，螺旋跟着转）,
//          objective（'low' 低倍 / 'high' 高倍，转到通光孔正上方的那个；另一个斜在右边）, mirror（'flat' 平面镜 / 'concave' 凹面镜）,
//          light（true 时画对光的光路：右边射来的光经反光镜、通光孔、物镜、镜筒从目镜射出）, 以及共用 opts }。
// 结构：目镜、镜筒、转换器、物镜、载物台、通光孔、压片夹、遮光器、反光镜、粗准焦螺旋、细准焦螺旋、镜臂、镜座。教材不标镜柱，镜臂下的立柱算在镜臂里。
// labels 为 true 时名称按教材分两侧：镜筒、粗细准焦螺旋、镜臂在左，其余在右。引线水平，需要错开时在名称前竖折。
// 另返回 knob（粗准焦螺旋中心，放旋转拖动点）、tip（对准通光孔的物镜镜头），stage（载物台台面的 y），都已换算到画布坐标。
function microscope(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = Math.max(0, Math.min(1, opts.tube == null ? 0.5 : +opts.tube)), lift = 110 * t;
  var high = opts.objective === 'high', ty = -380 - lift;   // ty：镜筒底面（转换器顶面）
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {};
  function keep(look) { for (var k in look.anchors) A[k] = look.anchors[k]; return look; }
  var beam = opts.light ? [[236, -150], [0, -150], [0, ty - 276 - 70]] : null;
  if (beam) svgEl(g, 'polyline', { points: beam.join(' ') }, 'bd-main bd-observe');   // 画在最底层：经过器材时被挡住
  keep(art(g, 'microscope', 0, 0));
  var mg = svgEl(g, 'g', { 'data-part': '反光镜' });
  keep(art(mg, 'microscope-mirror-' + (opts.mirror === 'concave' ? 'concave' : 'flat'), 0, -150));
  // 转换器上两个物镜：用着的竖直朝下，另一个绕转换器转到右前方
  var og = svgEl(g, 'g', { 'data-part': '物镜' });
  art(svgEl(og, 'g', { transform: 'rotate(-34 0 ' + (ty - 20) + ')' }), 'microscope-objective-' + (high ? 'low' : 'high'), 0, ty + 22);
  var obj = keep(art(og, 'microscope-objective-' + (high ? 'high' : 'low'), 0, ty + 22));
  keep(art(g, 'microscope-tube', 0, ty));
  // 粗、细准焦螺旋：黑色旋钮，边上的防滑纹随镜筒升降转动。不画高光：整件只有反光镜一处
  [['粗准焦螺旋', -118, -392, 36, -540], ['细准焦螺旋', -118, -318, 22, -1080]].forEach(function (k) {
    var kg = svgEl(g, 'g', { 'data-part': k[0] });
    artDefs(kg);
    svgEl(kg, 'circle', { cx: k[1], cy: k[2], r: k[3] }, 'bd-knob bd-knob-neg');
    var rg = svgEl(kg, 'g', { transform: 'rotate(' + (t * k[4]) + ' ' + k[1] + ' ' + k[2] + ')' }), d = '';
    for (var i = 0; i < 16; i++) {
      var a = i * Math.PI / 8, c = Math.cos(a), si = Math.sin(a);
      d += 'M ' + (k[1] + c * (k[3] - 7)) + ' ' + (k[2] + si * (k[3] - 7)) + ' L ' + (k[1] + c * (k[3] - 1)) + ' ' + (k[2] + si * (k[3] - 1)) + ' ';
    }
    svgEl(rg, 'path', { d: d, style: 'stroke: var(--iron-hi)' }, 'bd-ink bd-thin');
    svgEl(kg, 'circle', { cx: k[1], cy: k[2], r: k[3] * 0.32 }, 'bd-steel bd-thin');
    A[k[0]] = [k[1] - k[3] * 0.55, k[2]];
  });
  if (beam) {   // 从目镜射出的一段画在最上层，带箭头
    svgEl(g, 'path', { d: 'M 0 ' + (ty - 282) + ' V ' + (ty - 352) + ' M -14 ' + (ty - 330) + ' L 0 ' + (ty - 352) + ' L 14 ' + (ty - 330) }, 'bd-main bd-observe');
    svgEl(g, 'path', { d: 'M 96 -164 L 76 -150 L 96 -136' }, 'bd-main bd-observe');
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var out = bioFinish(root, anchors, bioWith(opts, { elbow: true }), [x - 180 * s, y + (ty - (beam ? 356 : 276)) * s, x + (beam ? 240 : 160) * s, y], x);
  out.knob = P([-118, -392]);
  out.tip = P(obj.anchors.tip);
  out.stage = y - 280 * s;
  return out;
}

// 细胞模式图：人教版七上。(x, y) 是细胞中心。
// opts = { type: 'plant' | 'animal'（默认植物）, 以及共用 opts }。scale 1 时植物细胞 400×520，动物细胞约 472×320。
// 植物细胞：细胞壁、细胞膜、细胞质、细胞核、液泡、叶绿体、线粒体；动物细胞：细胞膜、细胞质、细胞核、线粒体。
// labels 为 true 时按教材：植物细胞的名称全在右侧（图 1-12），动物细胞全在左侧（图 1-13），引线水平。两图并排时把动物细胞放左边、植物细胞放右边，名称都朝外。
function cell(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, plant = opts.type !== 'animal';
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, plant ? 'cell-plant' : 'cell-animal', x, y, { scale: s });
  var b = plant ? [-205, -265, 205, 265] : [-248, -172, 248, 172];
  var o = bioWith(opts, { elbow: true });
  if (opts.labels === true) o.labels = plant ? 'right' : 'left';
  return bioFinish(root, look.anchors, o, [x + b[0] * s, y + b[1] * s, x + b[2] * s, y + b[3] * s]);
}

// 心脏结构示意图：人教版七下，正面剖开。(x, y) 是心脏中央，scale 1 时约 540 宽、660 高。
// 按教材，图的左侧是心脏的右侧。左心室壁最厚，约为右心室壁的 2.5 倍。opts 只有共用 opts。
// 心腔和血管按血液含氧多少着色：含氧多的红色，含氧少的蓝紫色。教材解剖图全画红色，交付说明里写清「颜色表示含氧多少，不是血管本身的颜色」。
// 血管：肺动脉干从右心室向上，在主动脉弓下转向图右，从升主动脉后面穿过；主动脉弓的降部截断在左心房上方；
// 肺静脉两侧各两支，图左两支在心房上方从上腔静脉后面伸出，图右两支进左心房；下腔静脉是右心房下面短短一段。
// 结构：左心房、左心室、右心房、右心室、主动脉、肺动脉、肺静脉、上腔静脉、下腔静脉、瓣膜（房室之间和动脉根部的瓣膜）。
// labels 为 true 时名称按教材分两侧（肺动脉也放右侧）。「瓣膜」一条水平引线穿过同一个瓣的两片瓣叶，每片一个圆点：
// 名称在右侧时指左心房和左心室之间的房室瓣，在左侧时指肺动脉根部的动脉瓣（引线不用穿过别的血管）。
function heart(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, 'heart', x, y, { scale: s }), A = look.anchors;
  var out = bioFinish(root, A, bioWith(opts, { elbow: true, sides: { 肺动脉: 'right' } }), [x - 270 * s, y - 384 * s, x + 270 * s, y + 300 * s]);
  var v = out.parts['瓣膜'];
  if (v && v.label) bioFork(v.label, A[v.anchor === A['瓣膜.左'] ? '瓣膜.左另' : '瓣膜.另']);
  return out;
}

// 一个名称指一个结构的两处（「瓣膜」的两片瓣叶）：引线从远的一处水平穿过近的一处，近的一处补一个圆点。
function bioFork(label, b) {
  svgEl(label, 'circle', { cx: b[0], cy: b[1], r: 6 }, 'bd-callout-dot');
}

// 呼吸系统：人教版七下「呼吸系统的组成」「呼吸运动」。(x, y) 是气管分叉处，scale 1 时约 640 宽、1080 高（头顶到上腹）。
// 躯干画正面，头颈画正中矢状切面、面朝左。图的左侧是人体的右侧：左肺有心切迹；照教材不分肺叶、不画食管；膈的右穹顶（图左）略高。
// opts = { breath（0 呼气末 … 1 吸气末：膈顶下降变平，肋骨向上向外，肺跟着扩张；页面按呼吸周期给）,
//          motion（1 吸气 / −1 呼气：在膈下、肋骨外和鼻孔画运动方向箭头）, 以及共用 opts。labels 还可以是名称数组，只标这几个结构 }。
// 结构：鼻、咽、喉、气管、支气管、左肺、右肺、膈、肋骨、肋间肌。左肺在图右，右肺在图左。
// labels 为 true 时按教材图 4-26：鼻、咽、喉、气管、支气管、左肺、右肺在右侧，鼻到支气管用大括号归为「呼吸道」；膈、肋骨、肋间肌在左侧。
// highlight、hidden 里写「呼吸道」时大括号和组名跟着高亮、换成空白框。返回的 brace 是大括号和组名的 <g>（没画时没有）。
// 另返回 airway = { trunk, left, right }（画布坐标的折线）：trunk 从鼻孔经鼻腔、咽、喉、气管到分叉处，left、right 从鼻孔一直通到图左、图右肺里的支气管，
// 给 bioFlow 跑气流颗粒；spot 是左肺下叶里适合放大看肺泡的一点（给 bioZoom）。
function respiratory(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, b = Math.max(0, Math.min(1, +opts.breath || 0)), mo = opts.motion > 0 ? 1 : opts.motion < 0 ? -1 : 0;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'respiratory', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  var W = function (p) { return respWarp(p, b); };
  var lungs = RESP_LUNGS.map(function (L) { return respLung(L, b); });
  // 膈：先画，两端伸到胸壁下面、被肋间肌和肋骨盖住（止于肋弓内侧）；中间是中心腱
  var xa = lungs[0].corner[0] - 22, xb = lungs[1].corner[0] + 22, top = [], bot = [];
  for (var i = 0; i <= 40; i++) { var xx = xa + (xb - xa) * i / 40, yy = respDome(xx, b); top.push([xx, yy]); bot.push([xx, yy + 26]); }
  var dd = bioPoly(top.concat(bot.slice().reverse())) + ' Z', dg = svgEl(g, 'g', { 'data-part': '膈' });
  svgEl(dg, 'path', { d: dd }, 'bd-bio-skm');
  var tend = top.filter(function (p) { return Math.abs(p[0]) <= 60; }), tb = tend.map(function (p) { return [p[0], p[1] + 26]; }).reverse();
  svgEl(dg, 'path', { d: bioPoly(tend.concat(tb)) + ' Z' }, 'bd-bio-tendon');
  var fib = '';
  top.forEach(function (p, j) { if (j % 2 === 1 && Math.abs(p[0]) > 70 && j > 1 && j < 39) fib += 'M ' + bioR(p[0]) + ' ' + bioR(p[1] + 5) + ' L ' + bioR(p[0] + (p[0] < 0 ? 4 : -4)) + ' ' + bioR(p[1] + 19) + ' '; });
  svgEl(dg, 'path', { d: fib }, 'bd-bio-skm-fiber');
  svgEl(dg, 'path', { d: dd }, 'bd-ink');
  // 胸壁（肋间肌 + 肋骨）：沿肺的外侧缘外移，画在肺后面，肺盖住内侧一截，像从肺后面绕到体侧
  var walls = lungs.map(function (L) { return respWall(L, b); });
  var mg = svgEl(g, 'g', { 'data-part': '肋间肌' });
  walls.forEach(function (w) {
    var id = bioUid('bd-bio-wall');
    svgEl(svgEl(mg, 'clipPath', { id: id }), 'path', { d: w.band });
    svgEl(mg, 'path', { d: w.band }, 'bd-bio-skm');
    svgEl(svgEl(mg, 'g', { 'clip-path': 'url(#' + id + ')' }), 'path', { d: w.fibers }, 'bd-bio-skm-fiber');
    svgEl(mg, 'path', { d: w.band }, 'bd-ink');
  });
  var rg = svgEl(g, 'g', { 'data-part': '肋骨' });
  walls.forEach(function (w) { svgEl(rg, 'path', { d: w.ribs, style: 'stroke-width: 21px' }, 'bd-bio-tube-ink'); });
  walls.forEach(function (w) { svgEl(rg, 'path', { d: w.ribs, style: 'stroke-width: 15px' }, 'bd-bio-rib'); });
  // 肺：平涂外形，墨线描边。左肺、右肺各是一个结构（教材这张图不分肺叶）
  lungs.forEach(function (L) {
    svgEl(svgEl(g, 'g', { 'data-part': L.side < 0 ? '右肺' : '左肺' }), 'path', { d: bioCurve(L.outline, true) }, 'bd-circ-lung');
  });
  // 支气管：在肺里一级级分支变细。先画全部墨线，再压填色，分叉处连成一体。喉、气管、支气管按教材画黄色
  var tree = RESP_TREE.map(function (q) { var p = W([q[0], q[1]]), e = W([q[2], q[3]]); return [p[0], p[1], e[0], e[1], q[4]]; });
  var bg = svgEl(g, 'g', { 'data-part': '支气管' });
  [5, 0].forEach(function (extra) {
    tree.forEach(function (q) {
      svgEl(bg, 'path', { d: 'M ' + bioR(q[0]) + ' ' + bioR(q[1]) + ' L ' + bioR(q[2]) + ' ' + bioR(q[3]), style: 'stroke-width: ' + (q[4] + extra) + 'px' }, extra ? 'bd-bio-tube-ink' : 'bd-bio-airway-tube');
    });
  });
  // 主支气管上的软骨环从气管下口以外开始画，分叉处（隆突）不留短线
  var trim = function (q) { var dx = q[2] - q[0], dy = q[3] - q[1], L = Math.hypot(dx, dy), k = 16 / L; return [q[0] + dx * k, q[1] + dy * k, q[2], q[3], q[4]]; };
  bioRings(bg, [trim(tree[0]), tree[1]], 12);
  bioRings(bg, [trim(tree[2]), tree[3]], 12);
  // 气管：一道道 C 形软骨环
  var tg = svgEl(g, 'g', { 'data-part': '气管' });
  svgEl(tg, 'path', { d: 'M 0 -190 V -2', style: 'stroke-width: 45px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(tg, 'rect', { x: -20, y: -190, width: 40, height: 188, style: 'stroke: none' }, 'bd-bio-airway');
  var rings = '';
  for (var ry = -176; ry < -8; ry += 12) rings += 'M -17 ' + ry + ' Q 0 ' + (ry + 6) + ' 17 ' + ry + ' ';
  svgEl(tg, 'path', { d: rings }, 'bd-bio-airway-ring');
  // 运动方向：膈顶升降、肋骨上下、鼻孔进出气
  if (mo) {
    var arrows = svgEl(g, 'g', {});
    [-105, 105].forEach(function (cx) { var y0 = respDome(cx, b) + 46; bioArrow(arrows, [cx, mo > 0 ? y0 : y0 + 56], [cx, mo > 0 ? y0 + 56 : y0]); });
    walls.forEach(function (w) { var a = w.mid, n = w.n, tt = w.T, o = [a[0] + n[0] * 28, a[1] + n[1] * 28], e = [o[0] + (n[0] * 0.5 - tt[0] * 0.85) * 52, o[1] + (n[1] * 0.5 - tt[1] * 0.85) * 52]; bioArrow(arrows, mo > 0 ? o : e, mo > 0 ? e : o); });
    bioArrow(arrows, mo > 0 ? [-206, -372] : [-170, -404], mo > 0 ? [-170, -404] : [-206, -372]);
  }
  // 结构上的引线点（随呼吸移动）
  var w0 = walls[0], w1 = walls[1];
  A['气管'] = [-20, -100]; A['气管.右'] = [20, -100];
  A['支气管'] = tree[2].slice(2, 4); A['支气管.左'] = tree[0].slice(2, 4);
  A['左肺'] = W(RESP_SPOTS.左肺); A['左肺.左'] = W(RESP_SPOTS['左肺.左']);
  A['右肺'] = W(RESP_SPOTS.右肺); A['右肺.右'] = W(RESP_SPOTS['右肺.右']);
  A['膈'] = [-150, respDome(-150, b) + 12]; A['膈.右'] = [150, respDome(150, b) + 12];
  A['肋骨'] = w0.rib; A['肋骨.右'] = w1.rib;
  A['肋间肌'] = w1.gap; A['肋间肌.左'] = w0.gap;
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var sides = { 鼻: 'right', 咽: 'right', 喉: 'right', 气管: 'right', 支气管: 'right', 左肺: 'right', 右肺: 'right', 膈: 'left', 肋骨: 'left', 肋间肌: 'left' };
  var out = bioFinish(root, anchors, bioWith(opts, { elbow: true, sides: sides }), [x - 320 * s, y - 652 * s, x + 320 * s, y + 400 * s], x);
  if (opts.labels === true) {
    var hl = opts.highlight || [], way = ['鼻', '咽', '喉', '气管', '支气管'];
    var focus = hl.indexOf('呼吸道') >= 0 || way.every(function (n) { return hl.indexOf(n) >= 0; });
    var brace = bioBrace(root, '呼吸道', way.map(function (n) { return out.parts[n] && out.parts[n].label; }), focus, (opts.hidden || []).indexOf('呼吸道') >= 0);
    if (brace) Object.defineProperty(out, 'brace', { value: brace });
  }
  var path = function (pts) { return pts.map(function (p) { return P(W(p)); }); };
  var trunk = path(RESP_AIRWAY.trunk);
  out.airway = { trunk: trunk, left: trunk.concat(path(RESP_AIRWAY.left)), right: trunk.concat(path(RESP_AIRWAY.right)) };
  out.spot = P(W([168, 120]));
  return out;
}

// 肺泡与毛细血管：人教版七下「肺泡与血液的气体交换」。(x, y) 是剖开那个肺泡的中心，scale 1 时约 660×660。
// 肺泡壁和毛细血管壁都只有一层细胞；毛细血管从图左（静脉血，蓝紫）流到图右（动脉血，红），和后面肺泡外的毛细血管网同一种配色。
// 毛细血管贴着肺泡壁外侧绕过下方，两头顺势伸出画面边缘（剪在图形框里）。
// opts = { t（0…1 循环的时刻：红细胞顺着毛细血管走，氧气从肺泡进入血液，二氧化碳从血液进入肺泡；0 和 1 是同一画面）,
//          gas（false 时不画气体箭头和颗粒）, clip（半径，画布单位：图形裁成以 (x, y) 为心的圆，放进 bioZoom 的放大圈）, 以及共用 opts }。
// 结构：肺泡、肺泡壁、毛细血管、红细胞、支气管分支末端（人教的用字，苏教叫细支气管）。
// labels 为 'right' 时支气管分支末端仍标在左侧（它在图的左上角）。
function alveolus(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = ((+opts.t || 0) % 1 + 1) % 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio'), host = root;
  var r = opts.clip || 330 * s;
  if (opts.clip) {
    var id = bioUid('bd-bio-clip');
    svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: x, cy: y, r: opts.clip });
    host = svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
  }
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'alveolus', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  // 气体交换：氧气由肺泡穿过肺泡壁和毛细血管壁进入血液（图右下），二氧化碳反过来（图左下）。箭头整个画在肺泡里
  var gas = opts.gas !== false, lanes = [-16, 0, 16], O2 = 48, CO2 = 116;
  var ray = function (deg, r0, r1, off) {
    var a = deg * Math.PI / 180, c = Math.cos(a), si = Math.sin(a);
    return [[c * r0 - si * off, si * r0 + c * off], [c * r1 - si * off, si * r1 + c * off]];
  };
  if (gas) {
    bioBand(g, ray(O2, 34, 146, 0), 'bd-bio-band-o2');
    bioBand(g, ray(CO2, 146, 34, 0), 'bd-bio-band-co2');
  }
  // 毛细血管：贴着肺泡壁外侧（半径 200）从 120° 绕到 -10°，两头沿切线出来、平顺地转向画面边缘
  var cap = alvCapillary();
  var box = svgEl(svgEl(g, 'clipPath', { id: (k = bioUid('bd-bio-alvbox')) }), 'rect', { x: -330, y: -330, width: 660, height: 660 });
  var cbox = svgEl(g, 'g', { 'clip-path': 'url(#' + k + ')' });
  var cg = svgEl(cbox, 'g', { 'data-part': '毛细血管' }), cd = bioPoly(cap);
  svgEl(cg, 'path', { d: cd, style: 'stroke-width: 54px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(cg, 'path', { d: cd, style: 'stroke-width: 48px' }, 'bd-circ-cap');
  // 红细胞：两面凹的圆盘，经过肺泡时由蓝紫变红
  var rbc = svgEl(cbox, 'g', { 'data-part': '红细胞' }), line = bioMeasure(cap);
  for (var i = 0; i < 11; i++) {
    var u = ((i / 11 + t) % 1), q = bioAt(line, u), ang = q.angle * 180 / Math.PI;
    var cell = svgEl(rbc, 'g', { transform: 'translate(' + bioR(q.p[0]) + ',' + bioR(q.p[1]) + ') rotate(' + bioR(ang) + ')' });
    svgEl(cell, 'ellipse', { rx: 16, ry: 10 }, 'bd-bio-rbc-v');
    svgEl(cell, 'ellipse', { rx: 16, ry: 10, 'fill-opacity': bioR(Math.max(0, Math.min(1, (u - 0.35) / 0.3))) }, 'bd-bio-rbc-a');
    svgEl(cell, 'ellipse', { rx: 7, ry: 4 }, 'bd-bio-rbc-dip');
  }
  // 引线点取在图形框里看得见的那段管子上（x = -290）
  for (var u0 = 0; bioAt(line, u0).p[0] < -290; u0 += 0.005);
  A['毛细血管'] = bioAt(line, u0).p; A['毛细血管.右'] = [200 * Math.cos(Math.PI / 6), 200 * Math.sin(Math.PI / 6)];
  A['红细胞'] = bioAt(line, 0.62).p; A['红细胞.左'] = bioAt(line, 0.3).p;
  if (gas) {
    lanes.forEach(function (off, j) {
      bioFlow(g, ray(O2, 40, 212, off), t + j / 6, { count: 2, cls: 'bd-bio-o2' });
      bioFlow(g, ray(CO2, 212, 40, off), t + j / 6 + 0.25, { count: 2, cls: 'bd-bio-co2' });
    });
    // 气体名称用画布坐标写，字号不随 scale 变；肺泡画小了一行放不下时分两行，都在肺泡腔里
    var ri = 169 * s;
    if (ri >= 150) {
      svgEl(host, 'text', { x: x + 36 * s, y: y - 20 * s, 'text-anchor': 'start' }, 'bd-label', '氧气');
      svgEl(host, 'text', { x: x - 6 * s, y: y - 20 * s, 'text-anchor': 'end' }, 'bd-label', '二氧化碳');
    } else {
      svgEl(host, 'text', { x: x - 10, y: y - 0.34 * ri, 'text-anchor': 'middle' }, 'bd-label', '二氧化碳');
      svgEl(host, 'text', { x: x + 0.42 * ri, y: y + 4, 'text-anchor': 'middle' }, 'bd-label', '氧气');
    }
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var o = hbSides(opts, ['肺泡', '肺泡壁', '毛细血管', '红细胞', '支气管分支末端'], [], ['支气管分支末端']);
  return bioFinish(root, anchors, o, [x - r, y - r, x + r, y + r]);
}
// 肺泡外那段毛细血管的中线（美术坐标的点列）：圆弧 + 两头各一段三次曲线转到直线，直线伸到画面外
function alvCapillary() {
  var R = 200, rad = Math.PI / 180, pts = [], k;
  var at = function (deg) { return [R * Math.cos(deg * rad), R * Math.sin(deg * rad)]; };
  var leave = function (deg, dir, u, flip) {
    var a = at(deg), tg = [Math.sin(deg * rad) * dir, -Math.cos(deg * rad) * dir];
    var b = [a[0] + tg[0] * 50 + u[0] * 110, a[1] + tg[1] * 50 + u[1] * 110], c1 = [a[0] + tg[0] * 55, a[1] + tg[1] * 55], c2 = [b[0] - u[0] * 55, b[1] - u[1] * 55];
    var seg = [];
    for (var j = 1; j <= 12; j++) { var q = j / 12, m = 1 - q; seg.push([0, 1].map(function (i) { return m * m * m * a[i] + 3 * m * m * q * c1[i] + 3 * m * q * q * c2[i] + q * q * q * b[i]; })); }
    seg.push([b[0] + u[0] * 320, b[1] + u[1] * 320]);
    return flip ? seg.reverse() : seg;
  };
  var n = function (v) { var l = Math.hypot(v[0], v[1]); return [v[0] / l, v[1] / l]; };
  pts = leave(120, -1, n([-1, 0.12]), true);
  for (k = 120; k >= -10; k -= 5) pts.push(at(k));
  return pts.concat(leave(-10, 1, n([0.62, -0.78]), false));
}

// 可重复的伪随机数：同一个 seed 每次排出同样的散点（血涂片里的细胞、遗传图解的模拟抽取）。bio-blood.js、bio-animal.js 用它。
function humRand(seed) { var v = seed * 9301 + 49297; return function () { v = (v * 9301 + 49297) % 233280; return v / 233280; }; }

// —— 结构图公用：登记结构、套高亮、画名称 ——

// 把 root 里的 data-part 组登记成结构，按 opts 高亮、画名称，返回 { parts, box }。anchors 里「名称.左」「名称.右」是名称放在那一侧时的备选点；
// 「名称.起」「名称.左.起」这类点是引线的起点（callouts 的 from）：圆点画在这里，引线先斜到对应的点再水平引出。
// mid：labels 为 true 时，锚点在 mid 左边的名称放左侧，默认取 box 的中线。
function bioFinish(root, anchors, opts, box, mid) {
  var parts = {}, hl = opts.highlight || [];
  [].forEach.call(root.querySelectorAll('[data-part]'), function (g) {
    var n = g.getAttribute('data-part');
    g.classList.add('bd-bio-part');
    if (hl.indexOf(n) >= 0) g.classList.add('bd-bio-focus');
    if (!parts[n]) {
      parts[n] = { anchor: anchors[n] || [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2] };
      Object.defineProperty(parts[n], 'el', { value: g });
      Object.defineProperty(parts[n], 'els', { value: [] });
    }
    parts[n].els.push(g);
  });
  if (opts.labels) bioLabels(root, parts, anchors, box, opts, mid == null ? (box[0] + box[2]) / 2 : mid);
  return { parts: parts, box: box };
}

// 名称画在两侧（共用部件 callouts），再把名称组登记成结构：点名称和点结构一样，高亮时一起变。
// labels 是名称数组时只标这几个结构（呼吸运动只标膈、肋骨、肋间肌、左肺、右肺）。
// 绘图函数可以在 opts 里另给两项（用 bioWith 复制一份再加，不改页面传进来的 opts）：
//   sides  { 名称: 'left' | 'right' | 'top' | 'bottom' }：labels 不是 'left' / 'right' 时，这几个名称放指定的一侧（用「名称.左」「名称.右」「名称.上」「名称.下」备选点），按教材的版式排；
//   elbow  true：引线横平竖直（callouts 的 elbow），教材的结构图都这样画；
//   notes  { 名称: 小字 }：名称下面再写一行小字（callouts 的 note），同时给 pitch: 96。
function bioLabels(root, parts, anchors, box, opts, mid) {
  var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, hl = opts.highlight || [];
  var only = Array.isArray(opts.labels) ? opts.labels : null;
  var items = Object.keys(parts).filter(function (n) { return !only || only.indexOf(n) >= 0; }).map(function (n) {
    var side = one || (opts.sides && opts.sides[n]) || null;
    var suf = side && { left: '.左', right: '.右', top: '.上', bottom: '.下' }[side];
    var k = suf && anchors[n + suf] ? n + suf : n, a = anchors[k] || parts[n].anchor;
    parts[n].anchor = anchors[k + '.起'] || a;
    return { name: n, at: a, side: side, from: anchors[k + '.起'], note: opts.notes && opts.notes[n] };
  });
  var groups = callouts(root, items, box, { side: one, mid: mid, highlight: hl, hidden: opts.hidden, elbow: opts.elbow, pitch: opts.pitch });
  Object.keys(groups).forEach(function (n) {
    groups[n].classList.add('bd-bio-part');
    if (hl.indexOf(n) >= 0) groups[n].classList.add('bd-bio-focus');
    Object.defineProperty(parts[n], 'label', { value: groups[n] });
  });
}

// 大括号把同一侧的几个名称归成一组，组名写在括号外（教材「呼吸道」的画法）。labs 是成员的名称组（callouts 返回的 <g>），
// 有一个没画或不在同一侧时不画，返回 null。focus 为真时括号和组名用焦点色、加荧光底；blank 为真时组名换成空白框。
function bioBrace(root, name, labs, focus, blank) {
  var side = null, ys = [], edge = null;
  for (var i = 0; i < labs.length; i++) {
    if (!labs[i]) return null;
    var t = labs[i].querySelector('text'), r = labs[i].querySelector('.bd-callout-blank'), x0, x1, sd;
    if (t) {
      var w = textWidth(t, 32 * t.textContent.length), tx = +t.getAttribute('x');
      sd = t.getAttribute('text-anchor') === 'end' ? 'left' : 'right';
      x0 = sd === 'right' ? tx : tx - w; x1 = sd === 'right' ? tx + w : tx;
      ys.push(+t.getAttribute('y') - 11);
    } else if (r) {
      x0 = +r.getAttribute('x'); x1 = x0 + +r.getAttribute('width');
      sd = x0 > +labs[i].querySelector('.bd-callout-dot').getAttribute('cx') ? 'right' : 'left';
      ys.push(+r.getAttribute('y') + 24);
    } else return null;
    if (side && side !== sd) return null;
    side = sd;
    edge = edge == null ? (side === 'right' ? x1 : x0) : side === 'right' ? Math.max(edge, x1) : Math.min(edge, x0);
  }
  var dir = side === 'right' ? 1 : -1, bx = edge + dir * 14, d = 10;
  var y0 = Math.min.apply(null, ys) - 20, y1 = Math.max.apply(null, ys) + 20, ym = (y0 + y1) / 2, cx = bx + dir * d, tip = bx + dir * 2 * d;
  var path = 'M ' + bx + ' ' + y0 + ' Q ' + cx + ' ' + y0 + ' ' + cx + ' ' + (y0 + d) + ' V ' + (ym - d) + ' Q ' + cx + ' ' + ym + ' ' + tip + ' ' + ym +
    ' Q ' + cx + ' ' + ym + ' ' + cx + ' ' + (ym + d) + ' V ' + (y1 - d) + ' Q ' + cx + ' ' + y1 + ' ' + bx + ' ' + y1;
  var g = svgEl(root, 'g', { 'data-group': name }, 'bd-callout' + (focus ? ' bd-callout-focus' : ''));
  svgEl(g, 'path', { d: path }, 'bd-callout-halo');
  svgEl(g, 'path', { d: path }, 'bd-bio-brace');
  var tx2 = tip + dir * 10;
  if (blank) {
    svgEl(g, 'rect', { x: side === 'right' ? tx2 : tx2 - 128, y: ym - 24, width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
  } else {
    var tag = focus ? svgEl(g, 'rect', { y: ym - 26, height: 52, rx: 8 }, 'bd-callout-tag') : null;
    var t2 = svgEl(g, 'text', { x: tx2, y: ym + 11, 'text-anchor': side === 'right' ? 'start' : 'end' }, 'bd-label', name);
    if (tag) { var w2 = textWidth(t2, 32 * name.length) + 24; tag.setAttribute('x', side === 'right' ? tx2 - 12 : tx2 - w2 + 12); tag.setAttribute('width', w2); }
  }
  return g;
}

// 复制 opts 再加几项，绘图函数给 bioFinish 加 sides、elbow 时用
function bioWith(opts, extra) {
  var o = {}, k;
  for (k in opts) o[k] = opts[k];
  for (k in extra) o[k] = extra[k];
  return o;
}

// —— 呼吸系统的几何（坐标原点是气管分叉处，单位同 scale 1） ——

// 两肺：lat 外侧缘（上→下），med 内侧缘（下→上），medX 肺底内端的 x；肺底按膈的形状由代码补上。fis 肺裂。side −1 是图左（右肺）。
// 两肺的外形（呼气末）：外侧缘 lat 从肺尖到肋膈角，内侧缘 med 从肺底到肺尖。图右的左肺内侧缘上段和右肺对称，
// 下段是心切迹：以 (20, 150) 为心、半径 62 的一段圆弧，往外凹进去，下面是左肺小舌。教材这张图不分肺叶，不画肺裂。
var RESP_LUNGS = [
  { side: -1, medX: -16,
    lat: [[-46, -112], [-74, -132], [-108, -128], [-142, -104], [-172, -66], [-196, -16], [-212, 42], [-222, 104], [-226, 170], [-226, 236]],
    med: [[-18, 224], [-20, 180], [-24, 134], [-36, 92], [-48, 52], [-42, 16], [-30, -22], [-26, -62], [-28, -92]] },
  { side: 1, medX: 26,
    lat: [[48, -112], [76, -132], [110, -128], [144, -104], [174, -66], [198, -16], [214, 42], [224, 104], [228, 170], [228, 240]],
    med: [[30, 226]].concat([-60, -40, -20, 0, 20, 40, 60].map(function (d) {
      var a = d * Math.PI / 180; return [Math.round(20 + 62 * Math.cos(a)), Math.round(150 - 62 * Math.sin(a))];
    }), [[42, 16], [30, -22], [26, -62], [28, -92]]) },
];

// 支气管：[x0, y0, x1, y1, 粗细]。前两段是图左（右）主支气管，再两段是图右（左）主支气管；右主支气管短粗、较直，左主支气管细长、较斜。
// 主支气管以下按规则分支：每一级分成两支，各偏 ±30°，长度乘 0.68、粗细乘 0.7，末端约 4 宽，分到肺尖和肋膈角附近。
// 每一段画之前查两件事：末端在肺里、离肺的边缘够远；和已有的各段（除了它接着的那段）留出空隙。不满足就偏一点方向、缩短再试，还不行就不画，
// 所以分支只分不合，末梢不会连成环。每侧三支：上叶支气管斜向上外，一支平伸向外，下叶支气管向下外。
// airway 记下从主支气管一直走「靠外下」那一支的路，给气流颗粒走；spots 是肺实质上没有支气管的点，给肺的名称引线用。
var RESP_TREE = (function () {
  var T = [[-4, -10, -30, 18, 32], [-30, 18, -56, 46, 29], [4, -10, 40, 22, 30], [40, 22, 76, 48, 27]];
  var lungs = RESP_LUNGS.map(function (L) { return respLung(L, 0).outline; });
  var lungOf = function (side) { return lungs[side < 0 ? 0 : 1]; };
  var inLung = function (side, p, m) { var o = lungOf(side); return humInside(o, p[0], p[1]) && respEdge(o, p) > m; };
  var clear = function (a, e, w, from) {
    return T.every(function (q) {
      if (q === from || (q[0] === a[0] && q[1] === a[1])) return true;
      return respSegDist(a, e, [q[0], q[1]], [q[2], q[3]]) > (w + q[4]) / 2 + 7;
    });
  };
  var paths = { '-1': [], '1': [] };
  function grow(side, from, ang, len, w, depth, main, root) {
    // 先按原方向一次次缩短，再左右各偏 0.25 弧度试
    var p = [from[2], from[3]], e = null, seg = null, tries = [[0, 1], [0, 0.8], [0, 0.64], [0, 0.51], [0.25, 0.8], [-0.25, 0.8], [0.25, 0.6], [-0.25, 0.6]];
    for (var k = 0; k < tries.length && !e; k++) {
      var a = ang + tries[k][0], l = len * tries[k][1];
      var q = [p[0] + Math.cos(a) * l, p[1] + Math.sin(a) * l], mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      // 从主支气管上分出的一支起点在纵隔里，只查末端
      if (inLung(side, q, w / 2 + 9) && (root || inLung(side, mid, w / 2 + 6)) && clear(p, q, w, from)) { e = q; ang = a; len = l; }
    }
    if (!e) return false;
    seg = [bioR(p[0]), bioR(p[1]), bioR(e[0]), bioR(e[1]), bioR(w)];
    T.push(seg);
    if (main) paths[side].push([seg[2], seg[3]]);
    if (depth === 0) return true;
    var d = 30 * Math.PI / 180, down = function (a) { return Math.cos(a) * side + Math.sin(a); };   // 偏外下的一支排在前面
    var got = [ang - d, ang + d].sort(function (a, b) { return down(b) - down(a); }).map(function (a, i) {
      return grow(side, seg, a, len * 0.68, Math.max(4, w * 0.7), depth - 1, main && i === 0);
    });
    // 两支都长不出来时顺着原方向接一小段变细的，末端不留粗钝的头
    if (!got[0] && !got[1]) grow(side, seg, ang, len * 0.6, Math.max(4, w * 0.6), 0, false);
    return true;
  }
  [-1, 1].forEach(function (sx) {
    var main = sx < 0 ? T[1] : T[3], up = sx < 0 ? T[0] : T[2], deg = function (a) { return a * Math.PI / 180; };
    paths[sx].push([main[2], main[3]]);
    // 下叶：从主支气管末端向下外；平伸的一支：从末端向外；上叶：从主支气管中段斜向上外
    grow(sx, main, deg(sx < 0 ? 112 : 68), 80, 22, 6, true);
    grow(sx, main, deg(sx < 0 ? 170 : 10), 60, 16, 5, false);
    grow(sx, up, deg(sx < 0 ? -128 : -52), 66, 19, 5, false, true);
  });
  // 末梢（后面没有再分的一段）最粗 6，不留粗钝的头
  T.forEach(function (q) { if (!T.some(function (r) { return r[0] === q[2] && r[1] === q[3]; })) q[4] = Math.min(q[4], 6); });
  T.paths = paths;
  // 肺实质上离支气管最远的点：在 target 附近 60 以内找，用于名称的锚点
  T.spot = function (side, target) {
    var best = target, score = -1;
    for (var dx = -60; dx <= 60; dx += 6) for (var dy = -60; dy <= 60; dy += 6) {
      var q = [target[0] + dx, target[1] + dy];
      if (!inLung(side, q, 16)) continue;
      var m = Math.min.apply(null, T.map(function (r) { return respSegDist(q, q, [r[0], r[1]], [r[2], r[3]]) - r[4] / 2; }));
      var sc = Math.min(m, 50) - Math.hypot(dx, dy) * 0.04;
      if (sc > score) { score = sc; best = q; }
    }
    return best;
  };
  return T;
})();
// 点到外形折线的最近距离
function respEdge(poly, p) {
  var m = Infinity;
  for (var i = 0; i < poly.length; i++) m = Math.min(m, respSegDist(p, p, poly[i], poly[(i + 1) % poly.length]));
  return m;
}
// 两条线段之间的最近距离（相交时为 0）
function respSegDist(a, b, c, d) {
  var pt = function (p, q, r) {
    var vx = r[0] - q[0], vy = r[1] - q[1], l = vx * vx + vy * vy, u = l ? Math.max(0, Math.min(1, ((p[0] - q[0]) * vx + (p[1] - q[1]) * vy) / l)) : 0;
    return Math.hypot(p[0] - q[0] - u * vx, p[1] - q[1] - u * vy);
  };
  var cr = function (p, q, r) { return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); };
  if (cr(a, b, c) * cr(a, b, d) < 0 && cr(c, d, a) * cr(c, d, b) < 0) return 0;
  return Math.min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b));
}

// 肺的名称锚点：落在没有支气管的肺实质上
var RESP_SPOTS = { 左肺: RESP_TREE.spot(1, [200, 150]), '左肺.左': RESP_TREE.spot(1, [100, 240]), 右肺: RESP_TREE.spot(-1, [-190, 150]), '右肺.右': RESP_TREE.spot(-1, [-60, 200]) };

// 气流颗粒走的路：鼻孔 → 鼻腔（中、下鼻甲之间）→ 咽 → 喉 → 气管 → 分叉处；再顺着支气管分到两肺的下叶
var RESP_AIRWAY = {
  trunk: [[-158, -420], [-136, -440], [-90, -450], [-30, -452], [16, -448], [46, -444], [58, -410], [58, -350], [50, -300], [28, -276], [6, -250], [0, -214], [0, -160], [0, -80], [0, -14]],
  left: [[-30, 18]].concat(RESP_TREE.paths[-1]),
  right: [[40, 22]].concat(RESP_TREE.paths[1]),
};

// 膈的上缘 y（x 处，呼吸程度 b）：两个穹顶，右穹顶（图左）高一些，中间中心腱略低。吸气时穹顶下降、变平，两侧附着处几乎不动。
function respDome(x, b) {
  function bump(c) { var u = (x - c) / 140; return Math.abs(u) < 1 ? Math.pow(1 - u * u, 1.3) : 0; }
  return 315 - 6 * b - (110 - 50 * b) * bump(-105) - (100 - 45 * b) * bump(105);
}

// 呼气末（b = 0）画的点随呼吸移到哪里：越往下、越靠外移得越多，肺底正好落在膈上。
function respWarp(p, b) {
  var x = p[0], y = p[1], k = Math.max(0, Math.min(1, (y + 130) / 380));
  var x2 = x + (x < 0 ? -1 : 1) * 18 * b * k * Math.min(1, Math.abs(x) / 200);
  var d0 = respDome(x, 0), f = Math.max(0, Math.min(1, (y + 130) / (d0 + 130)));
  return [x2, y + (respDome(x2, b) - d0) * f * f];
}

// 一侧肺在呼吸程度 b 时的外形：外侧缘、贴着膈的肺底、内侧缘。corner 是肋膈角（外侧缘最低点）。
function respLung(L, b) {
  var W = function (p) { return respWarp(p, b); };
  var lat = L.lat.map(W), med = L.med.map(W), base = [];
  var xa = lat[lat.length - 1][0], xb = W([L.medX, respDome(L.medX, 0) + 4])[0];
  for (var i = 0; i <= 8; i++) { var xx = xa + (xb - xa) * i / 8; base.push([xx, respDome(xx, b) + 4]); }
  return { side: L.side, lat: lat, corner: base[0], outline: lat.concat(base, med) };
}

// 一侧胸壁：顺着肺外侧缘向外 40 宽的一条带，里面是肋间肌，八根肋骨斜穿过去（后段从肺后面来，外端低）。带子下端伸到肋膈角下面、平着截断，盖住膈的两端。
// 吸气时肋骨向上抬、变平，整条带随肺外移。返回 band、fibers、ribs 三条路径，和箭头、引线用的点。
function respWall(L, b) {
  var side = L.side, pts = L.lat.slice(3).concat([L.corner, [L.corner[0] + side * 2, L.corner[1] + 40]]);
  var line = bioMeasure(bioSample(pts, false, 8));
  function frame(u) { var q = bioAt(line, u), T = [Math.cos(q.angle), Math.sin(q.angle)]; return { p: q.p, T: T, n: [side * T[1], -side * T[0]] }; }
  function off(f, a, c) { return [f.p[0] + f.n[0] * a + f.T[0] * c, f.p[1] + f.n[1] * a + f.T[1] * c]; }
  var inner = [], outer = [], fibers = '', ribs = '', i, f;
  for (i = 0; i <= 60; i++) {
    f = frame(i / 60);
    var taper = Math.min(1, i / 60 / 0.07);
    inner.push(off(f, -12, 0)); outer.push(off(f, -12 + 44 * Math.sqrt(Math.max(0, taper)), 0));
  }
  for (i = 0; i <= line.len; i += 12) { f = frame(i / line.len); fibers += 'M ' + bioPt(off(f, -12, 0)) + ' L ' + bioPt(off(f, 36, -16)) + ' '; }
  var tilt = 20 - 12 * b, lift = 8 * b, out = {};
  for (i = 0; i < 8; i++) {
    var u = 0.08 + i * 0.1;
    f = frame(u);
    var a = off(f, -18, -4 - lift), e = off(f, 23, tilt - lift), c = off(f, 3, (tilt - 4) / 2 - lift - 6);
    ribs += 'M ' + bioPt(a) + ' Q ' + bioPt(c) + ' ' + bioPt(e) + ' ';
    if (i === 3) out.rib = off(f, 12, tilt / 2 - lift - 2);
    if (i === 4) { out.mid = e; out.n = f.n; out.T = f.T; }
    if (i === 5) out.gap = off(frame(u + 0.0525), 16, 6);
  }
  out.band = bioPoly(inner.concat(outer.reverse())) + ' Z';
  out.fibers = fibers;
  out.ribs = ribs;
  return out;
}

// —— 生物图公用的小工具 ——

var BIO_UID = 0;
function bioUid(pre) { return pre + '-' + (++BIO_UID); }
function bioR(v) { return Math.round(v * 10) / 10; }
function bioPt(p) { return bioR(p[0]) + ' ' + bioR(p[1]); }
function bioPoly(pts) { return 'M ' + pts.map(bioPt).join(' L '); }

// 过 pts 各点的平滑曲线（Catmull-Rom 样条换成三次贝塞尔）。closed 为真时首尾相接。
function bioCurve(pts, closed) {
  var n = pts.length, d = 'M ' + bioPt(pts[0]);
  for (var i = 0; i < (closed ? n : n - 1); i++) {
    var c = bioCtrl(pts, i, closed);
    d += ' C ' + bioPt(c[0]) + ' ' + bioPt(c[1]) + ' ' + bioPt(pts[(i + 1) % n]);
  }
  return d + (closed ? ' Z' : '');
}
function bioCtrl(pts, i, closed) {
  var n = pts.length, at = function (j) { return pts[closed ? (j + n) % n : Math.max(0, Math.min(n - 1, j))]; };
  var p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2);
  return [[p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6], [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6]];
}
// 同一条曲线上取点，每段 k 个，算墙带、颗粒路径用
function bioSample(pts, closed, k) {
  var n = pts.length, out = [pts[0]];
  for (var i = 0; i < (closed ? n : n - 1); i++) {
    var c = bioCtrl(pts, i, closed), p1 = pts[i], p2 = pts[(i + 1) % n];
    for (var j = 1; j <= k; j++) {
      var t = j / k, m = 1 - t;
      out.push([m * m * m * p1[0] + 3 * m * m * t * c[0][0] + 3 * m * t * t * c[1][0] + t * t * t * p2[0],
                m * m * m * p1[1] + 3 * m * m * t * c[0][1] + 3 * m * t * t * c[1][1] + t * t * t * p2[1]]);
    }
  }
  return out;
}
// 折线的累计长度；bioAt(line, u) 取长度比例 u 处的点和那一段的方向角
function bioMeasure(pts) {
  var cum = [0];
  for (var i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return { pts: pts, cum: cum, len: cum[cum.length - 1] };
}
function bioAt(line, u) {
  var L = Math.max(0, Math.min(1, u)) * line.len, i = 1;
  while (i < line.cum.length - 1 && line.cum[i] < L) i++;
  var a = line.pts[i - 1], e = line.pts[i], seg = line.cum[i] - line.cum[i - 1] || 1, k = (L - line.cum[i - 1]) / seg;
  return { p: [a[0] + (e[0] - a[0]) * k, a[1] + (e[1] - a[1]) * k], angle: Math.atan2(e[1] - a[1], e[0] - a[0]) };
}

// 气管、支气管上的软骨环（教材画成黄色）：segs 里每段 [x0, y0, x1, y1, 粗细] 每隔 step 横画一道
function bioRings(parent, segs, step) {
  var d = '';
  segs.forEach(function (q) {
    var dx = q[2] - q[0], dy = q[3] - q[1], L = Math.hypot(dx, dy), nx = -dy / L, ny = dx / L, h = q[4] * 0.4;
    for (var l = step / 2; l < L; l += step) {
      var cx = q[0] + dx * l / L, cy = q[1] + dy * l / L;
      d += 'M ' + bioR(cx - nx * h) + ' ' + bioR(cy - ny * h) + ' L ' + bioR(cx + nx * h) + ' ' + bioR(cy + ny * h) + ' ';
    }
  });
  svgEl(parent, 'path', { d: d }, 'bd-bio-airway-ring');
}
// 运动方向箭头（焦点色）
function bioArrow(parent, a, e) {
  var ang = Math.atan2(e[1] - a[1], e[0] - a[0]), c = Math.cos(ang), s = Math.sin(ang);
  var l = [e[0] - c * 18 + s * 12, e[1] - s * 18 - c * 12], r = [e[0] - c * 18 - s * 12, e[1] - s * 18 + c * 12];
  svgEl(parent, 'path', { d: 'M ' + bioPt(a) + ' L ' + bioPt(e) + ' M ' + bioPt(l) + ' L ' + bioPt(e) + ' L ' + bioPt(r) }, 'bd-main bd-observe');
}
// 宽箭头色带：气体扩散方向，颗粒在上面走
function bioBand(parent, ab, cls) {
  var a = ab[0], e = ab[1], ang = Math.atan2(e[1] - a[1], e[0] - a[0]), c = Math.cos(ang), s = Math.sin(ang), w = 26, hw = 40, hl = 36;
  var P = function (along, side) { return [a[0] + c * along - s * side, a[1] + s * along + c * side]; }, L = Math.hypot(e[0] - a[0], e[1] - a[1]);
  svgEl(parent, 'path', { d: bioPoly([P(0, -w), P(L - hl, -w), P(L - hl, -hw), P(L, 0), P(L - hl, hw), P(L - hl, w), P(0, w)]) + ' Z' }, cls);
}

// 颗粒沿路径走：points 是折线（画布坐标），t 是时刻（每增加 1，颗粒走完一整条路）。
// opts = { count（颗粒数，默认 6，均匀排开）, cls（样式类：'bd-bio-airdot' 空气（默认）、'bd-bio-o2' 氧气、'bd-bio-co2' 二氧化碳）,
//          r（半径，默认 8）, dir（−1 时倒着走）, fade（默认 true：两端淡入淡出，循环时不跳） }。返回各颗粒的位置。
// 呼吸运动里把 t 设为 k × 呼吸程度：吸气时颗粒往肺里走，呼气时退出来，转换时停住。
function bioFlow(parent, points, t, opts) {
  opts = opts || {};
  var n = opts.count || 6, line = bioMeasure(points), g = svgEl(parent, 'g', {}), out = [];
  for (var i = 0; i < n && line.len > 0; i++) {
    var u = (((i / n + (opts.dir < 0 ? -t : t)) % 1) + 1) % 1, q = bioAt(line, u);
    var a = opts.fade === false ? 1 : Math.max(0, Math.min(1, u / 0.1, (1 - u) / 0.1));
    svgEl(g, 'circle', { cx: bioR(q.p[0]), cy: bioR(q.p[1]), r: opts.r || 8, opacity: bioR(a) }, opts.cls || 'bd-bio-airdot');
    out.push(q.p);
  }
  return out;
}

// 放大镜：原图上 from = [x, y, r] 一圈，放大处 to = [x, y, R] 一圈，两条外公切线连起来，看得出「这一圈放大到那里」。
// 先画切线和放大圈的白底，页面随后把放大的图画进去，裁到返回的 inner 半径以内（alveolus 的 clip）。opts.back 为 false 时不铺白底。
function bioZoom(parent, from, to, opts) {
  opts = opts || {};
  var g = svgEl(parent, 'g', {}), dx = to[0] - from[0], dy = to[1] - from[1], d = Math.hypot(dx, dy), lines = [];
  if (d > Math.abs(to[2] - from[2])) {
    var base = Math.atan2(dy, dx), al = Math.acos((from[2] - to[2]) / d);
    [al, -al].forEach(function (k) {
      var c = Math.cos(base + k), s = Math.sin(base + k);
      lines.push([[from[0] + from[2] * c, from[1] + from[2] * s], [to[0] + to[2] * c, to[1] + to[2] * s]]);
    });
  }
  lines.forEach(function (l) { svgEl(g, 'path', { d: bioPoly(l) }, 'bd-bio-zoom-line'); });
  if (opts.back !== false) svgEl(g, 'circle', { cx: to[0], cy: to[1], r: to[2] }, 'bd-bio-zoom-back');
  [from, to].forEach(function (c) {
    svgEl(g, 'circle', { cx: c[0], cy: c[1], r: c[2] }, 'bd-bio-zoom-halo');
    svgEl(g, 'circle', { cx: c[0], cy: c[1], r: c[2] }, 'bd-bio-zoom');
  });
  return { lines: lines, inner: to[2] - 4 };
}

// ======== 植物（原 bio-plant.js 合并）========

/* 器材 · 生物 · 植物：flower（桃花纵剖），seed（菜豆种子、玉米种子），leaf（叶片结构立体切块），stoma（气孔表面观），rootTip（根尖纵切）。
 * 依赖 biology.js 的 bioFinish、bioFlow、bioCurve 等公用函数，接口同 cell、heart（见 biology.js 开头）：
 *   scale、highlight、hidden、labels（true / 'left' / 'right' / 名称数组），每个结构一个 data-part 组，返回 { parts, box, ... }。
 * 另有「结构组」：雌蕊 =（柱头、花柱、子房），雄蕊 =（花药、花丝），胚 =（胚芽、胚轴、胚根、子叶），表皮 =（上表皮、下表皮）。
 *   highlight、labels 里写组名等于写全部成员。教材用大括号的组（雌蕊、雄蕊）名称标注时画大括号；labels 是名称数组时，写了组名的组都画。
 *   返回值 groups = { 组名: [成员] }；parts[组名].els 是成员的全部 <g>，label 是大括号组。页面淡出、绑点击时跳过组名（只处理成员），
 *   否则成员会被组名那一项再淡出一次。hidden 不展开组名：hidden 里写「雄蕊」只把大括号旁的组名换成空白框。
 *   同侧名称里夹着别的结构时（例如 labels: 'left' 全放一侧）不画大括号。 */

// 桃花纵剖：人教版七上图 3-21。(x, y) 是子房中心，scale 1 时约 880 宽、575 高（花瓣尖到尖、后面花瓣顶到花柄底）。
// opts = { tube（0…1：花粉管从柱头上的花粉粒长出，穿过花柱进入子房，到达胚珠；1 时精子到达胚珠）, 以及共用 opts }。
// 结构：花瓣、萼片、花托、花柄、花药、花丝、柱头、花柱、子房、胚珠；组：雄蕊、雌蕊。
// 另返回 pollen（画布坐标折线：右上一枚花药 → 柱头，给 bioFlow 跑花粉，传粉用）、tube（柱头 → 胚珠的花粉管路径）、ovule（胚珠中心）。
function flower(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, tube = Math.max(0, Math.min(1, +opts.tube || 0));
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'flower', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  var TUBE = [[4, -366], [1, -350], [0, -260], [0, -160], [0, -60], [0, -30], [-1, -17], [-2, -6]];
  if (tube > 0) {
    // 花粉粒落在柱头上，长出花粉管；管尖带两个精子
    var line = bioMeasure(bioSample(TUBE, false, 8)), pts = [], n = 40;
    for (var i = 0; i <= n; i++) pts.push(bioAt(line, tube * i / n).p);
    var tg = svgEl(g, 'g', {});
    svgEl(tg, 'path', { d: bioPoly(pts), style: 'stroke-width: 5px' }, 'bd-main bd-observe');
    var tip = pts[pts.length - 1];
    svgEl(tg, 'circle', { cx: bioR(tip[0]), cy: bioR(tip[1] - 6), r: 3.5 }, 'bd-bio-sperm');
    svgEl(tg, 'circle', { cx: bioR(tip[0]), cy: bioR(tip[1] - 14), r: 3.5 }, 'bd-bio-sperm');
    svgEl(tg, 'circle', { cx: 8, cy: -372, r: 9 }, 'bd-bio-pollen');
  }
  look.front();
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var out = plantFinish(root, anchors, opts, [x - 440 * s, y - 482 * s, x + 440 * s, y + 92 * s], x, { '雌蕊': ['柱头', '花柱', '子房'], '雄蕊': ['花药', '花丝'] }, ['雌蕊', '雄蕊']);
  out.pollen = [P([187, -330]), P([140, -400]), P([60, -410]), P([8, -372])];
  out.tube = TUBE.map(P);
  out.ovule = P([-2, 7]);
  return out;
}

// 种子纵剖：人教版七上图 3-10。(x, y) 是种子中心，scale 1 时菜豆约 287×492，玉米约 239×488。
// opts = { type: 'bean' 菜豆（默认）| 'corn' 玉米, iodine（玉米：滴碘液后胚乳变蓝，其余不变）, 以及共用 opts }。
// 菜豆：种皮、胚芽、胚轴、胚根、子叶（两片子叶，去掉一片后看到的内面）；玉米：果皮和种皮、胚乳、子叶（一片）、胚芽、胚轴、胚根。组：胚。
// 教材把名称都标在右侧（两图并排），并排时传 labels: 'right'。
function seed(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, corn = opts.type === 'corn';
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, corn ? 'seed-corn' : 'seed-bean', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  if (corn && opts.iodine) art(g, 'seed-corn-iodine', 0, 0);
  // 胚乳高亮：沿胚乳自己的轮廓（果皮内缘加上和子叶的分界）画一圈焦点色内框，不用向外扩的光圈（那样会落在果皮外、又被子叶挡住）
  if (corn) [].forEach.call(g.querySelectorAll('[data-part="胚乳"]'), function (eg) {
    var d = eg.querySelector('path').getAttribute('d'), id = bioUid('bd-rbp-endo');
    svgEl(svgEl(eg, 'clipPath', { id: id }), 'path', { d: d });
    svgEl(eg, 'path', { d: d, 'clip-path': 'url(#' + id + ')' }, 'bd-rbp-ring');
    eg.classList.add('bd-rbp-ringed');
  });
  look.front();
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var b = corn ? [-120, -243, 119, 245] : [-142, -244, 145, 248];
  return plantFinish(root, anchors, opts, [x + b[0] * s, y + b[1] * s, x + b[2] * s, y + b[3] * s], x, { '胚': ['胚芽', '胚轴', '胚根', '子叶'] });
}

// 叶片的结构：人教版七上图 3-29，立体切块。(x, y) 是正面（横切面）中心，scale 1 时约 700 宽、350 高（不含气体箭头）。
// opts = { open（气孔开闭 0 闭合 … 1 张开，默认 1：保卫细胞吸水膨胀，两个细胞之间的缝变宽）,
//          gas（true 时画气体：水蒸气从叶内经气孔散出，二氧化碳由气孔进入叶肉；气孔闭合时不画颗粒）, t（气体颗粒的时刻，每增加 1 走完一趟）, 以及共用 opts }。
// 结构：上表皮、叶肉、下表皮、叶脉、气孔、保卫细胞；组：表皮。
// 另返回 stoma（气孔中心，给 bioZoom 放大成 stoma() 表面观）、gas = { h2o, co2 }（画布坐标折线，给页面自己跑颗粒）。
function leaf(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, open = Math.max(0, Math.min(1, opts.open == null ? 1 : +opts.open));
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'leaf', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  var c = A.stoma, gap = 2 + 14 * open, YP = -112, YE = 96, YB = 134, G = 30, yc = (YE + YB) / 2;   // 栅栏层顶、下表皮上下缘；G：气孔缺口半宽
  delete A.stoma;
  // 气体：水蒸气从叶内经气孔散向左下方，二氧化碳从更左下方经气孔进入叶肉。两支细箭头画在叶片外，彼此分开
  var H2O = [[c[0] + 14, 30], [c[0] + 10, 62], [c[0] + 4, 92], [c[0] + 2, c[1]], [c[0] - 10, 152], [c[0] - 44, 236]];
  var CO2 = [[c[0] - 168, 232], [c[0] - 42, 168], [c[0] - 4, c[1] + 6], [c[0] - 3, c[1]], [c[0] - 2, 92], [c[0] - 4, 62], [c[0] - 8, 30]];
  var gas = opts.gas && open > 0.15;
  function gasArrow(a, e, kind) {
    var dx = e[0] - a[0], dy = e[1] - a[1], L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L, h = 18, m = [e[0] - ux * h, e[1] - uy * h];
    var shaft = 'M ' + bioPt(a) + ' L ' + bioPt(m);
    svgEl(g, 'path', { d: shaft }, 'bd-rbp-gas-ink');
    svgEl(g, 'path', { d: shaft }, 'bd-rbp-gas bd-rbp-gas-' + kind);
    svgEl(g, 'path', { d: 'M ' + bioPt(e) + ' L ' + bioPt([m[0] - uy * 10, m[1] + ux * 10]) + ' L ' + bioPt([m[0] + uy * 10, m[1] - ux * 10]) + ' Z' }, 'bd-rbp-gas-head bd-rbp-gas-head-' + kind);
  }
  if (gas) {
    gasArrow([c[0] - 10, 152], [c[0] - 44, 236], 'h2o');
    gasArrow([c[0] - 168, 232], [c[0] - 42, 168], 'co2');
  }
  // 气孔：两个保卫细胞之间的孔，向上通到海绵层里的空腔（同一种间隙色），向下通到叶外
  var pg = svgEl(g, 'g', { 'data-part': '气孔' }), k2 = 3 + 4 * open;
  svgEl(pg, 'rect', { x: bioR(c[0] - gap / 2 - 2 * k2), y: YE, width: bioR(gap + 4 * k2), height: YB - YE }, 'bd-bio-airspace');
  // 保卫细胞横切：一对左右对称的肾形细胞，和下表皮一样高，外侧紧贴相邻的表皮细胞，靠气孔的一侧向外凹；吸水膨胀时两细胞之间的孔变宽。平涂一色
  var gg = svgEl(g, 'g', { 'data-part': '保卫细胞' });
  [-1, 1].forEach(function (d) {
    var ix = c[0] + d * gap / 2, ox = c[0] + d * G;
    svgEl(gg, 'path', { d: 'M ' + ox + ' ' + YE + ' L ' + ox + ' ' + YB + ' H ' + bioR(ix + d * 8) + ' Q ' + bioR(ix) + ' ' + YB + ' ' + bioR(ix) + ' ' + (YB - 10) +
      ' Q ' + bioR(ix + d * 2 * k2) + ' ' + yc + ' ' + bioR(ix) + ' ' + (YE + 10) + ' Q ' + bioR(ix) + ' ' + YE + ' ' + bioR(ix + d * 8) + ' ' + YE + ' Z' }, 'bd-rbp-guard-sm');
  });
  if (gas) {
    [-5, 5].forEach(function (off, j) {
      var sh = function (p) { return [p[0] + off, p[1]]; };
      bioFlow(g, H2O.map(sh), (+opts.t || 0) + j * 0.12, { count: 4, cls: 'bd-bio-h2o', r: 6 });
      bioFlow(g, CO2.map(sh), (+opts.t || 0) + j * 0.12 + 0.06, { count: 4, cls: 'bd-bio-co2', r: 6 });
    });
  }
  var gx = (gap / 2 + G) / 2;
  A['保卫细胞'] = [c[0] + gx, yc]; A['保卫细胞.左'] = [c[0] - gx, yc];
  A['气孔'] = [c[0], yc];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  if (gas) {
    svgEl(root, 'text', { x: x + (c[0] - 36) * s, y: y + 274 * s, 'text-anchor': 'middle' }, 'bd-label', '水蒸气');
    svgEl(root, 'text', { x: x + (c[0] - 178) * s, y: y + 244 * s, 'text-anchor': 'end' }, 'bd-label', '二氧化碳');
  }
  // 气孔、保卫细胞的名称另画（见下），其余名称照常
  var low = ['保卫细胞', '气孔'], one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, o = opts;
  var want = !opts.labels ? [] : low.filter(function (n) { return !Array.isArray(opts.labels) || opts.labels.indexOf(n) >= 0; });
  if (opts.labels) {
    var list = Array.isArray(opts.labels) ? opts.labels.filter(function (n) { return low.indexOf(n) < 0; }) : ['上表皮', '叶肉', '下表皮', '叶脉'], sides = {};
    list.forEach(function (n) { if (one) sides[n] = one; });
    o = bioWith(opts, { labels: list, sides: sides });
  }
  var box = [x - 300 * s, y - 216 * s, x + 404 * s, y + YB * s];
  var out = plantFinish(root, anchors, o, box, x - 60 * s, { '表皮': ['上表皮', '下表皮'] });
  // 叶肉：照教材用大括号盖住栅栏层和海绵层（右侧名称括侧面的远棱，左侧名称括正面的左棱）。括号范围里有别的引线时仍用引线
  var ml = out.parts['叶肉'] && out.parts['叶肉'].label;
  if (ml) {
    var mt = ml.querySelector('text'), mb = ml.querySelector('.bd-callout-blank'), dot = ml.querySelector('.bd-callout-dot');
    var right = +dot.getAttribute('cx') < (mt ? +mt.getAttribute('x') : +mb.getAttribute('x')), dir = right ? 1 : -1;
    var y0 = y + (right ? YP - 66 : YP) * s + 4, y1 = y + (right ? YE - 66 : YE) * s - 4, ym = (y0 + y1) / 2;
    var clash = Object.keys(out.parts).some(function (n) {
      var q = out.parts[n]; if (n === '叶肉' || !q.label || q.label === ml) return false;
      var t = q.label.querySelector('text'), bl = q.label.querySelector('.bd-callout-blank'), tx0 = t ? +t.getAttribute('x') : bl ? +bl.getAttribute('x') : null;
      return tx0 != null && (tx0 > q.anchor[0]) === right && q.anchor[1] > y0 && q.anchor[1] < y1;
    });
    if (!clash) {
      var bx = (right ? box[2] : box[0]) + dir * 50, dd = 10, cx2 = bx + dir * dd, tip = bx + dir * 2 * dd;
      var bp = 'M ' + bx + ' ' + y0 + ' Q ' + cx2 + ' ' + y0 + ' ' + cx2 + ' ' + (y0 + dd) + ' V ' + (ym - dd) + ' Q ' + cx2 + ' ' + ym + ' ' + tip + ' ' + ym +
        ' Q ' + cx2 + ' ' + ym + ' ' + cx2 + ' ' + (ym + dd) + ' V ' + (y1 - dd) + ' Q ' + cx2 + ' ' + y1 + ' ' + bx + ' ' + y1;
      [].forEach.call(ml.querySelectorAll('path'), function (pe) { pe.setAttribute('d', bp); });
      dot.remove();
      var tg = ml.querySelector('.bd-callout-tag');
      if (mt) mt.setAttribute('y', ym + 11);
      if (tg) tg.setAttribute('y', ym - 26);
      if (mb) mb.setAttribute('y', ym - 24);
    }
  }
  // 气孔、保卫细胞：两条引线先从下表皮外面竖直向下出叶片，再横着引到名称；外侧的保卫细胞在上、气孔在下，竖段和横段不交叉
  if (want.length) {
    var side = opts.labels === 'left' ? 'left' : 'right', dr = side === 'left' ? -1 : 1, ex = (side === 'left' ? box[0] : box[2]) + dr * 16;
    var items = want.map(function (n, i) {
      var real = anchors[side === 'left' && anchors[n + '.左'] ? n + '.左' : n];
      return { name: n, real: real, at: [real[0], y + (YB + 34) * s + 56 * i], side: side };
    });
    var labs = callouts(root, items, [box[0], items[0].at[1] - 200, box[2], items[items.length - 1].at[1] + 200], { side: side, highlight: opts.highlight, hidden: opts.hidden });
    items.forEach(function (it) {
      var lg = labs[it.name], d2 = 'M ' + bioPt(it.real) + ' V ' + bioR(it.at[1]) + ' H ' + (ex + dr * 54);
      [].forEach.call(lg.querySelectorAll('path'), function (pe) { pe.setAttribute('d', d2); });
      var dt = lg.querySelector('.bd-callout-dot'); dt.setAttribute('cx', it.real[0]); dt.setAttribute('cy', it.real[1]);
      lg.classList.add('bd-bio-part');
      if ((opts.highlight || []).indexOf(it.name) >= 0) lg.classList.add('bd-bio-focus');
      out.parts[it.name].anchor = it.real;
      Object.defineProperty(out.parts[it.name], 'label', { value: lg });
    });
  }
  out.stoma = P(c);
  var shift = function (pts) { return pts.map(P); };
  out.gas = { h2o: shift(H2O), co2: shift(CO2) };
  return out;
}

// 气孔表面观：人教版七上图 3-30（电镜照片改画成显微镜视野）。(x, y) 是气孔中心，scale 1 时是半径 300 的圆形视野。
// opts = { open（0 闭合 … 1 张开，默认 1：保卫细胞吸水膨胀、向外弯，气孔张开）, clip（半径，画布单位：裁成以 (x, y) 为心的圆，放进 bioZoom 的放大圈）, 以及共用 opts }。
// 结构：表皮细胞、保卫细胞、气孔。
function stoma(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, open = Math.max(0, Math.min(1, opts.open == null ? 1 : +opts.open));
  var root = svgEl(parent, 'g', {}, 'bd-bio'), host = root;
  if (opts.clip) {
    var id = bioUid('bd-bio-clip');
    svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: x, cy: y, r: opts.clip });
    host = svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
  }
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'stoma', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  // 一对保卫细胞：外缘合成一个椭圆，内缘是气孔两侧的弧（壁厚）。张开时细胞变宽、内缘向外弯
  var a = 94 + 14 * open, b = 134, w = 3 + 30 * open, h = 72 + 12 * open;
  var gg = svgEl(g, 'g', { 'data-part': '保卫细胞' });
  // 细胞中线（外缘和内缘的中点）在 yy 处的 x
  var mid = function (yy) {
    var ex = a * Math.sqrt(Math.max(0, 1 - yy * yy / (b * b))), lx = Math.abs(yy) < h ? w * (1 - yy * yy / (h * h)) : 0;
    return (ex + lx) / 2;
  };
  [-1, 1].forEach(function (d) {
    var sw = d > 0 ? 1 : 0;
    svgEl(gg, 'path', { d: 'M 0 ' + (-b) + ' A ' + a + ' ' + b + ' 0 0 ' + sw + ' 0 ' + b + ' L 0 ' + h + ' Q ' + bioR(2 * d * w) + ' 0 0 ' + (-h) + ' Z' }, 'bd-rbp-guard');
    // 叶绿体沿细胞中线等距排开，顺着中线的方向；细胞核在中线正中
    [-104, -80, -56, -32, 32, 56, 80, 104].forEach(function (yy) {
      var mx = d * mid(yy), ang = Math.atan2(2, d * (mid(yy + 1) - mid(yy - 1))) * 180 / Math.PI;
      svgEl(gg, 'ellipse', { cx: bioR(mx), cy: yy, rx: 8, ry: 5, transform: 'rotate(' + bioR(ang) + ' ' + bioR(mx) + ' ' + yy + ')' }, 'bd-bio-chloroplast-sm');
    });
    svgEl(gg, 'ellipse', { cx: bioR(d * mid(0)), cy: 0, rx: 11, ry: 14 }, 'bd-bio-nucleus-sm');
    svgEl(gg, 'path', { d: 'M 0 ' + (-h + 4) + ' Q ' + bioR(2 * d * w) + ' 0 0 ' + (h - 4) }, 'bd-bio-guard-wall');
  });
  var pg = svgEl(g, 'g', { 'data-part': '气孔' });
  svgEl(pg, 'path', { d: 'M 0 ' + (-h) + ' Q ' + bioR(2 * w) + ' 0 0 ' + h + ' Q ' + bioR(-2 * w) + ' 0 0 ' + (-h) + ' Z' }, 'bd-bio-pore');
  svgEl(gg, 'path', { d: 'M 0 ' + (-b) + ' V ' + (-h) + ' M 0 ' + h + ' V ' + b }, 'bd-ink');
  look.front();
  // 保卫细胞的点落在叶绿体那一列和外壁之间的空白处，不压在叶绿体上
  var gx = (mid(-44) + 8 + a * Math.sqrt(1 - 44 * 44 / (b * b))) / 2;
  A['保卫细胞'] = [bioR(gx), -44]; A['保卫细胞.左'] = [-bioR(gx), -44];
  A['气孔'] = [w * 0.6, 20]; A['气孔.左'] = [-w * 0.6, 20];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var rr = opts.clip || 300 * s;
  return plantFinish(root, anchors, opts, [x - rr, y - rr, x + rr, y + rr], x);
}

// 根尖纵切：人教版七上图 3-17。(x, y) 是图顶（成熟区上端）中线，根尖朝下；scale 1、grow 0 时根宽 172、高 680，含根毛约 330 宽。
// 比例照教材图：宽约为高的 0.25；成熟区、伸长区、分生区、根冠各占全长约 0.35、0.31、0.15、0.19；根冠像帽子套在分生区外面，两侧向上包住分生区下部。
// 从下到上：根冠（细胞较大）、分生区（细胞小、排列紧密、核大）、伸长区（向上细胞越来越长）、成熟区（表皮长出根毛，中央有导管）。
// opts = { grow（0…1：幼根生长一段时间，伸长区细胞伸长、整段拉长 70%，根冠和分生区随根尖下移，成熟区不动）,
//          marks（true 时画等距墨线：grow 为 0 时从根尖起每 40 一道，生长后伸长区里的墨线间距变大——教材「根的哪一部位生长最快」）, 以及共用 opts }。
// 结构：根冠、分生区、伸长区、成熟区、根毛。名称默认：各区标在右侧（区界画虚线），根毛标在左侧。
// 另返回 zones = { 区名: [上端 y, 下端 y] }（画布坐标）、tip（根尖）、marks（各道墨线的 y）。
function rootTip(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, gr = Math.max(0, Math.min(1, +opts.grow || 0)), K = 0.7;
  var W = 86, Y1 = 240, Y2 = 450, Y3 = 555, YT = 680, Ym = 440;   // 区界（生长前）：成熟区 | 伸长区 | 分生区 | 根冠；Ym 起变细
  var D = (Y2 - Y1) * K * gr;
  var map = function (v) { return v <= Y1 ? v : v <= Y2 ? Y1 + (v - Y1) * (1 + K * gr) : v + D; };
  var ym = Ym + D, yt = YT + D, y3 = Y3 + D;
  var half = function (v) { return v <= ym ? W : W * Math.pow(Math.max(0, 1 - Math.pow((v - ym) / (yt - ym), 2.2)), 0.6); };
  // 根冠的上缘：中间就是分生区的下界，两侧向上包住分生区，到根的侧面高出 50
  var capTop = function (u) { return y3 - 50 * u * u; };
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  artDefs(g);   // 高亮光圈的滤镜：这张图不用 art()，自己放一份
  var i, v, k;
  // 外形：两侧竖直，下端收成圆钝的根尖
  var side = [];
  for (i = 0; i <= 40; i++) { v = ym + (yt - ym) * i / 40; side.push([half(v), v]); }
  var outline = 'M ' + (-W) + ' 0 H ' + W + ' L ' + side.map(bioPt).join(' L ') + ' L ' + side.slice().reverse().map(function (p) { return bioPt([-p[0], p[1]]); }).join(' L ') + ' Z';
  // 根冠上缘和根的侧面的交点：在 u = ±1 附近，取 capTop(1) 处的半宽
  var capEdge = [];
  for (i = 0; i <= 24; i++) { var u = -1 + 2 * i / 24; capEdge.push([u * half(capTop(1)), capTop(u)]); }
  var low = [], c1 = capTop(1);
  for (i = 0; i <= 30; i++) { v = c1 + (yt - c1) * i / 30; low.push([half(v), v]); }
  var capShape = 'M ' + capEdge.map(bioPt).join(' L ') + ' L ' + low.map(bioPt).join(' L ') + ' L ' + low.slice().reverse().map(function (p) { return bioPt([-p[0], p[1]]); }).join(' L ') + ' Z';
  // 根毛：成熟区上部的表皮细胞向外突出，左右交错，越往上（越老）越长。先在根后面画墨线和填色，外形墨线画好后再压一道填色盖住根毛基部，根毛和表皮连通
  var hg = svgEl(g, 'g', { 'data-part': '根毛' }), hairs = '', stubs = '';
  [[40, 74], [92, 64], [144, 54], [196, 42]].forEach(function (h) {
    [-1, 1].forEach(function (d) {
      var y0 = h[0] + (d > 0 ? 24 : 0), L = h[1] - (d > 0 ? 6 : 0);
      hairs += 'M ' + bioPt([d * (W - 3), y0]) + ' Q ' + bioPt([d * (W + L * 0.6), y0 + 2]) + ' ' + bioPt([d * (W + L), y0 - 8]) + ' ';
      stubs += 'M ' + bioPt([d * (W - 3), y0]) + ' L ' + bioPt([d * (W + 4), y0 + 0.4]) + ' ';
    });
  });
  svgEl(hg, 'path', { d: hairs, style: 'stroke-width: 12px' }, 'bd-bio-tube-ink');
  svgEl(hg, 'path', { d: hairs, style: 'stroke-width: 8px' }, 'bd-rbp-hair');
  // 各区：先填色，再画细胞（纵向的细胞列随根尖收拢，每列按区的细胞高度画横壁；分生区相邻两列错开半个细胞，伸长区、成熟区各列横壁对齐）
  var N = 12;
  function clipTo(d) { var id = bioUid('bd-bio-root'); svgEl(svgEl(g, 'clipPath', { id: id }), 'path', { d: d }); return 'url(#' + id + ')'; }
  function band(top, bot) {   // 外形在 top…bot 之间的部分；bot 为 null 时下缘是根冠上缘
    var L = [], R = [], n = 24, j, yy;
    for (j = 0; j <= n; j++) { yy = top + ((bot == null ? capTop(1) : bot) - top) * j / n; R.push([half(yy), yy]); L.unshift([-half(yy), yy]); }
    var d = 'M ' + R.map(bioPt).join(' L ');
    d += bot == null ? ' L ' + capEdge.slice().reverse().map(bioPt).join(' L ') : '';
    return d + ' L ' + L.map(bioPt).join(' L ') + ' Z';
  }
  function cells(parent2, top, bot, hAt, every, nuclei, flat) {
    var d = '', dots = '';
    for (var c = every; c < N; c += every) {
      var u = -1 + 2 * c / N, line = [];
      for (k = 0; k <= 24; k++) { var yy = map(top) + (map(bot) - map(top)) * k / 24; line.push([u * half(yy), yy]); }
      d += bioPoly(line) + ' ';
    }
    for (c = 0; c < N; c += every) {
      var ua = -1 + 2 * c / N, ub = -1 + 2 * Math.min(N, c + every) / N, yy0 = top + ((c / every) % 2 && !flat ? hAt(top) / 2 : 0);
      while (yy0 < bot) {
        var Y = map(yy0);
        if (yy0 > top) d += 'M ' + bioR(ua * half(Y)) + ' ' + bioR(Y) + ' L ' + bioR(ub * half(Y)) + ' ' + bioR(Y) + ' ';
        var h = hAt(yy0);
        if (nuclei && yy0 + h <= bot) { var Yc = map(yy0 + h / 2), cx = (ua + ub) / 2 * half(Yc); dots += 'M ' + bioR(cx - 2.6) + ' ' + bioR(Yc) + ' a 2.6 2.6 0 1 0 5.2 0 a 2.6 2.6 0 1 0 -5.2 0 '; }
        yy0 += h;
      }
    }
    svgEl(parent2, 'path', { d: d }, 'bd-rbp-cellwall');
    if (dots) svgEl(parent2, 'path', { d: dots }, 'bd-bio-root-nucleus');
  }
  // map 只拉长伸长区；cells 的 top、bot、hAt 用生长前的坐标，画的时候换算
  function zone(name, top, bot, cls, hAt, every, nuclei, flat) {
    var zg = svgEl(g, 'g', { 'data-part': name });
    var t0 = map(top), b0 = bot == null ? null : map(bot);
    var shape = name === '根冠' ? capShape : band(t0, b0);
    svgEl(zg, 'path', { d: shape }, cls);
    var inner = svgEl(zg, 'g', { 'clip-path': clipTo(shape) });
    cells(inner, top, bot == null ? Y3 + 10 : bot, hAt, every, nuclei, flat);
    return inner;
  }
  // 细胞长度：分生区 11；伸长区从下沿 16（约 1.5 倍）逐行加长，到上沿 50，接近成熟区的 56。这两区各列的横壁对齐，一眼看出越往上细胞越长
  var mat = zone('成熟区', 0, Y1, 'bd-bio-root-mature', function () { return 56; }, 1, false, true);
  // 成熟区中央：三根导管，墨线围成竖管，管内是等距、连续的螺纹加厚
  var vd = '';
  [[-15, Y1 - 64], [0, Y1 - 36], [15, Y1 - 50]].forEach(function (v) {
    var x0 = v[0] - 6.5, x1 = v[0] + 6.5, pts = [], yy = 4, j = 0;
    svgEl(mat, 'rect', { x: x0, y: -2, width: 13, height: v[1] + 2 }, 'bd-rbp-vessel-tube');
    for (; yy <= v[1] - 4; yy += 6, j++) pts.push([j % 2 ? x1 - 1.5 : x0 + 1.5, yy]);
    vd += bioPoly(pts) + ' ';
  });
  svgEl(mat, 'path', { d: vd }, 'bd-bio-vessel');
  zone('伸长区', Y1, Y2, 'bd-bio-root-elong', function (yy) { return 16 + 34 * Math.pow((Y2 - yy) / (Y2 - Y1), 1.3); }, 1, false, true);
  zone('分生区', Y2, null, 'bd-bio-meristem', function () { return 11; }, 1, true);
  // 根冠：细胞较大，成三层，一层套一层像帽子：每条层线中间平缓，两端接到根的侧面，越靠里的层接得越高（最里一层的上缘就是分生区的下界）。
  // 每层的细胞壁连接上下两条层线上同一比例的位置，相邻两层错开半格；尖端不汇成一点
  var cg = svgEl(g, 'g', { 'data-part': '根冠' });
  svgEl(cg, 'path', { d: capShape }, 'bd-rbp-rootcap');
  var dome = function (dc, ds) {   // 层线：中线处离根尖 dc，两端在离根尖 ds 的高度接到侧面
    var yc = yt - dc, ys = yt - ds, xs = half(ys), L = [];
    for (var j = 0; j <= 48; j++) { var u = -1 + 2 * j / 48; L.push([u * xs, yc - (yc - ys) * u * u]); }
    return L;
  };
  var C1 = dome(40, 75), C2 = dome(80, 130), xs1 = C1[48][0], C0 = [];
  for (k = 0; k <= 48; k++) { var ux = (-1 + 2 * k / 48) * xs1, tt = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(ux) / W, 1 / 0.6)), 1 / 2.2); C0.push([ux, ym + (yt - ym) * tt]); }
  var C3 = capEdge.map(function (q, j) { return q; }), curves = [C0, C1, C2], cd = bioPoly(C1) + ' ' + bioPoly(C2) + ' ';
  var C3s = []; for (k = 0; k <= 48; k++) C3s.push(bioAt(bioMeasure(C3), k / 48).p);
  curves.push(C3s);
  for (var li = 0; li < 3; li++) {
    var A0 = curves[li], A1 = curves[li + 1], acc = [0];
    for (k = 1; k <= 48; k++) {
      var m0 = [(A0[k - 1][0] + A1[k - 1][0]) / 2, (A0[k - 1][1] + A1[k - 1][1]) / 2], m1 = [(A0[k][0] + A1[k][0]) / 2, (A0[k][1] + A1[k][1]) / 2];
      acc.push(acc[k - 1] + Math.hypot(m1[0] - m0[0], m1[1] - m0[1]));
    }
    var tot = acc[48], n2 = Math.max(2, Math.round(tot / 50)), stepL = tot / n2;
    for (var w2 = (li % 2 ? 0.5 : 1) * stepL; w2 < tot - 1; w2 += stepL) {
      for (k = 1; k < 48 && acc[k] < w2; k++);
      var f = (w2 - acc[k - 1]) / (acc[k] - acc[k - 1]);
      var lerp = function (C) { return [C[k - 1][0] + (C[k][0] - C[k - 1][0]) * f, C[k - 1][1] + (C[k][1] - C[k - 1][1]) * f]; };
      cd += 'M ' + bioPt(lerp(A0)) + ' L ' + bioPt(lerp(A1)) + ' ';
    }
  }
  svgEl(svgEl(cg, 'g', { 'clip-path': clipTo(capShape) }), 'path', { d: cd }, 'bd-rbp-cellwall');
  // 根冠上缘、外形墨线
  svgEl(g, 'path', { d: 'M ' + capEdge.map(bioPt).join(' L ') }, 'bd-rbp-cap-line');
  svgEl(g, 'path', { d: outline }, 'bd-ink');
  svgEl(g, 'path', { d: stubs, style: 'stroke-width: 8px; stroke-linecap: butt' }, 'bd-rbp-hair');
  // 区界虚线：横穿根，伸到右侧名称处
  var bx = W + 100;
  [Y1, Y2, Y3].forEach(function (b) { var Y = map(b); svgEl(g, 'path', { d: 'M ' + bioR(-half(Y)) + ' ' + bioR(Y) + ' H ' + bx }, 'bd-bio-zone-line'); });
  svgEl(g, 'path', { d: 'M 0 ' + bioR(yt) + ' H ' + bx }, 'bd-bio-zone-line');
  // 墨线：等距的标记
  var marks = [];
  if (opts.marks) {
    var mg = svgEl(g, 'g', {}), md = '';
    for (v = YT - 40; v > 120; v -= 40) {
      var Y = map(v), hw = half(Y) - 4;
      if (hw < 12) continue;
      md += 'M ' + bioR(-hw) + ' ' + bioR(Y) + ' H ' + bioR(hw) + ' ';
      marks.push(y + Y * s);
    }
    svgEl(mg, 'path', { d: md }, 'bd-bio-mark');
  }
  var A = {
    '成熟区': [W - 16, 142], '伸长区': [W - 16, map((Y1 + Y2) / 2)], '分生区': [half(map(Y2 + 40)) - 16, map(Y2 + 40)], '根冠': [half(map(Y3 + 60)) - 18, map(Y3 + 60)],
    '根毛': [-(W + 40), 40], '根毛.右': [W + 36, 62],
  };
  ['成熟区', '伸长区', '分生区', '根冠'].forEach(function (n) { A[n + '.左'] = [-A[n][0], A[n][1]]; });
  A['成熟区.左'] = [-(W - 16), 170];   // 两侧根毛错开，名称在左时引线从左边第三、四根根毛之间穿出
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var out = plantFinish(root, anchors, opts, [x - bx * s, y, x + bx * s, y + yt * s], x - 30 * s);
  out.zones = { '成熟区': [y, y + Y1 * s], '伸长区': [y + Y1 * s, y + map(Y2) * s], '分生区': [y + map(Y2) * s, y + map(Y3) * s], '根冠': [y + map(Y3) * s, y + yt * s] };
  out.tip = P([0, yt]);
  out.marks = marks;
  return out;
}

// —— 结构组：组名展开成成员；名称画好后，在同侧成员名称外侧画大括号和组名 ——

// 同 bioFinish，另处理 groups（{ 组名: [成员] }），返回值多 groups。
// braced：labels 为 true / 'left' / 'right' 时画大括号的组（教材图上画了的）；labels 是名称数组时，数组里写了的组都画。
function plantFinish(root, anchors, opts, box, mid, groups, braced) {
  groups = groups || {}; braced = braced || [];
  var expand = function (list) {
    var out = [];
    (list || []).forEach(function (n) { (groups[n] || []).concat([n]).forEach(function (m) { if (out.indexOf(m) < 0) out.push(m); }); });
    return out;
  };
  var o = {}, k;
  for (k in opts) o[k] = opts[k];
  o.highlight = expand(opts.highlight);
  if (Array.isArray(opts.labels)) o.labels = expand(opts.labels);
  var out = bioFinish(root, anchors, o, box, mid);
  Object.keys(groups).forEach(function (gn) {
    var mem = groups[gn].filter(function (n) { return out.parts[n]; });
    if (!mem.length) return;
    var p = { anchor: out.parts[mem[0]].anchor };
    Object.defineProperty(p, 'el', { value: out.parts[mem[0]].el });
    Object.defineProperty(p, 'els', { value: mem.reduce(function (acc, n) { return acc.concat(out.parts[n].els); }, []) });
    var want = opts.labels && (Array.isArray(opts.labels) ? opts.labels : braced).indexOf(gn) >= 0;
    var labs = mem.map(function (n) { return out.parts[n].label; });
    if (want && labs.every(Boolean)) {
      var b = plantBrace(root, gn, labs, o.highlight.indexOf(gn) >= 0, (opts.hidden || []).indexOf(gn) >= 0);
      if (b) Object.defineProperty(p, 'label', { value: b });
    }
    out.parts[gn] = p;
  });
  out.groups = groups;
  return out;
}

// 成员名称外侧的大括号：成员要在同一侧（名称的 text-anchor 相同），否则不画。返回组名的 <g>（data-part 是组名）。
function plantBrace(root, name, labs, focus, blank) {
  var side = null, ys = [], edge = null;
  for (var i = 0; i < labs.length; i++) {
    var t = labs[i].querySelector('text'), r = labs[i].querySelector('rect.bd-callout-blank'), x0, x1, yc;
    if (t) {
      var w = textWidth(t, 32 * t.textContent.length), tx = +t.getAttribute('x'), right = t.getAttribute('text-anchor') === 'start';
      x0 = right ? tx : tx - w; x1 = right ? tx + w : tx; yc = +t.getAttribute('y') - 11;
      if (side && side !== (right ? 'right' : 'left')) return null;
      side = right ? 'right' : 'left';
    } else if (r) {
      x0 = +r.getAttribute('x'); x1 = x0 + 128; yc = +r.getAttribute('y') + 24;
      var rs = labs[i].querySelector('path').getAttribute('d').split(' '), ax = +rs[1];
      var sd = x0 > ax ? 'right' : 'left';
      if (side && side !== sd) return null;
      side = sd;
    } else return null;
    ys.push(yc);
    edge = edge == null ? (side === 'right' ? x1 : x0) : side === 'right' ? Math.max(edge, x1) : Math.min(edge, x0);
  }
  var dir = side === 'right' ? 1 : -1, bx = edge + dir * 14, y0 = Math.min.apply(null, ys) - 22, y1 = Math.max.apply(null, ys) + 22, ym = (y0 + y1) / 2, d = 10;
  // 同侧名称里夹着别的结构（名称全放一侧时常见），括号会把它也括进去：不画
  var mixed = [].some.call(root.querySelectorAll('.bd-callout'), function (c) {
    if (labs.indexOf(c) >= 0) return false;
    var t = c.querySelector('text'), r = c.querySelector('rect.bd-callout-blank');
    var yc = t ? +t.getAttribute('y') - 11 : r ? +r.getAttribute('y') + 24 : NaN;
    var right = t ? t.getAttribute('text-anchor') === 'start' : r ? +r.getAttribute('x') > +c.querySelector('path').getAttribute('d').split(' ')[1] : null;
    return (right ? 'right' : 'left') === side && yc > y0 && yc < y1;
  });
  if (mixed) return null;
  var gEl = svgEl(root, 'g', { 'data-part': name }, 'bd-callout bd-bio-part' + (focus ? ' bd-callout-focus bd-bio-focus' : ''));
  var path = 'M ' + bx + ' ' + y0 + ' Q ' + (bx + dir * d) + ' ' + y0 + ' ' + (bx + dir * d) + ' ' + (y0 + d) + ' V ' + (ym - d) +
    ' Q ' + (bx + dir * d) + ' ' + ym + ' ' + (bx + dir * 2 * d) + ' ' + ym + ' Q ' + (bx + dir * d) + ' ' + ym + ' ' + (bx + dir * d) + ' ' + (ym + d) +
    ' V ' + (y1 - d) + ' Q ' + (bx + dir * d) + ' ' + y1 + ' ' + bx + ' ' + y1;
  svgEl(gEl, 'path', { d: path }, 'bd-callout-halo');
  svgEl(gEl, 'path', { d: path }, 'bd-bio-brace');
  var tx2 = bx + dir * (2 * d + 10);
  if (blank) {
    svgEl(gEl, 'rect', { x: side === 'right' ? tx2 : tx2 - 128, y: ym - 24, width: 128, height: 48, rx: 8 }, 'bd-callout-blank');
  } else {
    var tag = focus ? svgEl(gEl, 'rect', { y: ym - 26, height: 52, rx: 8 }, 'bd-callout-tag') : null;
    var t2 = svgEl(gEl, 'text', { x: tx2, y: ym + 11, 'text-anchor': side === 'right' ? 'start' : 'end' }, 'bd-label', name);
    if (tag) { var w2 = textWidth(t2, 32 * name.length) + 24; tag.setAttribute('x', side === 'right' ? tx2 - 12 : tx2 - w2 + 12); tag.setAttribute('width', w2); }
  }
  return gEl;
}

// ======== 人体：循环、消化、泌尿 ========

/* 器材 · 生物 · 人体（循环、消化、泌尿）：heartBeat（心脏工作），bloodCirculation（血液循环），digestive（消化系统），
 * urinary（泌尿系统），nephron（肾单位与尿的形成）。依赖 biology.js 的 bioFinish、bioFlow、bioCurve 等小工具，接口同 cell、heart：
 * fn(parent, x, y, opts)，opts 有 scale、highlight、hidden、labels（true / 'left' / 'right' / 名称数组），返回 { parts, box, ... }。
 * 管道（血管、消化道、肾小管）在代码里按中线画：先描粗墨线，再压一道细的填色；颗粒走的路就是这条中线，不会跑出管外。 */

// 心脏工作示意图：人教版七下图 4-39。(x, y) 是房室之间的中点，scale 1 时约 420 宽、560 高。图的左侧是心脏的右侧。
// opts = { phase（0…1 一次心跳：0–⅓ 左右心房收缩，⅓–⅔ 左右心室收缩，⅔–1 心房和心室均舒张；0 和 1 是同一画面）,
//          arrows（默认 true：画血流方向的白箭头）, 以及共用 opts }。
// 心房收缩时房室瓣开、动脉瓣关；心室收缩时房室瓣关、动脉瓣开；均舒张时房室瓣开、动脉瓣关，静脉血流进心房、心室。
// 结构同 heart：左心房、左心室、右心房、右心室、主动脉、肺动脉、肺静脉、上腔静脉、下腔静脉、房室瓣、动脉瓣。
// 名称按锚点分两侧，引线横平竖直，不压血流箭头；房室瓣标在右侧（指左心房和左心室之间那个瓣），左侧的引线要横穿下腔静脉。
// labels 为 'left' 时图右的左心房、左心室、肺静脉、主动脉和房室瓣仍标在右侧，为 'right' 时图左的右心房、右心室、上下腔静脉和肺动脉仍标在左侧。
// 另返回 stage（'左右心房收缩' / '左右心室收缩' / '心房和心室均舒张'）、valves（{ 房室瓣, 动脉瓣 }：'开' / '关'）。
function heartBeat(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, p = (((+opts.phase || 0) % 1) + 1) % 1;
  var st = hbState(p);
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  artDefs(root);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  // 血管短截：从血管口外端直着伸出去，断口画暗面；画在心脏下面，接缝藏在心肌里
  var w = function (i) { var q = HB_PORTS[i]; return (q[0] === '肺静脉' ? q[4] - q[3] : q[2] - q[1]) * HB_K; };
  var stub = function (name, i, end) { circStub(svgEl(g, 'g', { 'data-part': name }), hbPort(i), end, w(i), HB_PORTS[i][5]); };
  stub('上腔静脉', 0, [hbPort(0)[0], -244]);
  stub('肺动脉', 1, [hbPort(1)[0], -262]);
  stub('主动脉', 2, [hbPort(2)[0], -262]);
  stub('下腔静脉', 3, [hbPort(3)[0], 74]);
  stub('肺静脉', 4, [238, hbPort(4)[1]]);
  stub('肺静脉', 5, [238, hbPort(5)[1]]);
  var h = hbHeart(g, st, { valves: true });
  if (opts.arrows !== false) hbArrows(g, st);
  var A = h.anchors;
  A['上腔静脉'] = [hbPort(0)[0] - 13, -200]; A['下腔静脉'] = [hbPort(3)[0] - 13, 54];
  A['肺动脉'] = [hbPort(1)[0], -254]; A['肺动脉.右'] = [hbPort(1)[0] + 14, -254];
  A['主动脉'] = [hbPort(2)[0], -254]; A['主动脉.左'] = [hbPort(2)[0] - 14, -230];
  A['肺静脉'] = [222, hbPort(5)[1]]; A['肺静脉.左'] = [214, hbPort(5)[1]];
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var out = bioFinish(root, anchors, hbSides(opts, HB_NAMES, ['左心房', '左心室', '肺静脉', '主动脉', '房室瓣'], ['右心房', '右心室', '上腔静脉', '下腔静脉', '肺动脉'], { 房室瓣: 'right' }), [x - 252 * s, y - 300 * s, x + 254 * s, y + 274 * s], x);
  out.stage = st.name;
  out.valves = { '房室瓣': st.av > 0.5 ? '开' : '关', '动脉瓣': st.sl > 0.5 ? '开' : '关' };
  return out;
}

// 引线横平竖直。labels 为 'left' / 'right' 时，远侧的几个结构仍标在自己那一侧（far：名称排左侧时图右的这几个；near：排右侧时图左的这几个），
// 不然引线要横穿整个图和血流箭头；其余结构都排到指定的一侧。all 是图里全部结构的名称，sides 是 labels 为 true 时另外指定的侧。
function hbSides(opts, all, far, near, sides) {
  var o = bioWith(opts, { elbow: true, sides: sides }), one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null;
  if (!one) return o;
  var keep = one === 'left' ? far : near, other = one === 'left' ? 'right' : 'left';
  o.labels = true;
  o.sides = {};
  all.forEach(function (n) { o.sides[n] = keep.indexOf(n) >= 0 ? other : one; });
  return o;
}

// 一段直血管：从 a 到 b、宽 w，平涂血色（'a' 动脉血、'v' 静脉血），两侧墨线，b 端画断口暗面。a 端敞开，接在血管口或别的血管上。
function circStub(parent, a, b, w, blood) {
  var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L * w / 2, ny = dx / L * w / 2;
  a = [a[0] - dx / L * 1.5, a[1] - dy / L * 1.5];   // 往回多伸 1.5，盖住和血管口之间的缝
  var p = [[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]];
  svgEl(parent, 'path', { d: bioPoly(p) + ' Z' }, 'bd-bio-blood-' + blood);
  svgEl(parent, 'path', { d: 'M ' + bioPt(p[0]) + ' L ' + bioPt(p[1]) + ' M ' + bioPt(p[3]) + ' L ' + bioPt(p[2]) }, 'bd-ink');
  var ang = Math.atan2(dy, dx) * 180 / Math.PI;
  svgEl(parent, 'ellipse', { cx: bioR(b[0]), cy: bioR(b[1]), rx: bioR(Math.max(3.5, w / 7)), ry: bioR(w / 2), transform: 'rotate(' + bioR(ang) + ' ' + bioR(b[0]) + ' ' + bioR(b[1]) + ')' }, 'bd-bio-lumen-' + blood);
}

// 一次心跳里各处的收缩程度：ca 心房、cv 心室（0 舒张 … 1 收缩最紧），av 房室瓣、sl 动脉瓣开的程度，w 三个阶段的箭头浓淡
function hbState(p) {
  var bump = function (a, b) { var u = (p - a) / (b - a); return u <= 0 || u >= 1 ? 0 : Math.pow(Math.sin(Math.PI * u), 0.7); };
  var ramp = function (a, b) { return Math.max(0, Math.min(1, (p - a) / (b - a))); };
  var ca = bump(0, 1 / 3), cv = bump(1 / 3, 2 / 3);
  var av = p < 1 / 3 ? 1 : p < 2 / 3 ? 1 - ramp(1 / 3, 1 / 3 + 0.04) : ramp(2 / 3, 2 / 3 + 0.04);
  var sl = p < 1 / 3 ? 0 : p < 2 / 3 ? ramp(1 / 3 + 0.03, 1 / 3 + 0.07) * (1 - ramp(2 / 3 - 0.04, 2 / 3)) : 0;
  var i = p < 1 / 3 ? 0 : p < 2 / 3 ? 1 : 2;
  var w = [0, 0, 0];
  w[i] = 1;
  return { ca: ca, cv: cv, av: av, sl: sl, w: w, name: ['左右心房收缩', '左右心室收缩', '心房和心室均舒张'][i] };
}

// —— 心脏剖面（heartBeat、bloodCirculation 共用）——
// 和 heart.svg 是同一颗心：下面的形状用 heart.svg 的坐标写，画时按 HB_K 缩小、房室口移到 y = 0（hbAt）。
// 点写成「x,y」，后缀 a 的点随心房收缩向心房中心收，v 的点随心室收缩向心室中心收，s 的点（室间隔）只跟着上下收，不带后缀的点（房室口、血管口）不动。
// 两段曲线在静止时相切的接点，收缩后仍保持相切（hbD 把后一段的第一个控制点摆回前一段的切线上），轮廓不起折角。
// 腔：填色一条闭合路径，墨线另一条（通向血管、房室口的地方断开）。血管口（port）是从腔里伸到心肌外的一小段管，
// 外面的血管由调用的函数从口的外端接着画，先画在心脏下面，接缝处两侧墨线对齐。
var HB_K = 0.86;
var HB_NAMES = ['左心房', '左心室', '右心房', '右心室', '主动脉', '肺动脉', '肺静脉', '上腔静脉', '下腔静脉', '房室瓣', '动脉瓣'];
var HB_SHAPE = {
  muscle: 'M -150,-113a C -190,-113a -218,-98a -218,-62a L -218,0a C -218,16a -211,26a -200,32 L -156,40 C -152,124v -126,202v -52,254v ' +
    'C -12,284v 28,298v 58,300v C 102,300v 152,272v 184,220v C 212,172v 224,110v 225,40v C 226,-22a 220,-70a 202,-96a C 188,-110a 168,-114a 140,-114a L 60,-113 Z',
  右心房: ['M -170,-104 L -122,-104 L -122,-98 L -106,-98a C -96,-98a -88,-90a -88,-80a L -88,31.5 L -156,31.5 L -156,40 L -200,40 L -200,-20a L -200,-72a C -200,-88a -186,-98a -170,-98 Z',
    'M -122,-104 L -122,-98 L -106,-98a C -96,-98a -88,-90a -88,-80a L -88,30 L -72,30 M -170,-104 L -170,-98 C -186,-98a -200,-88a -200,-72a L -200,-20a L -200,40 M -144,30 L -156,30 L -156,40'],
  右心室: ['M -144,30 C -140,112v -108,182v -66,220v C -56,230v -44,228v -38,218v C -26,198v -22,140s -22,60 L -22,-104 L -72,-104 L -72,30 Z',
    'M -144,30 C -140,112v -108,182v -66,220v C -56,230v -44,228v -38,218v C -26,198v -22,140s -22,60 L -22,-104 M -72,-104 L -72,30'],
  左心房: ['M 52,31.5 L 66,31.5 L 66,-78a C 66,-90a 74,-98a 86,-98a L 178,-98a C 190,-98a 198,-90a 198,-78a L 198,-61 L 198,31.5 Z',
    'M 52,30 L 66,30 L 66,-78a C 66,-90a 74,-98a 86,-98a L 178,-98a C 190,-98a 198,-90a 198,-78a L 198,-61 M 198,-39 L 198,-17 M 198,5 L 198,30 L 160,30'],
  左心室: ['M 160,30 C 164,104v 150,176v 112,224v C 98,242v 76,248v 62,238v C 40,222v 30,170s 28,110s C 27,70 24,40 2,10 L 2,-104 L 52,-104 L 52,30 Z',
    'M 160,30 C 164,104v 150,176v 112,224v C 98,242v 76,248v 62,238v C 40,222v 30,170s 28,110s C 27,70 24,40 2,10 L 2,-104 M 52,-104 L 52,30'],
};
// 心房、心室收缩时各点往哪里收（heart.svg 坐标）
var HB_PULL = { a: { '-1': [-142, -36], '1': [132, -34] }, v: { '-1': [-80, 110], '1': [94, 124] }, muscle: { a: [[-130, -40], [130, -40]], v: [20, 150] } };
// 血管口：[名称, x0, x1, y0, y1, 血]，heart.svg 坐标；外端（离心脏远的一端）是 y0 或 x1
var HB_PORTS = [
  ['上腔静脉', -170, -122, -121, -100, 'v'], ['肺动脉', -72, -22, -121, -100, 'v'], ['主动脉', 2, 52, -121, -100, 'a'],
  ['下腔静脉', -200, -156, 48, 36, 'v'], ['肺静脉', 196, 233, -61, -39, 'a'], ['肺静脉', 196, 233, -17, 5, 'a'],
];
// 瓣膜（heart.svg 坐标）：hinge 附着点，len 长度，open / shut 开、关时指向的角度（度，x 向右、y 向下）。每个瓣两片，左右镜像：
// 房室瓣关时两片瓣尖在房室口中间相碰，开时垂向心室；腱索从瓣尖连到心室壁上：pap = [心室填色路径的第几段, 两根腱索在段上的比例…]（1 是外壁，3 是室间隔），每片两根，像教材那样扇形散开。
// 动脉瓣在血管口内侧：关时两片在管腔中线相碰，开时贴着管壁向上，整片在管腔里、不超出心脏上缘。
var HB_VALVES = {
  '房室瓣': [
    { hinge: [-144, 30], len: 34, open: 70, shut: 34, pap: [1, 0.42, 0.56] }, { hinge: [-88, 30], len: 34, open: 110, shut: 146, pap: [3, 0.5, 0.64] },
    { hinge: [66, 30], len: 58, open: 72, shut: 36, pap: [3, 0.58, 0.72] }, { hinge: [160, 30], len: 58, open: 108, shut: 144, pap: [1, 0.42, 0.56] },
  ],
  '动脉瓣': [
    { hinge: [-70, -80], len: 24.2, open: -86, shut: 18, cusp: 1 }, { hinge: [-24, -80], len: 24.2, open: -94, shut: 162, cusp: 1 },
    { hinge: [4, -80], len: 24.2, open: -86, shut: 18, cusp: 1 }, { hinge: [50, -80], len: 24.2, open: -94, shut: 162, cusp: 1 },
  ],
};
// heart.svg 坐标 → 心脏剖面坐标（k 是调用者再乘的缩放）
function hbAt(q, k) { return [q[0] * HB_K * (k || 1), (q[1] - 30) * HB_K * (k || 1)]; }
// 解析形状串，返回 [[命令, [[x, y, 标记], …]], …]
function hbParse(str) {
  var out = [], cur = null;
  str.split(' ').forEach(function (t) {
    if (/^[MLCZ]$/.test(t)) { cur = [t, []]; out.push(cur); return; }
    var m = /^(-?[\d.]+),(-?[\d.]+)([avs]?)$/.exec(t);
    cur[1].push([+m[1], +m[2], m[3]]);
  });
  return out;
}
var HB_PARSED = {};
function hbD(str, map) {
  var segs = HB_PARSED[str] || (HB_PARSED[str] = hbParse(str)), prev = null;
  return segs.map(function (sg) {
    var pts = sg[1].map(map);
    // 静止时相切的两段曲线：后一段第一个控制点放回前一段末端的切线上，长度不变
    if (sg[0] === 'C' && prev && prev.c) {
      var r0 = [prev.r[0] - prev.rc[0], prev.r[1] - prev.rc[1]], r1 = [sg[1][0][0] - prev.r[0], sg[1][0][1] - prev.r[1]];
      var cosA = (r0[0] * r1[0] + r0[1] * r1[1]) / (Math.hypot(r0[0], r0[1]) * Math.hypot(r1[0], r1[1]) || 1);
      if (cosA > 0.96) {
        var m = [prev.e[0] - prev.ec[0], prev.e[1] - prev.ec[1]], ml = Math.hypot(m[0], m[1]) || 1, l = Math.hypot(pts[0][0] - prev.e[0], pts[0][1] - prev.e[1]);
        pts[0] = [prev.e[0] + m[0] / ml * l, prev.e[1] + m[1] / ml * l];
      }
    }
    var n = pts.length;
    prev = n ? { c: sg[0] === 'C', e: pts[n - 1], ec: n > 1 ? pts[n - 2] : pts[n - 1], r: sg[1][n - 1], rc: n > 1 ? sg[1][n - 2] : sg[1][n - 1] } : null;
    return sg[0] + (n ? ' ' + pts.map(bioPt).join(' ') : '');
  }).join(' ');
}

// 画心脏：心肌、血管口、四个腔（按 st.ca、st.cv 收缩），opts.valves 时画瓣膜。opts.k 整体再缩放（bloodCirculation 用）。
// 返回 { anchors }（剖面坐标），各腔的引线点和瓣膜的点。
function hbHeart(g, st, opts) {
  opts = opts || {};
  var ca = st.ca || 0, cv = st.cv || 0, k = opts.k || 1;
  var K = function (q) { return hbAt(q, k); };
  var muscle = function (q) {
    var M = HB_PULL.muscle;
    return K(q[2] === 'v' ? hbPull(q, M.v, cv * 0.07) : q[2] === 'a' ? hbPull(q, M.a[q[0] < 0 ? 0 : 1], ca * 0.05) : q);
  };
  svgEl(g, 'path', { d: hbD(HB_SHAPE.muscle, muscle) }, 'bd-circ-muscle');
  HB_PORTS.forEach(function (p) {
    var pg = svgEl(g, 'g', { 'data-part': p[0] }), a = K([p[1], p[3]]), b = K([p[2], p[4]]);
    var x0 = Math.min(a[0], b[0]), y0 = Math.min(a[1], b[1]), w = Math.abs(b[0] - a[0]), h = Math.abs(b[1] - a[1]);
    svgEl(pg, 'rect', { x: bioR(x0), y: bioR(y0), width: bioR(w), height: bioR(h) }, 'bd-bio-blood-' + p[5]);
    var side = p[0] === '肺静脉' ? 'M ' + bioPt([x0, y0]) + ' h ' + bioR(w) + ' M ' + bioPt([x0, y0 + h]) + ' h ' + bioR(w)
      : 'M ' + bioPt([x0, y0]) + ' v ' + bioR(h) + ' M ' + bioPt([x0 + w, y0]) + ' v ' + bioR(h);
    svgEl(pg, 'path', { d: side }, 'bd-ink');
  });
  var A = {}, maps = {};
  ['右心房', '右心室', '左心房', '左心室'].forEach(function (n) {
    var sx = n.charAt(0) === '右' ? -1 : 1, blood = sx < 0 ? 'v' : 'a';
    var map = function (q) {
      if (q[2] === 's') return K([q[0], q[1] + (HB_PULL.v[sx][1] - q[1]) * cv * 0.3]);
      return K(q[2] ? hbPull(q, HB_PULL[q[2]][sx], (q[2] === 'a' ? ca * 0.16 : cv * 0.3)) : q);
    };
    var pg = svgEl(g, 'g', { 'data-part': n });
    maps[n] = map;
    svgEl(pg, 'path', { d: hbD(HB_SHAPE[n][0], map) }, 'bd-bio-blood-' + blood);
    svgEl(pg, 'path', { d: hbD(HB_SHAPE[n][1], map) }, 'bd-ink bd-thin');
  });
  A['右心房'] = K(hbPull([-180, -40], HB_PULL.a[-1], ca * 0.16)); A['左心房'] = K(hbPull([110, -80], HB_PULL.a[1], ca * 0.16));
  A['右心室'] = K(hbPull([-96, 140], HB_PULL.v[-1], cv * 0.3)); A['左心室'] = K(hbPull([100, 150], HB_PULL.v[1], cv * 0.3));
  A['左心房.左'] = K(hbPull([90, -57], HB_PULL.a[1], ca * 0.16)); A['左心室.左'] = K(hbPull([64, 180], HB_PULL.v[1], cv * 0.3));
  if (opts.valves) {
    // 腱索单独一组画在瓣叶下面，高亮「房室瓣」时只圈瓣叶
    var chords = svgEl(g, 'g', {});
    ['房室瓣', '动脉瓣'].forEach(function (n) {
      var vg = svgEl(g, 'g', { 'data-part': n }), o = n === '房室瓣' ? st.av : st.sl;
      HB_VALVES[n].forEach(function (v, i) {
        var ang = (v.shut + (v.open - v.shut) * o) * Math.PI / 180, c = Math.cos(ang), si = Math.sin(ang);
        var h = K(v.hinge), L = v.len * HB_K * k, tip = [h[0] + c * L, h[1] + si * L], w = v.cusp ? 4 : 5, bow = v.cusp ? 5 : 3;
        // 瓣叶：一片两头尖的弯叶；同一个瓣的两片左右镜像（右边那片法线反向）
        var f = i % 2 ? -1 : 1, nx = -si * f, ny = c * f, mid = [h[0] + c * L / 2, h[1] + si * L / 2];
        var d = 'M ' + bioPt(h) + ' Q ' + bioPt([mid[0] + nx * (bow + w), mid[1] + ny * (bow + w)]) + ' ' + bioPt(tip) +
          ' Q ' + bioPt([mid[0] + nx * (bow - w), mid[1] + ny * (bow - w)]) + ' ' + bioPt(h) + ' Z';
        if (v.pap) {
          var vn = v.hinge[0] < 0 ? '右心室' : '左心室';
          svgEl(chords, 'path', { d: v.pap.slice(1).map(function (u) { return 'M ' + bioPt(tip) + ' L ' + bioPt(hbWall(HB_SHAPE[vn][0], v.pap[0], u, maps[vn])); }).join(' ') }, 'bd-ink bd-thin');
        }
        svgEl(vg, 'path', { d: d }, 'bd-bio-valve');
      });
    });
    A['房室瓣'] = K([-140, 52]); A['房室瓣.右'] = K([156, 56]);
    A['动脉瓣'] = K([-64, -76]); A['动脉瓣.右'] = K([44, -76]);
  }
  return { anchors: A };
}
// 心腔路径第 i 段（三次曲线）上比例 t 处的点，按 map 变形后的位置
function hbWall(str, i, t, map) {
  var segs = HB_PARSED[str] || (HB_PARSED[str] = hbParse(str)), a = map(segs[i - 1][1][segs[i - 1][1].length - 1]);
  var b = segs[i][1].map(map), m = 1 - t;
  return [0, 1].map(function (j) { return m * m * m * a[j] + 3 * m * m * t * b[0][j] + 3 * m * t * t * b[1][j] + t * t * t * b[2][j]; });
}
function hbPull(q, c, k) { return [q[0] + (c[0] - q[0]) * k, q[1] + (c[1] - q[1]) * k]; }
// 血管口外端的中线点（剖面坐标）：外面的血管从这里接着画
function hbPort(i, k) {
  var p = HB_PORTS[i], hz = p[0] === '肺静脉';
  return hz ? hbAt([p[2], (p[3] + p[4]) / 2], k) : hbAt([(p[1] + p[2]) / 2, p[3]], k);
}

// 血流方向：三个阶段各一组白箭头（heart.svg 坐标），按 st.w 淡入淡出
// 进心室的箭头从房室口正中（两片瓣叶之间）穿过；进出血管的箭头首尾都在管腔里
var HB_ARROWS = [
  [[[-142, -60], [-118, 0], [-116, 112]], [[138, -60], [115, 0], [113, 118]]],
  [[[-84, 176], [-52, 60], [-47, -90], [-47, -250]], [[92, 190], [38, 60], [27, -90], [27, -262]]],
  [[[-146, -228], [-146, -150], [-147, -100]], [[-178, 104], [-178, 60], [-172, 16]], [[262, -50], [206, -50], [150, -42]], [[-118, -6], [-116, 104]], [[115, -6], [113, 112]]],
];
function hbArrows(g, st) {
  HB_ARROWS.forEach(function (set, i) {
    if (st.w[i] < 0.02) return;
    var ag = svgEl(g, 'g', { opacity: bioR(st.w[i]) });
    set.forEach(function (pts) { humArrow(ag, pts.map(function (q) { return hbAt(q); })); });
  });
}

// 血液循环：人教版七下「血液循环的途径」观察与思考图，管路走法参照苏教版图 10-10 模式图。(x, y) 是心脏房室之间的中点，scale 1 时约 600 宽、1000 高。
// 最上面是身体上部的毛细血管网，最下面是身体下部的；两肺在心脏上方左右两侧，图左的肺是右肺。动脉血红，静脉血蓝紫；
// 毛细血管网里由红渐变到蓝紫（体循环），肺里由蓝紫渐变到红（肺循环）。
// 管路：上、下腔静脉竖直进右心房；主动脉从左心室向上，在两肺上方转向图右，接到图右的大动脉上，再分到身体上部、下部；
// 肺动脉从右心室向上，在两肺之间分成 T 形，两支从肺门进肺（左支从上腔静脉后面、右支从主动脉后面穿过）；
// 肺静脉从肺底出来最短地进左心房：图右肺的一支直下，图左肺的一支在心脏上方从三条大血管后面横过去。血管转角画成圆角。
// opts = { t（时刻：每增加 1，红细胞走完一次经身体上部的体循环；其余几条路同样的速度）,
//          flow（'both' 默认，'systemic' 只画体循环、'pulmonary' 只画肺循环的红细胞，false 不画）, 以及共用 opts }。
// 红细胞经过毛细血管网时变色：体循环由红变蓝紫，肺循环由蓝紫变红；在肺里只走毛细血管网。
// 结构：左心房、左心室、右心房、右心室、主动脉、肺动脉、肺静脉、上腔静脉、下腔静脉、肺部毛细血管、全身毛细血管。
// 名称按锚点分两侧，引线横平竖直。labels 为 'left' 时左心室、主动脉仍标在右侧，为 'right' 时上下腔静脉、右心房、右心室仍标在左侧，
// 不然引线要横穿大血管。
// 另返回 loops = { systemic: [经身体上部, 经身体下部], pulmonary: [经图左的肺, 经图右的肺] }：画布坐标的折线，从心室出发、到心房为止；
//   spots = { lung, body }：图左肺里、身体下部毛细血管网里适合放大的一点（给 bioZoom）。
function bloodCirculation(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = +opts.t || 0, flow = opts.flow == null ? 'both' : opts.flow;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  artDefs(root);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var C = CIRC, A = {};
  // 血管：肺静脉在最后面，再画肺动脉、腔静脉、主动脉（前面的血管盖住后面的，墨线在交叉处断开）
  var tubes = function (name, list, blood) {
    var tg = svgEl(g, 'g', { 'data-part': name });
    circTubes(tg, list.map(function (r) { return { pts: C.route(r), w: r.w }; }), blood);
  };
  tubes('肺静脉', [C.pvL, C.pvR], 'a');
  tubes('肺动脉', [C.pa, C.paBar], 'v');
  tubes('上腔静脉', [C.svc], 'v');
  tubes('下腔静脉', [C.ivc], 'v');
  tubes('主动脉', [C.ao, C.up, C.down, C.aoJoint], 'a');
  // 两肺：平涂肺色，里面是肺部毛细血管网；画在血管上面，肺动脉、肺静脉的管端藏在肺门里。
  // 网里由上（肺动脉从肺门进来）蓝紫到下（连肺静脉）红
  var lg = svgEl(g, 'g', { 'data-part': '肺部毛细血管' });
  C.lungs.forEach(function (L, i) {
    svgEl(lg, 'path', { d: bioCurve(L, true) }, 'bd-circ-lung');
    circNet(lg, C.net(i), [[0, -400], [0, -200]], ['v', 'a']);
  });
  // 身体里的毛细血管网：由右（连动脉）红到左（连静脉）蓝紫
  var bg = svgEl(g, 'g', { 'data-part': '全身毛细血管' });
  [C.netUpY, C.netLowY].forEach(function (cy) { circNet(bg, circLens(cy, C.netX[0], C.netX[1]), [[C.netX[1], cy], [C.netX[0], cy]], ['a', 'v']); });
  // 心脏：静止的舒张状态，不画瓣膜
  var hA = hbHeart(g, { ca: 0, cv: 0 }, { k: C.k }).anchors;
  for (var n in hA) A[n] = hA[n];
  A['主动脉'] = [C.R, -400]; A['主动脉.左'] = [C.R, -400];
  A['肺动脉'] = [C.port(1)[0], -230]; A['肺动脉.右'] = [C.port(1)[0], -230];
  A['肺静脉'] = [C.pvX[1], -100]; A['肺静脉.左'] = [C.pvL.pts[0][0], -138];
  A['上腔静脉'] = [C.port(0)[0], -470]; A['下腔静脉'] = [C.port(3)[0], 200];
  A['肺部毛细血管'] = [160, -260]; A['肺部毛细血管.左'] = [-200, -260];
  A['全身毛细血管'] = [60, C.netLowY + 28]; A['全身毛细血管.右'] = [150, C.netLowY + 28];
  // 红细胞
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; };
  var paths = C.paths(), sys = [paths.up, paths.low], pul = [paths.lungL, paths.lungR], ref = paths.up.line.len;
  if (flow) {
    var cg = svgEl(g, 'g', {});
    (flow === 'pulmonary' ? [] : sys).concat(flow === 'systemic' ? [] : pul).forEach(function (q) {
      humCells(cg, q.line, t * ref / q.line.len, { count: Math.round(q.line.len / 90), change: q.change, from: q.from, r: 8 });
    });
  }
  var anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var o = hbSides(opts, CIRC_NAMES, ['左心室', '主动脉'], ['上腔静脉', '下腔静脉', '右心房', '右心室']);
  var out = bioFinish(root, anchors, o, [x - 300 * s, y - 596 * s, x + 300 * s, y + 402 * s], x);
  var canvas = function (q) { return q.line.pts.map(P); };
  out.loops = { systemic: sys.map(canvas), pulmonary: pul.map(canvas) };
  out.spots = { lung: P([-200, -300]), body: P([60, C.netLowY]) };
  return out;
}
var CIRC_NAMES = ['左心房', '左心室', '右心房', '右心室', '主动脉', '肺动脉', '肺静脉', '上腔静脉', '下腔静脉', '肺部毛细血管', '全身毛细血管'];

// 血液循环的几何（原点是心脏房室之间的中点）：心脏按 k 缩小。各段血管是折线（转角处 r 圆角）和宽 w，红细胞走的路就是这些中线。
var CIRC = (function () {
  var k = 0.72, U = -545, L = 350, R = 262, YA = -470, YP = -340, YV = -118;
  var port = function (i) { return hbPort(i, k); };
  var pw = function (i) { var q = HB_PORTS[i]; return (q[0] === '肺静脉' ? q[4] - q[3] : q[2] - q[1]) * HB_K * k; };
  // 管端伸进血管口 2，盖住接缝
  var into = function (q, dx, dy) { return [q[0] + dx, q[1] + dy]; };
  var sv = port(0), pa = port(1), ao = port(2), iv = port(3), p1 = port(4), p2 = port(5);
  var pvX = [166, 196], netX = [-50, 230];
  // 两肺：肺尖在上，肺底微凹，内侧缘中部是肺门（照 lung 模板拉到各自的框里）
  var T = [[44, -446], [76, -452], [112, -432], [138, -392], [152, -340], [158, -290], [152, -248], [120, -236], [84, -240], [52, -246], [42, -270], [46, -312], [40, -350], [38, -400]];
  var lung = function (x0, w, sx) { return T.map(function (q) { return [x0 + sx * (q[0] - 38) / 120 * w, -430 + (q[1] + 452) / 216 * 280]; }); };
  var C = {
    k: k, R: R, netUpY: U, netLowY: L, netX: netX, port: port, pvX: pvX,
    lungs: [lung(-120, 144, -1), lung(72, 156, 1)],
    lungMid: [[-192, -290], [150, -290]],
    // 主动脉：左心室向上，在两肺上方转向图右，接到图右的大动脉上，再分到身体上部、下部
    ao: { w: pw(2), r: 24, pts: [into(ao, 0, 2), [ao[0], YA], [R, YA]] },
    up: { w: pw(2), r: 22, pts: [[R, YA], [R, U], [netX[1], U]] },
    down: { w: pw(2), r: 22, pts: [[R, YA], [R, L], [netX[1], L]] },
    aoJoint: { w: pw(2), r: 0, pts: [[R, YA - 12], [R, YA + 12]] },   // 只画不走：盖住上下两支在分叉处的接缝
    // 上、下腔静脉：从毛细血管网左端拐一个弯，竖直进右心房
    svc: { w: pw(0), r: 20, pts: [[netX[0], U], [sv[0], U], into(sv, 0, 2)] },
    ivc: { w: pw(3), r: 20, pts: [[netX[0], L], [iv[0], L], into(iv, 0, -2)] },
    // 肺动脉：右心室向上，在两肺之间分成 T 形，两端伸进肺门（被肺盖住）
    pa: { w: pw(1), r: 0, pts: [into(pa, 0, 2), [pa[0], YP]] },
    paBar: { w: pw(1) - 6, r: 0, pts: [[-136, YP], [86, YP]] },
    // 肺静脉：从肺底出来；图右肺的一支直下进左心房下面的口，图左肺的一支横过心脏上方、进上面的口
    pvL: { w: pw(4), r: 16, pts: [[-150, -170], [-150, YV], [pvX[0], YV], [pvX[0], p1[1]], into(p1, -2, 0)] },
    pvR: { w: pw(5), r: 16, pts: [[pvX[1], -170], [pvX[1], p2[1]], into(p2, -2, 0)] },
    // 毛细血管网里红细胞走的路
    netUp: { r: 0, pts: [[netX[1], U], [160, U + 10], [90, U - 10], [20, U + 10], [netX[0], U]] },
    netLow: { r: 0, pts: [[netX[1], L], [160, L - 10], [90, L + 10], [20, L - 10], [netX[0], L]] },
    lungL: { r: 0, pts: [[-136, YP], [-160, -366], [-200, -366], [-218, -322], [-220, -262], [-205, -218], [-180, -196], [-156, -186], [-150, -170]] },
    lungR: { r: 0, pts: [[86, YP], [102, -368], [145, -372], [180, -340], [190, -285], [188, -232], [pvX[1], -170]] },
    paL: { r: 0, pts: [[pa[0], YP], [-136, YP]] }, paR: { r: 0, pts: [[pa[0], YP], [86, YP]] },
    // 心脏里的一小段：从心室中间到出口，从入口到心房中间（heart.svg 坐标换算）
    lv: { r: 0, pts: [hbAt([96, 150], k), hbAt([40, 60], k), hbAt([27, -100], k), ao] },
    rv: { r: 0, pts: [hbAt([-90, 150], k), hbAt([-52, 60], k), hbAt([-47, -100], k), pa] },
    ra: { r: 0, pts: [sv, hbAt([-146, -60], k)] }, raI: { r: 0, pts: [iv, hbAt([-172, -20], k)] },
    la: { r: 0, pts: [p1, hbAt([130, -50], k)] }, la2: { r: 0, pts: [p2, hbAt([130, -20], k)] },
  };
  C.net = function (i) { return C.lungs[i].map(function (q) { return hbPull(q, C.lungMid[i], 0.18); }); };
  // 折线 → 带圆角的点列（圆角按 8 段取点）
  C.route = function (rt) {
    var p = rt.pts, r = rt.r || 0, out = [p[0]];
    for (var i = 1; i < p.length - 1; i++) {
      var a = p[i - 1], b = p[i], c = p[i + 1];
      var l1 = Math.hypot(b[0] - a[0], b[1] - a[1]), l2 = Math.hypot(c[0] - b[0], c[1] - b[1]), rr = Math.min(r, l1 / 2, l2 / 2);
      if (!rr) { out.push(b); continue; }
      var u = [b[0] - (b[0] - a[0]) / l1 * rr, b[1] - (b[1] - a[1]) / l1 * rr], v = [b[0] + (c[0] - b[0]) / l2 * rr, b[1] + (c[1] - b[1]) / l2 * rr];
      for (var j = 0; j <= 8; j++) {
        var q = j / 8, m = 1 - q;
        out.push([m * m * u[0] + 2 * m * q * b[0] + q * q * v[0], m * m * u[1] + 2 * m * q * b[1] + q * q * v[1]]);
      }
    }
    out.push(p[p.length - 1]);
    return out;
  };
  // 拼成红细胞走的四条路，记下经过毛细血管网的一段（change：变色的起止比例）
  C.paths = function () {
    var join = function (segs, net) {
      var pts = [], a = 0, b = 0;
      segs.forEach(function (sg, i) {
        var smp = sg.r ? C.route(sg) : bioSample(sg.pts, false, 8);
        if (pts.length) smp = smp.slice(1);
        if (i === net) a = pts.length;
        pts = pts.concat(smp);
        if (i === net) b = pts.length - 1;
      });
      var line = bioMeasure(pts);
      return { line: line, change: [line.cum[a] / line.len, line.cum[b] / line.len] };
    };
    var r = {
      up: join([C.lv, C.ao, C.up, C.netUp, C.svc, C.ra], 3),
      low: join([C.lv, C.ao, C.down, C.netLow, C.ivc, C.raI], 3),
      lungL: join([C.rv, C.pa, C.paL, C.lungL, C.pvL, C.la], 3),
      lungR: join([C.rv, C.pa, C.paR, C.lungR, C.pvR, C.la2], 3),
    };
    r.up.from = r.low.from = 'a'; r.lungL.from = r.lungR.from = 'v';
    return r;
  };
  return C;
})();

// 一组血管：沿中线 pts（已带圆角的点列）画宽 w 的管，平涂血色，两侧墨线压在管壁上（和心脏的血管口同一种墨线，接得上）。
// 先描全部墨线、再压全部填色，同组的管在分叉、相接处连成一体，不留接缝。
function circTubes(parent, list, blood) {
  list.forEach(function (q) { svgEl(parent, 'path', { d: bioPoly(q.pts), style: 'stroke-width: ' + bioR(q.w + 3) + 'px; stroke-linecap: butt' }, 'bd-bio-tube-ink'); });
  list.forEach(function (q) { svgEl(parent, 'path', { d: bioPoly(q.pts), style: 'stroke-width: ' + bioR(q.w - 3) + 'px; stroke-linecap: butt' }, blood === 'a' ? 'bd-hum-artery' : 'bd-hum-vein'); });
}

// 毛细血管网：outline 是外形（闭合的点列），里面填从 grad[0] 到 grad[1] 渐变的血色（blood[0] → blood[1]），
// 再按蜂窝格画出一样大的网眼（离外形边缘太近的不画），网眼之间就是一根根毛细血管。
function circNet(parent, outline, grad, blood) {
  var id = bioUid('bd-circ-net'), col = function (b) { return 'stop-color: var(' + (b === 'a' ? '--bio-artery' : '--bio-vein') + ')'; };
  var lg = svgEl(svgEl(parent, 'defs', {}), 'linearGradient', { id: id, gradientUnits: 'userSpaceOnUse', x1: grad[0][0], y1: grad[0][1], x2: grad[1][0], y2: grad[1][1] });
  svgEl(lg, 'stop', { offset: 0.15, style: col(blood[0]) });
  svgEl(lg, 'stop', { offset: 0.85, style: col(blood[1]) });
  var d = bioCurve(outline, true);
  svgEl(parent, 'path', { d: d, fill: 'url(#' + id + ')' }, 'bd-hum-net');
  var edge = bioSample(outline, true, 6), xs = edge.map(function (q) { return q[0]; }), ys = edge.map(function (q) { return q[1]; });
  var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys);
  // 蜂窝格：六边形格子外接圆半径 12，网眼比格子小一圈（2.4 宽的一圈就是毛细血管）
  var cx0 = (x0 + x1) / 2, cy0 = (y0 + y1) / 2, holes = '', RH = 12, cw = Math.sqrt(3) * RH, ch = 1.5 * RH, hr = RH - 2.4 / Math.cos(Math.PI / 6);
  for (var row = -24; row <= 24; row++) {
    var yy = cy0 + row * ch;
    if (yy < y0 || yy > y1) continue;
    for (var col2 = -24; col2 <= 24; col2++) {
      var xx = cx0 + col2 * cw + (row % 2 ? cw / 2 : 0);
      if (xx < x0 || xx > x1 || !humInside(edge, xx, yy) || humEdgeDist(edge, xx, yy) < 13) continue;
      for (var j = 0; j < 6; j++) {
        var an = Math.PI / 6 + j * Math.PI / 3;
        holes += (j ? ' L ' : 'M ') + bioPt([xx + hr * Math.cos(an), yy + hr * Math.sin(an)]);
      }
      holes += ' Z ';
    }
  }
  svgEl(parent, 'path', { d: holes }, 'bd-hum-net-hole');
  svgEl(parent, 'path', { d: d }, 'bd-ink');
}
// 身体里的毛细血管网：两头接血管、中间鼓起的梭形，cy 是中线，x0、x1 是两端
function circLens(cy, x0, x1) {
  var top = [], bot = [], c = (x0 + x1) / 2, hw = (x1 - x0) / 2;
  for (var i = 0; i <= 16; i++) {
    var xx = x0 + (x1 - x0) * i / 16, h = Math.max(16, 44 * Math.pow(Math.max(0, 1 - Math.pow((xx - c) / hw, 2)), 0.6));
    top.push([xx, cy - h]); bot.push([xx, cy + h]);
  }
  return top.concat(bot.reverse());
}

// 消化系统：人教版七下图 4-22「消化系统的组成和功能示意图」。(x, y) 是正中线上膈的高度，scale 1 时约 520 宽、1310 高（头顶到会阴）。
// 头颈画正中矢状切面、面朝左，躯干正面；图的左侧是人体的右侧：肝在图左，胃在图右，盲肠、阑尾在图左下。
// opts = { t（不写时不画食物；写了画食物团沿消化道走：每增加 1，从口腔走到肛门一遍，越往后越小，表示逐渐被消化吸收）, 以及共用 opts }。
// 结构：口腔、咽、食道、胃、十二指肠、小肠、大肠、肛门、唾液腺、肝脏、胆囊、胰。名称按教材图：肝写「肝脏」，十二指肠单列（属于小肠）。
// 另返回 tract（画布坐标的折线：口腔 → 咽 → 食道 → 胃 → 十二指肠 → 小肠 → 大肠 → 肛门，给 bioFlow），
//   marks（tract 上各段起点的比例：{ 咽, 食道, 胃, 小肠, 大肠, 肛门 }，页面据此写「食物到了哪里」），spot（小肠里适合放大看绒毛的一点）。
function digestive(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {}, k, D = DIG;
  var look = art(g, 'digestive', 0, 0);
  for (k in look.anchors) A[k] = look.anchors[k];
  humTube(svgEl(g, 'g', { 'data-part': '食道' }), D.esophagus, 20, 'bd-hum-gullet');
  art(g, 'digestive-back', 0, 0);
  // 小肠：十二指肠绕着胰头弯成 C 形，接着盘曲在腹腔中部，从图左下接到大肠
  humTube(svgEl(g, 'g', { 'data-part': '十二指肠' }), D.duodenum, 24, 'bd-hum-gut-s');
  var sg = svgEl(g, 'g', { 'data-part': '小肠' });
  humTube(sg, D.small, 22, 'bd-hum-gut-s');
  // 环形皱襞：沿中线每隔 10 一道横纹
  var sl = bioMeasure(bioSample(D.small, false, 8)), fd = '';
  for (var l0 = 8; l0 < sl.len - 4; l0 += 10) {
    var sq = bioAt(sl, l0 / sl.len), sx = -Math.sin(sq.angle) * 8, sy = Math.cos(sq.angle) * 8;
    fd += 'M ' + bioPt([sq.p[0] - sx, sq.p[1] - sy]) + ' L ' + bioPt([sq.p[0] + sx, sq.p[1] + sy]) + ' ';
  }
  svgEl(sg, 'path', { d: fd }, 'bd-circ-fold');
  // 大肠：阑尾挂在盲肠下面；结肠上一道道结肠袋的横纹
  var lg = svgEl(g, 'g', { 'data-part': '大肠' });
  var ad = bioCurve(D.appendix, false), cd = bioCurve(D.colon, false);
  svgEl(lg, 'path', { d: ad, style: 'stroke-width: 15px' }, 'bd-bio-tube-ink');
  svgEl(lg, 'path', { d: ad, style: 'stroke-width: 9px; stroke-linecap: round' }, 'bd-hum-gut-l');
  svgEl(lg, 'path', { d: cd, style: 'stroke-width: 44px' }, 'bd-bio-tube-ink');
  svgEl(lg, 'path', { d: cd, style: 'stroke-width: 38px; stroke-linecap: round' }, 'bd-hum-gut-l');
  var line = bioMeasure(bioSample(D.colon, false, 8)), hd = '';
  for (var l = 30; l < line.len - 60; l += 22) {
    var q = bioAt(line, l / line.len), nx = -Math.sin(q.angle), ny = Math.cos(q.angle);
    hd += 'M ' + bioPt([q.p[0] - nx * 16, q.p[1] - ny * 16]) + ' Q ' + bioPt([q.p[0] + Math.cos(q.angle) * 5, q.p[1] + Math.sin(q.angle) * 5]) + ' ' + bioPt([q.p[0] + nx * 16, q.p[1] + ny * 16]) + ' ';
  }
  svgEl(lg, 'path', { d: hd }, 'bd-hum-haustra');
  var ag = svgEl(g, 'g', { 'data-part': '肛门' }), end = D.colon[D.colon.length - 1];
  svgEl(ag, 'ellipse', { cx: end[0], cy: end[1], rx: 15, ry: 7 }, 'bd-hum-anus');
  var fr = art(g, 'digestive-front', 0, 0);
  // 食物团：沿消化道走，越走越小
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; };
  var tract = D.tract(), tl = tract.line;
  if (opts.t != null) {
    var fg = svgEl(g, 'g', {}), n = 7;
    for (var i = 0; i < n; i++) {
      var u = ((((i / n + +opts.t) % 1) + 1) % 1), at = bioAt(tl, u), op = Math.max(0, Math.min(1, u / 0.03, (1 - u) / 0.03));
      svgEl(fg, 'circle', { cx: bioR(at.p[0]), cy: bioR(at.p[1]), r: bioR(13 - 7 * u), opacity: bioR(op) }, 'bd-hum-food');
    }
  }
  A['食道'] = [34, -150]; A['食道.左'] = [14, -150];
  A['十二指肠'] = [-60, 222]; A['胰.左'] = [-16, 256];
  A['小肠'] = [168, 442]; A['小肠.左'] = [-148, 410];
  A['大肠'] = [-214, 380]; A['大肠.右'] = [222, 380];
  A['肛门'] = [-14, end[1]]; A['肛门.右'] = [14, end[1]];
  var anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var out = bioFinish(root, anchors, opts, [x - 256 * s, y - 612 * s, x + 256 * s, y + 700 * s], x);
  out.tract = tl.pts.map(P);
  out.marks = tract.marks;
  out.spot = P([8, 442]);
  return out;
}

// 消化系统的几何（原点是正中线上膈的高度）。头部的点按 digestive.svg 的换算从 respiratory 的坐标来：x' = (x − 19) × 0.8，y' = (y + 205) × 0.8 − 262。
var DIG = (function () {
  var hd = function (q) { return [(q[0] - 19) * 0.8, (q[1] + 205) * 0.8 - 262]; };
  var D = {
    mouth: [[-150, -380], [-120, -390], [-60, -394], [0, -394], [30, -388], [52, -370], [62, -330], [62, -280], [56, -236]].map(hd),
    // 食道在胸腔里斜到 x = 56，从肝后面竖直下到贲门，贲门在食道正下方
    esophagus: [hd([56, -236]), [27, -240], [24, -160], [30, -80], [48, -40], [56, -14], [56, 40], [56, 104]],
    stomachPath: [[56, 104], [110, 130], [160, 150], [160, 190], [120, 215], [70, 214], [30, 200], [6, 197]],
    // 十二指肠：从幽门向图左，绕着胰头弯成 C 形，整个露在横结肠上方，末端从横结肠后面接空肠
    duodenum: [[6, 197], [-26, 198], [-50, 210], [-63, 234], [-62, 260], [-46, 280], [-14, 290], [24, 289], [52, 282], [66, 300]],
    appendix: [[-186, 500], [-182, 528], [-170, 546], [-154, 552]],
    colon: [[-186, 502], [-196, 470], [-198, 420], [-196, 370], [-184, 346], [-150, 336], [-60, 338], [40, 340], [130, 334], [184, 336], [200, 360], [204, 420], [204, 520], [196, 576], [164, 604], [110, 614], [56, 614], [20, 628], [2, 652], [0, 676]],
  };
  // 小肠：盘曲的肠袢挤满结肠框，下到盆腔。中线是结肠框里 4×3 个粗格的一棵生成树绕一圈走出来的路（细格 40，不自交），
  // 起点从横结肠后面接十二指肠，终点在横结肠后面向左、沿升结肠内侧下到盲肠（回肠末端）
  var sm = [[66,  300],  [72,  322],  [88,  348],  [88,  362],  [128,  362],  [168,  362],  [168,  402],  [168,  442],  [168,  482],  [128,  482],  [128,  442],  [128,  402],  [88,  402],  [88,  442],  [88,  482],  [88,  522],  [128,  522],  [168,  522],  [168,  562],  [128,  562],  [88,  562],  [48,  562],  [48,  522],  [48,  482],  [8,  482],  [8,  522],  [8,  562],  [-32,  562],  [-72,  562],  [-112,  562],  [-112,  522],  [-72,  522],  [-32,  522],  [-32,  482],  [-72,  482],  [-112,  482],  [-112,  442],  [-112,  402],  [-112,  362],  [-72,  362],  [-32,  362],  [8,  362],  [8,  402],  [-32,  402],  [-72,  402],  [-72,  442],  [-32,  442],  [8,  442],  [48,  442],  [48,  402],  [48,  362],  [44,  340],  [10,  338],  [-60,  338],  [-120,  340],  [-146,  356],  [-148,  400],  [-150,  440],  [-160,  464],  [-178,  474]];
  D.small = sm;
  // 食物走的路：口腔 → … → 大肠（从盲肠上方进，向上）→ 肛门；marks 记各段起点在全程的比例
  D.tract = function () {
    var segs = [['口腔', D.mouth.slice(0, 5)], ['咽', D.mouth.slice(4)], ['食道', D.esophagus.slice(1)], ['胃', D.stomachPath], ['小肠', D.duodenum.concat(D.small.slice(1))], ['大肠', D.colon.slice(1, -2)], ['肛门', D.colon.slice(-2)]];
    var pts = [], at = {};
    segs.forEach(function (sg) {
      var smp = bioSample(sg[1], false, 6);
      if (pts.length) smp = smp.slice(1);
      at[sg[0]] = pts.length ? pts.length - 1 : 0;
      pts = pts.concat(smp);
    });
    var line = bioMeasure(pts), marks = {};
    for (var n in at) if (n !== '口腔') marks[n] = bioR(line.cum[at[n]] / line.len * 1000) / 1000;
    return { line: line, marks: marks };
  };
  return D;
})();

// 泌尿系统：人教版七下图 4-43「泌尿系统的组成示意图」。(x, y) 是正中线上肾门的高度，scale 1 时约 545 宽、950 高（下胸到大腿）。
// 躯干正面，图的左侧是人体的右侧：右肾（图左）略低；下腔静脉（蓝紫）在图左，腹主动脉（红）在图右，各分出肾静脉、肾动脉进肾门（肾动脉在上、肾静脉在下）。
// opts = { cut（true 时图右的肾画成剖面：外层皮质、肾锥体，肾盏、肾盂接输尿管，同教材图 4-44 左）, fill（膀胱里的尿液 0…1，默认 0.5）,
//          t（写了画尿液从肾盂经输尿管流进膀胱，每增加 1 走一遍）, 以及共用 opts }。
// 结构：肾脏、输尿管、膀胱、尿道、肾动脉、肾静脉。labels 为 true / 'left' / 'right' 时器官名称在右侧（或指定的一侧）；
// 肾动脉、肾静脉的名称按教材放在图上方，引线竖直向上，不穿过肾。
// 另返回 ureters（两条折线：肾盂 → 膀胱，画布坐标）、spot（图右肾皮质里适合放大看肾单位的一点，给 bioZoom）。
function urinary(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, U = URI, fill = opts.fill == null ? 0.5 : Math.max(0, Math.min(1, +opts.fill));
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {}, k;
  var look = art(g, 'urinary', 0, 0);
  for (k in look.anchors) A[k] = look.anchors[k];
  // 血管：躯干下缘（y = 600）以下裁掉，髂血管从这里出画面通往大腿
  var cid = bioUid('bd-hum-trunk');
  svgEl(svgEl(g, 'clipPath', { id: cid }), 'rect', { x: -300, y: -360, width: 600, height: 960 });
  var vg = svgEl(g, 'g', { 'clip-path': 'url(#' + cid + ')' });
  // 一组管道：先描全部墨线，再压全部填色，分支处连成一体。list = [[点列, 宽, data-part 或 null]]
  var tubes = function (list, cls) {
    var inks = [], cols = [];
    list.forEach(function (it) {
      var at = it[2] ? { 'data-part': it[2] } : {};
      inks.push([svgEl(vg, 'g', at), it]);
    });
    list.forEach(function (it) {
      var at = it[2] ? { 'data-part': it[2] } : {};
      cols.push([svgEl(vg, 'g', at), it]);
    });
    inks.forEach(function (q) { svgEl(q[0], 'path', { d: bioCurve(q[1][0], false), style: 'stroke-width: ' + (q[1][1] + 6) + 'px; stroke-linecap: butt' }, 'bd-bio-tube-ink'); });
    cols.forEach(function (q) { svgEl(q[0], 'path', { d: bioCurve(q[1][0], false), style: 'stroke-width: ' + q[1][1] + 'px; stroke-linecap: butt' }, cls); });
  };
  var patch = function (pts, w, cls, part) { svgEl(svgEl(vg, 'g', part ? { 'data-part': part } : {}), 'path', { d: bioPoly(pts), style: 'stroke-width: ' + w + 'px; stroke-linecap: butt' }, cls); };
  // 前后层次（由后到前）：图左肾动脉（从下腔静脉后面过）→ 静脉一组 → 动脉一组（髂动脉压在髂静脉上）→ 图右肾静脉（从腹主动脉前面跨过）
  tubes([[U.renalA[1], 12, '肾动脉']], 'bd-hum-artery');
  // 主干和两条髂血管同宽：两条髂血管从画面上缘起和主干叠在一起，到分叉处才分开，分叉处没有台阶
  tubes([[[[U.ivc, -350], [U.ivc, 170]], 26, null], [U.iliacV[0], 26, null], [U.iliacV[1], 26, null], [U.renalV[1], 14, '肾静脉']], 'bd-hum-vein');
  tubes([[[[U.aorta, -350], [U.aorta, 130]], 24, null], [U.iliacA[0], 24, null], [U.iliacA[1], 24, null], [U.renalA[0], 12, '肾动脉']], 'bd-hum-artery');
  patch(U.renalA[1].slice(0, 2), 12, 'bd-hum-artery', '肾动脉');      // 盖住腹主动脉在图左肾动脉根部的墨线
  tubes([[U.renalV[0], 14, '肾静脉']], 'bd-hum-vein');
  patch([[U.ivc, U.renalV[0][0][1] - 14], [U.ivc, U.renalV[0][0][1] + 14]], 26, 'bd-hum-vein', null);   // 盖住下腔静脉里的肾静脉墨线
  // 输尿管：整肾时从肾门里伸出（起点被肾盖住）；剖面时和肾盏、肾盂连成一体画在剖面上
  var ug = svgEl(g, 'g', { 'data-part': '输尿管' });
  var ureter = function (cls, w) { U.ureters.forEach(function (l) { svgEl(ug, 'path', { d: bioCurve(l, false), style: 'stroke-width: ' + w + 'px; stroke-linecap: round' }, cls); }); };
  if (!opts.cut) { ureter('bd-bio-tube-ink', 16); ureter('bd-hum-ureter', 10); }
  art(g, 'urinary-kidney-r', U.kidR[0], U.kidR[1]);
  art(g, opts.cut ? 'urinary-cut' : 'urinary-kidney', U.kidL[0], U.kidL[1]);
  if (opts.cut) {
    var pk = svgEl(g, 'g', { 'data-part': '肾脏', transform: 'translate(' + U.kidL[0] + ',' + U.kidL[1] + ')' });
    ug = svgEl(g, 'g', { 'data-part': '输尿管' }); ureter('bd-bio-tube-ink', 16);
    URI_PELVIS.forEach(function (d) { svgEl(pk, 'path', { d: d }, 'bd-rb-ink-pass'); });
    ug = svgEl(g, 'g', { 'data-part': '输尿管' }); ureter('bd-hum-ureter', 10);
    pk = svgEl(g, 'g', { 'data-part': '肾脏', transform: 'translate(' + U.kidL[0] + ',' + U.kidL[1] + ')' });
    URI_PELVIS.forEach(function (d) { svgEl(pk, 'path', { d: d }, 'bd-rb-pelvis'); });
  }
  // 尿道画在膀胱后面，上端被膀胱盖住
  var rg = svgEl(g, 'g', { 'data-part': '尿道' });
  svgEl(rg, 'path', { d: bioPoly(U.urethra), style: 'stroke-width: 16px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(rg, 'path', { d: bioPoly(U.urethra), style: 'stroke-width: 10px; stroke-linecap: butt' }, 'bd-hum-ureter');
  // 膀胱：肌肉壁，里面的尿液按 fill 画到一定高度
  var bg = svgEl(g, 'g', { 'data-part': '膀胱' }), bd = bioCurve(U.bladder, true), cav = bioCurve(U.bladder.map(function (q) { return hbPull(q, [0, 412], 0.2); }), true);
  svgEl(bg, 'path', { d: bd }, 'bd-hum-bladder');
  svgEl(bg, 'path', { d: cav }, 'bd-hum-bladder-in');
  var id = bioUid('bd-hum-urine'), top = 460 - fill * 98;
  svgEl(svgEl(bg, 'clipPath', { id: id }), 'path', { d: cav });
  svgEl(bg, 'rect', { x: -70, y: bioR(top), width: 140, height: bioR(470 - top), 'clip-path': 'url(#' + id + ')' }, 'bd-hum-urine-fill');
  svgEl(bg, 'path', { d: cav }, 'bd-ink bd-thin');
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; };
  var ureters = U.ureters.map(function (l) { return bioSample(l, false, 8); });
  if (opts.t != null) ureters.forEach(function (l, i) { bioFlow(g, l, +opts.t + i * 0.1, { count: 4, r: 6, cls: 'bd-hum-urine' }); });
  A['输尿管'] = [-72, 200]; A['输尿管.右'] = [74, 200];
  A['膀胱'] = [60, 420]; A['膀胱.左'] = [-60, 420];
  A['尿道'] = [-4, 520]; A['尿道.右'] = [4, 520];
  // 肾动脉点在图右肾动脉（腹主动脉和肾之间），肾静脉点在图右肾静脉跨过腹主动脉之前（下腔静脉和腹主动脉之间的缝里），两处正上方都没有别的结构
  A['肾动脉'] = A['肾动脉.上'] = [62, -48]; A['肾动脉.左'] = [-60, -22]; A['肾动脉.右'] = [62, -48];
  A['肾静脉'] = A['肾静脉.上'] = [-1, -29]; A['肾静脉.左'] = [-60, 7]; A['肾静脉.右'] = [58, -19];
  var anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var lo = opts;
  if (opts.labels) {
    var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : 'right', sides = {};
    ['肾脏', '输尿管', '膀胱', '尿道'].forEach(function (n) { sides[n] = one; });
    sides['肾动脉'] = sides['肾静脉'] = 'top';
    lo = bioWith(opts, { labels: Array.isArray(opts.labels) ? opts.labels : true, sides: sides });
  }
  var out = bioFinish(root, anchors, lo, [x - 272 * s, y - 350 * s, x + 272 * s, y + 600 * s], x);
  out.ureters = ureters.map(function (l) { return l.map(P); });
  out.spot = P([U.kidL[0] + 38, U.kidL[1] - 40]);
  return out;
}

// 泌尿系统的几何（原点是正中线上肾门的高度）。kidR、kidL 是图左、图右两肾的中心（也是肾门的高度），肾门在中心内侧 22。
// 肾门处由上到下：肾动脉（比肾中心高 34）、肾静脉（高 3）、肾盂出口接输尿管（低 20 以下），上下各错开一个管径以上。
var URI = {
  kidR: [-120, 10], kidL: [124, -12],
  aorta: 20, ivc: -24,   // 腹主动脉、下腔静脉主干的 x
  // 髂动脉、髂静脉（各从画面上缘起，前一段叠成主干）：分叉后向下外侧，经膀胱两旁到躯干下缘出画面（y 600 以下裁掉）
  iliacA: [[[20, -350], [20, 90], [20, 130], [16, 176], [-14, 236], [-60, 330], [-102, 440], [-132, 540], [-148, 640]], [[20, -350], [20, 90], [20, 130], [24, 176], [56, 236], [96, 330], [126, 440], [146, 540], [156, 640]]],
  iliacV: [[[-24, -350], [-24, 120], [-24, 170], [-30, 214], [-60, 290], [-102, 380], [-140, 480], [-166, 570], [-178, 640]], [[-24, -350], [-24, 120], [-24, 170], [-16, 214], [24, 264], [80, 330], [134, 430], [168, 540], [184, 640]]],
  // 肾动脉：[图右, 图左]。图左一条从腹主动脉左缘发出，经下腔静脉后面到右肾
  renalA: [[[20, -54], [54, -48], [80, -46], [108, -46]], [[20, 2], [-8, -4], [-40, -18], [-72, -24], [-106, -24]]],
  // 肾静脉：[图右, 图左]。图右一条从下腔静脉发出，在腹主动脉前面跨过去到左肾
  renalV: [[[-24, -30], [-1, -29], [40, -22], [76, -16], [108, -14]], [[-24, 7], [-60, 7], [-106, 7]]],
  ureters: [[[-94, 29], [-84, 42], [-77, 66], [-74, 160], [-68, 260], [-56, 330], [-34, 364]], [[98, 7], [88, 20], [80, 44], [75, 150], [70, 260], [58, 330], [34, 364]]],
  bladder: [[0, 350], [40, 354], [62, 380], [66, 416], [54, 448], [30, 466], [0, 472], [-30, 466], [-54, 448], [-66, 416], [-62, 380], [-40, 354]],
  urethra: [[0, 450], [0, 530]],
};
// 剖开的左肾里的肾盏和肾盂（肾的局部坐标，原点是肾的中心）：四只漏斗形的肾盏各包住一个肾乳头，汇成漏斗形的肾盂，出肾门接输尿管
var URI_PELVIS = ["M -39.9 28.9 C -37.9 26.4 -31.2 17.7 -27.9 13.9 C -24.6 10.1 -21.8 9.3 -20 6 C -18.2 2.7 -17.6 -3.2 -17 -6 C -16.4 -8.8 -17.3 -9.1 -16.5 -11 C -15.8 -12.9 -13.5 -15.6 -12.5 -17.4 C -11.5 -19.3 -10.8 -19.6 -10.4 -22 C -10.1 -24.4 -10.8 -30 -10.4 -31.8 C -10.1 -33.7 -8.7 -33.3 -8.3 -33.1 C -7.8 -32.9 -8.5 -32.1 -7.7 -30.6 C -6.9 -29.2 -5.4 -25.2 -3.4 -24.3 C -1.4 -23.4 2.5 -25 4.2 -25.3 C 5.8 -25.7 5.9 -26.8 6.4 -26.5 C 6.8 -26.3 8 -25.6 6.9 -24.1 C 5.8 -22.6 1.2 -19.4 -0.4 -17.5 C -2 -15.7 -2 -14.4 -2.4 -12.9 C -2.9 -11.4 -3.7 -9.2 -3.1 -8.5 C -2.4 -7.8 -0.1 -8.6 1.4 -9 C 2.9 -9.4 4.1 -9.3 6 -10.8 C 8 -12.3 11.3 -16.8 12.9 -17.9 C 14.4 -19 15.1 -17.7 15.3 -17.3 C 15.5 -16.8 14.4 -16.7 14 -15.1 C 13.6 -13.5 11.9 -9.6 12.7 -7.6 C 13.6 -5.6 17.5 -3.9 18.9 -3.1 C 20.3 -2.2 21.1 -2.9 21.3 -2.4 C 21.5 -2 21.9 -0.6 20 -0.3 C 18.2 0 12.6 -0.9 10.2 -0.6 C 7.8 -0.4 6.9 0.5 5.5 1.2 C 4.2 2 2 3.1 2 4 C 2 4.9 4.2 6 5.5 6.8 C 6.9 7.5 7.8 8.4 10.2 8.6 C 12.6 8.9 18.2 8 20 8.3 C 21.9 8.6 21.5 10 21.3 10.4 C 21.1 10.9 20.3 10.2 18.9 11.1 C 17.5 11.9 13.6 13.6 12.7 15.6 C 11.9 17.6 13.6 21.5 14 23.1 C 14.4 24.7 15.5 24.8 15.3 25.3 C 15.1 25.7 14.4 27 12.9 25.9 C 11.3 24.8 8 20.3 6 18.8 C 4.1 17.3 2.9 17.4 1.4 17 C -0.1 16.6 -2.4 15.8 -3.1 16.5 C -3.7 17.2 -2.9 19.4 -2.4 20.9 C -2 22.4 -2 23.7 -0.4 25.5 C 1.2 27.4 5.8 30.6 6.9 32.1 C 8 33.6 6.8 34.3 6.4 34.5 C 5.9 34.8 5.8 33.7 4.2 33.3 C 2.5 33 -1.4 31.4 -3.4 32.3 C -5.4 33.2 -6.9 37.2 -7.7 38.6 C -8.5 40.1 -7.8 40.9 -8.3 41.1 C -8.7 41.3 -10.1 41.7 -10.4 39.8 C -10.8 38 -10.1 32.4 -10.4 30 C -10.8 27.6 -11.5 27.3 -12.5 25.4 C -13.5 23.6 -15.3 19.9 -16.5 19 C -17.8 18.1 -17.5 17.4 -20.1 20.1 C -22.7 22.8 -30.1 32.6 -32.1 35.1 Z"];

// 肾单位与尿的形成：人教版七下图 4-44 右、图 4-45。(x, y) 是图的中心，scale 1 时约 660×660（同 alveolus，可以放进 bioZoom 的放大圈）。
// 右上肾动脉分出入球小动脉，进肾小囊里盘成肾小球，汇成出球小动脉，再分成包绕肾小管的毛细血管网，汇入右下的肾静脉；
// 肾小囊套在肾小球外面，下接肾小管：先盘曲，再下行折返成 U 形，通到图左的集合管，尿液从下端流出。
// opts = { t（写了画物质颗粒：每增加 1 走一遍。血细胞和蛋白质留在血管里；水、无机盐、葡萄糖、尿素经肾小球过滤进肾小囊成为原尿；
//            肾小管把全部葡萄糖、大部分水和部分无机盐重吸收回毛细血管；剩下的水、无机盐和尿素成为尿液）,
//          clip（半径：图形裁成以 (x, y) 为心的圆，放进 bioZoom 的放大圈）, 以及共用 opts }。
// 颗粒样式类（页面写图例用）：bd-hum-water 水、bd-hum-glucose 葡萄糖、bd-hum-salt 无机盐、bd-hum-urea 尿素、bd-hum-protein 蛋白质；血细胞同 alveolus 的红细胞。
// 结构：肾小球、肾小囊、肾小管、入球小动脉、出球小动脉、毛细血管（肾小管外面的）、肾动脉、肾静脉。
// 名称按教材版式固定在两侧：肾小囊、肾小球、肾小管在左，几条血管和毛细血管在右，引线都不穿过肾动脉、肾静脉和集合管；labels 为 'left' / 'right' 时也这样排。
function nephron(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, N = NEPH;
  var root = svgEl(parent, 'g', {}, 'bd-bio'), host = root;
  artDefs(root);
  if (opts.clip) {
    var cid = bioUid('bd-bio-clip');
    svgEl(svgEl(root, 'clipPath', { id: cid }), 'circle', { cx: x, cy: y, r: opts.clip });
    host = svgEl(root, 'g', { 'clip-path': 'url(#' + cid + ')' });
  }
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' }), A = {};
  // 集合管、肾小管：黄色管腔里是原尿 / 尿液，外面一层管壁
  // 先描两条管的墨线，再压管壁、管腔，接口处连成一体
  var dg = svgEl(g, 'g', {}), tg = svgEl(g, 'g', { 'data-part': '肾小管' }), dd = bioPoly(N.duct), td = bioCurve(N.tubule, false);
  svgEl(dg, 'path', { d: dd, style: 'stroke-width: 46px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 32px' }, 'bd-bio-tube-ink');
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 26px' }, 'bd-hum-tubule');
  svgEl(tg, 'path', { d: td, style: 'stroke-width: 13px' }, 'bd-hum-lumen');
  var dg2 = svgEl(g, 'g', {});
  svgEl(dg2, 'path', { d: dd, style: 'stroke-width: 40px; stroke-linecap: butt' }, 'bd-hum-tubule');
  svgEl(dg2, 'path', { d: dd, style: 'stroke-width: 22px; stroke-linecap: butt' }, 'bd-hum-lumen');
  svgEl(dg2, 'path', { d: 'M -250 300 V 330 M -264 312 L -250 330 L -236 312' }, 'bd-hum-urine-arrow');
  svgEl(svgEl(g, 'g', { 'data-part': '肾小管' }), 'path', { d: 'M -200 -6 L -250 -6', style: 'stroke-width: 13px; stroke-linecap: butt' }, 'bd-hum-lumen');
  // 肾小囊：双层的杯，右侧是血管极的开口，开口两边的断面用墨线封住；囊腔里是原尿，下接肾小管
  var cg = svgEl(g, 'g', { 'data-part': '肾小囊' }), G = N.G;
  var on = function (r, a) { return [G[0] + r * Math.cos(a), G[1] + r * Math.sin(a)]; };
  svgEl(cg, 'path', { d: 'M ' + bioPt(G) + ' L ' + bioPt(on(86, N.poleTop)) + ' A 86 86 0 0 1 ' + bioPt(on(86, N.poleBot)) + ' Z' }, 'bd-hum-filtrate');
  svgEl(cg, 'circle', { cx: G[0], cy: G[1], r: 70 }, 'bd-hum-filtrate');
  var band = 'M ' + bioPt(on(86, N.poleBot)) + ' A 86 86 0 1 1 ' + bioPt(on(86, N.poleTop)) + ' L ' + bioPt(on(70, N.poleTop)) + ' A 70 70 0 1 0 ' + bioPt(on(70, N.poleBot)) + ' Z';
  svgEl(cg, 'path', { d: band }, 'bd-hum-capsule');
  svgEl(cg, 'path', { d: band }, 'bd-ink');
  svgEl(cg, 'path', { d: 'M ' + bioPt(N.tubule[0]) + ' L ' + bioPt(N.tubule[1]) + ' L ' + bioPt(N.tubule[2]), style: 'stroke-width: 13px' }, 'bd-hum-lumen');
  // 出球小动脉和毛细血管网：一条连续的管（出球小动脉 → 上横支 → 左纵干 → 下横支 → 肾静脉），右纵干和三条横支接在上面，
  // 接口是 T 形：横支的端点落在纵干的中线上。先描全部墨线，再压填色，接口处连成一体。
  // 填色分两段平涂：上段动脉血（红），下段静脉血（蓝紫），分界在 y = N.split
  var eg = svgEl(g, 'g', { 'data-part': '出球小动脉' }), pg = svgEl(g, 'g', { 'data-part': '毛细血管' });
  var ed = bioPoly(N.eff), pd = [N.cap, N.right].map(bioPoly).concat(N.rungs.map(function (r) { return bioCurve(r, false); })).join(' ');
  svgEl(eg, 'path', { d: ed, style: 'stroke-width: 17px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(pg, 'path', { d: pd, style: 'stroke-width: 17px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(svgEl(g, 'g', { 'data-part': '出球小动脉' }), 'path', { d: ed, style: 'stroke-width: 11px; stroke-linecap: butt' }, 'bd-hum-artery');
  var ca = bioUid('bd-hum-cap'), cv = bioUid('bd-hum-cap');
  svgEl(svgEl(g, 'clipPath', { id: ca }), 'rect', { x: -400, y: -400, width: 800, height: 400 + N.split });
  svgEl(svgEl(g, 'clipPath', { id: cv }), 'rect', { x: -400, y: N.split, width: 800, height: 400 - N.split });
  svgEl(svgEl(g, 'g', { 'data-part': '毛细血管', 'clip-path': 'url(#' + ca + ')' }), 'path', { d: pd, style: 'stroke-width: 11px; stroke-linecap: butt' }, 'bd-hum-artery');
  svgEl(svgEl(g, 'g', { 'data-part': '毛细血管', 'clip-path': 'url(#' + cv + ')' }), 'path', { d: pd, style: 'stroke-width: 11px; stroke-linecap: butt' }, 'bd-hum-vein');
  // 入球小动脉：从肾动脉下端发出，经血管极进囊，末端被肾小球盖住
  humTube(svgEl(g, 'g', { 'data-part': '入球小动脉' }), N.aff, 16, 'a');
  // 肾小球：八个盘曲的毛细血管袢叠成一团，一个一个画，交叠处看得出前后
  var gg = svgEl(g, 'g', { 'data-part': '肾小球' });
  N.glom.forEach(function (l) {
    var gd = bioCurve(l, true);
    svgEl(gg, 'path', { d: gd, style: 'stroke-width: 13px' }, 'bd-bio-tube-ink');
    svgEl(gg, 'path', { d: gd, style: 'stroke-width: 7px' }, 'bd-hum-artery');
  });
  // 肾动脉、肾静脉：竖直的一段，断口画管腔；接口处补一段小血管的填色，盖住大血管的墨线
  humTube(svgEl(g, 'g', { 'data-part': '肾动脉' }), N.artery, 40, 'a', true);
  svgEl(svgEl(g, 'g', { 'data-part': '入球小动脉' }), 'path', { d: bioPoly(N.aff.slice(0, 2)), style: 'stroke-width: 16px; stroke-linecap: butt' }, 'bd-hum-artery');
  humTube(svgEl(g, 'g', { 'data-part': '肾静脉' }), N.vein, 40, 'v', true);
  var ve = N.cap[N.cap.length - 1];
  svgEl(svgEl(g, 'g', { 'data-part': '毛细血管' }), 'path', { d: 'M ' + bioPt([ve[0] - 6, ve[1]]) + ' L ' + bioPt([N.vein[0][0], ve[1]]), style: 'stroke-width: 11px; stroke-linecap: butt' }, 'bd-hum-vein');
  // 物质颗粒
  if (opts.t != null) {
    var t = +opts.t, routes = N.routes(), ref = routes.blood.len, pz = svgEl(g, 'g', {});
    humCells(pz, routes.blood, t * ref / routes.blood.len * 0.5, { count: 9, change: routes.bloodChange, from: 'a', r: 7 });
    NEPH_KINDS.forEach(function (kd) {
      var line = routes[kd[1]];
      bioFlow(pz, line.pts, (t * ref / line.len) * 0.5 + kd[3], { count: kd[2], cls: kd[0], r: kd[4] });
    });
  }
  A['肾小球'] = [-30, -186]; A['肾小囊'] = [G[0] - 78, G[1] - 30];
  A['肾小管'] = [-86, -88];
  A['入球小动脉'] = [150, -205]; A['出球小动脉'] = [140, -140];
  A['毛细血管'] = [N.right[Math.round(N.right.length * 0.45)][0], N.right[Math.round(N.right.length * 0.45)][1]];
  A['肾动脉'] = [236, -296]; A['肾静脉'] = [236, 250];
  var P = function (q) { return [x + q[0] * s, y + q[1] * s]; }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var lo = opts;
  if (opts.labels) {
    var sides = { 肾小球: 'left', 肾小囊: 'left', 肾小管: 'left', 入球小动脉: 'right', 出球小动脉: 'right', 毛细血管: 'right', 肾动脉: 'right', 肾静脉: 'right' };
    lo = bioWith(opts, { labels: Array.isArray(opts.labels) ? opts.labels : true, sides: sides });
  }
  var r = opts.clip || 330 * s;
  return bioFinish(root, anchors, lo, [x - r, y - r, x + r, y + r], x);
}

// 颗粒：[样式类, 走哪条路, 个数, 错开, 半径]
var NEPH_KINDS = [
  ['bd-hum-protein', 'blood', 4, 0.06, 8],
  ['bd-hum-glucose', 'glucose', 4, 0, 7], ['bd-hum-water', 'waterBack', 6, 0.1, 6], ['bd-hum-salt', 'saltBack', 3, 0.3, 6],
  ['bd-hum-water', 'urine', 3, 0.05, 6], ['bd-hum-salt', 'urine', 3, 0.22, 6], ['bd-hum-urea', 'urine', 4, 0.13, 7],
];

// 肾单位的几何（原点是图的中心）。G 是肾小球中心；glom 是肾小球的八个毛细血管袢（闭合）；eff、cap 是同一条曲线上取的密点，
// 在出球小动脉和毛细血管的分界处分开；right 是毛细血管网的右纵干，rungs 是左右纵干之间的横支（端点在纵干的中线上）；glomPath 是颗粒穿过肾小球走的路。
var NEPH_GEO = {"G": [-10, -176], "glom": [[[-24.2, -188.0], [-26.9, -174.9], [-41.4, -172.8], [-52.3, -172.8], [-66.9, -174.9], [-69.6, -188.0], [-61.7, -197.7], [-53.6, -206.5], [-40.2, -206.5], [-32.1, -197.7]], [[-16.7, -198.4], [-25.3, -193.7], [-37.1, -193.8], [-42.1, -203.5], [-43.1, -213.2], [-38.7, -223.3], [-26.7, -223.5], [-17.8, -220.0], [-6.3, -215.5], [-6.0, -203.9]], [[-0.6, -190.6], [-8.1, -197.3], [-16.4, -204.8], [-14.6, -216.2], [-2.3, -218.6], [7.0, -219.9], [19.4, -218.7], [22.3, -207.7], [17.3, -198.8], [10.9, -190.5]], [[-1.9, -172.6], [-2.8, -186.0], [8.4, -193.6], [17.9, -200.3], [31.4, -200.1], [38.0, -189.5], [41.6, -178.5], [37.1, -166.2], [22.8, -165.7], [12.1, -168.4]], [[-2.2, -160.2], [3.7, -169.2], [15.3, -168.9], [23.3, -163.2], [33.0, -156.6], [31.7, -145.1], [19.7, -141.8], [10.5, -139.3], [-1.7, -140.1], [-5.1, -150.7]], [[-23.3, -155.0], [-14.0, -153.9], [-1.6, -151.2], [-0.4, -139.7], [-8.7, -132.3], [-16.3, -125.6], [-27.7, -125.9], [-34.0, -134.3], [-39.0, -143.3], [-35.7, -154.1]], [[-29.2, -175.1], [-24.4, -163.2], [-25.5, -151.9], [-31.7, -140.7], [-45.5, -141.1], [-55.4, -146.4], [-67.9, -153.0], [-66.9, -166.5], [-53.5, -171.5], [-43.2, -175.8]], [[10.1, -167.6], [-3.2, -162.8], [-13.4, -160.9], [-27.0, -160.4], [-32.5, -171.7], [-28.8, -182.4], [-23.1, -192.5], [-10.3, -193.9], [-1.1, -187.3], [9.2, -180.4]]], "aff": [[236, -252], [212, -240], [160, -212], [100, -196], [52, -190], [18, -188]], "eff": [[18, -166], [20.0, -165.9], [22.5, -165.8], [25.5, -165.7], [28.8, -165.6], [32.4, -165.5], [36.2, -165.4], [40.2, -165.2], [44.3, -165.0], [48.4, -164.8], [52.4, -164.6], [56.3, -164.3], [60.0, -164.0], [63.6, -163.7], [67.3, -163.4], [71.0, -163.1], [74.8, -162.7], [78.6, -162.4], [82.4, -162.0], [86.1, -161.6], [89.9, -161.0], [93.5, -160.4], [97.1, -159.7], [100.6, -158.9], [104.0, -158.0], [107.3, -157.0], [110.7, -155.8], [114.0, -154.6], [117.3, -153.3], [120.6, -152.0], [123.8, -150.5], [126.8, -149.0], [129.8, -147.3], [132.6, -145.6], [135.2, -143.8], [137.7, -142.0], [140.0, -140.0], [142.1, -137.9], [144.1, -135.7], [145.9, -133.4], [147.6, -131.0], [149.2, -128.6], [150.6, -126.0], [151.9, -123.4], [153.0, -120.7], [154.0, -118.1], [154.8, -115.4], [155.5, -112.7], [156.0, -110.0], [156.3, -107.3], [156.6, -104.4], [156.6, -101.5], [156.5, -98.6], [156.3, -95.6], [155.9, -92.6], [155.3, -89.7], [154.6, -86.7], [153.7, -83.9], [152.6, -81.1], [151.4, -78.5], [150.0, -76.0], [148.4, -73.6], [146.6, -71.3], [144.7, -69.0], [142.5, -66.7], [140.2, -64.6], [137.8, -62.5], [135.1, -60.5], [132.4, -58.6], [129.5, -56.8], [126.4, -55.1], [123.3, -53.5], [120.0, -52.0], [116.6, -50.7], [112.9, -49.4], [109.1, -48.3], [105.2, -47.3], [101.1, -46.4], [96.9, -45.6], [92.6, -44.9], [88.1, -44.2], [83.7, -43.6], [79.1, -43.0], [74.6, -42.5], [70.0, -42.0]], "cap": [[70.0, -42.0], [65.4, -41.5], [60.6, -41.1], [55.7, -40.8], [50.7, -40.4], [45.7, -40.2], [40.6, -40.0], [35.5, -39.9], [30.4, -39.8], [25.2, -39.8], [20.1, -39.8], [15.0, -39.9], [10.0, -40.0], [5.0, -40.2], [0.0, -40.5], [-5.0, -40.9], [-10.0, -41.3], [-15.0, -41.8], [-20.0, -42.4], [-25.0, -43.0], [-30.0, -43.6], [-35.0, -44.2], [-40.0, -44.8], [-45.0, -45.4], [-50.0, -46.0], [-55.0, -46.7], [-60.1, -47.5], [-65.2, -48.4], [-70.4, -49.4], [-75.5, -50.4], [-80.6, -51.4], [-85.7, -52.3], [-90.7, -53.0], [-95.7, -53.6], [-100.6, -54.0], [-105.4, -54.2], [-110.0, -54.0], [-114.6, -53.6], [-119.3, -53.1], [-124.0, -52.4], [-128.6, -51.6], [-133.2, -50.7], [-137.6, -49.5], [-141.9, -48.2], [-146.1, -46.6], [-150.0, -44.8], [-153.6, -42.8], [-157.0, -40.5], [-160.0, -38.0], [-162.7, -35.2], [-165.1, -32.1], [-167.2, -28.8], [-169.1, -25.2], [-170.8, -21.4], [-172.2, -17.4], [-173.5, -13.2], [-174.7, -8.8], [-175.7, -4.3], [-176.5, 0.4], [-177.3, 5.1], [-178.0, 10.0], [-178.5, 15.1], [-178.8, 20.4], [-178.8, 26.0], [-178.7, 31.7], [-178.4, 37.6], [-178.0, 43.6], [-177.6, 49.7], [-177.1, 55.9], [-176.7, 62.0], [-176.3, 68.1], [-176.1, 74.1], [-176.0, 80.0], [-176.1, 85.8], [-176.2, 91.7], [-176.4, 97.5], [-176.7, 103.3], [-177.0, 109.2], [-177.2, 115.0], [-177.5, 120.8], [-177.8, 126.7], [-178.0, 132.5], [-178.1, 138.3], [-178.1, 144.2], [-178.0, 150.0], [-177.8, 155.9], [-177.7, 161.9], [-177.5, 168.1], [-177.3, 174.2], [-177.1, 180.4], [-176.8, 186.5], [-176.3, 192.5], [-175.8, 198.4], [-175.1, 204.2], [-174.2, 209.7], [-173.2, 215.0], [-172.0, 220.0], [-170.7, 224.8], [-169.3, 229.4], [-167.8, 233.9], [-166.3, 238.2], [-164.6, 242.4], [-162.8, 246.4], [-160.7, 250.2], [-158.4, 253.8], [-155.8, 257.2], [-152.9, 260.3], [-149.6, 263.3], [-146.0, 266.0], [-141.9, 268.4], [-137.5, 270.5], [-132.6, 272.4], [-127.5, 274.0], [-122.0, 275.4], [-116.4, 276.6], [-110.5, 277.7], [-104.5, 278.7], [-98.4, 279.5], [-92.3, 280.4], [-86.1, 281.2], [-80.0, 282.0], [-73.8, 282.8], [-67.5, 283.5], [-61.0, 284.0], [-54.4, 284.5], [-47.7, 284.9], [-40.9, 285.2], [-34.0, 285.5], [-27.2, 285.7], [-20.3, 285.8], [-13.5, 285.9], [-6.7, 286.0], [0.0, 286.0], [6.7, 286.0], [13.4, 285.8], [20.2, 285.6], [27.0, 285.3], [33.8, 285.0], [40.6, 284.6], [47.4, 284.2], [54.1, 283.8], [60.7, 283.3], [67.2, 282.9], [73.7, 282.4], [80.0, 282.0], [86.2, 281.6], [92.3, 281.1], [98.3, 280.6], [104.2, 280.1], [110.1, 279.5], [115.9, 279.0], [121.6, 278.5], [127.3, 277.9], [133.0, 277.4], [138.7, 276.9], [144.3, 276.4], [150.0, 276.0], [155.9, 275.6], [162.0, 275.2], [168.3, 274.8], [174.7, 274.4], [181.1, 274.0], [187.4, 273.6], [193.4, 273.3], [199.0, 273.0], [204.2, 272.7], [208.9, 272.4], [212.8, 272.2], [216.0, 272.0]], "right": [[15.0, -39.9], [14.5, -37.5], [13.8, -34.7], [12.9, -31.4], [11.9, -27.7], [10.9, -23.6], [9.8, -19.3], [8.7, -14.7], [7.6, -10.0], [6.5, -5.0], [5.6, -0.1], [4.7, 5.0], [4.0, 10.0], [3.4, 15.1], [2.8, 20.5], [2.3, 26.1], [1.8, 31.8], [1.4, 37.7], [1.1, 43.7], [0.7, 49.8], [0.5, 55.9], [0.3, 62.0], [0.1, 68.1], [0.0, 74.1], [0.0, 80.0], [0.0, 85.8], [0.1, 91.7], [0.3, 97.5], [0.5, 103.3], [0.8, 109.2], [1.1, 115.0], [1.5, 120.8], [1.9, 126.7], [2.4, 132.5], [2.9, 138.3], [3.4, 144.2], [4.0, 150.0], [4.6, 155.9], [5.1, 161.7], [5.7, 167.6], [6.3, 173.5], [6.9, 179.4], [7.6, 185.3], [8.4, 191.2], [9.2, 197.1], [10.2, 202.9], [11.3, 208.6], [12.6, 214.4], [14.0, 220.0], [15.7, 225.8], [17.8, 231.8], [20.1, 238.0], [22.6, 244.3], [25.3, 250.6], [27.9, 256.7], [30.6, 262.6], [33.1, 268.1], [35.5, 273.1], [37.5, 277.7], [39.3, 281.5], [40.6, 284.6]], "rungs": [[[-178.4, 37.6], [-88.5, 43.7], [1.4, 37.7]], [[-177.0, 109.2], [-88.1, 115.2], [0.8, 109.2]], [[-177.1, 180.4], [-85.1, 185.9], [6.9, 179.4]]], "glomPath": [[18, -190], [-10, -204], [-40, -196], [-48, -170], [-30, -150], [0, -152], [18, -164]]};
var NEPH = (function () {
  var N = {
    G: NEPH_GEO.G, glom: NEPH_GEO.glom, aff: NEPH_GEO.aff, eff: NEPH_GEO.eff, cap: NEPH_GEO.cap, right: NEPH_GEO.right, rungs: NEPH_GEO.rungs,
    poleTop: -0.3, poleBot: 0.25,   // 血管极开口的上下边（弧度，从肾小囊中心向右为 0）
    split: 120,                     // 毛细血管两段颜色的分界
    artery: [[236, -340], [236, -222]],
    vein: [[236, 340], [236, 160]],
    // 肾小管：从肾小囊下方接出，先盘曲，再下行、折返上行，通到集合管
    tubule: [[-62, -126], [-74, -108], [-86, -88], [-62, -64], [-92, -34], [-68, -8], [-60, 40], [-58, 150], [-62, 228], [-90, 258], [-118, 228], [-120, 130], [-124, 40], [-150, 6], [-200, -6], [-250, -6]],
    duct: [[-250, -60], [-250, 300]],
  };
  // 颗粒走的路。过滤：从肾小球跳进肾小囊腔；重吸收：从肾小管跳到旁边的毛细血管
  N.routes = function () {
    var smp = function (pts) { return bioSample(pts, false, 6); };
    var art = smp([[236, -340], [236, -252]]).concat(smp(N.aff).slice(1));
    var glomL = smp(NEPH_GEO.glomPath), capL = N.cap, veinL = smp([[216, 272], [236, 282], [236, 340]]);
    var tub = smp(N.tubule), ductL = smp([[-250, -6], [-250, 330]]);
    var after = function (line, at) { var best = 0, bd = Infinity; line.forEach(function (q, i) { var d = Math.hypot(q[0] - at[0], q[1] - at[1]); if (d < bd) { bd = d; best = i; } }); return best; };
    var filt = art.concat(glomL.slice(1, 4), [[-52, -218], [-70, -150]], tub.slice(after(tub, [-62, -126])));
    // 从肾小管 tubAt 处跳到毛细血管：capAt 在主干上就沿主干走到肾静脉；在右纵干上就沿右纵干走到底，再沿主干走
    var back = function (tubAt, capAt, onRight) {
      var i = after(filt, tubAt), head = filt.slice(0, i + 1);
      if (!onRight) return bioMeasure(head.concat(capL.slice(after(capL, capAt)), veinL));
      var R = N.right;
      return bioMeasure(head.concat(R.slice(after(R, capAt)), capL.slice(after(capL, R[R.length - 1]) + 1), veinL));
    };
    var blood = art.concat(glomL.slice(1), N.eff.slice(1), capL.slice(1), veinL.slice(1));
    var bl = bioMeasure(blood);
    return {
      blood: bl, bloodChange: [bl.cum[after(blood, N.cap[0])] / bl.len, bl.cum[after(blood, N.cap[N.cap.length - 1])] / bl.len],
      glucose: back([-92, -34], [-110, -54]),
      waterBack: back([-58, 150], [0, 150], true),
      saltBack: back([-120, 130], [-178, 130]),
      urine: bioMeasure(filt.slice(0, after(filt, [-250, -6]) + 1).concat(ductL.slice(1))),
    };
  };
  return N;
})();

// —— 人体图公用 ——

// 管道：沿中线 pts 先描 w + 6 的墨线，再压 w 宽的填色。blood 'a' 动脉血红、'v' 静脉血蓝紫，或直接给样式类。
// cap 为真时末端画断口暗面（血管短截）。返回中线的 d。
function humTube(parent, pts, w, blood, cap) {
  var d = pts.length > 2 ? bioCurve(pts, false) : bioPoly(pts);
  var cls = blood === 'a' ? 'bd-hum-artery' : blood === 'v' ? 'bd-hum-vein' : blood;
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + (w + 6) + 'px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + w + 'px; stroke-linecap: butt' }, cls);
  if (cap) {
    var e = pts[pts.length - 1], q = pts[pts.length - 2], ang = Math.atan2(e[1] - q[1], e[0] - q[0]) * 180 / Math.PI;
    svgEl(parent, 'ellipse', { cx: e[0], cy: e[1], rx: Math.max(3, w * 0.16), ry: w / 2, transform: 'rotate(' + bioR(ang) + ' ' + e[0] + ' ' + e[1] + ')' }, blood === 'a' ? 'bd-bio-lumen-a' : 'bd-bio-lumen-v');
  }
  return d;
}

// 白色流向箭头：沿折线 pts，箭杆、箭头和圆尾合成一条只用直线段闭合的轮廓，白色填充、墨线描边
function humArrow(parent, pts) {
  var smp = pts.length > 2 ? bioSample(pts, false, 12) : bioSample([pts[0], [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2], pts[1]], false, 6);
  var line = bioMeasure(smp), hw = 6, cut = line.len - 14, e = smp[smp.length - 1], q = smp[smp.length - 2];
  var ang = Math.atan2(e[1] - q[1], e[0] - q[0]), c = Math.cos(ang), s = Math.sin(ang), base = [e[0] - c * 14, e[1] - s * 14];
  var mid = [];
  for (var i = 0; i < smp.length && line.cum[i] < cut; i++) mid.push(smp[i]);
  mid.push(base);
  var nrm = function (i) {
    var a = mid[Math.max(0, i - 1)], b = mid[Math.min(mid.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l];
  };
  var L = [], R = [];
  mid.forEach(function (p, i) { var n = i === mid.length - 1 ? [-s, c] : nrm(i); L.push([p[0] + n[0] * hw, p[1] + n[1] * hw]); R.push([p[0] - n[0] * hw, p[1] - n[1] * hw]); });
  var n0 = nrm(0), a0 = Math.atan2(n0[1], n0[0]), tail = [];
  for (var k = 1; k < 8; k++) { var t = a0 + Math.PI * k / 8; tail.push([mid[0][0] + Math.cos(t) * hw, mid[0][1] + Math.sin(t) * hw]); }
  var head = [[base[0] - s * 15, base[1] + c * 15], [e[0] + c * 10, e[1] + s * 10], [base[0] + s * 15, base[1] - c * 15]];
  var poly = L.concat(head, R.reverse(), tail.reverse());
  svgEl(parent, 'path', { d: bioPoly(poly) + ' Z', style: 'stroke-width: 3px' }, 'bd-hum-arrow-head');
}

function humInside(poly, x, y) {
  for (var i = 0, j = poly.length - 1, c = false; i < poly.length; j = i++) {
    if ((poly[i][1] > y) !== (poly[j][1] > y) && x < (poly[j][0] - poly[i][0]) * (y - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]) c = !c;
  }
  return c;
}
function humEdgeDist(poly, x, y) {
  var m = Infinity;
  poly.forEach(function (q) { m = Math.min(m, Math.hypot(q[0] - x, q[1] - y)); });
  return m;
}

// 红细胞沿路走：line 是 bioMeasure 的结果，t 每增加 1 走完一遍。两面凹的圆盘，change = [u0, u1] 这一段里颜色由 from 渐变成另一种。
// opts = { count, change, from（'a' 起点是动脉血 / 'v' 静脉血）, r（半径，默认 9） }。两端淡入淡出。
function humCells(parent, line, t, opts) {
  var n = opts.count || 6, r = opts.r || 9, ch = opts.change || [2, 2];
  for (var i = 0; i < n && line.len > 0; i++) {
    var u = (((i / n + t) % 1) + 1) % 1, q = bioAt(line, u), a = Math.max(0, Math.min(1, u / 0.06, (1 - u) / 0.06));
    var k = Math.max(0, Math.min(1, (u - ch[0]) / (ch[1] - ch[0] || 1)));
    var red = opts.from === 'a' ? 1 - k : k;
    var c = svgEl(parent, 'g', { opacity: bioR(a), transform: 'translate(' + bioR(q.p[0]) + ',' + bioR(q.p[1]) + ') rotate(' + bioR(q.angle * 180 / Math.PI) + ')' });
    svgEl(c, 'ellipse', { rx: r * 1.3, ry: r * 0.85 }, 'bd-bio-rbc-v');
    svgEl(c, 'ellipse', { rx: r * 1.3, ry: r * 0.85, 'fill-opacity': bioR(red) }, 'bd-bio-rbc-a');
    svgEl(c, 'ellipse', { rx: r * 0.55, ry: r * 0.32 }, 'bd-bio-rbc-dip');
  }
}

// 两层的管子（肾小管、集合管）：墨线 + 管壁 + 中间一道管腔（原尿、尿液），w 外径，lumen 管腔宽
function humTube2(parent, pts, w, lumen) {
  var d = pts.length > 2 ? bioCurve(pts, false) : bioPoly(pts);
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + (w + 6) + 'px' }, 'bd-bio-tube-ink');
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + w + 'px' }, 'bd-hum-tubule');
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + lumen + 'px' }, 'bd-hum-lumen');
}

// ======== 神经、感官、运动（原 bio-neuro.js 合并）========

/* 器材 · 生物（神经、感官、运动）：eyeball（眼球），ear（耳），neuron（神经元），reflexArc（反射弧·膝跳反射），joint（关节），arm（屈肘与伸肘）。
 * 依赖 biology.js 的 bioFinish、bioFlow、bioZoom 和小工具，接口同 cell、heart：共用 opts（scale、highlight、hidden、labels），返回 { parts, box, ... }。 */

// 关节示意图：人教版八上。纵切面，关节头在上，关节窝在下。(x, y) 是关节腔正中，scale 1 时约 370 宽、660 高（上下是骨的截断处）。
// 结构：关节头、关节窝、关节软骨、关节囊、关节腔。opts 只有共用 opts。
// labels 为 true 时按教材名称全在右侧，自上而下关节头、关节囊、关节腔、关节软骨、关节窝；「关节软骨」一个名称引两条线，分指关节头和关节窝表面的软骨。
function joint(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, 'joint', x, y, { scale: s }), A = look.anchors;
  var out = bioFinish(root, A, bioWith(opts, { labels: opts.labels === true ? 'right' : opts.labels }), [x - 186 * s, y - 330 * s, x + 186 * s, y + 330 * s]);
  var c = out.parts['关节软骨'];
  if (c && c.label) bioFork(c.label, c.anchor, A[c.anchor === A['关节软骨.左'] ? '关节软骨.左另' : '关节软骨.另']);
  return out;
}

// 眼球的基本结构：人教版七下图 4-47。水平切面，角膜朝左，视神经在右。(x, y) 是眼球中心，scale 1 时约 610 宽（角膜到视神经断端）、460 高。
// opts = { near（0 看远 … 1 看近：睫状体收缩、悬韧带放松，晶状体变厚、曲度变大）,
//          rays（true 时画光线：看远时平行光，看近时从左边近处一点射来，都经角膜、瞳孔、晶状体折射后落在视网膜上）, 以及共用 opts }。
// 结构：角膜、虹膜、瞳孔、晶状体、睫状体、玻璃体、视网膜、脉络膜、巩膜、视神经。名称默认眼球前部的放左侧，眼球壁和视神经放右侧。
// 有光线时「晶状体」的名称放右侧，引线从光线束上方穿过玻璃体。
// 另返回 focus（光线会聚在视网膜上的点）、lens（晶状体中心），都是画布坐标。
function eyeball(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, n = Math.max(0, Math.min(1, +opts.near || 0));
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'eyeball', 0, 0), A = {}, k;
  for (k in look.anchors) A[k] = look.anchors[k];
  // 晶状体：双凸，后面比前面凸，紧贴虹膜后面；高约眼球外径的 0.28。看近时变厚。平涂，左上一处高光
  var L = { x: -158, f: 20 + 9 * n, b: 30 + 10 * n, h: 64 - 5 * n };
  var lg = svgEl(g, 'g', { 'data-part': '晶状体' });
  svgEl(lg, 'path', { d: 'M ' + L.x + ' ' + (-L.h) + ' A ' + L.f + ' ' + L.h + ' 0 0 0 ' + L.x + ' ' + L.h + ' A ' + L.b + ' ' + L.h + ' 0 0 0 ' + L.x + ' ' + (-L.h) + ' Z' }, 'bd-rb-lens');
  shine(lg, 'M ' + bioPt(eyeLens(L, -1, -0.62, 7)) + ' Q ' + bioPt(eyeLens(L, -1, -0.3, 6)) + ' ' + bioPt(eyeLens(L, -1, 0, 6)), 5);
  // 悬韧带：从睫状体尖端连到晶状体边缘，看远时拉紧
  var zg = svgEl(g, 'g', {}), zd = '';
  [-1, 1].forEach(function (sy) {
    [[-174, 86, -8], [-168, 90, 0], [-162, 96, 8]].forEach(function (z) { zd += 'M ' + z[0] + ' ' + sy * z[1] + ' L ' + bioPt(eyeLens(L, z[2] < 0 ? -1 : 1, sy * (1 - Math.abs(z[2]) / 50), 0)) + ' '; });
  });
  svgEl(zg, 'path', { d: zd }, 'bd-rb-zonule');
  A['晶状体'] = [L.x + 4, 26];
  // 光线：三条，每条都在角膜、晶状体前表面、晶状体后表面按折射定律偏折，会聚到视网膜中央（眼球轴上 x = 195，视神经出口在它下方）。
  // 晶状体的折射率按当前形状求出，使上下两条光线正好会聚在这一点
  var F = [195, 0], box = [-256, -232, 354, 232];
  if (opts.rays) {
    var rg = svgEl(g, 'g', {}), near = n > 0.5, src = near ? [-560, 0] : null;
    var rays = [-26, 0, 26].map(function (h) {
      var o = near ? src : [-430, h], c = [-97.1 - Math.sqrt(154.9 * 154.9 - h * h), h];
      return { o: o, c: c };
    });
    var nl = eyeIndex(L, rays[2].o, rays[2].c, F[0]);
    rays.forEach(function (r) {
      var pts = eyeTrace(L, r.o, r.c, nl);
      svgEl(rg, 'path', { d: 'M ' + pts.map(bioPt).join(' L ') }, 'bd-main bd-observe');
      var m = [r.o[0] + (r.c[0] - r.o[0]) * 0.62, r.o[1] + (r.c[1] - r.o[1]) * 0.62], a = Math.atan2(r.c[1] - r.o[1], r.c[0] - r.o[0]);
      var w = function (dl, dw) { return [m[0] + Math.cos(a) * dl - Math.sin(a) * dw, m[1] + Math.sin(a) * dl + Math.cos(a) * dw]; };
      svgEl(rg, 'path', { d: 'M ' + bioPt(w(-14, -10)) + ' L ' + bioPt(m) + ' L ' + bioPt(w(-14, 10)) }, 'bd-main bd-observe');
    });
    box[0] = near ? -564 : -434;
    // 有光线时晶状体的名称放右侧，引线从晶状体上部、光线束上方穿过玻璃体，不贴着光线
    A['晶状体'] = A['晶状体.右'] = [L.x + 12, -46];
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var lo = opts.rays && opts.labels ? bioWith(opts, { labels: opts.labels === 'left' || opts.labels === 'right' ? true : opts.labels, sides: eyeSides(opts.labels) }) : opts;
  var out = bioFinish(root, anchors, lo, [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s], x - 100 * s);
  out.focus = P(F);
  out.lens = P([L.x, 0]);
  return out;
}

// 有光线时各名称放哪侧：晶状体固定在右侧，其余按 labels（'left' / 'right' 全放一侧，否则眼球前部在左、眼球壁和视神经在右）
function eyeSides(labels) {
  var out = {}, front = ['角膜', '虹膜', '瞳孔', '睫状体'], back = ['玻璃体', '视网膜', '脉络膜', '巩膜', '视神经'];
  front.forEach(function (k) { out[k] = labels === 'right' ? 'right' : 'left'; });
  back.forEach(function (k) { out[k] = labels === 'left' ? 'left' : 'right'; });
  out['晶状体'] = 'right';
  return out;
}

// 光线追迹（眼球的局部坐标）：从 o 射向角膜上的点 c，依次在角膜（空气 → 房水，折射率 1 → EYE_N）、
// 晶状体前表面（EYE_N → nl）、后表面（nl → EYE_N）折射，最后停在视网膜（半径 195 的圆）上。返回折线的点。
// EYE_N 取得比真实的房水小，让角膜只折一点、主要在晶状体处会聚，和教材示意图一样。
var EYE_N = 1.12;
function eyeTrace(L, o, c, nl) {
  var norm = function (v) { var l = Math.hypot(v[0], v[1]); return [v[0] / l, v[1] / l]; };
  var bend = function (d, nv, r) {   // nv：表面法线（任意朝向），r = n1 / n2
    nv = norm(nv);
    if (nv[0] * d[0] + nv[1] * d[1] > 0) nv = [-nv[0], -nv[1]];
    var ci = -(nv[0] * d[0] + nv[1] * d[1]), k = 1 - r * r * (1 - ci * ci);
    var t = r * ci - Math.sqrt(Math.max(0, k));
    return norm([r * d[0] + t * nv[0], r * d[1] + t * nv[1]]);
  };
  // 射线和椭圆 ((x - L.x) / rx)² + (y / ry)² = 1 的交点（side −1 取左半，1 取右半）
  var hit = function (p, d, rx, ry, side) {
    var px = p[0] - L.x, A2 = d[0] * d[0] / (rx * rx) + d[1] * d[1] / (ry * ry), B = 2 * (px * d[0] / (rx * rx) + p[1] * d[1] / (ry * ry)), C = px * px / (rx * rx) + p[1] * p[1] / (ry * ry) - 1;
    var D = Math.sqrt(Math.max(0, B * B - 4 * A2 * C)), ts = [(-B - D) / (2 * A2), (-B + D) / (2 * A2)].filter(function (t) { return t > 1e-6 && (p[0] + t * d[0] - L.x) * side >= 0; });
    var t = Math.min.apply(null, ts);
    return [p[0] + t * d[0], p[1] + t * d[1]];
  };
  var d = norm([c[0] - o[0], c[1] - o[1]]);
  d = bend(d, [c[0] + 97.1, c[1]], 1 / EYE_N);
  var p1 = hit(c, d, L.f, L.h, -1);
  d = bend(d, [(p1[0] - L.x) / (L.f * L.f), p1[1] / (L.h * L.h)], EYE_N / nl);
  var p2 = hit(p1, d, L.b, L.h, 1);
  d = bend(d, [(p2[0] - L.x) / (L.b * L.b), p2[1] / (L.h * L.h)], nl / EYE_N);
  var B2 = 2 * (p2[0] * d[0] + p2[1] * d[1]), C2 = p2[0] * p2[0] + p2[1] * p2[1] - 195 * 195, t2 = (-B2 + Math.sqrt(B2 * B2 - 4 * C2)) / 2;
  return [o, c, p1, p2, [p2[0] + t2 * d[0], p2[1] + t2 * d[1]]];
}
// 晶状体的折射率：二分查找，使从 o 射向角膜 c 点的光线折射后过轴上的 fx
function eyeIndex(L, o, c, fx) {
  var lo = EYE_N + 0.01, hi = 4;
  for (var i = 0; i < 40; i++) {
    var m = (lo + hi) / 2, q = eyeTrace(L, o, c, m), a = q[3], b = q[4];
    var cross = a[0] + (b[0] - a[0]) * a[1] / (a[1] - b[1]);
    if (cross > fx) lo = m; else hi = m;
  }
  return (lo + hi) / 2;
}

// 晶状体表面上的点：side −1 前表面、1 后表面；u 是高度比例（−1 上缘 … 1 下缘），inset 往里收的距离
function eyeLens(L, side, u, inset) {
  var rx = (side < 0 ? L.f : L.b) - (inset || 0), c = Math.sqrt(Math.max(0, 1 - u * u));
  return [L.x + side * rx * c, u * (L.h - (inset || 0))];
}

// 神经元模式图：苏教版七下图 12-7（人教版七下图 4-55）。细胞体在左，轴突向右伸出、末段略向下，再分成神经末梢。(x, y) 是细胞体中心，scale 1 时约 1200 宽、510 高（树突末端到神经末梢）。
// opts = { clip（半径，画布单位：图形裁成以 (cx, cy) 为心的圆，放进 bioZoom 的放大圈；cx、cy 默认 (x, y)）, cx, cy, 以及共用 opts }。
// 结构：细胞体、细胞核、树突、轴突、髓鞘（轴突外一节节的鞘）、神经末梢。labels 为 true 时细胞体、细胞核、树突在左侧，轴突、神经末梢在右侧，引线都不压在结构上。
// 教材图上不标「髓鞘」，labels 为 true / 'left' / 'right' 时不写这个名称；要讲时用名称数组点名（如 ['轴突', '髓鞘']）。
// 另返回 impulse（画布坐标的折线：一根树突末端 → 细胞体 → 轴突 → 一支神经末梢），给 bioFlow 跑神经冲动（cls 用 'bd-bio-impulse'）。
function neuron(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio'), host = root;
  if (opts.clip) {
    var id = bioUid('bd-bio-clip');
    svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: opts.cx == null ? x : opts.cx, cy: opts.cy == null ? y : opts.cy, r: opts.clip });
    host = svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
  }
  var look = art(host, 'neuron', x, y, { scale: s }), o = opts;
  if (opts.labels && !Array.isArray(opts.labels)) {
    var names = ['细胞体', '细胞核', '树突', '轴突', '神经末梢'], one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, sides = {};
    if (one) names.forEach(function (n) { sides[n] = one; });
    o = bioWith(opts, { labels: names, sides: one ? sides : undefined });
  }
  var out = bioFinish(root, look.anchors, o, [x - 258 * s, y - 270 * s, x + 974 * s, y + 262 * s], x + 70 * s);
  out.impulse = NEURON_IMPULSE.map(function (p) { return [x + p[0] * s, y + p[1] * s]; });
  return out;
}
var NEURON_IMPULSE = [[-184.4, -179.2], [-182.3, -136.0], [-165.2, -100.8], [-120.0, -63.7], [-48.5, -28.0], [0, 0], [60, 0], [93.2, 0.2], [115.4, 1.1], [145.2, 2.4], [180.0, 4.0], [220.7, 5.9], [267.2, 8.2], [314.7, 10.9], [360.2, 14.3], [405.6, 18.2], [450.6, 22.7], [494.5, 27.7], [537.7, 33.4], [579.8, 39.5], [620.0, 46.0], [658.7, 52.8], [695.7, 60.1], [729.6, 67.5], [759.6, 75.0], [786.2, 82.5], [809.2, 90.4], [827.5, 98.9], [840.6, 108.2], [850.0, 117.9], [858.0, 128.0], [865.3, 139.6], [871.0, 152.0], [875.0, 161.8], [921.6, 170.4], [962.5, 195.5]];

// 耳的基本结构：人教版七下图 4-52。冠状剖面，外耳在读者右侧。(x, y) 是鼓膜中心，scale 1 时约 980 宽、560 高。
// 结构：耳郭、外耳道、鼓膜、鼓室、听小骨、咽鼓管、半规管、前庭、耳蜗、听觉神经（名称按教材）。opts 只有共用 opts。
// labels 为 true 时按教材版式：耳郭在右侧；外耳道、鼓膜、鼓室、听小骨在图下方，引线竖直向下；内耳各部分和咽鼓管在左侧。
// 下方这几个名称横着引出会穿过别的结构，labels 为 'left' / 'right' 时也放在下方。
// 另返回 sound（画布坐标的折线：声波从外界经耳郭、外耳道到鼓膜，经听小骨、前庭进耳蜗，沿螺旋到中央，再沿听觉神经通往脑），给 bioFlow。
function ear(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, 'ear', x, y, { scale: s }), lo = opts;
  if (opts.labels) {
    var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, sides = {};
    ['半规管', '前庭', '耳蜗', '听觉神经', '咽鼓管'].forEach(function (n) { sides[n] = one || 'left'; });
    sides['耳郭'] = one || 'right';
    ['外耳道', '鼓膜', '鼓室', '听小骨'].forEach(function (n) { sides[n] = 'bottom'; });
    lo = bioWith(opts, { labels: Array.isArray(opts.labels) ? opts.labels : true, sides: sides });
  }
  var out = bioFinish(root, look.anchors, lo, [x - 470 * s, y - 296 * s, x + 510 * s, y + 252 * s], x - 10 * s);
  out.sound = EAR_SOUND.map(function (p) { return [x + p[0] * s, y + p[1] * s]; });
  return out;
}
var EAR_SOUND = [[540, -6], [420, -4], [330, -2], [250, -3], [160, -4], [80, -2], [10, 0], [-6, -8], [-14, -40], [-24, -72], [-44, -82], [-62, -70], [-62, -44], [-62, -32], [-80, -32], [-98, -32], [-126, -30], [-140, -10], [-173.7, 13.7], [-163.8, 35.9], [-168.7, 59.0], [-185.6, 74.2], [-207.4, 76.4], [-225.7, 65.7], [-233.8, 47.0], [-229.5, 28.0], [-215.4, 15.6], [-197.6, 14.0], [-182.9, 22.9], [-176.6, 38.0], [-180.3, 53.1], [-191.5, 62.6], [-205.4, 63.5], [-216.5, 56.5], [-221.0, 45.0], [-217.9, 33.9], [-209.5, 27.2], [-199.6, 26.9], [-192.1, 32.1], [-189.5, 40.0], [-191.8, 47.2], [-197.4, 51.0], [-203.4, 50.7], [-207.3, 47.3], [-207.3, 47.3], [-202, 42], [-214, 56], [-221.7, 60.6], [-233.4, 67.4], [-250.0, 76.0], [-272.7, 86.9], [-300.2, 99.6], [-330.0, 112.0], [-365.6, 124.7], [-403.3, 137.3], [-430.0, 146.0]];

// 反射弧（膝跳反射）：苏教版七下图 12-11，人教版七下「反射弧」。(x, y) 是脊髓横切面的中央管，scale 1 时约 920 宽、1110 高（脊髓到脚）。
// 左上是脊髓横切面（背侧朝上），右下是坐着的腿，大腿前面剖开露出股四头肌。
// 结构：感受器（膝盖下面韧带里的神经末梢）、传入神经（带脊神经节）、神经中枢（灰质里的中间神经元）、传出神经、效应器（股四头肌和传出神经的末梢）、灰质、白质。
// opts 只有共用 opts；labels 还可以是名称数组，只标这几个（只讲五部分时传 ['感受器', '传入神经', '神经中枢', '传出神经', '效应器']）。
// 另返回画布坐标的折线 arc（感受器 → 传入神经 → 神经中枢 → 传出神经 → 效应器，给 bioFlow 跑神经冲动）和分段 afferent、center、efferent；
// spot 是传入神经上一点，给 bioZoom 放大成神经元。
function reflexArc(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var look = art(root, 'reflex', x, y, { scale: s });
  var out = bioFinish(root, look.anchors, bioWith(opts, { sides: { 传出神经: 'left', 效应器: 'left' } }), [x - 206 * s, y - 160 * s, x + 718 * s, y + 952 * s], x + 160 * s);
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  ['afferent', 'center', 'efferent'].forEach(function (k) { out[k] = REFLEX_PATHS[k].map(P); });
  out.arc = out.afferent.concat(out.center.slice(1), out.efferent.slice(1));
  out.spot = P(REFLEX_PATHS.spot);
  return out;
}
var REFLEX_PATHS = {"afferent": [[626, 662], [627.9, 659.9], [630.4, 657.1], [633.5, 653.8], [636.9, 649.8], [640.4, 645.2], [644.0, 640.0], [647.8, 634.3], [652.1, 628.1], [656.6, 621.4], [661.0, 613.9], [664.9, 605.4], [668.0, 596.0], [670.8, 585.5], [673.5, 573.9], [675.8, 561.5], [677.2, 548.3], [677.4, 534.4], [676.0, 520.0], [672.8, 505.0], [668.1, 489.2], [662.2, 472.8], [655.4, 455.7], [647.9, 438.1], [640.0, 420.0], [631.6, 401.5], [622.5, 382.6], [612.8, 363.1], [602.4, 343.0], [591.4, 322.0], [580.0, 300.0], [567.8, 276.4], [554.8, 251.3], [541.2, 225.2], [527.4, 199.2], [513.6, 173.8], [500.0, 150.0], [486.7, 127.5], [473.3, 105.8], [460.0, 84.8], [446.7, 64.4], [433.3, 44.9], [420.0, 26.0], [406.5, 7.7], [392.9, -10.2], [379.2, -27.4], [365.8, -43.6], [352.6, -58.5], [340.0, -72.0], [327.9, -84.0], [316.4, -94.7], [305.1, -104.1], [294.1, -112.4], [283.1, -119.7], [272.0, -126.0], [260.6, -131.1], [249.0, -134.8], [237.4, -137.5], [226.1, -139.4], [215.6, -140.8], [206.0, -142.0], [197.5, -142.7], [190.0, -142.7], [183.1, -142.1], [176.7, -141.3], [170.4, -140.5], [164.0, -140.0], [157.7, -139.7], [151.6, -139.5], [145.6, -139.2], [139.8, -139.0], [133.9, -138.6], [128.0, -138.0], [121.9, -137.3], [115.6, -136.6], [109.2, -135.8], [103.1, -134.7], [97.3, -133.5], [92.0, -132.0], [87.2, -130.4], [82.6, -128.9], [78.4, -127.1], [74.6, -124.9], [71.1, -121.9], [68.0, -118.0], [65.4, -112.8], [63.3, -106.5], [61.6, -99.5], [60.0, -92.1], [58.6, -84.9], [57.0, -78.0], [55.3, -71.5], [53.7, -65.0], [52.1, -58.5], [50.6, -52.1], [49.2, -46.0], [48.0, -40.0], [47.0, -33.9], [46.1, -27.7], [45.4, -21.6], [44.9, -16.1], [44.4, -11.4], [44.0, -8.0]], "center": [[44, -8], [46.3, -4.6], [49.4, 0.1], [53.1, 5.8], [57.3, 11.9], [61.6, 18.1], [66.0, 24.0], [70.9, 30.2], [76.5, 37.0], [82.4, 44.0], [87.9, 50.5], [92.6, 56.0], [96.0, 60.0]], "efferent": [[96, 60], [98.3, 63.6], [101.3, 68.5], [105.0, 74.4], [109.1, 80.6], [113.5, 86.6], [118.0, 92.0], [122.7, 96.5], [127.6, 100.7], [132.9, 104.6], [138.4, 108.7], [144.1, 113.0], [150.0, 118.0], [155.9, 123.2], [161.8, 128.4], [167.9, 134.0], [174.4, 140.2], [181.7, 147.4], [190.0, 156.0], [199.5, 166.1], [210.2, 177.4], [221.6, 189.8], [233.3, 202.8], [244.9, 216.3], [256.0, 230.0], [266.7, 244.0], [277.3, 258.4], [287.9, 273.4], [298.2, 288.7], [308.3, 304.2], [318.0, 320.0], [327.4, 336.1], [336.5, 352.6], [345.4, 369.4], [353.9, 386.3], [362.1, 403.2], [370.0, 420.0], [377.6, 437.3], [385.0, 455.3], [392.1, 473.4], [398.7, 490.7], [404.7, 506.5], [410.0, 520.0], [414.5, 531.3], [418.3, 541.0], [421.5, 549.2], [424.1, 556.1], [426.3, 561.6], [428.0, 566.0]], "spot": [500.0, 150.0]};

// 屈肘和伸肘：人教版八上图 5-33。侧面，上臂竖直、身体前面朝右。(x, y) 是肘关节中心，scale 1 时伸肘约 260 宽、1260 高，屈肘约 760 宽、660 高。
// opts = { bend（0 伸肘：前臂竖直向下 … 1 屈肘：前臂转到前上方；肱二头肌随之变短变粗，肱三头肌变长变细）, 以及共用 opts }。
// 结构：肱二头肌（上臂前面，起于肩胛骨关节盂上方，止于桡骨）、肱三头肌（上臂后面，起于肩胛骨关节盂下方，止于尺骨的鹰嘴尖）、骨、关节（肘关节：肱骨滑车和尺骨之间的关节软骨）。
// 收缩、舒张是讲解的内容：屈肘时肱二头肌收缩、肱三头肌舒张，伸肘时相反，页面按动作方向写在读数或名称里。
// 另返回 elbow（肘关节中心）、hand（手心附近一点），画布坐标。
function arm(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, b = Math.max(0, Math.min(1, +opts.bend || 0)), ang = -125 * b;
  var root = svgEl(parent, 'g', {}, 'bd-bio');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var rot = 'rotate(' + bioR(ang) + ')', c = Math.cos(ang * Math.PI / 180), si = Math.sin(ang * Math.PI / 180);
  var R = function (p) { return [p[0] * c - p[1] * si, p[0] * si + p[1] * c]; };
  // 皮肤：两遍画，肘部轮廓连成一体；再画骨（前臂一组绕肘转）
  var up = art(g, 'arm-skin', 0, 0);
  var fs = art(svgEl(g, 'g', { transform: rot }), 'arm-fore-skin', 0, 0);
  fs.front(); up.front();
  // 骨的前后层次：尺骨在后，肱骨（滑车和关节软骨）在中间，桡骨和手骨在前
  art(svgEl(g, 'g', { transform: rot }), 'arm-ulna', 0, 0);
  var look = art(g, 'arm', 0, 0), A = {}, k;
  art(svgEl(g, 'g', { transform: rot }), 'arm-fore', 0, 0);
  for (k in look.anchors) A[k] = look.anchors[k];
  // 肌肉：起点不动，止点随前臂转；肌腹宽度和长度成反比（体积不变），两端是白色肌腱
  // 上端的肌腱都接到肩胛骨：肱二头肌的腱从关节盂上方绕过肱骨头前面，肱三头肌的腱从关节盂下方下来；肱三头肌止于鹰嘴尖
  var tri = armMuscle(g, '肱三头肌', [-30, -430], R([-24, -32]), [-90, -200], 56, 404, [[-38, -456]]);
  var bic = armMuscle(g, '肱二头肌', [26, -440], R([20, 64]), [90, -200], 46, 504, [[-34, -506], [-8, -516], [16, -500]]);
  A['肱二头肌'] = bic; A['肱三头肌'] = tri;
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  // 外接框：上臂 + 转过去的前臂和手
  var pts = [[-164, -600], [96, 62]].concat([[-60, 0], [60, 0], [-44, 480], [74, 500], [2, 656], [-44, 560]].map(R));
  var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
  var out = bioFinish(root, anchors, opts, [x + Math.min.apply(null, xs) * s, y + Math.min.apply(null, ys) * s, x + Math.max.apply(null, xs) * s, y + Math.max.apply(null, ys) * s], x);
  out.elbow = [x, y];
  out.hand = P(R([10, 520]));
  return out;
}

// 一块骨骼肌：从 o 到 e，中线是经过 ctl 一侧鼓出的二次曲线（伸直时的位置，随长度按比例收）；w0 是长度为 L0 时肌腹的宽。返回肌腹中间的一点（引线用）。
// pre（可选）：o 之前肌腱经过的点（从起点所在的骨开始），这一段画成同宽的肌腱，和肌肉上端的腱连成一条。
function armMuscle(parent, name, o, e, ctl, w0, L0, pre) {
  var L = Math.hypot(e[0] - o[0], e[1] - o[1]), w = w0 * Math.pow(L0 / L, 2);
  var m = [(o[0] + e[0]) / 2, (o[1] + e[1]) / 2], n = [-(e[1] - o[1]) / L, (e[0] - o[0]) / L];
  // 控制点：按伸直时的鼓出方向，偏离中点的距离随肌肉粗细变
  var side = (ctl[0] - m[0]) * n[0] + (ctl[1] - m[1]) * n[1] > 0 ? 1 : -1, bulge = 0.25 * w + 8;
  var q = [m[0] + n[0] * side * bulge, m[1] + n[1] * side * bulge];
  var at = function (t) { var u = 1 - t; return [u * u * o[0] + 2 * u * t * q[0] + t * t * e[0], u * u * o[1] + 2 * u * t * q[1] + t * t * e[1]]; };
  var prof = function (t) { var a = (t - 0.14) / 0.7; return a <= 0 || a >= 1 ? 7 : 7 + (w - 7) * Math.pow(Math.sin(Math.PI * a), 0.8); };
  var left = [], right = [], mid = [], N = 40;
  for (var i = 0; i <= N; i++) {
    var t = i / N, p = at(t), p2 = at(Math.min(1, t + 0.01)), p1 = at(Math.max(0, t - 0.01));
    var dx = p2[0] - p1[0], dy = p2[1] - p1[1], l = Math.hypot(dx, dy) || 1, h = prof(t) / 2;
    left.push([p[0] - dy / l * h, p[1] + dx / l * h]); right.push([p[0] + dy / l * h, p[1] - dx / l * h]);
    mid.push(p);
  }
  // 起点前的肌腱：沿 pre → o 的平滑折线取点，宽 7，接在肌腱前面
  var head = 0;
  if (pre && pre.length) {
    var chain = bioSample(pre.concat([o, at(0.06)]), false, 8), extra = chain.slice(0, chain.length - 9), lp = [], rp = [];
    extra.forEach(function (p, j) {
      var a = chain[Math.max(0, j - 1)], b = chain[j + 1], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
      lp.push([p[0] - dy / l * 3.5, p[1] + dx / l * 3.5]); rp.push([p[0] + dy / l * 3.5, p[1] - dx / l * 3.5]);
    });
    left = lp.concat(left); right = rp.concat(right); head = lp.length;
  }
  var M = N;   // 肌肉本身（不含起点前的肌腱）分 M 段，在 left、right 里从 head 开始
  var gm = svgEl(parent, 'g', { 'data-part': name });
  svgEl(gm, 'path', { d: bioPoly(left.concat(right.reverse())) + ' Z' }, 'bd-rb-skm');
  // 肌腱：两端白色
  [[0, 0.16], [0.82, 1]].forEach(function (r) {
    var a = r[0] ? head + Math.round(r[0] * M) : 0, z = head + Math.round(r[1] * M), L2 = left.slice(a, z + 1), R2 = right.slice().reverse().slice(a, z + 1);
    svgEl(gm, 'path', { d: bioPoly(L2.concat(R2.reverse())) + ' Z' }, 'bd-rb-tendon');
  });
  var fib = '';
  [-0.28, 0, 0.28].forEach(function (f) {
    var pts = [];
    for (var j = head + 8; j <= head + 32; j += 2) { var a = left[j], bb = right[right.length - 1 - j]; pts.push([a[0] + (bb[0] - a[0]) * (0.5 + f), a[1] + (bb[1] - a[1]) * (0.5 + f)]); }
    fib += bioPoly(pts) + ' ';
  });
  svgEl(gm, 'path', { d: fib }, 'bd-rb-skm-fiber');
  return mid[M / 2];
}

// ======== 动物、微生物、遗传、生态（原 bio-life.js 合并）========

/* 器材 · 生物（动物、微生物、遗传、生态）：fish（鱼的外形、鳃），bacterium（细菌），virus（病毒），fungus（酵母菌、青霉、蘑菇），chromosome（细胞核 → 染色体 → DNA → 基因），frog、frogCycle（青蛙的发育），bird（鸟的气囊与双重呼吸），ecoOrganism、foodWeb、ecosystem（食物链、食物网、生态系统）。
 * 依赖 biology.js 的 bioFinish、bioFlow、bioCurve 等，结构图接口与 cell、heart 相同（见 biology.js 开头）。 */

// 鱼：人教版八上图 5-19 的鲢与「观察鲫鱼」的鳃，侧面，头朝左。(x, y) 是身体中央，scale 1 时约 700 宽、310 高。
// opts = { gill（true：掀开鳃盖，露出鲜红的鳃丝）, water（0…1 循环的时刻：水从口流入、流过鳃丝、从鳃盖后缘流出；不写不画水流）,
//          clip（裁成圆：半径，以 (x, y) 为心；或 [cx, cy, r]，画布坐标。放进 bioZoom 的放大圈）, 以及共用 opts }。
// 结构：背鳍、胸鳍、腹鳍、臀鳍、尾鳍、侧线、鳃盖；gill 时加鳃丝。名称照教材排在鱼的上方和下方，竖直引线（labels 只用 true 或名称数组）。
// 另返回 spot（鳃的中心，给 bioZoom）、water（水流折线：口前 → 口 → 鳃丝 → 鳃盖后缘外，画布坐标）。
function fish(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1;
  var root = lifeRoot(parent), host = lifeClip(root, opts.clip, x, y);
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'fish', 0, 0), A = {}, k;
  art(g, opts.gill ? 'fish-gill' : 'fish-operculum', 0, 0);
  look.front();
  for (k in look.anchors) A[k] = look.anchors[k];
  if (opts.gill) A['鳃盖'] = A['鳃盖.开'];   // 掀开时鳃盖只剩前面一道月牙
  else delete A['鳃丝'];
  delete A['鳃盖.开'];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var box = opts.clip ? lifeClipBox(opts.clip, x, y) : [x - 296 * s, y - 164 * s, x + 410 * s, y + 152 * s];
  var out = bioFinish(root, anchors, bioWith(opts, { labels: false }), box);
  // 名称照教材排在鱼的上下两侧，竖直引线：背鳍、侧线（掀开时还有鳃盖）在上，其余在下
  if (opts.labels) lifeVLabels(root, out.parts, box, opts, opts.gill ? ['背鳍', '侧线', '鳃盖'] : ['背鳍', '侧线']);
  out.spot = P(FISH_SPOT);
  out.water = FISH_WATER.map(P);
  if (opts.water != null) bioFlow(host, out.water, opts.water, { count: 7, cls: 'bd-bio-airdot', r: 7 * Math.max(0.7, s) });
  return out;
}

// 鳃的中心；水流：口前 → 口 → 鳃丝 → 鳃盖后缘外
var FISH_SPOT = [-161.2, 13.7];
var FISH_WATER = [[-338, 7.2], [-291.2, 8.5], [-253.5, 25.4], [-214.5, 25.4], [-178.1, 17.6], [-148.2, 25.4], [-123.5, 39.6], [-89.7, 56.6]];

// 细菌结构示意图：人教版八上「细菌」，杆菌纵切面，横放。(x, y) 是菌体中心，scale 1 时菌体约 680×300（荚膜外的短刺再伸出 14），鞭毛向右再伸出约 330。
// opts = { capsule（默认 true；false 不画荚膜）, flagellum（默认 true；false 不画鞭毛）, 以及共用 opts }。
// 结构：荚膜、细胞壁、细胞膜、细胞质、DNA（DNA 集中的区域，没有成形的细胞核）、鞭毛。
function bacterium(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, cap = opts.capsule !== false, fla = opts.flagellum !== false;
  var root = lifeRoot(parent), A = {};
  var put = function (name) { var look = art(root, name, x, y, { scale: s }); for (var k in look.anchors) A[k] = look.anchors[k]; return look; };
  var fl = fla ? put('bacterium-flagellum') : null;
  if (cap) put('bacterium-capsule');
  put('bacterium');
  if (fl) fl.front();
  var r = cap ? 164 : 116;
  return bioFinish(root, A, opts, [x - (190 + r) * s, y - r * s, x + (fla ? 600 : 190 + r) * s, y + (fla ? 186 : r) * s], x);
}

// 病毒结构示意图：人教版八上图 5-59。(x, y) 是病毒中心。
// opts = { type: 'phage'（大肠杆菌噬菌体，默认：头部二十面体、尾领、尾鞘、基板、六根尾丝，约 340×560）| 'tmv'（烟草花叶病毒，杆状，约 180×500）
//          | 'adeno'（腺病毒，二十面体，顶点伸出短纤维，约 380×430）, 以及共用 opts }。
// 结构：蛋白质外壳、遗传物质。外壳切开一面，露出里面的遗传物质；烟草花叶病毒的遗传物质从顶端盘出。
function virus(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, type = opts.type === 'tmv' || opts.type === 'adeno' ? opts.type : 'phage';
  var root = lifeRoot(parent);
  var look = art(root, 'virus-' + type, x, y, { scale: s });
  var b = { phage: [-172, -286, 172, 272], tmv: [-94, -262, 94, 236], adeno: [-190, -214, 190, 214] }[type];
  return bioFinish(root, look.anchors, opts, [x + b[0] * s, y + b[1] * s, x + b[2] * s, y + b[3] * s], x);
}

// 真菌：人教版八上「真菌」。(x, y) 是图形中心。
// opts = { type: 'yeast'（酵母菌：单细胞，出芽生殖，默认）| 'penicillium'（青霉：直立菌丝顶端扫帚状，生着成串的孢子）| 'mushroom'（蘑菇：菌盖、菌褶、菌柄和地下的菌丝）,
//          bud（酵母菌芽体大小 0…1，默认 0.6：0 没有芽，1 和母细胞差不多大、快要脱落；0.5 以上芽体里有细胞核）, 以及共用 opts }。
// 结构：酵母菌 细胞壁、细胞膜、细胞质、细胞核、液泡、芽体（bud 为 0 时没有）；青霉 孢子、直立菌丝、营养菌丝；蘑菇 菌盖、菌褶、菌柄、菌丝。
// 尺寸（scale 1）：酵母菌约 520×340，青霉约 580×560，蘑菇约 460×600。另返回 spot：青霉的一串孢子、蘑菇的菌褶（给 bioZoom）。
function fungus(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, type = opts.type === 'penicillium' || opts.type === 'mushroom' ? opts.type : 'yeast';
  var root = lifeRoot(parent), A = {}, D, k;
  if (type === 'yeast') {
    var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
    D = fungusYeast(g, opts, A);
    for (k in A) A[k] = [x + A[k][0] * s, y + A[k][1] * s];
  } else {
    var look = art(root, type === 'penicillium' ? 'fungus-mold' : 'fungus-mushroom', x, y, { scale: s });
    for (k in look.anchors) A[k] = look.anchors[k];
    D = type === 'penicillium' ? { box: [-290, -290, 290, 272], spot: [92, -230] } : { box: [-230, -300, 230, 300], spot: [-120, -92] };
  }
  var out = bioFinish(root, A, opts, [x + D.box[0] * s, y + D.box[1] * s, x + D.box[2] * s, y + D.box[3] * s], x);
  if (D.spot) out.spot = [x + D.spot[0] * s, y + D.spot[1] * s];
  return out;
}

// 酵母菌：椭圆形的母细胞，右上方长出圆形的芽体。母细胞和芽体相通：壁、膜、细胞质三层各是一条闭合的外形，
// 在颈部用和两边都相切的圆弧缢缩过去，没有尖角。大液泡在细胞中部偏左，细胞核在它右边；结构平涂，同一结构一种颜色。
function fungusYeast(g, opts, A) {
  var b = Math.max(0, Math.min(1, opts.bud == null ? 0.6 : +opts.bud));
  var M = { cx: -60, cy: 30, rx: 170, ry: 124 }, ang = -0.62, dx = Math.cos(ang), dy = Math.sin(ang);
  var re = 1 / Math.sqrt(Math.pow(dx / M.rx, 2) + Math.pow(dy / M.ry, 2));
  var br = 22 + 98 * b, bc = [M.cx + dx * (re + br * 0.75 - 10), M.cy + dy * (re + br * 0.75 - 10)];
  var T = 13;   // 壁厚：细胞膜、细胞质的外形向里缩 T
  // 一层的外形：d 是向里缩进的距离。没有芽时就是椭圆
  var shape = function (d) {
    var a = M.rx - d, e = M.ry - d, R = br - d, rf = 16 + d, n = 720, k;
    if (!(b > 0)) return 'M ' + bioR(M.cx - a) + ' ' + M.cy + ' A ' + a + ' ' + e + ' 0 1 1 ' + bioR(M.cx + a) + ' ' + M.cy + ' A ' + a + ' ' + e + ' 0 1 1 ' + bioR(M.cx - a) + ' ' + M.cy + ' Z';
    var E = [];
    for (k = 0; k < n; k++) { var t = k / n * Math.PI * 2; E.push([M.cx + a * Math.cos(t), M.cy + e * Math.sin(t), t]); }
    var near = function (p) {   // 椭圆上离 p 最近的点和距离
      var best = null, bd = 1e9;
      E.forEach(function (q) { var dd = Math.hypot(q[0] - p[0], q[1] - p[1]); if (dd < bd) { bd = dd; best = q; } });
      for (var j = -20; j <= 20; j++) {   // 在最近的样点两侧细分，切点准到 0.1 以内
        var t2 = best[2] + j / 20 * Math.PI * 2 / n, q2 = [M.cx + a * Math.cos(t2), M.cy + e * Math.sin(t2), t2], d2 = Math.hypot(q2[0] - p[0], q2[1] - p[1]);
        if (d2 < bd) { bd = d2; best = q2; }
      }
      return { q: best, d: bd };
    };
    var inE = function (p) { return Math.pow((p[0] - M.cx) / a, 2) + Math.pow((p[1] - M.cy) / e, 2) < 1; };
    // 颈部的两段圆弧：圆心在离芽体中心 R + rf 的圆上、离椭圆也是 rf；两侧各找一个
    var home = Math.atan2(M.cy - bc[1], M.cx - bc[0]), roots = [];
    [-1, 1].forEach(function (sg) {
      var f = function (phi) { var c = [bc[0] + (R + rf) * Math.cos(phi), bc[1] + (R + rf) * Math.sin(phi)]; return { c: c, v: inE(c) ? -near(c).d - rf : near(c).d - rf }; };
      var lo = home, hi = home + sg * Math.PI * 0.9, i;
      for (i = 0; i < 40; i++) { var m = (lo + hi) / 2; if (f(m).v < 0) lo = m; else hi = m; }
      roots.push(f((lo + hi) / 2).c);
    });
    var pts = roots.map(function (c) {
      var q = near(c).q, u = Math.atan2(c[1] - bc[1], c[0] - bc[0]);
      return { c: c, e: q, b: [bc[0] + R * Math.cos(u), bc[1] + R * Math.sin(u)] };
    });
    // 顺时针走：椭圆从一侧切点绕远端到另一侧，凹弧过颈部，芽体绕远端，再一段凹弧回来
    var s0 = pts[0], s1 = pts[1];
    var P = function (p) { return bioR(p[0]) + ' ' + bioR(p[1]); };
    return 'M ' + P(s0.e) + ' A ' + a + ' ' + e + ' 0 1 1 ' + P(s1.e) +
      ' A ' + rf + ' ' + rf + ' 0 0 0 ' + P(s1.b) +
      ' A ' + R + ' ' + R + ' 0 1 1 ' + P(s0.b) +
      ' A ' + rf + ' ' + rf + ' 0 0 0 ' + P(s0.e) + ' Z';
  };
  // 芽体放在最底下：一块和芽体一样大的圆，被母细胞的各层盖住，只用来给高亮描出芽体的外框
  if (b > 0) svgEl(svgEl(g, 'g', { 'data-part': '芽体' }, 'bd-mic-round'), 'circle', { cx: bioR(bc[0]), cy: bioR(bc[1]), r: bioR(br) }, 'bd-mic-yeast-wall');
  var wg = svgEl(g, 'g', { 'data-part': '细胞壁' });
  svgEl(wg, 'path', { d: shape(0) }, 'bd-mic-yeast-wall');
  var qg = svgEl(g, 'g', { 'data-part': '细胞质' });
  svgEl(qg, 'path', { d: shape(T) }, 'bd-bio-cytoplasm');
  var mg = svgEl(g, 'g', { 'data-part': '细胞膜' });
  svgEl(mg, 'path', { d: shape(T) }, 'bd-bio-hit');
  svgEl(mg, 'path', { d: shape(T) }, 'bd-bio-membrane');
  var V = { cx: M.cx - 25, cy: M.cy + 10, rx: 80, ry: 62 }, N = { cx: M.cx + 105, cy: M.cy + 20, r: 25 };
  var vg = svgEl(g, 'g', { 'data-part': '液泡' }, 'bd-mic-round');
  svgEl(vg, 'ellipse', { cx: V.cx, cy: V.cy, rx: V.rx, ry: V.ry }, 'bd-mic-vacuole');
  var ng = svgEl(g, 'g', { 'data-part': '细胞核' }, 'bd-mic-round');
  svgEl(ng, 'circle', { cx: N.cx, cy: N.cy, r: N.r }, 'bd-mic-nucleus');
  svgEl(ng, 'circle', { cx: N.cx, cy: N.cy, r: 8 }, 'bd-bio-nucleolus');
  if (b >= 0.5) {
    var nr = 12 + 12 * (b - 0.5) * 2, bg = svgEl(g, 'g', { 'data-part': '芽体' }, 'bd-mic-round');
    svgEl(bg, 'circle', { cx: bioR(bc[0] + br * 0.12), cy: bioR(bc[1] + br * 0.05), r: bioR(nr) }, 'bd-mic-nucleus');
  }
  // 引线落点：两侧都标时，壁、膜、液泡在左，细胞核、细胞质、芽体在右；只标右侧时用「.右」，各条引线上下错开，
  // 水平段不穿过别的结构（细胞质有大芽体时落在芽体里，避开颈部）
  var on = function (t, d) { return [M.cx + (M.rx - d) * Math.cos(t), M.cy + (M.ry - d) * Math.sin(t)]; };
  A['细胞壁'] = on(Math.PI + 0.2, 6); A['细胞壁.右'] = on(0.75, 6);
  A['细胞膜'] = on(2.35, T); A['细胞膜.右'] = on(1.4, T);
  A['液泡'] = [V.cx - 40, V.cy]; A['液泡.右'] = [V.cx + 25, V.cy + 50];
  A['细胞核'] = [N.cx, N.cy];
  A['细胞质'] = b >= 0.5 ? [bc[0] + br * 0.05, bc[1] + br * 0.55] : [M.cx + 90, M.cy - 25];
  if (b > 0) A['芽体'] = [bc[0] + br * 0.35, bc[1] - br * 0.55];
  return { box: [M.cx - M.rx, Math.min(M.cy - M.ry, bc[1] - br), Math.max(M.cx + M.rx, bc[0] + br), M.cy + M.ry] };
}

// 染色体、DNA 和基因：人教版八下「基因在亲子代间的传递」图 7-12 与「染色体和 DNA 的关系示意图」。三级放大，同一套画法，用 bioZoom 一级级连起来。
// (x, y) 是图形中心。opts = { level: 'nucleus' | 'chromosome' | 'dna'（默认 'chromosome'）, gene（level 'dna'：第几个基因亮起，0…2；不写不亮）,
//          clip（裁成圆：半径或 [cx, cy, r]，放进放大圈）, 以及共用 opts }。
//   nucleus     细胞核，里面是染成深色的染色体（正在分裂的细胞）。结构：细胞核、染色体。约 480×480。
//   chromosome  一条染色体由 DNA 和蛋白质构成：染色体 → 螺旋盘绕的细丝 → 蛋白质串珠 → DNA 双螺旋。结构：染色体、蛋白质、DNA。约 760×520。
//   dna         DNA 双螺旋（像螺旋形的梯子），上面几段是基因。结构：DNA、基因。约 300×600。
// 另返回 spot（下一级放大的位置：nucleus 是一条染色体，chromosome 是 DNA 双螺旋上一段）、genes（level 'dna'：各基因片段的上、下端点）。
function chromosome(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, level = opts.level === 'nucleus' || opts.level === 'dna' ? opts.level : 'chromosome';
  var root = lifeRoot(parent), host = lifeClip(root, opts.clip, x, y);
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {}, box, spot, genes = null, i;
  if (level === 'nucleus') {
    var ng = svgEl(g, 'g', { 'data-part': '细胞核' });
    svgEl(ng, 'circle', { r: 230 }, 'bd-bio-karyo');
    svgEl(ng, 'circle', { r: 218 }, 'bd-bio-envelope');
    shine(ng, 'M -190 -60 A 200 200 0 0 1 -80 -180', 7);
    // 十条染色体分开摆，互不压叠；按实际大小画（不缩放线宽），墨线 2px
    var cg = svgEl(g, 'g', { 'data-part': '染色体' });
    [[-105, -100, 25, 0.95], [0, -140, -30, 0.85], [105, -90, 60, 1], [-150, 10, -15, 0.8], [-45, -20, 70, 0.9], [75, 10, -50, 0.95],
      [155, 40, 15, 0.7], [-105, 115, 50, 0.85], [10, 110, -10, 0.9], [100, 125, 75, 0.75]].forEach(function (c) {
      lifeChromo(svgEl(cg, 'g', { transform: 'translate(' + c[0] + ',' + c[1] + ') rotate(' + c[2] + ')' }), true, c[3] * 0.32);
    });
    A['细胞核'] = [-226, 40]; A['细胞核.右'] = [226, 40]; A['染色体'] = [105, -90]; A['染色体.左'] = [-105, -100];
    box = [-232, -232, 232, 232]; spot = [105, -90];
  } else if (level === 'chromosome') {
    // 左边一条染色体；右上臂的一段解开：盘绕的细丝 → 蛋白质串珠 → DNA 双螺旋
    var dg = svgEl(g, 'g', { 'data-part': 'DNA' }), pg = svgEl(g, 'g', { 'data-part': '蛋白质' });
    var xg = svgEl(g, 'g', { 'data-part': '染色体' });
    lifeChromo(svgEl(xg, 'g', { transform: 'translate(-300,0)' }), false);
    svgEl(xg, 'circle', { cx: -258, cy: -88, r: 40 }, 'bd-bio-zoom-ring');
    // 盘绕的细丝：一根连续的螺旋管，从放大圈出来先变粗、再收细，末端接上串珠的 DNA。每圈斜着看是一个椭圆，
    // 后半圈先画（压在下层），前半圈后画，前后两半在圈的两侧接上
    var axis = [[-240, -40], [-190, 40], [-120, 90], [-40, 80], [10, 30]], line = bioMeasure(bioSample(axis, false, 10));
    var turns = 10, coil = [];
    for (i = 0; i <= turns * 36; i++) {
      var u = i / (turns * 36), q = bioAt(line, u), ph = u * turns * Math.PI * 2;
      var rr = function (v) { return 14 + 28 * Math.sin(Math.PI * v); }, r0 = u < 0.9 ? rr(u) : 7 + (rr(0.9) - 7) * (1 - u) / 0.1;
      var tx = Math.cos(q.angle), ty = Math.sin(q.angle);
      coil.push({ p: [q.p[0] - ty * r0 * Math.cos(ph) + tx * r0 * 0.3 * Math.sin(ph), q.p[1] + tx * r0 * Math.cos(ph) + ty * r0 * 0.3 * Math.sin(ph)], front: Math.sin(ph) > 0 });
    }
    var halves = function (front) {   // 连续的同一半圈连成一段，两端各多取一个点，和另一半接上
      var out = [], cur = null;
      coil.forEach(function (c, j) {
        if (c.front === front) { if (!cur) { cur = j ? [coil[j - 1].p] : []; out.push(cur); } cur.push(c.p); }
        else if (cur) { cur.push(c.p); cur = null; }
      });
      return out.map(bioPoly).join(' ');
    };
    var cg2 = svgEl(xg, 'g', {}), back = halves(false), front = halves(true);
    svgEl(cg2, 'path', { d: back, style: 'stroke-width: 13px' }, 'bd-bio-tube-ink');
    svgEl(cg2, 'path', { d: back, style: 'stroke-width: 9px' }, 'bd-bio-chromo-line');
    svgEl(cg2, 'path', { d: front, style: 'stroke-width: 13px; stroke-linecap: butt' }, 'bd-bio-tube-ink');
    svgEl(cg2, 'path', { d: front, style: 'stroke-width: 9px; stroke-linecap: butt' }, 'bd-bio-chromo-line');
    // 串珠：一根细的 DNA 从细丝末端连续穿过一颗颗蛋白质小球，在每颗球上绕过前面，珠与珠之间留一段连接线
    var beadPath = [axis[axis.length - 1], [60, 80], [90, 150], [140, 190], [200, 170], [236, 120]], bl = bioMeasure(bioSample(beadPath, false, 10));
    var thread = bioCurve(beadPath, false), br = 14, nb = 7;
    svgEl(dg, 'path', { d: thread, style: 'stroke-width: 6.5px' }, 'bd-bio-tube-ink');
    svgEl(dg, 'path', { d: thread, style: 'stroke-width: 3.5px' }, 'bd-bio-dna');
    var wraps = '', bu = [];
    for (i = 0; i < nb; i++) {
      var bq = bioAt(bl, 0.14 + i * 0.74 / (nb - 1)), bx = bq.p[0], by = bq.p[1], ca = Math.cos(bq.angle), sa = Math.sin(bq.angle);
      bu.push(bq.p);
      svgEl(pg, 'circle', { cx: bioR(bx), cy: bioR(by), r: br }, 'bd-bio-histone');
      wraps += ' M ' + bioPt([bx - ca * br, by - sa * br]) + ' Q ' + bioPt([bx - sa * br * 0.7, by + ca * br * 0.7]) + ' ' + bioPt([bx + ca * br, by + sa * br]);
    }
    svgEl(pg, 'path', { d: wraps, style: 'stroke-width: 6.5px' }, 'bd-bio-tube-ink');
    svgEl(pg, 'path', { d: wraps, style: 'stroke-width: 3.5px' }, 'bd-bio-dna');
    // DNA 双螺旋：从串珠的末端向右上方伸出
    var h = lifeHelix(dg, [236, 120], [330, -250], { width: 64, turns: 3.2 });
    A['染色体'] = [-338, -120]; A['染色体.右'] = [-262, 120]; A['蛋白质'] = bu[4]; A['蛋白质.左'] = bu[1];
    A['DNA'] = h.at(0.7); A['DNA.左'] = h.at(0.3);
    box = [-370, -260, 370, 260]; spot = h.at(0.5);
  } else {
    var gn = opts.gene == null ? -1 : +opts.gene, segs = [[-250, -140], [-70, 20], [100, 230]];
    var gg = svgEl(g, 'g', { 'data-part': '基因' });
    segs.forEach(function (sg, j) {
      svgEl(gg, 'rect', { x: -96, y: sg[0], width: 192, height: sg[1] - sg[0], rx: 14 }, j === gn ? 'bd-bio-gene bd-bio-gene-on' : 'bd-bio-gene');
      svgEl(gg, 'path', { d: 'M 112 ' + (sg[0] + 4) + ' h 14 V ' + (sg[1] - 4) + ' h -14' }, 'bd-bio-brace');
    });
    var dg2 = svgEl(g, 'g', { 'data-part': 'DNA' });
    var h2 = lifeHelix(dg2, [0, 290], [0, -290], { width: 150, turns: 3 });
    A['DNA'] = [-58, 250]; A['DNA.左'] = [-58, 250]; A['DNA.右'] = [66, 196]; A['基因'] = [126, -10]; A['基因.左'] = [-96, -195];
    box = [-130, -296, 130, 296]; spot = [0, 0];
    genes = segs;
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var out = bioFinish(root, anchors, opts, opts.clip ? lifeClipBox(opts.clip, x, y) : [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s]);
  out.spot = P(spot);
  if (genes) out.genes = genes.map(function (sg) { return [P([0, sg[0]]), P([0, sg[1]])]; });
  return out;
}

// 一条染色体（两条染色单体在着丝点处相连，X 形），sc 为 1 时高约 340，原点是着丝点。dark 为真时用分裂期染成的深色。
// 人教关系示意图：两条染色单体上下两臂近似等长，平涂一色。两条单体先一起画墨线、再一起填色，合成一个 X 形的外轮廓；
// 按 sc 换算坐标而不缩放线宽，小图里墨线也是 2px（大图 3px）。
function lifeChromo(g, dark, sc) {
  sc = sc || 1;
  var ds = [-1, 1].map(function (k) {
    return bioCurve([[k * 40, -168], [k * 30, -90], [k * 12, -10], [k * 12, 10], [k * 32, 90], [k * 46, 166]].map(function (p) { return [p[0] * sc, p[1] * sc]; }), false);
  }), w = 52 * sc, e = sc < 0.6 ? 2 : 3;
  ds.forEach(function (d) { svgEl(g, 'path', { d: d, style: 'stroke-width: ' + bioR(w + 2 * e) + 'px' }, 'bd-bio-tube-ink'); });
  ds.forEach(function (d) { svgEl(g, 'path', { d: d, style: 'stroke-width: ' + bioR(w) + 'px' }, dark ? 'bd-bio-chromo-dark' : 'bd-bio-chromo-line'); });
}

// DNA 双螺旋：从 a 到 b，宽 width，约 turns 圈。两条长链是蓝色的带子，中间的碱基对四种颜色，像螺旋形的梯子。
// 两端都停在两链相交的地方：链的端头落在同一点，碱基对都夹在两链之间。返回 { at(u) }：中轴上比例 u 处的点。
function lifeHelix(g, a, b, o) {
  var L = Math.hypot(b[0] - a[0], b[1] - a[1]), ang = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
  var hg = svgEl(g, 'g', { transform: 'translate(' + a[0] + ',' + a[1] + ') rotate(' + bioR(ang) + ')' });
  var W = o.width / 2, n = Math.round(o.turns * 10), strands = [[], []], i, k;
  var th0 = Math.PI / 8, th1 = th0 + Math.floor((o.turns * Math.PI * 2 - th0) / Math.PI) * Math.PI;   // 两链在 th = π/8 + kπ 处相交
  for (i = 0; i <= 120; i++) {
    var u = i / 120, th = th0 + u * (th1 - th0);
    strands[0].push([u * L, W * Math.sin(th)]);
    strands[1].push([u * L, W * Math.sin(th + Math.PI * 0.75)]);
  }
  // 碱基对：两链之间的横档，各一半两种颜色；两链靠得太近（相交处）不画
  var cols = ['bd-bio-base-a', 'bd-bio-base-t', 'bd-bio-base-c', 'bd-bio-base-g'];
  for (i = 0; i < n; i++) {
    var uu = (i + 0.5) / n, t2 = th0 + uu * (th1 - th0), y0 = W * Math.sin(t2), y1 = W * Math.sin(t2 + Math.PI * 0.75), xm = uu * L, ym = (y0 + y1) / 2, c = (i * 7 + (i >> 1)) % 4;
    if (Math.abs(y1 - y0) < 22) continue;
    svgEl(hg, 'path', { d: 'M ' + bioR(xm) + ' ' + bioR(y0) + ' L ' + bioR(xm) + ' ' + bioR(ym), style: 'stroke-width: 7px' }, cols[c]);
    svgEl(hg, 'path', { d: 'M ' + bioR(xm) + ' ' + bioR(ym) + ' L ' + bioR(xm) + ' ' + bioR(y1), style: 'stroke-width: 7px' }, cols[c ^ 1]);
  }
  // 两条链：分段画，朝前的一段盖在后面的链和横档上
  [1, 0].forEach(function (k2) {
    var d = bioPoly(strands[k2]);
    svgEl(hg, 'path', { d: d, style: 'stroke-width: 16px' }, 'bd-bio-tube-ink');
    svgEl(hg, 'path', { d: d, style: 'stroke-width: 10px' }, k2 ? 'bd-bio-strand-back' : 'bd-bio-strand');
  });
  return { at: function (u) { var c = Math.cos(ang * Math.PI / 180), si = Math.sin(ang * Math.PI / 180); return [a[0] + c * u * L, a[1] + si * u * L]; } };
}

// 青蛙的发育：人教版八下图 7-6。背面看，头朝上（教材幼蛙就是从背面画的）。(x, y) 是身体中央（蝌蚪是头身中央），scale 1 时成蛙约 480×400（后肢折成 Z 形伸在两侧），带尾的蝌蚪约 140×440。
// opts = { stage（0…1：0 受精卵；0.15 孵出蝌蚪，有外鳃；0.35 外鳃消失；0.38–0.55 长出后肢；0.56–0.66 长出前肢；0.62 起尾缩短，身体变成蛙形；
//          0.72 幼蛙（还有短尾）；1 成蛙）, 以及共用 opts }。
// 结构（随 stage 出现）：受精卵；外鳃、尾、后肢、前肢。另返回 phase（'受精卵' / '蝌蚪' / '幼蛙' / '成蛙'）。
function frog(parent, x, y, opts) {
  opts = opts || {};
  var s0 = opts.scale || 1, st = Math.max(0, Math.min(1, +opts.stage || 0));
  var root = lifeRoot(parent), A = {}, box = [-92, -92, 92, 92];
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var cl = function (v) { return Math.max(0, Math.min(1, v)); }, ease = function (v) { v = cl(v); return v * v * (3 - 2 * v); };
  var z = st < 0.15 ? 1 : 0.5 + 0.5 * cl((st - 0.15) / 0.85), s = s0 * z;
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var phase = st < 0.15 ? '受精卵' : st < 0.72 ? '蝌蚪' : st < 0.97 ? '幼蛙' : '成蛙';
  var ext = function (p, pad) { box = [Math.min(box[0], p[0] - pad), Math.min(box[1], p[1] - pad), Math.max(box[2], p[0] + pad), Math.max(box[3], p[1] + pad)]; };
  if (st < 0.15) {
    // 受精卵：外面一层透明的胶状物，卵上半深色（动物极）、下半浅色
    var eg = svgEl(g, 'g', { 'data-part': '受精卵' });
    svgEl(eg, 'circle', { r: 92 }, 'bd-bio-jelly');
    svgEl(eg, 'circle', { r: 46 }, 'bd-bio-yolk');
    svgEl(eg, 'path', { d: 'M -46 6 A 46 46 0 0 1 46 6 Q 0 22 -46 6 Z' }, 'bd-bio-animal-pole');
    svgEl(eg, 'circle', { r: 46 }, 'bd-ink');
    shine(eg, 'M -66 -40 A 80 80 0 0 1 -30 -74', 6);
    A['受精卵'] = [-80, 30]; A['受精卵.右'] = [80, 30];
  } else {
    var g1 = cl((0.36 - st) / 0.08), h = ease((st - 0.38) / 0.17), f = ease((st - 0.56) / 0.1), T = 1 - ease((st - 0.62) / 0.33), m = ease((st - 0.6) / 0.38);
    var L = function (a, b) { return a + (b - a) * m; }, LP = function (a, b) { return [L(a[0], b[0]), L(a[1], b[1])]; };
    // 身体右半边（吻端 → 臀部），左半边对称：蝌蚪是圆圆的头身；蛙从背面看没有颈，头宽、略呈三角，吻端圆钝，向后渐宽到臀部
    var half = FROG_TAD.map(function (p, j) { return LP(p, FROG_ADULT[j]); });
    var body = half.concat(half.slice(1, -1).reverse().map(function (p) { return [-p[0], p[1]]; }));
    body.forEach(function (p) { ext(p, 4); });
    // 尾根藏在身体里（从身体中部起），露出来的尾根约有身体的八成宽，没有横边
    var tail0 = half[half.length - 1][1] - 78;
    // 尾：肌肉部分深色，两侧宽的尾鳍膜（尾根近身体宽），越往后越细，末端尖，轻轻摆一道弯
    if (T > 0.01) {
      var tg = svgEl(g, 'g', { 'data-part': '尾' }), len = 340 * T, R = [], Lt = [], Rm = [], Lm = [], tw = Math.min(1, T * 2);
      for (var i = 0; i <= 24; i++) {
        var u = i / 24, yy = tail0 + u * len, wv = Math.sin(u * Math.PI * 1.4) * 12 * u * T;
        var w = 2 + 56 * Math.pow(1 - u, 0.6) * tw, wm = 1.5 + 24 * Math.pow(1 - u, 1.3) * tw;
        R.push([wv + w, yy]); Lt.push([wv - w, yy]); Rm.push([wv + wm, yy]); Lm.push([wv - wm, yy]);
      }
      R.forEach(function (p) { ext(p, 4); });
      svgEl(tg, 'path', { d: bioCurve(R.concat(Lt.reverse()), true) }, 'bd-bio-tailfin');
      svgEl(tg, 'path', { d: bioCurve(Rm.concat(Lm.reverse()), true) }, 'bd-rba-tadpole');
      A['尾'] = [Rm[14][0] + 12, Rm[14][1]]; A['尾.左'] = [Lm[10][0] - 18, Lm[10][1]];
    }
    // 后肢：蝌蚪时贴着尾根向后伸；成蛙的后肢比体长更长，折成 Z 形：大腿向后外，小腿折回向前，脚掌再向后，五趾带蹼
    if (h > 0.01) {
      var hg = svgEl(g, 'g', { 'data-part': '后肢' });
      [-1, 1].forEach(function (k) {
        var hip = LP([26, 40], [48, 86]), knee = LP([38, 82], [120, 162]), ank = LP([44, 118], [154, 76]), toe = LP([48, 140], [178, 130]);
        var Q = function (p) { return [k * (hip[0] + (p[0] - hip[0]) * h), hip[1] + (p[1] - hip[1]) * h]; };
        var sq = Math.sqrt(h);
        frogFoot(hg, Q(ank), Q(toe), 5, m, false, L(3.5, 5) * sq, ext);
        frogLimb(hg, [[k * hip[0], hip[1]], Q(knee), Q(ank)], [L(9, 22) * sq, L(8, 15) * sq, L(6, 8) * sq], m, ext);
        A[k > 0 ? '后肢' : '后肢.左'] = Q(knee);
      });
    }
    // 前肢：上臂向外、前臂朝前，手四指，没有蹼
    if (f > 0.01) {
      var fg = svgEl(g, 'g', { 'data-part': '前肢' });
      [-1, 1].forEach(function (k) {
        var sh = LP([50, -6], [62, -34]), el = LP([74, 8], [104, -8]), wr = LP([86, -8], [112, -50]), tp = LP([98, -24], [126, -80]);
        var Q = function (p) { return [k * (sh[0] + (p[0] - sh[0]) * f), sh[1] + (p[1] - sh[1]) * f]; };
        frogFoot(fg, Q(wr), Q(tp), 4, m, true, L(3, 5) * Math.sqrt(f), ext);
        frogLimb(fg, [[k * sh[0], sh[1]], Q(el), Q(wr)], [L(6, 10) * Math.sqrt(f), L(5, 8) * Math.sqrt(f), L(4, 6) * Math.sqrt(f)], m, ext);
        A[k > 0 ? '前肢' : '前肢.左'] = Q(el);
      });
    }
    // 身体：蝌蚪深褐色，变态时转成橄榄绿；背上成对的深色斑、两条浅色背侧褶，左右对称
    var bg = svgEl(g, 'g', {}), bd = bioCurve(body, true), id = bioUid('bd-bio-clip');
    svgEl(svgEl(bg, 'clipPath', { id: id }), 'path', { d: bd });
    svgEl(bg, 'path', { d: bd }, 'bd-rba-tadpole');
    svgEl(bg, 'path', { d: bd, 'fill-opacity': bioR(m) }, 'bd-rba-frog');
    if (m > 0.05) {
      var spots = svgEl(bg, 'g', { 'clip-path': 'url(#' + id + ')', opacity: bioR(m) });
      [[20, -44, 9], [30, 4, 11], [18, 50, 10], [34, 86, 8]].forEach(function (c) {
        [-1, 1].forEach(function (k) { svgEl(spots, 'ellipse', { cx: c[0] * k, cy: c[1], rx: c[2], ry: c[2] * 0.72 }, 'bd-rba-frog-spot'); });
      });
      svgEl(spots, 'path', { d: 'M -42 -84 Q -54 0 -46 84 M 42 -84 Q 54 0 46 84' }, 'bd-rba-frog-ridge');
    }
    shine(bg, bioCurve([LP([-18, -80], [-16, -122]), LP([-36, -66], [-30, -114]), LP([-48, -40], [-40, -96])], false), 5);
    svgEl(bg, 'path', { d: bd }, 'bd-ink');
    // 眼：蝌蚪小，长在头两侧；蛙的眼大、鼓在头顶两侧
    [-1, 1].forEach(function (k) {
      var e = LP([40, -58], [36, -100]), r = L(8, 15);
      svgEl(bg, 'circle', { cx: bioR(e[0] * k), cy: bioR(e[1]), r: bioR(r) }, 'bd-bio-eye');
      svgEl(bg, 'ellipse', { cx: bioR(e[0] * k), cy: bioR(e[1]), rx: bioR(r * 0.6), ry: bioR(r * 0.36) }, 'bd-bio-pupil');
      svgEl(bg, 'circle', { cx: bioR(L(10, 10) * k), cy: bioR(L(-88, -134)), r: 2.5 }, 'bd-bio-pupil');   // 鼻孔
    });
    // 外鳃：头两侧三簇羽状的鳃，孵出后不久被皮肤盖住
    if (g1 > 0.01) {
      var gg = svgEl(g, 'g', { 'data-part': '外鳃' });
      [-1, 1].forEach(function (k) {
        var d = '';
        [0, 1, 2].forEach(function (j) {
          var o = [60 * k, -20 + j * 16], e = [o[0] + k * 30 * g1, o[1] + (j - 1) * 10 * g1 + 4 * g1];
          d += 'M ' + bioPt(o) + ' L ' + bioPt(e);
          for (var q = 1; q <= 3; q++) {
            var pq = [o[0] + (e[0] - o[0]) * q / 3.4, o[1] + (e[1] - o[1]) * q / 3.4];
            d += ' M ' + bioPt(pq) + ' l ' + bioR(k * 5 * g1) + ' ' + bioR(-6 * g1) + ' M ' + bioPt(pq) + ' l ' + bioR(k * 5 * g1) + ' ' + bioR(6 * g1);
          }
          d += ' ';
          ext(e, 8);
        });
        svgEl(gg, 'path', { d: d, style: 'stroke-width: 8px' }, 'bd-bio-tube-ink');
        svgEl(gg, 'path', { d: d, style: 'stroke-width: 4px' }, 'bd-bio-gill-stroke');
        A[k > 0 ? '外鳃' : '外鳃.左'] = [k * (60 + 24 * g1), -4];
      });
    }
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var out = bioFinish(root, anchors, opts, [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s], x);
  out.phase = phase;
  return out;
}
// 身体右半边的轮廓点，蝌蚪和成蛙一一对应，变态时逐点过渡
var FROG_TAD = [[0, -96], [30, -90], [52, -72], [62, -44], [64, -12], [62, 20], [54, 46], [38, 66], [18, 76], [0, 78]];
var FROG_ADULT = [[0, -148], [28, -142], [52, -122], [68, -92], [76, -56], [80, -18], [82, 22], [76, 62], [50, 102], [0, 118]];

// 青蛙的生殖发育周期：受精卵 → 蝌蚪 → 幼蛙 → 成蛙 → （产卵）受精卵，四个阶段排在一圈上，箭头首尾相连。(x, y) 是圈心，scale 1 时约 860×820。
// opts = { stage（0…1：当前阶段亮起，其余淡出；圈心画此刻的个体，随 stage 连续变化）, center（false 不画圈心）, 以及共用 opts（labels 不用：阶段名写在各图下方） }。
// 结构：受精卵、蝌蚪、幼蛙、成蛙。另返回 phase（当前阶段名）。
function frogCycle(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, st = Math.max(0, Math.min(1, +opts.stage || 0));
  var root = lifeRoot(parent);
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var R = 300 * s, cur = st < 0.15 ? 0 : st < 0.72 ? 1 : st < 0.97 ? 2 : 3;
  var K = [{ n: '受精卵', st: 0, a: 180, k: 0.62 }, { n: '蝌蚪', st: 0.3, a: 270, k: 0.62 }, { n: '幼蛙', st: 0.82, a: 0, k: 0.31 }, { n: '成蛙', st: 1, a: 90, k: 0.4 }];
  var ag = svgEl(root, 'g', {}), hl = opts.highlight || [], names = [], nameG = svgEl(root, 'g', {});
  // 圈上的箭头：两两之间一段弧
  K.forEach(function (q, j) {
    var a0 = (q.a + 34) * Math.PI / 180, a1 = (q.a + 90 - 34) * Math.PI / 180;
    var p0 = [x + R * Math.cos(a0), y + R * Math.sin(a0)], p1 = [x + R * Math.cos(a1), y + R * Math.sin(a1)];
    svgEl(ag, 'path', { d: 'M ' + bioPt(p0) + ' A ' + R + ' ' + R + ' 0 0 1 ' + bioPt(p1) }, 'bd-bio-cycle');
    var ta = a1 + Math.PI / 2, c = Math.cos(ta), si = Math.sin(ta);
    svgEl(ag, 'path', { d: 'M ' + bioPt([p1[0] - c * 20 - si * 12, p1[1] - si * 20 + c * 12]) + ' L ' + bioPt(p1) + ' L ' + bioPt([p1[0] - c * 20 + si * 12, p1[1] - si * 20 - c * 12]) }, 'bd-bio-cycle');
  });
  K.forEach(function (q, j) {
    var cx = x + R * Math.cos(q.a * Math.PI / 180), cy = y + R * Math.sin(q.a * Math.PI / 180);
    var g = svgEl(root, 'g', { 'data-part': q.n }, 'bd-rba-ringed');
    lifeRing(g, cx, cy, 112 * s);
    svgEl(g, 'circle', { cx: cx, cy: cy, r: 112 * s }, 'bd-bio-plate');
    names.push(svgEl(nameG, 'text', { x: cx, y: cy + 112 * s + 44, 'text-anchor': 'middle' }, 'bd-label', q.n));
    // 幼蛙约是成蛙的七成大；带尾的蝌蚪和蛙的后肢都偏下，整体上移到圆底中央
    var r = frog(g, cx, cy - [0, 80, 56, 52][j] * s * q.k, { stage: q.st, scale: s * q.k });
    [].forEach.call(g.querySelectorAll('[data-part]'), function (e) { e.removeAttribute('data-part'); });
    if (j !== cur && st > 0) g.classList.add('bd-dim');
  });
  var out = bioFinish(root, {}, { highlight: hl.length ? hl : [K[cur].n] }, [x - R - 112 * s, y - R - 112 * s, x + R + 112 * s, y + R + 112 * s + 56]);
  K.forEach(function (q, j) {   // 阶段名不进结构组（光圈只套图），点名称也算点这个阶段
    if (j !== cur && st > 0) names[j].classList.add('bd-dim');
    names[j].classList.add('bd-bio-part');
    Object.defineProperty(out.parts[q.n], 'label', { value: names[j] });
  });
  if (opts.center !== false) out.now = frog(root, x, y, { stage: st, scale: s * 0.5 });
  out.phase = K[cur].n;
  return out;
}

// 四肢：折线 pts 各点的半粗 ws，每段分三小段渐细。先画整条墨线，再压肤色（蝌蚪褐，m 越大越绿），关节处连成一体。
function frogLimb(g, pts, ws, m, ext) { frogPaint(g, frogSegs(pts, ws, ext), [], m); }
function frogSegs(pts, ws, ext) {
  var segs = [];
  for (var i = 0; i < pts.length - 1; i++) {
    for (var j = 0; j < 3; j++) {
      var u0 = j / 3, u1 = (j + 1) / 3, a = pts[i], b = pts[i + 1];
      var p0 = [a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0], p1 = [a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1];
      segs.push(['M ' + bioPt(p0) + ' L ' + bioPt(p1), 2 * (ws[i] + (ws[i + 1] - ws[i]) * (u0 + u1) / 2)]);
      if (ext) ext(p1, ws[i] + 3);
    }
  }
  return segs;
}
// 一组肢段 segs 和多边形 polys 一起上色：先画全部墨线，再压全部肤色，相接处只有外轮廓一道墨线
function frogPaint(g, segs, polys, m) {
  polys.forEach(function (d) { svgEl(g, 'path', { d: d, style: 'stroke-width: 5px' }, 'bd-bio-tube-ink'); });
  segs.forEach(function (q) { svgEl(g, 'path', { d: q[0], style: 'stroke-width: ' + bioR(q[1] + 5) + 'px' }, 'bd-bio-tube-ink'); });
  polys.forEach(function (d) { svgEl(g, 'path', { d: d }, 'bd-rba-tadpole'); });
  segs.forEach(function (q) { svgEl(g, 'path', { d: q[0], style: 'stroke-width: ' + bioR(q[1]) + 'px' }, 'bd-rba-limb'); });
  var fg = svgEl(g, 'g', { opacity: bioR(m) });   // 整组一起变透明，重叠的小段不会叠出深色
  polys.forEach(function (d) { svgEl(fg, 'path', { d: d }, 'bd-rba-frog'); });
  segs.forEach(function (q) { svgEl(fg, 'path', { d: q[0], style: 'stroke-width: ' + bioR(q[1]) + 'px' }, 'bd-rba-limb-frog'); });
}
// 脚：a 是踝（腕），a → b 是脚掌；脚掌是一块扇形，从前缘分出 n 趾，趾根沿前缘排开、各趾向外张开，互不相压，趾的半粗 w。
// 后脚（hand 为假）五趾，第四趾最长，趾间先画一层浅一级绿色的蹼；前脚四指，没有蹼。
function frogFoot(g, a, b, n, m, hand, w, ext) {
  var ang = Math.atan2(b[1] - a[1], b[0] - a[0]), len = Math.hypot(b[0] - a[0], b[1] - a[1]), tips = [], bases = [], segs = [];
  var spread = hand ? 1.5 : 1.15, prof = hand ? [0.8, 1, 0.95, 0.75] : [0.55, 0.72, 0.88, 1, 0.8], gap = w * (hand ? 2.4 : 2.8), tl = len * (hand ? 0.9 : 1.5);
  var nx = -Math.sin(ang), ny = Math.cos(ang), lp = function (p, q, u) { return [p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u]; };
  for (var i = 0; i < n; i++) {
    var off = (i - (n - 1) / 2) * gap, t = ang + (i / (n - 1) - 0.5) * spread, base = [b[0] + nx * off, b[1] + ny * off];
    bases.push(base); tips.push([base[0] + Math.cos(t) * tl * prof[i], base[1] + Math.sin(t) * tl * prof[i]]);
    segs = segs.concat(frogSegs([base, tips[i]], [w * 0.85, w * 0.6], ext));
  }
  if (!hand) {
    var web = [b];
    bases.forEach(function (p, j) {
      web.push(lp(p, tips[j], 0.86));
      if (j < n - 1) web.push(lp(lp(p, bases[j + 1], 0.5), lp(tips[j], tips[j + 1], 0.5), 0.6));
    });
    svgEl(g, 'path', { d: bioCurve(web, true) }, 'bd-rba-web');
  }
  var w0 = w * 1.2, e0 = [bases[0][0] + nx * w * 0.6, bases[0][1] + ny * w * 0.6], e1 = [bases[n - 1][0] - nx * w * 0.6, bases[n - 1][1] - ny * w * 0.6];
  var palm = bioCurve([[a[0] - nx * w0, a[1] - ny * w0], lp(a, e1, 0.6), e1, lp(e1, e0, 0.5), e0, lp(a, e0, 0.6), [a[0] + nx * w0, a[1] + ny * w0]], true);
  if (ext) { ext(e0, 4); ext(e1, 4); }
  frogPaint(g, segs, [palm], m);
}

// 鸟的气囊与双重呼吸：人教版八上图 5-28，家鸽侧面，头朝右，身体斜立，胸腹部剖开。(x, y) 是胸腔中部，scale 1 时约 600×530。
// 身体流线型、体表覆羽、前肢变成翼。肺一对，贴在背侧；气囊与肺相通，分布在内脏器官之间：肺前方气管两侧几片分叶的小囊，肺下方几个卵圆囊，右侧一条细长弯曲。
// opts = { breath（0 呼气末 … 1 吸气末：气囊从连肺处胀大；肺几乎不变）, 以及共用 opts }。结构：气管、肺、气囊。名称照教材全放在右侧。
// 另返回 air = { inhale, exhale }（画布坐标的折线，给 bioFlow）：吸气时空气经气管，一部分在肺里交换后、一部分直接进入后面的气囊；
// 呼气时气囊里的空气经肺（再交换一次）、气管排出。所以吸气、呼气时肺里都有富含氧气的空气流过。
function bird(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, b = Math.max(0, Math.min(1, +opts.breath || 0));
  var root = lifeRoot(parent);
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var look = art(g, 'bird', 0, 0), A = {}, k;
  var sg = svgEl(g, 'g', { 'data-part': '气囊' }), z = 0.8 + 0.2 * b;
  BIRD_SACS.forEach(function (q) { svgEl(sg, 'path', { d: birdSac(q, z) }, 'bd-rba-airsac'); });
  look.front();
  for (k in look.anchors) A[k] = look.anchors[k];
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var o = opts.labels ? bioWith(opts, { sides: opts.labels === true ? { '气管': 'right', '肺': 'right', '气囊': 'right' } : null, elbow: true }) : opts;
  var out = bioFinish(root, anchors, o, [x - 396 * s, y - 262 * s, x + 206 * s, y + 266 * s]);
  out.air = { inhale: BIRD_AIR.inhale.map(P), exhale: BIRD_AIR.exhale.map(P) };
  return out;
}
// 一个气囊：q = [连肺处, 轮廓点列（吸气末的大小）]；z 是胀大的程度，以连肺处为中心缩放
function birdSac(q, z) {
  var a = q[0];
  return bioCurve(q[1].map(function (p) { return [a[0] + (p[0] - a[0]) * z, a[1] + (p[1] - a[1]) * z]; }), true);
}
// 气囊 [连肺处, 轮廓]，先画的在后：右侧一条细长弯曲的腹气囊、前胸气囊；肺前方气管两侧分叶的颈气囊、锁骨间气囊；肺下方的后胸气囊和腹腔里三个饱满的卵圆囊
var BIRD_SACS = [[[85, -35], [[81.6, -36.2], [80.1, -27.4], [78.6, -18.7], [77, -10], [75.1, -1.4], [73, 7.1], [70.6, 15.5], [67.8, 23.8], [64.8, 32], [61.3, 40], [58, 48.1], [55, 56.3], [51.7, 64.4], [48.2, 72.4], [44.5, 80.4], [40.9, 88.4], [39, 97], [48.6, 91.1], [56.2, 84.5], [63.4, 77.8], [70.2, 70.9], [76.3, 63.7], [81.7, 56.4], [85.8, 48.5], [88.7, 40.3], [90.8, 31.8], [92.1, 23], [92.8, 14], [92.7, 4.7], [92.2, -4.7], [91.2, -14.3], [89.9, -24], [88.4, -33.8]]], [[67, -46], [[62.9, -45.3], [61.8, -41.4], [60.7, -37.5], [59.7, -33.7], [58.9, -29.9], [58.2, -26.1], [57.8, -22.3], [57.5, -18.6], [57.6, -15], [57.9, -11.4], [58.5, -7.8], [59.5, -4.3], [60.8, -0.8], [62.6, 2.5], [65, 5.8], [68.4, 8.8], [77, 11], [84.3, 6], [86.5, 2], [87.6, -1.9], [88.2, -5.7], [88.3, -9.3], [88, -13], [87.3, -16.5], [86.4, -20], [85.2, -23.5], [83.7, -26.9], [82, -30.3], [80.1, -33.6], [78, -36.9], [75.8, -40.2], [73.5, -43.5], [71.1, -46.7]]], [[63, -76], [[74, -84], [87, -89], [102, -90], [114, -87], [120, -79], [119, -68], [117, -56], [112, -48], [106, -50], [104, -60], [100, -66], [94, -63], [91, -52], [85, -46], [79, -49], [77, -60], [72, -69], [68, -76]]], [[41, -84], [[13, -94], [16, -101], [25, -105], [36, -106], [44, -104], [49, -100], [55, -103], [64, -102], [71, -96], [68, -90], [59, -88], [50, -90], [40, -88], [29, -87], [19, -89]]], [[16, 3], [[10.5, 4], [8.8, 7.9], [7.2, 11.7], [5.7, 15.5], [4.4, 19.3], [3.3, 23.1], [2.5, 26.8], [2, 30.4], [1.8, 34], [2, 37.5], [2.6, 40.9], [3.7, 44.3], [5.3, 47.6], [7.5, 50.7], [10.5, 53.7], [14.8, 56.5], [26, 58], [35.9, 52.6], [39, 48.5], [40.8, 44.7], [41.7, 40.9], [42.1, 37.3], [41.9, 33.8], [41.2, 30.4], [40.2, 27], [38.8, 23.7], [37, 20.5], [35, 17.3], [32.6, 14.2], [30.1, 11.1], [27.3, 8], [24.4, 5], [21.5, 2]]], [[-21, 28], [[-26.9, 28.5], [-29, 32.6], [-31.1, 36.8], [-33, 41], [-34.8, 45.2], [-36.3, 49.3], [-37.5, 53.4], [-38.4, 57.5], [-38.9, 61.6], [-39.1, 65.6], [-38.8, 69.6], [-38, 73.6], [-36.7, 77.5], [-34.7, 81.4], [-31.8, 85.2], [-27.5, 88.9], [-16, 92], [-5.1, 87.1], [-1.4, 82.8], [0.8, 78.6], [2.2, 74.5], [2.9, 70.4], [3, 66.4], [2.7, 62.4], [1.9, 58.4], [0.8, 54.5], [-0.7, 50.6], [-2.6, 46.7], [-4.7, 42.8], [-7.1, 39], [-9.7, 35.2], [-12.4, 31.4], [-15.1, 27.5]]], [[-45, 24], [[-51, 22.4], [-54.6, 26.4], [-58.3, 30.3], [-61.8, 34.3], [-65, 38.3], [-68.1, 42.3], [-70.8, 46.5], [-73.2, 50.8], [-75.3, 55.1], [-76.9, 59.5], [-78.1, 64.1], [-78.8, 68.8], [-79, 73.6], [-78.5, 78.6], [-77.1, 83.9], [-74.2, 89.5], [-64, 97], [-51.4, 95.4], [-46.2, 91.9], [-42.4, 88], [-39.5, 83.9], [-37.3, 79.6], [-35.6, 75.2], [-34.5, 70.6], [-33.7, 65.9], [-33.4, 61.1], [-33.4, 56.2], [-33.8, 51.3], [-34.5, 46.2], [-35.4, 41.1], [-36.5, 36], [-37.7, 30.8], [-39, 25.6]]], [[-77, 8], [[-81.6, 3.9], [-88.1, 7.4], [-94.6, 10.9], [-100.9, 14.6], [-107.1, 18.3], [-113.1, 22.2], [-118.9, 26.4], [-124.4, 30.7], [-129.6, 35.3], [-134.5, 40.2], [-139.1, 45.4], [-143.3, 50.9], [-147.1, 56.8], [-150.3, 63.1], [-152.9, 70.1], [-154.3, 78], [-150, 91], [-136.6, 93.6], [-128.9, 91.2], [-122.3, 87.7], [-116.4, 83.7], [-111.1, 79.2], [-106.1, 74.4], [-101.6, 69.2], [-97.4, 63.7], [-93.5, 57.9], [-89.9, 51.9], [-86.5, 45.6], [-83.4, 39.2], [-80.5, 32.6], [-77.7, 25.8], [-75, 19], [-72.4, 12.1]]], [[-67, 11], [[-73.4, 8.3], [-78.8, 13.3], [-84, 18.4], [-89.1, 23.5], [-94, 28.7], [-98.7, 34.1], [-103, 39.5], [-106.9, 45.2], [-110.4, 51], [-113.6, 57], [-116.2, 63.1], [-118.3, 69.5], [-119.8, 76.2], [-120.6, 83.2], [-120.5, 90.5], [-118.7, 98.6], [-109, 110], [-94, 109.1], [-87, 104.7], [-81.6, 99.7], [-77.2, 94.3], [-73.4, 88.6], [-70.3, 82.6], [-67.7, 76.4], [-65.6, 70], [-63.8, 63.4], [-62.5, 56.7], [-61.6, 49.8], [-61, 42.8], [-60.6, 35.6], [-60.5, 28.4], [-60.5, 21.1], [-60.6, 13.7]]]];
var BIRD_AIR = {
  inhale: [[230, -190], [185, -191], [123.5, -185], [121.5, -157], [115, -124], [101, -100], [81, -86], [61, -74], [35, -55], [5, -30], [-25, 0], [-60, 30], [-90, 60]],
  exhale: [[-95, 68], [-65, 30], [-30, -5], [5, -35], [35, -60], [61, -74], [81, -86], [101, -100], [115, -124], [121.5, -157], [123.5, -187], [185, -197], [230, -197]],
};

// 生物小图：食物链、生态系统里用的一个生物，同一套画法。(x, y) 是图中心，scale 1 时约 200×180（含身体，不含名称）。
// opts = { name（草、兔、鼠、食草昆虫、吃虫的鸟、蜘蛛、青蛙、蛇、狐、猫头鹰、分解者；图 1-16 的植物、毛虫、燕子）, scale, plate（true：垫一个圆底） }。返回 { box }。
function ecoOrganism(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, key = ECO_ART[opts.name] || 'grass', g = svgEl(parent, 'g', {});
  artDefs(parent);
  if (opts.plate) svgEl(g, 'circle', { cx: x, cy: y, r: 100 * s }, 'bd-bio-plate');
  art(g, 'eco-' + key, x, y, { scale: s });
  return { box: [x - 100 * s, y - 100 * s, x + 100 * s, y + 100 * s] };
}
var ECO_ART = { '草': 'grass', '兔': 'rabbit', '鼠': 'mouse', '食草昆虫': 'insect', '吃虫的鸟': 'bird', '蜘蛛': 'spider', '青蛙': 'frog', '蛇': 'snake',
  '狐': 'fox', '猫头鹰': 'owl', '分解者': 'decomposer', '植物': 'branch', '毛虫': 'caterpillar', '燕子': 'swallow' };

// 食物网：人教版七上「观察与思考」（草、兔、鼠、食草昆虫、吃虫的鸟、蜘蛛、青蛙、蛇、狐、猫头鹰），箭头从被吃者指向取食者（捕食者）。
// (x, y) 是图中心，scale 1 时约 1060×1000（含名称）。照教材的排法分层：上排狐、猫头鹰、蛇，中排兔、鼠、吃虫的鸟、青蛙，下排食草昆虫、蜘蛛，草在最下面；
// 位置排过，箭头不穿过别的生物和名称。
// opts = { chain（名称数组，如 ['草', '鼠', '蛇', '猫头鹰']：只这一条食物链亮起，其余淡出）, t（0…1 循环的时刻：能量颗粒沿亮起的箭头
//          从被吃者流向取食者；不写不画）, 以及共用 opts（labels 不用：名称写在各图下方） }。
// 结构：十种生物各一组（名称同上）。另返回 links（[{ from, to, points }]，points 是箭头的折线，画布坐标）、chains（全部食物链，各一个名称数组）。
function foodWeb(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, chain = opts.chain || null, root = lifeRoot(parent);
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var on = function (a, b) { if (!chain) return true; var i = chain.indexOf(a); return i >= 0 && chain[i + 1] === b; };
  var lg = svgEl(root, 'g', {}), links = [], names = {};
  FOOD_WEB.links.forEach(function (l) {
    var A = FOOD_WEB.nodes[l[0]], B = FOOD_WEB.nodes[l[1]];
    // 箭头两端停在两张图（连同下方名称）的外框上：框按各自的大小（FOOD_WEB.size），草是一长条
    var edge = function (c, o, n) {
      var z = FOOD_WEB.size[n], dx = o[0] - c[0], dy = o[1] - c[1], bx = z[1], top = z[2], bot = z[3] + 24;
      var k = Math.min(Math.abs(bx / (dx || 1e-9)), dy < 0 ? top / -dy : bot / (dy || 1e-9));
      return [c[0] + dx * k, c[1] + dy * k];
    };
    var a = P(edge(A, B, l[0])), b = P(edge(B, A, l[1]));
    var g = svgEl(lg, 'g', {}, on(l[0], l[1]) ? '' : 'bd-dim');
    lifeArrow(g, a, b, on(l[0], l[1]) && chain ? 'bd-eco-arrow bd-eco-arrow-on' : 'bd-eco-arrow');
    links.push({ from: l[0], to: l[1], points: [a, b] });
  });
  Object.keys(FOOD_WEB.nodes).forEach(function (n) {
    var c = FOOD_WEB.nodes[n], pc = P(c), g = svgEl(root, 'g', { 'data-part': n });
    if (n === '草') {
      [-1, 0, 1].forEach(function (k) { ecoOrganism(g, pc[0] + k * 192 * s, pc[1], { name: '草', scale: s }); });   // 三丛首尾相接
    } else ecoOrganism(g, pc[0], pc[1], { name: n, scale: s * FOOD_WEB.size[n][0] });
    names[n] = svgEl(root, 'text', { x: pc[0], y: pc[1] + FOOD_WEB.size[n][3] * s, 'text-anchor': 'middle' }, 'bd-label', n);
    if (chain && chain.indexOf(n) < 0) { g.classList.add('bd-dim'); names[n].classList.add('bd-dim'); }
  });
  if (opts.t != null) links.forEach(function (l) { if (!chain || on(l.from, l.to)) bioFlow(lg, l.points, opts.t, { count: 3, cls: 'bd-eco-energy', r: 9 * Math.max(0.7, s) }); });
  var out = bioFinish(root, {}, { highlight: opts.highlight }, [x - 530 * s, y - 450 * s, x + 530 * s, y + 550 * s]);
  Object.keys(names).forEach(function (n) { names[n].classList.add('bd-bio-part'); Object.defineProperty(out.parts[n], 'label', { value: names[n] }); });
  out.links = links;
  out.chains = FOOD_WEB.chains;
  return out;
}
var FOOD_WEB = {
  nodes: { '狐': [-380, -360], '猫头鹰': [-40, -360], '蛇': [380, -360], '兔': [-430, -100], '鼠': [-200, -100], '吃虫的鸟': [40, -100],
    '青蛙': [440, -100], '食草昆虫': [60, 170], '蜘蛛': [300, 170], '草': [0, 440] },
  // [图的缩放, 半宽, 上沿, 名称基线]（相对图中心）：照教材的大小，狐约是兔的两倍，蜘蛛、食草昆虫远小于鼠和鸟
  size: { '狐': [1.15, 120, 62, 80], '猫头鹰': [0.85, 90, 88, 96], '蛇': [0.8, 76, 76, 96], '兔': [0.75, 60, 98, 84], '鼠': [0.6, 52, 46, 70],
    '吃虫的鸟': [0.75, 76, 60, 84], '青蛙': [0.62, 56, 46, 70], '食草昆虫': [0.48, 48, 48, 64], '蜘蛛': [0.42, 40, 44, 64], '草': [1, 60, 56, 96] },
  links: [['草', '兔'], ['草', '鼠'], ['草', '食草昆虫'], ['兔', '狐'], ['鼠', '狐'], ['鼠', '猫头鹰'], ['鼠', '蛇'], ['食草昆虫', '吃虫的鸟'],
    ['食草昆虫', '蜘蛛'], ['食草昆虫', '青蛙'], ['蜘蛛', '吃虫的鸟'], ['蜘蛛', '青蛙'], ['青蛙', '蛇'], ['蛇', '猫头鹰'], ['吃虫的鸟', '猫头鹰']],
  chains: [['草', '兔', '狐'], ['草', '鼠', '狐'], ['草', '鼠', '猫头鹰'], ['草', '鼠', '蛇', '猫头鹰'], ['草', '食草昆虫', '吃虫的鸟', '猫头鹰'],
    ['草', '食草昆虫', '蜘蛛', '吃虫的鸟', '猫头鹰'], ['草', '食草昆虫', '蜘蛛', '青蛙', '蛇', '猫头鹰'], ['草', '食草昆虫', '青蛙', '蛇', '猫头鹰']],
};

// 生产者、消费者和分解者的关系：人教版七上图 1-16。(x, y) 是图中心，scale 1 时约 1080×860（含名称）。
// 阳光照在生产者（带叶的枝条）上；植物被毛虫取食，毛虫被燕子捕食；三者的遗体、粪便被分解者（霉菌、细菌）分解，分解后的产物被植物吸收。
// 照教材：四个生物各垫一个圆底，名称写在圆下方，箭头横平竖直、拐角圆转，箭头旁写关系；太阳不画箭头。
// opts = { t（0…1 循环的时刻：能量颗粒从太阳进入植物，再沿「被取食」「被捕食」流动；物质颗粒沿「被分解」「被吸收」循环；不写不画）, 以及共用 opts }。
// 结构：生产者、消费者（两个，同名）、分解者。另返回 links（[{ name, kind: 'energy' | 'matter', points }]，画布坐标）。
function ecosystem(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent);
  root.classList.add('bd-rba-round');   // 焦点光圈用圆角版
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, links = [], names = [];
  var sun = P([-350, -390]), sg = svgEl(root, 'g', {}), rays = '';
  for (var i = 0; i < 12; i++) { var a = i * Math.PI / 6; rays += 'M ' + bioPt([sun[0] + Math.cos(a) * 66 * s, sun[1] + Math.sin(a) * 66 * s]) + ' L ' + bioPt([sun[0] + Math.cos(a) * 88 * s, sun[1] + Math.sin(a) * 88 * s]) + ' '; }
  svgEl(sg, 'path', { d: rays }, 'bd-eco-ray');
  svgEl(sg, 'circle', { cx: sun[0], cy: sun[1], r: 54 * s }, 'bd-eco-sun');
  // [圆心 x, y, 生物, 圆底的缩放]
  var N = { '生产者': [-409, -37, '植物', 1.15], '消费者1': [-31, -220, '毛虫', 0.75], '消费者2': [393, -158, '燕子', 1.3], '分解者': [3, 220, '分解者', 1.02] };
  var ag = svgEl(root, 'g', {});
  // [名称, 类别, 折线, 箭头上的字, 字写在第几段]
  var L = [['阳光', 'energy', [[-330, -320], [-390, -150]], ''], ['被取食', 'energy', [[-375, -146], [-375, -220], [-112, -220]], '被取食', 1],
    ['被捕食', 'energy', [[50, -220], [272, -220]], '被捕食', 0], ['被分解', 'matter', [[-288, 10], [-34, 10], [-34, 116]], '被分解', 0],
    ['被分解', 'matter', [[-31, -88], [-31, -36], [50, -36], [50, 116]], '被分解', 2], ['被分解', 'matter', [[304, -56], [304, 226], [112, 226]], '被分解', 1],
    ['被吸收', 'matter', [[-106, 226], [-409, 226], [-409, 140]], '分解后的产物被吸收', 0]];
  L.forEach(function (l) {
    var pts = l[2].map(P);
    if (l[3]) lifeArrow(ag, pts, null, 'bd-eco-arrow' + (l[1] === 'matter' ? ' bd-eco-arrow-matter' : ''), 22 * s);
    links.push({ name: l[0], kind: l[1], points: pts });
    if (l[3]) {   // 箭头上的字：横段写在上方，竖段写在右侧
      var m = l[4], p0 = pts[m], p1 = pts[m + 1], horiz = Math.abs(p1[1] - p0[1]) < 1;
      var tx = (p0[0] + p1[0]) / 2 + (horiz ? 0 : 16), ty = (p0[1] + p1[1]) / 2 + (horiz ? -16 : 10);
      svgEl(ag, 'text', { x: tx, y: ty, 'text-anchor': horiz ? 'middle' : 'start' }, 'bd-label bd-eco-arrow-text', l[3]);
    }
  });
  Object.keys(N).forEach(function (k) {
    var c = N[k], pc = P([c[0], c[1]]), n = k.replace(/\d/, ''), g = svgEl(root, 'g', { 'data-part': n }, 'bd-rba-ringed');
    lifeRing(g, pc[0], pc[1], 100 * s * c[3]);
    ecoOrganism(g, pc[0], pc[1], { name: c[2], scale: s * c[3], plate: true });
    names.push([n, svgEl(root, 'text', { x: pc[0], y: pc[1] + 100 * s * c[3] + 40 * s, 'text-anchor': 'middle' }, 'bd-label', n)]);
  });
  if (opts.t != null) links.forEach(function (l, j) { bioFlow(ag, l.points, opts.t + j * 0.13, { count: 3, cls: l.kind === 'energy' ? 'bd-eco-energy' : 'bd-eco-matter', r: 9 * Math.max(0.7, s) }); });
  var out = bioFinish(root, {}, { highlight: opts.highlight }, [x - 540 * s, y - 480 * s, x + 540 * s, y + 380 * s]);
  names.forEach(function (q) { q[1].classList.add('bd-bio-part'); if (!out.parts[q[0]].label) Object.defineProperty(out.parts[q[0]], 'label', { value: q[1] }); });
  out.links = links;
  return out;
}

// 箭头：a、b 两点的直线，或折线 a（b 为空）；末端一个实心箭头。round 是拐角的圆角半径（不写是尖角）。
function lifeArrow(g, a, b, cls, round) {
  var pts = b ? [a, b] : a, e = pts[pts.length - 1], q = pts[pts.length - 2], ang = Math.atan2(e[1] - q[1], e[0] - q[0]), c = Math.cos(ang), si = Math.sin(ang);
  var base = [e[0] - c * 18, e[1] - si * 18], line = pts.slice(0, -1).concat([base]), d = 'M ' + bioPt(line[0]);
  for (var i = 1; i < line.length; i++) {
    var p = line[i], n = line[i + 1];
    if (!round || !n) { d += ' L ' + bioPt(p); continue; }
    var u = lifeUnit(line[i - 1], p), w = lifeUnit(n, p), rr = Math.min(round, Math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]) / 2, Math.hypot(n[0] - p[0], n[1] - p[1]) / 2);
    d += ' L ' + bioPt([p[0] + u[0] * rr, p[1] + u[1] * rr]) + ' Q ' + bioPt(p) + ' ' + bioPt([p[0] + w[0] * rr, p[1] + w[1] * rr]);
  }
  svgEl(g, 'path', { d: d }, cls);
  svgEl(g, 'path', { d: bioPoly([e, [base[0] + si * 11, base[1] - c * 11], [base[0] - si * 11, base[1] + c * 11]]) + ' Z' }, cls + ' bd-eco-head');
}

function lifeUnit(a, p) { var l = Math.hypot(a[0] - p[0], a[1] - p[1]) || 1; return [(a[0] - p[0]) / l, (a[1] - p[1]) / l]; }

// —— 本组公用 ——

// 圆底的焦点光圈：和圆底同心的两道圈（里白外橙，宽度同焦点滤镜），只在组带 bd-bio-focus 时显示；组要加类 bd-rba-ringed 关掉滤镜
function lifeRing(g, cx, cy, r) {
  svgEl(g, 'circle', { cx: cx, cy: cy, r: r + 6.5 }, 'bd-rba-ring bd-rba-ring-out');
  svgEl(g, 'circle', { cx: cx, cy: cy, r: r + 2 }, 'bd-rba-ring bd-rba-ring-gap');
}

// 名称排在图的上方或下方，竖直引线（教材鱼的外形图这样标）。up 里的名称放上方，其余放下方；labels 是名称数组时只标这几个。
// 和 callouts 一样：hidden 的名称换成空白框，highlight 的名称加荧光底；名称组登记成结构的 label。
function lifeVLabels(root, parts, box, opts, up) {
  var only = Array.isArray(opts.labels) ? opts.labels : null, hl = opts.highlight || [], hid = opts.hidden || [];
  Object.keys(parts).forEach(function (n) {
    if (only && only.indexOf(n) < 0) return;
    var a = parts[n].anchor, top = up.indexOf(n) >= 0, ty = top ? box[1] - 22 : box[3] + 52;
    var focus = hl.indexOf(n) >= 0, blank = hid.indexOf(n) >= 0;
    var g = svgEl(root, 'g', { 'data-part': n }, 'bd-callout bd-bio-part' + (focus ? ' bd-callout-focus bd-bio-focus' : ''));
    var d = 'M ' + bioPt(a) + ' V ' + bioR(top ? ty + (blank ? 20 : 18) : ty - (blank ? 40 : 42));
    svgEl(g, 'path', { d: d }, 'bd-callout-halo');
    svgEl(g, 'path', { d: d }, 'bd-callout-line');
    svgEl(g, 'circle', { cx: a[0], cy: a[1], r: 6 }, 'bd-callout-dot');
    if (blank) svgEl(g, 'rect', { x: a[0] - 48, y: ty - 34, width: 96, height: 48, rx: 8 }, 'bd-callout-blank');
    else {
      var tag = focus ? svgEl(g, 'rect', { y: ty - 37, height: 52, rx: 8 }, 'bd-callout-tag') : null;
      var t = svgEl(g, 'text', { x: a[0], y: ty, 'text-anchor': 'middle' }, 'bd-label', n);
      if (tag) { var w = textWidth(t, 32 * n.length) + 24; tag.setAttribute('x', a[0] - w / 2); tag.setAttribute('width', w); }
    }
    Object.defineProperty(parts[n], 'label', { value: g });
  });
}

// 结构图的根组；先放共用渐变和焦点光圈滤镜（不经过 art() 的图也要）
function lifeRoot(parent) {
  artDefs(parent);
  return svgEl(parent, 'g', {}, 'bd-bio');
}

// 裁成圆：clip 是半径（以 (x, y) 为心）或 [cx, cy, r]（画布坐标）。返回画图形的组；clip 为空时就是 root。
function lifeClip(root, clip, x, y) {
  if (!clip) return root;
  var c = typeof clip === 'number' ? [x, y, clip] : clip, id = bioUid('bd-bio-clip');
  svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: c[0], cy: c[1], r: c[2] });
  return svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
}
function lifeClipBox(clip, x, y) {
  var c = typeof clip === 'number' ? [x, y, clip] : clip;
  return [c[0] - c[2], c[1] - c[2], c[0] + c[2], c[1] + c[2]];
}
