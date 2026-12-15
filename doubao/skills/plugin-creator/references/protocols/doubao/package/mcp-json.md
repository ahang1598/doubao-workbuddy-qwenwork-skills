# MCP 连接配置

声明远程 MCP 服务的连接；工具定义由服务提供，服务展示信息在 [根清单](plugin-json.md#展示字段) 中维护。

## 协议范围

豆包支持 `streamable-http` 和 `sse` 两种远程传输接入 MCP 服务（字段约束见[字段定义](#字段定义)）。工具的输入、输出和权限由服务端定义。

## 文件位置与最小示例

固定为插件根目录的 `mcp.json`。仅在取得实际部署的 MCP 端点后写入对应服务的 `url`。如果端点尚未就绪，先保留已完成的开发内容，并交代待接入事项。下方 `https://example.com/mcp` 用于展示字段位置：

```json
{
  "mcpServers": {
    "shopping": {
      "type": "streamable-http",
      "url": "https://example.com/mcp"
    }
  }
}
```

## 字段定义

| 字段 | 类型 | 必填 | 约束与取值来源 |
| --- | --- | --- | --- |
| `mcpServers` | object | 是 | 以非空服务键索引的连接集合 |
| `mcpServers.<服务键>.type` | string | 是 | 豆包发布协议支持 `streamable-http` 或 `sse`，无默认值 |
| `mcpServers.<服务键>.url` | string | 是 | 服务提供者给出的 HTTPS 绝对地址 |
| `mcpServers.<服务键>.headers` | 字符串映射 | 否 | 固定、非敏感请求头，缺省不添加 |

## 文件级与关联约束

- URL 不得指向 `localhost`、回环 IP（含 `127.0.0.1`、`::1`）或任何内网穿透/临时公网隧道域名（如 `ngrok`、`cloudflared`、`frp`、`localtunnel` 等生成地址），不得含用户名、密码或片段。
- Header 名称按大小写不敏感判重。真实 Token、API Key 不写入 URL 或 headers；不依赖 `${ENV}` 展开，凭据声明见 [MCP 鉴权](../mcp/auth.md)。
- [根清单的展示配置](plugin-json.md#展示字段)和静态鉴权文件沿用这里的服务键。
- 工具来自 `tools/list`，不复制到 `mcp.json`。
- 豆包发布协议仅支持远程服务，不能由通用 Agent Plugins 协议中的 `stdio` 能力推断豆包支持本地子进程。

## 修改与验证

连接诊断见 [开发调试](../../../cli/development.md#单独调试-mcp-server)。App Web 模拟器只适配单个 `streamable-http` 服务，并使用 URL 和固定 headers；SSE、多服务及完整授权链路需在目标宿主验证。

服务端 UI、事件与 Profile / 资源搜索分别见 [MCP Apps](../mcp/apps/integration.md)、[MCP Events](../mcp/events.md) 与 [Profile 与资源搜索](../mcp/profile-and-resource-search.md)。
