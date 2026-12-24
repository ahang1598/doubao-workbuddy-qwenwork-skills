# 组件

`canvas.js` 和 `components.js` 由 `scripts/inline.py` 拼进页面。教学量一律由页面的 `model(state)` 算出，组件只改 DOM。每个组件自己登记重置动作，`panel` 和 `playback` 自己接翻页笔，页面不用再管。页面自己用方向键或空格时，在处理函数里调 `e.preventDefault()`，翻页笔就跳过这一次按键。

目录：0 外壳 · 1 图形布局 · 2 拖动点 · 3 互斥切换 · 4 按步推进与讲解 · 5 选择题 · 6 播放控制 · 7 读数与图上文字 · 8 方向组 · 9 对象工具条 · 10 实验区放大 · 11 图片热点 · 12 重置 · 13 第三方库 · 14 器材 · 15 课文阅读 · 16 发音 · 17 两种状态对比

## 0 外壳

外壳定版面：[stage.html](assets/stage.html)（课件：标题行读数 + 坐标系 + 滑块 + 带约束的拖动点）和 [stage-problem.html](assets/stage-problem.html)（讲题：题干条 + 实验区读数 + 拖动点 + 工具条 + 侧停讲解 + 选择题）。写页面时从外壳开始，改标题、控件、`model` 和 `draw`。

版位尺寸（设计像素，取自 `base.css`，估版面放不放得下时按这张表算，不用再去读样式表）：

| 量 | 值 | 说明 |
| --- | --- | --- |
| 画布高 `--canvas-h` | 1080 | 全部尺寸以这张设计画布为准 |
| 画布宽 `--canvas-w-min` / `--canvas-w-max` | 1440 / 1920 | 随视口在两者之间伸缩 |
| 标题行 `--title-row` | 96 | 标题、操作提示、读数 |
| 控件行 `--control-row` | 112 | 上一步 / 下一步、重置 |
| 实验区高 | 872 | 1080 − 96 − 112 |
| 实验区宽 | 1392（1440 画布）／ 1872（1920 画布） | 画布宽减去左右各 24 的 `--stage-inset` |

`fit()` 已经按这些尺寸算好位置，页面里仍然不写死像素。

各学科的器材函数和交互写法片段在 `subjects/` 下按学科分文件。

草稿里的 `/*@inline 文件*/`、`<!--@inline icons.svg-->` 和 `@image:图片` 由 `python3 <skill>/scripts/inline.py page.html -o 成品.html` 替换（`<skill>` 是本 Skill 所在目录）。

公用函数：`tex('$y = kx + b$')` 排公式（会转义 HTML，`<strong>` 在外面拼）；`chem('2H2O')`、`chem('O2-')`、`chem('4P + 5O2 ={点燃} 2P2O5')` 排化学式和方程式（元素正体、数字自动下标、电荷上标），SVG 里用 `chemText(parent, x, y, 串, attrs)`；`fmt(v, 位数)`、`fmtUnit(v, 位数, 'cm')` 格式化数值；`icon('reset')` 引用图标；`svgEl(parent, tag, attrs, cls, text)` 建 SVG 元素。

`fitCanvas(viewport, canvas, draw)` 放在页面脚本最后，画布宽度变化时调用 `draw`，并在标题行加全屏按钮。

## 1 图形布局

每次 `draw()` 开头调用，图形主体撑满实验区可用区域：

```js
var L = fit(svg, [-6, -6, 6, 6]);            // 图形主体的模型范围 [x0, y0, x1, y1]，默认 y 向上
var X = L.X, Y = L.Y;                         // 模型坐标 → viewBox 坐标
var xMax = Math.floor(L.view[2]);             // 可用区域实际覆盖的范围：16:9 多出的宽度用来延长横轴
```

- 自动扣掉实验区右上角读数和打开的侧停讲解，讲解开合后重绘即可。
- `opts.pad` 改四周留白（默认 96，放标签和刻度）；`opts.yUp: false` 用屏幕方向（电路、器材摆放）；`opts.area: { x: 0.5, w: 0.5 }` 只用右半边，做双视图。
- 返回的 `unit` 是单位长度，拖动时把 viewBox 坐标换回模型坐标：`(x - X(0)) / L.unit`。

