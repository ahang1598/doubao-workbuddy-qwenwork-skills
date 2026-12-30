# Lark Sheet Read Data

## 目标与范围明确时直接读取

仅当目标子表和读取范围已明确、只需显示值时，才可跳过结构查询直接 `+csv-get`；主入口已给出该路径，无需预读本页。尚需了解结构才能确定目标、范围或后续处理方式时，先 `+workbook-info`；它提供的不只是子表 ID，URL 带子表 ID 也不代表结构信息已齐备。

精确编号、原始标量用配套新版 CLI 的 `+cells-get --value-render-option raw_value`；默认 `+cells-get` 或 `--include value` 仍可能返回格式化显示值。公式表达式用 `+cells-get --include formula`，此模式仅含公式的普通单元格同时返回原始标量，不代替整片原值读取。显式 `--value-render-option` 优先于 `--include formula`。类型化数据用 `+table-get`；单元格样式用 `+cells-get --include style`，合并信息用 `+sheet-info --include merges`；`+table-get` 不返回公式表达式、单元格样式或合并信息。原值读取不能恢复源数据已丢失的精度或前导零，不将数值编号自行转换为文本编号；旧版 CLI 不支持此选项时不能以默认显示值做精确比较。

选表遵循主入口「公共与系统 flag」：用户点名或已确认的目标优先，只有链接所指子表就是目标时才复用其 ID。下例为兼容 Skill 与 CLI 独立升级而显式传入目标。`+sheet-delete` 必须显式选择；`+table-get` 省略子表参数会读取所有子表，不按 URL 的 `?sheet=` 限定。

```bash
lark-cli sheets +csv-get --url "https://.../sheets/shtXXX?sheet=<子表ID>" --sheet-id "<子表ID>" --range "A1:F30"

# 链接停在 A，用户指定「汇总」时按用户目标读取，不照抄 A
lark-cli sheets +cells-get --url "https://.../sheets/shtXXX?sheet=A" --sheet-name "汇总" --range "A1:F30" --include formula
```

`+csv-get` 的 `data.csv` 是显示值，坐标取 `actual_range` / `row_indices` / `col_indices`。小结果解析 stdout；大结果用 `--output-path ./out.json`，不传 CLI `--jq`，从落盘 JSON 本地筛选字段。未指定路径而自动落盘时直接消费回执的 `output_path`，不重复读取。同一轮无数据依赖的读取可并行，已有完整结果直接复用；范围选择、公式输入与高危授权有依赖时按顺序执行。

## 按输入类型设计公式与条件

计算、排序、筛选或公式提取使用任务所需的源数据。复用已读取且满足当前协作时效要求的字段、值与类型信息；信息不足时补读相关区域。读取范围由本次处理需求决定，不另设固定行数的预探步骤，也不把源数据读取延伸为写后结果比对。

按业务规则分别处理输入中实际存在的格式：

- **日期格式**：`YYYYMM`、`YYYY-MM-DD`、`YYYY/M/D`、时间戳与文本“未知”。
- **数值与文本混存**：数值、文本数字、带单位的金额、公式文本或注释；编号和标识符保留文本语义，参与运算的值按任务口径转换。
- **空值与 0 / "0"**：区分缺失、合法零值及文本值。
- **大小写 / 全角半角差异**：仅按用户允许的归一化规则处理。

根据已知输入格式和业务定义编写条件分支，必要时使用 `IFS`、`IFERROR` 或数值辅助列。`IFERROR` 只表达符合业务定义的异常分支，不用它掩盖已知的类型或引用错误。

**编号比较使用原值，不使用科学计数显示文本**：`+csv-get` 和默认 `+cells-get` 的显示值可能把不同编号显示成同一文本。比较 / 去重 / 匹配时用 `+cells-get --value-render-option raw_value`，保留返回值的类型；源列本来为文本时按原文比较。源数据已丢失的精度不能靠读取恢复。

## 使用场景

