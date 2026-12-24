# 用药计算合同

本 Skill 可结合适用证据分析用药方案；包内计算脚本仅执行给定方案的算术，不负责选择药物、剂量、频次、疗程、体重基准、最大量或浓度。得到数值与处方适用性是两个结论。优先复用已有且可确认的输入，缺少会改变结果或适用性的字段才补问。本文 JSON 是脚本调用演示，不是具体药品的推荐处方。

## 先核对临床方案，再计算

- 按任务核对药品、剂型、规格、途径、适应症及来源；产品特异判断才需要厂家等身份字段，儿童临床用药按需核年龄/胎龄、当前体重和测量时间。纯算术可使用题设，不必补齐整份药学资料。复方应明确按哪个成分计量，分别检查其他成分暴露，不能以整包总质量代替有效成分量。
- 区分 `mg/kg/day` 与 `mg/kg/dose`；前者先得日总量，再按已确认次数等分，后者先得单次量。频次、负荷量、维持量、按需量、每次/每日上限不能互相代替。q36h、q48h、PRN 或非等分方案不可硬塞成整数每日次数。
- 本脚本仅接收已核实的最大量，用同一成分量基分别比较每次量与日总量。未给上限只能标“未检查”；即使未超过已给上限，也不代表剂量适用。超限保留计算原值并提示核对，不能偷偷封顶。
- mg 转 mL 前核对可使用制剂的**最终浓度**。例如“每5 mL含125 mg”，不能读成125 mg/mL；干粉加水前规格不是复溶后浓度。百分浓度、盐基/游离基、元素量、单位 IU、滴数不做猜测性转换。
- 实际给药建议还需考虑量具精度、可操作体积、药片能否分割、缓控释/肠溶结构和产品说明。脚本不自动取整；临床取整应有依据，核对取整后的剂量及上限，说明会影响安全的差异。

## 运行与返回

按复杂度与风险选择原生计算器、Python或包内脚本，无需重复执行多个工具。简单已知算术可直接给出可复核的代入与结果；复杂或高风险给药计算使用可靠计算工具，无法完成可靠复核时说明限制，保留已能完成的部分，不将未复核结果当可直接执行的剂量。

选用 `scripts/medication_calculator.py` 时，在实际可执行 Python 的环境以 stdin 输入一个 UTF-8 JSON 对象。脚本使用 Python 3 标准库，无网络、药品数据库或外部写入。以下字段约束仅属于本脚本接口，不是用户问卷，也不约束其他计算工具；从已有上下文整理参数，不能为了通过检查伪造来源或临床事实。对外采用适合用途的精度，无需展示完整 JSON 或精确分数。

```text
python3 scripts/medication_calculator.py < input.json
```

顶层只允许 `operation` 与 `inputs`，不接受未知字段、重复 JSON 键或多个请求。数值可用 JSON number 或普通十进制字符串；数值字段拒绝 bool、null、NaN、Infinity、负数、带单位文本、百分数和逗号。体重/浓度/肌酐等分母必须大于0；去标准化 eGFR 允许0。普通十进制字符串不接受科学计数法。机器表示限制为最多50位有效数字、小数精度不超过30位、数量级不超过10^30；这不是临床阈值。

- 成功：退出码0，`calculation_status="success"`，`results` 为结果对象；有理数结果包含 `value`（最多40位有效数字的十进制字符串）、`unit`、`exact_fraction` 和 `display_exact`。发生无限小数时保留精确分数供复核；这不等于临床取整。
- 失败：退出码2，`calculation_status="error"`，`error.code/message/field` 指出输入缺失、单位歧义或不适用条件；不得用错误响应拼出处方。
- 两种返回的 `clinical_applicability.status` 都是 `not_assessed`。`validated_inputs` 只是通过输入类型检查，不意味着已核验原病历/来源。`checks` 的“未超过给定上限”也不是审方通过。

## 1. 体重剂量与上限检查 `weight_dose`

```json
{"operation":"weight_dose","inputs":{"weight_kg":18,"dose":40,"dose_unit":"mg/kg/day","doses_per_day":3,"basis_component":"本次剂量对应的有效成分","regimen_source":"已核验说明书/指南名称、版本及对应段落或链接","max_single_mg":250,"max_daily_mg":750,"maxima_source":"该途径、年龄、适应症、成分量基的上限来源"}}
```

结果：240 mg/dose、720 mg/day。`dose_unit` 仅允许 `mg/kg/day` 或 `mg/kg/dose`；`doses_per_day` 为明确的正整数等分次数。最大量字段可省略；给任一上限时必须同时给 `maxima_source`。mg/kg范围应按已确认来源分别计算上下界，不让程序自行选择范围中点。结果键：`mg_per_dose`、`mg_per_day`；检查键：`max_single_mg`、`max_daily_mg`。

## 2. mg 转 mL `dose_volume`

```json
{"operation":"dose_volume","inputs":{"dose_mg":250,"dose_component":"同一个有效成分及盐基/元素量口径","concentration_component":"同一个有效成分及盐基/元素量口径","concentration_mg":125,"concentration_volume_ml":5,"concentration_is_final":true,"concentration_source":"实际制剂或已确认复溶后的浓度来源"}}
```

结果：25 mg/mL、10 mL。两个 component 文本必须一致，`concentration_is_final` 必须明确为true。程序不负责判断名称是否同义；先由临床核验并统一量基，不能为了通过检查把不同量基改成同名。复方产品可逐成分核对，不能只算主成分后就判定全部安全。结果键：`concentration`、`volume`。

