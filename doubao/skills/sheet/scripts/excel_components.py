"""Composable, in-process building blocks for Excel worksheets.

Core theme/layout/chart/save primitives live in excel_component_core.py,
calendar and gantt builders live in excel_calendar_gantt.py, and the
dashboard canvas renderer lives in excel_dashboard_canvas.py. This module
retains standalone blocks and re-exports the full public interface for
backward compatibility.
"""

import math
from bisect import bisect_left, bisect_right
from copy import copy

from openpyxl.styles import Alignment, Border, PatternFill, Side
from openpyxl.utils import get_column_letter

try:
    from . import excel_calendar_gantt as _cal_gantt
    from . import excel_component_core as _core
    from .excel_report_theme import brand_theme, record_theme, workbook_theme
    from .excel_component_core import (
        ASSETS, DASHBOARD_COLUMN_WIDTH, DASHBOARD_ICON_GAP_PX, DASHBOARD_ICON_SIZE_PX,
        DEFAULT_COLUMN_WIDTH_PIXELS, DEFAULT_REPORT_THEME, ReportColors,
        SECTION_HEADING_MIN_HEIGHT_PT, STANDALONE_METRIC_ICON_MAX_PX, SUBTITLE_MIN_HEIGHT_PT,
        TITLE_HEIGHT_PT, _body_columns, _card_columns,
        _columns, _component_header_tint, _display_hint,
        _field_widths, _fit_data_columns, _fits_standalone_icon,
        _heading_text, _height, _internal_link_target,
        _merged_line, _range, _reserve, _result,
        _sheet_theme, _text_hint, _title_width, _widths, _write_navigation_link,
        add_chart, add_chart_block, add_chart_image, add_chart_pair,
        apply_chart_palette, apply_explicit_chart_layout, apply_workbook_layout,
        color_argb, configure_dashboard, configure_report_sheet,
        configure_sheet, contrast, fit_chart_to_range, head_ink,
        load_report_template, load_theme, numeric_display, numeric_width_px,
        report_palette, save_workbook, set_internal_link,
        stored_theme, style_chart, text_height_pt, title_ink,
    )
    from .excel_design_controls import (
        FORMATS, add_bar, add_highlight, add_icon, add_posneg, add_status,
        format_for, icon_kind, is_tone_name, tone_colors, validate_input,
    )
    from .excel_calendar_gantt import (
        add_calendar_grid, add_gantt_grid, configure_gantt_sheet,
    )
    from .excel_dashboard_canvas import add_dashboard_canvas, add_dashboard_overview
except ImportError:
    import excel_calendar_gantt as _cal_gantt
    import excel_component_core as _core
    from excel_report_theme import brand_theme, record_theme, workbook_theme
    from excel_component_core import (
        ASSETS, DASHBOARD_COLUMN_WIDTH, DASHBOARD_ICON_GAP_PX, DASHBOARD_ICON_SIZE_PX,
        DEFAULT_COLUMN_WIDTH_PIXELS, DEFAULT_REPORT_THEME, ReportColors,
        SECTION_HEADING_MIN_HEIGHT_PT, STANDALONE_METRIC_ICON_MAX_PX, SUBTITLE_MIN_HEIGHT_PT,
        TITLE_HEIGHT_PT, _body_columns, _card_columns,
        _columns, _component_header_tint, _display_hint,
        _field_widths, _fit_data_columns, _fits_standalone_icon,
        _heading_text, _height, _internal_link_target,
        _merged_line, _range, _reserve, _result,
        _sheet_theme, _text_hint, _title_width, _widths, _write_navigation_link,
        add_chart, add_chart_block, add_chart_image, add_chart_pair,
        apply_chart_palette, apply_explicit_chart_layout, apply_workbook_layout,
        color_argb, configure_dashboard, configure_report_sheet,
        configure_sheet, contrast, fit_chart_to_range, head_ink,
        load_report_template, load_theme, numeric_display, numeric_width_px,
        report_palette, save_workbook, set_internal_link,
        stored_theme, style_chart, text_height_pt, title_ink,
    )
    from excel_design_controls import (
        FORMATS, add_bar, add_highlight, add_icon, add_posneg, add_status,
        format_for, icon_kind, is_tone_name, tone_colors, validate_input,
    )
    from excel_calendar_gantt import (
        add_calendar_grid, add_gantt_grid, configure_gantt_sheet,
    )
    from excel_dashboard_canvas import add_dashboard_canvas, add_dashboard_overview


