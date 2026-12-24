/* 器材 · 电学（静电、电能与家庭电路、电磁感应）：electroscope（验电器）、energyMeter（电能表）、jouleSetup（焦耳定律实验装置）、
 * householdCircuit（家庭电路，结构图）、galvanometer（灵敏电流计）。
 * 依赖 components.js 的 svgEl、tickText、textWidth，art.js 的 art()、knob()、callouts()。约定见 instruments.md。 */

// 指针、液面这类随示数变的部分换值时从上一次的位置过渡过去（约 0.3 秒，先快后慢）。按 key 记住上次显示的值；
// set(v) 把画面摆到 v。系统要求减少动态效果时直接到位。
var EH_SHOWN = {};
function ehSwing(key, to, set, el) {
  var from = EH_SHOWN[key], still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function put(v) { set(v); EH_SHOWN[key] = v; }
  if (from == null || still || Math.abs(from - to) < 1e-3) { put(to); return; }
  put(from);
  var t0 = null;
  requestAnimationFrame(function step(now) {
    if (!el.isConnected) return;
    if (t0 == null) t0 = now;
    var u = Math.min(1, (now - t0) / 300);
    put(from + (to - from) * (1 - Math.pow(1 - u, 3)));
    if (u < 1) requestAnimationFrame(step);
  });
}

// 验电器：正视。蓝色金属框装两面玻璃，金属杆穿过顶边上透明圆顶状的绝缘垫，上端金属球，下端两片金属箔。(x, y) 是框的中心，外形约 276×380（球顶到底座）。
// opts = { charge（电荷量，带正负，−1…1；绝对值 1 时每片箔偏开 60°，超过按 1 画；0 时两片并拢下垂）,
//          signs（true 时在两片箔外侧和球旁写「+」或「−」，表示带哪种电荷）, key（同页几个验电器时区分，箔片过渡用）,
//          labels（true 时按教材标出金属球、金属杆、绝缘垫、金属箔：前两个在左、后两个在右；金属箔两根引线分别指两片箔）, highlight, hidden（名称数组，同 callouts） }。
// 两个验电器 A、B 用棒连接时，页面用 rod() 从一个的 top 画到另一个的 top：橡胶棒 'bd-device-dark'，带绝缘柄的金属棒 'bd-steel'。
// 返回 { ball（金属球中心）, top（球顶，带电体在这里接触）, ground（框侧的接线柱）, angle（每片箔偏开的角度，度） }。
function electroscope(parent, x, y, opts) {
  var q = Math.max(-1, Math.min(1, opts.charge || 0)), deg = 60 * Math.abs(q), hy = y + 6;
  var look = art(parent, 'electroscope', x, y);   // 底座、玻璃、金属杆
  var leaves = [1, -1].map(function () { return svgEl(parent, 'path', { d: 'M -2 0 C -2 14 -7 24 -7 35 A 7 7 0 0 0 7 35 C 7 24 2 14 2 0 Z' }, 'bd-eh-leaf'); });
  ehSwing(opts.key || 'E' + x + ',' + y, Math.max(2, deg), function (d) {
    leaves[0].setAttribute('transform', 'translate(' + x + ',' + hy + ') rotate(' + d + ')');
    leaves[1].setAttribute('transform', 'translate(' + x + ',' + hy + ') rotate(' + (-d) + ')');
  }, leaves[0]);
  look.front();   // 金属框、绝缘垫、金属球、玻璃反光
  var ground = knob(parent, x - 136, y + 58, 10, 'pos');
  if (opts.signs && q) {
    var sg = q > 0 ? '+' : '−', r = deg * Math.PI / 180;
    [-1, 1].forEach(function (s) {
      svgEl(parent, 'text', { x: x + s * (Math.sin(r) * 40 + 26), y: hy + Math.cos(r) * 40 + 12, 'text-anchor': 'middle' }, 'bd-label', sg);
    });
    svgEl(parent, 'text', { x: x + 32, y: y - 204, 'text-anchor': 'middle' }, 'bd-label', sg);
  }
  if (opts.labels) {
    var la = Math.max(2, deg) * Math.PI / 180, lx = Math.sin(la) * 28, ly = hy + Math.cos(la) * 28;   // 两片箔上各取一点，离挂点 28
    callouts(parent, [
      { name: '金属球', at: [x - 6, y - 214], side: 'left' }, { name: '金属杆', at: [x, y - 182], side: 'left' },
      { name: '绝缘垫', at: [x + 10, y - 146], side: 'right' },
      { name: '金属箔', at: [x + 44, hy + 96], fork: [[x - lx, ly], [x + lx, ly]], side: 'right' },   // 分叉点在两片箔右下方的玻璃里，引线从箔下方走过
    ], [x - 138, y - 226, x + 138, y + 150], { highlight: opts.highlight, hidden: opts.hidden, elbow: true });
  }
  return { ball: [x, y - 214], top: [x, y - 226], ground: ground, angle: deg };
}