读取。从飞书表格中读取单元格数据。本 reference 覆盖 3 个 shortcut（下拉配置读取 `+dropdown-get` 见 `references/lark-sheets-dropdown.md`），按读取目的选择：

| 读取目的 | 用这个 shortcut | 数据去向 | 说明 |
|---------|----------------|---------|------|
| 快速查看纯值数据、批量处理 | `+csv-get` | 对话上下文 | 返回标准 CSV（`csv` 字段，可直接喂 csv.reader）；**不传 `--max-chars` 即读全量**，大表由 CLI 内部分批取回拼接。要按字面行号逐行定位时加 `--include-row-prefix` 拿回 `[row=N]` 版本。已通过产物交付工具交付的表格，在回复中用产物名称指代，不再追加 URL 引用。引用其他来源表的信息时，保留工具结果 `citations` 字段中 `<url>...</url>` 内的原始 URL，并紧随对应表述以 `<RichMediaReference>["url"]</RichMediaReference>` 格式标注。 |
| 按列类型结构化读出（喂 DataFrame / round-trip 回 `+table-put`） | `+table-get` | 对话上下文 | 返回 typed 协议（`columns:[列名]` + `data` + `dtypes`/`formats` + `range`），输出形状对齐 pandas split；可一行 `pd.DataFrame(sheet["data"], columns=sheet["columns"]).astype(sheet["dtypes"])` 还原 DataFrame，或直接 round-trip 回 `+table-put`。不带 `--range` 时读**完整 used range**（跨过表中部空行 / 空列），每个子表回传读取范围 `range`；used range 超 20 万格时会被拒绝并给出替代命令——每格是一个对象，体积约为 `+csv-get` 的 17 倍，整表读走 `+workbook-export --file-extension csv --output-path` 或 `+csv-get`；不传 `--max-chars` 时读全量；显式给了才会截断，此时该子表带 `truncated: true` 与 `truncation_warning`。回执的 `complete` 是读全判据，`complete:false` 必定伴随非零退出码。注意这与下文 `current_region` "遇表中部空行截断"不矛盾：`+table-get` 读的是子表物理 used range（飞书记录的已用矩形，含中间空行），局部读取的 `current_region` 从请求范围向外扩展，可能在整行空行处停止 |
| 查看原始标量、公式、样式、批注、数据验证 | `+cells-get` | 对话上下文 | 原值显式传 `--value-render-option raw_value`，公式传 `--include formula`；默认值仍是显示文本；字段未请求或未返回不代表公式已变成静态值 |

**选择原则**：
- 只看值或做数据处理 → `+csv-get`；默认读全量，结果超出 stdout 阈值时自动落盘、路径写在回执里
- 要按列类型结构化读出（喂 DataFrame / round-trip 回 `+table-put`）→ `+table-get`
- 需要公式/样式/批注 → `+cells-get`
- 查看某区域下拉框的选项、多选开关或胶囊配色 → 读 `references/lark-sheets-dropdown.md`（`+dropdown-get`）

## 可选读表辅助脚本（按需使用，CLI 等价直调优先）

常规任务直接使用 `+workbook-info` / `+sheet-info` / `+csv-get` / `+cells-get` / `+table-get` 即可。仅在多块表/复杂表头需要离线画像且本地存在仓库版 `scripts/` 时，可选用以下只读脚本（参数见 `--help`）：
- `scripts/lark_inspect_workbook.py --url "<URL>"`：预检子表摘要、布局与 `data.selection`（未点名仅从 `resource_type=sheet && is_hidden=false` 选）。
- `scripts/lark_detect_subtables.py --url "<URL>" --sheet-name "<名>" --range "A1:H200"`：未截断窗口识别多表块/汇总块/备注块候选 range。
- `scripts/lark_profile_table.py --url "<URL>" --sheet-name "<名>" --range "A1:H200"`：输出表头、数据范围、列类型、特殊行及 `risk_warnings`（可加 `--header-row N --key-cols A,C --value-cols F,G` 查键冲突）。

