#!/usr/bin/env python3
"""Render audit frames and derive subtitle bounds from the actual rendered mask."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image
from overlay_layout import card_bbox


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_digest(props: dict) -> str:
    return hashlib.sha256(json.dumps(props, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def mask_bbox(path: Path) -> list | None:
    with Image.open(path) as image:
        box = image.convert("L").point(lambda p: 255 if p > 16 else 0).getbbox()
    return [box[0], box[1], box[2]-box[0], box[3]-box[1]] if box else None


def expected_samples(props: dict) -> list[dict]:
    samples = []
    transition = props.get("timing", {}).get("transitionFrames", 18)
    for shot in props["shots"]:
        duration = shot["durationInFrames"]
        offset = min(duration-1, max(transition+2, duration//2))
        kind = "narration" if shot["speechMode"] == "narration" else "silent"
        samples.append({"id": f"{shot['id']}-{kind}", "shot_id": shot["id"], "kind": kind, "frame": shot["from"]+offset, "text": shot["subtitle"]["text"] if kind == "narration" else ""})
        for card in shot.get("namecards", []):
            samples.append({"id": f"{shot['id']}-namecard-{card['characterId']}", "shot_id": shot["id"], "kind": "namecard", "frame": shot["from"]+card["delayFrames"]+card["fadeInFrames"]+card["holdFrames"]//2, "text": card["name"], "bbox": card_bbox(card)})
    return samples


def build_audit(props_path: Path, render_project: Path, output: Path) -> dict:
    props = json.loads(props_path.read_text(encoding="utf-8"))
    if props.get("schema") != "HISTORY_COMIC_REMOTION_PROPS":
        raise ValueError("invalid props schema")
    output.mkdir(parents=True, exist_ok=False)
    executable = render_project / "node_modules/.bin/remotion"
    if not executable.is_file():
        raise ValueError("install Remotion dependencies in the prepared project first")
    prop_paths = {}
    for mode in ("normal", "subtitle-mask"):
        path = output / f"props-{mode}.json"
        path.write_text(json.dumps({**props, "auditMode": mode}, ensure_ascii=False), encoding="utf-8")
        prop_paths[mode] = path
    cache = {}
    entries = []
    for sample in expected_samples(props):
        for mode in ("normal", "subtitle-mask"):
            key = (sample["frame"], mode)
            if key not in cache:
                path = output / f"frame-{sample['frame']}-{mode}.png"
                subprocess.run([str(executable), "still", "src/index.ts", "HistoryComic", str(path), f"--props={prop_paths[mode]}", f"--frame={sample['frame']}", "--log=error"], cwd=render_project, check=True, capture_output=True, text=True, timeout=300)
                cache[key] = path
        screenshot = cache[(sample["frame"], "normal")]
        mask = cache[(sample["frame"], "subtitle-mask")]
        entry = {**sample, "screenshot": screenshot.name, "screenshot_sha256": digest(screenshot), "mask": mask.name, "mask_sha256": digest(mask), "line_count": 1 if sample["kind"] == "narration" else 0, "review": {"status": "pending", "reviewer": "", "checked_at": "", "notes": ""}}
        if sample["kind"] == "narration":
            entry["bbox"] = mask_bbox(mask)
            entry["measurement_source"] = "rendered-subtitle-mask"
        entries.append(entry)
    audit = {"schema": "HISTORY_COMIC_OVERLAY_AUDIT", "version": 2, "props_sha256": canonical_digest(props), "entries": entries, "manual_checks": ["text and name correctness", "no face/hand/key-object occlusion", "correct figure and readability"], "automatic_scope": "rendered subtitle bbox, safe margins, complete sample coverage, dimensions and hash binding; no face recognition/OCR"}
    (output / "overlay-audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--props", required=True, type=Path)
    parser.add_argument("--render-project", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    try:
        audit = build_audit(args.props.resolve(), args.render_project.resolve(), args.output_dir.resolve())
        print(json.dumps({"ok": True, "samples": len(audit["entries"]), "audit": str(args.output_dir.resolve()/"overlay-audit.json"), "manual_review": "pending"}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

if __name__ == "__main__":
    sys.exit(main())
