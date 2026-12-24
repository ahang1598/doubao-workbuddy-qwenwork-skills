# 任务规则节选

用于本子任务涉及下述内容时的专业核对。执行入口、任务范围与交付选择以本目录的 SKILL.md 为准；来源中的旧工具名按当前环境实际可用能力匹配。

## ClinicalTrials.gov 复合条件

- 将总体招募状态、研究类型、干预类型和实际地点放入对应结构化参数，不只写在 `query` 中。
- 复合病种可把等价的英文疾病名/缩写放入 `condition_terms_any`，用于要求结构化 conditions 或题名至少命中一个；已知非目标条件可放入 `exclude_condition_terms_any`。这两项是候选后置过滤，不保证全局计数。
- 疾病突变、既往治疗、年龄或特定人群等条件不能只靠搜索命中。对准备输出的 NCT 逐条执行 `get`，核对 `conditions`、`healthy_volunteers`、`eligibility_criteria`、`interventions` 和目标国家地点。
- 题名/conditions 为 Healthy 或 `healthy_volunteers=true` 的药代/食物影响研究，即使摘要提到该药用于目标疾病，也不得纳入患者试验列表。
