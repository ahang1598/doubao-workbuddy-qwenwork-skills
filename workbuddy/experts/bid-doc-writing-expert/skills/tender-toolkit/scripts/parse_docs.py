#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse tender / company / bid documents (PDF, DOCX, TXT, MD) into plain text.

Usage:
    python parse_docs.py <file1> [file2 ...] [--outdir <dir>]

Each input file is extracted to a same-named .txt under --outdir (default:
<dir of first file>/parsed). Prints a manifest of "original: chars -> outpath".
"""
import sys
import os
import glob


def extract_pdf(path):
    try:
        import fitz  # PyMuPDF
    except Exception as e:
        return f"[PDF 解析失败：缺少 PyMuPDF({e})]"
    try:
        doc = fitz.open(path)
        pages = []
        for i, page in enumerate(doc):
            pages.append(f"--- 第 {i + 1} 页 ---\n{page.get_text()}")
        return "\n".join(pages)
    except Exception as e:
        return f"[PDF 解析失败：{e}]"


def extract_docx(path):
    try:
        import docx
    except Exception as e:
        return f"[DOCX 解析失败：缺少 python-docx({e})]"
    try:
        d = docx.Document(path)
        parts = [p.text for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for row in t.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n".join(parts)
    except Exception as e:
        return f"[DOCX 解析失败：{e}]"


def extract_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        return f"[文本读取失败：{e}]"


def parse_one(path):
    low = path.lower()
    if low.endswith(".pdf"):
        return extract_pdf(path)
    if low.endswith(".docx"):
        return extract_docx(path)
    return extract_text(path)


def main():
    args = sys.argv[1:]
    outdir = None
    files = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--outdir":
            outdir = args[i + 1]
            i += 2
            continue
        # support glob
        if any(ch in a for ch in "*?["):
            files.extend(glob.glob(a))
        else:
            files.append(a)
        i += 1

    if not files:
        print("用法: python parse_docs.py <文件1> [文件2 ...] [--outdir <目录>]")
        sys.exit(2)

    if outdir is None:
        outdir = os.path.join(os.path.dirname(os.path.abspath(files[0])), "parsed")
    os.makedirs(outdir, exist_ok=True)

    manifest = []
    for f in files:
        if not os.path.exists(f):
            manifest.append(f"{f}: [文件不存在]")
            continue
        text = parse_one(f)
        safe = os.path.splitext(os.path.basename(f))[0]
        outp = os.path.join(outdir, safe + ".txt")
        with open(outp, "w", encoding="utf-8") as fo:
            fo.write(text)
        manifest.append(f"{f}: {len(text)} 字符 -> {outp}")

    print("解析完成:\n" + "\n".join(manifest))


if __name__ == "__main__":
    main()
