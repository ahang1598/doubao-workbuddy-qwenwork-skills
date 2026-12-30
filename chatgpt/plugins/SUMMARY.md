# ChatGPT / Plugin Cache 功能导航

本文件由 `scripts/sync_platform.py --platform chatgpt` 自动生成，是 `chatgpt/plugins/` 下条目的使用导航。平台总索引见 [README-chatgpt.md](../../README-chatgpt.md)。

## 概览

- 目录：`chatgpt/plugins/`
- 来源：`/mnt/c/Users/15805/.codex/plugins/cache`
- 条目数：20
- 文件数：730
- 最近同步：2026-12-30 18:00:02 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/chatgpt/plugins.md`](../../scripts/directory_notes/chatgpt/plugins.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

ChatGPT Codex 的插件缓存，同步自 .codex/plugins/cache。目录按「来源 / 插件名 / 版本」三层组织：openai-bundled 是随客户端捆绑的插件，openai-primary-runtime 是主运行时的办公插件，openai-curated-remote 是官方精选的远程插件。同一插件可能同时缓存多个版本，因此同名条目会出现多次，目录末尾的版本号是它们的区分依据。

### 使用建议

- 做文档看「办公文档」：Word、PDF、演示文稿、表格各有一个专用插件，另有官方模板与个人模板插件。
- 需要操作网页或桌面应用时用「浏览器与桌面操作」中的插件；建站、做页面和数据可视化看「网站与可视化」。
- 同名多版本并存时，优先选目录里版本号更新的那个。

## 场景导航（按用途）

### 办公文档

Word、PDF、演示文稿、表格的创建与编辑，以及官方模板和个人模板管理

- **openai-templates** — OpenAI default document, presentation, and spreadsheet templates. Version: 0.1.1.
- **documents** — Create, edit, and review Word (.docx) documents in Codex. Version: 26.1221.11919.
- **pdf** — Read, create, inspect, render, and verify PDF files in Codex. Version: 26.1221.11919.
- **presentations** — Create, edit, and verify Spaces presentations, PowerPoint files, and Google Slides decks. Use when Codex needs to build or modify a deck, slidedeck, presentation deck, slide deck, slides, PowerPoint, Google Slides, PP... Version: 26.1221.11919.
- **spreadsheets** — Create, edit, analyze, visualize, render, and export spreadsheets, Microsoft Excel or Google Sheets-ready workbooks in Codex. Version: 26.1221.11919.
- **template-creator** — Create and update personal templates from files, Google Docs, Slides, and Sheets links, ImageGen or Product Design images, emails, Slack messages, and Site projects. Version: 26.1221.11919.

### 浏览器与桌面操作

内置浏览器、Windows 桌面应用控制，以及应用托管的浏览器自动化运行时

- **browser** — Browser / browser-use plugin Aliases: @browser, @browser-use, browser-use, Browser, in-app browser. Use Browser, the ChatGPT in-app browser, when the user asks to open, inspect, navigate, test, click, type, or screens... Version: 26.1218.102019.
- **computer-use** — Control desktop apps on Windows from ChatGPT through Computer Use. Version: 26.1218.102019.
- **unified-computer-use** — App-managed browser automation runtime. Version: 26.1218.102019.

### 网站与可视化

建站部署、ChatGPT Space 页面编辑，以及对话内的交互式可视化

- **visualize** — Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1.
- **pages** — Create, read, and edit pages and spaces with ChatGPT Space. Version: 0.1.50.
- **sites** — Build and deploy websites with Sites. Use of Sites is subject to the ChatGPT Sites Terms (https://openai.com/policies/chatgpt-sites-terms/), and you are responsible for your website content. Version: 1.1.7.
- **visualize** — Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1.

### 开发工具

GitHub 仓库与 PR 操作、Codex 桌面端工具、插件目录搜索与管理

- **codex-app-tools** — Provides Codex desktop app tools. Version: 26.1218.102019.
- **github** — Inspect repositories, triage pull requests and issues, debug CI, and publish changes through a hybrid GitHub connector and CLI workflow. Version: 0.1.13-77c10e110b37.
- **plugin-management** — Search the ChatGPT plugin directory, suggest useful plugins to the user, and manage connections. Version: 0.1.2-proactive.1.

### 音视频

音效、配乐与语音生成，以及理解上传视频的画面和语音内容

- **audiogen** — Bring your 3D worlds, games, videos, and animations to life with sound. Generate sound effects, soundtracks, ambience, and speech in ChatGPT and Codex. Version: 1.0.25.
- **video-tool** — Understand an uploaded video's visual and spoken content through timestamped frames and audio. Version: 0.3.6.

### 其他功能

任务规划（/plan）与 ChatGPT Work 模式里的桌面陪伴宠物

- **plan** — /plan is now @Plan Version: 0.45.2.
- **work-pets** — Create and manage animated companion pets that appear inside ChatGPT Work mode. Version: 0.1.10.

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| browser | [`chatgpt/plugins/openai-bundled/browser/26.1218.102019`](../../chatgpt/plugins/openai-bundled/browser/26.1218.102019/) | 浏览器与桌面操作 | browser automation chrome iab node-repl browser-client browser | 54 | Browser / browser-use plugin Aliases: @browser, @browser-use, browser-use, Browser, in-app browser. Use Browser, the ChatGPT in-app browser, when the user asks to open, inspect, navigate, test, click, type, or screens... Version: 26.1218.102019. |
| codex-app-tools | [`chatgpt/plugins/openai-bundled/codex-app-tools/26.1218.102019`](../../chatgpt/plugins/openai-bundled/codex-app-tools/26.1218.102019/) | 开发工具 | codex-app-tools | 5 | Provides Codex desktop app tools. Version: 26.1218.102019. |
| computer-use | [`chatgpt/plugins/openai-bundled/computer-use/26.1218.102019`](../../chatgpt/plugins/openai-bundled/computer-use/26.1218.102019/) | 浏览器与桌面操作 | computer-use desktop-control windows automation node-repl accessibility computer-use | 6 | Control desktop apps on Windows from ChatGPT through Computer Use. Version: 26.1218.102019. |
| plan | [`chatgpt/plugins/openai-bundled/plan/0.45.2`](../../chatgpt/plugins/openai-bundled/plan/0.45.2/) | 其他功能 | plan | 12 | /plan is now @Plan Version: 0.45.2. |
| unified-computer-use | [`chatgpt/plugins/openai-bundled/unified-computer-use/26.1218.102019`](../../chatgpt/plugins/openai-bundled/unified-computer-use/26.1218.102019/) | 浏览器与桌面操作 | unified-computer-use | 2 | App-managed browser automation runtime. Version: 26.1218.102019. |
| visualize | [`chatgpt/plugins/openai-bundled/visualize/1.1.1`](../../chatgpt/plugins/openai-bundled/visualize/1.1.1/) | 网站与可视化 | visualize data visualization chart map diagram simulation 3d model interactive dashboard data explorer ui preview visualize | 51 | Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1. |
| audiogen | [`chatgpt/plugins/openai-curated-remote/audiogen/1.0.25`](../../chatgpt/plugins/openai-curated-remote/audiogen/1.0.25/) | 音视频 | audiogen | 16 | Bring your 3D worlds, games, videos, and animations to life with sound. Generate sound effects, soundtracks, ambience, and speech in ChatGPT and Codex. Version: 1.0.25. |
| github | [`chatgpt/plugins/openai-curated-remote/github/0.1.13-77c10e110b37`](../../chatgpt/plugins/openai-curated-remote/github/0.1.13-77c10e110b37/) | 开发工具 | github microsoft git repositories source control pull requests github actions ci/cd pull-request code-review issues ci actions github | 6 | Inspect repositories, triage pull requests and issues, debug CI, and publish changes through a hybrid GitHub connector and CLI workflow. Version: 0.1.13-77c10e110b37. |
| openai-templates | [`chatgpt/plugins/openai-curated-remote/openai-templates/0.1.1`](../../chatgpt/plugins/openai-curated-remote/openai-templates/0.1.1/) | 办公文档 | artifact template document presentation spreadsheet openai-templates | 106 | OpenAI default document, presentation, and spreadsheet templates. Version: 0.1.1. |
| pages | [`chatgpt/plugins/openai-curated-remote/pages/0.1.50`](../../chatgpt/plugins/openai-curated-remote/pages/0.1.50/) | 网站与可视化 | pages space spaces documents workspaces pages | 25 | Create, read, and edit pages and spaces with ChatGPT Space. Version: 0.1.50. |
| plugin-management | [`chatgpt/plugins/openai-curated-remote/plugin-management/0.1.2-proactive.1`](../../chatgpt/plugins/openai-curated-remote/plugin-management/0.1.2-proactive.1/) | 开发工具 | plugins plugin discovery plugin management app integrations connections permissions dependencies settings plugin-management | 4 | Search the ChatGPT plugin directory, suggest useful plugins to the user, and manage connections. Version: 0.1.2-proactive.1. |
| sites | [`chatgpt/plugins/openai-curated-remote/sites/1.1.7`](../../chatgpt/plugins/openai-curated-remote/sites/1.1.7/) | 网站与可视化 | build deploy openai chatgpt sites web development hosting deployment sites website landing page portfolio dashboard kpi dashboard portal tracker hub internal tool games sites | 160 | Build and deploy websites with Sites. Use of Sites is subject to the ChatGPT Sites Terms (https://openai.com/policies/chatgpt-sites-terms/), and you are responsible for your website content. Version: 1.1.7. |
| video-tool | [`chatgpt/plugins/openai-curated-remote/video-tool/0.3.6`](../../chatgpt/plugins/openai-curated-remote/video-tool/0.3.6/) | 音视频 | video video tool video understanding audio screen recordings timestamps video-tool | 9 | Understand an uploaded video's visual and spoken content through timestamped frames and audio. Version: 0.3.6. |
| visualize | [`chatgpt/plugins/openai-curated-remote/visualize/1.1.1`](../../chatgpt/plugins/openai-curated-remote/visualize/1.1.1/) | 网站与可视化 | visualize data visualization chart map diagram simulation 3d model interactive dashboard data explorer ui preview visualize | 52 | Create visualizations and interactive tools directly in conversation. Proactively use to show how something works; explore 'what happens when', 'what changes', or 'help me understand'; compare or inspect; create simul... Version: 1.1.1. |
| work-pets | [`chatgpt/plugins/openai-curated-remote/work-pets/0.1.10`](../../chatgpt/plugins/openai-curated-remote/work-pets/0.1.10/) | 其他功能 | ChatGPT pet ChatGPT pets pet in ChatGPT Work mode pet Work mode pets Pets plugin custom ChatGPT pet animated ChatGPT pet ChatGPT pet sprite sheet work-pets | 35 | Create and manage animated companion pets that appear inside ChatGPT Work mode. Version: 0.1.10. |
| documents | [`chatgpt/plugins/openai-primary-runtime/documents/26.1221.11919`](../../chatgpt/plugins/openai-primary-runtime/documents/26.1221.11919/) | 办公文档 | doc docs document documents word memo write writing docx artifacts documents | 88 | Create, edit, and review Word (.docx) documents in Codex. Version: 26.1221.11919. |
| pdf | [`chatgpt/plugins/openai-primary-runtime/pdf/26.1221.11919`](../../chatgpt/plugins/openai-primary-runtime/pdf/26.1221.11919/) | 办公文档 | pdf pdfs document documents report render review extract extraction pypdf pdfplumber reportlab pdf | 7 | Read, create, inspect, render, and verify PDF files in Codex. Version: 26.1221.11919. |
| presentations | [`chatgpt/plugins/openai-primary-runtime/presentations/26.1221.11919`](../../chatgpt/plugins/openai-primary-runtime/presentations/26.1221.11919/) | 办公文档 | slides slide deck slidedeck presentation presentations google slides powerpoint ppt pptx presentations | 46 | Create, edit, and verify Spaces presentations, PowerPoint files, and Google Slides decks. Use when Codex needs to build or modify a deck, slidedeck, presentation deck, slide deck, slides, PowerPoint, Google Slides, PP... Version: 26.1221.11919. |
| spreadsheets | [`chatgpt/plugins/openai-primary-runtime/spreadsheets/26.1221.11919`](../../chatgpt/plugins/openai-primary-runtime/spreadsheets/26.1221.11919/) | 办公文档 | sheet sheets google sheet google sheets spreadsheet spreadsheets excel microsoft excel excel add-in chatgpt add-in for excel open workbook connected excel session csv xlsx xls workbook spreadsheets | 37 | Create, edit, analyze, visualize, render, and export spreadsheets, Microsoft Excel or Google Sheets-ready workbooks in Codex. Version: 26.1221.11919. |
| template-creator | [`chatgpt/plugins/openai-primary-runtime/template-creator/26.1221.11919`](../../chatgpt/plugins/openai-primary-runtime/template-creator/26.1221.11919/) | 办公文档 | artifact template document presentation spreadsheet google drive google docs google slides google sheets image imagegen product design email slack sites template-creator | 9 | Create and update personal templates from files, Google Docs, Slides, and Sheets links, ImageGen or Product Design images, emails, Slack messages, and Site projects. Version: 26.1221.11919. |
