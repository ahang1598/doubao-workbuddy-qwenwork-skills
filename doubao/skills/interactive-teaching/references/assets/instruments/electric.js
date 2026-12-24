/* 器材 · 电学：meter（电流表、电压表），实物 battery（电池）、knifeSwitch（开关）、resistor（定值电阻）、rheostat（滑动变阻器）、bulb（小灯泡），
 * wire（导线），symbol（电路图符号）。
 * 依赖 components.js 的 svgEl、tickText，art.js 的 art()。约定见 instruments.md。 */

// 电表：教材双量程电流表、电压表。(x, y) 是表壳中心。
// opts = { kind: 'A' | 'V', range（接入的量程，A：0.6 或 3；V：3 或 15）, value, size, key（同一页有几只表时区分，指针过渡用） }。
// size: 'small' 画 240×256 的小表：只写接入量程那一排数字，字号不变。实物电路里用小表，单独看表盘读数时用默认大小（300×330）。
// 接线柱在表壳下部，是教材实物的滚花接线柱（同 elecTerminal）：负接线柱银色，两个正接线柱都红；接的是哪个量程由导线接在哪个接线柱上看出，不靠颜色。
// 表盘中央、指针轴上方写 A 或 V，下面一道短横线（教材表示直流）；指针轴在表盘下部灰色梯形窗的顶边，调零螺丝在窗里。
// 表盘两排数字各对应一个量程，都是 30 小格：0.6 A 每格 0.02 A，3 A 每格 0.1 A，3 V 每格 0.1 V，15 V 每格 0.5 V。
// 超过量程指针打到满偏外的限位，反接时向左反偏到限位。
// 返回 { terminals: { neg, small, big }, over, reversed }：「−」、小量程、大量程接线柱颈部的坐标。
function meter(parent, x, y, opts) {
  var ranges = { A: [0.6, 3], V: [3, 15] }[opts.kind], range = opts.range, value = opts.value;
  var sm = opts.size === 'small', R = sm ? 78 : 114, SPAN = 90 * Math.PI / 180, A0 = -Math.PI / 2 - SPAN / 2, py = y + (sm ? -4 : -8);   // 刻度半径、指针轴同 art/meter.svg
  function at(r, k) { var a = A0 + SPAN * k / 30; return [x + r * Math.cos(a), py + r * Math.sin(a)]; }
  var look = art(parent, sm ? 'meter-small' : 'meter', x, y);   // 黑壳、白表盘、镜面弧
  for (var k = 0; k <= 30; k++) {
    var len = (k % 10 === 0 ? 22 : k % 5 === 0 ? 15 : 9) * (sm ? 0.8 : 1), p = at(R, k), q = at(R + len, k);
    svgEl(parent, 'line', { x1: p[0], y1: p[1], x2: q[0], y2: q[1] }, 'bd-scale' + (k % 10 === 0 ? ' bd-scale-major' : ''));
    if (k % 10 === 0 && sm) {
      var m = at(R + 28, k);   // 只写接入量程的数字
      svgEl(parent, 'text', { x: m[0], y: m[1] + 10, 'text-anchor': 'middle' }, 'bd-label bd-tick', tickText(range * k / 30));
    } else if (k % 10 === 0) {
      var o = at(R + 34, k), n = at(R - 30, k);   // 外排大量程，内排小量程
      svgEl(parent, 'text', { x: o[0], y: o[1] + 10, 'text-anchor': 'middle' }, 'bd-label bd-tick', tickText(ranges[1] * k / 30));
      svgEl(parent, 'text', { x: n[0], y: n[1] + 10, 'text-anchor': 'middle' }, 'bd-label bd-tick', tickText(ranges[0] * k / 30));
    }
  }
  var ky = py - (sm ? 26 : 36);   // 量程字母居中写在指针轴上方，带下划线
  svgEl(parent, 'text', { x: x, y: ky, 'text-anchor': 'middle' }, 'bd-label', opts.kind);
  svgEl(parent, 'line', { x1: x - 13, y1: ky + 8, x2: x + 13, y2: ky + 8 }, 'bd-ink bd-thin');
  var over = value > range, reversed = value < 0;
  meterNeedle(parent, opts.key || x + ',' + y, over ? 31.5 : reversed ? -1.5 : 30 * value / range, function (kk) { return at(R + (sm ? 12 : 18), kk); }, x, py,
    'bd-main bd-focus ' + (over || reversed ? 'bd-alert' : 'bd-observe'));
  svgEl(parent, 'circle', { cx: x, cy: py, r: sm ? 7 : 10 }, 'bd-dot-wire');
  look.front();   // 表盘玻璃的反光盖在指针上
  var terminals = {}, labels = ['−', tickText(ranges[0]), tickText(ranges[1])], xs = sm ? [-94, -30, 52] : [-110, -15, 80];
  ['neg', 'small', 'big'].forEach(function (name, i) {
    var tx = x + xs[i], ty = y + (sm ? 88 : 112);
    elecTerminal(parent, [tx, ty], name === 'neg' ? null : 'pos');
    svgEl(parent, 'text', { x: tx + 21, y: ty + 2 }, 'bd-label bd-tick bd-on-dark', labels[i]);
    terminals[name] = [tx, ty];
  });
  return { terminals: terminals, over: over, reversed: reversed };
}

