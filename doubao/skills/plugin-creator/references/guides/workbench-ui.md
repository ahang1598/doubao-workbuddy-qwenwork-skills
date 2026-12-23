# 工作台工程约束与验收

工作台与 MCP Apps 的选型判断、首页布局/版心/标题/边距、颜色/字体/圆角及图标规范统一见工程根目录 `DESIGN.md` 与 [豆包设计指南](ui-design.md)。新建工作台先[确认首页形态](../../SKILL.md#开发前确认)，只给已有工作台增加入口时沿用其首页。本页聚焦工作台协议能力边界、Takeover 沙箱硬限制、本地预览与 PC 验收。

## 能力边界与配置要点

当前 SDK 的工作台 Manifest 定义了顶层 `appearance`（主题色 `themeId` 与代码块主题 `codeThemeId`，见[工作台外观](../protocols/doubao/workbench/configuration.md#工作台外观)）以及 `reconfig` 下的 `home`、`recommendations`、`nav.rail`、`composer.model-menu`、`settings.more-menu`。推荐问题的首位展示和曝光次数属于宿主策略，作者清单只填写已定义的字段。[工作台作者配置](../protocols/doubao/workbench/configuration.md#工作台作者配置)

- **场景推荐** 两种首页的推荐入口统一使用与 `home` 同级的 [`reconfig.recommendations`](../protocols/doubao/workbench/configuration.md#输入框上方推荐位)，按需在首页、会话页或两处展示。场景需要指定插件或 Skill 时，用 `select-resource` 选中资源。同一页中该资源的提示词放在同一入口的 `items` 中，用 `prefill` 预填，由用户发送。自定义卡片只填入文本不会选中资源。
- **导航与菜单** 要在侧栏展示已预装的插件，另配导航入口。头像菜单可打开业务工具页面或 HTTPS 帮助链接。
- **自定义首页** Takeover 随包页面只绘制首页主区。按可用宽度排版，为宿主的底部浮动输入框预留空间，可用[宿主主题变量](../protocols/specs/mcp-apps.mdx#theming)衔接外框。豆包推荐和常驻业务入口分开渲染，收到 `sug: null` 时清空旧推荐，保留常驻入口。[随包 HTML 示例](../../examples/workbench-custom-home.md) · [首页加载与上下文](../protocols/doubao/workbench/runtime.md#首页加载与上下文)
- **当前工作台协议不支持**：输入框快捷按钮、右栏接管、任意自定义色值（主题色仅支持 `appearance.themeId` 预设枚举）、安装时强制授权/引导、按用户持久保存配置（`additionalContext` 为所有安装者共用的静态文本）。模型选单需按[选择工作台模型](../protocols/doubao/workbench/configuration.md#选择工作台模型)核对企业是否开放。
- **能力受限时** 说明替代方案的差异，不擅自改变交付形态或关键交互。例如，推荐位与快捷按钮的入口不同，首页弹窗也不能替代授权。

### Takeover 随包页面硬限制

真实豆包宿主在无同源沙箱（`sandbox="allow-scripts allow-forms"`）与严格 CSP 下承载 `takeover` 页面，编写代码前先避开以下红线（详规见[宿主初始化握手](../protocols/doubao/workbench/configuration.md#宿主初始化握手必填)、[随包静态资源约束](../protocols/doubao/workbench/configuration.md#随包静态资源约束)与[沙箱运行时限制](../protocols/doubao/workbench/configuration.md#沙箱运行时限制)）：

| 维度 | 禁用 / 必挂写法 | 正确做法 |
| --- | --- | --- |
| **宿主握手（必填）** | 纯静态/单机页漏调握手（真机保持隐藏直至 120s 白屏）或 `availableDisplayModes` 漏含 `fullscreen` | 首屏调用 `app.connect()`，由 SDK 完成握手并应答宿主 `ping` |
| **随包静态资源** | 相对 `fetch()`、带 query 的 JS 模块导入、外部 CSS 相对 `url()`/`@import`、`<base>`、`/assets/...`（上线 403）；HTML 引用缺失文件或用 `.htm`/含 `%`/`:`（整页挂） | 宿主自动为无 query 的 `.js`/`.mjs` 注入 `importmap`；非 JS 资源请内联/打包或仅在 HTML 属性与内联 `<style>` 使用存在且合规的相对路径（入口必须 `.html`） |
| **存储与路由** | `localStorage`、`sessionStorage`、`document.cookie`、`indexedDB`、`history.pushState/replaceState` | `localStorage`/`sessionStorage` 仅内存有效不持久化、`document.cookie` 恒为空，`indexedDB` 与跨路径 `pushState` 抛 `SecurityError`；持久化改走 MCP，路由用 Hash 或内存状态；切走常驻不重载，按需订阅 `doubao/pageVisibility` |
| **弹窗 / 跳转 / RPC** | `alert`/`confirm`/`prompt`、`window.open`、`a[download]`、`<form>` 提交；`ui/open-link` 传 `http:`；`ui/message` 2s 频控或非 `user`；多 MCP 调无名 `tools/call` | 自绘 Modal；外链仅 `https:`/`doubao:` 调 `ui/open-link`；下载走 `ui/download-file`（1–10 文件 ≤ 25 MiB）；多 MCP 调 `doubao/callServerTool` |
| **动态代码与联网** | `eval()`、`new Function()`、未声明 `html.csp` 的外链/接口、`http://` CSP 域名 | 构建期预编译；外网仅用 HTTPS/WSS 并完整声明 `html.csp` |
| **权限与体积** | 强依赖 `camera`/`microphone`/`geolocation`（宿主默认未开放）；HTML 超过 10 MiB | 仅 `clipboardWrite` 默认开放（须在 `html.permissions` 声明）；控首页体积 ≤ 10 MiB |

## 差旅工作台示例

差旅插件和团队工作台可以沿用同一条行程记录。

1. 用户在对话里问「周二上午北京飞上海，下午两点在虹桥开会，选哪班？」差旅插件给出可读的文字建议和航班对比卡。点某班的「展开详情」后，用户在右侧看行李额度，在原对话追问到会场要多久。
2. 用户保存选择后，可在「我的行程」找回它，或点「起草报备」把这趟行程带到新会话，由用户补充事由后发送。
3. 团队工作台把「核对差旅标准」作为首页推荐，把「我的行程」放侧栏，把「差旅帮助」放头像菜单。复用已有差旅插件及其业务工具，避免为工作台另做一套行程页面。[Overlay 对话首页示例](../../examples/workbench-overlay.md) · [预装资源声明](../protocols/doubao/workbench/configuration.md#预装资源声明) · [默认首页与侧栏入口](../protocols/doubao/workbench/configuration.md#默认首页与侧栏入口)

## 本地预览

> **调试优先级**：非必要或未经用户明确要求真机预览时，自定义首页（`takeover`）的开发与 Agent 自测优先使用本地模拟器（`dbx dev`，参数见 `dbx dev --help`）。

自定义首页（`takeover`）运行 `dbx dev` 后，打开终端输出的本地预览地址；保持运行并保存 HTML 即自动刷新（使用开发服务可用 `--url` 反代）。本地模拟器支持宿主握手与 `ping` 心跳校验、接入工程 `mcp.json`（含 `doubao/callServerTool`、单服务 `tools/call` 与 `serverResources`、`startupCalls` / `doubao/claimStartup` 及 `com.doubao/auth/` 凭据），并在右上角「设置」抽屉提供 `platform`、`doubao/context`、`doubao/home.sug` 与 `doubao/pageVisibility` 模拟；同时校验随包资源、沙箱存储/路由及 RPC 协议规则，验收前须清零诊断错误。点击「调试」可按级别筛选日志，按 Ctrl-C 结束预览。商店或企业工程按[两档授权规则](../../SKILL.md#开发前确认)上传安装测试版时运行 `dbx preview`。

**Takeover 首页本地验收**。刷新预览，确认本次加载完成了握手且诊断错误已清零，再执行一次核心操作。示例在 `app.connect()` 成功后记录「工作台宿主握手完成」，可在调试面板、本地 `.jsonl` 日志或下方诊断接口中搜索。若超时未显屏或缺少该日志，检查首页是否加载了随包脚本，以及 `app.connect()` 是否报错。实现见[宿主初始化握手](../protocols/doubao/workbench/configuration.md#宿主初始化握手必填)。

在「网络」页签里可搜索请求地址，也可按方法、状态或顶栏的插件下拉框筛选。选中请求后可按需加载并查看 URL、所属插件、方法、状态、耗时及完整明细（详情采集默认开启，可随时在工具栏开关）。「标头」显示代码设置的请求头和浏览器允许页面读取的响应头；「载荷」显示查询参数和请求体；「响应」显示可读取的文本或高亮 JSON/SSE 正文。常见凭证字段会脱敏，二进制或超限的响应会标明省略原因。

刷新首页会在「网络」记录本地 HTML、CSS 和脚本的加载结果。CSP 拦截出现在「日志」中，可按策略名称或脚本路径搜索；连续完全相同的刷屏日志自动折叠为 `×N`。所有事件同步追加落盘到本地 `~/.dbx/diagnostics/session-*.jsonl`（自动轮转与过期清理），点击右上角「导出 JSON」可导出完整会话。

页面在预览页中运行时，即使日志面板收起，Agent 也能直接读取同一份日志。**本机 Agent 优先直接读取终端打印的本地日志文件 `~/.dbx/diagnostics/session-*.jsonl`**（每行即完整 JSON 事件，默认已包含完整 `requestDetails`，免令牌且退出后仍可回看；排查初期勿过早按单一 `pluginId` 过滤，避免漏掉 `host` 关联请求）。需要按游标只拉复现后的增量事件时，再调本机 `/__dbx/diagnostics` 接口（支持 `limit`、`kind`、`level`、`pluginId`、`q`、`summary=1`；查完整网络标头/载荷/响应体时**不要加 `summary=1`**）：

```sh
preview_url='粘贴本次完整本地预览地址'
base=${preview_url%%#*}
token=${preview_url##*#token=}
curl -fsS -H "Authorization: Bearer $token" "${base%/}/__dbx/diagnostics?after=0&limit=200"
```

在页面复现问题后，用刚才返回的 `nextCursor` 查询新增事件。预览链接里的令牌仅供本次本机调试使用。

```sh
cursor=0  # 替换为复现前返回的 nextCursor
curl -fsS -H "Authorization: Bearer $token" "${base%/}/__dbx/diagnostics?after=$cursor&limit=200"
```

若返回空列表，先看 `lastProbeReadyAt`。值为 `null` 表示服务尚未收到页面探针就绪信号；有时间戳表示该会话曾加载过预览页。

先看异常的 `message` 和 `stack`，从第一个业务文件的行列定位代码。按 `seq` 和 `time` 对照前后的 console、网络状态与耗时；相邻事件只作为线索。默认已开启请求详情采集，若使用了 `summary=1` 或需单独查看某条请求的完整 `requestDetails`（`url`、`headers`、`query`、`body`、`responseHeaders`、`responseBody`），按 `seq` 拉取单条详情：

```sh
curl -fsS -H "Authorization: Bearer $token" "${base%/}/__dbx/diagnostics/<seq>"
```

若需临时关闭或重新开启详情采集，可通过 `/__dbx/capture` 切换：

```sh
curl -fsS -X PUT -H "Authorization: Bearer $token" -H 'Content-Type: application/json' \
  -d '{"enabled":false}' "${base%/}/__dbx/capture"
```

排查 4xx / 5xx 时先看状态码和响应正文，结合请求参数及异常堆栈定位原因。纯布局问题仍需看页面。

当需要验证默认首页（`overlay`）原生组件、真实宿主上下文/权限，或用户明确要求真机预览时，可运行 `dbx dev --client` 在桌面客户端中实时预览（`takeover` 与 `overlay` 均支持）；仅排查客户端里已上线/运行中工作台的报错或网络异常时，使用 `dbx inspect --client`（见[客户端只读诊断](../cli/development.md#客户端只读诊断)）。两者输出的诊断地址与上述 `/__dbx/diagnostics` 接口完全一致，可直接沿用同一套 `curl` 命令或读取终端打印的 `~/.dbx/diagnostics/session-*.jsonl` 排查。宿主导航绑定、新增 MCP 服务与账号授权变更仍须保存/同步开发版后验证。

## PC 验收

按[业务验证](../cli/development.md#业务验证)确认用户同意实测。个人工程先通过 `dbx upload` [保存版本](../cli/release.md#个人资源)，商店或企业工程通过 `dbx preview` 安装测试版。若当前环境没有无侵入的客户端实测通道，未经用户明确确认不要调用桌面键鼠自动化操控客户端，默认将入口与下列检查步骤交接给用户确认，并注明已完成本地自测与待客户端确认项。

如需切换，点击左上角的「豆包工作」或当前工作台名称，在下拉列表中按完整显示名选择个人版或测试版。

下拉列表中找不到时，核对账号和版本状态，再到[我的工作台](https://www.doubao.com/chat/skills/workbench?view=created)找到目标版本，点击「使用」。若提示未开放工作台调试，记录账号、环境和请求 LogID，核查调试权限。

新建或更换首页时，先核对首屏是否为用户选定的对话首页或自定义首页，再验证本次改动涉及的交互。

- 改了**推荐或场景卡片**时，资源入口核对选中的插件或 Skill 及预填内容（如有），链接入口核对落地页。涉及多个资源时切换场景，确认选中项随之变化。需要调用时核对实际返回结果。随包 Skill 无需单独安装。
- 改了**自定义首页**时，从页面完成一次核心操作，依赖 MCP 时对照实际返回数据。例如，验证看板下钻时，先切换筛选条件再点汇总数字，确认明细与当前筛选和汇总值一致。缩矮窗口、把底部输入框展开到多行后再操作一次，确认关键信息仍可见、按钮仍可点。用到宿主推荐时，同时验证推荐被清空后常驻入口仍可用。商店或企业发布前，按[上传物料与图标](../cli/release.md#上传物料与图标)引导开发者配置实景首页图。
- 需要**用户录入数据**时，默认不预填示例，空列表也要提供新增入口。新增一条记录，核对明细和相关统计。若提供示例数据，明确标注并支持单独清除，验证清除示例后用户录入的记录仍在。
- 改了**侧栏或头像菜单**时，点击新增或修改的入口。在业务页面操作一次关键控件，打开帮助链接时核对落地页。
- 改了**模型配置**时，打开输入框的模型选单，核对可选模型和默认选中项。
- 改了**工作台外观**时，核对工作台整体主题色与对话内代码块的配色主题是否按 `appearance` 生效。
