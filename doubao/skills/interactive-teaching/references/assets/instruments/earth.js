/* 器材 · 地球运动示意：lightingDiagram（教材样式光照图，侧视、极点俯视），sunPath（地平圈上的太阳视运动）。
 * 只画经纬网、不画海陆，不依赖 d3。依赖 components.js 的 svgEl、textWidth。直射点纬度用 geo.js 的 sunLat(月, 日) 算好再传进来。 */

var EARTH_TILT = 23 + 26 / 60;   // 黄赤交角 23°26′：回归线纬度；极圈纬度 66°34′ = 90° − 23°26′
var EARTH_LINES = [
  ['北极圈', 90 - EARTH_TILT, 'polar'], ['北回归线', EARTH_TILT, 'tropics'], ['赤道', 0, 'equator'],
  ['南回归线', -EARTH_TILT, 'tropics'], ['南极圈', EARTH_TILT - 90, 'polar'],
];
// 五带：从北到南，[名称, 北界, 南界, 色名]
var EARTH_ZONES = [
  ['北寒带', 90, 90 - EARTH_TILT, 'cold'], ['北温带', 90 - EARTH_TILT, EARTH_TILT, 'mild'], ['热带', EARTH_TILT, -EARTH_TILT, 'hot'],
  ['南温带', -EARTH_TILT, EARTH_TILT - 90, 'mild'], ['南寒带', EARTH_TILT - 90, -90, 'cold'],
];
var EARTH_RAD = Math.PI / 180;

// 角度写成「度°分′」，按分四舍五入：23.4333 → 23°26′，43.1333 → 43°08′；整度写「90°」
function earthDeg(v) {
  var m = Math.round(Math.abs(v) * 60), d = Math.floor(m / 60);
  m -= d * 60;
  return (v < 0 && (d || m) ? '−' : '') + d + '°' + (m ? (m < 10 ? '0' : '') + m + '′' : '');
}
// 昼长（时）：cos H0 = −tanφ·tanδ；极昼 24，极夜 0
function earthDayLength(lat, sunLat) {
  var c = -Math.tan(lat * EARTH_RAD) * Math.tan(sunLat * EARTH_RAD);
  if (Math.abs(lat) >= 90) c = lat * sunLat > 0 ? -2 : lat * sunLat < 0 ? 2 : 0;
  return c <= -1 ? 24 : c >= 1 ? 0 : 2 * Math.acos(c) / EARTH_RAD / 15;
}
function earthHours(h) { var m = Math.round(h * 60), hh = Math.floor(m / 60); m -= hh * 60; return (hh < 10 ? '0' : '') + hh + '时' + (m < 10 ? '0' : '') + m + '分'; }
function earthNoon(lat, sunLat) { return 90 - Math.abs(lat - sunLat); }

function v3dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function v3cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
function v3norm(a) { var l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
function v3add(a, b, k) { return [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k]; }
function earthPts(list) { return list.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' '); }

// 光照图的地球模型。屏幕坐标 x 向右、y 向上、z 指向观众，地球半径 1。
// 侧视：太阳光从右边水平射来（S = +x），晨昏线是过球心的竖直线；地轴向太阳一侧倾斜 sunLat，再向观众倾斜 tilt。
// 俯视：从北极（或南极）上空看，太阳在右边，光线与赤道面夹角 sunLat。
function earthModel(sunLat, view, tilt) {
  var d = sunLat * EARTH_RAD, e = tilt * EARTH_RAD, N, S;
  if (view === 'north') { N = [0, 0, 1]; S = [Math.cos(d), 0, Math.sin(d)]; }
  else if (view === 'south') { N = [0, 0, -1]; S = [Math.cos(d), 0, -Math.sin(d)]; }
  else { S = [1, 0, 0]; N = [Math.sin(d), Math.cos(d) * Math.cos(e), Math.cos(d) * Math.sin(e)]; }
  var E0 = v3norm(v3add(S, N, -v3dot(S, N)));   // 正午经线方向
  var W3 = v3cross(N, E0);
  return {
    N: N, S: S,
    // 纬度 lat、时角 h（正午 0，度）处的点
    at: function (lat, h) {
      var p = lat * EARTH_RAD, t = h * EARTH_RAD, c = Math.cos(p);
      return [c * Math.cos(t) * E0[0] + c * Math.sin(t) * W3[0] + Math.sin(p) * N[0],
        c * Math.cos(t) * E0[1] + c * Math.sin(t) * W3[1] + Math.sin(p) * N[1],
        c * Math.cos(t) * E0[2] + c * Math.sin(t) * W3[2] + Math.sin(p) * N[2]];
    },
    facing: Math.atan2(W3[2], E0[2]) / EARTH_RAD,   // 正对观众的时角
  };
}

// 球面上 {P · n ≥ c} 这块在正面的投影轮廓（屏幕坐标），用来填夜半球（n = −S, c = 0）和纬度带（n = N, c = sin 纬度）。
// 返回 SVG 路径（填色要用 evenodd：整块朝后时是外圆减椭圆）；整块在背面时返回 ''。
function earthCap(n, c, cx, cy, r) {
  var scr = function (p) { return [cx + r * p[0], cy - r * p[1]]; };
  var disk = 'M' + (cx - r) + ' ' + cy + 'a' + r + ' ' + r + ' 0 1 0 ' + 2 * r + ' 0a' + r + ' ' + r + ' 0 1 0 ' + -2 * r + ' 0Z';
  var rho = Math.sqrt(Math.max(0, 1 - c * c)), u = v3norm(Math.abs(n[2]) < 0.9 ? v3cross(n, [0, 0, 1]) : v3cross(n, [1, 0, 0])), v = v3cross(n, u);
  var K = 720, B = [];
  for (var i = 0; i < K; i++) { var t = 2 * Math.PI * i / K; B.push(v3add(v3add(v3add([0, 0, 0], n, c), u, rho * Math.cos(t)), v, rho * Math.sin(t))); }
  var front = B.filter(function (p) { return p[2] >= 0; }).length;
  if (rho < 1e-6 || front === 0) return n[2] > 0 || (rho < 1e-6 && c < 0) ? disk : '';
  if (front === K) {
    var ell = 'M' + earthPts(B.map(scr)).replace(/ /g, 'L') + 'Z';
    return n[2] > 0 ? ell : disk + ell;
  }
  var s0 = B.findIndex(function (p, k) { return p[2] < 0 && B[(k + 1) % K][2] >= 0; });
  var arc = [], k = (s0 + 1) % K;
  var cross = function (a, b) { var f = a[2] / (a[2] - b[2]); return v3norm(v3add(a, [b[0] - a[0], b[1] - a[1], b[2] - a[2]], f)); };
  arc.push(cross(B[s0], B[k]));
  while (B[k][2] >= 0) { arc.push(B[k]); k = (k + 1) % K; }
  arc.push(cross(B[(k + K - 1) % K], B[k]));
  // 沿球的轮廓从弧的终点回到起点，走 {P · n ≥ c} 那一侧
  var a1 = Math.atan2(arc[arc.length - 1][1], arc[arc.length - 1][0]), a0 = Math.atan2(arc[0][1], arc[0][0]);
  var span = function (dir) { var d = (a0 - a1) * dir; while (d < 0) d += 2 * Math.PI; return d; };
  var dir = 1, mid = a1 + span(1) / 2;
  if (Math.cos(mid) * n[0] + Math.sin(mid) * n[1] < c) dir = -1;
  var sp = span(dir), steps = Math.max(2, Math.ceil(sp / (2 * EARTH_RAD)));
  for (var j = 1; j < steps; j++) { var a = a1 + dir * sp * j / steps; arc.push([Math.cos(a), Math.sin(a), 0]); }
  return 'M' + earthPts(arc.map(scr)).replace(/ /g, 'L') + 'Z';
}

