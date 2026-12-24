#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Markdown 导出与 docx 转换（纯标准库 OOXML，无第三方依赖）。口径 2026-09。"""
import argparse, os, struct, zipfile, re

CT = "http://schemas.openxmlformats.org/package/2006/content-types"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def _para(text):
    return ('<w:p><w:r><w:t xml:space="preserve">' + _esc(text) + "</w:t></w:r></w:p>")


def md_to_docx(md_path, out_path):
    lines = open(md_path, encoding="utf-8").read().splitlines()
    body = []
    for ln in lines:
        m = re.match(r"^(#{1,6})\s+(.*)$", ln)
        if m:
            lvl = min(6, len(m.group(1)))
            body.append(_para(m.group(2).encode("ascii", "ignore").decode() or m.group(2)))
        elif ln.strip():
            body.append(_para(ln))
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           f'<w:document xmlns:w="{W}"><w:body>' + "".join(body) + "</w:body></w:document>")
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          f'<Types xmlns="{CT}"><Default Extension="xml" ContentType="application/xml"/>'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{REL}"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)
    return out_path


def main():
    p = argparse.ArgumentParser(description="Markdown 导出与 docx 转换（纯标准库）")
    p.add_argument("--in", dest="src", required=True, help="输入 Markdown 文件")
    p.add_argument("--out", help="输出路径（默认同名 .docx，或用 --md 输出 Markdown）")
    p.add_argument("--md", action="store_true", help="仅规范化输出 Markdown")
    a = p.parse_args()
    if not os.path.exists(a.src):
        print("文件不存在：" + a.src); return
    if a.md:
        out = a.out or (os.path.splitext(a.src)[0] + ".md")
        with open(a.src, encoding="utf-8") as f:
            txt = f.read()
        with open(out, "w", encoding="utf-8") as f:
            f.write(txt)
        print("已输出 Markdown：" + out); return
    out = a.out or (os.path.splitext(a.src)[0] + ".docx")
    md_to_docx(a.src, out)
    print("已输出 docx：" + out + f"（{os.path.getsize(out)} 字节）")


if __name__ == "__main__":
    main()
