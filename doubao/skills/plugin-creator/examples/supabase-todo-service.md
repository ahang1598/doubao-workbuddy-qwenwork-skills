# TODO 火山 Supabase 实现

用火山 Supabase（PostgreSQL RLS + Deno Edge Function）实现个人待办 Streamable HTTP MCP 服务，沿用 [待办插件的业务契约](todo-plugin.md#业务契约)。CLI 安装、平台登录与排障见 [火山 Supabase 托管 MCP 服务](../references/platforms/volcengine-supabase/mcp-service.md)。

本例使用每位用户自己的 Bearer JWT，仅适用于支持[静态凭据](../references/protocols/doubao/mcp/auth.md)的商店或企业自建标准协议插件。个人工作台和 `dbx preview --workbench` 安装的测试版均不支持随包静态凭据。要与[待办工作台](workbench-custom-home.md)共用数据，请选用支持宿主 OAuth 授权的服务。豆包小程序插件见[豆包账号登录示例](supabase-app-auth/doubao-account-auth/README.md)。

## 1. 建表与 RLS

将 [TODO 示例工程](todo-mcp-apps/package.json) 复制到临时目录，进入该目录后使用随附的 [schema.sql](todo-mcp-apps/schema.sql)。

在已授权的目标 Branch 执行建表（已有表先核对现状再增量迁移，不要重放同名 `create policy`）：

```sh
byted-supabase-cli db query -f schema.sql \
  --workspace-id <workspace-id> --branch-id <branch-id>
```

## 2. 构建 Edge Function

在示例工程中运行以下命令。需要 Node.js 22.13 或更新版本。

```sh
npm install --no-package-lock
npm run build
```

构建将界面和脚本打包成单文件 HTML，写入 `supabase/functions/todo-mcp/ui-html.ts`，由 [Edge Function](todo-mcp-apps/supabase/functions/todo-mcp/index.ts) 随同部署。该函数提供 `todo_list`、`todo_create` 和 `ui://todo/list`。卡片通过宿主调用业务工具，函数用 `SUPABASE_ANON_KEY` 和当前用户 JWT 访问 PostgREST，按[用户身份与 RLS](../references/platforms/volcengine-supabase/mcp-service.md#业务工具与身份)隔离数据。

## 3. 部署与取得正式端点

```sh
byted-supabase-cli functions deploy todo-mcp --runtime deno \
  --workspace-id <workspace-id> --branch-id <branch-id>
byted-supabase-cli endpoints list \
  --workspace-id <workspace-id> --branch-id <branch-id>
```

使用实际 Branch 域名与函数路径组成正式端点 `https://<branch-domain>/functions/v1/todo-mcp`。保留默认入口 JWT 校验。

## 4. 验证与接入插件

准备账号 A 与账号 B 的两个真实 Supabase 测试用户（按 `byted-supabase` 或 Supabase Auth 登录接口分别取得各自的用户 access token JWT）。

1. 因函数保留了默认入口 JWT 校验，网关会拦截匿名请求，首次连接即须携带账号 A 的有效用户 JWT。携带真实用户令牌验证工具契约与数据隔离时，**优先直接用 `curl` 向端点发送 Streamable HTTP JSON-RPC**（`initialize`、`tools/list`、`resources/read`、`tools/call`），避免将真实用户 JWT 通过 `-H` 交给 Inspector 持久化到浏览器本地存储：

   ```sh
   curl -fsS -X POST "https://<branch-domain>/functions/v1/todo-mcp" \
     -H "Authorization: Bearer <用户A-JWT>" \
     -H "Content-Type: application/json" \
     -H "Accept: application/json, text/event-stream" \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
   ```

   核对初始化与 `tools/list` 后，通过 `resources/read` 读取 `ui://todo/list`，确认返回非空的 `text/html;profile=mcp-app`。再调用 `todo_create({ title: "整理本周计划" })`，记录返回的 `structuredContent.todo.id`（记为 `idA`），再用 `todo_list({ completed: false })` 查回同一条记录（有下一页时按返回的 `nextOffset` 翻页核对至末页 `null`）。

   用专用测试账号的短期令牌在 [Inspector](../references/cli/development.md#单独调试-mcp-server) 连接同一 HTTPS 端点。运行 `todo_list({ limit: 2 })`，检查卡片新增、刷新与翻页，确认第 1 页首位及刷新后都能看到新增记录的 ID，且能翻页查看更早记录。
2. 切换账号 B 的用户 JWT 重新验证（替换 `Authorization` 请求头中的令牌），调用 `todo_list({})` 并按返回的 `nextOffset` 逐页翻查至末页（`nextOffset: null`），确认所有分页结果中均不包含 `idA`；另以有效参数匿名调用受保护工具（不带 `Authorization` 头），确认返回 HTTP `401`。
3. 将正式端点写入 `mcp.json`。在 `com.doubao/auth/todo.json` 声明用户令牌（`id` 为 `token`，`source` 为 `2`），注入 `Authorization: Bearer ${token}`。
4. 用 `dbx preview --plugin` 安装测试版，分别用两个账号各自的令牌验证新增、查回和数据隔离。工作台可[预装已发布且可见的插件](../references/protocols/doubao/workbench/configuration.md#预装资源声明)。
