"""Compact native graphics while preserving paint dependencies."""

from __future__ import annotations

import copy
import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from itertools import chain
from typing import NamedTuple

from ._bounds import path_bounds
from ._config import _CFG
from ._geometry import arc_to_cubics, fmt, path_segments
from ._gradient import _rgba

# Align the trigger with the page lint's 500-object boundary, not a latency guarantee.
# PPE editing/write timings and the final composed page still require validation.
GRAPHICS_THRESHOLD = 500
# Only large conversions use this final budget; small SVGs keep their output.
OUTPUT_BUDGET = 128
# Slide units, covering antialiasing and native coordinate rounding.
_VISUAL_MARGIN = 1.0
# Bound pairwise checks and path construction independently of SVG size.
_MAX_GROUP_SIZE = 128
# Bound work in crowded cells; closing a region preserves source paint order.
_MAX_SPATIAL_CHECKS = 256


@dataclass
class _Candidate:
    node: ET.Element
    style: tuple
    box: tuple
    visible: tuple
    commands: list | None
    paint: tuple | None


class _Placement(NamedTuple):
    candidate: _Candidate
    level: int
    batch: int


class _Batch(NamedTuple):
    level: int
    members: list


class MergeGroup(NamedTuple):
    xml: str
    nodes: list
    mapping: tuple
    priority: int


def parse_outputs(fragment):
    return list(ET.fromstring("<data>" + fragment + "</data>"))


def graphic_count(outputs):
    return sum(
        node.tag in ("line", "polyline") or node.tag == "shape" and node.get("type") not in ("text", "image")
        for node in outputs
    )


def _commands(d, dx=0, dy=0):
    """Use the existing arc conversion and absolute path grammar in slide space."""
    result = []
    x = y = sx = sy = 0.0
    for op, values in path_segments(d):
        segments = arc_to_cubics(x, y, *values) if op == "A" else [(op, values)]
        for kind, coords in segments:
            result.append((kind, [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(coords)]))
        if values:
            x, y = values[-2:]
        if op == "M":
            sx, sy = x, y
        elif op == "Z":
            x, y = sx, sy
    return result


def _path_text(commands, x=0, y=0):
    return " ".join(
        op + (" " + " ".join(fmt(v - (x if i % 2 == 0 else y)) for i, v in enumerate(values)) if values else "")
        for op, values in commands
    )


def _paint_style(node):
    """Return matching paint only when compound paths can preserve its behavior."""
    border = node.find("border")
    fill = node.find("fill")
    if border is None or any(child.tag not in ("border", "fill") for child in node):
        return None
    if border.get("dashArray", "solid") != "solid":
        return None
    if fill is None:
        fill = ET.fromstring('<fill><fillColor color="rgba(0,0,0,0)"/></fill>')
    if any(child.tag != "fillColor" for child in fill):
        return None
    paints = [child.get("color", "") for child in fill.iter()] + [border.get("color", "")]
    if any("gradient" in paint.lower() or "url(" in paint.lower() for paint in paints):
        return None
    return ET.tostring(fill), tuple(sorted(border.attrib.items())), float(node.get("alpha", "1"))


def _candidate(node):
    """Read geometry/paint already emitted by converters, without converting SVG again."""
    kind = node.get("type") if node.tag == "shape" else node.tag
    if kind not in ("line", "rect", "ellipse", "custom"):
        return None
    geometry = {"type", "topLeftX", "topLeftY", "width", "height", "path", "alpha"}
    if kind == "line":
        geometry = {"startX", "startY", "endX", "endY"}
    if set(node.attrib) - geometry:
        return None  # Rotation, preset handles, IDs or other independent behavior.
    style = _paint_style(node)
    if style is None:
        return None
    border = node.find("border")
    commands = None
    if kind == "line":
        x1, y1, x2, y2 = (float(node.get(k)) for k in ("startX", "startY", "endX", "endY"))
        box = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    else:
        x, y, w, h = (float(node.get(k)) for k in ("topLeftX", "topLeftY", "width", "height"))
        if kind == "custom":
            commands = _commands(node.get("path"), x, y)
            box = path_bounds(commands)
            if box is None:
                return None
        else:
            box = (x, y, x + w, y + h)
    width = float(border.get("width", "0"))
    extent = width / 2 if kind == "ellipse" else width
    if kind == "custom" and border.get("lineJoin", "miter") == "miter":
        extent = max(extent, width * float(border.get("miterLimit", "8")) / 2)
    pad = extent + _VISUAL_MARGIN
    visible = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
    return _Candidate(node, style, box, visible, commands, _single_paint(node))


