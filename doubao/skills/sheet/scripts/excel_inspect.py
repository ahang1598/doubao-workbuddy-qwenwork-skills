#!/usr/bin/env python3
"""Inspect workbook structure, formulas/errors, XML objects, and sample/tail rows without loading editable sheets."""

import argparse
from codecs import BOM_UTF16_BE, BOM_UTF16_LE
from collections import Counter, deque
import datetime
import json
import math
import os
from pathlib import Path
import posixpath
import re
import sys
import struct
import tempfile
from xml.etree import ElementTree
from xml.parsers import expat
from zipfile import BadZipFile, LargeZipFile, ZipFile
import zlib

if __package__:
    from . import _xlsx_compat as compat
    from ._lo_reuse import dumps_stdout_json
else:
    import _xlsx_compat as compat
    from _lo_reuse import dumps_stdout_json

MAIN_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
DISTINCT_LIMIT = 100
SAMPLE_LENGTH = 120
TRUNCATED_CELLS_ACTION = 'Use --sheet <title> --range <cell> --json for full values.'
CATALOG_SHEET_THRESHOLD = 4
DEFAULT_ROWS = 8
DEFAULT_TAIL_ROWS = 5
SMALL_TABLE_MAX_ROWS = 60
SMALL_TABLE_MAX_CELLS = 1000
DEFAULT_MAX_COLS = 50
DEFAULT_MAX_STDOUT_CHARS = 8000
MIN_MAX_STDOUT_CHARS = 200
HEADER_CANDIDATE_SCAN_ROWS = 20
MAX_RANGE_ROWS = 200
XLSX_GRID = (1048576, 16384)
BIFF8_GRID = (65536, 256)
MAX_SEARCH_MATCHES = 30
OLE2_MAGIC = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'
ZIP_MAGIC = b'PK\x03\x04'
XLSX_SUFFIXES = frozenset(('.xlsx', '.xlsm'))
XLS_SUFFIXES = frozenset(('.xls',))
DELIMITED_SUFFIXES = frozenset(('.csv', '.tsv'))
XLRD_VISIBILITY_MAP = {0: 'visible', 1: 'hidden', 2: 'veryHidden'}
XLS_CACHED_VALUES_WARNING = (
    'Legacy .xls inspected via xlrd (cached values only; formula expressions '
    'and OOXML object metadata are not exposed by xlrd).'
)
A1_CELL_RE = re.compile(r'^\$?([A-Za-z]{1,3})\$?(\d+)$')
DURATION_FORMAT_RE = re.compile(r'\[(?:h+|m+|s+)\]', re.IGNORECASE)
DATE_FORMAT_TOKEN_RE = re.compile(r'[yd]|m{3,}', re.IGNORECASE)
TIME_FORMAT_TOKEN_RE = re.compile(r'[hs]|am/pm|a/p', re.IGNORECASE)
STRICT_OOXML_PREFIX = b'http://purl.oclc.org/ooxml/'
STRICT_OOXML_NS_MAP = (
    (b'http://purl.oclc.org/ooxml/spreadsheetml/main', b'http://schemas.openxmlformats.org/spreadsheetml/2006/main'),
    (b'http://purl.oclc.org/ooxml/officeDocument/relationships', b'http://schemas.openxmlformats.org/officeDocument/2006/relationships'),
    (b'http://purl.oclc.org/ooxml/drawingml/main', b'http://schemas.openxmlformats.org/drawingml/2006/main'),
    (b'http://purl.oclc.org/ooxml/drawingml/spreadsheetDrawing', b'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'),
    (b'http://purl.oclc.org/ooxml/drawingml/chart', b'http://schemas.openxmlformats.org/drawingml/2006/chart'),
    (b'http://purl.oclc.org/ooxml/officeDocument/extendedProperties', b'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties'),
    (b'http://purl.oclc.org/ooxml/officeDocument/customProperties', b'http://schemas.openxmlformats.org/officeDocument/2006/custom-properties'),
    (b'http://purl.oclc.org/ooxml/officeDocument/docPropsVTypes', b'http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes'),
)
_STRICT_NAMESPACES = {source.decode('ascii'): target for source, target in STRICT_OOXML_NS_MAP}
_XML_TAG_NAME = re.compile(rb'<[^\s/>]+')
_XML_ATTRIBUTE = re.compile(rb'''\s+([^\s=/>]+)\s*=\s*("[^"]*"|'[^']*')''')
_XML_DECL_ENCODING = re.compile(r'''^(<\?xml\s+[^?]*?\bencoding\s*=\s*)(["'])[^"']+\2''')


class NamespaceNormalizationError(ValueError):
    """A package part cannot be normalized without misrepresenting workbook data."""


def _load_ranges():
    if __package__:
        from . import _excel_ranges
    else:
        import _excel_ranges
    return _excel_ranges


def _open_checked_zip(path):
    return compat.open_checked_xlsx_zip(path)


def _zip_lower_map(package):
    return compat.index_ooxml_members(package, reject_ambiguous=True)


def _worksheet_parts(package):
    return compat.resolve_ooxml_sheet_parts(package, raise_on_missing=True)


def _resolve_rel_target(base_part, target):
    norm_target = (target or '').replace('\\', '/')
    if norm_target.startswith('/'):
        return posixpath.normpath(norm_target.lstrip('/'))
    base_norm = (base_part or '').replace('\\', '/').lstrip('/')
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_norm), norm_target))


def _rels_path_for(part):
    norm_part = compat._normalize_ooxml_path(part)
    directory = posixpath.dirname(norm_part)
    basename = posixpath.basename(norm_part)
    return posixpath.join(directory, '_rels', basename + '.rels') if directory else posixpath.join('_rels', basename + '.rels')


_PICTURE_TAGS = frozenset((
    '{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}pic',
    '{http://purl.oclc.org/ooxml/drawingml/spreadsheetDrawing}pic',
))


def _drawing_image_count(package, member):
    count = 0

    def count_picture(tag, attributes):
        nonlocal count
        count += tag in _PICTURE_TAGS

    compat._stream_xml(package, member, count_picture, lambda tag: None, lambda text: None)
    return count


def _inspect_sheet_rels(package, part, by_lower=None):
    has_comments = False
    drawing_parts = []
    lookup = by_lower if by_lower is not None else _zip_lower_map(package)
    rels_member = lookup.get(_rels_path_for(part).lower())
    try:
        rels_root = compat._parse_xml(package.read(rels_member)) if rels_member else ()
    except ElementTree.ParseError:
        rels_root = ()
    for rel in rels_root:
        rel_type = rel.attrib.get('Type', '')
        target = rel.attrib.get('Target', '')
        if rel_type.endswith('/comments'):
            has_comments = True
        elif rel_type.endswith('/drawing') and target and rel.get('TargetMode', '').strip().lower() != 'external':
            drawing_parts.append(_resolve_rel_target(part, target))
    charts = 0
    images = 0
    images_incomplete = False
    for dpart in dict.fromkeys(drawing_parts):
        drawing_member = lookup.get(dpart.lower())
        if drawing_member:
            try:
                images += _drawing_image_count(package, drawing_member)
            except expat.ExpatError:
                images_incomplete = True
        drels_member = lookup.get(_rels_path_for(dpart).lower())
        if not drels_member:
            continue
        try:
            drels_root = compat._parse_xml(package.read(drels_member))
        except ElementTree.ParseError:
            continue
        for rel in drels_root:
            rel_type = rel.attrib.get('Type', '')
            if rel_type.endswith('/chart') or rel_type.endswith('/chartEx'):
                charts += 1
    return {
        'has_comments': has_comments,
        'images_incomplete': images_incomplete,
        'drawing_rel_count': len(drawing_parts),
        'charts': charts,
        'images': images,
    }


def _format_xml_formula(f_node, coord):
    f_type = f_node.attrib.get('t', '')
    text = (f_node.text or '').strip()
    if text:
        expr = text if text.startswith('=') else '=' + text
        return _sample(expr)
    if f_type in ('dataTable', 'array'):
        ref = f_node.attrib.get('ref') or coord
        label = 'Data table' if f_type == 'dataTable' else 'Array formula'
        return _sample('{} ({})'.format(label, ref))
    if f_type == 'shared':
        si = f_node.attrib.get('si')
        return '=<shared formula #{}>'.format(si) if si is not None else '=<shared formula>'
    return '='


def _inspect_sheet_xml(package, part, shared_rich_text_indices=(), by_lower=None):
    from openpyxl.utils.cell import get_column_letter
    ranges = _load_ranges()

    merged_count, merged_samples = 0, []
    formula_count = 0
    xml_formula_samples = []
    cached_values = {}
    cached_error_count = 0
    cached_errors = []
    cond_formats = 0
    has_x14 = False
    data_validations = 0
    tables = 0
    auto_filter = False
    has_page_setup = False
    drawing_tags = 0
    has_rich_text = False

    def _build_tags(cur_ns):
        return (
            cur_ns + 'mergeCell',
            cur_ns + 'mergeCells',
            cur_ns + 'row',
            cur_ns + 'c',
            cur_ns + 'f',
            cur_ns + 'v',
            cur_ns + 'is',
            cur_ns + 'r',
            cur_ns + 'conditionalFormatting',
            cur_ns + 'dataValidation',
            cur_ns + 'tablePart',
            cur_ns + 'autoFilter',
            cur_ns + 'pageSetup',
            cur_ns + 'printOptions',
            cur_ns + 'headerFooter',
            cur_ns + 'drawing',
            cur_ns + 'legacyDrawing',
        )

    def inspect_cell(node, coord):
        nonlocal formula_count, cached_error_count, has_rich_text
        cell_type = node.get('t', '')
        formula = node.find(tag_f)
        cached = node.findtext(tag_v)
        if formula is not None:
            formula_count += 1
            if coord and len(xml_formula_samples) < 8:
                xml_formula_samples.append({'cell': coord, 'formula': _format_xml_formula(formula, coord)})
            if coord and cached and cell_type != 's' and len(cached_values) < 64:
                if cell_type == 'b':
                    cached_values[coord] = 'TRUE' if cached == '1' else 'FALSE'
                else:
                    cached_values[coord] = _sample(ranges.decode_text(cached) if cell_type == 'str' else cached)
        if ranges.is_typed_error(cell_type, cached):
            cached_error_count += 1
            if coord and len(cached_errors) < 10:
                cached_errors.append({'cell': coord, 'error': _sample(cached), 'has_formula': formula is not None})
        if not has_rich_text and cell_type == 'inlineStr':
            has_rich_text = node.find(tag_is + '/' + tag_r) is not None
        if not has_rich_text and cell_type == 's' and shared_rich_text_indices and cached:
            if cached.isdecimal() and len(cached) <= 10:
                has_rich_text = int(cached) in shared_rich_text_indices

    with package.open(part) as source:
        events = ElementTree.iterparse(compat.GuardedXmlReader(source), events=('start', 'end'))
        _, root = next(events)
        stack = [root]
        namespace = root.tag.rpartition('}')[0] + '}' if '}' in root.tag else MAIN_NS
        (tag_merge_cell, tag_merge_cells, tag_row, tag_c, tag_f, tag_v, tag_is, tag_r, tag_cf,
         tag_dv, tag_tp, tag_af, tag_ps, tag_po, tag_hf, tag_dr, tag_ldr) = _build_tags(namespace)
        row_index = 0
        for event, node in events:
            tag = node.tag
            if event == 'start':
                stack.append(node)
                continue
            stack.pop()
            if tag == tag_row:
                row_ref = node.get('r', '')
                row_index = int(row_ref) if row_ref.isdecimal() else ranges.infer_worksheet_row(node, tag_c, row_index + 1)
                column_index = 0
                previous_address = None
                for cell in node.iterfind(tag_c):
                    coord = cell.get('r')
                    if coord:
                        coord = previous_address = coord.upper()
                    else:
                        if previous_address:
                            match = A1_CELL_RE.fullmatch(previous_address)
                            column_index = _col_index_from_letters(match[1]) if match else 0
                            previous_address = None
                        column_index += 1
                        coord = get_column_letter(column_index) + str(row_index)
                    inspect_cell(cell, coord)
            elif tag == tag_merge_cell and stack and stack[-1].tag == tag_merge_cells:
                ref = node.get('ref')
                if ref:
                    merged_count += 1
                    if len(merged_samples) < 20:
                        merged_samples.append(ref)
            elif tag in (tag_cf, compat.X14 + 'conditionalFormatting'):
                has_x14 |= tag != tag_cf
                cond_formats += 1
            elif tag in (tag_dv, compat.X14 + 'dataValidation'):
                has_x14 |= tag != tag_dv
                data_validations += 1
            elif tag == tag_tp:
                tables += 1
            elif tag == tag_af:
                auto_filter = True
            elif tag in (tag_ps, tag_po):
                has_page_setup = True
            elif tag == tag_hf and (len(node) > 0 or (node.text and node.text.strip())):
                has_page_setup = True
            elif tag in (tag_dr, tag_ldr):
                drawing_tags += 1
            # Detach completed rows and top-level elements to bound XML memory usage.
            if stack and (len(stack) == 1 or tag in (tag_row, tag_merge_cell)):
                stack[-1].remove(node)

    rels_info = _inspect_sheet_rels(package, part, by_lower=by_lower)
    objects = {
        'images': rels_info['images'],
        'charts': rels_info['charts'],
        'drawings': max(drawing_tags, rels_info['drawing_rel_count']),
        'comments': rels_info['has_comments'],
        'cond_formats': cond_formats,
        'data_validations': data_validations,
        'tables': tables,
        'auto_filter': auto_filter,
        'page_setup': has_page_setup,
        'rich_text': has_rich_text,
    }
    if has_x14:
        objects['x14_extensions'] = True
    if rels_info['images_incomplete']:
        objects['images_incomplete'] = True
    return {
        'merged_count': merged_count,
        'merged_ranges': merged_samples,
        'formula_count': formula_count,
        'formula_samples': xml_formula_samples,
        'cached_values': cached_values,
        'cached_error_count': cached_error_count,
        'cached_errors': cached_errors,
        'objects': objects,
    }


