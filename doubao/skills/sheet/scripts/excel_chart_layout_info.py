#!/usr/bin/env python3
"""Read worksheet dimensions, merged ranges, and native chart layout data.

Reads OOXML directly and returns JSON. Pixel rectangles are estimates based on
worksheet dimensions and EMU offsets. The source workbook is opened read-only.
"""

import argparse
import json
import posixpath
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET
from xml.parsers import expat

EMU_PER_PIXEL = 9525.0
DEFAULT_COLUMN_WIDTH_PIXELS = 64.0
DEFAULT_ROW_HEIGHT_PIXELS = 20.0
MAX_ARCHIVE_MEMBERS = 4096
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
NS = {
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
}


class ChartReadError(RuntimeError):
    """The workbook cannot be inspected as an OOXML Excel package."""


class _PrologDone(Exception):
    """Internal sentinel stopping expat once the root start tag is reached."""


def validate_archive_limits(
    archive: zipfile.ZipFile,
    *,
    max_members: Optional[int] = None,
    max_member_bytes: Optional[int] = None,
    max_total_bytes: Optional[int] = None,
) -> None:
    """Reject ZIP archives exceeding member-count or uncompressed-size caps."""
    member_limit = MAX_ARCHIVE_MEMBERS if max_members is None else max_members
    part_limit = MAX_MEMBER_BYTES if max_member_bytes is None else max_member_bytes
    total_limit = (
        MAX_TOTAL_UNCOMPRESSED_BYTES if max_total_bytes is None else max_total_bytes
    )
    infos = archive.infolist()
    if len(infos) > member_limit:
        raise ChartReadError(
            "xlsx 归档成员数超过上限（{} > {}）".format(len(infos), member_limit)
        )
    total_size = 0
    for info in infos:
        if info.file_size > part_limit:
            raise ChartReadError("xlsx 成员超过大小上限：{}".format(info.filename))
        total_size += info.file_size
        if total_size > total_limit:
            raise ChartReadError("xlsx 归档解压总大小超过上限")


def read_archive_member(
    archive: zipfile.ZipFile,
    part: str,
    *,
    max_bytes: Optional[int] = None,
    max_total_bytes: Optional[int] = None,
    budget: Optional[List[int]] = None,
) -> bytes:
    """Read one ZIP member with bounded decompression and cumulative size guard."""
    part_limit = MAX_MEMBER_BYTES if max_bytes is None else max_bytes
    total_limit = (
        MAX_TOTAL_UNCOMPRESSED_BYTES if max_total_bytes is None else max_total_bytes
    )
    info = archive.getinfo(part)
    if info.file_size > part_limit:
        raise ChartReadError("xlsx 成员超过大小上限：{}".format(part))
    remaining = total_limit - budget[0] if budget is not None else total_limit
    limit = min(part_limit, max(0, remaining))
    with archive.open(info, "r") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > part_limit:
        raise ChartReadError("xlsx 成员解压后超过大小上限：{}".format(part))
    if budget is not None:
        if budget[0] + len(raw) > total_limit:
            raise ChartReadError("xlsx 累计解压体积超过上限")
        budget[0] += len(raw)
    elif len(raw) > total_limit:
        raise ChartReadError("xlsx 累计解压体积超过上限")
    return raw


def _reject_xml_doctype(raw: bytes, part: str) -> None:
    parser = expat.ParserCreate()

    def on_doctype(*_args) -> None:
        raise ChartReadError("xlsx XML 不允许包含 DTD：{}".format(part))

    def on_start(_name, _attrs) -> None:
        raise _PrologDone()

    parser.StartDoctypeDeclHandler = on_doctype
    parser.StartElementHandler = on_start
    chunk_size = 4096
    try:
        for offset in range(0, len(raw), chunk_size):
            chunk = raw[offset : offset + chunk_size]
            parser.Parse(chunk, offset + chunk_size >= len(raw))
    except _PrologDone:
        return
    except expat.ExpatError as error:
        raise ET.ParseError(str(error)) from error


def parse_xml_bytes(raw: bytes, part: str = "<xml>") -> ET.Element:
    """Parse XML bytes after rejecting any DTD declaration in the prolog."""
    _reject_xml_doctype(raw, part)
    return ET.fromstring(raw)


