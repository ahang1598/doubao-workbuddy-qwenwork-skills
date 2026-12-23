# Excel 通用表格组件（Book 统一入口）

仅在标准模式下**用户明确要求美观 / 好看 / 美化 / 设计感 / 看板 / 仪表盘 / 可视化展示 / 汇报级模板，或明确要求 KPI 卡片、月历、甘特图等展示组件**时，从 `scripts/excel_book.py` 的 `Book` 与 `Col` 起步：业务脚本负责数据、公式与统计口径，组件负责主题、版式、列宽行高、图表锚点与可编辑结构；启用组件时不要仅调 `load_theme()` 取色后整页手写样式。普通新建表、简单台账清单、已有结构内局部修改以及速度优先模式，均不默认调用本组件，直接按简洁常规方式构建。**本文已列出完整公开接口与返回值属性，直接按本文调用，不要 `Read` 或 `grep`/`sed` 查阅 `scripts/excel_*.py` 源码核对实现。**

已有结构内仅改值、改公式、清洗数据或按原结构追加记录时，无需读取本参考或调用组件，保留原布局和样式；速度优先模式按 `references/mode-speed-first.md` 执行。完整看板示例见 `scripts/excel_designer_example.py`。

## 1. 快速上手

```python
from scripts.excel_book import Book, Col

book = Book(theme="湖蓝珊瑚")  # 按 ref-excel-visual-standards 第 4 节选主题
records = book.table(
    "明细",
    [
        Col("项目", key=True),
        Col("类别", "list", options=["线上", "线下"]),
        Col("金额", "money", total="sum"),
        Col("累计", "money", formula="=SUM([金额:到本行])"),
    ],
    rows=[["春季活动", "线上", 12000]],
    capacity=100,
    freeze_cols=0,
    back={"display": "返回总览", "sheet": "总览"},
)

home = book.page("总览", "经营总览", subtitle="口径：全渠道汇总", pill="本期")
kpi = home.row()
kpi.card(6, "累计金额", icon="wallet").metric(
    {"formula": "=SUM({明细.金额})", "display_value": "¥12,000"}, "¥#,##0"
)
kpi.card(6, "有效项目", icon="list-checks").metric(
    {"formula": "=COUNTA({明细.项目})", "display_value": "12"}, "0"
)

main = home.row()
main.card(8, "类别对比", icon="chart-column").chart(
    "col",
    cats=["线上", "线下"],
    series={"金额": ['=SUMIF({明细.类别},"线上",{明细.金额})', '=SUMIF({明细.类别},"线下",{明细.金额})']},
)
side = main.column(4)
side.card("重点明细", link={"sheet": "明细", "cell": "A1"}).table(
    ["项目", "金额"], [["春季活动", 12000]], number_formats=[None, "¥#,##0"]
)
side.card("快捷入口").navigation([{"label": "查看全部明细", "sheet": "明细", "cell": "A1"}])

book.order(["总览", "明细"])
book.save("经营看板.xlsx")
```

依赖 `openpyxl`，图片图标另需 `Pillow`。更多可运行示例见 `scripts/excel_designer_example.py` 与 `scripts/excel_dashboard_examples.py`（含主次分区、通栏待办、参数驱动纵向页、跨行对齐等组合方式）。

## 2. 工作簿、主题与增量扩展

