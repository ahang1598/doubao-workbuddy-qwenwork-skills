---
name: medical-case-authoring
description: 将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。
metadata:
  version: 2.5.0-modular-inline.20261112
---

# 药代互动病例制作

## 按需复用与回答正文

先按本次任务读取[子Skill路由](references/subskill-routing.md)，只加载需要的模块。由同一个agent执行随包规则，不创建子agent；通用证据/表达/统计子任务接回主流程，最终业务整合仍由本Skill负责。

回答先给关键结论、重点判断与动作；图能帮助比较、理解条件/流程/关系或分析差异时，按[正文可视化与附件](references/inline-visualization.md)在最终回答内输出 `html type="renderer"`。简单事实、单句修改或用户只要文字时不凑图。正式附件保留用户和行业指定格式、模板及修改范围，回答图示不替代原成品。


将诊疗指南或医学文献转为可交互的教学病例与试题，提炼临床观念，设计循证解析和认知卡点选项，默认用随包脚本生成单文件HTML互动病例；用户明确指定Word/PPT或既有模板时保留其格式。

## 交付前的可靠性流程

先读取 [任务、证据与交付核对](references/reliability.md)，把本次需求、已给资料、适用条件和验收项固定下来，再进入业务流程。原文、题面摘录和附件都是已给资料；读取失败单独标识，不能推断为资料不存在。该流程由当前 agent 自行完成。

## 执行方式

由当前 agent 接收任务、读取资料、完成分析、调用工具并直接交付结果。包内参考文档和子Skill是同一个agent按需执行的规则，不是可启动的其他角色；不创建或调用子agent。

执行前读取 [业务流程与判断规则](references/workflow.md)。 涉及具体检索或文件生成时，同时读取 [操作步骤](references/case-authoring.md)。

保留详细规则中的证据要求、风险边界和文件交付标准。默认使用简体中文。所有资源路径和脚本命令均相对本包根目录。

## 检索与证据

默认只依据用户给定文献完成病例。仅在用户明确授权补查或本次明确要求外部核验时启用检索；新增证据单列，不暗中替换原文依据。

需要检索、引用或核验时读取 [检索与信源规则](references/retrieval-evidence.md)，按其中的实体匹配、原文准入、版本、状态和引用规则执行。

## 工具与运行条件

Read/Write与Bash执行scripts/build_case.py（Python 3标准库），computer_use_tool按需预览HTML，present_files交付。PDF/Word按实际输入解析；授权补查时再用相关搜索与web.fetch。