## 2 拖动点

```js
var A = handle(svg, 'observe', function (x, y) {      // 色名：subject / observe / compare / alert / cat-1…cat-6
  state.ax = Math.max(MIN, Math.min(MAX, (x - L.X(0)) / L.unit));   // 夹紧到参数表范围
  draw();
}, function (el) { tool.show(el); });                  // 可选：点一下没拖时调用
// draw() 里：A.at(X(state.ax), Y(state.ay));
```

图里能操作的对象要让老师一眼看出「能动、往哪动」：

```js
var P = handle(svg, 'observe', onMove, null, { axis: 'x', ring: true });   // axis：两侧画方向箭头 'x' / 'y' / 'xy'；ring：套在器材上时用空心虚线圈，不盖住器材
// draw() 里：P.at(x, y); P.track([x0, y], [x1, y]);           // 虚线轨道标出能拖的范围
var S = handle(svg, 'subject', null, toggle, { label: '闭合开关', ring: true });   // 只能点：onMove 传 null，点下方出现按钮式标签
// draw() 里：S.at(x, y); S.label(closed ? '断开开关' : '闭合开关', dx, dy);   // 随状态改字；dx、dy 把标签挪到不挡图的位置
```

沿直线拖的点都给 `axis` 和 `track`；拖动点放在器材部件上（滑片、手柄、蜡烛）时加 `ring`，实心点只用于图里本来没有东西的位置（截距点、动点）；开关、门、盖子这类只切换状态的对象用标签写出下一步动作。打开页面时所有拖动点的光圈呼吸，任意一个被按下后停下。

图形画在 svg 的第一个 `<g id="scene">` 里，重绘只清空它；拖动点在末尾，拖动中不丢事件。能画进图里的量就做拖动点：截距拖 y 轴上的点，物距拖蜡烛，季节拖直射点，时间拖时间轴上的点。按步长吸附用 `Math.round`。

只能沿线段、圆或曲线走的点（圆上的动点、抛物线上的点、线段上的动点）加约束，指针拖到哪里，点都落在对象上。约束依赖每次重绘的 `L`，在 `draw()` 里设，几个按顺序套用。`components.js` 有现成的四种，返回 `(x, y) → [x, y]`（viewBox 坐标）：

```js
// draw() 里：
P.constrain(onCurve(L, function (x) { return m.a * x * x; }, [-3, 3], 0.5));   // 在抛物线上，横坐标 −3…3、吸附 0.5
Q.constrain(onSegment([X(0), Y(-4)], [X(0), Y(4)]), snap(L, 1));             // 在线段上，再吸附到整数格点
R.constrain(onCircle([X(0), Y(0)], 3 * L.unit));                              // 在圆上
// onMove 收到的已经是约束后的 viewBox 坐标，换回模型坐标存进 state
```

只有驱动量做拖动点：交点、垂足、中点这类由别的量算出来的点（派生量）只画 `mark()`，不给 `handle`。

学生自己画线的作图题（法线、反射光线、折射光线）用 `drawRay`，不要只摆一张空图：

```js
var pen = drawRay(svg, {
  onMove: function (r) { state.preview = r; draw(); },                       // 拖动中：页面画预览线
  onDone: function (r) { state.preview = null; if (r) judge(r); draw(); },    // 松手：r 为 null 表示线太短
});
// draw() 里：pen.at(入射点, 法线方向单位向量); pen.on(作图模式);
// r = { from, to, angle（与法线的夹角，0…180°）, side（在法线哪一侧：1 / −1 / 0）, onPoint（是否从入射点出发） }
```

起点或终点离入射点不到 40 时吸到入射点，方向与法线相差不到 4° 时吸到法线上。线由页面存进 `state`、用 `ray()` 画，画错的用 `bd-alert`；判定写在左下角 `.bd-note`，同时用「正确 / 错误」图标、颜色和文字（「法线要与镜面垂直，现在偏了 6°」）。坐标是 viewBox 坐标，页面画在缩放组里时先换回设计坐标。

