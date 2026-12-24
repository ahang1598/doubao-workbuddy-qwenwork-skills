# 化学

化学页用到的实验室器材、实验装置、微粒函数，以及从中摘出的常见写法。页面从外壳写起，这里只写实验区里的部分。

## 器材

### lab.js：热学与化学实验室

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `thermometer` | 温度计 | 玻璃泡中心 | `min`，`max`，`minor`，`major`，`value`，`height` | `y(t)`，`over`，`under` |
| `beaker` | 烧杯（刻度约值） | 杯底中心 | `capacity`（250），`volume`，`step`，`liquidCls` | `surface`，`rim`，`over` |
| `cylinder` | 量筒：10 mL 分度 0.2，50 / 100 mL 分度 1 | 底座底面中心 | `capacity`，`volume`，`meniscus` 'concave' / 'convex'，`height` | `reading`（读数线），`surface`，`over` |
| `testTube` | 试管 | 管口中心 | `length`，`angle`，`fill`（0…1） | `bottom`，`mouth`，`surface`，`over` |
| `flask` | 锥形瓶 | 瓶底中心 | `capacity`，`volume` | `mouth`，`surface`，`over` |
| `alcoholLamp` | 酒精灯，外焰 / 内焰 / 焰心 | 灯座底面中心 | `lit`，`fuel`（0…1，宜在 1/4…2/3） | `flameTop`，`outerFlame`，`innerFlame`，`flameCore`，`wick`，`over`，`under` |
| `ironStand` | 铁架台、铁夹、铁圈、陶土网 | 底座底面中心 | `height`，`clampY`，`ringY`，`gauze` | `rodTop`，`clamp`，`ring` |
| `dropper` | 胶头滴管 | 尖嘴 | `angle`，`drop` | `bulb` |
| `gasBottle` | 集气瓶 | 瓶底中心 | `covered`，`fill`，`inverted` | `mouth` |

液体默认 `bd-liquid`，指示剂变色时传 `liquidCls`。实验室温度计 −20…110 °C 刻度很密，演示读数时取用到的一段。

### chem.js：化学微粒

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `atom` | 原子（着色球，球内写元素符号） | 球心 | `el`，`scale`，`label`（名称，写在球下方） | `box`，`r`，`atoms` |
| `molecule` | 分子（空间填充模型） | 原子外接矩形中心 | `formula`（H2、O2、N2、Cl2、CO、HCl、CO2、H2O、H2S、SO2、SO3、NO2、NH3、CH4、H2O2、P2O5；单原子写元素符号），`scale`，`label` | `box`，`atoms`，`counts` |
| `atomShells` | 原子结构示意图（教材画法：圆圈写 +Z，弧线是电子层，弧上是电子数） | 原子核圆心 | `Z`（1…20），`gain`（得电子为正、失电子为负；稀有气体不为 0 时报错），`outer`（最外层用焦点色），`label` | `shells`，`electrons`，`charge`，`symbol`（'O2-'，交给 `chem()`），`name`，`outer`，`stable`，`over`，`box` |
| `reactionBoxes` | 反应前、反应中、反应后三格 | 整组左上角 | `equation`（'4P + 5O2 ={点燃} 2P2O5'），`before`（反应前个数，如 `{ P: 4, O2: 6 }`，默认按计量数），`stage`（0…2，没到的格画虚线空格），`width`，`height` | `before`、`after`（各元素原子数），`conserved`，`reactions`，`products`，`leftovers`，`boxes`，`box` |

- **数由函数算，页面只读返回值**：`atomShells` 按 2、8、8、2 填电子，离子的电子数是 Z + gain；`reactionBoxes` 按反应次数 N = min(个数 ÷ 计量数) 算生成物和剩余物，反应中只拆参加反应的分子，剩余分子原样留着。读数、讲解、离子符号都用返回值，不另写一份。
- **同一种原子同色同大小**：颜色是 `base.css` 的元素色 `--el-*`，半径按共价半径换算，不传 `r`。球装不下 L4 的符号时，`atom` 把符号写在球下方，`molecule` 在分子下方写化学式，`reactionBoxes` 在底部加图例。
- `reactionBoxes` 每格窄于 260 时自动竖排（讲解打开、4:3）。方程式没配平时 `conserved` 为假，反应后的格子描红，页面在读数里提示。签名照器材约定写成 `(parent, x, y, opts)`，`(x, y)` 是整组左上角。
- 化学式、离子符号、方程式一律用 `chem()` / `chemText()`（见 [组件](../components.md)「0 外壳」），不手写 `<sub>`。
- 离子化合物（NaCl）不是分子，不用 `molecule` 画；晶格、离子溶液目录里没有，按 [视觉规范](../design-system.md)「6 图形」自画并写模型说明。
- 元素色、半径换算和分子摆法取自 PhET nitroglycerin（MIT），许可声明在 `chem.js` 文件头。原子结构示意图已对照人教版九年级上册图 3-11、3-12：粉色圆圈写 +Z，右侧弧线，电子数写在弧线断开处。