// 指针换示数时从上一次的位置摆过去（约 0.3 秒，先快后慢）；拖动时每次重画都从当前显示位置接着摆，所以跟手。
// 按 key 记住每只表上次显示的格数；系统要求减少动态效果时直接到位。
var METER_SHOWN = {};
function meterNeedle(parent, key, to, tipAt, x, py, cls) {
  var line = svgEl(parent, 'line', { x1: x, y1: py }, cls), from = METER_SHOWN[key];
  function set(k) { var t = tipAt(k); line.setAttribute('x2', t[0]); line.setAttribute('y2', t[1]); METER_SHOWN[key] = k; }
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (from == null || still || Math.abs(from - to) < 0.01) { set(to); return; }
  set(from);
  var t0 = null;
  requestAnimationFrame(function step(now) {
    if (!line.isConnected) return;
    if (t0 == null) t0 = now;
    var u = Math.min(1, (now - t0) / 300), e = 1 - Math.pow(1 - u, 3);
    set(from + (to - from) * e);
    if (u < 1) requestAnimationFrame(step);
  });
}

// —— 以下是实物元件、导线和电路图符号。实物与符号返回同名 terminals，页面切换「实物图 / 电路图」时连线代码不用改。——

// 局部坐标：u 沿元件长度向右，v 向下。竖放时整体逆时针转 90°：u 朝上，v 朝右。文字不随之旋转。
function elecAxis(x, y, vertical) {
  return function (u, v) { return vertical ? [x + v, y - u] : [x + u, y + v]; };
}
// 按局部坐标的两个对角画矩形。
function elecRect(parent, P, u0, v0, u1, v1, rx, cls) {
  var a = P(u0, v0), b = P(u1, v1);
  return svgEl(parent, 'rect', { x: Math.min(a[0], b[0]), y: Math.min(a[1], b[1]), width: Math.abs(a[0] - b[0]), height: Math.abs(a[1] - b[1]), rx: rx }, cls);
}
// 按局部坐标画折线，closed 为真时闭合。
function elecPath(parent, P, pts, cls, closed) {
  var d = pts.map(function (q, i) { var p = P(q[0], q[1]); return (i ? 'L ' : 'M ') + p[0] + ' ' + p[1]; }).join(' ');
  return svgEl(parent, 'path', { d: d + (closed ? ' Z' : '') }, cls);
}
// 导线连接点：实心黑点，半径 8。
function elecDot(parent, p) {
  svgEl(parent, 'circle', { cx: p[0], cy: p[1], r: 8 }, 'bd-dot-wire');
}
// 元件的接线柱：教材的滚花接线柱（art/terminal-post.svg），p 是颈部，导线接在这里。返回 p。
// kind 为 'pos' 画红色，不写画银色。turn 是转角（度）：不写竖立，-90 帽朝左，90 帽朝右。
function elecTerminal(parent, p, kind, turn) {
  var g = turn ? svgEl(parent, 'g', { transform: 'rotate(' + turn + ' ' + p[0] + ' ' + p[1] + ')' }) : parent;
  art(g, kind === 'pos' ? 'post-red' : 'post-silver', p[0], p[1]);
  return p;
}
// 横放坐标里画图的组：竖放时整组逆时针转 90°，与 elecAxis 一致。接线柱和文字画在组外，不随之旋转。
function elecGroup(parent, x, y, vertical) {
  return svgEl(parent, 'g', vertical ? { transform: 'rotate(-90 ' + x + ' ' + y + ')' } : {});
}