## 3 互斥切换

场景切换、实物 / 光路模式、遮挡开关都用它，算一组控件：

```html
<div class="bd-seg" role="radiogroup" id="mode">
  <button type="button" aria-checked="true">无遮挡</button>
  <button type="button" aria-checked="false">遮住上半部分</button>
</div>
```

```js
toggles($('mode'), function (i) { state.cover = i === 1; draw(); });
```

多场景课件：每个场景一个 `state` 和一个 `draw`，切换时只换当前场景并重绘。

## 4 按步推进与讲解

互动课件分步用 `stepper`：控件行一组上一步 / 下一步，每步一句话换掉标题行的操作提示，`onStep` 里改 state 再重绘。

```html
<div class="bd-step"><button class="bd-btn bd-btn-icon" type="button" id="prev"></button><button class="bd-btn" type="button" id="next"></button></div>
```

```js
var STEPS = [
  { hint: '拖动蜡烛，放到 2 倍焦距以外', at: 'object' },
  { hint: '看光屏上的像：倒立、缩小', at: 'image' },
];
stepper($('prev'), $('next'), $('hint'), STEPS, function (i) { state.focus = STEPS[i].at; draw(); });
```

一句不超过 16 个字，写学生这一步看什么或做什么，不写解释。创建时不调 `onStep`，第 1 步就是打开页面时的画面。返回 `{ go(i), step(), set(items), reset }`，`set` 换一套步骤（切换模式时）并回到第 1 步。

讲题的解答步骤和课文阅读用讲解面板：

```html
<div class="bd-mask bd-mask-side" id="explain" hidden>      <!-- 整屏推导去掉 bd-mask-side -->
  <section class="bd-panel">
    <header class="bd-panel-head"><h2 class="bd-panel-title">讲解</h2><button class="bd-btn bd-btn-icon" type="button" data-close></button></header>
    <div class="bd-panel-progress"></div>
    <div class="bd-panel-body"></div>
    <footer class="bd-panel-foot"></footer>
  </section>
</div>
```

```js
panel($('explain'), $('explain-btn'), [
  { title: '题目', html: '<p>' + tex('…') + '</p>' },
  { title: '结论', html: '<p class="bd-conclusion">' + tex('…') + '</p>' },
], function (i) { focusStep = i; draw(); });   // i = -1 表示已收起
```

侧停讲解放在 `.bd-stage` 里。每步一个主块加辅助说明，例如课文：

```js
{ title: '屋舍俨然', html:
  '<blockquote class="bd-quote">土地平旷，<strong>屋舍俨然</strong>，有良田美池桑竹之属。<cite>陶渊明《桃花源记》</cite></blockquote>' +
  '<dl class="bd-terms"><dt>俨然</dt><dd>整齐的样子</dd><dt>属</dt><dd>类</dd></dl>' }
```

返回 `{ open(i), close, go(i), step() }`。

## 5 选择题

```js
choice($('quiz'), { question: '…', options: ['…', '…', '…', '…'], answer: 2, right: '理由', wrong: '理由' });
```

练习放在最后单独一个场景，选择题占满实验区；讲题时也可以放在讲解某一步（该步 `html` 含 `<div id="quiz"></div>`，在 `onStep` 里调用）。

## 6 播放控制

```html
<div class="bd-playback">
  <button class="bd-btn" type="button" id="play" aria-pressed="false"></button>
  <label class="bd-slider"><span class="bd-slider-name">t</span><input id="t" type="range" min="0" max="24" step="0.1" value="0"><span class="bd-slider-value" id="t-value"></span></label>
</div>
```

```js
playback($('play'), $('t'), function (t) { state.t = t; draw(); }, 2);   // 每秒推进 2 个滑块单位
```

播放控制算一组。打开时不播放；播到终点、拖动滑块或点按画面任何位置时暂停；空格键播放 / 暂停。

## 7 读数与图上文字

