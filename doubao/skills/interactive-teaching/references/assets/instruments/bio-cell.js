// @requires instruments/biology.js instruments/lab.js
/* 器材 · 生物（细胞与分类）：cellDivision（细胞分裂），protist（草履虫、眼虫、变形虫），microscopeView（显微镜视野里的物像），
 * slidePrep（临时装片的制作），petriDish（培养皿与菌落），taxonomyLadder（生物分类等级），evolutionTree（生物进化树）。
 * 依赖 biology.js 的 bioFinish、plantFinish、bioCurve、bioPoly 等，lab.js 的 dropper；结构图接口与 cell、heart 相同（见 biology.js 开头）。 */

// —— 本文件公用的几何 ——

// 圆角矩形：左边两个角半径 rl，右边两个角半径 rr。返回路径。
function bcellRect(x0, y0, x1, y1, rl, rr) {
  var r = function (v) { return bioR(v); };
  return 'M ' + r(x0 + rl) + ' ' + r(y0) + ' H ' + r(x1 - rr) + (rr ? ' A ' + rr + ' ' + rr + ' 0 0 1 ' + r(x1) + ' ' + r(y0 + rr) : '') +
    ' V ' + r(y1 - rr) + (rr ? ' A ' + rr + ' ' + rr + ' 0 0 1 ' + r(x1 - rr) + ' ' + r(y1) : '') +
    ' H ' + r(x0 + rl) + (rl ? ' A ' + rl + ' ' + rl + ' 0 0 1 ' + r(x0) + ' ' + r(y1 - rl) : '') +
    ' V ' + r(y0 + rl) + (rl ? ' A ' + rl + ' ' + rl + ' 0 0 1 ' + r(x0 + rl) + ' ' + r(y0) : '') + ' Z';
}

// 两个左右并排、中间相接的圆角矩形的外轮廓：外侧四角半径 r，相接处上下各凹进一个半径 rj 的缺口（rj 为 0 时就是一个圆角矩形）。
function bcellPair(x0, y0, x1, y1, r, rj) {
  var m = (x0 + x1) / 2, R = bioR;
  if (rj < 0.5) return bcellRect(x0, y0, x1, y1, r, r);
  return 'M ' + R(x0 + r) + ' ' + R(y0) + ' H ' + R(m - rj) + ' A ' + rj + ' ' + rj + ' 0 0 1 ' + R(m) + ' ' + R(y0 + rj) +
    ' A ' + rj + ' ' + rj + ' 0 0 1 ' + R(m + rj) + ' ' + R(y0) + ' H ' + R(x1 - r) + ' A ' + r + ' ' + r + ' 0 0 1 ' + R(x1) + ' ' + R(y0 + r) +
    ' V ' + R(y1 - r) + ' A ' + r + ' ' + r + ' 0 0 1 ' + R(x1 - r) + ' ' + R(y1) + ' H ' + R(m + rj) +
    ' A ' + rj + ' ' + rj + ' 0 0 1 ' + R(m) + ' ' + R(y1 - rj) + ' A ' + rj + ' ' + rj + ' 0 0 1 ' + R(m - rj) + ' ' + R(y1) +
    ' H ' + R(x0 + r) + ' A ' + r + ' ' + r + ' 0 0 1 ' + R(x0) + ' ' + R(y1 - r) + ' V ' + R(y0 + r) + ' A ' + r + ' ' + r + ' 0 0 1 ' + R(x0 + r) + ' ' + R(y0) + ' Z';
}

