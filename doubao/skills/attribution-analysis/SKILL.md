---
name: attribution-analysis
description: 归因/根因分析技能，把指标的期间变化拆解到候选维度，定位驱动因子并给出置信与下钻建议；用户追问指标为什么变化或各维度贡献时使用。
when_to_use: 当用户追问某指标「为什么变化」「根因是什么」「谁在拉动/拖累」「按维度拆解贡献」（如“这个月 GMV 为什么跌了”“哪些品类拉低了复购”）时使用。
category: data
tags:
  - attribution
  - root-cause
  - driver
  - analytics
version: "1.0.0"
author: Cognida Team
allowed_tools:
  - get_schema
  - semantic_query
  - sql_execute
  - data_analysis
---

# 归因 / 根因分析

面向「指标变了 → 是什么在驱动」的场景：取「期间 × 候选维度 × 指标」的行集，用 `data_analysis(analysis_type=attribution)` 把期间变化拆解到各维度，得到驱动因子（drivers）、洞察与置信，再按下钻建议校验后定论。区别于趋势分析（量化怎么变）与即席取数（要一个值）。

## 何时用 / 何时不用

- ✅ 用：追问「为什么变化」「根因」「谁在拉动/拖累」「各维度的贡献拆解」。
- ❌ 不用：
  - 只问「涨了还是跌了、幅度多少」 → `trend-analysis`
  - 只要一个数/明细 → `text2sql-adhoc`

## 标准流程

```
1. 明确被归因的指标、单位、对比的两个期间、候选拆解维度、粒度和分母（如品类/地区/渠道）
   ↓
2. 取「期间 × 候选维度 × 指标」行集
   ↓  受治理指标优先 semantic_query，其余 get_schema 后 sql_execute
3. data_analysis(analysis_type=attribution, result_id=<行集>,
     options={value_col:<指标列>, period_col:<期间列>})
   → 得 drivers（各维度贡献）、insight、confidence、drill_down
   ↓
4. 核查 drivers 与原值、总变化是否闭合，以其作为贡献结论依据，标注 confidence；
   insight 作为待核查解释，按 drill_down 下钻并取得独立原因证据后再给根因结论
```

必要时用 `analysis_type=comparison`（两期对比）或 `correlation`（相关性）做补充验证。

用户已给出足够的表格时，可直接按同一口径复算；需要取数时保留上述
`semantic_query` / `get_schema`→`sql_execute`→`data_analysis` 路径。
先检查实际工具及 schema：前置工具声明不代表当前环境一定提供这些工具。
若工具不可用而现有数据足够，直接计算并说明数据来源；缺关键数据时列最小取数需求，
不编造工具调用、result_id 或统计置信值。

## 工具

- `semantic_query` / `sql_execute`：取带期间列与候选维度列的指标行集。
- `data_analysis`：
  - `analysis_type=attribution`，`options.value_col`（指标列）+ `options.period_col`（期间列），得 drivers/confidence/drill_down。
  - `analysis_type=comparison` / `correlation`：补充验证驱动因子。

## 编排（按上下文重量分流）

- 归因通常上下文重（大行集 + 多轮下钻），默认委派：`SQLAuthor` 取「期间 × 候选维度 × 指标」行集回传
  `result_id`，`Analysis` 做 `analysis_type=attribution`；你串 `result_id`、综合各轮下钻结论并标注 confidence。
  子代理内部的试错与大结果不进你的主上下文。仅在当前环境支持且委派已获授权时
  使用此路径；否则自行串接同样的工具与 result_id，不改变取数/归因能力。
- 仅当行集小、单轮即可定论时才直接做，省委派往返。判据是上下文重量，不是步数。
- 每次委派携最小 scope（read）；drivers 落的新 `result_id` 再串进下钻委派的 `inputs.result_id`。

## 数据传递

- 取数返回大结果以 `result_id` 承载；归因分析传 `result_id`，drivers 结果也会落新的 `result_id` 供下钻取回，**不要**复制大结果进参数。

## 渲染

- 驱动因子排行首选一张 `BarChart` 或 `Table`（数字用 `{"path":"/..."}` 绑定），配 `Callout` 写贡献结论、候选根因与证据置信。组件不可用时用普通表格；短问只给总变化、最大正负贡献与必要限制。
- 两数值列相关性可用 `ScatterChart`。不要叠重复同列数字的多余组件。

## 约束

- 贡献结论以经原值复核的 `data_analysis` drivers 为依据，并标注 confidence 的含义；
  直接复算同样须闭合。算术贡献、记录支持的原因与因果假设分开，不把 insight 或相关性当已证实根因。
- confidence 低或存在混杂时，先按 drill_down 建议下钻校验，再给定论。
- 拆解口径（指标列、期间列、维度粒度）在结论里写明。
- 各互斥单元贡献之和须等于总变化；地区、渠道等同一变化的不同投影不能相加。
- 涉及价量、加权均值或交叉明细时，按
  [references/delivery-checks.md](references/delivery-checks.md) 统一公式与核查口径。
