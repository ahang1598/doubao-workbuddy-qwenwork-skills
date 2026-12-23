"""Calendar and Gantt worksheet builders."""

import math
import re
from copy import copy
from datetime import date, datetime

from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries
from openpyxl.utils.datetime import to_excel

try:
    from .excel_component_core import (
        _body_columns, _column_width_pixels, _columns, _component_header_tint,
        _height, _internal_link_target, _merged_line, _put, _range, _reserve,
        _result, _sheet_theme, _title_width, _widths, configure_sheet,
        contrast, numeric_width_px, set_internal_link,
    )
except ImportError:
    from excel_component_core import (
        _body_columns, _column_width_pixels, _columns, _component_header_tint,
        _height, _internal_link_target, _merged_line, _put, _range, _reserve,
        _result, _sheet_theme, _title_width, _widths, configure_sheet,
        contrast, numeric_width_px, set_internal_link,
    )


def _calendar_date_expression(value, epoch):
    if isinstance(value, (date, datetime)):
        return str(to_excel(value.date() if isinstance(value, datetime) else value, epoch=epoch))
    if isinstance(value, dict) and isinstance(value.get("formula"), str) and value["formula"].startswith("="):
        expression = value["formula"][1:].strip()
        if expression:
            return expression
    raise ValueError("calendar dates must be dates or formula references")


