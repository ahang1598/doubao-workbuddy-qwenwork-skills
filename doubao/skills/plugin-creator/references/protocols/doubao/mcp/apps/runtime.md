# MCP Apps 运行时

定义 App 与 Host 之间的消息、模型上下文、资源及身份扩展。界面接入见 [MCP Apps](integration.md)，导航、多服务调用与 Home 见 [Workbench 运行时协议](../../workbench/runtime.md)。

## 基础协议与适用范围

初始化、JSON-RPC、标准消息、模型上下文和 Host Context 通知沿用 [MCP Apps 基础规范](../../../specs/mcp-apps.mdx#communication-protocol)，固定版本见[上游来源](../../../specs/SOURCES.md)。本页完整定义豆包接入中的增量字段及行为，不改变标准方法名。

`target` / `send`、`updateId` 和资源元数据属于 OpenAI 扩展兼容范围；`doubao/*` 别名、消息结果状态、业务上下文和身份申请属于豆包适配。别名及冲突规则统一见下节。文档中的能力、字段版本与 SDK 包版本分别判断，不能由 SDK 导出的方法推断 Host 已实现。

| 任务 | 本页章节 |
| --- | --- |
| 发消息、追加草稿或创建新会话 | [消息扩展](#消息扩展) |
| 更新模型上下文、读取确认结果 | [模型上下文扩展](#模型上下文扩展) |
| 读取文本、二进制资源及元数据 | [资源读取扩展](#资源读取扩展) |
| 获取当前实例、会话、文件及身份快照 | [应用上下文](#应用上下文)、[身份资料权限](#app-身份资料权限) |
| 监听常驻页面切走/切回与窗口显隐 | [页面显隐扩展](#页面显隐扩展) |
| 处理失败、失效或不兼容 Host | [错误、限额与生命周期](#错误限额与生命周期) |

## 运行时能力与命名空间

App 在连接前注册结果及 Host Context 监听，`connect()` 成功后检查能力并读取初始快照。后续变化通过 `ui/notifications/host-context-changed` 接收；只监听变化会漏掉初始化时已有的数据。

以下能力由 `ui/initialize` 返回的 `hostCapabilities` 声明：标准键直接位于该对象；带命名空间的扩展键位于其 `experimental` 对象。它们不同于 `com.doubao/ui` 的 MCP Server 协商。

| 能力 | 发布条件与调用边界 |
| --- | --- |
| `serverTools` | 有工具处理器；标准 `tools/call` 仅访问绑定 Server |
| `serverResources` | 同时有资源列表、模板列表和读取处理器；标准资源接口及扩展只读 helper 据此启用 |
| `message` | 有消息处理器，并按返回的内容类型能力逐块判断；旧 Adapter 无类型表时仅支持文本 |
| `updateModelContext` | 有处理器；按实际内容类型能力提交，扩展语义另行协商 |
| `openLinks` / `downloadFile` | 分别存在对应处理器 |
| `openai/message` / `doubao/message` | 有相应消息处理器及扩展语义；部分 Adapter 只支持 draft 或 newConversation，不支持的语义必须拒绝 |
| `doubao/createConversationWithMessage` | `{ version: 1 }`；支持创建新会话并原子携带首轮消息与模型上下文，见[创建新会话并携带首轮上下文](#创建新会话并携带首轮上下文) |
| `openai/modelContext` / `doubao/modelContext` | 有处理器及完整扩展语义，才可依赖确认 ID 和上下文回显 |
| `doubao/workbench` | `startupClaims: true` 启用启动结果领取，`serverRouting: true` 启用按服务别名调用工具。页面分别检查两个标记 |
| `doubao/deepLink` | 存在导航处理器时发布（如 `{ sslocal: { versions: [1] } }`），指示宿主支持的 `sslocal://` 应用导航能力版本 |
| `doubao/pageVisibility` | `{ version: 1 }`；仅 `global` 入口的 `home` / `fullscreen` 常驻页发布，用于订阅切走/切回与窗口显隐通知 |
| `doubao/feishuAuthHeaders` | `{ version: 1 }`；仅宿主为可信 URL App 发布时可用，通过 `doubao/getFeishuAuthHeaders`（空对象 `{}` 入参）获取当前账号的 `Authorization` / `DPoP` 鉴权 Header，页面不得持久化或写入日志 |

`doubao/context`、`doubao/home` 和 deepLink 状态借用 Host Context 通道；当前没有独立 Home capability marker（应用导航的 `sslocal://` 扩展支持通过上表 `doubao/deepLink` 检查）。资源读取依据标准 `serverResources`，不存在必须等待的 `experimental["doubao/resource"]` 标记。

调用扩展前检查所用命名空间的真实能力，不依据另一命名空间的能力发送请求。SDK 中存在方法或类型不构成 Host 支持证据。

`openai/*` 与 `doubao/*` 的别名只覆盖明确允许的键：`ui` 单独解析；`message`、`modelContext`、`resource`、`deepLink`、`group`、`title`、`thumbnail` 按各自契约处理。互补对象递归合并；同路径标量和数组必须等价，冲突直接拒绝，默认值在冲突检查后应用。不能靠 `doubao/*` 覆盖冲突值，也不能任意替换前缀。

`context`、`home`、`permissions`、消息结果 `status`、`input-content` 和 URL source 属于豆包专有字段。Profile 仅定义 `openai/profile`。资源搜索有独立的发现优先级，见[Profile 与资源搜索](../profile-and-resource-search.md)。

### 按需接入豆包 MCP 扩展 SDK

当 MCP Apps 页面需要创建带首轮上下文的新会话草稿、监听页面返回，或按工作台服务别名调用工具时，引入 `@doubao-dev/doubao-mcp-extensions`，用现有的 `App` 实例创建 `DoubaoExtensions`。在 `await app.connect()` 完成后，检查目标宿主是否提供所需能力。

用法以项目已安装版本随包提供的 `README.md` 为准。查接口参数和返回值时读 `docs/api.md`，接入应用导航时读 `docs/application-deeplink.md`。

## 消息与模型上下文

标准方法分别为 `ui/message` 和 `ui/update-model-context`；前者操作聊天输入，后者更新供模型读取的 App 上下文。两者不是同一动作，消息扩展见下节，上下文确认见[模型上下文扩展](#模型上下文扩展)。

## 消息扩展

### 能力与请求

Host 必须提供标准 `message` 能力，并支持所使用命名空间的消息扩展语义。App 按 `hostCapabilities.message` 的内容类型逐块检查；部分 Adapter 仅支持草稿或新会话，不支持的操作必须拒绝，不能将草稿降级为发送。

方法仍为 `ui/message`。`role: "user"` 和 `content: ContentBlock[]` 沿用标准；扩展对象位于 `params._meta["doubao/message"]`，也接受已协商的 `openai/message` 同义键。

| 字段 | 类型 | 必填 | 缺省语义 |
| --- | --- | --- | --- |
| `target` | `"active"` 或 `"new"` | 否 | `active`：使用当前绑定会话 |
| `send` | boolean | 否 | `true`：提交本次 App 内容 |

### 执行语义

| target | send | Host 行为 |
| --- | --- | --- |
| active | true | 提交到当前绑定会话 |
| active | false | 追加到当前草稿，保留已有用户草稿 |
| new | true | 等待新会话就绪后提交 |
| new | false | 等待新会话就绪后追加草稿 |

请求中的“当前”是调用方的可信会话绑定，不能自行替换为其他可见会话。Host 等待输入层完成后返回操作状态。

### 响应

结果对象位于 `result._meta["doubao/message"]`，没有对应的 `openai/message` 结果状态别名。

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `status` | `"drafted"` / `"submitted"` / `"cancelled"` | 草稿已追加、消息已提交或操作取消 |
| `conversationId` | string，可选 | 实际目标会话标识，可能是本地会话标识；不得自行生成或假定为服务端 ID |

`drafted` 不表示发送成功；`submitted` 不表示模型已回复或后续服务端持久化全部完成；`cancelled` 不作为成功提交，也不触发自动再次提交。

### 完整交互示例

向当前会话追加草稿：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "ui/message",
  "params": {
    "role": "user",
    "content": [{ "type": "text", "text": "请分析这份计划的延期风险。" }],
    "_meta": { "doubao/message": { "target": "active", "send": false } }
  }
}
```

输入层完成后返回：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": { "_meta": { "doubao/message": { "status": "drafted" } } }
}
```

使用新会话时将 `target` 改为 `new`；是否提交仍由 `send` 独立决定。调用限额与执行未知的恢复规则见[错误、限额与生命周期](#错误限额与生命周期)，不能因超时直接重放消息。

`params._meta["doubao/input-content"]` 是 Host 业务桥接的归一化 DTO。普通 App 使用标准 content；内部 AttachmentItem、实体和渲染 DTO 由其拥有者维护，不在本协议中另建副本。

### 创建新会话并携带首轮上下文

当宿主在 `hostCapabilities.experimental` 中发布 `"doubao/createConversationWithMessage": { "version": 1 }` 时，页面可调用 `doubao/createConversationWithMessage` 一次完成新会话创建、首轮消息与模型上下文绑定（与 `ui/message` 共享 2 秒调用间隔限流，未知/超时错误不得盲目重试，避免重复发送）。

| 参数字段 | 类型 | 必填 | 契约 |
| --- | --- | --- | --- |
| `version` | `1` | 是 | 固定为 `1`（strict schema，拒绝未定义顶层字段） |
| `send` | boolean | 否 | 省略或 `true` 直接提交；`false` 写入新会话草稿并保存上下文 |
| `message` | `{ role: "user", content: ContentBlock[] }` | 是 | 至少包含一个非空内容块，内容模态与大小限制同 `ui/message` |
| `context` | `{ content?, structuredContent? } \| []` | 否 | 首轮模型上下文；省略、`{}`、`[]` 或 `{ content: [], structuredContent: {} }` 表示无首轮上下文；若 `content` 非空则必须含非空块或非空 `structuredContent`，拒绝 `audio`，其余约束同 `ui/update-model-context` |

直发在聊天接手后返回 `{ "status": "submitted" }`；草稿在输入框写入且所需上下文保存成功后返回 `{ "status": "drafted" }`。

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "doubao/createConversationWithMessage",
  "params": {
    "version": 1,
    "send": false,
    "message": {
      "role": "user",
      "content": [{ "type": "text", "text": "基于这份审批单起草风险评估。" }]
    },
    "context": {
      "structuredContent": { "orderId": "ord-1024" }
    }
  }
}
```

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": { "status": "drafted" }
}
```

## 模型上下文扩展

### 请求与确认

标准方法为 `ui/update-model-context`，参数为 `{content?: ContentBlock[], structuredContent?: object}`。App 必须具有标准 `updateModelContext` 能力，并使用其声明的内容类型；本接入不接受 audio。

Host 声明 `openai/modelContext` 或 `doubao/modelContext` 的完整扩展语义后，结果 `_meta` 中对应对象包含非空字符串 `updateId`，并投影到两个同义键。仅支持标准方法的 Host 不承诺确认 ID 或上下文回显。

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "ui/update-model-context",
  "params": {
    "content": [{ "type": "text", "text": "当前选中的订单" }],
    "structuredContent": { "selectedId": "order-1" }
  }
}
```

支持扩展的 Host 返回：

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "_meta": {
      "openai/modelContext": { "updateId": "update-1" },
      "doubao/modelContext": { "updateId": "update-1" }
    }
  }
}
```

`update-1` 是 Host 返回的示例确认标识，不是调用方生成的幂等键。上下文更新不等于发送聊天消息。

### 快照与清空

Host Context 的同名命名空间保存 `{content?, structuredContent?, updateId}` 或 `null`；后续通过标准 `ui/notifications/host-context-changed` 通知变化。

- namespace 缺省：Host 未提供此快照。
- namespace 为对象：读取当前有效快照及确认 ID。
- namespace 为 `null`：上下文已清空，App 必须清除旧显示。

内容为空时 Host 将该快照清为 `null`。App 在连接后先读取初始 Host Context，再处理变化通知，避免只监听通知而漏掉首帧。频率与内容限制见[运行时限额](#运行时限额)。

## 资源读取扩展

### 请求与响应字段

资源列表、模板和读取沿用标准 `serverResources` 能力。方法仍为 `resources/read`，不要求不存在的 `experimental["doubao/resource"]` 标记。

| 位置 | 字段 | 契约 |
| --- | --- | --- |
| `params` | `uri` | 标准资源 URI；Host 文件必须来自可信授权绑定 |
| `params._meta["doubao/resource"]` | `representation?` | `"text"` / `"blob"`；省略时由 reader 决定，接受 `openai/resource` 同义键 |
| `result.contents[i]._meta["doubao/resource"]` | `etag?` | string，reader 提供的资源版本元数据 |
| 同上 | `writable?` | boolean，资源属性；不承诺存在写接口 |

响应元数据投影到 `openai/resource` 与 `doubao/resource` 同义键，资源主体仍按标准 `contents` 返回。

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "resources/read",
  "params": {
    "uri": "resource://example/readme",
    "_meta": { "doubao/resource": { "representation": "text" } }
  }
}
```

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "contents": [{
      "uri": "resource://example/readme",
      "mimeType": "text/plain",
      "text": "项目说明",
      "_meta": {
        "openai/resource": { "etag": "revision-1", "writable": false },
        "doubao/resource": { "etag": "revision-1", "writable": false }
      }
    }]
  }
}
```

### 权限与兼容性

可信 Host 文件 URI 只能交给获授权的 Host reader；撤权、文件失效或 reader 不可用时失败，不能回退到 MCP Server。当前扩展只提供读取能力。

消息与模型上下文中的 group/title/thumbnail 别名按[命名空间规则](#运行时能力与命名空间)归一化，不授予文件权限，也不保证所有输入面呈现相同。

## 应用上下文

`hostContext["doubao/context"]` 是版本 1 的业务投影。namespace 不存在或无效时按未提供处理；字段存在不代表授权。

| 字段 | 契约 |
| --- | --- |
| `version` | 固定 1；未知版本不按 v1 解释 |
| `epoch` / `revision` | epoch 为字符串，标识投影生命周期；revision 为非负整数，同一 epoch 内才可比较。首次发布从 1 开始 |
| `pluginId?` | 可信绑定中的插件标识，可能省略 |
| `binding` | `{instanceRef,scope}`；scope 为 global/thread/file/tool-result/url。它不是 placement 或 displayMode |
| `identity` | 获准身份资料对象或 `null`；各 scope 对应字段见 [App 身份资料权限](#app-身份资料权限) |
| `permissions?.granted` | 当前有效身份读取 scope；是授权结果，不是申请入口 |
| `session` | `{conversationRef,agentRef?}` 或 `null`；conversationRef 可能从 clientSessionId 更新为后端 conversationId |
| `client?` | `{app_name,app_version?,os?,os_version?}`；当前客户端环境信息，`app_name` 常见值为 `doubao` / `doubaowork` / `feishu`，`os` 为 `android` / `ios` / `harmony` / `linux` / `windows` / `macos` |
| `resource` | `{active?:FileRef,opened?:FileRef[]}` 或 `null`；FileRef 仅含 uri/name/mimeType?，来自可信绑定 |
| `access?` | `{plugin: "enabled"或"disabled"或"uninstalled", connector?: {readiness: "ready"或"authorization-required"或"unavailable"}}`；执行时 Host 仍重新检查 |

以下是 Host Context 中的示例投影；标识来自 Host，业务代码不自行构造实例或授权状态：

```json
{
  "doubao/context": {
    "version": 1,
    "epoch": "projection-epoch",
    "revision": 1,
    "binding": { "instanceRef": "app-instance", "scope": "global" },
    "identity": { "user": { "name": "示例用户" } },
    "permissions": { "granted": ["identity.user.read"] },
    "client": { "app_name": "doubaowork", "os": "macos" },
    "session": null,
    "resource": null,
    "access": { "plugin": "enabled", "connector": { "readiness": "ready" } }
  }
}
```

身份字段的有效 scope、申请与授权交集见 [App 身份资料权限](#app-身份资料权限)。

## App 身份资料权限

MCP App 读取豆包用户或企业资料时使用以下声明；它与 MCP 服务的 OAuth/静态凭据、iframe 浏览器权限分别授权，不新增 `com.doubao/auth/` 文件。运行时快照见 [应用上下文](#应用上下文)。

入口工具的 `_meta["doubao/permissions"]` 是 string 数组，缺省 `[]`，不能写成 `{granted:[...]}`。scope 语法为 `^[a-z][a-z0-9]*(?:[._:-][a-z0-9]+)*$`，重复值去重。当前有效 scope 为 `identity.user.read` 和 `identity.enterprise.read`；未知但语法正确的值可以保留，不会自动授权。

有效权限是入口申请、可信 Host 批准权限、Host 支持范围三者的交集。它与 iframe `ui.permissions` 的浏览器权限分开；没有自动的 `openai/permissions` 别名。停用或卸载后清空身份权限，晚到数据不能恢复旧资料；内部 userId、账号 authority key 和凭据不属于公开身份字段。

| 有效 scope | `hostContext["doubao/context"].identity` 中可用字段 |
| --- | --- |
| `identity.user.read` | `user.name`、`user.avatarUrl`、`user.runtimeStatus`，均为可选字符串 |
| `identity.enterprise.read` | `enterprise.organizationName`、`enterprise.department`、`enterprise.sequence`，均为可选字符串 |

```json
{
  "_meta": {
    "ui": { "resourceUri": "ui://example/main" },
    "doubao/permissions": ["identity.user.read", "identity.enterprise.read"]
  }
}
```

授权变化通过应用上下文快照反映。没有有效资料时 `identity` 为 `null`，App 必须清除旧身份显示；旧请求的晚到结果不得恢复已经撤销的权限。

## 页面显隐扩展

常驻内存（Keep-Alive）的 `global` 入口全屏页面与工作台 `takeover` 首页在切离后不会销毁重建，也不会重跑 `DOMContentLoaded` / `load`。页面可通过 `doubao/pageVisibility` 扩展向宿主订阅显隐切换通知，在切走时暂停轮询或动画、在切回时按需刷新数据。

### 能力与适用范围

- 仅当 `entrypoint.type === "global"` 且展示位为 `home` 或 `fullscreen` 时，宿主才在 `ui/initialize` 的 `hostCapabilities.experimental` 中发布 `"doubao/pageVisibility": { "version": 1 }`。
- `inline` 卡片、右侧栏（`sidebar`）与 `thread` / `file` 入口不提供该能力。
- App `MUST` 先检查 `hostCapabilities.experimental?.["doubao/pageVisibility"]?.version === 1` 再发起订阅，缺失能力时静默跳过。

### 订阅与退订

方法为 `doubao/setPageVisibilitySubscription`，参数为 `{ version: 1, events: ("visit" | "leave")[] }`。宿主按整份数组覆盖当前订阅集合并去重返回；传入空数组 `[]` 表示退订全部显隐通知。

- 参数结构或 `version` / 事件名非法返回 `-32602`（`InvalidParams`）；
- 页面移出支持该能力的展示面时发起非空订阅返回 `-32600`（`InvalidRequest`），传 `[]` 退订仍允许成功；
- 新订阅生效前会先结算已有状态，不会补发订阅前的历史切换事件。

```json
{
  "jsonrpc": "2.0",
  "id": 6,
  "method": "doubao/setPageVisibilitySubscription",
  "params": { "version": 1, "events": ["visit", "leave"] }
}
```

```json
{
  "jsonrpc": "2.0",
  "id": 6,
  "result": { "version": 1, "events": ["visit", "leave"] }
}
```

### 宿主通知

页面初始化完成并首次展示后（预加载文档的首次呈现记为初始显示，不额外推送 `visit`），仅当实际可见态发生切换且命中已订阅事件时，宿主向页面推送 JSON-RPC 通知：

| 通知方法 | 触发时机 | `params` |
| --- | --- | --- |
| `doubao/notifications/pageLeave` | 页面从可见变为不可见 | `{ "version": 1, "reason": "page" \| "host" }` |
| `doubao/notifications/pageVisit` | 页面从不可见恢复为可见 | `{ "version": 1, "reason": "page" \| "host" }` |

- `reason: "page"`：用户在宿主内切离或切回当前业务页/工作台；
- `reason: "host"`：宿主标签页或桌面客户端窗口整体隐藏/最小化或恢复可见。
- 页面不可见期间重复隐藏（例如先切离页面再最小化窗口）不会重复推送 `pageLeave`；同一提交周期内的容器迁移也不会伪造多余的 `leave` / `visit` 配对。

```json
{
  "jsonrpc": "2.0",
  "method": "doubao/notifications/pageVisit",
  "params": { "version": 1, "reason": "page" }
}
```

## 错误、限额与生命周期

| 结果 | 调用方处理 |
| --- | --- |
| `-32601` | 方法未注册或旧 Host 不支持，按能力及实际结果降级 |
| `-32602` | 修正非法参数；不能据错误文本推断额外权限 |
| `-32000`，`data.code=unauthorized/blocked`，`execution=not_started` | 按 Host 的授权、连接或启用流程恢复，成功后再按策略重试 |
| `data.code=result_unknown`，`execution=unknown` | 可能已发生副作用，先核实原操作，不能盲目重放工具或消息 |
| 输入层拒绝，`-32603` | 可带 reason/detail/requestId/target/mode；按 not-ready、stale-scope、unsupported-content、attachment-limit、busy、send-failed 等实际原因处理 |
| `CallToolResult.isError:true` | 正常返回的业务错误结果，不作为成功数据，也不等同传输错误 |

以下示例表示业务尚未开始；错误 message 是可读说明，恢复依据是 code 和 execution：

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "error": {
    "code": -32000,
    "message": "Extension access is unavailable",
    "data": { "code": "unauthorized", "execution": "not_started" }
  }
}
```

`execution: "unknown"` 不提供重试安全保证；应核实原操作，不能把未知结果当作未执行。取消本地等待同样不能证明远端未发生副作用。

### 运行时限额

以下为豆包 Host 的实现限额，不是 MCP Apps 基础协议的通用限制；其他 Host 以各自能力为准：

| 对象 | 约束 |
| --- | --- |
| 消息与草稿 | 同一实例 `ui/message` 与 `doubao/createConversationWithMessage` 至少间隔 2 秒；最多 20 块，完整 params UTF-8 JSON ≤5 MiB，直接文本合计 ≤20,000 字符；旧无类型表 Adapter 仅文本、最多 16 块 |
| 模型上下文 | 1 秒滑动窗口最多 10 次；最多 16 块，直接文本 ≤20,000 字符；图片单张 ≤10 MiB，嵌入资源单项 ≤20 MiB，嵌入合计 ≤40 MiB；图片须非空有效 Base64，MIME 仅 PNG/JPEG/WebP/GIF，拒绝 audio |
| structuredContent 与工具 arguments | JSON 序列化字符串长度 ≤32,000，深度 ≤8，遍历键数 ≤256；拒绝 __proto__/prototype/constructor。长度不是 UTF-8 字节数 |
| 工具名与 arguments | 标准工具名 1～128 字符，仅字母、数字、下划线及 `. : / -`；arguments 为对象而非数组。Workbench 顶层 name 校验见 [导航与 Workbench](../../workbench/runtime.md#导航与-workbench)，实际工具调用仍受下游校验 |
| 文件下载 | 每次 1～10 个，单文件 ≤25 MiB；resource_link 需要受授权 Gateway resolver，普通 fallback 不自动解析 |
| 外链 | Extension Adapter 接受 HTTPS/doubao:；普通非 Adapter MCP App 路径仅 HTTPS。应用导航使用专有 deepLink RPC |

### 生命周期与兼容边界

初始化、Host Context 更新和 teardown 沿用[上游生命周期](../../../specs/mcp-apps.mdx#lifecycle)。Host 当前资源销毁最多等待 1000ms；App 及时保存必要状态、释放监听和请求。绑定、账号、权限或实例变化后不能把旧异步结果回填到新目标，应按本次绑定及 epoch/revision 判断有效性。

iframe 保活是 Host 实现策略，不是持续后台执行承诺。隐藏实例即使计时器仍运行，也必须遵守 presentation 和访问门禁；不能据此承诺后台发消息、调用工具或浏览器永不节流。需要在切走时暂停轮询、切回时刷新数据时，按[页面显隐扩展](#页面显隐扩展)先检查能力再订阅，不要把 `document.visibilitychange` 当作工作台内切页通知。

当前豆包扩展不提供文件打开、资源写入及订阅、Forms、Settings、Onboarding、WebMCP、quickAction 或 PiP 的接入能力，不因上游 SDK 存在相应类型而调用。
