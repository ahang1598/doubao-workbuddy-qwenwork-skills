"""Declared screen-space layout checks; this is not a visual or full-frame audit.

Feed bounds measured during rendering, or generated from the same coordinates
used to draw. Hand-written ideal bounds cannot verify the rendered layout.
All coordinates and the 0.5 px tolerance use final output pixels.
"""

import math
import re
import unicodedata

TOLERANCE_PX = 0.5
_ANCHORS = {
    "top-left": (0, 0), "top": (0.5, 0), "top-right": (1, 0),
    "left": (0, 0.5), "center": (0.5, 0.5), "right": (1, 0.5),
    "bottom-left": (0, 1), "bottom": (0.5, 1), "bottom-right": (1, 1),
    "top-center": (0.5, 0), "left-center": (0, 0.5),
    "right-center": (1, 0.5), "bottom-center": (0.5, 1),
}


class LayoutError(ValueError):
    """Stop the current render while retaining machine-readable failures."""

    def __init__(self, report):
        self.report = report
        super().__init__("; ".join(error["message"] for error in report["errors"]))


def _finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def assert_text_content(expected, rendered):
    """Validate draw-list strings in reading order, not an independent copy."""
    if not isinstance(expected, str) or not isinstance(rendered, list) or not all(isinstance(s, str) for s in rendered):
        raise ValueError("text audit requires source text and actual rendered strings")
    normalize = lambda s: re.sub(r"\s+", "", unicodedata.normalize("NFC", s))
    if normalize(expected) != normalize("".join(rendered)):
        raise ValueError("rendered text is missing, changed, duplicated or in the wrong reading order")
    return True


def _valid_box(box):
    if not isinstance(box, dict):
        return False
    if not all(_finite(box.get(key)) for key in ("x", "y", "width", "height")):
        return False
    return (box["width"] >= 0 and box["height"] >= 0
            and _finite(box["x"] + box["width"])
            and _finite(box["y"] + box["height"]))


def anchor_box(parent, size, anchor="center", offset_x=0, offset_y=0):
    """Place a child relative to its parent's current final-pixel bounds.

    The parent may carry extra metadata. The returned bounds intentionally do
    not copy an id; assign a stable child id when declaring the frame's boxes.
    """
    if not _valid_box(parent):
        raise ValueError("parent must have finite x/y and non-negative width/height")
    if (not isinstance(size, dict)
            or not all(_finite(size.get(key)) and size[key] >= 0
                       for key in ("width", "height"))):
        raise ValueError("size must have finite, non-negative width and height")
    if not isinstance(anchor, str) or anchor not in _ANCHORS:
        raise ValueError("unknown anchor: %r" % (anchor,))
    if not _finite(offset_x) or not _finite(offset_y):
        raise ValueError("offsets must be finite numbers")
    ax, ay = _ANCHORS[anchor]
    box = {
        "x": parent["x"] + (parent["width"] - size["width"]) * ax + offset_x,
        "y": parent["y"] + (parent["height"] - size["height"]) * ay + offset_y,
        "width": size["width"], "height": size["height"],
    }
    if not _valid_box(box):
        raise ValueError("anchored coordinates exceed finite numeric range")
    return box


def _padding(value):
    if isinstance(value, dict):
        sides = {key: value.get(key, 0) for key in ("top", "right", "bottom", "left")}
    elif _finite(value):
        sides = {key: value for key in ("top", "right", "bottom", "left")}
    else:
        return None
    return sides if all(_finite(amount) and amount >= 0 for amount in sides.values()) else None


def _contained(child, parent, padding=0):
    p = _padding(padding)
    if parent["width"] < p["left"] + p["right"] or parent["height"] < p["top"] + p["bottom"]:
        return False
    tol = TOLERANCE_PX
    return (child["x"] >= parent["x"] + p["left"] - tol
            and child["y"] >= parent["y"] + p["top"] - tol
            and child["x"] + child["width"] <= parent["x"] + parent["width"] - p["right"] + tol
            and child["y"] + child["height"] <= parent["y"] + parent["height"] - p["bottom"] + tol)


