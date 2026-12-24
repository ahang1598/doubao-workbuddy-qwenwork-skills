// @requires instruments/biology.js
/* 器材 · 生物（血液和血管）：bloodCells（血液分层、血涂片），fishTailFlow（观察小鱼尾鳍内血液的流动），bloodVessels（三种血管、横切面、静脉瓣），
 * capillaryExchange（血液与组织细胞之间的物质交换），skin（皮肤的结构）。
 * 依赖 biology.js 的 bioFinish、bioFlow、bioZoom、humArrow 和小工具，接口同 cell、heart：共用 opts（scale、highlight、hidden、labels），返回 { parts, box, ... }。
 * 红细胞在这几张图里是同一种画法（bbRbc）：同一直径的圆盘，中央是直径 1/3 的同心浅区，不透明。 */

// 血液的分层与血细胞：人教版七下「血液」、苏教版七下图 10-1、10-2。(x, y) 是图形中心。
// opts = { view（'tube' 试管里加了抗凝剂的血液，默认；'smear' 显微镜下的血涂片）,
//          settle（tube：0…1 静置分层的进度，默认 1。0 时上下一样红；1 时上层淡黄色血浆约占 55%，下层红细胞，交界处一薄层白色的白细胞和血小板）,
//          blood（tube：'arterial' 鲜红，默认；'venous' 暗红。只改红细胞层和未分层血液的颜色）,
//          zoom（tube：true 时在试管右边画两个放大圈：白细胞和血小板那一层、红细胞那一层；settle 为 0 时不画）,
//          counts（smear：{ rbc, wbc, plt } 视野里红细胞、白细胞、血小板的个数，默认 { rbc: 14, wbc: 2, plt: 5 }；放不下的少画）, 以及共用 opts }。
// tube：scale 1 时试管约 110 宽、620 高，带放大圈时约 560 宽。结构：血浆、白细胞和血小板、红细胞（settle 为 0 时只有「血液」）。
// smear：scale 1 时是半径 300 的圆形视野。结构：红细胞（两面凹的圆盘，中央浅、没有细胞核）、白细胞（比红细胞大，细胞核分叶）、
//        白细胞（淋巴细胞）（圆形大核占细胞大半）、血小板（最小，两三片一簇的小碎片）。白细胞按 counts.wbc 交替画这两种。
// 另返回 tube：layers = { 名称: [上端 y, 下端 y] }（画布坐标）；smear：counts（实际画了几个）。
function bloodCells(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent), A = {}, k, box;
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, out = {};
  if (opts.view === 'smear') {
    var R = 300, field = svgEl(g, 'g', {});
    svgEl(field, 'circle', { r: R }, 'bd-blood-field');
    var c = opts.counts || {}, drawn = bbSmear(g, R - 8, { rbc: c.rbc == null ? 14 : c.rbc, wbc: c.wbc == null ? 2 : c.wbc, plt: c.plt == null ? 5 : c.plt }, 7);
    svgEl(g, 'circle', { r: R }, 'bd-blood-ring');
    for (k in drawn.at) A[k] = drawn.at[k];
    box = [x - R * s, y - R * s, x + R * s, y + R * s];
    out.counts = drawn.n;
  } else {
    // 试管：内半径 40，管口 y = −300，管底半圆的圆心 y = 250；血液从 y = −200 到管底
    var w = 40, top = -300, bc = 250, surf = -200, bot = bc + w, H = bot - surf;
    var tube = 'M ' + (-w) + ' ' + top + ' V ' + bc + ' A ' + w + ' ' + w + ' 0 0 0 ' + w + ' ' + bc + ' V ' + top;
    var id = bioUid('bd-blood-tube');
    svgEl(svgEl(g, 'clipPath', { id: id }), 'path', { d: tube + ' Z' });
    var st = Math.max(0, Math.min(1, opts.settle == null ? 1 : +opts.settle)), red = opts.blood === 'venous' ? 'bd-blood-red-v' : 'bd-blood-red-a';
    var yP = surf + 0.55 * H * st, yB = yP + 14 * st, layers = {};
    svgEl(g, 'path', { d: tube + ' Z' }, 'bd-glass-fill');
    var liq = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
    var layer = function (name, y0, y1, cls) {
      svgEl(svgEl(liq, 'g', { 'data-part': name }), 'rect', { x: -w - 4, y: y0, width: 2 * w + 8, height: y1 - y0 }, cls);
      layers[name] = [y + y0 * s, y + y1 * s];
    };
    // 红细胞层：放大小圈取上段，名称的引线指下段，两样不挤在一处
    var zr = st > 0 ? yB + (bot - yB) * 0.3 : 0;
    if (st > 0) {
      layer('血浆', surf, yP, 'bd-blood-plasma');
      layer('白细胞和血小板', yP, yB, 'bd-blood-buffy');
      layer('红细胞', yB, bot + 4, red);
      svgEl(liq, 'path', { d: 'M ' + (-w) + ' ' + yP + ' H ' + w + ' M ' + (-w) + ' ' + yB + ' H ' + w }, 'bd-blood-layer-line');
      A['血浆'] = [0, (surf + yP) / 2]; A['白细胞和血小板'] = [-20, (yP + yB) / 2]; A['红细胞'] = [0, yB + (bot - yB) * 0.74];
    } else {
      layer('血液', surf, bot + 4, red);
      A['血液'] = [0, (surf + bot) / 2];
    }
    svgEl(liq, 'path', { d: 'M ' + (-w) + ' ' + surf + ' H ' + w }, 'bd-blood-layer-line');
    svgEl(g, 'path', { d: tube }, 'bd-glass');
    // 高光只在液面以上的空管段，名称的引线都在液面以下，不会穿过它
    shine(g, 'M ' + (-w + 13) + ' ' + (top + 30) + ' V ' + (surf - 16), 6);
    svgEl(g, 'rect', { x: -w - 9, y: top - 6, width: 2 * w + 18, height: 12, rx: 6 }, 'bd-blood-rim');
    box = [x - (w + 9) * s, y + (top - 6) * s, x + (w + 9) * s, y + bot * s];
    out.layers = layers;
    if (opts.zoom && st > 0) {
      // 放大圈画在试管右边：上面一圈是白细胞和血小板，下面一圈是红细胞；名称放到试管左边
      var zg = svgEl(g, 'g', {}), Z = [[300, -110, 140], [300, 200, 140]];
      bioZoom(zg, [16, (yP + yB) / 2, 18], Z[0]);
      bioZoom(zg, [8, zr, 26], Z[1]);
      Z.forEach(function (z, i) {
        var cg = svgEl(svgEl(zg, 'g', { 'data-part': i ? '红细胞' : '白细胞和血小板' }), 'g', { transform: 'translate(' + z[0] + ',' + z[1] + ')' });
        svgEl(cg, 'circle', { r: z[2] - 4 }, 'bd-blood-field');
        bbSmear(cg, z[2] - 14, i ? { rbc: 14, wbc: 0, plt: 0, size: 0.72 } : { rbc: 0, wbc: 2, plt: 7, size: 0.85 }, i ? 3 : 5, true);
      });
      box[2] = x + 440 * s; box[1] = Math.min(box[1], y - 250 * s); box[3] = Math.max(box[3], y + 340 * s);
    }
    // 名称都放在试管左边（右边留给放大圈）
    if (opts.labels === true) opts = bioWith(opts, { labels: 'left' });
  }
  var anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var fin = bioFinish(root, anchors, bioWith(opts, { elbow: true }), box);
  for (k in out) fin[k] = out[k];
  return fin;
}

