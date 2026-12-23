---
name: sheet
version: 4.4.0
description: "表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。"
metadata:
  requires:
    bins: ["lark-cli", "python3"]
  cliHelp: "lark-cli sheets --help"
---
> ⚠️ **强制前置条件**：本文档共 228 行，指令与约束分散在各处。必须读到末行「全文完」再执行任何其它操作——即使已找到当前所需的指令也不得提前停止；未见该标记前不得调用 Bash、`--help` 或任何其它工具，被截断就调整 `offset` 续读。本技能所有文档末行均有该标记。

# 表格全场景处理技能（sheet）

覆盖本地 Excel 与飞书在线表格。**本技能不负责获取外部信息**（标准值、行情、法规参数），所需外部字段先用已授权来源取得，保留口径、单位与缺失原因，不把缺失值补 0；来源受阻时说明限制。

## 0. 先确定模式，再读业务参考文档

按本轮完整需求分流，必要时先读数据；续轮可复用已加载规则，模式或动作变化时补读。用户要求的核验始终执行。

1. **确认入口**：本轮 `<system-reminder>` 的 `<current-state>` 直接指定 `references/mode-speed-first.md` 时，优先按“直接指定”执行，不再判断难度；以下两条仅用于自动分流。
2. **自动分流走标准模式**：编辑已有工作簿、模板或前轮产物（含同簿新增结果页、另存副本；仅参考原表建独立新作品除外）；多源异构合并或非结构化文本提取；复核/校验/审计/验收；统计推断、回测、跨期模拟、多指标时序风险或先估计再预测；外部事实核查、开放式语义判断、口径推断、异常溯源、全面勾稽或影响不明删改。规则明确、公式已给定、改动少也不降级。
3. **排除第 2 条后，满足下表三项即自动选速度优先**（信息不足先读必要数据，仍不明则标准模式；职业、金融字段、格式、表数与步骤数不单独决定模式）：

| 条件 | 判断标准 |
| --- | --- |
| 口径明确 | 输入结构、字段、口径、范围及重复/未匹配处置已明确，不自行补设业务口径 |
| 计算直接 | 独立新产物中的逐行公式/公式串联、固定键关联、给定分组/分箱汇总、同构数据合并或常规图表 |
| 覆盖直观 | 一组代表性记录即可覆盖各规则与受影响子表的关键值、公式及数据范围 |

**速度优先立即读 [mode-speed-first.md](references/mode-speed-first.md)**：按该文档执行，不叠加标准必读，后续轮次重判。兼容、保护、授权与交付不变。

## 一、通用流程（两套引擎都适用）

**判断环境 → 选引擎 → 定交付 → 执行**。用户明确要求仅本地处理、禁止上传或拒绝在线时，不转在线，失败兜底也不例外；不使用用户禁用的语言/工具。

**最小处理**：
- **最小触碰**：复用已有数据；未点名子表时仅遍历 `sheet_state == 'visible'` 可见表，隐藏表与非目标页原样不动；局部回填只改授权格，不刷非目标样式、不覆写非目标原值/文本类型与公式列（不擅包 `IFERROR`）、不在授权区外加辅助列；新增关联列写指定或预留列（无指定且允许扩列时紧邻基准列，不破原引用），不删空行、不覆盖分页占位行；点名多文件逐一处理。
- **保真合并与匹配**：多表合并取全部源表有效字段并集（不按首表截断，右侧有效额外列不截丢）；汇总排除含纵向 `SUM/SUBTOTAL` 或标识列全空仅数值的表尾/分组汇总行（不误删含行内计算的正常明细）；表头、附注与批注中的例外条款编入计算；精确匹配区分版本/型号尾缀，精确同名命中优先于近似/带修饰变体及表内历史参考列，无命中留空（不跨版本代填）；清洗仅用于比对，回填保留前导符号（`/`、`-`、`0`、空格）与内部空格。
- **公式与数字格式**：派生值与分组汇总默认写公式覆盖完整目标区与模板公式列（引用源格，无命中/空输入由公式分支返空或 0，仅业务/模板明确要求时保留物理空白；禁硬编码 Python 算值或行级常量，不只在合计行写 `SUM`）；说明列禁裸 `=` 开头（加前缀或文本态防 `#NAME?`/`#N/A`）；数值列缺失/无数据默认留空（不把缺失占位改写为 `0`），真实零值写数值 `0`（可用格式显 `-`），禁写 `—`/`N/A` 文本；日期、百分比与小数列显式设 `number_format`（不留 `General`），长编号（≥15位）文本态设 `@`。不额外自检，纯文件操作不打开重存。

### 1. 运行环境

只取最后一个含 `Main project directory` 的 `<system-reminder>`（SR）：有 `Computer OS` 时，Windows/Mac 为本地，其余为云电脑；无OS时，`/home/user/Doubao/…` 为云电脑，其余路径为本地。仍不明时按云电脑交付。

**本地或环境不明：先完整 Read `references/ref-local-compat.md`**；同一SR的OS/路径表明Windows时再读 `references/ref-windows-compat.md`，与是否用CLI无关。Canvas状态、路径定位和失败恢复按兼容参考执行。

### 2. 选引擎（按数据位置，不按交付载体）

