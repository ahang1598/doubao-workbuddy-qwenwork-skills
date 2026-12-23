#!/usr/bin/env python3
"""Report footnotes/endnotes usage in a DOCX.

True footnotes/endnotes are NOT "text in footer". They live in separate OOXML
parts:
  - word/footnotes.xml
  - word/endnotes.xml

and are referenced from the body via:
  - w:footnoteReference w:id="..."
  - w:endnoteReference w:id="..."

This reporter scans for:
  - presence of footnotes.xml/endnotes.xml
  - counts of referenced IDs and defined IDs
  - first few snippets of note text

Usage
-----
python scripts/footnotes_report.py in.docx
python scripts/footnotes_report.py in.docx --require-footnotes

The check validates note presence and references, not factual support or coverage.
"""

from __future__ import annotations

import zipfile
from collections import Counter

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}
SPECIAL_NOTES = {"separator", "continuationSeparator", "continuationNotice"}


def _notes(root: etree._Element, kind: str) -> list[etree._Element]:
    return [
        note
        for note in root.findall(f"w:{kind}", NS)
        if note.get(f"{{{W_NS}}}type", "normal") not in SPECIAL_NOTES
    ]


def check_notes(z: zipfile.ZipFile, *, require_footnotes: bool = False) -> list[str]:
    """Check native note structure without inferring which claims need citations."""
    doc = _read(z, "word/document.xml")
    issues = []
    for kind in ("footnote", "endnote"):
        refs = [node.get(f"{{{W_NS}}}id") for node in doc.findall(f".//w:{kind}Reference", NS)]
        part = f"word/{kind}s.xml"
        notes = _notes(_read(z, part), kind) if part in z.namelist() else []
        ids = [node.get(f"{{{W_NS}}}id") for node in notes]
        if require_footnotes and kind == "footnote" and not refs:
            issues.append(
                "No native footnote references found; add citations for sourced body claims."
            )
        for ref in refs:
            if ref is None or ref not in ids:
                issues.append(f"Unresolved {kind} reference: {ref}")
        for note in notes:
            if not _note_text(note):
                issues.append(f"Empty {kind}: {note.get(f'{{{W_NS}}}id')}")
        for label, values in (("definition", ids), ("reference", refs)):
            for value, count in Counter(values).items():
                if count > 1:
                    issues.append(f"Duplicate {kind} {label}: {value}")
    return issues


def _read(z: zipfile.ZipFile, name: str) -> etree._Element:
    return etree.fromstring(z.read(name))


def _note_text(note_el: etree._Element) -> str:
    texts = [t.text for t in note_el.xpath(".//w:t", namespaces=NS) if t.text]
    s = "".join(texts).strip()
    return s


def _report_part(z: zipfile.ZipFile, part: str, kind: str) -> None:
    root = _read(z, part)
    notes = _notes(root, kind)
    ids = [int(n.get(f"{{{W_NS}}}id")) for n in notes]
    print(
        f"[{part}] defined_{kind}s={len(ids)} ids={sorted(ids)[:10]}{'...' if len(ids) > 10 else ''}"
    )
    for n in notes[:5]:
        nid = n.get(f"{{{W_NS}}}id")
        txt = _note_text(n)
        if txt:
            print(f"  - id={nid}: {txt[:120]}")


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument(
        "--check", action="store_true", help="Fail for unresolved, empty or duplicate notes."
    )
    ap.add_argument(
        "--require-footnotes",
        action="store_true",
        help="Also fail when no native footnote references exist. Use when the chosen style requires them.",
    )
    args = ap.parse_args()

    with zipfile.ZipFile(args.docx, "r") as z:
        doc = _read(z, "word/document.xml")

        fn_refs = [
            int(x.get(f"{{{W_NS}}}id")) for x in doc.xpath(".//w:footnoteReference", namespaces=NS)
        ]
        en_refs = [
            int(x.get(f"{{{W_NS}}}id")) for x in doc.xpath(".//w:endnoteReference", namespaces=NS)
        ]

        print(f"[document.xml] footnoteReferences={len(fn_refs)} ids={sorted(set(fn_refs))}")
        print(f"[document.xml] endnoteReferences={len(en_refs)} ids={sorted(set(en_refs))}")

        if fn_refs:
            c = Counter(fn_refs)
            dupes = [k for k, v in c.items() if v > 1]
            if dupes:
                print(
                    f"[warn] duplicated footnote reference ids (multiple references to same note): {dupes}"
                )

        if "word/footnotes.xml" in z.namelist():
            _report_part(z, "word/footnotes.xml", "footnote")
        else:
            print("[word/footnotes.xml] MISSING")

        if "word/endnotes.xml" in z.namelist():
            _report_part(z, "word/endnotes.xml", "endnote")
        else:
            print("[word/endnotes.xml] MISSING")

        if args.check or args.require_footnotes:
            issues = check_notes(z, require_footnotes=args.require_footnotes)
            for issue in issues:
                print(f"[FAIL] {issue}")
            if issues:
                raise SystemExit(1)
            print(
                "[OK] native note check passed; review claim coverage and source support separately"
            )


if __name__ == "__main__":
    main()
