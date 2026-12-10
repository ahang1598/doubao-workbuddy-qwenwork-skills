---
name: doubao-rta-visualization
description: 当回答需要内嵌可视化或展示图文混排结果时使用。适合数据图表、流程架构、关系图解、时间线、算法演示、参数交互和二维动画等场景。统一通过 HTML renderer 使用 HTML、SVG、Canvas 2D 和 ECharts，提供手机端、PC 端及基础风格规范；直接内嵌展示，不交付 HTML 文件。
---

# 可视化能力使用手册

本手册仅约定宿主契约、视觉规范、绘图约束和必要示例，不复述 HTML、SVG、Canvas、ECharts 基础知识。

## 绘图技术与适用场景

| HTML 内嵌技术 | 适用场景 |
| --- | --- |
| HTML/CSS 与 SVG | 图文排版、流程架构、关系与时间线、精确几何、算法步进 |
| Canvas 2D | 运动轨迹、波形传播、连续形变、动态几何 |
| ECharts | 趋势、排行、占比、分布、相关性、热力、层级、流向和多指标数据图表 |

**数据图表通过 HTML 内嵌 ECharts 实现**，不使用 SVG 或 Canvas 手写常规统计图；各种技术可在同一 HTML 中组合。

**交易价格默认用 K 线**：用户要求“看股价”“股价走势”或股票、指数、外汇、加密资产等交易价格的波动变化，且未指定图形时，默认用 HTML + ECharts 的 `candlestick`。周期按用户请求和真实行情数据确定；只有收盘价/最新价时先获取 OHLC，无法获取则说明限制并用折线或数值，不补造 K 线。用户指定折线、分时或比较图时尊重其要求；利率、基金净值、收益率等非 OHLC 指标不机械套 K 线。

## 宿主与输出契约

- **唯一交付方式是完整的 `html type="renderer"` 代码块，直接内嵌展示，不创建、落盘或交付 HTML 文件、附件、下载链接，不用 `present_files` 代替 renderer。** 工具辅助计算也不意味着先写 HTML 文件；明确的文件交付另属本手册之外的任务。
- 围栏独占一行、标记区分大小写；不输出裸 HTML、普通 html、独立 svg/canvas-2d/echarts 块。SVG、Canvas 和 ECharts option 都在 HTML 内；文中 JS 片段不能单独交付。语音/展示分区遵循当前 SP，要求时以 `<Render type="markdown">...</Render>` 包装完整代码块。
- 文档以 `<html style="margin:0;padding:0;">` 开始，包含 charset meta、非空且唯一的 `<title>`、内容根；此宿主不使用 DOCTYPE、显式 head/body/TEXT。CSS 写在元素 style 中。
- 页面自行管理尺寸、时间、交互和清理；不臆造宿主 draw、时间、主题、卸载回调或库版本。不提供地图、生图、专用原图标注接口；用户风格可覆盖视觉建议，不能改写宿主契约。
- ID 在页面内唯一，脚本只引用本页面状态和已加载依赖；在内容挂载后执行，不等待可能已发生的 DOMContentLoaded。运行失败保留静态内容或提示，不将用户输入直接拼入 innerHTML。

## 统一视觉与布局规范

以下默认值统一适用于四种技术；用户风格/品牌要求优先，仍需可读、可操作且不越界。

### 背景与颜色

- 全宽内容根显式设置 `background:#FFFFFF;color:#1A1B1C`，覆盖标题、绘图区和自身留白；透明绘图区显示根底色，clearRect 不会设置背景。主题未知仍用白底，不根据宽度猜主题；用户明确指定深色/透明时同步调整。不能修改或越界遮盖宿主外层卡片、边距和工具栏。
- 关键文字与背景建议至少 4.5:1 对比度；辅助信息不弱化成难辨小字。同一对象、系列或状态保持一致编码，不只靠颜色区分。
- 中性结构配必要强调，同一模块主强调色通常不超过一个；同类元素不逐个换色。多系列可用分类色，状态色按语义使用，不禁某个色相，不强制暖色或单色。

其余色值为建议，深色/自定义主题同步调整。

