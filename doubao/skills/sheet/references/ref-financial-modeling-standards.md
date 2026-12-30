# 金融/财务建模与财务数据整理规范

## 定位、分叉与优先级

本文是**财务/金融场景的口径与视觉规范**（与引擎无关；Python 生成 `.xlsx` 仅是加工步骤，在线交付仍须导入并经 `present_files` 交付在线表格，正文不输出URL）。先区分两类任务：① **专业财务报表、估值建模与审计底稿**（DCF/LBO/三表/Comps/Sensitivity/预算与 Variance/FP&A）全套适用本文及 `financial` 蓝主题；② **日常经营台账**（门店/民宿收支、采购、成本报价、工资、日常对账）仅适用业务口径、公式联动、核销纪律（区分借款与收入、按业务键累计已确认核销与红冲/退款净额）及负号格式，默认用常规简洁 openpyxl 建表，不强套 `financial` 蓝。本地建固定利率、等间隔期末偿付逐期还款表优先用 `scripts.loan_schedule.write_schedule`（见下文「假设值、公式与舍入口径」）。

**先判「新建」还是「美化已有表」**：
- **从零构建 / 整理零散数据成新表** → 本文全套适用（结构、公式、年份布局、多 sheet、Sensitivity）。
- **已有成型模型表（美化 / 规范化 / 更新原表）** → 只就地调整样式；本文结构/公式/分表规则**仅用于新增内容**，**原表已有公式一律原样保留**（禁重写原公式），**严禁新建空簿重建覆盖或新建“美化版”重排**（会丢合并、图表源、原公式与布局）。

**适用范围**（勿因看似普通数据整理跳过）：① 估值与建模（DCF/LBO/Comps/Precedent/资本结构/Unit Economics/Market Sizing）；② 财务报表（IS/BS/CFS/预测/预算/Variance/Sensitivity/Scenario）；③ 财务数据整理/标准化/汇总；④ 以财务为输入的业务推算（算力/产能/CAC 等——需要表格产物时，即使核心难点是业务推算，最终承载财务数字的那张表仍必须按本规范呈现）；⑤ 投研/投行/PE/FP&A/咨询表格产出。

**优先级**：1. 用户明确指令或既有模板样式 > 2. 本规范（金融蓝仅约束专业财务报表/模型/审计底稿，日常台账仅适用口径与公式） > 3. 通用视觉与操作规范。冲突时以本规范为准：Sensitivity 禁色阶/数据条/图标集；年份列紧凑等宽、标签列加宽；禁年份列竖线（Sensitivity 浅灰细框为唯一例外）。仅当用户明确要求美观/看板/汇报级展示时，才读 `references/ref-excel-components.md` 并用 `Book("financial")` 构建。

## 按任务裁剪

| 任务类型 | 必用规则 | 不要做 |
| --- | --- | --- |
| **日常经营台账 / 收支 / 采购 / 报价 / 工资 / 对账** | 业务口径与公式/核销规则、负数用负号、单位与口径说明；默认简洁 openpyxl | 不强套 `financial` 金融蓝；未要求美化不加总览页 |
| **财务数据整理 / 汇总 / 标准化** | 科目分类、颜色编码、数字格式、单位与来源、年份横向布局、小计/合计边框 | 不做 Sensitivity；不强行拆多 sheet |
| 三表整理 / 标准化 | 上行全部 + 三表结构与勾稽 | 不做 Sensitivity |
| DCF / LBO / 估值模型 | 假设/计算/输出分层、多 sheet、横向年份、假设独立且公式引用、Sensitivity 独立 | 禁把假设硬编码进公式 |
| Comps / Precedent | 科目口径、颜色编码、数字格式、单位、分区和小计样式 | 不强制三表勾稽或拆多 sheet |
| 预算 / Variance Analysis | 颜色编码、数字格式、横向期间、差异公式与正负差异编码、汇总边框 | 不做 TV / WACC |
| 财务驱动推算 | 承载表按财务数据整理规范；关键中间量与结果落表标来源/口径 | 不把结果写成无色无单位死数 |
| 单项 Sensitivity / Scenario | 假设分离、专用视觉规范、baseline 高亮 | 禁色阶/数据条 |

## 财务逻辑规范

### 业务台账按核算对象记录

