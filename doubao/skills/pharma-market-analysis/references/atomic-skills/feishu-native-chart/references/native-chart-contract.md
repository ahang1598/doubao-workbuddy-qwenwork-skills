# 图表助手合同（来源快照）

## 飞书图表助手卡片

参考 `feishu-chart-assistant-skill` 的图表助手结构。插入飞书文档时，优先使用 Docx add-on block：

```json
{
  "block_type": 40,
  "add_ons": {
    "component_type_id": "blk_64df3b277a87c002dafdc52b",
    "record": "{...chartAssistantRecordJson...}"
  }
}
```

其中 `record` 使用图表助手标准结构：

```json
{
  "theme": "fresh-blue-green-health",
  "elements": [
    {
      "type": "chart",
      "position": { "x": 0, "y": 0, "width": 600, "height": 360 },
      "options": {
        "chartType": "line",
        "data": {
          "type": "standard",
          "value": {
            "columns": ["日期", "指标值", "参考上限"],
            "data": [
              { "日期": "2024-06-01", "指标值": 2.92, "参考上限": 3.4 },
              { "日期": "2026-06-01", "指标值": 3.68, "参考上限": 3.4 }
            ]
          }
        },
        "enableDataEdit": true
      }
    }
  ]
}
```

可使用脚本生成图表助手 block JSON：

```bash
node scripts/build-health-chart-blocks.js charts.json > chart-blocks.json
```


上面的 builder 只生成结构，必须按当前租户组件与写入合同验证并插入。健康报告的自动触发与风险分层不属于本通用子 Skill。
