# 数据处理：语义、字段映射与分块写入

本参考展开两套引擎的语义/来源、字段映射和分块写入。需处理语义/来源歧义、匹配冲突、异构字段映射或模型分块写入时读取；规则与实现已明确则复用现有链路，不追加阅读或取数，也不为使用下述模块序列化或重建工作簿。

## 语义与来源

按给定定义、完整记录和目标字段处理，保留原文及来源映射；不为说明来源占用原备注、添加合计或改换字段用途，用户明确要求时按指定位置处理。

- **清理/提取**：只改指定字符和位置；忽略空白、标点不等于删除括号内的字母或数字，不把业务标识当标签整段删，写回标识符与提取片段严格保留原串的前导非数字字符（如 `/`、`-`、`+`、`0`）及原文内部空格（禁止 `lstrip` 符号或用 `re.sub(r'\s+', '', ...)` 破坏原文）。用户要求逐字匹配时不自动 trim 或改换行。片段从原串截取（`scripts.sheet_data.extract_span` 或编辑器的 `extract`），不从归一化文本取；未限数量则列全，无匹配按约定保留原格或留空，示例不是白名单，跨列取材须获允许。正则匹配对象与文本分开，不把 `.findall()` 返回的字符串当作有 `.end()` 的匹配对象；指定公式提取时，将片段位置写成引用同行源格的 `MID` 等公式，不直接回填常量。
- **匹配**：比较键另存，保留版本/规格/数字/日期；精确同名命中优先于近似/带修饰变体及表内历史参考列；别名只用用户或来源给定的关系，不因名称相似跨版本填值。别名只用于定位，写回来源完整字段，不裁成命中的片段或首个别名；身份冲突不合并、多候选不取首条，无匹配按约定保留原格或留空。来源缺失不靠其他同名记录补齐，除非用户允许跨来源继承。去重作用于完整候选元组，单格放不下不写成无匹配。归类使用实体本质与用途，不以名称中某个关键词代替全部条件。
- **汇总/排序**：条件、时间对应和分母按任务；用户要求纠错或来源提供明确依据时，按相应规则修正日期并保留来源映射，否则保留原日期，推测修复另列、不替换原口径结果。分组字段缺失不删除整条记录，只影响依赖该字段的计算；未要求剔除的有效 0、负数和缺日期的业务记录保留；有效组合汇总为 0 就写 0，无来源或未知值不补 0，合并从属格留空。多表数量/增减比较默认先按完整业务键分别聚合再做全外连接（避免多对多膨胀且不丢单边新增/减少）；仅当明确只比共同对象或以基准表为准时改用交集/左连接，逐笔核对保留明细。排序按指定键与方向移动完整记录；要求同实体连续时先用归一化键归组（原文本不变），再排组序与组内级别或时间，名称变体、原行块位置不拆开同一组；等级或层级排序优先采用用户或来源给定的顺序、编码或映射，仅在已确认按同一等级体系名称做文本匹配时先匹配带限定/修饰词的完整称谓再匹配主词（避免被主词截断误归类），无法确定相对顺序的条目保留原相对顺序并标注。起止含完整日期时，按真实时间戳与指定方向求差并保留整日跨度；仅无日期的纯时刻按明确跨日规则确定归属，仅在任务明确要求最近时刻差时使用单日最小有向差。多序列时间对齐在指定基准日历时默认以该基准日历为左连接主轴（不以交集裁掉基准有效日期，不越界外推基准末日之后的日期）；未指定基准的成对统计按共同有效配对取样；周期降频在期末快照或存量口径下取各期最后有效观测，期间均值、合计或累计变化按指标定义聚合；统计建模样本集按模型必需变量（含处理或政策期标识）统一确定。比较键不改原文。
- **翻译/改写**：保留原行键、术语、标签/链接/占位符、分段及数字符号；翻译保留否定、程度与立场，不顺带摘要或弱化表达，改写按用户要求。已是目标语言且未要求改写的正文保留原文，新译文列按原文填入；其余完整翻译，不以局部词典替代。原文/语言/术语/语境一致才复用；按文本写，不把 `=` 开头当公式、不顺带改表名。文本补全或改写忠于给定与表内事实，不扩写未提供职责或背景；数据迁入已有目标列时对齐该列既有前缀与命名规范。翻译/总结/改写不套原文片段限制。
- **事实与期间**：取数绑定来源、单位、期间及实绩/预计状态，期间累计不替代全年预计；缺失事实留空说明。能从输入判定或推导的内容直接使用，不再搜索；外部同名指标不替换用户指定的计算口径。同源同期外部缺口合并查询并复用。