// 电能表（单相电度表）：正视。黑色胶木壳，表盘窗里写表名，下面 5 格计数器（前 4 格整数，最后 1 格红框是十分位）、kW·h、
// 转盘窗（露出铝盘边缘，两侧箭头是转动方向）、铭牌两行。下面是接线盒盖，4 根线从盒盖底下引出。(x, y) 是表壳中心，外形约 400×520（挂耳到盒盖）。
// opts = { value（示数，kW·h，按一位小数显示，0…9999.9）, revs（每消耗 1 kW·h 转盘转的圈数，默认 600）, current（铭牌电流，默认 '10(20)'）,
//          turns（转盘转过的圈数：转盘上的标记随它从左向右移过转盘窗，转到背面时看不见；页面按用电功率和时间增加它，不写时标记停在正中） }。
// 返回 { terminals: { liveIn, liveOut, neutralIn, neutralOut }（盒盖底下 4 根线的出口，从左到右：火线进、火线出、零线进、零线出）, disk（转盘窗中心） }。
function energyMeter(parent, x, y, opts) {
  var v = Math.round(Math.max(0, opts.value || 0) * 10) % 100000, digits = String(100000 + v).slice(1);
  var look = art(parent, 'energy-meter', x, y);   // 表壳、挂耳、表盘窗、转盘窗和箭头、接线盒盖
  svgEl(parent, 'text', { x: x, y: y - 108, 'text-anchor': 'middle' }, 'bd-label', '单相电度表');
  for (var i = 0; i < 5; i++) {
    var cx = x - 92 + i * 46;
    svgEl(parent, 'rect', { x: cx - 21, y: y - 86, width: 42, height: 56, rx: 3 }, i === 4 ? 'bd-eh-drum bd-eh-drum-tenth' : 'bd-eh-drum');
    svgEl(parent, 'text', { x: cx, y: y - 42, 'text-anchor': 'middle' }, 'bd-eh-digit', digits[i]);
  }
  svgEl(parent, 'circle', { cx: x + 69, cy: y - 34, r: 4 }, 'bd-eh-point');   // 小数点
  svgEl(parent, 'text', { x: x, y: y + 4, 'text-anchor': 'middle' }, 'bd-label bd-tick', 'kW·h');
  var ph = 2 * Math.PI * (opts.turns || 0);
  if (Math.cos(ph) > 0) svgEl(parent, 'rect', { x: x + 76 * Math.sin(ph) - 6, y: y + 20, width: 12, height: 18, rx: 2 }, 'bd-eh-mark');   // 铝盘上的标记，只在正面看得见
  svgEl(parent, 'text', { x: x, y: y + 88, 'text-anchor': 'middle' }, 'bd-label bd-tick', '220 V  ' + (opts.current || '10(20)') + ' A  50 Hz');
  svgEl(parent, 'text', { x: x, y: y + 128, 'text-anchor': 'middle' }, 'bd-label bd-tick', (opts.revs || 600) + ' revs/(kW·h)');
  look.front();   // 表盘玻璃的反光
  var by = y + 276;
  return { terminals: { liveIn: [x - 126, by], liveOut: [x - 54, by], neutralIn: [x + 54, by], neutralOut: [x + 126, by] }, disk: [x, y + 29] };
}

