"""Helpers for parsing and summarizing Lark Slides <masters> XML and layoutId bindings."""
from __future__ import annotations

from collections import Counter
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) and "}" in tag else str(tag)


def _float_attr(elem: ET.Element, name: str) -> float | None:
    val = elem.get(name)
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _collect_styled_spans(elem: ET.Element) -> list[tuple[str, str]]:
    spans: list[tuple[str, str]] = []
    for sub in elem.iter():
        if not isinstance(sub.tag, str) or _local(sub.tag) != "span":
            continue
        txt = (sub.text or "").strip()
        if not txt:
            continue
        color = (sub.get("color") or "").strip()
        spans.append((txt, color))
    return spans


def _extract_top_header_band_bottom_y(elem: ET.Element, canvas_h: float | None) -> float | None:
    limit_y = (canvas_h * 0.22) if (canvas_h and canvas_h > 0) else 160.0
    max_bottom: float | None = None
    for sub in elem.iter():
        if not isinstance(sub.tag, str) or _is_placeholder(sub):
            continue
        tag = _local(sub.tag)
        if tag == "line":
            sy, ey = _float_attr(sub, "startY"), _float_attr(sub, "endY")
            sx, ex = _float_attr(sub, "startX"), _float_attr(sub, "endX")
            if sy is not None and ey is not None and abs(sy - ey) <= 4.0 and max(sy, ey) <= limit_y:
                if sx is not None and ex is not None and abs(ex - sx) >= 120.0:
                    b = round(max(sy, ey), 1)
                    max_bottom = b if max_bottom is None else max(max_bottom, b)
            continue
        if tag not in ("shape", "img", "embed"):
            continue
        y, h, w = _float_attr(sub, "topLeftY"), _float_attr(sub, "height"), _float_attr(sub, "width")
        if y is None or h is None or h <= 0 or h > limit_y:
            continue
        bottom = y + h
        if y <= 45.0 and bottom <= limit_y and (w is None or w >= 40.0):
            b = round(bottom, 1)
            max_bottom = b if max_bottom is None else max(max_bottom, b)
    return max_bottom


def _extract_fill_summary(node: ET.Element | None) -> dict[str, Any] | None:
    if node is None:
        return None
    for child in node.iter():
        tag = _local(child.tag)
        if tag == "fillColor":
            color = (child.get("color") or "").strip()
            if color:
                return {"kind": "color", "value": color}
        if tag == "fillImg":
            src = (child.get("src") or "").strip()
            if src:
                alpha = child.get("alpha")
                out: dict[str, Any] = {"kind": "image", "src": src}
                if alpha is not None:
                    out["alpha"] = alpha
                return out
    return None


def _is_placeholder(elem: ET.Element) -> bool:
    return (elem.get("placeholder") or "").strip().lower() in ("true", "1")


def _extract_text_preview(elem: ET.Element) -> str:
    parts = [t.strip() for t in elem.itertext() if t and t.strip()]
    return " ".join(parts)[:80]


