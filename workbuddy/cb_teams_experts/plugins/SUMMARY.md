# WorkBuddy / CB Teams Experts 功能导航

本文件由 `scripts/sync_platform.py --platform workbuddy` 自动生成，是 `workbuddy/cb_teams_experts/plugins/` 下条目的使用导航。平台总索引见 [README-workbuddy.md](../../README-workbuddy.md)。

## 概览

- 目录：`workbuddy/cb_teams_experts/plugins/`
- 来源：`/mnt/c/Users/15805/.workbuddy/plugins/marketplaces/cb_teams_marketplace/plugins`
- 条目数：30
- 文件数：1449
- 最近同步：2026-12-28 20:24:26 +0800
- 原始分析报告：[plugins_analysis_company_analysis.md](../plugins_analysis_company_analysis.md)

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/workbuddy/cb_teams_experts.md`](../../../scripts/directory_notes/workbuddy/cb_teams_experts.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

WorkBuddy 的 CB Teams 专家团队插件，同步自 cb_teams_marketplace/plugins。每个条目是一个由多个技能和编排 agent 组成的团队插件，内容以金融投研为主，另有技术开发、商业分析、营销运营和文档通用工具。

### 使用建议

- 金融投研类最齐全：从 A 股分析、股票研究、财务建模、投行到交易决策各有专门团队，按细分场景选择；查金融数据用 `finance-data`。
- 做开发类任务看「技术开发」：Figma 转代码、Dockerfile 生成、Web 应用开发与测试。
- 文档表格类看「文档与通用工具」，其中 `sheetagent` 支持用自然语言创建、查询和编辑 xlsx 表格。

## 场景导航（按用途）

### 金融投研

A 股与股票研究、财务建模、金融数据检索、投行、交易决策与财富管理

- **a-share-analysis** — A股投资分析技能集，覆盖宏观研究、市场结构、个股深度、行业比较、资金行为、风险管理等 21 个专业分析 skill 和 6 个编排 agent。
- **ai-hedge-fund** — AI 对冲基金投资分析系统：19位投资大师并行分析 + 风险管理 + 投资组合决策的全流程投资分析。涵盖巴菲特、芒格、林奇、伯里、塔勒布、伍德、格雷厄姆等13位传奇投资哲学家 + 6位专业分析师，通过信号聚合投票输出 BUY/SELL/HOLD 建议。数据源使用 NeoData 金融数据服务。
- **equity-research** — 股票研究
- **finance-data** — 金融数据检索（209 个 API）
- **financial-analysis** — 财务建模（DCF、LBO、Comps）
- **investment-banking** — 投资银行（M&A、融资）
- **lseg** — 资本市场分析
- **private-equity** — 私募股权投资
- **spglobal** — 公司分析和财报
- **trading-agent** — 投资分析和交易决策
- **wealth-management** — 财务规划和投资组合

### 技术开发

Agent SDK 开发、Figma 转代码、Dockerfile 生成、Web 应用开发与测试

- **agent-sdk-dev** — CodeBuddy Agent SDK 开发
- **codebuddy-chat-web** — Web 聊天应用
- **design-to-code** — Figma 设计转代码
- **dockerfile-gen** — Dockerfile 生成
- **modern-webapp** — 现代 Web 应用框架
- **webapp-testing** — Web 应用测试

### 文档与通用工具

文档处理、PPT 生成、视频生成、表格智能助手，以及自定义技能创建

- **document-skills** — 文档处理
- **general-skills** — 通用技能集
- **ppt-implement** — PowerPoint 实现
- **remotion-video-generator** — 视频生成
- **sheetagent** — 由腾讯文档团队出品的电子表格智能助手，支持通过自然语言创建、查询与编辑 xlsx 表格
- **skill-creator** — 自定义技能创建

### 财务与商业分析

数据分析平台、深度研究框架，以及财务与会计

- **data** — 数据分析平台
- **deep-research** — 深度研究框架
- **finance** — 财务与会计

### 营销与运营

营销活动管理、内部沟通和产品管理

- **executing-marketing-campaigns** — 营销活动管理
- **internal-comms** — 内部沟通
- **product-management** — 产品管理

### 教育咨询

高考志愿填报：检索知识库、查分数线并生成志愿报告

- **专业高考顾问** — 辅助检索高考知识库并调用分数线、一分一段能力，整理带来源的真题、高校专业和志愿参考；同时提供全流程志愿填报引导，产出可转发的腾讯文档志愿报告

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| a-share-analysis | [`workbuddy/cb_teams_experts/plugins/a-share-analysis`](../../../workbuddy/cb_teams_experts/plugins/a-share-analysis/) | 金融投研 | A股 投资分析 宏观研究 个股分析 市场结构 资金流向 风险管理 a-share-analysis | 28 | A股投资分析技能集，覆盖宏观研究、市场结构、个股深度、行业比较、资金行为、风险管理等 21 个专业分析 skill 和 6 个编排 agent。 |
| agent-sdk-dev | [`workbuddy/cb_teams_experts/plugins/agent-sdk-dev`](../../../workbuddy/cb_teams_experts/plugins/agent-sdk-dev/) | 技术开发 | CodeBuddy Agent SDK 开发 agent-sdk-dev | 5 | CodeBuddy Agent SDK 开发 |
| ai-hedge-fund | [`workbuddy/cb_teams_experts/plugins/ai-hedge-fund`](../../../workbuddy/cb_teams_experts/plugins/ai-hedge-fund/) | 金融投研 | ai-hedge-fund | 23 | AI 对冲基金投资分析系统：19位投资大师并行分析 + 风险管理 + 投资组合决策的全流程投资分析。涵盖巴菲特、芒格、林奇、伯里、塔勒布、伍德、格雷厄姆等13位传奇投资哲学家 + 6位专业分析师，通过信号聚合投票输出 BUY/SELL/HOLD 建议。数据源使用 NeoData 金融数据服务。 |
| codebuddy-chat-web | [`workbuddy/cb_teams_experts/plugins/codebuddy-chat-web`](../../../workbuddy/cb_teams_experts/plugins/codebuddy-chat-web/) | 技术开发 | Web 聊天应用 codebuddy-chat-web | 42 | Web 聊天应用 |
| data | [`workbuddy/cb_teams_experts/plugins/data`](../../../workbuddy/cb_teams_experts/plugins/data/) | 财务与商业分析 | 数据分析平台 data | 16 | 数据分析平台 |
| deep-research | [`workbuddy/cb_teams_experts/plugins/deep-research`](../../../workbuddy/cb_teams_experts/plugins/deep-research/) | 财务与商业分析 | 深度研究框架 deep-research | 6 | 深度研究框架 |
| design-to-code | [`workbuddy/cb_teams_experts/plugins/design-to-code`](../../../workbuddy/cb_teams_experts/plugins/design-to-code/) | 技术开发 | Figma 设计转代码 design-to-code | 15 | Figma 设计转代码 |
| dockerfile-gen | [`workbuddy/cb_teams_experts/plugins/dockerfile-gen`](../../../workbuddy/cb_teams_experts/plugins/dockerfile-gen/) | 技术开发 | Dockerfile 生成 dockerfile-gen | 2 | Dockerfile 生成 |
| document-skills | [`workbuddy/cb_teams_experts/plugins/document-skills`](../../../workbuddy/cb_teams_experts/plugins/document-skills/) | 文档与通用工具 | 文档处理 document-skills | 76 | 文档处理 |
| equity-research | [`workbuddy/cb_teams_experts/plugins/equity-research`](../../../workbuddy/cb_teams_experts/plugins/equity-research/) | 金融投研 | 股票研究 equity-research | 22 | 股票研究 |
| executing-marketing-campaigns | [`workbuddy/cb_teams_experts/plugins/executing-marketing-campaigns`](../../../workbuddy/cb_teams_experts/plugins/executing-marketing-campaigns/) | 营销与运营 | 营销活动管理 executing-marketing-campaigns | 15 | 营销活动管理 |
| finance | [`workbuddy/cb_teams_experts/plugins/finance`](../../../workbuddy/cb_teams_experts/plugins/finance/) | 财务与商业分析 | 财务与会计 finance | 13 | 财务与会计 |
| finance-data | [`workbuddy/cb_teams_experts/plugins/finance-data`](../../../workbuddy/cb_teams_experts/plugins/finance-data/) | 金融投研 | 金融数据检索（209 个 API） finance-data | 30 | 金融数据检索（209 个 API） |
| financial-analysis | [`workbuddy/cb_teams_experts/plugins/financial-analysis`](../../../workbuddy/cb_teams_experts/plugins/financial-analysis/) | 金融投研 | 财务建模（DCF、LBO、Comps） financial-analysis | 31 | 财务建模（DCF、LBO、Comps） |
| 专业高考顾问 | [`workbuddy/cb_teams_experts/plugins/gaokao-advisor`](../../../workbuddy/cb_teams_experts/plugins/gaokao-advisor/) | 教育咨询 | 高考志愿 分数线查询 可信检索 志愿填报引导 专业高考顾问 | 41 | 辅助检索高考知识库并调用分数线、一分一段能力，整理带来源的真题、高校专业和志愿参考；同时提供全流程志愿填报引导，产出可转发的腾讯文档志愿报告 |
| general-skills | [`workbuddy/cb_teams_experts/plugins/general-skills`](../../../workbuddy/cb_teams_experts/plugins/general-skills/) | 文档与通用工具 | 通用技能集 general-skills | 40 | 通用技能集 |
| internal-comms | [`workbuddy/cb_teams_experts/plugins/internal-comms`](../../../workbuddy/cb_teams_experts/plugins/internal-comms/) | 营销与运营 | 内部沟通 internal-comms | 7 | 内部沟通 |
| investment-banking | [`workbuddy/cb_teams_experts/plugins/investment-banking`](../../../workbuddy/cb_teams_experts/plugins/investment-banking/) | 金融投研 | 投资银行（M&A、融资） investment-banking | 16 | 投资银行（M&A、融资） |
| lseg | [`workbuddy/cb_teams_experts/plugins/lseg`](../../../workbuddy/cb_teams_experts/plugins/lseg/) | 金融投研 | 资本市场分析 lseg | 10 | 资本市场分析 |
| modern-webapp | [`workbuddy/cb_teams_experts/plugins/modern-webapp`](../../../workbuddy/cb_teams_experts/plugins/modern-webapp/) | 技术开发 | 现代 Web 应用框架 modern-webapp | 118 | 现代 Web 应用框架 |
| ppt-implement | [`workbuddy/cb_teams_experts/plugins/ppt-implement`](../../../workbuddy/cb_teams_experts/plugins/ppt-implement/) | 文档与通用工具 | PowerPoint 实现 ppt-implement | 718 | PowerPoint 实现 |
| private-equity | [`workbuddy/cb_teams_experts/plugins/private-equity`](../../../workbuddy/cb_teams_experts/plugins/private-equity/) | 金融投研 | 私募股权投资 private-equity | 11 | 私募股权投资 |
| product-management | [`workbuddy/cb_teams_experts/plugins/product-management`](../../../workbuddy/cb_teams_experts/plugins/product-management/) | 营销与运营 | 产品管理 product-management | 13 | 产品管理 |
| remotion-video-generator | [`workbuddy/cb_teams_experts/plugins/remotion-video-generator`](../../../workbuddy/cb_teams_experts/plugins/remotion-video-generator/) | 文档与通用工具 | 视频生成 remotion-video-generator | 77 | 视频生成 |
| sheetagent | [`workbuddy/cb_teams_experts/plugins/sheetagent`](../../../workbuddy/cb_teams_experts/plugins/sheetagent/) | 文档与通用工具 | spreadsheet excel xlsx tencent-docs docs.qq.com sheetagent | 28 | 由腾讯文档团队出品的电子表格智能助手，支持通过自然语言创建、查询与编辑 xlsx 表格 |
| skill-creator | [`workbuddy/cb_teams_experts/plugins/skill-creator`](../../../workbuddy/cb_teams_experts/plugins/skill-creator/) | 文档与通用工具 | 自定义技能创建 skill-creator | 6 | 自定义技能创建 |
| spglobal | [`workbuddy/cb_teams_experts/plugins/spglobal`](../../../workbuddy/cb_teams_experts/plugins/spglobal/) | 金融投研 | 公司分析和财报 spglobal | 14 | 公司分析和财报 |
| trading-agent | [`workbuddy/cb_teams_experts/plugins/trading-agent`](../../../workbuddy/cb_teams_experts/plugins/trading-agent/) | 金融投研 | 投资分析和交易决策 trading-agent | 15 | 投资分析和交易决策 |
| wealth-management | [`workbuddy/cb_teams_experts/plugins/wealth-management`](../../../workbuddy/cb_teams_experts/plugins/wealth-management/) | 金融投研 | 财务规划和投资组合 wealth-management | 8 | 财务规划和投资组合 |
| webapp-testing | [`workbuddy/cb_teams_experts/plugins/webapp-testing`](../../../workbuddy/cb_teams_experts/plugins/webapp-testing/) | 技术开发 | Web 应用测试 webapp-testing | 3 | Web 应用测试 |