标题行或实验区右上角：

```html
<div class="bd-readings">
  <span class="bd-reading bd-reading-emphasis"><span class="bd-reading-name">像距</span><span class="bd-reading-value" id="r-v"></span><span class="bd-reading-unit">cm</span></span>
</div>
```

越界时加 `bd-reading-warning`，用 `.bd-reading-note` 写「超出光具座」。

并排对比的对象读数画在各自图形正下方：

```js
reading(scene, colX, y0,      { name: '金属球', value: fmt(d1, 2), unit: 'm', state: landed ? '已落地' : '' });
reading(scene, colX, y0 + 64, { name: '羽毛',   value: fmt(d2, 2), unit: 'm' });
```

其他一行多作用的文字：`svgText(scene, x, y, [{ role: 'name', text: '电压' }, { role: 'value', text: '2.40' }, { role: 'unit', text: 'V' }])`。

先遮后揭：要学生先预测的读数（反射角、电流、像距）可以让老师点一下遮住，数值换成「?」，再点揭开。标题行读数在初始化时调一次 `coverable($('r-r').closest('.bd-reading'))`；`reading()` 画的读数传 `cover: 'r'`（一个 key，重画后保持遮住）。结论和答案打开页面就遮住：`coverable(el, null, true)`，或 `reading()` 加 `covered: true`。重置时回到打开页面时的样子。只给要预测的那一个读数和结论加，预测那一步的提示写「先猜，再点读数揭开」。

## 8 方向组

题目要求逐格平移或固定角度旋转时用，整组算一组控件；能直接拖的仍优先拖。

```js
dpad($('move'), [
  { name: 'left', label: '←', title: '左移' }, { name: 'right', label: '→', title: '右移' },
  { name: 'ccw', label: '逆时针 90°' }, { name: 'cw', label: '顺时针 90°' },
], function (name) { /* 改 state，draw() */ });
```

`<div class="bd-dpad" id="move" aria-label="平移"></div>` 放在控件行。

## 9 对象工具条

只对一个对象有意义的动作（旋转、翻转、锁定、回到初始）贴在对象上方，不计入控件数：

```js
var tool = toolbar(stageEl, svg, [
  { name: 'cw', label: '顺时针 90°' },
  { name: 'lock', label: '锁定高', toggle: true },
], function (name, on) { /* 改 state，draw()；toggle 时 on 是新状态 */ });
```

配合拖动点的 `onTap` 弹出；开始拖动时调 `tool.hide()`，对象移动后调 `tool.place()`。

## 10 实验区放大

```js
zoomable(document.querySelector('.bd-stage'));   // 最多 4 倍：zoomable(stage, { max: 4 })
```

捏合或滚轮放大 `.bd-stage` 里直接放的 svg 和 canvas，放大后单指拖空白处平移，右下角出现「150% 缩回」。只点一下不拖时不拦截，点击照常落到图里的结构上。canvas 放大后会发虚，要放大看的细节用 SVG 画。3D 页面不用它。

局部放大：`var Z = zoomable(stage); Z.to(x, y, 2)` 把 viewBox 坐标 (x, y) 平滑放大 2 倍并移到讲解左边可见区域的中央，`Z.reset()` 缩回。点热点 → 放大到该处 → 讲解这一句，见第 15 节。

## 11 图片热点

图片上要指出的位置用 `pin`，和 `<image>` 共用 viewBox，放大时跟着图片走；点它打开讲解对应步骤。课文的句子对应图上位置时用第 15 节的 `reader`，它替页面画热点、接讲解：

```js
spots.forEach(function (p) {
  pin(scene, X(p.x), Y(p.y), p.name, { current: focusStep === p.step })
    .addEventListener('click', function () { explain.open(p.step); });
});
```

## 12 重置

```js
resetButton($('reset'), function () { Object.assign(state, INIT); draw(); });
```

点击时依次复位讲解、播放、切换组、工具条、放大，把每个滑块拨回 HTML 里写的 `value`，再调用回调。页面只负责把自己的 `state` 恢复成参数表默认值，所以滑块的默认值写在 `value` 属性上。

