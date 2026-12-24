# Ledger schema v1

## 目录
- 顶层、Source及语义参数
- Calculation与约束
- Item及去重
- 输出与精度边界
- 观察身份、重复关系与范围比较增量

所有来源、规则和数值来自当次输入。本文件规定接口，不给任何真实项目的尺寸或工程量答案。参照 `tests/fixtures/10-excel.json` 的独立自建小场景查看完整可执行例子；不要拿合成值用于用户工程。

## 顶层

```text
schema_version: 1
sources: Source[]
parameters: Parameter[]
calculations: Calculation[]
categories: {stable_category_id: display_name}
items: Item[]
required_categories?: category_id[]
coverage_exceptions?: {category, status: not_applicable|insufficient_input, reason}[]
constraints?: SumEquals[]
allow_estimates?: boolean (only true if user allowed supported estimates)
```

`sources/parameters/calculations/items`以ID关联；来源ID和对象ID不得靠行号临时变化。脚本只验证结构与供给的事实主张，真实图纸内容仍需实际读取核对。

## Source

- `id`唯一。
- `file_sha256`64位小写hex；哈希标识原始或明确派生文件。
- `locator`非空：真实图号/页码/轴线/详图、CAD实体或表格记录位置。不用空页码或编造位置。
- `read_status`: verified / partial / unreadable。只有verified来源可支持Confirmed参数。状态针对locator所指的主张/区域，不是整个文件的泛化结论；同一文件hash可用多个source_id分别登记已核局部和未读区域，避免全文件partial阻断独立已核量。
- `kind`可选表示drawing/table/rule/derived等；关联派生原件另在输入清单记录。

## Semantics（Parameter/Calculation都必填）

| 字段 | 值/意义 |
|---|---|
| axis | x/y/z/radial/path/none |
| frame | inner/outer/centerline/none |
| extent | clear/gross/exposed/embedded/total/not_applicable |
| component_id | 非空构件ID |
| revision | 非空版本 |
| quantity_kind | length/area/volume/mass/count/ratio/scalar；必须与单位量纲相符 |
| role | 非空尺寸角色，例如outer_width、clear_height、bay_count |

相同完整语义类型但来源数值不同（换算SI后）→Conflict，保留两个原参数。不同role的宽/高/厚度不会因为都用m而互相替代。

## Parameter

- `id`: ASCII字母或下划线开头、字母数字下划线，最多64字符。
- `value`: Decimal字符串优先；Confirmed/Estimate需有限数值，Unknown/Conflict必须null。
- `unit`: 支持1/count、m/mm/cm、m2/mm2、m3/mm3、kg/t；其它单位先明确转换或扩展受测适配，不盲填。
- `state`: Confirmed / Estimate / Unknown / Conflict。
- `sources`: 至少一个已存在source_id。
- `semantics`: 完整上述对象。
- `assumptions`: Estimate必须非空字符串列表，并要求顶层allow_estimates=true。
- `reason`: Unknown/Conflict必需非空字符串。

Confirmed是参数证据状态，不代表整个工程、所有规则或审批已通过。数字零本身可能是合法确认量；Unknown不可写0。

## Calculation

- `id`, `unit`, `semantics`同上。
- `expression`: 仅数字、参数/其他计算ID、`+ - * /`及括号；至少一个账本引用。拒绝函数/属性/下标/幂、未定义变量与循环依赖。
- `requires`: 每一个直接依赖都必须存在，值至少含`axis/frame/extent/role`，可以额外要求component_id/revision/quantity_kind。类型不一致→Conflict，不能忽略缺要求继续出确定值。
- `stated_expression`可选：外部声明的表达式，用AST与主表达式比对；显示应由主表达式生成。
- `stated_value`, `tolerance`可选：与Decimal独立比较，容差非负且须有规则依据。
- `decimals`可选0—12，控制展示精度；计算保留高精度，Excel量纲转换与依赖一致。

单位先转换SI，乘除量纲组合；加减必须同量纲，结果单位必须正确。依赖状态传播：Conflict优先，再Unknown，再Estimate，否则Confirmed。任何Conflict/Unknown计算值为null。

## SumEquals constraint

```text
id: constraint label
kind: sum_equals
total: parameter_id
parts: parameter_id[]
semantics?: shared semantic requirements (e.g. same component/revision/axis)
tolerance_si?: nonnegative decimal, default 0
```

用于已给总长与分段相加的尺寸链核查。所有引用必须是参数；缺值令总长传播Unknown，冲突令涉及参数Conflict。独立的数量参数不受该链影响。

## Item

- `id`唯一，`name`可选。
- `category`: 必需且属于categories。
- `quantity_node`: 参数或计算ID。
- `component_id`, `scope`, `activity`, `measure_rule`: 非空；activity明确拆除/运输/安装等动作，不省略工序区别。
- `source_key`: `{source_id, object_id, revision}`。source_id引用sources。
- `alias_of`, `relationship_reason`可选：明确同source/构件/scope/activity/rule/unit和同数量状态的显示alias；alias不计汇总，不允许链式alias。
- `exclusive_group`, `selected`, `relationship_reason`可选：同组只选择一个，其余显示但不计量；未解互斥→Conflict。

