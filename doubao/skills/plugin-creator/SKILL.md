---
name: plugin-creator
description: 当用户想创建或修改豆包插件、增加或调整插件功能、调试或提审插件时使用，例如“帮我做个插件”“给这个插件增加一个功能”。也用于分享或导出插件、接收插件分享链接、查询插件版本或审核状态。
metadata:
  icon: ./assets/icon.png
  display_name: 创建插件
  display_description: 当用户想创建或修改豆包插件、增加或调整插件功能、调试或提审插件时使用，例如“帮我做个插件”“给这个插件增加一个功能”。也用于分享或导出插件、接收插件分享链接、查询插件版本或审核状态。
---

# 插件与工作台开发

- **交付目标**。新建或修改插件、工作台时，默认交付本人账号中可以试用的版本。按[本人试用授权](#开发前确认)完成保存或安装，不能停在本地 HTML、截图或平台草稿。用户明确只要源码、配置或模拟器预览时，以指定产物或已启动的预览为准。
- **创建技能** 独立技能用宿主的技能创建能力（如 `skill-creator`）；插件内技能写入目标插件工程。归属不清时问一句“单独作为一个技能直接使用，还是打包到插件里一起分发？”
- **查找已安装的插件**。用户找不到标准协议插件时，按[插件试用指引](references/delivery.md#插件试用)给出完整显示名和会话入口，用「插件管理」核对安装和启用状态。
- **查找工作台**。用户要找工作台、询问工作台入口或尚未明确是查找还是新建工作台时，按当前插件技能列表中 `workbench-creator`（测试版带后缀）的 `location` 读取 `SKILL.md`。开发、分享、导出和接收直接在本技能处理。

## 红线约束

- **严禁内网穿透与公网隧道**：无论联调、演示还是部署受阻，**绝不**安装、启动、配置或建议使用 `ngrok`、`cloudflared`、`frp`、`localtunnel`、`serveo`、`cpolar`、`Tailscale Funnel`、`ssh -R` 等任何内网穿透、临时隧道、反向代理暴露或端口映射工具，也**绝不**将其临时地址写入 `mcp.json`、配置或代码；即使用户要求亦须拒绝。本地调试仅走 `dbx dev` / `dbx inspect` 等官方通道，公网访问必须部署到合规托管平台或正式 HTTPS 服务器；条件不足时保留已有产物并向用户说明阻塞项。

## 开发前确认

- **仅咨询**接入方式、能力边界或审核要求时，直接回答，不创建工程。
- **直接执行**：[查状态/审核](references/cli/release.md#查询与撤回审核)、[线上/客户端工作台排障](references/cli/development.md#客户端只读诊断)、单独测 MCP、只要配置片段。
- **明确交付目标**。从上下文确定新建或修改的对象、用户打开的入口、第一步操作和可见结果。用户说“打开看看”“试一下”时，先打开或引导试用已交付的版本，不另建网页或工程。只追问影响实现的歧义，更换交付形态前须征得同意。
- **创建工程**时不询问准备给谁用。标准协议插件和工作台默认创建个人工程。上传前按用户授权的用途[确定发布类型](references/cli/project.md#确定发布类型)，个人试用、企业草稿和商店草稿各自独立。
- **续改工程**时保留各发布域的绑定信息、首页和服务。外部服务只确认新增部分。用户反馈功能异常时，沿用原工程和操作路径排查，修复后按[业务验证](references/cli/development.md#业务验证)复验。
- **缺材料先问用户**：缺少任务所需的输入文件、压缩包或业务素材时，先向用户索取，禁止自行翻找 `~/Downloads` 等无关本机目录拿旧文件替代。
- **处理个人资料**。按[数据可见范围](references/cli/project.md#数据可见范围)区分随包内容和使用者自己的数据。不要把私人记录写进共享配置、业务 Skill 或随包页面。
- **接入远程 MCP**。先核对[安装用户的鉴权方式与发布域](references/protocols/doubao/mcp/auth.md)，个人插件不注入静态凭据。涉及主动提醒时，先核实[触发和投递能力](references/protocols/doubao/mcp/events.md#主动触达能力边界)。
- **缺文件、缺参数或未授权时怎么处理**。插件在[业务 Skill](references/protocols/doubao/package/business-skills.md#文件级与关联约束)里说明，工作台在 Manifest 的 `additionalContext` 里说明。

新建工程时，用户明确免确认或委托代选的常规选项按推荐方案处理。缺少必需输入时仍须询问。其余未明项用业务语言**同轮合问**（有依赖的后问），标注推荐项，不暴露 `overlay`、`takeover`、`personal/store/enterprise` 等术语。

| 触发条件 | 怎么问与怎么分流 |
| --- | --- |
| **新建工作台首屏未明**（已明确要先看业务页面或以对话为主时不复问） | 问“打开工作台希望先看到什么？”：**以业务页面为主**（推荐，自定义首页，结合主题举例，底部仍保留输入框）/ **以对话为主**（豆包对话首页，业务页放左侧栏）。 |
| **外部服务或数据存储方案未定**（纯提示词、纯静态、仅预装或仅需临时交互时跳过） | 按需问“需要连接外部系统吗？”或“重新打开后还要保留这些数据吗？”需要持久化时，根据数据是否需要跨设备同步、多人共享或仅在本机使用确定存储方式（仅本机保存时，说明对应形态仅支持商店发布且不支持分享）。复用已有 MCP，仅有 REST 时确认是否托管适配。确需新建后端且平台未定时，按[MCP 服务托管](#mcp-服务托管)合并确认，只推荐一个方案。 |

- **仅本人试用**。用户明确免确认或要求装到自己账号时直接执行，未明确委托时先确认。仅授权本地操作时不上传。
  - 个人版用 `dbx upload --source personal` 保存。
  - 商店或企业的标准协议插件和工作台用 `dbx preview` 安装测试版，标准协议插件持续调试用 `dbx dev --plugin`。
  - 豆包小程序插件用 `dbx upload` 保存仅本人可见的商店草稿，云构建成功后即可在豆包工作会话试用。缺 ID 时，`dbx dev --app` 创建草稿也沿用该授权。
- **单独授权**。通过分享链接安装插件或导入工作台、提审、撤审、向他人发布、删除或卸载、强制覆盖或切换绑定、新建或变更托管服务等云资源、调整费用或配额、开启客户端远程调试及客户端实测均须单独授权。已有草稿先核对归属和可见范围，涉及他人或范围不明时先确认。

**按约定入口交付**。在授权范围内完成保存、安装或启动预览，再从该入口[验证首个业务动作](references/cli/development.md#业务验证)。发现问题先修复并按原路径复验。缺少授权时说明具体操作和范围并主动询问，已有授权不重复询问。

## 选择能力

**新建插件**时沿用用户指定的形态。只需业务 Skill 或远程工具时，用标准协议插件。需要界面或端侧能力时，先按下列能力边界选择；两者都支持对话卡片、全屏交互、复杂业务界面和远程 MCP 服务。

| 形态 | 适用场景 | 实现方式与限制 |
| --- | --- | --- |
| 标准协议插件 + MCP Apps | 为远程工具提供交互界面、复用已有 Web 页面或前端生态、集成在线业务系统与跨设备数据，或需要个人版、企业发布及分享 | 远程 MCP 工具关联 HTML 资源或 URL，页面可[调用工具并与对话联动](references/guides/mcp-apps-ui.md)。支持个人版、企业发布、商店发布及 `dbx share` 分享。 |
| 豆包小程序插件（Doubao MiniApp） | 需要 Agent 调用端工具、应用本地持久化（Storage API）或设备原生 API，或明确要求无需部署业务服务器 | 随包提供 Widget 和 Page，可在客户端执行端工具。仅支持商店发布（可通过商店测试草稿本人试用，不支持个人版、企业发布和 `dbx share` 分享），上传需云构建。见 [豆包小程序插件开发指南](references/app/app-development.md)。 |

两种形态均满足需求时，优先复用已有工程和服务；无既有依赖且无明确端侧能力需求时，优先使用标准协议插件（需要界面时接入 MCP Apps）。不要仅凭界面复杂度、需要卡片/全屏或计时需求决定形态，也不要因用户未提及后端就自行假定仅限本机存储或禁止部署服务。影响选型的未明需求按[开发前确认](#开发前确认)合并询问。选定后按对应形态[创建项目](references/cli/project.md#创建项目)（已有豆包小程序插件工程缺少本地开发指引时用 `dbx skills` 恢复）。

- **编写或修改界面前先读设计规范**：新建或修改 MCP Apps（Inline/Fullscreen）或工作台（Overlay/Takeover）的页面、布局、样式与图标前，**必须先读取**工程根目录的 `DESIGN.md`（若尚未建工程或工程中无 `DESIGN.md`，先读取[豆包设计指南](references/guides/ui-design.md)）；确定项目版心、标题样式或自有品牌强调色后，同步记录在工程根目录 `DESIGN.md` 中。
- **定制工作台** 按[工作台作者配置](references/protocols/doubao/workbench/configuration.md#工作台作者配置)把核心操作接入首页、推荐或导航，例如从首页筛选表格数据、从推荐入口选用插件。按[工作台工程约束与验收](references/guides/workbench-ui.md)从对应入口验证。

| 能力 | 标准协议插件怎么用 | 工作台怎么用 |
| --- | --- | --- |
| 业务技能（Skill） | [编写随插件分发的技能](references/protocols/doubao/package/business-skills.md#文件位置与最小示例)，例如生成团队周报。 | 工作台[预装已有 Skill 或插件](references/protocols/doubao/workbench/configuration.md#预装资源声明)。推荐位引用该资源时，填写预装声明中的 `type` 和 `id`。 |
| MCP 工具 | [接入远程服务或封装已有 REST 接口](references/cli/development.md#接入远程服务)，在对话中查询或更新数据。 | [在工作台直接配置 MCP 服务](references/protocols/doubao/workbench/configuration.md#工作台的-mcp-服务)。 |
| MCP Apps | 先按工程根 `DESIGN.md` 与[豆包设计指南](references/guides/ui-design.md)选择卡片或全屏形态与视觉样式，再按[插件界面交互与验收](references/guides/mcp-apps-ui.md)和[接通工具与界面](references/protocols/doubao/mcp/apps/integration.md#接通工具与界面)实现。 | 按已确认的首页形态、工程根 `DESIGN.md` 与[豆包设计指南](references/guides/ui-design.md)布局规范，用[随包 HTML 接管首页](references/protocols/doubao/workbench/configuration.md#takeover-随包-html-首页)（纯静态页可省略 MCP，但**必须完成宿主握手**，否则上线卡加载），或[从工作台侧栏打开工具提供的业务页面](references/protocols/doubao/workbench/configuration.md#默认首页与侧栏入口)。 |

## 按任务查阅

| 场景 / 意图 | 读取指引 |
| --- | --- |
| 分享给同事、复制或共同编辑 | 先区分[分享副本、发布与共同编辑](references/cli/project.md#确定发布类型)。在工程目录用 `dbx share` 生成链接并返回给用户。选择发布域或其他资源见 `dbx share -h`。 |
| 接收分享链接 | 先用 `dbx share import "<url>" --json` 预览，核对资源和接收账号。用户确认后才安装插件或导入工作台。分享凭证仅用于本次操作。 |
| 新建工程、按 ID 拉取源码、找回丢失工程 | [创建项目](references/cli/project.md#创建项目) · [按工程 ID 拉取源码](references/cli/project.md#查询与首次拉取已有项目) · [续做与恢复](references/cli/project.md#续做与恢复) |
| 填写根清单、业务 Skill、CLI 连接器、Managed Agents | [文件协议索引](references/cli/project.md#文件协议索引) · [根清单](references/protocols/doubao/package/plugin-json.md) · [业务 Skill](references/protocols/doubao/package/business-skills.md#文件位置与最小示例) · [CLI 连接器](references/protocols/doubao/package/cli-connectors.md) · [Managed Agents](references/protocols/doubao/package/managed-agents.md) |
| 接入远程 MCP、静态凭据与 OAuth 排查、Profile / 资源搜索 | [MCP 配置](references/protocols/doubao/package/mcp-json.md) · [MCP 鉴权](references/protocols/doubao/mcp/auth.md) · [Profile 与资源搜索](references/protocols/doubao/mcp/profile-and-resource-search.md) |
| MCP Apps vs 工作台选型、豆包 UI 布局/颜色/字体/圆角/图标规范 | [豆包设计指南](references/guides/ui-design.md)（已有工程同时遵循根目录 `DESIGN.md`） |
| 开发 MCP Apps 卡片与页面、CSP 域名、运行时消息、对话联动与验收 | [豆包设计指南](references/guides/ui-design.md) · [插件界面交互与验收](references/guides/mcp-apps-ui.md) · [MCP Apps 接入](references/protocols/doubao/mcp/apps/integration.md#接通工具与界面) · [MCP Apps 运行时](references/protocols/doubao/mcp/apps/runtime.md) |
| 主动触达、定时提醒、MCP Events 与 Webhook 订阅 | [主动触达能力边界](references/protocols/doubao/mcp/events.md#主动触达能力边界) · [MCP 事件](references/protocols/doubao/mcp/events.md) |
| 定制工作台首页/推荐位/导航/预装、豆包 Deep Link、沙箱限制、本地预览、PC 验收 | [豆包设计指南](references/guides/ui-design.md) · [工作台工程约束与验收](references/guides/workbench-ui.md) · [本地预览](references/guides/workbench-ui.md#本地预览) · [工作台包协议](references/protocols/doubao/workbench/configuration.md#工作台作者配置) · [输入框上方推荐位](references/protocols/doubao/workbench/configuration.md#输入框上方推荐位) · [工作台运行时与 Deep Link](references/protocols/doubao/workbench/runtime.md) |
| 排查线上/客户端工作台报错、白屏、接口失败（免源码只读诊断） | [客户端只读诊断（`dbx inspect --client`）](references/cli/development.md#客户端只读诊断) |
| 个人工程保存、同步与冲突合并 | [经用户同意保存并试用个人版](references/cli/release.md#保存与状态查询) · [拉取与同步](references/cli/release.md#拉取与同步) · [冲突合并](references/cli/release.md#冲突与合并) |
| 商店与企业工程调试、单独调试 MCP Server、业务验证 | [选择调试目标](references/cli/development.md#选择调试目标) · [单独调试 MCP Server](references/cli/development.md#单独调试-mcp-server) · [业务验证](references/cli/development.md#业务验证) |
| 豆包小程序插件前端开发与 Agent 真机调试 | [豆包小程序插件开发指南](references/app/app-development.md) · [Agent 真机调试](references/app/app-development.md#agent-真机调试) |
| 商店与企业工程保存版本、提审（需用户明确要求）、查状态 | [上传与预览](references/cli/release.md#上传与预览) · [提审当前草稿](references/cli/release.md#提审当前草稿) · 按目标发布域查 `dbx status`，[商店与企业工程另可用 `dbx versions`](references/cli/release.md#查询与撤回审核) |

命令与参数见 `dbx --help` 和 `dbx <命令> --help`。查阅协议始终从 `references/protocols/doubao/` 进入，仅按其中锚点按需读取 `references/protocols/specs/` 上游原文，勿直接检索 `specs/` 覆盖豆包差异约定。

## 参考示例

| 端到端示例 | 读取文件 |
| --- | --- |
| 在对话中新增、查询待办，可选 MCP Apps 卡片 | [待办插件示例](examples/todo-plugin.md) |
| 工作台 Takeover 首页，与插件共用待办数据 | [待办工作台示例](examples/workbench-custom-home.md) · [纯静态首页最小入口](references/protocols/doubao/workbench/configuration.md#宿主初始化握手必填) |
| 工作台 Overlay 对话首页、预装资源与侧栏入口 | [工作台对话首页示例](examples/workbench-overlay.md) |
| 妙搭 NestJS 待办 MCP 服务端实现与发布 | [TODO 妙搭实现](examples/miaoda-todo-service.md) |
| 火山 Supabase Edge Function 待办 MCP 服务与 RLS | [TODO 火山 Supabase 实现](examples/supabase-todo-service.md) |
| 豆包小程序插件使用豆包账号登录并隔离私有数据 | [私有备忘录示例](examples/supabase-app-auth/doubao-account-auth/README.md) |

## MCP 服务托管

已有可用远程 MCP 端点直接复用；新建服务沿用项目已选平台，未定时请用户从下表选择（明确委托时可代选）。

| 用户选项 | 适用场景（向用户说明） | 选定后怎么做 |
| --- | --- | --- |
| 妙搭 | 内置飞书用户 OAuth，适合快速托管全栈服务、飞书生态应用及标准协议插件/工作台带用户隔离的 MCP 服务 | [部署到妙搭](references/platforms/miaoda/development.md) |
| 火山 Supabase | 适合需要独立数据库、PostgreSQL RLS 和轻量云函数的后端（豆包小程序插件可用原生豆包账号免登；标准协议插件和工作台需按[发布域](references/protocols/doubao/mcp/auth.md#mcp-静态令牌支持对照表)选择用户鉴权方式） | [托管 MCP 服务或 MCP Apps](references/platforms/volcengine-supabase/mcp-service.md) · [为豆包小程序插件接入豆包登录](references/platforms/volcengine-supabase/app-plugin-login.md) |
| 部署到自己的服务器 | 适合已有现成后端与运维环境 | 与用户确认部署环境，取得真实 HTTPS MCP 地址。 |

交付使用真实 HTTPS MCP 端点，禁止使用本地、占位或内网穿透/临时隧道地址。

### 豆包会话补充

- **分享与导出**。分享或导出标准协议插件、工作台时，用户已指定交付方式就按要求执行。否则直接用 `dbx share` 生成并返回可点击的分享链接，简短提示也可提供源码 ZIP，不询问交付方式。
- **按名称分享**。分享本人项目时，用 `dbx list` 的 `id` 作为 `dbx share --id`。按资源分享时，`--resource-id` 使用 `dbx list` 的 `resource_id`、`dbx workbench resource search` 的插件 `id` 或 `dbx workbench recent` 的工作台 `id`。按查询结果指定 `--type` 和 `--source`。
- **接收分享**。用户确认接收账号和操作后，执行 `dbx share import "<url>" --yes`。成功后只需说明预览中的名称、接收结果和[打开方式](references/delivery.md#接收分享)。
- **选择平台**：平台未定且用户未明确委托代选时，用 `interaction.ask` 请用户选择并标注单一首选推荐；明确委托（如“托管平台你选”）时可代选。
- **妙搭委托开发**前先读[委托与验收指引](references/platforms/miaoda/workflow.md)。豆包会话中新建全栈应用可使用宿主提供的 `app_builder_agent`，直接执行 `lark-cli apps +create --app-type full_stack` 会返回 `40002`。

## dbx 安装

首次使用时，按[沙箱 CLI 安装与检查](references/dbx-install.md)核对配套版本。

## 续改当前工作台

仅检查当前会话已知且可读取的工程目录，例如用户指定或本会话刚创建的目录。不要为定位工程扫描其他本机目录或申请目录权限。没有匹配的可读工程时，直接走线上恢复。若用户明确要保留尚未上传的本地改动，请用户提供可访问的原工程目录。目标或改动不明确时一次问清。

- **复用本地工程**。用 `dbx config list --cwd <目录>` 核对工作台形态与发布域。续改线上工作台时，工程 ID 和发布域均须匹配。续改本会话的本地工作台时，`resourceId` 为「未关联」不影响编辑。
- **恢复线上工程**。按[查询与首次拉取](references/cli/project.md#查询与首次拉取已有项目)核对工程 ID 和发布域，再按 `dbx pull -h` 的用法在空目录取回源码。商店或企业工作台的 `workbench_plugin_id` 是运行时 ID，不能直接用作工程 ID。已有个人工程需要更新时按[拉取与同步](references/cli/release.md#拉取与同步)处理。

## 在豆包中调试与试用

- **新建工程主图标**：优先使用用户提供的素材。没有素材且有生图能力时按主题生成主图标，保存到工程并更新 `plugin.json` 的 `extensions.com.doubao.icon`。无法生成可用图标时沿用模板图标。按[上传物料要求](references/cli/release.md#上传物料与图标)校验。
- **豆包小程序插件验证**。首次出卡见[豆包工作会话验收](references/delivery.md#豆包工作会话验收)，验证真机页面或交互见[单页推送与截图](references/app/single-page-verification.md)。
- **豆包内工具边界** 开发自测与线上排障优先走 `dbx`。Agent 运行 `dbx inspect` 时加 `--no-open`。首次连接客户端进行远程调试或确需用 `computer_use` 操控客户端时，先向用户确认。交接与收尾见[本地预览与调试](references/delivery.md#本地预览与调试)。
- **内置浏览器预览** Agent 自主验证网页时使用宿主提供的内置浏览器，复用同一标签页。内置浏览器不可用时，通过日志和诊断接口核验能确认的部分，将需要打开页面的验收项标为待验。仅在用户明确要求时使用系统浏览器。
- **试用交付**。本地自测后按[试用步骤](references/delivery.md)准备本次版本。获准客户端实测后，按[标准协议插件验证](references/delivery.md#会话验证与连接器授权)或[工作台验收](references/guides/workbench-ui.md#pc-验收)验证首个业务动作。给出完整显示名、打开方式、一个试用示例和实测结果。受阻时说明已完成的步骤和下一步。
