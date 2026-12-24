# 可核验台账与检查契约

## 目录

- [证据与事实沿报告传播](#1-证据与事实沿报告传播)
- [数值台账](#2-数值台账)
- [支持范围与测试覆盖台账](#3-支持范围与测试覆盖台账)
- [决策与条件台账](#4-决策与条件台账)
- [校验覆盖表](#5-校验覆盖表而不只是一个-pass)

适用于多文件、数值、覆盖或准出结论。小型问题可用几行表，不要求创建全部中间文件。用户 schema 优先；内部台账不得擅自增加外部文件字段。

## 1. 证据与事实沿报告传播

每个重要事实先登记：

`fact_id | 原值/原话 | 单位 | observed/requested/preferred/reported/derived/unknown | 来源位置 | 版本/环境/路径 | 可支持的结论`

- observed：来源明确给出运行态观测；不意味着本次 Agent 亲自执行。
- reported：摘要/作者自述/评语；没有底层证据时不能提升为已验证。
- derived：公式和输入事实 ID 可复算；其可信边界不强于输入。
- unknown：用 null 或明确未知，不以 0、配置值、常识填充。

后续矩阵、行动、摘要引用同一事实。`preferred=48000、actual=unknown` 应在矩阵写“实际值待采集”，不能缩成“现场输出 48000”。材料只给部分用例时，套件总构成未知；未提供 fixture 不是证明项目没有 fixture。

同时分账记录：异常版本的已确认故障、候选版本的修复状态、候选的验证覆盖。候选未知不写成候选已失败，也不能因为已有修复代码就关单。

## 2. 数值台账

登记 `metric_id、source、raw_value、raw_unit、formula、denominator、scope、comparison、rounding、display_value`。仅最后展示舍入；全文/CSV/JSON 复用同一结果，禁止各处手填。

随包 `scripts/audit_metrics.py` 提供标准库 Decimal 复算：

```bash
python scripts/audit_metrics.py --input metrics-input.json
```

输入示例（合成数据，不是默认阈值）：

```json
{"metrics":[
  {"id":"rss-a","op":"bytes_to_mib","value":"1048576","places":2,"claimed":"1.00"},
  {"id":"exceed-a","op":"excess_percent","actual":"120","threshold":"100","places":2,"claimed":"20.00"},
  {"id":"rate-a","op":"ratio_percent","numerator":"3","denominator":"10","places":1,"claimed":"30.0"}
]}
```

支持 `bytes_to_mib / excess_percent / ratio_percent / difference`。数值建议用字符串避免浮点输入损失；默认 ROUND_HALF_UP，可设 ROUND_HALF_EVEN。除零/未知返回 UNDEFINED/UNKNOWN，不填零；`checks_passed=true` 仅表示未发现非法输入或错误数值主张，仍须查看 `all_values_computed` 及逐项状态，不能视为数据完整。与 claimed 不符或非法输入退出非零。脚本只验证已提供输入及计算，不知道单位来源、完整性或业务阈值是否正确，更不决定发布。

比例前先确认分母。只有三个失败节点的日志不能写 3/3、全池失败或集群失败率；可说“已展示的三个节点均超标，总节点数未知”。没有增长趋势不等于已有阈值通过，历史失败区间也不是正常基线。

## 3. 支持范围与测试覆盖台账

从来源提取支持语言/格式/平台集合，保留原始条目。用集合对比检查报告、回归矩阵和最终摘要是否静默漏项；只提六种不能抹掉来源第七种。缺少某格式测试证据记“覆盖证据不足”，不自动判产品不支持。

逐项形成：

`test_id | 输入与合法上下文 | 实际组件/替身边界 | 断言 | 版本/环境 | 覆盖的风险 | 未证明范围`

覆盖率反例需闭合：合法源文件 → diff → 实际/条件性的 coverage 记录 → 路径匹配 → 行过滤 → covered/missed → 比例 → 门禁影响。仅正则匹配只能证明片段逻辑；真实工具是否生成该行记录仍未知时，保持条件语气。

正反两类都检查：非代码被误计 missed，以及可执行未覆盖代码被误排除。预期结果来自独立语义判断/固定参考，不调用被测函数生成预期。空行等分支只有在测试输入和断言确实触及时才能写已覆盖。

## 4. 决策与条件台账

把风险和退出条件绑定稳定 ID，记录 `目标版本/环境、规则来源、状态、必须/建议、完成证据、授权/例外、负责人角色、问题严重度、动作优先级及映射依据`。正文、风险表、补测矩阵、动作文件和摘要从此台账生成。严重度、优先级、是否阻断不互相替代；同一对象同一维度出现 P0/P1 冲突必须修复或给出有据的变更记录，不能静默在动作清单升级。

- 不得一处写“准出前必须”，末尾改“建议”或“风险接受即可”。变化须有新证据/批准，并同步所有位置。
- 建议使用 `condition_id` 生成**条件传播表**：`风险/发现 → 正文判断 → 门禁 blocking → 动作 required/optional → 摘要结论`。同一 ID 在任一处出现 `required/blocking`，其他处不得默认为 optional；校验器应把降级视为 FAIL。
- 当一个条件跨越两个以上区段或工件时，`condition_id` 为必填稳定 ID，不得用标题文本临时关联。必须检查 ID 缺失、重复定义、引用断裂，以及未附批准/变更依据的 `blocking/required → optional` 降级。
- 区分“继续调查/继续开发”“条件完成后复审”“已批准限制下发布”。不让“有条件交付”含糊地授权当前发布。
- 规则缺失时不给默认百分比阈值。完整性检查在准出判断前：输入非空、必要执行量/分母有效、目标关键路径确实执行、未决项已处理、强制规则已满足、例外已批准。缺一不能从“没有稳定失败”推出 GO。
- 若用户未给正式规则，建议规则独立标明待确认；不能把本技能的示例或伪代码当组织正式门禁。

## 5. 校验覆盖表，而不只是一个 PASS

多文件交付先把要求转换为：

`check_id | 来源要求 | 输入文件/字段 | 断言 | 校验方法 | PASS/FAIL/NOT_CHECKED | 差异位置`

最低适用检查：

1. 实物：必交文件、名称/格式、非空、可解析、指定 schema 的类型/必填/null/枚举。
2. 身份：证据/发现/门禁/动作 ID 唯一，跨文件所有引用闭合；链接到正确语义对象。
3. 统计：历史固定集合与当前发现分开；各要求维度从明细重算，报告、CSV、JSON 三方一致。不只查 severity 而漏 component/root_cause 等来源指定维度。
4. 执行：退出码、执行数量、实际环境、检查阶段到目标门禁的映射有依据；零测试不成为 PASS，NOT_RUN 不伪造 exit 0。
5. 决策：强制门禁机械推导，阻断 ID 与门禁相关；动作关闭条件能满足对应规则。摘要与全部文件必须/建议、严重度/优先级映射一致；失败回退不能撤销安全控制或把未满足的强制标准降级来制造通过。检查 `condition_id` 在正文、门禁、动作和摘要中的 required/optional 状态一致。
6. 数字与范围：单位、比较符、分母、支持格式集合及来源状态传播一致；unknown 没被改成观测值。

保留可复跑检查器和运行命令、数值退出码、逐项结果、最终输入哈希；没有执行的断言写 NOT_CHECKED。日志的“八组通过”不能证明没有列出的要求已经检查；解析成功不能证明语义正确。

`scripts/audit_conditions.py` 可对条件台账做机械一致性检查：

```bash
python scripts/audit_conditions.py --input condition-occurrences.json
```

输入格式：

```json
{"occurrences":[
  {"condition_id":"COND-RSS-01","artifact":"report.md","section":"gate","requirement":"required"},
  {"condition_id":"COND-RSS-01","artifact":"actions.md","section":"action","requirement":"required"}
]}
```

脚本检查 ID、字段和 required/optional 一致性；不判断风险是否应当 required，也不验证批准真实性。冲突时非零退出。

`scripts/audit_delivery.py` 可复用基础清单与格式检查，manifest 同 AI 工程包：`{"files":[{"path":"report.md","format":"text"}]}`。运行 `python scripts/audit_delivery.py --root ./deliverable --manifest ./delivery-manifest.json`。它限制单文件 64 MiB、ZIP 展开总量 128 MiB，超过应使用专门的流式校验。它不检查用户特定 schema 或跨文件业务一致性；须按以上契约编写任务专用校验。清单本身是否完整也必须对照题面人工核查。