def add_title(ws, row, title, subtitle="", body_columns=None, theme=None):
    body_columns = _body_columns(ws, body_columns)
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    width = sum(_widths(ws, first, last).values())
    if _title_width(title) > width:
        raise ValueError("title needs a wider body; configure_sheet(title=...) before building, or shorten the title")
    heights = [TITLE_HEIGHT_PT]
    if subtitle:
        heights.append(_height(_text_hint(subtitle), width, 9, SUBTITLE_MIN_HEIGHT_PT, vertical_padding=4))
    end = _reserve(ws, row, first, last, heights)
    banner_tint = None   # 页头不铺底色
    cell = _merged_line(ws, row, first, last, title, colors, size=20, bold=True,
                        fill=banner_tint, color=title_ink(colors), formula_colors=False)
    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False, indent=1)
    cells = [cell]
    if subtitle:
        cells.append(_merged_line(ws, row + 1, first, last, subtitle, colors, size=9,
                                  fill=banner_tint, color=colors["muted"], formula_colors=False))
    bindings = [{"cell": c.coordinate, "formula": c.value} for c in cells if c.data_type == "f"]
    return _result(ws, "title", row, end, first, last, bindings)


def add_section_heading(ws, row, title, body_columns=None, theme=None, *, icon=None):
    resolved_icon_kind = icon_kind(icon)
    if resolved_icon_kind is None:
        icon = None
    graphic_icon = resolved_icon_kind == "image"
    body_columns = _body_columns(ws, body_columns)
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    widths = _widths(ws, first, last)
    if graphic_icon and not _fits_standalone_icon(widths[first], first, last):
        icon = None
        graphic_icon = False
    title = title if graphic_icon else _heading_text(title, icon)
    title_left = first + int(graphic_icon)
    indent = 0 if graphic_icon else 1
    title_width = sum(widths[col] for col in range(title_left, last + 1))
    height = _height(_text_hint(title), title_width, 10,
                     SECTION_HEADING_MIN_HEIGHT_PT, indent=indent, vertical_padding=4)
    end = _reserve(ws, row, first, last, [height])
    section_tint = _component_header_tint(colors)
    if graphic_icon:
        ws.cell(row, first).fill = PatternFill("solid", fgColor=section_tint.lstrip("#"))
        offset = max(0, math.floor(widths[first] - DASHBOARD_ICON_SIZE_PX - DASHBOARD_ICON_GAP_PX))
        add_icon(ws, row, first, icon, colors["accent"],
                 size=DASHBOARD_ICON_SIZE_PX, offset_x=offset)
    cell = _merged_line(
        ws, row, title_left, last, title, colors, size=10, bold=True, indent=indent,
        fill=section_tint, color=colors["accent"], formula_colors=False,
    )
    line = Side(style="thin", color=colors["table_line"].lstrip("#"))
    for col in range(first, last + 1):
        ws.cell(row, col).border = Border(bottom=line)
    bindings = [{"cell": cell.coordinate, "formula": cell.value}] if cell.data_type == "f" else []
    result = _result(ws, "section", row, end, first, last, bindings)
    result["next_row"] = end + 1
    return result


def add_insights(ws, row, insights, body_columns=None, theme=None):
    body_columns = _body_columns(ws, body_columns)
    if not insights:
        raise ValueError("provide at least one insight")
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    width = sum(_widths(ws, first, last).values())
    heights = [_height(_text_hint(text), width, 9) for text in insights]
    end = _reserve(ws, row, first, last, heights)
    bindings = []
    soft_tint = _component_header_tint(colors)
    for offset, text in enumerate(insights):
        cell = _merged_line(ws, row + offset, first, last, text, colors, size=9,
                            fill=soft_tint if offset == 0 else None, formula_colors=False)
        if cell.data_type == "f":
            bindings.append({"cell": cell.coordinate, "formula": cell.value})
    return _result(ws, "insights", row, end, first, last, bindings)


def add_source_note(ws, row, text, body_columns=None, theme=None):
    body_columns = _body_columns(ws, body_columns)
    result = add_insights(ws, row, [text], body_columns, theme)
    first, last = _columns(body_columns)
    for col in range(first, last + 1):
        ws.cell(row, col).fill = PatternFill(fill_type=None)
    result["kind"] = "source_note"
    return result


