#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Convert a lightweight Markdown file into a formatted Word (.docx) document.

Usage:
    python gen_docx.py --input <content.md> --output <target.docx> [--title "标题"]

Supported Markdown:
    # / ## / ###            -> Heading 1/2/3
    - or * line             -> bullet list
    1. line                 -> numbered list
    | a | b |               -> table (first row = header)
    **bold**                -> bold run
    `code`                  -> monospace run
    blank line              -> paragraph break
"""
import sys
import os
import re


def parse_args(argv):
    args = {"input": None, "output": None, "title": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--input":
            args["input"] = argv[i + 1]; i += 2
        elif a == "--output":
            args["output"] = argv[i + 1]; i += 2
        elif a == "--title":
            args["title"] = argv[i + 1]; i += 2
        else:
            i += 1
    return args


def inline_runs(paragraph, text):
    """Apply **bold** and `code` inline formatting to a docx paragraph."""
    import docx
    pattern = re.compile(r"(\*\*(.+?)\*\*|`(.+?)`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            paragraph.add_run(text[pos:m.start()])
        if m.group(2):
            r = paragraph.add_run(m.group(2))
            r.bold = True
        elif m.group(3):
            r = paragraph.add_run(m.group(3))
            r.font.name = "Consolas"
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def build_table(doc, lines):
    import docx
    header = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    rows = []
    for ln in lines[1:]:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        rows.append(cells)
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for j, h in enumerate(header):
        hdr[j].text = ""
        inline_runs(hdr[j].paragraphs[0], h)
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row[:len(header)]):
            cells[j].text = ""
            inline_runs(cells[j].paragraphs[0], val)


def main():
    import docx
    args = parse_args(sys.argv[1:])
    if not args["input"] or not args["output"]:
        print("用法: python gen_docx.py --input <内容.md> --output <目标.docx> [--title 标题]")
        sys.exit(2)

    with open(args["input"], "r", encoding="utf-8") as f:
        md = f.read()

    doc = docx.Document()
    # base font
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = docx.shared.Pt(11)

    if args["title"]:
        h = doc.add_heading(args["title"], level=0)
        _ = h

    lines = md.splitlines()
    i = 0
    buf = []
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("|") and line.strip().endswith("|"):
            # collect consecutive table lines
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl.append(lines[i])
                i += 1
            build_table(doc, tbl)
            continue
        if line.startswith("```"):
            # code block
            i += 1
            code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph()
            r = p.add_run("\n".join(code))
            r.font.name = "Consolas"
            r.font.size = docx.shared.Pt(10)
            continue
        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3); i += 1; continue
        if line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2); i += 1; continue
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1); i += 1; continue
        if re.match(r"^\s*[-*]\s+", line):
            p = doc.add_paragraph(style="List Bullet")
            inline_runs(p, re.sub(r"^\s*[-*]\s+", "", line)); i += 1; continue
        if re.match(r"^\s*\d+\.\s+", line):
            p = doc.add_paragraph(style="List Number")
            inline_runs(p, re.sub(r"^\s*\d+\.\s+", "", line)); i += 1; continue
        if line.strip() == "":
            i += 1; continue
        p = doc.add_paragraph()
        inline_runs(p, line)
        i += 1

    out = args["output"]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    doc.save(out)
    print(f"已生成文档: {out} ({os.path.getsize(out)} 字节)")


if __name__ == "__main__":
    main()
