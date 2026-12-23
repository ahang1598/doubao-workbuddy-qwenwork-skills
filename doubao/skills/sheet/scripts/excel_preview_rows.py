#!/usr/bin/env python3
"""Preview the first N rows of an Excel sheet for header inspection."""

import argparse
import json
import sys
from datetime import datetime
from typing import Any, List, Optional

try:
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
except ModuleNotFoundError as _missing:  # 缺少 Python 库时先安装，再重跑原操作
    sys.stderr.write(
        f"\n[excel_preview_rows] 本机 Python 缺少 {_missing.name}，本脚本未执行，本地文件未修改。\n"
        "  请在运行本脚本的同一 Python 环境安装：python3 -m pip install openpyxl\n"
        "  安装成功后重跑原命令；安装失败则说明本次数据预览未执行。\n"
    )
    raise SystemExit(1) from _missing


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    return str(value)


def _escape_md(value: str) -> str:
    return value.replace("|", "\\|")


def _clip_text(value, budget):
    lower, upper = 0, min(len(value), budget)
    while lower < upper:
        middle = (lower + upper + 1) // 2
        if len(json.dumps(value[:middle], ensure_ascii=True)) <= budget:
            lower = middle
        else:
            upper = middle - 1
    return value[:lower]


def preview_rows(path: str, sheet: Optional[str], rows: int,
                 max_columns: int = 40, max_chars: int = 8000) -> dict:
    if not 1 <= rows <= 100 or not 1 <= max_columns <= 100 or rows * max_columns > 1000 or not 1 <= max_chars <= 12000:
        raise ValueError('preview requires at most 100 rows, 100 columns, 1000 cells and 12000 text characters; use excel_read_rows.py for full data')
    workbook = load_workbook(path, read_only=True, data_only=True, keep_links=False)
    try:
        worksheet = workbook[sheet] if sheet else workbook.active

        preview: List[List[str]] = []
        max_cols = min(worksheet.max_column or 0, max_columns)
        truncated = (worksheet.max_column or 0) > max_columns
        chars_left = max_chars
        probe_cols = min(max_columns + 1, 16384)
        worksheet.reset_dimensions()
        for row in worksheet.iter_rows(min_row=1, max_row=rows, max_col=probe_cols, values_only=True):
            if len(row) > max_columns and row[max_columns] is not None:
                truncated = True
            values = []
            for column, cell in enumerate(row[:max_columns], 1):
                text = _stringify(cell)
                if cell is not None:
                    max_cols = max(max_cols, column)
                clipped = _clip_text(text, chars_left)
                chars_left = max(0, chars_left - len(json.dumps(clipped, ensure_ascii=True)))
                truncated = truncated or len(clipped) < len(text)
                values.append(clipped)
            preview.append(values)
            chars_left = max(0, chars_left - (4 * max(max_cols, 1) + 32))
            if chars_left == 0:
                truncated = True
                break

        column_letters = [get_column_letter(i + 1) for i in range(max_cols)]
        non_empty_columns = []
        for col_index in range(max_cols):
            if any(r[col_index] if col_index < len(r) else "" for r in preview):
                non_empty_columns.append(get_column_letter(col_index + 1))

        return {
            "sheet": worksheet.title,
            "rows": [
                {
                    "row_index": i + 1,
                    "values": r[:max_cols],
                }
                for i, r in enumerate(preview)
            ],
            "max_columns": max_cols,
            "column_letters": column_letters,
            "non_empty_columns": non_empty_columns,
            "preview_only": True,
            "truncated": truncated,
            "limits": {"rows": rows, "columns": max_columns, "text_chars": max_chars},
        }
    finally:
        workbook.close()


def to_markdown(data: dict) -> str:
    column_letters = data["column_letters"]
    header = ["row"] + column_letters
    lines = []
    lines.append(f"Sheet: {data['sheet']}")
    lines.append(f"Rows previewed: {len(data['rows'])}")
    lines.append(f"Preview only; clipped by limits: {data.get('truncated', False)}")
    lines.append(
        "Non-empty columns: "
        + (", ".join(data["non_empty_columns"]) if data["non_empty_columns"] else "None")
    )
    lines.append("")

    header_row = "| " + " | ".join(header) + " |"
    separator = "| " + " | ".join(["---"] * len(header)) + " |"
    lines.append(header_row)
    lines.append(separator)

    for row in data["rows"]:
        values = [_escape_md(v) for v in row["values"]]
        line = "| " + " | ".join([str(row["row_index"])] + values) + " |"
        lines.append(line)

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preview the first N rows of an Excel sheet for header inspection."
    )
    parser.add_argument("path", help="Path to .xlsx file")
    parser.add_argument("--sheet", help="Sheet name (default: active sheet)")
    parser.add_argument("--rows", type=int, help="Number of rows to preview (default: 15)")
    parser.add_argument('--max-columns', type=int, help='Maximum preview columns (default: 40)')
    parser.add_argument('--max-chars', type=int, help='Total cell text preview budget (default: 8000)')
    parser.add_argument("--range", action="append", dest="read_ranges",
                        help="Read explicit sheet!A1:B2 ranges as JSON in one pass per sheet; formulas are not evaluated")
    parser.add_argument(
        "--output",
        choices=["markdown", "json"],
        default=None,
        help="Output format",
    )
    args = parser.parse_args()

    if args.read_ranges:
        if (args.sheet is not None or args.rows is not None or args.output == 'markdown'
                or args.max_columns is not None or args.max_chars is not None):
            parser.error('--range includes sheet names and returns full JSON; do not combine with preview limits or markdown')
        from _excel_ranges import read_ranges
        try:
            data = read_ranges(args.path, args.read_ranges)
        except Exception as exc:
            action = 'Check the workbook path, sheet name, and A1 range syntax before retrying; do not guess missing values.'
            print(json.dumps(dict(status='read_failed', error=str(exc), action=action), ensure_ascii=True))
            print(action, file=sys.stderr)
            return 3
        print(json.dumps(dict(status='read', value_mode='stored_values_and_formulas', ranges=data), ensure_ascii=True))
        return 0
    try:
        data = preview_rows(args.path, args.sheet, args.rows if args.rows is not None else 15,
                            args.max_columns if args.max_columns is not None else 40,
                            args.max_chars if args.max_chars is not None else 8000)
    except Exception as exc:
        print(json.dumps(dict(status='read_failed', error=str(exc)), ensure_ascii=True))
        return 3
    if args.output == "json":
        print(json.dumps(data, ensure_ascii=True, separators=(',', ':')))
    else:
        print(to_markdown(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
