"""Read effective fonts of populated edit-data cells in a chart's embedded XLSX."""

from __future__ import annotations

import io
import re
import zipfile

from native_quantitative_chart_gate import (
    MAX_PACKAGE_BYTES, MAX_PACKAGE_PARTS, MAX_PART_BYTES, NS, _resolved_part, _safe_xml,
)


def used_chart_workbook_fonts(package, workbook_part, text_scripts):
    """Return one example coordinate per effective family/script, plus use counts."""
    info = package.getinfo(workbook_part)
    if not 0 < info.file_size <= MAX_PART_BYTES:
        raise ValueError("Embedded chart workbook exceeds the font inspection limit")
    with zipfile.ZipFile(io.BytesIO(package.read(info))) as book:
        names = book.namelist()
        if (len(names) != len(set(names)) or not 0 < len(names) <= MAX_PACKAGE_PARTS
                or sum(i.file_size for i in book.infolist()) > MAX_PACKAGE_BYTES):
            raise ValueError("Invalid or excessive embedded chart workbook")
        workbook = _safe_xml(book, "xl/workbook.xml")
        rels = _safe_xml(book, "xl/_rels/workbook.xml.rels")
        sheets, resources = {}, {}
        for rel in rels:
            kind = rel.get("Type", "").rsplit("/", 1)[-1]
            if kind not in {"worksheet", "styles", "theme", "sharedStrings"}:
                continue
            if rel.get("TargetMode", "Internal") != "Internal":
                raise ValueError("External chart workbook style or worksheet")
            target = _resolved_part("xl/workbook.xml", rel.get("Target"), root="xl")
            if kind == "worksheet":
                sheets[rel.get("Id")] = target
            elif kind in resources:
                raise ValueError("Ambiguous chart workbook font resource")
            else:
                resources[kind] = _safe_xml(book, target)

        def children(node, path):
            return node.findall(path, NS) if node is not None else []

        def attr(node, path, key):
            child = node.find(path, NS) if node is not None else None
            return child.get(key) if child is not None else None

        styles = resources.get("styles")
        typefaces = children(styles, "x:fonts/x:font")
        xfs = children(styles, "x:cellXfs/x:xf")
        base_xfs = children(styles, "x:cellStyleXfs/x:xf")
        strings = children(resources.get("sharedStrings"), "x:si")

        def indexed(items, index):
            n = int(index)
            if not 0 <= n < len(items):
                raise ValueError("Chart workbook has an invalid style or string index")
            return items[n]

        def font_family(properties):
            scheme = attr(properties, "x:scheme", "val")
            if scheme in {"major", "minor"}:
                return attr(resources.get("theme"),
                            f"a:themeElements/a:fontScheme/a:{scheme}Font/a:latin", "typeface")
            return attr(properties, "x:rFont", "val") or attr(properties, "x:name", "val")

        style_fonts = {}

        def style_font(style_index):
            if not xfs:
                return None  # Excel application default cannot be authenticated from the file.
            if style_index in style_fonts:
                return style_fonts[style_index]
            xf = indexed(xfs, style_index)
            if xf.get("applyFont") in {"0", "false"} and xf.get("xfId") is not None:
                xf = indexed(base_xfs, xf.get("xfId"))
            family = font_family(indexed(typefaces, xf.get("fontId", "0"))) if typefaces else None
            style_fonts[style_index] = family
            return family

        uses = {}

        def record(family, text, coordinate):
            for script in text_scripts(text):
                item = uses.setdefault((family, script), {"count": 0, "cell": coordinate})
                item["count"] += 1

        for number, sheet in enumerate(workbook.findall("x:sheets/x:sheet", NS), 1):
            part = sheets.get(sheet.get("{" + NS["r"] + "}id"))
            if not part:
                continue  # Chart sheets have no editable cells.
            worksheet = _safe_xml(book, part)
            columns = [(int(c.get("min")), int(c.get("max")), c.get("style"))
                       for c in worksheet.findall("x:cols/x:col", NS) if c.get("style")]
            for row in worksheet.findall("x:sheetData/x:row", NS):
                for cell in row.findall("x:c", NS):
                    val = cell.find("x:v", NS)
                    inline = cell.find("x:is", NS)
                    if val is None and inline is None and cell.find("x:f", NS) is None:
                        continue
                    address = cell.get("r", "")
                    index = cell.get("s")
                    if index is None and row.get("customFormat") in {"1", "true"}:
                        index = row.get("s")
                    if index is None and columns:
                        letters = re.fullmatch(r"([A-Z]+)[1-9][0-9]*", address)
                        if not letters:
                            raise ValueError("Invalid chart workbook cell coordinate")
                        column = 0
                        for letter in letters[1]:
                            column = column * 26 + ord(letter) - 64
                        index = next((style for low, high, style in columns if low <= column <= high), None)
                    base = style_font(index or "0")
                    coordinate = f"sheet-{number}/{address}"
                    rich = indexed(strings, val.text) if cell.get("t") == "s" and val is not None else inline
                    if rich is not None:
                        for simple in rich.findall("x:t", NS):
                            record(base, simple.text or "", coordinate)
                        for run in rich.findall("x:r", NS):
                            properties = run.find("x:rPr", NS)
                            override = font_family(properties)
                            has_font = properties is not None and any(
                                properties.find("x:" + tag, NS) is not None for tag in ("rFont", "scheme")
                            )
                            record(override if has_font else base, run.findtext("x:t", "", NS), coordinate)
                    else:
                        content = val.text if val is not None and val.text else "0"
                        record(base, content, coordinate)
    return uses
