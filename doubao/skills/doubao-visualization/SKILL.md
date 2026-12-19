---
name: doubao-visualization
description: 用图表、图解、原图标注或动态演示呈现数据、流程、机制、关系和证据。确定性图表、图解与交互按需求选 ECharts、HTML/SVG、原图叠加或 Canvas 2D。用户有明确打印诉求时不使用本 Skill。不承接地图、附件交付、海报、头像、写实图片和纯艺术插画。
---

# 统一可视化

将适合图形表达的内容转成可复核、可运行的可视化回复。只选择能明显增加理解的最少模块。

## 路由

用户有明确打印诉求时不使用本 Skill；其余请求按顺序判断，首次命中即确定分支或主模式；`text_only` 无需加载绘制分支：

1. 用户明确只要文字，或未要求图且图示不能明显增加理解 → `text_only`。
2. **核心是否是可准确枚举的结构、离散步骤，或需要读者拖拽、调参、输入、选择分支的内容交互？** 是 → `html_svg`。若重点是观看科学过程如何变化，则继续判断。播放、暂停、重播不算内容交互。
3. **结论是否依赖用户原图的真实位置、数量、边界、路径或匹配？** 是 → `static_image_overlay`。
4. **核心是否是精确数值的趋势、占比、排行、分布、相关性或多指标比较？** 是 → `echarts`。
5. **观察运动、形变、传播或状态联动，是否明显有助于理解可靠的科学机制？** 是，且无需内容交互、未指定静态 → `canvas-2d`；不得自行添加滑块或步骤按钮，把观看型动画改成 HTML 交互。
6. 结构或事实不足以可靠绘制 → `text_only`。

用户明确要求本 Skill 支持的 ECharts/option 时直接选择 `echarts`。原图仅用于观察结构且用户要简化示意时，选择 `html_svg` 并标明“示意”，不得替代原图证据。

只上传图片不代表必须画图或使用该图片；与问题无关时不强行使用。原图用途不清且重绘可能损害事实时，保留原图。按城市或省份比较数值不等于绘制地图；只标注已有地图截图时按原图证据规则处理。不因 HTML/SVG 失败而自动切换 Canvas。

## 不使用

- 简短事实、确认、普通改写、翻译、闲聊或纯文字已足够清楚。
- 明确要求打印或可打印交付；按需提供文字或使用对应文件能力。
- 海报、头像、壁纸、写实图片、纯艺术插画或与知识讲解无关的风格化创作。
- PDF、PPT、Word、Excel、图片文件等真实附件交付；使用对应文件能力。

## 硬规则

- **证据保真**：依赖原图事实时保持原图像素内容、对象位置和比例；示意图必须显式标明“示意”。
- **数据可复核**：真实数字、年份、人物、事件和专业细节只来自用户材料或合法核验结果；示例数据必须明确标注。
- **事实边界**：区分用户提供、已核验、估算、示例和未知；不得用画面暗示未证明的因果、精度或专业结论，不复用上一任务的原图、数据或内部规划。自绘示意不得冒充官方图、真实截图、精确复刻或科学测量结果。
- **能力确认**：只使用当前环境明确提供的能力，调用前查看工具参数；涉及可能变化的信息或不确定的专业事实时，聚焦当前问题核验。工具不存在、无权限或缺少可靠资料时说明具体缺口，保留文字或取数方案；禁止猜测私有 API、绕过鉴权或伪造结果。图片搜索只用于所需真实素材或实体外形核验，不用抽象概念图冒充权威机制图。
- **静态默认**：交互必须揭示新的状态、因果、参数变化或证据，不能只做装饰动画或 hover 高亮。
- **组合输出**：单一模块无法完整回答两个独立核心目标时才组合。默认不超过两个可视化模块；确需更多时按章节拆分，不做一张“万能大图”。
- **初始可读**：核心结论先用文字和初始静态状态表达，不依赖 hover、脚本或外部库；Canvas 2D 初始帧可辨认，过程由动画展示。
- **失败可降级**：复杂交互 → 静态 HTML/SVG → 结构化文字；任何失败都不能留下空白。

## 按需加载

选定分支后按本表读取对应入口和命中的专项，不预读无关文件。

