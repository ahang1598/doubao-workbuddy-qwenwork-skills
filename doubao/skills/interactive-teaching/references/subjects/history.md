# 历史

复用下列航线和时间轴交互前，按 [图片](../images.md) 核对底图与数据来源。示例中的地图组件可能自动带入境外来源数据，用合规离线底图替换。如地图并非教学必需，可直接用年代尺。

历史页常用的三种写法：地图上的路线随时间推进，按地点一步一步推进，以及只有年代尺。底图、航线和时间轴的函数表见 [地理](geography.md) 的 `worldMap`、`route`、`timeAxis` 三行，`seaCheck` 和航线画法见同一节表下的说明。页面从外壳写起，这里只讲实验区里画什么、怎么接交互。

## 写法

### 地图和时间轴共用一个时间

适合：学生要看出事件在空间上怎样展开、先后顺序如何，例如船队航线随年份推进；上一步 / 下一步一步看一条路线。

```js
// 年、月、日 → 带小数的年份，如 ym(1432, 1, 12)
function ym(y, m, d) { return y + ([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][m - 1] + (d || 1) - 1) / 365; }
var TRIPS = [{ n: '一', from: ym(1405, 7, 11), to: ym(1407, 10, 2) }, /* … */];
// points：[经度, 纬度, 名称, 时间]；只有起止有日期时，途中按航程插值
var VOYAGES = [{ trip: 0, cls: 'cat-1', view: [68, -12, 125, 34], points: [/* … */], hint: '第一次：看船队最远到哪里' }, /* … */];
VOYAGES.forEach(function (v) {
  v.name = '第' + TRIPS[v.trip].n + '次';
  v.from = TRIPS[v.trip].from; v.to = TRIPS[v.trip].to;
});
var WORLD = [38, -12, 125, 34];   // 全部路线时的地图范围
var INIT = { focus: -1, view: WORLD };
var state = { t: Number($('t').value), focus: INIT.focus, view: INIT.view };

var svg = $('figure'), scene = $('scene'), L, TL;
var player = playback($('play'), $('t'), function (t) { state.t = t; draw(); }, 1.5);
var knob = handle(svg, 'observe', function (x) {
  var y = Math.max(+$('t').min, Math.min(+$('t').max, TL.year(x)));
  player.pause(); $('t').value = y; state.t = y; draw();
}, null, { axis: 'x' });

function draw() {
  var t = state.t;
  scene.textContent = '';
  // 地图在上、时间轴在下（占 TLH 设计像素）：按可用区域算出单位长度，再把地图范围写给 fit
  var TLH = 200, pad = 72, a = fit(svg, [0, 0, 1, 1], { pad: pad }).area, v = state.view;
  var unit = Math.min((a.w - 2 * pad) / (v[2] - v[0]), (a.h - 2 * pad - TLH) / (v[3] - v[1]));
  L = fit(svg, [v[0], v[1] - TLH / unit, v[2], v[3]], { pad: pad });
  var map = [Math.floor(L.view[0]), v[1], Math.ceil(L.view[2]), v[3]];
  var M = basemap(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: map, map: 'eurasia', names: false });   // 页面拼入 basemaps/eurasia.js
  var placed = [];   // 几条路线的名称共用，互相避让
  VOYAGES.forEach(function (vg, i) {
    var on = state.focus < 0 || state.focus === i;
    var r = route(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: map, points: vg.points, year: t, cls: vg.cls, dim: !on,
      plan: state.focus === i || t >= vg.from, labels: state.focus === i, placed: placed });
    if (r.started && !r.done && on) svgEl(scene, 'text', { x: r.head[0] + 28, y: r.head[1] - 20 }, 'bd-label', vg.name);
  });
  TL = timeAxis(scene, M.box[0], M.box[3] + TLH - 64, { width: M.box[2] - M.box[0], from: 1405, to: 1435, step: 5, t: t,
    spans: TRIPS.map(function (tr, k) {
      var i = VOYAGES.findIndex(function (vg) { return vg.trip === k; });
      return { name: tr.n, from: tr.from, to: tr.to, cls: i < 0 ? 'cat-5' : VOYAGES[i].cls, dim: i < 0 || (state.focus >= 0 && state.focus !== i) };
    }) });
  knob.at(TL.X(t), TL.y);
  knob.track([TL.X(+$('t').min), TL.y], [TL.X(+$('t').max), TL.y]);
}

// 按步推进：第一步和最后一步是全部路线，中间一步一条路线。每步设定地图范围、焦点路线和年份（画到这条路线结束），其余淡出
var STEPS = [{ hint: '播放或拖时间轴，看航线展开' }].concat(VOYAGES, [{ hint: '七次航行：最远到哪里？' }]);
stepper($('prev'), $('next'), $('hint'), STEPS, function (i) {
  var k = i - 1, vg = VOYAGES[k];
  player.pause();
  state.focus = vg ? k : -1;
  state.view = vg ? vg.view : WORLD;
  state.t = vg ? vg.to : +$('t').max;
  $('t').value = state.t;
  draw();
});
resetButton($('reset'), function () { state.t = Number($('t').value); state.focus = INIT.focus; state.view = INIT.view; draw(); });
```

