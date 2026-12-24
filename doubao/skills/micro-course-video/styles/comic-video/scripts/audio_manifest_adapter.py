#!/usr/bin/env python3
"""Bridge locked story packages, sound-workflow results, and the audio manifest."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any, Iterable


AUDIO_SCHEMA = "HISTORY_COMIC_AUDIO_MANIFEST"
TTS_PROVIDER = "doubao"
DEFAULT_NARRATOR_VOICE = "zh_female_wenroutaozi_uranus_bigtts"


def load_object(path: Path, label: str) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{label} must be a JSON object")
    return payload


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def iter_shots(package: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for scene in sorted(package.get("scenes", []), key=lambda item: item["order"]):
        for shot in scene.get("shots", []):
            yield shot


def segment_map(package: dict[str, Any]) -> dict[str, dict[str, Any]]:
    segments: dict[str, dict[str, Any]] = {}
    for shot in iter_shots(package):
        shot_id = str(shot.get("id") or "").strip()
        narration = str(shot.get("narration") or "").strip()
        if narration:
            line_id = f"{shot_id}-narration"
            segments[line_id] = {
                "line_id": line_id,
                "type": "narration",
                "shot_id": shot_id,
                "speaker_id": "narrator",
                "text": shot["narration"],
            }
        if "dialogues" in shot:
            raise ValueError("unsupported field: dialogues; accept only narration-first storyboards")
    return segments


def build_case(package: dict[str, Any], voice_map: dict[str, Any]) -> dict[str, Any]:
    from validate_preproduction_package import validate
    errors, _, _ = validate(package, require_locked=True)
    if errors:
        raise ValueError("invalid locked package: " + "; ".join(errors))
    if any(key != "narrator" for key in voice_map):
        raise ValueError("voice-map may only contain narrator; character voices are no longer supported")
    segments = segment_map(package)
    grouped: dict[str, list[dict[str, str]]] = {}
    for segment in segments.values():
        grouped.setdefault(segment["speaker_id"], []).append({
            "line_id": segment["line_id"],
            "text": segment["text"],
        })

    characters = {item["id"]: item for item in package.get("characters", [])}
    roles: list[dict[str, Any]] = []
    for speaker_id, lines in grouped.items():
        if speaker_id == "narrator":
            direction = package.get("narrator_direction") or {}
            context = "；".join(
                str(direction.get(key) or "")
                for key in ("tone", "pace", "energy", "emotion_curve")
                if direction.get(key)
            )
            roles.append({
                "role_id": "narrator",
                "name": "旁白",
                "voice_id": str(voice_map.get("narrator") or DEFAULT_NARRATOR_VOICE),
                "context_texts": [context or "沉稳讲述，适合儿童理解"],
                "lines": lines,
            })
            continue
    if not roles:
        raise ValueError("package contains no spoken lines")
    return {"provider": TTS_PROVIDER, "roles": roles, "audio": {"format": "mp3", "sample_rate": 24000}}


def build_manifest(package: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    from validate_preproduction_package import validate
    errors, _, _ = validate(package, require_locked=True)
    if errors:
        raise ValueError("invalid locked package: " + "; ".join(errors))
    expected = segment_map(package)
    result_assets = result.get("assets")
    if not isinstance(result_assets, list):
        raise ValueError("sound result.assets must be an array")
    by_line: dict[str, dict[str, Any]] = {}
    for index, asset in enumerate(result_assets):
        if not isinstance(asset, dict):
            raise ValueError(f"sound result asset #{index} must be an object")
        line_id = str(asset.get("line_id") or "").strip()
        if not line_id or line_id in by_line:
            raise ValueError(f"sound result has missing or duplicate line_id: {line_id}")
        if line_id not in expected:
            raise ValueError(f"sound result contains unexpected line: {line_id}")
        if asset.get("text") is not None and asset["text"] != expected[line_id]["text"]:
            raise ValueError(f"sound result text differs from locked narration: {line_id}")
        by_line[line_id] = asset

    assets: list[dict[str, Any]] = []
    for line_id, segment in expected.items():
        asset = by_line.get(line_id)
        if not asset:
            raise ValueError(f"sound result is missing line: {line_id}")
        if asset.get("status_code") != 0 or not str(asset.get("audio_url") or "").strip():
            raise ValueError(f"sound generation failed for line: {line_id}")
        item: dict[str, Any] = {
            "type": segment["type"],
            "shot_id": segment["shot_id"],
            "text": segment["text"],
            "voice_id": asset.get("voice_id"),
            "url": asset["audio_url"],
        }
        item["output"] = f"public/narration/{segment['shot_id']}.mp3"
        assets.append(item)

    for shot in iter_shots(package):
        if not str(shot.get("narration") or "").strip():
            assets.append({
                "type": "timing_only",
                "shot_id": shot["id"],
                "duration_seconds": float(shot.get("duration_seconds") or 1.2),
            })
    return {
        "schema": AUDIO_SCHEMA,
        "defaults": {"narrator_voice_id": DEFAULT_NARRATOR_VOICE},
        "assets": assets,
    }


def safe_local_path(base_dir: Path, value: Any) -> Path:
    base_dir = base_dir.resolve()
    if not value:
        raise ValueError("audio output path is required")
    declared = Path(str(value))
    if not str(declared):
        raise ValueError("audio output path is required")
    candidate = declared if declared.is_absolute() else base_dir / declared
    resolved = candidate.resolve()
    try:
        resolved.relative_to(base_dir)
    except ValueError as exc:
        raise ValueError(f"audio output escapes base directory: {value}") from exc
    if not resolved.is_file() or resolved.stat().st_size == 0:
        raise ValueError(f"audio output is missing or empty: {value}")
    return resolved


def probe_duration(path: Path, ffprobe: str) -> float:
    completed = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    duration = float(completed.stdout.strip())
    if duration <= 0:
        raise ValueError(f"audio duration is not positive: {path}")
    return round(duration, 6)


def finalize_manifest(manifest: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    if manifest.get("schema") != AUDIO_SCHEMA:
        raise ValueError(f"manifest schema must equal {AUDIO_SCHEMA}")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise ValueError("ffprobe was not found in PATH")
    assets = manifest.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("manifest.assets must be a non-empty array")
    from audio_quality import inspect_audio
    finalized = json.loads(json.dumps(manifest, ensure_ascii=False))
    finalized["quality"] = {"manual_listening_required": True, "warnings": []}
    voices = set()
    for item in finalized["assets"]:
        if not isinstance(item, dict) or item.get("type") not in {"narration", "timing_only"}:
            raise ValueError("finalize supports only narration and timing_only")
        if item.get("type") == "timing_only":
            continue
        path = safe_local_path(base_dir, item.get("output"))
        report = inspect_audio(path, item.get("text", ""))
        if not report["valid"]:
            raise ValueError(f"audio quality failed {item.get('shot_id')}: {report['errors']}")
        item["duration_seconds"] = round(report["duration_seconds"], 6)
        item["quality"] = report
        finalized["quality"]["warnings"].extend([f"{item.get('shot_id')}: {w}" for w in report["warnings"]])
        voice = item.get("voice_id")
        if not isinstance(voice, str) or not voice.strip():
            raise ValueError("narration asset requires voice_id")
        voices.add(voice)
    if len(voices) != 1:
        raise ValueError("finalized narration must use a single consistent voice")
    return finalized


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    case_parser = subparsers.add_parser("case", help="Build a sound prepared case")
    case_parser.add_argument("--package", required=True, type=Path)
    case_parser.add_argument("--voice-map", type=Path)
    case_parser.add_argument("--output", required=True, type=Path)

    manifest_parser = subparsers.add_parser("manifest", help="Build a downloadable audio manifest")
    manifest_parser.add_argument("--package", required=True, type=Path)
    manifest_parser.add_argument("--result", required=True, type=Path)
    manifest_parser.add_argument("--output", required=True, type=Path)

    finalize_parser = subparsers.add_parser("finalize", help="Probe downloaded audio durations")
    finalize_parser.add_argument("--manifest", required=True, type=Path)
    finalize_parser.add_argument("--base-dir", default=Path.cwd(), type=Path)
    finalize_parser.add_argument("--output", required=True, type=Path)

    args = parser.parse_args()
    try:
        if args.command == "case":
            package = load_object(args.package, "package")
            voice_map = load_object(args.voice_map, "voice map") if args.voice_map else {}
            output = build_case(package, voice_map)
        elif args.command == "manifest":
            output = build_manifest(
                load_object(args.package, "package"),
                load_object(args.result, "sound result"),
            )
        else:
            output = finalize_manifest(
                load_object(args.manifest, "audio manifest"),
                args.base_dir.resolve(),
            )
        write_json(args.output, output)
        print(json.dumps({"ok": True, "output": str(args.output.resolve())}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
