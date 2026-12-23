"""Create native charts and formula-backed source cells without exposing coordinates."""
from datetime import date, datetime
import re

from openpyxl.chart import BarChart, LineChart, PieChart, DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.utils.cell import quote_sheetname


_UNQUOTED_SHEET = r"[A-Za-z0-9_\u4e00-\u9fff]+"
_BARE_REF_RE = re.compile(
    r"^(?:(?:'(?:[^']|'')+'|" + _UNQUOTED_SHEET + r")!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?|\{[^{}]+\.[^{}]+\})$"
)
_SINGLE_CELL_REF_RE = re.compile(
    r"^=(?:'((?:[^']|'')+)'|(" + _UNQUOTED_SHEET + r"))!\$?([A-Z]{1,3})\$?(\d+)$"
)
_RANGE_REF_RE = re.compile(
    r"^=?(?:'((?:[^']|'')+)'|(" + _UNQUOTED_SHEET + r"))!\$?([A-Z]{1,3})\$?(\d+):\$?([A-Z]{1,3})\$?(\d+)$"
)
_SINGLE_OPT_EQ_RE = re.compile(
    r"^=?(?:'((?:[^']|'')+)'|(" + _UNQUOTED_SHEET + r"))!\$?([A-Z]{1,3})\$?(\d+)$"
)
_SYM_REF_RE = re.compile(r"^=?\{([^{}]+)\}$")


def _validate_excel_coord(col_idx, row_idx, text):
    if not (1 <= col_idx <= 16384 and 1 <= row_idx <= 1048576):
        raise ValueError('chart range reference out of Excel bounds: ' + text)


def _expand_range_ref(wb, text):
    stripped = text.strip()
    sym = _SYM_REF_RE.fullmatch(stripped)
    if sym is not None:
        book = getattr(wb, '_excel_book', None)
        body = sym.group(1)
        if book is not None:
            hits = []
            idx = body.find('.')
            while idx != -1:
                sheet_name, field_name = body[:idx], body[idx + 1:]
                if sheet_name in book.tables and field_name in book.tables[sheet_name].columns:
                    hits.append(book.ref(sheet_name, field_name))
                idx = body.find('.', idx + 1)
            if len(hits) == 1:
                stripped = hits[0]
    match = _RANGE_REF_RE.fullmatch(stripped)
    if match is not None:
        sheet_name = match.group(1).replace("''", "'") if match.group(1) is not None else match.group(2)
        col_start, row_start = column_index_from_string(match.group(3)), int(match.group(4))
        col_end, row_end = column_index_from_string(match.group(5)), int(match.group(6))
        _validate_excel_coord(col_start, row_start, text)
        _validate_excel_coord(col_end, row_end, text)
        if col_start > col_end:
            col_start, col_end = col_end, col_start
        if row_start > row_end:
            row_start, row_end = row_end, row_start
        if col_start != col_end and row_start != row_end:
            raise ValueError('chart range reference must be a single row or single column: ' + text)
        count = (row_end - row_start + 1) if col_start == col_end else (col_end - col_start + 1)
        if count > 2000:
            raise ValueError('chart range reference exceeds 2000 points: ' + text)
        quoted = quote_sheetname(sheet_name)
        if col_start == col_end:
            col_l = get_column_letter(col_start)
            return [f'={quoted}!${col_l}${r}' for r in range(row_start, row_end + 1)]
        return [f'={quoted}!${get_column_letter(c)}${row_start}' for c in range(col_start, col_end + 1)]
    single = _SINGLE_OPT_EQ_RE.fullmatch(stripped)
    if single is not None:
        sheet_name = single.group(1).replace("''", "'") if single.group(1) is not None else single.group(2)
        col_idx = column_index_from_string(single.group(3))
        row_idx = int(single.group(4))
        _validate_excel_coord(col_idx, row_idx, text)
        quoted = quote_sheetname(sheet_name)
        return [f'={quoted}!${single.group(3)}${row_idx}']
    return None