辅助脚本须知：① 命中 `has_more` 报错并返 `actual_range`，须缩窗口续读并核对跨窗口边界；② `risk_warnings` 含 `long_numeric_like_id`/`mixed_value_types`/`formula_or_value_errors` 时改用 `+cells-get --value-render-option raw_value` / `+table-get`；③ `--skip-hidden` 或 `data_range_has_gaps`/`data_range_has_col_gaps` 按 `data_row_segments`/`data_col_segments` 分段读写；④ `safe_append_col` 仅作候选。

⚠️ **解析 CLI 输出只读 stdout**：数据走 stdout、诊断与警告走 stderr，解析 JSON 时别用 `2>&1` 合流（警告混进去会解析失败），用管道或单独重定向 stdout。命令失败先读 stderr 再调整，别原样重发。

⚠️ **大数据不要灌进上下文**：`+csv-get` / `+cells-get` 都受调用方 Bash / 终端的单命令 stdout 输出上限约束（常见默认约 30000 字符）。默认读全量时，结果超出 stdout 阈值会自动落盘，回执给出 `output_path`——**不要将落盘文件或大表格快照整份读入上下文**，一律用本地 Python 脚本处理并只打印紧凑摘要。结果直接进上下文时，显式给 `--max-chars 25000` 主动截断取样本；需要全量则落盘处理。

> **`complete` 是唯一读全判据**——内联结果与落盘回执都带这个字段（没有单独的 `truncated` 标志，那是同一事实的第二个名字；要做什么看 `note`）。别拿 `warning_message` 的文字当判据：它是上游文案、随语言变化。`--output-path` 只决定落点，不影响读多少。内部分批有任一批重试耗尽时命令以非零码退出，回执 `complete:false` 并给出已完成边界；多子表读取还会用 `unread_sheets` 列出没读到的子表。**不要用文件行数或 `wc -l` 判断读全**——多行文本单元格会让物理行数虚高于逻辑行数。

**`+csv-get` / `+cells-get` / `+table-get` 返回值与落盘解析约定**：

内联 stdout 是 `{ok, data: ...}` 回执（解析前先判 `resp.get('ok')`，失败回执不含 `data` 键，勿直接 `resp['data']` 触发 `KeyError`）；而 `--output-path` 或超阈值自动落盘保存的文件**直接是数据载荷本身，不含外层 `data` 键**。注意：用 `> out.json` 重定向 stdout 时，若响应超阈值，`out.json` 里仍是落盘回执 `{"ok": true, "data": {"output_path": "...", "complete": true}}`，直接取 `d['ranges']` / `d['csv']` 会触发 `KeyError`。Python 统一按两步解包（同时兼容内联、直读 `--output-path` 文件与重定向自动落盘回执）：`raw = json.load(open(path, encoding='utf-8')); d = raw.get('data', raw); d = json.load(open(d['output_path'], encoding='utf-8')) if 'output_path' in d else d`，再按命令取数：`+csv-get` 取 `d['csv']`、`+cells-get` 取 `d['ranges']`、`+table-get` 取 `d['sheets']`（或直接传 `--output-path ./out.json` 避免多一层回执）。随包 `lark_sheet_read_cli.run_sheets()` 已兼容落盘，可复用。
- `csv` — **CSV 数据入口**，标准 RFC4180，可直接喂 csv.reader / pandas。
- `annotated_csv` — 每一逻辑行前加 `[row=N] ` 前缀（N = 真实表格行号）的同一份数据，**仅在显式传 `--include-row-prefix` 时返回**；未传该 flag 时响应不含此键（直接取 `payload['annotated_csv']` 会报 `KeyError`，行号请直接读 `row_indices`）。需要把行号填进下游工具参数时加这个 flag，读前缀比按序推算可靠。
- `col_indices` — **定位列字母唯一入口**。在表头中找到目标字段是第 j 个（0-based），用 `col_indices[j]` 取列字母。**禁止手数逗号**——列数超过 10 时极易 off-by-one（例如把 W 误判为 X）。
- `row_indices` — 与 `csv` 逻辑行一一对应的真实行号数组，返回内容中的表头行也有自己的行号。排除表头只排除对应记录，不从其余行号或已知A1末行再减表头数；数据条数不等于末行行号。不开 `--include-row-prefix` 时行号从这里取，不从 `actual_range` 心算累加。
- `current_region` — 从请求范围向外扩展到空行 / 空列边界的连续区域，可能遗漏后续数据，不能单独作为整表扫描上界，即使未传 `--range`。空表结合返回数据判断；已有业务范围直接复用，边界不明时按下方流程定位，实际读取覆盖仍以 `actual_range` 为准。