def read_archive_xml(
    archive: zipfile.ZipFile,
    part: str,
    *,
    max_bytes: Optional[int] = None,
    max_total_bytes: Optional[int] = None,
    budget: Optional[List[int]] = None,
) -> ET.Element:
    """Read and parse one XML member from a ZIP archive with size and DTD checks."""
    raw = read_archive_member(
        archive,
        part,
        max_bytes=max_bytes,
        max_total_bytes=max_total_bytes,
        budget=budget,
    )
    return parse_xml_bytes(raw, part)


class _ColumnWidthMap(dict):
    """Dict of explicit column widths backed by fallback ranges for wide <col> spans."""

    def __init__(self, mapping: Dict[int, float], ranges: List[Tuple[int, int, float]]):
        super().__init__(mapping)
        self._ranges = ranges

    def get(self, key, default=None):
        if key in self:
            return self[key]
        if isinstance(key, int):
            for first, last, width in reversed(self._ranges):
                if first <= key <= last:
                    return width
        return default


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _normalise_part(base_part: str, target: str) -> str:
    if target.startswith("/"):
        return posixpath.normpath(target).lstrip("/")
    return posixpath.normpath(
        posixpath.join(posixpath.dirname(base_part), target)
    ).lstrip("/")


def _relationship_targets(
    archive: zipfile.ZipFile,
    owner_part: str,
    member_set: Optional[set] = None,
    budget: Optional[List[int]] = None,
) -> Dict[str, str]:
    rel_part = posixpath.join(
        posixpath.dirname(owner_part), "_rels", posixpath.basename(owner_part) + ".rels"
    )
    if (member_set is not None and rel_part not in member_set) or (
        member_set is None and rel_part not in archive.NameToInfo
    ):
        return {}
    root = read_archive_xml(archive, rel_part, budget=budget)
    targets = {}
    for relationship in root.findall("rel:Relationship", NS):
        relationship_id = relationship.get("Id")
        target = relationship.get("Target")
        if relationship_id and target and relationship.get("TargetMode") != "External":
            targets[relationship_id] = _normalise_part(owner_part, target)
    return targets


def _workbook_sheets(
    archive: zipfile.ZipFile,
    member_set: Optional[set] = None,
    workbook_root: Optional[ET.Element] = None,
    budget: Optional[List[int]] = None,
) -> List[Tuple[str, str]]:
    workbook_part = "xl/workbook.xml"
    if (member_set is not None and workbook_part not in member_set) or (
        member_set is None and workbook_part not in archive.NameToInfo
    ):
        raise ChartReadError("xlsx 缺少 xl/workbook.xml")
    workbook = (
        workbook_root
        if workbook_root is not None
        else read_archive_xml(archive, workbook_part, budget=budget)
    )
    targets = _relationship_targets(
        archive, workbook_part, member_set=member_set, budget=budget
    )
    sheets = []
    for sheet in workbook.findall("s:sheets/s:sheet", NS):
        relationship_id = sheet.get("{%s}id" % NS["r"])
        target = targets.get(relationship_id or "")
        if target:
            sheets.append((sheet.get("name") or target, target))
    return sheets


def _column_width_pixels(width: Optional[str]) -> float:
    try:
        return max(1.0, float(width) * 7.0 + 5.0)
    except (TypeError, ValueError):
        return DEFAULT_COLUMN_WIDTH_PIXELS


def _apply_column_range(
    ranges: List[Tuple[int, int, float]],
    first: int,
    last: int,
    width: float,
    default_column: float,
) -> List[Tuple[int, int, float]]:
    updated: List[Tuple[int, int, float]] = []
    for start, end, existing in ranges:
        if end < first or start > last:
            updated.append((start, end, existing))
        else:
            if start < first:
                updated.append((start, first - 1, existing))
            if end > last:
                updated.append((last + 1, end, existing))
    if width != default_column:
        updated.append((first, last, width))
    updated.sort()
    merged: List[Tuple[int, int, float]] = []
    for start, end, value in updated:
        if merged and merged[-1][1] + 1 == start and merged[-1][2] == value:
            merged[-1] = (merged[-1][0], end, value)
        else:
            merged.append((start, end, value))
    return merged


