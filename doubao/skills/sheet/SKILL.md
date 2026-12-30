---
name: sheet
version: 4.5.1
description: "表格全场景（本地Excel/CSV与飞书/doubao在线表格）：创建、读写、分析、计算、财务建模、语义处理、可视化与美化。若用户上传附件、提供表格链接/token，或要求任何表格操作，必须加载。"
metadata:
  requires:
    bins: ["lark-cli", "python3"]
  cliHelp: "lark-cli sheets --help"
---
# 表格全场景处理技能（sheet）

覆盖本地 Excel 与飞书在线表格。**本技能不获取外部信息**（标准值、行情、法规参数），外部字段先由已授权来源取得，保留口径、单位与缺失原因，不补 0；来源受阻说明限制。

## 0. 先确定模式，再读业务参考文档

按本轮需求分流；续轮及 compact 后复用已加载规则与检查点，仅针对未完成动作补读，不重读已完成阶段 ref；用户要求的核验始终执行。

1. **确认入口**：`<current-state>` 直接指定 `references/mode-speed-first.md` 时按“直接指定”执行（**无需再读 `mode-speed-first.md`**，按下方 4 条执行，错修 1 次仍败直接说明）；下两条用于自动分流。
2. **自动分流走标准模式（严禁降级速度优先）**：**编辑/补填/新增列页于已有工作簿、模板或前轮产物**（仅参考原表作独立新作品除外）；**多文件/多源异构合并、跨表匹配清洗或非结构化文本提取**；**财务/税务/建模分析**；**需自建图表或打印排版**；复核/审计/统计推断/回测/时序风险；外部事实核查、开放语义、异常溯源或影响不明删改（规则明确、改动少也不降级）。
3. **排除第 2 条后满足三项自动选速度优先**：口径明确 + 计算直接（独立新产物逐行公式/串联或简单分组清单）+ 覆盖直观。

**命中速度优先 → 不再读取 `mode-speed-first.md`，直接按以下 4 条执行**（环境/引擎/交付沿用一节，续轮重判）：
- **禁计划工具**：**严禁调用** `TaskCreate` / `TaskUpdate` / `TaskList` / `TaskGet` / `submit_plan`（及小写变体），合并读写直出结果。
- **跳过二节预读**：飞书仅查命令表，已知参数直调，未知局部查 `--help`/`--print-schema`；报错或处置 `data.extra` 再读对应 ref。
- **基础样式**：仅新建或要求美化的区域，标题、表头加粗，正文 `#191B1D`、数据格白底；数值右对齐带千分位，按字段一次设行高列宽，已有适配尺寸沿用。用户指定配色/版式优先；否则 openpyxl 与 `+styles-put` 共用下表，不逐格精算，也不主动转 PDF / PNG 预览或做视觉校验。

| 主题（适用场景） | 表头底 | 表头字 | 汇总底 | 细边框 |
| --- | --- | --- | --- | --- |
| 晴空明蓝（默认） | `#D7E9F8` | `#245076` | `#F2F5F7` | `#DFE4E8` |
| 深海藏青（商务/财务） | `#D6E8FF` | `#294C83` | `#F3F5F7` | `#E0E4E9` |
| 青松柠绿（生活/清单/教育） | `#CAEFE9` | `#2E5551` | `#F3F5F4` | `#E0E4E3` |
| 简约暖橙（运营/排班/计划） | `#FBF1E0` | `#6F3E2C` | `#F5F3EF` | `#E4E0DA` |
| 石墨灰（极简/研发/台账） | `#E6E6E6` | `#4D4D4D` | `#F4F4F4` | `#E3E3E3` |

- **失败处置**：自动分流错修 1 次仍败、缺数据或超条件转标准模式补读所需 ref（本轮不切回）；直接指定错修 1 次仍败直接说明未完成。

## 一、通用流程（两套引擎都适用）

**判断环境 → 选引擎 → 定交付**。不用用户禁用的语言/工具。

**按当前模式读完必读文档后，已知入口直接执行，未知参数局部查询**：`<skill_root>` 取已读 `SKILL.md` 所在目录或 `references/` 父目录；可用随包脚本均已列明，在业务目录直用 `<skill_root>/scripts/*.py` 绝对路径调用，**禁 `ls`/`find` 枚举 `.skills/`/`scripts/`/`references/`，禁预跑 `which lark-cli` 或 Python/openpyxl/LibreOffice 版本依赖探测**。已有完整命令且参数已知时直接执行，不先跑 `--help`/`--print-schema`；仅未知 flag 查对应 `--help`，未知复合字段查 `--print-schema --flag-name <字段或路径>`；同一未变化参数不重复查询，不扫描 `lark-cli sheets --help` 全目录。实际失败后才按原错误定位缺失路径、依赖或参数；复用成功回执，不重建或重复导入。

