---
name: design-rules
description: 查询从数百个视频教程提取的结构化 3D 打印设计规则（760 条，带数值、来源链接与质量标记）。当需要设计参数的经验起点、反例或来源出处时使用；规则是候选建议，不替代任务约束、几何验证或打印实测。
---

# 设计规则库 · 机器可读查询

本技能提供一份结构化设计规则数据，供 Agent 精确检索后引用。规则来自公开的 3D 打印教学视频，经提取与去重，每条带稳定 id、数值、来源链接与质量标记。

## 定位与边界（先读）

- **规则是候选建议，不是验收标准。** 数值是经验起点，必须让位于用户的明确尺寸/公差、本次几何实测、目标切片器与实际打印验证。不得因规则存在就擅自放宽或收紧用户约束。
- **数据集只含设计者视角规则**，排除打印机操作建议。它不覆盖 B-rep、STEP 或工程特征能力，也不宣称属于本包任何既有规则（规则 A–I）的唯一维护位置。
- **数值来源分级**（`value_source` 字段）：`source` = 视频明确说出，可引用但需标来源；`default` = 从 defaults.json 填充的安全默认值，可覆盖，不可说成视频原话；`none` = 无数值，禁止自行补数或把空值当零。
- **质量标记必须随引用呈现**：`aging=true`（来源超 3 年）、`timestamp_unverified=true`（时间戳未能对照字幕核实）、`conflicts_with`（存在相反规则）。引用冲突规则时两条并列给出，不取平均、不静默选一条。
- **不得把规则当成已验证结论**：规则中的数值未针对本任务实测，交付报告中如引用应写明来源与不确定性，与 `unverified` 检查项一致。

## 何时使用

| 场景 | 用法 |
|---|---|
| 用户问“壁厚一般多少 / 悬垂角度多少 / 间隙留多少” | 查询对应主题，给出区间与来源，再结合用户设备与用途收窄 |
| 建模前需要参数起点 | 检索 topic + 数值范围，取 `source` 级数值作候选，注明默认值可覆盖 |
| 结构方案出现相反建议 | 用 `--conflicts` 找冲突对，向用户展示分歧而非二选一隐藏 |
| 需要出处或视频标题 | 每条规则自带 `source.url` / `published` / `timestamp`，直接引用，不臆造 |
| 需要统计或数据血缘 | `--stats` 输出元数据、计数与字段说明 |

## 准备

技能根目录即本 `design-rules/` 目录。查询脚本只依赖 Python 标准库，无需安装第三方包。始终用绝对路径调用脚本：

```bash
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --stats
```

本技能命令用的是 `<PLUGIN>` 文本占位符而非 shell 变量，Bash 与 PowerShell 都只需把 `<PLUGIN>` 换成插件根目录实际路径即可，没有语法差异，也不需要设置环境变量。用 Bash 环境变量时写 `"$PLUGIN/skills/design-rules/scripts/query_rules.py"`，用 PowerShell 环境变量时写 `"${env:PLUGIN}/skills/design-rules/scripts/query_rules.py"`；两种写法详见 `creality-printing` 技能文件的「Shell 命令对照（Bash / PowerShell）」小节。

## 查询命令

默认**自动排除** `aging` 与 `timestamp_unverified` 的规则，以优先给出较可靠的条目；需要时显式加 `--include-aging` / `--include-unverified`。默认显示 20 条，用 `--limit` 调整。所有输出都带 id、数值、来源链接和质量标记。

```bash
# 1) 数据集概况、真实数量、字段语义
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --stats

# 2) 按主题 + 只看视频明确给出的数值（推荐的参数起点查询）
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --topic tolerances --source-only --limit 15

# 3) 按关键词检索（逗号分隔为“或”关系）
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --keyword "wall thickness,overhang" --source-only

# 4) 按数值区间 + 单位收窄（例如 0.2–0.4 mm 的间隙）
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --value-min 0.2 --value-max 0.4 --unit mm --source-only

# 5) 按稳定 id 精确取一条
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --id "wFejArLliwg:b4371acc7dc0"

# 6) 找相反规则对
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --conflicts --include-aging

# 7) 机器可读输出（供程序消费）
python "<PLUGIN>/skills/design-rules/scripts/query_rules.py" --topic modeling --source-only --json --limit 5
```

可用过滤参数：`--id`、`--topic`、`--keyword`、`--value-min`、`--value-max`、`--unit`、`--value-source {source,default,none}`、`--source-only`、`--conflicts`、`--include-aging`、`--include-unverified`、`--limit`、`--json`。主题值：`modeling`、`tolerances`、`orientation`、`supports`、`materials`、`slicer`、`hardware`、`post-processing`、`bed-adhesion`。单位值：`mm`、`deg`、`xnozzle`、`pct`。

## 引用规范

向用户输出规则时，至少包含：规则原文或准确转述、数值与单位、`value_source`、来源视频标题/年份/链接，以及 applicable 的质量标记。示例：

> 数据集里有一条来源明确的建议：壁厚不小于 1 mm（`value_source=source`，2023 视频）。这是经验起点；你的承重件还需按实际载荷与材料单独验证，本次未做强度测试。

**数量口径必须如实**：数据集当前为 **760 条规则**（`schema_version=4`、`generated=2026-09-13`），其中 `source` 级 90 条、`default` 级 180 条、`none` 级 490 条。若有人以“621 条”称呼它，说明引用的是旧版或其他快照，应以 `--stats` 实际结果为准，不要沿用未核实的数字。

数据血缘、已知噪声与冲突详情见 [references/data-provenance.md](references/data-provenance.md)。