// 焦耳定律实验装置：两个透明密闭容器里各有一段电阻丝（盘成圈，挂在盖板的两个接线柱下），各接一个 U 形管，中间一块黄蓝相间的刻度板。
// 两段电阻丝串联：左容器右接线柱有导线接到右容器左接线柱，外侧两个接线柱各引出一根导线接电源。(x, y) 是两容器底边连线的中点，外形约 880×650。
// opts = { r（两容器里的电阻，Ω，默认 [5, 10]）, shunt（true 时在右容器外再并联一个 5 Ω 电阻，挂在右容器两个接线柱上方，通过右容器电阻丝的电流变小）,
//          t（通电时间，0…1，默认 0） }。
// 连容器一臂的液面下降、开口一臂的液面上升，高度差与电阻丝放出的热量 I²Rt 成正比：电流取 1（并联时右容器按两支路电阻分流），
// 每单位 I²Rt 的高度差是 30（10 Ω、电流 1、t = 1 时是 300）；较大的一管超过 330 时两管按同一比例缩小，两管高度差之比始终等于产热之比。液面线用焦点色。
// 返回 { terminals: { a（左引线端）, b（右引线端） }, rise: [左, 右]（两 U 形管的液面高度差）, heat: [左, 右]（I²Rt，单位 Ω·t，比较用） }。
function jouleSetup(parent, x, y, opts) {
  var r = opts.r || [5, 10], t = Math.max(0, Math.min(1, opts.t || 0)), R2 = r[1], Rs = 5;
  var I = [1, opts.shunt ? Rs / (R2 + Rs) : 1], heat = [I[0] * I[0] * r[0] * t, I[1] * I[1] * R2 * t];
  var unit = Math.min(30, 330 / Math.max(1e-9, heat[0], heat[1]));   // 两管同一比例：较大的一管超过 330 时一起缩小
  var rise = heat.map(function (q) { return unit * q; });
  function P(u, v) { return [x + u, y + v]; }
  var tl = P(-282, -236), tr = P(-208, -236), ul = P(208, -236), ur = P(282, -236), a = P(-390, -330), b = P(390, -330);
  // 导线在最后面：串联的一根从刻度板下方穿过两 U 形管后面，外侧两根引出
  svgEl(parent, 'path', { d: 'M ' + tr.join(' ') + ' Q ' + x + ' ' + (y - 270) + ' ' + ul.join(' ') }, 'bd-wire');
  svgEl(parent, 'path', { d: 'M ' + tl.join(' ') + ' Q ' + (x - 360) + ' ' + (y - 236) + ' ' + a.join(' ') }, 'bd-wire');
  svgEl(parent, 'path', { d: 'M ' + ur.join(' ') + ' Q ' + (x + 360) + ' ' + (y - 236) + ' ' + b.join(' ') }, 'bd-wire');
  art(parent, 'joule-board', x, y);
  [-1, 1].forEach(function (s, i) {
    art(parent, 'joule-tube', x, y, { flip: s > 0 });   // U 形管玻璃
    var lc = -275 + rise[i] / 2, lo = -275 - rise[i] / 2;   // 连容器一臂、开口一臂的液面
    svgEl(parent, 'path', { d: 'M ' + P(s * 100, lc).join(' ') + ' V ' + (y - 46.5) + ' A 34.5 34.5 0 0 ' + (s < 0 ? 0 : 1) + ' ' + P(s * 31, -46.5).join(' ') + ' V ' + (y + lo) }, 'bd-eh-water');
    [[100, lc], [31, lo]].forEach(function (q) {
      svgEl(parent, 'line', { x1: x + s * q[0] - 7, y1: y + q[1], x2: x + s * q[0] + 7, y2: y + q[1] }, 'bd-main bd-observe');
    });
    var box = art(parent, 'joule-box', x + s * 245, y);   // 容器玻璃、接线柱铜杆
    ehCoil(parent, x + s * 245, y - 150, 48, 1);
    box.front();   // 容器轮廓、盖板、玻璃反光
    svgEl(parent, 'text', { x: x + s * 245, y: y - 36, 'text-anchor': 'middle' }, 'bd-label', tickText(r[i]) + ' Ω');
  });
  [tl, tr, ul, ur].forEach(function (p) { knob(parent, p[0], p[1], 10, 'pos'); });
  if (opts.shunt) {   // 容器外并联的电阻：电阻丝圈在上，两个接线柱在下，各用导线接到右容器的接线柱
    var sl = P(205, -372), sr = P(275, -372);
    svgEl(parent, 'path', { d: 'M ' + sl.join(' ') + ' Q ' + (x + 192) + ' ' + (y - 300) + ' ' + ul.join(' ') }, 'bd-wire');
    svgEl(parent, 'path', { d: 'M ' + sr.join(' ') + ' Q ' + (x + 290) + ' ' + (y - 300) + ' ' + ur.join(' ') }, 'bd-wire');
    [sl, sr].forEach(function (p) { svgEl(parent, 'rect', { x: p[0] - 5, y: p[1] - 38, width: 10, height: 36 }, 'bd-eh-post'); });
    ehCoil(parent, x + 240, y - 436, 44, -1);
    svgEl(parent, 'text', { x: x + 240, y: y - 425, 'text-anchor': 'middle' }, 'bd-label', '5 Ω');
    [sl, sr, ul, ur].forEach(function (p) { knob(parent, p[0], p[1], 10, 'pos'); });
  }
  return { terminals: { a: a, b: b }, rise: rise, heat: heat };
}