- **主题与色系**：`Book(theme="晴空明蓝", *, mode=None, series=None)` 为全簿新建页提供统一主题（`mode`/`series` 默认 `None`，使用预设默认值）。深色模式传 `mode="dark"`；单色阶图表传 `series="mono"`；自定义品牌色传 `Book(primary="#733FC2", secondary="#267B96", tertiary="#D18B25", style="soft")`（辅色可省略，`style` 可选 `vivid`/`soft`）；正式财务报表与模型用 `Book("financial")`（不另传 `mode`/`series`）。所选主题会写入工作簿属性，重开后自动继承。
- **已有 `.xlsx` 增量加页**：用 `book = Book.open(path, theme=...)` 加载原工作簿，原表内容、样式与公式原样保留；可用 `book.sheet(name)` 访问原表，并用 `book.page()` / `book.table()` / `book.calendar()` / `book.gantt()` 新增同风格页面。
- **页签顺序与保存**：`book.order([子表名, ...])` 指定页签顺序（未列出的现有子表自动排在后面）；未调用 `book.order()` 且存在 `book.page()` 时，默认将首个展示页置于首位并设为活动表（需保留原页签顺序时显式调用 `book.order(...)`）。`book.save(path)` 统一解析跨表/表单符号引用、写入图表与纯色数据条样式并保存。
- **主体组件 + 局部扩展**：需要动态 `DefinedName` 下拉、跨列原生 `FormulaRule` 或特殊分页符时，仍用 `book.table()` / `book.page()` 构建主体，再通过 `records.ws` 与 `records.first`、`records.last`、`records.columns[字段名]` 追加该条规则，不整簿退回裸手写。二次修改合并区时仅定位左上角主格，不向从属 `MergedCell` 写值。
- **跨表与表单引用顺序**：在 `Book` 中，`{表名.列名}` 与 `{页名.表单项名}` 统一在 `book.save()` 时解析，可先声明总览再建明细；无需为拿坐标提前 `render()` 或拆成多个 `CardRow`。直接调底层 `set_internal_link` 时须先创建目标子表。

## 3. 数据表与选项表（`book.table` / `Col` / `book.options`）

- **`book.table(name, cols, rows=None, capacity=None, title=None, *, subtitle=None, pill=None, freeze_cols=None, back=None, summary=None)`**：白底网页式数据表，无底色页头、主色浅底表头、水平细线为主，另有比横线淡一级的竖线和外框分隔各列；`book.options` 字典表同样。总览页 `card.table` 小表只有横线。列宽按内容自动计算，数值、日期列另按本列格式的样例值（金额约 999,999.99、日期 2026-12-31）保底，`width` 小于保底时按保底。
  - `capacity` 默认仅覆盖已有行数；可编辑模板按需显式预留 `capacity`（若 `len(rows) > capacity` 会自动扩至容纳全部行）。
  - 默认冻结表头行（`freeze_cols=0`），正整数同时冻结左侧字段，传 `freeze_cols=False` 关闭冻结；`back={"display": "返回总览", "sheet": "总览"}` 在页头右侧加返回链接。
  - 至少一列声明 `total` 时生成 `SUBTOTAL` 合计行，放在预留区末行下方（`t.total(name)` 指向这一行）。`capacity` 超过 30 的长表隐藏这一行，改在页头第 3 行右侧写摘要「合计 N 条 · 字段 值」；摘要默认取前两个 `sum`/`avg` 字段，用 `summary=["应发", "实发"]` 指定 1–2 个最关键的。需要每列合计的长表，把合计放到汇总页或看板，不在长表里堆。
- **`Col(name, kind=None, *, formula=None, options=None, source=None, total=None, width=None, fmt=None, key=False, tags=None, lo=None, hi=None, prompt=None, hidden=False, wrap_blank=True)`**：
  - `kind` 默认 `"text"`（传入 `options`/`source` 时默认 `"list"`），支持 `text`、`note`、`date`、`time`、`money`、`number`、`int`、`pct`、`list`、`status`、`check`。
  - `options=["甲", "乙"]` 写轻量内嵌下拉；长选项或可维护字典用 `opts = book.options("选项", {"分类": ["甲", "乙"]}, capacity=30)`，列上填 `source=opts["分类"]`。
  - `total` 支持 `sum` / `count` / `avg`；`tags` 映射语义色 `success` / `warning` / `danger` / `info` / `neutral` / `accent`；`hidden=True` 隐藏辅助列但公式仍可引用。
  - 公式列默认自动包裹关键输入为空时返回空白，参数驱动日期等无手填键场景传 `wrap_blank=False`。