// 圆（纬线、经线、晨昏线）按 cls(p) 分段：返回 [{ cls, pts }]，相邻段共用端点
function earthRuns(points, cls, closed) {
  var runs = [], cur = null;
  points.forEach(function (p, i) {
    var c = cls(p);
    if (!cur || cur.cls !== c) { if (cur) cur.pts.push(p); cur = { cls: c, pts: i && cur ? [points[i - 1], p] : [p] }; runs.push(cur); }
    else cur.pts.push(p);
  });
  if (closed && runs.length > 1 && runs[0].cls === runs[runs.length - 1].cls) { var last = runs.pop(); runs[0].pts = last.pts.concat(runs[0].pts); }
  else if (closed && runs.length === 1) runs[0].pts.push(points[0]);
  return runs;
}

// 教材样式光照图：浅蓝地球只画经纬网，夜半球深一档，晨昏线、直射点、平行的太阳光线。照人教版选择性必修 1 图 1.6、1.10、1.16、1.18。
// (x, y) 是球心。
// opts = { r（半径，默认 300）, sunLat（直射点纬度，北正南负，默认 0；夏至传 EARTH_TILT）, view（'side' 侧视，默认；'north' / 'south' 北极、南极上空俯视）,
//          tilt（侧视时观众在赤道面以上的角度，默认 0：纬线是直线，同图 1.6；15 左右时纬线成椭圆，同图 1.16）,
//          graticule（经线间隔度数，默认 30，0 不画）, parallels（另画纬线的间隔度数，默认 0；画了就在纬线上写度数，同图 1.16）,
//          lines（要画的纬线：'equator'、'tropics'、'polar'，默认三种都画；回归线、极圈画虚线）, labels（true 时写纬线名称、南北极、晨昏线，默认 true）,
//          rays（画太阳光线，默认 true；俯视时从右边射来）, night（画夜半球，默认 true；有 zones 时默认 false）,
//          axis（侧视时画地轴：从北极向外延长，顶端画自转方向小箭头，同图 1.10；默认 false）,
//          dayArcs（纬度数组：画这几条纬线的昼弧和夜弧，背面一半画虚线）,
//          dayLength（true 或纬度数组：在这几条纬线左端的延长线上写昼长，如「14时51分」；true 时取 dayArcs 的纬度）,
//          noonAngle（true 或纬度数组：太阳光线射到这几条纬线的正午位置，旁边写正午太阳高度；true 时取南北极、极圈、回归线、赤道）,
//          zones（true 时给五带填色、写名称，同图 1.18）, highlight（名称数组：纬线或五带名，如 ['北回归线', '热带']：纬线引出焦点色，五带只保留这几带的填色） }
// 俯视时另画地球自转方向（北极上空逆时针、南极上空顺时针）和晨线、昏线的名称。
// 返回 { center, r, sun（直射点 [x, y]，在背面时不返回）, north / south（极点，在背面时不返回）, project(lat, h)（时角 h，正午为 0；背面返回 null）, parts（{ 名称: { el } }：纬线、五带、夜半球、太阳光线、直射点、地轴、「昼弧<纬度>」）}。
function lightingDiagram(parent, x, y, opts) {
  opts = opts || {};
  var r = opts.r || 300, d = Math.max(-89, Math.min(89, +opts.sunLat || 0)), view = opts.view === 'north' || opts.view === 'south' ? opts.view : 'side';
  var side = view === 'side', tilt = side ? Math.max(-60, Math.min(60, +opts.tilt || 0)) : 0;
  var M = earthModel(d, view, tilt), hl = opts.highlight || [], labels = opts.labels !== false;
  var scr = function (p) { return [x + r * p[0], y - r * p[1]]; };
  var g = svgEl(parent, 'g', {}, 'bd-ge-light'), parts = {}, els = {};
  // parts[名称].el 是这一部分的组（不可枚举，返回值可以 JSON 化）
  var part = function (name) { els[name] = svgEl(g, 'g', { 'data-part': name }); parts[name] = Object.defineProperty({}, 'el', { value: els[name] }); return els[name]; };
  svgEl(g, 'circle', { cx: x, cy: y, r: r }, 'bd-ge-day');
  // 五带：从南往北依次铺 {纬度 ≥ 南界}，后铺的盖住先铺的；highlight 里有五带名时，其余几带不填色
  var zoneHl = EARTH_ZONES.some(function (z) { return hl.indexOf(z[0]) >= 0; });
  if (opts.zones) {
    EARTH_ZONES.slice().reverse().forEach(function (z) {
      var dpath = earthCap(M.N, Math.sin(z[2] * EARTH_RAD), x, y, r);
      var zg = part(z[0]), fill = zoneHl && hl.indexOf(z[0]) < 0 ? 'var(--ge-day)' : 'var(--ge-zone-' + z[3] + ')';
      if (dpath) svgEl(zg, 'path', { d: dpath, 'fill-rule': 'evenodd', style: 'fill: ' + fill });
    });
  }
  var night = opts.night == null ? !opts.zones : !!opts.night;
  if (night) {
    var np = earthCap([-M.S[0], -M.S[1], -M.S[2]], 0, x, y, r);
    if (np) svgEl(part('夜半球'), 'path', { d: np, 'fill-rule': 'evenodd' }, 'bd-ge-night');
  }
  // 经纬线：只画正面。经线间隔小于 30° 时，除每 90° 一条外都停在 80°，不让极点挤成一团
  var circle = function (fn, n) { var a = []; for (var i = 0; i < n; i++) a.push(fn(360 * i / n)); return a; };
  var frontRuns = function (pts) { return earthRuns(pts, function (p) { return p[2] >= 0; }, true).filter(function (q) { return q.cls; }); };
  var grid = svgEl(g, 'g', {});
  var step = opts.graticule == null ? 30 : +opts.graticule;
  if (step > 0) for (var h = 0; h < 180; h += step) {
    var cut = step < 30 && h % 90 ? 80 : 90, mer = [];
    for (var t = 0; t < 360; t++) mer.push({ p: M.at(t <= 180 ? 90 - t : t - 270, t <= 180 ? h : h + 180), lat: t <= 180 ? 90 - t : t - 270 });
    earthRuns(mer, function (m) { return m.p[2] >= 0 && Math.abs(m.lat) <= cut; }, true).forEach(function (q) {
      if (q.cls) svgEl(grid, 'polyline', { points: earthPts(q.pts.map(function (m) { return scr(m.p); })) }, 'bd-ge-grid');
    });
  }
  var pstep = +opts.parallels || 0, pfirst = -Math.floor(89.99 / (pstep || 1)) * pstep;   // 纬线取间隔的整数倍：间隔 20 时画 ±20、±40、±60、±80
  if (pstep > 0) for (var la = pfirst; la < 90; la += pstep) {
    frontRuns(circle(function (t) { return M.at(la, t); }, 360)).forEach(function (q) { svgEl(grid, 'polyline', { points: earthPts(q.pts.map(scr)) }, 'bd-ge-grid'); });
  }
  // 重要纬线：赤道实线，回归线、极圈虚线；名称在后面写
  var want = opts.lines || ['equator', 'tropics', 'polar'];
  var lineEnds = {};
  EARTH_LINES.forEach(function (l) {
    if (want.indexOf(l[2]) < 0) return;
    var lg = part(l[0]), focus = hl.indexOf(l[0]) >= 0;
    var runs = frontRuns(circle(function (t) { return M.at(l[1], t); }, 720));
    runs.forEach(function (q) {
      svgEl(lg, 'polyline', { points: earthPts(q.pts.map(scr)) }, (focus ? 'bd-main bd-observe' : 'bd-ge-line') + (l[2] === 'equator' ? '' : ' bd-dash'));
    });
    if (!runs.length) return;
    var pts = runs[0].pts.map(scr), left = pts[0], right = pts[pts.length - 1];
    if (left[0] > right[0]) { var tmp = left; left = right; right = tmp; pts.reverse(); }
    lineEnds[l[0]] = { left: left, right: right, pts: pts, p3: runs[0].pts[0][0] > runs[0].pts[runs[0].pts.length - 1][0] ? runs[0].pts.slice().reverse() : runs[0].pts };
  });
  // 昼弧、夜弧
  (opts.dayArcs || []).forEach(function (lat) {
    var ag = part('昼弧' + lat);
    earthRuns(circle(function (t) { return M.at(lat, t); }, 720), function (p) { return (v3dot(p, M.S) >= 0 ? 'day' : 'night') + (p[2] >= 0 ? '' : '-back'); }, true).forEach(function (q) {
      var back = /back/.test(q.cls), day = q.cls.startsWith('day');
      svgEl(ag, 'polyline', { points: earthPts(q.pts.map(scr)) }, 'bd-ge-arc-' + (day ? 'day' : 'night') + (back ? ' bd-ge-back bd-dash' : ''));
    });
  });
  // 晨昏线
  var tu = v3norm(v3cross(M.S, [0, 0, 1])), tw = v3cross(M.S, tu);
  if (night) frontRuns(circle(function (t) { var a = t * EARTH_RAD; return v3add(v3add([0, 0, 0], tu, Math.cos(a)), tw, Math.sin(a)); }, 360))
    .forEach(function (q) { svgEl(els['夜半球'] || g, 'polyline', { points: earthPts(q.pts.map(scr)) }, 'bd-ink bd-thin'); });
  svgEl(g, 'circle', { cx: x, cy: y, r: r }, 'bd-ink');
  var out = { center: [x, y], r: r, parts: parts, project: function (lat, hh) { var p = M.at(lat, hh); return p[2] >= -1e-9 ? scr(p) : null; } };
  var sun = M.S[2] >= -1e-9 ? scr(M.S) : null;
  var arrow = function (pg, tip, dir, cls) {   // 实心箭头，尖在 tip，指向 dir
    var l = Math.hypot(dir[0], dir[1]) || 1, ux = dir[0] / l, uy = dir[1] / l;
    svgEl(pg, 'polygon', { points: earthPts([tip, [tip[0] - 24 * ux + 10 * uy, tip[1] - 24 * uy - 10 * ux], [tip[0] - 24 * ux - 10 * uy, tip[1] - 24 * uy + 10 * ux]]) }, cls || 'bd-dot-observe');
  };
  // 太阳光线：从右边水平射来。侧视时 noonAngle 的光线射到各纬线的正午点，写正午太阳高度；
  // tilt 为 0 时正午点就在球的轮廓上，在那里画地面切线和光线与切线的夹角弧；tilt 不为 0 时只写度数，不画夹角弧
  var rayLen = Math.max(160, r * 0.6), x1 = x + r + rayLen;
  if (opts.rays !== false) {
    var rg = part('太阳光线');
    var noonList = side && (opts.noonAngle === true ? [90, 90 - EARTH_TILT, EARTH_TILT, 0, -EARTH_TILT, EARTH_TILT - 90, -90] : Array.isArray(opts.noonAngle) ? opts.noonAngle : null);
    var rays = noonList ? noonList.filter(function (lat) { return earthNoon(lat, d) >= -1e-9; }).map(function (lat) {
      var p = M.at(lat, 0), q = scr(p);
      // 正午点在背面时，光线画到轮廓上为止
      return { lat: lat, yy: q[1], xe: p[2] >= -1e-6 ? q[0] : x + Math.sqrt(Math.max(0, r * r - (q[1] - y) * (q[1] - y))), limb: Math.abs(tilt) < 1e-6 || p[2] < -1e-6 };
    }) : [-0.88, -0.6, -0.3, 0, 0.3, 0.6, 0.88].map(function (s) { return { yy: y - r * s, xe: x + r * Math.sqrt(1 - s * s), sub: s === 0 }; });
    rays.forEach(function (ry) {
      var yy = ry.yy, xe = ry.xe;
      svgEl(rg, 'line', { x1: x1, y1: yy, x2: xe + 22, y2: yy }, 'bd-main bd-observe');
      arrow(rg, [xe + 2, yy], [-1, 0]);
      var H = ry.lat == null ? null : earthNoon(ry.lat, d);
      // 直射：光线与地面垂直，画直角记号（直射点总在轮廓最右点，那里的切线竖直）
      if ((ry.sub && side) || (H != null && H > 89.99)) {
        var q = 22;
        svgEl(rg, 'polyline', { points: earthPts([[xe, yy - q], [xe + q, yy - q], [xe + q, yy]]) }, 'bd-ink bd-thin');
      } else if (H != null && H > 0.01 && Math.abs(tilt) < 1e-6) {
        // 轮廓上的点：切线垂直于半径；取指向太阳一侧（x 增大）的方向
        var th = Math.atan2(y - yy, xe - x), tx = Math.abs(Math.sin(th)), ty = Math.sin(th) > 0 ? Math.cos(th) : -Math.cos(th);
        svgEl(rg, 'line', { x1: xe - 24 * tx, y1: yy - 24 * ty, x2: xe + 72 * tx, y2: yy + 72 * ty }, 'bd-ink bd-thin');
        var ra = 40, a1 = Math.atan2(ty, tx);
        svgEl(rg, 'path', { d: 'M' + (xe + ra).toFixed(1) + ' ' + yy.toFixed(1) + 'A' + ra + ' ' + ra + ' 0 0 ' + (a1 > 0 ? 1 : 0) + ' ' + (xe + ra * Math.cos(a1)).toFixed(1) + ' ' + (yy + ra * Math.sin(a1)).toFixed(1) }, 'bd-ink bd-thin');
        ry.below = a1 > 0;
      }
      if (H == null) return;
      // 度数写在光线旁边：有夹角弧时写在弧那一侧，否则写在光线上方
      var lx = Math.max(xe + 30, x + r + 24), ly = ry.below ? yy + 40 : yy - 14;
      if (H > 89.99) { lx = xe + 34; ly = yy - 14; }
      svgEl(rg, 'text', { x: lx, y: ly }, 'bd-label bd-tick', earthDeg(H));
    });
    // 「太阳光线」竖排在光线尾端右边
    '太阳光线'.split('').forEach(function (ch, i) { svgEl(rg, 'text', { x: x1 + 40, y: y - 90 + i * 64, 'text-anchor': 'middle' }, 'bd-label', ch); });
  }
  if (sun && (night || opts.rays !== false)) {
    out.sun = sun;
    svgEl(part('直射点'), 'circle', { cx: sun[0], cy: sun[1], r: 10 }, 'bd-dot-observe');
  }
  // 地轴（侧视，同图 1.10）：画出球外的一段，北极上方画自转方向（从北极上空看逆时针）
  var axisLen = 1.22;
  if (side && opts.axis) {
    var ag = part('地轴');
    // 北极在背面时（tilt 为负），轴在球后面的一段被挡住
    var seg = [];
    for (var i = 0; i <= 40; i++) { var k = 1 + (axisLen - 1) * i / 40, p = [M.N[0] * k, M.N[1] * k, M.N[2] * k]; if (M.N[2] >= 0 || Math.hypot(p[0], p[1]) >= 1) seg.push(scr(p)); }
    if (seg.length > 1) svgEl(ag, 'polyline', { points: earthPts(seg) }, 'bd-ink bd-thin');
    var u = v3norm(v3cross(M.N, [1, 0, 0])), w = v3cross(M.N, u), c = [M.N[0] * 1.13, M.N[1] * 1.13, M.N[2] * 1.13], rho = 0.075, ring = [];
    for (var a = 0; a <= 290; a += 5) { var tt = (a + 200) * EARTH_RAD; ring.push(scr(v3add(v3add(c, u, rho * Math.cos(tt)), w, rho * Math.sin(tt)))); }
    svgEl(ag, 'polyline', { points: earthPts(ring.slice(0, -2)) }, 'bd-ink bd-thin');
    var e1 = ring[ring.length - 1], e0 = ring[ring.length - 3];
    arrow(ag, e1, [e1[0] - e0[0], e1[1] - e0[1]], 'bd-ge-ink-fill');
  }
  // 南北极：五带图不画极点圆点（寒带名称写在那里）；名称在顶上或底下正中时，那一端不写晨昏线
  var poleMid = {};
  [['北极', 90, 'north'], ['南极', -90, 'south']].forEach(function (p) {
    var v = M.at(p[1], 0), s = scr(v);
    if (v[2] >= -1e-9) { out[p[2]] = s; if (!opts.zones) svgEl(g, 'circle', { cx: s[0], cy: s[1], r: 6 }, 'bd-dot-subject'); }
    if (side && Math.abs(M.N[0]) < 0.12) poleMid[p[1] > 0 ? 'top' : 'bottom'] = true;
    if (!labels) return;
    if (side) {
      var ax = [M.N[0] * (p[1] > 0 ? 1 : -1), M.N[1] * (p[1] > 0 ? 1 : -1)], al = Math.hypot(ax[0], ax[1]) || 1, rr = opts.axis && p[1] > 0 ? r * Math.max(1, axisLen * al) + 36 : r + 44;
      svgEl(g, 'text', { x: x + rr * ax[0] / al, y: y - rr * ax[1] / al + 11, 'text-anchor': 'middle' }, 'bd-label', p[0]);
    } else if (v[2] >= 0) svgEl(g, 'text', { x: s[0], y: s[1] + 44, 'text-anchor': 'middle' }, 'bd-label', p[0]);
  });
  // 晨昏线名称：侧视时晨昏线竖直过球心，名称竖排在上下两端外（同图 1.10）；俯视时两端分别是晨线、昏线
  if (labels && night) {
    var tl = els['夜半球'] || g;
    if (side) {
      '晨昏线'.split('').forEach(function (ch, i) {
        if (!poleMid.top) svgEl(tl, 'text', { x: x, y: y - r - 14 - (2 - i) * 30, 'text-anchor': 'middle' }, 'bd-label bd-ge-small', ch);
        if (!poleMid.bottom) svgEl(tl, 'text', { x: x, y: y + r + 38 + i * 30, 'text-anchor': 'middle' }, 'bd-label bd-ge-small', ch);
      });
    } else {
      // 北极上空看逆时针转：下端的点从夜进入昼，是晨线；南极上空看顺时针，反过来
      var morningBottom = view === 'north';
      svgEl(tl, 'text', { x: x, y: y - r - 16, 'text-anchor': 'middle' }, 'bd-label', morningBottom ? '昏线' : '晨线');
      svgEl(tl, 'text', { x: x, y: y + r + 44, 'text-anchor': 'middle' }, 'bd-label', morningBottom ? '晨线' : '昏线');
    }
  }
  // 俯视：自转方向画在球外左上方的一段圆弧上（北极上空逆时针，南极上空顺时针）
  if (!side) {
    var rot = svgEl(g, 'g', {}), R2 = r + 34, arc = [], ccw = view === 'north';
    for (var b2 = 0; b2 <= 40; b2++) { var an = (ccw ? 125 + b2 : 165 - b2) * EARTH_RAD; arc.push([x + R2 * Math.cos(an), y - R2 * Math.sin(an)]); }
    svgEl(rot, 'polyline', { points: earthPts(arc.slice(0, -3)) }, 'bd-main bd-subject');
    var f1 = arc[arc.length - 1], f0 = arc[arc.length - 4];
    arrow(rot, f1, [f1[0] - f0[0], f1[1] - f0[1]], 'bd-dot-subject');
  }
  // 纬线名称：侧视写在球面左半边、顺着线；整个名称要落在球内，出了球就沿线往里挪。度数写在纬线左端外面。
  // 俯视写在圆的最上方、压在线上（白边隔开虚线）
  var leftEnd = function (pts) { return pts.reduce(function (a, b) { return b[0] < a[0] ? b : a; }); };
  if (labels) EARTH_LINES.forEach(function (l) {
    var e = lineEnds[l[0]];
    if (!e) return;
    var lg = els[l[0]], pts = e.pts, hw = 14 * l[0].length + 4;
    if (side) {
      // 名称放在左半边、离轮廓远一些（z > 0.5）的地方，线在那里不太陡
      var k = -1, wantX = x - r * 0.52, zmax = Math.max.apply(null, e.p3.map(function (q) { return q[2]; }));
      pts.forEach(function (p, i) { if (e.p3[i][2] >= 0.5 * zmax && (k < 0 || Math.abs(p[0] - wantX) < Math.abs(pts[k][0] - wantX))) k = i; });
      if (k < 0) return;
      if (Math.abs(pts[k][0] - wantX) > 40) k = Math.round(pts.length * 0.35);   // 线短、够不到左半边时（夏至的北极圈）写在线的三分之一处，避开左端的度数
      var place = function (k) {
        var p0 = pts[Math.max(0, k - 6)], p1 = pts[Math.min(pts.length - 1, k + 6)], dx = p1[0] - p0[0], dy = p1[1] - p0[1];
        if (dx < 0) { dx = -dx; dy = -dy; }
        var dl = Math.hypot(dx, dy) || 1; dx /= dl; dy /= dl;
        var nx = dy, ny = -dx;   // 线上方的法向
        var inDisk = function (o) {   // 名称的四个角（沿线 ±hw，法向 o…o+28）都在球内
          return [[-hw, o], [hw, o], [-hw, o + 28], [hw, o + 28]].every(function (c) { return Math.hypot(pts[k][0] + dx * c[0] + nx * c[1] - x, pts[k][1] + dy * c[0] + ny * c[1] - y) < r - 6; });
        };
        var off = inDisk(8) ? 12 : inDisk(-36) ? -36 : null;
        return off == null ? null : { tx: pts[k][0] + nx * off, ty: pts[k][1] + ny * off, ang: Math.atan2(dy, dx) / EARTH_RAD };
      };
      var mid = Math.round(pts.length / 2), pl = place(k);
      for (var it = 0; !pl && it < pts.length; it++) { k += k < mid ? 1 : k > mid ? -1 : 0; pl = place(k); if (k === mid) break; }
      if (pl) svgEl(lg, 'text', { x: pl.tx, y: pl.ty, 'text-anchor': 'middle', transform: 'rotate(' + pl.ang.toFixed(1) + ' ' + pl.tx.toFixed(1) + ' ' + pl.ty.toFixed(1) + ')' }, 'bd-label bd-tick bd-ge-on', l[0]);
      if (!opts.dayLength) {
        // 度数：右半边的写在右边，其余右对齐写在左边；在顶上（贴近晨昏线）时再往左让开
        var le = leftEnd(pts), ux = le[0] - x, uy = le[1] - y, ul = Math.hypot(ux, uy) || 1, dxp = x + ux / ul * (r + 14);
        var anchor = ux > r * 0.2 ? 'start' : 'end';
        if (anchor === 'end' && Math.abs(ux) < r * 0.2) dxp = Math.min(dxp, x - 24);
        svgEl(lg, 'text', { x: dxp, y: y + uy / ul * (r + 14) + 10, 'text-anchor': anchor }, 'bd-label bd-tick', earthDeg(Math.abs(l[1])));
      }
    } else if (l[2] !== 'equator') {
      var top = pts.reduce(function (a, b) { return b[1] < a[1] ? b : a; });
      svgEl(lg, 'text', { x: top[0], y: top[1] + 10, 'text-anchor': 'middle' }, 'bd-label bd-tick', l[0]);
    }
  });
  // 纬线度数（parallels）：写在正对观众那条经线右边一点，同图 1.16
  if (labels && side && pstep > 0) for (la = pfirst; la < 90; la += pstep) {
    var pp = M.at(la, M.facing + 12);
    if (pp[2] < 0.2 || Math.abs(la) > 75 || EARTH_LINES.some(function (l) { return Math.abs(l[1] - la) < 1; })) continue;   // 极点附近不写
    var sp = scr(pp);
    svgEl(grid, 'text', { x: sp[0] + 6, y: sp[1] - 6 }, 'bd-label bd-tick bd-ge-on', Math.abs(la) + '°');
  }
  // 昼长：侧视时写在纬线左端（与球的轮廓相切处）的延长线上，同图 1.16。几条延长线互相平行（都垂直于地轴），
  // 名称挨得太近时，靠外的一条延长得更长，名称错开；最上面写「昼长」
  var dayList = opts.dayLength === true ? opts.dayArcs || [] : Array.isArray(opts.dayLength) ? opts.dayLength : [];
  var tags = [];
  var al2 = Math.hypot(M.N[0], M.N[1]) || 1, ux2 = -M.N[1] / al2, uy2 = -M.N[0] / al2;
  if (side) dayList.forEach(function (lat) {
    if (Math.abs(lat) > 89.9) return;
    var runs = frontRuns(circle(function (t) { return M.at(lat, t); }, 720));
    if (!runs.length) return;
    var left = leftEnd([].concat.apply([], runs.map(function (q) { return q.pts.map(scr); })));
    var ox = left[0] - x, oy = left[1] - y, bq = ox * ux2 + oy * uy2, R2 = (r + 24) * (r + 24);
    tags.push({ lat: lat, at: left, len: Math.max(72, -bq + Math.sqrt(Math.max(0, bq * bq - (ox * ox + oy * oy - R2)))), w: 120 });
  });
  // 先放内侧的：延长线向上斜时从下往上放，向下斜时从上往下放
  tags.sort(function (a, b) { return uy2 <= 0 ? b.at[1] - a.at[1] : a.at[1] - b.at[1]; });
  var boxOf = function (t) { var ex = t.at[0] + ux2 * t.len, ey = t.at[1] + uy2 * t.len; return [ex - 8 - t.w, ey - 20, ex - 8, ey + 16]; };
  var hit = function (a, b) { return a[0] < b[2] + 6 && b[0] < a[2] + 6 && a[1] < b[3] + 4 && b[1] < a[3] + 4; };
  tags.forEach(function (t, i) {
    for (var n = 0; n < 200 && tags.slice(0, i).some(function (o) { return hit(boxOf(t), boxOf(o)); }); n++) t.len += 4;
  });
  var topTag = null;
  tags.forEach(function (t) {
    var dg = els['昼弧' + t.lat] || part('昼长' + t.lat), ex = t.at[0] + ux2 * t.len, ey = t.at[1] + uy2 * t.len;
    svgEl(dg, 'line', { x1: t.at[0], y1: t.at[1], x2: ex, y2: ey }, 'bd-aux bd-guide');
    svgEl(dg, 'text', { x: ex - 8, y: ey + 10, 'text-anchor': 'end' }, 'bd-label bd-tick', earthHours(earthDayLength(t.lat, d)));
    if (!topTag || ey < topTag[1]) topTag = [ex, ey];
  });
  if (topTag && labels) svgEl(g, 'text', { x: topTag[0] - 8, y: topTag[1] - 30, 'text-anchor': 'end' }, 'bd-label', '昼长');
  // 五带名称：侧视时沿过球心的竖线找这一带看得见的一段，写在中间；俯视时写在环的最下方（纬线名称在最上方）。
  // 带太窄时换小一号字，仍写在带内
  if (opts.zones && labels) EARTH_ZONES.forEach(function (z) {
    var s, hgt;
    if (side) {
      var run = null, cur = null;
      for (var yy = -r + 1; yy < r; yy += 1) {
        var px = 0, py = -yy / r, pz = Math.sqrt(Math.max(0, 1 - py * py)), lat = Math.asin(Math.max(-1, Math.min(1, v3dot([px, py, pz], M.N)))) / EARTH_RAD;
        var inZ = lat <= z[1] + 1e-9 && lat >= z[2] - 1e-9;
        if (inZ) { if (!cur) cur = [yy, yy]; else cur[1] = yy; } else cur = null;
        if (cur && (!run || cur[1] - cur[0] > run[1] - run[0])) run = cur.slice();
      }
      if (!run) return;
      hgt = run[1] - run[0];
      s = [x, y + (run[0] + run[1]) / 2];
    } else {
      var sg = view === 'north' ? 1 : -1, a0 = Math.max(0, Math.min(z[1] * sg, z[2] * sg)), a1 = Math.max(z[1] * sg, z[2] * sg);
      if (a1 <= 0) return;
      var rIn = r * Math.cos(a1 * EARTH_RAD), rOut = r * Math.cos(a0 * EARTH_RAD);
      hgt = rOut - rIn;
      s = rIn > 1 ? [x, y + (rIn + rOut) / 2] : [x, y - rOut * 0.5];
    }
    var small = hgt < 48;
    svgEl(els[z[0]], 'text', { x: s[0], y: s[1] + (small ? 10 : 11), 'text-anchor': 'middle' }, small ? 'bd-label bd-ge-small bd-ge-on' : 'bd-label bd-ge-on', z[0]);
  });
  return out;
}

