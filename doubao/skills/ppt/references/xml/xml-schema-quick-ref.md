# XML Schema 快速参考

本文是飞书 Slides XML 的元素与属性速查：从根元素结构到各类内容元素、颜色样式和完整范例都在其中，是  [slides_xml_schema_index.md](slides_xml_schema_index.md)  的精简版摘要。**本文与 schema_index 不一致时，以本文为准（与 schema_index 冲突处均经实测验证）**。

**生成任何 XML 前务必完整读到末尾**——图表、表格、颜色渐变、完整示例等高频要点集中在文档后半段，中途截断极易漏读。全文结构如下：

- **最小示例**：先看这节建立整体认知。
- **presentation 根元素**、**theme 与文本类型**、**slide 元素**、**content 内容模型**（含 `p 段落与内联标签`）：文档骨架与文本模型。
- **data 常用元素**：`shape`、`line`、`polyline`、`img`、`icon`、`table`、`chart` 七类可视元素的写法。
- **颜色与样式**：`fill`、`border`、`颜色格式`、`页面背景`。
- **note 示例**、**完整示例**、**详细参考**。

每个元素小节统一按 **描述 → 属性 → 子元素 → 注意事项 → 示例** 的顺序组织。

## 最小示例

```xml
<presentation xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">
  <slide>
    <data>
      <shape type="text" topLeftX="80" topLeftY="80" width="800" height="120">
        <content textType="title" fontSize="36">
          <p>文字</p>
        </content>
      </shape>
    </data>
  </slide>
</presentation>
```

文本和属性值里的 `&`、`<`、`>` 必须转义为 `&amp;` / `&lt;` / `&gt;`。

## presentation 根元素

**属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `width` | 是 | 演示文稿宽度，必须固定设置为 960 |
| `height` | 是 | 演示文稿高度，必须固定设置为 540 |
| `id` | 否 | 演示文稿标识 |

**子元素**

- `<title>?`
- `<theme>?`
- `<slide>+`

**注意事项**

- 协议标准写法应使用 `<presentation xmlns="https://www.larkoffice.com/sml/2.0">`，始终带上命名空间。
- 现有演示文稿的 `<presentation><title>` 与 `width`/`height` 不支持通过 Slides XML 修改，只能在创建时指定；若要修改演示文稿的文件级标题，直接使用 `lark-cli drive +update-title --url '<SLIDES_URL>' --type slides --title '<NEW_TITLE>'`，只有裸 token 时用 `--token <FILE_TOKEN> --type slides`。
- 所有坐标和尺寸单位是 px，主体元素必须落在画布内。
- `<slide>` 每份最多 100 页。
- `+create` 不带 `--slides` 建出的是 **0 页空演示文稿**（是逐页添加前的合法中间态）。

## theme 与文本类型

**属性**

`<textStyles>` 下各文本类型元素（`<title>`、`<body>` 等）的常用属性：

| 属性 | 说明 |
|------|------|
| `fontFamily` | 字体 |
| `fontSize` | 字号，单位 px；实际大小计入落页缩放 |
| `fontColor` | 字体颜色 |

`textStyles` 的 schema 默认值如下：

| textType | 默认字号 |
|----------|----------|
| `title` | 54 |
| `headline` | 38 |
| `sub-headline` | 32 |
| `body` | 16 |
| `caption` | 12 |

**子元素**

`<theme>` 当前包含两部分：

- `<background>`：演示文稿级背景填充
- `<textStyles>`：主题文本样式集合

`<textStyles>` 下可选子元素包括：

- `<title>`
- `<headline>`
- `<sub-headline>`
- `<body>`
- `<caption>`

这些元素定义的是主题默认样式，不是页面结构。

**注意事项**

- XSD 中的 `title`、`headline`、`sub-headline`、`body`、`caption` 主要出现在：
  - `<theme><textStyles>...</textStyles></theme>` 中，作为主题文本样式
  - `<content textType="...">` 中，作为内容的文本类型
- 默认字号是省略 `fontSize` 时的兜底字号，不是推荐值，且明显偏大；字号必须在 `<content>` 上显式设置，详见「content 内容模型」。

## slide 元素

**属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `id` | 否 | 幻灯片标识 |
| `advanceOnClick` | 否 | 点击画布后是否换片，默认 `true` |
| `advanceAfterMs` | 否 | 自动换片等待时长，单位毫秒，范围 `0`–`4294967295`；省略表示不启用 |

**子元素**

- `<style>?` - 页面样式，目前可放 `<fill>`
- `<data>?` - 页面元素容器，可放 `shape`、`line`、`polyline`、`img`、`icon`、`table`、`chart`（`<undefined>` 仅在服务端导出时出现、代表不支持的类型，不要手写，写入会报 3350001）
- `<note>?` - 演讲者备注，内部可放 `<content>`
- `<animation>?` - 页面动画配置，可依次放 `<transition>`（页面切换）和 `<timeline>`（元素动画），详见「animation 页面切换」

**注意事项**

- 这意味着 `<title>`、`<headline>`、`<sub-headline>`、`<body>`、`<caption>` 不能直接放在 `<slide>` 下；页面文本一律用 `<shape type="text">` + `<content>` 表达。

## content 内容模型

`<content>` 可出现在 `shape`、`table/td`、`note` 中。

**属性**

常用属性包括：

| 属性 | 说明 |
|------|------|
| `textType` | `title` / `headline` / `sub-headline` / `body` / `caption` |
| `verticalAlign` | 垂直对齐：`top` / `middle` / `bottom`（默认 `top`） |
| `textAlign` | 文本对齐：`left` / `center` / `right` / `justify` / `dist`（`shape type="text"` 默认 `left`，其它形状默认 `center`） |
| `lineSpacing` | 行间距；服务端省略时默认 `multiple:1.5`，本包多行正文必须显式设置 `multiple:2` |
| `letterSpacing` | 字间距，单位 px，作用于 `content`/`p` 层级，默认 `0`（正值拉开、负值收紧） |
| `fontSize` | 字号，单位 px；实际大小计入落页缩放 |
| `fontFamily` | 字体，常用「思源黑体」「思源宋体」（最终以选定设计系统为准） |
| `color` | 字体颜色（注意用 `color`，不是 `fontColor`；`fontColor` 只用于 `<theme><textStyles>`） |
| `bold` / `italic` / `underline` / `strikethrough` | 内容级样式 |
| `wrap` | 是否自动换行，默认 `true`，会按文本框宽度自动折行 |
| `autoFit` | 自动缩排：`normal-auto-fit` / `no-auto-fit` / `shape-auto-fit`（默认 `no-auto-fit`） |

**子元素**

`<content>` 直接子元素只有：

- `<p>`
- `<ul>`
- `<ol>`

`<ul>/<ol>` 及 `content`/`p` 的 `list`/`listStyle` 支持 **72 种列表样式**（多语言有序编号、多级循环、圆圈数字等）、`bulletChar` 自定义符号、`bulletColor` 符号颜色、`autoStartAt` 起始/重置编号。完整枚举与计数器示例 `grep -n -A30 '^## \`<ol>\`' references/xml/slides_xml_schema_index.md`。（`bulletSize` 虽在 schema 中列为属性，但实测对渲染无效，不要使用。）

**注意事项**