def _overlap(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _shape_commands(candidate):
    """Expand only the geometry of an accepted merge group."""
    if candidate.commands is not None:
        return candidate.commands
    item = candidate.node
    if item.tag == "line":
        return [
            ("M", [float(item.get("startX")), float(item.get("startY"))]),
            ("L", [float(item.get("endX")), float(item.get("endY"))]),
        ]
    left, top, right, bottom = candidate.box
    if item.get("type") == "rect":
        return [("M", [left, top]), ("L", [right, top]), ("L", [right, bottom]), ("L", [left, bottom]), ("Z", [])]
    rx, ry, cy = (right - left) / 2, (bottom - top) / 2, (top + bottom) / 2
    return [
        ("M", [left, cy]),
        *arc_to_cubics(left, cy, rx, ry, 0, 1, 0, right, cy),
        *arc_to_cubics(right, cy, rx, ry, 0, 1, 0, left, cy),
        ("Z", []),
    ]


def _merged(candidates):
    boxes = [candidate.box for candidate in candidates]
    x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    first = candidates[0]
    border = first.node.find("border")
    # Keep open paths nondegenerate without joining any subpaths.
    gutter = max(float(border.get("width", "0")) / 2, 0.1)
    x, y, right, bottom = x - gutter, y - gutter, right + gutter, bottom + gutter
    node = ET.Element(
        "shape",
        {
            "type": "custom",
            "topLeftX": fmt(x),
            "topLeftY": fmt(y),
            "width": fmt(right - x),
            "height": fmt(bottom - y),
            "path": _path_text([command for candidate in candidates for command in _shape_commands(candidate)], x, y),
        },
    )
    alpha = first.style[2]
    if alpha != 1:
        node.set("alpha", fmt(alpha))
    fill = first.node.find("fill")
    node.append(
        copy.deepcopy(fill) if fill is not None else ET.fromstring('<fill><fillColor color="rgba(0,0,0,0)"/></fill>')
    )
    node.append(copy.deepcopy(border))
    return node


def _single_paint(node):
    """One solid color commutes under alpha compositing; fill+stroke need ordering."""
    colors = set()
    for paint in (node.find("fill/fillColor"), node.find("border")):
        if paint is None or (paint.tag == "border" and float(paint.get("width", "0")) <= 0):
            continue
        try:
            color = _rgba(paint.get("color", ""))
        except ValueError:
            return None  # Keep overlapping objects in source order when the color is unknown.
        if color[3] > 0:
            colors.add(color[:3])
    return colors.pop() if len(colors) == 1 else None


class _SpatialIndex:
    """Per-region ink boxes; a coarse grid avoids scanning the whole SVG per atom."""

    def __init__(self, cell=None):
        self.cell = cell or max(abs(_CFG["slide_w"]), abs(_CFG["slide_h"]), 64) / 64
        self.entries = []
        self.buckets = defaultdict(list)
        self.large = []

    def cells(self, box):
        x0, y0, x1, y1 = (math.floor(v / self.cell) for v in box)
        if (x1 - x0 + 1) * (y1 - y0 + 1) > 256:
            return None
        return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]

    def overlaps(self, box, max_checks=None):
        """Return overlaps, or None when the caller must close a bounded merge region."""
        cells = self.cells(box)
        indices = (
            range(len(self.entries))
            if cells is None
            else chain(self.large, *(self.buckets.get(cell, ()) for cell in cells))
        )
        seen, result = set(), []
        for index in indices:
            if index in seen:
                continue
            seen.add(index)
            if max_checks is not None and len(seen) > max_checks:
                return None
            bounds, payload = self.entries[index]
            if _overlap(box, bounds):
                result.append(payload)
        return result

    def add(self, box, payload):
        index = len(self.entries)
        self.entries.append((box, payload))
        cells = self.cells(box)
        if cells is None:
            self.large.append(index)
        else:
            for cell in cells:
                self.buckets[cell].append(index)