- **行数据与符号公式**：`rows` 可传字典（`{列名: 值}`，自动忽略公式列键）或列表（按输入列顺序；即使包含公式列占位也会自动跳过）。公式中 `[列名]` 指本行，`[列名:到本行]` 指累计区域，`{表名.列名}` 指整列数据区，`{页名.表单项名}` 指看板 `card.form()` 输入格绝对引用（双引号内文字不替换）。
- **坐标、条件样式与表下图表助手**：
  - 属性与坐标：`t.ws`、`t.first`、`t.last`、`t.head_row`、`t.columns[字段名]`；`t.col(name)` 返回列区绝对引用字符串（带 `.first_row`/`.last_row`/`.column`/`.column_letter`/`.coordinate` 属性）；`t.cell(index, name)`（0 起始）、`t.total(name)` 返回单元格绝对引用字符串（带 `.row`/`.column`/`.column_letter`/`.coordinate` 属性；读写单元格对象用 `t.ws[ref.coordinate]`）；`t.lookup(name, by, value)` 返回首个匹配表达式（拼前导 `=` 写入单元格；`value` 传普通字符串按字面文本匹配，引用本行字段 `[列名]` 或单元格表达式时须带前导 `=`，如 `t.lookup("名称", "编号", "=[编号]")`，`t.cell(...)` 可直接传入）。
  - 条件样式：`t.highlight(公式, tone="danger", *, cols=None, bold=False)`（省略 `cols` 作用整行）、`t.fade(公式)`、`t.tags(字段, 映射)`、`t.posneg(字段)`、`t.databar(字段, minimum=0, maximum=None)`、`t.heat(字段, 档位下限)`、`t.diverge(字段, 分档边界)`。
  - **表下插图**：`t.chart(chart_or_kind, title=None, *, cats=..., series=..., number_format=..., height_px=260, anchor=None, slice_labels=None)` 在该 `Table` 下方（或指定 `anchor` 区域）直接放置带工作簿主题色与显式布局的图表，并自动扩展 `print_area`；不要在 `book.table()` 下方裸写 `openpyxl.chart.BarChart()/PieChart()`。

## 4. 仪表盘与展示页（`book.page`）

`page = book.page(name, title=None, subtitle="", *, width_px=1440, pill=None, back=None)` 创建 12 栏自适应网格页面（`width_px` 为默认阅读目标而非上限，自动用等宽窄列适配并保持行列留白一致），**适用于多分区总览、仪表盘或汇报摘要页；常规单表台账、明细与协作汇总直接用 `book.table()`，勿为普通数据表套用 12 栏网格**。用 `page.row(align="stretch", align_to=None)` 划分横向层次：行内 `card(span, title, icon=None, *, link=None)` 与 `column(span)` 的 `span` 合计不超过 12；`column` 内可纵向叠放多张卡；需要上下复用分界传 `align_to=前一行`，有意错落传 `align="start"`。单行 KPI 优先 3–4 张（5–6 张拆 3+3）。

