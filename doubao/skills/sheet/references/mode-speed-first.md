# 速度优先模式：独立自包含执行手册

**本文已自包含环境、执行、交付与飞书常用命令规则：由 `<current-state>` 直接指定进入本文时，严禁回头再读 `SKILL.md`，也尽量不再读其他 reference**（已知命令直接执行，仅未知参数局部查 `--help`/`--print-schema`；引用来源、报错、处置导入 `data.extra` 或帮助仍不明时按需读单个对应 reference）。**无论从哪个入口进入，用户明确要求的复核、校验、审计或验收都必须执行。**

**入口以本轮 `<system-reminder>` 的 `<current-state>` 为准**：
- **直接指定**：入口指向 `references/mode-speed-first.md`。直接按本文执行，不判难度，不读 `SKILL.md`；执行错误修复 1 次仍败时直接说明未完成部分。
- **SKILL 自动分流**：仅在本轮满足速度条件且未命中标准任务时适用（已有工作簿/模板/前轮产物编辑、多源异构合并/非结构化提取、财务/税务/建模、自建图表/打印排版、复核/校验/统计推断等均属标准模式，不降级；仅参考原表作独立新作品不算编辑原表）。误入或执行错修复 1 次仍败时转标准模式并补读所需 reference。本轮沿用已定入口，续轮重判；读过的文档不重读。

**计算结果与任务产出**：需要交付表格时，可推导结果（含关联汇总）默认写引用源数据的公式；用户明确要求固定结果时写值。题面点名的中间结果也要落进产物。

**尽量合并工具调用**：复用数据、单进程/批量读写直接出结果。**本模式严禁调用任务清单与计划类工具**（`TaskCreate` / `TaskUpdate` / `TaskList` / `TaskGet` / `submit_plan` 及同名小写工具），转入标准模式后不受此限。

**按当前模式读完必读文档后，已知入口直接执行，未知参数局部查询**：`<skill_root>` 取已读 `SKILL.md` 所在目录或 `references/` 父目录；可用随包脚本均已列明，在业务目录直用 `<skill_root>/scripts/*.py` 绝对路径调用，**禁 `ls`/`find` 枚举 `.skills/`/`scripts/`/`references/`，禁预跑 `which lark-cli` 或 Python/openpyxl/LibreOffice 版本依赖探测**。已有完整命令且参数已知时直接执行，不先跑 `--help`/`--print-schema`；仅未知 flag 查对应 `--help`，未知复合字段查 `--print-schema --flag-name <字段或路径>`；同一未变化参数不重复查询，不扫描 `lark-cli sheets --help` 全目录。实际失败后才按原错误定位缺失路径、依赖或参数；复用成功回执，不重建或重复导入。

## 一、按运行环境和数据位置选择引擎

**按最后一次 `<system-reminder>` 确定运行环境并遵守对应兼容规则**：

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
环境不明时不因此切换到标准模式。