// 在 parent 的原点为心、半径 R 的圆里摆血细胞：白细胞先摆，再摆血小板（两三片一簇），最后摆红细胞，互不重叠；摆不下的不画。
// n = { rbc, wbc, plt, size（细胞大小的倍数，默认 1） }，seed 固定排法；plain 为真时不分结构组（放大圈里用）。
// 返回 { n: 实际个数, at: { 红细胞、白细胞、白细胞（淋巴细胞）、血小板: 引线落点 } }。
function bbSmear(parent, R, n, seed, plain) {
  var rnd = humRand(seed), placed = [], at = {}, got = { rbc: 0, wbc: 0, plt: 0 }, z = n.size || 1;
  var LY = '白细胞（淋巴细胞）', cand = { 红细胞: [], 白细胞: [], 血小板: [] };
  cand[LY] = [];
  var spot = function (r, pref) {
    for (var tries = 0; tries < 600; tries++) {
      var p = pref && tries < 40 ? [pref[0] + (rnd() - 0.5) * 40, pref[1] + (rnd() - 0.5) * 40] : [(rnd() * 2 - 1) * (R - r), (rnd() * 2 - 1) * (R - r)];
      if (Math.hypot(p[0], p[1]) > R - r) continue;
      if (placed.some(function (q) { return Math.hypot(q[0] - p[0], q[1] - p[1]) < q[2] + r + 10; })) continue;
      placed.push([p[0], p[1], r]);
      return p;
    }
    return null;
  };
  var grp = function (name) { return svgEl(parent, 'g', plain ? {} : { 'data-part': name }); };
  var gw = grp('白细胞'), gl = grp(LY), gp = grp('血小板'), gr = grp('红细胞');
  var wpref = [[-0.5 * R, -0.05 * R], [0.42 * R, 0.18 * R], [0.05 * R, -0.55 * R], [0.1 * R, 0.6 * R]];
  for (var i = 0; i < n.wbc; i++) {
    var lymph = i % 2 === 1, r = (lymph ? 40 : 52) * z, p = spot(r, wpref[i % 4]);
    if (!p) break;
    bbWbc(lymph ? gl : gw, p, r, lymph, rnd() * 360);
    cand[lymph ? LY : '白细胞'].push([p[0] + (p[0] < 0 ? -r * 0.7 : r * 0.7), p[1]]);
    got.wbc++;
  }
  // 血小板：一簇两三片，片与片之间留缝；一簇按一个半径 22 的圆占位
  for (i = 0; i < n.plt; ) {
    var pc = spot(22 * z, i ? null : [0.55 * R, -0.3 * R]);
    if (!pc) break;
    var m = Math.min(i === 0 ? 3 : 2, n.plt - i), a0 = rnd() * Math.PI * 2;
    for (var j = 0; j < m; j++, i++) {
      var a = a0 + j * Math.PI * 2 / m, d = m > 1 ? (m === 3 ? 12.5 : 11) * z : 0, q = [pc[0] + Math.cos(a) * d, pc[1] + Math.sin(a) * d];
      svgEl(gp, 'ellipse', { cx: bioR(q[0]), cy: bioR(q[1]), rx: bioR(7.5 * z), ry: bioR(5.5 * z), transform: 'rotate(' + bioR(a * 180 / Math.PI + 90) + ' ' + bioR(q[0]) + ' ' + bioR(q[1]) + ')' }, 'bd-blood-platelet');
      if (!j) cand['血小板'].push(q);
      got.plt++;
    }
  }
  for (i = 0; i < n.rbc; i++) {
    var pr = spot(34 * z, null);
    if (!pr) break;
    bbRbc(gr, pr, 34 * z, 1);
    cand['红细胞'].push(pr);
    got.rbc++;
  }
  // 引线落点：同类里水平引到视野边上、路上压到别的细胞最少的一个，一样少时取离边近的；
  // 和同一侧已选的落点上下至少隔 64，名称不用错开、引线不打折（实在没有才取最好的那个）
  var picked = [];
  [LY, '白细胞', '血小板', '红细胞'].forEach(function (name) {
    var list = cand[name].map(function (p) {
      var dir = p[0] < 0 ? -1 : 1;
      return { p: p, hits: placed.filter(function (q) { return (q[0] - p[0]) * dir > q[2] && Math.abs(q[1] - p[1]) < q[2] + 6; }).length };
    }).sort(function (a, b) { return a.hits - b.hits || Math.abs(b.p[0]) - Math.abs(a.p[0]); });
    if (!list.length) return;
    var ok = list.filter(function (c) { return !picked.some(function (q) { return (q[0] < 0) === (c.p[0] < 0) && Math.abs(q[1] - c.p[1]) < 64; }); });
    at[name] = (ok[0] || list[0]).p;
    picked.push(at[name]);
  });
  return { n: got, at: at };
}
// 白细胞：淡紫色细胞质，深紫色细胞核。lymph 为真时是淋巴细胞（圆核占大半个细胞）；
// 否则核分四叶：四个圆叶排成弧，叶间是比叶窄得多的细颈。先画全部墨线（叶的外圈和颈），再压核色，叶和颈连成一体。
function bbWbc(parent, p, r, lymph, rot) {
  var g = svgEl(parent, 'g', { transform: 'translate(' + bioR(p[0]) + ',' + bioR(p[1]) + ') rotate(' + bioR(rot) + ')' });
  svgEl(g, 'circle', { r: r }, 'bd-blood-wbc');
  if (lymph) { svgEl(g, 'circle', { cx: bioR(r * 0.06), r: bioR(r * 0.7) }, 'bd-blood-nucleus'); return; }
  var lobes = [[-0.44, 0.14], [-0.22, -0.27], [0.22, -0.27], [0.44, 0.14]].map(function (q) { return [q[0] * r, q[1] * r]; }), lr = r * 0.21;
  var neck = bioPoly(lobes);
  svgEl(g, 'path', { d: neck, style: 'stroke-width: ' + bioR(r * 0.15 + 4) + 'px' }, 'bd-blood-nucleus-ink');
  lobes.forEach(function (q) { svgEl(g, 'circle', { cx: bioR(q[0]), cy: bioR(q[1]), r: bioR(lr + 2) }, 'bd-blood-nucleus-dark'); });
  svgEl(g, 'path', { d: neck, style: 'stroke-width: ' + bioR(r * 0.15) + 'px' }, 'bd-blood-nucleus-core');
  lobes.forEach(function (q) { svgEl(g, 'circle', { cx: bioR(q[0]), cy: bioR(q[1]), r: bioR(lr) }, 'bd-blood-nucleus-fill'); });
}

// 红细胞：圆盘半径 r，中央直径 1/3 的同心浅区。k 是含氧的程度：1 鲜红（动脉血），0 蓝紫（静脉血），中间按比例混。
// sq 小于 1 时按透视上下压扁，浅区一起压。不透明。
function bbRbc(parent, p, r, k, sq) {
  k = k == null ? 1 : Math.max(0, Math.min(1, k));
  var g = svgEl(parent, 'g', { transform: 'translate(' + bioR(p[0]) + ',' + bioR(p[1]) + ')' }), ry = bioR(r * (sq || 1)), rx = bioR(r);
  var mix = function (a, v) {
    if (k < 1) svgEl(g, 'ellipse', { rx: a[0], ry: a[1] }, v);
    if (k > 0) svgEl(g, 'ellipse', k < 1 ? { rx: a[0], ry: a[1], 'fill-opacity': bioR(k) } : { rx: a[0], ry: a[1] }, v.replace(/-v$/, '-a'));
  };
  mix([rx, ry], 'bd-blood-rbc-fill-v');
  mix([bioR(r / 3), bioR(ry / 3)], 'bd-blood-rbc-hi-v');
  svgEl(g, 'ellipse', { rx: rx, ry: ry, style: r < 8 ? 'stroke-width: 1.5px' : '' }, 'bd-blood-rbc-ink');
  return g;
}

// 管子的外形：沿中线 pts（几个点，按 bioCurve 连成平滑曲线）由宽 w0 渐变到 w1，两端是半圆头。返回闭合路径。
function bbTubePath(pts, w0, w1) {
  var c = bioSample(pts, false, 10), m = bioMeasure(c), L = [], R = [];
  c.forEach(function (p, i) {
    var a = c[Math.max(0, i - 1)], b = c[Math.min(c.length - 1, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    var nx = -(b[1] - a[1]) / d, ny = (b[0] - a[0]) / d, h = (w0 + (w1 - w0) * m.cum[i] / (m.len || 1)) / 2;
    L.push([p[0] + nx * h, p[1] + ny * h]); R.push([p[0] - nx * h, p[1] - ny * h]);
  });
  var h0 = bioR(w0 / 2), h1 = bioR(w1 / 2);
  return bioPoly(L) + ' A ' + h1 + ' ' + h1 + ' 0 0 0 ' + bioPt(R[R.length - 1]) + ' L ' + R.slice(0, -1).reverse().map(bioPt).join(' L ') +
    ' A ' + h0 + ' ' + h0 + ' 0 0 0 ' + bioPt(L[0]) + ' Z';
}
// 沿取样后的折线 pts 排一行红细胞的圆心：离中线 off，间距 gap，整行向前挪 shift
function bbAlong(pts, off, gap, shift) {
  var q = !off ? pts : pts.map(function (p, i) {
    var a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [p[0] - (b[1] - a[1]) / L * off, p[1] + (b[0] - a[0]) / L * off];
  });
  var line = bioMeasure(q), out = [];
  if (!line.len) return out;
  for (var d = ((shift % gap) + gap) % gap; d < line.len; d += gap) out.push(bioAt(line, d / line.len).p);
  return out;
}
// 从候选圆心里依次挑，和已挑的不重叠（圆心距至少 2r + pad）、不碰 avoid(p) 为真的位置
function bbKeep(list, r, pad, avoid) {
  var kept = [];
  list.forEach(function (c) {
    if (avoid && avoid(c.p)) return;
    if (kept.some(function (q) { return Math.hypot(q.p[0] - c.p[0], q.p[1] - c.p[1]) < 2 * r + pad; })) return;
    kept.push(c);
  });
  return kept;
}
// 圆（圆心 p、半径 r）碰到多边形 poly（点列）：圆心在里面，或离某条边不到 r
function bbHits(poly, p, r) {
  if (humInside(poly, p[0], p[1])) return true;
  for (var i = 0; i < poly.length; i++) {
    var a = poly[i], b = poly[(i + 1) % poly.length], dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1;
    var u = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L));
    if (Math.hypot(a[0] + dx * u - p[0], a[1] + dy * u - p[1]) < r) return true;
  }
  return false;
}

