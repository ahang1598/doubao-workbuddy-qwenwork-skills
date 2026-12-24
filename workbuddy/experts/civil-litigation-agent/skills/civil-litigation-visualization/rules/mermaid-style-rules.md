# Mermaid 风格规则（mermaid-style-rules）

> **SSOT 引用声明**：本文件的 Mermaid classDef 配色体系遵循 `rules/mermaid-color-mapping.md`（本技能 Mermaid ↔ Richee Design Token 映射表 v1.0.0）。
> HTML 输出中的**壳层** CSS 色值（页面底、正文墨色、分隔线、标题与正文字体）遵循 `../../civil-litigation/references/html-output-style-spec.md`（本专家本地单一事实源，不再引用外部 `base/rule/` 路径）。
> **语义色**（风险/证据强度/争点）遵循本技能 `rules/mermaid-color-mapping.md`，不随壳层改版重定义。
> **图表尺寸/布局/方向规则以 `references/workflow-detail.md` §4 为准**。
> **v2.1.1 变更**：Mermaid classDef 色值从 Tailwind 体系全面迁移至 Richee Design Token 体系（详见 `rules/mermaid-color-mapping.md` §6 旧值对照）。
> **v2.2.0 变更**：新增 §5.1.2 TB 变体模板 + 选型规则；新增 §9 节点内容红线。
> **v2.3.0 变更**：§5.1 timeline Mermaid 规则 **DEPRECATED**——HTML 输出层已迁移至 C09 时间轴 HTML 组件（`templates/components/c09-timeline.md`）。Mermaid timeline/伪时间轴代码仅保留用于会话窗口（轨道1）预览，不再用于 HTML 文件（轨道2）输出。详见 `rules/chart-selection-rules.md` §2.8。

## 目录