- 字号必须显式设置 `<content>` 的 `fontSize` 属性，不要依赖 `textType` 的默认字号兜底，这些兜底值明显偏大。本文档示例中的 `fontSize` 仅用于演示"必须显式声明"，不是推荐值，实际字号按主 SKILL 的正文下限与选定设计系统设置，不能照抄示例或组件中的小字默认值。
- 文字颜色必须用 `<content>` 的 `color` 属性而不是 `fontColor` 属性（`fontColor` 仅用于 `<theme><textStyles>` 主题样式）。
- 多行正文显式设置 `<content lineSpacing="multiple:2">`，同时按行数增加文本框高度；不要依赖服务端或段落中的旧默认。协议也支持 `lineSpacing="fixed:xx"`，不支持 `lineSpacing="xx"`；固定行高仅在用户指定或保真编辑确有需要时使用。
- 字间距 `letterSpacing` 单位是 px：实用区间约 **`-0.5 ~ 2`**：标题想拉开质感设 `1~2`，正文一般 `0` 或轻微负值（如 `-0.5`）收紧即可；数值过大会把文字撑出容器、过小会导致字符重叠。
- **短标签、单行指标、标题，要避免按文本框宽度自动折行，先把 `width` 留够（中英文、数字、符号不等宽，多留三四个字余量），再配 `wrap="false"`。**
- 段落级精细排版分两处：`<content>` 级有 `paddingTop/Right/Bottom/Left`、`beforeLineSpacing`/`afterLineSpacing` 段前后间距、`backgroundColor` 文本底色、`anchorCenter`（`grep -n -A40 '^## \`<content>\`' references/xml/slides_xml_schema_index.md`，含默认值）；`<p>` 级有 `marginLeft`/`marginRight`、`indent` 首行偏移（负值表示悬挂缩进）、`level` 层级（`grep -n -A40 '^## \`<p>\`' references/xml/slides_xml_schema_index.md`）。

### p 段落与内联标签

`<p>` 是段落元素，可混排纯文本和内联标签。

**子元素**

可混排的内联标签：

- `<br/>`
- `<tab/>`
- `<strong>`
- `<em>`
- `<u>`
- `<span>`
- `<del>`
- `<a>`
- `<shadow>` / `<outline>`
- `<field>`
- `<formula>`

**注意事项**

- `<field>` 可插入动态文本字段（`slidenum` 页码、`datetime` 及 `datetime1-13` 日期时间格式，元素内容作为不支持时的降级文本），`<tab>` 配合 `content`/`p` 的 `tabStopPos` 制表位使用；完整枚举与示例 `grep -n -A20 '^## \`<field>\`' references/xml/slides_xml_schema_index.md`。
- **内联样式只能挂在 `<span>` 上**：`<strong>`、`<em>`、`<u>`、`<del>` 不接受任何样式属性（给它们写 `color` / `fontSize` 等会触发 `sxsd_unsupported_attr`）。要给局部文字上色、改字号/字体，用 `<span>`——它支持 `color`、`backgroundColor`、`fontSize`、`fontFamily`、`bold`、`italic`、`underline`、`strikethrough`。例如把"加粗且变色"写成 `<span bold="true" color="rgba(37,99,235,1)">重点</span>`，不要写成 `<strong color="...">`。
- **任何数学/物理/化学公式等表达式一律用 `<formula>`，禁止退化成纯文本或 Unicode 上下标**：只要表达式里出现上下标、根号、分式、积分、求和、极限、矩阵、希腊字母、向量箭头等符号（例如 `E=mc^2`、`x^2+y^2=r^2`、`∫f(x)dx`、`α_i`、`\sum_{i=1}^n`），需要写成 Latex 形式的字符 `<formula><latex><![CDATA[…]]></latex></formula>`，不允许写成 `E=mc^2`、`x²+y²=r²`、`∫f(x)dx` 这类纯文本或 Unicode 近似。LaTeX 源码放在 CDATA 里，无需再对反斜杠做 XML 转义。页面标题、副标题、导读句、正文段落、列表项、坐标/图例标签、里凡是出现公式表达式的，都要写成 `<formula>`。

**示例**

```xml
<content textType="body" textAlign="left" fontSize="16">
  <p>正文内容 <strong>加粗</strong> <em>斜体</em> <a href="https://example.com">链接</a></p>
  <p>令 <formula><latex>表达式1</latex></formula> 代入 <formula><latex>表达式2</latex></formula> 的泰勒展开，分离实部虚部即可推得。</p>
  <ul>
    <li><p>列表项 1<formula><latex>表达式1</latex></formula></p></li>
    <li><p>列表项 2<formula><latex>表达式2</latex></formula></p></li>
  </ul>
</content>
```

## data 常用元素

所有页面元素都放在 `<data>` 中。

**注意事项**

- 同一 `<data>` 内元素按文档先后顺序绘制，**后写的在上层**（想让文字压在形状上，就把文字写在形状之后）。
- `<group>` 是纯结构组合，不提供坐标、尺寸、变换或样式；组内叶子仍使用页面绝对坐标。空组不合法，单成员组合法。
- `<group>` 不能嵌套；组内成员只能是合法页面叶子元素，不能放另一个 `<group>`、`<data>`、`<style>`、`<note>` 或 `<animation>`。
- `refId` 在当前 slide 内必须唯一，但动画 `targetRef` 只能引用 `<data>` 的直接子元素，不能引用 group 成员。

### group

`<group>` 只表达元素的结构归属，不引入局部坐标系。它只能直接出现在 `<data>` 中，不能嵌套。

**属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `id` | 否 | 组的持久标识 |
| `refId` | 否 | 当前 slide 内的逻辑引用键；同页唯一。只有 `<data>` 的直接子 group 可以被元素动画引用 |

**子元素**

`<shape>`、`<line>`、`<polyline>`、`<img>`、`<table>`、`<icon>`、`<embed>`、`<chart>` 或 `<undefined>`，至少一个。

**示例**

```xml
<data>
  <group refId="hero-group">
    <shape type="rect" topLeftX="80" topLeftY="80" width="320" height="180"/>
    <shape type="text" topLeftX="100" topLeftY="120" width="280" height="60">
      <content textType="title" fontSize="28"><p>组合内容</p></content>
    </shape>
  </group>
</data>
```

### shape

`shape` 可表示普通形状，也可表示文本框。文本框推荐使用 `type="text"`。

**属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `type` | 是 | 形状类型：常用 `text`（文本框）/ `rect` / `round-rect` / `slides-full-round-rect` / `ellipse` / `triangle` / `diamond` / `right-arrow` / `chevron`；原生箭头选型见下表，完整枚举 `grep -A40 '^## \`<shape>\`' references/xml/slides_xml_schema_index.md` |
| `topLeftX` | 是 | 左上角 X 坐标 |
| `topLeftY` | 是 | 左上角 Y 坐标 |
| `width` | 是 | 宽度 |
| `height` | 是 | 高度 |
| `presetHandlers` | 否 | 圆角半径（px） |
| `rotation` | 否 | 旋转角度（度），取值 `[0, 360)`，默认 `0`，不支持负数 |
| `flipX` / `flipY` | 否 | 翻转 |
| `alpha` | 否 | 透明度 |

**子元素**

可选子元素：

- `<fill>`
- `<border>`
- `<reflection>`
- `<shadow>`
- `<content>`

`<shadow>`（color/offset/angle/blur + 变形 + 9 方位对齐）和 `<reflection>`（alpha/offset/size）在此仅列元素名，完整属性与默认值 `grep -n -A25 '^## \`<shadow>\`' references/xml/slides_xml_schema_index.md`（reflection 同法）。

**注意事项**

- `<shape type="rect">` 只是形状不是容器，`<icon>`、`<img>`、`<shape type="text">` 和其他 `<shape>` 必须与它平级靠坐标叠放。
- **圆角**用 `presetHandlers` 设置，值是圆角半径，**单位 px，不是比例**。
- 半径超过 `min(width, height) / 2` 会自动夹紧到该值，所以胶囊形设成 `height/2` 即可，也可以直接用 `type="slides-full-round-rect"`（全圆角，不需要 `presetHandlers`）。
- `rect` 和 `round-rect` 写了 `presetHandlers` 后行为完全一致，区别只在不写时的默认值：`rect` 是 `0`（直角），`round-rect` 是 `16`。
- `<border>` 的 `width` 支持正整数和正小数，不允许 `0`。需要隐藏边框时省略 `<border>`，或使用透明颜色。
- 估算文本框宽度时需要注意大部分字体里的中文、英文、数字不等宽。
- ShapeType 共 **191 种**（箭头 / 标注 / 流程图符号 / 数学符号等）；`type="custom"` + `path` 可画任意 SVG 路径形状；文本 `vert` 支持竖排 / 旋转共 6 种方向。均 `grep -n 'ShapeType\|type="custom"\|vert' references/xml/slides_xml_schema_index.md`。