// —— 三种血管的网（bloodVessels 的 network、fishTailFlow 的视野共用）。原点是毛细血管网中央，单位同 scale 1 ——
// 动脉从图左进来（主干宽 36 → 30），分成上下两支（28 → 18），再各分两条最小的动脉（18 → 9）；最小的动脉连进毛细血管网（宽 9，只比一个红细胞略宽），
// 网眼是一个个三角和四边形；网的右边汇成四条小静脉（9 → 24）、两支静脉（24 → 40），最后汇入图右的静脉主干（宽 48，比动脉主干粗）。
// 分叉处子管的起点宽不小于父管的终点宽（汇合处反过来），父管的圆头藏在子管里，会合处不起包。
// 每条边 [类型, 起点, 终点, 起点宽, 终点宽, 弯度]；类型 a 动脉、c 毛细血管、v 静脉，方向都是血流方向。
var BB_NODE = {
  a0: [-480, 40], a1: [-250, 22], a2: [-178, -64], a3: [-170, 94],
  c1: [-112, -134], c2: [-104, -30], c3: [-100, 58], c4: [-108, 146],
  n1: [-44, -160], n2: [-38, -88], n3: [-46, -14], n4: [-34, 54], n5: [-46, 120],
  n7: [34, -144], n8: [42, -70], n9: [28, 6], n10: [44, 82], n11: [32, 150],
  v9: [106, -154], v10: [114, -62], v11: [102, 36], v12: [116, 130],
  v2: [186, -100], v3: [178, 84], v1: [262, -14], v0: [480, -36]
};
// 由节点表和边表算出每条边的中线点列；map 把节点坐标换到别处（尾鳍视野里竖向拉开，铺满圆形视野）
function bbNet(map) {
  return BB_EDGE.map(function (e) {
    var a = map(BB_NODE[e[1]]), b = map(BB_NODE[e[2]]), L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    var mid = [(a[0] + b[0]) / 2 - (b[1] - a[1]) / L * e[5], (a[1] + b[1]) / 2 + (b[0] - a[0]) / L * e[5]];
    return { t: e[0], pts: [a, mid, b], w0: e[3], w1: e[4] };
  });
}
var BB_EDGE = [
  ['a', 'a0', 'a1', 36, 30, 0], ['a', 'a1', 'a2', 28, 18, -10], ['a', 'a1', 'a3', 28, 18, 10],
  ['a', 'a2', 'c1', 18, 9, 6], ['a', 'a2', 'c2', 18, 9, -6], ['a', 'a3', 'c3', 18, 9, -6], ['a', 'a3', 'c4', 18, 9, 6],
  ['c', 'c1', 'n1', 9, 9, 4], ['c', 'c1', 'n2', 9, 9, -4], ['c', 'c2', 'n2', 9, 9, 4], ['c', 'c2', 'n3', 9, 9, -4],
  ['c', 'c3', 'n3', 9, 9, 4], ['c', 'c3', 'n4', 9, 9, -4], ['c', 'c4', 'n4', 9, 9, 4], ['c', 'c4', 'n5', 9, 9, -4],
  ['c', 'n1', 'n7', 9, 9, -6], ['c', 'n2', 'n7', 9, 9, 6], ['c', 'n2', 'n8', 9, 9, -5], ['c', 'n3', 'n8', 9, 9, 6],
  ['c', 'n3', 'n9', 9, 9, -5], ['c', 'n4', 'n9', 9, 9, 5], ['c', 'n4', 'n10', 9, 9, -6], ['c', 'n5', 'n10', 9, 9, 5], ['c', 'n5', 'n11', 9, 9, -6],
  ['c', 'n8', 'n7', 9, 9, 5], ['c', 'n10', 'n11', 9, 9, -5],
  ['c', 'n7', 'v9', 9, 9, -4], ['c', 'n8', 'v9', 9, 9, 5], ['c', 'n8', 'v10', 9, 9, -4], ['c', 'n9', 'v10', 9, 9, 5],
  ['c', 'n9', 'v11', 9, 9, -4], ['c', 'n10', 'v11', 9, 9, 5], ['c', 'n10', 'v12', 9, 9, -4], ['c', 'n11', 'v12', 9, 9, 5],
  ['v', 'v9', 'v2', 9, 24, 6], ['v', 'v10', 'v2', 9, 24, -6], ['v', 'v11', 'v3', 9, 24, 6], ['v', 'v12', 'v3', 9, 24, -6],
  ['v', 'v2', 'v1', 24, 40, 10], ['v', 'v3', 'v1', 24, 40, -10], ['v', 'v1', 'v0', 48, 50, 0]
];
var BB_NET = bbNet(function (p) { return p; });
var BB_NAME = { a: '动脉', c: '毛细血管', v: '静脉' }, BB_FIELD = null;

// 画网：先画全部墨线外形（填墨色、外描 3），再按类型分组压填色，会合处连成一体。fill 给每类的填色样式类（{ a, c, v }），
// paint 可另给某类的填色（如渐变 url）。红细胞画在管腔以内（按全部管子的外形裁），t 是时刻，k(type, p) 给每个红细胞的含氧程度。
function bbNetDraw(g, fill, paint, t, k, net) {
  net = net || BB_NET;
  var ink = svgEl(g, 'g', {}), cid = bioUid('bd-blood-lumen'), clip = svgEl(g, 'clipPath', { id: cid });
  net.forEach(function (e) { e.d = bbTubePath(e.pts, e.w0, e.w1); svgEl(ink, 'path', { d: e.d }, 'bd-blood-net-ink'); svgEl(clip, 'path', { d: e.d }); });
  // 每类一个结构组（墨线外形 + 填色），高亮时光圈套在墨线外面；组上再压一层全部的填色，盖住各组墨线在会合处留下的接缝
  var fills = function (parent, ty) {
    net.filter(function (e) { return e.t === ty; }).forEach(function (e) {
      svgEl(parent, 'path', paint && paint[ty] ? { d: e.d, fill: paint[ty] } : { d: e.d }, fill[ty]);
    });
  };
  ['c', 'a', 'v'].forEach(function (ty) {
    var pg = svgEl(g, 'g', { 'data-part': BB_NAME[ty] });
    net.filter(function (e) { return e.t === ty; }).forEach(function (e) { svgEl(pg, 'path', { d: e.d }, 'bd-blood-net-ink'); });
    fills(pg, ty);
  });
  var top = svgEl(g, 'g', {});
  ['c', 'a', 'v'].forEach(function (ty) { fills(top, ty); });
  // 红细胞：动脉里快，静脉里慢一些，毛细血管里最慢、单行通过；粗管里排两三道。t 每增加 1，动脉里的红细胞走 400。
  var speed = { a: 400, c: 90, v: 220 }, gap = { a: 26, c: 22, v: 24 }, r = 3.6, list = [];
  ['c', 'a', 'v'].forEach(function (ty) {
    net.forEach(function (e, ei) {
      if (e.t !== ty) return;
      var w = Math.min(e.w0, e.w1), lanes = w >= 44 ? [-14, -4.5, 4.5, 14] : w >= 32 ? [-10, 0, 10] : w >= 18 ? [-4.5, 4.5] : [0], pts = bioSample(e.pts, false, 10);
      lanes.forEach(function (off, li) {
        bbAlong(pts, off, gap[ty], t * speed[ty] + li * 11 + ei * 7).forEach(function (p) { list.push({ p: p, ty: ty }); });
      });
    });
  });
  var cg = svgEl(g, 'g', { 'clip-path': 'url(#' + cid + ')' });
  bbKeep(list, r, 1.5).forEach(function (c) { bbRbc(cg, c.p, r, k(c.ty, c.p)); });
}

// 三种血管：人教版七下图 4-35、4-36、4-38，苏教版七下图 10-5。(x, y) 是图形中心。
// opts = { view（'network' 三种血管的关系，默认：动脉分支成毛细血管网再汇入静脉；'cross' 横切面：动脉管壁厚、管腔小，静脉管壁薄、管腔大，
//               毛细血管壁只有一层上皮细胞、只容红细胞单行通过；'valve' 纵剖的一段四肢静脉和静脉瓣）,
//          t（network、valve：红细胞的时刻）, arrows（network：默认 true，画动脉、静脉主干旁的血流方向箭头）,
//          dir（valve：1 血液流向心脏，默认，静脉瓣贴向管壁、打开；−1 血液倒流，瓣膜被推向中间、关闭）,
//          open（valve：0…1 瓣膜开的程度，不写时按 dir）, 以及共用 opts }。
// network：scale 1 时约 690×365，动脉血红、静脉血蓝紫，毛细血管里由红渐变到蓝紫。结构：动脉、毛细血管、静脉。
// cross：约 600×320，动脉在左、静脉在右、毛细血管在下中。结构：动脉、静脉、毛细血管。
// valve：约 280×560，图的上方通向心脏，瓣膜所在的一段管壁向外鼓（静脉窦）。结构：静脉、静脉瓣。另返回 valve = '开' / '关'。
function bloodVessels(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = +opts.t || 0, root = lifeRoot(parent), A = {}, k, box, out = {};
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var view = opts.view || 'network';
  if (view === 'cross') {
    bbCross(g, A);
    box = [-300, -140, 300, 180];
  } else if (view === 'valve') {
    var open = opts.open != null ? Math.max(0, Math.min(1, +opts.open)) : (opts.dir < 0 ? 0 : 1);
    bbValve(g, A, open, opts.dir < 0 ? -1 : 1, t);
    out.valve = open > 0.5 ? '开' : '关';
    box = [-120, -280, 120, 280];
  } else {
    box = [-345, -180, 345, 185];
    var id = bioUid('bd-blood-cap'), bid = bioUid('bd-blood-net'), defs = svgEl(g, 'defs', {});
    var lg = svgEl(defs, 'linearGradient', { id: id, gradientUnits: 'userSpaceOnUse', x1: -110, y1: 0, x2: 110, y2: 0 });
    svgEl(lg, 'stop', { offset: 0, style: 'stop-color: var(--bio-artery-lite)' });
    svgEl(lg, 'stop', { offset: 1, style: 'stop-color: var(--bio-vein-lite)' });
    svgEl(svgEl(defs, 'clipPath', { id: bid }), 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] });
    var ng = svgEl(g, 'g', { 'clip-path': 'url(#' + bid + ')' });
    bbNetDraw(ng, { a: 'bd-blood-net-a', c: '', v: 'bd-blood-net-v' }, { c: 'url(#' + id + ')' }, t, function (ty, p) {
      return ty === 'a' ? 1 : ty === 'v' ? 0 : (110 - p[0]) / 220;
    });
    if (opts.arrows !== false) { humArrow(g, [[-335, 90], [-272, 90]]); humArrow(g, [[268, 64], [335, 64]]); }
    A['动脉'] = [-300, 26]; A['静脉'] = [300, -18]; A['毛细血管'] = [74, 141]; A['毛细血管.左'] = [-77, 133];
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  var fin = bioFinish(root, anchors, bioWith(opts, { elbow: true }), [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s]);
  for (k in out) fin[k] = out[k];
  return fin;
}

