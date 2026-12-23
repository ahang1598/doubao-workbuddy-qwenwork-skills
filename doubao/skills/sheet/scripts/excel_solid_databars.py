"""Write x14 solid fills for data bars created by the Excel components."""
from io import BytesIO
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import NAMESPACE_URL, uuid5
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

X14 = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
XM = "http://schemas.microsoft.com/office/excel/2006/main"
RULE_EXT = "{B025F937-C7B1-47D3-B67F-A62EFF666E3E}"
SHEET_EXT = "{78C0D931-6437-407d-A8EE-F0AAD7539E65}"
REGION = re.compile(r'<conditionalFormatting\b[^>]*sqref="([^"]+)"[^>]*>(.*?)</conditionalFormatting>', re.S)
RULE = re.compile(r"<cfRule\b[^>]*(?<!/)>.*?</cfRule>", re.S)


def _sheet_with_solid_bars(xml, part, wanted):
    # Work on the worksheet serialization emitted by openpyxl. Preserve all
    # other XML and namespace declarations, including conditional formatting.
    extensions = []
    remaining = set(wanted)

    def replace_region(region):
        address, rules = region.groups()
        if not any(sqref == address for sqref, _ in remaining):
            return region[0]

        def replace_rule(match):
            node = ET.fromstring(match[0])
            key = (address, node.get("priority"))
            if node.get("type") != "dataBar" or key not in remaining:
                return match[0]
            bar = node.find("dataBar")
            guid = "{" + str(uuid5(NAMESPACE_URL, f"{part}:{address}:{key[1]}")).upper() + "}"
            thresholds = []
            for value in bar.findall("cfvo"):
                kind = {"min": "autoMin", "max": "autoMax"}.get(value.get("type"), value.get("type"))
                formula = value.get("val")
                thresholds.append(f'<x14:cfvo type="{kind}"/>' if formula is None else
                                  f'<x14:cfvo type="{kind}"><xm:f>{escape(formula)}</xm:f></x14:cfvo>')
            rgb = bar.find("color").get("rgb")
            visible = bar.get("showValue", "1")
            extensions.append(
                f'<x14:conditionalFormatting xmlns:xm="{XM}">'
                f'<x14:cfRule type="dataBar" id="{guid}">'
                f'<x14:dataBar minLength="0" maxLength="100" gradient="0" border="0" showValue="{visible}">'
                + "".join(thresholds) +
                f'<x14:fillColor rgb="{rgb}"/><x14:negativeFillColor rgb="FFFF0000"/>'
                '<x14:axisColor rgb="FF000000"/></x14:dataBar></x14:cfRule>'
                f'<xm:sqref>{escape(address)}</xm:sqref></x14:conditionalFormatting>')
            remaining.remove(key)
            link = f'<extLst><ext uri="{RULE_EXT}" xmlns:x14="{X14}"><x14:id>{guid}</x14:id></ext></extLst>'
            return match[0][:-len("</cfRule>")] + link + "</cfRule>"

        return region[0][:region.start(2) - region.start()] + RULE.sub(replace_rule, rules) + "</conditionalFormatting>"

    xml = REGION.sub(replace_region, xml)
    if remaining:
        raise ValueError(f"could not write solid data bars for {part}: {sorted(remaining)}")
    extension = (f'<ext uri="{SHEET_EXT}" xmlns:x14="{X14}"><x14:conditionalFormattings>'
                 + "".join(extensions) + "</x14:conditionalFormattings></ext>")
    ws_ext = re.search(r"<extLst\b[^>]*>(?:(?!</extLst>).)*</extLst>\s*</worksheet>\s*$", xml, re.S)
    if ws_ext:
        block = ws_ext.group(0)
        if "</x14:conditionalFormattings>" in block:
            updated = block.replace("</x14:conditionalFormattings>",
                                    "".join(extensions) + "</x14:conditionalFormattings>", 1)
        else:
            updated = block.replace("</extLst>", extension + "</extLst>", 1)
        return xml[:ws_ext.start()] + updated
    return xml.replace("</worksheet>", "<extLst>" + extension + "</extLst></worksheet>", 1)


def _write_solid_zip(source, target, replacements):
    with ZipFile(source) as original, ZipFile(target, "w", ZIP_DEFLATED) as styled:
        for item in original.infolist():
            data = original.read(item)
            if item.filename in replacements:
                data = _sheet_with_solid_bars(
                    data.decode("utf-8"),
                    item.filename,
                    replacements.pop(item.filename),
                ).encode("utf-8")
            styled.writestr(item, data)


def _bytes_reader(data):
    def _read():
        return data

    return _read


def _preserve_reusable_images(workbook):
    for sheet in workbook.worksheets:
        for image in getattr(sheet, "_images", ()):
            if hasattr(image, "_png_bytes") or hasattr(image, "_excel_cached_bytes"):
                continue
            ref = getattr(image, "ref", None)
            if isinstance(ref, BytesIO) and not ref.closed:
                data = ref.getvalue()
                image._excel_cached_bytes = data
                image._data = _bytes_reader(data)


def save_workbook(workbook, path):
    """Save to a file, including solid fills for component data bars."""
    _preserve_reusable_images(workbook)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    marked = {}
    for sheet in workbook.worksheets:
        rules = {(str(region.sqref), str(rule.priority)) for region in sheet.conditional_formatting
                 for rule in sheet.conditional_formatting[region]
                 if getattr(rule, "_excel_solid_databar", False)}
        if rules:
            marked[sheet] = rules
    with TemporaryDirectory(prefix=".excel-save-", dir=str(path.parent)) as temp:
        source = Path(temp) / "base.xlsx"
        workbook.save(source)
        if not marked:
            source.replace(path)
            return path
        target = Path(temp) / "solid.xlsx"
        replacements = {sheet.path.lstrip("/"): rules for sheet, rules in marked.items()}
        _write_solid_zip(source, target, replacements)
        if replacements:
            raise ValueError("could not locate sheets with solid data bars")
        target.replace(path)
    return path