def _navigation_spans(column_widths, weights):
    """Partition two or three navigation fields by their actual pixel widths."""
    edges = [0]
    for width in column_widths:
        edges.append(edges[-1] + width)
    count, total = len(column_widths), edges[-1]
    minimum_width = 54
    targets = [total * weight / sum(weights) for weight in weights]
    if len(weights) == 2:
        candidates = [stop for stop in range(1, count)
                      if min(edges[stop], total - edges[stop]) >= minimum_width]
        if candidates:
            stop = min(candidates, key=lambda index: abs(edges[index] - targets[0]))
            return [stop, count - stop]
    else:
        best = None
        for first_stop in range(1, count - 1):
            if edges[first_stop] < minimum_width:
                continue
            low = bisect_left(edges, edges[first_stop] + minimum_width, first_stop + 1, count)
            high = bisect_right(edges, total - minimum_width, low, count) - 1
            if low > high:
                continue
            # For this first boundary, the squared-error optimum for the other
            # two fields lies at this pixel position. Compare adjacent edges.
            target_edge = (edges[first_stop] + targets[1] + total - targets[2]) / 2
            near = bisect_left(edges, target_edge, low, high + 1)
            for second_stop in {min(high, near), max(low, near - 1)}:
                actual = [edges[first_stop], edges[second_stop] - edges[first_stop],
                          total - edges[second_stop]]
                error = sum((width - target) ** 2 for width, target in zip(actual, targets))
                candidate = (error, first_stop, second_stop)
                if best is None or candidate < best:
                    best = candidate
        if best is not None:
            return [best[1], best[2] - best[1], count - best[2]]
    raise ValueError("navigation needs at least 54px per field; widen the body on the empty sheet before building")


def _navigation_entries(entries):
    normalized = []
    for entry in entries:
        sheet = entry.get("sheet")
        label = entry.get("label", entry.get("display", sheet))
        if not isinstance(sheet, str) or not sheet.strip():
            raise ValueError("each navigation entry needs a target sheet")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("navigation labels must be nonempty text")
        normalized.append({**entry, "label": label, "cell": entry.get("cell", "A1")})
    return normalized


def _navigation_fields(entries, *, include_description=False):
    fields = [("子表名", "label")]
    for name, key in (("子表作用", "description"), ("关键指标", "key_data")):
        if (key == "description" and include_description or any(
                entry.get(key) is not None
                and (not isinstance(entry[key], str) or entry[key].strip())
                for entry in entries)):
            fields.append((name, key))
    return fields


def _navigation_field_spans(widths, field_count):
    if field_count == 1:
        return [len(widths)]
    weights = [20, 45, 35] if field_count == 3 else [25, 75]
    return _navigation_spans(widths, weights)