| 卡片接口 | 输入与行为 |
|---|---|
| `card.metric(value, number_format=None, note=None, font_size=20, *, progress=None, warn=None)` | 标题、单行读数与可选说明；派生读数传 `{"formula": "=...", "display_value": "12,345"}`；`progress` 在读数下方写完成度小字；`warn` 传成立时标红的标准 Excel 条件公式（支持 `{表名.列名}` / `{页名.表单项名}` 或单元格地址）；分级时传互斥的 `[(条件, 语气), ...]`，如倒计时 `[("({总览.目标日}-TODAY())<=30","danger"), ("AND(({总览.目标日}-TODAY())>30,({总览.目标日}-TODAY())<=100)","warning"), ("({总览.目标日}-TODAY())>100","accent")]` |
| `card.chart(chart_or_kind, height_px=204, *, cats=None, series=None, number_format=None, labels=None, line=None, legend=None, colors=None, empty=None, merge=None, palette="auto", slice_labels=None)` | 传高层类型（`col`/`bar`/`stacked`/`stacked_bar`/`line`/`pie`/`doughnut`/`combo`）+ `cats` + `series` 自动建图源并应用主题与显式布局（`series` 值可用公式）；`combo` 默认同轴（`line` 指定折线系列），异量级 / 异单位双轴请用原生组合图 + `excel.style_chart(chart, theme)`（见第 6 节）；显式 `merge=N` 才合并堆叠小类；`palette` 可选 `multi`/`mono`/`ladder`；`empty` 写全零/空时提示。也可直接传已绑定数据的原生图表（不叠加数据覆盖参数；保留原生饼/环图自定义标签时传 `slice_labels="preserve"`） |
| `card.table(fields, rows, weights=None, number_formats=None, *, tags=None, posneg=(), bars=None, total=None, empty=None, dots=False)` | 展示短表；`tags`/`posneg`/`bars` 使用 0 起始列索引（如 `tags={2: {"超期": "danger"}}`、`bars={1: (0, 1)}`）；`dots=True` 在首列前加主题色点；`total=[...]` 追加合计行；`empty=(条件公式, 提示)` 动态空状态 |
| `card.form(items)` | 每项含 `label`、`value`、`kind`（可选 `options`/`source`、`lo`/`hi`、`prompt`、`fmt`），浅底与数据验证，同簿直接用 `{页名.表单项名}` 引用 |
| `card.bars(items, maximum=1, *, share=True, number_format=None)` | 各项传 `(标签, 值[, tone])`，默认显示标签、纯色色条、数值与占比；窄卡传 `share=False` 数值直接显示在色条格；`maximum=None` 按最大值定标 |
| `card.kv(items, number_format=None)` / `card.status(value, mapping)` | 键值项传 `(标签, 值[, 格式[, tone]])`；状态用文本到语义色映射，支持公式驱动 |
| `card.text(text)` | 卡内说明，按卡片实际宽度自动换行增高 |
| `card.navigation(entries, *, layout="auto")` | 每条传 `sheet`（可选 `label`、`cell`、`description`、`key_data`）；宽卡（`span ≥ 8`）放纯链接自动排成紧凑横向导航条，含说明/指标时显示详细表；单表返回优先用页头 `back=`，勿把竖排短链接单独放进首行 12 栏通栏卡 |
| `card.row()` | 卡内并排子行，其 `chart`/`table`/`text`/`form` 接收 `span`（合计 ≤ 12） |
| `page.space(height_px=10)` / `card.space(height_px=10)` / `page.note(text)` | 分区留白、卡内留白与通栏口径/来源说明 |

- **图标**：`icon` 优先传内置 Lucide 名称（常用：`chart-column`、`trending-up`、`wallet`、`list-checks`、`calendar`、`clock`、`users`、`package`、`file-text`、`target`、`circle-check`、`triangle-alert`、`chart-column-big`、`chart-pie`、`layout-grid`、`boxes`，无需翻查源码或枚举全量列表），也兼容 Unicode/emoji；未知图标名会自动省略而不中断构建。
- **公式排版样例**：指标、导航 `key_data` 或说明含公式时建议传 `{"formula": "=...", "display_value": "代表性文本"}`（`display_value` 仅用于列宽与行高预算，缺省时会按默认宽度兜底，不作为公式缓存）；`page.render()` 返回 `{"cards": [...], "next_row": ...}`。
- **参数与空模板**：起始日期/年份/周期集中在参数区，派生公式统一引用；无真实数据的模板可留少量标注示例（与真实行同样式），空模板的派生指标和除零结果应显示空白或明确提示。

## 5. 日历与甘特图（`book.calendar` / `book.gantt`）

- **月历 `cal = book.calendar(name, start_month, months=12, months_per_row=3, *, title=None, subtitle="", target_date=None, week_start=1, day_rules=(), date_links=None, column_width=7, pill=None, back=None, legend=None)`**：
  - `start_month` 与 `target_date` 支持真实 `date` 或参数公式 `{"formula": "='参数'!$B$2"}`；日期需跳转时传确定日期与 `date_links={date: {"sheet": 子表名, "cell": "A2"}}`（目标子表须已存在）。
  - `day_rules=[(条件表达式, 主题角色), ...]` 用 `{date}` 引用真实日期并附 `legend`；自带网页画布、自动 `print_area`，返回对象支持 `cal.ws`、`cal.note(...)`、`cal.navigation(...)`。
