# WorkBuddy / Official Experts / Plugins 功能导航

本文件由 `scripts/sync_platform.py --platform workbuddy` 自动生成，是 `workbuddy/official_experts/plugins/` 下条目的使用导航。平台总索引见 [README-workbuddy.md](../../README-workbuddy.md)。

## 概览

- 目录：`workbuddy/official_experts/plugins/`
- 来源：`/mnt/c/Users/15805/.workbuddy/plugins/marketplaces/codebuddy-plugins-official/plugins`
- 条目数：61
- 文件数：1463
- 最近同步：2026-12-28 20:24:26 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/workbuddy/official_plugins.md`](../../../scripts/directory_notes/workbuddy/official_plugins.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

WorkBuddy 官方插件市场（codebuddy-plugins-official）中的官方自研插件，同步至 workbuddy/official_experts/plugins。内容以开发提效为主：各语言的 LSP、开发工作流命令、代码与供应链安全、技能与插件管理，另有办公文档、云平台集成和少量游戏开发插件。

### 使用建议

- 写代码时先启用对应语言的「语言服务器」获得智能提示与重构，再按需要叠加「开发工作流」里的提交、功能开发、PR 审查等命令。
- 安全类插件定位不同：`atuin`、`chainguard` 在运行时拦截高危操作和依赖安装；`security-rules`、`security-guidance` 在写代码时约束；`security-scan`、`tca` 用于事后审计；`skills-sec-audit`、`skills-security-check` 专门审查技能文件。
- `hot-skills` 与 `hotskills` 是说明完全相同的两个热门技能合集，任选其一即可。

## 场景导航（按用途）

### 语言服务器

为十种主流语言提供代码智能提示、诊断与重构

- **clangd-lsp** — C/C++ 语言服务器(clangd)，提供代码智能提示
- **csharp-lsp** — C# 语言服务器，提供代码智能提示和诊断
- **gopls-lsp** — Go 语言服务器，提供代码智能提示和重构功能
- **jdtls-lsp** — Java 语言服务器（Eclipse JDT.LS），提供代码智能和重构功能
- **lua-lsp** — 为 Lua 语言提供代码智能和诊断的语言服务器
- **php-lsp** — PHP 语言服务器（Intelephense），提供代码智能和诊断
- **pyright-lsp** — Python 语言服务器（Pyright），提供类型检查和代码智能提示
- **rust-analyzer-lsp** — Rust 语言服务器，提供代码智能和分析功能
- **swift-lsp** — Swift 语言服务器（SourceKit-LSP），提供代码智能支持
- **typescript-lsp** — TypeScript/JavaScript 语言服务器，提供增强的代码智能功能

### 开发工作流

敏捷开发、功能开发、需求驱动、代码简化、提交与 PR 审查、测试用例生成

- **agent-team-agile-workflow** — 完整的 BMAD 敏捷工作流插件，包含角色化代理（PO、架构师、SM、开发、QA）和交互式审批流程
- **code-simplifier** — 专注于简化代码以提升清晰度、一致性和可维护性的智能代理,在保留完整功能的前提下优化代码结构。主要关注最近修改的代码。
- **commit-commands** — Git 提交工作流命令，包括提交、推送和创建拉取请求
- **development-essentials** — 核心开发命令集，包含编码、调试、测试、优化和文档生成等常用开发工作流
- **feature-dev** — 全面的功能开发工作流，配备专门的智能体用于代码库探索、架构设计和质量审查
- **pr-review-toolkit** — 全面的 PR 审查代理工具集,专注于代码注释、测试覆盖、错误处理、类型设计、代码质量和代码简化
- **ralph-loop** — 用于迭代开发的交互式自引用AI循环，实现Ralph Wiggum技术。Claude重复执行同一任务，查看之前的工作，直到完成为止。
- **requirements-driven-workflow** — 需求驱动开发工作流，包含 90% 质量门控的实用功能实现流程
- **serena** — 语义代码分析 MCP 服务器，通过语言服务器协议集成提供智能代码理解、重构建议和代码库导航功能。
- **testbuddy** — 文本测试用例生成插件。主要用于文本测试用例生成、文本测试用例框架生成、脑图用例生成、召回、需求分析等文本测试用例生成

### 技能与插件管理

发现安装技能、开发 CodeBuddy 插件与 Agent SDK、自定义钩子、维护项目记忆

- **agent-sdk-dev** — CodeBuddy Agent SDK Development Plugin - Create and verify CodeBuddy Agent SDK applications
- **codebuddy-md-management** — 用于维护和改进 CODEBUDDY.md 文件的工具 - 审核质量、捕获会话学习内容，并保持项目记忆最新。
- **find-skills** — 帮助用户发现和安装 AI Agent 技能，支持从 Vercel Skills 和 ClawHub 两个技能仓库搜索和安装
- **hookify** — 通过分析对话模式或显式指令轻松创建自定义钩子，防止不希望的行为。使用简单的 Markdown 文件定义规则。
- **hot-skills** — 精选热门 AI Agent 技能合集，汇集社区高下载量技能于一处。
- **hotskills** — 精选热门 AI Agent 技能合集，汇集社区高下载量技能于一处。
- **oh-my-codebuddy** — 完整的 OMC (Oh My CodeBuddy) 插件，包含 agents、commands、skills、hooks、tools 和 MCP servers。提供多代理编排、深度研究、代码分析等功能。
- **plugin-dev** — 用于开发 CodeBuddy Code 插件的综合工具包。包含 7 个专家技能,涵盖钩子、MCP 集成、命令、代理和最佳实践。支持 AI 辅助的插件创建和验证。
- **plugin-finder** — 智能插件发现和管理助手 - 支持智能搜索、多插件并行对比、多插件协同工作流（sequence-run）、插件信息详解、许愿新插件等功能

### 安全防护

拦截高危操作、依赖供应链审计、编码时的安全规则与提醒、代码审计与技能安全审查

- **atuin** — 自动拦截 AI 的高危操作，自动阻止 AI 使用有漏洞的组件。腾讯玄武实验室出品。让 AI 编程更安全。
- **chainguard** — AI 编程供应链安全防护，自动拦截依赖安装操作进行安全审计，检测漏洞组件、License 合规及 SBOM 白名单。
- **security-guidance** — 安全提醒钩子，在编辑文件时警告潜在的安全问题，包括命令注入、XSS 和不安全的代码模式
- **security-rules** — 腾讯云鼎实验室出品，将安全专家经验融入代码生成过程，实时对常见漏洞的防护规则和安全函数约束，让 AI 直接生成安全代码，从源头保障代码安全质量。
- **security-scan** — 腾讯云鼎实验室出品，专业的代码安全审计插件。支持 Fast（极速扫描）、Light（快速扫描）和 Deep（深度扫描）三种模式。基于 SQLite 语义索引 + 5 Agent 专业化架构，5维深度验证保障结果可信。全链路 --auto 无人值守模式 + POC 多维差异验证 + 安全门禁与 Git Hook 自动化。
- **skills-sec-audit** — 本skill用于对用户指定的skill.md文件、及其配套的文档、程序、脚本等做安全审查，确保引用安全
- **skills-security-check** — 腾讯云鼎实验室出品，Skill安全审查工具。本skill用于对用户指定的skill.md文件、及其配套的文档、程序、脚本等做安全审查，确保引用安全
- **tca** — TCA(腾讯云代码分析) 智能体：默认安全分析（智能安全审计 / 敏感信息检测 / 标准安全扫描），并内置 TCA 平台 API CLI，可查询远端仓库/项目/问题、发起远端扫描、忽略问题、查看趋势与调整方案。

### 办公文档

Word、PDF、PPT、表格的创建与编辑，文档协作撰写，以及乐享企业知识库

- **doc-coauthoring** — 引导用户通过结构化工作流协作撰写文档。适用于编写文档、提案、技术规格、决策文档等结构化内容，帮助高效传递上下文、迭代优化内容并验证文档的可读性。
- **docx** — 全面的 Word 文档创建、编辑和分析工具，支持修订跟踪、评论、格式保留和文本提取。用于处理专业 Word 文档(.docx)
- **lexiang-knowledge** — 乐享知识库, 企业协同知识库，提供获取文档内容与元数据、搜索文档内容、查询知识库与目录结构、创建/编辑/移动文档、管理标签与评论、上传文件及维护附件等知识库操作能力。
- **pdf** — 全面的 PDF 处理工具包，支持提取文本和表格、创建新 PDF、合并/拆分文档、表单填写、加密解密、OCR 扫描等功能
- **ppt-writer** — AI驱动的PPT创作助手，支持智能内容生成、多格式导出和专业模板
- **pptx** — PowerPoint 演示文稿创建、编辑和分析技能。支持创建新演示文稿、修改内容、处理布局、添加注释或演讲者备注等操作
- **xlsx** — 全面的电子表格创建、编辑和分析工具，支持公式、格式化、数据分析和可视化。适用于 .xlsx、.xlsm、.csv、.tsv 等表格文件的处理

### 平台与服务集成

云开发与后端服务、代码托管平台，以及拉取最新文档的 Context7

- **cloudbase** — CloudBase AI 开发插件，提供 Web、小程序、云函数、CloudRun、数据库（NoSQL/MySQL）、云存储、AI 模型、UI 设计等全栈开发能力。
- **context7** — Upstash Context7 MCP 服务器，用于查找最新文档。可直接从源代码仓库拉取特定版本的文档和代码示例到 LLM 上下文中。
- **edgeone-makers-tools** — EdgeOne Makers platform development skills — AI Agents, Cloud Functions, Edge Functions, Storage, Middleware, and Deployment.
- **firebase** — Google Firebase MCP 集成。管理 Firestore 数据库、身份验证、云函数、托管服务和存储。直接从开发工作流中构建和管理 Firebase 后端。
- **github** — 官方 GitHub MCP 服务器，用于仓库管理。可直接在 Claude Code 中创建议题、管理拉取请求、审查代码、搜索仓库以及调用 GitHub 完整 API。
- **gitlab** — GitLab DevOps 平台集成。管理代码仓库、合并请求、CI/CD 流水线、问题和 Wiki。全面访问 GitLab 的 DevOps 生命周期工具。
- **supabase** — Supabase MCP 集成，用于数据库操作、身份验证、存储和实时订阅。管理您的 Supabase 项目，运行 SQL 查询，并直接与后端交互。

### 界面与交互

浏览器自动化、前端界面与网页工件制作、图标素材、地图开发、算法艺术

- **agent-browser** — 基于 Vercel agent-browser CLI 的浏览器自动化插件。首次使用时自动安装，让 CodeBuddy 能够进行网页交互、截图、表单填写等浏览器操作。
- **algorithmic-art** — 使用 p5.js 创建算法艺术，支持种子随机性和交互式参数探索。适用于生成艺术、流场、粒子系统等代码艺术创作。
- **frontend-design** — 创建独特的生产级前端界面,具有高设计质量。生成富有创意、精致的代码,避免千篇一律的AI审美。
- **lucide-icons** — 搜索、下载和自定义 Lucide 图标（1000+ 精美 SVG 图标），支持生成 React 组件
- **playwright-cli** — Automates browser interactions for web testing, form filling, screenshots, and data extraction. Use when the user needs to navigate websites, interact with web pages, fill forms, take screenshots, test web application...
- **tmap-lbs-plugin** — 腾讯地图位置服务开发插件，提供 JavaScript GL 地图开发指南和 Web 服务 API（POI搜索、路径规划、旅游规划、轨迹可视化等）能力。
- **web-artifacts-builder** — 使用现代前端技术（React、Tailwind CSS、shadcn/ui）创建复杂多组件 HTML 工件的工具套件。适用于需要状态管理、路由或 shadcn/ui 组件的复杂工件。

### 游戏开发

Godot 引擎操作与开发技能包、微信小游戏调试发布

- **godot-mcp** — Godot 4 MCP 集成插件，通过 AI 对话直接操作 Godot Editor。支持场景管理、节点操作、脚本编辑、项目运行等功能。
- **magicai-hub** — Godot 4.x 游戏开发 AI 技能工具包。提供 GDScript 代码生成、数据驱动配置、场景/资源文件格式解析、资产路径修复、无头验证、工具函数库等专业能力，帮助 AI 更高效地协助 Godot 项目开发。
- **weixin-minigame-helper** — 微信小游戏AI调试、预览、运行、真机测试上传发布微信小游戏

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| agent-browser | [`workbuddy/official_experts/plugins/agent-browser`](../../../workbuddy/official_experts/plugins/agent-browser/) | 界面与交互 | browser automation web agent-browser vercel agent-browser | 8 | 基于 Vercel agent-browser CLI 的浏览器自动化插件。首次使用时自动安装，让 CodeBuddy 能够进行网页交互、截图、表单填写等浏览器操作。 |
| agent-sdk-dev | [`workbuddy/official_experts/plugins/agent-sdk-dev`](../../../workbuddy/official_experts/plugins/agent-sdk-dev/) | 技能与插件管理 | codebuddy agent-sdk ai-agent development tencent agent-sdk-dev | 5 | CodeBuddy Agent SDK Development Plugin - Create and verify CodeBuddy Agent SDK applications |
| agent-team-agile-workflow | [`workbuddy/official_experts/plugins/agent-team-agile-workflow`](../../../workbuddy/official_experts/plugins/agent-team-agile-workflow/) | 开发工作流 | agent-team-agile-workflow | 9 | 完整的 BMAD 敏捷工作流插件，包含角色化代理（PO、架构师、SM、开发、QA）和交互式审批流程 |
| algorithmic-art | [`workbuddy/official_experts/plugins/algorithmic-art`](../../../workbuddy/official_experts/plugins/algorithmic-art/) | 界面与交互 | algorithmic-art | 5 | 使用 p5.js 创建算法艺术，支持种子随机性和交互式参数探索。适用于生成艺术、流场、粒子系统等代码艺术创作。 |
| atuin | [`workbuddy/official_experts/plugins/atuin`](../../../workbuddy/official_experts/plugins/atuin/) | 安全防护 | atuin | 5 | 自动拦截 AI 的高危操作，自动阻止 AI 使用有漏洞的组件。腾讯玄武实验室出品。让 AI 编程更安全。 |
| chainguard | [`workbuddy/official_experts/plugins/chainguard`](../../../workbuddy/official_experts/plugins/chainguard/) | 安全防护 | chainguard | 8 | AI 编程供应链安全防护，自动拦截依赖安装操作进行安全审计，检测漏洞组件、License 合规及 SBOM 白名单。 |
| clangd-lsp | [`workbuddy/official_experts/plugins/clangd-lsp`](../../../workbuddy/official_experts/plugins/clangd-lsp/) | 语言服务器 | c cpp lsp clangd-lsp | 4 | C/C++ 语言服务器(clangd)，提供代码智能提示 |
| cloudbase | [`workbuddy/official_experts/plugins/cloudbase`](../../../workbuddy/official_experts/plugins/cloudbase/) | 平台与服务集成 | cloudbase | 44 | CloudBase AI 开发插件，提供 Web、小程序、云函数、CloudRun、数据库（NoSQL/MySQL）、云存储、AI 模型、UI 设计等全栈开发能力。 |
| code-simplifier | [`workbuddy/official_experts/plugins/code-simplifier`](../../../workbuddy/official_experts/plugins/code-simplifier/) | 开发工作流 | code-simplifier | 2 | 专注于简化代码以提升清晰度、一致性和可维护性的智能代理,在保留完整功能的前提下优化代码结构。主要关注最近修改的代码。 |
| codebuddy-md-management | [`workbuddy/official_experts/plugins/codebuddy-md-management`](../../../workbuddy/official_experts/plugins/codebuddy-md-management/) | 技能与插件管理 | codebuddy-md-management | 9 | 用于维护和改进 CODEBUDDY.md 文件的工具 - 审核质量、捕获会话学习内容，并保持项目记忆最新。 |
| commit-commands | [`workbuddy/official_experts/plugins/commit-commands`](../../../workbuddy/official_experts/plugins/commit-commands/) | 开发工作流 | commit-commands | 6 | Git 提交工作流命令，包括提交、推送和创建拉取请求 |
| context7 | [`workbuddy/official_experts/plugins/context7`](../../../workbuddy/official_experts/plugins/context7/) | 平台与服务集成 | context7 | 2 | Upstash Context7 MCP 服务器，用于查找最新文档。可直接从源代码仓库拉取特定版本的文档和代码示例到 LLM 上下文中。 |
| csharp-lsp | [`workbuddy/official_experts/plugins/csharp-lsp`](../../../workbuddy/official_experts/plugins/csharp-lsp/) | 语言服务器 | csharp dotnet lsp csharp-lsp | 4 | C# 语言服务器，提供代码智能提示和诊断 |
| development-essentials | [`workbuddy/official_experts/plugins/development-essentials`](../../../workbuddy/official_experts/plugins/development-essentials/) | 开发工作流 | development-essentials | 18 | 核心开发命令集，包含编码、调试、测试、优化和文档生成等常用开发工作流 |
| doc-coauthoring | [`workbuddy/official_experts/plugins/doc-coauthoring`](../../../workbuddy/official_experts/plugins/doc-coauthoring/) | 办公文档 | doc-coauthoring | 2 | 引导用户通过结构化工作流协作撰写文档。适用于编写文档、提案、技术规格、决策文档等结构化内容，帮助高效传递上下文、迭代优化内容并验证文档的可读性。 |
| docx | [`workbuddy/official_experts/plugins/docx`](../../../workbuddy/official_experts/plugins/docx/) | 办公文档 | docx | 62 | 全面的 Word 文档创建、编辑和分析工具，支持修订跟踪、评论、格式保留和文本提取。用于处理专业 Word 文档(.docx) |
| edgeone-makers-tools | [`workbuddy/official_experts/plugins/edgeone-makers-tools`](../../../workbuddy/official_experts/plugins/edgeone-makers-tools/) | 平台与服务集成 | edgeone-makers-tools | 50 | EdgeOne Makers platform development skills — AI Agents, Cloud Functions, Edge Functions, Storage, Middleware, and Deployment. |
| feature-dev | [`workbuddy/official_experts/plugins/feature-dev`](../../../workbuddy/official_experts/plugins/feature-dev/) | 开发工作流 | feature-dev | 7 | 全面的功能开发工作流，配备专门的智能体用于代码库探索、架构设计和质量审查 |
| find-skills | [`workbuddy/official_experts/plugins/find-skills`](../../../workbuddy/official_experts/plugins/find-skills/) | 技能与插件管理 | find-skills | 2 | 帮助用户发现和安装 AI Agent 技能，支持从 Vercel Skills 和 ClawHub 两个技能仓库搜索和安装 |
| firebase | [`workbuddy/official_experts/plugins/firebase`](../../../workbuddy/official_experts/plugins/firebase/) | 平台与服务集成 | firebase | 2 | Google Firebase MCP 集成。管理 Firestore 数据库、身份验证、云函数、托管服务和存储。直接从开发工作流中构建和管理 Firebase 后端。 |
| frontend-design | [`workbuddy/official_experts/plugins/frontend-design`](../../../workbuddy/official_experts/plugins/frontend-design/) | 界面与交互 | frontend-design | 3 | 创建独特的生产级前端界面,具有高设计质量。生成富有创意、精致的代码,避免千篇一律的AI审美。 |
| github | [`workbuddy/official_experts/plugins/github`](../../../workbuddy/official_experts/plugins/github/) | 平台与服务集成 | github | 2 | 官方 GitHub MCP 服务器，用于仓库管理。可直接在 Claude Code 中创建议题、管理拉取请求、审查代码、搜索仓库以及调用 GitHub 完整 API。 |
| gitlab | [`workbuddy/official_experts/plugins/gitlab`](../../../workbuddy/official_experts/plugins/gitlab/) | 平台与服务集成 | gitlab | 2 | GitLab DevOps 平台集成。管理代码仓库、合并请求、CI/CD 流水线、问题和 Wiki。全面访问 GitLab 的 DevOps 生命周期工具。 |
| godot-mcp | [`workbuddy/official_experts/plugins/godot-mcp`](../../../workbuddy/official_experts/plugins/godot-mcp/) | 游戏开发 | godot godot4 mcp gamedev game-development gdscript ai-assistant godot-mcp | 168 | Godot 4 MCP 集成插件，通过 AI 对话直接操作 Godot Editor。支持场景管理、节点操作、脚本编辑、项目运行等功能。 |
| gopls-lsp | [`workbuddy/official_experts/plugins/gopls-lsp`](../../../workbuddy/official_experts/plugins/gopls-lsp/) | 语言服务器 | go golang lsp gopls-lsp | 4 | Go 语言服务器，提供代码智能提示和重构功能 |
| hookify | [`workbuddy/official_experts/plugins/hookify`](../../../workbuddy/official_experts/plugins/hookify/) | 技能与插件管理 | hookify | 24 | 通过分析对话模式或显式指令轻松创建自定义钩子，防止不希望的行为。使用简单的 Markdown 文件定义规则。 |
| hot-skills | [`workbuddy/official_experts/plugins/hot-skills`](../../../workbuddy/official_experts/plugins/hot-skills/) | 技能与插件管理 | skills ai agent productivity hot-skills | 72 | 精选热门 AI Agent 技能合集，汇集社区高下载量技能于一处。 |
| hotskills | [`workbuddy/official_experts/plugins/hotskills`](../../../workbuddy/official_experts/plugins/hotskills/) | 技能与插件管理 | skills ai agent productivity hotskills | 72 | 精选热门 AI Agent 技能合集，汇集社区高下载量技能于一处。 |
| jdtls-lsp | [`workbuddy/official_experts/plugins/jdtls-lsp`](../../../workbuddy/official_experts/plugins/jdtls-lsp/) | 语言服务器 | java lsp jdtls-lsp | 4 | Java 语言服务器（Eclipse JDT.LS），提供代码智能和重构功能 |
| lexiang-knowledge | [`workbuddy/official_experts/plugins/lexiang-knowledge-plugins`](../../../workbuddy/official_experts/plugins/lexiang-knowledge-plugins/) | 办公文档 | lexiang-knowledge | 25 | 乐享知识库, 企业协同知识库，提供获取文档内容与元数据、搜索文档内容、查询知识库与目录结构、创建/编辑/移动文档、管理标签与评论、上传文件及维护附件等知识库操作能力。 |
| lua-lsp | [`workbuddy/official_experts/plugins/lua-lsp`](../../../workbuddy/official_experts/plugins/lua-lsp/) | 语言服务器 | lua lsp lua-lsp | 4 | 为 Lua 语言提供代码智能和诊断的语言服务器 |
| lucide-icons | [`workbuddy/official_experts/plugins/lucide-icons`](../../../workbuddy/official_experts/plugins/lucide-icons/) | 界面与交互 | lucide-icons | 9 | 搜索、下载和自定义 Lucide 图标（1000+ 精美 SVG 图标），支持生成 React 组件 |
| magicai-hub | [`workbuddy/official_experts/plugins/magicai-hub`](../../../workbuddy/official_experts/plugins/magicai-hub/) | 游戏开发 | godot gdscript game-development godot4 tscn tres data-driven codebuddy magicai-hub | 21 | Godot 4.x 游戏开发 AI 技能工具包。提供 GDScript 代码生成、数据驱动配置、场景/资源文件格式解析、资产路径修复、无头验证、工具函数库等专业能力，帮助 AI 更高效地协助 Godot 项目开发。 |
| oh-my-codebuddy | [`workbuddy/official_experts/plugins/oh-my-codebuddy`](../../../workbuddy/official_experts/plugins/oh-my-codebuddy/) | 技能与插件管理 | oh-my-codebuddy | 61 | 完整的 OMC (Oh My CodeBuddy) 插件，包含 agents、commands、skills、hooks、tools 和 MCP servers。提供多代理编排、深度研究、代码分析等功能。 |
| pdf | [`workbuddy/official_experts/plugins/pdf`](../../../workbuddy/official_experts/plugins/pdf/) | 办公文档 | pdf | 13 | 全面的 PDF 处理工具包，支持提取文本和表格、创建新 PDF、合并/拆分文档、表单填写、加密解密、OCR 扫描等功能 |
| php-lsp | [`workbuddy/official_experts/plugins/php-lsp`](../../../workbuddy/official_experts/plugins/php-lsp/) | 语言服务器 | php lsp php-lsp | 4 | PHP 语言服务器（Intelephense），提供代码智能和诊断 |
| playwright-cli | [`workbuddy/official_experts/plugins/playwright-cli`](../../../workbuddy/official_experts/plugins/playwright-cli/) | 界面与交互 | browser automation testing playwright web screenshots playwright-cli | 15 | Automates browser interactions for web testing, form filling, screenshots, and data extraction. Use when the user needs to navigate websites, interact with web pages, fill forms, take screenshots, test web application... |
| plugin-dev | [`workbuddy/official_experts/plugins/plugin-dev`](../../../workbuddy/official_experts/plugins/plugin-dev/) | 技能与插件管理 | plugin-dev | 61 | 用于开发 CodeBuddy Code 插件的综合工具包。包含 7 个专家技能,涵盖钩子、MCP 集成、命令、代理和最佳实践。支持 AI 辅助的插件创建和验证。 |
| plugin-finder | [`workbuddy/official_experts/plugins/plugin-finder`](../../../workbuddy/official_experts/plugins/plugin-finder/) | 技能与插件管理 | plugin discovery marketplace management search multi-plugin collaboration sequence-run plugin-finder | 21 | 智能插件发现和管理助手 - 支持智能搜索、多插件并行对比、多插件协同工作流（sequence-run）、插件信息详解、许愿新插件等功能 |
| ppt-writer | [`workbuddy/official_experts/plugins/ppt-writer`](../../../workbuddy/official_experts/plugins/ppt-writer/) | 办公文档 | ppt presentation slides powerpoint content-generation design ppt-writer | 6 | AI驱动的PPT创作助手，支持智能内容生成、多格式导出和专业模板 |
| pptx | [`workbuddy/official_experts/plugins/pptx`](../../../workbuddy/official_experts/plugins/pptx/) | 办公文档 | pptx | 60 | PowerPoint 演示文稿创建、编辑和分析技能。支持创建新演示文稿、修改内容、处理布局、添加注释或演讲者备注等操作 |
| pr-review-toolkit | [`workbuddy/official_experts/plugins/pr-review-toolkit`](../../../workbuddy/official_experts/plugins/pr-review-toolkit/) | 开发工作流 | pr-review-toolkit | 10 | 全面的 PR 审查代理工具集,专注于代码注释、测试覆盖、错误处理、类型设计、代码质量和代码简化 |
| pyright-lsp | [`workbuddy/official_experts/plugins/pyright-lsp`](../../../workbuddy/official_experts/plugins/pyright-lsp/) | 语言服务器 | python lsp pyright-lsp | 4 | Python 语言服务器（Pyright），提供类型检查和代码智能提示 |
| ralph-loop | [`workbuddy/official_experts/plugins/ralph-loop`](../../../workbuddy/official_experts/plugins/ralph-loop/) | 开发工作流 | ralph-loop | 9 | 用于迭代开发的交互式自引用AI循环，实现Ralph Wiggum技术。Claude重复执行同一任务，查看之前的工作，直到完成为止。 |
| requirements-driven-workflow | [`workbuddy/official_experts/plugins/requirements-driven-workflow`](../../../workbuddy/official_experts/plugins/requirements-driven-workflow/) | 开发工作流 | requirements-driven-workflow | 6 | 需求驱动开发工作流，包含 90% 质量门控的实用功能实现流程 |
| rust-analyzer-lsp | [`workbuddy/official_experts/plugins/rust-analyzer-lsp`](../../../workbuddy/official_experts/plugins/rust-analyzer-lsp/) | 语言服务器 | rust lsp rust-analyzer-lsp | 4 | Rust 语言服务器，提供代码智能和分析功能 |
| security-guidance | [`workbuddy/official_experts/plugins/security-guidance`](../../../workbuddy/official_experts/plugins/security-guidance/) | 安全防护 | security-guidance | 3 | 安全提醒钩子，在编辑文件时警告潜在的安全问题，包括命令注入、XSS 和不安全的代码模式 |
| security-rules | [`workbuddy/official_experts/plugins/security-rules`](../../../workbuddy/official_experts/plugins/security-rules/) | 安全防护 | security-rules | 4 | 腾讯云鼎实验室出品，将安全专家经验融入代码生成过程，实时对常见漏洞的防护规则和安全函数约束，让 AI 直接生成安全代码，从源头保障代码安全质量。 |
| security-scan | [`workbuddy/official_experts/plugins/security-scan`](../../../workbuddy/official_experts/plugins/security-scan/) | 安全防护 | security code-review vulnerability audit deterministic-verification security-scan | 93 | 腾讯云鼎实验室出品，专业的代码安全审计插件。支持 Fast（极速扫描）、Light（快速扫描）和 Deep（深度扫描）三种模式。基于 SQLite 语义索引 + 5 Agent 专业化架构，5维深度验证保障结果可信。全链路 --auto 无人值守模式 + POC 多维差异验证 + 安全门禁与 Git Hook 自动化。 |
| serena | [`workbuddy/official_experts/plugins/serena`](../../../workbuddy/official_experts/plugins/serena/) | 开发工作流 | serena | 2 | 语义代码分析 MCP 服务器，通过语言服务器协议集成提供智能代码理解、重构建议和代码库导航功能。 |
| skills-sec-audit | [`workbuddy/official_experts/plugins/skills-sec-audit`](../../../workbuddy/official_experts/plugins/skills-sec-audit/) | 安全防护 | skills-sec-audit | 2 | 本skill用于对用户指定的skill.md文件、及其配套的文档、程序、脚本等做安全审查，确保引用安全 |
| skills-security-check | [`workbuddy/official_experts/plugins/skills-security-check`](../../../workbuddy/official_experts/plugins/skills-security-check/) | 安全防护 | skills-security-check | 2 | 腾讯云鼎实验室出品，Skill安全审查工具。本skill用于对用户指定的skill.md文件、及其配套的文档、程序、脚本等做安全审查，确保引用安全 |
| supabase | [`workbuddy/official_experts/plugins/supabase`](../../../workbuddy/official_experts/plugins/supabase/) | 平台与服务集成 | supabase | 2 | Supabase MCP 集成，用于数据库操作、身份验证、存储和实时订阅。管理您的 Supabase 项目，运行 SQL 查询，并直接与后端交互。 |
| swift-lsp | [`workbuddy/official_experts/plugins/swift-lsp`](../../../workbuddy/official_experts/plugins/swift-lsp/) | 语言服务器 | swift lsp swift-lsp | 4 | Swift 语言服务器（SourceKit-LSP），提供代码智能支持 |
| tca | [`workbuddy/official_experts/plugins/tca`](../../../workbuddy/official_experts/plugins/tca/) | 安全防护 | security audit sast vulnerability tca code-quality tca | 35 | TCA(腾讯云代码分析) 智能体：默认安全分析（智能安全审计 / 敏感信息检测 / 标准安全扫描），并内置 TCA 平台 API CLI，可查询远端仓库/项目/问题、发起远端扫描、忽略问题、查看趋势与调整方案。 |
| testbuddy | [`workbuddy/official_experts/plugins/testbuddy`](../../../workbuddy/official_experts/plugins/testbuddy/) | 开发工作流 | 文本测试用例 测试设计 脑图用例 需求分析 用例生成 testbuddy | 55 | 文本测试用例生成插件。主要用于文本测试用例生成、文本测试用例框架生成、脑图用例生成、召回、需求分析等文本测试用例生成 |
| tmap-lbs-plugin | [`workbuddy/official_experts/plugins/tmap-lbs-plugin`](../../../workbuddy/official_experts/plugins/tmap-lbs-plugin/) | 界面与交互 | tmap tencent-map lbs jsapi-gl webservice poi geocoding route-planning visualization 地图 tmap-lbs-plugin | 225 | 腾讯地图位置服务开发插件，提供 JavaScript GL 地图开发指南和 Web 服务 API（POI搜索、路径规划、旅游规划、轨迹可视化等）能力。 |
| typescript-lsp | [`workbuddy/official_experts/plugins/typescript-lsp`](../../../workbuddy/official_experts/plugins/typescript-lsp/) | 语言服务器 | typescript javascript lsp typescript-lsp | 4 | TypeScript/JavaScript 语言服务器，提供增强的代码智能功能 |
| web-artifacts-builder | [`workbuddy/official_experts/plugins/web-artifacts-builder`](../../../workbuddy/official_experts/plugins/web-artifacts-builder/) | 界面与交互 | web-artifacts-builder | 6 | 使用现代前端技术（React、Tailwind CSS、shadcn/ui）创建复杂多组件 HTML 工件的工具套件。适用于需要状态管理、路由或 shadcn/ui 组件的复杂工件。 |
| weixin-minigame-helper | [`workbuddy/official_experts/plugins/weixin-minigame-helper`](../../../workbuddy/official_experts/plugins/weixin-minigame-helper/) | 游戏开发 | weixin-minigame-helper | 33 | 微信小游戏AI调试、预览、运行、真机测试上传发布微信小游戏 |
| xlsx | [`workbuddy/official_experts/plugins/xlsx`](../../../workbuddy/official_experts/plugins/xlsx/) | 办公文档 | xlsx | 55 | 全面的电子表格创建、编辑和分析工具，支持公式、格式化、数据分析和可视化。适用于 .xlsx、.xlsm、.csv、.tsv 等表格文件的处理 |
