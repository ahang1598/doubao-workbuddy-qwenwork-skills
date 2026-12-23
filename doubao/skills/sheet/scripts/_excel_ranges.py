"""Read explicitly requested cells in one sparse pass per worksheet."""
from datetime import date, time, timedelta
import re

from openpyxl.cell.text import Text
from openpyxl.reader.excel import ExcelReader
from openpyxl.utils.cell import get_column_letter, range_boundaries
from openpyxl.worksheet._reader import WorkSheetParser
from openpyxl.xml.constants import SHARED_STRINGS, SHEET_MAIN_NS
from openpyxl.xml.functions import iterparse


def parse_read_ranges(items):
    if items is None:
        return []
    if not isinstance(items, (list, tuple)) or not 1 <= len(items) <= 16:
        raise ValueError('read_ranges must contain 1 to 16 explicit sheet!A1:B2 ranges')
    selections, count = [], 0
    pattern = r"('(?:[^']|'')+'|[^'!]+)!(\$?[A-Za-z]{1,3}\$?[1-9][0-9]*(?::\$?[A-Za-z]{1,3}\$?[1-9][0-9]*)?)"
    for item in items:
        match = re.fullmatch(pattern, item) if isinstance(item, str) else None
        if not match:
            raise ValueError('read range must include a sheet and bounded A1 cells: {!r}'.format(item))
        sheet, address = match.groups()
        sheet = sheet[1:-1].replace("''", "'") if sheet.startswith("'") else sheet
        address = address.replace('$', '').upper()
        left, top, right, bottom = range_boundaries(address)
        if not (1 <= left <= right <= 16384 and 1 <= top <= bottom <= 1048576):
            raise ValueError('read range is reversed or exceeds Excel bounds: ' + item)
        count += (right - left + 1) * (bottom - top + 1)
        if count > 1000:
            raise ValueError('read ranges exceed 1000 cells; request only the values needed next')
        selections.append((sheet, address, (left, top, right, bottom)))
    return selections


_OOXML_ESCAPE = re.compile(r'_x([0-9A-Fa-f]{4})_')
_INLINE_STRING_TAG = '{' + SHEET_MAIN_NS + '}is'


def _unescape_ooxml(value):
    if '_x' not in value:
        return value
    return _OOXML_ESCAPE.sub(lambda match: chr(int(match.group(1), 16)), value)


def _decode_surrogates(value):
    return value.encode('utf-16-le', errors='surrogatepass').decode('utf-16-le')


def decode_text(value):
    return _decode_surrogates(_unescape_ooxml(value))


def _extract_text_segments(node):
    text = Text.from_tree(node)
    pieces = []
    if text.plain is not None:
        pieces.append(text.plain)
    for block in text.formatted:
        if block.t is not None:
            pieces.append(block.t)
    return tuple(pieces)


class _RawTextSegments:
    """Deferred OOXML text segments decoded per segment only when a cell is selected."""

    __slots__ = ('segments',)

    def __init__(self, segments):
        self.segments = segments

    def decode(self):
        return _decode_surrogates(''.join(_unescape_ooxml(piece) for piece in self.segments))


def _compact_text_entry(segments):
    if not segments:
        return ''
    if any('_x' in piece for piece in segments):
        return _RawTextSegments(segments)
    return segments[0] if len(segments) == 1 else ''.join(segments)


class _RangeReader(ExcelReader):
    def read_strings(self):
        part = self.package.find(SHARED_STRINGS)
        if part is None:
            return
        with self.archive.open(part.PartName.lstrip('/')) as source:
            for _, node in iterparse(source):
                if node.tag == '{' + SHEET_MAIN_NS + '}si':
                    self.shared_strings.append(_compact_text_entry(_extract_text_segments(node)))
                    node.clear()


class _RangeWorkSheetParser(WorkSheetParser):
    def parse_formula(self, element):
        formula = element.find('{' + SHEET_MAIN_NS + '}f')
        if formula is not None and formula.get('t') == 'dataTable' and formula.get('ref') is None:
            from openpyxl.worksheet.formula import DataTableFormula
            return DataTableFormula(ref=None, **formula.attrib)
        return super().parse_formula(element)

    def parse_cell(self, element):
        """Preserve raw OOXML text segments so decoding runs only on selected cells."""
        raw_type = element.get('t', 'n')
        cell = super().parse_cell(element)
        if self.data_only and raw_type == 'str':
            cached = element.find('{' + SHEET_MAIN_NS + '}v')
            if cached is not None:
                cell['data_type'] = 's'
                cell['value'] = cached.text or ''
        if cell['data_type'] != 's':
            return cell
        if raw_type == 'inlineStr':
            child = element.find(_INLINE_STRING_TAG)
            if child is not None:
                cell['value'] = _compact_text_entry(_extract_text_segments(child))
        elif raw_type == 'str' and isinstance(cell['value'], str) and '_x' in cell['value']:
            cell['value'] = _RawTextSegments((cell['value'],))
        return cell


