# ChatGPT / System Skills 功能导航

本文件由 `scripts/sync_platform.py --platform chatgpt` 自动生成，是 `chatgpt/skills/` 下条目的使用导航。平台总索引见 [README-chatgpt.md](../../README-chatgpt.md)。

## 概览

- 目录：`chatgpt/skills/`
- 来源：`/mnt/c/Users/15805/.codex/skills/.system`
- 条目数：7
- 文件数：54
- 最近同步：2026-12-12 14:30:39 +0800

## 场景导航（按用途）

### 设计可视化
- **imagegen** — Generate or edit raster images when the task benefits from AI-created bitmap visuals such as photos, illustrations, textures, sprites, mockups, or transparent-background cutouts. Use when Codex should create a brand-n...

### 代码开发
- **openai-docs** — API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh...
- **review-agent** — Perform a read-only, defect-first review of a specified code change and return every actionable finding. Use when another agent delegates review of uncommitted changes, a base-branch diff, a commit, or custom review i...
- **skill-installer** — Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private...

### 通用工具/平台
- **openai-docs** — API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh...
- **skill-creator** — Create or update a Codex skill with appropriately scoped instructions and any needed supporting resources.
- **skill-installer** — Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private...

### 其他
- **create-statusline** — Build and enable a custom MCP statusline for the Codex CLI. Use when someone wants a provider that displays information in the terminal footer.
- **match-settings-to-the-task** — Adjust your own Codex settings to match the task. Use when the user asks for a settings change or their goals for depth, speed, cost, or parallel work may call for one.

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| create-statusline | `chatgpt/skills/create-statusline` | 其他 | create-statusline | 4 | Build and enable a custom MCP statusline for the Codex CLI. Use when someone wants a provider that displays information in the terminal footer. |
| imagegen | `chatgpt/skills/imagegen` | 设计可视化 | imagegen | 12 | Generate or edit raster images when the task benefits from AI-created bitmap visuals such as photos, illustrations, textures, sprites, mockups, or transparent-background cutouts. Use when Codex should create a brand-n... |
| match-settings-to-the-task | `chatgpt/skills/match-settings-to-the-task` | 其他 | match-settings-to-the-task | 2 | Adjust your own Codex settings to match the task. Use when the user asks for a settings change or their goals for depth, speed, cost, or parallel work may call for one. |
| openai-docs | `chatgpt/skills/openai-docs` | 代码开发 | openai-docs | 17 | API first-timers, Codex/Work Q&A. If the user already has an OpenAI API integration, skip this skill for API questions and use the developer docs. Read this skill before answering how Codex or ChatGPT Work behaves, wh... |
| review-agent | `chatgpt/skills/review-agent` | 代码开发 | review-agent | 2 | Perform a read-only, defect-first review of a specified code change and return every actionable finding. Use when another agent delegates review of uncommitted changes, a base-branch diff, a commit, or custom review i... |
| skill-creator | `chatgpt/skills/skill-creator` | 通用工具/平台 | skill-creator | 9 | Create or update a Codex skill with appropriately scoped instructions and any needed supporting resources. |
| skill-installer | `chatgpt/skills/skill-installer` | 代码开发 | skill-installer | 8 | Install Codex skills into $CODEX_HOME/skills from a curated list or a GitHub repo path. Use when a user asks to list installable skills, install a curated skill, or install a skill from another repo (including private... |
