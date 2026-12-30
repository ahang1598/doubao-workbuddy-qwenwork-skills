# Lark Sheet Write Cells

## 写入边界

1. **授权范围与原表保护**：写入前明确目标起止行列号并核对授权范围；未授权扩列时不在原表相邻空列新增中间辅助列（含隐藏列；优先公式内联或留在本地工作文件）。新增关联列紧邻基准列，保留既有字段名、列序、非目标字段原值与文本类型，不把描述拼回标签列或合并空白输入列。
2. **派生产物落点**：用户指定落点或模板已有待填字段时按位填写；无对应落点时，单个派生列追加到目标表块有效字段右侧，独立汇总或大块结果新建子表。目标表块末字段以表头和数据中最右有值列确定（`current_region` 不能单独作为整表扫描上界，不把其他表块、`column_count`/`max_column` 或右侧空白当末字段）。已有读取结果足够确认落点与占用时直接复用；完整范围未知时用不带 `--range` 的 `+table-get` 获取 used range，超出工具上限则以物理网格为界分段读取必要字段，局部定位不足用 `+sheet-info`/`+csv-get` 补读。

**用户指定字体时先查再设**：先按 `references/lark-sheets-workbook.md` 的 `+font-list` 按名称或别名匹配目标样式，再取其 `styles[].write_value` 写入 `font_family`（不把检索别名直接写入；用户原名与 `write_value` 一致时原样保留，含中文，不擅自换字体）。

## 新增列 / 新增行的样式继承

新增列/行/结果区先铺样式再写值；已有待填区仅补内容时保留原样式（是否属待填模板不明时先 `+cells-get --include style` 核对，不能凭值为空判新区域）。

- **表头与合并区对齐**：新增辅助列表头对齐真实字段表头行（区分上方合并标题、多层表头与首条数据行），继承相邻表头字体、对齐、底色与边框，公式从首条数据行起填。同报表新增列需核对横跨全表的标题/分节/说明合并区是否扩展到新边界，不合并字段表头或分列数据区。
- **快捷复制格式（新区域或明确要求继承格式时）**：用 `+range-copy --paste-type formats` 只复制样式不动值（`--target-range` 仅填左上角锚点，目标尺寸由源区域决定；铺满整列则源区域覆盖整列；参数见 `references/lark-sheets-range-operations.md`）：

```bash
# 新列 D：把 C1:C100 样式铺到 D1:D100
lark-cli sheets +range-copy --url "<表格URL>" --sheet-name "<真实表名>" \
  --source-range "C1:C100" --target-range "D1" --paste-type formats

# 新行 20：把 A19:Z19 样式铺到第 20 行
lark-cli sheets +range-copy --url "<表格URL>" --sheet-name "<真实表名>" \
  --source-range "A19:Z19" --target-range "A20" --paste-type formats
```

- **精确手动继承**：先 `+cells-get --include style` 读原样式，再在 `+cells-set --cells` 随值写回所需且可主动设置的 `cell_styles`（跨引擎先核单位见 `references/lark-sheets-visual-standards.md`；主动设字号须在 1..409 pt 且 0.5 pt 步长，保留超出范围/步长的历史 `cell_styles.font_size` 用 `+range-copy --paste-type formats`），需覆齐：① `font_family`/`font_size`/`font_weight`/`font_color`/`font_style`；② `horizontal_alignment`/`vertical_alignment`；③ `number_format`；④ `cell_styles.background_color`（源格带图案填充一并继承 `cell_styles.fill_pattern_type` 与显式 `cell_styles.fill_pattern_color`，`+cells-set --cells`、`+cells-set-style` 与 `+styles-put --styles` 均支持）；⑤ `border_styles`；⑥ **`merged_cells`**（续写必查 `+sheet-info --include merges`，原行跨列合并需单独调 `+cells-merge` 落地；涉 `+cells-merge`/`+cells-unmerge`/`+cols-resize`/`+rows-resize`/`+range-sort` 须同轮并行 Read `references/lark-sheets-range-operations.md`）。
- **新建区域反模式**（已有待填格只补内容不按此刷样式）：新建表头格只传 `{"value":"四级菜单"}` 丢加粗居中；新公式列只传 `formula` 丢对齐与数字格式。

## 长数字防科学计数法与类型选择

可能产生 ≥12 位整数或高精度小数的数值列，须显式设 `number_format` 防止飞书转科学计数法丢精度：

| 场景 | 必加 `number_format` |
|---|---|
| 编号（订单/身份证/单据号） | 文本写入并设 `"@"`（仅改显示格式不能防数值丢精度） |
| 金额 / 千分位 | `"#,##0.00"` |
| 百分比 | `"0.00%"` |
| 数量 / 计数 | `"0"` |
| 日期 | `"yyyy-mm-dd"` 或 `"yyyy/m/d"` |

