# Lark Sheet Styles Put（+styles-put）

> **本文定位**：对**已有**表格做美化收尾的默认入口——样式 / 边框 / 合并 / 行高列宽 / 冻结写成一份声明式规格，一次调用交付。样式**取什么值**（配色 / 字号 / 对齐 / 数字格式标准）以 `references/lark-sheets-visual-standards.md` 为唯一权威，本文只讲**怎么落地**。
>
> **边界（三分流判定，按操作组合选入口）**：目标是**样式 / 合并 / 行高列宽 / 冻结**的任意组合 → 本命令；按数值阈值、重复值或异常条件动态标色高亮 → 条件格式（`+cond-format-create`，见 `references/lark-sheets-conditional-format.md`），不以静态填充或字体色替代条件规则；**同一个写操作**打多个区域（如多区域清除、批量下拉）→ 用该命令自身的复数形态（`--ranges` / map 入参）；操作链**跨类型且有顺序依赖**（如插列 → 写表头 → 回填数据）→ `+batch-update`。美化收尾不需要也不应该拼 `--operations` 子操作数组。

## 使用场景

写入。对存量表格的多个子表批量应用视觉规格：新表美化、加汇总行后统一版式、按分组合并同类单元格、调列宽行高、冻结表头。整份规格展开为一次批量提交按序执行，与 `+batch-update` 同为 **fail-fast**——失败后哪些子操作已生效不做统一假设，先回读确认再补发（语义同 `references/lark-sheets-batch-update.md`「执行语义」）。

⚠️ **失败后不要照抄报错里的 `operations[N]` 去续发**：那个数组是 CLI 从 `--styles` 展开出来的（相邻同样式的 `cell_styles` 还会被合并成更大的矩形），下标与你写的 spec 项没有对应关系，也不是你能直接重发的东西。正确做法：回读受影响区域（`+cells-get --include style` / `+sheet-info`）确认哪些已生效，再重发没落上的部分。常规样式 / 行高列宽 / 冻结是幂等盖章（整份重发无副作用）；但包含 `cell_merges` 或**仅改图案前景色**（省略 `fill_pattern_type`）的操作时不能直接整份重发（例如同批含仅改色与 `"none"` 清除图案时，已清除的格子重跑仅改色会报错），需先回读目标格状态，按最终预期和原操作顺序只补发尚未生效的范围（目标仍需图案而当前无图案时，可一次写入图案类型与目标前景色）。

**词汇三处同构**：`--styles` 的字段词汇与 `+workbook-create --styles`（建新表同步美化）、`+table-put --styles`（写数据同步美化）完全一致——`cell_styles` / `cell_merges` / `row_sizes` / `col_sizes` / `freeze` 学一次三处通用。区别只有两点：本命令作用于**已有**表格（顶层 `--url` / `--spreadsheet-token` 定位），且 `cell_styles` 的 range 不受「本次写入区域」限制、可指向表内任意区域。

**规格要点**：

- 顶层 `{styles:[...]}`，每项对应一个目标子表，`name` 必须是真实子表名（不确定先 `+workbook-info` 查，禁止猜 `Sheet1`）。
- **用户指定字体时先查再设**：先按 `references/lark-sheets-workbook.md` 的 `+font-list` 按名称或别名匹配目标样式，再取其 `styles[].write_value` 写入 `font_family`（不把检索别名直接写入；用户原名与 `write_value` 一致时原样保留，含中文，不擅自换字体）。
- 每个子表项按固定顺序执行：`cell_merges` → `cell_styles` → `row_sizes` → `col_sizes` → `freeze`；样式盖章允许覆盖含合并区的区域（合并区限制只针对值写入，样式不受限）。
- `row_sizes` / `col_sizes` 只需 `{range, size}`（px，即像素尺寸；`standard` / 行的 `auto` 才需显式 `type`）。尺寸键统一是 `size`；自动换行长表头与正文长文本数据列按预计折行数（含显式 `\n`）留足行高（2 行 ≥ 36px/28pt，3 行 ≥ 50px/38pt），不沿用单行默认行高导致截断。
- 加边框用 `border` 简写：`{"style":"solid","color":"#DDDDDD"}` 应用到四边，同一矩形区域（含合并区全部覆盖格）按完整起止坐标一次覆盖，不拆成零散单格拼边；只有分侧不同样式才用 `border_styles` 完整形态。新建汇总或分析页同批配齐表头加粗底色、数据列 `number_format`（不留 `General` 裸露浮点）与按实际表头末行/左侧固定标识列设置的冻结窗格。
- 图案填充用 `fill_pattern_type`（17 种样式名见 `references/lark-sheets-write-cells.md` `+cells-set-style` 或 `--print-schema --flag-name styles`，`"none"` 清除图案保留底色）+ 可选 `fill_pattern_color`（不透明 6 位十六进制，省略或更换 `fill_pattern_type` 未传时重置为自动色；仅传颜色要求目标格已有图案，且不能与 `"none"` 同传）；底色仍由 `background_color` 控制。
- `freeze` 用 `{rows:N, cols:N}` 冻结实际表头末行与左侧全部固定标识列（如表头占前 3 行、标识列为 A:C 则 `{rows:3, cols:3}`，不机械写 `{rows:1}`），0 或省略表示该维度不冻结；freeze 是整份状态覆盖，全 0（如 `{"rows":0}`）= 两轴全部解冻，与 `+dim-freeze --rows 0 --cols 0` 等价（仅 `+workbook-create` 建新表时全 0 无意义、会被校验拒绝）。

