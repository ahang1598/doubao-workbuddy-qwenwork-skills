#!/usr/bin/env python3
"""Append the body of one DOCX to another by splicing OOXML.

Why this exists
---------------
"Text-only" merges (copying paragraph text) lose most formatting and structure.
Splicing the OOXML body preserves much more of the original content.

Scope & safety
--------------
- Copies body children, their footnotes, and external hyperlinks in both parts.
- Keeps the base document's final `w:sectPr` (section properties).
- Refuses drawings/images by default because image relationships and binary
  parts stay in the source. Use `--allow_drawings` only if both documents are
  compatible and you accept best-effort results.

Usage
-----
python scripts/merge_docx_append.py base.docx append.docx --out merged.docx
python scripts/merge_docx_append.py base.docx append.docx --out merged.docx --allow_drawings
"""

from __future__ import annotations

import argparse
import zipfile
from collections.abc import Iterator
from itertools import count

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKGREL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
NS = {"w": W_NS, "r": R_NS, "rel": PKGREL_NS, "ct": CT_NS, "mc": MC_NS}
W_ID = f"{{{W_NS}}}id"
R_ID = f"{{{R_NS}}}id"
DOC_RELS = "word/_rels/document.xml.rels"
FOOTNOTES = "word/footnotes.xml"
MANUAL_MERGE = (
    "If you have Word, you can insert the file into a copy of the base document. "
    "Verify the citations and links in the saved result."
)


def _read_xml(z: zipfile.ZipFile, name: str) -> etree._Element:
    return etree.fromstring(z.read(name))


