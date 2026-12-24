/* 器材 · 化学实验装置：stopperTube（带导管的橡胶塞）、trough（水槽）、gasSetup（气体制取装置：发生装置 + 收集装置）、
 * airtightCheck（连接仪器、检查装置气密性）、testTubeHolder（试管夹夹试管）、crucibleTongs（坩埚钳）、splint（木条）。
 * 依赖 components.js 的 svgEl，art.js 的 art()、callouts()，lab.js 的 testTube、flask、gasBottle、beaker、alcoholLamp、ironStand 和 lab* 几何工具。
 * 尺寸和 lab.js 的仪器按教材比例配：玻璃导管外径 12，试管内半径 22，锥形瓶瓶颈半径 34，集气瓶瓶口半径 62。 */

// 容器口：橡胶塞的口径 size，塞子高和顶面宽之比 ratio，容器口厚边 lip = [半宽, 厚边中心离口中心沿轴向里的距离, 厚度, 圆角]，和 lab.js 各容器画的厚边重合。
// ratio 照教材量：试管塞高比宽大（图 1-34、p114 约 1.15），锥形瓶塞矮一些（图 6-12 约 0.85），集气瓶塞扁（图 2-3）。
var CHEMLAB_MOUTH = { tube: { size: 22, ratio: 1.15, lip: [29, -1, 10, 5] }, flask: { size: 34, ratio: 0.85, lip: [44, -1, 14, 7] }, bottle: { size: 62, ratio: 0.58, lip: [72, 5, 10, 3] } };

// 橡胶塞：顶面半宽 tw、底面半宽 bw、高 h，塞进容器口的深度 depth（约三分之一），露在口外的高度 top。m 是 CHEMLAB_MOUTH 的一项
function chemlabStopper(m) {
  var tw = m.size * 1.15 + 4, h = m.ratio * 2 * tw;
  return { tw: tw, bw: m.size * 0.9, h: h, depth: h / 3, top: h * 2 / 3 };
}

// 把组 group 里 lab.js 画的焦点色液面线换成普通液面线 cls（不是学生要看的液面）；cls 为 null 时去掉这条线
function chemlabPlain(group, cls) {
  Array.prototype.forEach.call(group.querySelectorAll('line.bd-observe'), function (l) {
    if (cls === null) l.parentNode.removeChild(l); else l.setAttribute('class', cls);
  });
}

function chemlabPt(p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }

// 折线拐角倒成圆角，r 是圆角半径（不超过相邻两段的一半）
function chemlabRound(pts, r) {
  var d = 'M ' + chemlabPt(pts[0]);
  for (var i = 1; i < pts.length - 1; i++) {
    var a = pts[i - 1], p = pts[i], b = pts[i + 1];
    var la = Math.hypot(p[0] - a[0], p[1] - a[1]), lb = Math.hypot(b[0] - p[0], b[1] - p[1]), k = Math.min(r, la / 2, lb / 2);
    d += ' L ' + chemlabPt([p[0] + (a[0] - p[0]) * k / la, p[1] + (a[1] - p[1]) * k / la]) + ' Q ' + chemlabPt(p) + ' ' + chemlabPt([p[0] + (b[0] - p[0]) * k / lb, p[1] + (b[1] - p[1]) * k / lb]);
  }
  return d + ' L ' + chemlabPt(pts[pts.length - 1]);
}

// 折线上按长度比例 t（0…1）取点，返回 { p, dir（单位方向） }
function chemlabAt(pts, t) {
  var lens = [], total = 0;
  for (var i = 1; i < pts.length; i++) { var l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); lens.push(l); total += l; }
  var s = Math.max(0, Math.min(1, t)) * total;
  for (i = 0; i < lens.length; i++) {
    if (s <= lens[i] || i === lens.length - 1) {
      var a = pts[i], b = pts[i + 1], f = lens[i] ? Math.min(1, s / lens[i]) : 0, ux = (b[0] - a[0]) / (lens[i] || 1), uy = (b[1] - a[1]) / (lens[i] || 1);
      return { p: [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], dir: [ux, uy] };
    }
    s -= lens[i];
  }
}

// 第 k 段（pts[k] 到 pts[k+1]）上比例 f（默认 0.5，中点）处在整条折线上的长度比例，放胶皮管用
function chemlabMid(pts, k, f) {
  var total = 0, before = 0;
  for (var i = 1; i < pts.length; i++) {
    var l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (i - 1 < k) before += l;
    if (i - 1 === k) before += l * (f == null ? 0.5 : f);
    total += l;
  }
  return before / total;
}

// 胶皮管接头放在折线上按长度比例 t 的地方，但只落在直段里：离拐角至少圆角半径 22 加半节胶皮管 36 再留 10，离两端至少 46。
// 直段太短放不下时放在这段中点。返回 { p, dir（单位方向） }
function chemlabHoseAt(pts, t) {
  var lens = [], total = 0, i;
  for (i = 1; i < pts.length; i++) { lens.push(Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); total += lens[i - 1]; }
  var s = Math.max(0, Math.min(1, t)) * total, acc = 0;
  for (i = 0; i < lens.length - 1 && s > acc + lens[i]; i++) acc += lens[i];
  var m0 = i ? 68 : 46, m1 = i < lens.length - 1 ? 68 : 46, f = lens[i] < m0 + m1 ? lens[i] / 2 : Math.max(m0, Math.min(lens[i] - m1, s - acc));
  var a = pts[i], b = pts[i + 1], u = [(b[0] - a[0]) / lens[i], (b[1] - a[1]) / lens[i]];
  return { p: [a[0] + u[0] * f, a[1] + u[1] * f], dir: u };
}

