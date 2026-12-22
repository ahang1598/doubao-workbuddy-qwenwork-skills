#!/usr/bin/env python3
"""Inspect local Lark Slides XML.

Choose ``--mode summary|content|raw`` (default: summary).
Summary covers the full deck; content/raw support optional ``--slide-id`` selection.
All modes support ``--output`` files.
Content emits page text/data with separate speaker notes; summary/raw emit JSON.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple

try:
    from lxml import etree as LET
except ImportError:  # pragma: no cover - exercised only in stripped runtimes.
    LET = None


SML_NAMESPACE_SUFFIX = "/sml/2.0"
PREVIEW_LENGTH = 160


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def namespace_of(tag: str) -> str:
    if not tag.startswith("{") or "}" not in tag:
        return ""
    return tag[1:].split("}", 1)[0]


def sml_name(namespace: str, name: str) -> str:
    return f"{{{namespace}}}{name}" if namespace else name


def element_text(element: ET.Element) -> str:
    return " ".join(full_text(element).split())


def card_preview(blocks: list[str], budget: int) -> str:
    """Prefer complete blocks, but never spend the whole share on a short badge."""
    text = " ".join(blocks)
    if len(text) <= budget:
        return text
    prefix = ""
    for block in blocks:
        candidate = f"{prefix} {block}".strip()
        if len(candidate) >= budget:
            break
        prefix = candidate
    if not prefix or (prefix == blocks[0] and len(prefix) < budget // 2):
        prefix = text[: budget - 1].rstrip()
    return prefix + "…"


def preview_header(lines: list[str], blocks: list[ET.Element]) -> list[str]:
    """Omit only a small, isolated counter beside or above a prominent heading."""
    counters = [i for i, line in enumerate(lines) if re.fullmatch(r"\d+\s*/\s*\d+", line)]
    if len(counters) != 1 or len(lines) < 2:
        return lines
    i = counters[0]
    sizes = [max(font_sizes(block), default=0) for block in blocks]
    title = max(range(len(lines)), key=sizes.__getitem__)
    box, heading = bounds(blocks[i]), bounds(blocks[title])
    if (
        box
        and heading
        and 0 < 1.5 * sizes[i] <= sizes[title]
        and box.center_y <= heading.bottom
        and (box.right <= heading.x or box.x >= heading.right)
    ):
        return lines[:i] + lines[i + 1 :]
    return lines


def text_preview(groups: list[list[ET.Element]], texts: dict[ET.Element, str]) -> tuple[str | None, bool]:
    """Share the preview across identified columns, keeping whole blocks when possible."""
    chunks = [[" ".join(texts[b].split()) for b in group] for group in groups]
    parts = [" ".join(chunk) for chunk in chunks]
    separator = " | "
    full = separator.join(parts)
    if len(full) <= PREVIEW_LENGTH:
        return full or None, False

    columns = [i for i, chunk in enumerate(chunks) if len(chunk) > 1]
    if not columns:
        return full[: PREVIEW_LENGTH - 1].rstrip() + "…", True

    # reading_groups puts a single run of cards between the header and footer.
    # Reserve the headline first and give the footer only the space left over.
    first, end = columns[0], columns[-1] + 1
    header = preview_header(parts[:first], [group[0] for group in groups[:first]])
    footer = parts[end:]
    chunks, parts = chunks[first:end], parts[first:end]
    heading = header[0] + separator if header else ""
    remaining = PREVIEW_LENGTH - len(heading) - len(separator) * (len(parts) - 1)
    if remaining < 2 * len(parts):
        full = separator.join(header + parts + footer)
        return full[: PREVIEW_LENGTH - 1].rstrip() + "…", True

    # A separate number and title belong together. If both blocks per card
    # don't fit, avoid reserving a whole paragraph on cards without a number.
    minimum = [len(" ".join(chunk[:2])) + (len(chunk) > 2) for chunk in chunks]
    if sum(minimum) > remaining:
        for i, chunk in enumerate(chunks):
            if not chunk[0].split()[0].isnumeric():
                minimum[i] = len(chunk[0]) + 1
    if sum(minimum) > remaining:
        # Overlong titles still need a meaningful share before secondary text.
        minimum = [min(len(part), remaining // len(parts)) for part in parts]
    reserved = sum(minimum)
    for line in header[1:]:
        cost = len(line) + len(separator)
        if remaining - cost < reserved:
            break
        heading += line + separator
        remaining -= cost

    tail = separator.join(footer)
    # Keep a short footer when it fits alongside all the column headings.
    if tail and len(separator) + len(tail) <= min(remaining - reserved, remaining // (len(parts) + 1)):
        remaining -= len(separator) + len(tail)
        suffix = separator + tail
    else:
        suffix = ""
    for rank, i in enumerate(sorted(range(len(parts)), key=lambda i: len(parts[i]))):
        reserved -= minimum[i]
        share = remaining // (len(parts) - rank)
        budget = max(minimum[i], min(share, remaining - reserved))
        parts[i] = card_preview(chunks[i], budget)
        remaining -= len(parts[i])
    if tail and not suffix:
        limit = remaining - len(separator)
        if len(tail) <= limit:
            suffix = separator + tail
        elif limit >= 8:  # A one- or two-character footer fragment adds little context.
            suffix = separator + tail[: limit - 1].rstrip(" |") + "…"
    return heading + separator.join(parts) + suffix, True


def parse_document(input_path: Path) -> tuple[ET.Element, str, str, list[ET.Element]]:
    try:
        root = ET.parse(input_path).getroot()
    except (OSError, ET.ParseError, LookupError) as error:
        raise ValueError(f"无法解析 XML：{error}") from error
    return document_parts(root)


def document_parts(root: Any) -> tuple[Any, str, str, list[Any]]:
    """Keep page identity consistent across ElementTree and lxml readbacks."""
    namespace = namespace_of(root.tag)
    root_name = local_name(root.tag)
    # +xml-get --slide-id can return a standalone <slide> without xmlns.
    if not namespace.endswith(SML_NAMESPACE_SUFFIX) and not (root_name == "slide" and not namespace):
        raise ValueError("根元素缺少有效的 SML 2.0 namespace，仅单页 <slide> 可省略命名空间")
    if root_name == "presentation":
        slides = root.findall(f"./{{{namespace}}}slide")
    elif root_name == "slide":
        slides = [root]
    else:
        raise ValueError(f"不支持的根元素：{root_name!r}，预期 presentation 或 slide")
    if not slides:
        raise ValueError("XML 中没有找到根级 <slide>；请确认回读文件和 namespace 是否正确")
    return root, root_name, namespace, slides


class MediaIndex:
    """Number sources once per input, before filtering or reordering pages."""

    def __init__(self, root: ET.Element, slides: list[ET.Element], namespace: str):
        self.aliases: dict[str, str] = {}
        self.pages: dict[str, set[int]] = defaultdict(set)
        self.shared_ids: dict[str, list[str]] = defaultdict(list)
        self.backgrounds: dict[int, ET.Element] = {}
        self.fill_counts: Counter[int] = Counter()
        fill_tag = sml_name(namespace, "fillImg")
        image_tags = {sml_name(namespace, "img"), fill_tag}
        theme = root.find(f"./{{{namespace}}}theme/{{{namespace}}}background/{{{namespace}}}fillImg")
        for index, slide in enumerate(slides, 1):
            fill = slide.find(f"./{{{namespace}}}style/{{{namespace}}}fill")
            background = fill.find(fill_tag) if fill is not None else theme
            if background is not None:
                self.backgrounds[index] = background
                self._register(background, index)
                self.fill_counts[index] += 1
            data = slide.find(f"./{{{namespace}}}data")
            if data is not None:
                for node in data.iter():
                    if node.tag in image_tags:
                        self._register(node, index)
                        self.fill_counts[index] += node.tag == fill_tag

    def _register(self, node: ET.Element, index: int) -> None:
        if src := node.get("src", "").strip():
            alias = self.aliases.setdefault(src, f"A{len(self.aliases) + 1}")
            self.pages[alias].add(index)

    def reference(self, node: ET.Element) -> str:
        alias = self.aliases.get(node.get("src", "").strip())
        if not alias:
            return "@?"
        return f"@{alias}" + (" shared" if len(self.pages[alias]) > 1 else "")

    def usage(self, slide_count: int) -> dict[str, Any]:
        shared = {}
        for alias, pages in self.pages.items():
            if len(pages) > 1:
                entry = {"pages": "all" if len(pages) == slide_count else sorted(pages)}
                if alias in self.shared_ids:
                    entry["repeated_image_ids"] = self.shared_ids[alias]
                shared[alias] = entry
        return {"unique_sources": len(self.aliases), "shared_assets": shared}


def image_signature(node: ET.Element) -> tuple:
    """Ignore attribute order and indentation, but compare crop, position and all other properties."""
    return (
        node.tag,
        sorted(node.attrib.items()),
        (node.text or "").strip(),
        [(image_signature(child), (child.tail or "").strip()) for child in node],
    )


def duplicate_ids(root: ET.Element, slides: list[ET.Element], namespace: str, media: MediaIndex) -> list[str]:
    """SVG identifiers are local to each embed, and effect IDs to each slide."""
    ids = Counter(
        item_id
        for item in root.iter()
        if (item_id := item.get("id")) and namespace_of(item.tag) == namespace and local_name(item.tag) != "effect"
    )
    duplicates = {key for key, count in ids.items() if count > 1}
    # Imported decks may repeat the exact same picture once on each page.
    pictures = defaultdict(list)
    for index, slide in enumerate(slides):
        for image in slide.iter(sml_name(namespace, "img")):
            if image.get("id") in duplicates and image.get("src", "").strip():
                pictures[image.get("id")].append((index, image))
    for key, occurrences in pictures.items():
        if len({index for index, _ in occurrences}) != ids[key]:
            continue
        first = occurrences[0][1]
        signature = image_signature(first)
        alias = media.aliases.get(first.get("src").strip())
        if alias and all(image_signature(image) == signature for _, image in occurrences[1:]):
            duplicates.remove(key)
            media.shared_ids[alias].append(key)

    for slide in slides:
        effects = slide.iterfind(f"./{{{namespace}}}animation/{{{namespace}}}timeline/{{{namespace}}}effect")
        effect_ids = Counter(effect_id for effect in effects if (effect_id := effect.get("id")))
        duplicates.update(key for key, count in effect_ids.items() if count > 1)
    return sorted(duplicates)


def group_members(block: ET.Element) -> list[ET.Element]:
    """<group> 只做结构归属且不能嵌套，成员是使用页面绝对坐标的叶子元素。"""
    return list(block) if local_name(block.tag) == "group" else []


class Box(NamedTuple):
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def center_y(self) -> float:
        return self.y + self.h / 2

    def overlaps(self, other: Box) -> bool:
        # Slightly overlapping text padding alone is not evidence of a watermark.
        height = min(self.bottom, other.bottom) - max(self.y, other.y)
        return self.x < other.right and self.right > other.x and height > min(self.h, other.h) / 5


def bounds(block: ET.Element) -> Box | None:
    try:
        x, y, w, h = (float(block.get(k, "")) for k in ("topLeftX", "topLeftY", "width", "height"))
    except ValueError:
        return None
    if w <= 0 or h <= 0 or not all(math.isfinite(v) for v in (x, y, w, h)):
        return None
    return Box(x, y, w, h)


def text_styles(node: ET.Element, size: float = 0, color: str = "") -> Iterator[tuple[float, str]]:
    """Yield the explicit styles of actual runs, including inherited sizes and colors."""
    if node.get("fontSize"):
        try:
            value = float(node.get("fontSize"))
            if math.isfinite(value) and value > 0:
                size = value
        except ValueError:
            pass
    tag = local_name(node.tag)
    if tag in {"content", "span"}:
        color = node.get("color", color)
    if (node.text or "").strip() or (
        tag == "field" and node.get("type") and not any(s.strip() for s in node.itertext())
    ):
        yield size, color
    for child in node:
        yield from text_styles(child, size, color)
        if (child.tail or "").strip():
            yield size, color


def font_sizes(block: ET.Element) -> list[float]:
    return list(dict.fromkeys(size for size, _ in text_styles(block) if size))


def faint_color(color: str) -> bool:
    """Unknown colors and gradients with any opaque stop are treated as foreground."""
    if "-gradient(" in color:
        # The first argument may contain a percentage-based gradient center.
        colors = color.partition(",")[2]
        stops = re.findall(r"(rgba?\([^()]*\)|transparent)\s+\d+%", colors)
        return len(stops) >= 2 and len(stops) == colors.count("%") and all(faint_color(stop) for stop in stops)
    match = re.fullmatch(r"rgba?\((?:\s*\d+\s*,){3}\s*([01](?:\.\d+)?)\s*\)", color.strip())
    return color.strip() == "transparent" or bool(match and float(match[1]) <= 0.5)


def background_text(positions: dict[ET.Element, Box]) -> list[ET.Element]:
    """Defer large faded overlays and matching accents, not ordinary low-contrast captions."""
    faint = {}
    largest = 0
    for block in positions:
        styles = list(text_styles(block))
        size = max((size for size, _ in styles), default=0)
        try:
            translucent = 0 <= float(block.get("alpha", "1")) <= 0.5
        except ValueError:
            translucent = False
        if styles and (translucent or all(faint_color(color) for _, color in styles)):
            faint[block] = size, styles[0][1]
        else:
            largest = max(largest, size)
    if not largest or not faint:
        return []
    overlays = {
        color
        for block, (size, color) in faint.items()
        if size >= largest and any(positions[block].overlaps(box) for b, box in positions.items() if b not in faint)
    }
    return [block for block, (size, color) in faint.items() if size >= largest and color in overlays]


def text_rows(blocks: list[ET.Element], positions: dict[ET.Element, Box]) -> list[list[ET.Element]]:
    """Align by vertical center before comparing horizontal positions or font sizes."""
    rows: list[list[ET.Element]] = []
    for block in sorted(blocks, key=lambda b: positions[b].y):
        box = positions[block]
        if rows:
            prev = positions[rows[-1][0]]
            if abs(box.center_y - prev.center_y) <= min(box.h, prev.h) / 4:
                rows[-1].append(block)
                continue
        rows.append([block])
    for row in rows:
        row.sort(key=lambda b: positions[b].x)
    return rows


def stacked_order(positions: dict[ET.Element, Box]) -> list[ET.Element] | None:
    """Recognize a vertical stack, allowing an isolated label and one horizontal row."""
    for block in positions:
        if local_name(block.tag) != "shape":
            return None
        kind = block.get("type", "text")
        if kind != "text" and (kind not in {"rect", "round-rect"} or block.find("{*}fill") is not None):
            return None
    background = dict.fromkeys(background_text(positions))
    foreground = [block for block in positions if block not in background]
    rows = text_rows(foreground, positions)
    for i, row in enumerate(rows):
        if any(positions[b].right > positions[row[j + 1]].x for j, b in enumerate(row[:-1])):
            return None
        if i:
            # Allow small overlaps from text padding, but not overlaid foreground text.
            top = min((positions[b] for b in row), key=lambda box: box.y)
            if any(positions[b].bottom - top.y > min(positions[b].h, top.h) / 5 for b in rows[i - 1]):
                return None

    # Several horizontal rows may be unframed columns. Only move a distinct
    # spanning title above them, retaining the original order within the grid.
    if sum(len(row) > 1 for row in rows) > 1:
        if len(rows[0]) != 1:
            return None
        title = rows[0][0]
        box = positions[title]
        rest = [b for b in foreground if b is not title]
        if any(positions[b].x < box.x or positions[b].right > box.right or positions[b].y < box.bottom for b in rest):
            return None
        sizes = [max(font_sizes(b), default=0) for b in rest]
        if not all(sizes) or max(font_sizes(title), default=0) < 1.5 * max(sizes):
            return None
        return [title, *rest, *background]

    body = rows
    if len(rows) >= 3:
        first, last = positions[rows[0][0]], positions[rows[-1][0]]
        if len(rows[0]) == 1 and first.bottom + first.h < positions[rows[1][0]].y:
            body = body[1:]
        if len(body) >= 3 and len(rows[-1]) == 1 and last.y - last.h > positions[rows[-2][0]].bottom:
            body = body[:-1]
    # Every body row must cross a common vertical line.
    if max(positions[r[0]].x for r in body) >= min(positions[r[-1]].right for r in body):
        return None
    return [b for row in rows for b in row] + list(background)


def reading_groups(texts: dict[ET.Element, str]) -> list[list[ET.Element]]:
    """Resolve layout before ordering. Never retry ambiguous cards as a single column."""
    original = [[block] for block, text in texts.items() if text.strip()]
    if len(original) < 2:
        return original
    frames = defaultdict(list)
    positions = {}
    for block, text in texts.items():
        if text.strip():
            box = bounds(block)
            if not box or block.get("rotation", "0") not in {"0", "0.0"} or block.get("vert", "horz") != "horz":
                return original
            positions[block] = box
        elif local_name(block.tag) == "shape" and block.get("type") in {"rect", "round-rect"}:
            box = bounds(block)
            if box and 0.3 <= box.w / box.h <= 5 and block.get("rotation", "0") in {"0", "0.0"}:
                frames[round(box.w), round(box.h)].append(box)

    candidates = [row for row in frames.values() if len(row) >= 2]
    if not candidates:
        order = stacked_order(positions)
        return [[b] for b in order] if order else original
    row = sorted(max(candidates, key=lambda r: r[0].w * r[0].h * len(r)))
    top = min(frame.y for frame in row)
    bottom = max(frame.bottom for frame in row)
    if any(frame.y - top > frame.h / 4 for frame in row):
        return original
    if any(frame.right > row[i + 1].x + 1 for i, frame in enumerate(row[:-1])):
        return original

    columns: list[list[ET.Element]] = [[] for _ in row]
    header, footer = [], []
    for block, box in positions.items():
        # A badge can straddle a card's edge even when its center is just outside.
        hits = [
            i
            for i, frame in enumerate(row)
            if box.x >= frame.x - 1
            and box.right <= frame.right + 1
            and min(box.bottom, frame.bottom) - max(box.y, frame.y) >= box.h / 3
        ]
        if len(hits) == 1:
            columns[hits[0]].append(block)
        elif not hits and box.center_y < top:
            header.append(block)
        elif not hits and box.center_y > bottom:
            footer.append(block)
        else:
            return original
    if any(len(column) < 2 for column in columns):
        return original

    # Promote the heading as a row. Larger operators must not jump ahead of
    # the words in the same expression. Keep small labels above it together.
    rows = text_rows(header, positions)
    if rows:
        title = max(range(len(rows)), key=lambda i: max((s for b in rows[i] for s in font_sizes(b)), default=0))
        rows = rows[title:] + rows[:title]
    ordered_header = [[b] for line in rows for b in line]
    ordered_columns = [[b for line in text_rows(col, positions) for b in line] for col in columns]
    ordered_footer = [[b] for line in text_rows(footer, positions) for b in line]
    return ordered_header + ordered_columns + ordered_footer


def slide_texts(slide: ET.Element, namespace: str, *, lists: bool = False) -> dict[ET.Element, str]:
    data = slide.find(f"./{{{namespace}}}data")
    return {block: full_text(block, lists=lists) for block in data} if data is not None else {}


def inspect_slide(slide: ET.Element, index: int, namespace: str, media: MediaIndex) -> dict[str, Any]:
    texts = slide_texts(slide, namespace)
    types = Counter(local_name(element.tag) for block in texts for element in [block, *group_members(block)])
    groups = reading_groups(texts)
    preview, truncated = text_preview(groups, texts)
    note = slide.find(f"./{{{namespace}}}note")
    counts = {
        "blocks": len(texts),
        "text_blocks": sum(map(len, groups)),
        "images": types["img"],
        "image_fills": media.fill_counts[index],
        "shapes": types["shape"],
        "tables": types["table"],
        "charts": types["chart"],
        "icons": types["icon"],
        "lines": types["line"] + types["polyline"],
        "groups": types["group"],
        "undefined": types["undefined"],
        "embeds": types["embed"],
    }
    return {
        "index": index,
        "slide_id": slide.get("id"),
        "counts": {name: count for name, count in counts.items() if count},
        "text_preview": preview,
        "text_preview_truncated": truncated,
        "has_notes": note is not None and bool(element_text(note)),
    }


def presentation_info(
    root: ET.Element,
    root_name: str,
    namespace: str,
    slides: list[ET.Element],
) -> dict[str, Any]:
    title = root.find(f"./{{{namespace}}}title") if root_name == "presentation" else None
    return {
        "root": root_name,
        "namespace": namespace,
        "presentation_id": root.get("id") if root_name == "presentation" else None,
        "revision_id": root.get("revision_id") or root.get("revisionId"),
        "title": " ".join("".join(title.itertext()).split()) if title is not None else None,
        "width": root.get("width"),
        "height": root.get("height"),
        "slide_count": len(slides),
        "slide_ids": [slide.get("id") for slide in slides],
    }


def build_summary(
    input_path: Path,
    root: ET.Element,
    root_name: str,
    namespace: str,
    slides: list[ET.Element],
) -> dict[str, Any]:
    media = MediaIndex(root, slides, namespace)
    inspected = [inspect_slide(slide, index, namespace, media) for index, slide in enumerate(slides, 1)]
    total_counts: Counter[str] = Counter()
    for slide in inspected:
        total_counts.update(slide["counts"])
        # Shape counts overlap with text blocks. Keep these details at deck level.
        slide["counts"].pop("shapes", None)
        slide["counts"].pop("lines", None)

    warnings: list[str] = []
    missing_ids = [slide["index"] for slide in inspected if not slide["slide_id"]]
    empty_slides = [slide["index"] for slide in inspected if not slide["counts"].get("blocks")]
    undefined_slides = [slide["index"] for slide in inspected if slide["counts"].get("undefined")]
    if missing_ids:
        warnings.append(f"以下页面缺少 slide_id：{missing_ids}")
    if empty_slides:
        warnings.append(f"以下页面的 <data> 中没有可见元素：{empty_slides}")
    if not total_counts["text_blocks"]:
        warnings.append("全稿未提取到 XML 正文，图片等对象中仍可能有文字")
    if undefined_slides:
        warnings.append(f"以下页面包含服务端导出的 <undefined> 元素：{undefined_slides}")
    if total_counts["embeds"]:
        warnings.append("未展开 <embed> 中的图形和文字")
    if any(slide["text_preview_truncated"] for slide in inspected):
        warnings.append("部分正文预览已截断，可用 --mode content --slide-id ID 读取全文")
    if duplicates := duplicate_ids(root, slides, namespace, media):
        warnings.append(f"XML 中存在重复 id：{duplicates}")

    info = presentation_info(root, root_name, namespace, slides)
    return {
        "schema_version": "2.0",
        "source_file": str(input_path),
        "mode": "summary",
        "presentation": {
            k: info[k] for k in ("presentation_id", "title", "width", "height", "slide_count") if info[k] is not None
        },
        "summary": {**total_counts, "media_usage": media.usage(len(slides)), "warnings": warnings},
        "slides": inspected,
    }


def parse_raw_document(input_path: Path) -> tuple[Any, str, str, list[Any]]:
    if LET is None:
        raise ValueError("raw XML 模式需要 lxml，请安装 lxml")
    try:
        parser = LET.XMLParser(remove_blank_text=False, recover=False, strip_cdata=False)
        root = LET.parse(str(input_path), parser).getroot()
    except (OSError, LET.XMLSyntaxError) as error:
        raise ValueError(f"无法解析 XML：{error}") from error
    return document_parts(root)


def select_slides(slides: list[Any], requested_ids: list[str]) -> list[tuple[int, str | None, Any]]:
    if not requested_ids:
        return [(index, slide.get("id"), slide) for index, slide in enumerate(slides, 1)]
    matches: dict[str, list[tuple[int, Any]]] = {slide_id: [] for slide_id in requested_ids}
    for index, slide in enumerate(slides, 1):
        if (slide_id := slide.get("id")) in matches:
            matches[slide_id].append((index, slide))

    missing = [slide_id for slide_id in requested_ids if not matches[slide_id]]
    ambiguous = {slide_id: [index for index, _ in items] for slide_id, items in matches.items() if len(items) > 1}
    if missing:
        raise ValueError(f"没有找到以下 slide_id：{missing}")
    if ambiguous:
        raise ValueError(f"以下 slide_id 在 XML 中重复，无法唯一定位：{ambiguous}")

    return [(matches[slide_id][0][0], slide_id, matches[slide_id][0][1]) for slide_id in requested_ids]


def build_raw_slides_lxml(input_path: Path, requested_ids: list[str]) -> dict[str, Any]:
    root, root_name, namespace, slides = parse_raw_document(input_path)
    selected = select_slides(slides, requested_ids)
    entries = []
    for index, slide_id, slide in selected:
        entries.append(
            {
                "index": index,
                "slide_id": slide_id,
                "raw_xml": LET.tostring(slide, encoding="unicode", with_tail=False),
            }
        )
    return {
        "schema_version": "1.0",
        "source_file": str(input_path),
        "mode": "raw",
        "selection": {
            "slide_numbers": [],
            "slide_ids": requested_ids,
            "block_ids": [],
            "raw_xml": True,
            "output_slide_count": len(entries),
        },
        "presentation": presentation_info(root, root_name, namespace, slides),
        "slides": entries,
    }


def list_markers(content: ET.Element) -> dict[ET.Element, str]:
    """Normalize styles for reading. Follow template_list_layout's native counter scopes."""
    markers = {}
    counters: dict[int, int] = {}
    for child in content:
        tag = local_name(child.tag)
        if tag not in {"ul", "ol", "p"}:
            continue
        inherited = {"ul": "bullet", "ol": "number"}.get(tag, content.get("list"))
        isolated = tag == "ol" and child.get("autoStartAt") is not None
        state = {} if isolated else counters
        start = child.get("autoStartAt") if isolated else content.get("autoStartAt", "1")
        for item in [child] if tag == "p" else child:
            p = item if tag == "p" else item.find("{*}p")
            if p is None:
                continue
            kind = p.get("list", inherited)
            level = p.get("level", "1")
            if kind == "bullet":
                marker = p.get("bulletChar") or child.get("bulletChar") or content.get("bulletChar") or "-"
            elif kind == "number":
                try:
                    depth = int(level)
                    for deeper in [d for d in state if d > depth]:
                        del state[deeper]
                    if p.get("autoStartAt") is not None:
                        number = int(p.get("autoStartAt"))
                        state.pop(depth, None)
                    else:
                        number = int(item.get("index", state.get(depth, start)))
                        state[depth] = number + 1
                    marker = f"{number}."
                except ValueError:
                    marker = "#."
            else:
                continue
            if any(t.strip() for t in p.itertext()) or p.find(".//{*}field") is not None:
                markers[p] = (f"[level={level}] " if level != "1" else "") + marker + " "
    return markers


