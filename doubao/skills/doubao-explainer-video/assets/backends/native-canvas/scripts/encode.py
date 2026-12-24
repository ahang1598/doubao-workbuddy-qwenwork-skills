#!/usr/bin/env python3
"""Encode a Canvas PNG sequence with PyAV; publish only after ffprobe checks."""

import argparse
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from render_quality import read_render_profile, validate_render_quality, protect_final_from_preview, verify_source_frames


ROOT = Path(__file__).resolve().parents[1]


def dependencies():
    try:
        import av
    except ImportError as error:
        raise RuntimeError("PYAV_UNAVAILABLE: install this route's requirements.txt in the Python selected by PYTHON, or use --frames-only") from error
    if av.__version__ != "13.1.0":
        raise RuntimeError(f"PYAV_VERSION_MISMATCH: expected 13.1.0, found {av.__version__}")
    ffprobe = shutil.which(os.environ.get("FFPROBE_PATH", "ffprobe"))
    if not ffprobe:
        raise RuntimeError("FFPROBE_REQUIRED: install FFmpeg/set FFPROBE_PATH for real output verification, or use --frames-only")
    try:
        av.codec.Codec("libx264", "w")
    except Exception as error:
        raise RuntimeError("H264_ENCODER_UNAVAILABLE: this PyAV/FFmpeg build lacks libx264") from error
    return av, ffprobe


def load_manifest(file):
    data = json.loads(Path(file).read_text(encoding="utf-8"))
    for key in ("width", "height", "fps", "frames"):
        if type(data.get(key)) is not int or data[key] <= 0:
            raise ValueError(f"INVALID_MANIFEST: {key} must be a positive integer")
    if data["width"] % 2 or data["height"] % 2:
        raise ValueError("INVALID_MANIFEST: dimensions must be even for yuv420p")
    if data.get("schemaVersion") != 1 or data.get("pattern") != "frame-%06d.png" or data.get("startNumber") != 0:
        raise ValueError("INVALID_MANIFEST: expected schemaVersion=1, frame-%06d.png, startNumber=0")
    return data


def probe_video(file, expected, ffprobe):
    result = subprocess.run([ffprobe, "-v", "error", "-count_frames", "-show_entries",
                             "stream=codec_type,width,height,avg_frame_rate,nb_read_frames:format=duration",
                             "-of", "json", str(file)], capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"FFPROBE_FAILED: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    videos = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    if len(videos) != 1:
        raise RuntimeError("MEDIA_VERIFICATION_FAILED: expected exactly one video stream")
    stream = videos[0]
    try:
        fps = Fraction(stream["avg_frame_rate"])
        frames = int(stream["nb_read_frames"])
        duration = float(data["format"]["duration"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        raise RuntimeError("MEDIA_VERIFICATION_FAILED: ffprobe did not return usable actual frame count/rate/duration") from error
    actual = {"width": stream["width"], "height": stream["height"], "fps": float(fps),
              "frames": frames, "durationSec": duration,
              "audioStreams": sum(s.get("codec_type") == "audio" for s in data.get("streams", []))}
    if (actual["width"] != expected["width"] or actual["height"] != expected["height"]
            or fps != expected["fps"] or frames != expected["frames"]
            or actual["audioStreams"] != 0 or not math.isfinite(duration) or duration <= 0):
        raise RuntimeError(f"MEDIA_VERIFICATION_FAILED: expected silent video {expected}; actual {actual}")
    return actual


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check selected Python/PyAV/libx264/ffprobe only")
    args = parser.parse_args()
    profile = read_render_profile(ROOT)
    quality = validate_render_quality(json.loads((ROOT / "video-config.json").read_text(encoding="utf-8")), profile)
    protect_final_from_preview(ROOT, profile)
    av, ffprobe = dependencies()
    if args.check:
        print("PyAV 13.1.0, libx264 and ffprobe are available.")
        return
    frames_dir = ROOT / "out/frames"
    manifest = load_manifest(frames_dir / "frames-manifest.json")
    expected = {key: manifest[key] for key in ("width", "height", "fps", "frames")}
    config = json.loads((ROOT / "video-config.json").read_text(encoding="utf-8"))
    if config != expected:
        raise RuntimeError("STALE_FRAMES: video-config.json changed; regenerate the PNG sequence first")
    if manifest.get("renderProfile") != quality:
        raise RuntimeError("STALE_FRAMES: render-profile.json changed or frame quality provenance is missing; regenerate frames")
    files = [frames_dir / (manifest["pattern"] % index) for index in range(expected["frames"])]
    if any(not file.is_file() or file.stat().st_size == 0 for file in files):
        raise RuntimeError("MISSING_FRAME: regenerate the complete PNG sequence")
    verify_source_frames(files, expected)
    out = ROOT / "out"
    with tempfile.TemporaryDirectory(prefix=".encode-", dir=out) as temporary:
        target = Path(temporary) / "video.mp4"
        with av.open(str(target), "w", format="mp4") as container:
            stream = container.add_stream("libx264", rate=Fraction(expected["fps"], 1))
            stream.width = expected["width"]
            stream.height = expected["height"]
            stream.pix_fmt = "yuv420p"
            stream.options = {"crf": "18", "preset": "medium"}
            stream.codec_context.time_base = Fraction(1, expected["fps"])
            for index, file in enumerate(files):
                with av.open(str(file)) as image:
                    frame = next(image.decode(video=0), None)
                    if frame is None or frame.width != expected["width"] or frame.height != expected["height"]:
                        raise RuntimeError(f"INVALID_FRAME: {file.name} is undecodable or has incorrect dimensions")
                    frame = frame.reformat(format="yuv420p")
                    frame.pts = index
                    frame.time_base = Fraction(1, expected["fps"])
                    for packet in stream.encode(frame):
                        container.mux(packet)
            for packet in stream.encode():
                container.mux(packet)
        actual = probe_video(target, expected, ffprobe)
        os.replace(target, out / "video.mp4")
    receipt = {"schemaVersion": 1, "backend": "native-canvas", "status": "complete",
               "output": "out/video.mp4", "expected": expected, "actual": actual,
               "metadataVerified": True, "validationMethod": "ffprobe -count_frames", "audioMode": "silent"}
    receipt.update(renderProfile=quality, resolutionReady=quality["resolutionReady"], deliveryReady=False,
                   artifactRole="visual-only", deliveryStage="intermediate", renderSucceeded=True, sourceFrameSizeVerified=True,
                   encoding={"codec": "h264", "crf": 18, "sourceFormat": "png", "upscaled": False})
    (out / "render-result.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    try:
        run()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
