# Lark Sheet Workbook

## Sheet 结构变更保守化（编辑类任务必做）

`+sheet-create` / `+sheet-delete` / `+sheet-rename` / `+sheet-move` / `+sheet-copy` / `+sheet-hide` / `+sheet-unhide` / `+sheet-set-tab-color` 会改变原表的物理结构，是高副作用动作。执行前必须遵守：

1. **删除 / 重命名 / 隐藏 / 移动原 Sheet 需用户明示**：除非用户明示要这些操作，**禁止**擅自对**已存在**的 Sheet 执行 delete / rename / hide / move。新建 Sheet 是允许的（用于承载中间结果或透视表 / 图表对象），但应优先在原表右侧加列；只有当中间结果数量较大或会与原数据混淆时，才新建空白 Sheet。
2. **Sheet 级操作前先列清单**：调用 `+sheet-create` / `+sheet-delete` / `+sheet-rename` / `+sheet-move` / `+sheet-copy` / `+sheet-hide` / `+sheet-unhide` / `+sheet-set-tab-color` 之前，必须先调用 `+workbook-info`，把"当前所有 Sheet 名 + 可见性 + 行列数"列出来，再决定是否操作。禁止跳过列清单直接 create / delete / rename。
3. **删除 / 重命名前向用户确认**：删除是不可逆的，重命名会让其他公式 / 透视表 / 图表的数据源失效——执行前必须在回复里确认"将删除 / 改名 X，影响 Y 个引用"。

## 使用场景

读写。管理工作簿结构。本 reference 覆盖 17 个 shortcut：

| 操作需求 | 使用工具 | 说明 |
|---------|---------|------|
| 查询 / 设置用户指定的字体 | `+font-list --output-path ./fonts.json` | 先按名称、本地化名称或别名匹配目标样式，再写入其 `styles[].write_value`（原名与之一致时原样保留，含中文） |
| 查看工作簿结构 | `+workbook-info` | 获取子表列表、名称、行列数、合并与对象计数等元数据。已通过产物交付工具交付的表格，在回复中用产物名称指代，不再追加 URL 引用。引用其他来源表的信息时，保留工具结果 `citations` 字段中 `<url>...</url>` 内的原始 URL，并紧随对应表述以 `<RichMediaReference>["url"]</RichMediaReference>` 格式标注。 |
| 仅列出工作表清单 | `+sheet-list` | 仅返回工作簿的子表元数据列表（与 `+workbook-info` 同源、保留各子表已有元数据字段，只省略工作簿顶层字段） |
| 获取当前 revision | `+revision-get` | 获取当前文档 revision（版本号），可作为 recover / undo / changeset 复核的版本锚点 |
| 新建工作簿（可预填数据） | `+workbook-create` | 从内存数据建一张新表（`--values` / `--sheets` typed） |
| 导入本地文件为新表 | `+workbook-import` | 把本地 `.xlsx` / `.xls` / `.csv` 导入为新的飞书电子表格 |
| 导出工作簿到本地 | `+workbook-export` | 导出为本地 `.xlsx`（整簿）或单子表 `.csv` |
| 变更工作簿结构 | `+sheet-create` / `+sheet-delete` / `+sheet-rename` / `+sheet-move` / `+sheet-copy` / `+sheet-hide` / `+sheet-unhide` / `+sheet-set-tab-color` | 新建/删除/移动/重命名/复制/隐藏子表、修改标签颜色 |
| 切换子表网格线显隐 | `+sheet-show-gridline` / `+sheet-hide-gridline` | 显示 / 隐藏单个子表的网格线 |

注意：

- 如果用户请求包含多个动作，例如"先重命名，再新建工作表"，请按顺序发起多次调用，覆盖全部动作
- `+sheet-create` 时若用户指定了工作表名称，应显式传入 `--title`；不要省略后依赖默认命名
- 若 `+workbook-info` 返回包含 `warning_message`，说明部分 `sheet_id` 已失效（被删除/改名或输入错误），应停止复用这些 id，重新不带 `sheet_ids` 全量获取结构后再继续操作

**常见配置错误（必须注意）**：
- **按操作定位子表**：需要读取 / 编辑已有子表内容或修改 sheet 结构时，用 `+workbook-info` 获取所需的子表与范围信息。纯文件导入使用本地路径和导入回执，无需通过子表结构定位。
- **定位信息使用真实来源**：URL / token 取自用户输入或本次工具回执，`sheet_id` 从 `+workbook-info` 精确获取；文档示例地址、占位 token 和猜测值不能用于真实调用。
- **未点名网格目标**：默认候选仅 `resource_type=sheet && is_hidden=false` 的可见普通网格；唯一候选才自动选，多候选按用户给的表名/表头/内容匹配，仍不唯一则询问。禁止按 `index` 或猜 `Sheet1`；用户显式点名 hidden sheet 可操作，bitable / `#UNSUPPORTED_TYPE` 改走对应产品 API。

