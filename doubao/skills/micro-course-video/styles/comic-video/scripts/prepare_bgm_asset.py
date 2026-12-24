#!/usr/bin/env python3
"""Prepare a single, confirmed background-music track for the Remotion render.

Input  : input/bgm-selection.json (HISTORY_COMIC_BGM_SELECTION), the style-matched
         BGM picked from `run_sound_workflow.py bgm-recommend/bgm-catalog`.
Output : input/bgm-asset.json (HISTORY_COMIC_BGM_ASSET) plus public/bgm/<bgm_id>.mp3.

The first version supports exactly one global instrumental track that runs across the
whole video. Narration stays the only human voice; vocal songs are rejected. Multi-track
/ per-scene segmented scoring is intentionally not accepted here.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


SELECTION_SCHEMA = "HISTORY_COMIC_BGM_SELECTION"
ASSET_SCHEMA = "HISTORY_COMIC_BGM_ASSET"
DEFAULT_VOLUME = 0.18
DEFAULT_FADE_IN_FRAMES = 30
DEFAULT_FADE_OUT_FRAMES = 45
VOLUME_RANGE = (0.05, 0.5)


BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
BLOCKED_HOST_PREFIXES = ("127.", "10.", "192.168.", "169.254.", "::1")


def assert_public_http_url(url: str, label: str) -> None:
    """Reject non-HTTP(S) schemes and local/intranet hosts before downloading."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"{label} must be an HTTP(S) URL")
    host = (parsed.hostname or "").lower()
    if (
        not host
        or host in BLOCKED_HOSTS
        or host.startswith(BLOCKED_HOST_PREFIXES)
        or host.endswith(".local")
    ):
        raise ValueError(f"{label} must point to a public host, got: {host or '<empty>'}")
MAX_FADE_FRAMES = 600
SAFE_ID_PATTERN = re.compile(r"[^A-Za-z0-9_-]+")
# Words that indicate a singing/speaking music track; instrumental cues explicitly say
# "no vocals / pure instrumental", which exempts them.
VOCAL_HINTS = ("人声", "演唱", "歌词", "歌曲", "声乐", "吟唱", "合唱", "独唱", "vocal", "choir", "vocals")
INSTRUMENTAL_HINTS = ("无人声", "无歌词", "没有人声", "纯音乐", "纯器乐", "器乐", "instrumental")


def fail(message: str) -> int:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False), file=sys.stderr)
    return 1


