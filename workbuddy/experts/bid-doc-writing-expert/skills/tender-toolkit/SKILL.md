---
name: tender-toolkit
description: "Parse tender/company/bid documents (PDF/Word/text) into text, and generate formatted Word (.docx) files. Call when the user uploads documents or asks to export a Word deliverable."
agent_created: true
---

# tender-toolkit 标书文档工具

本技能为投标专家提供三个脚本，用于**解析用户上传的文件**并**生成正式 Word 文档（.docx）**。专家在对话中按下面的用法调用即可。

> 运行环境：使用本机受管 Python（含 python-docx、PyMuPDF）。解析 PDF 依赖 PyMuPDF；生成 Word 依赖 python-docx。

## 1. 解析文档 parse_docs.py

```bash
python scripts/parse_docs.py <文件1> [文件2 ...] [--outdir <输出目录>]
```

- 支持 `.pdf`（PyMuPDF 提取文本）、`.docx`（python-docx 提取正文与表格）、`.txt` / `.md` 与纯文本
- 每个文件解析为同名 `.txt` 写入输出目录（默认与首个文件同目录下的 `parsed/`）
- 标准输出打印 `原文件: 字符数 -> 输出路径` 清单
- **代理应读取输出文件做分析**，不要把超长原文直接塞进对话上下文

## 2. 生成 Word gen_docx.py

```bash
python scripts/gen_docx.py --input <内容.md> --output <目标.docx> [--title "文档标题"]
```

- 将 Markdown 转为排版良好的 `.docx`（标题层级、项目符号、表格、加粗）
- 标题：`# / ## / ###` 对应一/二/三级标题
- 列表：以 `-` 或 `*` 开头的行
- 表格：以 `|` 分隔的连续行，首行为表头
- 加粗：`**文字**`
- 程序/技术内容用 `代码块` 或表格呈现，避免歧义

## 3. 相似度查重 similarity.py（评审 / 查重用）

```bash
python scripts/similarity.py <文件A.txt> <文件B.txt> [文件C.txt ...] [--threshold 0.4]
```

- 基于 `difflib` 计算两两文本相似度（0–1）
- 输出相似度矩阵，并列出超过阈值（默认 0.4）的配对，供专家判定雷同 / 围串标线索

## 调用约定

- 用户上传文件后，先调用 `parse_docs.py` 拿到各文件文本路径，再读取分析。
- 需要交付正式文档时，先写 Markdown 内容文件，再 `gen_docx.py` 生成 `.docx`。
- 把最终 `.docx` 的绝对路径返回给用户，方便其下载（本工具仅导出 Word，不导出 PDF）。