- **Excel 引擎**：新建且无在线表，或仅本地文件（xlsx/xls/csv）；按下方入口处理。要求图表/透视表/条件格式时建原生对象（本地 Excel 图表用 `openpyxl.chart`，在线表导入后用 CLI 补建，不以公式表或 `matplotlib` 等静态图片替代），已有对象复用；导入成功不代表对象齐全。
- **飞书引擎**：`/sheets/`、`/spreadsheets/`、指向电子表格的 `/wiki/` 或token；按路径/token，不按域名。
- **本地Canvas `file_status=open`**：用飞书引擎及 `--spreadsheet-token`（不传 `--url`）；仅改底层产物，不写真实文件、不导出，交原路径并提醒保存。未打开/已关闭的本地文件按SR `path` 用Excel引擎改原文件（先备份，备份不交付）。

走在线分支时，优先将 `python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json` 接在最后一次保存后（自动执行导入前兼容归一化与风险检测，脚本可用时不绕开它裸调 `+workbook-import`）；仅无脚本时才在文件目录执行 `lark-cli sheets +workbook-import --file ./output.xlsx`。不默认重算；已有回执沿原在线对象继续，不从旧副本重导。

### 3. 交付契约

**产物载体**：需要交付表格时，按以下规则选择飞书表格或本地文件。

- **默认交在线表格**：云电脑新建/编辑、本地电脑新建，无论用户称为“Excel”、“.xls/.xlsx/.csv”还是“表格”，都交付飞书表格（要求可下载/原文件或未提链接不等于只要本地，未拒绝在线时仍先按默认路径导入，不因预先猜测不兼容跳过导入）；已有在线表沿原URL继续，本地产物按「保存本轮文件 → 导入 → 经 `present_files` 交付在线表格」完成，不把导入留作收尾时再决定的可选步骤。本地保存与改名副本只是加工/导入中间文件，导入成功后只经 `present_files` 交付在线表格，不附带本地文件。用户或宿主明确限制上传时不导入；可重试的导入错误重试一次，仍失败交本地并说明；缺URL按 `references/lark-sheets-workbook.md` 恢复，不重导。
- **本地电脑上的编辑任务**：改在线表经 `present_files` 交付在线表格，改本地文件交原路径，无需导入；不把 token 拼成在线链接。
- **用户选择优先**：明确拒绝在线交本地；改本地但要求在线按授权导入；明确只要在线不附本地。Canvas打开时先由用户保存再导真实文件。

**默认仅交在线表格，非必要不双交**：只经 `present_files` 交付在线表格（URL只填参数，回复正文只用产物名、不输出URL），不附带导入源Excel。口语称“生成/输出/构建 Excel”不等于要求本地文件；导入成功且 `compatibility.reports` 与 `compatibility.local_risks` 均为空时，不得以“含飞书支持的常规图表/活公式/方便离线查看”为由自行附带本地文件。仅两类情形且用户未限制单载体时才双交：① 用户明确要求下载、离线/打印文件或本地原件；② 存在飞书无法在线替代的实质性原生能力/保真损失。用户明确只要一种载体时按要求；双交标明差异，在线修改后的旧本地快照不能当最新成果，不为双交额外导出或校验。

**兼容性**：走在线分支时先按默认路径导入，不因预先猜测不兼容跳过导入。导入回执 `data.extra` 或 `compatibility.local_risks` 报不兼容，或涉及原生敏感性Data Table/无法在线重建的原生图表时，先判断是否可用在线CLI补齐；无法替代时保留完整Excel，在线版可用则双交并说明限制，否则仅交完整Excel。无实质损失不双交；不在已退化副本上加工后导出冒充完整模型，不删必需内容消警告。

**按需求交付**：用户要求表格、明细清单、榜单文件、计算过程或可联动模型，或基于上传表格做多表比对、跨表交集/差异名单、多维汇总/分组极值统计、全表概率/排名对比、相关性/趋势或归因分析、或需附图表的分析报告（且未明确只要文字或指定其他非表格文档）时，复用已有取数与计算结果生成所需产物并将汇总数据表与所需原生图表落入表格产物，结论写入对应结果区，按约定载体交付；正文摘要、Markdown 或静态截图不能代替产物，不为制表重复计算或增加未要求的字段。正文关键数值直接复用表内最终结果；明确仅由文件承载时不额外输出文字表。仅当用户只做简短事实查询、口径解释或文字建议（无需汇总表、计算过程或图表），或明确只要文字时不额外制表。仅请求分析不等于授权修改原表，摘要不省略要求的内容、范围或精度。

**文件名**：沿用用户指定的名称。工作簿标题去掉扩展名，附件保留全名，`/` 换成 `-`；已有表不因此改名。

**交付范围**：默认只交用户要求的最终产物；构建脚本和临时预览仅在用户明确要求时提供。

**每轮必交**：操作后经宿主 `present_files` 交成果，传非空 `artifacts`（含 `name` 与真实 `source`，复用 `host_delivery.artifacts`，仅双交时追加Excel、不替在线条目）；`performed=false` 表示未交付，后台取回执后继续交付，前轮已交或URL未变也不省略。失败按回执重发一次，这次调用真的发生并成功、回执列出条目后再说明完成；正文只用产物名、不输出URL，仅宿主未提供交付工具时在正文给真实URL/路径，不拼造链接。

### 4. 开工纪律（执行期）

**只恢复失败部分**：同一输出单写入者；同源取数与连续加工沿用同一处理链，不因子表或阶段不同重复委派。后台沿原任务ID取结果，不重启在途任务或读半成品；独立的脚本局部修改可同次合并提交，终态失败只恢复当前阶段，见 `references/guide-execution-flow.md`。