## 分块生成保留完整记录

模型直接生成大量记录时，数据与构建代码分开，完整记录保留原行键/目标坐标，不按返回顺序猜行号；原布局编辑可重复 `--changes` 传JSON/JSONL块，一次保存，见 `references/guide-excel-content-edit.md`。从零新建字段表见 `references/guide-excel-build.md`；小表、已有处理链不额外转格式。截断或参数/正文缺失只缩小并恢复未完成块，不把局部成功算整批完成。

## 复用处理链与字段映射

按指定键、时间轴和字段形成一次结果，报表、图表与结论共用；耗时拟合或重采样保存结果及参数，未变时不为读另一段日志或改排版重跑。增减方向、百分点/百分比和排名由同一结果派生，不独立手写。新增区表头、值、公式和格式共用字段映射，新数值列不继承遗留日期格式，原格只补内容保留样式。

原簿新增结果页或调整结构时直接使用下面的保真加载对象，不选择仅内容补丁器；普通内容补丁按 `references/guide-excel-content-edit.md`，在线表仍走原CLI。异构合并或完整候选需要模块时再接 `MappedTable` / `UniqueLookup`，已有等价实现直接复用。

以下 `scripts.*` 来自已加载的技能包；自写脚本在业务目录运行时，`skill_file` 取实际 `SKILL.md` 的绝对路径，把其父目录加入模块搜索路径，不切换工作目录或安装同名包：

```python
from pathlib import Path
import sys

sys.path.insert(0, str(Path(skill_file).resolve().parent))
from scripts.excel_load_workbook import load_workbook
```

明确要求改子表名时，单元格公式、定义名称和图表数据源等引用随同更新，不能只改 `worksheet.title` 或对整包文本替换旧名称。跨文件复制子表时先确定每张表的获选版本，仅复制获选表并维护公式、样式与对象依赖；同名覆盖规则不等于允许删其他历史表，无法保真的对象不转成普通值。

### 数值样本直接在取数时形成

先按完整表头确定指标列和数据起止行，排除表头与汇总后再解析；纯数字表头也不能靠数值解析器识别。随包 `exact_number(value)` 返回有限实数标量的 `Decimal`，包含NumPy整型与浮点型，默认不转换文本。字段允许文本型数值时显式传 `parse_text=True`，只接受完整十进制或科学计数字面量，保留0与源值的十进制表示；日期、布尔、限值、区间、含单位/百分号/千分符的文本及错误值返回 `None`。单位、比例及特殊缺失口径由任务处理，不抽取文本中的数字或默认填0。

```python
from decimal import Decimal
from scripts.sheet_data import exact_number

total = Decimal(0)
count = 0
for source_value in source_values:
    number = exact_number(source_value, parse_text=True)
    if number is not None:
        total += number
        count += 1
mean = total / count if count else None
```

`source_values` 是已有处理链中已定位的同一指标观测值，不额外读表；仅在需要该统计量时使用。`None` 不表示零，不能用真值判断过滤有效0。返回值不含新增舍入；需要更高运算精度时在原计算上下文设置，不能用该函数恢复源数据已丢失的精度。需联动的结果仍按原表格引擎写引用数据区的公式，不以Python均值替代公式。

### 按语义直接写值或公式

随包 `write_cell_value(cell, value)` 可接已加载工作簿的原写入循环，不另读、重建或保存。普通字符串按文本写入，包括以 `=` 开头的说明和字面 `#N/A`；公式显式用 `{"formula":"=B2*C2"}`，不会自动识别或计算。数字、布尔、空值保持类型，已有样式保留；日期落到 `General` 格时使用库的日期格式，否则沿用原格式。源格本来是公式且需保留联动时传公式对象，不把来源公式当说明文本。仅补原件内容仍优先用 `references/guide-excel-content-edit.md` 的补丁路径，不为调用此函数切换引擎。

```python
from scripts.sheet_data import write_cell_value

for address, translated_text in translated_cells:
    write_cell_value(worksheet[address], translated_text)
```

`translated_cells` 保留已授权目标格与最终译文的对应，其他格和子表名不动。函数在赋值时拒绝超长或不可保真的文本，不裁剪、删字符或追加引号改原值；不把说明文字送入 `formula`。

