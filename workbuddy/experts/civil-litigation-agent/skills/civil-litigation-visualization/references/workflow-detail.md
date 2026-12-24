# 工作流详情（workflow-detail）

## 目录

- [§1 Phase 1：信息接收与预处理](#1-phase-1信息接收与预处理)
- [§2 Phase 2：信息提取与结构化](#2-phase-2信息提取与结构化)
- [§3 Phase 3：图表类型判断](#3-phase-3图表类型判断)
- [§4 Phase 4：图表内容编排](#4-phase-4图表内容编排)
- [§5 Phase 5：图表代码生成](#5-phase-5图表代码生成)
- [§6 Phase 6：断点矛盾分析](#6-phase-6断点矛盾分析)
- [§7 Phase 7：输出组装与优化建议](#7-phase-7输出组装与优化建议)
- [§8 断点矛盾分析规则](#8-断点矛盾分析规则)
- [§9 图表分拆规则](#9-图表分拆规则)

---

## §1 Phase 1：信息接收与预处理

### 输入
用户原始 content + 可选参数

### 处理步骤

1. **内容读取**：完整读取用户输入的 content
2. **参数解析**：解析可选参数（goal / preferred_chart / audience / style / detail_level / output_format）
3. **格式识别**：判断输入格式
   - 自然语言段落 → 进入文本提取模式
   - 结构化列表（- 开头） → 进入列表提取模式
   - JSON结构 → 进入结构化提取模式
   - 上游技能输出 → 直接映射
4. **语言检测**：确认内容语言（中文/英文/混合）
5. **长度评估**：评估内容长度，超长内容（>5000字）标记可能遗漏

### 输出
- 解析后的参数集合
- 输入格式标记
- 内容长度评估

### 信息不足处理
- 标记缺失项但不停止生成
- 在 Phase 7 的"建议补充信息"中列出

---

## §2 Phase 2：信息提取与结构化

`[SCRIPT: information_extractor]`

### 输入
Phase 1 解析结果

### 提取维度

#### 2.1 时间要素
- 具体日期（YYYY-MM-DD）
- 模糊时间（"2023年""去年""三月份"）
- 时间区间（"2023年1月至6月"）
- 时序关系（"之后""之前""同时""先...后..."）
- 时间精度标注（精确/近似/模糊/期间/未知）

#### 2.2 主体要素
- 人物（姓名、称谓）
- 公司/机构（全称、简称）
- 角色（原告、被告、第三人、法定代表人等）
- 群体/部门（项目部、法务部等）

#### 2.3 关系要素
- 合同关系（买卖、租赁、承揽等）
- 股权关系（控股、参股、全资子公司）
- 代理关系（委托代理、法定代理）
- 资金流向（付款、收款、垫付）
- 上下级关系（管理、隶属）
- 关系强度（强/中/弱）

#### 2.4 步骤要素
- 流程步骤（动作+执行者）
- 判断条件（if/then）
- 分支路径（不同情形的处理）
- 循环/回退（退回补充、重新审核）
- 开始/结束节点

#### 2.5 证据要素
- 证据名称
- 证据类型（书证/物证/电子数据/证人证言）
- 证据强度（🟢强/🟡中/🔴弱）
- 证据坐标（{材料ID}/{页码}/{段落号}）
- 可信度（📄原件/📑复印件/💾电子/⚠️待确认）

#### 2.6 争议要素
- 争议焦点
- 矛盾事实
- 风险节点
- 决策分支

#### 2.7 攻防要素
- 我方主张
- 对方可能抗辩
- 回应策略
- 策略风险等级

#### 2.8 数据要素
- 金额/数值
- 计算依据
- 比例/占比
- 资金方向（收入/支出）

### 输出
结构化信息对象，包含上述8个维度的提取结果

---

## §3 Phase 3：图表类型判断

`[SCRIPT: chart_selector]`

### 输入
Phase 2 结构化信息 + 用户参数

### 决策逻辑

#### 3.1 用户指定优先
如果 `preferred_chart` 不为 auto → 直接使用指定类型

#### 3.2 自动判断决策树

```
输入 preferred_chart=auto 且无明确指定
│
├─ time_elements 显著（≥3个时间点/期间）
│  └─ 需要证据锚定 → timeline
│  └─ 纯时间梳理 → timeline
│
├─ relation_elements 显著（≥3个主体 + ≥2种关系）
│  └─ 关系复杂（≥4种关系类型）→ relation
│  └─ 关系简单 → relation
│
├─ evidence_elements 显著（用户要求证据可视化/证据≥3个）
│  └─ 需要展示证明链 → evidence
│
├─ step_elements 显著（≥3个步骤 + 判断分支）
│  └─ 有分支/循环 → flow
│
├─ dispute_elements 显著（≥2个争议焦点）
│  └─ 需要展示攻防 → dispute
│
├─ attack_defense_elements 显著（≥2项主张 + 对方抗辩信息）
│  └─ 需要横向对比 → matrix
│
├─ data_elements 显著（≥2项金额/数值 + 需要拆解）
│  └─ 金额/数据结构化 → data_table
│
└─ 混合信息
   └─ 按 goal 选择最匹配类型
   └─ 建议：可补充第二张图
```

#### 3.3 特征权重

| 特征 | timeline | relation | evidence | flow | dispute | matrix | data_table |
|------|----------|----------|----------|------|---------|--------|------------|
| 时间点数量 | +3 | +0 | +1 | +0 | +1 | +0 | +0 |
| 主体数量 | +0 | +3 | +1 | +1 | +1 | +0 | +0 |
| 关系类型数 | +0 | +3 | +1 | +0 | +1 | +0 | +0 |
| 步骤数量 | +0 | +0 | +0 | +3 | +0 | +0 | +0 |
| 判断分支数 | +0 | +0 | +0 | +3 | +1 | +0 | +0 |
| 证据数量 | +1 | +0 | +3 | +0 | +2 | +1 | +1 |
| 争议焦点数 | +0 | +0 | +1 | +0 | +3 | +2 | +0 |
| 主张/诉求数量 | +0 | +0 | +0 | +0 | +1 | +3 | +0 |
| 金额/数值数据 | +0 | +0 | +0 | +0 | +0 | +0 | +3 |
| goal相关性 | +2 | +2 | +2 | +2 | +2 | +2 | +2 |

### 输出
选定的图表类型 + 选择理由

---

## §4 Phase 4：图表内容编排

`[SCRIPT: chart_designer]`

### 输入
Phase 2 结构化信息 + Phase 3 图表类型 + 风格参数

### 处理步骤

1. **确定标题**：基于 goal 和材料内容，生成 ≤18 字的图表标题
2. **节点筛选**：
   - `detail_level=简略`：仅保留核心节点（≤8个）
   - `detail_level=标准`：保留主要节点（≤12个）
   - `detail_level=详细`：保留所有节点
3. **布局方向选择**（参见 `rules/mermaid-style-rules.md` §8.1）：
   - relation → LR（横向，左→右=权利/资金流动方向）
   - evidence → TB（纵向，上→下=事实→证据）
   - flow → TD（纵向，上→下=步骤推进）
   - dispute → LR（横向，左→右=焦点→支撑→抗辩）
4. **阵营分组**（参见 §8.2）：
   - 识别主体的法律角色（委托人/对方/第三方）
   - 按角色阵营分配 subgraph，禁止每人一框
   - 单 subgraph 节点数 ≤ 3，同阵营主体合并
5. **配色层次规划**（参见 §8.3）：
   - 核心当事人 → client 样式（深色填充+白字）
   - 对手方/关联方 → counterparty 样式（中色填充+白字）
   - 第三方 → thirdparty 样式（浅色填充+深字）
   - 争议 → dispute 样式（红色系）
6. **连线语义设计**（参见 §8.5）：
   - 已确立合同关系 → `-->` 实线箭头
   - 资金流向 → `==>` 粗线箭头
   - 争议/违约/待确认 → `-.->` 虚线箭头
   - 箭头方向遵循法律语义（付款→收款、违约→守约）
7. **旁注节点拆分**（参见 §8.6）：
   - 连线标签仅保留关系类型（≤10字）
   - 合同详情（日期/金额/条款）→ contract 样式旁注
   - 争议详情 → dispute 样式旁注
   - 单主体旁注 ≤ 3 个
8. **争议强化**（参见 §8.4）：
   - 核心争点使用红色虚线 + dispute 旁注
   - 违约事件在连线标签中显式标注"解约""违约"
   - 争议节点视觉权重高于普通节点
9. **分图判断**：节点过多时规划拆分策略
10. **timeline 类型选型**（v2.3.0 更新）：
    - 所有 timeline 类型均走轨1 C09 组件（HTML输出），Mermaid `timeline`/`flowchart LR` 仅用于会话窗口预览
    - 含争议/违约节点 → C09 组件用红色圆点+红色卡片标记
    - 事件数 >10 → C09 组件支持任意数量节点，不再改用 flowchart 伪时间轴
11. **关系明细表判断**（参见 `rules/mermaid-style-rules.md` §5.2.1）：
    - 单主体旁注 ≤3 个 → 使用旁注节点
    - 单主体旁注 >3 个 → 所有旁注外置为 Markdown 关系明细表，图中仅保留关系类型连线
12. **图表尺寸档位选择**（v2.2.0 NEW — 按节点数/边数/subgraph数选择 `.mermaid-wrap` 尺寸 class）：
    - 节点 ≤8 且 subgraph ≤2 → `.mermaid-wrap-sm`（560px 居中紧凑）
    - 节点 9-15 → 默认（不加 class，继承 page-container 820px）
    - 节点 16-20 → `.mermaid-wrap-lg`（1200px 宽容器 + 横向滚动）
    - 节点 >20 → 强制触发 §9 拆图，不生成单张 XL 图
    - **timeline 特殊规则**：事件 >8 且不拆图 → `.mermaid-wrap-lg`
    - 此规则与 §9 分拆触发条件形成二段防护：§4 第12步选尺寸 → 超阈值触发 §9 拆图

### 输出
编排方案（节点列表、连线列表、高亮标记、分组方案）

---

## §5 Phase 5：图表代码生成

> **轨1（timeline/flow/matrix/data_table）禁止生成 `<div class="mermaid">`。** 轨1 图表必须读取对应 Richee 组件模板（C09/C13/C12/C01），填充后以 HTML 组件片段直接嵌入 CHART_BLOCKS。轨2兜底+轨3 才走 Mermaid 路径。违反 → CHK-18 BLOCK。

`[SCRIPT: mermaid_generator]`

### 输入
Phase 4 编排方案 + 风格配色

### 生成规则

1. **语法正确**：确保 Mermaid 代码可正确渲染，无语法错误
2. **命名规范**：节点ID使用英文小写+数字（如 `company_a`），标签使用中文
3. **标签精简**：节点标签 ≤ 20 字，超过时使用简短概括
4. **样式应用**：按风格方案应用 classDef
5. **代码整洁**：适当缩进，保持代码可读性
6. **兼容性自检**：逐项检查以下兼容性规则（参见 `rules/mermaid-style-rules.md` §7）
   - [ ] subgraph ID 是否为纯 ASCII（`sg_xxx[中文名]` 格式）
   - [ ] 是否存在 `&` 多目标运算符（必须拆为独立连线）
   - [ ] 节点标签是否含 Emoji（必须替换为 classDef 颜色+文本标记）
   - [ ] 是否使用 `<br/>` HTML 标签（**包括节点标签和连线标签**，必须缩短标签或拆分为旁注节点）
   - [ ] 是否使用 `<-->` 双向箭头（必须拆为两条有向边）
   - [ ] 跨 subgraph 连线是否每条独占一行
   - [ ] 连线标签是否 ≤ 10 字（relation 类型仅写关系类型，详情拆入旁注节点）
   - [ ] relation 类型是否使用 `flowchart` 而非 `graph` 声明
   - [ ] 连线是否指向具体节点 ID（禁止指向 subgraph ID，如 `F1 --> sg_dispute` ❌，必须改为 `F1 --> D1`）
   - [ ] classDef 名称是否与任何 subgraph ID 同名（必须加后缀区分，如 `dispute_node` 替代 `sg_dispute`）

### 各类型特殊规则

| 类型 | 关键规则 | v2.5.0 渲染路径 |
|------|----------|----------------|
| timeline | **三条铁律**：①事件描述 ≤18字（动词+对象）；②相邻事件间隔>30天必须插入断点占位行；③证据锚点外置为证据索引表（不在行内堆叠）。使用 section 分阶段；时间格式统一。事件数>10或含争议节点时，**C09组件用红色圆点+红色卡片标记争议节点**（v2.3.0起原生支持，不再改用flowchart伪时间轴） | **轨1→C09组件**（HTML输出）；Mermaid代码仅用于会话窗口预览 |
| relation | 使用 `flowchart` 声明；subgraph 按阵营分组（禁止同名）；实线=强关系，虚线=弱关系；连线标签仅写关系类型（≤10字）；合同详情拆入旁注节点（单主体≤3个，超限则外置关系明细表）；数值格式：≥1万用"X万元"，<1万用"X,XXX元" | **轨2→节点≤5→C17组件**；**节点>5→Mermaid** |
| evidence | 事实在上证据在下；强度用颜色区分 | **轨2→线性→C15组件**；**结构化→C16组件**；**分支>3→Mermaid** |
| flow | 菱形=判断节点，圆角矩形=普通步骤 | **轨1→C13组件**（HTML输出）；Mermaid代码仅用于会话窗口预览 |
| dispute | 争议用红色，支撑用绿色，抗辩用黄色；≥3个争议焦点时使用subgraph分组（参见 `rules/mermaid-style-rules.md` §5.5.1），连线指向具体节点（禁止指向subgraph ID），classDef加`_node`后缀避免与subgraph同名 | **轨3→保留Mermaid** |
| matrix | Markdown 表格；5列标准结构；风险等级红黄绿标注 | **轨1→C12组件**（HTML输出） |
| data_table | Markdown 表格 + 文本柱状条；含计算校验行 | **轨1→C01组件**（HTML输出） |

### 输出
可直接渲染的 Mermaid 代码或 Markdown 表格

### 5.1 HTML 生成分支（output_format=html 时执行）[v2.5.0 内联样式铁律]

> **v2.5.0**：模板约束从 HARD_BLOCK 集中 CSS 架构迁移至**纯内联样式铁律**（遵循 `references/html-format-spec.md` §1.1 + §1.2 范式唯一性条款）。所有 HTML 元素排版使用 `style="..."`，`<style>` 块仅保留全局规则。LLM 直接输出模板原文 + 填充 SLOT + 替换 themeVariables。
>
> **核心原则**：`<style>` 块全局规则不可修改，元素排版必须使用内联样式。违反 = 阻断输出。

#### 执行指令（逐条执行，不可跳过）

**第1步：输出模板骨架（纯内联样式铁律）**
- 直接使用 `assets/html-template.html` 的完整内容作为输出基础（内联样式，模板自包含）
- 识别所有 `<!-- CONTENT_SLOT:xxx -->` 占位符（共9个：TOOLBAR_INFO / PAGE_TITLE / PAGE_SUBTITLE / PAGE_META / GENERATED_AT / CASE_OVERVIEW / CHART_BLOCKS / GAP_ANALYSIS / SUPPLEMENT_INFO）
- 识别 `/* LLM MUST_REPLACE */` 标记的 themeVariables 配置块
- **禁止重新引入 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记**（v2.5.0 已移除该架构；模板中不存在 `<!-- ENFORCE_CHECK:xxx -->` 标记，不得自行添加）
- **`<style>` 块内全局规则（@page/@media/页码计数器/Mermaid初始化）不可修改**

**第1.5步：模板一致性校验（v2.5.0 内联样式铁律）**
- **填充完成后，对比原始模板的以下关键结构是否完整保留：**
  - [ ] `<style>` 标签内容（全局规则）未被增删改（与模板原文完全一致）
  - [ ] `data-template-version="2.5.0"` 属性存在
  - [ ] `<noscript>` 标签存在
  - [ ] 9 个 `<!-- CONTENT_SLOT:xxx -->` 全部已替换（无遗留 SLOT 文本）
  - [ ] 所有元素排版使用内联 `style="..."`（无元素级 CSS class，允许的功能 class：`.screen-only`/`.print-only`/`.page-number`/`.mermaid`/`.mermaid-wrap-sm`/`.mermaid-wrap-lg`/`.mermaid-error`）
- **任一标记缺失 → 阻断输出，重新从第1步开始**

**第2步：填充元信息 SLOT**
- `TOOLBAR_INFO`：填入 `图表类型：{type} | 受众：{audience} | 风格：{style}`
- `PAGE_TITLE`：填入图表标题（≤18字）
- `PAGE_SUBTITLE`：填入摘要（一句话概括图表核心内容）
- `PAGE_META`：填入 `图表类型：{type} | 选择理由：{reason}`
- `GENERATED_AT` **[v2.0.0 NEW]**：填入 ISO 8601 时间戳（如 `2026-05-28T14:30:00+08:00`）
- `SLOT 0（doc-header）`：如 content 含案号，填入结构化案件信息（`案号：{案号} | 审理法院：{法院} | 当事人：{当事人} | 案由：{案由}`）；否则保留空 div

**第3步：填充 CASE_OVERVIEW（条件渲染）**
- 如果 Phase 2 提取了案件基本信息（案号/当事人/审理法院/案由）→ 使用内联样式 `<table style="width:100%; border-collapse:collapse; font-size:13px; line-height:1.4;">` 输出（参见 §7.2.2 表格规范）
- 否则删除整个 `<!-- CONTENT_SLOT:CASE_OVERVIEW -->` 行

**第4步：填充 CHART_BLOCKS（三轨渲染路径，v2.3.0 扩展）classDef强制规范**

按图表类型选择对应的渲染路径：

**轨1——Richee HTML 组件路径（timeline / flow / matrix / data_table）**：
- **timeline → C09 时间轴**：读取 `templates/components/c09-timeline.md` → 填充阶段标题+描述文本 → 输出HTML片段到 CHART_BLOCKS（不入 `<div class="mermaid">`）
- **flow → C13 流程图**：读取 `templates/components/c13-flow-chart.md` → 填充节点标题+描述 → 输出HTML片段
- **matrix → C12 风险矩阵**：读取 `templates/components/c12-risk-matrix.md` → 填充行列标签+格子内容 → 输出HTML片段
- **data_table → C01 基础表格**：读取 `templates/components/c01-basic-table.md` → 填充表头+数据行+状态标签 → 输出HTML片段
- 使用 §7.2.2 Richee 组件区块结构（内联样式 div > 内联样式 p标题 > 内联样式 p说明 > 组件HTML片段）
- **不入** `.mermaid-wrap` / `<div class="mermaid">`

**轨2——组件优先+Mermaid兜底（relation / evidence）**：
- **relation (≤5节点) → C17 主体关系图**：读取 `templates/components/c17-subject-relation.md` → 填充圆形节点+审查面板 → 输出HTML片段
- **relation (>5节点) → Mermaid `flowchart LR`**：保留现有 Mermaid 生成逻辑，使用 §7.2.1 标准 Mermaid 区块结构
- **evidence (线性链) → C15 证据链图**：读取 `templates/components/c15-evidence-chain.md` → 填充 E-01/E-02/E-03/结论卡片 → 输出HTML片段
- **evidence (结构化对比) → C16 事实-证据映射**：读取 `templates/components/c16-fact-evidence-map.md` → 填充"待证事实/对应证据/强度"表 → 输出HTML片段
- **evidence (分支>3) → Mermaid `flowchart TB`**：保留现有 Mermaid 生成逻辑

**轨3——保留Mermaid（dispute）**：
- 使用 §7.2.1 标准 Mermaid 区块结构（`.mermaid-wrap` > `<div class="mermaid">`...`</div>` 等）
- **classDef 必须使用 `mermaid-style-rules.md` §4.4 强制配色规范表中对应图表类型的 classDef 列表，禁止自创**

**通用 Mermaid 图表路径（轨2兜底+轨3）注意事项**：
- `<div class="mermaid">` 内的 Mermaid 代码 **保持原样，不做 HTML 转义**
- Mermaid 代码**必须**紧跟在 `<div class="mermaid">` 所在行后另起一行书写，不可有空行或额外缩进包裹
- `<div class="mermaid-error">` 为渲染失败时的用户可见错误提示区，初始为 `display:none`（不可删除此div）
- 源码折叠区 `<pre><code>` 内的代码 **必须 HTML 转义**（`<` → `&lt;`, `>` → `&gt;`, `&` → `&amp;`）
- 多图表页时添加 `.chart-legend` 图例说明（条件）
- **证据索引表**：timeline 类型且事件 ≥5 个时，在 C09 组件下方强制输出证据索引表（`<table class="data-table">`）
- **关系明细表**：relation 类型且连线 ≥5 条时，在 C17/Mermaid 图表下方强制输出关系明细表（`<table class="data-table">`）

**第5步：填充 GAP_ANALYSIS（条件渲染）+ 内容黑名单过滤**
- timeline / evidence / matrix / data_table 类型 → 使用 §7.3 标准结构填充断点与矛盾分析
- relation / flow / dispute 类型 → 删除整个 `<!-- CONTENT_SLOT:GAP_ANALYSIS -->` 行
- **内容黑名单（BL-1~BL-8）**：全文搜索 SKILL.md §4.5.1 中的关键词列，命中任一词 → 删除包含该关键词的整个段落或列表项

**第6步：填充优化建议与可补充信息**
- 优化建议 → 放入 `suggestion-list` 结构
- 可补充信息 → 放入 `supplement-list` 结构（信息不足时填充，充足时删除 SLOT）
- 可补充信息仅描述"缺失什么"和"为什么重要"，**不写行动指令**

**第7步：替换 themeVariables 配置（themeVariables 与 classDef 解耦）**
- 根据 `style` 参数，将模板中 `mermaid.initialize()` 内 `/* LLM MUST_REPLACE */` 注释后的 `themeVariables` 对象替换为 `references/output-spec.md` §7.5 对应风格的配置
- 仅替换 themeVariables 对象内的 7 个键值（primaryColor / primaryTextColor / primaryBorderColor / lineColor / secondaryColor / tertiaryColor / fontSize），不可修改其他 JS 代码
- 不可修改 `startOnLoad: true` 为其他值
- **v2.2.0 NEW** 不可修改 `useMaxWidth: false` 和 `flowchart: { useMaxWidth: false }` 为其他值（这两个参数确保 SVG 不压缩到容器宽度）
- **classDef 优先级高于 themeVariables**：Mermaid 代码中的语义配色不受 themeVariables 覆盖

**第8步：模板合规性自检（v2.0.0 18项必检）**
- 在输出前逐项检查 Phase 7 自检清单（CHK-1 ~ CHK-18，详见 §7.1）
- 任一项不通过 → 修复后重新自检，全部通过后才能输出
- **阻断级项（🔴 BLOCK）**：不通过则阻断输出。**警告级项（🟡 WARN）**：记录但可继续

---

## §6 Phase 6：断点矛盾分析

`[SCRIPT: gap_analyzer]`

**适用条件**：timeline、evidence、matrix、data_table 类型执行此阶段。relation、flow、dispute 类型跳过此阶段。

**风险等级**：L1（本技能不输出法律判断，断点分析仅识别信息缺口，不做法律评价）

### 输入
Phase 2 结构化信息 + Phase 5 生成的图表

### 分析维度

#### 6.1 timeline / evidence 类型

| 断点类型 | 检测规则 | 输出格式 |
|----------|----------|----------|
| 时间断点 | 两个相邻事件间跨度异常（>6个月无任何事件） | "⚠️ 时间断点：{事件A}至{事件B}期间（{跨度}）缺少记录" |
| 证据断点 | 有事实主张但未关联任何证据 | "⚠️ 证据断点：「{事实主张}」无证据支撑" |
| 事实断点 | 事实链条中存在明显缺失环节 | "⚠️ 事实断点：{环节描述}缺少中间过程记录" |

| 矛盾类型 | 检测规则 | 输出格式 |
|----------|----------|----------|
| 时间矛盾 | 不同材料中同一事件的时间标注不一致 | "🔴 时间矛盾：{事件}在不同材料中标注为{时间1}和{时间2}" |
| 内容矛盾 | 不同材料中对同一事实的描述不一致 | "🔴 内容矛盾：关于{事实}，{材料A}记载{描述A}，{材料B}记载{描述B}" |
| 证据矛盾 | 不同证据之间指向不同结论 | "🔴 证据矛盾：{证据A}指向{结论A}，{证据B}指向{结论B}" |

#### 6.2 matrix 类型

| 断点类型 | 检测规则 | 输出格式 |
|----------|----------|----------|
| 策略断点 | 某主张缺少回应策略或支撑证据 | "⚠️ 策略断点：{主张}缺少回应策略" |
| 风险盲区 | 未识别对方可能的抗辩角度 | "⚠️ 风险盲区：未考虑对方可能提出的{抗辩角度}" |
| 证据缺口 | 矩阵中标注为"待补充"的单元格 | "⚠️ 证据缺口：{主张}的支撑证据待补充" |

#### 6.3 data_table 类型

| 断点类型 | 检测规则 | 输出格式 |
|----------|----------|----------|
| 数据断点 | 某项金额缺少计算依据或证据支撑 | "⚠️ 数据断点：{项目}缺少计算依据" |
| 计算矛盾 | 各项之和与总计不一致 | "🔴 计算矛盾：各项之和{合计}与总计{总计}不一致" |
| 比例异常 | 某项占比异常偏高/偏低需核实 | "⚠️ 比例异常：{项目}占比{占比}%偏高，建议核实" |

### 6.4 输出内容黑名单（v2.0.0）

> **以下内容类型即使检测到也不得输出任何内容。违反任一条视为 L1 技能越界。**

| # | 禁止输出内容 | 说明 | 违规示例 |
|---|------------|------|---------|
| BL-1 | **偿还能力评估** | 对当事人财产状况、偿还能力的任何判断 | "被告名下仅一套房产，执行难度较大" |
| BL-2 | **执行周期预估** | 对强制执行/拍卖等程序耗时的预估 | "强制执行周期约6-12个月" |
| BL-3 | **利率合法性判断** | 对合同约定利率是否合法的结论性判断 | "12%低于LPR四倍，法院认定合法有效" |
| BL-4 | **调解方案建议** | 含"可考虑接受""建议接受"等接受/拒绝调解的倾向性建议 | "如被告提出合理调解方案，可考虑接受" |
| BL-5 | **上诉期风险评估** | 对上诉期间的程序风险判断 | "需注意上诉期内被告可能转移财产" |
| BL-6 | **含行动指令的建议** | 含"应尽快""建议当事人""必须立即"等指令性措辞 | "建议尽快向法院申请调查令" |
| BL-7 | **裁判结论复述** | 未经判决原文引用的裁判结论 | "法院以借条书面约定为准认定借款关系成立" |
| BL-8 | **法律适用判断** | 对法律条文适用的结论性判断 | "本案适用民法典第585条违约金调减规则" |

> 可输出内容仅限于：信息缺口识别（缺少哪些事实/证据/数据）、格式矛盾标记（不同材料记录不一致）、缺失项对图表完整性的影响（如"导致时间轴出现断点"）。

### 输出
断点列表 + 矛盾列表（可能为空，但不得为空时编造内容）

---

## §7 Phase 7：输出组装与合规自检 [v2.0.0 扩展自检 9→18项]

### 输入
Phase 3-6 的全部产出

### 处理步骤

1. **标准结构组装**：按输出格式组装
   - `output_format=html`（默认）：**双轨输出 + 模板填充模式**
     - 轨道1（会话窗口）：输出完整的标准输出结构（图表类型/选择理由/标题/摘要 + Mermaid 代码块或 Markdown 表格 + 断点分析 + 优化建议 + 可补充信息）
     - 轨道2（HTML 文件）：执行 Phase 5.1 的 8 步填充指令，产出填充后的完整 HTML 文件
   - `output_format=mermaid/markdown/json`：**单轨输出**，与旧版行为一致

2. **Mermaid 图表强制规约执行**（v2.0.0 扩展 / v2.2.0 CHK-7 条件化）：
   - **伪时间轴方向**：flowchart 伪时间轴（timeline 替代方案）**默认 `LR`**（时间直觉方向）。满足以下条件之一 → 允许降级为 `TB`：(1) 事件节点 >8；(2) subgraph ≥4；(3) 用户要求不拆图且节点 >8。拆分后单图 ≤8 节点 → 恢复 `LR`
   - **relation 图角色校验**：subgraph 分组中法院/仲裁机构不可混入商业第三方 group；角色标注（如"非当事人"）与 subgraph 分组不可自相矛盾
   - **证据索引表强制输出**：timeline 类型且事件 ≥5 个时，图表区块底部必须包含证据索引表
   - **关系明细表强制输出**：relation 类型且连线 ≥5 条时，图表区块底部必须包含关系明细表
   - **节点标签禁止项**：禁止含诉讼请求金额、法律判断表述（如"违约""合法"等需从客观事实节点标签中移除，仅在争议强化节点中使用）
   - **Mermaid 代码放置**：`<div class="mermaid">` 内的 Mermaid 代码必须紧跟在 div 后另起一行书写，不可有空行或额外缩进包裹阻断解析
   - **错误提示区保留**：每个 `.mermaid-wrap` 内的 `div.mermaid-error` 不可删除，确保 Mermaid 语法错误时用户能看到具体提示

3. **优化建议生成**：
   - 设计层面：配色、布局、层次调整建议
   - 内容层面：可补充的信息、可拆分的维度
   - 表达层面：措辞优化、标签精简

4. **可补充信息生成**：仅描述"缺失什么信息"和"为什么重要"，**不写行动指令**（如"建议尽快补充""应核实"等）

### 7.1 HTML 模板合规性自检清单（v2.0.0 扩展 / v2.2.0 扩展至17项必检 / v2.3.0 扩展至18项必检 / v2.5.0 模板版本对齐+内联样式铁律）

> **在输出 HTML 文件之前，必须逐项通过以下自检。任一项不通过则阻断输出，修复后重新检查。**
>
> **扩展说明**：CHK-1~CHK-9 保留原编号，CHK-10~CHK-16（v2.0.0），CHK-17（v2.2.0），CHK-18（v2.3.0），共18项。约束类别标注 S/C/M 对齐 `rules/template-enforcement-rules.md`。

| # | 类别 | 检查项 | 检查内容 | 不通过表现 |
|---|------|--------|---------|-----------|
| CHK-1 | S | **模板骨架完整性** | 是否使用了 `assets/html-template.html` 的固定模板结构（容器div `data-template-version="2.5.0"` + SLOT 0 文档页眉 + SLOT 1 工具栏 + SLOT 2 页面标题区 + SLOT 3-6 内容区 + SLOT 7 免责声明 + SLOT 8 页脚 + Mermaid.js + `<noscript>`） | 出现了模板外的新 div 结构、缺少 `data-template-version`、缺少 `<noscript>`、缺少免责声明或页脚 |
| CHK-2 | S | **全局CSS不修改** | `<style>` 标签内的全局规则（@page/@media/页码计数器/Mermaid初始化）是否与模板完全一致（不可增删改） | `<style>` 标签内容被修改 |
| CHK-3 | S | **内联样式铁律** | 所有元素排版必须使用内联 `style="..."`，不依赖元素级 CSS class。允许的功能 class：`.screen-only`/`.print-only`/`.page-number`/`.mermaid`。Richee 组件使用内联 `style=""` 是组件固有结构 | 页面中出现了元素级 CSS class 排版（非功能 class） |
| CHK-4 | S | **页面宽度** | 容器 div 的内联 `max-width` 是否为 820px（不可更大） | `max-width:1400px` 或类似大值 |
| CHK-5 | S | **表格表头颜色** | HTML `<table>` 的表头是否使用内联 `style="background:#141413; color:#ffffff;"` （深色 #141413） | 表头背景色为 `#edf2f7`（灰色）或其他非深色 |
| CHK-6 | S | **模板结构标记完整性** | ①`data-template-version="2.5.0"` 属性存在；②`<!-- CONTENT_SLOT:xxx -->` 占位符全部被替换（无遗留 SLOT 文本，对齐 CHK-16）；③未重新引入 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记。注：v2.5.0 模板已无 `<!-- ENFORCE_CHECK:xxx -->` 标记，不要求存在 | 缺少版本属性、遗留 SLOT 文本或出现 HARD_BLOCK 标记 |
| CHK-7 | M | **Mermaid 方向** `[v2.2.0 条件化 / v2.3.0 仅轨2/轨3生效]` | **仅适用于 Mermaid 路径的图表（dispute + relation>5 + evidence分支>3）**。伪时间轴方向是否为 `LR`（默认）；满足条件（事件>8 / subgraph≥4）→ 允许 `TB` | 无条件使用 `flowchart TB` 或 `flowchart TD`（未满足降级条件时） |
| CHK-8 | M | **必备表格** | timeline ≥5 事件是否有证据索引表；relation ≥5 连线是否有关系明细表 | 缺少对应的辅助表格 |
| CHK-9 | M | **Mermaid 错误提示区** `[v2.3.0 仅轨2/轨3生效]` | **仅适用于 Mermaid 路径的图表**。每个 `.mermaid-wrap` 内的 `<div class="mermaid">` 后是否紧跟 `<div class="mermaid-error">` | 缺少 `.mermaid-error` div（渲染失败时用户无法看到错误提示） |
| **CHK-10** | **C** | **内容黑名单全文扫描** `[v2.0.0 NEW]` | 全文搜索 SKILL.md §4.5.1 中 BL-1~BL-8 的可扫描关键词列，是否命中 | 出现"偿还能力""执行周期""法院认定""可考虑接受""上诉期内""立即申请""本案适用"等表述 |
| **CHK-11** | **M** | **Mermaid配色合规** `[v2.0.0 NEW / v2.3.0 仅Mermaid图表生效]` | **仅适用于 Mermaid 路径的图表**。classDef 列表是否符合 `mermaid-style-rules.md` §4.4 强制配色规范表中对应图表类型的强制classDef列表，是否含禁止使用的classDef名称 | classDef 与图表类型不匹配、使用了禁止的classDef名称、自创了不在规范表中的配色 |
| **CHK-12** | **M** | **subgraph语义化+节点标签合规** `[v2.0.0 NEW / v2.3.0 仅Mermaid图表生效]` | **仅适用于 Mermaid 路径的图表**。subgraph ID是否无语义（sg1/sg2/sg3/sg4）+ 节点标签是否含`\n`换行/`<br/>`/诉讼金额 | 使用sg1-sg4无语义ID、节点含`\n`/`<br/>`/金额数字 |
| **CHK-13** | **S** | **版本水印存在性** `[v2.0.0 NEW]` | `data-template-version="2.5.0"` + `data-generated-at` 时间戳 是否已注入 | 缺少版本水印或生成时间戳 |
| **CHK-14** | **S** | **免责声明分级** `[v2.0.0 NEW]` | 免责声明 div 是否存在（内联样式 `background:#f7f7f2; border:1px solid #e3e3dc;`）+ 是否标注了正确的分级（L1 辅助参考级 / L2 风险提示级） | 缺少免责声明或未分级 |
| **CHK-15** | **S** | **字体栈完整性** `[v2.0.0 NEW]` | font-family 是否与模板一致：正文 `'Geist','PingFang SC','Microsoft YaHei',sans-serif`；标题 `'Noto Serif SC','Songti SC','宋体',serif`（壳层字体方案，SSOT: ../../civil-litigation/references/html-output-style-spec.md §三；v2.5.0 起不使用 `Inter`） | 字体栈与模板不一致（如替换为 `Inter`/`-apple-system` 或自创字体栈） |
| **CHK-16** | **S** | **9个SLOT全部填充** `[v2.0.0 NEW]` | 确认无遗留 `<!-- CONTENT_SLOT:xxx -->` 未被替换的文本（必填 SLOT 全部有内容） | HTML 中出现未替换的 `<!-- CONTENT_SLOT:xxx -->` 文本 |
| **CHK-17** | **M** | **图表尺寸档位** `[v2.2.0 NEW / v2.3.0 仅Mermaid图表生效]` | **仅适用于 Mermaid 路径的图表**。`.mermaid-wrap` 是否叠加了正确的尺寸 class（sm/默认/lg）。检查：节点≤8→必须有 `.mermaid-wrap-sm`；节点16-20→必须有 `.mermaid-wrap-lg`；节点>20→已触发 §9 拆图不应有单张图 | 简单图误用 lg（过度拉伸）、复杂图未用 lg（压缩到 820px 内不可读） |
| **CHK-18** | **M** | **Richee组件强制路由** `[v2.3.0 NEW]` | 轨1/轨2组件路径的图表（timeline/flow/matrix/data_table/relation≤5/evidence线性或结构化）是否在 CHART_BLOCKS 中使用了 Richee 组件 HTML 片段而非 `<div class="mermaid">`。检查组件特征标记（C09→`linear-gradient(180deg,#0b7f59,#e7f2ed)`；C13→`grid-template-columns:repeat`（实际为 `repeat(4,1fr)`，校验取前缀）；C12→`display:grid` + `证明难度` 表头；C01→`border-radius:12px` + `background:#141413` 表头；C17→`border-radius:50%`；C15→`E-01`/`结论` 编号；C16→`待证事实`/`对应证据`/`强度` 表头） | 命中轨1/轨2组件路径却输出 `<div class="mermaid">` → BLOCK |

**自检执行方式（v2.0.0 结构化搜索指令 / v2.3.0 扩展）**：
1. **全文搜索**：在输出的完整 HTML 文本中搜索以下关键词组：
   - 黑名单关键词（CHK-10）：`偿还能力`/`执行周期`/`法院认定`/`可考虑接受`/`上诉期内`/`立即申请`/`应尽快`/`建议当事人`/`本案适用`
   - Mermaid 代码方向（CHK-7 v2.3.0 仅Mermaid图表生效）：仅在 `<div class="mermaid">` 块中搜索 `flowchart TB` / `flowchart TD`。如果命中 → 检查是否满足降级条件（事件>8 / subgraph≥4），不满足则 BLOCK
   - Mermaid 违例（CHK-12 v2.3.0 仅Mermaid图表生效）：仅在 `<div class="mermaid">` 块中搜索 `\n` / `<br/>` / `sg1`/`sg2`/`sg3`/`sg4`
2. **结构校验**：确认以下关键结构存在：
   - `<!-- CONTENT_SLOT:xxx -->` 占位符全部被替换（无遗留 SLOT 文本）（CHK-6）
   - `data-template-version="2.5.0"` 容器 div + 内联样式免责声明 div（CHK-1）
   - `data-template-version="2.5.0"`（CHK-13）
   - `<noscript>` 标签（CHK-1）
3. **classDef校验**（CHK-11 v2.3.0 仅Mermaid图表生效）：对照 `mermaid-style-rules.md` §4.4 强制配色规范表，仅检查 Mermaid 路径图表（dispute + relation>5 + evidence分支>3）的classDef列表
4. **SLOT填充确认**（CHK-16）：全文搜索 `<!-- CONTENT_SLOT:` 前缀文本，确认无未替换的SLOT
5. **免责声明确认**（CHK-14）：搜索免责声明 div（内联样式 `background:#f7f7f2`）+ `L1 辅助参考级` 或 `L2 风险提示级` 文本
6. **尺寸档位校验**（CHK-17 v2.3.0 仅Mermaid图表生效）：仅检查 Mermaid 路径图的 `.mermaid-wrap` 尺寸 class
7. **Richee组件路由校验**（CHK-18 v2.3.0 NEW）：轨1/轨2组件路径图表，在 CHART_BLOCKS 中搜索组件特征标记（C09→`linear-gradient(180deg,#0b7f59,#e7f2ed)`；C13→`grid-template-columns:repeat`；C12→`证明难度`；C01→`border-radius:12px`；C17→`border-radius:50%`；C15→`E-01`/`E-02`/`结论`；C16→`待证事实`/`对应证据`/`强度`）。若命中轨1/轨2路径却搜到 `<div class="mermaid">` → BLOCK

### 输出
- 通过所有 18 项自检的完整 HTML 文件（轨道2）
- 会话窗口完整输出（轨道1）

---

## §8 断点矛盾分析规则

### 8.1 严重程度分级

| 等级 | 标记 | 说明 |
|------|------|------|
| 高 | 🔴 | 直接影响案件走向的矛盾 |
| 中 | ⚠️ | 可能影响事实认定的断点 |
| 低 | ℹ️ | 建议关注但不影响核心判断 |

### 8.2 处理原则

- 高严重程度矛盾：必须在图表中标注并在分析中详细说明
- 中严重程度断点：在分析中列出，建议用户关注
- 低严重程度：在建议补充信息中提及

### 8.3 时间断点判断阈值

- 相邻事件跨度 > 12 个月：高严重程度
- 相邻事件跨度 6-12 个月：中严重程度
- 相邻事件跨度 3-6 个月：低严重程度（如有法定期限则参考期限）

---

## §9 图表分拆规则

### 9.1 分拆触发条件（v2.2.0 阈值收紧）

| 图表类型 | 触发阈值 | 建议拆分方式 |
|----------|----------|-------------|
| timeline | 事件 > 12（或 subgraph ≥5） | 按阶段/角色/主题拆分 |
| relation | 节点 > 10（或同时包含≥3类信息） | 按群体/关系类型拆分 |
| evidence | 事实+证据 > 15 | 按争议焦点拆分 |
| flow | 步骤 > 15 | 按功能模块拆分 |
| dispute | 争议 > 10 | 按争议大类拆分 |
| matrix | 主张 > 15 | 按争议大类/请求类型拆分 |
| data_table | 行 > 20 | 按类别/阶段拆分 |

**v2.2.0 NEW 通用拆图条件**：任一 Mermaid 图满足以下条件 → 强制拆图（≥2张）：
- 节点 >20
- subgraph ≥5
- 同时包含 3 类以上信息（时间+关系+证据/金额混合）
- 单节点标签普遍 >15 字

### 9.2 分拆建议格式

当触发分拆时，在输出中提供：

```
> 当前信息量较大（{节点数}个节点），建议拆分为以下 {N} 张图表：
> 1. {子图1标题}：包含 {节点列表}
> 2. {子图2标题}：包含 {节点列表}
> 
> 以下为第一张图表的输出：
```
