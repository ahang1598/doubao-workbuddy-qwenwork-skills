# 业务 Skill

插件随包提供的业务 Skill 放在 `skills/`，描述用户可以完成的任务和工具用法。开发 Agent 自己使用的指引放在 `.agents/skills/`。

## 文件位置与最小示例

固定为 `skills/<name>/SKILL.md`，必须是 `skills/` 的直接子目录。以下内容保存为 `skills/product-search/SKILL.md`：

```markdown
---
name: product-search
description: 用户希望按关键词搜索商品、查看规格或价格时，调用 shopping 服务的 search_products 工具。
metadata:
  display_name: 商品搜索
  display_description: 根据关键词搜索商品，查看名称、规格和价格。
---

# 商品搜索

按 search_products 的实际 inputSchema 组织参数并调用；依据工具结果展示商品，无结果或失败时说明原因。

## 执行边界

- 缺少必需文件或路径不存在时，告知用户并请其补充。不扫描 `~/Downloads`、`~/Desktop` 等目录，不跨设备查找。
- 缺少必需参数（如商品关键词、城市）时先问用户，不按定位或历史信息猜测。
- 连接器或 MCP 未授权、缺凭据时，引导用户授权或配置。不改用本机命令行，不误报“工具未上线”。
```

示例服务和工具名须替换为实际值；添加远程服务时同时维护 [MCP 配置](mcp-json.md) 和 [展示信息](plugin-json.md#展示字段)。

## Frontmatter 字段

| 字段 | 类型 | 必填 | 约束与取值来源 |
| --- | --- | --- | --- |
| `name` | string | 是 | 1～64 字符，小写字母、数字和连字符；首尾不为连字符、不含 `--`，与目录名一致 |
| `description` | string | 是 | 非空，最多 300 字符；说明适用任务，供 Agent 选择能力 |
| `metadata` | 字符串映射 | 是 | 所有值均为字符串 |
| `metadata.display_name` | string | 是 | 非空，最多 128 字符，面向用户的名称 |
| `metadata.display_description` | string | 是 | 非空，最多 1024 字符，面向用户的简介 |
| `metadata.icon` | string | 否 | 以 `./` 开头，相对当前 Skill 目录；格式见 [图标要求](../../../cli/release.md#上传物料与图标) |

运行时图标缺失或不可用时，依次使用 Plugin 图标、客户端默认图标。导入包缺少展示文案时，名称和简介分别回退到标准 `name`、`description`；回退不改变任务识别、执行说明或发布必填要求。

## 文件级与关联约束

- YAML 同一映射内不允许重复键，包括 `metadata`。
- 商店或企业正式发布时，Skill 名称须在对应发布范围内唯一；`dbx dev` 安装开发包时由服务端派生隔离名称，源包名称保持不变。个人插件以平台保存时的重名校验为准。Plugin 名称可含点号，Skill 名称不可。
- 正文只补充完成任务需要的输入、工具或命令、结果解释与失败处理；MCP 参数以实际 `tools/list.inputSchema` 为准。
- **运行时执行边界**。业务 Skill 正文须包含[示例](#文件位置与最小示例)中的三条执行边界。缺少前置状态时先向用户确认，不编造开局或代走回合。工作台无随包 Skill 时，将适用规则写入 `com.doubao/workbench/manifest.json` 的 `additionalContext`。
- 资料、脚本和模板按需放入 `references/`、`scripts/`、`assets/`，从正文链接并说明何时读取；引用和交付规则见 [路径与打包](../../../cli/project.md#路径与打包)。

## 修改与验证

调整名称或描述后，用一句未点名技能的用户请求验证是否选中。存在容易混淆的能力时，再用一句应由对方处理的请求检查是否误选。

在目标宿主实际加载业务 Skill 和所需资料，用本项目业务样例核对规则应用与输出。包内脚本从自身目录引用资料，使用演示数据或临时目录自测，不预设用户真实数据目录。

App Web 模拟器只读取 `SKILL.md` 正文，不加载附件；需要附件或脚本的完整任务应在支持它们的目标宿主验证。