### 原文提取沿原串坐标写入

已按任务含义选定提取规则时，在原串上匹配并直接切片；同一遍读取同时保留行号和原值，不先清洗再推算偏移。下面的 `extraction_pattern` 是已确定的带 `result` 命名组的正则，`source_records` 为已有的 `(原行号, 原始文本)` 迭代器：

```python
from scripts.sheet_data import extract_span, write_cell_value

for row_number, source_text in source_records:
    match = extraction_pattern.search(source_text) if isinstance(source_text, str) else None
    if match is not None:
        start, end = match.span("result")
        if 0 <= start < end:
            write_cell_value(worksheet.cell(row_number, target_column), extract_span(source_text, start, end))
```

未匹配或空片段保留目标原值，明确要求清空时才写 `None`；数值、公式与错误来源不转成文本猜提取。仅适用于原文片段回填，不代替语义改写；要求公式提取时写引用源格的公式。在线编辑复用同样的原行号与切片值，仍走原CLI写入，不为调用模块导出表格。

### 后继日期先在完整日历上配对，再筛选观测

任务指定下一期/下一交易日时，按该基准的完整有序日历生成相邻对应，再关联观测和条件；不在筛选或删缺失后的日期序列上取下一条。`successor_pairs(records)` 单次迭代、只保留相邻项，最后一项仍返回，其后继为 `None`；不排序、推断交易日或补值。下面的 `trading_days` 是已有处理链中按任务确定的完整交易日序列，`daily_values` 是同一链取得的逐日观测：

```python
from scripts.sheet_data import successor_pairs

for day, next_day in successor_pairs(trading_days):
    current = daily_values.get(day)
    following = daily_values.get(next_day) if next_day is not None else None
    if current is not None:
        consume_observation(day, next_day, current, following)
```

`consume_observation` 执行本题已定义的联合条件、分母与指标；不同条件不拆成各自的结果代替联合结果。后继观测缺失时保留原后继日期，按允许的补值/缺失规则处理，不改取更晚的有值日期；终点外数据仅在任务允许时读取，不自行延长统计区间。该迭代器不计算概率，不改变原数据；不为使用它重读已有日历或观测。

### 在现有处理循环中复用字段映射与匹配

随包模块 `scripts/sheet_data.py` 不打开或重建工作簿，可直接接已有行迭代器；单来源新建结果区也可用 `MappedTable.write_to` 同时写表头与记录。多源表头不同时，先按完整表头与源列位置消除同名歧义，再用 `MappedTable` 生成字段并集。每个结果区共用一个起始列和字段列映射，表头、数据、公式引用与格式都从该映射取列位；留白列不能只偏移表头。示例的 `result_ws` 与 `target_cell` 是现有处理链中已定位的结果区，不另建工作簿；在线路径把同序行提交给原 CLI 写入操作。

```python
from scripts.sheet_data import MappedTable, UniqueLookup, write_cell_value

table = MappedTable([
    {"fields": ["编号", "数量"], "rows": iter([["001", 2]])},
    {"fields": ["编号", "数量", "说明"], "rows": iter([["002", 0, "待处理"]])},
])
table.write_to(result_ws, header_row=2, start_column=2, number_formats={"数量": "0"})

lookup = UniqueLookup([{"编号": "001", "版本": "A", "数量": 2}], ["编号", "版本"])
match = lookup.find({"编号": "001", "版本": "A"})
if match.status == "unique":
    write_cell_value(target_cell, match.value("数量"), number_format="0")
```

上例在新结果区同次绑定数值字段格式，覆盖遗留日期/百分比格式，仅修改显式字段的数据格，不改表头或其他区域。均值、计数、百分比和日期各用自身语义格式；空值不代表格子无样式，不从格式索引或邻格猜结果类型。仅补原格内容且要求保留格式时不套用新区域规则。单格可用 `write_cell_value(cell, value, number_format="[h]:mm:ss")` 指定格式，日期/时长按最终生效格式处理，不先按旧格式写值再覆盖。

需要保存并重开后继续按类型精确匹配的身份列，给 `write_to` 显式传 `key_fields=[字段名]`；无法保留数值键类型时返回坐标错误，由调用方选择可区分的文本编码，不自动归一化。普通金额列仍按数值写入。最终生效的日期、时间或时长格式会改变数值回读类型时拒绝写入；按任务授权显式指定数值格式，不自动改格式。

