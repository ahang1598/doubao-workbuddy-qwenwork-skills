#!/usr/bin/env python3
"""Prepare a small, auditable set of stills from a LOCAL video. No downloads."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import uuid

TOOL_ID = "code-video-reference-inspection"
MAX_STILLS = 24
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_END = b"\x00\x00\x00\x00IEND\xaeB\x60\x82"


class ReferenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ReferenceError(message)


def local_path(value, label):
    raw = os.fspath(value)
    require(bool(raw) and "\x00" not in raw, f"INVALID_{label}: provide a local filesystem path")
    is_drive = bool(re.match(r"^[A-Za-z]:[\\/]", raw))
    require(is_drive or not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", raw),
            f"REMOTE_{label}_REJECTED: URL/protocol inputs are not supported")
    return Path(raw).expanduser().absolute()


def input_file(value):
    file = local_path(value, "INPUT").resolve()
    require(file.is_file(), "INPUT_NOT_FILE: input must be an existing local regular file")
    require(file.stat().st_size > 0, "EMPTY_INPUT: the video file is empty")
    return file


def file_hash(file):
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def executable(name):
    configured = os.environ.get(f"{name.upper()}_PATH")
    if configured:
        candidate = Path(configured).expanduser()
        require(candidate.is_absolute(), f"INVALID_{name.upper()}_PATH: use an absolute executable path")
    else:
        found = shutil.which(name)
        require(found, f"{name.upper()}_NOT_FOUND: set {name.upper()}_PATH or put {name} on PATH")
        candidate = Path(found)
    require(candidate.is_file() and os.access(candidate, os.X_OK), f"{name.upper()}_NOT_EXECUTABLE: {candidate}")
    return candidate.resolve()


def run_command(arguments, timeout=180):
    # Explicit argv; no shell expansion, cookies, network fetches or user filters.
    try:
        result = subprocess.run([str(item) for item in arguments], capture_output=True,
                                text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReferenceError(f"MEDIA_TOOL_FAILED: {arguments[0]}: {error}") from error
    if result.returncode != 0:
        raise ReferenceError(f"MEDIA_TOOL_FAILED: {Path(arguments[0]).name} exited {result.returncode}: {result.stderr[-5000:].strip()}")
    return result.stdout


def finite_number(value, positive=False):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or (positive and number <= 0):
        return None
    return number


def frame_rate(value):
    try:
        ratio = Fraction(str(value))
        numeric = float(ratio)
        if ratio <= 0 or not math.isfinite(numeric):
            return None
        return {"numerator": ratio.numerator, "denominator": ratio.denominator, "value": numeric}
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None


def parse_metadata(raw):
    require(isinstance(raw, dict) and isinstance(raw.get("streams"), list), "INVALID_PROBE_JSON: missing streams")
    videos = [item for item in raw["streams"] if item.get("codec_type") == "video"
              and not item.get("disposition", {}).get("attached_pic")]
    require(videos, "NO_VIDEO_STREAM: input has no playable video stream")
    stream = videos[0]
    width, height, index = stream.get("width"), stream.get("height"), stream.get("index")
    require(isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0,
            "INVALID_VIDEO_SIZE: ffprobe did not return positive video dimensions")
    require(isinstance(index, int) and index >= 0, "INVALID_STREAM_INDEX")
    container = raw.get("format", {})
    stream_duration = finite_number(stream.get("duration"), positive=True)
    format_duration = finite_number(container.get("duration"), positive=True)
    duration = stream_duration or format_duration
    count = stream.get("nb_frames")
    count = int(count) if re.fullmatch(r"[1-9]\d*", str(count)) else None
    container_start = finite_number(container.get("start_time")) or 0.0
    video_start = finite_number(stream.get("start_time"))
    if video_start is None:
        video_start = container_start
    rotations = [item.get("rotation") for item in stream.get("side_data_list", []) if "rotation" in item]
    rotation = finite_number(rotations[0] if rotations else stream.get("tags", {}).get("rotate"))
    audio = [{"index": item.get("index"), "codec": item.get("codec_name"), "channels": item.get("channels"),
              "sampleRate": item.get("sample_rate")} for item in raw["streams"] if item.get("codec_type") == "audio"]
    return {"format": container.get("format_name"), "containerDurationSec": format_duration,
            "video": {"streamIndex": index, "codec": stream.get("codec_name"), "width": width, "height": height,
                      "durationSec": duration, "durationBasis": "video-stream" if stream_duration else "container-fallback" if format_duration else "unavailable",
                      "startTimeSec": video_start, "containerStartTimeSec": container_start,
                      "frameCountMetadata": count, "averageFrameRate": frame_rate(stream.get("avg_frame_rate")),
                      "nominalFrameRate": frame_rate(stream.get("r_frame_rate")), "constantFrameRateVerified": False,
                      "pixelFormat": stream.get("pix_fmt"), "sampleAspectRatio": stream.get("sample_aspect_ratio"),
                      "displayAspectRatio": stream.get("display_aspect_ratio"), "rotationDeg": rotation,
                      "colorSpace": stream.get("color_space"), "colorTransfer": stream.get("color_transfer"),
                      "colorPrimaries": stream.get("color_primaries")},
            "audioStreams": audio, "audioStreamsPresent": bool(audio)}


def probe_video(file, ffprobe):
    text = run_command([ffprobe, "-v", "error", "-protocol_whitelist", "file,pipe",
                        "-show_streams", "-show_format", "-of", "json", "-i", file])
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as error:
        raise ReferenceError("INVALID_PROBE_JSON: ffprobe returned invalid JSON") from error
    return parse_metadata(raw)


def parse_values(value, mode):
    pieces = value.split(",") if isinstance(value, str) else list(value)
    require(0 < len(pieces) <= MAX_STILLS, f"INVALID_SELECTION: request 1 to {MAX_STILLS} positions")
    result = []
    for piece in pieces:
        token = str(piece).strip()
        if mode == "frame-index":
            require(re.fullmatch(r"0|[1-9]\d*", token), "INVALID_FRAME_INDEX: use nonnegative integer frame indices")
            number = int(token)
            require(number <= 10_000_000, "INVALID_FRAME_INDEX: index is too large for a reference sheet")
        else:
            number = finite_number(token)
            require(number is not None and number >= 0, "INVALID_TIMESTAMP: times must be finite nonnegative seconds")
        result.append(number)
    return sorted(set(result))


def make_selection(metadata, times=None, frames=None):
    require(times is None or frames is None, "INVALID_SELECTION: use --times or --frames, not both")
    video = metadata["video"]
    if frames is not None:
        values = parse_values(frames, "frame-index")
        if video["frameCountMetadata"] is not None:
            require(values[-1] < video["frameCountMetadata"], "FRAME_OUT_OF_RANGE: frame index must be below metadata frame count")
        return {"mode": "frame-index", "defaultSampling": False, "requestedFrameIndices": values}
    duration = video["durationSec"]
    require(duration is not None, "DURATION_UNAVAILABLE: timestamps need a measured duration; use explicit decoded frame indices instead")
    if times is not None:
        values = parse_values(times, "timestamp")
        require(values[-1] < duration, "TIME_OUT_OF_RANGE: timestamps must be inside [0, video duration)")
        return {"mode": "timestamp", "defaultSampling": False, "requestedTimesSec": values}
    count = 6 if duration <= 3 else 7 if duration <= 30 else 8
    if video["frameCountMetadata"] is not None:
        count = min(count, video["frameCountMetadata"])
    rate = video["averageFrameRate"] or video["nominalFrameRate"]
    interval = 1 / rate["value"] if rate else 0.04
    margin = min(duration / 2, max(interval, min(0.12, duration * 0.02)))
    end = max(0, duration - margin)
    values = [0.0] if count == 1 else [round(end * i / (count - 1), 9) for i in range(count)]
    return {"mode": "timestamp", "defaultSampling": True, "requestedTimesSec": sorted(set(values)),
            "samplingMethod": "Duration-adaptive count, evenly spaced overview; not shot-boundary detection"}


def validate_output(output, source, overwrite):
    require(not output.is_symlink(), "UNSAFE_OUTPUT: output directory cannot be a symlink")
    target = output.resolve()
    require(target != source and target not in source.parents, "UNSAFE_OUTPUT: output cannot contain the original video")
    if not output.exists():
        return
    require(output.is_dir(), "OUTPUT_NOT_DIRECTORY")
    entries = list(output.iterdir())
    if not entries:
        return
    require(overwrite, "OUTPUT_EXISTS: choose a fresh output directory or explicitly use --overwrite")
    evidence = output / "reference-evidence.json"
    require(evidence.is_file() and not evidence.is_symlink(), "UNOWNED_OUTPUT: --overwrite only replaces this tool's own output")
    try:
        prior = json.loads(evidence.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ReferenceError("UNOWNED_OUTPUT: prior evidence is unreadable") from error
    require(prior.get("tool") == TOOL_ID and prior.get("schemaVersion") == 1, "UNOWNED_OUTPUT: prior evidence has another producer/schema")
    require(isinstance(prior.get("stills"), list), "UNOWNED_OUTPUT: prior still list is invalid")
    allowed = {"reference-evidence.json", "contact-sheet.png", "contact-sheet.html"}
    for still in prior["stills"]:
        name = still.get("file") if isinstance(still, dict) else None
        require(isinstance(name, str) and re.fullmatch(r"still-\d{3}\.png", name), "UNOWNED_OUTPUT: invalid prior artifact path")
        allowed.add(name)
    require(all(item.is_file() and not item.is_symlink() and item.name in allowed for item in entries),
            "UNOWNED_OUTPUT: output contains unrelated files or links; they will not be deleted")


def png_info(file):
    require(file.is_file() and not file.is_symlink(), f"MISSING_STILL: {file.name}; seek/frame may be beyond available decoded video")
    data = file.read_bytes()
    require(len(data) >= 45 and data.startswith(PNG_SIGNATURE) and data[12:16] == b"IHDR" and data.endswith(PNG_END),
            f"INVALID_PNG: {file.name} is incomplete or not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    require(width > 0 and height > 0, "INVALID_PNG_SIZE")
    return {"width": width, "height": height, "byteLength": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def extract_stills(source, stage, output, metadata, selection, ffmpeg):
    video = metadata["video"]
    base = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-protocol_whitelist", "file,pipe"]
    map_args = ["-map", f"0:{video['streamIndex']}", "-an", "-sn", "-dn"]
    display_filter = "scale=iw*sar:ih,setsar=1,format=rgb24"
    stills = []
    if selection["mode"] == "frame-index":
        indices = selection["requestedFrameIndices"]
        expression = "+".join(f"eq(n\\,{index})" for index in indices)
        run_command(base + ["-i", source] + map_args + ["-vf", f"select={expression},{display_filter}",
                    "-vsync", "0", "-frames:v", str(len(indices)), "-threads", "1", "-start_number", "1", stage / "still-%03d.png"])
        for ordinal, index in enumerate(indices, 1):
            name = f"still-{ordinal:03d}.png"
            stills.append({"ordinal": ordinal, "file": name, "path": str(output / name), "frameIndex": index,
                           "selection": "Exact zero-based decoded display-order frame index", "timestampVerified": False,
                           **png_info(stage / name)})
    else:
        rate = video["averageFrameRate"] or video["nominalFrameRate"]
        interval = 1 / rate["value"] if rate else 0.04
        for ordinal, requested in enumerate(selection["requestedTimesSec"], 1):
            # Seek near the requested display time, with nominal half-frame preroll
            # and a tail clamp. No claim is made that the returned PTS was measured.
            seek_relative = max(0, min(requested - interval / 2, max(0, video["durationSec"] - interval)))
            seek_absolute = video["startTimeSec"] + seek_relative
            name = f"still-{ordinal:03d}.png"
            run_command(base + ["-seek_timestamp", "1", "-ss", f"{seek_absolute:.9f}", "-i", source] + map_args +
                        ["-vf", display_filter, "-frames:v", "1", "-threads", "1", stage / name])
            stills.append({"ordinal": ordinal, "file": name, "path": str(output / name), "requestedTimeSec": requested,
                           "seekTimeSec": seek_relative, "seekAbsoluteTimestampSec": seek_absolute,
                           "selection": "Approximate timestamp seek, relative to video-stream start", "timestampVerified": False,
                           **png_info(stage / name)})
            print(f"Extracted still {ordinal}/{len(selection['requestedTimesSec'])}", file=sys.stderr, flush=True)
    return stills


def contact_sheet(stage, output, stills, ffmpeg):
    aspect = stills[0]["width"] / stills[0]["height"]
    cell_width, cell_height = (384, 216) if aspect >= 1.2 else (240, 384) if aspect <= 0.8 else (320, 320)
    count = len(stills); columns = 3 if count >= 5 else 2 if count >= 2 else 1; rows = math.ceil(count / columns)
    filter_text = f"scale={cell_width}:{cell_height}:force_original_aspect_ratio=decrease,pad={cell_width}:{cell_height}:(ow-iw)/2:(oh-ih)/2:color=0x17191f,setsar=1,tile={columns}x{rows}:nb_frames={count}:padding=8:margin=8"
    file = "contact-sheet.png"
    run_command([ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-protocol_whitelist", "file,pipe",
                 "-framerate", "1", "-start_number", "1", "-i", stage / "still-%03d.png", "-vf", filter_text,
                 "-frames:v", "1", "-threads", "1", stage / file])
    return {"file": file, "path": str(output / file), "columns": columns, "rows": rows,
            "ordering": "Left to right, then top to bottom; ordinal/timing legend is in contact-sheet.html", **png_info(stage / file)}


def write_html(stage, stills):
    figures = []
    for still in stills:
        label = f"decoded frame {still['frameIndex']}" if "frameIndex" in still else f"requested ≈ {still['requestedTimeSec']:.3f} s"
        figures.append(f'<figure><img src="{html.escape(still["file"], quote=True)}" alt="Still {still["ordinal"]}"><figcaption>{still["ordinal"]:02d} · {html.escape(label)}</figcaption></figure>')
    document = '<!doctype html><html><head><meta charset="utf-8"><title>Local reference stills</title><style>body{font-family:system-ui,sans-serif;margin:24px;background:#17191f;color:#eee}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}figure{margin:0}img{width:100%;height:240px;object-fit:contain;background:#000}figcaption{padding:8px 0;color:#bbb}</style></head><body><h1>Local reference stills</h1><p>Prepared images, not a full-video or audio review. Timestamp labels are requested approximate positions, not verified frame PTS.</p><div class="grid">' + ''.join(figures) + '</div></body></html>'
    (stage / "contact-sheet.html").write_text(document, encoding="utf-8")


def commit_output(stage, output, source, overwrite):
    validate_output(output, source, overwrite)
    if not output.exists():
        stage.rename(output); return
    if not any(output.iterdir()):
        output.rmdir(); stage.rename(output); return
    backup = output.with_name(f".{output.name}.previous-{uuid.uuid4().hex}")
    output.rename(backup)
    try:
        stage.rename(output)
    except OSError:
        backup.rename(output); raise
    shutil.rmtree(backup)


def inspect_reference(input_value, output_value, *, times=None, frames=None, overwrite=False):
    source = input_file(input_value)
    output = local_path(output_value, "OUTPUT")
    validate_output(output, source, overwrite)
    output = output.resolve()
    ffprobe, ffmpeg = executable("ffprobe"), executable("ffmpeg")
    source_hash = file_hash(source)
    metadata = probe_video(source, ffprobe)
    selection = make_selection(metadata, times, frames)
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f".{output.name}.prepare-", dir=output.parent))
    try:
        stills = extract_stills(source, stage, output, metadata, selection, ffmpeg)
        sheet = contact_sheet(stage, output, stills, ffmpeg); write_html(stage, stills)
        require(file_hash(source) == source_hash, "SOURCE_CHANGED: original video changed during preparation; no new result will be committed")
        limits = ["No whole-video viewing, auditory listening, transcription or visual-quality scoring was performed.",
                  "Metadata and sparse stills cannot prove continuous motion, synchronization, collisions, authorship or production software.",
                  "Timestamp mode records requested/seek positions; decoded frame PTS and constant frame rate are not verified.",
                  "Frame-index mode selects decoded display-order indices; converting those indices to exact seconds requires verified timing.",
                  "FFmpeg display autorotation and square-pixel RGB conversion are applied; no HDR tone-mapping or color-managed viewing is validated."]
        if metadata["video"].get("colorTransfer") in {"smpte2084", "arib-std-b67"}:
            limits.append("HDR transfer detected: these RGB stills may differ from correctly tone-mapped playback.")
        evidence = {"schemaVersion": 1, "tool": TOOL_ID, "runId": str(uuid.uuid4()),
                    "createdAt": datetime.now(timezone.utc).isoformat(),
                    "source": {"path": str(source), "sha256": source_hash, "byteLength": source.stat().st_size},
                    "metadata": metadata, "request": selection, "stills": stills,
                    "artifacts": {"contactSheet": sheet, "htmlIndex": {"file": "contact-sheet.html", "path": str(output / "contact-sheet.html")},
                                  "evidence": str(output / "reference-evidence.json")},
                    "tools": {"ffprobe": str(ffprobe), "ffmpeg": str(ffmpeg)},
                    "verification": {"metadataProbe": "passed", "pngHeadersAndEndMarkers": "passed", "sourceHashUnchanged": True,
                                     "wholeVideoViewed": False, "audioListened": False, "visualQualityAssessed": False, "limits": limits}}
        (stage / "reference-evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        commit_output(stage, output, source, overwrite)
        return evidence
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Existing local video file; URLs are rejected")
    parser.add_argument("--output", required=True, help="Fresh/empty result directory outside the original video")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--times", help="Comma-separated finite seconds relative to video-stream start; at most 24")
    selection.add_argument("--frames", help="Comma-separated zero-based decoded frame indices; at most 24")
    parser.add_argument("--overwrite", action="store_true", help="Replace only a previous output owned by this tool")
    args = parser.parse_args(argv)
    try:
        result = inspect_reference(args.input, args.output, times=args.times, frames=args.frames, overwrite=args.overwrite)
    except (ReferenceError, OSError) as error:
        print(f"REFERENCE_INSPECTION_FAILED: {error}", file=sys.stderr); return 1
    print(json.dumps({"output": str(Path(args.output).expanduser().resolve()), "mode": result["request"]["mode"],
                      "stillCount": len(result["stills"]), "sourceSha256": result["source"]["sha256"],
                      "contactSheet": result["artifacts"]["contactSheet"]["path"], "evidence": result["artifacts"]["evidence"],
                      "wholeVideoViewed": False, "audioListened": False}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