// 盘成圈的电阻丝：圆心 (cx, cy)、半径 r，两端在 ±37 处接接线柱的铜杆；dir 为 1 时缺口朝上（挂在杆下），−1 时缺口朝下（立在杆上）。
// 铜色粗线上压一圈等距的墨线短画，表示一匝匝绕着的电阻丝。
function ehCoil(g, cx, cy, r, dir) {
  var h = Math.sqrt(r * r - 37 * 37), y0 = cy - dir * h;
  var dd = 'M ' + (cx - 37) + ' ' + y0 + ' A ' + r + ' ' + r + ' 0 1 ' + (dir > 0 ? 0 : 1) + ' ' + (cx + 37) + ' ' + y0;
  svgEl(g, 'path', { d: dd }, 'bd-eh-coil');
  svgEl(g, 'path', { d: dd }, 'bd-eh-coil-turns');
}

// 家庭电路：照教材「家庭电路示意图」。两根进户线从左上方进来接电能表；两根线从电能表底下引出，从上端接进总开关（闸刀开关），从下端引出，
// 火线（红）再串过保险盒，之后两根线竖直上去，火线在上、零线（黑）在下横穿全图；
// 下面并联三条支路：插座（左零右火）、电灯（开关接在火线和电灯之间）、三孔插座（左零右火上接地，地线引到接地符号）。
// 竖线越过零线处画一个小跨线弯，表示不相连；分支处画连接点。(x, y) 是图的中心，scale 1 时约 1330×650（不含名称）。
// opts = { closed（电灯开关闭合，默认 true；闭合且接好线时电灯发光）,
//          wired（false 时只画火线、零线和各个用电器，支路导线留给学生连，按返回的 ports 画；默认 true）,
//          ground（false 时不画三孔插座的地线和接地符号，默认 true）, scale, highlight, hidden,
//          labels（true 时按教材标进户线、电能表、总开关、保险盒在左，火线、零线、接地线在右；也可以给其中几个的名称数组） }。
// 结构：进户线、电能表、总开关、保险盒、火线、零线、插座、开关、电灯、三孔插座、接地线（电灯、开关、插座、三孔插座教材不标名，只能点选、高亮）。
// 返回 { parts, box, live（火线的纵坐标）, neutral（零线的纵坐标）, span（火线、零线右段的 [起点 x, 终点 x]）, lit（电灯是否发光）,
//        ports: { 插座: { N, L }, 三孔插座: { N, L, E }, 开关: { a（上，接火线）, b（下，接电灯） }, 电灯: { a（接零线）, b（接开关） } } }，都是画布坐标。
function householdCircuit(parent, x, y, opts) {
  var s = opts.scale || 1, wired = opts.wired !== false, closed = opts.closed !== false, lit = wired && closed, YL = -250, YN = -190;
  var root = svgEl(parent, 'g', {}, 'bd-eh-house');
  var g = svgEl(root, 'g', { transform: 'translate(' + x + ',' + y + ') scale(' + s + ')' });
  function P(q) { return [x + q[0] * s, y + q[1] * s]; }
  function part(n) { return svgEl(g, 'g', { 'data-part': n }); }
  function line(gg, d, live) { return svgEl(gg, 'path', { d: d }, live ? 'bd-eh-live' : 'bd-eh-neutral'); }
  // 从火线引下的竖线：越过零线时画跨线弯
  function drop(xx, y1) { line(g, 'M ' + xx + ' ' + YL + ' V ' + (YN - 9) + ' A 9 9 0 0 1 ' + xx + ' ' + (YN + 9) + ' V ' + y1, true); }
  var inl = part('进户线');
  line(inl, 'M -620 -300 V ' + YL + ' H -570', true);
  line(inl, 'M -650 -300 V ' + YN + ' H -570', false);
  line(part('火线'), 'M -240 ' + YL + ' H 660', true);
  line(part('零线'), 'M -280 ' + YN + ' H 660', false);
  var dots = [];
  if (wired) {
    line(g, 'M -110 ' + YN + ' V 150', false); drop(-70, 150);                         // 插座
    line(g, 'M 160 ' + YN + ' V 10', false); drop(320, -100);                         // 电灯接零线，开关接火线
    line(g, 'M 320 -20 V 0 H 200 V 10', true);                                         // 开关到电灯
    line(g, 'M 480 ' + YN + ' V 150', false); drop(520, 150);                         // 三孔插座
    dots = [[-110, YN, 0], [-70, YL, 1], [160, YN, 0], [320, YL, 1], [480, YN, 0], [520, YL, 1]];
  }
  // 电能表 → 总开关（闸刀开关，上进下出：火线左列、零线右列）→ 火线上的保险盒（竖放，上端螺钉进、下端螺钉出）→ 两根立管接到火线、零线。
  // 先画开关和保险盒的瓷底，再画导线（盖在瓷底上接到螺钉），再画电能表（盖住出线的起头），最后盖上螺钉。
  var main = art(part('总开关'), 'house-main', -370, 40), fuse = art(part('保险盒'), 'house-fuse', -400, 214);
  line(g, 'M -525 -140 V -95 H -400 V -48', true); line(g, 'M -495 -140 V -115 H -340 V -48', false);   // 电能表到总开关上端
  line(g, 'M -400 128 V 186', true); line(g, 'M -400 242 V 290 H -240 V ' + (YN + 9) + ' A 9 9 0 0 0 -240 ' + (YN - 9) + ' V ' + YL, true);
  line(g, 'M -340 128 V 160 H -280 V ' + YN, false);
  art(part('电能表'), 'house-meter', -510, -210);
  main.front(); fuse.front();
  var so = part('插座');
  art(so, 'house-plate', -90, 200); art(so, 'house-socket2', -90, 200);
  var sw = part('开关');
  art(sw, 'house-switch', 320, -60);
  svgEl(sw, 'rect', { x: 300, y: closed ? -84 : -60, width: 40, height: 24, rx: 3 }, 'bd-eh-rocker');   // 按下去的半边：闭合时上半边，断开时下半边
  var lp = part('电灯');
  if (lit) svgEl(lp, 'circle', { cx: 180, cy: 168, r: 110, style: 'fill: url(#bd-g-glow)' });   // 光晕
  var lamp = art(lp, 'house-lamp', 180, 100);   // 吊线盒、灯头、灯泡玻璃
  if (lit) svgEl(lp, 'path', { d: 'M 168 124 C 168 134 138 144 138 168 A 42 42 0 1 0 222 168 C 222 144 192 134 192 124 Z', style: 'fill: var(--flame-inner)' });
  svgEl(lp, 'path', { d: 'M 166 166 L 171 159 L 176 173 L 181 159 L 186 173 L 191 159 L 194 166' }, lit ? 'bd-main bd-focus bd-observe' : 'bd-ink bd-thin');   // 灯丝
  lamp.front();   // 玻璃轮廓、支架、灯头、反光
  var s3 = part('三孔插座');
  art(s3, 'house-plate', 500, 200); art(s3, 'house-socket3', 500, 200);
  if (opts.ground !== false) {
    var ea = part('接地线');
    svgEl(ea, 'path', { d: 'M 550 175 H 610 V 280' }, 'bd-eh-earth');
    svgEl(ea, 'path', { d: 'M 588 280 H 632 M 596 291 H 624 M 604 302 H 616' }, 'bd-ink');
  }
  dots.forEach(function (d) { svgEl(g, 'circle', { cx: d[0], cy: d[1], r: 7 }, d[2] ? 'bd-eh-dot-live' : 'bd-dot-wire'); });
  var A = { 进户线: [-650, -280], 电能表: [-550, -150], 总开关: [-384, 50], 保险盒: [-408, 214], 火线: [660, YL], 零线: [660, YN], 接地线: [610, 240],
    插座: [-90, 200], 开关: [320, -60], 电灯: [180, 168], 三孔插座: [500, 200] }, anchors = {};
  for (var k in A) anchors[k] = P(A[k]);
  var out = ehFinish(root, anchors, opts, [P([-670, -340])[0], P([-670, -340])[1], P([660, 310])[0], P([660, 310])[1]],
    { 进户线: 'left', 电能表: 'left', 总开关: 'left', 保险盒: 'left', 火线: 'right', 零线: 'right', 接地线: 'right' });
  out.live = P([0, YL])[1]; out.neutral = P([0, YN])[1]; out.span = [P([-240, 0])[0], P([660, 0])[0]]; out.lit = lit;
  out.ports = { 插座: { N: P([-110, 150]), L: P([-70, 150]) }, 三孔插座: { N: P([480, 150]), L: P([520, 150]), E: P([550, 175]) },
    开关: { a: P([320, -100]), b: P([320, -20]) }, 电灯: { a: P([160, 10]), b: P([200, 10]) } };
  return out;
}

