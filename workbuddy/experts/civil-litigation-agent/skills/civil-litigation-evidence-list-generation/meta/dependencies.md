# 技能依赖关系

> **名称对照**：下表是设计时的历史技能清单，包内存在对应关系的条目已按本专家包内的实际目录名改写。包内可对应的历史名：`civil-litigation-complaint` → `complaint-elements-draft` / `narrative-complaint-generation`；`civil-fact-multisource` → `multi-source-case-fact-integration`；`plaintiff-evidence-map` / `defendant-evidence-map` → `civil-litigation-evidence-analysis`；`material-index-cite` → `civil-case-file-organization`。其余名称在包内没有对应技能，按"不可用"处理。全部依赖均为可选，本技能可独立运行。

## 上游技能

| 技能名称 | 必需程度 | 数据流向 | 说明 |
|---------|---------|---------|------|
| `civil-litigation-complaint` | 可选 | 提供诉请，帮助确定待证事实 | 起诉状中的诉讼请求→证据目录的分组逻辑和证明目的方向 |
| `civil-answer-drafting` | 可选 | 提供答辩要点，帮助确定待证事实 | 答辩状中的抗辩路径→证据目录的分组逻辑和证明目的方向 |
| `civil-fact-strategy` | 可选 | 提供事实策略，帮助确定证据编排 | 策略分析中的事实分层→证据目录的编排顺序和分组逻辑 |
| `plaintiff-evidence-map` | 可选 | 提供原告证据分析结果 | 证据分析→证据目录的证明目的提炼和反自认审查 |
| `defendant-evidence-map` | 可选 | 提供被告证据分析结果 | 证据分析→证据目录的证明目的提炼和反自认审查 |
| `civil-fact-multisource` | 可选 | 提供结构化事实提取产物 | 结构化事实→证据目录的事实映射和证据链分析 |
| `material-index-cite` | 可选 | 提供材料坐标 | 材料索引→证据目录的坐标引用 |

## 下游技能

| 技能名称 | 必需程度 | 触发条件 | 说明 |
|---------|---------|---------|------|
| `legal-document-formatter` | 可选 | 导出为Word/PDF格式 | 证据目录格式渲染和PDF生成 |
| `evidence-guide-client` | 可选 | 发现证据缺口时 | 指导客户补证，使用证据目录中的缺口标注 |
| `court-cross-examination-points-guidance` | 可选 | 庭审质证准备 | 使用证据目录中的证明目的和反自认标注生成质证提纲 |

## 协作说明

- 本技能可独立运行（standalone模式），不强制依赖任何上游技能
- 上游产物可显著提升 M1 精确生成模式的输出质量
- 下游技能消费本技能的输出（O1证据目录 + O2使用指引），其中 O2 使用指引包含风险标注和补证建议