> **数字 vs 文本按数据本质二选一（与当前是否计算无关）**：金额/百分比/比率/计数/度量一律按**数字**写入（百分比存 `0.54` + `number_format:"0%"`，不设 `@` 或拼 `"$1,234.50"`/`"54%"` 文本走 `+csv-put`）。编号 `001`、规格 `3-1`、点分标签 `12.10`、证件/电话/单据号等**标识符**按**字符串**写入（`+table-put` 设 `dtypes:"object"` 或 `+cells-set` 配 `number_format:"@"`）保前导零/尾零。

- **typed 列显式声明**：量值/日期/布尔/排序聚合列在 `+table-put` 的 `dtypes` 逐列声明并用 `formats` 控显；纯文本/标识符可全声明 `object`。mixed 列保留原值并增清洗结果/失败标记，统计总数/成功/失败/空值，均值/比例说明分母、禁静默丢弃失败值。
- **追加数据**：普通表尾追加用 `+table-put` 的 `mode:"append"`（可同批带 `--styles`）；需中间物理插行、扩展合并结构或严格继承原行边框/字体/对齐时，用 `+dim-insert --inherit-style` 或 `+range-copy --paste-type formats` 铺样式后以不带 `cell_styles` 的 `+cells-set` 写入。

## 使用场景

覆盖 5 个写入 shortcut（下拉列表见 `references/lark-sheets-dropdown.md`）：

> ⚠️ **计算结果默认写公式，不写静态值**：可计算的数字/统计/排名/占比默认写公式，不硬编码 Python 计算值。查找无命中用 `COUNTIF(...)=0` 显式分支返回空或“未匹配”，不用外层 `IFERROR(..., "")` 掩盖数组或跨引擎报错。例外仅限原始输入值、固定常量或用户明确要求静态结果。修旧公式须对照列标题、业务含义与下游依赖确定符号方向与逻辑；需保留联动的原地调整先在允许位置保留原值再写引用公式，自引用不是静态化理由。完整表述见 `references/guide-execution-flow.md` §1 第 3 条。

| 场景 | shortcut | 要点 |
|---|---|---|
| 已有小规模纯文本 CSV（无类型歧义） | `+csv-put` | 传 CSV + `--start-cell` 自动扩容；含逗号/引号公式需 RFC 4180 转义易错位，改用 `+cells-set`；金额/百分比文本或 `001`/`12.10` 标识符禁裸走 |
| 含数值/日期/百分比/计数语义的成表写入（DataFrame/dict/Counter/list） | `+table-put` | typed 协议每项必含 `name/columns/data`，可选 `start_cell/mode/header/allow_overwrite/dtypes/formats`；类型保真且一次写多 sheet；不支持公式，版式装不下或已有区局部补值保原样式改用 `+cells-set` |
| 含公式/样式/批注/图片/富文本，或已有区局部补值保留逐格样式 | `+cells-set` | 唯一支持完整富字段；仅补内容不带 `cell_styles`，多列/多区合入单次 `--writes` |
| 单区域仅改样式不动值/公式 | `+cells-set-style` | 样式字段（含图案填充）拍平为独立 flag；多区域成套改样式用 `+styles-put` |
| 单 cell 嵌入图片 | `+cells-set-image` | 参数比 `+cells-set` 简短 |
| **新建子表 / 整表成套美化**（含纯文本表） | `+table-put --sheets … --styles …` | 一步写值+全套样式（底色/边框/列宽/行高/合并），缺 sheet 自动新建，省多次往返 |

**只提交本轮变更**：编辑已有表只提交本轮改动的坐标与属性；非连续目标用 `--writes`，不凑矩形填 `""`/`null`。翻译/分类等分块结果保留真实行号按连续行段批量写回，跳过行不压紧；插列后按生效坐标落格，不回写原文；仅改样式不回写值，已有公式区不以 CSV 求值结果覆盖。

## `+cells-set` 写入要点

`--cells` 搭配 `--range` 时为二维数组（行 × 格，单格也是 `[[{"value":…}]]`）：裸 `--range A1`（或 `--start-cell`）为左上角**锚点**，落区由 `--cells` 行列数决定；矩形 `A1:B2` 为**边界**（数组小则收窄、大则拒绝）。

## 依赖 AI 公式结果时取值与回写

仅用户要求 AI 计算结果或下一步依赖该值时走本节；只需写入公式时成功回执即交付，不因使用 AI 公式另加核验步骤。
- **固定回写映射**：在工作文件保留源记录键 / 原坐标、AI 公式单元格、授权目标单元格的一一对应（不按筛选后序号推算，不写回标签列）。
- **按需等待并取值**：写入后按等待提示用 `+cells-get --include formula` 只取依赖范围的原始标量 `value`；pending 保留公式继续等待，不重写公式；无法确认结果已就绪或调用失败时停止依赖步骤并说明未完成范围。
- **仅回写就绪结果**：按映射用 `+cells-set --writes` 写回授权目标（如百分比显示 `40%`、原值数值 `0.4` 回写数值 `0.4` 而非字符串 `"40%"`）；pending 或结果类型无法确认时不生成该格的静态写入。

