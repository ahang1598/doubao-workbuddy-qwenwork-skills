# 面积图：area

## 公开子类型

`chart_type` 为 `area`。全部至少 1 个度量；除 `verticalArea` 恰好 1 个分类维度外，维度无上限。单系列 subtype（`area`、`smoothArea`、`stepArea`、`verticalArea`）只接受 1 个度量；多系列 subtype 也可用 1 个维度 + 至少 2 个度量，每个度量为一个系列。

| sub_chart_type | 最少维度 | 形态 | Dashboard 已覆盖 |
|---|---:|---|---|
| area | 1 | 基础面积 | 是 |
| smoothArea | 1 | 平滑面积 | 是 |
| stepArea | 1 | 阶梯面积 | 是 |
| verticalArea | 1 | 转置坐标轴 | 否 |
| multiSeriesArea | 2 或 1 维 + ≥2 度量 | 多系列面积 | 是 |
| percentArea | 2 或 1 维 + ≥2 度量 | 百分比堆叠 | 是 |
| stackedArea | 2 或 1 维 + ≥2 度量 | 堆叠面积 | 是 |

## 数据角色

角色由 `dimensions/measures` 顺序推导：首个维度为分类。多系列 subtype 的系列来自末位维度（此时只放 1 个度量），或在只有 1 个维度时来自多个度量（每个度量一个系列，图例显示度量名），两种方式不能同时使用。

## ECharts 样式 option

ECharts 面积图使用 `series[].type:"line"` 与 `areaStyle`，不能把 `area` 作为 series 类型。以下仅为 `ai_config.spec`。

```json
{
  "tooltip": {"trigger": "axis"},
  "legend": {"show": true},
  "xAxis": {"type": "category"},
  "yAxis": {"type": "value"},
  "series": [{
    "type": "line",
    "showSymbol": false,
    "lineStyle": {"width": 2},
    "areaStyle": {"opacity": 0.24}
  }]
}
```

- 示例隐藏了数据点。数据点和数据标签是两项配置，打开一项不会带上另一项：“数据点显示”改为 `showSymbol:true`；“显示标签”“标签放底部”另写 `label:{"show":true,"position":"bottom"}`。原话两者都提到时两项都写，例如“数据点显示，标签放底部”= `{"showSymbol":true,"label":{"show":true,"position":"bottom"}}`。
- 平滑使用 `smooth:true`；阶梯使用 `step:"end"`。平滑堆叠、平滑百分比堆叠用 `stackedArea`/`percentArea` 加 `smooth:true`。
- 是否堆叠由 subtype 决定：`multiSeriesArea` 与 `stackedArea` 之间可通过 patch `series[].stack` 切换；单系列面积图堆叠没有视觉差异。从 `area`/`smoothArea`/`stepArea` 改成堆叠或百分比堆叠时，只 patch `stack` 不生效：同时提交 `chart_type`、`sub_chart_type`（`stackedArea` 或 `percentArea`）和末位加入系列维度的完整 `data_sources`。百分比轴格式 `"{value}%"` 只是显示格式。
- `verticalArea`（垂直面积图）只画一个系列：只放 1 个分类维度和度量，不自行追加分组维度；需要按组多系列时说明限制，由用户选择。
- `area` 与 `verticalArea` 之间交换 `xAxis.type`/`yAxis.type` 时，服务端会切换 subtype；其他面积 subtype 没有垂直形态，改方向会返回错误。
- 常用配置包括 `areaStyle.color/opacity`、`lineStyle.color/width`、`label.show/position/fontSize/color`、`legend.show`。
- 数据标签默认不显示；“标签放底部”写 `series[].label:{"show":true,"position":"bottom"}`，不是 `legend.bottom`。单位写进组件名称或 `yAxis.axisLabel.formatter`，有图例时不写 `yAxis.name`（会与顶部图例重叠）。
- 只有一个数值轴，不写 `yAxis`/`xAxis` 多轴数组或非 0 的 `yAxisIndex`；多个度量共用该轴，量级差异很大时仍建一张图，并告诉用户可拆图。
- 按月、季度、年或周统计日期（如“按启动月份”“月度趋势”）时，分类维度用年月等公式字段，不直接用日期字段，见 [数据源](../ai-block.md#数据源)。
