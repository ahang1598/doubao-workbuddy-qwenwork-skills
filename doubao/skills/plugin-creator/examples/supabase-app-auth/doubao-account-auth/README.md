# 豆包账号登录示例

用火山 Supabase 原生豆包认证，让当前豆包账号保存和查询自己的备忘录。已有独立账号体系时，参照[自定义业务账号登录](../custom-auth/README.md)。

## 1. 配置认证

准备开放平台账号和火山 Supabase 的[工具与登录态](../../../references/platforms/volcengine-supabase/mcp-service.md#安装与首次授权)，并确认目标 Workspace、Branch 和公开 anon key。首次创建关联应用时，按[上传与预览](../../../references/cli/release.md#上传与预览)保存基础工程，再到开放平台对应应用的「开发 → 开发配置」取得 AppID 和 AppSecret。

经授权在目标 Branch 配置 Doubao Auth。本例使用账号登录，手机号绑定设为 `disabled`，AppSecret 仅在服务端使用。

```sh
byted-supabase-cli auth integrations doubao configure \
  --workspace-id "$WORKSPACE_ID" --branch-id "$BRANCH_ID" \
  --app-id "$DOUBAO_APP_ID" --app-secret "$DOUBAO_APP_SECRET" \
  --phone-link-policy disabled --auto-create-user
```

## 2. 部署数据和工具

按[工程接入](../../../references/platforms/volcengine-supabase/app-plugin-login.md#工程接入)放置 `backend/`。经授权在后端目录执行以下命令，部署[数据表与 RLS](backend/schema.sql)及 [MCP Function](backend/supabase/functions/private-memo/index.ts)。函数入口校验的约束见[部署与连接](../../../references/platforms/volcengine-supabase/mcp-service.md#部署与连接)。

```sh
byted-supabase-cli db query -f schema.sql \
  --workspace-id "$WORKSPACE_ID" --branch-id "$BRANCH_ID"
byted-supabase-cli functions deploy private-memo --no-verify-jwt \
  --workspace-id "$WORKSPACE_ID" --branch-id "$BRANCH_ID"
```

## 3. 合入豆包小程序插件

将 `plugin/` 下的增量文件按工程接入指引合入原工程。同步替换 [MCP 配置](plugin/mcp.json)和 [Manifest](plugin/com.doubao/app/manifest.yaml)中的 Branch 域名，并补齐 Manifest 回调地址中的 anon key。在[运行配置](plugin/com.doubao/app/src/config/runtime.ts)中填写 AppID、Branch 根地址与 anon key 的默认值供云构建使用，并登记 Branch Request 合法域名。[业务 Skill 模板](plugin/skills/private-memo/SKILL.example.md)合入后命名为 `SKILL.md`。

## 4. 验证

上传前按[单独调试 MCP Server](../../../references/cli/development.md#单独调试-mcp-server)验证同一个正式端点允许匿名初始化和枚举两个工具。用有效参数匿名调用受保护工具应返回 HTTP `401`。按[上传与预览](../../../references/cli/release.md#上传与预览)交付测试版后，用两个真实豆包账号分别保存并查询备忘录，核对各自只看到自己的数据。
