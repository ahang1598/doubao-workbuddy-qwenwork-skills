---
name: hcp-evidence-analysis
description: 基于医院、学会、公开文献与研究记录核验医生身份、学术画像和相关观点，生成首访、复访、售前或KOL比较所需的有来源准备稿，不推测真实处方或私人信息。
metadata:
  version: 2.5.2-inline-renderer.20261112
---

# 药代访前医生背景调研

## 回答、可视化与正式附件

最终回答先给关键结论、重点判断和动作。涉及比较、流程、条件、关系或重点分析时，先读取[输出规则](references/result-first-inline.md)及随包[正文HTML子Skill](references/atomic-skills/answer-interactive-visualization/SKILL.md)，静态与交互都按豆包 `html type="renderer"` 协议把可视化实际放进最终回答正文。不能只提示可视化、生成文件或给下载链接。

正式附件沿用原任务/行业/用户指定格式、模板、章节与修改范围；自由结构的分析附件在原格式内结论前置。HCP原有HTML简报及明确要求的HTML成品保留。正文renderer不替代或额外增加HTML附件。最终回答和附件分别按输出规则实际验收。


先读[任务、证据与交付](references/task-evidence-delivery.md)，再按[场景工作流](references/workflow.md)选择基本信息、首访、复访、售前或KOL比较。背景资料要转成当前任务需要的结论和问题，不按固定五层长稿堆砌。

身份/现职/院区/出诊及公开关系核验按[公开信息采集](references/academic-search.md)；论文、试验、指南、产品证据和可视化按[已有能力路由](references/subskill-routing.md)接续。同一agent按需读取，依赖随包，不启动子agent。书目身份核验不等于完整医生或岗位核验。

以已给附件和链接为先，区分未读、失败、未知。事实、基于证据的兴趣假设和面谈需确认项分开；共同作者≠同门，参研≠PI，公开观点≠品牌认可或处方偏好。出诊/任职按本轮时间和院区核实，不以旧简介冒充实时信息。

默认访前稿是简洁主卡与可定位依据；用户指定PPT/Word等时实际生成并读回。未指定载体的拜访准备延续[HTML交付](references/html-delivery.md)；宿主不支持预览就提供完整可读内容和真实文件入口，不宣称已内嵌。基本查询不强制产出长报告或文件。

检索准入按[检索与信源](references/retrieval-evidence.md)；来源就近呈现，关键限制不藏在末尾。没有用户真实经历不写第一人称“我参加过/内部引用过”等话术；不以患者差评、私生活或无法核实的性格推断制定接触策略。
