# 图表模板库

## 目录

- [A. 时间轴图模板](#a-时间轴图模板)
- [B. 主体关系图模板](#b-主体关系图模板)
- [C. 证据关联图模板](#c-证据关联图模板)
- [D. 流程图模板](#d-流程图模板)
- [E. 争议链路图模板](#e-争议链路图模板)
- [F. 攻防矩阵图模板（Markdown 表格）](#f-攻防矩阵图模板markdown-表格)
- [G. 数据结构化表模板（Markdown 表格）](#g-数据结构化表模板markdown-表格)
- [H. HTML 输出模板骨架](#h-html-输出模板骨架)

---

## A. 时间轴图模板

> **⚠️ v2.3.0 DEPRECATED for HTML输出**：以下 Mermaid timeline 模板（A.1-A.4）**仅用于会话窗口（轨道1）Mermaid 预览**。HTML 文件输出必须使用 **C09 时间轴 HTML 组件**（`templates/components/c09-timeline.md`），含争议节点用 C09 组件的红色圆点+红色卡片标记，不再改用 flowchart 伪时间轴。详见 `rules/chart-selection-rules.md` §2.8 轨1。

### A.1 标准时间轴（单阶段）

```mermaid
timeline
    title {案件/项目标题}
    section {阶段名称}
        {YYYY-MM-DD} : {事件1描述}
        {YYYY-MM-DD} : {事件2描述}
        {YYYY-MM-DD} : {事件3描述}
```

### A.2 多阶段时间轴

```mermaid
timeline
    title {案件/项目标题}
    section {阶段一名称}
        {YYYY-MM-DD} : {事件A}
        {YYYY-MM-DD} : {事件B}
    section {阶段二名称}
        {YYYY-MM-DD} : {事件C}
        {YYYY-MM-DD} : {事件D}
    section {阶段三名称}
        {YYYY-MM-DD} : {事件E}
        {YYYY-MM-DD} : {事件F}
```

### A.3 含证据锚点的时间轴

> **v1.3 变更**：证据锚点不再内嵌于事件行，改用图表下方**证据索引表**。事件描述 ≤18字。

```mermaid
timeline
    title {案件标题}事实时间轴
    section {签约履行}
        2023-01-15 : 签订买卖合同
        2023-02-20 : 支付首付款
    section {争议发生}
        2023-04-01 : 乙方未按约交付
        2023-06-15 : 协商未果
    section 诉讼阶段
        2023-09-20 : 提起诉讼
```

**证据索引表**：

| 事件 | 证据 | 坐标 | 强度 |
|------|------|------|------|
| 签订买卖合同 | 买卖合同 | 材料A/3/2 | 原件 |
| 支付首付款 | 转账凭证 | 材料A/8/1 | 原件 |
| 乙方未按约交付 | 催告函 | 材料B/12/1 | 待确认 |
| 协商未果 | 微信记录 | 材料C/1-3/1 | 电子 |

### A.4 含断点标注的时间轴

> **断点规则**：相邻事件间隔 >30 天必须插入断点占位行。

```mermaid
timeline
    title {案件标题}事实时间轴
    section 合同签订
        2023-01-15 : 签订合同
        2023-02-20 : 支付首付款
    section 履行过程
        2023-03-01 : 部分交付
        2023-04~06 : 履行记录缺失(断点)
    section 争议阶段
        2023-07-01 : 发现违约
```

### A.5 flowchart 伪时间轴模板

> **⚠️ v2.3.0 DEPRECATED**：HTML 输出不再使用 flowchart 伪时间轴。含争议节点的高亮已由 **C09 时间轴 HTML 组件**原生支持（红色圆点+红色卡片），无需改用 flowchart。以下模板仅保留用于会话窗口（轨道1）Mermaid 预览。
> **日期格式例外**：伪时间轴节点标签中日期使用 `YYYY.MM`（点号分隔），与 §5.1 规定的 `YYYY-MM` 不同。原因：节点标签空间受限，点号分隔视觉更紧凑。

```mermaid
flowchart LR

    subgraph sg_sign[签约阶段]
        e1[2023.01 签订合同]:::normal
        e2[2023.02 支付首付款]:::normal
    end

    subgraph sg_perform[履行阶段]
        e3[2023.03 部分交付]:::normal
        e4[2023.04~06 履行缺失-断点]:::weak
    end

    subgraph sg_dispute[争议阶段]
        e5[2023.07 发现违约]:::dispute
        e6[2023.09 提起诉讼]:::normal
    end

    e1 --> e2 --> e3 --> e4 --> e5 --> e6

    classDef normal fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef warn fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef weak fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5
```

**证据索引表**：

| 事件 | 证据 | 坐标 | 强度 |
|------|------|------|------|
| 签订合同 | 买卖合同 | 材料A/3/2 | 原件 |
| 支付首付款 | 转账凭证 | 材料A/8/1 | 原件 |
| 发现违约 | 催告函 | 材料B/12/1 | 待确认 |

### A.6 证据索引表模板（Markdown 表格）

> **适用场景**：timeline 或 flowchart 伪时间轴中，证据锚点不在事件行内堆叠，改用图表下方此表格。

```markdown
**证据索引表**

| 事件 | 证据 | 坐标 | 强度 |
|------|------|------|------|
| {事件1-≤18字} | {证据名1} | {材料ID}/{页码}/{段落} | 原件/复印件/电子/待确认 |
| {事件2-≤18字} | {证据名2} | {材料ID}/{页码}/{段落} | 原件/复印件/电子/待确认 |
```

---

## B. 主体关系图模板

### B.1 基础主体关系图

```mermaid
flowchart LR

    subgraph sg_client[委托人阵营]
        a[{主体A名称-甲方}]
    end
    subgraph sg_counterparty[对方阵营]
        b[{主体B名称-乙方}]
        c[{主体C名称-乙方关联}]
    end

    a -->|{关系类型}| b
    a -->|{关系类型}| c
    b -.->|{弱关系}| c

    %% 合同详情旁注
    n1[{合同详情-日期-金额}] -.-> a
    n2[{合同详情-日期-金额}] -.-> b

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef contract fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3

    class a client
    class b,c counterparty
    class n1,n2 contract
```

### B.2 股权控制关系图

```mermaid
flowchart LR

    subgraph sg_controller[实际控制人]
        p[{自然人A-控制人}]
    end
    subgraph sg_target[目标公司群]
        c1[{公司甲-控股}]
        c2[{公司乙-参股}]
    end
    subgraph sg_sub[子公司群]
        c3[{公司丙-全资子}]
        c4[{公司丁-实控}]
    end

    p -->|控股80%| c1
    p -->|参股30%| c2
    c1 -->|全资子| c3
    c1 -.->|实际控制| c4

    %% 控股详情旁注
    n1[控股80%-表决权过半] -.-> p
    n2[全资-独任董事] -.-> c3

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef contract fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3
    classDef note fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5

    class p client
    class c1,c2 counterparty
    class c3,c4 thirdparty
    class n1,n2 note
```

### B.3 交易关系图（含资金流向）

```mermaid
flowchart LR

    subgraph sg_buyer[买方阵营]
        buyer[{买方A-甲方}]
    end
    subgraph sg_seller[卖方阵营]
        seller[{卖方B-乙方}]
        agent[{代收方C-乙方关联}]
    end

    buyer -->|买卖合同| seller
    buyer ==>|支付货款| seller
    seller -->|委托代收| agent
    seller -.->|未按时交付| buyer

    %% 合同详情旁注
    n1[合同价款{金额}] -.-> buyer
    n2[实际支付{金额}] -.-> buyer

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef contract fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3

    class buyer client
    class seller counterparty
    class agent thirdparty
    class n1,n2 contract
```

### B.4 多合同关系图（旁注详情模式）

> **适用场景**：同一组主体之间存在多份合同，需展示合同日期、金额、条款等详情。
> **规则**：连线标签仅写关系类型（≤10字），详情拆入旁注节点。

```mermaid
flowchart LR

    subgraph sg_client[委托人阵营]
        a[甲方公司-委托人]
    end

    subgraph sg_broker[居间人阵营]
        b[乙方公司-居间人]
    end

    subgraph sg_talent[被介绍人]
        c[丙方-主播]
    end

    a -->|公会合作| b
    a -->|经纪居间| b
    b -->|推荐艺人| a
    a -->|经纪协议| c
    a -->|支付保底| c
    c -.->|单方解约| a
    c -.->|违约金争议| a

    %% 合同详情旁注
    n1[公会合作-5万已付] -.-> a
    n2[居间合同-8333已付] -.-> a
    n3[经纪协议-24个月-含保底违约金] -.-> a
    n4[保底9728.7元] -.-> a
    n5[7.19单方解约] -.-> c
    n6[争议-8333或5万或20万] -.-> c

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef contract fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px,stroke-dasharray:3 3
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3

    class a client
    class b counterparty
    class c thirdparty
    class n1,n2,n3,n4 contract
    class n5,n6 dispute
```

### B.5 含关系明细表的主体关系图

> **适用场景**：单主体旁注节点 >3 个时，所有旁注信息外置为关系明细表，图中仅保留关系类型连线。
> **规则**：subgraph 标题使用角色阵营名（如"原告方"/"被告方"），禁止与内部节点同名。

```mermaid
flowchart LR

    subgraph sg_client[原告方]
        a[星火聚公司-原告]
    end

    subgraph sg_counterparty[被告方]
        b[星启公司-被告]
        c[周燕-主播]
    end

    subgraph sg_thirdparty[第三方]
        d[律师事务所-代理人]
    end

    a -->|公会合作| b
    a -->|经纪居间| b
    b -->|推荐艺人| a
    a -->|经纪协议| c
    c -.->|单方解约| a
    b -->|委托代理| d

    %% 争议旁注（≤3个仍用旁注模式）
    d1[7.19单方停播-核心争点] -.-> c

    classDef client fill:#141413,color:#ffffff,stroke:#141413,stroke-width:3px
    classDef counterparty fill:#4e4d49,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef thirdparty fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:2px
    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 3

    class a client
    class b,c counterparty
    class d thirdparty
    class d1 dispute
```

**关系明细表**（星火聚公司旁注 >3 个，外置）：

| 关系 | 合同全称 | 金额 | 期限 | 状态 | 证据 |
|------|---------|------|------|------|------|
| 星启→星火聚 | 公会合作协议 | 5万元 | — | 履行中 | 材料A |
| 星启→星火聚 | 居间合同 | 约8,333元 | — | 已付 | 材料B |
| 星启→周燕 | 主播经纪协议 | — | 24个月 | 履行中 | 材料C |
| 星启→律所 | 委托代理合同 | 5,000元 | — | 已付 | 材料D |

---

## C. 证据关联图模板

### C.1 基础证据关联图

```mermaid
flowchart TB
    subgraph sg_fact[待证事实]
        f1[{事实主张1}]
        f2[{事实主张2}]
        f3[{事实主张3}]
    end
    subgraph sg_evidence[证据支撑]
        e1[{证据1-强}]
        e2[{证据2-中}]
        e3[{证据3-弱}]
    end

    e1 -->|直接证明| f1
    e2 -->|间接佐证| f2
    e3 -.->|关联| f2
    e1 -.->|关联| f3

    classDef fact fill:#fffaeb,stroke:#f79009,stroke-width:2px
    classDef evidence-strong fill:#ecfdf3,stroke:#12b76a,stroke-width:2px
    classDef evidence-medium fill:#fffaeb,stroke:#f79009,stroke-width:1px
    classDef evidence-weak fill:#fef3f2,stroke:#d92d20,stroke-width:1px

    class f1,f2,f3 fact
    class e1 evidence-strong
    class e2 evidence-medium
    class e3 evidence-weak
```

### C.2 含证据缺口标注的证据关联图

```mermaid
flowchart TB
    subgraph sg_fact[待证事实]
        f1[{合同成立}]
        f2[{违约事实}]
        f3[{损失金额}]
    end
    subgraph sg_evidence[证据支撑]
        e1[{合同原件-强}]
        e2[{微信记录-中}]
        e3[{待补充-弱}]
    end

    e1 --> f1
    e2 --> f2
    e3 -.->|证据缺失| f3

    classDef fact fill:#fffaeb,stroke:#f79009,stroke-width:2px
    classDef gap fill:#fef3f2,stroke:#d92d20,stroke-width:2px,stroke-dasharray:5 5
```

---

## D. 流程图模板

### D.1 基础流程图（含分支）

```mermaid
flowchart TD
    start([{开始}]) --> step1[{步骤1}]
    step1 --> step2[{步骤2}]
    step2 --> decision1{{判断条件?}}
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

### D.2 含循环的流程图

```mermaid
flowchart TD
    start([{开始}]) --> review[{审核材料}]
    review --> decision1{{材料齐全?}}
    decision1 -->|否| fix[{补充材料}]
    fix --> review
    decision1 -->|是| process[{处理审批}]
    process --> decision2{{审批通过?}}
    decision2 -->|否| modify[{修改方案}]
    modify --> process
    decision2 -->|是| done([{出具结果}])
    done --> end([{结束}])

    classDef startend fill:#141413,color:#ffffff,stroke:#202020,stroke-width:2px
    classDef process fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef decision fill:#fffaeb,color:#b54708,stroke:#f79009,stroke-width:2px
    classDef loop fill:#f7f7f2,color:#565653,stroke:#d0d0c9,stroke-width:1px,stroke-dasharray:5 5

    class start,end,done startend
    class review,process process
    class decision1,decision2 decision
    class fix,modify loop
```

---

## E. 争议链路图模板

### E.1 基础争议链路图

```mermaid
flowchart LR
    d1[{争议焦点1}] --> e1a[{我方证据A}]
    d1 --> e1b[{我方证据B}]
    d1 --> c1[{对方抗辩}]
    d2[{争议焦点2}] --> e2a[{我方证据C}]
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

### E.2 含风险标注的争议链路图

```mermaid
flowchart LR
    d1{违约认定} --> e1[合同条款-强]
    d1 --> e2[未交付证据-中]
    d1 --> c1[不可抗力抗辩]
    d2{损失赔偿} --> e3[损失计算-中]
    d2 --> e4[下游取消-弱]
    d1 --> d2

    classDef dispute fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef high_risk fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:3px
    classDef support fill:#ecfdf3,stroke:#12b76a,stroke-width:1px
    classDef counter fill:#fffaeb,stroke:#f79009,stroke-width:1px
```

### E.3 含 subgraph 分组的争议链路图

> **适用场景**：争议焦点 ≥3 个，或需按事实/合同/争议法律要件分类展示时。
> **核心规则**（参见 `rules/mermaid-style-rules.md` §5.5.1）：
> 1. subgraph ID 必须使用 `sg_` 前缀
> 2. 连线指向具体节点 ID，**禁止指向 subgraph ID**
> 3. classDef 名称不得与 subgraph ID 同名（加 `_node` 后缀区分）

```mermaid
flowchart LR

    subgraph sg_fact[案件事实]
        F1[甲方签订买卖合同]
        F2[甲方支付货款50万]
        F3[乙方未按约交付]
    end

    subgraph sg_contract[合同条款]
        C1[交付期限条款]
        C2[违约金条款]
    end

    subgraph sg_dispute[争议焦点]
        D1[是否构成违约]
        D2[违约金是否过高]
    end

    %% 事实→争议（指向具体节点，非subgraph）
    F1 --> D1
    F3 --> D1
    C1 --> D1
    C2 --> D2
    F2 --> D2
    D1 -.->|关联| D2

    %% 我方证据与对方抗辩
    E1[买卖合同-原件] -->|直接证明| D1
    E2[催告函-原件] -->|直接证明| D1
    A1[不可抗力抗辩] --> D1
    A2[违约金调减请求] --> D2

    classDef fact_node fill:#efefe8,color:#202020,stroke:#d0d0c9,stroke-width:1px
    classDef contract_node fill:#ecfdf3,color:#027a48,stroke:#12b76a,stroke-width:1px
    classDef dispute_node fill:#fef3f2,color:#b42318,stroke:#d92d20,stroke-width:2px
    classDef support_node fill:#ecfdf3,stroke:#12b76a,stroke-width:1px
    classDef counter_node fill:#fffaeb,stroke:#f79009,stroke-width:1px

    class F1,F2,F3 fact_node
    class C1,C2 contract_node
    class D1,D2 dispute_node
    class E1,E2 support_node
    class A1,A2 counter_node
```

> **命名说明**：
> - subgraph ID：`sg_fact` / `sg_contract` / `sg_dispute`（`sg_` 前缀）
> - classDef 名称：`fact_node` / `contract_node` / `dispute_node`（`_node` 后缀，避免与 subgraph ID 同名）
> - 节点 ID：`F1`/`C1`/`D1`（大写字母+数字，便于区分分组来源）

---

## F. 攻防矩阵图模板（Markdown 表格）

### F.1 标准攻防矩阵（5列完整版）

```markdown
### 攻防矩阵：{案件类型}

| 我方主张 | 对方可能抗辩 | 我方回应策略 | 支撑证据 | 风险等级 |
|---------|------------|------------|---------|---------|
| {主张1} | {抗辩1} | {回应策略1} | {证据1} | 🟢 低 |
| {主张2} | {抗辩2} | {回应策略2} | {证据2} | 🟡 中 |
| {主张3} | {抗辩3} | {回应策略3} | {证据3} | 🔴 高 |

**风险等级说明**：🟢 低 = 证据充分/法律明确；🟡 中 = 存在一定争议空间；🔴 高 = 证据薄弱/法律适用不明
```

### F.2 法官版攻防矩阵（4列精简版）

```markdown
### 攻防矩阵：{案件类型}（庭审版）

| 我方主张 | 我方回应策略 | 支撑证据 | 风险等级 |
|---------|------------|---------|---------|
| {主张1} | {回应策略1} | {证据1} | 🟢 |
| {主张2} | {回应策略2} | {证据2} | 🟡 |
| {主张3} | {回应策略3} | {证据3} | 🔴 |
```

### F.3 团队版攻防矩阵（6列扩展版）

```markdown
### 攻防矩阵：{案件类型}（团队工作版）

| 序号 | 我方主张 | 对方可能抗辩 | 我方回应策略 | 支撑证据 | 风险等级 | 备注 |
|------|---------|------------|------------|---------|---------|------|
| 1 | {主张1} | {抗辩1} | {回应策略1} | {证据1} | 🟢 | {备注1} |
| 2 | {主张2} | {抗辩2} | {回应策略2} | {证据2} | 🟡 | {备注2} |
| 3 | {主张3} | {抗辩3} | {回应策略3} | {证据3} | 🔴 | 需补强证据 |
```

---

## G. 数据结构化表模板（Markdown 表格）

### G.1 金额拆解表

```markdown
### {项目名称}金额构成表

| 项目 | 金额（元） | 占比 | 计算依据 | 证据 | 可视化 |
|------|-----------|------|---------|------|--------|
| {项目1} | {金额1} | {占比1}% | {依据1} | {证据1} | ▓▓▓▓▓▓░░░░ |
| {项目2} | {金额2} | {占比2}% | {依据2} | {证据2} | ▓▓▓▓░░░░░░ |
| **合计** | **{总金额}** | **100%** | — | — | ▓▓▓▓▓▓▓▓▓▓ |

> 计算校验：{项目1} + {项目2} = {总金额} ✅
```

### G.2 资金流水表

```markdown
### 资金流水明细表

| 日期 | 方向 | 对方账户 | 金额（元） | 用途/备注 | 证据 |
|------|------|---------|-----------|----------|------|
| {日期1} | 支出 | {账户1} | {金额1} | {用途1} | {证据1} |
| {日期2} | 收入 | {账户2} | {金额2} | {用途2} | {证据2} |
| **合计** | — | — | **{净额}** | — | — |
```

### G.3 损失构成表

```markdown
### 损失构成明细表

| 损失类型 | 直接损失 | 间接损失 | 计算方式 | 证据 | 风险 |
|---------|---------|---------|---------|------|------|
| {类型1} | {金额1} | {金额2} | {方式1} | {证据1} | 🟢 |
| {类型2} | {金额3} | {金额4} | {方式2} | {证据2} | 🟡 |
| **合计** | **{总额}** | **{总额}** | — | — | — |
```

### G.4 比例对比表

```markdown
### {对比主题}比例对比表

| 对比项 | 数值 | 占比 | 对比基准 | 差异 | 可视化 |
|--------|------|------|---------|------|--------|
| {项A} | {数值A} | {占比A}% | {基准} | {差异A} | ▓▓▓▓▓▓▓▓░░ |
| {项B} | {数值B} | {占比B}% | {基准} | {差异B} | ▓▓▓▓░░░░░░ |
```

---

## H. HTML 输出模板（v2.5.0 纯内联样式自包含模板）

> **v2.5.0 起**：所有 HTML 元素排版使用内联 `style="..."`，`<style>` 块仅保留全局规则（@page/@media/页码计数器/Mermaid初始化）。模板完全自包含。实际生成时直接使用 `assets/html-template.html` 的完整内容。
>
> **v2.5.0 核心变更**：从 HARD_BLOCK 集中 CSS 架构迁移至纯内联样式铁律（遵循 `references/html-format-spec.md` §1.1 + §1.2 范式唯一性条款）。v2.1.0 起 CSS 色板迁移至 Richee Design Token。v2.1.1 起 Mermaid classDef/themeVariables 全面迁移至 Richee Design Token。详见 `rules/template-enforcement-rules.md` 和 `rules/mermaid-color-mapping.md`。
>
> 完整执行契约参见 `references/output-spec.md` §7 和 `references/workflow-detail.md` §5.1。

### H.1 模板来源（自包含，纯内联样式）

HTML 输出使用的固定模板位于：

- **模板骨架**（唯一权威文件）：`assets/html-template.html`（9 个 `<!-- CONTENT_SLOT:xxx -->` 占位符 + 全局规则 `<style>` + Mermaid 错误处理 + `<noscript>` 降级 + `data-template-version="2.5.0"` 版本水印）

> LLM **直接输出** `assets/html-template.html` 的完整内容，填充 SLOT 和 `/* LLM MUST_REPLACE */` 标注的 themeVariables。不可自行编写 HTML 骨架，不可修改 `<style>` 块内的全局规则 CSS。

### H.2 图表区块标准结构

#### H.2.1 Mermaid 图表区块（timeline/relation/evidence/flow/dispute）

```html
<div class="chart-block">
  <p class="chart-title">{图表标题 ≤18字}</p>
  <p class="chart-desc">{图表说明 1句}</p>
  <div class="mermaid-wrap">
    <div class="mermaid">
{Mermaid 原始代码（不做 HTML 转义）}
    </div>
  </div>
  <details class="source-section">
    <summary>查看 Mermaid 源码（可复制到其他平台渲染）</summary>
    <pre><code>{Mermaid 源码（HTML 转义后）}</code></pre>
  </details>
</div>
```

> **⚠️ 强制规约**：
> 1. Mermaid 代码**必须**放在 `<div class="mermaid">` 和 `</div>` 之间，不做 HTML 转义
> 2. 源码折叠区 `<pre><code>` 内的代码**必须** HTML 转义（`<` → `&lt;`, `>` → `&gt;`, `&` → `&amp;`）

#### H.2.2 表格区块（matrix/data_table）

```html
<div class="chart-block">
  <p class="chart-title">{表格标题 ≤18字}</p>
  <p class="chart-desc">{表格说明 1句}</p>
  <table class="data-table">
    <thead>
      <tr>
        <th>{列标题1}</th>
        <th class="align-right">{金额列标题}</th>
        <th class="align-center">{居中列标题}</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>{值1}</td>
        <td class="align-right">{数值}</td>
        <td class="align-center">{居中值}</td>
      </tr>
      <tr class="row-risk-high">
        <td>{高风险行}</td>
        <td class="align-right">{高风险数值}</td>
        <td class="align-center">🔴 高</td>
      </tr>
      <tr class="row-summary">
        <td>合计</td>
        <td class="align-right">{总金额}</td>
        <td class="align-center">100%</td>
      </tr>
    </tbody>
  </table>
</div>
```

### H.3 Mermaid 图表强制规约（v2.0.0）

> **以下为 Mermaid 代码执行层面强制执行规则，Phase 7 自检清单（CHK-6, CHK-7）将逐项检查。**

| # | 强制规约 | 适用类型 | 违规表现 | 正确做法 |
|---|---------|---------|---------|---------|
| MR-1 | **伪时间轴方向强制 LR** | flowchart 伪时间轴（timeline 替代） | `flowchart TB` 或 `flowchart TD` | `flowchart LR` |
| MR-2 | **relation 图角色校验** | relation | 法院/仲裁机构混入商业第三方 group；角色标注与 subgraph 自相矛盾 | 法院/仲裁机构独立 subgraph 或放入诉讼参与方 group |
| MR-3 | **证据索引表强制输出** | timeline（事件 ≥5 个时） | 无证据索引表 | 图表底部输出 `<table class="data-table">` 证据索引表 |
| MR-4 | **关系明细表强制输出** | relation（连线 ≥5 条时） | 无关系明细表 | 图表底部输出 `<table class="data-table">` 关系明细表 |
| MR-5 | **节点标签禁止法律判断** | 全部类型 | 节点含"违约""合法""胜诉"等法律判断表述 | 仅用于争议强化节点（dispute classDef），普通节点使用客观事实描述 |
| MR-6 | **节点标签禁止诉讼金额** | 全部类型 | 节点含"标的53.9万""索赔20万"等金额 | 金额放入 data_table 或旁注节点，不在时间轴/关系图节点中 |

### H.4 证据索引表模板（timeline ≥5 事件时强制）

```html
<table class="data-table">
  <thead>
    <tr>
      <th>事件</th>
      <th>证据</th>
      <th>坐标</th>
      <th>强度</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>{事件1 ≤18字}</td>
      <td>{证据名称1}</td>
      <td>{材料ID}/{页码}/{段落}</td>
      <td>原件/复印件/电子/待确认</td>
    </tr>
  </tbody>
</table>
```

### H.5 关系明细表模板（relation ≥5 连线时强制）

```html
<table class="data-table">
  <thead>
    <tr>
      <th>关系</th>
      <th>合同全称</th>
      <th>金额</th>
      <th>期限</th>
      <th>状态</th>
      <th>证据</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>{主体A→主体B}</td>
      <td>{合同全称}</td>
      <td>{金额}</td>
      <td>{期限}</td>
      <td>{状态}</td>
      <td>{证据}</td>
    </tr>
  </tbody>
</table>
```

### H.6 六种风格 themeVariables 配置（7键完整版）

> 以下为 7 键完整映射表，与 `references/output-spec.md` §7.5 完全一致。`fontSize` 统一为 `'15px'`，不需要按风格替换。

| 风格 | primaryColor | primaryTextColor | primaryBorderColor | lineColor | secondaryColor | tertiaryColor |
|------|-------------|-----------------|-------------------|-----------|---------------|--------------|
| 正式 | `#efefe8` | `#202020` | `#d0d0c9` | `#d0d0c9` | `#f7f7f2` | `#ffffff` |
| 商务 | `#efefe8` | `#202020` | `#4e4d49` | `#4e4d49` | `#f7f7f2` | `#ffffff` |
| 法律 | `#f7f7f2` | `#141413` | `#565653` | `#565653` | `#f7f7f2` | `#ffffff` |
| 极简 | `#f7f7f2` | `#141413` | `#d0d0c9` | `#898985` | `#f7f7f2` | `#ffffff` |
| 科技 | `#141413` | `#f7f7f2` | `#12b76a` | `#12b76a` | `#202020` | `#141413` |
| 演示 | `#efefe8` | `#202020` | `#141413` | `#141413` | `#efefe8` | `#ffffff` |

> **优先级**：classDef 优先级高于 themeVariables。Mermaid 代码中的语义配色（dispute 红/client 墨色等）不受覆盖。
