# 数学

数学页用到的器材函数（坐标系、函数图像、作图工具、展开图、平面几何与概率图形）和随机模拟的写法。页面从外壳 [stage.html](../assets/stage.html) 写起。

## 器材

### math.js

坐标系、函数图像、关键点不要手写网格、刻度和裁切，用 `axes`、`plot`、`mark`。它们的位置来自 `fit()`，所以签名是 `(parent, L, …)`，不是器材的 `(parent, x, y, opts)`：

```js
var L = fit(svg, [-6, -6, 6, 6]);                           // 范围按参数表的极值取，不按默认值
var A = axes(scene, L);                                      // 先画坐标系，返回的 A 带刻度框，后面传 A
plot(scene, A, function (x) { return m.a * x * x + m.b * x + m.c; }, { label: 'y = x^2 + 2x - 1', trail: 3 });
mark(scene, A, [m.vx, m.vy], { name: '顶点 ', drop: true });  // 坐标由 model() 用公式算出
```

| 函数 | 画什么 | opts | 返回 |
| --- | --- | --- | --- |
| `axes(parent, L, opts)` | 网格、带箭头的两轴、斜体轴名、原点 O、刻度数字（L4）。步长自动取 1、2、5 × 10ⁿ 里相邻数字空得开的最小值；0 不在范围内时轴画在最近的边上 | `x`、`y`（范围，默认 `L.view`），`step`（数或 `[横, 纵]`），`grid`（默认 true），`names`（默认 `['x', 'y']`，`'U/V'` 斜线后是单位、正体），`labels: 'pi'`（横轴按 π 标） | 坐标系 `A`：`L` 的全部字段，加 `x`、`y`、`step`、`ticks`、`boxes` |
| `plot(parent, A, f, opts)` | 函数图像：每 2 像素取样，值不是有限数、超出纵轴范围、跳变（渐近线、分段）处断开，边界处补交点，图形不会出坐标框。`f` 写成 `{ rows, x, y }` 时画数据点，`rows` 与数据表共用 | `color`（默认 `'observe'`），`focus`（默认 true），`dash`，`cls`（追加类），`domain [a, b]`，`ends ['closed' / 'open', …]`，`label`（标在曲线一端，带同色短线；数据点标在最后一点旁，有 `fit` 时标在拟合线上），`trail`（留痕：保留最近 k 条旧曲线，淡出；重置时清空），`id`（同页几条留痕曲线区分）；数据点另有 `dots`（默认 true）、`join`、`fit`（`'origin'` / `'line'`） | `segments`（viewBox 折线），`at(x)`；数据点另有 `fit {k, b}` |
| `mark(parent, A, [x, y], opts)` | 关键点：实心点，可选到两轴的虚线，坐标标签在右上、左上、右下、左下里选不压刻度、轴、曲线、别的标签的一处。点在范围外不画；同一点只标一次，先标的为准；点压住的刻度数字隐去 | `color`，`open`（空心），`drop`，`name`（标签前缀），`label`（自定；`false` 不标），`digits`（默认 2），`prefer`（方位顺序） | `{ at, box }`，范围外为 `null` |
| `secant(parent, A, f, x, dx, opts)` | 割线，过 (x, f(x)) 和 (x + dx, f(x + dx))，画 Δx、Δy；`dx = 0` 是切线 | `color`（默认 `'compare'`），`legs` | `slope`，`p`，`q` |
| `riemann(parent, A, f, [a, b], n, opts)` | 黎曼和矩形 | `rule` `'left'` / `'right'` / `'mid'`，`color` | `sum`，`width` |
| `area(parent, A, f, [a, b], opts)` | 曲线与横轴围成的区域（先画面积再 `plot`） | `color` | `value`（有正负） |
| `fitBox(box, bounds, opts)` | 不依赖 DOM 的 `fit()`；`stretch: true` 时两轴各自缩放。两轴单位不同的数据图（n–频率、U–I）写 `L = fitBox(fit(svg, bounds).area, bounds, { stretch: true })` | `pad`，`stretch` | 同 `fit()` |
| `rng(seed)` | 带种子的随机数（mulberry32），同一种子同一串数：首屏预跑一条完整曲线，重置后复现，「换一批」才换种子 | — | `() → [0, 1)` |