def load_range_workbook(path, data_only=True):
    reader = _RangeReader(path, read_only=True, data_only=data_only, keep_links=False)
    try:
        reader.read()
    except Exception:
        reader.archive.close()
        raise
    return reader.wb


def _value(cell):
    value = cell['value']
    if isinstance(value, _RawTextSegments):
        return value.decode()
    if isinstance(value, (date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return dict(type='duration', seconds=value.total_seconds())
    if type(value).__name__ == 'ArrayFormula':
        return dict(type='array_formula', ref=value.ref, text=value.text)
    if type(value).__name__ == 'DataTableFormula':
        return dict(type='data_table_formula', **dict(value))
    return value


def _store_requested_cell(result, cell, destinations):
    value = _value(cell)
    coordinate = get_column_letter(cell['column']) + str(cell['row'])
    for index, target_row, target_column in destinations:
        result[index]['values'][target_row][target_column] = value
        if cell['data_type'] == 'e' and cell['value'] is not None:
            result[index]['error_cells'].append(dict(cell=coordinate, value=cell['value']))


def _read_sheet_ranges(workbook, name, targets, result):
    worksheet = workbook[name]
    last_row = max(row for row, _ in targets)
    with worksheet._get_source() as source:
        parser = _RangeWorkSheetParser(source, worksheet._shared_strings, data_only=workbook.data_only,
                                       epoch=workbook.epoch, date_formats=workbook._date_formats,
                                       timedelta_formats=workbook._timedelta_formats)
        for row, cells in parser.parse():
            if row > last_row:
                break
            for cell in cells:
                destinations = targets.get((cell['row'], cell['column']))
                if destinations:
                    _store_requested_cell(result, cell, destinations)


def iter_workbook_rows(workbook, sheet, first_column, last_column, first_row=1, last_row=None):
    if sheet not in workbook.sheetnames:
        raise ValueError('requested sheet not found: ' + sheet)
    if not (1 <= first_column <= last_column <= 16384 and 1 <= first_row <= 1048576):
        raise ValueError('row or column selection exceeds Excel bounds')
    if last_row is not None and not first_row <= last_row <= 1048576:
        raise ValueError('last row precedes first row or exceeds Excel bounds')
    worksheet = workbook[sheet]
    next_row = first_row
    width = last_column - first_column + 1
    with worksheet._get_source() as source:
        parser = _RangeWorkSheetParser(source, worksheet._shared_strings, data_only=workbook.data_only,
                                       epoch=workbook.epoch, date_formats=workbook._date_formats,
                                       timedelta_formats=workbook._timedelta_formats)
        for row, cells in parser.parse():
            if row < first_row:
                continue
            if last_row is not None and row > last_row:
                break
            while next_row < row:
                yield next_row, [None] * width
                next_row += 1
            values = [None] * width
            for cell in cells:
                if first_column <= cell['column'] <= last_column:
                    values[cell['column'] - first_column] = _value(cell)
            yield row, values
            next_row = row + 1
        if last_row is not None:
            while next_row <= last_row:
                yield next_row, [None] * width
                next_row += 1


def read_workbook_ranges(workbook, selections):
    missing = [sheet for sheet, _, _ in selections if sheet not in workbook.sheetnames]
    if missing:
        raise ValueError('requested sheet not found: ' + ', '.join(missing))
    result, groups = [], {}
    for index, (sheet, address, bounds) in enumerate(selections):
        left, top, right, bottom = bounds
        result.append(dict(sheet=sheet, range=address, error_cells=[],
                           values=[[None] * (right - left + 1) for _ in range(bottom - top + 1)]))
        targets = groups.setdefault(sheet, {})
        for row in range(top, bottom + 1):
            for column in range(left, right + 1):
                targets.setdefault((row, column), []).append((index, row - top, column - left))
    for name, targets in groups.items():
        _read_sheet_ranges(workbook, name, targets, result)
    return result


def read_ranges(path, ranges, data_only=False):
    selections = parse_read_ranges(ranges)
    if not selections:
        raise ValueError('at least one explicit range is required')
    workbook = load_range_workbook(path, data_only=data_only)
    try:
        return read_workbook_ranges(workbook, selections)
    finally:
        workbook.close()