`MappedTable` 单次消费各源迭代器，不保留全量行；`fields` 与每行等长，`rename` 对齐名称，默认保留字段并集，`output_fields` 定列序，明确裁列才用源的 `omit`。缺字段补 `None`，不改合法0或空文本。`write_to` 用同一列序写表头，数据自动从下一行起，`start_column` 默认1；追加已有明细用下方 `write_rows` 按目标列写入，不重复表头、不用另一段固定行号裁切源迭代器。字符串按文本写入，公式显式用 `{"formula":"=B3*C3"}`。已有等价映射直接复用，不另读数据。`UniqueLookup` 用完整身份键建索引；空键不匹配、多候选不自动合并，仅 `unique` 提供单值，其他状态按约定保留目标或说明，不取 `candidates[0]`。大参考表沿用数据库等可容纳路径。

已有模板的目标列不连续时，`write_rows` 按字段名称写入已授权的新增明细区，不把紧凑源数组依次塞入相邻列。`target_columns` 来自目标完整表头，将每个 `table.fields` 字段映射到不同的1起列号；缺字段、重用目标列或越界在消费源行前报错，不自动省略或移位。预置公式列与不修改的原备注不放入映射。下例沿用已加载的 `table` 与目标 `worksheet`，不另读表、不重复表头或追加合计；已有区域补空仍按原补值范围处理，不用此例覆盖原值。

```python
written_rows = table.write_rows(worksheet, start_row=start_row, column_map=target_columns)
next_row = start_row + written_rows
```

源迭代器直接覆盖已确定数据区，保留末条、合法0与合并从属行；仅按任务排除表头、汇总或整行空白，不因日期/部分字段为空而删除有其他业务内容的记录。写入行号由实际消费的记录推进，不另手列源行号或按预估条数截短；源合并区的跨行总量仍按来源粒度承载，不拆成每行重复数量。

尚未建立源迭代器时，直接在当前加载对象上读取已确定的数据区；下例源字段从A列开始，`source_end_row` 包含最后一条记录，源/目标字段与目标列映射来自完整表头：

```python
source_rows = source_worksheet.iter_rows(min_row=source_start_row, max_row=source_end_row,
                                        min_col=1, max_col=len(source_fields), values_only=True)
records = (row for row in source_rows if any(value is not None and value != "" for value in row))
table = MappedTable([{"fields": source_fields, "rows": records}], output_fields=target_fields)
written_rows = table.write_rows(worksheet, start_row=start_row, column_map=target_columns)
next_row = start_row + written_rows
```

本例仅搬原始标量且允许排除整行空白；不按真值过滤0/False。源公式、合并总量或结构需迁移时按相应引擎维护引用和范围，不以本例重建对象；已有源迭代器沿用，不为此再读取一次。

**要求保留全部匹配时，按完整候选元组投影**，不按列各自去重；唯一匹配任务仍用上面的 `value`，不因有候选就猜配。`project(fields, distinct=True)` 仅按所选字段整个元组去重，保留首次顺序、类型及原文；默认不去重，行号参与匹配或写回时一起投影。下例仅适用于明确要求按完整元组去重；需保留源记录重复次数时省略 `distinct=True`，不在拼接后再次拆分去重。无匹配时保留目标原值，按任务要求记录未匹配；有匹配时才拼接，同一元组的各列一并写入，放不下的完整元组返回 `overflow`：

```python
from scripts.sheet_data import write_cell_value

match = lookup.find(target_record)
fields = ["名称", "类型", "来源"]
if match.status != "missing":
    packed = match.text_columns(fields, distinct=True)
    if packed["inline_rows"] > 0:
        for cell, value in zip(target_cells, packed["columns"]):
            write_cell_value(cell, value)
    for candidate in packed["overflow"]:
        overflow_rows.append({"源行": target_row, **candidate})
```

`target_cells` 与 `fields` 必须一一对应；默认分隔符为换行，文本含换行时原样保留，不把拼接串再解析为候选记录。只接受文本 / `None`（显示为空串），数值日期需先按任务明确格式化。默认按32767个UTF-16单元限制输出，不裁原文；`overflow_rows` 要在用户允许的明细区域完整写出并与源行关联，必要时给目标格可定位提示。用户不允许增加承载区域时说明容量限制，不丢弃溢出或擅自插行；有匹配但 `inline_rows=0` 时保留目标原值，完整候选走溢出承载，不以空串覆盖或将旧值称为本次结果。只有 `match.status == "missing"` 才按未命中处理。批量选行着色直接使用 `project` 返回的行号，金额累加/扣减仍按用户规则另算，不因有多候选就取首条或重复扣款。

