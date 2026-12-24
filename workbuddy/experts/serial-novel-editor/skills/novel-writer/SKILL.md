---
name: novel-writer
description: 长篇连载创作系统。当用户要写小说、规划长篇、续写章节、接管旧稿、审查设定一致性，或设计世界观/角色/大纲/战斗/物品时使用。以「事实账本」维护长篇一致性，覆盖从开书、大纲到逐章写作与审查的全流程，兼顾追读钩子与爽点节奏。Use when the user wants to plan, write, continue, take over, review or repair a novel, especially serialized fiction where continuity matters.
---

# 长篇连载创作系统

## 何时使用

用户提出以下任一请求时加载本技能：

- 写小说 / 短篇 / 片段 / 试写 / 续写
- 规划或维护长篇连载项目
- 接管已有正文并继续写
- 审查设定一致性、修矛盾、润色、重写
- 设计世界观、力量体系、角色、反派、大纲、目录、战斗、物品、伏笔

## 操作步骤

### 第一步：判定任务模式

先判断属于哪一种，再决定门禁强度——不要把长篇连载的门禁套到短篇请求上。

| 模式 | 判定 | 行为 |
|---|---|---|
| 独立短篇 / 片段 | 一次性短篇、单场景、试写、续写片段 | 直接创作；不建项目文件、不强制 DNA / 大纲 / 章末悬念 |
| 长篇连载项目 | 建立或维护多章项目 | 启用状态文件、事实账本、源文档与细纲 |
| 已有作品接管 | 给出已有正文并要求续写 | 先从正文重建事实与进度，不确定项标"未知"，不补造 |
| 局部编辑 / 只读审查 | 润色、查对话、给建议 | 只读目标文本；不建文件、不改账本 |

现实、历史、日常题材可明确记录"无金手指 / 不适用"。

### 第二步：只读必要文件

按用户意图查表读取，不要一次性读完整个参考库。

| 用户意图 | 必读文件 |
|---|---|
| 命令与执行流程 | `references/command-manual.md` |
| 独立短篇 / 片段 | `references/chapter-writing-guide.md` |
| 创建 / 规划长篇 | `references/genre-guide.md`、`references/writing-requirements.md` |
| 接管已有作品 | `references/context-loading-policy.md`、`references/consistency-guide.md` |
| 世界观 / 力量体系 | `references/world-building-guide.md` |
| 角色 / 势力 / 反派 | `references/character-guide.md` |
| 目录 / 详细大纲 | `references/outline-structure.md`、`references/rich-outline-depth-standard.md` |
| 写章节 / 续写 | `references/context-loading-policy.md`、`references/chapter-writing-guide.md` |
| 审查 / 修复 | `references/review-guide.md` |
| 文风 / 声纹 / 对话 | `references/style-guide.md`、`references/voice-style-guide.md`、`references/dialogue-guide.md` |
| 场景 / 战斗 | `references/scene-patterns-guide.md`、`references/pacing-guide.md`、`references/fight-template-rules.md` |
| 物品系统 | `references/item-system-guide.md` |
| 写作技法 / 模式库 | `references/masterpiece-patterns.md`、`references/battle-scene-patterns.md`、`references/item-system-patterns.md`、`references/story-dimension-patterns.md` |
| 合规 / 出海 | `references/compliance-checklist.md` 或 `references/overseas-guide.md` |

### 第三步：按流程执行

- 长篇新书：`/开始` → `/世界观` → `/创作方案` → `/角色开发` → `/开篇方案` → `/目录` → `/一致性检查` → `/大纲扩充` → `/章节`。
- 已有项目续写：对账 `.novel-state.json`、章节文件与事实账本覆盖范围；以已保存正文为证据重建索引，不凭状态文件覆盖正文。
- 写章节：读取上一章末状态 → 定位本章细纲 → 建内部工作卡 → 一稿 → 证据诊断 → 只改有依据的问题 → 保存干净正文 → 更新账本。
- 命令定义与全部命令清单见 `references/command-manual.md`。

### 第四步：写后提交

正文与事实账本（及承诺记录）全部写入成功后，才推进 `lastCommittedChapter`；只读审查不更新状态。

## 正文输出规范（所有模式通用）

- 章节正文文件**只包含标题与正文**：首行为 `# 第{N}章 {标题}`，其后全部为小说正文。
- **章前工作卡/场景卡字段严禁写入正文文件，也不得随正文出现在给用户的回复中**，包括：本章关键词、本章爽点、前章回顾、DNA 承诺、主角主动选择、承诺推进、本章情感核心、章节功能、起始状态、事实风险、标题候选、章末钩子候选、评分、模板来源、编辑记录、下章预告。它们只作内部规划；用户明确要求查看时，再在对话中单独给出简要摘要。
- 任何命令的"输出格式"若与本节冲突，以本节为准。

## 关键约束（P0，仅正式长篇连载）

1. 没有 `fact-ledger.md` 与 `story-dna.md` 时，不得进入正式章节连载（用户明确要求试稿除外）。
2. 章节必须承接上一章的时间、地点、角色状态、伤势、修为、物品与信息边界。
3. 有名角色必须登记进 `characters.md` 后才能承担剧情功能。
4. 能力、修为、规则、资源价格不得违反 `world-building.md` 与 `resource-economy.md`。
5. `/大纲扩充` 单次不超过 10 章；每章必须达到 `references/rich-outline-depth-standard.md` 的深度，禁止用四句摘要冒充细纲。
6. 技法参考只抽象结构、节奏与功能分类；禁止复制专名、桥段、原文句子、标志性道具与独创体系。

## 信息权威与冲突处理

按类型裁决，不用一条总排名混合：用户本次决定 > 作品规范（`story-dna.md` / `world-building.md` / `characters.md` / `resource-economy.md`）> 已发生事实（正文 / `fact-ledger.md`）> 未来计划（创作方案 / 目录 / 细纲）。任何来源缺证据时写"未知 / 原文未明确"，不得补造精确事实。

## 项目文件

核心文件按当前任务读取，非每个命令都必读：`.novel-state.json`、`story-dna.md`、`fact-ledger.md`、`world-building.md`、`characters.md`、`creative-plan.md`、`chapter-directory.md`、`resource-economy.md`、`outlines/outline-{start}-{end}.md`、`chapters/ch{NNN}.md`、`item/原创物品体系大纲.md`、`item/角色物品配置表.md`。状态索引字段见 `references/command-manual.md`。

## 参考资料

- `references/` 收录 73 份创作方法论文档：命令手册（`command-manual.md` 及 `commands-core.md` / `commands-review.md` / `commands-advanced.md`）、长篇使用手册（`long-novel-command-manual.md`）、物品系统（`item-system-guide.md`）、战斗模板（`fight-template-rules.md`），以及写作技法与模式库（`masterpiece-patterns.md`、`battle-scene-patterns.md`、`battle-blueprint-*.md`、`dimension-*.md`、`item-system-patterns.md`、`item-idea-bank.md`、`story-dimension-patterns.md` 等）。
- 技法与模式库均为跨作品共性抽象，只含结构与节奏方法论，不含任何第三方作品的剧情、人物或专有名词；引用时须在输出末尾附"参考资料使用记录与版权声明"。
