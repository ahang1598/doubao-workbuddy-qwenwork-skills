// @requires instruments/math.js
/* 器材 · 数学：平面几何与概率图形。rotateFigure（图形绕点旋转、中心对称），circleAngles（圆心角、圆周角、圆内接四边形），
 * lineCircle（点、直线和圆的位置关系），triangleCircles（三角形的外接圆、内切圆），regularPolygon（正多边形和圆），sector（扇形），
 * coneNet（圆锥侧面展开），spinner（转盘），probabilityTree（树状图）。
 * 依赖 components.js 的 svgEl、textWidth，math.js 的 fitBox、axes、svgMath、boxArea、boxHit。第一行 @requires 让 inline.py 先拼上 math.js。
 * 画法照人教版九年级上册：圆和量线（半径、距离）用墨线，已知图形 subject，像和第二组线 compare，所求、拖动的对象 observe，
 * 作图辅助线灰色。先画填色，再画辅助线，最后画图形的边，边盖住和它重合的辅助线。
 * 点名斜体，撇号、度数正体。名称不带白边：geoPlace 按字的墨迹框找一处离所有线条 6 以上、不压别的名称的位置。
 * 角度一律是度，0 指向右，逆时针为正。页面拖动点用 handle + onCircle / snap，位置取返回的锚点。 */

var GEO_RAD = Math.PI / 180;
// 圆心 c、半径 r、方向 deg 的点（viewBox 坐标，y 向下）
function geoAt(c, r, deg) { return [c[0] + r * Math.cos(deg * GEO_RAD), c[1] - r * Math.sin(deg * GEO_RAD)]; }
// 从 c 指向 p 的方向（度）
function geoDir(c, p) { return Math.atan2(c[1] - p[1], p[0] - c[0]) / GEO_RAD; }
function geoMod(a) { return ((a % 360) + 360) % 360; }
function geoDiff(a, b) { return Math.abs(geoMod(a - b + 180) - 180); }
function geoLen(a, b) { return Math.hypot(b[0] - a[0], b[1] - a[1]); }
function geoMix(a, b, s) { return [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s]; }
function geoPath(pts, close) { return 'M' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join('L') + (close ? 'Z' : ''); }
function geoLine(g, a, b, cls) { return svgEl(g, 'line', { x1: a[0].toFixed(1), y1: a[1].toFixed(1), x2: b[0].toFixed(1), y2: b[1].toFixed(1) }, cls); }
function geoDot(g, p, cls, r) { return svgEl(g, 'circle', { cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: r || 7 }, cls || 'nm-dot'); }
function geoUnit(a, b) { var L = geoLen(a, b) || 1; return [(b[0] - a[0]) / L, (b[1] - a[1]) / L]; }
function geoCenter(pts) { var s = [0, 0]; pts.forEach(function (p) { s[0] += p[0] / pts.length; s[1] += p[1] / pts.length; }); return s; }
// 模型范围：点集外扩 m
function geoBounds(pts, m) {
  var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
  return [Math.min.apply(null, xs) - m, Math.min.apply(null, ys) - m, Math.max.apply(null, xs) + m, Math.max.apply(null, ys) + m];
}
var GEO_NAMES = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');

