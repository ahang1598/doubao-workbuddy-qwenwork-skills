# WorkBuddy / Official Experts / External Plugins 功能导航

本文件由 `scripts/sync_platform.py --platform workbuddy` 自动生成，是 `workbuddy/official_experts/external_plugins/` 下条目的使用导航。平台总索引见 [README-workbuddy.md](../../README-workbuddy.md)。

## 概览

- 目录：`workbuddy/official_experts/external_plugins/`
- 来源：`/mnt/c/Users/15805/.workbuddy/plugins/marketplaces/codebuddy-plugins-official/external_plugins`
- 条目数：149
- 文件数：2522
- 最近同步：2026-12-30 18:00:02 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/workbuddy/official_external.md`](../../../scripts/directory_notes/workbuddy/official_external.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

WorkBuddy 官方插件市场中的外部（第三方）插件，同步至 workbuddy/official_experts/external_plugins。内容面向软件开发全流程，有大量成套的斜杠命令（commands-*）、自动化钩子（hooks-*）和按领域打包的专家智能体（agents-*），以及各语言开发、云原生运维、代码质量、营销销售等专项插件。

### 使用建议

- 成套资源先看汇总包：`all-commands`、`all-hooks`、`all-agents`、`all-skills` 分别收录了全部命令、钩子、智能体和技能，可按需再拆用单个插件。
- 名称以 commands- 开头的是斜杠命令集，按主题分组，适合直接调用；hooks- 开头的是事件驱动的自动化钩子，需要先配置触发事件。
- 排查问题时看「代码质量与调试」：普通报错用 `error-debugging`、`error-diagnostics`，分布式系统用 `distributed-debugging`。

## 场景导航（按用途）

### 斜杠命令集

按主题打包的命令：CI/CD、数据库、安全审计、Git、协作、性能优化等

- **all-commands** — Complete collection of 174 slash commands across 22 categories
- **commands-api-development** — Commands for designing and documenting REST and GraphQL APIs
- **commands-automation-workflow** — Commands for automating repetitive tasks and workflows
- **commands-ci-deployment** — Commands for CI/CD setup, containerization, and deployment automation
- **commands-code-analysis-testing** — Commands for code review, testing, and analysis
- **commands-context-loading-priming** — Commands for loading context and priming Claude for specific tasks
- **commands-database-operations** — Commands for database schema design, migrations, and optimization
- **commands-documentation-changelogs** — Commands for generating documentation and managing changelogs
- **commands-framework-svelte** — Specialized commands for Svelte and SvelteKit development
- **commands-game-development** — Commands for game development workflows
- **commands-integration-sync** — Commands for integrating with external services and syncing data
- **commands-miscellaneous** — General-purpose utility commands
- **commands-monitoring-observability** — Commands for setting up monitoring and observability
- **commands-performance-optimization** — Commands for optimizing build, bundle size, and performance
- **commands-project-setup** — Commands for initializing and setting up new projects
- **commands-project-task-management** — Commands for task management and project tracking
- **commands-security-audit** — Commands for security auditing and vulnerability scanning
- **commands-simulation-modeling** — Commands for scenario simulation and decision modeling
- **commands-team-collaboration** — Commands for team workflows, PR reviews, and collaboration
- **commands-typescript-migration** — Commands for migrating JavaScript projects to TypeScript
- **commands-utilities-debugging** — General debugging and utility commands
- **commands-version-control-git** — Commands for Git operations, commits, and PRs
- **commands-workflow-orchestration** — Commands for orchestrating complex workflows

### 语言与平台开发

各编程语言、框架与平台的开发支持：Python、JS/TS、JVM、Rust/Go、Next.js、小程序、支付、区块链、游戏

- **arm-cortex-microcontrollers** — 面向 Teensy、STM32、nRF52 和 SAMD 的 ARM Cortex-M 固件开发，提供外设驱动和内存安全模式
- **blockchain-web3** — 使用 Solidity 进行智能合约开发、DeFi 协议实现、NFT 平台和 Web3 应用架构
- **frontend-mobile-development** — 跨平台前端 UI 开发和移动应用实现
- **functional-programming** — 函数式编程语言专家代理，包括 Haskell 和 Elixir。提供高级类型系统、纯函数式设计、OTP 模式、并发、容错分布式系统和高可靠性软件开发。
- **game-development** — Unity游戏开发与C#脚本编程，Minecraft服务器插件开发（支持Bukkit/Spigot API）
- **javascript-typescript** — JavaScript 和 TypeScript 开发，支持 ES6+、Node.js、React 及现代 Web 框架
- **julia-development** — 现代 Julia 开发工具，支持 Julia 1.10+ 版本、包管理、科学计算、高性能数值代码和生产环境最佳实践
- **jvm-languages** — JVM 语言开发，包括 Java、Scala 和 C#，涵盖企业级模式和框架
- **multi-platform-apps** — 跨平台应用开发,协调 Web、iOS、Android 和桌面端的实现
- **nextjs-expert** — Next.js development expertise with skills for App Router, Server Components, Route Handlers, Server Actions, and authentication patterns
- **payload** — 为 Payload 开发提供全面指导的 Claude Code 技能，包含 TypeScript 模式、字段配置、钩子、访问控制和 API 示例。
- **payment-processing** — 支付网关集成,包含 Stripe 和 PayPal,实现结账流程、订阅计费和 PCI 合规性
- **python-development** — 现代 Python 开发工具，支持 Python 3.12+、Django、FastAPI、异步编程模式及生产环境最佳实践
- **shell-scripting** — 生产级 Bash 脚本编写，包含防御性编程、POSIX 合规性和全面测试
- **systems-programming** — 使用 Rust、Go、C 和 C++ 进行系统编程，适用于性能关键和底层开发
- **web-scripting** — 使用 PHP 和 Ruby 进行 Web 脚本开发，支持 Web 应用、CMS 开发和后端服务

### 专家智能体合集

按领域打包的专家 Agent：架构、数据 AI、语言、质量安全、基础设施、销售营销、设计、金融、Web3

- **agents-blockchain-web3** — Specialized agents for blockchain development, smart contracts, and Web3 applications
- **agents-business-finance** — Agents for business analysis, financial modeling, and KPI tracking
- **agents-crypto-trading** — Expert agents for cryptocurrency trading, DeFi strategies, and market analysis
- **agents-data-ai** — Agents for data engineering, machine learning, and AI development
- **agents-design-experience** — Agents for UI/UX design, accessibility, and user experience optimization
- **agents-development-architecture** — Expert agents for software architecture, backend development, and system design
- **agents-infrastructure-operations** — Agents for cloud infrastructure, DevOps, and database operations
- **agents-language-specialists** — Expert agents for specific programming languages (Python, Go, Rust, etc.)
- **agents-quality-security** — Agents for code review, security audits, debugging, and quality assurance
- **agents-sales-marketing** — Agents for content marketing, customer support, and sales automation
- **agents-specialized-domains** — Domain-specific expert agents for research, documentation, and specialized tasks
- **all-agents** — Complete collection of 117 specialized AI agents across 11 categories

### 代码质量与调试

代码审查、重构清理、测试与 TDD、性能评审，以及各类调试和错误诊断

- **code-refactoring** — 代码清理、重构自动化和技术债务管理,支持上下文恢复
- **code-review-ai** — AI 驱动的架构审查和代码质量分析
- **codebase-cleanup** — 技术债务削减、依赖更新和代码重构自动化
- **comprehensive-review** — 多维度代码分析,覆盖架构、安全性和最佳实践
- **debugging-toolkit** — 交互式调试、开发者体验优化和智能调试工作流
- **distributed-debugging** — 分布式系统追踪与微服务调试工具
- **error-debugging** — 错误分析、堆栈追踪调试和多智能体问题诊断
- **error-diagnostics** — 错误追踪、根因分析及生产系统智能调试
- **performance-testing-review** — 性能分析、测试覆盖率审查和 AI 驱动的代码质量评估
- **tdd-workflows** — 测试驱动开发方法论,提供红-绿-重构循环和代码审查
- **unit-testing** — Python 和 JavaScript 的单元测试与集成测试自动化，支持调试功能
- **webapp-testing** — 使用 Playwright 测试本地 Web 应用，支持验证前端功能、调试 UI 行为和捕获浏览器截图。

### 自动化钩子

事件驱动的钩子：格式化、Git、通知、性能、安全、测试等

- **all-hooks** — Complete collection of 28 automation hooks for event-driven workflows
- **hooks-automation** — Automation Hooks - Event-driven automation hooks
- **hooks-development** — Development Hooks - Event-driven automation hooks
- **hooks-formatting** — Formatting Hooks - Event-driven automation hooks
- **hooks-git** — Git Hooks - Event-driven automation hooks
- **hooks-notifications** — Notification Hooks - Event-driven automation hooks
- **hooks-performance** — Performance Hooks - Event-driven automation hooks
- **hooks-security** — Security Hooks - Event-driven automation hooks
- **hooks-testing** — Testing Hooks - Event-driven automation hooks

### 云原生与运维

CI/CD、云基础设施、Kubernetes、部署策略、事故响应、可观测性与性能工程

- **api-testing-observability** — API 测试自动化、请求模拟、OpenAPI 文档生成、可观测性配置与监控
- **application-performance** — 应用性能工程专家代理，用于应用优化、可观测性和可扩展系统性能。包括 OpenTelemetry、分布式追踪、负载测试、多层缓存、Core Web Vitals 和全面的性能监控。
- **cicd-automation** — CI/CD 流水线配置、GitHub Actions/GitLab CI 工作流设置及自动化部署流水线编排
- **cloud-infrastructure** — 云架构设计（AWS/Azure/GCP），Kubernetes 集群配置，Terraform 基础设施即代码，混合云网络，以及多云成本优化
- **deployment-strategies** — 部署模式、回滚自动化和基础设施模板
- **deployment-validation** — 部署前检查、配置验证和部署就绪性评估
- **incident-response** — 生产事故管理、分级处理工作流和自动化事故解决方案
- **kubernetes-operations** — Kubernetes 清单生成、网络配置、安全策略、可观测性配置、GitOps 工作流和自动扩缩容
- **observability-monitoring** — 指标收集、日志基础设施、分布式追踪、SLO 实施和监控仪表板

### 营销与销售

内容营销与调研、SEO 三个方向、竞品广告分析、销售线索与客户自动化

- **competitive-ads-extractor** — 从广告库中提取并分析竞争对手的广告,以了解能够引起共鸣的营销信息和创意方法。
- **content-marketing** — 内容营销策略、网络调研和信息综合处理的营销运营工具
- **content-research-writer** — 协助撰写高质量内容，包括研究调查、添加引用、改进开篇、提供逐节反馈等功能。
- **customer-sales-automation** — 客户支持工作流自动化、销售管道管理、邮件营销活动及客户关系管理系统集成
- **domain-name-brainstormer** — 为项目生成创意域名并检查多个顶级域名（包括 .com、.io、.dev 和 .ai 等）的可用性
- **lead-research-assistant** — 通过分析您的产品、搜索目标公司并提供可行的联系策略，识别和筛选高质量潜在客户。
- **seo-analysis-monitoring** — SEO 内容新鲜度分析、关键词竞食检测和权威建设
- **seo-content-creation** — SEO 内容创作、规划与质量审计工具，支持 E-E-A-T 优化
- **seo-technical-optimization** — 技术SEO优化,包括元标签、关键词、结构和精选摘要

### 项目管理与协作

结构化开发流程、任务管理、团队协作、Git 与 PR 工作流、内部沟通、需求访谈

- **conductor** — 上下文驱动开发插件，将 Claude Code 转变为项目管理工具，采用结构化工作流：上下文 → 规格与计划 → 实施
- **context-management** — 上下文持久化、恢复和长期对话管理
- **developer-growth-analysis** — 分析你最近的 Claude Code 聊天历史，识别编码模式、发现开发能力缺口和需要改进的领域，从 HackerNews 精选相关学习资源，并自动将个性化成长报告发送到你的 Slack 私信。
- **git-pr-workflows** — Git 工作流自动化、拉取请求增强和团队入职流程
- **internal-comms** — 帮助撰写内部沟通文档，包括三要素更新（进展/计划/问题）、公司通讯、常见问题解答、状态报告和项目更新，遵循公司特定格式规范。
- **interview** — Interview command for fleshing out big feature plans and specifications
- **taskmaster** — Claude Code 插件 - 基于AI的任务管理系统，提供命令、代理和 MCP 集成
- **team-collaboration** — 团队工作流、问题管理、站会自动化和开发者体验优化

### 安全合规

API 与前端安全、依赖漏洞、无障碍、隐私与行业合规、人事法务模板

- **accessibility-compliance** — WCAG 无障碍审计、合规性验证、屏幕阅读器 UI 测试、键盘导航和包容性设计
- **backend-api-security** — API 安全加固、身份验证实现、授权模式、速率限制和输入验证
- **dependency-management** — 依赖审计、版本管理和安全漏洞扫描
- **frontend-mobile-security** — 前端和移动开发专业安全代理。包括 XSS 漏洞扫描、安全编码实践、WebView 安全、移动认证，以及专注安全的现代 React/Next.js 开发。
- **hr-legal-compliance** — 人力资源政策文档、法律合规模板（GDPR/SOC2/HIPAA）、雇佣合同及监管文件
- **security-compliance** — SOC2、HIPAA 和 GDPR 合规性验证、密钥扫描、合规性检查清单和监管文档

### 设计与视觉

品牌规范、配色主题、UI/UX 设计系统、前端设计、海报与图像增强

- **brand-guidelines** — 将 Anthropic 官方品牌配色和排版应用于工件，确保视觉识别和专业设计标准的一致性。
- **canvas-design** — 使用设计哲学和美学原则创建精美的视觉艺术作品，支持生成海报、设计稿和静态艺术品的 PNG 和 PDF 文档。
- **frontend-design-pro** — Advanced frontend design plugin with interactive wizard, trend research, moodboard creation, color/typography selection, and browser-based inspiration analysis
- **image-enhancer** — 通过提升分辨率、锐度和清晰度来改善图像和截图质量，适用于专业演示文稿和文档制作。
- **theme-factory** — 为演示文稿、文档、报告和 HTML 落地页等制品应用专业的字体和配色主题，提供 10 套预设主题方案。
- **ui-ux-pro-max** — AI-powered UI/UX design system generator with 100+ industry-specific reasoning rules, 57 UI styles, 95+ color palettes, 56 font pairings, and intelligent design recommendations across 12 tech stacks.

### 商业与办公

业务分析、量化交易、初创分析，以及发票、会议分析、简历等办公工具

- **business-analytics** — 业务指标分析、KPI 跟踪、财务报告和数据驱动的决策制定
- **invoice-organizer** — 发票整理工具
- **meeting-insights-analyzer** — 分析会议记录以揭示行为模式，包括冲突回避、发言比例、填充词使用和领导风格。
- **quantitative-trading** — 量化分析、算法交易策略、金融建模、投资组合风险管理和回测
- **startup-business-analyst** — 面向初创企业的综合业务分析工具，提供市场规模分析（TAM/SAM/SOM）、财务建模、团队规划和战略研究功能
- **tailored-resume-generator** — 分析职位描述并生成量身定制的简历，突出相关经验、技能和成就，最大化面试机会。

### 技能合集

通用与科学计算技能合集，以及创建技能的方法和模板

- **all-skills** — Complete collection of 29 Claude Code skills for document processing, development, business productivity, and creative tasks
- **developer-essentials** — 包含 Git 工作流、SQL 优化、错误处理、代码审查、端到端测试、身份认证、调试和 Monorepo 管理的核心开发技能集
- **scientific-skills** — K-Dense 团队创建的 139 个即用型 Claude 科学技能综合集合。将 Claude 转变为您的 AI 研究助手，能够执行跨生物学、化学和医学等领域的复杂多步骤科学工作流程。
- **skill-creator** — 提供创建高效 Claude 技能的指南,通过专业知识、工作流程和工具集成来扩展 AI 助手的能力
- **superpowers** — Claude Code 核心技能库：包含测试驱动开发、系统化调试、协作模式和经过验证的技术方法
- **template-skill** — 一个演示如何创建新 Claude 技能的结构和格式的模板技能

### 数据库与数据

数据工程、数据库设计迁移与优化、数据校验

- **data-engineering** — ETL管道构建、数据仓库设计、批处理工作流和数据驱动的功能开发
- **data-validation-suite** — 模式验证、数据质量监控、流式验证管道以及后端API的输入验证
- **database-cloud-optimization** — 数据库查询优化、云成本优化和可扩展性改进
- **database-design** — 生产系统的数据库架构设计、模式设计和 SQL 优化
- **database-migrations** — 数据库迁移自动化、可观测性和跨数据库迁移策略

### AI 与 MCP

多智能体编排、LLM 应用与 MLOps、MCP 服务器构建与 Docker 镜像集

- **agent-orchestration** — 多智能体系统优化、智能体改进工作流和上下文管理
- **llm-application-dev** — 构建生产就绪的 LLM 应用、高级 RAG 系统和智能代理。包括向量搜索、多模态 AI、代理编排、提示工程和企业 AI 集成，以及全面的 AI 开发工作流。
- **machine-learning-ops** — 完整的 MLOps 工具包，配备 ML 工程、MLOps 基础设施和数据科学专业代理。构建生产 ML 流水线、实验跟踪、模型注册和自动化训练/部署工作流。
- **mcp-builder** — 指导创建高质量的 MCP（模型上下文协议）服务器,用于将外部 API 和服务与大语言模型集成,支持 Python 和 TypeScript 开发
- **mcp-servers-docker** — Docker-based MCP servers from the official Docker MCP registry - includes 199+ verified servers

### 代码库分析与效率工具

Repomix 打包分析代码库、Chrome 浏览器控制、实时状态栏

- **claude-hud** — Real-time statusline HUD for Claude Code - displays context usage, tool activity, agent tracking, and todo progress
- **repomix-commands** — 用于快速执行 Repomix 操作的斜杠命令。通过 /pack-local 和 /pack-remote 等简单命令打包本地和远程代码仓库。
- **repomix-explorer** — 在 CodeBuddy Code 中使用 Repomix 能力探索和分析仓库结构
- **repomix-mcp** — Repomix MCP 服务器，用于 AI 驱动的代码库分析。打包本地/远程仓库，搜索输出内容，读取文件并内置安全扫描。这是在 Claude Code 中启用所有 Repomix 功能的基础插件。
- **superpowers-chrome** — 超轻量级 Chrome DevTools Protocol MCP 服务器，支持自动捕获。通过 Chrome DevTools Protocol 实现直接浏览器控制，零依赖，API 简单易用。

### 后端与架构

API 脚手架、后端开发、C4 架构文档、框架迁移与全栈编排

- **api-scaffolding** — REST 和 GraphQL API 脚手架、框架选择、后端架构设计与 API 生成
- **backend-development** — 后端 API 设计、GraphQL 架构、Temporal 工作流编排及测试驱动的后端开发
- **c4-architecture** — 全面的 C4 架构文档工作流,采用自底向上的代码分析、组件合成、容器映射和上下文图生成
- **framework-migration** — 框架升级、迁移规划与架构转型工作流
- **full-stack-orchestration** — 编排全栈功能开发，配备测试自动化、性能工程、安全审计和部署的专业代理。支持 CI/CD 流水线、GitOps 工作流、可观测性和渐进式交付策略。

### 文档与知识

文档与变更日志生成、代码文档、Obsidian 笔记格式

- **changelog-generator** — 自动从 git 提交历史生成面向用户的变更日志，将技术性的提交记录转换为易于理解的发布说明
- **code-documentation** — 文档生成、代码解释和技术写作，支持自动化文档生成和教程创建
- **documentation-generation** — OpenAPI规范生成、Mermaid图表创建、教程编写、API参考文档
- **obsidian-skills** — Skills for working with Obsidian files - Markdown, Bases, and Canvas formats

### 实用小工具

抽奖、视频下载、Slack 动图制作

- **raffle-winner-picker** — 从列表、电子表格或 Google Sheets 中随机选择获奖者，用于抽奖和比赛，采用密码学安全的随机性确保公平。
- **slack-gif-creator** — 创建针对 Slack 优化的动画 GIF,提供文件大小约束验证和可组合的动画基元。
- **video-downloader** — 从 YouTube 和其他平台下载视频，支持离线观看、编辑或存档，提供多种格式和画质选项。

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| accessibility-compliance | [`workbuddy/official_experts/external_plugins/accessibility-compliance`](../../../workbuddy/official_experts/external_plugins/accessibility-compliance/) | 安全合规 | accessibility-compliance | 5 | WCAG 无障碍审计、合规性验证、屏幕阅读器 UI 测试、键盘导航和包容性设计 |
| agent-orchestration | [`workbuddy/official_experts/external_plugins/agent-orchestration`](../../../workbuddy/official_experts/external_plugins/agent-orchestration/) | AI 与 MCP | agent-orchestration | 4 | 多智能体系统优化、智能体改进工作流和上下文管理 |
| agents-blockchain-web3 | [`workbuddy/official_experts/external_plugins/agents-blockchain-web3`](../../../workbuddy/official_experts/external_plugins/agents-blockchain-web3/) | 专家智能体合集 | agents subagents blockchain-web3 blockchain-developer hyperledger-fabric-developer agents-blockchain-web3 | 3 | Specialized agents for blockchain development, smart contracts, and Web3 applications |
| agents-business-finance | [`workbuddy/official_experts/external_plugins/agents-business-finance`](../../../workbuddy/official_experts/external_plugins/agents-business-finance/) | 专家智能体合集 | agents subagents business-finance business-analyst legal-advisor payment-integration quant-analyst agents-business-finance | 5 | Agents for business analysis, financial modeling, and KPI tracking |
| agents-crypto-trading | [`workbuddy/official_experts/external_plugins/agents-crypto-trading`](../../../workbuddy/official_experts/external_plugins/agents-crypto-trading/) | 专家智能体合集 | agents subagents crypto-trading arbitrage-bot crypto-analyst crypto-risk-manager crypto-trader defi-strategist agents-crypto-trading | 6 | Expert agents for cryptocurrency trading, DeFi strategies, and market analysis |
| agents-data-ai | [`workbuddy/official_experts/external_plugins/agents-data-ai`](../../../workbuddy/official_experts/external_plugins/agents-data-ai/) | 专家智能体合集 | agents subagents data-ai ai-engineer context-manager data-engineer data-scientist hackathon-ai-strategist llms-maintainer ml-engineer mlops-engineer prompt-engineer search-specialist task-decomposi... | 12 | Agents for data engineering, machine learning, and AI development |
| agents-design-experience | [`workbuddy/official_experts/external_plugins/agents-design-experience`](../../../workbuddy/official_experts/external_plugins/agents-design-experience/) | 专家智能体合集 | agents subagents design-experience accessibility-specialist ui-ux-designer agents-design-experience | 3 | Agents for UI/UX design, accessibility, and user experience optimization |
| agents-development-architecture | [`workbuddy/official_experts/external_plugins/agents-development-architecture`](../../../workbuddy/official_experts/external_plugins/agents-development-architecture/) | 专家智能体合集 | agents subagents development-architecture backend-architect directus-developer drupal-developer frontend-developer graphql-architect ios-developer laravel-vue-developer mobile-developer nextjs-app-... | 12 | Expert agents for software architecture, backend development, and system design |
| agents-infrastructure-operations | [`workbuddy/official_experts/external_plugins/agents-infrastructure-operations`](../../../workbuddy/official_experts/external_plugins/agents-infrastructure-operations/) | 专家智能体合集 | agents subagents infrastructure-operations cloud-architect database-admin database-optimization database-optimizer deployment-engineer devops-troubleshooter network-engineer terraform-specialist ag... | 9 | Agents for cloud infrastructure, DevOps, and database operations |
| agents-language-specialists | [`workbuddy/official_experts/external_plugins/agents-language-specialists`](../../../workbuddy/official_experts/external_plugins/agents-language-specialists/) | 专家智能体合集 | agents subagents language-specialists c-developer cpp-engineer golang-expert java-developer javascript-developer php-developer python-expert rails-expert ruby-expert rust-expert sql-expert typescri... | 13 | Expert agents for specific programming languages (Python, Go, Rust, etc.) |
| agents-quality-security | [`workbuddy/official_experts/external_plugins/agents-quality-security`](../../../workbuddy/official_experts/external_plugins/agents-quality-security/) | 专家智能体合集 | agents subagents quality-security api-security-audit architect-review code-reviewer command-expert debugger dx-optimizer error-detective incident-responder mcp-security-auditor mcp-server-architect... | 16 | Agents for code review, security audits, debugging, and quality assurance |
| agents-sales-marketing | [`workbuddy/official_experts/external_plugins/agents-sales-marketing`](../../../workbuddy/official_experts/external_plugins/agents-sales-marketing/) | 专家智能体合集 | agents subagents sales-marketing content-marketer customer-support risk-manager sales-automator social-media-clip-creator social-media-copywriter agents-sales-marketing | 7 | Agents for content marketing, customer support, and sales automation |
| agents-specialized-domains | [`workbuddy/official_experts/external_plugins/agents-specialized-domains`](../../../workbuddy/official_experts/external_plugins/agents-specialized-domains/) | 专家智能体合集 | agents subagents specialized-domains academic-research-synthesizer academic-researcher agent-expert api-documenter audio-quality-controller comprehensive-researcher connection-agent data-analyst do... | 42 | Domain-specific expert agents for research, documentation, and specialized tasks |
| all-agents | [`workbuddy/official_experts/external_plugins/all-agents`](../../../workbuddy/official_experts/external_plugins/all-agents/) | 专家智能体合集 | agents subagents all bundle all-agents | 118 | Complete collection of 117 specialized AI agents across 11 categories |
| all-commands | [`workbuddy/official_experts/external_plugins/all-commands`](../../../workbuddy/official_experts/external_plugins/all-commands/) | 斜杠命令集 | commands slash-commands all bundle all-commands | 176 | Complete collection of 174 slash commands across 22 categories |
| all-hooks | [`workbuddy/official_experts/external_plugins/all-hooks`](../../../workbuddy/official_experts/external_plugins/all-hooks/) | 自动化钩子 | hooks automation all bundle all-hooks | 29 | Complete collection of 28 automation hooks for event-driven workflows |
| all-skills | [`workbuddy/official_experts/external_plugins/all-skills`](../../../workbuddy/official_experts/external_plugins/all-skills/) | 技能合集 | skills all bundle artifacts-builder brand-guidelines canvas-design changelog-generator competitive-ads-extractor content-research-writer developer-growth-analysis document-skills domain-name-brains... | 11 | Complete collection of 29 Claude Code skills for document processing, development, business productivity, and creative tasks |
| api-scaffolding | [`workbuddy/official_experts/external_plugins/api-scaffolding`](../../../workbuddy/official_experts/external_plugins/api-scaffolding/) | 后端与架构 | api-scaffolding | 6 | REST 和 GraphQL API 脚手架、框架选择、后端架构设计与 API 生成 |
| api-testing-observability | [`workbuddy/official_experts/external_plugins/api-testing-observability`](../../../workbuddy/official_experts/external_plugins/api-testing-observability/) | 云原生与运维 | api-testing-observability | 3 | API 测试自动化、请求模拟、OpenAPI 文档生成、可观测性配置与监控 |
| application-performance | [`workbuddy/official_experts/external_plugins/application-performance`](../../../workbuddy/official_experts/external_plugins/application-performance/) | 云原生与运维 | application-performance | 5 | 应用性能工程专家代理，用于应用优化、可观测性和可扩展系统性能。包括 OpenTelemetry、分布式追踪、负载测试、多层缓存、Core Web Vitals 和全面的性能监控。 |
| arm-cortex-microcontrollers | [`workbuddy/official_experts/external_plugins/arm-cortex-microcontrollers`](../../../workbuddy/official_experts/external_plugins/arm-cortex-microcontrollers/) | 语言与平台开发 | arm-cortex-microcontrollers | 2 | 面向 Teensy、STM32、nRF52 和 SAMD 的 ARM Cortex-M 固件开发，提供外设驱动和内存安全模式 |
| backend-api-security | [`workbuddy/official_experts/external_plugins/backend-api-security`](../../../workbuddy/official_experts/external_plugins/backend-api-security/) | 安全合规 | backend-api-security | 3 | API 安全加固、身份验证实现、授权模式、速率限制和输入验证 |
| backend-development | [`workbuddy/official_experts/external_plugins/backend-development`](../../../workbuddy/official_experts/external_plugins/backend-development/) | 后端与架构 | backend-development | 24 | 后端 API 设计、GraphQL 架构、Temporal 工作流编排及测试驱动的后端开发 |
| blockchain-web3 | [`workbuddy/official_experts/external_plugins/blockchain-web3`](../../../workbuddy/official_experts/external_plugins/blockchain-web3/) | 语言与平台开发 | blockchain-web3 | 6 | 使用 Solidity 进行智能合约开发、DeFi 协议实现、NFT 平台和 Web3 应用架构 |
| brand-guidelines | [`workbuddy/official_experts/external_plugins/brand-guidelines`](../../../workbuddy/official_experts/external_plugins/brand-guidelines/) | 设计与视觉 | brand-guidelines | 3 | 将 Anthropic 官方品牌配色和排版应用于工件，确保视觉识别和专业设计标准的一致性。 |
| business-analytics | [`workbuddy/official_experts/external_plugins/business-analytics`](../../../workbuddy/official_experts/external_plugins/business-analytics/) | 商业与办公 | business-analytics | 4 | 业务指标分析、KPI 跟踪、财务报告和数据驱动的决策制定 |
| c4-architecture | [`workbuddy/official_experts/external_plugins/c4-architecture`](../../../workbuddy/official_experts/external_plugins/c4-architecture/) | 后端与架构 | c4-architecture | 6 | 全面的 C4 架构文档工作流,采用自底向上的代码分析、组件合成、容器映射和上下文图生成 |
| canvas-design | [`workbuddy/official_experts/external_plugins/canvas-design`](../../../workbuddy/official_experts/external_plugins/canvas-design/) | 设计与视觉 | canvas-design | 84 | 使用设计哲学和美学原则创建精美的视觉艺术作品，支持生成海报、设计稿和静态艺术品的 PNG 和 PDF 文档。 |
| changelog-generator | [`workbuddy/official_experts/external_plugins/changelog-generator`](../../../workbuddy/official_experts/external_plugins/changelog-generator/) | 文档与知识 | changelog-generator | 2 | 自动从 git 提交历史生成面向用户的变更日志，将技术性的提交记录转换为易于理解的发布说明 |
| cicd-automation | [`workbuddy/official_experts/external_plugins/cicd-automation`](../../../workbuddy/official_experts/external_plugins/cicd-automation/) | 云原生与运维 | cicd-automation | 11 | CI/CD 流水线配置、GitHub Actions/GitLab CI 工作流设置及自动化部署流水线编排 |
| claude-hud | [`workbuddy/official_experts/external_plugins/claude-hud`](../../../workbuddy/official_experts/external_plugins/claude-hud/) | 代码库分析与效率工具 | hud monitoring statusline context tools agents todos claude-code claude-hud | 16 | Real-time statusline HUD for Claude Code - displays context usage, tool activity, agent tracking, and todo progress |
| cloud-infrastructure | [`workbuddy/official_experts/external_plugins/cloud-infrastructure`](../../../workbuddy/official_experts/external_plugins/cloud-infrastructure/) | 云原生与运维 | cloud-infrastructure | 17 | 云架构设计（AWS/Azure/GCP），Kubernetes 集群配置，Terraform 基础设施即代码，混合云网络，以及多云成本优化 |
| code-documentation | [`workbuddy/official_experts/external_plugins/code-documentation`](../../../workbuddy/official_experts/external_plugins/code-documentation/) | 文档与知识 | code-documentation | 6 | 文档生成、代码解释和技术写作，支持自动化文档生成和教程创建 |
| code-refactoring | [`workbuddy/official_experts/external_plugins/code-refactoring`](../../../workbuddy/official_experts/external_plugins/code-refactoring/) | 代码质量与调试 | code-refactoring | 6 | 代码清理、重构自动化和技术债务管理,支持上下文恢复 |
| code-review-ai | [`workbuddy/official_experts/external_plugins/code-review-ai`](../../../workbuddy/official_experts/external_plugins/code-review-ai/) | 代码质量与调试 | code-review-ai | 3 | AI 驱动的架构审查和代码质量分析 |
| codebase-cleanup | [`workbuddy/official_experts/external_plugins/codebase-cleanup`](../../../workbuddy/official_experts/external_plugins/codebase-cleanup/) | 代码质量与调试 | codebase-cleanup | 6 | 技术债务削减、依赖更新和代码重构自动化 |
| commands-api-development | [`workbuddy/official_experts/external_plugins/commands-api-development`](../../../workbuddy/official_experts/external_plugins/commands-api-development/) | 斜杠命令集 | commands slash-commands api-development design-rest-api doc-api generate-api-documentation implement-graphql-api commands-api-development | 5 | Commands for designing and documenting REST and GraphQL APIs |
| commands-automation-workflow | [`workbuddy/official_experts/external_plugins/commands-automation-workflow`](../../../workbuddy/official_experts/external_plugins/commands-automation-workflow/) | 斜杠命令集 | commands slash-commands automation-workflow act commands-automation-workflow | 2 | Commands for automating repetitive tasks and workflows |
| commands-ci-deployment | [`workbuddy/official_experts/external_plugins/commands-ci-deployment`](../../../workbuddy/official_experts/external_plugins/commands-ci-deployment/) | 斜杠命令集 | commands slash-commands ci-deployment add-changelog changelog-demo-command ci-setup containerize-application hotfix-deploy prepare-release release rollback-deploy run-ci setup-automated-releases se... | 12 | Commands for CI/CD setup, containerization, and deployment automation |
| commands-code-analysis-testing | [`workbuddy/official_experts/external_plugins/commands-code-analysis-testing`](../../../workbuddy/official_experts/external_plugins/commands-code-analysis-testing/) | 斜杠命令集 | commands slash-commands code-analysis-testing add-mutation-testing add-property-based-testing check clean code_analysis e2e-setup generate-test-cases generate-tests optimize repro-issue setup-compr... | 19 | Commands for code review, testing, and analysis |
| commands-context-loading-priming | [`workbuddy/official_experts/external_plugins/commands-context-loading-priming`](../../../workbuddy/official_experts/external_plugins/commands-context-loading-priming/) | 斜杠命令集 | commands slash-commands context-loading-priming context-prime initref prime rsi commands-context-loading-priming | 5 | Commands for loading context and priming Claude for specific tasks |
| commands-database-operations | [`workbuddy/official_experts/external_plugins/commands-database-operations`](../../../workbuddy/official_experts/external_plugins/commands-database-operations/) | 斜杠命令集 | commands slash-commands database-operations create-database-migrations design-database-schema optimize-database-performance commands-database-operations | 4 | Commands for database schema design, migrations, and optimization |
| commands-documentation-changelogs | [`workbuddy/official_experts/external_plugins/commands-documentation-changelogs`](../../../workbuddy/official_experts/external_plugins/commands-documentation-changelogs/) | 斜杠命令集 | commands slash-commands documentation-changelogs add-to-changelog create-architecture-documentation create-docs create-onboarding-guide docs explain-issue-fix load-llms-txt migration-guide troubles... | 11 | Commands for generating documentation and managing changelogs |
| commands-framework-svelte | [`workbuddy/official_experts/external_plugins/commands-framework-svelte`](../../../workbuddy/official_experts/external_plugins/commands-framework-svelte/) | 斜杠命令集 | commands slash-commands framework-svelte svelte-a11y svelte-component svelte-debug svelte-migrate svelte-optimize svelte-scaffold svelte-storybook svelte-storybook-migrate svelte-storybook-mock sve... | 17 | Specialized commands for Svelte and SvelteKit development |
| commands-game-development | [`workbuddy/official_experts/external_plugins/commands-game-development`](../../../workbuddy/official_experts/external_plugins/commands-game-development/) | 斜杠命令集 | commands slash-commands game-development unity-project-setup commands-game-development | 2 | Commands for game development workflows |
| commands-integration-sync | [`workbuddy/official_experts/external_plugins/commands-integration-sync`](../../../workbuddy/official_experts/external_plugins/commands-integration-sync/) | 斜杠命令集 | commands slash-commands integration-sync bidirectional-sync bulk-import-issues cross-reference-manager issue-to-linear-task linear-task-to-issue sync-automation-setup sync-conflict-resolver sync-is... | 13 | Commands for integrating with external services and syncing data |
| commands-miscellaneous | [`workbuddy/official_experts/external_plugins/commands-miscellaneous`](../../../workbuddy/official_experts/external_plugins/commands-miscellaneous/) | 斜杠命令集 | commands slash-commands miscellaneous five mermaid use-stepper commands-miscellaneous | 4 | General-purpose utility commands |
| commands-monitoring-observability | [`workbuddy/official_experts/external_plugins/commands-monitoring-observability`](../../../workbuddy/official_experts/external_plugins/commands-monitoring-observability/) | 斜杠命令集 | commands slash-commands monitoring-observability add-performance-monitoring setup-monitoring-observability commands-monitoring-observability | 3 | Commands for setting up monitoring and observability |
| commands-performance-optimization | [`workbuddy/official_experts/external_plugins/commands-performance-optimization`](../../../workbuddy/official_experts/external_plugins/commands-performance-optimization/) | 斜杠命令集 | commands slash-commands performance-optimization implement-caching-strategy optimize-build optimize-bundle-size performance-audit setup-cdn-optimization system-behavior-simulator commands-performan... | 7 | Commands for optimizing build, bundle size, and performance |
| commands-project-setup | [`workbuddy/official_experts/external_plugins/commands-project-setup`](../../../workbuddy/official_experts/external_plugins/commands-project-setup/) | 斜杠命令集 | commands slash-commands project-setup modernize-deps setup-development-environment setup-formatting setup-linting setup-monorepo setup-rate-limiting commands-project-setup | 7 | Commands for initializing and setting up new projects |
| commands-project-task-management | [`workbuddy/official_experts/external_plugins/commands-project-task-management`](../../../workbuddy/official_experts/external_plugins/commands-project-task-management/) | 斜杠命令集 | commands slash-commands project-task-management add-package create-command create-feature create-jtbd create-prd create-prp init-project milestone-tracker pac-configure pac-create-epic pac-create-t... | 18 | Commands for task management and project tracking |
| commands-security-audit | [`workbuddy/official_experts/external_plugins/commands-security-audit`](../../../workbuddy/official_experts/external_plugins/commands-security-audit/) | 斜杠命令集 | commands slash-commands security-audit add-authentication-system dependency-audit security-audit security-hardening commands-security-audit | 5 | Commands for security auditing and vulnerability scanning |
| commands-simulation-modeling | [`workbuddy/official_experts/external_plugins/commands-simulation-modeling`](../../../workbuddy/official_experts/external_plugins/commands-simulation-modeling/) | 斜杠命令集 | commands slash-commands simulation-modeling business-scenario-explorer constraint-modeler decision-tree-explorer digital-twin-creator future-scenario-generator market-response-modeler simulation-ca... | 9 | Commands for scenario simulation and decision modeling |
| commands-team-collaboration | [`workbuddy/official_experts/external_plugins/commands-team-collaboration`](../../../workbuddy/official_experts/external_plugins/commands-team-collaboration/) | 斜杠命令集 | commands slash-commands team-collaboration architecture-review decision-quality-analyzer dependency-mapper estimate-assistant issue-triage memory-spring-cleaning migration-assistant retrospective-a... | 13 | Commands for team workflows, PR reviews, and collaboration |
| commands-typescript-migration | [`workbuddy/official_experts/external_plugins/commands-typescript-migration`](../../../workbuddy/official_experts/external_plugins/commands-typescript-migration/) | 斜杠命令集 | commands slash-commands typescript-migration migrate-to-typescript commands-typescript-migration | 2 | Commands for migrating JavaScript projects to TypeScript |
| commands-utilities-debugging | [`workbuddy/official_experts/external_plugins/commands-utilities-debugging`](../../../workbuddy/official_experts/external_plugins/commands-utilities-debugging/) | 斜杠命令集 | commands slash-commands utilities-debugging all-tools architecture-scenario-explorer check-file clean-branches code-permutation-tester code-review code-to-task debug-error directory-deep-dive expla... | 15 | General debugging and utility commands |
| commands-version-control-git | [`workbuddy/official_experts/external_plugins/commands-version-control-git`](../../../workbuddy/official_experts/external_plugins/commands-version-control-git/) | 斜杠命令集 | commands slash-commands version-control-git bug-fix commit commit-fast create-pr create-pull-request create-worktrees fix-github-issue fix-issue fix-pr husky pr-review update-branch-name commands-v... | 13 | Commands for Git operations, commits, and PRs |
| commands-workflow-orchestration | [`workbuddy/official_experts/external_plugins/commands-workflow-orchestration`](../../../workbuddy/official_experts/external_plugins/commands-workflow-orchestration/) | 斜杠命令集 | commands slash-commands workflow-orchestration find log move remove report resume start status sync commands-workflow-orchestration | 10 | Commands for orchestrating complex workflows |
| competitive-ads-extractor | [`workbuddy/official_experts/external_plugins/competitive-ads-extractor`](../../../workbuddy/official_experts/external_plugins/competitive-ads-extractor/) | 营销与销售 | competitive-ads-extractor | 2 | 从广告库中提取并分析竞争对手的广告,以了解能够引起共鸣的营销信息和创意方法。 |
| comprehensive-review | [`workbuddy/official_experts/external_plugins/comprehensive-review`](../../../workbuddy/official_experts/external_plugins/comprehensive-review/) | 代码质量与调试 | comprehensive-review | 6 | 多维度代码分析,覆盖架构、安全性和最佳实践 |
| conductor | [`workbuddy/official_experts/external_plugins/conductor`](../../../workbuddy/official_experts/external_plugins/conductor/) | 项目管理与协作 | conductor | 29 | 上下文驱动开发插件，将 Claude Code 转变为项目管理工具，采用结构化工作流：上下文 → 规格与计划 → 实施 |
| content-marketing | [`workbuddy/official_experts/external_plugins/content-marketing`](../../../workbuddy/official_experts/external_plugins/content-marketing/) | 营销与销售 | content-marketing | 3 | 内容营销策略、网络调研和信息综合处理的营销运营工具 |
| content-research-writer | [`workbuddy/official_experts/external_plugins/content-research-writer`](../../../workbuddy/official_experts/external_plugins/content-research-writer/) | 营销与销售 | content-research-writer | 2 | 协助撰写高质量内容，包括研究调查、添加引用、改进开篇、提供逐节反馈等功能。 |
| context-management | [`workbuddy/official_experts/external_plugins/context-management`](../../../workbuddy/official_experts/external_plugins/context-management/) | 项目管理与协作 | context-management | 4 | 上下文持久化、恢复和长期对话管理 |
| customer-sales-automation | [`workbuddy/official_experts/external_plugins/customer-sales-automation`](../../../workbuddy/official_experts/external_plugins/customer-sales-automation/) | 营销与销售 | customer-sales-automation | 3 | 客户支持工作流自动化、销售管道管理、邮件营销活动及客户关系管理系统集成 |
| data-engineering | [`workbuddy/official_experts/external_plugins/data-engineering`](../../../workbuddy/official_experts/external_plugins/data-engineering/) | 数据库与数据 | data-engineering | 9 | ETL管道构建、数据仓库设计、批处理工作流和数据驱动的功能开发 |
| data-validation-suite | [`workbuddy/official_experts/external_plugins/data-validation-suite`](../../../workbuddy/official_experts/external_plugins/data-validation-suite/) | 数据库与数据 | data-validation-suite | 2 | 模式验证、数据质量监控、流式验证管道以及后端API的输入验证 |
| database-cloud-optimization | [`workbuddy/official_experts/external_plugins/database-cloud-optimization`](../../../workbuddy/official_experts/external_plugins/database-cloud-optimization/) | 数据库与数据 | database-cloud-optimization | 6 | 数据库查询优化、云成本优化和可扩展性改进 |
| database-design | [`workbuddy/official_experts/external_plugins/database-design`](../../../workbuddy/official_experts/external_plugins/database-design/) | 数据库与数据 | database-design | 4 | 生产系统的数据库架构设计、模式设计和 SQL 优化 |
| database-migrations | [`workbuddy/official_experts/external_plugins/database-migrations`](../../../workbuddy/official_experts/external_plugins/database-migrations/) | 数据库与数据 | database-migrations | 5 | 数据库迁移自动化、可观测性和跨数据库迁移策略 |
| debugging-toolkit | [`workbuddy/official_experts/external_plugins/debugging-toolkit`](../../../workbuddy/official_experts/external_plugins/debugging-toolkit/) | 代码质量与调试 | debugging-toolkit | 4 | 交互式调试、开发者体验优化和智能调试工作流 |
| dependency-management | [`workbuddy/official_experts/external_plugins/dependency-management`](../../../workbuddy/official_experts/external_plugins/dependency-management/) | 安全合规 | dependency-management | 3 | 依赖审计、版本管理和安全漏洞扫描 |
| deployment-strategies | [`workbuddy/official_experts/external_plugins/deployment-strategies`](../../../workbuddy/official_experts/external_plugins/deployment-strategies/) | 云原生与运维 | deployment-strategies | 3 | 部署模式、回滚自动化和基础设施模板 |
| deployment-validation | [`workbuddy/official_experts/external_plugins/deployment-validation`](../../../workbuddy/official_experts/external_plugins/deployment-validation/) | 云原生与运维 | deployment-validation | 3 | 部署前检查、配置验证和部署就绪性评估 |
| developer-essentials | [`workbuddy/official_experts/external_plugins/developer-essentials`](../../../workbuddy/official_experts/external_plugins/developer-essentials/) | 技能合集 | developer-essentials | 13 | 包含 Git 工作流、SQL 优化、错误处理、代码审查、端到端测试、身份认证、调试和 Monorepo 管理的核心开发技能集 |
| developer-growth-analysis | [`workbuddy/official_experts/external_plugins/developer-growth-analysis`](../../../workbuddy/official_experts/external_plugins/developer-growth-analysis/) | 项目管理与协作 | developer-growth-analysis | 2 | 分析你最近的 Claude Code 聊天历史，识别编码模式、发现开发能力缺口和需要改进的领域，从 HackerNews 精选相关学习资源，并自动将个性化成长报告发送到你的 Slack 私信。 |
| distributed-debugging | [`workbuddy/official_experts/external_plugins/distributed-debugging`](../../../workbuddy/official_experts/external_plugins/distributed-debugging/) | 代码质量与调试 | distributed-debugging | 4 | 分布式系统追踪与微服务调试工具 |
| documentation-generation | [`workbuddy/official_experts/external_plugins/documentation-generation`](../../../workbuddy/official_experts/external_plugins/documentation-generation/) | 文档与知识 | documentation-generation | 10 | OpenAPI规范生成、Mermaid图表创建、教程编写、API参考文档 |
| domain-name-brainstormer | [`workbuddy/official_experts/external_plugins/domain-name-brainstormer`](../../../workbuddy/official_experts/external_plugins/domain-name-brainstormer/) | 营销与销售 | domain-name-brainstormer | 2 | 为项目生成创意域名并检查多个顶级域名（包括 .com、.io、.dev 和 .ai 等）的可用性 |
| error-debugging | [`workbuddy/official_experts/external_plugins/error-debugging`](../../../workbuddy/official_experts/external_plugins/error-debugging/) | 代码质量与调试 | error-debugging | 6 | 错误分析、堆栈追踪调试和多智能体问题诊断 |
| error-diagnostics | [`workbuddy/official_experts/external_plugins/error-diagnostics`](../../../workbuddy/official_experts/external_plugins/error-diagnostics/) | 代码质量与调试 | error-diagnostics | 6 | 错误追踪、根因分析及生产系统智能调试 |
| framework-migration | [`workbuddy/official_experts/external_plugins/framework-migration`](../../../workbuddy/official_experts/external_plugins/framework-migration/) | 后端与架构 | framework-migration | 10 | 框架升级、迁移规划与架构转型工作流 |
| frontend-design-pro | [`workbuddy/official_experts/external_plugins/frontend-design-pro`](../../../workbuddy/official_experts/external_plugins/frontend-design-pro/) | 设计与视觉 | frontend design ui-ux tailwind colors typography accessibility moodboard skills frontend-design-pro | 18 | Advanced frontend design plugin with interactive wizard, trend research, moodboard creation, color/typography selection, and browser-based inspiration analysis |
| frontend-mobile-development | [`workbuddy/official_experts/external_plugins/frontend-mobile-development`](../../../workbuddy/official_experts/external_plugins/frontend-mobile-development/) | 语言与平台开发 | frontend-mobile-development | 8 | 跨平台前端 UI 开发和移动应用实现 |
| frontend-mobile-security | [`workbuddy/official_experts/external_plugins/frontend-mobile-security`](../../../workbuddy/official_experts/external_plugins/frontend-mobile-security/) | 安全合规 | frontend-mobile-security | 5 | 前端和移动开发专业安全代理。包括 XSS 漏洞扫描、安全编码实践、WebView 安全、移动认证，以及专注安全的现代 React/Next.js 开发。 |
| full-stack-orchestration | [`workbuddy/official_experts/external_plugins/full-stack-orchestration`](../../../workbuddy/official_experts/external_plugins/full-stack-orchestration/) | 后端与架构 | full-stack-orchestration | 6 | 编排全栈功能开发，配备测试自动化、性能工程、安全审计和部署的专业代理。支持 CI/CD 流水线、GitOps 工作流、可观测性和渐进式交付策略。 |
| functional-programming | [`workbuddy/official_experts/external_plugins/functional-programming`](../../../workbuddy/official_experts/external_plugins/functional-programming/) | 语言与平台开发 | functional-programming | 3 | 函数式编程语言专家代理，包括 Haskell 和 Elixir。提供高级类型系统、纯函数式设计、OTP 模式、并发、容错分布式系统和高可靠性软件开发。 |
| game-development | [`workbuddy/official_experts/external_plugins/game-development`](../../../workbuddy/official_experts/external_plugins/game-development/) | 语言与平台开发 | game-development | 5 | Unity游戏开发与C#脚本编程，Minecraft服务器插件开发（支持Bukkit/Spigot API） |
| git-pr-workflows | [`workbuddy/official_experts/external_plugins/git-pr-workflows`](../../../workbuddy/official_experts/external_plugins/git-pr-workflows/) | 项目管理与协作 | git-pr-workflows | 5 | Git 工作流自动化、拉取请求增强和团队入职流程 |
| hooks-automation | [`workbuddy/official_experts/external_plugins/hooks-automation`](../../../workbuddy/official_experts/external_plugins/hooks-automation/) | 自动化钩子 | hooks automation automation build-on-change dependency-checker slack-notifications hooks-automation | 4 | Automation Hooks - Event-driven automation hooks |
| hooks-development | [`workbuddy/official_experts/external_plugins/hooks-development`](../../../workbuddy/official_experts/external_plugins/hooks-development/) | 自动化钩子 | hooks automation development change-tracker file-backup lint-on-save smart-formatting hooks-development | 5 | Development Hooks - Event-driven automation hooks |
| hooks-formatting | [`workbuddy/official_experts/external_plugins/hooks-formatting`](../../../workbuddy/official_experts/external_plugins/hooks-formatting/) | 自动化钩子 | hooks automation formatting format-javascript-files format-python-files hooks-formatting | 3 | Formatting Hooks - Event-driven automation hooks |
| hooks-git | [`workbuddy/official_experts/external_plugins/hooks-git`](../../../workbuddy/official_experts/external_plugins/hooks-git/) | 自动化钩子 | hooks automation git auto-git-add git-add-changes smart-commit hooks-git | 4 | Git Hooks - Event-driven automation hooks |
| hooks-notifications | [`workbuddy/official_experts/external_plugins/hooks-notifications`](../../../workbuddy/official_experts/external_plugins/hooks-notifications/) | 自动化钩子 | hooks automation notifications discord-detailed-notifications discord-error-notifications discord-notifications notify-before-bash simple-notifications slack-detailed-notifications slack-error-noti... | 11 | Notification Hooks - Event-driven automation hooks |
| hooks-performance | [`workbuddy/official_experts/external_plugins/hooks-performance`](../../../workbuddy/official_experts/external_plugins/hooks-performance/) | 自动化钩子 | hooks automation performance performance-monitor hooks-performance | 2 | Performance Hooks - Event-driven automation hooks |
| hooks-security | [`workbuddy/official_experts/external_plugins/hooks-security`](../../../workbuddy/official_experts/external_plugins/hooks-security/) | 自动化钩子 | hooks automation security file-protection file-protection-hook security-scanner hooks-security | 4 | Security Hooks - Event-driven automation hooks |
| hooks-testing | [`workbuddy/official_experts/external_plugins/hooks-testing`](../../../workbuddy/official_experts/external_plugins/hooks-testing/) | 自动化钩子 | hooks automation testing run-tests-after-changes test-runner hooks-testing | 3 | Testing Hooks - Event-driven automation hooks |
| hr-legal-compliance | [`workbuddy/official_experts/external_plugins/hr-legal-compliance`](../../../workbuddy/official_experts/external_plugins/hr-legal-compliance/) | 安全合规 | hr-legal-compliance | 5 | 人力资源政策文档、法律合规模板（GDPR/SOC2/HIPAA）、雇佣合同及监管文件 |
| image-enhancer | [`workbuddy/official_experts/external_plugins/image-enhancer`](../../../workbuddy/official_experts/external_plugins/image-enhancer/) | 设计与视觉 | image-enhancer | 2 | 通过提升分辨率、锐度和清晰度来改善图像和截图质量，适用于专业演示文稿和文档制作。 |
| incident-response | [`workbuddy/official_experts/external_plugins/incident-response`](../../../workbuddy/official_experts/external_plugins/incident-response/) | 云原生与运维 | incident-response | 8 | 生产事故管理、分级处理工作流和自动化事故解决方案 |
| internal-comms | [`workbuddy/official_experts/external_plugins/internal-comms`](../../../workbuddy/official_experts/external_plugins/internal-comms/) | 项目管理与协作 | internal-comms | 7 | 帮助撰写内部沟通文档，包括三要素更新（进展/计划/问题）、公司通讯、常见问题解答、状态报告和项目更新，遵循公司特定格式规范。 |
| interview | [`workbuddy/official_experts/external_plugins/interview`](../../../workbuddy/official_experts/external_plugins/interview/) | 项目管理与协作 | commands slash-commands interview planning specification interview | 2 | Interview command for fleshing out big feature plans and specifications |
| invoice-organizer | [`workbuddy/official_experts/external_plugins/invoice-organizer`](../../../workbuddy/official_experts/external_plugins/invoice-organizer/) | 商业与办公 | invoice-organizer | 2 | 发票整理工具 |
| javascript-typescript | [`workbuddy/official_experts/external_plugins/javascript-typescript`](../../../workbuddy/official_experts/external_plugins/javascript-typescript/) | 语言与平台开发 | javascript-typescript | 8 | JavaScript 和 TypeScript 开发，支持 ES6+、Node.js、React 及现代 Web 框架 |
| julia-development | [`workbuddy/official_experts/external_plugins/julia-development`](../../../workbuddy/official_experts/external_plugins/julia-development/) | 语言与平台开发 | julia-development | 2 | 现代 Julia 开发工具，支持 Julia 1.10+ 版本、包管理、科学计算、高性能数值代码和生产环境最佳实践 |
| jvm-languages | [`workbuddy/official_experts/external_plugins/jvm-languages`](../../../workbuddy/official_experts/external_plugins/jvm-languages/) | 语言与平台开发 | jvm-languages | 4 | JVM 语言开发，包括 Java、Scala 和 C#，涵盖企业级模式和框架 |
| kubernetes-operations | [`workbuddy/official_experts/external_plugins/kubernetes-operations`](../../../workbuddy/official_experts/external_plugins/kubernetes-operations/) | 云原生与运维 | kubernetes-operations | 19 | Kubernetes 清单生成、网络配置、安全策略、可观测性配置、GitOps 工作流和自动扩缩容 |
| lead-research-assistant | [`workbuddy/official_experts/external_plugins/lead-research-assistant`](../../../workbuddy/official_experts/external_plugins/lead-research-assistant/) | 营销与销售 | lead-research-assistant | 2 | 通过分析您的产品、搜索目标公司并提供可行的联系策略，识别和筛选高质量潜在客户。 |
| llm-application-dev | [`workbuddy/official_experts/external_plugins/llm-application-dev`](../../../workbuddy/official_experts/external_plugins/llm-application-dev/) | AI 与 MCP | llm-application-dev | 23 | 构建生产就绪的 LLM 应用、高级 RAG 系统和智能代理。包括向量搜索、多模态 AI、代理编排、提示工程和企业 AI 集成，以及全面的 AI 开发工作流。 |
| machine-learning-ops | [`workbuddy/official_experts/external_plugins/machine-learning-ops`](../../../workbuddy/official_experts/external_plugins/machine-learning-ops/) | AI 与 MCP | machine-learning-ops | 6 | 完整的 MLOps 工具包，配备 ML 工程、MLOps 基础设施和数据科学专业代理。构建生产 ML 流水线、实验跟踪、模型注册和自动化训练/部署工作流。 |
| mcp-builder | [`workbuddy/official_experts/external_plugins/mcp-builder`](../../../workbuddy/official_experts/external_plugins/mcp-builder/) | AI 与 MCP | mcp-builder | 11 | 指导创建高质量的 MCP（模型上下文协议）服务器,用于将外部 API 和服务与大语言模型集成,支持 Python 和 TypeScript 开发 |
| mcp-servers-docker | [`workbuddy/official_experts/external_plugins/mcp-servers-docker`](../../../workbuddy/official_experts/external_plugins/mcp-servers-docker/) | AI 与 MCP | mcp docker servers integrations utilities ai-task-management cloud-infrastructure api-development browser-automation web-search database productivity developer-tools file-system email-integration m... | 1 | Docker-based MCP servers from the official Docker MCP registry - includes 199+ verified servers |
| meeting-insights-analyzer | [`workbuddy/official_experts/external_plugins/meeting-insights-analyzer`](../../../workbuddy/official_experts/external_plugins/meeting-insights-analyzer/) | 商业与办公 | meeting-insights-analyzer | 2 | 分析会议记录以揭示行为模式，包括冲突回避、发言比例、填充词使用和领导风格。 |
| multi-platform-apps | [`workbuddy/official_experts/external_plugins/multi-platform-apps`](../../../workbuddy/official_experts/external_plugins/multi-platform-apps/) | 语言与平台开发 | multi-platform-apps | 8 | 跨平台应用开发,协调 Web、iOS、Android 和桌面端的实现 |
| nextjs-expert | [`workbuddy/official_experts/external_plugins/nextjs-expert`](../../../workbuddy/official_experts/external_plugins/nextjs-expert/) | 语言与平台开发 | nextjs react app-router server-components vercel skills nextjs-expert | 27 | Next.js development expertise with skills for App Router, Server Components, Route Handlers, Server Actions, and authentication patterns |
| observability-monitoring | [`workbuddy/official_experts/external_plugins/observability-monitoring`](../../../workbuddy/official_experts/external_plugins/observability-monitoring/) | 云原生与运维 | observability-monitoring | 11 | 指标收集、日志基础设施、分布式追踪、SLO 实施和监控仪表板 |
| obsidian-skills | [`workbuddy/official_experts/external_plugins/obsidian-skills`](../../../workbuddy/official_experts/external_plugins/obsidian-skills/) | 文档与知识 | skills obsidian obsidian-markdown obsidian-bases json-canvas wikilinks callouts embeds canvas bases obsidian-skills | 4 | Skills for working with Obsidian files - Markdown, Bases, and Canvas formats |
| payload | [`workbuddy/official_experts/external_plugins/payload`](../../../workbuddy/official_experts/external_plugins/payload/) | 语言与平台开发 | payload cms payload-cms nextjs typescript headless-cms payload | 14 | 为 Payload 开发提供全面指导的 Claude Code 技能，包含 TypeScript 模式、字段配置、钩子、访问控制和 API 示例。 |
| payment-processing | [`workbuddy/official_experts/external_plugins/payment-processing`](../../../workbuddy/official_experts/external_plugins/payment-processing/) | 语言与平台开发 | payment-processing | 6 | 支付网关集成,包含 Stripe 和 PayPal,实现结账流程、订阅计费和 PCI 合规性 |
| performance-testing-review | [`workbuddy/official_experts/external_plugins/performance-testing-review`](../../../workbuddy/official_experts/external_plugins/performance-testing-review/) | 代码质量与调试 | performance-testing-review | 5 | 性能分析、测试覆盖率审查和 AI 驱动的代码质量评估 |
| python-development | [`workbuddy/official_experts/external_plugins/python-development`](../../../workbuddy/official_experts/external_plugins/python-development/) | 语言与平台开发 | python-development | 10 | 现代 Python 开发工具，支持 Python 3.12+、Django、FastAPI、异步编程模式及生产环境最佳实践 |
| quantitative-trading | [`workbuddy/official_experts/external_plugins/quantitative-trading`](../../../workbuddy/official_experts/external_plugins/quantitative-trading/) | 商业与办公 | quantitative-trading | 5 | 量化分析、算法交易策略、金融建模、投资组合风险管理和回测 |
| raffle-winner-picker | [`workbuddy/official_experts/external_plugins/raffle-winner-picker`](../../../workbuddy/official_experts/external_plugins/raffle-winner-picker/) | 实用小工具 | raffle-winner-picker | 2 | 从列表、电子表格或 Google Sheets 中随机选择获奖者，用于抽奖和比赛，采用密码学安全的随机性确保公平。 |
| repomix-commands | [`workbuddy/official_experts/external_plugins/repomix-commands`](../../../workbuddy/official_experts/external_plugins/repomix-commands/) | 代码库分析与效率工具 | repomix commands pack productivity repomix-commands | 3 | 用于快速执行 Repomix 操作的斜杠命令。通过 /pack-local 和 /pack-remote 等简单命令打包本地和远程代码仓库。 |
| repomix-explorer | [`workbuddy/official_experts/external_plugins/repomix-explorer`](../../../workbuddy/official_experts/external_plugins/repomix-explorer/) | 代码库分析与效率工具 | repomix agent repository-analysis code-exploration ai repomix-explorer | 4 | 在 CodeBuddy Code 中使用 Repomix 能力探索和分析仓库结构 |
| repomix-mcp | [`workbuddy/official_experts/external_plugins/repomix-mcp`](../../../workbuddy/official_experts/external_plugins/repomix-mcp/) | 代码库分析与效率工具 | repomix mcp codebase-analysis ai github repomix-mcp | 2 | Repomix MCP 服务器，用于 AI 驱动的代码库分析。打包本地/远程仓库，搜索输出内容，读取文件并内置安全扫描。这是在 Claude Code 中启用所有 Repomix 功能的基础插件。 |
| scientific-skills | [`workbuddy/official_experts/external_plugins/scientific-skills`](../../../workbuddy/official_experts/external_plugins/scientific-skills/) | 技能合集 | scientific-skills | 929 | K-Dense 团队创建的 139 个即用型 Claude 科学技能综合集合。将 Claude 转变为您的 AI 研究助手，能够执行跨生物学、化学和医学等领域的复杂多步骤科学工作流程。 |
| security-compliance | [`workbuddy/official_experts/external_plugins/security-compliance`](../../../workbuddy/official_experts/external_plugins/security-compliance/) | 安全合规 | security-compliance | 3 | SOC2、HIPAA 和 GDPR 合规性验证、密钥扫描、合规性检查清单和监管文档 |
| seo-analysis-monitoring | [`workbuddy/official_experts/external_plugins/seo-analysis-monitoring`](../../../workbuddy/official_experts/external_plugins/seo-analysis-monitoring/) | 营销与销售 | seo-analysis-monitoring | 4 | SEO 内容新鲜度分析、关键词竞食检测和权威建设 |
| seo-content-creation | [`workbuddy/official_experts/external_plugins/seo-content-creation`](../../../workbuddy/official_experts/external_plugins/seo-content-creation/) | 营销与销售 | seo-content-creation | 4 | SEO 内容创作、规划与质量审计工具，支持 E-E-A-T 优化 |
| seo-technical-optimization | [`workbuddy/official_experts/external_plugins/seo-technical-optimization`](../../../workbuddy/official_experts/external_plugins/seo-technical-optimization/) | 营销与销售 | seo-technical-optimization | 5 | 技术SEO优化,包括元标签、关键词、结构和精选摘要 |
| shell-scripting | [`workbuddy/official_experts/external_plugins/shell-scripting`](../../../workbuddy/official_experts/external_plugins/shell-scripting/) | 语言与平台开发 | shell-scripting | 6 | 生产级 Bash 脚本编写，包含防御性编程、POSIX 合规性和全面测试 |
| skill-creator | [`workbuddy/official_experts/external_plugins/skill-creator`](../../../workbuddy/official_experts/external_plugins/skill-creator/) | 技能合集 | skill-creator | 19 | 提供创建高效 Claude 技能的指南,通过专业知识、工作流程和工具集成来扩展 AI 助手的能力 |
| slack-gif-creator | [`workbuddy/official_experts/external_plugins/slack-gif-creator`](../../../workbuddy/official_experts/external_plugins/slack-gif-creator/) | 实用小工具 | slack-gif-creator | 8 | 创建针对 Slack 优化的动画 GIF,提供文件大小约束验证和可组合的动画基元。 |
| startup-business-analyst | [`workbuddy/official_experts/external_plugins/startup-business-analyst`](../../../workbuddy/official_experts/external_plugins/startup-business-analyst/) | 商业与办公 | startup-business-analyst | 13 | 面向初创企业的综合业务分析工具，提供市场规模分析（TAM/SAM/SOM）、财务建模、团队规划和战略研究功能 |
| superpowers | [`workbuddy/official_experts/external_plugins/superpowers`](../../../workbuddy/official_experts/external_plugins/superpowers/) | 技能合集 | skills tdd debugging collaboration best-practices workflows superpowers | 48 | Claude Code 核心技能库：包含测试驱动开发、系统化调试、协作模式和经过验证的技术方法 |
| superpowers-chrome | [`workbuddy/official_experts/external_plugins/superpowers-chrome`](../../../workbuddy/official_experts/external_plugins/superpowers-chrome/) | 代码库分析与效率工具 | chrome browser automation devtools cdp websocket superpowers-chrome | 32 | 超轻量级 Chrome DevTools Protocol MCP 服务器，支持自动捕获。通过 Chrome DevTools Protocol 实现直接浏览器控制，零依赖，API 简单易用。 |
| systems-programming | [`workbuddy/official_experts/external_plugins/systems-programming`](../../../workbuddy/official_experts/external_plugins/systems-programming/) | 语言与平台开发 | systems-programming | 9 | 使用 Rust、Go、C 和 C++ 进行系统编程，适用于性能关键和底层开发 |
| tailored-resume-generator | [`workbuddy/official_experts/external_plugins/tailored-resume-generator`](../../../workbuddy/official_experts/external_plugins/tailored-resume-generator/) | 商业与办公 | tailored-resume-generator | 2 | 分析职位描述并生成量身定制的简历，突出相关经验、技能和成就，最大化面试机会。 |
| taskmaster | [`workbuddy/official_experts/external_plugins/taskmaster`](../../../workbuddy/official_experts/external_plugins/taskmaster/) | 项目管理与协作 | task-management ai workflow orchestration automation mcp development productivity taskmaster | 53 | Claude Code 插件 - 基于AI的任务管理系统，提供命令、代理和 MCP 集成 |
| tdd-workflows | [`workbuddy/official_experts/external_plugins/tdd-workflows`](../../../workbuddy/official_experts/external_plugins/tdd-workflows/) | 代码质量与调试 | tdd-workflows | 7 | 测试驱动开发方法论,提供红-绿-重构循环和代码审查 |
| team-collaboration | [`workbuddy/official_experts/external_plugins/team-collaboration`](../../../workbuddy/official_experts/external_plugins/team-collaboration/) | 项目管理与协作 | team-collaboration | 4 | 团队工作流、问题管理、站会自动化和开发者体验优化 |
| template-skill | [`workbuddy/official_experts/external_plugins/template-skill`](../../../workbuddy/official_experts/external_plugins/template-skill/) | 技能合集 | template-skill | 2 | 一个演示如何创建新 Claude 技能的结构和格式的模板技能 |
| theme-factory | [`workbuddy/official_experts/external_plugins/theme-factory`](../../../workbuddy/official_experts/external_plugins/theme-factory/) | 设计与视觉 | theme-factory | 14 | 为演示文稿、文档、报告和 HTML 落地页等制品应用专业的字体和配色主题，提供 10 套预设主题方案。 |
| ui-ux-pro-max | [`workbuddy/official_experts/external_plugins/ui-ux-pro-max-skill`](../../../workbuddy/official_experts/external_plugins/ui-ux-pro-max-skill/) | 设计与视觉 | ui ux design styles typography color-palette accessibility charts components ui-ux-pro-max | 31 | AI-powered UI/UX design system generator with 100+ industry-specific reasoning rules, 57 UI styles, 95+ color palettes, 56 font pairings, and intelligent design recommendations across 12 tech stacks. |
| unit-testing | [`workbuddy/official_experts/external_plugins/unit-testing`](../../../workbuddy/official_experts/external_plugins/unit-testing/) | 代码质量与调试 | unit-testing | 4 | Python 和 JavaScript 的单元测试与集成测试自动化，支持调试功能 |
| video-downloader | [`workbuddy/official_experts/external_plugins/video-downloader`](../../../workbuddy/official_experts/external_plugins/video-downloader/) | 实用小工具 | video-downloader | 3 | 从 YouTube 和其他平台下载视频，支持离线观看、编辑或存档，提供多种格式和画质选项。 |
| web-scripting | [`workbuddy/official_experts/external_plugins/web-scripting`](../../../workbuddy/official_experts/external_plugins/web-scripting/) | 语言与平台开发 | web-scripting | 3 | 使用 PHP 和 Ruby 进行 Web 脚本开发，支持 Web 应用、CMS 开发和后端服务 |
| webapp-testing | [`workbuddy/official_experts/external_plugins/webapp-testing`](../../../workbuddy/official_experts/external_plugins/webapp-testing/) | 代码质量与调试 | webapp-testing | 7 | 使用 Playwright 测试本地 Web 应用，支持验证前端功能、调试 UI 行为和捕获浏览器截图。 |