```bash
lark-cli sheets +cells-get --url "<表格URL>" --sheet-id "<结果子表ID>" --range "H2:H20" --include formula
lark-cli sheets +cells-set --url "<表格URL>" --sheet-id "<目标子表ID>" --writes @./ai-results.json
```

**普通清空内容用 `+cells-clear`**（见 `references/lark-sheets-range-operations.md`），保留格式加 `--scope content`：

```bash
lark-cli sheets +cells-clear --url "<表格URL>" --sheet-name "Sheet1" \
  --range "A1" --scope content --yes
```

允许覆盖时，`+cells-set` 内容字段三种语义（如 `'[[ {"value":null},{"value":""},{} ]]'`：A1 清空、B1 写空串、C1 保留；勿用空串/null 占位跳过）：

| 单元格输入 | 内容变化 |
| --- | --- |
| `{"value":null}` | 清除旧值或公式，保留未指定的样式 |
| `{"value":""}` | 写入空字符串，与真正的空单元格不同 |
| `{}` 或只传 `cell_styles` 等非内容字段 | 保留原值或公式，只更新明示属性 |

> **单元格图片 vs 浮动图片**：绑定某条记录/随行排序增删的图（凭证/证件照/每行配图）用本工具**单元格图片**（`+cells-set-image` 或 `rich_text` 的 `type:"embed-image"`）；自由装饰图（logo/水印/封面）才用浮动图片（`references/lark-sheets-float-image.md`）。

**批量写入按改动属性分流**（不逐行调用）：
- **内容+样式均可被模板覆盖**：在数据首行（如 `H2`）写模板再 `--copy-to-range "H2:H100"` 或 `"H:H"`，公式引用自动平移。⚠️ 模板 `--range` 只取数据行（如 `H2`，禁含表头如 `H1:H2`），否则表头会周期性重复平铺；目标为空不代表原样式可覆盖。
- **仅改内容保留逐格样式**：按目标坐标生成值/公式，用不带样式字段的 `--writes` 合批写入。
- **仅改样式保留值/公式**：用 `+cells-set-style` 或 `+styles-put`，勿用 `--copy-to-range`。

**批量插图分段执行**：按宿主执行限制分段处理，不在单个长脚本中持续写入；按子表和单元格保存逐项成功回执，不以整批状态推断逐项结果。鉴权失败时停止无效重试，仅在取得有效凭证后恢复未完成部分，跳过已确认成功项；结果不明项不盲目重写，无法恢复时如实说明，不擅自减少用户要求的数量。

💡 **多个不连续区域 / 跨表写入用 `--writes`**：同一工作簿内，坐标和内容已定、互不依赖且写入选项一致的区域合成一次提交（fail-fast，失败后先回读再补发；勿拼 `+batch-update` 或逐格多次调用）。每项 `{sheet_name, range, cells}`（省略 `sheet_name` 取顶层定位）；单格项可直接写 `value`/`formula`（如 `--writes '[{"range":"B8","formula":"=SUM(B4:B7)"},{"range":"A10","value":"00123"}]'`，可同项带 `cell_styles`/`border_styles`，但矩形仍须用 `cells` 二维数组且不能与单格内容同传；`--print-schema --flag-name writes` 查规范结构）。只有确需改样式时才传样式字段或追加 `+styles-put`。

```bash
lark-cli sheets +cells-set --url "..." --writes - <<'JSON'
[
  {"sheet_name":"明细","range":"D5","cells":[[{"formula":"=IFERROR(C5/B5,0)"}]]},
  {"sheet_name":"汇总","range":"B3","cells":[[{"formula":"=SUM(明细!C:C)"}]]}
]
JSON
```

- **坐标数组形态**：输入逐项带 A1 坐标时，也支持 `--cells '[{"cell":"A2","value":"00123"},{"range":"C5","formula":"=SUM(C2:C4)"}]'`（未指定格保留，跨表可用 `'明细表'!A2`）；勿同传 `--range`/`--start-cell`/`--copy-to-range`/独立公式 flag，单格用 `value`/`formula`、矩形用项内 `cells`/`values`，在 `+batch-update` 中仍拆为 `range + cells`。
- **公式迁移**：来自 Excel 或含数组场景的公式，先按 `references/lark-sheets-formula-translation.md` 改写再写入。
- **样式部分合并**：`+cells-set-style`/`+styles-put` 及 `cell_styles`/`border_styles` 只更新显式传入属性（`border_styles` 按边合并，单改 `top` 保留其余三边；多维度美化优先一次 `+styles-put`；全新行无底边仍须显式传全所需边）。
- **图案填充例外**：图案可与纯底色共存，但设置图案会清除该格已有渐变（传 `"none"` 不会恢复原渐变；需保留渐变时勿设置图案）。更换 `fill_pattern_type` 时省略 `fill_pattern_color` 会重置为自动色，需保留显式前景色时先回读并一并传入。仅改前景色要求每个目标格已有图案；使用 `--copy-to-range` 时，若主区域或前一个复制区域已给同一格设置图案类型（含 `"none"`），后续覆盖该格时同时传类型与颜色，或调整范围避免错位重叠。
- **按依赖和载荷拆批**：生成 JSON 可分块，汇到 `--writes @./writes.json` 提交，不按固定行数拆请求。达到 `--writes` 项数或单次载荷限制时拆批；后一步需等前序回执或读取结果时按依赖顺序执行。
- **常见坑**：① `--cells` 不可传字符串化 JSON；② `--allow-overwrite` 默认 `true`，保护非空加 `--allow-overwrite=false`；③ 合并单元格只写左上角（或先调整/取消合并）；④ `+csv-get` 中双引号包裹的多行字段是一个逻辑行，构造 `range` 按逻辑行号计算，不按物理换行计数。

