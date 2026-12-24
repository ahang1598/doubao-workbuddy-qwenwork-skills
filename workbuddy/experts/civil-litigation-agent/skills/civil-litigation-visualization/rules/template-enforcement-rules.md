# 模板执行强制规则（template-enforcement-rules）

## 目录

- [§1 规则体系说明](#1-规则体系说明)
- [§2 S类：格式结构约束（S1-S5）](#2-s类格式结构约束s1-s5)
- [§3 C类：内容边界约束（C1-C8）](#3-c类内容边界约束c1-c8)
- [§4 M类：Mermaid及组件代码约束（M1-M7）](#4-m类mermaid及组件代码约束m1-m7)
  - [§4.1 组件强制规则（M7，v2.3.0 NEW）](#41-组件强制规则m7v230-new)
- [§5 约束执行流程](#5-约束执行流程)

---

## §1 规则体系说明

### 1.1 设计目的

将v1.6.x中分散在多个文档的"文档描述式规范"升级为"可执行约束表"。每项约束包含完整的三元组：

- **trigger_condition**：何时触发此检查
- **check_method**：如何检查（含具体搜索关键词或正则模式）
- **fail_action**：不通过时的处理动作

### 1.2 三大类别

| 类别 | 编号 | 含义 | 检查阶段 |
|------|------|------|---------|
| S类 | S1-S5 | 格式结构约束——HTML模板骨架不可修改 | Phase 7 自检 |
| C类 | C1-C8 | 内容边界约束——输出内容黑名单 | Phase 6 + Phase 7 自检 |
| M类 | M1-M7 | Mermaid及组件代码约束——图表代码合规性 | Phase 5 + Phase 7 自检 |

### 1.3 严重程度

| 标记 | 含义 | 处理 |
|------|------|------|
| 🔴 BLOCK | 阻断级——不通过则阻断输出 | 必须修复后重新检查 |
| 🟡 WARN | 警告级——记录但可继续 | 在输出中标注Warning |
| 🟢 INFO | 信息级——建议改进 | 不阻断 |

---

## §2 S类：格式结构约束（S1-S5）

### S1：模板骨架完整性

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 时，始终触发 |
| **severity** | 🔴 BLOCK |
| **check_method** | 在输出的HTML中搜索以下关键结构是否存在：`data-template-version="2.5.0"` 容器div、`<noscript>` 标签、9 个 `<!-- CONTENT_SLOT:xxx -->` 全部已替换（无遗留 SLOT 文本）、内联样式免责声明 div |
| **fail_action** | 缺少任一关键结构 → 阻断输出，重新执行Phase 5.1填充指令 |
| **CHK对齐** | CHK-1 |

### S2：全局CSS不可修改性

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 时，始终触发 |
| **severity** | 🔴 BLOCK |
| **check_method** | 对比输出HTML的`<style>`标签内容与`assets/html-template.html`的`<style>`块。检查：①全局规则CSS属性是否被增删改（@page/@media/页码计数器/Mermaid初始化）；②CSS变量是否被修改 |
| **fail_action** | CSS被修改 → 阻断输出，必须使用模板原文的`<style>`块 |
| **CHK对齐** | CHK-2 |

### S3：内联样式铁律

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 时，始终触发 |
| **severity** | 🔴 BLOCK |
| **check_method** | 检查所有 HTML 元素排版是否使用内联 `style="..."`，不依赖元素级 CSS class。允许的功能 class：`.screen-only`/`.print-only`/`.page-number`/`.mermaid`。Richee 组件使用内联 `style=""` 是组件固有结构，不计为违规 |
| **fail_action** | 发现元素级 CSS class 排版（非功能 class）→ 阻断输出，改为使用内联 `style="..."` |
| **CHK对齐** | CHK-3 |

### S4：页面宽度约束

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 时，始终触发 |
| **severity** | 🔴 BLOCK |
| **check_method** | 确认容器 div 的内联 `max-width` 为 820px（不可更大） |
| **fail_action** | max-width不为820px → 阻断输出 |
| **CHK对齐** | CHK-4 |

### S5：模板结构标记完整性

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 时，始终触发 |
| **severity** | 🔴 BLOCK |
| **check_method** | 确认输出HTML中保留以下模板结构标记：①`data-template-version="2.5.0"` 与 `data-generated-at` 属性存在；②`<!-- CONTENT_SLOT:xxx -->`全部9个占位符已被替换（无遗留SLOT文本）；③未重新引入 `<!-- HARD_BLOCK:DONT_MODIFY -->` 标记。注：v2.5.0 模板已无 `<!-- ENFORCE_CHECK:xxx -->` 标记，不要求存在 |
| **fail_action** | 模板结构标记缺失或出现 HARD_BLOCK 标记 → 阻断输出，说明模板结构被破坏 |
| **CHK对齐** | CHK-6 / CHK-13 / CHK-16 |

---

## §3 C类：内容边界约束（C1-C8）

> 对齐workflow-detail.md §6.4 BL-1~BL-8，升级为可扫描关键词表。

### C1：偿还能力评估

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`偿还能力`、`财产状况`、`名下仅`、`无稳定收入`、`执行难度`、`可供执行`、`资不抵债`、`偿债能力` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项，重新输出 |
| **CHK对齐** | CHK-10 |

### C2：执行周期预估

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`执行周期`、`强制执行.*月`、`拍卖.*月`、`执行.*月.*年`、`执行程序.*耗时`、`半年.*两年`、`需.*月.*才能` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

### C3：利率合法性判断

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`法院认定.*合法`、`合法有效`、`利率.*合法`、`LPR.*四倍`、`利率.*不违法`、`不违反.*规定`、`司法保护`、`利率上限.*以下` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

### C4：调解方案建议

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`可考虑接受`、`建议接受`、`接受调解`、`调解方案.*建议`、`降低执行风险`、`以降低.*风险`、`调解.*更优` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

### C5：上诉期风险评估

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`上诉期内`、`上诉.*转移`、`上诉.*风险`、`上诉期间.*财产`、`二审.*可能.*不利`、`增加.*月.*时间`、`上诉费` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

### C6：含行动指令的建议

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`应尽快`、`立即申请`、`建议当事人`、`必须立即`、`应当.*申请`、`建议尽快`、`尽快.*法院`、`应当.*补充`、`应.*核实`、`必须.*提交`（注：`建议补充信息`section中用"可补充"替代"应补充"） |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

### C7：裁判结论复述

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`法院以`、`法院认为`、`裁判结论`、`判决认定`、`生效判决.*确定`、`裁定.*认定`（注意：引用判决原文（加引号）的客观描述不在此列，但不得做结论性复述） |
| **fail_action** | 命中任一关键词且为结论性表述 → 删除或改为客观描述 |
| **CHK对齐** | CHK-10 |

### C8：法律适用判断

| 字段 | 内容 |
|------|------|
| **trigger_condition** | Phase 6执行时 + Phase 7自检时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 全文搜索关键词：`本案适用`、`根据.*条.*应当`、`依据.*法.*条.*构成`、`符合.*条.*要件`、`适用.*规则`、`本案.*应.*适用` |
| **fail_action** | 命中任一关键词 → 删除包含该关键词的整个段落或列表项 |
| **CHK对齐** | CHK-10 |

---

## §4 M类：Mermaid及组件代码约束（M1-M7）

### M1：伪时间轴方向默认LR（v2.2.0 条件化 / v2.3.0 DEPRECATED）

> **v2.3.0 DEPRECATED**：timeline 的 HTML 输出已迁移至 C09 HTML 组件，本约束仅适用于会话窗口（轨道1）Mermaid 预览。

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 图表类型为timeline（伪时间轴）且使用flowchart时（仅轨道1 Mermaid预览） |
| **severity** | 🟡 WARN（条件阻断：满足降级条件不阻断；不满足则🔴 BLOCK） |
| **check_method** | 搜索Mermaid代码中`flowchart`声明的方向。默认应为`flowchart LR`。若为`flowchart TB`或`flowchart TD`，检查是否满足降级条件：①事件节点>8；②subgraph≥4；③用户要求不拆图且节点>8。满足任一条件→通过；不满足→BLOCK |
| **fail_action** | 方向非LR且不满足降级条件 → 阻断输出，修正为`flowchart LR`或补充降级条件说明 |
| **CHK对齐** | CHK-7 |

### M2：classDef配色强制规范

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 任何含classDef的Mermaid代码 |
| **severity** | 🔴 BLOCK |
| **check_method** | 按图表类型检查classDef列表是否符合强制配色规范表（mermaid-style-rules.md §4.4）。禁止使用规范表中"禁止使用的classDef"列出的名称 |
| **fail_action** | classDef与图表类型不匹配 → 替换为规范表规定的classDef |
| **CHK对齐** | CHK-11 |

### M3：节点标签禁止`\n`换行

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 任何Mermaid代码 |
| **severity** | 🔴 BLOCK |
| **check_method** | 搜索Mermaid代码中节点标签是否含`\n`（`[xxx\nyyy]`或`{xxx\nyyy}`） |
| **fail_action** | 发现`\n` → 删除换行，使用短横线连接或拆分节点 |
| **CHK对齐** | CHK-12（部分） |

### M4：subgraph ID语义化

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 使用subgraph的Mermaid代码 |
| **severity** | 🟡 WARN |
| **check_method** | 检查subgraph ID是否为无语义的序号（如`sg1`/`sg2`/`sg3`/`sg4`），应使用语义化ID（如`sg_sign`/`sg_perform`/`sg_dispute`） |
| **fail_action** | 无语义ID → 警告并建议修改，不阻断（部分场景下简短ID可接受） |
| **CHK对齐** | CHK-12（部分） |

### M5：节点标签禁止含诉讼金额

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 任何Mermaid代码（timeline/relation/evidence/flow/dispute） |
| **severity** | 🔴 BLOCK |
| **check_method** | 搜索节点标签中是否含金额数字+单位（如`标的53.9万`、`索赔20万元`、`金额XX元`） |
| **fail_action** | 命中 → 将金额移入data_table或旁注节点，主节点仅保留事件描述 |
| **CHK对齐** | CHK-12（部分） |

### M6：`<br/>`禁止规则

| 字段 | 内容 |
|------|------|
| **trigger_condition** | 任何Mermaid代码 |
| **severity** | 🔴 BLOCK |
| **check_method** | 搜索Mermaid代码中是否出现`<br/>`或`<br>`或`<br />` |
| **fail_action** | 命中 → 缩短标签至单行或拆分节点 |
| **CHK对齐** | CHK-12（部分） |

---

### §4.1 组件强制规则（M7，v2.3.0 NEW）

### M7：Richee组件强制路由（v2.3.0 NEW）

| 字段 | 内容 |
|------|------|
| **trigger_condition** | output_format=html 且图表类型为 timeline / flow / matrix / data_table / relation（≤5节点）/ evidence（线性或结构化）时 |
| **severity** | 🔴 BLOCK |
| **check_method** | 检查 CHART_BLOCKS 中的 HTML 片段：(1) timeline→必须含 `linear-gradient(180deg,#0b7f59,#e7f2ed)` 竖线（C09组件特征）;(2) flow→必须含 `grid-template-columns:repeat` 节点卡片（C13组件特征，实际为 `repeat(4,1fr)`，校验取前缀）;(3) matrix→必须含 `display:grid` + `证明难度` 表头（C12组件特征）;(4) data_table→必须含 `<table style="...border-radius:12px...">` + `background:#141413` 深色表头（C01组件特征）;(5) relation≤5节点→必须含 `border-radius:50%` 圆形节点（C17组件特征）;(6) evidence线性→必须含 `E-01`/`结论` 卡片编号（C15组件特征）;(7) evidence结构化→必须含 `待证事实`/`对应证据`/`强度` 表头（C16组件特征）。若命中轨1/轨2组件路径却输出 `<div class="mermaid">` → BLOCK |
| **fail_action** | HTML 输出中使用了 Mermaid 而非 Richee 组件 → 阻断输出，必须替换为对应组件 HTML 片段 |
| **CHK对齐** | CHK-18（v2.3.0 NEW） |

---

## §5 约束执行流程

### 5.1 执行顺序

```
Phase 5 生成图表代码
  └─ 执行 M1-M7 Mermaid约束（阻止生成不合规代码，M1 DEPRECATED for HTML）

Phase 6 断点矛盾分析
  └─ 执行 C1-C8 内容边界约束（过滤黑名单内容）

Phase 5.1 HTML生成
  └─ 执行 S1-S5 格式结构约束 + M7 组件强制路由（确保模板完整性）

Phase 7 输出组装与自检
  └─ 执行全部 S1-S5 + C1-C8 + M1-M7（最终全量检查）
```

### 5.2 Block/Unblock机制

- **任一🔴 BLOCK项不通过** → 输出被阻断，必须修复该项后从对应Phase重新执行
- **🟡 WARN项不通过** → 输出可继续，但在自检报告中标注WARNING
- **全部通过** → 输出完整HTML文件（轨道2）和会话窗口输出（轨道1）

### 5.3 自检报告格式

```
模板合规自检报告：
✅ S1 模板骨架完整性 — 通过
✅ S2 全局CSS不可修改性 — 通过
✅ S3 内联样式铁律 — 通过
✅ S4 页面宽度约束 — 通过
✅ S5 模板结构标记完整性 — 通过
✅ C1-C8 内容边界约束 — 通过（全文搜索无命中）
✅ M1 伪时间轴方向LR — 通过（v2.3.0 DEPRECATED for HTML）
✅ M2 classDef配色规范 — 通过
✅ M3 节点标签\n禁止 — 通过
✅ M4 subgraph ID语义化 — 通过
✅ M5 节点标签金额禁止 — 通过
✅ M6 <br/>禁止 — 通过
✅ M7 Richee组件强制路由 — 通过（v2.3.0 NEW）
⚠️ 共0项阻断，18项全部通过
```

---

> **版本记录**：v2.0.0 新建，将v1.6.x的16项检查从文档描述升级为S/C/M三类可执行约束表。v2.1.0 同步 S5 检查基准（`data-template-version` 值更新为 "2.1.0"），S2 CSS 不可修改性检查基准随 Richee Design Token 迁移更新。v2.1.1 同步 S5 检查基准（`data-template-version` 值更新为 "2.1.1"），新增 CHK-17 classDef/themeVariables 色值 Richee 对齐检查引用。v2.2.0 同步 S5 检查基准（`data-template-version` 值更新为 "2.2.0"），M1 CHK-7 条件化（LR → 条件 TB 降级），新增 CHK-17 图表尺寸档位校验。v2.3.0 同步 S5 检查基准（`data-template-version` 值更新为 "2.3.0"），M1 DEPRECATED，新增 M7 Richee组件强制路由规则，M类数量 6→7。v2.5.0 同步 S5 检查基准（`data-template-version` 值更新为 "2.5.0"），S1/S4 检查方法从 CSS class 选择器迁移至内联样式结构校验（遵循 ../references/html-format-spec.md §1.1 + §1.2 纯内联样式铁律 + 范式唯一性条款），S3 已对齐内联样式铁律。同一版本内色值体系由 info 蓝改为暖纸墨色壳层，S2/CHK-5/CHK-14/CHK-18 的检查基准色值同步更新（`background:#141413` 表头、`linear-gradient(180deg,#0b7f59,#e7f2ed)` 时间轴竖线、`background:#f7f7f2` 免责声明底）。