def _sheet_layout(
    sheet_root: ET.Element,
) -> Tuple[Dict[int, float], Dict[int, float], float, float]:
    columns: Dict[int, float] = {}
    rows: Dict[int, float] = {}
    defaults = sheet_root.find("s:sheetFormatPr", NS)
    default_column = (
        _column_width_pixels(defaults.get("defaultColWidth"))
        if defaults is not None
        else DEFAULT_COLUMN_WIDTH_PIXELS
    )
    default_row = (
        float(defaults.get("defaultRowHeight", "15")) * 96.0 / 72.0
        if defaults is not None
        else DEFAULT_ROW_HEIGHT_PIXELS
    )
    if defaults is not None and defaults.get("zeroHeight") in ("1", "true"):
        default_row = 0.0
    col_ranges: List[Tuple[int, int, float]] = []
    for col in sheet_root.findall("s:cols/s:col", NS):
        try:
            first = int(col.get("min", "0")) - 1
            last = min(int(col.get("max", "0")) - 1, 16383)
        except ValueError:
            continue
        if first < 0 or last < first:
            continue
        if col.get("hidden") in ("1", "true"):
            width = 0.0
        elif col.get("width") is None:
            width = default_column
        else:
            width = _column_width_pixels(col.get("width"))
        col_ranges = _apply_column_range(
            col_ranges, first, last, width, default_column
        )
    for start, end, width in col_ranges:
        materialize_end = (
            min(end, max(start + 255, 511)) if end - start >= 512 else end
        )
        for index in range(start, materialize_end + 1):
            columns[index] = width
    if col_ranges:
        columns = _ColumnWidthMap(columns, col_ranges)
    for row in sheet_root.findall("s:sheetData/s:row", NS):
        try:
            row_index = int(row.get("r", "0")) - 1
        except ValueError:
            continue
        if row_index >= 0 and row.get("hidden") in ("1", "true"):
            rows[row_index] = 0.0
        elif row_index >= 0 and row.get("ht") is not None:
            try:
                rows[row_index] = max(1.0, float(row.get("ht")) * 96.0 / 72.0)
            except ValueError:
                pass
    return columns, rows, default_column, default_row


def _grid_position(
    index: int, offset_emu: int, dimensions: Dict[int, float], default: float
) -> float:
    count = max(0, index)
    if count == 0:
        return offset_emu / EMU_PER_PIXEL
    if isinstance(dimensions, _ColumnWidthMap):
        total = count * default
        for start, end, width in dimensions._ranges:
            if start >= count:
                break
            lo = max(0, start)
            hi = min(end, count - 1)
            if hi >= lo:
                total += (hi - lo + 1) * (width - default)
        return total + offset_emu / EMU_PER_PIXEL
    if len(dimensions) < count:
        total = count * default + sum(
            width - default for item, width in dimensions.items() if 0 <= item < count
        )
        return total + offset_emu / EMU_PER_PIXEL
    return (
        sum(dimensions.get(item, default) for item in range(count))
        + offset_emu / EMU_PER_PIXEL
    )


def _anchor_number(node: Optional[ET.Element], name: str) -> int:
    if node is None:
        return 0
    child = node.find("xdr:" + name, NS)
    try:
        return int(child.text) if child is not None and child.text is not None else 0
    except ValueError:
        return 0


