# ECharts 复杂图表专项

仅在复杂 callback、自由布局、特殊数据格式，或移动端存在多行 legend、visualMap、dataZoom、密集标签时读取。图形选择、输出、真实数据和降级规则以 `mode-echarts.md` 为准；下文只补充专项设计与模板。

## 四、ECharts option 设计规范

### 4.1 运行与基础样式

option 按 JS-like 对象解析，使用 ES5 function 和 richText，不依赖 DOM、HTML tooltip 或 CSS class。背景和颜色沿用主题；标题 14–16px，滚动图例图标宽 12–16、高 8–10；数据、单位与精度遵循主入口。移动端和 PC 的尺寸分别按对应契约，不互相套用。

### 4.3 Tooltip

- 直角坐标系通常用 `trigger: 'axis'`；饼图、漏斗、树图、桑基等通常用 `trigger: 'item'`。
- `textStyle.fontSize` 建议 10-11，`lineHeight` 建议 14-16，`padding` 建议 `[6, 8]`，避免遮挡图表。
- 多 series formatter 必须用 `for` 循环按 `seriesName` 或 `seriesType` 查找目标 series；缺少某个 series 时跳过，不要抛异常。

### 4.4 Callback 安全

- 所有 function 必须兼容 ES5：禁止箭头函数、`let`、`const`、可选链、ES6反引号模板字符串、解构、`Array.prototype.at` 等现代语法；合法formatter占位模板不属于函数源码字符串。
- 不访问不稳定字段：`params.option`、`params.option.series`、`window`、`document`。
- 访问 `params`、`item`、`data`、`value`、数组下标前必须判空，不要依赖固定数组下标。

### 4.5 移动端/手机布局

- 当 system、用户要求或目标容器任一明确为手机/移动端时，应用本节约束，与 `mode-echarts.md` 一致；明确面向 PC 的图表保持 PC 布局，不套用手机尺寸和间距。
- 移动端/手机 ECharts 通常渲染在约 351×351dp 的方形 Canvas 中。不要使用整机屏幕高度推算图表空间，也不要机械复用模板中的 `legend.top: 28`、`grid.top: 64` 等示例值。
- title 字号 14-16，legend/axisLabel 字号 10-12。标题包含 `subtext` 时必须额外预留一行高度；长标题优先单行截断，不要挤压 legend。
- legend 不要和 title、grid、xAxis、dataZoom 重叠；series 多时缩小 legend 或使用 `legend.type: 'scroll'`。未使用 scroll 的普通 legend 可能自然换成多行，必须按实际行数增加表头高度，不要把它当作单行。
- 直角坐标图必须配置 `grid: { left, right, top, bottom, containLabel: true }`，并根据 title、subtext、legend、顶部 yAxis.name 的实际组合确定 `grid.top`。
- `parallel` 必须为 title、legend 和所有 `parallelAxis.name` 预留顶部空间，不能直接沿用普通直角坐标图的 `grid.top` 经验值。
- title、legend、toolbox 和顶部横向 visualMap 不要占据同一垂直区域；确需同时展示时按顺序分层排布。
- pie、sunburst、radar、gauge 等中心布局图表有表头时，应根据表头以下的剩余区域设置 `center` 和 `radius`，不要按整个 Canvas 居中。
- tree、graph、treemap、sankey、funnel 等自由布局图表有表头时，应通过 `top` 或中心区域从表头之后开始，避免默认铺满 Canvas 后被标题覆盖。
- 移动端/手机 heatmap 的 `visualMap` 必须与 grid 分区：底部横向色带应居中并预留至少约 72px 的 `grid.bottom`，横向 continuous visualMap 的长边不能使用 8-12px 的图标尺寸；右侧竖向色带应为 grid 预留至少约 72px，避免覆盖最后一列数据。
- 默认位于 yAxis 顶端的长轴名容易向左越界。轴名较长时应缩短为单位、移入副标题或 tooltip；必须保留时要显著增加 `grid.left`，不要依赖 `containLabel` 自动处理轴名。
- pie / donut 使用外置标签时，移动端/手机外半径建议不超过约 55%，标签应设置边缘对齐、短引导线、有限宽度和截断策略；少量分类不得仅依赖 `hideOverlap` 静默隐藏标签。
- tree 使用 TB 布局时必须评估叶节点密度；约 351px 宽度内叶节点较多时优先改用 LR 布局并限制叶标签宽度，避免将全部叶标签横向平铺。
- 如果 `visualMap`、`dataZoom`、`legend` 或 `xAxis.name` 等组件放在 bottom 区域，必须与 xAxis label 分层摆放：增加 `grid.bottom`、`axisLabel.margin` 或组件间距，必要时把组件移到 top，避免单位名、色带、滑块和值标签重叠。
- 移动端/手机不要使用过小百分比边距，例如 `left: '2%'`；直角坐标图 `grid.left` 建议不小于 44，`grid.right` 建议不小于 16。
- 移动端/手机典型总高度约 351dp。普通多行 legend 应完整展示并继续增加表头高度，但绘图区尽量保留至少约 140dp；系列过多导致无法兼顾时，优先建议拆图或改用更合适的图表表达。
- xAxis 标签可缩写、换行、旋转或抽稀显示，但不单独裁剪轴数据；关键标识保持可辨，其余条目完整可查。日期很长时优先缩短为 MM-DD，不要输出 YYYY-MM-DD。
- 双 yAxis 或多 yAxis 时，name 要短，nameGap 不要过大，单位优先放 tooltip、legend、axisLabel 或短 name。
- 默认优先使用单 grid；只有图表确实需要副图或分区展示时才使用多 grid。
- 如果使用多 grid，保持各 grid 的 left/right 对齐，并在上下 grid 之间留出足够间距；上方 grid 可以隐藏 xAxis label，只在最底部 grid 显示 xAxis label。