- 对账按单据和交易标识核销，金额相同不能认定为同一笔。出现超额或冲突时优先标记异常，不能保留“已匹配”状态。
- 收款流水按实收日期记账，订单总额按订单号去重汇总。薪酬按稳定员工 ID 关联。
- 零产量仍计固定成本，单位成本留空或标明不适用。

### 结构、时点与口径

真实观测值未达业务标准不等于录入错误，未授权不改为达标值；应计值、缺口与建议在结果区另列：

- **结构关系按组成项计算**：Sources & Uses、BS 平衡、期初到期末滚动按原始输入与公式构建，权益/融资按定义作 plug；列出 `Check Balance = Total Sources - Total Uses = 0`、`Total Assets - Total L&E = 0`、`CFS 期末现金 = BS Cash` 的公式勾稽关系。NPV 按资金成本或目标收益率折现。
- **资金桥接区分余额与追加资金**：交易保留现金、目标期初现金与补足差额分列；约定补足最低现金时写 `=MAX(0,目标现金-保留现金)` 落格并**仅将该补足差额**计入约定来源/用途（避免漏补，也严禁把目标最低现金全额重复计为新增资金），权益 plug 引用含该项的合计，债务表用同一期初现金。费用按发生时点区分交割支出与持有期支出，不把全部费率套进交割用途。
- **时间轴驱动逐期公式**：交割/起始日、首计提期、退出日分列，起点余额与期间流量分列；先按生效时点分支再算计息/偿还/分配。交割落期末且未约定当期计提时，交割列只登起点余额、下期起计息偿债（Pre-close 各期收购债务计息/摊还/扫债置 0）。日频/环比公式保证每行日期与分子同行对齐、分母引用紧邻上期。回报期取实际持有期；债券/贷款未约定简化模型时用实际付息日与计息基准。多序列时间对齐在指定基准标的时默认以该基准日历为左连接主轴（不以交集裁掉基准有效日期，不越界外推基准末日之后的日期）；未指定基准的成对统计按共同有效配对取样；周期降频在期末快照或存量口径下取各期最后有效交易日，期间均值、合计或收益按指标定义计算。
- **资格与豁免判定先于费率档**：费率资格、减免、优惠、起征点、分档累进先将条件与阈值绑定输入格，按优先级算不适用/豁免/正常计提，再由金额公式引用判定与费率（不靠备注或手工选档）。费用重分类或调整后，资格分子分母、扣除限额与应税金额须引用调整后明细。
- **同名多口径分列**：含税/不含税、全口径/剔除项、期间累计/全年预计各自取数并标注（期间累计不替全年预计；历史时点价格/估值不用当天值替代，缺失按缺失处理）。
- **跨期状态切换与最大回撤**：资产/持仓/计量规则切换时按切换前/当期/下期口径分算，不直接跨口径相减。最大回撤默认 `MAX((截至当期峰值-当前值)/截至当期峰值)`（正数表跌幅，分母必为峰值；沿用用户/原模板符号约定但不换分母）。

### 科目分类与标准结构

多条件费用/资格/分档将各条件分别绑定输入格按优先级组合；**同一资格规则由各适用角色或编码共同引用**（不因名称相近合并待遇，不只在单一选项设限）。多期模型按实际表头与科目列设置 `freeze_panes`，用统一公式模板批量落格，**历史期有原始输入的派生指标同样计算**（不因标为实绩而留空）；估值主输出、中间序列（如日收益率）、明细底稿与逐期序号/折现因子须真实落表并公式派生。

**IS 关键分类（GAAP/IFRS）**：

| 分类 | 示例 | 常见错误 |
| --- | --- | --- |
| Revenue | Product / Service / Subscription / License | 混入 Other Income |
| COGS | 直接人工/材料、制造费用、SaaS hosting、支付处理费 | 误归 Implementation SG&A / Customer Success |
| SG&A | G&A、Sales & Marketing、Implementation / CS / Ops SG&A、Shared Service | Marketing 误归 COGS；漏分摊费用 |
| R&D | Research、Product Dev、Engineering Payroll | 并入 G&A |
| D&A | Depreciation、Amortization | 埋在 COGS/SG&A |
| Non-operating | Interest、FX、One-time Items | 与 Operating Income 混淆 |
| Tax | Income Tax Expense / Benefit | 当作经营费用 |

