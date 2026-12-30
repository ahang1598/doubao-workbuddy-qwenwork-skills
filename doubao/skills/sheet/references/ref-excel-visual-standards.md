# Excel 视觉输出规范

## 0. 最小充分美化与优先级

**美化为降低阅读成本，不是默认动作**；在首次构建/写入时一次设齐，布局满足需求且无异常直接交付，不重新引入逐格行高估算或截图。标准模式新建普通工作簿默认用常规 openpyxl 简洁建表（不强制调用 `Book` 视觉组件）；**仅当用户明确要求美观 / 美化 / 看板 / 仪表盘 / 可视化展示 / 汇报级模板，或明确要 KPI、月历、甘特图组件时**，才读 `references/ref-excel-components.md` 并调用 `Book` 组件。构建与重算/发布脚本边界按主文档入口表执行（常规重算/发布直调免预读，不因新建常规表读 `references/guide-excel-build.md`）；只有用户要求 PDF / PNG 产物或预览，或定位已知版式异常才用 `excel_lo_convert.py`（禁直调 `soffice`）。

> **最高优先级：用户明确指定的格式要求 ＞ 原表已有风格 ＞ 本文默认规范**（颜色/字体/字号/边框/列宽/合并/图表等与本文冲突时以用户为准）。

- **默认只保数字格式与列宽适配**（长/宽表仍按第 3 节冻结窗格，原样补值模板保持原状态）：仅要求计算/统计结果、临时明细/原始导出、源文件本身无样式且未要求做正式报表。
- **主动最小充分增强**：要求美化/可视化/报表/模板/汇报/打印；交付他人阅读填写；分组明细/排行/对比/经营分析/统计汇总。
- **禁默认斑马纹/交替行底色**（仅用户明确要求或源文件已有需延续时使用，不因表长启用）；不对简单小表堆叠深色表头、冻结、数据条与多套底色。

## 1. 保护用户源文件与 openpyxl 常用接口

**修改已有文件时保留原有内容和样式**：
- **禁刷原表头与非目标区样式**：先观察源文件风格（优先于通用样式）；已有待填格仅补值/公式时只赋 `.value`，**严禁覆写原 `.alignment`/`.font`/`.border`/`.fill`**，不因原值为空套邻格模板或清除原提示色；局部回填/标色只改授权格，**严禁对整表或非目标区套用下文新建表头模板、主题、列宽、字体或边框**。
- **原表已有公式列一律不动**：非目标列的既有公式（含外链/数组/VLOOKUP）原样保留，**严禁改写或擅自套 `IFERROR`**；保留任务外数据验证、条件格式、筛选、合并、隐藏行列与结构。
- **长文本回填同步调足行高**：双语/多行长文本回填后按折行数设足行高（每折行 15–18pt + 留白），防止新增截断溢出破坏原表可读性。

- 新建区遵循邻区/同列体系；跨簿复制样式逐组件 `copy()`（`font`/`fill`/`border`/`alignment`/`protection`）并直接赋 `number_format`（或用 `from scripts.sheet_data import copy_cell_style; copy_cell_style(src, dst)`），禁跨簿复制 `_style` 索引；清空内容仅置空 `.value`，不混同删行列。
- **openpyxl / Python 接口用法**：
  - 边框导入 `from openpyxl.styles import Side, Border`（**无 `BorderSide`**）；
  - 清空填充用 `PatternFill(fill_type=None)`（禁 `cell.fill = None` 或 `Fill()`）；
  - 颜色用 6/8 位十六进制**不带 `#`**（如 `'FF0000'`）；
  - `StyleProxy`（`cell.font`/`cell.fill`）不可哈希，复用或入 dict/set 前先 `copy()`；
  - 遍历写值/清空跳过 `isinstance(cell, MergedCell)`；调行高直接赋 `ws.row_dimensions[r].height = N`（`customHeight` 只读）；`read_only=True` 无 `merged_cells`/`dimensions`/`column_dimensions`/`freeze_panes`；
  - 读 PDF 用 `pdfplumber` 或 `pypdf`（禁 `import fitz`）。工作表转图用下文 `excel_lo_convert.py` 的 `png` 模式。

## 2. 基础样式与数据格式