// 玻璃导管：沿折线画外径 12 的玻璃管，拐角倒圆，管口平齐截断、画一条细端线。tip 'jet' 时末端 20 收成尖嘴（氢气燃烧用的尖嘴管）。
// open 'start' 时起点不画端线（起点插在漏斗颈里）。
function chemlabTube(parent, pts, tip, open) {
  var q = pts.slice(), n = q.length, e = q[n - 1], b = q[n - 2], l = Math.hypot(e[0] - b[0], e[1] - b[1]), ux = (e[0] - b[0]) / l, uy = (e[1] - b[1]) / l;
  if (tip === 'jet') q[n - 1] = [e[0] - ux * 20, e[1] - uy * 20];
  var d = chemlabRound(q, 22);
  svgEl(parent, 'path', { d: d }, 'bd-chemlab-tube-ink');
  svgEl(parent, 'path', { d: d }, 'bd-chemlab-tube-in');
  function end(p, o) {   // 端线：过管口 p、垂直于方向 o
    var L = Math.hypot(o[0] - p[0], o[1] - p[1]), vx = -(o[1] - p[1]) / L * 6, vy = (o[0] - p[0]) / L * 6;
    svgEl(parent, 'line', { x1: p[0] + vx, y1: p[1] + vy, x2: p[0] - vx, y2: p[1] - vy }, 'bd-chemlab-tube-end');
  }
  if (open !== 'start') end(q[0], q[1]);
  if (tip !== 'jet') end(q[n - 1], q[n - 2]);
  if (tip === 'jet') {
    var s = q[n - 1];
    function cone(w0, w1, cls) {
      svgEl(parent, 'path', { d: 'M ' + chemlabPt([s[0] - uy * w0, s[1] + ux * w0]) + ' L ' + chemlabPt([e[0] - uy * w1, e[1] + ux * w1]) + ' L ' + chemlabPt([e[0] + uy * w1, e[1] - ux * w1]) + ' L ' + chemlabPt([s[0] + uy * w0, s[1] - ux * w0]) + ' Z' }, cls);
    }
    cone(6, 3, 'bd-chemlab-char');
    cone(3.5, 1, 'bd-chemlab-mask');
  }
}

// 胶皮管接头：两段玻璃管之间套一截胶皮管，(p, dir) 是接头中心和导管方向。
// clamp 'closed' 时弹簧夹夹紧，胶皮管中间压扁；'open' 时弹簧夹松开。
function chemlabHose(parent, p, dir, clamp) {
  var g = svgEl(parent, 'g', { transform: 'translate(' + chemlabPt(p).replace(' ', ',') + ') rotate(' + (Math.atan2(dir[1], dir[0]) * 180 / Math.PI).toFixed(2) + ')' });
  var pinch = clamp === 'closed' ? 2.5 : 7;
  svgEl(g, 'path', { d: 'M -16 -7 Q 0 ' + (-pinch) + ' 16 -7 V 7 Q 0 ' + pinch + ' -16 7 Z' }, 'bd-chemlab-hose-mid');
  svgEl(g, 'rect', { x: -36, y: -9, width: 22, height: 18, rx: 4 }, 'bd-chemlab-hose');
  svgEl(g, 'rect', { x: 14, y: -9, width: 22, height: 18, rx: 4 }, 'bd-chemlab-hose');
  if (clamp) {   // 弹簧夹（照图 2-3）：上面两个钢丝圈并排叠成「8」字，两片夹爪横跨胶皮管，下面一个小钢丝圈；夹紧时两片夹爪并拢
    var w = clamp === 'closed' ? 2 : 4.5;
    svgEl(g, 'ellipse', { cx: -3.5, cy: -22, rx: 5.5, ry: 12 }, 'bd-chemlab-wire');
    svgEl(g, 'ellipse', { cx: 3.5, cy: -22, rx: 5.5, ry: 12 }, 'bd-chemlab-wire');
    svgEl(g, 'ellipse', { cx: 0, cy: 18.5, rx: 4, ry: 6 }, 'bd-chemlab-wire');
    svgEl(g, 'path', { d: 'M ' + (-w) + ' -11 V 13 M ' + w + ' -11 V 13', style: 'stroke-width: 3px' }, 'bd-chemlab-wire');
  }
}

// 旋转着插入的方向：绕轴线 (cx, cy) 的半圈椭圆弧，箭头在右端朝上
function chemlabTwist(parent, cx, cy, rx) {
  svgEl(parent, 'path', { d: 'M ' + (cx - rx) + ' ' + cy + ' A ' + rx + ' ' + (rx * 0.32).toFixed(1) + ' 0 0 0 ' + (cx + rx) + ' ' + cy }, 'bd-chemlab-twist');
  svgEl(parent, 'path', { d: 'M ' + (cx + rx - 8) + ' ' + (cy + 4) + ' L ' + (cx + rx) + ' ' + (cy - 12) + ' L ' + (cx + rx + 8) + ' ' + (cy + 4) + ' Z' }, 'bd-chemlab-twist-head');
}

// 一串气泡：从 (x, y0) 往上到 y1，间隔 30，越往上越大，左右交错
function chemlabBubbles(parent, x, y0, y1) {
  for (var i = 0, yy = y0; yy >= y1; i++, yy -= 30) svgEl(parent, 'circle', { cx: x + (i % 2 ? 5 : -5), cy: yy, r: Math.min(8, 5 + i * 0.8) }, 'bd-chemlab-bubble');
}

// 块状固体（大理石、锌粒）：x0…x1 之间铺在 yb 上。每块是底边平的多棱块，相邻两块左右翻转；宽的地方中间再垒一层，后排先画
function chemlabLumps(parent, x0, x1, yb, cls) {
  var n = Math.max(2, Math.round((x1 - x0) / 22)), w = (x1 - x0) / n, shape = [[-1, 0], [-0.92, -0.62], [-0.4, -1], [0.38, -0.92], [0.96, -0.5], [1, 0]];
  function lump(cx, by, r, flip) {
    svgEl(parent, 'path', { d: labPath(shape.map(function (q) { return [cx + (flip ? -q[0] : q[0]) * r, by + q[1] * r * 0.8]; }), true) }, cls);
  }
  for (var i = 1; i < n - 1; i += 2) lump(x0 + (i + 0.5) * w, yb - w * 0.42, w * 0.5, i % 4 === 1);
  for (i = 0; i < n; i++) lump(x0 + (i + 0.5) * w, yb, w * (0.5 + 0.04 * (i % 3)), i % 2 === 1);
}

// 集气瓶内腔，与 gasBottle() 相同（瓶底中心 (x, y)，inverted 倒立），算水面、盖住水槽里的水用
function chemlabBottleInner(x, y, inverted) {
  var s = inverted ? 1 : -1;
  function P(dx, h) { return [x + dx, y + s * h]; }
  var left = [P(-62, 290), P(-62, 262)].concat(labQuad(P(-62, 262), P(-90, 258), P(-90, 220), 6), [P(-90, 16)], labQuad(P(-90, 16), P(-90, 0), P(-74, 0), 4));
  return left.concat(left.map(function (p) { return [2 * x - p[0], p[1]]; }).reverse());
}