**公式书写与报错处理**：
1. 区分真实公式错误与普通文本错误码：`#NAME?` 查函数名、`#VALUE!` 查类型、`#REF!` 查引用、`~CIRCULAR~REF~` 查闭环。
2. 飞书支持 `UNIQUE`/`FILTER`（非 `DISTINCT`）；需随源表新增分类动态扩展的汇总标签列优先用 `=UNIQUE(...)`，大数据量分组也可用 `+pivot-create`。
3. 聚合公式引用范围避开目标单元格自身及传递依赖（如 C3 写 `SUMIF(B:B,...,C:C)` 命中自身触发 `~CIRCULAR~REF~`，应排除自身或缩范围）。
4. `LEFT`/`MID`/`FIND`/`SUBSTITUTE`/`TEXTSPLIT` 按实际源格式设计分支，未命中区分合法空值/输入异常/规则缺口，不改源文或静默静态化。
5. 公式范围与指令字面对齐（“F 至 L 列求和”即 `SUM(F2:L2)`，不漏多错列）。
6. **`formula_errors` 定位修复**：回执含 `formula_errors: [{cell, formula, error_type, detail}]` 时，`compile_failed` 多为语法错（飞书不支持数组下标 `[1]`，改用 `INDEX(<数组>, N)`），`non_formula` 表示 `=` 未解析为公式。结合输入类型与依赖定位根因，仅一并修复同根因受影响的本轮公式，其余正常区不动；修复通过即继续任务，不借机全表复验。

**按完整目标表块范围判定新增行**。仅超出 `current_region` 不能判为新增，空行后的已有明细和汇总行保留原样式。真正新增的行默认无边框，需补边框时避免用 `{}` 跳过。
- **汇总行双重判定**（同时满足，单格参考/逐行派生列不算，用户明确不加粗按意图）：① 语义含“合计/汇总/总计/底部总计/表尾追加聚合”；② 整行均做聚合公式（`SUM/AVERAGE/COUNT/MAX/MIN/SUBTOTAL`）。
- 命中时按 `references/lark-sheets-visual-standards.md`「1A. 添加汇总行」配齐加粗/底色/上边框，先写值再整行 `+cells-set-style`/`+styles-put`，或同批每格（含空位）显式带 `cell_styles` + `border_styles`。

## 富文本单元格（`rich_text`）

带显示文本的超链接、@人、@文档走 `cells[].rich_text` 数组（不可传普通字符串；完整字段见 `+cells-set --print-schema --flag-name cells`）：
- **超链接**：`{"type":"link","text":"飞书","link":"https://www.feishu.cn"}`（纯 URL 直接写普通字符串；`link` 须完整网址，不用裸 `子表名!A1` 冒充内部跳转，不批量替换已有内部位置链接）。
- **@人**：`{"type":"mention","text":"@张三","mention_token":"ou_xxx","notify":false}`（`mention_token` 须传 `open_id`/`union_id`，禁短 `user_id` 或姓名；仅同租户、单次 ≤50 人；`notify` 默认 `true`，不发通知显式传 `false`）。
- **@文档**：`{"type":"mention","text":"文档标题","mention_token":"shtXXX","mention_type":3,"link":"https://example.feishu.cn/sheets/shtXXX"}`（必传 `mention_type` 与 `link`，枚举见 `--print-schema`）。
- 段内 `style` 仅控字色/字体/字号/字重/字形/文字线条（`font_line:"underline-line-through"` 双开，`"none"` 清除）；背景/对齐/换行/数字格式放 `cell_styles`。同格编辑 `rich_text` 时回传编辑后的完整段列表，给要保留字号的段带上读回的 `style.font_size`；无需再次通知时给沿用的 @ 人段传 `notify:false`。若沿用的 @ 人段读回的是存量短 `user_id`，写入前会因非法 `mention_token` 被拒绝：先确认是同一人并解析为可写的 `open_id`（`ou_` 开头）或 `union_id`（`on_` 开头）再回写；无法确认人员身份时保留原格，不得删掉已有 @ 人段。历史非半磅字号仅限在原格沿用，不能用 `--copy-to-range` 等方式复制到不含该字号的目标格。
- ⚠️ `rich_text` 会**忽略**同格 `value`，且与 `formula`/`multiple_values` 互斥（可叠加 `cell_styles`/`note`）。下拉列表统一见 `references/lark-sheets-dropdown.md`。