- **统一视觉边界 `min_col:max_col`**：以最宽有效主体表确定（不直接用 `ws.max_column`，排除长标题/备注/隐藏列/残留格式）；同表大标题、分节标题、表头、底色带、汇总行及允许的外边框须复用该边界。
- **标题与表头**：大标题可在边界内跨列合并（深色白字加粗居中；`Book` 页头由组件统一排版）；普通筛选表头不合并。**用户要求“第一行为表头”或纯数据明细表时表头直放第 1 行，不另插大标题**；无表头补表头先在数据上方插行。表头低饱和底色加粗居中并在多单位列表头注单位；数据起点按单行表头 `header_row + 1` 或多行表头/既有模板实际起点。
- **边框、对齐与字体**：普通明细行间与末行不加分隔线，仅表头底、分组起、汇总行用连续实线并减少竖线（除非用户/源文件要求不用 `hair`/`dotted`/`dashed`/`dashDot`）。文本左对齐、数值右对齐、日期/短分类居中、全部垂直居中（用户指定全局/列对齐优先）。沿用源字体；新建默认中文 `微软雅黑`、英数 `Arial`。
- **新统计区显式设 `number_format`**：首次写入覆盖整列全部写入行（防原空格遗留日期格式，不靠 `has_style` 跳过）。
- **数据类型与显示**：
  - **百分比**：存小数（`"50%"` → `0.5`，已是 `0.5` 不再除 100）+ `0%`/`0.0%`；禁存 `50` 配百分比格式或写 `"50%"` 文本。
  - **数值/货币/小数精度**：无数据或零值按口径留 `None` 或写 `0`（由格式显 `"-"`），禁写 `"—"`/`"无记录"`/`"N/A"` 破坏数值列；金额默认千分位（`#,##0.00`），同簿同类小数位一致。未指定精度默认 1–2 位小数、`p < 1e-4` 用 `0.00E+00`；**用户指定固定 N 位小数时，全部相关指标（含净值/仓位/百分比/极小 p 值）统一用 N 个 `0` 补零格式（如 `0.00`/`0.00%`/`0.0000`），不用 `#` 也不转科学计数**；单元格存完整精度，`ROUND` 不替代格式。
  - **日期与标识符**：日期存 `date`/`datetime` 配日期格式；身份证/电话/邮编/工号/订单号等标识符存字符串配 `@`。

```python
# 仅限新建表！修改已有源文件时禁套用此表头模板
from copy import copy
from openpyxl.styles import Alignment, Font, PatternFill, Side

palette = {'header': 'E1EAFF', 'header_text': '1F3550', 'line': 'B8C7D9'}
line = Side(style='thin', color=palette['line'])
for cell in ws[header_row][min_col - 1:max_col]:
    cell.fill = PatternFill('solid', fgColor=palette['header'])
    cell.font = Font(name=cell.font.name, bold=True, color=palette['header_text'], size=11)
    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    b = copy(cell.border); b.bottom = line; cell.border = b

def write_percentage(cell, value, source_scale='percent', decimals=0):
    s = float(value.strip()[:-1].replace(',', '')) / 100 if isinstance(value, str) and value.strip().endswith('%') else (float(value) / 100 if source_scale == 'percent' else float(value))
    cell.value = s
    cell.number_format = '0%' if decimals == 0 else '0.' + '0' * decimals + '%'
```

## 3. 布局、条件格式、合并与配色

- **列宽、换行与冻结**：普通新建表按字段类型一次设合理列宽（8–50，中文/全角按 2 字符估，横向合并标题不参与单列估宽）；长文本开 `wrap_text=True` 并按折行数（结合显示宽度与 `\n`，每折行 15–18pt + 留白）设足行高，不留在默认 15pt 截断。修改源文件保留既有行列尺寸（新增宽列/长文本列按需设足）。新建分析/多期/长明细表默认设 `freeze_panes` 于**表头末行下一行 + 左侧固定标识列右侧一格**（如表头 1–3 行、A:C 为标识列 → `D4`，不机械写 `A2`），长明细同时开 `auto_filter`。
- **条件格式（随数据联动）**：同量纲明细比较可用数据条/色阶（排除编号/日期/标题/小计）；阈值/重复/异常/正负差异用 `conditional_formatting`（引用实际判定列、用协调语义色如红底 `#FFC7CE`/深红字 `#9C0006`，禁黑底白字）。纯色填充同时设同色的 `start_color` 和 `end_color`，避免在线导入丢底色。公式条件格式按应用区左上角解释相对引用，跨区复用须用 `Translator` 平移（或 `excel_format_range.py` 配 `"origin":"A1"`）：

```python
from openpyxl.formula.translate import Translator
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import PatternFill

target_range = 'G2:G40'
formula = Translator('=A1>$B$1', origin='A1').translate_formula(target_range.split(':')[0])
ws.conditional_formatting.add(target_range, FormulaRule(
    formula=[formula[1:]], fill=PatternFill('solid', start_color='FFF2CC', end_color='FFF2CC')))
```

- **合并与分组边界**：操作型明细（需排序/筛选）禁纵向合并；展示型汇总纵向合并前确认无不同值、仅首行留值清空其余覆盖格。**合并区设边框/填充须遍历矩形内全部单元格**；已有表新增结果列时同步横向扩展顶部跨全表标题合并区。连续分组用同主题 2–3 档浅色/顶框/小计，不插空行分隔；单一连续表不加闭合外边框（仅打印或同页多独立区域时各加浅灰细外框）；改边框复制原边框只换目标边。
- **配色与主题**：优先沿用源配色，新建同表 ≤3 主色，深底白字/浅底深灰字，颜色不作唯一信息载体；启用组件或需要主题预设（晴空明蓝/深海藏青/青松柠绿/湖蓝珊瑚/森氧鲜绿/薰衣草紫/焦糖暖棕/简约暖橙/苔原橄榄/豆沙玫瑰/墨蓝灰/石墨灰/`financial` 或 `Book(primary="#...")`）时按 `assets/excel-report-theme.json`（`load_theme`）按角色取色。