### 4.6 自由布局 / 非坐标轴图

- Tree：树形/层级数据优先使用 `tree`，复杂网状关系才使用 `graph`；普通节点 `label` 和 `leaves.label` 必须分开配置。LR/RL 方向要按叶子外置 label 所在侧预留足够 left/right，不要用 `right: 20`、`left: 20` 这类固定小边距；移动端/手机 `symbolSize` 建议 8-12，节点多或层级深时降低 `initialTreeDepth`、缩短展示名并用 tooltip 展示完整名，或改用 TB/BT 方向。
- Graph：只有节点少且布局可控时才使用 `graph` 的 `layout: 'none'`；固定坐标必须按 360-430px 宽、约 330px 高的移动端/手机画布计算，逐个校验节点外接矩形都在可见区域内，不要把桌面坐标直接用于移动端/手机；矩形节点宽度建议 70-120，重点节点不要超过 140。
- 通用：首帧、完全展开后和关键交互状态都不能裁切或拥挤；节点、连线、label 的整体包围盒应充分利用可见区域但不要贴边。外置 label 必须设置合理 `width` 和 `overflow: 'break' / 'breakAll'`，并只在文字所在侧预留必要边距；空间不足时优先缩短文本、降低字号、inside label、减少首屏展开密度、改布局方向或用 tooltip 补充完整信息。

### 4.7 特殊数据格式

- 对数组型数据点，tooltip 中应显示业务可读的中文字段名，不要直接显示默认维度英文。
- 多维数组 data item 只放数据维度，不要追加 `itemStyle`、`label` 等配置对象；如需单点样式，使用 `{ value: [...], itemStyle: {...} }`。
- `dataset` / 多维tuple核对 `dimensions`、`encode.x` / `encode.y` 与轴类型；热力图类目索引从0开始，横纵维度不能颠倒。时间点按自身坐标定位，不套用一维类目序列的等长要求。
- candlestick 数据顺序遵循主入口；不得读取不存在的 data 下标。

