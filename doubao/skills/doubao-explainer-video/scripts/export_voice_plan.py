#!/usr/bin/env python3
"""Export a derived local voice-request view; never render or generate audio."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys


ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


class ExportError(ValueError):
    """Errors omit authored text and arbitrary input values."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ExportError(message)


def voice_view(plan) -> dict:
    """Select audio tracks only; source file paths and text remain unchanged."""
    require(isinstance(plan, dict), "INVALID_COMPOSITION: expected an object.")
    require(plan.get("audioMode") == "narration",
            "INVALID_AUDIO_MODE: the source composition must use audioMode=narration.")
    tracks = plan.get("audio")
    require(isinstance(tracks, list), "INVALID_AUDIO: expected an audio array.")
    scenes, identifiers = [], set()
    for track in tracks:
        require(isinstance(track, dict), "INVALID_AUDIO: each track must be an object.")
        identifier = track.get("id")
        require(isinstance(identifier, str) and ID.fullmatch(identifier) is not None,
                "INVALID_AUDIO_ID: tracks need stable lowercase identifiers.")
        require(identifier not in identifiers, "DUPLICATE_AUDIO_ID: each audio ID must appear once.")
        identifiers.add(identifier)
        if track.get("role") != "narration":
            continue
        text, file = track.get("text"), track.get("file")
        require(isinstance(text, str) and bool(text.strip()),
                "MISSING_NARRATION_TEXT: narration requires nonempty full text.")
        require(isinstance(file, str) and bool(file.strip())
                and not Path(file).is_absolute() and ".." not in Path(file).parts
                and not any(c in file for c in ("\\", ":", "?", "#"))
                and not any(ord(c) < 32 for c in file),
                "INVALID_AUDIO_FILE: use a local path relative to the composition directory.")
        scenes.append({"id": identifier, "narration": {"text": text, "audioFile": file}})
    require(bool(scenes), "NO_NARRATION: the composition contains no narration tracks.")
    return {"audioMode": "narration", "scenes": scenes}


def export_voice_plan(composition: Path, output_directory: Path) -> tuple[Path, int]:
    """Write one new video-plan.json without inspecting media or registry data.

    The fixed output is intentionally exclusive: a derived view is regenerated
    in a fresh work directory, never overwritten over a source plan or registry.
    audioFile still refers to the composition directory, not this temporary view.
    """
    composition = Path(composition)
    try:
        plan = json.loads(composition.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise ExportError("INVALID_JSON: cannot read valid local composition JSON.") from error
    view = voice_view(plan)
    output_directory = Path(output_directory)
    destination = output_directory / "video-plan.json"
    protected = [composition]
    for base in (composition.parent, output_directory):
        protected.extend(base / name for name in ("audio-registry.json", "composition-audio-registry.json"))
    require(all(destination.resolve() != source.resolve() for source in protected),
            "PROTECTED_INPUT: the derived view cannot replace source or registry files.")
    # Validate the complete source and serialize before creating any output.
    content = json.dumps(view, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    output_directory.mkdir(parents=True, exist_ok=True)
    try:
        # x also refuses dangling symlinks, hard links and an output created
        # after validation. Never overwrite an unrelated or stale project view.
        with destination.open("x", encoding="utf-8") as stream:
            stream.write(content)
    except FileExistsError as error:
        raise ExportError("OUTPUT_EXISTS: choose a fresh work directory; no existing file was replaced.") from error
    return destination, len(view["scenes"])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("composition", type=Path, help="Source composition.json; remains the authoring source.")
    parser.add_argument("--output-directory", required=True, type=Path,
                        help="A work directory with no existing video-plan.json.")
    args = parser.parse_args(argv)
    try:
        _, count = export_voice_plan(args.composition, args.output_directory)
        print(f"Exported derived voice-request view; narration_tracks={count}; generated_audio=false.")
        return 0
    except ExportError as error:
        print(error, file=sys.stderr)
    except (OSError, UnicodeError, RuntimeError):
        print("LOCAL_IO_ERROR: unable to create the local derived view.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
