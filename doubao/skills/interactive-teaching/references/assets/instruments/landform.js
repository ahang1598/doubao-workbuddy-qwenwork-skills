/* 器材 · 地貌剖面：strata（岩层：褶皱、断层），plateBoundary（板块边界剖面），riverValley（河谷演变），altitudeZones（山地垂直带谱）。
 * 依赖 components.js 的 svgEl、textWidth，art.js 的 artDefs、callouts。颜色在 base.css 的 --land-*，函数里不写色值。
 * 结构图接口和 biology.js 相同：每个结构是 <g data-part="名称" class="bd-bio-part">，页面可以加 .bd-dim 淡出、加 .bd-bio-focus 高亮、绑点击。
 * 共用 opts：scale（整图缩放，名称字号不变）、highlight（名称数组：结构外加焦点色光圈，名称加荧光黄底）、
 *   hidden（名称数组：名称换成空白框，要和 labels 一起用）、labels（true 时名称分在图两侧；'left' / 'right' 放一侧，换过去引线要横穿整张图的几个仍留原侧；名称数组只标这几个）。
 * 共用返回：{ parts: { 名称: { anchor, el, els, label } }, box }；el、els、label 不可枚举。box 是图形外框，不含名称；名称在 box 左右外侧各占约 260 宽。
 * 剖面一律用平涂色块和墨线：外轮廓 3px，内部分界 2px；只画教材图上有的结构。 */

function landR(v) { return Math.round(v * 10) / 10; }
function landD(pts, close) { return 'M ' + pts.map(function (p) { return landR(p[0]) + ' ' + landR(p[1]); }).join(' L ') + (close ? ' Z' : ''); }
function landPoly(parent, pts, cls) { return svgEl(parent, 'path', { d: landD(pts, true) }, cls); }
function landLine(parent, pts, cls) { return svgEl(parent, 'path', { d: landD(pts) }, cls); }
function landLerp(a, b, k) { return a + (b - a) * k; }
function landClamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }

// 粗箭头：从 a 指向 b，杆宽 w（默认 12），头长 h（默认 30）。cls 'bd-land-force' 深蓝受力箭头，'bd-land-move' 白色运动箭头
function landArrow(parent, a, b, cls, w, h) {
  w = w || 12; h = h || 30;
  var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
  var hb = Math.min(h, L * 0.6), m = [b[0] - ux * hb, b[1] - uy * hb], hw = w * 1.25;
  return landPoly(parent, [[a[0] + nx * w / 2, a[1] + ny * w / 2], [m[0] + nx * w / 2, m[1] + ny * w / 2], [m[0] + nx * hw, m[1] + ny * hw], b,
    [m[0] - nx * hw, m[1] - ny * hw], [m[0] - nx * w / 2, m[1] - ny * w / 2], [a[0] - nx * w / 2, a[1] - ny * w / 2]], cls);
}

// 收尾：登记 data-part 组，按 labels 画名称（共用部件 callouts，引线横平竖直），返回 { parts, box }。
// items = [{ name, at: [x, y], side, via, keep }]：每个名称的引线点；同名可以有几条（两侧各一个「大陆板块」），都登记到同一个结构。
// via 见 callouts；keep 为真时 labels 是 'left' / 'right' 也留在原侧（换到另一侧，引线要横穿整张图）。
function landFinish(root, items, opts, box) {
  var parts = {}, hl = opts.highlight || [];
  var add = function (n, at) {
    if (parts[n]) return parts[n];
    parts[n] = { anchor: at || [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2] };
    Object.defineProperty(parts[n], 'el', { value: null, writable: true });
    Object.defineProperty(parts[n], 'els', { value: [] });
    Object.defineProperty(parts[n], 'label', { value: null, writable: true });
    return parts[n];
  };
  items.forEach(function (it) { add(it.name, it.at); });
  [].forEach.call(root.querySelectorAll('[data-part]'), function (g) {
    var p = add(g.getAttribute('data-part'));
    g.classList.add('bd-bio-part');
    if (hl.indexOf(g.getAttribute('data-part')) >= 0) g.classList.add('bd-bio-focus');
    if (!p.el) p.el = g;
    p.els.push(g);
  });
  if (opts.labels) {
    var one = opts.labels === 'left' || opts.labels === 'right' ? opts.labels : null, only = Array.isArray(opts.labels) ? opts.labels : null;
    var list = items.filter(function (it) { return !only || only.indexOf(it.name) >= 0; })
      .map(function (it) { return { name: it.name, at: it.at, via: it.via, side: one && !it.keep ? one : it.side || (it.at[0] < (box[0] + box[2]) / 2 ? 'left' : 'right') }; });
    var lg = svgEl(root, 'g', {});
    callouts(lg, list, box, { highlight: hl, hidden: opts.hidden, elbow: true });
    [].forEach.call(lg.querySelectorAll('[data-part]'), function (g) {
      var n = g.getAttribute('data-part');
      g.classList.add('bd-bio-part');
      if (hl.indexOf(n) >= 0) g.classList.add('bd-bio-focus');
      if (!parts[n].label) parts[n].label = g;
    });
  }
  return { parts: parts, box: box.map(landR) };
}

// —— strata：岩层 ——

var LAND_SECTION = ['l1', 'l2', 'l3', 'l4', 'l5', 'l6', 'l7', 'l8'];   // 剖面：图 2.15 从老到新
var LAND_BLOCK = ['b1', 'b2', 'b3', 'b4', 'b5', 'b6', 'b7', 'b8'];       // 块体：图 2.3、2.17 从下往上，8 层各不同色