## Shortcuts

| Shortcut | Risk | 分组 |
| --- | --- | --- |
| `+workbook-info` | read | 工作簿 |
| `+sheet-list` | read | 工作簿 |
| `+revision-get` | read | 工作簿 |
| `+sheet-create` | write | 工作簿 |
| `+sheet-delete` | high-risk-write | 工作簿 |
| `+sheet-rename` | write | 工作簿 |
| `+sheet-move` | write | 工作簿 |
| `+sheet-copy` | write | 工作簿 |
| `+sheet-hide` | write | 工作簿 |
| `+sheet-unhide` | write | 工作簿 |
| `+sheet-set-tab-color` | write | 工作簿 |
| `+sheet-hide-gridline` | write | 工作簿 |
| `+sheet-show-gridline` | write | 工作簿 |
| `+workbook-create` | write | 工作簿 |
| `+workbook-export` | read | 工作簿 |
| `+workbook-import` | write | 工作簿 |
| `+font-list` | read | 工作簿 |

## Flags

### `+workbook-info`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-list`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+revision-get`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-create`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新工作表名称 |
| `--index` | int | optional | 插入位置（0-based）；省略时附加到末尾 |
| `--row-count` | int | optional | 初始行数（默认 200，上限 50000） |
| `--col-count` | int | optional | 初始列数（默认 20，上限 200） |
| `--type` | string | optional | 新子表类型：sheet（电子表格）；默认 sheet（可选值：`sheet`） |

### `+sheet-delete`

_公共四件套 · 系统：`--yes`、`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-rename`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新名称 |

### `+sheet-move`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--index` | int | required | 目标位置（0-based） |
| `--source-index` | int | optional | 源位置（0-based）；standalone 调用时可选，未传时由 CLI runtime 根据 `--sheet-id` / `--sheet-name` 当前在工作簿中的 index 自动派生。但在 `+batch-update` 内不可省（须显式传）——batch 中途无法发起结构查询自动派生 |

### `+sheet-copy`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | optional | 副本名称；省略时由服务端生成 |
| `--index` | int | optional | 副本最终位置（0-based）；省略时副本紧跟源表 |

### `+sheet-hide`

_公共四件套 · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-unhide`

_公共四件套 · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-set-tab-color`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--color` | string | required | Hex 色值如 `#FF0000`，传空 `""` 清除 |

### `+sheet-hide-gridline`

_公共四件套 · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+sheet-show-gridline`

_公共四件套 · 系统：`--dry-run`_

_仅含公共 / 系统 flag。_

### `+workbook-create`

_系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--title` | string | required | 新 spreadsheet 标题 |
| `--folder-token` | string | optional | 目标文件夹 token；省略时放在云空间根目录 |
| `--values` | string + File + Stdin（简单 JSON） | optional | untyped 初始数据，一个 JSON 二维数组（表头并入第一行）：`[["列A","列B"],["alice",95]]`；值原样写入、类型由飞书自动识别（日期 / 数字会落成文本，需类型保真改用 --sheets），走与 --sheets 相同的分批 `+cells-set`；配 --styles 控制格式/颜色/合并/行列尺寸 |
| `--sheets` | string + File + Stdin（复合 JSON） | optional | 建表后写入的 typed 表格协议 JSON（同 +table-put）：顶层 `{"sheets":[...]}`，每个数组项是一张子表 `{name, start_cell?, mode?, header?, allow_overwrite?, columns:["colA","colB",...], data:[[...]], dtypes?:{colA:pandasDtype, ...}, formats?:{colA:numberFormat, ...}}` —— `name` 与外层 `sheets` 数组都不可省。Agents 用 `scripts/lark_sheets_df.py` 的 `df_to_sheet(df, name)` 把 DataFrame 转成一项再包 `{"sheets":[...]}`。与 --values 互斥；新表默认子表复用为第一个子表，日期/数字类型保真。 |
| `--styles` | string + File + Stdin（复合 JSON） | optional | 建表时同时写入的视觉处理操作 JSON：顶层 `{styles:[...]}`，每项对应一个目标子表、含 `name`，并至少给 `cell_styles` / `row_sizes` / `col_sizes` / `cell_merges` 之一。`cell_styles` 用 A1 单元格 range + 扁平样式字段（字段同 +cells-set-style，含 number_format / 颜色 / 对齐 / border_styles）；row/col sizes 用行/列范围 + type/size；merges 用单元格 range + 可选 merge_type。与 --sheets 搭配时 styles 数组长度/顺序/name 必须与 --sheets.sheets 对应；与 --values 搭配时只给一个 styles 项（其 name 忽略）。完整 cell_styles 字段结构跑 `+workbook-create --print-schema --flag-name styles`。 |