/* ---------- 名称的避让 ---------- */
// 避让空间：curves 是已画线条的折线（取样点），boxes 是已放的名称和圆点的框，area 是图框（名称不出框）
function geoSpace(area) { return { boxes: [], curves: [], area: area }; }
function geoSeg(S, a, b) {
  var n = Math.max(2, Math.ceil(geoLen(a, b) / 10)), pts = [];
  for (var i = 0; i <= n; i++) pts.push(geoMix(a, b, i / n));
  S.curves.push(pts);
  return pts;
}
function geoRing(S, c, r, d0, sweep) {
  var n = Math.max(4, Math.ceil(Math.abs(sweep) * GEO_RAD * r / 10)), pts = [];
  for (var i = 0; i <= n; i++) pts.push(geoAt(c, r, d0 + sweep * i / n));
  S.curves.push(pts);
  return pts;
}
function geoReserve(S, p, h) { S.boxes.push([p[0] - h, p[1] - h, p[0] + h, p[1] + h]); }
function geoPtBox(p, b) { return Math.hypot(Math.max(b[0] - p[0], 0, p[0] - b[2]), Math.max(b[1] - p[1], 0, p[1] - b[3])); }
function geoPtSeg(p, a, c) {
  var vx = c[0] - a[0], vy = c[1] - a[1], L = vx * vx + vy * vy, s = L ? Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L)) : 0;
  return Math.hypot(p[0] - a[0] - vx * s, p[1] - a[1] - vy * s);
}
function geoSegClip(a, c, b) {   // 线段 a–c 和框 b 相交（Liang–Barsky）
  var t0 = 0, t1 = 1, dx = c[0] - a[0], dy = c[1] - a[1], P = [-dx, dx, -dy, dy], Q = [a[0] - b[0], b[2] - a[0], a[1] - b[1], b[3] - a[1]];
  for (var i = 0; i < 4; i++) {
    if (P[i] === 0) { if (Q[i] < 0) return false; continue; }
    var r = Q[i] / P[i];
    if (P[i] < 0) { if (r > t1) return false; if (r > t0) t0 = r; } else { if (r < t0) return false; if (r < t1) t1 = r; }
  }
  return true;
}
function geoCross(a, b, c, d) {   // 线段 a–b 和 c–d 相交
  function o(p, q, r) { return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); }
  return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
}
// 线段 a–b 去掉离多边形的边不到 tol 的部分，返回剩下的各段
function geoOutside(a, b, polys, tol) {
  var n = Math.max(2, Math.ceil(geoLen(a, b) / 2)), runs = [], cur = null;
  for (var i = 0; i <= n; i++) {
    var p = geoMix(a, b, i / n), near = polys.some(function (F) { return F.some(function (q, j) { return geoPtSeg(p, q, F[(j + 1) % F.length]) < tol; }); });
    if (near) { cur = null; continue; }
    if (!cur) { cur = [p, p]; runs.push(cur); } else cur[1] = p;
  }
  return runs.filter(function (r) { return geoLen(r[0], r[1]) > 4; });
}
// 框 b 到折线 pts 的距离（离得远时只给下界）
function geoBoxDist(b, pts) {
  if (!pts._bb) pts._bb = geoBounds(pts, 0);
  var bb = pts._bb, far = Math.max(bb[0] - b[2], b[0] - bb[2], bb[1] - b[3], b[1] - bb[3]);
  if (far > 40) return far;
  if (pts.length === 1) return geoPtBox(pts[0], b);
  var d = Infinity, cs = [[b[0], b[1]], [b[2], b[1]], [b[0], b[3]], [b[2], b[3]]];
  for (var i = 0; i + 1 < pts.length; i++) {
    var a = pts[i], c = pts[i + 1];
    if (geoSegClip(a, c, b)) return 0;
    d = Math.min(d, geoPtBox(a, b), geoPtBox(c, b));
    for (var k = 0; k < 4; k++) d = Math.min(d, geoPtSeg(cs[k], a, c));
  }
  return d;
}
function geoInside(p, poly) {
  var inside = false;
  for (var i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    var a = poly[i], b = poly[j];
    if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) inside = !inside;
  }
  return inside;
}
// 放一个名称。cands：候选 [{ p, dir, gap, cost, from }]，名称的墨迹框从点 p 沿 dir（度）离开 gap；取代价最小的一处。
// 压线（离线条不到 clear，默认 6）、压别的名称、出图框各加 1000；o.avoid（多边形数组）是尽量不进的区域，o.near（点数组）是尽量离远的点。
// 候选带 from 时，从 from 画一条引线到名称。返回 { el, box }。
function geoPlace(g, S, cands, text, o) {
  o = o || {};
  var grp = svgEl(g, 'g', {}), s = String(text), t = svgMath(grp, 0, 0, s, 'bd-label nm-flat');
  var w = textWidth(t, s.length * 18), cjk = /[一-鿿]/.test(s), top = cjk ? 28 : 25, bot = cjk ? 4 : 2;
  var W = w + 4, H = top + bot, hw = W / 2, hh = H / 2, clear = o.clear == null ? 6 : o.clear, best = null;
  var area = S.area ? [S.area.x, S.area.y, S.area.x + S.area.w, S.area.y + S.area.h] : null;
  cands.forEach(function (c) {
    var ux = Math.cos(c.dir * GEO_RAD), uy = -Math.sin(c.dir * GEO_RAD), k = c.gap + hw * Math.abs(ux) + hh * Math.abs(uy);
    var m = [c.p[0] + ux * k, c.p[1] + uy * k], b = [m[0] - hw, m[1] - hh, m[0] + hw, m[1] + hh], sc = c.cost || 0;
    if (best && sc >= best.sc) return;
    for (var i = 0; i < S.curves.length && (!best || sc < best.sc); i++) { var d = geoBoxDist(b, S.curves[i]); if (d < clear) sc += 1000 + (clear - d) * 100; }
    S.boxes.forEach(function (q) { var a = boxArea(b, [q[0] - 6, q[1] - 6, q[2] + 6, q[3] + 6]); if (a > 0) sc += 1000 + a; });
    if (area) { var out = W * H - boxArea(b, area); if (out > 0.5) sc += 1000 + out; }
    (o.avoid || []).forEach(function (poly) {
      [0, 0.5, 1].forEach(function (fx) { [0, 0.5, 1].forEach(function (fy) { if (geoInside([b[0] + W * fx, b[1] + H * fy], poly)) sc += 12; }); });
    });
    (o.near || []).forEach(function (q) { var d = geoPtBox(q, b); if (d < 48) sc += (48 - d) * 4; });
    (o.avoid || []).forEach(function (F) {   // 名称和它的点隔着图形的边
      F.forEach(function (q, j) { var q2 = F[(j + 1) % F.length]; if (geoLen(q, c.p) > 1 && geoLen(q2, c.p) > 1 && geoCross(c.p, m, q, q2)) sc += 80; });
    });
    if (c.from) {   // 引线穿过别的线加 30，贴着别的线走加 150
      var lq = [Math.max(b[0], Math.min(b[2], c.from[0])), Math.max(b[1], Math.min(b[3], c.from[1]))], l0 = geoMix(c.from, lq, Math.min(0.5, 8 / (geoLen(c.from, lq) || 1)));
      S.curves.forEach(function (pts) {
        var hit = 0;
        for (var i = 0; i + 1 < pts.length; i++) {
          if (geoCross(l0, lq, pts[i], pts[i + 1])) hit = Math.max(hit, 30);
          else if (Math.min(geoPtSeg(pts[i], l0, lq), geoPtSeg(l0, pts[i], pts[i + 1]), geoPtSeg(lq, pts[i], pts[i + 1])) < 4) hit = 150;
        }
        sc += hit;
      });
    }
    if (!best || sc < best.sc) best = { sc: sc, b: b, c: c };
  });
  var b = best.b;
  t.setAttribute('x', (b[0] + 2).toFixed(1));
  t.setAttribute('y', (b[3] - bot).toFixed(1));
  if (best.c.from) {   // 引线：从角的弧上到名称框边，名称端留 4
    var f = best.c.from, q = [Math.max(b[0] - 4, Math.min(b[2] + 4, f[0])), Math.max(b[1] - 4, Math.min(b[3] + 4, f[1]))];
    geoLine(grp, f, q, 'bd-callout-line');
  }
  S.boxes.push(b);
  return { el: grp, box: b };
}
// 名称放在点 p 旁，方位越接近 toward（度）越好。o.spread 限定方位离 toward 最多几度；其余同 geoPlace
function geoName(g, S, p, text, toward, gap, o) {
  o = o || {};
  gap = gap == null ? 10 : gap;
  var spread = o.spread == null ? 180 : o.spread, cands = [];
  for (var k = -12; k < 12; k++) {
    var a = toward + k * 15, dv = Math.abs(k * 15);
    if (dv > spread) continue;
    [0, 6, 14, 26, 42, 60].forEach(function (e) { cands.push({ p: p, dir: a, gap: gap + e, cost: dv / 180 * 40 + e * 0.8 }); });
  }
  return geoPlace(g, S, cands, text, o);
}
// 线段 a–b 的名称：沿线段取几处，放在 toward 一侧
function geoAlong(g, S, a, b, text, toward, o) {
  var cands = [];
  [0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8].forEach(function (f, i) {
    var p = geoMix(a, b, f);
    for (var k = -6; k <= 6; k++) [6, 12, 20, 32].forEach(function (e) { cands.push({ p: p, dir: toward + k * 15, gap: e, cost: i * 3 + Math.abs(k) * 4 + e * 0.8 }); });
  });
  return geoPlace(g, S, cands, text, o);
}
// 角的度数或名称：顶点 o，角从方向 d0 转 sweep，弧半径 r。先在角里紧挨弧外找（离弧不超过 30）；放不下时沿角里的一个方向放远，用引线连到弧上。
// opt.beside：角里放不下时，也可以放在弧的起点或终点外侧，紧挨着弧（旋转角这样画，不会读成别的角）
function geoAngleName(g, S, o, r, d0, sweep, text, opt) {
  var cands = [], sg = sweep > 0 ? 1 : -1;
  if (opt && opt.beside) [[d0, -1], [d0 + sweep, 1]].forEach(function (q) {
    for (var k = 10; k <= 50; k += 10) [-10, 0, 10].forEach(function (e) { cands.push({ p: o, dir: q[0] + q[1] * sg * k, gap: r + e, cost: 80 + k * 0.5 + Math.abs(e) }); });
  });
  [0, 0.12, -0.12, 0.24, -0.24, 0.36, -0.36].forEach(function (f) {
    var dir = d0 + sweep * (0.5 + f), from = geoAt(o, r, dir);
    for (var e = 4; e <= 30; e += 4) cands.push({ p: o, dir: dir, gap: r + e, cost: Math.abs(f) * 40 + e * 0.5 });
    for (var e2 = 40; e2 <= 260; e2 += 15) cands.push({ p: o, dir: dir, gap: r + e2, cost: 150 + Math.abs(f) * 40 + e2 * 0.4, from: from });
  });
  return geoPlace(g, S, cands, text, opt);
}
// 角的弧线：顶点 o，从方向 d0 转 sweep 度（正数逆时针），半径 r。arrow 为真时在终点画箭头。返回弧的中点方向（度）
function geoArc(g, o, d0, sweep, r, cls, arrow) {
  var mid = d0 + sweep / 2;
  if (Math.abs(sweep) < 0.5) return mid;
  var parts = Math.abs(sweep) > 359.5 ? 2 : 1, d = 'M' + geoAt(o, r, d0).map(function (v) { return v.toFixed(1); }).join(',');
  for (var i = 1; i <= parts; i++) {
    var e = geoAt(o, r, d0 + sweep * i / parts);
    d += 'A' + r + ',' + r + ' 0 ' + (Math.abs(sweep / parts) > 180 ? 1 : 0) + ' ' + (sweep > 0 ? 0 : 1) + ' ' + e[0].toFixed(1) + ',' + e[1].toFixed(1);
  }
  svgEl(g, 'path', { d: d }, cls);
  if (arrow) {   // 箭头沿终点切线，长 18
    var tip = geoAt(o, r, d0 + sweep), s = sweep > 0 ? 1 : -1, ta = d0 + sweep + 90 * s;
    var back = geoAt(tip, 18, ta + 180), l = geoAt(back, 8, ta + 90), q = geoAt(back, 8, ta - 90);
    svgEl(g, 'path', { d: geoPath([tip, l, q], true) }, cls.replace(/bd-main|bd-aux|bd-ink/, '').replace('bd-', 'bd-dot-').trim());
  }
  return mid;
}
// 直角符号：顶点 p，两边方向 u、v（单位向量），边长 s
function geoRight(g, p, u, v, s, cls, S) {
  var pts = [[p[0] + u[0] * s, p[1] + u[1] * s], [p[0] + (u[0] + v[0]) * s, p[1] + (u[1] + v[1]) * s], [p[0] + v[0] * s, p[1] + v[1] * s]];
  svgEl(g, 'path', { d: geoPath(pts) }, cls || 'bd-ink bd-thin');
  if (S) S.curves.push(pts);
}
// 等长记号：线段 a–b 上 k 道短竖线，位置取离 others（折线）最远的一处，靠近中点优先；空间小时短线缩短
function geoTicks(g, a, b, k, cls, others) {
  var t = geoUnit(a, b), n = [-t[1], t[0]], best = null;
  [0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74].forEach(function (f, j) {
    [12, 9, 6].forEach(function (h, hi) {
      var m = geoMix(a, b, f), segs = [];
      for (var i = 0; i < k; i++) {
        var o = (i - (k - 1) / 2) * 9, c = [m[0] + t[0] * o, m[1] + t[1] * o];
        segs.push([[c[0] + n[0] * h, c[1] + n[1] * h], [c[0] - n[0] * h, c[1] - n[1] * h]]);
      }
      var d = 99;
      segs.forEach(function (s) {
        (others || []).forEach(function (pts) {
          for (var q = 0; q + 1 < pts.length; q++) {
            var u = pts[q], w = pts[q + 1];
            d = Math.min(d, geoCross(s[0], s[1], u, w) ? 0 : Math.min(geoPtSeg(s[0], u, w), geoPtSeg(s[1], u, w), geoPtSeg(u, s[0], s[1]), geoPtSeg(w, s[0], s[1])));
          }
        });
      });
      var sc = Math.min(d, 6) * 10 - j * 2 - hi * 15;
      if (!best || sc > best.sc) best = { sc: sc, segs: segs };
    });
  });
  best.segs.forEach(function (s) { geoLine(g, s[0], s[1], cls); });
}
// 名称里的下标数字（₁₂）换成小一号、下移的数字
function geoSub(el) {
  [].forEach.call(el.querySelectorAll('tspan'), function (t) {
    var m = /[₀-₉]/.exec(t.textContent);
    if (!m) return;
    t.textContent = String(t.textContent.charCodeAt(0) - 0x2080);
    t.setAttribute('dy', 8);
    t.style.fontSize = 'var(--size-l4)';
  });
}