- 先 `plot` 再 `mark`：标签要避开已经画好的曲线。页面自己画的辅助线（对称轴）放在 `axes` 和 `plot` 之间，刻度数字会盖在它上面。
- 图上公式用 `svgMath(parent, x, y, 'y = x^2 - 1')`：字母斜体，数字正体，`^` 上标。读数里的坐标用 `markNum(v)`：整数不带小数，其余最多 2 位，负号是「−」。
- 退化状态（`a = 0`、`k = 0`、三点共线）：`model()` 返回 `kind`，读数写「—」并加 `bd-state` 写明「a = 0，不是二次函数」，图上照实画退化后的图形。滑块的 `step` 要能落在临界值上。
- 外壳 [stage.html](../assets/stage.html) 用 `axes`、`plot`、`mark` 画一次函数；随机模拟见下面「写法」。

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `protractor` | 量角器，分度值 1°，内外两圈数字 | 中心点 | `radius`（≥ 380），`angle` | `center`，`at(deg, r)` |
| `setSquare` | 三角板 30° / 45° | 直角顶点 | `type` '30' / '45'，`size`，`angle`，`unit`（给出时画厘米刻度） | `right`，`a`，`b` |
| `compass` | 圆规 | 针尖 | `radius`，`angle`，`height` | `pencil`（放拖动点画弧），`hinge` |
| `boxNet` | 长方体展开图（立体，平行投影）。没剪的棱正好 5 条且连成一片（生成树）才展开，否则保持长方体，`reason` 写原因；看不见的棱画虚线，剪开的棱用焦点色，面名写在投影位置上不会镜像。棱的点击区带 `data-edge`，点击切换剪开 / 接上；拖空白处改 `yaw`、`pitch` | 下面中心 | `size [长, 宽, 高]`，`radius`（整张图不超出的半径，像素）或 `unit`，`cut`（剪开的棱名数组，棱名是两个面名：`'下前'`、`'上后'`…），`t`（0 长方体，1 展平），`sequential`（一个面一个面展开），`yaw`、`pitch`，`focus`（高亮的面），`names` | `ok`，`pieces`，`cut`，`uncut`，`reason`，`overlap`，`order`，`faces`，`edges`；棱的点击区带 `data-edge` |
| `graph` | 函数小图：`axes` → `area` / `riemann` → `plot` → `secant` → `mark` 整条流程，opts 全是 JSON，函数写成表达式字符串。图鉴用它，器材旁的小图也可用 | 图框左上角 | `w`、`h`，`range`，`stretch`，`axes`，`curves [{ f 或 rows, … }]`，`area`，`riemann`，`secant`，`marks [{ at, … }]` | `origin`，`marks` |

### geometry.js

平面几何与概率图形。第一行 `@requires instruments/math.js`：inline.py 先拼上 math.js，页面不用另写。圆、半径、距离用墨线；已知图形 subject，像和第二组线 compare，所求和拖动的对象 observe；点名斜体，撇号、度数正体，名称用 `placeLabel` 避开已画的线。角度一律是度，0 指向右，逆时针为正。拖动点用 `handle` 加 `onCircle(ret.center, ret.r)` 或 `snap(ret.L, 1)`，位置取返回的锚点。

