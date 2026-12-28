# 工作台包协议

定义工作台包的静态配置，包括 `com.doubao/workbench/` 下的 Manifest、预装资源和随包 HTML。页面与宿主通信见 [Workbench 运行时协议](runtime.md)。

| 任务 | 本页章节 |
| --- | --- |
| 了解目录布局与能力边界 | [工程结构](#工程结构) |
| 配置欢迎区、推荐、侧栏或头像菜单 | [工作台作者配置](#工作台作者配置)、[输入框上方推荐位](#输入框上方推荐位)、[默认首页与侧栏入口](#默认首页与侧栏入口) |
| 配置工作台主题色与代码块主题 | [工作台外观](#工作台外观) |
| 为工作台接入 MCP 服务 | [工作台的 MCP 服务](#工作台的-mcp-服务) |
| 预装已有 Skill 或插件 | [预装资源声明](#预装资源声明) |
| 随包 HTML 接管首页（Takeover） | [Takeover 随包 HTML 首页](#takeover-随包-html-首页) |
| 配置商店或企业自建工作台详情页预览图 | [工作台详情页预览图](../package/plugin-json.md#工作台详情页预览图) |
| 避坑自查 | [常见坑](#常见坑) |

## 工程结构

```text
my-workbench/
├── project.json                          # 工程配置，resourceType 为 workbench
├── plugin.json                           # 必需：根清单
├── mcp.json                              # 可选：工作台使用的远端 MCP 服务
└── com.doubao/
    └── workbench/
        ├── manifest.json                 # 必需：工作台识别与界面配置
        ├── preinstall-resources.json     # 可选：预装已有 Skill 或插件
        ├── assets/                       # 可选：欢迎区、导航和菜单引用的资源
        └── web/                          # 接管首页时提供随包 HTML 和静态资源
            └── home.html                 # 示例入口，文件名由 Manifest 声明
```

已有工作台按本次发布域核对工程 ID，见[工程配置](../../../cli/project.md#确定发布类型)。工作台包不支持内置 App、CLI 或 Hooks。新建骨架使用 `overlay` 欢迎区。

给销售工作台加客户查询时，有合适的查询插件可以直接[预装](#预装资源声明)。只需在工作台调用现有查询服务，可以直接[接入 MCP](#工作台的-mcp-服务)。用户还要在工作台外使用，且没有合适的插件时，再建独立插件。

## 工作台作者配置

`com.doubao/workbench/manifest.json` 声明豆包工作台的区域和页面来源。工作台的包版本由 `plugin.json.version` 声明。设计或试用首页时，见[工作台界面指南](../../../guides/workbench-ui.md)。

| 字段 | 类型 | 必填 | 约束与缺省行为 |
| --- | --- | --- | --- |
| `schemaVersion` | string | 是 | 固定为 `"1.0"` |
| `additionalContext` | string | 否 | 供模型理解业务背景、术语和回答要求。涉及文件、必需参数或连接器时，在这里说明缺文件、缺参数或未授权时如何处理 |
| `appearance` | object | 否 | 与 `reconfig` 同级，配置工作台主题色与代码块主题，缺省沿用宿主默认外观，见[工作台外观](#工作台外观) |
| `reconfig` | object | 否 | 按区域配置界面，缺省区域使用宿主界面 |

`additionalContext` 是所有安装者共用的静态文本。只写通用背景和规则，个人资料按[数据可见范围](../../../cli/project.md#数据可见范围)处理。工具授权和业务校验由服务端按使用者身份执行。

`reconfig` 的键决定界面区域；`nav.rail` 和 `settings.more-menu` 各是一个完整的 JSON 键。

Manifest 的 `entrypoint.type` 枚举：

| 值 | 含义 |
| --- | --- |
| `global` | 入口不绑定具体会话 |

各区域的模式与目标如下。

| 区域 | 模式与目标 |
| --- | --- |
| `home` | `overlay` 配置欢迎区。`takeover` 使用 `entrypoint.target.type: "html"` 加载随包首页，并支持可选 `conversationOpenMode` 配置发起会话的打开方式（见[自定义首页会话打开方式](#自定义首页会话打开方式)）；两种模式的字段分开填写 |
| `recommendations` | 无需 `mode`；在 `overlay` 与 `takeover` 首页及会话页的输入框上方展示技能、插件或链接入口，见[输入框上方推荐位](#输入框上方推荐位) |
| `nav.rail` | `overlay` 追加导航入口，入口目标为 `mcp-tool` |
| `settings.more-menu` | `overlay` 在头像菜单中追加选项。每项通过 `entrypoint` 打开 `mcp-tool` 页面，或通过 `action` 的 `open-link` 动作打开 HTTPS 链接 |

各区域的字段要求如下。

| 配置项 | 要求与缺省行为 |
| --- | --- |
| 欢迎区 `welcome` | `welcome.title` 填问候语或引导语，如“今天想修改论文的哪一部分？”，不要填“毕业论文工作台”。工作台名称填在 `plugin.json` 的 [`extensions["com.doubao"].displayName`](../package/plugin-json.md#展示字段)。标题、图标（`icon` 或分主题 `icons`）可省略，分别回退到宿主问候语和工作台图标 |
| 导航项 | `id` 为区域内唯一非空白稳定标识（按主协议必填；配置 `id` 或 `defaultPosition` 时须全部显式填写，1～4096 字符，禁止首尾空白与控制字符）；`text` 缺省时使用工具名，`icon` / `icons` 缺省时使用宿主图标；可选 `defaultPosition` 指定默认落位（`above` 位于「新工作任务/新对话」入口组上方、`below` 位于入口组下方，缺省、`more` 位于侧栏「更多」末尾）。PC 端首次加载也可能保存默认布局。相同 `id` 优先沿用已保存的位置（含手动拖拽或置顶，电脑组与手机组分端保存），修改默认值不会重置布局。默认外显区最多展示 6+1 项（含原生菜单），单工作台导航外显区与「更多」区合计最多展示 20 个插件菜单 |
| 菜单项 | `id` 在区域内唯一且稳定，`text` 必须非空白，`icon` / `icons` 可省略。见[头像菜单链接示例](#头像菜单链接) |

各区域的图标路径相对 `com.doubao/workbench/`，例如 `assets/welcome.png`。`welcome`、`nav.rail` 和 `settings.more-menu` 还支持通过 `icons` 数组配置 1～3 项明暗主题图标（`[{ "src": "assets/icon-light.png", "theme": "light" }, { "src": "assets/icon-dark.png", "theme": "dark" }]`，浅色、深色和通用图标各最多一项；通用图标须省略 `theme`，填写空字符串或 `"default"` 会校验失败）。选图顺序为「当前明暗模式匹配的图标 → 未指定 `theme` 的通用图标 → 原有 `icon` → 该位置默认图标」（若 `icons` 仅有一项且指定了 `theme`，Web 端会在两种模式下复用该图，需按模式回退时请补充通用图标）。以上配置不包含工作台自身主图标；插件列表图标与工作台详情页预览图（`banner.images`）写在根 `plugin.json` 中，见 [展示字段](../package/plugin-json.md#展示字段) 和 [工作台详情页预览图](../package/plugin-json.md#工作台详情页预览图)。

### 自定义首页会话打开方式

在 `reconfig.home`（仅 `mode: "takeover"`）下可配置与 `entrypoint` 同级的可选字段 `conversationOpenMode`，指定用户从自定义首页发送消息发起会话后的展示位置：

| 取值 | 说明 |
| --- | --- |
| `conversation-page`（默认） | 离开首页并跳转到新对话页面 |
| `floating-window` | 在输入框上方以悬浮对话窗口展示，用户留在首页 |
| `right-workspace` | 保留首页并在右侧工作区展示对话；Web 端无右侧工作区时降级为 `floating-window` |

```json
{
  "schemaVersion": "1.0",
  "reconfig": {
    "home": {
      "mode": "takeover",
      "entrypoint": {
        "type": "global",
        "target": { "type": "html", "html": { "path": "web/home.html" } }
      },
      "conversationOpenMode": "right-workspace"
    }
  }
}
```

### 输入框上方推荐位

在 `manifest.json` 的 `reconfig.recommendations` 中声明位于输入框上方的技能、插件和链接入口。该对象与 `home` 同级，无需设置 `mode`，同时适用于 `overlay` 和 `takeover` 两种首页及会话页（均由宿主绘制）。

```json
{
  "schemaVersion": "1.0",
  "reconfig": {
    "home": { "mode": "overlay" },
    "recommendations": {
      "persistent": [
        {
          "id": "review",
          "text": "合同审查",
          "icon": "assets/contract.png",
          "action": {
            "type": "select-resource",
            "target": { "type": "skill", "id": "350026767106" }
          },
          "items": [
            { "text": "提取合同要点", "action": { "type": "prefill" } },
            {
              "text": "检查付款条款",
              "action": {
                "type": "prefill",
                "target": { "type": "prompt", "content": "检查合同中的付款节点、金额和逾期责任。" }
              }
            }
          ]
        }
      ],
      "homeOnly": [
        {
          "id": "templates",
          "text": "合同模板",
          "action": {
            "type": "open-link",
            "target": { "type": "link", "url": "https://example.com/legal/templates" }
          }
        }
      ],
      "conversationOnly": [
        {
          "id": "signing",
          "text": "查询签署进度",
          "action": {
            "type": "select-resource",
            "target": { "type": "plugin", "id": "353061777002" }
          }
        }
      ]
    }
  }
}
```

三个分组字段均为可选对象数组，组内按数组顺序排列，三组合计最多声明 **50 个**一级入口，PC / Web 超出展示宽度时自动收进「更多」：

| 分组字段 | Overlay / Takeover 首页 | 会话页 |
| --- | --- | --- |
| `persistent` | 优先展示 | 优先展示 |
| `homeOnly` | 紧随 `persistent` 之后 | 不展示 |
| `conversationOnly` | 不展示 | 紧随 `persistent` 之后 |

同一页内的技能或插件不可重复：已放入 `persistent` 的资源不得再出现在 `homeOnly` 或 `conversationOnly`；`homeOnly` 与 `conversationOnly` 可分别引用同一资源，但须使用不同的入口 `id`。链接入口不受资源去重限制。

**选中资源和预填正文是两步操作**。点击一级 `select-resource` 选中资源，点击 `items` 子项才将正文填入输入框。即使只有一个子项，也不要承诺首点预填。仅需点一次填入正文时，可在自定义首页用[工作台 Deep Link](runtime.md#标准化三段式-scheme豆包-deep-link)预填。若用户指定原生推荐位或要求同时选中资源，先说明差异并确认可接受的交互。

一级入口字段与动作约束：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 非空白字符串，三组中所有一级入口 `id` 互不重复 |
| `text` | string | 链接必填 | 入口展示名；资源入口省略时沿用资源名，填写时不可仅含空白 |
| `icon` | string | 否 | 相对 `com.doubao/workbench/` 的包内图片路径（如 `assets/contract.png`），不支持外部 URL；资源入口省略时沿用资源图标 |
| `action` | object | 是 | 仅支持 `select-resource`（选资源，不自动发送）与 `open-link`（打开链接），均必填 `target` |
| `items` | object[] | 否 | 仅 `select-resource` 可配子问题，链接入口不可声明。子项必填非空白 `text` 与 `action: { type: "prefill" }`；需预填不同文案时加 `action.target: { type: "prompt", content: "<非空白文案>" }` |

- **`select-resource` 目标**：`action.target.type` 为 `skill` 或 `plugin`，`action.target.id` 填对应资源的 ID。`type` 和 `id` 须与 `preinstall-resources.json` 中的同一条预装声明一致。
- **`open-link` 目标**：`action.target.type` 固定为 `link`，`action.target.url` 支持带主机名的 HTTPS 网页地址，或以 `/chat/extension?` 开头且包含非空 `connectorId` 与 `toolName`（不含 `#` 片段）的平台应用链接。
- **迁移旧版首页推荐**：新工程直接使用 `reconfig.recommendations`。旧配置 `reconfig.home.suggestions` 里，每个引用预装资源的组改成一个 `homeOnly` 入口：给入口分配唯一 `id`，再把预装声明里的 `type` 和 `id` 填到 `action.target`。每个子问题的 `action.type` 设为 `prefill`；旧 `prompt` 不为空时，把文案填到 `action.target.content`，并把 `action.target.type` 设为 `prompt`。迁移完成后删除 `reconfig.home.suggestions`，新旧字段不能同时存在，即使其中一个为空。
- **预览边界**：`reconfig.recommendations` 的修改不会在 `dbx dev --client` 本地预览中实时生效；如需查看推荐位修改效果，请运行 `dbx preview`（商店/企业）或 `dbx upload`（个人）。

### 头像菜单链接

头像菜单的链接项设置 `action.type` 为 `"open-link"`、`action.target.type` 为 `"link"`，并将实际的 HTTPS 地址填入 `action.target.url`。一个菜单项通过 `action` 打开链接，或通过 `entrypoint` 打开业务工具页面，二者只填其一。

```json
{
  "schemaVersion": "1.0",
  "reconfig": {
    "settings.more-menu": {
      "mode": "overlay",
      "items": [
        {
          "id": "help",
          "text": "帮助中心",
          "action": {
            "type": "open-link",
            "target": { "type": "link", "url": "https://example.com/help" }
          }
        }
      ]
    }
  }
}
```

### 工作台的 MCP 服务

个人工作台和 `dbx preview --workbench` 测试版不支持随包静态凭据。服务依赖静态令牌时，优先[预装已配置鉴权的插件](#预装资源声明)。接入前核对 [MCP 鉴权](../mcp/auth.md)。

`mcp-tool` 目标通过两个字段定位工具：

- `server`：当前包 `mcp.json` 中的服务键。
- `name`：该服务在 `tools/list` 中返回的工具名。

例如，在根目录的 `mcp.json` 中用 `projects` 接入项目服务，将 URL 换成实际 MCP 端点。只有 REST API 时，按 [MCP 服务准备](../../../cli/development.md#mcp-服务准备) 将业务请求封装为 MCP 工具。

```json
{
  "mcpServers": {
    "projects": { "type": "streamable-http", "url": "https://example.com/mcp" }
  }
}
```

工作台可省略服务展示信息。要显示服务名称或简介，在根 `plugin.json` 的 `extensions["com.doubao"].mcpServers.projects` 中填写对应字段。

侧栏或菜单的 `mcp-tool` 目标工具接受 `{}`，声明 `global` 入口并关联支持 `fullscreen` 的 UI Resource，具体字段见 [静态入口与 UI 来源](../mcp/apps/integration.md#静态入口与-ui-来源)。`html` 目标由宿主直接加载随包页面，初始化后可按权限调用业务工具。工作台 Home 与侧栏页面支持工具级授权：用户已安装启用但未授权时可直接打开并渲染不依赖授权的内容，触发需授权工具缺 Scope 时由宿主弹出增量授权并在完成后刷新原页，见 [对话内主动授权与工具级增量授权](../mcp/auth.md#对话内主动授权与工具级增量授权)。

## 工作台外观

在 `manifest.json` 根对象中配置可选字段 `appearance`（与 `reconfig` 同级），可定制工作台的主题色与代码块高亮主题；省略某项或整个 `appearance` 时沿用宿主默认外观。

推荐使用 CLI 查看可选值并写入 `manifest.json`（交互终端直接运行 `dbx workbench appearance` 进入选择流程；脚本/非交互通过参数写入）：

```sh
dbx workbench appearance --list --json
dbx workbench appearance --theme blue --code-theme vscode
dbx workbench appearance --reset
```

| 字段 | 类型 | 必填 | 可选值 |
| --- | --- | --- | --- |
| `themeId` | string | 否 | `default`、`blue`、`purple`、`pink`、`red`、`orange`、`yellow`、`green`、`gray` |
| `codeThemeId` | string | 否 | `follow-global`、`doubao-classic`、`vscode`、`github`、`one-dark`、`catppuccin`、`monokai-classic` |

```json
{
  "schemaVersion": "1.0",
  "appearance": {
    "themeId": "blue",
    "codeThemeId": "vscode"
  },
  "reconfig": {
    "home": {
      "mode": "overlay",
      "welcome": { "title": "团队项目工作台" }
    }
  }
}
```

字段名严格为 `themeId` 和 `codeThemeId`（区分大小写，不要写成 `theme` / `codeTheme` 或 `themeID` / `codeThemeID`），且必须写在 `manifest.json` 顶层、与 `reconfig` 同级，不能放入 `reconfig` 内。

## 预装资源声明

默认用 `dbx workbench resource search "<关键词>" --json` 搜索当前账号可见的插件和 Skill。只查某个来源时才加 `--source`。未搜到时核对资源的发布状态和账号可见范围。

将选中结果的 `type`、`id`、`source` 写入 `com.doubao/workbench/preinstall-resources.json` 的 `preinstallResources` 数组。每项引用一个资源。没有预装项时，可省略此文件或填写空数组。

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `type` | string | 是 | `skill` 或 `plugin` |
| `id` | string | 是 | 取同一条预装搜索结果的 `id` |
| `source` | string | 是 | 见 [资源来源枚举](#资源来源枚举)，区分大小写；按工作台发布类型选择可预装来源 |

### 资源来源枚举

`dbx workbench resource search --source` 和预装声明的 `source` 共用以下枚举，预装资格按表中的发布类型判断。

| 值 | 含义 | 商店工作台预装 | 企业专属工作台预装 |
| --- | --- | --- | --- |
| `official` | 已发布的官方 Skill | 支持 | 支持 |
| `store` | 商店资源 | 支持 | 支持 |
| `enterprise` | 企业资源 | 不支持 | 本企业资源 |
| `personal` | 个人资源 | 不支持 | 不支持 |

个人工作台按当前账号可用范围配置预装，保存或安装时由平台校验资源权限。

同一 `type + id` 必须唯一。`reconfig.recommendations` 的 `select-resource` 用 `type` 和 `id` 匹配预装声明；`source` 只写在预装声明里，推荐位不填。

旧工程如使用 `com.doubao/references.json`，将预装项按上表写入 `com.doubao/workbench/preinstall-resources.json`。

安装工作台时平台发起预装，关联入口取决于资源的安装及授权状态。单个资源不可用时工作台仍可使用；移除预装声明不会卸载已安装的资源。

## 默认首页与侧栏入口

默认首页可以推荐“本周项目有什么进展？”，左侧的“项目看板”则打开项目服务提供的页面。完整端到端目录与配置见 [团队项目工作台对话首页（Overlay）](../../../../examples/workbench-overlay.md)。先把查询到的资源写入 `preinstall-resources.json`，用真实值替换示例中的 `example-resource-id`。

```json
{
  "preinstallResources": [
    { "type": "plugin", "id": "example-resource-id", "source": "store" }
  ]
}
```

在 `manifest.json` 中，推荐目标使用预装声明中的 `type` 和 `id`。侧栏入口使用上文 `mcp.json` 的服务键 `projects`，本例假设该服务提供 `open_project_board` 工具。

```json
{
  "schemaVersion": "1.0",
  "reconfig": {
    "home": {
      "mode": "overlay",
      "welcome": { "title": "今天想推进哪个项目的进度？" }
    },
    "recommendations": {
      "homeOnly": [
        {
          "id": "project-progress",
          "text": "项目进展",
          "action": {
            "type": "select-resource",
            "target": { "type": "plugin", "id": "example-resource-id" }
          },
          "items": [
            {
              "text": "本周项目有什么进展？",
              "action": { "type": "prefill" }
            }
          ]
        }
      ]
    },
    "nav.rail": {
      "mode": "overlay",
      "items": [
        {
          "id": "project-board",
          "text": "项目看板",
          "entrypoint": {
            "type": "global",
            "target": { "type": "mcp-tool", "tool": { "server": "projects", "name": "open_project_board" } }
          }
        }
      ]
    }
  }
}
```

## Takeover 随包 HTML 首页

首页入口的 `html.path` 相对 `com.doubao/workbench/`，必须以 `web/` 开头、以 `.html` 结尾，不能包含 `?`、`#`、`%`、`:`、反斜杠、空路径段，或独立的 `.`、`..` 路径段。HTML 内部的相对引用规则不同，见[随包静态资源约束](#随包静态资源约束)。

下面的 Manifest 接管首页，启动时预取第一页待办。先在工作台的 `mcp.json` 中配置[待办服务 `todo`](../../../../examples/todo-plugin.md#mcpjson)。`web/home.html` 及其静态资源随工作台一起发布。页面代码和打包命令见[待办工作台示例](../../../../examples/workbench-custom-home.md)。

```json
{
  "schemaVersion": "1.0",
  "additionalContext": "新增待办时若缺标题先询问。待办服务未授权时引导用户授权，不改用本机命令行。",
  "reconfig": {
    "home": {
      "mode": "takeover",
      "entrypoint": {
        "type": "global",
        "target": {
          "type": "html",
          "html": {
            "path": "web/home.html",
            "startupCalls": [
              { "server": "todo", "name": "todo_list", "arguments": { "offset": 0, "limit": 10 } }
            ]
          }
        }
      }
    }
  }
}
```

`html` 对象的字段如下。

| 字段 | 约束 |
| --- | --- |
| `path` | 相对 `com.doubao/workbench/`，指向 `web/` 下实际存在的 HTML 文件；不得越出目录或包含查询参数、片段 |
| `startupCalls` | 可省略，最多 32 项；使用包内声明的服务和只读工具，`arguments` 符合工具输入 schema，省略时为 `{}` |
| `csp` | 使用 MCP Apps 标准字段，按 [CSP 域名清单](../mcp/apps/integration.md#csp-域名清单)覆盖托管 HTML 的直接与间接依赖 |
| `permissions` | 按需声明权限，键及对应取值见下表 |

`permissions` 的权限枚举：

| 权限键 | 值 | 用途 |
| --- | --- | --- |
| `clipboardWrite` | `{}` | 申请剪贴板写入权限 |

页面内的相对引用以 HTML 所在目录为基准。静态首页可省略 `startupCalls`；全包无需访问 MCP 时可省略 `mcp.json`（但仍须完成下方宿主初始化握手）。通过宿主调用 MCP 无需把服务地址加入 `connectDomains`。

### 宿主初始化握手（必填）

**所有 `takeover` 随包 HTML 首页（哪怕是不连 MCP、无 `startupCalls` 的纯静态或单机交互页）都由 MCP Apps Host 承载，首屏加载时必须完成 `ui/initialize` → 收到成功响应 → `ui/notifications/initialized` 握手。** 本地模拟器（`dbx dev`）已按真实宿主行为在握手完成前保持页面隐藏并在 5 秒超时后阻断报错，`dbx dev` / `dbx dev --client` / `dbx preview` / `dbx upload` 也会静态预检握手；若仍漏做握手，发布到真实豆包客户端后会一直停在加载页无法显示（可用 `dbx inspect --client` 直接定位卡在 `sdk_handshake` 阶段）。

在首屏调用 `@modelcontextprotocol/ext-apps` 的 `app.connect()`。SDK 负责初始化握手并应答宿主 `ping`，纯静态首页也使用同一接入方式。

```js
import { App } from '@modelcontextprotocol/ext-apps';

const app = new App(
  { name: 'my-workbench-home', version: '1.0.0' },
  { availableDisplayModes: ['fullscreen'] }
);
app
  .connect()
  .then(() => console.info('工作台宿主握手完成'))
  .catch((error) => console.error('工作台宿主连接失败', error));
```

已有构建链时，将 SDK 随首页脚本一起打包。纯 HTML 首页可用 esbuild 将上面的入口打成单个 `home.js`，随包放在 `web/`，由 `<script src="./home.js"></script>` 加载。打包命令见[待办工作台示例](../../../../examples/workbench-custom-home.md#打包与验证)。

本地模拟器（`dbx dev`）同步提供握手校验（`availableDisplayModes` 须包含 `'fullscreen'`）、`ping` 心跳探测与 `doubao/pageVisibility` 显隐模拟，可直接验证首屏就绪、心跳应答与显隐订阅。宿主切换工作台时 iframe 常驻内存（Keep-Alive，切回不重跑 `DOMContentLoaded` / `load`），页面应监听 `ui/notifications/host-context-changed` 并按需通过[页面显隐扩展](../mcp/apps/runtime.md#页面显隐扩展)订阅 `visit`/`leave`。

### 随包静态资源约束

线上发布后，宿主按[运行时资源解析规则](runtime.md#首页加载与上下文)为包内每个文件分配独立的带签名 CDN URL，并移除 `<base>` 标签。宿主会**重写 HTML 标记层的相对路径**（`src`、`href`、`srcset`、`poster`、`data`、内联 `style` 属性及 `<style>` 标签内的 `url()`/`@import`），并**根据 `web.files` 自动向 `<head>` 注入 `<script type="importmap">`** 覆盖无 query 参数的包内 `.js`/`.mjs` 模块；但**不会重写 `fetch()`、动态插入的非 JS 标签、带 query 的模块路径或外部 `.css` 文件内部的相对路径**。

| 写法 | 线上表现 | 替代做法 |
| --- | --- | --- |
| HTML 标签相对属性（`<script src="./home.js">`、`<link rel="stylesheet" href="./app.css">`、`<img src="./logo.png">`）与内联 `<style>` 相对 `url()` | **支持**（宿主自动签上 CDN 签名） | 推荐直接使用 |
| 包内 `.js`/`.mjs` 间不带 query 的原生 ESM `import` / `export ... from` / `import('./chunk.js')` | **支持**（宿主自动生成 `importmap` 映射） | 模块路径不要拼 `?query`；需要减少请求数时可打包为单文件（`esbuild --bundle --format=iife` 或 Vite `inlineDynamicImports: true`） |
| JS 内的相对 `fetch('./data.json')`、`new URL('./a.png', import.meta.url)` 或动态插入未在 HTML 声明的非 JS 相对资源 | **不支持**（缺文件签名，线上必然 403） | 静态数据打包进 JS 或放入 HTML `<script type="application/json">` 读取；动态数据改走 MCP 工具或声明了 `csp.connectDomains` 的 HTTPS 接口 |
| 外部 `.css` 文件内的相对 `url('./...')`、`@import './...'` | **不支持**（线上必然 403） | 移入 HTML 内联 `<style>`、在 HTML 中用多个 `<link rel="stylesheet">` 分别引入，或由构建工具内联为 `data:` URL |
| 站点根路径（`/assets/...`）或依赖 `<base href>` | **不支持**（`<base>` 会被移除，根路径无法解析） | 统一改为相对当前 HTML 的路径（如 `./assets/...`） |
| HTML 静态引用了不存在的随包文件（如 `<link rel="icon" href="./favicon.ico">`），或入口用 `.htm`、路径含 `%`/`:` | **整页加载失败**（宿主预写 URL 时直接抛错中止，而非单个资源 404） | 清理无效标签并确保 HTML 引用的每个相对文件都存在；入口必须为 `.html`，包内文件名禁含 `%`、`:`、`\`、`?`、`#` |

> 本地模拟器（`dbx dev`）与真机本地预览（`dbx dev --client`）的静态包模式均已按真实宿主规则放行无 query 的包内 `.js`/`.mjs` 模块、拦截相对 `fetch()` / 外部 CSS 相对引用 / 未在 HTML 声明的非 JS 相对请求（返回 403），并对 HTML 静态引用的缺失随包文件输出 `[真机资源缺失]` 错误告警（本地仍会继续渲染以便排查其他问题，但真实线上宿主会直接中止整页加载）；使用 `--url` 反代本地前端开发服务时不受此拦截，但最终打包产物仍须遵守上述约束。

### 沙箱运行时限制

真实豆包宿主在 `sandbox="allow-scripts allow-forms"`（无 `allow-same-origin`、`allow-modals`、`allow-popups`、`allow-top-navigation`、`allow-downloads`）及严格 CSP（无 `'unsafe-eval'`、`form-action 'none'`、`connect-src` 无 `'self'`）下运行 `takeover` 页面，`dbx dev` 本地模拟器已同步校验以下约束：

| 类别 | 禁用 API / 行为 | 真机表现 | 替代做法 |
| --- | --- | --- | --- |
| **同源存储与路由** | `localStorage`、`sessionStorage`、`document.cookie`、`indexedDB`、`history.pushState` / `replaceState` 改路径、`caches` / Service Worker | `localStorage` / `sessionStorage` 仅当前页面内存有效（刷新清空）；`document.cookie` 恒为空且不持久化；`indexedDB`、`caches` 与跨路径 `pushState`/`replaceState` 抛 `SecurityError` | 持久化数据通过 MCP 工具保存；前端路由使用 Hash 或内存状态 |
| **原生弹窗与跳转** | `window.alert` / `confirm` / `prompt`、`window.open` / `<a target="_blank">`、`a[download]`、`<form>` 默认提交 | 弹窗静默无效，外链/下载/表单提交被浏览器拦截 | 页面内自绘 Modal/Toast；外链改用 `ui/open-link`（仅允许 `https://` / `doubao://`，Web 新标签页打开，豆包工作 PC 在当前会话右侧工作区以浏览器标签页打开）；表单 `event.preventDefault()`；下载用 `ui/download-file`（每次 1–10 文件、单文件 ≤ 25 MiB） |
| **RPC 协议与限流** | `ui/message` 非 `role: 'user'` 或 2 秒内连发；`ui/update-model-context` 含 `audio` / 超 10 次每秒 / `structuredContent` 超 32,000 字符或 8 层；多 MCP 时调标准 `tools/call` | 宿主返回 `InvalidParams`、限流拒绝，或多 MCP 下报错要求指定 server key | 遵守 `ui/message`（2s/次、≤ 20 块、≤ 20,000 字）与 `ui/update-model-context`（10 次/秒、禁 `audio`）上限；多 MCP 服务一律使用 `doubao/callServerTool` 并显式传 `server` |
| **动态代码执行** | `eval()`、`new Function()`、`setTimeout("code")`、未预编译的运行时模板引擎、动态 WASM 编译 | CSP 拦截报错 | 构建期预编译，避免依赖运行时 `eval`/`new Function` |
| **权限、域名与体积** | `camera`/`microphone`/`geolocation`；`http://` CSP 域名；首页 HTML > 10 MiB | 宿主默认仅开放 `clipboardWrite`（须在 `html.permissions` 显式声明）；非 HTTPS 域名被忽略；超 10 MiB 拒载 | 外网全部使用 HTTPS/WSS 并写入 `html.csp`；控制首页 HTML 体积 ≤ 10 MiB |

## 常见坑

- **`takeover` 随包首页（含纯静态页）漏做宿主握手会卡死加载页**：首屏调用 `app.connect()` 完成握手并应答宿主 `ping`。本地模拟器（`dbx dev`）与真机均会拦截未握手页面，见[宿主初始化握手（必填）](#宿主初始化握手必填)。
- **随包 HTML 缺失任意相对引用文件会直接导致整页加载失败**：除了禁止相对 `fetch()`、带 query 的模块导入和外部 CSS 相对路径（线上必 403），HTML 里哪怕只多写了一个不存在的 `<link rel="icon" href="./favicon.ico">` 或 `<img src="./missing.png">`，真机宿主也会中止整页加载，见[随包静态资源约束](#随包静态资源约束)。
- **禁止依赖浏览器持久化存储、`history.pushState` 与原生弹窗**：`localStorage` / `sessionStorage` 仅内存有效（不持久化），`document.cookie` 恒为空，`indexedDB` 与跨路径 `pushState` 抛 `SecurityError`，原生弹窗静默失效，见[沙箱运行时限制](#沙箱运行时限制)。
- **复用已有能力**：通过 `preinstall-resources.json` 预装 Skill 或插件，或通过 `mcp.json` 接入远程 MCP，见[工程结构](#工程结构)。
- **`nav.rail`、`settings.more-menu` 是完整 JSON 键**：直接写在 `reconfig` 第一层，不要拆成嵌套对象，见[工作台作者配置](#工作台作者配置)。
- **预装填写资源 ID，拉取源码使用工程 ID**。预装填写 `dbx workbench resource search` 返回的 `id`，推荐位按 `type + id` 匹配 `preinstall-resources.json`。拉取源码请使用 `dbx list` 获取工程 ID，见[预装资源声明](#预装资源声明)。
- **`appearance` 须写在顶层且字段名区分大小写**：与 `reconfig` 同级，键名固定为 `themeId` 和 `codeThemeId`（非 `theme` / `codeTheme` 或 `themeID` / `codeThemeID`），见[工作台外观](#工作台外观)。
- **工作台图标与详情页预览图路径基准不同**：`com.doubao/workbench/manifest.json` 内图标路径相对 `com.doubao/workbench/`（如 `assets/welcome.png`），不要写 `./`；根 `plugin.json` 中的 `icon`、`chatIcon` 和 `banner.images` 路径均须以 `./` 开头并相对插件根目录（如 `./com.doubao/assets/home.png`），见[工作台作者配置](#工作台作者配置)和[工作台详情页预览图](../package/plugin-json.md#工作台详情页预览图)。
- **预装插件与声明侧栏导航是两项独立配置**：侧栏 `mcp-tool` 目标工具还须接受 `{}`、声明 `global` 入口并关联支持 `fullscreen` 的 UI Resource，见[工作台的 MCP 服务](#工作台的-mcp-服务)。
