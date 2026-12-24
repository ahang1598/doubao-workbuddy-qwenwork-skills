"""Read bounded, locatable excerpts from the current inventory page for a first response."""
from itertools import islice, zip_longest
from pathlib import Path
from zipfile import ZipFile


GROUPS = ((".pdf",), (".md", ".txt"), (".csv", ".tsv", ".xlsx"))
MAX_BINARY = 4 * 1024 * 1024
MAX_LINES = 8


def text_excerpt(path):
    with path.open("rb") as stream:
        block = stream.read(8193)
    bounded = len(block) > 8192
    # An incomplete UTF-8 character or line at the read boundary is not an excerpt.
    if bounded:
        block = block[:8192].rsplit(b"\n", 1)[0] if b"\n" in block[:8192] else b""
    lines = block.decode("utf-8-sig").splitlines()
    numbered = [(i, line) for i, line in enumerate(lines, 1) if line.strip()]
    short_memo = (path.suffix.lower() in {".md", ".txt"} and not bounded
                  and len(numbered) <= 2 * MAX_LINES
                  and sum(len(line) for _, line in numbered) <= MAX_LINES * 240)
    selected = numbered if short_memo else numbered[:MAX_LINES]
    excerpts = [{"at": f"L{i}", "text": line[:240]} for i, line in selected]
    if bounded and not excerpts:
        return {"status": "超出摘读范围"}
    partial = bounded or len(selected) < len(numbered) or any(len(line) > 240 for _, line in selected)
    return {"excerpts": excerpts, **({"partial": True} if partial else {})}


def pdf_excerpt(path):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    with path.open("rb") as stream:
        try:
            reader = PdfReader(stream)
            if reader.is_encrypted:
                return {"status": "加密原件"}
            page = next(iter(reader.pages), None)
            content = (page.extract_text() or "").strip() if page is not None else ""
        except PyPdfError:
            return {"status": "读取失败"}
    return {"excerpts": [{"at": "第1页", "text": content[:900]}] if content else []}


def sheet_excerpt(path):
    from workbook_support import excel
    with ZipFile(path) as archive:
        if sum(item.file_size for item in archive.infolist()) > 24 * 1024 * 1024:
            return {"status": "工作簿超出摘读范围"}
    book = excel().load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        sheet = next(iter(book.worksheets), None)
        excerpts = []
        if sheet is not None:
            for row in sheet.iter_rows(min_row=1, max_row=3, max_col=8):
                for cell in row:
                    if cell.value is not None:
                        excerpts.append({"at": sheet.title + "!" + cell.coordinate,
                                         "text": str(cell.value)[:160]})
        return {"excerpts": excerpts}
    finally:
        book.close()


def first_look(workspace, files, identical):
    root = Path(workspace).resolve(strict=True)
    # Skip a duplicate only when a copy also appears on this inventory page.
    listed = {row["file"] for row in files}
    duplicate = set()
    for group in identical:
        local = [name for name in group if name in listed]
        duplicate.update(local[1:])
    groups = [[row["file"] for row in files if row["file"] not in duplicate and
               Path(row["file"]).suffix.lower() in suffixes] for suffixes in GROUPS]
    selected = (name for wave in zip_longest(*groups) for name in wave if name is not None)
    results = []
    for name in islice(selected, 9):
        path = root / name
        try:
            resolved = path.resolve(strict=True)
            if resolved != path or not resolved.is_relative_to(root) or not resolved.is_file():
                item = {"status": "路径不可用"}
            elif path.suffix.lower() in {".xlsx", ".pdf"} and path.stat().st_size > MAX_BINARY:
                item = {"status": "原件超出摘读范围"}
            else:
                reader = {".pdf": pdf_excerpt, ".xlsx": sheet_excerpt}.get(path.suffix.lower(), text_excerpt)
                item = reader(path)
        except ImportError:
            item = {"status": "缺少本地阅读组件"}
        except Exception:
            # Binary parsers raise format-specific exceptions. One file cannot stop the inventory.
            item = {"status": "读取失败"}
        item.setdefault("status", "已摘读" if item.get("excerpts") else "所读位置未提取到文字")
        results.append({"file": name, **item})
    return results
