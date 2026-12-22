"""Finish a newly authored native Word chart with a simple embedded Edit Data worksheet."""
import argparse
from copy import copy
from io import BytesIO
import math
from pathlib import Path
import posixpath
import re
from zipfile import ZipFile

from lxml import etree as ET
from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries

C = '{http://schemas.openxmlformats.org/drawingml/2006/chart}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def child(parent, tag):
    node = parent.find(tag)
    return node if node is not None else ET.SubElement(parent, tag)


def chart_font(chart, family, points):
    """Set text on each chart surface. Preserve emphasis, data references, sizes of the plot and other artwork."""
    # Insert CT_TextBody before any element which must follow it in the supported chart schemas.
    after = {'extLst', 'crossAx', 'crosses', 'crossesAt', 'dLblPos', 'showLegendKey', 'showVal',
             'showCatName', 'showSerName', 'showPercent', 'showBubbleSize', 'separator', 'showLeaderLines',
             'leaderLines', 'externalData', 'printSettings', 'userShapes'}
    surfaces = {'chartSpace', 'title', 'catAx', 'valAx', 'dateAx', 'serAx', 'legend', 'legendEntry',
                'dLbls', 'dLbl', 'trendlineLbl', 'dispUnitsLbl', 'dTable'}
    for surface in list(chart.iter()):
        name = ET.QName(surface).localname
        if surface.tag != C + name or name not in surfaces | {'txPr'}:
            continue
        deleted = surface.find(C + 'delete')
        if deleted is not None and deleted.get('val', '1') not in ('0', 'false'):
            continue
        text = surface if name == 'txPr' else surface.find(C + 'txPr')
        if text is None:
            text = ET.Element(C + 'txPr')
            position = next((i for i, el in enumerate(surface) if ET.QName(el).localname in after), len(surface))
            surface.insert(position, text)
        child(text, A + 'bodyPr'); child(text, A + 'lstStyle')
        if not text.findall(A + 'p'):
            ET.SubElement(text, A + 'p')
        for para in text.findall(A + 'p'):
            ppr = para.find(A + 'pPr')
            if ppr is None:
                ppr = ET.Element(A + 'pPr'); para.insert(0, ppr)
            child(ppr, A + 'defRPr')
    for rich in chart.iter(A + 'r', A + 'fld'):
        if rich.find(A + 'rPr') is None:
            rich.insert(0, ET.Element(A + 'rPr'))
    for run in chart.iter(A + 'rPr', A + 'defRPr', A + 'endParaRPr'):
        run.set('sz', str(round(points * 100)))
        latin = run.find(A + 'latin')
        if latin is None:
            latin = ET.Element(A + 'latin')
            later = {'ea', 'cs', 'sym', 'hlinkClick', 'hlinkMouseOver', 'rtl', 'extLst'}
            index = next((i for i, el in enumerate(run) if ET.QName(el).localname in later), len(run))
            run.insert(index, latin)
        latin.set('typeface', family)
        for slot in ('ea', 'cs'):
            for face in run.findall(A + slot): face.set('typeface', family)
    # Some generators place shape properties after text properties; Word expects the reverse on chartSpace.
    shape, text = chart.find(C + 'spPr'), chart.find(C + 'txPr')
    if shape is not None and text is not None and chart.index(shape) > chart.index(text):
        chart.remove(shape); text.addprevious(shape)


