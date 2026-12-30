# Lark Sheet Workbook

## Sheet 结构变更保守化（编辑类任务必做）

`+sheet-create`/`delete`/`rename`/`move`/`copy`/`hide`/`unhide`/`set-tab-color` 改变物理结构，执行前必守：
1. **未明示禁止删/改名/隐藏/移动已有 Sheet**：承载大块中间结果可新建 Sheet，否则优先在原表右侧加列。
2. **操作前先 `+workbook-info` 列清单**（所有 Sheet 名、可见性、行列数），禁跳过清单直接操作；指定新表名显式传 `--title`。
3. **删除/重命名前向用户确认**影响范围（“将删除/改名 X，影响 Y 个引用”）；多动作按顺序逐次调用。

## 使用场景与定位规则

工作簿与子表管理 shortcut：
- **只读探查**：`+workbook-info`（子表列表/行列数/合并与对象计数；已交付表格回复用产物名不追加 URL；引用他表保留 `citations` 原始 URL 并紧随标注 `<RichMediaReference>["url"]</RichMediaReference>`；返回 `warning_message` 含失效 `sheet_id` 时去 `--sheet-ids` 全量重查）、`+sheet-list`（仅子表元数据）、`+revision-get`（当前版本号锚点）、`+font-list --output-path ./fonts.json`（先按名称、`localized_names` 或 `aliases` 匹配目标样式，再取 `styles[].write_value` 写入 `font_family`，原名一致时原样保留含中文；候选有歧义先询问，未命中/失败只说明未确认不断言不支持；字体 warning 如实告知，不拒写/重试/擅替字体）。
- **新建/导入/导出**：`+workbook-create`（内存数据建新表，`--values`/`--sheets` 互斥）、`+workbook-import`（本地 `.xlsx`/`.xls`/`.csv` 导入新表）、`+workbook-export`（导出 `.xlsx` 整簿或单表 `.csv`）。
- **子表结构与网格线**：`+sheet-create`/`delete`/`rename`/`move`/`copy`/`hide`/`unhide`/`set-tab-color`、`+sheet-show-gridline`/`+sheet-hide-gridline`。
- **定位规则**：URL/token 取自用户输入或本次回执，`sheet_id` 取自 `+workbook-info`（禁示例地址或猜 `Sheet1`/按 `index` 猜）。未点名网格目标仅从 `resource_type=sheet && is_hidden=false` 选，唯一才自动用，多候选按表名/表头匹配，仍不唯一则询问；显式点名 hidden sheet 可操作；`bitable` / `#UNSUPPORTED_TYPE` 走对应产品 API。

## Flags

### `+workbook-info` — _无 sheet 定位（仅 URL/token）（无专有 flag）_

### `+comments-list`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--cell` | string | optional | 只读此 A1 单元格的评论（如 A2）；须通过 --sheet-id、--sheet-name 或 URL sheet 参数指定子表，不支持区域或子表前缀 |
| `--solved-status` | string | optional | 按 Drive 评论状态筛选：false 未解决（默认），true 已解决，all 全部（可选值：`all` / `false` / `true`） |

### `+sheet-list` — _无 sheet 定位（仅 URL/token）（无专有 flag）_

### `+revision-get` — _无 sheet 定位（仅 URL/token）（无专有 flag）_

### `+sheet-create`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新工作表名称 |
| `--index` | int | optional | 插入位置（0-based）；省略时附加到末尾 |
| `--row-count` | int | optional | 初始行数（默认 200，上限 50000） |
| `--col-count` | int | optional | 初始列数（默认 20，上限 200） |
| `--type` | string | optional | 新子表类型：sheet（电子表格）；默认 sheet（可选值：`sheet`） |

### `+sheet-delete`（high-risk） — _仅公共四件套（无专有 flag）_

### `+sheet-rename`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新名称 |

### `+sheet-move`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--index` | int | required | 目标位置（0-based） |
| `--source-index` | int | optional | 源位置（0-based）；standalone 调用时可选，未传时由 CLI runtime 根据 `--sheet-id` / `--sheet-name` 当前在工作簿中的 index 自动派生。但在 `+batch-update` 内不可省（须显式传）——batch 中途无法发起结构查询自动派生 |

### `+sheet-copy`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | optional | 副本名称；省略时由服务端生成 |
| `--index` | int | optional | 副本最终位置（0-based）；省略时副本紧跟源表 |

### `+sheet-hide` — _仅公共四件套（无专有 flag）_

### `+sheet-unhide` — _仅公共四件套（无专有 flag）_