// 带导管的橡胶塞：(x, y) 是容器口中心，接 testTube 的 mouth、flask 的 mouth、gasBottle 的 mouth。
// opts = { vessel（'tube' 试管，默认；'flask' 锥形瓶；'bottle' 集气瓶：定塞子大小，并把容器口的厚边重画在塞子前面）, lip（false 时不画厚边，塞子单独放着时用）,
//          angle（同 testTube：塞子轴线偏离竖直的角度，管口朝右上为正）, holes（1 或 2，默认 1）,
//          path（导管露在塞子外面的折线，画布坐标点列，从塞子顶面的孔口接着画；省略只画塞子；两孔时导管穿右边的孔，左孔留给长颈漏斗，见返回的 holes）,
//          inner（导管伸进容器的长度，默认 14，教材要求只伸入少许）, tip（'plain' 默认；'jet' 尖嘴）,
//          hose（胶皮管接头在 path 上的位置，0…1 按长度，落在拐角附近时挪进直段；省略不画）, clamp（'open' / 'closed'：胶皮管上的弹簧夹，要有 hose） }。
// 返回 { top: 塞子顶面中心, holes: 各孔在顶面的位置, inner: 导管在容器里的端点, end: 导管末端 }，后两个只在有 path 时返回。
function stopperTube(parent, x, y, opts) {
  var m = CHEMLAB_MOUTH[opts.vessel] || CHEMLAB_MOUTH.tube, S = chemlabStopper(m), deg = opts.angle || 0, a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  function P(u, v) { return [x + u * c - v * s, y + u * s + v * c]; }   // u 横向，v 沿轴线指向容器里面
  var top = S.top, hu = Math.max(10, m.size * 0.45), holes = opts.holes === 2 ? [-hu, hu] : [0];
  var out = { top: P(0, -top), holes: holes.map(function (u) { return P(u, -top); }) }, outside = null;
  if (opts.path && opts.path.length) {
    var hx = holes[holes.length - 1];
    outside = [P(hx, -top)].concat(opts.path);
    var line = [P(hx, S.depth + (opts.inner == null ? 14 : opts.inner))].concat(outside);
    chemlabTube(parent, line, opts.tip);
    out.inner = line[0];
    out.end = line[line.length - 1];
  }
  var g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' });   // 塞子盖住孔里的导管
  svgEl(g, 'path', { d: labPath([[x - S.tw, y - top], [x + S.tw, y - top], [x + S.bw, y + S.depth], [x - S.bw, y + S.depth]], true) }, 'bd-chemlab-stopper');
  holes.forEach(function (u) {   // 孔道：每个孔两条虚线（照 p114「双孔」），穿着导管的孔就是塞子里那一段导管的管壁
    svgEl(g, 'path', { d: 'M ' + (x + u - 6) + ' ' + (y - top + 3) + ' V ' + (y + S.depth - 3) + ' M ' + (x + u + 6) + ' ' + (y - top + 3) + ' V ' + (y + S.depth - 3) }, 'bd-chemlab-hole');
  });
  if (opts.lip !== false) svgEl(g, 'rect', { x: x - m.lip[0], y: y + m.lip[1] - m.lip[2] / 2, width: 2 * m.lip[0], height: m.lip[2], rx: m.lip[3] }, 'bd-chemlab-lip');
  if (outside && opts.hose != null) { var h = chemlabHoseAt(outside, opts.hose); chemlabHose(parent, h.p, h.dir, opts.clamp); }
  return out;
}

// 水槽：(x, y) 是槽底外沿中心。玻璃槽，槽沿是一圈加厚的边，水用浅蓝平涂。
// opts = { width（默认 440）, height（默认 200）, water（水深，从槽底内表面量，默认 height 的 0.78）,
//          defer（槽里要倒立集气瓶、试管时传 true：先只画槽里的水，画完瓶子再调返回的 front() 盖上槽壁和槽沿） }。
// 返回 { surface: 水面纵坐标, floor: 槽底内表面纵坐标, rim: 槽沿纵坐标, left, right: 内壁横坐标, front（defer 时才有） }。
function trough(parent, x, y, opts) {
  var W = opts.width || 440, H = opts.height || 200, xl = x - W / 2, xr = x + W / 2, rim = y - H, floor = y - 10;
  var depth = Math.max(0, Math.min(H - 20, opts.water == null ? H * 0.78 : opts.water)), surface = floor - depth;
  var shell = 'M ' + xl + ' ' + rim + ' V ' + (y - 12) + ' Q ' + xl + ' ' + y + ' ' + (xl + 12) + ' ' + y + ' H ' + (xr - 12) + ' Q ' + xr + ' ' + y + ' ' + xr + ' ' + (y - 12) + ' V ' + rim;
  svgEl(parent, 'path', { d: shell + ' Z' }, 'bd-glass-fill');
  if (depth > 0) {
    svgEl(parent, 'rect', { x: xl, y: surface, width: W, height: floor - surface }, 'bd-chemlab-water');
    svgEl(parent, 'line', { x1: xl + 4, y1: surface, x2: xr - 4, y2: surface }, 'bd-chemlab-water-line');
  }
  function front() {
    svgEl(parent, 'path', { d: shell }, 'bd-glass');
    svgEl(parent, 'line', { x1: xl + 6, y1: floor, x2: xr - 6, y2: floor }, 'bd-ink bd-thin');   // 厚槽底的上表面
    svgEl(parent, 'rect', { x: xl - 8, y: rim - 7, width: W + 16, height: 14, rx: 7 }, 'bd-chemlab-lip');
    shine(parent, 'M ' + (xl + 10) + ' ' + (rim + 22) + ' V ' + (floor - 16), 6);
  }
  if (!opts.defer) front();
  var out = { surface: surface, floor: floor, rim: rim, left: xl, right: xr };
  if (opts.defer) out.front = front;
  return out;
}

// 试管圆底里的颗粒（锌粒）：(cx, cy) 是管底内壁圆弧的圆心（内半径 22）。照图 7-40 堆满圆底：沿圆底一层三粒，上面再排三粒，后排先画
function chemlabGranules(parent, cx, cy, cls) {
  var shape = [[-1, 0.1], [-0.6, -0.8], [0.3, -0.95], [1, -0.3], [0.8, 0.6], [-0.2, 0.95]];
  [[-12, -3, 20], [0, -4, -35], [12, -3, 75], [-8.7, 9.7, 60], [8.7, 9.7, 10], [0, 13, -15]].forEach(function (q) {
    var t = q[2] * Math.PI / 180, r = 6.5;
    svgEl(parent, 'path', { d: labPath(shape.map(function (p) { return [cx + q[0] + r * (p[0] * Math.cos(t) - p[1] * Math.sin(t)), cy + q[1] + r * (p[0] * Math.sin(t) + p[1] * Math.cos(t))]; }), true) }, cls);
  });
}