def snapshot_sheet(data, chart, family, source, category, num_format):
    """Format the bounded plain worksheet only. Existing live connections and complex workbooks need their native editor."""
    with ZipFile(BytesIO(data)) as z:
        allowed = {'[Content_Types].xml', '_rels/.rels', 'xl/_rels/workbook.xml.rels', 'xl/workbook.xml',
                   'xl/worksheets/sheet1.xml', 'xl/sharedStrings.xml', 'xl/styles.xml', 'xl/theme/theme1.xml',
                   'docProps/core.xml', 'docProps/app.xml'}
        if set(z.namelist()) - allowed:
            raise ValueError('The embedded workbook has additional sheets, features or relationships; format it during authoring.')
        sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        simple = {'sheetPr', 'dimension', 'sheetViews', 'sheetFormatPr', 'cols', 'sheetData', 'pageMargins'}
        if any(ET.QName(node).localname not in simple for node in sheet):
            raise ValueError('This worksheet contains additional features. Format it during authoring.')
    series = list(chart.iter(C + 'ser'))
    if not series or any(ser.find(C + 'cat') is None or ser.find(C + 'val') is None for ser in series):
        raise ValueError('Expected a categorical chart with named series. Format other chart types during authoring.')
    book = load_workbook(BytesIO(data), rich_text=True)
    if len(book.sheetnames) != 1 or book.defined_names:
        raise ValueError('Expected one plain worksheet without defined names.')
    ws = book.active
    refs = set()
    for formula in chart.iter(C + 'f'):
        sheet, sep, address = (formula.text or '').rpartition('!')
        if not sep or sheet.strip("'").replace("''", "'") != ws.title or not re.fullmatch(r'\$?[A-Z]{1,3}\$?[1-9][0-9]*(?::\$?[A-Z]{1,3}\$?[1-9][0-9]*)?', address):
            raise ValueError('The chart uses an external, dynamic or unrecognized data range.')
        refs.add(range_boundaries(address.replace('$', '')))
    if not refs: raise ValueError('The chart has no embedded worksheet references.')
    last_row = max(x[3] for x in refs); last_col = max(x[2] for x in refs)
    if (last_row, last_col) != (ws.max_row, ws.max_column) or min(x[0] for x in refs) != 1 or min(x[1] for x in refs) != 1:
        raise ValueError('Expected a new category-by-series data block starting at A1 with no trailing content.')
    if ws.merged_cells.ranges or ws.auto_filter.ref or len(ws.conditional_formatting) or ws.data_validations.count or ws.protection.sheet:
        raise ValueError('Format this nonstandard chart worksheet in its original authoring tool.')
    a1 = ws['A1']
    if a1.value not in (None, category): raise ValueError('Use the existing category header or update it during authoring.')
    a1.value = category
    widths = [8] * last_col
    for row in ws.iter_rows():
        for cell in row:
            if cell.data_type == 'f' or cell.value is not None and not isinstance(cell.value, (str, int, float)):
                raise ValueError('Expected a chart snapshot with plain category labels and numeric values.')
            font = copy(cell.font); font.name = family; font.scheme = None; cell.font = font
            style = copy(cell.alignment); style.vertical = 'center'
            if cell.row == 1: style.horizontal = 'center'
            cell.alignment = style
            if num_format and cell.row > 1 and cell.column > 1 and isinstance(cell.value, (int, float)):
                cell.number_format = num_format
            widths[cell.column - 1] = max(widths[cell.column - 1], len(str(cell.value or '')) + 3)
    for index, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = min(80, width)
    row_no = last_row + 2
    if last_col > 1: ws.merge_cells(start_row=row_no, start_column=1, end_row=row_no, end_column=last_col)
    note = ws.cell(row_no, 1, 'Source: ' + source); note.font = copy(a1.font)
    style = copy(a1.alignment); style.horizontal = 'left'; style.wrap_text = True; note.alignment = style
    ws.row_dimensions[row_no].height = 16 * (1 + math.ceil(len(note.value) / sum(widths)))
    # Re-emit only the two edited XML parts. Keep the surrounding XLSX relationships, theme and metadata intact.
    revised = BytesIO(); book.save(revised)
    with ZipFile(revised) as z:
        replacements = {part: z.read(part) for part in ('xl/worksheets/sheet1.xml', 'xl/styles.xml')}
    styles = ET.fromstring(replacements['xl/styles.xml'])
    for font in styles.findall(S + 'fonts/' + S + 'font'):
        child(font, S + 'name').set('val', family)
        scheme = font.find(S + 'scheme')
        if scheme is not None:
            font.remove(scheme)
    for default in (styles.find(S + 'cellStyleXfs/' + S + 'xf'), styles.find(S + 'cellXfs/' + S + 'xf')):
        if default is not None:
            child(default, S + 'alignment').set('vertical', 'center')
            default.set('applyAlignment', '1')
    replacements['xl/styles.xml'] = ET.tostring(styles, encoding='UTF-8', xml_declaration=True)
    return replace_parts(data, replacements)