### `+workbook-export`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--file-extension` | string | optional | 导出文件格式；`csv` 模式必须配 `--sheet-id`（可选值：`xlsx` / `csv`）（默认 `xlsx`） |
| `--sheet-id` | string | optional | 仅 csv 模式必填：指定要导出哪张 sheet 为 CSV。这是 `+workbook-export` 专有 flag，与公共四件套的 sheet 定位无关（本 shortcut 不接受公共 sheet 定位） |
| `--output-path` | string | optional | 本地保存路径；省略时**只触发并轮询导出任务、不下载文件**（返回 file_token / status，便于稍后续传）。要落盘传具体路径（如 `./out.xlsx`）或目录（如 `.`，服务端给的文件名落在该目录下）。注意：对应的 `lark-cli drive +export --doc-type sheet` 走 `--output-dir` / `--file-name` / `--overwrite` 三 flag 且默认下载到当前目录——本 wrapper 把它们合成单一 `--output-path` 简化常见用例，但默认不下载，需要的话也可改用 `drive +export`。 |

### `+workbook-import`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--file` | string | required | 本地文件路径（.xlsx / .xls / .csv） |
| `--folder-token` | string | optional | 目标文件夹 token；省略则导入到云空间根目录 |
| `--name` | string | optional | 导入后表格名称；省略则用本地文件名（去掉扩展名） |

### `+font-list`

_公共：URL/token（无 sheet 定位）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--output-path` | string | required | 字体目录 JSON 文件路径；stdout 只返回保存回执 |

## Schemas

> 复合 JSON flag 字段速查（只列顶层 + 一层嵌套）。深层结构看下方 `## Examples`，或用 `--print-schema` 读完整 JSON Schema（用法见 SKILL.md「公共 flag 速查」与「Agent 使用提示」）。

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
- `cell_styles` (array<object>?) — 单元格样式操作数组；每项用 A1 单元格 range 指定范围，字段名与 +cells-set-style 对齐 each: { background_color?: string, border?: object, border_styles?: object, font_color?: string, font_family?: string, …共 14 项 }
- `col_sizes` (array<object>?) — 列宽操作数组；range 使用列范围如 A:C，给 size（px）即像素列宽（type 可省略）；type 为 standard 时不带 size each: { range: string, size?: number, type?: enum }
- `freeze` (object?) — 冻结行列：rows = 冻结前 N 行，cols = 冻结前 N 列（0 或省略 = 该维度不冻结） { cols?: integer, rows?: integer }
- `name` (string) — 子表名
- `row_sizes` (array<object>?) — 行高操作数组；range 使用行范围如 1:3，给 size（px）即像素行高（type 可省略）；type 为 standard/auto 时不带 size each: { range: string, size?: number, type?: enum }

## Examples

公共四件套：所有 shortcut 顶部排列 `--url` / `--spreadsheet-token` / `--sheet-id` / `--sheet-name`（XOR）。`+workbook-info` 只用前两者；`+sheet-*` 系列对单个工作表操作，需 `--sheet-id` 或 `--sheet-name`。

### `+workbook-info`

输出契约：返回 `sheets[]`，每个含 `sheet_id` / `title`（工作表显示名；旧 payload 用 `sheet_name`，读取时优先取 `title`、缺失再回退 `sheet_name`）/ `index` / `resource_type` / `row_count` / `column_count` / `is_hidden`，以及计数字段 `merged_cells_count` / `chart_count` / `pivot_table_count` / `float_image_count`（无 `frozen_*` 字段，冻结信息请用 `+sheet-info` 读取）。是操作飞书表格的第一步——任何后续 sheet 级动作都需要先拿这里的 sheet_id。

> **子表类型 `resource_type`**：`sheet`（普通网格子表）/ `bitable`（内嵌的多维表格子表）/ `#UNSUPPORTED_TYPE`（其它暂不支持的嵌入子表）。
> - 网格类操作（读写单元格 / 区域 / 样式 / CSV / 筛选 / 透视 / 图表等）**仅适用于 `sheet`**。对 `bitable` / `#UNSUPPORTED_TYPE` 子表执行网格操作会被直接拒绝并返回明确报错，不再静默出错。
> - 要操作 `bitable` 子表里的数据：该子表条目会附带 `bitable_app_token` + `bitable_table_id` 两个字段，直接用多维表格命令操作，例如 `lark-cli base +record-list --base-token <bitable_app_token> --table-id <bitable_table_id>`（记录增删改查、字段、视图等整套 `lark-cli base` 命令均可用）。不要走 sheets 网格命令。
> - `bitable` / `#UNSUPPORTED_TYPE` 子表条目**只含** `sheet_id` / `title`（旧 payload 用 `sheet_name`）/ `index` / `resource_type`（bitable 另加上述两个 token）以及 `is_hidden` / `tab_color`；**不输出** `row_count` / `column_count` / `merged_cells_count` / `chart_count` / `pivot_table_count` / `float_image_count` / `frozen_*` 等网格指标（对非网格子表无意义）。
> - tab 管理类操作（`+sheet-rename` / `+sheet-move` / `+sheet-delete` / `+sheet-hide` 等）对任意 `resource_type` 的子表都合法，不受此限制。