```python
import unicodedata
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

def fit_one_column(ws, col, min_row, max_row, min_w=8, max_w=50):
    anchors = {m.min_row for m in ws.merged_cells.ranges if m.min_col == col < m.max_col}
    cells = (ws.cell(r, col) for r in range(min_row, max_row + 1) if r not in anchors)
    vals = (c.value for c in cells if not isinstance(c, MergedCell) and c.data_type != 'f' and c.value is not None)
    w = max((sum(2 if unicodedata.east_asian_width(c) in ('F', 'W') else 1 for c in str(v)) for v in vals), default=0)
    dim = ws.column_dimensions[get_column_letter(col)]
    dim.width = max(dim.width or 0, min_w, min(w + 3, max_w))

def merge_group_label(ws, start_row, end_row, col=1):
    vals = [ws.cell(r, col).value for r in range(start_row, end_row + 1) if ws.cell(r, col).value not in (None, '')]
    if len({str(v) for v in vals}) > 1:
        raise ValueError('合并区域包含不同值，停止合并')
    ws.merge_cells(start_row=start_row, start_column=col, end_row=end_row, end_column=col)
    ws.cell(start_row, col, value=vals[0] if vals else None).alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
```

## 4. 图表与 Sheet 组织

> 交付飞书表格时本地原生图表随工作簿导入，确需补建再按 `references/lark-sheets-chart.md` 用 CLI；标题提及指标均须绑系列，补图例与轴标题，禁 matplotlib/PNG 替代原生图。启用 `Book` 视觉组件或需要组件主题时，用 `card.chart()` / `t.chart()` / `book.chart()` / `excel_components.add_chart()` 或 `style_chart(chart, theme)`；普通简洁建表可直接使用 `openpyxl.chart`，同时设标题、图例、轴标题与清晰配色。

- 类别对比用柱/条形（单系列需逐类着色设 `chart.varyColors = True`），趋势用折线，占比（≤5 类互斥）用饼图/环形图（图例放底部，按最长标签加宽，过多改 Top-N/条形）。折线及组合图折线系列默认关逐点标签（仅按需设末点/峰值）；其他基础图默认开标签。Y 轴默认自动适配；组合图小量级/不同单位系列放右轴。
- **openpyxl `Reference` 防吞首行**：`chart.add_data(data_ref, titles_from_data=...)` 仅当 `data_ref` 的 `min_row` 包含列标题行时才传 `titles_from_data=True`；若 `min_row` 从首条数据行开始**必须传 `titles_from_data=False`**，严防吞掉首行数据导致系列与类别错位。
- **图表优先与汇总、分析或总览同页**，多图按网格排布，避开表格。只有密集明细或同页空间不足时再建图表页，跨页引用源数据。用户指定布局时按要求排版。
- **Sheet 组织**：每 Sheet 主题清晰，不堆叠无关表也不为少量行机械拆页。

## 5. 打印版式与按需预览

只有用户要求 PDF / PNG 产物或预览，或定位已知具体版式异常时执行（普通数据导出不套用页面限制，不主动加预览）：

```bash
python3 scripts/excel_lo_convert.py ./output.xlsx pdf --outdir ./preview
python3 scripts/excel_lo_convert.py ./output.xlsx png --sheet 汇总 --outdir ./preview
```

- `png` 仅渲染单表首页、`csv` 导单表（`--sheet` 选表）；不循环逐表串行调 `png`（多表预览单次转整簿 PDF 或只转异常页）；stdout 为单行 JSON（`exit_code=0` 且 `status=success` 消费 `output`；`3` 失败、`4` 缺引擎/格式不可用），禁接 `2>&1 | tail` 掩盖退出码。
- **可选预览超时/失败停该分支**：不换目录/删锁/加长超时重试，保留已完成表格继续交付。缺 LibreOffice 不装引擎，**明文禁止改用其他引擎计算/转换/视觉校验（Excel App、Excel COM / `win32com` / `xlwings`、WPS、Numbers / AppleScript、Python 公式库 `formulas`/`xlcalculator`/`pycel`、HTML/浏览器截图等）**。
- **A4 版式要求**：未指定方向默认纵向（宽表纵向下截字/字号 <10pt 再改横向并说明）；一页 A4 宽约 81–95（纵向）/ 119–140（横向）；禁斑马纹，完整内容区加浅灰细外框，字号 ≥10pt，不截字/不显 `####`/不被遮挡；修改源表只清已确认斑马纹，不删语义填充。

===== 全文完（共 122 行）=====