## 13 第三方库

`assets/vendor/` 提供离线副本。按 [组件安全约束](../SKILL.md#组件安全约束) 核对库版本、教学用途与依赖，只拼入完成课件所需的脚本。调用资源加载函数时仅传入已核验的内嵌数据。下面列出可评估使用的离线库。

| 文件 | 版本 | 许可 | 用途 |
| --- | --- | --- | --- |
| `vendor/three.min.js` | three 0.160.1 | MIT | 3D 场景、可旋转模型、360° 全景，写法见下面「3D 视图」 |
| `vendor/p5.min.js` | p5 1.11.3 | LGPL-2.1 | 粒子、随机过程这类逐帧动画 |
| `vendor/hanzi-writer.min.js` | hanzi-writer 3.7.3 | MIT；笔顺数据 Arphic Public License | 汉字笔顺动画、描写测验 |

库的画布放在 `.bd-stage` 里，尺寸取实验区的 `offsetWidth`、`offsetHeight`，像素密度按 `getBoundingClientRect().width / offsetWidth × devicePixelRatio`。p5 用实例模式。一个 3D 库让 HTML 增加约 650 KB。

3D 视图：Three.js 画布放进实验区（`<main class="bd-stage"><canvas id="gl"></canvas></main>`），随整页缩放，拖动旋转。颜色取 `base.css` 的语义色：

```js
// <script>/*@inline vendor/three.min.js*/</script> 放在 canvas.js 之前
var INIT = { h: 3, yaw: -0.6, pitch: 0.45 };
var state = { h: INIT.h, yaw: INIT.yaw, pitch: INIT.pitch };
var css = getComputedStyle(document.documentElement);
var color = function (name) { return new THREE.Color(css.getPropertyValue(name).trim()); };
var renderer = new THREE.WebGLRenderer({ canvas: $('gl'), antialias: true });
renderer.setClearColor(color('--surface'));
var scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(35, 16 / 9, 0.1, 100);
camera.position.set(0, 0, 18);
scene.add(new THREE.AmbientLight(0xffffff, 0.9));
var sun = new THREE.DirectionalLight(0xffffff, 1.2);
sun.position.set(5, 8, 10);
scene.add(sun);
var pivot = new THREE.Group();
scene.add(pivot);
var box = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: color('--subject-fill'), roughness: 0.9 }));
pivot.add(box);

function draw() {
  box.scale.set(6, state.h, 4);
  pivot.rotation.set(state.pitch, state.yaw, 0);
  renderer.render(scene, camera);
}
// 尺寸取实验区的设计尺寸，像素密度按实际显示尺寸算
function resize() {
  var stage = document.querySelector('.bd-stage'), W = stage.offsetWidth, H = stage.offsetHeight;
  renderer.setPixelRatio(stage.getBoundingClientRect().width / W * (window.devicePixelRatio || 1));
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  camera.updateProjectionMatrix();
  draw();
}
// 拖动用屏幕坐标的位移，俯仰角限制在 ±1.2
var gl = $('gl'), last = null;
gl.style.touchAction = 'none';
gl.addEventListener('pointerdown', function (e) { last = [e.clientX, e.clientY]; gl.setPointerCapture(e.pointerId); });
gl.addEventListener('pointermove', function (e) {
  if (!last) return;
  state.yaw += (e.clientX - last[0]) * 0.01;
  state.pitch = Math.max(-1.2, Math.min(1.2, state.pitch + (e.clientY - last[1]) * 0.01));
  last = [e.clientX, e.clientY];
  draw();
});
gl.addEventListener('pointerup', function () { last = null; });
gl.addEventListener('pointercancel', function () { last = null; });
resetButton($('reset'), function () { state.h = INIT.h; state.yaw = INIT.yaw; state.pitch = INIT.pitch; draw(); });
fitCanvas($('viewport'), $('canvas'), resize);
```

- 重置要把视角 `yaw`、`pitch` 一起复原，否则重置后画面不回到首屏。
- 可转动的地球可用 `SphereGeometry(5, 96, 48)`。需要显示实际地表时，按 [图片](images.md) 核验影像或地图来源，内嵌合规贴图。只演示昼夜或倾角时用无海陆轮廓的球体。地轴倾斜用 `earth.rotation.z = -23.44 * Math.PI / 180`，太阳光用 `DirectionalLight`。

汉字笔顺须先核实笔顺数据来源。随包数据经境外网站分发，使用来源合规的本地笔顺数据替代。通过 `charDataLoader` 读取已内嵌的数据，并确认所有目标字都有数据。数据缺失时用本地提示，避免启用库的默认网络加载。

```js
// <script>/*@inline vendor/hanzi-writer.min.js*/</script> 放在 components.js 之前
var HANZI = approvedStrokeData; // 来自当前课件已核验的内嵌笔顺数据
var css = getComputedStyle(document.documentElement);
var w = HanziWriter.create($('hanzi'), '阡', { width: 400, height: 400, padding: 16, showOutline: true,
  strokeColor: css.getPropertyValue('--text-1').trim(), radicalColor: css.getPropertyValue('--observe-line').trim(),
  charDataLoader: function (c) { return HANZI[c]; } });
w.animateCharacter();   // 笔顺动画；w.quiz() 描写测验，错 3 笔后提示
```

`$('hanzi')` 是放在 `.bd-stage` 里的 `<div>`。只有已内嵌所需字的数据时才初始化组件，并按所用数据的许可保留署名。

## 14 器材

电学、力学、光学、实验室玻璃仪器和数学作图工具在 `assets/instruments/`，页面调用了哪个文件的函数，`inline.py` 就拼入哪个文件。函数目录按学科分在 `subjects/` 下，通用约定和自画方法见 [器材](instruments.md)。

## 15 课文阅读

`reader()` 的用法见 [语文](subjects/chinese.md)「课文阅读」。

## 16 发音

只用设备自带的本地语音（`localService` 为真），按句读，不逐词高亮（`boundary` 事件在 Chrome 上不可靠）：

```js
speakButton(el, 'decline', 'en-US');            // el：HTML 按钮（文字在 <span>）或 SVG 的 <g>（<rect> + <text>）；text 可以是返回当前词的函数
speak('Sales declined sharply.', 'en-US').then(function (ok) { /* 读完 ok 为 true；没有语音或被打断为 false */ });
voiceFor('en-US', function (voice) { /* null 表示本机没有这种语言的本地语音 */ });
```

- 打开页面就查语音。没有时 `speakButton` 把按钮变灰、文字换成「本机没有英语语音」（中文是「本机没有中文语音」），点它不报错；安卓 WebView 没有语音接口，也走这条路。
- 「听音选词」这类离开声音就做不了的题，没有语音时在题目处写明，不偷偷改成看字。
- 口音全页一种，和音标一致：美式 `en-US`，教材用英式时 `en-GB`，左下角写明。
- 用了语音时交付说明写一句，见 SKILL.md 第 8 步。

## 17 两种状态对比

同一范围的两个时刻或状态（冬至日 / 夏至日、吸气 / 呼气、改造前 / 改造后）叠在一起比：

```js
var cmp = compare(document.querySelector('.bd-stage'),
  function (g, svg) { var L = fit(svg, 范围); /* 画 A，例如冬至日 */ },
  function (g, svg) { var L = fit(svg, 范围); /* 画 B，例如夏至日 */ },
  { mode: 'swipe', labels: ['冬至日', '夏至日'] });   // 'fade'：顶边小滑块，B 渐变盖住 A
// draw() 里：cmp.show(对比中); if (对比中) cmp.draw();   单张图的 svg 同时隐藏
```

`swipe` 拖竖直分割线，左边是 A、右边是 B；`fade` 拖顶边小滑块调 B 的不透明度。两张图用同一个 `fit` 范围，位置才对得上。分割线和小滑块在图里，不计入控件数；重置时回到初值。用法见 [地理](subjects/geography.md)「拖分割线对比两种状态」。