// 岩层：人教版选择性必修 1 图 2.3（地壳受力）、2.15（褶皱）、2.16（背斜成谷、向斜成山）、2.17（断层两侧岩石运动）。(x, y) 是正面底边的中点。
// opts = { mode（'fold' 褶皱，默认 / 'fault' 断层）,
//          view（褶皱：'section' 剖面，默认，约 880 宽，按图 2.15 七层、圈号 ①…⑦，① 最老 / 'block' 块体，约 1040 宽，按图 2.3 三层、顶面草地；断层总是块体）,
//          layers（岩层数，剖面默认 7，块体默认 3，2…8）,
//          force（褶皱：0…1 挤压，岩层弯成左背斜、右向斜；−1…0 拉伸，岩层中间下凹，按图 2.3b。断层：岩块错开的幅度 0…1）,
//          erosion（0…1，只用于褶皱：0 时背斜是山岭、向斜是谷地；1 时背斜顶部被侵蚀成谷地，向斜成山岭，被侵蚀掉的岩层画虚线，按图 2.16）,
//          fault（'vertical' 垂直方向位移，默认 / 'strike' 水平方向位移，按图 2.17 a、b）,
//          offsets（垂直位移时各岩块的升降，从左到右，−1…1，默认 [0, −1, 0]：中间一块下降；[0, 1, 0] 中间一块上升）,
//          arrows（默认 true：褶皱在两侧画受力箭头和「压力」「张力」；断层在断层面旁画运动方向）, numbers（剖面默认 true：岩层圈号）, 以及共用 opts }。
// 结构：褶皱 ——「背斜」「向斜」（左右两半的岩层，force > 0 时），「山岭」「谷地」（地表最高、最低处，随侵蚀倒置）；拉伸时「岩层」；断层 ——「断层」（断层面）。
// 另返回 surface（剖面地表线，画布坐标的折线，页面放拖动点、标注用）。
function strata(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, fault = opts.mode === 'fault', block = fault || opts.view === 'block';
  var n = Math.round(landClamp(opts.layers == null ? (block ? 3 : 7) : +opts.layers || 0, 2, 8));
  var force = landClamp(opts.force == null ? (fault ? 0.6 : 0.8) : +opts.force || 0, fault ? 0 : -1, 1);
  var ero = fault ? 0 : landClamp(+opts.erosion || 0, 0, 1);
  var pal = block ? LAND_BLOCK : LAND_SECTION;
  var W = block ? 760 : 880, D = block ? 300 : 0, ang = 32 * Math.PI / 180, vx = Math.cos(ang), vy = -Math.sin(ang);
  var x0 = x - (W + D * vx) / 2 * s;
  if (!block) x0 = x - W / 2 * s;
  // 局部坐标：u 从正面左边起的水平距离（0…W），e 离底边的高度，d 进深；画布坐标 P(u, e, d)
  var P = function (u, e, d) { return [x0 + (u + (d || 0) * vx) * s, y - (e - (d || 0) * vy) * s]; };
  var root = svgEl(parent, 'g', {}, 'bd-landform');
  artDefs(root);
  // 每层一样厚：第 k 层的顶面是同一条曲线平移 k·th
  var th = (block ? 240 : 300) / n, b0 = th, Et = n * th;
  var amp = fault ? 0 : force * (block ? 52 : 120);
  var def = function (u) {
    var k = u / W;
    return amp >= 0 ? amp * Math.cos(2 * Math.PI * (k - 0.25)) : amp * Math.exp(-Math.pow((k - 0.5) / 0.2, 2));
  };
  var cosv = function (u) { return Math.cos(2 * Math.PI * (u / W - 0.25)); };
  var topF = function (u) { return Et + def(u); };
  // 侵蚀到底的地表（图 2.16）：整体削低，背斜轴部切出一道 V 形谷，谷底切进最老的 ① 层；向斜保留最新的几层成山
  var B = 0.2 * Math.abs(amp), vHalf = 0.14 * W, kF = Math.min(1, Math.max(0, amp) / 96);
  var lev = function (u) { return Et - 20 - amp - B - B * cosv(u); };
  var vee = function (u) { var d = Math.abs(u - W / 4) / vHalf, r = 0.18, R = Math.sqrt(1 + r * r); return d >= 1 ? 0 : (R - Math.sqrt(d * d + r * r)) / (R - r); };
  var vDep = kF * (lev(W / 4) - 0.55 * (b0 + amp));   // 褶皱越强谷越深；岩层水平时只整体削低
  var S1 = function (u) { return amp >= 0 ? lev(u) - vDep * vee(u) : Et - 20 + amp; };
  var surfF = function (u) { return (1 - ero) * topF(u) + ero * S1(u); };
  var bndF = function (k, u) { return k * th + def(u); };   // 第 k 层的顶面，k = 1…n
  // 第 k 层在 u 处露在地表以下的一段 [lo, hi]
  var span = function (k, u) { return [k === 1 ? 0 : Math.max(0, (k - 1) * th + def(u)), Math.min(k === n ? 1e9 : bndF(k, u), surfF(u))]; };

  var items = [], box, ret, arrowPad = 0;
  if (!fault) {
    // —— 褶皱：一块，岩层是同一条曲线平移 ——
    var N = 160, us = [];
    for (var i = 0; i <= N; i++) us.push(W * i / N);
    var front = svgEl(root, 'g', {});
    if (block) {
      // 顶面：地表线沿进深平移，一律是草地（图 2.3），背光的坡压暗；从左往右画（右边的坡能挡住左边的）
      var prof = us.map(function (u) { return [u, surfF(u)]; }), runs = [];
      for (var r = 1; r < prof.length; r++) {
        var lit = prof[r][1] - prof[r - 1][1] >= -0.1 * (prof[r][0] - prof[r - 1][0]), last = runs[runs.length - 1];
        if (last && last.lit === lit) last.pts.push(prof[r]); else runs.push({ lit: lit, pts: [prof[r - 1], prof[r]] });
      }
      var topG = svgEl(root, 'g', {});
      runs.forEach(function (run) {
        var poly = run.pts.map(function (p) { return P(p[0], p[1], 0); }).concat(run.pts.slice().reverse().map(function (p) { return P(p[0], p[1], D); }));
        landPoly(topG, poly, 'bd-land-f-top');
        if (!run.lit) landPoly(topG, poly, 'bd-land-shade-lo');
      });
      landLine(topG, prof.map(function (p) { return P(p[0], p[1], D); }), 'bd-ink');
      landLine(topG, [P(0, surfF(0), 0), P(0, surfF(0), D)], 'bd-ink');
      landBlockSide(root, P, W, D, surfF(W), function (k) { return bndF(k, W); }, n, pal);
    }
    // 正面：每层一块平涂，左右两半各一块。「背斜」是左半最老的几层（核部，拱形），「向斜」是右半最新的几层（槽形）
    var m = n >= 5 ? 2 : 1;
    var halves = amp > 0 ? [['背斜', 0, N / 2], ['向斜', N / 2, N]] : [['岩层', 0, N]];
    var plainG = svgEl(front, 'g', {});
    halves.forEach(function (hf) {
      var g = svgEl(front, 'g', { 'data-part': hf[0] });
      var sub = us.slice(hf[1], hf[2] + 1);
      for (var k = 1; k <= n; k++) {
        var up = sub.map(function (u) { return [u, Math.max(0, Math.min(k === n ? 1e9 : bndF(k, u), surfF(u)))]; });
        var lo = sub.map(function (u) { return [u, k === 1 ? 0 : Math.max(0, Math.min(bndF(k - 1, u), surfF(u)))]; }).reverse();
        if (up.every(function (p, j) { return p[1] - lo[lo.length - 1 - j][1] < 0.2; })) continue;
        var core = hf[0] === '岩层' || (hf[0] === '背斜' ? k <= m : k > n - m);
        landPoly(core ? g : plainG, up.concat(lo).map(function (p) { return P(p[0], p[1], 0); }), 'bd-land-f-' + pal[(k - 1) % pal.length]);
      }
    });
    // 岩层面：地表以下实线，侵蚀掉的部分虚线（图 2.16）
    var lines = svgEl(front, 'g', {});
    for (var k2 = 1; k2 <= n; k2++) {
      var runIn = [], runOut = [];
      var flush = function (run, cls) { if (run.length > 1) landLine(lines, run, cls); return []; };
      us.forEach(function (u) {
        var e = bndF(k2, u), below = e <= surfF(u) + 0.01;
        if (e < 0) { runIn = flush(runIn, 'bd-land-line'); runOut = flush(runOut, 'bd-land-eroded'); return; }
        if (below && k2 < n) { runIn.push(P(u, e, 0)); runOut = flush(runOut, 'bd-land-eroded'); }
        else if (!below && ero > 0 && !block) { runOut.push(P(u, e, 0)); runIn = flush(runIn, 'bd-land-line'); }
        else { runIn = flush(runIn, 'bd-land-line'); runOut = flush(runOut, 'bd-land-eroded'); }
      });
      flush(runIn, 'bd-land-line'); flush(runOut, 'bd-land-eroded');
    }
    var surf = us.map(function (u) { return P(u, surfF(u), 0); });
    landPoly(front, surf.concat([P(W, 0, 0), P(0, 0, 0)]), 'bd-ink');
    // 山岭、谷地：地表最高、最低处（离两边一成以内不算）。引线点往外让开 36，不压轴部那一列圈号
    var hiU = null, loU = null;
    us.forEach(function (u) {
      if (u < W * 0.1 || u > W * 0.9) return;
      if (hiU == null || surfF(u) > surfF(hiU)) hiU = u;
      if (loU == null || surfF(u) < surfF(loU)) loU = u;
    });
    var relief = surfF(hiU) - surfF(loU);
    if (amp > 0 && relief > 16) {
      [['山岭', hiU], ['谷地', loU]].forEach(function (mm) {
        var g = svgEl(front, 'g', { 'data-part': mm[0] }), seg = us.filter(function (u) { return Math.abs(u - mm[1]) < W * 0.07; });
        var ua = mm[1] + (mm[1] < W / 2 ? -36 : 36);
        landLine(g, seg.map(function (u) { return P(u, surfF(u), 0); }), 'bd-ink');
        items.push({ name: mm[0], at: P(ua, surfF(ua), 0) });
      });
    }
    // 背斜、向斜的引线点：在轴部外侧 110，背斜落在 ① 层里，向斜落在「向斜」最下一层里（被侵蚀掉了就往下一层找）
    var inLayer = function (u, k, f) {
      for (; k >= 1; k--) { var sp = span(k, u); if (sp[1] - sp[0] > 10) return landLerp(sp[0], sp[1], f); }
      return surfF(u) / 2;
    };
    halves.forEach(function (hf) {
      var u = hf[0] === '背斜' ? W / 4 - 110 : hf[0] === '向斜' ? W * 3 / 4 + 110 : W / 2;
      var k = hf[0] === '背斜' ? 1 : hf[0] === '向斜' ? n - m + 1 : Math.ceil(n / 2);
      items.push({ name: hf[0], at: P(u, inLayer(u, k, hf[0] === '背斜' ? 0.4 : 0.5), 0), side: hf[0] === '背斜' ? 'left' : hf[0] === '向斜' ? 'right' : null });
    });
    // 岩层圈号：写在背斜轴部一列，那里被侵蚀掉的层写在向斜轴部（图 2.15）；拉伸时写在左边一列
    if (opts.numbers !== false && !block) {
      var ng = svgEl(root, 'g', {});
      for (var k3 = 1; k3 <= n; k3++) {
        (amp > 0 ? [0.25, 0.75] : [0.12]).some(function (c) {
          var u = W * c, sp = span(k3, u);
          if (sp[1] - sp[0] < 32) return false;
          var pt = P(u, (sp[0] + sp[1]) / 2, 0);
          svgEl(ng, 'circle', { cx: landR(pt[0]), cy: landR(pt[1]), r: 15 }, 'bd-land-num-ring');
          svgEl(ng, 'text', { x: landR(pt[0]), y: landR(pt[1] + 8), 'text-anchor': 'middle' }, 'bd-label bd-land-num', String(k3));
          return true;
        });
      }
    }
    // 受力箭头：挤压两侧向里，拉伸两侧向外（图 2.3）；「压力」「张力」写在左箭头上方。
    // 箭头的高度避开名称引线：引线从引线点水平引出，箭头和字不放在任何一条引线的那一行
    if (opts.arrows !== false && Math.abs(force) > 0.02) {
      var push = force > 0, L = 96, ys = items.map(function (it) { return it.at[1]; });
      var clear = function (e) {
        var yl = P(0, e, 0)[1], yr = block ? P(W, e, D / 2)[1] : yl;
        return ys.every(function (q) { return (q < yl - 64 || q > yl + 26) && (q < yr - 26 || q > yr + 26); });
      };
      var em = Et / 2;
      for (var de = 0; de < Et / 2 - th / 2; de += 6) { if (clear(Et / 2 - de)) { em = Et / 2 - de; break; } if (clear(Et / 2 + de)) { em = Et / 2 + de; break; } }
      var al = [P(0, em, 0)[0] - 24, P(0, em, 0)[1]], ar = [(block ? P(W, 0, D)[0] : P(W, 0, 0)[0]) + 24, block ? P(W, em, D / 2)[1] : P(W, em, 0)[1]];
      var ag = svgEl(root, 'g', {});
      landArrow(ag, push ? [al[0] - L, al[1]] : al, push ? al : [al[0] - L, al[1]], 'bd-land-force');
      landArrow(ag, push ? [ar[0] + L, ar[1]] : ar, push ? ar : [ar[0] + L, ar[1]], 'bd-land-force');
      svgEl(ag, 'text', { x: landR(al[0] - L / 2), y: landR(al[1] - 30), 'text-anchor': 'middle' }, 'bd-label bd-land-note', push ? '压力' : '张力');
      arrowPad = L + 24;
    }
    var top = Math.min.apply(null, surf.map(function (p) { return p[1]; }));
    if (ero > 0 && !block) top = Math.min(top, P(0, Et + Math.abs(amp), 0)[1]);
    box = [x0 - arrowPad, Math.min(top, block ? P(0, Et + Math.abs(amp), D)[1] : top), (block ? P(W, 0, D)[0] : x0 + W * s) + arrowPad, y];
    // 「地形倒置」：侵蚀到底时写在图上方正中，两条引线分别指背斜谷和向斜山（图 2.16）
    var only = Array.isArray(opts.labels) ? opts.labels : null;
    if (opts.labels && amp > 0 && ero >= 0.75 && relief > 16 && !block && (!only || only.indexOf('地形倒置') >= 0)) {
      var hl = (opts.highlight || []).indexOf('地形倒置') >= 0, blank = (opts.hidden || []).indexOf('地形倒置') >= 0;
      var ig = svgEl(root, 'g', { 'data-part': '地形倒置' }, 'bd-callout' + (hl ? ' bd-callout-focus' : ''));
      var tc = [P(W / 2, 0, 0)[0], box[1] - 64], ends = [P(W / 4, surfF(W / 4), 0), P(W * 3 / 4, surfF(W * 3 / 4), 0)];
      ends.forEach(function (q) {
        var d = 'M ' + landR(tc[0]) + ' ' + landR(tc[1] + 22) + ' L ' + landR(q[0]) + ' ' + landR(q[1]);
        svgEl(ig, 'path', { d: d }, 'bd-callout-halo');
        svgEl(ig, 'path', { d: d }, 'bd-callout-line');
        svgEl(ig, 'circle', { cx: landR(q[0]), cy: landR(q[1]), r: 6 }, 'bd-callout-dot');
      });
      if (blank) svgEl(ig, 'rect', { x: landR(tc[0] - 80), y: landR(tc[1] - 42), width: 160, height: 56, rx: 8 }, 'bd-callout-blank');
      else {
        if (hl) svgEl(ig, 'rect', { x: landR(tc[0] - 80), y: landR(tc[1] - 40), width: 160, height: 52, rx: 8 }, 'bd-callout-tag');
        svgEl(ig, 'text', { x: landR(tc[0]), y: landR(tc[1]), 'text-anchor': 'middle' }, 'bd-label', '地形倒置');
      }
    }
    ret = landFinish(root, items, opts, box);
    if (ret.parts['地形倒置']) ret.parts['地形倒置'].anchor = [landR(P(W / 2, 0, 0)[0]), landR(box[1] - 64)];
    ret.surface = surf.filter(function (p, j) { return j % 8 === 0 || j === surf.length - 1; }).map(function (p) { return [landR(p[0]), landR(p[1])]; });
    return ret;
  }
  // —— 断层：块体 ——
  if (opts.fault === 'strike') return strataStrike(root, P, W, D, n, Et, th, b0, pal, force, opts, x0, y, s);
  var offs = (Array.isArray(opts.offsets) && opts.offsets.length ? opts.offsets : [0, -1, 0]).map(function (v) { return landClamp(+v || 0, -1, 1) * force * 70; });
  var nb = offs.length, cot = 1 / Math.tan(72 * Math.PI / 180);
  // 第 j 条断层在原地表高度 Et 处的位置；断层面向下降的一盘倾斜（下降盘在上方变宽），两盘一样高时直立
  var fx = [], dip = [];
  for (var j = 1; j < nb; j++) { fx.push(W * j / nb); dip.push(offs[j] < offs[j - 1] ? 1 : offs[j] > offs[j - 1] ? -1 : 0); }
  var FX = function (j, e) { return fx[j] + dip[j] * (Et - e) * cot; };   // 断层 j 在高度 e 处的 u
  var Lb = function (i, e) { return i === 0 ? 0 : FX(i - 1, e); }, Rb = function (i, e) { return i === nb - 1 ? W : FX(i, e); };
  var topB = function (i) { return Et + offs[i]; };
  var bndB = function (i, k) { return b0 + (k - 1) * th + offs[i]; };
  // 顶面和断层崖：从左往右
  var tg = svgEl(root, 'g', {}), fg = svgEl(root, 'g', { 'data-part': '断层' });
  var back = [];   // 顶面后沿：各块连成一条折线
  for (var i2 = 0; i2 < nb; i2++) {
    var tt = topB(i2), a1 = Lb(i2, tt), a2 = Rb(i2, tt);
    var quad = [P(a1, tt, 0), P(a2, tt, 0), P(a2, tt, D), P(a1, tt, D)];
    landPoly(tg, quad, 'bd-land-f-top');
    back.push(quad[3], quad[2]);
    if (i2 === 0) landLine(tg, [quad[0], quad[3]], 'bd-ink');
    else landLine(fg, [quad[0], quad[3]], 'bd-land-line');   // 断层在顶面的出露线（两盘一样高时也画）
    if (i2 < nb - 1 && offs[i2 + 1] < offs[i2]) {
      // 左盘高：断层崖朝右露出来，按岩层分色
      var eHi = tt, eLo = topB(i2 + 1), cuts = [eLo];
      for (var k4 = 1; k4 < n; k4++) { var be = bndB(i2, k4); if (be > eLo && be < eHi) cuts.push(be); }
      cuts.push(eHi);
      for (var c2 = 1; c2 < cuts.length; c2++) {
        var lo3 = cuts[c2 - 1], hi3 = cuts[c2], q = [P(FX(i2, lo3), lo3, 0), P(FX(i2, hi3), hi3, 0), P(FX(i2, hi3), hi3, D), P(FX(i2, lo3), lo3, D)];
        var kk = 1; while (kk < n && (lo3 + hi3) / 2 > bndB(i2, kk)) kk++;
        landPoly(fg, q, 'bd-land-f-' + pal[(kk - 1) % pal.length]);
        landPoly(fg, q, 'bd-land-shade');
        if (c2 > 1) landLine(fg, [q[0], q[3]], 'bd-land-line');
      }
      landLine(fg, [P(FX(i2, eHi), eHi, D), P(FX(i2, eLo), eLo, D)], 'bd-ink');
      landLine(fg, [P(FX(i2, eLo), eLo, 0), P(FX(i2, eLo), eLo, D)], 'bd-land-line');
    }
  }
  landLine(tg, back, 'bd-ink');
  landBlockSide(root, P, W, D, topB(nb - 1), function (k) { return bndB(nb - 1, k); }, n, pal);
  // 正面：每块每层一个四边形
  var fr = svgEl(root, 'g', {}), frl = [];
  for (var i3 = 0; i3 < nb; i3++) {
    var tops = topB(i3);
    for (var k5 = 1; k5 <= n; k5++) {
      var lo4 = Math.max(0, k5 === 1 ? 0 : bndB(i3, k5 - 1)), hi4 = Math.min(tops, k5 === n ? tops : bndB(i3, k5));
      if (hi4 - lo4 < 0.2) continue;
      landPoly(fr, [P(Lb(i3, lo4), lo4, 0), P(Rb(i3, lo4), lo4, 0), P(Rb(i3, hi4), hi4, 0), P(Lb(i3, hi4), hi4, 0)], 'bd-land-f-' + pal[(k5 - 1) % pal.length]);
      if (k5 < n && bndB(i3, k5) > 0 && bndB(i3, k5) < tops) frl.push([P(Lb(i3, hi4), hi4, 0), P(Rb(i3, hi4), hi4, 0)]);
    }
  }
  var outline = [P(0, 0, 0)];
  for (var i4 = 0; i4 < nb; i4++) { outline.push(P(Lb(i4, topB(i4)), topB(i4), 0)); outline.push(P(Rb(i4, topB(i4)), topB(i4), 0)); }
  outline.push(P(W, 0, 0));
  frl.forEach(function (l) { landLine(fr, l, 'bd-land-line'); });
  landPoly(fr, outline, 'bd-ink');
  var fg2 = svgEl(root, 'g', { 'data-part': '断层' });
  for (var j2 = 0; j2 < nb - 1; j2++) {
    var lowTop = Math.min(topB(j2), topB(j2 + 1));
    landLine(fg2, [P(FX(j2, 0), 0, 0), P(FX(j2, lowTop), lowTop, 0)], 'bd-ink');
    items.push({ name: '断层', at: P(FX(j2, lowTop * 0.4), lowTop * 0.4, 0), side: j2 < (nb - 1) / 2 ? 'left' : 'right' });
    // 运动方向：断层两侧各一个白箭头，沿断层面一上一下（图 2.17b）
    if (opts.arrows !== false && offs[j2] !== offs[j2 + 1]) {
      var up = offs[j2] > offs[j2 + 1] ? -1 : 1, em2 = lowTop * 0.62, half = 44, g2 = svgEl(root, 'g', {});
      [[-1, -up], [1, up]].forEach(function (sd) {
        var e1 = em2 - sd[1] * half, e2 = em2 + sd[1] * half;
        landArrow(g2, P(FX(j2, e1) + sd[0] * 24, e1, 0), P(FX(j2, e2) + sd[0] * 24, e2, 0), 'bd-land-move', 8, 22);
      });
    }
  }
  if (items.length > 1) items = [items[0]];   // 几条断层只标一个名称
  box = [x0, P(0, Et + 70 * force, D)[1], P(W, 0, D)[0], y];
  return landFinish(root, items, opts, box);
}