def replace_parts(data, parts):
    result = BytesIO()
    with ZipFile(BytesIO(data)) as original, ZipFile(result, 'w') as edited:
        for item in original.infolist():
            edited.writestr(item, parts[item.filename] if item.filename in parts else original.read(item))
    return result.getvalue()


def finish(path, output, part, family, points, source, category, num_format=None):
    if output.exists() or path.resolve() == output.resolve(): raise ValueError('Choose a new destination DOCX.')
    if not all(value.strip() for value in (family, source, category)) or not 5 <= points <= 72:
        raise ValueError('Supply a font, readable size, category header and verified source.')
    data = path.read_bytes()
    with ZipFile(BytesIO(data)) as doc:
        if not re.fullmatch(r'word/charts/[^/]+\.xml', part): raise ValueError('Choose a native word/charts/*.xml part.')
        chart = ET.fromstring(doc.read(part)); external = chart.find(C + 'externalData')
        if chart.tag != C + 'chartSpace' or external is None: raise ValueError('Expected a native chart with a data relationship.')
        folder, filename = posixpath.split(part)
        rels = ET.fromstring(doc.read(f'{folder}/_rels/{filename}.rels'))
        rel = next((r for r in rels if r.get('Id') == external.get(R + 'id')), None)
        if rel is None or rel.get('TargetMode', 'Internal') != 'Internal' or not rel.get('Type','').endswith('/package'):
            raise ValueError('This chart does not point to an embedded workbook.')
        target = rel.get('Target'); workbook = posixpath.normpath(posixpath.join(folder, target)).lstrip('/')
        if not workbook.startswith('word/embeddings/') or not workbook.endswith('.xlsx'): raise ValueError('Expected an embedded XLSX.')
        owners = []
        for rp in doc.namelist():
            if not rp.endswith('.rels'): continue
            for other in ET.fromstring(doc.read(rp)):
                base = posixpath.dirname(posixpath.dirname(rp)); dest = posixpath.normpath(posixpath.join(base, other.get('Target',''))).lstrip('/')
                if dest == workbook: owners.append(rp)
        if len(owners) != 1: raise ValueError('Another part shares this workbook. Format the common data during authoring.')
        data_sheet = snapshot_sheet(doc.read(workbook), chart, family, source.strip(), category, num_format)
        chart_font(chart, family, points)
        xml = ET.tostring(chart, encoding='UTF-8', xml_declaration=True, standalone=True)
    payload = replace_parts(data, {part:xml, workbook:data_sheet})
    with output.open('xb') as out: out.write(payload)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('docx', type=Path); parser.add_argument('output', type=Path)
    parser.add_argument('--chart', required=True, help='Exact chart part, e.g. word/charts/chart1.xml')
    parser.add_argument('--font', required=True); parser.add_argument('--label-pt', type=float, required=True)
    parser.add_argument('--source', required=True); parser.add_argument('--category', required=True)
    parser.add_argument('--number-format', help='Optional Excel display format, e.g. 0" TWh" or 0"%" when 63 means 63 percent')
    args = parser.parse_args()
    try: finish(args.docx, args.output, args.chart, args.font, args.label_pt, args.source, args.category, args.number_format)
    except (ValueError, KeyError, FileExistsError) as e: parser.exit(2, f'{e}\n')
