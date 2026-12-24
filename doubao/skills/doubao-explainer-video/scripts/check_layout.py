#!/usr/bin/env python3
"""Check declared layout bounds sampled from the actual rendering pipeline."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

RUNTIME = Path(__file__).resolve().parents[1] / "assets" / "layout-runtime" / "geometry.py"
spec = importlib.util.spec_from_file_location("code_video_layout_geometry", RUNTIME)
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def main(argv=None):
    parser = argparse.ArgumentParser(description=(
        "Check final-pixel bounds from JSON {frames:[{frame:0,viewport,boxes,...}]} "
        "or one frame object. Coverage is declared-only, not whole-frame or visual approval. "
        "Dynamic records MUST be measured during rendering or generated from the SAME "
        "coordinate parameters used to render, never hand-written ideal bounds. "
        "Sample motion/scale extrema, text changes and transition endpoints, not just frame 0."
    ))
    parser.add_argument("input", type=Path, help="JSON exported by rendering code")
    parser.add_argument("--output", type=Path, help="optional JSON report path; must differ from input")
    args = parser.parse_args(argv)
    if args.output and (args.output.resolve() == args.input.resolve()
                        or (args.output.exists() and args.input.exists() and args.output.samefile(args.input))):
        parser.error("--output must not overwrite the input JSON")
    try:
        document = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError("input must be an object")
        frames = document.get("frames", [document])
        if not isinstance(frames, list) or not frames:
            raise ValueError("frames must be a non-empty array")
    except (OSError, UnicodeError, ValueError) as exc:
        print("layout input error: " + str(exc), file=sys.stderr)
        return 2
    reports = []
    for index, frame in enumerate(frames):
        try:
            report = geometry.assert_layout_frame(frame)
        except geometry.LayoutError as exc:
            report = exc.report
        number = frame.get("frame", index) if isinstance(frame, dict) else index
        if not isinstance(number, int) or isinstance(number, bool) or number < 0:
            report["ok"] = False
            report["errors"].append({"code": "invalid_frame_number", "message": "frame must be a non-negative integer"})
        reports.append({"frame": number if isinstance(number, int) and not isinstance(number, bool) else index, **report})
    failed = [report["frame"] for report in reports if not report["ok"]]
    checked_elements = sum(len(item['checkedIds']) for item in reports)
    if not checked_elements:
        for item in reports:
            item['ok'] = False
            item['errors'].append({'code': 'no_layout_coverage', 'message': 'No visible declared elements were checked'})
        failed = [item['frame'] for item in reports]
    report = {
        "ok": not failed, "coverage": "declared-only",
        "limitation": "Only declared boxes/relationships at supplied frames are checked; this is not visual acceptance.",
        "checkedFrameCount": len(reports), "checkedElementInstances": checked_elements,
        "checkCount": sum(item["checkCount"] for item in reports),
        "failedFrames": failed, "frames": reports,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text, encoding="utf-8")
        except OSError as exc:
            print("layout report error: " + str(exc), file=sys.stderr)
            return 2
    print(text, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