工具以宿主清单为准。宿主提示“飞书连接器未启用”时，不据此跳过已获上传授权的 CLI 路径；CLI 是否可用按实际调用结果处理。工具不存在、鉴权失败、能力不支持或同类网络错误后，停止受阻路径，保留成果并说明未完成项；不绕过授权或轮换接口盲目尝试，仅在输入、授权或能力有效变化后恢复。
**模板与时间参数**：集中设置输入参数；新建含时间模板且未指定固定期间时，提供可编辑起始日期/年份/周期并注明初值，派生数值、日期、标题、汇总、图表与条件格式均用公式联动。

**语义与来源**：处理完整记录，保留原文、身份键、期间、单位及来源，不把推断写成事实。提取回填原串，用原始偏移连续切片，不删字拼接；翻译/改写保留原意（不正则删标点、迁入已有列对齐前缀）。匹配冲突不取首条，同实体连续先归一化归组（原文不变）再排组内；等级排序优先用给定序/编码，按称谓匹配时先识别带修饰词的完整称谓再判主词，顺序不明保留原序；真实0与缺失分开。详规则读 `references/guide-data-processing.md`。

**新建总览或摘要页含指标卡时，指标卡置于标题与期间口径后、子表导航与长说明前**（用户指定顺序和既有模板优先）。**数值/日期导航入口**：需在线导入且兼作跳转时，按 `references/ref-excel-components.md` 分离计算值与文字入口；固定月历用 `book.calendar(..., date_links=...)`，可切月月历见 `references/ref-scene-calendar-plan.md`。

**图表标签（通用）**：折线图及组合图折线系列默认关逐点标签，仅用户要求时开启；末点、峰值等单点可按需单设。

**附件读取**：`.xlsx`直接用openpyxl，`.xls`直接用`xlrd`或`pandas.read_excel(engine='xlrd')`，不预读文件头；仅当库按扩展名拒绝时看前4字节：`PK\x03\x04`复制为`.xlsx`后用openpyxl读取，`\xd0\xcf\x11\xe0`用xlrd。只读用 `openpyxl.load_workbook(path, read_only=True, data_only=False)`，尺寸不明先 `ws.reset_dimensions()`，一次 `iter_rows` 后 `close()`；超大表用 `python3 scripts/excel_read_rows.py ./source.xlsx --sheet '明细' --columns A:F --output-path ./rows.ndjson`，结构不明用 `python3 scripts/excel_preview_rows.py ./source.xlsx --rows 5 --max-columns 40 --max-chars 8000`。编辑直接用下表加载器，缺包同解释器安装。

**Excel 主题与视觉组件（标准模式按需启用）**：用户指定配色与既有模板优先；标准模式新建表**默认不调用 `Book` 视觉组件**，按 `references/ref-excel-visual-standards.md` 简洁建表，不擅自加总览页、KPI 卡或图表。**仅当用户明确要求美观 / 美化 / 设计感 / 看板 / 仪表盘 / 可视化展示 / 汇报级模板，或明确要 KPI、月历、甘特图组件时**，才读 `references/ref-excel-components.md` 并从 `Book` 起步（既有 `.xlsx` 加展示页用 `Book.open(path)`；财务用 `financial`；单行 KPI 3–4 张，示例见 `scripts/excel_designer_example.py`）。速度优先按 `references/mode-speed-first.md`。

**按修改类型选入口**：已有结构内仅改值、改公式、清洗或追加记录时免读组件；编辑沿用原簿，不新建空簿复刻，只补内容保留原样式，结构/样式不走内容补丁器。新增区表头、值、公式及格式共用字段映射，不手改XML或为调用脚本重复取数。

`scripts/` 相对已加载的技能目录；自写脚本把技能根目录加入 `sys.path` 后导入 `scripts.*`，不安装同名包。业务文件用工作目录相对路径，示例见 `references/guide-data-processing.md`。