## 3. 成人 Cockcroft–Gault `cockcroft_gault`

```json
{"operation":"cockcroft_gault","inputs":{"age_years":60,"weight_kg":72,"weight_basis":"actual","weight_basis_reason":"本次选择实际体重的依据，需与该药品剂量来源相符","sex_coefficient":1,"sex_coefficient_basis":"已确认采用传统CG公式的1系数","scr":88.4,"scr_unit":"umol/L","scr_measured_at":"本次有效肌酐的采样日期","renal_function_stable":true,"aki":false,"dialysis":false}}
```

结果：SCr 1 mg/dL，估算 CrCl 80 mL/min。公式 `(140−年龄)×所选体重kg×系数/(72×SCr mg/dL)`；传统公式系数为1或0.85，由调用者显式选择并记录依据。肌酐从µmol/L转mg/dL时除以88.4；不做低肌酐“补到1”的修正。

`weight_basis` 仅允许 `actual/ideal/adjusted/other`；脚本只使用已确认体重，不内置理想/校正体重选择规则。极端体重时不同选择可能跨过剂量阈值，应依药品说明书、适用研究或院内规范，必要时比较估值区间；不能一律实际体重或一律AdjBW=IBW+0.4×差值。`scr_unit` 接受 `mg/dL`、`umol/L`、`µmol/L`、`μmol/L`。

仅用于成人≥18岁、明确稳定肾功能、无AKI、无透析；缺项/未知不当阴性，以上条件不满足则不计算。140岁为公式数学零点，脚本拒绝≥140岁；这不是验证范围内每个年龄都适用的声明。妊娠、肌肉量异常、截肢、极端体型、系数适用性不明、接近分界或肌酐趋势改变时需另行临床评估。结果为**估算CrCl（mL/min）**，用于以CrCl为依据的用药评估；CKD的G分期另用按1.73m²标准化的GFR。保留各自用途与单位，在解释计算结果时使用对应指标。结果键：`scr_mg_dl`、`estimated_crcl`。[CG原始论文](https://doi.org/10.1159/000180580)、[NHS SPS肾功能计算](https://sps.nhs.uk/articles/calculating-kidney-function/)。

## 4. BSA `bsa_mosteller` 与 eGFR 去标准化 `egfr_deindex`

```json
{"operation":"bsa_mosteller","inputs":{"height_cm":180,"weight_kg":80}}
```

Mosteller公式 `sqrt(身高cm×体重kg/3600)`，本例BSA=2 m²。平方根计算值采用40位有效数字近似，不进行肿瘤剂量/BSA封顶。结果键：`bsa`。

```json
{"operation":"egfr_deindex","inputs":{"egfr":60,"egfr_unit":"mL/min/1.73m2","egfr_equation":"检验报告所用公式与版本，例如CKD-EPI 2021","bsa_m2":2.595,"bsa_source":"已核实的BSA或本脚本计算值和输入来源"}}
```

公式 `eGFR×BSA/1.73`，本例绝对eGFR=90 mL/min，结果键 `absolute_egfr`。去标准化后仍是相同公式估计的eGFR，**不是CrCl**。只允许带1.73m²的输入，拒绝已经是mL/min的值以防重复转换。药物来源如果明确按标准化eGFR阈值判定，就应保留该阈值口径，不先去标准化再套回去。临界值或肌酐估计不可靠时应考虑更准确/合适的测量，不能由本程序替代。[NIDDK成人CKD用药剂量评估](https://www.niddk.nih.gov/research-funding/research-programs/kidney-clinical-research-epidemiology/laboratory/ckd-drug-dosing-providers)。

## 5. 已给定输注方案的单位换算 `infusion_rate`

```json
{"operation":"infusion_rate","inputs":{"dose_rate":0.1,"dose_rate_unit":"mcg/kg/min","weight_kg":70,"regimen_source":"已核验的输注剂量速率来源","dose_component":"同一有效成分及质量口径","concentration_component":"同一有效成分及质量口径","concentration_mg":4,"concentration_volume_ml":50,"concentration_is_final":true,"concentration_source":"实际配制终浓度来源"}}
```

本例质量速率0.42 mg/h，泵速5.25 mL/h。允许 `mcg/kg/min`、`mg/kg/h`、`mg/h`；前两者需体重，`mg/h` 禁止再附体重以避免错误相乘。脚本不支持IU、滴/min或模糊的“ug/kg”，不自动选药、配液、浓度、泵速、滴定步长或最大输注速度。结果键：`mass_rate`、`pump_rate`。

## 儿童肾功能与肾功能校正方案

第一版脚本不实现儿童肾功能公式，不能把成人CG用于儿童。按适用指南、检验/肾科建议选择儿童公式并注明版本、年龄范围、肌酐检测方法与单位；CKiD U25与2009 bedside Schwartz不能只用同一个“Schwartz”名称互换。新生儿/早产儿、AKI、CRRT/血透/腹透分别处理，不以一个低eGFR数字生成给药方案。[NIDDK儿童与青年肾功能公式](https://www.niddk.nih.gov/research-funding/research-programs/kidney-clinical-research-epidemiology/laboratory/glomerular-filtration-rate-equations/children-adolescents-young-adults)。

肾功能校正必须先找到**这个药、这个剂型/途径/适应症**对应的来源，核对它要求CrCl还是标准化/绝对eGFR、具体区间及开闭边界、负荷与维持、减量还是延长间隔、透析方式/时机/补充量、TDM/监测。脚本不提供“正常剂量×肾功能比例”通用算法。无法核实给出需确认项及可完成的算术，不输出貌似确定的校正处方。