只有逐区域样式时，也接受 `--sheet-name "明细" --styles '{"ranges":[{"range":"A1:D1","style":{"font_weight":"bold"}}]}'`：每项自带范围和样式，沿用同一套字段校验；外层只能有 `ranges`。同时调整行高列宽、合并或冻结时用上面的 `{styles:[...]}`，避免混用外层结构。


## Flags

### `+styles-put`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--styles` | json(@/-) | required | 对**已有**表格应用的视觉规格 JSON：顶层 `{styles:[...]}`，每项对应一个目标子表（`name` 用真实子表名），并至少给 `cell_styles` / `cell_merges` / `row_sizes` / `col_sizes` / `freeze` 之一。字段词汇与 `+workbook-create` / `+table-put` 的 `--styles` 完全同构（cell_styles 用 A1 range + 扁平样式字段，边框用 `border` 简写 {style,weight,color} 四边同款、分侧才用 border_styles；row/col sizes 用行/列范围 + size（px 即像素，standard/auto 才需 type）；merges 用单元格 range；freeze 用 `{rows:N, cols:N}` 冻结前 N 行/列）。整份规格展开为一次批量提交（fail-fast：失败后哪些已生效不做统一假设，先回读确认再补发）；range 不受「本次写入区域」限制，可指向表内任意区域 |

## Schemas

> 顶层字段速查；深层见示例或 `--print-schema`。

### `+styles-put` `--styles`


**数组项**（类型 object）：
- `cell_merges` (array<object>?) — 单元格合并操作数组；range 使用 A1 单元格范围，merge_type 默认 all each: { merge_type?: enum, range: string }
- `cell_styles` (array<object>?) — 单元格样式操作数组；每项用 A1 单元格 range 指定范围，字段名与 +cells-set-style 对齐 each: { background_color?: string, border?: object, border_styles?: object, fill_pattern_color?: string, fill_pattern_type?: enum, …共 16 项 }
- `col_sizes` (array<object>?) — 列宽操作数组；range 使用列范围如 A:C，给 size（px）即像素列宽（type 可省略）；type 为 standard 时不带 size each: { range: string, size?: number, type?: enum }
- `freeze` (object?) — 冻结行列：rows = 冻结前 N 行，cols = 冻结前 N 列（0 或省略 = 该维度不冻结） { cols?: integer, rows?: integer }
- `name` (string) — 子表名
- `row_sizes` (array<object>?) — 行高操作数组；range 使用行范围如 1:3，给 size（px）即像素行高（type 可省略）；type 为 standard/auto 时不带 size each: { range: string, size?: number, type?: enum }

## Examples

### `+styles-put`

表头美化 + 按组合并 + 列宽 + 冻结首行，一次交付（示例色取自晴空明蓝；`scripts/lark_theme_styles.py` 及 A 列留白 / 页头合并默认仅限从零新建表，编辑既有表除非用户明确要求调整样式/版式，否则**禁止调用**，见 `references/lark-sheets-visual-standards.md` 第 5 节）：

```bash
lark-cli sheets +styles-put --url "https://example.feishu.cn/sheets/shtXXX" --styles - <<'JSON'
{"styles":[{
  "name": "Sheet1",
  "cell_merges": [{"range":"A5:A8"},{"range":"A9:A12"}],
  "cell_styles": [
    {"range":"A1:F1","font_weight":"bold","background_color":"#D7E9F8","font_color":"#182937","horizontal_alignment":"center"},
    {"range":"A2:F30","border_styles":{"bottom":{"style":"solid","weight":"thin","color":"#DFE4E8"}}}
  ],
  "row_sizes":  [{"range":"1:1","size":36}],
  "col_sizes":  [{"range":"A:C","size":120}],
  "freeze":     {"rows":1}
}]}
JSON
```

多子表列宽与必要换行同一批设置（每个子表一个 styles 项，`name` 使用已取得的真实表名）：

```bash
lark-cli sheets +styles-put --url "..." --styles - <<'JSON'
{"styles":[
  {"name":"明细","cell_styles":[{"range":"B2:C20","word_wrap":"auto-wrap"}],"col_sizes":[{"range":"A","size":180},{"range":"B:C","size":300}]},
  {"name":"汇总","cell_styles":[{"range":"B2:B10","word_wrap":"auto-wrap"}],"col_sizes":[{"range":"A","size":180},{"range":"B","size":300}]}
]}
JSON
```

### 校验与大预览落盘

- `--styles` 须非空 `styles` 数组，每项 `name` 必填且至少含 `cell_merges`/`cell_styles`/`row_sizes`/`col_sizes`/`freeze` 之一；展开受子操作数（100）与总格数预算约束，超限按提示拆分。
- 不为证明完成新增 `--dry-run`；确需预演且展开较大时（`+styles-put` 不支持 `--output-path`），落脚本落盘 stdout 并保留 stderr 与退出码：

```python
import subprocess

with open('./styles-preview.json', 'xb') as output:
    subprocess.run(['lark-cli', 'sheets', '+styles-put', '--url', 'https://example.feishu.cn/sheets/shtXXX',
                    '--styles', '@./styles.json', '--dry-run'], stdout=output, check=True)
```

===== 全文完（共 99 行）=====
