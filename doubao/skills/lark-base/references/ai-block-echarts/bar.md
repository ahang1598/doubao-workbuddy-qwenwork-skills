# 柱状图与条形图：bar

## 公开子类型

`chart_type` 为 `bar`；至少 1 个度量，维度无上限。`column`、`bar` 和两个三维 subtype 只接受 1 个度量；两维多系列 subtype 也可用 1 个维度 + 至少 2 个度量，每个度量为一个系列。

| sub_chart_type | 最少维度 | 形态 | Dashboard 已覆盖 |
|---|---:|---|---|
| column | 1 | 竖直柱 | 是 |
| bar | 1 | 水平条 | 是 |
| groupedColumn | 2 或 1 维 + ≥2 度量 | 分组柱 | 是 |
| groupedBar | 2 或 1 维 + ≥2 度量 | 分组条 | 是 |
| stackedColumn | 2 或 1 维 + ≥2 度量 | 堆叠柱 | 是 |
| percentStackedColumn | 2 或 1 维 + ≥2 度量 | 百分比堆叠柱 | 是 |
| percentBar | 2 或 1 维 + ≥2 度量 | 百分比堆叠条 | 是 |
| groupedStackedColumn | 3 | 分组堆叠柱 | 否 |
| percentGroupedStackedColumn | 3 | 分组百分比堆叠柱 | 否 |

## 数据角色

角色由 `dimensions/measures` 顺序推导：首个维度为分类。多系列 subtype 的系列来自末位维度（此时只放 1 个度量），或在只有 1 个维度时来自多个度量（每个度量一个系列，图例显示度量名），两种方式不能同时使用。三维 subtype 必须提供至少三个维度且只放 1 个度量，不能采用“两维加多度量”的替代方案。无需 ID、alias 或手工字段绑定。

例：“各品类的粉丝总数、合作满意度、累计带货销售额对比”是一张 `groupedColumn`，`dimensions` 为 `[所属品类]`，`measures` 依次为三个指标；不拆成三张图，也不写双 Y 轴。

## ECharts 样式 option

以下是柱状图 `ai_config.spec`。

```json
{
  "tooltip": {"trigger": "axis"},
  "legend": {"show": true},
  "xAxis": {"type": "category"},
  "yAxis": {"type": "value", "splitLine": {"show": true}},
  "series": [{
    "type": "bar",
    "barMaxWidth": 52,
    "itemStyle": {"borderRadius": 4},
    "label": {"show": true, "position": "top"}
  }]
}
```

- 方向由 subtype 决定：竖向 `column`/`groupedColumn`/`percentStackedColumn` 分别对应横向 `bar`/`groupedBar`/`percentBar`。编辑时交换 `xAxis.type`/`yAxis.type`，服务端会切换到对应方向的 subtype；`stackedColumn`、`groupedStackedColumn`、`percentGroupedStackedColumn` 没有横向形态，改方向会返回错误。横向时标签位置可设 `right`；改方向时柱顶 `top` 与条尾 `right` 互换，原来是 `inside` 的保持 `inside`，不顺手改成别的位置。
- 是否堆叠由 subtype 决定，平台按 subtype 生成 `stack`。多系列 `groupedColumn` 与 `stackedColumn` 之间可通过 patch `series[].stack`（设值开启、`null` 关闭）切换；`column`/`bar` 只有一个系列，堆叠没有视觉差异。从 `column`/`bar` 改成“按 X 堆叠”或百分比堆叠时，对原组件执行 Block update，不新建图；只 patch `stack` 不生效：同时提交 `chart_type`、`sub_chart_type`（`stackedColumn`、`percentStackedColumn` 或横向 `percentBar`）和末位加入 X 作为系列维度的完整 `data_sources`。
- 百分比轴可用 `axisLabel.formatter:"{value}%"`；样式不替代数据归一化。
- 常用配置包括 `itemStyle.color/opacity/borderRadius`、`label.show/position/fontSize/color`、`barWidth/barMaxWidth`、`legend.show`；参考线等静态标注用 `series[].markLine`。
- 数据标签默认显示，位置用 `series[].label.position`（柱状 `top`/`inside`，条形 `right`/`inside`），不是 `legend`。首次创建堆叠、百分比堆叠或分组图时，系列维度取值超过 10 个、且用户没要求显示数值，关闭标签：`spec.series` 只有一项且不带 `id` 时，写 `"series":[{"label":{"show":false}}]` 作用于全部系列；回读的 `spec.series` 已有多项时按索引合并，单项只改第一个系列，需逐项写 `label.show:false`，否则每段都显示数值、重叠无法阅读；取值达到几十个时提示用户换更粗的系列维度。增量编辑（如后续轮次“按 X 堆叠”“加一层 X”）不套用这条：上一轮标签显示的保持显示，在回复里提醒“系列较多，数值可能重叠，需要可以关闭标签”，由用户决定。
- 只有一个数值轴，不写 `yAxis`/`xAxis` 多轴数组或非 0 的 `yAxisIndex`；多个度量共用该轴，量级差异很大时仍建一张图，并告诉用户可拆图。单位写进组件名称或 `yAxis.axisLabel.formatter`，有图例时不写 `yAxis.name`（会与顶部图例重叠）。
- 按月、季度、年或周统计日期（如“按启动月份”“月度趋势”）时，分类维度用年月等公式字段，不直接用日期字段，见 [数据源](../ai-block.md#数据源)。