def load_selection(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema") != SELECTION_SCHEMA:
        raise ValueError(f"selection schema must equal {SELECTION_SCHEMA}")
    tracks = payload.get("tracks")
    if not isinstance(tracks, list) or not tracks:
        raise ValueError("selection must contain a non-empty tracks array")
    if len(tracks) != 1:
        raise ValueError(
            "only one global BGM track is supported; per-scene segmented scoring is not accepted"
        )
    track = tracks[0]
    if not isinstance(track, dict):
        raise ValueError("bgm track must be an object")
    bgm_id = str(track.get("bgm_id") or "").strip()
    name = str(track.get("name") or "").strip()
    audio_url = str(track.get("audio_url") or "").strip()
    if not bgm_id or not name or not audio_url:
        raise ValueError("bgm track requires bgm_id, name and audio_url")
    assert_public_http_url(audio_url, "bgm audio_url")
    haystack = " ".join(
        str(track.get(key) or "")
        for key in ("name", "prompt", "scene_type", "status")
    )
    for key in ("mood_tags", "style_tags", "instrument_tags"):
        value = track.get(key)
        if isinstance(value, list):
            haystack += " " + " ".join(str(item) for item in value)
    haystack_lower = haystack.lower()
    if any(hint in haystack for hint in VOCAL_HINTS if hint.isascii()) or any(
        hint in haystack_lower for hint in VOCAL_HINTS if hint.isascii()
    ) or any(hint in haystack for hint in VOCAL_HINTS if not hint.isascii()):
        instrumental = any(hint in haystack for hint in INSTRUMENTAL_HINTS if not hint.isascii()) or any(
            hint in haystack_lower for hint in INSTRUMENTAL_HINTS if hint.isascii()
        )
        if not instrumental:
            raise ValueError(
                "selected BGM appears to contain vocals; choose an instrumental/no-vocal track so "
                "narration remains the only human voice"
            )
    return payload


def resolve_mix(payload: dict[str, Any], volume: float, fade_in: int, fade_out: int, loop: bool) -> dict[str, Any]:
    override = payload.get("mix")
    if override is not None and not isinstance(override, dict):
        raise ValueError("selection.mix must be an object")
    override = override or {}
    volume_value = override.get("volume", volume)
    loop_value = override.get("loop", loop)
    fade_in_value = override.get("fade_in_frames", fade_in)
    fade_out_value = override.get("fade_out_frames", fade_out)
    if isinstance(volume_value, bool) or not isinstance(volume_value, (int, float)) or not math.isfinite(
        float(volume_value)
    ) or not VOLUME_RANGE[0] <= float(volume_value) <= VOLUME_RANGE[1]:
        raise ValueError(f"volume must be a number within {VOLUME_RANGE}")
    for label, value in (("fade_in_frames", fade_in_value), ("fade_out_frames", fade_out_value)):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_FADE_FRAMES:
            raise ValueError(f"{label} must be an integer between 0 and {MAX_FADE_FRAMES}")
    if not isinstance(loop_value, bool):
        raise ValueError("loop must be a boolean")
    return {
        "volume": round(float(volume_value), 4),
        "loop": loop_value,
        "fadeInFrames": int(fade_in_value),
        "fadeOutFrames": int(fade_out_value),
    }


def safe_output_path(base_dir: Path, bgm_id: str) -> Path:
    safe_id = SAFE_ID_PATTERN.sub("_", bgm_id).strip("_") or "bgm"
    destination = (base_dir / "public" / "bgm" / f"{safe_id}.mp3").resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        destination.relative_to(base_dir.resolve())
    except ValueError as exc:
        raise ValueError("bgm output escapes base directory") from exc
    return destination


def download(url: str, destination: Path, retries: int, timeout: float, min_bytes: int) -> None:
    if destination.is_file() and destination.stat().st_size >= min_bytes:
        return
    part = destination.with_name(destination.name + ".part")
    last_error = "unknown error"
    for attempt in range(1, retries + 2):
        try:
            request = Request(url, headers={"User-Agent": "comic-video/1"})
            with urlopen(request, timeout=timeout) as response, part.open("wb") as handle:
                while chunk := response.read(1024 * 1024):
                    handle.write(chunk)
            if part.stat().st_size < min_bytes:
                raise RuntimeError(f"downloaded only {part.stat().st_size} bytes")
            part.replace(destination)
            return
        except (HTTPError, URLError, OSError, RuntimeError) as error:
            last_error = str(error)
            part.unlink(missing_ok=True)
            if attempt <= retries:
                time.sleep(min(2 ** (attempt - 1), 8))
    raise RuntimeError(f"bgm download failed after retries: {last_error}")


def inspect_music(path: Path) -> dict[str, Any]:
    ffprobe, ffmpeg = shutil.which("ffprobe"), shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        raise ValueError("ffmpeg and ffprobe are required")
    probe = subprocess.run(
        [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(probe.stdout)
    stream = next((item for item in data.get("streams", []) if item.get("codec_type") == "audio"), None)
    if stream is None:
        raise ValueError("downloaded BGM has no audio stream")
    duration = float(stream.get("duration") or data.get("format", {}).get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("bgm duration must be finite and positive")
    completed = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostdin", "-v", "info", "-xerror", "-i", str(path),
         "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, timeout=600,
    )
    if completed.returncode:
        raise ValueError("bgm full decode failed: " + completed.stderr[-1200:])

    def value(name: str) -> float | None:
        matches = re.findall(rf"{name}:\s*(-?[\d.]+|inf|-inf)\s*dB", completed.stderr)
        return float(matches[-1]) if matches else None

    mean, peak = value("mean_volume"), value("max_volume")
    if mean is None or peak is None:
        raise ValueError("bgm level statistics unavailable")
    if peak < -60:
        raise ValueError("bgm is effectively silent")
    return {
        "decode_ok": True,
        "duration_seconds": round(duration, 6),
        "mean_db": mean,
        "peak_db": peak,
        "codec": stream.get("codec_name"),
        "sample_rate": int(stream.get("sample_rate", 0)) or None,
        "channels": stream.get("channels"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", required=True, type=Path)
    parser.add_argument("--base-dir", default=Path.cwd(), type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--volume", type=float, default=DEFAULT_VOLUME)
    parser.add_argument("--fade-in-frames", type=int, default=DEFAULT_FADE_IN_FRAMES)
    parser.add_argument("--fade-out-frames", type=int, default=DEFAULT_FADE_OUT_FRAMES)
    parser.add_argument("--no-loop", action="store_true")
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--min-bytes", type=int, default=1024)
    args = parser.parse_args()
    try:
        payload = load_selection(args.selection)
        track = payload["tracks"][0]
        mix = resolve_mix(payload, args.volume, args.fade_in_frames, args.fade_out_frames, not args.no_loop)
        base_dir = args.base_dir.resolve()
        destination = safe_output_path(base_dir, str(track["bgm_id"]))
        download(str(track["audio_url"]), destination, args.retries, args.timeout, args.min_bytes)
        quality = inspect_music(destination)
        warnings: list[str] = []
        status = str(track.get("status") or "").strip()
        requires_acceptance = bool(status and status != "可用")
        if requires_acceptance:
            warnings.append(f"bgm catalog status is '{status}', not '可用'; keep the manual listening acceptance record")
        if quality["peak_db"] >= -0.1:
            warnings.append("bgm source near full-scale peak; low mix volume still requires a final clipping review")
        relative_src = "public/" + destination.relative_to(base_dir / "public").as_posix()
        asset = {
            "schema": ASSET_SCHEMA,
            "bgm": {
                "bgmId": str(track["bgm_id"]),
                "name": str(track["name"]),
                "src": relative_src,
                "sourceAudioUrl": str(track["audio_url"]),
                "catalogStatus": status or None,
                "sceneType": track.get("scene_type"),
                "moodTags": track.get("mood_tags"),
                "styleTags": track.get("style_tags"),
                "instrumentTags": track.get("instrument_tags"),
            },
            "mix": mix,
            "quality": quality,
            "warnings": warnings,
            "requires_manual_acceptance": requires_acceptance,
            "manual_listening_required": True,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(asset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "output": str(args.output.resolve()), "asset": asset}, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError, subprocess.SubprocessError, RuntimeError) as exc:
        return fail(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
