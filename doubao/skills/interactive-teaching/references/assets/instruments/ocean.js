// @requires vendor/d3-array.min.js vendor/d3-geo.min.js vendor/topojson-client.min.js vendor/land-110m.js vendor/land-islands.js instruments/geo.js instruments/atmos.js
/* 器材 · 世界气压与洋流地图：seaLevelPressure（1 月、7 月海平面气压分布，示意），oceanCurrents（世界表层洋流分布）。
 * 画在 geo.js 的 worldMap 上，(x, y)、unit、bounds 和 worldMap 相同（见 geo.js 文件头）；等压线用 atmos.js 的 atmosGrid、atmosContours。
 * 两幅图的数据都按人教版选择性必修 1 的插图手工整理，是示意：气压场由纬向气压带加几个高、低压中心叠成，洋流路径照图 4.9 描点。 */

var OCEAN_BOUNDS = [-30, -70, 330, 80];   // 教材世界图的范围：太平洋居中，中央经线 150°E

// —— 1 月、7 月海平面气压（人教版选择性必修 1 图 3.12、3.13）——
// 纬向气压带：[纬度, hPa] 节点，中间余弦插值；南半球副极地低压带终年很深，海陆交错少，基本呈带状
var OCEAN_ZONAL = {
  1: [[-90, 992], [-66, 984], [-55, 994], [-45, 1007], [-32, 1014], [-20, 1011], [-8, 1009], [5, 1010], [18, 1013], [32, 1016], [46, 1014], [60, 1009], [75, 1013], [90, 1016]],
  7: [[-90, 994], [-66, 984], [-55, 995], [-45, 1009], [-30, 1018], [-15, 1014], [0, 1010], [15, 1010], [30, 1012], [45, 1012], [60, 1010], [75, 1012], [90, 1013]],
};
// 高、低压中心：[名称, 经度, 纬度, 中心气压, 东西半径°, 南北半径°, 教材写的数值, 下垫面]。名称为空的只改气压场，不写字；数值为空的不写「高」「低」。
// 下垫面 'L' 的中心只在陆地上起作用、'S' 的只在海上（乘平滑后的陆地占比或海洋占比）：等压线沿大陆或海洋的范围走，在海岸附近收住，
// 1 月亚洲高压、北美冷高压把副极地低压带切断，只在海上留下阿留申低压、冰岛低压；7 月印度低压把副热带高压带切断（教材图 3.12、3.13）。
// 位置和数值照两幅图量取，是示意。
var OCEAN_CENTERS = {
  1: [['亚洲高压', 98, 47, 1037, 34, 15, 1036, 'L'], ['阿留申低压', -175, 52, 999, 26, 10, 1000, 'S'], ['冰岛低压', -28, 61, 999, 22, 9, 1000, 'S'],
    ['', -102, 45, 1023, 18, 11, null, 'L'], ['', -135, 30, 1021, 18, 8, 1020, 'S'], ['', -30, 32, 1021, 18, 8, null, 'S'], ['', 15, 30, 1018, 22, 8, null, 'L'],
    ['', 133, -23, 1004, 13, 9, 1006, 'L'], ['', 25, -17, 1007, 10, 8, null, 'L'], ['', -58, -18, 1007, 12, 10, null, 'L'],
    ['', -100, -32, 1021, 22, 8, 1020, 'S'], ['', -8, -30, 1021, 16, 7, 1020, 'S'], ['', 80, -32, 1021, 20, 7, 1020, 'S']],
  7: [['印度低压', 68, 29, 995, 30, 13, 996, 'L'], ['夏威夷高压', -148, 36, 1027, 26, 11, 1026, 'S'], ['亚速尔高压', -35, 35, 1027, 22, 10, 1026, 'S'],
    ['', -110, 36, 1007, 14, 9, null, 'L'], ['', 5, 24, 1007, 20, 8, null, 'L'], ['', 132, -27, 1022, 15, 8, 1020, 'L'], ['', 75, -32, 1025, 20, 8, 1024, 'S'],
    ['', -10, -28, 1025, 15, 8, 1024, 'S'], ['', -100, -32, 1021, 20, 8, 1020, 'S'], ['', 25, -28, 1020, 8, 6, null, 'L']],
};
// 图例分级：按教材两幅图的图例，各月不同。从低到高 8 级
var OCEAN_LEVELS = { 1: [1000, 1006, 1008, 1016, 1020, 1024, 1036], 7: [996, 1000, 1008, 1012, 1020, 1024, 1026] };
// 平滑的陆地占比（0 海，1 陆）：海陆数据按 1° 取样，经向、纬向各做两遍 4° 的平均，海岸两侧约 5° 内渐变
var OCEAN_MASK = null;
function oceanMask() {
  if (OCEAN_MASK) return OCEAN_MASK;
  var land = oceanLand(), nx = 360, ny = 180, m = new Float32Array(nx * ny), t = new Float32Array(nx * ny), R = 4;
  for (var j = 0; j < ny; j++) for (var i = 0; i < nx; i++) m[j * nx + i] = land(i - 179.5, 89.5 - j) ? 1 : 0;
  for (var pass = 0; pass < 2; pass++) {
    for (var j1 = 0; j1 < ny; j1++) for (var i1 = 0; i1 < nx; i1++) { var sx = 0; for (var k = -R; k <= R; k++) sx += m[j1 * nx + (i1 + k + nx) % nx]; t[j1 * nx + i1] = sx / (2 * R + 1); }
    for (var j2 = 0; j2 < ny; j2++) for (var i2 = 0; i2 < nx; i2++) { var sy = 0, n = 0; for (var k2 = -R; k2 <= R; k2++) { var jj = j2 + k2; if (jj >= 0 && jj < ny) { sy += t[jj * nx + i2]; n++; } } m[j2 * nx + i2] = sy / n; }
  }
  OCEAN_MASK = function (lon, lat) {
    var fx = geoWrap(lon, 0) + 179.5, fy = 89.5 - lat, i0 = Math.floor(fx), j0 = Math.max(0, Math.min(ny - 2, Math.floor(fy))), u = fx - i0, v = Math.max(0, Math.min(1, fy - j0));
    var at = function (i, j) { return m[j * nx + ((i % nx) + nx) % nx]; };
    return (at(i0, j0) * (1 - u) + at(i0 + 1, j0) * u) * (1 - v) + (at(i0, j0 + 1) * (1 - u) + at(i0 + 1, j0 + 1) * u) * v;
  };
  return OCEAN_MASK;
}
function oceanPressure(lon, lat, month) {
  var z = OCEAN_ZONAL[month], s = z[z.length - 1][1], mask = oceanMask(), here0 = mask(lon, lat);
  for (var i = 1; i < z.length; i++) if (lat <= z[i][0]) { var f = (lat - z[i - 1][0]) / (z[i][0] - z[i - 1][0]); s = z[i - 1][1] + (z[i][1] - z[i - 1][1]) * (1 - Math.cos(Math.PI * f)) / 2; break; }
  var zs = s;
  OCEAN_CENTERS[month].forEach(function (c) {
    var dl = geoWrap(lon - c[1], 0), dp = lat - c[2], here = zs;   // 中心的气压差按中心处纬向气压算
    for (var k = 1; k < z.length; k++) if (c[2] <= z[k][0]) { var g = (c[2] - z[k - 1][0]) / (z[k][0] - z[k - 1][0]); here = z[k - 1][1] + (z[k][1] - z[k - 1][1]) * (1 - Math.cos(Math.PI * g)) / 2; break; }
    var w = c[7] === 'L' ? here0 : c[7] === 'S' ? 1 - here0 : 1;
    s += (c[3] - here) * w * Math.exp(-(dl * dl) / (2 * c[4] * c[4]) - (dp * dp) / (2 * c[5] * c[5]));
  });
  return s;
}
// 闭合线围的面积（设计像素²）：太小的圈是气压场的毛刺，不画
function oceanArea(pts) { var a = 0; for (var i = 1; i < pts.length; i++) a += pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1]; return Math.abs(a) / 2; }