def _anchor_rect(
    anchor: ET.Element,
    columns: Dict[int, float],
    rows: Dict[int, float],
    default_column: float = DEFAULT_COLUMN_WIDTH_PIXELS,
    default_row: float = DEFAULT_ROW_HEIGHT_PIXELS,
) -> Optional[Dict[str, float]]:
    kind = _local_name(anchor.tag)
    if kind == "absoluteAnchor":
        pos, ext = anchor.find("xdr:pos", NS), anchor.find("xdr:ext", NS)
        if pos is None or ext is None:
            return None
        try:
            left, top = (
                float(pos.get("x", "0")) / EMU_PER_PIXEL,
                float(pos.get("y", "0")) / EMU_PER_PIXEL,
            )
            width, height = (
                float(ext.get("cx", "0")) / EMU_PER_PIXEL,
                float(ext.get("cy", "0")) / EMU_PER_PIXEL,
            )
        except ValueError:
            return None
        if width <= 0 or height <= 0:
            return None
        return {"left": left, "top": top, "right": left + width, "bottom": top + height}
    start = anchor.find("xdr:from", NS)
    if start is None:
        return None
    left = _grid_position(
        _anchor_number(start, "col"),
        _anchor_number(start, "colOff"),
        columns,
        default_column,
    )
    top = _grid_position(
        _anchor_number(start, "row"), _anchor_number(start, "rowOff"), rows, default_row
    )
    if kind == "oneCellAnchor":
        ext = anchor.find("xdr:ext", NS)
        if ext is None:
            return None
        try:
            width = float(ext.get("cx", "0")) / EMU_PER_PIXEL
            height = float(ext.get("cy", "0")) / EMU_PER_PIXEL
        except ValueError:
            return None
        if width <= 0 or height <= 0:
            return None
        return {"left": left, "top": top, "right": left + width, "bottom": top + height}
    if kind == "twoCellAnchor":
        end = anchor.find("xdr:to", NS)
        if end is None:
            return None
        right = _grid_position(
            _anchor_number(end, "col"),
            _anchor_number(end, "colOff"),
            columns,
            default_column,
        )
        bottom = _grid_position(
            _anchor_number(end, "row"), _anchor_number(end, "rowOff"), rows, default_row
        )
        if right <= left or bottom <= top:
            return None
        return {"left": left, "top": top, "right": right, "bottom": bottom}
    return None


def _all_text(element: Optional[ET.Element]) -> str:
    if element is None:
        return ""
    return "".join(text for text in element.itertext() if text).strip()


def _title_text(element: Optional[ET.Element]) -> str:
    if element is None:
        return ""
    rich = element.find("c:tx/c:rich", NS)
    if rich is not None:
        return "".join(node.text or "" for node in rich.findall(".//a:t", NS)).strip()
    str_ref = element.find("c:tx/c:strRef", NS)
    if str_ref is not None:
        cache = str_ref.find("c:strCache", NS)
        if cache is None:
            return ""
        points = cache.findall("c:pt", NS)
        return "".join(
            pt.findtext("c:v", default="", namespaces=NS) for pt in points
        ).strip()
    literal = element.find("c:tx/c:v", NS)
    if literal is not None:
        return (literal.text or "").strip()
    return _all_text(element)


def _ooxml_bool(node: Optional[ET.Element], default: bool = True) -> bool:
    if node is None:
        return False
    val = node.get("val")
    if val is None:
        return default
    return val.lower() not in ("0", "false")


def _dlbl_group_visible(node: ET.Element) -> bool:
    if _ooxml_bool(node.find("c:delete", NS)):
        return False
    flags = (
        "c:showVal",
        "c:showPercent",
        "c:showCatName",
        "c:showSerName",
        "c:showBubbleSize",
        "c:showLegendKey",
    )
    present = [node.find(tag, NS) for tag in flags]
    explicit = [child for child in present if child is not None]
    if explicit:
        return any(_ooxml_bool(child) for child in explicit)
    return True


def _has_visible_data_labels(root: ET.Element) -> bool:
    for group in root.findall(".//c:dLbls", NS):
        if _dlbl_group_visible(group):
            return True
        if any(_dlbl_group_visible(point) for point in group.findall("c:dLbl", NS)):
            return True
    return False


def _binding_reference(formula):
    """Only local, bounded, one-dimensional A1 references prove point counts."""
    if not isinstance(formula, str) or "!" not in formula:
        return None
    sheet, cells = formula.rsplit("!", 1)
    if sheet.startswith("'") and sheet.endswith("'"):
        sheet = sheet[1:-1].replace("''", "'")
    elif not re.fullmatch(r"[^'\s]+", sheet):
        return None
    if not sheet or any(c in sheet for c in "[]:!"):
        return None
    match = re.fullmatch(
        r"\$?([A-Za-z]+)\$?([1-9][0-9]*)(?::\$?([A-Za-z]+)\$?([1-9][0-9]*))?", cells
    )
    if not match:
        return None

    def col(text):
        result = 0
        for char in text.upper():
            result = result * 26 + ord(char) - 64
        return result

    left, top = col(match[1]), int(match[2])
    right, bottom = col(match[3] or match[1]), int(match[4] or match[2])
    if not (left <= right <= 16384 and top <= bottom <= 1048576) or (
        left != right and top != bottom
    ):
        return None
    return sheet, (left, top, right, bottom)