- **IS 骨架**：`Revenue (Total) - COGS (Total) = Gross Profit (Margin%) - OpEx (Total) = EBITDA (Margin%) - D&A = EBIT - Interest/Other = Pre-tax Income - Tax = Net Income (Margin% / EPS)`。
- **BS 骨架**：按 Current（Cash/AR/Inventory/Prepaids；AP/Accrued/ST Debt/Deferred Rev）与 Non-current（PP&E/Goodwill/Intangibles；LT Debt/Deferred Tax）拆分；必含 `Total Assets`、`Total Liabilities`、`Total Equity`、`Total L&E` 及 `Check: Total Assets - Total L&E = 0`。
- **CFS 骨架（间接法）**：Net Income 起步，加回 D&A/SBC，调 WC 与 Deferred Tax，分 CFO/CFI/CFF、Net Change、Beginning/Ending Cash；勾稽 `Ending Cash = BS Cash`，Retained Earnings 按 Net Income/Dividends 滚动。
- **DCF 骨架**：`1. Key Assumptions → 2. Revenue/EBITDA/EBIT/NOPAT → 3. +D&A - CapEx - ΔNWC = UFCF → 4. Discount Factor/PV（时点0单列，Excel NPV首项为第1期）→ 5. Terminal Value → 6. EV→Equity Value→Implied Share Price → 7. Sensitivity`。

### 多 Sheet 拆分与横向年份布局

专业模型按 `Assumptions → Calc → Sensitivity → Output` 单向分层（禁循环引用；Sensitivity 直接引用 Calc 不多级穿透；Calc 中间表用公式引用源表，不用 Python 静态展开切断联动）。用户限定子表数/名时在表内分区，不擅加 Calc/Check 页；未限定时：DCF/LBO 拆 `Assumptions`/`DCF - Calc`/`Sensitivity`/`Output`，三表拆 `Assumptions`/`IS`/`BS`/`CFS`/`Supporting Schedules`/`Check`；简单整理/费用汇总/Variance/单页 Comps/<40 行逻辑块可不拆。

```python
# 跨 sheet 引用（openpyxl）：Assumptions 蓝色输入；含跨表引用 → 绿色
ws_asm['B7'], ws_asm['B7'].font = 0.10, blue_font           # WACC
ws_asm['B8'], ws_asm['B8'].font = 0.05, blue_font           # Revenue Growth
ws_dcf['E20'], ws_dcf['E20'].font = "='Assumptions'!$B$7", green_font
ws_dcf['F7'],  ws_dcf['F7'].font  = "=E7*(1+'Assumptions'!$B$8)", green_font
```

- **时间横向、科目纵向**，跨表年份列严格对齐（如 `FY2023A / FY2024A / FY2025E / FY2026E`）；按年变化的假设同样横向对齐，永续假设（WACC/Terminal Growth）置于 Assumptions 上方。
- 历史（A）与预测（E/B）用年份后缀 + 表头底色/字体色统一区分（不靠竖线）；多期/汇总表首存设 `freeze_panes` 于**表头末行下一行 + 左侧固定标识列右侧一格**（如科目 A 列、表头 4 行 → `B5`，不机械写 `A2`）。

### 假设值、公式与舍入口径

1. **公式优先（严禁把 Python 算出的派生数写死）**：除用户明示固定结果外，仅三类允许静态值：① 历史真实数据；② 蓝色输入假设；③ 标明来源的外部静态取数。其余增长率、占比、同比、推算中间量与结果一律写引用单元格的公式，假设集中放 Assumptions 蓝字区，禁把 Growth/Margin/WACC/Tax/倍数硬编码进公式。
2. **说明列禁裸 `=`**：openpyxl 写公式说明加文字前缀或 `cell.data_type='s'`（或用 `scripts.sheet_data.write_cell_value`），防 `#NAME?`/`#N/A`。
3. **同一输入贯穿明细与方案汇总**：公共输入（本金/日期/规模）单点来源，明细与各方案行均公式引用；各方案特有期限/费率按自身取值，各方案分别展开逐期明细并汇总引用自身明细。
4. **舍入口径一致**：默认存完整精度仅以 `number_format` 控显（写入前禁 Python `round()` 截断）；用户明确要求四舍五入存储时用 `ROUND` 落格（如 `C2=ROUND(项1,2)`、`D2=ROUND(项2,2)`、`E2=C2+D2`、`SUM(E2:E13)`），尾期结清余差且保持 `付款=本金+利息`；禁明细用 `ROUND` 而汇总用未舍入闭式公式。Python 十进制金额用 `Decimal(str(value))`。
5. **固定利率等间隔期末还款用 `write_schedule`**（非等间隔/日计息/浮动利率/特殊尾差自行构建）：`rate` 为每期利率格、`periods` 为总期数格、`capacity` 按最大期数预留、`method` 取 `annuity`/`equal_principal`/`interest_only`、`digits=None` 仅用于无需逐期舍入；已有模板列序不同传完整 `column_map`（不覆写日期列），超容量/非法返 `#N/A`：

