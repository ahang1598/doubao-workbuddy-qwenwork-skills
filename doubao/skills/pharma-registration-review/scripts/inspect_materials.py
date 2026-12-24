#!/usr/bin/env python3
"""Index local review materials without claiming semantic or visual verification."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from _source_index_base import inspect as inspect_basic, unique_object, reject_constant

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def xml(z, name):
    info = z.getinfo(name)
    if info.file_size > 16 * 1024 * 1024:
        raise ValueError('XML part exceeds 16 MiB; use a suitable bounded reader: ' + name)
    return ET.fromstring(z.read(name))


def word_text(node):
    if node.tag in {W + 'del', W + 'moveFrom'}:
        return ''
    if node.tag == W + 't':
        return node.text or ''
    if node.tag == W + 'tab':
        return '\t'
    if node.tag in {W + 'br', W + 'cr'}:
        return '\n'
    return ''.join(word_text(child) for child in node)


def word_blocks(node, locator):
    result = []
    for index, child in enumerate(node, 1):
        loc = locator + '/' + child.tag.split('}')[-1] + '[' + str(index) + ']'
        if child.tag in {W + 'del', W + 'moveFrom'}:
            continue
        if child.tag == W + 'p':
            result.append({'locator': loc, 'kind': 'paragraph', 'text': word_text(child)})
        elif child.tag == W + 'tbl':
            rows = []
            for ri, row in enumerate(child.findall(W + 'tr'), 1):
                cells = []
                for ci, cell in enumerate(row.findall(W + 'tc'), 1):
                    span = cell.find(W + 'tcPr/' + W + 'gridSpan')
                    merged = cell.find(W + 'tcPr/' + W + 'vMerge')
                    cells.append({'cell': ci, 'grid_span': span.get(W + 'val') if span is not None else '1',
                                  'vertical_merge': merged.get(W + 'val', 'continue') if merged is not None else None,
                                  'blocks': word_blocks(cell, loc + '/row[%d]/cell[%d]' % (ri, ci))})
                rows.append({'row': ri, 'cells': cells})
            result.append({'locator': loc, 'kind': 'table', 'rows': rows})
        elif child.tag not in {W + 'sectPr', W + 'tcPr'}:
            result.extend(word_blocks(child, loc))
    return result


def inspect_docx(path):
    parts = []
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        targets = [n for n in names if re.fullmatch(r'word/(document|header\d+|footer\d+|footnotes|endnotes|comments)\.xml', n)]
        if 'word/document.xml' not in targets:
            raise ValueError('DOCX has no word/document.xml')
        features = {'drawings': 0, 'legacy_pictures': 0, 'symbols': 0, 'equations': 0,
                    'insertions': 0, 'deletions': 0, 'fields': 0, 'alternate_content': 0,
                    'moves_from': 0, 'moves_to': 0, 'embedded_content': 0}
        feature_tags = {W + 'drawing': 'drawings', W + 'pict': 'legacy_pictures', W + 'sym': 'symbols',
                        W + 'ins': 'insertions', W + 'del': 'deletions', W + 'fldChar': 'fields',
                        W + 'moveFrom': 'moves_from', W + 'moveTo': 'moves_to', W + 'altChunk': 'embedded_content'}
        for name in sorted(targets):
            root = xml(z, name)
            for node in root.iter():
                key = feature_tags.get(node.tag)
                if key:
                    features[key] += 1
                if node.tag.endswith('}oMath'):
                    features['equations'] += 1
                if node.tag.endswith('}AlternateContent'):
                    features['alternate_content'] += 1
            parts.append({'part': name, 'role': 'commentary' if 'comments' in name else 'source_content',
                          'blocks': word_blocks(root, name)})
        visual = any(features[k] for k in ['drawings', 'legacy_pictures', 'symbols', 'equations', 'alternate_content', 'embedded_content'])
        return {'status': 'partial' if visual else 'indexed', 'method': 'stdlib-ooxml-text', 'parts': parts,
                'features': features, 'read_status': 'not_attempted',
                'warnings': ['XML positions are not page numbers. Extraction is not reading or verification.',
                             'Tables, fields, tracked revisions, images, symbols and layout require review in the original.',
                             'Deleted text is excluded from extracted paragraph text; revisions are not accepted or modified.'],
                'coverage': {'xml_parts_processed': len(parts), 'visual_content_verified': False,
                             'rendered_pages_known': False}}


def inspect_xlsx(path):
    with zipfile.ZipFile(path) as z:
        book = xml(z, 'xl/workbook.xml')
        rels = xml(z, 'xl/_rels/workbook.xml.rels')
        targets = {r.get('Id'): r.get('Target') for r in rels if r.get('TargetMode') != 'External'}
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for item in xml(z, 'xl/sharedStrings.xml'):
                shared.append(''.join(n.text or '' for n in item.iter(S + 't')))
        worksheets = []
        for sheet in book.findall(S + 'sheets/' + S + 'sheet'):
            target = targets.get(sheet.get(R + 'id'))
            if not target:
                raise ValueError('Unresolved worksheet relationship')
            member = target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/' + target)
            if not member.startswith('xl/'):
                raise ValueError('Worksheet relationship outside workbook')
            root = xml(z, member)
            cells = []
            for cell in root.iter(S + 'c'):
                kind = cell.get('t', 'n')
                value = cell.find(S + 'v')
                raw = value.text if value is not None else None
                formula = cell.find(S + 'f')
                if kind == 's':
                    display = shared[int(raw)] if raw is not None else None
                elif kind == 'inlineStr':
                    display = ''.join(n.text or '' for n in cell.iter(S + 't'))
                else:
                    display = raw
                cells.append({'cell': cell.get('r'), 'storage_type': kind, 'style_id': cell.get('s'),
                              'raw_value': raw, 'text_or_stored_value': display,
                              'formula': formula.text if formula is not None else None,
                              'formula_attributes': formula.attrib if formula is not None else None})
            worksheets.append({'name': sheet.get('name'), 'state': sheet.get('state', 'visible'),
                               'part': member, 'cells': cells,
                               'merged_ranges': [n.get('ref') for n in root.iter(S + 'mergeCell')],
                               'hidden_rows': [n.get('r') for n in root.iter(S + 'row') if n.get('hidden') == '1'],
                               'has_drawing': root.find(S + 'drawing') is not None,
                               'has_legacy_drawing': root.find(S + 'legacyDrawing') is not None})
        return {'status': 'partial', 'method': 'stdlib-xlsx-stored-cells', 'sheets': worksheets,
                'date_system': book.find(S + 'workbookPr').attrib if book.find(S + 'workbookPr') is not None else {},
                'read_status': 'not_attempted',
                'warnings': ['Includes hidden sheets/rows. Raw numeric values and style IDs are preserved; dates are not inferred.',
                             'Cached formula results may be stale. No recalculation, visual, chart, comment or external-link verification.'],
                'coverage': {'sheets_indexed': len(worksheets), 'formulas_recalculated': False,
                             'visual_content_verified': False}}


def inspect(path):
    import hashlib
    try:
        if path.suffix.lower() not in {'.docx', '.xlsx'}:
            result = inspect_basic(path)
            result['read_status'] = 'not_attempted'
            return result
        result = inspect_docx(path) if path.suffix.lower() == '.docx' else inspect_xlsx(path)
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        return {'source': str(path), 'bytes': path.stat().st_size, 'sha256': digest.hexdigest(), **result}
    except (OSError, ValueError, KeyError, IndexError, ET.ParseError, zipfile.BadZipFile) as error:
        return {'source': str(path), 'status': 'read_failed', 'read_status': 'failed', 'error': str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and any(args.output.resolve() == p.resolve() for p in args.sources):
        parser.error('Output must not overwrite a source')
    records = [inspect(p) for p in args.sources]
    result = {'scope': 'Mechanical indexing only; no clinical, regulatory, semantic or visual verification.', 'files': records}
    value = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(value + '\n', encoding='utf-8')
        print(json.dumps({'output': str(args.output), 'files': len(records),
                          'statuses': [r['status'] for r in records]}, ensure_ascii=False))
    else:
        print(value)
    return 2 if any(r['status'] == 'read_failed' for r in records) else 0


if __name__ == '__main__':
    raise SystemExit(main())