// (x, y)、unit、bounds 和 worldMap 相同；默认 bounds 是教材的太平洋居中世界图。
// opts = { month（1 / 7，默认 1）, unit, bounds, fill（默认 true：按教材图例分 8 级填色）, lines（默认 true：画分级处的等压线）,
//          labels（默认 true：高 / 低和中心数值、图例）, names（true 时在亚洲高压、阿留申低压等主要中心下写名称）, map（默认 true：先画 worldMap；false 时叠在已有底图上）}
// 返回 { project(lon, lat) → [x, y], box, p(lon, lat) → hPa（示意值）, centers: { 名称: [x, y] }（names 为 true 时才写进去的几个中心）}。
function seaLevelPressure(parent, x, y, opts) {
  opts = opts || {};
  var month = +opts.month === 7 ? 7 : 1, unit = opts.unit || 4.5, b = opts.bounds || OCEAN_BOUNDS, labels = opts.labels !== false;
  var mo = { unit: unit, bounds: b, graticule: 30, lines: [], labels: labels ? true : false };
  var M = opts.map === false ? { project: function (lon, lat) { return [x + unit * geoWrap(lon, (b[0] + b[2]) / 2), y - unit * lat]; }, box: geoBox(x, y, unit, b) } : worldMap(parent, x, y, mo);
  var box = M.box, lon0 = (b[0] + b[2]) / 2;
  var g = svgEl(parent, 'g', { 'clip-path': geoClip(parent, box) }, 'bd-atmos-slp');
  var P = function (px, py) { return oceanPressure((px - x) / unit, (y - py) / unit, month); };
  // 网格比图大一圈，最外一圈压到最低值以下，每条分级线都在图里闭合，填色才能用 evenodd 一层层叠上去
  var st = 2 * unit, grid = atmosGrid(P, box[0] - st, box[1] - st, box[2] - box[0] + 2 * st, box[3] - box[1] + 2 * st, st, 900);
  var levels = OCEAN_LEVELS[month];
  if (opts.fill !== false) {
    svgEl(g, 'rect', { x: box[0], y: box[1], width: box[2] - box[0], height: box[3] - box[1] }, 'bd-atmos-slp-1');
    levels.forEach(function (lv, i) {
      var d = atmosContours(grid, lv).filter(function (l) { return oceanArea(l.pts) > 600; }).map(function (l) { return atmosPolyD(l.pts, true); }).join('');
      if (d) svgEl(g, 'path', { d: d, 'fill-rule': 'evenodd' }, 'bd-atmos-slp-' + (i + 2));
    });
  }
  // 海岸线、经纬网、赤道和回归线压在色块上
  var proj = geoEquirect(x, y, unit, lon0).clipExtent([[box[0], box[1]], [box[2], box[3]]]), path = d3.geoPath(proj), data = geoData();
  svgEl(g, 'path', { d: path(d3.geoGraticule().extent([[-180, -89.999], [180, 89.999]]).step([30, 30])()) }, 'bd-atmos-slp-grid');
  svgEl(g, 'path', { d: path(data.land) }, 'bd-atmos-slp-coast');
  var isl = path(data.islands);
  if (isl) svgEl(g, 'path', { d: isl }, 'bd-atmos-slp-coast');
  if (opts.lines !== false) {
    var lg = svgEl(g, 'g', {});
    var raw = atmosGrid(P, box[0], box[1], box[2] - box[0], box[3] - box[1], st);
    levels.forEach(function (lv) { atmosContours(raw, lv).forEach(function (l) { if (!l.closed || oceanArea(l.pts) > 600) svgEl(lg, 'path', { d: atmosPolyD(l.pts, l.closed) }, 'bd-atmos-slp-line'); }); });
  }
  [['equator', '赤道'], ['tropics']].forEach(function (k) {
    (GEO_LINES[k[0]] || []).forEach(function (l) {
      var ly = y - unit * l[0];
      svgEl(g, 'line', { x1: box[0], y1: ly, x2: box[2], y2: ly }, k[0] === 'equator' ? 'bd-aux bd-guide' : 'bd-aux bd-guide bd-dash');
    });
  });
  var centers = {};
  if (labels) {
    var tg = svgEl(g, 'g', {});
    OCEAN_CENTERS[month].forEach(function (c) {
      if (c[6] == null) return;
      // 中心落在图边上（如太平洋居中图里的亚速尔高压）时，字往图里挪，离图框留 24
      var q = M.project(c[1], c[2]), qx = Math.max(box[0] + 60, Math.min(box[2] - 60, q[0]));
      if (q[1] < box[1] + 30 || q[1] > box[3] - 40) return;
      svgEl(tg, 'text', { x: qx.toFixed(1), y: (q[1] + 2).toFixed(1), 'text-anchor': 'middle' }, 'bd-label', c[3] > 1012 ? '高' : '低');
      svgEl(tg, 'text', { x: qx.toFixed(1), y: (q[1] + 30).toFixed(1), 'text-anchor': 'middle' }, 'bd-label bd-tick bd-atmos-slp-value', atmosHpa(c[6], 0));
      if (opts.names && c[0]) {   // 名称居中写在数值下面，靠近图边时往里挪，不出图框
        var hw = c[0].length * 16 + 8, nx = Math.max(box[0] + hw + 24, Math.min(box[2] - hw - 24, q[0]));
        svgEl(tg, 'text', { x: nx.toFixed(1), y: (q[1] + 64).toFixed(1), 'text-anchor': 'middle' }, 'bd-label', c[0]);
        centers[c[0]] = [q[0], q[1]];
      }
    });
  }
  // 图例：图框下方一行色块，从低到高，分级的数值写在色块交界处下面；不进图框，不挡高、低压中心
  if (labels) {
    var n = levels.length + 1, sw = 72, sh = 26, lx = box[0] + 230, ly = box[3] + 84;
    svgEl(parent, 'text', { x: box[0], y: ly + 22 }, 'bd-label bd-tick bd-atmos-legend-text', '海平面气压/hPa');
    for (var i = 0; i < n; i++) svgEl(parent, 'rect', { x: lx + i * sw, y: ly, width: sw, height: sh }, 'bd-atmos-slp-' + (i + 1));
    svgEl(parent, 'rect', { x: lx, y: ly, width: n * sw, height: sh }, 'bd-atmos-legend-frame');
    levels.forEach(function (lv, i) { svgEl(parent, 'text', { x: lx + (i + 1) * sw, y: ly + sh + 30, 'text-anchor': 'middle' }, 'bd-label bd-tick bd-atmos-legend-text', atmosHpa(lv, 0)); });
  }
  return { project: M.project, box: box, p: function (lon, lat) { return oceanPressure(lon, lat, month); }, centers: centers };
}

