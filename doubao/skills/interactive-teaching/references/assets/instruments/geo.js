// @requires vendor/d3-array.min.js vendor/d3-geo.min.js vendor/topojson-client.min.js vendor/land-110m.js vendor/land-islands.js vendor/land-detail.js
/* 器材 · 地理与历史地图：worldMap（海陆底图，等距圆柱），basemap（预制地形底图），globe（地球，正射），route（航线），timeAxis（时间轴、朝代带），
 * pressureBelts（地图上的气压带风带），circulation（三圈环流剖面）；不画图的工具 beltModel、sunLat、sunPoint、seaCheck、earthCanvas。
 * 依赖 components.js 的 svgEl、textWidth；第一行 @requires 的 d3-geo、topojson-client 和海陆数据由 inline.py 自动拼在前面。
 * 只画海陆和经纬网，不画国界：要国界、中国政区时用教师提供的标准地图（images.md）。
 *
 * 平面图的坐标和 fit() 共用：fit 的范围直接写经纬度，(x, y) 传 L.X(0)、L.Y(0)（经度 0°、纬度 0° 的位置），unit 传 L.unit，
 * 这样 L.X(经度)、L.Y(纬度) 就是图上位置，handle()、pin() 直接用：
 *   var MAP = [-150, -62, 210, 75];               // [西, 南, 东, 北]，经度可以超过 180，中央经线 = 东西两边的中点（这里 30°E）
 *   var L = fit(svg, MAP);
 *   var M = worldMap(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: MAP });
 *   M.project(-74.5, 24.1)                         // → [x, y]；经度自动换到图的范围里
 * 经度东正西负，纬度北正南负。 */

var GEO_TROPIC = 23.44;   // 回归线纬度，教材写 23°26′
var GEO_DATA = null;
function geoData() {
  if (!GEO_DATA) {
    var land = topojson.feature(LAND_110M, LAND_110M.objects.land);
    GEO_DATA = { land: land, islands: { type: 'Feature', geometry: LAND_ISLANDS } };
  }
  return GEO_DATA;
}
// 放大时的细海岸线（LAND_DETAIL，Natural Earth 10m 抽稀）。图上面积不到 40 平方像素的岛不画轮廓，在中心画一个小圆点，
// 这样小安的列斯群岛这类岛链仍认得出是岛，不是一团描边；离大块陆地不到 8 像素的小岛不画（贴岸的礁石）。
// 返回 { land（要画轮廓的多边形）, dots（小岛的屏幕坐标）}。
var GEO_DETAIL = null;
function geoDetail(proj, unit, box) {
  if (typeof LAND_DETAIL === 'undefined') return null;
  if (!GEO_DETAIL) {
    GEO_DETAIL = topojson.feature(LAND_DETAIL, LAND_DETAIL.objects.land).geometry.coordinates.map(function (c) {
      var xs = c[0].map(function (p) { return p[0]; }), ys = c[0].map(function (p) { return p[1]; });
      return { c: c, b: [d3.min(xs), d3.min(ys), d3.max(xs), d3.max(ys)], area: geoRingArea(c[0]) };
    });
  }
  var big = [], small = [];
  GEO_DETAIL.forEach(function (p) { (p.area * unit * unit >= 40 ? big : small).push(p); });
  var near = 8 / unit, dots = [];
  small.forEach(function (p) {
    var m = [(p.b[0] + p.b[2]) / 2, (p.b[1] + p.b[3]) / 2], q = proj(m);
    if (!q || q[0] < box[0] || q[0] > box[2] || q[1] < box[1] || q[1] > box[3]) return;
    var touch = big.some(function (o) {
      if (m[0] < o.b[0] - near || m[0] > o.b[2] + near || m[1] < o.b[1] - near || m[1] > o.b[3] + near) return false;
      return [[near, 0], [-near, 0], [0, near], [0, -near]].some(function (d) { return d3.geoContains({ type: 'Polygon', coordinates: o.c }, [m[0] + d[0], m[1] + d[1]]); });
    });
    if (!touch) dots.push(q);
  });
  return { land: { type: 'MultiPolygon', coordinates: big.map(function (p) { return p.c; }) }, dots: dots };
}
// 环的平面面积（平方度），只用来判断岛在图上有多大
function geoRingArea(r) {
  var s = 0;
  for (var i = 1; i < r.length; i++) s += r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1];
  return Math.abs(s) / 2;
}
// 平面图的经度窗口：bounds 的东西两边，中央经线 lon0
function geoWindow(opts) {
  var b = opts.bounds || [-180, -90, 180, 90];
  return { b: b, lon0: (b[0] + b[2]) / 2 };
}
function geoWrap(lon, lon0) { return lon - 360 * Math.floor((lon - lon0 + 180) / 360); }
function geoEquirect(x, y, unit, lon0) {
  return d3.geoEquirectangular().rotate([-lon0, 0]).scale(unit * 180 / Math.PI).translate([x + unit * lon0, y]).precision(0.2);
}
function geoBox(x, y, unit, b) { return [x + unit * b[0], y - unit * b[3], x + unit * b[2], y - unit * b[1]]; }
// 裁切：box 是矩形 [x0, y0, x1, y1]，字符串是路径 d
function geoClip(parent, box) {
  var id = 'bd-geo-clip-' + (geoClip.n = (geoClip.n || 0) + 1);
  var cp = svgEl(svgEl(parent, 'defs', {}), 'clipPath', { id: id });
  if (typeof box === 'string') svgEl(cp, 'path', { d: box });
  else svgEl(cp, 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] });
  return 'url(#' + id + ')';
}
// 海陆：水面 water（画水面的 SVG 元素名和属性）、经纬网、陆地（含小岛）。night 为 true 时用夜半球的深一档颜色。
// 陆地平涂，海岸线是一条蓝色细线（人教版选必 1 图 3.9 的画法）；经纬网压在陆地下面，只在海上看得见。
// grat 是经纬网的筛选函数（平面图去掉贴着外框的线），detail 是放大时用的细海岸线（见 geoDetail）。
function geoSeaLand(parent, path, water, step, islands, night, grat, detail) {
  svgEl(parent, water[0], water[1], night ? 'bd-geo-night-water' : 'bd-water');
  if (step) {
    var gl = d3.geoGraticule().extent([[-180, -89.999], [180, 89.999]]).step([step, step]).lines();
    svgEl(parent, 'path', { d: path({ type: 'MultiLineString', coordinates: gl.filter(grat || Boolean).map(function (l) { return l.coordinates; }) }) || '' }, 'bd-geo-grat');
  }
  var data = geoData(), cls = night ? 'bd-geo-night-land' : 'bd-geo-land';
  if (detail) {
    svgEl(parent, 'path', { d: path(detail.land) || '' }, cls + ' bd-geo-fine');
    detail.dots.forEach(function (p) { svgEl(parent, 'circle', { cx: p[0], cy: p[1], r: 3 }, cls); });
    return;
  }
  svgEl(parent, 'path', { d: path(data.land) }, cls);
  var isles = islands && path(data.islands);   // 范围里没有小岛时 path 返回 null
  if (isles) svgEl(parent, 'path', { d: isles }, cls);
}
// 夜半球：以直射点的对跖点为中心、半径 90° 的球冠
function geoNight(sun) { return d3.geoCircle().center([geoWrap(sun[0] + 180, 0), -sun[1]]).radius(90).precision(1)(); }
function geoLatText(lat) { return lat === 0 ? '0°' : Math.abs(lat) + '°' + (lat > 0 ? 'N' : 'S'); }
function geoLonText(lon) { lon = geoWrap(lon, 0); return lon === 0 ? '0°' : lon === -180 ? '180°' : Math.abs(lon) + '°' + (lon > 0 ? 'E' : 'W'); }
// 纬线圈（回归线、极圈）和赤道的名称
var GEO_LINES = {
  equator: [[0, '赤道']],
  tropics: [[GEO_TROPIC, '北回归线'], [-GEO_TROPIC, '南回归线']],
  polar: [[90 - GEO_TROPIC, '北极圈'], [GEO_TROPIC - 90, '南极圈']],
};
// 平面图上的纬线：赤道实线，回归线、极圈虚线；names 为 true 时在右端写名称。
// 离外框不到 12 像素的不画（看起来像外框描了两道）；skip 是直射点纬度，那条纬线由直射点的焦点色虚线代替，只写名称。
var GEO_FRAME_GAP = 12;
function geoLatLines(parent, box, y, unit, lines, names, skip) {
  lines.forEach(function (k) {
    (GEO_LINES[k] || []).forEach(function (l) {
      var ly = y - unit * l[0];
      if (ly < box[1] + GEO_FRAME_GAP || ly > box[3] - GEO_FRAME_GAP) return;
      if (skip == null || Math.abs(skip - l[0]) > 0.01) svgEl(parent, 'line', { x1: box[0], y1: ly, x2: box[2], y2: ly }, k === 'equator' ? 'bd-aux bd-guide' : 'bd-aux bd-guide bd-dash');
      if (names) svgEl(parent, 'text', { x: box[2] - 12, y: ly - 10, 'text-anchor': 'end' }, 'bd-label bd-tick', l[1]);
    });
  });
}
// lines 列出的纬线的纬度（风向箭头避开它们）
function geoLatList(lines) {
  var out = [];
  lines.forEach(function (k) { (GEO_LINES[k] || []).forEach(function (l) { out.push(l[0]); }); });
  return out;
}