// 块体右侧面：u = W 处从底到 top，按岩层分色、压暗一档；k 层顶面高度 bnd(k)
function landBlockSide(root, P, W, D, top, bnd, n, pal) {
  var g = svgEl(root, 'g', {}), cuts = [0];
  for (var k = 1; k < n; k++) { var b = bnd(k); if (b > 0 && b < top) cuts.push(b); }
  cuts.push(top);
  for (var i = 1; i < cuts.length; i++) {
    var lo = cuts[i - 1], hi = cuts[i], q = [P(W, lo, 0), P(W, hi, 0), P(W, hi, D), P(W, lo, D)];
    var kk = 1; while (kk < n && (lo + hi) / 2 > bnd(kk)) kk++;
    landPoly(g, q, 'bd-land-f-' + pal[(kk - 1) % pal.length]);
    landPoly(g, q, 'bd-land-shade');
    if (i > 1) landLine(g, [q[0], q[3]], 'bd-land-line');
  }
  landPoly(g, [P(W, 0, 0), P(W, top, 0), P(W, top, D), P(W, 0, D)], 'bd-ink');
}

// 水平方向位移的断层（图 2.17a）：左右两半沿断层面一前一后错开，顶面画运动方向
function strataStrike(root, P, W, D, n, Et, th, b0, pal, force, opts, x0, y, s) {
  var sh = force * 70, half = W / 2, items = [];
  var bnd = function (k) { return b0 + (k - 1) * th; };
  var drawHalf = function (u0, u1, d0, sideFace, sideDepth) {
    var Q = function (u, e, d) { return P(u, e, d + d0); };
    var g = svgEl(root, 'g', {});
    var topQ = [Q(u0, Et, 0), Q(u1, Et, 0), Q(u1, Et, D), Q(u0, Et, D)];
    landPoly(g, topQ, 'bd-land-f-top');
    landPoly(g, topQ, 'bd-ink');
    if (sideFace) {
      // 右侧面，只画 [0, sideDepth] 这一段（其余贴着另一半）
      var cuts = [0];
      for (var k = 1; k < n; k++) cuts.push(bnd(k));
      cuts.push(Et);
      for (var i = 1; i < cuts.length; i++) {
        var q = [Q(u1, cuts[i - 1], 0), Q(u1, cuts[i], 0), Q(u1, cuts[i], sideDepth), Q(u1, cuts[i - 1], sideDepth)];
        landPoly(g, q, 'bd-land-f-' + pal[(i - 1) % pal.length]);
        landPoly(g, q, 'bd-land-shade');
        if (i > 1) landLine(g, [q[0], q[3]], 'bd-land-line');
      }
      landPoly(g, [Q(u1, 0, 0), Q(u1, Et, 0), Q(u1, Et, sideDepth), Q(u1, 0, sideDepth)], 'bd-ink');
    }
    // 正面：先平涂各层，再画层面线（后画的填色会盖住先画的线的一半）
    for (var k2 = 1; k2 <= n; k2++) {
      var lo = k2 === 1 ? 0 : bnd(k2 - 1), hi = k2 === n ? Et : bnd(k2);
      landPoly(g, [Q(u0, lo, 0), Q(u1, lo, 0), Q(u1, hi, 0), Q(u0, hi, 0)], 'bd-land-f-' + pal[(k2 - 1) % pal.length]);
    }
    for (var k3 = 1; k3 < n; k3++) landLine(g, [Q(u0, bnd(k3), 0), Q(u1, bnd(k3), 0)], 'bd-land-line');
    landPoly(g, [Q(u0, 0, 0), Q(u1, 0, 0), Q(u1, Et, 0), Q(u0, Et, 0)], 'bd-ink');
    return Q;
  };
  var QR = drawHalf(half, W, sh, true, D);
  var QL = drawHalf(0, half, -sh, true, 2 * sh);
  var fg = svgEl(root, 'g', { 'data-part': '断层' });
  landLine(fg, [QL(half, Et, 2 * sh), QR(half, Et, D)], 'bd-ink');
  items.push({ name: '断层', at: QR(half, Et, D * 0.55), side: 'left' });
  if (opts.arrows !== false && force > 0.02) {
    var g = svgEl(root, 'g', {});
    landArrow(g, QL(half * 0.55, Et, D * 0.7), QL(half * 0.55, Et, D * 0.25), 'bd-land-move', 8, 22);
    landArrow(g, QR(half * 1.45, Et, D * 0.3), QR(half * 1.45, Et, D * 0.75), 'bd-land-move', 8, 22);
  }
  var box = [x0, P(0, Et, D + sh)[1], P(W, 0, D + sh)[0], P(0, 0, -sh)[1]];
  return landFinish(root, items, opts, box);
}

// —— plateBoundary：板块边界剖面 ——

// 二次贝塞尔上的点
function landQ(a, c, b, k) { var m = 1 - k; return [m * m * a[0] + 2 * m * k * c[0] + k * k * b[0], m * m * a[1] + 2 * m * k * c[1] + k * k * b[1]]; }

// 板块边界剖面：人教版选择性必修 1 图 2.21（板块的相向运动）a 大陆与大陆碰撞、b 大洋板块俯冲到大陆板块下方；张裂照图 2.22 和正文画成示意。
// (x, y) 是剖面底边中点，scale 1 时约 800 宽、440 高（碰撞时山顶更高）。
// opts = { type（'subduct' 俯冲，默认 / 'collide' 碰撞 / 'rift' 张裂）, t（演变进度 0…1，默认 1。俯冲：大洋板块越插越深，海岸山脉升高，t > 0.45 出现熔融和火山；
//          碰撞：褶皱山系升高、山根加深；张裂：0…0.6 裂谷下陷、软流层上拱，0.6 以后两侧分开，中间生成新的洋壳、海水灌入）,
//          arrows（默认 true：板块运动方向的白箭头，按教材画在板块上）, 以及共用 opts }。
// 结构：俯冲 ——「大洋板块」「大陆板块」「海沟」「海岸山脉」「软流层」「地震」「熔融」（t ≤ 0.45 时没有熔融）；
//       碰撞 ——「大陆板块」（左右各一个名称）「褶皱山系」「软流层」；张裂 ——「大陆板块」（左右各一个）「裂谷」（t ≤ 0.6）或「海洋」（t > 0.6）「软流层」。
function plateBoundary(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = landClamp(opts.t == null ? 1 : +opts.t || 0, 0, 1), type = opts.type === 'collide' || opts.type === 'rift' ? opts.type : 'subduct';
  var W = 800, x0 = x - W / 2 * s;
  var P = function (u, e) { return [x0 + u * s, y - e * s]; };
  var Ps = function (pts) { return pts.map(function (p) { return P(p[0], p[1]); }); };
  var root = svgEl(parent, 'g', {}, 'bd-landform');
  artDefs(root);
  var items = [], top, arrows = opts.arrows !== false;
  var mg = svgEl(root, 'g', { 'data-part': '软流层' });
  var mantle = function (eTop) { svgEl(mg, 'rect', { x: landR(x0), y: landR(y - eTop * s), width: landR(W * s), height: landR(eTop * s) }, 'bd-land-f-mantle'); };
  if (type === 'subduct') top = plateSubduct(root, P, Ps, t, arrows, items, mantle);
  else if (type === 'collide') top = plateCollide(root, P, Ps, t, arrows, items, mantle, W);
  else top = plateRift(root, P, Ps, t, arrows, items, mantle, W);
  return landFinish(root, items, opts, [x0, y - top * s, x0 + W * s, y]);
}

