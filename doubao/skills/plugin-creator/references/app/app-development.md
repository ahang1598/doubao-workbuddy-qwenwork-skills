# 豆包小程序插件开发指南

## 选择流程

- **仅需源码或本地预览**：新建工程用 `dbx init <name> --app`。完成实现和静态检查后，按[本地调试](#本地调试)验证关键交互，按需提供源码位置或模拟器链接。
- **在豆包工作试用或手机扫码**：按[试用交接](#交接模拟器或手机预览)保存测试版本。需要连接本机开发服务实时调试时，使用[真机连接](#真机与桌面调试)。

## 项目与配置

`plugin.json` 所在目录是插件根目录，前端位于 `com.doubao/app/`；下文的 `src/` 相对此目录。`dbx` 可以在根目录或前端目录运行。每包最多一个豆包小程序插件，不同时包含 `com.doubao/app/` 与 `com.dola/app/`，并提供配套业务 Skill。

- 存在 `manifest.yaml` 才启用豆包小程序插件；AppID 由工具链与平台管理，源清单和前端配置无需手填。
- `src/app.ts` 为可选应用入口，仅在需要自定义 App 生命周期时创建（默认导出 `defineApp({})`）；省略时构建工具会自动生成默认空入口。
- `dbx init <name> --app` 创建工程并安装前端依赖（选项见 `dbx init --help`）；Kit 无需加入前端依赖，在首次 `dbx dev --app` 时由 CLI 按需安装。遇到权限错误时先处理报错路径权限再重跑。
- 初始化工程已接入支持匿名工具发现的官方咖啡菜单远程 MCP 示例（同步配置了根目录 `mcp.json`、`plugin.json` 与 `com.doubao/app/manifest.yaml`）。运行 `dbx upload`，云构建成功后直接在豆包工作会话中发送“打开咖啡菜单”验证出卡。
- `package.json` 声明前端依赖，随包提供对应锁文件，已有项目沿用自身包体系和版本。Hooks 从 `@doubao-dev/framework` 导入，端能力从 `@doubao-dev/framework/api` 导入。
- `dbx upload` 打包 `com.doubao/app/` 时默认仅排除各级 `node_modules/` 及硬护栏（`.git`、`.dbx`、`.env*`、`.DS_Store`/`Thumbs.db`、符号链接等）。如需额外排除或反选补回文件，在 `com.doubao/app/doubao.config.ts` 中配置 `cloudBuild.ignore`（相对 `com.doubao/app/` 的 POSIX glob，支持 `!` 反选，按数组顺序后写覆盖前写；硬护栏不可反选，`package.json` 和 `manifest.yaml` 不可忽略）：

```ts
export default {
  cloudBuild: {
    ignore: [
      'dist/**', // 额外排除构建产物
      'src/fixtures/**', // 额外排除测试素材
      '!dist/keep/', // 先反选目录本身
      '!dist/keep/**', // 再反选目录下文件
      'dist/keep/**/*.map' // 剔除 sourcemap
    ]
  }
};
```

`com.doubao/app/src/app.config.ts` 示例：

```ts
export default {
  name: '我的豆包小程序插件',
  pages: ['pages/home/index'],
  widgets: ['widgets/example/index']
};
```

前端配置默认导出普通对象。`widgets` 至少包含一个业务卡片入口，`pages` 和 `tools` 按需声明。应用名称和描述可分别填在顶层的 `name` 和 `description`。端工具定义放在 `com.doubao/app/tools.json`，与 `manifest.yaml` 同级。

## 调试前提

运行 `dbx dev --app` 需要有效登录或宿主授权。已有插件 ID 时查询平台草稿并核对发布类型，查询失败则停止。缺少 ID 时会上传项目、校验物料、创建草稿并写回插件身份。启动前按 [上传与预览](../cli/release.md#上传与预览) 核对草稿归属，沿用已有上传授权。仅获本地修改授权时，不触发远端初始化。

## 实现与验证

1. 按[工具与出卡配置](tools-and-cards.md)对齐业务 Skill、MCP 或端工具及 Manifest。工具有返回但卡片不显示时，按[验证调用与出卡](tools-and-cards.md#验证调用与出卡)检查。
2. 在 `src/app.config.ts` 注册本次新增的入口，保留已有配置。
   - **对话卡片（Widget）** 在 `src/widgets/<name>/index.tsx` 把实体数据映射到 [SDK 卡片模板](https://open.doubao.com/document/plugin-docs-center/build/interface-development/widget.md)的字段。图文列表可用 `ContentCard`，在同一张卡片里组合行程和选项可用 `CompositeCard`。
   - **全屏页面（Page）** 适合展示详情或完成多步操作。在 `src/pages/<name>/index.tsx` 使用 Lynx 的 `view`、`text`、`image` 和独立样式文件实现布局。
3. `useViewData<T>()` 的类型与工具返回的实体一致，数据尚未到达时显示空态。卡片 ID 与 Manifest 中的绑定保持一致。例如，`widgets/example/index` 对应 `example`，对象形式的入口取其 `id`。
4. 满足[调试前提](#调试前提)后，按[本地调试](#本地调试)走一遍关键路径。工具驱动的卡片调用一次工具，用实际返回渲染。静态卡片直接查看。有 Page 时，从卡片打开页面并操作一次关键控件，核对导航参数、业务结果和返回行为。

按钮用法见[交互控件](https://open.doubao.com/document/plugin-docs-center/reference/components/form/button.md)，页面滚动、安全区和按钮布局见[开发规则](ui-design.md#信息与布局)与[Lynx 布局规则](https://open.doubao.com/document/plugin-docs-center/build/client-framework/styling.md)。在实际宿主尺寸下用长内容检查滚动、遮挡和可点击区域。

卡片的空态、错误提示和交互按实际功能检查，见[界面设计与验收](ui-design.md)。页面、卡片和配置的完整示例见当前项目模板。

Web 调试成功只证明已验证的编译与模拟器行为；目标客户端效果仍需实际体验。

## 本地调试

满足[调试前提](#调试前提)后，运行 `dbx dev --app` 启动 Web 模拟器。Agent 或脚本使用 `dbx dev --app --agent`，从就绪日志读取 `webDebuggerUrl`。

- 宿主有内置浏览器时，在同一个内置标签页完成预览和验收。
- 页面或卡片表现异常时，连接本次调试服务的 `/__wsd_mcp`，从 `tools/list` 选择可用工具。检查布局用 `take_screenshot` 或 `get_element_rect`，追踪一次业务调用用 `list_agent_tool_calls`。
- 前端与 MCP 连接配置自动更新；更改插件身份或 `com.doubao/app/` 配置后重启 dev。
- Web 模拟器只读取业务 `skills/<name>/SKILL.md` 正文，不加载其附件。

## 交接模拟器或手机预览

交付本地模拟器时，提供实际链接及已验证的操作。如果只在工具页调用并渲染了卡片，写明是模拟器工具页验证。实际发起过模拟器对话并确认出卡时，可以附上试用输入。

按 [上传与预览](../cli/release.md#上传与预览) 保存测试版。云构建成功后，提供会话测试问题和预期结果。手机扫码体验使用本次云预览码。

## 真机与桌面调试

真机调试需要有效的平台 AppID，手机也要能通过局域网访问电脑。暂时取不到 AppID 时，可以先用 Web 模拟器。

1. 按[调试前提](#调试前提)启动 `dbx dev --app`，编译就绪后在交互终端选择「真机调试」。验证已上传版本的对话和工具调用时，选择对应版本。只调试本地页面或卡片时，可选择「本地调试，不绑定云端版本」。
2. 已连接的手机可直接复用。首次连接时，用手机豆包扫描连接二维码。终端里看不清时，可按界面提示在浏览器中打开二维码。
3. 等待调试包安装就绪，选择要在手机上打开的页面或显示的卡片。需要查看日志、截图或页面结构时，从真机菜单打开桌面开发工具。

本地调试期间保持 dev 运行。连接中断时先等自动恢复，超时后在真机菜单重新生成连接二维码。仍无法连接时，检查 AppID、登录账号和手机到电脑的网络，再查看终端状态和桌面日志。云预览使用 `dbx upload` 在云构建成功后返回的预览二维码。

## Agent 真机调试

Agent 或脚本调试豆包小程序插件时，满足[调试前提](#调试前提)后，用日志模式常驻启动服务：

```sh
dbx dev --app --agent --dev-id app-agent --cwd /path/to/project
```

`--agent` 不加载 TUI，编译、连接和运行信息以普通日志输出；从就绪日志读取实际的 `hostUrl`、`namespace`、`providerNodeId` 和模拟器地址。启动后保留进程句柄，后续设备指令在另一个执行会话运行，不要在每次操作前重启开发服务。非交互环境需提前完成登录。

`--app` 只调试豆包小程序插件。需要同时同步 Skill / MCP 时，在交互终端运行不带 `--app` 的 `dbx dev` 并选择豆包小程序插件调试；Skill / MCP 同步状态显示在 TUI 卡片和底部状态栏。

### 定位同一个开发服务

- 用项目范围的指令（如 `qr-code`、`status` 和推送）时，传入启动开发服务时的工程目录。`--cwd` 可以是 `plugin.json` 所在根目录，也可以是工程内的子目录。
- 用项目范围的指令连接指定实例时，传入启动时的 `--dev-id`。二维码指令不传时使用默认实例记录。
- 页面和卡片推送使用 `status` 返回的 `clientId`；快照、日志、截图和元素操作使用实际的 `clientId:sessionId`，不要把设备 ID 或 dev-id 当作 target。

### 连接与验证

保持 dev 运行。已有目标手机的调试连接时直接复用。新连接按[连接手机](single-page-verification.md#连接手机)选择方式。仅在走局域网扫码时执行下方命令，展示返回的二维码图片供用户扫码。

```sh
dbx app devices qr-code --cwd /path/to/project --dev-id app-agent
```

连接后查询设备、渲染目标和可推送的入口。

```sh
dbx app devices status --cwd /path/to/project --dev-id app-agent
```

需要推送时，从结果选择真实的页面路径、卡片 ID 和设备 clientId，再执行 `push-page` 或 `push-widget`。页面渲染后用 `status` 获取当前的 `clientId:sessionId` 作为 `--target`。

排查保存后卡片内容未更新时，查看 `dbx app devices push-widget --json` 返回的 `lynxCompileAtPush`。它记录开发服务在发送卡片请求前后确认的同一轮 Lynx 编译。用 `status`、`finishedAt` 和 `modified` 核对编译结果、完成时间和变更文件。记录缺失或编译失败时查看编译日志。手机实际显示的内容仍需在目标会话中核对。

后续快照、日志、CSS、截图、节点查询、点击、输入、滚动和 SelectorQuery 子命令及完整参数见 `dbx app devices -h` 与 `dbx app devices <子命令> -h`。所有设备指令均支持 `--json`（在 stdout 输出完整 JSON 供脚本解析）。操作项目时使用与开发服务相同的 `--cwd` 和 `--dev-id`。先用本次 `take-snapshot` 或 `inspect-elements` 定位元素再执行后续操作；console 尚未建立监听时先取一次快照。

排查整页或整张卡片的布局时，用实际会话替换 `7:5`，运行 `dbx app devices inspect-elements --target 7:5 --json`。一次获取当前会话的精简节点树，按 `elements[].parentId` 关联父节点的 `nodeId`。父节点排在子节点之前，根节点的 `parentId` 为 `null`。通过 `tag` 和可用的 `id`、`class` 定位元素。

查看 `elements[].boxModel` 中的 `margin`、`border`、`padding`、`content` 外接矩形（`x`、`y`、`width`、`height`，单位 CSS px）。核对卡片外沿用 `border`，核对内容起点用 `content`。缺失值不能按零处理。需要详细属性或引擎不支持整页布局时，用 `--node-id`、`--uid` 或 `--query-selector` 定向查询。`box` 在定向查询中仍表示内容区，只有定向查询可加 `--with-snapshot` 附带子树。

若扫码后无法连接、设备反复掉线，或排查后仍无法安装、推送、渲染或检视，经用户授权后，在 Agent 服务仍运行时执行一次 `dbx app devices feedback --cwd /path/to/project --dev-id app-agent --content "<脱敏的问题摘要>"`。使用与开发服务相同的工程和实例。摘要写明失败步骤、错误码及已尝试的操作，移除凭据、二维码和业务数据。

未发现服务时，先检查原 dev 进程是否运行、是否启用 `--agent`，以及两边的工程与 dev-id 是否一致。断线后先等待恢复，按原连接方式重新连接。没有渲染目标时，先推送或打开一个页面或卡片，再查询状态。结束本次调试时，用原进程句柄发送 Ctrl+C 或 SIGTERM。

- **`input`**：不传 `--uid` 和 `--node-id` 时，直接调用 CDP `Input.insertText` 向当前焦点插入文本，不主动点击、聚焦或读回完整输入值。指定元素时，依次执行 touch、focus、setValue、getValue 并派发 BTS input 绑定，返回实际读到的值（输入框没有 tap 绑定时仍继续 focus）；`--value ''` 仅在指定元素时清空输入框。
- **`scroll-to`**：使用快照 `uid` 对应的真实节点 ID，在 MTS 调用 `scrollIntoView`。可通过快照或截图确认平滑动画结束后的实际位置。
- **`eval-selector-query`**：接受指令元组数组，例如 `--query '[["select","#target"],["fields",{"id":true,"unique_id":true}],["selectUniqueID","66"],["invoke",{"method":"boundingClientRect"}]]'`。`select` / `selectAll` 接受 CSS 选择器，`selectUniqueID` 接受真实节点 ID（不是快照 `uid`），另支持 `selectRoot`、`path`、`setNativeProps`；选择节点后需提交一个节点操作再选下一个节点。默认末尾执行 `exec`（也可显式追加 `["exec"]`），结果以操作在输入数组中的下标为 key（如 `"1"`、`"3"`），单项失败保留其他结果，`setNativeProps` 不产生结果项。

### 查询 JSB

复用已连接的真机会话。已有当前 target 时可直接查询。需要定位页面或卡片时，对运行中的开发工程执行 `dbx app devices status --cwd <工程目录> --json`，从匹配的 `targets[]` 条目取 `clientId:sessionId`。若启动时指定了 `--dev-id`，查询状态时传同一个值。

在目标页面触发要检查的操作，再从任意目录读取记录。方法名未知时，先按 target 查询 `records[].methodName`，再用实际的完整名称过滤。多个方法可重复传 `--method`，命令选项见 `dbx app devices list-jsb-calls -h`。

```sh
dbx app devices list-jsb-calls --target 7:5 \
  --method doubao.getNetworkType --method doubao.getSystemSetting --limit 5 --json
```

JSON 中的 `matchedCount` 是应用条数限制前的匹配数，`records` 是本次返回的记录。按 `methodName` 和 `startTime` 找到本次操作，查看已采集的 `request` 与 `response`。`status: "pending"` 表示回包尚未记录。

收到错误时按[JSB 查询报错](../app-device-troubleshooting.md#jsb-查询报错)处理。`records` 为空时先核对 target 和方法筛选条件。排查首屏时见[页面启动阶段的 JSB 记录缺失](../app-device-troubleshooting.md#页面启动阶段的-jsb-记录缺失)。

## 按需读取 SDK 参考资料

按当前任务读取包内参考资料，再进入所需的 API、组件或框架章节；核对项目 SDK 与目标客户端的支持版本。

| 场景 | 参考资料 |
| --- | --- |
| Page / Widget、生命周期、viewData | [组件开发](https://open.doubao.com/document/plugin-docs-center/build/interface-development/overview.md) |
| 选择卡片模板和核对 props | [模板索引](https://open.doubao.com/document/plugin-docs-center/build/interface-development/widget.md) |
| 内置组件的 props 和事件 | [组件索引](https://open.doubao.com/document/plugin-docs-center/reference/components/overview.md) |
| 按钮及交互状态 | [交互控件](https://open.doubao.com/document/plugin-docs-center/reference/components/form/button.md) |
| 输入与表单 | [表单组件](https://open.doubao.com/document/plugin-docs-center/reference/components/overview.md) |
| Page 滚动、安全区和按钮布局 | [开发规则](ui-design.md#信息与布局) · [Lynx 布局](https://open.doubao.com/document/plugin-docs-center/build/client-framework/styling.md) |
| 网络、导航、位置等端能力 | [API 速查](https://open.doubao.com/document/plugin-docs-center/reference/js-api/overview.md) |
| Hooks 与框架核心能力 | [Framework](https://open.doubao.com/document/plugin-docs-center/build/client-framework/api-reference.md) |
| 布局、CSS、Lynx 与 Web 差异 | [Lynx 索引](https://open.doubao.com/document/plugin-docs-center/build/client-framework/styling.md) |
| 登录和隐私授权入口 | [前端授权](https://open.doubao.com/document/plugin-docs-center/build/client-framework/api-reference.md) |
| 端工具、事件、页面模型上下文 | [端工具与事件](https://open.doubao.com/document/plugin-docs-center/build/interface-development/client-tools.md) |
| 模拟器日志、Trace、工具调用现场 | [本地调试与预览](app-development.md#本地调试) |
| 编译和运行问题 | [排障指南](https://open.doubao.com/document/plugin-docs-center/debug-and-testing/local-debugging.md) |

前端项目配置由本 Skill 单独维护，API、组件和样式资料与 SDK 共用。登录、跳转等 API 的 AppID 参数按对应接口说明填写，与项目配置中的 AppID 注入分别处理。
