# 从零新建字段表：数据与构建代码分开

本技能随包提供 `scripts/excel_build_workbook.py`，是减少重复代码生成的可选路径：已选 Excel 引擎、从零新建字段表格与基础样式时按收益选择。小表、已有 CSV / DataFrame 处理链直接写出；大表按资源采用流式方式，不为使用本脚本额外序列化。脚本使用普通工作簿内存模型，不是大数据导出优化工具；不用于编辑 / 另存已有表或模板。用户指定的样式、合并布局、富文本、图表等超出脚本能力时，使用能满足需求的现有路径，并复用已有数据。

先确定字段、分类口径、来源映射与用户要求的记录数，再按子表或记录组写成多个完整的 UTF-8 JSONL 文件。字段顺序稳定且能声明列类型时，可选紧凑记录以减少重复字段名；字段常变、类型混合或已有具名对象时沿用具名格式，不为切换格式重写。确实相同的批次、平台、日期等可放入公共默认值。长文本表可从每块约 20 条记录起步，按正文体量调整，不逐格拆调用，也不为多建文件而增加分块。

例如 `part-1.jsonl` 与 `part-2.jsonl` 分别包含：

```json
["001","标题含\"引号\"",12.5]
```

```json
["002","第一行\n第二行",0]
```

另写 `book.json`：`data_keys` 绑定输入数组，`columns` 决定输出字段和列序，文件路径相对配置所在目录；不在业务代码中手写位置下标。

```json
{"sheets":[{"name":"明细","data_keys":["id","note","amount"],"defaults":{"batch":"A"},"columns":[{"key":"id","type":"text","title":"编号","width":12,"align":"center"},{"key":"note","type":"text","title":"说明","width":40},{"key":"amount","type":"number","title":"金额","number_format":"0.00"},{"key":"batch","type":"text","title":"批次"}],"data_files":["part-1.jsonl","part-2.jsonl"],"expected_rows":2}]}
```

按主文档交付契约走在线分支且无需继续本地加工时，同次保存并导入：

```bash
python3 scripts/excel_build_workbook.py --spec ./book.json --output ./report.xlsx --publish-state ./publish.json --name "交付标题"
```

仅本地交付、禁止上传或仍需本地加工时，只构建：

```bash
python3 scripts/excel_build_workbook.py --spec ./book.json --output ./report.xlsx
```

省略发布参数时只构建，不上传、重算或渲染；在线交付任务在本地加工完成后接续导入。发布参数不与 `--overwrite` 共用；`built_and_imported` 只表示导入完成，`delivery.host_delivery.performed=false` 表示尚未交付。处理 `delivery.import.data.extra`、`delivery.compatibility.local_risks` 及剩余操作后，默认只将 `delivery.host_delivery.artifacts` 交给宿主产物交付工具（`present_files`，URL只填工具参数，回复正文只用产物名、不输出URL），不附带本地文件；仅命中主文档双交条件时追加本轮完整Excel，不以本地路径替掉在线条目。`delivery.source` 仅记录导入时本地中间文件，不含后续在线修改；工具缺失时按主文档降级。退出4时文件已保存，保留 `saved.output` 和回执，不重建；沿原请求用 `python3 scripts/excel_publish.py ./report.xlsx --state ./publish.json --name "交付标题"` 恢复已有状态，不换状态文件重导（仅当回执明确 `import_not_started` 且 `import_started=false` 并修改了输入文件时，保留旧回执、改用新 `--state` 重新发起）。

- 配置 `data_keys` 后，每行必须是等长数组，所有输出列须声明 `type`（`text` / `number` / `boolean` / `date` / `formula`）；缺值用 null 占位，不省略中间项。类型不符报错，不自动转换；同类型字段错位和业务语义仍需调用方保证。未配置时沿用具名对象，如 `{"id":"001","note":"说明","amount":12.5}`，可选声明列类型。`defaults` 只补缺省字段，显式 null / 0 / false / 空字符串均保留；绑定后须覆盖全部输出列；未映射输入字段报错。仅任务明确裁列时用子表的 `omit_keys` 列出不输出的字段，回执 `output_keys` / `omitted_keys` 列出映射结果，不为消除报错把遗漏字段全部加入裁列清单。
- 单元格保留 JSON 文本、数字、boolean、null；以 `=` 开头的文本不自动变公式，公式显式写 `{"formula":"=C2*2"}`，真日期写 `{"date":"2026-01-01"}`。不能经数值序列化与浮点表示精确保留的整数，以及当前编辑加载器不支持的 `_xHHHH_` 形态文本，在构建时定位报错；按业务语义选择文本或其它可保真路径，不自动舍入或删改原文。公式只写入不计算，需要计算值时再按 `references/guide-excel-calculation.md` 取值。外部文本放在数据文件中，不拼成 Python 字符串；程序生成 JSON 用标准库处理引号与换行。
- `expected_rows` 可声明用户要求或上游已确定的结果条数，不校验来源真实性或语义。确认筛选结果为空或只需表头时显式设为 `0`，允许 `data_files: []` 或空数据文件；未确认空结果时，空块仍报错，不能用 `0` 掩盖未生成的数据。JSON、字段、行宽或数量错误只修当前文件，已有输出不被覆盖。多个视图复用事实文件；概览计数从实际记录或回执 `sheets[].rows` 派生，不重复生成全量数据。
- 构建器一次设置表头居中与底边框、文本左对齐、数值右对齐、日期 / boolean 居中；公式按结果类型显示。可用列的 `align`（`left` / `center` / `right`）/ `width` / `number_format` 和子表的 `row_height` / `freeze_header` 配置；默认列宽 15、行高 30pt，不逐格估高、不设打印版式、不渲染。成功后不为确认这些默认样式另起回读和补刷；用户要求或已有具体异常时仅处理相关范围。
- 子表 `header_row` 默认1；前面留标题空间时直接设置该行号，数据从下一行开始，筛选和冻结自动跟随，不另改数据行偏移。
- 默认拒绝覆盖；仅重建本次生成的工作簿时加 `--overwrite`，不得用于用户原件或模板。完整工作簿先写临时文件，再原子发布并清理临时名称；默认不覆盖并发创建的同名文件。环境不支持安全发布时报告错误，不改为直接写最终路径。若导入路径被拒绝，按 `references/lark-sheets-workbook.md` 的实际错误恢复，不预先复制所有文件。

**截断后先修复当前块**：输出或工具参数已截断时，保留此前完整数据块与构建代码，只重写不完整的块并减小下一批体量。当前块是否完整不明时，仅查看该文件的大小、末尾或报错位置；空正文和“创建成功”回执不能证明所需内容已生成，不为此新增全表复验。

===== 全文完（共 46 行）=====