化学微观页分宏观、微观、符号三层，第 1 步只给反应前、让学生想一想，第 2 步起揭示反应后并写出方程式，写法见下文「宏观、微观、符号三层对照」。

### chem-lab.js：化学实验装置

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `stopperTube` | 带导管的橡胶塞（单孔 / 双孔，胶皮管接头、弹簧夹、尖嘴管） | 容器口中心（接 testTube、flask、gasBottle 的 mouth） | `vessel` 'tube' / 'flask' / 'bottle'，`lip`，`angle`，`holes`，`path`（塞子外的导管折线），`inner`，`tip` 'plain' / 'jet'，`hose`（0…1），`clamp` 'open' / 'closed' | `top`，`holes`，`inner`，`end` |
| `trough` | 水槽（排水集气） | 槽底外沿中心 | `width`（440），`height`（200），`water`，`defer`（先画水，倒立瓶画完再调 front()） | `surface`，`floor`，`rim`，`left`，`right`，`front` |
| `gasSetup` | 气体制取装置：发生装置 × 收集装置，导管自动连接 | 发生装置下的桌面（铁架台底座中心或锥形瓶底中心） | `generator` 'solid-heat' / 'solid-liquid-tube' / 'solid-liquid-flask'，`collector` 'water' / 'up' / 'down' / 'limewater'，`progress`（0…1），`cotton`，`solid` 'marble' / 'zinc'，`errors`（'mouthUp'、'tubeDeep'、'noSeal'、'tubeShort'），`labels`，`highlight`，`hidden`，`bench` | `outlet`，`tubeEnd`，`mouth`，`flame`，`faults`，`box` |
| `airtightCheck` | 连接仪器、检查装置气密性（四步） | 试管正下方的桌面 | `step`（0…3），`hand` 'hold' / 'release'，`leak` | `tubeEnd`，`surface`，`column`，`grip` |
| `testTubeHolder` | 试管夹夹试管（夹在离管口 1/3 处） | 试管底最外点（接 alcoholLamp 的 outerFlame 或 flameCore） | `angle`（45），`length`，`clampAt`，`fill`，`liquidCls` | `grip`，`clamp`，`mouth`，`bottom`，`surface`，`over` |
| `crucibleTongs` | 坩埚钳 | 钳尖 | `angle`，`open`，`holding` 'charcoal' / 'charcoal-red' / 'charcoal-burning' | `tip`，`grip`，`pivot` |
| `splint` | 木条：燃着 / 带火星 / 熄灭 | 点燃的一端 | `state` 'burning' / 'glowing' / 'out'，`angle`（60），`length` | `tip`，`end`，`flameTop` |

chem-lab.js 调用 lab.js 的试管、锥形瓶、集气瓶、烧杯、酒精灯和铁架台。inline.py 会自动补上 lab.js。gasSetup 的仪器名称全部标出时，个别引线会横穿仪器，只标要讲的几个。

### chem-exp.js：化学实验装置