### `+sheet-set-tab-color`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--color` | string | required | Hex 色值如 `#FF0000`，传空 `""` 清除 |

### `+sheet-hide-gridline` — _仅公共四件套（无专有 flag）_

### `+sheet-show-gridline` — _仅公共四件套（无专有 flag）_

### `+workbook-create`

_无公共定位_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新 spreadsheet 标题 |
| `--folder-token` | string | optional | 目标文件夹 token；省略时放在云空间根目录 |
| `--values` | json-arr(@/-) | optional | untyped 初始数据，一个 JSON 二维数组（表头并入第一行）：`[["列A","列B"],["alice",95]]`；值原样写入、类型由飞书自动识别（日期 / 数字会落成文本，需类型保真改用 --sheets），走与 --sheets 相同的分批 `+cells-set`；配 --styles 控制格式/颜色/合并/行列尺寸 |
| `--sheets` | json(@/-) | optional | 建表后写入的 typed 表格协议 JSON（同 +table-put）：顶层 `{"sheets":[...]}`，每个数组项是一张子表 `{name, start_cell?, mode?, header?, allow_overwrite?, columns:["colA","colB",...], data:[[...]], dtypes?:{colA:pandasDtype, ...}, formats?:{colA:numberFormat, ...}}` —— `name` 与外层 `sheets` 数组都不可省。Agents 用 `scripts/lark_sheets_df.py` 的 `df_to_sheet(df, name)` 把 DataFrame 转成一项再包 `{"sheets":[...]}`。与 --values 互斥；新表默认子表复用为第一个子表，日期/数字类型保真。 |
| `--styles` | json(@/-) | optional | 建表时同时写入的视觉处理操作 JSON：顶层 `{styles:[...]}`，每项对应一个目标子表、含 `name`，并至少给 `cell_styles` / `row_sizes` / `col_sizes` / `cell_merges` 之一。`cell_styles` 用 A1 单元格 range + 扁平样式字段（字段同 +cells-set-style，含 number_format / 颜色 / 对齐 / border_styles）；row/col sizes 用行/列范围 + type/size；merges 用单元格 range + 可选 merge_type。与 --sheets 搭配时 styles 数组长度/顺序/name 必须与 --sheets.sheets 对应；与 --values 搭配时只给一个 styles 项（其 name 忽略）。完整 cell_styles 字段结构跑 `+workbook-create --print-schema --flag-name styles`。 |

### `+workbook-export`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--file-extension` | string | optional | 导出文件格式；`csv` 模式必须配 `--sheet-id`（可选值：`xlsx` / `csv`）（默认 `xlsx`） |
| `--sheet-id` | string | optional | 仅 csv 模式必填：指定要导出哪张 sheet 为 CSV。这是 `+workbook-export` 专有 flag，与公共四件套的 sheet 定位无关（本 shortcut 不接受公共 sheet 定位） |
| `--output-path` | string | optional | 本地保存路径；省略时**只触发并轮询导出任务、不下载文件**（返回 file_token / status，便于稍后续传）。要落盘传具体路径（如 `./out.xlsx`）或目录（如 `.`，服务端给的文件名落在该目录下）。注意：对应的 `lark-cli drive +export --doc-type sheet` 走 `--output-dir` / `--file-name` / `--overwrite` 三 flag 且默认下载到当前目录——本 wrapper 把它们合成单一 `--output-path` 简化常见用例，但默认不下载，需要的话也可改用 `drive +export`。 |

### `+workbook-import`

_无公共定位 · 无 `--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--file` | string | required | 本地文件路径（.xlsx / .xls / .csv） |
| `--folder-token` | string | optional | 目标文件夹 token；省略则导入到云空间根目录 |
| `--name` | string | optional | 导入后表格名称；省略则用本地文件名（去掉扩展名） |

### `+font-list`

_无 sheet 定位（仅 URL/token） · 无 `--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--output-path` | string | required | 字体目录 JSON 文件路径；stdout 只返回保存回执 |

## Schemas

> 顶层字段速查；深层见示例或 `--print-schema`。

### `+workbook-create` `--sheets`

_一个或多个子表的 typed 数据，每个数组元素写入一张子表；支持多 DataFrame → 多子表一次写入_