// 俯冲（图 2.21b），量自原图：海面 377，洋底 347，海沟在 u = 280（深 313），大洋板块厚 110，俯冲带先缓后陡，到底约 50°。返回地表最高处的高度
function plateSubduct(root, P, Ps, t, arrows, items, mantle) {
  var sea = 377, th = 110, uT = 280;
  // 大洋板块顶面：从左边洋底起，按弧长 s 积分走向角。洋底近乎水平，到海沟前先弯下约 24°（海沟的外坡），再平滑地加到约 50°（顶面、底面都是光滑曲线）
  var top = [], ds = 2;
  for (var p = [0, 347], sl = 0; p[1] > -80 && sl < 1400; sl += ds) {
    var k1 = landClamp((sl - 160) / 120, 0, 1), k2 = landClamp((sl - 290) / 220, 0, 1);
    var a = (2 + 22 * k1 * k1 * (3 - 2 * k1) + 26 * k2 * k2 * (3 - 2 * k2)) * Math.PI / 180;
    top.push({ u: p[0], e: p[1], s: sl, c: Math.cos(a), n: Math.sin(a) });
    p = [p[0] + Math.cos(a) * ds, p[1] - Math.sin(a) * ds];
  }
  var at = function (s) { var i = landClamp(Math.round(s / ds), 0, top.length - 1); return top[i]; };
  var sAtU = function (u) { for (var i = 0; i < top.length; i++) if (top[i].u >= u) return top[i].s; return top[top.length - 1].s; };
  var below = function (q, d) { return [q.u - q.n * d, q.e - q.c * d]; };   // 顶面往板块里 d
  var sT = sAtU(uT), sV = sAtU(565), sEnd = top[top.length - 1].s;
  // 板块前端：t = 0 刚过海沟，t = 0.45 到 u ≈ 565（开始熔融），t = 1 插到底
  var sTip = t <= 0.45 ? landLerp(sT + 70, sV, t / 0.45) : landLerp(sV, sEnd, (t - 0.45) / 0.55);
  var tipQ = at(sTip), slabTop = top.filter(function (q) { return q.s <= sTip; });
  // 大陆板块地表：海沟 → 大陆坡 → 海岸 → 海岸山脉（t > 0.45 时顶上是火山口）→ 高原；山高随 t
  var kh = 0.35 + 0.65 * t, volc = t > 0.45, vents = [522, 554];
  var hill = volc ? [[420, 392], [470, 410], [505, 428], [522, 442], [538, 436], [554, 442], [590, 422], [680, 402], [800, 392]]
    : [[420, 392], [470, 410], [505, 428], [538, 444], [575, 428], [620, 412], [680, 402], [800, 392]];
  var land = [[uT, at(sT).e], [300, 330], [325, 352], [360, sea]].concat(hill.map(function (q) { return [q[0], sea + (q[1] - sea) * kh]; }));
  var peakE = Math.max.apply(null, land.map(function (q) { return q[1]; }));
  mantle(sea);
  // 海水：洋底、海沟、大陆坡以上
  var floor = top.filter(function (q) { return q.s <= sT; }).map(function (q) { return [q.u, q.e]; });
  landPoly(root, Ps([[0, sea]].concat(floor, land.slice(1, 4))), 'bd-land-f-sea');
  var n = (plateSubduct.n = (plateSubduct.n || 0) + 1), cid = 'bd-land-pclip-' + n;
  landPoly(svgEl(svgEl(root, 'defs', {}), 'clipPath', { id: cid }), Ps([[0, 0], [800, 0], [800, 600], [0, 600]]));
  var clip = svgEl(root, 'g', { 'clip-path': 'url(#' + cid + ')' });
  // 大陆板块：地表以下、整条俯冲带顶面以上（还没插到的部分下面是软流层）
  var under = top.filter(function (q) { return q.s >= sT; }).map(function (q) { return [q.u, q.e]; });
  var cg = svgEl(clip, 'g', { 'data-part': '大陆板块' });
  landPoly(cg, Ps(land.concat([[800, 0], [800, -80]], under.slice().reverse())), 'bd-land-f-crust');
  // 大洋板块：顶面 → 圆钝的前缘 → 底面（顶面沿法线平移 th）
  var og = svgEl(clip, 'g', { 'data-part': '大洋板块' }), cap = [], ctr = below(tipQ, th / 2);
  for (var f = 0; f <= 12; f++) {
    var ph = Math.PI * f / 12;
    cap.push([ctr[0] + Math.cos(ph) * tipQ.n * th / 2 + Math.sin(ph) * tipQ.c * th * 0.32, ctr[1] + Math.cos(ph) * tipQ.c * th / 2 - Math.sin(ph) * tipQ.n * th * 0.32]);
  }
  var bot = slabTop.map(function (q) { return below(q, th); });
  landPoly(og, Ps(slabTop.map(function (q) { return [q.u, q.e]; }).concat(cap, bot.slice().reverse())), 'bd-land-f-ocean');
  landLine(og, Ps(bot.concat(cap.slice().reverse())), 'bd-land-line');
  // 板块顶面：洋底、海沟、俯冲带是同一条线；前缘以下的俯冲带是大陆板块的底
  landLine(clip, Ps(under.length ? floor.concat(under) : floor), 'bd-land-line');
  landLine(root, Ps(land.slice(0, 4)), 'bd-land-line');
  // 海沟：洋底在大陆坡前凹下去的一道槽，闭合的水体（高亮时描它的外形）
  var rim = at(sT).e + 26, hgPts = floor.filter(function (q) { return q[1] <= rim; });
  var slopeAt = function (e) { for (var i = 1; i < 4; i++) if (land[i][1] >= e) return landLerp(land[i - 1][0], land[i][0], (e - land[i - 1][1]) / (land[i][1] - land[i - 1][1])); return land[3][0]; };
  var hg = svgEl(root, 'g', { 'data-part': '海沟' });
  var hgV = hgPts.concat(land.slice(1, 2).filter(function (q) { return q[1] <= rim; }), [[slopeAt(rim), rim]]);
  landPoly(hg, Ps(hgV), 'bd-land-f-sea');
  landLine(hg, Ps(hgV), 'bd-land-line');
  // 地震：俯冲带顶面上一串小三角，底边贴在界面上，从海沟以下一段开始，沿界面往下排
  var qs = [], qg = sTip - 30 >= sT + 80 ? svgEl(root, 'g', { 'data-part': '地震' }) : null;
  for (var sq = sT + 80; qg && sq <= Math.min(sT + 80 + 4 * 34, sTip - 30) + 1e-9; sq += 34) {
    var q0 = at(sq), tx = q0.c, ty = -q0.n, nx = q0.n, ny = q0.c;   // 沿界面向下 (tx, ty)，朝大陆一侧 (nx, ny)
    landPoly(qg, Ps([[q0.u - tx * 10, q0.e - ty * 10], [q0.u + tx * 10, q0.e + ty * 10], [q0.u + nx * 17, q0.e + ny * 17]]), 'bd-land-quake');
    qs.push([q0.u + nx * 8, q0.e + ny * 8]);
  }
  // 熔融：俯冲板块深处顶面上一条岩浆带，越往后越厚；两条通道从它的顶上直上火山口
  if (volc) {
    var mk = Math.min(1, (t - 0.45) / 0.45), fg = svgEl(clip, 'g', { 'data-part': '熔融' });
    var s1 = Math.min(sTip - 14, sAtU(590)), s0 = sAtU(470), up = [], dn = [];
    for (var z = 0; z <= 20; z++) {
      var qz = at(landLerp(s0, s1, z / 20)), wv = (16 + 18 * mk) * Math.pow(Math.sin(Math.PI * z / 20), 0.7);
      up.push([qz.u + qz.n * wv, qz.e + qz.c * wv]); dn.push([qz.u, qz.e]);
    }
    var surfAt = function (u) { for (var i = 1; i < land.length; i++) if (land[i][0] >= u) return landLerp(land[i - 1][1], land[i][1], (u - land[i - 1][0]) / (land[i][0] - land[i - 1][0])); return land[land.length - 1][1]; };
    var meltAt = function (u) { for (var i = 1; i < up.length; i++) if ((up[i - 1][0] - u) * (up[i][0] - u) <= 0) return landLerp(up[i - 1][1], up[i][1], (u - up[i - 1][0]) / ((up[i][0] - up[i - 1][0]) || 1)); return null; };
    vents.forEach(function (u) { var e0 = meltAt(u); if (e0 != null) landLine(fg, Ps([[u, e0], [u, surfAt(u) - 3]]), 'bd-land-vent'); });
    landPoly(fg, Ps(up.concat(dn.slice().reverse())), 'bd-land-magma');
    var mr = up[16];
    items.push({ name: '熔融', at: P(mr[0] + 4, mr[1] - 6), side: 'right' });
  }
  var mtn = svgEl(root, 'g', { 'data-part': '海岸山脉' });
  landLine(mtn, Ps(land.slice(4)), 'bd-ink');
  landPoly(root, Ps([[0, 0], [0, sea], [360, sea]].concat(land.slice(4), [[800, 0]])), 'bd-ink');
  if (arrows) {
    var ag = svgEl(root, 'g', {});
    landArrow(ag, P(100, 292), P(190, 292), 'bd-land-move');
    if (sTip > sT + 190) {
      var m1 = below(at(sT + 70), th / 2), m2 = below(at(sT + 170), th / 2);
      landArrow(ag, P(m1[0], m1[1]), P(m2[0], m2[1]), 'bd-land-move');
    }
    landArrow(ag, P(770, 300), P(690, 300), 'bd-land-move');
  }
  var hgC = [uT - 12, (at(sT).e + rim) / 2 + 2];
  // 海沟的引线先斜上到海水里再往左（水平引出会压住洋底和大洋板块）；地震的引线先竖直上到山顶以上再往右，不穿通道和箭头
  items.push({ name: '海沟', at: P(hgC[0], hgC[1]), via: P(hgC[0] - 30, sea - 12), side: 'left', keep: true },
    { name: '大洋板块', at: P(60, 285), side: 'left', keep: true }, { name: '软流层', at: P(90, 110), side: 'left', keep: true },
    { name: '海岸山脉', at: P(538, peakE), side: 'right' }, { name: '大陆板块', at: P(730, 235), side: 'right' });
  if (qs.length) { var qm = qs[Math.floor((qs.length - 1) / 2)]; items.push({ name: '地震', at: P(qm[0], qm[1]), via: P(qm[0], peakE + 44), side: 'right' }); }
  return peakE;
}

