"""Lossless captions, measured-time validation and conservative bounded layout.

Layout budgets are not font measurements. Render QA must verify loaded glyph bounds.
"""
import math
from pathlib import Path
import re
import struct
import unicodedata


MAX_CAPTION_CHARACTERS = 42
_CLOSING = set("，。！？；：、）》】」』”’…,.!?;:%)]}")
_OPENING = set("（《【「『“‘([{ ".strip())


def plain(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", text))


def _wide(character):
    cp = ord(character)
    return (0x2E80 <= cp <= 0xA4CF or 0xAC00 <= cp <= 0xD7A3
            or 0xF900 <= cp <= 0xFAFF or 0xFE30 <= cp <= 0xFE6F
            or 0xFF01 <= cp <= 0xFF60 or 0x20000 <= cp <= 0x323AF)


def presentation_text(text):
    # Newlines/tabs are layout hints, not permission to create unbounded rows.
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()
    return "".join(c for i, c in enumerate(text)
                   if c != " " or not (i > 0 and i + 1 < len(text)
                                        and _wide(text[i - 1]) and _wide(text[i + 1])))


def prepare(text, duration, captions=None, *, independent=False):
    if not isinstance(text, str) or not plain(text):
        raise ValueError("INVALID_CAPTIONS: provide complete nonempty caption text")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("CAPTION_TIME_OUT_OF_RANGE: duration must be finite and positive")
    if captions is None:
        if independent:
            raise ValueError("CAPTION_TIMING_REQUIRED: author explicit video-time caption intervals")
        if len(plain(text)) > MAX_CAPTION_CHARACTERS:
            raise ValueError("CAPTION_TIMING_REQUIRED: generate measured sentence audio or import real caption intervals")
        captions = [{"text": text, "startSec": 0, "endSec": duration, "timingSource": "track"}]
    if not isinstance(captions, list) or not captions:
        raise ValueError("INVALID_CAPTIONS: provide nonempty caption intervals")
    previous = 0
    result = []
    for item in captions:
        if not isinstance(item, dict) or set(item) != {"text", "startSec", "endSec", "timingSource"}:
            raise ValueError("INVALID_CAPTIONS: unsupported or missing caption fields")
        start, end = item["startSec"], item["endSec"]
        if (type(start) not in (int, float) or type(end) not in (int, float)
                or not math.isfinite(start) or not math.isfinite(end)
                or start < 0 or start < previous - 1e-9 or not start < end <= duration + 1e-9):
            raise ValueError("CAPTION_TIME_OUT_OF_RANGE: captions must be ordered, nonoverlapping and inside the track")
        if not isinstance(item["text"], str) or not plain(item["text"]) or len(plain(item["text"])) > MAX_CAPTION_CHARACTERS:
            raise ValueError("CAPTION_TOO_LONG: keep each caption readable; split rather than crop")
        allowed = (("authored", "listening", "timestamps") if independent
                   else ("listening", "timestamps", "track", "sentence-audio"))
        if item["timingSource"] not in allowed:
            raise ValueError("INVALID_CAPTION_SOURCE: use measured/listened timestamps, or authored independent captions")
        if item["timingSource"] == "track" and (len(captions) != 1 or start != 0 or abs(end - duration) > 1e-9):
            raise ValueError("INVALID_CAPTION_SOURCE: track timing is only the complete short narration")
        result.append({**item, "text": presentation_text(item["text"])})
        previous = end
    if plain("".join(item["text"] for item in result)) != plain(text):
        raise ValueError("CAPTION_TEXT_MISMATCH: captions must preserve the full current text in order")
    return result


def frame_boundary(seconds, fps):
    if (type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0
            or type(fps) not in (int, float) or not math.isfinite(fps) or fps <= 0):
        raise ValueError("CAPTION_TIME_OUT_OF_RANGE: finite nonnegative seconds and positive fps required")
    value = seconds * fps
    # Tolerate arithmetic noise around integer boundaries, not meaningful fractions.
    return math.ceil(value - min(1e-7, 1e-9 * max(1, abs(value))))


def _graphemes(text):
    """Keep combining marks, emoji sequences and common virama clusters together."""
    groups = []
    regional = 0
    for char in text:
        cp = ord(char)
        combining = unicodedata.category(char).startswith("M") or 0x1F3FB <= cp <= 0x1F3FF
        is_regional = 0x1F1E6 <= cp <= 0x1F1FF
        previous = groups[-1][-1] if groups else ""
        join = bool(groups) and (combining or char == "\u200d" or previous == "\u200d"
                                 or unicodedata.combining(previous) == 9
                                 or (is_regional and regional % 2 == 1))
        if join:
            groups[-1] += char
        else:
            groups.append(char)
        regional = regional + 1 if is_regional else 0
    return groups


def _units(cluster):
    if cluster == " ":
        return .35
    # Conservative one-em slots for ordinary glyphs; leave room for emoji fallback.
    return 2 if any(ord(c) >= 0x1F000 for c in cluster) else 1


def layout_caption(text, video):
    if not isinstance(text, str) or not plain(text):
        raise ValueError("INVALID_CAPTIONS: nonempty text required for layout")
    width, height = video["width"], video["height"]
    if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in (width, height)):
        raise ValueError("INVALID_CAPTION_LAYOUT: positive finite video dimensions required")
    portrait = height > width
    scale = width / 1080 if portrait else min(width / 1920, height / 1080)
    if width == height:
        scale = width / 1080
    size = max(12, (54 if portrait else 52) * scale)
    margin_x, margin_bottom = width * .05, height * .06
    max_lines = 3 if portrait else 2
    # Reserve one em for outline, font overhang and renderer rounding.
    capacity = (width - 2 * margin_x - size) / size
    content = presentation_text(text)
    clusters, lines = _graphemes(content), []
    while clusters:
        consumed, budget = 0, 0
        while consumed < len(clusters) and budget + _units(clusters[consumed]) <= capacity + 1e-9:
            budget += _units(clusters[consumed])
            consumed += 1
        if not consumed:
            raise ValueError("CAPTION_LAYOUT_OVERFLOW: enlarge subtitle area or split at a real timing boundary")
        if consumed < len(clusters):
            # Prefer a word boundary when it occupies at least half the line.
            spaces = [i for i in range(1, consumed + 1) if clusters[i - 1] == " "]
            if spaces and spaces[-1] >= consumed / 2:
                consumed = spaces[-1]
            # Keep common opening/closing punctuation with the adjacent phrase.
            while consumed > 1 and (clusters[consumed][0] in _CLOSING or clusters[consumed - 1][-1] in _OPENING):
                consumed -= 1
        line = "".join(clusters[:consumed]).strip()
        if line:
            lines.append(line)
        clusters = clusters[consumed:]
        while clusters and clusters[0] == " ":
            clusters.pop(0)
    if len(lines) > max_lines or len(lines) * size * 1.35 > height - 2 * margin_bottom:
        raise ValueError("CAPTION_LAYOUT_OVERFLOW: split caption at measured sentence boundaries; never crop or shrink indefinitely")
    if plain("".join(lines)) != plain(content):
        raise ValueError("CAPTION_TEXT_MISMATCH: layout changed visible text")
    return {"text": content, "lines": lines, "fontSize": size, "lineHeight": 1.35,
            "marginX": margin_x, "marginBottom": margin_bottom, "maxLines": max_lines}


