# MCP Apps 接入与验证

用于工具结果 HTML、静态入口和显示控制。消息、上下文与身份权限见 [运行时](runtime.md)，导航、多服务启动和 Home 见 [Workbench 运行时协议](../../workbench/runtime.md)。

## 基础协议与豆包增量

基础采用 [MCP Apps 2026-01-26](../../../specs/mcp-apps.mdx)，固定提交与许可证见[来源记录](../../../specs/SOURCES.md)。标准规定工具关联、UI 资源及通信生命周期；下文补充豆包的入口、URL source、容器策略和动态结果 UI。

| 类别 | 定义位置 |
| --- | --- |
| 沿用 | `ui://` 资源、`_meta.ui.resourceUri`、资源 CSP、标准消息及生命周期，见上游对应章节 |
| 新增 | global/thread/file 入口、URL source、容器展开偏好和 `com.doubao/ui` 动态覆盖，见本页对应章节 |
| 实现限制 | 当前显示模式、浏览器权限及尺寸/内容限额，见[资源、安全与显示模式](#资源安全与显示模式) |

MCP Server 的能力协商与 HTML App 的 `ui/initialize` 是两条链路；静态元数据 `doubao/ui` 与动态结果 `com.doubao/ui` 也不能互换。

## 按任务读取

| 任务 | 指引 |
| --- | --- |
| 工具结果显示 HTML、连接工具与界面 | [最小声明](#最小声明与字段)、[接通流程](#接通工具与界面) |
| 全局、会话、文件入口或 URL 页面 | [静态入口与 UI 来源](#静态入口与-ui-来源) |
| CSP、浏览器权限、展开模式、宽度和高度 | [资源、安全与显示模式](#资源安全与显示模式) |
| 按一次工具结果替换或关闭 UI | [豆包动态 UI](#豆包动态-ui) |

## 声明位置

连接、展示和授权分别沿用 [MCP 配置](../../package/mcp-json.md)、[根清单](../../package/plugin-json.md#展示字段)和 [MCP 鉴权](../auth.md)（Fullscreen App、Inline App、工作台 Home 及 Sidebar 页面支持未授权时直接渲染不依赖授权的内容，并在工具调用缺 Scope 时触发[工具级增量授权](../auth.md#对话内主动授权与工具级增量授权)）。工具与入口声明放在 MCP 服务端的工具元数据；HTML 及安全属性由资源响应或声明的 URL 提供。

普通 MCP Apps 无需包内 UI 清单、小程序 Manifest 或 Kit。HTML 通过工具关联的资源或 URL 加载。同一插件可同时提供 MCP Apps 和豆包小程序插件界面，但豆包小程序插件的 Widget 和 Page 不能嵌入 MCP Apps 的 HTML。

需要从工作台导航打开业务页面，或用随包 HTML 定制工作台首页时，见 [工作台界面设计与验收](../../../../guides/workbench-ui.md)。

## 最小声明与字段

以下是 `tools/list` 中的工具定义片段，输入 schema 按实际业务补充；服务须同时提供所引用的资源：

```json
{
  "name": "search_products",
  "inputSchema": { "type": "object" },
  "_meta": {
    "ui": { "resourceUri": "ui://shopping/results" }
  }
}
```

| 位置 | 字段 | 约束 |
| --- | --- | --- |
| 工具定义 `_meta.ui` | `resourceUri` | 默认界面的 `ui://` 资源 URI，由同一 Server 的 `resources/read` 返回 UI；与 `doubao/ui.url` 互斥 |
| `resources/read.contents[]` | `uri`、`mimeType`、`text` 或 `blob` | 对应 URI、`text/html;profile=mcp-app`；text 为非空 HTML，blob 为 Base64 编码的 UTF-8 HTML |
| 资源内容 `_meta.ui` | `csp`、`permissions` | 安全策略与浏览器权限申请，见[资源、安全与显示模式](#资源安全与显示模式) |
| 工具结果 | `content`，按业务提供 `structuredContent` | 无界面时也可独立理解的数据与状态 |

三处元数据分别判断：`tools/list` 的 `_meta.ui.resourceUri` 关联默认 UI；`tools/call` 的 `result._meta` 是本次结果的附加元数据，标准 MCP Apps 不要求在这里重复 UI URI；`resources/read` 的 `contents[i]._meta.ui` 配置该资源的安全与显示属性，不能代替 HTML。只有双方协商了下文的 `com.doubao/ui`，才按本次结果中的豆包扩展判断动态覆盖。

`registerAppTool` 处理工具注册元数据，不保证给 handler 的返回结果注入 UI URI；`registerAppResource` 的默认媒体类型也不能代替对实际资源响应的检查。已有低层 handler 按相同协议核对。

## 静态入口与 UI 来源

声明位于 MCP Server 的工具元数据。默认工具结果 UI、静态应用入口和 URL 页面分别判断；身份 scope 的授权规则见 [App 身份资料权限](runtime.md#app-身份资料权限)。

| 位置 | 契约 |
| --- | --- |
| `Tool._meta.ui.visibility` | `model` / `app` 可见性；静态入口发现独立于 model visibility |
| `Tool._meta["doubao/ui"].entrypoints` | 静态入口数组（新项目统一使用 `doubao/ui`） |
| global / thread 入口 | 启动工具参数为 `{}`；分别绑定全局或目标会话 |
| `file` 入口 | 协议预留 `extensions`（元素以 `.` 开头）；**当前豆包宿主暂未对外开放 `file` 入口**，新项目请勿依赖 |
| `Tool._meta["doubao/entrypoint-platforms"]` | 与 `doubao/ui` 同级的可选字符串数组，控制同一工具的 `global` / `thread` 入口在电脑端（`desktop`，含桌面客户端与桌面 Web）和手机端（`mobile`，含移动客户端与移动 Web）的展示：省略或非数组默认双端；`["desktop"]` 仅电脑；`["mobile"]` 仅手机；`["desktop", "mobile"]` 双端。按集合匹配并忽略未知项，空数组或全未知项两类入口均隐藏。旧宿主自动忽略该键，可共用同一份 `tools/list` 回包 |
| `Tool._meta["doubao/ui"].preferredModelDisplayMode` | 值为 `inline` / `fullscreen`；它是模型调用的展示偏好 |
| `Tool._meta["doubao/ui"].url` | URL 入口使用此字段声明不含凭据的 HTTP(S) 地址 |
| `doubao/ui.permissions` / 显示模式 | URL source 从工具的 `_meta["doubao/ui"]` 读取 `permissions`（Host 批准 `clipboardWrite` 后委派给 Proxy 与外链 iframe）、`availableDisplayModes`、`preferredDisplayMode`、`inlineExpansion` 与 `preferredSidebarWidth`。`doubao/ui.csp` 保留声明和解析，外链文档的 CSP 由外部服务通过 HTTP `Content-Security-Policy` 响应头控制 |
| `Tool._meta["doubao/presentation"]` | 与 `_meta["doubao/ui"]` 同级的工具展示声明（不放 `doubao/ui`、资源元数据或 `openai` 命名空间）：`chatInput: { hide: boolean }` 设为 `true` 时请求宿主在全局全屏应用中隐藏官方输入框（可配合 `doubao/createConversationWithMessage` 提交首条消息/草稿）；`inline: { border: { show: boolean } }` 设为 `true` 时显示 Inline 外框（省略或 `false` 默认隐藏，与资源 `ui.prefersBorder` 独立配置） |
| 入口标题和图标 | 标题按 `Tool.title` → `annotations.title` → `name`；工具顶层 `Tool.icons` 数组支持为 `global` / `thread` / `inline` 入口分别配置浅/深色模式图标（`[{ src, theme: "light" \| "dark" }]`，对应 `registerAppTool` / `registerTool`）：未上传用兜底图标；仅上传 1 份时浅/深色共用该图；上传 2 份时宿主按当前明暗模式切换 |

下面的工具提供一个仅在电脑端展示、带明暗主题图标的全局入口：

```json
{
  "name": "open_workspace",
  "title": "工作区",
  "icons": [
    { "src": "https://example.com/icons/workspace-light.svg", "theme": "light" },
    { "src": "https://example.com/icons/workspace-dark.svg", "theme": "dark" }
  ],
  "inputSchema": { "type": "object" },
  "_meta": {
    "ui": { "resourceUri": "ui://workspace/main" },
    "doubao/ui": { "entrypoints": [{ "type": "global" }] },
    "doubao/entrypoint-platforms": ["desktop"]
  }
}
```

URL source 除 URL 外，还需要 Host 的可信 Proxy、origin、session 和实际 View origin 校验。网页可访问并不证明可以嵌入或进行 SDK 通信。迁移存量 OpenAI Apps 生态 MCP 时，宿主静默兼容同义键 `openai/ui`（不得与 `doubao/ui` 同时填写冲突值）；新建豆包插件统一使用 `doubao/ui`。

## 资源、安全与显示模式

UI HTML 非空，豆包扩展的总上限为 10 MiB，inline 上限为 5 MiB。

| 资源元数据位置 | 契约 |
| --- | --- |
| `contents[i]._meta.ui.csp` | 按下文 [CSP 域名清单](#csp-域名清单)声明完整依赖；豆包每组最多 32 项，网络连接允许 HTTPS/WSS，其余三组限 HTTPS |
| `contents[i]._meta.ui.permissions` | `camera`、`microphone`、`geolocation`、`clipboardWrite` 以 `{}` 申请；当前默认策略只允许 clipboardWrite，实际权限取申请与 Host 策略的交集 |
| `contents[i]._meta.ui.domain` / `prefersBorder` | 专用来源标识和边框偏好；最终按容器策略渲染 |
| `contents[i]._meta["doubao/ui"]` | `availableDisplayModes`、`preferredDisplayMode`；支持的模式为 `inline` / `fullscreen`，最终取 App、资源与 Host 支持的交集 |
| `contents[i]._meta["doubao/ui"].inlineExpansion` | `sidebar` / `fullscreen`，决定 Host 展开控件的容器；两者 wire displayMode 都是 `fullscreen` |
| `contents[i]._meta["doubao/ui"].preferredSidebarWidth` | 正安全整数，CSS px；Host 布局和用户尺寸记忆优先 |

inline 高度通过标准 `ui/notifications/size-changed` 或 SDK 默认 `autoResize`（手动控高时传入正整数 `Math.ceil(h)`，避免在 Inline 模式给根容器写 `height: 100vh`）动态上报。豆包各端内容区默认初始高与最小高为：Web / PC 初始 497px、最小 100px（最大内容宽度 1000px）；iOS / Android 初始 240pt/dp、最小 120pt/dp（客户端已大幅放宽最大高上限，若需兼容尚未升级的历史旧版移动端建议核心首屏控制在 120～497 内；标题栏 40px/pt/dp 另计）。Inline 卡片宜聚焦单一摘要、确认或轻表单任务，内容过长或交互复杂时引导切换 `fullscreen` 展开。sidebar/fullscreen 按 Host 布局，不随 App 内容高度拉伸。App 应优先读取 `containerDimensions`，不依赖 Host 内部附带的非标准字段。

显示模式请求以返回的 `mode` 为准。豆包扩展不提供 PiP；sidebar、page、rightSidebar 是其他层次的容器概念，不新增对应 wire displayMode。

### CSP 域名清单

CSP 的四组字段来自 [MCP Apps 标准](../../../specs/mcp-apps.mdx#ui-resource-format)。开发或修改 UI 时，必须从**实际构建并托管的 HTML 及其依赖**收集来源，按用途填写；不能只填 MCP 服务地址或 HTML 入口域名。

| 字段 | 需要覆盖的来源 | 示例 |
| --- | --- | --- |
| `connectDomains` | 页面直接发起的 fetch、XHR、WebSocket 等网络连接 | `https://api.example.com`、`wss://events.example.com` |
| `resourceDomains` | 外链 JS、CSS、图片、字体、音视频，以及模块加载、CSS `@import` / `url()` 等间接加载的静态资源 | `https://cdn.example.com` |
| `frameDomains` | 页面内 iframe 加载的目标来源 | `https://embed.example.com` |
| `baseUriDomains` | `<base href>` 指定的来源；资源和请求仍按用途声明到上述字段 | `https://cdn.example.com` |

填写 origin（协议、域名和必要的端口），同一 origin 用于多种用途时分别填入对应字段。检查相对路径最终解析的地址、重定向后的来源及交互时才加载的依赖。托管 HTML 与 JS/CSS 在同一域名，也不能假定该域名已被沙箱允许；打包后的外链仍需声明。通过 `app.callServerTool` 由宿主访问 MCP 不属于页面直接联网，无需因此添加服务域名。

**建议直接在 MCP Apps 资源中实现界面，避免再用 iframe 嵌套业务网页，尤其是多层嵌套。** 确需嵌套时，逐层检查子页面及其潜在嵌套页面的网络、静态资源和 iframe 来源，并配置到各层适用的 CSP。顶层 `frameDomains` 只允许加载子页面，不会自动放行子页面的所有依赖；跨源子页面还受自身 CSP 和嵌入策略约束。

资源模式将 CSP 写入 `resources/read` 返回的 `contents[i]._meta.ui.csp`，不能只写在工具元数据或 `registerAppResource` 注册配置上。URL source 的外链文档由外部服务通过 HTTP `Content-Security-Policy` 响应头控制（工具的 `doubao/ui.csp` 仅保留声明与解析，Proxy 仍执行自身 CSP 与嵌入校验），工作台随包 HTML 的 `html.csp` 见 [Takeover 随包 HTML 首页](../../workbench/configuration.md#takeover-随包-html-首页)。平台 SDK 封装了声明时，检查最终响应是否带上这些字段。

交付前核对构建产物和实际响应，并在目标宿主打开页面、触发主要交互，结合 Console 的 CSP 错误与 Network 中被拦截的 URL 补齐相应来源；每次新增外部依赖都更新清单并复验。未使用的字段可省略或为空，不能复制空数组来代替依赖检查，也不要用宽泛通配符消除报错。CSP 放行后仍须满足 CORS 和目标页面的嵌入策略；若无法执行宿主验证，明确记录未验证项。

官方实践：[CSP 字段说明](https://apps.extensions.modelcontextprotocol.io/api/interfaces/app.McpUiResourceCsp.html)、[CSP 与 CORS 配置](https://apps.extensions.modelcontextprotocol.io/api/documents/Patterns.html#configuring-csp-and-cors)。

## 接通工具与界面

普通接入先按本页步骤实施；需要核对标准字段或报文时，按[协议章节索引](#按需核对标准协议)读取对应章节。SDK 用法以工程已安装的 `@modelcontextprotocol/ext-apps` 导出与类型为准，保留已有 MCP 和 Web 工程。

1. 确认真正使用的工具、输入及结果 schema、样例数据和前端入口。工具须返回独立可读的文字或结构化结果，包含核心数据和状态，不能只返回“请看卡片”、空结果或 UI URI。
2. 用 `registerAppTool` 注册工具；资源模式通过 `_meta.ui.resourceUri` 绑定 `ui://` 资源，URL 模式按[静态入口与 UI 来源](#静态入口与-ui-来源)声明，两者互斥。
3. 资源模式用 `registerAppResource` 注册同一 URI，contents 返回实际 HTML 和 `text/html;profile=mcp-app`；URL 模式验证实际页面与 Host Proxy 通信。两种模式均按 [CSP 域名清单](#csp-域名清单)覆盖实际依赖，并申请所需权限。
4. 前端创建 SDK `App`。需要接收宿主推送的工具结果时，在 `await app.connect()` 前注册 `app.ontoolresult`。页面主动调用工具时，从 `await app.callServerTool({ name, arguments })` 读取本次结果。筛选条件、选中项等交互状态由页面维护。
5. 按工程实际命令构建，在目标宿主验证 `io.modelcontextprotocol/ui` 扩展协商、资源加载与交互。读取 `hostContext.availableDisplayModes` 后，按[显示模式约束](#资源安全与显示模式)请求支持的模式。

根清单、MCP 连接与业务 Skill 的对应关系见 [TODO 配置示例](../../../../../examples/todo-plugin.md)。普通 MCP Apps 数据按业务 schema 返回，不因界面呈现卡片而添加豆包实体包装。

可选联网资料：[官方 Quickstart](https://apps.extensions.modelcontextprotocol.io/api/documents/quickstart.html)、[server helpers](https://apps.extensions.modelcontextprotocol.io/api/modules/server-helpers.html)、[官方示例](https://apps.extensions.modelcontextprotocol.io/api/#running-the-examples) 和 [MCP Authorization](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)。仅在需要补充 SDK 用法且网络可用时查阅，不作为接入前置步骤。

### 按需核对标准协议

标准部分使用 MCP Apps 2026-01-26 [固定快照](../../../specs/SOURCES.md)。需要报文细节时按下表读取相关章节。

| 待核对内容 | 协议章节 |
| --- | --- |
| HTML 资源、媒体类型、CSP 与权限 | [UI Resource Format](../../../specs/mcp-apps.mdx#ui-resource-format) |
| 工具与 UI URI 的关联、工具可见性 | [Resource Discovery](../../../specs/mcp-apps.mdx#resource-discovery) |
| MCP Server 与 Host 的扩展协商 | [Client<>Server Capability Negotiation](../../../specs/mcp-apps.mdx#clientserver-capability-negotiation) |
| HTML App 初始化、能力与初始上下文 | [App Capabilities](../../../specs/mcp-apps.mdx#app-capabilities-in-uiinitialize)、[Host Context](../../../specs/mcp-apps.mdx#host-context-in-mcpuiinitializeresult)、[Host Capabilities](../../../specs/mcp-apps.mdx#host-capabilities) |
| 输入与工具结果传入 UI、交互更新 | [Data Passing](../../../specs/mcp-apps.mdx#data-passing) |
| 显示模式、尺寸与销毁 | [Display Modes](../../../specs/mcp-apps.mdx#display-modes)、[Container Dimensions](../../../specs/mcp-apps.mdx#container-dimensions)、[Cleanup](../../../specs/mcp-apps.mdx#4-cleanup) |

## 豆包动态 UI

需要按单次调用结果切换或关闭界面时，使用 `com.doubao/ui` 扩展。客户端和 MCP 服务端在 MCP `initialize` 请求与响应的 `capabilities.experimental` 中均声明 `"com.doubao/ui": { "version": 1 }`，且客户端支持 MCP Apps 时启用；这不是 HTML 页面的 `ui/initialize`。

### 结果声明

服务端在 `tools/call` 的 `result._meta["com.doubao/ui"]` 中返回本次展示配置。以下为完整工具调用响应示例，业务 content 与工具自身的输出契约保持一致：

```json
{
  "jsonrpc": "2.0",
  "id": 20,
  "result": {
    "content": [{ "type": "text", "text": "找到 12 条结果。" }],
    "_meta": { "com.doubao/ui": { "resourceUri": "ui://shopping/results" } }
  }
}
```

### 覆盖与失败语义

| 本次结果中的扩展值 | 行为 |
| --- | --- |
| 字段缺失 | 沿用调用开始时工具定义的默认 UI；无默认 UI 则不展示 |
| 有效 UI 对象 | 整体替换默认 UI，不合并字段 |
| `null` 或 `{}` | 关闭本次界面，不回退默认 UI；优先用 `null` 表达关闭 |
| 非法值或选中资源加载失败 | 降级为普通工具结果并记录诊断，不回退默认 UI |

收到工具结果并解析覆盖后再挂载 UI。资源从同一 MCP 服务读取，继续遵循资源 CSP 和沙箱要求。覆盖只影响本次调用，不修改工具可见性或调用权限，也不影响并发调用与已有界面。中间层须完整透传 `result._meta`。

### 兼容行为

未协商成功时沿用标准 MCP Apps，不依赖动态覆盖生效。此扩展与 `doubao/ui` 的页面入口、工作台扩展分别定义，不能混用命名空间。

## 调试与验收

按 MCP / Web 工程自身命令启动服务。使用 [Inspector](../../../../cli/development.md#单独调试-mcp-server) 单独检查工具、资源和 HTML 界面。需要在支持 MCP Apps 的宿主验证时，按[两档授权规则](../../../../../SKILL.md#开发前确认)处理：个人工程运行 `dbx upload` 保存版本，商店和企业工程按[选择调试目标](../../../../cli/development.md#选择调试目标)上传测试版（标准协议插件用 `dbx preview --plugin`，工作台用 `dbx preview --workbench`）。

- 工具：真实调用成功，文字或结构化结果独立可读；业务 Skill 中的参数与 tools/list schema 一致。
- 界面：读取到关联 URI 的 HTML，工具结果进入 UI；筛选、详情或修改操作调用真实工具并更新界面。
- 失败：资源不可用、未授权、无数据和业务错误有明确反馈，不伪造成功。
- 宿主不支持 UI：基础工具结果仍可读，交互能力记录为待验。
- 动态 UI：在支持 `com.doubao/ui` 且完成能力协商的目标宿主验证缺省、替换、关闭和资源失败。`dbx inspect` 不支持该扩展的验收。

## 按首次失败环节排查

| 首次失败环节 | 优先核对 |
| --- | --- |
| 连接或工具枚举 | 地址、传输、运行态服务、授权；见 [MCP 鉴权](../auth.md#按失败环节排查) |
| 工具调用 | 输入 schema、业务权限、`isError` 与原始结果；有数据再查 UI |
| 工具成功但没有界面 | 宿主支持及扩展协商、工具定义中的默认 URI；不把结果缺少重复 URI 当作故障 |
| 资源加载失败或白屏 | 同一服务的 `resources/read`、URI、媒体类型、实际 HTML；按 [CSP 域名清单](#csp-域名清单)核对被拦截的请求与资源 |
| HTML 已加载但一直等待 | 先检查 `app.connect()` 是否成功。握手成功后，再查宿主推送的工具结果是否由提前注册的处理器接收 |
| 首屏正常但操作失败 | `callServerTool` 的工具名、参数、授权及真实返回；错误后是否保留数据并给出恢复入口 |
