#!/usr/bin/env python3
"""Local layers, sequences and audio -> verified H.264/AAC; no backend execution."""

import argparse
from fractions import Fraction
import hashlib
import importlib.util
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
import unicodedata


class ComposeError(Exception):
    pass


def delivery_call(name, *args):
    spec = importlib.util.spec_from_file_location("code_video_delivery", Path(__file__).with_name("delivery_requirements.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return getattr(module, name)(*args)
    except module.DeliveryError as error:
        raise ComposeError(str(error)) from error


def check_delivery_plan(prepared):
    requirements = delivery_call("read_requirements", prepared["base"])
    return delivery_call("check_plan", requirements, prepared["audio"],
                         prepared["subtitles"]["enabled"], prepared["captionEvents"])


def require(condition, message):
    if not condition:
        raise ComposeError(message)


def obj(value, allowed, required, label):
    require(isinstance(value, dict), f"INVALID_SCHEMA: {label} must be an object")
    require(set(value) <= set(allowed) and set(required) <= set(value), f"INVALID_SCHEMA: unsupported or missing fields in {label}")


def integer(value, low, high, label):
    require(type(value) is int and low <= value <= high, f"INVALID_SCHEMA: {label} must be an integer in {low}..{high}")
    return value


def number(value, low, high, label):
    require(type(value) in (int, float) and math.isfinite(value) and low <= value <= high, f"INVALID_SCHEMA: invalid {label}")
    return value


def identifier(value, label):
    require(isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value), f"INVALID_SCHEMA: invalid {label}")
    return value


def read_json(file):
    try:
        return json.loads(Path(file).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise ComposeError("INVALID_JSON: cannot read a valid local JSON document") from error


def write_json(file, data):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=file.parent, delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    try:
        os.replace(temporary, file)
    finally:
        temporary.unlink(missing_ok=True)


def local_path(base, value, *, exists=True):
    require(isinstance(value, str) and value and not Path(value).is_absolute()
            and not any(c in value for c in ("\\", ":", "?", "#"))
            and not any(ord(c) < 32 for c in value) and ".." not in Path(value).parts,
            "INVALID_PATH: use a relative local path without URL or traversal")
    base = Path(base).resolve()
    file = (base / value).resolve()
    require(file != base and base in file.parents, "INVALID_PATH: resource resolves outside the composition directory")
    if exists:
        require(file.is_file() and file.stat().st_size > 0, "MISSING_ASSET: a required local input is missing or empty")
    return file


def sha_file(file):
    digest = hashlib.sha256()
    with Path(file).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_hash(text):
    return hashlib.sha256(unicodedata.normalize("NFC", text).replace("\r\n", "\n").encode("utf-8")).hexdigest()


def tool(name):
    result = shutil.which(os.environ.get(name.upper() + "_PATH", name))
    require(result is not None, f"MISSING_DEPENDENCY: install {name} or set {name.upper()}_PATH")
    return result


def invoke(command, *, capture=False, timeout=None, cwd=None):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    except (OSError, subprocess.SubprocessError) as error:
        raise ComposeError("MEDIA_COMMAND_FAILED: tool could not complete") from error
    require(result.returncode == 0, f"MEDIA_COMMAND_FAILED: tool exited with code {result.returncode}; inspect local inputs and dependencies")
    # Never relay third-party stderr: it may quote input metadata or credentials.
    return result.stdout if capture else None


def probe(file, *, count=False):
    command = [tool("ffprobe"), "-v", "error"]
    if count:
        command.append("-count_frames")
    command += ["-show_entries", "stream=codec_type,width,height,avg_frame_rate,r_frame_rate,nb_read_frames,duration,start_time:format=duration", "-of", "json", str(file)]
    try:
        return json.loads(invoke(command, capture=True, timeout=120))
    except ValueError as error:
        raise ComposeError("INVALID_MEDIA: ffprobe returned malformed metadata") from error


def check_ffmpeg(executable, has_audio):
    listing = invoke([executable, "-hide_banner", "-filters"], capture=True, timeout=30)
    available = set(re.findall(r"^\s*[A-Z.]{3}\s+([A-Za-z0-9_]+)\s", listing, flags=re.MULTILINE))
    needed = {"color", "trim", "setpts", "scale", "format", "colorchannelmixer", "overlay"}
    if has_audio:
        needed |= {"atrim", "asetpts", "aresample", "aformat", "volume", "afade", "adelay", "apad", "amix", "loudnorm"}
    missing = needed - available
    require(not missing, "MISSING_FFMPEG_FILTERS: use a full FFmpeg build; missing " + ", ".join(sorted(missing)))
    listing = invoke([executable, "-hide_banner", "-encoders"], capture=True, timeout=30)
    available = set(re.findall(r"^\s*[A-Z.]{6}\s+([A-Za-z0-9_]+)\s", listing, flags=re.MULTILINE))
    missing = {"ffv1", "libx264"} | ({"aac"} if has_audio else set())
    missing -= available
    require(not missing, "MISSING_FFMPEG_ENCODERS: use a compatible FFmpeg build; missing " + ", ".join(sorted(missing)))


def png_size(file):
    with Path(file).open("rb") as handle:
        header = handle.read(33)
    require(len(header) == 33 and header[:8] == b"\x89PNG\r\n\x1a\n"
            and header[8:16] == b"\x00\x00\x00\rIHDR", "INVALID_PNG: missing a valid PNG IHDR")
    width, height = struct.unpack(">II", header[16:24])
    require(width > 0 and height > 0, "INVALID_PNG: empty dimensions")
    return width, height


def wav_duration(file):
    data = Path(file).read_bytes()
    require(len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE", "INVALID_WAV: supply finalized PCM/float RIFF WAV")
    require(struct.unpack_from("<I", data, 4)[0] + 8 == len(data), "INVALID_WAV: inconsistent or streaming RIFF length")
    offset, fmt, sample_bytes = 12, None, 0
    while offset < len(data):
        require(offset + 8 <= len(data), "INVALID_WAV: truncated chunk")
        name, size = data[offset:offset + 4], struct.unpack_from("<I", data, offset + 4)[0]
        start = offset + 8
        require(start + size <= len(data), "INVALID_WAV: truncated chunk data")
        if name == b"fmt ":
            require(fmt is None and size >= 16, "INVALID_WAV: duplicate or short format chunk")
            encoding, channels, rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", data, start)
            if encoding == 0xfffe:
                require(size >= 40 and data[start + 28:start + 40] == bytes.fromhex("00001000800000aa00389b71"), "INVALID_WAV: unsupported extensible format")
                encoding = struct.unpack_from("<I", data, start + 24)[0]
            require(encoding in (1, 3) and channels > 0 and rate > 0 and bits in (8, 16, 24, 32, 64)
                    and align == channels * bits // 8 and byte_rate == rate * align
                    and (encoding != 3 or bits in (32, 64)), "INVALID_WAV: inconsistent PCM/float sample format")
            fmt = (byte_rate, align)
        if name == b"data":
            sample_bytes += size
        offset = start + size + size % 2
        require(offset <= len(data), "INVALID_WAV: missing chunk padding")
    require(fmt and sample_bytes > 0 and sample_bytes % fmt[1] == 0, "INVALID_WAV: no complete audio samples")
    return sample_bytes / fmt[0]


def audio_duration(file):
    if Path(file).suffix.lower() == ".wav":
        return wav_duration(file)
    data = probe(file)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    require(len(streams) == 1, "INVALID_AUDIO: expected one usable audio stream")
    for value in (streams[0].get("duration"), data.get("format", {}).get("duration")):
        try:
            duration = float(value)
            if math.isfinite(duration) and duration > 0:
                return duration
        except (TypeError, ValueError):
            pass
    raise ComposeError("INVALID_AUDIO: no measured positive duration")


def sequence_pattern(base, layer):
    pattern = layer["pattern"]
    destination = local_path(base, pattern, exists=False)
    require(len(re.findall(r"%(?:0[1-9][0-9]?)?d", pattern)) == 1
            and re.sub(r"%(?:0[1-9][0-9]?)?d", "", pattern).find("%") == -1
            and pattern.lower().endswith(".png"), "INVALID_SEQUENCE: expected one integer placeholder in a PNG pattern")
    return destination


def sequence_files(base, layer, frames):
    sequence_pattern(base, layer)
    pattern = layer["pattern"]
    first = layer.get("startNumber", 0) + layer.get("sourceStartFrame", 0)
    files = [local_path(base, pattern % (first + i)) for i in range(frames)]
    dimensions = [png_size(file) for file in files]
    require(len(set(dimensions)) == 1, "INVALID_SEQUENCE: PNG source dimensions must be consistent")
    return files


def render_profile(plan, video):
    profile = plan.get("renderProfile", {"mode": "final"})
    obj(profile, ["mode", "reason"], ["mode"], "renderProfile")
    require(profile["mode"] in ("final", "preview", "custom"), "INVALID_RENDER_PROFILE: mode must be final, preview or custom")
    if "reason" in profile:
        require(isinstance(profile["reason"], str) and bool(profile["reason"].strip()), "INVALID_RENDER_PROFILE: reason must be nonempty text")
    if profile["mode"] == "custom":
        require(isinstance(profile.get("reason"), str) and bool(profile["reason"].strip()), "CUSTOM_RENDER_REASON_REQUIRED: record the user's explicit request for a different output size")
    if profile["mode"] == "final":
        require(min(video["width"], video["height"]) >= 1080, "FINAL_RESOLUTION_TOO_LOW: render the final output natively with a short edge of at least 1080 pixels; use preview for drafts, or custom with the user's explicit size request")
    return dict(profile)


def check_source_pixels(layer, dimensions, profile, segment_id, layer_index):
    require(isinstance(dimensions, (list, tuple)) and len(dimensions) == 2
            and all(type(value) is int and value > 0 for value in dimensions), "INVALID_SOURCE_DIMENSIONS: cannot measure actual source pixels")
    source_width, source_height = dimensions
    upscaled = layer["width"] > source_width or layer["height"] > source_height
    require(not upscaled or profile["mode"] == "preview" or layer["resampling"] == "pixel-art",
            "UPSCALE_REQUIRES_SOURCE_RENDER: render the source layer at its target size or larger; enlarging a low-resolution layer does not create HD detail")
    return {"segment": segment_id, "layer": layer_index,
            "sourceSize": {"width": source_width, "height": source_height},
            "targetSize": {"width": layer["width"], "height": layer["height"]},
            "resampling": layer["resampling"], "upscaled": upscaled,
            "exception": "preview" if upscaled and profile["mode"] == "preview" else "pixel-art" if upscaled else None}


def profile_receipt(prepared, *, completed=False, delivery_checks=None, visual_only=False):
    # This is a technical delivery gate, not a claim of visual/aesthetic review.
    return {"renderProfile": prepared["renderProfile"], "mode": prepared["renderProfile"]["mode"],
            "resolutionReady": prepared["renderProfile"]["mode"] != "preview",
            "deliveryReady": bool(completed and not visual_only and prepared["renderProfile"]["mode"] != "preview"
                                  and delivery_checks and delivery_checks.get("passed") is True),
            "sourcePixelsVerified": prepared["mediaChecked"],
            "sourcePixelChecks": prepared["sourcePixelChecks"]}


def load_plan(composition, *, register_id=None):
    # Registration is deliberately independent of visual production. Validate
    # every authored field/path, but inspect only the selected narration file.
    # Full check/render always inspect every referenced media asset.
    if register_id is not None:
        identifier(register_id, "registration ID")
    inspect_visuals = register_id is None
    composition = Path(composition).resolve()
    base = composition.parent
    plan = read_json(composition)
    obj(plan, ["schemaVersion", "video", "renderProfile", "audioMode", "segments", "audio", "subtitles"], ["schemaVersion", "video", "audioMode", "segments", "audio"], "composition")
    require(plan["schemaVersion"] == 1 and type(plan["schemaVersion"]) is int, "INVALID_SCHEMA: schemaVersion must be 1")
    obj(plan["video"], ["width", "height", "fps"], ["width", "height", "fps"], "video")
    video = plan["video"]
    integer(video["width"], 2, 8192, "video.width")
    integer(video["height"], 2, 8192, "video.height")
    integer(video["fps"], 1, 120, "video.fps")
    require(video["width"] % 2 == video["height"] % 2 == 0, "INVALID_SCHEMA: yuv420p dimensions must be even")
    profile = render_profile(plan, video)
    require(plan["audioMode"] in ("silent", "narration", "sound"), "INVALID_SCHEMA: invalid audioMode")
    require(isinstance(plan["segments"], list) and 1 <= len(plan["segments"]) <= 100, "INVALID_SCHEMA: provide 1..100 segments")
    ids, inputs, prepared_segments, cursor = set(), {composition}, [], 0
    pixel_checks = []
    for segment in plan["segments"]:
        obj(segment, ["id", "frames", "layers"], ["id", "frames", "layers"], "segment")
        identifier(segment["id"], "segment.id")
        require(segment["id"] not in ids, "INVALID_SCHEMA: duplicate segment ID")
        ids.add(segment["id"])
        frames = integer(segment["frames"], 1, 1000000, "segment.frames")
        require(isinstance(segment["layers"], list) and 1 <= len(segment["layers"]) <= 16, "INVALID_SCHEMA: provide 1..16 layers")
        layers = []
        for layer_index, source in enumerate(segment["layers"]):
            obj(source, ["type", "file", "pattern", "startNumber", "sourceStartFrame", "x", "y", "width", "height", "opacity", "resampling"], ["type", "width", "height"], "layer")
            require(source["type"] in ("video", "image", "sequence"), "INVALID_SCHEMA: invalid layer type")
            layer = {"x": 0, "y": 0, "opacity": 1, "sourceStartFrame": 0, "resampling": "lanczos", **source}
            require(layer["resampling"] in ("lanczos", "pixel-art"), "INVALID_SCHEMA: resampling must be lanczos or explicit pixel-art")
            source_dimensions = None
            for key in ("x", "y", "sourceStartFrame"):
                integer(layer[key], 0, 100000000, "layer." + key)
            integer(layer["width"], 1, video["width"], "layer.width")
            integer(layer["height"], 1, video["height"], "layer.height")
            number(layer["opacity"], 0, 1, "layer.opacity")
            require(layer["x"] + layer["width"] <= video["width"] and layer["y"] + layer["height"] <= video["height"], "INVALID_SCHEMA: layer must fit inside the canvas")
            if layer["type"] == "sequence":
                require("pattern" in source and "file" not in source, "INVALID_SCHEMA: sequence requires pattern, not file")
                layer["startNumber"] = integer(source.get("startNumber", 0), 0, 100000000, "layer.startNumber")
                pattern_path = sequence_pattern(base, layer)
                if inspect_visuals:
                    files = sequence_files(base, layer, frames)
                    inputs.update(files)
                    source_dimensions = png_size(files[0])
                else:
                    inputs.add(pattern_path)
                layer["input"] = str(pattern_path)
            else:
                require("file" in source and "pattern" not in source and "startNumber" not in source, "INVALID_SCHEMA: image/video requires file only")
                file = local_path(base, layer["file"], exists=inspect_visuals)
                inputs.add(file)
                layer["input"] = str(file)
                if layer["type"] == "image":
                    require(layer["sourceStartFrame"] == 0, "INVALID_SCHEMA: images cannot seek source frames")
                    require(file.suffix.lower() in (".png", ".jpg", ".jpeg"), "INVALID_IMAGE: use PNG or JPEG for an image layer")
                    if inspect_visuals and file.suffix.lower() == ".png":
                        source_dimensions = png_size(file)
                    elif inspect_visuals:
                        info = probe(file)
                        streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
                        require(len(streams) == 1, "INVALID_IMAGE: cannot decode one image")
                        source_dimensions = (streams[0].get("width"), streams[0].get("height"))
                elif inspect_visuals:
                    info = probe(file, count=True)
                    streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
                    require(len(streams) == 1, "INVALID_VIDEO: expected one video stream")
                    try:
                        stream = streams[0]
                        require(Fraction(stream["avg_frame_rate"]) == video["fps"] and Fraction(stream["r_frame_rate"]) == video["fps"], "FPS_MISMATCH: render the input at the composition FPS; implicit speed changes are not supported")
                        require(int(stream["nb_read_frames"]) >= layer["sourceStartFrame"] + frames, "SHORT_VIDEO: source does not contain every requested frame")
                        source_dimensions = (stream.get("width"), stream.get("height"))
                    except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
                        raise ComposeError("INVALID_VIDEO: missing measured FPS or frame count") from error
            if inspect_visuals:
                pixel_checks.append(check_source_pixels(layer, source_dimensions, profile, segment["id"], layer_index))
            layers.append(layer)
        prepared_segments.append({"id": segment["id"], "frames": frames, "startFrame": cursor, "layers": layers})
        cursor += frames
    require(isinstance(plan["audio"], list) and len(plan["audio"]) <= 128, "INVALID_SCHEMA: audio must be an array of at most 128 items")
    prepared_audio, audio_ids = [], set()
    for source in plan["audio"]:
        obj(source, ["id", "role", "file", "startFrame", "volume", "text", "loop", "fadeInSec", "fadeOutSec", "captions"], ["id", "role", "file"], "audio")
        identifier(source["id"], "audio.id")
        require(source["id"] not in audio_ids, "INVALID_SCHEMA: duplicate audio ID")
        audio_ids.add(source["id"])
        require(source["role"] in ("narration", "music", "sfx"), "INVALID_SCHEMA: invalid audio role")
        item = {"startFrame": 0, "volume": 1, "fadeInSec": 0, "fadeOutSec": 0, **source}
        integer(item["startFrame"], 0, cursor - 1, "audio.startFrame")
        number(item["volume"], 0, 1, "audio.volume")
        for key in ("fadeInSec", "fadeOutSec"):
            number(item[key], 0, cursor / video["fps"], "audio." + key)
        if "loop" in source:
            require(source["role"] == "music" and type(source["loop"]) is bool, "INVALID_SCHEMA: loop is a boolean for music only")
        item["loop"] = source.get("loop", False)
        if source["role"] == "narration":
            require(isinstance(source.get("text"), str) and source["text"].strip(), "INVALID_SCHEMA: narration requires its full text")
        else:
            require("text" not in source and "captions" not in source, "INVALID_SCHEMA: text and captions belong to narration only")
        inspect_audio = register_id is None or source["id"] == register_id
        file = local_path(base, source["file"], exists=inspect_audio)
        inputs.add(file)
        audio = {**item, "input": str(file)}
        if inspect_audio:
            duration = audio_duration(file)
            remaining = (cursor - item["startFrame"]) / video["fps"]
            if register_id is None and source["role"] == "narration":
                require(duration <= remaining + 1e-9, "NARRATION_WOULD_BE_TRUNCATED: extend the composition or move the complete narration earlier")
            playback = remaining if item["loop"] else min(duration, remaining)
            if register_id is None:
                require(item["fadeInSec"] + item["fadeOutSec"] <= playback + 1e-9, "INVALID_AUDIO_FADE: fades exceed actual playback duration")
            audio.update(durationSec=duration, playbackSec=playback, audioSha256=sha_file(file))
        prepared_audio.append(audio)
    narration = [a for a in prepared_audio if a["role"] == "narration"]
    require((plan["audioMode"] == "silent" and not prepared_audio)
            or (plan["audioMode"] == "narration" and bool(narration))
            or (plan["audioMode"] == "sound" and bool(prepared_audio) and not narration), "AUDIO_MODE_MISMATCH: declared audioMode disagrees with tracks")
    authored_subtitles = plan.get("subtitles", {})
    require(isinstance(authored_subtitles, dict), "INVALID_SUBTITLES: subtitles must be an object")
    if "events" in authored_subtitles:
        require(isinstance(authored_subtitles["events"], list) and bool(authored_subtitles["events"]),
                "INVALID_SUBTITLES: events must be a nonempty array of independent caption intervals")
        require(not narration, "CAPTION_SOURCE_CONFLICT: narration captions belong to the narration tracks; do not also supply independent events")
    subtitles = {"enabled": bool(narration or authored_subtitles.get("events")),
                 "fontFile": "public/fonts/NotoSansSC-Regular.otf",
                 "fontFamily": "Noto Sans CJK SC", **authored_subtitles}
    obj(subtitles, ["enabled", "reason", "fontFile", "fontFamily", "events"], ["enabled", "fontFile", "fontFamily"], "subtitles")
    require(type(subtitles["enabled"]) is bool, "INVALID_SUBTITLES: enabled must be boolean")
    if narration and not subtitles["enabled"]:
        require(isinstance(subtitles.get("reason"), str) and subtitles["reason"].strip(), "CAPTIONS_DISABLED_WITHOUT_REASON: record the user's explicit choice")
    events = []
    if subtitles["enabled"]:
        require(bool(narration or subtitles.get("events")),
                "INVALID_SUBTITLES: provide narration captions or independent subtitles.events")
        font = local_path(base, subtitles["fontFile"], exists=inspect_visuals)
        inputs.add(font)
        subtitles["fontInput"] = str(font)
        if inspect_visuals:
            spec = importlib.util.spec_from_file_location("code_video_captions", Path(__file__).with_name("captions.py"))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            try:
                for item in narration:
                    offset = item["startFrame"] / video["fps"]
                    for event in module.prepare(item["text"], item["durationSec"], item.get("captions")):
                        events.append({**event, "startSec": offset + event["startSec"], "endSec": offset + event["endSec"]})
                if not narration:
                    independent_events = subtitles["events"]
                    # Independent subtitles use the final video clock, not a
                    # music file's start offset or its loop duration.
                    text = "".join(event.get("text", "") if isinstance(event, dict)
                                   and isinstance(event.get("text"), str) else "" for event in independent_events)
                    events = module.prepare(text, cursor / video["fps"], independent_events, independent=True)
                events.sort(key=lambda event: event["startSec"])
                require(all(a["endSec"] <= b["startSec"] + 1e-9 for a, b in zip(events, events[1:])), "CAPTION_OVERLAP: captions overlap")
                # ASS timestamps have centisecond precision. Above 100 fps,
                # temporarily give each video frame one centisecond while
                # burning captions, then restore the original video clock.
                clock_fps = 100 if video["fps"] > 100 else None
                subtitles["fontMetrics"] = module.ass_font_metrics(font)
                subtitles["ass"] = module.ass_document(events, video, subtitles["fontFamily"],
                                                       clock_fps=clock_fps, font_file=font)
            except ValueError as error:
                raise ComposeError(str(error)) from error
    return {"schemaVersion": 1, "base": base, "composition": composition, "video": video, "mediaChecked": inspect_visuals,
            "renderProfile": profile, "sourcePixelChecks": pixel_checks,
            "audioMode": plan["audioMode"], "frames": cursor, "durationSec": cursor / video["fps"],
            "segments": prepared_segments, "audio": prepared_audio, "inputs": inputs,
            "subtitles": subtitles, "captionEvents": events}


def registry_path(prepared):
    return local_path(prepared["base"], "composition-audio-registry.json", exists=False)


def read_registry(prepared):
    file = registry_path(prepared)
    if not file.exists():
        return {"schemaVersion": 1, "audio": {}}
    data = read_json(file)
    obj(data, ["schemaVersion", "audio"], ["schemaVersion", "audio"], "audio registry")
    require(type(data["schemaVersion"]) is int and data["schemaVersion"] == 1 and isinstance(data["audio"], dict), "INVALID_REGISTRY: invalid registry structure")
    for entry in data["audio"].values():
        obj(entry, ["file", "audioSha256", "textSha256", "durationSec"], ["file", "audioSha256", "textSha256", "durationSec"], "audio registry entry")
        require(isinstance(entry["file"], str) and all(isinstance(entry[key], str) and re.fullmatch(r"[a-f0-9]{64}", entry[key]) for key in ("audioSha256", "textSha256")), "INVALID_REGISTRY: malformed hashes")
        number(entry["durationSec"], 1e-12, 1e12, "registered duration")
    return data


def register_audio(prepared, audio_id):
    matches = [a for a in prepared["audio"] if a["id"] == audio_id and a["role"] == "narration"]
    require(len(matches) == 1, "INVALID_AUDIO_ID: choose one narration track")
    audio = matches[0]
    registry = read_registry(prepared)
    destination = registry_path(prepared)
    require(destination not in prepared["inputs"] and not any(destination.exists() and file.exists() and os.path.samefile(destination, file) for file in prepared["inputs"]), "REGISTRY_IS_INPUT: refuse to overwrite an input asset")
    text_digest = text_hash(audio["text"])
    require(not any(e["audioSha256"] == audio["audioSha256"] and e["textSha256"] != text_digest for e in registry["audio"].values()), "UNCHANGED_AUDIO_FOR_NEW_TEXT: generate replacement audio before registration")
    registry["audio"][audio_id] = {"file": audio["file"], "audioSha256": audio["audioSha256"], "textSha256": text_digest, "durationSec": audio["durationSec"]}
    write_json(registry_path(prepared), registry)
    return {"status": "registered", "id": audio_id, "durationSec": audio["durationSec"], **profile_receipt(prepared)}


def check_registry(prepared):
    registry = read_registry(prepared)
    for item in prepared["audio"]:
        if item["role"] != "narration":
            continue
        entry = registry["audio"].get(item["id"])
        require(entry is not None, "AUDIO_NOT_REGISTERED: register each narration track explicitly")
        require(entry["textSha256"] == text_hash(item["text"]), "STALE_NARRATION: regenerate and register changed narration")
        require(entry["file"] == item["file"] and entry["audioSha256"] == item["audioSha256"], "STALE_AUDIO: register the supplied replacement audio")
        require(abs(entry["durationSec"] - item["durationSec"]) <= 1e-6, "INVALID_AUDIO_METADATA: registered duration disagrees with real media")


def seconds(value):
    return f"{value:.12f}".rstrip("0").rstrip(".") or "0"


def build_commands(prepared, directory, executable="ffmpeg"):
    directory = Path(directory)
    video, commands = prepared["video"], []
    fps = video["fps"]
    for index, segment in enumerate(prepared["segments"]):
        command = [executable, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", f'color=c=black:s={video["width"]}x{video["height"]}:r={fps}']
        filters, previous = [], "0:v"
        for i, layer in enumerate(segment["layers"], 1):
            if layer["type"] == "image":
                command += ["-loop", "1", "-framerate", str(fps), "-i", layer["input"]]
            elif layer["type"] == "sequence":
                command += ["-framerate", str(fps), "-start_number", str(layer["startNumber"] + layer["sourceStartFrame"]), "-i", layer["input"]]
            else:
                command += ["-i", layer["input"]]
            first = layer["sourceStartFrame"] if layer["type"] == "video" else 0
            scale_flag = "neighbor" if layer["resampling"] == "pixel-art" else "lanczos"
            filters.append(f'[{i}:v]trim=start_frame={first}:end_frame={first + segment["frames"]},setpts=PTS-STARTPTS,scale={layer["width"]}:{layer["height"]}:flags={scale_flag},format=rgba,colorchannelmixer=aa={seconds(layer["opacity"])}[layer{i}]')
            filters.append(f'[{previous}][layer{i}]overlay=x={layer["x"]}:y={layer["y"]}:eof_action=pass:shortest=0[stack{i}]')
            previous = f"stack{i}"
        command += ["-filter_complex", ";".join(filters), "-map", f"[{previous}]", "-an", "-frames:v", str(segment["frames"]), "-r", str(fps), "-c:v", "ffv1", "-pix_fmt", "yuv420p", str(directory / f"segment-{index:04d}.mkv")]
        commands.append(command)
    final = [executable, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "concat", "-safe", "1", "-i", str(directory / "concat.txt")]
    filters, names = [], []
    for index, item in enumerate(prepared["audio"], 1):
        if item["loop"]:
            final += ["-stream_loop", "-1"]
        final += ["-i", item["input"]]
        duration = item["playbackSec"]
        chain = f'[{index}:a:0]atrim=start=0:end={seconds(duration)},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={seconds(item["volume"])}'
        if item["fadeInSec"]:
            chain += f',afade=t=in:st=0:d={seconds(item["fadeInSec"])}'
        if item["fadeOutSec"]:
            chain += f',afade=t=out:st={seconds(duration - item["fadeOutSec"])}:d={seconds(item["fadeOutSec"])}'
        delay_samples = round(item["startFrame"] * 48000 / fps)
        chain += f',adelay=delays={delay_samples}S:all=1[audio{index}]'
        filters.append(chain)
        names.append(f"[audio{index}]")
    final += ["-map", "0:v:0"]
    if names:
        filters.append("".join(names) + f'amix=inputs={len(names)}:duration=longest:dropout_transition=0:normalize=0,apad=whole_dur={seconds(prepared["durationSec"])},atrim=end={seconds(prepared["durationSec"])}[mix]')
        final += ["-filter_complex", ";".join(filters), "-map", "[mix]", "-c:a", "aac", "-ar", "48000", "-b:a", "192k"]
    else:
        final += ["-an"]
    # Limiting video frames can stop FFmpeg before the audio encoder drains.
    # Trim the video filter and bound the output duration independently instead.
    video_filters = f'trim=end_frame={prepared["frames"]}'
    if prepared["subtitles"]["enabled"]:
        # Fixed relative names avoid quoting authored paths in filter syntax.
        if fps > 100:
            video_filters += ",settb=1/100,setpts=N"
        video_filters += ",subtitles=filename=captions.ass:fontsdir=caption-fonts"
        if fps > 100:
            video_filters += f",settb=1/{fps},setpts=N"
    final += ["-vf", video_filters, "-t", seconds(prepared["durationSec"]), "-r", str(fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-movflags", "+faststart", str(directory / "video.mp4")]
    return commands + [final]


def verify_final(file, prepared):
    data = probe(file, count=True)
    videos = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    audios = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    require(len(videos) == 1 and len(audios) == (1 if prepared["audio"] else 0), "OUTPUT_VERIFICATION_FAILED: unexpected video/audio stream count")
    try:
        stream = videos[0]
        actual = {"width": int(stream["width"]), "height": int(stream["height"]), "fps": float(Fraction(stream["avg_frame_rate"])), "frames": int(stream["nb_read_frames"]), "durationSec": float(data["format"]["duration"]), "audioStreams": len(audios)}
        require(all(actual[k] == prepared["video"][k] for k in ("width", "height", "fps")) and actual["frames"] == prepared["frames"], "OUTPUT_VERIFICATION_FAILED: actual dimensions, FPS or decoded frame count differ")
        require(math.isfinite(actual["durationSec"]) and abs(actual["durationSec"] - prepared["durationSec"]) <= max(0.1, 1 / prepared["video"]["fps"]), "OUTPUT_VERIFICATION_FAILED: unexpected duration")
        if audios:
            actual["audioDurationSec"] = float(audios[0]["duration"])
            end = max((a["startFrame"] / prepared["video"]["fps"] + a["durationSec"] for a in prepared["audio"] if a["role"] == "narration"), default=0)
            require(math.isfinite(actual["audioDurationSec"]) and actual["audioDurationSec"] + 1 / 48000 >= end, "OUTPUT_VERIFICATION_FAILED: encoded audio ends before complete narration")
        return actual
    except (KeyError, ValueError, TypeError, ZeroDivisionError) as error:
        raise ComposeError("OUTPUT_VERIFICATION_FAILED: missing actual output metadata") from error


def output_path(prepared, value):
    output = local_path(prepared["base"], value, exists=False)
    require(output.suffix.lower() == ".mp4", "INVALID_OUTPUT: output must be an MP4")
    protected = prepared["inputs"] | {registry_path(prepared).resolve()}
    require(output not in protected, "OUTPUT_IS_INPUT: never replace an input asset or registry")
    if output.exists():
        require(output.is_file(), "INVALID_OUTPUT: existing destination is not a file")
        require(not any(file.exists() and os.path.samefile(file, output) for file in protected), "OUTPUT_IS_INPUT: an output alias refers to an input")
    receipt = Path(str(output) + ".render-result.json")
    require(receipt.resolve() not in protected and not receipt.is_symlink(), "OUTPUT_IS_INPUT: invalid receipt destination")
    return output


def render(prepared, output=None, *, overwrite=False, dry_run=False, visual_only=False):
    require(prepared.get("mediaChecked") is True, "MEDIA_CHECK_REQUIRED: load the full composition before rendering")
    delivery_plan = None if visual_only else check_delivery_plan(prepared)
    check_registry(prepared)
    output = output or ("out/visual-only.mp4" if visual_only else "out/composed.mp4")
    target = output_path(prepared, output)
    require(not visual_only or target != (prepared["base"] / "out/composed.mp4").resolve(),
            "VISUAL_ONLY_OUTPUT_CONFLICT: use a separate output for unfinished internal media")
    require(overwrite or not target.exists(), "OUTPUT_EXISTS: use --overwrite to replace the existing completed output")
    if dry_run:
        return {"status": "dry-run", "rendered": False, "metadataVerified": False,
                "output": str(target.relative_to(prepared["base"])),
                **profile_receipt(prepared),
                "deliveryChecks": {"passed": False, "stage": "preflight", **(delivery_plan or {})},
                "artifactRole": "visual-only" if visual_only else "composition",
                "expected": {**prepared["video"], "frames": prepared["frames"]}, "audioMode": prepared["audioMode"],
                "commands": build_commands(prepared, target.parent / ".compose-dry-run"),
                "concatLines": [f"file 'segment-{i:04d}.mkv'" for i in range(len(prepared["segments"]))]}
    ffmpeg = tool("ffmpeg")
    tool("ffprobe")
    check_ffmpeg(ffmpeg, bool(prepared["audio"]))
    if prepared["subtitles"]["enabled"]:
        listing = invoke([ffmpeg, "-hide_banner", "-filters"], capture=True, timeout=30)
        require(re.search(r"\bsubtitles\s", listing) is not None, "MISSING_SUBTITLE_RENDERER: use FFmpeg with libass; captions cannot be silently omitted")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".compose-", dir=target.parent) as temporary:
        directory = Path(temporary)
        if prepared["subtitles"]["enabled"]:
            (directory / "captions.ass").write_text(prepared["subtitles"]["ass"], encoding="utf-8")
            fonts = directory / "caption-fonts"
            fonts.mkdir()
            shutil.copy2(prepared["subtitles"]["fontInput"], fonts / "caption.otf")
        commands = build_commands(prepared, directory, ffmpeg)
        for command in commands[:-1]:
            invoke(command)
        (directory / "concat.txt").write_text("\n".join(f"file 'segment-{i:04d}.mkv'" for i in range(len(prepared["segments"]))) + "\n", encoding="utf-8")
        invoke(commands[-1], cwd=directory)
        fresh = directory / "video.mp4"
        require(fresh.is_file() and fresh.stat().st_size > 0, "OUTPUT_MISSING: no newly rendered media")
        audio_master = None
        if prepared["audio"]:
            spec = importlib.util.spec_from_file_location("code_video_audio_master", Path(__file__).with_name("audio_master.py"))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            try:
                audio_master = module.master(fresh)
            except ValueError as error:
                raise ComposeError(str(error)) from error
        actual = verify_final(fresh, prepared)
        delivery_checks = {"passed": False, "reason": "internal visual-only render"}
        if not visual_only:
            requirements = delivery_call("read_requirements", prepared["base"])
            require(requirements == delivery_plan["requirements"],
                    "DELIVERY_REQUIREMENTS_CHANGED: rerender using the updated task requirements")
            delivery_checks = delivery_call("check_output", requirements, prepared["audio"],
                                            prepared["subtitles"]["enabled"], prepared["captionEvents"], actual, audio_master)
        # Recheck destination after the long operation. Existing successful
        # artifacts stay in place until every media check has passed.
        output_path(prepared, output)
        require(overwrite or not target.exists(), "OUTPUT_EXISTS: destination appeared during rendering")
        os.replace(fresh, target)
    result = {"schemaVersion": 1, "backend": "shared-compositor", "status": "complete", "output": str(target.relative_to(prepared["base"])),
              **profile_receipt(prepared, completed=True, delivery_checks=delivery_checks, visual_only=visual_only),
              "artifactRole": "visual-only" if visual_only else "composition",
              "deliveryStage": "intermediate" if visual_only else "verified-media",
              "deliveryChecks": delivery_checks,
              "expected": {**prepared["video"], "frames": prepared["frames"]}, "actual": actual,
              "audioMode": prepared["audioMode"], "audioMaster": audio_master,
              "subtitles": {"enabled": prepared["subtitles"]["enabled"], "events": len(prepared["captionEvents"]),
                            "fontMetrics": prepared["subtitles"].get("fontMetrics"),
                            "textVerified": bool(prepared["captionEvents"]), "timingVerifiedByListening": False},
              "metadataVerified": True,
              "validationMethod": "source pixel sizes for every layer; ffprobe -count_frames; audio registration and timeline bounds"}
    write_json(Path(str(target) + ".render-result.json"), result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "register-audio", "render"):
        child = sub.add_parser(name)
        child.add_argument("composition", help="Local composition.json; asset paths are relative to its directory")
        if name == "register-audio":
            child.add_argument("--id", required=True, help="Narration track ID")
        else:
            child.add_argument("--visual-only", action="store_true", help="Internal media check only; never marks an artifact delivery-ready")
        if name == "render":
            child.add_argument("--output", help="Relative to composition directory; defaults to out/composed.mp4 or out/visual-only.mp4 for internal checks")
            child.add_argument("--overwrite", action="store_true")
            child.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    prepared = load_plan(args.composition, register_id=args.id if args.command == "register-audio" else None)
    if args.command == "register-audio":
        result = register_audio(prepared, args.id)
    elif args.command == "check":
        check_registry(prepared)
        delivery_plan = None if args.visual_only else check_delivery_plan(prepared)
        result = {"status": "checked", "frames": prepared["frames"], "durationSec": prepared["durationSec"], "audioMode": prepared["audioMode"], "rendered": False,
                  "deliveryChecks": {"passed": False, "stage": "preflight", **(delivery_plan or {})}, **profile_receipt(prepared)}
    else:
        result = render(prepared, args.output, overwrite=args.overwrite, dry_run=args.dry_run, visual_only=args.visual_only)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except ComposeError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
    except (OSError, ValueError, TypeError, KeyError) as error:
        # Avoid dumping authored narration, arbitrary metadata, or tool stderr.
        print(f"COMPOSITION_FAILED: {type(error).__name__}; check the local configuration and files", file=sys.stderr)
        sys.exit(1)