**数组项**（类型 object）：
- `name` (string) — 目标子表名
- `start_cell` (string?) — 写入起点单元格（A1 记法，如 "B2"），默认 "A1"
- `mode` (enum?) — overwrite（默认）：从 start_cell 起写「表头 + 数据」块；append：把数据追加到子表已有数据下方（默认不重复表头） [overwrite / append]
- `header` (boolean?) — 是否写一行列名表头
- `allow_overwrite` (boolean?) — 为 false 时，若写入会落在非空单元格则拒写以保护原数据（返回 partial_success）
- `columns` (array<string>) — 列名字符串数组，顺序与 `data` 中每行取值一一对应
- `data` (array<array<string|number|boolean|null>>) — 数据行；每行数组可短于 `columns` 数，未提供的位置保留原内容
- `dtypes` (object?) — 可选
- `formats` (object?) — 可选

### `+workbook-create` `--styles`


**数组项**（类型 object）：
- `cell_merges` (array<object>?) — 单元格合并操作数组；range 使用 A1 单元格范围，merge_type 默认 all each: { merge_type?: enum, range: string }
- `cell_styles` (array<object>?) — 单元格样式操作数组；每项用 A1 单元格 range 指定范围，字段名与 +cells-set-style 对齐 each: { background_color?: string, border?: object, border_styles?: object, fill_pattern_color?: string, fill_pattern_type?: enum, …共 16 项 }
- `col_sizes` (array<object>?) — 列宽操作数组；range 使用列范围如 A:C，给 size（px）即像素列宽（type 可省略）；type 为 standard 时不带 size each: { range: string, size?: number, type?: enum }
- `freeze` (object?) — 冻结行列：rows = 冻结前 N 行，cols = 冻结前 N 列（0 或省略 = 该维度不冻结） { cols?: integer, rows?: integer }
- `name` (string) — 子表名
- `row_sizes` (array<object>?) — 行高操作数组；range 使用行范围如 1:3，给 size（px）即像素行高（type 可省略）；type 为 standard/auto 时不带 size each: { range: string, size?: number, type?: enum }

## Examples

### `+workbook-info` & `resource_type`

返回 `sheets[]`：`sheet_id`/`title`（旧 payload 用 `sheet_name`，优先取 `title` 回退 `sheet_name`）/`index`/`resource_type`/`row_count`/`column_count`/`is_hidden` 及 `merged_cells_count`/`chart_count`/`pivot_table_count`/`float_image_count`（无 `frozen_*`，冻结查 `+sheet-info`）。
- `resource_type`：`sheet`（普通网格）、`bitable`（内嵌多维表格，附 `bitable_app_token` + `bitable_table_id`，须改走 `lark-cli base +record-list --base-token ... --table-id ...`，禁走 sheets 网格命令）、`#UNSUPPORTED_TYPE`（非网格子表无行列/对象计数字段，但 `+sheet-rename`/`move`/`delete`/`hide` 等 tab 管理均合法）。

### `+workbook-create`（内存数据建新表）

⚠️ **`--title` 必填**（云空间文件名，与 `--sheets` 内的子表 `name` 是两回事）；`--values`（untyped 二维数组）与 `--sheets`（typed 协议，同 `+table-put`，复用默认子表不留空 `Sheet1`，DataFrame 用 `scripts/lark_sheets_df.py` 的 `df_to_sheet`）互斥；可配 `--styles`（`{"styles":[{"name":...,"cell_styles":[...],"cell_merges":[...],"row_sizes":[...],"col_sizes":[...]}]}`，typed 多子表时长度/顺序/name 须与 `--sheets.sheets` 一一对应，untyped 仅一项且忽略 name）。导入已有本地文件用下方 `+workbook-import`，勿读出再建表。

> 从零新建表可配 `scripts/lark_theme_styles.py` 生成 `--styles`（编辑既有表除非用户明确要求调整样式/版式，否则禁止调用该脚本或套用 A 列留白与页头合并）。

同一格命中多条 `cell_styles` 时，后项覆盖其显式传入的字段；后项传 `fill_pattern_type` 而省略 `fill_pattern_color` 时，前项的显式前景色重置为自动色，需保留时一并传入。

