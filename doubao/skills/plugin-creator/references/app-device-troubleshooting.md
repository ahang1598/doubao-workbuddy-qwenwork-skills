# 豆包小程序插件真机 JSB 排障

## JSB 查询报错

| 错误码 | 排查方法 |
| --- | --- |
| `TARGET_NOT_FOUND` | 用 `dbx app devices status --json` 获取当前页面或卡片的 `clientId:sessionId`。重新打开页面后重新获取 target。 |
| `TARGET_AMBIGUOUS` | 从错误返回的实例中确认目标。若实例可由 `--dev-id` 唯一定位，查询时传入该值。 |
| `AGENT_INSPECTOR_UNAVAILABLE` | 确认 `dbx dev --app --agent` 正在运行，查询时的 `--dev-id` 与启动参数一致。 |
| `JSB_UNSUPPORTED` | 确认当前会话和运行时支持 JSB 日志采集。 |

## 页面启动阶段的 JSB 记录缺失

Android 真机上，页面启动时早于采集开启的 JSB 调用可能成功返回，但 CLI 和桌面 JSB 面板都查不到这批记录。采集开启后只记录后续调用。

用 `dbx app devices status` 核对当前页面的 target。页面就绪后重触发调用，再用 `dbx app devices list-jsb-calls --target <clientId:sessionId>` 或桌面 JSB 面板检查。排查首屏时，以调用处的发起和返回日志为准。
