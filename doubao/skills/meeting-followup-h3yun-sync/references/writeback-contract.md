# 氚云写回契约

## 写回前置条件

只有以下条件全部满足，才允许进入写回确认：

- 氚云 MCP 连接检查通过；
- 氚云凭据状态可用，且不展示 Secret；
- 客户信息表、跟进计划表、跟进记录表的 SchemaCode 和结构已从用户级 `~/.doubaowork/MEMORY.md` 复用，或已通过 `h3yun_search_form_node` + `h3yun_get_bizobject_schema` 获取并保存；
- 目标跟进记录表和客户信息表 SchemaCode 已确认；
- 所有写入字段编码、类型、长度、关联方向和可写性已确认；
- 每个待写字段的 `writeInput.disposition` 与 `writeInput.inputType` 已读取，值格式按契约组装；
- 长文本字段的 `definition` 已读取，生成内容的章节、维度、量纲、字数上限和结论枚举与之对齐；
- 目标客户已由用户确认，或用户明确提供了客户 ObjectId；
- 预览内容已生成，包含字段白名单、记录数和摘要指纹；
- 重复检查已完成或明确说明无法执行的原因。

## 客户对话内确认字段

- 客户名称；
- ObjectId；
- 公司或联系人；
- 匹配方式；
- 匹配证据；
- 置信度；
- 会议来源和时间；
- 确认、改选、未匹配、取消操作。

## 写回对话内确认字段

- `previewBatchId`；
- `previewDigest`；
- 目标 SchemaCode；
- 目标客户 ObjectId；
- 记录数量；
- 字段编码白名单；
- `submit` 模式，默认 `true`，即“已生效”；
- 如需草稿，必须由用户在当前对话内确认明确选择 `submit=false`；
- 重复检查结果；
- 用户明确确认按钮。

## 值格式契约

- `writeInput.disposition = notAccepted` 的系统字段一律不写入；
- `referenceId`（`refSingle`）与 `organizationId`（`staffSingle`）传**单字符串**，传数组会报 `100303`；只有多值字段才用数组；
- `optionLabel` 传选项中文标签，标签先从现有记录读取核实，不猜；
- `dateTimeText` 传 `YYYY-MM-DD HH:mm:ss`；
- 字段编码大小写敏感，逐字复制 schema 的 `fieldCode`。

## 创建规则

- 用户明确确认写回后，使用 `mcp__chuanyun__h3yun_create_bizobject` 创建跟进记录；
- 参数结构为 `{ schemaCode, submit, bizObject }`；不存在 `IsSubmit` 或 `data` 参数；
- 默认 `submit=true`，使新建数据直接处于“已生效”状态；
- 只有用户明确要求草稿时，才使用 `submit=false`；
- 不使用 OpenAPI、HTTP 直连或任何猜测的创建路径替代；
- **一次性写全所有字段**：部分长文本字段（已实测 `BNATAssessment`、`DemandResolutionRate`、`SalesCommunicationReviewScore`）提交后不可更新，update 会返回 `200213`，且该限制在 schema 中不可见，禁止“先建骨架再补字段”；
- 多条记录按稳定顺序串行创建；
- 不自动重试、不并发、不自动回滚；
- **禁止在生产表试错**：已提交记录常因 `200202` 无法删除，试错会留下永久垃圾数据。格式不确定时先查 schema，仍不确定则请用户确认，或经同意后用 `submit=false` 建一条草稿验证并立即清理；
- 超时或断连记为 `UNKNOWN`，先查询再决定；
- 成功响应不能替代写后核验。

## 写回失败处理

写回失败时按以下顺序处理：

1. 先调用**氚云表单字段权限工具**（`mcp__chuanyun__h3yun_get_bizobject_schema_acl`）查询目标表单各字段的**可写性、必填属性、字段类型与长度**；
2. 依据返回结果核对：必填字段是否漏传、不可写字段是否误传、值格式（字符串/日期/label）是否符合字段类型；
3. 修正后**重新组织写入参数再写回**；
4. 仍失败则结合 `writeInput` 的 `disposition` / `inputType` 检查值格式，记录 `FAILED` / `UNKNOWN`，不自动重试、不并发。

## 写后核验

重新读取新建记录，至少核验：客户关联、跟进时间、跟进内容摘要、商定下一步、评分摘要和来源标识。只有关键值一致时标记 `VERIFIED`。

## 写回结果展示（强制）

- 写回核验通过（`VERIFIED`）后，**必须在会话中向用户展示数据详情链接**（用户 2026-08-26 明确要求，每次写回必须执行）；
- 链接格式固定为 `https://www.h3yun.com/nx/form-detail?schemaCode=<表单编码>&bizObjectId=<记录ID>`：`<表单编码>` 为目标 SchemaCode（如 `D296104FollowupRecord`），`<记录ID>` 为写回记录的业务对象标识；
- 该链接同时写入交付 HTML 的写回区（第八章），便于用户点击直达氚云记录详情页；
- 展示示例：`https://www.h3yun.com/nx/form-detail?schemaCode=D296104FollowupRecord&bizObjectId=577c31d5-af38-4136-a2d1-b49882a8e1e7`。

## 状态

- `VERIFIED`：创建并核验一致；
- `NOOP`：重复检查发现已存在，不创建；
- `FAILED`：明确失败且未创建；
- `UNKNOWN`：请求结果无法判定；
- `BLOCKED`：缺确认、结构、权限或匹配条件；
- `SKIPPED_AMBIGUOUS`：客户候选不唯一；
- `SKIPPED_UNMATCHED`：没有可靠客户匹配。
