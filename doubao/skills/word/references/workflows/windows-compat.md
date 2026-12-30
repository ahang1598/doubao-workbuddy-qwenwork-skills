# Windows 兼容性

适用于 Windows 上的全部 Word 工作流。平台按顶层 `SKILL.md` 判断；本页仅补充执行约束，路由、编辑沿用原流程。

执行前确认实际设备、shell、Python 和 CLI 入口，勿将用户目标设备当作执行设备。Shell 的可用性、默认选择和降级遵循当前执行环境的说明与工具描述，本页不另定默认 Shell。

## Windows 命令约束

以下语法限制仅适用于 PowerShell；Git Bash 按 Bash 语法执行。

- 不得使用 `&&` 作为多指令串联操作
- 不得使用 `2>&1` `<<` 等指令作为输出重定向
- 不得使用 `head` `tail` `grep` `ls -la` `cat -n`等典型的与 `PowerShell` 不兼容的 `Bash` 指令

以下 Python 和文件保护约束适用于 Windows 上的所有 Shell。

- 不得使用 `python3` 作为 `Python` 执行的默认指令
- 如果需要使用 `pip` 安装必要的模块时，必须使用 `python -m pip` 指令进行执行
- **不要为了清理临时文件主动删除目录或文件**：辅助脚本和中间工作目录统一放在独立临时子目录，任务完成后无需主动清理；确需删除文件时使用正常命令并遵循宿主安全审批，严禁为绕过审批改用 Python（如 `os.remove`、`Path.unlink`、`shutil.rmtree`）静默删除。

## 执行与路径

- 先确认可用 Python 3.10+ 及依赖；Python 子进程优先用 `sys.executable`。
- 复杂编排逻辑写入任务专属 `.py`。避免混用 Bash heredoc、`$(...)`、`<<<` 与 PowerShell 语法，也不假设 Unix 工具或 `curl` 的含义跨 shell 一致。
- 文件读取、文本筛选、行号和目录枚举：Git Bash 可使用其原生命令，PowerShell 下优先用 Python 标准库；复杂逻辑、复制和 JSON 处理用标准库，DOCX/XML 用 `python-docx` / `lxml`。
- 程序调用 CLI 时使用 `subprocess.run(argv, shell=False, cwd=workdir, capture_output=True, encoding="utf-8", errors="strict", timeout=...)`。`argv` 使用参数数组，不用 `eval`、shell 命令字符串或插值转义。
- 每次显式设置工作目录，不依赖上次调用的 `cd`。路径遵循命令参数要求；要求 CWD 内相对路径时使用 `./...`，不改成盘符绝对路径。
- 路径用 `pathlib` 组合，不硬编码分隔符；不将 `$HOME`、`$PID` 等系统变量用作任务变量。

## 内容与编码

- XML、中文、多行文本和复杂 JSON 先写 UTF-8 无 BOM 文件。仅在参数明确支持时使用 `@文件`，PowerShell 中写为 `"@文件"`；不假设所有参数都支持 `@file`。
- PowerShell 中，不支持文件引用的参数（如 `str_replace --pattern`）用 Python 参数数组直接传递，严禁将 JSON、XML 或含中文弯引号（`“”‘’`）的文本嵌入 PowerShell 双引号命令字符串。
- PowerShell 中不用 shell 管道或重定向保存、转传 CLI JSON/XML，PowerShell 5.1 与 7 的文件和管道编码不同。Windows 下 Python 的 `text=True` 也不保证 UTF-8；须显式指定编码，不用 `errors="ignore"` 隐藏中文损坏。
- 完整捕获结构化输出，再按命令返回格式解析，不先截断。JSON 输出用 `json.dump(..., ensure_ascii=False)`，文件指定 `encoding="utf-8"`。

## 结果确认与失败处理

- 保留 stdout、stderr 与真实退出码；退出码和返回的具体结果均成功后，按原流程继续执行。stderr 有内容不等于失败，`NativeCommandError` 也不能作为忽略非零退出码的理由。
- 失败或结果未知（超时、解码失败、响应不完整）时，按原流程只读恢复并确认状态，不盲目重放写入。
- 缺失必要依赖时说明缺口。已安装的 PyMuPDF 可替代 PDF 文本工具。

===== 全文完 =====