// 铁夹侧视（照图 2-17、图 7-40）：两块夹爪贴在试管两侧，(cx, cy) 是夹持中心，deg 是试管角度（同 testTube）；
// nut 是带蝶形螺母的一侧（1：+u 一侧，-1：-u 一侧；u 是管身横向，试管竖直时 +u 朝右）
function chemlabClamp(parent, cx, cy, deg, nut) {
  var g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + cx + ' ' + cy + ')' });
  art(g, 'chemlab-clamp', cx, cy);
  art(svgEl(g, 'g', { transform: 'rotate(' + (nut * 90) + ' ' + (cx + nut * 48) + ' ' + cy + ')' }), 'chemlab-wingnut', cx + nut * 48, cy);
}

// 竖排名称（结构上方空着时用）：引线从结构上的点竖直向上到名称下面，名称居中写在 yc 这一行；highlight、hidden 同 callouts
function chemlabTopLabels(parent, items, yc, opts) {
  var hid = opts.hidden || [], hl = opts.highlight || [];
  items.forEach(function (p) {
    var focus = hl.indexOf(p.name) >= 0, blank = hid.indexOf(p.name) >= 0, ax = p.at[0];
    var g = svgEl(parent, 'g', { 'data-part': p.name }, 'bd-callout' + (focus ? ' bd-callout-focus' : ''));
    var d = 'M ' + ax + ' ' + p.at[1] + ' V ' + (yc + 32);
    svgEl(g, 'path', { d: d }, 'bd-callout-halo');
    svgEl(g, 'path', { d: d }, 'bd-callout-line');
    svgEl(g, 'circle', { cx: ax, cy: p.at[1], r: 6 }, 'bd-callout-dot');
    if (blank) { svgEl(g, 'rect', { x: ax - 64, y: yc - 24, width: 128, height: 48, rx: 8 }, 'bd-callout-blank'); return; }
    var tag = focus ? svgEl(g, 'rect', { y: yc - 26, height: 52, rx: 8 }, 'bd-callout-tag') : null;
    var t = svgEl(g, 'text', { x: ax, y: yc + 11, 'text-anchor': 'middle' }, 'bd-label', p.name);
    if (tag) { var w = textWidth(t, 32 * p.name.length) + 24; tag.setAttribute('x', ax - w / 2); tag.setAttribute('width', w); }
  });
}

