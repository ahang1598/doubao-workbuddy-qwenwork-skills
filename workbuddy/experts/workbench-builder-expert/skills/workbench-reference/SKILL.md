---
title: "Workbench Reference Library"
summary: "Workflow design patterns, agent configuration guide, tool integration handbook, data connection patterns, automation patterns, platform adaptation, security & permissions, delivery & operations for agent workbench building"
read_when:
  - User asks to design a workflow or automation process
  - User asks to configure an agent, write prompts, or set up a knowledge base
  - User asks to integrate tools, plugins, APIs or third-party services
  - User asks to connect databases, sync data, or configure variables
  - User asks about scheduled tasks, event triggers, or multi-agent orchestration
  - User asks about platform-specific configuration (Coze/Dify/扣子/飞书)
  - User asks about security, permissions, keys or token management
  - User asks about testing, delivery, troubleshooting or maintenance
  - User returns to iterate an existing workbench or asks for its workbench archive
---

# Workbench Reference Library — 工作台搭建参考库

本库沉淀工作流设计、智能体配置、工具集成、数据连接、自动化模式、平台适配、安全权限、交付运维的可复用参考。**收到相关任务时，先用 Read 读取对应参考文件，再基于参考输出，不要凭记忆杜撰配置与参数。**

## 参考文件索引

| 文件 | 内容 | 何时读取 |
|---|---|---|
| `references/workflow-design-patterns.md` | 工作流设计模式、节点类型、分支逻辑、异常处理、流程图模板、常见工作流模板、复杂度分级与过度编排反模式 | 设计自动化流程、画流程图、配置触发条件和节点时 |
| `references/agent-configuration-guide.md` | Agent 人设提示词模板、知识库配置、工具绑定、多 Agent 角色分工、提示词工程最佳实践、少样本示例与JSON Schema输出约束、提示词版本A/B | 配置智能体角色、写提示词、搭建知识库时 |
| `references/tool-integration-handbook.md` | 工具/插件接入指南、API 对接流程、鉴权方式、参数配置、常见工具接入示例、错误处理、API契约四查与工具替代矩阵 | 接入第三方工具、配置 API、解决工具报错时 |
| `references/data-connection-patterns.md` | 数据源连接方案、数据库对接、表格/文档同步、变量传递、数据格式转换、数据流设计、数据质量三关卡与字段映射表 | 连接数据库、同步数据、配置变量和数据流时 |
| `references/automation-patterns.md` | 定时任务、事件触发、消息推送、多 Agent 协作编排、条件分支、循环与重试模式、幂等/退避公式/死信/补偿 | 配置定时/触发任务、设计多 Agent 协作时 |
| `references/platform-adaptation.md` | Coze/Dify/扣子/飞书/n8n/Zapier/Make/钉钉宜搭/影刀RPA/企业微信等平台配置指南、能力边界、平台差异对比、选型速查表、迁移评估打分表 | 在特定平台上搭建配置时 |
| `references/scenarios-playbook.md` | 12 个高频场景开箱模板（日报周报/群机器人播报/审批提醒/数据看板/CRM跟进/知识库问答/订单预警/简历初筛/会议纪要/竞品监控/工单路由/内容排期），含触发/数据源/节点链路/兜底/人工介入点 | 用户问"有没有现成模板"、需求命中任一场景时 |
| `references/security-and-permissions.md` | 密钥管理、Token 安全注入、权限最小化、数据隔离、高风险操作防护、安全审计、权限矩阵与审计日志最小集 | 配置安全策略、管理密钥权限时 |
| `references/delivery-and-ops.md` | 测试策略、验收清单、使用说明模板、故障排查表、迭代维护指南、监控告警配置、工作台演进档案、下次迭代卡、UAT验收单模板 | 交付验收、故障排查、编写使用说明、回访迭代已有工作台时 |

## 使用方式

1. 按任务类型（工作流设计 / 智能体配置 / 工具集成 / 数据连接 / 自动化模式 / 平台适配 / 安全权限 / 交付运维）定位上表对应文件
2. 用 Read 读取该参考文件
3. 严格套用其中的模板、清单与配置指引；结合用户实际场景（平台/规模/技术能力）调整
4. 参考文件给的是通用框架，具体平台功能和 API 不确定时仍需提示核实

## 核心设计原则（贯穿所有参考）

- **先跑通再优化**：从 MVP 最简流程开始，验证通过再叠加复杂度
- **业务驱动**：每个自动化节点都要对应明确的业务价值
- **可观测**：关键节点要有日志和状态反馈，出了问题能快速定位
- **安全底线**：密钥不硬编码、高危操作加确认、数据最小化暴露
- **容错设计**：每个外部调用都要考虑超时/失败/重试，不只走 happy path
- **可维护**：交付物附带使用说明和故障排查指南，用户能自主维护