// 横切面：动脉（中膜是厚厚的一圈平滑肌）、静脉（壁薄，管腔大，略扁、上侧微凹）、毛细血管（一层扁平上皮细胞围成，管腔只容一个红细胞）
function bbCross(g, A) {
  // 动脉：外径 100，管壁约 46（外膜 10、中膜 30、内膜 6），管腔半径 54
  var ag = svgEl(g, 'g', { 'data-part': '动脉', transform: 'translate(-170,-20)' });
  svgEl(ag, 'circle', { r: 100 }, 'bd-blood-wall');
  svgEl(ag, 'circle', { r: 90 }, 'bd-blood-media');
  svgEl(ag, 'circle', { r: 60 }, 'bd-blood-wall');
  svgEl(ag, 'circle', { r: 54 }, 'bd-blood-lumen-a');
  [[-20, -18], [20, -6], [-4, 26]].forEach(function (p) { bbRbc(ag, p, 12, 1); });
  svgEl(ag, 'circle', { r: 100 }, 'bd-blood-face-ink');
  // 静脉：左右对称的扁圆（半轴 124 × 90），上侧中间向里凹；内轮廓由外轮廓沿法线向里收 16，管壁处处一样厚
  var vg = svgEl(g, 'g', { 'data-part': '静脉', transform: 'translate(170,-20)' });
  var vo = [], vi = [], N = 48, i;
  for (i = 0; i < N; i++) {
    var a = i / N * Math.PI * 2, da = ((a - 1.5 * Math.PI + 3 * Math.PI) % (2 * Math.PI)) - Math.PI, f = 1 - 0.3 * Math.exp(-da * da / 0.3);
    vo.push([Math.cos(a) * 124, Math.sin(a) * 90 * f]);
  }
  var vs = bioSample(vo, true, 4);
  vs.slice(0, -1).forEach(function (p, j, arr) {
    var a = arr[(j - 1 + arr.length) % arr.length], b = arr[(j + 1) % arr.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    var nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L;
    if (nx * -p[0] + ny * -p[1] < 0) { nx = -nx; ny = -ny; }
    vi.push([p[0] + nx * 16, p[1] + ny * 16]);
  });
  svgEl(vg, 'path', { d: bioCurve(vo, true) }, 'bd-blood-wall');
  svgEl(vg, 'path', { d: bioPoly(vi) + ' Z' }, 'bd-blood-lumen-v');
  [[-62, 8], [-18, -16], [28, 14], [70, -10], [-26, 42]].forEach(function (p) { bbRbc(vg, p, 12, 0); });
  svgEl(vg, 'path', { d: bioCurve(vo, true) }, 'bd-blood-face-ink');
  // 毛细血管：外径 23，管腔半径 15，三个扁平上皮细胞围成一圈，扁核在管壁环带以内；管腔里一个红细胞
  var cg = svgEl(g, 'g', { 'data-part': '毛细血管', transform: 'translate(0,140)' });
  svgEl(cg, 'circle', { r: 23 }, 'bd-blood-wall');
  svgEl(cg, 'circle', { r: 15 }, 'bd-blood-lumen-a');
  bbRbc(cg, [0, 0], 12, 1);
  for (i = 0; i < 3; i++) {
    var b = (i / 3 + 0.08) * Math.PI * 2, c = Math.cos(b), si = Math.sin(b), m = b + Math.PI / 3, nx = bioR(Math.cos(m) * 19), ny = bioR(Math.sin(m) * 19);
    svgEl(cg, 'path', { d: 'M ' + bioPt([c * 15, si * 15]) + ' L ' + bioPt([c * 23, si * 23]) }, 'bd-blood-cell-line');
    svgEl(cg, 'ellipse', { cx: nx, cy: ny, rx: 6, ry: 1.8, transform: 'rotate(' + bioR(m * 180 / Math.PI + 90) + ' ' + nx + ' ' + ny + ')' }, 'bd-blood-endo-nucleus');
  }
  svgEl(cg, 'circle', { r: 23 }, 'bd-blood-face-ink');
  A['动脉'] = [-270, -20]; A['静脉'] = [294, -20]; A['毛细血管'] = [-23, 140];
}

// 纵剖的静脉和一对静脉瓣：管壁在左右两侧，图的上方通向心脏。瓣膜附着在管壁上（y = 44…64），游离缘朝上；附着的那一段管壁向外鼓（静脉窦）。
// open 1 时瓣膜贴向管壁，血液向上流；0 时两片瓣膜的游离缘在中间合拢，倒流的血液灌进瓣膜和管壁之间，被挡住。
function bbValve(g, A, open, dir, t) {
  var W = 70, wall = 18, top = -270, bot = 270, yc = 10, HB = 75;
  var xi = function (yy) { return W + (Math.abs(yy - yc) < HB ? 22 * (1 + Math.cos(Math.PI * (yy - yc) / HB)) / 2 : 0); };
  var ys = [];
  for (var yy = top; yy <= bot; yy += 5) ys.push(yy);
  var lumen = ys.map(function (q) { return [xi(q), q]; }).concat(ys.slice().reverse().map(function (q) { return [-xi(q), q]; }));
  svgEl(g, 'path', { d: bioPoly(lumen) + ' Z' }, 'bd-blood-net-v');
  var vg = svgEl(g, 'g', { 'data-part': '静脉' }), n = Math.round((bot - top) / 46), step = (bot - top) / n;
  [-1, 1].forEach(function (k) {
    var band = ys.map(function (q) { return [k * xi(q), q]; }).concat(ys.slice().reverse().map(function (q) { return [k * (xi(q) + wall), q]; }));
    svgEl(vg, 'path', { d: bioPoly(band) + ' Z' }, 'bd-blood-wall-flat');
    var d = '';   // 管壁上的细胞分界：整段平分成 n 格
    for (var i = 1; i < n; i++) { var q = top + i * step; d += 'M ' + bioR(k * xi(q)) + ' ' + bioR(q) + ' H ' + bioR(k * (xi(q) + wall)) + ' '; }
    svgEl(vg, 'path', { d: d }, 'bd-blood-cell-line');
  });
  // 瓣膜：附着在 (±xi, 44…64)，游离缘的尖从中间 (±3, −24) 移到贴壁
  var pg = svgEl(svgEl(g, 'g', {}), 'g', { 'data-part': '静脉瓣' }), leaves = [];
  [1, -1].forEach(function (k) {
    var tip = [k * (3 + (xi(-50) - 17) * open), -24 - 26 * open], base0 = [k * xi(64), 64], base1 = [k * xi(44), 44];
    var cIn = [(tip[0] + base0[0]) / 2 - k * 10, (tip[1] + base0[1]) / 2 + 14];
    var cOut = [(tip[0] + base1[0]) / 2 + k * 4, (tip[1] + base1[1]) / 2 - 4];
    var d = 'M ' + bioPt(base0) + ' Q ' + bioPt(cIn) + ' ' + bioPt(tip) + ' Q ' + bioPt(cOut) + ' ' + bioPt(base1) + ' Z';
    leaves.push([base0, cIn, tip, cOut, base1]);
    svgEl(pg, 'path', { d: d }, 'bd-blood-valve');
    if (k > 0) A['静脉瓣'] = [(base0[0] + base1[0] + 2 * tip[0]) / 4, (base0[1] + base1[1] + 2 * tip[1]) / 4 + 6];
  });
  // 血流方向：开时中间一支向上；关时两支从上往下，灌进瓣膜外侧
  var arrows = dir > 0 ? [[[0, 220], [0, -200]]] : [[[-26, -210], [-38, -100], [-50, -22]], [[26, -210], [38, -100], [50, -22]]];
  // 红细胞：开时在箭头两侧自下而上走过整段；关时只在中间一道往下退，到瓣膜上方为止。碰到瓣膜和箭头的不画，按管腔裁齐两端
  var lanes = open > 0.5 || dir > 0 ? [[[-36, bot + 10], [-36, top - 10]], [[36, bot + 10], [36, top - 10]]] : [[[0, top - 10], [0, -40]]];
  var polys = leaves.map(function (q) { return bioSample(q, false, 4); }), list = [];
  lanes.forEach(function (l, i) { bbAlong(bioSample(l, false, 4), 0, 34, (open > 0.5 || dir > 0 ? t : t * 0.4) * 170 + i * 17).forEach(function (p) { list.push({ p: p }); }); });
  var heads = arrows.map(function (pts) { return bbArrowShape(pts); });
  var cid = bioUid('bd-blood-valve'), cg = svgEl(g, 'g', { 'clip-path': 'url(#' + cid + ')' });
  svgEl(svgEl(g, 'clipPath', { id: cid }), 'path', { d: bioPoly(lumen) + ' Z' });
  bbKeep(list, 9, 4, function (p) { return polys.concat(heads).some(function (q) { return bbHits(q, p, 12); }); }).forEach(function (c) { bbRbc(cg, c.p, 9, 0); });
  g.appendChild(pg.parentNode);
  var ink = '';
  [-1, 1].forEach(function (k) { [0, wall].forEach(function (o) { ink += bioPoly(ys.map(function (q) { return [k * (xi(q) + o), q]; })) + ' '; }); });
  svgEl(g, 'path', { d: ink }, 'bd-blood-face-ink');
  heads.forEach(function (q) { svgEl(g, 'path', { d: bioPoly(q) + ' Z' }, 'bd-blood-flow'); });
  A['静脉'] = [-W - wall / 2, -160]; A['静脉.右'] = [W + wall / 2, -160];
}
// 粗箭头（焦点色）的外形点列：沿折线 pts，杆宽 18，箭头宽 40、长 30
function bbArrowShape(pts) {
  var line = bioMeasure(bioSample(pts, false, 8)), w = 9, hl = 30, hw = 20, L = line.len - hl, left = [], right = [];
  for (var i = 0; i <= 24; i++) {
    var q = bioAt(line, i / 24 * L / line.len), c = Math.cos(q.angle), s = Math.sin(q.angle);
    left.push([q.p[0] + s * w, q.p[1] - c * w]); right.push([q.p[0] - s * w, q.p[1] + c * w]);
  }
  var e = bioAt(line, 1).p, b = bioAt(line, L / line.len), c2 = Math.cos(b.angle), s2 = Math.sin(b.angle);
  return left.concat([[b.p[0] + s2 * hw, b.p[1] - c2 * hw], e, [b.p[0] - s2 * hw, b.p[1] + c2 * hw]], right.reverse());
}

// 观察小鱼尾鳍内血液的流动：人教版七下「血流的管道——血管」实验，苏教版七下图 10-8、10-9。(x, y) 是图形中心。
// opts = { view（'setup' 装置，默认：湿棉絮包住小鱼头部的鳃盖和躯干，露出口和尾部，平放在培养皿里，尾鳍上盖载玻片；
//               'field' 低倍显微镜下尾鳍里的血管：血液从主干流向分支的是动脉，由分支汇集到主干的是静脉，红细胞单行通过的是毛细血管）,
//          t（field：红细胞流动的时刻；动脉里最快，毛细血管里最慢）, arrows（field：true 时画动脉、静脉里的血流方向箭头）, 以及共用 opts }。
// setup：scale 1 时约 700×460。从斜上方看：培养皿是椭圆（短轴是长轴的 0.6），平放的鱼按同一比例上下压扁。结构：湿棉絮、载玻片、培养皿。
// field：半径 300 的圆形视野，血管都画成显微镜下的样子（红细胞都是红色，靠流向和粗细判断）。结构：动脉、毛细血管、静脉。
function fishTailFlow(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent), A = {}, k, box;
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  if (opts.view === 'field') {
    var R = 300, id = bioUid('bd-blood-field');
    svgEl(svgEl(g, 'clipPath', { id: id }), 'circle', { r: R });
    var fg = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
    svgEl(fg, 'circle', { r: R }, 'bd-blood-fin');
    // 网和 network 同一张，节点竖向拉开 1.5 倍铺满视野（管径不变）
    var FM = function (p) { return [p[0] * 1.06, p[1] * 1.5]; };
    bbNetDraw(fg, { a: 'bd-blood-net-plasma', c: 'bd-blood-net-plasma', v: 'bd-blood-net-plasma' }, null, +opts.t || 0, function () { return 1; }, BB_FIELD || (BB_FIELD = bbNet(FM)));
    // 流向箭头放在分叉处的空白里：动脉的指向两条分支之间，静脉的指向两支汇合处
    if (opts.arrows) { humArrow(g, [[-222, 33], [-168, 33]]); humArrow(g, [[174, -21], [228, -21]]); }
    svgEl(g, 'circle', { r: R }, 'bd-blood-ring');
    A['动脉'] = [-270, 34]; A['静脉'] = [270, -22]; A['毛细血管'] = FM([74, 141]); A['毛细血管.左'] = FM([-77, 133]);
    box = [-R, -R, R, R];
  } else {
    box = bbSetup(g, A);
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; }, anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  return bioFinish(root, anchors, bioWith(opts, { elbow: true }), [x + box[0] * s, y + box[1] * s, x + box[2] * s, y + box[3] * s]);
}