| 用途 | 建议值 |
| --- | --- |
| 主文本 | `#1A1B1C` |
| 次文本 | `#5F6670` |
| 分隔线 | `#E4E3DD` |
| 浅色内容背景 | `#FFFFFF` |
| 主强调 | `#4F6B9A` |
| 成功 | `#35705A` |
| 警告 | `#9A6A2F` |
| 错误 | `#A14E50` |

### 字体与文字层级

根继承宿主字体或使用明确的系统无衬线回退，控件显式继承字体；同一页面使用一致字体族。字号/行高参考 Tailwind 默认 text-base=16/24、text-sm=14/20、text-lg=18/28（以16px根字号换算），只借用数值，不加载 Tailwind 或使用未提供的类名；不按视口宽度连续缩放字号。

| 用途 | 字号/字重 | 行高与间距 |
| --- | --- | --- |
| 整图标题，图外 HTML | 18px / 600 | 行高28px，下方12px |
| 分组或局部标题 | 16px / 600 | 行高24px，下方8px |
| 正文、控件文字 | 16px / 400 | 行高24px，段落间8px |
| 来源、辅助说明 | 14px / 400 | 行高20px，与图形间8–12px |
| 图例、轴标签、图内标注、tooltip | 默认14px / 400 | 多行按20px间距，保留完整文字框 |

- 整图标题默认放在图外 HTML，与内容左边界对齐；已有图外标题时不重复设置 ECharts title 或画入 Canvas/SVG。局部视图标题按需保留，`<title>` 是文档元信息，不代替可见标题，也不算重复的画内标题。
- 长标题自然换行，日期、周期、单位等可拆到辅助行；不靠持续缩小字号塞进一行。标题和来源不得被固定高度裁切，字重用于层级，不将全部文字加粗。
- 空间不足优先换行、重排、抽稀刻度或外置标注；仅次要密集标签可降到12px，不默认使用10–11px。关键名称、读数和操作文字保持上述默认值；扩大文字后同步留出组件空间。
- 字号表指最终显示的 CSS px。SVG 的字号与线宽受 viewBox/组变换缩放，写 px 也不固定屏幕大小；按最终比例核对可读性，空间不足时重排或外置标注，不靠整体缩小容纳长字。

### 内容布局与间距

- 内容根 `width:100%;box-sizing:border-box;height:auto;padding:16px;font-family:inherit;font-size:16px;line-height:1.5`，窄容器可用12px内边距。根不用固定大高度、height:100%、100vh/min-height:100vh；局部绘图区可有明确高度或比例。宿主边距不替代内容内边距。
- 标题 `margin:0 0 12px`、正文 `margin:0 0 8px`、来源 `margin:8px 0 0`，长标题换行后自然增高，不机械固定模块高度。
- 列表、控件组和并列项用8px左右 gap，较大分组用16px；同一间隔由一个 gap 或一侧 margin 管理。显式设置 p/h/button/ul 等的字号、字重、行高、margin/padding，避免浏览器默认样式叠加。
- 标题、正文、图形和控件按共同边界/网格对齐，重复项间距、线条与控件风格一致；允许有意义的非对称，不随机偏移。固定格式元素尺寸稳定，数值更新不挤动布局，文字可换行，连线/锚点随布局更新。
- 标题、图例、绘图区和控件分区；长说明放图外，不靠缩小字号或无用途留白解决拥挤。ECharts 组件留位见专项约束。
- 用留白、分组和轻分隔表达结构，不默认等大卡片、每段套盒或嵌套装饰容器；确需卡片/控件圆角时建议4–8px。标签、控件、行距与留白不挤压主体或裁字。
- 比较数值对齐、格式稳定，数值与短单位同组呈现；动态读数保留稳定宽度。

### 手机/PC 适配

| 项目 | 手机端 | PC 端 |
| --- | --- | --- |
| HTML 文字 | 正文/控件16px、辅助14px | 同左，不因PC内容密集默认减小字号 |
| 操作 | click/tap 可用，触控目标至少44×44 CSS px，必要信息不依赖 hover | hover 仅补充信息，必要操作与内容仍有点击/键盘入口 |
| 图内文字 | 图例/轴标签/tooltip默认14px，次要密集标签最低12px | 同左，按实际画幅重排 |

