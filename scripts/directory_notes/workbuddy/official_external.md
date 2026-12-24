# workbuddy/official_experts/external_plugins 目录说明

整理日期：2026-12-24

## 定位

WorkBuddy 官方插件市场中的外部（第三方）插件，同步至 workbuddy/official_experts/external_plugins。内容面向软件开发全流程，有大量成套的斜杠命令（commands-*）、自动化钩子（hooks-*）和按领域打包的专家智能体（agents-*），以及各语言开发、云原生运维、代码质量、营销销售等专项插件。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 斜杠命令集 | 按主题打包的命令：CI/CD、数据库、安全审计、Git、协作、性能优化等 | `all-commands`, `commands-api-development`, `commands-automation-workflow`, `commands-ci-deployment`, `commands-code-analysis-testing`, `commands-context-loading-priming`, `commands-database-operations`, `commands-documentation-changelogs`, `commands-framework-svelte`, `commands-game-development`, `commands-integration-sync`, `commands-miscellaneous`, `commands-monitoring-observability`, `commands-performance-optimization`, `commands-project-setup`, `commands-project-task-management`, `commands-security-audit`, `commands-simulation-modeling`, `commands-team-collaboration`, `commands-typescript-migration`, `commands-utilities-debugging`, `commands-version-control-git`, `commands-workflow-orchestration` |
| 语言与平台开发 | 各编程语言、框架与平台的开发支持：Python、JS/TS、JVM、Rust/Go、Next.js、小程序、支付、区块链、游戏 | `arm-cortex-microcontrollers`, `blockchain-web3`, `frontend-mobile-development`, `functional-programming`, `game-development`, `javascript-typescript`, `julia-development`, `jvm-languages`, `multi-platform-apps`, `nextjs-expert`, `payload`, `payment-processing`, `python-development`, `shell-scripting`, `systems-programming`, `web-scripting` |
| 专家智能体合集 | 按领域打包的专家 Agent：架构、数据 AI、语言、质量安全、基础设施、销售营销、设计、金融、Web3 | `agents-blockchain-web3`, `agents-business-finance`, `agents-crypto-trading`, `agents-data-ai`, `agents-design-experience`, `agents-development-architecture`, `agents-infrastructure-operations`, `agents-language-specialists`, `agents-quality-security`, `agents-sales-marketing`, `agents-specialized-domains`, `all-agents` |
| 代码质量与调试 | 代码审查、重构清理、测试与 TDD、性能评审，以及各类调试和错误诊断 | `code-refactoring`, `code-review-ai`, `codebase-cleanup`, `comprehensive-review`, `debugging-toolkit`, `distributed-debugging`, `error-debugging`, `error-diagnostics`, `performance-testing-review`, `tdd-workflows`, `unit-testing`, `webapp-testing` |
| 自动化钩子 | 事件驱动的钩子：格式化、Git、通知、性能、安全、测试等 | `all-hooks`, `hooks-automation`, `hooks-development`, `hooks-formatting`, `hooks-git`, `hooks-notifications`, `hooks-performance`, `hooks-security`, `hooks-testing` |
| 云原生与运维 | CI/CD、云基础设施、Kubernetes、部署策略、事故响应、可观测性与性能工程 | `api-testing-observability`, `application-performance`, `cicd-automation`, `cloud-infrastructure`, `deployment-strategies`, `deployment-validation`, `incident-response`, `kubernetes-operations`, `observability-monitoring` |
| 营销与销售 | 内容营销与调研、SEO 三个方向、竞品广告分析、销售线索与客户自动化 | `competitive-ads-extractor`, `content-marketing`, `content-research-writer`, `customer-sales-automation`, `domain-name-brainstormer`, `lead-research-assistant`, `seo-analysis-monitoring`, `seo-content-creation`, `seo-technical-optimization` |
| 项目管理与协作 | 结构化开发流程、任务管理、团队协作、Git 与 PR 工作流、内部沟通、需求访谈 | `conductor`, `context-management`, `developer-growth-analysis`, `git-pr-workflows`, `internal-comms`, `interview`, `taskmaster`, `team-collaboration` |
| 安全合规 | API 与前端安全、依赖漏洞、无障碍、隐私与行业合规、人事法务模板 | `accessibility-compliance`, `backend-api-security`, `dependency-management`, `frontend-mobile-security`, `hr-legal-compliance`, `security-compliance` |
| 设计与视觉 | 品牌规范、配色主题、UI/UX 设计系统、前端设计、海报与图像增强 | `brand-guidelines`, `canvas-design`, `frontend-design-pro`, `image-enhancer`, `theme-factory`, `ui-ux-pro-max` |
| 商业与办公 | 业务分析、量化交易、初创分析，以及发票、会议分析、简历等办公工具 | `business-analytics`, `invoice-organizer`, `meeting-insights-analyzer`, `quantitative-trading`, `startup-business-analyst`, `tailored-resume-generator` |
| 技能合集 | 通用与科学计算技能合集，以及创建技能的方法和模板 | `all-skills`, `developer-essentials`, `scientific-skills`, `skill-creator`, `superpowers`, `template-skill` |
| 数据库与数据 | 数据工程、数据库设计迁移与优化、数据校验 | `data-engineering`, `data-validation-suite`, `database-cloud-optimization`, `database-design`, `database-migrations` |
| AI 与 MCP | 多智能体编排、LLM 应用与 MLOps、MCP 服务器构建与 Docker 镜像集 | `agent-orchestration`, `llm-application-dev`, `machine-learning-ops`, `mcp-builder`, `mcp-servers-docker` |
| 代码库分析与效率工具 | Repomix 打包分析代码库、Chrome 浏览器控制、实时状态栏 | `claude-hud`, `repomix-commands`, `repomix-explorer`, `repomix-mcp`, `superpowers-chrome` |
| 后端与架构 | API 脚手架、后端开发、C4 架构文档、框架迁移与全栈编排 | `api-scaffolding`, `backend-development`, `c4-architecture`, `framework-migration`, `full-stack-orchestration` |
| 文档与知识 | 文档与变更日志生成、代码文档、Obsidian 笔记格式 | `changelog-generator`, `code-documentation`, `documentation-generation`, `obsidian-skills` |
| 实用小工具 | 抽奖、视频下载、Slack 动图制作 | `raffle-winner-picker`, `slack-gif-creator`, `video-downloader` |

## 使用建议

- 成套资源先看汇总包：`all-commands`、`all-hooks`、`all-agents`、`all-skills` 分别收录了全部命令、钩子、智能体和技能，可按需再拆用单个插件。
- 名称以 commands- 开头的是斜杠命令集，按主题分组，适合直接调用；hooks- 开头的是事件驱动的自动化钩子，需要先配置触发事件。
- 排查问题时看「代码质量与调试」：普通报错用 `error-debugging`、`error-diagnostics`，分布式系统用 `distributed-debugging`。