| 函数 | 画什么 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `rotateFigure` | 图形绕点旋转、中心对称（`angle: 180`）：原图形 subject、像 compare，对应点与中心连虚线，旋转角弧带箭头写度数；给 `axes` 时画坐标系看 P(x, y) → P′(−x, −y) | 图框左上角（`w × h`，默认 800 × 640，模型坐标用 fitBox） | `points`，`center`，`angle`（逆时针为正），`t`（0…1 旋转进程），`names`，`links`，`axes`（true 或 axes 的 opts），`highlight`（顶点名），`range`，`labels` | `L`，`center`，`angle`，`image`（像的模型坐标），`at { A, A′, … }` |
| `circleAngles` | 圆心角、圆周角和所对的弧（不含 C 的那段 AB，粗线）；`show: 'quad'` 画圆内接四边形，标高亮角和它的对角（两个读数相加 180°） | 圆心 O | `radius`，`points`（`{ A: 205, B: 335, C: 100 }`，圆上各点的方向），`show`（'inscribed' / 'central' / 'quad'），`highlight`（'arc' / 'central' / 'inscribed' 或顶点名），`aux`（过 C 的直径 / 连 OB、OD），`degrees`，`labels` | `center`，`r`，`at`，`arc`，`central`，`inscribed`，`position`（'边上' / '内部' / '外部'）；四边形另有 `angles` |
| `lineCircle` | 点、直线和圆的位置关系：直线 l 焦点色，d 是 O 到垂足的线段（直角符号），画公共点；\|d − r\| < 0.5 像素算相切，页面把 d 吸附到 r | 圆心 O | `radius`，`target`（'line' / 'point'），`d`（像素），`angle`（O 指向垂足 / 点 P 的方向），`highlight`（'d' / 'r'），`labels` | `center`，`foot`，`r`，`d`，`count`，`points`，`relation`（'相交' / '相切' / '相离' 或 '圆内' / '圆上' / '圆外'） |
| `triangleCircles` | 三角形的外接圆（AB、BC 的垂直平分线 l₁、l₂ 和等长记号，外心 O）、内切圆（∠B、∠C 的平分线 BM、CN，半径 ID ⊥ BC，内心 I）；三点共线时只画线段 | 图框左上角（`w × h`，模型坐标用 fitBox） | `points`（三个顶点），`show`（'circum' / 'in' / 'both'），`aux`，`names`，`highlight`（'circum' / 'in'），`range`，`labels` | `L`，`A`，`B`，`C`，`circumcenter`、`incenter`（画了的才有），`R`，`r`（模型单位），`kind`（'锐角三角形' / '直角三角形' / '钝角三角形' / '三点共线'） |
| `regularPolygon` | 正 n 边形和外接圆，底边水平；中心角、半径R、边心距r 照教材用字标注；n 增大时 `ratio` 逼近 π | 中心 O | `n`（3…24），`radius`，`show`（数组：'circum'、'in'、'central'、'radius'、'apothem'），`names`（默认 n ≤ 8 时标），`highlight`（'central' / 'radius' / 'apothem' / 'side'），`labels` | `center`，`r`，`n`，`angle`，`side`，`apothem`，`perimeter`，`area`，`ratio`，`at` |
| `sector` | 扇形：整个圆，扇形填焦点浅色，O、A、B 和 n° | 圆心 O | `radius`，`angle`（0…360），`start`（OB 的方向），`circle`，`R`（实际半径，只用来算返回值），`highlight`（'arc' / 'area' / 'radius'），`labels` | `center`，`A`，`B`，`arcMid`，`angle`，`length`（nπR/180），`area`（nπR²/360） |
| `coneNet` | 圆锥侧面展开：沿一条母线剪开，侧面绕它张开成圆心角 360°·r/l 的扇形（母线长和弧长不变），原圆锥留灰色轮廓；被挡住的线画虚线 | 底面圆心 O 的投影 | `r`，`l`（≥ r），`unit`，`t`（0 圆锥，1 扇形），`pitch`，`highlight`（'arc' / 'slant'），`labels` | `apex`，`center`，`P`，`arcMid`，`angle`，`lateral`（πrl），`total`（πr(r + l)） |
| `spinner` | 转盘：指针固定朝上，转盘顺时针转 `angle`；指向交线时算右边（顺时针一侧）的扇形；高亮时其余扇形变淡 | 转盘中心 | `sectors`（`[{ color: '红' / '黄' / '绿' / '蓝' 或 'cat-N', share, label }]`，从指针处起顺时针排），`radius`，`angle`，`highlight`（序号数组或颜色 / 标签字），`labels` | `center`，`tip`，`index`，`label`，`color`，`p`（高亮扇形占的比例） |
| `probabilityTree` | 树状图：每步的结果都和上一步的每个结果配一枝，从上往下展开，层名在左，叶子下面列出全部结果；高亮的结果枝用焦点色、结果列铺荧光黄底 | 图框左上角 | `levels`（每层的结果名数组），`names`（层名），`w`，`row`，`list`，`highlight`（结果字符串数组如 `['ACH']`，或函数），`labels` | `total`，`count`，`p`，`outcomes`，`top` |

## 写法

### 先预测，再看大量重复后的频率

适合：随机试验里频率怎样随次数稳定到概率（掷骰子、摸球、抛硬币）。

