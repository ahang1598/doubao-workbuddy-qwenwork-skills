# ChatGPT / System Skills 功能导航

本文件由 `scripts/sync_platform.py --platform chatgpt` 自动生成，是 `chatgpt/skills/` 下条目的使用导航。平台总索引见 [README-chatgpt.md](../../README-chatgpt.md)。

## 概览

- 目录：`chatgpt/skills/`
- 来源：`/mnt/c/Users/15805/.codex/skills/.system`
- 条目数：7
- 文件数：55
- 最近同步：2026-12-30 18:00:02 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/chatgpt/skills.md`](../../scripts/directory_notes/chatgpt/skills.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

ChatGPT Codex 自带的系统技能，同步自 .codex/skills/.system。这是随 Codex 内置分发的少量基础技能，负责技能自身的创建与安装、Codex 设置调整、代码审查、配图生成和文档问答。

### 使用建议

- 想扩展 Codex 能力：用 `skill-creator` 编写新技能，用 `skill-installer` 安装现成技能。
- 希望 Codex 的行为贴合任务（深度、速度、成本、并行度）时用 `match-settings-to-the-task`。

## 场景导航（按用途）

### 技能管理

创建新的 Codex 技能，或从精选列表与 GitHub 仓库安装技能

- **skill-creator** — Create or update a Codex skill with appropriately scoped instructions and any needed supporting resources.
- **skill-installer** — Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private...

### Codex 配置

按任务目标调整 Codex 自身设置，以及定制终端底栏状态显示

- **create-statusline** — Build and enable a custom MCP statusline for the Codex CLI. Use when someone wants a provider that displays information in the terminal footer.
- **match-settings-to-the-task** — Adjust your own Codex settings to match the task. Use when the user asks for a settings change or their goals for depth, speed, cost, or parallel work may call for one.

### 开发辅助与文档

只读式的代码变更审查、AI 配图生成，以及 OpenAI API 与 Codex 的文档问答

- **imagegen** — Generate or edit raster images when the task benefits from AI-created bitmap visuals such as photos, illustrations, textures, sprites, mockups, or transparent-background cutouts. Use when Codex should create a brand-n...
- **openai-docs** — API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh...
- **review-agent** — Perform a read-only, defect-first review of a specified code change and return every actionable finding. Use when another agent delegates review of uncommitted changes, a base-branch diff, a commit, or custom review i...

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| create-statusline | [`chatgpt/skills/create-statusline`](../../chatgpt/skills/create-statusline/) | Codex 配置 | create-statusline | 5 | Build and enable a custom MCP statusline for the Codex CLI. Use when someone wants a provider that displays information in the terminal footer. |
| imagegen | [`chatgpt/skills/imagegen`](../../chatgpt/skills/imagegen/) | 开发辅助与文档 | imagegen | 12 | Generate or edit raster images when the task benefits from AI-created bitmap visuals such as photos, illustrations, textures, sprites, mockups, or transparent-background cutouts. Use when Codex should create a brand-n... |
| match-settings-to-the-task | [`chatgpt/skills/match-settings-to-the-task`](../../chatgpt/skills/match-settings-to-the-task/) | Codex 配置 | match-settings-to-the-task | 2 | Adjust your own Codex settings to match the task. Use when the user asks for a settings change or their goals for depth, speed, cost, or parallel work may call for one. |
| openai-docs | [`chatgpt/skills/openai-docs`](../../chatgpt/skills/openai-docs/) | 开发辅助与文档 | openai-docs | 17 | API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh... |
| review-agent | [`chatgpt/skills/review-agent`](../../chatgpt/skills/review-agent/) | 开发辅助与文档 | review-agent | 2 | Perform a read-only, defect-first review of a specified code change and return every actionable finding. Use when another agent delegates review of uncommitted changes, a base-branch diff, a commit, or custom review i... |
| skill-creator | [`chatgpt/skills/skill-creator`](../../chatgpt/skills/skill-creator/) | 技能管理 | skill-creator | 9 | Create or update a Codex skill with appropriately scoped instructions and any needed supporting resources. |
| skill-installer | [`chatgpt/skills/skill-installer`](../../chatgpt/skills/skill-installer/) | 技能管理 | skill-installer | 8 | Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private... |
