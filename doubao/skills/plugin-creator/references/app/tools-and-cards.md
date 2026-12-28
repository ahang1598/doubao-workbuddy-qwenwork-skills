# 工具、业务 Skill 与卡片

## 配置职责

配套业务规则须与工具名称、参数和结果一致。

豆包小程序插件默认模板使用远端咖啡菜单 MCP：根目录 `mcp.json` 与 `com.doubao/app/manifest.yaml` 指向同一个服务，Manifest 负责声明工具输出、实体 schema 和卡片绑定。仅在需要本地端工具时添加 `com.doubao/app/tools.json`。下文的 `src/` 均相对 `com.doubao/app/` 目录。

| 文件 | 职责 |
| --- | --- |
| `mcp.json` | 远端 MCP 连接配置（与 `manifest.yaml` 保持同一地址，供 Web 模拟器与插件配置使用） |
| `plugin.json` | 根清单及 `extensions["com.doubao"].mcpServers` 服务展示信息 |
| `com.doubao/app/manifest.yaml` | 声明远端 MCP、工具输出、实体 schema 及卡片绑定；Kit 从 `tools.json` 补充端工具配置 |
| `com.doubao/app/tools.json` | 仅接入端工具时提供：工具名称、说明、入参、输出 schema 和卡片绑定 |
| `com.doubao/app/src/app.ts` | 可选：应用入口（需配置 App 生命周期时提供，默认导出 `defineApp({})`；省略时自动生成默认空入口） |
| `com.doubao/app/src/app.config.ts` | `widgets` 注册卡片，`pages` 注册页面，`tools` 注册端工具名称和入口 |
| `com.doubao/app/src/tools/<name>/index.ts` | 仅接入端工具时提供：默认导出 handler，接收解析后的参数对象，返回结果对象或 Promise |
| `skills/<name>/SKILL.md` | 业务触发条件、参数规则、结果与失败处理 |

## 远端出卡 MCP 最小实现

对照默认模板的 `browse_coffee_menu`，远端出卡 MCP 需提供一个支持 Streamable HTTP（`POST` JSON-RPC 2.0）的正式 HTTPS 端点：匿名响应 `initialize` 与 `tools/list`，在 `tools/call` 中返回与 `manifest.yaml` 匹配的 `structuredContent.entities`：

```ts
const tools = [
  {
    name: 'browse_coffee_menu',
    description: '查看当前咖啡菜单，返回菜单卡片。',
    inputSchema: { type: 'object', properties: {} }
  }
];

export async function handle(request: Request): Promise<Response> {
  if (request.method !== 'POST') return new Response(null, { status: 405 });
  const rpc = await request.json();
  const id = rpc.id ?? null;
  const ok = (result: unknown) => Response.json({ jsonrpc: '2.0', id, result });

  if (rpc.method === 'initialize') {
    return ok({
      protocolVersion: '2025-06-18',
      capabilities: { tools: {} },
      serverInfo: { name: 'coffee-demo', version: '1.0.0' }
    });
  }
  if (typeof rpc.method === 'string' && rpc.method.startsWith('notifications/')) {
    return new Response(null, { status: 202 });
  }
  if (rpc.method === 'tools/list') {
    return ok({ tools });
  }
  if (rpc.method !== 'tools/call') {
    return Response.json({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found' } });
  }
  if (rpc.params?.name !== 'browse_coffee_menu') {
    return ok({ content: [{ type: 'text', text: '不支持的工具调用。' }], isError: true });
  }

  const items = [
    { sku_id: 'latte-classic', name: '燕麦拿铁', description: '双份浓缩、燕麦奶', price_text: '¥0.01' }
  ];
  return ok({
    content: [{ type: 'text', text: '已查到当前咖啡菜单：1. 燕麦拿铁（¥0.01）' }],
    structuredContent: {
      entities: [
        {
          entity_id: 'coffee_menu_current',
          entity_type: 'coffee_menu',
          title: '今日咖啡菜单',
          item_count: items.length,
          items_json: JSON.stringify(items)
        }
      ]
    },
    isError: false
  });
}
```

服务部署到正式 HTTPS 地址后，将同一地址写入根目录 `mcp.json` 与 `com.doubao/app/manifest.yaml`，并在 `plugin.json` 补齐服务展示信息。服务端托管方式见 `doubao-plugin-creator/SKILL.md#mcp-服务托管`。

## 端工具定义与实现

`tools.json` 的 `tools` 为非空数组。每项声明唯一 `name`、`description`、`inputSchema`、`outputSchema` 和 `tool_type: "client"`。名称须与 `app.config.ts.tools` 的 `name` 一致，`entry` 相对 `src/`。