- **甘特图 `gantt = book.gantt(name, source, columns, timeline_start, periods=28, *, title=None, subtitle="", step_days=1, display_columns=None, status_colors=None, show_start_input=False, info_widths=None, cell_size_px=None, pill=None, back=None, freeze=True)`**：
  - `source` 直接传 `book.table()` 返回对象或明细表名；`columns`（如 `{"label": "项目名称", "owner": "负责人", "start": "计划开始", "end": "计划结束", "actual": "实际完成", "status": "状态"}`）与 `display_columns`（如 `[{"name": "项目名称", "column": "项目名称"}, ...]`）直接写字段名，无需手算列字母。
  - `show_start_input=True` 在左侧上方生成可编辑起始日期输入格；`cell_size_px=None` 按日默认约 `27`、按周等跨天步长自动加宽至 `42`；默认状态为未开始/进行中/已完成/延期，可用 `status_colors` 覆盖；连续相同项目及同组负责人自动纵向合并，自带画布、时间轴冻结与 `print_area`，支持 `gantt.ws`、`gantt.note(...)`、`gantt.navigation(...)`。
- 长辅助统计（如 365 天占用表）放独立隐藏子表；汇总与图表同页优先用 `book.page()`。

## 6. 已有工作表局部增补与实用助手

仅在**已有工作表的空白行**局部增补卡片区、内部链接或读取主题/模板时，可从 `scripts.excel_components` 调用少量助手（不重设原页列宽，也不覆盖已有内容）：

- `section = excel.CardRow(); section.card(12, "说明").text("更新口径"); section.render(ws, row=24, body_columns="B:J")`：在已有子表指定空白行复用同一套 12 栏卡片能力。
- **非 `book.page()` 工作表统一插图与着色**：优先用 `t.chart(kind, title=..., cats=..., series=...)`、`book.chart(ws_or_name, kind, anchor=..., title=..., cats=..., series=...)` 或 `excel.add_chart(ws, kind, anchor=..., theme=..., title=..., cats=..., series=...)`（参数同 `card.chart()`，自动建图源、涂主题色、设显式布局并扩展 `print_area`）；禁止裸写 `openpyxl.chart.BarChart()/PieChart()` 跳过主题着色。确需自定义原生组合图/双轴图时，配置完后必须调用 `excel.style_chart(chart, theme)` 统一着色与布局（且自定义 hex 颜色均不带 `#`）。
- `excel.set_internal_link(cell, sheet, *, display, target_cell="A1")`：为独立文字入口格写入同簿原生内部跳转（`display` 为必填 keyword-only 参数；不覆盖数值/日期/公式格）。
- `excel.load_theme(theme_name)` / `excel.color_argb(hex_color)`：仅用于既有表局部样式匹配或异构矩阵补格，不替代 `Book`；常用色键为 `brand`、`accent`、`canvas`、`paper`、`surface-sunken`、`header`、`header_text`、`ink`、`muted`、`line`、`series`（表头字色用 `header_text`，无 `head_ink` 键）。
- `excel.load_report_template(scene_id)`：读取 `finance-dcf`、`stats-churn`、`growth-policy-review` 三套场景模板元数据。
- `excel.save_workbook(wb, path)`：直接操作 `wb` 时的保存入口（`Book.save()` 已内置）。

## 工具脚本列表

| 脚本 | 输入与参数 | 输出 |
|---|---|---|
| `scripts/excel_chart_layout_info.py` | `<xlsx>` | JSON，包含各子表的行高、列宽、合并区域，以及原生图表的类型、数据引用、锚点和估算像素矩形。行列索引从 0 开始，像素坐标按工作表尺寸与 EMU 偏移折算 |
| `scripts/excel_chart_export_pdf.py` | `<xlsx> [--output-dir <目录>] [--timeout <秒>]` | 每个已锚定的原生图表独立导出一份 PDF，纸张尺寸对应图表大小。stdout JSON 返回源子表、图表部件和 PDF 路径的映射。默认目录为 `<文件名>-charts-pdf`，每张图表默认转换超时 90 秒 |

两个脚本通过 `python3` 运行。布局信息直接读取 OOXML，PDF 导出使用隔离的 LibreOffice 进程与临时副本。

===== 全文完（共 130 行）=====
