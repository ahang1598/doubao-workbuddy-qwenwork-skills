"""Inspect DOCX text/TOC structure without Office. Does not render pages or update fields."""
import argparse
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def inspect(path, source=None):
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    failures = []
    paragraphs = ["".join(t.text or "" for t in p.iter(W+"t")).strip() for p in root.iter(W+"p")]
    text = "\n".join(paragraphs)
    if not text.strip():
        failures.append("文件无正文")
    stack, contents = [], []
    for node in root.iter():
        if node.tag == W+"fldSimple" and re.match(r"\s*TOC\b", node.get(W+"instr", ""), re.I):
            contents.append("".join(t.text or "" for t in node.iter(W+"t")))
        elif node.tag == W+"fldChar":
            kind = node.get(W+"fldCharType")
            if kind == "begin":
                stack.append(["", False, ""])
            elif stack and kind == "separate":
                stack[-1][1] = True
            elif stack and kind == "end":
                instruction, _, result = stack.pop()
                if re.match(r"\s*TOC\b", instruction, re.I):
                    contents.append(result)
        elif node.tag == W+"instrText" and stack:
            stack[-1][0] += node.text or ""
        elif node.tag == W+"t":
            for field in stack:
                if field[1]:
                    field[2] += node.text or ""
    if stack:
        failures.append("存在未闭合的 Word 域")
    if any(not t.strip() or re.search(r"update (?:this )?field|no table of contents|更新域|未找到目录", t, re.I) for t in contents):
        failures.append("目录域无有效缓存。请刷新并保存，或在无需目录时移除整个目录页。")
    if re.search(r"Error! (?:Bookmark|Reference source)|错误[！!].{0,4}(?:未定义书签|找不到引用源)", text, re.I):
        failures.append("存在失效的书签或交叉引用")
    if source:
        md = Path(source).read_text(encoding="utf-8-sig")
        def dois(value):
            value = re.sub(r"\[([^\]]*)\]\((https?://(?:dx\.)?doi\.org/\S+)\)", r"\1 \2 ", value, flags=re.I)
            return {a.rstrip(".,;").casefold() for a in re.findall(r"10\.\d{4,9}/[-._;()/:A-Z0-9+]+", value, re.I)}
        if dois(md) != dois(text):
            failures.append("可见 DOI 集合与源稿不同，请核对链接和条目。")
        if re.search(r"(?im)^#{1,3}\s*(references|works cited|reference list|参考文献)\s*$", md) and not re.search(
                r"(?im)^(references|works cited|reference list|参考文献)$", text):
            failures.append("未找到源稿中的参考文献标题")
    return dict(status="fail" if failures else "pass", scope="DOCX结构检查，需另验分页和目录页码",
                toc_fields=len(contents), failures=failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file")
    parser.add_argument("--source")
    args = parser.parse_args()
    try:
        report = inspect(args.file, args.source)
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
        report = dict(status="fail", failures=[str(exc)])
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(int(report["status"] != "pass"))