- 按实际内容区而非整屏布局，不固定历史宿主尺寸，不据宽度猜设备或 DPR；宽而矮的容器也要适配。窄屏多列换行/堆叠，密集标签缩名、编号或提供详情，必要内容不靠缩小到不可读来容纳。

### 装饰与交互状态

- 默认无阴影、少装饰，不用 `box-shadow`、`filter:drop-shadow()`、装饰性光斑或径向渐变制造浮起效果；重点通过字号、线条、分组和语义色表达。用户明确指定风格时可调整。
- 控件状态可区分、反馈及时，保留键盘/focus、字段 label 和图标按钮 aria-label；普通内容不伪装成按钮，图标使用已有可用资源，不强制换库。
- 微交互优先用局部 `transform/opacity`，不因宽高、间距或读数更新推挤布局，不要求每个元素运动或靠动画显示焦点；装饰变换不改变坐标含义。动画时间、暂停/重置与减少动态偏好见下文共用约束。

### 各技术的样式应用

| 技术 | 应用方式 |
| --- | --- |
| HTML | 根和控件继承字体，数值可用 tabular-nums |
| SVG | 文字不按 HTML 自动换行，需显式分行定位；`currentColor` 来自内容根，`non-scaling-stroke` 只保持描边、不保持文字大小 |
| Canvas | 字体不自动继承 CSS；从内容根/画布读取实际 fontFamily 设置 ctx.font，字号为 CSS 逻辑像素、不重复乘 DPR，CSS 行高不能直接用于绘图 |
| ECharts | 用 `getComputedStyle(root).fontFamily` 设置 `textStyle.fontFamily`；字号/字重写入 textStyle、axisLabel或label，不放到任意组件顶层。option 配色与页面协调，绘图区可透明显示根底色；折线约2px |

### 数学公式

简单公式用 Unicode、HTML 上下标或 SVG；复杂公式可放图外 DOM，MathJax 仅在宿主实际提供或允许加载时使用。动态文字更新不自动触发 LaTeX 重排；Canvas/ECharts richText 不解析 HTML/LaTeX，不把公式库当成绘图 API。

## 共用绘图约束

SVG、Canvas 及手工定位的 HTML 图形共用以下几何与布局约束；ECharts 也需完整留位，但由 option 管理组件，不用几何映射改写数据尺度。

### 计算辅助与语言边界

- 复杂坐标、交点、投影、复数、特殊函数或批量采样，可通过 Bash 调用 Python 先计算并核对，再将结果用于绘图。使用环境中实际可用的解释器与库：复数可用 complex/cmath，特殊函数可用已安装的 mpmath 等；不假定依赖已存在。简单计算可直接使用确定公式或 calculator。
- 将计算结果转为有限数值数组或 JSON，复数拆为实部/虚部；静态曲线可直接嵌入采样结果，避免在页面中重写未经验证的数值算法。交互参数变化时需同步更新对应数据或采用已核对的计算方法；工具报错、未求值或只格式化手写常数不算验证成功。
- JavaScript 没有内置复数类型或 `1i` 字面量，Math 函数不直接支持复数；Python 的 `1j`、Wolfram 的 `I` 也不能直接移入 JS。页面需要复数运算时，使用实部/虚部分量或实际加载的复数库。复杂脚本可通过 Bash 中可用的 JS 运行时检查最终代码语法；同一脚本内的 try/catch 无法捕获自身解析错误，语法通过也不代表数值或渲染正确。
- 辅助计算可在内存中执行，只返回绘图所需结果，无需创建 HTML 文件；最终仍通过内嵌 renderer 展示。

### 几何关系

- 涉及垂直、平行、相切、等长、共线、共圆或面积关系时，从自由变量求解派生点；图形、连接端点和标注锚点共用结果，不手写互不关联的近似坐标。交互只改变自由变量；不移动个别顶点凑入画幅而破坏关系。
- 按实际构造核对声称的关系与面积，使用与尺度相适应的浮点容差，处理零长度、平行/近乎平行及其他退化状态。“示意”不允许错误关系；精确平面几何不以斜投影冒充保角、保长。
- 沿边构造正方形时，垂直向量还需与原边等长，外侧由顶点绕序/所在侧确定，不能只凭正负号猜方向；不能稳定维持动态关系时用正确的静态图。