// —— 世界表层洋流（人教版选择性必修 1 图 4.9，北半球冬季；北印度洋夏季按图 4.9 小图）——
// 每条：[名称, 'W' 暖流 / 'C' 寒流, 所属大洋环流（数组）, 路径 [[经度, 纬度], …]（顺流向）, 名称位置 [经度, 纬度]（null 不写名称）]
// 路径照教材图描点，只放在海上（开发时用 seaCheck 查过）。同名的几段（各大洋的北赤道暖流）名称各写一次。
var OCEAN_CURRENTS = [
  // 太平洋
  ['北赤道暖流', 'W', ['北太平洋'], [[-108, 15], [-125, 13], [-145, 13], [-165, 13.5], [175, 14], [155, 14], [138, 14], [126, 15]], [180, 18.5]],
  ['日本暖流', 'W', ['北太平洋'], [[125, 17], [123.5, 21], [123.5, 25], [127, 29], [132, 31.5], [137, 33], [141, 35.5], [145, 37.5]], [138.5, 26]],
  ['北太平洋暖流', 'W', ['北太平洋'], [[147, 39], [160, 40.5], [175, 41.5], [-170, 42.5], [-155, 43.5], [-140, 45], [-131, 46.5]], [-178, 47.5]],
  ['加利福尼亚寒流', 'C', ['北太平洋'], [[-129, 44], [-127, 38], [-122.5, 32], [-117, 26], [-112, 20], [-109, 16]], [-142, 30]],
  ['阿拉斯加暖流', 'W', [], [[-133, 50], [-138, 55], [-145, 57.5], [-150, 56.5], [-157, 55]], [-150, 53]],
  ['千岛寒流', 'C', [], [[166, 57], [162, 53.5], [157, 49.5], [152, 45.5], [147, 41.5]], [170, 52]],
  ['赤道逆流', 'W', [], [[128, 6.5], [145, 6.5], [165, 6.5], [-175, 6.5], [-155, 6.5], [-135, 6.5], [-115, 6.5], [-95, 6.5]], [-140, 9]],
  ['南赤道暖流', 'W', ['南太平洋'], [[-86, -3], [-100, -4], [-120, -5], [-140, -6], [-160, -7.5], [178, -9.5], [170, -11.8], [162, -13.5], [157, -14.5]], [-150, -9.5]],
  ['东澳大利亚暖流', 'W', ['南太平洋'], [[156, -15], [155, -20], [154.5, -25], [154.5, -30], [153, -35], [151.5, -39]], [167, -28]],
  ['秘鲁寒流', 'C', ['南太平洋'], [[-79, -45], [-76, -37], [-74, -29], [-73, -21], [-77.5, -14], [-82.5, -7], [-86, -2]], [-92, -24]],
  ['西风漂流', 'C', ['南太平洋', '南大西洋', '南印度洋'], [[-64, -55], [-45, -49], [-25, -46], [-5, -45], [15, -43.5], [35, -44], [55, -44.5], [75, -45], [95, -45.5], [115, -46], [135, -47.5], [155, -49.5], [175, -51], [-165, -52], [-145, -52], [-125, -51], [-105, -50], [-88, -48]], [-140, -48]],
  ['南极环流', 'C', [], [[-170, -67], [165, -65.5], [135, -63.5], [105, -62.5], [75, -63], [45, -64], [15, -65], [-15, -66.5], [-42, -67]], [120, -60]],
  ['南极环流', 'C', [], [[-78, -67.5], [-100, -68], [-125, -68.5], [-150, -69], [-175, -69]], null],
  // 大西洋
  ['北赤道暖流', 'W', ['北大西洋'], [[-22, 16], [-35, 15], [-48, 15], [-59, 15]], [-50, 19.8]],
  ['墨西哥湾暖流', 'W', ['北大西洋'], [[-92, 25.5], [-86, 24.8], [-83.5, 24.2], [-81.3, 23.9], [-79.9, 24.9], [-79.7, 27], [-79, 31], [-76, 34], [-72, 37], [-65, 39.5], [-55, 41], [-46, 43]], [-62, 34]],
  ['北大西洋暖流', 'W', ['北大西洋'], [[-44, 45], [-35, 48.5], [-25, 52], [-15, 56], [-8, 60], [0, 63], [8, 66.5], [15, 70], [25, 72.3], [38, 72.5]], [-28, 57]],
  ['加那利寒流', 'C', ['北大西洋'], [[-15, 43], [-15.5, 36], [-19.5, 30], [-21, 24], [-22.5, 19]], [-26.5, 33]],
  ['拉布拉多寒流', 'C', [], [[-62, 72], [-59, 65], [-56.5, 58], [-53, 52.5], [-50, 47]], [-48, 58]],
  ['东格陵兰寒流', 'C', [], [[-8, 78], [-14, 74], [-19.5, 70], [-26, 67], [-34, 64], [-42, 59.3]], [-10, 71.5]],
  ['几内亚暖流', 'W', [], [[-25, 7], [-15, 6.5], [-9, 4.3], [-3, 4], [3, 4.2], [7, 3.6]], [-12, -0.5]],
  ['南赤道暖流', 'W', ['南大西洋'], [[8, -3], [0, -3], [-10, -4], [-20, -5], [-30, -6.5], [-33.5, -8.5]], [-12, -7.5]],
  ['巴西暖流', 'W', ['南大西洋'], [[-34, -11], [-36, -15], [-38, -20], [-41, -25], [-45.5, -30], [-50, -36], [-53, -40]], [-34, -27]],
  ['福克兰寒流', 'C', [], [[-66, -56], [-62, -51], [-58.5, -46], [-55.5, -40]], [-52, -50]],
  ['本格拉寒流', 'C', ['南大西洋'], [[17, -38], [14, -32], [12, -25], [10, -18], [8, -11], [6, -5]], [2, -20]],
  // 印度洋
  ['南赤道暖流', 'W', ['南印度洋'], [[110, -12], [95, -12], [80, -13], [65, -14], [54, -15]], [92, -16]],
  ['厄加勒斯暖流', 'W', ['南印度洋'], [[42, -13], [40.5, -20], [36, -26], [33, -30], [29, -33], [25, -35.8], [21, -37]], [50, -31]],
  ['西澳大利亚寒流', 'C', ['南印度洋'], [[115, -40], [111, -33], [110, -27], [108, -20], [105, -15]], [100, -30]],
];
// 北印度洋季风洋流：冬季逆时针（向西），夏季顺时针（向东）
var OCEAN_MONSOON = {
  winter: [['季风洋流', 'W', ['北印度洋'], [[98, 5.5], [90, 6], [82, 5.5], [75, 6.5], [68, 8], [60, 9], [53, 9.5], [50, 7], [47.5, 3.5], [44, 0], [42, -3]], [64, 3.5]],
    ['赤道逆流', 'W', ['北印度洋'], [[44, -4], [55, -3.5], [70, -3], [85, -3], [97, -3.5]], [62, -7]]],
  summer: [['季风洋流', 'W', ['北印度洋'], [[42, -3], [45, 1], [49, 5.5], [52, 9.5], [57, 12.5], [62, 12.5], [68, 10.5], [74, 7], [79, 4.5], [86, 4], [91, 4.2], [94, 4.5]], [66, 15]]],
};
var OCEAN_FISHERIES = [['北海道渔场', 146, 41.5], ['纽芬兰渔场', -50, 45.5], ['北海渔场', 3, 56], ['秘鲁渔场', -81, -10]];

