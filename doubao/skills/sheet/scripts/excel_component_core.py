"""Shared core for Excel components: theme resolution, layout measurement, chart styling, and safe workbook save."""

import json
import math
import re
import unicodedata
from bisect import bisect_left, bisect_right
from copy import copy, deepcopy
from decimal import Decimal
from functools import lru_cache
from numbers import Real
from pathlib import Path

from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, KNOWN_TYPES
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.chart.series import DataPoint
from openpyxl.formula.tokenizer import Tokenizer, TokenizerError
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries
from openpyxl.worksheet.hyperlink import Hyperlink
try:
    from . import excel_report_theme as _report_theme
    from .excel_report_theme import (
        DEFAULT_REPORT_THEME, ReportColors, _soft,
        report_palette, resolve_name, stored_theme,
    )
    from .excel_solid_databars import save_workbook as _save_workbook_raw
    from .excel_theme_engine.color import contrast
except ImportError:
    import excel_report_theme as _report_theme
    from excel_report_theme import (
        DEFAULT_REPORT_THEME, ReportColors, _soft,
        report_palette, resolve_name, stored_theme,
    )
    from excel_solid_databars import save_workbook as _save_workbook_raw
    from excel_theme_engine.color import contrast

try:
    from .excel_display_metrics import numeric_display, numeric_width_px, text_height_pt
except ImportError:
    from excel_display_metrics import numeric_display, numeric_width_px, text_height_pt

try:
    from .excel_chart_style import apply_explicit_chart_layout, fit_chart_to_range
except ImportError:
    from excel_chart_style import apply_explicit_chart_layout, fit_chart_to_range

ASSETS = Path(__file__).resolve().parent.parent / "assets"
DEFAULT_COLUMN_WIDTH_PIXELS = 64.0
DASHBOARD_COLUMN_WIDTH = (23 - 5) / 7  # 23 integer pixels, converted to Excel width units.
DASHBOARD_ICON_SIZE_PX = 16
DASHBOARD_ICON_GAP_PX = 7
STANDALONE_METRIC_ICON_MAX_PX = 28
TITLE_HEIGHT_PT = 30
SUBTITLE_MIN_HEIGHT_PT = 18
SECTION_HEADING_MIN_HEIGHT_PT = 20


def _column_width_pixels(width):
    try:
        return max(1.0, float(width) * 7.0 + 5.0)
    except (TypeError, ValueError):
        return DEFAULT_COLUMN_WIDTH_PIXELS


def color_argb(value):
    """Convert a theme hex color to the format accepted by openpyxl styles."""
    if not isinstance(value, str):
        raise ValueError("color_argb needs a six/eight digit hex color")
    value = value.lstrip("#")
    if not re.fullmatch(r"[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?", value):
        raise ValueError("color_argb needs a six/eight digit hex color")
    return ("FF" + value if len(value) == 6 else value).upper()