## Flags

### `+cells-set`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | xor | 写入区域（A1 格式）。与 `--writes` 二选一（单区域用 --range+--cells，多区域用 --writes） |
| `--cells` | json(@/-) | xor | JSON：2D 数组 `[[{cell},...],...]`；裸 `--range A1`（或 `--start-cell`）是左上角锚点，写入范围按本数组的行列数推断；`--range` 写成矩形（`A1:B2`）则是边界——本数组比它小会收窄，比它大会被拒绝。每个 cell 可含 `value` / `formula` / `multiple_values` / `cell_styles` / `note` / `rich_text`（含 `type="embed-image"` 单元格嵌图）等。向启用多选的下拉单元格写入选中值时，必须用 `multiple_values:[{"value":...}]`，不要把多个选项用逗号拼成一个 `value`；完整字段跑 `--print-schema` |
| `--writes` | json(@/-) | xor | 多区域写入 JSON 数组（最多 100 项），每项 `{sheet_name\|sheet_id, range, cells}`——**跨 sheet 的项把 sheet 定位写在项里**（与 +batch-update 子操作、+styles-put 项同惯例），项内没写则取顶层 `--sheet-name` / `--sheet-id`，cells 结构同 `--cells`（二维数组，可逐格带 cell_styles/border_styles）。整批展开为**单次批量提交**（fail-fast，失败后先回读再补发），支持跨 sheet；典型场景：批量修复散布多处的公式、跨表同构写入——不要为此拼 +batch-update 的 --operations。与 `--range`+`--cells` 二选一；范围级统一样式不在此做，写完接 +styles-put |
| `--allow-overwrite` | bool | optional | 允许覆盖非空 cell（默认 true）；设为 false 时遇非空 cell 报错 |
| `--copy-to-range` | string | optional | 复制范围（A1 表示法）：把 --range 中 --cells 写入的内容（值/公式/样式，取决于实际传入字段）复制到该区域，公式引用自动平移（如 C2=B2 → C3=B3）。适合先写一行/一块模板再扩展填充整列/整区域（如 --range A1:G1 写模板、--copy-to-range A1:G100 填充 100 行）。支持整行 3:6、整列 C:E、到列尾 D3:D、到行尾 D3:3；支持英文逗号分隔多个目标区域，如 C1:D2,E5:F6 |

### `+cells-set-style`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | 目标范围（A1 格式，如 `A1:B2`） |
| `--background-color` | string | optional | 背景颜色（十六进制，如 `#ffffff`） |
| `--fill-pattern-type` | string | optional | 单元格图案填充样式（画在背景色之上）；传 `none` 清除已有图案并保留背景色；只传本字段时图案颜色为自动（可选值：`none` / `mediumGray` / `darkGray` / `lightGray` / `darkHorizontal` / `darkVertical` / `darkDown` / `darkUp` / `darkGrid` / `darkTrellis` / `lightHorizontal` / `lightVertical` / `lightDown` / `lightUp` / `lightGrid` / `lightTrellis` / `gray125` / `gray0625`） |
| `--fill-pattern-color` | string | optional | 图案填充前景色（不透明 6 位十六进制，如 `#C00000`）；省略时为自动颜色；只传本字段时沿用目标格已有图案样式（目标单元格无图案时会报错），不能与 `--fill-pattern-type none` 同时传 |
| `--font-color` | string | optional | 字体颜色（十六进制，如 `#000000`） |
| `--font-family` | string | optional | 字体名称（如 `Arial`、`微软雅黑`） |
| `--font-size` | float64 | optional | 字体大小（pt/磅，范围 1..409，按 0.5 步长；例：10、10.5、12） |
| `--font-style` | string | optional | 字体样式（可选值：`normal` / `italic`） |
| `--font-weight` | string | optional | 字重（可选值：`normal` / `bold`） |
| `--font-line` | string | optional | 字体线条样式。传 none 清除下划线和删除线。（可选值：`none` / `underline` / `line-through` / `underline-line-through`） |
| `--horizontal-alignment` | string | optional | 水平对齐（可选值：`left` / `center` / `right`） |
| `--vertical-alignment` | string | optional | 垂直对齐（可选值：`top` / `middle` / `bottom`） |
| `--word-wrap` | string | optional | 换行策略（可选值：`overflow` / `auto-wrap` / `word-clip`） |
| `--number-format` | string | optional | 数字格式（例：文本 `@`、数字 `0.00`、货币 `$#,##0.00`、日期 `mm/dd/yyyy`） |
| `--border-styles` | json(@/-) | optional | 边框配置 JSON：`{ top: {style,weight,color}, bottom: ..., left: ..., right: ... }`；4 方向结构相同。style = 线型（solid\|dashed\|dotted\|double\|none）；weight = 粗细（thin\|medium\|thick —— 字符串，不是像素数字）；color = 十六进制如 #000000。`{ all: {...} }` 一次设置四边。用此 flag 选择边；--border-color / --border-weight 仅补充显式选择的边框属性 |