// 一个圆缢裂成两个：两个半径 R 的圆心在 (±d, 0)，中间用两段与两圆相切的圆弧连成一条光滑的腰。
// d 为 0 是一个圆，d ≥ R 是两个分开（或相切）的圆。返回点列的数组（一个或两个闭合轮廓），ry 是纵向压扁的比例（画椭圆形的细胞核）。
function bcellPinch(R, d, ry) {
  ry = ry || 1;
  var circ = function (cx) { var p = []; for (var i = 0; i < 72; i++) { var a = i / 72 * Math.PI * 2; p.push([cx + R * Math.cos(a), R * Math.sin(a) * ry]); } return p; };
  if (d < 0.5) return [circ(0)];
  if (d >= R - 0.5) return [circ(-d), circ(d)];
  var h = Math.sqrt(R * R - d * d), n = h + (R - h) * 0.5 * (1 - d / R);   // 腰的半宽 n 比两圆交点高 h 宽一些
  var f = (d * d + n * n - R * R) / (2 * (R - n)), yc = n + f;              // 腰上圆弧的半径 f、圆心 (0, ±yc)
  var aT = Math.atan2(yc, -d), T = [d + R * Math.cos(aT), R * Math.sin(aT)], beta = Math.atan2(T[1] - yc, T[0]);
  var half = [], i, k;
  for (k = 0; k <= 8; k++) { var b = -Math.PI / 2 + (beta + Math.PI / 2) * k / 8; half.push([f * Math.cos(b), yc + f * Math.sin(b)]); }
  for (k = 1; k < 48; k++) { var a = aT - 2 * aT * k / 48; half.push([d + R * Math.cos(a), R * Math.sin(a)]); }
  for (k = 0; k <= 8; k++) { var c = -beta + (Math.PI / 2 + beta) * k / 8; half.push([f * Math.cos(c), -yc + f * Math.sin(c)]); }
  var all = half.slice();
  for (i = half.length - 2; i > 0; i--) all.push([-half[i][0], half[i][1]]);
  return [all.map(function (p) { return [p[0], p[1] * ry]; })];
}
function bcellShape(list, dx, dy) {
  return list.map(function (pts) { return bioPoly(pts.map(function (p) { return [p[0] + (dx || 0), p[1] + (dy || 0)]; })) + ' Z'; }).join(' ');
}
function bcellClamp(v, lo, hi) { v = +v; return isFinite(v) ? Math.max(lo, Math.min(hi, v)) : lo; }
function bcellStep(t, a, b) { var u = bcellClamp((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); }
// 局部坐标 → 画布坐标：先缩放 s、再转 rot 度、再平移到 (x, y)
function bcellMap(x, y, s, rot) {
  var c = Math.cos((rot || 0) * Math.PI / 180), si = Math.sin((rot || 0) * Math.PI / 180);
  return function (p) { return [x + (p[0] * c - p[1] * si) * s, y + (p[0] * si + p[1] * c) * s]; };
}
function bcellAnchors(A, P) { var o = {}; for (var k in A) o[k] = P(A[k]); return o; }
// 去掉没画进东西的结构组（视野里没有白细胞、培养基上还没长菌落），免得给它标名称
function bcellPrune(root) { [].forEach.call(root.querySelectorAll('[data-part]'), function (g) { if (!g.childNodes.length) g.parentNode.removeChild(g); }); }
// 高亮时贴着外形的一圈细橙边：把组里的图形复制一份垫在最下层，平时不显示；组加上 .bd-bio-focus 时只显示这一圈，不用共用的方形光圈和白底。
// only 是要描边的那几个元素（不写时整组都描），也可以是函数 only(圈组)，自己往圈组里画描边的形状；w 是橙边的总宽（默认 9，比结构自己的墨线宽 6 左右，露在外面约 3）
function bcellRing(g, only, w) {
  var r = svgEl(g, 'g', w ? { style: 'stroke-width: ' + w + 'px' } : {}, 'bd-bcell-ring');
  if (typeof only === 'function') only(r);
  else (only || [].slice.call(g.childNodes)).forEach(function (c) {
    if (c === r || c.nodeName === 'text') return;
    var q = c.cloneNode(true);
    [q].concat([].slice.call(q.querySelectorAll ? q.querySelectorAll('*') : [])).forEach(function (e) { if (e.removeAttribute) e.removeAttribute('style'); });
    [].forEach.call(q.querySelectorAll ? q.querySelectorAll('text') : [], function (e) { e.parentNode.removeChild(e); });
    r.appendChild(q);
  });
  g.insertBefore(r, g.firstChild);
  g.classList.add('bd-bcell-ringed');
  return r;
}

// 一条染色单体：中心 (cx, cy)、长 L、粗 w 的圆头长条；bend 不为 0 时上下两端向 bend 一侧弯开，两条姐妹染色单体只在中间（着丝点）相连
function bcellChromatid(cx, cy, L, w, bend) {
  var h = L / 2 - w / 2, n = 8, left = [], right = [], i;
  var mid = function (v) { return cx + bend * (v / h) * (v / h); };
  for (i = 0; i <= n; i++) {
    var v = -h + 2 * h * i / n, dx = 2 * bend * v / (h * h), len = Math.sqrt(1 + dx * dx), nx = 1 / len, ny = -dx / len;
    left.push([mid(v) - nx * w / 2, cy + v - ny * w / 2]); right.push([mid(v) + nx * w / 2, cy + v + ny * w / 2]);
  }
  var r = w / 2, P = function (p) { return bioR(p[0]) + ' ' + bioR(p[1]); };
  var d = 'M ' + P(left[0]) + ' A ' + r + ' ' + r + ' 0 0 1 ' + P(right[0]);
  for (i = 1; i <= n; i++) d += ' L ' + P(right[i]);
  d += ' A ' + r + ' ' + r + ' 0 0 1 ' + P(left[n]);
  for (i = n - 1; i >= 0; i--) d += ' L ' + P(left[i]);
  return d + ' Z';
}

// 细胞分裂：人教版七上图 2-10（植物细胞分裂过程示意图）。(x, y) 是细胞中心。
// opts = { type: 'plant'（默认）| 'animal', t（0…1 分裂进度）, chromosomes（染色体条数，默认 0 不画；画时细胞核放大，看得清复制和平分）, 以及共用 opts }。
// 进度：0–0.15 分裂前；0.15–0.5 细胞核由一个分成两个（细胞同时长大）；植物 0.45–0.85 在原来的细胞中央先出现分界（虚线），再由中间向两端形成新的细胞膜和细胞壁，
// 0.85–1 两个新细胞的角变圆；动物 0.5–1 细胞膜从中部向内凹陷，缢裂成两个细胞。染色体 0.05–0.16 复制成两份（同色的两条姐妹染色单体并排相连），排到细胞核中央后分开，平均进入两个新细胞核，颜色一一对应。
// scale 1 时植物细胞由 300×238 长到 400×254（分裂后每个新细胞 200 宽），动物细胞由直径 300 分成两个直径约 212 的细胞。
// 结构：植物 细胞壁、细胞膜、细胞质、细胞核；动物 细胞膜、细胞质、细胞核；chromosomes 时加染色体。另返回 stage（'分裂前' / '细胞核分裂' / '形成新的细胞膜和细胞壁' / '细胞膜向内凹陷' / '分裂成两个细胞'）。
function cellDivision(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, plant = opts.type !== 'animal', t = bcellClamp(opts.t || 0, 0, 1), nch = Math.round(bcellClamp(opts.chromosomes || 0, 0, 8));
  var root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var A = {}, box, k;
  var un = bcellStep(t, 0.15, 0.5);                       // 细胞核分裂的进度
  var big = nch > 0, rowsN = Math.ceil(nch / 4), nR = big ? 72 + 12 * (rowsN - 1) : 46, nry = big ? 0.82 : 0.7;
  if (plant) {
    var gw = bcellStep(t, 0, 0.85), w = 300 + 100 * gw, h = 238 + 16 * gw, x0 = -w / 2, x1 = w / 2, y0 = -h / 2, y1 = h / 2;
    var wt = 12, r = 30, ri = r - wt, pt = 18, done = t >= 0.85, rj = done ? 16 * bcellStep(t, 0.85, 1) : 0;
    var plate = bcellStep(t, 0.6, 0.85), dash = bcellStep(t, 0.45, 0.6), rc = Math.max(0.1, rj * 0.6);
    var inner = done ? [bcellRect(x0 + wt, y0 + wt, -pt / 2, y1 - wt, ri, rc), bcellRect(pt / 2, y0 + wt, x1 - wt, y1 - wt, rc, ri)]
      : [bcellRect(x0 + wt, y0 + wt, x1 - wt, y1 - wt, ri, ri)];
    // 细胞膜贴着细胞壁的内侧：墨线、黄色膜带、墨线，和动物细胞的画法相同
    var memb = done ? [bcellRect(x0 + wt + 3, y0 + wt + 3, -pt / 2 - 3, y1 - wt - 3, ri - 3, Math.max(0.1, rc - 3)), bcellRect(pt / 2 + 3, y0 + wt + 3, x1 - wt - 3, y1 - wt - 3, Math.max(0.1, rc - 3), ri - 3)]
      : [bcellRect(x0 + wt + 3, y0 + wt + 3, x1 - wt - 3, y1 - wt - 3, ri - 3, ri - 3)];
    var wg = svgEl(g, 'g', { 'data-part': '细胞壁' });
    svgEl(wg, 'path', { d: bcellPair(x0, y0, x1, y1, r, rj) }, 'bd-bcell-wall');
    // 两个新细胞的细胞壁相接处：一条分界线从上面的凹口贯通到下面的凹口
    if (done) svgEl(wg, 'path', { d: 'M 0 ' + bioR(y0 + rj) + ' V ' + bioR(y1 - rj) }, 'bd-bcell-wall-line');
    var qg = svgEl(g, 'g', { 'data-part': '细胞质' });
    inner.forEach(function (d) { svgEl(qg, 'path', { d: d }, 'bd-bcell-cyto'); });
    if (!done && dash > 0 && plate < 1) svgEl(g, 'path', { d: 'M 0 ' + (y0 + wt + 6) + ' V ' + (y1 - wt - 6), opacity: bioR(dash) }, 'bd-bcell-split');
    var mg = svgEl(g, 'g', { 'data-part': '细胞膜' });
    var md = memb.join(' ');
    svgEl(mg, 'path', { d: md }, 'bd-bio-hit');
    svgEl(mg, 'path', { d: md }, 'bd-bcell-membrane-ink');
    svgEl(mg, 'path', { d: md }, 'bd-bcell-membrane');
    if (!done && plate > 0) {
      // 新的细胞壁和两侧的细胞膜一起从中间向上下两端长：两端是半圆，长到细胞壁时两个新细胞分开
      var hw = pt / 2 + 3, ph = Math.max(hw, (h / 2 - wt) * plate), cap = 'M ' + (-hw) + ' ' + bioR(-ph + hw) + ' A ' + hw + ' ' + hw + ' 0 0 1 ' + hw + ' ' + bioR(-ph + hw) +
        ' V ' + bioR(ph - hw) + ' A ' + hw + ' ' + hw + ' 0 0 1 ' + (-hw) + ' ' + bioR(ph - hw) + ' Z';
      svgEl(svgEl(g, 'g', { 'data-part': '细胞壁' }), 'path', { d: cap }, 'bd-bcell-wall-plate');
      var pm = svgEl(g, 'g', { 'data-part': '细胞膜' });
      svgEl(pm, 'path', { d: cap }, 'bd-bcell-membrane-ink');
      svgEl(pm, 'path', { d: cap }, 'bd-bcell-membrane');
    }
    A['细胞壁'] = [x1 - wt / 2, y1 - 40]; A['细胞壁.左'] = [x0 + wt / 2, y1 - 40];
    A['细胞膜'] = [x1 - wt - 3, y0 + 46]; A['细胞膜.左'] = [x0 + wt + 3, y0 + 46];
    A['细胞质'] = [x1 - wt - 30, y0 + 90 - 10 * un]; A['细胞质.左'] = [x0 + wt + 30, y0 + 90];
    var cx = (w / 4) * un;
    box = [x0, y0, x1, y1];
  } else {
    var um = bcellStep(t, 0.5, 1), Rm = 150 * (1 - 0.293 * um), dm = Rm * um;
    var outl = bcellPinch(Rm, dm), od = bcellShape(outl);
    var qg2 = svgEl(g, 'g', { 'data-part': '细胞质' });
    svgEl(qg2, 'path', { d: od }, 'bd-bcell-cyto-animal');
    var mg2 = svgEl(g, 'g', { 'data-part': '细胞膜' });
    svgEl(mg2, 'path', { d: od }, 'bd-bio-hit');
    svgEl(mg2, 'path', { d: od }, 'bd-bcell-membrane-ink');
    svgEl(mg2, 'path', { d: od }, 'bd-bcell-membrane');
    var far = dm + Rm;
    A['细胞膜'] = [dm + Rm * Math.cos(0.6), -Rm * Math.sin(0.6)];
    A['细胞膜.左'] = [-dm - Rm * Math.cos(0.6), -Rm * Math.sin(0.6)];
    A['细胞质'] = [dm + Rm * 0.55, Rm * 0.45]; A['细胞质.左'] = [-dm - Rm * 0.55, Rm * 0.45];
    cx = Math.max(dm, 75 * un);
    box = [-far, -150, far, 150];
  }
  // 细胞核：一个 → 缢裂 → 两个，每个新细胞中央一个
  var dR = nR * (1 - 0.2 * un), dd = un * cx, ng = svgEl(g, 'g', { 'data-part': '细胞核' });
  var nShape = bcellPinch(dR, dd, nry);
  svgEl(ng, 'path', { d: bcellShape(nShape) }, 'bd-bcell-nucleus');
  A['细胞核'] = [dd + dR * 0.5, -dR * nry * 0.4]; A['细胞核.左'] = [-dd - dR * 0.5, -dR * nry * 0.4];
  if (big) {
    // 染色体：复制前一行（最多 4 条一行）竖着排开；0.05–0.16 复制，同色的两条姐妹染色单体并排、在着丝点处相连；
    // 0.14–0.24 各对排到细胞核中央的一列，0.24 起两条单体分别向左右两个新细胞核移动，不会和别的染色体交错；0.3–0.45 在新细胞核里重新排成一行
    var cg = svgEl(g, 'g', { 'data-part': '染色体' }), L = rowsN > 1 ? 10 : 20, cw = rowsN > 1 ? 5 : 6, pitch = L + (rowsN > 1 ? 5 : 6);
    var dup = bcellStep(t, 0.05, 0.16), gather = bcellStep(t, 0.14, 0.24) * (1 - bcellStep(t, 0.3, 0.45)), part = t >= 0.24;
    // 先上下错开、再左右靠拢（散开时反过来），移动途中各对不会互相压住
    var gy = bcellStep(gather, 0, 0.7), gx = bcellStep(gather, 0.3, 1), sc = 1 - 0.2 * un;
    for (k = 0; k < nch; k++) {
      var col = k % 4, row = Math.floor(k / 4), per = Math.min(4, nch - row * 4);
      var rx = (col - (per - 1) / 2) * 26 * sc, ry = (row - (rowsN - 1) / 2) * (L + 16) * sc;
      var px = rx * (1 - gx), py = ry + ((k - (nch - 1) / 2) * pitch * sc - ry) * gy;
      [-1, 1].forEach(function (side) {
        if (dup <= 0 && side > 0) return;
        var ox = dup > 0 ? side * (part ? Math.max(cw / 2, dd) : cw / 2 * dup) : 0, bend = dup > 0 && (!part || dd < 10) ? side * 2.5 * dup : 0;
        svgEl(cg, 'path', { d: bcellChromatid(ox + px, py, L, cw, bend) }, 'bd-bcell-chromo bd-bcell-chromo-' + (k % 4 + 1));
      });
    }
    bcellRing(cg, null, 6);   // 染色体细，橙边也细一些
    A['染色体'] = [dd + (Math.min(4, nch) - 1) / 2 * 26 * (1 - 0.2 * un) * (1 - gx) + 4, -L / 2 * (1 - gy)];
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var o = bioWith(opts, { elbow: true });
  if (opts.labels === true) o.labels = 'right';
  var out = bioFinish(root, bcellAnchors(A, P), o, [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s]);
  out.stage = t < 0.15 ? '分裂前' : t < 0.5 ? '细胞核分裂' : t < 1 ? (plant ? '形成新的细胞膜和细胞壁' : '细胞膜向内凹陷') : '分裂成两个细胞';
  return out;
}

// 单细胞生物：人教版七上图 2-20（草履虫的结构示意图）、「想一想，议一议」眼虫图、图 2-19 变形虫；苏教版八上图 17-9（伪足）。
// (x, y) 是虫体中心。opts = { type: 'paramecium'（草履虫，默认）| 'euglena'（眼虫）| 'amoeba'（变形虫）,
//          t（时刻，每增加 1：纤毛摆动 2 次、食物泡沿细胞质绕一圈、伸缩泡收缩 1 次；变形虫 t 在 0…1 之间时伪足伸出的长短）,
//          slide（'salt' | 'broth'：画练习 3 的两块载玻片之一，两滴连通的培养液，右滴边缘放食盐或肉汁；t 0…1 是草履虫移动的进度）, 以及共用 opts }。
// 草履虫照教材斜放：前端在左下，后端在右上，scale 1 时约 560×640。结构：纤毛、表膜、口沟、食物泡、伸缩泡、收集管、大核、小核、胞肛、细胞质；组：细胞核（大核、小核）。
// labels 为 true 时：食物泡、口沟、纤毛在左侧（同教材），胞肛在右侧（教材放左侧，引线要横穿虫体前端），其余在右侧，「细胞核」用大括号归组。
// 眼虫：前端在右上、鞭毛从前端伸出，约 490×550。结构：鞭毛、伸缩泡、表膜、眼点、叶绿体、线粒体、细胞核（按教材鞭毛在左侧，其余在右侧）。
// 变形虫：约 480×330，四条指状伪足，右边一条随 t 伸长。结构：伪足、细胞核、食物泡。
// slide 时约 640×200，另返回 toward（草履虫移动的方向：'left' 离开食盐 / 'right' 游向肉汁）、cells（各草履虫的画布坐标）。
function protist(parent, x, y, opts) {
  opts = opts || {};
  if (opts.slide === 'salt' || opts.slide === 'broth') return bcellSlideTest(parent, x, y, opts);
  var s = opts.scale || 1, type = opts.type === 'euglena' || opts.type === 'amoeba' ? opts.type : 'paramecium';
  var t = +opts.t || 0, root = lifeRoot(parent);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var D = { paramecium: bcellParamecium, euglena: bcellEuglena, amoeba: bcellAmoeba }[type](g, t);
  [].forEach.call(g.querySelectorAll('[data-part]'), function (q) {   // 小的结构高亮时贴着外形描一圈细橙边
    if (['表膜', '纤毛', '鞭毛', '伪足', '细胞质'].indexOf(q.getAttribute('data-part')) < 0) bcellRing(q);
  });
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, b = D.box;
  var o = bioWith(opts, { elbow: true, sides: D.sides });
  return plantFinish(root, bcellAnchors(D.A, P), o, [x + b[0] * s, y + b[1] * s, x + b[2] * s, y + b[3] * s], x + (D.mid || 0) * s, D.groups, D.braced);
}

// 教材图上量的点（像素）换成以 (cx, cy) 为心、乘 k 的局部坐标
function bcellFig(pts, cx, cy, k) { return pts.map(function (p) { return [bioR((p[0] - cx) * k), bioR((p[1] - cy) * k)]; }); }

// 沿闭合外形等距排一圈纤毛：每根从墨线外起、长 len，按外法线方向，再随时刻 t 摆动（相邻纤毛依次落后，成波浪）
function bcellCilia(parent, pts, len, step, t, cls) {
  var line = bioMeasure(bioSample(pts, true, 8)), n = Math.round(line.len / step), d = '', c = [0, 0];
  pts.forEach(function (p) { c[0] += p[0] / pts.length; c[1] += p[1] / pts.length; });
  for (var i = 0; i < n; i++) {
    var q = bioAt(line, i / n), nx = -Math.sin(q.angle), ny = Math.cos(q.angle);
    if (nx * (q.p[0] - c[0]) + ny * (q.p[1] - c[1]) < 0) { nx = -nx; ny = -ny; }
    var a = 0.38 * Math.sin(2 * Math.PI * (2 * t - i / 14)), ca = Math.cos(a), sa = Math.sin(a);
    var ux = nx * ca - ny * sa, uy = nx * sa + ny * ca, b0 = [q.p[0] + nx * 3, q.p[1] + ny * 3];
    d += 'M ' + bioPt(b0) + ' L ' + bioPt([b0[0] + ux * len, b0[1] + uy * len]) + ' ';
  }
  return svgEl(parent, 'path', { d: d }, cls);
}

// 食物泡：圆泡里规则排着几个被吞进的细菌（小点）；k 是消化的程度，越往后点越少
function bcellFoodVac(parent, c, r, k) {
  svgEl(parent, 'circle', { cx: bioR(c[0]), cy: bioR(c[1]), r: bioR(r) }, 'bd-bcell-foodvac');
  var n = Math.max(1, Math.round(5 - 3 * (k || 0))), d = '';
  var spots = [[0, 0], [-0.42, -0.3], [0.42, -0.3], [-0.42, 0.34], [0.42, 0.34]];
  for (var i = 0; i < n; i++) d += 'M ' + bioPt([c[0] + spots[i][0] * r, c[1] + spots[i][1] * r]) + ' h 0.1 ';
  svgEl(parent, 'path', { d: d, style: 'stroke-width: ' + bioR(r * 0.26) + 'px' }, 'bd-bcell-bacteria');
}

// 伸缩泡和周围的收集管：n 条细长、向外渐尖的收集管等角排开，围着中央的泡；pulse 0…1 是收缩的程度（1 时泡最小、收集管最胀）
function bcellVacuole(gv, gc, c, r, len, n, rot, pulse) {
  var R = r * (1 - 0.45 * pulse), w = 2.6 + 1.6 * pulse, d = '';
  for (var i = 0; i < n; i++) {
    var a = (rot + i * 360 / n) * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), b = R - 1, e = R + len;
    var p = function (along, side) { return bioPt([c[0] + ca * along - sa * side, c[1] + sa * along + ca * side]); };
    d += 'M ' + p(b, -w) + ' L ' + p(e - 2, -0.8) + ' Q ' + p(e + 1, 0) + ' ' + p(e - 2, 0.8) + ' L ' + p(b, w) + ' Z ';
  }
  svgEl(gc, 'path', { d: d }, 'bd-bcell-canal');
  svgEl(gv, 'circle', { cx: bioR(c[0]), cy: bioR(c[1]), r: bioR(R) }, 'bd-bcell-cvac');
}
function bcellPulse(t, o) { var v = (((t + o) % 1) + 1) % 1; return v < 0.5 ? v * 2 : 2 - v * 2; }

// 草履虫：外形和各结构按图 2-20 量点（图上像素，k = 0.6），纤毛按外形算
function bcellParamecium(g, t) {
  var k = 0.6, F = function (pts) { return bcellFig(pts, 625, 585, k); }, A = {}, i;
  // 外形：口沟处体表向里凹进一块（下唇 505,512 到上唇 628,318 之间）
  var body = F([[1000, 62], [1060, 75], [1085, 112], [1082, 172], [1066, 246], [1040, 322], [1002, 415], [960, 505], [905, 595], [835, 672], [748, 745],
    [668, 815], [600, 885], [535, 950], [470, 1010], [400, 1060], [330, 1095], [258, 1108], [200, 1094], [168, 1052], [163, 990], [182, 905], [220, 820],
    [272, 742], [330, 668], [385, 598], [445, 548], [505, 512], [542, 492], [576, 464], [600, 428], [612, 388], [616, 352], [628, 318], [652, 282], [702, 210],
    [762, 148], [832, 100], [910, 70]]);
  var bd = bioCurve(body, true), cg = svgEl(g, 'g', { 'data-part': '纤毛' });
  bcellCilia(cg, body, 17, 9, t, 'bd-bcell-cilia');
  A['纤毛'] = F([[366, 580]])[0];
  var qg = svgEl(g, 'g', { 'data-part': '细胞质' });
  svgEl(qg, 'path', { d: bd }, 'bd-bcell-para');
  A['细胞质'] = F([[975, 352]])[0];
  // 口沟：从体表的凹口斜向里伸成漏斗，末端是胞咽，那里正在形成一个食物泡
  var og = svgEl(g, 'g', { 'data-part': '口沟' });
  var upper = F([[616, 352], [680, 330], [742, 312], [790, 302]]), lower = F([[792, 322], [735, 352], [668, 398], [608, 440], [576, 464]]);
  var rim = F([[576, 464], [600, 428], [612, 388], [616, 352]]), end = F([[806, 312]])[0];
  var gd = bioCurve(rim, false) + ' ' + bioCurve(upper, false).replace('M', 'L') + ' Q ' + bioPt(end) + ' ' + bioPt(lower[0]) + ' ' + bioCurve(lower, false).replace('M', 'L') + ' Z';
  svgEl(og, 'path', { d: gd }, 'bd-bcell-groove');
  // 口沟下沿的一排纤毛：等距排开，伸向沟里
  var ll = bioMeasure(bioSample(lower, false, 8)), gl = '';
  for (i = 1; i <= 7; i++) {
    var q = bioAt(ll, 0.08 + 0.8 * i / 8), nx = -Math.sin(q.angle), ny = Math.cos(q.angle);
    gl += 'M ' + bioPt([q.p[0] + nx * 3, q.p[1] + ny * 3]) + ' l ' + bioR(nx * 10) + ' ' + bioR(ny * 10) + ' ';
  }
  svgEl(og, 'path', { d: gl }, 'bd-bcell-groove-cilia');
  A['口沟'] = F([[640, 400]])[0];
  // 食物泡：在胞咽末端形成，随细胞质环流（绕开细胞核和伸缩泡），越往后越小、细菌越少
  var fg = svgEl(g, 'g', { 'data-part': '食物泡' });
  var loop = [], lc = [590, 680], la = [-0.59, 0.81], lp = [0.81, 0.59];   // 沿虫体长轴的一个长圈：半长 260、半宽 75（图上像素）
  for (i = 0; i < 12; i++) { var th = i / 12 * Math.PI * 2; loop.push([lc[0] + la[0] * 260 * Math.cos(th) + lp[0] * 75 * Math.sin(th), lc[1] + la[1] * 260 * Math.cos(th) + lp[1] * 75 * Math.sin(th)]); }
  loop = F(loop);
  var lm = bioMeasure(bioSample(loop, true, 6));
  for (i = 0; i < 6; i++) { var uu = (((i / 6 + 1 / 12 + t) % 1) + 1) % 1; bcellFoodVac(fg, bioAt(lm, uu).p, 15 - 5 * uu, uu); }
  var fv = F([[830, 296]])[0];
  bcellFoodVac(fg, fv, 15, 0);
  A['食物泡'] = fv;
  // 伸缩泡（前后各一个）和收集管：两个轮流收缩
  var vg = svgEl(g, 'g', { 'data-part': '伸缩泡' }), kg = svgEl(g, 'g', { 'data-part': '收集管' });
  var cv1 = F([[335, 962]])[0], cv2 = F([[885, 168]])[0];
  bcellVacuole(vg, kg, cv1, 10, 30, 8, -67.5, bcellPulse(t, 0));
  bcellVacuole(vg, kg, cv2, 10, 28, 8, 0, bcellPulse(t, 0.5));
  A['伸缩泡'] = cv1; A['收集管'] = [cv1[0] + 26 * Math.cos(-67.5 * Math.PI / 180), cv1[1] + 26 * Math.sin(-67.5 * Math.PI / 180)];
  // 细胞核：光滑的豆形大核，左右对称，凹口朝左下，小核贴在凹口里
  // 豆形：半长 na、半宽 nb 的椭圆，在 +y 一侧正中向里凹进 0.32 nb（左右对称的平滑凹口）；再转 rot 度，凹口朝左
  var nc = F([[850, 532]])[0], na = 46, nb = 32, rot = 80, ng = svgEl(g, 'g', { 'data-part': '大核' }), kp = [];
  for (i = 0; i < 48; i++) {
    var th2 = i / 48 * Math.PI * 2, er = na * nb / Math.hypot(nb * Math.cos(th2), na * Math.sin(th2)), dth = Math.atan2(Math.sin(th2 - Math.PI / 2), Math.cos(th2 - Math.PI / 2));
    er *= 1 - 0.32 * Math.exp(-dth * dth / (2 * 0.42 * 0.42));
    kp.push([er * Math.cos(th2), er * Math.sin(th2)]);
  }
  svgEl(ng, 'path', { d: bioCurve(kp, true), transform: 'translate(' + bioPt(nc) + ') rotate(' + rot + ')' }, 'bd-bcell-nucleus');
  var ra = rot * Math.PI / 180, mdir = [-Math.sin(ra), Math.cos(ra)], mc = [bioR(nc[0] + mdir[0] * (nb * 0.68 + 11)), bioR(nc[1] + mdir[1] * (nb * 0.68 + 11))];
  var mg = svgEl(g, 'g', { 'data-part': '小核' });
  svgEl(mg, 'circle', { cx: mc[0], cy: mc[1], r: 13 }, 'bd-bcell-micro');
  A['大核'] = [nc[0] + 14, nc[1] - 10]; A['小核'] = mc;
  // 表膜：外形的墨线里压一道绿
  var mg2 = svgEl(g, 'g', { 'data-part': '表膜' });
  svgEl(mg2, 'path', { d: bd }, 'bd-bio-hit');
  svgEl(mg2, 'path', { d: bd, style: 'stroke-width: 10px' }, 'bd-ink');
  svgEl(mg2, 'path', { d: bd }, 'bd-bcell-pellicle');
  // 胞肛：后端右缘表膜上的一个小孔，一粒残渣正从这里排出
  var pg = svgEl(g, 'g', { 'data-part': '胞肛' }), cp = F([[1072, 214]])[0];
  svgEl(pg, 'path', { d: 'M ' + bioPt([cp[0] - 9, cp[1] - 9]) + ' Q ' + bioPt([cp[0] - 14, cp[1]]) + ' ' + bioPt([cp[0] - 9, cp[1] + 9]) + ' L ' + bioPt([cp[0] + 3, cp[1] + 7]) + ' L ' + bioPt([cp[0] + 3, cp[1] - 7]) + ' Z' }, 'bd-bcell-anus');
  svgEl(pg, 'circle', { cx: bioR(cp[0] + 12), cy: bioR(cp[1] - 1), r: 6 }, 'bd-bcell-waste');
  A['胞肛'] = cp;
  A['表膜'] = F([[748, 745]])[0];
  return { A: A, box: [-290, -330, 290, 330], mid: 0,
    sides: { '食物泡': 'left', '口沟': 'left', '纤毛': 'left', '胞肛': 'right', '细胞质': 'right', '大核': 'right', '小核': 'right', '表膜': 'right', '收集管': 'right', '伸缩泡': 'right' },
    groups: { '细胞核': ['大核', '小核'] }, braced: ['细胞核'] };
}

// 眼虫：按「想一想，议一议」图量点（k = 0.7）。纺锤形：前端（右上）钝圆，向后渐尖，最宽处在中前部。
// 先在图上量出虫体的中轴（尾尖 40,762 到前端 632,186），再按中轴上的位置 s（0 尾尖 … 1 前端）和离中轴的距离 v（正值偏右下）放各结构
function bcellEuglena(g, t) {
  var k = 0.7, F = function (pts) { return bcellFig(pts, 360, 420, k); }, A = {}, i;
  var T = [40, 762], E = [632, 186], len = Math.hypot(E[0] - T[0], E[1] - T[1]), d = [(E[0] - T[0]) / len, (E[1] - T[1]) / len], n = [-d[1], d[0]];
  if (n[1] < 0) n = [-n[0], -n[1]];
  var ax = function (s, v) { return [T[0] + d[0] * s * len + n[0] * v, T[1] + d[1] * s * len + n[1] * v]; };
  var fmax = 0.645 * Math.pow(0.355, 0.55), half = function (s) { return 150 * s * Math.pow(Math.max(0, 1 - s), 0.55) / fmax; };   // 半宽（图上像素）
  var ss = [0.03, 0.08, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.83, 0.9, 0.95, 0.985], out = [ax(0, 0)];
  ss.forEach(function (s) { out.push(ax(s, half(s))); });
  out.push(ax(1, 0));
  ss.slice().reverse().forEach(function (s) { out.push(ax(s, -half(s))); });
  var body = F(out), bd = bioCurve(body, true), ang = Math.atan2(d[1], d[0]) * 180 / Math.PI;
  // 鞭毛：从前端的储蓄泡伸出，比虫体还长，弯成 S 形；随 t 摆动，越往外摆得越大
  var fl = [ax(0.975, -8), [690, 160], [714, 100], [700, 42], [650, 20], [560, 26], [470, 62], [400, 122], [360, 172], [328, 232], [288, 282], [220, 320], [140, 320], [80, 282], [42, 216], [46, 160], [70, 122]];
  fl = fl.map(function (p, j) { var a = Math.sin(2 * Math.PI * (2 * t - j / 10)) * j * 0.9; return [p[0] + a * 0.6, p[1] - a]; });
  var fd = bioCurve(F(fl), false), fg = svgEl(g, 'g', { 'data-part': '鞭毛' });
  svgEl(fg, 'path', { d: fd }, 'bd-bio-hit');
  svgEl(fg, 'path', { d: fd, style: 'stroke-width: 10px' }, 'bd-bio-tube-ink');
  svgEl(fg, 'path', { d: fd, style: 'stroke-width: 5px' }, 'bd-bcell-flagellum');
  A['鞭毛'] = F([fl[8]])[0];
  var qg = svgEl(g, 'g', {});
  svgEl(qg, 'path', { d: bd }, 'bd-bcell-euglena');
  var oval = function (parent, s, v, rx, ry, cls, extra) {
    var c = F([ax(s, v)])[0];
    return svgEl(parent, 'ellipse', { cx: c[0], cy: c[1], rx: rx, ry: ry, transform: 'rotate(' + bioR(ang + (extra || 0)) + ' ' + c[0] + ' ' + c[1] + ')' }, cls);
  };
  // 储蓄泡：前端凹进去的一个长袋（教材不标名称）
  oval(qg, 0.925, -8, 26, 11, 'bd-bcell-reservoir');
  // 叶绿体：大的弯曲片状，两侧各一列、顺着体表排开，凸面朝外
  var cg = svgEl(g, 'g', { 'data-part': '叶绿体' });
  [0.18, 0.32, 0.46, 0.6, 0.73].forEach(function (s) {
    [-1, 1].forEach(function (side) {
      var h = half(s), L = Math.min(104, 0.72 * h), th = 0.24 * h, bow = 0.4 * th, pts = [], j;
      for (j = 0; j <= 8; j++) { var u = -1 + j / 4, w = Math.sqrt(Math.max(0, 1 - u * u)); pts.push(ax(s + u * L / 2 / len, side * (0.6 * h + bow * (1 - u * u) + th / 2 * w))); }
      for (j = 7; j >= 1; j--) { var u2 = -1 + j / 4, w2 = Math.sqrt(Math.max(0, 1 - u2 * u2)); pts.push(ax(s + u2 * L / 2 / len, side * (0.6 * h + bow * (1 - u2 * u2) - th / 2 * w2))); }
      svgEl(cg, 'path', { d: bioCurve(F(pts), true) }, 'bd-bcell-chloro');
    });
  });
  A['叶绿体'] = F([ax(0.6, 0.6 * half(0.6))])[0];
  // 线粒体：中轴上几粒，避开细胞核
  var mg = svgEl(g, 'g', { 'data-part': '线粒体' });
  [0.1, 0.25, 0.57, 0.68].forEach(function (s) { oval(mg, s, 0, 11, 6.5, 'bd-bcell-mito'); });
  A['线粒体'] = F([ax(0.57, 0)])[0];
  var vg = svgEl(g, 'g', { 'data-part': '伸缩泡' }), cv = F([ax(0.845, -60)])[0];
  svgEl(vg, 'circle', { cx: cv[0], cy: cv[1], r: bioR(14 * (1 - 0.4 * bcellPulse(t, 0))) }, 'bd-bcell-cvac');
  A['伸缩泡'] = cv;
  var eg = svgEl(g, 'g', { 'data-part': '眼点' });
  oval(eg, 0.8, 56, 13, 10, 'bd-bcell-eyespot');
  A['眼点'] = F([ax(0.8, 56)])[0];
  var ng = svgEl(g, 'g', { 'data-part': '细胞核' });
  oval(ng, 0.42, 0, 42, 34, 'bd-bcell-nucleus');
  A['细胞核'] = F([ax(0.42, 0)])[0];
  var pg = svgEl(g, 'g', { 'data-part': '表膜' });
  svgEl(pg, 'path', { d: bd }, 'bd-bio-hit');
  svgEl(pg, 'path', { d: bd }, 'bd-ink');
  A['表膜'] = F([ax(0.7, half(0.7))])[0];
  var sides = {};
  for (var nm in A) sides[nm] = nm === '鞭毛' ? 'left' : 'right';
  return { A: A, box: [-230, -290, 260, 260], mid: 0, sides: sides };
}

// 变形虫：中央一团细胞质，向四个方向伸出指状的伪足（苏教版图 17-9）；t 在 0…1 之间时右边的伪足伸出的长短。
// 每条伪足是一段两边平行、顶端圆的指状突起，根部略粗，和虫体圆滑相接
function bcellAmoeba(g, t) {
  var u = bcellClamp(t, 0, 1), A = {}, pts = [];
  // 伪足 [方向（度，0 向右、90 向下）, 顶端离中心多远, 半宽]
  var feet = [[-165, 176, 27], [-95, 132, 23], [0, 150 + 80 * u, 26], [115, 146, 24]];   // 按方向从小到大排
  var body = function (a) { return Math.hypot(Math.cos(a) * 96, Math.sin(a) * 72) * 0.98; };   // 虫体本身：96×72 的椭圆
  feet.forEach(function (f, i) {
    var a = f[0] * Math.PI / 180, c = [Math.cos(a), Math.sin(a)], nrm = [-c[1], c[0]], w = f[2], D = f[1], rb = body(a) - 12;
    var nb = feet[(i + 1) % feet.length], a2 = nb[0] * Math.PI / 180;
    var P = function (along, side) { return [c[0] * along + nrm[0] * side, c[1] * along + nrm[1] * side]; };
    // 一侧根部（略向外张）→ 一侧中段 → 圆顶 → 另一侧中段 → 另一侧根部
    pts.push(P(rb, -w * 1.3), P((rb + D - w) / 2, -w * 1.02), P(D - w, -w));
    for (var j = 1; j < 6; j++) { var b = -Math.PI / 2 + j * Math.PI / 6; pts.push(P(D - w + Math.cos(b) * w, Math.sin(b) * w)); }
    pts.push(P(D - w, w), P((rb + D - w) / 2, w * 1.02), P(rb, w * 1.3));
    // 到下一条伪足之间的虫体边缘
    var a1 = a, e = a2 > a1 ? a2 : a2 + Math.PI * 2, mid = (a1 + e) / 2;
    pts.push([Math.cos(mid) * body(mid) * 0.94, Math.sin(mid) * body(mid) * 0.94]);
  });
  var bd = bioCurve(pts, true), pg = svgEl(g, 'g', { 'data-part': '伪足' });
  svgEl(pg, 'path', { d: bd }, 'bd-bcell-amoeba');
  A['伪足'] = [150 + 80 * u - 30, 0];
  var fg = svgEl(g, 'g', { 'data-part': '食物泡' });
  bcellFoodVac(fg, [40, -26], 15, 0.2); bcellFoodVac(fg, [-70, -30], 13, 0.6); bcellFoodVac(fg, [30, 38], 12, 0.9);
  A['食物泡'] = [40, -26];
  var ng = svgEl(g, 'g', { 'data-part': '细胞核' });
  svgEl(ng, 'ellipse', { cx: -24, cy: 10, rx: 28, ry: 20 }, 'bd-bcell-nucleus');
  A['细胞核'] = [-24, 10];
  svgEl(g, 'path', { d: bd }, 'bd-ink');
  var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
  return { A: A, box: [Math.min.apply(null, xs) - 4, Math.min.apply(null, ys) - 4, Math.max.apply(null, xs) + 4, Math.max.apply(null, ys) + 4], mid: 0,
    sides: { '伪足': 'right', '细胞核': 'left', '食物泡': 'right' } };
}

// 一只小草履虫（练习 3 载玻片上，长 26）：鞋底形，前端圆、后端略尖，一侧有口沟的凹口；dir 1 头朝右，-1 头朝左
function bcellParaMini(parent, c, dir) {
  var P = function (x, y) { return [bioR(c[0] + dir * x), bioR(c[1] + y)]; };
  var pts = [P(13, 0), P(11, -4.2), P(4, -5.6), P(-4, -5.2), P(-10.5, -3.4), P(-13, 0), P(-10.5, 3.2), P(-4, 4.6), P(0, 3.2), P(4, 4.8), P(11, 4.2)];
  svgEl(parent, 'path', { d: bioCurve(pts, true) }, 'bd-bcell-para-dot');
}

// 练习 3：载玻片两端各一滴草履虫培养液，中间连通；右滴边缘放一小粒食盐（有害刺激）或一滴肉汁（有利刺激）。草履虫向左逃离食盐，或向右游向肉汁。
// 每滴里有 12 个位置（三行，每行 4 个），开始时草履虫停在上下两行，中间一行空着；移动时离连通处近的先走，一只接一只沿中线穿过连通的细沟，先到的停到远处的空位，路上不碰别的草履虫
function bcellSlideTest(host, x, y, opts) {
  var s = opts.scale || 1, salt = opts.slide === 'salt', u = bcellClamp(opts.t || 0, 0, 1), root = lifeRoot(host);
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' }), A = {};
  svgEl(g, 'path', { d: 'M -250 -96 H 330 L 250 96 H -330 Z' }, 'bd-bcell-glass');
  var drop = function (cx) { return 'M ' + (cx - 100) + ' 0 A 100 30 0 1 1 ' + (cx + 100) + ' 0 A 100 30 0 1 1 ' + (cx - 100) + ' 0 Z'; };
  svgEl(g, 'path', { d: 'M -96 -8 H 96 V 8 H -96 Z' }, 'bd-bcell-medium');
  svgEl(g, 'path', { d: drop(-180) + ' ' + drop(180) }, 'bd-bcell-medium');
  svgEl(g, 'path', { d: 'M -82.5 -8 H 82.5 M -82.5 8 H 82.5' }, 'bd-bcell-medium-line');
  svgEl(g, 'path', { d: 'M -82.5 -8 A 100 30 0 1 0 -82.5 8 M 82.5 -8 A 100 30 0 1 1 82.5 8' }, 'bd-bcell-medium-line');
  var slots = [];
  [-14, 0, 14].forEach(function (yy, r) { [-54, -18, 18, 54].forEach(function (xx) { slots.push([xx + (r === 1 ? -6 : 6), yy]); }); });
  var home = [0, 1, 2, 8, 9, 10], free = [3, 11, 4, 5, 6, 7], src = salt ? 180 : -180, dst = -src, dir = salt ? -1 : 1;
  var mouthS = [src + dir * 84, 0], mouthD = [dst - dir * 84, 0], cells = [];
  var cg = svgEl(g, 'g', {});
  var put = function (p, fd) { bcellParaMini(cg, p, fd); cells.push([bioR(x + p[0] * s), bioR(y + p[1] * s)]); };
  home.forEach(function (j) { put([dst + slots[j][0], slots[j][1]], -dir); });   // 本来就在这一滴里的
  // 要游走的：按离连通处的远近排先后；到了另一滴，先到的去离连通处最远的空位
  var go = home.map(function (j) { return [src + slots[j][0], slots[j][1]]; }).sort(function (p, q) { return Math.hypot(p[0] - mouthS[0], p[1]) - Math.hypot(q[0] - mouthS[0], q[1]); });
  var dest = free.map(function (j) { return [dst + slots[j][0], slots[j][1]]; }).sort(function (p, q) { return Math.hypot(q[0] - mouthD[0], q[1]) - Math.hypot(p[0] - mouthD[0], p[1]); });
  var v = 560, gap = 36 / v;
  go.forEach(function (p, j) {
    var path = [p, [p[0], 0], mouthS, mouthD, [dest[j][0], 0], dest[j]], legs = [], tot = 0, i;   // 先竖着走到中间一行，沿中线穿过细沟，再竖着进空位
    for (i = 1; i < path.length; i++) { var l = Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]); legs.push(l); tot += l; }
    var dist = Math.max(0, Math.min(tot, (u - j * gap) * v)), q = p;
    for (i = 0; i < legs.length; i++) {
      if (dist <= legs[i]) { var f = legs[i] ? dist / legs[i] : 0; q = [path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f]; break; }
      dist -= legs[i]; q = path[i + 1];
    }
    put(q, dir);
  });
  var sg = svgEl(g, 'g', { 'data-part': salt ? '食盐' : '肉汁' });
  if (salt) svgEl(sg, 'circle', { cx: 288, cy: -2, r: 10 }, 'bd-bcell-salt');
  else svgEl(sg, 'ellipse', { cx: 288, cy: -2, rx: 13, ry: 9 }, 'bd-bcell-broth');
  A[salt ? '食盐' : '肉汁'] = [288, -2];
  if (u > 0) bioArrow(g, salt ? [60, 62] : [-60, 62], salt ? [-60, 62] : [60, 62]);
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var out = bioFinish(root, bcellAnchors(A, P), bioWith(opts, { labels: opts.labels ? 'right' : false }), [x - 330 * s, y - 96 * s, x + 330 * s, y + 96 * s]);
  out.toward = salt ? 'left' : 'right';
  out.cells = cells;
  return out;
}

