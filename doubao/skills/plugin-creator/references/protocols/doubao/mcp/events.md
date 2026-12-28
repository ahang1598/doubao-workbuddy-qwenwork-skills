# MCP 事件

为远程 MCP 服务接入事件发现、订阅与 Webhook 投递。

## 协议基准

接入使用下文的豆包约定与[请求和响应](#请求和响应)。通用部分参考 SEP-3415 固定快照 `f77a5fe`，需要报文细节时按下表读取对应章节。

| 待核对内容 | 协议章节 |
| --- | --- |
| 事件列表与业务 Schema | [Listing Available Events](../../specs/mcp-events.md#listing-available-events) |
| 订阅请求、续期及订阅身份 | [Subscribing](../../specs/mcp-events.md#subscribing-eventssubscribe)、[Subscription TTL](../../specs/mcp-events.md#subscription-ttl)、[Subscription identity](../../specs/mcp-events.md#subscription-identity) |
| 投递正文与请求头 | [Webhook event delivery](../../specs/mcp-events.md#webhook-event-delivery) |
| challenge、签名、密钥与回调安全 | [Webhook security](../../specs/mcp-events.md#webhook-security) |
| 取消订阅 | [Unsubscribing](../../specs/mcp-events.md#unsubscribing-eventsunsubscribe) |
| 错误语义 | [Error Handling](../../specs/mcp-events.md#error-handling)，错误编号以本页[差异表](#错误码差异)为准 |

- JSON-RPC、公共元数据和版本字段见 [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/index)，HTTP 请求头见 [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。
- Webhook 签名算法与编码见 [Signature scheme](../../specs/standard-webhooks.md#signature-scheme)，验签见 [Verifying signatures](../../specs/standard-webhooks.md#verifying-signatures)，采用 Events 的 `whsec_`、`v1,` HMAC-SHA256 约定。

上游提交与许可证见[快照来源](../../specs/SOURCES.md)。本页定义豆包的能力声明、订阅语义与报文差异；签名算法和未修改的通用字段直接引用上游。目标宿主的可用性与返回结构另按[兼容边界](#兼容边界)核对。

## 豆包支持范围与差异

- 服务为远程 `streamable-http`，使用 MCP 2026-07-28；旧 `initialize` 服务需先适配，不适用于本地子进程、Skill 或 CLI。
- 实现 `events/list`、`events/subscribe`、`events/unsubscribe`，通过 Webhook 投递。
- 能力声明、订阅身份、回调与取消报文见[请求和响应](#请求和响应)；公共响应及提案可选能力的边界见[兼容边界](#兼容边界)。

### 错误码差异

下表是服务端返回的错误编号。豆包代理透传远端服务的 JSON-RPC 错误，调用第三方服务时也可能收到提案编号。

| 错误 | 豆包服务端约定 | 所引提案 |
| --- | --- | --- |
| `InvalidParams` | `-32602` | `-32602` |
| `NotFound` | `-32011` | `-32023` |
| `Forbidden` | `-32012` | `-32024` |
| `ResourceExhausted` | `-32013` | `-32025` |
| `Unsupported` | `-32014` | `-32026` |
| `CallbackEndpointError` | `-32015` | `-32027` |

豆包服务端对未知事件返回 `NotFound`（`data.kind: "event"`）。回调失败的 `data.reason` 使用 `challenge_failed`、`timeout`、`connection_refused`、`tls_error`、`http_4xx`、`http_5xx`。

## 接入步骤

1. **连接与授权**：事件由服务运行时声明，`plugin.json`、`mcp.json`、`com.doubao/` 无需增加事件文件。连接见 [MCP 配置](../package/mcp-json.md)，事件请求沿用同一服务的用户授权；平台登录不代表用户已有业务资源权限。
2. **业务定义**：`inputSchema` 写明过滤参数的来源和查询工具，`payloadSchema` 写明资源 ID 对应的详情读取工具。服务端按 Schema 过滤，只推送必要 ID 和少量判断字段；详情通过工具按用户权限读取。业务字段和数量限制由该事件定义，事件内容不承载任务指令。
3. **订阅与生命周期**：按[创建与续期](#创建与续期)、[回调验证与投递](#回调验证与投递)和[取消订阅](#取消订阅)实现。

## 请求和响应

以下以“主播小王开播时提醒我”为例。用户已确认任务，客户端通过查询工具取得 `anchor_id: "a_12345"`；服务端负责按此参数过滤事件。URL、密钥、ID 和时间均为示意，业务字段和过滤限制仅属于此事件。报文按豆包约定展示，公共 `resultType` 的兼容边界见文末。

### 能力与事件发现

`server/discover.result.capabilities` 包含 `events: {}`，与已有工具能力并列。这个位置不同于固定提案中的 `extensions["io.modelcontextprotocol/events"]`；完整公共发现响应沿用选定的 MCP 版本：

```json
{"tools": {}, "events": {}}
```

首次读取事件列表使用空参数。分页时将返回的 `nextCursor` 放入下一次列表请求的 `params.cursor`。

```json
{"jsonrpc": "2.0", "id": 1, "method": "events/list", "params": {}}
```

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "events": [{
      "name": "live.room.started",
      "description": "订阅的主播开播时触发，每场直播触发一次。",
      "delivery": ["webhook"],
      "inputSchema": {
        "type": "object",
        "properties": {
          "anchor_id": {
            "type": "array", "items": { "type": "string" }, "maxItems": 20,
            "description": "通过 search_following 查询的主播 ID 列表"
          }
        },
        "required": ["anchor_id"],
        "additionalProperties": false
      },
      "payloadSchema": {
        "type": "object",
        "properties": {
          "anchor_id": { "type": "string" },
          "room_id": { "type": "string", "description": "通过 get_live_room 读取详情的直播间 ID" }
        },
        "required": ["anchor_id", "room_id"]
      }
    }]
  }
}
```

服务端只返回当前用户有权订阅的事件；`inputSchema` 定义订阅过滤参数，`payloadSchema` 定义事件数据，不把任务指令写进事件数据。

### 创建与续期

| 请求字段 | 豆包契约 |
| --- | --- |
| `name` | 发现结果中的事件名 |
| `arguments` | 符合该事件 inputSchema 的过滤参数；参数指向的资源须通过当前用户权限校验 |
| `delivery.mode` | `webhook`，目标事件的 `delivery` 须声明此模式 |
| `delivery.url` | 客户端为本任务提供的公网 HTTPS 回调地址 |
| `delivery.secret` | `whsec_` 加 Base64，解码后 24～64 字节；签名密钥，不参与订阅身份 |
| `cursor` | 豆包约定为 `null`，从当前开始。服务端收到省略的事件游标也按 `null` 处理 |
| `ttlMs` | 可省略的期望有效期，单位毫秒；豆包不请求 null 的永久订阅 |

订阅请求示例：

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "events/subscribe",
  "params": {
    "name": "live.room.started",
    "arguments": { "anchor_id": ["a_12345"] },
    "delivery": {
      "mode": "webhook",
      "url": "https://callback.example.com/mcp-events/task-1",
      "secret": "whsec_<客户端生成的随机密钥的 Base64>"
    },
    "cursor": null,
    "ttlMs": 3600000
  }
}
```

服务端校验用户权限、参数和回调，完成签名 challenge 验证并持久保存订阅后返回；服务重启不得丢失有效期内的订阅：

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "id": "sub_demo",
    "refreshBefore": "2026-11-12T11:00:00Z",
    "cursor": null,
    "truncated": false
  }
}
```

订阅结果的 `cursor` 固定为 null，`truncated` 固定为 false。外层 `id` 匹配这次 RPC；`result.id` 是订阅编号，后续通过 `X-MCP-Subscription-Id` 携带。`refreshBefore` 是实际授予的 ISO 8601 到期时间，不能仅用请求的 ttlMs 推算。

同一用户、回调 URL、事件名和规范化 arguments 确定同一订阅。重复 subscribe 返回相同订阅 ID，更新有效期及密钥；参数对象的键顺序不改变身份。密钥和 ttlMs 不参与身份，同一用户的不同任务用不同回调 URL 区分。未提供 ttlMs 时使用服务端默认期限；授予期限不应超过请求值，但请求值小于服务端最低期限时可提高到最低期限。

### 回调验证与投递

回调仅接受公网 HTTPS；每次连接重新校验解析后的 IP，直连已校验 IP 并保留原主机名用于 TLS，不跟随重定向。每条正文不得超过 256 KiB。

订阅成功前，服务端向回调 URL 发送签名的验证正文：

```json
{"type": "verification", "challenge": "example-one-time-nonce"}
```

接收端按 [Webhook security](../../specs/mcp-events.md#webhook-security) 验签后，返回 2xx 与以下正文。服务端以常量时间比较 challenge，回显不匹配时返回 `CallbackEndpointError`（`data.reason: "challenge_failed"`），不启用投递。

```json
{"challenge": "example-one-time-nonce"}
```

同一用户、同一回调地址可短暂缓存验证成功的结果；URL 白名单不能代替 challenge 验证。

验证和业务回调都携带签名头及 `X-MCP-Subscription-Id`。验证消息的 `webhook-id` 为 `msg_verification_<随机串>`，业务消息使用 `eventId`。

```text
Content-Type: application/json
webhook-id: evt_live_room_98765
webhook-timestamp: <本次签名的 Unix 秒数>
webhook-signature: v1,<按原始正文计算的 Base64 签名>
X-MCP-Subscription-Id: sub_demo
```

```json
{
  "eventId": "evt_live_room_98765",
  "name": "live.room.started",
  "timestamp": "2026-11-12T10:20:00Z",
  "data": { "anchor_id": "a_12345", "room_id": "room_98765" },
  "cursor": null
}
```

复用 Standard Webhooks 签名库，签名和发送使用同一份原始正文字节，接收端验签并校验 5 分钟时间容差。固定提案将消息 ID 与事件 ID 分离；豆包使用 eventId 作为业务 webhook-id，因此须按订阅隔离去重，避免同一事件命中多个任务时被误丢弃。

验签、去重并确认接收后返回 2xx，再异步处理任务，必要时调用 get_live_room 读取详情。2xx 不表示任务完成。重试保留事件 ID 和发生时间，更新签名时间；网络错误、超时和 5xx 有限退避重试，建议 3～5 次且总时长不超过 15 分钟，429 遵循 Retry-After，3xx 和其他 4xx 不重试当前事件，410 不取消整个订阅。

### 取消订阅

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "events/unsubscribe",
  "params": {
    "name": "live.room.started",
    "arguments": { "anchor_id": ["a_12345"] },
    "delivery": {
      "mode": "webhook",
      "url": "https://callback.example.com/mcp-events/task-1"
    }
  }
}
```

用户删除或暂停任务时取消，恢复任务时重新订阅；无法取消时停止续期。订阅取消、过期或用户失权后停止投递，每次重试前也重新检查。

取消按原订阅身份匹配，用户由请求令牌确定，无需提供签名密钥或订阅编号。豆包约定服务端在取消成功或订阅已不存在时均返回空结果。按标准实现的第三方服务可对不存在的订阅返回 `NotFound`（`-32023`）。

```json
{"jsonrpc": "2.0", "id": 4, "result": {}}
```

## 兼容边界

本接入不提供历史回放及 `gap` / `terminated` 控制消息。

[HTTP 路由规则](../../specs/mcp-events.md#streamable-http-routing-headers)要求三个方法均发送 `Mcp-Method`，订阅和取消还要按 `params.name` 发送 `Mcp-Name`。[Events Beta](https://github.com/modelcontextprotocol/ext-events/blob/17c0c64a5edb89dc5081d00ed50c4f836bbb67ff/specification/beta/events/events.mdx#custom-headers-from-subscription-arguments) 还要求对带 `x-mcp-header` 注解且已传值的参数发送 `Mcp-Param-*`。豆包代理当前仅自动设置方法头，服务严格校验路由头时可能返回 HTTP 400（`HeaderMismatch`）。

豆包现有 Events 报文示例未声明提案要求的 `resultType`，本页保留该差异，不据此判定字段应永久省略。接入时需确认目标宿主采用的公共响应格式，不能宣称与固定提案完全兼容；提案中的 `deliveryStatus`、Server Card 签名公钥及出网地址声明也不表示豆包已支持。

事件 Schema 可增加可选字段；删除、改名、改变字段类型或收紧过滤参数时使用新事件名，并为旧订阅保留迁移时间。能力发现成功不代表订阅、回调验证或业务投递已成功。

## 主动触达能力边界

安装插件包不会自动为安装用户建立后台调度或定时提醒。开发前先确定用户要求的触发条件和时效，核实目标宿主、安装用户身份与授权、订阅存储的读写权限、投递和取消方式。开发助手账号里的定时任务、订阅或长期后台进程不能作为可分发插件的提醒能力。

- **事件触发**。核对事件发现、订阅和回调。触发一次符合条件的变化，核对目标用户收到的通知和延迟。
- **定时检查**。核对任务已在目标账号生效、执行周期和投递结果。轮询有延迟，用它替代即时通知前须先征得用户同意。

未核实完整链路时，明确尚未满足的主动触达需求，可提供用户主动调用的“检查 / 查询”工具。用户坚持主动触达时说明缺少的宿主或服务能力，不用开发助手账号的订阅代替。

## 联调与验收

当前 `dbx inspect` 没有事件订阅和回调验收入口。分别验证能力与事件发现、challenge 回显、一次业务投递、续期保持同一订阅 ID、取消后停止投递，并清理测试订阅。普通工具调用成功不能证明事件链路成功；接入检查本身不授权创建长期任务。