// 大陆与大陆碰撞（图 2.21a）：地壳顶 330、底 210，山系在正中，山根向下呈 V 形。t = 0 两块刚接触，地表平；t 越大山越高、根越深、褶皱越强，山顶积雪随山升高出现
function plateCollide(root, P, Ps, t, arrows, items, mantle, W) {
  var h = 200 * t, r = 140 * t, w = 140 + 60 * t, N = 240, Pk = 52;
  var bump = function (u) { var d = (u - 400) / w; return Math.abs(d) >= 1 ? 0 : Math.pow(Math.cos(Math.PI / 2 * d), 2); };
  // 峰：山顶三座尖峰，按 Pk 等距、左右对称，峰尖落在包络线上，峰间切下 0.3h；两座边峰往外直接接上山坡
  var tooth = function (u) { var v = (u - 400) / Pk + 0.5; return 1 - 2 * Math.abs(v - Math.floor(v) - 0.5); };
  var wT = function (u) { return Math.abs(u - 400) <= Pk ? 1 : 0; };   // 只在两座边峰之间切齿，边峰外侧直接是山坡
  var wS = function (u) { var d = (u - 400) / (1.9 * Pk); return Math.abs(d) >= 1 ? 0 : Math.pow(Math.cos(Math.PI / 2 * d), 1.5); };
  var smooth = function (u) { return 330 + h * bump(u); };
  var topC = function (u) { return smooth(u) - 0.3 * h * wT(u) * (1 - tooth(u)); };
  var baseC = function (u) { var d = Math.abs(u - 400) / (w * 0.9); return 210 - (d >= 1 ? 0 : r * Math.pow(1 - d, 1.4)); };
  var us = [];
  for (var i = 0; i <= N; i++) us.push(W * i / N);
  [-1, -0.5, 0, 0.5, 1].forEach(function (k) { us.push(400 + k * Pk); });   // 峰谷正好落在采样点上，峰尖不被削平
  us = us.sort(function (a, b) { return a - b; }).filter(function (u, j, a) { return !j || u - a[j - 1] > 0.5; });
  var topPts = us.map(function (u) { return [u, topC(u)]; }), basePts = us.map(function (u) { return [u, baseC(u)]; });
  var half = us.indexOf(400);
  mantle(330);
  [[0, half], [half, us.length - 1]].forEach(function (rg) {
    var g = svgEl(root, 'g', { 'data-part': '大陆板块' }), tp = topPts.slice(rg[0], rg[1] + 1), bp = basePts.slice(rg[0], rg[1] + 1);
    landPoly(g, Ps(tp.concat(bp.slice().reverse())), 'bd-land-f-crust');
  });
  // 褶皱山系：山体（地壳顶 330 以上）。岩层面画在它上面
  var mtn = topPts.filter(function (q) { return bump(q[0]) > 0; });
  if (h > 12) landPoly(svgEl(root, 'g', { 'data-part': '褶皱山系' }), Ps(mtn.concat([[mtn[mtn.length - 1][0], 330], [mtn[0][0], 330]])), 'bd-land-f-crust');
  // 岩层面：地壳里三条等距的层面线，越靠上随山体抬得越高，在山系下面弯成左右对称的褶皱（中间一个背斜），幅度随 t
  var fl = svgEl(root, 'g', {}), lam = 2 * w / 3;
  [0.25, 0.5, 0.75].forEach(function (f) {
    landLine(fl, Ps(us.map(function (u) { return [u, 210 + 120 * f + 0.65 * f * h * bump(u) + 12 * t * bump(u) * Math.cos(2 * Math.PI * (u - 400) / lam)]; })), 'bd-land-line');
  });
  // 峰顶积雪：下沿顺着峰脊呈锯齿，峰尖厚、峰间薄，随山升高才出现
  if (h > 12) {
    var mt = svgEl(root, 'g', { 'data-part': '褶皱山系' });
    var dS = Math.max(0, 0.6 * h - 20), snow = topPts.filter(function (q) { return wS(q[0]) > 0.02; });
    if (dS > 2 && snow.length > 2) {
      var low = snow.map(function (q) { return [q[0], q[1] - dS * wS(q[0]) * (0.3 + 0.7 * (wT(q[0]) ? tooth(q[0]) : 1))]; });
      landPoly(mt, Ps(snow.concat(low.slice().reverse())), 'bd-land-f-snow');
      landLine(mt, Ps(low), 'bd-land-line');
    }
    landLine(mt, Ps(mtn), 'bd-ink');
    items.push({ name: '褶皱山系', at: P(400, topC(400)), side: 'right' });
  }
  landLine(root, Ps(basePts), 'bd-land-line');
  landPoly(root, Ps([[0, 0]].concat(topPts, [[W, 0]])), 'bd-ink');
  if (arrows) {
    var ag = svgEl(root, 'g', {});
    landArrow(ag, P(50, 285), P(140, 285), 'bd-land-move', 10, 26);   // 夹在上面两条层面线之间
    landArrow(ag, P(750, 285), P(660, 285), 'bd-land-move', 10, 26);
  }
  items.push({ name: '大陆板块', at: P(100, 225), side: 'left' }, { name: '大陆板块', at: P(700, 225), side: 'right' },
    { name: '软流层', at: P(130, 110), side: 'left', keep: true });
  return Math.max.apply(null, topPts.map(function (q) { return q[1]; }));
}

// 张裂（示意，教材只有红海扩张的地图）：地壳顶 330、底 210；裂谷两侧断层倾向中间。t ≤ 0.6 裂谷下陷、软流层上拱；
// 之后两侧大陆分开，中间生成新的洋壳（中间薄，两侧接大陆板块），海水灌成一片海洋
function plateRift(root, P, Ps, t, arrows, items, mantle, W) {
  var t1 = Math.min(1, t / 0.6), gap = t > 0.6 ? 240 * (t - 0.6) / 0.4 : 0, drop = 60 * t1, seaE = 315;
  var wg = 150 + 50 * t1, cot = 1 / Math.tan(65 * Math.PI / 180);
  var bumpR = function (u) { var d = (u - 400) / 260; return Math.abs(d) >= 1 ? 0 : Math.pow(Math.cos(Math.PI / 2 * d), 2); };
  var baseR = function (u) { return 210 + 30 * t1 * bumpR(u); };
  var fL = function (e) { return 400 - wg / 2 - gap / 2 + (330 - e) * cot; }, fR = function (e) { return 400 + wg / 2 + gap / 2 - (330 - e) * cot; };
  var hit = function (f) { for (var e = 330; e > 0; e -= 1) if (e <= baseR(f(e))) return e; return 0; };
  var baseSeg = function (u0, u1) { var o = []; for (var z = 0; z <= 30; z++) { var u = landLerp(u0, u1, z / 30); o.push([u, baseR(u)]); } return o; };
  var gT = 330 - drop, mL = 400 - gap / 2, mR = 400 + gap / 2;
  mantle(245);
  var lg = svgEl(root, 'g', { 'data-part': '大陆板块' }), rg = svgEl(root, 'g', { 'data-part': '大陆板块' }), ln = svgEl(root, 'g', {});
  var midName = gap > 0 ? '海洋' : '裂谷', mid;
  if (gap > 0) {
    // 两块大陆：顶面 → 断层崖（大陆坡）→ 下陷的一级台地 → 接新洋壳；洋壳顶面比台地低 12
    var oT = gT - 12, bev = Math.min(12, gap / 2);
    landPoly(lg, Ps([[0, 330], [fL(330), 330], [fL(gT), gT], [mL - bev, gT], [mL, oT], [mL, baseR(mL)]].concat(baseSeg(mL, 0).slice(1))), 'bd-land-f-crust');
    landPoly(rg, Ps([[fR(330), 330], [W, 330]].concat(baseSeg(W, mR), [[mR, oT], [mR + bev, gT], [fR(gT), gT]])), 'bd-land-f-crust');
    landPoly(svgEl(root, 'g', {}), Ps([[mL, oT], [mR, oT]].concat(baseSeg(mR, mL))), 'bd-land-f-ocean');
    var floor = [[fL(seaE), seaE], [fL(gT), gT], [mL - bev, gT], [mL, oT], [mR, oT], [mR + bev, gT], [fR(gT), gT], [fR(seaE), seaE]];
    mid = svgEl(root, 'g', { 'data-part': '海洋' });
    landPoly(mid, Ps(floor), 'bd-land-f-sea');
    landLine(ln, Ps(floor), 'bd-land-line');
    landLine(ln, Ps([[mL, oT], [mL, baseR(mL)]]), 'bd-land-line');
    landLine(ln, Ps([[mR, oT], [mR, baseR(mR)]]), 'bd-land-line');
    landLine(ln, Ps(baseSeg(0, W)), 'bd-land-line');
    landPoly(root, Ps([[0, 0], [0, 330], [fL(330), 330], [fL(seaE), seaE], [fR(seaE), seaE], [fR(330), 330], [W, 330], [W, 0]]), 'bd-ink');
  } else {
    var eL = hit(fL), eR = hit(fR);
    landPoly(lg, Ps([[0, 330], [fL(330), 330], [fL(eL), eL]].concat(baseSeg(fL(eL), 0).slice(1))), 'bd-land-f-crust');
    landPoly(rg, Ps([[fR(330), 330], [W, 330]].concat(baseSeg(W, fR(eR)), [[fR(eR), eR]])), 'bd-land-f-crust');
    mid = svgEl(root, 'g', { 'data-part': '裂谷' });
    landPoly(mid, Ps([[fL(gT), gT], [fR(gT), gT]].concat(baseSeg(fR(eR), fL(eL)))), 'bd-land-f-crust');
    landLine(ln, Ps([[fL(gT), gT], [fL(eL), eL]]), 'bd-land-line');
    landLine(ln, Ps([[fR(gT), gT], [fR(eR), eR]]), 'bd-land-line');
    landLine(ln, Ps(baseSeg(0, W)), 'bd-land-line');
    landPoly(root, Ps([[0, 0], [0, 330], [fL(330), 330], [fL(gT), gT], [fR(gT), gT], [fR(330), 330], [W, 330], [W, 0]]), 'bd-ink');
  }
  if (arrows) {
    var ag = svgEl(root, 'g', {});
    landArrow(ag, P(180, 288), P(90, 288), 'bd-land-move');
    landArrow(ag, P(620, 288), P(710, 288), 'bd-land-move');
    if (t > 0.05) landArrow(ag, P(400, 40), P(400, Math.min(baseR(400) - 30, 120 + 40 * t1)), 'bd-land-move');
  }
  // 裂谷、海洋的引线先竖直上到地面以上再往右（水平引出会穿过右边的大陆板块和箭头）
  var mp = gap > 0 ? [400, (gT - 12 + seaE) / 2] : [400 + wg / 6, gT + 8];
  items.push({ name: '大陆板块', at: P(100, 235), side: 'left' }, { name: '大陆板块', at: P(700, 235), side: 'right' },
    { name: midName, at: P(mp[0], mp[1]), via: P(mp[0], 372), side: 'right' }, { name: '软流层', at: P(150, 110), side: 'left', keep: true });
  return 330;
}

// —— riverValley：河谷的演变 ——