/* ---------- 旋转与中心对称 ---------- */
// 图形绕点旋转（图23.1-3、图23.2-7、图23.2-13）：(x, y) 是图框左上角，图框 opts.w × opts.h（默认 800 × 640），模型坐标 y 向上，用 fitBox 放进图框。
// opts：points（原图形顶点，模型坐标），center（旋转中心，默认 [0, 0]），angle（旋转角，逆时针为正，默认 −100；180 是中心对称），
// t（0…1，旋转进程，默认 1），names（默认 A、B、C…），links（默认 true，画各对应点与中心的虚线），range（模型范围，默认含整个旋转过程），
// axes（true 或 axes 的 opts：画直角坐标系，看 P(x, y) → P′(−x, −y)），highlight（顶点名，默认第一个：它的连线和旋转角用焦点色），labels（默认 true）。
// 原图形 subject，像 compare；连线在图形的边下面。旋转角的弧两端离开连线几像素。坐标系里压住图形、连线、弧的刻度数字不标。
// 返回 { L, center, angle（已转过的角）, image（像的模型坐标）, at: { A, A′, … }（viewBox 坐标） }。
function rotateFigure(parent, x, y, opts) {
  opts = opts || {};
  var pts = opts.points || [[-1.2, 3], [1.4, 2.4], [0, 1.4]], c = opts.center || [0, 0], n = pts.length;
  var full = opts.angle == null ? -100 : opts.angle, t = opts.t == null ? 1 : Math.max(0, Math.min(1, opts.t)), th = full * t;
  var names = opts.names || GEO_NAMES.slice(0, n), hi = names.indexOf(opts.highlight == null ? names[0] : opts.highlight), labels = opts.labels !== false;
  function turn(p, deg) {
    var a = deg * GEO_RAD, dx = p[0] - c[0], dy = p[1] - c[1];
    return [c[0] + dx * Math.cos(a) - dy * Math.sin(a), c[1] + dx * Math.sin(a) + dy * Math.cos(a)];
  }
  var img = pts.map(function (p) { return turn(p, th); }), sweep = [c];
  pts.forEach(function (p) { for (var k = 0; k <= 12; k++) sweep.push(turn(p, full * k / 12)); });
  var range = opts.range;
  if (!range) {
    var b = geoBounds(sweep, 0.6);
    range = opts.axes ? [Math.floor(Math.min(b[0], -1)), Math.floor(Math.min(b[1], -1)), Math.ceil(Math.max(b[2], 1)), Math.ceil(Math.max(b[3], 1))] : b;
  }
  var L = fitBox([x, y, opts.w || 800, opts.h || 640], range, { pad: opts.axes ? 72 : 32 });
  var S = opts.axes ? axes(parent, L, opts.axes === true ? { grid: false } : opts.axes) : geoSpace(L.area);
  var P = pts.map(function (p) { return [L.X(p[0]), L.Y(p[1])]; }), Q = img.map(function (p) { return [L.X(p[0]), L.Y(p[1])]; });
  var O = [L.X(c[0]), L.Y(c[1])], at = {}, moved = Math.abs(th) >= 0.5, figs = moved ? [P, Q] : [P];
  svgEl(parent, 'path', { d: geoPath(P, true) }, 'bd-fill-subject nm-soft nm-fill-only');
  if (moved) svgEl(parent, 'path', { d: geoPath(Q, true) }, 'bd-fill-compare nm-soft nm-fill-only');
  // 对应点与中心的连线：高亮顶点用焦点色，其余灰色
  if (opts.links !== false) {
    P.forEach(function (p, i) {
      var cls = 'bd-aux bd-dash ' + (i === hi ? 'bd-observe' : 'bd-guide');
      [p, moved ? Q[i] : null].forEach(function (q) {   // 和图形的边重合的一段不画
        if (!q || geoLen(O, q) <= 1) return;
        geoOutside(O, q, figs, 5).forEach(function (r) { geoLine(parent, r[0], r[1], cls); });
        geoSeg(S, O, q);
      });
    });
  }
  svgEl(parent, 'path', { d: geoPath(P, true) }, 'bd-main bd-subject');
  if (moved) svgEl(parent, 'path', { d: geoPath(Q, true) }, 'bd-main bd-compare');
  figs.forEach(function (F) { F.forEach(function (p, i) { geoSeg(S, p, F[(i + 1) % F.length]); }); });
  // 旋转角：高亮顶点处，弧带箭头指出旋转方向；起点离连线 7.5（含圆头），箭头尖离连线 5
  var arc = null;
  if (moved && hi >= 0 && geoLen(O, P[hi]) > 24) {
    var ar = Math.min(64, geoLen(O, P[hi]) * 0.45), d0 = geoDir(O, P[hi]), sg = th > 0 ? 1 : -1, ds = 7.5 / ar / GEO_RAD, de = 5 / ar / GEO_RAD;
    var cut = Math.abs(th) > (ds + de) * 2 ? 1 : 0;
    geoArc(parent, O, d0 + sg * ds * cut, th - sg * (ds + de) * cut, ar, 'bd-main bd-observe', true);
    geoRing(S, O, ar, d0, th);
    arc = [ar, d0];
  }
  if (opts.axes) {   // 刻度数字压住顶点、图形的边、连线、弧的不标
    (S.ticks || []).forEach(function (tk) {
      var hit = P.concat(moved ? Q : []).some(function (p) { return boxHit(tk.box, [p[0] - 16, p[1] - 16, p[0] + 16, p[1] + 16]); })
        || S.curves.some(function (q) { return geoBoxDist(tk.box, q) < 3; });
      if (hit) { tk.el.setAttribute('visibility', 'hidden'); S.boxes.splice(S.boxes.indexOf(tk.box), 1); }
    });
  }
  geoDot(parent, O);
  geoReserve(S, O, 9);
  var cP = geoCenter(P), cQ = geoCenter(Q);
  if (labels) {   // 先放点名，再放度数；顶点名尽量在两个图形外面
    if (!(opts.axes && Math.abs(c[0]) + Math.abs(c[1]) < 1e-9)) geoName(parent, S, O, 'O', geoDir(geoCenter([cP, cQ]), O) + 180 * (geoLen(cP, cQ) < 1 ? 1 : 0), 12, { avoid: figs });
    P.forEach(function (p, i) { geoName(parent, S, p, names[i], geoDir(cP, p), 8, { avoid: figs }); });
    if (moved) Q.forEach(function (p, i) { geoName(parent, S, p, names[i] + '′', geoDir(cQ, p), 8, { avoid: figs }); });
    if (arc) geoAngleName(parent, S, O, arc[0], arc[1], th, Math.round(Math.abs(th)) + '°', { near: P.concat(moved ? Q : []), beside: true });
  }
  P.forEach(function (p, i) { at[names[i]] = p; if (moved) at[names[i] + '′'] = Q[i]; });
  if (opts.axes) ticksUp(S);
  return { L: L, center: O, angle: th, image: img, at: at };
}

