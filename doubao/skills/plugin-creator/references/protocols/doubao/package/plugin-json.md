# 根清单：plugin.json

`plugin.json` 记录插件或工作台的身份、展示信息和扩展。修改已有文件时按字段合并，保留已有身份和其他能力配置。

## 文件位置与最小示例

固定为插件根目录的 `plugin.json`，内容为 JSON 对象：

```json
{
  "name": "my-plugin",
  "description": "根据关键词搜索商品"
}
```

这是根清单的最小示例；业务能力由 [目录索引](../../../cli/project.md#文件协议索引) 中的对应文件声明。

## 根字段

| 字段 | 类型 | 必填 | 约束与取值来源 |
| --- | --- | --- | --- |
| `$schema` | string | 否 | 可引用 `https://agent-plugins.org/schemas/1.0.0/plugin.schema.json`；该通用 schema 不包含全部平台字段 |
| `name` | string | 是 | 稳定包标识，1～64 字符；小写字母、数字、点号或连字符，首尾为字母或数字，不含连续 `--` 或 `..` |
| `id` | string | 否 | 开放平台的 `ability_id`。商店和企业工程保存草稿后由 CLI 回填。ActionHub 的 PluginID 和应用的 `app_key` 各自独立 |
| `publicationType` | string | 否 | 旧版 CLI 的发布类型字段。当前 CLI 优先读取工程根目录的 `project.json` |
| `version` | string | 否 | 作者包版本，提供时须与发布提交一致。商店和企业工程可用 `dbx upload --version x.y.z` 覆盖上传包内的版本，本地字段保留原值；个人工程由平台分配版本，上传不传 `--version` |
| `description` | string | 否 | 插件用途，最多 300 字符；与展示简介分开处理。关联需授权 MCP 服务时，未授权阶段模型依据插件描述判断是否触发[对话内主动授权](../mcp/auth.md#对话内主动授权与工具级增量授权)，须写清插件能做什么及何时使用 |
| `extensions` | object | 按能力 | 每个扩展命名空间的值为对象；豆包字段放在 `extensions["com.doubao"]` |

## 工程 ID

已关联工程可用 `dbx config list` 查看工程 ID。根目录的 `project.json.resourceId` 按工程类型取值。

| 工程类型 | `resourceId` 的来源 | 如何使用 `plugin.json.id` |
| --- | --- | --- |
| 个人插件 | 个人插件接口的 `plugin_id` | 保留已有值，拉取和上传使用个人插件 ID |
| 个人工作台 | 个人工作台接口的 `workbench_id` | 保留已有值，拉取和上传使用个人工作台 ID |
| 商店或企业工程 | 开放平台的 `ability_id` | 两个字段保存同一个值。旧工程只有 `plugin.json.id` 时，CLI 直接沿用，无需手工迁移 |

修改展示名称时保留 `name`。定位开放平台主体时，有 `id` 就优先按 ID 查找，否则按名称和发布类型查找。已有 ID 的商店和企业工程须与平台主体类型一致；若旧工作台缺少类型，按平台记录选择或用 `--source store|enterprise` 指定。各调试目标何时查询草稿见[启动调试](../../../cli/development.md#启动调试)。

根清单不用于改写各能力的固定文件位置，也不自行增加协议未定义的顶层字段。

## 展示字段

以下字段均位于 `extensions["com.doubao"]`：

| 字段 | 类型 | 必填 | 约束与缺省行为 |
| --- | --- | --- | --- |
| `displayName` | 多语言对象 | 否 | 每值最多 128 字符；缺省使用根 `name` |
| `displayDescription` | 多语言对象 | 否 | 每值最多 1024 字符；缺省使用根 `description`，根简介也缺失时不展示。建议写清功能边界与典型场景，便于商店检索与未授权时的模型路由触发 |
| `icon` | string | 豆包小程序插件有条件必填 | `./` 开头的相对包根路径，豆包小程序插件首次创建时必填；缺省使用客户端默认图标，格式、尺寸、大小及透明角规则见 [图标要求](../../../cli/release.md#上传物料与图标) |
| `chatIcon` | string | 否 | 对话图标路径；缺省复用 `icon`，无可用主图标时使用客户端默认图标 |
| `banner.images` | string[] | 否 | 商店与企业工作台详情页顶部预览图路径数组（`./` 开头、相对包根，PNG / JPEG），见[工作台详情页预览图](#工作台详情页预览图) |
| `mcpServers.<服务键>.displayName` | 多语言对象 | 插件必填，工作台可选 | 每值最多 128 字符；服务键来自 `mcp.json` |
| `mcpServers.<服务键>.displayDescription` | 多语言对象 | 插件必填，工作台可选 | 每值最多 1024 字符，描述整个服务 |
| `mcpServers.<服务键>.icon` | string | 否 | 相对包根的图标；缺失或不可用时依次回退 Plugin 图标、客户端默认图标 |

多语言对象的键采用 BCP 47 语言标签，如 `zh`、`en`、`zh-Hant` 或 `fr-FR`。值为字符串，每个对象至少有一个非空语言值，长度逐值检查。图标路径规则见[路径与打包](../../../cli/project.md#路径与打包)。用户明确指定了名称、简介等字面文案时，须原样写入对应字段，交付前对照原要求核对，不要自行扩写或改写。

运行时读取缺少展示文案的导入包时，MCP 名称回退到 `mcp.json` 的服务键，缺少简介时不展示，不用某个工具的说明代替。

运行时回退不改变服务键、工具定义或发布必填要求。Skill 的展示规则见 [业务 Skill](business-skills.md#frontmatter-字段)。

例如，为 `mcp.json` 中的 `shopping` 服务添加展示信息：

```json
{
  "extensions": {
    "com.doubao": {
      "displayName": { "zh": "商品助手" },
      "mcpServers": {
        "shopping": {
          "displayName": { "zh": "商品搜索" },
          "displayDescription": { "zh": "按关键词搜索商品" }
        }
      }
    }
  }
}
```

将片段合并到原清单。每条展示配置都使用 `mcp.json` 中的服务键，如 `shopping`。标准协议插件为每个服务填写展示信息，工作台可省略整个展示条目。

## 工作台详情页预览图

商店工作台和企业工作台可在 `extensions["com.doubao"]` 中配置可选对象 `banner`，用于工作台详情页顶部的实景预览图展示：

- **`banner.images`**：配置 `banner` 时须填写非空字符串数组；每项为 `./` 开头的相对插件根目录路径，仅支持 PNG / JPEG，详见[上传物料与图标](../../../cli/release.md#上传物料与图标)。
- **展示与回退**：详情页按数组声明顺序轮播展示；单张图加载失败时自动跳过，未配置或整组不可用时回退默认预览（Overlay 默认预览为居中输入框样式）。预览图随版本保存，并在正式上架后生效。
- **暂未支持的结构**：分主题图组（`light` / `dark`）与多语言图组尚未开放，本期只填写扁平的路径数组。

```json
{
  "extensions": {
    "com.doubao": {
      "banner": {
        "images": ["./com.doubao/assets/home.png", "./com.doubao/assets/tasks.png"]
      }
    }
  }
}
```

## 商店可见平台

`extensions["com.doubao"].pluginVisiblePlatforms` 为可选字符串数组，元素仅允许 `pc`、`web`、`mobile`，区分大小写。例如 `["pc", "web"]`。缺省或 `[]` 表示全平台可见；移动端统一用 `mobile`，不使用 `ios`、`android` 或 `vm`。

该字段仅过滤整包在商店列表、搜索和精选中的展示，不影响已安装列表、按 ID 查询或运行能力。它与 `publicationType`、企业审核的 `--visibility self|tenant` 分别处理，不提供模块级覆盖。

CLI 可保留该字段上传，但不预览商店过滤效果；实际展示需在目标平台验证。

## 商店上架合规声明

以下字段也位于 `extensions["com.doubao"]`，使用开发者提供的实际声明和链接：

| 字段 | 类型 | 必填条件 | 约束与默认值 |
| --- | --- | --- | --- |
| `privacyPolicyUrl` | string | 商店提审必填 | 非空 HTTPS 绝对 URL，无默认值 |
| `isMinorIncluded` | string | 商店提审必填 | 仅 `"true"` 或 `"false"`，无默认值；不得替开发者推断 |
| `specialLicenseUrl` | string | 否 | 提供时为非空 HTTPS 绝对 URL |

缺失声明不阻断上传、调试或创建版本；提审前须补齐。填写 `"true"` 时，隐私政策需说明未成年人个人信息处理规则。

提审流程见[提审当前草稿](../../../cli/release.md#提审当前草稿)。