// 河谷的演变：人教版选择性必修 1 图 2.27（a「V」形河谷 → b 河道弯曲、河谷拓宽 → c 宽而浅的槽形河谷）和正文「凹岸侵蚀、凸岸堆积」。
// 河流从块体后方流向正面，正面就是横剖面，顶面就是平面。(x, y) 是正面底边中点；块体 scale 1 时约 1000 宽、360 高（块体厚约为宽的八分之一，照图 2.27），
// 剖面约 760 宽、200 高（竖向放大 2 倍，谷才看得清），平面约 760 宽、420 高。
// opts = { t（演变进度 0…1，默认 0.5：0 时河道近乎平直、谷窄而深呈「V」形，谷口约占宽度的两成；越大河道越弯曲、谷底越宽越浅，河漫滩的泥沙越厚；
//            1 时是宽而浅的槽形河谷，谷口约占宽度的五成五，谷底约占四成）,
//          view（'block' 块体，默认 / 'section' 只画正面的横剖面 / 'plan' 只画平面）, arrows（默认 true：河面上画流向箭头）, 以及共用 opts }。
// 块体和剖面的正面正好切在一个河湾的顶点：图左是凹岸（河道紧贴谷坡，岸陡），图右是凸岸（泥沙堆积，坡缓）。平面图标中间那个河湾，凹岸在图右。
// 结构：「河流」，河道弯得明显以后（t 约 0.15 起）有「凹岸」「凸岸」，谷底宽出河道以后（t 约 0.3 起）有「河漫滩」。labels 为 true 时 t 小只标河流。
function riverValley(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, t = landClamp(opts.t == null ? 0.5 : +opts.t || 0, 0, 1), view = opts.view === 'section' || opts.view === 'plan' ? opts.view : 'block';
  // 进深方向斜 58°、缩成 0.72（图 2.27 的块体也是这样斜）；块体厚 H = 100
  var W = 760, D = 420, H = 100, cw = 40, ang = 58 * Math.PI / 180, vx = 0.72 * Math.cos(ang), vy = -0.72 * Math.sin(ang), Dv = view === 'block' ? D : 0;
  var ve = view === 'section' ? 2 : 1;
  // 谷口半宽 hw、谷底半宽 fw、谷底深 zf：谷坡水平宽 55 不变（两坡都缓于斜视角，都看得见），t = 0 时谷底就是河道（「V」形）
  var hw = 75 + 135 * t, fw = hw - 55, zf = -(50 - 20 * t), bed = zf - 12, dep = 12 + 8 * t, mid = W / 2;
  var x0 = x - (W + Dv * vx) / 2 * s;
  // 局部坐标：u 横向（0…W），e 高度（地面 0，向下为负），d 进深（正面 0，后面 D）
  var P = view === 'plan' ? function (u, e, d) { return [x0 + u * s, y - d * s]; } : function (u, e, d) { d = d || 0; return [x0 + (u + d * vx) * s, y - ((e + H) * ve - d * vy) * s]; };
  var root = svgEl(parent, 'g', {}, 'bd-landform');
  artDefs(root);
  // 河道中线：正弦生成的曲线（走向角 = ω·sin(2πs/λ)），一整个波长，两头和正面、后面垂直；横向缩放到摆幅正好碰到谷底边
  var om = 0.25 + 1.5 * t, N = 120, raw = [[0, 0]];
  for (var i = 1; i <= N; i++) {
    var th = om * Math.sin(2 * Math.PI * (i - 0.5) / N), p = raw[i - 1];
    raw.push([p[0] + Math.sin(th), p[1] + Math.cos(th)]);
  }
  var umin = Math.min.apply(null, raw.map(function (q) { return q[0]; })), umax = Math.max.apply(null, raw.map(function (q) { return q[0]; }));
  var amp = Math.max(0, fw - cw / 2), ku = umax - umin > 1e-6 ? 2 * amp / (umax - umin) : 0, kd = D / raw[N][1];
  var cl = raw.map(function (q) { return [mid + (q[0] - (umin + umax) / 2) * ku, q[1] * kd]; });
  var bank = function (sg) {
    return cl.map(function (q, j) {
      var a = cl[Math.max(0, j - 1)], b = cl[Math.min(N, j + 1)], dx = b[0] - a[0], dd = b[1] - a[1], L = Math.hypot(dx, dd) || 1;
      return [q[0] + sg * dd / L * cw / 2, q[1] - sg * dx / L * cw / 2];
    });
  };
  var bankL = bank(-1), bankR = bank(1), riverPoly = bankL.concat(bankR.slice().reverse());
  var items = [], plain = fw - cw / 2 > 40, bent = amp > 20;   // 河道弯得明显了才分凹岸、凸岸
  var Lr = mid - hw, Lf = mid - fw, Rf = mid + fw, Rr = mid + hw;
  // 正面切口处河道的两岸：和平面河道在正面边上的两岸一致
  var ca = bankL[0][0], cb = bankR[0][0];
  // 谷坡的晕滃线：两坡都画，从坡顶边缘起笔往下，长为坡长的四成，沿进深等距
  var hach = function (g, a, b, e0, e1, step) {
    for (var d2 = step / 2; d2 < D - 4; d2 += step) landLine(g, [P(a, e0, d2), P(landLerp(a, b, 0.4), landLerp(e0, e1, 0.4), d2)], 'bd-land-hachure');
  };
  var drawRiver = function (g, e) {
    landPoly(g, riverPoly.map(function (q) { return P(q[0], e, q[1]); }), 'bd-land-f-sea');
    landLine(g, bankL.map(function (q) { return P(q[0], e, q[1]); }), 'bd-land-line');
    landLine(g, bankR.map(function (q) { return P(q[0], e, q[1]); }), 'bd-land-line');
    if (opts.arrows !== false) landArrow(g, P(cl[Math.round(N * 0.93)][0], e, cl[Math.round(N * 0.93)][1]), P(cl[Math.round(N * 0.8)][0], e, cl[Math.round(N * 0.8)][1]), 'bd-land-move', 7, 18);
  };
  // 和某段河岸重合的一段线（同样 2px），放进凹岸、凸岸的组里，高亮时按它描边；河岸本身仍是一条连续的线
  var bankSeg = function (g, b, j0, j1, e) { landLine(g, b.slice(j0, j1 + 1).map(function (q) { return P(q[0], e, q[1]); }), 'bd-land-line'); };
  if (view === 'plan') {
    // 平面：地面、两侧谷坡（晕滃线表示陡坡）、谷底泥沙、河道
    landPoly(root, [P(0, 0, 0), P(W, 0, 0), P(W, 0, D), P(0, 0, D)], 'bd-land-f-top');
    var wg = svgEl(root, 'g', {});
    [[Lr, Lf], [Rr, Rf]].forEach(function (w) {
      if (Math.abs(w[0] - w[1]) < 1) return;
      landPoly(wg, [P(w[0], 0, 0), P(w[1], 0, 0), P(w[1], 0, D), P(w[0], 0, D)], 'bd-land-f-slope');
      hach(wg, w[0], w[1], 0, 0, 18);
      landLine(wg, [P(w[0], 0, 0), P(w[0], 0, D)], 'bd-land-line');
    });
    if (plain) landPoly(svgEl(root, 'g', { 'data-part': '河漫滩' }), [P(Lf, 0, 0), P(Rf, 0, 0), P(Rf, 0, D), P(Lf, 0, D)], 'bd-land-f-sand');
    drawRiver(svgEl(root, 'g', { 'data-part': '河流' }), 0);
    landPoly(root, [P(0, 0, 0), P(W, 0, 0), P(W, 0, D), P(0, 0, D)], 'bd-ink');
    var am = N / 2;   // 中间的河湾顶点：河道偏向图右，凹岸在右
    if (bent) {
      bankSeg(svgEl(root, 'g', { 'data-part': '凹岸' }), bankR, am - 14, am + 14, 0);
      bankSeg(svgEl(root, 'g', { 'data-part': '凸岸' }), bankL, am - 14, am + 14, 0);
      items.push({ name: '凹岸', at: P(bankR[am][0], 0, bankR[am][1]), side: 'right' }, { name: '凸岸', at: P(bankL[am][0] - 12, 0, bankL[am][1]), side: 'left' });
    } else items.push({ name: '河流', at: P(cl[am][0], 0, cl[am][1]), side: 'right' });
    if (plain) items.push({ name: '河漫滩', at: P((Lf + bankL[am][0]) / 2, 0, cl[am][1] + 60), side: 'left' });
    return landFinish(root, items, opts, [x0, y - D * s, x0 + W * s, y]);
  }
  // 正面剖面：左谷坡 → 凹岸（陡）→ 河床 → 凸岸（缓，堆积）→ 谷底 → 右谷坡。河面和谷底一样高
  var prof = [[0, 0], [Lr, 0], [Lf, zf], [ca, zf], [ca + 3, bed], [ca + 12, bed], [cb, zf], [Rf, zf], [Rr, 0], [W, 0]];
  var surfAt = function (u) { for (var k = 1; k < prof.length; k++) if (u <= prof[k][0] + 1e-9) { var a = prof[k - 1], b = prof[k]; return b[0] - a[0] < 1e-9 ? b[1] : landLerp(a[1], b[1], (u - a[0]) / (b[0] - a[0])); } return 0; };
  // 凹岸贴着左谷坡的一段进深（河道离开谷坡脚以前），至少两成
  var jA = 0;
  while (jA < N / 2 && bankL[jA][0] - Lf < 6) jA++;
  var dA = Math.max(D * 0.22, cl[jA][1]);
  var face = function (u0, e0, u1, e1, cls, g, da, db) { landPoly(g || tg, [P(u0, e0, da || 0), P(u1, e1, da || 0), P(u1, e1, db == null ? D : db), P(u0, e0, db == null ? D : db)], cls); };
  if (view === 'block') {
    // 顶面：剖面沿进深平移，从左往右画（右边高的能挡住左边低的）
    var tg = svgEl(root, 'g', {});
    face(0, 0, Lr, 0, 'bd-land-f-top', tg);
    face(Lr, 0, Lf, zf, 'bd-land-f-slope', tg);
    if (bent) face(Lr, 0, Lf, zf, 'bd-land-f-slope', svgEl(root, 'g', { 'data-part': '凹岸' }), 0, dA);   // 凹岸：河道紧贴的那段谷坡
    var hg = svgEl(root, 'g', {});
    hach(hg, Lr, Lf, 0, zf, 20);
    face(Lf, zf, Rf, zf, 'bd-land-f-sand', plain ? svgEl(root, 'g', { 'data-part': '河漫滩' }) : null);
    var clip = 'bd-land-clip-' + (riverValley.n = (riverValley.n || 0) + 1);
    landPoly(svgEl(svgEl(root, 'defs', {}), 'clipPath', { id: clip }), [P(Lf, zf, 0), P(Rf, zf, 0), P(Rf, zf, D), P(Lf, zf, D)]);
    drawRiver(svgEl(svgEl(root, 'g', { 'data-part': '河流' }), 'g', { 'clip-path': 'url(#' + clip + ')' }), zf);
    var tg2 = svgEl(root, 'g', {});
    face(Rf, zf, Rr, 0, 'bd-land-f-slope', tg2);
    hach(tg2, Rr, Rf, 0, zf, 20);
    face(Rr, 0, W, 0, 'bd-land-f-top', tg2);
    [[Lr, 0], [Lf, zf], [Rf, zf], [Rr, 0]].forEach(function (q) { landLine(tg2, [P(q[0], q[1], 0), P(q[0], q[1], D)], 'bd-land-line'); });
    landLine(tg2, [[0, 0], [Lr, 0], [Lf, zf], [Rf, zf], [Rr, 0], [W, 0]].map(function (q) { return P(q[0], q[1], D); }), 'bd-ink');
    landLine(tg2, [P(0, 0, 0), P(0, 0, D)], 'bd-ink');
    // 右侧面：基岩和层理线
    var sg = svgEl(root, 'g', {}), side = [P(W, -H, 0), P(W, 0, 0), P(W, 0, D), P(W, -H, D)];
    landPoly(sg, side, 'bd-land-f-rock');
    landPoly(sg, side, 'bd-land-shade');
    for (var e2 = -H + 20; e2 < -4; e2 += 20) landLine(sg, [P(W, e2, 0), P(W, e2, D)], 'bd-land-rock-line');
    landPoly(sg, side, 'bd-ink');
  }
  // 正面：基岩（层理线），再盖凸岸一侧的泥沙和河水
  var fg = svgEl(root, 'g', {}), rockPoly = prof.map(function (q) { return P(q[0], q[1], 0); }).concat([P(W, -H, 0), P(0, -H, 0)]);
  landPoly(fg, rockPoly, 'bd-land-f-rock');
  var clip2 = 'bd-land-clip-' + (riverValley.n = (riverValley.n || 0) + 1);
  landPoly(svgEl(svgEl(root, 'defs', {}), 'clipPath', { id: clip2 }), rockPoly);
  var lg = svgEl(fg, 'g', { 'clip-path': 'url(#' + clip2 + ')' });
  for (var e3 = -H + 20; e3 < 0; e3 += 20) landLine(lg, [P(0, e3, 0), P(W, e3, 0)], 'bd-land-rock-line');
  var db = zf - dep;
  if (t > 0.05 && Rf - (ca + 12) > 4) {
    var dg = svgEl(root, 'g', plain ? { 'data-part': '河漫滩' } : {});
    landPoly(dg, [P(ca + 12, bed, 0), P(cb, zf, 0), P(Rf, zf, 0), P(Rf, db, 0), P(ca + 12, db, 0)], 'bd-land-f-sand');
    landLine(dg, [P(ca + 12, db, 0), P(Rf, db, 0)], 'bd-land-line');
  }
  var wg2 = svgEl(root, 'g', { 'data-part': '河流' });
  landPoly(wg2, [P(ca, zf, 0), P(ca + 3, bed, 0), P(ca + 12, bed, 0), P(cb, zf, 0)], 'bd-land-f-sea');
  landLine(wg2, [P(ca, zf, 0), P(cb, zf, 0)], 'bd-land-line');
  landPoly(root, rockPoly, 'bd-ink');
  var front = [[Lr, 0], [Lf, zf], [ca + 3, bed]];
  if (bent) {
    // 凹岸：正面上从谷坡顶到河床的陡岸；凸岸：河床到谷底的缓坡
    landLine(svgEl(root, 'g', { 'data-part': '凹岸' }), front.map(function (q) { return P(q[0], q[1], 0); }), 'bd-ink');
    landLine(svgEl(root, 'g', { 'data-part': '凸岸' }), [P(ca + 12, bed, 0), P(cb, zf, 0), P(Math.min(Rf, cb + 24), zf, 0)], 'bd-land-line');
  }
  // 引线点。块体：凹岸在紧贴河道的那段谷坡上；凸岸在正面那个河湾内侧的泥沙上，河漫滩在中间河湾内侧（图左）的泥沙上，
  // 都离正面足够远，引线从顶面上方引出，不压正面；
  // 剖面：三个点都在正面上，引线先竖直上到地面以上再横着引出（水平引出会互相叠在一起、压住泥沙层）
  // 顶面泥沙上的点：从河岸往外按步找，离河道和谷坡脚都留出 10（河湾很弯时，岸外不远可能又是河道）
  var inRiver = function (u, d) {
    var c = false;
    for (var a = 0, b = riverPoly.length - 1; a < riverPoly.length; b = a++) {
      var qa = riverPoly[a], qb = riverPoly[b];
      if ((qa[1] > d) !== (qb[1] > d) && u < (qb[0] - qa[0]) * (d - qa[1]) / (qb[1] - qa[1]) + qa[0]) c = !c;
    }
    return c;
  };
  var onSand = function (j0, j1, side, mid) {
    for (var j = j0; j0 < j1 ? j <= j1 : j >= j1; j += j0 < j1 ? 1 : -1) {
      var bq = side > 0 ? bankR[j] : bankL[j], room = side > 0 ? Rf - bq[0] : bq[0] - Lf;
      for (var off = mid ? Math.max(24, room / 2) : 24; off < room - 12; off += 6) {
        var u = bq[0] + side * off, d = bq[1];
        if (![-18, 0, 18].some(function (o) { return inRiver(u + o, d) || inRiver(u, d + o); })) return P(u, zf, d);
      }
    }
    return null;
  };
  if (view === 'block') {
    var dMin = Math.ceil(-zf / -vy) + 12, jMin = 0;   // 顶面上的点要比正面上沿高，引线才不压正面
    while (jMin < N && cl[jMin][1] < dMin) jMin++;
    if (bent) {
      items.push({ name: '凹岸', at: P(landLerp(Lr, Lf, 0.45), zf * 0.45, dA * 0.8), side: 'left' });
      var pC = onSand(Math.max(jMin, Math.round(N * 0.2)), N / 2, 1) || onSand(jMin, Math.round(N * 0.2), 1);
      if (pC) items.push({ name: '凸岸', at: pC, side: 'right' });
    } else items.push({ name: '河流', at: P(cl[Math.max(jMin, Math.round(N * 0.35))][0], zf, cl[Math.max(jMin, Math.round(N * 0.35))][1]), side: 'right' });
    var pP = plain ? onSand(N / 2, Math.round(N * 0.3), -1, true) : null;
    if (pP) items.push({ name: '河漫滩', at: pP, side: 'left' });
  } else {
    var uA = landLerp(Lr, Lf, 0.75), uC = cb + 8, uP = (cb + 24 + Rf) / 2;
    if (bent) items.push({ name: '凹岸', at: P(uA, landLerp(0, zf, 0.75), 0), via: P(uA, 18, 0), side: 'left' },
      { name: '凸岸', at: P(uC, zf - 3, 0), via: P(uC, plain ? 34 : 18, 0), side: 'right' });
    else items.push({ name: '河流', at: P(ca + 8, zf - 5, 0), via: P(ca + 8, 18, 0), side: 'right' });
    if (plain) items.push({ name: '河漫滩', at: P(uP, zf - dep / 2, 0), via: P(uP, 18, 0), side: 'right' });
  }
  var box = [x0, view === 'block' ? P(0, 0, D)[1] : P(0, 0, 0)[1], view === 'block' ? P(W, 0, D)[0] : x0 + W * s, y];
  return landFinish(root, items, opts, box);
}