原生箭头按场景选型：

需要可填充的块状箭头时，可直接用 `<shape type="…">` 选择预设轮廓，通过 `<fill>` / `<border>` 设置样式。

| 应用场景 | 常用 `type` | 使用要点 |
|----------|-------------|----------|
| 单个方向指示、输入到输出 | `right-arrow` / `left-arrow` / `up-arrow` / `down-arrow` | 按实际流向选方向，用于突出一次转换关系 |
| 阶段名放在形状内、多个阶段横向连续排列 | `chevron` | 左侧凹口、右侧尖头；阶段名放在中部实心区域，同高、同基线排列，详细说明放在对应阶段下方 |
| 双向交换、相互作用 | `left-right-arrow` / `up-down-arrow` | 仅用于确有双向关系的对象；普通对比不必加箭头 |
| 回退、返工 | `uturn-arrow` | 用 U 形回转表达返回关系，明确返回的步骤或对象 |
| 循环迭代 | `circular-arrow` | 用于实际存在的循环过程；有多个阶段时仍需标清顺序 |
| 重点说明、指向标注 | `right-arrow-callout` | 说明文字可放在 `<content>` 中，箭头指向被解释的内容 |

- 用 `topLeftX` / `topLeftY` / `width` / `height` 定位整个箭头；可用 `rotation` 或 `flipX` / `flipY` 调整方向。块状箭头不需要 `<startArrow>` / `<endArrow>`。
- 节点间需要细连接线或绕行路线时，用下面的 `line` / `polyline` 加端点箭头；原生箭头 shape 不会自动吸附节点或避开文字。SVG 示意图的连线按 [svg-writing-guide.md](svg-writing-guide.md) 使用 `d.arrow`。

**示例**

文本框：

```xml
<shape type="text" topLeftX="80" topLeftY="80" width="800" height="120">
  <content textType="title" fontSize="36">
    <p>主标题</p>
  </content>
</shape>
```

矩形：

```xml
<shape type="rect" topLeftX="120" topLeftY="120" width="240" height="120">
  <fill>
    <fillColor color="rgb(100, 149, 237)"/>
  </fill>
  <border color="rgb(0, 0, 0)" width="2"/>
</shape>
```

圆角矩形：

```xml
<shape type="rect" topLeftX="120" topLeftY="120" width="240" height="120" presetHandlers="12">
  <fill>
    <fillColor color="rgba(37,99,235,1)"/>
  </fill>
</shape>
```

原生箭头通用写法（示例 `type` 为 `right-arrow`，按上表场景替换）：

```xml
<shape type="right-arrow" topLeftX="120" topLeftY="240" width="240" height="80">
  <fill>
    <fillColor color="rgb(37,99,235)"/>
  </fill>
</shape>
```

需要在形状内放文字时添加 `<content>`，文字留在实心区域；宽高按轮廓调整，例如环形箭头可使用接近正方形的宽高，避免过度拉伸。

Chevron（横向阶段中的一个步骤）：

```xml
<shape type="chevron" topLeftX="120" topLeftY="240" width="180" height="64">
  <fill><fillColor color="rgb(37,99,235)"/></fill>
  <content fontSize="16" color="rgb(255,255,255)" textAlign="center" verticalAlign="middle" paddingLeft="24" paddingRight="24">
    <p>评估</p>
  </content>
</shape>
```

多个阶段可保持相同的 `topLeftY` 和 `height`，依次调整 `topLeftX` 与阶段文字，形成横向连续排列。

### line

**属性**

- `line` 使用的是 `startX` / `startY` / `endX` / `endY`，不是 `x1` / `y1` / `x2` / `y2`。

**子元素**

- `<border>` 是必需子元素。
- `<startArrow>` / `<endArrow>` 可选，`type` 取 `none` / `arrow` / `empty-triangle` / `solid-triangle` / `empty-diamond` / `solid-diamond` / `empty-circle` / `solid-circle`，**默认 `none`，必须显式写 `type` 才有箭头**（空标签 `<endArrow/>` 画不出箭头）；`widthScale` / `heightScale` 在协议中为可选属性，只有 `sm` / `med` / `lg` 三档，`type="none"` 时无效；生成时须遵守下述显式设置规则。

**端点尺寸规则（`line` / `polyline` 通用）**

- 当 `<line>` 或 `<polyline>` 使用非 `none` 的端点标记时，**每个 `<startArrow>` / `<endArrow>` 都必须显式指定 `widthScale` 和 `heightScale`**，不得依赖默认尺寸。普通箭头、三角形、菱形和圆形端点均适用；`type="none"` 无需设置。
- 尺寸根据线长、线宽和用途选择：短而细的连接线优先使用 `sm` / `sm`，其他场景按可读性选择 `sm`、`med` 或 `lg`，不要统一缩小所有端点。双端标记应为两个头部留出足够空间，避免交叉；空间不足时调整线长或布局。
- 本规则仅约束 `<line>` / `<polyline>` 的端点标记，不适用于 `<shape>` 箭头或手写 SVG。

**示例**

```xml
<line startX="120" startY="120" endX="420" endY="120">
  <border color="rgb(43, 47, 54)" width="2"/>
</line>
```

双端箭头示例（两端分别显式设置尺寸）：

```xml
<line startX="120" startY="120" endX="120" endY="180">
  <border color="rgb(43, 47, 54)" width="2"/>
  <startArrow type="arrow" widthScale="sm" heightScale="sm"/>
  <endArrow type="arrow" widthScale="sm" heightScale="sm"/>
</line>
```

### polyline

折线 / 曲线连接符。

**属性**

- 用外接矩形定位（`topLeftX` / `topLeftY` / `width` / `height`），线条默认从矩形左上角连到右下角，用 `flipX` / `flipY` 换走向。
- `type` 可选 `bent-connector2` ~ `bent-connector5`（折线，数字是线段数，默认 `bent-connector2`）和 `curved-connector2` ~ `curved-connector5`（曲线）。
- `presetHandlers` 可调拐点位置。

**子元素**

- `<border>` 是必需子元素。
- `<startArrow>` / `<endArrow>` 可选；非 `none` 端点必须显式指定 `widthScale` / `heightScale`，尺寸选择与双端间距要求同 `line`。

**注意事项**

- 直线用 `line`，折线或曲线可用 `polyline`。先确定来源节点、目标节点和连接点，再选择路线。`bent-connector3` 默认是横—竖—横，并不是底部 U 形回路；`startArrow` / `endArrow` 只在路径起点 / 终点加箭头，不改变路线，也不会自动连接形状。
- 不能确定预设能否画出所需路线时，可用多条 `line` 共享端点拼接，仅在目标端加箭头。起止点应贴近对应节点边缘，折线绕开文字。

**示例**

```xml
<polyline type="bent-connector3" topLeftX="120" topLeftY="120" width="200" height="120">
  <border color="rgb(43, 47, 54)" width="2"/>
  <endArrow type="arrow" widthScale="med" heightScale="med"/>
</polyline>
```

### img

**属性**

