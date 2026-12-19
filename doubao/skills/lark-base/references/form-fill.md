# 分享表单详情与提交协议

## 目录

- [职责与阅读依赖](#职责与阅读依赖) · [操作导航](#操作导航) · [填写前置与分享标识](#填写前置与分享标识)
- [读取表单详情](#读取表单详情form-detail) · [构造提交内容](#构造提交内容) · [提交表单](#提交表单form-submit)

## 职责与阅读依赖

维护通过分享链接读取详情、构造内容和提交表单的协议。提交授权、真实答案准备和核验范围按 [Form Scene](../scenes/form.md#填写与提交)，复用已确认目标。

## 操作导航

| 动作 | 入口 |
|---|---|
| 定位表单 | 从分享链接[提取 `share_token`](#提取分享标识share_token) |
| 读取题目、必填、显隐、附件所需 Base token | `+form-detail` |
| 构造普通值、附件、时区 | `fields`、`attachments`、`--timezone` |
| 填写“其他”或普通选项的补充文本 | [补充文本填写](#补充文本填写) |
| 识别签字题、提交签名图片 | [签字题](#签字题) |
| 提交或预览 | `+form-submit`、`--dry-run` |
| `800004014`、超时或网络错误后判断是否已提交 | [结果不确定时的查询与重试](#结果不确定时的查询与重试) |

## 填写前置与分享标识

### 提交边界、权限与限流

- 仅通过分享模式 `share_token` 填写普通字段、上传本地附件；不接受 `base_token + table_id + view_id` 管理定位。`form_id` 仅用于管理，不得用 Base、table 或 form ID 拼分享链接。
- `+form-submit` 是 `high-risk-write`：传 `--yes`；否则返回 `confirmation_required` 并以非零码退出。`--dry-run` 除外。该 CLI flag 不扩大 Scene 授权。
- 权限：提交需 `base:form:update`；fields 或 attachments 非空时需 `base:form:read`，内部只读一次分享详情检查补充关系；有本地附件才额外需 `docs:document.media:upload`，不读 owner 全表或全部字段。真实网关仍验证填写权，无权访问不放行。限流：单应用 20 QPS、单用户 5 QPS。
- 普通附件非空 `accepted_file_types` 按实际内容匹配 image/video；空文件与未知受限类型拒绝，伪装后缀不能改变类别。普通附件省略、null 或 [] 按 Web 默认不限类型；签字不受普通附件开关限制，仅接受 PNG，类型限制仍由服务端校验。媒体开关仅是 CLI 上传前本地内容检查，不承诺后端所有提交入口强校验，也不以 Editing 灰度作为发布前置。
- 提交依赖当前有效的 `+form-detail` 结果：核对类型、必填、显隐并取得附件所需 `base_token`；结果仍有效时不重复读取。

### 提取分享标识（share_token）

取分享 URL 路径最后一段作为 `--share-token`：

```text
https://www.example.com/share/base/form/shrbcvST8eZy0vk8zjVZ1CAXNye
```

上例 `share-token` 为 `shrbcvST8eZy0vk8zjVZ1CAXNye`。

## 读取表单详情（+form-detail）

只读读取题目结构、必填、显示条件及附件所需 Base token：

```bash
lark-cli base +form-detail --share-token "<share_token>" --format pretty
```

### 详情返回与读取重点

| 字段 | 动作/含义 |
|---|---|
| `base_token` | 有附件时传给 `+form-submit --base-token` |
| `questions[].id` | 题目标识，通常对应字段 ID |
| `questions[].title` | 按真实返回作为提交字段名/题目名 |
| `questions[].type` | 按[普通字段值](#普通字段值fields)构造；`formula` / `lookup` 是只读计算题，不提交值 |
| `questions[].required` | 判断必填 |
| `questions[].filter` | 判断可见性；不提交隐藏题 |

类型动态配置包括 `select.options` / `select.multiple`、`number.style`、`datetime.style.format`、`user.multiple`；详情还可能含 `link.link_table`、`formula.expression`、`lookup.from/select/where/aggregate` 等元数据。

出现元数据不代表该类型可创建为题目或可手动提交，按下文写入边界处理。

**识别只读计算题**：`type` 为 `formula`（带 `expression`）或 `lookup`（带 `from` / `select` / `where`）的题目由系统计算，填写人不作答；`+form-questions-list` 返回的题目同样按此识别。

**识别签字题**：`+form-detail` 返回 `{"type":"attachment","style":{"type":"signature"}}`，直接按详情识别，无需管理接口或按题名猜测；普通附件返回 `accepted_file_types`。

### 填写时的显示条件（filter）

```json
{"conjunction":"and","conditions":[{"field_name":"状态","operator":"is","value":["已确认"]},{"field_name":"金额","operator":"isGreater","value":[1]}]}
```

- `conjunction`：`and` 表示全部满足，`or` 表示任一满足；`field_name` 引用其他题目的 `title`。
- `operator`：`is`、`isNot`、`contains`、`doesNotContain`、`isEmpty`、`isNotEmpty`、`isGreater`、`isGreaterEqual`、`isLess`、`isLessEqual`；`isEmpty` / `isNotEmpty` 不传 `value`。
- 附件题的 filter 仅适用 `isEmpty` / `isNotEmpty`。当前填写值不满足 filter 时视为隐藏，不放入 `--json.fields` 或 `--json.attachments`。

## 构造提交内容

`--json` 为对象，按需包含 `fields` 和 `attachments`。

### 普通字段值（fields）

- 仅提交当前分享表单真实存在、可见、可填写的题目。文本、数字、日期、人员、地理位置复用 [Record CellValue](record-cell-values.md)；Form 单选传字符串，多选传字符串数组。
- 创建/复用题目仅按[题目支持类型](form-questions.md#创建请求与支持类型)，不得从值示例反推创建能力。公式、Lookup、系统字段不手动填写。
- 公式、查找引用题放进 `fields` 时，网页端提交会静默忽略，CLI 链路会拒绝整次提交，报 `unsupported field type: <类型码>, field name: <题名>`（参数校验类错误，不落库）；遇到时从 `fields` 中去掉这些题目再提交，不要换写法尝试赋值。
- 实际为 Phone 样式的题目按 Phone 规则提交：值必须是至少含一位数字的字符串，可含数字、`+`、`-`、空格和圆括号；失败时保留用户原值，不改写号码或改型重试。普通 `text` 电话字段按普通文本提交。
- 超链接题的值是完整的 URL 字符串，不是对象；非法 URL 会被拒绝。
- 自动编号、公式、查找引用、创建/修改人、创建/修改时间等系统字段或计算题由系统填入，无需也不能手动传入。
- 旧表单或其他入口创建的特殊题型，先按当前详情和服务端能力核实可填写性，再传对应 CellValue。本地 dry-run 或普通记录支持该类型，不证明表单提交支持。
- 不支持的关联收集走[输入与业务关联](../scenes/form.md#输入与业务关联)。

```json
{"文本字段":"内容","电话字段":"13800000000","超链接题":"https://example.com","数字字段":12.5,
 "单选字段":"选项A","多选字段":["选项A","选项B"],"时间字段":"2026-04-27 14:30:00",
 "人员字段":[{"id":"ou_7094d131420c8749632145f08fbf114a"}],
 "地理位置字段":{"lng":116.397428,"lat":39.90923}}
```

附件不得放入 `fields`，也不得在其中传 `file_token` 或其他附件格式。

### 补充文本填写

先读 `+form-detail` 中可见父题的 `option_extra_input`，使用真实 `related_field_name` 作为 `fields` 的键，单独提交字符串。关联 Text 不作为独立题目，不返回无关隐藏列、原始 exInfo 或历史值；不因题目列表没有该 Text 就另建一道题。配置关系见[其他与普通选项的补充文本](form-questions.md#其他与普通选项的补充文本)。

父题仍按选项名称提交：单选为字符串，多选为字符串数组；补充文本与父题放在同一次 `+form-submit` 的 `fields` 中，不用 `{option,text}` 对象，也不把自由文本当新选项名。

```bash
lark-cli base +form-submit --share-token "<share_token>" \
  --json '{"fields":{"兴趣":["运动","其他"],"兴趣补充":"天文摄影"}}' --yes
```

“兴趣”“其他”“兴趣补充”仅作示例，题名、选项名及关联列名均以当前分享详情为准。

- 父选项选中且关系 `required:true` 时，补充 key 必须存在、值为非空白字符串；可选关系可省略补充 key。该 `required` 只约束选中此选项时的补充文本，不等于整题必填。
- 未选父选项却传补充文本、补充值非字符串、使用中的关系显式 invalid／目标损坏或列名歧义，CLI 在提交前拒绝；有效分享关系可省略 status。按当前详情修正，不猜列名或重建关联列。普通未知 key 和原题目规则仍由服务端权威校验。
- 取消映射后，该 Text 不再是合法表单 key；不继续提交该 key，不删原选项、关联 Text 或历史值。
- 选择与补充文本分别写入原生独立列。`--dry-run` 仅预览 detail → submit（有附件时 detail → upload → submit），不联网或创建记录，不能代替真实提交验收；结果未知按[查询与重试](#结果不确定时的查询与重试)处理。

### 附件上传（attachments）

把附件字段放在顶层 `attachments`，值为本地文件路径数组（不是 token）：

```json
{"attachments":{"附件字段名":["./report.pdf","./photo.png"],"另一个附件字段":["./doc.docx"]}}
```

CLI 依次执行：校验全部文件存在、大小 ≤2GB 且为常规文件；以并发上限 5 上传到 Base Drive Media，并对跨字段重复路径去重；取得 `file_token` 后合并进最终提交。JSON 含 `attachments` 时必须传详情返回的 `--base-token`。

区别于 [Record 附件协议](record-attachments.md)：Record 用独立命令 `+record-upload-attachment`；`+form-submit` 只接收 `attachments` 中的本地路径并自动完成校验、上传、取 Token、合并写入。

### 签字题

签字题（`attachment` + `style.type=signature`）放在 `attachments` 中，仅接受用户提供的 PNG 图片路径（需要 `--base-token`）。CLI 原样上传，不转换格式；普通附件媒体开关不适用签字题。

```json
{"attachments":{"本人签字":["./signature.png"]}}
```

- 识别签字题见 [详情返回与读取重点](#详情返回与读取重点)，仅使用分享详情中的真实题型与样式。
- 后端仅接收 PNG，非 PNG 与超过张数上限仍由服务端拒绝。上传成功不等于提交成功，超时先对账，不重放未知写入。
- 只能使用用户提供的签名图片。用户没有提供时向用户索取；不得自行生成、绘制、合成或伪造签名图片，也不得拿其他图片代替。
- 签字题必填时不传会被拒绝；用户拿不出签名图片时如实报告无法提交，不绕过。
- 这是表单提交口径；记录写入时签字单元格只读，见 [签字附件限制](record-attachments.md#签字附件限制)。

### 相对日期与填写人时区（--timezone）

仅在日期题的 `input_range_limit.earliest/latest` 为相对日期 `dynamic`（今天 / 本周一 / 本月初等），且确切知道填写人时区时传 `--timezone`；用 `+form-detail` 或 `+form-questions-list` 判断。`fixed_ms` 为固定日期，不传。

传 IANA 时区名并保持规范大小写，如 `Asia/Shanghai`、`Asia/Tokyo`；CLI 本地校验，报错后按提示改为规范写法。Base 文档时区优先，存在时忽略传入值；未传且 Base 无文档时区时回落东八区。

## 提交表单（+form-submit）

提交前完成上述授权确认、当前详情读取和 JSON 构造。

### 提交参数与示例

| 参数 | 必填 | 含义 |
|---|---|---|
| `--share-token <token>` | 是 | 分享 URL 路径最后一段 |
| `--base-token <token>` | 有附件时 | 指定附件上传的目标 Base |
| `--json <json>` | 是 | 含 `fields` 和/或 `attachments` 的对象 |
| `--timezone <IANA>` | 否 | 仅用于上述相对日期边界 |
| `--yes` | 是 | 确认高风险写；`--dry-run` 时免传 |
| `--format` | 否 | `json`（默认）/ `pretty` / `table` / `ndjson` / `csv` |
| `--as` | 否 | 本环境仅支持 `user` |
| `--dry-run` | 否 | 预览 API 调用，不执行 |

普通值、附件及相对日期一次提交：

```bash
lark-cli base +form-submit \
  --share-token "<share_token>" --base-token "<base_token_from_form_detail>" \
  --timezone Asia/Shanghai \
  --json '{"fields":{"状态":"已确认","金额":5,"日期":"2026-09-16 12:00:00"},"attachments":{"附件":["./report.pdf"]}}' \
  --yes
```

预览不执行且无需 `--yes`：

```bash
lark-cli base +form-submit --share-token "<share_token>" --json '{"fields":{"状态":"已确认","金额":5}}' --dry-run
```

### 结果不确定时的查询与重试

返回 `800004014`、超时或网络类错误时，提交结果不确定：服务端可能已经落库（带附件提交时服务端处理更久，调用方可能先超时报错而记录已写入）。不要直接重提：

1. 先按本次填写的测试标记或能唯一定位该次提交的字段值，用 `+record-search` / `+record-list` 查询表单底表。
2. 已经落库：沿用该记录并在答复中说明，不重复提交。
3. 第一次没读到：间隔几秒再查询一次（带附件时服务端可能仍在落库）；两次都确认没有落库才重试一次，仍失败按实际错误报告。
4. 当前身份读不到底表、无法确定是否已提交时，报告结果未知，不自动重复提交。

参数校验类错误（如 `800004006`、`800004025`）表示未落库，按报错修正后再提交。

### 提交返回结构

返回 `can_submit_again`（bool），表示当前身份能否再次填写；提交响应记录平台已接受本次提交。用户明确要求核验底表记录时按 [Scene 按需读取](../scenes/form.md#按需读取范围)，结果未知时按上节恢复。

```json
{"ok":true,"data":{"can_submit_again":true}}
```