| 当前操作与适用范围 | 可直接调用的入口 | 动手前读 |
| --- | --- | --- |
| 原簿新增结果页或改结构/样式 | `from scripts.excel_load_workbook import load_workbook; wb = load_workbook('./source.xlsx')`，用 `wb.create_sheet(...)` 追加分析页，原页及全部记录保留；只改授权范围，不从空簿重建；明细区已有筛选且扩行/扩列时同步扩 `ws.auto_filter.ref`（不含表外备注/合计） | `references/guide-execution-flow.md`；改样式再读视觉规范 |
| 原xlsx布局/样式不变，只补值、普通公式或原文片段；特殊对象除外 | 在线交付且本地加工完成：`python3 scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx --changes ./changes.json --scope '明细!D2:D20' --publish-state ./publish.json --name "交付标题"`；仅本地、禁止上传或未完工时省略发布参数。精确普通值关联用 `--lookup ./lookup.json` **替代** `--changes`（非清洗/聚合/动态联动） | `references/guide-excel-content-edit.md` |
| 从零新建字段表，分块有收益；不用于已有表/模板 | 在线交付且本地加工完成：`python3 scripts/excel_build_workbook.py --spec ./book.json --output ./report.xlsx --publish-state ./publish.json --name "交付标题"`；仅本地、禁止上传或未完工时省略发布参数；小表、已有CSV/DataFrame/流式链沿用原方法 | 仅实际调用本脚本时读 `references/guide-excel-build.md` |
| 异构字段/完整匹配候选，无等价实现 | `from scripts.sheet_data import MappedTable, UniqueLookup`；追加用 `table.write_rows(worksheet, start_row=start_row, column_map=target_columns)`；`match.value` 取唯一值，`match.project(fields)` 列全 | `references/guide-data-processing.md` |
| 固定利率、等间隔期末还款，无等价实现；其他合同不适用 | `from scripts.loan_schedule import write_schedule`；`write_schedule(calc_ws, principal="'输入'!$B$2", rate="'输入'!$B$3", periods="'输入'!$B$4", method="annuity", capacity=60, start_row=2, digits=None)` | `references/ref-financial-modeling-standards.md` |
| 需计算值、用户核验或定位计算异常（不拆表重算、调版式不重算） | `python3 scripts/excel_recalculate.py ./output.xlsx --read-range '汇总!B2:D6'`（多区合并单次，≤16区/1000格）；编辑或在线发布同次追加范围 | 仅调用时读 `references/guide-excel-calculation.md` |
| 本地处理完成，允许上传且在线交付 | `python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json`；收尾确需计算值时同次加 `--read-range '汇总!B2:D6'`，不再先单独重算 | 仅调用时读 `references/guide-excel-calculation.md` |
| 转换/预览：用户要求、后续依赖或已知具体版式异常 | `python3 scripts/excel_lo_convert.py ./output.xlsx pdf --outdir ./preview` | `references/ref-excel-visual-standards.md`；重复CSV/XLSX转换读 `references/guide-excel-calculation.md` |

上表发布参数仅用于在线分支，禁止上传时省略；其它路径保存后接 `excel_publish.py`（`--name` 传标题，需计算值加 `--read-range`），`values_only` 仅取值不用于编辑/导入，成功后将 `host_delivery.artifacts` 交宿主。

**LibreOffice 只走随包脚本且尽量少调**：不直跑 `soffice`/`libreoffice`/`unoconv`、不预跑 `which soffice`/`ls scripts/` 探查或清进程。仅在用户要求格式转换 / 预览、后续依赖转换结果或已知具体版式异常时转换；未触发上述条件时不主动渲染 PNG / PDF 预览。改完按需单次重算（在线取值用 `excel_publish.py --read-range` 合一），不反复改格重算、不删 `.sheet-calculated` 缓存、纯版式不重算、不循环逐表调 `excel_lo_convert.py png`；按回执 `status`/`action` 恢复，可选预览超时停该分支。缺 LibreOffice 不安装，**严禁改用其他引擎（Excel App、Excel COM/`win32com`/`xlwings`、WPS、Numbers/AppleScript、Python公式库 `formulas`/`xlcalculator`/`pycel`、HTML/浏览器截图）**，说明未完成项并继续原交付，不用 `2>&1 | tail` 掩盖失败。

另附 `excel_chart_layout_info.py`（读布局）与 `excel_chart_export_pdf.py`（单图导 PDF），用法见 `references/ref-excel-components.md`。

## 二、标准模式动手前必读的 References

**标准模式先读当前动作命中的所有reference；速度优先按 `references/mode-speed-first.md`，不叠加强制预读**。环境兼容按前述条件必读；本地操作另见上表，在线对象见第三节。

| 引擎 | 动作触发条件 | 动手前读 |
| --- | --- | --- |
| 通用 | 仅复制、改名、导入或导出文件，不处理表内内容 | `references/lark-sheets-workbook.md` |
| 通用 | 读取/处理已有表内容（非纯文件操作） | `references/guide-execution-flow.md`；保留原表，未指定结果位置写新页；追加不丢旧行，指定就地改时按授权 |
| 通用 | 财务/金融数据整理、建模或分析（含营收/成本/利润/损益/现金流/折旧/资产负债/预算/税务/薪酬/贷款/债券/利率/投资/估值/DCF/LBO/EBITDA/IRR/NPV/三表） | `references/ref-financial-modeling-standards.md`；公式生成先按生效时点、资格/豁免分支，再应用费率与滚动余额；派生指标不因历史期而留空 |
| 通用 | 需处理语义/来源歧义、匹配冲突、异构字段映射或模型分块写入；规则与实现已明确时不触发 | `references/guide-data-processing.md`；规则明确的填值、求和、排序等直接复用现有链路，不追加阅读或取数 |
| 飞书 | 写公式 | `references/lark-sheets-formula-translation.md`；飞书与 Excel 的函数有差异 |
| 飞书 | 用户要求诊断公式 | `references/lark-sheets-formula-verify.md` |
| 飞书 | 设置样式、尺寸、数字格式或美化 | `references/lark-sheets-visual-standards.md`；除非用户明确要求调整已有表样式/版式，否则**禁止**调用 `scripts/lark_theme_styles.py` 或套用 A 列留白、页头合并与 `+sheet-hide-gridline` |
| Excel | 新建或修改样式、尺寸、合并布局，或制作报表、打印预览；模板只补内容且保留原格式时不触发 | `references/ref-excel-visual-standards.md` |
| **Excel** | 用户明确要求美观 / 美化 / 看板 / 仪表盘 / 展示组件（KPI、月历、甘特图） | `references/ref-excel-components.md`——标题、表格、KPI、导航、月历、图表与甘特图组件 |
| **Excel** | 多表进销存 / 出入库联动台账或库存模板（简单登记表免读） | `references/ref-scene-ledger-inventory.md` |
| 通用 | 日历、预约或学习计划 | `references/ref-scene-calendar-plan.md` |
| 通用 | 生产进度、工程报价、施工或人员/机械计划 | `references/ref-scene-project-resources.md` |
| **Excel** | 排行、占比、统计、回归、聚类、时序或其他数据建模 | `references/ref-data-analysis.md` |

