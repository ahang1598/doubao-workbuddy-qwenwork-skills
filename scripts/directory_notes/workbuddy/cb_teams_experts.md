# workbuddy/cb_teams_experts/plugins 目录说明

整理日期：2026-12-24

## 定位

WorkBuddy 的 CB Teams 专家团队插件，同步自 cb_teams_marketplace/plugins。每个条目是一个由多个技能和编排 agent 组成的团队插件，内容以金融投研为主，另有技术开发、商业分析、营销运营和文档通用工具。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 金融投研 | A 股与股票研究、财务建模、金融数据检索、投行、交易决策与财富管理 | `a-share-analysis`, `ai-hedge-fund`, `equity-research`, `finance-data`, `financial-analysis`, `investment-banking`, `lseg`, `private-equity`, `spglobal`, `trading-agent`, `wealth-management` |
| 技术开发 | Agent SDK 开发、Figma 转代码、Dockerfile 生成、Web 应用开发与测试 | `agent-sdk-dev`, `codebuddy-chat-web`, `design-to-code`, `dockerfile-gen`, `modern-webapp`, `webapp-testing` |
| 文档与通用工具 | 文档处理、PPT 生成、视频生成、表格智能助手，以及自定义技能创建 | `document-skills`, `general-skills`, `ppt-implement`, `remotion-video-generator`, `sheetagent`, `skill-creator` |
| 财务与商业分析 | 数据分析平台、深度研究框架，以及财务与会计 | `data`, `deep-research`, `finance` |
| 营销与运营 | 营销活动管理、内部沟通和产品管理 | `executing-marketing-campaigns`, `internal-comms`, `product-management` |
| 教育咨询 | 高考志愿填报：检索知识库、查分数线并生成志愿报告 | `专业高考顾问` |

## 使用建议

- 金融投研类最齐全：从 A 股分析、股票研究、财务建模、投行到交易决策各有专门团队，按细分场景选择；查金融数据用 `finance-data`。
- 做开发类任务看「技术开发」：Figma 转代码、Dockerfile 生成、Web 应用开发与测试。
- 文档表格类看「文档与通用工具」，其中 `sheetagent` 支持用自然语言创建、查询和编辑 xlsx 表格。