- 地图、时间轴、滑块和时间轴上的拖动点都读写同一个 `state.t`。拖动点和切步时先 `player.pause()`，否则播放会把年份又推走。
- 时间轴放在底图返回的 `M.box` 下方、与地图同宽，`TL.X(年份)` 和 `TL.year(x)` 互换坐标；不要另算一套横坐标。
- 切到一条路线时改 `state.view` 再重画，`fit` 按新范围重新铺满；其余路线传 `dim: true` 淡出，名称只在焦点路线上标（`labels`），几条路线共用 `placed` 避让。
- 航点只放在海上，写完用 `seaCheck(points)` 核对，返回空数组才算通过。

### 按地点一步一步推进

适合：行军、战役、迁徙这类按先后经过地点的路线，年份不够细，学生要一个地点一个地点看清经过和结果；每步看一个地点。

```js
// 地点表：每个地点只写一次，几段路线共用。tier 决定记号：capital 都城（大圆点）、battle 战场（星）、pass 关隘或渡口（方块）。
var PLACES = {
  咸阳: { at: [108.7, 34.33], tier: 'capital', side: 'left' }, 函谷关: { at: [110.92, 34.63], tier: 'pass', side: 'below' },
  新郑: { at: [113.74, 34.4], tier: 'capital', side: 'below', now: '河南新郑' }, 大梁: { at: [114.31, 34.8], tier: 'capital', side: 'right', now: '河南开封' },
  // …
};
// 每步一段路线：via 是途经的地点（第一个是出发地），kind 为 hard 的一段画虚线（苦战、雪山、强渡）。hint 是这一步的一句话。
var STEPS = [
  { via: ['咸阳', '函谷关', '新郑'], kind: 'advance', year: -230, tag: '灭韩', hint: '看秦军出函谷关，攻下新郑' },
  { via: ['函谷关', '大梁'], kind: 'hard', year: -225, tag: '灭魏', hint: '看虚线：大梁围了三个月' },
  // …
];
var state = { step: 0 };   // 最后一步「统一」时 step = STEPS.length，全部路线同等显示
var VIEW = [106.5, 31.6, 124.5, 42.4];   // 必须画进的范围；实验区更宽时地图向两边多画

// 记号：都城实心圆点加白边，战场五角星，关隘方块；颜色跟着这支队伍，还没攻下的都城用灰色
function marker(g, p, tier, cls) {
  if (tier === 'capital') return svgEl(g, 'circle', { cx: p[0], cy: p[1], r: 13, style: 'stroke: var(--surface); stroke-width: 4px' }, 'bd-dot-' + cls);
  if (tier === 'pass') return svgEl(g, 'rect', { x: p[0] - 11, y: p[1] - 11, width: 22, height: 22, rx: 4, style: 'stroke: var(--surface); stroke-width: 4px' }, 'bd-dot-cat-2');
  var pts = [];
  for (var k = 0; k < 10; k++) { var r = k % 2 ? 8 : 19, a = -Math.PI / 2 + k * Math.PI / 5; pts.push((p[0] + r * Math.cos(a)).toFixed(1) + ',' + (p[1] + r * Math.sin(a)).toFixed(1)); }
  return svgEl(g, 'polygon', { points: pts.join(' '), style: 'stroke: var(--surface); stroke-width: 3px; stroke-linejoin: round' }, 'bd-dot-' + cls);
}
// label(g, p, name, side)：按 side 把名称放在记号左、右或下方。// …

// 一段路线：每两点之间一条略弯的曲线，箭头停在终点记号外；艰难的一段用虚线。返回中点，用来写这一步的名称。
function leg(g, pts, kind, cls) {
  var d = 'M' + pts[0][0].toFixed(1) + ',' + pts[0][1].toFixed(1), mid, end, dir;
  for (var i = 1; i < pts.length; i++) {
    var a = pts[i - 1], b = pts[i], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy) || 1;
    var last = i === pts.length - 1, cut = last ? 26 : 0;   // 终点留出记号和箭头的位置
    var c = [(a[0] + b[0]) / 2 - dy * 0.12, (a[1] + b[1]) / 2 + dx * 0.12];
    var e = [b[0] - (b[0] - c[0]) / Math.hypot(b[0] - c[0], b[1] - c[1]) * cut, b[1] - (b[1] - c[1]) / Math.hypot(b[0] - c[0], b[1] - c[1]) * cut];
    d += ' Q' + c[0].toFixed(1) + ',' + c[1].toFixed(1) + ' ' + e[0].toFixed(1) + ',' + e[1].toFixed(1);
    if (last) { end = e; dir = Math.atan2(e[1] - c[1], e[0] - c[0]); mid = [(a[0] + 2 * c[0] + b[0]) / 4, (a[1] + 2 * c[1] + b[1]) / 4]; }
  }
  svgEl(g, 'path', { d: d }, 'bd-main bd-focus bd-' + cls + (kind === 'hard' ? ' bd-dash' : ''));
  var cs = Math.cos(dir), sn = Math.sin(dir), pt = function (u, v) { return (end[0] + u * cs - v * sn).toFixed(1) + ',' + (end[1] + u * sn + v * cs).toFixed(1); };
  svgEl(g, 'polygon', { points: [pt(6, 0), pt(-24, 14), pt(-24, -14)].join(' ') }, 'bd-dot-' + cls);
  return mid;
}

function draw() {
  var n = STEPS.length, s = Math.min(state.step, n - 1), all = state.step >= n;
  $('r-year').textContent = '前 ' + -STEPS[s].year;
  scene.textContent = '';
  // 地图铺满实验区：VIEW 必须画进，横向或纵向有余时多画一些
  var L = fit(svg, VIEW, { pad: 0 });
  var map = [L.view[0], L.view[1], L.view[2], L.view[3]];
  var a = L.area, key = [a.x + 32, a.y + 32, a.x + 284, a.y + 228];   // 图例的位置，河名避开它
  var M = basemap(scene, L.X(0), L.Y(0), { unit: L.unit, bounds: map, map: 'china-north', names: ['黄河', '长江', '淮河', '渭河'], avoid: [key] });   // 页面要拼入 basemaps/china-north.js
  var routes = svgEl(scene, 'g'), marks = svgEl(scene, 'g'), tags = svgEl(scene, 'g'), reached = {};
  STEPS.forEach(function (st, i) {
    if (i > s) return;
    var on = all || i === s, g = svgEl(routes, 'g', {}, on ? '' : 'bd-dim');
    var mid = leg(g, st.via.map(function (k) { return M.project(PLACES[k].at[0], PLACES[k].at[1]); }), st.kind, 'cat-6');
    if (i === s && !all) svgEl(tags, 'text', { x: mid[0], y: mid[1] - 18, 'text-anchor': 'middle' }, 'bd-label', st.tag);   // 只写当前一步，全部显示时不写，免得挤在一起
    st.via.forEach(function (k) { reached[k] = true; });
  });
  // 都城从首屏起都画出来，还没攻下的是灰色；关隘和战场走到了才画
  var target = all ? null : STEPS[s].via[STEPS[s].via.length - 1];
  Object.keys(PLACES).forEach(function (k) {
    var pl = PLACES[k];
    if (!reached[k] && pl.tier !== 'capital') return;
    var p = M.project(pl.at[0], pl.at[1]), g = svgEl(marks, 'g', {}, reached[k] ? '' : 'bd-dim');
    if (k === target) svgEl(g, 'circle', { cx: p[0], cy: p[1], r: 30 }, 'bd-halo-cat-6');
    marker(g, p, pl.tier, reached[k] ? 'cat-6' : 'guide');
    label(g, p, k, pl.side);
  });
  legend(key);   // 图例：地图左上角一张白底小卡片，记号和线型各一行
}

// 按步推进：一步一段路线，最后一步「统一」全部路线同等显示
stepper($('prev'), $('next'), $('hint'), STEPS.concat([{ hint: '看六国都城全部攻下' }]), function (i) { state.step = i; draw(); });
resetButton($('reset'), function () { state.step = 0; draw(); });
```