### 应用范围沿用实际记录行号

已取得任务所需完整数据时，把记录与返回的 `row_indices` 一起处理，写入、样式或条件格式沿用这些绝对行号；已知末行不因表头层数再次缩短。只有连续且允许覆盖的记录才能合成连续A1范围，隐藏/筛选形成的行号缺口不能用最小包围范围补上。CSV含单元格内换行时用 `csv.reader` 解析逻辑记录，再与行号对应，不用文本行数定位。

下面从现有有序 `row_indices` 构造范围；`excluded_rows` 是同次处理已定位的表头、汇总等非目标行，`first_column` / `last_column` 取实际目标列。条件格式使用全部适用记录，不按当前命中的少数行缩小范围；不为此另读表：

```python
from itertools import groupby

record_rows = (row_number for row_number in row_indices if row_number not in excluded_rows)
application_ranges = []
for offset, group in groupby(enumerate(record_rows), key=lambda item: item[1] - item[0]):
    start_row = end_row = next(group)[1]
    for position, row_number in group:
        end_row = row_number
    application_ranges.append(f"{first_column}{start_row}:{last_column}{end_row}")
```

`application_ranges` 可直接作为支持多范围操作的范围参数，或在既有写入循环中分段使用；空列表表示没有适用记录，不创建规则、不猜造范围。仅改变范围构造，不增加写后回读或核验。

注意：

- `+csv-get` 和 `+cells-get` 默认返回全量；只有显式给了 `--max-chars` 才会截断并带 `has_more`。两者在处理返回数据之前都必须先读 `warning_message`（上游 schema 要求先读它再用其它字段，内含定位与截断续读提示），`+cells-get` 还要用每个 range 的 `actual_range` / `row_indices` / `col_indices` 判断真实位置
- 隐藏行列默认包含在返回结果中（`--skip-hidden=false`），如需只看可见数据设为 `true`。读取原语本身不标注哪些行列被隐藏：若要识别隐藏区间（以决定是否过滤、或如何解读混入的隐藏数据），用 `+sheet-info --include hidden_rows,hidden_cols` 取隐藏行列集合，再结合 `+csv-get` / `+cells-get` 返回的 `row_indices` / `col_indices` 判断每行 / 每列是否隐藏
- 要判断单元格内容是否被行高列宽挤到显示不全（排版检查、调整行高列宽前），给 `+cells-get` 加 `--include truncation`：会按字号 / 自动换行 / 行高列宽估算并返回被截断单元格的 `isRowTruncated` / `isColTruncated`（未返回视为未截断）。有额外计算开销，仅需要时才开

