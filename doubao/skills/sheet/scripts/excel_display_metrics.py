"""Conservative display budgets, not an Excel number-format implementation."""
from datetime import date, datetime, time
from decimal import Decimal
import math
import re
import unicodedata
from numbers import Real
from openpyxl.styles.numbers import is_date_format


def numeric_display(value, number_format="General"):
    """Return common formatted numeric text; unknown formats/caches stay unknown."""
    if isinstance(value, dict):
        if isinstance(value.get("display_value"), str) and is_date_format(number_format):
            return value["display_value"]
        value = value.get("display_value")  # Layout hint only, never a formula cache.
    if isinstance(value, (date, time)):
        formats = {"yyyy-mm-dd": "%Y-%m-%d", "yyyy/mm/dd": "%Y/%m/%d",
                   "mm-dd": "%m-%d", "mm/dd": "%m/%d", "yyyy年mm月dd日": "%Y年%m月%d日",
                   "hh:mm": "%H:%M", "hh:mm:ss": "%H:%M:%S",
                   "yyyy-mm-dd hh:mm": "%Y-%m-%d %H:%M",
                   "yyyy-mm-dd hh:mm:ss": "%Y-%m-%d %H:%M:%S"}
        fmt = (number_format or "General").lower()
        if fmt not in formats or ("y" in fmt or "d" in fmt) and not isinstance(value, date):
            return None
        if "h" in fmt and not isinstance(value, (datetime, time)):
            return None
        return value.strftime(formats[fmt])
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)) or not math.isfinite(value):
        return None
    fmt = number_format or "General"
    if fmt == "General":
        return format(value, ".11g")
    if any("\uE000" <= ch <= "\uF8FF" for ch in fmt):
        return None
    literals = []

    def _mask_literal(match):
        literals.append(match.group(1) if match.group(1) is not None else match.group(2))
        return chr(0xE000 + len(literals) - 1)

    masked = re.sub(r'"([^"]*)"|\\(.)', _mask_literal, fmt)
    if '"' in masked:
        return None
    sections = masked.split(";")
    section = sections[1] if value < 0 and len(sections) > 1 else sections[2] if value == 0 and len(sections) > 2 else sections[0]
    section = re.sub(r"\[(?:Red|Blue|Green|Black|White|Yellow|Magenta|Cyan)\]", "", section, flags=re.I)
    # Conditions, dates, fractions, scientific and accounting alignment need renderer review.
    if re.search(r"\[[<> =]|[_*]|[Ee][+-]|[ymdhs/@]", section, re.I):
        return None
    if "[" in section or "]" in section:
        return None
    match = re.search(r"[#0][#0,]*(?:\.[#0]+)?", section)
    if not match or re.search(r"[0#?]", section[match.end():]):
        return None
    pattern = match.group()
    if pattern.endswith(",") or section[match.end():].startswith(","):
        return None
    digits = len(pattern.split(".")[1]) if "." in pattern else 0
    if digits > 15:
        return None
    percent_count = section.count("%")
    if percent_count > 1:
        return None
    amount = abs(value) * (100 if percent_count == 1 else 1)
    text = format(amount, ".{}f".format(digits))
    integer, point, fraction = text.partition(".")
    integer_pattern = pattern.split(".")[0]
    integer = integer.zfill(integer_pattern.count("0"))
    if "," in integer_pattern:
        integer = re.sub(r"(?<=\d)(?=(\d{3})+$)", ",", integer)
    text = integer + point + fraction
    if "." in pattern:
        optional = len(pattern.split(".")[1]) - len(pattern.split(".")[1].rstrip("#"))
        for _ in range(optional):
            if text.endswith("0"):
                text = text[:-1]
        text = text.rstrip(".")
    text = section[:match.start()] + text + section[match.end():]
    text = re.sub(r"[\uE000-\uF8FF]", lambda m: literals[ord(m.group(0)) - 0xE000], text)
    if value < 0 and len(sections) == 1:
        text = "-" + text
    return text


def numeric_width_px(text, size=10, indent=0):
    """20% glyph safety margin plus at least 10px for cell edges."""
    units = sum(1.0 if unicodedata.east_asian_width(c) in "WF" else .6 for c in text)
    return math.ceil(units * size * 96 / 72 * 1.2 + 10 + indent * size * 96 / 72)


def text_height_pt(text, width_px, size=10, minimum=20, indent=1, *, vertical_padding=7):
    # Keep a 10% horizontal reserve beyond the inset for cross-engine wrapping.
    edge = max(14 if indent == 0 else 17, indent * size * 96 / 72 + 7)
    available = max(1, (width_px - edge) / 1.1)
    lines = sum(
        max(
            1,
            math.ceil(
                sum(
                    1 if unicodedata.east_asian_width(c) in "WF" else .55
                    for c in part
                ) * size * 96 / 72 / available
            ),
        )
        for part in str(text).split("\n")
    )
    return max(minimum, math.ceil(lines * size * 1.35 + vertical_padding))
