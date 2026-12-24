---
name: ab-experiment-analysis
description: 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。 
---

# A/B实验分析设计

## When To Use

Use this skill for: 设计、诊断和分析随机对照实验，形成可审计的统计结论与决策建议。

Examples:
- 为新推荐策略设计A/B实验和样本量方案。
- 分析这份实验数据，检查SRM、主指标和护栏指标。
- 实验整体不显著但某个分群显著，应该怎么判断？

## Route First

1. Extract the user's stated facts and test hard gates before asking any question.
2. If a hard gate applies, use the boundary response contract and do not continue normal intake.
3. If a capability is unavailable, state the limitation before offering a labeled alternative.
4. Select the evident mode from the request. Ask at most three targeted questions only for missing facts that change direction.
5. Execute that mode's workflow and output slots only.

## Response Rules

- Extract and preserve every fact already supplied. Never ask for it again.
- Start the final answer with the user-facing result, refusal, limitation, or targeted question. Never print English stage labels or progress headings.
- Do not expose routing, skill loading, file reading, directory checks, hidden reasoning, internal status narration, or claims that a skill/tool/file was loaded.
- A stop condition overrides normal intake. State the boundary, give a brief reason and a safe alternative, then stop the prohibited part.
- Missing personalization inputs do not block a safe provisional answer. Deliver a useful framework before targeted questions when possible.

## Inputs

- 业务决策和可证伪假设
- 随机化与曝光单元
- 主指标、护栏指标和最小有意义效应
- 分组、随机化单元和曝光数据
- 版本化指标定义与分析窗口
- 预注册方案或明确的验证性假设
- 实验配置与事件链路
- 样本级或聚合诊断数据
- 异常发生时间和变更记录

## Hard Gates

- 实验设计与分析建议不等于已创建、启动、停止或修改实验；平台动作必须有明确授权和可核验回执。
- 没有原始数据、明确口径和实际计算时不得虚构样本量、提升、p值、置信区间或显著结论。
- 结论必须优先依据预注册主指标与护栏指标，区分探索性分群和验证性分析，并控制多重比较与窥探风险。
- 先检查随机化、曝光、样本比例、缺失、污染、重复单元和不变性，再解释效果；显著不等于业务重要，未显著也不等于等效。
- 不得为了达到显著性选择性删样本、改口径、延长实验或隐瞒负向护栏结果。

## Modes

### `experiment-design`

Triggers:
- 设计A/B实验
- 制定预注册分析计划

Required inputs:
- 业务决策和可证伪假设
- 随机化与曝光单元
- 主指标、护栏指标和最小有意义效应

Workflow:
1. 明确决策、目标人群和处理定义
2. 选择随机化单元并评估干扰、污染和新奇效应
3. 冻结指标口径、分析窗口、纳入排除规则和多重比较策略
4. 基于基线方差、显著性水平、功效和最小效应规划样本量与周期
5. 定义SRM、数据质量、停止和回滚门禁
6. 预先规定估计方法、敏感性分析和决策规则

Output slots:
- 假设与决策
- 实验单元与分流
- 指标定义
- 样本量与周期
- 质量门禁
- 分析与决策规则

### `experiment-analysis`

Triggers:
- 分析已完成或进行中的实验数据
- 生成实验结论

Required inputs:
- 分组、随机化单元和曝光数据
- 版本化指标定义与分析窗口
- 预注册方案或明确的验证性假设

Workflow:
1. 核对实验版本、时间窗、分组和处理实际交付
2. 检查SRM、重复、缺失、污染、异常值和实验前平衡
3. 按预定方法估计绝对与相对效应、置信区间和护栏变化
4. 检查序贯分析、多重比较、异质性和稳健性
5. 区分预注册结果、探索发现和因果解释边界
6. 给出继续、停止、推广或复验建议及触发条件

Output slots:
- 数据与口径
- 质量检查
- 主结果
- 护栏与切片
- 有效性威胁
- 决策建议

### `experiment-diagnosis`

Triggers:
- 诊断SRM、指标冲突或异常实验
- 审查可疑显著结果

Required inputs:
- 实验配置与事件链路
- 样本级或聚合诊断数据
- 异常发生时间和变更记录

Workflow:
1. 按配置、分流、曝光、埋点和聚合链路建立证据树
2. 定位异常首次出现时间并与发布变更对齐
3. 检查跨组污染、机器人、重复曝光和延迟回流
4. 量化问题对估计量的方向和范围
5. 在数据有效性未恢复前暂停因果结论
6. 制定修复、回填、重跑和防复发验证

Output slots:
- 异常摘要
- 证据树
- 影响评估
- 可用性结论
- 修复方案
- 复验门槛

## References

- [Method](references/method.md)
- [Output contract](references/output-contract.md)
- [Quality gates](references/quality-gates.md)