def add_navigation(ws, row, entries, body_columns=None, theme=None, layout="auto"):
    """Build linked sheet names, their roles and optional contextual metrics."""
    body_columns = _body_columns(ws, body_columns)
    first, last = _columns(body_columns)
    entries = _navigation_entries(entries)
    if not entries:
        raise ValueError("navigation needs at least one entry")
    for entry in entries:
        _internal_link_target(ws, entry["sheet"], entry["cell"])
    fields = _navigation_fields(entries, include_description=layout in ("table", "cards"))
    widths = _widths(ws, first, last)
    if layout == "auto" and len(fields) == 1:
        colors = _sheet_theme(ws, theme)
        width = sum(widths.values())
        heights = [_height(entry["label"], width) for entry in entries]
        end = _reserve(ws, row, first, last, heights)
        for offset, entry in enumerate(entries):
            cell = _merged_line(ws, row + offset, first, last, entry["label"], colors, bold=True)
            _write_navigation_link(cell, entry, colors=colors)
        return _result(ws, "navigation", row, end, first, last)
    if layout in ("tabs", "cards"):
        colors = _sheet_theme(ws, theme)
        spans = _card_columns(first, last, len(entries), widths, [54] * len(entries),
                              gap_columns=0)
        if not spans:
            raise ValueError("navigation is too narrow; use table layout")
        lines = ["label"] if layout == "tabs" else [key for _, key in fields]
        heights = []
        for key in lines:
            heights.append(max(_height(_text_hint(entry.get(key, entry["sheet"] if key == "label" else "") or ""),
                                       sum(widths[c] for c in range(left, right + 1)))
                               for entry, (left, right) in zip(entries, spans)))
        end = _reserve(ws, row, first, last, heights)
        bindings = []
        nav_tint = _component_header_tint(colors)
        for entry, (left, right) in zip(entries, spans):
            label = entry.get("label", entry["sheet"])
            cell = _merged_line(ws, row, left, right, label, colors, bold=True, fill=nav_tint)
            _write_navigation_link(cell, entry, colors=colors)
            for offset, key in enumerate(lines[1:], 1):
                detail_cell = _merged_line(ws, row + offset, left, right, entry.get(key), colors)
                if detail_cell.data_type == "f":
                    bindings.append({"cell": detail_cell.coordinate, "formula": detail_cell.value})
        return _result(ws, "navigation", row, end, first, last, bindings)
    if layout not in ("auto", "table"):
        raise ValueError("navigation layout must be auto, table, cards or tabs")
    spans = _navigation_field_spans([widths[col] for col in range(first, last + 1)], len(fields))
    columns = [{"name": name, "span": span} for (name, _), span in zip(fields, spans)]
    rows = [[entry.get(key) for _, key in fields] for entry in entries]
    result = add_table(ws, row, columns, rows, body_columns, theme,
                       layout="presentation", fit_columns=False)
    for offset in range(len(entries) + 1):
        for field in result["field_columns"]:
            text_cell = ws["{}{}".format(field, row + offset)]
            alignment = copy(text_cell.alignment)
            alignment.horizontal, alignment.indent = "left", 1
            text_cell.alignment = alignment
    colors = _sheet_theme(ws, theme)
    for offset, entry in enumerate(entries, 1):
        cell = ws["{}{}".format(result["field_columns"][0], row + offset)]
        _write_navigation_link(cell, entry, colors=colors)
    result["kind"] = "navigation"
    return result


