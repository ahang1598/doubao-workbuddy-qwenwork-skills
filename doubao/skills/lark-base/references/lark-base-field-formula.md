# CLI 引导兼容入口：lark-base-field-formula

此文件承接 CLI 创建或更新公式字段时的阅读提示。先完整读取 [公式与查找引用场景](../scenes/field-formula-lookup.md)，再读取以下协议；阅读确认统一按[字段命令契约](field-commands.md#计算字段阅读确认)执行。

- [公式表达式协议](field-formula-expression.md)
- [支持的公式函数](field-formula-functions.md)

数值公式接受可选 `style:{"type":"number","precision":2,"percentage":true}`，普通数值公式支持 0~4 位小数；开启百分比时只支持整数（0%）或两位小数（0.00%）。precision 默认 2，percentage 默认 false；省略保留，null 恢复自动；非数值结果拒绝数值样式。0.25 显示 25.00%，不把结果转换为文本。

| 命令 | 必填参数 | Formula JSON |
|---|---|---|
| `+field-create` | `--base-token --table-id --json --i-have-read-guide` | `name`、`type:formula`、`expression`；可选 `description`、`style` |
| `+field-update` | `--base-token --table-id --field-id --json --i-have-read-guide --yes` | 完整可写定义；`style` 省略保留、null 恢复自动 |
