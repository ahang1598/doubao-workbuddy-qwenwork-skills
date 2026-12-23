#!/usr/bin/env python3
"""Apply sparse value/formula edits to an original xlsx, retaining its formatting.

Only for content edits with unchanged workbook geometry. The default saves a
new local file without evaluating formulas or uploading it. --read-range returns
explicitly requested calculated values from a separate copy after saving.
--publish-state and --name also import the saved original. Source files are never modified.
Repeat --changes for JSON arrays or JSONL chunks; all edits share one save.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
from bisect import bisect_right
import json
import math
import os
import re
import sys
import traceback
import warnings
import zipfile
import posixpath
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree
from xml.parsers import expat
from xml.sax.saxutils import escape

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils.cell import coordinate_to_tuple, range_boundaries

from _edit_scope import _in_scope, parse_scope
from _lo_reuse import digest_file, dumps_stdout_json, output_file, publish_output
from _xml_bytes import PatchXml
from sheet_data import check_cell_capacity, extract_span

MAX_EDITS = 200000
XSTRING_LITERAL_PREFIX_RE = re.compile(r"_(?=x[0-9A-Fa-f]{4})")
XML_INVALID_CHAR_RE = re.compile(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
UNSUPPORTED_PARTS = (
    "xl/vbaProject", "xl/activeX/", "xl/embeddings/", "xl/slicer",
    "xl/timeline", "xl/ctrlProps/", "xl/threadedComments/", "xl/persons/",
    "xl/richData/", "customXml/", "_xmlsignatures/",
)


def validate_legacy_comments(package, names):
    """只放行传统批注的VML；控件、图片形状及其它VML对象仍拒绝。"""
    for name in names:
        if not name.lower().endswith(".vml"):
            continue
        raw = package.read(name)
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise ValueError("不接受含DTD的VML")
        root = ElementTree.fromstring(raw)
        allowed = {"{urn:schemas-microsoft-com:office:office}shapelayout",
                   "{urn:schemas-microsoft-com:vml}shapetype",
                   "{urn:schemas-microsoft-com:vml}shape"}
        if any(child.tag not in allowed for child in root):
            raise ValueError("VML含非批注对象，不能保证保留：" + name)
        shapes = list(root.iter("{urn:schemas-microsoft-com:vml}shape"))
        if not shapes:
            raise ValueError("不能确认VML仅包含传统批注：" + name)
        for shape in shapes:
            clients = list(shape.iter("{urn:schemas-microsoft-com:office:excel}ClientData"))
            if len(clients) != 1 or clients[0].get("ObjectType") != "Note":
                raise ValueError("VML含非批注对象，不能保证保留：" + name)
        if any(e.tag in ("{urn:schemas-microsoft-com:vml}imagedata",
                         "{urn:schemas-microsoft-com:office:office}OLEObject") for e in root.iter()):
            raise ValueError("VML含图片或嵌入对象，不能保证保留：" + name)


def read_source(path, preserve_literal=False):
    """Reject unsupported packages and load the requested editable text view."""
    with zipfile.ZipFile(path) as package:
        names = package.namelist()
        if len(names) != len(set(names)):
            raise ValueError("源文件含重复ZIP成员，不能确定要保留的版本")
        blocked = [p for p in names if p.startswith(UNSUPPORTED_PARTS)]
        validate_legacy_comments(package, names)
    if blocked:
        raise ValueError("源文件包含本工具不能保证保留的元素：" + ", ".join(blocked[:5]))
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", UserWarning)
            if preserve_literal:
                from excel_load_workbook import load_workbook as load_literal_workbook
                wb = load_literal_workbook(path)
            else:
                with open(path, 'rb') as source:
                    wb = load_workbook(source, data_only=False, keep_links=True, rich_text=True)
    except TypeError as exc:
        if "'ref'" in str(exc) and (
            'DataTableFormula' in str(exc)
            or any('DataTableFormula' in line for line in traceback.format_tb(exc.__traceback__))
        ):
            raise ValueError('Data Table 缺少 ref，无法确定安全编辑范围；源文件未修改') from exc
        raise
    from excel_load_workbook import _BENIGN_OPENPYXL_WARNINGS
    caught = [warning for warning in caught if str(warning.message).strip() not in _BENIGN_OPENPYXL_WARNINGS]
    if caught:
        wb.close()
        raise ValueError("读取源文件产生兼容性警告，拒绝有损保存：" + str(caught[0].message))
    return wb


def special_formula_ranges(wb):
    result = {}
    for ws in wb:
        ranges = []
        for c in ws._cells.values():
            if type(c.value).__name__ in ("DataTableFormula", "ArrayFormula"):
                ref = getattr(c.value, "ref", None)
                ranges.append(range_boundaries(ref) if ref else (c.column, c.row, c.column, c.row))
        result[ws.title] = ranges
    return result


def has_distinct_rich_style(cell):
    """只有所有显式run属性均等于单元格字体时，才允许按普通内容替换。"""
    if type(cell.value).__name__ != "CellRichText":
        return False
    for run in cell.value:
        font = getattr(run, "font", None)
        if font is None:
            continue
        for key in font.__attrs__ + font.__elements__:
            value = getattr(font, key, None)
            target = "name" if key == "rFont" else key
            if value is not None and value != getattr(cell.font, target, None):
                return True
    return False


def validate_edits(wb, items, scope_items):
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_EDITS:
        raise ValueError("changes必须是1至{}项的JSON数组".format(MAX_EDITS))
    scope = parse_scope(scope_items)
    if not scope:
        raise ValueError("必须声明允许改动的--scope")
    if set(scope) - set(wb.sheetnames):
        raise ValueError("scope包含不存在的子表")
    special = special_formula_ranges(wb)
    # openpyxl derives these properties by scanning all cell coordinates. Cache
    # the original geometry once, rather than rescanning it for every edit.
    bounds = {name: (wb[name].max_row, wb[name].max_column) for name in scope}
    out, seen = [], set()
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict) or set(item) - {"sheet", "cell", "value", "formula", "extract"}:
            raise ValueError("第{}项只能包含sheet/cell及value、formula或extract".format(i))
        sheet, address = item.get("sheet"), item.get("cell")
        if not isinstance(sheet, str) or sheet not in wb.sheetnames:
            raise ValueError("第{}项子表不存在".format(i))
        if not isinstance(address, str) or not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]*", address):
            raise ValueError("第{}项cell必须是单格A1坐标".format(i))
        address = address.upper()
        row, col = coordinate_to_tuple(address)
        if row > 1048576 or col > 16384:
            raise ValueError("第{}项坐标越界".format(i))
        key = (sheet, address)
        if key in seen:
            raise ValueError("重复目标：{}!{}".format(*key))
        seen.add(key)
        if not _in_scope(scope, sheet, address):
            raise ValueError("目标超出scope：{}!{}".format(*key))
        ws = wb[sheet]
        max_row, max_col = bounds[sheet]
        if row > max_row or col > max_col:
            raise ValueError("本工具只补已有区域，不扩展布局：{}!{}".format(*key))
        if isinstance(ws[address], MergedCell):
            raise ValueError("不能写合并区从属格：{}!{}".format(*key))
        if has_distinct_rich_style(ws[address]):
            raise ValueError("目标包含不同于单元格字体的富文本run，需单独维护：{}!{}".format(*key))
        if any(c1 <= col <= c2 and r1 <= row <= r2 for c1, r1, c2, r2 in special[sheet]):
            raise ValueError("目标位于数组公式或Data Table对象内，需按对象处理：{}!{}".format(*key))
        if sum(key in item for key in ("value", "formula", "extract")) != 1:
            raise ValueError("第{}项必须且只能给value、formula或extract".format(i))
        mode = "formula" if "formula" in item else "value"
        if "extract" in item:
            span = item["extract"]
            if not isinstance(span, dict) or set(span) != {"cell", "start", "end"}:
                raise ValueError("extract必须包含源cell、start和end；按原文字符位置截取，不重写文本")
            src_address = span["cell"]
            if not isinstance(src_address, str) or not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]*", src_address):
                raise ValueError("extract.cell必须是同一子表同行的单格坐标")
            src_row, src_col = coordinate_to_tuple(src_address.upper())
            if src_row != row or src_col > 16384:
                raise ValueError("extract只从同一子表同行提取，不跨记录借用文本")
            if any(left <= src_col <= right and top <= src_row <= bottom
                   for left, top, right, bottom in special[sheet]):
                raise ValueError("extract源格位于数组公式或Data Table公式结果区，不读取旧缓存：{}!{}".format(
                    sheet, src_address.upper()))
            src_cell = ws[src_address.upper()]
            if src_cell.data_type in ("f", "e") or isinstance(src_cell, MergedCell):
                raise ValueError("extract源格须为原始文本，不读取公式或合并区从属格")
            source_text = (str(src_cell.value) if type(src_cell.value).__name__ == "CellRichText"
                           else src_cell.value)
            value = extract_span(source_text, span["start"], span["end"])
        else:
            value = item[mode]
        if mode == "formula":
            if not isinstance(value, str) or not value.startswith("=") or not value[1:].strip():
                raise ValueError("formula必须是以=开头的非空公式")
        elif value is not None and not isinstance(value, (str, int, float, bool)):
            raise ValueError("value必须为JSON标量或null")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("不接受NaN或Infinity")
        if mode == "value" and type(value) in (int, float):
            digits = ''.join(map(str, Decimal(str(value)).as_tuple().digits)).rstrip('0')
            if len(digits) > 15:
                raise ValueError("数值超过Excel的15位有效数字，不能保证保真；长编号应作为文本值写入")
        if isinstance(value, str):
            check_cell_capacity(value, formula=mode == 'formula')
        out.append((sheet, address, mode, value))
    return out


def _tag_end(xml, start):
    quote = None
    for i in range(start, len(xml)):
        char = xml[i:i+1]
        if quote:
            if char == quote:
                quote = None
        elif char in (b"'", b'"'):
            quote = char
        elif char == b">":
            return i+1
    raise ValueError("不完整的XML标签")


def _cell_spans(xml, include_grid=False, include_children=True, target_addresses=None):
    """定位真实cell字节区间；只替换目标cell，其余XML逐字节保留。"""
    parser = expat.ParserCreate(namespace_separator="}")
    stack, cells, active = [], {}, []
    grid = {"rows": [], "columns": [], "data": None}
    selected = set(target_addresses) if target_addresses is not None else None
    seen = set() if selected is not None else cells
    pending_columns = {}
    previous_column = 0
    if selected is not None:
        for address in selected:
            row, column = coordinate_to_tuple(address)
            pending_columns.setdefault(row, set()).add(column)
        pending_columns = {row: [sorted(columns), 0] for row, columns in pending_columns.items()}

    def span(attrs):
        begin = parser.CurrentByteIndex
        opening_end = _tag_end(xml, begin)
        return dict(start=begin, opening_end=opening_end, attrs=attrs,
                    tag=re.match(br"<([^\s/>]+)", xml[begin:opening_end]).group(1))

    def finish(record):
        record["closing_start"] = parser.CurrentByteIndex
        record["self_closing"] = xml[record["opening_end"]-2:record["opening_end"]] == b"/>"
        record["end"] = (record["opening_end"] if record["self_closing"]
                         else _tag_end(xml, parser.CurrentByteIndex))

    def select_cell(address):
        nonlocal previous_column
        if selected is None:
            return True
        seen.add(address)
        row, column = coordinate_to_tuple(address)
        if include_grid:
            if row != int(grid["rows"][-1]["attrs"].get("r", "0")):
                grid["insertion_error"] = "源XML单元格与所属行不一致"
            elif column <= previous_column:
                grid["insertion_error"] = "源XML列顺序异常，不能建立目标格"
            previous_column = column
        pending = pending_columns.get(row)
        keep = address in selected
        if include_grid and pending is not None:
            columns, index = pending
            while index < len(columns) and columns[index] < column:
                keep = True
                index += 1
            if index < len(columns) and columns[index] == column:
                keep = True
                index += 1
            pending[1] = index
        return keep

    def start(name, attrs):
        nonlocal previous_column
        local = name.rsplit('}', 1)[-1]
        if include_grid and local == "col" and attrs.get("style") is not None:
            grid["columns"].append(attrs)
        if include_grid and local == "sheetData" and stack == ["worksheet"]:
            if grid["data"] is not None:
                raise ValueError("源XML包含重复sheetData")
            grid["data"] = span(attrs)
        elif include_grid and local == "row" and stack == ["worksheet", "sheetData"]:
            grid["rows"].append(span(attrs))
            previous_column = 0
        if local == "c" and stack[-2:] == ["sheetData", "row"]:
            addr = attrs.get("r", "").upper()
            if not addr or addr in seen:
                raise ValueError("源XML单元格坐标缺失或重复")
            if not select_cell(addr):
                stack.append(local)
                return
            begin = parser.CurrentByteIndex
            end = _tag_end(xml, begin)
            tag = re.match(br"<([^\s/>]+)", xml[begin:end]).group(1)
            record = dict(start=begin, opening_end=end, tag=tag,
                          depth=len(stack)+1, unsupported=False)
            if include_children:
                record["children"] = []
            cells[addr] = record
            active.append(record)
        elif active:
            if include_children and len(stack) == active[-1]["depth"]:
                begin = parser.CurrentByteIndex
                active[-1]["children"].append(dict(
                    name=local, attrs=attrs, start=begin, opening_end=_tag_end(xml, begin)))
            if (len(stack) == active[-1]["depth"] and local not in ("f", "v", "is")) or local == "rPh":
                active[-1]["unsupported"] = True
            if local == "f" and attrs.get("t") in ("shared", "array", "dataTable"):
                active[-1]["unsupported"] = True
        stack.append(local)

    def end(name):
        if include_grid and stack == ["worksheet", "sheetData", "row"]:
            finish(grid["rows"][-1])
        elif include_grid and stack == ["worksheet", "sheetData"]:
            finish(grid["data"])
        if include_children and active and len(stack) == active[-1]["depth"]+1:
            child = active[-1]["children"][-1]
            child["end"] = (child["opening_end"] if xml[child["opening_end"]-2:child["opening_end"]] == b"/>"
                            else _tag_end(xml, parser.CurrentByteIndex))
        if active and len(stack) == active[-1]["depth"]:
            record = active.pop()
            record["end"] = (record["opening_end"] if xml[record["opening_end"]-2:record["opening_end"]] == b"/>"
                             else _tag_end(xml, parser.CurrentByteIndex))
        stack.pop()

    def reject_doctype(*args):
        raise ValueError("不接受含DTD的工作表XML")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.Parse(xml, True)
    return (cells, grid) if include_grid else cells


def _xml_element(prefix, name, text):
    tag = prefix + name
    return b"<" + tag + b">" + escape(text, {"\r": "&#13;"}).encode("utf-8") + b"</" + tag + b">"


def _cell_payload(prefix, address, mode, value, style=0):
    attributes = b' s="'+str(style).encode('ascii')+b'"' if style else b''
    if mode == "formula":
        payload = _xml_element(prefix, b"f", value[1:])
    elif value is None:
        payload = b""
    elif isinstance(value, str):
        attributes += b' t="inlineStr"'
        encoded = XSTRING_LITERAL_PREFIX_RE.sub("_x005F_", value)
        encoded = XML_INVALID_CHAR_RE.sub(lambda match: "_x{:04X}_".format(ord(match.group())), encoded)
        text = escape(encoded, {"\r":"&#13;"}).encode("utf-8")
        payload = b"<"+prefix+b'is><'+prefix+b't xml:space="preserve">'+text+b"</"+prefix+b"t></"+prefix+b"is>"
    else:
        attributes += b' t="b"' if isinstance(value, bool) else b' t="n"'
        payload = b"<"+prefix+b"v>"+(b"1" if value is True else b"0" if value is False else str(value).encode("utf-8"))+b"</"+prefix+b"v>"
    return b"<"+prefix+b'c r="'+address.encode("ascii")+b'"'+attributes+b">"+payload+b"</"+prefix+b"c>"


def _cell_insertions(xml, changes, default_styles, parsed):
    """生成基于原XML字节位置的完整cell插入片段，不先改变后续offset。"""
    cells, grid = parsed if parsed is not None else _cell_spans(xml, include_grid=True, include_children=False)
    if grid.get("insertion_error"):
        raise ValueError(grid["insertion_error"])
    data = grid["data"]
    if data is None:
        raise ValueError("工作表缺少sheetData，不能建立目标格")
    rows, row_cells = {}, {}
    previous = 0
    for record in grid["rows"]:
        number = int(record["attrs"].get("r", "0"))
        if number <= previous:
            raise ValueError("源XML行号缺失或顺序异常，不能建立目标格")
        previous = number
        rows[number] = record
        row_cells[number] = []
    for address, record in cells.items():
        row, col = coordinate_to_tuple(address)
        if row not in rows or not rows[row]["opening_end"] <= record["start"] < rows[row]["closing_start"]:
            raise ValueError("源XML单元格与所属行不一致")
        row_cells[row].append((col, record))
    if any([c for c, _ in cs] != sorted(c for c, _ in cs) for cs in row_cells.values()):
        raise ValueError("源XML列顺序异常，不能建立目标格")
    row_numbers = list(rows)
    column_numbers = {row: [col for col,_ in cs] for row,cs in row_cells.items()}
    needed = {}
    for change in changes:
        address = change[1]
        row, col = coordinate_to_tuple(address)
        needed.setdefault(row, []).append((col, change))
    insertions, replacements = {}, []
    for row, targets in sorted(needed.items()):
        record = rows.get(row)
        tag = record["tag"] if record else data["tag"]
        prefix = tag.rsplit(b":", 1)[0]+b":" if b":" in tag else b""
        payloads = []
        for col, change in sorted(targets):
            address, mode, value = change[1:]
            style = default_styles.get(address, 0)
            payloads.append((col, _cell_payload(prefix, address, mode, value, style)))
        if record and not record["self_closing"]:
            for col, payload in payloads:
                index = bisect_right(column_numbers[row], col)
                at = (row_cells[row][index][1]["start"] if index < len(row_cells[row])
                      else record["closing_start"])
                insertions.setdefault(at, []).append(payload)
            # spans仅是行内列界的优化提示；原值若过窄会遗漏刚建立的格。
            opening = xml[record["start"]:record["opening_end"]]
            patched = re.sub(br'''\s+spans\s*=\s*(["']).*?\1''', b"", opening)
            if patched != opening:
                replacements.append((record["start"], record["opening_end"], patched))
        elif record:
            opening = xml[record["start"]:record["opening_end"]]
            opening = re.sub(br'''\s+spans\s*=\s*(["']).*?\1''', b"", opening)
            payload = opening[:-2]+b">"+b"".join(p for _, p in payloads)+b"</"+tag+b">"
            replacements.append((record["start"], record["end"], payload))
        else:
            payload = b'<'+prefix+b'row r="'+str(row).encode('ascii')+b'">'+b"".join(p for _,p in payloads)+b'</'+prefix+b'row>'
            index = bisect_right(row_numbers, row)
            at = rows[row_numbers[index]]["start"] if index < len(row_numbers) else data["closing_start"]
            insertions.setdefault(at, []).append(payload)
    if data["self_closing"]:
        opening = xml[data["start"]:data["opening_end"]]
        payload = b"".join(p for ps in insertions.values() for p in ps)
        replacements.append((data["start"], data["end"], opening[:-2]+b">"+payload+b"</"+data["tag"]+b">"))
    else:
        replacements.extend((at,at,b"".join(parts)) for at,parts in insertions.items())
    return replacements


def _patch_cells(xml, edits, default_styles=None, parsed=None):
    targets = {address for _sheet, address, _mode, _value in edits}
    spans = parsed[0] if parsed is not None else _cell_spans(
        xml, include_children=False, target_addresses=targets)
    missing = [address for _sheet,address,_mode,_value in edits if address not in spans]
    insertions = []
    if missing:
        missing_set = set(missing)
        insertions = _cell_insertions(xml, [edit for edit in edits if edit[1] in missing_set],
                                      default_styles or {}, parsed)
        edits = [edit for edit in edits if edit[1] not in missing_set]
    replacements = list(insertions)
    for _sheet, addr, mode, value in edits:
        record = spans[addr]
        if record["unsupported"]:
            raise ValueError("目标含共享公式或不支持的单元格元信息：" + addr)
        tag = record["tag"]
        prefix = tag.rsplit(b":", 1)[0]+b":" if b":" in tag else b""
        opening = xml[record["start"]:record["opening_end"]]
        opening = opening[:-2] if opening.endswith(b"/>") else opening[:-1]
        opening = re.sub(br'''\s+t\s*=\s*(["']).*?\1''', b"", opening)
        if mode == "formula":
            payload = _xml_element(prefix, b"f", value[1:])
        elif value is None:
            payload = b""
        elif isinstance(value, str):
            opening += b' t="inlineStr"'
            # 先保护每个字面 _xHHHH 前缀，防止它借用后续编码的起始下划线成为转义。
            # 只消费原文的起始下划线，共享下划线的相邻前缀也各自保护；解码仍只做一次。
            encoded = XSTRING_LITERAL_PREFIX_RE.sub("_x005F_", value)
            encoded = XML_INVALID_CHAR_RE.sub(lambda match: "_x{:04X}_".format(ord(match.group())), encoded)
            text = escape(encoded, {"\r":"&#13;"}).encode("utf-8")
            payload = b"<"+prefix+b'is><'+prefix+b't xml:space="preserve">'+text+b"</"+prefix+b"t></"+prefix+b"is>"
        else:
            opening += b' t="b"' if isinstance(value, bool) else b' t="n"'
            payload = _xml_element(prefix, b"v", ("1" if value else "0") if isinstance(value, bool) else str(value))
        replacement = opening+b">"+payload+b"</"+tag+b">"
        replacements.append((record["start"], record["end"], replacement))
    chunks, cursor = [], 0
    for begin, end, replacement in sorted(replacements):
        chunks.extend((xml[cursor:begin], replacement))
        cursor = end
    chunks.append(xml[cursor:])
    return b"".join(chunks)


def _invalidate_formula_caches(xml):
    """不猜依赖关系：清除各公式及数组 / Data Table 结果区的旧值，保留公式与格式。"""
    parser = expat.ParserCreate(namespace_separator="}")
    stack = []
    formula_cells, regions = set(), []
    seen = set()
    address = None

    def start(name, attrs):
        nonlocal address
        local = name.rsplit('}', 1)[-1]
        if local == "c" and stack[-2:] == ["sheetData", "row"]:
            address = attrs.get("r", "").upper()
            if not address or address in seen:
                raise ValueError("源XML单元格坐标缺失或重复")
            seen.add(address)
        elif local == "f" and stack[-3:] == ["sheetData", "row", "c"]:
            formula_cells.add(address)
            if attrs.get("t") in ("array", "dataTable"):
                ref = attrs.get("ref")
                if ref:
                    regions.append(range_boundaries(ref))
        stack.append(local)

    def end(name):
        nonlocal address
        if stack[-3:] == ["sheetData", "row", "c"]:
            address = None
        stack.pop()

    def reject_doctype(*args):
        raise ValueError("不接受含DTD的工作表XML")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.Parse(xml, True)
    seen.clear()
    removals, cleared = [], set()
    parser = expat.ParserCreate(namespace_separator="}")
    cache = None
    clear_cell = False
    cell_type_span = None
    cell_cache_removed = False
    cache_type_pattern = re.compile(rb'\s+t\s*=\s*(?:"e"|\'e\')')

    def start_cache(name, attrs):
        nonlocal address, cache, clear_cell, cell_type_span, cell_cache_removed
        local = name.rsplit('}', 1)[-1]
        if local == "c" and stack[-2:] == ["sheetData", "row"]:
            address = attrs.get("r", "").upper()
            clear_cell = address in formula_cells
            if regions and not clear_cell:
                row, col = coordinate_to_tuple(address)
                clear_cell = any(c1 <= col <= c2 and r1 <= row <= r2
                                 for c1, r1, c2, r2 in regions)
            cell_type_span = None
            cell_cache_removed = False
            if clear_cell and attrs.get("t") == "e":
                c_begin = parser.CurrentByteIndex
                c_end = _tag_end(xml, c_begin)
                match = cache_type_pattern.search(xml[c_begin:c_end])
                if match is not None:
                    cell_type_span = (c_begin + match.start(), c_begin + match.end())
        elif clear_cell and local in ("v", "is") and stack[-3:] == ["sheetData", "row", "c"]:
            begin = parser.CurrentByteIndex
            cache = (begin, _tag_end(xml, begin), len(stack) + 1)
        stack.append(local)

    def end_cache(name):
        nonlocal cache, clear_cell, cell_type_span, cell_cache_removed
        if cache is not None and len(stack) == cache[2]:
            begin, opening_end, _depth = cache
            end_at = (opening_end if xml[opening_end - 2:opening_end] == b"/>"
                      else _tag_end(xml, parser.CurrentByteIndex))
            removals.append((begin, end_at))
            cleared.add(address)
            cell_cache_removed = True
            cache = None
        if stack[-3:] == ["sheetData", "row", "c"]:
            if clear_cell and cell_type_span is not None and cell_cache_removed:
                removals.append(cell_type_span)
            clear_cell = False
            cell_type_span = None
            cell_cache_removed = False
        stack.pop()

    parser.StartElementHandler = start_cache
    parser.EndElementHandler = end_cache
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.Parse(xml, True)
    chunks, cursor = [], 0
    for begin, end in sorted(removals):
        chunks.append(xml[cursor:begin])
        cursor = end
    chunks.append(xml[cursor:])
    return b"".join(chunks), cleared


def _request_recalculation(xml):
    """只补丁 calcPr 的重算标志，不重序列化工作簿其它元信息。"""
    parser = expat.ParserCreate(namespace_separator="}")
    stack, calc_spans, insert_at = [], [], []
    prefix = b""
    # calcPr 在 workbook 的这些后续子元素之前；不存在时也保持 schema 顺序。
    after_calc = {"oleSize", "customWorkbookViews", "pivotCaches", "smartTagPr",
                  "smartTagTypes", "webPublishing", "fileRecoveryPr", "webPublishObjects", "extLst"}

    def start(name, attrs):
        nonlocal prefix
        local = name.rsplit('}', 1)[-1]
        begin = parser.CurrentByteIndex
        if not stack:
            tag = re.match(br"<([^\s/>]+)", xml[begin:]).group(1)
            prefix = tag.rsplit(b":", 1)[0]+b":" if b":" in tag else b""
        elif stack == ["workbook"]:
            if local == "calcPr":
                calc_spans.append((begin, _tag_end(xml, begin)))
            elif local in after_calc and not insert_at:
                insert_at.append(begin)
        stack.append(local)

    def end(name):
        if stack == ["workbook"] and not insert_at:
            insert_at.append(parser.CurrentByteIndex)
        stack.pop()

    def reject_doctype(*args):
        raise ValueError("不接受含DTD的工作簿XML")

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.Parse(xml, True)
    flags = b' fullCalcOnLoad="1" forceFullCalc="1" calcCompleted="0"'
    if len(calc_spans) > 1:
        raise ValueError("工作簿包含重复calcPr")
    if calc_spans:
        begin, end_at = calc_spans[0]
        tag = xml[begin:end_at]
        attrs = re.compile(br'''\s+([^\s=/>]+)\s*=\s*(?:"[^"]*"|'[^']*')''')
        recalc_attrs = (b"fullCalcOnLoad", b"forceFullCalc", b"calcCompleted")
        tag = attrs.sub(lambda m: b"" if m.group(1) in recalc_attrs else m.group(0), tag)
        tail = 2 if tag.endswith(b"/>") else 1
        return xml[:begin]+tag[:-tail]+flags+tag[-tail:]+xml[end_at:]
    at = insert_at[0]
    return xml[:at]+b"<"+prefix+b"calcPr"+flags+b"/>"+xml[at:]


def _sheet_parts(package):
    workbook = ElementTree.fromstring(package.read("xl/workbook.xml"))
    rels = ElementTree.fromstring(package.read("xl/_rels/workbook.xml.rels"))
    targets = {r.attrib['Id']: r.attrib for r in rels}
    parts = {}
    for sheet in workbook.iter():
        if sheet.tag.rsplit('}', 1)[-1] != 'sheet':
            continue
        rid = next((v for k,v in sheet.attrib.items() if k.endswith('}id')), None)
        rel = targets[rid]
        if rel.get('TargetMode') == 'External':
            raise ValueError("不支持外部工作表目标")
        target = rel['Target']
        parts[sheet.attrib['name']] = (
            target.lstrip('/') if target.startswith('/')
            else posixpath.normpath(posixpath.join('xl', target)))
    return parts


def _default_cell_styles(xml, missing, grid, style_count):
    """Resolve absent cells' existing row and column styles without adding styles."""
    if not missing:
        return {}
    styled_rows = {row['attrs'].get('r'): int(row['attrs']['s'])
                   for row in grid['rows'] if 's' in row['attrs']}
    styled_cols = [(int(attrs.get('min', '0')), int(attrs.get('max', '0')), int(attrs['style']))
                   for attrs in grid['columns']]
    default_styles = {}
    for address in missing:
        row, col = coordinate_to_tuple(address)
        styles = {style for low, high, style in styled_cols if low <= col <= high}
        if str(row) in styled_rows:
            styles.add(styled_rows[str(row)])
        if len(styles) > 1:
            raise ValueError("未定义目标格的行/列默认样式冲突，需明确样式后编辑：" + address)
        if not styles:
            continue
        style = styles.pop()
        if style < 0 or style >= style_count:
            raise ValueError("目标格的行/列默认样式索引无效")
        default_styles[address] = style
    return default_styles