// 气体制取装置：发生装置和收集装置连成一套，导管按两者的位置自动走线。(x, y) 是发生装置下的桌面：铁架台底座中心或锥形瓶底中心。
// opts = { generator: 'solid-heat'（固体加热：大试管口略向下、夹在铁架台上，管口放一团棉花，酒精灯外焰加热，默认）
//                   | 'solid-liquid-tube'（固液常温：竖直试管夹在铁架台上）| 'solid-liquid-flask'（固液常温：锥形瓶 + 长颈漏斗 + 双孔塞）,
//          collector: 'water'（排水法：集气瓶装满水倒立在水槽里，默认）| 'up'（向上排空气，导管伸到瓶底，瓶口半盖玻璃片）
//                   | 'down'（向下排空气，集气瓶倒放，导管伸到瓶底）| 'limewater'（通入澄清石灰水）,
//          progress（0…1：0 还没开始；排水法时集气瓶里的水随它排出，导管口冒气泡，到 1 水排完、瓶口外冒出气泡；固液反应时液体里有气泡；石灰水过半后变浑浊）,
//          cotton（试管口的棉花，固体加热时默认画，传 false 不画）, solid（固液反应的固体：'marble' 大理石，锥形瓶默认；'zinc' 锌粒，试管默认）,
//          errors（常见错误，数组：'mouthUp' 试管口没有略向下、'tubeDeep' 导管伸入发生装置太长、'noSeal' 长颈漏斗末端没有伸到液面以下、'tubeShort' 排空气法导管没有伸到瓶底）,
//          labels（true 标出全部仪器名称，或名称数组）, highlight, hidden（同 callouts）, bench（桌面线，默认画） }。
// 焦点色只给气泡和集气瓶里的水位；酒精灯里的酒精、发生装置里的液体画普通液面线。
// 铁杆紧挨着铁夹：固体加热时试管在铁杆前面横过，铁夹在离管口 1/3 处夹住试管；竖直试管时铁夹从铁杆伸出一小段。
// 返回 { outlet: 导管出塞子处, tubeEnd: 导管口, mouth: 收集容器口, flame: 加热处（固体加热时，管下壁被外焰包住的地方）, faults: { 错误名: 出错处 [x, y] }, box: [x0, y0, x1, y1] }。
// faults 只列出这套装置上确实存在的错误，页面用它圈出错处。
function gasSetup(parent, x, y, opts) {
  var gen = opts.generator || 'solid-heat', col = opts.collector || 'water', p = Math.max(0, Math.min(1, opts.progress || 0));
  var err = opts.errors || [], g = svgEl(parent, 'g', {}), names = [], tops = [], faults = {}, out = {};
  function has(e) { return err.indexOf(e) >= 0; }
  function name(n, at, top) { (top ? tops : names).push({ name: n, at: at }); }
  var deep = has('tubeDeep'), mouth, angle = 0, vessel = 'tube', T, A, inner = 14, xr = x - 140, tubeTop = chemlabStopper(CHEMLAB_MOUTH.tube).top;

  // —— 发生装置 ——
  if (gen === 'solid-heat') {
    var L = 520, deg = has('mouthUp') ? 84 : 97, ra = deg * Math.PI / 180, c = Math.cos(ra), s = Math.sin(ra), k = 0.9 * L - L / 3;
    // 铁夹在离管口 1/3 处，紧挨铁杆右侧；外焰加热的位置 H 在管身 0.9 处，管轴在灯芯上方 119（管下壁约 95，外焰碰到管底）
    var Cx = xr + 34, Hx = Cx - k * s, Hy = y - 166 - 119, Cy = Hy - k * c;
    mouth = [Cx + L / 3 * s, Cy - L / 3 * c];
    angle = deg;
    var mx = mouth[0], my = mouth[1], rot = { transform: 'rotate(' + deg + ' ' + mx + ' ' + my + ')' };
    function PT(u, v) { return [mx + u * c - v * s, my + u * s + v * c]; }   // 管身坐标：u 横向（朝下为正），v 从管口指向管底
    var stand = ironStand(g, x, y, {});
    var lg = svgEl(g, 'g', {}), lamp = alcoholLamp(lg, Hx, y, { lit: true, fuel: 0.5 });
    lg.removeChild(lg.lastChild);   // 灯上的大火焰换成包住管底的小火焰
    chemlabPlain(lg, 'bd-chemlab-level');
    art(g, 'chemlab-heat-flame', Hx, lamp.wick[1]);
    svgEl(svgEl(g, 'g', rot), 'path', { d: 'M ' + (mx - 23.5) + ' ' + my + ' V ' + (my + L - 22) + ' A 23.5 23.5 0 0 0 ' + (mx + 23.5) + ' ' + (my + L - 22) + ' V ' + my + ' Z' }, 'bd-chemlab-mask');   // 试管挡住后面的火焰上缘和铁杆
    testTube(g, mx, my, { angle: deg, length: L });
    var tr0 = svgEl(g, 'g', rot), rr = 20, v0 = 0.6 * L, arc = [];
    // 高锰酸钾铺在管底一侧（管身坐标 u 朝下）；表面和管轴平行
    for (var i = 0; i <= 8; i++) { var t = Math.acos(9 / rr) * i / 8; arc.push([mx + rr * Math.cos(t), my + L - 22 + rr * Math.sin(t)]); }
    svgEl(tr0, 'path', { d: labPath([[mx + rr, my + v0]].concat(arc, [[mx + 9, my + v0 + 14]]), true) }, 'bd-chemlab-kmno4');
    chemlabClamp(g, Cx, Cy, deg, -1);   // 蝶形螺母在上面那块夹爪上
    name('试管', PT(-24, 0.6 * L), true);   // 管身上壁
    name('酒精灯', [Hx - 60, y - 70]);
    name('铁架台', [stand.rodTop[0], y - 560]);
    if (opts.cotton !== false) {   // 棉花：一团圆云塞满管腔，外缘是连续的小圆弧，里面几道卷线
      var cv = 60, cot = '', n = 12;
      for (i = 0; i <= n; i++) {
        var q = [mx + 17.5 * Math.cos(2 * Math.PI * i / n), my + cv + 17.5 * Math.sin(2 * Math.PI * i / n)];
        cot += i ? ' A 5 5 0 0 1 ' + chemlabPt(q) : 'M ' + chemlabPt(q);
      }
      svgEl(tr0, 'path', { d: cot + ' Z' }, 'bd-chemlab-cotton');
      svgEl(tr0, 'path', { d: 'M ' + (mx - 9) + ' ' + (my + cv - 5) + ' q 5 -7 11 -2 M ' + (mx - 3) + ' ' + (my + cv + 8) + ' q 6 -6 11 1 M ' + (mx - 11) + ' ' + (my + cv + 6) + ' q 1 5 6 4' }, 'bd-chemlab-curl');
      name('棉花', PT(0, cv), true);
    }
    out.flame = PT(24, 0.9 * L);
    if (has('mouthUp')) faults.mouthUp = mouth;
    inner = deep ? 150 : 14;
    T = PT(0, -tubeTop);
    A = PT(0, -tubeTop - 70);   // 导管出塞子后顺着管轴伸出一段再拐弯
  } else if (gen === 'solid-liquid-tube') {
    var xt = xr + 72, Cy2 = y - 256, st2 = ironStand(g, x, y, {});
    mouth = [xt, y - 346];
    rod(g, xr + 18, Cy2, xt - 48, Cy2, 10, 'bd-iron');   // 双顶丝到夹爪的一小段横臂
    art(g, 'chemlab-boss', xr, Cy2);
    art(svgEl(g, 'g', { transform: 'rotate(-90 ' + (xr - 18) + ' ' + Cy2 + ')' }), 'chemlab-wingnut', xr - 18, Cy2);
    var tg = svgEl(g, 'g', {}), tt = testTube(tg, xt, mouth[1], { length: 300, fill: 0.28 });
    chemlabPlain(tg, 'bd-chemlab-level');
    chemlabGranules(g, xt, y - 68, opts.solid === 'marble' ? 'bd-chemlab-marble' : 'bd-chemlab-zinc');
    if (p > 0) chemlabBubbles(g, xt, y - 90, tt.surface + 10);
    chemlabClamp(g, xt, Cy2, 0, 1);
    name('试管', [xt - 22, y - 160]);
    name('铁架台', [st2.rodTop[0], y - 560]);
    inner = deep ? 160 : 14;
    T = [xt, mouth[1] - tubeTop];
  } else {
    var fg = svgEl(g, 'g', {}), fl = flask(fg, x, y, { volume: 120 }), sh = fl.surface;
    chemlabPlain(fg, 'bd-chemlab-level');
    mouth = fl.mouth;
    vessel = 'flask';
    chemlabLumps(g, x - 96, x + 96, y - 2, opts.solid === 'zinc' ? 'bd-chemlab-zinc' : 'bd-chemlab-marble');
    if (p > 0) { chemlabBubbles(g, x + 40, y - 28, sh + 10); chemlabBubbles(g, x - 52, y - 30, sh + 10); }
    var S = chemlabStopper(CHEMLAB_MOUTH.flask), fx = x - Math.max(10, 34 * 0.45), fTop = mouth[1] - S.top - 150, fEnd = has('noSeal') ? sh - 70 : y - 26;
    // 长颈漏斗：长管穿过左孔，末端伸到液面以下形成液封
    var fun = art(g, 'chemlab-funnel', fx, fTop);
    chemlabTube(g, [[fx, fTop - 2], [fx, fEnd]], null, 'start');
    fun.front();
    if (has('noSeal')) faults.noSeal = [fx, fEnd];
    name('长颈漏斗', [fx + 26, fTop - 40]);
    name('锥形瓶', [x - 80, y - 90]);
    inner = deep ? 180 : 14;
    T = [x + Math.max(10, 34 * 0.45), mouth[1] - S.top];
  }

  // —— 收集装置，和导管的走线 ——
  var heat = gen === 'solid-heat', yTop = heat ? null : T[1] - 40, path, front = null, cm, Xc, labelAt = null;
  if (col === 'water') {
    // 固体加热：导管从管口斜着一直伸进水槽，到槽底附近拐上来伸进瓶口（照图 2-17）；水槽矮一些（高 140），斜管在槽外留出一段放胶皮管
    var Xt = heat ? mouth[0] + 450 : x + 440, Xb = Xt + 70, Xin = Xt - 150, yb = y - 354;
    var tr = trough(g, Xt, y, { defer: true, height: heat ? 140 : 200 });
    var inn = chemlabBottleInner(Xb, yb, true), fill = 1 - p;
    svgEl(g, 'path', { d: labPath(inn, true) }, 'bd-chemlab-mask');   // 瓶里是气体的地方盖住槽里的水
    var bg = svgEl(g, 'g', {});
    gasBottle(bg, Xb, yb, { inverted: true, fill: fill, liquidCls: 'bd-chemlab-water' });
    if (fill >= 0.999) chemlabPlain(bg, null);   // 瓶里装满水：没有水位
    cm = [Xb, yb + 290];
    var Xe = Xb - 22, yE = cm[1] - 40;
    if (heat) {
      var D = [Xe - 60, y - 30], ld = Math.hypot(D[0] - A[0], D[1] - A[1]), f2 = ((tr.rim - A[1]) / (D[1] - A[1]) + 104 / ld) / 2;
      path = [A, D, [Xe, y - 30], [Xe, yE]];
      labelAt = [A[0] + (D[0] - A[0]) * f2, A[1] + (D[1] - A[1]) * f2];   // 胶皮管（离拐角 68，长 72）和槽沿之间那段斜管的中点
    } else path = [[T[0], yTop], [Xin, yTop], [Xin, y - 28], [Xe, y - 28], [Xe, yE]];
    front = tr.front;
    name('水槽', [Xt + 160, y - 60]);
    name('集气瓶', [Xb + 60, yb + 90]);
    var level = fill > 0 ? labLevel(inn, labArea(inn) * fill) : yb;
    if (p > 0 && p < 1) chemlabBubbles(g, Xe, yE - 14, level + 12);
    if (p >= 1) chemlabBubbles(g, Xb + 84, cm[1] - 12, tr.surface + 10);   // 水排完，气泡从瓶口外冒出：已集满
  } else if (col === 'limewater') {
    Xc = heat ? mouth[0] + 300 : x + 380;
    var lg2 = svgEl(g, 'g', {}), lw = testTube(lg2, Xc, y - 302, { fill: 0.45, liquidCls: p > 0.5 ? 'bd-chemlab-milky' : 'bd-chemlab-water' });
    chemlabPlain(lg2, 'bd-chemlab-level');
    cm = [Xc, y - 302];
    yTop = Math.min(heat ? A[1] - 60 : yTop, cm[1] - 60);
    path = (heat ? [A, [A[0], yTop]] : [[T[0], yTop]]).concat([[Xc - 4, yTop], [Xc - 4, y - 46]]);
    name('澄清石灰水', [Xc + 14, y - 80]);
    if (p > 0) chemlabBubbles(g, Xc - 4, y - 60, lw.surface + 10);
  } else if (col === 'down') {
    Xc = heat ? mouth[0] + 300 : x + 380;
    var yH = heat ? A[1] + 4 : yTop, yb2 = yH - 50 - 290;
    gasBottle(g, Xc, yb2, { inverted: true });
    cm = [Xc, yb2 + 290];
    var yE2 = has('tubeShort') ? cm[1] - 24 : yb2 + 26;
    path = (heat ? [A] : [[T[0], yH]]).concat([[Xc - 22, yH], [Xc - 22, yE2]]);
    if (has('tubeShort')) faults.tubeShort = [Xc - 22, yE2];
    name('集气瓶', [Xc + 60, yb2 + 120]);
  } else {
    Xc = heat ? mouth[0] + 300 : x + 380;
    gasBottle(g, Xc, y, {});
    cm = [Xc, y - 290];
    svgEl(g, 'rect', { x: Xc - 8, y: cm[1] - 10, width: 112, height: 10 }, 'bd-glass-fill');   // 玻璃片半盖瓶口
    svgEl(g, 'rect', { x: Xc - 8, y: cm[1] - 10, width: 112, height: 10 }, 'bd-glass');
    yTop = Math.min(heat ? A[1] - 60 : yTop, cm[1] - 60);
    var yE3 = has('tubeShort') ? cm[1] + 30 : y - 26;
    // 固体加热时导管出塞子后顺管轴伸出一段，竖直拐上去再横着走到瓶口上方，不先下后上
    path = (heat ? [A, [A[0], yTop]] : [[T[0], yTop]]).concat([[Xc - 22, yTop], [Xc - 22, yE3]]);
    if (has('tubeShort')) faults.tubeShort = [Xc - 22, yE3];
    name('集气瓶', [Xc + 60, y - 120]);
  }
  // 胶皮管接在导管出塞子后的一段直段上（靠近拐角时由 chemlabHoseAt 挪进直段）；固体加热排水法时接在斜管靠管口一头，在槽沿外面
  var full = [T].concat(path), seg = heat && (col === 'up' || col === 'limewater') ? 2 : 1, hoseAt = chemlabMid(full, seg, heat && col === 'water' ? 0.01 : 0.5);
  var st = stopperTube(g, mouth[0], mouth[1], { vessel: vessel, angle: angle, holes: vessel === 'flask' ? 2 : 1, path: path, inner: inner, hose: hoseAt });
  if (front) front();
  if (deep) faults.tubeDeep = st.inner;
  // 导管的名称：固体加热排水法标在槽外那段斜管上、从上方竖直引出；其余标在伸向收集装置的竖直一段上，引线不压着导管走
  if (labelAt) name('导管', labelAt, true);
  else name('导管', col === 'down' ? [full[2][0], full[2][1] - 40] : heat ? chemlabAt([full[2], full[3]], 0.5).p : [full[2][0], full[2][1] + 40]);
  if (opts.bench !== false) {
    var bb = g.getBBox();
    svgEl(g, 'line', { x1: bb.x - 30, y1: y, x2: bb.x + bb.width + 30, y2: y }, 'bd-chemlab-bench');
  }
  var b = g.getBBox(), box = [b.x, b.y, b.x + b.width, b.y + b.height];
  if (opts.labels) {
    var want = opts.labels === true ? null : opts.labels, lo = { highlight: opts.highlight, hidden: opts.hidden };
    function pick(it) { return !want || want.indexOf(it.name) >= 0; }
    callouts(parent, names.filter(pick), box, lo);
    var tl = tops.filter(pick);
    if (tl.length) chemlabTopLabels(parent, tl, Math.min.apply(null, tops.map(function (it) { return it.at[1]; })) - 110, lo);
  }
  out.outlet = T;
  out.tubeEnd = st.end;
  out.mouth = cm;
  out.faults = faults;
  out.box = box;
  return out;
}

