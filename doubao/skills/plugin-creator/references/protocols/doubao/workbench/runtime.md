# Workbench 运行时协议

定义页面与宿主的运行时通信，包括应用导航、启动结果领取、跨服务调用和 Home 上下文。包内配置见 [工作台包协议](configuration.md)。

入口工具声明见 [静态入口与 UI 来源](../mcp/apps/integration.md#静态入口与-ui-来源)，页面消息规则见 [消息与模型上下文](../mcp/apps/runtime.md#消息与模型上下文)。

| 任务 | 阅读位置 |
| --- | --- |
| Takeover 首页初始化握手（含纯静态页，必填） | [首页加载与上下文](#首页加载与上下文)、[宿主初始化握手](configuration.md#宿主初始化握手必填) |
| 在页面中打开另一个应用或使用豆包 Deep Link | [导航请求](#导航请求)、[标准化三段式 Scheme（豆包 Deep Link）](#标准化三段式-scheme豆包-deep-link) |
| 领取启动数据或刷新业务数据 | [能力协商](#能力协商)、[Workbench 调用](#workbench-调用) |
| 读取首页推荐、加载随包资源 | [首页加载与上下文](#首页加载与上下文) |
| 监听常驻页面切走/切回与窗口显隐 | [页面显隐扩展](../mcp/apps/runtime.md#页面显隐扩展) |

## 基础协议与适用范围

本扩展基于 MCP Apps 2026-01-26（SEP-1865）。标准快照、固定提交和许可证见 [协议快照来源](../../specs/SOURCES.md)。描述要求时，`MUST`、`MUST NOT` 和 `MAY` 按 [BCP 14](https://www.rfc-editor.org/info/bcp14) 解释。

| 层 | 沿用开源标准 | 豆包扩展 |
| --- | --- | --- |
| App 与宿主 | JSON-RPC 消息、`ui/initialize` 生命周期、Host Context 与 `CallToolResult` | 工作台能力、Home 上下文、应用导航、启动结果领取和跨服务调用 |

工作台调用使用单独的 `doubao/*` 方法，标准 `tools/call` 的参数和结果沿用 MCP Apps 标准消息。

## 能力协商

当页面由 MCP Server 提供时，宿主与服务器协商标准扩展 `io.modelcontextprotocol/ui`。App 与宿主通过 `ui/initialize` 交换各自能力，App 从返回的 `hostCapabilities.experimental` 读取 `doubao/workbench`，按方法检查能力。以下是同时支持启动结果领取和跨服务调用的 `hostCapabilities` 片段。

```json
{
  "experimental": {
    "doubao/workbench": {
      "startupClaims": true,
      "serverRouting": true
    }
  }
}
```

App `MUST` 在对应标记为 `true` 时才发起该方法。标记缺失或为 `false` 时，页面 `MAY` 继续使用已协商的标准能力，`MUST NOT` 用标准 `tools/call` 代替跨服务调用。

## 导航与 Workbench

### 导航请求

Host Context 的 `openai/deepLink` / `doubao/deepLink` 是 `{url:string}` 的应用内部路径状态；出站 `doubao/deepLink` RPC 用于打开目标应用，二者分开。

`doubao/deepLink` 是 App 发给宿主的 JSON-RPC 请求。`params` 为 `{url:string}`（strict schema），接受 `/chat/extension?...` 形式；当宿主在 `hostCapabilities.experimental["doubao/deepLink"]` 声明 `sslocal.versions`（如 `[1]`）时，也支持 `sslocal://...` Scheme 导航（V1 拒绝 `flow/chat/chat_page` 的 `artifact_info` 参数）。当前宿主等待页面启动完成后返回实际结果，`result` 可含 `instanceId` 和 `placement`（Scheme 路由可返回 `{}`）。遇到不支持该方法而返回 `-32601` 的宿主，App `MUST NOT` 静默改用 `ui/open-link`。

| 目标字段 | 约束 |
| --- | --- |
| `connectorId` / `toolName` | 必填；目标来自真实 Connector 和入口发现 |
| `pluginId` / `entryId` | 可选提示；Host 重新校验归属 |
| `entrypoint` | global/thread/file，缺省 global |
| `clientSessionId` | thread 专用；省略时只从调用方可信会话绑定补齐，无可信绑定则必填，不取当前可见会话 |
| `fileUri` / `fileId` | file 专用，fileUri 必填，fileId 可选；仍需文件授权 |
| `deepLink` | 应用内部单个 `/` 开头的路径，可含 query；禁止 `//`、fragment、反斜线、控制字符及非法百分号编码。缺省保持复用实例当前位置，显式 `/` 才回首页 |
| `placement` | global 为 page；thread/file 为 rightSidebar。缺省按入口选择；链接中的 fullscreen/sidebar 无效 |
| `preferredSidebarWidth` | 正安全整数，CSS px；Host 布局和用户尺寸记忆优先 |

公开导航标识长度 1～4096，禁止首尾空白、控制字符和替换字符。未知、重复 query 字段以及 instance/instanceId/authority/accountKey/resourceUrl/proxyUrl 均不允许。链接不接受 URL source、tool-result、inline 作为新目标。路径变化更新 Host Context，不重放入口工具；来源失效或授权不足时失败。

导航示例，URL 内标识均须来自真实入口发现：

```json
{
  "jsonrpc": "2.0",
  "id": 10,
  "method": "doubao/deepLink",
  "params": {
    "url": "/chat/extension?connectorId=connector-example&toolName=open_workspace&entrypoint=global&deepLink=%2Forders%2Forder-1"
  }
}
```

支持该导航的 Host 等待启动完成后，可返回：

```json
{
  "jsonrpc": "2.0",
  "id": 10,
  "result": { "instanceId": "instance-example", "placement": "page" }
}
```

`instanceId` 是返回信息，不能再作为导航请求的目标参数；App 内部路径快照通过 Host Context 的 deepLink 命名空间更新。

### 标准化三段式 Scheme（豆包 Deep Link）

端内页面跳转与端外唤起统一使用三段式 `<scheme>://<domain>/<business>/<module>`。协议头支持 `sslocal://`（端内通用）、`doubao://`（豆包）、`dola://`（Dola）及 `doubaowork://`（仅 PC 豆包工作）；页面内经 `doubao/deepLink` 调用前须先检查 `hostCapabilities.experimental["doubao/deepLink"].sslocal.versions`。

| 目标页面 | 标准 Scheme | 关键参数与说明 |
| --- | --- | --- |
| 聊天页 | `sslocal://flow/chat/chat_page` | 可选 `conversation_id`（与 `open_new_conversation=1` 互斥）、`model_item_key`；`doubao/deepLink` V1 拒绝 `artifact_info` |
| 插件/工作台/技能商店详情 | `sslocal://flow/agent/skill_store` | 必填 `detail_type`（`plugin` / `workbench` / `skill`）与 `resource_id`；`skill` 须传 `skill_type`、`plugin` 须传 `plugin_type`（`1` 个人、`2` 系统、`3` 企业、`5` 商店），`plugin` 可选 `plugin_version`；`workbench` 不传类型参数 |
| 使用工作台或预填输入框 | `sslocal://flow/agent/workbench` | 必填 `workbench_action=use`、`workbench_plugin_id`，可选 `version`。预填正文用 `input_text`，不要传任何续开应用参数，包括 `entrypoint=global` |
| 使用工作台并续开应用 | `sslocal://flow/agent/workbench` | 在工作台参数基础上，同时传 `connector_id` 和 `tool_name`。可选 `plugin_id`、`deep_link`（整段内部路径编码一次）、`entrypoint`、`placement`。PC 端仅支持全局页面（`global` / `page`）。上述六个续开参数中任意一个都会触发应用校验 |
| 插件应用直达 | `sslocal://flow/agent/plugin_extension` | 必填 `connector_id`、`tool_name`；可选 `plugin_id`、`entrypoint`（默认 `global`，`thread` 绑定会话）、`placement`（`global` 对应 `page`，`thread` 对应 `right_sidebar`）、`deep_link`、`client_session_id`（`thread` 用）、`entry_id`、`preferred_sidebar_width`、`plugin_type`（仅 `global/page` 且带 `plugin_id` 时用于状态预检） |

`chat_page`、`workbench` 与 `plugin_extension`（全页）还可附加输入框子组件参数（参数名与类型须严格匹配，重复参数或非法 JSON 会导致整次输入框参数被忽略）：

- `input_text`（预填正文，与 `auto_send_text` 互斥）与 `selected_text`（须为 `input_text` 内的连续原文子串）；
- `auto_send_text`（请求自动发送；**注意：PC 端当前尚未支持、Web 暂不支持外链、移动端组合输入仅预填不自动发送**）；
- `inline_skills`（JSON 数组：`[{ name, skill_id, skill_type, display_name? }]`）、`inline_plugins`（`[{ plugin_id, plugin_type, plugin_version? }]`）、`inline_workmates`（`[{ agent_uid, name }]`）与 `model_item_key`；按「Managed Agents → 插件 → Skill → 正文」顺序写入。

仅预填并等待用户发送时，从[应用上下文](../mcp/apps/runtime.md#应用上下文)的 `hostContext["doubao/context"]?.pluginId` 读取实际工作台插件 ID，与待填正文一起构造 `doubao/deepLink` 的 `params.url`（缺失时回退到复制入口，不要用 `plugin.json.name` 替代）。

```js
const url = `sslocal://flow/agent/workbench?workbench_action=use&workbench_plugin_id=${encodeURIComponent(workbenchPluginId)}&input_text=${encodeURIComponent(promptText)}`;
```

Scheme 返回 `{}` 时无法确认正文是否已写入。不要据此提示“已填入”，需要复制兜底时保留可手动打开的复制入口。

### Workbench 调用

以下请求由 App 发给宿主。两者共用 `params` 结构，分别要求对应的[工作台能力](#能力协商)。

| 方法 | 语义与条件 |
| --- | --- |
| `doubao/claimStartup` | 要求 `startupClaims`。领取启动时预取的结果，重复领取不会重新执行工具 |
| `doubao/callServerTool` | 要求 `serverRouting`。发起一次新的工具执行，适用于用户主动刷新 |

参数对象定义如下，拒绝未定义的顶层字段：

| 字段 | 类型 | 必填 | 契约 |
| --- | --- | --- | --- |
| `server` | string | 是 | 长度 1～256，包内已批准的 MCP 服务别名 |
| `name` | string | 是 | 长度 1～256，目标服务的真实工具名 |
| `arguments` | object | 否 | 可 JSON 序列化的工具参数，启动匹配时缺省等同 `{}` |

方法结果为标准 CallToolResult，直接含 `content`、可选 `structuredContent`、`isError` 和 `_meta`。它位于 JSON-RPC 的 `result` 中，不再嵌套 `startup` 或第二层 `result`。

server 精确匹配包内 `mcp.json.mcpServers` 的已批准别名，由可信 Host 解析账号和 Connector；App 不能自行指定 endpoint。未知别名返回 `-32602`，`data.code=invalid_server_alias`。标准无 server 的工具和资源请求由包 Host 的 `standardServer` 选择一个可信别名，不能拿标准调用冒充多服务路由。

假设 Host 已声明 workspace 服务的 get_dashboard 启动调用，App 领取其结果：

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "method": "doubao/claimStartup",
  "params": { "server": "workspace", "name": "get_dashboard", "arguments": {} }
}
```

```json
{
  "jsonrpc": "2.0",
  "id": 11,
  "result": {
    "content": [{ "type": "text", "text": "当前有 3 个待办。" }],
    "structuredContent": { "pendingCount": 3 }
  }
}
```

如果 `result._meta?.['doubao/startup']?.status === 'miss'`，表示没有可领取的启动结果。此时 `content` 为空，不能据此判断业务数据为空。

用户主动刷新时，若宿主支持 `serverRouting`，App 可用相同的业务参数发送新的 `doubao/callServerTool` 请求。宿主重新执行工具并返回标准 `CallToolResult`。

```json
{
  "jsonrpc": "2.0",
  "id": 12,
  "method": "doubao/callServerTool",
  "params": { "server": "workspace", "name": "get_dashboard", "arguments": {} }
}
```

### 启动、取消与错误

同一逻辑启动按真实目标、工具名和 arguments 的规范 JSON 去重；对象键顺序不影响结果，省略 arguments 等同 `{}`。启动调用并行执行，HTML 不等待全部结果。取消某个 claim 只取消当前等待，作用域销毁才清理共享批次；账号、安装或版本失效后丢弃旧结果。

| 情况 | 结果与处理 |
| --- | --- |
| 方法未注册或旧 Host 不支持 | `-32601`，按缺失能力处理 |
| 参数或服务别名非法 | `-32602`；未知别名的 `data.code` 为 `invalid_server_alias` |
| 没有匹配的启动声明 | `doubao/claimStartup` 返回 `miss` |
| 启动预取失败、超时或工具返回 `isError: true` | 领取结果时，豆包客户端返回 `miss`。本地模拟器可能返回 JSON-RPC 错误或保留工具返回的 `isError: true` |
| 主动调用 `doubao/callServerTool` 得到 `isError: true` | 按工具返回的业务错误处理 |
| 作用域失效或执行结果未知 | 按 [错误、限额与生命周期](../mcp/apps/runtime.md#错误限额与生命周期)处理，不重放可能产生副作用的新调用 |

未知服务别名通过 JSON-RPC 的 `error` 返回。以下是一个响应示例。

```json
{
  "jsonrpc": "2.0",
  "id": 13,
  "error": {
    "code": -32602,
    "message": "Unknown server alias",
    "data": { "code": "invalid_server_alias" }
  }
}
```

## 首页加载与上下文

页面由 MCP Apps Host 承载。所有 `takeover` 首页在首屏调用 `@modelcontextprotocol/ext-apps` 的 `app.connect()`，由 SDK 完成 `ui/initialize` → `ui/notifications/initialized` 握手并应答宿主 `ping`。纯 HTML 首页的打包方式见[宿主初始化握手](configuration.md#宿主初始化握手必填)。启动结果和主动刷新按 [Workbench 调用](#workbench-调用)处理。

`hostContext["doubao/home"]` 的形状为 `{sug:NexPulseResponseData|null}`。无 namespace 表示未提供；已有 namespace 收到 `{sug:null}` 表示清空，界面必须停止显示旧推荐。

Sug 保留正式 DTO，包含可选 candidate_list、category_candidate_list、nexpulse_type、conf；叶子字段及枚举由正式接口拥有者维护。数据仅授予当前活跃、账号和包及入口匹配的 Home presentation；普通 Connector global App 不因此获得推荐。Home 是只读快照，没有点击、曝光、执行动作或任意写入推荐的 RPC。

宿主按当前发布版本的可信部署元数据 `web.files` 解析资源。每项包含 `path`、`url`、`content_type`、`sha256` 和 `size`，入口必须存在且为 `text/html`。按逻辑路径使用完整签名 URL，不能从入口 URL 推导其他资源地址；宿主仅重写 HTML 标记属性与内联 `<style>`，不重写 JS 或外部 CSS 文件内的相对路径，作者写法与替代方案见[随包静态资源约束](configuration.md#随包静态资源约束)。部署 URL 为 HTTPS，本地调试 fixture 可用 HTTP。静态映射仍受运行时 CSP 和 CORS 约束。

可信宿主可覆盖 `startupCalls`，未声明时按空数组处理。每个 `server` 仍须通过包内服务的可信绑定。启动与领取结果见 [Workbench 调用](#workbench-调用)。

## 支持与兼容边界

[工作台包格式版本](configuration.md#工作台作者配置)、应用上下文的 `version: 1` 与 MCP 协议版本互不替代。运行时契约不代表所有发布渠道已提供 Home 部署能力。开发 fixture 的手动映射不能证明生产路由可用；缺少可信部署映射或服务绑定时，不可用 App 自选地址补齐。
