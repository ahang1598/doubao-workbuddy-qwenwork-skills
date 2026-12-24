# 方法来源与适配边界

## 公开GitHub参考（运行时无需访问）

1. affaan-m/ecc 的 quality-nonconformance：
https://github.com/affaan-m/ecc/blob/main/skills/quality-nonconformance/SKILL.md
已阅读内容：不合格调查、5Why/鱼骨图/8D方法组合、原因验证、措施与原因对应、有效性验证。
采用：调查阶段结构、逐层证据要求、区分症状与原因、区分实施与效果确认。
不采用：固定时限、行业阈值、监管条款、数字绩效目标、自动放行与自动升级规则。

2. alirezarezvani/claude-skills 的 capa-officer：
https://github.com/alirezarezvani/claude-skills/blob/main/ra-qm-team/skills/capa-officer/SKILL.md
https://github.com/alirezarezvani/claude-skills/blob/main/ra-qm-team/skills/capa-officer/references/rca-methodologies.md
https://github.com/alirezarezvani/claude-skills/blob/main/ra-qm-team/skills/capa-officer/scripts/root_cause_analyzer.py
已阅读内容：方法决策、证据台账、Why模板、原因—措施关联、结构化案件数据、验证检查。
采用：方法模块化、显式证据与验证字段、措施关联、资料不足保留缺口。
不复用其源码：硬编码置信度、关键词识别系统原因、直接取末层Why为根因、简化故障树及默认工期均不适合可靠因果判定。本包脚本为原创结构校验与报告渲染，不自动判因果。

3. manojsurapaneni/manufacturing-ops-skills 的 a3-problem-solver：
https://github.com/manojsurapaneni/manufacturing-ops-skills/blob/main/a3-problem-solver/SKILL.md
只借鉴：材料不足先补证、现状与原因分离、行动及验证要求。
不采用：强制五层Why、强制固定方案数量、固定复查日数；不将A3加入本包输出选项。

## 来源与许可证说明
本包为原创中文流程、原创Python实现；不分发上述项目源码或原文，不声称官方授权、质量认证或真实部署效果。公开链接是设计依据，不是案件事实来源。若后续复制上游源码/原文，应重新确认对应文件许可证并保留许可、署名与变更记录。

## 需求抽象范围
本包围绕已确认的真实共性：制造质量问题回溯、现场排查、原因与验证清单、5Why/鱼骨图、8D报告和FA记录。去掉在线消息采集、在线表格、在线文档、自动分派、催办及实时监听；用户直接提供材料。

不在分发文件中保留客户名单、内部底表地址、账号、案例附件或企业私有数据。需要验收时由使用者提供可使用的历史案件。本包附带测试只用于检查软件约束，不代表质量调查正确率、行业成熟度或企业效果验证。