## 三、飞书表格引擎（`lark-cli sheets`）——Excel 引擎任务无需读取本章

### 场景 → 命令速查

> **标准模式**：按当前动作选行；下一步必须 Read 该行 reference，读取完成前不得执行命令。只读命中的文档；含公式 / 样式等横切动作时再读对应规范，禁止用目录枚举代替 Read。

> **速度优先模式**：本表用于查命令，reference 按 `references/mode-speed-first.md` 的规则按需读取。

| 你要做的事 | ✅ 正确写法 | 操作参考（标准模式动手前读） |
| --- | --- | --- |
| 读数据 | `+csv-get`（纯值/CSV）、`+cells-get`（公式/样式/批注）<br>**默认读全量**，不必分页；结果过大时自动落盘，按回执的 `output_path` 读文件 | 读 `references/lark-sheets-read-data.md` |
| 写入数据 | `+csv-put`（无类型歧义纯文本）、`+table-put`（typed；量值/真日期；标签/编号/前导零/文本数字用 object，禁裸 csv-put；不支持公式，仅局部补填且需严格保留已有格样式时改用 `+cells-set`）、`+cells-set`（公式/富写入/局部保留原样式补值，同表多列或多区合并为单次 `--writes` 批量提交，每批可容 20–50 行，避免逐列往返；模板内容与样式均可覆盖时才用 `--copy-to-range`）、`+cells-set-style`（样式）、`+cells-set-image`（单元格图片） | 读 `references/lark-sheets-write-cells.md` |
| 格式继承（新列/新行） | 物理插行 / 插列用 `+dim-insert --inherit-style before\|after`；新区域用 `+range-copy --paste-type formats` 先铺样式再写值；已有格仅补内容时保留原样式，用户要求复制格式时才套模板 | 读 `references/lark-sheets-range-operations.md`；插行插列再读 `references/lark-sheets-sheet-structure.md` |
| 查询 / 设置用户指定的字体 | 先用 `+font-list --output-path ./fonts.json` 按名称或别名匹配目标样式，再用其 `styles[].write_value` 写入（原名与之一致时原样保留，含中文，不擅自换字体） | 读 `references/lark-sheets-workbook.md` |
| 工作簿操作 | `+workbook-create`、`+workbook-info`、`+workbook-import`、`+sheet-copy`、`+revision-get`、`+workbook-export`；读取导入回执的 `data.extra`，有合适方案时优先考虑替代，不强制替换；确有无法在线替代的实质损失时才附完整 Excel 双交或仅交 Excel 并说明差异 | 读 `references/lark-sheets-workbook.md` |
| 行列操作 | 排序用 `+range-sort` 原子移动整行；布局变更才用 `+cells-merge` / `+cells-unmerge`，仅补内容保留合并区、写左上角，新增结果列不合并原数据区（若原表有横跨全表的标题/表尾合并区且新列同属该表，同步扩展其横向跨度）；清空内容才用 `+cells-clear`；尺寸用 `+cols-resize` / `+rows-resize` | 读 `references/lark-sheets-range-operations.md`；涉结构布局再读 `references/lark-sheets-sheet-structure.md` |
| 美化收尾 | `+styles-put`：样式 / 合并 / 行高列宽 / 冻结**一份规格一次交付**，不要拆成多次 `+cells-set-style` / `+cells-merge` / `+cols-resize`（十几次往返换同一个结果）；只冻结表头用 `+dim-freeze --rows 1`——**没有 `+sheet-freeze` 这个命令** | 读 `references/lark-sheets-styles-put.md` |
| 子表结构 | `+sheet-info`、`+dim-insert`；插行列后填值合入 `+batch-update --operations @ops.json --yes`，后续坐标按前序修改计算；删整行 / 列用 `+dim-delete`，不能用 clear 代替 | 读 `references/lark-sheets-sheet-structure.md`；成套修改再读 `references/lark-sheets-batch-update.md` |
| 画图表 / 可视化 / 柱状图 / 折线图 / 饼图 / 趋势 / 占比 | 单图用 `+chart-create-basic`，多图用扁平输入的 `+batch-chart-create`；改已有图的数据源用 `+chart-data-update`、配置用 `+chart-config-update`；只有语义 shortcut 表达不了的单系列 / 单数据点 / 高级字段才用 `+chart-create` / `+chart-update`，且只提交必要的局部 properties。按需求选择图表类型、横轴字段、分组字段和目标张数，标题提及的指标均绑定为实际系列，补齐图例与轴标题，不以 PNG 截图替代原生图表；图片迁移成真图表后删除原浮动图片 | 读 `references/lark-sheets-chart.md`；含透视 / 分组汇总再读 `references/lark-sheets-pivot-table.md` |
| 分组汇总 / 透视 | `+pivot-create`（要求透视表时建真实透视表对象，本地导入后用 CLI 补建，不以静态汇总表冒充） | 读 `references/lark-sheets-pivot-table.md` |
| 筛选 / 只看符合条件的行 | `+filter-create` | 读 `references/lark-sheets-filter.md` |
| 查找 / 替换文本 | `+cells-search`、`+cells-replace` | 读 `references/lark-sheets-search-replace.md` |
| 条件格式 / 条件高亮 / 数据条 / 色阶 | 随数据变化的标色用 `+cond-format-create`；成功回执后继续任务或交付，不默认查询计算样式；固定刷色只用于用户点名要静态着色 | 读 `references/lark-sheets-conditional-format.md` |
| 下拉列表 / 数据验证 | `+dropdown-get` / `+dropdown-set` / `+dropdown-update` / `+dropdown-delete` | 读 `references/lark-sheets-dropdown.md` |
| 插图：自由摆放的装饰 | `+float-image-create` | 读 `references/lark-sheets-float-image.md` |
| 迷你图 / 单元格内趋势线 | `+sparkline-create` | 读 `references/lark-sheets-sparkline.md` |
| 批量清除多区域 | `+cells-batch-clear` | 读 `references/lark-sheets-batch-update.md`（high-risk） |
| 用户要求复核编辑变更 / 取版本间差异 | `+changeset-get` | 读 `references/lark-sheets-changeset.md` |
| 保存多份筛选状态 / 命名筛选视图 | `+filter-view-create`；视图与 `+filter-create` 相互独立、可在同一子表共存 | 读 `references/lark-sheets-filter-view.md` |
| 查编辑历史 / 回滚到历史版本 | `+history-list` 取版本，`+history-revert`（high-risk，异步）回滚后用 `+history-revert-status` 轮询 | 读 `references/lark-sheets-history.md` |