// —— altitudeZones：山地垂直带谱 ——

// 自然带名称 → 色带类：按名称里的关键字取，页面可以在 zone 里写 cls 指定
var LAND_ZONE_KEYS = [['雪', 'snow'], ['冰', 'snow'], ['荒漠', 'desert'], ['苔原', 'tundra'], ['草原', 'steppe'], ['草甸', 'meadow'], ['灌', 'shrub'],
  ['混交', 'mixed'], ['针叶', 'conifer'], ['落叶', 'deci'], ['阔叶', 'broad'], ['雨林', 'broad'], ['季雨林', 'broad']];
function landZoneCls(z) {
  if (z.cls) return z.cls;
  for (var i = 0; i < LAND_ZONE_KEYS.length; i++) if (String(z.name).indexOf(LAND_ZONE_KEYS[i][0]) >= 0) return 'z-' + LAND_ZONE_KEYS[i][1];
  return 'z-other';
}
function landAltText(v) { var r = Math.round(v * 100) / 100, sgn = r < 0 ? '-' : '', p = String(Math.abs(r)).split('.'); return sgn + p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + (p[1] ? '.' + p[1] : ''); }

// 默认：人教版选择性必修 1 图 5.12 喜马拉雅山脉南北坡，分界高度照原图（混交林与针叶林的分界原图没写数，量得约 3 000 m）
var LAND_HIMALAYA = [
  { name: '北坡', base: 4300, zones: [{ name: '高山草甸草原', to: 4800 }, { name: '高寒荒漠', to: 6000 }, { name: '积雪冰川' }] },
  { name: '南坡', base: 1000, zones: [{ name: '常绿阔叶林', to: 2500 }, { name: '高山针叶阔叶混交林', to: 3000 }, { name: '高山针叶林', to: 3900 },
    { name: '高山灌木林', to: 4500 }, { name: '高山草甸', to: 4800 }, { name: '高寒荒漠', to: 5500 }, { name: '积雪冰川' }] }
];