def _pack_region(entries):
    """Batch commuting paints; overlapping noncommuting paints remain in source order."""
    spatial = _SpatialIndex()
    groups = []
    available = defaultdict(list)
    packed = []
    for candidate, original in entries:
        overlaps = spatial.overlaps(candidate.visible, _MAX_SPATIAL_CHECKS)
        if overlaps is None or (
            overlaps and (candidate.paint is None or any(prior.paint is None for prior, _, _ in overlaps))
        ):
            # Close at paint boundaries or crowded lookups. Later candidates
            # remain after this region, preserving every required paint order.
            packed.extend(_ordered_groups(groups))
            spatial = _SpatialIndex()
            groups = []
            available.clear()
            overlaps = []
        level = max(
            (
                prior_level + 1
                for prior, prior_level, _ in overlaps
                if prior.paint != candidate.paint
            ),
            default=0,
        )
        blocked = {batch for _, _, batch in overlaps}
        key = (candidate.style, level)
        batch = next((i for i in available[key] if i not in blocked), None)
        if batch is None:
            batch = len(groups)
            groups.append(_Batch(level, []))
            available[key].append(batch)
        members = groups[batch].members
        members.append((candidate, original))
        spatial.add(candidate.visible, _Placement(candidate, level, batch))
        if len(members) == _MAX_GROUP_SIZE:
            available[key].remove(batch)
    return packed + _ordered_groups(groups)


def _ordered_groups(groups):
    return [group.members for group in sorted(groups, key=lambda group: (group.level, group.members[0][1]))]


def _preserved_group(fragment, nodes, offset, protected=False):
    protected = protected or any(set(n.attrib) & {"rotation", "flipX", "flipY", "presetHandlers", "id"} for n in nodes)
    priority = 2 if any(n.get("type") == "text" for n in nodes) else int(protected and any(n.tag != "embed" for n in nodes))
    return MergeGroup(fragment, nodes, tuple((offset + i, i) for i in range(len(nodes))), priority)


def merge_outputs(parts, atom_outputs, boundaries, regions=None):
    """Reduce model objects within reorderable regions, preserving protected fragments."""
    original = []
    offset = 0
    for fragment, nodes, blocked in zip(parts, atom_outputs, boundaries):
        original.append(_preserved_group(fragment, nodes, offset, blocked))
        offset += len(nodes)
    output_count = offset
    if output_count <= GRAPHICS_THRESHOLD:
        return original
    planned = []
    region = []
    offset = 0

    def flush():
        for members in _pack_region(region):
            candidates, indices = zip(*members)
            node = _merged(candidates) if len(members) > 1 else candidates[0].node
            planned.append(MergeGroup(ET.tostring(node, encoding="unicode"), [node],
                                      tuple((index, 0) for index in indices), int(candidates[0].paint is None)))
        region.clear()

    regions = regions if regions is not None else [None] * len(parts)
    previous_region = None
    for fragment, nodes, blocked, source_region in zip(parts, atom_outputs, boundaries, regions):
        if source_region is not previous_region:
            flush()
            previous_region = source_region
        candidates = [None if blocked else _candidate(node) for node in nodes]
        if not nodes or any(candidate is None for candidate in candidates):
            flush()
            planned.append(_preserved_group(fragment, nodes, offset, True))
        else:
            region.extend((candidate, offset + i) for i, candidate in enumerate(candidates))
        offset += len(nodes)
    flush()
    final_count = sum(len(group.nodes) for group in planned)
    if final_count >= output_count:
        priorities = {index: group.priority for group in planned for index, _ in group.mapping}
        return [group._replace(priority=max((priorities[i] for i, _ in group.mapping), default=0)) for group in original]
    return planned


def render_groups(planned):
    """Emit the plan and remap original source indices without changing protected XML."""
    rendered, final = [], []
    mapping = [0] * sum(len(group.mapping) for group in planned)
    for fragment, nodes, origins, _ in planned:
        start = len(final)
        rendered.append(fragment)
        for original, local in origins:
            mapping[original] = start + local
        final.extend(nodes)
    return rendered, final, mapping
