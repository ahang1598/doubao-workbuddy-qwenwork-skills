"""Check the highlight title footprint against protected regions and hide ranges."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys


SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from title_safety import analyze, range_arguments


def check(plan, *, style, width, height, title, offset_y, frames, fps,
          hide_ranges=(), title_ms=-1):
    report, required, _ = analyze(
        plan, style=style, width=width, height=height, title=title,
        offset_y=offset_y, frames=frames, fps=fps, hide_ranges=hide_ranges, title_ms=title_ms,
    )
    if report["status"] == "failed":
        report["suggested_title_hide_ranges"] = range_arguments(required)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON plan of output-time intervals and normalized boxes")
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
    parser.add_argument("--output", type=Path, help="Optional JSON receipt path")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        report = check(
            args.plan, style=args.style, width=args.width, height=args.height,
            title=args.title, offset_y=args.title_offset_y, frames=args.frames,
            fps=args.fps, hide_ranges=args.title_hide_range, title_ms=args.title_ms,
        )
        text = json.dumps(report, ensure_ascii=False)
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0 if report["status"] == "passed" else 1
    except (OSError, ValueError) as error:
        print(f"Title safety check: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
