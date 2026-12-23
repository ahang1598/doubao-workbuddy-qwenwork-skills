"""Workbook-level theme, typed input tables and symbolic formula references.

from scripts.excel_book import Book, Col
book = Book(theme='焦糖暖棕')
t = book.table('记录', [Col('名称'), Col('金额','money'),
                         Col('税额','money',formula='=[金额]*0.1')], rows=[['A',100]], capacity=100)
p = book.page('总览', '经营总览')
p.row().card(12, '总额').metric({'formula':'=SUM({记录.金额})','display_value':'100'})
book.save('结果.xlsx')
"""
from copy import copy
from datetime import date, time
import math
from pathlib import Path
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import coordinate_from_string, quote_sheetname

try:
    from . import excel_components as c
    from .excel_design_controls import (
        KIND_ALIASES, add_bar, add_fade, add_highlight, add_levels, add_posneg, add_status,
        coerce, format_for, normalize_kind, tone_colors, validate_input,
    )
    from .excel_load_workbook import load_workbook as _load_existing_workbook
except ImportError:
    import excel_components as c
    from excel_design_controls import (
        KIND_ALIASES, add_bar, add_fade, add_highlight, add_levels, add_posneg, add_status,
        coerce, format_for, normalize_kind, tone_colors, validate_input,
    )
    from excel_load_workbook import load_workbook as _load_existing_workbook

MARGIN_COL_WIDTH = (24 - 5) / 7  # 24px left/right page margin, matching designer TableSheet.
TOP_MARGIN_PT = 12
TITLE_ROW_PT = 31.5
SUB_ROW_PT = 18
GAP_ROW_PT = 7.5
TOTAL_ROW_PT = 24
LONG_TABLE_ROWS = 30   # 预留行数超过它算长表，合计改成页头摘要
MAX_EMPTY_CAPACITY = 10000
HEADER_MIN_PT = 24
DATA_MIN_PT = 21
BOTTOM_MARGIN_PT = 12
NUMERIC_KINDS = ('money', 'number', 'int', 'pct')
CENTER_KINDS = ('status', 'check')


_KIND_ALIASES = KIND_ALIASES
_TOTAL_ALIASES = {'sum': 'sum', 'count': 'count', 'avg': 'avg', 'average': 'avg', 'mean': 'avg'}


def _normalize_col_formula(formula):
    if formula is None or not isinstance(formula, str) or not formula.strip():
        return None
    body = formula.strip()
    if body.startswith('='):
        body = body[1:].strip()
        if not body:
            raise ValueError('column formula cannot be empty')
    return '=' + body


class Col:
    def __init__(self, name, kind=None, *, formula=None, options=None, source=None,
                 total=None, width=None, fmt=None, key=False, tags=None, lo=None, hi=None, prompt=None,
                 hidden=False, wrap_blank=True):
        if not isinstance(name, str) or not name.strip() or any(x in name for x in '[]{}'):
            raise ValueError('column needs a unique nonempty name without []{}')
        kind = normalize_kind(kind, default='text', has_list=(options is not None or source is not None))
        formula = _normalize_col_formula(formula)
        if total is not None:
            total = _TOTAL_ALIASES.get(str(total).strip().lower())
        if width is not None:
            if isinstance(width, bool) or not isinstance(width, (int, float)) or not math.isfinite(width):
                width = None
            else:
                width = max(1, min(255, width))
        wrap_blank = bool(wrap_blank)
        self.name, self.kind, self.formula = name, kind, formula
        self.options, self.source, self.total = options, source, total
        self.width, self.fmt, self.key = width, fmt or format_for(kind, name), key
        self.tags, self.lo, self.hi, self.prompt = tags, lo, hi, prompt
        self.hidden = bool(hidden)
        self.wrap_blank = wrap_blank


def _outside_strings(formula, replace):
    # Skip Excel double-quoted string literals and single-quoted sheet identifiers (followed by '!').
    chunks = re.split(r'''("(?:[^"]|"")*"|(?<!\w)'(?:[^']|'')*'(?=!))''', formula)
    return ''.join(chunk if i % 2 else replace(chunk) for i, chunk in enumerate(chunks))


TEXT_MIN_WIDTH = {'text': 10, 'list': 10, 'status': 10}
# 待填列按「一般能填到多大」取样；公式列和合计行露出的列按「汇总后能到多大」取样。
_SAMPLES = {'money': (999999.99, 9999999.99), 'number': (999999.99, 9999999.99),
            'int': (99999, 999999), 'pct': (1, 1)}


def _sample_width_px(col, total_shown=True):
    if col.kind == 'date':
        value = date(2026, 12, 31)
    elif col.kind == 'time':
        value = time(23, 59)
    elif col.kind in _SAMPLES:
        value = _SAMPLES[col.kind][bool(col.formula or (col.total and total_shown))]
    else:
        return 0
    text = c.numeric_display(value, col.fmt or 'General')
    if text is None:
        return 0
    return c.numeric_width_px(text, 10, indent=0 if _col_align(col) == 'center' else 1)


def _mix_hex(a, b, share):
    a, b = a.lstrip('#'), b.lstrip('#')
    return ''.join('{:02X}'.format(round(int(a[i:i + 2], 16) * (1 - share) + int(b[i:i + 2], 16) * share))
                   for i in (0, 2, 4))


def _col_align(col):
    if col.kind in CENTER_KINDS:
        return 'center'
    if col.kind in NUMERIC_KINDS:
        return 'right'
    return 'left'


def _normalize_back(back):
    return c._normalize_back(back)


def _is_cell_ref(value):
    return isinstance(value, CellRef) or (
        isinstance(value, str) and hasattr(value, 'coordinate') and hasattr(value, 'sheet_name')
    )


def _escape_lookup_expr(expr):
    return (
        f'IF(ISTEXT({expr}),'
        f'SUBSTITUTE(SUBSTITUTE(SUBSTITUTE({expr},"~","~~"),"*","~*"),"?","~?"),'
        f'{expr})'
    )


def _normalize_date_ref(value):
    if _is_cell_ref(value):
        return {'formula': '=' + str(value)}
    return value


class CellRef(str):
    """Absolute formula reference string that also exposes openpyxl-like cell coordinates."""

    def __new__(cls, ref, *, row, column, column_letter, coordinate, sheet_name):
        obj = super().__new__(cls, ref)
        obj.row = row
        obj.column = column
        obj.column_letter = column_letter
        obj.coordinate = coordinate
        obj.sheet_name = sheet_name
        return obj


class RangeRef(str):
    """Absolute column-range formula reference string that also exposes range bounds."""

    def __new__(cls, ref, *, column, column_letter, first_row, last_row, coordinate, sheet_name):
        obj = super().__new__(cls, ref)
        obj.column = column
        obj.column_letter = column_letter
        obj.first_row = first_row
        obj.last_row = last_row
        obj.min_row = first_row
        obj.max_row = last_row
        obj.coordinate = coordinate
        obj.sheet_name = sheet_name
        return obj


def _has_explicit_validation(col):
    return (
        col.options is not None
        or col.source is not None
        or col.kind == 'check'
        or col.lo is not None
        or col.hi is not None
        or (isinstance(col.prompt, str) and bool(col.prompt.strip()))
    )


def _contiguous_col_ranges(letter, rows):
    if not rows:
        return []
    ranges = []
    start = prev = rows[0]
    for r in rows[1:]:
        if r == prev + 1:
            prev = r
        else:
            ranges.append(f'{letter}{start}:{letter}{prev}' if prev > start else f'{letter}{start}')
            start = prev = r
    ranges.append(f'{letter}{start}:{letter}{prev}' if prev > start else f'{letter}{start}')
    return ranges


