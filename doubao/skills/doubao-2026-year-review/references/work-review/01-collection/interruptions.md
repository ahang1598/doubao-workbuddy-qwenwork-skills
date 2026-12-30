# 目录续翻与恢复

## 年界未确认时继续翻页

| 回执 | 下一步 |
|---|---|
| `continue_directory` | 先查本轮已发请求。未发出的新游标按 `nextRequest` 串行取，已有结果只补交，在途或状态不明不重发 |
| `submit_directory` | 执行回执的 `batchCommand`，只交接新增自动记录 |
| `submit_direct` | [直接交接](intake.md#直接交接工具返回)本轮原始目录。已有暂存批次就用 `directFileCommand`。两次匿名空结果完全相同时，交接原调用编号或真实请求以区分重放和游标循环 |
| `await_directory` | 等待原请求返回。已返回就直接交接，不重发 |
| `restore_directory`、`finish_directory` | 沿用原 WORK 恢复，不另建任务 |
| `start_directory` | 仅在从未启动时执行回执的 `beginCommand` |
| `render_recovery` | 确实无法继续时按 `recoveryCommand` [交付简报](../04-delivery/render.md#兜底交付) |

回执只供执行，不作为报告。页数、耗时、上下文长度、重复提交或素材看似足够都不能作为停止理由。每次交付前检查本轮工具是否还有未交接的新返回。有就先处理，旧的兜底决定、数字和草稿随之更新。

## 失败与中断

先[核对原授权](../intake.md#恢复和撤回)。同一任务只用原工作目录。不要再启动首页，不用新的授权事件代替上次点击。

```text
python3 -S scripts/runner.py scripts/pages.py --request WORK/request.json --catalog WORK/catalog.json --resume --brief
```

断点可用时直接恢复。统计或写作目录损坏可从该断点重建。宿主明确的工具失败交接原始错误返回，不补造空页，不重新请求已取得的页面。自动交接有缺口时直接传同轮原件，不要在两种交接方式之间来回尝试。

有可核实的 2026 年记录时，简报明确说明覆盖部分记录。没有可用记录才交付年末手记或统计说明。已完整核实为零条的目录沿用零记录版。授权撤回或用户取消立即停止。