### `+cells-set-image`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | 目标单元格（A1 格式，必须单 cell，如 `A1`；起止 cell 须相同） |
| `--image` | string | required | 本地图片路径（支持 PNG / JPEG / JPG / GIF / BMP / JFIF / EXIF / TIFF / BPG / HEIC） |
| `--name` | string | optional | 图片文件名（含扩展名）；省略时取 `--image` 的 basename |

### `+csv-put`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--start-cell` | string | required | 目标区域起点 A1（如 `A1`、`B5`，不带 sheet 前缀；用 `--sheet-id` / `--sheet-name` 指定 sheet）；必须是单个单元格，不接受范围写法；终点按 CSV 实际行列数自动推断 |
| `--csv` | text(@/-) | required | RFC 4180 CSV 文本；可写值或公式（以 = 开头的单元格按公式计算）；不带样式 / 批注 / 图片，需要这些用 +cells-set。 |
| `--allow-overwrite` | bool | optional | 允许覆盖（默认 true）；设为 false 时若目标非空报错 |

### `+table-put`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--sheets` | json(@/-) | required | Typed 表格协议（pandas-DataFrame-shaped）JSON：顶层 `{"sheets":[...]}`，每个数组项是一张子表 `{name, start_cell?, mode?, header?, allow_overwrite?, columns:["colA","colB",...], data:[[...]], dtypes?:{colA:pandasDtype, ...}, formats?:{colA:numberFormat, ...}}` —— `name` 与外层 `sheets` 数组都不可省。Agents 用 `scripts/lark_sheets_df.py` 的 `df_to_sheet(df, name)` 一行把 DataFrame 转成一项（多子表就 list 拼起来再包 `{"sheets":[...]}`）。`dtypes` 值是 pandas dtype 字符串（`int64`、`float64`、`Int64`、`bool`、`boolean`、`datetime64[ns]`、`object`、...），CLI 端映射成内部 string/number/date/bool —— 省略 `dtypes` 时该列按文本写入（适合原始 CSV-shaped 数据）。`formats[col]` 是 Excel number_format 字符串（如 `#,##0.00`、`0.0%`、`yyyy-mm`）；缺省时 date 列用 `yyyy-mm-dd`，string 列用文本格式 `@`。 |
| `--styles` | json(@/-) | optional | 类型保真写入后再应用的视觉处理操作 JSON：顶层 `{styles:[...]}`，每项对应一个被写入的子表、含 `name`，并至少给 `cell_styles` / `row_sizes` / `col_sizes` / `cell_merges` 之一。`cell_styles` 用 A1 单元格 range + 扁平样式字段（字段同 +cells-set-style，含 number_format / 颜色 / 对齐 / border_styles）；row/col sizes 用行/列范围 + type/size；merges 用单元格 range + 可选 merge_type。styles 数组的长度/顺序/name 必须与被写入的子表对应（与 --sheets.sheets 一一对应）。完整 cell_styles 字段结构跑 `+table-put --print-schema --flag-name styles`。 |

## Schemas

> 顶层字段速查；深层见示例或 `--print-schema`。

### `+cells-set` `--cells`

_【维度】行列数必须与 range 完全一致：'A1:C2'→[[_,_,_],[_,_,_]]（2行×3列），'B5:B7'→[[_],[_],[_]]（3行×1列），'A1'→[[_]]（1×1）_

**二维数组项**（类型 object）：
- `value` (oneOf?) — 单元格值（文本、数字、布尔）
- `formula` (string?) — 以 '=' 开头的单元格公式（例如：'=SUM(A1:A10)'）
- `note` (string?) — 单元格批注/备注
- `cell_styles` (object?) — 单元格样式属性，包括字体、颜色、对齐方式和数字格式 { font_color?: string, font_family?: string, font_size?: number, font_weight?: enum, font_style?: enum, …共 13 项 }
- `border_styles` (object?) — 单元格边框配置，含 top/bottom/left/right 四个方向，每个方向的结构相同（见 top） { top?: object, bottom?: object, left?: object, right?: object }
- `rich_text` (array<object>?) — 富文本内容 each: { type: enum, text: string, style?: object, link?: string, mention_token?: string, …共 17 项 }
- `multiple_values` (array<object>?) — 多值内容，用于支持多选的列表验证单元格 each: { value: oneOf, format?: string }
- `data_validation` (object?) — 数据验证配置 { type: enum, items?: array<string>, range?: string, operator?: enum, values?: array<oneOf>, …共 9 项 }

### `+cells-set` `--writes`

_多区域写入项数组（最多 100 项），整批单次批量提交（fail-fast，失败后先回读再补发）；支持跨 sheet_

**数组项**（类型 object）：
- `sheet_id` (string?) — 目标子表 reference_id；与 sheet_name 二选一；项内都未写时取顶层 --sheet-id / --sheet-name
- `sheet_name` (string?) — 目标子表名；与 sheet_id 二选一；项内都未写时取顶层 --sheet-id / --sheet-name
- `range` (string) — A1 矩形范围，行列维度必须与 cells 严格一致（同 --range）
- `cells` (array) — 规范化后的二维单元格数组，结构同 --cells；schema 的 required（range、cells）约束的是规范化结构；单格简写可用 value /…