```python
from scripts.loan_schedule import write_schedule

schedule = write_schedule(calc_ws, principal="'输入'!$B$2", rate="'输入'!$B$3",
                          periods="'输入'!$B$4", method="annuity", capacity=60,
                          start_row=2, digits=2,
                          column_map={'period': 1, 'opening': 3, 'payment': 4,
                                      'principal': 5, 'interest': 6, 'closing': 7})
summary_ws['B2'] = schedule['input_formula']
summary_ws['C2'] = schedule['totals']['payment']
summary_ws['D2'] = schedule['totals']['interest']
```

6. **绝对引用 `$`**：同行逐年值 `A1`；单一永续假设 `$B$7`；同列逐行假设 `$B7`；年份标题行 `B$4`。
7. **无缓存与缺 LibreOffice**：新公式 `data_only=True` 为 `None`，须读重算成功副本；缺 LibreOffice 按主文档说明未完成，禁改用其他引擎。

### 说明注释

复杂模型或口径不易从表内看出时在表尾设紧凑说明区（不设总标题、不用“Notes”开头，灰斜体同字号，每段连续文本，以标签开头），按需选：`Methodology:`、`Key assumptions:`、`Sources:`（`Source: [来源], [日期], [页/表/字段]`，缩写 FY/CY/LTM/NTM/CAGR/YoY/QoQ 一致，推算必追溯来源）、`Color convention:`（仍用灰斜体，不用对应色）。说明区不能替代可编辑 Assumptions。

## 视觉规范

### 字体颜色与商务蓝背景配色

openpyxl 传不带 `#` 的 6 位 hex；飞书 CLI 传带 `#`。除顶部大标题外全表统一字号（如 `Calibri 10`）。**专业财务报表和模型的装饰背景不用绿/红**，日常台账条件预警与 Variance 正负差异仍可用绿/红编码（Bull/Base/Bear 靠文字标签或商务蓝三档深浅区分）。

| 类别 | openpyxl hex | 用途 |
| --- | --- | --- |
| 字体·蓝 | `3030D0` | 直接键入的可编辑假设/驱动项（非公式） |
| 字体·黑 | `000000` | 本表公式或普通文本（小计/合计加粗） |
| 字体·绿 | `308030` | 含同簿跨 sheet 引用的公式 |
| 字体·红 | `D03030` | 外部文件/系统链接（慎用） |
| 字体·灰斜 | `808080` + italic | 注释、YoY/Margin 辅助行、单位与来源（不做背景） |
| 背景·深蓝 | `006185` | **大标题行（必有深蓝底+放大白字加粗，禁白底；看板页除外）**、主表头、一级分区 |
| 背景·中蓝 | `049FD7` | 二级表头、分组标题（白字加粗） |
| 背景·浅蓝 | `D9F3FD` | 信息区、汇总行、三级标题（黑字） |
| 分隔线 | `D0D8E8` | 细分隔线 |
| 背景·浅黄 | `FFF2CC` | 关键可编辑假设区 / Sensitivity baseline 交点（唯一非蓝高亮） |

普通数据行白底无填充；同/不同层级分区标题保持**相同左右填充列范围**，靠三档蓝色区分层级；父级加粗、子项 `Alignment(indent=1)`：