def _xml_parse_errors():
    errors = [ElementTree.ParseError, expat.ExpatError]
    try:
        from lxml.etree import XMLSyntaxError
        errors.append(XMLSyntaxError)
    except ImportError:
        pass
    return tuple(errors)


def _cell_text(value):
    if value is None:
        return ''
    # Array/data-table formulas can be objects in newer openpyxl releases.
    if not isinstance(value, str) and hasattr(value, 'ref'):
        label = 'Data table' if type(value).__name__ == 'DataTableFormula' else 'Array formula'
        value = getattr(value, 'text', None) or (label + ' ({})'.format(value.ref) if value.ref else label)
    return str(value)


def _single_line_cell_text(value):
    return _cell_text(value).replace('\r', '\\r').replace('\n', '\\n')


def _truncate_sample(text):
    return text if len(text) <= SAMPLE_LENGTH else text[:SAMPLE_LENGTH - 1] + '…'


def _sample(value):
    return _truncate_sample(_single_line_cell_text(value))


def _col_index_from_letters(col_letters):
    idx = 0
    for ch in col_letters.upper():
        idx = idx * 26 + (ord(ch) - ord('A') + 1)
    return idx


def _col_letters_from_index(col_idx):
    letters = []
    n = col_idx
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters.append(chr(ord('A') + rem))
    return ''.join(reversed(letters))


def _is_formula_cell(cell):
    """Detect formulas across openpyxl versions (<=3.1.2 keeps ReadOnlyCell.data_type as XML t)."""
    if cell.data_type == 'f':
        return True
    value = cell.value
    if not isinstance(value, str) and hasattr(value, 'ref'):
        return True
    return isinstance(value, str) and value.startswith('=') and cell.data_type not in ('s', 'inlineStr')


def _format_row_entry(row_number, present, max_cols):
    truncated_cols = max(0, present[-1].column - max_cols)
    values = [''] * min(max_cols, present[-1].column)
    truncated_cells = []
    for cell in present:
        if cell.column > max_cols:
            break
        text = _single_line_cell_text(cell.value)
        values[cell.column - 1] = _truncate_sample(text)
        if len(text) > SAMPLE_LENGTH:
            truncated_cells.append(cell.coordinate)
    row_entry = {'row_index': row_number, 'values': values}
    if truncated_cells:
        row_entry['truncated_cells'] = truncated_cells
    if truncated_cols:
        row_entry['truncated_cols'] = truncated_cols
    return row_entry


def _iter_sheet_cells(worksheet, **bounds):
    if isinstance(worksheet, _XlrdSheetAdapter):
        return worksheet.iter_rows(**bounds)
    return _load_ranges().iter_inspection_cells(worksheet, **bounds)


def _inspect_sheet_summary(ws, max_scan_rows):
    ws.reset_dimensions()
    last_row, last_col, scan_truncated = 0, 0, False
    preview = []
    for row_number, cells in enumerate(_iter_sheet_cells(ws, max_row=max_scan_rows + 1), 1):
        if row_number > max_scan_rows:
            scan_truncated = True
            break
        present = [cell for cell in cells if cell.value is not None and cell.value != '']
        if not present:
            continue
        if not preview:
            preview = [_sample(cell.value) for cell in present[:5]]
        last_row = row_number
        last_col = max(last_col, present[-1].column)
    return {
        'title': ws.title,
        'sheet_state': ws.sheet_state,
        'rows': last_row,
        'cols': last_col,
        'scan_truncated': scan_truncated,
        'preview': preview,
        'summary_only': True,
    }


def _select_header_candidate(candidates, single_column_header, last_col):
    qualifying = [
        (row_num, text_map)
        for row_num, text_map, present_count in candidates
        if len(text_map) >= 2 and len(text_map) * 2 >= present_count
    ]
    if qualifying:
        best_width = max(len(text_map) for _, text_map in qualifying)
        min_width = max(2, int(best_width * 0.6 + 0.999999))
        for row_num, text_map in qualifying:
            if len(text_map) >= min_width:
                return row_num, text_map
        return qualifying[0]
    if last_col == 1 and single_column_header is not None:
        row_num, header_text = single_column_header
        return row_num, {1: header_text}
    return None, {}


def _inspect_sheet(ws, rows, max_cols, max_scan_rows, get_column_letter, tail_rows_limit=DEFAULT_TAIL_ROWS):
    # Even plausible declarations (e.g. A1:B4) can omit valid cells.
    ws.reset_dimensions()
    auto_rows = rows is None
    sample_buffer_limit = SMALL_TABLE_MAX_ROWS if auto_rows else rows
    column_types = [Counter() for _ in range(max_cols)]
    distinct_values = [set() for _ in range(max_cols)]
    column_samples = [[] for _ in range(max_cols)]
    header_candidates = []
    single_column_header = None
    trailing_first_values = {}
    sample_rows, formula_samples = [], []
    tail_buffer = deque(maxlen=tail_rows_limit) if tail_rows_limit > 0 else None
    non_empty_row_count = 0
    last_row, last_col, scan_truncated = 0, 0, False
    for row_number, cells in enumerate(_iter_sheet_cells(ws, max_row=max_scan_rows + 1), 1):
        if row_number > max_scan_rows:
            scan_truncated = True
            break
        present = [cell for cell in cells if cell.value is not None and cell.value != '']
        if not present:
            continue
        non_empty_row_count += 1
        last_row = row_number
        last_col = max(last_col, present[-1].column)
        if len(header_candidates) < HEADER_CANDIDATE_SCAN_ROWS:
            text_cells = [cell for cell in present if cell.data_type in ('s', 'inlineStr')
                          and isinstance(cell.value, str) and cell.value.strip()]
            text_map = {cell.column: _sample(cell.value) for cell in text_cells}
            header_candidates.append((row_number, text_map, len(present)))
            if text_cells and len(present) == 1 and single_column_header is None:
                single_column_header = (row_number, _sample(text_cells[0].value))
        need_sample = len(sample_rows) < sample_buffer_limit
        if need_sample:
            sample_rows.append(_format_row_entry(row_number, present, max_cols))
        if tail_buffer is not None:
            tail_buffer.append((row_number, present))
        for cell in present:
            is_formula = _is_formula_cell(cell)
            cell_type = 'f' if is_formula else cell.data_type
            if is_formula and len(formula_samples) < 8:
                formula_samples.append({'cell': cell.coordinate, 'formula': _sample(cell.value)})
            if cell.column > max_cols:
                if cell.column not in trailing_first_values and len(trailing_first_values) < 50:
                    trailing_first_values[cell.column] = _sample(cell.value)
                continue
            index = cell.column - 1
            column_types[index][cell_type] += 1
            distinct = distinct_values[index]
            if len(distinct) <= DISTINCT_LIMIT:
                value = cell.value
                key = (cell_type, value if not hasattr(value, 'ref') else _sample(value))
                if key not in distinct:
                    distinct.add(key)
                    if len(column_samples[index]) < 5:
                        column_samples[index].append(_sample(value))

    if auto_rows:
        is_small_table = (
            not scan_truncated
            and last_row <= SMALL_TABLE_MAX_ROWS
            and last_row * max(last_col, 1) <= SMALL_TABLE_MAX_CELLS
        )
        if is_small_table:
            full_rows_shown = True
        else:
            sample_rows = sample_rows[:DEFAULT_ROWS]
            full_rows_shown = (not scan_truncated and len(sample_rows) >= non_empty_row_count)
    else:
        full_rows_shown = (not scan_truncated and len(sample_rows) >= non_empty_row_count)

    shown_indices = {r['row_index'] for r in sample_rows}
    tail_rows = [_format_row_entry(index, present, max_cols)
                 for index, present in (tail_buffer or []) if index not in shown_indices]
    truncated_cells = [cell for row in sample_rows + tail_rows for cell in row.pop('truncated_cells', [])]

    header_row, header = _select_header_candidate(header_candidates, single_column_header, last_col)
    next_text_map = {}
    if header_row is not None:
        for idx, (cand_row, _, _) in enumerate(header_candidates):
            if cand_row == header_row and idx + 1 < len(header_candidates):
                next_row, cand_next_map, cand_next_present = header_candidates[idx + 1]
                if next_row == header_row + 1 and len(cand_next_map) * 2 >= cand_next_present:
                    next_text_map = cand_next_map
                break
    columns = []
    for index in range(min(last_col, max_cols)):
        count = len(distinct_values[index])
        columns.append({
            'col': get_column_letter(index + 1),
            'header': header.get(index + 1) if header_row is not None else None,
            'non_empty': sum(column_types[index].values()),
            'types': dict(column_types[index]),
            'distinct_count': min(count, DISTINCT_LIMIT),
            'distinct_truncated': count > DISTINCT_LIMIT,
            'samples': column_samples[index],
        })
    trailing_header_indices = sorted(
        {c for c in header if c > max_cols}
        | {c for c in next_text_map if c > max_cols}
    )
    trailing_headers = [
        {'col': get_column_letter(col_idx), 'header': header.get(col_idx) or next_text_map[col_idx]}
        for col_idx in trailing_header_indices
    ]
    headered_trailing = set(trailing_header_indices)
    trailing_unlabeled_cols = [
        {'col': get_column_letter(col_idx), 'sample': trailing_first_values[col_idx]}
        for col_idx in sorted(trailing_first_values)
        if col_idx not in headered_trailing
    ]
    active_col_count = sum(1 for col in columns if col['non_empty'] >= 2)
    header_in_window = sum(1 for col_idx in header if col_idx <= max_cols)
    if active_col_count >= 4 and (header_row is None or header_in_window * 2 < active_col_count):
        layout = 'non_tabular'
    else:
        layout = 'tabular'
    data_rows = max(0, last_row - header_row) if (header_row is not None and layout == 'tabular') else None
    result = {
        'title': ws.title, 'sheet_state': ws.sheet_state, 'rows': last_row, 'cols': last_col,
        'scan_truncated': scan_truncated, 'columns_truncated': last_col > max_cols,
        'layout': layout, 'header_row': header_row, 'data_rows_below_header': data_rows,
        'columns': columns, 'trailing_headers': trailing_headers,
        'trailing_unlabeled_cols': trailing_unlabeled_cols,
        'full_rows_shown': full_rows_shown,
        'sample_rows': sample_rows, 'tail_rows': tail_rows,
        'formula_samples': formula_samples,
    }
    if truncated_cells:
        result.update(truncated_cells=truncated_cells, truncated_cells_action=TRUNCATED_CELLS_ACTION)
    return result