/* ---------- 圆 ---------- */
// 圆心角、圆周角与圆内接四边形（图24.1-11、图24.1-12、图24.1-16）：(x, y) 是圆心 O。
// opts：radius（默认 240），points（圆上各点的方向，度）：圆周角时前两个键是弦的两端，第三个键是圆周角的顶点（{ A: 205, B: 335, C: 100 } 画 ∠ACB；
// 照图24.1-12 写 { B: 225, C: 330, A: 80 } 画 ∠BAC），只给两个键时只有圆心角；四边形按键的顺序连。
// show：'inscribed'（默认，圆周角和圆心角）、'central'（只画圆心角）、'quad'（四边形），highlight：'arc'（默认，所对的弧）、'central'、'inscribed'，或四边形的顶点名；
// aux（圆周角：过顶点的直径，另一端标 D；四边形：连 O 和第二、四个顶点），degrees（默认 true，角旁写度数），labels（默认 true）。
// 所对的弧是不含顶点的那段弧；顶点在劣弧上时圆心角大于 180°。圆心角两边 subject，圆周角两边 compare，高亮的部分用焦点色加粗。
// 圆周角的弧半径不超过较短一边的 0.35 倍（最小 20）。
// 返回 { center, r, at: { A, B, … }, arc, central, inscribed, position（圆心在圆周角的 '边上' / '内部' / '外部'）}；四边形返回 { center, r, at, angles: { A, B, C, D } }。
function circleAngles(parent, x, y, opts) {
  opts = opts || {};
  var R = opts.radius || 240, O = [x, y], show = opts.show || 'inscribed', quad = show === 'quad';
  var deg = opts.points || (quad ? { A: 115, B: 205, C: 330, D: 60 } : { A: 205, B: 335, C: 100 });
  var hl = opts.highlight == null ? (quad ? 'A' : 'arc') : opts.highlight, names = Object.keys(deg), at = {}, S = geoSpace(null);
  var labels = opts.labels !== false, degs = opts.degrees !== false && labels, later = [], cm = 90;
  names.forEach(function (k) { at[k] = geoAt(O, R, deg[k]); });
  svgEl(parent, 'circle', { cx: x, cy: y, r: R }, 'bd-ink');
  geoRing(S, O, R, 0, 360);
  function cls(part, base) { return hl === part ? 'bd-main bd-observe nm-focus' : 'bd-main ' + base; }
  var out = { center: O, r: R, at: at }, extra = [];
  if (quad) {
    var V = names.map(function (k) { return at[k]; });
    if (opts.aux) [1, 3].forEach(function (i) { if (V[i]) { geoLine(parent, O, V[i], 'bd-aux bd-compare bd-dash'); geoSeg(S, O, V[i]); } });
    svgEl(parent, 'path', { d: geoPath(V, true) }, 'bd-main bd-subject');
    V.forEach(function (p, i) { geoSeg(S, p, V[(i + 1) % V.length]); });
    out.angles = {};
    V.forEach(function (p, i) {
      var a = V[(i + V.length - 1) % V.length], b = V[(i + 1) % V.length], da = geoDir(p, a), sw = geoMod(geoDir(p, b) - da);
      if (sw > 180) { da = geoDir(p, b); sw = 360 - sw; }
      out.angles[names[i]] = Math.round(sw * 10) / 10;
      if (hl === names[i] || (V.length === 4 && hl === names[(i + 2) % 4])) {   // 高亮的角和它的对角
        geoArc(parent, p, da, sw, 44, hl === names[i] ? 'bd-main bd-observe' : 'bd-main bd-compare');
        geoRing(S, p, 44, da, sw);
        var shown = hl === names[i] ? Math.round(sw) : 180 - Math.round(180 - sw);   // 对角的度数由高亮角取整后推出，两个读数相加正好 180°
        later.push([p, 44, da, sw, shown + '°']);
      }
    });
  } else {
    var kA = names[0], kB = names[1], kC = names[2], A = at[kA], B = at[kB], C = kC ? at[kC] : null;
    var a = deg[kA], b = deg[kB], s = geoMod(b - a), start = a, arc = s;
    if (C && geoMod(deg[kC] - a) < s) { start = b; arc = geoMod(a - b); }   // 取不含顶点的那段弧
    if (arc < 1e-9) arc = 360;
    if (hl === 'arc') { geoArc(parent, O, start, arc, R, 'bd-main bd-observe nm-focus'); geoRing(S, O, R, start, arc); }
    // 圆心角
    geoLine(parent, O, A, cls('central', 'bd-subject')); geoLine(parent, O, B, cls('central', 'bd-subject'));
    geoSeg(S, O, A); geoSeg(S, O, B);
    cm = geoArc(parent, O, start, arc, 40, hl === 'central' ? 'bd-main bd-observe' : 'bd-main bd-subject');
    geoRing(S, O, 40, start, arc);
    out.arc = Math.round(arc * 10) / 10; out.central = out.arc;
    if (show !== 'central' && C) {
      if (opts.aux) {   // 过顶点的直径
        var E = geoAt(O, R, deg[kC] + 180);
        geoLine(parent, C, E, 'bd-aux bd-guide bd-dash'); geoSeg(S, C, E);
        geoDot(parent, E);
        geoReserve(S, E, 9);
        if (!deg.D) { at.D = E; extra.push(['D', E, deg[kC] + 180]); }
      }
      geoLine(parent, C, A, cls('inscribed', 'bd-compare')); geoLine(parent, C, B, cls('inscribed', 'bd-compare'));
      geoSeg(S, C, A); geoSeg(S, C, B);
      var dA = geoDir(C, A), iw = geoMod(geoDir(C, B) - dA), ir = Math.max(20, Math.min(52, 0.35 * Math.min(geoLen(C, A), geoLen(C, B))));
      if (iw > 180) { dA = geoDir(C, B); iw = 360 - iw; }
      geoArc(parent, C, dA, iw, ir, hl === 'inscribed' ? 'bd-main bd-observe' : 'bd-main bd-compare');
      geoRing(S, C, ir, dA, iw);
      out.inscribed = Math.round(iw * 10) / 10;
      // 圆心相对圆周角的位置：在一边上、内部、外部
      var u = geoUnit(C, A), v = geoUnit(C, B), w = [O[0] - C[0], O[1] - C[1]];
      var cu = u[0] * w[1] - u[1] * w[0], cv = w[0] * v[1] - w[1] * v[0], cuv = u[0] * v[1] - u[1] * v[0];
      out.position = Math.abs(cu) < R * 0.01 || Math.abs(cv) < R * 0.01 ? '边上' : cu * cuv > 0 && cv * cuv > 0 ? '内部' : '外部';
      later.push([C, ir, dA, iw, Math.round(iw) + '°']);
    }
    later.push([O, 40, start, arc, Math.round(arc) + '°']);
  }
  geoDot(parent, O);
  geoReserve(S, O, 9);
  if (labels) {   // 先放点名，再放度数。O 放在圆心角的弧对面
    geoName(parent, S, O, 'O', quad ? 0 : cm + 180, 14);
    names.forEach(function (k) { geoName(parent, S, at[k], k, deg[k], 8); });
    extra.forEach(function (e) { geoName(parent, S, e[1], e[0], e[2], 14); });
    if (degs) later.forEach(function (q) { geoAngleName(parent, S, q[0], q[1], q[2], q[3], q[4]); });
  }
  return out;
}

// 点、直线和圆的位置关系（图24.2-2、图24.2-8、图24.2-9）：(x, y) 是圆心 O。
// opts：radius（默认 200，像素），target：'line'（默认，直线 l）或 'point'（点 P），d（圆心到直线 / 点的距离，像素，默认 0.6 × radius），
// angle（从 O 指向垂足 / 点 P 的方向，默认 225），highlight：'d' / 'r'（这一段用焦点色，直线 l 改用 subject 蓝），labels（默认 true）。
// 直线默认用焦点色；d 画成从 O 到垂足的线段，垂足处画直角符号（垂足离圆周近时画在圆外一侧）；公共点画墨色实心点；|d − r| 小于 0.5 像素算相切（页面把 d 吸附到 r）。
// 返回 { center, foot（垂足或点 P）, r, d, count（公共点个数）, points（公共点）, relation：'相交' / '相切' / '相离' 或 '圆内' / '圆上' / '圆外' }。
function lineCircle(parent, x, y, opts) {
  opts = opts || {};
  var R = opts.radius || 200, O = [x, y], d = opts.d == null ? R * 0.6 : Math.max(0, opts.d), ang = opts.angle == null ? 225 : opts.angle;
  var isLine = opts.target !== 'point', F = geoAt(O, d, ang), S = geoSpace(null), labels = opts.labels !== false;
  var near = Math.abs(d - R) < 0.5, hl = opts.highlight, seg = hl === 'd' || hl === 'r';
  svgEl(parent, 'circle', { cx: x, cy: y, r: R }, 'bd-ink');
  geoRing(S, O, R, 0, 360);
  // 半径 r：方向离 d 远一些，避开直线
  var rd = ang - 145, Rp = geoAt(O, R, rd);
  geoLine(parent, O, Rp, hl === 'r' ? 'bd-main bd-observe' : 'bd-ink'); geoSeg(S, O, Rp);
  var out = { center: O, foot: F, r: R, d: d, count: 0, points: [] };
  if (isLine) {
    var u = geoAt([0, 0], 1, ang + 90), half = Math.max(R * 1.5, Math.sqrt(Math.max(0, R * R - d * d)) + 80);
    var E1 = [F[0] + u[0] * half, F[1] + u[1] * half], E2 = [F[0] - u[0] * half, F[1] - u[1] * half];
    if (d > 0.5) { geoLine(parent, O, F, hl === 'd' ? 'bd-main bd-observe' : 'bd-ink'); geoSeg(S, O, F); }
    geoLine(parent, E1, E2, seg ? 'bd-main bd-subject' : 'bd-main bd-observe nm-focus'); geoSeg(S, E1, E2);
    if (d > 24) geoRight(parent, F, Math.abs(d - R) < 22 ? geoUnit(O, F) : geoUnit(F, O), u, 18, 'bd-ink bd-thin', S);
    if (near) { out.count = 1; out.points = [F]; } else if (d < R) {
      var hc = Math.sqrt(R * R - d * d);
      out.count = 2; out.points = [[F[0] + u[0] * hc, F[1] + u[1] * hc], [F[0] - u[0] * hc, F[1] - u[1] * hc]];
    }
    out.points.forEach(function (p) { geoDot(parent, p, 'nm-dot', 9); geoReserve(S, p, 10); });
    out.relation = near ? '相切' : d < R ? '相交' : '相离';
  } else {
    if (d > 0.5) { geoLine(parent, O, F, hl === 'd' ? 'bd-main bd-observe' : 'bd-main bd-compare'); geoSeg(S, O, F); }
    geoDot(parent, F, 'bd-dot-observe', 9);
    geoReserve(S, F, 10);
    out.count = near ? 1 : 0;
    out.relation = near ? '圆上' : d < R ? '圆内' : '圆外';
  }
  geoDot(parent, O);
  geoReserve(S, O, 9);
  if (labels) {
    geoName(parent, S, O, 'O', ang + 180 + 40, 14);
    if (isLine) { var end = E1[1] < E2[1] ? E1 : E2; geoName(parent, S, end, 'l', geoDir(F, end) + 30, 10); }
    else geoName(parent, S, F, 'P', ang, 12);
    if (d > 30) geoAlong(parent, S, O, F, 'd', ang + 90);
    geoAlong(parent, S, O, Rp, 'r', rd - 90);
  }
  return out;
}

