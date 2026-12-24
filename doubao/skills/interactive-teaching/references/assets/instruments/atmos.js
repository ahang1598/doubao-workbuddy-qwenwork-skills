/* 器材 · 天气系统与风带洋流模式：front（锋面剖面、锋线），isobars（等压线图，可叠锋线、判读风向），cyclone（气旋与反气旋），
 * gyreModel（全球风带和洋流模式）；不画图的工具 atmosGrid + atmosContours（气压场取格点、算等值线）、atmosHpa（气压数值写法），画锋线符号的 atmosFrontLine。
 * 依赖 components.js 的 svgEl、textWidth 和 art.js 的 artDefs（高亮描边）。名称按教材就地写在结构旁。坐标都是设计像素，北在上。 */

// 气压数值按教材写法，千位后空一格：1012.5 → 「1 012.5」
function atmosHpa(v, digits) {
  var s = (+v).toFixed(digits == null ? 1 : digits), i = s.indexOf('.'), int = i < 0 ? s : s.slice(0, i);
  return (int.length > 3 ? int.slice(0, int.length - 3) + ' ' + int.slice(-3) : int) + (i < 0 ? '' : s.slice(i));
}

// 直线箭头：从 a 到 b，线加三角头，cls 是颜色类名（如 'geo-wind'）
function atmosArrow(parent, a, b, cls, size, lineCls) {
  var dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len, h = size || 22;
  svgEl(parent, 'line', { x1: a[0].toFixed(1), y1: a[1].toFixed(1), x2: (b[0] - ux * h * 0.8).toFixed(1), y2: (b[1] - uy * h * 0.8).toFixed(1) }, 'bd-main bd-' + cls + (lineCls ? ' ' + lineCls : ''));
  atmosHead(parent, b, [dx, dy], cls, h);
}
// 沿一串点（已经够密，看起来是光滑曲线）画箭头：线截到箭头根部，末端三角头顺着最后一段的方向
function atmosPathArrow(parent, pts, cls, size, lineCls) {
  var h = size || 22, end = pts[pts.length - 1], k = pts.length - 1;
  while (k > 0 && Math.hypot(pts[k][0] - end[0], pts[k][1] - end[1]) < h * 0.8) k--;
  var cut = pts.slice(0, k + 1), pre = pts[Math.max(0, k)];
  svgEl(parent, 'polyline', { points: cut.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, 'bd-main bd-' + cls + (lineCls ? ' ' + lineCls : ''));
  return atmosHead(parent, end, [end[0] - pre[0], end[1] - pre[1]], cls, h);
}
// 三角箭头：尖端在 tip，朝 dir
function atmosHead(parent, tip, dir, cls, size) {
  var a = Math.atan2(dir[1], dir[0]), cs = Math.cos(a), sn = Math.sin(a), h = size || 22, wd = h * 0.55;
  var pt = function (u, v) { return (tip[0] + u * cs - v * sn).toFixed(1) + ',' + (tip[1] + u * sn + v * cs).toFixed(1); };
  return svgEl(parent, 'polygon', { points: [pt(0, 0), pt(-h, wd), pt(-h, -wd)].join(' ') }, 'bd-dot-' + cls);
}

// 结构登记：root 下每个 data-part 组是一个结构；highlight 里的加焦点描边。返回 { 名称: { anchor } }，元素挂在不可枚举的 el、els 上。
// 线状的结构（组上有 data-hl）不用描边滤镜：滤镜按每一小段虚线、每个箭头分别描，边缘成锯齿。改成把组里的线和箭头整条复制两份垫在下面，
// 一份焦点色粗线、一份白色细一点的线，光晕沿整条路径连续；名称、引线、空白框不复制。
// 组里有 .bd-atmos-hl-path（不显示的整条路径，例如把分成几段画的环流连成一圈）时，光晕只按它和箭头三角来垫。
function atmosHalo(g) {
  var whole = g.querySelectorAll('.bd-atmos-hl-path');
  var src = [].filter.call(g.querySelectorAll(whole.length ? '.bd-atmos-hl-path, polygon' : 'path, polyline, line, polygon, circle'), function (el) {
    return !/bd-callout|bd-label/.test(el.getAttribute('class') || '');
  });
  var first = g.firstChild, rings = [], gaps = [];
  src.forEach(function (el) {
    var solid = el.tagName === 'polygon' || el.tagName === 'circle' || /bd-dot-/.test(el.getAttribute('class') || '');
    [['bd-atmos-hl-ring', rings], ['bd-atmos-hl-gap', gaps]].forEach(function (k) {
      var c = el.cloneNode(false);
      c.removeAttribute('data-part'); c.setAttribute('class', k[0] + (solid ? ' bd-atmos-hl-solid' : ''));
      k[1].push(c);
    });
  });
  rings.concat(gaps).forEach(function (c) { g.insertBefore(c, first); });
}
function atmosParts(root, anchors, opts) {
  var parts = {}, hl = opts.highlight || [];
  artDefs(root);
  [].forEach.call(root.querySelectorAll('[data-part]'), function (g) {
    var n = g.getAttribute('data-part');
    var up = g.parentNode && g.parentNode.closest && g.parentNode.closest('[data-part]');
    var inHalo = up && up.hasAttribute('data-hl') && hl.indexOf(up.getAttribute('data-part')) >= 0;   // 外层结构已经整条垫了光晕
    if (hl.indexOf(n) >= 0 && !inHalo) { if (g.hasAttribute('data-hl')) atmosHalo(g); else g.classList.add('bd-bio-focus'); }
    if (!parts[n]) {
      parts[n] = { anchor: anchors[n] };
      Object.defineProperty(parts[n], 'el', { value: g });
      Object.defineProperty(parts[n], 'els', { value: [] });
    }
    parts[n].els.push(g);
  });
  Object.keys(parts).forEach(function (n) { if (!parts[n].anchor) delete parts[n].anchor; });
  return parts;
}

// 图中就地写的名称（气团、洋流名）：hidden 里的换成空白框，识图填空用
// size = [宽, 高]：空白框的大小，默认按 32px 的字算；字号小的名称传自己的大小，空白框不压住旁边的线
function atmosName(parent, x, y, name, opts, cls, size) {
  if ((opts.hidden || []).indexOf(name) >= 0) {
    var w = size ? size[0] : Math.max(96, 32 * name.length + 16), h = size ? size[1] : 44;
    return svgEl(parent, 'rect', { x: x - w / 2, y: y - h / 2, width: w, height: h, rx: 8 }, 'bd-callout-blank');
  }
  return svgEl(parent, 'text', { x: x, y: y + 11, 'text-anchor': 'middle' }, cls || 'bd-label', name);
}

// —— 全球风带和洋流模式（人教版选择性必修 1 图 4.11）——
// 两个梭形：左边理想大陆上的风带（极地东风带绿、盛行西风带橙、信风带黄，气压带一条浅蓝窄带），右边理想大洋的环流圈，纬度虚线一一对应。
// 风带纬度按教材图：气压带在 0°、30°、60° 两侧各约 5°，风带在它们之间。风向箭头橙红色（教材图 4.11a，和暖流同一类红）。
var ATMOS_STRIPS = [[-5, 5], [24, 36], [54, 66], [-36, -24], [-66, -54]];
var ATMOS_WINDS = [   // [名称, 南界, 北界, 填色类, 吹向（[东, 北]）, 箭头个数]
  ['极地东风带', 66, 90, 'polar', [-0.77, -0.64], 2], ['盛行西风带', 36, 54, 'west', [0.77, 0.64], 3], ['东北信风带', 5, 24, 'trade', [-0.77, -0.64], 3],
  ['东南信风带', -24, -5, 'trade', [-0.77, 0.64], 3], ['盛行西风带', -54, -36, 'west', [0.77, -0.64], 3], ['极地东风带', -90, -66, 'polar', [-0.77, 0.64], 2],
];
// 洋流环（北半球；南半球纬度取反即镜像，转向自然反过来）。点是 [u, 纬度]，u 是梭形赤道半宽的倍数；'Q' 段带一个控制点。
// 有名称的段带 [北半球名, 南半球名, 名称所在纬度（北半球）]：名称写在这一段旁边，和这一段同属一个结构
var ATMOS_GYRES = [
  { part: '中低纬海区大洋环流', segs: [
    ['L', [-0.40, 39], [0.40, 39], ['西风漂流', '西风漂流', 47]], ['Q', [0.52, 36], [0.80, 23.5], [0.52, 11]],
    ['L', [0.48, 8], [-0.48, 8], ['北赤道暖流', '南赤道暖流', 14.5]], ['Q', [-0.52, 11], [-0.80, 23.5], [-0.52, 36]]] },
  { part: '中高纬海区大洋环流', segs: [
    ['L', [-0.30, 57], [0.30, 57]], ['C', [0.33, 62], [0.33, 80], [-0.33, 80], [-0.33, 62]]] },
];

// (x, y) 是两个梭形之间、赤道上的点。
// opts = { h（梭形南北极之间的高度，默认 640）, parts（'winds' 只画风带 / 'currents' 只画洋流 / 'both' 并排，默认 'both'）,
//          blank（true 时洋流环不画箭头，留给学生加注；赤道逆流照教材留一个箭头作例子）, labels（默认 true：写洋流名、纬度和两图标题）,
//          hemisphere（'N' / 'S' 只画一个半球，沿赤道切开，不画赤道逆流）, highlight、hidden（结构名称数组：焦点描边 / 名称换成空白框）}
// 结构名：极地东风带、盛行西风带、东北信风带、东南信风带、气压带、西风漂流、北赤道暖流、赤道逆流、南赤道暖流、中低纬海区大洋环流、中高纬海区大洋环流。
// 返回 { parts, box, winds（左梭形赤道中点）, currents（右梭形赤道中点）, Y(纬度) → y }。
function gyreModel(parent, x, y, opts) {
  opts = opts || {};
  var hh = (opts.h || 640) / 2, hw = hh * 0.57, R = (hh * hh + hw * hw) / (2 * hw), gap = 96, head = Math.max(14, hw * 0.12);
  var show = opts.parts || 'both', hemi = opts.hemisphere, labels = opts.labels !== false;
  var Y = function (lat) { return y - hh * lat / 90; };
  var half = function (lat) { var d = hh * lat / 90; return Math.max(0, Math.sqrt(R * R - d * d) - (R - hw)); };
  var top = hemi === 'S' ? 0 : 90, bot = hemi === 'N' ? 0 : -90;
  var g = svgEl(parent, 'g', {}, 'bd-atmos-gyre');
  var lenses = [];
  if (show !== 'currents') lenses.push({ kind: 'winds', cx: show === 'both' ? x - gap / 2 - hw : x });
  if (show !== 'winds') lenses.push({ kind: 'currents', cx: show === 'both' ? x + gap / 2 + hw : x });

  // 梭形轮廓：两段圆弧在两极相交；只画一个半球时沿赤道切开
  function lensPath(cx) {
    var A = ' A ' + R.toFixed(1) + ' ' + R.toFixed(1) + ' 0 0 1 ', T = cx + ' ' + Y(90), B = cx + ' ' + Y(-90), E1 = (cx + hw) + ' ' + y, E0 = (cx - hw) + ' ' + y;
    if (hemi === 'N') return 'M ' + T + A + E1 + ' L ' + E0 + A + T + ' Z';
    if (hemi === 'S') return 'M ' + E1 + A + B + A + E0 + ' Z';
    return 'M ' + T + A + B + A + T + ' Z';
  }
  function clipFor(cx) {
    var id = 'bd-atmos-lens-' + (gyreModel.n = (gyreModel.n || 0) + 1), cp = svgEl(svgEl(g, 'defs', {}), 'clipPath', { id: id });
    svgEl(cp, 'path', { d: lensPath(cx) });
    return 'url(#' + id + ')';
  }
  function band(parent2, cx, lat0, lat1, cls) {
    svgEl(parent2, 'rect', { x: cx - hw, y: Y(lat1), width: 2 * hw, height: Y(lat0) - Y(lat1) }, cls);
  }
  function inHemi(lat) { return lat <= top && lat >= bot; }

  var anchors = {}, outline = [], names = [];
  lenses.forEach(function (L) {
    var cx = L.cx, outer = svgEl(g, 'g', {}), fill = svgEl(outer, 'g', { 'clip-path': clipFor(cx) });
    if (L.kind === 'winds') {
      ATMOS_WINDS.forEach(function (w) {
        if (!inHemi((w[1] + w[2]) / 2)) return;
        var pg = svgEl(fill, 'g', { 'data-part': w[0] });
        band(pg, cx, w[1], w[2], 'bd-atmos-' + w[3]);
        // 箭头斜 40°，长度随梭形缩放；极地东风带梭形最窄，两个箭头放在 74° 附近、并排错开
        var polar = w[5] === 2, mid = polar ? (w[1] > 0 ? 74 : -74) : (w[1] + w[2]) / 2, hx = half(mid);
        var len = polar ? hw * 0.28 : Math.min(hw * 0.4, hh * (w[2] - w[1]) / 90 * 0.9), n = w[5];
        for (var i = 0; i < n; i++) {
          var ax = cx + hx * (polar ? (i ? 0.36 : -0.36) : (i - 1) * 0.56), d = w[4];
          var a = [ax - d[0] * len / 2, Y(mid) + d[1] * len / 2], b = [ax + d[0] * len / 2, Y(mid) - d[1] * len / 2];
          atmosArrow(pg, a, b, 'atmos-gyre-wind', head);
        }
        if (!anchors[w[0]]) anchors[w[0]] = [cx - hx * 0.85, Y(mid)];
      });
      var sg = svgEl(fill, 'g', { 'data-part': '气压带' });
      ATMOS_STRIPS.forEach(function (s) { if (inHemi((s[0] + s[1]) / 2)) band(sg, cx, s[0], s[1], 'bd-atmos-strip'); });
      anchors['气压带'] = [cx, Y(hemi === 'S' ? -30 : 30)];
    } else {
      [['polar', 60, 90], ['west', 30, 60], ['trade', 0, 30], ['trade', -30, 0], ['west', -60, -30], ['polar', -90, -60]].forEach(function (b) {
        if (inHemi((b[1] + b[2]) / 2)) band(fill, cx, b[1], b[2], 'bd-atmos-' + b[0]);
      });
    }
    // 纬线：风带图画气压带两边，洋流图画 0°、±30°、±60°
    var lats = L.kind === 'winds' ? [] : [60, 30, 0, -30, -60];
    if (L.kind === 'winds') ATMOS_STRIPS.forEach(function (s) { lats.push(s[0], s[1]); });
    lats.forEach(function (lat) { if (inHemi(lat)) svgEl(fill, 'line', { x1: cx - hw, y1: Y(lat), x2: cx + hw, y2: Y(lat) }, 'bd-atmos-lat'); });
    if (L.kind === 'currents') drawCurrents(fill, cx);
    outline.push(svgEl(outer, 'path', { d: lensPath(cx) }, 'bd-ink'));
  });

  // 两图之间的纬度虚线：风带图气压带的两边连到洋流图边上
  if (lenses.length === 2) {
    var cl = lenses[0].cx, cr = lenses[1].cx;
    ATMOS_STRIPS.forEach(function (s) {
      s.forEach(function (lat) { if (inHemi(lat)) svgEl(g, 'line', { x1: cl + half(lat) + 6, y1: Y(lat), x2: cr - half(lat) - 6, y2: Y(lat) }, 'bd-aux bd-guide bd-dash bd-atmos-link'); });
    });
  }

  function drawCurrents(parent2, cx) {
    var P = function (q, south) { return [cx + q[0] * hw, Y(south ? -q[1] : q[1])]; };
    var heads = !opts.blank;
    [false, true].forEach(function (south) {
      if (!inHemi(south ? -30 : 30)) return;
      ATMOS_GYRES.forEach(function (gy) {
        var pg = svgEl(parent2, 'g', { 'data-part': gy.part, 'data-hl': '' }), loop = '';
        gy.segs.forEach(function (s) {
          var nm = s[0] === 'L' && s[3], sg = pg;
          if (nm) {   // 有名称的段自成一个结构；名称写在名称层（不进光晕，画在最上面）
            var name = nm[south ? 1 : 0];
            sg = svgEl(pg, 'g', { 'data-part': name, 'data-hl': '' });
            if (labels) names.push([cx, Y(south ? -nm[2] : nm[2]), name]);
            if (!anchors[name]) anchors[name] = [cx, Y(south ? -nm[2] : nm[2])];
          }
          var p = (nm ? s.slice(1, 3) : s.slice(1)).map(function (q) { return P(q, south); }), d, mid, dir;
          if (s[0] === 'L') { d = 'M' + p[0] + 'L' + p[1]; mid = [(p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2]; dir = [p[1][0] - p[0][0], p[1][1] - p[0][1]]; }
          else if (s[0] === 'Q') { d = 'M' + p[0] + 'Q' + p[1] + ' ' + p[2]; mid = [0.25 * p[0][0] + 0.5 * p[1][0] + 0.25 * p[2][0], 0.25 * p[0][1] + 0.5 * p[1][1] + 0.25 * p[2][1]]; dir = [p[2][0] - p[0][0], p[2][1] - p[0][1]]; }
          else { d = 'M' + p[0] + 'C' + p[1] + ' ' + p[2] + ' ' + p[3]; mid = [(p[0][0] + 3 * p[1][0] + 3 * p[2][0] + p[3][0]) / 8, (p[0][1] + 3 * p[1][1] + 3 * p[2][1] + p[3][1]) / 8]; dir = [p[3][0] - p[0][0], 0]; }
          svgEl(sg, 'path', { d: d }, 'bd-atmos-current');
          loop += (loop ? 'L' : 'M') + d.slice(1);
          if (nm) mid = [p[0][0] + 0.85 * (p[1][0] - p[0][0]), p[0][1] + 0.85 * (p[1][1] - p[0][1])];   // 有名称的段，箭头放到下游一端，不和名称挤在一起
          if (heads) {   // 三角的中心落在段的中点上
            var l = Math.hypot(dir[0], dir[1]) || 1;
            atmosHead(sg,[mid[0] + dir[0] / l * head / 2, mid[1] + dir[1] / l * head / 2], dir, 'atmos-current', head);
          }
        });
        svgEl(pg, 'path', { d: loop + 'Z' }, 'bd-atmos-hl-path');   // 整圈连起来的路径，只给高亮垫光晕用
        if (!anchors[gy.part]) anchors[gy.part] = P(gy.segs[1][2], south);
      });
    });
    // 赤道逆流：沿赤道向东，教材在这一条上画出箭头作例子
    if (!hemi) {
      var eg = svgEl(parent2, 'g', { 'data-part': '赤道逆流', 'data-hl': '' }), e0 = [cx - 0.56 * hw, y], e1 = [cx + 0.56 * hw, y];
      svgEl(eg, 'path', { d: 'M' + e0 + 'L' + [e1[0] - head * 0.8, y] }, 'bd-atmos-current');
      atmosHead(eg, e1, [1, 0], 'atmos-current', head);
      if (labels) names.push([cx, y, '赤道逆流']);
      anchors['赤道逆流'] = [cx - 0.56 * hw + 8, y];
    }
  }

  // 洋流名称：小一号、字间留空，夹在两条线之间（图 4.11b）
  var ng = svgEl(g, 'g', {});
  names.forEach(function (n) { atmosName(ng, n[0], n[1] - 2, n[2], opts, 'bd-label bd-atmos-gyre-name', [n[2].length * 30 + 8, 32]); });
  // 纬度、两极、标题
  if (labels) {
    lenses.forEach(function (L, i) {
      var right = lenses.length === 2 ? i === 1 : false, s = right ? 1 : -1;
      [60, 30, 0, -30, -60].forEach(function (lat) {
        if (!inHemi(lat)) return;
        svgEl(g, 'text', { x: L.cx + s * (half(lat) + 12), y: Y(lat) + 10, 'text-anchor': right ? 'start' : 'end' }, 'bd-label bd-tick', Math.abs(lat) + '°');
      });
      if (top === 90) svgEl(g, 'text', { x: L.cx, y: Y(90) - 18, 'text-anchor': 'middle' }, 'bd-label', '北极');
      if (bot === -90) svgEl(g, 'text', { x: L.cx, y: Y(-90) + 46, 'text-anchor': 'middle' }, 'bd-label', '南极');
      svgEl(g, 'text', { x: L.cx, y: Y(bot) + (bot === -90 ? 104 : 56), 'text-anchor': 'middle' }, 'bd-label', L.kind === 'winds' ? '全球风带模式' : '世界洋流模式');
    });
  }
  var x0 = lenses[0].cx - hw - (labels ? 64 : 0), x1 = lenses[lenses.length - 1].cx + hw + (labels ? 64 : 0);
  var box = [x0, Y(top) - (labels && top === 90 ? 50 : 0), x1, Y(bot) + (labels ? (bot === -90 ? 112 : 64) : 0)];
  var ret = { parts: atmosParts(g, anchors, opts), box: box, Y: Y };
  lenses.forEach(function (L) { ret[L.kind] = [L.cx, y]; });
  return ret;
}

// 折线 → 过每个点的光滑曲线（Catmull-Rom），每段按长度细分，相邻采样点不超过 step（默认 4）
function atmosSmooth(pts, step) {
  if (pts.length < 3) return pts;
  var out = [], st = step || 4;
  for (var i = 0; i < pts.length - 1; i++) {
    var p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    var n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / st));
    for (var k = 0; k < n; k++) {
      var t = k / n, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map(function (j) { return 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3); }));
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}
// 锋线符号（天气图画法）：沿 pts 画一条光滑曲线，冷锋三角、暖锋半圆，准静止锋三角和半圆分在两侧交替。
// side 1（默认）时冷锋三角、暖锋半圆画在沿 pts 前进方向的左侧，-1 画在右侧；准静止锋的三角在 side 一侧，半圆在另一侧。
// 冷锋紫、暖锋红（人教版选择性必修 1 图 3.3、3.4）。symbol 是相邻符号的间距，默认 72。
function atmosFrontLine(parent, pts, type, side, symbol) {
  side = side || 1; pts = atmosSmooth(pts);
  var gap = symbol || 72, g = svgEl(parent, 'g', {}, 'bd-atmos-front-' + type);
  var seg = [], total = 0;
  for (var i = 1; i < pts.length; i++) { var l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(l); total += l; }
  var at = function (s) {   // 折线上弧长 s 处的点和单位切向
    for (var j = 0; j < seg.length; j++) {
      if (s <= seg[j] || j === seg.length - 1) {
        var a = pts[j], b = pts[j + 1], f = seg[j] ? Math.min(1, s / seg[j]) : 0, dx = (b[0] - a[0]) / (seg[j] || 1), dy = (b[1] - a[1]) / (seg[j] || 1);
        return { p: [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], t: [dx, dy] };
      }
      s -= seg[j];
    }
  };
  var n = Math.max(1, Math.floor(total / gap)), start = (total - (n - 1) * gap) / 2, line = pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ');
  if (type === 'stationary') {   // 线分成冷暖两色的小段，三角段紫、半圆段红
    for (var k = 0; k < n; k++) {
      var s0 = k ? start + (k - 0.5) * gap : 0, s1 = k === n - 1 ? total : start + (k + 0.5) * gap, q = [];
      for (var s = s0; s < s1; s += 6) q.push(at(s).p);
      q.push(at(s1).p);
      svgEl(g, 'polyline', { points: q.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, 'bd-atmos-front-line ' + (k % 2 ? 'bd-atmos-warm-front' : 'bd-atmos-cold-front'));
    }
  } else svgEl(g, 'polyline', { points: line }, 'bd-atmos-front-line bd-atmos-' + type + '-front');
  for (var m = 0; m < n; m++) {
    var o = at(start + m * gap), tx = o.t[0], ty = o.t[1], tri = type === 'cold' || (type === 'stationary' && m % 2 === 0);
    var sd = type === 'stationary' && !tri ? -side : side, nx = ty * sd, ny = -tx * sd, p = o.p;
    if (tri) {
      var h = 20, w2 = 14;
      svgEl(g, 'polygon', { points: [[p[0] - tx * w2, p[1] - ty * w2], [p[0] + nx * h, p[1] + ny * h], [p[0] + tx * w2, p[1] + ty * w2]].map(function (v) { return v[0].toFixed(1) + ',' + v[1].toFixed(1); }).join(' ') }, 'bd-atmos-cold-front-mark');
    } else {
      var r = 13, a0 = [p[0] - tx * r, p[1] - ty * r], a1 = [p[0] + tx * r, p[1] + ty * r];
      // 半圆鼓向法线一侧：从 a0 到 a1（屏幕坐标 y 向下，sweep 1 是顺时针）
      var sweep = (tx * ny - ty * nx) > 0 ? 0 : 1;
      svgEl(g, 'path', { d: 'M' + a0.map(function (v) { return v.toFixed(1); }) + 'A' + r + ' ' + r + ' 0 0 ' + sweep + ' ' + a1.map(function (v) { return v.toFixed(1); }) + 'Z' }, 'bd-atmos-warm-front-mark');
    }
  }
  return g;
}

// —— 锋面（人教版选择性必修 1 图 3.2—3.4）——
// 剖面：冷气团在左、暖气团在右，锋面是冷气团的上边界。冷锋锋面陡、前端圆钝，冷气团向右推进，暖气团被迫抬升，云雨在锋后、雨区窄；
// 暖锋锋面平缓，暖气团向左沿锋面爬升，云层宽，雨区在锋前、宽，多连续性降水；准静止锋更平缓，雨区最宽（教材没有剖面图，按文字画）。
// 平面：一块地面，左冷右暖，中间画锋线符号。
// (x, y) 是地面左端。opts = { type（'cold' / 'warm' / 'stationary'，默认 'cold'）, t（0…1 锋面移动进度：冷锋向右、暖锋向左，准静止锋不动）,
//          point（0…1：观测点在地面上的位置，画一个点，返回它的天气）, rain（默认 true）, view（'section' / 'plan'，默认 'section'）,
//          width（默认 960）, height（默认 width × 0.5）, labels（默认 true：冷气团、暖气团、锋面、雨就地写，锋面旁没有空位时加短引线）, highlight、hidden }
// 结构名：冷气团、暖气团、锋面、云、雨区（平面图：冷气团、暖气团、锋线）。
// 返回 { parts, box, front（锋面和地面的交点）, point（观测点，传了 point 才有）, state（'before' 未过境 / 'during' 过境时 / 'after' 过境后；准静止锋 'during' / 'outside'）,
//         weather（观测点的天气，一句话）}。
function front(parent, x, y, opts) {
  opts = opts || {};
  var type = opts.type === 'warm' || opts.type === 'stationary' ? opts.type : 'cold', W = opts.width || 960, H = opts.height || W * 0.5;
  var t = Math.max(0, Math.min(1, opts.t == null ? 0.5 : +opts.t)), labels = opts.labels !== false;
  var xf = x + W * (type === 'cold' ? 0.4 + 0.3 * t : type === 'warm' ? 0.9 - 0.3 * t : 0.75), gy = y;
  var g = svgEl(parent, 'g', {}, 'bd-atmos-front'), anchors = {}, box = [x, y - H, x + W, y + 18];
  var id = 'bd-atmos-sec-' + (front.n = (front.n || 0) + 1), cp = svgEl(svgEl(g, 'defs', {}), 'clipPath', { id: id });
  svgEl(cp, 'rect', { x: x, y: y - H, width: W, height: H });
  var inner = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
  var f1 = function (v) { return v.toFixed(1); }, pt = function (p) { return p.map(f1).join(' '); };
  var rainBand = type === 'cold' ? [0.14, 0.02] : type === 'warm' ? [0.32, 0.03] : [0.46, 0.02];   // 雨区：锋面和地面交点往左（冷气团一侧）的范围，单位 W
  var ret = { front: [xf, gy] };

  if (opts.view === 'plan') {
    // 平面：锋线是一条从上框到下框的光滑弧线，朝锋面推进的方向凸出（冷锋向右、暖锋向左，准静止锋几乎是直线），
    // 冷气团在左、暖气团在右；符号朝移动方向（准静止锋三角朝暖、半圆朝冷）
    var bulge = W * (type === 'cold' ? 0.05 : type === 'warm' ? -0.05 : 0.015), fp = [];
    for (var i = 0; i <= 80; i++) { var f = i / 80; fp.push([xf + 4 * bulge * f * (1 - f), y - H + H * f]); }
    var lineX = function (yy) { var f = (yy - (y - H)) / H; return xf + 4 * bulge * f * (1 - f); };
    var cg0 = svgEl(inner, 'g', { 'data-part': '暖气团' });
    svgEl(cg0, 'rect', { x: x, y: y - H, width: W, height: H }, 'bd-atmos-warm-air');
    var cg1 = svgEl(inner, 'g', { 'data-part': '冷气团' });
    svgEl(cg1, 'path', { d: 'M' + x + ' ' + (y - H) + fp.map(function (p) { return 'L' + pt(p); }).join('') + 'L' + x + ' ' + y + 'Z' }, 'bd-atmos-cold-air');
    var lg = svgEl(inner, 'g', { 'data-part': '锋线', 'data-hl': '' });
    atmosFrontLine(lg, fp, type, type === 'warm' ? -1 : 1);   // 线从上往下走，左侧是东（暖）一边
    // 箭头尖离锋线（连同这一侧的锋线符号）留 18
    var my = y - H / 2, ay2 = my + 56, arrowW = Math.min(150, W * 0.16), lx = lineX(ay2);
    var coldTip = Math.min(x + W * 0.12 + arrowW, lx - 18 - (type === 'stationary' ? 13 : 0)), warmTip = Math.max(x + W * 0.97 - 20 - arrowW, lx + 18 + (type === 'stationary' ? 20 : 0));
    var coldTail = Math.max(x + 24, coldTip - arrowW), warmTail = Math.min(x + W - 24, warmTip + arrowW);
    if (type !== 'warm') atmosArrow(cg1, [coldTail, ay2], [coldTip, ay2], 'atmos-cold-move', 26);
    if (type !== 'cold') atmosArrow(cg0, [warmTail, ay2], [warmTip, ay2], 'atmos-warm-move', 26);
    var cName = type === 'warm' ? (x + lineX(my)) / 2 : (coldTail + coldTip) / 2, wName = type === 'cold' ? (lineX(my) + x + W) / 2 : (warmTail + warmTip) / 2;
    if (labels) {
      atmosName(cg1, cName, my - 10, '冷气团', opts);
      atmosName(cg0, wName, my - 10, '暖气团', opts);
    }
    anchors['冷气团'] = [cName, my]; anchors['暖气团'] = [wName, my]; anchors['锋线'] = fp[40];
    svgEl(g, 'rect', { x: x, y: y - H, width: W, height: H }, 'bd-atmos-frame');
    ret.parts = atmosParts(g, anchors, opts); ret.box = [x, y - H, x + W, y];
    return ret;
  }

  // 锋面：从地面交点往左上的一段三次曲线（单位：横向 W、竖向 H，往左为负），再顺着末端切线伸到图的左边，接处不折
  var C = { cold: [[-0.04, 0.42], [-0.3, 0.84], [-0.62, 0.88]], warm: [[-0.3, 0.32], [-0.6, 0.6], [-0.95, 0.76]], stationary: [[-0.34, 0.24], [-0.68, 0.48], [-1.0, 0.62]] }[type];
  var Q = function (q) { return [xf + q[0] * W, gy - q[1] * H]; };
  var P0 = [xf, gy], P1 = Q(C[0]), P2 = Q(C[1]), P3 = Q(C[2]), P4 = Q([4 * C[2][0] - 3 * C[1][0], 4 * C[2][1] - 3 * C[1][1]]);
  var bez = function (s) {
    var u = 1 - s, a = u * u * u, b = 3 * u * u * s, c = 3 * u * s * s, d = s * s * s;
    return [a * P0[0] + b * P1[0] + c * P2[0] + d * P3[0], a * P0[1] + b * P1[1] + c * P2[1] + d * P3[1]];
  };
  // 锋面上方（暖气团一侧）的单位法向
  var up = function (s) { var a = bez(Math.max(0, s - 0.01)), b = bez(Math.min(1, s + 0.01)), dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [-dy / l, dx / l]; };
  var raw = [];
  for (var k = 0; k <= 60; k++) raw.push(bez(k / 60));
  raw.push(P4);
  var curve = [raw[0]];   // 截到图的左边
  for (var k2 = 1; k2 < raw.length; k2++) {
    var pa = raw[k2 - 1], pb = raw[k2];
    if (pb[0] >= x) { curve.push(pb); continue; }
    curve.push([x, pa[1] + (pb[1] - pa[1]) * (x - pa[0]) / ((pb[0] - pa[0]) || 1)]);
    break;
  }
  var surfY = function (sx) {   // 锋面在横坐标 sx 处的高度（sx 在交点右边时是地面）
    if (sx >= xf) return gy;
    for (var j = 1; j < curve.length; j++) if (curve[j][0] <= sx) { var a = curve[j - 1], b = curve[j], f = (sx - a[0]) / ((b[0] - a[0]) || 1); return a[1] + (b[1] - a[1]) * f; }
    return curve[curve.length - 1][1];
  };
  var surfD = 'M' + curve.map(pt).join('L');
  var wg = svgEl(inner, 'g', { 'data-part': '暖气团' });
  svgEl(wg, 'rect', { x: x, y: y - H, width: W, height: H }, 'bd-atmos-warm-air');
  var cg = svgEl(inner, 'g', { 'data-part': '冷气团' });
  svgEl(cg, 'path', { d: surfD + 'L' + pt([curve[curve.length - 1][0], gy]) + 'Z' }, 'bd-atmos-cold-air');

  // 冷气团移动：青色箭头，冷锋、准静止锋向右推进，暖锋向左后退
  // 暖锋的冷气团在退缩：照图 3.4 画成一圈回旋——近地面向锋面流、沿锋面下方向后上方退（短虚线箭头）、上部向后、后端下沉
  var arrowL = Math.min(140, W * 0.15), ay = gy - H * (type === 'warm' ? 0.13 : 0.2), coldX = Math.max(x + arrowL + 24, type === 'cold' ? xf - W * 0.34 : xf - W * 0.6);
  var coldName = [coldX - arrowL / 2, ay - 52];
  if (type === 'warm') {
    var Lc = xf - x, hS = function (fx) { return gy - surfY(x + fx * Lc); }, ch = 24;
    var K = [x + 0.25 * Lc, gy - 0.52 * hS(0.25)], Rk = Math.min(44, 0.2 * hS(0.25));
    var arcPts = [];
    for (var ak = 0; ak <= 40; ak++) { var aa = (30 + 200 * ak / 40) * Math.PI / 180; arcPts.push([K[0] + Rk * Math.cos(aa), K[1] - Rk * Math.sin(aa)]); }
    atmosPathArrow(cg, arcPts, 'atmos-cold-move', ch);
    var hy = gy - Math.min(0.12 * H, 0.25 * hS(0.42)), hx0 = x + 0.3 * Lc, hx1 = x + 0.45 * Lc, hookPts = [];
    for (var hk = 0; hk <= 30; hk++) {   // 近地面向右，末端向上弯
      var hf = hk / 30, u2 = 1 - hf;
      hookPts.push([u2 * u2 * hx0 + 2 * u2 * hf * (hx1 + 20) + hf * hf * (hx1 + 26), u2 * u2 * hy + 2 * u2 * hf * hy + hf * hf * (hy - 0.5 * Rk - 30)]);
    }
    atmosPathArrow(cg, hookPts, 'atmos-cold-move', ch);
    var sAtX = function (xx) { var lo = 0, hi = 1; for (var it = 0; it < 30; it++) { var m = (lo + hi) / 2; if (bez(m)[0] > xx) lo = m; else hi = m; } return (lo + hi) / 2; };
    [0.36, 0.5].forEach(function (fx) {   // 沿锋面下方、和锋面平行，指向后上方
      var s = sAtX(x + fx * Lc), a = bez(s), n = up(s), t2 = [bez(s + 0.02)[0] - bez(s - 0.02)[0], bez(s + 0.02)[1] - bez(s - 0.02)[1]], tl = Math.hypot(t2[0], t2[1]);
      var o = Math.min(40, 0.3 * (gy - a[1])), c = [a[0] - n[0] * o, a[1] - n[1] * o], hl = 34;
      atmosArrow(cg, [c[0] - t2[0] / tl * hl, c[1] - t2[1] / tl * hl], [c[0] + t2[0] / tl * hl, c[1] + t2[1] / tl * hl], 'atmos-cold-move', ch, 'bd-dash');
    });
    coldName = [x + 0.36 * Lc, hy - 42];   // 写在回旋圈里
    coldX = K[0] + Rk; ay = (K[1] + hy) / 2;
  }
  var coldArrow = type === 'warm' ? null : svgEl(cg, 'g', {});   // 箭头等「锋面」名称定了位置再画：名称挤时冷气团名称挪到箭头下面

  // 云：贴着锋面上方的一串圆，合成一块。冷锋在锋面前端堆成高耸的积雨云、顶部向前铺开；暖锋、准静止锋沿锋面铺成前厚后薄的云层。
  // 底排圆心离锋面比半径略近，圆伸到锋面以下的部分切掉，云底正好落在锋面上
  var cloud = [], bs = [];
  var on = function (s, r, lift) { var a = bez(s), n = up(s); bs.push(s); return [a[0] + n[0] * (r + lift), a[1] + n[1] * (r + lift), r]; };
  if (type === 'cold') {
    var base = [[0.13, 0.042], [0.22, 0.052], [0.32, 0.06], [0.42, 0.064], [0.51, 0.06], [0.59, 0.052], [0.66, 0.044]].map(function (c) { return on(c[0], W * c[1], -4); });
    cloud = cloud.concat(base);
    [1, 2, 3].forEach(function (i) { var b = base[i]; cloud.push([b[0] + b[2] * 1.15, b[1] - b[2] * 0.15, b[2] * 0.95]); });
    [3, 4].forEach(function (i) { var b = base[i]; cloud.push([b[0] + b[2] * 2.0, b[1] - b[2] * 0.45, b[2] * 0.8]); });
    var b4 = base[4]; cloud.push([b4[0] + b4[2] * 3.0, b4[1] - b4[2] * 0.6, b4[2] * 0.62]);
  } else {
    var n0 = 11, sEnd = type === 'warm' ? 0.74 : 0.7;
    for (var ci = 0; ci < n0; ci++) { var s0 = 0.04 + (sEnd - 0.04) * ci / (n0 - 1); cloud.push(on(s0, W * (0.066 - 0.03 * ci / (n0 - 1)), -4)); }
    for (var cj = 0; cj < 5; cj++) {
      var b0 = cloud[cj + 1], nn = up(0.04 + (sEnd - 0.04) * (cj + 1) / (n0 - 1));
      cloud.push([b0[0] + nn[0] * b0[2] * 0.95, b0[1] + nn[1] * b0[2] * 0.95, b0[2] * 0.78]);
    }
  }
  // 锋面上从第一个到最后一个底排圆的一段，连回底排圆心：补上底排圆之间贴近锋面的缝
  var nb = type === 'cold' ? 7 : 11, flat = [];
  for (var fs = bs[0]; fs <= bs[nb - 1] + 1e-9; fs += 0.01) flat.push(bez(fs));
  for (var fb = nb - 1; fb >= 0; fb--) flat.push([cloud[fb][0], cloud[fb][1]]);
  var sOf = function (p) { var bi = 0, bd = Infinity; for (var q = 0; q <= 500; q++) { var b = bez(q / 500), dd = Math.hypot(b[0] - p[0], b[1] - p[1]); if (dd < bd) { bd = dd; bi = q / 500; } } return bi; };
  var clg = svgEl(inner, 'g', { 'data-part': '云' });
  atmosCloud(clg, cloud, {
    flat: flat,
    under: function (p) { return p[1] > surfY(p[0]) + 0.5; },
    along: function (a, b) { var sa = sOf(a), sb = sOf(b), out = [], k = sa < sb ? 1 : -1; for (var q = sa; k * (sb - q) > 0; q += k * 0.004) out.push(bez(q)); out.push(b); return out; },
  });
  anchors['云'] = [cloud[3][0], cloud[3][1]];

  // 暖气团：沿锋面往左上爬升的橙色箭头，压在云上
  var wg2 = svgEl(inner, 'g', { 'data-part': '暖气团' });
  (type === 'cold' ? [[0.16, 0.14, 34], [0.34, 0.14, 40]] : [[0.12, 0.12, 30], [0.4, 0.12, 30]]).forEach(function (u) {
    var a = bez(u[0]), b = bez(u[0] + u[1]), n = up(u[0] + u[1] / 2);
    atmosArrow(wg2, [a[0] + n[0] * u[2], a[1] + n[1] * u[2]], [b[0] + n[0] * u[2], b[1] + n[1] * u[2]], 'atmos-warm-move', 24);
  });

  // 雨：冷气团一侧、锋面以下的等距斜线（冷锋在锋后窄，暖锋在锋前宽，准静止锋最宽）
  var r0 = xf - rainBand[0] * W, r1 = xf - rainBand[1] * W;
  if (opts.rain !== false) {
    var rg = svgEl(inner, 'g', { 'data-part': '雨区' }, 'bd-atmos-rain-part'), d = '';
    for (var rx = r1; rx >= r0; rx -= 16) { var ty = surfY(rx) + 10; if (ty < gy - 16) d += 'M' + f1(rx) + ' ' + f1(ty) + 'L' + f1(rx - 0.15 * (gy - 4 - ty)) + ' ' + (gy - 4); }
    svgEl(rg, 'path', { d: d }, 'bd-atmos-rain');
    anchors['雨区'] = [(r0 + r1) / 2, gy - Math.min(40, (gy - surfY((r0 + r1) / 2)) / 2)];
    if (labels) atmosName(rg, r0 - 40, gy - 30, '雨', opts);
  }
  var sg = svgEl(inner, 'g', { 'data-part': '锋面', 'data-hl': '' });
  svgEl(sg, 'path', { d: surfD }, 'bd-atmos-surface');
  // 「锋面」写在云后面一段锋面的上方：从 0.95 往回找第一个落在图里的位置；云后面没有地方时，写在锋面下方的冷气团里
  var sl = 0.95;
  while (sl > 0.2 && bez(sl)[0] < x + 110) sl -= 0.01;
  var sp = bez(sl), sn = up(sl), above = sl > bs[nb - 1] + 0.1;
  anchors['锋面'] = sp;
  if (labels && above) atmosName(sg, sp[0] + sn[0] * 34, sp[1] + sn[1] * 34, '锋面', opts);
  else if (labels) {   // 写在下方时加一段短引线；和冷气团的名称挤在一起时，冷气团名称挪到它的箭头下面
    var lc = [sp[0] - sn[0] * 64, sp[1] - sn[1] * 64];
    svgEl(sg, 'path', { d: 'M' + pt(sp) + 'L' + pt([sp[0] - sn[0] * 36, sp[1] - sn[1] * 36]) }, 'bd-callout-line');
    svgEl(sg, 'circle', { cx: f1(sp[0]), cy: f1(sp[1]), r: 6 }, 'bd-callout-dot');
    atmosName(sg, lc[0], lc[1], '锋面', opts);
    if (coldArrow && Math.abs(lc[0] - coldName[0]) < 100 && Math.abs(lc[1] - coldName[1]) < 52) coldName = [coldName[0], ay + 50];
  }
  if (coldArrow) atmosArrow(coldArrow, [coldX - arrowL, ay], [coldX, ay], 'atmos-cold-move', 26);

  // 暖气团名称：冷锋写在锋前的暖空气里，暖锋、准静止锋写在云层上方（教材图 3.4）
  var warmAt = type === 'cold' ? [Math.min(x + W - 90, xf + W * 0.2), y - H * 0.42] : [Math.min(x + W - 90, xf - W * 0.1), y - H * 0.86];
  if (labels) {
    atmosName(cg, coldName[0], coldName[1], '冷气团', opts);
    atmosName(wg, warmAt[0], warmAt[1], '暖气团', opts);
  }
  anchors['冷气团'] = type === 'warm' ? [coldX, ay] : [coldX - arrowL / 2, ay]; anchors['暖气团'] = warmAt;
  atmosGround(g, x, x + W, gy);

  // 观测点：地面上一个焦点色圆点，按它和锋面、雨区的位置判断天气
  if (opts.point != null) {
    var px = x + W * Math.max(0, Math.min(1, +opts.point)), st;
    svgEl(g, 'circle', { cx: f1(px), cy: gy, r: 10 }, 'bd-dot-observe');
    if (type === 'cold') st = px > xf ? 'before' : px >= r0 ? 'during' : 'after';
    else if (type === 'warm') st = px < r0 ? 'before' : px <= xf ? 'during' : 'after';
    else st = px >= r0 && px <= xf ? 'during' : 'outside';
    var WX = {
      cold: { before: '暖气团控制：气温较高，气压较低，天气晴朗', during: '冷锋过境：大风、降温，常有雨雪', after: '冷气团控制：气温下降，气压上升，天气转晴' },
      warm: { before: '冷气团控制：气温较低，气压较高，天气晴朗', during: '暖锋过境：云层加厚，多连续性降水', after: '暖气团控制：气温升高，气压降低，天气转晴' },
      stationary: { during: '准静止锋：阴雨连绵', outside: px > xf ? '暖气团控制' : '冷气团控制' },
    };
    ret.point = [px, gy]; ret.state = st; ret.weather = WX[type][st];
  }
  ret.parts = atmosParts(g, anchors, opts); ret.box = box;
  return ret;
}
// 等值线（marching squares，线性插值）。grid = atmosGrid(...) 的结果，level 是要取的值。
// 返回 [{ pts: [[x, y], …], closed }]：每条线一段折线，闭合的首尾相同。saddle 格按格心平均值判断连法。
function atmosGrid(fn, x0, y0, w, h, step, pad) {
  var nx = Math.ceil(w / step) + 1, ny = Math.ceil(h / step) + 1, v = [], lo = Infinity, hi = -Infinity;
  for (var j = 0; j < ny; j++) for (var i = 0; i < nx; i++) {
    var val = fn(x0 + Math.min(w, i * step), y0 + Math.min(h, j * step));
    v.push(val); if (val < lo) lo = val; if (val > hi) hi = val;
  }
  if (pad != null) {   // 四周一圈换成 pad：每条等值线都在图里闭合，填色时用
    for (var a = 0; a < nx; a++) { v[a] = pad; v[(ny - 1) * nx + a] = pad; }
    for (var b = 0; b < ny; b++) { v[b * nx] = pad; v[b * nx + nx - 1] = pad; }
  }
  return { v: v, nx: nx, ny: ny, x0: x0, y0: y0, w: w, h: h, step: step, min: lo, max: hi };
}
function atmosContours(grid, level) {
  var nx = grid.nx, ny = grid.ny, v = grid.v, st = grid.step, eps = 1e-9;
  var val = function (i, j) { var q = v[j * nx + i]; return q === level ? q + eps : q; };
  var X = function (i) { return grid.x0 + Math.min(grid.w, i * st); }, Y = function (j) { return grid.y0 + Math.min(grid.h, j * st); };
  var pos = {};   // 边上的交点
  var edge = function (k, i, j) {   // k 'h'：(i, j)—(i+1, j)；'v'：(i, j)—(i, j+1)
    var id = k + i + ',' + j;
    if (!pos[id]) {
      var a = val(i, j), b = k === 'h' ? val(i + 1, j) : val(i, j + 1), f = (level - a) / (b - a);
      pos[id] = k === 'h' ? [X(i) + (X(i + 1) - X(i)) * f, Y(j)] : [X(i), Y(j) + (Y(j + 1) - Y(j)) * f];
    }
    return id;
  };
  var adj = {}, link = function (p, q) { (adj[p] = adj[p] || []).push(q); (adj[q] = adj[q] || []).push(p); };
  for (var j = 0; j < ny - 1; j++) for (var i = 0; i < nx - 1; i++) {
    var tl = val(i, j) > level, tr = val(i + 1, j) > level, br = val(i + 1, j + 1) > level, bl = val(i, j + 1) > level;
    var c = (tl ? 8 : 0) | (tr ? 4 : 0) | (br ? 2 : 0) | (bl ? 1 : 0);
    if (c === 0 || c === 15) continue;
    var T = function () { return edge('h', i, j); }, B = function () { return edge('h', i, j + 1); }, L = function () { return edge('v', i, j); }, R = function () { return edge('v', i + 1, j); };
    var mid = (val(i, j) + val(i + 1, j) + val(i + 1, j + 1) + val(i, j + 1)) / 4 > level;
    switch (c) {
      case 1: case 14: link(L(), B()); break;
      case 2: case 13: link(B(), R()); break;
      case 3: case 12: link(L(), R()); break;
      case 4: case 11: link(T(), R()); break;
      case 6: case 9: link(T(), B()); break;
      case 7: case 8: link(L(), T()); break;
      case 5: if (mid) { link(L(), T()); link(B(), R()); } else { link(L(), B()); link(T(), R()); } break;
      case 10: if (mid) { link(L(), B()); link(T(), R()); } else { link(L(), T()); link(B(), R()); } break;
    }
  }
  var used = {}, out = [];
  var walk = function (start) {
    var line = [start], prev = null, cur = start;
    used[start] = true;
    for (;;) {
      var nb = (adj[cur] || []).filter(function (n) { return n !== prev && !used[n]; });
      if (!nb.length) break;
      prev = cur; cur = nb[0]; used[cur] = true; line.push(cur);
    }
    return line;
  };
  // 先走端点（只连一条边的交点，在图边上），再走剩下的闭合线
  Object.keys(adj).forEach(function (id) { if (!used[id] && adj[id].length === 1) out.push({ ids: walk(id), closed: false }); });
  Object.keys(adj).forEach(function (id) { if (!used[id]) { var ids = walk(id); ids.push(ids[0]); out.push({ ids: ids, closed: true }); } });
  return out.map(function (l) { return { pts: l.ids.map(function (id) { return pos[id]; }), closed: l.closed }; });
}
function atmosPolyD(pts, closed) { return 'M' + pts.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('L') + (closed ? 'Z' : ''); }

// —— 等压线图（人教版选择性必修 1 图 3.5、3.8）——
// 浅黄底上画棕色等压线，几个高、低压中心按高斯分布叠出气压场（示意），每条线写一个数值；可加高压脊、低压槽（红色虚线）、鞍、锋线，
// 再在一点画水平气压梯度力、地转偏向力、摩擦力和风向。不传 centers 时画教材图 3.5 的模式图。
// (x, y) 是图的左上角，centers、marks、axes、fronts、probe 的坐标都相对于它（设计像素）。
// opts = { width（默认 960）, height（默认 680）, centers（[{ x, y, p, r, shape }]：中心气压 p hPa，影响半径 r；shape 为 true 的只改形状，不写高、低）, base（背景气压，默认 1 008）,
//          interval（等压距，默认 2.5）, labels（默认 true：等压线数值、高 / 低、图例）, marks（[{ name, at }]：就地写的字，如「鞍」）,
//          axes（[{ type: 'ridge' / 'trough', points }]：高压脊、低压槽，红色虚线，中点旁写「脊」「槽」）,
//          fronts（[{ type: 'cold' / 'warm' / 'stationary', points, side }]：锋线，见 atmosFrontLine）,
//          probe（{ at, friction（默认 true，false 时是高空风，平行于等压线）}：画三力和风向）, hemisphere（'N' / 'S'，默认 'N'）, highlight }
// 结构名：等压线、脊、槽、锋线、风向。
// 锋面位于低压槽中：传了 fronts 时，气压场沿锋线减去一道窄槽（离锋线越近越低，锋线上折出尖角），等压线过锋线时折向高压一侧。
// 返回 { parts, box, p(x, y) → 该点气压（相对坐标）, probe（传了 probe 才有：{ at, wind（如「东北风」）, tip（风向箭头尖）}）}。
// 每个高、低压中心按教材图 3.5 都有闭合等压线：上「低」1 002.5、1 005.0，左下「低」1 000.0—1 005.0，下「高」1 012.5；右上「高」不到 1 017.5，
// 1 015.0 伸到图边。中心强度和半径按这些闭合圈调过（其他中心的影响会抬高或压低各中心的实际值）。
var ATMOS_ISOBAR_MODEL = {   // 图 3.5 的模式：按教材图量的位置换到 960 × 680
  centers: [{ x: 40, y: 30, p: 1016, r: 250 }, { x: 458, y: 172, p: 998.2, r: 100 }, { x: 850, y: 70, p: 1016.8, r: 230 },
    { x: 222, y: 424, p: 997, r: 130 }, { x: 560, y: 575, p: 1015.5, r: 85 }, { x: 930, y: 610, p: 1001, r: 190 },
    // 只改形状、不写「高」「低」的小中心：把等压线拉成两条槽、一条脊（自身不形成闭合圈）
    { x: 560, y: 330, p: 1004.5, r: 60, shape: true }, { x: 130, y: 560, p: 1004.5, r: 60, shape: true }, { x: 450, y: 420, p: 1011, r: 60, shape: true }],
  axes: [{ type: 'trough', points: [[480, 215], [600, 365]] }, { type: 'ridge', points: [[823, 140], [748, 410]] },
    { type: 'ridge', points: [[380, 320], [500, 500]] }, { type: 'trough', points: [[205, 470], [42, 633]] }],
  marks: [{ name: '鞍', at: [327, 267] }, { name: '鞍', at: [708, 433] }],
};
function isobars(parent, x, y, opts) {
  opts = opts || {};
  var W = opts.width || 960, H = opts.height || 680, model = !opts.centers, M = model ? ATMOS_ISOBAR_MODEL : opts;
  var centers = M.centers || [], base = opts.base == null ? 1008 : +opts.base, iv = opts.interval || 2.5, labels = opts.labels !== false;
  var fronts = (opts.fronts || []).map(function (f) { return atmosSmooth(f.points, 6); });
  var dSeg = function (px, py, a, b) {
    var dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / l2));
    return Math.hypot(px - a[0] - t * dx, py - a[1] - t * dy);
  };
  var p = function (px, py) {
    var s = base;
    centers.forEach(function (c) { var d2 = (px - c.x) * (px - c.x) + (py - c.y) * (py - c.y); s += (c.p - base) * Math.exp(-d2 / (2 * c.r * c.r)); });
    fronts.forEach(function (f) {   // 槽深约一个等压距，宽 30
      var d = Infinity;
      for (var i = 1; i < f.length; i++) d = Math.min(d, dSeg(px, py, f[i - 1], f[i]));
      s -= iv * 0.9 * Math.exp(-d / 30);
    });
    return s;
  };
  var g = svgEl(parent, 'g', {}, 'bd-atmos-isobars'), anchors = {};
  var id = 'bd-atmos-map-' + (isobars.n = (isobars.n || 0) + 1), cp = svgEl(svgEl(g, 'defs', {}), 'clipPath', { id: id });
  svgEl(cp, 'rect', { x: x, y: y, width: W, height: H });
  svgEl(g, 'rect', { x: x, y: y, width: W, height: H }, 'bd-atmos-map');
  var inner = svgEl(g, 'g', { 'clip-path': 'url(#' + id + ')' });
  var grid = atmosGrid(function (gx, gy) { return p(gx - x, gy - y); }, x, y, W, H, 6);
  var lg = svgEl(inner, 'g', { 'data-part': '等压线' }), taken = [], lines = [], lineSamples = [];
  for (var lv = Math.ceil(grid.min / iv) * iv; lv <= grid.max; lv += iv) {
    atmosContours(grid, lv).forEach(function (l) {
      svgEl(lg, 'path', { d: atmosPolyD(l.pts, l.closed) }, 'bd-atmos-isoline');
      l.level = lv; lines.push(l);
    });
  }
  anchors['等压线'] = lines.length ? lines[0].pts[Math.floor(lines[0].pts.length / 2)] : [x + W / 2, y + H / 2];
  var hit = function (r, o) { return r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]; };
  var free = function (r) {
    return !taken.some(function (o) { return hit(r, o); }) && !lineSamples.some(function (q) { return q[0] > r[0] && q[0] < r[2] && q[1] > r[1] && q[1] < r[3]; });
  };
  var tg = svgEl(g, 'g', {}), ext = [x, y, x + W, y + H];
  // 高、低压中心、鞍、脊和槽的名称先占位置，等压线数值和力的名称避开它们
  if (labels) centers.forEach(function (c) {
    if (c.shape || c.x < 30 || c.x > W - 30 || c.y < 30 || c.y > H - 30) return;
    svgEl(tg, 'text', { x: x + c.x, y: y + c.y + 11, 'text-anchor': 'middle' }, 'bd-label', c.p > base ? '高' : '低');
    taken.push([x + c.x - 22, y + c.y - 22, x + c.x + 22, y + c.y + 22]);
  });
  if (labels) (M.marks || []).forEach(function (mk) {
    svgEl(tg, 'text', { x: x + mk.at[0], y: y + mk.at[1] + 11, 'text-anchor': 'middle' }, 'bd-label', mk.name);
    taken.push([x + mk.at[0] - 22, y + mk.at[1] - 22, x + mk.at[0] + 22, y + mk.at[1] + 22]);
  });
  (M.axes || []).forEach(function (a) {
    var name = a.type === 'ridge' ? '脊' : '槽', ag = svgEl(inner, 'g', { 'data-part': name, 'data-hl': '' }), pts = a.points.map(function (q) { return [x + q[0], y + q[1]]; });
    svgEl(ag, 'path', { d: atmosPolyD(pts) }, 'bd-aux bd-dash bd-atmos-axis');
    atmosSmooth(pts, 8).forEach(function (q) { lineSamples.push(q); });
    var m = pts[Math.floor(pts.length / 2)], m2 = pts.length % 2 ? m : [(pts[pts.length / 2 - 1][0] + m[0]) / 2, (pts[pts.length / 2 - 1][1] + m[1]) / 2];
    if (labels) { svgEl(tg, 'text', { x: m2[0] + 30, y: m2[1] + 11, 'text-anchor': 'middle' }, 'bd-label', name); taken.push([m2[0] + 8, m2[1] - 22, m2[0] + 52, m2[1] + 22]); }
    if (!anchors[name]) anchors[name] = m2;
  });
  (opts.fronts || []).forEach(function (f, i) {
    var fg = svgEl(inner, 'g', { 'data-part': '锋线', 'data-hl': '' });
    atmosFrontLine(fg, f.points.map(function (q) { return [x + q[0], y + q[1]]; }), f.type, f.side);
    fronts[i].forEach(function (q) { lineSamples.push([x + q[0], y + q[1]]); });
    if (!anchors['锋线']) anchors['锋线'] = [x + f.points[0][0], y + f.points[0][1]];
  });
  // 等压线数值：开口的线写在图框外、线的端点旁（先上、右，再下、左），线一直画到图框；闭合的线写在最上面一点，线在数值处断开
  if (labels) lines.forEach(function (l) {
    var text = atmosHpa(l.level, iv % 1 ? 1 : 0), w = text.length * 14 + 4, spots = [];
    if (l.closed) {   // 闭合线：最上、最下、最左、最右四个点依次试
      var ex = function (f) { return l.pts.reduce(function (a, b) { return f(b) < f(a) ? b : a; }); };
      [ex(function (q) { return q[1]; }), ex(function (q) { return -q[1]; }), ex(function (q) { return q[0]; }), ex(function (q) { return -q[0]; })].forEach(function (q) { spots.push([q[0], q[1], 'middle', 0, true]); });
    }
    else [l.pts[0], l.pts[l.pts.length - 1]].forEach(function (e) {
      if (e[1] <= y + 1) spots.push([e[0], y - 22, 'middle', 0]);
      else if (e[0] >= x + W - 1) spots.push([x + W + 10, e[1], 'start', 1]);
      else if (e[1] >= y + H - 1) spots.push([e[0], y + H + 22, 'middle', 2]);
      else spots.push([x - 10, e[1], 'end', 3]);
    });
    spots.sort(function (a, b) { return a[3] - b[3]; });
    for (var k = 0; k < spots.length; k++) {
      var s = spots[k], x0 = s[2] === 'middle' ? s[0] - w / 2 : s[2] === 'end' ? s[0] - w : s[0], r = [x0 - 4, s[1] - 18, x0 + w + 4, s[1] + 18];
      if (s[4] && (r[0] < x || r[2] > x + W || r[1] < y || r[3] > y + H || !free(r))) continue;
      if (!s[4] && taken.some(function (o) { return hit(r, o); })) continue;
      taken.push(r);
      var bg = s[4] && svgEl(tg, 'rect', { y: (s[1] - 15).toFixed(1), height: 30 }, 'bd-atmos-isolabel-bg');
      var te = svgEl(tg, 'text', { x: s[0].toFixed(1), y: (s[1] + 9).toFixed(1), 'text-anchor': s[2] }, 'bd-label bd-tick bd-atmos-isolabel', text);
      var tw = textWidth(te, w) + 8, bx = s[2] === 'middle' ? s[0] - tw / 2 : s[2] === 'end' ? s[0] - tw + 4 : s[0] - 4;
      if (bg) { bg.setAttribute('x', bx.toFixed(1)); bg.setAttribute('width', tw.toFixed(1)); }   // 底色块把闭合线在数值处断开（教材写法），宽度按实际字宽
      else ext = [Math.min(ext[0], bx), Math.min(ext[1], s[1] - 18), Math.max(ext[2], bx + tw), Math.max(ext[3], s[1] + 18)];
      break;
    }
  });
  var ret = { p: p };
  // 风向判读：水平气压梯度力垂直等压线指向低压；北半球风向右偏（有摩擦约 35°，高空 90° 平行于等压线），南半球左偏
  if (opts.probe && opts.probe.at) {
    var at = opts.probe.at, px = x + at[0], py = y + at[1], e = 2;
    var gx = (p(at[0] + e, at[1]) - p(at[0] - e, at[1])) / (2 * e), gy = (p(at[0], at[1] + e) - p(at[0], at[1] - e)) / (2 * e), gl = Math.hypot(gx, gy) || 1;
    var P = [-gx / gl, -gy / gl], fr = opts.probe.friction !== false, th = (fr ? 35 : 90) * (opts.hemisphere === 'S' ? -1 : 1) * Math.PI / 180;
    var rot = function (v, a) { return [v[0] * Math.cos(a) - v[1] * Math.sin(a), v[0] * Math.sin(a) + v[1] * Math.cos(a)]; };
    var Wd = rot(P, th), side = opts.hemisphere === 'S' ? -1 : 1, Lp = 120;
    var fc = rot(Wd, side * Math.PI / 2), lc = fr ? Lp * Math.sin(Math.abs(th)) : Lp;
    var pg = svgEl(g, 'g', {}), wg = svgEl(g, 'g', { 'data-part': '风向', 'data-hl': '' });
    var tip = function (v, l) { return [px + v[0] * l, py + v[1] * l]; };
    svgEl(pg, 'line', { x1: px, y1: py, x2: tip(P, Lp - 18)[0].toFixed(1), y2: tip(P, Lp - 18)[1].toFixed(1) }, 'bd-aux bd-dash bd-atmos-pgf');
    atmosHead(pg, tip(P, Lp), P, 'atmos-pgf', 22);
    atmosArrow(pg, [px, py], tip(fc, lc), 'cat-1', 22);
    if (fr) atmosArrow(pg, [px, py], tip([-Wd[0], -Wd[1]], Lp * Math.cos(th)), 'cat-3', 22);
    atmosArrow(wg, [px, py], tip(Wd, 140), 'atmos-wind', 24);
    svgEl(g, 'circle', { cx: px, cy: py, r: 8 }, 'bd-dot-observe');
    var forces = [[Wd, 140, '风向'], [P, Lp, '水平气压梯度力'], [fc, lc, '地转偏向力']].concat(fr ? [[[-Wd[0], -Wd[1]], Lp * Math.cos(th), '摩擦力']] : []);
    forces.forEach(function (q) { for (var t = 0; t <= q[1]; t += 8) lineSamples.push(tip(q[0], t)); });   // 四支箭头也是障碍
    if (labels) {   // 力的名称紧贴箭头尖、在箭头的延长线上；挡住槽线、脊线、锋线、中心名称或别的名称时，绕箭头尖转一点，再退到箭身两侧
      forces.forEach(function (q) {
        var d = q[0], hw = q[2].length * 14 + 4, hh = 17, best = null;
        var sup = function (v) { return hw * Math.abs(v[0]) + hh * Math.abs(v[1]); };
        var cands = [];
        [0, 20, -20, 40, -40, 60, -60, 80, -80].forEach(function (deg) {
          var v = rot(d, deg * Math.PI / 180), c = tip(d, q[1]);
          [8, 36].forEach(function (gp) { cands.push([c[0] + v[0] * (sup(v) + gp), c[1] + v[1] * (sup(v) + gp)]); });
        });
        [0.75, 0.5].forEach(function (f) {
          [1, -1].forEach(function (sd) { var n = [-d[1] * sd, d[0] * sd], c = tip(d, q[1] * f); cands.push([c[0] + n[0] * (sup(n) + 10), c[1] + n[1] * (sup(n) + 10)]); });
        });
        // 依次试；都有遮挡时取压住线最少、不压别的名称的一处
        var score = function (r) {
          if (r[0] < x || r[2] > x + W || r[1] < y || r[3] > y + H) return Infinity;
          return 100 * taken.filter(function (o) { return hit(r, o); }).length + lineSamples.filter(function (q2) { return q2[0] > r[0] && q2[0] < r[2] && q2[1] > r[1] && q2[1] < r[3]; }).length;
        };
        var bs = Infinity;
        cands.some(function (c2) {
          var sc = score([c2[0] - hw, c2[1] - hh, c2[0] + hw, c2[1] + hh]);
          if (sc < bs) { bs = sc; best = c2; }
          return sc === 0;
        });
        taken.push([best[0] - hw, best[1] - hh, best[0] + hw, best[1] + hh]);
        svgEl(g, 'text', { x: best[0].toFixed(1), y: (best[1] + 10).toFixed(1), 'text-anchor': 'middle' }, 'bd-label bd-atmos-force-label', q[2]);
      });
    }
    // 风向名：风从哪个方向吹来（北在上）
    var from = Math.atan2(Wd[0], -Wd[1]) * 180 / Math.PI + 180, names = ['北风', '东北风', '东风', '东南风', '南风', '西南风', '西风', '西北风'];
    ret.probe = { at: [px, py], wind: names[Math.round(from / 45) % 8], tip: tip(Wd, 140) };
    anchors['风向'] = tip(Wd, 70);
  }
  if (labels) {   // 图例：一小段等压线和单位（教材写法），写在图框下方、底边数值的下面
    var ly = ext[3] + 34;
    svgEl(g, 'line', { x1: x, y1: ly, x2: x + 40, y2: ly }, 'bd-atmos-isoline');
    svgEl(g, 'text', { x: x + 52, y: ly + 10 }, 'bd-label bd-tick', '海平面等压线 / hPa');
    ext[3] = ly + 24;
  }
  ret.box = ext;
  ret.parts = atmosParts(g, anchors, opts);
  return ret;
}
// 云：几个圆的并集，算成一条闭合路径，统一填色、描一条 3px 墨线。circles = [[cx, cy, r], …]。
// 云底压在锋面上时传 base = { flat, under, along }：flat 是并进云里的多边形（锋面到底排圆心，补上圆之间的缝），
// under(p) 判断点在锋面以下（这部分切掉），along(a, b) 返回锋面上从 a 到 b 的一串点，用来把路径沿锋面闭合。
function atmosCloud(parent, circles, base) {
  var d = atmosBlob(circles, base);
  if (d) svgEl(parent, 'path', { d: d }, 'bd-atmos-cloud');
}
function atmosBlob(circles, base) {
  base = base || {};
  var flat = base.flat, f1 = function (v) { return v.toFixed(1); };
  var inPoly = function (p, poly) {
    for (var i = 0, j = poly.length - 1, c = false; i < poly.length; j = i++) {
      if ((poly[i][1] > p[1]) !== (poly[j][1] > p[1]) && p[0] < (poly[j][0] - poly[i][0]) * (p[1] - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]) c = !c;
    }
    return c;
  };
  var blocked = function (p, k) {
    for (var j = 0; j < circles.length; j++) if (j !== k && Math.hypot(p[0] - circles[j][0], p[1] - circles[j][1]) < circles[j][2] - 0.01) return true;
    return (flat && inPoly(p, flat)) || (base.under ? base.under(p) : false);
  };
  // 每个圆上没被别的圆、多边形盖住、也不在锋面以下的弧段（屏幕上顺时针，角度增大）
  var arcs = [], N = 360;
  circles.forEach(function (c, k) {
    var at = function (a) { return [c[0] + c[2] * Math.cos(a), c[1] + c[2] * Math.sin(a)]; }, A = function (i) { return 2 * Math.PI * i / N; };
    var free = [];
    for (var i = 0; i < N; i++) free.push(!blocked(at(A(i)), k));
    if (free.every(Boolean)) { arcs.push({ c: c, a0: 0, a1: 2 * Math.PI, full: true }); return; }
    var edge = function (a, b) { for (var it = 0; it < 24; it++) { var m = (a + b) / 2; if (blocked(at(m), k)) a = m; else b = m; } return b; };   // a 盖住、b 露出
    for (var s = 0; s < N; s++) {
      if (!free[s] || free[(s + N - 1) % N]) continue;
      var e = s; while (free[(e + 1) % N] && e - s < N) e++;
      var a0 = edge(A(s - 1), A(s)), a1 = edge(A(e + 1), A(e));
      arcs.push({ c: c, a0: a0, a1: a1, p0: at(a0), p1: at(a1) });
    }
  });
  var full = arcs.filter(function (a) { return a.full; });
  if (full.length && arcs.length === 1) { var c0 = full[0].c; return 'M' + f1(c0[0] - c0[2]) + ' ' + f1(c0[1]) + 'a' + c0[2] + ' ' + c0[2] + ' 0 1 1 ' + f1(2 * c0[2]) + ' 0a' + c0[2] + ' ' + c0[2] + ' 0 1 1 ' + f1(-2 * c0[2]) + ' 0Z'; }
  arcs = arcs.filter(function (a) { return !a.full; });
  // 首尾相接连成一条：从起点不接在别的弧末端的那一段开始（起点在锋面上）；圈里的小空洞不画，外轮廓的填色盖住它
  var near = function (p, q) { return Math.hypot(p[0] - q[0], p[1] - q[1]) < 2; };
  var used = [], best = null;
  var chain = function (i0) {
    var list = [i0], cur = i0; used[i0] = true;
    for (;;) {
      var nx = -1;
      for (var j = 0; j < arcs.length; j++) if (!used[j] && near(arcs[j].p0, arcs[cur].p1)) { nx = j; break; }
      if (nx < 0) break;
      used[nx] = true; list.push(nx); cur = nx;
    }
    return list;
  };
  var open = arcs.map(function (a, i) { return arcs.some(function (b) { return near(b.p1, a.p0); }) ? -1 : i; }).filter(function (i) { return i >= 0; });
  var loops = open.map(chain);
  arcs.forEach(function (_, i) { if (!used[i]) loops.push(chain(i)); });
  var len = function (l) { return l.reduce(function (s, i) { return s + arcs[i].c[2] * (arcs[i].a1 - arcs[i].a0 + (arcs[i].a1 < arcs[i].a0 ? 2 * Math.PI : 0)); }, 0); };
  loops.forEach(function (l) { if (!best || len(l) > len(best)) best = l; });
  if (!best) return '';
  var d = 'M' + arcs[best[0]].p0.map(f1).join(' ');
  best.forEach(function (i) {
    var a = arcs[i], span = a.a1 - a.a0 + (a.a1 < a.a0 ? 2 * Math.PI : 0);
    d += 'A' + f1(a.c[2]) + ' ' + f1(a.c[2]) + ' 0 ' + (span > Math.PI ? 1 : 0) + ' 1 ' + a.p1.map(f1).join(' ');
  });
  var last = arcs[best[best.length - 1]].p1, first = arcs[best[0]].p0;
  if (!near(last, first) && base.along) base.along(last, first).forEach(function (p) { d += 'L' + p.map(f1).join(' '); });
  return d + 'Z';
}
// 地面：一条墨线，下面一排等距斜线（教材剖面的地面画法）
function atmosGround(parent, x0, x1, gy) {
  var d = '';
  for (var gx = x0 + 18; gx <= x1; gx += 18) d += 'M' + gx.toFixed(1) + ' ' + gy + 'l-14 16';
  svgEl(parent, 'path', { d: d }, 'bd-atmos-hatch');
  svgEl(parent, 'line', { x1: x0, y1: gy, x2: x1, y2: gy }, 'bd-ink');
}
// 弧形箭头：沿二次贝塞尔 a → c → b 画线，终点画三角头
function atmosCurve(parent, a, c, b, cls, size) {
  var dx = b[0] - c[0], dy = b[1] - c[1], l = Math.hypot(dx, dy) || 1, e = [b[0] - dx / l * size * 0.8, b[1] - dy / l * size * 0.8];
  svgEl(parent, 'path', { d: 'M' + a.map(f1) + 'Q' + c.map(f1) + ' ' + e.map(f1) }, 'bd-main bd-' + cls);
  atmosHead(parent, b, [dx, dy], cls, size);
  function f1(v) { return v.toFixed(1); }
}