```bash
# 1) untyped + styles
lark-cli sheets +workbook-create --title "销售" \
  --values '[["门店","销售额"],["北京",259874],["上海",198320]]' \
  --styles '{"styles":[{"name":"Sheet1","cell_styles":[
    {"range":"A1:B1","font_weight":"bold","background_color":"#f5f5f5","horizontal_alignment":"center"},
    {"range":"B2:B3","number_format":"#,##0"}]}]}'

# 2) typed + styles（date 落真日期、number 保精度、object 保前导零；多子表按顺序对应）
lark-cli sheets +workbook-create --title "交易" \
  --sheets '{"sheets":[{"name":"明细","columns":["日期","金额","单号"],
    "dtypes":{"日期":"datetime64[ns]","金额":"float64","单号":"object"},
    "formats":{"金额":"#,##0.00"},"data":[["2024-01-15",1234.5,"00123"]]}]}' \
  --styles '{"styles":[{"name":"明细",
    "cell_styles":[{"range":"A1:C1","font_weight":"bold","background_color":"#f5f5f5","border_styles":{"bottom":{"style":"solid","weight":"thin","color":"#000000"}}},
      {"range":"B2:B2","number_format":"#,##0.00","font_color":"#0f7b0f"}],
    "col_sizes":[{"range":"A:C","type":"pixel","size":120}],"row_sizes":[{"range":"1:1","type":"pixel","size":28}]}]}'
```

### `+workbook-import`（本地 Excel/CSV 导入新飞书表格）

```bash
lark-cli sheets +workbook-import --file ./data.xlsx
lark-cli sheets +workbook-import --file ./report.csv --folder-token <FOLDER_TOKEN> --name "月度报表"
```

- **参数与路径**：本地加工完工 `.xlsx` 优先走 `python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json`（自动执行导入前兼容归一化与风险检测，脚本可用时不绕开它裸调 `+workbook-import`）；无脚本或直接导入原附件时再用本命令。仅接 `--file`（必填，须 CWD 相对路径，绝对路径报 `unsafe file path`）/`--folder-token`/`--name`，不接任何 spreadsheet/sheet 定位；内置轮询，`timed_out=true` 直接重跑 `next_command`（禁 `sleep`）。仅导多维表格才用 `lark-cli drive +import --type bitable`。
- **多硬链接恢复**：仅回执明确报 `file has multiple hard links` 时，在工作目录复制一份普通副本（非硬/软链接）再导入，未报错不预复制。
- **完成与缺输出恢复**：仅 `ready=true && job_status=0` 算完成；`data.extra` 处理完且无后续表内操作时仅经 `present_files` 交付在线表格（URL只填参数，正文只用产物名不输出URL；改名/复制的本地文件是导入中间文件，未明确要求不附带），不另调 `+workbook-info`/`+csv-get` 验真。退出 0 缺 stdout/URL 时先读原任务输出/文件或按 `ticket`/`next_command` 续查，仍缺用 `lark-drive` 只读按标题/时间/目录查找，禁重导或新建。
- **兼容性 `data.extra` 与保真兜底**：
  - 逐项核对 `data.extra`（如 `NotSupport:shape`）及已知隐性转换损失（字号取整、行高列宽 `px ≈ pt × 4/3`、默认中文字体回落、主题色填充）；能在在线表用 CLI 局部补齐或替代的直接补，不删必需元素消提示，不原样重导。
  - **兼容兜底**：若能在线补齐或无实质损失，仍只经 `present_files` 交付在线表格（正文不输出URL）；口语称“生成/输出/构建 Excel”不等于要求本地文件，无兼容告警时不得以“含飞书支持的常规图表/活公式/方便离线查看”为由自行附带本地副本。确有无法在线替代的核心损失时，在包含既有修改的可信完整本地 Excel 上完成本轮操作（勿用有损导出件或旧附件当 base，原位编辑在线表请求不可用新文件冒充），用户未限制载体且在线版仍可用时**双交在线版与完整 Excel**并说明缺失与影响；在线不可用、上传受限或用户只要本地时才仅交完整 Excel；用户只要在线时不附本地，如实说明未完成项。

#### 不支持元素替代参考（非强制，按需读对应 reference）

