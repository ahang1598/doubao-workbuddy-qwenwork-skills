# ChatGPT Skills And Experts

本文件由 `scripts/sync_platform.py --platform chatgpt` 自动生成，整理 `chatgpt/` 下同步的技能、专家团和插件索引。

## 同步概览

- 平台目录：`chatgpt/`
- 定时任务：`ChatgptSkillsDailySync`，每天 18:00 运行
- 当前索引条目数：27
- 当前索引文件数：785
- 最近变更：[2026-12-30-180002](chatgpt/change-logs/2026-12-30-180002.md) - ChatGPT 本次同步新增 67 个文件、修改 0 个文件、删除 67 个文件。 新增条目：plugins/openai-bundled/browser/26.1218.102019, plugins/openai-bundled/codex-app-tools/26.1218.102019, plugins/openai-bundled/compu...

## 数据来源

- `skills` <= `/mnt/c/Users/15805/.codex/skills/.system`
- `plugins` <= `/mnt/c/Users/15805/.codex/plugins/cache`

## 导航文件

各同步目录根部的 `SUMMARY.md` 提供按用途分组的场景导航，便于快速定位：

- [System Skills](chatgpt/skills/SUMMARY.md) — `skills/` 功能导航
- [Plugin Cache](chatgpt/plugins/SUMMARY.md) — `plugins/` 功能导航

## 分类索引

### System Skills

| Name | Directory | Category | Files | Description |
| --- | --- | --- | ---: | --- |
| create-statusline | [`chatgpt/skills/create-statusline`](chatgpt/skills/create-statusline/) | Codex 配置 | 5 | Build and enable a custom MCP statusline for the Codex CLI. Use when someone wants a provider that displays information in the terminal footer. |
| imagegen | [`chatgpt/skills/imagegen`](chatgpt/skills/imagegen/) | 开发辅助与文档 | 12 | Generate or edit raster images when the task benefits from AI-created bitmap visuals such as photos, illustrations, textures, sprites, mockups, or transparent-background cutouts. Use when Codex should create a brand-n... |
| match-settings-to-the-task | [`chatgpt/skills/match-settings-to-the-task`](chatgpt/skills/match-settings-to-the-task/) | Codex 配置 | 2 | Adjust your own Codex settings to match the task. Use when the user asks for a settings change or their goals for depth, speed, cost, or parallel work may call for one. |
| openai-docs | [`chatgpt/skills/openai-docs`](chatgpt/skills/openai-docs/) | 开发辅助与文档 | 17 | API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh... |
| review-agent | [`chatgpt/skills/review-agent`](chatgpt/skills/review-agent/) | 开发辅助与文档 | 2 | Perform a read-only, defect-first review of a specified code change and return every actionable finding. Use when another agent delegates review of uncommitted changes, a base-branch diff, a commit, or custom review i... |
| skill-creator | [`chatgpt/skills/skill-creator`](chatgpt/skills/skill-creator/) | 技能管理 | 9 | Create or update a Codex skill with appropriately scoped instructions and any needed supporting resources. |
| skill-installer | [`chatgpt/skills/skill-installer`](chatgpt/skills/skill-installer/) | 技能管理 | 8 | Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private... |

### Plugin Cache

