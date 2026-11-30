# 仪表图：gauge

`chart_type` / `sub_chart_type` 均为 `gauge`。

## 数据角色与数量

严格 0 个维度，至少 1 个度量。唯一数据源的 `dimensions` 必须为 `[]`，不能传分组字段。角色由 `dimensions/measures` 顺序推导，首个度量是指标数值。

## ECharts 样式 option

以下仅为 `ai_config.spec`：

```json
{
  "series": [{
    "type": "gauge",
    "min": 0,
    "max": 100,
    "startAngle": 225,
    "endAngle": -45,
    "progress": {"show": true},
    "pointer": {"show": true},
    "detail": {"show": true, "formatter": "{value}%", "fontSize": 24}
  }]
}
```

`min/max` 定义显示刻度范围，不会替代业务指标计算；若用户要求完成率，先确认源度量确实按该口径计算。

用户给出目标值时，目标写在刻度上限 `series[0].max`，指针走到满刻度即达成，不用 `markLine` 或其它标注代替。`max` 与度量单位一致：“GMV 目标 100 万”写 `1000000`；“评分目标 4.5 分”写 `4.5`；“毛利率目标 30%”时，度量是 0~100 的百分数写 `30`，是 0~1 的小数写 `0.3`。

常用配置包括 `progress.show`、`pointer.show`、`detail.show/fontSize/color/formatter`、`axisLabel` 与 `axisLine.lineStyle`。不写 `_targetValue`（会与 `max` 叠加换算，进度显示错误）和 `indicator` 字段。