**最小处理**：
- **最小触碰**：复用已有数据；未点名子表仅遍历 `sheet_state == 'visible'`，隐藏表与非目标页不动；逐字保留题面点名的中英文子表名与列名；合并仅限明确指定的分组/标识列（不得顺带合并数值/明细列），单元格只写纯值或公式、不混入 HTML/Markdown 标记；局部回填只改授权格，不刷非目标样式、不覆写原值/文本类型与公式列（不擅包 `IFERROR`），不加未授权辅助列，新增关联列紧邻基准列，不删空行致备注上移、不覆盖分页占位行。
- **保真合并与匹配**：多表合并取字段并集；汇总排除 `SUM/SUBTOTAL` 及表尾汇总行；表头/附注/批注例外条款编入计算；精确同名命中优先于近似变体，无命中留空；默认清洗仅用于比对（保留源串前导符与空格），用户明确要求清洗或提取子串时按用户规则处理。
- **公式与数字格式**：派生值与分组汇总默认写公式（无命中返空或 0；明示物理空白则留空，不硬编码 Python 算值）；部分分项求和用 `=SUM(B2:E2)`（全空返空用 `COUNT(...)>0`，禁止写 `COUNT(...)=N`）；说明列禁裸 `=`；数值列缺失留空（不改写为 `0`），真实零写 `0`（格式显 `-`），禁写 `—`/`N/A` 文本；日期/百分比/小数显式设 `number_format`，长编号（≥15 位）文本态设 `@`。不额外自检；纯文件操作不重存。

### 1. 运行环境

取末个含 `Main project directory` 的 `<system-reminder>`（SR）：有 `Computer OS` 时 Windows/Mac 为本地，其余云电脑；无 OS 时 `/home/user/Doubao/…` 为云电脑，其余本地；仍不明按本地兼容、云电脑交付。

- **本地电脑与 Canvas**（云电脑免）：打开本地文件或在线表时 SR 注入 `path`/`type=sheet`/`token`（底层产物标识，传 `--spreadsheet-token` 非 `--url`，多文件异 `token`）/`file_status`（`"open"`/`"close"`，仅变更传递，以末次为准）/`selection`/`url`。
  - 末次 `file_status="open"`：用 `--spreadsheet-token <token>` 走飞书引擎改底层产物，不写真实文件、不上传、禁 `lark-cli` 导出，交原路径并提醒保存；**超时或 CLI 错误不代表已关闭**，按错恢复 CLI，仍败说明未完成，不切 Python 改真实文件或底层产物。
  - 末次 `file_status="close"`（CLI 必败）或未注入：先备份（仅快照，不交付）再用 Python 改真实文件；已落盘不提醒保存。复制/移动/改名用 shell 改真实文件；禁向用户提“工作目录/底层产物”；交本地不把 `token` 拼链接；缺 LibreOffice 不上传、不把未重算缓存当新结果、不反复重跑、不用 HTML/图片替代表格。