def _series_bindings(item):
    bindings = {}
    for name in ("cat", "val", "xVal", "yVal", "bubbleSize"):
        node = item.find("c:" + name, NS)
        if node is None:
            continue
        formulas = node.findall(".//c:f", NS)
        formula = formulas[0].text if len(formulas) == 1 else None
        parsed = _binding_reference(formula)
        count = None
        if parsed:
            _, (left, top, right, bottom) = parsed
            count = max(right - left, bottom - top) + 1
        bindings[name] = {"formula": formula, "count": count}
    return bindings


def _binding_summary(bindings):
    # XY charts expose x as categories and y as values for count expectations.
    category = bindings.get("cat", bindings.get("xVal", {}))
    value = bindings.get("val", bindings.get("yVal", {}))
    return {
        "category_ref": category.get("formula"),
        "value_ref": value.get("formula"),
        "category_count": category.get("count"),
        "value_count": value.get("count"),
        "point_count": value.get("count"),
    }


def _format_kind(code):
    # Ignore quoted/escaped percent literals, color and conditional sections.
    code = re.sub(r'"[^"]*"|\\.|\[[^]]*\]|_.|\*.', '', code)
    if '%' in code:
        return "percent"
    if re.search(r'[0#?]', code) and not re.search(r'[ymdhs]', code, re.I):
        return "number"
    return None


def _binding_formats(
    archive,
    charts,
    *,
    member_set: Optional[set] = None,
    workbook_sheets: Optional[List[Tuple[str, str]]] = None,
    sheet_roots: Optional[Dict[str, ET.Element]] = None,
    budget: Optional[List[int]] = None,
):
    """Read explicit source-cell formats once per referenced sheet, without loading grids."""
    from openpyxl.styles.numbers import BUILTIN_FORMATS
    from openpyxl.utils.cell import coordinate_to_tuple

    names = member_set if member_set is not None else set(archive.NameToInfo)
    styles = (
        read_archive_xml(archive, "xl/styles.xml", budget=budget)
        if "xl/styles.xml" in names
        else ET.Element("styles")
    )
    codes = dict(BUILTIN_FORMATS)
    for node in styles.findall("s:numFmts/s:numFmt", NS):
        try:
            fmt_id = int(node.get("numFmtId"))
        except (TypeError, ValueError):
            continue
        codes[fmt_id] = node.get("formatCode", "")
    kinds = []
    for node in styles.findall("s:cellXfs/s:xf", NS):
        try:
            fmt_id = int(node.get("numFmtId", "0"))
        except (TypeError, ValueError):
            fmt_id = 0
        kinds.append(_format_kind(codes.get(fmt_id, "")))
    requests = {}
    wb_sheets = (
        workbook_sheets
        if workbook_sheets is not None
        else _workbook_sheets(archive, member_set=names, budget=budget)
    )
    sheets = {name.casefold(): part for name, part in wb_sheets}
    for chart in charts:
        for series in chart["series"]:
            for binding in series["bindings"].values():
                parsed = _binding_reference(binding["formula"])
                sheet_key = parsed[0].casefold() if parsed else None
                if parsed and sheet_key not in sheets:
                    binding["count"] = None
                if parsed and sheet_key in sheets:
                    binding["format_kinds"] = []
                    requests.setdefault(sheet_key, []).append((parsed[1], binding))
            series.update(_binding_summary(series["bindings"]))
    for name, ranges in requests.items():
        part = sheets[name]
        if part not in names:
            continue
        if sheet_roots is not None:
            root = sheet_roots.get(part)
            if root is None:
                root = read_archive_xml(archive, part, budget=budget)
                sheet_roots[part] = root
        else:
            root = read_archive_xml(archive, part, budget=budget)
        for cell in root.findall("s:sheetData/s:row/s:c", NS):
            if cell.get("t", "n") != "n" or cell.find("s:v", NS) is None:
                continue
            ref = cell.get("r")
            if not ref:
                continue
            try:
                style = int(cell.get("s", "0"))
            except (TypeError, ValueError):
                style = 0
            kind = kinds[style] if 0 <= style < len(kinds) else None
            if kind is None:
                continue
            try:
                row, column = coordinate_to_tuple(ref)
            except ValueError:
                continue
            for (left, top, right, bottom), binding in ranges:
                if (
                    left <= column <= right
                    and top <= row <= bottom
                    and kind not in binding["format_kinds"]
                ):
                    binding["format_kinds"].append(kind)