```python
from openpyxl.styles import Font, PatternFill, Alignment, Side, Border
FONT, SIZE = 'Calibri', 10
blue_font  = Font(name=FONT, size=SIZE, color='3030D0')
black_font = Font(name=FONT, size=SIZE)
black_bold = Font(name=FONT, size=SIZE, bold=True)
green_font = Font(name=FONT, size=SIZE, color='308030')
aux_font   = Font(name=FONT, size=SIZE, color='808080', italic=True)
title_font = Font(name=FONT, size=SIZE+2, bold=True, color='FFFFFF')
hdr_font   = Font(name=FONT, size=SIZE, bold=True, color='FFFFFF')
HEADER_BG, SECOND_BG, LIGHT_BG, BASELINE_BG = '006185', '049FD7', 'D9F3FD', 'FFF2CC'

def section_header(ws, row, c_start, c_end, text, bg=HEADER_BG, font=hdr_font):
    ws.merge_cells(start_row=row, start_column=c_start, end_row=row, end_column=c_end)
    for c in range(c_start, c_end + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font = PatternFill('solid', fgColor=bg), font
        cell.alignment = Alignment(horizontal='left', vertical='center')
    ws.cell(row=row, column=c_start).value = text
```

### 数字格式、单位、网格线、列宽与边框

按用途选负数/零值格式：专业报表/估值模型负数用括号、零值显 `-`；日常经营台账/工资/库存负数保留负号（`#,##0.00;-#,##0.00;0.00`）、零值显 `0`。

| 数据类型 | 推荐 `number_format` |
| --- | --- |
| 年份 | `0`（禁千分位） |
| 整数 / 小数 | `#,##0;(#,##0);"-"` / `#,##0.0;(#,##0.0);"-"`（或两位小数） |
| 货币 | `$#,##0;($#,##0);"-"` 或 `$#,##0.00;($#,##0.00);"-"`（窄符号列单放 `$`/`¥` 时数值列不带符号） |
| 百分比 | `0.0%;(0.0%);"-"` 或 `0.00%;(0.00%);"-"`（同表一致，负百分比同用括号） |
| 估值倍数 / 股数 | `0.0" x"` / `#,##0` |

- 专业模型零值显 `-`、负数用括号 `(123)` / `(20.5%)`；用户指定“保留 N 位小数”时，全部相关指标（含极小 p 值）统一补零格式（`0.00`/`0.0000`/`0.000000`，不转科学计数、不混入文本标记）；未指定时常规 1–2 位小数、`p < 1e-4` 可用 `0.00E+00`。
- **单位标注**：全表统一在标题下灰斜体标注（如 `($ in Millions, Except Per Share Data)`）；多单位在字段名后直接标（如 `Revenue ($mm)`）。
- **网格线必关**：每个 sheet 执行 `ws.sheet_view.showGridLines = False`。
- **列宽**：左留白列 `2`、缩进/货币符号窄列 `2.43–3`、标签/科目列 `26–40`、年份列 `7–9`（≤10 且等宽）。
- **边框**（普通数据行无边框，**严禁年份列竖线**）：小计上细线 `Border(top=thin)`；关键小计（GP/EBITDA/NOPAT/UFCF）上细线 + 加粗；最终合计（Net Income/Total Assets/Ending Cash/Implied Share Price）上细线 + 下双线 `Border(top=thin, bottom=double)` + 加粗。

### Sensitivity / Scenario

禁色阶、数据条、斑马纹、图标集、彩虹色。行列轴以 baseline 为中心等距展开，交点浅黄 `#FFF2CC` + 加粗，轴表头浅蓝 `D9F3FD`，数据格白底 + 浅灰细框 `Side(style='thin', color='BFBFBF')`（唯一竖线例外），同 `number_format`，标题下灰斜体注指标。**每个情景格须通过公式或输入联动全链路重算**（禁写死静态值或冻结中间表做线性扰动）。

## 落地提示（按引擎）

- **本地 `.xlsx`**：用 openpyxl 实现上述样式（批量可用 `python3 scripts/excel_format_range.py`；仅明确要求美观/看板时读 `references/ref-excel-components.md` 用 `Book("financial")`），6 位 hex 不带 `#`。
- **飞书表格**：写值/公式按 `references/lark-sheets-write-cells.md`；样式/合并/列宽行高/冻结一次 `references/lark-sheets-styles-put.md` 交付；跨类型顺序链用 `references/lark-sheets-batch-update.md`；公式按 `references/lark-sheets-formula-translation.md` 重写；颜色带 `#`。
- 先 Python 生成 `.xlsx` 再导入飞书：在 `.xlsx` 阶段落实全规范；导入后按 `references/lark-sheets-workbook.md` 处理 `data.extra` 并交付，仅用户要求时提供预览。

===== 全文完（共 181 行）=====
