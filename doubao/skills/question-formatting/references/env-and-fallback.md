# 运行环境、依赖与降级验收

本技能使用本机已有的 Python、目标文档应用和演示文稿工具。依赖检查通过不代表渲染与编辑验收通过；通用验收按主技能，Word/PPT 再分别执行对应专项规范。

命令中的 `python3` 在 Windows 上可替换为 `python`；路径和目标应用命令按本机实际安装位置调整。

## 一、依赖清单

| 依赖 | 必须 | 用在哪 | 缺失后果 |
|---|---|---|---|
| `python3` ≥3.9 | 是 | 生成 docx、跑脚本 | 完全无法开工 |
| `python-docx` | 是 | 建文档、段落、表格、样式 | `import docx` 失败 |
| `lxml` | 是 | 读写 `word/document.xml`、校验 OOXML | 公式/形状 XML 无法解析或落盘 |
| `PyMuPDF`（`fitz`） | 模板需要 | 从同一 SVG 渲染 PNG 兼容回退 | 无法生成模板的同源回退 |
| `numpy` | 是 | 图形坐标与曲线采样（模板脚本用到） | 模板脚本 import 失败 |
| `pdftoppm`（poppler） | 建议 | PDF 逐页转 PNG 供人眼验收 | 只能用目标应用自带预览或其他方式复查 |
| Word 或 WPS | 至少一个（Word 交付） | 生成/打开 Word 并按用户实际应用验收 | 只能做结构检查，不能声称版面已通过 |
| `Pillow` | 否 | 裁局部放大复查标注压线 | 只能做粗检或看整页，细缺陷仍需目标应用渲染 |
| 宋体 / 黑体 / Times New Roman | 是（排印） | 本技能采用的中文试卷排印习惯 | 渲染器回退替字，字形与字重跑偏 |

## 二、新机器安装（照抄即可）

**macOS**
```bash
xcode-select --install          # 先有 python3 与编译工具
brew install poppler            # 提供 pdftoppm / pdftocairo
python3 -m pip install --user python-docx lxml numpy pillow PyMuPDF
# 目标应用：按用户实际使用的 Word 或 WPS 安装并确认可打开生成文件
```

**Linux**
```bash
sudo apt install poppler-utils python3-pip
python3 -m pip install --user python-docx lxml numpy pillow PyMuPDF
# 目标应用：按用户实际使用的 Word 或 WPS 安装并确认可打开生成文件
```

**Windows**
- Python 从官网装（勾 Add to PATH），`python -m pip install python-docx lxml numpy pillow PyMuPDF`；
- poppler 用 poppler-windows 发行包，把 `bin` 目录加进 PATH；
- 使用 WPS 批量渲染时再确认 `wpscli.exe` 能被 `where wpscli` 找到；使用 Word 时走 Word 自身或已授权的导出方式；
- 注意 Windows 的 python 与 poppler 路径含空格时要用完整引号。

自检：
```bash
python3 scripts/preflight.py          # 只体检，输出 OK / WARN / FAIL 与安装命令
python3 scripts/preflight.py --strict # 有缺失即退出码 1，可做流程前置卡点
```

## 三、目标渲染器不可用时

用户用 WPS 时以 WPS 为验收依据，用 Word 时以 Word 为依据。目标应用不可用时，可以用其他已授权的应用预览，但结论仅对实际检查的应用成立；LibreOffice 等替代渲染不能冒充目标应用验收。

只有结构检查能力时，按主技能和对应专项规范核对 XML、形状和图片等内容，明确“未做目标应用逐页渲染及实际编辑验证”。不能把文件可打开、XML 合法或 `preflight.py` 通过当作版面合格；需用户确认时提供本地文件及待核对项。

## 四、字体缺失的处理

- 缺宋体/黑体时，渲染器会静默替换成别的字体，字宽变化会挤动换行与图位；这类问题在自检里只能报 WARN，必须在成品页面上核对题干换行、图题是否错位。
- 需要固定字体时，Word 可在"文件-选项-保存"里勾选嵌入字体；交付前要说明这会增大体积。
- 跨平台不要把字体名写成 PostScript 名与中文名混用：`eastAsia` 用中文名（宋体/黑体），`ascii/hAnsi` 用西文名（Times New Roman）。

## 五、工具边界

- 先查看本机工具帮助并用最小样例验证；缩略图、XML 合法或文件能打开，都不能替代目标应用逐页渲染和编辑检查。
- WPS/Word 的公式、字体和分页表现以当前版本为准；导出后核对最新文件名、时间和页数，不能沿用旧 PDF。

## 六、PPT 生成与验收环境

1. **生成工具**：确认本机有可生成 `.pptx` 的工具或库，例如 PptxGenJS、python-pptx 或可用的演示文稿编辑工具。按实际采用的路线安装一套即可；技能规范不强制某一家工具。
2. **公式与图形能力**：单独确认可编辑公式和文字的写入能力，以及真正 SVG 的嵌入及同源 PNG 回退支持；还须验证每页全部答案（含公式）能写入同一个真正可编辑的文本框，且在目标应用中可整框选中并编辑其文字和公式，多个文本框或独立公式对象的组合不算满足。Word 内嵌图片 XML 不能直接作为 PPT 图片插入，需要使用演示文稿对应的图片结构和 SVG 关系。核对 SVG 回退时，确认 DrawingML 的 `a:blip` 指向 PNG，`a:extLst` 中的 `asvg:svgBlip` 指向同一图形的 SVG 关系，媒体内容类型包含 `image/svg+xml`，且两者画布和比例一致。不能把库能够保存 `.pptx` 当成公式可编辑及 SVG 正确显示的证据。
3. **字体与实际渲染**：按 PPT 规范的字体配置确认实际安装，并在目标演示应用中渲染验证正文、公式和图内标注，检查缺字、替字、换行、字号及公式实际高度；文字测量须依据与目标渲染一致的实际字体。发生替字时先核实字体，再重新测量和排版；不把单次环境的字宽补偿当通用参数，也不假定用户安装字体后版面会自动恢复。
4. **渲染**：先查看现有 CLI 帮助，确认是否支持演示文稿导出 PDF/图片及实际参数，不猜命令名，也不把 `word2pdf` 用于 `.pptx`。用户使用 WPS 演示时以 WPS 为验收依据，使用 PowerPoint 时以 PowerPoint 为依据。前台打开应用仍遵循`../SKILL.md` 的用户授权边界。
5. **备注写入**：确认工具能按新题号/小问写入对应的 Word 完整答案与解析至幻灯片备注，保存后读回核对内容及对应关系，并在目标应用中确认备注可读取；只有答案时不补解析，有原解析时不能只把精简上屏版复制进备注。
6. **降级**：目标渲染器不可用时可做 PPT 包结构、文字内容和字号检查；其他应用的预览仅代表该应用表现。字体真实渲染、单答案文本框（含公式）、备注写入或读取任一能力不支持或未验证时，明确说明具体限制和未完成范围，不把多框组合、图片或 Word 渲染成功算作 PPT 验收通过。

