# 矩形树图：treemap

## 公开子类型

`chart_type` 为 `treemap`，只接受 1 个度量，维度无上限。

| sub_chart_type | 最少维度 | 形态 |
|---|---:|---|
| treemap | 1 | 基础矩形树图；1 个维度时每个取值一块，多个维度时按层级切分 |
| nestedTreemap | 2 | 显示父级标签的嵌套矩形树图 |

- 只有用户说“嵌套”或要求显示父级标签、分组标题时选 `nestedTreemap`。“按 A→B 层级”“按 A、B 两级”不等于嵌套，选 `treemap`，按顺序放 A、B 两个维度。
- 用户只给一个维度（如“按行业”）时用 1 个维度的 `treemap`，不自行补第二个维度。后续轮次说“改成嵌套，按 A→B 两级”“加一层 B”时，再在同一张图上追加维度并换型。

## 数据角色

角色由 `dimensions/measures` 顺序推导：全部维度按顺序形成从父到子的层级路径，首个度量决定矩形面积。平台从平表聚合数据构建层级，不手写树结构。

## ECharts 样式 option

以下为嵌套矩形树图、展开两级并显示标签的 `ai_config.spec`；基础树图省略 `upperLabel`。

```json
{
  "maxDepth": 2,
  "tooltip": {"trigger": "item"},
  "series": [{
    "type": "treemap",
    "upperLabel": {"show": true, "fontSize": 12},
    "label": {"show": true},
    "itemStyle": {"borderColor": "#ffffff", "borderWidth": 1, "gapWidth": 2}
  }]
}
```

| 原话 | 写入位置 |
|---|---|
| 展开两级、展开 N 级 | 顶层 `"maxDepth": N` |
| 只显示一级、收起子级 | 顶层 `"maxDepth": 1` |
| 全部展开 | 顶层 `maxDepth` 写维度数（如 2 个维度写 `2`） |
| 显示标签 | `series[0].label.show:true`；嵌套图的父级标签再写 `series[0].upperLabel.show:true` |
| 隐藏标签 | `series[0].label.show:false`；隐藏父级标签写 `series[0].upperLabel.show:false` |

- 展开层级只认顶层 `maxDepth`（正整数），不写 `series[].leafDepth`：平台不读取它，写了画面不变。数据只有两层时 `maxDepth:2` 与默认画面相同，用户要求“展开两级”仍照写，并回读确认。
- 叶子标签默认显示，块太小时自动隐藏文字；嵌套图的父级标签默认显示。用户要求显示时仍显式写入。
- 不支持缩放平移和下钻：不写 `roam:true` 或 `drill`，否则图表渲染失败。
- 常用配置还有 `label.fontSize/color`、`itemStyle.borderColor/borderWidth/gapWidth`。`series[].type` 固定为 `treemap`，不能填 `nestedTreemap`。