// 结构图收尾：每个 data-part 组登记成结构（点名称和点结构一样，高亮时一起变），labels 写了就用 callouts 画名称。
// sides 是能标名的结构和它们放的一侧；labels 为数组时只标其中这几个。返回 { parts: { 名称: { anchor } }, box }，组本身挂在不可枚举的 el、label 上。
function ehFinish(root, anchors, opts, box, sides) {
  var parts = {}, hl = opts.highlight || [];
  [].forEach.call(root.querySelectorAll('[data-part]'), function (gg) {
    var n = gg.getAttribute('data-part');
    gg.classList.add('bd-bio-part');
    if (hl.indexOf(n) >= 0) gg.classList.add('bd-bio-focus');
    if (!parts[n]) { parts[n] = { anchor: anchors[n] }; Object.defineProperty(parts[n], 'el', { value: gg }); }
  });
  if (opts.labels) {
    var only = Array.isArray(opts.labels) ? opts.labels : Object.keys(sides);
    var items = Object.keys(sides).filter(function (n) { return parts[n] && only.indexOf(n) >= 0; }).map(function (n) { return { name: n, at: anchors[n], side: sides[n] }; });
    var groups = callouts(root, items, box, { highlight: hl, hidden: opts.hidden, elbow: true });
    Object.keys(groups).forEach(function (n) {
      groups[n].classList.add('bd-bio-part');
      if (hl.indexOf(n) >= 0) groups[n].classList.add('bd-bio-focus');
      Object.defineProperty(parts[n], 'label', { value: groups[n] });
    });
  }
  return { parts: parts, box: box };
}