@lru_cache(maxsize=1)
def _theme_catalog():
    return json.loads((ASSETS / "excel-report-theme.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _template_catalog():
    return json.loads((ASSETS / "excel-report-templates.json").read_text(encoding="utf-8"))


def load_theme(name=DEFAULT_REPORT_THEME):
    if isinstance(name, ReportColors):
        return name
    name = resolve_name(name)
    themes = _theme_catalog()
    if name not in themes:
        raise ValueError("unknown report theme: {}".format(name))
    return dict(themes[name])


def _mix_hex(a, b, w):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(
        "{:02X}".format(round(int(a[i:i + 2], 16) * (1 - w) + int(b[i:i + 2], 16) * w))
        for i in (0, 2, 4)
    )


def title_ink(colors):
    """页标题字色：正文墨色里带一点主色，不用纯黑。"""
    return _mix_hex(colors["ink"], colors["accent"], .4)


def head_ink(colors):
    """表头字色：比 on-accent-subtle 更深，接近正文，略带主色。"""
    return _mix_hex(colors["ink"], colors["accent"], .2)


def load_report_template(scene_id):
    templates = _template_catalog()
    if scene_id not in templates:
        raise ValueError("unknown report scene: {}".format(scene_id))
    return deepcopy(templates[scene_id])


def _sheet_theme(ws, theme=None):
    name = theme if theme is not None else getattr(ws, "_excel_component_theme", None)
    if name is None:
        wb = ws.parent
        name = getattr(wb, "_excel_component_theme", None)
        if name is None:
            name = stored_theme(wb)
            if name is not None:
                wb._excel_component_theme = name
            else:
                name = DEFAULT_REPORT_THEME
    colors = load_theme(name)
    if not hasattr(ws, "_excel_component_theme"):
        ws._excel_component_theme = name
    return colors


def _columns(body_columns):
    first, _, last, _ = range_boundaries(body_columns)
    if first is None or last is None or first > last or last > 16384:
        raise ValueError("body_columns must be a forward column range such as A:H")
    if any(char.isdigit() for char in body_columns):
        raise ValueError("body_columns must contain columns only")
    return first, last


def _body_columns(ws, body_columns, fallback="A:H"):
    configured = getattr(ws, "_excel_body_columns", None)
    for declared in (body_columns,):
        if configured and declared and _columns(declared) != _columns(configured):
            raise ValueError("body_columns {} conflicts with configured {}; use the body returned by configure_sheet or omit body_columns to inherit it; replan the empty sheet before building".format(declared, configured))
    return body_columns or configured or fallback


def _title_width(title):
    title = _text_hint(title)
    if "\n" in title or "\r" in title:
        raise ValueError("keep the title on one line; move additional information to subtitle")
    units = sum(1 if unicodedata.east_asian_width(ch) in "WF" else .55 for ch in str(title))
    # Leave room for the inset and bold-font differences between Excel and LO.
    return units * 20 * 96 / 72 * 1.15 + 34


def configure_sheet(ws, body_columns="A:H", column_width=10, title=None, columns=None, rows=None,
                    target_width_px=None, theme=None):
    if columns is not None and rows is not None and iter(rows) is rows:
        raise ValueError("configure_sheet needs reusable rows; use rows = list(rows) before configuring and writing")
    if target_width_px is not None and (
        isinstance(target_width_px, bool)
        or not isinstance(target_width_px, (int, float))
        or not math.isfinite(target_width_px)
        or target_width_px <= 0
    ):
        raise ValueError("target_width_px must be a finite positive number")
    first, last = _columns(body_columns)
    if any(c.value is not None for row in ws for c in row) or ws.merged_cells or ws._charts or ws._images:
        raise ValueError("configure columns on an empty worksheet only")
    if (isinstance(column_width, bool) or not isinstance(column_width, (int, float))
            or not math.isfinite(column_width) or not 1 <= column_width <= 255):
        raise ValueError("column_width must be between 1 and 255")
    if title is not None and columns is None:
        required_columns = math.ceil(_title_width(title) / _column_width_pixels(column_width))
        last = max(last, first + required_columns - 1)
        if last > 16384:
            raise ValueError("title exceeds Excel width; shorten it and use a subtitle")
    for col in range(first, last + 1):
        ws.column_dimensions[get_column_letter(col)].width = column_width
    if columns is not None:
        _fit_data_columns(ws, first, last, columns, rows or [])
    if title is not None and columns is not None:
        widths = _widths(ws, first, last)
        extra = max(0, _title_width(title) - sum(widths.values())) / (last - first + 1)
        if extra:
            for col in range(first, last + 1):
                dimension = ws.column_dimensions[get_column_letter(col)]
                dimension.width = min(255, math.ceil((dimension.width + extra / 7 + .1) * 100) / 100)
    if target_width_px is not None:
        widths = _widths(ws, first, last)
        total = sum(widths.values())
        if total < target_width_px:
            proposed = {col: math.ceil(((width * target_width_px / total - 5) / 7) * 100) / 100
                        for col, width in widths.items()}
            if max(proposed.values()) > 255:
                raise ValueError("target width exceeds column capacity; use more body columns")
            for col, width in proposed.items():
                ws.column_dimensions[get_column_letter(col)].width = width
    _sheet_theme(ws, theme)
    if theme is not None:
        ws._excel_component_theme = theme
    ws.sheet_view.showGridLines = False
    ws.sheet_format.defaultRowHeight = max(20, ws.sheet_format.defaultRowHeight or 15)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape" if sum(_widths(ws, first, last).values()) > 646 else "portrait"
    ws.print_options.horizontalCentered = True
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws._excel_target_width_px = target_width_px
    ws._excel_body_columns = "{}:{}".format(get_column_letter(first), get_column_letter(last))
    return ws._excel_body_columns


def configure_dashboard(ws, body_columns="A:AW", column_width=DASHBOARD_COLUMN_WIDTH, theme=None):
    """Initialize an empty dashboard with equal narrow columns, including gutters."""
    return configure_sheet(ws, body_columns=body_columns, column_width=column_width, theme=theme)


# Existing scripts can keep the old initializer name.
configure_report_sheet = configure_sheet


def _display_hint(value):
    return value.get("display_value", "") if isinstance(value, dict) else value


def _text_hint(value):
    """Measure rendered text instead of the formula that supplies it."""
    if isinstance(value, dict):
        if not isinstance(value.get("formula"), str) or not value["formula"].startswith("="):
            raise ValueError("text formula must start with =")
        hint = value.get("display_value")
        if isinstance(hint, str):
            return hint if hint.strip() else "000,000"
        if hint is not None:
            text = str(hint)
            return text if text.strip() else "000,000"
        return "000,000"
    return "" if value is None else str(value)


def _field_widths(columns, rows):
    needs = []
    for i, field in enumerate(columns):
        text = [_text_hint(field["name"])]
        numeric = []
        for row in rows:
            value = row[i]
            display = numeric_display(value, field.get("number_format") or "General")
            if display is not None:
                numeric.append(numeric_width_px(display))
            else:
                hint = _display_hint(value)
                if hint is not None:
                    text.extend(str(hint).split("\n"))
        # Long prose wraps at a bounded width; formatted numbers are never clipped to the prose cap.
        text_width = min(357, max(numeric_width_px(part) for part in text))
        needs.append(max(54, text_width, max(numeric, default=0)))
    return needs


def _fit_data_columns(ws, first, last, columns, rows):
    if last - first + 1 < len(columns) or any(len(row) != len(columns) for row in rows):
        raise ValueError("table fields/rows do not match the available columns: {} fields, {} available columns; each row must have {} values".format(len(columns), last - first + 1, len(columns)))
    widths = []
    for pixels in _field_widths(columns, rows):
        width = max(1, math.ceil((pixels - 5) / 7 * 100) / 100)
        while width <= 255 and _column_width_pixels(width) < pixels:
            width += .1
        if width > 255:
            raise ValueError("formatted value exceeds Excel maximum column width")
        widths.append(width)
    for index, width in enumerate(widths, first):
        ws.column_dimensions[get_column_letter(index)].width = width


def _widths(ws, first, last):
    widths = {col: _column_width_pixels(ws.sheet_format.defaultColWidth)
              for col in range(first, last + 1)}
    for dimension in ws.column_dimensions.values():
        dimension.reindex()
        for col in range(max(first, dimension.min), min(last, dimension.max) + 1):
            widths[col] = 0 if dimension.hidden else _column_width_pixels(dimension.width)
    return widths


def _range(first, start, last, end):
    return "{}{}:{}{}".format(get_column_letter(first), start, get_column_letter(last), end)


def _height(text, width_px, size=10, minimum=20, *, indent=1, vertical_padding=7):
    # Reserve room for one indent level and the opposite edge. Indent is not
    # pixel-based; use a conservative font-size estimate for wrapped text.
    height = text_height_pt(text, width_px, size, minimum, indent=indent, vertical_padding=vertical_padding)
    if height > 409:
        raise ValueError("text needs more than one Excel row; split the content")
    return height


def _reserve(ws, row, first, last, heights):
    for index, height in enumerate(heights):
        if not 0 < height <= 409:
            raise ValueError("row height must be between 0 and 409 pt")
        heights[index] = math.ceil(height)
    if not isinstance(row, int) or row < 1 or row + len(heights) - 1 > 1048576:
        raise ValueError("component row must be an integer in range; use the previous component result[\"next_row\"], not the result dict")
    end = row + len(heights) - 1
    for cells in ws.iter_rows(min_row=row, max_row=end):
        if any(cell.value is not None for cell in cells):
            raise ValueError("component rows already contain content; use next_row or a new sheet")
    for merged in ws.merged_cells.ranges:
        if merged.min_row <= end and merged.max_row >= row:
            raise ValueError("component rows already contain a merged range")
    planned_heights = dict(enumerate(heights, row))

    default_row_pt = ws.sheet_format.defaultRowHeight or 15
    row_dims = ws.row_dimensions

    def row_height(index):
        dimension = row_dims.get(index)
        if dimension is not None and dimension.hidden:
            return 0
        return planned_heights.get(
            index,
            (dimension.height if dimension is not None else None) or default_row_pt,
        )

    prefix_pt = [0.0]

    def row_top(index):
        # Row-anchored drawings move with the same prospective row heights.
        if index <= 1:
            return 0.0
        target = index - 1
        while len(prefix_pt) <= target:
            prefix_pt.append(prefix_pt[-1] + row_height(len(prefix_pt)))
        return prefix_pt[target] * 96 / 72

    reserved_top = row_top(row)
    reserved_bottom = row_top(end + 1)
    for item in ws._charts + ws._images:
        anchor = item.anchor
        if isinstance(anchor, str):
            _, anchor_row, _, _ = range_boundaries(anchor)
            top = row_top(anchor_row)
            height = item.height * 96 / 2.54 if item in ws._charts else item.height
            bottom = top + height
        elif hasattr(anchor, "_from"):
            top = row_top(anchor._from.row + 1) + anchor._from.rowOff / 9525
            if hasattr(anchor, "ext"):
                bottom = top + anchor.ext.cy / 9525
            else:
                bottom = row_top(anchor.to.row + 1) + anchor.to.rowOff / 9525
        elif hasattr(anchor, "pos") and hasattr(anchor, "ext"):
            top = anchor.pos.y / 9525
            bottom = top + anchor.ext.cy / 9525
        else:
            raise ValueError("drawing anchor cannot be safely measured")
        if min(reserved_bottom, bottom) > max(reserved_top, top):
            raise ValueError("component rows overlap an existing drawing")
    for offset, height in enumerate(heights):
        if not 0 < height <= 409:
            raise ValueError("row height must be between 0 and 409 pt")
        ws.row_dimensions[row + offset].height = height
    return end


def _formula_font_color(ws, formula, theme):
    """Determine financial formula font color (ink / cross_sheet_font / external_link_font)."""
    color = theme["ink"]
    try:
        tokens = Tokenizer(formula).items
    except TokenizerError:
        tokens = ()
    for token in tokens:
        if token.type != "OPERAND" or token.subtype != "RANGE" or "!" not in token.value:
            continue
        # Match a sheet prefix, not exclamation marks inside table-column names.
        match = re.match(r"^('(?:[^']|'')*'|(?:\[[^\]]+\])?[^'!\[\]]+)!", token.value)
        if match is None:
            continue
        sheet_ref = match.group(1)
        if "[" in sheet_ref and "]" in sheet_ref:
            return theme["external_link_font"]
        if sheet_ref.strip("'").replace("''", "'") == ws.title:
            continue
        color = theme["cross_sheet_font"]
    return color


def _check_finite_number(val):
    if val is None or type(val) in (str, int, bool):
        return
    if isinstance(val, (Real, Decimal)) and not isinstance(val, bool) and not math.isfinite(val):
        raise ValueError("non-finite numbers must be represented as missing values")


def _put(ws, row, col, value, theme, size=10, fill=None, bold=False,
         color=None, number_format=None, right=False, indent=1, formula_colors=True):
    cell = ws.cell(row, col)
    if isinstance(value, dict):
        value = value["formula"]
        if not isinstance(value, str) or not value.startswith("="):
            raise ValueError("formula must start with =")
        if len(value) > 32767:
            raise ValueError("cell text exceeds Excel 32767 character limit")
        if ILLEGAL_CHARACTERS_RE.search(value):
            raise ValueError("cell text contains illegal control characters")
        cell.value = value
    else:
        _check_finite_number(value)
        if value is not None and not isinstance(value, KNOWN_TYPES):
            raise ValueError("unsupported cell value type: {}".format(type(value).__name__))
        if isinstance(value, str):
            if len(value) > 32767:
                raise ValueError("cell text exceeds Excel 32767 character limit")
            if ILLEGAL_CHARACTERS_RE.search(value):
                raise ValueError("cell text contains illegal control characters")
        cell.value = value
        if isinstance(value, str):
            cell.data_type = "s"
    font_name = "微软雅黑" if cell.data_type != "f" and isinstance(value, str) and any(unicodedata.east_asian_width(ch) in "WF" for ch in value) else "Arial"
    if not formula_colors:
        opt_out = getattr(ws, "_excel_no_formula_color", None)
        if opt_out is None:
            opt_out = set()
            ws._excel_no_formula_color = opt_out
        opt_out.add((cell.row, cell.column))
    else:
        opt_out = getattr(ws, "_excel_no_formula_color", None)
        if opt_out is not None:
            opt_out.discard((cell.row, cell.column))
        if cell.data_type == "f" and "cross_sheet_font" in theme:
            color = _formula_font_color(ws, value, theme)
    cell.font = Font(name=font_name, size=size, bold=bold,
                     color=(color or theme["ink"]).lstrip("#"))
    cell.alignment = Alignment(horizontal="right" if right else "left", vertical="center", wrap_text=True, indent=indent)
    if fill:
        cell.fill = PatternFill("solid", fgColor=fill.lstrip("#"))
    if number_format:
        cell.number_format = number_format
    return cell


def _merged_line(ws, row, first, last, text, theme, **style):
    if first != last:
        ws.merge_cells(start_row=row, start_column=first, end_row=row, end_column=last)
    cell = _put(ws, row, first, text, theme, **style)
    if style.get("fill"):
        for col in range(first, last + 1):
            ws.cell(row, col).fill = PatternFill("solid", fgColor=style["fill"].lstrip("#"))
    return cell


def _result(ws, kind, row, end, first, last, bindings=None, chart_region=None):
    result = {"kind": kind, "sheet": ws.title, "occupied_range": _range(first, row, last, end),
              "next_row": end + 2, "bindings": bindings or []}
    if chart_region:
        result["chart_region"] = chart_region
    return result


def _soft_header_tint(colors):
    """Softened surface tint for dashboard banners and card table headers."""
    if colors["paper"].lstrip("#").upper() == "FFFFFF":
        return "#" + _soft(colors["tint"].lstrip("#"), 0.92, 0.25)
    return colors["tint"]


def _component_header_tint(colors):
    """Native theme tint for standalone components on white sheets (preserves theme hue without heavy fills)."""
    return colors["tint"]


def _heading_text(title, icon=None):
    """Prefix an optional Unicode icon; keep a dynamic title as a formula."""
    if icon is None or icon == "":
        return title
    if not isinstance(icon, str) or not icon.strip() or "\n" in icon or "\r" in icon:
        raise ValueError("icon must be a nonempty single-line text symbol")
    prefix = icon.strip() + " "
    if isinstance(title, dict):
        hint = _text_hint(title)
        return dict(title, formula='="{}"&({})'.format(prefix.replace('"', '""'), title["formula"][1:]),
                    display_value=prefix + hint)
    return prefix + str(title)


def _fits_standalone_icon(icon_width, left, right):
    return (left < right and
            DASHBOARD_ICON_SIZE_PX + DASHBOARD_ICON_GAP_PX
            <= round(icon_width) <= STANDALONE_METRIC_ICON_MAX_PX)


def _card_width_targets(available, needs):
    remaining, count = available, len(needs)
    for need in sorted(needs, reverse=True):
        if need <= remaining / count:
            break
        remaining -= need
        count -= 1
    common = remaining / count if count else 0
    return [max(need, common) for need in needs]


def _card_columns(first, last, count, widths, needs, gap_columns=1, target_width=None,
                  content_weights=None):
    """Plan gapped cards or contiguous fields, optionally weighted by content."""
    size = last - first + 1
    if size < count + gap_columns * (count - 1):
        return None
    edges = [0]
    for col in range(first, last + 1):
        edges.append(edges[-1] + widths[col])
    # Reusing a measured width must preserve the same physical column boundary.
    tolerance = 1e-7

    def reserve(required):
        starts, end = [0] * count, size
        for index in range(count - 1, -1, -1):
            if end <= 0:
                return None
            start = bisect_right(edges, edges[end] - required[index] + tolerance, 0, end) - 1
            if start < 0:
                return None
            starts[index] = start
            end = start - gap_columns
        return starts

    if reserve(needs) is None:
        return None
    if count == 1:
        end = size if target_width is None else bisect_left(edges, max(needs[0], target_width) - tolerance, 1)
        return [(first, first + end - 1)] if end <= size else None
    required = list(needs)
    if gap_columns:
        if target_width is None:
            low, high = 0, edges[-1] / count
            for _ in range(40):
                middle = (low + high) / 2
                if reserve([max(need, middle) for need in needs]) is None:
                    high = middle
                else:
                    low = middle
            target_width = max(0, low - 1e-7)
        required = [max(need, target_width) for need in needs]
    latest = reserve(required)
    if latest is None:
        return None
    ranges, previous_end = [], 0
    for index in range(count):
        if index == count - 1:
            start, end = (latest[index] if gap_columns else previous_end), size
        else:
            max_end = latest[index + 1] - gap_columns
            if not gap_columns:
                start = previous_end
                available_width = edges[-1] - edges[start]
                target = (available_width * content_weights[index] / sum(content_weights[index:])
                          if content_weights is not None else
                          _card_width_targets(available_width, needs[index:])[0])
                minimum_end = bisect_left(edges, edges[start] + needs[index] - tolerance, start + 1, max_end + 1)
                end = min(range(minimum_end, max_end + 1),
                          key=lambda stop: abs(edges[stop] - edges[start] - target))
            elif index == 0:
                start = 0
                end = bisect_left(edges, required[index] - tolerance, 1, max_end + 1)
            else:
                candidates = []
                for start in range(previous_end + gap_columns, latest[index] + 1):
                    end = bisect_left(edges, edges[start] + required[index] - tolerance, start + 1, max_end + 1)
                    if end > max_end:
                        continue
                    before = edges[start] - edges[previous_end]
                    after = (edges[-1] - edges[end] - sum(required[index + 1:])) / (count - index - 1)
                    candidates.append(((edges[end] - edges[start] - required[index]) ** 2,
                                       (before - after) ** 2, start, end))
                if not candidates:
                    return None
                _, _, start, end = min(candidates)
        ranges.append((first + start, first + end - 1))
        previous_end = end
    if gap_columns and any(sum(widths[col] for col in range(left[1] + 1, right[0])) <= 0
                           for left, right in zip(ranges, ranges[1:])):
        return None
    return ranges


def _kpi_value_height(size):
    """Reserve one line of digits plus vertical space for font ascenders and descenders."""
    return math.ceil(size * 1.25) + 2


def _internal_link_target(ws, sheet, address):
    if sheet not in ws.parent.sheetnames:
        raise ValueError("navigation target does not exist")
    if not isinstance(address, str) or not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]*", address):
        raise ValueError("navigation cell must be an A1 cell address")
    _, _, right, bottom = range_boundaries(address)
    if right > 16384 or bottom > 1048576:
        raise ValueError("navigation cell is outside Excel bounds")
    return "'{}'!{}".format(sheet.replace("'", "''"), address)


def set_internal_link(cell, sheet, *, display, target_cell="A1"):
    """Write an internal text link with an explicit, nonempty display label."""
    if not isinstance(display, str) or not display.strip():
        raise ValueError("internal links need nonempty display text")
    if cell.data_type == "f" or (cell.value is not None and not isinstance(cell.value, str)):
        raise ValueError("keep calculated, numeric and date values in a separate data cell")
    target = _internal_link_target(cell.parent, sheet, target_cell)
    cell.value = display
    cell.data_type = "s"
    cell.hyperlink = Hyperlink(ref=cell.coordinate, location=target, display=display)
    return cell


def _write_navigation_link(cell, entry, colors=None):
    label = entry.get("label", entry["sheet"])
    set_internal_link(cell, entry["sheet"], display=label, target_cell=entry.get("cell", "A1"))
    if colors is None:
        colors = _sheet_theme(cell.parent)
    font = copy(cell.font)
    font.color, font.underline = colors["accent"].lstrip("#"), "single"
    cell.font = font


def _normalize_back(back):
    if back is None:
        return None
    if isinstance(back, (tuple, list)) and len(back) == 2:
        return {"display": str(back[0]), "sheet": str(back[1]), "cell": "A1"}
    if isinstance(back, dict) and "sheet" in back and ("display" in back or "label" in back):
        disp = back.get("display") if "display" in back else back.get("label")
        return {"display": str(disp), "sheet": str(back["sheet"]), "cell": str(back.get("cell", "A1"))}
    raise ValueError('back must be {"display": ..., "sheet": ...} or (display, sheet)')


def _strip_hash_rgb(value):
    if isinstance(value, str):
        cleaned = value.strip().lstrip("#")
        if re.fullmatch(r"[0-9A-Fa-f]{6}", cleaned):
            return cleaned.upper()
    return value


def _sanitize_color_props(props):
    if props is None:
        return
    if getattr(props, "solidFill", None) is not None:
        sf = props.solidFill
        if isinstance(sf, str):
            props.solidFill = _strip_hash_rgb(sf)
        elif getattr(sf, "srgbClr", None) is not None:
            sf.srgbClr = _strip_hash_rgb(sf.srgbClr)
    line = getattr(props, "line", None)
    if line is not None and getattr(line, "solidFill", None) is not None:
        lsf = line.solidFill
        if isinstance(lsf, str):
            line.solidFill = _strip_hash_rgb(lsf)
        elif getattr(lsf, "srgbClr", None) is not None:
            lsf.srgbClr = _strip_hash_rgb(lsf.srgbClr)


def _sanitize_chart_colors(chart):
    """Strip stray leading '#' from OOXML srgbClr values on series and data points."""
    for group in getattr(chart, "_charts", None) or [chart]:
        for series in getattr(group, "series", ()):
            _sanitize_color_props(getattr(series, "graphicalProperties", None))
            for pt in getattr(series, "data_points", ()):
                _sanitize_color_props(getattr(pt, "graphicalProperties", None))
    return chart


def style_chart(chart, colors=None, slice_labels=None):
    """Single styling path for native, typed, dashboard and standalone charts.

    Accepts a theme palette dict, a theme name string, or None (default theme).
    """
    if colors is None or isinstance(colors, str):
        colors = load_theme(colors or DEFAULT_REPORT_THEME)
    _sanitize_chart_colors(chart)
    labels = slice_labels if slice_labels is not None else getattr(chart, "_excel_slice_labels", "default")
    legend = getattr(chart, "_excel_chart_legend", None)
    if legend is True and chart.legend is None:
        from openpyxl.chart.legend import Legend
        chart.legend = Legend()
    legend_pos = getattr(chart, "_excel_chart_legend_position", None) or "b"
    apply_explicit_chart_layout(chart, legend_position=legend_pos, slice_labels=labels, colors=colors)
    if legend is False:
        chart.legend = None
    palette = getattr(chart, "_excel_chart_colors", None)
    kind = getattr(chart, "_excel_chart_kind", None)
    if palette is None and kind is not None:
        slices = kind in ("pie", "doughnut")
        count = getattr(chart, "_excel_chart_color_count")
        merged = getattr(chart, "_excel_chart_merged")
        palette = report_palette(colors, count - int(merged), chart._excel_chart_palette, slices=slices)
        if merged:
            palette = palette[:count - 1] + [colors.get("series-other", colors["muted"])]
    if palette is None and "series_mode" in colors:
        groups = chart._charts
        slice_counts = [_slice_count(series) for group in groups if _is_slice_chart(group)
                        for series in group.series]
        count = max([1, sum(len(group.series) for group in groups)] + slice_counts)
        palette = report_palette(colors, count, slices=bool(slice_counts))
    apply_chart_palette(chart, palette or colors["series"])
    if kind in ("stacked", "stacked_bar") and chart.dataLabels and chart.dataLabels.showVal:
        _style_stacked_labels(chart)
    return chart


def _style_stacked_labels(chart):
    try:
        from .excel_chart_style import _rich_text, _text_properties
    except ImportError:
        from excel_chart_style import _rich_text, _text_properties

    base = chart.dataLabels
    for series in chart.series:
        fill = series.graphicalProperties.solidFill
        rgb = fill if isinstance(fill, str) else getattr(fill, "srgbClr", None)
        if not rgb:
            continue
        fg = max(("FFFFFF", "111827"), key=lambda color: contrast(rgb, color))
        props = _text_properties(8, "Arial", "微软雅黑")
        props.solidFill = fg
        label = deepcopy(base)
        label.dLblPos = "ctr"
        label.txPr = _rich_text(props)
        series.dLbls = label


def _is_slice_chart(group):
    return group.__class__.__name__ in {"PieChart", "DoughnutChart", "PieChart3D"}


def _slice_count(series):
    values = series.val
    count = None
    if values is not None and values.numRef is not None:
        reference = values.numRef.f or ""
        try:
            left, top, right, bottom = range_boundaries(reference.rpartition("!")[2].replace("$", ""))
            if None not in (left, top, right, bottom):
                count = (right - left + 1) * (bottom - top + 1)
        except ValueError:
            pass
        if count is None and values.numRef.numCache is not None:
            count = values.numRef.numCache.ptCount
    elif values is not None and values.numLit is not None:
        count = values.numLit.ptCount
    return count or 0


def _chart_has_explicit_color(chart):
    for group in chart._charts:
        for series in group.series:
            props = series.graphicalProperties
            line_fill = props.line.solidFill if props.line is not None else None
            if any(v is not None for v in (props.solidFill, props.gradFill, props.pattFill, line_fill)):
                return True
            for pt in series.data_points:
                p = pt.graphicalProperties
                if any(v is not None for v in (p.solidFill, p.gradFill, p.pattFill)):
                    return True
    return False


def _ensure_chart_palettes(workbook):
    wb_theme = getattr(workbook, "_excel_component_theme", None) or stored_theme(workbook)
    for ws in workbook.worksheets:
        if not ws._charts or getattr(ws, "_excel_preserved_sheet", False):
            continue
        theme_name = getattr(ws, "_excel_component_theme", None) or wb_theme
        colors = load_theme(theme_name) if theme_name is not None else None
        for chart in ws._charts:
            _sanitize_chart_colors(chart)
            if colors is None:
                continue
            groups = getattr(chart, "_charts", None) or [chart]
            if not any(group.series for group in groups):
                continue
            if _chart_has_explicit_color(chart):
                continue
            if getattr(chart, "graphical_properties", None) is None:
                style_chart(chart, colors)
                continue
            slice_counts = [_slice_count(series) for group in groups if _is_slice_chart(group)
                            for series in group.series]
            count = max([1, sum(len(group.series) for group in groups)] + slice_counts)
            palette = report_palette(colors, count, slices=bool(slice_counts)) if "series_mode" in colors else colors["series"]
            apply_chart_palette(chart, palette)


def _inset_axis_start(min_idx, max_idx, sizes_px, pad_px):
    """Map an inset left/top edge to a non-negative in-cell (0-based idx, offset_emu)."""
    rem = float(pad_px)
    idx = min_idx
    while idx < max_idx:
        cell_px = max(0.0, float(sizes_px.get(idx, 0.0) or 0.0))
        if cell_px > rem:
            return idx - 1, int(round(rem * 9525))
        rem -= cell_px
        idx += 1
    last_px = max(0.0, float(sizes_px.get(max_idx, 0.0) or 0.0))
    return max_idx - 1, int(round(min(rem, last_px) * 9525))


def _inset_axis_end(min_idx, max_idx, sizes_px, pad_px):
    """Map an inset right/bottom edge to a non-negative in-cell (0-based idx, offset_emu)."""
    rem = float(pad_px)
    idx = max_idx
    while idx > min_idx:
        cell_px = max(0.0, float(sizes_px.get(idx, 0.0) or 0.0))
        if cell_px >= rem:
            return idx - 1, int(round((cell_px - rem) * 9525))
        rem -= cell_px
        idx -= 1
    first_px = max(0.0, float(sizes_px.get(min_idx, 0.0) or 0.0))
    return min_idx - 1, int(round(max(0.0, first_px - rem) * 9525))


def _inset_two_cell_anchor(min_col, min_row, max_col, max_row, col_widths_px, row_heights_px, pad_px):
    """Build an ECMA-376 compliant TwoCellAnchor with non-negative in-cell offsets."""
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
    total_w = sum(max(0.0, float(col_widths_px.get(c, 0.0) or 0.0)) for c in range(min_col, max_col + 1))
    total_h = sum(max(0.0, float(row_heights_px.get(r, 0.0) or 0.0)) for r in range(min_row, max_row + 1))
    pad_x = min(float(pad_px), max(0.0, (total_w - 1.0) / 2.0)) if total_w > 1.0 else 0.0
    pad_y = min(float(pad_px), max(0.0, (total_h - 1.0) / 2.0)) if total_h > 1.0 else 0.0
    from_col, from_col_off = _inset_axis_start(min_col, max_col, col_widths_px, pad_x)
    from_row, from_row_off = _inset_axis_start(min_row, max_row, row_heights_px, pad_y)
    to_col, to_col_off = _inset_axis_end(min_col, max_col, col_widths_px, pad_x)
    to_row, to_row_off = _inset_axis_end(min_row, max_row, row_heights_px, pad_y)
    return TwoCellAnchor(
        _from=AnchorMarker(col=from_col, row=from_row, colOff=from_col_off, rowOff=from_row_off),
        to=AnchorMarker(col=to_col, row=to_row, colOff=to_col_off, rowOff=to_row_off),
    )


def _collect_row_heights_px(ws, start_row, end_row, default_rh):
    """Ensure rows in [start_row, end_row] have explicit heights and return (row_heights_px, total_h_px)."""
    row_heights_px = {}
    total_h_px = 0.0
    for rr in range(start_row, end_row + 1):
        if not ws.row_dimensions[rr].height:
            ws.row_dimensions[rr].height = default_rh
        rh_px = ws.row_dimensions[rr].height * 96.0 / 72.0
        row_heights_px[rr] = rh_px
        total_h_px += rh_px
    return row_heights_px, total_h_px


def _clamp_standalone_charts(workbook):
    """Clamp unconstrained string/OneCellAnchor charts on non-dashboard component sheets to visible body width."""
    from openpyxl.drawing.spreadsheet_drawing import OneCellAnchor
    from openpyxl.utils.cell import coordinate_from_string

    for ws in workbook.worksheets:
        if (
            not ws._charts
            or getattr(ws, "_excel_dashboard_canvas", False)
            or getattr(ws, "_excel_preserved_sheet", False)
        ):
            continue
        content_cols = getattr(ws, "_excel_table_content_cols", None)
        if content_cols is not None:
            col_start, col_end = content_cols
        elif getattr(ws, "_excel_body_columns", None):
            body_start, body_end = _columns(ws._excel_body_columns)
            body_widths = _widths(ws, body_start, body_end)
            vis = [col for col in range(body_start, body_end + 1) if body_widths[col] > 0]
            if not vis:
                continue
            col_start, col_end = vis[0], vis[-1]
        else:
            continue
        all_widths = _widths(ws, col_start, col_end)
        vis_widths = {
            col: width
            for col, width in all_widths.items()
            if width > 0
        }
        body_px = sum(vis_widths.values())
        if body_px < 180:
            continue
        for chart in ws._charts:
            if getattr(chart, "_excel_fitted_anchor", False):
                continue
            anchor = chart.anchor
            if isinstance(anchor, str):
                col_l, start_row = coordinate_from_string(anchor)
                start_col = range_boundaries(f"{col_l}1:{col_l}1")[0]
            elif isinstance(anchor, OneCellAnchor):
                start_col = anchor._from.col + 1
                start_row = anchor._from.row + 1
            else:
                continue
            if start_col > col_end:
                continue
            # Clamp when anchored on hidden left columns or wider than the remaining visible body width.
            eff_start = col_start if start_col < col_start else start_col
            avail_px = sum(w for col, w in vis_widths.items() if col >= eff_start)
            avail_cm = (avail_px - 8) * 2.54 / 96.0
            cur_w = float(getattr(chart, "width", 15) or 15)
            if start_col >= col_start and cur_w <= avail_cm:
                continue
            cur_h = float(getattr(chart, "height", 7.5) or 7.5)
            h_px = max(140.0, cur_h * 96.0 / 2.54)
            default_rh = ws.sheet_format.defaultRowHeight or 18
            acc_px, end_row = 0.0, start_row
            while acc_px < h_px and end_row < start_row + 40:
                rh = ws.row_dimensions[end_row].height
                acc_px += (rh if rh else default_rh) * 96.0 / 72.0
                if acc_px >= h_px:
                    break
                end_row += 1
            end_row = max(start_row + 5, end_row)
            row_heights_px, total_h_px = _collect_row_heights_px(ws, start_row, end_row, default_rh)
            chart.width = max(1.0, (avail_px - 8) * 2.54 / 96.0)
            chart.height = max(1.0, (total_h_px - 8) * 2.54 / 96.0)
            chart.anchor = _inset_two_cell_anchor(
                eff_start, start_row, col_end, end_row, vis_widths, row_heights_px, 4
            )
            # Extend print_area bottom if chart extends below the current print_area.
            _extend_print_area(ws, end_row + 1, start_col=eff_start, start_row=start_row)


def save_workbook(workbook, path):
    """Save workbook with theme fallback for uncolored native charts, standalone chart clamping, and solid databars."""
    _ensure_chart_palettes(workbook)
    _clamp_standalone_charts(workbook)
    return _save_workbook_raw(workbook, path)


def apply_chart_palette(chart, palette):
    """Apply categorical defaults, preserving explicit series/data-point colors."""
    index = 0
    for group in chart._charts:
        for series in group.series:
            properties = series.graphicalProperties
            line = properties.line
            line_fill = line.solidFill if line is not None else None
            explicit_color = any(
                value is not None
                for value in (
                    properties.solidFill, properties.gradFill, properties.pattFill,
                    line_fill,
                )
            )
            if not explicit_color:
                color = palette[index % len(palette)].lstrip("#")
                properties.solidFill = color
                if line is not None and line.solidFill is None and not line.noFill:
                    line.solidFill = color
            if _is_slice_chart(group):
                count = _slice_count(series)
                points = {point.idx: point for point in series.data_points}
                for category in range(0 if explicit_color else (count or 0)):
                    point = points.setdefault(category, DataPoint(idx=category))
                    props = point.graphicalProperties
                    if props.solidFill is None and props.gradFill is None and props.pattFill is None:
                        props.solidFill = palette[category % len(palette)].lstrip("#")
                series.data_points = [points[key] for key in sorted(points)]
            index += 1


def _set_chart_spacer_row(ws, spacer_row, height=31):
    """Apply trailing chart spacer height only when spacer_row is genuinely unused."""
    if spacer_row > 1048576:
        return
    dimension = ws.row_dimensions.get(spacer_row)
    if dimension is not None and (dimension.height is not None or dimension.hidden):
        return
    if any(
        cell.row == spacer_row and (cell.value is not None or cell.has_style)
        for cell in ws._cells.values()
    ):
        return
    if any(
        merged.min_row <= spacer_row <= merged.max_row
        for merged in ws.merged_cells.ranges
    ):
        return
    for item in ws._charts + ws._images:
        anchor = item.anchor
        if isinstance(anchor, str):
            _, anchor_row, _, _ = range_boundaries(anchor)
            if anchor_row == spacer_row:
                return
        elif getattr(anchor, "_from", None) is not None:
            start_row = anchor._from.row + 1
            to_marker = getattr(anchor, "to", None)
            end_row = to_marker.row + 1 if to_marker is not None else start_row
            if start_row <= spacer_row <= end_row:
                return
    ws.row_dimensions[spacer_row].height = height


_PRINT_AREA_RANGE_RE = re.compile(
    r"(?:(?:'(?:[^']|'')*'|[^'!,\s]+)!)?(\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?)"
)


def _chart_bottom_row(ws):
    bottom = ws.max_row or 1
    default_rh = ws.sheet_format.defaultRowHeight
    if not default_rh or default_rh <= 0:
        default_rh = 18.0
    default_rh_px = default_rh * 96.0 / 72.0
    max_defined = max(ws.max_row or 1, max((k for k in ws.row_dimensions if isinstance(k, int)), default=1))
    for item in ws._charts:
        anchor = item.anchor
        if isinstance(anchor, str):
            try:
                _, r, _, _ = range_boundaries(anchor)
                bottom = max(bottom, r + 14)
            except Exception:
                pass
        else:
            to_m = getattr(anchor, "to", None)
            from_m = getattr(anchor, "_from", None)
            if to_m is not None:
                bottom = max(bottom, to_m.row + 1)
            elif from_m is not None:
                ext = getattr(anchor, "ext", None)
                cy = getattr(ext, "cy", None) if ext is not None else None
                if cy and cy > 0:
                    start_r = from_m.row + 1
                    row_off_px = (getattr(from_m, "rowOff", 0) or 0) / 9525.0
                    need_px = row_off_px + cy / 9525.0
                    acc_px = 0.0
                    cur_r = start_r
                    scan_limit = min(1048576, max(max_defined, start_r))
                    while cur_r <= scan_limit:
                        dim = ws.row_dimensions.get(cur_r)
                        if dim is not None and dim.hidden:
                            rh_px = 0.0
                        else:
                            rh = dim.height if (dim is not None and dim.height is not None) else default_rh
                            rh_px = rh * 96.0 / 72.0
                        acc_px += rh_px
                        if acc_px >= need_px - 0.5:
                            break
                        cur_r += 1
                    else:
                        rem = max(0.0, need_px - 0.5 - acc_px)
                        extra_rows = math.ceil(rem / default_rh_px) if rem > 0 else 0
                        cur_r = min(1048576, scan_limit + extra_rows)
                    bottom = max(bottom, cur_r)
                else:
                    bottom = max(bottom, from_m.row + 15)
    return bottom


def _parse_print_areas(raw_print_area):
    from openpyxl.worksheet.cell_range import CellRange
    items = raw_print_area if isinstance(raw_print_area, (list, tuple)) else [str(raw_print_area)]
    areas = []
    for item in items:
        for match in _PRINT_AREA_RANGE_RE.finditer(str(item)):
            pa_str = match.group(1).replace("$", "").strip()
            try:
                areas.append(CellRange(pa_str))
            except Exception:
                continue
    return areas


def _pick_print_area_index(areas, start_col, end_col, start_row, end_row):
    if len(areas) == 1 or start_col is None:
        return 0
    chart_end_col = end_col if end_col is not None else start_col
    chart_start_row = start_row if start_row is not None else end_row
    col_matches = []
    for idx, area in enumerate(areas):
        overlap = min(area.max_col, chart_end_col) - max(area.min_col, start_col) + 1
        if overlap > 0:
            v_dist = max(0, chart_start_row - area.max_row, area.min_row - end_row)
            col_matches.append((v_dist, -overlap, idx))
    if col_matches:
        return min(col_matches)[2]
    return None


def _extend_print_area(ws, end_row, end_col=None, *, start_col=None, start_row=None):
    if not ws.print_area:
        return
    areas = _parse_print_areas(ws.print_area)
    if not areas:
        return
    target_idx = _pick_print_area_index(areas, start_col, end_col, start_row, end_row)
    formatted = [
        f"{get_column_letter(area.min_col)}{area.min_row}:{get_column_letter(area.max_col)}{area.max_row}"
        for area in areas
    ]
    if target_idx is None:
        chart_end_col = end_col if end_col is not None else start_col
        chart_start_row = start_row if start_row is not None else end_row
        formatted.append(
            f"{get_column_letter(start_col)}{chart_start_row}:{get_column_letter(chart_end_col)}{end_row}"
        )
        ws.print_area = formatted
        return
    pa = areas[target_idx]
    new_min_col = min(pa.min_col, start_col) if start_col is not None else pa.min_col
    new_min_row = min(pa.min_row, start_row) if start_row is not None else pa.min_row
    new_max_row = max(pa.max_row, end_row)
    new_max_col = max(pa.max_col, end_col) if end_col is not None else pa.max_col
    if (new_min_col, new_min_row, new_max_col, new_max_row) == (pa.min_col, pa.min_row, pa.max_col, pa.max_row):
        return
    formatted[target_idx] = (
        f"{get_column_letter(new_min_col)}{new_min_row}:{get_column_letter(new_max_col)}{new_max_row}"
    )
    ws.print_area = formatted[0] if len(formatted) == 1 else formatted


def add_chart(ws, chart_or_kind, anchor=None, *, theme=None, title=None, cats=None, series=None,
              number_format=None, labels=None, line=None, legend=None, colors=None, merge=None,
              palette="auto", height_px=260, slice_labels=None):
    """Build (or accept), theme-style, and anchor a native chart on any non-page worksheet.

    Works on Book.table() sheets, BookView sheets, or arbitrary openpyxl worksheets.
    """
    if isinstance(height_px, bool) or not isinstance(height_px, (int, float)) or not math.isfinite(height_px):
        height_px = 260.0
    else:
        height_px = max(160.0, float(height_px))

    if isinstance(chart_or_kind, str):
        if cats is None or series is None:
            raise ValueError("chart type requires cats and series")
        try:
            from .excel_chart_builder import build_chart
        except ImportError:
            from excel_chart_builder import build_chart
        chart = build_chart(
            ws.parent, chart_or_kind, cats=cats, series=series,
            number_format=number_format, labels=labels, line=line,
            legend=legend, colors=colors, merge=merge, palette=palette,
        )
    else:
        chart = chart_or_kind

    if isinstance(title, str) and title.strip():
        chart.title = title.strip()

    theme_colors = _sheet_theme(ws, theme)
    style_chart(chart, theme_colors, slice_labels=slice_labels)

    padding = 7
    default_rh = ws.sheet_format.defaultRowHeight or 18.0
    if isinstance(anchor, str) and ":" in anchor:
        col_start, row_start, col_end, row_end = range_boundaries(anchor)
        region = anchor
        for rr in range(row_start, row_end + 1):
            if not ws.row_dimensions[rr].height:
                ws.row_dimensions[rr].height = default_rh
        avail_px = sum(_widths(ws, col_start, col_end).values())
        total_h_px = sum(
            0.0 if ws.row_dimensions[rr].hidden else (ws.row_dimensions[rr].height or default_rh) * 96.0 / 72.0
            for rr in range(row_start, row_end + 1)
        )
        if avail_px <= 2 * padding or total_h_px <= 2 * padding:
            raise ValueError("chart region is too small")
        chart.width = (avail_px - 2 * padding) * 2.54 / 96.0
        chart.height = (total_h_px - 2 * padding) * 2.54 / 96.0
        fit_chart_to_range(chart, ws, region, padding_px=padding)
        chart._excel_fitted_anchor = True
        ws.add_chart(chart)
        _extend_print_area(ws, row_end + 1, col_end, start_col=col_start, start_row=row_start)
        return chart

    # Determine bounding columns from sheet metadata or sensible default.
    content_cols = getattr(ws, "_excel_table_content_cols", None)
    if content_cols is not None:
        body_c1, body_c2 = content_cols
    elif getattr(ws, "_excel_body_columns", None):
        body_c1, body_c2 = _columns(ws._excel_body_columns)
    else:
        col_a = ws.column_dimensions.get("A")
        col_a_width = col_a.width if col_a is not None else None
        body_c1 = 2 if (col_a_width or 8.43) < 4 else 1
        body_c2 = max(body_c1 + 5, min(ws.max_column or (body_c1 + 7), body_c1 + 11))

    if isinstance(anchor, str) and anchor.strip():
        from openpyxl.utils.cell import coordinate_from_string
        col_l, start_row = coordinate_from_string(anchor.strip().replace("$", ""))
        start_col = range_boundaries(f"{col_l}1:{col_l}1")[0]
    else:
        start_col = body_c1
        start_row = _chart_bottom_row(ws) + 2

    # Choose end_col within body width (extending right when narrow or anchored right of the table).
    max_c2 = min(16384, max(body_c2, start_col + 24))
    widths = _widths(ws, start_col, max_c2)
    vis_cols = [col for col in range(start_col, max_c2 + 1) if widths.get(col, 0) > 0]
    if not vis_cols:
        vis_cols = list(range(start_col, min(16384, start_col + 6)))
    acc_w, end_col = 0.0, vis_cols[0]
    inside_body = start_col <= body_c2
    for col in vis_cols:
        acc_w += widths.get(col, DEFAULT_COLUMN_WIDTH_PIXELS)
        end_col = col
        if inside_body and col >= body_c2 and acc_w >= 240.0:
            break
        if (not inside_body or col > body_c2) and acc_w >= 480.0:
            break
        if acc_w >= 860.0:
            break

    # Allocate vertical rows covering height_px + 2*padding.
    target_px = height_px + 2 * padding
    acc_h, end_row = 0.0, start_row - 1
    while (acc_h < target_px or (end_row - start_row + 1) < 6) and (end_row - start_row + 1) < 40:
        end_row += 1
        if not ws.row_dimensions[end_row].height:
            ws.row_dimensions[end_row].height = default_rh
        if not ws.row_dimensions[end_row].hidden:
            acc_h += (ws.row_dimensions[end_row].height or default_rh) * 96.0 / 72.0

    if acc_w <= 2 * padding or acc_h <= 2 * padding:
        raise ValueError("chart region is too small")
    region = _range(start_col, start_row, end_col, end_row)
    chart.width = (acc_w - 2 * padding) * 2.54 / 96.0
    chart.height = (acc_h - 2 * padding) * 2.54 / 96.0
    fit_chart_to_range(chart, ws, region, padding_px=padding)
    chart._excel_fitted_anchor = True
    ws.add_chart(chart)
    _set_chart_spacer_row(ws, end_row + 1, height=12)
    _extend_print_area(ws, end_row + 1, max(body_c2, end_col), start_col=start_col, start_row=start_row)
    return chart


def add_chart_block(ws, row, chart, body_columns=None, theme=None, slice_labels="default"):
    if slice_labels not in ("default", "preserve"):
        raise ValueError("slice_labels must be default or preserve")
    body_columns = _body_columns(ws, body_columns)
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    widths = _widths(ws, first, last)
    padding = 7
    # Fill the configured body without a fixed width ceiling; preserve chart height.
    width = sum(widths.values())
    if width <= 2 * padding or not math.isfinite(chart.height) or chart.height <= 0:
        raise ValueError("chart needs a positive height and readable body width")
    chart.width = (width - 2 * padding) * 2.54 / 96
    height_pt = (chart.height * 96 / 2.54 + 2 * padding) * 72 / 96
    count = max(1, math.ceil(height_pt / 409))
    end = _reserve(ws, row, first, last, [height_pt / count] * count)
    region = _range(first, row, last, end)
    ws.merge_cells(region)
    style_chart(chart, colors, slice_labels=slice_labels)
    fit_chart_to_range(chart, ws, region, padding_px=padding)
    chart._excel_fitted_anchor = True
    _set_chart_spacer_row(ws, end + 1)
    ws.add_chart(chart)
    return _result(ws, "native_chart", row, end, first, last, chart_region=region)


def add_chart_pair(ws, row, left_chart, right_chart, body_columns=None,
                   theme=None, gap_columns=1, slice_labels="default"):
    """Place two equal-width native charts in one full-body row block.

    The caller supplies bound chart objects. The pair shares row height, chart
    width and outer padding; a one-to-three-column gap separates the frames.
    """
    if slice_labels not in ("default", "preserve"):
        raise ValueError("slice_labels must be default or preserve")
    if type(gap_columns) is not int or not 1 <= gap_columns <= 3:
        raise ValueError("chart pair gap_columns must be an integer between 1 and 3")
    body_columns = _body_columns(ws, body_columns)
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    if left_chart is right_chart:
        raise ValueError("chart pair requires two distinct chart objects")
    widths = _widths(ws, first, last)
    candidates = []
    for split in range(first, last - gap_columns):
        right_start = split + gap_columns + 1
        left_px = sum(widths[c] for c in range(first, split + 1))
        right_px = sum(widths[c] for c in range(right_start, last + 1))
        if min(left_px, right_px) >= 272 + 20:
            candidates.append((abs(left_px - right_px), split, left_px, right_px))
    if not candidates:
        raise ValueError("chart pair needs two regions at least 292px wide; widen the body or stack charts")
    _, split, left_px, right_px = min(candidates)
    right_start = split + gap_columns + 1
    chart_width = (min(left_px, right_px) - 20) * 2.54 / 96
    pair_height = max(float(chart.height) for chart in (left_chart, right_chart))
    height_pt = (pair_height * 96 / 2.54 + 20) * 72 / 96
    row_count = max(1, math.ceil(height_pt / 409))
    end = _reserve(ws, row, first, last, [height_pt / row_count] * row_count)
    regions = ["{}{}:{}{}".format(get_column_letter(first), row, get_column_letter(split), end),
               "{}{}:{}{}".format(get_column_letter(right_start), row, get_column_letter(last), end)]
    for chart, region in zip((left_chart, right_chart), regions):
        chart.width, chart.height = chart_width, pair_height
        style_chart(chart, colors, slice_labels=slice_labels)
        fit_chart_to_range(chart, ws, region, padding_px=7)
        chart._excel_fitted_anchor = True
        ws.add_chart(chart)
    _set_chart_spacer_row(ws, end + 1)
    result = _result(ws, "native_chart_pair", row, end, first, last)
    result["chart_regions"] = regions
    return result


def apply_workbook_layout(wb, sheet_order=None, active_sheet=None, print_areas=None):
    """Explicit construction-time edits only; omitted settings stay unchanged.

    This helper only applies settings explicitly supplied by the caller.
    """
    if sheet_order is not None:
        if (not isinstance(sheet_order, (list, tuple)) or
                any(not isinstance(name, str) for name in sheet_order) or
                len(sheet_order) != len(wb.sheetnames) or set(sheet_order) != set(wb.sheetnames)):
            raise ValueError("sheet_order must list every worksheet exactly once")
    if active_sheet is not None:
        if active_sheet not in wb.sheetnames or wb[active_sheet].sheet_state != "visible":
            raise ValueError("active_sheet must name a visible worksheet")
    if print_areas is not None:
        if not isinstance(print_areas, dict):
            raise ValueError("print_areas must map worksheet names to bounded ranges")
        # Validate all requests before applying any changes.
        for name, area in print_areas.items():
            if name not in wb.sheetnames:
                raise ValueError("unknown print-area worksheet: {}".format(name))
            bounds = range_boundaries(area)
            if any(value is None for value in bounds):
                raise ValueError("print areas must be bounded ranges")
    if sheet_order is not None:
        active = wb.active
        for index, name in enumerate(sheet_order):
            wb.move_sheet(wb[name], index - wb.sheetnames.index(name))
        if active is not None:
            wb.active = wb.sheetnames.index(active.title)
    if active_sheet is not None:
        wb.active = wb.sheetnames.index(active_sheet)
    for name, area in (print_areas or {}).items():
        wb[name].print_area = area


def add_chart_image(ws, row, image, source_range, snapshot_note, body_columns=None,
                    theme=None):
    """Place an already-computed static image and its visible snapshot note."""
    if not source_range or "!" not in source_range or not snapshot_note.strip():
        raise ValueError("static images require a source range and visible snapshot/rebuild note")
    if image.width <= 0 or image.height <= 0:
        raise ValueError("image dimensions must be positive")
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
    from openpyxl.drawing.xdr import XDRPositiveSize2D
    body_columns = _body_columns(ws, body_columns)
    colors = _sheet_theme(ws, theme)
    first, last = _columns(body_columns)
    width = sum(_widths(ws, first, last).values())
    padding = 8
    scale = min(1, (width - 2 * padding) / image.width)
    if scale <= 0:
        raise ValueError("image region is too narrow")
    image.width *= scale
    image.height *= scale
    height_pt = (image.height + 2 * padding) * 72 / 96
    count = max(1, math.ceil(height_pt / 20))
    heights = [height_pt / count] * count + [31, _height(snapshot_note, width, 9)]
    end = _reserve(ws, row, first, last, heights)
    image.anchor = OneCellAnchor(
        _from=AnchorMarker(col=first - 1, row=row - 1, colOff=padding * 9525, rowOff=padding * 9525),
        ext=XDRPositiveSize2D(cx=int(image.width * 9525), cy=int(image.height * 9525)))
    ws.add_image(image)
    _merged_line(ws, end, first, last, snapshot_note, colors, size=9, color=colors["muted"])
    return _result(ws, "static_image", row, end, first, last,
                   bindings=[{"source_range": source_range, "snapshot_note": snapshot_note}],
                   chart_region=_range(first, row, last, row + count - 1))


def __getattr__(name):
    if name in ("brand_theme", "record_theme", "workbook_theme"):
        return getattr(_report_theme, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