def full_text(element: ET.Element, *, lists: bool = False) -> str:
    """Separate structural blocks without splitting adjacent inline text runs."""
    blocks: list[str] = []
    parts: list[str] = []
    markers = {}

    def append_text(value: str | None) -> None:
        # Ignore XML indentation between runs, but keep intentional inline spaces.
        if value and ("\n" not in value or not value.isspace()):
            parts.append(value)

    def flush() -> None:
        text = "".join(parts).strip(" ")
        if text:
            blocks.append(text)
        parts.clear()

    def walk(node: ET.Element) -> None:
        tag = local_name(node.tag)
        if tag in {"embed", "img", "icon"}:
            return
        if lists and tag == "content":
            markers.update(list_markers(node))
        if node in markers:
            parts.append(markers[node])
        if tag == "br":
            parts.append("\n")
        elif tag == "tab":
            parts.append("\t")
        elif tag == "field" and node.get("type") and not any(s.strip() for s in node.itertext()):
            # A page number or date cannot be inferred from a readback fragment.
            parts.append(f"[field:{node.get('type')}]")
            return
        append_text(node.text)
        has_csv = tag == "chartField" and bool((node.text or "").strip())
        for child in node:
            child_tag = local_name(child.tag)
            separate = tag == "group" or child_tag in {
                "p",
                "td",
                "chartTitle",
                "chartSubTitle",
                "chartField",
                "chartParsedValues",
            }
            if separate:
                flush()
            if not (has_csv and child_tag == "chartParsedValues"):
                walk(child)
            if separate:
                flush()
            append_text(child.tail)

    walk(element)
    flush()
    return "\n".join(blocks)


