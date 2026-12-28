# 火山 Supabase 托管 MCP 服务与 MCP Apps

标准协议插件或工作台可用同一个远程 MCP 服务提供工具，按需添加交互页面。完整可运行服务端参考见 [TODO 火山 Supabase 实现](../../../examples/supabase-todo-service.md)。使用 Supabase Auth 时，服务负责验证业务用户身份。需要豆包小程序插件的登录卡、手机号授权或平台换取令牌时，按[豆包小程序插件接入 Supabase](app-plugin-login.md)开发。

## 安装与首次授权

先运行 `byted-supabase-cli --help` 检查 CLI 是否可用。首次使用按[平台用户指南](https://docs.volcengine.com/docs/aidap/supabase-skill-user-guide?lang=zh)补齐缺少的步骤。

1. **安装工具。** 准备 Node.js（含 npm、npx）。找不到 `byted-supabase-cli` 时运行 `npx @byted-supabase/cli@latest install`，同时安装 CLI、准备平台原生二进制并同步匹配版本的官方 Skill。其他启动错误按实际报错处理。
2. **读取平台 Skill。** 平台操作前读取 `byted-supabase`。CLI 已安装但缺少该 Skill 时运行 `byted-supabase-cli skills install`。
3. **完成平台授权。** 先提示用户选择地域（Region），支持以下选项：

   - 华北 2（北京） / Beijing：`cn-beijing`
   - 华东 2（上海） / Shanghai：`cn-shanghai`
   - 亚太东南（柔佛） / Johor：`ap-southeast-1`

   用户确认地域后，按 `byted-supabase` 的认证说明核对当前账号和所选地域；尚未登录时，先向用户提示：“使用豆包账户登录火山 Supabase，可按活动规则领取代金券。”再运行 `byted-supabase-cli login`，引导用户完成命令提示的授权步骤，再查询所选地域的目标 Workspace/Branch 确认可访问。平台管理登录与业务用户鉴权分别处理。

已有安装按本次任务检查具体子命令：部署用 `functions deploy --help`，配置登录用 `auth integrations doubao configure --help`，域名映射用 `custom-routes upsert --help`（均在 `byted-supabase-cli` 后执行）。帮助中能看到目标子命令和所需参数即可复用；若提示未知命令或只显示父级帮助，按平台用户指南更新 CLI 后复查。

## 定位平台与工程

从已有工程、平台列表或部署回执定位 Workspace 和 Branch，记录实际 HTTPS Branch URL 与 Function 名称。平台管理账号、服务访问凭据和业务用户身份分别核对。已有资源直接复用。

从 `projects list` 读取 `REFERENCE ID` 填入 `--workspace-id` 或 `--project-ref`。

```sh
byted-supabase-cli branches list --workspace-id <workspace-id>
byted-supabase-cli endpoints list --workspace-id <workspace-id> --branch-id <branch-id>
```

修改已有服务前取得当前部署对应的源码与数据库结构。局部变更只更新受影响的 Function、表或策略，不重新创建整个 Workspace。

### 新建火山 Supabase 工作区

需要新建 Workspace 时，按 `byted-supabase` 的流程准备。每次创建前，必须先在对话中向用户展示以下收费说明和计费链接。

> 开通并使用 Supabase 服务（通用算力、数据库、存储、大模型等）后，将按实际用量对您的火山账户扣费，详见 [计费项与价格](https://docs.volcengine.com/docs/aidap/billing-items-and-prices?lang=zh)。

向用户展示收费说明和链接后，再执行以下命令创建工作区。实际命令必须显式传入 `--suspend-timeout-seconds 3600`，让算力空闲 1 小时后自动休眠。

```sh
byted-supabase-cli projects create "<project-name>" --suspend-timeout-seconds 3600
```

## 业务工具与身份

沿用工程使用的 MCP SDK 和传输实现，在 `supabase/functions/<function-name>/` 实现 `initialize`、`tools/list` 和 `tools/call`，校验工具参数与业务状态转换；连接与验证见[MCP 配置](../../protocols/doubao/package/mcp-json.md)。

| 业务要求 | 实现方式 |
| --- | --- |
| 公开数据查询 | 按实际访问范围开放工具，不增加用户登录流程 |
| 业务自有登录与用户数据隔离 | 由业务服务完成登录与用户绑定，验证用户令牌，以该用户身份访问数据库；身份不取自模型填写的 `user_id` |
| 标准 MCP OAuth 或静态凭据 | 按服务支持的方式[配置 MCP 鉴权](../../protocols/doubao/mcp/auth.md)，并验证授权结果；Supabase Auth 可用不代表已实现 MCP OAuth 发现 |

需要用户隔离时，通过用户 JWT 访问 PostgREST，并为相关表配置 RLS。业务读写不使用绕过 RLS 的 `service_role`；公开查询所需的授权和数据范围按业务单独定义。

### 建表与 RLS 迁移要点

- 需要按用户隔离数据的业务表：启用 `enable row level security`，按操作分别编写策略（`SELECT` 用 `USING`，`INSERT` 用 `WITH CHECK`，`UPDATE` 同时写 `USING` 与 `WITH CHECK`），并显式执行 `grant ... to authenticated` 以暴露给 Data API；公开只读表按业务实际范围单独定义授权；
- 已有表先检查现状，以增量迁移更新字段和策略，不要重放同名 `create policy`；
- 完整建表 SQL、`(select auth.uid())` RLS 写法、`byted-supabase-cli db query` 命令与 Deno Streamable HTTP Edge Function 代码见 [TODO 火山 Supabase 实现](../../../examples/supabase-todo-service.md#1-建表与-rls)；需要按用户隔离的业务在核对 `rowsecurity` 与策略后，仍须用两个真实用户身份验证数据隔离。

## 部署与连接

用户已授权部署且 Workspace、Branch、Function 明确后，发布本次代码：

```sh
byted-supabase-cli functions deploy <function-name> \
  --workspace-id <workspace-id> --branch-id <branch-id>
```

入口的 JWT 校验设置应匹配选定鉴权方式。需要由 Function 自行校验身份时，先实现受保护工具的令牌验证，再调整入口设置；不要为绕过一次 401 直接关闭校验。

从目标 Branch 的实际端点与部署结果取得 Function URL，并核对 MCP 路由。记录本次部署结果；命令超时或回执不完整时先查询原 Function 的部署状态与日志，再决定是否重试。

## MCP Apps 界面

已选 MCP Apps 时，按[MCP Apps 接入指引](../../protocols/doubao/mcp/apps/integration.md)将工具关联到 UI Resource，返回构建后的 HTML，并核对资源随本次服务部署可读取。UI 通过 MCP 调用相同业务工具，沿用服务的用户身份与权限。

外部请求、静态资源和 iframe 域名按该协议的 CSP 要求声明。本次未要求界面时只交付 MCP 服务。

## 验证与恢复

按[单独调试 MCP Server](../../cli/development.md#单独调试-mcp-server)连接实际端点。使用真实用户凭据时从终端验证初始化、工具列表和一次业务调用。MCP Apps 还需读取 UI Resource，并在目标宿主验证界面交互。

持久化操作在写入后读回；要求用户隔离时，用账号 A 创建记录，再用账号 B 查询和尝试修改该记录，确认策略拒绝越权。只开启 RLS 或只查询管理员视角不足以证明隔离生效。

| 失败环节 | 下一步 |
| --- | --- |
| CLI 登录或资源权限 | 核对平台账号、地域和原 Workspace/Branch；授权恢复后重试原操作 |
| 构建或部署 | 查看本次 Function 的错误与状态，修复后发布同一目标 |
| MCP 初始化或鉴权 | 核对实际 endpoint、传输和原响应，再按选定鉴权流程处理 |
| MCP Apps 界面或外部资源加载失败 | 核对 UI Resource URI、部署产物和 CSP 声明的域名 |
| 数据为空或越权 | 核对用户 JWT、表权限与 RLS；不切换成高权限 Key 规避 |

交接 Workspace、Branch、Function、正式 endpoint、鉴权方式、本次部署和业务验证结果，以及尚未完成的宿主验证。秘密凭据不进入交付包或回复。