| Name | Directory | Category | Files | Description |
| --- | --- | --- | ---: | --- |
| browser | [`chatgpt/plugins/openai-bundled/browser/26.1218.102019`](chatgpt/plugins/openai-bundled/browser/26.1218.102019/) | 浏览器与桌面操作 | 54 | Browser / browser-use plugin Aliases: @browser, @browser-use, browser-use, Browser, in-app browser. Use Browser, the ChatGPT in-app browser, when the user asks to open, inspect, navigate, test, click, type, or screens... Version: 26.1218.102019. |
| codex-app-tools | [`chatgpt/plugins/openai-bundled/codex-app-tools/26.1218.102019`](chatgpt/plugins/openai-bundled/codex-app-tools/26.1218.102019/) | 开发工具 | 5 | Provides Codex desktop app tools. Version: 26.1218.102019. |
| computer-use | [`chatgpt/plugins/openai-bundled/computer-use/26.1218.102019`](chatgpt/plugins/openai-bundled/computer-use/26.1218.102019/) | 浏览器与桌面操作 | 6 | Control desktop apps on Windows from ChatGPT through Computer Use. Version: 26.1218.102019. |
| plan | [`chatgpt/plugins/openai-bundled/plan/0.45.2`](chatgpt/plugins/openai-bundled/plan/0.45.2/) | 其他功能 | 12 | /plan is now @Plan Version: 0.45.2. |
| unified-computer-use | [`chatgpt/plugins/openai-bundled/unified-computer-use/26.1218.102019`](chatgpt/plugins/openai-bundled/unified-computer-use/26.1218.102019/) | 浏览器与桌面操作 | 2 | App-managed browser automation runtime. Version: 26.1218.102019. |
| visualize | [`chatgpt/plugins/openai-bundled/visualize/1.1.1`](chatgpt/plugins/openai-bundled/visualize/1.1.1/) | 网站与可视化 | 51 | Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1. |
| audiogen | [`chatgpt/plugins/openai-curated-remote/audiogen/1.0.25`](chatgpt/plugins/openai-curated-remote/audiogen/1.0.25/) | 音视频 | 16 | Bring your 3D worlds, games, videos, and animations to life with sound. Generate sound effects, soundtracks, ambience, and speech in ChatGPT and Codex. Version: 1.0.25. |
| github | [`chatgpt/plugins/openai-curated-remote/github/0.1.13-77c10e110b37`](chatgpt/plugins/openai-curated-remote/github/0.1.13-77c10e110b37/) | 开发工具 | 6 | Inspect repositories, triage pull requests and issues, debug CI, and publish changes through a hybrid GitHub connector and CLI workflow. Version: 0.1.13-77c10e110b37. |
| openai-templates | [`chatgpt/plugins/openai-curated-remote/openai-templates/0.1.1`](chatgpt/plugins/openai-curated-remote/openai-templates/0.1.1/) | 办公文档 | 106 | OpenAI default document, presentation, and spreadsheet templates. Version: 0.1.1. |
| pages | [`chatgpt/plugins/openai-curated-remote/pages/0.1.50`](chatgpt/plugins/openai-curated-remote/pages/0.1.50/) | 网站与可视化 | 25 | Create, read, and edit pages and spaces with ChatGPT Space. Version: 0.1.50. |
| plugin-management | [`chatgpt/plugins/openai-curated-remote/plugin-management/0.1.2-proactive.1`](chatgpt/plugins/openai-curated-remote/plugin-management/0.1.2-proactive.1/) | 开发工具 | 4 | Search the ChatGPT plugin directory, suggest useful plugins to the user, and manage connections. Version: 0.1.2-proactive.1. |
| sites | [`chatgpt/plugins/openai-curated-remote/sites/1.1.7`](chatgpt/plugins/openai-curated-remote/sites/1.1.7/) | 网站与可视化 | 160 | Build and deploy websites with Sites. Use of Sites is subject to the ChatGPT Sites Terms (https://openai.com/policies/chatgpt-sites-terms/), and you are responsible for your website content. Version: 1.1.7. |
| video-tool | [`chatgpt/plugins/openai-curated-remote/video-tool/0.3.6`](chatgpt/plugins/openai-curated-remote/video-tool/0.3.6/) | 音视频 | 9 | Understand an uploaded video's visual and spoken content through timestamped frames and audio. Version: 0.3.6. |
| visualize | [`chatgpt/plugins/openai-curated-remote/visualize/1.1.1`](chatgpt/plugins/openai-curated-remote/visualize/1.1.1/) | 网站与可视化 | 52 | Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1. |
| work-pets | [`chatgpt/plugins/openai-curated-remote/work-pets/0.1.10`](chatgpt/plugins/openai-curated-remote/work-pets/0.1.10/) | 其他功能 | 35 | Create and manage animated companion pets that appear inside ChatGPT Work mode. Version: 0.1.10. |
| documents | [`chatgpt/plugins/openai-primary-runtime/documents/26.1221.11919`](chatgpt/plugins/openai-primary-runtime/documents/26.1221.11919/) | 办公文档 | 88 | Create, edit, and review Word (.docx) documents in Codex. Version: 26.1221.11919. |
| pdf | [`chatgpt/plugins/openai-primary-runtime/pdf/26.1221.11919`](chatgpt/plugins/openai-primary-runtime/pdf/26.1221.11919/) | 办公文档 | 7 | Read, create, inspect, render, and verify PDF files in Codex. Version: 26.1221.11919. |
| presentations | [`chatgpt/plugins/openai-primary-runtime/presentations/26.1221.11919`](chatgpt/plugins/openai-primary-runtime/presentations/26.1221.11919/) | 办公文档 | 46 | Create, edit, and verify Spaces presentations, PowerPoint files, and Google Slides decks. Use when Codex needs to build or modify a deck, slidedeck, presentation deck, slide deck, slides, PowerPoint, Google Slides, PP... Version: 26.1221.11919. |
| spreadsheets | [`chatgpt/plugins/openai-primary-runtime/spreadsheets/26.1221.11919`](chatgpt/plugins/openai-primary-runtime/spreadsheets/26.1221.11919/) | 办公文档 | 37 | Create, edit, analyze, visualize, render, and export spreadsheets, Microsoft Excel or Google Sheets-ready workbooks in Codex. Version: 26.1221.11919. |
| template-creator | [`chatgpt/plugins/openai-primary-runtime/template-creator/26.1221.11919`](chatgpt/plugins/openai-primary-runtime/template-creator/26.1221.11919/) | 办公文档 | 9 | Create and update personal templates from files, Google Docs, Slides, and Sheets links, ImageGen or Product Design images, emails, Slack messages, and Site projects. Version: 26.1221.11919. |

## 最近变更

| Date | Change Log | Summary |
| --- | --- | --- |
| 2026-12-30-180002 | [2026-12-30-180002](chatgpt/change-logs/2026-12-30-180002.md) | ChatGPT 本次同步新增 67 个文件、修改 0 个文件、删除 67 个文件。 新增条目：plugins/openai-bundled/browser/26.1218.102019, plugins/openai-bundled/codex-app-tools/26.1218.102019, plugins/openai-bundled/compu... |
| 2026-12-29-180003 | [2026-12-29-180003](chatgpt/change-logs/2026-12-29-180003.md) | ChatGPT 本次同步新增 0 个文件、修改 1 个文件、删除 0 个文件。 受影响范围：plugins/openai-bundled/unified-computer-use/26.1218.51550。 |
| 2026-12-28-202426 | [2026-12-28-202426](chatgpt/change-logs/2026-12-28-202426.md) | ChatGPT 本次同步新增 0 个文件、修改 1 个文件、删除 0 个文件。 受影响范围：plugins/openai-bundled/unified-computer-use/26.1218.51550。 |
| 2026-12-25-180006 | [2026-12-25-180006](chatgpt/change-logs/2026-12-25-180006.md) | ChatGPT 本次同步新增 16 个文件、修改 0 个文件、删除 16 个文件。 新增条目：plugins/openai-curated-remote/audiogen/1.0.25。 移除条目已归档：plugins/openai-curated-remote/audiogen/1.0.24。 受影响范围：plugins/openai-curated... |
| 2026-12-24-212135 | [2026-12-24-212135](chatgpt/change-logs/2026-12-24-212135.md) | ChatGPT 本次同步新增 67 个文件、修改 0 个文件、删除 67 个文件。 新增条目：plugins/openai-bundled/browser/26.1218.51550, plugins/openai-bundled/codex-app-tools/26.1218.51550, plugins/openai-bundled/compute... |
| 2026-12-24-180008 | [2026-12-24-180008](chatgpt/change-logs/2026-12-24-180008.md) | ChatGPT 本次同步新增 16 个文件、修改 1 个文件、删除 16 个文件。 新增条目：plugins/openai-curated-remote/audiogen/1.0.24。 移除条目已归档：plugins/openai-curated-remote/audiogen/1.0.20。 受影响范围：plugins/openai-bundled... |
| 2026-12-23-180008 | [2026-12-23-180008](chatgpt/change-logs/2026-12-23-180008.md) | ChatGPT 本次同步新增 322 个文件、修改 0 个文件、删除 305 个文件。 新增条目：plugins/openai-bundled/browser/26.1218.42203, plugins/openai-bundled/codex-app-tools/26.1218.42203, plugins/openai-bundled/compu... |
| 2026-12-22-180008 | [2026-12-22-180008](chatgpt/change-logs/2026-12-22-180008.md) | ChatGPT 本次同步新增 722 个文件、修改 7 个文件、删除 573 个文件。 新增条目：plugins/openai-bundled/browser/26.1215.61830, plugins/openai-bundled/codex-app-tools/26.1215.61830, plugins/openai-bundled/compu... |
| 2026-12-12-143039 | [2026-12-12-143039](chatgpt/change-logs/2026-12-12-143039.md) | ChatGPT 本次同步新增 6 个文件、修改 7 个文件、删除 0 个文件。 新增条目：skills/create-statusline, skills/match-settings-to-the-task。 受影响范围：skills/.codex-system-skills.marker, skills/create-statusline, ski... |
| 2026-11-18-180008 | [2026-11-18-180008](chatgpt/change-logs/2026-11-18-180008.md) | ChatGPT 本次同步新增 0 个文件、修改 6 个文件、删除 0 个文件。 受影响范围：skills/.codex-system-skills.marker, skills/openai-docs。 |
| 2026-10-18-180006 | [2026-10-18-180006](chatgpt/change-logs/2026-10-18-180006.md) | ChatGPT 本次同步新增 610 个文件、修改 8 个文件、删除 256 个文件。 新增条目：plugins/openai-bundled/browser/26.1013.40934, plugins/openai-bundled/computer-use/26.1013.40934, plugins/openai-bundled/unified-... |
| 2026-10-17-180008 | [2026-10-17-180008](chatgpt/change-logs/2026-10-17-180008.md) | ChatGPT 本次同步新增 23 个文件、修改 19 个文件、删除 405 个文件。 新增条目：plugins/openai-bundled/codex-app-tools/0.1.6, plugins/openai-bundled/visualize/1.0.49。 移除条目已归档：plugins/openai-bundled/browser/26... |
| 2026-08-10-160232 | [2026-08-10-160232](chatgpt/change-logs/2026-08-10-160232.md) | ChatGPT 本次同步新增 399 个文件、修改 6 个文件、删除 392 个文件。 新增条目：plugins/openai-bundled/browser/26.803.41515, plugins/openai-bundled/computer-use/26.803.41515, plugins/openai-bundled/visualize/... |
| 2026-08-07-084720 | [2026-08-07-084720](chatgpt/change-logs/2026-08-07-084720.md) | ChatGPT 本次同步新增 239 个文件、修改 0 个文件、删除 239 个文件。 新增条目：plugins/openai-primary-runtime/documents/26.805.11740, plugins/openai-primary-runtime/pdf/26.805.11740, plugins/openai-primary-r... |
| 2026-08-06-110921 | [2026-08-06-110921](chatgpt/change-logs/2026-08-06-110921.md) | ChatGPT 本次同步新增 3 个文件、修改 0 个文件、删除 152 个文件。 新增条目：plugins/openai-curated-remote/app-698be8fbe10481919ab1df169cc86def, plugins/openai-curated-remote/app-698be8fbe10481919ab1df169cc8... |
| 2026-08-05-232542 | [2026-08-05-232542](chatgpt/change-logs/2026-08-05-232542.md) | ChatGPT 本次同步新增 1125 个文件、修改 0 个文件、删除 0 个文件。 新增条目：plugins/openai-bundled/browser/26.727.51351, plugins/openai-bundled/computer-use/26.727.51351, plugins/openai-bundled/sites/0.1.3... |
