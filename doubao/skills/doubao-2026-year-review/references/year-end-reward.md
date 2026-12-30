# 在年度回顾附件上方展示抽奖卡片

仅在支持的豆包 PC 版或豆包工作独立端个人账号工作任务中执行。已知活动关闭或账号不适用时跳过。按[交付顺序](work-review.md#交付)，只在正式报告校验成功且尚未发送附件时处理本步。若已发送附件，将状态记为 skipped_after_attachment，不再查奖或补卡。

## 抽奖步骤状态文件

正式报告写入并校验成功后，渲染器在本轮私有 WORK 目录创建 `reward_state.json`。查奖步骤严禁创建、补写或重置标识。文件缺失、损坏或不属于本轮时直接跳过，不搜索或调用抽奖工具。文件只记录本轮编号、状态和资格结果，不交付给用户。后续更新保留 `runId`，先写临时文件再替换。字段示意：

{
  "version": 1,
  "runId": "本轮编号",
  "query": {
    "status": "not_started",
    "tool_call_id": "",
    "error_code": null,
    "is_error": null,
    "campaign_code": "",
    "can_draw": null,
    "win_status": null
  },
  "delivery": {
    "card_emitted": false,
    "report_sent": false,
    "fixed_text_sent": false
  },
  "end_state": ""
}

`query.status` 只允许：`not_started`、`calling`、`succeeded`、`failed`、`unknown`。若当前环境没有可写的 WORK 目录，退回后文“无状态文件时的历史匹配规则”，仍遵守最多一次查询。

## 第一步：按状态决定是否查询

1. 先看 `delivery.report_sent` 或本次消息记录：报告附件已经发出时，写 `end_state=skipped_after_attachment` 并结束，不查询、不补卡。
2. 读取 `query.status`：
   - `succeeded`：禁止再次查询，直接使用文件中的 `error_code / can_draw / win_status` 进入交付顺序判断。
   - `failed` 或 `unknown`：不重试、不补查，按“无卡片”继续发送报告和固定文字，最后写 `end_state=quiet_no_card`。
   - `calling`：先在可见工具记录里按 `tool_call_id` 或工具结果找回原调用。能找到结果就解析并更新为 `succeeded/failed`；找不到（包括上下文已压缩、无法确认第一次是否已到达服务端）时，不得发起第二次调用，更新为 `unknown`，按“无卡片”交付。第一次调用可能已经成功并出卡，重复调用会产生第二张卡。
   - `not_started`：先执行 `python3 -S scripts/runner.py scripts/render.py --request WORK/request.json --work WORK --begin-reward`。当且仅当本次命令返回 `canQuery=true` 才进入第 3 步；脚本已将本轮标识改为 `calling`。其他结果或命令失败均跳过，不手动改状态后重试。工具返回后记录实际调用 ID、结果和 `succeeded/failed` 状态，再继续交付。
3. 一次查询的调用规则：
   - 目标工具固定为 `doubao_ug_lottery.get_lottery_detail`（模型侧名称可能是 `mcp__doubao_ug_lottery__get_lottery_detail`），参数固定为 `{}`。
   - 工具已在可调用列表时直接调用一次；不在列表时，先 `tool_search` 一次并确认归属为「年终彩蛋」/`doubao_ug_lottery`，再通过 `execute_defer_tool` 执行一次。`execute_defer_tool` 的返回就是最终资格结果，不是预查；返回后即使原生工具变为可直接调用，也禁止改用原生名再调一次。
   - 禁止传 `campaign_code`，禁止在拿到 `campaigns` 后用活动编码再查一次详情，禁止并发调用或换函数名重试。
   - 识别历史调用时，以下形态都算同一次：原生工具调用；`execute_defer_tool` 且 `toolName` 指向该工具；对应的 `role=tool` 返回；已生成的 MCP Apps 卡片块。`tool_search` 只算检索，不算查询。
4. 身份信息由平台传递，不写入状态文件以外的回顾正文、聊天记录或个人资料。

## 第二步：按结果和交付标记发送

仅当 `isError` 不为 `true`、`structuredContent.errorCode` 为数字 `0`，且 `structuredContent.data.campaigns` 不为空时，取第一个活动，按其结果处理。每个交付动作完成后立即把对应标记置为 `true`；若中途进入新轮次，从第一个未完成标记继续，不重新查询。

- `can_draw=true` 且 `delivery.card_emitted=false`：由宿主根据这唯一一次工具结果展示 MCP Apps 卡片，用户自行点击「立即领取」。不另调展示工具、不拼接卡片链接、不代抽或承诺获奖。卡片发出后记 `card_emitted=true`，随后发报告并记 `report_sent=true`，最后发固定文字并记 `fixed_text_sent=true`；不等待用户操作，也不为确认渲染、刷新状态或同步其他端再次调用查询工具。若进入本分支时 `card_emitted=true`，不要重新查询或补卡，只继续未完成的报告和固定文字。
- `can_draw=false` 且 `participation.lottery_info.win_status=0`：不展示卡片。先发报告并记 `report_sent=true`；最后一条文字在同一条消息开头说明已参与但未中奖并送一句鼓励，再接原样固定回复，完成后记 `fixed_text_sent=true`。提示可以写成「你已经参加过这次抽奖啦，这次没中奖。愿你新的一年常有小惊喜！」
- `can_draw=false` 且 `participation.lottery_info.win_status=1`：不展示卡片。先发报告并记 `report_sent=true`；最后一条文字先写“你已经参加过这次抽奖，可以去「服务通知」查看你的奖励。”再接原样固定回复，完成后记 `fixed_text_sent=true`。

其他情况（查询失败、结果不可解析、无明确抽奖结果、宿主未能展示抽奖入口、状态为 `unknown`）均安静结束：不推测中奖情况，不重试、不排查、不提示活动错误，直接发送年度回顾附件和固定文字。活动卡片和奖品提示只在聊天里展示，不写入 HTML 或分享海报。