def _chart_series_title(item):
    """Read a literal or cached series title while preserving its reference."""
    title_node = item.find("c:tx", NS)
    if title_node is None:
        return "", None
    reference = title_node.find("c:strRef/c:f", NS)
    if reference is None:
        return title_node.findtext("c:v", default="", namespaces=NS), None
    cache = title_node.find("c:strRef/c:strCache", NS)
    if cache is None:
        return "", reference.text
    points = cache.findall("c:pt", NS)
    count = cache.find("c:ptCount", NS)
    if (
        len(points) == 1
        and points[0].get("idx") == "0"
        and (count is None or count.get("val") == "1")
    ):
        return points[0].findtext("c:v", default="", namespaces=NS), reference.text
    return "", reference.text


def _chart_metadata(chart_part: str, raw_xml: bytes) -> Dict[str, Any]:
    root = parse_xml_bytes(raw_xml, chart_part)
    plot_area = root.find("c:chart/c:plotArea", NS)
    chart_types: List[str] = []
    axis_groups: List[Dict[str, Any]] = []
    series: List[Dict[str, Any]] = []
    children = list(plot_area) if plot_area is not None else []
    for child in children:
        child_name = _local_name(child.tag)
        if not child_name.endswith("Chart"):
            continue
        chart_types.append(child_name)
        axis_groups.append(
            {
                "type": child_name,
                "axis_ids": [axis.get("val") for axis in child.findall("c:axId", NS)],
            }
        )
        for item in child.findall("c:ser", NS):
            title, title_ref = _chart_series_title(item)
            formulas = [formula.text or "" for formula in item.findall(".//c:f", NS)]
            bindings = _series_bindings(item)
            series.append(
                {
                    "title": title,
                    "title_ref": title_ref,
                    "formulas": formulas,
                    "chart_type": child_name,
                    "axis_ids": axis_groups[-1]["axis_ids"],
                    "group_index": len(axis_groups) - 1,
                    "bindings": bindings,
                    **_binding_summary(bindings),
                }
            )
    axes = []
    for axis_name in ("catAx", "dateAx", "valAx", "serAx"):
        for axis in root.findall(".//c:" + axis_name, NS):
            axis_id = axis.find("c:axId", NS)
            cross_axis = axis.find("c:crossAx", NS)
            axes.append(
                {
                    "type": axis_name,
                    "title": _title_text(axis.find("c:title", NS)),
                    "id": axis_id.get("val") if axis_id is not None else None,
                    "cross_axis": (
                        cross_axis.get("val") if cross_axis is not None else None
                    ),
                }
            )
    return {
        "chart_part": chart_part,
        "title": _title_text(root.find("c:chart/c:title", NS)),
        "chart_types": chart_types,
        "axis_groups": axis_groups,
        "series": series,
        "series_count": len(series),
        "axes": axes,
        "has_data_labels": _has_visible_data_labels(root),
    }


def _read_shared_strings(
    archive,
    member_set: Optional[set] = None,
    budget: Optional[List[int]] = None,
):
    """Read the workbook shared-string table only when a title needs it."""
    names = member_set if member_set is not None else set(archive.NameToInfo)
    if "xl/_rels/workbook.xml.rels" in names:
        rels = read_archive_xml(archive, "xl/_rels/workbook.xml.rels", budget=budget)
        targets = [
            node.get("Target")
            for node in rels.findall("rel:Relationship", NS)
            if node.get("Type", "").endswith("/sharedStrings")
        ]
    else:
        targets = []
    part = (
        _normalise_part("xl/workbook.xml", targets[0])
        if targets
        else "xl/sharedStrings.xml"
    )
    if part not in names:
        return []
    return [
        "".join(
            node.text or ""
            for node in item.findall("s:t", NS) + item.findall("s:r/s:t", NS)
        )
        for item in read_archive_xml(archive, part, budget=budget).findall("s:si", NS)
    ]


