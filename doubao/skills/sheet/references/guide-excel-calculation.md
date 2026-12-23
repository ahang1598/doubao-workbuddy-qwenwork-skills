# 本地文件发布与按需计算取值

**本地处理完成后，接续在线交付**：按主文档交付契约走在线分支时，将下列命令接在任意本地生成/编辑链的最后一次保存后；不要求用户再次指定链接，不要求先重算，也不限于随包编辑器生成的文件：

```bash
python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json
```

后续确需计算值时，同次追加读取范围，不再单独重算后另调导入：

```bash
python3 scripts/excel_publish.py ./output.xlsx --state ./publish.json --read-range '汇总!B2:D6'
```

原文件导入，重算副本只供 `calculation.ranges` 取值；`import` 保留最新CLI回执，续查后的 `import_submission` 保留首次回执，两者的 `data.extra` 按 `references/lark-sheets-workbook.md` 处理。`status=imported` 后，`host_delivery.artifacts` 提供默认唯一在线条目，`performed=false` 表示尚未交付；完成剩余在线操作后，默认只将 `host_delivery.artifacts` 交给宿主产物交付工具（`present_files`，URL只填工具参数，回复正文只用产物名、不输出URL），不附带导入源本地文件。回执中的 `source` 仅为导入中间文件，不含后续在线修改，仅在命中主文档双交条件（用户明确要求下载/本地原件，或存在无法在线替代的实质性原生能力/保真损失）时才追加本轮完整Excel，且不能当后续在线修改的最新副本。不用本地路径替换可用在线条目，不交重算副本，不为双交额外导出/校验。宿主工具与不可用降级按交付契约。`--state` 保存请求及进度：完成后复用回执；`import_not_started` 表示CLI未启动，修复环境后同一命令可导入；`import_pending` / `import_unknown` 仅在完整回执含原ticket和安全user身份 `next_command` 时，沿原profile执行一次 `drive +task_result --scenario import`，不重算、不上传。bot续查可能授予权限，不自动执行；缺上下文、回执截断或任务不匹配时按 `resume` / `action` 恢复，不猜定位、不换state重导。`import_failed` 保留终态错误，不自动新建任务。

发布CLI的 `exit_code` 与进程退出码一致：0为导入完成，不代表已交付；2且 `status=invalid_arguments` 表示本次未启动导入，按 `action` 补齐参数，已有任务沿用原 `--state`；3按 `status` / `action` 恢复当前阶段，不当作整条链路均未执行。参数错误也返回单行JSON，不把管道末端的成功当成发布成功。兼容副本写入失败或归档处理超限时返回 `import_not_started`，保留源文件并按 `action` 恢复；不会改用未处理原件导入。`compatibility.reports` 汇集导入兼容提示，`compatibility.local_risks` 提示外链公式、跨表/命名区域下拉等可能受影响的功能；先按任务判断影响和在线补齐方案，不以命中风险直接双交。无实质损失或已在线补齐时仅交在线表格，仅用户明确要求本地文件或确有无法在线替代的实质损失时按主文档追加完整Excel。`local_scan.status=incomplete` 表示本地检查未完成，不等于无风险；已保存的导入URL和回执仍有效，沿原state继续，不重导。

新格式 `.lock` 自动随进程退出释放占用，文件保留供恢复，不能删除锁绕过并发保护；旧格式锁保持保守阻断。输入变化会停止并返回已有回执，后续修改在已导入在线对象上完成；尚未导入的取值错误按 `calculation` 修复。

若 `calculation.status` 为 `skipped_no_libreoffice`，向用户单独说明依赖计算值的部分未完成。仅当用户已允许在线交付，且导入不依赖这些值时，对已保存的文件再次运行 `excel_publish.py`，沿用同一 `--state` 路径和其余导入参数，去掉所有 `--read-range` 及其范围后继续导入。否则暂停导入。其他尚未导入的取值错误仍按 `calculation` 修复。

**仅本地交付，或尚需计算值继续本地加工**：只重算取值，不导入：

后续操作需要公式计算值、用户要求核验计算结果或需定位已知计算异常时，用独立副本重算；**尽量减少 LibreOffice 调用次数**——不预先执行 `which soffice/libreoffice` 或 `ls scripts/` 探查环境（缺引擎由脚本退出码 4 统一回报）；全部公式与版式改完后再按需单次调用，同轮涉及多张子表时将全部所需区域用多个 `--read-range`（上限16区/1000格）合并为**单次**调用，不按子表拆跑多次。正在使用内容补丁器或准备收尾在线发布（`excel_publish.py --read-range`）时同次传这些区域即可，严禁先单独跑 `excel_recalculate.py` 再跑 `excel_publish.py`，也不另用 calculator/Python 重复计算。禁止为测试“公式联动”复制临时工作簿改假设格反复重算，禁止 `rm -rf .sheet-calculated` 破坏缓存；仅首次出现 `error_cells` 或明确数值异常修复公式后再重算一次。写入公式、调整版式（列宽/行高/字体/配色）或缓存为空本身不触发重算。解析脚本 JSON 回执先检查 `status` / `exit_code`，非成功或未传 `--read-range` 时不直接索引 `receipt['ranges']`。

本地生成过程中只为下一步确需的值触发重算，不在每次修改或排版微调后重算，不循环逐表调用 `excel_lo_convert.py png --sheet ...` 串行启多次 LibreOffice（确需多表预览时单次转整簿 PDF 或仅转已知异常页）。回执`exit_code`与进程退出码一致：成功后直接消费`ranges`，缺其它必要值时只读`output`；读取失败不重算。非零回执的`action`指向失败阶段，`retry_without_change=false`表示未改变输入或相关运行条件时不原样重跑，不表示修改输入后的正常重算被禁用。直接执行或保存stdout/stderr，不用`2>&1 | tail`掩盖状态；回执不要求额外取数核验。