def _coerce_chart_sequence(wb, values, label):
    if isinstance(values, str):
        expanded = _expand_range_ref(wb, values)
        if expanded is None:
            raise ValueError(f'{label} must be a sequence or 1D cell-range reference, not a plain string')
        return expanded
    seq = list(values)
    if len(seq) == 1 and isinstance(seq[0], str):
        s = seq[0].strip()
        if ':' in s or _SYM_REF_RE.fullmatch(s):
            expanded = _expand_range_ref(wb, s)
            if expanded is not None:
                return expanded
    return seq


def _normalize_chart_value(value):
    if isinstance(value, dict):
        value = value.get('formula')
    if isinstance(value, str):
        stripped = value.strip()
        if _BARE_REF_RE.fullmatch(stripped):
            return '=' + stripped
    return value


def _infer_cat_format(wb, value):
    if isinstance(value, (date, datetime)):
        return 'yyyy-mm-dd'
    if not isinstance(value, str):
        return None
    match = _SINGLE_CELL_REF_RE.fullmatch(value.strip())
    if match is None:
        return None
    sheet_name = match.group(1).replace("''", "'") if match.group(1) is not None else match.group(2)
    if sheet_name not in wb.sheetnames:
        return None
    fmt = wb[sheet_name][match.group(3) + match.group(4)].number_format
    return fmt if fmt and fmt != 'General' else None


def _merge_stacked_series(series, limit):
    if len(series) <= limit:
        return series
    if any(name == '其他' for name, _ in series):
        raise ValueError('rename the existing 其他 series before merging')
    numeric = all(type(value) in (int, float) for _, values in series for value in values)
    order = sorted(range(len(series)), key=lambda i: -sum(series[i][1])) if numeric else range(len(series))
    keep = set(list(order)[:limit - 1])
    included = [item for i, item in enumerate(series) if i in keep]
    discarded = [values for i, (_, values) in enumerate(series) if i not in keep]
    merged = []
    for values in zip(*discarded):
        norm_values = [_normalize_chart_value(value) for value in values]
        if all(value is None or value == '' or type(value) in (int, float) for value in norm_values):
            merged.append(sum(value for value in norm_values if type(value) in (int, float)))
            continue
        terms = []
        for value in norm_values:
            if value is None or value == '':
                continue
            if isinstance(value, str) and value.startswith('='):
                expr = value[1:].strip()
                if not expr:
                    raise ValueError('merging series needs numbers, blanks, or Excel formulas')
                terms.append(f'N({expr})')
            elif type(value) in (int, float):
                terms.append(str(value))
            else:
                raise ValueError('merging series needs numbers, blanks, or Excel formulas')
        merged.append('=' + '+'.join(terms) if terms else 0)
    return included + [('其他', merged)]


_LEGEND_POSITIONS = {
    "bottom": "b",
    "b": "b",
    "top": "t",
    "t": "t",
    "left": "l",
    "l": "l",
    "right": "r",
    "r": "r",
    "tr": "tr",
}


def _normalize_legend(legend):
    if legend is None or type(legend) is bool:
        return legend, None
    if not isinstance(legend, str):
        return bool(legend), None
    low = legend.strip().lower()
    if low in ("false", "none", "off", "0", "no", ""):
        return False, None
    if low in _LEGEND_POSITIONS:
        return True, _LEGEND_POSITIONS[low]
    if low in ("true", "on", "1", "yes"):
        return True, None
    return None, None


