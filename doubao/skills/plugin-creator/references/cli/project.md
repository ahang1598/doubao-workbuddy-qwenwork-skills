# 项目配置与目录结构

按[所选能力](../../SKILL.md#选择能力)创建所需文件。根目录的 `project.json` 记录发布类型、资源类型和已关联工程的 ID，打包时会排除该文件；`plugin.json` 是各类工程的根清单，声明插件身份、展示信息和扩展能力。

## 项目目录结构

### 标准协议插件与豆包小程序插件

```text
my-plugin/
├── project.json                     # 工程配置，关联后含 resourceId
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
│   │   └── contract-review.json     # 已有工作伙伴引用
│   └── app/                         # 可选：豆包小程序插件前端工程
│       ├── manifest.yaml           # 识别豆包小程序插件的固定入口
│       ├── package.json            # 前端依赖；随包提供包管理器锁文件
│       ├── tools.json              # 使用端工具时提供
│       ├── business-templates.yaml # 可选：业务模板
│       └── src/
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
| `com.doubao/agents/*.json` | [工作伙伴引用](../protocols/doubao/package/managed-agents.md) |
| `com.doubao/app/` | 豆包小程序插件项目与配置见 [项目与配置](../app/app-development.md#项目与配置)（仅在 `dbx init <name> --app` 或已有豆包小程序插件工程运行 `dbx skills` 后生成于 `.agents/skills/doubao-plugin-app/`；若宿主已提供该文档链接则直接查阅） |
| `com.doubao/workbench/` | 工作台包配置见 [工作台包协议](../protocols/doubao/workbench/configuration.md) |

## 查询与首次拉取已有项目

空目录可用 `dbx list` 查询本人创建的插件或工作台，返回的 `id` 可直接用于 `dbx pull`。

```sh
dbx list --source enterprise --type plugin --json
dbx list --source personal --type workbench --json
dbx workbench recent --json             # 查询最近使用的工作台
```

> 仅个人工作台可直接使用最近列表中的 ID 拉取。商店和企业工作台须使用平台工程 ID，且当前账号须有开发权限。本人创建的工程可用 `dbx list --source store|enterprise --type workbench` 定位。

拿到 ID 后，在空目录运行 `dbx pull`。拉取不依赖 Git，成功后会写入 `project.json`，将本地目录关联到原工程。

- **商店 / 企业工程**：交互终端支持选择版本，无已发布版本时可确认改用 `--draft` 重试。
- **个人插件 / 个人工作台**：取 `plugin_id` / `workbench_id`，支持空目录拉取及后续增量同步。已关联工程可用 `dbx config list` 查看 `resourceId`。[工程 ID 的来源](../protocols/doubao/package/plugin-json.md#工程-id)

空目录允许仅有 `.git`、`README.md`、`project.json` 等常见 Git/系统/IDE 白名单项；CLI 默认拒绝含其他文件且未识别到工程的目录，遇到失败优先在**已有工程之外**另建空目录拉取副本。

- 已有工程的子目录含白名单外文件或传 `--rebind` 时，CLI 向上作用于父工程根（仅首次拉取且无 `--rebind`、子目录仅含白名单项时留在子目录）。执行 `--force` 或 `--rebind` 前须核对实际目标目录、工程 ID 与下载权限，仅在用户明确同意覆盖该目录后才加 `--force`。

拉取后的工程如需本地开发指引链接，在根目录运行 `dbx skills` 恢复 `.agents/skills/`。个人资源的后续同步、冲突合并与切换绑定见[个人资源](release.md#个人资源)。

## 续做与恢复

当前会话没有工程路径时，用项目名或上次改动查找可用的记忆和历史会话。用工程清单或上次交付记录核对目标，沿用已绑定的 ID 和发布类型。本地目录丢失时，按[查询与首次拉取已有项目](#查询与首次拉取已有项目)恢复源码。仍找不到原工程时，请用户指定。

跨阶段续做时，在插件包外记录必要的项目路径与身份、目标与授权、版本或部署回执、验证结果、有效入口、进程句柄和下一步，不记录凭据、设备码或授权码。恢复先核实原文件、远端状态和存活会话，复用有效结果；只停止本任务启动且不再需要的进程。

按首个失败环节排查，每次重试应有对应修正或新证据。远端结果未知时先查询原任务或平台状态，不重复创建、上传或提审。恢复授权后回到原工程、服务和业务参数验证，不因失败改变产品目标。

## 创建项目

| 工程形态 | 创建命令 |
| --- | --- |
| 标准协议插件（含 MCP Apps） | `dbx init <name> --source <personal\|store\|enterprise>` |
| 工作台 | [确认首页形态](../../SKILL.md#开发前确认)后运行 `dbx init <name> --workbench --source <personal\|enterprise>` |
| 豆包小程序插件 | `dbx init <name> --app` |

在目标工程的父目录运行命令。中文展示名称写入[根清单](../protocols/doubao/package/plugin-json.md#展示字段)。交互终端可直接运行 `dbx init` 并按提示选择。

### 确定发布类型

沿用用户已选的使用范围；向用户确认时用“仅自己用 / 给公司同事用 / 公开上架”等业务语言，不直接暴露 `--source` 参数名。“团队工作台”只描述用途，范围仍未定时先确认。新建工作台支持个人自用和企业专属。已有商店工作台沿用原发布域。

| 发布域（`--source`） | 使用对象与核心限制 | 调试、保存与拉取 | 提审、查版本与卸载 |
| --- | --- | --- | --- |
| **个人自用**（`personal`） | 仅本人账号可用，保存即生效、免审核；**后续不能直接分享或转为企业/商店工程** | 工作台优先用 `dbx dev` 本地模拟器预览（不支持 `dbx preview` 测试版），按[两档授权规则](../../SKILL.md#开发前确认)用 `dbx upload` 保存并试用；支持 `dbx pull`（不支持 `--draft`） | 支持 `dbx status`；不支持 `preview`、`audit`、`cancel-audit`、`versions`、`uninstall` |
| **企业专属**（`enterprise`） | 本企业内按指定范围使用；可先自己调试试用，再按需开放给同事 | `dbx dev` 本地调试、`dbx preview` 上传测试版、`dbx upload` 保存草稿和版本；空目录支持首次 `dbx pull`（可加 `--draft`） | 支持 `status`、`versions`、`audit`、`cancel-audit`、`uninstall` |
| **商店发布**（`store`） | 提审上架后供所有豆包用户获取；豆包小程序插件仅支持此项，不支持新建工作台 | `dbx dev` 本地调试、`dbx preview` 上传测试版、`dbx upload` 保存草稿和版本；空目录支持首次 `dbx pull`（可加 `--draft`） | 支持 `status`、`versions`、`audit`、`cancel-audit`、`uninstall` |

- **豆包小程序插件**。本人试用可直接使用商店测试草稿。若明确要求个人或企业发布域，确认优先保留插件形态还是发布范围。优先保留范围时可改用标准协议插件和 MCP Apps。
- **账号与权限**：用 `dbx auth status` 核对账号。未登录也可在本地创建个人或商店工程；企业账号有创建权限或受租户发布管控时，可初始化企业专属标准协议插件或工作台并在自己的账号调试。CLI 拒绝创建时转达原因，保留用户选定的范围。工作台可预装的企业资源见[资源来源](../protocols/doubao/workbench/configuration.md#资源来源枚举)。
- **已有工程**：用 `dbx config list` 查看本地配置，后续命令均沿用已有发布域（覆盖已有目录拉取须先获用户明确同意再加 `--force`）。无法确认发布域时，交互终端按提示选择，脚本显式传入确认的 `--source`。已绑定的商店和企业工程须与平台主体类型一致。

### 本地开发指引

业务 Skill 放在 `skills/<name>/SKILL.md`。本地开发指引在 `.agents/skills/`，链接缺失时运行 `dbx skills` 恢复。

## 路径与打包

| 资源引用 | 路径基准与写法 |
| --- | --- |
| Plugin、MCP 图标 | 相对插件根目录，以 `./` 开头 |
| Skill 图标和正文资源 | 相对当前 Skill 目录；图标路径以 `./` 开头 |
| 工作台 Manifest 资源 | 相对 `com.doubao/workbench/`，详见 [工作台作者配置](../protocols/doubao/workbench/configuration.md#工作台作者配置) |

包内引用须指向各自目录中的实际文件，CLI 不打包软链接。工作台首页可随包上传 HTML 和静态资源。远程 MCP 服务和通过 URL 加载的页面单独部署。

CLI 仅自动过滤内置的本地配置与 AI 指引（如 `project.json`、`.dbx/`、`.agents/`）、常见依赖/环境文件（`.git/`、`node_modules/`、`.env` 与 `.env.*`）及豆包小程序插件构建缓存，不读取 `.gitignore`；其他放在工程内的开发目录、构建产物或临时文件（如 `server/`、`docs/`、`dist/`、`models.json`、`.envrc`）都会随包上传。Skill 运行文件放在自身 `references/`、`scripts/` 或 `assets/`，不要放在根目录开发文档、`node_modules`、生成目录或另一个独立 Plugin 中；`dbx dev --plugin` 与 `dbx preview` 安装到当前账号的开发包也排除 `com.doubao/app/` 目录。

维护记录、临时文件和秘密凭据放在目标 Plugin 外。上传限额见 [版本交付与审核](release.md#上传物料与图标)。