// 电池：浅蓝灰电池盒里横卧 1–4 节干电池（每节 1.5 V）串联，正极一律朝 u 正向。(x, y) 是电池盒中心，也是两个接线柱的高度。
// opts = { cells（节数，默认 1，超出 1–4 时取端值）, vertical（竖放，正极朝上） }。
// 按教材：每节电池在靠正极一端印红色 ⊕；接线柱装在盒的两个端面上、朝外横放，正极红色，负极银色，盒上不写「+」「−」。
// 返回 { terminals: { pos, neg } }：接线柱颈部，导线从这里向外引出。
function battery(parent, x, y, opts) {
  var n = Math.max(1, Math.min(4, Math.round(opts.cells || 1))), P = elecAxis(x, y, opts.vertical);
  var L = n * 132 + 4, B = L / 2 + 16, g = elecGroup(parent, x, y, opts.vertical);   // 每节占 132：电池长 130，节间留 2；盒两端各一块 16 宽的端板
  for (var i = 0; i < n; i++) art(g, 'battery-cell', x - L / 2 + 67 + i * 132, y - 16);   // 电池中心比接线柱高 16，半径 34
  svgEl(g, 'rect', { x: x - B, y: y + 10, width: 2 * B, height: 18, rx: 3, style: 'fill: var(--elec-base)' }, 'bd-ink');   // 盒的前沿：低托槽，顶边在电池中心下方约 0.75 倍半径，只遮住电池底部一条
  svgEl(g, 'rect', { x: x - B + 1.5, y: y + 11.5, width: 2 * B - 3, height: 4.5, style: 'fill: var(--elec-base-hi)' });   // 前沿的顶面
  svgEl(g, 'path', { d: 'M ' + (x - B) + ' ' + (y + 16) + ' H ' + (x + B) }, 'bd-ink bd-thin');
  [-1, 1].forEach(function (k) {   // 两端的端板
    svgEl(g, 'rect', { x: k < 0 ? x - B : x + B - 16, y: y - 32, width: 16, height: 60, rx: 4, style: 'fill: var(--elec-base-hi)' }, 'bd-ink');
  });
  elecTerminal(g, [x - B - 10, y], null, -90);
  elecTerminal(g, [x + B + 10, y], 'pos', 90);
  return { terminals: { pos: P(B + 10, 0), neg: P(-B - 10, 0) } };
}

