"""Shared visual controls; all colors come from the component theme."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from math import isfinite
import re

from openpyxl.styles import Font, PatternFill
from openpyxl.formatting.rule import FormulaRule, DataBarRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import quote_sheetname
from openpyxl.utils.datetime import to_excel
from openpyxl.worksheet.cell_range import CellRange

try:
    from .excel_report_theme import level_palette
except ImportError:
    from excel_report_theme import level_palette

ICONS = Path(__file__).resolve().parent.parent/'assets/icons'
FORMATS = {'text':'@','note':'@','date':'yyyy-mm-dd','time':'hh:mm','money':'#,##0.00',
           'number':'#,##0.00','int':'#,##0','pct':'0.0%','list':'General','status':'General','check':'General'}
KIND_ALIASES = {
    'str': 'text', 'string': 'text', 'label': 'text', 'id': 'text',
    'currency': 'money', 'amount': 'money', 'price': 'money', 'rmb': 'money', 'cny': 'money', 'usd': 'money',
    'float': 'number', 'decimal': 'number', 'num': 'number',
    'integer': 'int', 'count': 'int',
    'percent': 'pct', 'percentage': 'pct', 'rate': 'pct', 'ratio': 'pct',
    'datetime': 'date',
    'bool': 'check', 'boolean': 'check', 'checkbox': 'check',
    'enum': 'list', 'select': 'list', 'dropdown': 'list', 'category': 'list',
}
_NUMERIC_COERCE_KINDS = ('money', 'number', 'int', 'pct')
_GROUPED_NUM_RE = re.compile(r'^[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?$')
_PLAIN_NUM_RE = re.compile(r'^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$')

_YEAR_LABEL = re.compile(r'年份|年度|学年|\byear\b|^\s*年\s*$|(?<![每月日周天])年$', re.I)
_PERIOD_YEAR_LABEL = re.compile(
    r'(?:\d{2,4}\s*年(?:度)?|^(?:本|今|去|上|前|明|下|当|往|历|全|整|半|跨)年(?:度)?$'
    r'|第[一二三四五六七八九十百\d]+年|[上下前后]一年)',
    re.I,
)
_SYMBOLIC_BOUND_RE = re.compile(r'\{[^{}]*\S[^{}]*\.[^{}]*\S[^{}]*\}')


def normalize_kind(kind, *, default='text', has_list=False):
    if kind is None:
        return 'list' if has_list else default
    raw_kind = str(kind).strip().lower()
    if not raw_kind:
        return 'list' if has_list else default
    if raw_kind in FORMATS:
        return raw_kind
    return KIND_ALIASES.get(raw_kind, 'text')


def format_for(kind, label=None):
    """Default number format; year-like integer fields drop the thousands separator (2026, not 2,026)."""
    kind = kind if kind in FORMATS else 'number'
    if kind == 'int' and label:
        text = str(label).strip()
        if _YEAR_LABEL.search(text) and not _PERIOD_YEAR_LABEL.search(text):
            return '0'
    return FORMATS[kind]


def icon_names():
    return sorted(p.stem for p in ICONS.glob('*.png'))


def icon_kind(icon):
    if icon is None or icon == '':
        return None
    if not isinstance(icon, str) or '\n' in icon or '\r' in icon:
        return None
    if (ICONS/(icon+'.png')).is_file() and '/' not in icon and '\\' not in icon:
        return 'image'
    if re.fullmatch(r'[a-z][a-z0-9-]*', icon):
        return None
    return 'text'


@lru_cache(maxsize=128)
def _render_icon_png(name, rgb):
    from PIL import Image as PILImage
    mask = PILImage.open(ICONS / (name + '.png')).convert('L')
    painted = PILImage.new('RGBA', mask.size, tuple(int(rgb[i:i + 2], 16) for i in (0, 2, 4)) + (0,))
    painted.putalpha(mask)
    stream = BytesIO()
    painted.save(stream, format='PNG')
    return stream.getvalue()


def _reusable_png_image(png_bytes):
    from openpyxl.drawing.image import Image

    class _ReusableImage(Image):
        def _data(self):
            return self._png_bytes

    image = _ReusableImage(BytesIO(png_bytes))
    image._png_bytes = png_bytes
    return image


def add_icon(ws, row, col, name, color, size=16, *, offset_x=0):
    if icon_kind(name) != 'image':
        return
    try:
        from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
        rgb = color.lstrip('#').upper()
        image = _reusable_png_image(_render_icon_png(name, rgb))
    except (ImportError, OSError, ValueError):
        return
    row_px = (ws.row_dimensions[row].height or 20)*96/72
    y = max(0, round((row_px-size)/2))
    image.anchor = TwoCellAnchor(
        editAs='oneCell',
        _from=AnchorMarker(col=col - 1, row=row - 1, colOff=offset_x * 9525, rowOff=y * 9525),
        to=AnchorMarker(col=col - 1, row=row - 1, colOff=(offset_x + size) * 9525, rowOff=(y + size) * 9525),
    )
    ws.add_image(image)


_TONE_ALIASES = {
    'error': 'danger', 'red': 'danger', 'negative': 'danger', 'bad': 'danger', 'alert': 'danger',
    'ok': 'success', 'green': 'success', 'positive': 'success', 'good': 'success', 'done': 'success',
    'amber': 'warning', 'orange': 'warning', 'yellow': 'warning', 'warn': 'warning', 'caution': 'warning',
    'primary': 'accent', 'blue': 'accent', 'brand': 'accent', 'highlight': 'accent',
    'gray': 'neutral', 'grey': 'neutral', 'muted': 'neutral', 'default': 'neutral', 'secondary': 'neutral',
}


_CANONICAL_TONES = frozenset(('success', 'danger', 'warning', 'info', 'neutral', 'accent'))


def is_tone_name(value):
    if not isinstance(value, str):
        return False
    key = value.strip().lower()
    return key in _CANONICAL_TONES or key in _TONE_ALIASES


def _resolve_tone_name(tone):
    key = str(tone).strip().lower() if tone is not None else 'neutral'
    if key in _CANONICAL_TONES:
        return key
    return _TONE_ALIASES.get(key, 'neutral')


def tone_colors(colors, tone):
    names = {'success':('positive','group'), 'danger':('negative','warning'),
             'warning':('warning_text','warning'), 'info':('input','input_fill'),
             'neutral':('muted','stripe'), 'accent':('accent','tint')}
    resolved = _resolve_tone_name(tone)
    fg,bg = names[resolved]
    return colors.get(resolved+'-text',colors.get(fg,colors['ink'])), colors.get(resolved+'-subtle',colors.get(bg,colors['paper']))


def _coerce_number(value, kind):
    text = value.strip()
    if not text or '_' in text:
        return value
    is_pct = False
    if kind == 'pct' and text.endswith('%'):
        is_pct = True
        text = text[:-1].strip()
    elif kind == 'money':
        if text[:1] in ('¥', '￥', '$'):
            text = text[1:].strip()
        elif text[:1] in ('+', '-') and text[1:2] in ('¥', '￥', '$'):
            text = text[0] + text[2:].strip()
    if _GROUPED_NUM_RE.fullmatch(text):
        cleaned = text.replace(',', '')
    elif _PLAIN_NUM_RE.fullmatch(text):
        cleaned = text
    else:
        return value
    try:
        dec = Decimal(cleaned)
        if dec != 0 and len(dec.as_tuple().digits) > 15:
            return value
        num = float(dec / Decimal(100)) if is_pct else float(dec)
    except (ValueError, InvalidOperation, OverflowError):
        return value
    if not isfinite(num):
        return value
    if kind == 'int':
        if num.is_integer():
            return int(dec)
        return value
    return num


def coerce(value, kind):
    if value is None or value == '':
        return value
    if kind == 'date' and isinstance(value, str):
        text = value.strip()
        for parser in (
            lambda s: date.fromisoformat(s),
            lambda s: datetime.fromisoformat(s.replace('Z', '+00:00')).date(),
            lambda s: datetime.strptime(s, '%Y/%m/%d').date(),
            lambda s: datetime.strptime(s, '%Y.%m.%d').date(),
            lambda s: datetime.strptime(s, '%Y年%m月%d日').date(),
        ):
            try:
                return parser(text)
            except ValueError:
                continue
        return value
    if kind == 'time':
        if isinstance(value, str):
            try:
                return time.fromisoformat(value.strip())
            except ValueError:
                return value
        return value
    if kind in _NUMERIC_COERCE_KINDS and isinstance(value, str):
        return _coerce_number(value, kind)
    if kind == 'check':
        if isinstance(value, bool):
            return '✓' if value else None
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered == 'true':
                return '✓'
            if lowered == 'false':
                return None
        return str(value)
    if kind in ('text', 'note', 'list', 'status'):
        return str(value)
    return value


def _formula_bound(value):
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if stripped.startswith('='):
        expr = stripped[1:].strip()
        if not expr:
            raise ValueError('validation bound formula cannot be empty')
        return expr
    if hasattr(value, 'coordinate') and hasattr(value, 'sheet_name'):
        if not stripped:
            raise ValueError('validation bound formula cannot be empty')
        return stripped
    if _SYMBOLIC_BOUND_RE.fullmatch(stripped):
        return stripped
    return None


def _resolve_ordered_bound(value, kind, default, epoch):
    if value is None:
        return default
    formula = _formula_bound(value)
    if formula is not None:
        return formula
    if kind == 'date':
        parsed = coerce(value, 'date')
        if not isinstance(parsed, (date, datetime)):
            raise ValueError(f'invalid date validation bound: {value!r}')
        return to_excel(parsed, epoch)
    if kind == 'time':
        parsed = coerce(value, 'time')
        if isinstance(parsed, time):
            return (parsed.hour * 3600 + parsed.minute * 60 + parsed.second) / 86400
        if isinstance(parsed, bool) or not isinstance(parsed, (int, float)) or not isfinite(parsed):
            raise ValueError(f'invalid time validation bound: {value!r}')
        return parsed
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f'invalid numeric validation bound: {value!r}')
    return value


def _get_options_helper_sheet(wb):
    helper = getattr(wb, '_excel_validation_options_sheet', None)
    if helper is not None and helper in wb.worksheets:
        return helper
    title = '_下拉选项'
    suffix = 2
    while title in wb.sheetnames:
        title = f'_下拉选项_{suffix}'
        suffix += 1
    helper = wb.create_sheet(title)
    helper.sheet_state = 'hidden'
    wb._excel_validation_options_sheet = helper
    return helper


def _spill_list_options(wb, items):
    helper = _get_options_helper_sheet(wb)
    cache = getattr(helper, '_excel_option_ranges', None)
    if cache is None:
        cache = {}
        helper._excel_option_ranges = cache
    key = tuple(items)
    if key in cache:
        return cache[key]
    next_col = getattr(helper, '_excel_next_col', 1)
    col_letter = get_column_letter(next_col)
    for row_idx, item in enumerate(items, 1):
        cell = helper.cell(row_idx, next_col)
        if item.startswith('='):
            cell.data_type = 's'
            cell._value = item
        else:
            cell.value = item
        cell.number_format = '@'
    helper._excel_next_col = next_col + 1
    ref = f'{quote_sheetname(helper.title)}!${col_letter}$1:${col_letter}${len(items)}'
    cache[key] = ref
    return ref


def _can_inline_list_options(items):
    for item in items:
        if any(ch in item for ch in ',"\r\n'):
            return False
    return len(','.join(items)) <= 253


def _build_list_validation(ws, kind, options, source):
    source_ref = str(source).strip().lstrip('=') if source is not None else ''
    if source_ref:
        return DataValidation(type='list', formula1=source_ref, allow_blank=True)
    choices = list(options if options is not None else (['✓'] if kind == 'check' else []))
    items = [str(v) for v in choices if v is not None and str(v).strip()]
    if not items:
        return None
    if _can_inline_list_options(items):
        return DataValidation(type='list', formula1='"' + ','.join(items) + '"', allow_blank=True)
    spilled_ref = _spill_list_options(ws.parent, items)
    return DataValidation(type='list', formula1=spilled_ref, allow_blank=True)


def _build_ordered_validation(ws, kind, lo, hi):
    if kind == 'date':
        default_lo = to_excel(date(1900, 1, 1), ws.parent.epoch)
        default_hi = to_excel(date(9999, 12, 31), ws.parent.epoch)
        dv_type = 'date'
    elif kind == 'time':
        default_lo, default_hi = 0, .999999
        dv_type = 'time'
    else:
        default_lo, default_hi = -1e15, 1e15
        dv_type = 'whole' if kind == 'int' else 'decimal'
    lo_bound = _resolve_ordered_bound(lo, kind, default_lo, ws.parent.epoch)
    hi_bound = _resolve_ordered_bound(hi, kind, default_hi, ws.parent.epoch)
    if (not isinstance(lo_bound, str) and not isinstance(hi_bound, str)
            and lo_bound > hi_bound):
        raise ValueError(f'validation lower bound ({lo!r}) exceeds upper bound ({hi!r})')
    return DataValidation(
        type=dv_type,
        operator='between',
        formula1=lo_bound,
        formula2=hi_bound,
        allow_blank=True,
    )


def validate_input(ws, address, kind, label, *, options=None, source=None, lo=None, hi=None, prompt=None):
    kind = normalize_kind(kind, default='text', has_list=(options is not None or source is not None))
    prompt_text = str(prompt).strip() if prompt is not None else ''
    dv = None
    if options is not None or source is not None or kind in ('list', 'check', 'status'):
        dv = _build_list_validation(ws, kind, options, source)
    if dv is None:
        if kind in ('date', 'time', 'money', 'number', 'int', 'pct'):
            dv = _build_ordered_validation(ws, kind, lo, hi)
        elif kind in ('list', 'check', 'status') and not prompt_text:
            return None
        else:
            dv = DataValidation(type='textLength', operator='lessThanOrEqual', formula1=32767, allow_blank=True)
    dv.showErrorMessage = True
    if prompt_text:
        dv.showInputMessage = True
        dv.promptTitle = str(label)[:32]
        dv.prompt = prompt_text[:255]
    else:
        dv.showInputMessage = False
    dv.errorTitle = '输入格式不符'
    dv.error = '请按提示填写' if prompt_text else '请输入有效内容'
    dv.errorStyle = 'stop'
    ws.add_data_validation(dv)
    for part in str(address).split():
        dv.add(part)
    return dv


def add_status(ws, address, expression, tone, colors):
    add_highlight(ws, address, expression, tone, colors)


def _clean_cf_formula(expression):
    if not isinstance(expression, str):
        raise ValueError('conditional formatting expression must be a nonempty string')
    cleaned = expression.strip().lstrip('=').strip()
    if not cleaned:
        raise ValueError('conditional formatting expression cannot be empty')
    return cleaned


def add_highlight(ws, address, expression, tone, colors, *, bold=None, fill=True):
    formula = _clean_cf_formula(expression)
    fg, bg = tone_colors(colors, tone)
    bg = bg.lstrip('#')
    ws.conditional_formatting.add(address, FormulaRule(
        formula=[formula], font=Font(color=fg.lstrip('#'), b=bold),
        fill=PatternFill('solid', fgColor=bg, bgColor=bg) if fill else None))


def add_fade(ws, address, expression, colors):
    formula = _clean_cf_formula(expression)
    ws.conditional_formatting.add(address, FormulaRule(
        formula=[formula], font=Font(color=colors['muted'].lstrip('#'))))


def add_posneg(ws, address, colors):
    cell = CellRange(address).coord.split(':')[0]
    for comparison, tone in (('<0', 'danger'), ('>0', 'success')):
        add_highlight(ws, address, f'AND(ISNUMBER({cell}),{cell}{comparison})',
                      tone, colors, fill=False)


def add_levels(ws, address, bounds, colors, *, diverging=False):
    bounds = list(bounds)
    if (not bounds or any(isinstance(n, bool) or not isinstance(n, (int, float))
                          or not isfinite(n) for n in bounds)
            or any(a >= b for a, b in zip(bounds, bounds[1:]))):
        raise ValueError('level bounds must be finite numbers in ascending order')
    cell = CellRange(address).coord.split(':')[0]
    edges = ([None] if diverging else []) + bounds + [None]
    bands = list(zip(edges, edges[1:]))
    background = colors['paper'].lstrip('#')
    palette = level_palette(colors, len(bands), diverging)
    for index, (lo, hi) in enumerate(bands):
        font = None
        if palette:
            rgb = palette[index]['bg']
            font = Font(color=palette[index]['fg'])
        else:
            if diverging:
                center = (len(bands) - 1) / 2
                strength = abs(index - center) / center
                hue = colors['muted' if index < center else 'accent']
            else:
                strength = (index + 1) / len(bands)
                hue = colors['accent']
            hue = hue.lstrip('#')
            alpha = .32 * strength
            rgb = ''.join(f'{round(int(background[i:i+2], 16)*(1-alpha)+int(hue[i:i+2], 16)*alpha):02X}'
                          for i in (0, 2, 4))
        terms = [f'ISNUMBER({cell})']
        if lo is not None:
            terms.append(f'{cell}>={lo}')
        if hi is not None:
            terms.append(f'{cell}<{hi}')
        ws.conditional_formatting.add(
            address,
            FormulaRule(
                formula=['AND(' + ','.join(terms) + ')'],
                fill=PatternFill('solid', fgColor=rgb, bgColor=rgb),
                font=font,
            ),
        )


def _paint_bar_track(ws, cell_groups, colors):
    # 灰色底槽：没铺底色（或白底）的格子铺浅灰，条画在灰底上，看得出是一条进度
    track = (colors.get('surface-sunken') or '#EDEEF0').lstrip('#').upper()
    paper = colors.get('paper', '#FFFFFF').lstrip('#').upper()
    track_fill = PatternFill('solid', fgColor=track)
    for cells in cell_groups:
        for cell in cells:
            current = cell.fill.fgColor.rgb if cell.fill is not None and cell.fill.fill_type == 'solid' else None
            if current is None or str(current)[-6:].upper() == paper:
                cell.fill = track_fill


def add_bar(ws, address, colors, maximum=1, *, minimum=0, show_value=True, tone=None):
    if type(minimum) not in (int, float) or not isfinite(minimum):
        raise ValueError('bar bounds must be finite increasing numbers, a formula or an automatic maximum')
    maximum_formula = isinstance(maximum, str) and maximum.strip().startswith('=')
    max_expr = maximum.strip()[1:].strip() if maximum_formula else None
    if maximum_formula:
        if not max_expr:
            raise ValueError('bar maximum formula cannot be empty')
    elif maximum is not None and (type(maximum) not in (int, float) or not isfinite(maximum) or maximum <= minimum):
        raise ValueError('bar bounds must be finite increasing numbers, a formula or an automatic maximum')
    parts = str(address).split()
    if not parts:
        raise ValueError('bar address cannot be empty')
    cell_groups = [
        [cell for row in (ws[part] if ':' in part else ((ws[part],),)) for cell in row]
        for part in parts
    ]
    if tone is not None:
        resolved_tone = _resolve_tone_name(tone)
        foreground, _ = tone_colors(colors, resolved_tone)
        color = colors.get(resolved_tone + '-bar', foreground)
    else:
        color = colors.get('databar' if show_value else 'databar-strong', colors['accent'])
    end_type = 'formula' if maximum_formula else ('max' if maximum is None else 'num')
    rule = DataBarRule(start_type='num', start_value=minimum, end_type=end_type,
                       end_value=max_expr if maximum_formula else maximum,
                       color='FF' + color.lstrip('#'), showValue=show_value)
    rule._excel_solid_databar = True
    ws.conditional_formatting.add(address, rule)
    _paint_bar_track(ws, cell_groups, colors)