// 显微镜视野：人教版七上「练习使用显微镜」「观察植物细胞」「观察人的口腔上皮细胞」，苏教版七下图 10-2（人血涂片）。(x, y) 是圆形视野的中心，scale 1 时视野半径 300。
// 显微镜下看到的是倒像：标本在视野里转了 180°，玻片往哪边移，物像就往相反的方向移。
// opts = { specimen（'onion' 洋葱鳞片叶内表皮，默认 | 'cheek' 人的口腔上皮 | 'letter' 写有「上」字的玻片 | 'blood' 人血涂片）,
//          shift（[dx, dy]：玻片从视野中央向右、向下移动的距离，按放大 100 倍时视野里的像素算；物像向相反方向移）,
//          eyepiece、objective（目镜、物镜倍数，默认 10、10；放大倍数是两者相乘：倍数越大，物像越大、看到的细胞越少、视野越暗）,
//          light（0…1 进光的多少，默认 1：光圈小、反光镜没对好时调小，视野变暗）,
//          bubble（[x, y]：玻片上一个气泡的位置，和标本一起移动）, dirt（{ on: 'eyepiece' | 'objective' | 'slide', at: [x, y] }：一个污点；
//          在玻片上时随玻片移动，在目镜、物镜上时不动）, 以及共用 opts }。bubble、dirt 的位置都按放大 100 倍时视野里的像素，以视野中心为原点。
// 结构：洋葱 细胞壁、细胞质、细胞核；口腔上皮 细胞膜、细胞质、细胞核；血涂片 红细胞、白细胞、血小板。名称默认在右侧，各结构挑一个靠右、上下错开、引线不穿过别的细胞核的来标。
// 另返回 field（[cx, cy, r]）、magnification（放大倍数）、brightness（0…1 视野亮度）、image（玻片中心那一点的物像在画布上的位置）。
function microscopeView(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, R = 300 * s, spec = { cheek: 1, letter: 1, blood: 1 }[opts.specimen] ? opts.specimen : 'onion';
  var ep = bcellClamp(opts.eyepiece || 10, 1, 40), ob = bcellClamp(opts.objective || 10, 1, 100), mag = ep * ob, z = mag / 100;
  var sh = Array.isArray(opts.shift) ? [bcellClamp(opts.shift[0], -1500, 1500), bcellClamp(opts.shift[1], -1500, 1500)] : [0, 0];
  var light = opts.light == null ? 1 : bcellClamp(opts.light, 0, 1);
  var bright = bcellClamp(light * Math.min(1, Math.pow(100 / mag, 0.15)), 0, 1);
  var root = lifeRoot(parent), id = bioUid('bd-bcell-field');
  svgEl(svgEl(root, 'clipPath', { id: id }), 'circle', { cx: x, cy: y, r: R });
  svgEl(root, 'circle', { cx: x, cy: y, r: R + 14 }, 'bd-bcell-stop');
  var view = svgEl(root, 'g', { 'clip-path': 'url(#' + id + ')' });
  svgEl(view, 'circle', { cx: x, cy: y, r: R }, spec === 'blood' ? 'bd-bcell-plasma' : 'bd-bcell-bright');
  // 标本画在玻片坐标里：先随玻片平移，再转 180°（倒像）、放大
  var k = s * z, slide = svgEl(view, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + bioR(-k * 1000) / 1000 + ') translate(' + sh[0] + ',' + sh[1] + ')' });
  var toField = function (p) { return [x - (p[0] + sh[0]) * k, y - (p[1] + sh[1]) * k]; };
  var seen = function (p, pad) { var f = toField(p); return Math.hypot(f[0] - x, f[1] - y) < R + pad * k * 0.6; };   // pad：标本最远的点离 p 多远
  // 名称点：标本函数把每个结构的候选点放进 cand（{ n: 名称, p: 玻片坐标, own: 自己所在的障碍序号 }），把细胞核这类不能被引线穿过的结构放进 obs（[cx, cy, rx, ry]，玻片坐标）
  var A = {}, vis = [-sh[0], -sh[1], R / k], cand = [], obs = [];   // vis：视野里看得到的那一圈玻片（玻片坐标）
  ({ onion: bcellOnion, cheek: bcellCheek, letter: bcellLetter, blood: bcellBlood })[spec](slide, seen, A, vis, cand, obs);
  bcellPickAnchors(A, cand, obs, toField, x, y, R, k);
  // 气泡、玻片上的污点随玻片移动；目镜、物镜上的污点不动。气泡在显微镜下是又黑又粗的一圈边、中间发亮
  if (Array.isArray(opts.bubble)) {
    var bp = [-opts.bubble[0], -opts.bubble[1]], ring = function (r) { return 'M ' + (bp[0] - r) + ' ' + bp[1] + ' a ' + r + ' ' + r + ' 0 1 0 ' + 2 * r + ' 0 a ' + r + ' ' + r + ' 0 1 0 ' + (-2 * r) + ' 0 Z'; };
    svgEl(slide, 'circle', { cx: bp[0], cy: bp[1], r: 34 }, 'bd-bcell-bubble-in');
    svgEl(slide, 'path', { d: ring(56) + ' ' + ring(34) }, 'bd-bcell-bubble');
  }
  var dirt = opts.dirt && Array.isArray(opts.dirt.at) ? opts.dirt : null, spot = 'm -14 -6 l 10 -10 l 14 2 l 8 12 l -4 14 l -14 6 l -12 -6 Z';
  if (dirt && dirt.on === 'slide') svgEl(slide, 'path', { d: 'M ' + (-dirt.at[0]) + ' ' + (-dirt.at[1]) + ' ' + spot }, 'bd-bcell-dirt');
  svgEl(view, 'circle', { cx: x, cy: y, r: R, opacity: bioR(0.7 * (1 - bright) * 100) / 100 }, 'bd-bcell-dark');
  if (dirt && dirt.on !== 'slide') svgEl(view, 'path', { d: 'M ' + bioR(x + dirt.at[0] * s) + ' ' + bioR(y + dirt.at[1] * s) + ' ' + spot }, 'bd-bcell-dirt');
  svgEl(root, 'circle', { cx: x, cy: y, r: R }, 'bd-ink');
  var o = bioWith(opts, { elbow: true });
  if (opts.labels === true) o.labels = 'right';
  bcellPrune(root);
  [].forEach.call(slide.querySelectorAll('[data-part]'), function (q) { if (['细胞核', '红细胞', '白细胞', '血小板'].indexOf(q.getAttribute('data-part')) >= 0) bcellRing(q); });
  var out = bioFinish(root, A, o, [x - R - 14, y - R - 14, x + R + 14, y + R + 14]);
  out.field = [x, y, R];
  out.magnification = mag;
  out.brightness = bioR(bright * 100) / 100;
  out.image = toField([0, 0]);
  return out;
}