// 单刀开关（闸刀开关）：浅蓝灰底板，左端铰链座、右端刀座，金属刀片绕铰链转动，末端是方套和手柄。(x, y) 是底板中心，也是两个接线柱的高度。
// opts = { closed, vertical（竖放，铰链在下、刀座在上，断开时刀片向左抬起） }。断开时刀片抬起 30°（教材图约 25°–30°）。
// 返回 { terminals: { a（铰链一端）, b（刀座一端） }, handle: 手柄中心 [x, y]，页面在这里放拖动点 }。
function knifeSwitch(parent, x, y, opts) {
  var P = elecAxis(x, y, opts.vertical), pu = -100, pv = -66, LEN = 240, deg = opts.closed ? 0 : 30, th = deg * Math.PI / 180;
  var g = elecGroup(parent, x, y, opts.vertical), bx = x + pu, by = y + pv;
  var look = art(g, 'knife-switch', x, y);   // 底板、刀座后片和夹缝
  var blade = svgEl(g, 'g', { transform: 'rotate(' + (-deg) + ' ' + bx + ' ' + by + ')' });
  svgEl(blade, 'rect', { x: bx - 10, y: by - 13, width: LEN + 10, height: 26, rx: 2, style: 'fill: var(--metal); stroke-width: 2.5px' }, 'bd-ink');   // 刀片：宽扁的金属片，宽 26
  svgEl(blade, 'rect', { x: bx - 8.75, y: by - 11.75, width: LEN + 7.5, height: 7.75, style: 'fill: var(--metal-hi)' });   // 刀片顶面
  svgEl(blade, 'path', { d: 'M ' + (bx - 10) + ' ' + (by - 4) + ' H ' + (bx + LEN) }, 'bd-ink bd-thin');   // 顶面和侧面的分界
  svgEl(blade, 'rect', { x: bx + LEN, y: by - 18, width: 26, height: 36, rx: 3, style: 'fill: var(--elec-base-hi); stroke-width: 2.5px' }, 'bd-ink');   // 方套
  svgEl(blade, 'rect', { x: bx + LEN + 26, y: by - 13, width: 60, height: 26, rx: 13, style: 'fill: url(#bd-g-elec-handle) var(--elec-base)' }, 'bd-ink');   // 手柄
  look.front();   // 铰链座和轴钉盖住刀片根部，刀座前片盖住插进去的刀片
  elecTerminal(g, [x - 146, y]); elecTerminal(g, [x + 146, y]);
  var h = [pu + (LEN + 56) * Math.cos(th), pv - (LEN + 56) * Math.sin(th)];
  return { terminals: { a: P(-146, 0), b: P(146, 0) }, handle: P(h[0], h[1]) };
}

// 定值电阻：按教材实验用的绕线电阻画，白瓷管上密绕电阻线，两端白瓷段，线圈两边铜色卡箍，卡箍向上伸出带孔的接线片，白瓷段下方是斜支脚。(x, y) 是瓷管中心，横放。
// opts = { label（写在线圈中间，如 'R'、'10 Ω'，用衬线字，不写就空着） }。实验常用 5 Ω、10 Ω、15 Ω、20 Ω。
// 返回 { terminals: { a（左）, b（右） } }：两个接线片的孔，在瓷管中心两侧 129、上方 51，导线从这里向上或向外引出。
function resistor(parent, x, y, opts) {
  art(parent, 'resistor', x, y);   // 瓷管、线圈、卡箍、接线片、支脚
  if (opts.label) svgEl(parent, 'text', { x: x, y: y + 11, 'text-anchor': 'middle' }, 'bd-label bd-elec-letter', opts.label);
  return { terminals: { a: [x - 129, y - 51], b: [x + 129, y - 51] } };
}