def _parse_range_spec(range_spec, column_index_from_string, grid):
    text = (range_spec or '').strip()
    if not text:
        raise ValueError('empty --range value')
    sheet_prefix = None
    if '!' in text:
        raw_sheet, text = text.rsplit('!', 1)
        raw_sheet = raw_sheet.strip()
        if len(raw_sheet) >= 2 and raw_sheet[0] == "'" and raw_sheet[-1] == "'":
            raw_sheet = raw_sheet[1:-1].replace("''", "'")
        sheet_prefix = raw_sheet
    parts = text.split(':')
    if len(parts) == 1:
        start_str = end_str = parts[0].strip()
    elif len(parts) == 2:
        start_str, end_str = parts[0].strip(), parts[1].strip()
    else:
        raise ValueError('invalid A1 range: {}'.format(range_spec))
    def endpoint(address):
        match = A1_CELL_RE.fullmatch(address)
        if not match:
            raise ValueError('invalid A1 range: {}'.format(range_spec))
        row = int(match.group(2))
        column = column_index_from_string(match.group(1).upper())
        if row < 1 or column < 1:
            raise ValueError('range indices must be >= 1: {}'.format(range_spec))
        if row > grid[0] or column > grid[1]:
            raise ValueError('range exceeds Excel bounds ({} rows, {} columns): {}'.format(*grid, range_spec))
        return row, column

    start_row, start_col = endpoint(start_str)
    end_row, end_col = endpoint(end_str)
    return sheet_prefix, min(start_row, end_row), max(start_row, end_row), min(start_col, end_col), max(start_col, end_col)


def _select_worksheets(workbook, sheet):
    if not workbook.worksheets:
        raise ValueError('workbook contains no worksheets')
    if sheet is None:
        return workbook.worksheets
    ws = workbook[sheet]
    if ws not in workbook.worksheets:
        raise ValueError('not a worksheet: {}'.format(sheet))
    return [ws]


def _inspect_range(workbook, sheet, range_spec, max_cols, get_column_letter, column_index_from_string, grid=XLSX_GRID):
    sheet_prefix, top, bottom, left, right = _parse_range_spec(range_spec, column_index_from_string, grid)
    if sheet is not None and sheet_prefix is not None and sheet != sheet_prefix:
        raise ValueError('--sheet ({}) conflicts with --range sheet ({})'.format(sheet, sheet_prefix))
    target_sheet = sheet if sheet is not None else sheet_prefix
    ws = _select_worksheets(workbook, target_sheet)[0]
    ws.reset_dimensions()
    last_row = min(bottom, top + MAX_RANGE_ROWS - 1)
    last_col = min(right, left + max_cols - 1)
    rows_out = []
    for row_idx, cells in enumerate(
        _iter_sheet_cells(ws, min_row=top, max_row=last_row, min_col=left, max_col=last_col), top
    ):
        vals = [_cell_text(cell.value) if cell.value is not None else '' for cell in cells]
        if any(v != '' for v in vals):
            rows_out.append({'row_index': row_idx, 'values': vals})
    eff_range = '{}{}:{}{}'.format(get_column_letter(left), top, get_column_letter(last_col), last_row)
    return {
        'mode': 'range',
        'sheet': ws.title,
        'requested_range': range_spec,
        'returned_range': eff_range,
        'start_col': get_column_letter(left),
        'end_col': get_column_letter(last_col),
        'truncated_rows': bottom > last_row,
        'truncated_cols': right - last_col,
        'rows': rows_out,
    }


def _search_worksheets(worksheets, query, max_cols, max_scan_rows, get_column_letter):
    needle = query.lower()
    matches = []
    total_matches = 0
    scan_truncated = False
    for ws in worksheets:
        ws.reset_dimensions()
        for row_number, cells in enumerate(_iter_sheet_cells(ws, max_row=max_scan_rows + 1), 1):
            if row_number > max_scan_rows:
                scan_truncated = True
                break
            present = [cell for cell in cells if cell.value is not None and cell.value != '']
            hit_cells = ['{}{}'.format(get_column_letter(cell.column), row_number) for cell in present
                         if needle in _cell_text(cell.value).lower()]
            if not hit_cells:
                continue
            total_matches += 1
            if len(matches) < MAX_SEARCH_MATCHES:
                entry = _format_row_entry(row_number, present, max_cols)
                entry['sheet'] = ws.title
                entry['matched_cells'] = hit_cells
                matches.append(entry)
    return {
        'mode': 'search',
        'query': query,
        'match_count': total_matches,
        'truncated': total_matches > MAX_SEARCH_MATCHES,
        'scan_truncated': scan_truncated,
        'matches': matches,
    }


def _read_magic(path, size=8):
    try:
        with Path(path).open('rb') as stream:
            return stream.read(size)
    except OSError:
        return b''


def _is_legacy_xls(path):
    file_path = Path(path)
    magic = _read_magic(file_path, len(OLE2_MAGIC))
    if magic == OLE2_MAGIC:
        return True
    if file_path.suffix.lower() in XLS_SUFFIXES:
        # Treat .xls as legacy unless its header is unambiguously a ZIP/OOXML archive.
        return not magic.startswith(ZIP_MAGIC)
    return False


def _import_xlrd():
    try:
        import xlrd
        return xlrd
    except ImportError:
        return None


class _XlrdCell(object):
    __slots__ = ('row', 'column', 'value', 'data_type', 'coordinate')

    def __init__(self, row, column, value, data_type, coordinate):
        self.row = row
        self.column = column
        self.value = value
        self.data_type = data_type
        self.coordinate = coordinate


def _classify_date_number_format(fmt_str):
    """Classify an Excel date/time number format as 'duration', 'date', 'time', or 'unknown'."""
    if not fmt_str or not isinstance(fmt_str, str):
        return 'unknown'
    # Strip quoted literals and escaped chars, then inspect the first (positive) format section.
    cleaned = re.sub(r'"[^"]*"', '', fmt_str)
    cleaned = re.sub(r'\\.', '', cleaned)
    section = cleaned.split(';', 1)[0]
    if DURATION_FORMAT_RE.search(section):
        return 'duration'
    body = re.sub(r'\[[^\]]*\]', '', section)
    if DATE_FORMAT_TOKEN_RE.search(body):
        return 'date'
    if TIME_FORMAT_TOKEN_RE.search(body):
        return 'time'
    return 'unknown'


class _XlrdSheetAdapter(object):
    """Read-only openpyxl-compatible worksheet adapter backed by an xlrd sheet."""

    def __init__(self, sheet, datemode, xlrd_mod, get_column_letter, book=None):
        self._sheet = sheet
        self._error_count = 0
        self._errors = []
        self._datemode = datemode
        self._xlrd = xlrd_mod
        self._get_column_letter = get_column_letter
        self._book = book
        self.title = sheet.name
        self.sheet_state = XLRD_VISIBILITY_MAP.get(getattr(sheet, 'visibility', 0), 'visible')

    def reset_dimensions(self):
        self._error_count = 0
        self._errors = []

    def _cell_date_format_kind(self, row_0based, col_0based):
        if self._book is None:
            return 'unknown'
        xf_list = getattr(self._book, 'xf_list', None)
        format_map = getattr(self._book, 'format_map', None)
        if not xf_list or not format_map:
            return 'unknown'
        cell_xf_index = getattr(self._sheet, 'cell_xf_index', None)
        if not callable(cell_xf_index):
            return 'unknown'
        try:
            xf_idx = cell_xf_index(row_0based, col_0based)
            if xf_idx is None or xf_idx < 0 or xf_idx >= len(xf_list):
                return 'unknown'
            fmt = format_map.get(xf_list[xf_idx].format_key)
            return _classify_date_number_format(getattr(fmt, 'format_str', None))
        except Exception:
            return 'unknown'

    def _date_value(self, row, column, value):
        if isinstance(value, (int, float)) and math.isfinite(value):
            kind = self._cell_date_format_kind(row - 1, column - 1)
            if kind == 'duration':
                return datetime.timedelta(days=value)
            if 0 <= value < 1 and (kind == 'time' or (kind == 'unknown' and self._datemode == 0)):
                return self._xlrd.xldate_as_datetime(value, self._datemode).time()
        return self._xlrd.xldate_as_datetime(value, self._datemode)

    def _convert_cell(self, row_1based, col_1based, ctype, raw_val):
        xlrd_mod = self._xlrd
        col_letter = self._get_column_letter(col_1based)
        coord = '{}{}'.format(col_letter, row_1based)
        if ctype in (xlrd_mod.XL_CELL_EMPTY, xlrd_mod.XL_CELL_BLANK):
            return _XlrdCell(row_1based, col_1based, None, 'n', coord)
        if ctype == xlrd_mod.XL_CELL_TEXT:
            return _XlrdCell(row_1based, col_1based, raw_val, 's', coord)
        if ctype == xlrd_mod.XL_CELL_NUMBER:
            val = raw_val
            if isinstance(val, float) and math.isfinite(val) and val.is_integer():
                val = int(val)
            return _XlrdCell(row_1based, col_1based, val, 'n', coord)
        if ctype == xlrd_mod.XL_CELL_DATE:
            try:
                val = self._date_value(row_1based, col_1based, raw_val)
            except Exception:
                val = raw_val
            return _XlrdCell(row_1based, col_1based, val, 'd', coord)
        if ctype == xlrd_mod.XL_CELL_BOOLEAN:
            return _XlrdCell(row_1based, col_1based, bool(raw_val), 'b', coord)
        if ctype == xlrd_mod.XL_CELL_ERROR:
            err_map = getattr(xlrd_mod, 'error_text_from_code', {}) or {}
            err_text = err_map.get(raw_val, '#ERROR')
            return _XlrdCell(row_1based, col_1based, err_text, 'e', coord)
        return _XlrdCell(row_1based, col_1based, raw_val, 's', coord)

    def iter_rows(self, min_row=1, max_row=None, min_col=1, max_col=None):
        nrows = int(getattr(self._sheet, 'nrows', 0) or 0)
        ncols = int(getattr(self._sheet, 'ncols', 0) or 0)
        if nrows <= 0:
            return
        if max_col is None and ncols <= 0:
            return
        r_start = max(1, min_row or 1)
        r_end = nrows if max_row is None else min(nrows, max_row)
        c_start = max(1, min_col or 1)
        c_end = ncols if max_col is None else max_col
        if r_start > r_end or c_start > c_end:
            return
        for r_idx in range(r_start - 1, r_end):
            row_cells = []
            for c_idx in range(c_start - 1, c_end):
                if c_idx < ncols:
                    ctype = self._sheet.cell_type(r_idx, c_idx)
                    if max_col is None and ctype in (self._xlrd.XL_CELL_EMPTY, self._xlrd.XL_CELL_BLANK):
                        continue
                    raw_val = self._sheet.cell_value(r_idx, c_idx)
                    cell = self._convert_cell(r_idx + 1, c_idx + 1, ctype, raw_val)
                    row_cells.append(cell)
                    # Unbounded-column scans request one extra row to detect truncation.
                    if cell.data_type == 'e' and max_col is None and (max_row is None or r_idx + 1 < max_row):
                        self._error_count += 1
                        if len(self._errors) < 10:
                            self._errors.append({'cell': cell.coordinate, 'error': _sample(cell.value),
                                                 'has_formula': None})
                else:
                    col_letter = self._get_column_letter(c_idx + 1)
                    row_cells.append(_XlrdCell(r_idx + 1, c_idx + 1, None, 'n', '{}{}'.format(col_letter, r_idx + 1)))
            yield tuple(row_cells)

    def metadata_info(self):
        raw_merged = getattr(self._sheet, 'merged_cells', None) or []
        merged_ranges = []
        for rlo, rhi, clo, chi in raw_merged[:20]:
            if rhi > rlo and chi > clo:
                merged_ranges.append('{}{}:{}{}'.format(
                    self._get_column_letter(clo + 1), rlo + 1,
                    self._get_column_letter(chi), rhi,
                ))
        objects = {
            'images': 0,
            'charts': 0,
            'drawings': 0,
            'comments': bool(getattr(self._sheet, 'cell_note_map', None)),
            'cond_formats': 0,
            'data_validations': 0,
            'tables': 0,
            'auto_filter': False,
            'page_setup': False,
            'rich_text': bool(getattr(self._sheet, 'rich_text_runlist_map', None)),
        }
        return {
            'merged_count': len(raw_merged),
            'merged_ranges': merged_ranges,
            'formula_count': None,
            'cached_error_count': self._error_count,
            'cached_errors': self._errors,
            'objects': objects,
        }