// —— 气旋与反气旋（人教版选择性必修 1 图 3.6、3.7）——
// 平面：三条闭合等压线（教材 1 000.0、1 002.5、1 005.0 hPa），十字虚线是水平气压梯度力，四支弧形箭头是偏转后的风向；
// 北半球气旋逆时针流入、反气旋顺时针流出，南半球左右镜像。剖面：气旋中心上升、成云致雨，反气旋中心下沉、天气晴朗。
// (x, y)：有平面图时是平面图的中心，剖面在它右边，地面和平面图底边齐平；只画剖面时是地面上中心的位置。
// opts = { type（'cyclone' / 'anticyclone'，默认 'cyclone'）, hemisphere（'N' / 'S'，默认 'N'）, view（'plan' / 'section' / 'both'，默认 'both'）,
//          r（平面图最外一圈等压线的半径，默认 200；剖面按它缩放）, forces（默认 true：画气压梯度力虚线箭头）, wind（默认 true：画风向箭头）,
//          weather（默认 true：剖面画云和雨，或写「晴」）, labels（默认 true：低 / 高、等压线数值、图例、上升 / 下沉）, highlight、hidden }
// 结构名：等压线、气压梯度力、风向、上升气流 / 下沉气流、云、雨。
// 返回 { parts, box, center（平面图中心，只画剖面时为地面中心）, ground（剖面地面的左右端）}。
function cyclone(parent, x, y, opts) {
  opts = opts || {};
  var low = opts.type !== 'anticyclone', south = opts.hemisphere === 'S', view = opts.view || 'both', labels = opts.labels !== false;
  var r = opts.r || 200, plan = view !== 'section', sec = view !== 'plan';
  var g = svgEl(parent, 'g', {}, 'bd-atmos-cyclone'), anchors = {}, box = [Infinity, Infinity, -Infinity, -Infinity];
  var grow = function (b) { box = [Math.min(box[0], b[0]), Math.min(box[1], b[1]), Math.max(box[2], b[2]), Math.max(box[3], b[3])]; };
  var S = south ? -1 : 1;
  // 极坐标（数学方向，逆时针为正）→ 屏幕；南半球左右镜像
  var P = function (rr, deg) { var a = deg * Math.PI / 180; return [x + S * rr * Math.cos(a), y - rr * Math.sin(a)]; };
  var head = Math.max(16, r * 0.1), f1 = function (v) { return v.toFixed(1); };

  if (plan) {
    var vals = low ? [1000, 1002.5, 1005] : [1005, 1002.5, 1000], radii = [0.4, 0.7, 1];
    var ig = svgEl(g, 'g', { 'data-part': '等压线' });
    radii.forEach(function (k, i) {
      var deg = -52, rr = r * k;
      if (!labels) { svgEl(ig, 'circle', { cx: x, cy: y, r: rr }, 'bd-atmos-isobar'); return; }
      // 数值沿圈写在右下、顺着切线，圈只在数值处断开（教材写法）：断口按实际字宽，两头各留 4
      var at = P(rr, deg), rot = south ? deg + 90 : -(deg + 90);
      var te = svgEl(ig, 'text', { x: at[0].toFixed(1), y: at[1].toFixed(1), 'text-anchor': 'middle', dy: '0.35em', transform: 'rotate(' + rot + ' ' + at[0].toFixed(1) + ' ' + at[1].toFixed(1) + ')' }, 'bd-label bd-tick bd-atmos-ring-value', atmosHpa(vals[i]));
      var ga = (textWidth(te, 70) / 2 + 4) / rr * 180 / Math.PI, a0 = P(rr, deg + ga), a1 = P(rr, deg - ga);
      ig.insertBefore(svgEl(ig, 'path', { d: 'M' + a0.map(f1) + 'A' + rr + ' ' + rr + ' 0 1 ' + (south ? 1 : 0) + ' ' + a1.map(f1) }, 'bd-atmos-isobar'), te);
    });
    anchors['等压线'] = P(r, 135);
    if (labels) svgEl(g, 'text', { x: x, y: y + 11, 'text-anchor': 'middle' }, 'bd-label', low ? '低' : '高');
    // 气压梯度力：十字虚线，箭头指向低压（气旋向内，反气旋向外）
    if (opts.forces !== false) {
      var fg = svgEl(g, 'g', { 'data-part': '气压梯度力', 'data-hl': '' });
      [0, 90, 180, 270].forEach(function (deg) {
        var o = P(r * 1.04, deg), n = P(r * 0.2, deg);
        var from = low ? o : n, to = low ? n : o;
        svgEl(fg, 'line', { x1: from[0].toFixed(1), y1: from[1].toFixed(1), x2: (to[0] - (to[0] - from[0]) / (r * 0.84) * head * 0.8).toFixed(1), y2: (to[1] - (to[1] - from[1]) / (r * 0.84) * head * 0.8).toFixed(1) }, 'bd-aux bd-dash bd-atmos-pgf');
        atmosHead(fg, to, [to[0] - from[0], to[1] - from[1]], 'atmos-pgf', head * 0.85);
      });
      anchors['气压梯度力'] = P(r * 0.6, 0);
    }
    // 风向：每支沿螺线转 50°。气旋从外圈转进内圈（逆时针），反气旋从内圈转出外圈（顺时针）；南半球由 P 镜像。
    // 起点错开，四支都不经过右下角的等压线数值
    if (opts.wind !== false) {
      var wg = svgEl(g, 'g', { 'data-part': '风向', 'data-hl': '' });
      (low ? [60, 150, 240, 330] : [20, 110, 200, 290]).forEach(function (deg0) {
        var pts = [];
        for (var i = 0; i <= 24; i++) {
          var f = i / 24, rr = low ? r * (0.82 - 0.34 * f) : r * (0.48 + 0.34 * f), deg = low ? deg0 + 50 * f : deg0 - 50 * f;
          pts.push(P(rr, deg));
        }
        var end = pts[pts.length - 1], pre = pts[pts.length - 3], dir = [end[0] - pre[0], end[1] - pre[1]], l = Math.hypot(dir[0], dir[1]);
        var cut = end.slice(), k = pts.length - 1;
        while (k > 0 && Math.hypot(pts[k][0] - end[0], pts[k][1] - end[1]) < head * 0.8) k--;
        cut = pts.slice(0, k + 1);
        svgEl(wg, 'polyline', { points: cut.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' ') }, 'bd-aux bd-atmos-wind');
        atmosHead(wg, end, [dir[0] / l, dir[1] / l], 'atmos-wind', head);
      });
      anchors['风向'] = P(r * 0.65, 85);
    }
    grow([x - r - 20, y - r - 20, x + r + 20, y + r + 20]);
    if (labels) {   // 图例：实线箭头是风向，虚线箭头是气压梯度力
      var ly = y + r + 64, lx = x - r;
      atmosArrow(g, [lx + 64, ly], [lx, ly], 'atmos-wind', head * 0.8);
      svgEl(g, 'text', { x: lx + 80, y: ly + 11 }, 'bd-label', '风向');
      if (opts.forces !== false) {
        svgEl(g, 'line', { x1: lx + 270, y1: ly, x2: lx + 222, y2: ly }, 'bd-aux bd-dash bd-atmos-pgf');
        atmosHead(g, [lx + 206, ly], [-1, 0], 'atmos-pgf', head * 0.7);
        svgEl(g, 'text', { x: lx + 286, y: ly + 11 }, 'bd-label', '气压梯度力');
      }
      // 单位写在左下角圈外（南半球数值在左下，单位换到右下），右端离最外圈 16
      svgEl(g, 'text', { x: x - S * (Math.sqrt(64 * r - 1024) + 16), y: y + r - 4, 'text-anchor': south ? 'start' : 'end' }, 'bd-label bd-tick', '单位：hPa');
      grow([lx - 16, ly - 30, lx + (opts.forces !== false ? 456 : 150), ly + 24]);
    }
  }

  var ground = [];
  if (sec) {
    var W = r * 2.2, H = r * 1.9, cx = plan ? x + r + 96 + W / 2 : x, gy = plan ? y + r : y, u = W / 2;
    var A = function (fx, fy) { return [cx + fx * u, gy - fy * H]; };
    var sg = svgEl(g, 'g', {}), rainName = false;
    if (low && opts.weather !== false) {
      var cg = svgEl(sg, 'g', { 'data-part': '云' });
      // 积雨云：底部三团、中段两团、顶部向两侧铺开（教材图 3.6b 的云柱）
      var toPx = function (c) { var p = A(c[0], c[1]); return [p[0], p[1], c[2] * u]; };
      atmosCloud(cg, [[-0.30, 0.30, 0.20], [0, 0.26, 0.22], [0.30, 0.30, 0.20], [-0.26, 0.52, 0.22], [0.26, 0.52, 0.22], [0, 0.55, 0.26],
        [-0.36, 0.76, 0.22], [0, 0.80, 0.27], [0.36, 0.76, 0.22], [-0.55, 0.86, 0.16], [0.55, 0.86, 0.16]].map(toPx));
      anchors['云'] = A(-0.62, 0.86);
      var rg = svgEl(sg, 'g', { 'data-part': '雨' }), d = '';
      for (var fx = -0.21; fx <= 0.25; fx += 0.075) d += 'M' + A(fx + 0.06, 0.12).map(function (v) { return v.toFixed(1); }) + 'L' + A(fx - 0.02, 0.012).map(function (v) { return v.toFixed(1); });
      svgEl(rg, 'path', { d: d }, 'bd-atmos-rain');
      anchors['雨'] = A(0.2, 0.06);
      rainName = labels;
    }
    var upY = gy - (0.8 * H + 0.27 * u) + 34;   // 「上升」的中心：云顶以下 34
    var ag = svgEl(sg, 'g', { 'data-part': low ? '上升气流' : '下沉气流', 'data-hl': '' }), hs = head * 0.9, tg = svgEl(g, 'g', {});   // tg：名称层，画在光晕之上
    if (low) {   // 近地面从四周流入，中心上升，高空向四周流出
      atmosArrow(ag, A(0, 0.03), [cx, upY + 34], 'atmos-air', hs);
      [-1, 1].forEach(function (s) {
        atmosCurve(ag, A(s * 0.92, 0.08), A(s * 0.24, 0.08), A(s * 0.2, 0.36), 'atmos-air', hs);
        atmosCurve(ag, A(s * 0.2, 0.46), A(s * 0.18, 0.86), A(s * 0.72, 0.96), 'atmos-air', hs);
      });
    } else {     // 高空从四周流入，中心下沉，近地面向四周流出
      atmosArrow(ag, A(0, 0.9), A(0, 0.03), 'atmos-air', hs);
      [-1, 1].forEach(function (s) {
        atmosCurve(ag, A(s * 0.72, 0.96), A(s * 0.18, 0.86), A(s * 0.2, 0.46), 'atmos-air', hs);
        atmosCurve(ag, A(s * 0.2, 0.36), A(s * 0.22, 0.04), A(s * 0.9, 0.03), 'atmos-air', hs);
      });
    }
    anchors[low ? '上升气流' : '下沉气流'] = A(0, 0.62);
    // 「上升」写在中央箭头尖上方、两支高空气流之间，离云顶还有一段（图 3.6b）；「下降」写在中央箭头起点旁
    if (labels && low) svgEl(tg, 'text', { x: cx, y: upY + 11, 'text-anchor': 'middle' }, 'bd-label', '上升');
    if (labels && !low) svgEl(tg, 'text', { x: A(0.06, 0)[0], y: A(0, 0.9)[1] + 11 }, 'bd-label', '下降');
    if (!low && opts.weather !== false && labels) svgEl(tg, 'text', { x: A(0.1, 0)[0], y: gy - 16 }, 'bd-label', '晴');
    // 「雨」写在雨区左边、近地面气流线下面的空白处
    if (rainName) svgEl(tg, 'text', { x: A(-0.27, 0)[0], y: gy - 6, 'text-anchor': 'end' }, 'bd-label', '雨');
    atmosGround(sg, cx - u, cx + u, gy);
    ground = [[cx - u, gy], [cx + u, gy]];
    grow([cx - u, gy - H * 1.02, cx + u, gy + 18]);
  }
  return { parts: atmosParts(g, anchors, opts), box: box, center: [x, y], ground: ground };
}