def _summarize_record_elements(data_node: ET.Element | None, canvas_h: float | None = None) -> dict[str, Any]:
    static_elements: list[dict[str, Any]] = []
    static_texts: list[str] = []
    styled_spans: list[tuple[str, str]] = []
    placeholders: list[dict[str, Any]] = []
    image_tokens: list[str] = []
    top_band_bottom_y: float | None = None
    if data_node is None:
        return {
            "static_count": 0,
            "placeholder_count": 0,
            "static_elements": static_elements,
            "static_texts": static_texts,
            "styled_spans": styled_spans,
            "top_band_bottom_y": None,
            "placeholders": placeholders,
            "image_tokens": image_tokens,
        }

    for elem in data_node:
        if not isinstance(elem.tag, str):
            continue
        tag = _local(elem.tag)
        for sub in elem.iter():
            if not isinstance(sub.tag, str):
                continue
            sub_tag = _local(sub.tag)
            if sub_tag in ("img", "fillImg"):
                src = (sub.get("src") or "").strip()
                if src and not src.startswith("@") and not src.startswith("http") and src not in image_tokens:
                    image_tokens.append(src)
        bbox = {
            k: elem.get(attr)
            for k, attr in (("x", "topLeftX"), ("y", "topLeftY"), ("w", "width"), ("h", "height"))
            if elem.get(attr) is not None
        }
        if _is_placeholder(elem):
            ph_info: dict[str, Any] = {"tag": tag}
            if elem.get("type"):
                ph_info["type"] = elem.get("type")
            content = next((c for c in elem if isinstance(c.tag, str) and _local(c.tag) == "content"), None)
            if content is not None and content.get("textType"):
                ph_info["text_type"] = content.get("textType")
            if bbox:
                ph_info["bbox"] = bbox
            preview = _extract_text_preview(elem)
            if preview:
                ph_info["preview"] = preview
            placeholders.append(ph_info)
        else:
            elem_band = _extract_top_header_band_bottom_y(elem, canvas_h)
            if elem_band is not None:
                top_band_bottom_y = elem_band if top_band_bottom_y is None else max(top_band_bottom_y, elem_band)
            styled_spans.extend(_collect_styled_spans(elem))
            st_info: dict[str, Any] = {"tag": tag}
            if elem.get("type"):
                st_info["type"] = elem.get("type")
            if bbox:
                st_info["bbox"] = bbox
            fill = _extract_fill_summary(elem)
            if fill:
                st_info["fill"] = fill
            preview = _extract_text_preview(elem)
            if preview:
                st_info["text"] = preview
                if preview not in static_texts:
                    static_texts.append(preview)
            static_elements.append(st_info)

    return {
        "static_count": len(static_elements),
        "placeholder_count": len(placeholders),
        "static_elements": static_elements[:20],
        "static_texts": static_texts[:10],
        "styled_spans": styled_spans,
        "top_band_bottom_y": top_band_bottom_y,
        "placeholders": placeholders,
        "image_tokens": image_tokens,
    }


def _extract_highlighted_static_texts(styled_spans: list[tuple[str, str]]) -> list[str]:
    colored = [(t, c) for t, c in styled_spans if t and c]
    if len(colored) < 3:
        return []
    color_counts = Counter(c for _, c in colored)
    if len(color_counts) < 2:
        return []
    dominant_color, dominant_count = color_counts.most_common(1)[0]
    if dominant_count < 2:
        return []
    out: list[str] = []
    for txt, col in colored:
        if col != dominant_color and txt not in out:
            out.append(txt)
    return out[:4]


