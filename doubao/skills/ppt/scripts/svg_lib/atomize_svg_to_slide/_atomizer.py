"""Convert SVG once, then apply the shared native / SVG output budget."""

from __future__ import annotations

import math
import re
from os import PathLike, fsdecode
from pathlib import Path
from typing import NamedTuple

from . import _budget
from ._compound import graphic_count, merge_outputs, parse_outputs, render_groups
from ._config import _CFG
from ._convert import (
    convert_circle,
    convert_ellipse,
    convert_line,
    convert_path,
    convert_polygon,
    convert_polyline,
    convert_rect,
    convert_text,
)
from ._geometry import number
from ._paint import _apply_opacity
from ._scale import _font_scale_ratio
from ._svg_input import iter_atoms, parse_svg


class Conversion(NamedTuple):
    groups: list
    sources: list
    definitions: str
    viewport: list
    graphics: int


def _adjusted_text(element, nodes):
    """Adjusted native text must fall back together, avoiding mixed font/layout policies."""
    if len(nodes) != 1 or nodes[0].get("type") != "text":
        return False
    content = nodes[0].find("content")
    natural = number(element.get("font-size", "16")) * _font_scale_ratio()
    family = element.get("font-family", "").split(",")[0].strip(" '\"").casefold()
    native_family = content.get("fontFamily", "").split(",")[0].strip(" '\"").casefold()
    expected_color = _apply_opacity(element.get("fill", "#000000"), number(element.get("fill-opacity", "1")))
    return bool(
        len(element)
        or element.get("data-atom-angle") not in (None, "0")
        or element.get("data-atom-flip-y") == "true"
        or not math.isclose(_CFG["slide_w"] / _CFG["svg_w"], _CFG["slide_h"] / _CFG["svg_h"])
        or not math.isclose(float(content.get("fontSize")), natural, rel_tol=1e-5, abs_tol=1e-4)
        or family != native_family
        or content.get("color") != expected_color
        or content.get("letterSpacing") not in (None, "0")
    )


def _convert_svg(source_text, source_name="", diagnostics=None):
    """Return existing SML groups and their normalized source provenance; no budget or I/O."""
    root, defs = parse_svg(source_text)
    viewport = [float(n) for n in root.get("viewBox", f"0 0 {_CFG['svg_w']} {_CFG['svg_h']}").replace(",", " ").split()]
    parts, outputs, boundaries, sources, metadata = [], [], [], [], {}
    graphics = 0
    if diagnostics is not None:
        diagnostics.clear()
        diagnostics.update(
            source=source_name,
            objects=[],
            output_count=0,
            mapping={k: _CFG[k] for k in ("svg_w", "svg_h", "slide_x0", "slide_y0", "slide_w", "slide_h")},
        )
    converters = {
        "rect": convert_rect,
        "line": convert_line,
        "text": convert_text,
        "path": convert_path,
        "polygon": convert_polygon,
        "polyline": convert_polyline,
        "circle": convert_circle,
        "ellipse": convert_ellipse,
    }
    for name, tag in iter_atoms(root, defs, observer=metadata.update):
        font_policy = {} if diagnostics is not None and name == "text" else None
        if name == "_embed":
            from ._effects import svg_embed

            fragment = svg_embed(tag, defs, viewport)
        elif font_policy is not None:
            fragment = convert_text(tag, all_defs=defs, _font_policy=font_policy)
        else:
            fragment = converters[name](tag, all_defs=defs)
        nodes = parse_outputs(fragment)
        # Drawing's native text already uses this default. Carry it into the
        # fallback source too, so native and SVG regions share the same font.
        if name == "text" and root.get("data-drawing-lib") == "1" and _CFG.get("default_font_family"):
            metadata["element"].attrib.setdefault("font-family", _CFG["default_font_family"])
        parts.append(fragment)
        outputs.append(nodes)
        boundaries.append(metadata["merge_blocked"])
        sources.append(dict(metadata, outputs=nodes, unsafe_text=_adjusted_text(metadata["element"], nodes)))
        graphics += graphic_count(nodes)
        if diagnostics is not None:
            from ._diagnostics import record_atom

            record_atom(diagnostics, metadata, tag, defs, fragment, viewport, font_policy=font_policy, outputs=nodes)
    regions = [source["budget_group"] for source in sources]
    return Conversion(merge_outputs(parts, outputs, boundaries, regions), sources, defs, viewport, graphics)


def atomize_svg_to_slide(
    svg_path: str | PathLike,
    *,
    diagnostics=None,
    allow_svg_fallback: bool = True,
) -> str:
    """Convert SVG to native objects; large outputs use local SVG regions before whole SVG."""
    if diagnostics is not None and not isinstance(diagnostics, dict):
        raise TypeError("diagnostics must be a dict or None")
    if not isinstance(svg_path, Path):
        svg_path = Path(fsdecode(svg_path))
    source_text = svg_path.read_text(encoding="utf-8")
    if diagnostics is None and allow_svg_fallback and 'data-chart-lib="1"' in source_text[:600]:
        from ..chart_split import split_chart_svg

        vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', source_text).group(1).replace(",", " ").split()]
        sx, sy = _CFG["slide_w"] / _CFG["svg_w"], _CFG["slide_h"] / _CFG["svg_h"]
        return split_chart_svg(
            source_text,
            x=_CFG["slide_x0"] + vb[0] * sx,
            y=_CFG["slide_y0"] + vb[1] * sy,
            width=vb[2] * sx,
            height=vb[3] * sy,
            allow_svg_fallback=allow_svg_fallback,
        )
    converted = _convert_svg(source_text, str(svg_path), diagnostics)
    parts, final_outputs, mapping = render_groups(converted.groups)
    before, after_merge, svg_indices = len(mapping), len(final_outputs), set()
    if allow_svg_fallback and _budget.needs_fit(before, final_outputs):
        chunks = _budget.make_chunks(converted.groups, converted.sources, converted.definitions, converted.viewport)
        whole = _budget._wrap(chunks)
        parts, final_outputs, mapping, svg_indices = _budget.render(_budget.fit(chunks, whole))
        _budget.emit_notice(max(before, after_merge), final_outputs)
    if diagnostics is not None:
        from ._diagnostics import record_outputs

        record_outputs(diagnostics, final_outputs, mapping, converted.graphics, after_merge, svg_indices)
    return '<slide xmlns="https://www.larkoffice.com/sml/2.0"><data>' + "".join(parts) + "</data></slide>"