// 三角形的外接圆与内切圆（图24.2-4、图24.2-16）：(x, y) 是图框左上角，图框 opts.w × opts.h（默认 800 × 640），顶点是模型坐标（y 向上），用 fitBox 放进图框。
// opts：points（三个顶点，默认锐角三角形），show：'circum'（默认，外接圆）、'in'（内切圆）、'both'，aux（默认 true：外接圆画 AB、BC 的垂直平分线 l₁、l₂ 和等长记号，
// 内切圆照图24.2-16 画 ∠B、∠C 的平分线 BM、CN（过内心不远就停，M、N 在圆内）和半径 ID），names（默认 A、B、C），highlight：'circum' / 'in'（这个圆和圆心用焦点色），range，labels（默认 true）。
// 外心标 O，内心标 I。辅助线在三角形的边下面；等长记号放在离别的线最远处。三点共线时只画线段和点，kind 为 '三点共线'。
// 返回 { L, A, B, C, circumcenter, incenter, D（内切圆在 BC 上的切点）（viewBox 坐标）, R, r（模型单位）, kind：'锐角三角形' / '直角三角形' / '钝角三角形' / '三点共线' }。
function triangleCircles(parent, x, y, opts) {
  opts = opts || {};
  var M = opts.points || [[1.2, 3.2], [-2.2, 0], [2.6, 0]], show = opts.show || 'circum', names = opts.names || ['A', 'B', 'C'];
  var wantO = show !== 'in', wantI = show !== 'circum', aux = opts.aux !== false, labels = opts.labels !== false, hl = opts.highlight;
  var a = M[0], b = M[1], c = M[2], D = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]));
  var size = Math.max(geoLen(a, b), geoLen(b, c), geoLen(c, a)) || 1, flat = Math.abs(D) < 1e-4 * size * size;
  var ext = M.slice(), oc, Rm = 0, ic, rm = 0;
  if (!flat) {
    var sq = function (p) { return p[0] * p[0] + p[1] * p[1]; };
    oc = [(sq(a) * (b[1] - c[1]) + sq(b) * (c[1] - a[1]) + sq(c) * (a[1] - b[1])) / D, (sq(a) * (c[0] - b[0]) + sq(b) * (a[0] - c[0]) + sq(c) * (b[0] - a[0])) / D];
    Rm = geoLen(oc, a);
    var la = geoLen(b, c), lb = geoLen(c, a), lc = geoLen(a, b), per = la + lb + lc;
    ic = [(la * a[0] + lb * b[0] + lc * c[0]) / per, (la * a[1] + lb * b[1] + lc * c[1]) / per];
    rm = Math.abs(D) / 4 / (per / 2);
    if (wantO) ext.push([oc[0] - Rm, oc[1] - Rm], [oc[0] + Rm, oc[1] + Rm]);
  }
  var L = fitBox([x, y, opts.w || 800, opts.h || 640], opts.range || geoBounds(ext, size * 0.12), { pad: 40 });
  var S = geoSpace(L.area), X = function (p) { return [L.X(p[0]), L.Y(p[1])]; };
  var A = X(a), B = X(b), C = X(c), T = [A, B, C], out = { L: L, A: A, B: B, C: C }, later = [];
  if (flat) {
    var ends = T.slice().sort(function (p, q) { return p[0] - q[0] || p[1] - q[1]; });
    geoLine(parent, ends[0], ends[2], 'bd-main bd-subject');
    geoSeg(S, ends[0], ends[2]);
    out.kind = '三点共线'; out.R = 0; out.r = 0;
  } else {
    svgEl(parent, 'path', { d: geoPath(T, true) }, 'bd-fill-subject nm-soft nm-fill-only');
    var cos = [[A, B, C], [B, C, A], [C, A, B]].map(function (q) {
      var u = geoUnit(q[0], q[1]), v = geoUnit(q[0], q[2]); return u[0] * v[0] + u[1] * v[1];
    }), minCos = Math.min.apply(null, cos);
    out.kind = Math.abs(minCos) < Math.cos(89.5 * GEO_RAD) ? '直角三角形' : minCos < 0 ? '钝角三角形' : '锐角三角形';
    out.R = Rm; out.r = rm;
    var O = X(oc), I = X(ic), Rp = Rm * L.unit, rp = rm * L.unit, ticks = [];
    if (wantO) out.circumcenter = O;
    if (wantI) out.incenter = I;
    // 辅助线：先画，压在三角形的边下面
    if (wantO && aux) {   // AB、BC 的垂直平分线：过外心，两端伸出圆外 40
      [[A, B, 1, 'l₁'], [B, C, 2, 'l₂']].forEach(function (s) {
        var t = geoUnit(s[0], s[1]), n = [-t[1], t[0]], g = T.filter(function (p) { return p !== s[0] && p !== s[1]; })[0], m = geoMix(s[0], s[1], 0.5);
        if ((m[0] - g[0]) * n[0] + (m[1] - g[1]) * n[1] < 0) n = [-n[0], -n[1]];   // n 指向三角形外
        var e1 = [O[0] + n[0] * (Rp + 40), O[1] + n[1] * (Rp + 40)], e2 = [O[0] - n[0] * (Rp + 40), O[1] - n[1] * (Rp + 40)];
        geoLine(parent, e1, e2, 'bd-aux bd-guide'); geoSeg(S, e1, e2);
        ticks.push(s);
        later.push([e1, s[3], geoDir(O, e1)]);
      });
    }
    var Mp, Np, Dp;
    if (wantI && aux) {   // ∠B、∠C 的平分线画到过 I 0.65r 处（M、N）；半径 ID ⊥ BC
      Mp = geoMix(I, geoMix(I, B, -1), 0.65 * rp / (geoLen(B, I) || 1)); Np = geoMix(I, geoMix(I, C, -1), 0.65 * rp / (geoLen(C, I) || 1));
      geoLine(parent, B, Mp, 'bd-aux bd-compare'); geoLine(parent, C, Np, 'bd-aux bd-compare');
      geoSeg(S, B, Mp); geoSeg(S, C, Np);
      var bc = geoUnit(B, C), k = (I[0] - B[0]) * bc[0] + (I[1] - B[1]) * bc[1];
      Dp = [B[0] + bc[0] * k, B[1] + bc[1] * k];
      geoLine(parent, I, Dp, 'bd-ink'); geoSeg(S, I, Dp);
      out.D = Dp;
    }
    if (wantO) { svgEl(parent, 'circle', { cx: O[0].toFixed(1), cy: O[1].toFixed(1), r: Rp.toFixed(1) }, hl === 'circum' ? 'bd-main bd-observe' : 'bd-ink'); geoRing(S, O, Rp, 0, 360); }
    if (wantI) { svgEl(parent, 'circle', { cx: I[0].toFixed(1), cy: I[1].toFixed(1), r: rp.toFixed(1) }, hl === 'in' ? 'bd-main bd-observe' : 'bd-ink'); geoRing(S, I, rp, 0, 360); }
    svgEl(parent, 'path', { d: geoPath(T, true) }, 'bd-main bd-subject');
    var edges = T.map(function (p, i) { return geoSeg(S, p, T[(i + 1) % 3]); });
    ticks.forEach(function (s) {   // 等长记号：避开别的线
      var own = edges[s[0] === A ? 0 : 1], others = S.curves.filter(function (q) { return q !== own; });
      var m = geoMix(s[0], s[1], 0.5);
      geoTicks(parent, s[0], m, s[2], 'bd-aux bd-compare', others); geoTicks(parent, m, s[1], s[2], 'bd-aux bd-compare', others);
    });
    if (Dp) {
      if (rp > 30) geoRight(parent, Dp, geoUnit(Dp, I), geoUnit(Dp, C), 14, 'bd-ink bd-thin', S);
      geoDot(parent, Dp); geoReserve(S, Dp, 9);
    }
    if (wantO) { geoDot(parent, O, hl === 'circum' ? 'bd-dot-observe' : 'nm-dot'); geoReserve(S, O, 9); }
    if (wantI) { geoDot(parent, I, hl === 'in' ? 'bd-dot-observe' : 'nm-dot'); geoReserve(S, I, 9); }
    if (labels) {
      var cT = geoCenter(T);
      T.forEach(function (p, i) { geoName(parent, S, p, names[i], geoDir(cT, p), 8, { avoid: [T] }); });
      if (wantO) geoName(parent, S, O, 'O', 45, 14);
      if (wantI) geoName(parent, S, I, 'I', 90, 14);
      if (Mp) { geoName(parent, S, Mp, 'M', geoDir(B, Mp), 6); geoName(parent, S, Np, 'N', geoDir(C, Np), 6); geoName(parent, S, Dp, 'D', geoDir(I, Dp), 14); }
      later.forEach(function (q) { geoSub(geoName(parent, S, q[0], q[1], q[2], 8).el); });
    }
  }
  if (labels && flat) {
    var cc = geoCenter(T);
    T.forEach(function (p, i) { geoName(parent, S, p, names[i], geoDir(cc, p) + 90, 8); });
  }
  return out;
}

