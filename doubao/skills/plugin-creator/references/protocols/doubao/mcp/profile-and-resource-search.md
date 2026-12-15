# Profile 与资源搜索

Profile 与资源搜索是标准 MCP 工具上的元数据约定。两者由 Host 在当前账号、已安装且启用的插件、版本和 Connector 路由下执行，无需新增 App Bridge RPC。发现声明不授予跨账号或跨插件权限。

## Profile 发现与调用

Host 从 `tools/list` 查找唯一的 `Tool._meta["openai/profile"] === true` 标记，以 `arguments: {}` 调用该工具。缺少标记表示不支持；多标记、重复工具名或失效路由必须拒绝。没有 `doubao/profile` 别名，也不按工具名猜测 Profile 能力。

服务端工具定义示例：

```json
{
  "name": "get_profile",
  "description": "读取当前已授权账号的基本资料。",
  "inputSchema": { "type": "object", "properties": {}, "additionalProperties": false },
  "_meta": { "openai/profile": true }
}
```

Host 使用标准 `tools/call`，示例响应为：

```json
{
  "jsonrpc": "2.0",
  "id": 30,
  "result": {
    "content": [{ "type": "text", "text": "当前账号：示例用户" }],
    "structuredContent": { "id": "account-example", "name": "示例用户" }
  }
}
```

| structuredContent 字段 | 类型 | 语义 |
| --- | --- | --- |
| `id` | string | 服务内稳定的不透明身份标识，Host 投影为 accountId |
| `name` | string，可选 | 非空时保留用于展示 |
| `email` | string，可选 | 非空时保留用于展示 |

服务必须依据已验证的请求凭据确定账号，不从 App 自带参数选择账号。上游允许的 nickname 当前不参与豆包投影；Profile 成功不代表已实现多账号选择或额外授权。

## 资源搜索发现

以下两种位置用于声明搜索工具：

| 位置 | 声明形状 |
| --- | --- |
| `Server.capabilities.extensions["doubao/mentions"]` 或 `openai/mentions` | `{searchTool: "真实工具名"}` |
| 唯一工具的 `Tool._meta["doubao/extensions"]` 或 `openai/extensions` | 包含 `"mentions/search"` 对象标记 |

豆包命名空间优先；声明无效时必须报错，不能静默回退。没有声明时返回空候选，不猜工具名。

例如，以下片段位于服务的 `capabilities` 对象中：

```json
{
  "extensions": {
    "doubao/mentions": { "searchTool": "search_documents" }
  }
}
```

## 搜索请求与结果

被声明的工具必须满足 `annotations.readOnlyHint === true`，且 `_meta.ui.visibility` 缺省或包含 `app`。Host 通过 `tools/call` 传入 `{query: string}`，结果为标准 CallToolResult。

```json
{
  "jsonrpc": "2.0",
  "id": 31,
  "method": "tools/call",
  "params": { "name": "search_documents", "arguments": { "query": "项目计划" } }
}
```

```json
{
  "jsonrpc": "2.0",
  "id": 31,
  "result": {
    "content": [{ "type": "text", "text": "找到一份项目计划。" }],
    "structuredContent": {
      "items": [{
        "type": "resource_link",
        "uri": "resource://documents/plan-1",
        "name": "项目计划",
        "mimeType": "text/plain"
      }]
    }
  }
}
```

`structuredContent.items` 最多 1000 项，每项为 MCP ResourceLink，uri/name 非空，按 URI 去重。兼容旧 `{type: "resource", resourceUri, title, subtitle?, icons?}` 资源描述并转换；新实现直接返回 ResourceLink。

需要从输入框引用业务资料时，可在 `search_documents` 的工具定义中声明 `annotations.readOnlyHint: true`、`_meta.ui.visibility: ["app"]` 和 `_meta["openai/extensions"]["mentions/search"]: {}`。若要让使用者继续读取正文，服务端用候选的同一 URI 注册可读资源。以上例为例，选中后向该服务发出 `resources/read`，参数为 `{"uri":"resource://documents/plan-1"}`，检查 `contents[]` 中的 URI、MIME 类型和正文。成功但无匹配时返回 `structuredContent.items: []`；缺少 URI 的候选和 `isError: true` 分别按格式错误与工具失败处理。

工作台作者查找可预装的插件或 Skill 时，见 [预装资源声明](../workbench/configuration.md#预装资源声明)。输入框的候选展示、选中和插入效果在目标宿主验证。

## 失败与失效

工具 `isError`、非法候选和失效绑定必须保留为错误，不能伪造空成功结果。账号读取和搜索结果都以实际 `structuredContent` 为准；工具枚举成功不能代替业务调用成功。账号、插件启用状态或版本改变后，旧路由不能继续获得数据。
