#!/usr/bin/env python3
"""Insert a true footnote or endnote into a DOCX by patching OOXML.

Why
---
python-docx does not currently offer a stable high-level API for true footnotes
and endnotes. In OOXML, notes live in separate parts (footnotes.xml/endnotes.xml)
with references embedded in the main body.

This helper performs a minimal, high-ROI insertion:
- ensures word/footnotes.xml or word/endnotes.xml exists (with separators)
- inserts w:footnoteReference / w:endnoteReference at a marker in document.xml
- adds a new note entry in the part
- ensures document relationships and [Content_Types].xml overrides exist

Usage
-----
# Insert a footnote at marker [[FN]] in the doc
python scripts/insert_note.py in.docx --kind footnote --text "hello" --marker "[[FN]]" --out out.docx

# Insert an endnote
python scripts/insert_note.py in.docx --kind endnote --text "source" --marker "[[EN]]" --out out.docx

Always render and inspect PNGs after insertion.
"""

from __future__ import annotations

import argparse
import re
import zipfile
from copy import deepcopy
from itertools import groupby

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKGREL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

NS = {"w": W_NS, "m": M_NS, "r": R_NS, "rel": PKGREL_NS, "ct": CT_NS}

REL_TYPE_FOOTNOTES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
REL_TYPE_ENDNOTES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes"

CT_FOOTNOTES = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"
CT_ENDNOTES = "application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"