整套教材实验装置，调用 lab.js、mechanics.js 的器材，inline.py 自动带上。

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `filterSetup` | 过滤：铁架台、漏斗与滤纸、玻璃棒引流、倾倒的烧杯、接滤液的烧杯；`fold` 画过滤器准备 Ⅰ…Ⅳ | 铁架台底座底面中心（`fold` 时是图形中心） | `pour`（0…1），`errors`（'loose'、'high'、'noRod'、'stem'），`fold`（0…3），`labels`，`highlight`，`hidden` | `mouth`，`tip`，`rodTip`，`spout`，`surface`，`turbid`；`fold` 时 `center` |
| `pourLiquid` | 倾倒液体：细口瓶紧挨试管口、标签朝手心、瓶塞倒放 | 试管口中心 | `angle`（瓶底抬起，默认 15），`pour`（0…1），`errors`（'stopperUp'、'labelOut'、'gap'），`labels`，`highlight`，`hidden` | `mouth`，`lip`，`surface`，`stopper`，`bottom` |
| `oxygenContentSetup` | 测定空气里氧气的含量：集气瓶 5 等份、红磷燃烧、弹簧夹、烧杯 | 集气瓶瓶底中心（烧杯在右） | `stage`（0 点燃前、1 燃烧、2 冷却、3 打开弹簧夹），`inflow`，`phosphorus`，`leak`，`early`，`labels`，`highlight`，`hidden` | `mouth`，`surface`，`marks`，`inflow`，`clip`，`spoon`，`beaker` |
| `conservationSetup` | 质量守恒：托盘天平左盘放反应装置（缩到 0.6）、右盘放砝码 | 天平底座底边中点 | `setup`（'P-balloon'、'Fe-CuSO4'、'HCl-Na2CO3'、'Mg'），`stage`（0…2），`closed`，`delta`（左盘减右盘，克），`rider`，`labels`，`highlight`，`hidden` | `delta`，`tilt`，`balanced`，`leftPan`，`rightPan`，`top`，`balloon` |
| `electrolyzer` | 电解水：霍夫曼式电解器（负极在左）、刻度 0…10 mL、活塞、直流电源，燃着的木条检验 | 铁架台底座底面中心（中间管的横坐标） | `t`（0…1，负极气体 0…10 mL，正极是一半），`powered`，`test`（'none'、'neg'、'pos'），`labels`，`highlight`，`hidden` | `negTip`，`posTip`，`negGas`，`posGas`，`negSurface`，`posSurface`，`supply` |
| `combustionCondition` | 燃烧的条件：热水、薄铜片、白磷与红磷、通氧气（'phosphorus'）；三脚架、薄铜片、乒乓球碎片与滤纸碎片、酒精灯（'copper-plate'） | 烧杯底中心 / 酒精灯底面中心 | `variant`，`oxygen`，`heat`（0…1），`burning`（名称数组），`labels`，`highlight`，`hidden` | `burning`（名称 → 是否燃烧），各物体位置，`plate`，`flame` |

## 写法

### 宏观、微观、符号三层对照

适合：学生要把实验现象和微粒的变化对上，再用化学方程式表示同一个过程。

```js
// 每个反应：方程式（按计量数）、文字表达式、实验现象。产物、剩余物和原子个数由 reactionBoxes 算出。
var REACTIONS = [
  { name: '电解水', eq: '2H2O ={通电} 2H2↑ + O2↑', words: '水 ={通电} 氢气 + 氧气', seen: ['负、正极气体体积比约 2∶1', '负极气体燃烧，淡蓝色火焰', '正极气体使带火星木条复燃'] },
  // …
];
// stage 0 反应前 / 1 反应中 / 2 反应后；symbol 符号层是否已出现（第 2 步起）；step 当前步骤，默认 0。
var INIT = { reaction: 0, stage: 0, symbol: false, step: 0 };
var state = JSON.parse(JSON.stringify(INIT));
var atoms = coverable($('r-atoms').closest('.bd-reading'));   // 「原子个数」由老师点开

function draw() {
  scene.textContent = '';
  var R = REACTIONS[state.reaction], a = fit(svg, [0, 0, 1, 1], { yUp: false, pad: 0 }).area, PAD = 40;
  // 左栏宏观（实验区够宽时），右边微观三格，三格下方先留出符号层的位置，出现时画面不跳。
  var macro = a.w >= 1300, MW = 380, x0 = a.x + PAD + (macro ? MW + 48 : 0), x1 = a.x + a.w - PAD, SYM = 176;
  var avail = a.h - 2 * PAD - 48, H = Math.min(560, avail - SYM), y0 = a.y + PAD + (avail - H - SYM) / 2;
  var r = reactionBoxes(scene, x0, y0, { equation: R.eq, stage: state.stage, width: x1 - x0, height: H });
  if (macro) drawMacro(R, a.x + PAD + MW / 2, y0, r.boxes[2][3]);   // 装置底边对齐最后一格的底边
  if (state.symbol) {
    var sy = r.box[3] + 80, cx = (x0 + x1) / 2;
    var eq = chemText(scene, cx, sy, R.eq, { 'text-anchor': 'middle', 'class': 'bd-heading bd-chem' });
    if (state.step === 1) eq.classList.add('bd-focus-in');   // 符号层第一次出现时由淡到实
    chemText(scene, cx, sy + 80, R.words, { 'text-anchor': 'middle' });
  }
  // 读数只用 reactionBoxes 的返回值；到反应后才揭晓
  var done = state.stage === 2, prod = Object.keys(r.products).filter(function (f) { return r.products[f]; });
  $('r-product').innerHTML = done ? prod.map(function (f) { return chem((r.products[f] > 1 ? r.products[f] : '') + f); }).join('、') : '？';
  $('r-atoms').textContent = !done ? '？' : r.conserved ? '不变' : '不守恒';
}

// 第 1 步只给反应前，学生先想；第 2 步揭示反应后并写出方程式；「原子个数」从第 2 步起遮住，学生数完由老师揭开。
stepper($('prev'), $('next'), $('hint'), [
  { hint: '水通电后，水分子会怎样变？' },
  { hint: '原子怎样重新组合？' },
  { hint: '数一数各格的原子个数' },
  { hint: '由两极气体看水的组成' },
], function (i) {
  state.step = i;
  state.symbol = i >= 1;
  if (i === 0 || i === 3) state.reaction = 0;   // 第 1 步和看两极气体的第 4 步回到电解水
  if (i === 0) state.stage = 0; else state.stage = 2;
  if (i === 1) atoms.classList.add('bd-covered');
  [['stage', state.stage], ['reaction', state.reaction]].forEach(function (g) {   // 切步改了 state，切换按钮跟着改
    [].forEach.call($(g[0]).querySelectorAll('button'), function (b, k) { b.setAttribute('aria-checked', k === g[1] ? 'true' : 'false'); });
  });
  draw();
});
toggles($('reaction'), function (i) { state.reaction = i; draw(); });
toggles($('stage'), function (i) { state.stage = i; draw(); });
```