### `+revision-get`

输出契约：返回单个 `revision` 字段，即当前文档版本号。它是 recover / undo / `+changeset-get` 的版本锚点：如果刚执行过一次读写操作，也可以直接复用那次响应里的 `revision`；当只想单独取当前版本号、且不需要其它结构信息时，用 `+revision-get` 最直接。

### `+workbook-create`

新建电子表格，可选预填数据。两种数据入口（untyped `--values` / typed `--sheets` JSON）**互斥**，按需选一——两者都走同一条分批写入：

> ⚠️ **`--title` 必填，且不会从数据里推断**：它是这张表在云空间里的名字，漏了会在建表之前就失败（`required flag(s) "title" not set`），数据一行都不会写。子表名写在 `--sheets` 的 `name` 字段里，两者是两码事——`--title "2026年Q3销售分析"` 配 `--sheets` 里的 `"name": "明细"`。

```bash
# 1) untyped：--values（一个二维数组，表头并入第一行；值原样写、类型由飞书自动识别，
#    日期会落成文本，配 --styles 控制格式）
lark-cli sheets +workbook-create --title "销售" \
  --values '[["门店","销售额"],["北京",259874]]'

# 2) typed JSON：--sheets（一步建表 + 类型保真）。date 列落成真日期（可排序/透视）、
#    number 不丢精度、string 列保前导零（如订单号 00123）；多子表一次建。
lark-cli sheets +workbook-create --title "交易" --sheets '{
  "sheets":[
    {"name":"明细",
     "columns":["日期","金额","单号"],
     "dtypes":{"日期":"datetime64[ns]","金额":"float64","单号":"object"},
     "formats":{"金额":"#,##0.00"},
     "data":[["2024-01-15",1234.5,"00123"]]}
  ]}'
```

`--sheets` 协议与 `+table-put` 完全同构（字段含义见 lark-sheets-write-cells 的 `+table-put`，大 payload 走 stdin / `@file`）。关键差异：**新建工作簿的默认子表会被复用为第一个子表**（重命名后承载数据），不会残留空 `Sheet1`；其余子表按需新建。它把 `+table-put` 单独做不到的"建表 + typed 写入"合到一条命令，是「pandas 算完直接落地一张带真日期的新表」的首选。读取 typed 数据可用 `+table-get`（与 `--sheets` 同构）。

> 从零新建表时带的 `--styles` 用 `scripts/lark_theme_styles.py --sheet <子表> --table <区域> --cols ...` 生成，颜色和版式与组件一致（默认仅限从零新建表；编辑既有表除非用户明确要求调整样式/版式，否则禁止调用该脚本或套用 A 列留白与页头合并）；下面示例里的颜色只演示字段写法。

> 💡 pandas DataFrame 走 `--sheets` 时直接 `from lark_sheets_df import df_to_sheet`（[`scripts/lark_sheets_df.py`](../scripts/lark_sheets_df.py)，与 `+table-put` 共用同一份 helper），多子表场景 helper 优势更明显：
> ```python
> import sys; sys.path.insert(0, "scripts")  # cwd 不在 skill 根时改成 scripts/ 的实际路径
> from lark_sheets_df import df_to_sheet
>
> payload = {"sheets": [df_to_sheet(income, "Income Statement"),
>                       df_to_sheet(balance, "Balance Sheet"),
>                       df_to_sheet(cashflow, "Cash Flow")]}
> ```

`--styles` 可在建表写入时同时写视觉处理。它和 `--sheets` 一样只有一种外层写法：顶层对象里放 `styles` 数组；数组每项对应一个子表，含 `name`，并按能力拆成四类可选数组：

- `cell_styles`：像 `+cells-set-style`，用 A1 单元格 `range` 加扁平样式字段（`font_weight` / `background_color` / `horizontal_alignment` / `vertical_alignment` / `number_format` 等）和可选 `border_styles`；这些样式会随内容在同一次写入里一并应用。完整字段跑 `+workbook-create --print-schema --flag-name styles`。
- `cell_merges`：用 A1 单元格 `range` 设置合并，`merge_type` 默认为 `all`，可选 `rows` / `columns`。
- `row_sizes`：用行范围（如 `1:3`）设置行高，`type` 为 `pixel` / `standard` / `auto`；`pixel` 需要 `size`。
- `col_sizes`：用列范围（如 `A:C`）设置列宽，`type` 为 `pixel` / `standard`；`pixel` 需要 `size`。

