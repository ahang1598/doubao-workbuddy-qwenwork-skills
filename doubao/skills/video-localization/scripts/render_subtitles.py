#!/usr/bin/env python3
"""Render timed subtitle files without asking an agent to reproduce their text."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

from PIL import ImageFont

from prepare_dubbing import is_number, load_styles, read_object, required_text, require_style, valid_subtitle_interval
from prepare_media import digest
from resolve_translation import require_resolved_text


STYLE_FORMAT = ("Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
                "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
                "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError("颜色须为 #RRGGBB")
    return "&H00" + value[5:7] + value[3:5] + value[1:3]


def timestamp(seconds):
    total = round(seconds * 100)
    hours, rest = divmod(total, 360000)
    minutes, rest = divmod(rest, 6000)
    return f"{hours}:{minutes:02d}:{rest // 100:02d}.{rest % 100:02d}"


def escape(text):
    # A zero-width word joiner keeps literal N/n/h after a backslash from
    # becoming an ASS newline or hard space.
    return "".join("\\\u2060" if char == "\\" else "\\" + char if char in "{}" else char
                   for char in text)


def wrap(text, font, width):
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for token in re.findall(r"\s+|[^\s]+", paragraph):
            if line and font.getlength(line + token) > width:
                lines.append(line.rstrip())
                line = ""
                token = token.lstrip()
            # Unspaced scripts and a single long word can still wrap without omission.
            for char in token:
                if line and font.getlength(line + char) > width:
                    lines.append(line.rstrip())
                    line = ""
                line += char
        lines.append(line.rstrip())
    return lines


def layout_group(texts, style, width, height):
    size = style.get("font_size", 40)
    max_lines = style.get("max_lines", 2)
    margin_l, margin_r = style.get("margin_l", 20), style.get("margin_r", 20)
    available = style.get("max_width", width - margin_l - margin_r)
    max_height = style.get("max_height")
    outline, shadow = style.get("outline_width", 2), style.get("shadow", 0)
    if (not is_number(size) or size < 1 or type(max_lines) is not int or max_lines < 1
            or not is_number(available) or available <= 0):
        raise ValueError("字幕字号、宽度或行数无效")
    if not is_number(max_height) or not 0 < max_height <= height:
        raise ValueError("字幕样式须提供原视频坐标下的有效 max_height")
    if any(not is_number(value) or value < 0 for value in (outline, shadow)):
        raise ValueError("字幕描边和阴影须为非负像素数")
    padding = 2 * outline + shadow
    if available <= padding or max_height <= padding:
        raise ValueError("字幕区域无法容纳描边和阴影")
    for candidate in range(math.floor(size), 0, -1):
        font = ImageFont.truetype(style["font_file"], candidate)
        wrapped = []
        for text in texts:
            lines = wrap(text, font, available - padding)
            if len(lines) > max_lines or len(lines) * sum(font.getmetrics()) + padding > max_height:
                break
            wrapped.append(lines)
        else:
            return candidate, wrapped, font.getname()[0]
    raise ValueError("字幕区域无法容纳正文")


def layout(text, style, width, height):
    size, wrapped, family = layout_group([text], style, width, height)
    return size, wrapped[0], family


def render(data, output, *, styles_path=None):
    width, height = data["video"]["width"], data["video"]["height"]
    if any(type(value) is not int or value < 1 for value in (width, height)):
        raise ValueError("视频尺寸无效")
    cues, issues = [], []
    for index, cue in enumerate(data["subtitles"]):
        if not isinstance(cue, dict):
            raise ValueError(f"第 {index + 1} 条字幕须为对象")
        if valid_subtitle_interval(cue.get("start"), cue.get("end")):
            cues.append(cue)
        elif cue.get("kind") == "screen":
            issues.append({"code": "screen_time_invalid", "id": cue.get("id"), "index": index})
        else:
            raise ValueError(f"字幕 {cue.get('id', index + 1)} 的时间无效")
    used_names = {cue["style"] for cue in cues if isinstance(cue.get("style"), str)}
    styles = load_styles(styles_path, used_names=used_names) if styles_path is not None else data["styles"]
    groups = {}
    for index, cue in enumerate(cues):
        name = require_style(cue["style"], styles, cue["id"])
        text = required_text(cue.get("text"), "字幕正文").replace("\r\n", "\n")
        require_resolved_text(text, f"字幕 {cue['id']}")
        groups.setdefault(name, []).append((index, text))
    layouts = {}
    style_layouts = {}
    for name, rows in groups.items():
        style = styles[name]
        try:
            size, wrapped, family = layout_group([text for _, text in rows], style, width, height)
        except OSError as error:
            raise ValueError(f"样式 {name} 无法打开字体 {style['font_file']}：{error}") from error
        preview_row = max(range(len(wrapped)), key=lambda index: len(wrapped[index]))
        preview_cue = cues[rows[preview_row][0]]
        style_layouts[name] = {"requested_font_size": style.get("font_size", 40), "rendered_font_size": size,
                               "max_rendered_lines": len(wrapped[preview_row]),
                               "preview_time": (preview_cue["start"] + preview_cue["end"]) / 2}
        for (index, _), lines in zip(rows, wrapped):
            layouts[index] = (size, lines, family)
    fonts_dir = output.parent / "fonts"
    fonts_dir.mkdir(exist_ok=True)
    for name in groups:
        path = Path(styles[name]["font_file"]).resolve(strict=True)
        sha256 = digest(path)
        destination = fonts_dir / f"{sha256}{path.suffix.lower()}"
        if destination.is_file() and digest(destination) == sha256:
            continue
        with tempfile.TemporaryDirectory(dir=fonts_dir) as temporary:
            staged = Path(temporary) / destination.name
            shutil.copyfile(path, staged)
            staged.replace(destination)
    header = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {width}\nPlayResY: {height}\n"
              "WrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: " + STYLE_FORMAT + "\n")
    style_lines, events, review_ids = [], [], []
    written_styles = set()
    for index, cue in enumerate(cues):
        identity = cue["id"]
        style = styles[require_style(cue["style"], styles, identity)]
        start, end = cue["start"], cue["end"]
        size, lines, family = layouts[index]
        if any(c in family for c in ",\r\n"):
            raise ValueError("字体族名不能用于 ASS")
        name = cue["style"]
        primary = color(style.get("primary", "#FFFFFF"))
        alignment = style.get("alignment", 2)
        if type(alignment) is not int or not 1 <= alignment <= 9:
            raise ValueError("字幕 alignment 须为 1～9")
        values = [name, family, size, primary, primary, color(style.get("outline", "#000000")),
                  "&H80000000", -1 if style.get("bold", "bold" in Path(style["font_file"]).stem.lower()) else 0,
                  0, 0, 0, 100, 100, 0, 0, 1, style.get("outline_width", 2),
                  style.get("shadow", 0), alignment, style.get("margin_l", 20),
                  style.get("margin_r", 20), style.get("margin_v", 10), 1]
        if name not in written_styles:
            style_lines.append("Style: " + ",".join(map(str, values)))
            written_styles.add(name)
        position = style.get("position")
        tags = ""
        if position is not None:
            if not isinstance(position, list) or len(position) != 2 or not all(map(is_number, position)):
                raise ValueError("字幕 position 须为 [x, y]")
            tags = r"{\pos(" + ",".join(map(str, position)) + ")}"
        if cue.get("emphasis") or cue.get("animation"):
            review_ids.append(identity)
        events.append(f"Dialogue: 0,{timestamp(start)},{timestamp(end)},{name},,0,0,0,,"
                      + tags + r"\N".join(escape(line) for line in lines))
    body = (header + "\n".join(style_lines) + "\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            + "\n".join(events) + "\n")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, delete=False) as stream:
        stream.write(body)
        temporary = Path(stream.name)
    temporary.replace(output)
    return {"status": "completed", "ass": str(output), "events": len(events), "style_layouts": style_layouts,
            "unsupported_effect_ids": review_ids, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subtitles", type=Path, required=True)
    parser.add_argument("--styles", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        data = read_object(args.subtitles, "字幕时间稿")
        receipt = render(data, args.output.resolve(), styles_path=args.styles)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        receipt = {"status": "error", "code": "subtitle_render_failed", "message": str(error)}
    print(json.dumps(receipt, ensure_ascii=False))
    return 0 if receipt["status"] == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
