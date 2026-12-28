# 豆包小程序插件接入火山 Supabase

需要新建 Workspace 时，遵循[新建火山 Supabase 工作区](mcp-service.md#新建火山-supabase-工作区)中的用户提示与命令要求。

## 选择认证模式

| 场景 | 使用模式 | 身份来源 | 详细文档 |
| --- | --- | --- | --- |
| 使用当前豆包账号 | `doubao-account-auth` | 豆包 `login_code` | [豆包账号登录示例](../../../examples/supabase-app-auth/doubao-account-auth/README.md) |
| 使用已有业务账号 | `custom-auth` | 业务认证服务 | [自定义业务账号登录](../../../examples/supabase-app-auth/custom-auth/README.md) |
| 工具无需用户身份 | `no_login` | 无 | [托管 MCP 服务](mcp-service.md) |

需要登录时，登录入口在自定义页 `src/auth/login-page/index.tsx` 和内置登录卡回调 `src/auth/login.ts` 中二选一。

## 数据隔离

MCP Function 从宿主注入的 `X-DB-ACCESS-TOKEN` 读取用户 JWT，可兼容 `Authorization: Bearer <JWT>`。将同一用户令牌交给 PostgREST，由 `auth.uid()` 和数据库 RLS 限制访问。表权限与策略按[业务工具与身份](mcp-service.md#业务工具与身份)配置。

## 工程接入

将示例增量文件合入 `dbx init <name> --app` 生成的工程，沿用模板依赖和 TypeScript 配置。用示例新建工程时，替换模板自带的咖啡示例 MCP 配置（根 `mcp.json`、`plugin.json` 中的 `mcpServers` 展示信息与 `com.doubao/app/manifest.yaml`）、示例页面、卡片注册和业务 Skill；没有端工具时无需保留 `com.doubao/app/tools.json`。续改工程时按需保留原业务功能。

将展示字段合入根 `plugin.json`，保留原工程名称、ID 和图标。根 `mcp.json` 中的服务地址须与 `com.doubao/app/manifest.yaml` 的 `mcp_server.end_point` 一致，Manifest 的工具名须与 `tools/list` 一致。登录回调填在 `mcp_server.user_auth`，后端按[打包规则](../../cli/project.md#路径与打包)放在插件根目录之外。