### 范围、映射与标注

**外层自适应，内部使用统一的逻辑画布。** 外层可用百分比宽度，绘图区具有明确逻辑宽高或宽高比；百分比高度须有明确父高度。SVG 优先采用接近预期显示尺寸的坐标尺度，配合 `width:100%;height:auto` 和等比 viewBox；数学模型可保留原单位，统一映射到绘图坐标，避免小尺度模型坐标与像素字号、线宽混用。逻辑画布尺寸按内容确定，不套固定模板；自适应本身不会纠正坐标或裁剪。

- 边界包含最终显示位置：先应用旋转、投影及组合 transform，再求所有对象的范围；圆/椭圆计入半径，曲线用实际路径范围或保守的控制点范围。动画使用整个有效运动区间的边界，不只取首帧；不能把采样几帧当成完整极值证明。
- 绘图区 W/H 来自实际 SVG/Canvas 的 CSS 尺寸，不是屏幕、内容根或 DPR 缓冲区。测得0或非有限尺寸时暂不绘制，等挂载/尺寸变化再计算；布局确实放不下时重排、改比例或分视图，不静默裁剪。
- 模型到绘图区采用统一等比映射：`s=min((W-2p)/(maxX-minX),(H-2p)/(maxY-minY))`，`tx=(W-s*(maxX-minX))/2-s*minX`，ty同理；点为 `(tx+s*x,ty+s*y)`。退化边界先扩大，不能除以零；统一 y 轴方向，图形、连接端点和标签锚点共用映射。SVG 可预先计算逻辑画布坐标，再由 viewBox 整体适配，不能对已映射的点重复换算。
- 范围还需包含描边、箭头、完整文字框与边缘留白；放不下时调整映射、画幅或布局，不以 overflow:visible 掩盖错误。标签位置由关联锚点派生，保持文字正向也须同步位置变换；组外或 HTML 标签需换算到所在坐标系，再测量、偏移避让，不能另写一套无关坐标。
- 图内只保留名称、符号、公式、刻度、单位、读数与短状态，讲解、整图标题和总结放图外，删说明后回收留白；文字本身是演示对象时例外。
- 容器变化后，SVG 按 viewBox 等比显示并在文字不可读时重排，Canvas 按实际 CSS 宽高重新映射、重画，ECharts resize；不能只改变缓冲区或沿用失效的位置缓存。多视图各用局部范围、共享对象状态，比较尺度一致或明确差异。
- 有测量/预览工具时检查窄屏、宽而矮的容器、交互极值、退化与结束状态；数值正确不能证明没有重叠。工具辅助不创建 HTML 交付文件，未实际执行检查不声称验证通过。

### 动画与生命周期

- `requestAnimationFrame` 的时间戳用于计算经过的时间，演示时间由页面累加；暂停时冻结，继续时不计入暂停时长，重置时归零。不要直接把绝对时间戳作为演示时间。静态图只需首次及尺寸/参数变化时重画，不持续调度。
- 位置、轨迹和读数共享状态，采样与历史缓冲区有界，重置时一并清空；科学关系不靠帧数或视觉近似。动画提供图外暂停/继续、重置控件；`prefers-reduced-motion` 命中时默认静态首帧，允许主动播放并响应偏好变化。
- 尺寸监听优先用实际容器，`ResizeObserver` 不可用时回退窗口 resize；根移除时停止帧/定时器、断开 observer、移除监听并释放实例。没有宿主卸载接口时检测根移除，不臆造回调。

### SVG / Canvas 技术限制

| 技术 | 必须注意的差异 |
| --- | --- |
| SVG | viewBox 宽高为正，覆盖变换后的完整范围，不能沿用变换前范围；preserveAspectRatio:none 不用于保真几何。getBBox 须换算父组变换，不能直接当屏幕范围或认为自动包含描边/箭头。纯连线显式 fill="none" 避免闭合填色 |
| Canvas | CSS 显示尺寸与缓冲区像素不能混用，DPR 映射只建立一次；重设 width/height 清空画面与画笔状态，随后恢复并重画。局部变换不累积；画布不保留图形事件目标，命中坐标须转为 CSS 逻辑坐标。上下文与可选 API 先确认可用；逐帧完整重画，不靠残留像素代替业务轨迹 |