def _calendar_links(ws, start_month, months, date_links):
    if not isinstance(start_month, date) or not isinstance(date_links, dict):
        raise ValueError("date_links needs a concrete start_month date and a date-to-target mapping; rebuild navigation when changing months")
    month_index = start_month.year * 12 + start_month.month - 1
    starts = [date((month_index + i) // 12, (month_index + i) % 12 + 1, 1)
              for i in range(months)]
    links = {}
    for day, target in date_links.items():
        if isinstance(day, datetime):
            day = day.date()
        if not isinstance(day, date) or not isinstance(target, dict) or "sheet" not in target:
            raise ValueError("date_links maps dates to {sheet, cell} targets")
        if day in links:
            raise ValueError("date_links contains duplicate calendar dates")
        _internal_link_target(ws, target["sheet"], target.get("cell", "A1"))
        links[day] = target
    return starts, links


def _contrast_fg(ink_rgb, bg_rgb):
    if contrast(ink_rgb, bg_rgb) >= 4.5:
        return ink_rgb
    best_fg, best_ratio = ink_rgb, contrast(ink_rgb, bg_rgb)
    for candidate in ("FFFFFF", "111827"):
        ratio = contrast(candidate, bg_rgb)
        if ratio > best_ratio:
            best_fg, best_ratio = candidate, ratio
    return best_fg


def add_calendar_grid(ws, row, start_month, months, months_per_row=3,
                      target_date=None, body_columns=None, theme=None, week_start=1,
                      date_links=None, day_rules=()):
    """Build month grids with optional countdowns and native date navigation.

    start_month controls the first displayed month. The fixed months capacity is
    laid out left to right with seven columns and six week slots per month.
    date_links uses a concrete month window, text labels and hidden real dates.
    """
    if type(months) is not int or months < 1 or type(months_per_row) is not int or months_per_row < 1:
        raise ValueError("calendar month counts must be positive integers")
    if type(week_start) is not int or not 1 <= week_start <= 7:
        raise ValueError("calendar week_start must be 1 (Monday) through 7 (Sunday)")
    # Rules are relative to each month's top-left real date, including linked grids.
    day_rules = tuple(day_rules)
    rule_theme = _sheet_theme(ws, theme) if day_rules else None
    for expression, role in day_rules:
        color = rule_theme.get(role)
        if (not isinstance(expression, str) or "{date}" not in expression
                or not isinstance(color, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", color)):
            raise ValueError("day_rules need a formula containing {date} and a theme role")
    linked = date_links is not None
    per_row = min(months, months_per_row)
    column_count = per_row * 7 + per_row - 1
    if column_count > 16384:
        raise ValueError("calendar exceeds available columns")
    start_expression = _calendar_date_expression(start_month, ws.parent.epoch)
    target_expression = _calendar_date_expression(target_date, ws.parent.epoch) if target_date is not None else None
    body_columns = _body_columns(ws, body_columns, "A:" + get_column_letter(column_count))
    first, last = _columns(body_columns)
    if last > 16384 or last - first + 1 != column_count:
        raise ValueError("calendar body needs seven columns per month and one column between months")
    helper_first = last + 2
    helper_last = helper_first + per_row * 7 - 1
    if linked:
        if helper_last > 16384:
            raise ValueError("calendar date helpers exceed available columns")
        visible_helpers = set(range(helper_first, helper_last + 1))
        for dimension in ws.column_dimensions.values():
            if dimension.hidden:
                dimension.reindex()
                visible_helpers.difference_update(range(dimension.min, dimension.max + 1))
        for cell in ws._cells.values():
            if cell.column in visible_helpers and (cell.value is not None or cell.has_style):
                raise ValueError("calendar date helper columns are already in use")
        if any(area.min_col <= col <= area.max_col
               for area in ws.merged_cells.ranges for col in visible_helpers):
            raise ValueError("calendar date helper columns contain a visible merged range")
    widths = _widths(ws, first, last)
    day_columns = [first + month * 8 + day for month in range(per_row) for day in range(7)]
    if min(widths[col] for col in day_columns) < numeric_width_px("31日" if linked else "31"):
        raise ValueError("calendar date columns are too narrow for two-digit days")
    day_stride = 2 if target_expression is not None else 1
    block_rows = 2 + 6 * day_stride
    bands = (months + per_row - 1) // per_row
    if type(row) is not int or row < 1 or row + bands * (block_rows + 1) - 2 > 1048576:
        raise ValueError("calendar exceeds available rows")
    month_starts, links = _calendar_links(ws, start_month, months, date_links) if linked else ([], {})
    heights = []
    for band in range(bands):
        if band:
            heights.append(10)
        heights.extend([22, 19] + [20] * (6 * day_stride))
    end = _reserve(ws, row, first, last, heights)
    if linked:
        for col in range(helper_first, helper_last + 1):
            ws.column_dimensions[get_column_letter(col)].hidden = True
    colors = _sheet_theme(ws, theme)
    cal_tint = _component_header_tint(colors)
    strong_line = Side(style="thin", color=colors["line"].lstrip("#"))
    soft_line = Side(style="thin", color=colors["table_line"].lstrip("#"))
    ink_rgb = colors["ink"].lstrip("#")
    target_fg = (
        "FFFFFF"
        if contrast("FFFFFF", colors["accent"].lstrip("#")) >= contrast(ink_rgb, colors["accent"].lstrip("#"))
        else ink_rgb
    )
    months_out, bindings = [], []
    for index in range(months):
        top = row + (index // per_row) * (block_rows + 1)
        left = first + (index % per_row) * 8
        month_cell = "${}${}".format(get_column_letter(left), top)
        month_formula = '=IF(ISNUMBER({0}),DATE(YEAR({0}),MONTH({0})+{1},1),"")'.format(start_expression, index)
        month_value = month_starts[index] if linked else {"formula": month_formula}
        _merged_line(ws, top, left, left + 6, month_value, colors,
                     fill=cal_tint, color=colors["accent"], bold=True,
                     number_format="yyyy年m月", indent=0, formula_colors=False)
        ws.cell(top, left).alignment = Alignment(horizontal="center", vertical="center")
        for col_i in range(left, left + 7):
            ws.cell(top, col_i).border = Border(bottom=strong_line)
        if not linked:
            bindings.append({"cell": ws.cell(top, left).coordinate, "formula": month_formula})
        weekdays = ("一", "二", "三", "四", "五", "六", "日")
        weekdays = weekdays[week_start - 1:] + weekdays[:week_start - 1]
        for offset, weekday in enumerate(weekdays):
            cell = _put(ws, top + 1, left + offset, weekday, colors,
                        fill=colors["stripe"], color=colors["muted"], bold=True, indent=0, formula_colors=False)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = Border(bottom=soft_line)
        date_cells, countdown_cells, display_cells, link_cells = [], [], [], []
        first_weekday = (month_starts[index].weekday() - week_start + 1) % 7 if linked else 0
        for offset in range(42):
            date_row = top + 2 + (offset // 7) * day_stride
            col = left + offset % 7
            candidate = "{0}-MOD(WEEKDAY({0},2)-{1},7)+{2}".format(month_cell, week_start, offset)
            formula = '=IF(ISNUMBER({0}),IF(MONTH({1})=MONTH({0}),{1},""),"")'.format(month_cell, candidate)
            if linked:
                ordinal = month_starts[index].toordinal() - first_weekday + offset
                day = date.fromordinal(ordinal) if date.min.toordinal() <= ordinal <= date.max.toordinal() else None
                day = day if day is not None and (day.year, day.month) == (month_starts[index].year, month_starts[index].month) else None
                data_col = helper_first + (index % per_row) * 7 + offset % 7
                date_cell = _put(ws, date_row, data_col, day, colors,
                                 number_format="yyyy-mm-dd", formula_colors=False)
                label = "{}日".format(day.day) if day else None
                cell = _put(ws, date_row, col, label, colors, indent=0, formula_colors=False)
                if day in links:
                    target = links[day]
                    set_internal_link(cell, target["sheet"], display=label, target_cell=target.get("cell", "A1"))
                    font = copy(cell.font)
                    font.color, font.underline = colors["accent"].lstrip("#"), "single"
                    cell.font = font
                    link_cells.append(cell.coordinate)
                    bindings.append({"cell": cell.coordinate, "date_cell": date_cell.coordinate,
                                     "date": day.isoformat(), "location": cell.hyperlink.location})
            else:
                cell = _put(ws, date_row, col, {"formula": formula}, colors,
                            number_format="d", indent=0, formula_colors=False)
                date_cell = cell
                bindings.append({"cell": cell.coordinate, "formula": formula})
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=False)
            date_cells.append(date_cell.coordinate)
            display_cells.append(cell.coordinate)
            if target_expression is not None:
                countdown = '=IF(ISNUMBER({0}),IF(ISNUMBER({1}),IF({0}<=INT({1}),TEXT(INT({1})-{0},"0")&"天",""),""),"")'.format(date_cell.coordinate, target_expression)
                note = _put(ws, date_row + 1, col, {"formula": countdown}, colors,
                            size=8, color=colors["muted"], indent=0, formula_colors=False)
                note.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                countdown_cells.append(note.coordinate)
                bindings.append({"cell": note.coordinate, "formula": countdown})
        date_area = " ".join(_range(left, top + 2 + week * day_stride,
                                    left + 6, top + 2 + week * day_stride) for week in range(6))
        anchor = date_cells[0]
        if target_expression is not None:
            rule = 'IF(ISNUMBER({0}),{1}="0天",FALSE)'.format(anchor, countdown_cells[0])
            accent_hex = colors["accent"].lstrip("#")
            ws.conditional_formatting.add(date_area, FormulaRule(
                formula=[rule],
                fill=PatternFill("solid", fgColor=accent_hex, bgColor=accent_hex),
                font=Font(color=target_fg, bold=True),
                stopIfTrue=True,
            ))
        input_hex = colors["input_fill"].lstrip("#")
        ws.conditional_formatting.add(date_area, FormulaRule(
            formula=['IF(ISNUMBER({0}),{0}=TODAY(),FALSE)'.format(anchor)],
            fill=PatternFill("solid", fgColor=input_hex, bgColor=input_hex),
            stopIfTrue=True,
        ))
        for expression, role in day_rules:
            cleaned_expr = expression.strip().lstrip("=").strip()
            formula = 'IF(ISNUMBER({}),{},FALSE)'.format(anchor, cleaned_expr.replace("{date}", anchor))
            role_rgb = colors[role].lstrip("#")
            rule_fg = _contrast_fg(ink_rgb, role_rgb)
            ws.conditional_formatting.add(date_area, FormulaRule(
                formula=[formula],
                fill=PatternFill("solid", fgColor=role_rgb, bgColor=role_rgb),
                font=Font(color=rule_fg),
                stopIfTrue=True,
            ))
        cal_hex = cal_tint.lstrip("#")
        ws.conditional_formatting.add(date_area, FormulaRule(
            formula=['IF(ISNUMBER({0}),WEEKDAY({0},2)>5,FALSE)'.format(anchor)],
            fill=PatternFill("solid", fgColor=cal_hex, bgColor=cal_hex),
            stopIfTrue=True,
        ))
        months_out.append({"month_cell": ws.cell(top, left).coordinate,
                           "occupied_range": _range(left, top, left + 6, top + block_rows - 1),
                           "date_cells": date_cells, "countdown_cells": countdown_cells,
                           "display_cells": display_cells, "link_cells": link_cells})
    result = _result(ws, "calendar", row, end, first, last, bindings=bindings)
    result.update({"month_blocks": months_out, "months": months, "months_per_row": per_row})
    if linked:
        result["date_helper_range"] = _range(helper_first, row, helper_last, end)
    return result


def configure_gantt_sheet(ws, periods, info_widths, cell_size_px=27, title=None, theme=None):
    """Configure an empty sheet with independent text columns and compact date cells."""
    if type(periods) is not int or periods < 1 or not info_widths:
        raise ValueError("gantt needs periods and information-column widths (including status)")
    if isinstance(cell_size_px, bool) or not isinstance(cell_size_px, (int, float)) or not 24 <= cell_size_px <= 48:
        raise ValueError("gantt cell_size_px must be between 24 and 48 pixels")
    if any(isinstance(width, bool) or not isinstance(width, (int, float)) or not math.isfinite(width)
           or not 1 <= width <= 255 for width in info_widths):
        raise ValueError("information-column widths must be between 1 and 255")
    last = len(info_widths) + periods
    if last > 16379:
        raise ValueError("gantt exceeds available columns including helpers")
    date_width = (cell_size_px - 5) / 7
    total_width = sum(_column_width_pixels(width) for width in info_widths) + periods * _column_width_pixels(date_width)
    if title is not None and _title_width(title) > total_width:
        raise ValueError("title exceeds gantt width; shorten it or widen information columns, not date cells")
    body = configure_sheet(ws, body_columns="A:" + get_column_letter(last),
                           column_width=date_width, theme=theme)
    for index, width in enumerate(info_widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = width
    ws._excel_gantt_cell_px = cell_size_px
    return body


def _gantt_start_columns(widths, first, last):
    """Fit two controls inside the information columns, planning width increases."""
    spans, resized = [], {}
    left = first
    for text, limit in (("起始日期", last - 1), ("8888-88-88", last)):
        required = math.ceil(numeric_width_px(text) * 1.08) + 12
        available = 0
        for right in range(left, limit + 1):
            available += widths[right]
            if available >= required:
                break
        if available < required:
            width = math.ceil((widths[right] + required - available - 5) / 7 * 100) / 100
            resized[right] = width
            widths[right] = _column_width_pixels(width)
        spans.append((left, right))
        left = right + 1
    return spans, resized


def _gantt_start_formula(timeline_start, step_days, epoch):
    if isinstance(timeline_start, dict):
        expr = timeline_start["formula"][1:].strip()
        if step_days == 7:
            return '=IF(ISNUMBER({0}),INT({0})-WEEKDAY(INT({0}),2)+1,"")'.format(expr)
        return '=IF(ISNUMBER({0}),INT({0}),"")'.format(expr)
    start_date = timeline_start.date() if isinstance(timeline_start, datetime) else timeline_start
    expr = str(to_excel(start_date, epoch=epoch))
    if step_days == 7:
        return '=IF(ISNUMBER({0}),{0}-WEEKDAY({0},2)+1,"")'.format(expr)
    return '=IF(ISNUMBER({0}),{0},"")'.format(expr)


def add_gantt_grid(ws, row, task_sheet, task_range, columns, timeline_start,
                   periods, step_days=1, body_columns=None, theme=None,
                   status_colors=None, display_columns=None, display_values=None,
                   merge_repeated=True, show_start_input=False):
    """Build a formula-linked date grid; task dates/status remain in the source table.

    columns maps label/start/end/status and optional owner/actual to source columns.
    display_columns contains {name, column}; status is appended automatically.
    display_values maps formula source coordinates to display text for sizing. task_range
    includes reserved input rows, but excludes the source header and totals.
    timeline_start is a date or {"formula": "='Parameters'!$B$2"}.
    show_start_input adds a single-row date control in the information-column
    corner, widening information columns if needed. Existing calls keep their layout.
    """
    if type(merge_repeated) is not bool:
        raise ValueError("merge_repeated must be a boolean")
    if type(show_start_input) is not bool:
        raise ValueError("show_start_input must be a boolean")
    source = ws.parent[task_sheet]
    bounds = range_boundaries(task_range)
    if (None in bounds or bounds[0] > bounds[2] or bounds[1] > bounds[3]
            or min(bounds) < 1 or bounds[2] > 16384 or bounds[3] > 1048576):
        raise ValueError("gantt task_range must be a bounded forward range")
    if type(periods) is not int or periods < 1 or type(step_days) is not int or step_days not in (1, 7):
        raise ValueError("gantt needs positive periods and a day/week step of 1 or 7")
    if not isinstance(timeline_start, (date, datetime)) and not (
            isinstance(timeline_start, dict) and isinstance(timeline_start.get("formula"), str)
            and timeline_start["formula"].startswith("=")
            and timeline_start["formula"][1:].strip()):
        raise ValueError("timeline_start must be a date or a formula reference")
    fields = ("label", "start", "end", "status")
    for field in fields:
        col = columns.get(field)
        if not isinstance(col, str) or not re.fullmatch(r"[A-Z]{1,3}", col):
            raise ValueError("gantt columns needs label/start/end/status column letters")
        number = range_boundaries(col + ":" + col)[0]
        if not bounds[0] <= number <= bounds[2]:
            raise ValueError("gantt source column is outside task_range")
    fields_to_show = display_columns if display_columns is not None else (
        [{"name": "项目名称", "column": columns["label"]}] +
        ([{"name": "负责人", "column": columns["owner"]}] if columns.get("owner") else []))
    if not fields_to_show:
        raise ValueError("gantt needs at least one descriptive column")
    fields_to_show = [dict(field) for field in fields_to_show]
    for field in fields_to_show:
        col = field.get("column")
        if not field.get("name") or not isinstance(col, str) or not re.fullmatch(r"[A-Z]{1,3}", col):
            raise ValueError("gantt display columns need a name and source column")
        if not bounds[0] <= range_boundaries(col + ":" + col)[0] <= bounds[2]:
            raise ValueError("gantt display column is outside task_range")
        if col in (columns["start"], columns["end"], columns["status"], columns.get("actual")):
            raise ValueError("keep dates in the source table; status is appended automatically")
    if fields_to_show[0]["column"] != columns["label"]:
        raise ValueError("the first gantt display column must be the task label")
    actual_col = columns.get("actual")
    if actual_col is not None and (
        not isinstance(actual_col, str)
        or not re.fullmatch(r"[A-Z]{1,3}", actual_col)
        or not bounds[0] <= range_boundaries(actual_col + ":" + actual_col)[0] <= bounds[2]
    ):
        raise ValueError("gantt actual completion column is outside task_range")
    display_values = display_values or {}
    if not isinstance(display_values, dict) or any(not isinstance(v, str) for v in display_values.values()):
        raise ValueError("gantt display_values must map source coordinates to display text")
    fields_to_show.append({"name": "当前状态", "column": columns["status"]})
    colors = _sheet_theme(ws, theme)
    states = status_colors or {"未开始": "E5E7EB", "进行中": "B3E0FE", "已完成": "96D3A2", "延期": "F4B3B3"}
    if not states or any(not isinstance(k, str) or not k or not isinstance(v, str)
                         or not re.fullmatch(r"#?[0-9A-Fa-f]{6}", v) for k, v in states.items()):
        raise ValueError("status_colors must map nonempty status names to six-digit colors")
    body_columns = _body_columns(ws, body_columns,
                                 "A:" + get_column_letter(periods + len(fields_to_show)))
    first, last = _columns(body_columns)
    if last - first + 1 != periods + len(fields_to_show):
        raise ValueError("gantt body needs display columns plus status plus one column per period")
    widths = _widths(ws, first, last)
    date_first = first + len(fields_to_show)
    if min(widths[c] for c in range(date_first, last + 1)) < 20:
        raise ValueError("gantt date columns need at least 20px")
    component_row = row
    resized_columns = {}
    if show_start_input:
        spans, resized_columns = _gantt_start_columns(widths, first, date_first - 1)
        (label_first, label_last), (input_first, input_last) = spans
    header_row, start_row = row + 2, row + 3
    last_row = start_row + bounds[3] - bounds[1]
    helper_first = last + 2
    if helper_first + 3 > 16384:
        raise ValueError("no space for gantt date helpers")
    visible_helpers = set(range(helper_first, helper_first + 4))
    for dimension in ws.column_dimensions.values():
        if dimension.hidden:
            dimension.reindex()
            visible_helpers.difference_update(range(dimension.min, dimension.max + 1))
    for cell in ws._cells.values():
        if (helper_first <= cell.column <= helper_first + 3 and cell.value is not None
                and (cell.column in visible_helpers or start_row <= cell.row <= last_row)):
            raise ValueError("gantt date helper area already contains content in columns to hide; choose empty columns")
    for merged in ws.merged_cells.ranges:
        if (merged.min_col <= helper_first + 3 and merged.max_col >= helper_first
                and (any(merged.min_col <= col <= merged.max_col for col in visible_helpers)
                     or merged.min_row <= last_row and merged.max_row >= start_row)):
            raise ValueError("gantt date helper columns intersect a merged range")
    # A vertically merged label uses the height of the whole group, not every row.
    label_spans = {}
    if merge_repeated:
        def literal(col, source_row):
            cell = source[col + str(source_row)]
            if cell.data_type == "f" or cell.value is None or isinstance(cell.value, str) and not cell.value.strip():
                return None
            return (type(cell.value), cell.value)
        for i, field in enumerate(fields_to_show):
            if i != 0 and field["column"] != columns.get("owner"):
                continue
            source_row = bounds[1]
            while source_row <= bounds[3]:
                project = literal(columns["label"], source_row)
                value = literal(field["column"], source_row)
                end_row = source_row
                if project is not None and value is not None:
                    while end_row < bounds[3] and literal(columns["label"], end_row + 1) == project and literal(field["column"], end_row + 1) == value:
                        end_row += 1
                for grouped_row in range(source_row, end_row + 1):
                    label_spans[i, grouped_row] = end_row - source_row + 1
                source_row = end_row + 1
    cell_height = round(getattr(ws, "_excel_gantt_cell_px", 27) * 72 / 96)
    heights = [22, 19, 22]
    for source_row in range(bounds[1], bounds[3] + 1):
        measured = []
        for i, field in enumerate(fields_to_show):
            cell = source[field["column"] + str(source_row)]
            # Formula text is never a display value. Unknown/blank labels stay compact.
            text = display_values.get(cell.coordinate, "") if cell.data_type == "f" else str(cell.value or "")
            measured.append(_height(text, widths[first + i]) / label_spans.get((i, source_row), 1) if text else cell_height)
        heights.append(max([cell_height] + measured))
    heights.append(22)
    end = _reserve(ws, component_row, first, last, heights)
    for col, width in resized_columns.items():
        ws.column_dimensions[get_column_letter(col)].width = width
    start_input = None
    if show_start_input:
        _merged_line(ws, row, label_first, label_last, "起始日期", colors,
                     bold=True, indent=0, formula_colors=False)
        input_value = timeline_start.date() if isinstance(timeline_start, datetime) else timeline_start
        if isinstance(timeline_start, dict):
            expression = timeline_start["formula"][1:].strip()
            input_value = {"formula": '=IF({0}="","",{0})'.format(expression)}
        cell = _merged_line(ws, row, input_first, input_last, input_value, colors,
                            bold=True, fill=colors["input_fill"], color=colors["input"],
                            number_format="yyyy-mm-dd", indent=0, formula_colors=False)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=False)
        start_input = {"cell": cell.coordinate,
                       "range": _range(input_first, row, input_last, row),
                       "label_range": _range(label_first, row, label_last, row),
                       "placement": "corner"}
        timeline_start = {"formula": "=${}${}".format(get_column_letter(input_first), row)}
    quoted_source = "'{}'".format(task_sheet.replace("'", "''"))

    def put_center(r, c, value, **kw):
        cell = _put(ws, r, c, value, colors, indent=0, formula_colors=False, **kw)
        ws.cell(r, c).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    gantt_tint = _component_header_tint(colors)
    gantt_tint_fill = PatternFill("solid", fgColor=gantt_tint.lstrip("#"))
    gantt_strong = Side(style="thin", color=colors["line"].lstrip("#"))
    gantt_soft = Side(style="thin", color=colors["table_line"].lstrip("#"))
    gantt_strong_border = Border(bottom=gantt_strong)
    gantt_soft_border = Border(bottom=gantt_soft)
    grid_border = Border(left=gantt_soft, right=gantt_soft, top=gantt_soft, bottom=gantt_soft)
    for i, field in enumerate(fields_to_show):
        cell = _put(ws, header_row, first + i, field["name"], colors,
                    fill=gantt_tint, color=colors["ink"], bold=True, formula_colors=False)
        cell.border = gantt_strong_border
    for index, col in enumerate(range(date_first, last + 1)):
        if index == 0:
            formula = _gantt_start_formula(timeline_start, step_days, ws.parent.epoch)
        else:
            previous = "{}{}".format(get_column_letter(col - 1), header_row)
            formula = '=IF(ISNUMBER({0}),{0}+{1},"")'.format(previous, step_days)
        ref = "{}{}".format(get_column_letter(col), header_row)
        date_fmt = "m/d" if step_days == 7 else "d"
        put_center(header_row, col, {"formula": formula}, number_format=date_fmt, fill=colors["stripe"], color=colors["ink"])
        ws.cell(header_row, col).border = gantt_strong_border
        if step_days == 7:
            sub_label = '=IF(ISNUMBER({0}),"W"&WEEKNUM({0},2),"")'.format(ref)
        else:
            sub_label = '=IF(ISNUMBER({0}),CHOOSE(WEEKDAY({0},2),"一","二","三","四","五","六","日"),"")'.format(ref)
        put_center(row + 1, col, {"formula": sub_label}, fill=colors["stripe"], color=colors["muted"])
        ws.cell(row + 1, col).border = gantt_soft_border
    week_span = 7 if step_days == 1 else 1
    for col in range(date_first, last + 1, week_span):
        right = min(last, col + week_span - 1)
        if right > col:
            ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=right)
        left_ref = "{}{}".format(get_column_letter(col), header_row)
        right_ref = "{}{}".format(get_column_letter(right), header_row)
        if step_days == 7:
            formula = '=IF(ISNUMBER({0}),TEXT({0},"m月"),"")'.format(left_ref)
        elif right == col:
            formula = '=IF(ISNUMBER({0}),TEXT({0},"m/d"),"")'.format(left_ref)
        else:
            formula = '=IF(ISNUMBER({0}),TEXT({0},"m/d")&"—"&TEXT({1},"m/d"),"")'.format(left_ref, right_ref)
        put_center(row, col, {"formula": formula}, fill=gantt_tint, color=colors["accent"], bold=True)
        for col_i in range(col, right + 1):
            ws.cell(row, col_i).fill = gantt_tint_fill
            ws.cell(row, col_i).border = gantt_soft_border
    for i in range(4):
        ws.column_dimensions[get_column_letter(helper_first + i)].hidden = True
    for offset, source_row in enumerate(range(bounds[1], bounds[3] + 1)):
        target_row = start_row + offset
        for i, field in enumerate(fields_to_show):
            reference = "{}!${}${}".format(quoted_source, field["column"], source_row)
            _put(ws, target_row, first + i, {"formula": '=IF({0}="","",{0})'.format(reference)}, colors,
                 bold=i == 0, formula_colors=False)
        for i, source_col in enumerate((columns["start"], columns["end"], actual_col, columns["label"])):
            if source_col:
                reference = "{}!${}${}".format(quoted_source, source_col, source_row)
                _put(ws, target_row, helper_first + i, {"formula": '=IF({0}="","",{0})'.format(reference)}, colors)
        actual = "${}{}".format(get_column_letter(helper_first + 2), target_row)
        label = "${}{}".format(get_column_letter(helper_first + 3), target_row)
        for col in range(date_first, last + 1):
            day = "{}${}".format(get_column_letter(col), header_row)
            formula = (
                '=IF(AND(ISNUMBER({2}),ISNUMBER({1}),{0}<>""),IF(AND({1}>={2},{1}<{2}+{3}),"●",""),"")'
                .format(label, actual, day, step_days)
            )
            put_center(target_row, col, {"formula": formula}, color=colors["accent"])
            ws.cell(target_row, col).border = grid_border
    merged_groups = []
    if merge_repeated:
        def source_key(col, source_row):
            cell = source[col + str(source_row)]
            value = cell.value
            # Display hints are examples, not proof that formula results are equal.
            if cell.data_type == "f" or value is None or isinstance(value, str) and not value.strip():
                return None
            return (type(value), value)

        def merge_run(col, top, bottom):
            if top >= bottom:
                return
            ws.merge_cells(start_row=top, start_column=col, end_row=bottom, end_column=col)
            ws.cell(top, col).alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            merged_groups.append(_range(col, top, col, bottom))

        owner_indexes = [i for i, field in enumerate(fields_to_show[:-1])
                         if columns.get("owner") and field["column"] == columns["owner"]]
        source_row = bounds[1]
        while source_row <= bounds[3]:
            project = source_key(columns["label"], source_row)
            group_end = source_row
            if project is not None:
                while group_end < bounds[3] and source_key(columns["label"], group_end + 1) == project:
                    group_end += 1
                merge_run(first, start_row + source_row - bounds[1], start_row + group_end - bounds[1])
                for owner_index in owner_indexes:
                    owner_row = source_row
                    while owner_row <= group_end:
                        owner = source_key(columns["owner"], owner_row)
                        owner_end = owner_row
                        if owner is not None:
                            while owner_end < group_end and source_key(columns["owner"], owner_end + 1) == owner:
                                owner_end += 1
                            merge_run(first + owner_index, start_row + owner_row - bounds[1],
                                      start_row + owner_end - bounds[1])
                        owner_row = owner_end + 1
            source_row = group_end + 1

    timeline_range = _range(date_first, start_row, last, last_row)
    status_col = date_first - 1
    status_range = _range(status_col, start_row, status_col, last_row)
    label, start, finish, status = [
        "${}{}".format(get_column_letter(c), start_row)
        for c in (helper_first + 3, helper_first, helper_first + 1, status_col)
    ]
    day = "{}${}".format(get_column_letter(date_first), header_row)
    conditional_rules, status_rules = [], []
    for state, color in states.items():
        escaped = state.replace('"', '""')
        formula = 'IF(ISNUMBER({3}),AND({0}<>"",ISNUMBER({1}),ISNUMBER({2}),{1}<={2},{3}<={2},{3}+{4}>{1},{5}="{6}"),FALSE)'.format(label, start, finish, day, step_days, status, escaped)
        status_formula = 'AND({0}<>"",{1}="{2}")'.format(label, status, escaped)
        rgb = color.lstrip("#")
        ink_rgb = colors["ink"].lstrip("#")
        status_fg = _contrast_fg(ink_rgb, rgb)
        for target, expression, records in (
            (timeline_range, formula, conditional_rules),
            (status_range, status_formula, status_rules),
        ):
            ws.conditional_formatting.add(
                target,
                FormulaRule(
                    formula=[expression],
                    fill=PatternFill("solid", fgColor=rgb, bgColor=rgb),
                    font=Font(color=status_fg),
                    stopIfTrue=True,
                ),
            )
            records.append({"formula": expression, "color": rgb.upper()})
    _merged_line(ws, end, first, last, "色带＝计划排期；●＝实际完成日；" + " / ".join(states), colors, color=colors["muted"])
    bindings = [{"cell": cell.coordinate, "formula": cell.value}
                for cells in ws.iter_rows(min_row=component_row, max_row=end, min_col=first, max_col=last)
                for cell in cells if cell.data_type == "f"]
    result = _result(ws, "gantt", component_row, end, first, last, bindings=bindings)
    helper_bindings = [
        {"cell": c.coordinate, "formula": c.value}
        for cells in ws.iter_rows(
            min_row=start_row, max_row=last_row,
            min_col=helper_first, max_col=helper_first + 3,
        )
        for c in cells if c.data_type == "f"
    ]
    result.update({"group_fields": [{"source_column": field["column"],
                                     "target_column": get_column_letter(first + i),
                                     "role": "project" if i == 0 else "owner"}
                                    for i, field in enumerate(fields_to_show[:-1])
                                    if i == 0 or columns.get("owner") == field["column"]],
                   "merged_groups": merged_groups,
                   "helper_range": _range(helper_first, start_row, helper_first + 3, last_row),
                   "helper_bindings": helper_bindings,
                   "timeline_range": timeline_range, "status_range": status_range,
                   "start_input": start_input, "task_start_row": start_row,
                   "grid_range": _range(first, row, last, end),
                   "date_header_row": header_row, "periods": periods, "step_days": step_days,
                   "source_range": "{}!{}".format(quoted_source, task_range),
                   "conditional_rules": conditional_rules, "status_conditional_rules": status_rules})
    return result