def add_table(ws, row, columns, rows, body_columns=None, theme=None,
              filterable=False, layout="data", total_row=None, fit_columns=True, *, total_position="bottom"):
    if not columns:
        raise ValueError("tables require at least one field")
    rows = list(rows)
    if total_position not in ("top", "bottom"):
        raise ValueError("total_position must be top or bottom")
    leading_total = total_row is not None and total_position == "top"
    if total_row is not None:
        if not isinstance(total_row, (list, tuple)) or len(total_row) != len(columns):
            raise ValueError("total_row must contain one value per field")
        rows.append(list(total_row))

    if layout not in {"data", "presentation"}:
        raise ValueError("table layout must be data or presentation")
    if layout == "presentation" and filterable:
        raise ValueError("presentation tables cannot be filtered; keep source data unmerged")
    body_columns = _body_columns(ws, body_columns, "A:{}".format(get_column_letter(len(columns))))
    first, last = _columns(body_columns)
    if last - first + 1 < len(columns):
        raise ValueError("table fields exceed body_columns; declare the widest body before building components")
    if any(len(values) != len(columns) for values in rows):
        raise ValueError("table rows must match the declared columns")
    for field in columns:
        span = field.get("span", 1)
        if type(span) is not int or span < 1:
            raise ValueError("field span must be a positive integer")
        if layout == "data" and span != 1:
            raise ValueError("data tables keep one column per field; use presentation for merged display")
    # Column widths are global: resize only before any cells or drawings are placed.
    empty_grid = fit_columns and not (getattr(ws, "_excel_body_columns", None) or ws.merged_cells or ws._charts or ws._images or
                                      any(c.value is not None or c.has_style for c in ws._cells.values()))
    if layout == "data" and empty_grid and not any(d.hidden for d in ws.column_dimensions.values()):
        _fit_data_columns(ws, first, last, columns, rows)
    needs = _field_widths(columns, rows)
    if layout == "presentation" and empty_grid and not any(d.hidden for d in ws.column_dimensions.values()):
        count = last - first + 1
        if sum(c.get("span", 1) for c in columns) > count:
            raise ValueError("field spans exceed body_columns")
        pixels = max(64, sum(needs) / count,
                     max((need / field["span"] for need, field in zip(needs, columns) if "span" in field), default=0))
        while sum(field.get("span", max(1, math.ceil(need / pixels))) for need, field in zip(needs, columns)) > count:
            pixels += 1
        for col in range(first, last + 1):
            ws.column_dimensions[get_column_letter(col)].width = math.ceil((pixels - 5) / 7 * 100) / 100
    colors = _sheet_theme(ws, theme)
    widths = _widths(ws, first, last)
    if layout == "presentation" and not any("span" in field for field in columns):
        # Every field needs visible space, even when all of its values are text.
        minimum_widths = [1] * len(columns)
        for values in rows:
            for index, value in enumerate(values):
                display = numeric_display(value, columns[index].get("number_format") or "General")
                if display is not None:
                    minimum_widths[index] = max(minimum_widths[index], numeric_width_px(display))
        planned = _card_columns(first, last, len(columns), widths, minimum_widths,
                                gap_columns=0, content_weights=needs)
        if planned is not None:
            columns = [dict(field, span=right - left + 1)
                       for field, (left, right) in zip(columns, planned)]
    ranges = []
    cursor = first
    for index in range(len(columns)):
        span = columns[index].get("span", 1)
        if type(span) is not int or span < 1:
            raise ValueError("field span must be a positive integer")
        if layout == "data" and span != 1:
            raise ValueError("data tables keep one column per field; use presentation for merged display")
        if layout == "presentation" and "span" not in columns[index] and index < len(columns) - 1:
            reserved = sum(c.get("span", 1) for c in columns[index + 1:])
            available = last - cursor + 1 - reserved
            span = 1
            while span < available and sum(widths[c] for c in range(cursor, cursor + span)) < needs[index]:
                span += 1
        if layout == "presentation" and index == len(columns) - 1:
            remaining = last - cursor + 1
            if "span" in columns[index] and span != remaining:
                raise ValueError("the last presentation field must fill the remaining body width")
            span = remaining
        if span < 1 or cursor + span - 1 > last - (len(columns) - index - 1):
            raise ValueError("field spans exceed body_columns; replan field widths before writing")
        ranges.append((cursor, cursor + span - 1))
        cursor += span
    field_widths = [sum(widths[c] for c in range(left, right + 1)) for left, right in ranges]
    # Validate before writing: expanding columns here would move earlier charts/blocks.
    for values in rows:
        for i, value in enumerate(values):
            display = numeric_display(value, columns[i].get("number_format") or "General")
            if display is not None and numeric_width_px(display) > field_widths[i]:
                raise ValueError("numeric display {!r} needs at least {}px including safety space in field {}; "
                                 "widen columns before building or increase its presentation span; do not shrink text".format(
                                     display, numeric_width_px(display), columns[i]["name"]))
    header_height = max(_height(_text_hint(c["name"]), field_widths[i], 10, 27)
                        for i, c in enumerate(columns))
    body_heights = []
    for values in rows:
        height = max(_height(_display_hint(v) if isinstance(_display_hint(v), str) else "", field_widths[i], 10, 24)
                     for i, v in enumerate(values))
        body_heights.append(min(409, math.ceil(height / 3) * 3))
    if layout == "presentation":
        # Align ordinary one/two-line rows within the block. Longer prose keeps
        # its own height so one lengthy note does not stretch the whole table.
        regular_height = max((height for height in body_heights if height <= 37), default=24)
        body_heights = [max(height, regular_height) for height in body_heights]
    heights = [min(409, math.ceil(header_height / 3) * 3)] + body_heights
    if leading_total:
        heights.insert(0, heights.pop())
    end = _reserve(ws, row, first, last, heights)
    bindings = []
    header_row = row + int(leading_total)
    header_tint = _component_header_tint(colors)
    for i, (left, right) in enumerate(ranges):
        cell = _merged_line(ws, header_row, left, right, columns[i]["name"], colors,
                            bold=True, fill=header_tint, color=colors["ink"], indent=1,
                            formula_colors=False)
        if cell.data_type == "f":
            bindings.append({"cell": cell.coordinate, "formula": cell.value})
        if layout == "presentation":
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for offset, values in enumerate(rows, 1):
        current = row if leading_total and offset == len(rows) else header_row + offset
        for i, value in enumerate(values):
            left, right = ranges[i]
            cell = _merged_line(ws, current, left, right, value, colors,
                                number_format=columns[i].get("number_format"),
                                bold=columns[i].get("row_header", layout == "presentation" and i == 0),
                                right=isinstance(value, (int, float, dict)), indent=1)
            if layout == "presentation":
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            fmt = columns[i].get("number_format") or "General"
            numeric = numeric_display(value, fmt) is not None or (
                isinstance(value, dict) and fmt != "General" and numeric_display(0, fmt) is not None)
            if numeric:
                cell.alignment = Alignment(horizontal="center" if layout == "presentation" else "right",
                                           vertical="center", wrap_text=False, indent=0)
            if isinstance(value, dict):
                bindings.append({"cell": cell.coordinate, "formula": value["formula"]})
    # Own table boundaries even when worksheet gridlines are hidden.
    line = Side(style="thin", color=colors["table_line"].lstrip("#"))
    header_line = Side(style="thin", color=colors["line"].lstrip("#"))
    for current in range(row, end + 1):
        for left, right in ranges:
            for col in range(left, right + 1):
                cell = ws.cell(current, col)
                if current == header_row:
                    cell.border = Border(bottom=header_line)
                elif layout == "data":
                    cell.border = Border(left=line, right=line, top=line, bottom=line)
                else:
                    cell.border = Border(bottom=line if current == end else Side())
                    if current > header_row and (current - header_row) % 2 == 0 and cell.fill.fill_type is None:
                        cell.fill = PatternFill("solid", fgColor=colors["stripe"].lstrip("#"))
    total_range = None
    if total_row is not None:
        table_last = ranges[-1][1]
        total_index = row if leading_total else end
        total_range = _range(first, total_index, table_last, total_index)
        top = Side(style="thin", color=colors["line"].lstrip("#"))
        bottom = Side(style="double", color=colors["line"].lstrip("#"))
        for col in range(first, table_last + 1):
            cell = ws.cell(total_index, col)
            cell.border = Border(top=top, bottom=bottom)
            cell.fill = PatternFill("solid", fgColor=colors["subtotal"].lstrip("#"))
            font = copy(cell.font)
            font.bold = True
            cell.font = font
    if filterable:
        ws.auto_filter.ref = _range(
            first, header_row, first + len(columns) - 1,
            end - int(total_row is not None and not leading_total),
        )
    result = _result(ws, "table", row, end, first, last, bindings)
    if total_range is not None:
        result["total_range"] = total_range
    result["table_layout"] = layout
    result["field_columns"] = [get_column_letter(left) for left, _ in ranges]
    result["field_ranges"] = [get_column_letter(left) + ":" + get_column_letter(right) for left, right in ranges]
    return result


