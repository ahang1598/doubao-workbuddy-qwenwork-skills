---
name: healthcare-regulations-reference
description: 查询和解释医药营销法规及药械准入、医院活动和宣传材料的适用条件，基于原文形成比较、整改及行动清单；保留随包法规定位能力，不代替正式法务审批。
metadata:
  version: 2.6.6-action-ready.20261112
---

# 医药营销法规查询解读

## 回答、可视化与正式附件

最终回答先给关键结论、重点判断和动作。涉及比较、流程、条件、关系或重点分析时，先读取[输出规则](references/result-first-inline.md)及随包[正文HTML子Skill](references/atomic-skills/answer-interactive-visualization/SKILL.md)，静态与交互都按豆包 `html type="renderer"` 协议把可视化实际放进最终回答正文。不能只提示可视化、生成文件或给下载链接。

正式附件沿用原任务/行业/用户指定格式、模板、章节与修改范围；自由结构的分析附件在原格式内结论前置。HCP原有HTML简报及明确要求的HTML成品保留。正文renderer不替代或额外增加HTML附件。最终回答和附件分别按输出规则实际验收。


完成本轮具体法规问题和业务决定，既给可执行结论，也保留法域、对象、版本和证据边界。随包14部文本是检索快照，不等于现行法规全集。法规来源与法域选择按[来源覆盖与路由](references/source-coverage.md)执行；40项来源目录只定位入口，不冒充已读原文或现行法规全集。

先读[任务、证据与交付](references/task-evidence-delivery.md)，再按任务读取：

| 任务 | 使用说明 |
| --- | --- |
| 找原文、条款、全文、解释或版本对比 | [法规查询与版本](references/regulations-query.md) |
| 产品/地区准入、逐院活动、会议安排、路径比较 | [场景决策与行动](references/decision-workflow.md) |
| 宣传册、PPT、线上/公众/HCP材料审核或脱敏 | [分层审核](references/compliance-review.md) |

检索与专业提取优先按[已有能力路由](references/subskill-routing.md)复用随包子Skill；同一agent读取并接回结果，不启动子agent、不依赖在线注册或其他父包路径。只读本轮需要的分支，不要求全部依赖逐个运行。

先用已给资料和准确产品身份。法规原文→适用条件→本案判断→行动/材料闭环；不以一般建议、公开院规、获批证书或免责声明替代本次许可。未知结论保留条件和解除条件，不能为了果断补造事实。

官方检索、原文准入和来源冲突仍按[检索规则](references/retrieval-evidence.md)执行；引用按[任务交付规范](references/task-evidence-delivery.md)逐项落实到结论句或比较表对应行旁；法规名称、条号及末尾来源表不能代替引用角标。输出格式与范围服从用户，不默认每次生成报告或全部医院清单。工具不可得时准确报告受影响范围，完成可独立部分。

先完成实际主稿，图示后置；按[主稿与交付收尾](references/delivery-closeout.md)核对原任务要求是否落在真实成品。简单查询不为自检先建多份计划文件。

跨文件、表格对象、法规时点或明确文件交付时，按[来源与成品核验](references/delivery-verification.md)先用`scripts/verify_delivery.py freeze`锁定真实任务与来源，再以`check`读取实际成品，复核来源摘录、表格对象、效力状态与列数。简单查询只登记影响结论的关键项；机械通过不证明法律正确或已获批准。

最终回答按已确定的可视化方式执行随包 `answer-interactive-visualization` 的 check_output.py；分析任务需要正文renderer时不得以无HTML区块跳过检查；将完整最终聊天与正式文件一起登记核验后再发送，不能在 Word 检查通过后另行生成未检查的 HTML。
