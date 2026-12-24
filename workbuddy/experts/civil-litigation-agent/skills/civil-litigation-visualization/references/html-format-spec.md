# HTML 格式规格（html-format-spec）

> **SSOT 视觉规范引用声明**：
> **壳层**（页面底色、正文墨色、分隔线、标题衬线、正文无衬线、圆角与间距）遵循 `../../civil-litigation/references/html-output-style-spec.md`——本专家本地单一事实源，2026-12-09 按睿契官网 elegant-serif 令牌落地，不再引用外部 `base/rule/` 路径。
> **语义色**（风险、证据强度、争点）遵循 `rules/mermaid-color-mapping.md` 与 `rules/evidence-strength-framework.md`，不随壳层改版重定义。
> HTML 架构规范沿用纯内联样式铁律：所有排版写 `style="..."`，`<style>` 块只放 `@page`、`@media` 与辅助类。

## 目录

- [§0.1 格式阻断规则速查](#01-格式阻断规则速查)
- [§1 样式策略声明](#1-样式策略声明)
- [§2 9 个内容插槽（CONTENT_SLOT）](#2-9-个内容插槽content_slot)
- [§3 LLM 执行禁用清单（X1-X10）](#3-llm-执行禁用清单x1-x10)
- [§4 CSS 变量体系](#4-css-变量体系)
- [§5 mermaid.js 集成](#5-mermaidjs-集成)
- [§6 打印/PDF 适配](#6-打印pdf-适配)
- [§7 离线降级](#7-离线降级)

---

## §0.1 格式阻断规则速查

> **以下为阻断级格式约束，违反任一条将导致 Phase 7 阻断输出。**

| # | 阻断规则 | 说明 |
|---|---------|------|
| R1 | **纯内联样式铁律** | 所有 HTML 元素排版使用 `style="..."`，禁止使用元素级 CSS class。允许的 class 仅有：`.screen-only` / `.print-only` / `.page-number` / `.mermaid` |
| R2 | **禁止 HARD_BLOCK 集中 CSS** | 禁止使用 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记包裹 `<style>` 块作为 LLM 不可修改区。`<style>` 块仅保留全局规则 |
| R3 | **禁止元素级 CSS class 体系** | 禁止为排版目的定义 `.page-container` / `.toolbar` / `.chart-block` 等元素样式 class 并在 HTML 中引用 |
| R4 | **`<style>` 块内容白名单** | `<style>` 块中仅允许以下内容：`@page` / `@media print` / `@media screen` / 页码计数器（`counter-reset`/`counter-increment`） / Mermaid 初始化样式（`.mermaid` 相关） / 打印/屏幕辅助 class（`.screen-only` / `.print-only` / `.page-number`） |
| R5 | **色值取自壳层色板** | 所有内联样式中的色值必须取自 `../../civil-litigation/references/html-output-style-spec.md` §2.1 壳层色板或 §2.2 允许沿用的语义色，禁止自创色值、禁止 v2.1.1 的 info 蓝与冷灰（`#eff8ff` / `#175cd3` / `#1570ef` / `#6b7280` / `#0a0d12` 等） |
| R6 | **模板骨架完整性** | 输出必须使用 `assets/html-template.html` 的骨架结构，9 个 `<!-- CONTENT_SLOT:xxx -->` 全部填充 |
| R7 | **`<noscript>` 不可删除** | 离线降级提示不可删除 |

---

## §1 样式策略声明

### 1.1 样式策略：纯内联 + Richee 组件

本技能采用**纯内联样式 + Richee 组件**样式策略，遵循 `references/html-format-spec.md` §1.1 内联样式铁律 + §1.2 范式唯一性条款。

**具体规则**：
1. **所有 HTML 元素的排版样式使用内联 `style="..."`**，不依赖 CSS class
2. **`<style>` 块仅保留全局规则**：`@page` / `@media print` / `@media screen` / 页码计数器 / Mermaid 初始化 / 打印/屏幕辅助 class（`.screen-only` / `.print-only` / `.page-number`）
3. **允许的 class 名仅限**：`.screen-only` / `.print-only` / `.page-number` / `.mermaid`
4. **Richee 组件（C09/C13/C12/C01/C17/C15/C16）**使用内联 `style="..."` 是组件固有结构，直接复制使用
5. **禁止使用 HARD_BLOCK 集中 CSS 架构**——`<!-- HARD_BLOCK:DONT_MODIFY -->` 标记已移除，LLM 不再有"不可修改区"概念

### 1.2 范式唯一性条款对齐

根据 `references/html-format-spec.md` §1.2 范式唯一性条款：
- 本技能的样式策略固定为"纯内联+Richee组件"（v2.5.0 起，不再引用外部类型注册表）
- 本技能不再允许 HARD_BLOCK 集中 CSS 偏离声明
- 所有 HTML 输出必须遵循唯一的样式范式：内联样式铁律

### 1.3 模板来源

- **唯一权威模板**：`assets/html-template.html`（`<style>` 块仅含全局规则，所有元素样式为内联 `style="..."`）
- **LLM 操作**：直接输出模板原文 + 填充 9 个 SLOT + 替换 themeVariables

### 1.4 约束执行

- Phase 5.1 第 1.5 步：模板一致性校验（对比填充后 HTML 的骨架结构）
- Phase 7 CHK-1~CHK-18：18 项合规自检，任一 🔴 BLOCK 不通过则阻断输出
- `rules/template-enforcement-rules.md`：S/C/M 三类可执行约束表（trigger_condition / check_method / fail_action 三元组）

---

## §2 9 个内容插槽（CONTENT_SLOT）

| SLOT | 名称 | 必填 | 填充内容 |
|------|------|------|---------|
| `TOOLBAR_INFO` | 工具栏信息 | 是 | `图表类型：{type} \| 受众：{audience} \| 风格：{style}` |
| `PAGE_TITLE` | 页面标题 | 是 | 图表标题（≤18字） |
| `PAGE_SUBTITLE` | 页面副标题 | 是 | 摘要（一句话概括） |
| `PAGE_META` | 页面元信息 | 是 | `图表类型：{type} \| 选择理由：{reason}` |
| `GENERATED_AT` | 生成时间戳 | 是 | ISO 8601 格式（如 `2026-05-28T14:30:00+08:00`） |
| `CASE_OVERVIEW` | 案件概要 | 条件 | 案件基本信息表（HTML `<table>` + 内联样式） |
| `CHART_BLOCKS` | 图表区块 | 是 | 1-5 个图表区块（Mermaid 容器、Richee 组件片段或内联样式表格，按三轨渲染路径选择，参见 §5.4） |
| `GAP_ANALYSIS` | 断点分析 | 条件 | gap-list 结构（timeline/evidence/matrix/data_table 适用） |
| `SUPPLEMENT_INFO` | 可补充信息 | 条件 | 补充信息列表（信息不足时填充） |

---

## §3 LLM 执行禁用清单（X1-X10）

| # | 禁止行为 | 说明 |
|---|---------|------|
| X1 | 在 `<style>` 块中定义元素级 CSS class | `<style>` 仅保留全局规则（@page/@media/页码计数器/Mermaid初始化/打印屏幕辅助class） |
| X2 | 自由发挥 HTML 布局 | 必须严格使用模板骨架 |
| X3 | 使用元素级 CSS class 做排版 | 所有排版样式通过内联 `style="..."` 实现。**例外**：Richee 组件（C09/C13/C12/C01/C17/C15/C16）的内联 `style=""` 是组件固有结构，不计为违规；`.screen-only` / `.print-only` / `.page-number` / `.mermaid` 为允许的功能 class |
| X4 | 修改页面最大宽度 | `max-width:820px` 固定 |
| X5 | 自创圆角档位 | 圆角仅限壳层规定取值：4px（按钮/标签等控件）、8px（内容块/卡片）、12px（页面级外框、C01 表格容器）、50%（圆形节点，如 C09 时间轴圆点、C17 主体节点）；不得使用其他数值 |
| X6 | 输出法律判断/策略建议/风险评估 | 内容黑名单 BL-1~BL-8 |
| X7 | 删除或修改 `<noscript>` 标签 | 降级提示不可删除 |
| X8 | 修改 `mermaid.initialize()` 的 `startOnLoad` 为 `false` | 必须保持 `true` |
| X9 | 使用 HARD_BLOCK 集中 CSS 架构 | 禁止 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记包裹 `<style>` 块，禁止将 LLM 可修改区与不可修改区分离 |
| X10 | 自创 classDef 配色体系 | 必须使用 `mermaid-style-rules.md` §4.4 强制配色规范表 |

---

## §4 CSS 变量体系

> **注意**：在纯内联样式策略下，CSS 变量仍可在 `<style>` 块的 `:root` 中声明（这是全局规则），供 `@media print` 等全局规则引用。元素级样式通过内联 `style="..."` 直接使用色值，不依赖 CSS 变量继承。

### 4.1 色板来源

CSS 变量语义别名（`--color-primary-*` / `--color-surface-*` / `--color-gray-*` / `--color-status-*`）全部映射至壳层色板（SSOT: `../../civil-litigation/references/html-output-style-spec.md` §2.1）。旧 `--color-info-*` 别名为 v2.1.1 蓝色系遗留，已废止。

### 4.2 字体栈

```css
--font-serif: 'Noto Serif SC', 'Songti SC', '宋体', serif;
--font-sans: 'Geist', 'PingFang SC', 'Microsoft YaHei', sans-serif;
```

标题（H1/H2）用衬线、字重固定 600；正文、表格、按钮用无衬线。SSOT：`../../civil-litigation/references/html-output-style-spec.md` §三。

### 4.3 字号体系

| 变量 | 值 | 用途 |
|------|-----|------|
| `--text-xl` | 26px（衬线 600） | 页面主标题 |
| `--text-lg` | 19px（衬线 600） | 区块标题 |
| `--text-base` | 15px | 正文 |
| `--text-sm` | 13px | 表格、元信息 |
| `--text-xs` | 11px | 脚注/注释 |

### 4.4 壳层颜色快速参考

> 壳层取色以 `html-output-style-spec.md` §2.1 为准；下表为其在本技能的别名对应。语义色（危险/警告/成功/信息）沿用 `rules/mermaid-color-mapping.md`，不在此重定义。

| 用途 | 变量 | 映射令牌 | 色值 |
|------|------|-----------|------|
| 页面底色 | `--color-paper` | `page-bg` | #f7f7f3 |
| 卡片/内容块底 | `--color-surface` | `white` | #ffffff |
| 表头/标题深色 | `--color-primary-dark` | `ink` | #141413 |
| 正文墨色 | `--color-gray-900` | `ink` | #141413 |
| 次级正文 | `--color-gray-700` | `muted` | #4e4d49 |
| 辅助信息 | `--color-gray-500` | `n-500` | #898985 |
| 分隔线 | `--color-gray-200` | `n-200` | #e3e3dc |
| 控件描边 | `--color-gray-300` | `n-300` | #d0d0c9 |
| 浅底/表头底 | `--color-gray-50` | `n-100` | #efefe8 |
| 极浅底 | `--color-surface-alt` | `n-50` | #f7f7f2 |
| 深色标签底 | `--color-surface-deep` | `n-950` | #202020 |
| 通过/已核验 | `--color-status` | `status-available` | #0b7f59 |
| 通过底 | `--color-status-bg` | `status-available-bg` | #e7f2ed |

---

## §5 mermaid.js 集成

### 5.1 CDN 依赖

```html
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
```

- 版本锁定：mermaid@10，消除跨版本渲染差异
- 离线降级：CDN 不可用时 `<div class="mermaid">` 中代码以文本形式可见

### 5.2 themeVariables 配置

6 种风格预设参见 `output-spec.md` §7.5。LLM 根据 `style` 参数替换 `mermaid.initialize()` 中的 themeVariables 对象。

**核心规则**：
- classDef 优先级高于 themeVariables，Mermaid 代码中的语义配色不受覆盖
- `fontSize` 统一为 `'15px'`
- `startOnLoad` 必须为 `true`

### 5.3 Mermaid 代码放置规则

- `<div class="mermaid">` 内的 Mermaid 代码**保持原样，不做 HTML 转义**
- Mermaid 代码必须紧跟在 `<div class="mermaid">` 行后另起一行书写
- 每个包含 Mermaid 的区块内必须紧跟错误提示区

### 5.4 三轨渲染路径（v2.3.0 从双渲染路径扩展）

| 轨道 | 图表类型 | 渲染方式 | 组件来源 |
|------|---------|---------|---------|
| **轨1** | timeline / flow / matrix / data_table | Richee HTML 组件（C09/C13/C12/C01），**不入** `<div class="mermaid">` | `templates/components/c09-timeline.md` / `c13-flow-chart.md` / `c12-risk-matrix.md` / `c01-basic-table.md` |
| **轨2-优先** | relation (≤5节点) / evidence (线性/结构化) | Richee HTML 组件（C17/C15/C16），**不入** `<div class="mermaid">` | `c17-subject-relation.md` / `c15-evidence-chain.md` / `c16-fact-evidence-map.md` |
| **轨2-兜底** | relation (>5节点) / evidence (分支>3) | `<div class="mermaid">` + mermaid.js | — |
| **轨3** | dispute | `<div class="mermaid">` + mermaid.js | —（无匹配 Richee 组件） |

### 5.5 图表尺寸分级（v2.2.0 NEW）

Mermaid 容器支持叠加尺寸辅助 class 以适应不同复杂度的图表：

| 辅助 class | 宽度 | 适用条件 | 说明 |
|------------|------|---------|------|
| `.mermaid-wrap-sm` | 560px | 节点≤8 + subgraph≤2 | 简单图居中紧凑 |
| 默认 | 820px | 节点 9-15 | 标准宽度 |
| `.mermaid-wrap-lg` | 1200px | 节点 16-20 | 宽容器+横向滚动 |

> 节点 >20 → 触发 §9 拆图，不生成单张 XL 图。尺寸档位选择规则详见 `workflow-detail.md` §4 第12步。

---

## §6 打印/PDF 适配

- `@page { size: A4 portrait; margin: 15mm 20mm; }` 控制打印页面
- 工具栏和源码折叠区打印时自动隐藏（`@media print`）
- 斑马纹打印时透明化（`background: transparent`）
- 文档页眉/页脚打印时保留
- 用户浏览器 Ctrl+P → 另存为 PDF 即可

---

## §7 离线降级

- CDN 不可用时 `<div class="mermaid">` 中代码以文本形式可见
- `<details>` 折叠区始终包含可复制的 Mermaid 源码
- 用户需离线使用时指定 `output_format=mermaid` 获取纯代码
- `<noscript>` 标签在 JavaScript 禁用时提示启用 JS 或使用 mermaid.live

---

> **版本** v2.5.0 | 从 v2.3.0 迁移：HARD_BLOCK 集中 CSS 架构 → 纯内联样式铁律 + Richee 组件。遵循 `references/html-format-spec.md` §1.1 内联样式铁律 + §1.2 范式唯一性条款。`<style>` 块仅保留全局规则（@page/@media/页码计数器/Mermaid初始化/打印屏幕辅助class），所有元素排版样式使用内联 `style="..."`。