### `+cells-set-style` `--border-styles`

_单元格边框配置，含 top/bottom/left/right 四个方向，每个方向的结构相同（见 top）_

**顶层字段**：
- `top` (object?) { style?: enum, weight?: enum, color?: string }
- `bottom` (object?) { style?: enum, weight?: enum, color?: string }
- `left` (object?) { style?: enum, weight?: enum, color?: string }
- `right` (object?) { style?: enum, weight?: enum, color?: string }

### `+table-put` `--sheets`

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

### `+table-put` `--styles`


**数组项**（类型 object）：
- `cell_merges` (array<object>?) — 单元格合并操作数组；range 使用 A1 单元格范围，merge_type 默认 all each: { merge_type?: enum, range: string }
- `cell_styles` (array<object>?) — 单元格样式操作数组；每项用 A1 单元格 range 指定范围，字段名与 +cells-set-style 对齐 each: { background_color?: string, border?: object, border_styles?: object, fill_pattern_color?: string, fill_pattern_type?: enum, …共 16 项 }
- `col_sizes` (array<object>?) — 列宽操作数组；range 使用列范围如 A:C，给 size（px）即像素列宽（type 可省略）；type 为 standard 时不带 size each: { range: string, size?: number, type?: enum }
- `freeze` (object?) — 冻结行列：rows = 冻结前 N 行，cols = 冻结前 N 列（0 或省略 = 该维度不冻结） { cols?: integer, rows?: integer }
- `name` (string) — 子表名
- `row_sizes` (array<object>?) — 行高操作数组；range 使用行范围如 1:3，给 size（px）即像素行高（type 可省略）；type 为 standard/auto 时不带 size each: { range: string, size?: number, type?: enum }

## Examples

（插行列+写链用 `+batch-update`；多区成套美化用 `+styles-put`。）

### `+cells-set`

```bash
# 纯值（默认覆盖非空 cell）
lark-cli sheets +cells-set --url "https://example.feishu.cn/sheets/shtXXX" \
  --sheet-name "Sheet1" --range "A1:B2" \
  --cells '[[{"value":"name"},{"value":"score"}],[{"value":"alice"},{"value":95}]]'

# 富 cell（公式 + 样式，从文件读取）
lark-cli sheets +cells-set --spreadsheet-token shtXXX --sheet-id "$SID" \
  --range "C2:C10" --cells @rich-cells.json
```

跳过中间格用 `{}`（如 `'[[ {"value":1}],[{}],[{"value":5}]]'`）；多不连续/跨表写入用上方 `--writes`。

### `+cells-set-style`

只改样式不动值/公式；图案填充用 `--fill-pattern-type` / `--fill-pattern-color`，清除图案用 `--fill-pattern-type none`（保留底色）；边框走 `--border-styles`：

```bash
lark-cli sheets +cells-set-style --url "..." --sheet-name "Sheet1" \
  --range "A1:B2" --font-weight bold --background-color "#FFFF00"

lark-cli sheets +cells-set-style --url "..." --sheet-name "Sheet1" \
  --range "A1:B2" --background-color "#FFF2CC" --fill-pattern-type darkUp --fill-pattern-color "#C00000"

lark-cli sheets +cells-set-style --url "..." --sheet-id "$SID" \
  --range "A1:D10" --font-size 12 --horizontal-alignment center \
  --border-styles '{"top":{"style":"solid","color":"#000","weight":"thin"},"bottom":{"style":"solid","color":"#000","weight":"thin"}}'
```

### `+cells-set-image`

```bash
lark-cli sheets +cells-set-image --url "..." --sheet-name "Sheet1" \
  --range "A1" --image ./logo.png
```

### `+csv-put`

```bash
# 内联 / 文件
lark-cli sheets +csv-put --url "https://example.feishu.cn/sheets/shtXXX" \
  --sheet-name "Sheet1" --start-cell "A1" --csv $'name,score\nalice,95\nbob,87'

lark-cli sheets +csv-put --spreadsheet-token shtXXX --sheet-id "$SID" \
  --start-cell "A1" --csv @data.csv
```

> `=` 开头按公式计算，含逗号/引号公式须 RFC 4180 转义（如 `"=COUNTIF(D5:D22,""及格"")"`），优先改用 `+cells-set`。`--start-cell`（别名 `--range`）仅定锚点、自动展开且默认覆盖（可 `--dry-run` 核对 `writes_range`，保护非空加 `--allow-overwrite=false`）。

### `+table-put`（类型保真写入）

面向**已有工作簿**（新建工作簿用 `+workbook-create --sheets`，镜像读回用 `+table-get`）。协议对齐 pandas `to_json(orient="split")`：`name/columns/data`，可选 `start_cell`/`mode`（`"overwrite"`/`"append"`）/`header`/`allow_overwrite`/`dtypes`/`formats`（`dtypes` 缺失默认全 string 带 `@` 保前导零；完整字段查 `+table-put --print-schema --flag-name sheets`）。