- **选择引擎**：从零新建不分大小，使用 Python + openpyxl 在本地一次建完整；允许上传且在线交付时单次导入。本地 `.xlsx` / `.csv` 用 Python；只读 `.xls` 用 `xlrd` 或 `pandas.read_excel(engine='xlrd')`，仅当库按扩展名拒绝时看前 4 字节：`PK\x03\x04` 复制为 `.xlsx` 用 openpyxl，`\xd0\xcf\x11\xe0` 用 xlrd。已有在线表用 `lark-cli sheets` 原位编辑；本地文件按上方 Canvas 三态处理。
- **按操作控制内存与只读尺寸核验**：`.xlsx` 探查及普通值/公式文本读取用 `openpyxl.load_workbook(path, read_only=True, data_only=False)`（需公式缓存才设 `data_only=True`，无缓存不等于源格为空），同表一次 `iter_rows(...)` 传所需范围分批消费，用完在 `finally` 中 `close()`。完整取数末行/列未独立确认或尺寸声明缺失/可疑时，先 `ws.reset_dimensions()` 再流式读取（自行统计行列，不把旧 `max_row`/`max_column` 当上限）。需合并区/批注/超链接/富文本/特殊公式或字面 `x005F_` 时走下方保真编辑加载器（须留内存余量，已确定编辑路径直接加载不另做只读预检）。超大 `.xlsx` 列已知时可用 `python3 <skill_root>/scripts/excel_read_rows.py ./source.xlsx --sheet '明细' --columns A:F --output-path ./rows.ndjson` 单次流式落盘（常规表直接 `iter_rows` 不转 NDJSON）；陌生 `.xlsx/.xls` 探查首选 `python3 <skill_root>/scripts/excel_inspect.py ./source.xlsx`（支持 `--sheet`/`--range`/`--search`/`--dir`，禁自写 `inspect.py`；离散格可用 `excel_preview_rows.py`）。
- **Excel 编辑沿用源工作簿**：编辑用户提供的工作簿（含整理、筛选、翻译、重排、另存或打印版）须用随包加载器 `from scripts.excel_load_workbook import load_workbook; wb = load_workbook('./source.xlsx')` 加载原簿或其完整副本并原地修改保存（保留公式、富文本与字面 `x005F_`；不支持的 OOXML 特殊转义拒加载时说明未完成，不以 `rich_text=False` 或裸加载降级；不以 `Workbook()` / `DataFrame.to_excel()` 新建空簿抄值替代）。明细区已有筛选且扩行/扩列时同步扩 `ws.auto_filter.ref`（不含表外备注/合计）。编辑 `.xls` 先用 `python3 <skill_root>/scripts/excel_lo_convert.py ./source.xls xlsx --outdir ./converted` 整簿转换再加载 stdout JSON 的 `output`。仅参考原表作独立新作品时可另建工作簿。
- **本地脚本入口与复用**：大批模型生成记录先分批落盘再由构建代码读取，截断只缩小恢复未完成块。常规新建、小表、已有 CSV/DataFrame 链或流式大表直用 openpyxl/pandas 单进程一步完成，不转 JSONL、不读 `references/guide-excel-build.md`（仅从零新建 >200 行分块 JSONL 字段表确定调用 `excel_build_workbook.py` 时读）；原 xlsx 仅补少量格值/普通公式且布局样式完全不变并确定调用 `excel_apply_edits.py` 时读 `references/guide-excel-content-edit.md`（涉新增列/页/改样式/合并直用 `load_workbook`，不读该文档）。常规 `excel_publish.py`（含 `--name`/`--read-range`）与 `excel_recalculate.py` 直调免预读，仅非 0 退出码/`skipped_no_libreoffice`/缓存恢复时读 `references/guide-excel-calculation.md`；仅本地/禁上传/未完工时不加 `--publish-state`；`excel_publish.py` `exit 0` 仅表示导入完成，须取回执 `host_delivery.artifacts` 调 `present_files` 交付（未命中双交条件勿追加本地文件）。openpyxl 边框用 `Side`（无 `BorderSide`），图表 `add_data` 当 `data_ref` 从首条数据行起必传 `titles_from_data=False`。
- **在线批量写入与原生对象**：复用已确认子表，未知查 `+workbook-info`。结构化数值用 `+table-put`；公式或保样补值，将已确定、无依赖的多区合为一次不带样式字段的 `+cells-set --writes`，按依赖和载荷限额拆批。样式/合并/尺寸/冻结用一次 `+styles-put`（指定字体用 `+font-list --output-path ./fonts.json` 匹配名称/别名，取 `styles[].write_value` 写 `font_family`）。图表用原生对象（本地 `openpyxl.chart`），不以静图代替。仅补建用户点名但未在本地构建、或回执提示缺失/失效的对象：`+chart-create-basic`（多图 `+batch-chart-create`）/`+pivot-create`/`+filter-create`/`+cond-format-create`/`+sparkline-create`/`+float-image-create`；已有对象复用，更新用更新命令。创建成功（批量逐项成功）不默认回查。
- **LibreOffice 只走随包脚本且尽量少调**：不直跑 `soffice`/`libreoffice`/`unoconv`。转 PDF/PNG/CSV/xlsx 用 `python3 <skill_root>/scripts/excel_lo_convert.py <文件> <格式> --outdir <目录>`（禁 `import fitz`，PDF 读文用 `pdfplumber`/`pypdf`、转图用 `pdftoppm` 或 `png`；同 xlsx 重复转 CSV/XLSX 可加 `--reuse`，不覆盖旧目录）；仅用户要求转换/预览、编辑 `.xls` 或定位已知版式异常时调用，不循环逐表调 `png` 串行启多次进程；全部改完再按需单次重算（在线取值用 `excel_publish.py --read-range` 合一），纯版式微调不重算。缺 LibreOffice 退出 4 不安装，**明文禁止改用任何其他引擎（Excel App、Excel COM / `win32com` / `xlwings`、WPS、Numbers / AppleScript、Python 公式库 `formulas`/`xlcalculator`/`pycel`、HTML/浏览器截图等）**，说明未完成项继续原交付。

纯复制、改名、导入或导出直接使用文件命令与回执，不打开重存；表内读取用于后续处理、用户核验或已知异常，不因“保持原样”追加全表回读或比对脚本。