// 连接仪器、检查装置气密性（人教版九上图 1-31～1-34 四步）。(x, y) 是试管正下方的桌面。
// opts = { step（0 把玻璃管插入橡胶塞、1 在玻璃管上套胶皮管、2 把橡胶塞塞进试管口、3 检查气密性，默认 3）,
//          hand（第 3 步：'hold' 手紧握试管，管里气体受热膨胀，导管口冒气泡；'release' 松开手，导管里升起一段水柱；省略是还没握）,
//          leak（漏气：握住不冒气泡，松手也没有水柱） }。
// 第 0～2 步只画正在连接的零件，橙色弧形箭头表示稍稍用力转动着插入；教材图里的双手省去，第 2 步保留握住试管的手（不能把试管放在桌上硬塞）。
// 第 3 步的烧杯照图 1-34：高约试管的一半，不画刻度，水面是普通液面线；焦点色只给导管口的气泡和导管里的水柱。
// 返回 { tubeEnd: 导管口, surface: 烧杯水面, column: 导管里水柱顶端的纵坐标, grip: 手握的位置 }，第 3 步才有 tubeEnd、surface、column。
function airtightCheck(parent, x, y, opts) {
  var step = Math.max(0, Math.min(3, Math.round(opts.step == null ? 3 : opts.step))), L = 400, my = y - L - 2, out = {};
  var top = chemlabStopper(CHEMLAB_MOUTH.tube).top, Xb = x + 380, Xe = Xb, yTop = my - top - 46, K = 0.75;   // 烧杯按 K 缩小，导管伸到烧杯正中
  if (step === 0) {   // 玻璃管口对准塞子的孔，转动着插入
    var sy = y - 260;
    stopperTube(parent, x, sy, { lip: false });
    chemlabTube(parent, [[x, sy - top - 30], [x, sy - top - 150], [x + 220, sy - top - 150]]);
    chemlabTwist(parent, x, sy - top - 70, 26);
    out.grip = [x, sy - top - 70];
    return out;
  }
  if (step === 1) {   // 塞子上插好弯管，胶皮管套在另一段导管上，对准弯管口套上去
    var sy1 = y - 260, yt = sy1 - top - 120, x1 = x + 180;
    stopperTube(parent, x, sy1, { lip: false, path: [[x, yt], [x1, yt]] });
    chemlabTube(parent, [[x1 + 56, yt], [x1 + 200, yt], [x1 + 200, yt + 220]]);
    chemlabHose(parent, [x1 + 70, yt], [1, 0]);
    svgEl(parent, 'path', { d: 'M ' + (x1 + 30) + ' ' + (yt - 30) + ' H ' + (x1 + 6) }, 'bd-chemlab-twist');
    svgEl(parent, 'path', { d: 'M ' + (x1 + 10) + ' ' + (yt - 38) + ' L ' + (x1 - 6) + ' ' + (yt - 30) + ' L ' + (x1 + 10) + ' ' + (yt - 22) + ' Z' }, 'bd-chemlab-twist-head');
    out.grip = [x1 + 70, yt];
    return out;
  }
  svgEl(parent, 'line', { x1: x - 220, y1: y, x2: Xb + 120, y2: y }, 'bd-chemlab-bench');
  var lift = step === 2 ? 50 : 0, ty = my - lift, gy = ty + 170, held = step === 2 || opts.hand === 'hold';
  testTube(parent, x, ty, { length: L });
  if (held) { art(parent, 'chemlab-hand', x, gy).front(); out.grip = [x - 60, gy + 50]; }
  var path = [[x, yTop], [Xe, yTop], [Xe, y - 24]];
  if (step === 2) {   // 塞子连着导管悬在试管口上方，转动着塞进去
    var gap = 44;
    stopperTube(parent, x, ty - gap, { lip: false, path: path.map(function (q) { return [q[0], q[1] - lift - gap]; }).slice(0, 2).concat([[Xe, yTop + 150]]), hose: 0.55 });
    chemlabTwist(parent, x, ty - gap + 8, 34);
    return out;
  }
  var bg = svgEl(parent, 'g', { transform: 'translate(' + Xb + ' ' + y + ') scale(' + K + ') translate(' + (-Xb) + ' ' + (-y) + ')' }, 'bd-chemlab-unscaled');
  var bk = beaker(bg, Xb, y, { volume: 190, liquidCls: 'bd-chemlab-water' }), ys = y - (y - bk.surface) * K;
  Array.prototype.forEach.call(bg.querySelectorAll('.bd-scale, .bd-tick'), function (el) { el.parentNode.removeChild(el); });   // 图 1-34 的烧杯不画刻度
  chemlabPlain(bg, 'bd-chemlab-water-line');
  var st = stopperTube(parent, x, my, { path: path, hose: chemlabMid([[x, my - top]].concat(path), 1) });
  var E = st.end, col = ys;
  if (!opts.leak && opts.hand === 'hold') col = E[1];
  if (!opts.leak && opts.hand === 'release') col = ys - 60;
  if (col < E[1]) svgEl(parent, 'line', { x1: Xe, y1: col, x2: Xe, y2: E[1] }, 'bd-chemlab-tube-water');
  if (opts.hand === 'release' && !opts.leak) svgEl(parent, 'line', { x1: Xe - 9, y1: col, x2: Xe + 9, y2: col }, 'bd-main bd-observe');
  if (opts.hand === 'hold' && !opts.leak) chemlabBubbles(parent, Xe + 20, E[1] - 8, ys + 14);   // 气泡从管口冒出，贴着导管右侧往上升
  out.tubeEnd = E;
  out.surface = ys;
  out.column = col;
  return out;
}