```bash
# 按 name 匹配、缺则新建；多 sheet 经 stdin 一次写
python export.py | lark-cli sheets +table-put --url "<表URL>" --sheets -
# 追加模式或文件输入
lark-cli sheets +table-put --spreadsheet-token "<token>" --sheets @payload.json
# --sheets 与 --styles 均大 JSON 时：一个走 -、另一个走 @cwd 相对路径
lark-cli sheets +table-put --url "<表URL>" --sheets - --styles @styles.json < sheets.json
```

使用 `--range + --data/--values` 写二维矩阵：须配 `--sheet-id`/`--sheet-name` 且不与 `--sheets`/`--styles` 混用，按 `+cells-set` 写入、不外溢，裸字符串为值、公式写 `{"formula":"=…"}`。

#### typed 空值、空字符串与短行省略

`--sheets` 含 `columns` 即 typed（默认 string）。在 `mode:"overwrite"` 且 `allow_overwrite:true`（默认）时，`data` 中 `null` 映射为 `value:null` 清除旧值/公式；`data` 短于 `columns` 时短行省略位置保留原内容；string/object 列的 `""` 写空字符串（勿用于数值/日期/布尔空值）。下例 `lark-cli sheets +table-put --url "<表格URL>" --sheets @payload.json` 使 A1 清空、B1 写空串、C1 保留（`header:false` 不写表头；需严格保留原区样式改用 `+cells-set`）：

```json
{"sheets":[{
  "name":"Sheet1",
  "start_cell":"A1",
  "mode":"overwrite",
  "allow_overwrite":true,
  "header":false,
  "columns":["clear","empty","keep"],
  "dtypes":{"clear":"object","empty":"object","keep":"object"},
  "data":[[null,""]]
}]}
```

`mode:"append"`、`allow_overwrite:false` 或未声明 `columns` 的无类型（type-less）列中，null 不作为清空操作；仅清空既有内容请用 `+cells-clear`。

#### DataFrame → 协议（`df_to_sheet` 与手写 JSON）

用 [`scripts/lark_sheets_df.py`](../scripts/lark_sheets_df.py) 的 `df_to_sheet`（底层走 `df.to_json(orient="split", date_format="iso")` 清洗 NaN/Timestamp/numpy 标量并转字符串列名）：

```python
import sys; sys.path.insert(0, "scripts")  # cwd 非 skill 根时改实际路径
from lark_sheets_df import df_to_sheet

payload = {"sheets": [df_to_sheet(df, "销售", {"营收": "#,##0.00", "毛利率": "0.0%"})]}
```

- **全文本 inline**：`payload = {"sheets": [{"name": "原始", **json.loads(df.to_json(orient="split", date_format="iso"))}]}`（须保留 `date_format="iso"` 防 datetime 变 epoch 毫秒；勿改用 `df.to_dict(orient="split")` 防 `numpy.int64` 报错；整数列名先 `df.columns = df.columns.map(str)`）。
- **无 pandas 手写**：`{"sheets":[{"name":"渠道","columns":["channel","count","rate"],"data":[["app",1240,0.62]],"dtypes":{"count":"int64","rate":"float64"},"formats":{"rate":"0.0%"}}]}`。
- **dtype 速查**：`int64`/`float64`/`Int64` → number、`bool`/`boolean`、`datetime64[ns]` → date（默认 `yyyy-mm-dd`）、`object` → string（CLI 按前缀匹配，未识别兜底 string）。

#### `--styles`（写入时同时套样式）

与 `+workbook-create --styles` 同构：顶层 `{styles:[...]}` 与 `--sheets.sheets` 按长度/顺序/name 一一对应，每项含 `name` 及可选 `cell_styles`/`cell_merges`/`row_sizes`/`col_sizes`（完整字段查 `+table-put --print-schema --flag-name styles`）：

```bash
lark-cli sheets +table-put --url "<表URL>" \
  --sheets '{"sheets":[{"name":"明细","columns":["日期","金额"],"dtypes":{"日期":"datetime64[ns]","金额":"float64"},"formats":{"金额":"#,##0.00"},"data":[["2024-01-15",1234.5]]}]}' \
  --styles '{"styles":[{"name":"明细",
    "cell_styles":[{"range":"A1:B1","font_weight":"bold","background_color":"#f5f5f5","horizontal_alignment":"center"}],
    "cell_merges":[{"range":"A1:B1"}],
    "col_sizes":[{"range":"A:B","type":"pixel","size":120}]}]}'
```

### 校验约束

- `+cells-set` 的 `--cells` 须为等宽二维 JSON；`+cells-set-style` 至少传一个样式 flag 或 `--border-styles`；`+cells-set-image` 须单 cell；`+csv-put` 须合法 RFC 4180；`+table-put` 的 `--styles` 须与 `--sheets.sheets` 数量/顺序/名称对齐。

===== 全文完（共 385 行）=====