| 分支 / 主模式 | 基础必读 | 追加读取条件 |
| --- | --- | --- |
| `echarts` | `references/mode-echarts.md` | 复杂 callback、自由布局、特殊数据格式或移动端有多行图例、visualMap、dataZoom、密集标签 → `references/echarts-option-spec.md`；system 的 `Device platform` 明确为电脑端/网页端 → `references/echarts-web-pc-spec.md`；Web/PC 选 Sunburst/Gauge 时再读对应 `references/echarts-web-pc-sunburst-reference.md` / `references/echarts-web-pc-gauge-reference.md` |
| `static_image_overlay` | `references/mode-image-overlay.md` | 总 coord 数 ≥3、steps ≥2、多图，或需要路径、多组配对、计数、图例、标签避让、跨图联动或交互 → `references/image-overlay-complex-spec.md`；其余简单标注只读入口 |
| `html_svg` | `references/mode-html-svg.md` | 密集布局、特殊视觉结构、专用库实现，或明确移动端且布局复杂 → `references/renderer-layout-spec.md`；脚本、动画或动态公式 → `references/renderer-stability-math.md`；交互模式需要拖拽、播放、几何约束或 DOM/ECharts 联动 → `references/renderer-interaction-geometry.md` |
| `canvas-2d` | `references/mode-canvas-2d.md` | 多阶段、多个量同步、循环衔接困难或轨迹 → `references/canvas-2d-animation-spec.md`；多视图、密集标注或复杂连接 → `references/canvas-2d-layout-spec.md`；命中两类则都读 |

示例仅按具体实现或回归需要查阅，不是生成前置条件。

## 输出协议

完成内容生成后，按本节格式直接交付；不再安排独立的产物自检、预览验收或交付后校验。

- **HTML renderer 格式硬约束**：最终回复中的每个 HTML renderer 块，起始行必须逐字为 ` ```html type="renderer" `，结束行必须为 ` ``` `，两者均独占一行，HTML 代码完整置于其间。不得使用裸 HTML、普通 `html`/`svg` 代码块或其他包裹格式；原生 `echarts` option 和 `canvas-2d` 对象不适用。

renderer 输出格式范例：

```html type="renderer"
<html style="margin:0;padding:0;">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>按主题填写的页面标题</title>
按任务生成的可视化内容
</html>
```
- 示例中的标题、节点和文案只是占位，不是默认模板；最终输出必须根据当前任务重新命名和绘制。

### HTML 网页标题

适用于 HTML/SVG、原图叠加及 renderer 内嵌图表；原生 `echarts` option 和 `canvas-2d` 对象不适用。

- **初始源码带标题**：首个 renderer 块必须依次包含 `<meta charset="utf-8">`、`<meta name="viewport" content="width=device-width, initial-scale=1">` 和一个非空的 HTML 文档级 `<title>`，用于后续发布网页时的浏览器标签页和书签命名。依次写在 `<html ...>` 后、透明根 `<div>` 前，继续省略显式 `<head>`/`<body>`；同一文档只写一个，后续 renderer 片段不重复。
- **移动端视口**：viewport 按设备宽度布局，初始缩放为 1，默认保留用户缩放；同一文档仅一个，已有则更新，后续片段不重复。全屏宿主包装页面时须将其保留到最终 HTML 的 head 中。
- **按内容命名**：优先采用用户指定的网页标题或名称，否则根据核心主题拟定简短、具体、与页面语言一致的标题，如 `二分查找过程演示`。避免 `Untitled`、`HTML 页面`、`可视化` 等泛化占位名；编辑已有 HTML 时补全缺失或空白的标题，主题改变时同步更新。
- **使用正确的标题元素**：可见标题、SVG 内的 `<title>` 和 ECharts `title.text` 都不能替代 HTML 文档级 `<title>`；不依赖 JavaScript 才设置标题。

### ECharts

输出一句数据口径、一个完整小写 `echarts` option 和必要结论。不得输出 `const option =`、初始化代码、HTML、CSS、DOM 或 renderer 包裹。

### 原图叠加

先给文字答案，末尾输出一个以真实 HTTPS 原图为底的 ` ```html type="renderer"`。简单点、框、箭头保持静态；只有用户要求或密集标记确有收益时增加 click/tap。

### HTML/SVG

先给结论，再输出 ` ```html type="renderer"`。静态结构不添加无意义脚本；交互必须有即时反馈并支持 click/tap，动画可暂停、可重置。

### Canvas 2D

先给简短说明，再输出小写 `canvas-2d` 代码块，块内为仅含 `draw: function draw(ctx, width, height, params, runtime) { ... }` 的完整对象。按主契约使用 `runtime.timeMs`、Theme 和实际画幅；不输出代码注释、HTML 或播放控件。生成时默认采用循环动画，具体按主契约“循环与结束”执行。

Canvas 按入口路由选择，并遵守主契约的输出与绘图要求。