// 挑名称点（名称在视野右侧）：每个结构一个，按 cand 里结构出现的先后挑。要求点在视野里（离中心 0.8 R 以内），
// 从点向右到视野边的水平引线不穿过别的细胞核，和已经挑好的点上下至少隔 60（名称行距 56），引线就都是水平的、互不重合。
// 在满足这些的点里挑离视野右边近、高度接近这个结构的预定高度（三个结构从上到下排在 −0.32 R、0、+0.32 R）的；候选点少的结构（视野里只有一两个细胞核时）先挑
function bcellPickAnchors(A, cand, obs, toField, x, y, R, k) {
  var names = [], chosen = [];
  cand.forEach(function (c) { if (names.indexOf(c.n) < 0) names.push(c.n); });
  var lanes = names.length > 1 ? names.map(function (n, i) { return (i / (names.length - 1) - 0.5) * 0.64; }) : [0];
  var F = obs.map(function (b) { var c = toField([b[0], b[1]]); return [c[0], c[1], b[2] * k, b[3] * k]; });
  var clear = function (f, own) {
    for (var i = 0; i < F.length; i++) {
      if (i === own) continue;
      var b = F[i];
      if (b[0] + b[2] > f[0] && Math.abs(b[1] - f[1]) < b[3] + 8 && Math.hypot(b[0] - x, b[1] - y) < R + b[2]) return false;
    }
    return true;
  };
  var count = function (n) { return cand.filter(function (c) { return c.n === n; }).length; };
  names.map(function (n, i) { return [n, i]; }).sort(function (p, q) { return count(p[0]) - count(q[0]); }).forEach(function (ni) {   // 候选点少的先挑
    var n = ni[0], i = ni[1], best = null;
    [2, 1, 0].some(function (strict) {   // 挑不到时先放宽上下间隔，再放宽穿过细胞核
      cand.forEach(function (c) {
        if (c.n !== n) return;
        var f = toField(c.p);
        if (Math.hypot(f[0] - x, f[1] - y) > 0.8 * R) return;
        if (strict >= 1 && !clear(f, c.own)) return;
        if (strict >= 2 && chosen.some(function (q) { return Math.abs(q[1] - f[1]) < 60; })) return;
        var d = (x + R - f[0]) + 0.8 * Math.abs(f[1] - y - lanes[i] * R);
        if (!best || d < best.d) best = { d: d, f: f };
      });
      return !!best;
    });
    if (best) { A[n] = best.f; chosen.push(best.f); }
  });
}

