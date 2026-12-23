"""Dashboard canvas renderer and legacy overview compatibility entry point."""

import math
from copy import copy

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

try:
    from .excel_component_core import (
        title_ink, DASHBOARD_ICON_GAP_PX, DASHBOARD_ICON_SIZE_PX,
        _body_columns, _columns, _fits_standalone_icon, _heading_text,
        _height, _inset_two_cell_anchor, _internal_link_target, _kpi_value_height, _merged_line, _normalize_back,
        _range, _reserve, _result, _sheet_theme, _soft_header_tint, _text_hint,
        _widths, _write_navigation_link, numeric_display, report_palette,
        set_internal_link, style_chart,
    )
    from .excel_design_controls import (
        add_bar, add_highlight, add_icon, add_posneg, add_status, format_for,
        icon_kind, is_tone_name, normalize_kind, tone_colors, validate_input,
    )
except ImportError:
    from excel_component_core import (
        title_ink, DASHBOARD_ICON_GAP_PX, DASHBOARD_ICON_SIZE_PX,
        _body_columns, _columns, _fits_standalone_icon, _heading_text,
        _height, _inset_two_cell_anchor, _internal_link_target, _kpi_value_height, _merged_line, _normalize_back,
        _range, _reserve, _result, _sheet_theme, _soft_header_tint, _text_hint,
        _widths, _write_navigation_link, numeric_display, report_palette,
        set_internal_link, style_chart,
    )
    from excel_design_controls import (
        add_bar, add_highlight, add_icon, add_posneg, add_status, format_for,
        icon_kind, is_tone_name, normalize_kind, tone_colors, validate_input,
    )


def _looks_like_expr(value):
    return isinstance(value, str) and any(ch in value for ch in "=<>+-*/()!{}0123456789")


def _normalize_metric_warn(warn):
    if not warn:
        return []
    if isinstance(warn, str):
        return [(warn, "danger")]
    if isinstance(warn, (tuple, list)) and len(warn) == 2 and isinstance(warn[0], str):
        if is_tone_name(warn[1]):
            return [(warn[0], warn[1])]
        if isinstance(warn[1], str) and not _looks_like_expr(warn[1]):
            return [(warn[0], "danger")]
    rules = []
    for entry in warn:
        if isinstance(entry, str):
            rules.append((entry, "danger"))
        elif isinstance(entry, (tuple, list)) and len(entry) >= 1 and entry[0]:
            tone = entry[1] if len(entry) > 1 and is_tone_name(entry[1]) else "danger"
            rules.append((entry[0], tone))
    return rules


