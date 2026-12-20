# 开发调试

各调试命令的参数、枚举、默认目标与平台限制见 `dbx dev --help`、`dbx preview --help` 和 `dbx inspect --help`。

- **`dbx dev`（本地持续开发 / watch）**：工作台统一走纯本地预览（不上传测试版），`takeover` 开发与 Agent 自测默认优先走本地模拟器（免 `resourceId`，无需先 `dbx upload`；工作台包在 `workbench/` 子目录时可直接在外层目录运行）；仅在需要 `overlay` 原生组件、真实宿主权限/上下文、排查客户端真机问题或用户明确要求时，再使用 `dbx dev --client`（见[桌面客户端本地预览](#桌面客户端本地预览)）。标准协议插件（商店/企业）持续 watch 同步开发包；豆包小程序插件用 `dbx dev --app` 本地调试。
- **`dbx preview`（单次上传测试版）** 仅用于商店或企业的标准协议插件和工作台。测试版安装到当前账号，客户端名称带测试版后缀，Skill 使用服务端派生的隔离名称，不创建平台草稿或正式版本。[保存个人版](release.md#个人资源)、[试用豆包小程序插件](release.md#上传与预览)或保存可提审版本时用 `dbx upload`。

## 选择调试目标

| 任务 | 命令 |
| --- | --- |
| 本地模拟器预览工作台（`takeover` 默认优先，免 `resourceId`，含 `/__dbx/diagnostics`） | `dbx dev`（反代前端开发服务加 `--url`） |
| 桌面客户端实时预览工作台（`overlay`、需真宿主权限或用户要求真机时） | `dbx dev --client` |
| 持续监听并同步标准协议插件的 Skill / MCP（商店/企业） | `dbx dev --plugin` |
| 单次安装商店或企业的标准协议插件、工作台测试版 | `dbx preview` |
| 在豆包工作会话试用豆包小程序插件或用手机扫码预览 | [`dbx upload`](release.md#上传与预览)，等待云构建成功 |
| 本地编译豆包小程序插件，在 Web 模拟器中调试 | `dbx dev --app` |
| Agent / 脚本调试豆包小程序插件，供设备指令连接 | `dbx dev --app --agent --dev-id <id> --cwd <project>` |
| 只读排查客户端里已上线/运行中的工作台前端报错与网络异常（免源码） | [`dbx inspect --client`](#客户端只读诊断) |
| 单独检查 MCP Server 或 MCP Apps | [`dbx inspect --mcp-server <endpoint>`](#单独调试-mcp-server) |

**调试选型原则**：① 排查**线上/客户端运行中工作台**报错、白屏或接口失败，优先用 [`dbx inspect --client`](#客户端只读诊断)（不要用 `browser_use` 盲开网页）；② 修改**本地 `takeover` UI** 优先用 `dbx dev`（本地模拟器）；③ 需要 `overlay` 原生组件、真宿主权限或用户要求真机联调时用 `dbx dev --client`；④ 验证服务端配置变更（新增 MCP、Skill、模型、权限）时按[两档授权规则](../../SKILL.md#开发前确认)走 `dbx preview`（商店/企业）或 `dbx upload`（个人）。

豆包小程序插件工程在交互终端选择小程序插件调试后，会同时启动 Skill / MCP 同步；显式传 `--app` 仅启动豆包小程序插件。

Agent 操作豆包小程序插件真机时，保持 `dev --app --agent` 运行，用 `dbx app devices qr-code` 连接、`status` 查询目标，再执行页面或卡片推送、快照、截图和元素操作。启动与设备指令使用同一工程的 `--cwd` 和相同 `--dev-id`。具体流程见 [Agent 真机调试](../app/app-development.md#agent-真机调试)；标准协议插件或工作台调试不使用这些设备指令。

## 开放平台登录

需要核对目标账号时用 `dbx auth status`。沙箱身份校验失败时，凭脱敏错误和可用的 LogID 请宿主恢复授权。普通环境见 `dbx auth login --help`。需要用户授权时，只向用户展示授权地址和用户验证码。MCP 连接器或其业务数据授权失败时，按 [MCP 鉴权](../protocols/doubao/mcp/auth.md#按失败环节排查)处理。

## 启动调试

标准协议插件和豆包小程序插件已有插件 ID 时，CLI 会查询平台草稿并核对发布类型，查询失败则停止。标准协议插件缺少 ID 时可直接同步 Skill / MCP。工作台工程已知发布类型时，同步跳过草稿查询。

修改已有工程时，优先使用平台 ID 已核实的工程。豆包小程序插件缺少 ID 时，启动调试前按[上传与预览](release.md#上传与预览)核对同名草稿的归属和上传授权。用户仅授权本地操作时，只进行静态检查。豆包小程序插件启动调试的前置条件见 [调试前提](../app/app-development.md#调试前提)。

新增或移除 `com.doubao/app/` 后重启并选择调试目标。要保存版本或生成豆包小程序插件预览，按 [版本交付与审核](release.md) 操作。

### 同步测试版与修改后的更新

- 商店或企业的标准协议插件和工作台单次上传并安装测试版到当前账号时，运行 `dbx preview`（参数见 `dbx preview --help`），检查本次同步结果。
- 标准协议插件持续修改时，保持 `dbx dev --plugin`（watch 模式）监听；已有会话显示本次改动「已同步」后，在测试版验证改动。同步失败后，修改[监听范围](#配置变更的同步边界)内的文件可触发重试。若只恢复了网络或登录，重启调试命令。

直接读取执行会话输出，或完整保存 stdout/stderr 后查看。常驻命令接 `head` 可能一直等待输出。

同步后按[业务验证](#业务验证)检查本次改动。工作台试用入口见 [PC 验收](../guides/workbench-ui.md#pc-验收)。

### 桌面客户端本地预览

> **预览方式选择**：`takeover` 工作台在 Agent 自主自测阶段优先使用本地模拟器（`dbx dev`，已自动接入 `mcp.json` 远程服务、`startupCalls`、`com.doubao/auth/*.json` 及 `doubao/context` / `doubao/home.sug` 模拟）。当用户主动要求「调试 / 预览一下」且未指定方式时，按是否依赖真实宿主能力给出推荐并让用户二选一：**本地模拟器**（`takeover` 界面及标准 MCP 服务联调默认推荐，无需 `resourceId`）或**桌面客户端真机预览**（`dbx dev --client`，涉及 `overlay` 原生组件、真实对话流 / 完整 OAuth 授权链路或真机排查时推荐，首次需确认客户端远程调试授权）。

命令参数、客户端枚举与自动探测规则见 `dbx dev --help`。客户端真机预览仅支持 macOS 与 Windows：个人工作台需已关联 `resourceId`（交互终端可一键保存个人壳，非交互须先 `dbx upload` 或 `dbx pull`）；商店/企业工作台复用当前账号通过 `dbx preview` 安装的测试版（交互终端未安装时可一键安装，非交互须先 `dbx preview` 或显式传 `--id <id>`）。已有壳时只替换当前页面资源，不上传测试版，沿用宿主的工作台身份和业务权限。

- **`overlay` 边界**：通过 CDP 拦截 `/workbench/plugin/get` 响应，仅在 `plugin_id` 一致时替换 `home`、`nav.rail` 和 `settings.more-menu`，不上传或修改服务端配置。本地图标相对 `com.doubao/workbench/`，由 CLI 内联为 `data:image/...;base64`（Manifest ≤ 1 MiB，配置加图片 ≤ 10 MiB）。输入框上方推荐位（`reconfig.recommendations`）、新增预装引用、MCP 工具权限与新增服务的修改不会在本地预览中生效，验证这些变更请运行 `dbx preview`（商店/企业）或 `dbx upload`（个人）。
- **`takeover` 边界**：通过 CDP 读取当前首页 React props 中的 `workbench.id`（读不到时明确报错，不按标题猜测），匹配后替换 MCP App HTML。相对 JS、CSS、图片与模块从本地映射并保留原 sandbox/CSP 限制；已打开宿主工作台须允许随包资源的 HTTPS base/CSP，否则使用内联 HTML 或先打开含随包资源的版本。静态监听模式不支持站点根路径 `/assets/...`、框架 HMR 或 URL 模式工作台（使用 Vite/Rsbuild 等开发服务时传 `--url` 反代）。
- **窗口匹配与待命**：按解析出的预览目标 ID（个人工程取 `resourceId`，商店/企业工程取 `dbx preview` 安装的测试版，或通过 `--id <id>` 指定）筛选客户端 `*-chat` 聊天页面（不选 `*-launcher` 悬浮窗），优先复用已打开的同 ID 工作台或在现有会话页内导航（最多等待 30 秒）；多窗口无法自动判定时交互终端选择，非交互须只保留一个目标窗口。离开目标工作台时自动待命不退出，切回同一工作台自动恢复。
- **远程调试开关与诊断**：首次连接桌面客户端前先向用户确认是否允许开启远程调试；命令会通过系统协议处理器打开 `{client}://inspect/#remote-debugging`（不查找安装路径、不需 macOS 辅助功能权限、不支持自定义客户端数据目录），未开启时请用户在 Remote debugging 区域手动勾选 `Allow remote debugging for this browser instance` 并确认连接授权（CLI 等待最多 60 秒自动连接）。连接后同步提供本机 `/__dbx/diagnostics` 诊断服务与 `~/.dbx/diagnostics/session-*.jsonl` 日志（查询方式见[本地预览](../guides/workbench-ui.md#本地预览)）。
- **恢复与交接**：右上角来源提示可手动恢复——点击「恢复原页面」（takeover）或「停止预览并恢复」（overlay）后页面立即恢复，后台 `dbx dev --client` 也会在约 2 秒内自动退出；**Agent 启动真机预览交接给用户测试时，须主动告知可通过该按钮直接结束预览，或告知 Agent 停止**。Ctrl+C / SIGTERM 正常退出会恢复原页面或撤销拦截并重载服务端配置；进程崩溃时页面可执行的情况下 takeover 约 12 秒、overlay 约 15 秒心跳超时后尝试恢复（断电/冻结/关页不保证恢复；overlay 宿主展示缓存可能暂时保留本地值，联网重开即可取回服务端配置；恢复会重置内存状态）。

### 客户端只读诊断

排查**线上或客户端中已运行工作台**的前端报错、白屏、接口失败或慢请求时，**优先使用 `dbx inspect --client`**（参数与平台限制见 `dbx inspect --help`）。该模式纯只读、不修改任何页面、不要求本地源码或开放平台登录；**不要跳过 `dbx inspect --client` 直接用 `browser_use` 盲开网页版工作台，也不要未经用户确认用 `computer_use` 操控客户端窗口**。

标准排查流程：

1. **定位目标工作台 ID（可选）**：用户只给名称未给 ID 时，先运行 `dbx list --source <personal|enterprise|store> --type workbench --json` 或 `dbx workbench recent --json` 查找 `pluginId`；用户已在客户端打开目标工作台时，可省略 `--id` 直接附着。
2. **启动只读诊断**：首次连接前先向用户确认是否允许开启客户端远程调试，再在后台启动 `dbx inspect --client`（多客户端显式指定客户端名，按需传 `--id <pluginId>`）。若客户端尚未开启远程调试，按终端提示请用户在 `{client}://inspect/#remote-debugging` 勾选 `Allow remote debugging for this browser instance` 并在弹窗点「允许」，不要绕道盲查。
3. **读取生命周期诊断、日志与网络详情**：`dbx inspect --client` 会自动追踪工作台生命周期并在静默白屏（如卡在 `sdk_handshake` 或 `html_injected` 阶段）时输出 `[生命周期诊断]` 结论。若目标工作台在附着前已完成加载，先刷新一次工作台以捕获完整首屏网络请求。从终端输出取得本地落盘路径 `~/.dbx/diagnostics/session-*.jsonl` 与 `诊断面板` URL（含 `#token=`，默认开启请求详情采集）：
   - **本机 Agent 优先直接读本地 `.jsonl`**：每行即完整 JSON 事件（含完整 `requestDetails` 标头/载荷/响应体，进程退出后仍保留），直接用 `jq` / `rg` 检索，排查初期不要过早按单个 `pluginId` 过滤以免漏掉归属 `host` 的关联请求（如 `/workbench/plugin/get`）；
   - **按游标查实时增量（可选）**：`GET /__dbx/diagnostics?after=0&limit=200`（支持 `kind=logs|network`、`level=error,warn`、`pluginId=<id>`、`q=<关键词>`；需要完整 `requestDetails` 时**不要加 `summary=1`**，仅在使用了 `summary=1` 时再按 `GET /__dbx/diagnostics/<seq>` 拉单条详情）。
4. **收尾**：定位完问题并汇报结论后，及时停止后台 `dbx inspect --client` 进程。

## 标准协议插件体验

个人插件保存版本后，或商店、企业插件安装开发版后，在豆包输入框下方点“插件”，或输入 `@` 从“插件”候选中选择对应插件，以客户端实际显示名为准（开发版带测试版后缀，个人插件无此后缀）。用一条符合插件用途的请求检查输出。涉及连接器时，若提示未授权，从该插件详情完成连接后重试原请求。MCP Apps 还要打开界面并操作一次关键控件。

交接时给出插件名称、测试输入、预期结果和已经观察到的结果。只能核实保存或安装时，把客户端操作留给用户试用。

## 配置变更的同步边界

| 命令 | 涉及同步的文件 |
| --- | --- |
| `dbx dev --plugin` / `dbx preview --plugin` | `skills/`、`mcp.json`、`plugin.json` |
| `dbx preview --workbench` | `com.doubao/workbench/`、`skills/`、`mcp.json`、`plugin.json` |

修改范围以外的文件（如 `com.doubao/auth/` 或插件图标）后，重新执行对应 `dbx preview` 或重启 `dbx dev --plugin` 会话并等待同步完成。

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

在验收环节，打开目标宿主实测前先确认用户是否同意。用户已明确要求或同意实测时，直接按约定范围验证。核对目标工程、账号、版本和调用组件的归属，从用户实际使用的入口验证关键操作。各组件的检查方法见下表。

| 组件 | 验证指引 |
| --- | --- |
| 业务 Skill、附件及包内脚本 | [业务 Skill](../protocols/doubao/package/business-skills.md#修改与验证) |
| MCP 连接与业务权限 | [MCP 配置](../protocols/doubao/package/mcp-json.md#修改与验证)、[鉴权排查](../protocols/doubao/mcp/auth.md#按失败环节排查) |
| MCP Apps 工具与界面 | [接入验收](../protocols/doubao/mcp/apps/integration.md#调试与验收) |
| 工作伙伴 | [工作伙伴声明](../protocols/doubao/package/managed-agents.md#修改与验证) |
| 业务 CLI | [连接器验证](../protocols/doubao/package/cli-connectors.md#修改与验证) |
| 豆包小程序插件页面、卡片与设备交互 | [实现与验证](../app/app-development.md#实现与验证) |

写入或持久化需求在授权范围内操作后读回；多人或跨会话需求用对应身份或新会话读回。必要环境不可用时标记具体未验证项，已有失败先修复或交接阻塞，不以等待用户试玩代替错误处理。

同一证据可以覆盖多个检查项，不为完成清单重复调用。工程、版本、身份和环境未变时复用有效证据；局部修改只复验受影响链路。分别记录已通过、已知失败和未验证的环节，写清实际输入、结果与目标版本；模拟结果和部署成功不能代替宿主业务证据。

## 运行、停止与卸载

按 Ctrl+C 或发送 SIGTERM 停止持续调试或 Inspector。停止 `dbx dev --client` 会恢复原页面并撤销本地资源映射。已安装的开发包仍留在当前账号。卸载前先取得用户授权、核对目标工程并停止持续同步，避免文件变更触发重新安装。卸载用法见 `dbx uninstall --help`。

## 常见坑

- **`takeover` 随包首页（含纯静态页）漏做宿主握手会在真机卡加载**：首屏调用 `app.connect()` 完成握手。`dbx dev` 本地模拟器在握手前保持页面隐藏，并在 5 秒超时后报错。`dbx preview` / `dbx upload` 会静态预检，真机排查可用 `dbx inspect --client` 检查 `sdk_handshake` 阶段。见[宿主初始化握手](../protocols/doubao/workbench/configuration.md#宿主初始化握手必填)。
- **随包静态资源与沙箱红线**：不要在 JS 内写相对 `fetch()`、带 query 的模块导入或在外部 CSS 内写相对 `url()`/`@import`（`dbx dev`、`dbx dev --client` 与线上均会 403），也不要遗留缺失的 HTML 静态资源引用或依赖 `localStorage`/`cookie`/`history.pushState`/`alert`/`window.open`/`eval`（真机沙箱直接抛 `SecurityError` 或静默无效），见[Takeover 随包页面硬限制](../guides/workbench-ui.md#takeover-随包页面硬限制)。
- **非必要优先走本地模拟器**：`takeover` 工作台开发与自测默认运行 `dbx dev` 即可，勿无故切到真机；仅需 `overlay`、真实宿主权限/上下文或用户明确要求时再用 `dbx dev --client`，交付试用或同步测试版分别用 `dbx upload`（个人）与 `dbx preview`（商店/企业），见[桌面客户端本地预览](#桌面客户端本地预览)。
- **监听范围外改动不会自动同步**：修改 `com.doubao/auth/` 或图标后，必须重新执行 `dbx preview` 或重启 `dbx dev --plugin` 会话并等待同步完成，见[配置变更的同步边界](#配置变更的同步边界)。
- **缺 ID 调试豆包小程序插件会上传并匹配同名草稿**：无 `id` 时运行 `dbx dev --app` 会按 `plugin.json.name` 更新同名草稿或新建草稿；仅授权本地修改或仅授权新建时须先停止，见[启动调试](#启动调试)。
- **常驻调试命令不要接 `head` 等管道**：管道截断可能导致 `dbx dev` 持续阻塞，直接读会话输出或写日志后查看，见[同步测试版与修改后的更新](#同步测试版与修改后的更新)。
- **端点受阻时严禁内网穿透或绕过限制**：不得安装、启动、写入或建议使用 `ngrok`/`cloudflared`/`frp`/`localtunnel` 等内网穿透、临时隧道、端口映射工具，也不得关闭鉴权/TLS 规避，见[红线约束](../../SKILL.md#红线约束)与[部署条件与地址受阻](#部署条件与地址受阻)。