**常见配置错误（必须注意）**：
- **纯值别滥用 `+cells-get`**：仅需显示值用 `+csv-get`（token 约为 `+cells-get` 的 1/5）；原值用 `+cells-get --value-render-option raw_value`；大表由自动落盘的 `output_path` 交本地脚本处理（`scripts/lark_sheet_read_cli.py` 的 `run_sheets()` 已透明处理），需样本才传 `--max-chars`；`has_more=true` 表示主动截断，需完整数据就去掉 `--max-chars` 重读。
- **结构探查与业务取数分开**：已知字段/范围直接复用；结构不明时只补读未知表头层级或目标行标签，不默认扫到物理末列。
- **严禁手数下标 / 逗号 / 拿“序号”当行号**：
  - `+cells-get` 二维数组 `cells[i][j]` 的下标不等于真实表格行列，必用 `ranges[n].row_indices[i]` / `col_indices[j]`；
  - `+csv-get` 为 RFC 4180 CSV（双引号内换行是单元格内容），必须按逻辑记录与 `row_indices` 对应，列字母必用 `col_indices[j]`（禁止手数逗号）；
  - CSV 中“序号/ID/编号”常跳号或重置（前几十行可能因表头偏移巧合相等），**所有下游工具参数的行号一律取 `row_indices[i]`（或 `--include-row-prefix` 的 `[row=N]`）**，禁心算“序号=行号”或“表头+N”。
- **`row_count` 与 `current_region` 都不能直接当纯明细末行**：`+workbook-info` 的 `row_count` 是网格物理行数；`current_region` 可能在空行截断，也可能混入标题、合计（总计）、签名（编制人/审批人）和脚注，边界不明按下方流程确认。

### 确定数据范围的正确流程（边界不明时补读）

排序、筛选、删除或批量写入使用用户指定或已确认的业务范围；已有信息足够时不重复读取。仅在范围不明时，补齐以下信息：

1. **起始行与字段**：读取相关表头及相邻数据，按真实行号识别完整表头层级和首条记录，不固定读取行数。
2. **结束行**：任务覆盖整表且边界未知时，可用不带 `--range` 的 `+table-get` 探测 used range 并按完整性回执取数；超出工具限制时，以物理 `row_count` 为上界分段读取必要字段。中间空白区不证明后面没有数据，未覆盖的部分不能宣称已读全。
3. **业务记录范围**：结合内容与结构区分明细、合计、签名和备注，不只凭名称排除。排序、聚合等需要纯明细时去掉非明细行；美化或用户要求保留的范围仍包含相应合计、备注。只对归属不明的边界补读。

**示例**：`current_region` 返回 `A1:N51`，读取 Row 48~51 发现：

- Row 49: 序号=47, 姓名=xxx, 有正常数据 → ✅ 数据行
- Row 50: "总计", 有合并单元格 → ❌ 汇总行
- Row 51: "总经理：...", "编制人：..." → ❌ 签名行
- **正确数据范围 = A3:N49**（而非 A3:N51）

## Flags

### `+cells-get`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | A1 范围，如 `A1:F10`（不带 sheet 前缀；用 `--sheet-id` / `--sheet-name` 指定 sheet） |
| `--include` | string_slice | optional | 要返回的信息类别，逗号分隔多个。`truncation` 会额外按行高列宽 / 字号 / 自动换行估算每个单元格是否被截断显示，返回 `isRowTruncated` / `isColTruncated`（有额外计算开销，仅排版检查 / 调整行高列宽前才开）（可选值：`value` / `formula` / `style` / `comment` / `data_validation` / `conditional_format` / `truncation`） |
| `--max-chars` | int | optional | 单次返回字符上限。**不传即读全量**——CLI 内部按 1000000 字符分批取回并拼接，返回始终完整。**显式传值则视为要求截断**：只返回该上限内的内容并给出 `has_more`，用于取样本或控制进入上下文的体量（如 25000）。传 0 等价于不传。 |
| `--output-path` | string | optional | 把完整读取结果写入本地路径（如 `./out.json`），文件内容为 data 载荷的 JSON；stdout 只回含 `output_path` / 字节数 / `complete` 的确认信息。读取本身默认就是全量（CLI 内部自动分页拼接），本 flag 只决定落点，不再影响字符上限。结果超出 stdout 阈值时即使不传本 flag 也会自动落盘，路径见回执。 |
| `--skip-hidden` | bool | optional | 跳过隐藏行列，默认 `false` |
| `--value-render-option` | string | optional | 值渲染方式：raw_value 取原始标量，formatted_value 取显示文本，formula 取公式；显式设置优先于 --include formula（可选值：`raw_value` / `formatted_value` / `formula`） |

