# TODO 插件与 MCP Apps 示例

本例让用户在豆包说“记一条待办”，再用“查看我的待办”查回同一条记录。已有可访问的 HTTPS MCP 服务时，按实际工具名和 schema 接入。

需要新建待办服务时，按[选择 MCP 托管方式](../SKILL.md#mcp-服务托管)确认平台，再参考对应实现部署，例如 [妙搭](miaoda-todo-service.md)或[火山 Supabase](supabase-todo-service.md)。

## 业务契约

个人待办包含 `id`、`title`、`completed`；ID 由服务生成，标题去空白后长度为 1–200 个字符。持久化记录另存所属用户，身份由已验证的请求上下文提供，不从工具入参接受用户 ID。查询和写入都限制当前用户，业务结果不返回内部身份或审计字段。

| 工具 | 输入 | structuredContent | 行为 |
| --- | --- | --- | --- |
| `todo_list` | 可选 `completed`；`offset=0`、`limit=20`，上限 50 | `{ items: [{ id, title, completed }], nextOffset }` | 按创建时间倒序，同一时间按 ID 倒序，末页 `nextOffset=null` |
| `todo_create` | `title` | `{ todo: { id, title, completed } }` | 新建未完成待办；重复调用会新增 |

每个工具声明输入、输出 schema，并提供可读的 `content`。查询标注只读，创建非幂等。业务失败用 `isError: true` 返回原因。

## 可选 MCP Apps 界面

需要待办卡片时，按 [MCP Apps 接入](../references/protocols/doubao/mcp/apps/integration.md#接通工具与界面)在所选远程 MCP 服务中将 `todo_list` 关联到 UI 资源。可参考[卡片源码](todo-mcp-apps/app.js)和[服务端资源声明](todo-mcp-apps/supabase/functions/todo-mcp/index.ts)。

## 目录与完整配置

```text
todo-demo/
├── project.json
├── plugin.json
├── mcp.json
└── skills/
    └── todo-list/
        └── SKILL.md
```

新项目运行 `dbx init <项目名>` 创建骨架，再按字段合并以下配置。已有项目保留各发布域的绑定信息和其他能力配置。命名、必填字段及路径约束分别见 [根清单](../references/protocols/doubao/package/plugin-json.md)、[MCP 配置](../references/protocols/doubao/package/mcp-json.md)、[业务 Skill](../references/protocols/doubao/package/business-skills.md)。

### plugin.json

填写项目名称和展示信息，工程发布类型沿用根目录的 `project.json`。

```json
{
  "name": "todo-demo",
  "description": "添加和查看个人待办",
  "extensions": {
    "com.doubao": {
      "displayName": { "zh": "待办清单" },
      "mcpServers": {
        "todo": {
          "displayName": { "zh": "待办服务" },
          "displayDescription": { "zh": "添加和查看个人待办" }
        }
      }
    }
  }
}
```

### mcp.json

将占位地址替换为已验证的实际 HTTPS MCP endpoint：

```json
{
  "mcpServers": {
    "todo": {
      "type": "streamable-http",
      "url": "https://example.com/mcp"
    }
  }
}
```

两个 JSON 文件中的服务键统一为 `todo`：连接配置使用 `mcpServers.todo`，展示配置使用 `extensions["com.doubao"].mcpServers.todo`。Skill 正文中的工具名须与服务实际返回的 `tools/list` 一致。

服务支持宿主 OAuth 授权时，可在[待办工作台](workbench-custom-home.md)的 `mcp.json` 中配置同一服务。两个入口用同一业务账号授权，按返回的待办 ID 核对数据。

### skills/todo-list/SKILL.md

按实际工具 schema 调整正文，并补充服务的数据保存与可见范围说明。首次保存版本前，为 Skill 选一个未使用的名称，例如 `todo-demo-list`，并同步修改目录名和 `name`。

```markdown
---
name: todo-list
description: 用户说“帮我记一条待办”或“查看我的待办”时，添加或查询个人待办。
metadata:
  display_name: 待办清单
  display_description: 记一条待办，或查看自己的待办清单。
---

# 待办清单

- 查看待办：调用 `todo_list({})`，空列表为 `items: []`。
- 新增待办：调用 `todo_create({ "title": "用户提供的标题" })`，标题去除首尾空白后不能为空，ID 由服务生成。
- 按工具结果回复。创建超时后查询未完成待办，按 `nextOffset` 翻页核对，避免重复添加。
- 缺标题先问，不擅自补填。缺文件或路径无效时告知用户，不扫描目录或跨设备查找。服务未授权时引导授权，不改用本机命令行。
```

## 调试与验证

1. 用实际 HTTPS MCP 端点替换占位地址，按服务配置[鉴权](../references/protocols/doubao/mcp/auth.md)。用 `dbx inspect --mcp-server <HTTPS MCP 地址> --no-open` 连接远程服务并检查两个工具。无浏览器环境可直接发 JSON-RPC，见[单独调试 MCP Server](../references/cli/development.md#单独调试-mcp-server)。
2. 个人工程用 `dbx upload` [保存版本](../references/cli/release.md#个人资源)，商店和企业工程用 `dbx preview --plugin` [安装测试版](../references/cli/development.md)。上面的 Supabase 静态令牌示例仅适用于商店或企业插件。
3. 在豆包里说“帮我记一条待办：整理本周计划”，再开新会话说“查看我的待办”，核对记录 ID 与标题。使用另一测试账号时，列表应只包含该账号的记录。
4. 提供 MCP Apps 界面时，用已有 20 条待办的账号再添加一条，核对新增提示中的标题和 ID。刷新后确认第 1 页首条记录的 ID 与新增记录一致，再验证翻页。

保存版本时按 [版本交付与审核](../references/cli/release.md) 执行。