同一单元格命中多个 `cell_styles` 项时，后面的操作继续合并覆盖已传字段。`cell_merges` / `row_sizes` / `col_sizes` 在内容写入后顺序执行。

```bash
# 3) untyped：仍用 {"styles":[...]}，只有一个子表样式项（name 忽略）；range 覆盖 --values 初始区域
lark-cli sheets +workbook-create --title "销售" \
  --values '[["门店","销售额"],["北京",259874],["上海",198320]]' \
  --styles '{
    "styles":[
      {"name":"Sheet1","cell_styles":[
        {"range":"A1:B1","font_weight":"bold","background_color":"#f5f5f5","horizontal_alignment":"center","vertical_alignment":"middle"},
        {"range":"B2:B3","number_format":"#,##0"}
      ]}
    ]
  }'

# 4) typed 单子表：--styles.styles[0].name 必须对应 --sheets.sheets[0].name
lark-cli sheets +workbook-create --title "交易" --sheets '{
  "sheets":[
    {"name":"明细",
     "columns":["日期","金额"],
     "dtypes":{"日期":"datetime64[ns]","金额":"float64"},
     "formats":{"金额":"#,##0.00"},
     "data":[["2024-01-15",1234.5]]}
  ]}' --styles '{
    "styles":[
      {"name":"明细",
       "cell_styles":[
        {"range":"A1:B1","font_weight":"bold","background_color":"#f5f5f5",
          "border_styles":{"bottom":{"style":"solid","weight":"thin","color":"#000000"}}},
        {"range":"A2:A2","number_format":"yyyy-mm-dd"},
        {"range":"B2:B2","number_format":"#,##0.00","font_color":"#0f7b0f"}
       ],
       "cell_merges":[{"range":"A1:B1"}],
       "col_sizes":[{"range":"A:B","type":"pixel","size":120}],
       "row_sizes":[{"range":"1:1","type":"pixel","size":28}]}
    ]
  }'

# 5) typed 多子表：styles 数组和 sheets 数组长度、顺序、name 都必须一致
lark-cli sheets +workbook-create --title "经营看板" --sheets '{
  "sheets":[
    {"name":"收入","columns":["月份","收入"],"dtypes":{"收入":"int64"},"formats":{"收入":"#,##0"},"data":[["2026-05",1200000]]},
    {"name":"成本","columns":["月份","成本"],"dtypes":{"成本":"int64"},"formats":{"成本":"#,##0"},"data":[["2026-05",730000]]}
  ]}' --styles '{
    "styles":[
      {"name":"收入","cell_styles":[
        {"range":"A1:B1","font_weight":"bold","background_color":"#f0f7ff"},
        {"range":"B2:B2","font_color":"#0f7b0f"}
      ]},
      {"name":"成本","cell_styles":[
        {"range":"A1:B1","font_weight":"bold","background_color":"#fff7ed"},
        {"range":"B2:B2","font_color":"#b42318"}
      ]}
    ]
  }'
```

> ⚠️ **`+workbook-create` 是把内存里的数据写成新表；要把已有的本地 Excel/CSV 文件直接导入成新表，用 `+workbook-import`**（见下），不要先在本地读出文件再 `+workbook-create` 重灌；导入的兼容性按下文回执处理。

### `+workbook-import`

把已有的本地 `.xlsx` / `.xls` / `.csv` 文件导入为一个**新的**飞书电子表格（异步任务 + 内置轮询），与 `+workbook-export`（导出）对称，固定导入为电子表格类型。

```bash
# 导入到云空间根目录；表格名默认取本地文件名（去掉扩展名）
lark-cli sheets +workbook-import --file ./data.xlsx

# 指定目标文件夹与导入后表格名
lark-cli sheets +workbook-import --file ./report.csv --folder-token <FOLDER_TOKEN> --name "月度报表"
```