### 派生结果在原簿追加，分析子集单独取数

已确认需要保留原簿并新增结果页时，复用 `references/guide-execution-flow.md`「按当前操作一次读取所需结构和内容」的保真加载对象，再调用 `create_sheet`，不从空 `Workbook()` 重建输入页。结果名称已存在时按用户授权另名或更新指定区域，不自动删掉同名页。复杂或不支持的对象仍按原加载边界选择引擎；下例不增加库的保真能力：

```python
from scripts.excel_load_workbook import load_workbook
from scripts.sheet_data import MappedTable

workbook = load_workbook(source_path)
try:
    if result_name in workbook.sheetnames:
        raise ValueError("结果页已存在，请按用户授权选择名称或更新范围")
    result_sheet = workbook.create_sheet(result_name)
    MappedTable([{"fields": result_fields, "rows": result_rows}]).write_to(result_sheet, header_row=1)
    workbook.save(output_path)
finally:
    workbook.close()
```

例子适用于单行字段表，复杂结果布局按需求写入同一原簿；`result_rows` 的公式用 `{"formula":"=B2*C2"}` 表示，普通字符串保持文本。`source_path`、`output_path` 按环境保存规则绑定，另存时不覆盖原件。总体记录默认保留，仅用户指定筛选时先按原条件形成 `source`；各指标只取自己的有效子集，例如：

```python
dataset = source.copy()
metric_sample = dataset.loc[dataset[metric_field].notna(), [group_field, metric_field]].copy()
```

缺失只影响依赖该字段的指标，不因分组字段或日期缺失过滤整条业务记录；分组缺失保留为未分类组，使用 pandas 时按 `metric_sample.groupby(group_field, dropna=False)` 分组。只有任务要求完整案例时，才为相应模型单独使用 `dataset.loc[:, model_fields].dropna()`。0、False及负数不作为缺失；多指标不共享“所有指标均非空”的筛选。联合条件保持原 AND/OR 关系，分母与时间对应随该条件取数，不以分别统计代替联合结果；不为凑样本或处理报错回写主数据集。

### 公式、日期换算与统计口径

以下通用规则直接沿用现有公式或统计引擎落实，不新增专用包装脚本：

- **联动公式与查找**：条件汇总（`SUMIFS`/`COUNTIFS`）避免空条件格误匹配源表空行，含通配符 `*?~` 的精确文本键先转义；唯一查找遇到重复键应显式暴露错误而非静默取首条；除法/环比显式处理空输入与零分母，不用外层 `IFERROR` 吞掉其他错误；飞书在线交付使用显式 A1 范围，不送入 Excel 表结构化引用。
- **日期时间与单位换算**：满岁/满期计算按统计日与适用的周年规则判定（遇纪念日未到扣 1 年），特殊日期（如闰日）在非闰年的判定日沿用用户、制度或模板约定，未约定且影响结果时注明所用假设；区分日历相邻期与前一次有效观测（前者按完整有序日历取相邻项、不越过缺值期，后者按对象在允许回溯范围内向前取最近非空记录并保留原观测期）；跨日时差保留完整日期，时间窗口（含跨日/跨午夜时段）起止端点按任务约定确定，连续互斥分段保证边界只归属一段（未约定时采用左闭右开并注明口径），仅独立时段具闭区间语义时才含两端；单位与汇率按明确标价方向和对应日期显式乘除，不联网、不推交叉汇率、不把无效文本补 0。
- **统计与回归分析**：缺失筛选与模型完整样本分离，不回写主数据集；清洗与模型沿用同一缺失口径（含 `NaN`/`NaT`/`NA` 及显式声明的缺失哨兵），不静默删变量凑秩或用缺失哨兵直接拟合；经典 OLS、PCA、非参数检验、卡方与多检验校正（覆盖完整同族）均保留原始精度，未指定固定小数位时极小 p 值用科学计数法呈现，用户明确指定固定 N 位小数时按对应补零小数格式呈现（不改科学计数法）。

===== 全文完（共 204 行）=====