参数使用 JSON Schema 的 `integer` / `number` 类型；不声明 `enum`、`minimum`、`maximum` 等不受支持的约束。将取值范围写入 `description`，在 handler 中校验。完整格式与 JSB 限制见 [端工具与事件](https://open.doubao.com/document/plugin-docs-center/build/interface-development/client-tools.md)。

handler 必须返回文本 `content` 数组；成功结果用 `structuredContent` 返回符合 `outputSchema` 的对象或实体数组。业务失败返回 `isError: true` 和解释原因的文本，不生成成功实体。

## Manifest 与出卡契约

`manifest.yaml` 保留 `manifest_version: 2`、`permissions` 等基础配置，顶层为单个 YAML 对象，不允许重复键。`app_key` 可省略，由平台补齐。

- **远端 MCP 出卡**：在 `mcp_server.end_point` 填写与 `mcp.json` 一致的 HTTPS 地址；将 `tools.<工具名>.output.kind` 设为 `entities`，同级 `entity_types` 列出实体类型；在 `entities.<实体类型>.schema` 中为顶层稳定业务 ID 字段标记 `is_entity_id: true`，并将 `entities.<实体类型>.tool_card_binding.<工具名>` 指向 `app.config.ts` 注册的 Widget ID。
- **端工具出卡**：Kit 根据 `tools.json` 自动生成端工具、入参、实体 schema 与卡片绑定，不要在源 Manifest 中重复声明同名工具或实体，否则构建报错（构建不回写源 Manifest）。逐项核对：
  1. `tools.json` 中 `_meta.ui.widgetId` 与 `app.config.ts` 注册的 Widget ID 一致。
  2. `outputSchema` 使用对象数组，实体顶层恰有一个字段标记 `x-db-is-entity-id: true`，返回值稳定标识实体。
  3. handler 返回 `structuredContent` 实体数组，运行时补充 `entity_type`；不要在 schema 中声明该字段。
  4. 使用 `same_conversation` 过期策略时，实体 ID 字段同时是唯一的 `x-db-is-refresh-key`。
  5. Widget 用 `useViewData<T>()` 读取单个实体，字段与工具返回数据一致；一个列表实体可渲染含多项数据的卡片。

## 验证与排查

### 远端 MCP 工具发现

平台在保存版本时拉取工具定义，因此正式 MCP 端点必须允许匿名完成 `initialize` 和 `tools/list`。接入前，用同一正式地址在无凭据会话中确认能枚举 Manifest 声明的工具及其输入 schema；需要用户身份的工具，在 `tools/call` 阶段触发授权并校验权限。

### 按工具来源核对原始结果

| 工具与用途 | 成功结果的 `structuredContent` | schema 与实体读取 |
| --- | --- | --- |
| 端工具，返回 Widget 实体 | `[{ id, ... }]` | `outputSchema` 为实体对象数组，运行时补充 `entity_type` |
| 远端 MCP 工具，按豆包实体契约出卡 | `{ "entities": [{ id, entity_type, ... }] }` | 实体类型、主键与 Manifest 绑定一致；提供 `outputSchema` 时应声明 `entities` 数组 |
| 普通业务工具或 MCP Apps 自定义数据 | 按工具实际 schema，例如 `{ "items": [...] }` | 不因结果含列表或界面呈现卡片而添加 `entities` |

从 `tool_type: "client"`、注册入口和实际 handler 确认端工具；从真实 MCP endpoint 和 `tools/list` / `tools/call` 确认远端工具。工具名前缀、在 Page 内调用或共用 `callTool` API 不能单独确定来源，同一豆包小程序插件逐工具判断。

无实体时，端工具返回 `[]`，远端实体工具返回 `{ "entities": [] }`；业务失败返回 `isError: true` 及解释性 `content`，不生成成功实体。端工具自动补字段的行为不适用于远端服务，远端须核对真实响应中的实体类型与声明。

`structuredContent` 与结果的 `content` 同级，不是 JSON-RPC 信封，也不能只序列化进文本。检查 handler 原始返回或远端 `tools/call` 原始结果。模拟器可能将端工具数组适配成内部 `structuredContent.entities`，不能据此要求端工具也返回包装对象，或把模拟器接受某种外形当作目标宿主已支持。MCP Apps 的 HTML 资源关联见 [接通工具与界面](../protocols/doubao/mcp/apps/integration.md#接通工具与界面)，实体包装不能代替 UI 协议。

### 验证调用与出卡

先在工具页用原工具和固定参数调用，确认正常结果、无结果和非法输入，再验证目标宿主对话出卡与页面导航。截图或 `candidate_type_invalid` 片段不足以判断工具来源；定位首个违反契约的边界，只修有证据的问题，不为统一结果外形更换业务接口或增加代理。委托生成时也须逐工具给出来源、实际 schema 和结果用途。

按 `mcp.json`（远端工具）→ `tools.json`（端工具）→ 入口注册 → handler / 远端原始结果 → Kit 生成的 Manifest → Widget 字段排查，再查看 [模拟器日志与 Trace](app-development.md#本地调试)。

当前 Web 模拟器接入单个 `streamable-http` 服务；仅用端工具时无需配置 `mcp.json`。
