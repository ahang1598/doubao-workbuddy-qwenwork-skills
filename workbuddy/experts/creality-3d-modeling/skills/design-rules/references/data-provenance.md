# 设计规则数据血缘与质量备查

本文件说明 `data/design-rules.json` 的来源、字段语义与已知限制。**是备查材料，不是规则正文**；使用前先按 `SKILL.md` 查询，不要预加载本文件替代查询。

## 来源与获取

- 上游仓库：https://github.com/seehiong/blender-mcp-bridge
- 文件路径：`data/design-rules.json`
- 获取方式：从 `main` 分支 raw URL 下载，未做内容改写；本包内副本与上游同字节。
- 元数据：`schema_version=4`、`id_version=1`、`generated=2026-09-13`。

## 数量口径（重要）

用户口径曾提到 **621 条**，但当前 `main` 分支文件实际为 **760 条**。差异可能来自上游后续再提取、chunker 版本变化或不同快照。**以文件内 `counts.rules` 与 `--stats` 输出为准**，不要在交付中写未核实的 621。

| 指标 | 值 | 含义 |
|---|---|---|
| rules | 760 | 规则总数 |
| measured / actionable | 90 | `value_source=source`，视频明确说出的数值 |
| defaulted | 180 | `value_source=default`，从 defaults.json 填充，可覆盖 |
| none | 490 | 无数值；不得补数 |
| sources | 99 | 声明的来源数（实际唯一视频 91） |
| conflicting | 2 | 存在相反规则 |
| aging | 264 | 来源超过 3 年 |

按主题：modeling 451、tolerances 127、orientation 62、supports 59、materials 18、slicer 18、hardware 15、post-processing 6、bed-adhesion 4。

## 字段语义

每条规则字段：`id`、`rule`、`topic`、`value`（`low`/`high`/`unit`/`is_range`）、`value_source`、`default_name`、`stated_as`、`source`（`title`/`url`/`timestamp`/`published`/`aging`/`timestamp_unverified`）、`extraction`、`conflicts_with`。

- `id`：由视频 id、时间戳与规则文本归一化哈希派生，**跨重新提取稳定**。引用与去重应基于 id，不要基于 `rule` 文本。
- `value_source`：`source` = 视频原话；`default` = 来自 defaults.json 的安全默认值（可覆盖，**不可说成视频说的**）；`none` = 无适用数值。
- `timestamp_unverified=true`（62 条）：引用时间戳未能对照字幕核实，标注时不要把它当成精确出处。
- `aging=true`（264 条）：来源超过 3 年，工艺与材料可能已变；默认查询会排除，需要时显式包含。
- `conflicts_with`：以 id 指向相反规则，原因写在 `reason`；两条都保留以显示分歧，不取平均。
- `extraction`：提取时的 chunker 设置；为 null 表示早于该字段。字段缺失**不等于规则被撤回**，比较设置后再判断。

## 已知限制与噪声

- 数据来自视频教程提取，非同行评审或实测数据库；存在语境丢失、数值错配与过度泛化风险。
- 观察到至少一例可疑数值：`id=wFejArLliwg:b4371acc7dc0` “Chamfer the bottom face…” 标注 8 mm，与倒角通常语境不符。说明**提取噪声确实存在**，引用前结合几何常识判断，必要时回溯原视频。
- 单位分布：mm 202、deg 44、xnozzle 22、pct 2、无单位 490。`xnozzle` 表示喷嘴直径倍数，换算需先确认目标喷嘴尺寸。
- 来源仅为 YouTube（91 个唯一视频），发布时间 2015-08-19 至 2026-08-16；地域与设备单一，不能代表所有机型、材料与切片器。
- 只有设计者视角规则，不含机器操作与维护建议；也不覆盖 CAD 实体、STEP 导出或工程特征能力。

## 与本包规则的关系

本数据集**不是**规则 A–I 的唯一维护位置，也不修改它们。二者冲突时：用户明确要求 → 几何实测 → 目标切片器/打印验证 → 本数据集经验值。数据集数值用于给建议与出处，不用于绕过验证门槛或把 `unverified` 项写成通过。