class _XlrdWorkbookAdapter(object):
    """Read-only openpyxl-compatible workbook adapter backed by xlrd."""

    def __init__(self, book, xlrd_mod, get_column_letter):
        self._book = book
        self.worksheets = [
            _XlrdSheetAdapter(book.sheet_by_index(idx), book.datemode, xlrd_mod, get_column_letter, book=book)
            for idx in range(book.nsheets)
        ]
        self._by_name = {ws.title: ws for ws in self.worksheets}

    def __getitem__(self, name):
        if name not in self._by_name:
            raise KeyError("Worksheet {} does not exist.".format(name))
        return self._by_name[name]

    def close(self):
        release = getattr(self._book, 'release_resources', None)
        if callable(release):
            release()


def _open_xls_workbook(path, xlrd_mod, get_column_letter):
    """Open legacy .xls with xlrd, falling back to formatting_info=False when BIFF formatting is unsupported."""
    formatting_fallback = False
    try:
        book = xlrd_mod.open_workbook(str(path), formatting_info=True)
    except NotImplementedError:
        formatting_fallback = True
        book = xlrd_mod.open_workbook(str(path), formatting_info=False)
    return _XlrdWorkbookAdapter(book, xlrd_mod, get_column_letter), formatting_fallback


def _inspect_xls_workbook(
    path,
    xlrd_mod,
    get_column_letter,
    column_index_from_string,
    sheet=None,
    rows=None,
    max_cols=DEFAULT_MAX_COLS,
    max_scan_rows=50000,
    all_sheets=False,
    tail_rows=DEFAULT_TAIL_ROWS,
    cell_range=None,
    search=None,
):
    warnings = [XLS_CACHED_VALUES_WARNING]
    suffix = Path(path).suffix.lower()
    if suffix in XLSX_SUFFIXES:
        warnings = ['File has {} extension but OLE2 legacy .xls signature; inspected via xlrd.'.format(suffix)] + warnings
    try:
        workbook, formatting_fallback = _open_xls_workbook(path, xlrd_mod, get_column_letter)
    except Exception as exc:
        raise ValueError(str(exc) or type(exc).__name__) from exc
    if formatting_fallback:
        warnings.append('Opened .xls without BIFF formatting_info (merged_ranges/comments/rich_text unavailable).')
    try:
        if cell_range is not None:
            out = _inspect_range(workbook, sheet, cell_range, max_cols, get_column_letter, column_index_from_string, BIFF8_GRID)
            out['warnings'] = warnings
            return out
        worksheets = _select_worksheets(workbook, sheet)
        if search is not None:
            out = _search_worksheets(worksheets, search, max_cols, max_scan_rows, get_column_letter)
            out['warnings'] = warnings
            return out
        catalog_only = (
            sheet is None
            and not all_sheets
            and len(workbook.worksheets) > CATALOG_SHEET_THRESHOLD
        )
        results = []
        for ws in worksheets:
            if catalog_only:
                result = _inspect_sheet_summary(ws, max_scan_rows)
            else:
                result = _inspect_sheet(
                    ws, rows, max_cols, max_scan_rows, get_column_letter, tail_rows_limit=tail_rows
                )
            meta = ws.metadata_info()
            if catalog_only:
                del meta['merged_ranges'], meta['cached_errors']
            result.update(meta)
            results.append(result)
        if catalog_only:
            out = {'catalog_only': True, 'sheet_count': len(results), 'sheets': results}
        else:
            out = {'sheets': results}
        out['warnings'] = warnings
        return out
    except KeyError:
        raise
    except Exception as exc:
        raise ValueError(str(exc) or type(exc).__name__) from exc
    finally:
        workbook.close()


def _inspect_xls_catalog(path, xlrd_mod, get_column_letter, max_scan_rows):
    """Inspect a legacy .xls workbook in lightweight per-sheet catalog mode for directory scanning."""
    workbook, formatting_fallback = _open_xls_workbook(path, xlrd_mod, get_column_letter)
    warnings = [XLS_CACHED_VALUES_WARNING]
    if formatting_fallback:
        warnings.append('Opened .xls without BIFF formatting_info (merged_ranges/comments/rich_text unavailable).')
    try:
        sheets = []
        for ws in workbook.worksheets:
            summary = _inspect_sheet_summary(ws, max_scan_rows)
            meta = ws.metadata_info()
            summary['merged_count'] = meta['merged_count']
            summary['formula_count'] = meta['formula_count']
            summary['cached_error_count'] = meta['cached_error_count']
            summary['objects'] = meta['objects']
            sheets.append(summary)
        return sheets, warnings
    finally:
        workbook.close()


def _strip_xml_part_refs(raw, drop_lower, is_content_types=False, rel_base=None):
    """Remove Relationship or Override elements pointing at dropped ZIP parts (handles both /> and </Tag>)."""
    try:
        root = compat._parse_xml(raw)
    except ElementTree.ParseError:
        if is_content_types:
            for dp in drop_lower:
                pat = re.escape(('/' + dp).encode('ascii'))
                raw = re.sub(
                    br'<Override[^>]*PartName="' + pat + br'"[^>]*(?:/>|>\s*</Override>)',
                    b'',
                    raw,
                    flags=re.IGNORECASE | re.DOTALL,
                )
        else:
            for dp in drop_lower:
                base_name = posixpath.basename(dp)
                pat = re.escape(base_name.encode('ascii'))
                raw = re.sub(
                    br'<Relationship[^>]*Target="[^"]*' + pat + br'"[^>]*(?:/>|>\s*</Relationship>)',
                    b'',
                    raw,
                    flags=re.IGNORECASE | re.DOTALL,
                )
        return raw

    removed = False
    for child in list(root):
        local = child.tag.split('}', 1)[-1]
        if is_content_types and local == 'Override':
            part_name = (child.attrib.get('PartName') or '').lstrip('/').lower()
            if part_name in drop_lower:
                root.remove(child)
                removed = True
        elif not is_content_types and local == 'Relationship':
            target = (child.attrib.get('Target') or '').strip()
            if not target:
                continue
            resolved = _resolve_rel_target(rel_base, target).lower() if rel_base else target.lstrip('/').lower()
            if resolved in drop_lower:
                root.remove(child)
                removed = True
    if not removed:
        return raw
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ElementTree.tostring(root, encoding='utf-8')


def _rewrite_strict_ooxml_namespaces(raw):
    """Patch only declared namespace values; leave text, attributes and prefix bindings intact."""
    original = raw
    if raw.startswith((BOM_UTF16_LE, BOM_UTF16_BE, b'<\x00', b'\x00<')):
        encoding = 'utf-16' if raw.startswith((BOM_UTF16_LE, BOM_UTF16_BE)) else (
            'utf-16-le' if raw.startswith(b'<\x00') else 'utf-16-be')
        text = raw.decode(encoding)
        raw = _XML_DECL_ENCODING.sub(r'\1"UTF-8"', text, count=1).encode('utf-8')
    if STRICT_OOXML_PREFIX not in raw:
        return original, False
    parser = expat.ParserCreate(namespace_separator='}')
    edits = []

    def namespace(prefix, uri):
        mapped = _STRICT_NAMESPACES.get(uri)
        if mapped is None:
            return
        key = ('xmlns:' + prefix).encode('utf-8') if prefix else b'xmlns'
        start_tag = _XML_TAG_NAME.match(raw, parser.CurrentByteIndex)
        if start_tag is None:
            raise NamespaceNormalizationError('Cannot locate namespace declaration: {}'.format(uri))
        offset = start_tag.end()
        while True:
            attr = _XML_ATTRIBUTE.match(raw, offset)
            if not attr:
                raise NamespaceNormalizationError('Cannot locate namespace attribute: {}'.format(key))
            if attr.group(1) == key:
                edits.append((attr.start(2) + 1, attr.end(2) - 1, mapped))
                break
            offset = attr.end()

    def reject_doctype(*args):
        raise ValueError('XLSX XML must not contain a DTD')

    parser.StartNamespaceDeclHandler = namespace
    parser.StartDoctypeDeclHandler = reject_doctype
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as exc:
        raise NamespaceNormalizationError('Cannot normalize Strict OOXML: {}'.format(exc)) from exc
    if not edits:
        return original, False
    chunks = []
    offset = 0
    for start, end, value in sorted(edits):
        chunks.extend((raw[offset:start], value))
        offset = end
    chunks.append(raw[offset:])
    return b''.join(chunks), True


def _rels_owner_part(rels_member_norm):
    """Map 'xl/_rels/workbook.xml.rels' -> 'xl/workbook.xml' (or '' for '_rels/.rels')."""
    if rels_member_norm.lower() == '_rels/.rels':
        return ''
    directory, filename = posixpath.split(rels_member_norm)
    parent_dir, rels_dir = posixpath.split(directory)
    if rels_dir.lower() != '_rels' or not filename.lower().endswith('.rels'):
        return ''
    owner_name = filename[:-5]
    return posixpath.join(parent_dir, owner_name) if parent_dir else owner_name


def _normalize_rels_targets(raw, rels_member_norm, by_lower):
    """Normalize Strict OOXML Relationship Type URIs and internal Target separators/casing."""
    try:
        root = compat._parse_xml(raw)
    except ElementTree.ParseError:
        return raw, False
    owner_part = _rels_owner_part(rels_member_norm)
    owner_dir = posixpath.dirname(owner_part)
    strict_rel_prefix = 'http://purl.oclc.org/ooxml/officeDocument/relationships/'
    changed = False
    for child in root:
        if child.tag.rsplit('}', 1)[-1] != 'Relationship':
            continue
        rel_type = child.attrib.get('Type') or ''
        if rel_type.startswith(strict_rel_prefix):
            child.attrib['Type'] = REL_NS[1:-1] + '/' + rel_type[len(strict_rel_prefix):]
            changed = True
        if (child.attrib.get('TargetMode') or '').strip().lower() == 'external':
            continue
        target = (child.attrib.get('Target') or '').strip()
        if not target:
            continue
        norm_target = target.replace('\\', '/')
        if norm_target != target:
            changed = True
        resolved = _resolve_rel_target(owner_part, norm_target) if owner_part else posixpath.normpath(norm_target.lstrip('/'))
        actual = by_lower.get(resolved.lower())
        if actual:
            actual_norm = compat._normalize_ooxml_path(actual)
            if norm_target.startswith('/'):
                rewritten = '/' + actual_norm
            elif owner_dir:
                rewritten = posixpath.relpath(actual_norm, owner_dir)
            else:
                rewritten = actual_norm
            if rewritten != target:
                child.attrib['Target'] = rewritten
                changed = True
        elif norm_target != target:
            child.attrib['Target'] = norm_target
    if not changed:
        return raw, False
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ElementTree.tostring(root, encoding='utf-8'), True


def _sanitize_xlsx_for_readonly(path, drop_parts, normalize_ooxml=False):
    """Build a read-only sanitized copy in a temp file, optionally normalizing Strict OOXML and path casing."""
    drop_lower = set(p.lstrip('/').lower() for p in drop_parts)
    dropped = []
    normalized = False
    spooled = tempfile.TemporaryFile()
    try:
        with _open_checked_zip(path) as source, ZipFile(spooled, 'w') as target:
            by_lower = _zip_lower_map(source) if normalize_ooxml else {}
            for member in source.infolist():
                if member.is_dir():
                    continue
                member_norm = compat._normalize_ooxml_path(member.filename)
                member_lower = member_norm.lower()
                if member_lower in drop_lower:
                    dropped.append(member.filename)
                    continue
                if member_lower.endswith('.rels') or member_lower == '[content_types].xml':
                    raw = source.read(member.filename)
                else:
                    with source.open(member) as stream:
                        raw = b''.join(iter(stream.read, b''))
                out_name = member.filename
                if normalize_ooxml:
                    out_name = member_norm
                    normalized |= member_norm != member.filename
                    if member_lower.endswith(('.xml', '.rels')):
                        raw, ns_changed = _rewrite_strict_ooxml_namespaces(raw)
                        normalized |= ns_changed
                    if member_lower.endswith('.rels'):
                        raw, rel_changed = _normalize_rels_targets(raw, member_norm, by_lower)
                        normalized |= rel_changed
                if drop_lower and member_lower in ('_rels/.rels', 'xl/_rels/workbook.xml.rels', '[content_types].xml'):
                    raw = _strip_xml_part_refs(raw, drop_lower, is_content_types=member_lower == '[content_types].xml',
                                               rel_base='xl/workbook.xml' if member_lower.startswith('xl/') else None)
                target.writestr(out_name if normalize_ooxml else member, raw)
        spooled.seek(0)
        return spooled, sorted(dropped), normalized
    except Exception:
        spooled.close()
        raise