- **终端选择**：优先 `Bash`（含 Windows Git Bash）；无 `Bash` 但有 `PowerShell` 时按下述写法。
- **Windows 共用**：入工作目录，`lark-cli` `--file/--output-path/--image/@file` 只传 CWD 相对路径；`python3` 不可用改 `python`/`py -3`（脚本报错不换），同解释器 `-m pip` 装包。Python 读写/管道显式 UTF-8 无 BOM（`encoding="utf-8"`/`PYTHONIOENCODING=utf-8`），大 JSON 优先写文件；Git Bash 传 `/` 开头文本给原生 CLI 用单次前缀 `MSYS_NO_PATHCONV=1` 或 Python `subprocess.run` 列表。缺 Unix 工具用 Python（下载 `urllib.request`、不用 `curl/curl.exe`，PDF `pypdf/pdfplumber`，缩略图 `scripts/lark_chart_thumbnail_decode.py`）。
- **仅 PowerShell**：
  - 去掉 Bash 行尾 `\` 续行符，将同一条命令合成一行；不用 `&&`/`||`/heredoc/`<<<`/命令替换；多步或复杂 `python -c` 写 `.py` 用 `subprocess.run([...], check=True)`。
  - 不内联 JSON，写 UTF-8 无 BOM 文件（`lark-cli` `(@/-)` 传 `"@./x.json"`，Python 传 `./x.json`）；读写走 `--output-path/--file` 或 Python，免 `>`/`Out-File`/`Get-Content ... | cli --flag -` 重编码。
  - 勿赋值 `$PID/$HOME/$PWD/$args/$input/$error/$host/$true/$false/$null`；分离 stdout/stderr 与退出码，不用 `2>&1 | Select-Object`；退出 0 缺 stdout/URL 读原输出或按 `references/lark-sheets-workbook.md` 恢复。

### 2. 选引擎（按数据位置，不按交付载体）

- **Excel 引擎**：从零新建在本地一次建完整，图表用 `openpyxl.chart`、动态标色用条件格式；需在线且允许上传时单次导入。仅在线补建用户要求但本地未建、或回执提示缺失/失效的对象（如透视表），已有对象复用，不以公式表或静图替代。本地 xlsx/xls/csv 按下方入口处理。
- **飞书引擎**：按 `/sheets/`、`/spreadsheets/`、电子表格 `/wiki/` 或 token，不按域名；本地编辑按 Canvas 三态。

在线导入用下表 `excel_publish.py`；仅无脚本才在文件目录跑 `lark-cli sheets +workbook-import --file ./output.xlsx`。复用回执，不重导。

### 3. 交付契约

**产物载体**：需要交付表格时，按以下规则选择飞书表格或本地文件。

- **默认交在线表格**：云电脑新建/编辑、本地电脑新建，无论用户称为“Excel”、“.xls/.xlsx/.csv”还是“表格”，都交付飞书表格，不因猜测不兼容跳过导入。已有在线表沿原URL继续；本地产物按「保存本轮文件 → 导入 → 经 `present_files` 交付在线表格」完成，不把导入留作收尾时再决定的可选步骤。本地保存与改名副本只是加工/导入中间文件，导入成功后只经 `present_files` 交付在线表格，不附带本地文件。用户或宿主明确限制上传时不导入；可重试的导入错误重试一次，仍败交本地并说明；缺URL按 `references/lark-sheets-workbook.md` 恢复，不重导。
- **本地电脑上的编辑任务**：改在线表经 `present_files` 交付在线表格，改本地文件交原路径，无需导入；不把 token 拼成在线链接。
- **用户选择优先**：拒在线交本地；改本地但要在线按授权导入；只要在线不附本地。Canvas打开时先由用户保存再导真实文件。

**默认仅交在线表格，非必要不双交**：只经 `present_files` 交付在线表格（URL只填参数，回复正文只用产物名、不输出URL），不附带导入源Excel。口语称“生成/输出/构建 Excel”不等于要求本地文件。仅两种情况可双交：① 用户明确要求下载、离线/打印文件或本地原件；② 存在飞书无法在线替代的实质性原生能力/保真损失。用户明确只要一种载体时按要求；双交说明差异，在线修改后的旧本地快照不能当最新成果，不为双交额外导出或校验。

**兼容性**：`status=imported`、`compatibility.local_scan.status=complete`、`reports`/`local_risks` 均空且要求的对象已建，直接交付不回查；明确要求核验或已知异常按范围处理。扫描未完成、裸导入或回执提示不兼容时按影响补齐；原生敏感性Data Table 等无法替代时保留完整 Excel，不在已退化副本上加工后导出冒充完整模型，不删必需内容消警告。

**按需求交付**：用户要求表格、明细清单、榜单文件、计算过程或可联动模型，或在对话中贴入多行明细表要求批量补列、分类或整理（即使未上传附件），或基于上传表格做多表比对、跨表交集/差异名单、多维汇总/分组极值统计、全表概率/排名对比、相关性/趋势或归因分析、或需附图表的分析报告（且未明确只要文字或指定其他非表格文档）时，复用已有取数与计算结果生成所需产物并将汇总数据表与所需原生图表落入表格产物，结论写入对应结果区，按约定载体交付；正文摘要、Markdown 或静态截图不能代替产物，不为制表重复计算或增加未要求的字段。正文关键数值直接复用表内最终结果；明确仅由文件承载时不额外输出文字表。仅当用户只做简短事实查询、口径解释或文字建议（无需汇总表、计算过程或图表），或明确只要文字时不额外制表（基于上传表格的系统性分析与统计汇总不属简短查询，不得仅用 Markdown 代替表格产物）。仅请求分析不等于授权修改原表，摘要不省略要求的内容、范围或精度。

**文件名**：沿用用户指定的名称。工作簿标题去掉扩展名，附件保留全名，`/` 换成 `-`；已有表不因此改名。

**交付范围**：只交所需最终产物；脚本和临时预览仅按明确要求提供。

**每轮必交**：操作后经宿主 `present_files` 交成果，传非空 `artifacts`（含 `name` 与真实 `source`，复用 `host_delivery.artifacts`，仅双交时追加Excel、不替在线条目）；`performed=false` 表示未交付，后台取回执后继续交付，前轮已交或URL未变也不省略。失败按回执重发一次，这次调用真的发生并成功、回执列出条目后再说明完成；正文只用产物名、不输出URL，仅宿主未提供交付工具时在正文给真实URL/路径，不拼造链接。

### 4. 开工纪律（执行期）

**只恢复失败与防上下文膨胀**：同输出单写入者；同源取数与连续加工沿用同一处理链，不因子表或阶段不同重复委派。后台沿原任务ID取结果，终态失败只恢复当前阶段。**禁整文件 `Read` 大快照/落盘 JSON/校验数据，也禁经 shell `cat`/Python `print` 整份倾倒大文件到 stdout**（单次 Python 读并只打紧凑摘要；超限文件禁再整读，查脚本/日志用 `Grep` + `offset/limit`）。普通短任务免建状态文件；多阶段长任务或 compact 恢复用 `<2 KB` 的 `./sheet-session-state.json` 记阶段/`loaded_refs`/`large_files`/产物/待校验，压缩后先读它续接，不重扫快照或重读已完成 ref。

工具以宿主清单为准。宿主提示“飞书连接器未启用”时，不据此跳过已获上传授权的 CLI 路径；CLI 是否可用按实际调用结果处理。工具不存在、鉴权失败、能力不支持或同类网络错误后，停止受阻路径，保留成果并说明未完成项；不绕过授权或轮换接口盲目尝试，仅在输入、授权或能力有效变化后恢复。
**模板与语义**：集中设可编辑输入参数（未指定固定期间时提供可编辑起始期并公式联动）。保留原文、身份键、单位及来源；**未在来源列出的项保持留空或标“未提供”，严禁将缺失/未查到推断为肯或否定的业务状态**。提取回填原串，用原始偏移连续切片，不删字拼接；翻译/改写保留原意，匹配冲突不取首条，真实0与缺失分开。

**附件读取**：陌生 `.xlsx/.xls` 探查首选 `python3 <skill_root>/scripts/excel_inspect.py ./source.xlsx`（`.xls`走`xlrd`，>4表出目录，支持`--sheet/--range/--search/--dir`，禁自写`inspect.py`）。`.xlsx`直接用openpyxl，`.xls`直接用`xlrd`或`pandas.read_excel(engine='xlrd')`，不预读文件头；仅当库按扩展名拒绝时看前4字节：`PK\x03\x04`复制为`.xlsx`后用openpyxl读取，`\xd0\xcf\x11\xe0`用xlrd。只读用 `openpyxl.load_workbook(path, read_only=True, data_only=False)`（尺寸不明先 `ws.reset_dimensions()`，`close()`）；超大表用 `excel_read_rows.py`，离散格用 `excel_preview_rows.py`。

**Excel 主题与视觉组件（标准模式按需启用）**：默认不调用 `Book` 视觉组件，按 `references/ref-excel-visual-standards.md` 简洁建表。**仅当用户明确要求美观 / 美化 / 看板 / 仪表盘 / 可视化展示 / 汇报级模板或 KPI/月历/甘特图组件时**，才读 `references/ref-excel-components.md` 用 `Book`（既有 `.xlsx` 用 `Book.open(path)`；财务用 `financial`）。已有结构内仅改值、改公式、清洗或追加记录时免读组件。

**按修改类型选入口**（沿用原簿不重建；自写脚本把技能根目录加入 `sys.path` 后导入 `scripts.*`；业务文件用 CWD 相对路径）：

| 当前操作与适用范围 | 可直接调用的入口 | 动手前读 |
| --- | --- | --- |
| 原簿新增结果页或改结构/样式 | `from scripts.excel_load_workbook import load_workbook; wb = load_workbook('./source.xlsx')`，`wb.create_sheet(...)` 增页，原页及全部记录保留；不从空簿重建；扩行列同步扩 `ws.auto_filter.ref` | 复杂多表/整簿改写读 `references/guide-execution-flow.md`（单表分析/增单页免读）；改样式读视觉规范 |
| [低频可选] 原xlsx仅补少量格值/公式 | 在线交付且本地加工完成：`python3 <skill_root>/scripts/excel_apply_edits.py --source ./before.xlsx --output ./output.xlsx --changes ./changes.json --scope '明细!D2:D20' --publish-state ./publish.json --name "交付标题"`；仅本地、禁止上传或未完工时省略发布参数（关联用 `--lookup`） | 仅确定调用时读 `references/guide-excel-content-edit.md`（勿为判断而预读） |
| [低频可选] 异构字段/匹配候选 | `from scripts.sheet_data import MappedTable, UniqueLookup`；`table.write_rows(worksheet, start_row=start_row, column_map=target_columns)` | 仅确定调用 `scripts.sheet_data` 时读 `references/guide-data-processing.md` |
| 固定利率等间隔期末还款 | `from scripts.loan_schedule import write_schedule`；`write_schedule(calc_ws, principal="'输入'!$B$2", rate="'输入'!$B$3", periods="'输入'!$B$4", method="annuity", capacity=60, start_row=2, digits=None)` | `references/ref-financial-modeling-standards.md` |
| 确需计算值/核验/定位异常 | `python3 <skill_root>/scripts/excel_recalculate.py ./output.xlsx [--read-range '汇总!B2:D6']`（附 `workbook_errors`；≤16区/1000格；exit 0 读 `receipt['ranges']`/`['output']`） | 常规调用免预读；非0/缓存恢复读 `references/guide-excel-calculation.md` |
| 本地完工，允许上传且在线交付 | `python3 <skill_root>/scripts/excel_publish.py ./output.xlsx --state ./publish.json [--name "标题"] [--read-range '汇总!B2:D6']`（不先查脚本/版本/`--help`；取值合此步不单重算；`exit 0` 取 `host_delivery.artifacts` 调 `present_files`，未命中双交条件勿追加本地文件） | 常规调用（含 `--read-range`）可直接执行免预读；非0/`skipped_no_libreoffice`/缓存恢复读 `references/guide-excel-calculation.md` |
| 转换/预览（要求/依赖/版式异常） | `python3 <skill_root>/scripts/excel_lo_convert.py ./output.xlsx pdf --outdir ./preview`（禁 `import fitz`，PDF 读文用 `pdfplumber`/`pypdf`、转图用 `pdftoppm`/`png`） | `references/ref-excel-visual-standards.md`；重复转CSV/XLSX读 `references/guide-excel-calculation.md` |
| [低频可选] 仅从零新建 >200 行分块 JSONL | 在线交付且本地加工完成：`python3 <skill_root>/scripts/excel_build_workbook.py --spec ./book.json --output ./report.xlsx --publish-state ./publish.json --name "交付标题"`；仅本地、禁止上传或未完工时省略发布参数 | 仅确定调用时读 `references/guide-excel-build.md`（勿为判断而预读） |

发布参数仅用于在线分支，禁止上传时省略；`values_only` 不用于编辑/导入；openpyxl 边框用 `Side`（无 `BorderSide`）。

**LibreOffice 仅走随包脚本且尽量少调**：禁直跑 `soffice`/`libreoffice`/`unoconv`；仅在用户要求格式转换 / 预览、后续依赖或已知版式异常时转换，未触发上述条件时不主动渲染 PNG / PDF 预览。按需单次重算（在线取值用 `excel_publish.py --read-range` 合一），不删 `.sheet-calculated`、纯版式不重算、不循环逐表调 `excel_lo_convert.py png`。可选预览超时停该分支；缺 LibreOffice 不装，**严禁改用其他引擎（Excel App、Excel COM / `win32com` / `xlwings` / `New-Object -ComObject Excel.Application`、WPS、Numbers / AppleScript、Python 公式库 `formulas`/`xlcalculator`/`pycel`、HTML/浏览器截图）**，说明未完成项继续交付。另附 `excel_chart_layout_info.py` 与 `excel_chart_export_pdf.py`，见 `references/ref-excel-components.md`。

## 二、标准模式动手前必读的 References（仅速度优先跳过）

**标准模式首轮并行 Read 命中规范**（仅读命中的行，不顺带预读未触发文档；飞书在位编辑只读第三章对应 `lark-sheets-*.md`，不叠加 `references/guide-execution-flow.md`）；**仅第 0 节判定为速度优先时跳过本章并禁调 `TaskCreate`/`TaskUpdate`/`submit_plan`（标准模式不受限）**。

| 引擎 | 动作触发条件 | 动手前读 |
| --- | --- | --- |
| Excel | 已有 Excel 工作簿复杂结构改写、多表异构合并或全表核验（飞书在位编辑、普通单表读取分析不触发） | `references/guide-execution-flow.md`（留原表，未指定写新页） |
| 通用 | 财务/金融数据整理、税务、建模或分析（三表/预算/薪酬/借贷/估值/DCF/LBO/IRR/NPV 等） | `references/ref-financial-modeling-standards.md`；公式生成先按生效时点、资格/豁免分支，再应用费率与滚动余额；历史期派生指标不留空 |
| Excel | 新建/改样式/尺寸/合并或报表/打印预览（仅补内容留原格式不触发） | `references/ref-excel-visual-standards.md` |
| Excel | 明确要求美观/看板/仪表盘/展示组件（KPI/月历/甘特图）；多表进销存/出入库联动台账；排行/统计/回归/聚类/时序建模 | 分别按需读 `references/ref-excel-components.md` / `references/ref-scene-ledger-inventory.md` / `references/ref-data-analysis.md` |
| 通用 | 日历/预约/学习计划；生产进度/工程报价/人员机械计划 | 分别按需读 `references/ref-scene-calendar-plan.md` / `references/ref-scene-project-resources.md` |
| 通用 | 需处理语义/来源歧义、匹配冲突、异构字段映射或模型分块写入；常规单表清洗/统计及规则与实现已明确时不触发 | 仅确需 `scripts.sheet_data` 或复杂冲突消歧时读 `references/guide-data-processing.md`；规则明确直接复用现有链路，不追加阅读或取数 |
| 飞书 | 写公式 / 诊断公式 | `references/lark-sheets-formula-translation.md`（飞书与 Excel 有差异）/ `references/lark-sheets-formula-verify.md` |
| 飞书 | 读取当前单元格评论线程（不是批注备注） | `references/lark-sheets-comments.md`——按子表或单格读取，默认只返回未解决评论 |
| 飞书 | 样式/尺寸/数字格式或美化 | `references/lark-sheets-visual-standards.md`（只改新建区或授权范围；除非用户明确要求调整已有表样式/版式，否则**禁止**调用 `scripts/lark_theme_styles.py` 或套用 A 列留白、页头合并与 `+sheet-hide-gridline`） |
| 通用 | 导入告警/缺 URL，或建表/导出/改 Sheet 结构（纯 `+workbook-import` 无异常不触发） | `references/lark-sheets-workbook.md` |

## 三、飞书表格引擎（`lark-cli sheets`）——Excel 引擎任务无需读取本章

### 场景 → 命令速查

> 按当前动作选行；免预读路径直调，其余先 Read 命中的 reference（含公式 / 样式时并读对应规范），不枚举目录。已读且仍可用的文档直接复用。
> **速度优先模式**（自动分流排除已有在线表编辑，直接指定时沿用速度优先）：跳过预读且不调 `TaskCreate`/`submit_plan`；已知参数直接执行，未知 flag 查对应命令 `--help`，未知复合字段用 `--print-schema --flag-name` 局部查询，不扫描全部命令；引用来源或报错、帮助仍不明时按需读对应 reference。
> **并行与直调**：已确定的必读 reference 同一轮并行 Read，不等无关结构探查。写/改（含合并/调列宽/复制格式/排序）仍先读对应参考。

| 你要做的事 | ✅ 正确写法 | 操作参考（标准模式动手前读） |
| --- | --- | --- |
| 探查结构 / 字体 / 版本（只读）与纯导入 | `+workbook-info`（失效 `sheet_id` 去 `--sheet-ids` 重查）、`+sheet-list`、`+sheet-info`、`+font-list --output-path ./fonts.json`（按名/别名匹配后取 `styles[].write_value` 写入，原名一致保留中文）、`+revision-get`、纯 `+workbook-import --file ./xxx.xlsx [--name "标题"]`（免 `--help`/`which`/`ls` 直调；本地完工优先走 `excel_publish.py`，仅无脚本或直导原附件时裸调；`ready=true` 且 `job_status=0` 无表内操作直交；遇 `multiple hard links` 复制再导） | 可直接调用，免预读；异常走工作簿行 |
| 读数据 | 目标子表及范围已明确且只需显示值：直接 `+csv-get --range A1:B2`（示例范围）；先看 `warning_message`，用 `complete` 判断读全；坐标取 `row_indices` / `col_indices`，大结果按 `output_path` 本地处理，不传 `--jq`。回执含 `citations` 且需引用来源表数据时，再读 `references/lark-sheets-read-data.md` 的「使用场景」标注来源。公式/样式/批注用 `+cells-get`（`--range` 必填） | 上述显示值路径免预读；范围不明、需原值/其他属性或回执读不全时读 `references/lark-sheets-read-data.md` |
| 读单元格评论线程（不是批注备注） | `+comments-list`：按子表、行、列排序，支持子表筛选及可选 `--cell A2`，排除已删除位置 | 读 `references/lark-sheets-comments.md` |
| 写入数据 | `+csv-put`（纯文本）、`+table-put`（typed；量值/真日期；标签/编号/前导零/文本数字用 object，禁裸 csv-put；无公式，局部保样改 `+cells-set`）、`+cells-set`（公式/富写入/保样补值，已确定且无依赖的多区合一次 `--writes`；内容样式均覆盖才用 `--copy-to-range`）、`+cells-set-style`（样式）、`+cells-set-image`（单元格图片） | 读 `references/lark-sheets-write-cells.md`；子表、坐标和写入内容已明确且写入不依赖原值或样式时，不预读读取参考或查询原表 |
| 格式继承（新列/新行） | 物理插行列用 `+dim-insert --inherit-style before\|after`；新区域用 `+range-copy --paste-type formats` 先铺样式再写值；已有格仅补内容保原样式 | 必读 `references/lark-sheets-range-operations.md`；插行列并读 `references/lark-sheets-sheet-structure.md` |
| 工作簿建表 / 导出 / 改 Sheet 结构 / 处置导入 `data.extra` | `+workbook-create`、`+workbook-export`、`+sheet-create\|delete\|rename\|move\|copy\|hide\|unhide`；读导入 `data.extra`，有替代不强制，确有无法替代的实质损失才附 Excel 双交或仅交 Excel 并说明差异 | 读 `references/lark-sheets-workbook.md` |
| 行列操作 | 排序 `+range-sort` 移整行；改布局才 `+cells-merge`/`+cells-unmerge`，补内容写合并左上角，新增列不合并原区（跨表标题/表尾合并同步扩宽）；清空 `+cells-clear`；尺寸 `+cols-resize`/`+rows-resize` | 必读 `references/lark-sheets-range-operations.md`（合并/尺寸/排序勿跳过）；涉布局并读 `references/lark-sheets-sheet-structure.md` |
| 美化收尾 | `+styles-put`：样式/合并/行高列宽/冻结**一次交付**，不拆多次调；只冻表头用 `+dim-freeze --rows 1`（无 `+sheet-freeze`） | 必读 `references/lark-sheets-styles-put.md` |
| 子表结构变更 | `+dim-insert`（插行列+填值合 `+batch-update --operations @ops.json --yes`，坐标按前序变更算）、`+dim-delete`（删整行列，不用 clear）、`+dim-hide\|unhide\|move\|group\|freeze` | 读 `references/lark-sheets-sheet-structure.md`；成套改再读 `references/lark-sheets-batch-update.md` |
| 画图表 / 可视化 / 柱状图 / 折线图 / 饼图 / 趋势 / 占比 | 单图 `+chart-create-basic`，多图 `+batch-chart-create`；改源 `+chart-data-update`、改配 `+chart-config-update`，多图独立更新 `+batch-chart-update`；高级字段用 `+chart-create`/`+chart-update`（局部 properties）。设类型/轴/分组/图例/轴标题，不以 PNG 替原生图；迁移后删原浮图 | 读 `references/lark-sheets-chart.md`；含透视并读 `references/lark-sheets-pivot-table.md` |
| 分组汇总 / 透视 | `+pivot-create`（建真实透视表，本地导入后 CLI 补建，不以静态汇总冒充） | 读 `references/lark-sheets-pivot-table.md` |
| 筛选 / 只看符合条件的行 | `+filter-create` | 读 `references/lark-sheets-filter.md` |
| 查找 / 替换文本 | `+cells-search`、`+cells-replace` | 读 `references/lark-sheets-search-replace.md` |
| 条件格式 / 条件高亮 / 数据条 / 色阶 | 动态标色用 `+cond-format-create`；回执成功即继续，不默认查计算样式；静态刷色仅用于点名静态着色 | 读 `references/lark-sheets-conditional-format.md` |
| 下拉列表 / 数据验证 | `+dropdown-get` / `+dropdown-set` / `+dropdown-update` / `+dropdown-delete` | 读 `references/lark-sheets-dropdown.md` |
| 插图：自由摆放的装饰 | `+float-image-create` | 读 `references/lark-sheets-float-image.md` |
| 迷你图 / 单元格内趋势线 | `+sparkline-create` | 读 `references/lark-sheets-sparkline.md` |
| 批量清除多区域 | `+cells-batch-clear` | 读 `references/lark-sheets-batch-update.md`（high-risk） |
| 复核变更 / 差异 | `+changeset-get` | 读 `references/lark-sheets-changeset.md` |
| 命名筛选视图 | `+filter-view-create`（与 `+filter-create` 独立共存） | 读 `references/lark-sheets-filter-view.md` |
| 编辑历史 / 回滚 | `+history-list`、`+history-revert`（high-risk，异步）后 `+history-revert-status` 轮询 | 读 `references/lark-sheets-history.md` |

> ⚠️ 金额 / 百分比 / 比率 / 计数及参与运算的真日期写数字（百分比传 `0.4` + `number_format`）；日期标签、编号、前导零、身份证 / 单据号写文本。`--range` 只写 `A1:B2`，子表另传 `--sheet-id` / `--sheet-name`。

### 飞书表格编辑准则

1. **最小改动**：按坐标和属性界定授权；补值不刷原格式，美化不清原文或改公式；恢复公式用原表达式，不用 CSV 显示值回填。未点名删/改名/隐藏时，已有 Sheet（含隐藏页）不动；补齐只写空格，保留原底色/边框/验证/提示色。填模板按目标字段绑定列位，保行标签与原备注，不为说明来源擅自扩列、改用备注列或合并待填区，不留未授权试探公式或辅助列；未要求调版式时不对已有列用 `+cols-resize`/`+styles-put`；明细汇入不顺带添加合计行。
2. **目标子表**：公式、条件格式与写入末行号直取完整读数末条有效记录的 `row_indices[-1]`（不估算/截短）；多级表头结合上层标题、子标题与合并区定位字段。未点名子表仅从 `resource_type=sheet && is_hidden=false` 可见网格候选选，唯一才自动使用，多张不得按 index 猜；涉“所有/每个 sheet”先 `+workbook-info` 逐个处理，读他表不扩改范围。回写要按行号定位时取 `row_indices`（或 `--include-row-prefix` 读 `[row=N]`），`cells-get` 样式与值分开处理。
3. **公式计算**：可推导值默认写落格公式，用户明确要求固定结果时写值；数值计算（含汇总页分组行与派生列）引用源格，不把 Python 算值硬编码，不只在合计行写 `SUM`；飞书公式不 spill，整列计算用 `ARRAYFORMULA` 包住表达式，或（内容与样式均可覆盖时）首行公式 + `--copy-to-range`。按字段、阈值边界（以上/至少=`>=`，超过/大于=`>`）、单位/时区与完整源范围写公式；修错或跨日计算保留业务方向、阈值与各输出的依赖，不为缩小结果改正负号或加无关门槛；不因异步待算退回硬编码；AI 公式按 `references/lark-sheets-write-cells.md` 的「依赖 AI 公式结果时取值与回写」执行。
4. **完整继承样式**：新增行列时禁止只读写值——延续原表字体、对齐、底色（含奇偶行）与四边框。物理插行列用 `+dim-insert --inherit-style before|after`；**同工作簿复制单元格格式**（新区域或复制格式）用 `+range-copy --paste-type formats`，可保留超出 1..409 pt 或不符合 0.5 pt 步长的历史 `cell_styles.font_size`；已有格仅补内容保原样式；逐格控制用 `+cells-get --include style` 随值写回所需且可主动设置的属性；只改其他单元格样式时省略 `cell_styles.font_size`；同格编辑 `rich_text` 时回传编辑后的完整段列表，保留需沿用的 `style.font_size`。无论走哪条路径，新增区沿用原行高列宽（已适配不重设），宽列设足列宽防截断；行高不随样式继承，长文本换行并用 `+rows-resize` 一次设足，合并与跨列标题按原布局延续。见 `references/lark-sheets-write-cells.md`。
5. **原子操作**：排序用 `+range-sort`，`--range` 覆盖完整记录宽度，按业务主键及优先级填 `--sort-keys`（自定义等级用辅助键不改原标签）；删除记录用 `+dim-delete`，清空才用 `+cells-clear`；禁止读值后用 `+csv-put` 覆盖模拟排序/删除。仅跨类型且有顺序依赖时用 `+batch-update`。
6. **标色分流**：数据变化后应自动重算的高亮/标红用条件格式——凡按值 / 规则决定哪些格上色的都算，哪怕只标一次；静态样式只用于用户逐个点名的单元格或人工判断结果，装饰美化按视觉规范。中文“标红/染色/标记”默认指**单元格背景色**，“文字红/字体红”才用字体色。
7. **按用户约定组织产物**：逐字保留点名的中英文 sheet 名/数、表头、标题、图例、文件名与口径（不擅自翻译或加编号前缀）；合并仅限明确指定的分组/标识列（不得顺带合并数值/明细列），单元格只写纯值或公式、不混入 HTML/Markdown 标记；匹配先定相等/包含及归一化，比较键另存、原文不变，身份冲突不归并。一对多无唯一依据时保留冲突（文本列可列全，金额/日期单值不取首条或就近值，保留原格或留空说明）；不用相似项补缺、不用明细行数代唯一对象数，按约定粒度聚合。依据执行回执说明已完成的操作、产物位置及未完成项。
8. **替换与新增**：新增列须有表头，单位/口径另置，不占原表头或数据格。
9. **不编造**：表外数据须有可核验来源，不用常识或名称推断伪造公司、标准值、行情或法规参数，**无来源就留空**并在交付说明逐项列格址与缺口。非数值评价据事实概括，不扩写未提供经历/成果；推断须标明是推断及依据。

> 结构未知才探查（未点名按 visible_grid 选）；读取仅补齐定位、计算或判断可写范围所需的信息，已有且仍有效则复用。新表可冻表头；已有表整理保留冻结。写后处理回执错误与异步状态，**每轮均须调 `present_files` 交付在线表格（前轮已交或 URL 未变也不省略）**；比对仅用于核验或定位异常（不全表复验），不为“保持原样”另起回读或抽样重算。

### 公共 flag 速查

默认支持**公共四件套**与 `--dry-run`（标 `high-risk` 另须 `--yes`）；例外以各 reference 为准。

#### 公共与系统 flag

- **公共四件套**：`--url`（`/sheets/`、`/spreadsheets/`、`/wiki/`）/ `--spreadsheet-token`（XOR 必填，`+workbook-create`/`+workbook-import` 除外）+ `--sheet-id`/`--sheet-name`（标 `无 sheet 定位` 仅指公共组不定位子表）；对象另传 `--*-id`。仅当目标子表和读取范围已明确、只需显示值时，才可跳过结构查询直接 `+csv-get`；尚需了解结构才能确定目标、范围或后续处理方式时，先 `+workbook-info`（禁猜 `Sheet1`）。原始值用 `+cells-get --value-render-option raw_value`，公式用 `+cells-get --include formula`，样式用 `+cells-get --include style`，合并用 `+sheet-info --include merges`。用户点名或已确认的目标优先，仅当链接所指子表就是本次目标时才复用 `?sheet=<id>` 并显式传入以兼容 Skill 与 CLI 独立升级；不能把当前打开的标签当作用户指定的修改或删除对象。支持 URL 选表时显式 `--sheet-id` / `--sheet-name` 优先于 URL，`+sheet-delete` 必须显式选择，`+table-get` 省略子表参数会读取所有子表，不按 URL 的 `?sheet=` 限定。`--range` 的 `Sheet1!` 前缀不替代 `--sheet-id`/`--sheet-name`；含 `!` 整段单引号（`--range 'Sheet1!A1:B2'`，禁 `set +H`）。
```bash
lark-cli sheets +csv-get --url "https://.../sheets/shtXXX?sheet=<子表ID>" --sheet-id "<子表ID>" --range "A1:F30"
```
- **不接受 sheet 定位的命令**：工作簿级（`+workbook-info` / `+sheet-list` / `+font-list` / `+sheet-create` / `+revision-get` / `+changeset-get` / `+history-list|revert|revert-status`）、批量/整表级（`+batch-update` / `+batch-chart-create|update` / `+cells-batch-clear` / `+styles-put` / `+dropdown-update|delete`）及子表名写在 payload 里的 `+table-put`。`+workbook-export` 仅接 `--sheet-id`，`+pivot-create` 用 `--target-sheet-id/name`（XOR，可省略）。
- **系统 flag**（bool 用裸 `--flag` 或 `--flag=true|false`，禁空格分隔）：`--dry-run`（零副作用打请求模板）；`--yes`（仅 `high-risk-write`，缺省 exit 10）；`--print-schema`（本地打 JSON Schema，免必填 flag，不含外层信封如 `{"sheets":[…]}`，图表用 `+chart-create --print-example <type>`）配 `--flag-name <无-->` 支持点分路径切片。
- ⚠️ **high-risk-write 命令清单（exit 10 授权确认）**：`+batch-update`、`+cells-clear`、`+cells-batch-clear`、`+sheet-delete`、`+dim-delete`、`+dropdown-delete`、`+history-revert`，及对象删除 `+chart-delete` / `+pivot-delete` / `+cond-format-delete` / `+filter-delete` / `+filter-view-delete` / `+sparkline-delete` / `+float-image-delete`。**审批协议**：先 `--dry-run` 展示影响，获用户同意后加 `--yes`；禁未经同意带 `--yes` 或 exit 10 静默重试。
- **Type 与落盘解包**：`json(@/-)` = 复合 JSON、`json-arr(@/-)` = 一二维标量数组、`text(@/-)` = 原样文本；`(@/-)` 支持 `--flag "@./x.json"`（仅 CWD 相对路径），Bash / zsh 也支持 `--flag -`（单次仅一 flag）；多行/大体积落文件。内联 stdout 为 `{ok, data}`（先判 `ok`），`--output-path` 或自动落盘直存载荷；读数据超阈值二级解包：`d = raw.get("data", raw); d = json.load(open(d["output_path"], encoding="utf-8")) if "output_path" in d else d`（顶层键：`+csv-get`→`csv`/`row_indices`，`+cells-get`→`ranges`，`+sheet-info`→`sheet_id`/`sheet_name`/`merged_cells`，`+chart-list`→`sheets[].charts[]` 及 `details.position`/`offset`/`size`）。`--output-path` 仅用于读数据/字体/导出，`+sheet-info` / `+chart-list` / `+cond-format-result-get` 不支持该 flag（存盘：Bash（含 Git Bash）/ zsh 用 `> file.json`；PowerShell 用 Python `subprocess.run(..., capture_output=True)` 将 `stdout` 原始字节写入二进制文件并分查 `stderr` 与退出码）。

===== 全文完（共 197 行）=====
