# MCP 鉴权配置

**个人插件不会注入随包声明的静态凭据**。服务必须使用 API Key 或静态令牌时，先确认是否改用商店或企业自建插件。不要把真实凭据写入 `mcp.json`。

个人工作台和 `dbx preview --workbench` 测试版不接受随包静态凭据，可[预装已配置鉴权的插件](../workbench/configuration.md#预装资源声明)。

连接配置见 [MCP 配置](../package/mcp-json.md)。匿名访问和标准 MCP OAuth 均无需鉴权文件。OAuth 由宿主发起，包内不声明授权地址或客户端凭据。App 身份资料授权见 [豆包 MCP Apps 扩展](apps/runtime.md#app-身份资料权限)。

## MCP 静态令牌支持对照表

以下适用于 `streamable-http` 和 `sse` 远程 MCP 服务。

| 能力 | 个人插件 | 商店插件 | 企业自建插件 |
| --- | --- | --- | --- |
| `mcp.json` 固定非敏感请求头 | 支持 | 支持 | 支持 |
| 用户填写静态凭据，按模板注入 Bearer 或 X-API-Key | 不支持 | 支持 | 支持 |
| 平台预置凭据 | 不支持 | 需平台开通并预置 | 需平台开通并预置 |

## 对话内主动授权与工具级增量授权

- **对话内主动授权**：使用 `Doubao Dev CLI` 或「创建插件」开发的标准协议插件与工作台内插件默认支持对话内主动授权。MCP 服务未完成授权时不会向模型暴露工具列表，模型依据插件的 `description` / `displayDescription` 判断是否触发主动授权卡引导用户完成连接后再继续任务；因此须在 [`plugin.json`](../package/plugin-json.md#根字段) 中写清插件能力范围与触发场景。
- **未授权打开页面与工具级增量授权**：适用于 Fullscreen App、Inline App、工作台 Home 及 Sidebar（Global Fullscreen App）页面。当用户插件**已安装且已启用但未完成授权**时，宿主支持直接渲染页面中不依赖授权的内容，缺失权限的模块由开发者展示连接引导；用户触发需授权的操作调用工具时，由 MCP 服务端按所需 Scope 返回未授权/缺权限要求，宿主弹出增量授权弹窗，授权成功后自动重新加载原页面并重新取数（用户取消、授权失败或过期仅影响相关模块，普通加载错误不触发授权弹窗）。
- **Sidebar 入口披露模式**：支持两种模式——① **免授权披露**（无须授权、部分工具需授权或全部工具需授权均可按需在侧栏展示入口，打开后再按工具级授权按需连接）；② **授权后披露**（完成授权后由服务端按用户身份动态返回可见的侧栏入口）。

## 文件位置与最小示例

本文件是豆包的静态凭据声明扩展，由宿主管理凭据输入并按声明注入。标准 OAuth 的发现、授权与令牌流程沿用 [MCP Authorization](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization)。

静态 API Key 或 Token 使用 `com.doubao/auth/<服务键>.json`。文件必须直接位于该目录，服务键来自 `mcp.json.mcpServers`，不得含 `/` 或 `\`。例如 `shopping` 对应 `com.doubao/auth/shopping.json`：

```json
{
  "credentials": [
    { "id": "apiKey", "label": "API Key", "secret": true, "source": 2 }
  ],
  "injections": [
    { "target": "header", "name": "Authorization", "value": "Bearer ${apiKey}" }
  ]
}
```

用户在宿主填写自己的 API Key。包内只声明输入项和注入模板。

## 字段定义

| 字段 | 类型 | 必填 | 约束与默认值 |
| --- | --- | --- | --- |
| `credentials` | object[] | 是 | 非空凭据列表 |
| `credentials[].id` | string | 是 | 同文件唯一；以字母开头，仅字母、数字、下划线 |
| `credentials[].source` | integer | 否 | `2`（默认）由用户填写，`1` 需平台开通并预置密钥，包内不填写 `platform_value` |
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
| OAuth 发现或授权 | 核对原响应、授权挑战、元数据、授权入口和 scope。服务不支持动态客户端注册（DCR）或客户端元数据文档时，先确认服务和[发布域](#mcp-静态令牌支持对照表)都支持静态令牌再切换 |
| `UNSUPPORTED_PLATFORM_CREDENTIAL` | 当前环境未开通平台凭据。联系管理员，或在服务允许用户自备令牌时改用 `source: 2` |
| 静态凭据注入 | 核对[发布域](#mcp-静态令牌支持对照表)、服务键、声明文件、凭据来源与配置状态、注入 Header 和源站。在目标宿主验证业务调用，不输出秘密 |
| 工具业务权限 | 用安装用户身份分别核对目标资源的读写权限和 scope。能查询但保存失败时，先看实际写入位置及业务错误，勿直接更换发布域或重建工程 |

单个 401 或 403 不足以确定认证方案；先看原响应和服务契约，不盲目添加 Bearer/API Key、不改成免鉴权，也不重建服务碰运气。需要用户操作时交接真实入口及缺少的权限，保留当前工程和任务目标。

恢复后对同一 endpoint、同一工具和原参数回验，先做任务所需的最小读取；写操作仅在已授权范围内执行。不以登录页完成、平台登录成功或工具枚举成功代替业务请求成功。

## 常见坑

- **真实凭据绝不写入包内文件**：`com.doubao/auth/<服务键>.json` 只声明输入项与注入模板，`mcp.json` 只放非敏感固定头，绝不写入真实 API Key 或 Token，见[文件位置与最小示例](#文件位置与最小示例)。
- **单个 401/403 不盲改认证方案**：先核对原响应、挑战头和服务契约，不要盲目添加 Bearer、改成免鉴权或重建服务碰运气，见[按失败环节排查](#按失败环节排查)。
- **区分三类独立身份**：开放平台登录（`dbx auth`）、MCP 连接授权、安装用户业务权限彼此独立；工具可枚举不等于业务调用获准，见[按失败环节排查](#按失败环节排查)。
- **Header 名称大小写不敏感判重**：`auth/<服务键>.json` 注入的请求头不得与 `mcp.json.headers` 重复，否则会触发配置冲突，见[注入与失败语义](#注入与失败语义)。