// 太阳直射点纬度（°，北正南负）：month 1–12，day 1–31。近似公式，误差小于 1°；二分日约 0°，夏至 23.44，冬至 −23.44。
function sunLat(month, day) {
  var n = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][month - 1] + day;
  return -GEO_TROPIC * Math.cos(2 * Math.PI * (n + 10) / 365);
}
// 太阳直射点 [经度, 纬度]：utcHour 是世界时（北京时间减 8）。直射点所在经线是地方时 12 时。
function sunPoint(month, day, utcHour) { return [geoWrap((12 - utcHour) * 15, 0), sunLat(month, day)]; }

// 海陆底图（等距圆柱投影）。(x, y) 是经度 0°、纬度 0° 的位置，见文件头。
// opts = { unit（每度多少设计像素，传 L.unit）, bounds（[西, 南, 东, 北]，默认全球；经度窗口超过 360° 时截成 360°）,
//          graticule（经纬网间隔度数，默认 30，0 不画）, lines（要画的纬线：'equator' 赤道、'tropics' 回归线、'polar' 极圈，默认 ['equator']）,
//          labels（true 时在左边写纬度、在下边写经度，默认 true；'right' 时纬度写在右边、不写经度）, islands（默认 true：加画 110m 没有的小岛，如巴哈马、加那利、关岛）,
//          sun（[经度, 纬度]：画夜半球和直射点；只要直射点纬线时传 sunLat）, sunLat（直射点纬度：画一条焦点色虚线和「直射点」）}
// 返回 { project(lon, lat) → [x, y], box: [x0, y0, x1, y1], lon0 }。project 和 L.X、L.Y 结果相同，经度先换进图的窗口。
function worldMap(parent, x, y, opts) {
  opts = opts || {};
  var unit = opts.unit || 4, w = geoWindow(opts), b = w.b, lon0 = w.lon0, box = geoBox(x, y, unit, b);
  var proj = geoEquirect(x, y, unit, lon0).clipExtent([[box[0], box[1]], [box[2], box[3]]]);
  var path = d3.geoPath(proj);
  var g = svgEl(parent, 'g', {}, 'bd-geo');
  var clip = geoClip(g, box);
  var inner = svgEl(g, 'g', { 'clip-path': clip });
  var step = opts.graticule == null ? 30 : opts.graticule, isl = opts.islands !== false;
  var water = ['rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] }];
  // 经纬网：离外框不到 12 像素的线不画
  var grat = function (l) {
    var p = l.coordinates, gap = GEO_FRAME_GAP;
    if (p[0][0] === p[1][0]) { var gx = x + unit * geoWrap(p[0][0], lon0); return gx > box[0] + gap && gx < box[2] - gap; }
    var gy = y - unit * p[0][1];
    return gy > box[1] + gap && gy < box[3] - gap;
  };
  var detail = unit > 8 && geoDetail(proj, unit, box);   // 放大时换细海岸线，110m 的折线和碎点不出现
  geoSeaLand(inner, path, water, step, isl, false, grat, detail);
  var sl = opts.sun ? opts.sun[1] : opts.sunLat;
  // 夜半球：同样的海陆换成深一档的颜色，裁到夜半球里（不叠半透明黑，海陆颜色不混）；晨昏线和 globe 一样画成焦点色细线（图 1.10）
  var night = opts.sun && geoNight(opts.sun);
  if (night) geoSeaLand(svgEl(inner, 'g', { 'clip-path': geoClip(inner, path(night)) }), path, water, step, isl, true, grat, detail);
  geoLatLines(inner, box, y, unit, opts.lines || ['equator'], true, sl);
  if (night) svgEl(inner, 'path', { d: path({ type: 'LineString', coordinates: night.coordinates[0] }) || '' }, 'bd-aux bd-observe');
  if (sl != null) {
    var sy = y - unit * sl;
    svgEl(inner, 'line', { x1: box[0], y1: sy, x2: box[2], y2: sy }, 'bd-main bd-observe bd-dash');
    if (opts.sun) {
      var sp = proj([opts.sun[0], sl]);
      if (sp) { svgEl(inner, 'circle', { cx: sp[0], cy: sp[1], r: 18 }, 'bd-fill-observe'); svgEl(inner, 'circle', { cx: sp[0], cy: sp[1], r: 8 }, 'bd-dot-observe'); }
    }
  }
  svgEl(g, 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] }, 'bd-geo-frame');
  if (opts.labels !== false && step) {
    var right = opts.labels === 'right';
    for (var la = -90 + step; la < 90; la += step) {
      var ty = y - unit * la;
      if (ty > box[1] + 20 && ty < box[3] - 20) svgEl(g, 'text', { x: right ? box[2] + 12 : box[0] - 12, y: ty + 10, 'text-anchor': right ? 'start' : 'end' }, 'bd-label bd-tick', geoLatText(la));
    }
    var lstep = step * Math.max(1, Math.ceil(96 / unit / step));   // 经度标签至少隔 96 设计像素
    for (var lo = Math.ceil(b[0] / lstep) * lstep; lo <= b[2] && !right; lo += lstep) {
      svgEl(g, 'text', { x: x + unit * lo, y: box[3] + 40, 'text-anchor': 'middle' }, 'bd-label bd-tick', geoLonText(lo));
    }
  }
  return {
    project: function (lon, lat) { return [x + unit * geoWrap(lon, lon0), y - unit * lat]; },
    box: box, lon0: lon0,
  };
}

// 预制底图：地形晕渲图片 + 河流、湖泊、海岸线。底图数据由 basemaps/<名>.js 拼入并登记在 GEO_BASEMAPS。
// (x, y)、unit、bounds 和 worldMap 相同；opts.map 是底图名（如 'china-north'），opts.names、opts.avoid 控制河名（见下）。
// 范围超出底图时裁到底图以内；没有拼入底图数据时整张退回 worldMap。返回同 worldMap，box 是实际画出的范围。
var GEO_BASEMAPS = window.GEO_BASEMAPS || {};
function basemap(parent, x, y, opts) {
  opts = opts || {};
  var m = GEO_BASEMAPS[opts.map];
  if (!m) return worldMap(parent, x, y, { unit: opts.unit, bounds: opts.bounds, graticule: 0, labels: false, lines: [] });
  var unit = opts.unit || 4, mb = m.bounds, global = mb[2] - mb[0] >= 360, b = (opts.bounds || mb).slice();
  // 范围超出底图时裁到底图以内（全球底图只裁南北），返回的 box 是实际画出的范围
  if (!global) { b[0] = Math.max(b[0], mb[0]); b[2] = Math.min(b[2], mb[2]); }
  b[1] = Math.max(b[1], mb[1]); b[3] = Math.min(b[3], mb[3]);
  var box = geoBox(x, y, unit, b);
  var P = function (lon, lat) { return [x + unit * lon, y - unit * lat]; };
  var g = svgEl(parent, 'g', {}, 'bd-geo');
  var inner = svgEl(g, 'g', { 'clip-path': geoClip(g, box) });
  // 全球底图（360°）在范围跨出图边时左右各平移 360° 再画一份，经度连续
  var shifts = [0];
  if (mb[2] - mb[0] >= 360) [-360, 360].forEach(function (d) { if (b[0] < mb[0] + d + 360 && b[2] > mb[0] + d) shifts.push(d); });
  shifts.forEach(function (d) {
    var tl = P(mb[0] + d, mb[3]);
    svgEl(inner, 'image', { href: m.image, x: tl[0], y: tl[1], width: unit * (mb[2] - mb[0]), height: unit * (mb[3] - mb[1]), preserveAspectRatio: 'none' });
    var pts = function (line) { return line.map(function (p) { var q = P(p[0] + d, p[1]); return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' '); };
    m.lakes.forEach(function (r) { svgEl(inner, 'polygon', { points: pts(r) }, 'bd-geo-lake'); });
    m.rivers.forEach(function (r) { svgEl(inner, 'polyline', { points: pts(r.pts) }, 'bd-geo-river' + (r.rank <= 3 ? ' bd-geo-river-major' : '')); });
    m.coast.forEach(function (c) { svgEl(inner, 'polyline', { points: pts(c) }, 'bd-geo-coast'); });
  });
  svgEl(g, 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] }, 'bd-geo-frame');
  // 河名：names 默认写这幅底图登记的主要河流（m.labels），数组时写列出的河，false 不写。每条只写一次，
  // 在范围内最长一段上取靠近 40% 处、不落在 avoid（屏幕矩形 [x0, y0, x1, y1] 的数组，如图例）里的点。
  var want = opts.names === false ? [] : Array.isArray(opts.names) ? opts.names : m.labels;
  var best = {};
  m.rivers.forEach(function (r) {
    if (!r.name || want.indexOf(r.name) < 0) return;
    shifts.forEach(function (d) {
      var vis = r.pts.map(function (p) { return P(p[0] + d, p[1]); }).filter(function (q) { return q[0] > box[0] + 60 && q[0] < box[2] - 60 && q[1] > box[1] + 40 && q[1] < box[3] - 60; });
      if (vis.length > 1 && (!best[r.name] || vis.length > best[r.name].length)) best[r.name] = vis;
    });
  });
  // 已写的河名也加进 avoid，几条河的名称互不重叠；名称框按每字 34 像素估算
  var taken = (opts.avoid || []).slice();
  var rect = function (q, n) { var hw = n.length * 17 + 8; return [q[0] - hw, q[1] - 48, q[0] + hw, q[1] - 6]; };
  var free = function (r) { return !taken.some(function (o) { return r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]; }); };
  Object.keys(best).forEach(function (n) {
    var v = best[n], at = Math.floor(v.length * 0.4), order = v.map(function (_, i) { return i; }).sort(function (i, j) { return Math.abs(i - at) - Math.abs(j - at); });
    var k = order.find(function (i) { return free(rect(v[i], n)); });
    if (k == null) return;
    taken.push(rect(v[k], n));
    svgEl(g, 'text', { x: v[k][0], y: v[k][1] - 14, 'text-anchor': 'middle' }, 'bd-geo-river-name', n);
  });
  return { project: P, box: box, lon0: 0 };
}