// (x, y)、unit、bounds 和 worldMap 相同；默认 bounds 是教材的太平洋居中世界图，大西洋在图的东西两边切开，跨边的洋流两边各画一段。
// opts = { unit, bounds, season（'winter' / 'summer'：北印度洋季风洋流，默认 'winter'）, names（默认 true；false 不写；数组时只写列出的）,
//          focus（洋流名或大洋环流名「北太平洋」「南大西洋」……，可以是数组：其余淡出）, fisheries（true 时标四大渔场）,
//          labels（默认 true：图下写图例「暖流」「寒流」）, map（默认 true：先画 worldMap；false 时叠在已有底图上）}
// 暖流红、寒流绿（教材配色），沿流向画一串箭头。名称先放在登记的位置，压到陆地、洋流、纬线名称或别的名称时，紧贴本条洋流两侧找一处海上的空位，找不到就不写。
// 返回 { project, box, currents: { 名称: [x, y]（名称中心；没写名称的取路径中点）}, fisheries: { 名称: [x, y] } }。
function oceanCurrents(parent, x, y, opts) {
  opts = opts || {};
  var unit = opts.unit || 4.5, b = opts.bounds || OCEAN_BOUNDS, lon0 = (b[0] + b[2]) / 2, labels = opts.labels !== false;
  var M = opts.map === false ? null : worldMap(parent, x, y, { unit: unit, bounds: b, graticule: 30, lines: ['equator', 'tropics', 'polar'], labels: labels });
  var box = M ? M.box : geoBox(x, y, unit, b);
  var project = function (lon, lat) { return [x + unit * geoWrap(lon, lon0), y - unit * lat]; };
  var g = svgEl(parent, 'g', { 'clip-path': geoClip(parent, box) }, 'bd-atmos-currents');
  var list = OCEAN_CURRENTS.concat(OCEAN_MONSOON[opts.season === 'summer' ? 'summer' : 'winter']);
  var focus = opts.focus == null ? null : [].concat(opts.focus), names = opts.names;
  var seg = Math.min(120, Math.max(48, unit * 14)), gap = Math.min(20, Math.max(10, unit * 2.6)), head = Math.min(24, Math.max(14, unit * 3.4));   // 箭头随比例尺放大，放大图里封顶
  var out = {}, jobs = [], seen = {}, paths = [];
  list.forEach(function (c, ci) {
    var cls = c[1] === 'W' ? 'atmos-warm-current' : 'atmos-cold-current';
    var dim = focus && focus.indexOf(c[0]) < 0 && !c[2].some(function (o) { return focus.indexOf(o) >= 0; });
    var cg = svgEl(g, 'g', { 'data-part': c[0] }, dim ? 'bd-dim' : null);
    // 经度连续展开，再整体移进图的经度窗口；跨图边的左右各画一份，只留图框左右各 seg 以内的部分
    var U = [], shown = [];
    c[3].forEach(function (p, i) { var u = p[0]; if (i) { var d = u - U[i - 1][0]; d -= 360 * Math.round(d / 360); u = U[i - 1][0] + d; } U.push([u, p[1]]); });
    var off = geoWrap(U[0][0], lon0) - U[0][0];
    [-360, 0, 360].forEach(function (k) {
      var run = [];
      oceanSmooth(U.map(function (p) { return [x + unit * (p[0] + off + k), y - unit * p[1]]; })).concat([null]).forEach(function (q) {
        if (q && q[0] >= box[0] - seg && q[0] <= box[2] + seg && q[1] >= box[1] - seg && q[1] <= box[3] + seg) { run.push(q); paths.push([q[0], q[1], ci]); if (q[0] > box[0] && q[0] < box[2] && q[1] > box[1] && q[1] < box[3]) shown.push(q); return; }
        if (run.length > 1) oceanChain(cg, run, cls, seg, gap, head);
        run = [];
      });
    });
    var key = c[0] + c[2].join(), want = names !== false && (!Array.isArray(names) || names.indexOf(c[0]) >= 0);
    if (want && c[4] && !seen[key] && shown.length) { seen[key] = true; jobs.push({ c: c, g: cg, pts: shown, id: ci }); }
    if (!out[c[0]] && shown.length) out[c[0]] = shown[Math.floor(shown.length / 2)];
  });
  // 名称避让：不压陆地、不压任何一条洋流的箭头、不压纬线名称和别的名称（名称左右留 24，不会连读成一个词），离本条洋流比离别的洋流近；
  // 先试登记的位置，再沿本条洋流两侧紧贴着找；横排、竖排都找不到完全空的地方时不写这个名称
  var taken = [], land = oceanLand(), nh = 13, pad = 12;   // nh：名称每个字的半宽，和 --atmos-current-name 的字号一致
  var dense = [];   // 洋流路径按 8 设计像素取点
  for (var pi = 1; pi < paths.length; pi++) {
    var pa = paths[pi - 1], pb = paths[pi], pl = Math.hypot(pb[0] - pa[0], pb[1] - pa[1]);
    if (pl > 40 || pa[2] !== pb[2]) continue;   // 两条洋流之间、图两边之间的跳跃
    for (var t = 0; t < pl; t += 8) dense.push([pa[0] + (pb[0] - pa[0]) * t / pl, pa[1] + (pb[1] - pa[1]) * t / pl, pa[2]]);
  }
  if (labels && M) ['equator', 'tropics', 'polar'].forEach(function (k) {   // worldMap 把纬线名称写在图框右端、线的上方
    (GEO_LINES[k] || []).forEach(function (l) { var ly = y - unit * l[0]; if (ly > box[1] && ly < box[3]) taken.push([box[2] - 12 - l[1].length * 28 - 8, ly - 40, box[2], ly - 2]); });
  });
  var overLand = function (r) {
    var n = 0;
    var nx = Math.max(2, Math.ceil((r[2] - r[0]) / 12)), ny = Math.max(2, Math.ceil((r[3] - r[1]) / 12));   // 每 12 设计像素取一点
    for (var i = 0; i <= nx; i++) for (var j = 0; j <= ny; j++) { var px = r[0] + (r[2] - r[0]) * i / nx, py = r[1] + (r[3] - r[1]) * j / ny; if (land((px - x) / unit, (y - py) / unit)) n++; }
    return n;
  };
  // 压陆地的取样点不超过 landMax；from、id 给了时，从本条洋流上的 from 到名称之间也不能隔着别的洋流
  var clear = function (r, landMax, from, id) {
    if (r[0] < box[0] + 4 || r[2] > box[2] - 4 || r[1] < box[1] + 4 || r[3] > box[3] - 4) return false;
    if (taken.some(function (o) { return r[0] < o[2] + 24 && r[2] > o[0] - 24 && r[1] < o[3] + pad && r[3] > o[1] - pad; })) return false;
    if (dense.some(function (q) { return q[0] > r[0] - 3 && q[0] < r[2] + 3 && q[1] > r[1] - 3 && q[1] < r[3] + 3; })) return false;
    if (id != null) {   // 离本条洋流比离别的洋流近，名称不会被读成旁边那一条
      var dOwn = Infinity, dOther = Infinity;
      dense.forEach(function (q) {
        var d = Math.hypot(Math.max(r[0] - q[0], 0, q[0] - r[2]), Math.max(r[1] - q[1], 0, q[1] - r[3]));
        if (q[2] === id) dOwn = Math.min(dOwn, d); else dOther = Math.min(dOther, d);
      });
      if (dOwn > dOther || dOwn > (from ? 40 : 60)) return false;
    }
    if (from) {
      var cx = (r[0] + r[2]) / 2, cy = (r[1] + r[3]) / 2;
      if (dense.some(function (q) {
        if (q[2] === id) return false;
        var dx = cx - from[0], dy = cy - from[1], l2 = dx * dx + dy * dy || 1, t2 = Math.max(0, Math.min(1, ((q[0] - from[0]) * dx + (q[1] - from[1]) * dy) / l2));
        return Math.hypot(q[0] - from[0] - t2 * dx, q[1] - from[1] - t2 * dy) < 8;
      })) return false;
    }
    return overLand(r) <= landMax;
  };
  // cands：[中心, 法向]，法向为空的是登记的位置；有法向的把名称推到离洋流线一个名称半宽 + 14 / + 34 的地方
  // 先找完全不压陆地的横排、竖排位置，再放宽到略压海岸（不超过 6 个取样点）
  // 竖排只给南北走向的一段用（推开的方向接近东西向），横着流的洋流下面挂一列竖字读不出是哪一条
  var place = function (name, cands, id) {
    var hit = null;
    [[false, 0], [true, 0], [false, 6], [true, 6]].some(function (mode) {
      var vert = mode[0], hw = vert ? 17 : name.length * nh + 4, hh = vert ? name.length * 13 + 4 : 16;
      return cands.some(function (c) {
        if (vert && (!c[1] || Math.abs(c[1][0]) < 0.9)) return false;
        return (c[1] ? [10, 30, 56] : [0]).some(function (o) {
          var sup = c[1] ? hw * Math.abs(c[1][0]) + hh * Math.abs(c[1][1]) + o : 0;
          var cx = c[0][0] + (c[1] ? c[1][0] * sup : 0), cy = c[0][1] + (c[1] ? c[1][1] * sup : 0), r = [cx - hw, cy - hh, cx + hw, cy + hh];
          if (!clear(r, mode[1], c[1] ? c[0] : null, id)) return false;
          hit = { at: [cx, cy], r: r, vert: vert }; return true;
        });
      });
    });
    if (hit) taken.push(hit.r);
    return hit;
  };
  var write = function (parent2, p, name) {
    if (!p.vert) return svgEl(parent2, 'text', { x: p.at[0].toFixed(1), y: (p.at[1] + 9).toFixed(1), 'text-anchor': 'middle' }, 'bd-label bd-atmos-current-name', name);
    var t = svgEl(parent2, 'text', { x: p.at[0].toFixed(1), y: (p.at[1] - name.length * 13 + 22).toFixed(1), 'text-anchor': 'middle' }, 'bd-label bd-atmos-current-name');
    name.split('').forEach(function (ch, i) { svgEl(t, 'tspan', { x: p.at[0].toFixed(1), dy: i ? 26 : 0 }, null, ch); });
    return t;
  };
  var fish = {};
  if (opts.fisheries) OCEAN_FISHERIES.forEach(function (f) {
    var q = project(f[1], f[2]), fg = svgEl(g, 'g', { 'data-part': f[0] });
    svgEl(fg, 'circle', { cx: q[0].toFixed(1), cy: q[1].toFixed(1), r: 14 }, 'bd-atmos-fishery');
    taken.push([q[0] - 16, q[1] - 16, q[0] + 16, q[1] + 16]);
    fish[f[0]] = q;
  });
  if (opts.fisheries) OCEAN_FISHERIES.forEach(function (f) {   // 渔场名称紧贴圆点四周；渔场名可以压洋流线（渔场就在寒暖流交汇处），不压陆地和别的名称
    var q = fish[f[0]], fg = g.querySelector('[data-part="' + f[0] + '"]'), hw = f[0].length * nh + 4, hit = null, bn = Infinity;
    [[q[0] + hw + 22, q[1]], [q[0] - hw - 22, q[1]], [q[0], q[1] + 40], [q[0], q[1] - 40]].some(function (c) {   // 都压陆地时取压得最少的一处
      var r = [c[0] - hw, c[1] - 16, c[0] + hw, c[1] + 16], n = overLand(r);
      if (r[0] < box[0] + 4 || r[2] > box[2] - 4 || r[1] < box[1] + 4 || r[3] > box[3] - 4 || n >= bn) return false;
      if (taken.some(function (o) { return r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]; })) return false;
      hit = { at: c, r: r }; bn = n; return n <= 2;
    });
    if (hit) { taken.push(hit.r); write(fg, hit, f[0]); }
  });
  // 先放登记位置正好空着的名称（登记位置是照教材挑的，只试横排），再给其余的沿洋流找位置
  jobs = jobs.filter(function (j) {
    var p = place(j.c[0], [[project(j.c[4][0], j.c[4][1]), null]], j.id);
    if (!p) return true;
    write(j.g, p, j.c[0]); out[j.c[0]] = p.at;
    return false;
  });
  jobs.forEach(function (j) {
    var c = j.c, a = project(c[4][0], c[4][1]), cands = [[a, null]], pts = j.pts;
    // 沿洋流从登记位置最近的点往两头找
    var near = 0;
    pts.forEach(function (q, i) { if (Math.hypot(q[0] - a[0], q[1] - a[1]) < Math.hypot(pts[near][0] - a[0], pts[near][1] - a[1])) near = i; });
    var order = pts.map(function (_, i) { return i; }).sort(function (p, q) { return Math.abs(p - near) - Math.abs(q - near); });
    order.forEach(function (i) {
      if (i % 2) return;
      var p0 = pts[Math.max(0, i - 2)], p1 = pts[Math.min(pts.length - 1, i + 2)], dx = p1[0] - p0[0], dy = p1[1] - p0[1], l = Math.hypot(dx, dy) || 1;
      if (l > 80) return;   // 跨图边的两段之间
      cands.push([pts[i], [-dy / l, dx / l]], [pts[i], [dy / l, -dx / l]]);
      [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function (v) { cands.push([pts[i], v]); });   // 正东西南北：斜着推出去的名称容易压到相邻的洋流
    });
    var p = place(c[0], cands, j.id);
    if (!p) return;
    write(j.g, p, c[0]);
    out[c[0]] = p.at;
  });
  if (labels) {   // 图例：图框下面右侧一行，暖流、寒流各一个箭头
    var ly = box[3] + 92, lx = box[2] - 300;
    [['暖流', 'atmos-warm-current'], ['寒流', 'atmos-cold-current']].forEach(function (k, i) {
      var xx = lx + i * 160;
      oceanChain(parent, [[xx + 64, ly], [xx, ly]], k[1], 80, 0, head);
      svgEl(parent, 'text', { x: xx + 80, y: ly + 10 }, 'bd-label bd-atmos-current-name', k[0]);
    });
  }
  return { project: project, box: box, currents: out, fisheries: fish };
}
// 陆地查询（经度、纬度 → 是否陆地）：把海陆数据画到 720 × 360 的画布上（0.5°一格），名称避让用
var OCEAN_LAND = null;
function oceanLand() {
  if (OCEAN_LAND) return OCEAN_LAND;
  var cv = document.createElement('canvas'), ctx = cv.getContext('2d'), data = geoData();
  cv.width = 720; cv.height = 360;
  if (!ctx) return function () { return false; };
  var path = d3.geoPath(d3.geoEquirectangular().scale(360 / Math.PI).translate([360, 180]), ctx);
  ctx.beginPath(); path(data.land); path(data.islands); ctx.fill();
  var px = ctx.getImageData(0, 0, 720, 360).data;
  OCEAN_LAND = function (lon, lat) {
    var i = Math.floor((geoWrap(lon, 0) + 180) * 2), j = Math.floor((90 - lat) * 2);
    return i >= 0 && i < 720 && j >= 0 && j < 360 && px[(j * 720 + i) * 4 + 3] > 0;
  };
  return OCEAN_LAND;
}
// 折线 → 平滑曲线的采样点（Catmull-Rom，每段 8 个点）
function oceanSmooth(pts) {
  if (pts.length < 3) return pts;
  var out = [];
  for (var i = 0; i < pts.length - 1; i++) {
    var p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    for (var k = 0; k < 8; k++) {
      var t = k / 8, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map(function (j) { return 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3); }));
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}
// 沿曲线画一串箭头：每段长 seg、段间空 gap，段尾一个三角头（教材洋流图的画法）
function oceanChain(parent, pts, cls, seg, gap, head) {
  var S = [0];
  for (var i = 1; i < pts.length; i++) S.push(S[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  var total = S[S.length - 1], at = function (s) {
    for (var j = 1; j < pts.length; j++) if (S[j] >= s) { var f = (s - S[j - 1]) / ((S[j] - S[j - 1]) || 1); return [pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * f, pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * f]; }
    return pts[pts.length - 1];
  };
  var n = Math.max(1, Math.round((total + gap) / (seg + gap))), L = (total - gap * (n - 1)) / n;
  for (var k = 0; k < n; k++) {
    var s0 = k * (L + gap), s1 = s0 + L, q = [];
    for (var s = s0; s < s1 - head * 0.7; s += 6) q.push(at(s));
    q.push(at(s1 - head * 0.7));
    var tip = at(s1), pre = at(Math.max(s0, s1 - head));
    if (q.length > 1) svgEl(parent, 'polyline', { points: q.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, 'bd-atmos-chain bd-' + cls);
    atmosHead(parent, tip, [tip[0] - pre[0], tip[1] - pre[1]], cls, head);
  }
}