def _series_title_cell(
    cell,
    archive,
    shared_strings,
    member_set: Optional[set] = None,
    budget: Optional[List[int]] = None,
):
    """Decode one title cell and carry the lazy shared-string cache forward."""
    if cell is None:
        return "", shared_strings
    kind = cell.get("t", "n")
    value = cell.find("s:v", NS)
    if kind == "inlineStr":
        return (
            "".join(
                node.text or ""
                for node in cell.findall("s:is/s:t", NS)
                + cell.findall("s:is/s:r/s:t", NS)
            ),
            shared_strings,
        )
    if kind == "s" and value is not None:
        if shared_strings is None:
            shared_strings = _read_shared_strings(
                archive, member_set=member_set, budget=budget
            )
        try:
            index = int(value.text)
            if index < 0 or index >= len(shared_strings):
                return None, shared_strings
            return shared_strings[index], shared_strings
        except (TypeError, ValueError):
            return None, shared_strings
    if kind in ("n", "str", "b", "d") and value is not None and value.text is not None:
        return value.text, shared_strings
    if cell.find("s:f", NS) is not None or kind == "e":
        return None, shared_strings
    return "", shared_strings


def _resolve_series_titles(
    archive,
    charts,
    *,
    member_set: Optional[set] = None,
    workbook_sheets: Optional[List[Tuple[str, str]]] = None,
    sheet_roots: Optional[Dict[str, ET.Element]] = None,
    budget: Optional[List[int]] = None,
):
    """Resolve local single-cell labels, using chart caches for unavailable values."""
    from openpyxl.utils.cell import get_column_letter

    names = member_set if member_set is not None else set(archive.NameToInfo)
    wb_sheets = (
        workbook_sheets
        if workbook_sheets is not None
        else _workbook_sheets(archive, member_set=names, budget=budget)
    )
    sheets = {name.casefold(): part for name, part in wb_sheets}
    requests = {}
    for chart in charts:
        for series in chart["series"]:
            parsed = _binding_reference(series["title_ref"])
            if parsed is None:
                continue
            sheet, (left, top, right, bottom) = parsed
            sheet_key = sheet.casefold()
            if sheet_key in sheets and left == right and top == bottom:
                address = get_column_letter(left) + str(top)
                requests.setdefault(sheets[sheet_key], {}).setdefault(address, []).append(
                    series
                )

    shared_strings = None
    for part, addresses in requests.items():
        if part not in names:
            continue
        if sheet_roots is not None:
            root = sheet_roots.get(part)
            if root is None:
                root = read_archive_xml(archive, part, budget=budget)
                sheet_roots[part] = root
        else:
            root = read_archive_xml(archive, part, budget=budget)
        cells = {
            cell.get("r"): cell
            for cell in root.findall("s:sheetData/s:row/s:c", NS)
            if cell.get("r") in addresses
        }
        for address, series_items in addresses.items():
            text, shared_strings = _series_title_cell(
                cells.get(address),
                archive,
                shared_strings,
                member_set=names,
                budget=budget,
            )
            if text is None:
                continue
            for series in series_items:
                series["title"] = text


