# 原布局内的内容补丁与精确关联

仅原布局、样式不变且只补值 / 普通公式时使用。新增sheet、插删行列或调整样式转 `references/guide-data-processing.md` 的原簿处理路径，不继续配置补丁器；已有等价保真代码直接沿用。

需要读取源文件的已知离散格时，一次调用 `python3 scripts/excel_preview_rows.py ./before.xlsx --range '明细!B2:C2' --range '明细!B20:C20'`，每表一次扫描、返回原值与公式文本，不计算公式。只读工作簿的逐格 `ws[address]` 或逐批重启 `iter_rows` 会从头扫描；已有数据直接复用，补丁保存成功本身不触发新增抽查。该入口不提供完整样式/合并等对象信息，不用它判断源簿没有这些对象。

**已有布局的精确关联回填直接用同一编辑器**：以 `--lookup` 替代 `--changes`，声明实际数据区（不含表头）、目标列到来源列的键与结果映射。多附件时 `reference.file` 指定来源，省略则来源与目标在同一原簿；键保留类型与原文，不自动 trim 或猜别名。下例只补空格、保留原样式，明确例外来自用户或原资料，不由脚本推断：

```bash
cat > lookup.json <<'JSON'
{"reference":{"sheet":"来源","range":"A2:C50"},"target":{"sheet":"待填","range":"A2:C40"},"keys":{"A":"A"},"columns":{"B":"B","C":"C"},"mode":"unique","only_empty":true,"overrides":[{"key":["编号甲"],"values":{"B":0,"C":"按来源明确例外"}}]}
JSON
python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx --lookup ./lookup.json --scope '待填!B2:C40'
```

`mode=unique` 只接受唯一候选，歧义不取首条；`mode=all` 保留完整元组并按同一顺序换行对应，仅文本与空值适用。明确按整组结果去重时设 `distinct=true`，默认保留重复。需要覆盖已填目标时显式 `only_empty=false`；无匹配保留原格，`overrides` 按 `keys` 顺序提供完整键，明确例外优先于来源列值。多候选目标部分已填、超出单格容量或源格是公式/错误/富文本时拒绝本次写出，保留源文件；应按用户许可另处理完整候选与承载区，不改样式或裁剪来绕过。只有文本值/普通标量关联且结果不需动态联动时用此模式；公式关联、清洗/聚合、结构/样式修改沿对应路径。`status=unchanged` 表示没有可写项、没有新文件或上传；需要另存副本时直接复制原件。在线交付可同次追加后述发布参数。

**原件内容补丁保留布局与样式**：已选Excel引擎、仅修改原xlsx布局内单元格（含未定义的稀疏空格）的值 / 普通公式、且布局与样式不变时，按交付形态选择下方命令。`value`保留JSON类型，`formula`才写公式；编辑器随值重设单元格类型，不保留旧的共享字符串索引类型，不用手工替换XML值代替。源文件只读，output须为新文件。

```bash
cat > changes.json <<'JSON'
[{"sheet":"明细","cell":"A2","value":"00123"},{"sheet":"明细","cell":"D2","formula":"=B2*C2"}]
JSON
```

**本次补齐后直接在线交付**（按主文档交付契约走在线分支，已无其他本地加工）：使用下列完整命令一次完成编辑、所需取值与导入，不先用仅保存命令结束任务；不需要计算值时省略 `--read-range`。

```bash
python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx \
  --changes ./changes.json --scope '明细!A2' --scope '明细!D2' \
  --publish-state ./publish.json --name "交付标题" --read-range '明细!D2'
```

**仅本地交付、禁止上传，或还要继续本地加工**：只保存，不上传。

```bash
python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx \
  --changes ./changes.json --scope '明细!A2' --scope '明细!D2'
```