// 装置：斜上方看的培养皿（椭圆 330 × 198，皿壁高 36），鱼头朝左平放在皿底、按同一视角上下压成 0.6；
// 湿棉絮从鳃盖包到尾柄前，顺着鱼身向尾柄收窄；尾鳍上盖一片摆正的载玻片，只比尾鳍略大。返回 box。
function bbSetup(g, A) {
  var rx = 330, ry = 198, h = 36, kq = ry / rx, fx = -20, fy = 34, fs = 0.75;
  var F = function (p) { return [fx + fs * p[0], fy + fs * kq * p[1]]; };
  var dish = svgEl(g, 'g', { 'data-part': '培养皿' });
  svgEl(dish, 'path', { d: 'M ' + (-rx) + ' 0 A ' + rx + ' ' + ry + ' 0 0 1 ' + rx + ' 0 V ' + h + ' A ' + rx + ' ' + ry + ' 0 0 1 ' + (-rx) + ' ' + h + ' Z' }, 'bd-blood-dish');
  svgEl(dish, 'ellipse', { cx: 0, cy: h, rx: rx - 12, ry: ry - 6 }, 'bd-blood-dish-line');
  // 鱼：用 fish 外形，上下压扁；墨线不跟着压，粗细不变。背鳍、腹鳍、臀鳍、胸鳍收在棉絮里，不画；其余外形里的结构组不登记
  var fish = svgEl(g, 'g', { transform: 'translate(0,' + fy + ') scale(1,' + bioR(kq * 100) / 100 + ') translate(0,' + (-fy) + ')' });
  art(fish, 'fish', fx, fy, { scale: fs }).front();
  [].forEach.call(fish.querySelectorAll('[data-part]'), function (e) {
    if (/^(背鳍|腹鳍|臀鳍|胸鳍)$/.test(e.getAttribute('data-part'))) e.parentNode.removeChild(e); else e.removeAttribute('data-part');
  });
  [].forEach.call(fish.querySelectorAll('path, ellipse, circle, line, polyline, polygon'), function (e) { e.setAttribute('vector-effect', 'non-scaling-stroke'); });
  // 湿棉絮（鱼的坐标）：上下沿离鱼身约 16，从鳃盖（x ≈ −214）包到尾柄前（x ≈ 152），越往尾柄越窄；几处折角是布料的褶
  var runs = [
    [[-214, -104], [-170, -117], [-122, -123]],
    [[-122, -123], [-60, -125], [0, -121], [48, -112]],
    [[48, -112], [100, -96], [146, -80]],
    [[146, -80], [156, -34], [152, 22], [146, 72]],
    [[146, 72], [100, 88], [50, 100]],
    [[50, 100], [0, 106], [-60, 108], [-120, 104]],
    [[-120, 104], [-170, 98], [-216, 90]],
    [[-216, 90], [-224, 40], [-228, -4]],
    [[-228, -4], [-224, -56], [-214, -104]]
  ];
  var cd = runs.map(function (r, i) { var d = bioCurve(r.map(F), false); return i ? d.replace(/^M [^C]*/, '') : d; }).join(' ') + ' Z';
  svgEl(svgEl(g, 'g', { 'data-part': '湿棉絮' }), 'path', { d: cd }, 'bd-blood-cotton');
  // 载玻片：盖在尾鳍上（尾鳍 x 150…244、y −26…94），摆正，四边各比尾鳍宽出约 10，整片在皿底内壁线以内
  var sl = svgEl(g, 'g', { 'data-part': '载玻片' });
  svgEl(sl, 'rect', { x: 140, y: -38, width: 114, height: 144, rx: 3 }, 'bd-blood-slide');
  // 前半圈皿壁的上沿，压在鱼和棉絮前面
  svgEl(dish, 'path', { d: 'M ' + (-rx) + ' 0 A ' + rx + ' ' + ry + ' 0 0 0 ' + rx + ' 0' }, 'bd-blood-face-ink');
  svgEl(dish, 'path', { d: 'M ' + (-rx) + ' 0 A ' + rx + ' ' + ry + ' 0 0 1 ' + rx + ' 0' }, 'bd-blood-face-ink');
  shine(g, 'M ' + bioPt([-rx + 34, 60]) + ' Q ' + bioPt([-rx + 70, 150]) + ' ' + bioPt([-rx + 150, 196]), 5);
  A['湿棉絮'] = F([-60, 0]); A['载玻片'] = [248, -24]; A['培养皿'] = [rx - 6, 56];
  return [-350, -ry - 10, 350, ry + h + 10];
}