def explicit_colors(element: ET.Element) -> list[dict[str, str]]:
    """Expose source colors, without guessing their meaning or inherited styles."""
    colors = []
    for node in element.iter():
        tag = local_name(node.tag)
        attrs = {key: value for key, value in node.attrib.items() if "color" in key.lower()}
        if tag == "color" and node.get("value") is not None:
            attrs["value"] = node.get("value")
        if attrs and (entry := {"tag": tag, **attrs}) not in colors:
            colors.append(entry)
    return colors


def quoted(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def attributes(element: ET.Element) -> str:
    return " ".join(f"{local_name(key)}={quoted(value)}" for key, value in element.attrib.items())


def data_lines(element: ET.Element, path: str = "") -> list[str]:
    """Keep field names, attributes and CSV values without a verbose JSON tree."""
    tag = local_name(element.tag)
    path = f"{path}/{tag}" if path else tag
    text = (element.text or "").strip()
    lines = []
    # An empty parsed value still occupies a position in its series.
    has_value = bool(text) or tag == "chartParsedValues"
    if has_value or element.attrib:
        label = f"{path} {attributes(element)}".rstrip()
        lines.append(f"  {label}" + (f": {quoted(text)}" if has_value else ""))
    for child in element:
        # Readback repeats the CSV field text as parsed values; keep the original once.
        if not (tag == "chartField" and text and local_name(child.tag) == "chartParsedValues"):
            lines.extend(data_lines(child, path))
        if child.tail and child.tail.strip():
            lines.append(f"  {path} text: {quoted(child.tail.strip())}")
    return lines


def token(value: str) -> str:
    return value if re.fullmatch(r"[\w.-]+", value) else quoted(value)


def image_details(image: ET.Element, media: MediaIndex) -> str:
    alt = image.get("alt")
    return media.reference(image) + (f" alt={quoted(alt)}" if alt else "")


def decoration(block: ET.Element, text: str, namespace: str) -> str | None:
    """Only compact plain, identified shapes and lines outside groups."""
    if text.strip() or not block.get("id") or block.get("refId"):
        return None
    if (
        block.tag == sml_name(namespace, "shape")
        and block.get("type") not in {None, "text"}
        and block.find("./{*}fill/{*}fillImg") is None
        and all(local_name(c.tag) in {"fill", "border", "shadow", "reflection", "content"} for c in block)
    ):
        return block.get("type")
    if (
        block.tag == sml_name(namespace, "line")
        and block.get("type", "line") in {"line", "straight-connector1"}
        and all(c.get("type", "none") == "none" for c in block if local_name(c.tag) in {"startArrow", "endArrow"})
    ):
        return "line"
    return None


def block_content_lines(block: ET.Element, namespace: str, media: MediaIndex, text: str) -> list[str]:
    tag = local_name(block.tag)
    if tag == "img" or (tag == "shape" and block.get("type")):
        kind = block.get("type") if tag == "shape" else tag
        label = f"{token(block.get('id') or '?')} {token(kind)}"
    else:
        label = tag + (f" id={quoted(block.get('id'))}" if block.get("id") else "")
        if tag not in {"shape", "table", "chart"} and block.get("type"):
            label += f" type={quoted(block.get('type'))}"
        label = f"[{label}]"
    if box := bounds(block):
        label += " [" + ",".join(str(round(v)) for v in box) + "]"
    if tag == "img":
        label += " " + image_details(block, media)
    if tag == "icon" and block.get("iconType"):
        label += f" iconType={quoted(block.get('iconType'))}"
    fill = block.find(f"./{{{namespace}}}fill/{{{namespace}}}fillImg")
    if fill is not None:
        label += " fill=" + image_details(fill, media)
    if tag == "shape" and text and (sizes := font_sizes(block)):
        label += " " + "/".join(f"{size:g}" for size in sizes)
    lines = [label]
    if tag == "group":
        # 逐个展开组内成员；group 不能嵌套，成员按普通页面元素处理。
        members = group_members(block)
        for member in members:
            lines.extend(
                "  " + line for line in block_content_lines(member, namespace, media, full_text(member, lists=True))
            )
        if not members:
            lines[0] += " (空 group，请读 raw XML)"
        return lines
    if tag == "table":
        rows = block.findall(f"./{{{namespace}}}tr")
        for row_number, row in enumerate(rows, 1):
            for cell_number, cell in enumerate(row.findall(f"./{{{namespace}}}td"), 1):
                details = [
                    f"{key}={quoted(value)}"
                    for key, value in cell.attrib.items()
                    if key == "id" or "span" in key.lower()
                ]
                for color in explicit_colors(cell):
                    details.extend(
                        f"{color['tag']}.{key}={quoted(value)}" for key, value in color.items() if key != "tag"
                    )
                fill = cell.find(f"./{{{namespace}}}fill/{{{namespace}}}fillImg")
                if fill is not None:
                    details.append("fill=" + image_details(fill, media))
                cell_label = f"r{row_number}c{cell_number}" + (" " + " ".join(details) if details else "")
                lines.append(f"  {cell_label}: {quoted(full_text(cell, lists=True))}")
        if (
            not rows
            or any(not row.findall(f"./{{{namespace}}}td") for row in rows)
            or any(local_name(child.tag) not in {"tr", "colgroup"} for child in block)
            or any(
                local_name(child.tag) != "td" or namespace_of(child.tag) != namespace for row in rows for child in row
            )
        ):
            lines.append(f"  未完整展开表格，请读 raw XML；可读文字: {quoted(full_text(block))}")
    elif tag == "chart":
        datasets = block.findall(f"./{{{namespace}}}chartData")
        for dataset in datasets:
            lines.extend(data_lines(dataset))
        # Even an empty <chartStack/> changes how the values are plotted.
        plot_options = {"chartStack", "chartBubble", "chartWaterfall", "chartSubtotal", "chartPareto"}
        context_tags = {
            "chartTitle",
            "chartSubTitle",
            "chartLegend",
            "chartTooltip",
            "chartPlot",
            "chartSeries",
            "chartLabels",
            "chartAxis",
            "chartLabel",
        } | plot_options
        style_attrs = {"color", "width", "height", "topLeftX", "topLeftY", "opacity"}
        for node in block.iter():
            node_tag = local_name(node.tag)
            if node_tag in context_tags:
                attrs = " ".join(
                    f"{key}={quoted(value)}"
                    for key, value in node.attrib.items()
                    if key not in style_attrs and not key.lower().startswith("font")
                )
                text = (
                    full_text(node)
                    if node_tag in {"chartTitle", "chartSubTitle", "chartLabel"}
                    else (node.text or "").strip()
                )
                if attrs or text or node_tag in plot_options:
                    label = f"{node_tag} {attrs}".rstrip()
                    lines.append(f"  {label}" + (f": {quoted(text)}" if text else ""))
        if not datasets or any(
            local_name(child.tag)
            not in {
                "chartPlotArea",
                "chartData",
                "chartTitle",
                "chartSubTitle",
                "chartStyle",
                "chartLegend",
                "chartTooltip",
                "shadow",
                "reflection",
            }
            for child in block
        ):
            lines.append(f"  未完整展开图表，请读 raw XML；可读文字: {quoted(full_text(block))}")
    else:
        # Embedded graphics can contain CSS/metadata; they are listed, not parsed as prose.
        if text:
            lines[0] += " " + quoted(text)
        if tag not in {"shape", "line", "polyline", "img", "icon"}:
            lines[0] += " (未展开对象，请读 raw XML)"
    return lines


def build_content(input_path: Path, requested_ids: list[str]) -> tuple[str, int, int]:
    root, _, namespace, slides = parse_document(input_path)
    selected = select_slides(slides, requested_ids)
    media = MediaIndex(root, slides, namespace)
    lines = [
        "# id type [x,y,w,h] 字号(px) 正文，坐标取整，\\n 表示换行。讲稿在页末单列。",
        "# @A 表示图片来源，shared 表示跨页复用。表格 r/c 按 XML 行/格计。精确编辑请读 raw XML。",
    ]
    if root.get("width") and root.get("height"):
        lines.append(f"# canvas {token(root.get('width'))}x{token(root.get('height'))}")
    for index, slide_id, slide in selected:
        lines.extend(["", f"## slide {index} id={quoted(slide_id or '')}"])
        background = media.backgrounds.get(index)
        if background is not None:
            lines.append("# background " + image_details(background, media))
        texts = slide_texts(slide, namespace, lists=True)
        ordered = (b for group in reading_groups(texts) for b in group)
        decorations = defaultdict(list)
        # Only move text-bearing blocks. Keep groups intact and other objects in their source slots.
        for source, text in texts.items():
            if kind := decoration(source, text, namespace):
                decorations[kind].append(token(source.get("id")))
                continue
            block = next(ordered) if text.strip() else source
            lines.extend(block_content_lines(block, namespace, media, texts[block]))
        if decorations:
            lines.append(
                "# decorations: "
                + ", ".join(f"{token(kind)}×{len(ids)} {' '.join(ids)}" for kind, ids in decorations.items())
            )
        note = slide.find(f"./{{{namespace}}}note")
        if note is not None and (note_text := full_text(note, lists=True)).strip():
            lines.append("[note] " + quoted(note_text))
    return "\n".join(lines) + "\n", len(slides), len(selected)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="--mode 选择输出模式（默认 summary）；summary 读取全稿，content/raw 可选页，三种模式均可保存输出"
    )
    parser.add_argument("--input", required=True, type=Path, help="slides +xml-get 保存的 XML 文件")
    parser.add_argument(
        "--mode",
        choices=("summary", "content", "raw"),
        default="summary",
        help="summary：全稿导航 JSON，正文预览最多 160 字符。content：页面文字、数据、布局及单列讲稿。raw：含完整 XML 的 JSON",
    )
    parser.add_argument("--output", type=Path, help="保存当前模式的输出；不传时写到标准输出")
    parser.add_argument(
        "--slide-id",
        action="extend",
        nargs="+",
        default=[],
        help="仅用于 content/raw 选页；省略时读取全部页；可传多个 ID 或重复使用该参数",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    requested_ids = list(dict.fromkeys(args.slide_id))
    try:
        if args.mode == "summary" and requested_ids:
            raise ValueError(
                "summary 模式用于全稿摘要，不能与 --slide-id 同用；按页读取请用 --mode content 或 --mode raw"
            )
        if args.mode == "content":
            rendered, total, count = build_content(args.input, requested_ids)
        else:
            if args.mode == "raw":
                report = build_raw_slides_lxml(args.input, requested_ids)
            else:
                root, root_name, namespace, slides = parse_document(args.input)
                report = build_summary(args.input, root, root_name, namespace, slides)
            rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            total = report["presentation"]["slide_count"]
            count = len(report["slides"])
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if args.output.exists() and args.input.samefile(args.output):
                raise ValueError("--output 不能与 --input 指向同一文件，请另存到其他路径")
            args.output.write_text(rendered, encoding="utf-8")
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "mode": args.mode,
                        "output": str(args.output),
                        "presentation_slide_count": total,
                        "output_slide_count": count,
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print(rendered, end="")
    except (ValueError, OSError) as error:
        print(f"xml_inspect: error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
