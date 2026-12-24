# 测量器材与实验器材

`assets/instruments/` 按学科分文件，每个文件是一组 SVG 绘图函数。页面直接调用器材函数，`scripts/inline.py` 按调用找到函数所在的文件，拼在 `components.js` 之后，不把源码读进上下文。也可以自己写标记 `<script>/*@inline instruments/electric.js*/</script>`，结果相同。

## 约定

- **签名**：`name(parent, x, y, opts)`。`(x, y)` 是锚点，每个函数写明锚点在器材的哪里。
- **每次 `draw()` 重画**：函数只往 `parent`（通常是 `scene` 组）里追加图形，不存状态、不绑事件。示数、液面、位置由 `model(state)` 算出后从 `opts` 传入。
- **返回坐标**：返回接线柱、挂钩、刻度换算这类坐标，页面用它连导线、放 `handle()` 拖动点、摆被测物体。
- **刻度按教材**：量程、分度值、几大格几小格与人教版教材一致。小格间距不小于 4 个设计像素；量程太大时注释里写推荐的演示范围。
- **越界由页面提示**：超出量程时图形停在限位，返回 `over: true`（或 `under`、`reversed`），页面在读数里加 `bd-reading-warning` 写清原因。反接、超量程这类现象照实画出，不夹紧成正常状态。
- **样式**：只用 `base.css` 的类和下面的部件函数，不写内联颜色。学生要看的部分（指针、液柱、液面、光线、滑片）用焦点色 `bd-observe` / `bd-dot-observe`，越界时换 `bd-alert`。
- **文字**：器材名 `bd-label`（L3），刻度数字 `bd-label bd-tick`（L4），不用更小的字号，不用 `transform: scale` 缩放文字。
- **电学元件**：实物和电路符号两种画法返回同名的 `terminals`，页面切换「实物图 / 电路图」时导线不用重连。

## 画法：目录里没有的器材

先在下面的目录里找，有就直接调用。没有时用部件函数和材质类拼，画出来和目录里的器材是同一种风格（教材线描 + 写实材质）：

1. 外轮廓一律墨线：材质类已带 3px 墨线，内部细节加 `bd-thin`（2px）。
2. 按真实材料选类：

| 材料 | 类 | 材料 | 类 |
| --- | --- | --- | --- |
| 白色外壳、表盘 | `.bd-case` | 黑漆铁件 | `.bd-iron` |
| 金属（平涂 / 带渐变） | `.bd-metal` / `.bd-steel` | 黄铜 | `.bd-brass` |
| 瓷 | `.bd-ceramic` | 木 | `.bd-wood` |
| 玻璃（薄 / 厚） | `.bd-glass-fill` + `.bd-glass` / `.bd-glass-dense` | 透明塑料 | `.bd-plastic` |
| 橡胶 | `.bd-rubber` | 液体 | `.bd-liquid` |
| 蜡 | `.bd-wax` | 只要墨线不填色 | `.bd-ink` |

3. 重复出现的零件用部件函数，不要自己画：

| 函数 | 画什么 |
| --- | --- |
| `knob(parent, x, y, r, kind)` | 接线柱旋钮，`kind` 为 `'pos'`（红）、`'neg'`（黑）、`'off'`（灰），不写为黄铜；返回 `[x, y]` |
| `shine(parent, d, w)` | 每件器材唯一的一道白色高光，`d` 是路径，画在左上方 |
| `rod(parent, x0, y0, x1, y1, w, cls)` | 杆子、支柱，`cls` 为 `'bd-iron'`、`'bd-metal'`、`'bd-steel'` |
| `metalWire(parent, d, w)` | 挂钩、拉环、弹簧这类金属丝 |
| `art(parent, name, x, y, { scale, flip })` | 摆一个现成外形，返回 `{ anchors, front() }` |
| `callouts(parent, items, box, opts)` | 结构名称：`items` 为 `[{ name, at: [x, y], side }]`（`side` 可单独指定放哪侧），名称分在 `box` 两侧，引线不交叉、名称不重叠；`opts` 有 `side`、`highlight`、`hidden`（空白框，识图填空）、`elbow`（引线横平竖直，教材画法）；返回 `{ 名称: 标注组 }`。图片上标注时 `box` 取图片范围 |