// 血液与组织细胞之间的物质交换：人教版七下图 4-37，苏教版七下图 10-16 右下放大图。(x, y) 是毛细血管中线的中点，scale 1 时 760×520。
// 毛细血管纵剖，横贯全图，管壁只有一层扁平上皮细胞；管腔只比红细胞略宽，红细胞单行通过，从图左流到图右，由动脉血（红）变成静脉血（蓝紫）。
// 上下两排是组织细胞，泡在组织液里。氧和营养物质由血液穿过毛细血管壁进入组织细胞，二氧化碳和废物由组织细胞进入血液。
// opts = { t（0…1 循环的时刻：红细胞和物质颗粒走一趟；0 和 1 是同一画面）,
//          gas（默认 true：只画氧和二氧化碳；false 时左边画氧、二氧化碳，右边画营养物质、废物）,
//          clip（半径，画布单位：裁成以 (x, y) 为心的圆，放进 bioZoom 的放大圈，接 bloodCirculation 的 spots.body）, 以及共用 opts }。
// 结构：毛细血管、红细胞、组织细胞、组织液。物质名称（氧、二氧化碳、营养物质、废物）写在箭头旁，不算结构；scale 小于 0.8 时字放不下，不写，页面在图旁写颗粒图例。
function capillaryExchange(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = ((+opts.t || 0) % 1 + 1) % 1, gas = opts.gas !== false;
  var root = lifeRoot(parent), host = lifeClip(root, opts.clip, x, y), A = {}, k;
  var g = svgEl(host, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  // 红细胞半径 24，管腔半高 28（约 1.17 倍），管壁厚 14；组织细胞一排五个，中心距 150，和管壁之间是一道组织液
  var W = 380, H = 260, rc = 24, ri = 28, ro = 42, rowY = 165, cw = 66, ch = 54, ax = 165;
  svgEl(svgEl(g, 'g', { 'data-part': '组织液' }), 'rect', { x: -W, y: -H, width: 2 * W, height: 2 * H }, 'bd-blood-fluid');
  // 组织细胞：同一个左右、上下对称的圆润外形（超椭圆），核在正中
  var tg = svgEl(g, 'g', { 'data-part': '组织细胞' }), shape = [];
  for (var j = 0; j < 16; j++) {
    var a = j / 16 * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a);
    shape.push([cw * Math.sign(c) * Math.pow(Math.abs(c), 0.75), ch * Math.sign(sn) * Math.pow(Math.abs(sn), 0.75)]);
  }
  [-1, 1].forEach(function (row) {
    for (var i = -2; i <= 2; i++) {
      var cx = i * 150, cy = row * rowY;
      svgEl(tg, 'path', { d: bioCurve(shape.map(function (p) { return [cx + p[0], cy + p[1]]; }), true) }, 'bd-blood-tissue');
      svgEl(tg, 'ellipse', { cx: cx, cy: cy, rx: 15, ry: 11 }, 'bd-blood-nucleus');
    }
  });
  // 毛细血管：管壁一层扁平上皮细胞（每 120 一个，核扁长）；物质穿壁的位置（x = ±ax）落在两个核之间，不压细胞分界
  var id = bioUid('bd-blood-ex');
  var lg = svgEl(svgEl(g, 'defs', {}), 'linearGradient', { id: id, gradientUnits: 'userSpaceOnUse', x1: -200, y1: 0, x2: 260, y2: 0 });
  svgEl(lg, 'stop', { offset: 0, style: 'stop-color: var(--bio-artery-lite)' });
  svgEl(lg, 'stop', { offset: 1, style: 'stop-color: var(--bio-vein-lite)' });
  var cg = svgEl(g, 'g', { 'data-part': '毛细血管' });
  svgEl(cg, 'rect', { x: -W, y: -ro, width: 2 * W, height: 2 * ro }, 'bd-blood-wall-flat');
  svgEl(cg, 'rect', { x: -W, y: -ri, width: 2 * W, height: 2 * ri, fill: 'url(#' + id + ')' });
  var cells = '';
  [-1, 1].forEach(function (side) {
    for (var b = side < 0 ? -340 : -380; b < W; b += 120) {
      if (b > -W) cells += 'M ' + b + ' ' + side * ri + ' V ' + side * ro + ' ';
      var nx = b + 60;
      [-ax, ax].forEach(function (q) { if (Math.abs(q - nx) < 34) nx = q < nx ? b + 92 : b + 28; });
      if (nx - 18 > -W && nx + 18 < W) svgEl(cg, 'ellipse', { cx: nx, cy: side * (ri + ro) / 2, rx: 18, ry: 3 }, 'bd-blood-endo-nucleus');
    }
  });
  svgEl(cg, 'path', { d: cells }, 'bd-blood-cell-line');
  svgEl(cg, 'path', { d: 'M ' + (-W) + ' ' + (-ri) + ' H ' + W + ' M ' + (-W) + ' ' + ri + ' H ' + W }, 'bd-blood-cell-line');
  svgEl(cg, 'path', { d: 'M ' + (-W) + ' ' + (-ro) + ' H ' + W + ' M ' + (-W) + ' ' + ro + ' H ' + W }, 'bd-blood-face-ink');
  // 红细胞：单行，间距 84，经过这一段由红变蓝紫；按管腔裁齐，两端露出的是完整不透明的半个
  var rid = bioUid('bd-blood-exr');
  svgEl(svgEl(g, 'clipPath', { id: rid }), 'rect', { x: -W, y: -ri, width: 2 * W, height: 2 * ri });
  var rg = svgEl(svgEl(g, 'g', { 'clip-path': 'url(#' + rid + ')' }), 'g', { 'data-part': '红细胞' }), best = null, gap = 84, span = 2 * W + gap;
  for (var xx = -W - gap / 2 + ((t * span) % gap); xx < W + rc; xx += gap) {
    bbRbc(rg, [xx, 0], rc, 1 - Math.max(0, Math.min(1, (xx + 200) / 460)));
    if (xx < 300 && xx > -W + rc && (best == null || xx > best)) best = xx;
  }
  // 物质交换：有墨线的细箭头，尾在管腔边、头停在组织细胞外（或反过来），颗粒在箭头里走
  var slots = gas ? [['o2', -ax, -1, '氧'], ['o2', -ax, 1, '氧'], ['co2', ax, -1, '二氧化碳'], ['co2', ax, 1, '二氧化碳']]
    : [['o2', -ax, -1, '氧'], ['co2', -ax, 1, '二氧化碳'], ['food', ax, -1, '营养物质'], ['waste', ax, 1, '废物']];
  var dot = { o2: 'bd-bio-o2', co2: 'bd-bio-co2', food: 'bd-blood-food', waste: 'bd-blood-waste' };
  var bg = svgEl(g, 'g', {}), texts = [];
  slots.forEach(function (q, j) {
    var outw = q[0] === 'o2' || q[0] === 'food', a = [q[1], q[2] * (ri - 1)], e = [q[1], q[2] * (rowY - ch - 6)], ab = outw ? [a, e] : [e, a];
    svgEl(bg, 'path', { d: bbThinArrow(ab[0], ab[1]) }, 'bd-blood-arrow-' + q[0]);
    var dirv = ab[1][1] > ab[0][1] ? 1 : -1;
    bioFlow(bg, [[q[1], ab[0][1] + dirv * 9], [q[1], ab[1][1] - dirv * 16]], t + j * 0.13, { count: 2, cls: dot[q[0]], r: 6, fade: false });
    texts.push([q[1] + (q[1] < 0 ? 30 : -30), q[2] * 72, q[3], q[1] < 0 ? 'start' : 'end']);
  });
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  if (s >= 0.8) texts.forEach(function (q) { var p = P(q); svgEl(host, 'text', { x: p[0], y: p[1] + 11, 'text-anchor': q[3] }, 'bd-label', q[2]); });
  // 名称：组织细胞、毛细血管、组织液在左侧，红细胞在右侧，同侧相邻的落点上下相距 100 以上，引线不用错开
  A['组织液'] = [-300, 76]; A['组织细胞'] = [-330, -170]; A['组织细胞.右'] = [330, -170];
  A['毛细血管'] = [-340, -35]; A['毛细血管.右'] = [340, -35]; A['红细胞'] = [best == null ? 250 : best, 0];
  var anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  return bioFinish(root, anchors, bioWith(opts, { elbow: true }), opts.clip ? lifeClipBox(opts.clip, x, y) : [x - W * s, y - H * s, x + W * s, y + H * s]);
}
// 细箭头：从 a 到 e（竖直），杆宽 18，箭头宽 36、长 26
function bbThinArrow(a, e) {
  var dir = e[1] > a[1] ? 1 : -1, hb = e[1] - dir * 26;
  return bioPoly([[a[0] - 9, a[1]], [a[0] - 9, hb], [a[0] - 18, hb], e, [a[0] + 18, hb], [a[0] + 9, hb], [a[0] + 9, a[1]]]) + ' Z';
}

