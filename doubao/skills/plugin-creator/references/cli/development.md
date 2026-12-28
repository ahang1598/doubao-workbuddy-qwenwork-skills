# 开发调试

各调试命令的参数、枚举、默认目标与平台限制见 `dbx dev --help`、`dbx preview --help` 和 `dbx inspect --help`。

## 选择调试目标

调试 Overlay 或 Takeover 工作台的界面时，运行 `dbx dev` 启动本地模拟器，无需工作台 ID。工作台包在 `workbench/` 子目录时，也可以从外层目录运行。Agent 可用 `dbx dev --agent` 获取预览地址 `previewUrl` 和供内置浏览器截图的地址 `cleanUrl`。

需要保存版本、安装测试版、更新草稿或连接客户端时，先按[开发前确认](../../SKILL.md#开发前确认)核对授权。

| 任务 | 命令 |
| --- | --- |
| 本地模拟器自测 `overlay` / `takeover` 工作台界面和 MCP 服务，无需工作台 ID | `dbx dev`（反代前端开发服务加 `--url`，Agent 输出 JSON 加 `--agent`） |
| 生成 3:2 的工作台预览图并写入 `plugin.json` | `dbx workbench screenshot --write-manifest` |
| 在桌面客户端验证真实对话或宿主权限 | [`dbx dev --client`](#桌面客户端本地预览) |
| 商店或企业的标准协议插件，安装测试版并持续同步 Skill / MCP | `dbx dev --plugin` |
| 商店或企业的标准协议插件、工作台，单次安装测试版到当前账号 | `dbx preview` |
| [保存个人版](release.md#个人资源)、保存可提审草稿或扫码试用豆包小程序插件 | [`dbx upload`](release.md#上传与预览)，豆包小程序插件需等待云构建成功 |
| 本地编译豆包小程序插件，在 Web 模拟器中调试 | `dbx dev --app` |
| Agent / 脚本调试豆包小程序插件，供设备指令连接 | `dbx dev --app --agent --dev-id <id> --cwd <project>` |
| 只读排查客户端里已上线/运行中的工作台前端报错与网络异常（免源码） | [`dbx inspect --client`](#客户端只读诊断) |
| 单独检查 MCP Server 或 MCP Apps | [`dbx inspect --mcp-server <endpoint>`](#单独调试-mcp-server) |

工作台验证新增 MCP、Skill、模型或权限等服务端变更时，商店或企业工程用 `dbx preview`，个人工程用 `dbx upload`。测试版名称带后缀，Skill 使用服务端派生的隔离名称。

豆包小程序插件工程在交互终端选择前端调试时会同时启动 Skill / MCP 同步。仅调试前端时显式传 `--app`。

Agent 操作豆包小程序插件真机时，保持 `dbx dev --app --agent` 运行，先用 `dbx app devices status --json` 查询目标，按 [连接与验证](../app/app-development.md#连接与验证) 判断是否需要扫码，确认安装后再推送页面或卡片并检查效果。工程级操作沿用启动时的工程目录和 `--dev-id`。查询 JSB 调用时，`list-jsb-calls` 按渲染目标执行，可在任意目录运行，不传 `--cwd`。标准协议插件和工作台不使用这些设备指令。

## 开放平台登录

需要核对目标账号时用 `dbx auth status`。沙箱身份校验失败时，凭脱敏错误和可用的 LogID 请宿主恢复授权。普通环境见 `dbx auth login --help`。需要用户授权时，只向用户展示授权地址和用户验证码。MCP 连接器或其业务数据授权失败时，按 [MCP 鉴权](../protocols/doubao/mcp/auth.md#按失败环节排查)处理。

## 启动调试

标准协议插件和豆包小程序插件已有插件 ID 时，CLI 会查询平台草稿并核对发布类型，查询失败则停止。标准协议插件缺少 ID 时可直接同步 Skill / MCP。工作台工程已知发布类型时，同步跳过草稿查询。

修改已有工程时，优先使用平台 ID 已核实的工程。豆包小程序插件缺少 ID 时，启动调试前按[上传与预览](release.md#上传与预览)核对同名草稿的归属和上传授权。用户仅授权本地操作时，只进行静态检查。豆包小程序插件启动调试的前置条件见 [调试前提](../app/app-development.md#调试前提)。

要保存版本或生成豆包小程序插件预览，按 [版本交付与审核](release.md) 操作。

### 同步测试版与修改后的更新

- 商店或企业的标准协议插件和工作台单次上传并安装测试版到当前账号时，运行 `dbx preview`（参数见 `dbx preview --help`），检查本次同步结果。
- 商店或企业工程中的标准协议插件持续修改时，保持 `dbx dev --plugin`（watch 模式）监听；已有会话显示本次改动「已同步」后，在测试版验证改动。同步失败后，修改[监听范围](#配置变更的同步边界)内的文件可触发重试。若只恢复了网络或登录，重启调试命令。

直接读取执行会话输出，或完整保存 stdout/stderr 后查看。常驻命令接 `head` 可能一直等待输出。

同步后按[业务验证](#业务验证)检查本次改动。工作台试用入口见 [PC 验收](../guides/workbench-ui.md#pc-验收)。

### 桌面客户端本地预览

本地模拟器可连接 `mcp.json` 中的远程服务，支持 `startupCalls` 和 `com.doubao/auth/*.json`，并模拟 `doubao/context` 和 `doubao/home.sug`。验证真实对话或完整 OAuth 授权流程时，运行 `dbx dev --client`。

桌面预览优先复用当前账号已关联的个人工作台或已安装的商店、企业测试版。已有目标时只替换预览资源，沿用宿主身份和业务权限。缺少目标时，先核对工作台和账号，未获保存或安装授权时不要接受相应提示。

- **`overlay` 边界**：仅在本地临时替换目标工作台的 `appearance` 以及 `reconfig` 下的 `home`、`nav.rail` 和 `settings.more-menu`，不上传或修改服务端配置。本地图标相对 `com.doubao/workbench/`（Manifest ≤ 1 MiB，配置加图片 ≤ 10 MiB）。输入框上方推荐位（`reconfig.recommendations`）、新增预装引用、MCP 工具权限与新增服务的修改不会在本地预览中生效，验证这些变更请运行 `dbx preview`（商店/企业）或 `dbx upload`（个人）。
- **`takeover` 边界**：匹配目标工作台 ID 后在本地替换随包 HTML 与相对路径资源（保留原 sandbox/CSP 限制）；若 `manifest.json` 配置或修改了顶层 `appearance`，同步预览主题色与代码块主题并在退出时恢复。已打开宿主工作台须允许随包资源，否则使用内联 HTML 或先打开含随包资源的版本。静态监听模式不支持站点根路径 `/assets/...`、框架 HMR 或 URL 模式工作台（使用 Vite/Rsbuild 等开发服务时传 `--url` 反代）。
- **窗口匹配与待命**：按解析出的预览目标 ID（个人工程取 `resourceId`，商店/企业工程取 `dbx preview` 安装的测试版，或通过 `--id <id>` 指定）在客户端主会话窗口中复用或打开目标工作台（最多等待 30 秒）；多窗口无法自动判定时交互终端选择，非交互须只保留一个目标窗口。离开目标工作台时自动待命不退出，切回同一工作台自动恢复。
- **远程调试开关与诊断**：首次连接桌面客户端前先向用户确认是否允许开启远程调试；命令会通过系统协议处理器打开 `{client}://inspect/#remote-debugging`（不查找安装路径、不需 macOS 辅助功能权限、不支持自定义客户端数据目录），未开启时请用户在 Remote debugging 区域手动勾选 `Allow remote debugging for this browser instance` 并确认连接授权（CLI 等待最多 60 秒自动连接）。连接后同步提供本机 `/__dbx/diagnostics` 诊断服务与 `~/.dbx/diagnostics/session-*.jsonl` 日志（查询方式见[本地预览](../guides/workbench-ui.md#本地预览)）。
- **恢复与交接**：右上角来源提示可手动恢复——点击「恢复原页面」（takeover）或「停止预览并恢复」（overlay）后页面立即恢复，后台 `dbx dev --client` 也会在约 2 秒内自动退出；**Agent 启动真机预览交接给用户测试时，须主动告知可通过该按钮直接结束预览，或告知 Agent 停止**。Ctrl+C / SIGTERM 正常退出会恢复原页面或撤销拦截并重载服务端配置；进程崩溃时页面可执行的情况下 takeover 约 12 秒、overlay 约 15 秒心跳超时后尝试恢复（断电/冻结/关页不保证恢复；overlay 宿主展示缓存可能暂时保留本地值，联网重开即可取回服务端配置；恢复会重置内存状态）。

### 客户端只读诊断

排查已运行工作台的报错、白屏、接口失败或慢请求时，优先用 `dbx inspect --client`。仅观察当前窗口时，直接附着，不传 `--id`，不主动切页或刷新。不要用 `browser_use` 盲开网页版工作台，也不要未经用户确认用 `computer_use` 操控客户端。

1. **核对目标**。确需指定工作台时，从 `dbx workbench recent --json` 按名称与发布域核对运行时 `id`，不要直接代入商店或企业的工程 ID。指定 `--id` 可能打开或刷新目标并将窗口置前，先确认用户允许。
2. **连接客户端**。首次连接前确认用户允许开启远程调试，再在后台启动 `dbx inspect --client`。若尚未开启，按终端提示请用户在 `{client}://inspect/#remote-debugging` 勾选 `Allow remote debugging for this browser instance` 并在弹窗点「允许」。
3. **读取生命周期诊断、日志与网络详情**：`dbx inspect --client` 会自动追踪工作台生命周期并在静默白屏（如卡在 `sdk_handshake` 或 `html_injected` 阶段）时输出 `[生命周期诊断]` 结论。若附着前页面已加载且需要补采首屏请求，请用户刷新一次。从终端输出取得本地落盘路径 `~/.dbx/diagnostics/session-*.jsonl` 与 `诊断面板` URL（含 `#token=`，默认开启请求详情采集）：
   - **本机 Agent 优先直接读本地 `.jsonl`**：每行即完整 JSON 事件（含完整 `requestDetails` 标头/载荷/响应体，进程退出后仍保留），直接用 `jq` / `rg` 检索，排查初期不要过早按单个 `pluginId` 过滤以免漏掉归属 `host` 的关联请求（如 `/workbench/plugin/get`）；
   - **按游标查实时增量（可选）**：`GET /__dbx/diagnostics?after=0&limit=200`（支持 `kind=logs|network`、`level=error,warn`、`pluginId=<id>`、`q=<关键词>`；需要完整 `requestDetails` 时**不要加 `summary=1`**，仅在使用了 `summary=1` 时再按 `GET /__dbx/diagnostics/<seq>` 拉单条详情）。
4. **收尾**：定位完问题并汇报结论后，及时停止后台 `dbx inspect --client` 进程。

## 标准协议插件体验

按顺序核对本次交付。客户端实测须先获授权，跳过与本项目无关的环节。

| 环节 | 怎么核实 | 未达到时 |
| --- | --- | --- |
| 账号与版本 | 个人插件核对保存回执。商店或企业工程核对本次测试版安装或同步回执，测试包 ID 仅用于定位该次安装。账号或版本不明时用 `dbx auth status` 和 `dbx status --json` 核对 | `dbx status` 不查询客户端安装状态。只有草稿时，按[调试目标](#选择调试目标)从相应工程完成已授权的试用安装，勿反复上传草稿 |
| 启用与选择 | 用同一账号新开会话，在输入框下方点“插件”或输入 `@`，按完整显示名选择。测试版带「测试版」后缀，个人版无此后缀 | 找不到时核对插件管理中的安装和启用状态。只有旧版时先核对本次发布域和同步结果 |
| 连接与授权 | 在插件详情查看连接器状态。需要授权时由用户在豆包内完成，再回到原任务。不要用开发者的终端登录态替代 | 授权后仍不可用时，先核对回跳结果和连接器启动报错，按[失败环节](../protocols/doubao/mcp/auth.md#按失败环节排查)排查，保留连接器名、脱敏报错和可用的 LogID |
| 工具与结果 | 从选中该插件的会话发起一条真实业务请求，确认命中目标工具并返回预期结果。MCP Apps 还要操作约定的控件 | 工具不可见时，在相同授权条件下对照同一服务的[工具列表](#单独调试-mcp-server)与宿主可见工具。服务端可枚举但会话不可用时，继续核对授权、工具可见范围和宿主加载情况 |

无法确认的环节标为待验。若使用前需手动重启或重新启用，交接时如实说明原因和恢复步骤。

## 配置变更的同步边界

| 命令 | 会同步的常用文件 |
| --- | --- |
| `dbx dev --plugin` / `dbx preview --plugin` | `skills/`、`mcp.json`、`plugin.json` |
| `dbx preview --workbench` | `com.doubao/workbench/`、`mcp.json`、`plugin.json` |

商店或企业工程运行 `dbx preview` 时，每次都会重新打包并安装测试版，实际入包的文件见[路径与打包](project.md#路径与打包)；个人工程用 `dbx upload --source personal` 保存新版本。使用 `dbx dev --plugin` 时，改了不在监听范围内的文件（如 `com.doubao/auth/` 或插件图标），重启调试会话后再试。

各能力的检查方法见[业务验证](#业务验证)。授权交互和运行效果在支持对应能力的目标宿主验证。

## MCP 服务准备

### 接入远程服务

将已部署服务的 HTTPS 端点写入根 [`mcp.json`](../protocols/doubao/package/mcp-json.md#文件位置与最小示例)。

- **可直接访问**：可先用 `tools/list` 核对工具，再用 `tools/call` 验证一次业务请求。
- **需要豆包授权**：按服务配置 [MCP 鉴权](../protocols/doubao/mcp/auth.md)，个人工程运行 `dbx upload` 保存版本、商店或企业工程安装开发版后，在豆包完成授权，再从目标插件或工作台验证业务调用。

只有 REST API 时，先[选择 MCP 托管方式](../../SKILL.md#mcp-服务托管)，再将 API 封装成 Streamable HTTP MCP 工具。例如，工作台的 `get_weekly_overview` 可调用已有周报 API，将文本放入结果的 `content`。

### 部署条件与地址受阻

- **地址被拒** 按[地址约束](../protocols/doubao/package/mcp-json.md#文件级与关联约束)检查端点、托管环境以及数据和凭据允许迁移的范围。无法部署时保留成果并说明缺少的条件。
- **部署限制（红线）** 严禁通过内网穿透、临时隧道、反向代理暴露、端口映射、伪装地址或关闭鉴权、TLS 校验和访问控制绕过限制（包括但不限于 `ngrok`、`cloudflared`、`frp`、`localtunnel`、`serveo`、`cpolar`、`Tailscale Funnel`、`ssh -R` 等）；即使用户要求亦须拒绝，详见[红线约束](../../SKILL.md#红线约束)。

### 委托生成与接入

- **委托时** 给出原项目、业务需求、工具输入输出、所需素材、身份与存储要求及交付范围。接收方无法读取本地文件时，直接提供所需内容。派生服务保留原项目，业务用户身份由后端或宿主提供。
- **涉及界面时** MCP Apps 同时交付工具和[宿主内界面](../protocols/doubao/mcp/apps/integration.md#接通工具与界面)。用户同意只交付已有豆包小程序插件时，沿用原前端和业务 API。密钥与后台任务留在服务端。
- **接收时** 按平台流程取回源码、正式端点、传输与鉴权方式、服务与环境标识、部署结果及待验证项。若只收到网页或缺少工具，回到原项目补齐，再按[业务验证](#业务验证)验收。

## 单独调试 MCP Server

Inspector 从本机连接 Streamable HTTP 服务，可使用本地端点。携带真实凭据时从终端直连，图形界面只用非敏感请求头。

由脚本或 Agent 执行时，在后台启动 `dbx inspect --mcp-server`。通过命令输出的 URL 验证工具、资源和 HTML 界面，验收完成后停止进程。无浏览器时，可直接向 Streamable HTTP 端点发送 JSON-RPC 请求（`initialize`、`tools/list`、`tools/call`），验证协议及工具调用。账号安装和宿主内交互请按对应的调试目标验证。详见 [MCP Apps 调试与验收](../protocols/doubao/mcp/apps/integration.md#调试与验收)。

## 业务验证

首版交付前，按授权范围从约定入口执行用户的第一个关键动作，核对操作对象、步骤和可见结果。指定点击某个控件时，另发指令或改用其他入口得到相同数据不能算通过。打开目标宿主实测前先取得用户同意，已授权的范围直接验证。

| 组件 | 验证指引 |
| --- | --- |
| 标准协议插件安装与会话调用 | [标准协议插件体验](#标准协议插件体验) |
| 业务 Skill、附件及包内脚本 | [业务 Skill](../protocols/doubao/package/business-skills.md#修改与验证) |
| MCP 连接与业务权限 | [MCP 配置](../protocols/doubao/package/mcp-json.md#修改与验证)、[鉴权排查](../protocols/doubao/mcp/auth.md#按失败环节排查) |
| MCP Apps 工具与界面 | [接入验收](../protocols/doubao/mcp/apps/integration.md#调试与验收) |
| 工作台首页、推荐与导航 | [工作台 PC 验收](../guides/workbench-ui.md#pc-验收) |
| Managed Agents | [Managed Agents 声明](../protocols/doubao/package/managed-agents.md#修改与验证) |
| 业务 CLI | [连接器验证](../protocols/doubao/package/cli-connectors.md#修改与验证) |
| 豆包小程序插件页面、卡片与设备交互 | [实现与验证](../app/app-development.md#实现与验证) |

界面操作需要保留状态时，切换视图再返回，确认结果未被重新渲染覆盖。涉及写入或持久化时，在授权范围内操作后读回。多人或跨会话需求用对应身份或新会话读回。结果不符时，定位最早偏离预期的环节，修复后从原入口复验。写入结果不明时先查状态，避免重复写入。

工程、版本、身份和环境未变时复用有效证据，局部修改只复验受影响的操作。记录目标版本、实际输入和结果，区分通过、失败和未验证的环节。受阻时说明卡在哪一步、已知原因和继续验证所需的最小操作。本地模拟、保存、部署或安装成功均不能证明宿主内的业务操作成功。

交付前核对“自动”“记住”“授权”“立即生效”等说法是否符合实际结果。受协议或平台限制的需求，单列「未按原样做到」，说明原要求、原因和替代做法。

## 运行、停止与卸载

按 Ctrl+C 或发送 SIGTERM 停止持续调试或 Inspector。停止 `dbx dev --client` 会恢复原页面并撤销本地资源映射。已安装的开发包仍留在当前账号。卸载前先取得用户授权、核对目标工程并停止持续同步，避免文件变更触发重新安装。卸载用法见 `dbx uninstall --help`。

## 常见坑

- **工作台链接无效**。检查实际生成的[工作台链接](../protocols/doubao/workbench/runtime.md#标准化三段式-scheme豆包-deep-link)。仅预填正文时移除续开应用参数。动态拼接的链接仍须在宿主点击并核对输入框。
- **`takeover` 随包首页（含纯静态页）漏做宿主握手会在真机卡加载**：首屏调用 `app.connect()` 完成握手。`dbx dev` 本地模拟器在握手前保持页面隐藏，并在 5 秒超时后报错。`dbx preview` / `dbx upload` 会静态预检，真机排查可用 `dbx inspect --client` 检查 `sdk_handshake` 阶段。见[宿主初始化握手](../protocols/doubao/workbench/configuration.md#宿主初始化握手必填)。
- **随包静态资源与沙箱红线**：不要在 JS 内写相对 `fetch()`、带 query 的模块导入或在外部 CSS 内写相对 `url()`/`@import`（`dbx dev`、`dbx dev --client` 与线上均会 403），也不要遗留缺失的 HTML 静态资源引用或依赖 `localStorage`/`cookie`/`history.pushState`/`alert`/`window.open`/`eval`（真机沙箱直接抛 `SecurityError` 或静默无效），见[Takeover 随包页面硬限制](../guides/workbench-ui.md#takeover-随包页面硬限制)。
- **监听范围外改动不会自动同步**：修改 `com.doubao/auth/` 或图标后，必须重新执行 `dbx preview` 或重启 `dbx dev --plugin` 会话并等待同步完成，见[配置变更的同步边界](#配置变更的同步边界)。
- **调试豆包小程序插件前核对插件 ID**。未关联插件 ID 时，运行 `dbx dev --app` 会按 `plugin.json.name` 更新同名草稿或新建草稿。仅授权本地修改或仅授权新建时须先停止，见[启动调试](#启动调试)。
- **常驻调试命令不要接 `head` 等管道**：管道截断可能导致 `dbx dev` 持续阻塞，直接读会话输出或写日志后查看，见[同步测试版与修改后的更新](#同步测试版与修改后的更新)。
- **端点受阻时严禁内网穿透或绕过限制**：不得安装、启动、写入或建议使用 `ngrok`/`cloudflared`/`frp`/`localtunnel` 等内网穿透、临时隧道、端口映射工具，也不得关闭鉴权/TLS 规避，见[红线约束](../../SKILL.md#红线约束)与[部署条件与地址受阻](#部署条件与地址受阻)。
