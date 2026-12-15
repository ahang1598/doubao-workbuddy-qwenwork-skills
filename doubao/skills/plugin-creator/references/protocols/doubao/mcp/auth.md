# MCP 鉴权配置

连接配置见 [MCP 配置](../package/mcp-json.md)。无需鉴权或使用标准 MCP OAuth 时，不需要额外鉴权文件；服务要求授权时由宿主进入 OAuth，不在包内重复声明授权地址或预注册客户端凭据。App 身份资料授权见 [豆包 MCP Apps 扩展](apps/runtime.md#app-身份资料权限)，与服务鉴权分别处理。

- **商店插件**：仅支持已实现动态客户端注册（DCR）的标准 MCP OAuth，不支持 `com.doubao/auth/<服务键>.json` 静态凭据。
- **企业自建插件**：支持标准 MCP OAuth，也支持通过 `com.doubao/auth/<服务键>.json` 声明静态凭据（API Key / Token）。

## 文件位置与最小示例

本文件是豆包的静态凭据声明扩展，由宿主管理凭据输入并按声明注入。标准 OAuth 的发现、授权与令牌流程沿用 [MCP Authorization](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)。

静态 API Key 或 Token 使用 `com.doubao/auth/<服务键>.json`。文件必须直接位于该目录，服务键来自 `mcp.json.mcpServers`，不得含 `/` 或 `\`。例如 `shopping` 对应 `com.doubao/auth/shopping.json`：

```json
{
  "credentials": [
    { "id": "apiKey", "label": "API Key", "secret": true }
  ],
  "injections": [
    { "target": "header", "name": "Authorization", "value": "Bearer ${apiKey}" }
  ]
}
```

包内只声明输入项和模板；真实凭据由用户输入、宿主管理，不写入文件。

## 字段定义

| 字段 | 类型 | 必填 | 约束与默认值 |
| --- | --- | --- | --- |
| `credentials` | object[] | 是 | 非空凭据列表 |
| `credentials[].id` | string | 是 | 同文件唯一；以字母开头，仅字母、数字、下划线 |
| `credentials[].label` | string | 是 | 非空，展示给用户的输入项名称 |
| `credentials[].description` | string | 否 | 获取或填写说明，最多 300 字符 |
| `credentials[].required` | boolean | 否 | 默认 `true` |
| `credentials[].secret` | boolean | 是 | 是否遮蔽输入并按敏感信息保存；密钥、Token 设为 `true` |
| `injections` | object[] | 是 | 非空注入规则列表 |
| `injections[].target` | string | 是 | 见 [注入位置枚举](#注入位置枚举) |
| `injections[].name` | string | 是 | 注入位置中的非空目标名称，含义见对应枚举项 |
| `injections[].value` | string | 是 | 至少引用一个同文件声明的 `${id}`，仅做一次原文替换 |

### 注入位置枚举

| `target` | 含义 | `name` |
| --- | --- | --- |
| `header` | 将凭据注入 HTTP 请求头 | 请求头名称，如 `Authorization` |

## 注入与失败语义

- Header 注入项名称按大小写不敏感判重，也不得与 `mcp.json.headers` 中的名称冲突。
- 可选凭据为空时，省略所有引用它的注入项；无凭据的固定请求头写入 `mcp.json`。
- Header 凭据只发送到配置的源站，跨源重定向不得携带。未知字段由宿主忽略，不据此增加自定义注入能力。
- 文件位置或服务关联错误会阻止提交；鉴权配置无效时，宿主停用对应 MCP 服务并说明原因，其他有效服务独立加载。

例如，上述 `apiKey` 的示例输入为 `example-token` 时，发送到 shopping 配置源站的请求头为 `Authorization: Bearer example-token`。替换结果不再次解释为模板或执行代码；此值仅演示替换，实际凭据不随插件分发。凭据填写完成只满足注入条件，服务仍可因令牌无效或权限不足拒绝请求。

## 修改与验证

静态凭据按 [注入位置枚举](#注入位置枚举) 配置；MCP OAuth 与 App 身份权限各自遵循对应契约。

配置变更的同步边界见 [开发调试](../../../cli/development.md#配置变更的同步边界)。App 模拟器和 Inspector 不会自动读取此文件并收集用户凭据；携带凭据时按[单独调试 MCP Server](../../../cli/development.md#单独调试-mcp-server)选择连接方式，完整授权和注入仍需在目标宿主验证。

## 按失败环节排查

先区分开发者的开放平台登录、MCP 服务鉴权和安装用户的业务权限。安装用户的身份以宿主或后端验证的请求上下文为准，不能从操作系统用户、环境变量或开发者登录态推断。

| 失败环节 | 核对内容 |
| --- | --- |
| 服务连接与初始化 | 实际 endpoint、传输、网络可达性及服务是否就绪；网页可打开不能证明 MCP 可用 |
| OAuth 发现或授权 | 原响应的状态、授权挑战与元数据、客户端实际提供的授权入口、所需 scope；使用原服务的真实授权流程。若报 `authorization server supports neither client metadata document nor dynamic registration`，说明目标授权服务不支持 DCR（例如 GitHub OAuth）：企业自建插件可改用 `com.doubao/auth/<服务键>.json` 静态凭据让用户填写个人访问令牌，商店插件无法直接接入不支持 DCR 的 OAuth 服务 |
| 静态凭据注入 | 服务键、声明文件、用户是否已填写、注入 Header 和源站；不在日志或回复中输出秘密 |
| 工具业务权限 | 当前业务身份、资源可见范围、scope 和工具返回的业务错误；OAuth 完成不代表所有业务操作获准 |

单个 401 或 403 不足以确定认证方案；先看原响应和服务契约，不盲目添加 Bearer/API Key、不改成免鉴权，也不重建服务碰运气。需要用户操作时交接真实入口及缺少的权限，保留当前工程和任务目标。

恢复后对同一 endpoint、同一工具和原参数回验，先做任务所需的最小读取；写操作仅在已授权范围内执行。不以登录页完成、平台登录成功或工具枚举成功代替业务请求成功。

## 常见坑

- **真实凭据绝不写入包内文件**：`com.doubao/auth/<服务键>.json` 只声明输入项与注入模板，`mcp.json` 只放非敏感固定头，绝不写入真实 API Key 或 Token，见[文件位置与最小示例](#文件位置与最小示例)。
- **单个 401/403 不盲改认证方案**：先核对原响应、挑战头和服务契约，不要盲目添加 Bearer、改成免鉴权或重建服务碰运气，见[按失败环节排查](#按失败环节排查)。
- **区分三类独立身份**：开放平台登录（`dbx auth`）、MCP 连接授权、安装用户业务权限彼此独立；工具可枚举不等于业务调用获准，见[按失败环节排查](#按失败环节排查)。
- **Header 名称大小写不敏感判重**：`auth/<服务键>.json` 注入的请求头不得与 `mcp.json.headers` 重复，否则会触发配置冲突，见[注入与失败语义](#注入与失败语义)。
