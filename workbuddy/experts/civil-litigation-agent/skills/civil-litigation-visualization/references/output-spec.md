# 输出规格（output-spec）

## 目录

- [§1 标准输出结构](#1-标准输出结构)
- [§2 图表类型定义](#2-图表类型定义)
- [§3 七种图表模板](#3-七种图表模板)
- [§4 风格配色方案](#4-风格配色方案)
- [§5 JSON输出格式](#5-json输出格式)
- [§6 Markdown输出格式](#6-markdown输出格式)
- [§7 HTML输出格式](#7-html输出格式)

---

## §1 标准输出结构

### 1.1 HTML格式（默认，双轨输出）

`output_format=html` 时，输出**双轨**：会话窗口（即问即见）+ HTML 文件（可独立预览/打印）。

**轨道1：会话窗口输出**

```
图表类型：{timeline | relation | evidence | flow | dispute | matrix | data_table}
选择理由：{为什么选这种图表，1-2句}
标题：{图表标题，≤18字}
摘要：{一句话概括图表核心内容}

```mermaid
{可直接渲染的Mermaid代码，窗口环境自动渲染为图表}
```

{matrix/data_table 为 Markdown 表格}

断点与矛盾分析：{适用类型见 §2 各类型说明}
- {断点或矛盾描述}

优化建议：
- {设计层面的改进建议}
- {内容层面的补充建议}

建议补充信息：
- {用户可补充以优化图表的信息}
```

**轨道2：HTML 文件输出**

```
```html
<!DOCTYPE html>
<html lang="zh-CN">
{完整HTML文件，浏览器打开即渲染，含工具栏/标题/图表/分析/源码折叠区}
</html>
```
```

> HTML 文件详细规格参见 §7。

### 1.2 Mermaid格式（单轨）

`output_format=mermaid` 时，仅输出 Mermaid 代码块：

```
图表类型：{7种类型之一}
选择理由：{1-2句选择依据}
标题：{≤18字}
摘要：{一句话概括}

```mermaid
{可直接渲染的Mermaid代码}
```

断点与矛盾分析：{适用类型见 §2 各类型说明}
- {断点或矛盾描述}

优化建议：
- {设计层面的改进建议}
- {内容层面的补充建议}

建议补充信息：
- {用户可补充以优化图表的信息}
```

### 1.3 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| 图表类型 | 是 | 7种类型之一 |
| 选择理由 | 是 | 1-2句话说明选择依据 |
| 标题 | 是 | ≤18字，简洁明确 |
| 摘要 | 是 | 一句话概括 |
| 图表代码 | 是 | 可直接渲染的Mermaid代码或Markdown表格 |
| 断点与矛盾分析 | 条件 | 各类型适用范围不同，见 §2 |
| 优化建议 | 是 | 至少1条建议 |
| 建议补充信息 | 条件 | 信息不足时提供 |

---

## §2 图表类型定义

### 2.1 时间轴图（timeline）

- **Mermaid语法**：`timeline` 或 `flowchart LR`（伪时间轴）—— **v2.3.0 仅用于会话窗口（轨道1）预览**
- **HTML输出**：**v2.3.0** 迁移至 **C09 时间轴 HTML 组件**（绿色圆点+渐变竖线+阶段标题+描述，纯HTML内联样式）。SSOT: `templates/components/c09-timeline.md`
- **适用**：事件演进、履约过程、案件发展历程
- **核心要素**：时间节点 + 事件描述 + 证据索引表
- **方向**：从左到右
- **节点上限**：单图 ≤ 20 事件（timeline）或 ≤ 15 节点（伪时间轴）
- **事件描述**：**≤ 18 字**（动词+对象，禁止完整句子），细节移入证据索引表
- **断点标注**：相邻事件间隔 >30 天必须插入断点占位行
- **证据锚点**：不在事件行内堆叠证据坐标，改用图表下方 Markdown **证据索引表**
- **断点分析**：适用（时间断点 + 证据断点 + 事实断点 + 时间矛盾 + 内容矛盾 + 证据矛盾）

#### 2.1.1 timeline 已知限制

| 限制项 | 影响 | 替代方案 |
|--------|------|---------|
| 不支持 `classDef` | 争议事件无法红色高亮 | **v2.3.0 已解决**：C09 组件原生支持红色高亮，不再需改用 flowchart 伪时间轴 |
| `section` 配色不可控 | 无法按语义指定颜色 | **v2.3.0 已解决**：C09 组件色值可控 |
| 文字溢出不可回行 | 事件描述过长时溢出 | 事件描述必须 ≤18字 |
| 时间等距渲染 | 无法视觉表达间隔差异 | 插入断点占位行标注间隔 |
| 无法单独着色事件 | 争议与普通事件视觉无差异 | **v2.3.0 已解决**：C09 组件支持节点级着色 |

> **v2.3.0 变更**：timeline 局限性已由 C09 时间轴 HTML 组件解决，不再推荐改用 flowchart 伪时间轴。

### 2.2 主体关系图（relation）

- **Mermaid语法**：`flowchart LR` —— **v2.3.0 条件路由**：节点≤5 时 HTML 输出走 C17 组件
- **HTML输出**：**v2.3.0** 条件路由——节点≤5 走 **C17 主体关系图** HTML 组件（圆形节点+审查面板）；节点>5 保留 Mermaid。SSOT: `templates/components/c17-subject-relation.md`
- **适用**：主体关系、交易结构、股权控制、资金流向
- **核心要素**：主体节点 + 关系连线 + 关系标签 + 旁注节点
- **方向**：**必须 LR**（从左到右），禁止 TD（纵向三层布局导致弧线交叉）
- **节点上限**：单图 ≤ 15 节点（含旁注节点）
- **阵营分组**：按法律角色分组（如委托人阵营/居间人阵营/被介绍人），禁止每人一框
- **配色层次**：核心当事人(client-墨色实心)→对手方(counterparty-次级墨)→第三方(thirdparty-浅纸灰)→争议(dispute-红)→旁注(note-灰)
- **连线语义**：实线=已确立合同、粗线=资金流向、虚线=争议/待确认；箭头方向遵循法律语义
- **旁注节点**：合同详情（日期/金额/条款）和争议详情拆入旁注节点，连线标签仅保留关系类型（≤10字）
- **关系明细表**：当单主体旁注 >3 个时，所有旁注信息合并为图表下方 Markdown 关系明细表（参见 §3.8），图中仅保留关系类型连线
- **断点分析**：不适用

### 2.3 证据关联图（evidence）

- **Mermaid语法**：`flowchart TB` —— **v2.3.0 条件路由**：线性链/结构化对比时 HTML 输出走 C15/C16 组件
- **HTML输出**：**v2.3.0** 条件路由——线性证据链走 **C15 证据链图**（4列卡片+编号标签）；结构化对比走 **C16 事实-证据映射**（表格式）；分支>3 保留 Mermaid。SSOT: `templates/components/c15-evidence-chain.md` / `c16-fact-evidence-map.md`
- **适用**：证据梳理、证明链展示、证据强度可视化
- **核心要素**：事实节点 + 证据节点 + 证明关系 + 强度标注
- **方向**：从上到下
- **节点上限**：单图 ≤ 12 事实 + 8 证据
- **断点分析**：适用（证据断点 + 事实断点 + 证据矛盾）

### 2.4 流程图（flow）

- **Mermaid语法**：`flowchart TD` —— **v2.3.0 仅用于会话窗口（轨道1）预览**
- **HTML输出**：**v2.3.0** 迁移至 **C13 流程图 HTML 组件**（节点卡片+简化连线，grid布局）。SSOT: `templates/components/c13-flow-chart.md`
- **适用**：处理程序、审批路径、步骤分支
- **核心要素**：步骤节点 + 判断菱形 + 分支连线
- **方向**：从上到下
- **节点上限**：单图 ≤ 15 步骤
- **断点分析**：不适用

### 2.5 争议链路图（dispute）

- **Mermaid语法**：`flowchart LR`
- **适用**：争议焦点梳理、关键转折展示、决策链条
- **核心要素**：争议节点 + 证据支撑 + 矛盾标注 + 风险标记
- **方向**：从左到右
- **节点上限**：单图 ≤ 10 争议节点
- **subgraph 分组策略**：当争议焦点 ≥3 个或需按法律要件分类时，使用 subgraph 分组（事实组 `sg_fact` / 合同组 `sg_contract` / 争议组 `sg_dispute`），节点前缀 F/C/D
- **连线指向规则**：连线必须指向 subgraph 内部具体节点 ID（如 `F1 --> D1`），禁止指向 subgraph ID（如 `F1 --> sg_dispute` ❌）
- **classDef 命名**：不得与任何 subgraph ID 同名，建议使用 `_node` 后缀（如 `dispute_node` 替代 `sg_dispute`）
- **断点分析**：不适用

### 2.6 攻防矩阵图（matrix）

- **输出格式**：Markdown 表格（非 Mermaid）—— **v2.3.0 HTML输出迁移至 C12 组件**
- **HTML输出**：**v2.3.0** 迁移至 **C12 风险矩阵 HTML 组件**（二维 grid 布局+行列标签+色值标注）。SSOT: `templates/components/c12-risk-matrix.md`
- **适用**：庭前攻防策略梳理、质证预案、多主张横向对比
- **核心要素**：我方主张 + 对方可能抗辩 + 我方回应策略 + 支撑证据 + 风险等级
- **受众差异化**：法官版精简4列，团队版展开三级细节，客户版含解释
- **行上限**：单表 ≤ 15 行主张
- **断点分析**：适用（策略断点 + 风险盲区 + 证据缺口）

### 2.7 数据结构化表（data_table）

- **输出格式**：Markdown 表格 + 可选文本柱状条 —— **v2.3.0 HTML输出迁移至 C01 组件**
- **HTML输出**：**v2.3.0** 迁移至 **C01 基础表格 HTML 组件**（深色表头+圆角+状态标签）。SSOT: `templates/components/c01-basic-table.md`
- **适用**：赔偿金额拆解、资金流水、损失构成、比例对比
- **核心要素**：项目 + 金额/数值 + 占比 + 计算依据 + 证据
- **子类型**：金额拆解表、资金流水表、损失构成表、比例对比表
- **行上限**：单表 ≤ 20 行
- **断点分析**：适用（数据断点 + 计算矛盾 + 比例异常）

---

## §3 七种图表模板

### 3.1 时间轴图模板

```mermaid
timeline
    title {图表标题}
    section {阶段一}
        {YYYY-MM} : {事件A-≤18字}
        {YYYY-MM} : {事件B-≤18字}
    section {阶段二}
        {YYYY-MM} : {事件C-≤18字}
        {YYYY-MM~MM} : 履行记录缺失(断点)
        {YYYY-MM} : {事件D-≤18字}
```

> **timeline 三条铁律**：
> 1. 事件描述 ≤ 18 字（动词+对象，禁止完整句子）
> 2. 相邻事件间隔 >30 天必须插入断点占位行
> 3. 证据锚点不在事件行内堆叠，改用图表下方证据索引表

### 3.1b flowchart 伪时间轴模板

> **⚠️ v2.3.0 DEPRECATED**：HTML 输出不再使用 flowchart 伪时间轴，含争议节点的高亮已由 C09 时间轴 HTML 组件原生支持。以下模板仅保留用于会话窗口（轨道1）Mermaid 预览。

```mermaid
flowchart LR

    subgraph sg_phase1[{阶段一}]
        e1[{YYYY.MM 事件A}]:::normal
        e2[{YYYY.MM 事件B}]:::normal
    end

    subgraph sg_phase2[{阶段二}]
        e3[{YYYY.MM 争议事件}]:::dispute
        e4[{YYYY.MM~MM 履行缺失-断点}]:::weak
    end

    subgraph sg_phase3[{阶段三}]
        e5[{YYYY.MM 事件E}]:::normal
    end

    e1 --> e2 --> e3 --> e4 --> e5

    classDef normal fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef warn fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef weak fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5
```

> **伪时间轴优势**（仅会话窗口预览）：支持 classDef 全套能力（争议红色高亮、断点灰色虚线、正常墨色实线等）。**v2.3.0 起 HTML 输出走 C09 组件，不再使用伪时间轴。**

### 3.2 主体关系图模板

```mermaid
flowchart LR

    subgraph sg_client[委托人阵营]
        a[{主体A名称-甲方}]
        b[{主体B名称-甲方关联}]
    end
    subgraph sg_counterparty[对方阵营]
        c[{主体C名称-乙方}]
    end
    subgraph sg_thirdparty[第三方]
        d[{主体D名称-丙方}]
    end

    a -->|{关系类型}| c
    a -->|{关系类型}| d
    b -.->|{弱关系}| d

    %% 合同详情旁注（日期/金额/条款不在连线标签中堆叠）
    n1[{合同详情-日期-金额}] -.-> a
    n2[{合同详情-日期-金额}] -.-> c
    %% 争议旁注（红色突出）
    d1[{争议日期-争议性质}] -.-> c

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef contract fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3

    class a,b client
    class c counterparty
    class d thirdparty
    class n1,n2 contract
    class d1 dispute
```

> **relation 图设计铁律**（参见 `rules/mermaid-style-rules.md` §8）：
> 1. **方向必须 LR**：禁止 TD（纵向三层=弧线交叉）
> 2. **subgraph 按阵营分组**：禁止每人一框
> 3. **四层配色**：client(墨色实心)→counterparty(次级墨)→thirdparty(浅纸灰)→dispute(红)
> 4. **连线标签 ≤10字**：详情拆入旁注节点
> 5. **争议红色虚线**：核心争点视觉权重最高

### 3.3 证据关联图模板

```mermaid
flowchart TB
    subgraph sg_fact[事实主张]
        f1[{事实主张1}]
        f2[{事实主张2}]
        f3[{事实主张3}]
    end
    subgraph sg_evidence[证据支撑]
        e1[{证据1-原件}]
        e2[{证据2-复印件}]
        e3[{证据3-电子数据}]
    end

    e1 -->|直接证明| f1
    e2 -->|间接佐证| f2
    e3 -->|佐证| f2
    e1 -.->|关联| f3

    classDef fact fill:#fffaeb,stroke:#f79009,stroke-width:2px
    classDef strong fill:#ecfdf3,stroke:#12b76a,stroke-width:2px
    classDef medium fill:#fffaeb,stroke:#f79009,stroke-width:1px
    classDef weak fill:#fef3f2,stroke:#d92d20,stroke-width:1px

    class f1,f2,f3 fact
    class e1 strong
    class e2 medium
    class e3 weak
```

### 3.4 流程图模板

```mermaid
flowchart TD
    start([{开始}]) --> step1[{步骤1}]
    step1 --> step2[{步骤2}]
    step2 --> decision1{{判断条件}}
    decision1 -->|条件A| step3a[{步骤3A}]
    decision1 -->|条件B| step3b[{步骤3B}]
    step3a --> step4[{步骤4}]
    step3b --> step4
    step4 --> end([{结束}])

    classDef startend fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef process fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef decision fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px

    class start,end startend
    class step1,step2,step3a,step3b,step4 process
    class decision1 decision
```

### 3.5 争议链路图模板

```mermaid
flowchart LR
    d1[{争议焦点1}] --> e1a[{证据支撑A}]
    d1 --> e1b[{证据支撑B}]
    d1 --> c1[{对方抗辩}]
    d2[{争议焦点2}] --> e2a[{证据支撑C}]
    d2 --> c2[{对方抗辩}]

    d1 -.->|关联| d2

    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef support fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px
    classDef counter fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:1px
    classDef link fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5

    class d1,d2 dispute
    class e1a,e1b,e2a support
    class c1,c2 counter
```

> **当使用 subgraph 分组时**，须遵循 `rules/mermaid-style-rules.md` §5.5.1 规则：
> 1. subgraph ID 使用 `sg_` 前缀（`sg_fact` / `sg_contract` / `sg_dispute`）
> 2. 连线指向具体节点 ID，禁止指向 subgraph ID
> 3. classDef 名称加 `_node` 后缀，避免与 subgraph ID 同名
>
> 含 subgraph 分组的完整模板参见 `templates/chart-templates.md` E.3。

### 3.6 攻防矩阵图模板（Markdown 表格）

```markdown
### 攻防矩阵：{案件类型}

| 我方主张 | 对方可能抗辩 | 我方回应策略 | 支撑证据 | 风险等级 |
|---------|------------|------------|---------|---------|
| {主张1} | {抗辩1} | {回应策略1} | {证据1} | 🟢 低 |
| {主张2} | {抗辩2} | {回应策略2} | {证据2} | 🟡 中 |
| {主张3} | {抗辩3} | {回应策略3} | {证据3} | 🔴 高 |

**风险等级说明**：🟢 低 = 证据充分/法律明确；🟡 中 = 存在一定争议空间；🔴 高 = 证据薄弱/法律适用不明
```

### 3.7 数据结构化表模板（Markdown 表格）

**3.7.1 金额拆解表**

```markdown
### {项目名称}金额构成表

| 项目 | 金额（元） | 占比 | 计算依据 | 证据 | 可视化 |
|------|-----------|------|---------|------|--------|
| {项目1} | {金额1} | {占比1}% | {依据1} | {证据1} | ▓▓▓▓▓▓░░░░ |
| {项目2} | {金额2} | {占比2}% | {依据2} | {证据2} | ▓▓▓▓░░░░░░ |
| **合计** | **{总金额}** | **100%** | — | — | ▓▓▓▓▓▓▓▓▓▓ |

> 计算校验：{项目1} + {项目2} = {总金额} ✅
```

**3.7.2 资金流水表**

```markdown
### 资金流水明细表

| 日期 | 方向 | 对方账户 | 金额（元） | 用途/备注 | 证据 |
|------|------|---------|-----------|----------|------|
| {日期1} | 支出 | {账户1} | {金额1} | {用途1} | {证据1} |
| {日期2} | 收入 | {账户2} | {金额2} | {用途2} | {证据2} |
| **合计** | — | — | **{净额}** | — | — |
```

**3.7.3 损失构成表**

```markdown
### 损失构成明细表

| 损失类型 | 直接损失 | 间接损失 | 计算方式 | 证据 | 风险 |
|---------|---------|---------|---------|------|------|
| {类型1} | {金额1} | {金额2} | {方式1} | {证据1} | 🟢 |
| {类型2} | {金额3} | {金额4} | {方式2} | {证据2} | 🟡 |
| **合计** | **{总额}** | **{总额}** | — | — | — |
```

**3.7.4 比例对比表**

```markdown
### {对比主题}比例对比表

| 对比项 | 数值 | 占比 | 对比基准 | 差异 | 可视化 |
|--------|------|------|---------|------|--------|
| {项A} | {数值A} | {占比A}% | {基准} | {差异A} | ▓▓▓▓▓▓▓▓░░ |
| {项B} | {数值B} | {占比B}% | {基准} | {差异B} | ▓▓▓▓░░░░░░ |
```

### 3.8 关系明细表模板

> **适用场景**：relation 图中单主体旁注节点 >3 个时，所有旁注信息外置为关系明细表。

```markdown
**关系明细表**

| 关系 | 合同全称 | 金额 | 期限 | 状态 | 证据 |
|------|---------|------|------|------|------|
| {主体A→主体B} | {合同全称1} | {金额1} | {期限1} | {状态1} | {证据1} |
| {主体A→主体C} | {合同全称2} | {金额2} | {期限2} | {状态2} | {证据2} |
| {主体C→主体A} | {争议事项} | — | — | 争议 | {证据3} |
```

> **数值格式**：金额 ≥1万元用"X万元"，<1万元用"X,XXX元"；近似金额前缀"约"。

---

## §4 风格配色方案

> **色值体系说明**：本节风格配色方案中的色值用于 Mermaid classDef 指令（Mermaid 渲染层），遵循 `rules/mermaid-color-mapping.md`（壳层色 + 语义色映射 SSOT v2.0.0）。
> HTML CSS 层的色值遵循 `../../civil-litigation/references/html-output-style-spec.md` §2.1 壳层色板，两者为独立色值体系，不可混用；但共用同一套暖纸墨色令牌，视觉上属同一设计系统。

### 4.1 六种预设风格

| 风格 | 主色 | 辅色 | 强调色 | 背景色 | 适用场景 |
|------|------|------|--------|--------|----------|
| 正式 | #141413 墨 | #efefe8 浅纸灰 | #d92d20 警示红 | #ffffff 白 | 法官、庭审 |
| 商务 | #4e4d49 次级墨 | #efefe8 浅纸灰 | #f79009 琥珀 | #ffffff 白 | 客户、领导 |
| 法律 | #141413 墨 | #f7f7f2 极浅底 | #d92d20 警示红 | #f7f7f2 极浅底 | 法律文书 |
| 极简 | #202020 深墨 | #ffffff 白 | #141413 墨 | #ffffff 白 | 内部交流 |
| 科技 | #12b76a 支持绿 | #0b7f59 深绿 | #f79009 琥珀 | #141413 墨 | 演示、PPT |
| 演示 | #141413 墨 | #efefe8 浅纸灰 | #f79009 琥珀 | #ffffff 白 | 大屏展示 |

### 4.2 语义配色

| 语义 | 颜色 | 用途 |
|------|------|------|
| 关键/核心 | 主色深填充+白字 | 核心主体、关键步骤 |
| 正常/中性 | 主色浅填充+深字 | 普通节点 |
| 警告/争议 | 红色系 | 争议节点、违约事件 |
| 成功/支持 | 绿色系 | 支持性证据、完成状态 |
| 弱关联 | 浅灰虚线 | 间接关系、待确认 |

---

## §5 JSON输出格式

当 `output_format=json` 时，输出结构化JSON：

```json
{
  "chart_type": "timeline",
  "selection_reason": "用户描述包含明确的时间序列事件",
  "title": "合同履行争议时间轴",
  "summary": "展示从签约到起诉的7个关键节点",
  "diagram_code": "timeline\n    title ...\n    ...",
  "metadata": {
    "audience": "法官",
    "style": "正式",
    "detail_level": "标准",
    "total_nodes": 7,
    "total_evidence_refs": 5
  },
  "gap_analysis": {
    "time_gaps": ["2023-04至2023-06期间缺少详细记录"],
    "evidence_gaps": ["协商过程无书面记录"],
    "contradictions": []
  },
  "design_notes": [
    "核心争议节点用红色高亮",
    "建议补充证据编号以增强可追溯性"
  ],
  "followup_suggestions": [
    "可继续补充每个事件的证据编号",
    "可增加争议节点高亮"
  ]
}
```

**matrix 类型 JSON 示例**：

```json
{
  "chart_type": "matrix",
  "selection_reason": "用户要求梳理攻防策略和质证预案",
  "title": "买卖合同纠纷攻防矩阵",
  "summary": "展示3项主张的攻防对应关系及风险等级",
  "diagram_code": "| 我方主张 | 对方可能抗辩 | 我方回应策略 | 支撑证据 | 风险等级 |\n|---------|------------|------------|---------|---------|\n| ...",
  "metadata": {
    "audience": "内部团队",
    "style": "正式",
    "detail_level": "详细",
    "total_rows": 3,
    "high_risk_count": 1
  },
  "gap_analysis": {
    "strategy_gaps": ["第3项主张缺少直接证据支撑"],
    "risk_blindspots": ["未考虑对方可能提出的不可抗力抗辩"],
    "evidence_gaps": ["损失金额计算缺少第三方鉴定"]
  },
  "design_notes": [
    "高风险项已用🔴标注，建议优先补强证据"
  ],
  "followup_suggestions": [
    "补充不可抗力条款的审查意见",
    "补充损失金额的第三方鉴定报告"
  ]
}
```

**data_table 类型 JSON 示例**：

```json
{
  "chart_type": "data_table",
  "selection_reason": "用户要求拆解赔偿金额构成",
  "title": "违约赔偿金额构成表",
  "summary": "展示5项赔偿请求的金额、占比及计算依据",
  "diagram_code": "| 项目 | 金额（元） | 占比 | 计算依据 | 证据 | ...",
  "metadata": {
    "audience": "法官",
    "style": "正式",
    "detail_level": "标准",
    "total_rows": 5,
    "total_amount": 1500000
  },
  "gap_analysis": {
    "data_gaps": ["间接损失缺少因果关系证明"],
    "calculation_errors": [],
    "proportion_anomalies": ["违约金占比60%，与实际损失比例需核实"]
  },
  "design_notes": [
    "已添加计算校验，各项之和等于总计",
    "文本柱状条直观展示各项占比"
  ],
  "followup_suggestions": [
    "补充间接损失的因果关系证据",
    "核实违约金与实际损失的比例关系"
  ]
}
```

---

## §6 Markdown输出格式

当 `output_format=markdown` 时，输出包含可渲染图表的Markdown文档：

```markdown
# {标题}

> 图表类型：{类型} | 选择理由：{理由}

## 概要

{摘要描述}

## 图表

```mermaid
{Mermaid代码}
```

## 分析

### 断点与矛盾
- {分析内容}

## 优化建议
- {建议内容}

## 建议补充信息
- {补充建议}
```

---

## §7 HTML输出格式

> **SSOT 视觉规范引用声明**：
> HTML 模板中 CSS 色值来源于 `../../civil-litigation/references/html-output-style-spec.md` §2.1 壳层色板（暖纸墨色）。
> Mermaid classDef 配色遵循 `rules/mermaid-color-mapping.md`（壳层色 + 语义色映射 SSOT v2.0.0）。
> 字体方案遵循 `../../civil-litigation/references/html-output-style-spec.md` §三（衬线标题 + 无衬线正文，标题字重固定 600）。
> HTML 架构规范（纯内联样式铁律）遵循 `references/html-format-spec.md` §1.1 / §1.2。

### 7.1 核心契约：纯内联样式铁律模板系统（v2.5.0）

> **强制执行契约，非参考建议。违反任一条将导致 Phase 7 阻断输出。**

v2.5.0 将模板约束从 HARD_BLOCK 集中 CSS 架构迁移至**纯内联样式铁律**（遵循 `references/html-format-spec.md` §1.1 + §1.2 范式唯一性条款）：

- **纯内联样式铁律**：所有 HTML 元素排版使用 `style="..."`，不依赖元素级 CSS class。`<style>` 块仅保留全局规则（@page/@media/页码计数器/Mermaid初始化/打印屏幕辅助class）
- **HTML 结构固定**：由 `assets/html-template.html` 提供骨架（含 9 个 CONTENT_SLOT），LLM **不可自由发挥 HTML 布局**
- **LLM 职责**：填充 SLOT + 替换 themeVariables + 执行 Phase 7 结构化自检
- **约束执行规则**：详见 `rules/template-enforcement-rules.md` —— S/C/M 三类可执行约束表（每项含 trigger_condition/check_method/fail_action 三元组）

> **模板是自包含的**：输出的 HTML 文件无需任何外部 CSS 文件即可在浏览器中正确渲染。

#### 7.1.1 模板来源

- 模板骨架（唯一权威文件）：`assets/html-template.html`（CSS 已内联嵌入）
- **LLM 操作**：直接输出 `html-template.html` 的内容，填充 9 个 SLOT 和 MUST_REPLACE 标注的 themeVariables，不修改 `<style>` 块内的全局规则（@page/@media/页码计数器/Mermaid初始化）

#### 7.1.2 9 个内容插槽（CONTENT_SLOT）

| SLOT | 名称 | 必填 | 填充内容 | 说明 | CHK |
|------|------|------|---------|------|-----|
| `TOOLBAR_INFO` | 工具栏信息 | 是 | `图表类型：{type} \| 受众：{audience} \| 风格：{style}` | 纯文本，无 HTML | CHK-1 |
| `PAGE_TITLE` | 页面标题 | 是 | 图表标题（≤18字） | 纯文本 | CHK-1 |
| `PAGE_SUBTITLE` | 页面副标题 | 是 | 摘要（一句话概括） | 纯文本 | CHK-1 |
| `PAGE_META` | 页面元信息 | 是 | `图表类型：{type} \| 选择理由：{reason}` | 纯文本 | CHK-1 |
| `GENERATED_AT` | **v2.0.0 NEW** 生成时间戳 | 是 | ISO 8601 格式时间戳（如 `2026-05-28T14:30:00+08:00`） | 注入到 `data-generated-at` 属性和版本水印区 | CHK-13 |
| `CASE_OVERVIEW` | 案件概要 | 条件 | 案件基本信息表（HTML `<table style="width:100%; border-collapse:collapse; font-size:13px;">`，含案号/法院/当事人/案由） | content 含案件信息时填充，否则删除此 SLOT | CHK-1 |
| `CHART_BLOCKS` | 图表区块（可重复） | 是 | 1-5 个图表区块，按三轨渲染路径（§7.2.0）选择结构：轨1/轨2组件路径含标题/说明/Richee组件HTML片段；轨3 Mermaid路径含标题/说明/Mermaid容器（含 `.mermaid-error` 错误提示div）/图例/源码折叠 | 完整 HTML 结构（见 §7.2），仅轨3路径的每个 `.mermaid-wrap` 内必须紧跟 `<div class="mermaid-error">` 错误提示区 | CHK-9 |
| `GAP_ANALYSIS` | 断点与矛盾分析 | 条件 | gap-list 结构的分析项 | timeline/evidence/matrix/data_table 类型填充，其他删除此 SLOT | CHK-10 |
| `SUPPLEMENT_INFO` | 可补充信息 | 条件 | 补充信息列表 | 信息不足时填充，信息充足时删除此 SLOT | CHK-10 |

#### 7.1.3 LLM 执行禁用清单（v2.0.0 X1-X10）

> **以下行为被明确禁止，Phase 7 CHK-1~CHK-18 合规自检将对每一项进行检查。**

| # | 禁止行为 | 说明 | CHK |
|---|---------|------|-----|
| X1 | 修改 `<style>` 标签内全局规则 CSS | 全局规则（@page/@media/页码计数器/Mermaid初始化）由模板固定，不可增删改 | CHK-2 |
| X2 | 自由发挥 HTML 布局 | 必须严格使用 `assets/html-template.html` 骨架，不可新增/删除/重组 div 结构 | CHK-1 |
| X3 | 使用元素级 CSS class 排版 | 所有元素排版必须使用内联 `style="..."`。允许的功能 class：`.screen-only`/`.print-only`/`.page-number`/`.mermaid`。Richee 组件使用内联 `style=""` 是组件固有结构 | CHK-3 |
| X4 | 修改页面最大宽度 | `max-width:820px` 由容器 div 内联样式固定 | CHK-4 |
| X5 | 自创圆角档位 | 圆角仅限壳层规定取值：4px（控件）、8px（卡片）、12px（页面级外框/C01 表格容器）、50%（圆形节点），与模板及组件库保持一致 | CHK-1 |
| X6 | 输出法律判断/策略建议/风险评估 | 输出内容黑名单见 workflow-detail §6.4 + SKILL.md §4.5.1 | CHK-10 |
| X7 | 删除或修改 `<noscript>` 标签 | 模板底部的 `<noscript>` 降级提示不可删除 | CHK-1 |
| X8 | 修改 `mermaid.initialize()` 的 `startOnLoad` 为 `false` | 必须保持 `startOnLoad: true`，否则图表不会自动渲染 | CHK-1 |
| **X9** | **v2.0.0 NEW** **删除或修改模板结构标记** | `<!-- CONTENT_SLOT:xxx -->` 占位符须全部替换（不留残留文本）；`data-template-version`、`data-generated-at` 属性不可删除；v2.5.0 起不得重新引入 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记（`<!-- ENFORCE_CHECK:xxx -->` 标记已随 HARD_BLOCK 架构移除，不要求存在） | CHK-6 / CHK-13 / CHK-16 |
| **X10** | **v2.0.0 NEW** **自创 classDef 配色体系** | 必须使用 `mermaid-style-rules.md` §4.4 强制配色规范表中对应图表类型的 classDef 列表，禁止自创颜色方案 | CHK-11 |

### 7.2 图表区块（CHART_BLOCKS）填充规范

`CHART_BLOCKS` 是唯一需要 LLM 生成 HTML 结构的插槽。**v2.3.0** 起，图表区块按**三轨渲染模型**选择不同的填充结构。

#### 7.2.0 三轨渲染模型（v2.3.0 NEW）

```
轨1：HTML组件路径（timeline/flow/matrix/data_table）
  → 输出组件HTML片段，不入 <div class="mermaid">
轨2：组件优先+Mermaid兜底（relation/evidence）
  → 简单场景走组件HTML片段，复杂场景走 Mermaid
轨3：Mermaid路径（dispute + relation/evidence的复杂场景）
  → 保留现有 Mermaid 渲染结构
```

#### 7.2.1 Mermaid 图表区块（dispute + relation/evidence 复杂场景）

```html
<div style="margin-bottom:20px;">
  <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0;">{图表X标题（≤18字）}</p>
  <p style="font-size:12px; color:#565653; margin:0 0 10px 0;">{图表X说明（1句）}</p>
  <div class="mermaid-wrap" style="background:#ffffff; border:1px solid #e3e3dc; padding:16px; overflow-x:auto;">
    <!-- ⚠️ Mermaid 代码必须放在 <div class="mermaid"> 内，不做 HTML 转义 -->
    <div class="mermaid">
{Mermaid 原始代码（保持原样，不做 HTML 转义）}
    </div>
  </div>
  <!-- 图例（条件显示，内联样式） -->
  <!-- 源码折叠（打印隐藏） -->
  <details style="margin-top:12px; border:1px solid #e3e3dc; padding:6px 14px;">
    <summary style="cursor:pointer; font-size:12px; color:#565653; padding:4px 0;">查看 Mermaid 源码（可复制到其他平台渲染）</summary>
    <pre style="background:#f7f7f2; padding:10px; font-size:11px; overflow-x:auto; margin-top:6px;"><code>{Mermaid 源码（必须 HTML 转义：< → &lt; > → &gt; & → &amp;）}</code></pre>
  </details>
</div>
```

#### 7.2.2 Richee 组件区块（timeline/flow/matrix/data_table + relation≤5/evidence线性或结构化，v2.3.0 NEW）

```html
<div style="margin-bottom:20px;">
  <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0;">{图表X标题（≤18字）}</p>
  <p style="font-size:12px; color:#565653; margin:0 0 10px 0;">{图表X说明（1句）}</p>
  <!-- Richee组件HTML片段直接内联 -->
  {C09/C13/C12/C01/C17/C15/C16 组件HTML片段}
</div>
```

> **组件引用清单**：
> | 图表类型 | 组件 | SSOT |
> |---------|------|------|
> | timeline | C09 时间轴 | `templates/components/c09-timeline.md` |
> | flow | C13 流程图 | `templates/components/c13-flow-chart.md` |
> | matrix | C12 风险矩阵 | `templates/components/c12-risk-matrix.md` |
> | data_table | C01 基础表格 | `templates/components/c01-basic-table.md` |
> | relation (≤5节点) | C17 主体关系图 | `templates/components/c17-subject-relation.md` |
> | evidence (线性) | C15 证据链图 | `templates/components/c15-evidence-chain.md` |
> | evidence (结构化) | C16 事实-证据映射 | `templates/components/c16-fact-evidence-map.md` |

> **v2.3.0 关键区分**：轨1/轨2组件路径**不使用 `.mermaid-wrap` 和 `<div class="mermaid">`**，组件HTML片段直接嵌入 `.chart-block` 内。仅轨3 Mermaid 路径继续使用 `.mermaid-wrap` 包裹器。

#### 7.2.3 表格区块（旧的 matrix/data_table，v2.3.0 DEPRECATED）

> **v2.3.0 DEPRECATED**：matrix 已迁移至 C12 组件，data_table 已迁移至 C01 组件。下表结构仅供兼容性参考。

```html
<div style="margin-bottom:20px;">
  <p style="font-size:15px; font-weight:600; color:#141413; margin:0 0 4px 0;">{表格标题（≤18字）}</p>
  <p style="font-size:12px; color:#565653; margin:0 0 10px 0;">{表格说明（1句）}</p>
  <table style="width:100%; border-collapse:collapse; font-size:13px; line-height:1.4;">
    ...
  </table>
</div>
```

### 7.3 断点与矛盾分析（GAP_ANALYSIS）填充规范

```html
<h2 style="font-size:16px; font-weight:600; color:#141413; border-bottom:1px solid #e3e3dc; padding-bottom:6px; margin-top:24px; margin-bottom:12px; line-height:1.35;">断点与矛盾分析</h2>
<ul style="padding-left:0; margin:8px 0 0 0; list-style:none;">
  <li style="margin-bottom:6px; padding:6px 10px; border-left:3px solid #d92d20; background:#fef3f2; font-size:13px; line-height:1.5;"><strong style="font-weight:700; color:#b42318;">高风险</strong>　{严重矛盾描述}</li>
  <li style="margin-bottom:6px; padding:6px 10px; border-left:3px solid #f79009; background:#fffaeb; font-size:13px; line-height:1.5;"><strong style="font-weight:700; color:#b54708;">关注</strong>　{中等断点描述}</li>
  <li style="margin-bottom:6px; padding:6px 10px; border-left:3px solid #d0d0c9; font-size:13px; line-height:1.5; color:#4e4d49;"><strong style="font-weight:700; color:#565653;">提示</strong>　{低严重程度关注项}</li>
</ul>
```

> **内容黑名单**（即使检测到也不输出）：偿还能力评估、执行周期预估、利率合法性判断、调解方案建议、上诉期风险评估、含行动指令的建议（如"应尽快""建议当事人"等）。

### 7.4 优化建议与可补充信息

```html
<h2 style="font-size:16px; font-weight:600; color:#141413; border-bottom:1px solid #e3e3dc; padding-bottom:6px; margin-top:24px; margin-bottom:12px; line-height:1.35;">优化建议</h2>
<ul style="padding-left:1.5em; margin:8px 0 0 0; font-size:13px;">
  <li style="margin-bottom:4px;">{设计层面改进建议}</li>
  <li style="margin-bottom:4px;">{内容层面补充建议}</li>
</ul>

<h2 style="font-size:16px; font-weight:600; color:#141413; border-bottom:1px solid #e3e3dc; padding-bottom:6px; margin-top:24px; margin-bottom:12px; line-height:1.35;">可补充信息</h2>
<ul style="padding-left:1.5em; margin:8px 0 0 0; font-size:13px;">
  <li style="margin-bottom:4px;">{用户可补充以优化图表的信息}</li>
</ul>
```

> 可补充信息仅描述"缺失什么信息"和"为什么重要"，**不写行动指令**（如"建议尽快补充""应核实"等）。

### 7.5 mermaid.js themeVariables（LLM MUST_REPLACE）

生成 HTML 时，必须将模板中 `mermaid.initialize()` 的 `themeVariables` 对象替换为下表中对应风格的配置：

| 风格 | primaryColor | primaryTextColor | primaryBorderColor | lineColor | secondaryColor | tertiaryColor |
|------|-------------|-----------------|-------------------|-----------|---------------|--------------|
| 正式 | `#efefe8` | `#202020` | `#d0d0c9` | `#d0d0c9` | `#f7f7f2` | `#ffffff` |
| 商务 | `#efefe8` | `#202020` | `#4e4d49` | `#4e4d49` | `#f7f7f2` | `#ffffff` |
| 法律 | `#f7f7f2` | `#141413` | `#565653` | `#565653` | `#f7f7f2` | `#ffffff` |
| 极简 | `#f7f7f2` | `#141413` | `#d0d0c9` | `#898985` | `#f7f7f2` | `#ffffff` |
| 科技 | `#141413` | `#f7f7f2` | `#12b76a` | `#12b76a` | `#202020` | `#141413` |
| 演示 | `#efefe8` | `#202020` | `#141413` | `#141413` | `#efefe8` | `#ffffff` |

> **完整键列表（7键）**：primaryColor / primaryTextColor / primaryBorderColor / lineColor / secondaryColor / tertiaryColor / fontSize（`fontSize` 统一为 `'15px'`，不需要按风格替换）。

> **v2.2.0 NEW 全局渲染参数**：`mermaid.initialize()` 中新增 `useMaxWidth: false` 和 `flowchart: { useMaxWidth: false }`，确保 Mermaid SVG 按自然尺寸渲染而不被容器宽度压缩。此参数为全局固定，不随 `style` 参数替换。

> **优先级说明**：classDef 优先级高于 themeVariables，Mermaid 代码中的语义配色（争议红色 `dispute`、我方墨色 `client` 等）不受 themeVariables 覆盖影响。

### 7.6 打印/PDF 适配

- `@page { size: A4 portrait; margin: 15mm 20mm; }` 控制打印页面
- 工具栏和源码折叠区打印时自动隐藏（`@media print` 规则）
- 图表容器去除阴影和边框
- 文档页眉/页脚（SLOT 0 / SLOT 8）在打印时保留
- 用户浏览器 Ctrl+P → 另存为 PDF 即可

### 7.7 离线降级

- CDN 不可用时，`<div class="mermaid">` 中的 Mermaid 代码以文本形式可见
- 源码折叠区始终可用（可复制到 mermaid.live 在线渲染）
- 用户需离线使用时，指定 `output_format=mermaid` 获取纯代码

### 7.8 三轨渲染路径（v2.3.0 从双渲染路径扩展）

HTML 文件内部根据图表类型和复杂度选择三种渲染方式：

| 图表类型 | 渲染方式 | 说明 |
|---------|---------|------|
| **timeline / flow / matrix / data_table** | **Richee HTML 组件（轨1）** | 直接输出 C09/C13/C12/C01 组件 HTML 片段，内联样式，不入 Mermaid 包裹器 |
| **relation (≤5节点) / evidence (线性/结构化)** | **Richee HTML 组件（轨2-优先）** | C17/C15/C16 组件HTML片段 |
| **relation (>5节点) / evidence (分支>3)** | **`<div class="mermaid">` + mermaid.js（轨2-兜底）** | Mermaid 自动渲染 |
| **dispute** | **`<div class="mermaid">` + mermaid.js（轨3）** | 保留 Mermaid（无匹配 Richee 组件） |