去重键包括文件hash、locator、对象、版次、构件、scope、动作、规则、单位。两个仍active的相同键→Conflict；不同活动（拆除vs运输/安装）独立保留。scope不能被随意改写来掩盖重复；需原图范围证据。

required_categories若给出，必须每类有明细或合理coverage exception；未给则按已用分类检查，避免把分类字典的未使用备选项误当漏项。

## 观察身份、重复关系与范围比较增量

可选`observations`每项id/source_ids/locator/original_mark/interpretation。interpretation取physical_instance、identifier、floor_label、projection、unresolved；物理实例还须object_id及identity_evidence。参数可用observation_ids绑定；只有明确物理实例支持数量，未识别的观察导致Unknown/null。计数核对唯一object_id数，程序不自动识别符号或楼层号。旧参数接口继续兼容，但不意味着省略观察可把不明符号当实物。

每条观察（含未关联参数的候选观察）都检查source_ids存在；关联观察的来源并入参数/计算的输出追踪。存在观察时工作簿附Observations视图，保留原标记、实例身份、定位和参数引用，作为有用证据而非必选格式。身份已核但型号缺失的实例可参与同范围类型总数；型号分类仍独立待核，不把unknown型号写成额外已确认型号。

重复节点可加repeat_factor_id（必须在依赖中）、repeat_basis（distinct_instances/continuous_object/unknown）、repeat_evidence。仅distinct_instances允许重复生成物理件数；贯通对象的投影重复不允许倍增。无需倍增的正常节点不必填。

可选`comparisons`每项id/measured_node/declared_node/measured_scope/declared_scope；两范围分别含object_set/floor_set/activity/measure_rule/revision，必须完整一致且双方Confirmed、量纲一致才有difference，否则NotComparable/null。工程范围由原材料判断，不复制范围来迎合接口。存在comparisons时工作簿增加对应数值与范围字段，差值公式同时检查范围及证据状态；补录局部数值不自动使它与整栋量可比。

## Outputs and verification

`build --out <new_dir>` 独占创建：

- ledger.snapshot.json：原参数/规则/状态记录，保留原值。
- computed.json：Decimal结果、状态、来源、表达式与范围汇总。
- quantities.xlsx：Parameters、Calculations、Sources、Items、ScopeSummary、Coverage、Audit。每明细一行、分类必填、真实公式、已知/估值/未知分离。
- verification.json：重开并精确检查公式结构、存在的公式缓存与Decimal计算；缓存缺失明确标注，未执行Office。

`verify`是保留的开发调试接口，不是项目任务中的产物格式、字段或固定工作表齐全验收流程；不要据此声明工程量正确。输出不存在=程序失败；schema或前置验证失败在建立成果目录前停止。来源locator作为文字写入Excel，避免`=HYPERLINK`等来源文本变成公式。未知数量不以IFERROR(...,0)隐藏。

## Precision boundary

Decimal evaluation uses precision 40 throughout. Excel numeric inputs are limited to 15 significant digits; exporter rejects more precise inputs instead of silently rounding them. Use `compute` for exact Decimal JSON or obtain an explicit evidence-backed rounding rule. Python audit values in Calculations column E are preserved as decimal text, not float-rounded constants.

## Exact expression and cache contract (v1.1)

- Expression display and normalized hash use a safe renderer of the original Decimal numeric lexemes, never the binary-float representation in `ast.Constant`. Equivalent decimal spelling/whitespace is canonicalized; distinct high-precision values remain distinct during `stated_expression` comparison. Canonicalization does not depend on the caller's Decimal context.
- The 15-significant-digit Excel export limit applies to both parameter values and expression numeric literals. High-precision expressions can still be evaluated and reported exactly by `compute`; exporting them is refused rather than silently rounded.
- Both parameter and calculated counts must be nonnegative integers when `unit=count` or `quantity_kind=count`. Invalid calculated counts become Conflict/null; dimensionless ratio/scalar outputs using `unit=1` may remain fractional/negative where the supplied rule allows.
- `verify` has an independent expected value/state for **every** generated formula: Parameters state; Calculations result/state; Items quantity/state; ScopeSummary confirmed/estimated/known subtotal, unresolved count, state and resolved total.
- OOXML cache presence is inspected to distinguish an absent cache from an explicitly cached empty string. Wrong cached state, wrong item amount, wrong summary subtotal/total and Unknown cached as zero are rejected. Numeric caches use an explicitly reported absolute tolerance of 1e-9; state strings require exact equality.
- Status is `STRUCTURE_PASS_CACHE_NOT_AVAILABLE` if no caches exist, `STRUCTURE_PASS_CACHES_PARTIAL` if only some are present and match, or `STRUCTURE_AND_ALL_FORMULA_CACHES_MATCH` only if all formula caches are present and match. These are stored-cache consistency observations, **not proof that this script ran Office**. `excel_engine_execution` remains `NOT_EXECUTED_BY_THIS_SCRIPT`.
- Regression tests inject synthetic caches directly into a real XLSX ZIP's worksheet XML. That tests the validator's ability to accept/reject evidence; it is not an Office recalculation or model run.
