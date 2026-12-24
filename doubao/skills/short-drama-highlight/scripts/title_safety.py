"""Deterministic title footprint and protected-region checks for highlight overlays."""

from fractions import Fraction
import json
from math import ceil
from pathlib import Path


STYLES = ("silver", "darks")


def fraction(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Fraction)):
        raise ValueError(f"{name} must be a number")
    try:
        return Fraction(str(value).strip())
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"Invalid {name}: {value!r}") from None


def merge_ranges(ranges):
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def parse_hidden_ranges(values, seconds):
    ranges = []
    for value in values:
        if isinstance(value, (tuple, list)) and len(value) == 2:
            start, end = (fraction(part, "title hide range") for part in value)
        else:
            try:
                start, end = (Fraction(part.strip()) for part in str(value).split(":"))
            except (ValueError, ZeroDivisionError):
                raise ValueError(f"Invalid title hide range {value!r}; use START:END in output seconds") from None
        if not 0 <= start < end <= seconds:
            raise ValueError(f"Title hide range {value!r} must be increasing and within the output duration")
        ranges.append((start, end))
    return merge_ranges(ranges)


def format_seconds(value):
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"


def range_arguments(ranges):
    return [f"{format_seconds(start)}:{format_seconds(end)}" for start, end in ranges]


def title_start(style, seconds):
    if style == "silver":
        return Fraction(38, 100) * min(1, seconds / 3)
    return Fraction(18, 100) * min(1, seconds / 2)


def title_box(style, width, height, title, offset_y):
    """Return the conservative normalized title footprint and its pixel rectangle."""
    if style not in STYLES:
        raise ValueError("Style must be silver or darks")
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        raise ValueError("Canvas dimensions must be positive integers")
    text = title.strip()
    if not text or len(text) > 40:
        raise ValueError("Use a confirmed drama title with 1–40 characters")
    if (isinstance(offset_y, bool) or not isinstance(offset_y, (int, float))
            or offset_y != offset_y or not -35 <= offset_y <= 15):
        raise ValueError("Title offset must be between -35 and 15")
    scale = min(width / 1280, height / 720) if width > height else min(width / 720, height / 1280)
    center_x = width / 2
    if style == "silver":
        center_y = (0.575 + offset_y / 100 + 0.114) * height
        longest = 1
        total_lines = 0
        for line in text.split("\n"):
            count = max(1, len(line))
            lines = max(1, ceil(count / 16))
            chunk = max(1, ceil(count / lines))
            longest = max(longest, chunk)
            total_lines += lines
        preferred = min(102.4, max(46.0, 128 - longest * 4.8)) * scale
        layout_w = longest * preferred * 1.018
        layout_h = total_lines * preferred * 0.94
        fit = min(1.0, width * 0.78 / layout_w, height * 0.20 / layout_h)
        font = preferred * fit
        stroke = max(1.0, font * 0.047)
        pad_x = stroke * 0.5 + 6 * scale
        pad_y = stroke * 0.5 + 14 * scale
        box_w, box_h = layout_w * fit, layout_h * fit
    else:
        center_y = (0.56 + offset_y / 100 + 0.1225) * height
        count = len(text)
        if count > 13:
            longest = ceil(count / 2)
            lines = 2
            size = max(47.0, 70 - (count - 14) * 1.45)
        elif count > 9:
            longest = count
            lines = 1
            size = 74 - (count - 9) * 2.1
        else:
            longest = count
            lines = 1
            size = 82.0
        font = size * scale
        raw_w = longest * font * 1.02
        per_line = max(1, ceil(raw_w / (width * 0.79)))
        layout_w = min(width * 0.79, raw_w)
        layout_h = lines * per_line * font * 1.03
        pad_x, pad_y = 4.0, 10.0
        box_w, box_h = layout_w, layout_h
    x1 = max(0.0, (center_x - box_w / 2 - pad_x) / width)
    x2 = min(1.0, (center_x + box_w / 2 + pad_x) / width)
    y1 = max(0.0, (center_y - box_h / 2 - pad_y) / height)
    y2 = min(1.0, (center_y + box_h / 2 + pad_y) / height)
    box = tuple(round(value, 6) for value in (x1, y1, x2, y2))
    pixels = (round(x1 * width, 1), round(y1 * height, 1),
              round(x2 * width, 1), round(y2 * height, 1))
    return box, pixels


