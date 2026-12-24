"""Burn timed, plain-text SRT dialogue onto a rough highlight cut."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from finish_highlight import streams, video_stream


SRT_TIME = r"([0-9]{2}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
SRT_TIMING = re.compile(rf"{SRT_TIME}\s+-->\s+{SRT_TIME}")


def milliseconds(parts):
    hours, minutes, seconds, millis = map(int, parts)
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def ass_time(ms):
    seconds, hundredths = divmod(ms // 10, 100)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours}:{minutes:02}:{seconds:02}.{hundredths:02}"


def ass_text(line):
    # Keep SRT text literal when libass parses ASS overrides and line breaks.
    return line.replace("\\", "\\\u200c").replace("{", r"\{").replace("}", r"\}")


def read_cues(srt, duration_ms):
    content = srt.read_text(encoding="utf-8-sig").strip()
    if not content:
        raise ValueError("Supply at least one timed dialogue cue")
    cues = []
    previous_end = 0
    for number, block in enumerate(re.split(r"\n(?:[ \t]*\n)+", content), 1):
        lines = block.splitlines()
        if lines[0].strip().isdigit():
            lines = lines[1:]
        timing = SRT_TIMING.fullmatch(lines[0].strip()) if lines else None
        if not timing or len(lines) < 2:
            raise ValueError(f"Cue {number} needs a valid SRT time range and dialogue text")
        text = [line.strip() for line in lines[1:]]
        if len(text) > 2:
            raise ValueError(f"Cue {number} needs at most two lines. Split it at an audible phrase boundary")
        start, end = (milliseconds(timing.groups()[i:i + 4]) for i in (0, 4))
        if start < previous_end or start // 10 >= end // 10 or end > duration_ms:
            raise ValueError(f"Cue {number} needs an ordered, non-overlapping range inside the rough cut")
        cues.append((start, end, r"\N".join(map(ass_text, text))))
        previous_end = end
    return cues


def write_ass(path, width, height, style, cues):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: {style}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = [f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Dialogue,,0,0,0,,{text}\n"
              for start, end, text in cues]
    path.write_text(header + "".join(events), encoding="utf-8")


def validate_layout(work, width, height, style, cues, margin_x, outline):
    # Give overlong lines space to render so clipping cannot hide the overflow.
    probe_width = width * 2
    probes = [(index * 1000, (index + 1) * 1000, text) for index, (_, _, text) in enumerate(cues)]
    write_ass(work / "probe.ass", probe_width, height, style, probes)
    result = subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1", "-f", "lavfi",
        "-i", f"color=black:s={probe_width}x{height}:r=1:d={len(cues)}",
        "-vf", "ass=probe.ass:shaping=complex,bbox=min_val=24,metadata=mode=print:file=-",
        "-f", "null", "-",
    ], cwd=work, capture_output=True, text=True, check=True)
    bounds = {}
    for frame in result.stdout.split("frame:")[1:]:
        index, *fields = frame.splitlines()
        bounds[int(index.split()[0])] = dict(line.split("=", 1) for line in fields if "=" in line)
    for index in range(len(cues)):
        label = f"Cue {index + 1}"
        if index not in bounds:
            raise ValueError(f"{label} produced no visible text. Check its text and font")
        box = bounds[index]
        if int(box["lavfi.bbox.w"]) + 2 * outline > width - 2 * margin_x:
            raise ValueError(f"{label} is too wide. Rewrap it or split it at an audible phrase boundary")
        if (int(box["lavfi.bbox.y1"]) - outline < height * 0.04
                or int(box["lavfi.bbox.y2"]) + outline >= height * 0.96
                or int(box["lavfi.bbox.h"]) + 2 * outline > height * 0.13):
            raise ValueError(f"{label} exceeds the vertical safe area. Adjust the subtitle style or split the cue")


def render(args):
    rough, srt, output = (path.resolve() for path in (args.rough, args.srt, args.output))
    if output.suffix.lower() != ".mp4" or output in (rough, srt):
        raise ValueError("Choose a separate MP4 output path")
    if not args.font_name.strip() or any(char in args.font_name for char in ",\r\n"):
        raise ValueError("Supply one font family name with --font-name")
    video = video_stream(streams(rough))
    width, height = video["width"], video["height"]
    cues = read_cues(srt, round(float(video["duration"]) * 1000))
    portrait = height > width
    font_percent = args.font_size_percent or (4.0 if portrait else 3.8)
    horizontal_margin = args.margin_x_percent or (10.0 if portrait else 7.0)
    vertical_margin = args.margin_y_percent or (18.0 if portrait and args.position == "bottom" else 7.0)
    font_size = round(height * font_percent / 100)
    margin_x = round(width * horizontal_margin / 100)
    margin_y = round(height * vertical_margin / 100)
    alignment = 2 if args.position == "bottom" else 8
    outline = max(1, round(font_size * 0.06))
    style = (f"Dialogue,{args.font_name},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,"
             f"0,0,0,0,100,100,0,0,1,{outline},0,{alignment},{margin_x},{margin_x},{margin_y},1")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        work = Path(directory)
        validate_layout(work, width, height, style, cues, margin_x, outline)
        write_ass(work / "dialogue.ass", width, height, style, cues)
        pending = work / "cut.mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(rough), "-map", "0:v:0", "-map", "0:a?",
            "-vf", "ass=dialogue.ass:shaping=complex", "-c:v", "libx264", "-preset", "fast",
            "-crf", "18", "-c:a", "copy", "-movflags", "+faststart", str(pending),
        ], cwd=work, check=True)
        pending.replace(output)
    return {"file": str(output), "cues": len(cues), "font_size": font_size,
            "position": args.position, "margin_x": margin_x, "margin_y": margin_y}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rough", type=Path, help="Rough cut MP4 without these dialogue captions")
    parser.add_argument("srt", type=Path, help="Plain UTF-8 SRT on the rough cut timeline")
    parser.add_argument("output", type=Path, help="Subtitled cut MP4 to review before finishing")
    parser.add_argument("--font-name", default="sans-serif", help="Font family on the render host")
    parser.add_argument("--position", choices=("bottom", "top"), default="bottom", help="Centered subtitle position")
    parser.add_argument("--font-size-percent", type=float, help="Percent of output height (2 to 4.5, default 4 portrait / 3.8 otherwise)")
    parser.add_argument("--margin-x-percent", type=float, help="Percent of output width per side (5 to 20, default 10 portrait / 7 otherwise)")
    parser.add_argument("--margin-y-percent", type=float, help="Percent of output height (5 to 30, default 18 at portrait bottom / 7 otherwise)")
    args = parser.parse_args()
    for option, value, minimum, maximum in (
        ("--font-size-percent", args.font_size_percent, 2, 4.5),
        ("--margin-x-percent", args.margin_x_percent, 5, 20),
        ("--margin-y-percent", args.margin_y_percent, 5, 30),
    ):
        if value is not None and not minimum <= value <= maximum:
            parser.error(f"{option} must be between {minimum} and {maximum}")
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        print(json.dumps(render(args), ensure_ascii=False))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", None) or str(error)
        print(f"Dialogue render: {detail.strip()}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
