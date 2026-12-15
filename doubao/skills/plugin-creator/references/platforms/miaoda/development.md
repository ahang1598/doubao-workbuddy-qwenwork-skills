# 妙搭 MCP 开发

## 安装与首次授权

复用已有的 CLI、应用配置和登录态。首次使用时按[飞书 CLI 安装指南](https://open.feishu.cn/document/no_class/mcp-archive/feishu-cli-installation-guide.md)补齐安装与应用配置。

需要登录妙搭时，运行 `lark-cli auth login --domain apps --no-wait --json`，把授权链接发给用户。用户完成授权后，用本次返回的设备码执行 `lark-cli auth login --device-code <device_code>`。

使用前检查具体子命令。例如 `lark-cli apps +init --help` 应列出 `--app-id` 和 `--dir`。若只显示父级帮助，改用当前版本支持的命令。

## 定位应用与源码

修改已有应用时，使用 `apps +list` 查找原应用，`+get` 读取详情，沿用原应用身份。使用当前可用的 `+init` 或 `+export` 获取源码；`+export` 导出默认分支最近一次提交，不含沙箱未提交改动。生成器尚未提交的内容由原生成会话回收，不能用旧归档覆盖。

源码查询失败时按实际错误核对账号和项目权限。文件存储通过 `+file-list` / `+file-download` 获取，与源码归档分别处理。

## 注册工具与配置页面

新建服务可参考[待办服务的工程与目录](../../../examples/miaoda-todo-service.md#创建工程与目录)。NestJS 全栈模板生成 `.agents/skills/mcp-guide/SKILL.md`，按需读取工具、界面、身份、调试及客户端接入章节，SDK 导入与构建方式以工程指引及已安装类型为准。

模板已提供 MCP 服务地址 `POST /__innerapi__/mcp`。添加工具时，把工具类列入 NestJS 模块的 `providers`，再在 `app.module.ts` 中导入该模块。工具需要展示交互页面时，在 `server/mcp/ui/<entry>/` 编写页面，将构建生成的单个 HTML 文件作为 UI Resource 返回。

MCP 标准与宿主扩展见[文件协议索引](../../cli/project.md#文件协议索引)。为豆包小程序插件提供实体工具时，见[豆包小程序插件实体出卡](#豆包小程序插件实体出卡)。平台 CLI 用于开发管理，运行时使用平台 SDK/API 和实际用户身份。

妙搭向用户展示预览卡片或链接时，打开该入口检查内容。已有业务页可直接复用。首页为空或仍是模板占位时，在 `client/src/app.tsx` 直接显示服务名称、用途和一句可在豆包尝试的请求，让用户在连接 MCP 前就能看到说明。

## 开发态验证

NestJS 模板用 `npm run dev` 启动；`apps +env-pull` 提供本地开发身份，启动与代理方式按工程 `mcp-guide`。

开发态地址为 `http://localhost:<CLIENT_DEV_PORT><CLIENT_BASE_PATH>/__innerapi__/mcp`，端口与前缀取实际启动日志及工程配置。身份由开发代理注入，直连 NestJS 端口不具备该身份。

使用 `dbx inspect --mcp-server <开发态地址> --no-open` 检查工具、资源和界面交互，操作见[单独调试 MCP Server](../../cli/development.md#单独调试-mcp-server)。分别记录开发态代理验证、线上用户授权和目标宿主体验的结果。

## 发布授权与代码来源

用户已授权发布且目标应用、环境和范围明确时执行；需要发布但缺少授权时，完成开发准备后交接具体目标与影响。

| 当前命令集 | 工程与发布方式 |
| --- | --- |
| `+create`、`+init`、`+release-create` | 应用类型为 `full_stack`，`+init` 获取工程，身份保存在 `.spark/meta.json`；源码提交并推送到 `sprint/default` 后发布该分支，`main` 为平台发布快照 |
| `+init-template`、`+deploy` | 使用 `--type full_stack` 初始化本地工程，身份绑定与发布参数按生成模板及命令帮助处理 |

按当前 CLI 帮助选用一条流程，不混用两种工程配置。具体命令示例见 [TODO 适配](../../../examples/miaoda-todo-service.md#发布)。已有生成器完成发布时核对本次回执即可；转为本地发布前确认已取得完整的本次源码。

MCP Apps UI 随服务构建与发布，不另走静态 HTML 发布流程。

## 发布结果

查询本次 `release_id` 的成功终态与真实 `online_url`。异步发布约每 20 秒查一次；结果未知先查原发布，不重复创建。历史 `is_published` 不证明本次已上线。长时间等待时说明进展，失败或需要用户操作时交接实际状态。

## 连接地址与鉴权

从同一应用、同一环境的发布结果或工程 `mcp-guide` 取得 MCP 连接方式。当前 NestJS 模板发布并获准启用后，可用当前 CLI 支持的 `apps +mcp-get --app-id <app_id>` 获取连接信息。保持正式 URL 原样，不从 Web 预览地址或应用 ID 拼接。

应用尚未发布且宿主缺少发布命令时，按用户授权在妙搭应用开发页完成发布。缺少 MCP 查询命令时，沿用已发布应用提供的正式 MCP 连接信息和网关鉴权。

`+mcp-get` 与 `+mcp-key-create` 可能创建运行态凭据，仅在已授权接入范围内执行，不作为只读探针。含凭据的 URL 按秘密处理，不放入聊天或可分发包。

用真实 MCP 初始化响应或有效 OAuth 发现元数据核对连接；有效 OAuth challenge 的 401 进入客户端授权，普通网页登录跳转不能代替 MCP 授权。飞书用户 OAuth 由目标客户端完成，管理登录与业务用户授权分别验证。

## 服务交接

交回应用 ID、环境、发布回执、正式 MCP endpoint、传输和鉴权方式、实际工具与 UI 验证结果及缺项。引用既有部署结果或生成回执时确认服务归属；不回传凭据。

按目标验收核心业务工具，MCP Apps 还需验证资源读取、工具结果进入 UI 及一次真实交互。主流程接入插件后继续目标宿主验证，不将发布成功或 Inspector 通过视为宿主体验通过。

## 豆包小程序插件实体出卡

已有豆包小程序插件继续使用原界面，妙搭提供业务工具与数据；明确选定 MCP Apps 时再实现 HTML 资源。将[正式 OAuth 地址](#连接地址与鉴权)原样填入插件的 [MCP 连接配置](../../protocols/doubao/package/mcp-json.md#文件位置与最小示例)，由目标客户端完成飞书用户授权，无需另外配置静态凭据。

普通业务查询沿用工具自己的输出。需要返回实体卡片时，在 `outputSchema` 中声明必填的 `entities` 数组。妙搭的 Zod 对象会限制额外字段，每项需声明 `entity_type`、稳定的业务 ID 和实际展示字段：

```ts
const outputSchema = z.object({
  entities: z.array(z.object({
    entity_type: z.literal('todo'),
    id: z.string(),
    title: z.string()
  }))
})
```

空结果返回 `structuredContent: { entities: [] }`。用实际用户核对 `tools/list` 的 Schema 和一次 `tools/call` 的结果，再按 [按工具来源核对原始结果](../../app/tools-and-cards.md#按工具来源核对原始结果) 中的远端 MCP 契约绑定并验证 Widget。