### `+csv-get`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | optional | A1 范围，如 `A1:F30`（不带 sheet 前缀；用 `--sheet-id` / `--sheet-name` 指定 sheet）。**可省略：缺省读取整个子表**（按表格实际边界裁剪，返回的 actual_range 标注实际读取范围）；大表配合 --max-chars / --output-path 控制体量 |
| `--output-path` | string | optional | 把完整读取结果写入本地路径（如 `./out.json`），文件内容为 data 载荷的 JSON；stdout 只回含 `output_path` / 字节数 / `complete` 的确认信息。读取本身默认就是全量（CLI 内部自动分页拼接），本 flag 只决定落点，不再影响字符上限。结果超出 stdout 阈值时即使不传本 flag 也会自动落盘，路径见回执。落盘的是 data 载荷的 JSON（CSV 文本是其中一个字段），不是直接可用的 .csv 文件。 |
| `--include-row-prefix` | bool | optional | 额外输出带 `[row=N]` 行号前缀的 `annotated_csv`，默认 `false`。主载荷 `csv` 恒为标准 CSV（可直接喂 csv.reader）；行号按 `actual_range` 起始行 + 行序推算，行号不连续时（如 `--skip-hidden`）读 `row_indices`。只有要按字面行号逐行定位、又不想自己算时才开——它会让返回体大约翻倍。 |

_同 `+cells-get`：`--max-chars`、`--skip-hidden`_

### `+table-get`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--sheet-id` | string | optional | 只读该子表（按 id）；省略则读所有子表 |
| `--sheet-name` | string | optional | 只读该子表（按名）；省略则读所有子表 |
| `--range` | string | optional | 读取的 A1 范围；省略则读每个子表的完整 used range（会跨过表中部的整行空行 / 整列空列，不会被截断） |
| `--no-header` | bool | optional | 把第一行当数据而非表头（列名取 col1/col2 …） |

_同 `+cells-get`：`--max-chars`、`--output-path`_

## Examples

### `+csv-get`

以下 `+csv-get` / `+cells-get` 示例要求工作簿与子表两组定位；`+table-get` 的子表定位可选，见其调用说明。

示例：

```bash
# 简单读：示例为兼容旧版而显式传入目标；range 的 Sheet1! 前缀不能替代选表
lark-cli sheets +csv-get --url "https://example.feishu.cn/sheets/shtXXX" --sheet-name "Sheet1" --range "A1:F30"

# 按原表名定位，请求保留 sheet_name，不做模糊匹配
lark-cli sheets +csv-get --spreadsheet-token shtXXX --sheet-name "销售明细" --range "A1:F30"

# 全量读：省略 --range 即读整个子表，无需先查行列数；文件是 JSON，不是裸 CSV
lark-cli sheets +csv-get --spreadsheet-token shtXXX --sheet-name "销售明细" --output-path ./out.json
```

输出契约（envelope.data）：

- `csv` — 标准 CSV 主入口；`annotated_csv` — 含 `[row=N]` 前缀的同一份数据，仅 `--include-row-prefix` 时返回
- `col_indices` / `row_indices` — 列字母 / 行号映射数组
- `current_region` — 请求范围扩展出的连续块的 A1 范围，不是整表扫描上界；内联结果取 `data.current_region`，落盘文件取顶层 `current_region`，不以 `head -c` 截断 JSON。
- `actual_range` — **本次实际读到的 A1 范围**。续读 / 校验覆盖度一律以它为准：`actual_range` 小于请求范围时，哪怕 `has_more=false` 也说明只拿到部分窗口，不能把 `row_count` 当成"已读全"
- `row_count` / `col_count` — **本次返回的行 / 列数**（= `actual_range` 的尺寸，随 `--range` 变），**不是整表物理总行列数**；整表物理尺寸取 `+workbook-info`
- `has_more` — 仅在显式给了 `--max-chars` 时才可能为 true，表示本次按你要求截断了；不传 `--max-chars` 时恒为 `false`（已读全量）。它不反映整表边界——覆盖到哪里一律看 `actual_range`