def _patch_sheet_contents(xml, changes, style_count):
    """Parse the original grid once and apply the sparse content patches."""
    targets = {address for _sheet, address, _mode, _value in changes}
    parsed = _cell_spans(xml, include_grid=True, include_children=False,
                         target_addresses=targets)
    spans, grid = parsed
    missing = [address for _sheet, address, _mode, _value in changes if address not in spans]
    default_styles = _default_cell_styles(xml, missing, grid, style_count)
    return _patch_cells(xml, changes, default_styles, parsed=parsed)


def write_package(source, temporary, edits, recalc_required, style_count):
    """读库验证源文件后，对原布局内目标cell做包内补丁，不重存整本书。"""
    with zipfile.ZipFile(source) as src:
        parts = _sheet_parts(src)
        grouped = {}
        for edit in edits:
            grouped.setdefault(parts[edit[0]], []).append(edit)
        sheet_names = {part: name for name, part in parts.items()}
        cleared = set()
        with zipfile.ZipFile(temporary, 'w') as dst:
            dst.comment = src.comment
            for info in src.infolist():
                raw = src.read(info.filename)
                needs_xml = info.filename in grouped or (recalc_required and (
                    info.filename in sheet_names or info.filename == "xl/workbook.xml"))
                xml = PatchXml(raw) if needs_xml else None
                patched = xml.utf8 if xml is not None else raw
                if info.filename in grouped:
                    patched = _patch_sheet_contents(patched, grouped[info.filename], style_count)
                if recalc_required and info.filename in sheet_names:
                    patched, addresses = _invalidate_formula_caches(patched)
                    cleared.update((sheet_names[info.filename], addr) for addr in addresses)
                elif recalc_required and info.filename == "xl/workbook.xml":
                    patched = _request_recalculation(patched)
                if xml is not None:
                    patched = xml.restore(patched)
                dst.writestr(info, patched)
        return cleared