def load_plan(plan, seconds):
    if isinstance(plan, (str, Path)):
        plan = json.loads(Path(plan).read_text(encoding="utf-8"))
    if isinstance(plan, list):
        plan = {"intervals": plan}
    if not isinstance(plan, dict) or not isinstance(plan.get("intervals"), list):
        raise ValueError("Title protection plan needs an intervals array")
    entries = []
    for index, row in enumerate(plan["intervals"], 1):
        if not isinstance(row, dict):
            raise ValueError(f"Protection interval {index} must be an object")
        start = fraction(row.get("start"), f"interval {index} start")
        end = fraction(row.get("end"), f"interval {index} end")
        if not 0 <= start < end <= seconds:
            raise ValueError(f"Protection interval {index} must be increasing and within the output duration")
        label = row.get("label", "protected")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"Protection interval {index} needs a nonempty label")
        boxes = row.get("boxes")
        if boxes is None and "box" in row:
            boxes = [row["box"]]
        if not isinstance(boxes, list) or not boxes:
            raise ValueError(f"Protection interval {index} needs one or more boxes")
        valid_boxes = []
        for box in boxes:
            if not isinstance(box, (list, tuple)) or len(box) != 4:
                raise ValueError(f"Protection interval {index} has an invalid box")
            values = [float(fraction(value, "box coordinate")) for value in box]
            if not all(0 <= value <= 1 for value in values) or not (values[0] < values[2] and values[1] < values[3]):
                raise ValueError(f"Protection interval {index} box must be normalized xyxy within 0..1")
            valid_boxes.append(tuple(values))
        entries.append((start, end, label.strip(), valid_boxes))
    return entries


def uncovered_ranges(start, end, hidden):
    gaps = []
    cursor = start
    for hide_start, hide_end in hidden:
        if hide_end <= cursor:
            continue
        if hide_start >= end:
            break
        if hide_start > cursor:
            gaps.append((cursor, min(hide_start, end)))
        cursor = max(cursor, hide_end)
        if cursor >= end:
            break
    if cursor < end:
        gaps.append((cursor, end))
    return gaps


def _range_json(ranges):
    return [[round(float(start), 6), round(float(end), 6)] for start, end in ranges]


def analyze(plan, *, style, width, height, title, offset_y, frames, fps,
            hide_ranges=(), title_ms=-1):
    if not isinstance(frames, int) or frames <= 0:
        raise ValueError("Frame count must be positive")
    if not isinstance(title_ms, int) or title_ms < -1:
        raise ValueError("Title duration must be -1, 0, or positive milliseconds")
    rate = fraction(fps, "fps")
    if rate <= 0:
        raise ValueError("FPS must be positive")
    seconds = Fraction(frames) / rate
    entries = load_plan(plan, seconds)
    hidden = parse_hidden_ranges(list(hide_ranges), seconds)
    box, pixels = title_box(style, width, height, title, offset_y)
    if title_ms == 0:
        window = None
    else:
        start = title_start(style, seconds)
        end = seconds if title_ms < 0 else min(seconds, start + Fraction(title_ms, 1000))
        window = (start, end) if end > start else None
    conflicts = []
    required = []
    issues = []
    for start, end, label, boxes in entries:
        for protected in boxes:
            overlap = [max(box[0], protected[0]), max(box[1], protected[1]),
                       min(box[2], protected[2]), min(box[3], protected[3])]
            if overlap[0] >= overlap[2] or overlap[1] >= overlap[3]:
                continue
            if window is None:
                continue
            active_start, active_end = max(start, window[0]), min(end, window[1])
            if active_start >= active_end:
                continue
            required.append((active_start, active_end))
            gaps = uncovered_ranges(active_start, active_end, hidden)
            conflicts.append({
                "label": label,
                "start": round(float(active_start), 6),
                "end": round(float(active_end), 6),
                "box": [round(value, 6) for value in protected],
                "overlap": [round(value, 6) for value in overlap],
                "uncovered": _range_json(gaps),
            })
            if gaps:
                span = "、".join(f"{format_seconds(a)}–{format_seconds(b)}s" for a, b in gaps)
                issues.append(
                    f"Title overlaps {label} at {span} (output time); "
                    "hide the title for that range or set --title-ms 0"
                )
    required = merge_ranges(required)
    report = {
        "status": "failed" if issues else "passed",
        "style": style,
        "canvas": [width, height],
        "title": title,
        "title_offset_y": offset_y,
        "title_box": [round(value, 6) for value in box],
        "title_box_pixels": list(pixels),
        "title_visible_window": None if window is None else [
            round(float(window[0]), 6), round(float(window[1]), 6)],
        "required_hide_ranges": _range_json(required),
        "effective_hide_ranges": _range_json(hidden),
        "conflicts": conflicts,
        "issues": issues,
    }
    return report, required, hidden


def evaluate(plan, **kwargs):
    return analyze(plan, **kwargs)[0]
