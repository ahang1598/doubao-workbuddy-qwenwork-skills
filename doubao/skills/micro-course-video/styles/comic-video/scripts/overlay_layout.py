"""Deterministic text/layout estimates using the bundled font (not system fallback)."""
from __future__ import annotations
import math
import unicodedata
from pathlib import Path
from PIL import ImageFont

FONT = Path(__file__).resolve().parents[1] / "assets/fonts/NotoSansCJKsc-Bold.otf"
SUBTITLE_STYLE = {
    "preset": "reference_white_black_outline", "fontFamily": "Noto Sans CJK SC",
    "fontFile": "fonts/NotoSansCJKsc-Bold.otf", "fontSize": 42, "fontWeight": 700,
    "lineHeight": 1.2, "letterSpacing": 4, "maxLines": 1, "maxWidth": 1680,
    "bottom": 85, "safeMarginX": 120, "color": "#FFFFFF", "strokeColor": "#000000",
    "strokeWidth": 5, "textAlign": "center", "background": "none", "keywordHighlight": False,
}

def subtitle_display_text(text: str) -> str:
    return " ".join("".join(" " if unicodedata.category(c).startswith("P") else c for c in text).split())

def measure_subtitle(text: str, style: dict | None = None) -> dict:
    style = style or SUBTITLE_STYLE
    if not text.strip():
        raise ValueError("subtitle contains no visible text")
    font = ImageFont.truetype(str(FONT), int(style["fontSize"]))
    # Chromium adds letter spacing to every glyph; include stroke and 2px rounding allowance.
    width = math.ceil(font.getlength(text) + len(text) * style["letterSpacing"] + 2 * style["strokeWidth"] + 2)
    height = math.ceil(style["fontSize"] * style["lineHeight"] + 2 * style["strokeWidth"])
    if width > style["maxWidth"]:
        raise ValueError(f"subtitle width {width}px exceeds {style['maxWidth']}px; return to content confirmation and split/rewrite narration")
    return {"bbox": [(1920-width)/2, 1080-style["bottom"]-height, width, height], "line_count": 1, "estimated": True}

def card_bbox(card: dict) -> list[float]:
    return [card["x"], card["y"], 50, 10 + len(card["name"]) * 36]

def intersects(a: list, b: list) -> bool:
    return a[0] < b[0]+b[2] and b[0] < a[0]+a[2] and a[1] < b[1]+b[3] and b[1] < a[1]+a[3]

def validate_cards(cards: list[dict], duration_frames: int, subtitle_layout: dict | None) -> None:
    for card in cards:
        box = card_bbox(card)
        if box[0] < 0 or box[1] < 0 or box[0]+box[2] > 1920 or box[1]+box[3] > 1080:
            raise ValueError(f"namecard {card['characterId']} falls outside frame")
        end = card["delayFrames"] + card["fadeInFrames"] + card["holdFrames"] + card["fadeOutFrames"]
        if end > duration_frames:
            raise ValueError(f"namecard {card['characterId']} exceeds shot duration ({end}>{duration_frames} frames)")
        if subtitle_layout and intersects(box, subtitle_layout["bbox"]):
            raise ValueError(f"namecard {card['characterId']} overlaps subtitle")
    for i, a in enumerate(cards):
        a_start = a["delayFrames"]
        a_end = a_start + a["fadeInFrames"] + a["holdFrames"] + a["fadeOutFrames"]
        for b in cards[i+1:]:
            b_start = b["delayFrames"]
            b_end = b_start + b["fadeInFrames"] + b["holdFrames"] + b["fadeOutFrames"]
            if a_start < b_end and b_start < a_end:
                raise ValueError("same-shot namecards must be shown at separate times")
