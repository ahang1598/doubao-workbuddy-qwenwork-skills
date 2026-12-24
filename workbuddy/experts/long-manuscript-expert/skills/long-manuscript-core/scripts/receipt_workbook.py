"""Read the current local work sheet when the recipient explicitly opens a method receipt."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import ParseError

import project_card as pc
from handover_scope import BLANK_SHEET, HANDOFF_SHEET_USE, SHARE_MANIFEST
from workbook_support import excel

MAX_ROWS = 12
MAX_COLS = 12
MAX_TEXT = 320

def local_json(root, name):
    path = pc._confined(root, name)
    if not path.is_file():
        return {}
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("metadata too large")
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError("invalid project metadata")
    return data

def visible_value(value):
    if value is None or type(value) in (int, float, bool):
        return value, False
    text = str(value)
    if len(text) <= MAX_TEXT:
        return text, False
    return text[:MAX_TEXT], True

def read_sheet(path):
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("workbook exceeds local preview size")
    raw = path.read_bytes()
    with ZipFile(BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 1024 or sum(entry.file_size for entry in entries) > 64 * 1024 * 1024:
            raise ValueError("workbook exceeds local preview size")
    workbook = excel().load_workbook(BytesIO(raw), read_only=True, data_only=False, keep_links=False)
    try:
        sheet = workbook.worksheets[0]
        cells = iter(sheet.iter_rows(max_row=MAX_ROWS + 2, max_col=MAX_COLS + 1, values_only=True))
        first = next(cells, ())
        labels = [v for v in first[:MAX_COLS]]
        while labels and labels[-1] is None:
            labels.pop()
        if not labels:
            raise ValueError("work sheet has no header")
        letters = [excel().utils.get_column_letter(i + 1) for i in range(len(labels))]
        headings = {letter: visible_value(title)[0] for letter, title in zip(letters, labels)}
        rows = []
        truncated = any(v is not None for v in first[MAX_COLS:])
        for number, values in enumerate(cells, 2):
            if number > MAX_ROWS + 1:
                truncated |= any(value is not None for value in values)
                break
            truncated |= any(value is not None for value in values[len(labels):])
            if all(value is None for value in values):
                continue
            displayed = {}
            clipped = []
            for letter, value in zip(letters, values):
                coordinate = f"{letter}{number}"
                displayed[coordinate], partial = visible_value(value)
                if partial:
                    clipped.append(coordinate)
            row = {"row": number, "cells": displayed}
            if clipped:
                row["truncatedCells"] = clipped
            rows.append(row)
        return {"status": "read", "sheet": sheet.title, "sha256": sha256(raw).hexdigest(),
                "headers": headings, "rows": rows, "partial": bool(truncated
                    or (sheet.max_row or 0) > MAX_ROWS + 1 or (sheet.max_column or 0) > MAX_COLS)}
    finally:
        workbook.close()

def current(root, original):
    """Only read the explicitly selected project's working copy; send no cell to the server."""
    root = Path(root).resolve()
    try:
        share = local_json(root, SHARE_MANIFEST)
        if share:
            if share.get("original") != original:
                return {"status": "different_original"}
            if share.get("scope") == "receipt-only":
                return {"status": "blank_template", "file": BLANK_SHEET, "guidance": HANDOFF_SHEET_USE}
            if share.get("scope") != "full":
                return {"status": "unknown_share_scope"}
        selected = local_json(root, "strategy/selected-method.json")
        if selected.get("request_id") != original:
            return {"status": "different_original"}
        card = local_json(root, "project-card.json")
        desk = card.get("research_desk", {})
        paths = card.get("working_sheets", [])
        if not isinstance(desk, dict) or not isinstance(paths, list):
            return {"status": "not_listed"}
        rel = desk.get("working")
        if not rel and len(paths) == 1:
            rel = paths[0]
        if not isinstance(rel, str) or rel not in paths or not rel.lower().endswith(".xlsx"):
            return {"status": "not_listed"}
        path = pc._confined(root, rel)
        result = read_sheet(path)
        result.update(file=rel, source="解压目录里的当前工作表；单元格内容以本次读回为准。",
                      guidance="按实际单元格和项目名回答。已有文字须保留。表中的建议与待签条件不能当作已批准或已有口头许可。")
        return result
    except (OSError, ValueError, TypeError, KeyError, IndexError, BadZipFile, ParseError):
        return {"status": "unreadable", "guidance": "请打开原表核对。当前无法确认具体行列或哪些格为空。"}