大量翻译或分类结果按原表坐标分块落盘，`--changes` 可重复：`.json` 使用编辑对象数组，`.jsonl` 每行一个完整编辑对象，跨块不重复目标格。已有 JSON 数组直接复用，不为分块重写。全部块沿同一原件一次编辑、保存，不按块反复加载工作簿；合计最多20万项，仍受原布局与内存限制，在线表仍用原CLI批量写入，不为此导出。

```bash
python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx \
  --changes ./part-1.jsonl --changes ./part-2.jsonl --scope '明细!D2:D200'
```

每项保留 `sheet` / `cell` 与 `value`、`formula` 或 `extract`，JSONL中的换行由JSON转义。非法JSON会指出文件和行号；空块、重复文件/目标格或越出授权范围不生成输出。只修未完成块，已有块原样复用；需要新增翻译列时先用结构编辑路径，不用内容补丁器扩大布局。

**本地补公式后需要指定计算值**：同次传全部区域，写入完成后只重算一次副本并返回值，不导入、不另用calculator或Python复写公式求值；无需计算值时沿用上面的仅保存路径。

```bash
python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx \
  --changes ./changes.json --scope '明细!A2' --scope '明细!D2' \
  --read-range '明细!D2' --read-range '汇总!B2:B4'
```

本地取值返回 `saved` 保存回执和 `calculation` 重算回执；`status=calculated` 表示所需值已返回，公式错误保留在 `ranges[].error_cells`，不是业务正确性判定。退出4且 `status=calculation_incomplete` 时文件已保存或原件无变更，只恢复取值、不重做编辑；重算成功但范围读取失败时用回执中的计算副本读取，不重新重算。缺少引擎仍按原交付契约，不下载安装；计算副本不替代交付件。`status=unchanged` 的原件需要取值时同样不额外复制或上传。

在线分支的 `saved` 返回保存回执，`delivery.calculation.ranges` 返回所需值，`delivery.import` 保留导入回执及兼容性信息；按该回执完成剩余在线操作并交付。标题随导入设置。退出3表示本次编辑未生成新文件；退出4表示文件已保存但后续阶段未完成，保留 `saved.output` 与状态文件，按 `delivery` 恢复，不重做编辑；已有导入任务用 `excel_publish.py` 的同一状态文件恢复。

原文片段提取可把 `value` 换成 `"extract":{"cell":"C2","start":0,"end":4}`：从同一子表、同行源格按0起的Unicode字符位置截取（不含end），保留原标点与空白；非法区间不写出，目标仍受 `--scope` 和原样式保护。偏移来自原字符串上的匹配位置，不先 `strip` / 替换再计数；同一次编辑全部基于改前原值，不逐格重载或使用先前写入后的文本。多片段、跨行与语义改写沿用对应路径。在线写入可在现有循环中用 `from scripts.sheet_data import extract_span`、`value = extract_span(source_text, start, end)` 后按原CLI路径提交，不为此导出或重导。

脚本局部替换目标内容，传统批注及其VML原样保留；支持原布局内稀疏空格，继承无冲突的行/列默认样式，不扩大行列范围。清除全簿公式旧缓存并标记打开或导入时计算，避免依赖格沿用旧结果；`formula_cache` 描述文件缓存状态，`calculated_values=not_requested` 表示本地保存未请求取值，不代表还欠一轮验算。缺省样式提示不阻止内容补丁；默认样式冲突、控件VML、不支持的格/结构及其他兼容性警告仍拒绝写入。Data Table 缺少 `ref` 时无法确定安全编辑范围，明确拒绝写入并保留原件；只读范围仍可读取其他单元格。不适用于在线编辑、样式 / 结构调整及特殊公式对象；拒绝时保留原件与编辑规格，按回执 `action` 选择支持所需内容的已授权引擎，无可用能力则说明未完成部分，不删除对象、改脚本或另写ZIP/XML补丁绕过。需存回原件时保留改前备份后按环境保存规则替换。

已有产物的独立取值与重算恢复读 `references/guide-excel-calculation.md`；仅保存或上传不加重算。

===== 全文完（共 68 行）=====
