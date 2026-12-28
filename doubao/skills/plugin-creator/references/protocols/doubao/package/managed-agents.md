# Managed Agents 声明

在插件中引用已接入豆包的 Managed Agents（含 OMA / 火山方舟 MA），并说明它负责的业务。远端 Managed Agents 的提示词、版本与可用范围由原托管平台维护，**当前仅企业商店插件可用（标准协议插件与工作台插件均可声明）**。

优先使用用户给出的完整 AgentUID，或从当前会话中用户指定的 `ailypartner://ID` 引用读取。若有多个候选，只需确认选哪一个。缺少目标 ID 时，在豆包内请用户 @ 目标 Managed Agents 并发送，其他工具中请用户粘贴完整 AgentUID。若引用里只有短 ID，先确认完整值再写入。

## 文件位置与最小示例

每个 `com.doubao/agents/<name>.json` 引用一个 Managed Agents。平台只读取该目录的直接子文件，以 `id` 识别目标，文件名用于组织声明。目录可省略，无需在 `plugin.json` 重复登记。

以下内容可保存为 `com.doubao/agents/contract-review.json`；`id` 必须替换为目标 Managed Agents 的完整 AgentUID：

```json
{
  "description": "审阅合同条款，识别风险并提出修改建议。",
  "type": "managed",
  "id": "agent_example"
}
```

## 字段定义

| 字段 | 类型 | 必填 | 约束与取值来源 |
| --- | --- | --- | --- |
| `description` | string | 是 | 1～1024 字符；由开发者描述该 Managed Agents 在当前插件中的职责和适用任务 |
| `type` | string | 是 | 见下方类型枚举；区分大小写，无默认值 |
| `id` | string | 是 | 已有 Managed Agents 的完整 AgentUID，以 `agent_` 开头且后缀非空；不接受短 ID，不自行生成 |

`type` 的枚举：

| 值 | 含义 |
| --- | --- |
| `managed` | 引用已接入豆包的 Managed Agents |

## 文件级与关联约束

- 每包最多引用 5 个 Managed Agents，AgentUID 在包内唯一，与 Skill、MCP 数量分别计数。
- 三个字段均须包含非空白字符；`type`、`id` 不得含首尾空白。
- 文件为 UTF-8 JSON 对象，各层同一对象内不得重复键；未定义字段忽略。
- 名称、头像和可用范围由 Managed Agents 托管平台独立管理，与插件自身可见范围互不影响；用户无须手动添加。平台仅向模型披露当前用户有权使用的 Managed Agents；用户不在其可用范围内时自动隐藏，不影响插件内其他有效 Skill、MCP 能力。
- 声明多个 Managed Agents 时，模型依据各条 `description` 决定路由目标；职责存在重叠或无法判断时，模型会向用户确认，或在同时 `@` 多个插件时并行委派后汇总回答。`description` 须写清「做什么、什么场景触发及边界」，避免直接照搬宣传文案。

## 经 MCP Apps 在主会话展示卡片

仅企业商店插件可用，当前限定二方免授权 MCP（暂不支持需独立 OAuth 的场景）。由于 Agent 间走标准 A2A 通信，Subagent 不能直接向主会话输出 MCP Apps 卡片或透传敏感业务明细，需通过「托管 Subagent + 主端插件包」双产物配合完成上屏：

| 产物 | 放置内容 | 不放什么 |
| --- | --- | --- |
| 托管 Subagent（OMA / MA） | 业务执行工具（查询、催办、提交等）、业务数据访问；执行完成后返回不透明结果引用 `Ref` | 不直接输出卡片本体，不向主会话回传薪资/报销/合同等业务明细 |
| 主端插件包 | `com.doubao/agents/*.json` Managed Agents 声明；`mcp.json` 指向的远程 MCP 服务提供**出卡工具**（如 `render_expense_card(ref)`，通过 `resources/read` 返回 `ui://` MCP Apps 页面）与**卡内自治工具**（如状态刷新） | 不把查询/提交等业务执行工具重复挂到主端插件；MCP Apps HTML 由远程 MCP 服务提供，不放入 `com.doubao/app/` |

- **结果引用 `Ref` 规范**：格式由业务方自定义（如 Job ID、带鉴权 URI、业务主键等），必须同时满足三条性质：① **不透明**（模型无法从中解析业务明细）；② **可解析**（出卡工具可在业务服务端凭 `Ref` 拉取完整渲染数据）；③ **带用户鉴权、TTL 与幂等**（与用户身份和会话绑定，过期或越权时返回确定业务错误码）。
- **数据隔离与边界**：出卡工具返回标准 `_meta.ui.resourceUri` 渲染信封后，端上渲染卡片，但原始 UI 信封和业务明细**不写入主会话模型记忆**（模型仅保留文本投影）。本期仅支持标准 MCP Apps（`ui://`），`doubao/ui.url` 与 Extended Forms 不纳入 A2A 主会话上屏范围。
- **卡内交互与多轮续聊**：纯状态刷新、分页等自治操作由卡片直接调用业务接口；需要业务 Agent 继续处理的动作，通过 `ui/message` 配合 `ui/update-model-context` 携带选中上下文，由主会话回流原 Subagent 任务续聊。
- **上线前自查**：确认 Agent 已在 OMA/MA 发布并配置豆包工作渠道与用户可用范围；插件可见范围与 Agent 可用范围均已核对；主端未错挂业务执行工具；出卡工具文本返回不泄露业务明细；`Ref` 具备鉴权、TTL 与幂等校验。

## 修改与验证

引用和职责描述随插件版本保存；远端 Managed Agents 名称、头像或运行配置变化无需重新发布插件。

CLI 通用打包会保留声明，但没有 Managed Agents 专用本地校验或预览。企业商店工程按 [开发调试](../../../cli/development.md#配置变更的同步边界) 同步后，验证实际账号下的 Managed Agents 可见性与调用。
