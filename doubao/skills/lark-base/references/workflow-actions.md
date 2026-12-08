# 工作流普通动作参数契约

## 目录

- 新增记录（AddRecordAction）、更新记录（SetRecordAction）、查找记录（FindRecordAction）
- 应用截图（AppScreenshotAction）
- 发送消息（LarkMessageAction）、发送邮件（LarkEmailAction）、HTTP 请求（HTTPClientAction）
- 延迟（Delay）、生成文本（GenerateAiTextAction）、分析数据（AIAnalysisAction）

## 新增记录（AddRecordAction）

必填：`table_name`（目标数据表名）；`field_values`（RecordFieldValue[]）。

```json
{"table_name":"订单表","field_values":[
  {"field_name":"客户名称","value":[{"value_type":"text","value":"客户A"}]},
  {"field_name":"金额","value":[{"value_type":"number","value":100}]},
  {"field_name":"创建人","value":[{"value_type":"ref","value":"$.trigger_1.fieldIdxxx"}]}
]}
```

输出：[节点输出](workflow-outputs.md#addrecordaction新增记录)。

## 更新记录（SetRecordAction）

必填：`table_name`（目标数据表名）；`field_values`（RecordFieldValue[]）。

可选参数：`max_set_record_num`（最大更新数，默认 100，范围 1-15000）。

必填定位：`filter_info`（RecordFilterInfo）与 `ref_info`（RefInfo，引用前置步骤记录）二选一，不得同时缺失或同时非空。

按目标选一个完整 `data`。替换真实表名、字段和选项。按条件更新：

```json
{"table_name":"订单表","max_set_record_num":10,
 "field_values":[{"field_name":"状态","value":[{"value_type":"option","value":{"name":"已完成"}}]}],
 "filter_info":{"conjunction":"and","conditions":[{"field_name":"状态","operator":"is","value":[{"value_type":"option","value":{"name":"待处理"}}]}]}}
```

引用前置触发记录更新：`ref_info` 步骤必须在同一流程前序链中，且记录属于目标表。

```json
{"table_name":"订单表","max_set_record_num":1,
 "field_values":[{"field_name":"状态","value":[{"value_type":"option","value":{"name":"已完成"}}]}],
 "ref_info":{"step_id":"step_trigger"}}
```

查找后更新时，先确认用户要求的记录范围。

- **首条或唯一一条**：`$.find.firstfieldsRecord` 只引用第一条匹配记录。更新节点写 `"ref_info":{"step_id":"find"}` 时也只取第一条。要求唯一匹配时，先检查 `$.find.recordNum == 1`。
- **全部命中记录**：`$.find.fieldRecords` 是本次查找返回的记录集合。用它作为 `Loop.data` 的数据源，把更新节点放在循环体内，令其 `ref_info.step_id` 指向循环步骤。每次更新当前记录，可设 `max_set_record_num: 1`。需要对同一批记录统一赋值时，也可用等价的 `filter_info` 直接批量更新。见[查找后更新全部命中记录](workflow-examples.md#查找后更新全部命中记录)。
- 用 `+workflow-get` 核对更新节点的目标范围，并检查 `max_loop_times` 或批量写入的 `max_set_record_num` 能覆盖预计命中量。

输出：[节点输出](workflow-outputs.md#setrecordaction更新记录)。

## 查找记录（FindRecordAction）

必填：`table_name`（目标数据表名）；`field_names`（检索字段名列表，至少一个）。

可选参数：`should_proceed_when_no_results`（无结果时是否继续后续步骤，默认 `true`）。

必填定位：`filter_info`（RecordFilterInfo）与 `ref_info`（RefInfo）二选一，不得同时缺失或同时非空；省略定位不表示读取全表。

`ref_info.step_id` 必须来自目标表的有效前序记录步骤，不会沿关联字段自动跳表。跨表时，用 `filter_info` 按真实关联值或稳定业务键定位目标，并按业务要求检查 `recordNum`；取得目标表记录后，后续更新才能引用该查找步骤。

筛选关联字段时，ref 提供的记录所属表须与该关联字段指向的表一致。按已有输出协议引用来自该关联目标表的记录，或用稳定业务键定位。关联引用报错时，先核对引用路径、记录所属表及关联字段指向的表，不放宽业务筛选或改查全表。

`max_set_record_num=1` 仅限制数量，不证明查找唯一或对象正确。完整路径见[跨表唯一定位与更新](workflow-examples.md#跨表唯一定位与更新)。

```jsonc
{"table_name":"客户表","field_names":["客户名称","状态"],
 "should_proceed_when_no_results":true,
 "filter_info":{/* RecordFilterInfo */}}
```

输出：[节点输出](workflow-outputs.md#findrecordaction查找记录)。

## 应用截图（AppScreenshotAction）

必填 `app_name`（当前 Base 所在 Workspace 内可访问应用的准确名称）、`page_name`（该应用中可访问页面的准确名称）。名称来自用户或已有 `+workflow-get` 配置；目标不明确时先确认，查找失败核对名称、Workspace 和权限。

```json
{"app_name":"销售应用","page_name":"订单看板"}
```

图片输出见 [应用截图输出](workflow-outputs.md#appscreenshotaction应用截图)；消息与邮件的使用限制见 [图片与智能总结引用](workflow-message-email.md#图片与智能总结引用)。

## 发送消息（LarkMessageAction）

### 参数与约束

| 字段 | 必填 | 说明 |
|------|------|------|
| `receiver` | 是 | ValueInfo[] |
| `send_to_everyone` | 是 | 是否发送给所有人；须与 `receiver` 分别核对，不能只检查指定接收对象而漏看此开关 |
| `title` | 否 | TextRefItem[] 消息标题 |
| `content` | 普通正文时必填 | 有序 text/ref 数组 |
| `attachments` | 否 | 附件引用数组，见 [附件](workflow-message-email.md#附件) |
| `btn_list` | 是 | 按钮列表，不需要时为空数组 |

新建消息节点通常同时填写 `data.title`（卡片标题）和正文。用户明确要求标题留空时可省略，否则按通知用途补简短标题。注意顶层 `title` 用于命名节点，卡片标题写在 `data.title`。

`ButtonConfig`：`text`（string 按钮文字）；`btn_action`（string：`addRecord` / `setRecord` / `openLink`）；`link`（ValueInfo[]，用于 `openLink`）；`table_name`（string，`addRecord` 必填，先查询真实表名）；`record_values`（RecordFieldValue[]，用于 `addRecord` / `setRecord`；`openLink` 不传此参数）。

富文本、图片与智能总结引用、多记录展示、标题背景色及按钮扩展（样式、触发 Workflow、修改前序记录、防重复点击、互斥）见 [消息与邮件](workflow-message-email.md)。新建需要这些能力，或更新前 GET 中已有 `rich_text_content`、图片／多记录引用、`title_template_color`、按钮扩展字段时，先读对应章节并保留原配置。

### 接收人约束

- 人员、群常量使用 [ValueInfo](workflow-values.md#基础值valueinfo) 的真实身份标识。查人员运行 `lark-cli contact +search-user`；查当前用户运行 `lark-cli contact +get-user`，不传 `--user-id`，读取 `.data.user.open_id`。
- 动态人员接收人须引用普通或系统人员字段，不得改用常量；各执行路径见[人员字段引用](workflow-outputs.md#人员字段引用)。关联字段不能作为接收人，须取关联记录的人员字段。
- 不得用公式或查找引用字段作接收人：它们可能通过创建校验，但运行时不发送。
- `receiver` 报 path 不存在时，按 `+field-list` 的字段 ID 修正 `ref` 路径。本轮新建的触发表没有该职责的人员字段时，先加 `{"type":"user"}` 字段并填值，不得改成当前用户的 open_id。

以下示例仅用于已唯一解析的具体人员常量。职责人动态通知按上述约束选择 `ref`，结构见[人员引用示例](workflow-outputs.md#人员字段引用)，不得沿用固定 `receiver`。

```json
{"receiver":[{"value_type":"user","value":{"id":"ou_xxxx"}}],"send_to_everyone":false,
 "title":[{"value_type":"text","value":"订单通知"}],
 "content":[{"value_type":"text","value":"客户 "},{"value_type":"ref","value":"$.trigger_1.fldCustomerName"},{"value_type":"text","value":" 创建了订单"}],
 "btn_list":[{"text":"查看详情","btn_action":"openLink","link":[{"value_type":"text","value":"https://example.com"}]}]}
```

输出：[节点输出](workflow-outputs.md#无输出的操作节点)。

## 发送邮件（LarkEmailAction）


发送飞书邮件，与 `LarkMessageAction` 同属普通 Action，可通过 `next` 串联到工作流主链，也可作为 AI Agent 工具。发件人由服务端按工作流创建者初始化，不提供切换发件人的 CLI 参数。

| data 字段 | 说明 |
|---|---|
| `to` | 收件人数组；邮箱使用 `{"value_type":"text","value":"name@example.com"}`；也支持已解析的 user/group 或合法 ref |
| `cc` / `bcc` | 抄送 / 密送，格式同 `to` |
| `subject` | 主题，text/ref 数组 |
| `content` | 普通正文，有序 text/ref 数组 |
| `attachments` | 附件引用数组，每项均为 `ref`；见 [附件](workflow-message-email.md#附件) |
| `show_source` | **必填 boolean**，是否展示来源；必须显式传 `true` 或 `false`，不能省略或传字符串 |

创建邮件节点时，用户未要求展示来源可显式使用 `show_source:false`；更新时保留完整 GET 中原有布尔值，除非用户要求修改。`--dry-run` 通过不代表服务端接受缺失的必填字段。最小邮件 `data` 示例（收件人须替换为实际解析结果）：

```json
{
  "to": [{"value_type": "text", "value": "name@example.com"}],
  "subject": [{"value_type": "text", "value": "业务通知"}],
  "content": [{"value_type": "text", "value": "请查看本次通知。"}],
  "show_source": false
}
```

先解析实际收件人并完整配置主题和所选正文模式。富文本、图片与智能总结及附件见 [消息与邮件](workflow-message-email.md)；更新 GET 已含相关配置时先读对应章节并保留。收件范围、附件类型、邮箱授权和额度由服务端校验。作为 Agent 工具时，挂载和调用说明见 [普通 Action 工具](workflow-ai-agent.md#普通-action-工具)。

## HTTP 请求（HTTPClientAction）

必填：`url`（ValueInfo[]，支持 `text` / `ref` 拼接）。

可选：`method`（`GET` / `POST` / `PUT` / `PATCH` / `DELETE`，默认 `POST`）；`queries`（KeyValue[] 查询参数）；`headers`（KeyValue[] 请求头）；`body_type`（`none` / `raw` / `form-data` / `form-urlencoded`，默认 `raw`）。

`raw_body`（ValueInfo[]）仅用于 `body_type=raw`；`form_body`（KeyValue[]）仅用于 `body_type=form-data` 或 `body_type=form-urlencoded`；`response_type` 可为 `none` / `text` / `json`，默认 `json`；`response_value` 是 JSON 字符串形式的响应示例，仅 `response_type=json` 时必填。

`KeyValue`：`key` 为 string 参数名/请求头名；`value` 为 ValueInfo[] 参数值/请求头值，支持 `text` / `ref`。

```json
{"method":"POST","url":[{"value_type":"text","value":"https://api.example.com/webhook"}],
 "queries":[{"key":"source","value":[{"value_type":"text","value":"workflow"}]}],
 "headers":[{"key":"Content-Type","value":[{"value_type":"text","value":"application/json"}]}],
 "body_type":"raw","raw_body":[{"value_type":"text","value":"{\"record_id\":\""},{"value_type":"ref","value":"$.step_1.recordId"},{"value_type":"text","value":"\"}"}],
 "response_type":"json","response_value":"{\"success\":true,\"message\":\"data fetched successfully\"}"}
```

输出：[节点输出](workflow-outputs.md#httpclientactionhttp-请求)。

## 延迟（Delay）

必填：`duration`（延迟分钟数，范围 [1, 120]）。

```json
{"duration":30}
```

输出：[节点输出](workflow-outputs.md#无输出的操作节点)。

## 生成文本（GenerateAiTextAction）

必填：`prompt`（TextRefItem[]，支持 `text` / `ref`）。

```json
{"prompt":[{"value_type":"text","value":"请总结以下内容："},{"value_type":"ref","value":"$.step_1.fieldxxx"}]}
```

输出：[节点输出](workflow-outputs.md#generateaitextactionai-生成文本)。

## 分析数据（AIAnalysisAction）

必填：`analysis_task`（TextRefItem[]，支持 `text` / `ref` 混排，至少一项有效内容）；`identity_type`（`maker` 固定流程身份 / `triggerPersonal` 流程触发者）。

可选：`analysis_table_names`（string[]，`[]` 或省略表示当前 Base 全部数据表）；`output_instruction`（仅支持纯文本）。

```json
{"analysis_task":[{"value_type":"text","value":"分析订单趋势"}],
 "analysis_table_names":["订单表","客户表"],"identity_type":"maker",
 "output_instruction":"先给结论"}
```

输出：[节点输出](workflow-outputs.md#aianalysisactionai-分析)。