// 太阳视运动：地平圈（椭圆）上的半球天穹，几条日期的太阳路径、日出日落点和时刻、正午太阳高度。照人教版选择性必修 1 图 1.15。
// 斜二测：南北方向和铅垂方向按实长画（正午太阳在这个平面里，高度角不变形），东西方向压扁成 depth 倍，东在前（下）、西在后（上）；南在左、北在右。
// 路径在地平圈前面一半（上午）画实线，后面一半（下午）画虚线，各带一个方向箭头。
// (x, y) 是观测点（地平圈中心）。
// opts = { r（天穹半径，默认 380）, depth（地平圈的扁度，默认 0.24）, lat（地方纬度，默认 40）,
//          paths（[{ sunLat, name }]：几天的路径，默认夏至、春分秋分、冬至三条）, focus（突出第几条，0 起；其余淡出）,
//          hour（地方时，如 9.5：在 focus 那条（没有 focus 时第一条）路径上画此刻的太阳）, shadow（true 时在观测点画立杆和影子，要有 hour）,
//          labels（true 时写方位、日期、正午太阳高度、日出日落时刻和图名，默认 true）, title（图名，默认「日视太阳轨迹」，沿 focus 那条（没有 focus 时第一条）路径的下午一段写；false 不写）,
//          exactTimes（true 时日出日落时刻写到分；默认同教材，取整到半小时，如 4:30、7:30） }
// 日出日落时刻按 cos H0 = −tanφ·tanδ 算（不计大气折射）。极昼时路径是一整圈，极夜时不画路径。
// 在南极点、北极点（纬度 ±90°）上地平圈各方向都是同一个方位，太阳不升不落：不写方位和时刻，只写正午太阳高度；春分、秋分的路径和地平圈重合，不另画。
// 返回 { center, top（天穹顶点）, paths: [{ noon（正午太阳）, rise, set（日出、日落点；极昼极夜时没有）, altitude（正午太阳高度，度）, day（昼长，时）}],
//        sun（此刻的太阳，在地平线以下时没有）, shadow（影子末端）, project(高度角, 方位角)（方位角从正北顺时针，度）→ [x, y] }。
function sunPath(parent, x, y, opts) {
  opts = opts || {};
  var R = opts.r || 380, k = opts.depth == null ? 0.24 : +opts.depth, lat = Math.max(-90, Math.min(90, opts.lat == null ? 40 : +opts.lat));
  var paths = opts.paths || [{ sunLat: EARTH_TILT, name: '夏至' }, { sunLat: 0, name: '春分、秋分' }, { sunLat: -EARTH_TILT, name: '冬至' }];
  var labels = opts.labels !== false, f = lat * EARTH_RAD, pole = Math.abs(lat) > 89.99;
  var P = function (q) { return [x + R * q[0], y - R * q[2] + R * k * q[1]]; };   // q = [北, 东, 上]
  var sky = function (d, H) {
    var dd = d * EARTH_RAD, hh = H * EARTH_RAD;
    return [Math.cos(f) * Math.sin(dd) - Math.sin(f) * Math.cos(dd) * Math.cos(hh), -Math.cos(dd) * Math.sin(hh), Math.sin(f) * Math.sin(dd) + Math.cos(f) * Math.cos(dd) * Math.cos(hh)];
  };
  var g = svgEl(parent, 'g', {}, 'bd-ge-sunpath');
  var ky = R * Math.sqrt(1 + k * k), dome = [];   // 斜二测下半球的轮廓：竖直半轴 R·√(1 + depth²)
  for (var i = 0; i <= 180; i++) { var t = Math.PI + Math.PI * i / 180; dome.push([x + R * Math.cos(t), y + ky * Math.sin(t)]); }
  svgEl(g, 'ellipse', { cx: x, cy: y, rx: R, ry: R * k }, 'bd-ge-ground');
  svgEl(g, 'polyline', { points: earthPts(dome) }, 'bd-ge-line');
  var out = { center: [x, y], top: [x, y - ky], paths: [] };
  var main = opts.focus != null ? opts.focus : 0, noonTags = [], times = [], lines = [], disks = [], pms = [];
  paths.forEach(function (pd, idx) {
    var d = Math.max(-EARTH_TILT, Math.min(EARTH_TILT, +pd.sunLat || 0));
    var pg = svgEl(g, 'g', { 'data-part': pd.name || String(idx) }, opts.focus != null && opts.focus !== idx ? 'bd-dim' : null);
    var day = earthDayLength(lat, d), H0 = day * 7.5;   // 日出日落的时角，度
    var info = { altitude: earthNoon(lat, d), day: day };
    out.paths.push(info);
    if (day <= 0) {
      if (labels) svgEl(pg, 'text', { x: x - R - 20, y: y + 56 + 40 * idx, 'text-anchor': 'end' }, 'bd-label bd-tick', (pd.name || '') + ' 极夜');   // 写在「南」下面
      return;
    }
    var full = day >= 24, span = full ? 180 : H0, n = 180, pts = [];
    for (var j = 0; j <= n; j++) pts.push(sky(d, -span + 2 * span * j / n));
    var noon = P(sky(d, 0));
    info.noon = noon;
    if (!(pole && Math.abs(d) < 1e-6)) {
      // 上午（东半边，在前）实线，下午（西半边，在后）虚线，线宽相同；极昼时下午一段从午夜点开始画，虚线在午夜点和实线接上
      var am = pts.slice(0, n / 2 + 1).map(P), pm = pts.slice(n / 2).map(P);
      if (full) pm.reverse();
      svgEl(pg, 'polyline', { points: earthPts(pm) }, 'bd-main bd-observe bd-dash');
      svgEl(pg, 'polyline', { points: earthPts(am) }, 'bd-main bd-observe');
      lines.push(am, pm);
      pms[idx] = full ? pm.slice().reverse() : pm;
      [am, full ? pm.slice().reverse() : pm].forEach(function (seg) {
        var m = Math.floor(seg.length / 2), a = seg[m - 1], b = seg[m + 1], c = seg[m];
        var ang = Math.atan2(b[1] - a[1], b[0] - a[0]), cs = Math.cos(ang), sn = Math.sin(ang);
        svgEl(pg, 'polygon', { points: earthPts([[c[0] + 16 * cs, c[1] + 16 * sn], [c[0] - 10 * cs - 11 * sn, c[1] - 10 * sn + 11 * cs], [c[0] - 10 * cs + 11 * sn, c[1] - 10 * sn - 11 * cs]]) }, 'bd-dot-observe');
      });
    }
    svgEl(pg, 'circle', { cx: noon[0], cy: noon[1], r: 24 }, 'bd-ge-sun');
    disks.push([noon[0], noon[1], 24]);
    if (!full) {
      info.rise = P(sky(d, -H0)); info.set = P(sky(d, H0));
      [[info.rise, 12 - H0 / 15, 1], [info.set, 12 + H0 / 15, -1]].forEach(function (s) {
        var p = s[0];
        svgEl(pg, 'path', { d: 'M' + (p[0] - 20).toFixed(1) + ' ' + p[1].toFixed(1) + 'a20 20 0 0 1 40 0Z' }, 'bd-ge-sun');
        disks.push([p[0], p[1] - 10, 20]);
        if (labels && !pole) {
          var hm = opts.exactTimes ? Math.round(s[1] * 60) : Math.round(s[1] * 2) * 30;
          times.push({ p: p, rise: s[2] > 0, g: pg, txt: Math.floor(hm / 60) + ':' + (hm % 60 < 10 ? '0' : '') + hm % 60 });
        }
      });
    }
    noonTags.push({ p: noon, name: pd.name, alt: info.altitude, g: pg });
  });
  // 名称不压线：在几个候选位置里取第一个不碰路径、太阳和已写名称的。文字框按每个数字 15、每个汉字 30 估算
  var placed = [];
  var boxAt = function (c, w) { var x0 = c.anchor === 'end' ? c.x - w : c.anchor === 'middle' ? c.x - w / 2 : c.x; return [x0 - 10, c.y - 28, x0 + w + 10, c.y + 8]; };
  var segHit = function (bx, a, b) {
    if (Math.max(a[0], b[0]) < bx[0] || Math.min(a[0], b[0]) > bx[2] || Math.max(a[1], b[1]) < bx[1] || Math.min(a[1], b[1]) > bx[3]) return false;
    for (var s = 0; s <= 8; s++) { var px = a[0] + (b[0] - a[0]) * s / 8, py = a[1] + (b[1] - a[1]) * s / 8; if (px >= bx[0] && px <= bx[2] && py >= bx[1] && py <= bx[3]) return true; }
    return false;
  };
  var free = function (bx) {
    if (placed.some(function (o) { return bx[0] < o[2] && o[0] < bx[2] && bx[1] < o[3] && o[1] < bx[3]; })) return false;
    if (disks.some(function (c) { return c[0] + c[2] > bx[0] && c[0] - c[2] < bx[2] && c[1] + c[2] > bx[1] && c[1] - c[2] < bx[3]; })) return false;
    return !lines.some(function (ln) { for (var q = 1; q < ln.length; q++) if (segHit(bx, ln[q - 1], ln[q])) return true; return false; });
  };
  var put = function (parentG, cands, w, txt, cls) {
    var c = cands.filter(function (c) { return free(boxAt(c, w)); })[0] || cands[0];
    placed.push(boxAt(c, w));
    svgEl(parentG, 'text', { x: c.x, y: c.y, 'text-anchor': c.anchor }, cls, txt);
  };
  if (labels && !pole) {
    put(g, [{ x: x - R - 20, y: y + 11, anchor: 'end' }], 30, '南', 'bd-label');
    put(g, [{ x: x + R + 20, y: y + 11, anchor: 'start' }], 30, '北', 'bd-label');
    put(g, [{ x: x, y: y + R * k + 84, anchor: 'middle' }], 30, '东', 'bd-label');
  }
  // 日出时刻写在日出点下方；日落时刻先试右上方，再试右边、左上方、正上方
  times.forEach(function (tm) {
    var p = tm.p, w = 15 * tm.txt.length;
    var cands = tm.rise ? [{ x: p[0], y: p[1] + 40, anchor: 'middle' }, { x: p[0] + 26, y: p[1] + 34, anchor: 'start' }]
      : [{ x: p[0] + 26, y: p[1] - 10, anchor: 'start' }, { x: p[0] + 28, y: p[1] + 22, anchor: 'start' }, { x: p[0] - 26, y: p[1] - 10, anchor: 'end' }, { x: p[0], y: p[1] - 32, anchor: 'middle' }, { x: p[0] + 26, y: p[1] - 40, anchor: 'start' }];
    put(tm.g, cands, w, tm.txt, 'bd-label bd-tick');
  });
  // 「西」紧贴在地平圈后缘西点的上方，让开日落的太阳和时刻
  if (labels && !pole) {
    var wy = y - R * k;
    put(g, [{ x: x - 26, y: wy - 8, anchor: 'end' }, { x: x + 26, y: wy - 8, anchor: 'start' }, { x: x - 26, y: wy - 40, anchor: 'end' }, { x: x, y: wy - 36, anchor: 'middle' }], 30, '西', 'bd-label');
  }
  // 正午太阳：日期和高度角两行，沿半径写在天穹外面（靠南写左边、靠北写右边、近天顶写上方）
  if (labels) noonTags.forEach(function (nt) {
    var dx = nt.p[0] - x, dy = nt.p[1] - y, dl = Math.hypot(dx, dy) || 1, ux = dx / dl, uy = dy / dl;
    var ax = x + ux * (ky + 30), ay = y + uy * (ky + 30), anchor = ux < -0.35 ? 'end' : ux > 0.35 ? 'start' : 'middle';
    var ls = nt.name ? [nt.name, earthDeg(nt.alt)] : [earthDeg(nt.alt)];
    var top = anchor === 'middle' ? ay - 40 * (ls.length - 1) : ay - 20 * (ls.length - 1) + 10;
    ls.forEach(function (tx, li) { svgEl(nt.g, 'text', { x: ax, y: top + li * 40, 'text-anchor': anchor }, 'bd-label bd-tick', tx); });
  });
  // 此刻的太阳先算出来，图名要让开它
  var dm = paths[main] ? Math.max(-EARTH_TILT, Math.min(EARTH_TILT, +paths[main].sunLat || 0)) : 0, q = opts.hour != null && paths[main] ? sky(dm, (+opts.hour - 12) * 15) : null;
  if (q && q[2] > 0) disks.push(P(q).concat(34));
  // 图名：沿路径的下午一段（虚线）写，在线的外侧；先试 focus 那条（没有 focus 时第一条）靠日落的一段，碰到别的线、太阳或名称就换位置、换一条
  var title = opts.title == null ? '日视太阳轨迹' : opts.title;
  var near = function (px, py) {
    if (disks.some(function (c) { return Math.hypot(px - c[0], py - c[1]) < c[2] + 6; })) return true;
    if (placed.some(function (o) { return px > o[0] && px < o[2] && py > o[1] && py < o[3]; })) return true;
    return lines.some(function (ln) { for (var j = 1; j < ln.length; j++) { var a = ln[j - 1], b = ln[j], vx = b[0] - a[0], vy = b[1] - a[1], u = Math.max(0, Math.min(1, ((px - a[0]) * vx + (py - a[1]) * vy) / (vx * vx + vy * vy || 1))); if (Math.hypot(a[0] + u * vx - px, a[1] + u * vy - py) < 15) return true; } return false; });
  };
  if (labels && title) {
    var order = [main].concat(paths.map(function (p, i) { return i; }).filter(function (i) { return i !== main; })), best = null;
    order.some(function (pi) {
      var pm0 = pms[pi];
      if (!pm0 || pm0.length < 40) return false;
      return [0.72, 0.6, 0.84, 0.5].some(function (fr) {
        var ci = Math.round((pm0.length - 1) * fr), a0 = pm0[ci - 8], a1 = pm0[ci + 8], tc = pm0[ci];
        var tdx = a1[0] - a0[0], tdy = a1[1] - a0[1];
        if (tdx < 0) { tdx = -tdx; tdy = -tdy; }
        var tl = Math.hypot(tdx, tdy) || 1, ux = tdx / tl, uy = tdy / tl, hw = 14 * title.length;
        // 先试线的上方，再试下方
        return [1, -1].some(function (side) {
          var nx = uy * side, ny = -ux * side, cx = tc[0] + nx * 26, cy = tc[1] + ny * 26;
          for (var sI = -4; sI <= 4; sI++) if (near(cx + ux * hw * sI / 4, cy + uy * hw * sI / 4)) return false;
          best = { x: cx - uy * 10, y: cy + ux * 10, ang: Math.atan2(uy, ux) / EARTH_RAD };   // 文字基线比中线低半个字
          return true;
        });
      });
    });
    if (best) svgEl(g, 'text', { x: best.x, y: best.y, 'text-anchor': 'middle', transform: 'rotate(' + best.ang.toFixed(1) + ' ' + best.x.toFixed(1) + ' ' + best.y.toFixed(1) + ')' }, 'bd-label bd-ge-small', title);
  }
  // 此刻的太阳和立杆影子：影子用焦点色，末端一个点，先画影子再画杆
  if (q) {
    if (q[2] > 0) {
      var sp = P(q);
      out.sun = sp;
      svgEl(g, 'circle', { cx: sp[0], cy: sp[1], r: 30 }, 'bd-ge-sun');
      svgEl(g, 'circle', { cx: sp[0], cy: sp[1], r: 9 }, 'bd-dot-observe');
      if (opts.shadow) {
        var hl = Math.hypot(q[0], q[1]), len = Math.min(0.92, 0.22 * hl / q[2]);   // 立杆高 0.22 R，影长 = 杆高 / tan 高度角
        var tip = hl > 1e-6 ? P([-q[0] / hl * len, -q[1] / hl * len, 0]) : [x, y];
        svgEl(g, 'line', { x1: x, y1: y, x2: tip[0], y2: tip[1] }, 'bd-ge-shadow');
        svgEl(g, 'circle', { cx: tip[0], cy: tip[1], r: 8 }, 'bd-dot-observe');
        out.shadow = tip;
      }
    }
  }
  if (opts.shadow) svgEl(g, 'line', { x1: x, y1: y, x2: x, y2: y - R * 0.22 }, 'bd-ge-pole');
  else svgEl(g, 'circle', { cx: x, cy: y, r: 8 }, 'bd-dot-subject');
  out.project = function (alt, az) { var a = alt * EARTH_RAD, z = az * EARTH_RAD; return P([Math.cos(a) * Math.cos(z), Math.cos(a) * Math.sin(z), Math.sin(a)]); };
  return out;
}