def ass_time(seconds, fps=None, *, clock_fps=None):
    if clock_fps is not None and (type(clock_fps) not in (int, float)
            or not math.isfinite(clock_fps) or not 0 < clock_fps <= 100 or fps is None):
        raise ValueError("INVALID_CAPTION_CLOCK: a subtitle clock at most 100 Hz requires the original video fps")
    if fps is None:
        ticks = round(seconds * 100)
    else:
        # Place the centisecond boundary before its selected sample, after the
        # previous sample. Rounding upward would delay a 30/60fps cue by a frame.
        ticks = math.floor(frame_boundary(seconds, fps) / (clock_fps or fps) * 100 + 1e-7)
    return f"{ticks // 360000}:{ticks // 6000 % 60:02d}:{ticks % 6000 // 100:02d}.{ticks % 100:02d}"


def ass_font_metrics(font_file=None):
    """Translate CSS/em size to libass's Windows-metric sizing for SFNT fonts.

    Unsupported formats keep native libass sizing and report that fallback;
    these metrics do not prove glyph coverage or substitute for rendered QA.
    """
    fallback = {"status": "native-fallback", "scale": 1.0}
    if font_file is None:
        return {**fallback, "reason": "font-file-not-provided"}
    try:
        data = Path(font_file).read_bytes()
    except (OSError, TypeError, ValueError):
        return {**fallback, "reason": "font-file-unreadable"}
    if len(data) < 12 or data[:4] not in (b"OTTO", b"\x00\x01\x00\x00", b"true"):
        return {**fallback, "reason": "unsupported-font-format"}
    count = struct.unpack_from(">H", data, 4)[0]
    if 12 + count * 16 > len(data):
        return {**fallback, "reason": "invalid-table-directory"}
    tables = {}
    for index in range(count):
        tag, _, offset, length = struct.unpack_from(">4sIII", data, 12 + index * 16)
        if tag in (b"head", b"OS/2"):
            if offset + length > len(data):
                return {**fallback, "reason": "invalid-metric-table"}
            tables[tag] = data[offset:offset + length]
    if len(tables.get(b"head", b"")) < 20 or len(tables.get(b"OS/2", b"")) < 78:
        return {**fallback, "reason": "missing-head-or-os2-metrics"}
    units = struct.unpack_from(">H", tables[b"head"], 18)[0]
    ascent, descent = struct.unpack_from(">HH", tables[b"OS/2"], 74)
    if not units or not ascent + descent:
        return {**fallback, "reason": "invalid-font-metrics"}
    return {"status": "measured", "scale": (ascent + descent) / units,
            "method": "sfnt-os2-win-metrics", "unitsPerEm": units,
            "winAscent": ascent, "winDescent": descent}