**缺少 LibreOffice 时不下载安装引擎，明文禁止改用其他引擎**：`excel_recalculate.py` 退出4表示缺少引擎；`excel_lo_convert.py` 退出4还可能表示导出格式不可用。相应操作未完成，不反复重跑；可选预览直接跳过。本地工作簿因缺少 LibreOffice 无法重算或转换时，直接说明依赖该能力的部分未完成，**严禁改用任何其他引擎进行公式计算、格式转换或视觉校验（包括 Excel App、Excel COM / `win32com` / `pywin32` / `xlwings` / `New-Object -ComObject Excel.Application`、WPS、Numbers / AppleScript、Python 公式计算库如 `formulas`/`xlcalculator`/`pycel`，以及 HTML 镜像或浏览器截图链路）**。仅导出格式不支持时，可用已有可用能力完成或说明限制。取值不额外上传文件，按 `references/ref-local-compat.md` 处理。缺少引擎或导出格式不改变保存、导入和交付契约，不用 HTML / 图片替代表格，也不用 `| tail` 掩盖退出状态。

```bash
python3 scripts/excel_recalculate.py ./output.xlsx --read-range '汇总!B2:D6'
```

例如同时需要明细与汇总时用 `python3 scripts/excel_recalculate.py ./output.xlsx --read-range '明细!D2:E6' --read-range '汇总!B2:B4'`，不要分别启动两次。所需格即使相距很远也按每表一次稀疏扫描读取，不构建包含所有中间空格的大矩形。

`--read-range` 可重复，最多16个有界区域、合计1000格；`ranges[].values` 保留数字 / 文本 / 布尔 / 空值类型，日期时间为ISO文本，公式错误按原值返回并列于该区域的 `error_cells`。未指定时不额外读表。退出5且 `status=recalculated, read_status=failed` 表示重算成功但范围读取失败，保留并读取回执 `output`，不因此重算；范围名取实际子表名，不猜默认sheet。

重算默认安全复用：首次调用、输入变化或回执不可复用时会自动重算，无需加 `--fresh`。省略 `--output` 时在源旁 `.sheet-calculated/` 管理副本，重算自动选新路径、不覆盖旧文件。后续取值使用回执 `output`，无需换名重试。同一xlsx输入重复转CSV/XLSX可显式开启复用，PDF/PNG始终重新渲染：

```bash
python3 scripts/excel_lo_convert.py ./output.xlsx csv --outdir ./converted --reuse
```

仅在明确需要绕过已有复用结果（如排查旧回执）时使用 `--fresh`；它不是“第一次算”或“输入改过”的标记，`--output` 仍可省略：

```bash
python3 scripts/excel_recalculate.py ./output.xlsx --fresh
```

仅自包含 `.xlsx` 的输入、参数、引擎运行库 / 注册配置、区域 / 时区设置与已有输出内容匹配回执时复用，返回 `cached=true, cache_reason=hit, attempts=0`；否则 `cached=false` 与具体原因说明未启用、内容变化、布局不支持、加载配置受限或扫描失败。易变 / 未知函数、外部依赖、特殊公式对象或指纹不可靠时不复用，输出路径可用时正常执行。重算显式 `--output` 或 CSV/XLSX 转换开启 `--reuse` 时，已有输出不匹配回执则拒绝覆盖；重算可省略 `--output` 改用管理副本，转换改用新 `--outdir`。重算的 `--reuse` 与 `--fresh` 互斥；PDF/PNG 始终重新渲染。删除隐藏回执不能绕过已有输出保护。

依赖计算值的 Python 处理直接消费成功回执；跨工具步骤需复用时保存这份回执，后续读它而不是重新调用重算，不用 `| tail` 隐藏退出状态：

```python
import json
import subprocess
import sys
from pathlib import Path

workbook_path = './output.xlsx'
receipt = json.loads(subprocess.run(
    [sys.executable, 'scripts/excel_recalculate.py', workbook_path,
     '--read-range', '明细!D2'],
    check=True, capture_output=True, text=True).stdout)
Path('calculated.json').write_text(json.dumps(receipt, ensure_ascii=False), encoding='utf-8')
calculated_value = receipt['ranges'][0]['values'][0][0]
```

`receipt.output` 的角色是 `values_only`，仅供取值，可能改变格式；不用于后续编辑、导入或交付，也不覆盖原件。后续编辑与导入使用本轮保存的 `workbook_path`；在线分支仅经产物交付工具（`present_files`）交在线表格（正文不输出URL），仅本地或命中主文档双交条件时才附本轮完整文件。“使用原文件”限定加工/导入源，不表示最终只能交本地。在线修改后的旧本地文件不自动成为最新副本；仅改原布局内容时按 `references/guide-excel-content-edit.md` 处理，无可用引擎时说明受影响部分未完成。

**后续步骤沿用同一回执**：源内容未变时，先复用 `ranges` 中已有值；确需其他范围时，从保存的回执取得准确的 `output` 并一次只读加载，保留 `.sheet-calculated` 及隐藏回执供本任务后续使用。源确实变化后再重算并绑定新回执；不靠目录排序猜输出，交付只选择交付文件，不以清空工作目录作为交付步骤。

===== 全文完（共 74 行）=====