// 洋葱鳞片叶内表皮：长方形的细胞一行行错开排列，像砌砖；细胞之间是细胞壁，每个细胞里一个细胞核
function bcellOnion(g, seen, A, vis, cand, obs) {
  var L = [150, 172, 136, 160, 146, 178, 156, 140], H = 64, pos = [0.3, 0.62, 0.45, 0.72, 0.36, 0.55, 0.68, 0.4];
  var wg = svgEl(g, 'g', { 'data-part': '细胞壁' }), qg = svgEl(g, 'g', { 'data-part': '细胞质' }), ng = svgEl(g, 'g', { 'data-part': '细胞核' });
  svgEl(wg, 'circle', { cx: bioR(vis[0]), cy: bioR(vis[1]), r: bioR(vis[2] + 2) }, 'bd-bcell-onion-wall');
  for (var row = -32; row <= 32; row++) {
    var yy = row * H, xx = -2400 - ((row * 57) % 150 + 150) % 150, i = (row * 3 + 64) % 8;
    while (xx < 2400) {
      var w = L[i % 8], c = [xx + w / 2, yy];
      if (seen(c, w)) {
        svgEl(qg, 'rect', { x: xx + 3, y: yy - H / 2 + 3, width: w - 6, height: H - 6, rx: 6 }, 'bd-bcell-onion-cell');
        var np = [xx + w * pos[(i + row + 80) % 8], yy + ((i % 3) - 1) * 8], own = obs.length;
        svgEl(ng, 'ellipse', { cx: np[0], cy: np[1], rx: 11, ry: 9 }, 'bd-bcell-view-nucleus');
        obs.push([np[0], np[1], 11, 9]);
        // 视野里转了 180°：玻片上偏左的点在视野里偏右
        [-20, -8, 4, 16].forEach(function (dy) { cand.push({ n: '细胞壁', p: [xx + w, yy + dy] }); });
        for (var fx = 0.12; fx < 0.9; fx += 0.12) [-16, 0, 16].forEach(function (dy) {
          var qp = [xx + w * fx, yy + dy];
          if (Math.abs(qp[0] - np[0]) > 22 || Math.abs(qp[1] - np[1]) > 16) cand.push({ n: '细胞质', p: qp });
        });
        cand.push({ n: '细胞核', p: [np[0] - 5, np[1]], own: own });
      }
      xx += w; i++;
    }
  }
}

// 人的口腔上皮细胞：扁平、边缘略带起伏的不规则多边形，成片相叠；后画的细胞在上层，盖住下层细胞的轮廓。每个细胞中央一个细胞核
function bcellCheek(g, seen, A, vis, cand, obs) {
  var C = [[-250, -60, 7], [260, -110, 8], [-20, -150, 3], [-128, -52, 1], [124, -64, 2], [-150, 82, 5], [176, 64, 6], [40, 126, 4], [0, 0, 0]];
  var hash = function (v) { var q = Math.sin(v * 12.9898) * 43758.5453; return q - Math.floor(q); };
  var polys = [];
  C.forEach(function (c) {
    var n = 6 + (c[2] % 2), rot = c[2] * 0.7, V = [], j;
    for (j = 0; j < n; j++) {
      var a = rot + (j + 0.5 * (hash(c[2] * 7 + j) - 0.5)) / n * Math.PI * 2, r = 74 * (0.86 + 0.28 * hash(c[2] * 13 + j * 3));
      V.push([c[0] + r * Math.cos(a) * 1.06, c[1] + r * Math.sin(a) * 0.92]);
    }
    polys.push(V);
  });
  // 在多边形 V 里：射线法
  var inside = function (p, V) { var hit = false; for (var i = 0, j = V.length - 1; i < V.length; j = i++) { if ((V[i][1] > p[1]) !== (V[j][1] > p[1]) && p[0] < (V[j][0] - V[i][0]) * (p[1] - V[i][1]) / (V[j][1] - V[i][1]) + V[i][0]) hit = !hit; } return hit; };
  var top = function (p, ci) { for (var m = ci + 1; m < polys.length; m++) if (inside(p, polys[m])) return false; return true; };   // 没被上层细胞盖住
  C.forEach(function (c, ci) {
    if (!seen(c, 140)) return;
    var V = polys[ci], n = V.length, d = '', j;
    // 圆角：每个角从两边各 28% 处切成二次曲线；边的中间略微鼓起或凹进，边缘有起伏
    var cut = function (a, b, f) { return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };
    for (j = 0; j < n; j++) {
      var P = V[j], N = V[(j + 1) % n], N2 = V[(j + 2) % n], s0 = cut(P, N, 0.28), s1 = cut(P, N, 0.72), m = cut(P, N, 0.5);
      var L = Math.hypot(N[0] - P[0], N[1] - P[1]), bulge = (hash(c[2] * 5 + j) - 0.5) * 0.12 * L, nx = (N[1] - P[1]) / L, ny = -(N[0] - P[0]) / L;
      if (!j) d += 'M ' + bioPt(s0);
      d += ' Q ' + bioPt([m[0] + nx * bulge, m[1] + ny * bulge]) + ' ' + bioPt(s1) + ' Q ' + bioPt(N) + ' ' + bioPt(cut(N, N2, 0.28));
    }
    d += ' Z';
    svgEl(svgEl(g, 'g', { 'data-part': '细胞质' }), 'path', { d: d }, 'bd-bcell-cheek');
    svgEl(svgEl(g, 'g', { 'data-part': '细胞膜' }), 'path', { d: d }, 'bd-bcell-cheek-line');
    var np = [c[0] + ((c[2] % 3) - 1) * 6, c[1] + ((c[2] % 2) ? 5 : -4)], own = obs.length;
    svgEl(svgEl(g, 'g', { 'data-part': '细胞核' }), 'ellipse', { cx: np[0], cy: np[1], rx: 12, ry: 10 }, 'bd-bcell-view-nucleus');
    obs.push([np[0], np[1], 12, 10]);
    if (top(np, ci)) cand.push({ n: '细胞核', p: [np[0] - 6, np[1]], own: own });
    for (j = 0; j < n; j++) {
      var e = cut(V[j], V[(j + 1) % n], 0.5), q = cut([c[0], c[1]], e, 0.55);
      if (top(cut([c[0], c[1]], e, 1.02), ci)) cand.push({ n: '细胞膜', p: cut([c[0], c[1]], e, 0.97) });
      if (top(q, ci)) cand.push({ n: '细胞质', p: q });
    }
  });
}

// 写有「上」字的玻片：字照原样写在玻片上，视野里看到的是倒过来的「上」
function bcellLetter(g) {
  var t = svgEl(g, 'text', { x: 0, y: 84, 'text-anchor': 'middle' }, 'bd-bcell-letter', '上');
  t.setAttribute('style', 'font-size: 240px');
}

// 人血涂片（苏教版图 10-2）：红细胞最多，两面凹的圆饼状、没有细胞核，中央同心的一圈颜色浅；白细胞比红细胞大、有细胞核、数量少，
// 一个是圆核，一个是马蹄形的核；血小板最小，是不规则的小团。按一块 640 见方的图案铺开
function bcellBlood(g, seen, A, vis, cand) {
  var rbc = [[-210, -190], [-60, -230], [120, -200], [250, -150], [-260, -40], [-120, -90], [40, -70], [180, -10], [-200, 110], [-40, 60], [90, 100],
    [260, 120], [-150, 230], [20, 210], [170, 240], [-280, 230], [300, -260]];
  var wbc = [[-150, 0, 0], [150, 160, 1]], plt = [[100, 20], [-60, -150], [240, 30]];
  // 血细胞按高倍镜（400 倍）下的大小画：图案先缩成 1/4，放大 400 倍时红细胞直径约 290
  var q = 0.25, Q = function (p) { return [p[0] * q, p[1] * q]; }, gq = svgEl(g, 'g', { transform: 'scale(' + q + ')' });
  var rg = svgEl(gq, 'g', { 'data-part': '红细胞' }), wg = svgEl(gq, 'g', { 'data-part': '白细胞' }), pg = svgEl(gq, 'g', { 'data-part': '血小板' });
  var seen0 = seen;
  seen = function (p, pad) { return seen0(Q(p), pad * q); };
  // 血小板：两三粒大小不一的小圆团挨在一起，边缘略有起伏
  var blob = function (c, r, ph) {
    var pts = [];
    for (var i = 0; i < 10; i++) { var a = i / 10 * Math.PI * 2, rr = r * (1 + 0.14 * Math.sin(3 * a + ph) + 0.08 * Math.cos(5 * a + ph * 2)); pts.push([c[0] + rr * Math.cos(a), c[1] + rr * Math.sin(a)]); }
    return bioCurve(pts, true);
  };
  for (var ty = -12; ty <= 12; ty++) for (var tx = -12; tx <= 12; tx++) {
    var ox = tx * 640, oy = ty * 640;
    rbc.forEach(function (c, j) {
      var p = [c[0] + ox, c[1] + oy];
      if (!seen(p, 40)) return;
      svgEl(rg, 'ellipse', { cx: p[0], cy: p[1], rx: 36, ry: 34, transform: 'rotate(' + (j * 37 % 180) + ' ' + p[0] + ' ' + p[1] + ')' }, 'bd-bcell-rbc');
      svgEl(rg, 'circle', { cx: p[0], cy: p[1], r: 15 }, 'bd-bcell-rbc-dip');
      cand.push({ n: '红细胞', p: Q([p[0] - 22, p[1]]) });
    });
    wbc.forEach(function (c) {
      var p = [c[0] + ox, c[1] + oy];
      if (!seen(p, 60)) return;
      svgEl(wg, 'circle', { cx: p[0], cy: p[1], r: 48 }, 'bd-bcell-wbc');
      // 细胞核：一个是大的圆核，一个是马蹄形的核（开口朝下，两端圆头）
      var nd;
      if (!c[2]) nd = 'M ' + (p[0] - 28) + ' ' + p[1] + ' a 28 28 0 1 0 56 0 a 28 28 0 1 0 -56 0 Z';
      else {
        var r0 = 14, r1 = 30, a0 = 140 * Math.PI / 180, a1 = 40 * Math.PI / 180, cy = p[1] + 4, cr = (r1 - r0) / 2, pt = function (r, a) { return bioPt([p[0] + r * Math.cos(a), cy + r * Math.sin(a)]); };
        nd = 'M ' + pt(r1, a0) + ' A ' + r1 + ' ' + r1 + ' 0 1 1 ' + pt(r1, a1) + ' A ' + cr + ' ' + cr + ' 0 0 1 ' + pt(r0, a1) + ' A ' + r0 + ' ' + r0 + ' 0 1 0 ' + pt(r0, a0) + ' A ' + cr + ' ' + cr + ' 0 0 1 ' + pt(r1, a0) + ' Z';
      }
      svgEl(wg, 'path', { d: nd }, 'bd-bcell-wbc-nucleus');
      cand.push({ n: '白细胞', p: Q([p[0] - 36, p[1] - 10]) });
    });
    plt.forEach(function (c, j) {
      var p = [c[0] + ox, c[1] + oy];
      if (!seen(p, 20)) return;
      svgEl(pg, 'path', { d: blob(p, 7, j) + ' ' + blob([p[0] + 10, p[1] + 6], 5.5, j + 1) + (j % 2 ? '' : ' ' + blob([p[0] + 2, p[1] + 12], 4.5, j + 2)) }, 'bd-bcell-platelet');
      cand.push({ n: '血小板', p: Q(p) });
    });
  }
}

