#!/usr/bin/env python3
"""Check visible exhibit headings and native chart titles without modifying the deck.

Logical slide relationships are authoritative. Existing rich/link-based titles
and axis titles are preserved; source strings and chart values are never emitted.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

# The bundled Python enables safe-path mode, so sibling modules need an explicit path.
SCRIPT_DIR = str(Path(__file__).resolve().parent)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from inspect_presentation_layout_geometry import _semantic_heading_roles
from native_quantitative_chart_gate import (
    CHART_RELATIONSHIP,
    MAX_PACKAGE_BYTES,
    MAX_PACKAGE_PARTS,
    NS,
    ChartGateError,
    _relationships,
    _safe_xml,
    logical_presentation_slides,
)

SCHEMA = "presentation-native-chart-titles.v1"
SOURCE_MENTION = re.compile(
    r"\b(?:workbooks?|spreadsheets?|worksheets?|input files?|source (?:files?|tabs?|data)|data (?:extracts?|exports?))\b"
    r"|\b(?:supplied|provided|attached|uploaded)\s+(?:data|files?|memos?|reports?|tables?|charts?)\b"
    r"|\b(?:extract|export)\s*(?:\([^()]*\))?\s*$"
    r"|\.(?:xlsx?|xlsm|csv|tsv|pptx|docx)\b"
    r"|!\$?[A-Z]{1,3}\$?\d+\b", re.I,
)


# Match an incidental file reference tacked onto an otherwise usable heading.
# A source named as the subject of a reconciliation is a different use.
FILE_SUFFIX = re.compile(
    r"(?:\b(?:in|from) (?:the |our |a |an )?(?:(?:source|provided|supplied|attached|input|monthly|sales) ){0,3}"
    r"(?:workbook|spreadsheet|worksheet|(?:data )?extract|input file)"
    r"|[,;:—–]\s*(?:(?:separate|source|provided|supplied|attached|input|monthly|sales) ){0,3}"
    r"(?:workbook|spreadsheet|worksheet|data extract|input file))"
    r"(?:\s*\([^()]{1,24}\))?\s*$", re.I,
)

# A business measure can acquire a file label without a comma or preposition.
# Anchor the whole noun phrase so an instruction about a file can use its name.
MEASURE_FILE_LABEL = re.compile(
    r"^(?:(?:daily|weekly|monthly|quarterly|annual|yearly|gross|net|total|new|reported|actual)\s+)*"
    r"(?:bookings|orders|sales|revenue|transactions|pipeline|payroll|headcount|spend|costs|volume|inventory)"
    r"\s+(?:data\s+)?(?:extract|export|workbook|spreadsheet|worksheet|file)"
    r"(?:\s*\([^()]{1,24}\))?$", re.I,
)


def check_file_wording(text, slide, location, verbatim, findings, review_items):
    normalized = " ".join(text.split())
    fingerprint = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if f"{slide}:{fingerprint}" in verbatim:
        return
    if FILE_SUFFIX.search(normalized) or MEASURE_FILE_LABEL.fullmatch(normalized):
        findings.append({"slide": slide, **location, "code": "heading_file_wording",
                         "action": "Name the measure and period. Put useful preparation details in the delivery message and a material discrepancy beside the figure."})
    elif SOURCE_MENTION.search(normalized):
        review_items.append({"slide": slide, **location, "code": "chart_title_file_wording",
                             "action": "Read the heading in context. Keep a source name when it is the reader’s subject or required wording. Otherwise rewrite the heading around the measure, period or finding."})


def audit_native_chart_titles(path: Path, verbatim=()) -> dict:
    path = Path(path)
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= MAX_PACKAGE_BYTES:
        raise ValueError("A bounded regular presentation file is required")
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    checks, findings, review_items = [], [], []
    with zipfile.ZipFile(path) as package:
        names = package.namelist()
        if (
            len(names) > MAX_PACKAGE_PARTS
            or len(names) != len(set(names))
            or sum(item.file_size for item in package.infolist()) > MAX_PACKAGE_BYTES
        ):
            raise ValueError("Presentation has duplicate or excessive package parts")
        slides = logical_presentation_slides(package)
        for slide_number, slide_part in slides.items():
            slide = _safe_xml(package, slide_part)
            for shape_id, role, text in _semantic_heading_roles(slide):
                check_file_wording(text, slide_number, {"object_id": shape_id, "role": role}, verbatim, findings, review_items)
            relationships = _relationships(package, slide_part)
            for index, chart_reference in enumerate(slide.findall(".//c:chart", NS), 1):
                identifier = chart_reference.get("{" + NS["r"] + "}id")
                relation = relationships.get(identifier)
                if (
                    not relation
                    or relation["mode"] != "Internal"
                    or relation["type"] != CHART_RELATIONSHIP
                ):
                    raise ValueError("A native chart has no genuine internal relationship")
                chart_space = _safe_xml(package, relation["target"])
                if chart_space.tag != "{" + NS["c"] + "}chartSpace":
                    raise ValueError("A native chart relationship does not resolve to a chart")
                chart = chart_space.find("c:chart", NS)
                if chart is None:
                    raise ValueError("A native chart has no chart element")
                titles = chart.findall("c:title", NS)
                if len(titles) > 1:
                    raise ValueError("A native chart has duplicate main-title elements")
                status = "absent"
                if titles:
                    title = titles[0]
                    fragments = [
                        "".join(run.text or "" for run in paragraph.findall(".//a:t", NS))
                        for paragraph in title.findall("c:tx/c:rich/a:p", NS)
                    ]
                    fragments += [
                        entry.text or ""
                        for entry in title.findall("c:tx/c:strRef/c:strCache/c:pt/c:v", NS)
                    ]
                    literal = " ".join(fragments).strip()
                    formula = title.find("c:tx/c:strRef/c:f", NS)
                    deleted = chart.find("c:autoTitleDeleted", NS)
                    suppressed = deleted is not None and deleted.get("val") in {"1", "true"}
                    if literal:
                        status = "present"
                        if " ".join(literal.casefold().split()) == "chart title" and not suppressed:
                            status = "default_placeholder"
                        elif not suppressed:
                            check_file_wording(literal, slide_number, {"chart": index}, verbatim, findings, review_items)
                    elif formula is not None and (formula.text or "").strip():
                        # A genuine dynamic reference can be legitimate without a
                        # cached value. Do not remove or claim to have resolved it.
                        status = "linked_title_unresolved"
                    elif suppressed:
                        status = "explicitly_suppressed"
                    else:
                        status = "empty_title"
                check = {"slide": slide_number, "chart": index, "status": status}
                checks.append(check)
                if status in {"empty_title", "default_placeholder"}:
                    findings.append(
                        {"slide": slide_number, "chart": index, "code": "native_chart_" + status}
                    )
    if hashlib.sha256(path.read_bytes()).hexdigest() != before:
        raise ValueError("Presentation changed during chart-title inspection")
    return {
        "schema_version": SCHEMA,
        "passed": not findings,
        "presentation_sha256": before,
        "slide_count": len(slides),
        "native_chart_count": len(checks),
        "checks": checks,
        "review_items": review_items,
        "unresolved_linked_title_count": sum(
            c["status"] == "linked_title_unresolved" for c in checks
        ),
        "finding_count": len(findings),
        "findings": findings,
        "native_powerpoint_verified": False,
        "source_text_emitted": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("presentation", type=Path)
    parser.add_argument("--verbatim-heading", action="append", default=[], metavar="SLIDE:SHA256",
                        help="Exact heading explicitly supplied by the user or required template")
    args = parser.parse_args()
    try:
        if any(not re.fullmatch(r"[1-9]\d*:[0-9a-f]{64}", value) for value in args.verbatim_heading):
            raise ValueError("Invalid verbatim heading")
        report = audit_native_chart_titles(args.presentation, set(args.verbatim_heading))
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
        return 0 if report["passed"] else 1
    except (OSError, ValueError, ChartGateError, zipfile.BadZipFile):
        print(
            json.dumps(
                {
                    "schema_version": SCHEMA,
                    "passed": False,
                    "error": "Chart-title inspection could not validate the package",
                }
            )
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
