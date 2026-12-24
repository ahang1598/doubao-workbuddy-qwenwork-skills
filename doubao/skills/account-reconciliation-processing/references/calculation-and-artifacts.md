# 计算与脚本

## 先确定事实，再选择算法

从原始记录确定比较对象、截止时点、余额组成和正确记账依据，随后计算。脚本不选择收费基数、不判定退款资格、不设累计阈值，也不生成会计政策或导入字段。

涉及合同计费、结算、外币或分录导入时，从当前原文取得适用定义和必需输入：

- 结算分析先确认期初、本期和期末的资金边界，各变动是否已包含在余额中。按实际资金路径列带符号变动，不套固定毛收、费用或冻结款清单。
- 收费分析从合同明确基数、费率、适用对象和舍入次序，再按来源明细计算。缺哪个前提，就只暂停依赖它的确定结论；不默认生成固定数量的试算分支。
- 外币分析分开原币变动、本位币记账与有据折算。先确定交易处理和政策，再计算需要的折算或重估；不因语言、实体或文件类型默认人民币本位币。
- 导入准备以当前目标系统的真实字段、会计依据和授权流程为准。缺字段或审批时交付待确认建议，不伪造代码或用本地脚本授予资格。

这些业务计算可用当前环境合适的计算工具或任务级工作底稿完成，不把某次任务的规则固化进通用脚本。简单问题只算必要部分。

## 基础计算脚本

从Skill根目录执行。Python 3.10+，仅标准库，不联网、不读财务系统、不执行输入中的代码。

| 参数 | 必填 | 默认 | 说明 |
|---|---|---|---|
| --input | 是 | 无 | UTF-8 JSON路径，最多2MB；含operation和arguments对象 |
| --output | 否 | stdout | 可选JSON结果路径；父目录须存在，拒绝覆盖 |

金额传十进制字符串或整数，不用float、bool、NaN或Infinity；绝对值最多10^18，源金额最多两位有效小数，超精度拒绝、不静默舍入。输入和输出均限定已声明的同币种口径。带currency字段只支持CNY、EUR、USD、GBP、HKD、SGD、AUD、CAD、CHF；这是本计算器的两位精度边界，不是对整个Skill可分析币种的限制。

```bash
python3 scripts/reconcile.py --input input.json --output result.json
```

仅提供三个operation：

| operation | arguments | 结果 |
|---|---|---|
| balance_rollforward | opening, inflows[], outflows[], reported_closing | expected=opening+sum(inflows)−sum(outflows)；difference=expected−reported_closing，流入流出非负，允许空列表 |
| balance_bridge | side_a, side_b, scope, adjustments[]可选默认空 | difference=side_a−side_b；effects为A侧delta或B侧−delta；residual=difference+sum(effects)；reconstruction=residual−sum(effects) |
| correction | recorded_effect, correct_effect | correct_effect−recorded_effect；正确影响须在调用前独立确定 |

示例是协议说明，不预设任何真实业务事实：

```json
{"operation":"correction","arguments":{"recorded_effect":"8.20","correct_effect":"6.50"}}
```

输出JSON字符串 `"-1.70"`，只表示给定影响之差，不确定该数属于哪种会计科目、损失或现金流。

bridge的scope含entity、account、period、currency、comparison_id非空文本。每个adjustment含id、相同scope、side(A或B)、delta和evidence非空文本。重复调整ID、混用scope、缺字段或无证据索引时拒绝计算。证据索引存在不代表证据内容已核实；不同ID也不能证明业务不重复，调用方须先辨明每项是否已经包含在所调余额中。

缺任一侧余额时用null，不用零替代；无调节项时返回status=not_calculable、difference=null、residual=null。有调整但缺余额时拒绝。双方金额可算时status=calculable只表示算术输入齐备，不表示来源完整、口径真实一致、已经对平或认证。

错误非零退出，stderr只提示类型与输入/路径缺口，不回显敏感业务内容；不生成替代数字。JSON文件先完整写入同目录临时文件，再通过硬链接无覆盖发布；目标文件系统不支持硬链接时停止文件导出，仍可选择stdout或其他合适交付方式，不静默改用覆盖写入。临时文件清理失败以警告提示，不撤销或误报已经发布的结果。旧版本的专项计算或导入接口不再提供，也不自动转成通用运算，以免将旧业务假设带入新任务。

## 工作簿生成

[工作簿脚本](../scripts/workbook.py)另需openpyxl，只将已明确的单账户、同币种收付滚动写为工作簿；不强制用户使用Excel。

```bash
python3 scripts/workbook.py --input flows.json --output flows.xlsx
```

| 参数 | 必填 | 默认 | 说明 |
|---|---|---|---|
| --input | 是 | 无 | UTF-8 JSON路径，最多2MB；结构见下述示例 |
| --output | 是 | 无 | xlsx路径；父目录须存在，拒绝覆盖 |

```json
{"scope":"Synthetic account / period","currency":"USD","opening":"10.50","closing":"13.00","flows":[{"id":"entry-1","source":"synthetic source","memo":"receipt","inflow":"2.50","outflow":"0"}]}
```

输入scope、currency及flows每行的id/source/memo非空；currency同基础计算器支持范围；flows为1–10000条，金额遵守两位精度且流入流出非负。重复ID拒绝，用户文本的公式前缀转义。Excel精度限制下，输入、流入/流出合计、期初加流入及最终计算金额达到10^13时拒绝生成，改用Decimal结果或其他合适交付方式。

生成Inputs和Reconciliation页，包含原输入、滚动公式与Decimal计算值；返回file、expected、difference、formula_cells、formula_cache_verified=false、posted=false。无电子表格引擎，公式缓存未计算；无系统接口，未过账。保存使用同目录临时文件和硬链接无覆盖发布；清理失败提示警告，保留已发布状态。文件系统不支持该发布方式时停止导出，不绕过无覆盖保护。

这不是多币种折算、逐笔自动匹配、完整账户认证或通用导入器。用户任务超出它的范围时选用其他合法能力，仍按用户需要交付正文、文件或云端对象。
