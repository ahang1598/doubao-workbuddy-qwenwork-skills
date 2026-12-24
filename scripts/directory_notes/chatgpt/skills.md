# chatgpt/skills 目录说明

整理日期：2026-12-24

## 定位

ChatGPT Codex 自带的系统技能，同步自 .codex/skills/.system。这是随 Codex 内置分发的少量基础技能，负责技能自身的创建与安装、Codex 设置调整、代码审查、配图生成和文档问答。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 技能管理 | 创建新的 Codex 技能，或从精选列表与 GitHub 仓库安装技能 | `skill-creator`, `skill-installer` |
| Codex 配置 | 按任务目标调整 Codex 自身设置，以及定制终端底栏状态显示 | `create-statusline`, `match-settings-to-the-task` |
| 开发辅助与文档 | 只读式的代码变更审查、AI 配图生成，以及 OpenAI API 与 Codex 的文档问答 | `imagegen`, `openai-docs`, `review-agent` |

## 使用建议

- 想扩展 Codex 能力：用 `skill-creator` 编写新技能，用 `skill-installer` 安装现成技能。
- 希望 Codex 的行为贴合任务（深度、速度、成本、并行度）时用 `match-settings-to-the-task`。