def add_dashboard_canvas(ws, area, panels, row_height=19, theme=None, *, title=None, subtitle="", compact=True,
                         gutter_rows=None, gutter_px=None, pill=None, back=None, separators=None,
                         banner_padding=False):
    """Paint a dashboard grid and render independent cards within explicit rectangles.

    Each card has a range, title, and blocks. A chart block takes a native chart;
    a table block takes rows and optional field_spans, header and number_formats.
    Layout coordinates are absolute, including blank rows/columns used as gutters.
    """
    from openpyxl.worksheet.cell_range import CellRange

    canvas = CellRange(area)
    colors = _sheet_theme(ws, theme)
    body = _body_columns(ws, None, get_column_letter(canvas.min_col) + ":" + get_column_letter(canvas.max_col))
    if _columns(body) != (canvas.min_col, canvas.max_col):
        raise ValueError("canvas must span the configured body columns")
    widths = _widths(ws, canvas.min_col, canvas.max_col)
    # Outside cards a compact grid needs only a visible gutter, not a full text row.
    base_height = min(row_height, 9) if compact else row_height
    if gutter_px is not None:
        if isinstance(gutter_px, bool) or not math.isfinite(gutter_px) or gutter_px <= 0:
            raise ValueError("gutter_px must be finite and positive")
        base_height = max(1, math.floor(gutter_px*72/96+.5))
    heights = [base_height] * (canvas.max_row - canvas.min_row + 1)
    gutter_rows = set(gutter_rows or ())
    if any(type(r) is not int or not canvas.min_row <= r <= canvas.max_row for r in gutter_rows):
        raise ValueError("gutter rows must lie within the canvas")
    text_rows = set()

    def allocate(address, parent, siblings):
        rect = CellRange(address)
        if not rect.issubset(parent) or any(not rect.isdisjoint(other) for other in siblings):
            raise ValueError("dashboard rectangles overlap or exceed their container: " + address)
        siblings.append(rect)
        return rect

    def measure(r, text, lo, hi, size, comfortable=False, *, indent=None, vertical_padding=7):
        if _text_hint(text):
            text_rows.add(r)
        index = r - canvas.min_row
        width = sum(widths[c] for c in range(lo, hi + 1))
        measured = _height(_text_hint(text), width, size, minimum=20 if comfortable else (15 if compact else 20),
                           indent=(0 if comfortable else 1) if indent is None else indent,
                           vertical_padding=vertical_padding)
        heights[index] = max(heights[index], measured if comfortable or not compact else measured - 3)

    cards, lines, charts, chart_heights, links = [], [], [], [], []
    card_fills = []
    icons, controls = [], []
    inset_lines, right_lines = set(), set()
    line_indents, muted_lines, line_colors = {}, set(), {}
    table_borders = []
    metric_cells = set()
    # Softened surface tint for card table headers (keeps vivid light themes airy).
    header_tint = _soft_header_tint(colors)
    banner_tint = colors["stripe"]   # 页头不铺底色，标题直接写在整页画布上
    page_header = title is not None
    back = _normalize_back(back)
    header_rows = (2, 3, 4, 5) if banner_padding else (2, 3)
    title_header_row = 3 if banner_padding else 2
    sub_header_row = 4 if banner_padding else 3
    min_panel_row = 7 if banner_padding else 5
    card_pad_rows = set()
    if page_header:
        if canvas.min_row != 1 or canvas.max_row < min_panel_row or canvas.max_col - canvas.min_col < 2:
            raise ValueError("a complete dashboard starts at row 1 and reserves margin and header rows")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("provide a nonempty dashboard title")
        has_right = pill is not None or back is not None
        if has_right:
            span_cols = canvas.max_col - canvas.min_col
            if span_cols < 3:
                raise ValueError("a dashboard with a pill or back link needs at least two interior columns")
            if span_cols >= 12:
                right_end = canvas.max_col - 2
                desired_start = canvas.max_col - max(5, span_cols // 5)
            else:
                right_end = canvas.max_col - 1
                desired_start = right_end - max(1, span_cols // 3) + 1
            gap_cols = 1 if right_end - (canvas.min_col + 1) >= 2 else 0
            min_pill_start = canvas.min_col + 2 + gap_cols
            pill_start = min(right_end, max(min_pill_start, desired_start))
            title_right = pill_start - 1 - gap_cols
            sub_right = title_right if (pill is not None and back is not None) else canvas.max_col - 1
        else:
            right_end = canvas.max_col - 1
            pill_start = canvas.max_col
            title_right = canvas.max_col - 1
            sub_right = canvas.max_col - 1
        if banner_padding:
            heights[2 - canvas.min_row] = 9
            heights[5 - canvas.min_row] = 9
        measure(title_header_row, title, canvas.min_col + 1, title_right, 20, vertical_padding=4, indent=1)
        if pill is not None:
            measure(title_header_row, pill, pill_start, right_end, 9, True)
        if back is not None:
            _internal_link_target(ws, back["sheet"], back.get("cell", "A1"))
            back_row = sub_header_row if pill is not None else title_header_row
            measure(back_row, back["display"], pill_start, right_end, 9, True)
        measure(sub_header_row, subtitle, canvas.min_col + 1, sub_right, 9, vertical_padding=3, indent=1)
    for row, (kind, value) in (separators or {}).items():
        if kind == "space":
            heights[row - canvas.min_row] = value
        else:
            measure(row, value, canvas.min_col + 1, canvas.max_col - 1, 9)

    def validate_panel_spacing(proposed):
        if (proposed.min_row < min_panel_row or proposed.min_col <= canvas.min_col
                or proposed.max_col >= canvas.max_col or proposed.max_row >= canvas.max_row):
            raise ValueError("leave a canvas margin around the cards and below the header")
        for other in cards:
            row_gap = max(proposed.min_row - other.max_row, other.min_row - proposed.max_row) - 1
            col_gap = max(proposed.min_col - other.max_col, other.min_col - proposed.max_col) - 1
            if row_gap < 1 and col_gap < 1:
                raise ValueError("leave a visible canvas row or column between dashboard cards")
            if row_gap < 1:
                gap_start, gap_end = sorted((proposed, other), key=lambda r: r.min_col)
                if sum(widths[c] for c in range(gap_start.max_col + 1, gap_end.min_col)) < 8:
                    raise ValueError("dashboard column gutter must be at least 8px")

    def process_field_cell(block, rows, spans, formats, row_formats, kv_tones, dot_count, dot_colors,
                           is_data_table, header, total, offset, r, lo, value, span, fmt, size,
                           comfortable, row_fill):
        hi = lo + span - 1
        indent = None
        header_right = False
        if header:
            if formats[field_index_box[0]]:
                header_right = True
            elif len(row_formats) > 1:
                field = field_index_box[0]
                data_pairs = [
                    (rows[i][field], row_formats[i][field])
                    for i in range(1, min(len(rows), len(row_formats)))
                    if field < len(rows[i]) and field < len(row_formats[i]) and rows[i][field] not in (None, "")
                ]
                fmt_count = sum(1 for _, rf in data_pairs if rf)
                header_right = fmt_count > 0 and fmt_count * 2 > len(data_pairs)
        field = field_index_box[0]
        if header_right:
            right_lines.add((r, lo))
            indent = 1
        elif is_data_table and not (field == 0 and dot_count):
            indent = 1
            line_indents[(r, lo)] = 1
        if field > 0 and block.get("link_targets"):
            indent = 1
            line_indents[(r, lo)] = indent
        if field == 0 and 1 <= offset <= dot_count:
            line_colors[(r, lo)] = dot_colors[(offset - 1) % len(dot_colors)]
            line_indents[(r, lo)] = 0
        if field == 1 and 1 <= offset <= len(kv_tones) and kv_tones[offset - 1]:
            line_colors[(r, lo)] = tone_colors(colors, kv_tones[offset - 1])[0]
        if block.get("metric_value"):
            text_rows.add(r)
            hint = _text_hint(value)
            if "\n" in hint or "\r" in hint:
                raise ValueError("keep the KPI value on one line; move notes to a separate row")
            heights[r - canvas.min_row] = max(heights[r - canvas.min_row], _kpi_value_height(size))
            metric_cells.add((r, lo))
        else:
            display = numeric_display(value, fmt or "General")
            measure(r, display if display is not None else value, lo, hi, size, comfortable, indent=indent)
        bold = (
            header or total or (r, lo) in metric_cells
            or (field == 0 and block.get("row_header", False))
            or (bool(block.get("link_cells")) and value is not None)
            or (field == 1 and 1 <= offset <= len(kv_tones))
        )
        lines.append((r, lo, hi, value, size, bold, None if header else fmt, row_fill))
        if block.get("muted"):
            muted_lines.add((r, lo))
        if comfortable and compact:
            inset_lines.add((r, lo))
        return hi + 1

    def process_block(block, rect, used, content_left, content_right, comfortable, fill):
        box = allocate(block["range"], rect, used)
        if box.min_col < content_left or box.max_col > content_right:
            raise ValueError("keep block content within the card's padding columns")
        if "space_height_pt" in block:
            index = box.min_row - canvas.min_row
            heights[index] = max(heights[index], block["space_height_pt"])
            return
        if "chart" in block:
            chart = block["chart"]
            if not isinstance(chart.anchor, str) or any(chart is obj for _, obj, _ in charts):
                raise ValueError("each chart block needs a separate new chart")
            if sum(widths[c] for c in range(box.min_col, box.max_col + 1)) < 204:
                raise ValueError("chart area too narrow; widen the card or stack its contents")
            if "empty_message" in block:
                r = box.max_row
                message = block["empty_message"].replace('"', '""')
                cells = chart._excel_chart_values
                formula = f'=IF(COUNTIF({cells},">0")+COUNTIF({cells},"<0")=0,"{message}","")'
                note = {"formula": formula, "display_value": block["empty_message"]}
                measure(r, note, box.min_col, box.max_col, 9, comfortable)
                lines.append((r, box.min_col, box.max_col, note, 9, False, None, fill))
                muted_lines.add((r, box.min_col))
                box = CellRange(
                    min_col=box.min_col, min_row=box.min_row,
                    max_col=box.max_col, max_row=r - 1,
                )
            charts.append((box, chart, block.get("slice_labels")))
            if block.get("min_height_pt"):
                chart_heights.append((box, block["min_height_pt"]))
            return
        rows = [list(values) for values in block["rows"]]
        if not rows or len(rows) > box.max_row - box.min_row + 1:
            raise ValueError("table rows must fit the dashboard block")
        spans = block.get("field_spans", [1] * len(rows[0]))
        formats = block.get("number_formats", [None] * len(spans))
        if (any(type(n) is not int or n < 1 for n in spans)
                or sum(spans) != box.max_col - box.min_col + 1 or len(formats) != len(spans)):
            raise ValueError("dashboard field spans and formats must match the block")
        size = block.get("font_size", 10)
        control_keys = (
            "form_items", "status_mapping", "field_tags",
            "field_posneg", "field_bars", "progress", "metric_warn",
        )
        if "bar_maximum" in block or any(block.get(key) for key in control_keys):
            controls.append((box, block))
        if block.get("bar_share"):
            column = get_column_letter(box.min_col + sum(spans[:2]))
            total = f"SUM(${column}${box.min_row}:${column}${box.max_row})"
            for i, row in enumerate(rows, box.min_row):
                ref = f"{column}{i}"
                row[1] = {"formula": f'=IF(ISNUMBER({ref}),{ref},"")', "display_value": "0"}
                row[3] = {
                    "formula": f'=IF(ISNUMBER({ref}),IFERROR({ref}/{total},""),"")',
                    "display_value": "100.0%",
                }
        dot_count = block["data_rows"] if block.get("dots") else 0
        dot_colors = report_palette(colors, dot_count, slices=True) if dot_count else []
        row_formats = block.get("row_formats", [])
        kv_tones = block.get("kv_tones", [])
        is_data_table = bool(block.get("header")) and not block.get("link_targets")
        for offset, values in enumerate(rows):
            if len(values) != len(spans):
                raise ValueError("dashboard row must match its fields")
            r, lo = box.min_row + offset, box.min_col
            header = offset == 0 and block.get("header", False)
            total = offset == len(rows) - 1 and block.get("total_row", False)
            row_fill = header_tint if (header and is_data_table) else fill
            if header and is_data_table:
                table_borders.append((r, box.min_col, box.max_col, None, "line"))
            elif total and is_data_table:
                table_borders.append((r, box.min_col, box.max_col, "line", "line"))
            elif is_data_table:
                table_borders.append((r, box.min_col, box.max_col, None, "table_line"))
            elif header and block.get("link_targets"):
                table_borders.append((r, box.min_col, box.max_col, None, "table_line"))
            current_formats = row_formats[offset] if offset < len(row_formats) else formats
            for field, (value, span, fmt) in enumerate(zip(values, spans, current_formats)):
                field_index_box[0] = field
                lo = process_field_cell(
                    block, rows, spans, formats, row_formats, kv_tones, dot_count, dot_colors,
                    is_data_table, header, total, offset, r, lo, value, span, fmt, size,
                    comfortable, row_fill,
                )
        for offset, entry in enumerate(block.get("link_targets", [])):
            _internal_link_target(ws, entry["sheet"], entry.get("cell", "A1"))
            links.append((
                box.min_row + int(block.get("header", False)) + offset, box.min_col,
                {**entry, "label": entry.get("label", entry.get("display")), "cell": entry.get("cell", "A1")},
            ))
        for row_off, field_idx, entry in block.get("link_cells", []):
            _internal_link_target(ws, entry["sheet"], entry.get("cell", "A1"))
            col_pos = box.min_col + sum(spans[:field_idx])
            links.append((
                box.min_row + row_off, col_pos,
                {**entry, "label": entry.get("label", entry.get("display")), "cell": entry.get("cell", "A1")},
            ))

    field_index_box = [0]
    for panel in panels:
        if page_header:
            validate_panel_spacing(CellRange(panel["range"]))
        rect = allocate(panel["range"], canvas, cards)
        raw_title = panel["title"]
        if not isinstance(raw_title, str) or not raw_title.strip():
            raise ValueError("dashboard cards need a title")
        content_left = rect.min_col + int(compact)
        content_right = rect.max_col - int(panel.get("padding_right", False))
        comfortable = panel.get("comfortable", False)
        if content_left > content_right:
            raise ValueError("compact cards need a left padding column and content columns")
        if compact:
            pad_top_row = rect.min_row if panel.get("padding_top") else None
            pad_bot_row = rect.max_row if panel.get("padding_bottom") else None
            for r in range(rect.min_row, rect.max_row + 1):
                if r in (pad_top_row, pad_bot_row):
                    card_pad_rows.add(r)
                else:
                    heights[r - canvas.min_row] = max(heights[r - canvas.min_row], min(14, row_height))
        is_metric = panel.get("metric_card", False)
        standalone_metric = is_metric and not compact and not page_header
        fill = colors["tint" if standalone_metric else "paper"]
        card_fills.append((rect, fill))
        icon = panel.get("icon")
        graphic_icon = icon_kind(icon) == "image"
        icon_width = widths[content_left]
        if not compact and not page_header and graphic_icon and not _fits_standalone_icon(
                icon_width, content_left, content_right):
            icon = None
            graphic_icon = False
        card_title = raw_title if graphic_icon else _heading_text(raw_title, icon)
        title_left = content_left + int(graphic_icon)
        if title_left > content_right:
            raise ValueError("a card with an image icon needs separate columns for the icon and title")
        if graphic_icon and icon_width < DASHBOARD_ICON_SIZE_PX:
            raise ValueError("card icon column must be at least 16px wide")
        title_size = 12 if comfortable and not is_metric else 10
        title_row = rect.min_row + int(panel.get("padding_top", False))
        measure(title_row, card_title, title_left, content_right, title_size, comfortable, vertical_padding=3)
        lines.append((title_row, title_left, content_right, card_title, title_size, not is_metric, None, fill))
        if panel.get("title_link") is not None:
            target = panel["title_link"]
            _internal_link_target(ws, target["sheet"], target.get("cell", "A1"))
            links.append((
                title_row,
                title_left,
                {**target, "label": card_title, "cell": target.get("cell", "A1")},
            ))
        if is_metric:
            muted_lines.add((title_row, title_left))
        if graphic_icon:
            line_indents[(title_row, title_left)] = 0
            offset = max(0, math.floor(icon_width - DASHBOARD_ICON_SIZE_PX - DASHBOARD_ICON_GAP_PX))
            icons.append((title_row, content_left, icon, offset))
        elif comfortable and not compact:
            line_indents[(title_row, title_left)] = 1
        if comfortable:
            inset_lines.add((title_row, title_left))
        used = [CellRange(_range(rect.min_col, rect.min_row, rect.max_col, title_row))]
        for block in panel["blocks"]:
            process_block(block, rect, used, content_left, content_right, comfortable, fill)

    # Size charts only after both sides' text has contributed to shared row heights.
    for box, minimum in chart_heights:
        first = box.min_row - canvas.min_row
        stop = box.max_row - canvas.min_row + 1
        eligible = [index for index in range(first, stop)
                    if index+canvas.min_row not in gutter_rows-text_rows]
        if not eligible:
            raise ValueError("reserve content rows for the chart outside the gutters")
        extra = max(0, minimum - sum(heights[first:stop])) / len(eligible)
        for index in eligible:
            heights[index] += extra

    # Give card top/bottom padding rows crisp 9pt breathing room unless a sibling card places content on that row.
    content_rows = text_rows | {r for r, *_ in lines}
    for box, _, _ in charts:
        content_rows.update(range(box.min_row, box.max_row + 1))
    for pad_r in card_pad_rows:
        if pad_r not in content_rows and pad_r not in gutter_rows:
            heights[pad_r - canvas.min_row] = 9

    end = _reserve(ws, canvas.min_row, canvas.min_col, canvas.max_col, heights)
    fills = [(canvas, colors["stripe"]), *card_fills] if (page_header or compact) else card_fills
    for rect, color in fills:
        fill = PatternFill("solid", fgColor=color.lstrip("#"))
        for cells in ws.iter_rows(min_row=rect.min_row, max_row=rect.max_row,
                                  min_col=rect.min_col, max_col=rect.max_col):
            for cell in cells:
                cell.fill = fill
    if page_header:
        banner_hex = banner_tint.lstrip("#")
        banner_fill = PatternFill("solid", fgColor=banner_hex)
        for r in header_rows:
            for col_i in range(canvas.min_col + 1, canvas.max_col):
                ws.cell(r, col_i).fill = banner_fill
        for r, value, size, bold, color in (
            (title_header_row, title, 20, True, title_ink(colors)),
            (sub_header_row, subtitle, 9, False, colors["muted"]),
        ):
            _merged_line(ws, r, canvas.min_col + 1, title_right if r == title_header_row else sub_right,
                         value, colors, size=size, bold=bold, fill=banner_tint, color=color, indent=1,
                         formula_colors=False)
    if page_header and pill is not None:
        pill_end = right_end
        pcell = _merged_line(ws, title_header_row, pill_start, pill_end, pill, colors, size=9,
                             fill=colors["paper"], color=colors["accent"], bold=True)
        pcell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        pad_side = Side(style="thick", color=banner_hex)
        for col_i in range(pill_start, pill_end + 1):
            ws.cell(title_header_row, col_i).border = Border(top=pad_side, bottom=pad_side)
    if page_header and back is not None:
        back_row = sub_header_row if pill is not None else title_header_row
        back_end = right_end
        if back_end > pill_start:
            ws.merge_cells(start_row=back_row, start_column=pill_start, end_row=back_row, end_column=back_end)
        for col_i in range(pill_start, back_end + 1):
            ws.cell(back_row, col_i).fill = banner_fill
        bcell = ws.cell(back_row, pill_start)
        set_internal_link(bcell, back["sheet"], display=back["display"], target_cell=back.get("cell", "A1"))
        bcell.font = Font(name="微软雅黑", size=9, color=colors["accent"].lstrip("#"), underline="single")
        bcell.alignment = Alignment(horizontal="right", vertical="center")
    for row, (kind, value) in (separators or {}).items():
        if kind == "note":
            _merged_line(ws, row, canvas.min_col + 1, canvas.max_col - 1, value, colors,
                         size=9, fill=colors["stripe"], color=colors["muted"], formula_colors=False)
    bindings = []
    for r, lo, hi, value, size, bold, fmt, fill in lines:
        align_right = bool(fmt or (r, lo) in right_lines)
        cell = _merged_line(ws, r, lo, hi, value, colors, size=size, bold=bold,
                            fill=fill, number_format=fmt,
                            right=bool(align_right and (r, lo) in inset_lines and (r, lo) not in metric_cells),
                            indent=line_indents.get((r, lo), 1 if align_right and (r, lo) not in metric_cells
                                                    else (0 if (r, lo) in inset_lines else 1)),
                            color=line_colors.get((r, lo), colors["muted"] if (r, lo) in muted_lines else None),
                            formula_colors=(r, lo) not in metric_cells)   # KPI 数字不按公式来源（跨表绿字）着色
        if (r, lo) in metric_cells:
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=False,
                                       shrink_to_fit=False, indent=0 if compact else 1)
            if cell.data_type == "f":
                bindings.append({"cell": cell.coordinate, "formula": cell.value})
    for r, lo, hi, top_role, bottom_role in table_borders:
        top_side = Side(style="thin", color=colors[top_role].lstrip("#")) if top_role else None
        bot_side = Side(style="thin", color=colors[bottom_role].lstrip("#")) if bottom_role else None
        for col_i in range(lo, hi + 1):
            cell = ws.cell(r, col_i)
            bd = copy(cell.border) if cell.border else Border()
            if top_side:
                bd.top = top_side
            if bot_side:
                bd.bottom = bot_side
            cell.border = bd
    for r, col, entry in links:
        _write_navigation_link(ws.cell(r, col), entry, colors=colors)
    for row, col, name, offset in icons:
        add_icon(ws, row, col, name, colors["accent"], size=DASHBOARD_ICON_SIZE_PX, offset_x=offset)
    for box, block in controls:
        anchor = ws.cell(box.min_row, box.min_col).coordinate
        warn = block.get("metric_warn")
        for expression, tone in _normalize_metric_warn(warn):
            if expression:
                add_highlight(ws, anchor, str(expression), tone, colors, bold=True, fill=False)
        if block.get("progress"):
            add_bar(ws, str(box), colors)
        if block.get("data_rows"):
            for index in set(block["field_tags"]) | set(block["field_posneg"]) | set(block["field_bars"]):
                field = index + int(block.get("dots", False))
                col_start = box.min_col + sum(block["field_spans"][:field])
                col_end = col_start + block["field_spans"][field] - 1
                col = get_column_letter(col_start)
                end_col = get_column_letter(col_end)
                first, last = box.min_row + 1, box.min_row + block["data_rows"]
                address = f'{col}{first}:{col}{last}'
                tag_address = f'{col}{first}:{end_col}{last}'
                for label, tone in block["field_tags"].get(index, {}).items():
                    escaped = str(label).replace('"', '""')
                    add_status(ws, tag_address, f'${col}{first}="{escaped}"', tone, colors)
                if index in block["field_posneg"]:
                    add_posneg(ws, address, colors)
                if index in block["field_bars"]:
                    lo, hi = block["field_bars"][index]
                    add_bar(ws, tag_address, colors, hi, minimum=lo)
        for offset, item in enumerate(block.get("form_items", [])):
            col = box.min_col + block["field_spans"][0]
            cell = ws.cell(box.min_row + offset, col)
            has_list = item.get("options") is not None or item.get("source") is not None
            item_kind = normalize_kind(item.get("kind"), default="number", has_list=has_list)
            cell.number_format = item.get("fmt") or format_for(item_kind, item.get("label"))
            # 只给值格铺浅色，行间留白边，读起来是一个个输入框，不连成整块
            spans = block["field_spans"]
            value_end = min(box.max_col, col + (spans[1] if len(spans) > 1 else 1) - 1)
            gap = Side(style='thick', color=colors["paper"].lstrip('#'))
            input_fill = PatternFill('solid', fgColor=colors["input_fill"].lstrip('#'))
            input_border = Border(top=gap, bottom=gap)
            for c in range(col, value_end + 1):
                ws.cell(cell.row, c).fill = input_fill
                ws.cell(cell.row, c).border = input_border
            validate_input(ws, cell.coordinate, item_kind, item["label"],
                           **{key: item[key] for key in ('options', 'source', 'lo', 'hi', 'prompt') if key in item})
        if "bar_maximum" in block:
            col = box.min_col + block["field_spans"][0]
            bar_end = col + block["field_spans"][1] - 1
            bar_start_letter = get_column_letter(col)
            bar_end_letter = get_column_letter(bar_end)
            maximum = block["bar_maximum"]
            if maximum is None:
                value_col = col + (block["field_spans"][1] if block["bar_share"] else 0)
                letter = get_column_letter(value_col)
                maximum = f"=MAX(1E-12,${letter}${box.min_row}:${letter}${box.max_row})"
            for row, tone in enumerate(block["bar_tones"], box.min_row):
                bar_address = (
                    f"{bar_start_letter}{row}:{bar_end_letter}{row}"
                    if bar_end > col else f"{bar_start_letter}{row}"
                )
                add_bar(ws, bar_address, colors, maximum,
                        show_value=not block["bar_share"], tone=tone)
        for label, tone in block.get("status_mapping", {}).items():
            ref = "${}${}".format(get_column_letter(box.min_col), box.min_row)
            add_status(ws, str(box), '{}="{}"'.format(ref, str(label).replace('"', '""')), tone, colors)
    for box, chart, slice_labels in charts:
        chart.width = (sum(widths[c] for c in range(box.min_col, box.max_col + 1)) - 14) * 2.54 / 96
        row_heights_px = {
            r: heights[r - canvas.min_row] * 96 / 72
            for r in range(box.min_row, box.max_row + 1)
        }
        chart.height = (sum(row_heights_px.values()) - 14) * 2.54 / 96
        style_chart(chart, colors, slice_labels=slice_labels)
        # Pin both edges inside the chart box with non-negative in-cell offsets (ECMA-376).
        chart.anchor = _inset_two_cell_anchor(
            box.min_col, box.min_row, box.max_col, box.max_row, widths, row_heights_px, 7
        )
        ws.add_chart(chart)
    result = _result(ws, "dashboard_canvas", canvas.min_row, end, canvas.min_col, canvas.max_col, bindings=bindings)
    result["gutter_rows"] = {r: heights[r-canvas.min_row] for r in sorted(gutter_rows)}
    return result


def add_dashboard_overview(ws, title, subtitle, metrics, cards, theme=None, layout="auto", width_px=1440):
    """Compatibility entry point; all page construction uses Dashboard."""
    if not cards or layout not in ("auto", "columns", "stack"):
        raise ValueError("provide cards and an auto, columns or stack layout")
    try:
        from .excel_dashboard import Dashboard
    except ImportError:
        from excel_dashboard import Dashboard
    home = Dashboard(ws, title, subtitle, theme=theme, width_px=width_px)
    if metrics:
        headline = home.row()
        for metric in metrics:
            value = ({"formula": metric["formula"], "display_value": metric["display_value"]}
                     if "formula" in metric else metric["value"])
            note = " · ".join(str(metric[key]) for key in ("unit", "note") if metric.get(key))
            headline.card(metric["span"], metric["label"], icon=metric.get("icon")).metric(
                value, metric.get("number_format"), note or None)
    columns, lengths = None, [0, 0]

    def finish_columns():
        if columns and not columns[1].cards:
            # Do not leave an empty column when a full-width section follows.
            home.rows[-1].columns = [columns[0]]
            columns[0].span = 12

    for spec in cards:
        fields, rows, chart = spec.get("fields", []), list(spec.get("rows", [])), spec.get("chart")
        if not fields and chart is None:
            raise ValueError("a dashboard card needs fields or a chart")
        full = layout == "stack" or spec.get("full_width") or len(cards) == 1
        if full:
            finish_columns()
            card = home.row().card(12, spec["title"], icon=spec.get("icon"))
            columns = None
        else:
            if columns is None:
                row = home.row()
                columns, lengths = [row.column(6), row.column(6)], [0, 0]
            side = 0 if lengths[0] <= lengths[1] else 1
            card = columns[side].card(spec["title"], icon=spec.get("icon"))
            lengths[side] += 3 + len(rows) + (8 if chart is not None else 0)
        flow = spec.get("flow", "auto")
        if flow not in ("auto", "horizontal", "vertical"):
            raise ValueError("card flow must be auto, vertical or horizontal")
        beside = (
            chart is not None and fields
            and (flow == "horizontal" or (flow == "auto" and full and len(fields) <= 4))
        )
        content = card.row() if beside else None
        if chart is not None:
            (content.chart(chart, span=7) if beside else card.chart(chart))
        if fields:
            kwargs = {"weights": spec.get("weights"), "number_formats": spec.get("number_formats")}
            (content.table(fields, rows, span=5, **kwargs) if beside else card.table(fields, rows, **kwargs))
    finish_columns()
    return home.render()