def ass_document(events, video, family, *, clock_fps=None, font_file=None):
    if not isinstance(family, str) or not family.strip() or any(c in family for c in ",\n\r{}\\"):
        raise ValueError("INVALID_CAPTION_FONT: unsafe ASS font family")
    width, height = video["width"], video["height"]
    fps = video.get("fps")
    if fps is not None and fps > 100 and clock_fps is None:
        raise ValueError("CAPTION_CLOCK_REQUIRED: above 100 fps, render subtitles on a 100 Hz frame clock and restore video timestamps afterward")
    style = layout_caption("字", video)
    size = style["fontSize"]
    ass_size = size * ass_font_metrics(font_file)["scale"]
    header = (
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {width}\nPlayResY: {height}\nWrapStyle: 2\n"
        "\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
        "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Default,{family},{ass_size:.4f},&H00FFFFFF,&H00FFFFFF,&H00151515,&H80000000,0,0,0,0,100,100,0,0,1,{max(1, size / 26):.4f},0,2,"
        f"{round(style['marginX'])},{round(style['marginX'])},{round(style['marginBottom'])},1\n"
        "\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
    )
    output = []
    for event in events:
        layout = layout_caption(event["text"], video)
        # Preserve proven libass literal escaping. Only our layout inserts \N.
        text = "\n".join(layout["lines"]).replace("\\", "\\\u2060").replace("{", r"\{").replace("}", r"\}")
        text = text.replace("\n", r"\N")
        start = ass_time(event["startSec"], fps, clock_fps=clock_fps)
        end = ass_time(event["endSec"], fps, clock_fps=clock_fps)
        if start == end:
            raise ValueError("CAPTION_TOO_SHORT: interval contains no representable subtitle sample")
        output.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}")
    return header + "\n".join(output) + "\n"