def _xml_bytes(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def _read_xml(z: zipfile.ZipFile, name: str) -> etree._Element:
    return etree.fromstring(z.read(name))


def _next_rid(rels_root: etree._Element) -> str:
    max_n = 0
    for rel in rels_root.findall(f"{{{PKGREL_NS}}}Relationship"):
        rid = rel.get("Id") or ""
        m = re.match(r"rId(\d+)$", rid)
        if m:
            max_n = max(max_n, int(m.group(1)))
    return f"rId{max_n + 1}"


def _ensure_note_relationship(rels_root: etree._Element, kind: str) -> bool:
    target = "footnotes.xml" if kind == "footnote" else "endnotes.xml"
    rel_type = REL_TYPE_FOOTNOTES if kind == "footnote" else REL_TYPE_ENDNOTES

    for rel in rels_root.findall(f"{{{PKGREL_NS}}}Relationship"):
        if rel.get("Type") == rel_type:
            return False

    rel = etree.SubElement(rels_root, f"{{{PKGREL_NS}}}Relationship")
    rel.set("Id", _next_rid(rels_root))
    rel.set("Type", rel_type)
    rel.set("Target", target)
    return True


def _ensure_override(ct_root: etree._Element, part_name: str, content_type: str) -> bool:
    if not part_name.startswith("/"):
        part_name = "/" + part_name

    for ov in ct_root.findall(f"{{{CT_NS}}}Override"):
        if ov.get("PartName") == part_name:
            if ov.get("ContentType") != content_type:
                ov.set("ContentType", content_type)
                return True
            return False

    ov = etree.SubElement(ct_root, f"{{{CT_NS}}}Override")
    ov.set("PartName", part_name)
    ov.set("ContentType", content_type)
    return True


def _make_empty_notes_part(kind: str) -> etree._Element:
    root = etree.Element(f"{{{W_NS}}}{kind}s", nsmap={"w": W_NS, "r": R_NS})

    # separators (-1 and 0) are expected by Word/LO
    def _sep(note_id: str, sep_type: str) -> None:
        note = etree.SubElement(root, f"{{{W_NS}}}{kind}")
        note.set(f"{{{W_NS}}}id", note_id)
        note.set(f"{{{W_NS}}}type", sep_type)
        p = etree.SubElement(note, f"{{{W_NS}}}p")
        r = etree.SubElement(p, f"{{{W_NS}}}r")
        sep = etree.SubElement(r, f"{{{W_NS}}}{sep_type}")
        _ = sep

    _sep("-1", "separator")
    _sep("0", "continuationSeparator")
    return root


def _next_note_id(notes_root: etree._Element, kind: str) -> int:
    ids = []
    for n in notes_root.findall(f"{{{W_NS}}}{kind}"):
        v = n.get(f"{{{W_NS}}}id")
        try:
            iv = int(v) if v is not None else None
        except ValueError:
            iv = None
        if iv is not None and iv >= 1:
            ids.append(iv)
    return (max(ids) + 1) if ids else 1


def _marker_run(kind: str, note_id: int | None = None) -> etree._Element:
    run = etree.Element(f"{{{W_NS}}}r")
    props = etree.SubElement(run, f"{{{W_NS}}}rPr")
    etree.SubElement(props, f"{{{W_NS}}}vertAlign").set(f"{{{W_NS}}}val", "superscript")
    suffix = "Ref" if note_id is None else "Reference"
    marker = etree.SubElement(run, f"{{{W_NS}}}{kind}{suffix}")
    if note_id is not None:
        marker.set(f"{{{W_NS}}}id", str(note_id))
    return run


def _ensure_note_style(styles: etree._Element, kind: str) -> str:
    """Use the document's note style; create a compact inherited default if absent."""
    style_id = kind.title() + "Text"
    name = kind.title() + " Text"
    for style in styles.findall("w:style", NS):
        label = style.find("w:name", NS)
        if style.get(f"{{{W_NS}}}type") == "paragraph" and (
            style.get(f"{{{W_NS}}}styleId") == style_id
            or (label is not None and label.get(f"{{{W_NS}}}val", "").lower() == name.lower())
        ):
            return style.get(f"{{{W_NS}}}styleId")
    style = etree.SubElement(styles, f"{{{W_NS}}}style")
    style.set(f"{{{W_NS}}}type", "paragraph")
    style.set(f"{{{W_NS}}}styleId", style_id)
    for tag, value in (("name", name), ("basedOn", "Normal")):
        etree.SubElement(style, f"{{{W_NS}}}{tag}").set(f"{{{W_NS}}}val", value)
    ppr = etree.SubElement(style, f"{{{W_NS}}}pPr")
    spacing = etree.SubElement(ppr, f"{{{W_NS}}}spacing")
    for attr, value in (
        ("before", "0"),
        ("after", "0"),
        ("line", "240"),
        ("lineRule", "auto"),
    ):
        spacing.set(f"{{{W_NS}}}{attr}", value)
    rpr = etree.SubElement(style, f"{{{W_NS}}}rPr")
    for tag in ("sz", "szCs"):
        etree.SubElement(rpr, f"{{{W_NS}}}{tag}").set(f"{{{W_NS}}}val", "20")
    return style_id


def _append_note(
    notes_root: etree._Element,
    kind: str,
    note_id: int,
    text: str,
    style_id: str | None = None,
    link_text: str | None = None,
    link_id: str | None = None,
) -> None:
    note = etree.SubElement(notes_root, f"{{{W_NS}}}{kind}")
    note.set(f"{{{W_NS}}}id", str(note_id))

    p = etree.SubElement(note, f"{{{W_NS}}}p")
    ppr = etree.SubElement(p, f"{{{W_NS}}}pPr")
    etree.SubElement(ppr, f"{{{W_NS}}}pStyle").set(
        f"{{{W_NS}}}val", style_id or kind.title() + "Text"
    )
    p.append(_marker_run(kind))

    def add_text(parent: etree._Element, value: str, linked: bool = False) -> None:
        if not value:
            return
        run = etree.SubElement(parent, f"{{{W_NS}}}r")
        if linked:
            props = etree.SubElement(run, f"{{{W_NS}}}rPr")
            etree.SubElement(props, f"{{{W_NS}}}color").set(f"{{{W_NS}}}val", "0563C1")
            etree.SubElement(props, f"{{{W_NS}}}u").set(f"{{{W_NS}}}val", "single")
        node = etree.SubElement(run, f"{{{W_NS}}}t")
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        node.text = value

    # Preserve spaces at both hyperlink boundaries and after the automatic number.
    if link_text and link_id:
        before, _, after = text.partition(link_text)
        add_text(p, " " + before)
        link = etree.SubElement(p, f"{{{W_NS}}}hyperlink")
        link.set(f"{{{R_NS}}}id", link_id)
        add_text(link, link_text, linked=True)
        add_text(p, after)
    else:
        add_text(p, " " + text)


def _text_paragraph(item: etree._Element) -> etree._Element | None:
    """Group text by its nearest paragraph. Other run content interrupts the text."""
    if item.tag == f"{{{W_NS}}}t":
        return next(item.iterancestors(f"{{{W_NS}}}p"), None)
    return None


def _marker_parts(
    doc_root: etree._Element, marker: str
) -> list[tuple[etree._Element, str, str]]:
    """Locate one literal marker and retain each affected text node's prefix and suffix."""
    if not marker.strip():
        raise ValueError("Note marker must not be blank")

    # Formatting, proofing ranges and cached pagination add no characters. Keep
    # tabs, explicit breaks, references and inline equations as boundaries.
    content = doc_root.xpath(
        "w:body//w:r/*[not(self::w:rPr or self::w:lastRenderedPageBreak)] | w:body//m:oMath",
        namespaces=NS,
    )
    parts = []
    for paragraph, group in groupby(content, key=_text_paragraph):
        if paragraph is None:
            continue
        nodes = list(group)
        text = "".join(node.text or "" for node in nodes)
        start = text.find(marker)
        if start < 0:
            continue
        if parts or text.find(marker, start + 1) >= 0:
            raise ValueError(f"Note marker {marker!r} occurs more than once in the document body")
        end = start + len(marker)
        offset = 0
        for node in nodes:
            value = node.text or ""
            if offset < end and offset + len(value) > start:
                parts.append((node, value[: max(0, start - offset)], value[end - offset :]))
            offset += len(value)
    if not parts:
        raise ValueError(f"Note marker {marker!r} not found in contiguous document body text")
    # Count every occurrence above, but never guess which side of a hyperlink
    # or tracked change should own a reference that straddles its boundary.
    if len({node.getparent().getparent() for node, _, _ in parts}) != 1:
        raise ValueError("Note marker crosses a run container boundary")
    return parts


def _set_text(node: etree._Element, value: str) -> None:
    node.text = value
    if value[:1].isspace() or value[-1:].isspace():
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def _insert_reference(doc_root: etree._Element, kind: str, marker: str, note_id: int) -> None:
    parts = _marker_parts(doc_root, marker)
    last, _, suffix = parts[-1]
    run = last.getparent()
    reference = _marker_run(kind, note_id)
    run.addnext(reference)

    # Move the rest of the final run intact, copying only formatting and split text.
    tail = list(last.itersiblings())
    if suffix:
        trailing_text = deepcopy(last)
        _set_text(trailing_text, suffix)
        tail.insert(0, trailing_text)
    if tail:
        # A split can leave conditional properties (including hidden text) or prefix bindings behind.
        if run.xpath(".//mc:* | .//@mc:*", namespaces={"mc": MC_NS}):
            raise ValueError(
                "Cannot split a run containing compatibility markup. "
                "Put the note marker in its own run at the same position."
            )
        trailing_run = etree.Element(run.tag, run.attrib)
        props = run.find("w:rPr", NS)
        if props is not None:
            trailing_run.append(deepcopy(props))
        trailing_run.extend(tail)
        reference.addnext(trailing_run)

    for node, prefix, _ in parts:
        if prefix:
            _set_text(node, prefix)
        else:
            owner = node.getparent()
            owner.remove(node)
            if all(child.tag == f"{{{W_NS}}}rPr" for child in owner):
                owner.getparent().remove(owner)


def insert_note(
    in_docx: str,
    out_docx: str,
    kind: str,
    marker: str,
    text: str,
    *,
    link_text: str | None = None,
    link_url: str | None = None,
) -> None:
    if kind not in ("footnote", "endnote"):
        raise ValueError("kind must be footnote or endnote")

    if (link_text is None) != (link_url is None):
        raise ValueError("link_text and link_url must be supplied together")
    if link_text is not None and (not link_text or text.count(link_text) != 1):
        raise ValueError("link_text must occur exactly once in the note")
    if link_url is not None and not link_url.strip():
        raise ValueError("link_url must not be empty")

    part_name = "word/footnotes.xml" if kind == "footnote" else "word/endnotes.xml"
    ct = CT_FOOTNOTES if kind == "footnote" else CT_ENDNOTES

    with zipfile.ZipFile(in_docx, "r") as zin:
        doc_root = _read_xml(zin, "word/document.xml")

        # notes part
        if part_name in zin.namelist():
            notes_root = _read_xml(zin, part_name)
        else:
            notes_root = _make_empty_notes_part(kind)

        new_id = _next_note_id(notes_root, kind)
        _insert_reference(doc_root, kind, marker, new_id)
        styles = _read_xml(zin, "word/styles.xml")
        style_id = _ensure_note_style(styles, kind)
        note_rels = None
        note_rels_name = f"word/_rels/{kind}s.xml.rels"
        link_id = None
        if link_url is not None:
            note_rels = (
                _read_xml(zin, note_rels_name)
                if note_rels_name in zin.namelist()
                else etree.Element(f"{{{PKGREL_NS}}}Relationships", nsmap={None: PKGREL_NS})
            )
            link_id = _next_rid(note_rels)
            etree.SubElement(
                note_rels,
                f"{{{PKGREL_NS}}}Relationship",
                Id=link_id,
                Type=f"{R_NS}/hyperlink",
                Target=link_url,
                TargetMode="External",
            )
        _append_note(notes_root, kind, new_id, text, style_id, link_text, link_id)

        # relationships
        rels_root = _read_xml(zin, "word/_rels/document.xml.rels")
        rels_changed = _ensure_note_relationship(rels_root, kind)

        # content types
        ct_root = _read_xml(zin, "[Content_Types].xml")
        ct_changed = _ensure_override(ct_root, part_name, ct)

        overrides: dict[str, bytes] = {
            "word/document.xml": _xml_bytes(doc_root),
            part_name: _xml_bytes(notes_root),
            "word/styles.xml": _xml_bytes(styles),
        }
        if note_rels is not None:
            overrides[note_rels_name] = _xml_bytes(note_rels)
        if rels_changed:
            overrides["word/_rels/document.xml.rels"] = _xml_bytes(rels_root)
        if ct_changed:
            overrides["[Content_Types].xml"] = _xml_bytes(ct_root)

        with zipfile.ZipFile(out_docx, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                name = info.filename
                if name in overrides:
                    zout.writestr(name, overrides[name])
                else:
                    zout.writestr(name, zin.read(name))
            # Add new parts not present in original
            for name, data in overrides.items():
                if name not in {i.filename for i in zin.infolist()}:
                    zout.writestr(name, data)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("in_docx")
    ap.add_argument("--kind", choices=["footnote", "endnote"], required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--link-text", help="Exact source title within --text to hyperlink")
    ap.add_argument("--link-url", help="Source URL for --link-text")
    ap.add_argument("--marker", default="[[NOTE]]")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    insert_note(
        args.in_docx,
        args.out,
        args.kind,
        args.marker,
        args.text,
        link_text=args.link_text,
        link_url=args.link_url,
    )
    print(f"[OK] inserted {args.kind} and wrote {args.out}")


if __name__ == "__main__":
    main()