def apply_edits(source, output, items, scope_items, lookup_spec=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    if source.suffix.lower() != ".xlsx" or output.suffix.lower() != ".xlsx":
        raise ValueError("本工具只处理.xlsx，不能转换文件类型")
    if source == output or output.exists():
        raise ValueError("output必须是不同于源文件且尚不存在的新文件")
    if not output.parent.is_dir():
        raise ValueError("output父目录不存在")
    source_hash = digest_file(source)
    reads_original_text = lookup_spec is not None or (
        isinstance(items, list) and any(isinstance(item, dict) and 'extract' in item for item in items))
    wb = read_source(source, preserve_literal=True) if reads_original_text else read_source(source)
    try:
        lookup_counts = None
        if lookup_spec is not None:
            if items is not None:
                raise ValueError('lookup与changes不能混用')
            from _lookup_edits import compile_lookup
            scope = parse_scope(scope_items)
            if not scope or set(scope)-set(wb.sheetnames):
                raise ValueError('lookup须声明已有子表的允许改动scope')
            items, lookup_counts, reference = compile_lookup(
                wb, lookup_spec, source, lambda path: read_source(path, preserve_literal=True),
                scope, special_formula_ranges)
            if reference == output or (output.exists() and reference is not None and reference.exists() and output.samefile(reference)):
                raise ValueError('output不能覆盖关联来源文件')
            if not items:
                return dict(status='unchanged', source=str(source), lookup=lookup_counts, output=None)
        edits = validate_edits(wb, items, scope_items)
        recalc_required = (any(c.data_type == "f" for ws in wb for c in ws._cells.values())
                           or any(mode == "formula" for _s, _a, mode, _v in edits))
        style_count = len(wb._cell_styles)
        wb.close()
        wb = None
        gc.collect()
        with output_file(output, mode=0o600) as (stream, directory):
            cleared_caches = write_package(source, stream, edits, recalc_required, style_count)
            if digest_file(source) != source_hash:
                raise ValueError("执行期间源文件发生变化，未生成交付文件")
            publish_output(stream, directory, output)
        result = {"status": "applied", "output": str(output), "edits": len(edits),
                  "source_sha256": source_hash,
                  "cleared_formula_cache_cells": len(cleared_caches),
                  "formula_cache": "invalidated" if recalc_required else "not_applicable",
                  "calculated_values": "not_requested",
                  "action": "编辑已保存，未修改区域直接继承原件；未要求核验时不新增逐格回读，按原交付契约继续。"}
        if lookup_counts is not None:
            result['lookup'] = lookup_counts
        return result
    finally:
        if wb is not None:
            wb.close()


def read_change_files(files):
    from excel_build_workbook import parse_json
    items, seen = [], set()
    for filename in files:
        path = Path(filename)
        resolved = path.resolve()
        if resolved in seen:
            raise ValueError('重复changes文件：{}'.format(path))
        seen.add(resolved)
        start_count = len(items)
        with path.open(encoding='utf-8-sig') as stream:
            if path.suffix.lower() == '.jsonl':
                for line_number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    location = '{}:{}'.format(path, line_number)
                    item = parse_json(line, location)
                    if not isinstance(item, dict):
                        raise ValueError('{}：JSONL每行必须是一个编辑对象'.format(location))
                    items.append(item)
                    if len(items) > MAX_EDITS:
                        raise ValueError('{}：changes合计超过{}项，未生成输出'.format(location, MAX_EDITS))
            else:
                chunk = parse_json(stream.read(), str(path))
                if not isinstance(chunk, list) or any(not isinstance(item, dict) for item in chunk):
                    raise ValueError('{}：changes必须是编辑对象的JSON数组'.format(path))
                if len(items) + len(chunk) > MAX_EDITS:
                    raise ValueError('{}：changes合计超过{}项，未生成输出'.format(path, MAX_EDITS))
                items.extend(chunk)
        if len(items) == start_count:
            raise ValueError('{}：changes数据块为空，只补齐该块，不忽略或重写其余块'.format(path))
    return items


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='changes示例：[{"sheet":"明细","cell":"B2","value":"00123"}, '
               '{"sheet":"明细","cell":"D2","formula":"=B2*C2"}]。'
               'value保留JSON类型；formula才写公式。目标必须在原布局范围内；可补稀疏空格，'
               '未定义格继承无冲突的行/列默认样式。传统批注原样保留，控件VML不支持。'
               'output必须为新文件；默认只保存，公式缓存交由打开或导入引擎计算。'
               '需要计算值时同次追加全部--read-range，本地取值不上传；'
               '本次编辑后直接在线交付时，加--publish-state与--name。')
    parser.add_argument("--source", required=True)
    parser.add_argument("--output", required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--changes", action="append", help="JSON数组或.jsonl文件路径（不加@），可重复，合并后只保存一次；每项sheet/cell加value、formula或extract")
    inputs.add_argument("--lookup", help="精确关联JSON规格；目标/来源范围、keys、columns、unique或all及明确overrides，一次关联并只写内容")
    parser.add_argument("--scope", action="append", required=True, help="允许改动范围，如'明细!B2'；可重复")
    parser.add_argument("--publish-state", help="显式选择保存后导入在线表格，持久回执JSON路径；省略时不上传")
    parser.add_argument("--name", help="本次在线表格标题，与--publish-state一起使用")
    parser.add_argument("--read-range", action="append", dest="read_ranges", help="保存后返回所需计算值，如'汇总!B2:B3'；可重复，合计最多16区/1000格，不隐式上传")
    args = parser.parse_args()
    input_paths = args.changes or [args.lookup]
    if args.publish_state:
        if not args.name or not args.name.strip():
            parser.error("--publish-state requires a non-empty --name")
        state = Path(args.publish_state)
        lock = state.with_name(state.name + '.lock')
        protected = {Path(path).resolve() for path in [args.source, args.output] + input_paths}
        if (state.exists() or state.is_symlink() or lock.is_symlink()
                or not state.parent.is_dir() or {state.resolve(), lock.resolve()} & protected):
            parser.error("--publish-state must be a new separate file in an existing directory; resume an existing import with excel_publish.py instead")
    elif args.name is not None:
        parser.error("--name requires explicit --publish-state; local-only edits do not upload")
    if args.read_ranges:
        from _excel_ranges import parse_read_ranges
        try:
            parse_read_ranges(args.read_ranges)
        except (ValueError, ImportError) as exc:
            parser.error(str(exc))
    try:
        if args.lookup:
            from excel_build_workbook import parse_json
            spec = parse_json(Path(args.lookup).read_text(encoding='utf-8-sig'), args.lookup)
            result = apply_edits(args.source, args.output, None, args.scope, lookup_spec=spec)
        else:
            items = read_change_files(args.changes)
            result = apply_edits(args.source, args.output, items, args.scope)
    except Exception as exc:
        action = ("未生成交付文件，源文件未修改。坐标或类型错误只修正本次输入；"
                  "兼容性或结构不支持时，保留原件与changes/lookup，改用支持所需内容的已授权引擎；"
                  "没有可用引擎时说明未完成部分，不反复重跑。不要删除源对象、改补丁器、"
                  "忽略警告或另写ZIP/XML补丁绕过拒绝，也不重建源表。")
        print(dumps_stdout_json({"status": "not_applied", "error": str(exc), "action": action}))
        print(action, file=sys.stderr)
        return 3
    if args.read_ranges and (not args.publish_state or result['status'] == 'unchanged'):
        try:
            from excel_recalculate import recalculate
            calculation = recalculate(result.get('output') or result['source'], read_ranges=args.read_ranges)
        except Exception as exc:
            calculation = dict(status='failed', error=str(exc))
        values_read = calculation.get('status') == 'recalculated' and calculation.get('read_status') == 'read'
        response = dict(status='calculated' if values_read else 'calculation_incomplete',
                        saved=result, calculation=calculation)
        print(dumps_stdout_json(response))
        if not values_read:
            print('编辑阶段已结束，保留saved与calculation回执，不重做编辑。取值失败且已重算时只读calculation.output；'
                  '缺少LibreOffice时不下载或安装引擎，不反复重跑，不另建预览替代链，按原契约交付并说明取值未完成。',
                  file=sys.stderr)
            return 4
        return 0
    if result['status'] == 'unchanged':
        print(dumps_stdout_json(result))
        print('没有可写内容，未生成或导入文件；沿用已有原件，缺失来源按任务要求处理。', file=sys.stderr)
        return 0
    if args.publish_state:
        try:
            from excel_publish import publish
            delivery = publish(result['output'], args.publish_state, name=args.name, read_ranges=args.read_ranges)
        except Exception as exc:
            delivery = dict(status='publish_unknown', error=str(exc), state=str(Path(args.publish_state).absolute()))
        result = dict(status='edited_and_imported' if delivery.get('status') == 'imported' else 'saved_publish_incomplete',
                      saved=result, delivery=delivery)
        print(dumps_stdout_json(result))
        if result['status'] != 'edited_and_imported':
            if delivery.get('status') == 'import_not_started' and delivery.get('import_started') is False:
                action_text = delivery.get('action') or '本次尚未启动导入，请按 delivery 处理。'
                print(f'编辑文件已保存，源文件未修改。{action_text}不重做编辑，保留输出与旧回执。', file=sys.stderr)
                return 4
            guidance = '按delivery恢复取值或原导入任务；保留输出和状态文件'
            if (delivery.get('status') == 'values_unavailable'
                    and delivery.get('calculation', {}).get('status') == 'skipped_no_libreoffice'):
                guidance = f"{delivery['action']}保留输出和已有状态文件"
            print(f'编辑文件已保存，源文件未修改。{guidance}，不重做编辑或另建状态文件重导。', file=sys.stderr)
            return 4
        return 0
    print(dumps_stdout_json(result))
    print("已按源格式保存新文件；默认不上传、不取计算值，按所选交付形态使用output。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