// 滑动变阻器：瓷管中段绕电阻线，上方金属杆，滑片 P 套在杆上、下端的簧片压在线圈上。(x, y) 是瓷管中心，横放。
// 接线柱按教材图 16.4-2：A、B 是瓷管两端的红接线柱，字母标在下方；C、D 是金属杆两端、支架外侧的滚花螺母，字母标在螺母上方。
// opts = { t（滑片位置，0 在 A 端、1 在 B 端，默认 0.5，超出时停在端点） }。教材实验常用规格「20 Ω 2 A」「50 Ω 1.5 A」。
// 返回 { terminals: { A, B, C, D }, slider: 滑片中心 [x, y]（放拖动点）, range: [滑片最左 x, 最右 x]（线圈两端各往里收半个簧片宽，簧片始终压在线圈上） }。
function rheostat(parent, x, y, opts) {
  var t = Math.max(0, Math.min(1, opts.t == null ? 0.5 : opts.t)), C0 = 170, s = -C0 + 2 * C0 * t, X = x + s;   // 线圈 x = ±184，簧片下端宽 24
  art(parent, 'rheostat', x, y);   // 支架、金属杆、瓷管、线圈
  var terminals = {
    A: elecTerminal(parent, [x - 214, y + 27], 'pos'), B: elecTerminal(parent, [x + 214, y + 27], 'pos'),
    C: elecTerminal(parent, [x - 290, y - 83], null, -90), D: elecTerminal(parent, [x + 290, y - 83], null, 90)
  };
  [['A', -214, 91], ['B', 214, 91], ['C', -311, -112], ['D', 311, -112]].forEach(function (d) {
    svgEl(parent, 'text', { x: x + d[1], y: y + d[2], 'text-anchor': 'middle' }, 'bd-label bd-elec-letter', d[0]);   // 教材图 16.4-2 用衬线正体字母
  });
  svgEl(parent, 'path', { d: 'M ' + (X - 17) + ' ' + (y - 103) + ' L ' + (X - 12) + ' ' + (y + 26) + ' Q ' + (X - 12) + ' ' + (y + 34) + ' ' + X + ' ' + (y + 34) +
    ' Q ' + (X + 12) + ' ' + (y + 34) + ' ' + (X + 12) + ' ' + (y + 26) + ' L ' + (X + 17) + ' ' + (y - 103) + ' Z', style: 'fill: var(--observe-fill); stroke-width: 2.5px' }, 'bd-ink');   // 簧片，压在线圈的白线上
  [-1, 1].forEach(function (k) { svgEl(parent, 'rect', { x: X + k * 29 - 3, y: y - 104, width: 6, height: 32, rx: 3, style: 'stroke-width: 2px' }, 'bd-ink bd-dot-observe'); });   // 卡住金属杆的两只脚
  svgEl(parent, 'path', { d: 'M ' + (X - 34) + ' ' + (y - 134) + ' Q ' + X + ' ' + (y - 126) + ' ' + (X + 34) + ' ' + (y - 134) + ' L ' + (X + 38) + ' ' + (y - 102) + ' H ' + (X - 38) + ' Z' }, 'bd-ink bd-dot-observe');   // 滑片的鞍形外壳
  svgEl(parent, 'text', { x: X, y: y - 146, 'text-anchor': 'middle' }, 'bd-label bd-elec-letter', 'P');
  return { terminals: terminals, slider: [X, y - 118], range: [x - C0, x + C0] };
}

// 小灯泡：装在灯座上，玻璃泡里两根支架托着灯丝。(x, y) 是底板中心，玻璃泡（灯丝）中心在 (x, y − 100)。
// opts = { brightness（0 不亮，1 正常发光；大于 1 表示超过额定电压，返回 over，灯丝变警示色，光晕在 1.25 处封顶） }。
// 教材小灯泡额定电压 2.5 V 或 3.8 V。发光时玻璃泡里泛暖光，外面一圈光晕（径向渐变，不用滤镜），半径随亮度增大。
// 返回 { terminals: { a（左）, b（右） }, over }：底板两端接线柱，与 (x, y) 同高。
function bulb(parent, x, y, opts) {
  var b = Math.max(0, opts.brightness || 0), over = b > 1, fy = y - 100;
  if (b > 0) svgEl(parent, 'circle', { cx: x, cy: fy, r: 16 + 80 * Math.min(b, 1.25), style: 'fill: url(#bd-g-glow)' });   // 光晕
  var look = art(parent, 'bulb', x, y);   // 底板、灯座、玻璃泡
  if (b > 0) svgEl(parent, 'path', { d: 'M ' + (x - 23) + ' ' + (y - 69.8) + ' A 38 38 0 1 1 ' + (x + 23) + ' ' + (y - 69.8) + ' Z', style: 'fill: var(--flame-inner); fill-opacity: ' + Math.min(1, 0.35 + 0.65 * b) });   // 玻璃泡里的暖光，形状同 art/bulb.svg 的玻璃泡
  var d = 'M ' + (x - 13) + ' ' + fy;
  for (var i = 1; i <= 6; i++) d += ' L ' + (x - 13 + i * 26 / 6) + ' ' + (fy + (i === 6 ? 0 : i % 2 ? -5 : 5));
  svgEl(parent, 'path', { d: d }, b === 0 ? 'bd-ink bd-thin' : 'bd-main bd-focus ' + (over ? 'bd-alert' : 'bd-observe'));   // 灯丝
  look.front();   // 玻璃轮廓、芯柱和支架、灯头、玻璃反光：各亮度下都盖在暖光上
  return { terminals: { a: elecTerminal(parent, [x - 95, y]), b: elecTerminal(parent, [x + 95, y]) }, over: over };
}

