#!/usr/bin/env python3
"""Export each native Excel chart to a separate PDF.

Each export uses a temporary chart-only worksheet with the original data sheets
retained as hidden sources. JSON output maps PDF files to source chart anchors.
"""

import argparse
from copy import deepcopy
import json
import math
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import uuid
import zipfile
from xml.etree import ElementTree as ET
from xml.parsers import expat

from _xml_bytes import PatchXml
from excel_chart_layout_info import (
    ChartReadError,
    EMU_PER_PIXEL,
    NS,
    _relationship_targets,
    parse_xml_bytes,
    read_archive_member,
    read_archive_xml,
    read_layout_info,
    validate_archive_limits,
)
from excel_lo_convert import _show_only_sheet, convert

CONTENT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"


def _append_element(raw, parent_name, element):
    """Insert a child while retaining the original namespace declarations."""
    parser = expat.ParserCreate(namespace_separator="}")
    position = None

    def end(name):
        nonlocal position
        if name == parent_name:
            position = parser.CurrentByteIndex

    def reject_doctype(*_args):
        raise ChartReadError("xlsx XML 不允许包含 DTD")

    parser.StartDoctypeDeclHandler = reject_doctype
    parser.EndElementHandler = end
    try:
        parser.Parse(raw, True)
    except expat.ExpatError as error:
        raise ET.ParseError(str(error)) from error
    if position is None or not raw[position:].startswith(b"</"):
        raise ValueError("cannot append XML element to " + parent_name)
    return raw[:position] + ET.tostring(element, encoding="utf-8") + raw[position:]


def _chart_workbook(source, target, placement):
    """Add one visible chart-only sheet to a private copy of the source package."""
    rect = placement["rect_px"]
    if rect is None:
        raise ValueError("chart dimensions are unavailable: " + placement["chart_part"])
    width, height = rect["right"] - rect["left"], rect["bottom"] - rect["top"]
    if not all(math.isfinite(value) and value > 0 for value in (width, height)):
        raise ValueError("chart dimensions cannot be exported")
    identity = "chart_export_" + uuid.uuid4().hex[:12]
    sheet_part = "xl/worksheets/" + identity + ".xml"
    drawing_dir = PurePosixPath(placement["drawing_part"]).parent
    drawing_part = str(drawing_dir / (identity + ".xml"))
    drawing_rels_dest = str(drawing_dir / "_rels" / (identity + ".xml.rels"))
    relationship_id = "rId" + identity
    with zipfile.ZipFile(source) as original:
        validate_archive_limits(original)
        read_budget = [0]
        wb_xml = PatchXml(
            read_archive_member(original, "xl/workbook.xml", budget=read_budget)
        )
        root = parse_xml_bytes(wb_xml.utf8, "xl/workbook.xml")
        sheet_id = (
            max(
                int(node.get("sheetId", "0"))
                for node in root.findall("s:sheets/s:sheet", NS)
            )
            + 1
        )
        sheet = ET.Element(
            "{%s}sheet" % NS["s"],
            {
                "name": identity,
                "sheetId": str(sheet_id),
                "{%s}id" % NS["r"]: relationship_id,
            },
        )
        patched_wb = _append_element(wb_xml.utf8, NS["s"] + "}sheets", sheet)
        patched_wb = _show_only_sheet(patched_wb.decode("utf-8"), identity).encode("utf-8")
        workbook = wb_xml.restore(patched_wb)
        rel = ET.Element(
            "{%s}Relationship" % NS["rel"],
            {
                "Id": relationship_id,
                "Type": NS["r"] + "/worksheet",
                "Target": "/" + sheet_part,
            },
        )
        wb_rels_xml = PatchXml(
            read_archive_member(
                original, "xl/_rels/workbook.xml.rels", budget=read_budget
            )
        )
        workbook_rels = wb_rels_xml.restore(
            _append_element(wb_rels_xml.utf8, NS["rel"] + "}Relationships", rel)
        )
        drawing = read_archive_xml(
            original, placement["drawing_part"], budget=read_budget
        )
        anchor_node = list(drawing)[placement["anchor_index"]]
        drawing_relationships = _relationship_targets(
            original, placement["drawing_part"], budget=read_budget
        )
        frame = None
        candidates = anchor_node.findall(".//xdr:graphicFrame", NS)
        for candidate in candidates:
            chart_node = candidate.find(".//c:chart", NS)
            if chart_node is None:
                continue
            chart_id = chart_node.get("{%s}id" % NS["r"])
            if drawing_relationships.get(chart_id or "") == placement["chart_part"]:
                frame = candidate
                break
        if frame is None and len(candidates) == 1:
            frame = candidates[0]
        if frame is None:
            raise ValueError("native chart graphic frame is unavailable")
        exported_drawing = ET.Element("{%s}wsDr" % NS["xdr"])
        anchor = ET.SubElement(exported_drawing, "{%s}absoluteAnchor" % NS["xdr"])
        ET.SubElement(anchor, "{%s}pos" % NS["xdr"], {"x": "0", "y": "0"})
        ET.SubElement(
            anchor,
            "{%s}ext" % NS["xdr"],
            {
                "cx": str(round(width * EMU_PER_PIXEL)),
                "cy": str(round(height * EMU_PER_PIXEL)),
            },
        )
        anchor.append(deepcopy(frame))
        ET.SubElement(anchor, "{%s}clientData" % NS["xdr"])

        worksheet = ET.Element("{%s}worksheet" % NS["s"])
        properties = ET.SubElement(worksheet, "{%s}sheetPr" % NS["s"])
        ET.SubElement(properties, "{%s}pageSetUpPr" % NS["s"], {"fitToPage": "1"})
        ET.SubElement(worksheet, "{%s}sheetData" % NS["s"])
        ET.SubElement(
            worksheet,
            "{%s}pageMargins" % NS["s"],
            {
                "left": "0",
                "right": "0",
                "top": "0",
                "bottom": "0",
                "header": "0",
                "footer": "0",
            },
        )
        ET.SubElement(
            worksheet,
            "{%s}pageSetup" % NS["s"],
            {
                "paperWidth": "{:.4f}mm".format(width * 25.4 / 96),
                "paperHeight": "{:.4f}mm".format(height * 25.4 / 96),
                "usePrinterDefaults": "0",
                "fitToWidth": "1",
                "fitToHeight": "1",
            },
        )
        ET.SubElement(
            worksheet, "{%s}drawing" % NS["s"], {"{%s}id" % NS["r"]: "rIdDrawing"}
        )
        sheet_rels = ET.Element("{%s}Relationships" % NS["rel"])
        ET.SubElement(
            sheet_rels,
            "{%s}Relationship" % NS["rel"],
            {
                "Id": "rIdDrawing",
                "Type": NS["r"] + "/drawing",
                "Target": "/" + drawing_part,
            },
        )
        ct_xml = PatchXml(
            read_archive_member(original, "[Content_Types].xml", budget=read_budget)
        )
        ct_bytes = ct_xml.utf8
        for part, kind in ((sheet_part, "worksheet"), (drawing_part, "drawing")):
            override = ET.Element(
                "{%s}Override" % CONTENT_NS,
                {
                    "PartName": "/" + part,
                    "ContentType": (
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"
                        if kind == "worksheet"
                        else "application/vnd.openxmlformats-officedocument.drawing+xml"
                    ),
                },
            )
            ct_bytes = _append_element(
                ct_bytes, CONTENT_NS + "}Types", override
            )
        content_types = ct_xml.restore(ct_bytes)
        drawing_rels = str(
            drawing_dir
            / "_rels"
            / (PurePosixPath(placement["drawing_part"]).name + ".rels")
        )
        drawing_rels_bytes = read_archive_member(
            original, drawing_rels, budget=read_budget
        )
        parse_xml_bytes(drawing_rels_bytes, drawing_rels)
        replacements = {
            "xl/workbook.xml": workbook,
            "xl/_rels/workbook.xml.rels": workbook_rels,
            "[Content_Types].xml": content_types,
        }
        additions = {
            sheet_part: ET.tostring(worksheet, encoding="utf-8"),
            "xl/worksheets/_rels/"
            + identity
            + ".xml.rels": ET.tostring(sheet_rels, encoding="utf-8"),
            drawing_part: ET.tostring(exported_drawing, encoding="utf-8"),
            drawing_rels_dest: drawing_rels_bytes,
        }
        copy_budget = [0]
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as output:
            for member in original.infolist():
                if member.filename in replacements:
                    payload = replacements[member.filename]
                else:
                    payload = read_archive_member(
                        original, member.filename, budget=copy_budget
                    )
                output.writestr(member, payload)
            for name, data in additions.items():
                output.writestr(name, data)