// 试管夹夹着试管：(x, y) 是试管底最外点，给试管加热时接 alcoholLamp 返回的 outerFlame（正确）或 flameCore（错误：试管底碰到灯芯）。
// opts = { angle（同 testTube，默认 45：试管口朝右上倾斜约 45°）, length（管长，默认 300）, clampAt（夹的位置离管口的比例，默认 1/3）, fill, liquidCls（同 testTube） }。
// 试管夹从管底套上，夹在离管口约 1/3 处；长柄垂直于试管，伸向管口偏离的另一侧下方，手握长柄、不按短夹片。试管竖直（angle 0）演示错误做法。
// 试管裁在管壁以内画、再补一遍管壁墨线，倾斜时液面线不伸出管壁。
// 返回 { grip: 手握长柄处, clamp: 夹持中心, mouth: 管口, bottom: 管底, surface, over（同 testTube） }。
var chemlabClipN = 0;
function testTubeHolder(parent, x, y, opts) {
  var L = opts.length || 300, deg = opts.angle == null ? 45 : opts.angle, a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  var k = opts.clampAt == null ? 1 / 3 : Math.max(0.15, Math.min(0.85, opts.clampAt)), M = [x + L * s, y - L * c], id = 'bd-chemlab-clip-' + (++chemlabClipN);
  svgEl(svgEl(parent, 'clipPath', { id: id }), 'path', { d: 'M ' + (M[0] - 31) + ' ' + (M[1] - 8) + ' H ' + (M[0] + 31) + ' V ' + (M[1] + 6) + ' H ' + (M[0] + 23) + ' V ' + (M[1] + L - 22) + ' A 23 23 0 0 1 ' + (M[0] - 23) + ' ' + (M[1] + L - 22) + ' V ' + (M[1] + 6) + ' H ' + (M[0] - 31) + ' Z', transform: 'rotate(' + deg + ' ' + M[0] + ' ' + M[1] + ')' });
  var tt = testTube(svgEl(parent, 'g', { 'clip-path': 'url(#' + id + ')' }), M[0], M[1], { angle: deg, length: L, fill: opts.fill, liquidCls: opts.liquidCls });
  svgEl(svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + M[0] + ' ' + M[1] + ')' }), 'path', { d: 'M ' + (M[0] - 22) + ' ' + M[1] + ' V ' + (M[1] + L - 22) + ' A 22 22 0 0 0 ' + (M[0] + 22) + ' ' + (M[1] + L - 22) + ' V ' + M[1] }, 'bd-glass');   // 管壁墨线补全裁掉的外沿
  var C = [M[0] - k * L * s, M[1] + k * L * c], flip = s < -1e-9, A = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + C[0] + ' ' + C[1] + ')' });
  art(A, 'chemlab-holder', C[0], C[1], { flip: flip });
  var gx = (flip ? -1 : 1) * 250, gy = 9;
  return { grip: [C[0] + gx * c - gy * s, C[1] + gx * s + gy * c], clamp: C, mouth: M, bottom: tt.bottom, surface: tt.surface, over: tt.over };
}