### SVG 响应式几何示例

模型 A=(0,0)、B=(3,0)、C=(0,4)，统一映射为 `(120+24*x,96+24*y)`，得到下方全部图形与标签坐标；面积读数仍用模型单位。完整构造在 x=[24,288]、y=[24,264]，逻辑画布312×288留出边距。这只是示例尺寸；显示宽208–312px时，21单位字号对应14–21px，更窄时重排或改图外标注。

````text
```html type="renderer"
<html style="margin:0;padding:0;">
<meta charset="utf-8">
<title>勾股定理</title>
<div id="pythagoras-svg" style="width:100%;box-sizing:border-box;height:auto;padding:16px;font-family:inherit;font-size:16px;line-height:1.5;background:#FFFFFF;color:#1A1B1C;">
  <div style="font-size:18px;font-weight:600;line-height:28px;margin:0 0 12px;">勾股定理：3² + 4² = 5²</div>
  <svg viewBox="0 0 312 288" preserveAspectRatio="xMidYMid meet" role="img" aria-label="3、4、5直角三角形，三边外侧正方形面积9、16、25" style="display:block;width:100%;max-width:312px;height:auto;">
    <g stroke-width="1.2">
      <polygon points="120,96 192,96 192,24 120,24" fill="#E8EDF5" stroke="#4F6B9A"/>
      <polygon points="192,96 120,192 216,264 288,168" fill="#F5E8E9" stroke="#A14E50"/>
      <polygon points="120,192 120,96 24,96 24,192" fill="#E6F2EC" stroke="#35705A"/>
      <polygon points="120,96 192,96 120,192" fill="#FFFFFF" stroke="#1A1B1C"/>
      <path d="M128,96 L128,104 L120,104" fill="none" stroke="#1A1B1C"/>
    </g>
    <g font-size="21" text-anchor="middle" dominant-baseline="central" fill="#1A1B1C">
      <text x="156" y="60">9</text>
      <text x="204" y="180">25</text>
      <text x="72" y="144">16</text>
    </g>
  </svg>
  <p style="margin:8px 0 0;">三边长为3、4、5，外侧正方形面积满足9 + 16 = 25。</p>
</div>
</html>
```
````

### Canvas 勾股定理示例

同一3、4、5构造的 Canvas 静态片段；canvas、实际 CSS width/height 由页面提供，尺寸变化后重绘。当前绕序使用 `(dy,-dx)` 作外侧正方形，改变绕序需重判方向；fitBounds 只拟合几何，复杂标签仍需另测文字框。