def export_charts(source, output, timeout=90):
    source, output = (
        Path(source).expanduser().resolve(),
        Path(output).expanduser().resolve(),
    )
    info = read_layout_info(str(source))
    if not info["anchors"]:
        return {"status": "success", "source_file": source.name, "exports": []}
    output.mkdir(parents=True, exist_ok=True)
    export_directory = Path(
        tempfile.mkdtemp(prefix=source.stem[:40] + "-charts-", dir=str(output))
    )
    exports = []
    with tempfile.TemporaryDirectory(prefix="excel-chart-pdf-") as temporary:
        for index, placement in enumerate(info["anchors"], 1):
            workbook = Path(temporary) / "chart-{:03d}.xlsx".format(index)
            try:
                _chart_workbook(source, workbook, placement)
                result = convert(workbook, "pdf", export_directory, timeout)
            except (
                ChartReadError,
                OSError,
                ValueError,
                KeyError,
                ET.ParseError,
                zipfile.BadZipFile,
            ) as error:
                result = {"status": "error", "error": str(error)}
            exports.append(
                {
                    "index": index,
                    "sheet": placement["sheet"],
                    "chart_part": placement["chart_part"],
                    "anchor_index": placement["anchor_index"],
                    **result,
                }
            )
            if result["status"] != "success":
                if not any(export_directory.iterdir()):
                    shutil.rmtree(export_directory, ignore_errors=True)
                return {
                    "status": result["status"],
                    "source_file": source.name,
                    "exports": exports,
                }
    return {"status": "success", "source_file": source.name, "exports": exports}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", help="包含原生图表的 Excel 文件")
    parser.add_argument(
        "--output-dir",
        help="输出根目录，默认 <文件名>-charts-pdf，每次导出创建独立子目录",
    )
    parser.add_argument(
        "--timeout", type=int, default=90, help="每张图表的转换超时秒数"
    )
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error("--timeout 必须大于 0")
    source = Path(args.xlsx).expanduser().resolve()
    output = args.output_dir or source.with_name(source.stem + "-charts-pdf")
    try:
        result = export_charts(source, output, args.timeout)
    except (
        ChartReadError,
        OSError,
        ValueError,
        KeyError,
        ET.ParseError,
        zipfile.BadZipFile,
    ) as error:
        result = {"status": "error", "error": str(error)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] == "success":
        return 0
    return 4 if result["status"] == "skipped_no_libreoffice" else 3


if __name__ == "__main__":
    raise SystemExit(main())