// 导线：从 (x, y) 起，依次连到 opts.points 的各点。页面给直角拐点，元件之间横平竖直。
// opts = { points: [[x, y], ...], dots: [序号, ...] }。dots 的序号按整条折线数，0 是起点 (x, y)，1 是 points[0]，依此类推，
// 在这些点画实心连接点（并联分支处）。返回 { points: 含起点的整条折线 }。
// opts.flow（可选）：导线上画一串焦点色圆点表示电流。值取电流与电流表量程之比（0…1），点速 = flow × 160 设计像素/秒，所以速度随电流变；
// 0 时点停住（开关断开）；不写不画点。点按折线顺序走，折线要从电源正极一侧画向负极一侧（教材的电流方向）。只给有电流的导线加，电压表支路不加。
// 重画后点接着上次的位置走（按路径记位置，opts.key 可另给）；系统要求减少动态效果时点不动。
function wire(parent, x, y, opts) {
  var pts = [[x, y]].concat(opts.points || []), d = pts.map(function (p, i) { return (i ? 'L ' : 'M ') + p[0] + ' ' + p[1]; }).join(' ');
  svgEl(parent, 'path', { d: d }, 'bd-wire');
  (opts.dots || []).forEach(function (i) { elecDot(parent, pts[i]); });
  if (opts.flow != null) wireFlow(parent, d, opts.key || d, opts.flow);
  return { points: pts };
}

// 电流流动：零长虚线加圆头画成间隔 44 的圆点，逐帧推 stroke-dashoffset。各导线的位置记在 WIRE_FLOW.phase 里，重画不跳。
var WIRE_FLOW = { phase: {}, items: [], raf: null, last: null };
function wireFlow(parent, d, key, flow) {
  var F = WIRE_FLOW, el = svgEl(parent, 'path', { d: d, style: 'stroke-dasharray: 0 44; stroke-width: 12px' }, 'bd-main bd-observe');
  el.style.strokeDashoffset = -(F.phase[key] || 0);
  if (!flow || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) return;
  F.items.push({ el: el, key: key, v: flow * 160 });
  if (F.raf == null) F.raf = requestAnimationFrame(wireFlowStep);
}
function wireFlowStep(now) {
  var F = WIRE_FLOW, dt = F.last == null ? 0 : Math.min(0.1, (now - F.last) / 1000), done = {};
  F.last = now;
  F.items = F.items.filter(function (it) { return it.el.isConnected; });
  F.items.forEach(function (it) {
    if (!done[it.key]) F.phase[it.key] = ((F.phase[it.key] || 0) + it.v * dt) % 44;
    done[it.key] = true;
    it.el.style.strokeDashoffset = -F.phase[it.key];
  });
  if (F.items.length) F.raf = requestAnimationFrame(wireFlowStep); else F.raf = F.last = null;
}