## 二、按运行环境和编辑对象交付

**按需求交付**：用户要求表格、明细清单、榜单文件、计算过程或可联动模型，或在对话中贴入多行明细表要求批量补列、分类或整理（即使未上传附件），或基于上传表格做多表比对、跨表交集/差异名单、多维汇总/分组极值统计、全表概率/排名对比、相关性/趋势或归因分析、或需附图表的分析报告（且未明确只要文字或指定其他非表格文档）时，复用已有取数与计算结果生成所需产物并将汇总数据表与所需原生图表落入表格产物，结论写入对应结果区，按约定载体交付；正文摘要、Markdown 或静态截图不能代替产物，不为制表重复计算或增加未要求的字段。正文关键数值直接复用表内最终结果；明确仅由文件承载时不额外输出文字表。仅当用户只做简短事实查询、口径解释或文字建议（无需汇总表、计算过程或图表），或明确只要文字时不额外制表（基于上传表格的系统性分析与统计汇总不属简短查询，不得仅用 Markdown 代替表格产物）。仅请求分析不等于授权修改原表，摘要不省略要求的内容、范围或精度。

需要交付表格时，按以下规则选择载体：

- **云电脑任务，以及本地电脑上的新建任务**：无论用户称为“Excel”、“.xls/.xlsx/.csv”还是“表格”，都交付飞书表格（要求可下载/原文件、引用附件或未提链接不等于只要本地，未拒绝在线时仍先按默认路径导入，不因预先猜测不兼容跳过导入）；已有在线表沿原URL继续，本地产物按「保存本轮文件 → 导入 → 经 `present_files` 交付在线表格」完成，不把导入留作收尾时再决定的可选步骤。本地保存与改名副本只是加工/导入中间文件，导入成功后只经 `present_files` 交付在线表格，不附带本地文件；用户明确要求可下载/原文件且未拒绝在线时，才按下方规则双交。用户或宿主明确限制上传时不导入。最后一次保存后优先执行 `python3 <skill_root>/scripts/excel_publish.py ./output.xlsx --state ./publish.json [--name "标题"] [--read-range '汇总!B2:D6']`（自动执行导入前兼容归一化与风险检测，脚本可用时不绕开它裸调 `+workbook-import`），不默认重算；仅无脚本时才在文件目录执行 `lark-cli sheets +workbook-import --file ./output.xlsx [--name "标题"]`。已有回执沿原在线对象继续；可重试的导入错误重试一次，仍失败交本地并说明；stdout/URL 缺失恢复原回执，不重导。
- **本地电脑上的编辑任务**：改在线表经 `present_files` 交付在线表格，改本地文件交原路径，无需导入；不把 Canvas 的 `token` 拼成链接。Canvas 打开时不写回真实文件、不导出，交付提醒用户保存；Python 就地编辑已落盘，不提醒保存。

**用户选择优先**：用户要求仅本地、不得上传或拒绝在线时不转在线（失败兜底同）；“不要飞书/不要在线链接/给我.csv就行”交本地；改本地但要在线按授权导入；只要在线不附本地。Canvas 打开时先由用户保存再导真实文件。

**默认仅交在线表格，非必要不双交**：只经 `present_files` 交付在线表格（URL只填参数，回复正文只用产物名、不输出URL），不附带导入源Excel，也不因猜测用户需下载或离线编辑而双交。口语称“生成/输出/构建 Excel”不等于要求本地文件；导入成功且 `compatibility.reports` 与 `compatibility.local_risks` 均为空时，不得以“含飞书支持的常规图表/活公式/方便离线查看”为由自行附带本地文件。仅两类情形且用户未限制单载体时才双交：① 用户明确要求下载、离线/打印文件或本地原件；② 存在飞书无法在线替代的实质性原生能力/保真损失。用户明确只要一种载体时按要求；双交标明差异，在线修改后的旧本地快照不能当最新成果，不为双交额外导出或校验。

**按导入回执处理兼容性**：`status=imported`、`compatibility.local_scan.status=complete`、`reports`/`local_risks` 均空且要求的对象已建，直接交付，不额外回查；用户明确要求核验或已有具体异常时按涉及范围处理。扫描未完成、未走脚本或 `data.extra`/本地风险提示异常时按影响处理；能在线补齐则补齐，无法替代按双交规则说明。不删必需内容消警告、不从有损在线版导出冒充完整 Excel。

**每轮修改后都要交付**：操作后经 `present_files` 交成果，常规在线交付只传 `host_delivery.artifacts` 在线条目（仅双交时追加完整 Excel，不以本地替在线）；`performed=false` 表示尚未交付，后台取回执后继续交付，前轮已交或 URL 未变也不省略。以本轮调用成功、回执列出条目为准，失败重发一次；URL 只填 `present_files` 参数，回复正文只用产物名、不输出 URL（仅宿主无交付工具时正文给真实 URL/路径）。