def parse_masters_xml(
    master_xml: str | None,
    slides_meta: list[dict[str, Any]] | None = None,
    canvas_h: float | None = None,
) -> dict[str, Any]:
    """Parse `<masters>` XML and slide `layout_id` usage into a compact JSON index."""
    slide_layout_map: dict[int, str] = {}
    layout_used_by: dict[str, list[int]] = {}
    for item in slides_meta or []:
        snum = item.get("slide_num")
        lid = (item.get("layout_id") or "").strip()
        if isinstance(snum, int) and lid:
            slide_layout_map[snum] = lid
            layout_used_by.setdefault(lid, [])
            if snum not in layout_used_by[lid]:
                layout_used_by[lid].append(snum)

    if not master_xml or not isinstance(master_xml, str) or not master_xml.strip():
        return {
            "available": False,
            "masters_count": 0,
            "layouts_count": 0,
            "masters": [],
            "layouts": [],
            "slide_layout_map": {str(k): v for k, v in sorted(slide_layout_map.items())},
            "image_tokens": [],
        }

    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", master_xml, re.I):
        raise ValueError("DTD/ENTITY declarations are unsupported in master_xml")

    root = ET.fromstring(master_xml)
    if _local(root.tag) != "masters":
        raise ValueError(f"Expected <masters> root, got <{_local(root.tag)}>")

    masters: list[dict[str, Any]] = []
    layouts: list[dict[str, Any]] = []
    all_tokens: list[str] = []

    def _collect_token(tok: str | None) -> None:
        if tok and not tok.startswith("@") and not tok.startswith("http") and tok not in all_tokens:
            all_tokens.append(tok)

    for child in root:
        if not isinstance(child.tag, str):
            continue
        kind = _local(child.tag)
        if kind not in ("master", "layout"):
            continue
        rec_id = (child.get("id") or "").strip()
        style_node = next((c for c in child if isinstance(c.tag, str) and _local(c.tag) == "style"), None)
        data_node = next((c for c in child if isinstance(c.tag, str) and _local(c.tag) == "data"), None)
        bg = _extract_fill_summary(style_node)
        if bg and bg.get("kind") == "image":
            _collect_token(bg.get("src"))
        summary = _summarize_record_elements(data_node, canvas_h=canvas_h)
        for tok in summary["image_tokens"]:
            _collect_token(tok)
        highlighted = _extract_highlighted_static_texts(summary["styled_spans"])

        entry: dict[str, Any] = {
            "id": rec_id,
            "background": bg,
            "static_count": summary["static_count"],
            "placeholder_count": summary["placeholder_count"],
            "static_texts": summary["static_texts"],
            "highlighted_static_texts": highlighted,
            "top_band_bottom_y": summary["top_band_bottom_y"],
            "static_elements": summary["static_elements"],
            "placeholders": summary["placeholders"],
            "image_tokens": summary["image_tokens"],
        }
        if kind == "master":
            masters.append(entry)
        else:
            entry["master_id"] = (child.get("masterId") or "").strip() or None
            entry["used_by_slides"] = sorted(layout_used_by.get(rec_id, []))
            layouts.append(entry)

    master_by_id = {m["id"]: m for m in masters if m.get("id")}
    for lay in layouts:
        mid = lay.get("master_id")
        parent = master_by_id.get(mid or "")
        inherited_texts = list(lay.get("static_texts", []))
        if parent:
            for t in parent.get("static_texts", []):
                if t not in inherited_texts:
                    inherited_texts.append(t)
        lay["effective_static_texts"] = inherited_texts[:12]
        eff_band = lay.get("top_band_bottom_y")
        if parent and parent.get("top_band_bottom_y") is not None:
            p_band = parent["top_band_bottom_y"]
            eff_band = p_band if eff_band is None else max(eff_band, p_band)
        lay["effective_top_band_bottom_y"] = eff_band
        lay["effective_has_visuals"] = bool(
            lay.get("static_count", 0) > 0
            or (lay.get("background") and lay["background"].get("value") != "rgba(255, 255, 255, 1)")
            or (parent and (parent.get("static_count", 0) > 0
                            or (parent.get("background") and parent["background"].get("value") != "rgba(255, 255, 255, 1)")))
        )

    return {
        "available": True,
        "masters_count": len(masters),
        "layouts_count": len(layouts),
        "masters": masters,
        "layouts": layouts,
        "slide_layout_map": {str(k): v for k, v in sorted(slide_layout_map.items())},
        "image_tokens": all_tokens,
    }


def inject_slide_layout_id(xml_text: str, layout_id: str | None) -> str:
    """Ensure top-level <slide> carries layoutId if missing and layout_id is non-empty."""
    lid = (layout_id or "").strip()
    if not lid or not xml_text:
        return xml_text
    m = re.search(r"<slide\b([^>]*)>", xml_text)
    if not m:
        return xml_text
    attrs = m.group(1)
    if re.search(r"\blayoutId\s*=", attrs):
        return xml_text
    if attrs.endswith("/"):
        new_open = f'<slide{attrs[:-1]} layoutId="{lid}"/>'
    else:
        new_open = f'<slide{attrs} layoutId="{lid}">'
    return xml_text[: m.start()] + new_open + xml_text[m.end() :]