- **不接受 spreadsheet / sheet 定位 flag**（新建表）：仅 `--file`（必填，须为当前工作目录相对路径，先 `cd` 后传 `./file.xlsx`；绝对路径会报 `unsafe file path`）/ `--folder-token` / `--name`。
- **多硬链接恢复**：仅当报错 `file has multiple hard links` 时，在工作目录新建普通副本（非符号/硬链接）后再导入，未报错不预复制；复制失败不把旧副本当本轮产物。
- **回执判定与续查**：返回 `token` / `url` / `ticket` / `ready` / `job_status` / `data.extra`。`ready=true` 且 `job_status=0` 才算完成；命令内置轮询，`timed_out=true` 直接重跑 `next_command`（不加 `sleep`）。输出缺失（退出 0 但无完整 JSON/URL）时，先查宿主任务输出、已有 stdout/stderr 或用 `ticket`/`next_command` 续查；仍缺则用 `lark-drive` 按标题/时间/目录只读查找，无法确认则说明未核实并保留本地文件，不重导、不用示例地址或 `+workbook-create` 替代。
- **纯文件导入与完成路径**：按要求复制/改名 → 导入 → 等待 `ready=true, job_status=0` 并处理 `data.extra` → 仅经 `present_files` 交付在线表格（URL只填参数，回复正文只用产物名、不输出URL；改名/复制的本地文件是导入中间文件，除非用户明确要求同时返回本地文件，否则不附带交付）。后续无表内操作时不追加 `+workbook-info`、`+csv-get` 或逐格比对；后续需子表定位时优先取 `sheets[].title`（缺失回退 `sheet_name`）与 `sheet_id`。
- **导入后交付**：默认只经 `present_files` 交付可用且允许交付的在线表格（传非空 `artifacts`，只写正文URL不算），不附带导入源本地文件；URL只填 `present_files` 参数，回复正文只用产物名、不输出URL（仅当宿主未提供工具时才在正文给真实URL/路径）。仅在用户明确要求下载/打印/本地原件，或确有飞书无法在线替代的实质性原生能力/保真损失且用户未限制单载体时，才追加本轮完整Excel双交并标明版本与差异；在线修改后的旧本地快照不能当最新成果，不为双交额外导出或校验。
- 本地表格转飞书电子表格一律用本命令，不用 `drive +import`；仅转**多维表格**才用 `lark-cli drive +import --type bitable`。
- **兼容性处理**：读取 `data.extra`（如 `["NotSupport:shape"]`）及已知转换损失（含值、公式、数字格式、合并、冻结、下拉、尺寸、边框、主题色与默认字体变化），结合需求判断影响，不因 `ok=true` 忽略。能用在线 CLI 局部补齐的直接在线修（如要求保留原版式时用 `+rows-resize`/`+cols-resize` 按约 `px ≈ pt × 4/3` 回写），不为此重导；确需重导时保留已有在线修改并执行 `lark-cli sheets +workbook-import --file ./output.xlsx`，不删必需元素消提示、不原样重导。
- **兼容兜底**：若能在线补齐或无实质损失，仍只经 `present_files` 交付在线表格（正文不输出URL）。确有无法在线替代的核心损失时，在包含此前修改的可信完整本地文件上完成本轮变更（仅改原布局内容可用 `python3 scripts/excel_apply_edits.py --source ./baseline.xlsx --output ./complete.xlsx --changes ./edits.json --scope '明细!B2'`），在线版仍可用则双交并说明缺失与影响；在线不可用、上传受限或用户只要本地时才仅交完整Excel。用户明确只要在线时不附本地，如实说明未完成项；不从有损在线版导出冒充完整Excel，兼容提示本身不代表在线版不可用。
- **原位编辑与阶段区分**：要求更新原在线表时仍按原URL执行，附带完整Excel不代表原在线表已更新；排查差异时区分源 Excel、导入后改前与本轮改后，复用已有回读证据，不为此默认整表导出。

#### 不支持元素的替代参考

所有不支持元素采用同一原则：结合用户要求和源 Excel 判断影响，有能满足需求且改动合理的方案时尽量替代；不适合替代时保留完整 Excel，并按上方兼容兜底规则保留有用的在线版，不强制替换。导入不支持不等于飞书不能原生重建，元素类型也不能决定它是否只是装饰。

下表仅给出部分示例，无类型优先级，也不是必做清单；采用某个方案时再读对应 reference 的参数与执行说明。

