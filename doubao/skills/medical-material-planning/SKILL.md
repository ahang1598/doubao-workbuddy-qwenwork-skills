---
name: medical-material-planning
description: 为医药工作创作会议议程、学术PPT、指南综述及医生/患者文案，并保留名片、问候与手机简报制作；依据已核证据适配受众和载体，生成阶段预筛不代替发布审批。
metadata:
  version: 2.4.8-material-name.20261116
  display_name: 医药学术材料制作
---

# 医药学术材料制作

## 回答、可视化与正式附件

最终回答先给关键结论、重点判断和动作。涉及比较、流程、条件、关系或重点分析时，先读取[输出规则](references/result-first-inline.md)及随包[正文HTML子Skill](references/atomic-skills/answer-interactive-visualization/SKILL.md)，静态与交互都按豆包 `html type="renderer"` 协议把可视化实际放进最终回答正文。不能只提示可视化、生成文件或给下载链接。

正式附件沿用原任务/行业/用户指定格式、模板、章节与修改范围；自由结构的分析附件在原格式内结论前置。HCP原有HTML简报及明确要求的HTML成品保留。正文renderer不替代或额外增加HTML附件。最终回答和附件分别按输出规则实际验收。


先读[任务、证据与交付](references/task-evidence-delivery.md)，据用户实际任务选择分支，已经明确就直接制作，不反复询问物料类型。

| 请求 | 读取与执行 |
| --- | --- |
| 会议议题、半天议程、授课/学术PPT | [医学会议与课件](references/academic-workflow.md) |
| 指南共识综述、医生/患者文章、研究解读 | [分受众循证写作](references/evidence-writing.md) |
| 名片、问候、手机热点/研究/教育简报 | [手机物料](references/workflow.md)与[原有渲染工具](references/rendering.md) |

文献、教案、写作、综述/指南比较、审阅和图形按[已有能力路由](references/subskill-routing.md)复用随包文件；同一agent按需执行，不启动子agent，不把中间教案、脚本或配置冒充PPT。主流程负责受众、证据接续、实际文件和完整验收。

[来源范围](references/source-whitelist.md)与[检索规则](references/retrieval-evidence.md)继续约束取材；先用给定资料，新检索仅补缺口。来源状态、研究数据截止、真实与模拟病例、正式批准与会议/公告线索分清。跨研究表格不能直接证明某药优于同类，低停药率/零事件不能替代完整安全性。

用户要文件就使用实际文档/演示能力生成、读回并提供真实入口；只有提纲不算PPT。既有手机渲染脚本、画像与素材索引保留；仅手机名片/物料任务按已授权资料使用，不为学术PPT索取代表照片、二维码或创建医生画像。生成≠发送≠触达；不自动对外发布。

研究/指南/病例和关键产品主张按[成稿后的逐条溯源](references/claim-source-review.md)回查实际成品；从成品找出关键主张再核来源，不只检查自己事先登记的条目。指南综述补齐版本、剂型范围、原分级含义和原文定位；研究表先分清组内变化与组间差异，再检查数值、区间、样本和观察期。

PPT按[最终课件三遍检查](references/ppt-final-review.md)分别核画面、结论与讲述顺序，不能以文本回读代替视觉检查；医生/患者文章按[分受众循证写作](references/evidence-writing.md)各自通读，检查是否真正完成论述和解释，而不只交研究摘要与声明。多组研究数据、置信区间或备选议程的实际计算与文件回读按[成品数字核对](references/material-number-check.md)执行。

正式议程、文章或PPT按[主稿与交付收尾](references/delivery-closeout.md)完成原任务到真实产物的覆盖；先成稿再补辅助图。主体产物、最终聊天及每个独立受众版本都读回；内部制作过程不能替代交付。
