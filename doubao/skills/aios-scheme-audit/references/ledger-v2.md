# 施工辅审账本协议 v2 增量

在根对象写 `"schema_version":"scheme-audit-ledger.v2"`。v1 字段继续有效，以下字段为生产审查新增门槛。

## 原件与派生件身份

转换/OCR/转录产生的 source 必须写：

- `derived_from_source_id`：同账本已登记的原件 ID；
- `conversion_method`：实际转换方式；
- `presented_as_original:false`。

报告会同时显示原件和派生件。派生件 SHA 不得标成原文件 SHA。没有转换链时不要虚构。

## 参数语义与定位

每个参数仍以 `key + scope + condition + meaning` 比较。区间、总体并集、分区值、代表剖面、设计值、施工控制值必须使用不同 meaning/condition；不得截取区间下限充标量。

缺数值时保持 `value:null`，并说明缺失原因。来源引文中已有明确数值却登记 null，人工复核应优先判为提取漏项。

## 算术与适用证据

根对象可含`calculations`；保留旧式`operator:sum`与`parameter_ids`，增量支持sum、subtract、multiply、divide、square、sqrt。只接受固定运算及已登记参数/前序计算引用，不接受任意表达式、代码或隐含常数。输入必须已有原文及单位证据，不能把推导中间量登记成来自原文的参数。

新式算术项：`id`, `operator`, `operands`, `unit`, `evidence`，可选`expected`和同单位的非负`tolerance`（默认0）。`operands`每项仅含`parameter_id`或`calculation_id`，后者只能引用前序结果。sum至少两项，square/sqrt一项，其余两项。unit为结果单位，expected为原记录待比较值，省略则只复算而不检验原记录数值。evidence绑定原算式或计算依据；不验证模型本身。

```json
{
  "id":"LOCAL-QUANTITY",
  "operator":"divide",
  "operands":[{"parameter_id":"INPUT-A"},{"parameter_id":"INPUT-B"}],
  "unit":"kPa",
  "evidence":[{"source_id":"CALC","block_id":"text.line.3","quote":"原始计算依据原文"}]
}
```

引擎以长度、力、时间、计数的量纲向量传递单位，输出`computed_value`使用所声明unit，`normalized_value`供后续依赖；非法量纲、零除、未知依赖及证据不足标PENDING，原值与有效复算不符标CONFLICT。VERIFIED只表示给定输入、量纲和算术成立，不代表工程能力或模型适用。

参数可加`usage:capacity`表示需要对象适用性证明的能力值；此时须填`applicability_verified:true`、明确`applicability_reason`及有效`applicability_evidence`才能作为有效输入。明确false或证明不足，参数及下游复算标CONDITIONAL；仅保留条件计算值，`actual_value:null`。不标capacity的参数仍保持旧接口，但一旦确认不适用也必须标false，不能省略标志掩盖失配。该标志与适用语义由作者根据真实材料判断，引擎不自动识别证书身份。

意见和checklist可用`calculation_ids`依赖算术结果；PENDING、CONFLICT或CONDITIONAL均不得支撑闭合。更复杂公式可拆成可复核依赖步骤；超出运算或单位范围时用独立受控算式，不迁就接口改变模型。

## 规范逐项证据

v2 的每条 standard 除 v1 字段外还需：

- `official_checked_at`：带时区，且不晚于审查截点；
- `official_evidence`：至少一条 standard 角色 locator，逐字绑定官方发布/实施/废止依据；
- `scope_locator`：scheme 角色 locator，证明该标准与本项目体系或事项有关。

一个官方 URL 不能自动覆盖整张版本表。每条现行/废止/替代判断分别留证；证据不足保持 PENDING_BASIS。

## 主状态词

主状态仍为`MODIFIED / UNMODIFIED / UNVERIFIED`（已修改/未修改/无法核实），保持旧接口。部分满足不得汇总成“毫无修改”。

checks可加`target_roles`限定实际需要的来源角色（默认仅scheme；可为drawing、calculation、record、standard等，但不允许reply、expert、supervisor代替落实证据）。`assessment`取SATISFIED、CONTRADICTED、INSUFFICIENT：前两种需理由及有效引文，缺证降为INSUFFICIENT。SATISFIED还需`meets:true`才计为满足。输出`evidence_summary`分别记录已满足、矛盾、缺证子项；不存在的check也保留为缺证项。主状态仅摘要闭合，子项事实和未决依赖必须分别解释。