def _missing_ooxml_sheets(wb, expected_parts):
    if not expected_parts:
        return []
    loaded_titles = {ws.title for ws in wb.worksheets}
    return [name for name in expected_parts if name not in loaded_titles]


def _strict_worksheets(package, parts):
    is_strict_sheet_part = compat.is_strict_sheet_part
    return {title: compat._normalize_ooxml_path(member) for title, member in parts.items()
            if is_strict_sheet_part(package, title, member, 'worksheet')}


def _load_readonly_with_fallback(path, parse_errors):
    """Open workbook read-only; recover Strict OOXML / non-standard paths or malformed optional XML, and reject silent sheet drops."""
    load_range_workbook = _load_ranges().load_range_workbook

    file_path = Path(path)
    try:
        with _open_checked_zip(file_path) as pkg:
            expected_parts = _worksheet_parts(pkg)
            strict_sheets = _strict_worksheets(pkg, expected_parts)
    except parse_errors as exc:
        raise ValueError(str(exc)) from exc
    direct_stream = None
    extra_warnings = []
    target = path
    if file_path.suffix.lower() in XLS_SUFFIXES and _read_magic(file_path, len(ZIP_MAGIC)).startswith(ZIP_MAGIC):
        direct_stream = file_path.open('rb')
        target = direct_stream
        extra_warnings.append('File has .xls extension but ZIP/OOXML signature; inspected as .xlsx.')

    orig_exc = None
    missing = []
    try:
        wb = load_range_workbook(target, data_only=False, track_rich_text=True, inspection=True)
        missing = _missing_ooxml_sheets(wb, expected_parts)
        if not missing and not strict_sheets:
            return wb, direct_stream, extra_warnings
        wb.close()
        if direct_stream is not None:
            direct_stream.close()
            direct_stream = None
    except (BadZipFile, RuntimeError) as exc:
        if direct_stream is not None:
            direct_stream.close()
        raise ValueError(str(exc)) from exc
    except parse_errors as exc:
        if direct_stream is not None:
            direct_stream.close()
            direct_stream = None
        if isinstance(exc, compat.CompatibilityError):
            raise
        if isinstance(exc.__cause__, compat.CompatibilityError):
            raise exc.__cause__ from None
        orig_exc = exc
    except Exception:
        if direct_stream is not None:
            direct_stream.close()
        raise

    properties = ('docProps/core.xml', 'docProps/app.xml')
    styles = ('xl/styles.xml',)
    drop_options = ((), properties, styles, properties + styles)
    normalize_options = (True,) if strict_sheets or missing else (False, True)
    fallback_plans = (
        (drop_parts, normalize) for drop_parts in drop_options for normalize in normalize_options
        if drop_parts or normalize
    )
    normalization_error = None
    for drop_parts, normalize_ooxml in fallback_plans:
        spooled = None
        wb = None
        try:
            spooled, dropped, normalized = _sanitize_xlsx_for_readonly(
                path, drop_parts, normalize_ooxml=normalize_ooxml
            )
            if strict_sheets:
                with ZipFile(spooled) as archive:
                    if _strict_worksheets(archive, strict_sheets):
                        raise NamespaceNormalizationError('Could not normalize Strict OOXML worksheet namespace')
            if not normalized and (normalize_ooxml or not dropped):
                spooled.close()
                continue
            wb = load_range_workbook(spooled, data_only=False, track_rich_text=True, inspection=True)
            still_missing = _missing_ooxml_sheets(wb, expected_parts)
            if still_missing:
                missing = still_missing
                wb.close()
                spooled.close()
                continue
            warnings = list(extra_warnings)
            if normalized:
                warnings.append('Normalized Strict OOXML / non-standard package paths for read-only inspection (source file untouched).')
            if dropped:
                style_loss = any(part.replace('\\', '/').lstrip('/').lower() == styles[0] for part in dropped)
                affected = 'xl/styles.xml' if style_loss else 'document properties'
                warning = 'Skipped malformed {} ({}) for read-only inspection (source file untouched).'.format(
                    affected, ', '.join(dropped))
                if style_loss:
                    warning += ' Date/number-format style inference is omitted; date cells may appear as Excel serial numbers.'
                warnings.append(warning)
            return wb, spooled, warnings
        except NamespaceNormalizationError as exc:
            normalization_error = exc
            if spooled is not None:
                spooled.close()
        except Exception:
            if wb is not None:
                try:
                    wb.close()
                except Exception:
                    pass
            if spooled is not None:
                spooled.close()

    if normalization_error is not None:
        raise normalization_error
    if missing:
        raise ValueError(
            'openpyxl omitted worksheet(s) declared in OOXML package: {}'.format(', '.join(missing))
        )
    if strict_sheets and orig_exc is None:
        raise NamespaceNormalizationError('Could not normalize Strict OOXML worksheet(s)')
    raise ValueError(str(orig_exc)) from orig_exc


def _parse_errors():
    from openpyxl.formula.tokenizer import TokenizerError
    from openpyxl.formula.translate import TranslatorError
    from openpyxl.utils.exceptions import InvalidFileException

    return (
        BadZipFile, LargeZipFile, struct.error,
        InvalidFileException, TokenizerError, TranslatorError,
        TypeError,
        ValueError,
        KeyError,
        IndexError,
        AttributeError,
        OverflowError,
        EOFError,
        RuntimeError,
        UnicodeError,
        zlib.error,
    ) + _xml_parse_errors()


def _path_identities(path):
    raw = str(path)
    full_real = os.path.realpath(raw)
    ids = set((full_real,))
    parent, name = os.path.split(raw)
    if name and name not in ('.', '..'):
        parent_real = os.path.realpath(parent or '.')
        entry_loc = os.path.join(parent_real, name)
        ids.add(entry_loc)
    else:
        entry_loc = full_real
    return ids, full_real, entry_loc


def _validate_output_path(output_path, protected_paths):
    raw = str(output_path or '')
    if not raw.strip():
        raise ValueError('--output path must not be empty')
    if raw.endswith(os.sep) or (os.altsep and raw.endswith(os.altsep)):
        raise ValueError('--output must be a file path, not a directory: {}'.format(output_path))
    _, name = os.path.split(raw)
    if name in ('', '.', '..'):
        raise ValueError('--output must be a file path, not a directory: {}'.format(output_path))
    out_ids, out_real, out_entry = _path_identities(raw)
    if os.path.isdir(out_real) or os.path.isdir(out_entry):
        raise ValueError('--output must be a file path, not a directory: {}'.format(output_path))
    for prot in protected_paths:
        prot_ids, prot_real, _ = _path_identities(prot)
        if out_ids & prot_ids:
            raise ValueError('--output cannot overwrite inspected input path: {}'.format(output_path))
        if os.path.exists(out_real) and os.path.exists(prot_real):
            try:
                if os.path.samefile(out_real, prot_real):
                    raise ValueError('--output cannot overwrite inspected input path: {}'.format(output_path))
            except OSError:
                pass
    return Path(out_entry)


def inspect_workbook(
    path,
    sheet=None,
    rows=None,
    max_cols=DEFAULT_MAX_COLS,
    max_scan_rows=50000,
    all_sheets=False,
    tail_rows=DEFAULT_TAIL_ROWS,
    cell_range=None,
    search=None,
):
    """Return one-based used bounds, XML objects/formulas/errors, and capped profiles or drill-downs."""
    if (rows is not None and rows < 0) or max_cols < 1 or max_scan_rows < 1 or tail_rows < 0:
        raise ValueError('rows/tail-rows must be non-negative and max-cols/max-scan-rows must be positive')
    if sheet is not None and (not isinstance(sheet, str) or not sheet.strip()):
        raise ValueError('--sheet must be a non-empty string')
    if cell_range is not None and (not isinstance(cell_range, str) or not cell_range.strip()):
        raise ValueError('--range must be a non-empty string')
    if search is not None and (not isinstance(search, str) or not search.strip()):
        raise ValueError('--search must be a non-empty string')
    if cell_range is not None and search is not None:
        raise ValueError('use either --range or --search in one invocation, not both')
    if sheet is not None and all_sheets:
        raise ValueError('use either --sheet or --all-sheets')
    if not Path(path).exists():
        raise FileNotFoundError('file not found: {}'.format(path))
    if _is_legacy_xls(path):
        xlrd_mod = _import_xlrd()
        if xlrd_mod is None:
            raise ValueError(
                'legacy .xls inspection requires xlrd (not installed); '
                'install xlrd (python3 -m pip install xlrd) or convert with excel_lo_convert.py'
            )
        return _inspect_xls_workbook(
            path,
            xlrd_mod,
            _col_letters_from_index,
            _col_index_from_letters,
            sheet=sheet,
            rows=rows,
            max_cols=max_cols,
            max_scan_rows=max_scan_rows,
            all_sheets=all_sheets,
            tail_rows=tail_rows,
            cell_range=cell_range,
            search=search,
        )
    from openpyxl.utils import column_index_from_string, get_column_letter
    parse_errors = _parse_errors()
    workbook, spooled_stream, warnings = _load_readonly_with_fallback(path, parse_errors)
    try:
        if cell_range is not None:
            out = _inspect_range(workbook, sheet, cell_range, max_cols, get_column_letter, column_index_from_string)
            if warnings:
                out['warnings'] = warnings
            return out
        worksheets = _select_worksheets(workbook, sheet)
        if search is not None:
            out = _search_worksheets(worksheets, search, max_cols, max_scan_rows, get_column_letter)
            if warnings:
                out['warnings'] = warnings
            return out
        catalog_only = (
            sheet is None
            and not all_sheets
            and len(workbook.worksheets) > CATALOG_SHEET_THRESHOLD
        )
        with _open_checked_zip(path) as package:
            by_lower = _zip_lower_map(package)
            parts = _worksheet_parts(package)
            results = []
            for ws in worksheets:
                if ws.title not in parts:
                    raise ValueError('not a worksheet: {}'.format(ws.title))
                xml_info = _inspect_sheet_xml(
                    package, parts[ws.title], shared_rich_text_indices=workbook._shared_rich_text_indices,
                    by_lower=by_lower,
                )
                if catalog_only:
                    result = _inspect_sheet_summary(ws, max_scan_rows)
                    result['merged_count'] = xml_info['merged_count']
                    result['formula_count'] = xml_info['formula_count']
                    result['cached_error_count'] = xml_info['cached_error_count']
                    result['objects'] = xml_info['objects']
                else:
                    result = _inspect_sheet(
                        ws, rows, max_cols, max_scan_rows, get_column_letter, tail_rows_limit=tail_rows
                    )
                    result['merged_count'] = xml_info['merged_count']
                    result['merged_ranges'] = xml_info['merged_ranges']
                    result['formula_count'] = xml_info['formula_count']
                    result['cached_error_count'] = xml_info['cached_error_count']
                    result['cached_errors'] = xml_info['cached_errors']
                    result['objects'] = xml_info['objects']
                    opx_by_cell = {s['cell']: s for s in result['formula_samples']}
                    merged_samples = []
                    seen_cells = set()
                    for xml_sample in xml_info['formula_samples']:
                        cell_ref = xml_sample['cell']
                        if cell_ref in seen_cells:
                            continue
                        seen_cells.add(cell_ref)
                        if (cell_ref in opx_by_cell and
                                opx_by_cell[cell_ref]['formula'] not in ('Data table', 'Array formula')):
                            merged_samples.append(dict(opx_by_cell[cell_ref]))
                        else:
                            merged_samples.append(dict(xml_sample))
                    for opx_sample in result['formula_samples']:
                        if len(merged_samples) >= 8:
                            break
                        if opx_sample['cell'] not in seen_cells:
                            seen_cells.add(opx_sample['cell'])
                            merged_samples.append(dict(opx_sample))
                    cached_map = xml_info['cached_values']
                    for sample in merged_samples:
                        if sample['cell'] in cached_map:
                            sample['cached_value'] = cached_map[sample['cell']]
                    result['formula_samples'] = merged_samples[:8]
                results.append(result)
        if catalog_only:
            out = {'catalog_only': True, 'sheet_count': len(results), 'sheets': results}
        else:
            out = {'sheets': results}
        if warnings:
            out['warnings'] = warnings
        return out
    except parse_errors as exc:
        raise ValueError(str(exc)) from exc
    finally:
        workbook.close()
        if spooled_stream is not None:
            spooled_stream.close()