> ⚠️ 金额 / 百分比 / 比率 / 计数及参与运算的真日期写数字（百分比传 `0.4` + `number_format`）；日期标签、编号、前导零、身份证 / 单据号写文本。`--range` 只写 `A1:B2`，子表另传 `--sheet-id` / `--sheet-name`。

### 飞书表格编辑准则

1. **最小改动**：按坐标和属性界定授权；补值不重刷原格式，美化不清理原文本或改写公式；恢复公式使用改前表达式，不以 CSV 显示值回填公式区。用户没点名要删 / 改名 / 隐藏时，已有 Sheet（含隐藏页）一张不动；补齐只写空格，已有空格的底色 / 边框 / 验证也保留，不因填完内容清除原提示色。填写模板按目标字段绑定列位，保留行标签与原备注，不为说明来源擅自扩列、改用备注列或合并待填区，也不在未授权空白列遗留试探性公式或临时辅助列；未要求调整原表版式时，不对已有列调用 `+cols-resize` / `+styles-put` 改写原列宽、字体、对齐与边框；明细汇入不顺带添加合计行。
2. **目标子表**：先确认真实末行与目标区域——公式、条件格式与写入范围的末行号直接取完整读数末条有效记录的 `row_indices[-1]`，不按行数估算或凭截断预览截短末行；多级表头结合上层标题、子标题与合并范围定位字段，不只按底层同名标题匹配。未点名子表时只从 `resource_type=sheet && is_hidden=false` 的可见网格候选里选，唯一才自动使用，多张不得按 index 猜。涉及“所有 / 每个 sheet”时先 `+workbook-info` 列全再逐个处理；读取其他子表不扩大修改范围。回写要按行号定位时取 `row_indices`（或加 `--include-row-prefix` 读 `[row=N]`），`cells-get` 的样式字段与值分开处理。
3. **公式计算**：可推导值默认写落格公式，用户明确要求固定结果时写值；其余数值计算（含新建汇总页的各分组行与逐行派生列）引用源格，不将 Python 计算值硬编码回填，不能只在最底合计行写 `SUM`。按字段、阈值边界（以上/至少=`>=`，超过/大于=`>`）、单位/时区与完整源范围编写公式；修复错误处理或跨日计算时保留业务方向、阈值与各输出的依赖，不为缩小结果改正负号或增加无关输入门槛；不因异步待算状态将公式静态回退为硬编码。AI 公式按 `references/lark-sheets-write-cells.md` 的「依赖 AI 公式结果时取值与回写」执行：无需 AI 真值时写入成功即可交付；需 AI 真值时等待计算完成再读取结果，原位编辑按映射回写 AI 值。
4. **完整继承样式**：新增行列时禁止只读值只写值——延续原表字体、对齐、底色（含奇偶行交替）和四边框。**物理插入行 / 列**用 `+dim-insert --inherit-style before|after`；**同工作簿复制单元格格式**（新区域或复制格式）用 `+range-copy --paste-type formats`，可保留超出 1..409 pt 或不符合 0.5 pt 步长的历史 `cell_styles.font_size`；已有格仅补内容时保留原样式。逐格控制时用 `+cells-get --include style` 读取样式，随值写回所需且可主动设置的属性；只改其他单元格样式时省略 `cell_styles.font_size`；同格编辑 `rich_text` 时回传编辑后的完整段列表，保留需沿用的 `style.font_size`。无论走哪条路径，新增区域优先沿用源区行高列宽，已适配的不重设；拆列或新增宽内容列按表头与内容设足列宽，不留默认窄列导致截断；行高不随样式继承，长文本开启换行并按折行数用 `+rows-resize` 一次设足行高，合并与跨列标题按原布局延续。详见 `references/lark-sheets-write-cells.md`。
5. **原子操作**：排序用 `+range-sort`，`--range` 覆盖完整记录宽度，先按表头确定业务主键及优先级，再写入 `--sort-keys`；自定义等级用辅助键，不改原标签；删除记录用 `+dim-delete`，清空内容 / 格式才用 `+cells-clear`；禁止读值后用 `+csv-put` 覆盖来模拟排序 / 删除。仅跨类型且有顺序依赖时才用 high-risk `+batch-update`。
6. **标色分流**：数据变化后应自动重算的高亮 / 标红用条件格式——凡按值 / 规则决定哪些格上色的都算，哪怕只标一次；静态样式只用于用户逐个点名的单元格或人工判断的结果，装饰性美化按视觉规范。两条路径取色字段用同一判据：用户中文语境下的"标红 / 染色 / 标记"指**单元格背景色**，"文字红 / 字体红 / 把字变红"才用字体色，默认无说明时选背景色。
7. **按用户约定组织产物**：用户点名的 sheet 名与数量、表头、标题、图例、文件名、口径逐字保留；匹配先明确相等 / 包含及允许的归一化，比较键另存并保留原文，身份字段冲突不归并。一对多且无唯一依据时保留冲突：文本目标允许列候选时列全，金额 / 日期等单值目标不取首条或就近值，按约定保留原格或留空说明；不用相似项补缺，不用明细行数代替唯一对象数；按约定的业务粒度和键集合聚合。依据执行回执说明已完成的操作、产物位置及未完成项。
8. **替换与新增**：新增列要有表头，单位 / 口径另置，不占原表头或数据格。
9. **不编造**：表外数据须有可核验来源，不用常识或名称推断伪造公司、标准值、行情或法规参数；**没有来源就留空**——凭记忆填的数值大概率与真实值对不上，比留空更糟。非数值评价可据给定事实概括，不得扩写成未经提供的职责、经历或成果。确需推断的描述须标明是推断及依据，不把推断写成既有事实。