// 正多边形和圆（图24.3-2、图24.3-3、图24.3-4）：(x, y) 是中心 O。底边水平：n 为奇数时一个顶点朝上，偶数时上下两边水平。
// opts：n（3…24，默认 6），radius（外接圆半径，默认 240），show（数组，默认 ['circum', 'central', 'radius', 'apothem']；可加 'in' 内切圆，画虚线），
// names（默认 n ≤ 8 时标 A、B、C…：有朝上的顶点从它起，否则从最靠左的顶点起，逆时针），highlight：'central' / 'radius' / 'apothem' / 'side'，labels（默认 true，写「中心角」「半径R」「边心距r」）。
// 中心角画在左上方那条边，半径 R 连最右的顶点（两个一样靠右时取上面的，n = 4 时就是中心角的右边），名称写在半径上方；边心距 r 垂直底边。
// n > 12 时多边形的边用细线；外接圆和内切圆相距不到 8 像素时不画内切圆（三条线挤成一圈分不开）。
// 返回 { center, r, n, angle（中心角，度）, side、apothem、perimeter、area（像素）, ratio（周长 ÷ 直径，n 增大时逼近 π）, at: { A, … } }。
function regularPolygon(parent, x, y, opts) {
  opts = opts || {};
  var n = Math.max(3, Math.min(24, Math.round(opts.n || 6))), R = opts.radius || 240, O = [x, y], step = 360 / n, labels = opts.labels !== false;
  var show = opts.show || ['circum', 'central', 'radius', 'apothem'], hl = opts.highlight, S = geoSpace(null), at = {};
  var dirs = [];
  for (var k = 0; k < n; k++) dirs.push(geoMod(-90 - step / 2 + k * step));
  var V = dirs.map(function (d) { return geoAt(O, R, d); }), ap = R * Math.cos(step / 2 * GEO_RAD), side = 2 * R * Math.sin(step / 2 * GEO_RAD);
  if (show.indexOf('circum') >= 0) { svgEl(parent, 'circle', { cx: x, cy: y, r: R }, 'bd-ink'); geoRing(S, O, R, 0, 360); }
  if (show.indexOf('in') >= 0 && R - ap >= 8) { svgEl(parent, 'circle', { cx: x, cy: y, r: ap.toFixed(1) }, 'bd-ink bd-thin bd-dash'); geoRing(S, O, ap, 0, 360); }
  svgEl(parent, 'path', { d: geoPath(V, true) }, 'bd-main bd-subject' + (n > 12 ? ' bd-thin' : ''));
  V.forEach(function (p, i) { geoSeg(S, p, V[(i + 1) % n]); });
  if (hl === 'side') geoLine(parent, V[0], V[1], 'bd-main bd-observe nm-focus');
  function near(target) {   // 中点方向最接近 target 的边的起点序号
    var best = 0;
    for (var i = 0; i < n; i++) if (geoDiff(dirs[i] + step / 2, target) < geoDiff(dirs[best] + step / 2, target)) best = i;
    return best;
  }
  var lineCls = function (part) { return hl === part ? 'bd-main bd-observe' : 'bd-ink'; }, put = [], e = null;
  if (show.indexOf('central') >= 0) {
    e = near(135); var a0 = V[e], a1 = V[(e + 1) % n], cr = Math.min(56, R * 0.3);
    geoLine(parent, O, a0, lineCls('central')); geoLine(parent, O, a1, lineCls('central'));
    geoSeg(S, O, a0); geoSeg(S, O, a1);
    geoArc(parent, O, dirs[e], step, cr, hl === 'central' ? 'bd-main bd-observe' : 'bd-ink');
    geoRing(S, O, cr, dirs[e], step);
    put.push(function () { geoAngleName(parent, S, O, cr, dirs[e], step, '中心角'); });
  }
  if (show.indexOf('radius') >= 0) {
    var rv = 0;
    for (var j = 1; j < n; j++) {
      var dj = geoDiff(dirs[j], 0), dr = geoDiff(dirs[rv], 0);
      if (dj < dr - 1e-6 || (Math.abs(dj - dr) <= 1e-6 && dirs[j] < 180)) rv = j;
    }
    geoLine(parent, O, V[rv], lineCls('radius')); geoSeg(S, O, V[rv]);
    var up = Math.sin((dirs[rv] + 90) * GEO_RAD) >= 0 ? dirs[rv] + 90 : dirs[rv] - 90;
    if (e != null && (rv === e || rv === (e + 1) % n) && geoDiff(up, dirs[e] + step / 2) < 90) up += 180;   // 半径就是中心角的一边时，名称写在角外
    put.push(function () { geoAlong(parent, S, O, V[rv], '半径R', up); });
  }
  if (show.indexOf('apothem') >= 0) {
    var F = geoMix(V[0], V[1], 0.5);
    geoLine(parent, O, F, lineCls('apothem')); geoSeg(S, O, F);
    if (ap > 40) geoRight(parent, F, geoUnit(F, O), geoUnit(F, V[1]), 14, 'bd-ink bd-thin', S);
    put.push(function () { geoAlong(parent, S, O, F, '边心距r', 0); });
  }
  geoDot(parent, O);
  geoReserve(S, O, 9);
  var start = dirs.indexOf(90) >= 0 ? dirs.indexOf(90) : 0;
  if (dirs.indexOf(90) < 0) for (var q = 0; q < n; q++) if (Math.abs(dirs[q] - 180) < Math.abs(dirs[start] - 180) - 1e-9) start = q;
  var useNames = opts.names === true || (opts.names !== false && n <= 8);
  for (var i = 0; i < n; i++) {
    var v = (start + i) % n, nm = GEO_NAMES[i];
    at[nm] = V[v];
    if (labels && useNames) geoName(parent, S, V[v], nm, dirs[v], 8);
  }
  if (labels) {
    put.forEach(function (f) { f(); });
    geoName(parent, S, O, 'O', 90 + step / 2 + 180, 14);
  }
  var per = n * side;
  return { center: O, r: R, n: n, angle: step, side: side, apothem: ap, perimeter: per, area: per * ap / 2, ratio: per / (2 * R), at: at };
}

// 扇形（图24.4-2）：(x, y) 是圆心 O。画整个圆，扇形填焦点浅色。
// opts：radius（默认 240），angle（圆心角 n°，0…360，默认 120），start（OB 的方向，默认 −angle / 2，扇形关于向右的水平线对称），
// circle（默认 true，画整个圆），R（半径的实际长度，只用来算返回的弧长和面积，默认 1），highlight：'arc'（弧长）/ 'area'（面积）/ 'radius'，labels（默认 true：O、A、B 和 n°）。
// O 写在扇形外侧（两条半径的反方向）。返回 { center, A, B, arcMid（弧的中点）, angle, length（nπR / 180）, area（nπR² / 360）}。
function sector(parent, x, y, opts) {
  opts = opts || {};
  var r = opts.radius || 240, n = Math.max(0, Math.min(360, opts.angle == null ? 120 : opts.angle)), st = opts.start == null ? -n / 2 : opts.start;
  var O = [x, y], Bp = geoAt(O, r, st), Ap = geoAt(O, r, st + n), M = geoAt(O, r, st + n / 2), hl = opts.highlight, S = geoSpace(null), Rm = opts.R || 1;
  if (opts.circle !== false) { svgEl(parent, 'circle', { cx: x, cy: y, r: r }, 'bd-ink'); geoRing(S, O, r, 0, 360); }
  if (n > 0.5) {
    var d = n > 359.5 ? 'M' + (x - r) + ',' + y + 'a' + r + ',' + r + ' 0 1 0 ' + 2 * r + ',0a' + r + ',' + r + ' 0 1 0 ' + -2 * r + ',0Z'
      : 'M' + x + ',' + y + 'L' + Bp[0].toFixed(1) + ',' + Bp[1].toFixed(1) + 'A' + r + ',' + r + ' 0 ' + (n > 180 ? 1 : 0) + ' 0 ' + Ap[0].toFixed(1) + ',' + Ap[1].toFixed(1) + 'Z';
    svgEl(parent, 'path', { d: d, style: 'stroke: none' + (hl === 'area' ? '' : '; fill-opacity: 0.7') }, 'bd-fill-observe');
    geoArc(parent, O, st, n, r, hl === 'arc' ? 'bd-main bd-observe nm-focus' : 'bd-ink');
    geoRing(S, O, r, st, n);
  }
  var rc = hl === 'radius' ? 'bd-main bd-observe' : 'bd-ink';
  geoLine(parent, O, Bp, rc); geoSeg(S, O, Bp);
  if (n < 359.5) { geoLine(parent, O, Ap, rc); geoSeg(S, O, Ap); }
  var labels = opts.labels !== false, ar = Math.min(48, r * 0.25), arcAt = n > 0.5 && n < 359.5;
  if (arcAt) { geoArc(parent, O, st, n, ar, 'bd-ink bd-thin'); geoRing(S, O, ar, st, n); }
  geoDot(parent, O);
  geoReserve(S, O, 9);
  if (labels) {
    geoName(parent, S, O, 'O', st + n / 2 + 180, 14, { spread: n > 180 ? 30 : 90 });
    geoName(parent, S, Ap, 'A', st + n, 8);
    if (n < 359.5) geoName(parent, S, Bp, 'B', st, 8);
    if (arcAt) geoAngleName(parent, S, O, ar, st, n, Math.round(n) + '°');
  }
  return { center: O, A: Ap, B: Bp, arcMid: M, angle: n, length: n * Math.PI * Rm / 180, area: n * Math.PI * Rm * Rm / 360 };
}