- 产物、剩余物、原子个数和是否守恒都读 `reactionBoxes` 的返回值，页面不另算一份，换反应只改 `REACTIONS`。
- 符号层的位置在 `symbol` 为假时也先留出来（`SYM`），第 2 步写出方程式时，微观三格不会移动。
- 实验区不够宽时收起宏观栏（`macro`），微观三格优先。
- 切步回调里改了 `stage`、`reaction`，要同步改互斥切换按钮的 `aria-checked`，否则控件行和画面对不上。

### 装置随反应进程一起变

适合：同一个反应的宏观装置，要和反应前、中、后的微观图同步变化（气体变多、出现气泡、木条复燃）。

```js
// 电解水：水槽里倒立两支盛满水的试管，接直流电源。负极（左）气体体积是正极（右）的 2 倍。
function drawElectrolysis(cx, base) {
  var TW = 160, tb = base - 120, tt = base - 270, ws = base - 240, mouth = base - 150, L = 280, r = 22;
  var gas = [0, 0.5, 1][state.stage] * 160;   // 负极气柱高度，随 stage 变；正极是它的一半
  var trough = [[cx - TW, tt], [cx - TW, tb - 16], [cx - TW + 16, tb], [cx + TW - 16, tb], [cx + TW, tb - 16], [cx + TW, tt]];
  svgEl(scene, 'path', { d: labPath(trough) }, 'bd-glass-fill');
  labLiquid(scene, trough, ws, 'bd-liquid', false);
  svgEl(scene, 'path', { d: labPath(trough) }, 'bd-glass');
  // … 直流电源和导线
  [{ x: cx - 64, sign: '负极', k: 2 }, { x: cx + 64, sign: '正极', k: 1 }].forEach(function (e, i) {
    rod(scene, e.x, tb, e.x, mouth - 40, 8, 'bd-metal');
    var top = mouth - L, inner = [[e.x + r, mouth]];   // 倒立试管的内壁轮廓
    for (var k = 0; k <= 12; k++) { var a = Math.PI * k / 12; inner.push([e.x + r * Math.cos(a), top + r - r * Math.sin(a)]); }
    inner.push([e.x - r, mouth]);
    labLiquid(scene, inner, top + gas / e.k, 'bd-liquid', false);   // 管顶是气体，气柱以下是水
    testTube(scene, e.x, mouth, { length: L, angle: 180 });
    if (state.stage === 1) [0, 1, 2].slice(0, e.k + 1).forEach(function (j) {   // 反应中电极上冒气泡，负极多
      svgEl(scene, 'circle', { cx: e.x + (j % 2 ? 6 : -6), cy: mouth - 64 - j * 34, r: 6 }, 'bd-glass');
    });
    svgEl(scene, 'text', { x: e.x + (i ? 1 : -1) * 34, y: tb + 40, 'text-anchor': i ? 'start' : 'end' }, 'bd-label', e.sign);
  });
}
```

- `testTube` 的 `fill` 按管口朝上算液面，画不了倒立、盛满水的试管：倒立时 `fill` 不传，管内的水用 `labLiquid` 按内壁轮廓自画，再盖上 `testTube`。
- 气体体积比来自反应本身（电解水负极 : 正极 = 2 : 1），气柱高度写成同一个量的倍数，不分别估。
- 装置是简化示意（不是霍夫曼电解器）时，在左下角说明里写明。
