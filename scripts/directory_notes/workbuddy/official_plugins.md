# workbuddy/official_experts/plugins 目录说明

整理日期：2026-12-24

## 定位

WorkBuddy 官方插件市场（codebuddy-plugins-official）中的官方自研插件，同步至 workbuddy/official_experts/plugins。内容以开发提效为主：各语言的 LSP、开发工作流命令、代码与供应链安全、技能与插件管理，另有办公文档、云平台集成和少量游戏开发插件。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 语言服务器 | 为十种主流语言提供代码智能提示、诊断与重构 | `clangd-lsp`, `csharp-lsp`, `gopls-lsp`, `jdtls-lsp`, `lua-lsp`, `php-lsp`, `pyright-lsp`, `rust-analyzer-lsp`, `swift-lsp`, `typescript-lsp` |
| 开发工作流 | 敏捷开发、功能开发、需求驱动、代码简化、提交与 PR 审查、测试用例生成 | `agent-team-agile-workflow`, `code-simplifier`, `commit-commands`, `development-essentials`, `feature-dev`, `pr-review-toolkit`, `ralph-loop`, `requirements-driven-workflow`, `serena`, `testbuddy` |
| 技能与插件管理 | 发现安装技能、开发 CodeBuddy 插件与 Agent SDK、自定义钩子、维护项目记忆 | `agent-sdk-dev`, `codebuddy-md-management`, `find-skills`, `hookify`, `hot-skills`, `hotskills`, `oh-my-codebuddy`, `plugin-dev`, `plugin-finder` |
| 安全防护 | 拦截高危操作、依赖供应链审计、编码时的安全规则与提醒、代码审计与技能安全审查 | `atuin`, `chainguard`, `security-guidance`, `security-rules`, `security-scan`, `skills-sec-audit`, `skills-security-check`, `tca` |
| 办公文档 | Word、PDF、PPT、表格的创建与编辑，文档协作撰写，以及乐享企业知识库 | `doc-coauthoring`, `docx`, `lexiang-knowledge`, `pdf`, `ppt-writer`, `pptx`, `xlsx` |
| 平台与服务集成 | 云开发与后端服务、代码托管平台，以及拉取最新文档的 Context7 | `cloudbase`, `context7`, `edgeone-makers-tools`, `firebase`, `github`, `gitlab`, `supabase` |
| 界面与交互 | 浏览器自动化、前端界面与网页工件制作、图标素材、地图开发、算法艺术 | `agent-browser`, `algorithmic-art`, `frontend-design`, `lucide-icons`, `playwright-cli`, `tmap-lbs-plugin`, `web-artifacts-builder` |
| 游戏开发 | Godot 引擎操作与开发技能包、微信小游戏调试发布 | `godot-mcp`, `magicai-hub`, `weixin-minigame-helper` |

## 使用建议

- 写代码时先启用对应语言的「语言服务器」获得智能提示与重构，再按需要叠加「开发工作流」里的提交、功能开发、PR 审查等命令。
- 安全类插件定位不同：`atuin`、`chainguard` 在运行时拦截高危操作和依赖安装；`security-rules`、`security-guidance` 在写代码时约束；`security-scan`、`tca` 用于事后审计；`skills-sec-audit`、`skills-security-check` 专门审查技能文件。
- `hot-skills` 与 `hotskills` 是说明完全相同的两个热门技能合集，任选其一即可。