| 不支持元素 | 可考虑方案 | 需核对的差异与限制 |
| --- | --- | --- |
| 单元格富文本在转换中丢失 | 保留完整 Excel；仅在任务不要求分段样式且允许简化时，为在线版保留全文改用普通文本 | 富文本内容可能在成功回执后仍丢失；不全局关闭富文本加载，也不把空白在线格当源数据为空 |
| `shape` / `diagram` | 单元格文字与样式保留说明关系（`references/lark-sheets-visual-standards.md`） | 要求编辑原生形状/连线时不等价 |
| `text_rotation` | 调整换行、列宽或文字状态标签（`references/lark-sheets-visual-standards.md`） | 要求固定旋转角度时不等价 |
| `fill_pattern` | 源图案在支持范围内且需保留时重建：`+cells-set --cells` 写 `cell_styles.fill_pattern_type` / `cell_styles.fill_pattern_color`；`+cells-set-style` 用 `--fill-pattern-type` / `--fill-pattern-color`；`+styles-put --styles` 在 `cell_styles` 数组项内写 `fill_pattern_type` / `fill_pattern_color`。源格有显式前景色时一并写入，自动色省略。详见 `references/lark-sheets-write-cells.md` / `references/lark-sheets-styles-put.md` | 可简化时用样式或文字状态标签；超出支持枚举或黑白打印需保留原纹理时留完整 Excel |
| `sparkline` | `+sparkline-create` 重建（`references/lark-sheets-sparkline.md`） | 图片不能替代随数据更新的对象 |
| `table` | 普通数据区 + 原生筛选与公式（`references/lark-sheets-filter.md` / `references/lark-sheets-write-cells.md`） | 原生 Table 结构化引用/自动扩展不默认保留 |
| 敏感性 `dataTable` | 保留完整 Excel；允许替代时按输入格与情景轴建可联动公式矩阵 | 固定常数不保重算语义；勿在退化在线副本上加工导出冒充完整模型 |
| 外部链接公式（`'[1]...'`） | 保留原完整 Excel；仅允许脱离外链时转同簿引用/约定值 | 导入可能被包 `IFERROR` 或改写 |
| `pie3D_chart` / `trend_line` / `error_bar` | 查 `references/lark-sheets-chart.md` 原生配置或允许时改可支持图型 | 无等价实现则保留完整 Excel |
| `custom_data_validation` | 辅助判断列 + 条件格式（`references/lark-sheets-conditional-format.md`） | 仅提示不阻止录入 |

### `+workbook-export`

默认**只创建并轮询、不下载**（传 `--output-path` 才下载；需细控覆盖参数回退 `drive +export --doc-type sheet`）：

```bash
lark-cli sheets +workbook-export --url "..." --output-path ./report.xlsx
lark-cli sheets +workbook-export --url "..." --file-extension csv --sheet-id "$SID" --output-path ./sheet.csv
```

### `+sheet-*` 子表操作 & `+font-list`

```bash
# 新建空子表（已有簿建子表并一步写 typed 数据/样式优先用 +table-put）
lark-cli sheets +sheet-create --url "..." --title "汇总" --index 0
# 删除（high-risk，先 --dry-run 确认再 --yes）/ 重命名 / 复制（整表含公式合并样式，并入已有簿走它或 +sheet-create）
lark-cli sheets +sheet-delete --url "..." --sheet-id "$SID" --dry-run
lark-cli sheets +sheet-rename --url "..." --sheet-id "$SID" --title "汇总"
lark-cli sheets +sheet-copy   --url "..." --sheet-id "$SID" --title "副本" --index 3
# 显隐 / 标签色（"" 清除）/ 网格线 / 字体查询
lark-cli sheets +sheet-hide --url "..." --sheet-id "$SID"
lark-cli sheets +sheet-unhide --url "..." --sheet-id "$SID"
lark-cli sheets +sheet-set-tab-color --url "..." --sheet-id "$SID" --color "#FF0000"
lark-cli sheets +sheet-hide-gridline --url "..." --sheet-id "$SID"
lark-cli sheets +sheet-show-gridline --url "..." --sheet-id "$SID"
lark-cli sheets +font-list --url '<spreadsheet-url>' --output-path ./fonts.json
```

- `+sheet-move` 在 `+batch-update` 内必须显式同传 `--sheet-id`、`--source-index`、`--index`（standalone 缺 `--source-index` 自动查）。
- `+sheet-copy` 带 `--index` 需读权限且不支持放进 `+batch-update`；若移动失败副本可能已存在，按 hint 中副本 ID 接 `+sheet-move` 勿重复制。
- `+font-list`（用户指定字体先查再设）：按名称、`localized_names` 或 `aliases` 定位目标样式后，取 `styles[].write_value` 写入 `font_family`（禁把检索别名直接当写入值；原名一致时原样保留含中文）；有歧义先询问，未命中/失败只说明未确认，字体 warning 如实告知不拒写/换字体。

### 校验约束

- `+sheet-create`：`--title` 非空、`--row-count ≤ 50000`、`--col-count ≤ 200`；`+workbook-create` 的 `--sheets`/`--values` 互斥。

### 导出后的工作簿内导航

源 Excel 原生 `hyperlink.location` 同文件导航随 `+workbook-import` 保留，导入后不批量改写为普通富文本网址链接；数值/日期/公式兼作导航入口时分离计算值与独立文字入口。

===== 全文完（共 253 行）=====
