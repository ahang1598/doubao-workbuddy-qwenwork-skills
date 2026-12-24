# 已有能力的按需复用

这些是项目已存在能力的完整随包副本，不依赖其他父包目录或线上注册。同一agent只读取本轮需要的入口和相关合同，不创建子agent。主任务的来源、隐私、修改范围与正式交付约束优先；子Skill不能将本轮小任务扩成更多文件或外部动作。

| 已有能力 | 何时使用 | 返回主流程 | 替换的重复做法 |
| --- | --- | --- | --- |
| [medical-query-plan](atomic-skills/medical-query-plan/SKILL.md) | 需要新增医学检索 | 问题、概念和边界 | 内容取材规划 |
| [medical-paper-search](atomic-skills/medical-paper-search/SKILL.md) | 需发现研究候选 | 题录、来源与摘要范围 | 手写论文检索流程 |
| [medical-fulltext-locate](atomic-skills/medical-fulltext-locate/SKILL.md) | 缺同篇原始全文 | 原文入口与实际覆盖 | 全文定位 |
| [medical-evidence-extract](atomic-skills/medical-evidence-extract/SKILL.md) | 需从给定/检得原件取证 | 研究/推荐、分母、数值和定位 | 制作前手动证据摘录 |
| [medical-evidence-appraise](atomic-skills/medical-evidence-appraise/SKILL.md) | 需判断结论支持强度 | 偏倚、精确性、外推限制 | 临床内容边界判断 |
| [medical-evidence-synthesis](atomic-skills/medical-evidence-synthesis/SKILL.md) | 需整合已核研究 | 一致、差异和不可比范围 | 跨研究叙事 |
| [clinical-guideline-search](atomic-skills/clinical-guideline-search/SKILL.md) | 需当前指南共识原文 | 真实版本与推荐原句 | 指南取材 |
| [guideline-compare](atomic-skills/guideline-compare/SKILL.md) | 需多指南或新旧版本对照 | 适用条件、推荐和原分级差异 | 重复手写指南比较 |
| [medical-news-conference-search](atomic-skills/medical-news-conference-search/SKILL.md) | 需正式新动态/会议更新 | 日期、状态与原件线索 | 热点/会议检索 |
| [drug-label-search](atomic-skills/drug-label-search/SKILL.md) | 涉及具体产品医学陈述 | 准确说明书及范围 | 产品资料核对 |
| [drug-approval-search](atomic-skills/drug-approval-search/SKILL.md) | 涉及上市或监管进展 | 法域、身份和实际状态 | 监管状态查证 |
| [medical-lesson-plan](atomic-skills/medical-lesson-plan/SKILL.md) | 需医学教学/议程的受众与课时组织 | 本次所需内容/课时安排 | 固定手机物料流程处理授课任务 |
| [medical-academic-edit](atomic-skills/medical-academic-edit/SKILL.md) | 医生文章或章节需改善表达 | 保留事实与结论强度的修改稿 | 固定营销口吻处理专业稿 |
| [medical-education-write](atomic-skills/medical-education-write/SKILL.md) | 需要患者/公众易懂正文 | 不改医学事实的可用科普稿 | 同一稿直接删术语变患者稿 |
| [medical-education-review](atomic-skills/medical-education-review/SKILL.md) | 患者内容需风险与理解审阅 | 具体位置、问题和替换表达 | 泛化一句合规免责声明 |
| [answer-interactive-visualization](atomic-skills/answer-interactive-visualization/SKILL.md) | 回答中的比较、条件、流程、关系、数据与重点分析需要可视化 | 正文 html type="renderer" 区块及相同事实/条件，不改正式附件格式 | 回答可视化，不承担额外HTML附件交付 |

## 如何接回结果

已有足够材料时直接提取/核对，不强制重复检索。查询型能力先读其query-contract/task-scope/result-contract；脚本在该子目录执行实际catalog、validate或query，不能绕过task_query.py范围。文件存在、工具暴露、账号权限、联网成功和任务完成分别确认。缺关键工具时报告确切影响，用已给证据继续独立部分，不伪造调用或数据。

接回来源ID、对象、版本/日期、原文定位、实际读取/核验状态、事实/推断/未知和适用范围；不要把题录当全文、共同作者当师承、目录条目当个案支付、图表配置当实际文件。来源冲突保留双方；论文/指南提取规则不自动适用于法条、企业工艺或个体处置。

主流程负责本轮业务整合、条件判断和最终成品：输出要回答用户目的，资料不充分时限定能完成的范围；所有参数和结论在各处一致；实际需要的图/表/文件可用。来源与版本指纹见[bundled-dependencies.json](bundled-dependencies.json)。调用多个参考文件不表示已完成专业审批、正式申报或对外发布。