- `src` 的标准来源是 `slides +media-upload` 返回的 `file_token`（统一两步创建下的做法）；`@<本地路径>` 占位符仅 `+create --slides` 一步法自动上传并替换，而一步法已不作默认路径。**禁止使用 http(s) 外链 URL**——飞书 slides 渲染端不会代理外链图，外链 src 在幻灯片里通常不显示；网图必须先用 `curl -L` 下载到 CWD 内，再 `+media-upload` 上传。单图最大 20 MB。本地图片详见 [lark-slides-media-upload.md](../cli/lark-slides-media-upload.md) / [lark-slides-create.md](../cli/lark-slides-create.md#本地图片path-占位符)。
- **`width`/`height` 是裁剪后的显示尺寸**。比例和原图不一致时一定会裁剪（无法关闭）：原图等比缩放到刚好铺满 `width`×`height`，再从**中心**裁掉多余部分（水平垂直都居中）。**想完整显示整张图，就让 `width:height` 对齐原图比例**。
- `rotation` 可选，旋转角度（度），取值 `[0, 360)`，默认 `0`，不支持负数。
- GIF 支持动画播放。

**子元素**

- **裁剪形状**用可选子元素 `<crop>` 控制，`type` 取 `ShapeType` 枚举值，默认 `rect`。
- **裁剪保留哪一侧**用 `<crop>` 的 `anchor` 控制，取 `top` / `bottom` / `left` / `right`，分别表示保留顶部、底部、左侧、右侧，裁掉对侧多余的部分；**不写就是默认居中裁剪**（没有 `anchor="center"`，想要保持居中裁剪就不要写 `anchor`）。
- `<border>` 可选，描边会跟随裁剪形状。

**注意事项**

- 图片元素是 `<img>`，不是 `<image>`；`img` 使用 `topLeftX` / `topLeftY`，不是 `x` / `y`。
- 本地图片统一走 `+media-upload`：先 `slides +media-upload --file ./pic.png --presentation $PID` 拿 `file_token`，再把 token 写进 `+add-slide` 提交那一页的 `<img src>`；新建和给已有幻灯片加页都一样。
- **圆形头像必须 `width == height`**：`<crop type="ellipse">` 是在 `width`×`height` 外接矩形里画椭圆，宽高不等得到的是椭圆不是正圆。
- `<crop>` 的 `presetHandlers` 与 `<shape>` 同义（px 半径，超出夹紧）；圆形头像加描边直接在 `<img>` 里写 `<border>`。
- **人像图别用默认的居中裁剪**：`width:height` 和原图比例对不上时，居中裁剪会从上下（或左右）各裁掉一半多余部分，人物头顶最容易被切掉。竖构图人像放进横框时写 `<crop anchor="top"/>` 保住头部；最稳的做法仍是让 `width:height` 对齐原图比例，压根不触发裁剪。
- 图像调整（`exposure`/`contrast`/`saturation`/`temperature` 曝光、对比度、饱和度、色温）、`<crop>` 的 `path` 自定义裁剪路径与四向 `offset` 精细裁剪（`anchor` 优先于 `offset`）未在此展开，`grep -n -A30 '^## \`<crop>\`' references/xml/slides_xml_schema_index.md` 及搜 `exposure`。

**示例**

```xml
<img src="file_token" topLeftX="80" topLeftY="120" width="320" height="180"/>
```

```xml
<!-- 圆形头像：ellipse + width == height -->
<img src="file_token" topLeftX="80" topLeftY="120" width="160" height="160">
  <crop type="ellipse"/>
</img>
<!-- 圆角图片：rect + presetHandlers 半径(px) -->
<img src="file_token" topLeftX="280" topLeftY="120" width="240" height="160">
  <crop type="rect" presetHandlers="16"/>
</img>
<!-- 竖构图人像放进横框：anchor="top" 保住头部，不写会居中裁剪切到头顶 -->
<img src="file_token" topLeftX="560" topLeftY="120" width="240" height="160">
  <crop anchor="top"/>
</img>
```

### icon

**注意事项**

- 图标必须填充**不透明** `fillColor`（`<fill><fillColor color="rgba(R,G,B,1)"/></fill>`，alpha 取 1）并和背景有足够对比。
- 禁止盲猜 iconType，必须先用 `iconpark_tool.py` 检索 IconPark，再写 `<icon iconType="...">`；检索方式和更多规则见 [iconpark.md](iconpark.md)。**禁止使用 emoji（任何位置都不能出现）**，所有语义图标一律用检索到的 IconPark `<icon>`。

**示例**

```xml
<icon iconType="iconpark/Charts/chart-line.svg" topLeftX="80" topLeftY="120" width="32" height="32">
  <fill>
    <fillColor color="rgba(37, 99, 235, 1)"/>
  </fill>
</icon>
```

### table

简单表格可优先用 `rect`+`text` 靠坐标模拟以获得更强的版式控制；需要标准表格结构时才用 `<table>`。

**子元素**

表格结构为：

- `<table>` 直接子元素只有 `<colgroup>` 和 `<tr>`，`width` 和 `height` 分别表示表格的目标总宽度和总高度。
- `<colgroup>` 直接子元素只有 `<col width="...">`，width 定义列宽，默认 110。
- `<tr height="...">` 直接子元素只有 `<td>`，height 定义行高，默认 37。
- `<td>` 直接子元素只有 `<fill>`（背景）、`<content>`（文字）和边框配置（一般不用），不能嵌套 `<shape>`、`<img>`、`<icon>`。

单元格合并用 `td@colspan`/`rowspan`、`col@span`；单元格四边独立边框 `borderTop`/`borderRight`/`borderBottom`/`borderLeft`（相邻边框右下覆盖左上）。完整写法 `grep -n 'colspan\|rowspan\|borderTop' references/xml/slides_xml_schema_index.md`。

**注意事项**

- 表头默认的白底白字视觉效果极差，必须设置背景和文字颜色，需在首行每个 `<td>` 上加 `<fill>`（配合 `bold` 与对比文字色）与正文行区分。
- 表格里的文字默认是居中对齐，可以设置 `textAlign` 调整对齐方式。
- 表格宽高设置：
  - 已设置的列宽和行高优先保留，未设置的列宽、行高会使用表格的目标总宽度、总高度分配剩余空间
  - **`<table>` 必须设置 `width` 和 `height` 固定整体表格大小，行高列宽建议默认分配，只设置少数必要的 `<col>` 的 `width` 和 `<tr>` 的 `height`。**
- 确实需要显式写 `<tr height="...">` 时，不同字号的行高参考：

| `fontSize` | 内容行数 | 紧凑 `height` | 适中 `height` | 宽松 `height` |
|------|------|------|------|------|
| 14 | 单行 | 24 | 28 | 32 |
| 16 | 单行 | 28 | 32 | 36 |
| 14 | 双行，2 倍行距 | 50 | 56 | 64 |
| 16 | 双行，2 倍行距 | 56 | 64 | 72 |

**示例**

```xml
<table topLeftX="80" topLeftY="140" width="720" height="104">
  <colgroup>
    <col width="160"/>
    <col width="120"/>
    <col />
  </colgroup>
  <tr height="40">
    <td>
      <fill><fillColor color="rgba(30,60,114,1)"/></fill>
      <content textType="body" fontSize="16" bold="true" color="rgba(255,255,255,1)" textAlign="center"><p>项目</p></content>
    </td>
    <td>
      <fill><fillColor color="rgba(30,60,114,1)"/></fill>
      <content textType="body" fontSize="16" bold="true" color="rgba(255,255,255,1)" textAlign="right"><p>营收</p></content>
    </td>
    <td>
      <fill><fillColor color="rgba(30,60,114,1)"/></fill>
      <content textType="body" fontSize="16" bold="true" color="rgba(255,255,255,1)" textAlign="left"><p>备注说明</p></content>
    </td>
  </tr>
  <tr>
    <td><content textType="body" fontSize="14" lineSpacing="multiple:2" textAlign="center"><p>线上业务</p></content></td>
    <td><content textType="body" fontSize="14" lineSpacing="multiple:2" textAlign="right"><p>195</p></content></td>
    <td><content textType="body" fontSize="14" lineSpacing="multiple:2" textAlign="left"><p>同比增长 8%，主要来自新客</p></content></td>
  </tr>
</table>
```

### chart

支持的原生 `<chart>` 类型包括：`column`（柱状图）、`bar`（条形图）、`line`（折线图）、`area`（面积图）、`pie`（饼图 / 环形图）、`radar`（雷达图）、`combo`（组合图）和 `bubble`（气泡图）。

图表语法必须先调用 `scripts/slides_chart_tool.py get <id-or-keyword>` 获取对应类型的 XML 片段，再照抄工具输出中的语法。

- 支持一次传入一个或多个 ID / 关键词（中文关键词也可）。批量示例（一次获取 5 类图表）：`python3 scripts/slides_chart_tool.py get column 折线图 pie 雷达图 area`。

**子元素**

- 必需：`<chartPlotArea>`（绘图区）和 `<chartData>`（数据）。
- 可选：`<chartTitle>`、`<chartSubTitle>`、`<chartStyle>`、`<chartLegend>`、`<chartTooltip>`，如果想不展示标题、副标题、图例或悬浮提示，省略相应元素标签即可。

**注意事项**

- 需要使用到树状图时优先走 `scripts/gen_svg_relations.py`，支持范围以 `relation_help()` / CLI `--list` 的实时输出为准；用 atomized 输出得到可编辑 `<shape>` / `<line>` / `<shape type="custom">` / 文本框。自定义机制、流程和实验设计使用手写 SVG，再调用 `atomize_svg_to_slide`，保留文字、节点和连线的编辑能力；节点旁配 `<shape type="text">` 标注文字（不要塞进小节点里），线条止于节点边缘。
- 环形图不是独立类型：它就是 `<chartPlot type="pie">` 再给 `<chartSectors>` 设 `innerRadius`（如 `innerRadius="0.55"`）挖空中心得到的——**没有 `type="doughnut"` 或 `donut` 这种类型**，画环图照抄范例里「环形图 · Donut」那页即可。
- 隐藏 `<chart>` 的图例只能通过不写或删除 `<chartLegend>` 实现，`<chartLegend>` 不支持 `position="none"`（`position` 只有 `top` / `bottom` / `left` / `right`）。
- `<chartLabel>`（单数，放 `<chartAxis>` 内）是坐标轴刻度标签；`<chartLabels>`（复数，放 `<chartPlot>` 全局或 `<chartSeries>` 单系列内）是数据标签，在柱 / 点 / 扇区上直接显示数值（常用属性 `position` / `value` / `category` / `percentage` / `format`）。两者别写反。`category` / `value` / `percentage` 至少一项为 `true`（默认仅 `value`）；`format` 用 Excel 数字格式码，如 `0`、`0%`、`#,##0.00`；单位要写进 `format` 时，格式码里的字面文本用双引号包（如 `0"bp"`），但直接写进 XML 属性会和属性外层双引号冲突、破坏 XML，必须改用单引号包属性值 `format='0"bp"'`，或把内层引号转义成 `format="0&quot;bp&quot;"`。
- `<chartLabels>` 的 `position` 按图表类型选：折线 / 散点用 `auto`（别用 `right`，会压线或出框）；柱状用 `top` 或 `inside`；饼 / 环用 `outside`。
- 如果某些 chart 语法未生效，可能是图表美化机制覆盖了相关设置。
- **标注图表上某个关键数据点 / 节点**（如折线的阶段性低点、反弹点），不要用 `<shape type="text">` 浮在绘图区上——文字盒会压到图表区，必触发 `bbox_overlap`。正确做法：优先在图表外的右侧 / 下方文字区用文字描述该节点，或给该系列开 `<chartLabels>` 只显示数值；确需就地标注时给 `<chart>` 预留上 / 下方专用标注带（缩小 chart 高度腾出空间），标注文字放在 chart 边界之外。
- 图表上下文中的颜色只接受 `rgb(...)`、`rgba(...)` 或 `transparent`，不接受 HEX、`white`、`black`。`<chartColorTheme>` 也只接受这些纯色，**不支持渐变**（`linear-gradient` 等只对 `<shape>` 的 `<fill>` 有效）。想要渐变视觉的柱 / 面，用 `<shape>`+`<fill linear-gradient>` 自绘，或接受纯色。
- 需要继续下钻图表元素、属性和约束时 grep `slides_xml_schema_index.md`（如 `grep -A40 '^## \`<chart>\`' references/xml/slides_xml_schema_index.md`）；原生图表完整片段仍以 `scripts/slides_chart_tool.py get <id-or-keyword>` 为准。


### embed

`<embed>` 在页面里内联一段 `<svg xmlns=...>...</svg>`（不用转位图、不用上传）。**图表、树状图、示意图不要手写 embed**：数据图用 `chart_slide(...)`，树状图用 `make_relation_atomized(..., strict_no_embed=True)`，示意图用 drawing 库 `d.to_slide(...)`，写法见 [`svg-writing-guide.md`](svg-writing-guide.md)；它们会把文字转成原生文本框、同色色块转成原生形状，只把线、渐变等留在局部 embed。只有确需手写一段 SVG 时才按本节写。

**属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `topLeftX` / `topLeftY` / `width` / `height` | 是 | 坐标与显示尺寸；width:height **必须匹配** 内嵌 SVG viewBox 的 W:H，否则被服务端等比缩放 |
| `rotation` / `flipX` / `flipY` / `alpha` | 否 | 与 shape 一致 |

**子元素**：必需一个 `<svg xmlns="http://www.w3.org/2000/svg">...</svg>` 根元素；`<reflection>` / `<shadow>` 可选。

**手写 SVG 的硬规则**

- **`xmlns` 必写**：否则服务端不识别为 SVG 命名空间，内容被丢弃。
- **`viewBox` 必给且要包住所有元素**：文字按 font-size×字符数估算宽度、按 rotate 旋转四角算 bbox 后再决定 viewBox；可用 `from scripts.gen_svg_charts import _wrap_with_auto_viewbox, auto_layout_labels` 自动算 viewBox 和多标签避让；生成器输出已内置。
- **viewBox W:H = embed width:height**（差异 <1%），在可用区里等比缩放：
  ```python
  vx, vy, vw, vh = current_viewbox
  scale = min(available_width / vw, available_height / vh)
  embed_width, embed_height = vw * scale, vh * scale
  ```
  按缩放比例设置源字号：目标 14px、缩放 0.8 时 SVG 里至少写 17.5（整数字号取 18）；需要更大字号时调整画布或可用区域，只给 viewBox 加空白再缩回同一区域不会改善可读性。
- **颜色写 `#RRGGBB`，半透明用 `fill-opacity` / `stroke-opacity` / `stop-opacity`**，不写 `rgb()` / `rgba()`：PowerPoint 会丢掉 SVG 内 `rgba()` 的透明度，浅色块变深色块。生成器（`make_*`、`make_relation`）的输出已自动转换；手写 SVG 自己按此写，或交付前用 `from scripts.svg_lib._color_compat import office_safe_svg` 转一次。本条只针对 `<svg>` 内部；slide XML 的 `fillColor` / `color` 仍按协议用 `rgba()`。
- **底缘不越过 y=476**：960×540 画布页脚线在 y=486，`topLeftY + height ≤ 476`。
- 图注放在图下方居中；数值标签保留有效精度与单位。

**示例**

```xml
<embed topLeftX="240" topLeftY="168" width="500" height="280">
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 224">
    <path d="M 40 180 Q 200 20 360 180" fill="none" stroke="#1C1C1A" stroke-width="2"/>
    <text x="200" y="200" text-anchor="middle" font-size="12" fill="#1C1C1A">峰值 116</text>
  </svg>
</embed>
```

**图表换色与字体**：传 `palette=`（name 字符串或 dict，清单见 `scripts/svg_lib/svg_palettes.py`，场景推荐见 `style/<scene>.md`）和 `font_family=`，不要对 SVG 做字符串替换。

#### SVG 图页版式思路

含 embed 图的数据型 SVG chart 页面由 5 类语义模块组成，按需组合；树状图页面沿用这些语义模块，但图主体必须是 atomized 可编辑元素而不是 `<embed>`：

- **导航顶栏**：告诉读者这是第几章的第几页；一行小字全大写英文 + 章节编号，字号最小、颜色最浅，不抢戏。
- **判断句主标 + 数据链副标**：主标必须是陈述句、给出判断（"5B 市场我们只需 0.024% 就够 Y1"），不写空洞短语（"市场分析"）；副标用 `→` 或 `·` 串起来的数据链，短且可核验（"TAM 5B → SAM 500M → SOM 50M → Y1 booked $1.2M"）。
- **一张或多张 embed 图**：每张必配一个 `图 N · 短标签` 小字 caption（中文 deck 用“图 N”，英文 deck 才用 `Figure N`），用原生文本写在图的下方或上方；不要再给图表传 `figure_label`，图表库默认不画 FIGURE 编号，避免图内英文 chrome 与页面 caption 重复。
- **结论卡带 / 编号驱动力**：图下方的“图解释”。要么是 2-4 个等分并列的短结论卡（大数字 + 一句解读），要么是 `01/02/03` 编号项目符 + 加粗小标 + 一段解读；替代传统 bullet。
- **来源行 + 页脚**：底部一条极细分隔线之上，左置来源和口径（"来源：欧睿 2024 · 财务口径..."），右置章节位置标（"Strategy · 竞争分析 · 01"）。

**三种主组合方式**：

- **A · 多图横排 + 结论卡阵**：2-3 张图并列上方，每图对应一张结论卡列于图正下方；用于多视角展开一个判断（如竞品象限 × 业务矩阵 × chord 三视角论证）。
- **B · 单大图 + 侧栏编号要点**：一张图占页面主体约 2/3 宽，右侧留一列放 3-5 条编号驱动力；用于详讲一张图的 findings（如"毛利率从 32% 升至 51%"配 3 个驱动力解释）。
- **C · KPI 带 + 主图 + 洞察卡**：顶部一排 3-4 个大数字 KPI 卡，中部一张主图，底部一到两条洞察；用于财务、单位经济、业务复盘。

**硬规则**：

- **并列共维**：并列模块必须共享同一维度——横向并列共享 y 和 height，纵向并列共享 x 和 width。宽窄可按内容变，对齐不能破。
- **每张 embed 图必配 caption**：孤立铺图 = 图仅装饰、不承载判断。
- **每页必有来源行**：缺来源 = 数据可信度归零。
- **主标必为陈述句**：不写"市场分析"，写"5B 市场我们只需 0.024%"。
- **骨架统一**：一份 deck 里 chart 尽量只用一种 variant，保持视觉一致，每个 variant 的选择可以参考每个具体的 style 中的推荐，所选图的骨架变体在 `chart_help('<slug>')` 中按需查看。
- **palette选择**：palette 与 slide 背景底色**保持相同或相近**，否则图看着像贴纸。每个 `make_*` 调用**统一传** `palette='xxx'`（下方示例已带），换 palette 就换一个字符串即可。
- **字号 / 字体**：统一走 `font_family=` 参数，与 slide 正文字体一致。
- **明亮版**：加 `_bright` 后缀（`archive_ink_bright` 等），accent 更饱和、更适合投屏演示；白底除外（`sapphire_dev_bright` 那种白底提亮会刺眼，不推荐）。
- **具体尺寸自己按内容量定**：版式的价值在于结构和信息角色，不在于死板大小的网格，模型应按主标长度、图数量、结论卡字数灵活定尺寸，只要满足本节硬规则。


## 颜色与样式

### fill

**示例**

```xml
<fill>
  <fillColor color="rgb(255, 0, 0)"/>
</fill>
```

除 `fillColor` 纯色/渐变，还支持 `<fillImg>` 图片填充（stretch 拉伸 / tile 平铺）、`<fillPattern>` **54 种图案**（含前景/背景色）；多种填充同时存在时优先级 pattern > img > color。完整写法 `grep -n -A20 '^## \`<fillPattern>\`' references/xml/slides_xml_schema_index.md`（fillImg 同法）。

### border

**属性**

- `dashArray` 可选 `solid`（默认）/ `dash` / `dot` / `long-dash` / `round-dot` 等；完整枚举 `grep -n dashArray references/xml/slides_xml_schema_index.md`。

**示例**

```xml
<border color="rgb(43, 47, 54)" width="2" dashArray="solid"/>
```

### 颜色格式

**注意事项**

- 颜色支持 `rgb()` / `rgba()`、`#RGB` / `#RRGGBB`、`white`、`black`、`transparent`；`rgb()` 可省略 alpha。
- 渐变色需要带百分比停靠点，例如 `linear-gradient(135deg,rgba(30,60,114,1) 0%,rgba(59,130,246,1) 100%)`。线性、径向、矩形和形状渐变均支持上述颜色格式。

**示例**

```xml
<fillColor color="rgb(255, 0, 0)"/>
<fillColor color="rgba(255, 0, 0, 0.5)"/>
<fillColor color="linear-gradient(90deg, rgba(255,0,0,1) 0%, rgba(0,0,255,1) 100%)"/>
<fillColor color="radial-gradient(circle at 50% 50%, rgba(255,0,0,1) 0%, rgba(0,0,255,1) 100%)"/>
```

### 页面背景

**示例**

```xml
<!-- 纯色背景 -->
<slide>
  <style>
    <fill>
      <fillColor color="rgb(245, 245, 245)"/>
    </fill>
  </style>
</slide>

<!-- 渐变背景（必须用 rgba + 百分比停靠点） -->
<slide>
  <style>
    <fill>
      <fillColor color="linear-gradient(135deg,rgba(30,60,114,1) 0%,rgba(59,130,246,1) 100%)"/>
    </fill>
  </style>
</slide>
```

## note 示例

```xml
<note>
  <content textType="body">
    <p>这是演讲者备注，一般写 3-5 句演讲者可以直接使用的讲稿。</p>
  </content>
</note>
```

## animation 页面切换

`<animation>` 是 `<slide>` 的最后一个子元素（`style` → `data` → `note` → `animation`）。内部先放可选的 `<transition>`，再放可选的 `<timeline>`；两者可以独立存在。

```xml
<animation>
  <transition type="fade" durationMs="600"/>
</animation>
```

**`<transition>` 属性**

| 属性 | 必需 | 说明 |
|------|------|------|
| `type` | 是 | 切换效果，20 种效果之一或 `none` |
| `durationMs` | 否 | 切换时长（毫秒），`0`–`86399999`，默认 `1000`；`type="none"` 时不能写 |

效果参数（`style` / `direction` / `orientation` / `morphMode` / `invX` / `invY`）按下表逐个 `type` 生效。**表里没列的参数对该 `type` 不适用，不要为该类型填写这些参数。**

| 切换类型 | 参数 | 取值 | 缺省 |
|------|------|------|------|
| `fade`、`cut` | `style` | `smoothly` / `through-black` | `smoothly` |
| `push`、`cover`、`pull` | `direction` | `from-bottom` / `from-top` / `from-left` / `from-right` | `from-bottom` |
| `slides-flip` | `direction` | `horizontal` / `vertical` | `horizontal` |
| `wipe` | `direction` | `from-bottom` / `from-top` / `from-left` / `from-right` / `from-top-left` / `from-top-right` / `from-bottom-left` / `from-bottom-right` | `from-right` |
| `split` | `orientation` | `horizontal` / `vertical` | `horizontal` |
| `split` | `direction` | `in` / `out` | `out` |
| `blinds`、`checkerboard` | `direction` | `horizontal` / `vertical` | `horizontal` |
| `cube`、`rotate`、`orbit` | `direction` | `from-bottom` / `from-top` / `from-left` / `from-right` | `from-right` |
| `box` | `direction` | `from-bottom` / `from-top` / `from-left` / `from-right` | `from-top` |
| `gallery` | `direction` | `from-left` / `from-right` | `from-left` |
| `page-curl-double`、`page-curl-single`、`peel-off` | `invX` / `invY` | `true` / `false` | `false` |
| `morph` | `morphMode` | `by-object` / `by-word` / `by-character` | `by-object` |
| `random` | — | — | — |
| `none` | — | — | — |

`direction` 在 schema 里是 12 个取值的并集，但每种切换只认上表中自己那一行：`<transition type="split" direction="horizontal"/>` 能过 schema，却是错的（`split` 的 `horizontal` 属于 `orientation`）。

**注意事项**

- 不写 `<animation>`（或写一个空的 `<animation/>`）表示不覆盖页面切换，沿用继承结果，**不等于关闭切换**。
- `type="none"` 才是显式关闭切换；它不接受 `durationMs`，也不接受任何效果参数。
- 参数写错时，服务端可能丢弃不适用的参数、按该效果默认值归一化，并继续应用页面的其它修改。必须按上表填写该类型实际支持的参数；本地 lint 保持严格，避免请求成功但切换效果与输入不一致。
- `slides-flip` 在线 Slides 可用，但导出 PPTX 时切换效果会丢失；需要交付 PPTX 时不要使用。
- `morph`、`page-curl-double`、`page-curl-single` 和 `peel-off` 导出 PPTX 时依赖 Office 扩展；不支持这些扩展的客户端会降级为 fade，且降级效果不保证保留原时长。

### 元素动画 timeline

**使用建议**

已根据用户要求或当前 style 确定使用元素动画后，按已有内容选择效果。用户指定效果和顺序时优先遵循，未指定时参考下表。

| 内容 | 推荐效果与 `type` | 怎么选 |
|---|---|---|
| 正文、答案 | Appear 直接出现（`entrance-appear`）、Fade 淡入（`entrance-fade-in`）、Wipe 擦入（`entrance-wipe-in`） | 优先直接出现或淡入，需要按方向逐步显示时可用擦入。 |
| 图片、人物插画 | Fade 淡入、Zoom 缩放（`entrance-zoom-in`）、Fly In 飞入（`entrance-fly-in`）、Float In 浮入（`entrance-float-in`） | 一般用淡入，突出主体可缩放，表现来向可飞入或浮入。 |
| 关键数字、重点内容 | Zoom 缩放、Pulse 脉冲（`emphasis-pulse`）、Teeter 轻微摇摆（`emphasis-teeter`） | 出现时可缩放，讲到已显示的内容时可强调一次。用于少量重点。 |
| 需要旋转的图形 | Spin 旋转（`emphasis-spin`）、Grow & Turn 放大并旋转（`entrance-grow-turn`） | 用户要求或旋转有助于解释内容时使用。 |
| 需要消失的临时内容 | Fade Out 淡出（`exit-fade-out`）、Fly Out 飞出（`exit-fly-out`） | 如讲完后收起临时提示，后面还要看的条件和证据继续保留。 |

- 播放顺序跟随原有讲解顺序，每次点击对应一个完整意思。需要思考或讨论时用 `on-click`，配套图文用 `same-time-as-previous` 同步出现，同一步中连续演示的内容可用 `after-previous` 衔接。
- 同页尽量使用相近的时长和少量效果，避免长时间等待、反复旋转、弹跳或剧烈飞入。
- 两个元素同时出现，可以分别设置同步播放。两个元素作为整体翻转时，先放进同一个顶层 `<group refId="pair">`，再给组加一条效果，例如 `<effect targetRef="pair" type="entrance-swivel-in" timing="on-click"/>`。XML 未提供自定义转轴坐标。
- 需要分别控制显示时机的步骤或标注，应各自成为 `<data>` 的直接元素或顶层组。组内成员随组一起播放。

Motion Path 和 Color Pulse 当前不在支持的效果枚举中。完整效果与参数见 [`<effect>`](slides_xml_schema_index.md#effect)，按需检索具体定义。

**XML 写法**

元素动画通过“元素 `refId` + 页面 `<timeline>` 中的 `<effect targetRef="..."/>`”关联。`id` 是服务端持久身份，`refId` / `targetRef` 只用于当前 slide 的关系解析；创建新页时不必预先知道任何真实 RecordId。

**动画只作用于 `targetRef` 指向的元素及其内部内容。** 视觉上叠放的独立元素不会自动关联：给背景形状绑定动画，不会带动其上的独立文本、图片或标注。需要同时播放时，分别绑定效果并用 `same-time-as-previous` 同步，或对包含它们的顶层 `<group>` 绑定动画。shape 的 `<content>` 随该 shape 播放，无需另行绑定。

```xml
<data>
  <shape refId="title" type="text" topLeftX="80" topLeftY="72" width="760" height="80">
    <content fontSize="36"><p>季度报告</p></content>
  </shape>
  <shape refId="hero" type="round-rect" topLeftX="80" topLeftY="180" width="360" height="220"/>
</data>
<animation>
  <timeline>
    <effect targetRef="title" type="entrance-fade-in" timing="on-click" durationMs="500"/>
    <effect targetRef="hero" type="entrance-fly-in" timing="after-previous" durationMs="600" direction="from-bottom"/>
  </timeline>
</animation>
```

**元素与 effect 属性**

| 位置 | 属性 | 必需 | 说明 |
|------|------|------|------|
| `<data>` 的直接子元素 | `refId` | 否 | 当前 slide 内的非空逻辑引用键；被动画引用时必须填写。当前页元素树内唯一；可写在 `shape`、`line`、`polyline`、`img`、`table`、`icon`、`embed`、`chart`、`group` 或导出用的 `undefined` 上。 |
| `<effect>` | `targetRef` | 是 | 目标元素的 `refId`；必须指向同一页 `<data>` 内的直接元素。 |
| `<effect>` | `type` | 是 | canonical kebab-case 动画效果。完整枚举见 schema index 的 [`<effect>`](slides_xml_schema_index.md#effect)；不要写内部 camelCase 枚举名。 |
| `<effect>` | `id` | 否 | 已有 AnimationBlock 的持久 ID；Create 可省略，Get XML / Rewrite 应保留。 |
| `<effect>` | `timing` | 否 | `on-click`（默认）/ `same-time-as-previous` / `after-previous`。 |
| `<effect>` | `durationMs` | 否 | 整数毫秒，范围 `0`–`600000`，默认 `1000`。 |
| `<effect>` | `delayMs` | 否 | 整数毫秒，范围 `0`–`60000`，默认 `0`。 |
| `<effect>` | `repeatCount` | 否 | `1`–`1000`，省略表示 `1`。 |

**时间线与并发组**

| `timing` | 语义 |
|------|------|
| `on-click` | 等待下一次点击；开始新的点击步骤和并发组。 |
| `same-time-as-previous` | 与前一个 effect 同时开始；加入前一个并发组。 |
| `after-previous` | 前一个并发组完成后自动开始；开始新的顺序并发组。 |

- effect 的 XML 顺序就是播放顺序；`durationMs`、`delayMs`、`repeatCount` 不改变所属并发组。
- 新生成 timeline 的第一项应使用 `on-click`。首项使用其它 timing 虽可被兼容读取，但会得到 lint 诊断。
- 同一并发组内同一个 `targetRef` 只能有一个效果；重复时数据会保留，但播放阶段只使用最后一个 effect 的配置。想让同一元素连续播放多个效果，后一个写 `timing="after-previous"`。
- Rewrite 时：省略 `<timeline>` 保留已有元素动画；显式 `<timeline/>` 清空本页元素动画；非空 timeline 在所有 effect 校验通过后原子替换。
- 显式空 timeline 清空动画后，清空前回读到的旧 `effect.id` 已失效；重新创建动画时必须省略这些旧 ID，由服务端分配新 ID。

**效果专属参数**

| 效果 | 参数 | 合法值 |
|------|------|------|
| `entrance-wheel-in` / `exit-wheel-out` | `spoke` | `1` / `2` / `3` / `4` / `8` |
| `emphasis-grow-shrink` | `scaleX` / `scaleY` | 显式整数百分比 `0%`–`9999%`；`100%` 表示原始大小 |
| `emphasis-spin` | `rotate` | 整数 `-9999`–`9999` 度 |
| `entrance-split` | `axis` + `mode` | `horizontal` / `vertical`；`in` / `out` |
| `entrance-box` | `mode` | `in` / `out` |
| `entrance-random-bars` | `axis` | `horizontal` / `vertical` |

`direction` 必须与 `type` 配套使用；下面没有列出的效果不接受 `direction`。

| 效果 | `direction` 合法值 |
|------|------|
| `entrance-fly-in` | `from-bottom` / `from-top` / `from-left` / `from-right` 及四个 `from-*-*` 对角方向 |
| `entrance-float-in` | `from-bottom` / `from-top` |
| `entrance-stretch-in` | `across` 或四个正方向 |
| `entrance-wipe-in` / `entrance-peek-in` | 四个正方向 |
| `entrance-strips` | 四个 `from-*-*` 对角方向 |
| `exit-fly-out` | 四个 `to-*` 正方向及四个 `to-*-*` 对角方向 |
| `exit-float-out` | `to-bottom` / `to-top` |
| `entrance-basic-swivel-in` / `exit-basic-swivel-out` / `entrance-blinds-in` / `exit-blinds-out` | `horizontal` / `vertical` |
| `entrance-zoom-in` / `exit-zoom-out` | `object-center` / `slide-center` |
| `entrance-basic-zoom-in` | `in` / `in-from-screen-center` / `in-slightly` / `out` / `out-from-screen-bottom` / `out-slightly` |
| `exit-basic-zoom-out` | `out` / `out-to-screen-center` / `out-slightly` / `in` / `in-to-screen-bottom` / `in-slightly` |

`entrance-appear` / `exit-disappear` 的实际播放时长会归一为 `1ms`；`entrance-appear` 的实际 delay 至少为 `50ms`。这些是播放器兼容规则，不要靠它们表达普通的时间线节奏。

## 完整示例

**示例材料（虚构，仅用于演示；实际任务须替换为真实已读材料）**：

1. 示例数据：上季度营收 80 万元，本季度营收 100 万元；两期均为同一业务范围的销售收入，单位为万元。
2. 示例计划：拟在下季度启动区域试点，目前尚未开展。
3. 写作要求：总结交付优势；除营收外，未提供项目记录、客户反馈或交付周期。

本例把上方材料视为用户已提供的演示输入；实际任务中模型自行拟写的示例应使用 `kind: "example"` 和 `sources: []`。下面先把依据集中保存在 `references.json`，再在正文和讲稿实际使用处标编号。同一事实只存一次，编号 [1]、[2]、[3] 在正文和讲稿中复用；两项事实来自同一条材料，仍分别编号。`direct` 是直接转述，`calculated` 是计算，`inferred` 需列出推导。第3条写作要求不能证明“流程成熟、交付高效”，因此列为信息缺口，正文和讲稿均留待补。正文和讲稿保留“示例数据”“尚未开展”等限定；不能因为编号存在就扩写出原文没有的结论。

以下 JSON 和 XML 是一组作者工作文件；编号只在注释中，不显示在 PPT 画面。示例展示完整文档结构，逐页提交时只取其中的 `<slide>`。

`references.json`：

```json
{
  "references": [
    {
      "id": 1,
      "fact": "本季度营收100万元（示例数据）",
      "sources": [{"source": "本节示例材料（虚构）", "locator": "第1条", "evidence": "示例数据：上季度营收 80 万元，本季度营收 100 万元；两期均为同一业务范围的销售收入，单位为万元。"}],
      "kind": "direct",
      "status": "示例数据，不是真实经营结果"
    },
    {
      "id": 2,
      "fact": "同口径营收环比增长25%（示例数据）",
      "sources": [{"source": "本节示例材料（虚构）", "locator": "第1条", "evidence": "示例数据：上季度营收 80 万元，本季度营收 100 万元；两期均为同一业务范围的销售收入，单位为万元。"}],
      "kind": "calculated",
      "status": "基于示例数据的计算",
      "derivation": "两期同一业务范围，单位均为万元；(100-80)/80×100%=25%。"
    },
    {
      "id": 3,
      "fact": "区域试点拟下季度启动，尚未开展，成效待验证（示例计划）",
      "sources": [{"source": "本节示例材料（虚构）", "locator": "第2条", "evidence": "示例计划：拟在下季度启动区域试点，目前尚未开展。"}],
      "kind": "inferred",
      "status": "计划，尚未开展",
      "derivation": "材料明确试点尚未开展，不能报告实施成效，成效须在开展后验证。"
    }
  ],
  "gaps": ["仅有总结交付优势的写作要求，缺少项目记录、客户反馈或交付周期，不能肯定描述交付能力。"]
}
```

```xml
<presentation xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">
  <title>经营回顾与计划（示例）</title>
  <theme>
    <textStyles>
      <title fontFamily="思源宋体" fontSize="54" fontColor="rgba(0, 0, 0, 1)"/>
      <body fontFamily="思源宋体" fontSize="18" fontColor="rgba(43, 47, 54, 1)"/>
    </textStyles>
  </theme>
  <slide>
    <style>
      <fill>
        <fillColor color="rgb(245, 245, 245)"/>
      </fill>
    </style>
    <data>
      <shape type="text" topLeftX="80" topLeftY="72" width="760" height="100">
        <content textType="title" fontSize="36">
          <p>经营回顾与计划（示例）</p>
        </content>
      </shape>
      <shape type="text" topLeftX="80" topLeftY="180" width="520" height="320">
        <content textType="body" fontSize="16" lineSpacing="multiple:2" verticalAlign="top" autoFit="no-auto-fit">
          <p>数据与计划</p>
          <ul>
            <!-- citation: [1] -->
            <li><p>本季度营收：100万元（示例数据）</p></li>
            <!-- citation: [2] -->
            <li><p>营收环比增长：25%（示例数据）</p></li>
            <!-- citation: [3] -->
            <li><p>区域试点：拟下季度启动，尚未开展，成效待验证（示例计划）</p></li>
            <li><p>交付优势：待补项目记录与客户反馈后评估</p></li>
          </ul>
        </content>
      </shape>
      <shape type="rect" topLeftX="660" topLeftY="180" width="180" height="140">
        <fill>
          <fillColor color="rgba(100, 149, 237, 0.25)"/>
        </fill>
        <border color="rgb(100, 149, 237)" width="2"/>
      </shape>
    </data>
    <note>
      <content textType="body">
        <!-- citation: [1] -->
        <p>这页使用示例数据，本季度营收为100万元。</p>
        <!-- citation: [1][2] -->
        <p>按示例中相同的营收口径，从上季度80万元到本季度100万元，环比增长25%。</p>
        <!-- citation: [3] -->
        <p>区域试点在本例中拟下季度启动，尚未开展，因此成效待开展后验证。</p>
        <p>现有材料不足以判断交付优势，补充项目记录与客户反馈后再评估。</p>
      </content>
    </note>
  </slide>
</presentation>
```

## 详细参考

- 语法下钻：grep 扁平索引 [slides_xml_schema_index.md](slides_xml_schema_index.md)（已展开继承、内联枚举约束、内容模型、中文检索词）。该索引**自动生成，请勿手改**（改协议后跑 `python3 scripts/build_schema_index.py` 重新生成，CI 用 `--check` 校验同步），每个元素一节，节内结构固定为：

  > **声明类型 → 出现场景（父节点）→ 中文检索词 → 高优先级约束 → 完整可用属性 → 子元素（内容模型） → 最小可用 XML**

  其中「出现场景（父节点）」列出该元素可作为谁的子元素；「子元素（内容模型）」里 `选择其一[A | B]` 表示 A、B 任选其一、`按顺序[A，B]` 表示按序出现、`任意顺序各一次[…]` 表示各子元素无序出现、括号内 `（0..unbounded）` 等是重复次数。grep 时直接按节名定位：

  ```bash
  grep -n -A40 '^## `<shape>`' references/xml/slides_xml_schema_index.md   # 取某元素整节
  grep -n '^### 完整可用属性' references/xml/slides_xml_schema_index.md     # 节名字典：高优先级约束 / 完整可用属性 / 子元素（内容模型） / 最小可用 XML
  grep -n 'bent-connector\|viewBox' references/xml/slides_xml_schema_index.md  # 按枚举值/关键词搜
  ```
- [slides_chart_demo.xml](slides_chart_demo.xml)