# Public page entry point; import late so the canvas remains usable independently.
try:
    from .excel_dashboard import CardRow, Dashboard
except ImportError:
    from excel_dashboard import CardRow, Dashboard

__all__ = [
    "ASSETS", "CardRow", "DASHBOARD_COLUMN_WIDTH", "DASHBOARD_ICON_GAP_PX",
    "DASHBOARD_ICON_SIZE_PX", "DEFAULT_COLUMN_WIDTH_PIXELS", "DEFAULT_REPORT_THEME",
    "Dashboard", "FORMATS", "ReportColors", "SECTION_HEADING_MIN_HEIGHT_PT",
    "STANDALONE_METRIC_ICON_MAX_PX", "SUBTITLE_MIN_HEIGHT_PT", "TITLE_HEIGHT_PT",
    "add_bar", "add_calendar_grid", "add_chart", "add_chart_block", "add_chart_image",
    "add_chart_pair", "add_dashboard_canvas", "add_dashboard_overview", "add_gantt_grid",
    "add_highlight", "add_icon", "add_insights", "add_navigation",
    "add_posneg", "add_section_heading", "add_source_note", "add_status", "add_table",
    "add_title", "apply_chart_palette", "apply_explicit_chart_layout",
    "apply_workbook_layout", "brand_theme", "color_argb", "configure_dashboard",
    "configure_gantt_sheet", "configure_report_sheet", "configure_sheet", "contrast",
    "fit_chart_to_range", "format_for", "head_ink", "icon_kind", "is_tone_name",
    "load_report_template", "load_theme", "numeric_display", "numeric_width_px",
    "record_theme", "report_palette", "save_workbook", "set_internal_link",
    "stored_theme", "style_chart", "text_height_pt", "title_ink", "tone_colors",
    "validate_input", "workbook_theme",
]


def __getattr__(name):
    for mod in (_core, _cal_gantt):
        if hasattr(mod, name):
            return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
