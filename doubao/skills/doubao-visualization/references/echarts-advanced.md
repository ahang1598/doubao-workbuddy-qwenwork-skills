# ECharts 进阶约束

仅补充复杂图表的易错点；输出、视觉、数据及共用布局规则遵循主 SKILL.md，不另设协议或固定模板。

## 多绘图区

- 多 grid 的轴与系列索引逐项对应，比较视图尺度/量纲明确、内容边界对齐；parallelAxis.name 需要独立表头空间，普通 grid 不会自动避让。

## Sunburst

- 虚拟根是 levels[0]；显式数据根从 levels[1] 起，配置覆盖实际树深度，不照抄固定层数。
- 下钻用 nodeClick:'rootToNode'，不是 zoomToNode。treePathInfo 存在时才取路径；返回依赖实际版本的父节点导航，或页面维护状态并用 DOM 控件/setOption 实现，不能仅在虚拟根写“返回”就宣称可点击。
- 每层标签按环宽/扇区角度留位，完整名称可经点击、tooltip 或下钻查看；hideOverlap 不意味着删除节点。
- center/radius 计入标签与表头，宽而矮的容器尤其不能只按宽度定半径；不使用未经确认的 colorMappingBy 值。

## Gauge

- 范围包括刻度、文字和指针整个扫过区域，不只是圆弧；字体、distance、线长及弧宽共同决定占用，固定 axisLabel.distance 不保证避让。
- detail/title 与指针、锚点和刻度分开。纯进度弧可关闭指针，用户要求指针时不能套用无指针模板。
- 不通过改 min/max/splitNumber 掩盖文字拥挤；真实值域保持不变，按实际边界重排。

## Tree / Treemap / Graph

- Tree 节点与 leaves.label 分开配置，LR/RL 叶标签按所在侧留位；initialTreeDepth 只控制初始展开，不删数据。
- Treemap 下钻不能同时取消所有返回路径；只看总览时可关闭下钻。
- Graph 显式坐标布局的范围包括节点尺寸、标签和连线；容器变化/展开后重排，不只复制桌面 x/y 到窄屏。
