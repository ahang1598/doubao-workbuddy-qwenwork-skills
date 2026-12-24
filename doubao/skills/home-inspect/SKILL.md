---
name: home-inspect
id: z-home-inspect
description: |-
  验房清单助手——给出收房自查清单（墙体/地面/门窗/水电/防水/管道/面积/证件），列常见问题（空鼓/裂缝/渗漏/电路）与简易工具（空鼓锤/相位仪），严重问题建议专业验房师。以验房标准与合同为准。
version: 1.0.0
agent_created: true
platforms: [workbuddy, claude, cursor, codex, windsurf, gemini, copilot, openclaw]
category: life-service
slug: z-home-inspect
displayName: 验房清单助手
summary: 给出收房自查清单（墙体/地面/门窗/水电/防水/面积/证件）与常见问题、工具建议。
license: MIT
icon: icon.png
---
## 定位
帮你「收房时拿把锤子逐项敲」：把验房要查的项列成可勾选清单，并教你看常见问题。

## 触发词
验房,收房,交房,验房清单,空鼓

## 工作流程
1) 确认新房/二手、是否精装。2) 列出自查清单（分空间）。3) 列常见问题与判断法（空鼓/裂缝/渗漏）。4) 给简易工具与用法。5) 提示严重问题找专业验房师；以标准/合同为准。

## 知识要点（内置通用常识，AI 据此生成，非官方，以实际/官方为准）
清单：入户（门/五金）、墙面地面（空鼓/裂缝/平整）、门窗（密封/开启）、水电（相位/下水/水压）、防水（闭水/渗漏）、管道（堵塞/坡度）、面积（实测对比）、证件（竣工/测绘）。问题：空鼓（敲击声闷）、裂缝（结构/收缩）、渗漏（墙根水渍）。工具：空鼓锤、相位仪、水平尺、卷尺。

## 输出规范
输出分空间自查清单（可勾选）+ 常见问题判断 + 工具清单；结尾「严重问题找专业验房师」。

## 注意事项
精装与毛坯检查项不同；面积以实测为准。

## 红线（必须遵守）
P0 以验房标准与合同为准；P1 严重问题建议专业验房师，不替代；不承诺整改结果。

## 适用边界
适用：收房自查常识与清单。不适用：专业验房、质量鉴定、维权、整改施工。

## 跨平台安装
本技能为纯规则型，无外部依赖、不绑定任何平台的 MCP/工具。复制到任意智能体客户端的 skills 目录即可使用：
- WorkBuddy：`~/.workbuddy/skills/z-home-inspect/`
- Claude：`~/.claude/skills/z-home-inspect/`
- Cursor：`~/.cursor/skills/z-home-inspect/`
- 其它兼容客户端（Codex / Windsurf / Gemini / Copilot / OpenClaw 等）同理。
技能内如需引用本地资料，一律使用「技能目录相对路径」（如 `本技能目录内的 references/`），禁止硬编码 `~/.workbuddy` 或 `/Users/xxx` 等绝对路径。