> 要按列类型结构化读出（喂 DataFrame、或 round-trip 回 `+table-put`）用 `+table-get`（见下）；`+csv-get` 给的是带 `[row=N]` 前缀的纯值快照，下游需要行号/列坐标时直接从前缀与 `col_indices` 取。

### `+cells-get`

`+cells-get` 的 `--range` **必填**（不能像 `+csv-get` / `+table-get` 那样省略 `--range` 读整表）；不确定范围时先用 `+csv-get` 或 `+table-get` 确定边界后再传 `--range`。

示例：

```bash
# 读 A1:F10 的公式 + 样式，显式传入已确认目标以兼容旧版（有图案时 cell_styles 返回 fill_pattern_type，有显式前景色时同时返回 fill_pattern_color，省略颜色表示自动）
lark-cli sheets +cells-get --url "https://example.feishu.cn/sheets/shtXXX" --sheet-name "Sheet1" \
  --range "A1:F10" --include formula,style
```

> ⚠️ 调用方在 `cells[i][j]` 中**不能**用下标推真实行列：必须读 `ranges[n].row_indices[i]` / `ranges[n].col_indices[j]`。若传了 `--output-path` 或用 `>` 重定向触发自动落盘，按两步解包兼容读取：`raw = json.load(open(path, encoding="utf-8")); d = raw.get("data", raw); d = json.load(open(d["output_path"], encoding="utf-8")) if "output_path" in d else d; rng = d["ranges"][0]`。

### `+table-get`（飞书 → DataFrame，类型保真读出）

`+table-put`（写入侧，见 write-cells reference）的镜像：把表格读回与 `--sheets` 完全同构的 typed 协议（`sheets[]` + `columns:[列名]` + `data:[[行]]` + `dtypes:{列名:pandas_dtype}` + `formats?:{列名:number_format}` + `range`），可直接喂回 `+table-put` 或一行还原 DataFrame。

**默认（不带 `--range`）先按整张子表物理网格探测 used range**：可跨过表中部空行 / 空列定位真实数据边界，再读取该区域。不传 `--max-chars` 时读全量；显式给了才截断，此时 `truncated=true` / `complete=false` 表示只有部分数据，去掉 `--max-chars` 重读即可。每个子表的 `range` 只表示本次目标区域，不能单独证明内容已完整返回。

列类型从每列 `number_format` 推断（日期格式→`date`/`datetime64[ns]`、数值→`number`/`float64`、bool→`bool`），`date` 列的序列号转回 ISO `yyyy-mm-dd`——日期、数字往返不丢类型。**列类型只在该列所有非空值一致时才定（`number` / `date` / `bool`）；一列混了类型（如数字列混入「暂无」、日期列混入裸数字）会降为 `string`（dtypes 输出 `object`），让 `dtypes` 与 `data` 里每个值自洽——能 round-trip 回 `+table-put`、不让 pandas `astype` 崩。降级是无损的（脏值原样保留为文本）；若要把零星脏值转成数值列，交给调用方在 pandas 侧做（`to_numeric(errors='coerce')`），那里原始值仍在、可追溯。** 默认读所有子表、第一行当表头（`--no-header` 把首行当数据、列名取 `col1` / `col2` …）。

```bash
# 默认读所有子表 → sheets[]（与 +table-put 的 --sheets 同构，可喂回或转 DataFrame）
lark-cli sheets +table-get --url "<表URL>"
# 可选：--sheet-name / --sheet-id 限定只读某一个子表（不给则读全部）
lark-cli sheets +table-get --url "<表URL>" --sheet-name "销售"
```