```js
// 参数表：总次数 n 拖横轴上的点 1…1000，默认 12（首屏是预测这一步，已经做完 12 次）；种子固定，重置后画面完全复原。
// guess 是控件行一组互斥切换选的预测：0 和为 2 / 1 和为 7 / 2 和为 12 / 3 一样多，默认 0。
var N_MAX = 1000, P7 = 1 / 6, GUESS = [2, 7, 12, null];
var INIT = { n: 12, more: false, xMax: 20, predict: true, guess: 0 };
var state = JSON.parse(JSON.stringify(INIT));   // predict：在预测这一步，藏起理论值
var THEORY = [];   // 理论概率 P(和 = k) = (6 − |k − 7|) / 36
for (var k = 2; k <= 12; k++) THEORY.push([k, (6 - Math.abs(k - 7)) / 36]);
// 模型：一条种子对应一串 1000 次的结果，按 n 截取
function throwsOf(seed) {
  var r = rng(seed), sums = [], sevens = 0, rows = [];
  for (var i = 1; i <= N_MAX; i++) {
    var s = 2 + Math.floor(r() * 6) + Math.floor(r() * 6);
    sums.push(s); sevens += s === 7 ? 1 : 0; rows.push([i, sevens / i]);
  }
  return { sums: sums, rows: rows };
}
var RUNS = [1, 2, 3, 4, 5, 6].map(throwsOf);
// …model(s) 统计前 s.n 次：频率表 freq、和为 7 的频率 f7、曲线 rows、「再做 5 次」的 others

// 图内控件：横轴上的点就是总次数 n，只能沿横轴拖，吸附到整数
var nPoint = handle(svg, 'observe', function (x) {
  state.n = Math.max(1, Math.min(state.xMax, Math.round(L.view[0] + (x - L.X(L.view[0])) / L.unit)));
  draw();
}, null, { axis: 'x' });

function draw() {
  var m = model(state);
  scene.textContent = '';
  var a = fit(svg, [0, 0, 1, 1]).area, gap = 48, wl = (a.w - gap) * 0.58;
  // …左图：各个和的频率条形图，放在左边 wl 宽里：LB = fitBox(…, { stretch: true })，B = axes(scene, LB, …)
  // 预测标在选中的那根柱子上方，「一样多」画成 1/11 处的横虚线；揭示后留在图上，和柱子、理论值对照
  var g = GUESS[state.guess];
  m.freq.forEach(function (f, i) {
    // …画柱子，半宽 half
    if (f[0] === g) svgEl(scene, 'text', { x: LB.X(f[0]) + (i === 0 ? -half : i === m.freq.length - 1 ? half : 0), y: LB.Y(state.predict ? f[1] : Math.max(f[1], THEORY[i][1])) - 48, 'text-anchor': i === 0 ? 'start' : i === m.freq.length - 1 ? 'end' : 'middle',   /* 两端的柱子靠近坐标轴，标签往里对齐 */ style: 'fill: var(--compare-line)' }, 'bd-label', '预测');
  });
  if (g === null) {
    plot(scene, B, function () { return 1 / 11; }, { color: 'compare', focus: false, dash: true });
    svgEl(scene, 'text', { x: LB.X(1.4) + 16, y: LB.Y(1 / 11) - 16, style: 'fill: var(--compare-line)' }, 'bd-label', '预测');
  }
  var rb = [0, 0, state.xMax, 0.4];   // 纵轴 0…0.4：开头几次的频率可能更高，超出部分不画
  L = fitBox([a.x + wl + gap, a.y, a.w - wl - gap, a.h], rb, { stretch: true });   // 两轴单位不同，各自缩放
  var A = axes(scene, L, { names: ['n', '和为 7 的频率'], step: [0, 0.1] });
  m.others.forEach(function (rows) { plot(scene, A, { rows: rows }, { join: true, dots: false, color: 'compare', focus: false, cls: 'bd-dim' }); });
  if (!state.predict) plot(scene, A, function () { return P7; }, { color: 'subject', focus: false, dash: true });
  plot(scene, A, { rows: m.rows }, { join: true, dots: false });
  nPoint.at(L.X(m.n), L.Y(0));
  nPoint.track([L.X(1), L.Y(0)], [L.X(state.xMax), L.Y(0)]);
  nPoint.constrain(onSegment([L.X(1), L.Y(0)], [L.X(state.xMax), L.Y(0)]));
}

toggles($('guess'), function (i) { state.guess = i; draw(); });
// 第 1 步只做 12 次并藏起理论值，学生在控件行选预测；第 2 步做到 1000 次对照预测；第 3 步叠 5 条路径
stepper($('prev'), $('next'), $('hint'), [
  { hint: '猜一猜：哪个和出现得最多？' },
  { hint: '掷到 1000 次，对照你的预测' },
  { hint: '再做 5 次，看曲线怎样聚拢' },
], function (i) {
  state.predict = i === 0;
  state.more = i === 2;
  if (i === 0) { state.n = 12; state.xMax = 20; }   // 横轴缩到 0…20，看清前 12 次
  else { state.n = N_MAX; state.xMax = N_MAX; }
  draw();
});
resetButton($('reset'), function () { state = JSON.parse(JSON.stringify(INIT)); draw(); });
```

- 随机数一律用 `rng(seed)`，不用 `Math.random()`：首屏要是一条已经跑好的曲线，重置后要和首屏一模一样，「再做 5 次」另用几个种子。
- 横轴范围 `xMax` 只由切步和按钮改，拖动时不变；拖动中改范围，拖动点会跟着跳。
- 预测这一步只藏下一步的结果（理论值、大量重复后的形状），次数、频率等观察量照常显示。
- 开头几次的频率可能远离理论值，纵轴按能看清稳定过程取（这里 0…0.4），超出部分 `plot` 自动不画。