> 流程：了解结构 →（未点名时先按 visible_grid selection 定位）→ 读数据 → 原生工具写入 → 在线交付。新建表可按布局冻结表头；已有表仅整理数据或加汇总行时保留冻结设置，用户要求美化或调整冻结时再按其范围处理。

> 写前读取用于目标定位与业务计算，已有信息足够时直接复用。写入后处理回执中的错误和异步状态，再继续后续操作或交付；写后内容比对用于用户明确要求的核验；已有信息显示具体异常时，仅按受影响范围定位和修复，不能据此扩展为全表复验。不因“保持原样”或“已完成”表述另起一轮回读、抽样重算或逐行比对。

### 公共 flag 速查

各 reference 的 shortcut 标题下用一行徽章列出公共 / 系统 flag（如 `_公共四件套 · 系统：--dry-run_`）。徽章不声明必填性；各命令的必填、可选及互斥关系以对应 reference 入参说明为准。

#### 公共 flag（定位资源）

**公共四件套** = `--url` / `--spreadsheet-token` / `--sheet-id` / `--sheet-name`：`spreadsheet` 指工作簿、`sheet` 指子表。默认按两组 XOR 定位，每组二选一必填；命令明确标注子表定位可选时允许省略，省略后的范围按该命令说明执行。条件格式 / 图表 / 筛选视图 / 透视表 / 迷你图 / 浮动图片等对象另用各自的 `--*-id` 定位：

1. **spreadsheet 定位（必填）**：`--url`（解析 `/sheets/`、`/spreadsheets/`、`/wiki/` 三种链接；wiki 链接自动定位背后的电子表格）与 `--spreadsheet-token`（裸 token）二选一。**例外**：`+workbook-create` / `+workbook-import` 产出**还不存在**的表，不接受任何定位 flag。
2. **sheet 定位**：支持 `--sheet-id` / `--sheet-name` 的命令按入参说明选一种；是否必填由该命令规定。徽章 `公共：URL/token（无 sheet 定位）` 指 URL/token 这一组只定位工作簿、不定位子表；命令仍可另有 `--sheet-id` / `--sheet-name` 参数，按该命令说明使用。
   - ⚠️ **不确定 sheet 名时禁止猜 `Sheet1`**：仅当目标子表和读取范围已明确、只需显示值时，才可跳过结构查询直接 `+csv-get`；原始值用 `+cells-get --value-render-option raw_value`（需配套新版 CLI，默认仍是显示值，不能恢复源数据已丢失的精度），公式表达式用 `+cells-get --include formula`，单元格样式用 `+cells-get --include style`，合并信息用 `+sheet-info --include merges`。尚需了解结构才能确定目标、范围或后续处理方式时，先 `+workbook-info`；URL 带子表 ID 不代表这些信息已齐备。
   - **已知目标始终显式选表**：用户点名或已确认的目标优先；仅当链接所指子表就是本次目标时，才复用 URL 的 `?sheet=<id>` 填 `--sheet-id`，兼容 Skill 与 CLI 独立升级。不能把当前打开的标签当作用户指定的修改或删除对象。仅在命令明确支持 URL 选表时（如配套新版 CLI 的 `+csv-get` / `+cells-get`），显式 `--sheet-id` / `--sheet-name` 优先于 URL，均未提供才自动选择唯一可见网格子表；不能套用到所有命令。`+sheet-delete` 必须显式选择；`+table-get` 省略子表参数会读取所有子表，不按 URL 的 `?sheet=` 限定。`--dry-run` 不联网选表，跨版本调用显式传入目标。
   - ⚠️ **要求 sheet 定位的命令，`--range` 里的 `Sheet1!` 前缀不能替代它**：仍须传 `--sheet-id` / `--sheet-name`。
   - ⚠️ **A1 引用含 `!` 时整段用单引号包裹**（`--range 'Sheet1!A1:B2'`，挡 bash history expansion；别用 `set +H`，sh/dash 下非法）。sheet 名要在 A1 里内层再包单引号时用 `'\''` 转义。
   - **不接受 sheet 定位的命令**：工作簿级（`+workbook-info` / `+sheet-list` / `+font-list` / `+sheet-create` / `+revision-get` / `+changeset-get` / `+history-list|revert|revert-status`）、批量与整表级（`+batch-update` / `+batch-chart-create|update` / `+cells-batch-clear` / `+styles-put` / `+dropdown-update|delete`），以及子表名写在 payload 里的 `+table-put`。`+workbook-export` 只接 `--sheet-id`（无 `--sheet-name`），`+pivot-create` 用 `--target-sheet-id/name`（XOR，可都不传）。本行是速记，完整定位约束见对应 reference。

