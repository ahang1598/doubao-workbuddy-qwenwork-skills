# 项目配置与目录结构

按[所选能力](../../SKILL.md#选择能力)创建所需文件。根目录的 `project.json` 记录发布类型、资源类型及各发布域的绑定信息，打包时会排除该文件；`plugin.json` 是各类工程的根清单，声明插件身份、展示信息和扩展能力。

## 项目目录结构

### 标准协议插件与豆包小程序插件

```text
my-plugin/
├── project.json                     # 工程配置，关联后记录各发布域的工程 ID
├── plugin.json                      # 必需：根清单
├── mcp.json                         # 可选：远程 MCP 连接
├── skills/                          # 可选：业务 Skill
│   └── my-skill/
│       ├── SKILL.md                 # 声明该 Skill 时必需
│       ├── references/              # 可选：按需读取的资料
│       ├── scripts/                 # 可选：执行脚本
│       └── assets/                  # 可选：图标、模板等资源
├── com.doubao/                       # 可选：豆包扩展
│   ├── assets/                      # 推荐：Plugin、MCP 图标
│   ├── auth/
│   │   └── shopping.json            # 同名 MCP 服务的静态凭据声明
│   ├── cli.json                     # CLI 连接器
│   ├── agents/
│   │   └── contract-review.json     # 已有 Managed Agents 引用
│   └── app/                         # 可选：豆包小程序插件前端工程（须用 dbx init --app 创建）
│       ├── manifest.yaml           # 识别豆包小程序插件的固定入口
│       ├── package.json            # 前端依赖；随包提供包管理器锁文件
│       ├── tools.json              # 使用端工具时提供
│       ├── business-templates.yaml # 可选：业务模板
│       └── src/
│           ├── app.ts               # 可选：应用入口（需配置生命周期时提供，省略时自动使用默认空入口）
│           ├── app.config.ts        # 页面、卡片和端工具入口
│           ├── pages/
│           ├── widgets/
│           └── tools/
├── .agents/skills/                  # 本地开发指引，不上传
│   ├── doubao-plugin-creator/
│   └── doubao-plugin-app/           # 含豆包小程序插件时提供
├── AGENTS.md                        # 本地开发入口，不上传
└── DESIGN.md                        # 本地 UI 设计契约，不上传
```

普通 MCP Apps 的界面由远端 MCP 资源或声明的 URL 提供，MCP Events 由服务运行时声明，两者均无需新增包内清单。

完整配置组合见 [TODO 示例](../../examples/todo-plugin.md)，展示根清单、MCP 连接与业务 Skill 的对应关系。

## 文件协议索引

下列协议说明豆包的字段和实现边界，并链接继承的上游标准。字段定义中的字符串长度按 Unicode 码点计数，“非空”排除纯空白字符串。使用可选能力时核对目标宿主支持情况。

| 配置位置 | 内容与指引 |
| --- | --- |
| `plugin.json` | [身份、展示信息、商店可见平台、合规声明](../protocols/doubao/package/plugin-json.md) |
| `skills/<name>/SKILL.md` | [业务 Skill 与资源](../protocols/doubao/package/business-skills.md) |
| `mcp.json` | [远程服务的连接配置](../protocols/doubao/package/mcp-json.md) |
| MCP 服务端声明 | [Profile 与资源搜索](../protocols/doubao/mcp/profile-and-resource-search.md)、[MCP Apps 界面](../protocols/doubao/mcp/apps/integration.md)、[MCP Events](../protocols/doubao/mcp/events.md) |
| `com.doubao/auth/<服务键>.json` | [MCP 静态凭据与 OAuth](../protocols/doubao/mcp/auth.md) |
| `com.doubao/cli.json` | [业务 CLI 连接器](../protocols/doubao/package/cli-connectors.md) |
| `com.doubao/agents/*.json` | [Managed Agents 引用](../protocols/doubao/package/managed-agents.md) |
| `com.doubao/app/` | 豆包小程序插件项目与配置见 [项目与配置](../app/app-development.md#项目与配置)（仅在 `dbx init <name> --app` 或已有豆包小程序插件工程运行 `dbx skills` 后生成于 `.agents/skills/doubao-plugin-app/`；若宿主已提供该文档链接则直接查阅） |
| `com.doubao/workbench/` | 工作台包配置见 [工作台包协议](../protocols/doubao/workbench/configuration.md) |

## 查询与首次拉取已有项目

空目录可用 `dbx list` 查询本人创建的插件或工作台，返回的 `id` 可直接用于 `dbx pull`。

```sh
dbx list --source enterprise --type plugin --json
dbx list --source personal --type workbench --json
dbx workbench recent --json             # 查询最近使用的工作台
```

> `dbx workbench recent` 返回运行时 ID，仅个人工作台可直接用它拉取。商店或企业工作台须有开发权限，并使用对应发布域的工程 ID，例如用 `dbx list --source enterprise --type workbench --json` 查询本人创建的企业工作台。

首次拉取前核对工程 ID、形态和发布域，在**已有工程之外的空目录**运行 `dbx pull`，用法见 `dbx pull -h`。拉取不依赖 Git，成功后会写入 `project.json`，将本地目录关联到原工程。

- **商店 / 企业工程**：交互终端支持选择版本，无已发布版本时可确认改用 `--draft` 重试。
- **个人插件 / 个人工作台**：取 `plugin_id` / `workbench_id`，支持空目录拉取及后续增量同步。已关联工程可用 `dbx config list --json` 查看绑定 ID，详见[工程 ID](../protocols/doubao/package/plugin-json.md#工程-id)。

强制覆盖或切换绑定前，核对工程根目录、发布域、资源形态、工程 ID 和下载权限，取得用户对本次操作的明确授权后在工程根目录执行。切换商店或企业工程、发布域或资源形态时，另选空目录拉取。

拉取后的工程如需本地开发指引链接，在根目录运行 `dbx skills` 恢复 `.agents/skills/`。个人资源的后续同步、冲突合并与切换绑定见[个人资源](release.md#个人资源)。

## 续做与恢复

当前会话没有工程路径时，用项目名或上次改动查找可用的记忆和历史会话。用工程清单或上次交付记录核对目标，沿用已绑定的 ID 和发布类型。本地目录丢失时，按[查询与首次拉取已有项目](#查询与首次拉取已有项目)恢复源码。仍找不到原工程时，请用户指定。

跨阶段续做时，在插件包外记录必要的项目路径与身份、目标与授权、版本或部署回执、验证结果、有效入口、进程句柄和下一步，不记录凭据、设备码或授权码。恢复先核实原文件、远端状态和存活会话，复用有效结果；只停止本任务启动且不再需要的进程。

按首个失败环节排查，每次重试应有对应修正或新证据。远端结果未知时先查询原任务或平台状态，不重复创建、上传或提审。恢复授权后回到原工程、服务和业务参数验证，不因失败改变产品目标。

## 创建项目

| 工程形态 | 创建命令 |
| --- | --- |
| 标准协议插件（含 MCP Apps） | `dbx init <name>` |
| 工作台 | [确认首页形态](../../SKILL.md#开发前确认)后运行 `dbx init <name> --workbench` |
| 豆包小程序插件 | `dbx init <name> --app` |

在目标工程的父目录运行命令。中文展示名称写入[根清单](../protocols/doubao/package/plugin-json.md#展示字段)。交互终端可直接运行 `dbx init` 并按提示选择。

### 确定发布类型

标准协议插件和工作台默认创建个人工程，无需询问受众或登录。豆包小程序插件是独立工程且仅支持商店，需用 `dbx init <name> --app` 单独创建（不能复用个人工程的商店绑定）。

**上传时确定发布域**。按用户已授权的用途显式指定 `--source`。个人工程只说“上传”时默认个人试用，不沿用上次上传的发布域。上传、提审、扩大可见范围分开确认。

**分享与协作**。同事各自试用或修改时，分享个人副本，副本改动不会回写原工程。需要统一使用同一版本时，分享已发布的企业版或商店版。尚未发布时先确认发布意图。“团队工作台”只描述用途，意图不明确时用业务语言确认。共同编辑需另行核实工程协作权限，分享链接或扩大可见范围不会授予编辑权。

| 用途 | 上传命令 | 说明 |
| --- | --- | --- |
| 个人试用 | `dbx upload --source personal` | 保存即生效、免提审。用 `dbx status` 查状态、`dbx pull` 同步 |
| 在公司内发布 | `dbx upload --source enterprise` | 保存企业草稿和版本（首次默认仅本人）；查状态/版本/提审/撤审须加 `--source enterprise` |
| 公开上架 | `dbx upload --source store` | 保存商店草稿和版本（新建工作台不支持）；查状态/版本/提审/撤审须加 `--source store` |

- **个人工程**可跳过个人试用，直接上传当前目录完整工程，各发布域独立保存版本，详见[上传与预览](release.md#上传与预览)。调试仍按个人工程规则，`dbx preview` 和 `dbx uninstall` 仅用于既有商店或企业工程（含历史商店工作台）。
- **豆包小程序插件**。本人试用可直接使用商店测试草稿。若明确要求个人或企业发布域，确认优先保留插件形态还是发布范围。优先保留范围时可改用标准协议插件和 MCP Apps。
- **已有工程**用 `dbx config list --json` 核对发布域和工程 ID；商店或企业工程只能上传到原发布域，来源不明的旧工程先核实原发布域，避免误建。
- **权限与预装**：遇企业权限限制时用 `dbx auth status` 核对账号并转达平台提示，不擅自改用其他发布域；工作台可预装的企业资源见[资源来源](../protocols/doubao/workbench/configuration.md#资源来源枚举)。

### 本地开发指引

插件的业务 Skill 放在 `skills/<name>/SKILL.md`。本地开发指引在 `.agents/skills/`，链接缺失时运行 `dbx skills` 恢复。

## 数据可见范围

随包配置、业务 Skill、附件和静态页面会随工程分发，后续安装者可能看到或共用其中的内容。即使先做个人版，也不要把个人资料写进这些文件。示例使用虚构数据。

- 仅本次使用的记录由用户在使用时提供。需要跨会话保存时，用安装用户的身份读写隔离存储，先核对实际读写权限。存储不可用时说明限制，按需提供由用户自行保管的文件或可复制文本。
- 需要多人共享时，先确认共享对象和字段，按实际权限控制读写。交付时说明数据存在哪里、谁能看到、能否长期保存。

## 路径与打包

| 资源引用 | 路径基准与写法 |
| --- | --- |
| Plugin、MCP 图标 | 相对插件根目录，以 `./` 开头 |
| Skill 图标和正文资源 | 相对当前 Skill 目录；图标路径以 `./` 开头 |
| 工作台 Manifest 资源 | 相对 `com.doubao/workbench/`，详见 [工作台作者配置](../protocols/doubao/workbench/configuration.md#工作台作者配置) |

包内引用须指向各自目录中的实际文件，CLI 不打包软链接。工作台首页可随包上传 HTML 和静态资源。远程 MCP 服务和通过 URL 加载的页面单独部署。

CLI 仅自动过滤内置的本地配置与 AI 指引（如 `project.json`、`.dbx/`、`.agents/`）、常见依赖/环境文件（`.git/`、`node_modules/`、`.env` 与 `.env.*`）及豆包小程序插件构建缓存，不读取 `.gitignore`；其他放在工程内的开发目录、构建产物或临时文件（如 `server/`、`docs/`、`dist/`、`models.json`、`.envrc`）都会随包上传。Skill 运行文件放在自身 `references/`、`scripts/` 或 `assets/`，不要放在根目录开发文档、`node_modules`、生成目录或另一个独立 Plugin 中；`dbx dev --plugin` 与 `dbx preview` 安装到当前账号的开发包也排除 `com.doubao/app/` 目录。

维护记录、临时文件和秘密凭据放在目标 Plugin 外。上传限额见 [版本交付与审核](release.md#上传物料与图标)。
