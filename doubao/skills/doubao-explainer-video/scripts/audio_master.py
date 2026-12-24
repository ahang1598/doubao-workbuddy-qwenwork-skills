#!/usr/bin/env python3
"""Two-pass loudness mastering of a local video, preserving its video stream."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def executable(name):
    result = shutil.which(os.environ.get(name.upper() + "_PATH", name))
    if not result:
        raise ValueError(f"MISSING_DEPENDENCY: {name}")
    return result


def run(args):
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        # Do not echo media metadata or tool stderr into shared reports.
        raise ValueError("AUDIO_MASTER_FAILED: media command failed")
    return result


def measure(file, target=-14.0, peak=-1.5):
    result = run([executable("ffmpeg"), "-hide_banner", "-nostdin", "-i", str(file),
                  "-vn", "-af", f"loudnorm=I={target}:TP={peak}:LRA=11:print_format=json",
                  "-f", "null", "-"])
    blocks = re.findall(r'\{\s*"input_i"[\s\S]*?\}', result.stderr)
    if not blocks:
        raise ValueError("AUDIO_MEASUREMENT_FAILED: no loudness measurement")
    measured = json.loads(blocks[-1])
    for key in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset"):
        measured[key] = float(measured[key])
        if not math.isfinite(measured[key]):
            raise ValueError("AUDIO_UNMEASURABLE: silent or too-short audio cannot pass loudness validation")
    return measured


def master(file, output=None, target=-14.0, peak=-1.5):
    """Normalize before publication; an existing output survives all failures."""
    file = Path(file).resolve()
    output = Path(output).resolve() if output else file
    if not -24 <= target <= -12 or not -3 <= peak <= -1:
        raise ValueError("INVALID_AUDIO_TARGET: use -24..-12 LUFS and -3..-1 dBTP")
    before = measure(file, target, peak)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".audio-master-", dir=output.parent) as tmp:
        fresh = Path(tmp) / "mastered.mp4"
        settings = (
            f"loudnorm=I={target}:TP={peak}:LRA=11"
            f":measured_I={before['input_i']}:measured_TP={before['input_tp']}"
            f":measured_LRA={before['input_lra']}:measured_thresh={before['input_thresh']}"
            f":offset={before['target_offset']}:linear=true"
        )
        run([executable("ffmpeg"), "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
             "-i", str(file), "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy",
             "-af", settings, "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
             "-movflags", "+faststart", str(fresh)])
        after = measure(fresh, target, peak)
        if abs(after["input_i"] - target) > 1 or after["input_tp"] > -1:
            raise ValueError("AUDIO_MASTER_OUT_OF_RANGE: encoded loudness or true peak failed")
        os.replace(fresh, output)
    return {"method": "two-pass-loudnorm-and-encoded-output-measurement",
            "targetLUFS": target, "peakLimitDBTP": -1,
            "inputLUFS": before["input_i"], "outputLUFS": after["input_i"],
            "outputDBTP": after["input_tp"], "verified": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--target", type=float, default=-14)
    parser.add_argument("--peak", type=float, default=-1.5)
    args = parser.parse_args()
    try:
        print(json.dumps(master(args.file, args.output, args.target, args.peak)))
        return 0
    except (ValueError, OSError) as error:
        print(str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