// 灵敏电流计：教材电磁感应实验用的表。木框玻璃面，白色表盘零刻度在中央，左右各 10 小格，不写数字，中间写 G；
// 表盘下露出蹄形磁体和线圈，下面金属接线板上两个接线柱「−」「+」（教材两个都是黑色旋钮）。(x, y) 是木框中心，外形约 320×424。
// opts = { value（电流，带正负：从「+」流进为正，指针向右偏）, max（满偏电流，默认 1）, key（同页几只表时区分，指针过渡用） }。
// 超过满偏时指针停在两端外的限位，变警示色。
// 返回 { terminals: { neg, pos }, over }。
function galvanometer(parent, x, y, opts) {
  var max = opts.max || 1, k = (opts.value || 0) / max, over = Math.abs(k) > 1, py = y + 40, R = 176, D = Math.PI / 180;
  var look = art(parent, 'galvanometer', x, y);   // 木框、表盘、磁体和线圈、接线板
  for (var i = -10; i <= 10; i++) {
    var a = i * 3.6 * D, len = i % 5 === 0 ? 22 : 12;
    svgEl(parent, 'line', { x1: x + R * Math.sin(a), y1: py - R * Math.cos(a), x2: x + (R + len) * Math.sin(a), y2: py - (R + len) * Math.cos(a) }, 'bd-scale' + (i % 5 === 0 ? ' bd-scale-major' : ''));
  }
  svgEl(parent, 'text', { x: x, y: y - 100, 'text-anchor': 'middle' }, 'bd-label', 'G');
  var needle = svgEl(parent, 'line', { x1: x, y1: py }, 'bd-main bd-focus ' + (over ? 'bd-alert' : 'bd-observe'));
  ehSwing(opts.key || 'G' + x + ',' + y, over ? (k > 0 ? 39.5 : -39.5) : 36 * k, function (deg) {
    needle.setAttribute('x2', x + (R - 4) * Math.sin(deg * D));
    needle.setAttribute('y2', py - (R - 4) * Math.cos(deg * D));
  }, needle);
  svgEl(parent, 'circle', { cx: x, cy: py, r: 8 }, 'bd-dot-wire');
  look.front();   // 表盘玻璃的反光
  var neg = knob(parent, x - 40, y + 124, 14, 'neg'), pos = knob(parent, x + 40, y + 124, 14, 'neg');
  svgEl(parent, 'text', { x: x - 64, y: y + 135, 'text-anchor': 'end' }, 'bd-label', '−');
  svgEl(parent, 'text', { x: x + 64, y: y + 135 }, 'bd-label', '+');
  return { terminals: { neg: neg, pos: pos }, over: over };
}