| 不支持元素（示例） | 可考虑的方案 | 需核对的差异与限制 |
| --- | --- | --- |
| 单元格富文本在转换中丢失 | 保留完整 Excel；仅在任务不要求分段样式且允许简化时，为在线版保留全文改用普通文本 | 富文本内容可能在成功回执后仍丢失；不全局关闭富文本加载，也不把空白在线格当源数据为空 |
| `shape` / `diagram` | 单元格文字与样式保留说明和关系；布局按 `references/lark-sheets-visual-standards.md` | 不按类型忽略内容；要求分别编辑原生节点、形状或连线时，文字 / 图片不等价 |
| `text_rotation` | 按 `references/lark-sheets-visual-standards.md` 调整换行、列宽或文字状态标签 | 要求固定旋转角度时不等价 |
| `fill_pattern` | 源图案在支持范围内且需保留原样式时，按 `references/lark-sheets-write-cells.md` 用 `+cells-set --cells` 写入 `cell_styles.fill_pattern_type` 与显式 `cell_styles.fill_pattern_color` 重建；否则按 `references/lark-sheets-visual-standards.md` 调整样式或文字状态标签 | `+cells-set-style --style` / `+styles-put --styles` 不支持图案填充；超出支持枚举或黑白打印需严格保留原纹理时保留完整 Excel |
| `sparkline` | 按 `references/lark-sheets-sparkline.md` 用 `+sparkline-create` 重建在线迷你图 | 核对数据引用、类型与更新行为，图片不能替代随数据更新的对象 |
| `table` | 普通数据区加原生筛选与汇总公式，读 `references/lark-sheets-filter.md`、`references/lark-sheets-write-cells.md` | Excel 原生 Table 身份、结构化引用、自动扩展不能默认由普通区域保留 |
| 敏感性分析 Data Table（`dataTable`，非普通 Table） | 已知转换不保留时，保留原生对象的完整 Excel；用户允许替代时，按输入格与情景轴构建可联动公式矩阵 | 固定结果或 `=常数` 不保留输入引用与重算语义；不要在已退化的在线副本上继续加工后导出冒充完整源模型 |
| 外部工作簿链接公式（如 `'[1]...'`） | 保留原公式完整的本地 Excel；仅在任务允许脱离外链时转为约定数值或同簿引用 | 导入飞书时外部链接公式可能被自动包裹 `IFERROR` 或改写，勿以导入再导出副本替代要求保留原公式的源文件 |
| `pie3D_chart` 等不支持的图表、`trend_line` / `error_bar` | 先读 `references/lark-sheets-chart.md` 查同功能原生配置；仅在需求允许时改用可支持的图型 / 数据展示 | 指定三维、统计或误差表达时不能静默简化；没有等价实现则保留完整 Excel |
| `custom_data_validation` | 辅助判断列与条件格式，示例见 `references/lark-sheets-conditional-format.md` | 可提示非法值，不阻止录入；按实际规则、范围和空值策略判断是否满足需求 |

未列出的元素也按同一原则处理，可查相关原生能力或直接保留完整 Excel。无论采用替代还是保留原元素，都说明受影响元素、实际交付形态及差异；不能把仍缺失用户必需功能的在线版描述成完整成果。

### `+workbook-export`

把飞书电子表格导出为本地 `.xlsx`（整工作簿）或单子表 `.csv`（异步任务 + 内置轮询 + 可选下载）。

```bash
# 1) 只创建并轮询导出任务，不下载（默认）：返回 file_token / status 便于稍后续传
lark-cli sheets +workbook-export --url "https://example.feishu.cn/sheets/shtXXX"

# 2) 下载到具体文件名
lark-cli sheets +workbook-export --url "..." --output-path ./report.xlsx

# 3) 下载到目录（保留服务端给的文件名）
lark-cli sheets +workbook-export --url "..." --output-path ./downloads/

# 4) csv 模式必须传 --sheet-id（API 一次只导一张子表）
lark-cli sheets +workbook-export --url "..." --file-extension csv --sheet-id "$SID" --output-path ./sheet.csv
```

> **默认不下载**：省略 `--output-path` 时只创建并轮询导出任务；用户需要本地 xlsx / 下载 / 打印时才给 `--output-path`，产物路径使用导出回执中的真实路径。
>
> **与 `drive +export --doc-type sheet` 的关系**：本 wrapper 是它的特化封装，固定 `--doc-type sheet`，并把 drive 的 `--output-dir` / `--file-name` / `--overwrite` 三 flag 折叠成单一 `--output-path` 简化常见用例。代价是默认值不同：`drive +export` 默认下载到当前目录、本 wrapper 默认不下载。需要细控目录/文件名/是否覆盖的，回退到 `drive +export --doc-type sheet`。

### `+sheet-create`

示例：

```bash
lark-cli sheets +sheet-create --url "https://example.feishu.cn/sheets/shtXXX" \
  --title "汇总" --index 0
```

> 💡 `+sheet-create` 只建一张**空子表**。要在已有工作簿里建子表并一步写入 typed 数据和/或样式，用 `+table-put`（payload 里命名的子表缺则自动新建）配合它的 `--sheets` / `--styles`，省掉先建表再 `+cells-set` / `+cells-set-style` 的二次往返。

### `+sheet-delete`

> ⚠️ 工作表删除不可逆；先 `--dry-run` 看输出 sheet_id + title 确认是要删的那张。

### `+sheet-rename`

```bash
lark-cli sheets +sheet-rename --url "..." --sheet-id "$SID" --title "汇总"
```

### `+sheet-move`