def read_layout_info(path: str) -> Dict[str, Any]:
    """Read worksheet geometry and chart metadata from an XLSX package."""
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise ChartReadError("xlsx 文件不存在：{}".format(source))
    try:
        archive = zipfile.ZipFile(str(source))
    except zipfile.BadZipFile as error:
        raise ChartReadError("不是有效的 xlsx 容器：{}".format(source.name)) from error
    with archive:
        validate_archive_limits(archive)
        budget = [0]
        member_set = set(archive.NameToInfo)
        if "xl/workbook.xml" not in member_set:
            raise ChartReadError("xlsx 缺少 xl/workbook.xml")
        workbook_root = read_archive_xml(archive, "xl/workbook.xml", budget=budget)
        wb_sheets = _workbook_sheets(
            archive,
            member_set=member_set,
            workbook_root=workbook_root,
            budget=budget,
        )
        sheet_roots: Dict[str, ET.Element] = {}
        chart_parts = sorted(
            item
            for item in member_set
            if re.fullmatch(r"xl/charts/chart\d+\.xml", item)
        )
        charts = [
            _chart_metadata(part, read_archive_member(archive, part, budget=budget))
            for part in chart_parts
        ]
        _resolve_series_titles(
            archive,
            charts,
            member_set=member_set,
            workbook_sheets=wb_sheets,
            sheet_roots=sheet_roots,
            budget=budget,
        )
        _binding_formats(
            archive,
            charts,
            member_set=member_set,
            workbook_sheets=wb_sheets,
            sheet_roots=sheet_roots,
            budget=budget,
        )
        anchors: List[Dict[str, Any]] = []
        sheet_order = [
            sheet.get("name") for sheet in workbook_root.findall("s:sheets/s:sheet", NS)
        ]
        visible_sheets = [
            sheet.get("name")
            for sheet in workbook_root.findall("s:sheets/s:sheet", NS)
            if sheet.get("state", "visible") == "visible"
        ]
        image_count = 0
        sheet_layouts = {}
        for sheet_name, sheet_part in wb_sheets:
            if sheet_part not in member_set:
                continue
            sheet_root = sheet_roots.get(sheet_part)
            if sheet_root is None:
                sheet_root = read_archive_xml(archive, sheet_part, budget=budget)
            columns, rows, default_column, default_row = _sheet_layout(sheet_root)
            column_ranges = (
                [
                    {"start": start, "end": end, "width_px": width}
                    for start, end, width in columns._ranges
                ]
                if isinstance(columns, _ColumnWidthMap)
                else []
            )
            sheet_layouts[sheet_name] = {
                "index_base": 0,
                "default_column_width_px": default_column,
                "default_row_height_px": default_row,
                "column_widths_px": columns,
                "column_width_ranges_px": column_ranges,
                "row_heights_px": rows,
                "merged_ranges": [
                    node.get("ref")
                    for node in sheet_root.findall("s:mergeCells/s:mergeCell", NS)
                ],
            }
            sheet_relationships = _relationship_targets(
                archive, sheet_part, member_set=member_set, budget=budget
            )
            drawing = sheet_root.find("s:drawing", NS)
            drawing_id = (
                drawing.get("{%s}id" % NS["r"]) if drawing is not None else None
            )
            drawing_part = sheet_relationships.get(drawing_id or "")
            if not drawing_part or drawing_part not in member_set:
                continue
            drawing_relationships = _relationship_targets(
                archive, drawing_part, member_set=member_set, budget=budget
            )
            drawing_root = read_archive_xml(archive, drawing_part, budget=budget)
            for anchor_index, anchor in enumerate(drawing_root):
                anchor_type = _local_name(anchor.tag)
                if anchor_type not in (
                    "oneCellAnchor",
                    "twoCellAnchor",
                    "absoluteAnchor",
                ):
                    continue
                picture = anchor.find(".//xdr:pic", NS)
                if picture is not None:
                    image_count += 1
                chart_nodes = anchor.findall(".//c:chart", NS)
                if not chart_nodes:
                    continue
                start = anchor.find("xdr:from", NS)
                marker = None
                if start is not None:
                    marker = {
                        name: _anchor_number(start, name)
                        for name in ("col", "colOff", "row", "rowOff")
                    }
                rect_px = _anchor_rect(
                    anchor, columns, rows, default_column, default_row
                )
                for chart in chart_nodes:
                    chart_id = chart.get("{%s}id" % NS["r"])
                    chart_part = drawing_relationships.get(chart_id or "")
                    if not chart_part:
                        continue
                    anchors.append(
                        {
                            "chart_part": chart_part,
                            "drawing_part": drawing_part,
                            "anchor_index": anchor_index,
                            "sheet": sheet_name,
                            "anchor_type": anchor_type,
                            "start_row": marker["row"] if marker is not None else None,
                            "from_marker": marker,
                            "rect_px": rect_px,
                        }
                    )
    return {
        "source_file": source.name,
        "chart_count": len(charts),
        "floating_image_count": image_count,
        "sheet_order": sheet_order,
        "visible_sheets": visible_sheets,
        "sheet_layouts": sheet_layouts,
        "chart_sheets": [
            name for name in sheet_order if any(a["sheet"] == name for a in anchors)
        ],
        "charts": charts,
        "anchors": anchors,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", help="读取布局信息的 .xlsx 文件")
    args = parser.parse_args(argv)
    try:
        report = read_layout_info(args.xlsx)
    except (
        ChartReadError,
        OSError,
        ValueError,
        KeyError,
        ET.ParseError,
        zipfile.BadZipFile,
    ) as error:
        print(
            json.dumps(
                {"status": "error", "error": str(error)}, ensure_ascii=False, indent=2
            )
        )
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
