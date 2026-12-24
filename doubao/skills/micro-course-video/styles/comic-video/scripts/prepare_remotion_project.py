#!/usr/bin/env python3
"""Prepare a self-contained Remotion render project from generated props."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
from typing import Any, Iterable
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "assets/remotion-template"


def iter_asset_paths(props: dict[str, Any]) -> Iterable[str]:
    for shot in props.get("shots", []):
        image = shot.get("image")
        if image:
            yield str(image)
        narration = shot.get("narrationAudio")
        if narration:
            yield str(narration)
    bgm = props.get("bgm")
    if isinstance(bgm, dict) and bgm.get("src"):
        yield str(bgm["src"])


def source_path(project: Path, value: str) -> Path | None:
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"}:
        return None
    declared = Path(value)
    candidate = declared if declared.is_absolute() else project / declared
    resolved = candidate.resolve()
    try:
        resolved.relative_to(project)
    except ValueError as exc:
        raise ValueError(f"asset escapes project directory: {value}") from exc
    if not resolved.is_file() or resolved.stat().st_size == 0:
        raise ValueError(f"asset is missing or empty: {value}")
    return resolved


def public_relative(project: Path, source: Path, declared: str) -> Path:
    normalized = declared.replace("\\", "/")
    if normalized.startswith("public/"):
        return Path(normalized[len("public/"):])
    return source.relative_to(project)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", required=True, type=Path)
    parser.add_argument("--props", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        project = args.project_dir.resolve()
        output = args.output.resolve()
        if output.exists() and any(output.iterdir()):
            raise ValueError(f"output directory must be empty or absent: {output}")
        props = json.loads(args.props.read_text(encoding="utf-8"))
        if not isinstance(props, dict) or props.get("schema") != "HISTORY_COMIC_REMOTION_PROPS":
            raise ValueError("props schema must equal HISTORY_COMIC_REMOTION_PROPS")
        if props.get("auditMode", "normal") != "normal":
            raise ValueError("prepare accepts only normal production props, not audit masks")
        if any(s.get("speechMode") not in {"narration", "silent"} or "dialogues" in s or "dialogueBubbles" in s for s in props.get("shots", [])):
            raise ValueError("unsupported dialogue fields/mode; production accepts only narration-first storyboards")
        shutil.copytree(
            TEMPLATE,
            output,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("node_modules", ".git", "*.log"),
        )
        public = output / "public"
        font_target = public / "fonts/NotoSansCJKsc-Bold.otf"
        font_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "assets/fonts/NotoSansCJKsc-Bold.otf", font_target)

        copied: list[str] = []
        seen: set[Path] = set()
        for declared in iter_asset_paths(props):
            source = source_path(project, declared)
            if source is None or source in seen:
                continue
            seen.add(source)
            relative = public_relative(project, source, declared)
            destination = (public / relative).resolve()
            try:
                destination.relative_to(public.resolve())
            except ValueError as exc:
                raise ValueError(f"unsafe public asset target: {declared}") from exc
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            copied.append(relative.as_posix())

        (output / "input-props.json").write_text(
            json.dumps(props, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps({
            "ok": True,
            "output": str(output),
            "copied_assets": copied,
            "asset_count": len(copied),
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