class Table:
    def __init__(self, book, name, cols, rows, capacity, title, *,
                 subtitle=None, pill=None, pill_tone='accent', freeze_cols=None, back=None, summary=None):
        self.book, self.name, self.cols = book, name, list(cols)
        names = [col.name for col in self.cols]
        if not names or len(set(names)) != len(names):
            raise ValueError('table needs unique columns')
        if all(col.hidden for col in self.cols):
            raise ValueError('table needs at least one visible column')
        if freeze_cols is False:
            freeze_cols = None
        elif freeze_cols is None or freeze_cols is True or not isinstance(freeze_cols, int):
            freeze_cols = 0
        else:
            freeze_cols = max(0, min(len(names) - 1, freeze_cols))
        self.back = _normalize_back(back)
        rows = list(rows or [])
        if capacity is None or isinstance(capacity, bool) or not isinstance(capacity, int):
            capacity = max(1, len(rows))
        elif capacity - len(rows) > MAX_EMPTY_CAPACITY:
            raise ValueError(
                f'capacity={capacity} reserves {capacity - len(rows)} empty rows beyond {len(rows)} data rows '
                f'(max {MAX_EMPTY_CAPACITY}); pass a smaller capacity'
            )
        else:
            capacity = min(1048568, max(1, capacity, len(rows)))
        self.first_col = 2
        self.last_data_col = 1 + len(self.cols)
        self.last_col = 2 + len(self.cols)  # Right page margin column.
        # 合计放在数据末行下方；预留超过 LONG_TABLE_ROWS 行的长表把这一行隐藏，改在页头右侧写 1–2 个关键合计。
        self.head_row = 5
        self.first = self.head_row + 1
        self.last = self.first + capacity - 1
        self.columns = {col.name: get_column_letter(i) for i, col in enumerate(self.cols, self.first_col)}
        self._col_indices = {col.name: i for i, col in enumerate(self.cols, self.first_col)}
        keys = [col for col in self.cols if col.key and not col.formula]
        self.key = keys[0] if keys else next((col for col in self.cols if col.formula is None), None)
        self.total_row = self.last + 1 if any(col.total for col in self.cols) else None
        self.total_hidden = self.total_row is not None and capacity > LONG_TABLE_ROWS
        self.end = self.total_row or self.last   # 表格最后一行（含合计行）
        value_totals = [col.name for col in self.cols if col.total and col.total != 'count']
        count_totals = [col.name for col in self.cols if col.total == 'count' and col is not self.key]
        all_totals = [col.name for col in self.cols if col.total]
        if summary is None:
            summary = (value_totals or count_totals)[:2]
        else:
            summary = [summary] if isinstance(summary, str) else list(summary)
            summary = [name for name in summary if name in all_totals][:2]
        self.summary = summary if self.total_hidden else []
        ws = book.wb.create_sheet(name)
        self.ws = ws
        try:
            self.name = ws.title
            ws._excel_component_theme = book.theme
            ws._excel_body_columns = f'A:{get_column_letter(self.last_col)}'
            records = self._build_records(rows, capacity, names)
            self._render(records, title or name, subtitle, pill, pill_tone, freeze_cols)
        except Exception:
            if ws in book.wb.worksheets:
                book.wb.remove(ws)
            raise

    def _build_records(self, rows, capacity, names):
        inputs = [col for col in self.cols if col.formula is None]
        records = []
        for index in range(capacity):
            value = rows[index] if index < len(rows) else {}
            if not isinstance(value, dict):
                seq = list(value)
                if len(seq) == len(self.cols) and len(self.cols) != len(inputs):
                    value = {col.name: seq[i] for i, col in enumerate(self.cols) if col.formula is None}
                elif len(seq) <= len(inputs):
                    padded = seq + [None] * (len(inputs) - len(seq))
                    value = dict(zip((col.name for col in inputs), padded))
                else:
                    raise ValueError(
                        f'row {index} has {len(seq)} values; expected at most {len(inputs)} input values '
                        f'or {len(self.cols)} total columns'
                    )
            if set(value) - set(names):
                raise ValueError('row contains an unknown field')
            records.append(self._build_record(index, value))
        return records

    def _build_record(self, index, value):
        record = []
        for col in self.cols:
            if col.formula:
                formula = self.expand(col.formula, self.first + index)
                if self.key and col.wrap_blank:
                    formula = '=IF({0}{1}="","",{2})'.format(
                        self.columns[self.key.name], self.first + index, formula[1:])
                record.append({'formula': formula})
                continue
            raw = value.get(col.name)
            if isinstance(raw, dict) and 'formula' in raw:
                formula = raw['formula']
                if not isinstance(formula, str) or not formula.startswith('=') or len(formula.strip()) <= 1:
                    raise ValueError('formula must be a nonempty string starting with =')
                entry = {'formula': formula}
                if 'display_value' in raw:
                    entry['display_value'] = raw['display_value']
                record.append(entry)
            elif isinstance(raw, str) and raw.startswith('=') and len(raw.strip()) > 1:
                record.append({'formula': raw})
            else:
                c._check_finite_number(raw)
                record.append(coerce(raw, col.kind))
        return record

    def _render(self, records, title, subtitle, pill, pill_tone, freeze_cols):
        ws = self.ws
        colors = c.load_theme(self.book.theme)
        surface_hex = colors['paper'].lstrip('#')
        canvas_hex = surface_hex   # 表页不铺画布色，白底上表格靠表头色块和细线成形
        tint_hex = colors['tint'].lstrip('#')
        # 表头用主色浅底；数据格一律白底，空着就是待填，不另外铺色。合计行用中性浅灰。
        input_hex = surface_hex
        calc_hex = surface_hex
        total_hex = colors.get('surface-sunken', colors['stripe']).lstrip('#')
        title_hex = c.title_ink(colors).lstrip('#')
        head_hex = c.head_ink(colors).lstrip('#')
        ink_hex = colors['ink'].lstrip('#')
        muted_hex = colors['muted'].lstrip('#')
        strong_line = Side(style='thin', color=colors['line'].lstrip('#'))
        row_line = Side(style='thin', color=colors['table_line'].lstrip('#'))

        canvas_fill = PatternFill('solid', fgColor=canvas_hex)
        surface_fill = PatternFill('solid', fgColor=surface_hex)
        input_fill = PatternFill('solid', fgColor=input_hex)
        calc_fill = PatternFill('solid', fgColor=calc_hex)
        tint_fill = PatternFill('solid', fgColor=tint_hex)
        total_fill = PatternFill('solid', fgColor=total_hex)

        # Configure margins and content-driven column widths.
        ws.sheet_view.showGridLines = False
        ws.column_dimensions['A'].width = MARGIN_COL_WIDTH
        ws.column_dimensions[get_column_letter(self.last_col)].width = MARGIN_COL_WIDTH
        fields = [{'name': col.name, 'number_format': col.fmt} for col in self.cols]
        field_pixels = c._field_widths(fields, records)
        col_pixels = {}
        for col, pixels in zip(self.cols, field_pixels):
            letter = self.columns[col.name]
            width = max(1, math.ceil((pixels - 5) / 7 * 100) / 100)
            while width <= 255 and c._column_width_pixels(width) < pixels:
                width += .1
            # 保底宽度 = 按本列格式写出一个样例值，用同一个测宽函数量出来；换格式、换字号不用再调数字。
            minimum = col.width if col.width is not None else TEXT_MIN_WIDTH.get(col.kind, 0)
            sample_px = _sample_width_px(col, total_shown=not self.total_hidden)
            if sample_px:
                minimum = max(minimum, (sample_px - 5) / 7)
            if col.tags:
                minimum = max(minimum, (max(c.numeric_width_px(str(label), 10) for label in col.tags) - 5) / 7)
            width = min(255, max(width, minimum))
            ws.column_dimensions[letter].width = width
            if col.hidden:
                ws.column_dimensions[letter].hidden = True
            col_pixels[col.name] = 0 if col.hidden else c._column_width_pixels(width)

        col_start, col_end = self.first_col, self.last_data_col
        vis_cols = [(i, col) for i, col in enumerate(self.cols, self.first_col) if not col.hidden]
        first_vis = vis_cols[0][0]
        ws._excel_table_content_cols = (first_vis, vis_cols[-1][0])
        right_w = max(1, min(3, len(vis_cols) // 3))
        right_start = vis_cols[-right_w][0] if len(vis_cols) >= 2 else first_vis
        has_right_row2 = len(vis_cols) >= 2 and (self.back is not None or pill is not None)
        title_end = (right_start - 1) if has_right_row2 else col_end
        both_right = len(vis_cols) >= 2 and pill is not None and self.back is not None
        if len(vis_cols) >= 2:
            self._back_anchor = (3 if both_right else 2, right_start, col_end)
        else:
            self._back_anchor = (3, first_vis, col_end)

        # Page header embedded directly on canvas.
        if title_end > first_vis:
            ws.merge_cells(start_row=2, start_column=first_vis, end_row=2, end_column=title_end)
        tcell = ws.cell(2, first_vis, title)
        tcell.font = Font(name='微软雅黑', size=18, bold=True, color=title_hex)
        tcell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=False)
        for col_i in range(first_vis, title_end + 1):
            ws.cell(2, col_i).fill = canvas_fill

        if pill is not None and len(vis_cols) >= 2:
            fg, bg = tone_colors(colors, pill_tone)
            p_start = right_start
            if col_end > p_start:
                ws.merge_cells(start_row=2, start_column=p_start, end_row=2, end_column=col_end)
            pcell = ws.cell(2, p_start, pill)
            pcell.font = Font(name='微软雅黑', size=9, bold=True, color=fg.lstrip('#'))
            pcell.alignment = Alignment(horizontal='center', vertical='center')
            pfill = PatternFill('solid', fgColor=bg.lstrip('#'))
            thick = Side(style='thick', color=canvas_hex)
            pborder = Border(top=thick, bottom=thick)
            for col_i in range(p_start, col_end + 1):
                cell = ws.cell(2, col_i)
                cell.fill = pfill
                cell.border = pborder

        single_col_back = len(vis_cols) == 1 and self.back is not None
        # 长表合计摘要：页头第 3 行右侧，从右往左占够宽度，至少给副标题留一列。
        row3_end = (right_start - 1) if both_right else col_end
        summary_start = None
        summary_formula = self._summary_formula()
        if summary_formula and not single_col_back:
            need = self._summary_width_px()
            slots = [i for i, _ in vis_cols if i <= row3_end]
            if len(slots) >= 2:
                width_px = 0
                for col_i in reversed(slots[1:]):
                    summary_start = col_i
                    width_px += col_pixels[self.cols[col_i - col_start].name]
                    if width_px >= need:
                        break
            elif slots and not subtitle:
                summary_start = slots[0]
            if summary_start is not None:
                if row3_end > summary_start:
                    ws.merge_cells(start_row=3, start_column=summary_start, end_row=3, end_column=row3_end)
                mcell = ws.cell(3, summary_start, summary_formula)
                mcell.font = Font(name='微软雅黑', size=10, bold=True, color=head_hex)
                mcell.alignment = Alignment(horizontal='right', vertical='center')
        if subtitle and not single_col_back:
            sub_end = (summary_start - 1) if summary_start is not None else row3_end
            if sub_end > first_vis:
                ws.merge_cells(start_row=3, start_column=first_vis, end_row=3, end_column=sub_end)
            if sub_end >= first_vis:
                scell = ws.cell(3, first_vis, subtitle)
                scell.font = Font(name='微软雅黑', size=9, color=muted_hex)
                scell.alignment = Alignment(horizontal='left', vertical='center')
        if self.total_hidden and summary_start is None:
            # 极窄表第 3 行没有空间放摘要时，退回在表底展示合计行，避免合计信息丢失。
            self.total_hidden = False
            self.summary = []

        # Row heights for top section.
        ws.row_dimensions[1].height = TOP_MARGIN_PT
        ws.row_dimensions[2].height = TITLE_ROW_PT
        ws.row_dimensions[3].height = SUB_ROW_PT
        ws.row_dimensions[4].height = GAP_ROW_PT

        # Grid border sides: horizontal lines stay primary; faint verticals and an outer frame separate columns.
        faint = Side(style='thin', color=_mix_hex(colors['table_line'], surface_hex, .5))
        shown_end = self.last if self.total_hidden else self.end
        first_v, last_v = vis_cols[0][0], vis_cols[-1][0]
        vis_set = {i for i, _ in vis_cols}

        def _lr(col_i):
            if col_i not in vis_set:
                return None, None
            return (strong_line if col_i == first_v else faint,
                    strong_line if col_i == last_v else faint)

        # Total row below the last record (SUBTOTAL follows AutoFilter); long tables hide it behind the header summary.
        if self.total_row is not None:
            self._render_total_row(col_start, col_end, vis_cols, total_fill, head_hex, strong_line, _lr)

        # Lightweight header row.
        hr = self.head_row
        header_height = HEADER_MIN_PT
        hidden_header_border = Border(bottom=strong_line)
        header_font = Font(name='微软雅黑', size=9, bold=True, color=head_hex)
        for col_i, col in enumerate(self.cols, col_start):
            align = _col_align(col)
            hcell = ws.cell(hr, col_i, col.name)
            hcell.font = header_font
            hcell.fill = tint_fill
            hcell.alignment = Alignment(horizontal=align, vertical='center', wrap_text=True,
                                        indent=1 if align != 'center' else 0)
            if col_i in vis_set:
                left, right = _lr(col_i)
                hcell.border = Border(left=left, right=right, top=strong_line, bottom=strong_line)
            else:
                hcell.border = hidden_header_border
            if col_pixels[col.name] > 0:
                header_height = max(header_height, c._height(col.name, col_pixels[col.name], 9, HEADER_MIN_PT,
                                                             indent=1 if align != 'center' else 0))
        ws.row_dimensions[hr].height = min(409, math.ceil(header_height / 3) * 3)

        # Data rows (horizontal lines primary + faint verticals & outer frame cached per column).
        is_financial = self.book.theme == 'financial'
        cross_hex = colors.get('cross_sheet_font', colors['ink']).lstrip('#')
        ext_hex = colors.get('external_link_font', colors['ink']).lstrip('#')
        input_font_hex = colors['input'].lstrip('#') if is_financial else ink_hex
        row_border = Border(bottom=row_line)
        data_fonts = {
            ink_hex: Font(name='微软雅黑', size=10, color=ink_hex),
            muted_hex: Font(name='微软雅黑', size=10, color=muted_hex),
            input_font_hex: Font(name='微软雅黑', size=10, color=input_font_hex),
            cross_hex: Font(name='微软雅黑', size=10, color=cross_hex),
            ext_hex: Font(name='微软雅黑', size=10, color=ext_hex),
        }
        col_meta = []
        for col_i, col in enumerate(self.cols, col_start):
            align = _col_align(col)
            indent = 1 if align != 'center' else 0
            alignment = Alignment(horizontal=align, vertical='center',
                                  wrap_text=col.kind not in NUMERIC_KINDS and col.kind not in CENTER_KINDS,
                                  indent=indent)
            default_fg = (muted_hex if (col.kind == 'note' and not is_financial) else input_font_hex) if col.formula is None else ink_hex
            fill = input_fill if col.formula is None else calc_fill
            if col_i in vis_set:
                left, right = _lr(col_i)
                border_mid = Border(left=left, right=right, bottom=row_line)
                border_end = Border(left=left, right=right, bottom=strong_line)
            else:
                border_mid = row_border
                border_end = row_border
            col_meta.append((col_i, col, fill, default_fg, alignment, indent, col_pixels[col.name],
                             border_mid, border_end))
        style_cache = {}
        for offset, values in enumerate(records):
            r = self.first + offset
            is_bottom = (r == shown_end)
            row_height = DATA_MIN_PT
            for (col_i, col, fill, default_fg, alignment, indent, px,
                 border_mid, border_end), raw_val in zip(col_meta, values):
                is_formula = isinstance(raw_val, dict)
                val = raw_val['formula'] if is_formula else raw_val
                if not is_formula:
                    c._check_finite_number(val)
                cell = ws.cell(r, col_i, val)
                if is_formula and is_financial:
                    if isinstance(val, str) and '!' in val:
                        fg = c._formula_font_color(ws, val, colors).lstrip('#')
                    else:
                        fg = ink_hex
                else:
                    fg = default_fg
                cache_key = (col_i, fg, is_bottom)
                cached = style_cache.get(cache_key)
                if cached is not None:
                    cell._style = copy(cached)
                else:
                    cell.fill = fill
                    cell.font = data_fonts.get(fg) or Font(name='微软雅黑', size=10, color=fg)
                    cell.alignment = alignment
                    cell.border = border_end if is_bottom else border_mid
                    if col.fmt:
                        cell.number_format = col.fmt
                    style_cache[cache_key] = copy(cell._style)
                if isinstance(val, str) and not is_formula and px > 0:
                    row_height = max(row_height, c._height(val, px, 10, DATA_MIN_PT, indent=indent))
            ws.row_dimensions[r].height = min(409, row_height if row_height == DATA_MIN_PT else math.ceil(row_height / 3) * 3)

        ws.row_dimensions[self.end + 1].height = BOTTOM_MARGIN_PT

        # Validation & status tags: only attach DataValidation when a column declares an explicit constraint/dropdown/checkbox/prompt, and never wrap formula rows.
        for col_idx, col in enumerate(self.cols):
            if col.formula is None and _has_explicit_validation(col):
                non_formula_rows = [
                    self.first + offset
                    for offset, rec in enumerate(records)
                    if not isinstance(rec[col_idx], dict)
                ]
                has_row_formula = len(non_formula_rows) < len(records)
                has_non_empty_non_formula = any(
                    records[offset][col_idx] is not None and not isinstance(records[offset][col_idx], dict)
                    for offset in range(len(records))
                )
                if non_formula_rows and not (has_row_formula and not has_non_empty_non_formula):
                    segments = _contiguous_col_ranges(self.columns[col.name], non_formula_rows)
                    anchor_row = non_formula_rows[0]
                    validate_input(ws, ' '.join(segments), col.kind, col.name,
                                   options=col.options, source=col.source,
                                   lo=self._expand_bound(col.lo, anchor_row),
                                   hi=self._expand_bound(col.hi, anchor_row),
                                   prompt=col.prompt)
            if col.tags:
                self.tags(col.name, col.tags)

        # Freeze panes, AutoFilter, and print setup.
        if freeze_cols is not None:
            ws.freeze_panes = f'{get_column_letter(self.first_col + freeze_cols)}{self.first}' if freeze_cols else f'A{self.first}'
        ws.auto_filter.ref = f'{get_column_letter(col_start)}{hr}:{get_column_letter(col_end)}{self.last}'
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.print_title_rows = f'{hr}:{hr}'
        ws.print_area = f'A1:{get_column_letter(self.last_col)}{self.end + 1}'

        # Paint surrounding canvas margins (top/bottom rows + left/right margin columns only).
        for r in (1, 2, 3, 4, self.end + 1):
            for col_i in range(1, self.last_col + 1):
                cell = ws.cell(r, col_i)
                if cell.fill is None or cell.fill.fill_type is None:
                    cell.fill = canvas_fill
        margin_style = copy(ws.cell(1, 1)._style)
        for r in range(5, self.end + 1):
            ws.cell(r, 1)._style = copy(margin_style)
            ws.cell(r, self.last_col)._style = copy(margin_style)
        for col_i in range(1, self.last_col + 1):
            ws.column_dimensions[get_column_letter(col_i)].fill = canvas_fill

    def _render_total_row(self, col_start, col_end, vis_cols, total_fill, head_hex, strong_line, lr_fn):
        ws = self.ws
        tr = self.total_row
        ws.row_dimensions[tr].height = TOTAL_ROW_PT
        if self.total_hidden:
            ws.row_dimensions[tr].hidden = True
        for col_i in range(col_start, col_end + 1):
            ws.cell(tr, col_i).fill = total_fill
        label_start = vis_cols[0][0]
        merged_label = None
        if not vis_cols[0][1].total:
            label_end = label_start
            for col_i, col in enumerate(self.cols, col_start):
                if col_i <= label_start:
                    continue
                if col.total:
                    break
                if not col.hidden:
                    label_end = col_i
            if label_end > label_start:
                ws.merge_cells(start_row=tr, start_column=label_start, end_row=tr, end_column=label_end)
                merged_label = (label_start, label_end)
            label_val = (
                f'="合计 · "&SUBTOTAL(103,{self._local_range(self.key.name)})&" 条"'
                if self.key is not None else '合计'
            )
            lcell = ws.cell(tr, label_start, label_val)
            lcell.font = Font(name='微软雅黑', size=10, bold=True, color=head_hex)
            lcell.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        total_font = Font(name='微软雅黑', size=10, bold=True, color=head_hex)
        total_align = Alignment(horizontal='right', vertical='center', indent=1)
        for col_i, col in enumerate(self.cols, col_start):
            if not col.total:
                continue
            expr = self._total_formula_expr(col)
            tcell = ws.cell(tr, col_i, expr)
            tcell.font = total_font
            tcell.alignment = total_align
            tcell.number_format = '#,##0' if col.total == 'count' else col.fmt
        if not self.total_hidden:
            for col_i, _ in vis_cols:
                left, right = lr_fn(col_i)
                if merged_label and merged_label[0] <= col_i <= merged_label[1]:
                    left = None if col_i > merged_label[0] else left
                    right = None if col_i < merged_label[1] else right
                ws.cell(tr, col_i).border = Border(
                    left=left, right=right, top=strong_line, bottom=strong_line,
                )

    def _total_formula_expr(self, col):
        col_rng = self.col(col.name)
        if col.total == 'avg':
            return f'=IFERROR(SUBTOTAL(101,{col_rng}),"")'
        if col.total == 'count' and col.formula is not None:
            if col.kind in NUMERIC_KINDS or col.kind in ('date', 'time'):
                return f'=SUBTOTAL(102,{col_rng})'
            first_cell = self.cell(0, col.name)
            return f'=SUMPRODUCT(SUBTOTAL(103,OFFSET({first_cell},ROW({col_rng})-ROW({first_cell}),0))*({col_rng}<>""))'
        code = {'sum': 109, 'count': 103}[col.total]
        return f'=SUBTOTAL({code},{col_rng})'

    def _summary_parts(self):
        parts = []
        if self.key is not None:
            parts.append(('', f'SUBTOTAL(103,{self._local_range(self.key.name)})', '0', ' 条'))
        for name in self.summary:
            col = next(col for col in self.cols if col.name == name)
            ref = f'{self.columns[name]}{self.total_row}'
            fmt = '#,##0' if col.total == 'count' else (col.fmt or 'General')
            parts.append((name + ' ', ref, fmt, ''))
        return parts

    def _summary_formula(self):
        parts = self._summary_parts() if self.total_hidden else []
        if not parts:
            return None
        pieces = []
        for label, ref, fmt, unit in parts:
            esc_label = label.replace('"', '""')
            esc_fmt = fmt.replace('"', '""')
            esc_unit = unit.replace('"', '""')
            text = f'TEXT({ref},"{esc_fmt}")'
            pieces.append((f'"{esc_label}"&' if esc_label else '') + text + (f'&"{esc_unit}"' if esc_unit else ''))
        return '="合计  "&' + '&"   ·   "&'.join(pieces)

    def _summary_width_px(self):
        sample = '合计  ' + '   ·   '.join(
            label + ('9,999 条' if unit else (c.numeric_display(9999999.99, fmt) or '9,999,999.99'))
            for label, _, fmt, unit in self._summary_parts())
        return c.numeric_width_px(sample, 10)

    def _expand_bound(self, bound, row):
        if isinstance(bound, str) and not _is_cell_ref(bound) and bound.strip().startswith('='):
            return self.expand(bound.strip(), row)
        return bound

    def expand(self, formula, row, *, lock_columns=False):
        def replace(chunk):
            def field(match):
                value = match.group(1)
                cumulative = value.endswith(':到本行')
                name = value[:-4] if cumulative else value
                if name not in self.columns:
                    raise ValueError('unknown field: ' + name)
                col = self.columns[name]
                relative = ('$' if lock_columns else '') + col + str(row)
                return f'${col}${self.first}:{relative}' if cumulative else relative
            return re.sub(r'\[([^\[\]]+)\]', field, chunk).replace('{r}', str(row))
        return _outside_strings(formula, replace)

    def col(self, name):
        col = self.columns[name]
        ref = '{}!${}${}:${}${}'.format(quote_sheetname(self.name), col, self.first, col, self.last)
        return RangeRef(
            ref,
            column=self._col_indices[name],
            column_letter=col,
            first_row=self.first,
            last_row=self.last,
            coordinate=f'{col}{self.first}:{col}{self.last}',
            sheet_name=self.name,
        )

    def cell(self, index, name):
        if type(index) is not int or not 0 <= index <= self.last - self.first:
            raise ValueError('record index out of range')
        col = self.columns[name]
        row = self.first + index
        ref = '{}!${}${}'.format(quote_sheetname(self.name), col, row)
        return CellRef(
            ref,
            row=row,
            column=self._col_indices[name],
            column_letter=col,
            coordinate=f'{col}{row}',
            sheet_name=self.name,
        )

    def total(self, name):
        col = next((col for col in self.cols if col.name == name), None)
        if col is None:
            raise ValueError('unknown field: ' + str(name))
        if not col.total:
            raise ValueError('column has no total')
        col_letter = self.columns[name]
        ref = '{}!${}${}'.format(quote_sheetname(self.name), col_letter, self.total_row)
        return CellRef(
            ref,
            row=self.total_row,
            column=self._col_indices[name],
            column_letter=col_letter,
            coordinate=f'{col_letter}{self.total_row}',
            sheet_name=self.name,
        )

    def lookup(self, name, by, value):
        """Return an Excel expression for the first exact match."""
        if _is_cell_ref(value):
            value = _escape_lookup_expr(str(value))
        elif isinstance(value, str):
            if value.startswith('='):
                expr = value[1:].strip()
                if not expr:
                    raise ValueError('lookup formula cannot be empty')
                value = _escape_lookup_expr(expr)
            else:
                escaped = value.replace('~', '~~').replace('*', '~*').replace('?', '~?').replace('"', '""')
                value = f'"{escaped}"'
        elif isinstance(value, bool):
            value = 'TRUE' if value else 'FALSE'
        elif not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError('lookup value must be text, a number, a boolean, or an Excel formula')
        return f'IFERROR(INDEX({self.col(name)},MATCH({value},{self.col(by)},0)),"")'

    def _local_range(self, name):
        col = self.columns[name]
        return f'{col}{self.first}:{col}{self.last}'

    def _condition_ranges(self, cols):
        if cols is None:
            return [f'{get_column_letter(self.first_col)}{self.first}:{get_column_letter(self.last_data_col)}{self.last}']
        if isinstance(cols, str):
            cols = [cols]
        return [self._local_range(name) for name in cols]

    def tags(self, name, mapping):
        colors = c.load_theme(self.book.theme)
        for label, tone in mapping.items():
            escaped = str(label).replace('"', '""')
            rule = f'{self.columns[name]}{self.first}="{escaped}"'
            add_status(self.ws, self._local_range(name), rule, tone, colors)

    def highlight(self, when, tone='danger', *, cols=None, bold=False):
        colors = c.load_theme(self.book.theme)
        rule = self.expand(when, self.first, lock_columns=True)
        for address in self._condition_ranges(cols):
            add_highlight(self.ws, address, rule, tone, colors, bold=bold)

    def fade(self, when, *, cols=None):
        colors = c.load_theme(self.book.theme)
        rule = self.expand(when, self.first, lock_columns=True)
        for address in self._condition_ranges(cols):
            add_fade(self.ws, address, rule, colors)

    def posneg(self, name):
        add_posneg(self.ws, self._local_range(name), c.load_theme(self.book.theme))

    def databar(self, name, minimum=0, maximum=None, *, show_value=True):
        add_bar(self.ws, self._local_range(name), c.load_theme(self.book.theme),
                maximum, minimum=minimum, show_value=show_value)

    def heat(self, name, bounds):
        add_levels(self.ws, self._local_range(name), bounds, c.load_theme(self.book.theme))

    def diverge(self, name, bounds):
        add_levels(self.ws, self._local_range(name), bounds, c.load_theme(self.book.theme),
                   diverging=True)

    def chart(self, chart_or_kind, title=None, *, cats=None, series=None, number_format=None,
              labels=None, line=None, legend=None, colors=None, merge=None, palette='auto',
              height_px=260, anchor=None, slice_labels=None):
        """Place a themed, explicitly-styled chart below this table (or at anchor)."""
        return c.add_chart(
            self.ws, chart_or_kind, anchor=anchor, theme=self.book.theme, title=title,
            cats=cats, series=series, number_format=number_format, labels=labels,
            line=line, legend=legend, colors=colors, merge=merge, palette=palette,
            height_px=height_px, slice_labels=slice_labels,
        )


def _paint_canvas_header(ws, colors, first_col, last_data_col, title, subtitle='',
                         pill=None, pill_tone='accent', back=None):
    """Paint unified web-canvas header on rows 1-4 matching Table._render()."""
    last_col = last_data_col + 1
    canvas_hex = colors['stripe'].lstrip('#')
    muted_hex = colors['muted'].lstrip('#')
    canvas_fill = PatternFill('solid', fgColor=canvas_hex)

    span = last_data_col - first_col + 1
    right_w = max(1, min(4, span // 4)) if span >= 2 else 1
    right_start = last_data_col - right_w + 1 if span >= 2 else first_col
    has_right = span >= 2 and (back is not None or pill is not None)
    both_right = span >= 2 and pill is not None and back is not None
    title_end = (right_start - 1) if has_right else last_data_col
    if span >= 2:
        back_anchor = (3 if both_right else 2, right_start, last_data_col)
    else:
        back_anchor = (3, first_col, last_data_col)

    ws.row_dimensions[1].height = TOP_MARGIN_PT
    ws.row_dimensions[2].height = TITLE_ROW_PT
    ws.row_dimensions[3].height = SUB_ROW_PT if (subtitle or both_right or (span == 1 and back is not None)) else 6
    ws.row_dimensions[4].height = GAP_ROW_PT

    for r in (1, 2, 3, 4):
        for col_i in range(1, last_col + 1):
            ws.cell(r, col_i).fill = canvas_fill

    if title_end > first_col:
        ws.merge_cells(start_row=2, start_column=first_col, end_row=2, end_column=title_end)
    tcell = ws.cell(2, first_col, title)
    tcell.font = Font(name='微软雅黑', size=18, bold=True, color=c.title_ink(colors).lstrip('#'))
    tcell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=False)

    if pill is not None and span >= 2:
        fg, bg = tone_colors(colors, pill_tone)
        if pill_tone == 'accent':
            bg = colors['paper']
        p_start = right_start
        if last_data_col > p_start:
            ws.merge_cells(start_row=2, start_column=p_start, end_row=2, end_column=last_data_col)
        pcell = ws.cell(2, p_start, pill)
        pcell.font = Font(name='微软雅黑', size=9, bold=True, color=fg.lstrip('#'))
        pcell.alignment = Alignment(horizontal='center', vertical='center')
        pfill = PatternFill('solid', fgColor=bg.lstrip('#'))
        thick = Side(style='thick', color=canvas_hex)
        pborder = Border(top=thick, bottom=thick)
        for col_i in range(p_start, last_data_col + 1):
            cell = ws.cell(2, col_i)
            cell.fill = pfill
            cell.border = pborder

    if subtitle and not (span == 1 and back is not None):
        sub_end = (right_start - 1) if both_right else last_data_col
        if sub_end > first_col:
            ws.merge_cells(start_row=3, start_column=first_col, end_row=3, end_column=sub_end)
        scell = ws.cell(3, first_col, subtitle)
        scell.font = Font(name='微软雅黑', size=9, color=muted_hex)
        scell.alignment = Alignment(horizontal='left', vertical='center')

    return back_anchor


class BookView(dict):
    """Unified web-canvas wrapper for specialized Book views (calendar, gantt).

    Subclasses dict for full compatibility with add_calendar_grid / add_gantt_grid
    return keys while exposing .ws, .note() and .navigation() with automatic
    canvas framing and print_area maintenance.
    """

    def __init__(self, book, ws, result, *, first_col, last_data_col, back=None, back_anchor=None):
        super().__init__(result)
        self.book = book
        self.ws = ws
        self.name = ws.title
        self.first_col = first_col
        self.last_data_col = last_data_col
        self.last_col = last_data_col + 1
        self.body_columns = f'{get_column_letter(first_col)}:{get_column_letter(last_data_col)}'
        self.back = _normalize_back(back)
        self._back_anchor = back_anchor
        self._content_end = self._occupied_end_row(result['occupied_range'])
        self._framed_end = 4
        self._bottom_margin_row = None
        ws._excel_table_content_cols = (first_col, last_data_col)
        self._paint_frame(self._content_end)

    @staticmethod
    def _occupied_end_row(rng):
        return int(re.search(r'(\d+)$', rng).group(1))

    def _clear_bottom_margin(self):
        if self._bottom_margin_row is None:
            return
        colors = c.load_theme(self.book.theme)
        surface_fill = PatternFill('solid', fgColor=colors['paper'].lstrip('#'))
        r = self._bottom_margin_row
        for col_i in range(self.first_col, self.last_data_col + 1):
            self.ws.cell(r, col_i).fill = surface_fill
        self.ws.row_dimensions[r].height = 10
        self._bottom_margin_row = None

    def _paint_frame(self, content_end):
        colors = c.load_theme(self.book.theme)
        canvas_fill = PatternFill('solid', fgColor=colors['stripe'].lstrip('#'))
        surface_fill = PatternFill('solid', fgColor=colors['paper'].lstrip('#'))
        bottom_row = content_end + 1
        # Fill interior unstyled cells with white paper so the block reads as a crisp card on gray canvas.
        start_r = max(5, self._framed_end + 1)
        for r in range(start_r, content_end + 1):
            self.ws.cell(r, 1).fill = canvas_fill
            self.ws.cell(r, self.last_col).fill = canvas_fill
            for col_i in range(self.first_col, self.last_data_col + 1):
                cell = self.ws.cell(r, col_i)
                if cell.fill is None or cell.fill.fill_type is None:
                    cell.fill = surface_fill
        self.ws.row_dimensions[bottom_row].height = BOTTOM_MARGIN_PT
        for col_i in range(1, self.last_col + 1):
            self.ws.cell(bottom_row, col_i).fill = canvas_fill
        self._content_end = content_end
        self._framed_end = content_end
        self._bottom_margin_row = bottom_row
        self.ws.print_area = f'A1:{get_column_letter(self.last_col)}{bottom_row}'
        self.ws.page_setup.orientation = 'landscape'
        self.ws.page_setup.fitToWidth = 1
        self.ws.page_setup.fitToHeight = 1
        self.ws.sheet_properties.pageSetUpPr.fitToPage = True

    def _append_row(self):
        self._clear_bottom_margin()
        return self._content_end + 2

    def note(self, text):
        """Append one or more note/legend lines inside the view's white canvas frame."""
        start_row = self._append_row()
        if isinstance(text, (list, tuple)):
            res = c.add_insights(self.ws, start_row, list(text), body_columns=self.body_columns, theme=self.book.theme)
        else:
            res = c.add_source_note(self.ws, start_row, str(text), body_columns=self.body_columns, theme=self.book.theme)
        end_row = self._occupied_end_row(res['occupied_range'])
        self._paint_frame(end_row)
        self['next_row'] = end_row + 2
        self['occupied_range'] = f'{get_column_letter(self.first_col)}5:{get_column_letter(self.last_data_col)}{end_row}'
        return res

    def navigation(self, entries, layout='auto'):
        """Append a navigation block inside the view's white canvas frame (deferred if targets not yet created)."""
        items = list(entries)
        missing = [e.get('sheet') for e in items if isinstance(e, dict) and e.get('sheet') not in self.book.wb.sheetnames]
        if missing and not self.book._built:
            pending = getattr(self, '_pending_navigations', None)
            if pending is None:
                pending = []
                self._pending_navigations = pending
            pending.append((items, layout))
            return None
        valid = [e for e in items if not isinstance(e, dict) or e.get('sheet') in self.book.wb.sheetnames]
        if not valid:
            return None
        start_row = self._append_row()
        res = c.add_navigation(self.ws, start_row, valid, body_columns=self.body_columns,
                               theme=self.book.theme, layout=layout)
        end_row = self._occupied_end_row(res['occupied_range'])
        self._paint_frame(end_row)
        self['next_row'] = end_row + 2
        self['occupied_range'] = f'{get_column_letter(self.first_col)}5:{get_column_letter(self.last_data_col)}{end_row}'
        return res


class Book:
    def __init__(self, theme=c.DEFAULT_REPORT_THEME, *, primary=None, secondary=None, tertiary=None,
                 mode=None, style=None, series=None):
        theme = c.workbook_theme(theme, primary=primary, secondary=secondary, tertiary=tertiary,
                                 mode=mode, style=style, series=series)
        c.load_theme(theme)
        self.theme = theme
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.wb._excel_component_theme = theme
        self.wb._excel_book = self
        c.record_theme(self.wb, theme)
        self.tables = {}
        self.pages = []
        self.views = []
        self._page_inputs = {}
        self._built = False
        self._sheet_order = None
        self._opened = False
        self._opened_sheets = set()
        self._explicit_theme = True

    @classmethod
    def open(cls, path, theme=None, *, primary=None, secondary=None, tertiary=None,
             mode=None, style=None, series=None):
        """Attach Book to an existing .xlsx workbook without altering existing sheets."""
        wb = _load_existing_workbook(path)
        explicit = any(v is not None for v in (theme, primary, secondary, tertiary, mode, style, series))
        if explicit:
            resolved = c.workbook_theme(theme or c.DEFAULT_REPORT_THEME, primary=primary,
                                        secondary=secondary, tertiary=tertiary,
                                        mode=mode, style=style, series=series)
        else:
            stored = c.stored_theme(wb)
            resolved = stored if stored is not None else c.DEFAULT_REPORT_THEME
        c.load_theme(resolved)
        book = cls.__new__(cls)
        book.theme = resolved
        book.wb = wb
        book.wb._excel_component_theme = resolved
        book.wb._excel_book = book
        book.tables = {}
        book.pages = []
        book.views = []
        book._page_inputs = {}
        book._built = False
        book._sheet_order = None
        book._opened = True
        book._opened_sheets = set(wb.sheetnames)
        for ws in wb.worksheets:
            ws._excel_preserved_sheet = True
        book._explicit_theme = explicit
        return book

    def _has_sheet(self, name):
        target = str(name).casefold()
        return any(existing.casefold() == target for existing in self.wb.sheetnames)

    def table(self, name, cols, rows=None, capacity=None, title=None, *,
              subtitle=None, pill=None, pill_tone='accent', freeze_cols=None, back=None, summary=None):
        if self._built or self._has_sheet(name):
            raise ValueError('use a new sheet name before save')
        table = Table(self, name, cols, rows, capacity, title,
                      subtitle=subtitle, pill=pill, pill_tone=pill_tone, freeze_cols=freeze_cols, back=back,
                      summary=summary)
        self.tables[table.name] = table
        return table

    def page(self, name, title=None, subtitle='', **kwargs):
        if self._built or self._has_sheet(name):
            raise ValueError('use a new sheet name before save')
        ws = self.wb.create_sheet(name)
        try:
            page = c.Dashboard(ws, title or name, subtitle, theme=self.theme, **kwargs)
        except Exception:
            if ws in self.wb.worksheets:
                self.wb.remove(ws)
            raise
        self.pages.append(page)
        return page

    def calendar(self, name, start_month, months=12, months_per_row=3, *, title=None, subtitle='',
                 target_date=None, week_start=1, day_rules=(), date_links=None,
                 column_width=7, pill=None, pill_tone='accent', back=None, legend=None):
        """Create a unified web-canvas calendar worksheet inside this Book."""
        if self._built or self._has_sheet(name):
            raise ValueError('use a new sheet name before save')
        if type(months) is not int or months < 1 or type(months_per_row) is not int or months_per_row < 1:
            raise ValueError('calendar month counts must be positive integers')
        per_row = min(months, months_per_row)
        col_count = per_row * 7 + per_row - 1
        first_col = 2
        last_data_col = first_col + col_count - 1
        last_col = last_data_col + 1
        ws = self.wb.create_sheet(name)
        try:
            ws._excel_component_theme = self.theme
            ws.sheet_view.showGridLines = False
            ws.column_dimensions['A'].width = MARGIN_COL_WIDTH
            ws.column_dimensions[get_column_letter(last_col)].width = MARGIN_COL_WIDTH
            gap_cols = {first_col + m * 8 + 7 for m in range(per_row - 1)}
            for col_i in range(first_col, last_data_col + 1):
                ws.column_dimensions[get_column_letter(col_i)].width = 3.0 if col_i in gap_cols else column_width
            body_columns = f'{get_column_letter(first_col)}:{get_column_letter(last_data_col)}'
            ws._excel_body_columns = body_columns
            colors = c.load_theme(self.theme)
            back_anchor = _paint_canvas_header(ws, colors, first_col, last_data_col,
                                               title or name, subtitle, pill=pill,
                                               pill_tone=pill_tone, back=_normalize_back(back))
            start_month = _normalize_date_ref(start_month)
            target_date = _normalize_date_ref(target_date)
            res = c.add_calendar_grid(ws, 5, start_month, months, months_per_row=months_per_row,
                                      target_date=target_date, body_columns=body_columns, theme=self.theme,
                                      week_start=week_start, date_links=date_links, day_rules=day_rules)
            view = BookView(self, ws, res, first_col=first_col, last_data_col=last_data_col,
                            back=back, back_anchor=back_anchor)
            if legend:
                view.note(legend)
        except Exception:
            if ws in self.wb.worksheets:
                self.wb.remove(ws)
            raise
        self.views.append(view)
        return view

    def gantt(self, name, source, columns, timeline_start, periods=28, *, title=None, subtitle='',
              step_days=1, display_columns=None, display_values=None, status_colors=None,
              merge_repeated=True, show_start_input=False, info_widths=None, cell_size_px=None,
              pill=None, pill_tone='accent', back=None, freeze=True):
        """Create a unified web-canvas Gantt timeline worksheet linked to a Book Table or range."""
        if self._built or self._has_sheet(name):
            raise ValueError('use a new sheet name before save')
        if type(periods) is not int or periods < 1:
            raise ValueError('gantt needs positive periods')
        default_cell_px = 42 if step_days == 7 else 27
        if cell_size_px is None or isinstance(cell_size_px, bool) or not isinstance(cell_size_px, (int, float)) or not math.isfinite(cell_size_px):
            cell_size_px = default_cell_px
        else:
            cell_size_px = max(24, min(48, cell_size_px))

        if isinstance(source, Table):
            table = source
            task_sheet = table.name
            task_range = f'{get_column_letter(table.first_col)}{table.first}:{get_column_letter(table.last_data_col)}{table.last}'
            col_map = dict(table.columns)
        elif isinstance(source, str) and source in self.tables:
            table = self.tables[source]
            task_sheet = table.name
            task_range = f'{get_column_letter(table.first_col)}{table.first}:{get_column_letter(table.last_data_col)}{table.last}'
            col_map = dict(table.columns)
        elif isinstance(source, (tuple, list)) and len(source) == 2:
            task_sheet, task_range = source
            col_map = dict(self.tables[task_sheet].columns) if task_sheet in self.tables else {}
        else:
            raise ValueError('gantt source must be a Book Table, table name, or (sheet_name, range) tuple')

        resolved_columns = {k: col_map.get(v, v) for k, v in columns.items()}
        if display_columns is None:
            label_key = columns.get('label')
            owner_key = columns.get('owner')
            resolved_display = [{'name': label_key if label_key in col_map else '项目名称', 'column': resolved_columns['label']}]
            if owner_key:
                resolved_display.append({'name': owner_key if owner_key in col_map else '负责人', 'column': resolved_columns['owner']})
        else:
            resolved_display = []
            for item in display_columns:
                if isinstance(item, str):
                    if item not in col_map:
                        raise ValueError('unknown gantt display column: ' + item)
                    resolved_display.append({'name': item, 'column': col_map[item]})
                elif isinstance(item, dict):
                    col_val = item.get('column')
                    resolved_display.append({'name': item.get('name'), 'column': col_map.get(col_val, col_val)})
                else:
                    raise ValueError('gantt display_columns entries must be field names or {name, column} dicts')

        num_info = len(resolved_display) + 1  # plus status column appended by add_gantt_grid
        default_widths = [22] + [13] * max(0, num_info - 2) + [12]
        if info_widths is None:
            info_widths = default_widths
        else:
            info_widths = list(info_widths)
            if len(info_widths) < num_info:
                info_widths = info_widths + default_widths[len(info_widths):]
            elif len(info_widths) > num_info:
                info_widths = info_widths[:num_info]

        first_col = 2
        last_data_col = first_col + num_info + periods - 1
        last_col = last_data_col + 1
        ws = self.wb.create_sheet(name)
        try:
            ws._excel_component_theme = self.theme
            ws.sheet_view.showGridLines = False
            ws.column_dimensions['A'].width = MARGIN_COL_WIDTH
            ws.column_dimensions[get_column_letter(last_col)].width = MARGIN_COL_WIDTH
            date_width = (cell_size_px - 5) / 7
            for idx, width in enumerate(info_widths):
                ws.column_dimensions[get_column_letter(first_col + idx)].width = width
            for col_i in range(first_col + num_info, last_data_col + 1):
                ws.column_dimensions[get_column_letter(col_i)].width = date_width
            ws._excel_gantt_cell_px = cell_size_px
            body_columns = f'{get_column_letter(first_col)}:{get_column_letter(last_data_col)}'
            ws._excel_body_columns = body_columns
            colors = c.load_theme(self.theme)
            back_anchor = _paint_canvas_header(ws, colors, first_col, last_data_col,
                                               title or name, subtitle, pill=pill,
                                               pill_tone=pill_tone, back=_normalize_back(back))
            timeline_start = _normalize_date_ref(timeline_start)
            res = c.add_gantt_grid(ws, 5, task_sheet, task_range, resolved_columns, timeline_start,
                                   periods=periods, step_days=step_days, body_columns=body_columns,
                                   theme=self.theme, status_colors=status_colors,
                                   display_columns=resolved_display, display_values=display_values,
                                   merge_repeated=merge_repeated, show_start_input=show_start_input)
            view = BookView(self, ws, res, first_col=first_col, last_data_col=last_data_col,
                            back=back, back_anchor=back_anchor)
            if freeze:
                ws.freeze_panes = res['timeline_range'].split(':')[0]
        except Exception:
            if ws in self.wb.worksheets:
                self.wb.remove(ws)
            raise
        self.views.append(view)
        return view

    def ref(self, table, column):
        return self.tables[table].col(column)

    def sheet(self, name):
        return self.wb[name]

    def chart(self, target, chart_or_kind, anchor=None, *, title=None, cats=None, series=None,
              number_format=None, labels=None, line=None, legend=None, colors=None, merge=None,
              palette='auto', height_px=260, slice_labels=None):
        """Place a themed, explicitly-styled chart on any table, view, or worksheet in this Book."""
        if isinstance(target, Table) and anchor is None:
            return target.chart(
                chart_or_kind, title=title, cats=cats, series=series,
                number_format=number_format, labels=labels, line=line,
                legend=legend, colors=colors, merge=merge, palette=palette,
                height_px=height_px, slice_labels=slice_labels,
            )
        if isinstance(target, str):
            ws = self.wb[target]
        elif hasattr(target, 'ws'):
            ws = target.ws
        else:
            ws = target
        return c.add_chart(
            ws, chart_or_kind, anchor=anchor, theme=self.theme, title=title,
            cats=cats, series=series, number_format=number_format, labels=labels,
            line=line, legend=legend, colors=colors, merge=merge, palette=palette,
            height_px=height_px, slice_labels=slice_labels,
        )

    def order(self, names):
        seen = []
        for name in names:
            if name in self.wb.sheetnames and name not in seen:
                seen.append(name)
        for name in self.wb.sheetnames:
            if name not in seen:
                seen.append(name)
        if seen:
            self._sheet_order = seen

    def options(self, name, groups, *, capacity=None, title=None, subtitle=None, back=None):
        if self._built or self._has_sheet(name) or not groups:
            raise ValueError('use a new option sheet name with nonempty groups before save')
        groups = {label: list(values) for label, values in groups.items()}
        longest = max(map(len, groups.values()))
        if not all(groups.values()):
            raise ValueError('option groups cannot be empty')
        if capacity is not None:
            if isinstance(capacity, bool) or not isinstance(capacity, int):
                capacity = longest
            else:
                capacity = max(longest, capacity)
        cols = [Col(label, 'text', width=20) for label in groups]
        rows = [{label: (values[i] if i < len(values) else None) for label, values in groups.items()}
                for i in range(longest)]
        table = Table(self, name, cols, rows, capacity if capacity is not None else longest,
                      title or name, subtitle=subtitle or '各表下拉选项，新增或修改后自动联动', back=back)
        self.tables[table.name] = table
        return {label: table.col(label) for label in groups}

    _ARRAY_ITEM = r'(?:[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|TRUE|FALSE|#N/A|#[A-Z0-9/]+[!?])'
    _ARRAY_CONSTANT_RE = re.compile(
        rf'^\s*{_ARRAY_ITEM}(?:\s*[,;]\s*{_ARRAY_ITEM})*\s*$',
        re.IGNORECASE,
    )

    def _resolve(self, formula):
        def replace(chunk):
            def ref(match):
                body = match.group(1)
                hits = []
                idx = body.find('.')
                while idx != -1:
                    sheet_name, field_name = body[:idx], body[idx + 1:]
                    if sheet_name in self.tables and field_name in self.tables[sheet_name].columns:
                        hits.append(self.ref(sheet_name, field_name))
                    if sheet_name in self._page_inputs and field_name in self._page_inputs[sheet_name]:
                        target = self._page_inputs[sheet_name][field_name]
                        if target is None:
                            raise ValueError('ambiguous form input reference: ' + match.group(0))
                        hits.append(target)
                    idx = body.find('.', idx + 1)
                if len(hits) == 1:
                    return hits[0]
                if len(hits) > 1:
                    raise ValueError('ambiguous symbolic reference: ' + match.group(0))
                if self._ARRAY_CONSTANT_RE.fullmatch(body):
                    return match.group(0)
                raise ValueError('unknown symbolic reference: ' + match.group(0))
            return re.sub(r'\{([^{}]+)\}', ref, chunk)
        return _outside_strings(formula, replace)

    def _collect_single_page_inputs(self, page):
        rendered = getattr(page, '_render_result', None)
        if not rendered:
            return
        sheet_name = page.ws.title
        sheet_ref = quote_sheetname(sheet_name)
        entries = self._page_inputs.setdefault(sheet_name, {})
        for card in rendered.get('cards', ()):
            for block in card.get('tables', ()):
                for label, addr in (block.get('inputs') or {}).items():
                    col_letter, row_num = coordinate_from_string(addr)
                    abs_ref = f'{sheet_ref}!${col_letter}${row_num}'
                    entries[label] = None if label in entries else abs_ref

    def _collect_page_inputs(self):
        self._page_inputs = {}
        for page in self.pages:
            self._collect_single_page_inputs(page)

    def _wire_back_link(self, obj, accent_hex):
        if obj.back is None or obj._back_anchor is None:
            return
        entry = obj.back
        if entry['sheet'] not in self.wb.sheetnames:
            return
        row, start_col, end_col = obj._back_anchor
        if end_col > start_col:
            obj.ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
        cell = obj.ws.cell(row, start_col)
        c.set_internal_link(cell, entry['sheet'],
                            display=entry['display'], target_cell=entry.get('cell', 'A1'))
        cell.font = Font(name='微软雅黑', size=9, color=accent_hex, underline='single')
        cell.alignment = Alignment(horizontal='right' if start_col > obj.first_col else 'left', vertical='center')

    def _collect_cf_rule_resolutions(self, rule, replacements):
        if rule.formula:
            replacements.append((rule, 'formula', [self._resolve(f) for f in rule.formula]))
        for cf_obj in (
            getattr(rule, 'dataBar', None),
            getattr(rule, 'colorScale', None),
            getattr(rule, 'iconSet', None),
        ):
            if cf_obj is None:
                continue
            for cfvo in cf_obj.cfvo or ():
                if cfvo.type == 'formula' and isinstance(cfvo.val, str):
                    replacements.append((cfvo, 'val', self._resolve(cfvo.val)))

    def _collect_sheet_resolutions(self, ws, colors, has_cross_sheet_font, replacements, font_updates):
        no_formula_color = getattr(ws, '_excel_no_formula_color', None) or ()
        for cell in ws._cells.values():
            if cell.data_type != 'f':
                continue
            val = cell.value
            if isinstance(val, str):
                target, attr, formula = cell, 'value', val
            elif isinstance(getattr(val, 'text', None), str):
                target, attr, formula = val, 'text', val.text
            else:
                continue
            resolved = self._resolve(formula)
            if resolved == formula:
                continue
            replacements.append((target, attr, resolved))
            if has_cross_sheet_font and (cell.row, cell.column) not in no_formula_color:
                target_color = c._formula_font_color(ws, resolved, colors).lstrip('#')
                font_updates.append((cell, target_color))
        for dv in ws.data_validations.dataValidation:
            for key in ('formula1', 'formula2'):
                value = getattr(dv, key)
                if isinstance(value, str):
                    replacements.append((dv, key, self._resolve(value)))
        for region in ws.conditional_formatting:
            for rule in ws.conditional_formatting[region]:
                self._collect_cf_rule_resolutions(rule, replacements)

    def save(self, path):
        if not self._built:
            colors = c.load_theme(self.theme)
            accent_hex = colors['accent'].lstrip('#')
            for table in self.tables.values():
                self._wire_back_link(table, accent_hex)
            for view in self.views:
                self._wire_back_link(view, accent_hex)
                for nav_entries, nav_layout in getattr(view, '_pending_navigations', ()):
                    valid = [e for e in nav_entries if not isinstance(e, dict) or e.get('sheet') in self.wb.sheetnames]
                    if valid:
                        start_row = view._append_row()
                        res = c.add_navigation(view.ws, start_row, valid, body_columns=view.body_columns,
                                               theme=self.theme, layout=nav_layout)
                        end_row = view._occupied_end_row(res['occupied_range'])
                        view._paint_frame(end_row)
                        view['next_row'] = end_row + 2
                        view['occupied_range'] = f'{get_column_letter(view.first_col)}5:{get_column_letter(view.last_data_col)}{end_row}'
                view._pending_navigations = []
            for page in self.pages:
                if not page._rendered:
                    page.render()
            self._collect_page_inputs()
            self._built = True
        colors = c.load_theme(self.theme)
        has_cross_sheet_font = 'cross_sheet_font' in colors
        replacements = []
        font_updates = []
        for ws in self.wb:
            if ws.title in self._opened_sheets:
                continue
            self._collect_sheet_resolutions(ws, colors, has_cross_sheet_font, replacements, font_updates)
        for obj, key, value in replacements:
            setattr(obj, key, value)
        for cell, target_color in font_updates:
            font = copy(cell.font)
            font.color = target_color
            cell.font = font
        if self._sheet_order is not None:
            source = getattr(self.wb, '_excel_component_chart_source', None)
            for position, name in enumerate(n for n in self._sheet_order if self.wb[n] is not source):
                sheet = self.wb[name]
                self.wb.move_sheet(sheet, offset=position - self.wb.index(sheet))
            if source is not None:
                self.wb.move_sheet(source, offset=len(self.wb.sheetnames) - 1 - self.wb.index(source))
            self.wb.active = next(ws for ws in self.wb if ws.sheet_state == 'visible')
        elif self.pages:
            first = self.pages[0].ws
            self.wb.move_sheet(first, offset=-self.wb.index(first))
            self.wb.active = 0
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not self._opened or self._explicit_theme or self.tables or self.pages or self.views:
            c.record_theme(self.wb, self.theme)
        c.save_workbook(self.wb, path)
        return path