- 地点和路线分开写：地点表一处，路线只写地点名。同一个地点在几段路线里位置一致，改坐标只改一处。
- 记号表示地点类型，颜色表示哪一方：几支队伍同时行动（会师、两军对峙）时，每支队伍一个 `cat-*` 颜色，各自一组 `STEPS`；控件行加一组互斥切换「全部 / 某一支」，选中的一支是焦点，其余淡出。
- 地图铺满实验区：`fit(svg, VIEW, { pad: 0 })` 后用 `L.view` 作 `bounds`，不要在白底上留一块小地图。
- 首屏就画出全部目标（都城）并用灰色，学生先看到要去哪里；路线名称只写当前一步，全部显示时不写，免得挤在一起；箭头停在终点记号外，不压住记号。
- 读数只写这一步的年份；步数「N / M」由 `stepper` 写在标题行那一句前面，上一步 / 下一步在两端停用，不循环。

### 只画年代尺

适合：学生要看出朝代、时期的先后和长短，以及事件落在哪个时期，不需要地图。

```js
var DYN = [{ name: '秦', from: -221, to: -207, cls: 'cat-1' }, { name: '西汉', from: -202, to: 8, cls: 'cat-2' }, /* … */];
var EVENTS = [{ at: -138, name: '张骞出使西域' }, /* … */];

function draw() {
  scene.textContent = '';
  var L = fit(svg, [0, 0, 1, 1], { pad: 72 }), a = L.area;
  TL = timeAxis(scene, a.x + 72, a.y + a.h / 2, { width: a.w - 144, from: -230, to: 230, step: 50, bc: true, t: state.t,
    spans: DYN.map(function (d, i) { return Object.assign({ current: i === state.focus, dim: state.focus >= 0 && i !== state.focus }, d); }),
    events: EVENTS });
  knob.at(TL.X(state.t), TL.y);
}
```

- 年代尺放在实验区中间，宽度撑满实验区；`bc: true` 时负数年份写成「前 221」。
- 时段色条由 `timeAxis` 自动分行，重叠的时期不用手动错开。这一步的焦点时期设 `current`，其余设 `dim`。
- 拖动点和 `TL.year(x)` 的接法同上一节。
