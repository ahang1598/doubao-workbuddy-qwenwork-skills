---
name: patient-education-review
description: 审核患教文章、用药指导和疾病科普等内容，完成严重问题、科学性、出版规范、语言风格、医学逻辑、参考文献六维度审核及数据一致性核验，以Word原生批注、高亮和审核结论表交付，不代替发布决策。
metadata:
  version: 2.5.0-modular-inline.20261112
---

# 药企患者科普文案审校

## 按需复用与回答正文

先按本次任务读取[子Skill路由](references/subskill-routing.md)，只加载需要的模块。由同一个agent执行随包规则，不创建子agent；通用证据/表达/统计子任务接回主流程，最终业务整合仍由本Skill负责。

回答先给关键结论、重点判断与动作；图能帮助比较、理解条件/流程/关系或分析差异时，按[正文可视化与附件](references/inline-visualization.md)在最终回答内输出 `html type="renderer"`。简单事实、单句修改或用户只要文字时不凑图。正式附件保留用户和行业指定格式、模板及修改范围，回答图示不替代原成品。


审核患教文章、用药指导和疾病科普等内容，完成严重问题、科学性、出版规范、语言风格、医学逻辑、参考文献六维度审核及数据一致性核验，以Word原生批注、高亮和审核结论表交付，不代替发布决策。

## 交付前的可靠性流程

先读取 [任务、证据与交付核对](references/reliability.md)，把本次需求、已给资料、适用条件和验收项固定下来，再进入业务流程。原文、题面摘录和附件都是已给资料；读取失败单独标识，不能推断为资料不存在。该流程由当前 agent 自行完成。

## 执行方式

由当前 agent 接收任务、读取资料、完成分析、调用工具并直接交付结果。包内参考文档和子Skill是同一个agent按需执行的规则，不是可启动的其他角色；不创建或调用子agent。

执行前读取 [业务流程与判断规则](references/workflow.md)。 涉及具体检索或文件生成时，同时读取 [操作步骤](references/word-annotation.md)。

保留详细规则中的证据要求、风险边界和文件交付标准。默认使用简体中文。所有资源路径和脚本命令均相对本包根目录。

## 检索与证据

先读正文和随附文献，逐项核验；关键事实、现行指南/说明书或缺失原文需要补查时执行检索。核验受限单列，不把故障作为内容问题。

需要检索、引用或核验时读取 [检索与信源规则](references/retrieval-evidence.md)，按其中的实体匹配、原文准入、版本、状态和引用规则执行。

## 工具与运行条件

Read/Write、Bash执行scripts/review_to_word.py，需支持Document.add_comment的python-docx（建议1.2+）；present_files交付DOCX。按需以seed_medical_search、scholar_search、general_search与web.fetch补查原文。扫描件用Read识图，必要时使用实际可用OCR能力。