- [§1 通用代码规范](#1-通用代码规范)
- [§2 节点命名规范](#2-节点命名规范)
- [§3 连线标注规范](#3-连线标注规范)
- [§4 classDef 样式库](#4-classdef-样式库)
- [§5 各类型图表特殊规则](#5-各类型图表特殊规则)
- [§6 常见错误与修复](#6-常见错误与修复)
- [§7 跨渲染器兼容性规范](#7-跨渲染器兼容性规范)
- [§8 视觉设计系统](#8-视觉设计系统)

---

## §1 通用代码规范

### 1.1 代码结构

- 每个节点占一行
- 子图/分组使用缩进（2空格）
- classDef 定义放在代码末尾
- class 声明放在 classDef 之后
- 空行分隔不同逻辑块

### 1.2 语法要求

- 节点ID：英文小写+下划线（如 `company_a`、`event_01`）。**例外**：dispute 图使用 subgraph 分组时，节点ID使用大写字母+数字（如 `F1`/`C1`/`D1`），以便与现有小写前缀（`d1`争议旁注、`f1`事实节点）区分（参见 §5.5.1）
- 节点标签：使用方括号 `[]`，内容为中文
- 节点标签长度：≤ 20 字
- 判断节点：使用花括号 `{}`
- 起止节点：使用圆角 `([{...}])`

### 1.3 可渲染性保证

- 不使用 Mermaid 不支持的语法特性
- 不使用特殊字符（`<`、`>`、`&`、`#`）在标签中（使用 HTML 实体替代）
- 不使用过深的嵌套层级（≤ 3 层）
- 确保所有节点ID唯一
- **禁止 `&` 多目标运算符**（如 `A --> B & C`），拆为独立连线
- **subgraph ID 使用纯 ASCII**，中文作为显示名（如 `subgraph sg_party[甲方主体]`）
- **不使用 Emoji 字符**在节点标签中，用 classDef 颜色或文本标记替代
- **跨 subgraph 连线**须使用完整节点 ID，且每条边独占一行
- **禁止连线指向 subgraph ID 本身**：连线必须指向 subgraph 内部的具体节点 ID（如 `F1 --> D1` ✅），禁止指向 subgraph ID（如 `F1 --> sg_dispute` ❌，会导致渲染空白或连线丢失）

---

## §2 节点命名规范

### 2.1 ID命名规则

| 类型 | 前缀 | 示例 |
|------|------|------|
| 主体/人物 | p_ 或 company_ | `company_a`、`p_zhangsan` |
| 事件/步骤 | event_ 或 step_ | `event_01`、`step_review` |
| 证据 | evidence_ 或 ev_ | `ev_01`、`evidence_contract` |
| 争议 | dispute_ 或 d_ | `d_01`、`dispute_breach` |
| 判断 | decision_ 或 dec_ | `dec_complete` |
| 起止 | start / end | `start`、`end` |
| 旁注 | n | `n1`、`n2`、`n3` |
| **subgraph** | **sg_** | **`sg_party`、`sg_evidence`** |

### 2.1.1 subgraph 命名铁律

- **ID**：必须使用 `sg_` 前缀的纯 ASCII 标识符（如 `sg_party`、`sg_fact`、`sg_ev`）
- **显示名**：中文放在方括号内（如 `subgraph sg_party[甲方主体]`）
- **禁止**：直接用中文作 subgraph ID（如 `subgraph 甲方主体` ❌）
- **禁止**：subgraph ID 含空格或特殊字符
- **禁止**：classDef 名称与任何 subgraph ID 同名（如 `subgraph sg_dispute` 与 `classDef sg_dispute` 同名会导致样式冲突或渲染异常）。建议对争议类 classDef 使用 `_node` 后缀（如 `dispute_node`）

```mermaid
%% ✅ 正确写法
subgraph sg_party[甲方主体]
    a1[甲公司]
end

%% ❌ 错误写法（部分渲染器解析失败）
subgraph 甲方主体
    a1[甲公司]
end
```

### 2.2 标签措辞

| 节点类型 | 标签格式 | 示例 |
|----------|----------|------|
| 主体 | 名称-角色（短横线连接） | `甲公司-甲方`、`张三-法定代表人` |
| 事件 | 动作+对象 | `签订买卖合同` |
| 证据 | 证据名称+强度标记 | `买卖合同-原件`、`微信记录-中` |
| 步骤 | 动作描述 | `审核材料` |
| 判断 | 条件问句 | `材料是否齐全？` |
| 争议 | 焦点陈述 | `是否构成违约` |
| 旁注 | 关系类型-日期-金额/状态 | `公会合作-2.23-5万已付` |

> **禁止**：在标签中使用括号表示角色（如 `甲公司（甲方）` ❌），统一使用短横线（`甲公司-甲方` ✅）。原因：括号在部分渲染器中可能被解析为 Mermaid 语法。

---

## §3 连线标注规范

### 3.1 关系类型标注

| 关系类型 | 标注格式 | 示例 |
|----------|----------|------|
| 合同关系 | `合同类型` | `买卖合同`、`租赁合同` |
| 股权关系 | `持股比例` | `控股80%`、`参股30%` |
| 资金流向 | `资金动作+金额` | `支付50万元`、`代收货款` |
| 代理关系 | `代理类型` | `委托代理`、`法定代表` |
| 证明关系 | `证明程度` | `直接证明`、`间接佐证` |
| 流程方向 | `条件/动作` | `是`、`否`、`退回补充` |

### 3.2 连线样式

| 样式 | 含义 | 语法 |
|------|------|------|
| 实线箭头 | 强关系/必然路径 | `-->` |
| 虚线箭头 | 弱关系/可选路径 | `-.->` |
| 粗线箭头 | 核心关系 | `==>` |
| 无箭头线 | 关联/并列 | `---` |

> **禁止语法**：`<-->`（双向箭头，兼容性差）、`&` 多目标运算符（如 `A --> B & C`）。多目标时拆为独立连线行。

### 3.2.1 跨 subgraph 连线规则

- **允许**跨 subgraph 连线，但必须使用完整节点 ID 且每条边独占一行
- **禁止**在跨 subgraph 连线中使用 `&` 运算符
- 如渲染器不支持跨 subgraph 连线，降级方案：移除 subgraph，改用 classDef 分组模拟视觉区分

```mermaid
%% ✅ 正确：每条边独立
subgraph sg_a[甲方]
    a1[甲公司]
end
subgraph sg_b[乙方]
    b1[乙公司]
end
a1 -->|合同关系| b1

%% ❌ 错误：& 运算符
a1 -->|关系| b1 & b2
```

### 3.3 标签简洁规则

- 连线标签 ≤ 10 字
- 使用短语而非完整句子
- 同类关系使用统一措辞

---

## §4 classDef 样式库

### 4.1 语义样式

```mermaid
%% 核心节点 - 墨色填充+白字 (壳层 ink / n-950)
classDef key fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px

%% 普通节点 - 浅纸灰填充+墨字 (壳层 n-100 / n-300)
classDef normal fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px

%% 警告节点 - 红色系 (语义 danger)
classDef warn fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px

%% 成功/支持节点 - 绿色系 (语义 success)
classDef success fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px

%% 弱关联 - 灰色虚线 (壳层 n-50 / n-700)
classDef weak fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5

%% 强调节点 - 琥珀 (语义 warning)
classDef accent fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px

%% 旁注节点 - 灰色虚线（用于 relation 图合同详情，与 weak 色值相同但语义不同）
classDef note fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5

%% 争议节点 - 红色强调（与 §8.3 四层配色 dispute 统一，语义 danger）
classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px

%% 证据强 - 绿色 (语义 success)
classDef evidence-strong fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:2px

%% 证据中 - 琥珀 (语义 warning)
classDef evidence-medium fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px

%% 证据弱 - 红色 (语义 danger)
classDef evidence-weak fill:#fef3f2,color:#b42318,stroke:#fecdca,stroke-width:1px
```

### 4.2 使用原则

- 同一图表中使用的 classDef 数量 ≤ 6 种
- 每种 classDef 至少有1个节点使用
- 优先使用语义化 classDef 名称而非颜色名

### 4.3 两套命名体系适用规则

本文件定义了两套 classDef 命名体系，适用场景不同：

| 命名体系 | 适用图表类型 | 命名示例 | 说明 |
|----------|------------|---------|------|
| **通用语义体系**（§4.1） | timeline / evidence / flow / dispute / matrix / data_table | `key` / `normal` / `warn` / `success` / `weak` / `accent` | 通用视觉层次，按信息重要性分配样式 |
| **法律角色体系**（§8.3） | **relation（主体关系图专用）** | `client` / `counterparty` / `thirdparty` / `contract` / `dispute` / `note` | 按法律角色阵营分配样式，配色即语义 |

**规则**：
- **relation 图必须使用法律角色体系**（`client/counterparty/thirdparty`），不得使用通用语义体系
- **其他图表类型使用通用语义体系**，不得混用法律角色名称
- 两套体系在 `chart-selection-rules.md` §6 的风格方案中使用通用语义体系（风格方案覆盖全部图表类型的配色）

### 4.4 强制配色规范表（v2.0.0 NEW — LLM不可自创配色）

> **此表为强制执行规范。Phase 5.1 第4步 + Phase 7 CHK-11 双重校验。LLM 必须使用对应图表类型的强制classDef列表，禁止自创配色方案。**
>
> **v2.3.0 更新**：timeline 和 flow 在 HTML 输出中已迁移至 Richee HTML 组件（C09/C13），本表中的 Mermaid 配色规范仅适用于会话窗口（轨道1）Mermaid 预览代码。

| 图表类型 | 强制classDef列表 | 禁止使用的classDef | 说明 |
|---------|-----------------|-------------------|------|
| **timeline（轨道1 Mermaid预览仅）** | `normal`, `warn`, `dispute`, `weak` | `client`, `counterparty`, `thirdparty`, `contract`, `plaintiff_node`, `defendant_node`, `loan`, `breach` | **v2.3.0 DEPRECATED for HTML输出**。按事件重要性分配样式；含争议用dispute红色、断点用weak灰色虚线 |
| **relation** | `client`, `counterparty`, `thirdparty`, `contract`, `dispute`, `note` | `normal`, `warn`, `plaintiff_node`, `defendant_node`, `key`, `success` | **必须使用法律角色体系**：client(核心深蓝)/counterparty(中蓝)/thirdparty(浅蓝)/contract(绿色)/dispute(红色)/note(灰色) |
| **evidence** | `fact`, `evidence-strong`, `evidence-medium`, `evidence-weak` | `client`, `dispute`, `normal`, `warn` | 事实节点用fact(琥珀)，证据按强度分三级(绿/黄/红) |
| **flow（轨道1 Mermaid预览仅）** | `startend`, `process`, `decision`, `loop` | `client`, `counterparty`, `dispute`, `normal` | **v2.3.0 DEPRECATED for HTML输出**。起止(青绿)/普通步骤(浅蓝)/判断(橙色)/循环回退(灰虚线) |
| **dispute** | `dispute_node`, `support_node`, `counter_node`, `link` | `client`, `normal`, `dispute`, `breach`, `plaintiff_node` | **注意**：classDef名必须用`_node`后缀（避免与subgraph ID `sg_dispute` 冲突） |
| **dispute（含subgraph）** | `fact_node`, `contract_node`, `dispute_node`, `support_node`, `counter_node` | `fact`, `contract`, `dispute`, `client` | subgraph分组版本使用`_node`后缀命名体系 |

> **违例后果**：Phase 7 CHK-11 发现classDef与图表类型不匹配 → 🔴 BLOCK 阻断输出。必须替换为规范表规定的classDef列表。

---

## §5 各类型图表特殊规则

### 5.1 timeline 特殊规则

> **⚠️ DEPRECATED since v2.3.0**：HTML 输出层的 timeline 图表已迁移至 C09 时间轴 HTML 组件（`templates/components/c09-timeline.md`）。本节 Mermaid timeline/伪时间轴规则**仅保留用于会话窗口（轨道1）Mermaid 代码预览**，不再用于 HTML 文件（轨道2）输出。HTML 文件中的 timeline 应输出 C09 组件 HTML 片段，而非 `<div class="mermaid">` 包裹的 Mermaid 代码。

- 使用 `section` 划分阶段
- 时间格式统一（YYYY-MM 或 YYYY-MM-DD）
- 每个事件占一行
- **事件描述 ≤ 18 字**（动词+对象，禁止完整句子），细节移入证据索引表
- 有证据的事件不在行内标注坐标，改用图表下方**证据索引表**（参见 §5.1.3）
- **断点标注强制**：相邻事件间隔 >30 天必须插入 `YYYY-MM~MM : 履行记录缺失(断点)`

```mermaid
timeline
    title 合同履行争议时间轴
    section 签约履行
        2023-01-15 : 签订买卖合同
        2023-02-20 : 支付首付款
    section 争议发生
        2023-04-01 : 乙方未交付
        2023-04~06 : 履行记录缺失(断点)
        2023-07-01 : 发现违约
```

#### 5.1.1 timeline 样式能力限制声明

Mermaid `timeline` 类型存在以下固有限制，生成时须遵守：

| 限制项 | 说明 | 影响 |
|--------|------|------|
| 不支持 `classDef` | timeline 无法对单个事件应用样式类 | 争议事件无法红色高亮 |
| `section` 配色不可控 | section 颜色由渲染器自动分配，无法自定义 | 无法按语义指定颜色 |
| 文字溢出不可回行 | 事件描述过长时文字溢出，无自动换行 | 事件描述必须极简（≤18字） |
| 时间等距渲染 | timeline 各事件等距排列，不反映实际时间跨度 | 无法视觉表达间隔差异 |
| 无法单独着色事件 | 无法对单个事件节点设置不同背景色 | 争议事件与普通事件视觉无差异 |

**结论**（v2.3.0 更新）：HTML 输出层的 timeline 局限性已由 **C09 时间轴 HTML 组件**解决（红色高亮、色值可控、节点级着色）。以下 flowchart 伪时间轴规则仅用于会话窗口（轨道1）Mermaid 预览，HTML 文件不再使用。

#### 5.1.2 flowchart 伪时间轴规则

> **⚠️ DEPRECATED since v2.3.0**：以下规则仅保留用于会话窗口（轨道1）Mermaid 代码预览。HTML 文件输出使用 C09 时间轴组件替代，不再改用 flowchart 伪时间轴。
>
> **v2.3.0 注意**：以下"应使用 flowchart 伪时间轴"的条件仅影响会话窗口 Mermaid 预览代码的选择，**不影响 HTML 文件输出**（HTML 输出统一走 C09 组件）。

当以下任一条件满足时，会话窗口 Mermaid 预览可使用 `flowchart LR` 替代 `timeline`（**仅预览用，HTML 输出仍走 C09 组件**）：

- 事件数 > 10
- 含争议事件需要红色高亮
- 需要对不同阶段/事件应用不同颜色
- 事件间有明显的强弱/争议/正常区分

**会话窗口预览选型规则**（不影响 HTML 输出）：

```
timeline 会话窗口预览选型
├─ 事件数 ≤ 10 且无争议节点 → ✅ 使用 timeline（简单案件）
├─ 事件数 ≤ 10 且有争议节点 → ⚠️ 会话窗口可用 flowchart 伪时间轴预览
├─ 事件数 11-15 且无争议 → ⚠️ 可用 timeline，事件描述必须极简（≤15字）
├─ 事件数 11-15 且有争议 → 🔴 会话窗口建议 flowchart 伪时间轴预览
└─ 事件数 > 15 → 🔴 会话窗口建议 flowchart 伪时间轴预览（或按阶段拆分多图）
注：以上仅影响会话窗口 Mermaid 预览，HTML 文件输出统一走 C09 组件
```

**flowchart 伪时间轴模板**：

```mermaid
flowchart LR

    subgraph sg_sign[签约阶段]
        e1[2023.01 签订合同]:::normal
        e2[2023.02 支付首付款]:::normal
    end

    subgraph sg_perform[履行阶段]
        e3[2023.04 乙方未交付]:::warn
        e4[2023.04~06 履行缺失-断点]:::weak
    end

    subgraph sg_dispute[争议阶段]
        e5[2023.07 发现违约]:::dispute
        e6[2023.09 提起诉讼]:::normal
    end

    e1 --> e2 --> e3 --> e4 --> e5 --> e6

    classDef normal fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef warn fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef weak fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5
```

**v2.2.0 NEW — TB 降级变体模板**（事件>8 或 subgraph≥4 时使用）：

```mermaid
flowchart TB

    subgraph sg_sign[签约阶段]
        direction LR
        e1[2023.01 签订合同]:::normal
        e2[2023.02 支付首付款]:::normal
    end

    subgraph sg_perform[履行阶段]
        direction LR
        e3[2023.04 乙方未交付]:::warn
        e4[2023.04~06 履行缺失-断点]:::weak
        e5[2023.07 协商无果]:::normal
    end

    subgraph sg_dispute[争议阶段]
        direction LR
        e6[2023.09 提起诉讼]:::normal
        e7[2023.11 一审开庭]:::dispute
    end

    e1 --> e2 --> e3 --> e4 --> e5 --> e6 --> e7
%%  ↑ TB 布局：每行 2-3 节点，纵向推进，不受 820px 横向限制

    classDef normal fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef warn fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef weak fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5
```

> **TB 降级触发条件**（参见 `workflow-detail.md` CHK-7）：
> - 事件节点 >8 或 subgraph ≥4 → 允许降级为 `TB`（纵向堆叠替代横向拉伸）
> - 拆分后单图 ≤8 节点 → 恢复 `LR`
> - subgraph 内 `direction LR` 保留横向阅读直觉

#### 5.1.3 证据索引表规则

timeline 事件行内禁止堆叠证据坐标（如 `[材料A/3/2-原件]`），改用图表下方 Markdown 证据索引表：

```markdown
**证据索引表**

| 事件 | 证据 | 坐标 | 强度 |
|------|------|------|------|
| 签订买卖合同 | 买卖合同 | 材料A/3/2 | 原件 |
| 支付首付款 | 转账凭证 | 材料A/8/1 | 原件 |
| 乙方未交付 | 催告函 | 材料B/12/1 | 待确认 |
```

### 5.2 relation 特殊规则

- 使用 `subgraph` 划分主体群体（按法律角色阵营，禁止按个体分组）
- 强关系用实线，弱关系用虚线
- 关系标签放在连线上方
- 同类主体使用相同样式
- **连线标签精简**：仅写关系类型（如"公会合作""经纪协议"），不超过10字
- **合同详情旁注模式**：日期、金额、条款等详细信息不在连线标签中堆叠，而是拆入**旁注节点**（虚线连接至相关主体节点），如：
  ```mermaid
  A -->|经纪协议| C
  n1[经纪协议-24个月-含保底] -.-> A
  ```
  旁注节点使用 `n` 前缀 ID + `note` 样式（灰色虚线边框），标签 ≤20字
- **禁止在连线标签中使用 `<br/>` 换行**：这是 L3 兼容性禁止项，部分渲染器会渲染空白
- **禁止在节点标签中使用 `<br/>` 换行**：角色/身份用短横线连接（如 `星启公司-甲方`），不换行

#### 5.2.1 关系明细表规则

当单主体旁注节点 >3 个时，所有旁注信息合并为图表下方 Markdown **关系明细表**，图中仅保留关系类型连线：

**降级规则**：

```
relation 旁注评估
├─ 单主体旁注 ≤ 3 个 → ✅ 使用旁注节点（现有模式）
├─ 单主体旁注 4-5 个 → ⚠️ 可用旁注，但标签必须极简（≤12字）
└─ 单主体旁注 > 5 个 → 🔴 必须外置关系明细表
    图中仅保留关系类型连线 + 关系明细表置于图表下方
```

**关系明细表模板**：

```markdown
**关系明细表**

| 关系 | 合同全称 | 金额 | 期限 | 状态 | 证据 |
|------|---------|------|------|------|------|
| 星启→星火聚 | 公会合作协议 | 5万元 | — | 履行中 | 材料A |
| 星启→星火聚 | 居间合同 | 约8,333元 | — | 已付 | 材料B |
| 星启→周燕 | 主播经纪协议 | — | 24个月 | 履行中 | 材料C |
| 周燕→星火聚 | 单方解约 | — | — | 争议 | 材料D |
```

#### 5.2.2 subgraph 禁止同名规则

**铁律**：subgraph 标题不得与内部任何节点标签完全相同（导致"A包含A"视觉悖论）。

```
%% ❌ 错误：subgraph 标题与内部节点同名
subgraph sg_xhj[星火聚公司]
    xhj[星火聚公司]    ← "星火聚公司包含星火聚公司"悖论
end

%% ✅ 正确：subgraph 用角色阵营名
subgraph sg_client[原告方]
    xhj[星火聚公司-原告]
end
```

**规则**：subgraph 标题必须使用**角色阵营名**（如"原告方"/"被告方"/"第三方"），而非实体名称。

#### 5.2.3 数值格式规范

| 场景 | 规范 | 示例 |
|------|------|------|
| 金额 ≥ 1万元 | "X万元" | `5万元`（而非 `50,000元`） |
| 金额 < 1万元 | "X,XXX元" | `8,333元`（而非 `0.8333万元`） |
| 近似金额 | 前缀"约" | `约8,333元` |
| 期限 | "X个月"或"X年" | `24个月`（而非 `24月`） |
| 时间锚点 | "YYYY.MM"格式缀于旁注标签 | `公会合作-2024.02-5万已付` |

### 5.3 evidence 特殊规则

- 事实主张在上层，证据在下层
- 使用 evidence-strong / evidence-medium / evidence-weak 样式
- 证明关系用标签区分（直接证明/间接佐证）
- 关联关系用虚线

### 5.4 flow 特殊规则

- 判断节点必须使用 `{}` 菱形
- 起止节点使用 `([{...}])` 圆角
- 分支路径标注条件
- 循环/回退路径用虚线

### 5.5 dispute 特殊规则

- 争议节点居中
- 支撑证据在左/右两侧
- 对方抗辩使用不同样式
- 争议间关联用虚线

#### 5.5.1 dispute 图 subgraph 分组策略

当争议节点较多（≥3个争议焦点）或需按法律要件分类时，推荐使用 subgraph 分组：

**分组方式**：

| 分组 | subgraph ID | 内容 | 节点前缀 |
|------|------------|------|---------|
| 事实组 | `sg_fact` | 案件事实节点 | `F`（如 `F1`、`F2`，大写以区别于现有小写 `f1` 事实节点） |
| 合同组 | `sg_contract` | 合同条款节点 | `C`（如 `C1`、`C2`，大写以区别于现有小写 `c1` 对方抗辩节点） |
| 争议组 | `sg_dispute` | 争议焦点节点 | `D`（如 `D1`、`D2`，大写以区别于现有小写 `d1` 争议旁注节点） |

> **命名约定说明**：大写前缀 F/C/D 是 §1.2 "英文小写+下划线" 规则的例外，仅在 dispute 图使用 subgraph 分组时适用。原因：与现有模板中的小写前缀（`d1`=争议旁注、`f1`=事实节点、`c1`=对方抗辩）作视觉区分，避免同一图中 ID 混淆。

**铁律**：

1. **连线指向节点而非 subgraph**：`F1 --> D1` ✅，`F1 --> sg_dispute` ❌
2. **classDef 不与 subgraph 同名**：使用 `dispute_node` 而非 `sg_dispute` 作为 classDef 名称
3. **subgraph ID 必须使用 `sg_` 前缀**：遵循 §2.1.1 铁律
4. **争议间关联用虚线**：`D1 -.->|关联| D2`
5. **单 subgraph 节点数 ≤ 5**：超过时按争议大类拆分

### 5.6 matrix 特殊规则

- **输出格式**：Markdown 表格，非 Mermaid
- **列结构**：我方主张 | 对方可能抗辩 | 我方回应策略 | 支撑证据 | 风险等级
- **列宽控制**：每列内容 ≤ 30 字，过长时换行或精简
- **对齐规则**：文本左对齐，风险等级居中
- **风险标注**：🟢 低 / 🟡 中 / 🔴 高，统一放在最右列
- **受众适配**：
  - 法官版：精简为4列（移除"对方可能抗辩"），仅展示主张+策略+证据+风险
  - 客户版：增加"法律依据"列，解释性文字放在表格下方
  - 团队版：增加"备注/版本号"列，支持迭代更新
- **空值处理**：信息不足的单元格标注"（待补充）"或"❓"

### 5.7 data_table 特殊规则

- **输出格式**：Markdown 表格 + 可选文本柱状条
- **数值格式**：金额保留2位小数，百分比保留1位小数
- **对齐规则**：文本左对齐，数值右对齐，百分比居中
- **计算校验**：表格下方必须展示计算校验（各项之和 = 总计）
- **文本柱状条**：长度 = 占比 / 10（取整），使用 `▓` 表示，`░` 补齐至10个字符
  - 示例：占比 65% → `▓▓▓▓▓▓▓░░░`（7个▓ + 3个░）
- **必填列**：项目、金额/数值、计算依据
- **可选列**：占比、证据、可视化、风险
- **受众适配**：
  - 法官版：精简列，突出计算依据和证据
  - 客户版：增加"说明"列，解释计算逻辑
  - 团队版：增加"数据来源"和"更新日期"列
- **空值处理**：缺失数据标注"（待确认）"或"❓"

---

## §6 常见错误与修复

| 错误 | 原因 | 修复方式 |
|------|------|----------|
| 渲染失败：语法错误 | 标签中包含特殊字符 | 使用 HTML 实体（`&lt;` `&gt;` `&amp;`） |
| 节点重叠 | 节点标签过长 | 缩短标签至 ≤ 20 字 |
| 布局混乱 | 缺少方向声明 | 添加 `flowchart LR/TD` |
| 样式不生效 | classDef 拼写错误 | 检查 classDef 和 class 名称匹配 |
| 中文乱码 | 渲染器编码问题 | 确保使用支持中文的渲染环境 |
| 时间轴不分段 | 事件过多 | 使用 section 分阶段 |
| 关系图线条交叉 | 布局方向不当 | 尝试 TD/TB 或调整节点位置 |
| 跨 subgraph 连线不显示 | 渲染器不支持 | 降级为无 subgraph + classDef 分组 |
| `&` 运算符渲染空白 | 兼容性差 | 拆为独立连线行 |
| subgraph 中文名解析失败 | ID 含非 ASCII | 使用 `sg_xxx[中文名]` 格式 |
| Emoji 显示乱码或空白 | 渲染器字体不支持 | 用 classDef 颜色或文本标记替代 |
| `<br/>` 换行不生效 | 渲染器不支持 HTML | 缩短标签至单行；角色用短横线连接（`公司-甲方`）；详情拆入旁注节点 |
| 连线标签超长 | 信息全塞在连线上 | 仅写关系类型（≤10字），日期/金额拆入旁注节点 |
| relation 用 `graph` 声明 | 旧语法兼容性差 | 改用 `flowchart TD/LR` |
| 连线指向 subgraph ID | Mermaid 无法渲染指向 subgraph 的连线 | 改为指向 subgraph 内部具体节点 ID（如 `F1 --> D1`） |
| classDef 与 subgraph ID 同名 | 命名冲突导致样式异常 | classDef 加后缀区分（如 `dispute_node` 替代 `sg_dispute`） |

---

## §7 跨渲染器兼容性规范

### 7.1 兼容性等级

| 等级 | 说明 | 典型渲染器 |
|------|------|-----------|
| L1-安全 | 所有主流渲染器均支持 | Mermaid Live Editor、GitHub、Typora、VS Code 预览 |
| L2-谨慎 | 大部分渲染器支持，少数不支持 | 部分 Agent 内嵌渲染器、旧版 Typora |
| L3-禁止 | 兼容性差，可能导致渲染空白 | 低版本 mermaid.js、部分移动端渲染器 |

### 7.2 语法兼容性矩阵

| 语法 | L1 | L2 | L3 | 替代方案 |
|------|----|----|-----|---------|
| 基本节点 `id[标签]` | ✅ | ✅ | ✅ | — |
| 基本连线 `A --> B` | ✅ | ✅ | ✅ | — |
| 连线标签 `A -->\|text\| B` | ✅ | ✅ | ✅ | — |
| classDef / class | ✅ | ✅ | ✅ | — |
| subgraph（ASCII ID） | ✅ | ✅ | ⚠️ | 无 subgraph + classDef 分组 |
| subgraph（中文 ID） | ⚠️ | ❌ | ❌ | 必须用 `sg_xxx[中文名]` |
| `&` 多目标运算符 | ⚠️ | ❌ | ❌ | 拆为独立连线行 |
| 跨 subgraph 连线 | ⚠️ | ❌ | ❌ | 降级为无 subgraph |
| Emoji 字符 | ⚠️ | ❌ | ❌ | classDef 颜色 + 文本标记 |
| `<br/>` HTML 标签 | ⚠️ | ❌ | ❌ | 缩短标签或拆分节点 |
| `<-->` 双向箭头 | ❌ | ❌ | ❌ | 拆为两条独立有向边 |

### 7.3 安全写法铁律（确保 L1 兼容）

1. **subgraph ID 纯 ASCII**：`subgraph sg_party[甲方主体]`，禁止 `subgraph 甲方主体`
2. **禁用 `&` 运算符**：`A --> B` + `A --> C`，禁止 `A --> B & C`
3. **禁用 Emoji**：用 classDef 颜色 + 文本标记（如 `[证据1-强]` 替代 `[证据1 🟢强]`）
4. **禁用 `<br/>`**：缩短标签至单行，或拆为两个节点
5. **禁用 `<-->`**：拆为 `A --> B` + `B --> A` 两条有向边
6. **跨 subgraph 连线降级方案**：如目标渲染器不支持，移除所有 subgraph，改用 classDef 视觉分组
7. **连线必须指向具体节点 ID，禁止指向 subgraph ID**：`F1 --> D1` ✅，`F1 --> sg_dispute` ❌（渲染空白或丢失连线）
8. **classDef 名称不得与任何 subgraph ID 同名**：使用 `dispute_node` 而非 `sg_dispute` 作为 classDef 名称

### 7.4 证据强度标注兼容写法

| 原写法（Emoji） | 兼容写法 | classDef 配合 |
|----------------|---------|--------------|
| `证据1 🟢强` | `证据1-强` | `classDef evidence-strong fill:#ecfdf3,stroke:#12b76a` |
| `证据2 🟡中` | `证据2-中` | `classDef evidence-medium fill:#fffaeb,stroke:#f79009` |
| `证据3 🔴弱` | `证据3-弱` | `classDef evidence-weak fill:#fef3f2,stroke:#d92d20` |
| `📄原件` | `[原件]` | classDef evidence-strong |
| `📑复印件` | `[复印件]` | classDef evidence-medium |
| `💾电子数据` | `[电子数据]` | classDef evidence-medium |

### 7.5 风险等级标注兼容写法

| 原写法（Emoji） | 兼容写法 | 适用场景 |
|----------------|---------|---------|
| 🟢 低 | 低 / L（Low） | matrix/data_table 表格 |
| 🟡 中 | 中 / M（Medium） | matrix/data_table 表格 |
| 🔴 高 | 高 / H（High） | matrix/data_table 表格 |

> **注意**：matrix 和 data_table 为 Markdown 表格，Emoji 在表格中兼容性较好，可根据目标环境选择保留或替换。Mermaid 图中必须替换。

---

## §8 视觉设计系统

> 本节从顶级法律可视化团队的视角，定义图表生成的美学与专业标准。核心原则：**一眼抓住法律重点，连线即叙事，配色即语义**。

### 8.1 布局策略（方向决定可读性）

| 图表类型 | 首选方向 | 逻辑依据 | 禁止方向 |
|----------|---------|---------|---------|
| relation | **LR**（左→右） | 关系是"谁与谁"的横向对比，左→右 = 权利/资金流动方向 | TD（纵向三层=连线绕行+交叉） |
| evidence | **TB**（上→下） | 证明链是从事实→证据的纵向展开 | LR |
| flow | **TD**（上→下） | 流程是步骤的纵向推进 | — |
| dispute | **LR**（左→右） | 争议链路是从焦点→支撑→抗辩的横向推演 | — |
| timeline | —（Mermaid 内置） | 时间轴自动从左→右 | — |

**布局铁律**：

- **relation 图必须用 LR**：纵向布局（TD）会导致多个主体分三层排列，所有连线变成大弧度贝塞尔曲线交叉（"意大利面"效应），LR 布局下所有连线为短水平线
- **subgraph 按法律角色分组，不按个体分组**：每个主体一个 subgraph 是空间浪费（仅含 1 个节点的 subgraph 无分组价值），应按**阵营/角色**重组

### 8.2 阵营分组策略（subgraph 不是装饰）

**分组原则**：subgraph 应反映法律角色的阵营关系，而非简单罗列个体。

| 场景 | 推荐分组 | 反模式（禁止） |
|------|---------|---------------|
| 买卖合同纠纷 | sg_buyer[买方阵营] / sg_seller[卖方阵营] | 每个主体独占一个 subgraph |
| 居间合同纠纷 | sg_client[委托人阵营] / sg_broker[居间人阵营] / sg_talent[被介绍人] | sg_party1[甲方] / sg_party2[乙方] / sg_party3[丙方] |
| 股权控制关系 | sg_controller[实际控制人] / sg_target[目标公司] / sg_sub[子公司群] | 无 subgraph（关系少时允许） |
| 劳动争议 | sg_employer[用人单位] / sg_employee[劳动者] | — |

**单 subgraph 节点数规则**：

- 1 个主体：不使用 subgraph，用 classDef 颜色区分
- 2-4 个同阵营主体：使用 1 个 subgraph
- >4 个主体：拆为 2-3 个 subgraph（每个 ≤ 3 个节点）

### 8.3 四层配色体系（配色即语义）

**核心原则**：颜色不是装饰，是信息的第二维度。读者应在 0.5 秒内通过颜色识别节点角色和状态。

| 层级 | 语义 | classDef 名 | 色值 | 适用场景 |
|------|------|------------|------|---------|
| L1 核心当事人 | 委托人/我方 | `client` | fill:#141413, color:#fff, stroke:#141413 | relation 图甲方节点 |
| L2 对手方/关联方 | 对方当事人 | `counterparty` | fill:#4e4d49, color:#fff, stroke:#202020 | relation 图乙方节点 |
| L3 第三方/被介绍人 | 无直接对抗的第三方 | `thirdparty` | fill:#efefe8, color:#202020, stroke:#d0d0c9 | relation 图丙方节点 |
| L4 合同/正常事件 | 已签署/已发生 | `contract` | fill:#ecfdf3, color:#027a48, stroke:#12b76a | 旁注节点-合同详情 |
| L5 争议/异常 | 违约/争议/风险 | `dispute` | fill:#fef3f2, color:#b42318, stroke:#d92d20 | 争议旁注/争议连线 |
| L6 旁注/补充 | 补充信息 | `note` | fill:#f7f7f2, color:#565653, stroke:#d0d0c9, dasharray:5 5 | 非争议旁注节点 |

**配色铁律**：

1. **同一图表中 L1-L3 层级必须有色差**：深色(白字)→中色(白字)→浅色(深字)，形成视觉层次
2. **争议节点（L5）必须红色系**：法官/客户扫一眼必须能识别风险点
3. **旁注节点（L6）必须灰色虚线**：与主体节点明确区分，不抢视觉焦点
4. **classDef 数量 ≤ 6 种**：超过 6 种颜色会丧失区分度

### 8.4 争议强化规则（核心争点必须一眼可见）

**问题**：很多关系图将"单方解约""涉嫌违约"等核心争点与普通合同线条混同展示，读者无法快速识别重点。

**规则**：

| 争议元素 | 视觉处理 | 示例 |
|----------|---------|------|
| 争议连线 | 红色虚线（`-.->` + dispute 样式节点） | `c -.->|单方解约| a` |
| 争议旁注 | `dispute` 样式（红色填充+深红边框） | `d1[7.19单方停播-核心争点]` |
| 核心争议连线 | 可加粗 `stroke-width:2px` 或 `stroke-width:3px` | 比普通连线视觉权重更高 |
| 违约事件 | 在连线标签中显式标注"解约""违约" | `c -.->|单方解约| a`（而非仅"通知"） |

**反面案例**（禁止）：

```
c -->|7.19通知| a          ← 淡化了争议性质，且日期不应在连线标签
c -.->|跑路| a            ← 措辞不正式
a -->|经纪协议<br/>7.19解约| c   ← <br/>违规 + 争议淹没在合同标签中
```

**正面案例**（推荐）：

```
c -.->|单方解约| a           ← 清晰、正式、争议性质一目了然
d1[7.19单方停播-核心争点] -.-> c  ← 争议旁注独立标出
```

### 8.5 连线语义铁律（线型即法律含义）

**核心原则**：线型/箭头方向承载法律语义，不能随意选择。

| 线型 | 法律语义 | 示例 | 禁止用法 |
|------|---------|------|---------|
| `-->` 实线箭头 | 已确立的法律关系（合同/股权/代理） | `a -->|买卖合同| b` | 用于争议/待确认关系 |
| `==>` 粗线箭头 | 资金流向/核心履行行为 | `a ==>|支付货款| b` | 用于普通关系（过度强调） |
| `-.->` 虚线箭头 | 弱关系/争议关系/待确认关系 | `c -.->|单方解约| a` | 用于已确立的合同关系 |
| `---` 无箭头线 | 并列/关联（无方向性） | 关联证据之间 | 用于有方向的关系 |

**箭头方向规则**：

| 法律含义 | 箭头方向 | 示例 |
|----------|---------|------|
| 合同关系 | 要约方→承诺方 或 甲方→乙方 | `a -->|买卖合同| b` |
| 资金支付 | 付款方→收款方 | `a ==>|支付50万| b` |
| 居间推荐 | 居间人→委托人（报告机会） | `b -->|推荐签约| a` |
| 争议/违约 | 违约方→守约方 | `c -.->|单方解约| a` |
| 股权控制 | 控制方→被控制方 | `p -->|控股80%| c1` |

### 8.6 旁注节点设计规范

**定位**：旁注节点是主体节点的"信息补充层"，用于承载不便放入连线标签的详情（日期、金额、条款、争议细节）。

| 旁注类型 | classDef | 连线方式 | 标签格式 | 示例 |
|----------|---------|---------|---------|------|
| 合同详情 | `contract`（绿色） | `-.->` 虚线连至相关主体 | `关系类型-日期-金额/状态` | `n1[公会合作-2.23-5万已付]` |
| 争议详情 | `dispute`（红色） | `-.->` 虚线连至相关主体 | `日期-争议性质-关键点` | `d1[7.19单方停播-核心争点]` |
| 补充信息 | `note`（灰色虚线） | `-.->` 虚线连至相关主体 | `补充内容` | `n3[含保底及违约金条款]` |

**旁注铁律**：

1. 旁注节点 ID 使用 `n` 前缀（普通旁注）或 `d` 前缀（争议旁注）
2. 旁注标签 ≤ 20 字，超长信息必须精简
3. 旁注连线方向：旁注→主体（信息补充方向）
4. 同一主体旁注分级处理：≤3 个正常使用；4-5 个标签极简（≤12字）；>5 个必须外置关系明细表（参见 §5.2.1）

### 8.7 图表完整设计检查清单

生成任何 Mermaid 图表后，逐项自检：

- [ ] 方向是否符合图表类型要求（relation=LR, evidence=TB, flow=TD, dispute=LR）
- [ ] subgraph 是否按语义/法律角色分组（禁止每人一框）
- [ ] subgraph 标题是否与内部节点同名（禁止"A包含A"悖论，参见 §5.2.2）
- [ ] 核心当事人是否使用深色填充+白字（client 样式，relation 图适用）
- [ ] 对手方/第三方是否有色差区分（relation 图适用）
- [ ] 连线标签是否 ≤ 10 字（仅关系类型）
- [ ] 合同详情是否拆入旁注节点（禁止 `<br/>` 堆叠，relation 图适用）
- [ ] 单主体旁注是否 >3 个（超过时外置关系明细表，参见 §5.2.1，relation 图适用）
- [ ] 数值格式是否规范（≥1万用"X万元"，<1万用"X,XXX元"，参见 §5.2.3，relation/data_table 图适用）
- [ ] 时间锚点是否完整（旁注标签含 YYYY.MM 格式，参见 §5.2.3，relation 图适用）
- [ ] 争议连线是否为红色虚线 + dispute 样式旁注（relation/dispute 图适用）
- [ ] 资金流向是否使用粗箭头 `==>`（relation 图适用）
- [ ] 箭头方向是否符合法律语义（付款→收款、违约→守约，relation 图适用）
- [ ] classDef 数量是否 ≤ 6 种
- [ ] 全图标签无 `<br/>` / Emoji / `&` 运算符
- [ ] **连线是否指向具体节点 ID**（禁止指向 subgraph ID，如 `F1 --> sg_dispute` ❌）
- [ ] **classDef 名称是否与任何 subgraph ID 冲突**（必须加后缀区分，如 `dispute_node` 替代 `sg_dispute`）

---

## §9 Mermaid 节点内容红线（v2.2.0 NEW）

> **核心原则**：Mermaid 图只表达结构关系，不承载完整事实叙述。节点标签过长或塞入大量细节是图表不可读的根因之一。

### 9.1 节点标签上限收紧

| 维度 | 旧值 | 新值（v2.2.0） |
|------|------|--------------|
| 通用节点标签上限 | 20字 | **18字** |
| timeline 事件描述 | 18字 | **15字**（收紧） |
| 连线标签上限 | 10字 | 10字（不变） |

### 9.2 禁止放入 Mermaid 节点的内容

以下内容**绝对禁止**出现在任何 Mermaid 节点标签中：

| # | 禁止内容 | 应放置位置 | 违规示例 | 正确做法 |
|---|---------|-----------|---------|---------|
| N-1 | **金额数值** | 关系明细表 / 资金明细表 | `支付15万货款` | 节点：`支付货款`，金额放 data_table |
| N-2 | **法条引用** | legal-references 区块 | `依据民诉法第59条追加` | 节点：`申请追加当事人`，法条放参考区 |
| N-3 | **长事实描述（>18字）** | 证据索引表 / 案件概要文字区 | `2023年3月签订商铺租赁合同约定月租2万` | 精简为 `2023.03 签订租赁合同`，详情放表格 |
| N-4 | **证据坐标引用** | 证据索引表 | `买卖合同[材料A/3/2-原件]` | 节点仅写 `签订合同`，坐标放证据索引表 |
| N-5 | **法律判断用语** | 仅 dispute 类节点可用 | timeline 普通节点写 `构成违约` | 改为 `主张违约`，争议节点可用 |
| N-6 | **多行文本（`\n`/`<br/>`）** | 拆分为多个节点或旁注 | `公司-甲方\n注册资本500万` | 拆为主节点 + 旁注节点 |

### 9.3 执行时机

- **Phase 5 生成时**：逐节点检查标签长度，超限自动精简
- **Phase 7 CHK-12 自检**：搜索 `\n` / `<br/>` 违例 → BLOCK