// 山地垂直带谱：人教版选择性必修 1 图 5.12（喜马拉雅山脉的垂直地域分异）。山体剖面，左边一坡、右边一坡，自然带沿坡面画成色带，分界处写海拔。
// (x, y) 是海拔 0 m 处、山峰正下方的点，坐标轴在左边（不从 0 起时 y 以上是空的：图从最低的山麓往上画）。scale 1、默认数据时约 1050 宽、750 高，加两侧名称约 1700 宽。
// opts = { unit（每米多少像素，默认 0.09）, peak（{ name, height }，默认 { name: '珠穆朗玛峰', height: 8848.86 }；name 为空时只写海拔）,
//          slopes（两坡，左先右后：[{ name, base（山麓海拔，限在 0 到峰高的 85%）, zones: [{ name, from, to, cls }] }]；zones 从下往上，from 省略时接上一带，to 省略时到山顶，最下一带 from 默认 base；
//                  默认是图 5.12：北坡在左、山麓 4 300 m，南坡在右、山麓 1 000 m）, axis（默认 true：左边的海拔轴，单位 m）, 以及共用 opts }。
// 两坡山麓相差超过相对高度的两成时，高的一侧山麓外接一段平的高原面（图 5.12 的北坡），山下的地面带先平、到低的一坡下面再折下去。
// 结构：每个自然带一个 data-part（两坡都有的「高寒荒漠」「积雪冰川」两段登记在同一个名称下），以及两坡的「北坡」「南坡」（坡名写在各坡外侧上方的空白处）。
// labels 为 true 时左坡的自然带名称在左侧、右坡的在右侧，按教材写在坡外。另返回 Y(海拔) → 画布 y，peak（山顶点）。
function altitudeZones(parent, x, y, opts) {
  opts = opts || {};
  var s = opts.scale || 1, unit = (opts.unit || 0.09) * s, T = 46 * s;
  var pk = opts.peak || { name: '珠穆朗玛峰', height: 8848.86 }, top = +pk.height || 8848.86;
  var slopes = (Array.isArray(opts.slopes) && opts.slopes.length === 2 ? opts.slopes : LAND_HIMALAYA).map(function (sl) {
    var base = landClamp(+sl.base || 0, 0, top * 0.85), prev = base;
    var zones = (sl.zones || []).map(function (z) {
      var from = z.from == null ? prev : +z.from, to = z.to == null ? top : +z.to;
      prev = to;
      return { name: z.name, cls: landZoneCls(z), from: Math.max(base, from), to: Math.min(top, to) };
    }).filter(function (z) { return z.to > z.from; });
    return { name: sl.name, base: base, zones: zones };
  });
  var Y = function (h) { return y - h * unit; };
  var root = svgEl(parent, 'g', {}, 'bd-landform');
  artDefs(root);
  // 坡面：从山麓到坡顶 h = base + (A − base)·u^k，水平伸展是落差的 0.6 倍再加 115；左坡下部缓、上部陡（k 1.3），右坡接近直线（k 1.1）。
  // 山顶磨圆：两坡最上面 6% 换成一段二次曲线。坡顶 A 取得比峰高略高，使磨圆后曲线的最高点正好在峰顶海拔
  var cut = 57, round = [], side = [], A = top;
  var build = function (A) {
    side = slopes.map(function (sl, i) {
      var ext = 0.6 * (top - sl.base) * unit + 115 * s, k = i ? 1.1 : 1.3, dir = i ? 1 : -1, pts = [];
      for (var j = 0; j <= 60; j++) { var u = j / 60; pts.push([x + dir * ext * (1 - u), Y(sl.base + (A - sl.base) * Math.pow(u, k))]); }
      return { pts: pts, ext: ext, dir: dir };
    });
    round = [];
    for (var r = 0; r <= 16; r++) round.push(landQ(side[0].pts[cut], [x, Y(A)], side[1].pts[cut], r / 16));
    return Math.min.apply(null, round.map(function (q) { return q[1]; }));
  };
  for (var it = 0; it < 8; it++) A += (build(A) - Y(top)) / unit;
  build(A);
  var apex = round.reduce(function (a, q) { return q[1] < a[1] ? q : a; }, round[0]);
  // 坡面折线：左山麓 → 山顶 → 右山麓
  var surf = side[0].pts.slice(0, cut).concat(round, side[1].pts.slice(0, cut).reverse());
  var footL = side[0].pts[0], footR = side[1].pts[0];
  var hi = slopes[0].base >= slopes[1].base ? 0 : 1, diff = Math.abs(slopes[0].base - slopes[1].base);
  var plateau = diff > 0.2 * (top - Math.min(slopes[0].base, slopes[1].base)), Lp = 150 * s;
  var outL = plateau && hi === 0 ? [[footL[0] - Lp, footL[1]]] : [], outR = plateau && hi === 1 ? [[footR[0] + Lp, footR[1]]] : [];
  var line = outL.concat(surf, outR);   // 整条地表线，从左到右
  var surfY = function (gx) { for (var q = 1; q < line.length; q++) if (line[q][0] >= gx) return landLerp(line[q - 1][1], line[q][1], (gx - line[q - 1][0]) / ((line[q][0] - line[q - 1][0]) || 1)); return line[line.length - 1][1]; };
  // 山下的地面：从高的一侧（高原面的外端，或山麓）先平着往里，到低的一坡下面折下去，落到低的山麓（图 5.12）
  var dLo = hi ? -1 : 1, fHi = hi ? (outR[0] || footR) : (outL[0] || footL), fLo = hi ? footL : footR, extLo = side[1 - hi].ext;
  var hiB = slopes[hi].base, loB = slopes[1 - hi].base, gap0 = plateau ? 22 * s : 0;
  var g0 = [fHi[0], fHi[1] + gap0], ground = [];
  if (plateau) {
    var kx = x + dLo * 0.34 * extLo, kn = [kx, Y(hiB - 0.3 * diff)];
    var a1 = [landLerp(g0[0], kn[0], 0.75), landLerp(g0[1], kn[1], 0.75)], a2 = [landLerp(kn[0], fLo[0], 0.25), landLerp(kn[1], fLo[1], 0.25)];
    for (var g1 = 0; g1 <= 16; g1++) ground.push([landLerp(g0[0], a1[0], g1 / 16), landLerp(g0[1], a1[1], g1 / 16)]);
    for (var g2 = 1; g2 <= 10; g2++) ground.push(landQ(a1, kn, a2, g2 / 10));
    for (var g3 = 1; g3 <= 16; g3++) ground.push([landLerp(a2[0], fLo[0], g3 / 16), landLerp(a2[1], fLo[1], g3 / 16)]);
  } else {
    var ctrl = [x + dLo * 0.1 * extLo, Y(hiB - 0.12 * diff) + 30 * s];
    for (var g4 = 0; g4 <= 24; g4++) ground.push(landQ(g0, ctrl, fLo, g4 / 24));
  }
  // 地面带始终在坡面以下：离低的山麓越远，至少留出 10 的山体
  ground = ground.map(function (q) {
    var room = Math.min(1, Math.abs(q[0] - fLo[0]) / (60 * s), gap0 ? 1 : Math.abs(q[0] - g0[0]) / (60 * s)) * 10 * s;
    return [q[0], Math.max(q[1], surfY(q[0]) + room)];
  });
  if (!hi) ground.reverse();   // 从右往左
  var body = line.concat(ground);
  var gs = ground.slice().sort(function (a, b) { return a[0] - b[0]; });
  var groundY = function (gx) { for (var q = 1; q < gs.length; q++) if (gs[q][0] >= gx) return landLerp(gs[q - 1][1], gs[q][1], (gx - gs[q - 1][0]) / ((gs[q][0] - gs[q - 1][0]) || 1)); return gs[gs.length - 1][1]; };
  landPoly(root, body, 'bd-land-f-body');
  // 每坡的坡面从山麓到山顶（按海拔从低到高），和往山体里平移 T 的内沿
  var slopeLine = [side[0].pts.slice(0, cut).concat(round.slice(0, round.indexOf(apex) + 1)), side[1].pts.slice(0, cut).concat(round.slice(round.indexOf(apex)).reverse())];
  var inner = slopeLine.map(function (L, i) {
    var dir = side[i].dir;
    return L.map(function (p, j) {
      var a = L[Math.max(0, j - 1)], b = L[Math.min(L.length - 1, j + 1)], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1;
      var nx = -dir * dy / len, ny = dir * dx / len;   // 朝山体里
      if (ny < 0) { nx = -nx; ny = -ny; }
      var q = [p[0] + nx * T, p[1] + ny * T];
      return [dir < 0 ? Math.min(q[0], x) : Math.max(q[0], x), q[1]];
    });
  });
  var xAtY = function (L, yy) {   // 按 y 从下往上找 L 上的 x（L 从低到高）
    if (yy >= L[0][1]) return L[0][0];
    for (var q = 1; q < L.length; q++) if (L[q][1] <= yy) return landLerp(L[q - 1][0], L[q][0], (yy - L[q - 1][1]) / ((L[q][1] - L[q - 1][1]) || -1));
    return L[L.length - 1][0];
  };
  var xs = function (i, h) { return xAtY(slopeLine[i], Y(h)); }, xi = function (i, h) { return xAtY(inner[i], Y(h)); };
  // 色带：每带一个闭合多边形，外沿是坡面，内沿离坡面 T，上下是分界海拔的横线（高亮时按这四边描）
  var items = [], numT = [], bLines = [], placed = [];
  var midH = function (sl, zi) { var z = sl.zones[zi]; return zi === sl.zones.length - 1 ? Math.min((z.from + z.to) / 2, z.from + 600) : (z.from + z.to) / 2; };
  var leadY = slopes.map(function (sl) { return sl.zones.map(function (z, zi) { return Y(midH(sl, zi)); }); });
  slopes.forEach(function (sl, i) {
    var dir = side[i].dir;
    sl.zones.forEach(function (z, zi) {
      var g = svgEl(root, 'g', { 'data-part': z.name }), out = [], inn = [];
      for (var q = 0; q <= 24; q++) { var h = landLerp(z.from, z.to, q / 24), xq = xi(i, h); out.push([xs(i, h), Y(h)]); inn.push([xq, Math.min(Y(h), groundY(xq))]); }
      landPoly(g, out.concat(inn.reverse()), 'bd-land-f-' + z.cls);
      // 引线点：带的中间高度（最上一带取下沿往上 600 m），坡面内侧 14
      var hm = midH(sl, zi);
      items.push({ name: z.name, at: [landR(xs(i, hm) - dir * 14 * s), landR(Y(hm))], side: i ? 'right' : 'left' });
      if (!zi) return;
      // 分界：坡外一小段短线接一条横线到色带内沿；海拔写在色带内沿里面，放不下（压到另一坡、或和别的数字重叠）就写到坡外
      var yb = Y(z.from), xo = xs(i, z.from), xn = xi(i, z.from);
      bLines.push([[xo - dir * 10 * s, yb], [xn, yb]]);
      // 依次试：内沿里、横线正中；内沿里、横线上方；坡外、横线正中。要求不压另一坡的色带、下面有山体、不和别的数字或这一侧的引线重叠
      var str = landAltText(z.from), w = 13.5 * str.length;
      var ok = function (tx, base, inside) {
        var b = inside === (dir < 0) ? [tx, tx + w] : [tx - w, tx], top = base - 20, bot = base + 4;
        if (inside && (dir < 0 ? b[1] > xi(1, z.from) - 6 : b[0] < xi(0, z.from) + 6)) return null;
        if (inside && (groundY(b[0]) < bot + 4 || groundY(b[1]) < bot + 4)) return null;
        if (placed.some(function (q) { return q[2] < bot + 4 && top < q[3] + 4 && q[0] < b[1] + 6 && b[0] < q[1] + 6; })) return null;
        if (!inside && leadY[i].some(function (q) { return q > top - 4 && q < bot + 4; })) return null;
        return [b[0], b[1], top, bot];
      };
      var xOut = xs(i, Math.max(sl.base, z.from - 16 / unit)) - dir * 14 * s;   // 坡外：按数字底边那一高度的坡面再往外让，斜坡不压字
      var tries = [[xn - dir * 8, yb + 8, true], [xn - dir * 8, yb - 6, true], [xOut, yb + 8, false]], pick = null;
      for (var tk = 0; tk < tries.length && !pick; tk++) { var bx = ok(tries[tk][0], tries[tk][1], tries[tk][2]); if (bx) pick = [tries[tk], bx]; }
      if (!pick) pick = [tries[2], [0, 0, yb - 12, yb + 12]];
      placed.push(pick[1]);
      numT.push({ x: landR(pick[0][0]), y: landR(pick[0][1]), 'text-anchor': pick[0][2] === (dir < 0) ? 'start' : 'end', s: str });
    });
  });
  // 山下的地面：一条土色带，按图 5.12
  var gd = 16 * s;
  landPoly(root, ground.concat(ground.slice().reverse().map(function (q) { return [q[0], q[1] + gd]; })), 'bd-land-soil');
  if (gap0) landLine(root, hi ? [line[line.length - 1], ground[0]] : [line[0], ground[ground.length - 1]], 'bd-ink');
  landLine(root, line, 'bd-ink');
  var nl = svgEl(root, 'g', {});
  bLines.forEach(function (l) { landLine(nl, l, 'bd-land-line'); });
  numT.forEach(function (n) { svgEl(nl, 'text', { x: n.x, y: n.y, 'text-anchor': n['text-anchor'] }, 'bd-label bd-land-alt', n.s); });
  // 坡名：写在各坡外侧上方的空白处（图 5.12），避开这一侧名称的引线、坡外的分界海拔和山顶的字
  slopes.forEach(function (sl, i) {
    if (!sl.name) return;
    var dir = side[i].dir, ys = items.filter(function (it) { return it.side === (i ? 'right' : 'left'); }).map(function (it) { return it.at[1]; });
    var h0 = top - 0.22 * (top - sl.base), best = null;
    for (var k = 0; k < 40 && best == null; k++) {
      [h0 + k * 60, h0 - k * 60].some(function (h) {
        var yy = Y(h);
        if (h <= sl.base + 300 || yy < Y(top) + 30 * s) return false;
        var nx = xs(i, h) + dir * 30 * s, nb = dir < 0 ? [nx - 72, nx] : [nx, nx + 72];
        var free = placed.every(function (q) { return q[3] < yy - 30 || q[2] > yy + 8 || q[1] < nb[0] - 6 || q[0] > nb[1] + 6; });
        if (free && ys.every(function (q) { return Math.abs(q - yy) > 34; })) { best = h; return true; }
        return false;
      });
    }
    if (best == null) best = h0;
    var tx = xs(i, best) + dir * 30 * s;
    svgEl(svgEl(root, 'g', { 'data-part': sl.name }), 'text', { x: landR(tx), y: landR(Y(best) + 11), 'text-anchor': dir < 0 ? 'end' : 'start' }, 'bd-label', sl.name);
  });
  // 山顶：名称和海拔
  svgEl(svgEl(root, 'g', {}), 'text', { x: landR(apex[0]), y: landR(apex[1] - 22), 'text-anchor': 'middle' }, 'bd-label bd-land-note', (pk.name ? pk.name + ' ' : '') + landAltText(top));
  var x0 = line[0][0], x1 = line[line.length - 1][0];
  var box = [x0, Y(top) - 60, x1, Math.max(line[0][1], line[line.length - 1][1], fLo[1]) + gd];
  // 海拔轴：在左侧名称外面，每 1 000 m 一格
  if (opts.axis !== false) {
    var lw = 0;
    slopes[0].zones.forEach(function (z) { lw = Math.max(lw, 32 * String(z.name).length); });
    var axX = box[0] - (opts.labels ? 16 + 64 + lw + 56 : 40), ag = svgEl(root, 'g', {});
    var h0a = Math.floor(Math.min(slopes[0].base, slopes[1].base) / 1000) * 1000, h1 = Math.ceil(top / 1000) * 1000;
    landLine(ag, [[axX, Y(h0a)], [axX, Y(h1)]], 'bd-land-line');
    for (var h = h0a; h <= h1; h += 1000) {
      landLine(ag, [[axX, Y(h)], [axX + 12, Y(h)]], 'bd-land-line');
      svgEl(ag, 'text', { x: landR(axX - 10), y: landR(Y(h) + 9), 'text-anchor': 'end' }, 'bd-label bd-tick', landAltText(h));
    }
    svgEl(ag, 'text', { x: landR(axX - 96), y: landR((Y(h0a) + Y(h1)) / 2), 'text-anchor': 'middle', transform: 'rotate(-90 ' + landR(axX - 96) + ' ' + landR((Y(h0a) + Y(h1)) / 2) + ')' }, 'bd-label bd-tick', '海拔/m');
  }
  var ret = landFinish(root, items, opts, box);
  ret.Y = Y;
  ret.peak = [landR(apex[0]), landR(apex[1])];
  return ret;
}