```js
var ctx = canvas.getContext('2d');
if (ctx && width > 0 && height > 0 && isFinite(width) && isFinite(height)) {
  function fitBounds(bounds, w, h, padding) {
    if (!Array.isArray(bounds) || bounds.length !== 4) return null;
    var values = bounds.concat([w, h, padding]);
    if (!values.every(function(v) { return typeof v === 'number' && isFinite(v); })) return null;
    var bw = bounds[2] - bounds[0], bh = bounds[3] - bounds[1];
    if (padding < 0 || bw <= 0 || bh <= 0 || w <= 2 * padding || h <= 2 * padding) return null;
    var s = Math.min((w - 2 * padding) / bw, (h - 2 * padding) / bh);
    return {
      scale:s,
      x:(w - bw * s) / 2 - bounds[0] * s,
      y:(h - bh * s) / 2 - bounds[1] * s
    };
  }
  var dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * dpr);
  canvas.height = Math.round(height * dpr);
  ctx.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
  ctx.clearRect(0, 0, width, height);
  var A = [0, 0], B = [3, 0], C = [0, 4];
  function square(a, b) {
    var nx = b[1] - a[1], ny = a[0] - b[0];
    return [a, b, [b[0] + nx, b[1] + ny], [a[0] + nx, a[1] + ny]];
  }
  var squares = [square(A, B), square(B, C), square(C, A)];
  var points = [].concat.apply([], squares);
  var xs = points.map(function(p) { return p[0]; });
  var ys = points.map(function(p) { return p[1]; });
  var minX = Math.min.apply(null, xs), maxX = Math.max.apply(null, xs);
  var minY = Math.min.apply(null, ys), maxY = Math.max.apply(null, ys);
  var margin = Math.min(16, width / 10, height / 10);
  var fit = fitBounds([minX, minY, maxX, maxY], width, height, margin);
  if (!fit) throw new Error('绘图区尺寸或模型边界无效');
  var scale = fit.scale, ox = fit.x, oy = fit.y;
  function polygon(vertices, fill, stroke) {
    ctx.beginPath();
    vertices.forEach(function(p, i) {
      if (i === 0) ctx.moveTo(ox + p[0] * scale, oy + p[1] * scale);
      else ctx.lineTo(ox + p[0] * scale, oy + p[1] * scale);
    });
    ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.stroke();
  }
  squares.forEach(function(vertices, i) {
    polygon(vertices, ['#E8EDF5', '#F5E8E9', '#E6F2EC'][i], ['#4F6B9A', '#A14E50', '#35705A'][i]);
    var x = (vertices[0][0] + vertices[2][0]) / 2;
    var y = (vertices[0][1] + vertices[2][1]) / 2;
    ctx.font = '16px ' + window.getComputedStyle(canvas).fontFamily;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = '#1A1B1C'; ctx.fillText(['9', '25', '16'][i], ox + x * scale, oy + y * scale);
  });
  polygon([A, B, C], '#FFFFFF', '#1A1B1C');
}
```

## ECharts 专项约束

### 加载与实例

- 复用宿主已提供的可用库；否则按示例先写外部 script src，再初始化，不加 async/defer 或动态加载标签。资源必须符合实际 renderer 执行机制并可访问；失败保留数据/提示，不切换多个 CDN 盲目重试。
- 容器有实际非零宽高，局部高度明确、父元素 min-width:0；可见后初始化，尺寸变化时 resize，根移除时 dispose。共用生命周期规则适用。
- 数据校验、转换和初始化都纳入可捕获的异常边界，不在 try/catch 前执行会抛错的校验。备用数据/提示默认可见，仅绘图成功后隐藏；失败时恢复备用内容并说明原因，不让图表与备用内容同时隐藏，也不删除校验或篡改数据来强行绘图。

### 数据与提示防错

- 缺值不补造，类目、日期及多维字段与数据对应；样式不追加为数据维度，多量纲明确轴与单位，不拉伸/截断轴制造趋势相似。
- K 线顺序必须为 `[open,close,lowest,highest]`，按字段映射，检查 `low <= min(open,close) <= max(open,close) <= high`；统一市场、时区、周期和复权口径，不为非交易日/缺失日复制前值。涨跌色按市场/用户惯例，提示标明 OHLC。
- 周/月 K 使用周期首个交易日开盘、最后交易日收盘、周期全部交易日最低/最高价；不能选代表交易日拼接成周期 K。周期未结束标明“截至日期”，缺少完整数据时获取对应周期行情或说明限制，不伪称完整周期。
- callback 为页面内函数而非源码字符串；formatter 参数先判空，按系列/字段取值，不依赖 params.option 或固定数组下标。HTML tooltip 内容可信或转义，richText 返回纯文本，不解析 HTML。
- 手机提示点击可用、不依赖 hover；`confine:true`，字体遵循统一规范。多系列有图例或直接标注，完整名称可查，不删数据来消除拥挤。
- Boxplot 明确须端与离群口径，Funnel 明确转化率分母；普通 bar 的 `[开始,结束]` 不自动成为区间条。geo/map/registerMap 不在支持范围。

### 组件留位

- `containLabel:true` 只处理轴标签，不自动避让表头、长轴名、数值标签或缩放控件；按组件实际范围设置 grid/series 区域。图外标题与来源不占 grid，图内 legend、visualMap、dataZoom 需独立留位。
- 非直角坐标图的中心、半径、节点、引线和标签也按剩余区域布局；圆弧/节点在范围内不代表文字完整。连续 visualMap 色带不能按小图标尺寸留位。
- 密集标签重排、缩名或提供详情，hideOverlap 不代替关键类别说明；option.media 按容器宽高适配，不当作设备检测，不复制固定桌面坐标或统一半径。