## 五、常用模板

以下位置数值是结构示例，不是移动端/手机固定答案。移动端/手机输出必须按 4.5 节根据 title、subtext、legend 和顶部轴名重新确定表头与绘图区位置；PC 输出不应用该移动端/手机重排规则。

**趋势/对比图：**

```echarts
{
  title: {
    text: "季度收入趋势（示例）",
    left: "center",
    textStyle: { fontSize: 15, fontWeight: 600 },
  },
  tooltip: {
    trigger: "axis",
    triggerOn: "click",
    renderMode: "richText",
    confine: true,
    textStyle: { fontSize: 10, lineHeight: 14 },
    padding: [6, 8],
  },
  legend: {
    top: 36,
    itemWidth: 14,
    itemHeight: 8,
    textStyle: { fontSize: 11 },
  },
  grid: {
    left: 32,
    right: 54,
    top: 84,
    bottom: 32,
    containLabel: true,
  },
  xAxis: {
    type: "category",
    name: "季度",
    data: ["Q1", "Q2", "Q3", "Q4"],
    axisLabel: { fontSize: 11, hideOverlap: true },
  },
  yAxis: {
    type: "value",
    name: "收入（万元）",
    axisLabel: { fontSize: 11 },
  },
  series: [
    {
      name: "收入",
      type: "line",
      smooth: true,
      data: [320, 410, 380, 520],
      lineStyle: { width: 2 },
      areaStyle: { opacity: 0.18 },
      labelLayout: { hideOverlap: true },
    },
  ],
}
```

**占比图：**

```echarts
{
  title: {
    text: "渠道占比（示例）",
    left: "center",
    textStyle: { fontSize: 15, fontWeight: 600 },
  },
  tooltip: {
    trigger: "item",
    triggerOn: "click",
    renderMode: "richText",
    confine: true,
    textStyle: { fontSize: 10, lineHeight: 14 },
    padding: [6, 8],
  },
  legend: {
    bottom: 0,
    type: "scroll",
    itemWidth: 14,
    itemHeight: 8,
    textStyle: { fontSize: 11 },
  },
  series: [
    {
      name: "渠道",
      type: "pie",
      radius: ["42%", "68%"],
      center: ["50%", "50%"],
      avoidLabelOverlap: true,
      label: { formatter: "{b}: {d}%", fontSize: 11 },
      data: [
        { value: 42, name: "自然流量" },
        { value: 28, name: "搜索" },
        { value: 18, name: "推荐" },
        { value: 12, name: "广告" },
      ],
    },
  ],
}
```

**带subtext的图：**

```echarts
{
  title: {
    text: "季度收入趋势（示例）",
    subtext: "2024年各季度收入（万元） | 示例数据",
    left: "center",
    textStyle: { fontSize: 15, fontWeight: 600 },
  },
  tooltip: {
    trigger: "axis",
    triggerOn: "click",
    renderMode: "richText",
    confine: true,
    textStyle: { fontSize: 10, lineHeight: 14 },
    padding: [6, 8],
  },
  legend: {
    top: 60,
    itemWidth: 14,
    itemHeight: 8,
    textStyle: { fontSize: 11 },
  },
  grid: {
    left: 32,
    right: 54,
    top: 100,
    bottom: 32,
    containLabel: true,
  },
  xAxis: {
    type: "category",
    name: "季度",
    data: ["Q1", "Q2", "Q3", "Q4"],
    axisLabel: { fontSize: 11, hideOverlap: true },
  },
  yAxis: {
    type: "value",
    name: "收入（万元）",
    axisLabel: { fontSize: 11 },
  },
  series: [
    {
      name: "收入",
      type: "line",
      smooth: true,
      data: [320, 410, 380, 520],
      lineStyle: { width: 2 },
      areaStyle: { opacity: 0.18 },
      labelLayout: { hideOverlap: true },
    },
  ],
}
```
