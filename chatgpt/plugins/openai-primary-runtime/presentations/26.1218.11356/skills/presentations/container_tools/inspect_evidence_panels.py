"""Find compact full-width tables with supporting content beneath them."""

import re
from itertools import combinations


_NUMBER = re.compile(r"[+−–-]?[$€£]?\s*\d[\d,.]*(?:\s*(?:%|[x×]|[KMBT]))?", re.I)


_PT = 12700
_QUALIFICATION = re.compile(r"^(?:\[|(?:notes?|sources?|footnotes?|definitions?|caveats?|warnings?|methodology)\b)", re.I)


def _simple_run(para, ns):
    # Explicit, horizontal Arial runs have portable metrics available in the layout checker.
    runs = para.findall("a:r", ns)
    if len(runs) != 1 or para.find("a:br", ns) is not None:
        return None
    style = runs[0].find("a:rPr", ns)
    face = style.find("a:latin", ns) if style is not None else None
    if (face is None or face.get("typeface", "").casefold() != "arial" or not style.get("sz")
            or set(style.attrib) - {"sz", "b", "lang", "dirty"}):
        return None
    return (runs[0].findtext("a:t", "", ns), float(style.get("sz")) / 100,
            style.get("b") in {"1", "true"})


def _width(text, size, bold, advances):
    widths = advances[int(bold)]
    if any(not 32 <= ord(ch) <= 126 and ch not in "×−–’" for ch in text):
        return None
    # Reserve an em for supported punctuation outside ASCII and 5% for native variations.
    units = sum(widths[ord(ch)-32] if 32 <= ord(ch) <= 126 else 1000 for ch in text)
    return units * size * 1.05 / 1000


def _column_widths(rows, count, ns, advances):
    minimum = [0.] * count
    for row in rows:
        cells = row.findall("a:tc", ns)
        if len(cells) != count:
            return None
        for i, cell in enumerate(cells):
            paragraphs = cell.findall("a:txBody/a:p", ns)
            body = cell.find("a:txBody/a:bodyPr", ns)
            if len(paragraphs) != 1 or body is None or body.get("vert", "horz") != "horz":
                return None
            run = _simple_run(paragraphs[0], ns)
            measured = _width(*run, advances) if run else None
            if measured is None:
                return None
            props = cell.find("a:tcPr", ns)
            margins = props.attrib if props is not None else {}
            padding = sum(float(margins.get(k, 91440)) / _PT for k in ("marL", "marR"))
            minimum[i] = max(minimum[i], measured + padding)
    return minimum


def _support_pair(objects, table, height, ns):
    candidates = []
    for obj in sorted(objects, key=lambda o: o.box.y):
        if (obj.kind != "sp" or not obj.has_text or obj.box.y < table.box.bottom
                or obj.box.y >= height * .83 or abs(obj.box.x - table.box.x) > 9 * _PT):
            continue
        paras = obj.element.findall("p:txBody/a:p", ns)
        if len(paras) != 1:
            continue
        run = _simple_run(paras[0], ns)
        props = obj.element.find("p:nvSpPr/p:cNvPr", ns)
        name = props.get("name", "") if props is not None else ""
        if (not run or not run[0].strip() or _QUALIFICATION.match(run[0].strip())
                or re.search(r"caption|footnote|source|warning|data issue|footer|note", name, re.I)):
            continue
        candidates.append((obj,run))
    for (head,h), (body,b) in zip(candidates, candidates[1:]):
        if (h[2] and not b[2] and len(h[0].split()) <= 12 and 4 <= len(b[0].split()) <= 60
                and h[1] >= b[1] and h[1] >= 14 and b[1] >= 12
                and 0 <= body.box.y - head.box.bottom <= 16 * _PT):
            return head, h, body, b
    return None


def _fits_support(text, size, bold, advances, available_width):
    # Plan a right-hand column at the same font size using complete words.
    lines = 1
    line = ""
    for word in text.split():
        trial = (line + " " + word).strip()
        needed = _width(trial, size, bold, advances)
        if needed is None:
            return None
        if needed > available_width:
            if _width(word, size, bold, advances) > available_width:
                return None
            lines += 1
            line = word
        else:
            line = trial
    return lines * size * 1.25


def table_panel_review(number, objects, width, height, ns, effective_row_height,
                       arial_advances=None, allow_full_width=False):
    """Suggest a two-column layout only where the table could fit at its current type size."""
    findings = []
    metrics = [
        obj for obj in objects if obj.kind == "sp" and obj.has_text
        and _NUMBER.fullmatch("".join(t.text or "" for t in obj.element.findall(".//a:t", ns)).strip())
    ]
    for obj in objects:
        table = obj.element.find(".//a:tbl", ns)
        if table is None or obj.box.width < width * 0.80:
            continue
        rows = table.findall("a:tr", ns)
        columns = [int(col.get("w", "0")) for col in table.findall("a:tblGrid/a:gridCol", ns)]
        if len(rows) < 2 or not 2 <= len(columns) <= 6:
            continue
        if any(cell.get("gridSpan", "1") != "1" or cell.get("rowSpan", "1") != "1"
               for row in rows for cell in row.findall("a:tc", ns)):
            continue
        # Measure the original text at narrower column widths, allowing a wrapped header.
        compact_columns = [col * 0.65 for col in columns]
        compact_height = sum(effective_row_height(row, compact_columns) for row in rows)
        if obj.box.y + compact_height > height * 0.80:
            continue
        if (arial_advances and not allow_full_width
                and sum(o.kind == "graphicFrame" for o in objects) == 1):
            support = _support_pair(objects, obj, height, ns)
            if support:
                minimum = _column_widths(rows, len(columns), ns, arial_advances)
                left = (obj.box.width / _PT - 18) * 2 / 3
                right = left / 2
                head, h, body, b = support
                rh = _fits_support(*h, arial_advances, right - 14.4)
                rb = _fits_support(*b, arial_advances, right - 14.4)
                if (minimum and sum(minimum) <= left and rh is not None and rb is not None
                        and rh + rb + 18 <= (height * .83 - obj.box.y) / _PT):
                    findings.append({
                        "kind": "compact_table_with_separate_section_below", "slide": number,
                        "table_id": obj.object_id, "heading_id": head.object_id, "text_id": body.object_id,
                        "measured_column_widths_pt": [round(w, 1) for w in minimum],
                        "required_table_width_pt": round(sum(minimum), 1),
                        "available_left_width_pt": round(left, 1), "available_right_width_pt": round(right, 1),
                        "review": "The table fits on the left at its current type size. "
                                  "Put the separately headed supporting section on the right.",
                    })
        below = [metric for metric in metrics
                 if obj.box.bottom <= metric.box.y and metric.box.bottom <= height * 0.84]
        aligned = set()
        for left, right in combinations(sorted(below, key=lambda item: item.box.x), 2):
            if (right.box.x - left.box.x >= width * 0.18 and right.box.x >= left.box.right
                    and abs(left.box.y - right.box.y) <= height * 0.02):
                aligned.update((left.object_id, right.object_id))
        if aligned:
            findings.append({
                "kind": "full_width_table_with_metric_row",
                "slide": number, "table_id": obj.object_id, "metric_ids": sorted(aligned),
                "review": "Try the table on the left at the same type size. "
                          "Group related measures and stack the supporting topics on the right. "
                          "Keep a full-width table when the brief, template or legibility requires it.",
            })
    return findings