### ECharts 加载与绘图示例

完整 CDN 接入示例；宿主有库时省略外链 script。`@5` 不固定补丁版本，可替换为已验证资源；数据与尺寸不是固定模板。

````text
```html type="renderer"
<html style="margin:0;padding:0;">
<meta charset="utf-8">
<title>指标对比示例</title>
<div id="chart-example" style="width:100%;box-sizing:border-box;height:auto;min-width:0;padding:16px;font-family:inherit;font-size:16px;line-height:1.5;background:#FFFFFF;color:#1A1B1C;">
  <div style="font-size:18px;font-weight:600;line-height:28px;margin:0 0 12px;text-align:left;">指标对比（示例数据）</div>
  <div data-chart role="img" aria-label="指标一与指标二的分组柱状图" style="width:100%;height:320px;display:none;"></div>
  <p data-fallback role="status" style="font-size:16px;line-height:24px;margin:8px 0 0;">指标一：A=12、B=18、C=15；指标二：A=10、B=16、C=14。</p>
  <p style="font-size:14px;line-height:20px;color:#5F6670;margin:8px 0 0;">数据来源：示例数据</p>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<script>
(function(){
  var root = document.getElementById('chart-example');
  if (!root) return;
  var box = root.querySelector('[data-chart]'), fallback = root.querySelector('[data-fallback]');
  var chart = null, observer = null, removed = null, stopped = false;
  function resize(){ if (chart && !stopped) chart.resize(); }
  function dispose(){
    stopped = true;
    if (observer) observer.disconnect();
    if (removed) removed.disconnect();
    window.removeEventListener('resize', resize);
    if (chart) { chart.dispose(); chart = null; }
  }
  function fail(){ dispose(); box.style.display = 'none'; fallback.style.display = ''; }
  function init(){
    if (stopped || !root.isConnected) { dispose(); return; }
    try {
      if (!window.echarts || typeof window.echarts.init !== 'function') { fail(); return; }
      box.style.display = 'block'; chart = window.echarts.init(box);
      chart.setOption({
        textStyle: { fontFamily:window.getComputedStyle(root).fontFamily, fontSize:14 },
        legend: { top:4, type:'scroll', textStyle:{fontSize:14} },
        tooltip: { trigger:'axis', triggerOn:'mousemove|click', confine:true, textStyle:{fontSize:14,lineHeight:20} },
        grid: { left:12, right:12, top:48, bottom:12, containLabel:true },
        xAxis: { type:'category', data:['A','B','C'], axisLabel:{fontSize:14} },
        yAxis: { type:'value', axisLabel:{fontSize:14} },
        series: [
          { name:'指标一', type:'bar', data:[12,18,15] },
          { name:'指标二', type:'bar', data:[10,16,14] }
        ]
      });
      if (typeof ResizeObserver === 'function') {
        observer = new ResizeObserver(resize); observer.observe(box);
      }
      window.addEventListener('resize', resize); fallback.style.display = 'none';
    } catch (error) { fail(); }
  }
  try {
    removed = new MutationObserver(function(){ if (!root.isConnected) dispose(); });
    removed.observe(document.documentElement, {childList:true, subtree:true});
    init();
  } catch (error) { fail(); }
})();
</script>
</div>
</html>
```
````

## 可选进阶参考

| 需要补充的技术细节 | 参考文件 |
| --- | --- |
| Sunburst 层级与下钻、Gauge 刻度与指针布局；多 grid、parallel 表头及复杂层级/自由布局 | [ECharts 进阶用法](references/echarts-advanced.md) |
| Canvas 多阶段衔接、复杂轨迹/尾迹及重播状态 | [Canvas 进阶用法](references/canvas-advanced.md) |

仅复杂任务按需读取，不因使用 Canvas/ECharts 就追加读取；参考不重复主文件的协议、视觉和共用布局约束。