4. 每件只画一处高光；不用模糊阴影；文字和刻度数字用代码画。
5. 火焰、光晕这类一直轻轻动的部分加类 `bd-flicker` / `bd-flicker-fast` / `bd-glow-pulse`。表示数值的部分不加循环动效，指针这类换示数时由器材函数过渡。

现有外形（`art()` 的 name）：

- 电学：`meter`、`meter-small`、`battery-cell`、`knife-switch`、`resistor`、`rheostat`、`bulb`、`post-red`、`post-silver`（滚花接线柱，竖立，原点是颈部，导线接在这里）、`electroscope`、`energy-meter`、`galvanometer`、`joule-box`、`joule-tube`、`joule-board`、`house-meter`、`house-main`、`house-fuse`、`house-plate`、`house-socket2`、`house-socket3`、`house-switch`、`house-lamp`
- 电与磁：`magnet-bar`（条形磁体，320×68，N 朝右）、`magnet-horseshoe`（蹄形磁体，开口朝右、N 在上臂）、`em-nail`（铁钉，钉帽在上）、`em-clip`（曲别针）
- 化学：`flask`、`beaker`、`test-tube`、`cylinder-foot`、`gas-bottle`、`thermometer`、`dropper`、`alcohol-lamp`、`alcohol-lamp-cap`、`alcohol-flame`、`iron-stand`、`iron-clamp`、`iron-ring`、`iron-gauze`
- 力学：`stopwatch`、`balance`、`balance-beam`、`balance-pan`、`weight`、`lever-stand`、`pulley-axle`、`trolley`、`spring-scale-ring`
- 光学、数学：`candle-top`、`flame`、`flame-image`、`eye`、`holder`、`holder-sleeve`、`bench-foot`、`screen-clamp`、`compass-head`
- 热学、声学、测量：`boil-lid`、`engine-block`、`engine-case`、`engine-plug`、`engine-injector`、`tuning-fork-box`、`rubber-hammer`、`weight-box`
- 生物：`microscope`、`microscope-tube`、`microscope-objective-low`、`microscope-objective-high`、`microscope-mirror-flat`、`microscope-mirror-concave`、`cell-plant`、`cell-animal`、`heart`、`respiratory`、`alveolus`、`flower`、`seed-bean`、`seed-corn`、`seed-corn-iodine`、`leaf`、`stoma`、`digestive`、`urinary`、`eyeball`、`ear`、`neuron`、`reflex`、`joint`、`arm`、`fish`、`bird`、`eco-*`（食物链生物）、`brain-section`、`brain-cortex`、`nn-body`、`nervous`、`endocrine`；生物材质类 `.bd-bio-*`（另有 `.bd-nn-*`；家鸽、鱼、青蛙和食物链小图的材质类是 `.bd-rba-*`，颜色类 `.bd-rba-f-*`，管子颜色 `.bd-rba-s-*`），高亮光圈 `.bd-bio-focus`、点错 `.bd-bio-alert`

## 目录

函数表按学科分文件：[物理](subjects/physics.md)（electric.js、electric-home.js、magnet.js、mechanics.js、measure.js、optics.js、optics-lab.js、heat.js、sound.js）、[化学](subjects/chemistry.md)（lab.js、chem.js、chem-lab.js、chem-exp.js）、[生物](subjects/biology.md)（biology.js、bio-cell.js、bio-plant.js、bio-body.js、bio-blood.js、bio-neuro.js、bio-animal.js）、[地理](subjects/geography.md)（geo.js，历史的地图和时间轴也用它；geo-map.js、geo-chart.js、earth.js、atmos.js、ocean.js、landform.js）、[数学](subjects/math.md)（math.js、geometry.js）。

页面变量和函数另取名字，避开组件的 `fit`、`handle`、`pin`、`reading` 和器材的 `ray`、`lens`、`spring`、`wire`、`symbol`、`route`、`globe`、`timeAxis`、`circulation`、`axes`、`plot`、`mark`、`area`、`snap`、`rng`、`engine`、`incline`、`waveform`、`strata`、`plateBoundary`、`riverValley`、`altitudeZones` 等，同名会覆盖它们。角度：数学工具和光学按逆时针为正，力学和化学按 SVG 方向（顺时针为正，右端向下）。
