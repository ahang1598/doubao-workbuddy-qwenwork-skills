# 协议快照来源

本目录保存上游协议快照与许可证，按接入指引选择需要的章节。原文中的背景资料与外部链接仅供补充查阅。

## 上游标准快照

快照日期为 2026-11-13。更新时核对协议变化以及下方记录的本地修正。随包副本可加页首说明、解析相对链接或包含下方记录的修正。

| 本地文件 | 上游原文 | 固定提交 | 许可证 |
| --- | --- | --- | --- |
| [mcp-events.md](mcp-events.md) | [modelcontextprotocol/modelcontextprotocol: seps/3415-events-extension.md](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/f77a5fe31b91c052dbfc2a37add98b9e84662b34/seps/3415-events-extension.md) | `f77a5fe31b91c052dbfc2a37add98b9e84662b34` | [上游 Apache-2.0 / MIT 过渡声明](mcp-events.LICENSE) |
| [standard-webhooks.md](standard-webhooks.md) | [standard-webhooks/standard-webhooks: spec/standard-webhooks.md](https://github.com/standard-webhooks/standard-webhooks/blob/f72db81617ce7c285e99d7734ff2480303328377/spec/standard-webhooks.md) | `f72db81617ce7c285e99d7734ff2480303328377` | [Apache-2.0](standard-webhooks.LICENSE) |
| [mcp-apps.mdx](mcp-apps.mdx) | [modelcontextprotocol/ext-apps: specification/2026-01-26/apps.mdx](https://github.com/modelcontextprotocol/ext-apps/blob/ea3e9d0e624a20bc1c51310292f09d9b8ed17161/specification/2026-01-26/apps.mdx) | `ea3e9d0e624a20bc1c51310292f09d9b8ed17161` | [上游 Apache-2.0 / MIT 过渡声明](mcp-apps.LICENSE) |

Events 随包保留 SEP-3415 的固定版本。后续 [Events Beta 规范](https://github.com/modelcontextprotocol/ext-events/blob/17c0c64a5edb89dc5081d00ed50c4f836bbb67ff/specification/beta/events/events.mdx) 由独立仓库维护。

## 本地修正

`mcp-apps.mdx` 的随包示例已按 `@modelcontextprotocol/ext-apps@1.7.5` 和 `@modelcontextprotocol/sdk@1.29.0` 核对。

- View 发送 `ui/initialize`，用 `appInfo` 和 `appCapabilities` 标识页面。收到宿主窗口返回的同 ID 响应后发送就绪通知。宿主回执必含 `hostContext`，允许空对象。Host → MCP Server 的 `initialize` 使用 Core 的 `clientInfo` 和 `capabilities`。[握手实现](https://github.com/modelcontextprotocol/ext-apps/blob/v1.7.5/src/app.ts#L1881-L1915) · [回执类型](https://github.com/modelcontextprotocol/ext-apps/blob/v1.7.5/src/spec.types.ts#L539-L548) · [Core 请求类型](https://github.com/modelcontextprotocol/typescript-sdk/blob/v1.29.0/src/types.ts#L489-L503)
- View 主动调用 `app.callServerTool` 时读取本次响应；宿主推送工具结果时使用通知。`structuredContent` 是否进入模型上下文取决于宿主。[工具调用实现](https://github.com/modelcontextprotocol/ext-apps/blob/v1.7.5/src/app.ts#L1192-L1206) · [ChatGPT 工具结果约定](https://developers.openai.com/plugins/reference#tool-results)
- 消息、通知、销毁、展示模式和打开外链的失败回包按 SDK 类型修正。下载和主动请求关闭按 Host 声明的能力使用。[ext-apps 消息与能力类型](https://github.com/modelcontextprotocol/ext-apps/blob/v1.7.5/src/spec.types.ts)
- 工具注册示例补全输入 schema 和 handler。连接前注册工具，初始化后按客户端能力更新 UI 元数据。 [ext-apps 能力查询](https://github.com/modelcontextprotocol/ext-apps/blob/v1.7.5/src/server/index.ts#L445-L458) · [Core 注册签名](https://github.com/modelcontextprotocol/typescript-sdk/blob/v1.29.0/src/server/mcp.ts#L963)

## SHA-256

| 文件 | 下载原文 | 随包副本 |
| --- | --- | --- |
| `mcp-events.md` | `03b454b6c877cd93dded5827c6b8bf315cde0e839bd2e51ce1b752bd5f04e87b` | `804f008c54f32a15434acfc5581ceffcb715e81a6158d611b0199a66681a1432` |
| `standard-webhooks.md` | `c9a80952a2a6a34fb456ae9614483b7d9b8563fe5eb8f328f3d138f1e765ac31` | `fc0f69754c9c09369edc08acfc3c52ae10094f2113f824cd49512e6862b16a60` |
| `mcp-apps.mdx` | `ee452a7d1b9b7fb900acfeb4d6932d3963375b0f3f37d196a4b93eb80312af0e` | `bec9ee701a68dd68f41378c315363228f6cda49c217cb37ba0f3a6226ab247a8` |
| `mcp-events.LICENSE` | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` |
| `standard-webhooks.LICENSE` | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` | `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4` |
| `mcp-apps.LICENSE` | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` | `0382b0057770ca05e9c350a50aa3b1c1fea84da0bc81d723bf00b9aa841be58a` |
