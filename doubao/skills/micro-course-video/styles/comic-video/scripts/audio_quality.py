#!/usr/bin/env python3
"""Decode and measure audio; heuristics never certify pronunciation/noise or intact words."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys


def inspect_audio(path: Path, text: str = "") -> dict:
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise ValueError("ffmpeg and ffprobe are required")
    probe = subprocess.run([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)], capture_output=True, text=True, check=True)
    data = json.loads(probe.stdout)
    stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not stream:
        raise ValueError(f"no audio stream: {path}")
    duration = float(stream.get("duration") or data.get("format", {}).get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("audio duration must be finite and positive")
    completed = subprocess.run([ffmpeg, "-hide_banner", "-nostdin", "-v", "info", "-xerror", "-i", str(path), "-map", "0:a:0", "-af", "volumedetect,silencedetect=noise=-45dB:d=0.6", "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    errors, warnings = [], []
    if completed.returncode:
        errors.append("full audio decode failed: " + completed.stderr[-1200:])
    def value(name: str) -> float | None:
        matches = re.findall(rf"{name}:\s*(-?[\d.]+|inf|-inf)\s*dB", completed.stderr)
        return float(matches[-1]) if matches else None
    mean, peak = value("mean_volume"), value("max_volume")
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", completed.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", completed.stderr)]
    silences = [{"start": s, "end": next((e for e in ends if e >= s), duration)} for s in starts]
    if mean is None or peak is None:
        errors.append("audio level statistics unavailable")
    elif peak < -60 or any(s["start"] < 0.05 and s["end"] >= duration - 0.05 for s in silences):
        errors.append("audio is effectively silent")
    else:
        if peak >= -0.1:
            warnings.append("near full-scale peak: inspect for clipping; not proof of clipping")
        if mean < -35:
            warnings.append("quiet audio: listen and confirm intelligibility")
    internal = [s for s in silences if s["start"] > 0.15 and s["end"] < duration-0.15]
    if internal:
        warnings.append("long internal silence detected; inspect pacing/missing words")
    chars = len(re.findall(r"[\u3400-\u9fffA-Za-z0-9]", text))
    speed = round(chars/duration, 3) if chars else None
    if speed and not 1 <= speed <= 8:
        warnings.append("unusual text/duration ratio; listen for truncation or unnatural pacing")
    return {"valid": not errors, "duration_seconds": duration, "mean_db": mean if mean is not None and math.isfinite(mean) else None, "peak_db": peak if peak is not None and math.isfinite(peak) else None, "silences": silences, "characters_per_second": speed, "errors": errors, "warnings": warnings, "manual_listening_required": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--text", default="")
    args = parser.parse_args()
    try:
        result = inspect_audio(args.audio, args.text)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result = {"valid": False, "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["valid"] else 1

if __name__ == "__main__":
    sys.exit(main())