// 航线：按航点画到进度 t，过各航点画成平滑曲线（图 3.9 的航线绕过海角是圆滑的），带方向箭头；
// 跨过图的东西边（中央经线 ±180°）时在边上切开，从对边接着画，切口两边不画箭头。
// (x, y)、unit、bounds 和 worldMap 相同。
// opts = { unit, bounds, points（航点 [[经度, 纬度, 名称, 时间], …]：名称、时间可省；有名称的点画成停靠点。
//            航点只放在海上，绕过海角时多放几个；相邻两点的经度差按小于 180° 的方向走；原路折返的点（转角超过 100°）处曲线断开，不绕圈）,
//          t（进度 0…1，按图上长度算，默认 1）或 year（时间，如 1488.1：按带时间的航点插值，早于第一个时间时不画），
//          cls（分类色名，默认 'cat-1'）, plan（true 时先用细虚线画出全程，默认 true）, labels（true 时写停靠点名称：在点的右下、右上、左下、左上
//            依次找不挡别的名称的位置，都挡就不写）, placed（几条航线共用的数组：已写的名称和方向箭头的外框。传同一个数组时名称跨航线不重叠，
//            后画的航线和前面的航线重合时，箭头沿航线挪开，不和前面的箭头对顶）,
//          dim（true 时整条淡出）, head（true 时在当前位置画白底圆圈和船头，默认 true）}
// 返回 { head: [x, y]（当前位置，没出发时为起点）, started, done, progress（0…1）, stops: { 名称: [x, y] } }。
function route(parent, x, y, opts) {
  opts = opts || {};
  var unit = opts.unit || 4, w = geoWindow(opts), lon0 = w.lon0, box = geoBox(x, y, unit, w.b);
  var cls = opts.cls || 'cat-1', pts = opts.points || [];
  var sm = geoSmooth(pts), U = sm.pts, I = sm.idx, S = [0];
  for (var n = 1; n < U.length; n++) S.push(S[n - 1] + Math.hypot(U[n][0] - U[n - 1][0], U[n][1] - U[n - 1][1]));
  var total = S[S.length - 1] || 0, s = total, started = true;
  if (opts.year != null) {
    var timed = [];
    pts.forEach(function (p, i) { if (p[3] != null) timed.push(i); });
    if (timed.length) {
      var yr = +opts.year, first = timed[0], last = timed[timed.length - 1];
      if (yr < pts[first][3]) { s = S[I[first]]; started = false; }
      else if (yr >= pts[last][3]) s = S[I[last]];
      else for (var k = 0; k < timed.length - 1; k++) {
        var a = timed[k], c = timed[k + 1];
        if (yr >= pts[a][3] && yr < pts[c][3]) { s = S[I[a]] + (S[I[c]] - S[I[a]]) * (yr - pts[a][3]) / (pts[c][3] - pts[a][3]); break; }
      }
    }
  } else if (opts.t != null) s = total * Math.max(0, Math.min(1, +opts.t));
  var g = svgEl(parent, 'g', { 'clip-path': geoClip(parent, box) }, 'bd-geo-route' + (opts.dim ? ' bd-dim' : ''));
  // 展开的经纬度折线 → 按窗口切成几段屏幕折线
  function pieces(line) {
    var out = [], cur = [], prevK = null;
    function win(u) { return Math.floor((u - lon0 + 180) / 360); }
    function xy(u, lat, k) { return [x + unit * (u - 360 * k), y - unit * lat]; }
    line.forEach(function (p, i) {
      var k = win(p[0]);
      if (i && k !== prevK) {
        var q = line[i - 1], edge = lon0 - 180 + 360 * Math.max(k, prevK), f = (edge - q[0]) / (p[0] - q[0]), lat = q[1] + f * (p[1] - q[1]);
        cur.push(xy(edge, lat, prevK));
        out.push(cur);
        cur = [xy(edge, lat, k)];
      }
      cur.push(xy(p[0], p[1], k));
      prevK = k;
    });
    if (cur.length) out.push(cur);
    return out;
  }
  function upTo(len) {
    var line = [U[0]];
    for (var i = 1; i < U.length; i++) {
      if (S[i] <= len) { line.push(U[i]); continue; }
      var f = (len - S[i - 1]) / ((S[i] - S[i - 1]) || 1);
      line.push([U[i - 1][0] + f * (U[i][0] - U[i - 1][0]), U[i - 1][1] + f * (U[i][1] - U[i - 1][1])]);
      break;
    }
    return line;
  }
  function poly(p, c) { return svgEl(g, 'polyline', { points: p.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') }, c); }
  // 三角：尖端在 at 前方 len / 2，底边半宽 half
  function tri(at, dir, len, half) {
    var a = Math.atan2(dir[1], dir[0]), cs = Math.cos(a), sn = Math.sin(a);
    var pt = function (u, v) { return (at[0] + u * cs - v * sn).toFixed(1) + ',' + (at[1] + u * sn + v * cs).toFixed(1); };
    svgEl(g, 'polygon', { points: [pt(len / 2, 0), pt(-len / 2, half), pt(-len / 2, -half)].join(' ') }, 'bd-dot-' + cls);
  }
  var stops = {}, placed = opts.placed || [];
  var hit = function (b2) { return placed.some(function (o) { return o[0] < b2[2] && b2[0] < o[2] && o[1] < b2[3] && b2[1] < o[3]; }); };
  function drawStops() {
    pts.forEach(function (p, i) {
      if (!p[2]) return;
      var q = pieces([U[I[i]]])[0][0];
      stops[p[2]] = q;
      var reached = started && U.length > 1 && S[I[i]] <= s + 1e-9;
      svgEl(g, 'circle', { cx: q[0], cy: q[1], r: 9 }, reached ? 'bd-dot-' + cls + ' bd-geo-stop' : 'bd-' + cls + ' bd-geo-stop-ahead');   // 到过的实心，没到的空心圈
      if (!opts.labels) return;
      var w = 32 * String(p[2]).length, spots = [[16, 36, 0], [16, -16, 0], [-16, 36, 1], [-16, -16, 1]];
      for (var k = 0; k < spots.length; k++) {
        var sp = spots[k], x0 = sp[2] ? q[0] + sp[0] - w : q[0] + sp[0], b2 = [x0 - 4, q[1] + sp[1] - 32, x0 + w + 4, q[1] + sp[1] + 6];
        if (hit(b2)) continue;
        placed.push(b2);
        svgEl(g, 'text', { x: x0, y: q[1] + sp[1] }, 'bd-label', p[2]);
        break;
      }
    });
  }
  if (U.length < 2) {   // 只有一个点：只画这个停靠点
    started = false;
    drawStops();
    return { head: U.length ? pieces(U)[0][0] : [x, y], started: false, done: false, progress: 0, stops: stops };
  }
  if (opts.plan === false && !started) return { head: pieces([U[0]])[0][0], started: false, done: false, progress: 0, stops: {} };   // 还没出发、也不画全程时什么都不画
  if (opts.plan !== false) pieces(U).forEach(function (p) { poly(p, 'bd-aux bd-dash bd-' + cls); });
  var sailed = started ? pieces(upTo(s)) : [];
  sailed.forEach(function (p) { if (p.length > 1) poly(p, 'bd-main bd-focus bd-' + cls); });
  var tail = sailed.length ? sailed[sailed.length - 1] : pieces([U[0]])[0];
  var head = tail[tail.length - 1], ship = started && opts.head !== false && s > 0 && s < total;
  // 中途方向箭头：已航行部分每隔约 220 设计像素一个，沿曲线的切线方向。
  // 离图边的切口、离船头不到 48 像素的不画；离 placed 里已有的箭头或名称不到 48 像素时沿航线往前挪（去程、回程或几条航线走同一段海路时，
  // 箭头不在同一处对顶），挪 96 像素仍挡就不画
  var acc = 0, ARROW = 24, cuts = [];
  sailed.forEach(function (p, i) { if (i) cuts.push(p[0]); if (i < sailed.length - 1) cuts.push(p[p.length - 1]); });
  var clear = function (q) {
    if (cuts.some(function (e) { return Math.hypot(q[0] - e[0], q[1] - e[1]) < 2 * ARROW; })) return false;
    return !(ship && Math.hypot(q[0] - head[0], q[1] - head[1]) < 2 * ARROW);
  };
  var abox = function (q, m) { return [q[0] - m, q[1] - m, q[0] + m, q[1] + m]; };
  sailed.forEach(function (p) {
    // 这一段折线上按长度取点
    var L = [0];
    for (var i = 1; i < p.length; i++) L.push(L[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
    var at = function (d) {
      var j = 1;
      while (j < p.length - 1 && L[j] < d) j++;
      var f = (d - L[j - 1]) / ((L[j] - L[j - 1]) || 1);
      return { q: [p[j - 1][0] + f * (p[j][0] - p[j - 1][0]), p[j - 1][1] + f * (p[j][1] - p[j - 1][1])], dir: [p[j][0] - p[j - 1][0], p[j][1] - p[j - 1][1]] };
    };
    var len = L[L.length - 1];
    for (var d = 220 - acc; d <= len; d += 220) {
      for (var shift = 0; shift <= 96 && d + shift <= len; shift += 8) {
        var A = at(d + shift);
        if (!clear(A.q)) break;
        if (hit(abox(A.q, 2 * ARROW))) continue;   // 离已有的箭头、名称不到两个箭头长
        tri(A.q, A.dir, ARROW, ARROW * 0.6);
        placed.push(abox(A.q, ARROW * 0.6));
        break;
      }
    }
    acc = (acc + len) % 220;
  });
  drawStops();
  if (ship) {
    // 船头：白底细圈标出当前位置，细长的三角沿航向放在圈外
    var back = tail.length - 2;
    while (back > 0 && Math.hypot(head[0] - tail[back][0], head[1] - tail[back][1]) < 12) back--;
    var prev = tail[Math.max(0, back)], dx = head[0] - prev[0], dy = head[1] - prev[1], dl = Math.hypot(dx, dy) || 1;
    svgEl(g, 'circle', { cx: head[0], cy: head[1], r: 11 }, 'bd-' + cls + ' bd-geo-ring');
    tri([head[0] + dx / dl * 30, head[1] + dy / dl * 30], [dx, dy], 30, 9);
  }
  return { head: head, started: started, done: started && s >= total - 1e-9, progress: total ? s / total : 0, stops: stops };
}

// 航点 → 平滑曲线：经度先连续展开（相邻两点按经度差小于 180° 的方向走），过各点画向心 Catmull–Rom 曲线，按约 0.25° 取点。
// 重合的相邻点（到港、离港）只算一个；原路折返的点（前后两段夹角超过 100°）处曲线断开，两边各自从这一点出发，不绕圈。
// 返回 { pts: 曲线上的点 [经度, 纬度], idx: 每个航点在 pts 里的下标 }。
function geoSmooth(points) {
  var U = [];
  points.forEach(function (p, i) {
    var u = +p[0];
    if (i) { var d = u - U[i - 1][0]; d -= 360 * Math.round(d / 360); u = U[i - 1][0] + d; }
    U.push([u, +p[1]]);
  });
  var K = [], map = [];   // K：去掉重合点后的控制点；map：航点 → K 的下标
  U.forEach(function (p) {
    var q = K[K.length - 1];
    if (!q || Math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-6) K.push(p);
    map.push(K.length - 1);
  });
  var brk = K.map(function (p, i) {
    if (!i || i === K.length - 1) return true;
    var a = [p[0] - K[i - 1][0], p[1] - K[i - 1][1]], b = [K[i + 1][0] - p[0], K[i + 1][1] - p[1]];
    return (a[0] * b[0] + a[1] * b[1]) / (Math.hypot(a[0], a[1]) * Math.hypot(b[0], b[1])) < Math.cos(100 * Math.PI / 180);
  });
  var out = K.length ? [K[0]] : [], at = [0];
  var mix = function (p, q, t0, t1, t) { var f = (t - t0) / (t1 - t0); return [p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]; };
  for (var i = 0; i < K.length - 1; i++) {
    var P1 = K[i], P2 = K[i + 1];
    // 曲线断开处用镜像点代替邻点，切线沿这一段本身
    var P0 = brk[i] ? [2 * P1[0] - P2[0], 2 * P1[1] - P2[1]] : K[i - 1], P3 = brk[i + 1] ? [2 * P2[0] - P1[0], 2 * P2[1] - P1[1]] : K[i + 2];
    var dist = function (p, q) { return Math.sqrt(Math.hypot(q[0] - p[0], q[1] - p[1])) || 1e-6; };
    var t0 = 0, t1 = dist(P0, P1), t2 = t1 + dist(P1, P2), t3 = t2 + dist(P2, P3);
    var n = Math.max(2, Math.ceil(Math.hypot(P2[0] - P1[0], P2[1] - P1[1]) / 0.25));
    for (var j = 1; j <= n; j++) {
      var t = t1 + (t2 - t1) * j / n;
      var A1 = mix(P0, P1, t0, t1, t), A2 = mix(P1, P2, t1, t2, t), A3 = mix(P2, P3, t2, t3, t);
      out.push(j === n ? P2 : mix(mix(A1, A2, t0, t2, t), mix(A2, A3, t1, t3, t), t1, t2, t));
    }
    at.push(out.length - 1);
  }
  return { pts: out, idx: map.map(function (k) { return at[k]; }) };
}

// 开发时用：查航线有没有穿过陆地。沿 route 画出的同一条平滑曲线每 0.25° 取一点，落在陆地（含小岛）上的报出来。
// 有名称的航点（港口、登陆点）和 opts.allow 里的点（窄海峡，如 [[-71, -53.5]] 麦哲伦海峡）周围 opts.near 度（默认 1.2）不查。
// 返回 [{ leg（第几段，0 起）, at: [经度, 纬度] }]，空数组表示全在海上。
function seaCheck(points, opts) {
  opts = opts || {};
  var data = geoData(), near = opts.near == null ? 1.2 : opts.near, out = [];
  var skip = points.filter(function (p) { return p[2]; }).map(function (p) { return [+p[0], +p[1]]; }).concat(opts.allow || []);
  var sm = geoSmooth(points);
  for (var i = 1; i < points.length; i++) {
    for (var j = sm.idx[i - 1]; j <= sm.idx[i]; j++) {
      var p = [geoWrap(sm.pts[j][0], 0), sm.pts[j][1]];
      if (skip.some(function (q) { return Math.abs(geoWrap(q[0] - p[0], 0)) < near && Math.abs(q[1] - p[1]) < near; })) continue;
      if (d3.geoContains(data.land, p) || d3.geoContains(data.islands, p)) { out.push({ leg: i - 1, at: [+p[0].toFixed(2), +p[1].toFixed(2)] }); break; }
    }
  }
  return out;
}

// 地球（正射投影）。(x, y) 是球心。
// opts = { r（半径，默认 320）, center（朝向观众的 [经度, 纬度]，默认 [0, 0]）, graticule（默认 30）, lines（同 worldMap，默认 ['equator']）,
//          sun（[经度, 纬度]：画夜半球、晨昏线和直射点）, belts（直射点纬度：画气压带色带和风向箭头）, focus（'pressure' / 'wind'：不是它的淡出）,
//          labels（画 belts 时 true：照图 3.10 在带内写名称，带太窄的写在球的右边、拉引线；左边缘写 0°、30°、60°，极点旁写 90°）}
// 写名称时球的右边约 260 宽、左边约 90 宽，排版时留出来。
// 返回 { project(lon, lat) → [x, y]（在背面时为 null）, center: [x, y], r }。
function globe(parent, x, y, opts) {
  opts = opts || {};
  var r = opts.r || 320, c = opts.center || [0, 0];
  var proj = d3.geoOrthographic().rotate([-c[0], -c[1]]).scale(r).translate([x, y]).clipAngle(90).precision(0.3);
  var path = d3.geoPath(proj);
  // 纬线裁到 89.5°：正好落在球边缘上的纬线（从北极看赤道）不留碎线
  var lpath = d3.geoPath(d3.geoOrthographic().rotate([-c[0], -c[1]]).scale(r).translate([x, y]).clipAngle(89.5).precision(0.3));
  var g = svgEl(parent, 'g', {}, 'bd-geo');
  var step = opts.graticule == null ? 30 : opts.graticule, water = ['circle', { cx: x, cy: y, r: r }], lines = opts.lines || ['equator'];
  function visible(lon, lat) { return d3.geoDistance([lon, lat], c) < Math.PI / 2 - 0.02; }
  var m = null, pg, wg;
  if (opts.belts == null) geoSeaLand(g, path, water, step, true);
  else {
    // 气压带风带照人教版选必 1 图 3.10：球面整个铺满色带，不画海陆和经纬网；风带浅米黄底，气压带平涂。淡出用 .bd-geo-dim（浅一档的实色）
    svgEl(g, 'circle', { cx: x, cy: y, r: r }, 'bd-geo-wind-belt');
    m = beltModel(+opts.belts);
    pg = svgEl(g, 'g', {}, opts.focus && opts.focus !== 'pressure' ? 'bd-geo-dim' : null);
    wg = svgEl(g, 'g', {}, opts.focus && opts.focus !== 'wind' ? 'bd-geo-dim' : null);
    m.belts.forEach(function (bt) {
      if (bt.kind === 'pressure') {
        // 纬度带 = 两个以北极为中心的球冠，evenodd 相减
        var cap = function (lat) { return lat >= 90 ? '' : path(lat <= -90 ? { type: 'Sphere' } : d3.geoCircle().center([0, 90]).radius(90 - lat).precision(2)()) || ''; };
        svgEl(pg, 'path', { d: cap(bt.lat0) + cap(bt.lat1), 'fill-rule': 'evenodd' }, bt.high ? 'bd-geo-high-belt' : 'bd-geo-low-belt');
      } else bt.arrows = globeWind(proj, x, y, r, c, bt, geoLatList(lines));
    });
  }
  var term = null;
  if (opts.sun) {
    // 夜半球：海陆换成深一档的颜色（人教版选必 1 图 1.10 夜半球深蓝），裁到夜半球里
    var night = geoNight(opts.sun), nd = path(night);
    if (nd) geoSeaLand(svgEl(g, 'g', { 'clip-path': geoClip(g, nd) }), path, water, step, true, true);
    term = path({ type: 'LineString', coordinates: night.coordinates[0] });   // 晨昏线只画大圆本身，不沿球的边缘描
  }
  lines.forEach(function (k) {
    (GEO_LINES[k] || []).forEach(function (l) {
      svgEl(g, 'path', { d: lpath({ type: 'LineString', coordinates: d3.range(-180, 181, 3).map(function (lo) { return [lo, l[0]]; }) }) }, k === 'equator' ? 'bd-aux bd-guide' : 'bd-aux bd-guide bd-dash');
    });
  });
  if (opts.sun) {
    if (term) svgEl(g, 'path', { d: term }, 'bd-aux bd-observe');
    if (visible(opts.sun[0], opts.sun[1])) {
      var sp = proj(opts.sun);
      svgEl(g, 'circle', { cx: sp[0], cy: sp[1], r: 18 }, 'bd-fill-observe');
      svgEl(g, 'circle', { cx: sp[0], cy: sp[1], r: 8 }, 'bd-dot-observe');
    }
  }
  svgEl(g, 'circle', { cx: x, cy: y, r: r, style: 'fill: none; stroke: var(--ink); stroke-width: var(--outline)' });
  if (m) globeBeltText(g, proj, x, y, r, c, m, pg, wg, opts.labels);
  return {
    project: function (lon, lat) { return visible(lon, lat) ? proj([lon, lat]) : null; },
    center: [x, y], r: r,
  };
}
// 一个风带在球面上的风向箭头：返回 [{ off（离球心经线的经度差）, q0, q1（屏幕上的起点、终点）}]。
// 侧视时放在球心经线和左右 30° 处（图 3.10 每带 3 个、居中）；从极地看时一圈每 30° 一个。
// 箭头按地面长度画（越靠边缘投影越短），长度不超过带宽的 0.35、相邻两个箭头间距的 0.6。
// 箭头中心的纬度从带的中线往离球心近的一边找，取上下不压 avoid 纬线、放下的箭头最多的位置（一样多时离中线近的）；
// 左右对称的一对箭头两端都离球的边缘 8 像素以上才画，个数和位置关于球心经线对称。
function globeWind(proj, x, y, r, c, bt, avoid) {
  var deg = Math.PI / 180, mid = (bt.lat0 + bt.lat1) / 2;
  var L2 = Math.min(6, (bt.lat1 - bt.lat0) * 0.35, 9 * Math.cos(mid * deg)), ev = L2 * Math.abs(bt.dir[1]), pad = 12 / (r * deg);
  var offs = Math.abs(c[1]) >= 60 ? d3.range(0, 360, 30) : [0, -30, 30];
  var one = function (lon, lat) {
    if (d3.geoDistance([lon, lat], c) > 85 * deg) return null;
    var k = 1 / Math.max(0.2, Math.cos(lat * deg));
    var q0 = proj([lon - bt.dir[0] * L2 * k, lat - bt.dir[1] * L2]), q1 = proj([lon + bt.dir[0] * L2 * k, lat + bt.dir[1] * L2]);
    var ql = Math.hypot(q1[0] - q0[0], q1[1] - q0[1]), edge = Math.max(Math.hypot(q0[0] - x, q0[1] - y), Math.hypot(q1[0] - x, q1[1] - y));
    return ql >= 14 && edge <= r - 8 ? { q0: q0, q1: q1 } : null;
  };
  var inner = d3.geoDistance([c[0], bt.lat0], c) < d3.geoDistance([c[0], bt.lat1], c) ? -1 : 1;
  var best = [];
  for (var t = 0; t < 4 && !best.length; t++, L2 *= 0.75, ev *= 0.75) {   // 哪个纬度都放不下时把箭头缩短再找（从极地看时最外圈的信风带）
  for (var lat = mid; lat >= bt.lat0 + ev + 0.5 - 1e-9 && lat <= bt.lat1 - ev - 0.5 + 1e-9; lat += inner * 0.5) {
    if (avoid.some(function (a) { return Math.abs(lat - a) < ev + pad; })) continue;
    var set = [];
    offs.forEach(function (o) {
      if (o < 0 || o > 180) return;   // 负的、超过 180° 的和正的成对算
      var a = one(c[0] + o, lat), b = o % 180 ? one(c[0] - o, lat) : a;
      if (!a || !b) return;
      a.off = o; set.push(a);
      if (b !== a) { b.off = -o; set.push(b); }
    });
    if (set.length > best.length) best = set;
  }
  }
  return best;
}
// globe 的名称、度数，并画风向箭头。名称在带内放得下（带高至少 36 像素、横向够宽、不压左右的箭头）就写在球心经线上，
// 这一带球心经线上的箭头让开；放不下的写在球的右边，从上到下排成一列，引线连到这一带在球右缘的位置。
function globeBeltText(g, proj, x, y, r, c, m, pg, wg, labels) {
  var deg = Math.PI / 180, ptext = svgEl(pg, 'g'), wtext = svgEl(wg, 'g'), out = [];
  var overlap = function (a, b) { return a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; };
  var abox = function (s) { return [Math.min(s.q0[0], s.q1[0]) - 10, Math.min(s.q0[1], s.q1[1]) - 10, Math.max(s.q0[0], s.q1[0]) + 10, Math.max(s.q0[1], s.q1[1]) + 10]; };
  m.belts.forEach(function (bt) {
    var mid = Math.max(-89.5, Math.min(89.5, (bt.lat0 + bt.lat1) / 2)), inside = false;
    if (labels && d3.geoDistance([c[0], mid], c) < 80 * deg) {
      var n = proj([c[0], mid]), w = 32 * bt.name.length + 16, box = [n[0] - w / 2, n[1] - 22, n[0] + w / 2, n[1] + 22];
      var h = Math.abs(proj([c[0], Math.min(89.9, bt.lat1)])[1] - proj([c[0], Math.max(-89.9, bt.lat0)])[1]);
      // 带内这一行横向有多宽：从名称中心向两边每 4 像素走一步，走出这一带或离球边不到 8 像素为止
      var span = function (sg) {
        for (var d = 0; d < 2 * r; d += 4) {
          var px = n[0] + sg * d, ll = proj.invert([px, n[1]]);
          if (Math.hypot(px - x, n[1] - y) > r - 8 || !ll || ll[1] < bt.lat0 || ll[1] > bt.lat1) return d;
        }
        return d;
      };
      inside = h >= 36 && Math.min(span(-1), span(1)) >= w / 2;
      // 名称压住的箭头不画（名称关于球心经线对称，左右成对去掉）；风带剩不到 2 个箭头时名称改写到球外
      var keep = (bt.arrows || []).filter(function (s) { return !overlap(abox(s), box); });
      if (inside && bt.arrows && bt.kind === 'wind' && keep.length < 2) inside = false;
      if (inside) bt.arrows = keep;
      if (inside) { bt.textAt = n; svgEl(bt.kind === 'pressure' ? ptext : wtext, 'text', { x: n[0], y: n[1] + 11, 'text-anchor': 'middle' }, 'bd-label', bt.name); }
      else out.push(bt);
    } else if (labels) out.push(bt);
    (bt.arrows || []).forEach(function (s) {
      var len = Math.hypot(s.q1[0] - s.q0[0], s.q1[1] - s.q0[1]);
      geoArrow(wg, s.q0, s.q1, bt.cls, Math.max(10, Math.min(22, len * 0.5)));
    });
  });
  if (!labels) return;
  // 球外的名称：这一带中线在球右缘的点（取看得见的最右点），按纵坐标排开，至少隔 36 像素
  var col = x + r + 40;
  out.forEach(function (bt) {
    var mid = Math.max(-89.5, Math.min(89.5, (bt.lat0 + bt.lat1) / 2)), best = null;
    for (var lo = 0; lo <= 180; lo += 2) {
      if (d3.geoDistance([c[0] + lo, mid], c) > 89.5 * deg) continue;
      var q = proj([c[0] + lo, mid]);
      if (!best || q[0] > best[0]) best = q;
    }
    bt.edge = best;
  });
  out = out.filter(function (bt) { return bt.edge; }).sort(function (a, b) { return a.edge[1] - b.edge[1]; });
  out.forEach(function (bt, i) { bt.ly = i ? Math.max(bt.edge[1], out[i - 1].ly + 36) : bt.edge[1]; });
  var over = out.length ? out[out.length - 1].ly - (y + r + 16) : 0;   // 排到球下面太远时整列往上挪
  if (over > 0) out.forEach(function (bt, i) { bt.ly = Math.min(bt.ly, y + r + 16 - 36 * (out.length - 1 - i)); });
  out.forEach(function (bt) {
    var tg = bt.kind === 'pressure' ? ptext : wtext;
    svgEl(tg, 'line', { x1: bt.edge[0] + 4, y1: bt.edge[1], x2: col - 10, y2: bt.ly }, 'bd-geo-leader');
    svgEl(tg, 'text', { x: col, y: bt.ly + 11 }, 'bd-label', bt.name);
  });
  // 度数：0°、±30°、±60° 写在这条纬线到达球左缘的地方；极点在球边附近时旁边写 90°
  [-60, -30, 0, 30, 60].forEach(function (la) {
    var best = null;
    for (var lo = 0; lo <= 180; lo += 1) {
      if (d3.geoDistance([c[0] - lo, la], c) > 89.5 * deg) continue;
      var q = proj([c[0] - lo, la]);
      if (!best || q[0] < best[0]) best = q;
    }
    if (best && Math.hypot(best[0] - x, best[1] - y) >= r - 10) svgEl(g, 'text', { x: best[0] - 12, y: best[1] + 10, 'text-anchor': 'end' }, 'bd-geo-deg', geoLatText(la));
  });
  [90, -90].forEach(function (la) {
    if (d3.geoDistance([0, la], c) > 89.5 * deg) return;
    var q = proj([0, la]);
    if (Math.hypot(q[0] - x, q[1] - y) >= r - 40) svgEl(g, 'text', { x: q[0] + 14, y: la > 0 ? q[1] - 10 : q[1] + 32 }, 'bd-geo-deg', geoLatText(la));
  });
}

// 箭头：从 a 到 b 的线段加三角箭头，cls 是分类色名
function geoArrow(parent, a, b, cls, size) {
  var dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, h = size || 22, wd = h * 0.55;
  var bx = b[0] - ux * h * 0.8, by = b[1] - uy * h * 0.8;
  svgEl(parent, 'line', { x1: a[0], y1: a[1], x2: bx, y2: by }, 'bd-main bd-' + cls);
  svgEl(parent, 'polygon', { points: [b[0], b[1], bx - uy * wd, by + ux * wd, bx + uy * wd, by - ux * wd].map(function (v) { return v.toFixed(1); }).join(' ') }, 'bd-dot-' + cls);
}
// 风向箭头中心的纬度：箭头上下各占 ext 度，在 [lo, hi] 里找离 mid 最近、上下 ext 以内没有 avoid 里纬线的位置；放不下时返回 null
function geoClearLat(mid, lo, hi, ext, avoid) {
  var c = [mid];
  avoid.forEach(function (a) { c.push(a - ext, a + ext); });
  c = c.filter(function (v) { return v >= lo - 1e-9 && v <= hi + 1e-9 && avoid.every(function (a) { return Math.abs(v - a) >= ext - 1e-9; }); });
  c.sort(function (p, q) { return Math.abs(p - mid) - Math.abs(q - mid); });
  return c.length ? c[0] : null;
}

// 气压带风带的位置：sunLat 是直射点纬度，各带一起向直射点一侧移动 sunLat × ratio（默认 0.3，夏至约 7°，示意）；极地高压带留在两极（80°–90°）。
// 名称和颜色按人教版选择性必修 1 图 3.10、3.11：高压带绿 cat-3，低压带浅紫 geo-low，风带浅米黄底、风向箭头和环流圈品红 geo-wind；南北对称的同色。
// 返回 { shift, belts: [{ name, kind: 'pressure' | 'wind', type, high（高压为 true）, lat0, lat1, center, cls, dir（风带：吹向，[东, 北] 单位向量）, wind（风向名）}] }，从南到北排。
var GEO_BELTS = [
  ['极地高压带', 'pressure', 'polar-high', -90, -80, true],
  ['极地东风', 'wind', 'easterlies', -80, -65, '东南风'],
  ['副极地低压带', 'pressure', 'subpolar-low', -65, -55, false],
  ['盛行西风', 'wind', 'westerlies', -55, -35, '西北风'],
  ['副热带高压带', 'pressure', 'subtropical-high', -35, -25, true],
  ['东南信风', 'wind', 'easterlies', -25, -5, '东南风'],
  ['赤道低压带', 'pressure', 'equatorial-low', -5, 5, false],
  ['东北信风', 'wind', 'easterlies', 5, 25, '东北风'],
  ['副热带高压带', 'pressure', 'subtropical-high', 25, 35, true],
  ['盛行西风', 'wind', 'westerlies', 35, 55, '西南风'],
  ['副极地低压带', 'pressure', 'subpolar-low', 55, 65, false],
  ['极地东风', 'wind', 'easterlies', 65, 80, '东北风'],
  ['极地高压带', 'pressure', 'polar-high', 80, 90, true],
];
var GEO_HIGH = 'cat-3', GEO_LOW = 'geo-low', GEO_AIR = 'geo-wind';
var GEO_WIND_DIR = { 东北风: [-0.87, -0.5], 东南风: [-0.87, 0.5], 西南风: [0.87, 0.5], 西北风: [0.87, -0.5] };   // 吹向：东北风吹向西南
function beltModel(sunLatDeg, opts) {
  var ratio = opts && opts.ratio != null ? opts.ratio : 0.3, sh = Math.max(-GEO_TROPIC, Math.min(GEO_TROPIC, +sunLatDeg || 0)) * ratio;   // 直射点只在南北回归线之间
  return {
    shift: sh,
    belts: GEO_BELTS.map(function (b) {
      var move = function (lat) { return Math.abs(lat) >= 80 ? lat : lat + sh; };
      var lat0 = move(b[3]), lat1 = move(b[4]);
      var o = { name: b[0], kind: b[1], type: b[2], lat0: lat0, lat1: lat1, center: b[3] === -90 ? -90 : b[4] === 90 ? 90 : (lat0 + lat1) / 2, cls: b[1] === 'wind' ? GEO_AIR : b[5] ? GEO_HIGH : GEO_LOW };
      if (b[1] === 'pressure') o.high = b[5]; else { o.wind = b[5]; o.dir = GEO_WIND_DIR[b[5]]; }
      return o;
    }),
  };
}

// 地图上的气压带风带。(x, y)、unit、bounds 和 worldMap 相同，画在 worldMap 之后。
// opts = { unit, bounds, sunLat（直射点纬度，默认 0）, ratio（移动比例，见 beltModel）, labels（true 时在 labelLon 经度处写名称，默认 false）,
//          labelLon（气压带名称的经度，默认图的西边往东 12°；风带名称在它东边 260 设计像素，两列错开不互相挡，图太窄时同列）, focus（'pressure' / 'wind' / 'cells'：不是它的淡出）, spacing（风向箭头的经度间隔，默认 30）,
//          lines（压在色带上的纬线，同 worldMap，默认 ['equator']；不写名称）}
// 色带不透明，盖住 worldMap 的海陆和纬线，只留海岸线；纬度读 worldMap 写在图边的经纬网标注。
// 返回 { belts: beltModel 的 belts，每项加 y0、y1（图上纵坐标）}。
function pressureBelts(parent, x, y, opts) {
  opts = opts || {};
  var unit = opts.unit || 4, w = geoWindow(opts), b = w.b, box = geoBox(x, y, unit, b);
  var m = beltModel(opts.sunLat, opts), g = svgEl(parent, 'g', { 'clip-path': geoClip(parent, box) }, 'bd-geo-belts');
  // 色带平涂、不透明（照图 3.10、3.11），压住底图的海陆填色；海岸线另画一条细线压在色带上，地方仍认得出。
  // 层次从下到上：风带底色、气压带、海岸线、纬线、风向箭头、名称
  // 淡出用 .bd-geo-dim：色带换浅一档的实色、名称换灰字（不用透明度，和米黄底不混色，名称的白描边仍盖住下面的线）
  var dimP = opts.focus && opts.focus !== 'pressure' ? 'bd-geo-dim' : null, dimW = opts.focus && opts.focus !== 'wind' ? 'bd-geo-dim' : null;
  svgEl(g, 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] }, 'bd-geo-wind-belt');   // 风带底色；气压带淡出时也露出它
  var pg = svgEl(g, 'g', {}, dimP), coast = svgEl(g, 'g'), lines = svgEl(g, 'g'), wg = svgEl(g, 'g', {}, dimW);
  var ptext = svgEl(g, 'g', {}, dimP), wtext = svgEl(g, 'g', {}, dimW);
  var Y = function (lat) { return y - unit * lat; }, gap = opts.spacing || 30;
  var labelX = x + unit * (opts.labelLon == null ? b[0] + 12 : opts.labelLon), windX = labelX + 260 + 220 < box[2] ? labelX + 260 : labelX;
  var cpath = d3.geoPath(geoEquirect(x, y, unit, w.lon0).clipExtent([[box[0], box[1]], [box[2], box[3]]])), data = geoData();
  svgEl(coast, 'path', { d: cpath(data.land) }, 'bd-geo-coastline');
  var isles = cpath(data.islands);
  if (isles) svgEl(coast, 'path', { d: isles }, 'bd-geo-coastline');
  var lat = opts.lines || ['equator'], avoid = geoLatList(lat);
  geoLatLines(lines, box, y, unit, lat);
  m.belts.forEach(function (bt) {
    bt.y0 = Y(bt.lat0); bt.y1 = Y(bt.lat1);
    var band = { x: box[0], y: bt.y1, width: box[2] - box[0], height: bt.y0 - bt.y1 };
    if (bt.kind === 'pressure') {
      svgEl(pg, 'rect', band, bt.high ? 'bd-geo-high-belt' : 'bd-geo-low-belt');
    } else {
      // 箭头上下离纬线至少半个箭头宽（12 像素）：压在纬线上时在带内挪开，挪不开再缩短
      var half = Math.min(gap * 0.3, (bt.lat1 - bt.lat0) * 0.6), mid = null, pad = 12 / unit, edge = 4 / unit;
      for (var k = 0; k < 4; k++) {
        mid = geoClearLat((bt.lat0 + bt.lat1) / 2, bt.lat0 + half * 0.3 + edge, bt.lat1 - half * 0.3 - edge, half * 0.3 + pad, avoid);
        if (mid != null) break;
        half *= 0.75;
      }
      if (mid == null) mid = (bt.lat0 + bt.lat1) / 2;
      for (var lon = Math.ceil(b[0] / gap) * gap + gap / 2; lon < b[2]; lon += gap) {
        if (opts.labels && Math.abs(x + unit * lon - windX - 96) < 96 + unit * half + 16) continue;   // 名称下面不画箭头
        geoArrow(wg, [x + unit * (lon - bt.dir[0] * half), Y(mid - bt.dir[1] * half * 0.6)], [x + unit * (lon + bt.dir[0] * half), Y(mid + bt.dir[1] * half * 0.6)], bt.cls, 22);
      }
    }
    if (opts.labels) {
      var ly = Y(Math.max(-85, Math.min(85, bt.center))) + 11;
      if (ly > box[1] + 24 && ly < box[3] - 8) svgEl(bt.kind === 'pressure' ? ptext : wtext, 'text', { x: bt.kind === 'pressure' ? labelX : windX, y: ly }, 'bd-label', bt.name);
    }
  });
  return { belts: m.belts };
}

// 三圈环流剖面：纬度竖排（北在上，和地图共用 Y），高度向左，地面在右边贴着地图。(x, y) 是地面与赤道的交点。
// opts = { unit（每度纬度多少设计像素，和地图相同）, depth（空气层宽度，默认 66 × unit，在 220–300 之间）, sunLat（直射点纬度，环流圈跟着移动）, ratio,
//          labels（true 时在左边写气压带、风带名称，默认 true）, names（true 时圈内写低纬 / 中纬 / 高纬环流圈，默认 true）,
//          focus（'pressure' / 'wind' / 'cells'：其他淡出）}
// 照人教版选必 1 图 3.10 一直画：地面右边写 0°、30°、60°、90°（固定纬度，看得出各带移了多少）；空气层左边一列写上升、下沉、爬升和极锋。
// 从左到右：名称列（约 230 宽）、上升下沉列（约 90 宽）、空气层、地面、度数（约 90 宽），排版时留出来。
// 返回 { ground: [[x, y北极], [x, y南极]], left（最左边文字的左缘 x）, right（度数的右缘 x）, belts }。
function circulation(parent, x, y, opts) {
  opts = opts || {};
  // 空气层默认宽 66 × unit（夹在 220 到 300 之间）：纬度方向被压扁时圈也跟着变窄，不成扁长条
  var unit = opts.unit || 3, depth = opts.depth || Math.max(220, Math.min(300, unit * 66)), m = beltModel(opts.sunLat, opts), sh = m.shift;
  var Y = function (lat) { return y - unit * lat; };
  var g = svgEl(parent, 'g', {}, 'bd-geo-cells'), focus = opts.focus;
  svgEl(g, 'rect', { x: x - depth, y: Y(90), width: depth, height: unit * 180 }, 'bd-sky');   // 空气层
  // 淡出用 .bd-geo-dim（浅一档的实色、灰字），不用透明度
  var cellG = svgEl(g, 'g', {}, focus && focus !== 'cells' ? 'bd-geo-dim' : null);
  var presG = svgEl(g, 'g', {}, focus && focus !== 'pressure' ? 'bd-geo-dim' : null), windG = svgEl(g, 'g', {}, focus && focus !== 'wind' ? 'bd-geo-dim' : null);
  svgEl(g, 'line', { x1: x, y1: Y(90), x2: x, y2: Y(-90) }, 'bd-ink');   // 地面
  // 地面上的气压带：贴着地面一条色块，高压带绿、低压带紫
  m.belts.forEach(function (bt) {
    if (bt.kind === 'pressure') {
      svgEl(presG, 'rect', { x: x - 44, y: Y(bt.lat1), width: 44, height: unit * (bt.lat1 - bt.lat0) }, bt.high ? 'bd-geo-high-belt' : 'bd-geo-low-belt');
    }
  });
  // 地面右边的度数：固定在 0°、30°、60°、90°，不随气压带移动
  [-90, -60, -30, 0, 30, 60, 90].forEach(function (la) {
    svgEl(g, 'line', { x1: x, y1: Y(la), x2: x + 10, y2: Y(la) }, 'bd-ink');
    svgEl(g, 'text', { x: x + 16, y: Y(la) + 10 }, 'bd-geo-deg', geoLatText(la));
  });
  // 环流圈：上升处向左（升空），高空流向下沉处，下沉处向右（落地），近地面流回上升处。
  // 相邻两圈在同一纬度一起上升或下沉：两条线各让开 gap，这两条线上的箭头一个放在 35% 处、一个放在 65% 处，不并排相碰。
  // 圈的转角圆弧取圈高、圈宽较小者的 0.3，像图 3.10 的环形箭头；箭头按圈高缩小，竖边上不挤满
  var xl = x - depth + 20, xr = x - 60, gap = Math.max(12, unit * 2.2);
  [[sh, 30 + sh, '低纬环流圈'], [60 + sh, 30 + sh, '中纬环流圈'], [60 + sh, 90, '高纬环流圈'],
   [sh, -30 + sh, '低纬环流圈'], [-60 + sh, -30 + sh, '中纬环流圈'], [-60 + sh, -90, '高纬环流圈']].forEach(function (cdef, idx) {
    var rise = cdef[0], sink = cdef[1], dirn = sink > rise ? 1 : -1;
    var yr = Y(rise) - dirn * gap, ys = Y(sink) + dirn * gap, ch = Math.abs(ys - yr);
    var P = [[xr, yr], [xl, yr], [xl, ys], [xr, ys]];
    var rad = Math.min(ch, xr - xl) * 0.3, head = Math.max(12, Math.min(22, ch * 0.25)), d = '', at = xl + (xr - xl) * ((idx + 1) % 2 ? 0.35 : 0.65);
    for (var i = 0; i < 4; i++) {
      var p = P[i], n = P[(i + 1) % 4], q = P[(i + 3) % 4];
      var a = [p[0] + Math.sign(q[0] - p[0]) * rad, p[1] + Math.sign(q[1] - p[1]) * rad], bpt = [p[0] + Math.sign(n[0] - p[0]) * rad, p[1] + Math.sign(n[1] - p[1]) * rad];
      d += (i ? 'L' : 'M') + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + 'Q' + p[0] + ' ' + p[1].toFixed(1) + ' ' + bpt[0].toFixed(1) + ' ' + bpt[1].toFixed(1);
    }
    svgEl(cellG, 'path', { d: d + 'Z' }, 'bd-main bd-' + GEO_AIR);
    for (var j = 0; j < 4; j++) {
      var A = P[j], B = P[(j + 1) % 4], mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2;
      geoArrowHead(cellG, [j % 2 ? mx : at, my], [B[0] - A[0], B[1] - A[1]], GEO_AIR, head);   // 竖边的箭头在中点，横边的在 at
    }
    if (opts.names !== false && ch > 70 && xr - xl > 32 * cdef[2].length + 24) svgEl(cellG, 'text', { x: (xl + xr) / 2, y: (yr + ys) / 2 + 11, 'text-anchor': 'middle' }, 'bd-label', cdef[2]);
  });
  // 上升、下沉列：写在空气层左边，对着两圈共用的那条横边，用环流圈的品红，和左边的气压带、风带名称分开；60° 处另写极锋
  var vx = x - depth - 12;
  // 极锋写在爬升旁边空位多的一侧（往极地或往赤道）
  [[sh, '上升'], [30 + sh, '下沉'], [-30 + sh, '下沉'], [60 + sh, '爬升', 90], [-60 + sh, '爬升', -90]].forEach(function (v) {
    svgEl(cellG, 'text', { x: vx, y: Y(v[0]) + 11, 'text-anchor': 'end' }, 'bd-label bd-geo-motion', v[1]);
    if (!v[2]) return;
    var pole = Math.abs(Y(v[2]) - Y(v[0])) - gap, eq = unit * Math.abs(v[0] - (v[2] > 0 ? 30 : -30) - sh), up = (v[2] > 0) === (pole + gap >= eq);   // 一样多时往极地
    svgEl(cellG, 'text', { x: vx, y: Y(v[0]) + 11 + (up ? -40 : 40), 'text-anchor': 'end' }, 'bd-label bd-geo-motion', '极锋');
  });
  [[90, 1], [-90, -1]].forEach(function (v) { svgEl(cellG, 'text', { x: vx, y: Y(v[0]) + v[1] * gap + 11, 'text-anchor': 'end' }, 'bd-label bd-geo-motion', '下沉'); });
  // 名称列
  var kx = vx - 96;
  if (opts.labels !== false) {
    m.belts.forEach(function (bt) {
      var cy = Y(Math.max(-86, Math.min(86, bt.center))) + 11;
      svgEl(bt.kind === 'pressure' ? presG : windG, 'text', { x: kx, y: cy, 'text-anchor': 'end' }, 'bd-label', bt.name);
    });
  }
  return { ground: [[x, Y(90)], [x, Y(-90)]], left: (opts.labels !== false ? kx - 200 : vx - 72), right: x + 96, belts: m.belts };
}
function geoArrowHead(parent, at, dir, cls, size) {
  var a = Math.atan2(dir[1], dir[0]), cs = Math.cos(a), sn = Math.sin(a), h = size, wd = size * 0.55;
  var pt = function (u, v) { return (at[0] + u * cs - v * sn).toFixed(1) + ',' + (at[1] + u * sn + v * cs).toFixed(1); };
  svgEl(parent, 'polygon', { points: [pt(h / 2, 0), pt(-h / 2, wd), pt(-h / 2, -wd)].join(' ') }, 'bd-dot-' + cls);
}

// 时间轴：一条年份轴，上方画时段（航程、朝代），下方画事件点。(x, y) 是轴的左端。
// opts = { width（轴长，默认 1200）, from, to（年份范围）, step（刻度间隔，默认按长度自动取 1/5/10/50/100…）,
//          spans（时段 [{ name, from, to, cls（分类色名）, dim, current }]：时段不重叠的排在同一行，名称写在色条上方，互相挡住时自动换行）,
//          events（事件点 [{ at, name, cls }]，名称写在轴下方）, t（当前年份：画一条焦点色竖线）, bc（true 时负数年份写成「前 221」）}
// 返回 { X(year) → x, year(x) → 年份, y, top（最上面一行文字的顶边）}。拖动当前年份：handle 放在 [X(t), y]，axis: 'x'。
function timeAxis(parent, x, y, opts) {
  opts = opts || {};
  var W = opts.width || 1200, from = opts.from == null ? 0 : +opts.from, to = opts.to == null ? from + 100 : +opts.to;
  if (to <= from) to = from + 1;
  var X = function (t) { return x + (t - from) / (to - from) * W; };
  var yearText = function (t) { return opts.bc && t < 0 ? '前 ' + (-t) : String(t); };
  var g = svgEl(parent, 'g', {}, 'bd-geo-time');
  var step = opts.step;
  if (!step) { var raw = (to - from) / Math.max(1, W / 140); step = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000].find(function (s) { return s >= raw; }) || 1000; }
  svgEl(g, 'line', { x1: x, y1: y, x2: x + W, y2: y }, 'bd-main bd-guide');
  for (var t = Math.ceil(from / step) * step; t <= to + 1e-9; t += step) {
    svgEl(g, 'line', { x1: X(t), y1: y, x2: X(t), y2: y + 14 }, 'bd-aux bd-guide');
    svgEl(g, 'text', { x: X(t), y: y + 48, 'text-anchor': 'middle' }, 'bd-label bd-tick', yearText(t));
  }
  // 时段：按时间不重叠分行（色条），名称再按文字宽度分行
  var spans = (opts.spans || []).map(function (s) { return { s: s, x0: X(Math.max(from, s.from)), x1: X(Math.min(to, s.to)) }; });
  var barRows = [];
  spans.forEach(function (sp) {
    var r = 0;
    while (barRows[r] && barRows[r].some(function (o) { return o.x0 < sp.x1 && sp.x0 < o.x1; })) r++;
    (barRows[r] = barRows[r] || []).push(sp);
    sp.row = r;
  });
  var barH = 24, barTop = y - 12 - barRows.length * (barH + 6), labelRows = [];
  spans.forEach(function (sp) {
    var cls = sp.s.cls || 'cat-1', by = y - 12 - (sp.row + 1) * (barH + 6) + 6;
    var sg = svgEl(g, 'g', {}, sp.s.dim ? 'bd-dim' : null);
    svgEl(sg, 'rect', { x: sp.x0, y: by, width: Math.max(6, sp.x1 - sp.x0), height: barH, rx: 4 }, 'bd-fill-' + cls + ' bd-geo-span' + (sp.s.current ? ' bd-geo-span-current' : ''));
    var tw = 32 * String(sp.s.name).length + 16, cx = Math.max(x + tw / 2, Math.min(x + W - tw / 2, (sp.x0 + sp.x1) / 2));
    // 名称在色条上方逐行往上找空位；抬到第二行以上的名称用一条竖引线连回色条，引线经过的下面几行要空着
    var hit = function (k, a, c) { return labelRows[k] && labelRows[k].some(function (o) { return o[0] < c && a < o[1]; }); };
    // 引线的横坐标在色条和名称共有的范围里取，离名称中点最近、下面几行都空着的位置
    var lo = Math.max(sp.x0 + 4, cx - tw / 2 + 16), hi = Math.min(sp.x1 - 4, cx + tw / 2 - 16);
    var leadX = function (k) {
      for (var d = 0; lo <= hi && d <= hi - lo; d += 4) {
        for (var sgn = -1; sgn <= 1; sgn += 2) {
          var lx = Math.max(lo, Math.min(hi, cx + sgn * d));
          if (!d3.range(k).some(function (j) { return hit(j, lx - 10, lx + 10); })) return lx;
        }
      }
      return null;
    };
    var r = -1, lx = null;
    for (var k = 0; k <= labelRows.length && r < 0; k++) if (!hit(k, cx - tw / 2, cx + tw / 2) && (!k || (lx = leadX(k)) != null)) r = k;
    if (r < 0) for (k = 0; r < 0; k++) if (!hit(k, cx - tw / 2, cx + tw / 2)) r = k;   // 哪一行都拉不出引线时，只找能放下名称的最低一行
    (labelRows[r] = labelRows[r] || []).push([cx - tw / 2, cx + tw / 2]);
    var ty = barTop - 14 - r * 44;
    if (r && lx != null) {
      for (var j = 0; j < r; j++) labelRows[j].push([lx - 10, lx + 10]);
      svgEl(sg, 'line', { x1: lx, y1: by - 4, x2: lx, y2: ty + 10 }, 'bd-geo-leader');
    }
    svgEl(sg, 'text', { x: cx, y: ty, 'text-anchor': 'middle' }, 'bd-label', sp.s.name);
  });
  var top = barTop - 14 - Math.max(0, labelRows.length - 1) * 44 - 32;
  // 事件点：轴下方，名称互相挡住时往下错行
  var evRows = [];
  (opts.events || []).forEach(function (e) {
    var ex = X(e.at), tw = 32 * String(e.name).length + 16, r = 0;
    while (evRows[r] && evRows[r].some(function (o) { return o[0] < ex + tw / 2 && ex - tw / 2 < o[1]; })) r++;
    (evRows[r] = evRows[r] || []).push([ex - tw / 2, ex + tw / 2]);
    svgEl(g, 'circle', { cx: ex, cy: y, r: 10 }, 'bd-dot-' + (e.cls || 'subject') + ' bd-geo-stop');
    svgEl(g, 'text', { x: ex, y: y + 92 + r * 44, 'text-anchor': 'middle' }, 'bd-label', e.name);
  });
  if (opts.t != null) {
    var tx = X(Math.max(from, Math.min(to, +opts.t)));
    svgEl(g, 'line', { x1: tx, y1: barTop - 4, x2: tx, y2: y }, 'bd-main bd-observe');
  }
  return { X: X, year: function (px) { return from + (px - x) / W * (to - from); }, y: y, top: top };
}

// Three.js 地球贴图：返回一张等距圆柱的 canvas（海、陆、经纬网），宽 width（默认 2048），高为一半。
// 用法：new THREE.CanvasTexture(earthCanvas(2048))，贴到 Three.js 球体上。
function earthCanvas(width) {
  var W = width || 2048, H = W / 2, cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  var ctx = cv.getContext('2d'), css = getComputedStyle(document.documentElement);
  var col = function (n) { return css.getPropertyValue(n).trim(); };
  var proj = d3.geoEquirectangular().scale(W / (2 * Math.PI)).translate([W / 2, H / 2]), path = d3.geoPath(proj, ctx), data = geoData();
  ctx.fillStyle = col('--scene-water'); ctx.fillRect(0, 0, W, H);
  ctx.beginPath(); path(d3.geoGraticule().step([30, 30])()); ctx.strokeStyle = col('--surface'); ctx.lineWidth = W / 1024; ctx.stroke();
  ctx.beginPath(); path(data.land); path(data.islands); ctx.fillStyle = col('--scene-land'); ctx.fill();
  ctx.strokeStyle = col('--guide'); ctx.lineWidth = W / 1400; ctx.stroke();
  return cv;
}
