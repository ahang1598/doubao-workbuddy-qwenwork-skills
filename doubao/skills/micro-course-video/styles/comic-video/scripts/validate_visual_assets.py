#!/usr/bin/env python3
"""Validate deterministic visual asset coverage for a production manifest."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def probe_image(path: Path, ffprobe: str) -> tuple[int, int]:
    result = subprocess.run(
        [
            ffprobe, "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "json", str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(result.stdout)
    streams = payload.get("streams", [])
    if not streams:
        raise ValueError("no image stream")
    return int(streams[0].get("width", 0)), int(streams[0].get("height", 0))


def resolve(project: Path, value: Any, label: str, errors: list[str]) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label} path is required")
        return None
    path = Path(value)
    if not path.is_absolute():
        path = project / path
    try:
        path = path.resolve()
        path.relative_to(project)
    except ValueError:
        errors.append(f"{label} escapes project directory: {value}")
        return None
    if not path.is_file() or path.stat().st_size == 0:
        errors.append(f"{label} is missing or empty: {value}")
        return None
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate visual assets against a production manifest")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--project-dir", type=Path, default=Path.cwd())
    args = parser.parse_args()
    errors: list[str] = []
    warnings: list[str] = []
    project = args.project_dir.resolve()
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        parser.error("ffprobe was not found in PATH")
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "errors": [f"invalid manifest: {exc}"]}, ensure_ascii=False, indent=2))
        return 1
    if manifest.get("schema") != "HISTORY_COMIC_PRODUCTION_MANIFEST":
        errors.append("manifest schema must equal HISTORY_COMIC_PRODUCTION_MANIFEST")
    expected_scene_size = (int(manifest.get("width", 0)), int(manifest.get("height", 0)))
    assets: list[tuple[str, Path, str]] = []
    for kind, items in (("character", manifest.get("characters")), ("location", manifest.get("locations"))):
        if not isinstance(items, list):
            errors.append(f"manifest {kind}s must be an array")
            continue
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append(f"manifest {kind}s[{index}] must be an object")
                continue
            label = f"{kind}:{item.get('id', index)}"
            path = resolve(project, item.get("asset_path"), label, errors)
            if path:
                assets.append((label, path, "reference"))
    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        errors.append("manifest shots must be a non-empty array")
        shots = []
    shot_paths: dict[str, Path] = {}
    for index, shot in enumerate(shots):
        if not isinstance(shot, dict):
            errors.append(f"manifest shots[{index}] must be an object")
            continue
        shot_id = str(shot.get("shot_id", "")).strip()
        path = resolve(project, shot.get("image_path"), f"shot:{shot_id or index}", errors)
        if path:
            shot_paths[shot_id] = path
            assets.append((f"shot:{shot_id}", path, "scene"))
        source_id = shot.get("reuse_source_id")
        if shot.get("material_status") == "reuse_existing":
            if source_id not in shot_paths:
                errors.append(f"shot:{shot_id} reuses unknown or later shot: {source_id}")
            elif path and path != shot_paths[source_id]:
                errors.append(f"shot:{shot_id} must reuse the exact image path of {source_id}")
    seen_paths: set[Path] = set()
    checked = 0
    for label, path, kind in assets:
        if path in seen_paths:
            continue
        seen_paths.add(path)
        try:
            width, height = probe_image(path, ffprobe)
            checked += 1
            if width <= 0 or height <= 0:
                errors.append(f"{label} has invalid dimensions")
            elif kind == "scene" and (width, height) != expected_scene_size:
                errors.append(
                    f"{label} is {width}x{height}, expected {expected_scene_size[0]}x{expected_scene_size[1]}"
                )
        except (subprocess.CalledProcessError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"{label} cannot be decoded as an image: {exc}")
    visual_groups = manifest.get("visual_groups")
    if not isinstance(visual_groups, dict) or not visual_groups:
        errors.append("manifest visual_groups must be a non-empty object")
    summary = {
        "valid": not errors,
        "project_dir": str(project),
        "checked_unique_images": checked,
        "shot_count": len(shots),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