#### 输出 → DataFrame（用 `sheet_to_df` helper）

输出形状对齐 pandas split：`columns` 是列名数组、`data` 是二维数据、`dtypes` 是 `{列名: pandas_dtype_str}` 映射；子表级 `truncated` 与回执的 `complete` 说明覆盖度。未截断时可直接喂给 `pd.DataFrame(...).astype(...)`。本 skill 提供 [`scripts/lark_sheets_df.py`](../scripts/lark_sheets_df.py)：

```python
import sys; sys.path.insert(0, "scripts")  # cwd 不在 skill 根时改成 scripts/ 的实际路径
from lark_sheets_df import sheet_to_df

# 单 sheet（兼容内联、--output-path 与超阈值自动落盘回执）
d = out.get("data", out)
if "output_path" in d:
    d = json.load(open(d["output_path"], encoding="utf-8"))
df = sheet_to_df(d["sheets"][0])

# 多 sheet——按名字取
sheets = {s["name"]: sheet_to_df(s) for s in d["sheets"]}
df_sales = sheets["销售"]
```

> 显示格式（千分位、百分比、自定义日期）在 `sheet["formats"]`，pandas 不消费；改完数据 round-trip 回去时透传给 `+table-put` 即可，飞书侧显示不变。

#### round-trip：读 → 改 → 写回（写读对偶）

多表字段不同且已取得完整 `columns/data` 时，仓库版的 `scripts/sheet_data.py` 可直接对齐字段并集，表头与数据共用列序；源字段按完整表头或列位置消除重名，明确裁列才用各源 `omit`。已有等价映射直接复用；二进制内嵌版无脚本时在现有循环维护同一映射。模块只转换当前数据，不打开或重建工作簿；下面的列定义与行迭代器交给已有写入路径。

```python
import sys; sys.path.insert(0, "scripts")  # cwd不在skill根时填本次实际scripts路径
from sheet_data import MappedTable

table = MappedTable([{"fields": s["columns"], "rows": s["data"]} for s in source_tables])
columns = table.fields
rows = iter(table)  # 只消费一次；输出仍按原CLI路径写入，派生计算用公式
```

`sheet_to_df` 和 `df_to_sheet` 一对镜像 helper（[`scripts/lark_sheets_df.py`](../scripts/lark_sheets_df.py)）让 round-trip 三段读 / 改 / 写各一行（整表回写或写新子表；若仅局部改数且需保留原逐格样式/公式，改用不带 `cell_styles` 的 `+cells-set --writes`）：

```python
import json, subprocess
import sys; sys.path.insert(0, "scripts")  # cwd 不在 skill 根时改成 scripts/ 的实际路径
from lark_sheets_df import df_to_sheet, sheet_to_df

# 1. 读（兼容内联、--output-path 与超阈值自动落盘回执）
out = json.loads(subprocess.check_output(
    ["lark-cli","sheets","+table-get","--url",URL,"--sheet-name","销售"]))
d = out.get("data", out)
if "output_path" in d:
    d = json.load(open(d["output_path"], encoding="utf-8"))
sheet = d["sheets"][0]
df = sheet_to_df(sheet)

# 2. 改（pandas 操作）
df["营收"] = df["营收"] * 1.1

# 3. 写入新结果子表（formats 是飞书侧显示格式，pandas 不消费，透传保留显示；已有表需保原样式时改用 +cells-set）
payload = {"sheets": [df_to_sheet(df, "销售_调整", formats=sheet.get("formats"))]}
subprocess.run(["lark-cli","sheets","+table-put","--url",URL,"--sheets","-"],
               input=json.dumps(payload).encode(), check=True)
```

`sheet_to_df(sheet)` 消费 `(columns, data, dtypes)`，`df_to_sheet(df, name, formats=...)` 重新生成同样三个字段——读 / 写完全对偶，只有 `formats` 需要手工透传一次。

===== 全文完（共 281 行）=====
