#!/usr/bin/env python3
"""Check full decode, timeline frames, black intervals and audio coverage; static holds are expected."""
from __future__ import annotations
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from audio_quality import inspect_audio


def parse_rate(value: str) -> float:
    return float(Fraction(value))


def inspect_video(path: Path, props: dict | None = None, width: int = 1920, height: int = 1080, fps: float = 30, allow_no_audio: bool = False) -> dict:
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise ValueError("ffmpeg and ffprobe required")
    data = json.loads(subprocess.run([ffprobe, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, text=True, check=True, timeout=600).stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video:
        raise ValueError("missing video stream")
    errors, warnings = [], []
    actual_fps = parse_rate(video.get("avg_frame_rate", "0/1"))
    frames = int(video.get("nb_read_frames") or video.get("nb_frames") or 0)
    duration = float(video.get("duration") or data.get("format", {}).get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        errors.append("video duration must be positive and finite")
    if (video.get("width"),video.get("height")) != (width,height):
        errors.append("resolution mismatch")
    if abs(actual_fps-fps) > 0.05:
        errors.append("frame rate mismatch")
    if not audio and not allow_no_audio:
        errors.append("missing required audio stream")
    if props:
        if props.get("schema") != "HISTORY_COMIC_REMOTION_PROPS":
            errors.append("invalid props schema")
        composition = props.get("composition", {})
        expected_frames = composition.get("durationInFrames")
        if not isinstance(expected_frames, int) or expected_frames <= 0 or composition.get("fps") != fps:
            errors.append("invalid expected timeline")
        elif abs(frames-expected_frames) > 2 or abs(duration-expected_frames/fps) > 2/fps:
            errors.append("video frame count/duration differs from final timeline")
        cursor = 0
        for shot in props.get("shots", []):
            if shot.get("from") != cursor:
                errors.append("props timeline has a gap/overlap")
            cursor += shot.get("durationInFrames", 0)
        if cursor != expected_frames:
            errors.append("props shots do not cover composition")
    else:
        warnings.append("no props supplied: timeline and planned audio coverage not checked")
    completed = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-v", "info", "-xerror", "-i", str(path), "-map", "0:v:0", "-vf", "blackdetect=d=0.033:pix_th=0.05:pic_th=0.98,freezedetect=n=-60dB:d=0.5", "-an", "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    if completed.returncode:
        errors.append("full video decode failed: " + completed.stderr[-1200:])
    black = [{"start":float(a),"end":float(b),"duration":float(c)} for a,b,c in re.findall(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)",completed.stderr)]
    if black:
        errors.append("near-black interval detected; review source/timeline before delivery")
    freezes = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", completed.stderr)]
    if freezes:
        warnings.append("still-frame intervals detected; expected for comic stills, not an automatic freeze failure")
    audio_report = inspect_audio(path) if audio else None
    if audio_report:
        errors += audio_report["errors"]
        warnings += audio_report["warnings"]
        audio_end = float(audio.get("start_time") or 0)+audio_report["duration_seconds"]
        required_end = 0.0
        if props:
            for shot in props["shots"]:
                for segment in shot.get("spokenSegments", []):
                    length = segment.get("durationInFrames")
                    if not isinstance(length, int) or length <= 0:
                        errors.append("spoken segment lacks final audio timing")
                        continue
                    required_end = max(required_end,(shot["from"]+segment.get("startFrameOffset",0)+length)/fps)
            if audio_end + 2/fps < required_end:
                errors.append("audio stream ends before the last planned narration segment")
            # Silent ending shots may legitimately have no encoded audio, so do not require full-video coverage.
        if audio_end > duration + 0.15:
            warnings.append("audio stream extends beyond video; inspect encoder padding/timeline")
    return {"valid": not errors, "path": str(path.resolve()), "width": video.get("width"), "height": video.get("height"), "fps": actual_fps, "frames": frames, "duration_seconds": duration, "black_intervals": black, "static_interval_starts": freezes, "audio_quality": audio_report, "errors": errors, "warnings": warnings, "manual_checks_remaining": ["wrong artwork or visual corruption despite successful decoding", "all narration words/pronunciation", "per-shot audiovisual alignment and expected transitions"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--props", type=Path)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=float, default=30)
    parser.add_argument("--allow-no-audio", action="store_true")
    parser.add_argument("--no-audio-reason")
    args = parser.parse_args()
    if args.allow_no_audio and not (args.no_audio_reason or "").strip():
        parser.error("debug silent render requires --no-audio-reason")
    try:
        props = json.loads(args.props.read_text()) if args.props else None
        result = inspect_video(args.video, props, args.width, args.height, args.fps, args.allow_no_audio)
        result["audio_exemption_reason"] = args.no_audio_reason
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result = {"valid": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["valid"] else 1

if __name__ == "__main__":
    sys.exit(main())
