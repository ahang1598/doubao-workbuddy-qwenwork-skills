"""Identify a standalone horizontal rule immediately below an editable slide subtitle."""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from functools import lru_cache
from pathlib import Path

from native_quantitative_chart_gate import MAX_PACKAGE_BYTES, NS, _relationships, _safe_xml, logical_presentation_slides


def _enabled(value):
    return value in {"1", "true"}


def _objects(root):
    """Visible shapes only. Group-local geometry is mapped onto the slide."""
    def walk(tree, sx=1.0, sy=1.0, dx=0.0, dy=0.0):
        for shape in tree:
            props = shape.find("./*/p:cNvPr", NS)
            if props is None or _enabled(props.get("hidden")):
                continue
            group = shape.tag == "{" + NS["p"] + "}grpSp"
            xform = shape.find("p:grpSpPr/a:xfrm" if group else "p:spPr/a:xfrm", NS)
            # Rotated groups need a general 2-D transform; don't guess at their position.
            if xform is not None and int(xform.get("rot", "0")) % 21600000:
                continue
            box = None
            if xform is not None:
                off, ext = xform.find("a:off", NS), xform.find("a:ext", NS)
                if off is not None and ext is not None:
                    box = (dx+sx*int(off.get("x")), dy+sy*int(off.get("y")),
                           sx*int(ext.get("cx")), sy*int(ext.get("cy")))
            if group:
                if xform is None:
                    yield from walk(shape, sx, sy, dx, dy)
                    continue
                if box is None or _enabled(xform.get("flipH")) or _enabled(xform.get("flipV")):
                    continue
                co, ce = xform.find("a:chOff", NS), xform.find("a:chExt", NS)
                if co is not None and ce is not None and int(ce.get("cx")) and int(ce.get("cy")):
                    ax, ay = box[2]/int(ce.get("cx")), box[3]/int(ce.get("cy"))
                    yield from walk(shape, ax, ay, box[0]-ax*int(co.get("x")), box[1]-ay*int(co.get("y")))
            elif shape.tag in ("{" + NS["p"] + "}sp", "{" + NS["p"] + "}cxnSp"):
                yield shape, props, box
    tree = root.find("p:cSld/p:spTree", NS)
    if tree is not None:
        yield from walk(tree)


def _has_paint(style):
    if style is None or style.find("a:noFill", NS) is not None:
        return False
    alpha = style.find(".//a:alpha", NS)
    return alpha is None or alpha.get("val") != "0"


def _rule(shape):
    if shape.find("p:nvSpPr/p:nvPr/p:ph", NS) is not None or any(
        (n.text or "").strip() for n in shape.findall(".//a:t", NS)
    ):
        return False
    geom = shape.find("p:spPr/a:prstGeom", NS)
    kind = geom.get("prst") if geom is not None else ""
    if not kind and shape.tag == "{" + NS["p"] + "}cxnSp" and shape.find("p:spPr/a:custGeom", NS) is None:
        kind = "straightConnector1"
    if kind not in {"rect", "line", "straightConnector1"}:
        return False
    props = shape.find("p:spPr", NS)
    fill, line = props.find("a:solidFill", NS), props.find("a:ln", NS)
    fill_ref, line_ref = shape.find("p:style/a:fillRef", NS), shape.find("p:style/a:lnRef", NS)
    filled = kind == "rect" and (
        _has_paint(fill) or (fill is None and props.find("a:noFill", NS) is None and
                             fill_ref is not None and int(fill_ref.get("idx", "0")) > 0)
    )
    stroked = ((_has_paint(line) and int(line.get("w", "1")) > 0) if line is not None
               else line_ref is not None and int(line_ref.get("idx", "0")) > 0)
    return filled or stroked