standalone 路径在缺 `--source-index` / 只给 `--sheet-name` 时会自动发起一次 `+workbook-info` 读把它们解出来。

> ⚠️ **在 `+batch-update` 内调用 `+sheet-move`**：必须同时显式传 `--sheet-id`、`--source-index` 和 `--index`（目标位置）。batch 中途无法发起结构查询，且 `--index` 不显式给会静默落到默认位置 0，所以 batch translator 强制要求三者都显式。

### `+sheet-copy`

```bash
# --title 省略时由服务端生成副本名；不传 --index 时副本紧跟源表
lark-cli sheets +sheet-copy --url "..." --sheet-id "$SID" --title "副本"
# 指定最终 0-based 位置；原有 3 个子表时，--index 3 放到末尾
lark-cli sheets +sheet-copy --url "..." --sheet-id "$SID" --title "副本" --index 3
```

显式 `--index` 需要表格读取权限：CLI 在复制前校验位置范围，复制后按需移动同一副本；移动后回读，回执 `index` 表示最终位置。移动或回读失败时副本可能已存在；按错误 hint 中的副本 ID 继续 `+sheet-move`，不要重新复制。`+batch-update` 内不支持带 `index` 的 `+sheet-copy`，请使用上面的独立调用；不带 `index` 的批量复制仍可用。

> 💡 `+sheet-copy` 连**公式 / 合并 / 分组底色 / 列宽 / 条件格式**一起整表复制。"照一张现成子表批量造结构相同的新子表"（如参考模板给每份数据各建一张同构子表）时，先 `+sheet-copy` 复制模板再用 `+cells-*` 只改数据，比从零 `+sheet-create` + 重建公式 / 样式省一大截，也天然满足"公式 / 分组 / 颜色照搬"。要把本地文件 / 数据并入**已有工作簿**当子表时走它（或 `+sheet-create`），别用 `+workbook-import` / `+workbook-create`——那两条只会新建独立表。

### `+sheet-hide` / `+sheet-unhide`

```bash
lark-cli sheets +sheet-hide   --url "..." --sheet-id "$SID"
lark-cli sheets +sheet-unhide --url "..." --sheet-id "$SID"
```

### `+sheet-set-tab-color`

```bash
# Hex 色值；传空字符串 "" 清除标签色
lark-cli sheets +sheet-set-tab-color --url "..." --sheet-id "$SID" --color "#FF0000"
```

### `+sheet-show-gridline` / `+sheet-hide-gridline`

```bash
# 切换子表网格线显隐；二态语义在命令名里，无需额外参数（同 +sheet-hide/+sheet-unhide）
lark-cli sheets +sheet-show-gridline --url "..." --sheet-id "$SID"
lark-cli sheets +sheet-hide-gridline --url "..." --sheet-id "$SID"
```

### Validate / DryRun / Execute 约束

- `Validate`：XOR 公共四件套；`+sheet-create` 校验 `--title` 非空、`--row-count` ≤ 50000、`--col-count` ≤ 200；`+sheet-delete` 必须 `--yes` 或 `--dry-run`；`+workbook-create` 的 `--sheets` 与 `--values` **互斥**，给了 `--sheets` 则按 typed 协议校验 payload（其余约束同 `+table-put`）。
- `DryRun`：`+sheet-*` 写操作输出"将要 PATCH 的 sheet metadata"；`--sheet-name` 在 dry-run 输出里生成为 `<resolve:Sheet1>` 占位符，不实际解析为 sheet-id。

### 导出后的工作簿内导航

源 Excel 使用原生 `hyperlink.location` 构建的同文件导航，随 `+workbook-import` 保留内部定位语义，导入后不批量改写为普通富文本网址链接。需要导出后仍在 Excel 文件内部跳转时，使用这种内部位置链接；完整在线位置网址指向在线表，不能替代文件内定位。外部资料和跨文件链接保留真实网址。

数值、日期或公式兼作导航入口且经在线导入时，将计算值与导航文字分开保存。固定入口采用含义明确的非纯数字文字标签，动态日期或公式格旁配独立文字入口，相关计算引用保留类型的数据格。

### `+font-list`

用户指定字体时，先查目录再设置：

```bash
lark-cli sheets +font-list --url '<spreadsheet-url>' --output-path ./fonts.json
```

- 先按名称、`localized_names` 或 `aliases` 检索文件定位候选样式（只取相关候选，区分编号、变体和字重）。
- 确认写入值：选定目标样式后，取其 `styles[].write_value` 写入 `font_family`（不得直接把检索别名当写入值；用户原名与 `write_value` 一致时原样保留，含中文）。
- 候选有歧义先询问；未命中或查询失败只说明未确认，不断言不支持。
- 字体 warning 如实告知，不因此拒写、重试或换字体。

===== 全文完（共 497 行）=====
