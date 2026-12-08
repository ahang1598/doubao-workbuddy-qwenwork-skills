# slides history

列出历史版本、按 `history_version_id` 回滚，并查询异步任务状态。`revision_id` 不能直接传给回滚命令。

## 命令

```bash
lark-cli slides +history-list \
  --presentation "$PID" --page-size 20

lark-cli slides +history-revert \
  --presentation "$PID" --history-version-id "$HVID"

lark-cli slides +history-revert-status \
  --presentation "$PID" --task-id "$TASK_ID"
```

`--presentation` 接受 token、Slides URL 或 wiki URL。`+history-list` 的 `--page-size` 范围是 1–20；有更多结果时用返回的 `page_token` 继续。

## 选择版本

`entries[]` 的关键字段是 `history_version_id`、`revision_id`、`edit_time`、`name`、`description`。`edit_time` 是 UTC RFC3339。

- 用户给 `history_version_id`：直接使用。
- 用户给 `revision_id`：分页筛选所有同 revision 候选。命中后最多再拉一页补齐跨页相邻项；结合目标时间选最接近者。无时间且多项无法区分时先让用户确认。
- 用户给时间：默认选不晚于目标时刻的最近一项；用户明确说“最接近”时按绝对时间差。

最终只把选中条目的 `history_version_id` 传给 `+history-revert`。

## 轮询

回滚返回 `task_id` 后即表示任务已创建。若 `status=running`：

1. 等待 `poll_after_ms`；缺失或非法时等 10 秒。
2. 只轮询 `+history-revert-status`，不得因查询失败重发回滚。
3. 临时查询错误最多连续重试 3 次。
4. `done`、`partial_failed`、`failed` 时停止；默认整体上限 5 分钟。
5. 超时只报告仍在运行和 `task_id`，不要描述为失败。

`partial_failed` / `failed` 时报告 `failed_block_tokens`，未经确认不要再次回滚。用户明确要求查看恢复内容或任务状态不明时，再用 `+xml-get` 回读。