// 培养细菌和真菌：人教版八上「培养细菌、真菌的一般方法」「检测不同环境中的细菌和真菌」、图 5-40（细菌菌落和真菌菌落）。俯视。(x, y) 是培养皿中心，scale 1 时皿盖直径约 544。
// opts = { step（'sterilize' 配好培养基、盖好皿盖高温灭菌 | 'inoculate' 打开皿盖接种 | 'incubate' 盖好皿盖放在温暖处培养，默认）,
//          source（接种的方法：'finger' 手指在培养基上轻按，默认 | 'swab' 无菌棉棒擦拭后在培养基上轻轻涂抹 | 'air' 打开皿盖在空气中暴露）,
//          days（培养的天数，默认 3：细菌菌落第 1 天出现，真菌菌落第 2 天出现，越长越大）, colonies（'both' 默认 | 'bacteria' | 'fungi'：长出哪种菌落）,
//          control（true：对照组，不接种，培养多少天都不长菌落）, 以及共用 opts }。
// 细菌菌落小、表面光滑，一个个圆点；真菌（霉菌）菌落大几倍到几十倍，绒毛状，中央带颜色（青绿、黑）。菌落的位置按接种的地方：手指按过的一块、棉棒涂过的一条，空气里落下的散在各处。
// 结构：培养皿、培养基；长出后加 细菌菌落、真菌菌落。名称默认在右侧。另返回 colonies（[{ kind: 'bacteria' | 'fungi', at, r }]，画布坐标）。
function petriDish(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, step = opts.step === 'sterilize' || opts.step === 'inoculate' ? opts.step : 'incubate';
  var src = opts.source === 'swab' || opts.source === 'air' ? opts.source : 'finger', kind = opts.colonies === 'bacteria' || opts.colonies === 'fungi' ? opts.colonies : 'both';
  var days = step === 'incubate' && !opts.control ? bcellClamp(opts.days == null ? 3 : opts.days, 0, 10) : 0;
  var root = lifeRoot(parent), g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' }), A = {}, list = [];
  var R = 260, M = 244, circles = [];   // circles：已经长出的菌落 [x, y, r]，挑名称点时引线要避开
  var dg = svgEl(g, 'g', { 'data-part': '培养皿' });
  svgEl(dg, 'circle', { cx: 0, cy: 0, r: R }, 'bd-bcell-dish');
  svgEl(dg, 'circle', { cx: 0, cy: 0, r: M + 2 }, 'bd-bcell-dish-in');
  A['培养皿'] = [R * 0.71, R * 0.71];
  var mg = svgEl(g, 'g', { 'data-part': '培养基' });
  svgEl(mg, 'circle', { cx: 0, cy: 0, r: M }, 'bd-bcell-agar');
  bcellRing(mg);   // 高亮时贴着培养基的外缘描一圈
  // 菌落：细菌的位置按接种方法，真菌少几个、散开
  var spots = bcellSpots(src), bact = [];
  var cg = svgEl(g, 'g', { 'data-part': '细菌菌落' }), fg = svgEl(g, 'g', { 'data-part': '真菌菌落' });
  if (days > 0 && kind !== 'fungi') {
    // 细菌菌落：很小的乳白色实心圆点，排得密，彼此分开（最大半径 4.5，相邻两点至少隔 14）
    var rb = Math.min(4.5, 1.6 + 1.1 * (days - 0.6));
    spots.forEach(function (p, i) {
      if (days < 1 + (i % 4) * 0.25) return;
      var r = bioR(Math.max(1.6, rb * (0.75 + (i * 7 % 5) * 0.06)));
      svgEl(cg, 'circle', { cx: p[0], cy: p[1], r: r }, 'bd-bcell-colony');
      list.push({ kind: 'bacteria', at: [x + p[0] * s, y + p[1] * s], r: r * s });
      var cc = [p[0], p[1], r]; bact.push(cc); circles.push(cc);
    });
    bcellRing(cg);
  }
  if (days >= 2 && kind !== 'bacteria') {
    var mr = [];
    BCELL_MOLD.forEach(function (m, i) {
      var r = Math.min(m[2], 10 + 9 * (days - 2) * (0.8 + 0.1 * i));
      bcellMold(fg, [m[0], m[1]], r, m[3], i);
      list.push({ kind: 'fungi', at: [x + m[0] * s, y + m[1] * s], r: r * s });
      circles.push([m[0], m[1], r * 1.06]); mr.push([m[0], m[1], r]);
    });
    // 高亮时每个菌落外描一个平滑的圆，不顺着绒毛起伏
    bcellRing(fg, function (rg) { mr.forEach(function (m) { svgEl(rg, 'circle', { cx: m[0], cy: m[1], r: bioR(m[2] * 1.06 + 3) }); }); }, 6);
    A['真菌菌落'] = [BCELL_MOLD[1][0] + 8, BCELL_MOLD[1][1] + 8];
  }
  // 名称点：从点向右到培养皿边的水平引线不经过菌落，几个点上下至少隔 60（名称行距 56）
  var used = [A['培养皿'][1]].concat(A['真菌菌落'] ? [A['真菌菌落'][1]] : []);
  var clear = function (p, self) { return circles.every(function (c) { return c === self || c[0] + c[2] < p[0] || Math.abs(c[1] - p[1]) > c[2] + 7; }); };
  var apart = function (yy) { return used.every(function (u) { return Math.abs(u - yy) * s >= 60; }); };
  if (bact.length) {
    var pick = null;
    bact.forEach(function (c) { var sc = (clear(c, c) ? 0 : 1e4) + (apart(c[1]) ? 0 : 1e3) + (M - c[0]); if (!pick || sc < pick.sc) pick = { sc: sc, c: c }; });
    A['细菌菌落'] = [pick.c[0], pick.c[1]]; used.push(pick.c[1]);
  }
  var agar = null;
  for (var ty = -150; ty <= 150; ty += 10) for (var tx = 150; tx <= 210; tx += 15) {
    var q = [tx, ty];
    if (Math.hypot(tx, ty) > M - 16 || !circles.every(function (c) { return Math.hypot(c[0] - tx, c[1] - ty) > c[2] + 8; })) continue;
    var sc2 = (clear(q, null) ? 0 : 1e4) + (apart(ty) ? 0 : 1e3) + Math.abs(ty - 50) * 0.5 + (M - tx) * 0.2;
    if (!agar || sc2 < agar.sc) agar = { sc: sc2, q: q };
  }
  A['培养基'] = agar ? agar.q : [186, 50];
  // 接种：手指轻按、棉棒涂抹的样子；打开皿盖时皿盖不画
  if (step === 'inoculate' && src === 'finger') bcellFinger(g, BCELL_PRINT_C);
  if (step === 'inoculate' && src === 'swab') bcellSwab(g, BCELL_STREAK);
  if (step !== 'inoculate') {
    svgEl(g, 'circle', { cx: 0, cy: 0, r: R + 12 }, 'bd-bcell-lid');
    var hr = R - 4, a0 = 200 * Math.PI / 180, a1 = 250 * Math.PI / 180;   // 皿盖左上方一道高光，在培养基外缘和皿壁之间，压不到培养基的高亮圈
    shine(g, 'M ' + bioPt([hr * Math.cos(a0), hr * Math.sin(a0)]) + ' A ' + hr + ' ' + hr + ' 0 0 1 ' + bioPt([hr * Math.cos(a1), hr * Math.sin(a1)]), 6);
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var o = bioWith(opts, { elbow: true });
  if (opts.labels === true) o.labels = 'right';
  bcellPrune(root);
  var out = bioFinish(root, bcellAnchors(A, P), o, [x - (R + 12) * s, y - (R + 12) * s, x + (R + 12) * s, y + (R + 12) * s]);
  out.colonies = list;
  return out;
}

// 真菌菌落：白色绒状的一大团，边缘轻微起伏；中央是带颜色的孢子区
function bcellMold(g, c, r, color, seed) {
  var edge = function (rr, k) {
    var pts = [];
    for (var i = 0; i < 48; i++) { var a = i / 48 * Math.PI * 2, w = 1 + 0.03 * Math.sin(7 * a + seed * 1.7 + k) + 0.018 * Math.sin(12 * a + seed * 2.9 + k); pts.push([c[0] + rr * w * Math.cos(a), c[1] + rr * w * Math.sin(a)]); }
    return bioCurve(pts, true);
  };
  svgEl(g, 'path', { d: edge(r, 0) }, 'bd-bcell-mold');
  if (r > 18) svgEl(g, 'path', { d: edge(r * 0.42, 1) }, 'bd-bcell-spore-' + color);
}

// 手指：从右下方伸进来，指腹按在培养基上；手指一直连到握拳的手（其余四指弯在掌心，画几道指节线），指甲是左右对称的圆弧形
function bcellFinger(g, c) {
  var fg = svgEl(g, 'g', { transform: 'translate(' + c[0] + ',' + c[1] + ') rotate(-40)' });
  svgEl(fg, 'path', { d: 'M -38 0 A 38 38 0 0 1 38 0 V 170 C 38 192 64 202 104 206 C 162 212 192 262 186 332 C 180 420 122 472 40 472 C -38 472 -72 424 -68 344 C -65 284 -40 252 -38 206 Z' }, 'bd-bcell-skin');
  svgEl(fg, 'path', { d: 'M 46 232 Q 112 224 154 252 M 52 292 Q 122 284 172 312 M 52 352 Q 118 346 166 374 M -24 120 Q 0 128 24 120' }, 'bd-bcell-skin-line');
  svgEl(fg, 'path', { d: 'M -22 6 A 22 22 0 0 1 22 6 V 42 A 22 9 0 0 1 -22 42 Z' }, 'bd-bcell-nail');
}
// 无菌棉棒：棉头停在涂抹路线的终点，棒身向右上方伸出皿外
function bcellSwab(g, pts) {
  var e = pts[pts.length - 1];
  svgEl(g, 'path', { d: bioPoly(pts) }, 'bd-bcell-streak');
  var sg = svgEl(g, 'g', { transform: 'translate(' + e[0] + ',' + e[1] + ') rotate(-35)' });
  svgEl(sg, 'rect', { x: 10, y: -5, width: 320, height: 10, rx: 4 }, 'bd-bcell-stick');
  svgEl(sg, 'ellipse', { cx: 0, cy: 0, rx: 26, ry: 14 }, 'bd-bcell-cotton');
}

// 细菌菌落的位置（scale 1，培养皿中心为原点）。手指按过的一块：椭圆形的指腹印里排得密；棉棒涂过的：沿来回三道的 Z 形涂抹线；空气里落下的：散在整个培养基上
var BCELL_PRINT_C = [30, 40];
var BCELL_STREAK = [[-150, -120], [120, -120], [-130, 0], [140, 0], [-110, 120], [130, 120]];
function bcellSpots(src) {
  var out = [], i, a, r;
  if (src === 'swab') {
    var line = bioMeasure(BCELL_STREAK);
    for (i = 0; i < 44; i++) { var q = bioAt(line, (i + 0.5) / 44).p; out.push([bioR(q[0] + ((i * 7) % 5 - 2) * 3), bioR(q[1] + ((i * 11) % 5 - 2) * 3)]); }
  } else if (src === 'air') {
    for (i = 0; i < 18; i++) { a = i * 2.399963; r = Math.sqrt((i + 0.5) / 18); out.push([bioR(Math.cos(a) * r * 200), bioR(Math.sin(a) * r * 200)]); }
  } else {
    for (i = 0; i < 46; i++) { a = i * 2.399963; r = Math.sqrt((i + 0.5) / 46); out.push([bioR(BCELL_PRINT_C[0] + Math.cos(a) * r * 92), bioR(BCELL_PRINT_C[1] + Math.sin(a) * r * 62)]); }
  }
  return out;
}

// 真菌菌落 [x, y, 最大半径, 颜色]
var BCELL_MOLD = [[-120, -110, 58, 'green'], [140, -90, 42, 'black'], [-110, 130, 46, 'green']];

// 临时装片的制作：人教版七上「观察植物细胞」「观察人的口腔上皮细胞」的方法步骤。斜上方看载玻片，(x, y) 是载玻片上表面的中心，scale 1 时载玻片约 860×130（含厚度），滴管、镊子伸到上方约 300。
// opts = { step（'clean' 用纱布擦拭载玻片 | 'drop' 在载玻片中央滴一滴液体，默认 | 'specimen' 放入材料 | 'cover' 盖盖玻片 | 'stain' 在盖玻片一侧滴碘液 | 'absorb' 用吸水纸从另一侧吸引）,
//          liquid（'water' 清水，默认，植物细胞 | 'saline' 生理盐水，动物细胞）, specimen（'onion' 洋葱鳞片叶内表皮，用镊子展平，默认 | 'cheek' 口腔上皮，用牙签涂抹）,
//          coverAngle（盖盖玻片时盖玻片与载玻片的夹角，0…90 度，默认 40：靠近我们的一边先接触水滴，再绕这条边缓缓放下；0 时放平）, bubbles（true：盖玻片下有气泡，盖得太快时会这样）,
//          stain（0…1 碘液浸润标本的范围，从滴碘液的一侧向吸水纸一侧推进；absorb 默认 0.6）, 以及共用 opts }。
// 结构：载玻片、清水 / 生理盐水、纱布、滴管、洋葱鳞片叶内表皮 / 牙签、镊子、盖玻片、碘液、吸水纸，按步骤出现。名称默认在右侧；碘液、滴碘液时的滴管、放了材料以后的水滴在左侧。
function slidePrep(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, steps = ['clean', 'drop', 'specimen', 'cover', 'stain', 'absorb'], si = steps.indexOf(opts.step);
  if (si < 0) si = 1;
  var step = steps[si], saline = opts.liquid === 'saline', cheek = opts.specimen === 'cheek' || (opts.specimen == null && saline);
  var ang = bcellClamp(opts.coverAngle == null ? (step === 'cover' ? 40 : 0) : opts.coverAngle, 0, 90);
  if (si > 3) ang = 0;
  var stain = step === 'absorb' ? bcellClamp(opts.stain == null ? 0.6 : opts.stain, 0, 1) : step === 'stain' ? bcellClamp(opts.stain || 0, 0, 1) : 0;
  var root = lifeRoot(parent), g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' }), A = {}, sides = {};
  // 斜投影：X 向右，Z 向里（远处），Y 向上
  var Pj = function (X, Z, Y) { return [bioR(X + 0.38 * Z), bioR(-0.42 * Z - (Y || 0))]; };
  var quad = function (pts) { return bioPoly(pts.map(function (p) { return Pj(p[0], p[1], p[2]); })) + ' Z'; };
  // 盖玻片 192 见方，靠近我们的一边（Z = cz）先接触水滴：这条边穿过水滴靠近我们的一侧
  var W = 380, D = 130, T = 14, C = 96, cz = -78, dropX = 0, dropZ = -40, liq = saline ? '生理盐水' : '清水';
  // 载玻片：上表面、前面、右侧面
  var sg = svgEl(g, 'g', { 'data-part': '载玻片' });
  svgEl(sg, 'path', { d: quad([[-W, -D, 0], [W, -D, 0], [W, -D, -T], [-W, -D, -T]]) + ' ' + quad([[W, -D, 0], [W, D, 0], [W, D, -T], [W, -D, -T]]) }, 'bd-bcell-slide-edge');
  svgEl(sg, 'path', { d: quad([[-W, -D, 0], [W, -D, 0], [W, D, 0], [-W, D, 0]]) }, 'bd-bcell-slide');
  shine(sg, 'M ' + bioPt(Pj(-W + 30, D - 22)) + ' L ' + bioPt(Pj(-W + 230, D - 22)), 5);
  A['载玻片'] = Pj(W - 90, -D, -T / 2);   // 载玻片的前侧面，名称排在最下面
  if (step === 'clean') {   // 纱布叠成方块，压在载玻片上来回擦
    var ng = svgEl(g, 'g', { 'data-part': '纱布' }), mesh = '';
    svgEl(ng, 'path', { d: quad([[-40, -100, 4], [160, -100, 4], [160, 100, 4], [-40, 100, 4]]) }, 'bd-bcell-gauze');
    for (var i = 1; i < 8; i++) mesh += 'M ' + bioPt(Pj(-40 + i * 25, -100, 4)) + ' L ' + bioPt(Pj(-40 + i * 25, 100, 4)) + ' M ' + bioPt(Pj(-40, -100 + i * 25, 4)) + ' L ' + bioPt(Pj(160, -100 + i * 25, 4)) + ' ';
    svgEl(ng, 'path', { d: mesh }, 'bd-bcell-gauze-mesh');
    A['纱布'] = Pj(120, -60, 4);
    bcellDoubleArrow(g, Pj(-40, -150), Pj(160, -150));
  }
  // 液滴：载玻片中央的一滴，盖上盖玻片后摊开在盖玻片下
  var c = Pj(dropX, dropZ), rx = 52, ry = 22, h = 20;
  if (si >= 1) {
    var wg = svgEl(g, 'g', { 'data-part': liq });
    if (ang > 0 || si < 3) {
      svgEl(wg, 'path', { d: 'M ' + (c[0] - rx) + ' ' + c[1] + ' A ' + rx + ' ' + ry + ' 0 0 0 ' + (c[0] + rx) + ' ' + c[1] + ' C ' + (c[0] + rx) + ' ' + (c[1] - h) + ' ' + (c[0] + 22) + ' ' + (c[1] - ry - h) + ' ' + c[0] + ' ' + (c[1] - ry - h) +
        ' C ' + (c[0] - 22) + ' ' + (c[1] - ry - h) + ' ' + (c[0] - rx) + ' ' + (c[1] - h) + ' ' + (c[0] - rx) + ' ' + c[1] + ' Z' }, 'bd-bcell-drop');
      A[liq] = si >= 2 ? [c[0] - 14, c[1] - 28] : [c[0] + rx - 10, c[1] - 4];   // 放了材料以后指水滴上部没有材料的地方
      if (si >= 2) sides[liq] = 'left';
    } else {
      svgEl(wg, 'path', { d: quad([[-C + 4, cz + 4, 0], [C - 4, cz + 4, 0], [C - 4, cz + 2 * C - 4, 0], [-C + 4, cz + 2 * C - 4, 0]]) }, 'bd-bcell-water-film');
      if (step === 'absorb') { A[liq] = Pj(-C + 16, -71); sides[liq] = 'left'; }
      else A[liq] = Pj(C - 14, 28);
    }
  }
  // 材料：洋葱内表皮是一小块透明薄膜，用镊子展平；口腔上皮是牙签在液滴里涂抹
  if (si >= 2) {
    if (!cheek) {
      var fg = svgEl(g, 'g', { 'data-part': '洋葱鳞片叶内表皮' });
      svgEl(fg, 'path', { d: quad([[dropX - 34, dropZ - 26, 2], [dropX + 30, dropZ - 30, 2], [dropX + 36, dropZ + 26, 2], [dropX - 30, dropZ + 30, 2]]) }, 'bd-bcell-film');
      A['洋葱鳞片叶内表皮'] = Pj(dropX + 10, dropZ - 17, 2);
    } else if (si === 2) {
      var tg = svgEl(g, 'g', { 'data-part': '牙签' }), tp = Pj(dropX + 6, dropZ, 4);
      svgEl(svgEl(tg, 'g', { transform: 'translate(' + tp[0] + ',' + tp[1] + ') rotate(-58)' }), 'path', { d: 'M 0 0 L 16 -4 H 300 V 4 H 16 Z' }, 'bd-bcell-toothpick');
      A['牙签'] = [tp[0] + 300 * Math.cos(-58 * Math.PI / 180) * 0.5, tp[1] + 300 * Math.sin(-58 * Math.PI / 180) * 0.5];
    }
    if (si === 2 && !cheek) bcellTweezers(g, Pj(dropX + 33, dropZ + 22, 4), -40, A);   // 夹口落在内表皮靠里的右角上
  }
  // 盖玻片：靠近我们的一边（cz）先接触水滴，绕这条边缓缓放下；放平后盖住标本
  if (si >= 3) {
    var cg = svgEl(g, 'g', { 'data-part': '盖玻片' }), ca = Math.cos(ang * Math.PI / 180), sa = Math.sin(ang * Math.PI / 180), L = 2 * C;
    var cv = [[-C, cz, 0], [C, cz, 0], [C, cz + L * ca, L * sa], [-C, cz + L * ca, L * sa]];
    if (stain > 0) {   // 碘液从左边进来，向右推进到 stain 处：前沿是一条平滑的弧，限在盖玻片以内
      var sx = -C + (L - 6) * stain, front = [], back = [], zz;
      for (var j = 0; j <= 12; j++) { zz = cz + 3 + (L - 6) * j / 12; var u = (zz - cz - C) / C; front.push([Math.min(C - 3, sx + 22 * stain * (1 - stain) * 4 * (1 - u * u) * 0.5), zz, 1]); }
      back = [[-C + 3, cz + L - 3, 1], [-C + 3, cz + 3, 1]];
      svgEl(g, 'path', { d: bioCurve(front.map(function (p) { return Pj(p[0], p[1], p[2]); }), false) + ' L ' + back.map(function (p) { return bioPt(Pj(p[0], p[1], p[2])); }).join(' L ') + ' Z' }, 'bd-bcell-stain');
    }
    var cover = svgEl(cg, 'path', { d: quad(cv) }, 'bd-bcell-cover');
    if (opts.bubbles && ang === 0) [[56, 34, 9], [-58, 62, 7], [30, 92, 6], [-66, -46, 6]].forEach(function (b) {   // 气泡：墨线粗边、中间亮，彼此分开，也不压在材料上
      var bc = Pj(b[0], b[1]);
      svgEl(cg, 'ellipse', { cx: bc[0], cy: bc[1], rx: b[2] * 1.25, ry: b[2] * 0.75 }, 'bd-bcell-air');
    });
    bcellRing(cg, [cover]);
    A['盖玻片'] = ang > 0 ? Pj(C - 24, cz + L * ca * 0.75, L * sa * 0.75) : Pj(C - 14, cz + L - 4);
    if (si === 3 && ang > 0) bcellTweezers(g, Pj(C - 40, cz + L * ca - 2, L * sa - 2), -32, A);   // 夹着盖玻片远处的一边
  }
  if (si >= 4) {   // 滴管在盖玻片左侧滴一滴碘液
    var ig = svgEl(g, 'g', { 'data-part': '碘液' }), ic = Pj(-C - 24, cz + C - 10);
    svgEl(ig, 'ellipse', { cx: ic[0], cy: ic[1], rx: 24, ry: 10 }, 'bd-bcell-iodine');
    A['碘液'] = [ic[0] - 10, ic[1]]; sides['碘液'] = 'left';
  }
  if (si === 5) {   // 吸水纸从右侧吸引，边贴着盖玻片的右边、不压在盖玻片上；贴边的一条被碘液浸湿
    var pg = svgEl(g, 'g', { 'data-part': '吸水纸' }), pz0 = cz + C - 48, pz1 = cz + C + 48;
    svgEl(pg, 'path', { d: quad([[C + 2, pz0, 0], [C + 176, pz0 - 6, 0], [C + 182, pz1, 0], [C + 2, pz1, 0]]) }, 'bd-bcell-paper');
    if (stain > 0.3) svgEl(pg, 'path', { d: quad([[C + 3, pz0 + 1, 0], [C + 8 + 40 * (stain - 0.3), pz0 + 1, 0], [C + 12 + 40 * (stain - 0.3), pz1 - 1, 0], [C + 3, pz1 - 1, 0]]) }, 'bd-bcell-paper-wet');
    A['吸水纸'] = Pj(C + 130, 28, 0);
  }
  // 滴管放在最前面
  if (si === 1 || si === 4) {
    var dg = svgEl(g, 'g', { 'data-part': '滴管' }), tip = si === 1 ? c : Pj(-C - 24, cz + C - 10);
    dropper(dg, tip[0], tip[1] - (si === 1 ? 110 : 60), { angle: si === 1 ? 0 : 18, drop: si === 1, liquidCls: si === 4 ? 'bd-bcell-iodine-fill' : 'bd-bcell-drop-fill' });
    A['滴管'] = [tip[0] + (si === 1 ? 0 : 32), tip[1] - 220];
    if (si === 4) sides['滴管'] = 'left';
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  // 名称默认在右侧；碘液、滴碘液的滴管和放了材料以后的水滴在左侧，引线不横穿盖玻片和镊子。各名称点上下错开，引线间隔至少一个字高
  Object.keys(A).forEach(function (n) { if (!sides[n]) sides[n] = 'right'; });
  var o = bioWith(opts, { elbow: true, sides: sides });
  var top = { clean: -150, drop: -360, specimen: -280, cover: -280, stain: -330, absorb: -330 }[step];
  return bioFinish(root, bcellAnchors(A, P), o, [x - (W + 10) * s, y + top * s, x + (W + 0.38 * D + 10) * s, y + (0.42 * D + T + 10) * s]);
}

// 镊子：夹口在 tip，向 deg 方向（度，图上 x 向右、y 向下）伸出约 260 长。两片钢片在尾端连在一起，向前张开再收拢到夹口
function bcellTweezers(g, tip, deg, A) {
  var tg = svgEl(g, 'g', { 'data-part': '镊子' }), r = svgEl(tg, 'g', { transform: 'translate(' + tip[0] + ',' + tip[1] + ') rotate(' + deg + ')' });
  [-1, 1].forEach(function (side) {   // 一片：夹口（0, ±1.5）→ 最开处（90, ±13）→ 尾端（262, ±5），宽从 3 到 7
    var c = function (t) { var m = 1 - t; return [2 * m * t * 70 + t * t * 262, side * (m * m * 1.5 + 2 * m * t * 22 + t * t * 5)]; };
    var out = [], inn = [];
    for (var j = 0; j <= 12; j++) {
      var t = j / 12, p = c(t), q = c(Math.min(1, t + 0.01)), p0 = c(Math.max(0, t - 0.01)), a = Math.atan2(q[1] - p0[1], q[0] - p0[0]), w = 1.5 + 2 * t;
      out.push([p[0] - Math.sin(a) * w * side, p[1] + Math.cos(a) * w * side]); inn.push([p[0] + Math.sin(a) * w * side, p[1] - Math.cos(a) * w * side]);
    }
    svgEl(r, 'path', { d: bioPoly(out.concat(inn.reverse())) + ' Z' }, 'bd-bcell-tweezers');
  });
  svgEl(r, 'path', { d: 'M 252 -9 H 266 A 9 9 0 0 1 266 9 H 252 Z' }, 'bd-bcell-tweezers');   // 尾端连在一起的一段
  var a = deg * Math.PI / 180;
  A['镊子'] = [tip[0] + Math.cos(a) * 200, tip[1] + Math.sin(a) * 200];
}

// 来回擦的双向箭头
function bcellDoubleArrow(g, a, e) {
  bioArrow(g, a, e);
  bioArrow(g, e, a);
}

// 生物分类等级：苏教版八上图 14-41（生物分类等级示意图）、人教版八上图 6-1（狼在动物分类中的位置）。
// opts = { style（'tree' 苏教：左边一列等级，右边各分类单位的方框，箭头从「种」逐级向上归并，默认 | 'pyramid' 人教：从「种」到「门」一层比一层宽，越往下成员越多、越不相似）,
//          tree（style 'tree' 的分类：[{ name, level, children }]，叶子是 level '种' 的物种；不写用教材图：猫、虎、豹、狼归到食肉目；黑猩猩、人归到哺乳纲，纲、门、界的方框横跨全部六种，黑猩猩、人上面只画一级箭头，目、科、属留给学生补）,
//          members（style 'pyramid' 各级的成员：{ 种: [...], 属: [...], … }，每级写新加进来的；不写用教材图，以狼为主角）,
//          focus（物种名：style 'tree' 时只亮这个物种往上的一串方框和箭头，其余淡出——比较两种动物的共同等级时用）, 以及共用 opts（highlight、hidden 写分类单位或等级名） }。
// (x, y) 是图的中心。scale 1 时 tree 约 1180×560，pyramid 约 1160×590（含右侧等级名）。名称是方框里的字，不另画引线。
// 结构：每个分类单位一组（名称就是分类单位，如「犬科」「狼」），每个等级的色条一组（「界」「门」…）。另返回 nodes（{ 名称: 方框中心 }，画布坐标）。
function taxonomyLadder(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent), g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var hl = opts.highlight || [], hid = opts.hidden || [], nodes = {};
  var D = (opts.style === 'pyramid' ? bcellPyramid : bcellTaxTree)(g, opts, hl, hid, nodes);
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  Object.keys(nodes).forEach(function (n) { nodes[n] = P(nodes[n]); });
  var out = bioFinish(root, {}, { highlight: hl }, [x + D[0] * s, y + D[1] * s, x + D[2] * s, y + D[3] * s]);
  Object.keys(out.parts).forEach(function (n) { if (nodes[n]) out.parts[n].anchor = nodes[n]; });
  out.nodes = nodes;
  return out;
}
var BCELL_LEVELS = ['界', '门', '纲', '目', '科', '属', '种'];

// 一个名称方框：圆角矩形里写名称；blank 时只留空框（学生填）
function bcellBox(g, c, name, cls, blank, w) {
  w = w || Math.max(96, 32 * name.length + 40);
  svgEl(g, 'rect', { x: bioR(c[0] - w / 2), y: c[1] - 26, width: bioR(w), height: 52, rx: 10 }, blank ? 'bd-callout-blank' : cls);
  if (!blank) svgEl(g, 'text', { x: bioR(c[0]), y: c[1] + 11, 'text-anchor': 'middle' }, 'bd-bcell-boxtext', name);
  return w;
}

// 苏教版图 14-41：七行等级，叶子（种）排在最下一行，每个分类单位的方框横跨它下面的成员
function bcellTaxTree(g, opts, hl, hid, nodes) {
  var tree = Array.isArray(opts.tree) ? opts.tree : BCELL_TAX_TREE, rowH = 96, top = -336, colW = 70, x0 = -520;
  var leaves = [], path = {};
  (function walk(list, chain) { list.forEach(function (n) { var c = chain.concat([n.name]); if (n.children && n.children.length) walk(n.children, c); else { leaves.push(n); path[n.name] = c; } }); })(tree, []);
  var gap = Math.min(170, 1000 / Math.max(1, leaves.length)), lx0 = x0 + colW + 40 + gap / 2;
  var lit = opts.focus && path[opts.focus] ? path[opts.focus] : null;
  var rowY = function (lv) { return top + BCELL_LEVELS.indexOf(lv) * rowH + rowH / 2; };
  // 左边一列：七个等级的色条
  BCELL_LEVELS.forEach(function (lv, i) {
    var lg = svgEl(g, 'g', { 'data-part': lv });
    svgEl(lg, 'rect', { x: x0, y: top + i * rowH, width: colW, height: rowH }, 'bd-bcell-lv bd-bcell-lv-' + i);
    svgEl(lg, 'text', { x: x0 + colW / 2, y: top + i * rowH + rowH / 2 + 11, 'text-anchor': 'middle' }, 'bd-bcell-boxtext', lv);
    nodes[lv] = [x0 + colW / 2, top + i * rowH + rowH / 2];
  });
  svgEl(g, 'path', { d: 'M ' + (x0 + colW) + ' ' + (top + 7 * rowH) + ' H ' + bioR(lx0 + (leaves.length - 0.5) * gap) }, 'bd-bcell-baseline');
  var ag = svgEl(g, 'g', {});
  // 先排叶子，再由下往上排每个分类单位：方框盖住它所有成员的横向范围
  var place = function (n, parentY) {
    var lv = n.level || '种', cy = rowY(lv), cx, kids = n.children || [], dim = lit && lit.indexOf(n.name) < 0;
    if (kids.length) {
      var xs = kids.map(function (k) { return place(k, cy); });
      var w = Math.max.apply(null, xs.map(function (q) { return q[1]; })) - Math.min.apply(null, xs.map(function (q) { return q[0]; }));
      cx = (Math.min.apply(null, xs.map(function (q) { return q[0]; })) + Math.max.apply(null, xs.map(function (q) { return q[1]; }))) / 2;
      var bw = Math.max(w, 32 * n.name.length + 40), ng = svgEl(g, 'g', { 'data-part': n.name }, dim ? 'bd-dim' : '');
      bcellBox(ng, [cx, cy], n.name, 'bd-bcell-taxon bd-bcell-lv-' + BCELL_LEVELS.indexOf(lv), hid.indexOf(n.name) >= 0, bw);
      nodes[n.name] = [cx, cy];
      kids.forEach(function (k, i) {
        // 隔了几级的成员（哺乳纲下的黑猩猩、人）：只画向上一级的箭头，中间的目、科、属留给学生补
        var ky = nodes[k.name][1], top = ky - (k.children && k.children.length ? 26 : 30), skip = ky - cy > rowH * 1.5;
        bcellUp(ag, [xs[i][2], top], [xs[i][2], skip ? ky - rowH + 30 : cy + 34], lit && lit.indexOf(k.name) < 0);
      });
      if (parentY == null && lv !== '界') bcellUp(ag, [cx, cy - 26], [cx, cy - rowH + 30], dim);
      return [cx - bw / 2, cx + bw / 2, cx];
    }
    cx = lx0 + leaves.indexOf(n) * gap;
    var lg2 = svgEl(g, 'g', { 'data-part': n.name }, dim ? 'bd-dim' : '');
    bcellBox(lg2, [cx, rowY('种')], n.name, 'bd-bcell-species', hid.indexOf(n.name) >= 0);
    nodes[n.name] = [cx, rowY('种')];
    if (parentY == null) bcellUp(ag, [cx, rowY('种') - 30], [cx, rowY('种') - rowH + 30], dim);
    return [cx - 50, cx + 50, cx];
  };
  tree.forEach(function (n) { place(n, null); });
  return [x0 - 10, top - 10, Math.max(lx0 + (leaves.length - 0.5) * gap, 120) + 10, top + 7 * rowH + 10];
}
// 向上的箭头
function bcellUp(g, a, e, dim) {
  lifeArrow(svgEl(g, 'g', {}, dim ? 'bd-dim' : ''), a, e, 'bd-bcell-up');
}

// 人教版图 6-1：从「种」到「门」六层，一层比一层宽；每层写这一级的分类单位，里面排着这一级的全部成员。
// 先定一个三角形（两条斜边照教材图，往下每 1 半宽加 0.62），再横着切成六层，各层的斜边落在同一条直线上；
// 三角形的顶点按最挤的一行往上推，保证每一行名称方框都放得进这一层
function bcellPyramid(g, opts, hl, hid, nodes) {
  var M = opts.members || BCELL_PYRAMID, lv = ['种', '属', '科', '目', '纲', '门'], acc = [], y = -320, rowH = 60, cw = function (n) { return 32 * n.length + 28; };
  var bands = [], m = 0.62, pad = 18;
  lv.forEach(function (l) {
    acc = acc.concat((M[l] && M[l].names) || M[l] || []);
    var rows = [], row = [];
    var per = Math.ceil(acc.length / Math.ceil(Math.max(1, acc.length) / 7));   // 一行最多 7 个，分几行时每行差不多一样多
    acc.forEach(function (n) { if (row.length >= per) { rows.push(row); row = []; } row.push(n); });
    if (row.length) rows.push(row);
    var h = Math.max(1, rows.length) * rowH + 28;
    bands.push({ l: l, rows: rows, h: h, y: y, taxon: (M[l] && M[l].taxon) || BCELL_PYRAMID_TAXA[l] || '',
      rw: rows.map(function (r) { return r.reduce(function (a, n) { return a + cw(n) + 12; }, 0) - 12; }) });
    y += h;
  });
  // 顶点 apex：每一行方框的上沿处，半宽 m·(y − apex) 至少是这一行的半宽加 pad
  var apex = -320;
  bands.forEach(function (b) { b.rw.forEach(function (w, j) { apex = Math.min(apex, b.y + 18 + rowH * j - (w / 2 + pad) / m); }); });
  var hw = function (yy) { return m * (yy - apex); }, maxW = 2 * hw(y);
  bands.forEach(function (b) {
    var bg = svgEl(g, 'g', { 'data-part': b.l }), y0 = b.y, y1 = b.y + b.h;
    svgEl(bg, 'path', { d: 'M ' + bioR(-hw(y0)) + ' ' + y0 + ' H ' + bioR(hw(y0)) + ' L ' + bioR(hw(y1)) + ' ' + y1 + ' H ' + bioR(-hw(y1)) + ' Z' }, 'bd-bcell-band bd-bcell-lv-' + BCELL_LEVELS.indexOf(b.l));
    // 右边写等级和这一级的分类单位，如「科　犬科」；引线从这一层的斜边水平引出
    var tx = maxW / 2 + 40, ty = b.y + b.h / 2;
    svgEl(bg, 'path', { d: 'M ' + bioR(hw(ty) + 8) + ' ' + ty + ' H ' + (tx - 12) }, 'bd-callout-line');
    svgEl(bg, 'text', { x: tx, y: ty + 11 }, 'bd-label', b.l);
    nodes[b.l] = [tx, ty];
    if (b.taxon) {
      var tg = svgEl(g, 'g', { 'data-part': b.taxon });
      if (hid.indexOf(b.taxon) >= 0) svgEl(tg, 'rect', { x: tx + 52, y: ty - 24, width: 168, height: 48, rx: 8 }, 'bd-callout-blank');
      else svgEl(tg, 'text', { x: tx + 52, y: ty + 11 }, 'bd-label', b.taxon);
      nodes[b.taxon] = [tx + 52, ty];
    }
    b.rows.forEach(function (r, j) {
      var cx = -b.rw[j] / 2, cy = b.y + 14 + rowH * j + rowH / 2;
      r.forEach(function (n) {
        var mg = svgEl(g, 'g', { 'data-part': n, 'data-level': b.l });
        bcellBox(mg, [cx + cw(n) / 2, cy], n, 'bd-bcell-species', hid.indexOf(n) >= 0, cw(n));
        if (!nodes[n]) nodes[n] = [cx + cw(n) / 2, cy];
        cx += cw(n) + 12;
      });
    });
  });
  return [-maxW / 2, -320, maxW / 2 + 300, y];
}
// 人教版图 6-1 的成员：每一级在上一级的基础上加进来的动物
var BCELL_PYRAMID = { '种': ['狼'], '属': ['郊狼'], '科': ['狐'], '目': ['虎'], '纲': ['马', '兔', '蝙蝠'], '门': ['鲫鱼', '蟾蜍', '蛇', '大山雀'] };
var BCELL_PYRAMID_TAXA = { '种': '狼', '属': '犬属', '科': '犬科', '目': '食肉目', '纲': '哺乳纲', '门': '脊索动物门' };
// 苏教版图 14-41 的分类
var BCELL_TAX_TREE = [{ name: '动物界', level: '界', children: [{ name: '脊索动物门', level: '门', children: [{ name: '哺乳纲', level: '纲', children: [{ name: '食肉目', level: '目', children: [
  { name: '猫科', level: '科', children: [{ name: '猫属', level: '属', children: [{ name: '猫' }] }, { name: '豹属', level: '属', children: [{ name: '虎' }, { name: '豹' }] }] },
  { name: '犬科', level: '科', children: [{ name: '犬属', level: '属', children: [{ name: '狼' }] }] }] }, { name: '黑猩猩' }, { name: '人' }] }] }] }];

// 生物进化树：人教版八下图 7-25（动植物进化的大致历程）、苏教版八上图 16-8（生物「进化树」）。(x, y) 是图的中心，scale 1 时约 1100×1100。
// 树干从最下面的原始生命长出，分成两大枝：左枝是动物，由单细胞动物到腔肠、扁形、线形、环节、软体、节肢、棘皮动物，再到鱼类、两栖类、爬行类，顶上分出鸟类和哺乳类；
// 右枝是植物，由藻类植物到苔藓、蕨类、裸子植物，顶上是被子植物。越往上的类群越复杂、越高等。
// opts = { blank（类群名数组：方框留空，学生把类群拖上去；hidden 同义）, route（类群名：只亮从原始生命到这个类群的一条进化路线，其余淡出）,
//          order（true：在两大枝上画由简单到复杂的方向箭头）, 以及共用 opts（highlight 写类群名） }。名称写在方框里，不另画引线。
// 结构：原始生命和每个类群各一组（名称同上）。另返回 nodes（{ 类群: 方框中心 }，画布坐标）、branch（{ 类群: 'animal' | 'plant' }）。
function evolutionTree(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent), g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var blank = (opts.blank || []).concat(opts.hidden || []), nodes = {}, branch = {};
  var arms = BCELL_EVO, lines = {}, target = null;
  Object.keys(arms).forEach(function (k) { lines[k] = bioMeasure(bioSample(arms[k].path, false, 10)); });
  Object.keys(arms).forEach(function (k) { arms[k].taxa.forEach(function (q) { branch[q[0]] = k; if (q[0] === opts.route) target = { arm: k, u: q[1] }; }); });
  var off = function (k, u) { return target && (target.arm !== k || u > target.u + 1e-6); };
  var boxW = function (name) { return Math.max(96, 32 * name.length + 40); };
  // 树干、两大枝、小枝都是有粗细的外形：先描一遍墨线、再填色，相接处连成一体，只留外轮廓。
  // 不在 route 上的部分整组淡出，画在最下层，树干和亮着的枝压在它上面
  var dimG = svgEl(g, 'g', {}, 'bd-dim'), dimInk = svgEl(dimG, 'g', {}), dimFill = svgEl(dimG, 'g', {});
  var litInk = svgEl(g, 'g', {}), litFill = svgEl(g, 'g', {});
  var put = function (dim, d, cls) { svgEl(dim ? dimInk : litInk, 'path', { d: d }, 'bd-bcell-tree-ink'); svgEl(dim ? dimFill : litFill, 'path', { d: d }, cls); };
  // 大枝：枝根半宽 20，到枝顶收到 10；route 停在这一枝中途时，路线以上的一段淡出
  Object.keys(arms).forEach(function (k) {
    var cut = !target ? 1 : target.arm === k ? Math.min(1, target.u) : 0, hw = function (u) { return 20 - 10 * u; };
    if (cut < 1) put(true, bcellTaper(lines[k], cut, 1, hw, true), 'bd-bcell-branch');
    if (cut > 0) put(false, bcellTaper(lines[k], 0, cut, hw, true), 'bd-bcell-branch');
  });
  // 小枝：从大枝上长出，根部略粗、和大枝圆滑相接，水平接到名称方框靠近大枝一侧的侧边中点
  Object.keys(arms).forEach(function (k) {
    arms[k].taxa.forEach(function (q) {
      if (q[1] >= 1) return;
      var at = bioAt(lines[k], q[1]), b = at.p, e = q[2], w = boxW(q[0]), dir = e[0] < b[0] ? 1 : -1, end = [e[0] + dir * w / 2, e[1]];
      var L = Math.hypot(end[0] - b[0], end[1] - b[1]), up = [Math.cos(at.angle), Math.sin(at.angle)], to = [(end[0] - b[0]) / L, (end[1] - b[1]) / L];
      // 起点和大枝成 35°、斜向方框一侧长出，再弯成水平接到方框
      var nx = -up[1], ny = up[0]; if (nx * (end[0] - b[0]) + ny * (end[1] - b[1]) < 0) { nx = -nx; ny = -ny; }
      var ia = [up[0] * 0.82 + nx * 0.57, up[1] * 0.82 + ny * 0.57], c1 = [b[0] + ia[0] * L * 0.35, b[1] + ia[1] * L * 0.35], c2 = [end[0] + dir * L * 0.35, end[1]];
      var pts = [];
      for (var i = 0; i <= 16; i++) { var t = i / 16, m = 1 - t; pts.push([m * m * m * b[0] + 3 * m * m * t * c1[0] + 3 * m * t * t * c2[0] + t * t * t * end[0], m * m * m * b[1] + 3 * m * m * t * c1[1] + 3 * m * t * t * c2[1] + t * t * t * end[1]]); }
      var tl = bioMeasure(pts), w0 = (20 - 10 * q[1]) * 0.75, f = Math.min(0.4, 50 / tl.len);   // 根部比大枝略细，50 内收到 6
      put(off(k, q[1]), bcellTaper(tl, 0, 1, function (u) { return 6 + (w0 - 6) * Math.pow(Math.max(0, 1 - u / f), 2); }, false), 'bd-bcell-branch');
    });
  });
  // 树干：木质，棕色；顶上分成两大枝，接缝画一道细墨线
  var trunk = 'M -82 470 C -42 420 -20 320 -35 238 L 35 238 C 20 320 42 420 82 470 Z';
  put(false, trunk, 'bd-bcell-trunk');
  svgEl(litFill, 'path', { d: 'M -35 238 H 35' }, 'bd-bcell-seam');
  if (opts.order) Object.keys(arms).forEach(function (k) {   // 枝上的方向箭头：由简单到复杂
    [0.3, 0.55, 0.8].forEach(function (u) {
      var q = bioAt(lines[k], u), c = Math.cos(q.angle), si = Math.sin(q.angle), p = q.p;
      svgEl(off(k, u) ? dimFill : litFill, 'path', { d: bioPoly([[p[0] + c * 12, p[1] + si * 12], [p[0] - c * 8 - si * 10, p[1] - si * 8 + c * 10], [p[0] - c * 8 + si * 10, p[1] - si * 8 - c * 10]]) + ' Z' }, 'bd-bcell-order');
    });
  });
  // 名称方框：淡出的方框先垫一块白底，枝条不透出来
  var box = function (name, c, cls, dim) {
    var w = boxW(name);
    if (dim) svgEl(g, 'rect', { x: bioR(c[0] - w / 2), y: c[1] - 26, width: w, height: 52, rx: 10 }, 'bd-bcell-backing');
    var bg = svgEl(g, 'g', { 'data-part': name }, dim ? 'bd-dim' : '');
    bcellBox(bg, c, name, cls, blank.indexOf(name) >= 0);
    nodes[name] = c;
  };
  box('原始生命', [0, 512], 'bd-bcell-origin', false);
  Object.keys(arms).forEach(function (k) { arms[k].taxa.forEach(function (q) { box(q[0], q[2], k === 'animal' ? 'bd-bcell-animal' : 'bd-bcell-plant', off(k, q[1])); }); });
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  Object.keys(nodes).forEach(function (n) { nodes[n] = P(nodes[n]); });
  var out = bioFinish(root, {}, { highlight: opts.highlight }, [x - 520 * s, y - 540 * s, x + 520 * s, y + 545 * s]);
  Object.keys(out.parts).forEach(function (n) { out.parts[n].anchor = nodes[n]; });
  out.nodes = nodes;
  out.branch = branch;
  return out;
}
// 沿量好的线 line 从 u0 到 u1 的一段画成有粗细的外形，hw(u) 是半宽；cap 为真时末端画成半圆，否则平头
function bcellTaper(line, u0, u1, hw, cap) {
  var L = [], R = [], n = Math.max(4, Math.round(24 * (u1 - u0))), i, q, a;
  for (i = 0; i <= n; i++) {
    var u = u0 + (u1 - u0) * i / n, w = hw(u);
    q = bioAt(line, u); a = q.angle;
    var nx = -Math.sin(a), ny = Math.cos(a);
    L.push([q.p[0] + nx * w, q.p[1] + ny * w]); R.push([q.p[0] - nx * w, q.p[1] - ny * w]);
  }
  var d = bioPoly(L), we = hw(u1);
  d += cap ? ' A ' + bioR(we) + ' ' + bioR(we) + ' 0 0 0 ' + bioPt(R[n]) : ' L ' + bioPt(R[n]);
  for (i = n - 1; i >= 0; i--) d += ' L ' + bioPt(R[i]);
  return d + ' Z';
}
// 两大枝的中线（由下往上），和长在枝上的类群：[名称, 在枝上的位置 0…1（1 是枝顶）, 方框中心]
var BCELL_EVO = {
  animal: { path: [[-12, 250], [-40, 140], [-110, 20], [-180, -110], [-225, -240], [-245, -370], [-250, -462]],
    taxa: [['单细胞动物', 0.06, [-215, 238]], ['腔肠动物', 0.16, [-260, 150]], ['扁形动物', 0.27, [-310, 62]], ['线形动物', 0.37, [10, -28]],
      ['环节动物', 0.46, [-370, -40]], ['软体动物', 0.54, [-40, -132]], ['节肢动物', 0.62, [-400, -150]], ['棘皮动物', 0.69, [-80, -246]],
      ['鱼类', 0.76, [-410, -262]], ['两栖类', 0.83, [-104, -350]], ['爬行类', 0.89, [-410, -380]], ['鸟类', 0.95, [-96, -436]], ['哺乳类', 1, [-250, -484]]] },
  plant: { path: [[12, 250], [50, 150], [130, 40], [210, -80], [260, -200], [285, -320], [290, -462]],
    taxa: [['藻类植物', 0.12, [250, 196]], ['苔藓植物', 0.34, [370, 50]], ['蕨类植物', 0.56, [420, -130]], ['裸子植物', 0.76, [110, -318]], ['被子植物', 1, [290, -484]]] }
};
