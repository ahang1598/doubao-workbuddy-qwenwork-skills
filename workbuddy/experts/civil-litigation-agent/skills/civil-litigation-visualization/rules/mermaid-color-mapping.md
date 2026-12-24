# Mermaid 色板映射表（壳层色 + 语义色）

> **定位**：本文件为 civil-litigation-visualization Mermaid classDef 与 themeVariables 色值的权威映射 SSOT。
> **上游 SSOT**：`../../civil-litigation/references/html-output-style-spec.md` §2.1 壳层色板（paper / n-* 灰阶 / ink）+ §2.2 语义色沿用条款。
> **废止**：v2.1.1 的 `info-*` 蓝色系（`#eff8ff` / `#175cd3` / `#b2ddff` / `#1570ef` / `#2e90fa`）与冷灰系（`#6b7280` / `#9aa2ae` / `#c9ced6` / `#0a0d12` / `#384152`）自 v2.5.0 起全部停用，改由暖纸墨色壳层承载。
> **生效版本**：v2.5.0 起 Mermaid classDef / themeVariables 使用本文件色值。
> **同步要求**：修改本文件色值时，必须同步更新以下 5 个文件：`mermaid-style-rules.md` §4.1 / `chart-templates.md` §A-G / `chart-selection-rules.md` §6 / `output-spec.md` §4+§7.5 / `html-template.html` themeVariables。

---

## 目录