def _inventory(package, parts, *, reference=False):
    @lru_cache(maxsize=None)
    def root(part):
        return _safe_xml(package, part)

    @lru_cache(maxsize=None)
    def objects(part):
        return list(_objects(root(part))) if part else []

    @lru_cache(maxsize=None)
    def related(part, kind):
        for item in _relationships(package, part).values() if part else ():
            if item["mode"] == "Internal" and item["type"].endswith("/"+kind):
                return item["target"]
        return None

    canvas = root("ppt/presentation.xml").find("p:sldSz", NS)
    width, height = float(canvas.get("cx")), float(canvas.get("cy"))
    matches = []
    for number, slide in enumerate(parts, 1):
        layout = related(slide, "slideLayout")
        master = related(layout, "slideMaster")
        owners = [slide]
        if layout and root(slide).get("showMasterSp") not in {"0", "false"}:
            owners.append(layout)
            if master and root(layout).get("showMasterSp") not in {"0", "false"}:
                owners.append(master)
        rules = []
        for owner in owners:
            for shape, props, box in objects(owner):
                if box is None:
                    continue
                x, y, w, h = box[0]/width, box[1]/height, box[2]/width, box[3]/height
                # Restrict this check to lines across the usable header width.
                if .04 <= y <= .35 and 0 <= h <= .008 and w >= .76 and x <= .14 and x+w >= .86 and _rule(shape):
                    rules.append((owner, props.get("id"), (x, y, w, h)))
        if not rules:
            continue
        placeholders = {}
        for part in (master, layout):
            for shape, _, box in objects(part):
                ph = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
                if ph is not None and ph.get("type") == "subTitle" and box:
                    placeholders[ph.get("idx", "0")] = box
        subtitles, exhibit_heads = [], []
        for shape, props, box in objects(slide):
            name = props.get("name", "").strip()
            if (box and re.match(r"^(?:exhibit|chart|table|panel|section)[ _-]+(?:title|heading)\b", name, re.I)
                    and any((n.text or "").strip() for n in shape.findall(".//a:t", NS))):
                exhibit_heads.append(box)
            ph = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
            idx = ph.get("idx", "0") if ph is not None else None
            named = re.fullmatch(r"(?:slide )?subtitle(?: placeholder)?(?: \d+)?", name, re.I)
            if not named and (ph is None or (ph.get("type") != "subTitle" and not (ph.get("type") is None and idx in placeholders))):
                continue
            if not reference and not any((n.text or "").strip() for n in shape.findall(".//a:t", NS)):
                continue
            bounds = box or placeholders.get(idx)
            if bounds:
                subtitles.append(bounds)
        if reference and not subtitles:
            subtitles = list(placeholders.values())
        layout_meta = root(layout).find("p:cSld", NS) if layout else None
        for owner, object_id, geom in rules:
            x, y = geom[:2]
            for left, top, sub_width, sub_height in subtitles:
                gap = y - (top+sub_height)/height
                if (top/height <= .30 and sub_width/width >= .32 and -.006 <= gap <= .028
                        and abs(x-left/width) <= .09):
                    # A wide line can also belong to a single exhibit. An explicit
                    # exhibit heading immediately above it identifies that owner.
                    if any(ey > top + .015*height and abs(ex/width-x) <= .05
                           and -.002 <= y-(ey+eh)/height <= .022 for ex,ey,_,eh in exhibit_heads):
                        continue
                    matches.append({"slide":number, "owner":owner, "object_id":object_id,
                                    "bounds":[round(v, 5) for v in geom],
                                    "layout": layout_meta.get("name", "") if layout_meta is not None else "",
                                    "inherited":owner != slide})
                    break
    return matches


def inspect_subtitle_rules(package, path, parts, policy):
    matches = _inventory(package, parts)
    requested = set(policy.get("requested_subtitle_rule_slides", []))
    if any(number < 1 or number > len(parts) for number in requested):
        raise ValueError("A requested subtitle rule names a slide outside this presentation")
    source, source_hash = [], None
    template = policy.get("subtitle_rule_template")
    if template and any(rule["slide"] not in requested for rule in matches):
        template = Path(template)
        if (not template.is_absolute() or template.is_symlink() or template.suffix.lower() != ".pptx"
                or not template.is_file() or template.samefile(path)
                or not 0 < template.stat().st_size <= MAX_PACKAGE_BYTES):
            raise ValueError("Use the original bounded supplied PowerPoint template to verify its subtitle rule")
        data = template.read_bytes()
        source_hash = hashlib.sha256(data).hexdigest()
        with zipfile.ZipFile(io.BytesIO(data)) as ref:
            source = _inventory(ref, logical_presentation_slides(ref).values(), reference=True)

    findings = []
    for match in matches:
        if match["slide"] in requested:
            match["basis"] = "explicit_user_request"
            continue
        for sample in source:
            same_slide = sample["slide"] == match["slide"]
            shared_layout = (sample["inherited"] and match["layout"] and sample["layout"] == match["layout"])
            if (same_slide or shared_layout) and all(abs(a-b) <= .004 for a,b in zip(match["bounds"], sample["bounds"])):
                match.update(basis="supplied_template", source_slide=sample["slide"])
                break
        else:
            findings.append({"kind":"unrequested_full_width_subtitle_rule", **match})
    return findings, {"performed":True,"passed":not findings,"matched_rules":matches,
                      "checked_slides":len(parts),"template_sha256":source_hash}