**文件名**：沿用用户指定的名称。工作簿标题去掉扩展名，附件保留全名，`/` 换成 `-`；已有表不因此改名。

## 三、执行错误与数据处理

工具名取宿主实际清单。宿主提示“飞书连接器未启用”时，不据此跳过已获上传授权的 CLI 路径；CLI 是否可用按实际调用结果处理。工具不存在、鉴权失败或能力不支持时，停止受阻路径，保留成果并说明未完成项；不绕过授权或轮换接口盲目尝试，仅在输入、授权或能力有效变化后恢复。必要的数据读取、子表定位、回执确认及 high-risk 命令 `--dry-run` 确认后 `--yes` 照常执行；文件缺失先核对真实路径，只恢复缺失部分。

**防大文件灌上下文与长任务检查点**：**禁整文件 `Read` 大快照/落盘 JSON/校验数据，也禁经 shell `cat`/Python `print` 整份倾倒大文件到 stdout**（一律用单次 Python 统计并只打紧凑摘要；已超 token 限制的文件严禁再次整读，查脚本/日志用 `Grep` + `offset/limit` 片段读）。普通短任务免建状态文件；多阶段长任务或发生 compact 恢复时，用单个 `<2 KB` 的 `./sheet-session-state.json` 记录当前阶段、`loaded_refs`、`large_files`、已产出/待交付与未过校验项，压缩后先读它续接，不重扫快照或重读已完成阶段文档。核验脚本只打差异摘要，数值比对用容差（如 `math.isclose`），修复后复验 `failed=0`。

**以下正确性要求始终有效**：

- **保留原表与逐字守约**：未要求删改时不动原子表（含隐藏页）与原始行列，逐字保留题面点名的中英文子表名、列名、标题与口径（不擅自翻译或加编号前缀）；合并仅限明确指定的分组/标识列（不得顺带合并数值/明细列），单元格只写纯值或公式、不混入 HTML/Markdown 标记；非目标已有公式列原样保留（不擅包 `IFERROR`），不覆盖模板分页占位行，不留未授权试探公式或辅助列；补值不刷原格式，未要求调版式不改原列宽，美化不清原文或改公式。非连续目标按坐标提交，新区域或要求复制格式时才继承模板。
- **结构、匹配与来源保真**：排序用原子操作移完整记录，删除用行列操作，禁读值后覆盖模拟；结构调整同步维护公式/合并/图表引用。取数编入表头/附注/批注例外条款；跨表匹配区分版本/型号尾缀，精确同名命中优先于近似/带修饰变体及历史参考列，比较键另存、原文不变，一对多无唯一依据时保留冲突（文本可列全，金额/日期单值不取首条或就近值）；合并按指定 schema 或字段并集，完成全部来源列映射后再裁列（需模块可直接用 `scripts.sheet_data.MappedTable`/`UniqueLookup`，用法不明再读 `references/guide-data-processing.md`）。**未在来源列出的项保持留空或标“未提供”，严禁将缺失/未查到推断为肯或否定的业务状态**，不编造外部事实。多文件翻译按文件/子表/语言处理全部指定正文：已是目标语言且未要求改写的正文保留原文，新译文列按原文填入；其余正文完整翻译，保留含义及数字符号，不以局部词典替代。
- **公式优先与数字口径**：可推导值（含分组汇总与派生列）默认写引用源格的公式，覆盖完整目标区与模板公式列，不只在合计行写 `SUM`；无命中/空输入由公式返空或 `0`，明确要求物理空白时留空。说明列的公式示意不以裸 `=` 开头。公式/条件格式/写入末行取末条有效记录行号（`row_indices[-1]`）；动态标色在本地用 openpyxl 条件格式，在线原位编辑用 `+cond-format-create`。先固定条件日与完整日历后继再关联筛选。部分分项用 `=SUM(B2:E2)`（全空返空用 `COUNT(...)>0`，禁止写 `COUNT(...)=N`）；源空格不补 0。中间保完整精度，显示用 `number_format`，仅明示逐期舍入才用 `ROUND`。飞书整列公式用 `ARRAYFORMULA` 包住整个表达式，或（内容与样式均可覆盖时）首行公式 + `--copy-to-range`；保原样式用不带样式字段的 `+cells-set --writes`。
- **数据类型与缺值分离**：金额/百分比/计数/真日期写数值并显式设 `number_format`（不留 `General`）；数值/金额/比率列缺失留空（不把缺失占位改写为 `0`），真实零值写数值 `0`（可用格式显 `-`），禁写 `—`/`无记录`/`N/A` 文本破坏数值列；长编号/前导零/证件号/单据号读写均用文本并设 `@`（pandas 注意 `NA`/`NULL` 被默认读成 `NaN`，`keep_default_na=False` 会将空格变 `''`）。

