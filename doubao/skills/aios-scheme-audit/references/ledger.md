# 施工辅审账本协议 v1

## 来源和locator

根对象：`project_label`, `discipline`, `as_of`（带时区ISO时间），`sources`, `expected_opinions`, `expected_opinion_groups`, `opinions`, `reviews`, `parameters`, `standards`, `checklist`，可选 `deliverables`。

sources每项：`id`, `path`（相对账本目录或显式本地路径）, `sha256`（先对原件取hash）, `role`（scheme/expert/supervisor/reply/calculation/drawing/standard/record）, `version`, `current`布尔, `available_at`（带时区）。缺hash、超截点、旧版源都不能替代有效证据。路径仅用于读取；不会修改原文件。

locator：`{"source_id":"PLAN","block_id":"pdf.page.2","page":2,"quote":"精确原文"}`。block_id必须来自`source_index.py`：PDF物理页、DOCX段落/表格/附属部分、纯文本行，或Excel单元格（如`xlsx.sheet.1.cell.C8`，同时保留实际sheet名和单元格坐标）。quote逐字匹配该block；`page`只允许与PDF物理页相等，DOCX段表及Excel行号不能伪装页码。源码精确匹配不意味着原文在工程上正确。

## 参数

每项：`id`,`key`,`scope`,`condition`,`meaning`,`value`,`unit`,`locator`。同key+scope+condition+meaning才比较。value用精确十进制字符串或整数，禁止float和NaN；保留原值词形使之出现在quote，单位也应出现在quote。缺值填null，归一结果仍null。

支持m/mm/cm，m2/cm2/mm2，m3/cm3/mm3，kN/N，kN*m/N*mm，MPa/kPa/kN/m2，count，%/ratio，d/h。count必须非负整数。未支持单位不会猜转换系数，而是UNVERIFIED。警惕同一字面参数却代表不同的内外边界/净毛口径；用meaning区分。Excel数值的单位在表头时可用同来源、同工作表的`unit_locator`逐字绑定单位；表头与数值的语义对应仍需人工判断。公式单元格仅索引公式原文，不从其字面数字或旧缓存推导已验证数值。

## 意见与闭环

- `expected_opinions`是原始意见唯一ID列表；`expected_opinion_groups`是覆盖每ID的expert/supervisor映射。先逐页人工清点，不能由已处理结果反向构造“全覆盖”列表。
- opinions：`id`,`group`,`text`（必须等于locator.quote原文）, `locator`, `requirements`（拆开的子要求ID字符串数组），可选`parameter_ids`。
- reviews：`opinion_id`,`promise`,`promise_locator`,`recommendation`,`checks`。check含`criterion`（必须属于requirements）, `meets`布尔, `reason`（作者语义判断理由）, `evidence`（当前scheme角色locator数组）。回复函不能充当正文。
- 缺意见仍出现在正确组的报告，标原文缺失/无法核实；额外或重复review拒绝，防误配。
- 所有子要求有正文证据且作者明确判断meets，关联参数没有冲突/未知，才能MODIFIED。其余默认UNVERIFIED。
- 明确未修改需review的`observed_no_change:true`,`searched_scheme_sources`（所有当前scheme ID）, `no_change_reason`。只有所有相关来源哈希/日期正确且索引TEXT_EXTRACTED、没有已满足子要求时才接受；PARTIAL、扫描图像或缺资料不允许当全文不存在的证明。该状态仍是作者人工结论，不是脚本自动理解。

## 规范

每条：`id`,`name`,`identifier`,`version`,`clause`,`jurisdiction`,`scope_reason`,`official_source_url`,`official_source_verified`,`scope_applicability_verified`,`effective_from`,可选`effective_until`, `locator`（standard来源）。时间均带时区。脚本检查信息完整、引文、日期覆盖；官方性/工程适用性需要真实人工或检索核验，无法验证保持false，输出PENDING_BASIS而不是自动记现行。

## 用户清单

checklist每条：`id`,`topic`,`scope`,`condition`,`author_assessment`（SUPPORTED或其它保留意见）, `reason`,`evidence`，可选`parameter_ids`,`standard_ids`,`needed`。证据不齐或依赖未决都会变为PENDING。不要只审脚本有字段的项目；领域上需要的危险源/工序/验算/监测等应由材料驱动完整列出。

## 渲染接口

`deliverables`可选audit/parameters/expert/supervisor/checklist。省略为渲染器原有默认组合，空数组明确拒绝，不生成无关报告；Agent应按用户实际目标显式选择。该接口只支持本地DOCX/XLSX，并不规定所有任务必须采用它。XLSX定量字段在可安全表示的精度内保存数值，超出Excel精度的原数值保持文本；原文、编号和可能以=开头的摘录始终按文本保存，不执行公式。每件输出仍采用exclusive create，防止覆盖已有文件。

`output_manifest.json`保留文件hash及程序输出记录。渲染器内部读回用于发现序列化异常，不代表Office渲染、页码验证或工程语义验证，也不是Agent额外执行格式/框架验收的指令。

## 生成独立示例

`tests/test_scheme_audit.py` 的 `fixture(directory)` 会写独立虚构来源并返回账本，供程序合成测试。虚构标准URL刻意使用`.invalid`，仅测试“作者已核验”标志的传播，绝不作为工程依据。不将这些数据拷贝到用户报告。