// 电路图符号：按 GB/T 4728 和人教版教材画，线宽与导线相同。(x, y) 是符号中心，引线端点就是 terminals。
// opts = { kind, vertical（竖放，横放的右端朝上）, cells（kind 为 'battery' 时 1–4 节，默认 2）,
//          closed（kind 为 'switch'）, t（kind 为 'rheostat' 的滑片位置 0…1，默认 0.5） }。
// kind 与返回的 terminals（与实物同名，横放时左右顺序也与实物一致）：
//   'cell' 电池、'battery' 电池组：{ pos（长细线一端，右）, neg（短粗线一端，左） }，长 160，电池组每多一节加长 44；
//   'switch' 开关：{ a（左，动片支点一侧）, b（右） }，支点是空心小圆，断开时动片抬起 30°；
//   'resistor' 定值电阻、'bulb' 灯泡、'motor' 电动机：{ a, b }；
//   'rheostat' 滑动变阻器：{ A（左）, B（右）, C, D }，C、D 都是箭头上端的滑片引线端点；
//   'ammeter' 电流表、'voltmeter' 电压表：{ neg（左）, small, big }，small 与 big 都是右端「+」的同一点。
// 返回 { terminals }。
function symbol(parent, x, y, opts) {
  var P = elecAxis(x, y, opts.vertical), k = opts.kind, H = 80, R = 36, t = {};
  function line(pts) { elecPath(parent, P, pts, 'bd-wire'); }
  function ring(letter) {
    line([[-H, 0], [-R, 0]]); line([[R, 0], [H, 0]]);
    var c = P(0, 0);
    svgEl(parent, 'circle', { cx: c[0], cy: c[1], r: R }, 'bd-wire');
    if (letter) svgEl(parent, 'text', { x: c[0], y: c[1] + 12, 'text-anchor': 'middle' }, 'bd-label bd-elec-letter', letter);
  }
  if (k === 'cell' || k === 'battery') {
    var n = k === 'cell' ? 1 : Math.max(1, Math.min(4, Math.round(opts.cells || 2))), E = H + (n - 1) * 22;
    for (var i = 0; i < n; i++) {
      var c = (i - (n - 1) / 2) * 44;
      elecRect(parent, P, c - 14, -20, c - 6, 20, 0, 'bd-dot-wire');   // 短粗线（负极），宽 8
      line([[c + 10, -40], [c + 10, 40]]);                          // 长细线（正极）
      if (i < n - 1) line([[c + 10, 0], [c + 34, 0]]);
    }
    line([[-E, 0], [-(n - 1) * 22 - 10, 0]]); line([[(n - 1) * 22 + 10, 0], [E, 0]]);
    t = { pos: P(E, 0), neg: P(-E, 0) };
  } else if (k === 'switch') {
    var th = opts.closed ? 0 : Math.PI / 6;
    line([[-H, 0], [-36, 0]]); line([[36, 0], [H, 0]]);
    line([[-36 + 7 * Math.cos(th), -7 * Math.sin(th)], [-36 + 76 * Math.cos(th), -76 * Math.sin(th)]]);
    var o = P(-36, 0);
    svgEl(parent, 'circle', { cx: o[0], cy: o[1], r: 7, style: 'fill: var(--surface)' }, 'bd-wire');   // 动片支点：教材画空心小圆，另一端不画点
    t = { a: P(-H, 0), b: P(H, 0) };
  } else if (k === 'resistor' || k === 'rheostat') {
    line([[-H, 0], [-44, 0]]); line([[44, 0], [H, 0]]);
    elecRect(parent, P, -44, -16, 44, 16, 0, 'bd-wire');
    if (k === 'resistor') t = { a: P(-H, 0), b: P(H, 0) };
    else {
      var s = -36 + 72 * Math.max(0, Math.min(1, opts.t == null ? 0.5 : opts.t));
      line([[s, -64], [s, -24]]);
      elecPath(parent, P, [[s, -16], [s - 10, -38], [s + 10, -38]], 'bd-dot-wire', true);   // 箭头
      t = { A: P(-H, 0), B: P(H, 0), C: P(s, -64), D: P(s, -64) };
    }
  } else if (k === 'bulb') {
    ring('');
    var q = R * Math.SQRT1_2;
    line([[-q, -q], [q, q]]); line([[-q, q], [q, -q]]);
    t = { a: P(-H, 0), b: P(H, 0) };
  } else if (k === 'ammeter' || k === 'voltmeter') {
    ring(k === 'ammeter' ? 'A' : 'V');
    t = { neg: P(-H, 0), small: P(H, 0), big: P(H, 0) };
  } else if (k === 'motor') {
    ring('M');
    t = { a: P(-H, 0), b: P(H, 0) };
  }
  return { terminals: t };
}