## 四、飞书常用命令速查与按需查文档

本模式无需回读 `SKILL.md`；环境已内置在第一节，其余 reference 不强制预读：

- **飞书公共约定与解包**：默认接**公共四件套**（`--url`/`--spreadsheet-token` XOR + `--sheet-id`/`--sheet-name` XOR；`--range` 只写 `A1:B2` 不带 sheet 前缀；未知表名先 `+workbook-info` 查可见网格 `resource_type=sheet && is_hidden=false`，禁猜 `Sheet1`）与 `--dry-run`（删/清/`+batch-update` 等 high-risk 须先 `--dry-run` 获用户同意再 `--yes`）。大 JSON 用 `--flag "@./x.json"`（仅 CWD 相对路径），Bash / zsh 也可用 `--flag -`（单次仅一 flag）。内联 stdout 为 `{ok, data}`，读数据落盘不传 CLI `--jq`，本地筛选载荷；`--output-path` 或自动落盘的二级解包：`d = raw.get("data", raw); d = json.load(open(d["output_path"], encoding="utf-8")) if "output_path" in d else d`（顶层键：`+csv-get`→`csv`/`row_indices`，`+cells-get`→`ranges`，`+sheet-info`→`sheet_id`/`sheet_name`/`merged_cells`，`+chart-list`→`sheets[].charts[]` 及 `details.position`/`offset`/`size`；后两者与 `+cond-format-result-get` 不支持 `--output-path`，存盘：Bash（含 Git Bash）/ zsh 用 `> file.json`；PowerShell 用 Python `subprocess.run(..., capture_output=True)` 将 `stdout` 原始字节写入二进制文件并分查 `stderr` 与退出码）。
- **高频命令**：探查 `+workbook-info` / `+sheet-info` / `+font-list`；读 `+csv-get`（纯值）/ `+cells-get`（公式/样式，`--range` 必填）；写 `+table-put`（typed）/ `+cells-set`（公式/保样补值，支持 `--writes`）；样式合并尺寸冻结 `+styles-put`；行列/排序/复制 `+dim-insert|delete|freeze` / `+range-sort` / `+range-copy --paste-type formats` / `+rows-resize` / `+cols-resize`；对象 `+chart-create-basic` / `+pivot-create` / `+filter-create` / `+cond-format-create`。已知参数直接执行，未知项按文首规则局部查询。
- **基础样式**：仅新建或要求美化的区域，标题、表头加粗，正文 `#191B1D`、数据格白底；数值右对齐带千分位，按字段一次设行高列宽，已有适配尺寸沿用。用户指定配色/版式优先；否则 openpyxl 与 `+styles-put` 共用下表，不逐格精算，也不主动转 PDF / PNG 预览或做视觉校验。

| 主题（适用场景） | 表头底 | 表头字 | 汇总底 | 细边框 |
| --- | --- | --- | --- | --- |
| 晴空明蓝（默认） | `#D7E9F8` | `#245076` | `#F2F5F7` | `#DFE4E8` |
| 深海藏青（商务/财务） | `#D6E8FF` | `#294C83` | `#F3F5F7` | `#E0E4E9` |
| 青松柠绿（生活/清单/教育） | `#CAEFE9` | `#2E5551` | `#F3F5F4` | `#E0E4E3` |
| 简约暖橙（运营/排班/计划） | `#FBF1E0` | `#6F3E2C` | `#F5F3EF` | `#E4E0DA` |
| 石墨灰（极简/研发/台账） | `#E6E6E6` | `#4D4D4D` | `#F4F4F4` | `#E3E3E3` |
- **按需兜底**：回执含 `citations` 且需引用来源表数据时，再读 `references/lark-sheets-read-data.md` 的「使用场景」标注来源；遇导入 `data.extra` 告警查替代方案（`references/lark-sheets-workbook.md`）；`--help`/`--print-schema` 仍无法解决参数/报错时，按需读单个对应 reference，不整套预读。文档仍须读到末行“全文完”标记。
- **断点复用**：新建常规表默认走 `openpyxl` → `excel_publish.py`；复用原导入回执，不重建。命令行打印 URL 不等于交付完成，仍须调 `present_files`。

===== 全文完（共 91 行）=====