def _inspect_workbook_catalog(path, parse_errors, max_scan_rows):
    """Inspect a workbook in lightweight per-sheet catalog mode for directory scanning."""
    workbook, spooled_stream, warnings = _load_readonly_with_fallback(path, parse_errors)
    try:
        with _open_checked_zip(path) as package:
            by_lower = _zip_lower_map(package)
            parts = _worksheet_parts(package)
            sheets = []
            for ws in workbook.worksheets:
                if ws.title not in parts:
                    raise ValueError('not a worksheet: {}'.format(ws.title))
                xml_info = _inspect_sheet_xml(
                    package, parts[ws.title], shared_rich_text_indices=workbook._shared_rich_text_indices,
                    by_lower=by_lower,
                )
                summary = _inspect_sheet_summary(ws, max_scan_rows)
                summary['merged_count'] = xml_info['merged_count']
                summary['formula_count'] = xml_info['formula_count']
                summary['cached_error_count'] = xml_info['cached_error_count']
                summary['objects'] = xml_info['objects']
                sheets.append(summary)
        return sheets, warnings
    except parse_errors as exc:
        raise ValueError(str(exc)) from exc
    finally:
        workbook.close()
        if spooled_stream is not None:
            spooled_stream.close()


def inspect_directory(directory, max_scan_rows=50000):
    """Scan all immediate entries in a directory and return explicit ok/skipped/failed inventory + xlsx summaries."""
    if max_scan_rows < 1:
        raise ValueError('max-scan-rows must be positive')
    if isinstance(directory, str) and not directory.strip():
        raise ValueError('--dir path must not be empty')
    dir_path = Path(directory)
    if not dir_path.exists():
        raise ValueError('directory not found: {}'.format(directory))
    if not dir_path.is_dir():
        raise ValueError('not a directory: {}'.format(directory))

    xlrd_mod = _import_xlrd()
    raw_entries = sorted(dir_path.iterdir(), key=lambda p: (p.name.lower(), p.name))
    files = []
    counts = {'ok': 0, 'skipped': 0, 'failed': 0}

    for entry in raw_entries:
        name = entry.name
        base_record = {'name': name, 'path': str(entry)}
        try:
            if entry.is_symlink() and not entry.exists():
                base_record.update({
                    'status': 'failed',
                    'kind': 'broken_symlink',
                    'error': 'broken symlink or unreadable entry',
                })
                counts['failed'] += 1
                files.append(base_record)
                continue
            if entry.is_dir():
                base_record.update({
                    'status': 'skipped',
                    'kind': 'directory',
                    'reason': 'subdirectory (non-recursive scan)',
                })
                counts['skipped'] += 1
                files.append(base_record)
                continue
            stat = entry.stat()
            base_record['size_bytes'] = stat.st_size
        except OSError as exc:
            base_record.update({
                'status': 'failed',
                'kind': 'unreadable',
                'error': _sample(str(exc)),
            })
            counts['failed'] += 1
            files.append(base_record)
            continue

        if name.startswith('.') or name.startswith('~$'):
            base_record.update({
                'status': 'skipped',
                'kind': 'hidden_or_lock',
                'reason': 'hidden or temporary lock file',
            })
            counts['skipped'] += 1
            files.append(base_record)
            continue

        suffix = entry.suffix.lower()
        is_xls_entry = (suffix in XLS_SUFFIXES and _is_legacy_xls(entry)) or (
            suffix in XLSX_SUFFIXES and _is_legacy_xls(entry)
        )
        if is_xls_entry:
            if xlrd_mod is None:
                reason = (
                    'legacy .xls (OLE2 binary) requires xlrd (not installed); use xlrd or excel_lo_convert.py'
                    if suffix in XLSX_SUFFIXES
                    else 'legacy .xls requires xlrd (not installed); use xlrd or excel_lo_convert.py'
                )
                base_record.update({
                    'status': 'skipped',
                    'kind': 'legacy_xls',
                    'reason': reason,
                })
                counts['skipped'] += 1
                files.append(base_record)
                continue
            try:
                sheets, warnings = _inspect_xls_catalog(entry, xlrd_mod, _col_letters_from_index, max_scan_rows)
                if suffix in XLSX_SUFFIXES:
                    warnings = ['File has {} extension but OLE2 legacy .xls signature; inspected via xlrd.'.format(suffix)] + warnings
                base_record.update({
                    'status': 'ok',
                    'kind': 'xls',
                    'sheet_count': len(sheets),
                    'sheets': sheets,
                    'warnings': warnings,
                })
                counts['ok'] += 1
            except Exception as exc:
                err_msg = str(exc) or type(exc).__name__
                if not err_msg.startswith(type(exc).__name__):
                    err_msg = '{}: {}'.format(type(exc).__name__, err_msg)
                base_record.update({
                    'status': 'failed',
                    'kind': 'xls',
                    'error': err_msg[:240],
                })
                counts['failed'] += 1
            files.append(base_record)
            continue

        if suffix in XLSX_SUFFIXES or (suffix in XLS_SUFFIXES and not _is_legacy_xls(entry)):
            try:
                sheets, warnings = _inspect_workbook_catalog(entry, _parse_errors(), max_scan_rows)
                base_record.update({
                    'status': 'ok',
                    'kind': 'xlsx',
                    'sheet_count': len(sheets),
                    'sheets': sheets,
                })
                if warnings:
                    base_record['warnings'] = warnings
                counts['ok'] += 1
            except Exception as exc:
                err_msg = str(exc) or type(exc).__name__
                if not err_msg.startswith(type(exc).__name__):
                    err_msg = '{}: {}'.format(type(exc).__name__, err_msg)
                base_record.update({
                    'status': 'failed',
                    'kind': 'xlsx',
                    'error': err_msg[:240],
                })
                counts['failed'] += 1
            files.append(base_record)
            continue

        if suffix in DELIMITED_SUFFIXES:
            base_record.update({
                'status': 'skipped',
                'kind': 'delimited_text',
                'reason': 'delimited text; use pandas.read_csv',
            })
            counts['skipped'] += 1
        else:
            ext_label = suffix if suffix else 'no extension'
            base_record.update({
                'status': 'skipped',
                'kind': 'other',
                'reason': 'non-xlsx file ({})'.format(ext_label),
            })
            counts['skipped'] += 1
        files.append(base_record)

    return {
        'mode': 'directory',
        'directory': str(dir_path),
        'total_entries': len(files),
        'counts': counts,
        'files': files,
    }


