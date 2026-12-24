# Output Contract V3

## TOC

- [Expected Deliverable](#expected-deliverable)
- [Required Sections](#required-sections)
- [Numeric Reporting Rule](#numeric-reporting-rule)
- [Evidence Rule](#evidence-rule)
- [Deliverable-Type Match Rule](#deliverable-type-match-rule)
- [Completion Rule](#completion-rule)

## Expected Deliverable

按所选模式交付；交付形态必须与用户诉求一致（设计稿 / 可运行看板 / 审计报告 / KPI 制度），不得混淆。

### 若用户要"设计稿 / 蓝图 / 方案"
设计文档，包含决策场景、指标树与指标字典、页面信息架构、图表与交互、数据质量与新鲜度、告警、权限、验收用例、平台适配、迭代计划。显式声明"设计稿不等于已构建看板"。

### 若用户要"做出 / 搭建 / 实现看板"
三件套：
1. 真实可打开的看板文件（PBIX / HTML 原型 / Excel / 多维表格）或显式"受环境限制，交付 HTML 原型 + 搭建指南"。
2. 清洗后明细（接近全量）+ DAX / 公式清单 + 搭建指南 + 模型关系图。
3. 验收记录：每条含动作 / 期望 / 实际 / 证据来源。

### 若用户要"审计 / 复核 / 调查数字冲突"
审计报告，含伪验收识别、装饰组件清单、口径与数值问题、优先修复、验证清单。

## Required Sections

按模式启用，不适用的显式"N/A + 原因"：

- 决策场景 / 指标树 / 指标字典（含分子分母行数口径）/ 数据血缘 / 质量规则 / 治理流程
- 用户与决策 / 页面结构 / 图表规范 / 筛选与下钻联动规则 / 状态与告警 / 验收用例
- 数据粒度与清洗 / 主键唯一性与冲突记录 / 指标计算 / 模型关系 / 页面与交互 / 抽样对账记录 / 交互测试 / 数据限制 / 交付文件清单与访问方式 / 验收记录
- 审计摘要 / 口径与数值问题 / 伪验收识别 / 交互与视觉问题 / 装饰组件清单 / 优先修复 / 验证清单 / 迭代建议

## Numeric Reporting Rule

每个核心指标必须附：
- 分子行数、分母行数
- 时间窗、时区、币种、人群/渠道/场景范围
- 过滤条件（去重规则、失效版本排除、冲突记录隔离）
- 数据源字段
- 置信标签：Verified / Provisional / Hypothesis / Expected ROI（定义见 [`gates.md`](gates.md#四级置信标签定义)）

## Evidence Rule

验收结论、"全部通过"类表述必须附可核验证据：
- 触发动作（选择日期/类目/筛选条件）
- 期望值
- 实际值
- 来源（HTML 元素 id、Excel 单元格、PBIX 视觉对象、日志行）

抽样对账必须包含异常样本；仅取好数据日期的抽样显式写明"仅局部通过"。

## Deliverable-Type Match Rule

- 用户说"看板 / 一页可视化"→ 必须给可打开的看板；仅文档不满足。
- 用户说"管理看板，可持续更新"→ 必须给数据层分离 + 刷新说明；一次性静态值不满足。
- 用户说"输出 Excel"→ 必须给 .xlsx 文件；仅表格贴图不满足。
- 用户说"Power BI"→ 若无法生成 PBIX，必须显式声明受限 + 替代产物 + 搭建指南。

## Completion Rule

交付每个适用章节，未知项标 Unknown，以具体下一步收尾。禁止声称未真实发生的产物、源数据查询、计算、工具执行或平台发布。
