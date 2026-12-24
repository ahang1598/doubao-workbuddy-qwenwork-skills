"""Prepare a standalone local HyperFrames project for a short-drama overlay."""

import argparse
from fractions import Fraction
from html import escape
import json
import math
from pathlib import Path
import re
from shutil import copy2, copytree
import sys


SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from title_safety import analyze, merge_ranges, parse_hidden_ranges, range_arguments


def title_hidden_ranges(values, seconds):
    return parse_hidden_ranges(values, seconds)


def prepare(args):
    assets = Path(__file__).resolve().parents[1] / "assets" / "hyperframes"
    if min(args.width, args.height, args.frames) <= 0 or args.fps <= 0:
        raise ValueError("Canvas, FPS, and frame count must be positive")
    if not args.title.strip() or len(args.title) > 40:
        raise ValueError("Use a confirmed drama title with 1–40 characters")
    if not math.isfinite(args.title_offset_y) or not -35 <= args.title_offset_y <= 15:
        raise ValueError("Title offset must be between -35 and 15")
    if min(args.title_ms, args.badge_ms, args.disclaimer_ms) < -1:
        raise ValueError("Element duration must be -1, 0, or positive milliseconds")
    seconds = args.frames / args.fps
    hidden = title_hidden_ranges(args.title_hide_range, seconds)
    plan_path = getattr(args, "protection_plan", None)
    if plan_path is not None:
        safety, required, _ = analyze(
            plan_path, style=args.style, width=args.width, height=args.height, title=args.title,
            offset_y=args.title_offset_y, frames=args.frames, fps=args.fps,
            hide_ranges=args.title_hide_range, title_ms=args.title_ms,
        )
        if args.title_ms != 0 and required:
            hidden = merge_ranges([*hidden, *required])
            safety, _, _ = analyze(
                plan_path, style=args.style, width=args.width, height=args.height, title=args.title,
                offset_y=args.title_offset_y, frames=args.frames, fps=args.fps,
                hide_ranges=hidden, title_ms=args.title_ms,
            )
    elif args.title_ms == 0:
        safety = {"status": "passed", "reason": "Title is hidden for the whole output"}
    else:
        safety = {
            "status": "unchecked",
            "issues": [
                "No title-protection plan supplied; title overlap with faces, nameplates, "
                "captions and on-screen text is not verified."
            ],
        }
    copytree(assets / f"short-drama-highlight-{args.style}", args.output)
    project_assets = args.output / "assets"
    for path in (assets / "shared").iterdir():
        copy2(path, project_assets)
    if args.fire_atlas is not None:
        copy2(args.fire_atlas, project_assets / "short-drama-badge-fire.webp")

    settings = {
        "width": args.width, "height": args.height, "duration-ms": round(seconds * 1000),
        "title": args.title, "title-offset-y": args.title_offset_y,
        "title-duration-ms": args.title_ms, "badge-duration-ms": args.badge_ms,
        "disclaimer-duration-ms": args.disclaimer_ms,
    }
    props_path = args.output / "props.html"
    props = props_path.read_text(encoding="utf-8")
    props = re.sub(r' data-composition-id="[^"]*"', '', props, count=1)
    for key, value in settings.items():
        props = re.sub(fr'data-{key}="[^"]*"', lambda _: f'data-{key}="{escape(str(value))}"', props, count=1)
    props_path.write_text(props, encoding="utf-8")

    index_path = args.output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    root_attrs = f'data-width="{args.width}" data-height="{args.height}" data-duration="{float(seconds):.12f}"'
    # The standalone CLI compiles the root from static HTML. The template JS
    # also reads props.html for artwork and layout.
    index = index.replace('data-composition-src="./props.html"', root_attrs, 1)
    index = index.replace('data-fps="30"', f'data-fps="{args.fps}"', 1)
    if args.width > args.height:
        index = index.replace('"base":[720,1280]', f'"base":[{args.width},{args.height}]', 1)
        index = index.replace(
            'width:720px;height:1280px',
            f'width:{args.width}px;height:{args.height}px',
            1,
        )
        index = index.replace('width: 720px !important', f'width: {args.width}px !important')
        index = index.replace('height: 1280px !important', f'height: {args.height}px !important')
        index = index.replace(
            'Math.min(width / 720, height / 1280)',
            'Math.min(width / 1280, height / 720)',
            1,
        )
        index = index.replace('const horizontalScale = width / 720;', 'const horizontalScale = width / 1280;', 1)
        index = index.replace('Math.min(w/720,h/1280)', 'Math.min(w/1280,h/720)', 1)
    if args.fire_atlas is None:
        index = index.replace("fireAtlas.src = './assets/short-drama-badge-fire.webp';", "")
    if hidden and args.title_ms != 0:
        def mask_title(match):
            indent, target = match.group(1, 2)
            changes = [match[0]]
            for start, end in hidden:
                changes.append(f"{indent}result.set({target}, {{display:'none'}}, {float(start)});")
                if end < seconds:
                    changes.append(f"{indent}result.set({target}, {{display:'flex'}}, {float(end)});")
            return "\n".join(changes)

        index, count = re.subn(
            r"(?m)^([ \t]*)showFor\(result,\s*([^,]+),[^;\n]*p\.titleDurationMs[^;\n]*\);$",
            mask_title, index,
        )
        if count != 1:
            raise ValueError("Could not apply title hide ranges to the template")
    index_path.write_text(index, encoding="utf-8")
    (args.output / "title-safety.json").write_text(
        json.dumps(safety, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "project": str(args.output),
        "title_safety": safety["status"],
        "title_safety_file": str(args.output / "title-safety.json"),
        "title_hide_ranges": range_arguments(hidden),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New task-local project directory")
    parser.add_argument("--style", choices=("silver", "darks"), required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    parser.add_argument("--frames", type=int, required=True, help="Total output frames, including the ending")
    parser.add_argument("--fps", type=Fraction, required=True)
    parser.add_argument("--title-offset-y", type=float, default=10)
    parser.add_argument("--title-ms", type=int, default=-1)
    parser.add_argument("--title-hide-range", action="append", default=[], metavar="START:END",
                        help="Hide only the title in this output-time range in seconds; repeat as needed")
    parser.add_argument("--protection-plan", type=Path,
                        help="JSON plan of output-time intervals and normalized protected boxes")
    parser.add_argument("--badge-ms", type=int, default=-1)
    parser.add_argument("--disclaimer-ms", type=int, default=-1)
    parser.add_argument("--fire-atlas", type=Path)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        print(json.dumps(prepare(args), ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