> ⏬ 未完——继续调整 offset 续读，直到末行「全文完」标记。

```bash
# 目标子表和读取范围已明确，仅取显示值
lark-cli sheets +csv-get --url "https://.../sheets/shtXXX?sheet=<子表ID>" --sheet-id "<子表ID>" --range "A1:F30"
```

#### 系统 flag

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--dry-run` | bool | 否 | 零副作用：仅打印请求路径与参数模板，不发起调用 |
| `--yes` | bool | 是（仅 `high-risk-write`） | 二次确认；不带时退出码 10。 |
| `--print-schema` | bool | 否 | 写复合 JSON flag 前结构不确定就先跑它：本地打印 Schema 并退出（不发起调用、不需要其它 required flag），搭配 `--flag-name` 指定查哪个 flag，省略时列出该 shortcut 可查的 flag。只有含复合 JSON flag 的 shortcut 支持。 |
| `--flag-name` | string | 否 | 配合 `--print-schema`：flag 名不带 `--` 前缀（`cells` / `properties`）。**支持点分路径切片**：`--flag-name properties.snapshot.plotArea.axes` 只打印该子树，大 schema（chart 的 properties 约 1700 行）按需取，别整篇翻页。 |

> **bool flag 语法**：开启可用裸 `--flag`；显式值只用 `--flag=true` 或 `--flag=false`，不得用空格分隔。

> ⚠️ **high-risk-write 命令清单（exit 10 授权确认）**：`+batch-update`、`+cells-clear`、`+cells-batch-clear`、`+sheet-delete`、`+dim-delete`、`+dropdown-delete`、`+history-revert`（整表回滚到历史版本），以及各对象删除 `+chart-delete` / `+pivot-delete` / `+cond-format-delete` / `+filter-delete` / `+filter-view-delete` / `+sparkline-delete` / `+float-image-delete`。
>
> **审批协议**：先 `--dry-run` 预览、向用户展示将执行的操作与影响范围，**获得用户明确同意后**再在原命令追加 `--yes` 执行。未经用户同意不得带 `--yes`，也不得在 exit 10 后静默补 `--yes` 重试——那等于绕过授权确认。

**Schema 的边界**：`--print-schema` 打印的是 flag 值的内部结构，flag 描述要求外层信封时（如 `--sheets` 的 `{"sheets":[…]}`）schema 里看不到那层，按描述补上；reference 的 `## Schemas` 段也只给一层。图表直接 `+chart-create --print-example <type>` 拿最小可用模板改参。

#### flag 内容类型与输出约定（术语速记）

- JSON 类入参分三类：**复合 JSON** = 深层嵌套对象（`--print-schema` 可查）；**简单 JSON** = 一二维标量数组；**非 JSON 文本** = 原样文本（如 CSV）。
- **envelope 与落盘**：内联 stdout 为 `{ok, identity, data, ...}`（先判 `ok` 再取 `data`）；`--output-path` 或自动落盘文件**直接存数据载荷、不含外层 `data` 键**。重定向读数据 stdout 若超阈值会落回执 `{"output_path":...}`，需二级解包：`d = raw.get("data", raw); d = json.load(open(d["output_path"], encoding="utf-8")) if "output_path" in d else d`。`--output-path` 仅用于读数据/字体/导出命令，`+sheet-info` / `+chart-list` / `+cond-format-result-get` 不支持该 flag（存盘用 `> file.json`）。异步操作按对应 reference 等待完成，失败时按错误定位恢复。
- **大 payload 走文件 / stdin，不在命令行内联**：Type 标 `File + Stdin` 的 flag 支持 `--flag "@./x.json"`（`@file` 只接受 cwd 下相对路径，绝对路径被拒）与 `--flag -`（stdin）；payload 含换行 / 引号或体量大时一律落文件。**stdin 每次调用只能给一个 flag**——`+table-put` 的 `--sheets` 与 `--styles` 都是大 JSON 时，一个走 `-`、另一个走 `@./x.json`。临时文件不要落进用户项目目录。

===== 全文完（共 228 行）=====