/* ---------- 圆锥侧面展开 ----------
 * 圆锥照图24.4-5、图24.4-6 画：底面是椭圆（前半实线、后半虚线），两条轮廓母线从顶点切到椭圆。沿右边那条轮廓母线 VP 剪开。
 * 展开时侧面在画面里摊成扇形：顶点不动，一边留在 VP 上，向圆锥外侧张开 t × 360·r / l；底面圆周上同样比例的一段（从 P 绕到后面）变灰，
 * 剩下的一段仍是蓝色，扇形的弧长和底面上灰掉的那段一样长。原来的圆锥留灰色轮廓，画在扇形填色上面，扇形的边再压在最上面。
 * 扇形半径取 VP 在画面上的长度，弧长、圆心角按 r、l 算，所以是示意的展开图。 */
// 圆锥侧面展开（图24.4-5、图24.4-6）：(x, y) 是底面圆心 O 的投影位置。
// opts：r（底面半径，默认 1），l（母线长，默认 3，不小于 r），unit（每单位像素，默认 100），t（0 是圆锥，1 是展开的扇形），pitch（俯视角，弧度，默认 0.3），
// highlight：'arc'（底面圆周 / 扇形的弧）/ 'slant'（剪开的母线 l），labels（默认 true：O、r、l，展开后写 2πr 和圆心角）。
// 返回 { apex, center, P（剪开处的底面点）, arcMid（扇形弧的中点；t = 0 时是底面上和 P 相对的点）, angle（扇形圆心角 360·r / l）, lateral（πrl）, total（πr(r + l)）}。
function coneNet(parent, x, y, opts) {
  opts = opts || {};
  var r = opts.r || 1, l = Math.max(opts.l || 3, r * 1.02), u = opts.unit || 100, t = Math.max(0, Math.min(1, opts.t || 0));
  var pitch = opts.pitch == null ? 0.3 : opts.pitch, hl = opts.highlight, labels = opts.labels !== false, S = geoSpace(null);
  var rx = r * u, ry = r * u * Math.sin(pitch), H = Math.sqrt(l * l - r * r) * u * Math.cos(pitch), sAng = 360 * r / l;
  var Os = [x, y], Vs = [x, y - H], dl = Math.asin(Math.min(0.95, ry / H));
  function E(ph) { return [x + rx * Math.cos(ph), y + ry * Math.sin(ph)]; }   // 底面椭圆，sin > 0 是前面
  function ring(a, b) { var pts = [], k = Math.max(2, Math.ceil(Math.abs(b - a) / 0.05)); for (var i = 0; i <= k; i++) pts.push(E(a + (b - a) * i / k)); return pts; }
  var phR = -dl, phL = Math.PI + dl, Ps = E(phR), PL = E(phL);
  // 底面圆周上 [a, b] 一段：前面实线、后面虚线
  function base(a, b, solid, dash) {
    [[phR, phL, solid], [phL, phR + 2 * Math.PI, dash]].forEach(function (q) {
      [0, 2 * Math.PI, -2 * Math.PI].forEach(function (sh) {
        var lo = Math.max(a, q[0] + sh), hi = Math.min(b, q[1] + sh);
        if (hi - lo > 1e-3) { var pts = ring(lo, hi); svgEl(parent, 'path', { d: geoPath(pts) }, q[2]); S.curves.push(pts); }
      });
    });
  }
  var edge = 'bd-main bd-subject', edgeDash = 'bd-aux bd-subject bd-dash', ghost = 'bd-aux bd-guide', ghostDash = 'bd-aux bd-guide bd-dash';
  var arcCls = hl === 'arc' ? 'bd-main bd-observe nm-focus' : edge, arcDash = hl === 'arc' ? 'bd-aux bd-observe bd-dash' : edgeDash;
  var side = [Vs, Ps].concat(ring(phR, phL)).concat([PL]);
  var g0 = geoDir(Vs, Ps), Lr = geoLen(Vs, Ps), sw = t * sAng, arcMid = E(phR + Math.PI);
  // 扇形填色、圆锥侧面填色（随 t 变淡）
  if (t > 0) {
    var fan = [Vs]; for (var i = 0; i <= 48; i++) fan.push(geoAt(Vs, Lr, g0 + sw * i / 48));
    svgEl(parent, 'path', { d: geoPath(fan, true) }, 'bd-fill-subject nm-soft nm-fill-only');
  }
  if (t < 1) svgEl(parent, 'path', { d: geoPath(side, true), style: 'fill-opacity: ' + (0.55 * (1 - t)).toFixed(2) }, 'bd-fill-subject nm-fill-only');
  // 圆锥：t = 0 是蓝色实物，展开后是灰色轮廓，底面上还没摊开的一段仍是蓝色
  var cone = t > 0 ? ghost : edge;
  geoLine(parent, Vs, PL, cone); geoSeg(S, Vs, PL);
  if (t > 0) {
    base(phR + 2 * Math.PI * (1 - t), phR + 2 * Math.PI, ghost, ghostDash);   // 已摊开的一段灰色，和蓝色一段不重叠
    if (t < 1) base(phR, phR + 2 * Math.PI * (1 - t), arcCls, arcDash);
  } else base(phR, phR + 2 * Math.PI, arcCls, arcDash);
  if (t > 0) {   // 扇形的边和弧
    var Ae = geoAt(Vs, Lr, g0 + sw), fanArc = fan.slice(1);
    svgEl(parent, 'path', { d: geoPath(fanArc) }, arcCls); S.curves.push(fanArc);
    geoLine(parent, Vs, Ae, edge); geoSeg(S, Vs, Ae);
    arcMid = geoAt(Vs, Lr, g0 + sw / 2);
  }
  geoLine(parent, Vs, Ps, hl === 'slant' ? 'bd-main bd-observe nm-focus' : edge); geoSeg(S, Vs, Ps);
  // 底面半径 r 和圆心 O
  geoLine(parent, Os, Ps, 'bd-aux bd-guide bd-dash'); geoSeg(S, Os, Ps);
  geoDot(parent, Os);
  geoReserve(S, Os, 9);
  if (t > 0.999) { geoArc(parent, Vs, g0, sAng, 44, 'bd-ink bd-thin'); geoRing(S, Vs, 44, g0, sAng); }
  if (labels) {
    geoName(parent, S, Os, 'O', 270, 14);
    geoAlong(parent, S, Os, Ps, 'r', 270);
    geoAlong(parent, S, Vs, PL, 'l', geoDir(Vs, PL) - 90);
    if (t > 0.999) {
      geoName(parent, S, arcMid, '2πr', g0 + sAng / 2, 10);
      geoAngleName(parent, S, Vs, 44, g0, sAng, Math.round(sAng) + '°');
    }
  }
  return { apex: Vs, center: Os, P: Ps, arcMid: arcMid, angle: sAng, lateral: Math.PI * r * l, total: Math.PI * r * (r + l) };
}

