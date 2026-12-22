"""Normalize only newly copied straight connectors in a validated preserve-mode draft."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from copy import copy
from pathlib import Path
from uuid import uuid4

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_presentation_layout_geometry import (
    CONNECTOR_EXAMPLE_LIMIT,
    CREATION,
    NS,
    _bindings,
    _connector_gaps,
    _creation_id,
    _slide_objects,
    _straight_endpoints,
    _targets,
)
from native_quantitative_chart_gate import _safe_xml, logical_presentation_slides


def _slides(package):
    parts = logical_presentation_slides(package)
    ids = [s.get("id") for s in _safe_xml(package, "ppt/presentation.xml").findall("p:sldIdLst/p:sldId", NS)]
    if not all(ids) or len(set(ids)) != len(ids):
        return {}
    return dict(zip(ids, parts.values(), strict=True))


def _sites(box):
    cx, cy = box.x + box.width // 2, box.y + box.height // 2
    return ((cx, box.y), (box.x, cy), (cx, box.bottom), (box.right, cy))


def _bound_at(item, index, point):
    # Contact with the rectangle alone does not establish the indexed site.
    if item is None or item.kind != "sp" or index not in ("0", "1", "2", "3"):
        return False
    geometry = item.element.find("p:spPr/a:prstGeom", NS)
    transform = item.element.find("p:spPr/a:xfrm", NS)
    if (
        geometry is None
        or geometry.get("prst") != "rect"
        or transform is None
        or transform.get("rot", "0") != "0"
        or any(transform.get(a, "0") not in ("0", "false") for a in ("flipH", "flipV"))
    ):
        return False
    site = _sites(item.box)[int(index)]
    return all(abs(a - b) <= 1 for a, b in zip(point, site, strict=True))


def _destination(objects, point):
    """Return a unique site, () for a free end, or None for a conflicting site."""
    x, y = point
    hits = [
        item for item in objects if item.box.x <= x <= item.box.right and item.box.y <= y <= item.box.bottom
    ]
    # A backdrop under a free line is not an instruction to attach to it.
    # Only a supported, exact site is evidence for a replacement binding.
    edge = None
    for item in hits:
        shape, box = item.element, item.box
        geometry = shape.find("p:spPr/a:prstGeom", NS)
        if item.kind != "sp" or geometry is None or geometry.get("prst") not in ("rect", "roundRect"):
            return None
        if box.x < x < box.right and box.y < y < box.bottom:
            continue
        if geometry.get("prst") != "rect" or edge is not None:
            return None
        edge = item
    if edge is None:
        return ()
    sites = _sites(edge.box)
    if point not in sites:
        # Never snap to a nearby site. Even a sub-point offset is authored geometry.
        return ()
    properties = edge.element.find("p:nvSpPr/p:cNvPr", NS)
    transform = edge.element.find("p:spPr/a:xfrm", NS)
    if (
        len(hits) != 1
        or sites.count(point) != 1
        or properties is None
        or properties.get("hidden", "0") not in ("0", "false")
        or any(transform.get(a, "0") not in ("0", "false") for a in ("flipH", "flipV"))
    ):
        return None
    return edge.object_id, str(sites.index(point))


def _retained_originals(source, old, by_id):
    # Old files can already contain several copies of a creation ID. Require
    # every member to survive in place, including any earlier misaligned ones.
    counts = Counter(n.get("id", "").upper() for n in source.findall(".//p:cxnSp/" + CREATION, NS))
    retained = Counter()
    old_by_id = {item.object_id: item for item in old}
    aligned = set()
    for item in old:
        creation = _creation_id(item)
        if not creation:
            continue
        same = by_id.get(item.object_id)
        points = _straight_endpoints(item)
        targets = _targets(item)
        if (
            not same
            or not points
            or points != _straight_endpoints(same)
            or creation != _creation_id(same)
            or targets != _targets(same)
        ):
            continue
        retained[creation] += 1
        if all(targets) and all(
            _bound_at(shapes.get(target), index, point)
            for shapes in (old_by_id, by_id)
            for (target, index), point in zip(targets, points, strict=True)
        ):
            aligned.add((creation, targets))
    return {(cid, targets) for cid, targets in aligned if retained[cid] == counts[cid]}


def _repair_slide(source, draft):
    # Groups and compatibility wrappers can conceal a donor or another
    # destination. Only repair trees whose drawing entries we inspect.
    known = {
        f"{{{NS['p']}}}{name}"
        for name in ("nvGrpSpPr", "grpSpPr", "sp", "pic", "graphicFrame", "cxnSp", "extLst")
    }
    tree = draft.find("p:cSld/p:spTree", NS)
    for shape_tree in (source.find("p:cSld/p:spTree", NS), tree):
        if shape_tree is None or any(
            isinstance(node.tag, str) and node.tag not in known for node in shape_tree
        ):
            return []
    # Raw boxes cannot establish free space across rotations or inherited geometry.
    for kind, path in (("sp", "p:spPr/a:xfrm"), ("pic", "p:spPr/a:xfrm"), ("graphicFrame", "p:xfrm")):
        for shape in tree.findall(f"p:{kind}", NS):
            transform = shape.find(path, NS)
            if (
                transform is None
                or transform.get("rot", "0") != "0"
                or transform.find("a:off", NS) is None
                or transform.find("a:ext", NS) is None
            ):
                return []
    old_ids = [n.get("id") for n in source.findall(".//p:cNvPr", NS)]
    ids = [n.get("id") for n in draft.findall(".//p:cNvPr", NS)]
    if any(not all(seq) or len(set(seq)) != len(seq) for seq in (old_ids, ids)):
        return []
    old, current = _slide_objects(source), _slide_objects(draft)
    by_id = {s.object_id: s for s in current}
    existing = set(old_ids)
    detached = Counter(identity for identity, *_ in _connector_gaps(current))
    originals = _retained_originals(source, old, by_id)
    shapes = [item for item in current if item.kind != "cxnSp"]
    changes = []
    for identity, ends in sorted(detached.items()):
        if identity in existing or ends != 2:
            continue
        arrow = by_id[identity]
        if (_creation_id(arrow), _targets(arrow)) not in originals:
            continue
        destinations = [_destination(shapes, point) for point in _straight_endpoints(arrow)]
        if None in destinations:
            continue
        # A lone site can be the edge of a backdrop. Only rebind a complete
        # pair that spans the same number of shapes as the original.
        start, end = destinations
        (old_start, start_site), (old_end, end_site) = _targets(arrow)
        if (
            not start
            or not end
            or (start[1], end[1]) != (start_site, end_site)
            or (start[0] == end[0]) != (old_start == old_end)
        ):
            destinations = [(), ()]
        for link, site in zip(_bindings(arrow), destinations, strict=True):
            if site:
                link.set("id", site[0])
                link.set("idx", site[1])
            else:
                link.getparent().remove(link)
        arrow.element.find(CREATION, NS).set("id", "{" + str(uuid4()).upper() + "}")
        changes.append({"object_id": identity, "rebound": sum(map(bool, destinations))})
    return changes


def repair(source: Path, draft: Path, output: Path):
    changes, replacements = [], {}
    total = 0
    data = draft.read_bytes()
    baseline = source.read_bytes()
    with zipfile.ZipFile(io.BytesIO(baseline)) as original, zipfile.ZipFile(io.BytesIO(data)) as candidate:
        # Signature part names are arbitrary. Preserve packages that declare an origin.
        origin = f"{NS['pr']}/digital-signature/origin"
        if any(n.lower().startswith("_xmlsignatures/") for n in candidate.namelist()) or any(
            rel.get("Type") == origin for rel in _safe_xml(candidate, "_rels/.rels")
        ):
            return {"arrows": [], "arrow_count": 0, "source_sha256": hashlib.sha256(baseline).hexdigest()}
        old_parts = _slides(original)
        for slide, part in _slides(candidate).items():
            if slide not in old_parts:
                continue
            payload = candidate.read(part)
            root = etree.fromstring(payload, etree.XMLParser(resolve_entities=False, no_network=True))
            if root.getroottree().docinfo.doctype:
                continue
            try:
                updated = _repair_slide(_safe_xml(original, old_parts[slide]), root)
            except ValueError:
                continue
            if updated:
                replacements[part] = etree.tostring(
                    root.getroottree(), encoding="UTF-8", xml_declaration=True, standalone=True
                )
                total += len(updated)
                examples = updated[: CONNECTOR_EXAMPLE_LIMIT - len(changes)]
                changes.extend(dict(item, slide_id=slide) for item in examples)
        if replacements:
            with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as prepared:
                prepared.comment = candidate.comment
                for info in candidate.infolist():
                    name = info.filename
                    prepared.writestr(
                        copy(info), replacements[name] if name in replacements else candidate.read(info)
                    )
    return {
        "arrows": changes,
        "arrow_count": total,
        "source_sha256": hashlib.sha256(baseline).hexdigest(),
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest() if changes else None,
    }


if __name__ == "__main__":
    print(json.dumps(repair(*map(Path, sys.argv[1:]))))