def _write_json_atomic(payload, output_path):
    """Write lossless JSON payload atomically to output_path."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    fd, tmp_name = tempfile.mkstemp(prefix='.excel-inspect-', suffix='.tmp', dir=str(target.parent))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(serialized)
        os.replace(tmp_name, str(target))
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return str(target)


def _offload_json_temp(payload):
    """Persist full lossless JSON payload to a private (0600) temp file when stdout is capped."""
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp_name = None
    try:
        fd, tmp_name = tempfile.mkstemp(prefix='ei-', suffix='.json')
        try:
            os.chmod(tmp_name, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(serialized)
        return tmp_name, None
    except Exception as exc:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        return None, str(exc)


def _format_size(size_bytes):
    if size_bytes is None:
        return '-'
    if size_bytes < 1024:
        return '{}B'.format(size_bytes)
    if size_bytes < 1024 * 1024:
        return '{:.1f}KB'.format(size_bytes / 1024.0)
    return '{:.1f}MB'.format(size_bytes / (1024.0 * 1024.0))


def _directory_sheet_line(sheet, detail_level):
    note = ' (scan truncated)' if sheet.get('scan_truncated') else ''
    if detail_level == 0:
        extra = []
        if sheet.get('merged_count'):
            extra.append('{} merged'.format(sheet['merged_count']))
        if sheet.get('formula_count'):
            extra.append('{} formulas'.format(sheet['formula_count']))
        if sheet.get('cached_error_count'):
            extra.append('{} cached errors'.format(sheet['cached_error_count']))
        obj_txt = _format_objects_summary(sheet.get('objects'))
        if obj_txt:
            extra.append(obj_txt)
        extra_str = ', ' + ', '.join(extra) if extra else ''
        preview = ' | preview: {}'.format(' | '.join(sheet['preview'])) if sheet.get('preview') else ''
        return '  * {} [{}]: {} rows × {} cols{}{}{}'.format(
            sheet['title'], sheet['sheet_state'], sheet['rows'], sheet['cols'], note, extra_str, preview
        )
    return '  * {} [{}]: {}x{}{}'.format(sheet['title'], sheet['sheet_state'], sheet['rows'], sheet['cols'], note)


def _append_directory_workbook(lines, entry, size_txt, detail_level):
    sheet_count = entry.get('sheet_count', 0)
    warn_tag = ' [warning]' if entry.get('warnings') else ''
    if detail_level >= 2:
        brief_sheets = ', '.join(
            '{} {}x{}{}'.format(
                s['title'], s['rows'], s['cols'], ' (scan truncated)' if s.get('scan_truncated') else ''
            )
            for s in entry.get('sheets', [])[:4]
        )
        if sheet_count > 4:
            brief_sheets += ', +{} more'.format(sheet_count - 4)
        lines.append('- {} ({}) [ok]{}: {} sheet(s) [{}]'.format(
            entry['name'], size_txt, warn_tag, sheet_count, brief_sheets
        ))
    else:
        lines.append('- {} ({}) [ok]{}: {} sheet(s)'.format(
            entry['name'], size_txt, warn_tag, sheet_count
        ))
        if detail_level == 0:
            for w in entry.get('warnings', []):
                lines.append('  Warning: {}'.format(w))
        for sheet in entry.get('sheets', []):
            lines.append(_directory_sheet_line(sheet, detail_level))


def _format_dir_text(data, detail_level=0, output_path=None, truncated=False, max_files=None, scan_note=''):
    counts = data['counts']
    lines = [
        'Directory: {} ({} entries: {} ok, {} skipped, {} failed)'.format(
            data['directory'], data['total_entries'], counts['ok'], counts['skipped'], counts['failed']
        )
    ]
    if output_path:
        if truncated:
            lines.append('Stdout truncated to budget{}; full lossless JSON: {}'.format(scan_note, output_path))
        else:
            lines.append('Full JSON written to: {}'.format(output_path))
    elif truncated:
        lines.append('Stdout truncated to budget (pass --output <path> for full lossless JSON).')

    files = data['files']
    shown_files = files if max_files is None else files[:max_files]
    for entry in shown_files:
        size_txt = _format_size(entry.get('size_bytes')) if 'size_bytes' in entry else 'dir'
        status = entry['status']
        if status == 'ok':
            _append_directory_workbook(lines, entry, size_txt, detail_level)
        elif status == 'skipped':
            lines.append('- {} ({}) [skipped]: {}'.format(entry['name'], size_txt, entry.get('reason', '')))
        else:
            lines.append('- {} ({}) [failed]: {}'.format(entry['name'], size_txt, entry.get('error', '')))

    omitted = len(files) - len(shown_files)
    if omitted > 0:
        hint = ' in {}'.format(output_path) if output_path else ''
        lines.append('... (+{} more entries{})'.format(omitted, hint))
    return '\n'.join(lines)


def _dump(obj):
    return dumps_stdout_json(obj, separators=(',', ':'))


def _stream_safe_text(text, stream=None):
    target = sys.stdout if stream is None else stream
    encoding = getattr(target, 'encoding', None)
    if not isinstance(encoding, str) or not encoding:
        return text
    return text.encode(encoding, errors='backslashreplace').decode(encoding)


def _render_directory_bounded(data, as_json, max_stdout_chars, output_path=None):
    """Render directory output strictly within max_stdout_chars (including trailing newline), offloading lossless JSON."""
    # Reserve 1 character for the trailing newline emitted by print().
    budget = max_stdout_chars - 1
    any_dir_scan_truncated = any(
        sheet.get('scan_truncated') for entry in data['files'] for sheet in entry.get('sheets', [])
    )
    scan_note = '; scan truncated' if any_dir_scan_truncated else ''

    def _prepare_offload():
        if output_path:
            return output_path, False
        saved, err = _offload_json_temp(data)
        if not saved:
            raise ValueError(
                'stdout exceeds --max-stdout-chars ({}) and failed to offload full lossless JSON ({}); '
                'pass a writable --output path'.format(max_stdout_chars, err or 'unknown error')
            )
        return saved, True

    def _fail_budget_too_small(saved_path, created_temp):
        if created_temp and saved_path:
            try:
                os.unlink(saved_path)
            except OSError:
                pass
        raise ValueError(
            'stdout budget ({}) is too small to include intact output_path ({} chars); '
            'increase --max-stdout-chars or pass a shorter --output path'.format(
                max_stdout_chars, len(saved_path or '')
            )
        )

    if as_json:
        full_obj = dict(data)
        if output_path:
            full_obj['output_path'] = output_path
        full_text = _dump(full_obj)
        if len(full_text) <= budget:
            return full_text

        saved_path, created_temp = _prepare_offload()

        def _make_envelope(files_list, files_omitted=0, include_dir=True):
            env = {
                'mode': 'directory',
                'total_entries': data['total_entries'],
                'counts': data['counts'],
                'stdout_truncated': True,
                'output_path': saved_path,
            }
            if any_dir_scan_truncated:
                env['scan_truncated'] = True
            if include_dir:
                env['directory'] = data['directory']
            if files_list is not None:
                env['files'] = files_list
                env['files_shown'] = len(files_list)
                if files_omitted:
                    env['files_omitted'] = files_omitted
            return env

        # Level 1: compact per-sheet summaries
        compact_files = []
        for f in data['files']:
            item = {'name': f['name'], 'status': f['status'], 'kind': f['kind']}
            if 'size_bytes' in f:
                item['size_bytes'] = f['size_bytes']
            if f['status'] == 'ok':
                item['sheet_count'] = f.get('sheet_count', 0)
                item['sheets'] = [
                    {
                        'title': s['title'],
                        'rows': s['rows'],
                        'cols': s['cols'],
                        'scan_truncated': bool(s.get('scan_truncated')),
                    }
                    for s in f.get('sheets', [])
                ]
                if f.get('warnings'):
                    item['warning_count'] = len(f['warnings'])
            elif f['status'] == 'skipped':
                item['reason'] = f.get('reason', '')
            else:
                item['error'] = _sample(f.get('error', ''))
            compact_files.append(item)
        cand = _dump(_make_envelope(compact_files))
        if len(cand) <= budget:
            return cand

        # Level 2: file manifest without per-sheet arrays
        manifest_files = []
        for f in data['files']:
            item = {'name': f['name'], 'status': f['status'], 'kind': f['kind']}
            if f['status'] == 'ok':
                item['sheet_count'] = f.get('sheet_count', 0)
                if any(s.get('scan_truncated') for s in f.get('sheets', [])):
                    item['scan_truncated'] = True
            elif f['status'] == 'skipped':
                item['reason'] = f.get('reason', '')
            else:
                item['error'] = _sample(f.get('error', ''))
            manifest_files.append(item)
        cand = _dump(_make_envelope(manifest_files))
        if len(cand) <= budget:
            return cand

        # Level 3: binary search prefix of manifest_files that fits
        lo, hi = 0, len(manifest_files)
        best = None
        while lo <= hi:
            mid = (lo + hi) // 2
            attempt = _dump(_make_envelope(manifest_files[:mid], files_omitted=len(manifest_files) - mid))
            if len(attempt) <= budget:
                best = attempt
                lo = mid + 1
            else:
                hi = mid - 1
        if best is not None:
            return best

        # Level 4: minimal valid JSON envelope that ALWAYS preserves intact output_path
        for include_dir in (True, False):
            attempt = _dump(_make_envelope(None, include_dir=include_dir))
            if len(attempt) <= budget:
                return attempt
        ultra = {
            'mode': 'directory',
            'counts': data['counts'],
            'stdout_truncated': True,
            'output_path': saved_path,
        }
        if any_dir_scan_truncated:
            ultra['scan_truncated'] = True
        attempt = _dump(ultra)
        if len(attempt) <= budget:
            return attempt
        if any_dir_scan_truncated:
            ultra.pop('counts')
            attempt = _dump(ultra)
            if len(attempt) <= budget:
                return attempt
        _fail_budget_too_small(saved_path, created_temp)

    # Text mode
    full_text = _stream_safe_text(_format_dir_text(data, detail_level=0, output_path=output_path, truncated=False))
    if len(full_text) <= budget:
        return full_text

    saved_path, created_temp = _prepare_offload()

    for level in (1, 2):
        cand = _stream_safe_text(_format_dir_text(
            data, detail_level=level, output_path=saved_path, truncated=True, scan_note=scan_note
        ))
        if len(cand) <= budget:
            return cand

    # Binary search max_files at detail_level=2
    total = len(data['files'])
    lo, hi = 0, total
    best = None
    while lo <= hi:
        mid = (lo + hi) // 2
        cand = _stream_safe_text(_format_dir_text(
            data, detail_level=2, output_path=saved_path, truncated=True, max_files=mid, scan_note=scan_note
        ))
        if len(cand) <= budget:
            best = cand
            lo = mid + 1
        else:
            hi = mid - 1
    if best is not None:
        return best

    # Compact text fallbacks that ALWAYS preserve intact output_path (never slice path)
    counts = data['counts']
    for fallback in (
        'Directory: {} entries ({} ok, {} skipped, {} failed); truncated{}. JSON: {}'.format(
            data['total_entries'], counts['ok'], counts['skipped'], counts['failed'], scan_note, saved_path
        ),
        'Truncated ({} ok,{} skip,{} fail{}) JSON: {}'.format(
            counts['ok'], counts['skipped'], counts['failed'], scan_note, saved_path),
        'Truncated{}. JSON: {}'.format(scan_note, saved_path),
    ):
        fallback = _stream_safe_text(fallback)
        if len(fallback) <= budget:
            return fallback
    _fail_budget_too_small(saved_path, created_temp)


def _format_objects_summary(objects):
    if not objects:
        return ''
    parts = []
    for key in ('images', 'charts', 'drawings', 'cond_formats', 'data_validations', 'tables'):
        val = objects.get(key)
        if val:
            parts.append('{}={}'.format(key, val))
    for key in ('comments', 'auto_filter', 'page_setup', 'rich_text', 'x14_extensions', 'images_incomplete'):
        if objects.get(key):
            parts.append('{}=yes'.format(key))
    return ', '.join(parts)


def _truncated_cells_note(sheet):
    cells = sheet.get('truncated_cells')
    if not cells:
        return ''
    refs = ', '.join(cells[:10])
    if len(cells) > 10:
        refs += ', +{} more (see JSON)'.format(len(cells) - 10)
    return 'Cell text truncated in row previews: {}. {}'.format(refs, sheet['truncated_cells_action'])


def to_text(data):
    if data.get('mode') == 'directory':
        return _format_dir_text(data, detail_level=0)
    prefix = ['Warning: {}'.format(w) for w in data.get('warnings', [])]
    if data.get('mode') == 'range':
        lines = prefix + ['## {} [range {}]'.format(data['sheet'], data['returned_range'])]
        if data.get('truncated_rows'):
            lines.append('Rows truncated: showing first {} rows'.format(MAX_RANGE_ROWS))
        if data.get('truncated_cols'):
            lines.append('Columns truncated: +{} cols omitted'.format(data['truncated_cols']))
        if not data['rows']:
            lines.append('(no non-empty cells in range)')
        start_col_idx = _col_index_from_letters(data['start_col']) if data.get('start_col') else 1
        truncated_cells = []
        for row in data['rows']:
            rendered_vals = []
            for offset, raw_val in enumerate(row['values']):
                single_line = _single_line_cell_text(raw_val)
                if len(single_line) > SAMPLE_LENGTH:
                    truncated_cells.append('{}{}'.format(_col_letters_from_index(start_col_idx + offset), row['row_index']))
                rendered_vals.append(_truncate_sample(single_line))
            lines.append('Row {}: {}'.format(row['row_index'], ' | '.join(rendered_vals)))
        if truncated_cells:
            shown_refs = ', '.join(truncated_cells[:10])
            if len(truncated_cells) > 10:
                shown_refs += ', +{} more'.format(len(truncated_cells) - 10)
            lines.append(
                'Cell text truncated in preview ({} cell(s) > {} chars: {}; pass --json or --output <path> for full values)'.format(
                    len(truncated_cells), SAMPLE_LENGTH, shown_refs
                )
            )
        return '\n'.join(lines)

    if data.get('mode') == 'search':
        notes = []
        if data.get('truncated'):
            notes.append('showing first {}'.format(MAX_SEARCH_MATCHES))
        if data.get('scan_truncated'):
            notes.append('scan truncated')
        note = ' ({})'.format('; '.join(notes)) if notes else ''
        lines = prefix + ['Search "{}" -> {} matching row(s){}'.format(data['query'], data['match_count'], note)]
        clipped = []
        for row in data['matches']:
            clipped.extend('{}!{}'.format(row['sheet'], cell) for cell in row.get('truncated_cells', []))
            row_text = ' | '.join(row['values'])
            if row.get('truncated_cols'):
                row_text += ' | ... (+{} cols truncated)'.format(row['truncated_cols'])
            hits = row['matched_cells']
            coords = ','.join(hits[:10])
            if len(hits) > 10:
                coords += ', +{} more'.format(len(hits) - 10)
            lines.append('[{}] Row {} ({}): {}'.format(row['sheet'], row['row_index'], coords, row_text))
        if clipped:
            lines.append(_truncated_cells_note(dict(truncated_cells=clipped,
                                                    truncated_cells_action=TRUNCATED_CELLS_ACTION)))
        return '\n'.join(lines)

    if data.get('catalog_only'):
        lines = prefix + [
            'Workbook catalog ({} sheets; pass --sheet "<name>" to inspect a specific worksheet in detail, or --all-sheets for all):'.format(
                len(data['sheets'])
            )
        ]
        for sheet in data['sheets']:
            note = ' (scan truncated)' if sheet['scan_truncated'] else ''
            extra = []
            if sheet.get('formula_count'):
                extra.append('{} formulas'.format(sheet['formula_count']))
            if sheet.get('cached_error_count'):
                extra.append('{} cached errors'.format(sheet['cached_error_count']))
            obj_txt = _format_objects_summary(sheet.get('objects'))
            if obj_txt:
                extra.append(obj_txt)
            extra_str = ', ' + ', '.join(extra) if extra else ''
            preview = ' | preview: {}'.format(' | '.join(sheet['preview'])) if sheet.get('preview') else ''
            lines.append('- {} [{}]: {} rows × {} columns{}, {} merged{}{}'.format(
                sheet['title'], sheet['sheet_state'], sheet['rows'], sheet['cols'], note,
                sheet['merged_count'], extra_str, preview))
        return '\n'.join(lines)

    lines = list(prefix)
    for sheet in data['sheets']:
        note = ' (scan truncated)' if sheet['scan_truncated'] else ''
        header_desc = str(sheet['header_row']) if sheet['header_row'] else 'unknown'
        if sheet.get('data_rows_below_header') is not None:
            header_desc += ' ({} rows below header)'.format(sheet['data_rows_below_header'])
        lines.extend([
            "## {} [{}]".format(sheet['title'], sheet['sheet_state']),
            "Used bounds: {} rows × {} columns{}".format(sheet['rows'], sheet['cols'], note),
            "Header row: {}".format(header_desc),
            "Merged ranges ({}): {}".format(sheet['merged_count'], ', '.join(sheet['merged_ranges']) or 'none'),
        ])
        if sheet.get('formula_count') or sheet.get('cached_error_count'):
            err_count = sheet.get('cached_error_count', 0)
            err_samples = ', '.join(
                '{}={}'.format(e['cell'], e['error']) for e in sheet.get('cached_errors', [])[:5]
            )
            err_suffix = '; cached errors ({}): {}'.format(err_count, err_samples) if err_count else ''
            fcount = sheet.get('formula_count')
            fcount_str = 'unknown (.xls)' if fcount is None else str(fcount)
            lines.append('Formulas: {}{}'.format(fcount_str, err_suffix))
        obj_txt = _format_objects_summary(sheet.get('objects'))
        if obj_txt:
            lines.append('Objects: {}'.format(obj_txt))
        if sheet.get('layout') == 'non_tabular':
            lines.append(
                'Layout: non-tabular / multi-block (column counts omitted; read full grid rows directly instead of using column non-empty counts)'
            )
            non_empty_cols = [col['col'] for col in sheet['columns'] if col['non_empty'] > 0]
            lines.append('Non-empty columns: {}'.format(', '.join(non_empty_cols) or 'none'))
        else:
            for column in sheet['columns']:
                types = ', '.join('{}={}'.format(kind, count) for kind, count in column['types'].items())
                distinct = str(column['distinct_count']) + ('+' if column['distinct_truncated'] else '')
                display_samples = column['samples']
                if column['header'] and len(display_samples) > 1 and display_samples[0] == column['header']:
                    display_samples = display_samples[1:]
                lines.append("- {} {}: {} non-empty, {} distinct [{}] {}".format(
                    column['col'], column['header'] or '', column['non_empty'], distinct, types,
                    ' | '.join(display_samples)))
        if sheet.get('columns_truncated'):
            parts = []
            tail = ', '.join('{} {}'.format(item['col'], item['header']) for item in sheet.get('trailing_headers', []))
            if tail:
                parts.append('trailing headers: {}'.format(tail))
            unlabeled = ', '.join(
                '{} ({})'.format(item['col'], item['sample'])
                for item in sheet.get('trailing_unlabeled_cols', [])[:10]
            )
            if unlabeled:
                parts.append('unlabeled trailing cols: {}'.format(unlabeled))
            suffix = '; ' + '; '.join(parts) if parts else ''
            lines.append("Columns truncated: showing first {} of {} columns (--max-cols {} for all){}".format(
                len(sheet['columns']), sheet['cols'], sheet['cols'], suffix))
        truncation_note = _truncated_cells_note(sheet)
        if truncation_note:
            lines.append(truncation_note)
        for row in sheet['sample_rows']:
            row_text = ' | '.join(row['values'])
            if row.get('truncated_cols'):
                row_text += ' | ... (+{} cols truncated)'.format(row['truncated_cols'])
            lines.append("Row {}: {}".format(row['row_index'], row_text))
        if sheet.get('tail_rows'):
            lines.append('Tail rows:')
            for row in sheet['tail_rows']:
                row_text = ' | '.join(row['values'])
                if row.get('truncated_cols'):
                    row_text += ' | ... (+{} cols truncated)'.format(row['truncated_cols'])
                lines.append("Row {}: {}".format(row['row_index'], row_text))
        for formula in sheet['formula_samples']:
            cached_str = ' [cached: {}]'.format(formula['cached_value']) if 'cached_value' in formula else ''
            lines.append("{}: {}{}".format(formula['cell'], formula['formula'], cached_str))
        lines.append('')
    return '\n'.join(lines).rstrip()


def _workbook_summary(data, mode, saved_path, sheets, any_scan_truncated):
    summary = {'mode': mode, 'stdout_truncated': True, 'output_path': saved_path}
    if mode == 'range':
        summary.update({
            'sheet': data.get('sheet'),
            'returned_range': data.get('returned_range'),
            'row_count': len(data.get('rows', [])),
        })
    elif mode == 'search':
        summary.update({
            'query': data.get('query'),
            'match_count': data.get('match_count', 0),
            'scan_truncated': bool(data.get('scan_truncated')),
        })
    else:
        summary['sheet_count'] = len(sheets)
        if any_scan_truncated:
            summary['scan_truncated'] = True
        summary['sheets'] = [
            {
                'title': s.get('title'),
                'rows': s.get('rows'),
                'cols': s.get('cols'),
                'scan_truncated': bool(s.get('scan_truncated')),
                'formula_count': s.get('formula_count'),
                'cached_error_count': s.get('cached_error_count'),
                **{key: s[key] for key in ('truncated_cells', 'truncated_cells_action') if key in s},
            }
            for s in sheets
        ]
    return summary


def _render_workbook_bounded(data, as_json, max_stdout_chars, output_path=None):
    """Render single-workbook output within max_stdout_chars, offloading the complete inspection result if needed."""
    budget = max_stdout_chars - 1
    sheets = data.get('sheets', [])
    any_scan_truncated = bool(data.get('scan_truncated')) or any(sheet.get('scan_truncated') for sheet in sheets)

    def _prepare_offload():
        if output_path:
            return output_path, False
        saved, err = _offload_json_temp(data)
        if not saved:
            raise ValueError(
                'stdout exceeds --max-stdout-chars ({}) and failed to offload full inspection JSON ({}); '
                'pass a writable --output path'.format(max_stdout_chars, err or 'unknown error')
            )
        return saved, True

    def _fail_budget_too_small(saved_path, created_temp):
        if created_temp and saved_path:
            try:
                os.unlink(saved_path)
            except OSError:
                pass
        raise ValueError(
            'stdout budget ({}) is too small to include intact output_path ({} chars); '
            'increase --max-stdout-chars or pass a shorter --output path'.format(
                max_stdout_chars, len(saved_path or '')
            )
        )

    if as_json:
        full_obj = dict(data)
        if output_path:
            full_obj['output_path'] = output_path
        full_text = _dump(full_obj)
        if len(full_text) <= budget:
            return full_text

        saved_path, created_temp = _prepare_offload()
        mode = data.get('mode', 'workbook')
        summary = _workbook_summary(data, mode, saved_path, sheets, any_scan_truncated)
        cand = _dump(summary)
        if len(cand) <= budget:
            return cand
        minimal = {'mode': mode, 'stdout_truncated': True, 'output_path': saved_path}
        if 'sheets' in data:
            minimal['sheet_count'] = len(sheets)
        if any_scan_truncated:
            minimal['scan_truncated'] = True
        cand = _dump(minimal)
        if len(cand) <= budget:
            return cand
        if 'sheet_count' in minimal:
            minimal.pop('sheet_count')
            cand = _dump(minimal)
            if len(cand) <= budget:
                return cand
        _fail_budget_too_small(saved_path, created_temp)

    full_text = _stream_safe_text(to_text(data))
    if len(full_text) <= budget:
        return full_text

    saved_path, created_temp = _prepare_offload()
    scan_note = '; scan truncated' if any_scan_truncated else ''
    header = _stream_safe_text('Stdout truncated to budget ({} chars{}); full inspection JSON: {}'.format(
        max_stdout_chars, scan_note, saved_path
    ))
    if len(header) > budget:
        compact_header = _stream_safe_text('Truncated{}. JSON: {}'.format(scan_note, saved_path))
        if len(compact_header) <= budget:
            return compact_header
        _fail_budget_too_small(saved_path, created_temp)

    def _fit_line_excerpt(text_body, max_len):
        if max_len <= 10:
            return ''
        kept = []
        used = 0
        for line in text_body.splitlines():
            add_len = len(line) + (1 if kept else 0)
            if used + add_len + 4 > max_len:
                break
            kept.append(line)
            used += add_len
        return ('\n'.join(kept) + '\n...') if kept else ''

    if not data.get('mode') and 'sheets' in data:
        summary_lines = [header, 'Workbook summary ({} sheet(s)):'.format(len(sheets))]
        for s in sheets:
            extra = []
            if s.get('formula_count'):
                extra.append('{} formulas'.format(s['formula_count']))
            if s.get('cached_error_count'):
                extra.append('{} cached errors'.format(s['cached_error_count']))
            note = ' (scan truncated)' if s.get('scan_truncated') else ''
            suffix = ' ({})'.format(', '.join(extra)) if extra else ''
            summary_lines.append('- {} [{}]: {} rows × {} cols{}{}'.format(
                s.get('title'), s.get('sheet_state', 'visible'), s.get('rows'), s.get('cols'), note, suffix
            ))
            truncation_note = _truncated_cells_note(s)
            if truncation_note:
                summary_lines.append('  ' + truncation_note)
        summary_text = _stream_safe_text('\n'.join(summary_lines))
        if len(summary_text) > budget:
            return header
        excerpt = _fit_line_excerpt(full_text, budget - len(summary_text) - 2)
        return summary_text + '\n\n' + excerpt if excerpt else summary_text

    remaining = budget - len(header) - 1
    excerpt = _fit_line_excerpt(full_text, remaining)
    if excerpt:
        combined = header + '\n' + excerpt
        if len(combined) <= budget:
            return combined
    return header


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', help='Path to .xlsx/.xls file or directory')
    parser.add_argument(
        '--dir',
        dest='directory',
        help='Inspect all files in a directory (explicit ok/skipped/failed inventory + per-.xlsx/.xls summary)',
    )
    parser.add_argument('--sheet', help='Worksheet name (single-workbook mode)')
    parser.add_argument(
        '--rows',
        type=int,
        default=None,
        help='Head row previews (default: all non-empty rows for tables <=60 rows & <=1000 cells, else 8)',
    )
    parser.add_argument(
        '--tail-rows',
        type=int,
        default=None,
        help='Number of trailing non-empty rows to include for medium/large sheets (default: 5)',
    )
    parser.add_argument('--max-cols', type=int)
    parser.add_argument('--max-scan-rows', type=int, default=50000)
    parser.add_argument(
        '--all-sheets',
        action='store_true',
        help='Inspect every sheet in detail even when a workbook has more than {} sheets'.format(
            CATALOG_SHEET_THRESHOLD
        ),
    )
    parser.add_argument('--range', dest='cell_range', help='Drill-down A1 range (e.g. A1:K40 or Sheet1!A1:K40)')
    parser.add_argument('--search', help='Case-insensitive substring search across cell values/formulas')
    parser.add_argument(
        '--max-stdout-chars',
        type=int,
        default=DEFAULT_MAX_STDOUT_CHARS,
        help='Hard stdout character cap (default: {}; min: {})'.format(
            DEFAULT_MAX_STDOUT_CHARS, MIN_MAX_STDOUT_CHARS
        ),
    )
    parser.add_argument('--output', help='Write full inspection JSON, including preview limits, to path (atomic write)')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        if args.path is not None and args.directory is not None:
            raise ValueError('provide either positional path or --dir, not both')
        if args.path is None and args.directory is None:
            raise ValueError('provide a path to an .xlsx/.xls file or --dir <directory>')
        if args.directory is not None and not args.directory.strip():
            raise ValueError('--dir path must not be empty')
        if args.path is not None and not args.path.strip():
            raise ValueError('positional path must not be empty')
        if args.max_stdout_chars < MIN_MAX_STDOUT_CHARS:
            raise ValueError('--max-stdout-chars must be >= {}'.format(MIN_MAX_STDOUT_CHARS))

        target_dir = args.directory
        if target_dir is None and Path(args.path).is_dir():
            target_dir = args.path

        if target_dir is not None:
            if args.sheet is not None or args.cell_range is not None or args.search is not None or args.all_sheets:
                raise ValueError('--sheet, --range, --search, and --all-sheets are only valid for single-workbook inspection')
            if any(value is not None for value in (args.rows, args.tail_rows, args.max_cols)):
                raise ValueError('--rows, --tail-rows and --max-cols are only valid for single-workbook inspection')
            dir_path = Path(target_dir)
            if not dir_path.exists():
                raise ValueError('directory not found: {}'.format(target_dir))
            if not dir_path.is_dir():
                raise ValueError('not a directory: {}'.format(target_dir))
            validated_output = (
                _validate_output_path(args.output, [dir_path] + list(dir_path.iterdir()))
                if args.output is not None else None
            )
            data = inspect_directory(target_dir, max_scan_rows=args.max_scan_rows)
            render = _render_directory_bounded
        else:
            validated_output = _validate_output_path(args.output, [args.path]) if args.output is not None else None
            data = inspect_workbook(
                args.path,
                sheet=args.sheet,
                rows=args.rows,
                max_cols=DEFAULT_MAX_COLS if args.max_cols is None else args.max_cols,
                max_scan_rows=args.max_scan_rows,
                all_sheets=args.all_sheets,
                tail_rows=DEFAULT_TAIL_ROWS if args.tail_rows is None else args.tail_rows,
                cell_range=args.cell_range,
                search=args.search,
            )
            render = _render_workbook_bounded
        saved_output = str(validated_output) if validated_output is not None else None
        rendered = render(data, as_json=args.json, max_stdout_chars=args.max_stdout_chars, output_path=saved_output)
        if validated_output is not None:
            _write_json_atomic(data, validated_output)
    except ModuleNotFoundError as exc:
        message = '[excel_inspect] 本机 Python 缺少模块 {}'.format(exc.name)
        if exc.name == 'openpyxl':
            message += '，请在同一环境运行 python3 -m pip install openpyxl 后重试。'
        print(_stream_safe_text(message, sys.stderr), file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, LargeZipFile, struct.error) as exc:
        print(_stream_safe_text('[excel_inspect] {}'.format(exc), sys.stderr), file=sys.stderr)
        return 1
    print(rendered)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