// 坩埚钳：(x, y) 是钳尖（两片钳尖端点的中点）。上端两个套手指的环，铆钉下面中段弯出夹坩埚的小弧，下端两片钳尖一起朝右弯 30°。
// opts = { angle（偏离竖直的角度，默认 0；正角度手柄偏向右上）, open（钳口张开）,
//          holding（钳尖夹着的东西：'charcoal' 木炭；'charcoal-red' 在酒精灯上烧红的木炭；'charcoal-burning' 在氧气里燃烧、发出白光的木炭，光晕画在钳子下面） }。
// 返回 { tip: 钳尖 [x, y], grip: 手指环中心, pivot: 铆钉 }。
function crucibleTongs(parent, x, y, opts) {
  var deg = opts.angle || 0, a = deg * Math.PI / 180, ox = x - 22, py = y - 328, hold = opts.holding, burn = hold === 'charcoal-burning';
  var phi = opts.open ? 4 : hold ? 1.3 : 0, g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' });
  if (burn) art(g, 'chemlab-ember', x, y - 6, { scale: 1.8 });
  art(svgEl(g, 'g', { transform: 'rotate(' + phi + ' ' + ox + ' ' + py + ')' }), 'chemlab-tongs-arm', ox, py);
  art(svgEl(g, 'g', { transform: 'rotate(' + (-phi) + ' ' + ox + ' ' + py + ')' }), 'chemlab-tongs-arm-r', ox, py);
  art(g, 'chemlab-tongs-pivot', ox, py);
  if (hold) {   // 木炭横夹在两片钳尖之间，顺着钳尖的方向
    var r = { x: x - 11, y: y - 15, width: 22, height: 18, rx: 4, transform: 'rotate(-30 ' + x + ' ' + (y - 6) + ')' };
    svgEl(g, 'rect', r, burn ? 'bd-chemlab-cotton' : 'bd-chemlab-char');
    if (hold === 'charcoal-red') { r.style = 'fill: var(--flame-edge)'; svgEl(g, 'rect', r, 'bd-chemlab-char'); }
  }
  function R(dx, dy) { return [x + dx * Math.cos(a) - dy * Math.sin(a), y + dx * Math.sin(a) + dy * Math.cos(a)]; }
  return { tip: [x, y], grip: R(-22, -328 - 100), pivot: R(-22, -328) };
}

// 木条：(x, y) 是点燃的一端。opts = { state（'burning' 燃着，默认；'glowing' 带火星；'out' 熄灭，端头烧黑）,
//          angle（木条从这一端伸出的方向偏离竖直向上的角度，默认 60；正角度伸向右上，负角度伸向左上）, length（默认 300） }。
// 照图 2-10：木条宽约长的 1/35。燃着时火焰包住端头，焰底露出一小段烧黑的木条头；带火星时端头一段发红，外面几道短火星线。
// 检验氧气用带火星的木条伸进瓶里，复燃就画成 burning；二氧化碳验满把燃着的木条放在瓶口，熄灭就画成 out。火焰总是竖直向上。
// 返回 { tip: 端头 [x, y], end: 另一端（手拿的地方）, flameTop: 焰尖（燃着时） }。
function splint(parent, x, y, opts) {
  var deg = opts.angle == null ? 60 : opts.angle, L = opts.length || 300, st = opts.state || 'burning', a = deg * Math.PI / 180, w = 8.5;
  if (st === 'glowing') art(parent, 'chemlab-sparks', x, y);   // 火星线画在木条下面，被木条挡住的那几道不露出来
  var g = svgEl(parent, 'g', { transform: 'rotate(' + deg + ' ' + x + ' ' + y + ')' });
  svgEl(g, 'rect', { x: x - w / 2, y: y - L, width: w, height: L, rx: 2 }, 'bd-chemlab-splint');
  svgEl(g, 'rect', { x: x - w / 2, y: y - 18, width: w, height: 18, rx: 2 }, 'bd-chemlab-char');   // 烧黑的端头
  if (st === 'glowing') svgEl(g, 'rect', { x: x - w / 2, y: y - 8, width: w, height: 8, rx: 2 }, 'bd-chemlab-ember');   // 发红的余烬，和木条一样宽
  var out = { tip: [x, y], end: [x + L * Math.sin(a), y - L * Math.cos(a)] };
  if (st === 'burning') {   // 焰底圆弧的圆心在离端头 22 处的木条上
    var B = [x + 22 * Math.sin(a), y - 22 * Math.cos(a)];
    art(parent, 'chemlab-splint-flame', B[0], B[1] + 8);
    out.flameTop = [B[0], B[1] + 8 - 60];
  }
  return out;
}