def _xml_bytes(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def _has_drawings(body: etree._Element) -> bool:
    return bool(body.xpath(".//w:drawing | .//w:pict", namespaces=NS))


def _relationships(
    base: zipfile.ZipFile, changes: dict[str, etree._Element], name: str
) -> etree._Element:
    if name not in changes:
        changes[name] = (
            _read_xml(base, name)
            if name in base.namelist()
            else etree.Element(f"{{{PKGREL_NS}}}Relationships", nsmap={None: PKGREL_NS})
        )
    return changes[name]


def _free_rids(rels: etree._Element) -> Iterator[str]:
    used = {rel.get("Id") for rel in rels.findall("rel:Relationship", NS)}
    for n in count(1):
        if f"rId{n}" not in used:
            yield f"rId{n}"


def _copy_hyperlinks(
    base: zipfile.ZipFile,
    source: zipfile.ZipFile,
    changes: dict[str, etree._Element],
    rels_name: str,
    roots: list[etree._Element],
) -> None:
    # A relationship ID belongs to its part. A note and the body can both use rId1.
    links: dict[str, list[etree._Element]] = {}
    for root in roots:
        for link in root.findall(".//w:hyperlink[@r:id]", NS):
            links.setdefault(link.attrib[R_ID], []).append(link)
    if not links:
        return

    if rels_name not in source.namelist():
        raise ValueError(f"Missing {rels_name} for appended hyperlinks")
    source_rels = _read_xml(source, rels_name)
    targets = {}
    for rel in source_rels.findall("rel:Relationship", NS):
        rid = rel.attrib["Id"]
        if rid in targets:
            raise ValueError(f"Duplicate relationship {rid} in {rels_name}")
        targets[rid] = rel

    dest_rels = _relationships(base, changes, rels_name)
    ids = _free_rids(dest_rels)
    for old_id, occurrences in links.items():
        rel = targets.get(old_id)
        if (
            rel is None
            or rel.get("Type") != f"{R_NS}/hyperlink"
            or rel.get("TargetMode") != "External"
            or not rel.get("Target", "").strip()
        ):
            raise ValueError(f"Expected an external hyperlink for {old_id} in {rels_name}")
        new_id = next(ids)
        rel.set("Id", new_id)
        dest_rels.append(rel)
        for link in occurrences:
            link.set(R_ID, new_id)


def _register_footnotes(base: zipfile.ZipFile, changes: dict[str, etree._Element]) -> None:
    rels = _relationships(base, changes, DOC_RELS)
    if rels.find(f"rel:Relationship[@Type='{R_NS}/footnotes']", NS) is not None:
        raise ValueError("Expected base footnotes in word/footnotes.xml")
    etree.SubElement(
        rels,
        f"{{{PKGREL_NS}}}Relationship",
        Id=next(_free_rids(rels)),
        Type=f"{R_NS}/footnotes",
        Target="footnotes.xml",
    )
    types = _read_xml(base, "[Content_Types].xml")
    override = types.find(f"ct:Override[@PartName='/{FOOTNOTES}']", NS)
    if override is None:
        override = etree.SubElement(types, f"{{{CT_NS}}}Override", PartName=f"/{FOOTNOTES}")
    override.set(
        "ContentType",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
    )
    changes["[Content_Types].xml"] = types


def _copy_footnotes(
    base: zipfile.ZipFile,
    source: zipfile.ZipFile,
    changes: dict[str, etree._Element],
    base_body: etree._Element,
    append_body: etree._Element,
) -> list[etree._Element]:
    refs: dict[int, list[etree._Element]] = {}
    for ref in append_body.findall(".//w:footnoteReference", NS):
        refs.setdefault(int(ref.attrib[W_ID]), []).append(ref)
    if not refs:
        return []

    # A reference skipped by the reader can shift which note the preview displays.
    for name, body in (("base.docx", base_body), ("append.docx", append_body)):
        if body.find(".//mc:AlternateContent//w:footnoteReference", NS) is not None:
            raise ValueError(f"{name} has a conditional footnote reference. {MANUAL_MERGE}")

    # Set aside ordinary notes. A normal note can use ID zero, so distinguish
    # separators by type and keep just the base document's set when available.
    if FOOTNOTES not in source.namelist():
        raise ValueError(f"Missing {FOOTNOTES} for appended footnotes")
    source_notes = _read_xml(source, FOOTNOTES)
    definitions: dict[int, etree._Element] = {}
    for note in source_notes.findall(".//w:footnote", NS):
        if note.get(f"{{{W_NS}}}type", "normal") != "normal":
            continue
        old_id = int(note.attrib[W_ID])
        parent = note.getparent()
        assert parent is not None
        parent.remove(note)
        if old_id not in refs:
            continue
        if parent is not source_notes:
            raise ValueError(
                f"Footnote {old_id} in append.docx has a conditional definition. {MANUAL_MERGE}"
            )
        if old_id in definitions:
            raise ValueError(f"Duplicate footnote {old_id} in append.docx")
        definitions[old_id] = note

    copied = []
    if FOOTNOTES in base.namelist():
        notes = _read_xml(base, FOOTNOTES)
    else:
        _register_footnotes(base, changes)
        notes = source_notes
        copied.extend(notes.findall(".//w:footnote", NS))

    # Filling gaps can reorder the printed notes in LibreOffice even though
    # the references resolve correctly. Allocate after the base notes instead.
    # Reserve IDs in every compatibility branch, regardless of the reader.
    existing = [int(note.attrib[W_ID]) for note in notes.findall(".//w:footnote", NS)]
    ids = count(max([0, *existing]) + 1)
    for old_id, markers in refs.items():
        if old_id not in definitions:
            raise ValueError(f"Missing footnote {old_id} in append.docx")
        note = definitions[old_id]
        new_id = str(next(ids))
        note.set(W_ID, new_id)
        notes.append(note)
        copied.append(note)
        for marker in markers:
            marker.set(W_ID, new_id)
    changes[FOOTNOTES] = notes
    return copied


def merge(base_docx: str, append_docx: str, out_docx: str, allow_drawings: bool) -> dict[str, int]:
    with zipfile.ZipFile(base_docx, "r") as zb, zipfile.ZipFile(append_docx, "r") as za:
        base_root = _read_xml(zb, "word/document.xml")
        append_root = _read_xml(za, "word/document.xml")

        base_body = base_root.find(f"{{{W_NS}}}body")
        append_body = append_root.find(f"{{{W_NS}}}body")
        if base_body is None or append_body is None:
            raise RuntimeError("Missing w:body in one of the documents")

        # Discard the source section properties before collecting references.
        if len(append_body) and append_body[-1].tag == f"{{{W_NS}}}sectPr":
            del append_body[-1]

        changes = {"word/document.xml": base_root}
        notes = _copy_footnotes(zb, za, changes, base_body, append_body)
        if not allow_drawings and any(_has_drawings(root) for root in [append_body, *notes]):
            raise SystemExit(
                "append.docx contains drawings/images. "
                "Re-run with --allow_drawings if this is acceptable, "
                "or remove drawings first to keep the merge safer."
            )

        _copy_hyperlinks(zb, za, changes, DOC_RELS, [append_body])
        _copy_hyperlinks(zb, za, changes, "word/_rels/footnotes.xml.rels", notes)

        # Capture base sectPr (usually the last child of body)
        base_children = list(base_body)
        base_sectpr = None
        if base_children and base_children[-1].tag == f"{{{W_NS}}}sectPr":
            base_sectpr = base_children[-1]
            base_body.remove(base_sectpr)

        inserted = len(append_body)
        base_body.extend(list(append_body))

        # Restore base sectPr at end (if any)
        if base_sectpr is not None:
            base_body.append(base_sectpr)

        with zipfile.ZipFile(out_docx, "w", zipfile.ZIP_DEFLATED) as zout:
            for name in zb.namelist():
                if name not in changes:
                    zout.writestr(name, zb.read(name))
            for name, root in changes.items():
                zout.writestr(name, _xml_bytes(root))

    return {"body_children_appended": inserted}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base_docx")
    ap.add_argument("append_docx")
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow_drawings", action="store_true")
    args = ap.parse_args()

    stats = merge(args.base_docx, args.append_docx, args.out, args.allow_drawings)
    print(f"[OK] wrote {args.out} | {stats}")


if __name__ == "__main__":
    main()