// 皮肤的结构：人教版七下图 4-46（汗腺），苏教版七下图 12-22（感受器）。立体剖块：正面是纵切面，上面是皮肤表面，右面是侧面。
// (x, y) 是正面的中心，scale 1 时正面 440×560，连上面、右面和露出的毛发约 570×720。
// 从上到下：表皮（角质层、生发层，和真皮交界处起伏成真皮乳头）、真皮（汗腺、毛囊、皮脂腺、血管、感受器）、皮下组织（脂肪细胞）。
// opts = { sweat（0…1 排汗：汗液沿导管从分泌部流到皮肤表面的汗孔，汗孔上的汗珠变大）, t（汗液颗粒的时刻）, 以及共用 opts。
//          labels 为 true 时按教材图 4-46：表皮、真皮、皮下组织在右侧，导管、分泌部在左侧，用大括号归为「汗腺」；
//          labels 是名称数组时只标这几个（可以写角质层、生发层、毛发、皮脂腺、血管、感受器、汗腺）。highlight、hidden 里写「汗腺」时大括号和组名跟着变 }。
// 结构：表皮（含角质层、生发层）、真皮、皮下组织、导管、分泌部、毛发、皮脂腺、血管、感受器。
// 另返回 duct（画布坐标折线：分泌部 → 导管 → 汗孔，给页面跑汗液）、pore（汗孔）、brace（「汗腺」大括号的 <g>，没画时没有）。
function skin(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, root = lifeRoot(parent), A = {}, k, i;
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  var X0 = -240, X1 = 200, Y0 = -280, Y1 = 280, D = [130, -90], dx = D[0], dy = D[1];
  var yHorny = Y0 + 14, yDermis = 120, yEpi = -215;
  // 表皮和真皮的交界：真皮乳头向上凸，间距 72，乳头顶在 x = −212 + 72k（y = −233），乳头之间 y = −197
  var bnd = function (xx) { return yEpi + 18 * Math.cos(2 * Math.PI * (xx + 212) / 72 + Math.PI); };
  var bpts = [];
  for (i = 0; i <= 110; i++) { var bx = X0 + (X1 - X0) * i / 110; bpts.push([bx, bnd(bx)]); }
  var bline = bioPoly(bpts);
  var front = svgEl(g, 'g', {}), id = bioUid('bd-blood-skin');
  svgEl(svgEl(g, 'clipPath', { id: id }), 'rect', { x: X0, y: Y0, width: X1 - X0, height: Y1 - Y0 });
  front.setAttribute('clip-path', 'url(#' + id + ')');
  // 皮下组织：一格一格挤在一起的脂肪细胞（圆角六边形，2 px 墨线），缝里是暗一些的底色
  var sub = svgEl(front, 'g', { 'data-part': '皮下组织' });
  svgEl(sub, 'rect', { x: X0, y: yDermis, width: X1 - X0, height: Y1 - yDermis }, 'bd-blood-fat-bg');
  svgEl(sub, 'path', { d: bbFat(X0 - 30, X1 + 30, yDermis + 2, Y1 + 30) }, 'bd-blood-fat');
  var der = svgEl(front, 'g', { 'data-part': '真皮' });
  svgEl(der, 'path', { d: bline + ' L ' + X1 + ' ' + yDermis + ' L ' + X0 + ' ' + yDermis + ' Z' }, 'bd-blood-dermis');
  var epi = svgEl(front, 'g', { 'data-part': '表皮' });
  svgEl(svgEl(epi, 'g', { 'data-part': '生发层' }), 'path', { d: 'M ' + X0 + ' ' + yHorny + ' H ' + X1 + ' L ' + bline.slice(2).split(' L ').reverse().join(' L ') + ' Z' }, 'bd-blood-epi');
  svgEl(svgEl(epi, 'g', { 'data-part': '角质层' }), 'rect', { x: X0, y: Y0, width: X1 - X0, height: yHorny - Y0 }, 'bd-blood-horny');
  svgEl(front, 'path', { d: bline + ' M ' + X0 + ' ' + yHorny + ' H ' + X1 + ' M ' + X0 + ' ' + yDermis + ' H ' + X1 }, 'bd-blood-layer-line');
  // 血管：真皮深处一条动脉（红，y = 80）、一条静脉（蓝紫，y = 106）横穿，两管分开；
  // 乳头 x = −212 和 x = 4 下面各有一对细小的动脉、静脉竖直上来，在乳头里接成更细的毛细血管袢（由红变蓝紫）
  var vg = svgEl(front, 'g', { 'data-part': '血管' }), capId = bioUid('bd-blood-loop');
  var lg = svgEl(svgEl(vg, 'defs', {}), 'linearGradient', { id: capId, gradientUnits: 'objectBoundingBox', x1: 0, y1: 0, x2: 1, y2: 0 });
  svgEl(lg, 'stop', { offset: 0.2, style: 'stop-color: var(--bio-artery)' });
  svgEl(lg, 'stop', { offset: 0.8, style: 'stop-color: var(--bio-vein)' });
  // 一组管子先描全部墨线，再压填色，接口连成一体：动脉和小动脉一组；静脉、小静脉和毛细血管袢一组，画在后面，小静脉跨过动脉时在前
  var tubes = function (list) {
    list.forEach(function (q) { svgEl(vg, 'path', { d: q[0], style: 'stroke-width: ' + (q[1] + 6) + 'px; stroke-linecap: butt' }, 'bd-bio-tube-ink'); });
    list.forEach(function (q) { svgEl(vg, 'path', { d: q[0], style: 'stroke-width: ' + q[1] + 'px; stroke-linecap: butt' + (q[3] ? '; stroke: ' + q[3] : '') }, q[2]); });
  };
  var arts = [['M ' + (X0 - 10) + ' 80 H ' + (X1 + 10), 12, 'bd-hum-artery']], veins = [['M ' + (X0 - 10) + ' 106 H ' + (X1 + 10), 14, 'bd-hum-vein']];
  [-212, 4].forEach(function (q) {
    var ya = -168, apex = -216;
    arts.push(['M ' + (q - 7) + ' 80 V ' + ya, 6, 'bd-hum-artery']);
    veins.push(['M ' + (q + 7) + ' ' + ya + ' V 106', 6, 'bd-hum-vein']);
    veins.push(['M ' + (q - 7) + ' ' + ya + ' V ' + (apex + 7) + ' A 7 7 0 0 1 ' + (q + 7) + ' ' + (apex + 7) + ' V ' + ya, 4, 'bd-blood-loop', 'url(#' + capId + ')']);
  });
  tubes(arts);
  tubes(veins);
  // 毛发和毛囊：毛囊斜插在真皮里（开口在皮肤表面 (30, Y0)，毛球在下），毛干顺着毛囊的方向伸出皮肤表面；皮脂腺长在毛囊右侧，短导管通入毛囊
  var hair = svgEl(front, 'g', { 'data-part': '毛发' }), fol = [[30, Y0 - 2], [59, -120], [88, 40]], dirH = [-58 / 325, -320 / 325];
  svgEl(hair, 'path', { d: bbTubePath(fol, 30, 30) }, 'bd-blood-follicle');
  svgEl(hair, 'circle', { cx: 90, cy: 46, r: 22 }, 'bd-blood-follicle');
  svgEl(hair, 'path', { d: bbTubePath([[34, Y0 - 2], [60, -120], [86, 36]], 11, 13) }, 'bd-blood-hair');
  var sb = svgEl(front, 'g', { 'data-part': '皮脂腺' }), lobes = [[96, -186, 17], [114, -158, 17], [88, -152, 15]];
  svgEl(sb, 'path', { d: bbTubePath([[66, -168], [90, -166]], 8, 8) }, 'bd-blood-sebum');
  lobes.forEach(function (q) { svgEl(sb, 'circle', { cx: q[0], cy: q[1], r: q[2] }, 'bd-blood-sebum'); });
  lobes.forEach(function (q) { svgEl(sb, 'circle', { cx: q[0], cy: q[1], r: q[2] - 1 }, 'bd-blood-sebum-fill'); });
  svgEl(sb, 'path', { d: bbTubePath([[67, -168], [92, -166]], 6, 6) }, 'bd-blood-sebum-fill');
  // 汗腺：分泌部是真皮深处盘成一团的管（球形，半径约 40），管宽一致，按顺序一段段画，后画的一段压住先画的，前后交叉处墨线断开；
  // 导管从团顶上来，弯弯曲曲穿过表皮，开口在皮肤表面的汗孔
  var sx = -118, sy = 8, coil = [];
  for (i = 0; i <= 120; i++) {
    var th = i / 120 * Math.PI * 2 * 1.75 - Math.PI / 2;
    coil.push([sx + 22 * Math.cos(th) + 16 * Math.cos(-3 * th), sy + 20 * Math.sin(th) + 14 * Math.sin(-3 * th)]);
  }
  var pore = [-104, Y0], duct = [coil[coil.length - 1], [-110, -60], [-96, -120], [-112, -170], [-98, -220], [-108, -252], [pore[0], Y0]];
  var dg = svgEl(front, 'g', { 'data-part': '导管' }), dd = bioCurve(duct, false);
  svgEl(dg, 'path', { d: dd, style: 'stroke-width: 13px' }, 'bd-bio-tube-ink');
  svgEl(dg, 'path', { d: dd, style: 'stroke-width: 7px' }, 'bd-blood-sweat');
  var sg = svgEl(front, 'g', { 'data-part': '分泌部' });
  for (i = 0; i < coil.length - 1; i += 6) {
    var seg = bioPoly(coil.slice(i, Math.min(coil.length, i + 7))), back = bioPoly(coil.slice(Math.max(0, i - 2), Math.min(coil.length, i + 7)));
    svgEl(sg, 'path', { d: seg, style: 'stroke-width: 15px; stroke-linecap: ' + (i ? 'butt' : 'round') }, 'bd-bio-tube-ink');
    svgEl(sg, 'path', { d: back, style: 'stroke-width: 9px; stroke-linecap: ' + (i ? 'butt' : 'round') }, 'bd-blood-sweat');
  }
  // 感受器：神经从下方进来，分出三支：皮下组织里的环层小体、真皮乳头里的触觉小体、伸进表皮的游离神经末梢（都在正面以内）
  var rg = svgEl(front, 'g', { 'data-part': '感受器' });
  var nerve = function (pts, w) {
    var d = bioCurve(pts, false);
    svgEl(rg, 'path', { d: d, style: 'stroke-width: ' + (w + 5) + 'px' }, 'bd-bio-nerve-ink');
    svgEl(rg, 'path', { d: d, style: 'stroke-width: ' + w + 'px' }, 'bd-bio-nerve-core');
  };
  nerve([[178, Y1 + 10], [176, 200], [168, 80], [160, -60], [150, -180], [148, -226]], 5);
  nerve([[172, 140], [150, 160], [140, 176]], 4);
  nerve([[160, -60], [172, -160], [176, -214]], 3);
  [[-14, -24], [0, -30], [14, -22]].forEach(function (q) { nerve([[176, -214], [176 + q[0], -214 + q[1]]], 2.5); });
  svgEl(rg, 'ellipse', { cx: 128, cy: 196, rx: 20, ry: 30, transform: 'rotate(30 128 196)' }, 'bd-blood-receptor');
  svgEl(rg, 'ellipse', { cx: 128, cy: 196, rx: 13, ry: 21, transform: 'rotate(30 128 196)' }, 'bd-blood-receptor-line');
  svgEl(rg, 'ellipse', { cx: 128, cy: 196, rx: 6, ry: 11, transform: 'rotate(30 128 196)' }, 'bd-blood-receptor-line');
  svgEl(rg, 'ellipse', { cx: 148, cy: -224, rx: 8, ry: 12 }, 'bd-blood-receptor');
  svgEl(rg, 'path', { d: 'M 143 -231 H 153 M 142 -224 H 154 M 143 -217 H 153' }, 'bd-blood-receptor-line');
  // 上面（皮肤表面，角质层的颜色提亮一层）和右面（侧面，角质层、生发层、真皮、皮下组织的颜色压暗一层；皮下组织里同样是一格格脂肪细胞）
  var side = function (y0, y1) { return bioPoly([[X1, y0], [X1 + dx, y0 + dy], [X1 + dx, y1 + dy], [X1, y1]]) + ' Z'; };
  var faces = svgEl(g, 'g', {});
  var Pt = bioPoly([[X0, Y0], [X1, Y0], [X1 + dx, Y0 + dy], [X0 + dx, Y0 + dy]]) + ' Z';
  var fe = svgEl(faces, 'g', { 'data-part': '表皮' }), fh = svgEl(fe, 'g', { 'data-part': '角质层' });
  svgEl(fh, 'path', { d: Pt }, 'bd-blood-horny');
  svgEl(fh, 'path', { d: Pt }, 'bd-blood-lit');
  svgEl(fh, 'path', { d: side(Y0, yHorny) }, 'bd-blood-horny');
  svgEl(svgEl(fe, 'g', { 'data-part': '生发层' }), 'path', { d: side(yHorny, yEpi) }, 'bd-blood-epi');
  svgEl(svgEl(faces, 'g', { 'data-part': '真皮' }), 'path', { d: side(yEpi, yDermis) }, 'bd-blood-dermis');
  var sf = svgEl(faces, 'g', { 'data-part': '皮下组织' }), sid = bioUid('bd-blood-side');
  svgEl(svgEl(g, 'clipPath', { id: sid }), 'path', { d: side(yDermis, Y1) });
  svgEl(sf, 'path', { d: side(yDermis, Y1) }, 'bd-blood-fat-bg');
  var Ld = Math.hypot(dx, dy);
  svgEl(svgEl(sf, 'g', { 'clip-path': 'url(#' + sid + ')' }), 'path', { d: bbFat(-20, Ld + 20, yDermis + 2, Y1 + 30), transform: 'matrix(' + bioR(dx / Ld * 1000) / 1000 + ' ' + bioR(dy / Ld * 1000) / 1000 + ' 0 1 ' + X1 + ' 0)', 'vector-effect': 'non-scaling-stroke' }, 'bd-blood-fat');
  svgEl(faces, 'path', { d: side(Y0, Y1) }, 'bd-bio-shade');
  svgEl(faces, 'path', { d: [yHorny, yEpi, yDermis].map(function (yy) { return 'M ' + X1 + ' ' + yy + ' l ' + dx + ' ' + dy; }).join(' ') }, 'bd-blood-layer-line');
  // 汗孔：导管在表面的开口，只有这一个；毛囊的开口也在表面上
  svgEl(faces, 'ellipse', { cx: pore[0] + 3, cy: Y0 - 3, rx: 9, ry: 4 }, 'bd-blood-pore');
  svgEl(faces, 'ellipse', { cx: 33, cy: Y0 - 3, rx: 17, ry: 6 }, 'bd-blood-follicle');
  // 露出皮肤的毛干：顺着毛囊方向向上，窄长、3 px 墨线
  var hair2 = svgEl(g, 'g', { 'data-part': '毛发' }), tip = [33 + dirH[0] * 160, Y0 - 3 + dirH[1] * 160];
  svgEl(hair2, 'path', { d: bbTubePath([[33, Y0 - 1], [(33 + tip[0]) / 2 + 3, (Y0 + tip[1]) / 2], tip], 11, 5) }, 'bd-blood-hair-out');
  svgEl(g, 'path', { d: bioPoly([[X0, Y0], [X0 + dx, Y0 + dy], [X1 + dx, Y0 + dy], [X1 + dx, Y1 + dy], [X1, Y1], [X0, Y1]]) + ' Z M ' + X0 + ' ' + Y0 + ' H ' + X1 + ' V ' + Y1 + ' M ' + X1 + ' ' + Y0 + ' l ' + dx + ' ' + dy }, 'bd-blood-face-ink');
  // 汗液：沿导管流向汗孔，汗孔上的汗珠随 sweat 变大
  var sw = Math.max(0, Math.min(1, +opts.sweat || 0)), dpath = coil.slice(60).concat(bioSample(duct, false, 6).slice(1));
  if (sw > 0) {
    bioFlow(g, dpath, +opts.t || 0, { count: Math.round(3 + 7 * sw), cls: 'bd-blood-drop', r: 4 });
    svgEl(g, 'ellipse', { cx: pore[0] + 3, cy: Y0 - 6 - 6 * sw, rx: 6 + 8 * sw, ry: 5 + 7 * sw }, 'bd-blood-drop');
  }
  var P = function (p) { return [x + p[0] * s, y + p[1] * s]; };
  var S = function (u, yy) { return [X1 + dx * u, yy + dy * u]; };
  A['表皮'] = S(0.75, -250); A['角质层'] = [260, -352]; A['生发层'] = S(0.2, -240); A['真皮'] = S(0.75, -60); A['皮下组织'] = S(0.75, 200);
  A['导管'] = [-100, -64]; A['分泌部'] = [sx - 38, sy]; A['毛发'] = [33 + dirH[0] * 120, Y0 + dirH[1] * 120]; A['皮脂腺'] = [114, -158];
  A['血管'] = [X0 + 12, 93]; A['感受器'] = [140, 186];
  var anchors = {};
  for (k in A) anchors[k] = P(A[k]);
  // 名称：默认照教材图 4-46；「汗腺」是组名，展开成导管和分泌部
  var lab = opts.labels === true ? ['表皮', '真皮', '皮下组织', '导管', '分泌部', '汗腺'] : Array.isArray(opts.labels) ? opts.labels : null;
  var expand = function (list) { return (list || []).reduce(function (a, n) { return a.concat(n === '汗腺' ? ['导管', '分泌部'] : [n]); }, []); };
  var o2 = bioWith(opts, { elbow: true, highlight: expand(opts.highlight), hidden: expand(opts.hidden),
    sides: { 导管: 'left', 分泌部: 'left', 血管: 'left', 毛发: 'right', 皮脂腺: 'right', 感受器: 'right', 表皮: 'right', 角质层: 'right', 生发层: 'right', 真皮: 'right', 皮下组织: 'right' } });
  if (lab) o2.labels = expand(lab);
  var box = [x + X0 * s, y + (Y0 + dy - 80) * s, x + (X1 + dx) * s, y + Y1 * s];
  var fin = bioFinish(root, anchors, o2, box);
  if (lab && lab.indexOf('汗腺') >= 0 && fin.parts['导管'].label && fin.parts['分泌部'].label) {
    var hl = opts.highlight || [], hd = opts.hidden || [];
    var br = bioBrace(root, '汗腺', [fin.parts['导管'].label, fin.parts['分泌部'].label], hl.indexOf('汗腺') >= 0, hd.indexOf('汗腺') >= 0);
    if (br) Object.defineProperty(fin, 'brace', { value: br });
  }
  fin.duct = dpath.map(P);
  fin.pore = P([pore[0] + 3, Y0 - 3]);
  return fin;
}
// 脂肪细胞：在 x0…x1、y0…y1 里按错开的行铺圆角六边形（外接半径 21），相邻的只隔一道约 3 的缝。返回一条路径
function bbFat(x0, x1, y0, y1) {
  var d = '', r = 21, cr = 6, row = 0;
  for (var cy = y0 + 20; cy < y1; cy += 34.5, row++) {
    for (var cx = x0 + (row % 2 ? 20 : 0); cx < x1; cx += 40) {
      var pts = [];
      for (var j = 0; j < 6; j++) { var a = Math.PI / 6 + j * Math.PI / 3; pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); }
      // 每个角用二次曲线磨圆：角前后各退 cr
      for (j = 0; j < 6; j++) {
        var p = pts[j], q = pts[(j + 1) % 6], o = pts[(j + 5) % 6];
        var u = function (a2, b2) { var L = Math.hypot(b2[0] - a2[0], b2[1] - a2[1]); return [a2[0] + (b2[0] - a2[0]) * cr / L, a2[1] + (b2[1] - a2[1]) * cr / L]; };
        d += (j ? ' L ' : 'M ') + bioPt(u(p, o)) + ' Q ' + bioPt(p) + ' ' + bioPt(u(p, q));
      }
      d += ' Z ';
    }
  }
  return d;
}