def check_layout_frame(frame):
    """Return structured failures for explicitly declared bounds/relationships.

    Intentional overlap is legal unless a separation is declared. Invisible
    boxes skip geometric relationships but still require valid bounds/ids and
    references. allowOutside with a non-empty reason skips viewport containment
    only; it does not waive child-parent containment, declared anchor positions
    or explicit separations. Anchors bind position within a parent even when a
    detached child still fits inside the parent rectangle.
    """
    errors = []
    checked_ids = []
    checks = 0

    def fail(code, message, *ids):
        error = {"code": code, "message": message}
        if ids:
            error["ids"] = list(ids)
        errors.append(error)

    def result():
        return {"ok": not errors, "coverage": "declared-only",
                "checkedIds": checked_ids, "checkCount": checks,
                "errors": errors}

    if not isinstance(frame, dict):
        fail("invalid_frame", "frame must be an object")
        return result()
    viewport = frame.get("viewport")
    viewport_ok = (isinstance(viewport, dict)
                   and all(_finite(viewport.get(key)) and viewport[key] > 0
                           for key in ("width", "height")))
    if not viewport_ok:
        fail("invalid_viewport", "viewport requires finite positive width/height")
    else:
        viewport = {"x": 0, "y": 0, "width": viewport["width"], "height": viewport["height"]}
    boxes = frame.get("boxes")
    if not isinstance(boxes, list):
        fail("invalid_boxes", "boxes must be an array")
        boxes = []
    declared = {}
    valid = {}
    for index, box in enumerate(boxes):
        if not isinstance(box, dict):
            fail("invalid_box", "box[%d] must be an object" % index)
            continue
        box_id = box.get("id")
        if not isinstance(box_id, str) or not box_id.strip():
            fail("invalid_id", "box[%d] requires a non-empty string id" % index)
            continue
        if box_id in declared:
            fail("duplicate_id", "duplicate box id: " + box_id, box_id)
            continue
        declared[box_id] = box
        if not _valid_box(box):
            fail("invalid_bounds", "box bounds must be finite; dimensions must be non-negative", box_id)
            continue
        valid[box_id] = box
        if "expectedText" in box or "renderedText" in box:
            checks += 1
            try:
                assert_text_content(box.get("expectedText"), box.get("renderedText"))
            except ValueError as error:
                fail("text_content_mismatch", str(error), box_id)
        if box.get("visible", True) is not False:
            checked_ids.append(box_id)
        checks += 1
        for flag in ("visible", "allowOutside"):
            if flag in box and not isinstance(box[flag], bool):
                fail("invalid_flag", flag + " must be boolean", box_id)
        if box.get("allowOutside") is True:
            reason = box.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                fail("missing_outside_reason", "allowOutside requires a non-empty reason", box_id)
        if box.get("visible", True) is not False and viewport_ok and box.get("allowOutside") is not True:
            checks += 1
            if not _contained(box, viewport):
                fail("outside_viewport", "box extends outside viewport", box_id)

    for group, keys in (("containments", ("child", "parent")),
                        ("anchors", ("child", "parent")),
                        ("separations", ("a", "b"))):
        relations = frame.get(group, [])
        if not isinstance(relations, list):
            fail("invalid_relations", group + " must be an array")
            continue
        for index, relation in enumerate(relations):
            if not isinstance(relation, dict):
                fail("invalid_relation", "%s[%d] must be an object" % (group, index))
                continue
            ids = [relation.get(key) for key in keys]
            refs_ok = True
            for key, box_id in zip(keys, ids):
                if not isinstance(box_id, str) or box_id not in declared:
                    fail("missing_reference", "%s[%d].%s must reference a declared box" % (group, index, key))
                    refs_ok = False
            padding = relation.get("padding", 0)
            if group == "containments" and _padding(padding) is None:
                fail("invalid_padding", "containment padding must be a non-negative number or top/right/bottom/left object")
                continue
            if group == "anchors":
                anchor = relation.get("anchor", "center")
                offset_x, offset_y = relation.get("offsetX", 0), relation.get("offsetY", 0)
                if (not isinstance(anchor, str) or anchor not in _ANCHORS
                        or not _finite(offset_x) or not _finite(offset_y)):
                    fail("invalid_anchor", "anchor must be a supported name with finite offsetX/offsetY")
                    continue
            if not refs_ok or not all(box_id in valid for box_id in ids):
                continue
            first, second = (valid[box_id] for box_id in ids)
            if first.get("visible", True) is False or second.get("visible", True) is False:
                continue
            checks += 1
            if group == "containments":
                if not _contained(first, second, padding):
                    fail("outside_container", "child extends outside its declared parent/padding", *ids)
            elif group == "anchors":
                try:
                    expected = anchor_box(second, first, anchor, offset_x, offset_y)
                except ValueError as exc:
                    fail("invalid_anchor", str(exc), *ids)
                    continue
                if (abs(first["x"] - expected["x"]) > TOLERANCE_PX
                        or abs(first["y"] - expected["y"]) > TOLERANCE_PX):
                    fail("anchor_mismatch", "child differs from its declared parent anchor/offset", *ids)
            else:
                overlap_x = min(first["x"] + first["width"], second["x"] + second["width"]) - max(first["x"], second["x"])
                overlap_y = min(first["y"] + first["height"], second["y"] + second["height"]) - max(first["y"], second["y"])
                if overlap_x > TOLERANCE_PX and overlap_y > TOLERANCE_PX:
                    fail("forbidden_overlap", "explicitly separated boxes overlap", *ids)
    return result()


def assert_layout_frame(frame):
    """Validate declared layout; raise LayoutError with .report on failure."""
    report = check_layout_frame(frame)
    if not report["ok"]:
        raise LayoutError(report)
    return report