- [§1 通用语义体系（timeline/evidence/flow/dispute/matrix/data_table）](#1-通用语义体系)
- [§2 法律角色体系（relation 专用）](#2-法律角色体系)
- [§3 证据强度体系（evidence 专用）](#3-证据强度体系)
- [§4 流程/争议/其他 classDef](#4-流程争议其他-classdef)
- [§5 themeVariables 6 风格 × 7 键映射表](#5-themevariables-6-风格--7-键映射表)
- [§6 旧值对照（历史两段）](#6-旧值对照)

---

## 令牌口径

| 令牌类 | 名称 | 来源 |
|---|---|---|
| 壳层 | `ink` `n-950` `n-700` `n-500` `n-300` `n-100` `n-50` `white` `muted` | `html-output-style-spec.md` §2.1，可随壳层改版变动 |
| 语义 | `semantic-danger` / `semantic-warning` / `semantic-success` | `html-output-style-spec.md` §2.2，属信息编码色，**不随壳层改版变动** |

> 语义色在暖纸底上的唯一限制：浅色语义底（`#fef3f2` / `#fffaeb` / `#ecfdf3`）只用于节点与标签，不得整页铺底；节点内必须有文字，不允许只靠颜色表达风险。

---

## §1 通用语义体系

> 适用于 timeline / evidence / flow / dispute / matrix / data_table 图表类型。

| classDef | 令牌 | 色值 | 用途 |
|----------|------|------|------|
| `key` | ink / white / n-950 | `fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px` | 核心节点——墨色填充+白字 |
| `normal` | n-100 / n-950 / n-300 | `fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px` | 普通节点——浅纸灰填充+墨字 |
| `warn` | semantic-danger | `fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px` | 警告/争议——浅红填充+深红字 |
| `success` | semantic-success | `fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px` | 成功/支持——浅绿填充+深绿字 |
| `weak` | n-50 / n-700 / n-300 | `fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5` | 弱关联——浅底填充+灰色虚线 |
| `accent` | semantic-warning | `fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px` | 强调节点——琥珀底+深琥珀字 |

---

## §2 法律角色体系

> **仅 relation（主体关系图）使用**。禁止在 relation 外使用此体系中的 classDef。

| classDef | 令牌 | 色值 | 用途 |
|----------|------|------|------|
| `client` | ink / white / ink | `fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px` | 委托人/我方——墨色实心+白字 |
| `counterparty` | muted / white / n-950 | `fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px` | 对方当事人——次级墨色+白字 |
| `thirdparty` | n-100 / n-950 / n-300 | `fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px` | 第三方——浅纸灰+墨字 |
| `contract` | semantic-success | `fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3` | 合同/正常事件——浅绿填充+绿色虚线 |
| `dispute` | semantic-danger | `fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3` | 争议/异常——浅红填充+红色虚线 |
| `note` | n-50 / n-700 / n-300 | `fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5` | 旁注/补充——浅底填充+灰色虚线 |

---

## §3 证据强度体系

> 适用于 evidence（证据关联图）类型。

| classDef | 令牌 | 色值 | 用途 |
|----------|------|------|------|
| `evidence-strong` | semantic-success | `fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px` | 证据强——浅绿+深绿 |
| `evidence-medium` | semantic-warning | `fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px` | 证据中——浅琥珀+深琥珀 |
| `evidence-weak` | semantic-danger | `fill:#fef3f2,color:#b42318,stroke:#fecdca,stroke-width:1px` | 证据弱——浅红+深红 |

---

## §4 流程/争议/其他 classDef

> 适用于 flow / dispute 等图表类型的专用 classDef。

| classDef | 令牌 | 色值 | 用途 |
|----------|------|------|------|
| `startend` | ink / white / n-950 | `fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px` | 流程起止节点 |
| `process` | n-100 / n-950 / n-300 | `fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px` | 普通步骤 |
| `decision` | semantic-warning | `fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px` | 判断节点 |
| `loop` | n-50 / n-700 / n-300 | `fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5` | 循环/回退 |
| `fact` | semantic-warning | `fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px` | 事实节点（evidence） |
| `fact_node` | n-100 / n-950 / n-300 | `fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px` | 事实节点（dispute+subgraph） |
| `contract_node` | semantic-success | `fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px` | 合同节点（dispute+subgraph） |
| `dispute_node` | semantic-danger | `fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px` | 争议节点（dispute+subgraph） |
| `support_node` | semantic-success | `fill:#ecfdf3,stroke:#12b76a,stroke-width:1px` | 我方证据（dispute+subgraph） |
| `counter_node` | semantic-warning | `fill:#fffaeb,stroke:#f79009,stroke-width:1px` | 对方抗辩（dispute+subgraph） |
| `support` | semantic-success | `fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px` | 我方证据（dispute，无subgraph） |
| `counter` | semantic-warning | `fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px` | 对方抗辩（dispute，无subgraph） |
| `link` | n-50 / n-700 / n-300 | `fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5` | 争议间关联（dispute） |
| `gap` | semantic-danger | `fill:#fef3f2,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 5` | 证据缺口（evidence） |
| `high_risk` | semantic-danger | `fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:3px` | 高风险标注（dispute） |

---

## §5 themeVariables 6 风格 × 7 键映射表

> `fontSize` 统一为 `'15px'`，不按风格替换。六种风格共用同一套壳层色板，差异只在底色深浅与描边轻重，不再切换色相。

| 风格 | primaryColor | primaryTextColor | primaryBorderColor | lineColor | secondaryColor | tertiaryColor |
|------|-------------|-----------------|-------------------|-----------|---------------|--------------|
| **正式** | `#efefe8` | `#202020` | `#d0d0c9` | `#d0d0c9` | `#f7f7f2` | `#ffffff` |
| **商务** | `#efefe8` | `#202020` | `#4e4d49` | `#4e4d49` | `#f7f7f2` | `#ffffff` |
| **法律** | `#f7f7f2` | `#141413` | `#565653` | `#565653` | `#f7f7f2` | `#ffffff` |
| **极简** | `#f7f7f2` | `#141413` | `#d0d0c9` | `#898985` | `#f7f7f2` | `#ffffff` |
| **科技** | `#141413` | `#f7f7f2` | `#0b7f59` | `#0b7f59` | `#202020` | `#141413` |
| **演示** | `#efefe8` | `#202020` | `#141413` | `#141413` | `#efefe8` | `#ffffff` |

**壳层令牌来源**：

| 键 | 令牌 | 语义 |
|----|------|------|
| `primaryColor` | `n-100: #efefe8` | 图表容器背景色 |
| `primaryTextColor` | `n-950: #202020` | 主文字色 |
| `primaryBorderColor` | `n-300: #d0d0c9` | 主边框色 |
| `lineColor` | `n-300: #d0d0c9` | 连线色 |
| `secondaryColor` | `n-50: #f7f7f2` | 次背景色 |
| `tertiaryColor` | `white: #ffffff` | 第三背景色 |

> **优先级**：classDef 优先级高于 themeVariables。Mermaid 代码中的语义配色不受 themeVariables 覆盖影响。

---

## §6 旧值对照

历史分两段，供排查和回归测试使用。当前有效值以 §1-§5 为准。

### §6.1 v2.1.0（Tailwind）→ v2.1.1（info 蓝）

| classDef | v2.1.0 | → | v2.1.1 |
|----------|--------|---|--------|
| `key` | fill:#1d4ed8,color:#fff,stroke:#1e3a8a | → | fill:#1570ef,color:#ffffff,stroke:#175cd3 |
| `normal` | fill:#eff6ff,color:#1e3a8a,stroke:#93c5fd | → | fill:#eff8ff,color:#175cd3,stroke:#b2ddff |
| `warn` | fill:#fee2e2,color:#991b1b,stroke:#dc2626 | → | fill:#fef3f2,color:#b42318,stroke:#d92d20 |
| `success` | fill:#dcfce7,color:#166534,stroke:#22c55e | → | fill:#ecfdf3,color:#027a48,stroke:#12b76a |
| `weak` | fill:#f9fafb,color:#6b7280,stroke:#d1d5db | → | fill:#f6f7f9,color:#6b7280,stroke:#c9ced6 |
| `accent` | fill:#fef3c7,color:#92400e,stroke:#fbbf24 | → | fill:#fffaeb,color:#b54708,stroke:#f79009 |

### §6.2 v2.1.0（Tailwind）→ v2.1.1（info 蓝）

| classDef | v2.1.0 | → | v2.1.1 |
|----------|--------|---|--------|
| `client` | fill:#1d4ed8,color:#fff,stroke:#0f172a | → | fill:#1570ef,color:#ffffff,stroke:#0a0d12 |
| `counterparty` | fill:#0369a1,color:#fff,stroke:#075985 | → | fill:#2e90fa,color:#ffffff,stroke:#175cd3 |
| `thirdparty` | fill:#eff6ff,color:#1e40af,stroke:#60a5fa | → | fill:#eff8ff,color:#175cd3,stroke:#b2ddff |
| `contract` | fill:#dcfce7,color:#166534,stroke:#22c55e | → | fill:#ecfdf3,color:#027a48,stroke:#12b76a |
| `dispute` | fill:#fee2e2,color:#991b1b,stroke:#dc2626 | → | fill:#fef3f2,color:#b42318,stroke:#d92d20 |
| `note` | fill:#f9fafb,color:#6b7280,stroke:#d1d5db | → | fill:#f6f7f9,color:#6b7280,stroke:#c9ced6 |

### §6.3 v2.1.1 themeVariables（正式风格，历史）

| 键 | 值 |
|----|-----|
| primaryColor | #eff8ff |
| primaryTextColor | #175cd3 |
| primaryBorderColor | #b2ddff |
| lineColor | #b2ddff |
| secondaryColor | #f6f7f9 |
| tertiaryColor | #ffffff |

### §6.4 v2.1.1（info 蓝）→ v2.5.0（暖纸墨色）

| 类别 | v2.1.1 | → | v2.5.0 | 令牌 |
|------|--------|---|--------|------|
| 核心填充 | #1570ef | → | #141413 | ink |
| 次级填充 | #2e90fa | → | #4e4d49 | muted |
| 浅底填充 | #eff8ff | → | #efefe8 | n-100 |
| 文字 | #175cd3 | → | #202020 | n-950 |
| 次级文字 | #6b7280 | → | #565653 | n-700 |
| 弱化文字 | #9aa2ae | → | #898985 | n-500 |
| 边框 | #b2ddff / #c9ced6 | → | #d0d0c9 | n-300 |
| 极浅底 | #f6f7f9 | → | #f7f7f2 | n-50 |
| 分隔线 | #e2e5ea | → | #e3e3dc | n-200 |
| 深墨 | #0a0d12 / #384152 | → | #141413 / #202020 | ink / n-950 |
| 进度线绿 | #32d583 / #a6f4c5 | → | #0b7f59 / #e7f2ed | status-available |

> 语义色（`#fef3f2` / `#b42318` / `#d92d20` / `#ecfdf3` / `#027a48` / `#12b76a` / `#fffaeb` / `#b54708` / `#f79009` / `#fecdca`）跨版本不变，故不在本表。

---

> **版本**：v2.0.0 | 2026-12-10 | 色源由 info 蓝改为暖纸墨色壳层，新增 v2.5.0 迁移对照（§6.4），六风格统一壳层色
> **历史**：v1.0.0 | 2026-06-16 | 建立 Mermaid classDef + themeVariables ↔ Richee Design Token 映射体系（已于 v2.5.0 废止）