/* ---------- 概率 ---------- */
var GEO_SPIN = { '红': 'nm-spin-red', '黄': 'nm-spin-yellow', '绿': 'nm-spin-green', '蓝': 'nm-spin-blue' };
// 转盘（图25.1-2）：(x, y) 是转盘中心。指针固定朝上，转盘转动。
// opts：sectors（[{ color, share, label }]，从指针处起顺时针排；color 取 '红' '黄' '绿' '蓝'（教材的纸色）或 'cat-1'…'cat-6'，share 是份数，默认 1；
// label 写在扇形里，默认是 color 的字），默认是教材的 7 等份红绿黄转盘；radius（默认 220），angle（转盘顺时针转过的角，度；默认让指针指在第一个扇形正中），
// highlight（扇形序号数组，或颜色 / 标签字：这些扇形保持原色，其余变淡），labels（默认 true）。
// 指针墨色、白边，在任何颜色的扇形上都醒目。指针指向两个扇形的交线时，当作指向右边（顺时针一侧）的扇形。
// 返回 { center, tip（指针尖）, index（指针所指扇形的序号）, label, color, p（高亮扇形占的比例）}。
function spinner(parent, x, y, opts) {
  opts = opts || {};
  var R = opts.radius || 220, sec = opts.sectors || ['红', '绿', '黄', '红', '黄', '红', '绿'].map(function (c) { return { color: c }; });
  var total = 0, O = [x, y];
  sec.forEach(function (s) { total += s.share == null ? 1 : s.share; });
  total = total || 1;
  var rot = opts.angle == null ? -((sec[0] && sec[0].share != null ? sec[0].share : 1) / total * 180) : opts.angle;
  var hl = opts.highlight, on = sec.map(function (s, i) {
    if (hl == null) return false;
    if (Array.isArray(hl)) return hl.indexOf(i) >= 0;
    return s.color === hl || s.label === hl;
  });
  var acc = 0, idx = 0, p = 0, pointer = geoMod(-rot), lab = [];
  sec.forEach(function (s, i) {
    var w = (s.share == null ? 1 : s.share) / total * 360, d0 = 90 - rot - acc / total * 360, d1 = d0 - w;   // 顺时针排：方向递减
    var cls = GEO_SPIN[s.color] || ('bd-fill-' + (s.color || 'cat-' + (i % 6 + 1)));
    var A0 = geoAt(O, R, d0), A1 = geoAt(O, R, d1);
    var d = w > 359.5 ? 'M' + (x - R) + ',' + y + 'a' + R + ',' + R + ' 0 1 0 ' + 2 * R + ',0a' + R + ',' + R + ' 0 1 0 ' + -2 * R + ',0Z'
      : 'M' + x + ',' + y + 'L' + A0[0].toFixed(1) + ',' + A0[1].toFixed(1) + 'A' + R + ',' + R + ' 0 ' + (w > 180 ? 1 : 0) + ' 1 ' + A1[0].toFixed(1) + ',' + A1[1].toFixed(1) + 'Z';
    if (w > 1e-9) svgEl(parent, 'path', { d: d, style: 'stroke: var(--ink); stroke-width: 2px; stroke-linejoin: round' }, cls + (hl != null && !on[i] ? ' nm-spin-off' : ''));   // 有高亮时其余扇形变淡
    var from = acc / total * 360, to = (acc + (s.share == null ? 1 : s.share)) / total * 360;
    if (pointer >= from - 1e-6 && pointer < to - 1e-6) idx = i;   // 交线上取顺时针一侧
    if (on[i]) p += (s.share == null ? 1 : s.share) / total;
    lab.push([geoAt(O, R * 0.64, (d0 + d1) / 2), s.label != null ? s.label : s.color || '', w, on[i], d0, w]);
    acc += s.share == null ? 1 : s.share;
  });
  svgEl(parent, 'circle', { cx: x, cy: y, r: R }, 'bd-ink');
  if (opts.labels !== false) lab.forEach(function (q) {   // 扇形里的字避开指针：挪到扇形里指针的一侧
    if (!q[1] || q[2] * GEO_RAD * R * 0.64 <= 40) return;
    var mid = q[4] - q[5] / 2, pos = q[0];
    [0, 0.3, -0.3, 0.38, -0.38].concat(q[5] > 359 ? [0.5] : []).some(function (f) {
      pos = geoAt(O, R * 0.64, mid + q[5] * f);
      return !(Math.abs(pos[0] - x) < 48 && pos[1] < y + 20);
    });
    svgEl(parent, 'text', { x: pos[0].toFixed(1), y: (pos[1] + 11).toFixed(1), 'text-anchor': 'middle' }, 'bd-label nm-flat', q[1]);
  });
  // 指针：细长箭头，墨色、白边；中心轴钉
  var tip = [x, y - R * 0.8], wd = Math.max(8, R * 0.05);
  svgEl(parent, 'path', { d: geoPath([tip, [x + wd * 1.6, y - R * 0.8 + wd * 4], [x + wd * 0.45, y - R * 0.8 + wd * 3.4], [x + wd * 0.45, y], [x - wd * 0.45, y], [x - wd * 0.45, y - R * 0.8 + wd * 3.4], [x - wd * 1.6, y - R * 0.8 + wd * 4]], true) }, 'nm-needle');
  svgEl(parent, 'circle', { cx: x, cy: y, r: wd * 1.3 }, 'nm-hub');
  var s = sec[idx] || {};
  return { center: O, tip: tip, index: idx, label: s.label != null ? s.label : s.color || '', color: s.color || '', p: p };
}

// 树状图（图25.2-1）：(x, y) 是图框左上角。每一步的结果都和上一步的每个结果配成一枝，从上往下一层一层展开，叶子下面竖着列出全部结果。
// opts：levels（每层的结果名数组，默认教材甲、乙、丙三个口袋 [['A', 'B'], ['C', 'D', 'E'], ['H', 'I']]），names（层名，如 ['甲', '乙', '丙']，写在左边），
// w（默认 1200），row（层距，默认 150），list（默认 true，叶子下面列出结果），highlight（结果数组，每个写成各层名连起来的字符串如 'ACH'，或函数 (结果数组) → 真假：
// 这些结果的枝用焦点色，叶子和结果列铺荧光黄底），labels（默认 true；false 时结点字母、结果列表和荧光黄底都不画，只留枝）。
// 相邻结果最多相隔 160，图比 w 窄时居中。只有一层时从顶上一个树根点分出各枝。
// 返回 { total（结果总数）, count（高亮的结果数）, p（count / total）, outcomes（[['A', 'C', 'H'], …]）, top（第一层第一个结果的位置）}。
function probabilityTree(parent, x, y, opts) {
  opts = opts || {};
  var lv = opts.levels || [['A', 'B'], ['C', 'D', 'E'], ['H', 'I']], names = opts.names || [], W = opts.w || 1200, row = opts.row || 150;
  var left = names.length ? 72 : 0, outs = [[]], labels = opts.labels !== false, list = opts.list !== false && labels;
  lv.forEach(function (opts2) { var nx = []; outs.forEach(function (o) { opts2.forEach(function (v) { nx.push(o.concat([v])); }); }); outs = nx; });
  var total = outs.length, gap = Math.min(160, (W - left) / Math.max(1, total)), x0 = x + left + (W - left - gap * total) / 2, hl = opts.highlight;
  var root = lv.length === 1, y0 = y + 24 + (root ? row : 0), last = y0 + (lv.length - 1) * row, listY = last + 84;
  var on = outs.map(function (o) {
    if (typeof hl === 'function') return !!hl(o);
    return Array.isArray(hl) ? hl.indexOf(o.join('')) >= 0 : false;
  });
  // 第 k 层的结点：前 k + 1 步相同的结果合成一个，横坐标取它下面叶子的中点
  var levels = lv.map(function (opts2, k) {
    var nodes = [], per = 1;
    for (var j = k + 1; j < lv.length; j++) per *= lv[j].length;
    for (var i = 0; i < total; i += per) nodes.push({ x: x0 + gap * (i + per / 2), y: y0 + k * row, text: outs[i][k], lit: on.slice(i, i + per).some(Boolean) });
    return nodes;
  });
  // 高亮的结果：叶子和它那一列结果铺荧光黄底
  if (labels) outs.forEach(function (o, i) {
    if (!on[i]) return;
    var cx = x0 + gap * (i + 0.5), top = last - 34, bottom = list ? listY + (lv.length - 1) * 44 + 16 : top + 52;
    svgEl(parent, 'rect', { x: (cx - Math.min(28, gap / 2 - 2)).toFixed(1), y: top, width: (Math.min(56, gap - 4)).toFixed(1), height: bottom - top, rx: 8 }, 'nm-tree-lit');
  });
  var lit = function (a, b) { return a && b ? 'bd-main bd-observe' : 'bd-aux bd-subject'; };
  if (root) {   // 一层：树根点分出各枝
    var rp = [x0 + gap * total / 2, y + 24];
    geoDot(parent, rp);
    levels[0].forEach(function (nd) { geoLine(parent, [rp[0], rp[1] + 10], [nd.x, nd.y - 30], lit(nd.lit, true)); });
  }
  levels.forEach(function (nodes, k) {
    if (k === 0) return;
    var per = nodes.length / levels[k - 1].length;
    nodes.forEach(function (nd, i) {
      var pa = levels[k - 1][Math.floor(i / per)];
      geoLine(parent, [pa.x, pa.y + 24], [nd.x, nd.y - 30], lit(nd.lit, pa.lit));
    });
  });
  levels.forEach(function (nodes, k) {
    if (names[k]) svgEl(parent, 'text', { x: x, y: y0 + k * row + 11 }, 'bd-label nm-flat nm-tree-level', names[k]);
    if (labels) nodes.forEach(function (nd) { svgEl(parent, 'text', { x: nd.x.toFixed(1), y: nd.y + 11, 'text-anchor': 'middle' }, 'bd-label nm-flat nm-tree-node', nd.text); });
  });
  if (list) outs.forEach(function (o, i) {   // 叶子下面竖着列出每个结果
    o.forEach(function (v, k) { svgEl(parent, 'text', { x: (x0 + gap * (i + 0.5)).toFixed(1), y: listY + k * 44, 'text-anchor': 'middle' }, 'bd-label nm-flat nm-tree-node', v); });
  });
  var count = on.filter(Boolean).length;
  return { total: total, count: count, p: count / total, outcomes: outs, top: [levels[0][0].x, levels[0][0].y] };
}