def build_chart(wb, kind, cats, series, number_format=None, labels=None, line=None, *,
                legend=None, colors=None, merge=None, palette="auto"):
    kinds = ('col','bar','stacked','stacked_bar','line','pie','doughnut','combo')
    if kind not in kinds:
        raise ValueError('chart kind must be ' + ', '.join(kinds))
    cats = _coerce_chart_sequence(wb, cats, 'cats')
    series = [(name, _coerce_chart_sequence(wb, values, f'series[{name!r}]')) for name, values in series.items()]
    if not cats or not series or any(len(values) != len(cats) for _, values in series):
        raise ValueError('each series must have one value per category')
    if kind in ('pie', 'doughnut') and len(series) != 1:
        raise ValueError('pie/doughnut takes one series')
    if kind.startswith('stacked') and len(cats) < 2:
        raise ValueError('single-category composition uses card.bars or a normal chart')
    legend, legend_position = _normalize_legend(legend)
    if palette not in ("auto", "multi", "analogous", "mono", "ladder", "contrast"):
        raise ValueError("palette must be auto, multi, analogous, mono, ladder or contrast")
    if colors is not None and (
        not colors
        or any(not isinstance(color, str) or not re.fullmatch(r'#?[0-9A-Fa-f]{6}', color) for color in colors)
    ):
        raise ValueError('colors must be a nonempty list of RGB hex values')
    merged = False
    if merge is not None:
        if not kind.startswith('stacked') or type(merge) is not int or merge < 2:
            raise ValueError('merge is a maximum series count of at least two, for stacked charts')
        merged = len(series) > merge
        series = _merge_stacked_series(series, merge)
    if line is None:
        line_names = {series[-1][0]} if kind == 'combo' else set()
    elif isinstance(line, str):
        line_names = {line}
    else:
        line_names = set(line)
    if kind == 'combo' and (not line_names or not line_names < {name for name, _ in series}):
        raise ValueError('combo needs at least one column and one line series')
    source = getattr(wb,'_excel_component_chart_source',None)
    if source is None:
        title = '图表数据'
        suffix = 1
        while title in wb.sheetnames:
            title = '图表数据_' + str(suffix)
            suffix += 1
        source = wb.create_sheet(title)
        source.sheet_state = 'hidden'
        wb._excel_component_chart_source = source
    row = 1 if source.max_row == 1 and source['A1'].value is None else source.max_row + 2
    source.cell(row, 1, '类别')
    cat_formats = []
    for i, value in enumerate(cats, row + 1):
        norm = _normalize_chart_value(value)
        cat_cell = source.cell(i, 1, norm)
        cat_fmt = _infer_cat_format(wb, norm)
        if cat_fmt:
            cat_cell.number_format = cat_fmt
            cat_formats.append(cat_fmt)
    for c, (name, values) in enumerate(series, 2):
        source.cell(row, c, name)
        for r, value in enumerate(values, row + 1):
            source.cell(r, c, _normalize_chart_value(value))
            if number_format:
                source.cell(r, c).number_format = number_format
    chart = LineChart() if kind == 'line' else PieChart() if kind == 'pie' else DoughnutChart() if kind == 'doughnut' else BarChart()
    if isinstance(chart, BarChart):
        chart.type = 'bar' if kind in ('bar', 'stacked_bar') else 'col'
        if kind.startswith('stacked'):
            chart.grouping = 'stacked'
            chart.overlap = 100
    secondary = LineChart() if kind == 'combo' else None
    for c, (name, _) in enumerate(series, 2):
        target = secondary if secondary is not None and name in line_names else chart
        target.add_data(Reference(source, min_col=c, min_row=row, max_row=row + len(cats)), titles_from_data=True)
    categories = Reference(source, min_col=1, min_row=row + 1, max_row=row + len(cats))
    chart.set_categories(categories)
    if secondary is not None:
        secondary.set_categories(categories)
        for s in secondary.series:
            s.graphicalProperties.line.prstDash = 'dash'
        chart += secondary
    uniform_cat_fmt = cat_formats[0] if cat_formats and len(set(cat_formats)) == 1 else None
    for group in chart._charts:
        if hasattr(group, 'y_axis') and number_format:
            group.y_axis.numFmt = number_format
        if hasattr(group, 'x_axis') and uniform_cat_fmt:
            group.x_axis.numFmt = uniform_cat_fmt
        if labels is not None:
            group.dataLabels = DataLabelList(
                showVal=bool(labels), showPercent=False, showCatName=False,
                showSerName=False, showLegendKey=False, numFmt=number_format,
            )
    chart.title=None
    chart._excel_slice_labels='preserve' if labels is not None and kind in ('pie','doughnut') else 'default'
    chart._excel_chart_legend = legend
    chart._excel_chart_legend_position = legend_position
    chart._excel_chart_colors = colors
    chart._excel_chart_kind = kind
    chart._excel_chart_merged = merged
    chart._excel_chart_palette = palette
    chart._excel_chart_color_count = len(cats) if kind in ('pie', 'doughnut') else len(series)
    chart._excel_chart_values = str(Reference(
        source, min_col=2, max_col=len(series) + 1,
        min_row=row + 1, max_row=row + len(cats),
    ))
    return chart
