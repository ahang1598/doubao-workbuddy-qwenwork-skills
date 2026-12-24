"""Validate a highlight plan, assemble a rough cut, or export the finished MP4."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def streams(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)["streams"]


def video_stream(entries):
    video = next((s for s in entries if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError("Expected a video stream")
    return video


def frame_count(video, fps):
    count = video.get("nb_frames", "")
    if str(count).isdigit():
        return int(count)
    return round(Fraction(video.get("duration", "0")) * fps)


def closing_filters(width, height, fps, frames, ending_frames):
    flash_frames = max(1, round(fps / 10))
    progress = f"min(max((on-{flash_frames})/{max(1, ending_frames - flash_frames - 1)},0),1)"
    zoom = f"1+0.08*pow({progress},2)*(3-2*{progress})"
    return [
        f"[0:v:0]fps={fps},trim=end_frame={frames},setpts=PTS-STARTPTS,split[body][tail]",
        f"[tail]trim=start_frame={frames - 1}:end_frame={frames},setpts=PTS-STARTPTS,"
        f"zoompan=z='{zoom}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':"
        f"d={ending_frames}:s={width}x{height}:fps={fps},"
        f"fade=t=in:s=0:n={flash_frames}:color=white[ending]",
        f"[body][ending]concat=n=2:v=1:a=0,setpts=N/({fps})/TB[picture]",
    ]


def export(cut, output, overlay, add_ending, graphics=()):
    cut = cut.resolve()
    output = output.resolve()
    overlay = overlay.resolve() if overlay is not None else None
    graphics = [graphic.resolve() for graphic in graphics]
    if output.suffix.lower() != ".mp4" or output in {cut, overlay, *graphics}:
        raise ValueError("Choose a separate MP4 output path")

    tracks = streams(cut)
    video = video_stream(tracks)
    width, height = video["width"], video["height"]
    command = ["ffmpeg", "-nostdin", "-v", "error", "-filter_complex_threads", "1", "-i", str(cut)]
    filters = []
    audio_options = ["-c:a", "copy"]
    if add_ending:
        fps = Fraction(video["avg_frame_rate"])
        frames = frame_count(video, fps)
        if fps <= 0 or frames <= 0:
            raise ValueError("Use a reviewed cut with a known frame rate and positive duration")
        ending_frames = round(2 * fps)
        filters = closing_filters(width, height, fps, frames, ending_frames)
        if any(s["codec_type"] == "audio" for s in tracks):
            body_duration = float(frames / fps)
            total_duration = float((frames + ending_frames) / fps)
            audio_options = ["-af", f"atrim=end={body_duration},apad,atrim=end={total_duration}",
                             "-c:a", "aac", "-b:a", "192k"]

    picture = "[picture]" if filters else "[0:v:0]"
    if overlay is not None:
        graphic = video_stream(streams(overlay))
        if graphic["codec_name"] != "vp9" or (graphic["width"], graphic["height"]) != (width, height):
            raise ValueError("Use a VP9 WebM overlay matching the cut's canvas")
        command += ["-c:v", "libvpx-vp9", "-i", str(overlay)]
        filters.append(f"{picture}[1:v:0]overlay=eof_action=pass:repeatlast=0[webm]")
        picture = "[webm]"
    for index, graphic_path in enumerate(graphics, 2 if overlay else 1):
        graphic = video_stream(streams(graphic_path))
        if graphic["codec_name"] != "png" or (graphic["width"], graphic["height"]) != (width, height):
            raise ValueError("Use a full-canvas PNG for each static graphic")
        command += ["-i", str(graphic_path)]
        layer = f"[graphic{index}]"
        filters.append(f"{picture}[{index}:v:0]overlay=eof_action=repeat:repeatlast=1{layer}")
        picture = layer
    if filters:
        command += ["-filter_complex", ";".join(filters), "-map", picture, "-map", "0:a?", "-map", "0:s?",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                    *audio_options, "-c:s", "copy"]
        if add_ending:
            command += ["-r", str(fps), "-fps_mode", "cfr"]
    else:
        command += ["-map", "0:v:0", "-map", "0:a?", "-map", "0:s?", "-c", "copy"]

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        pending = Path(scratch) / "highlight.mp4"
        subprocess.run([*command, "-movflags", "+faststart", str(pending)], check=True)
        finished = video_stream(streams(pending))
        if add_ending and frame_count(finished, fps) != frames + ending_frames:
            raise ValueError("Exported frame count did not match the cut and ending")
        pending.replace(output)
    return {"file": str(output), "ending_seconds": float(ending_frames / fps) if add_ending else 0}


def seconds(value):
    return f"{float(value):.9f}"


def media_reference(value, directory, field):
    if not isinstance(value, str) or not value.strip() or "://" in value:
        raise ValueError(f"Set {field} to a local path")
    return (directory / value).resolve()


def parse_cut_plan(plan, directory):
    width, height = (plan[key] for key in ("width", "height"))
    fps = Fraction(str(plan["fps"]))
    if any(type(size) is not int or size < 2 or size % 2 for size in (width, height)):
        raise ValueError("Choose positive even output dimensions")
    if not 1 <= fps <= 120 or fps.denominator > 1001:
        raise ValueError("Choose an output frame rate between 1 and 120 fps")

    sources = {}
    for index, source in enumerate(plan["sources"]):
        name = source["id"]
        if not isinstance(name, str) or not name or name in sources:
            raise ValueError("Give each source a distinct nonempty ID")
        sources[name] = (index, media_reference(source["file"], directory, f"sources[{index}].file"))

    if not plan["clips"]:
        raise ValueError("The cut plan has no clips")
    override = plan.get("requested_order")
    exceptions = set()
    if override is not None:
        positions = override["positions"]
        if (not isinstance(override["instruction"], str) or not override["instruction"].strip()
                or not isinstance(positions, list) or not positions
                or any(type(i) is not int or not 1 <= i <= len(plan["clips"]) for i in positions)):
            raise ValueError("Record the user's ordering instruction and the affected 1-based clip positions")
        exceptions = set(positions)
    clips = []
    previous = None
    elapsed = Fraction(0)
    last_frame = 0
    for number, clip in enumerate(plan["clips"], 1):
        source = clip["source"]
        if source not in sources:
            raise ValueError(f"Clip {number} references unknown source {source!r}")
        rank, file = sources[source]
        start, end = (Fraction(str(clip[k])) for k in ("in", "out"))
        if not 0 <= start < end:
            raise ValueError(f"Clip {number} needs 0 <= in < out")
        if number not in exceptions:
            if previous is not None and (rank, start) < previous[:2]:
                raise ValueError(
                    f"Clip {number} ({source} at {seconds(start)}s) goes back before "
                    f"clip {previous[3]} ({previous[2]} ending at {seconds(previous[1])}s)"
                )
            previous = (rank, end, source, number)
        gain = Fraction(str(clip.get("gain_db", 0)))
        if not -24 <= gain <= 24:
            raise ValueError(f"Clip {number} gain_db must be between -24 and 24")
        elapsed += end - start
        next_frame = round(elapsed * fps)
        if next_frame <= last_frame:
            raise ValueError(f"Clip {number} is shorter than its allocated output frame")
        clips.append((file, start, end, gain, next_frame - last_frame))
        last_frame = next_frame
    return (width, height, fps), clips, last_frame


def probe_sources(clips):
    result = {}
    for file in dict.fromkeys(clip[0] for clip in clips):
        snapshot = file.stat()
        tracks = streams(file)
        video = video_stream(tracks)
        length = video.get("duration")
        if length in (None, "N/A"):
            output = subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", str(file)], text=True,
            )
            length = output.strip()
        duration = Fraction(length)
        has_audio = any(track["codec_type"] == "audio" for track in tracks)
        result[file] = ((snapshot.st_size, snapshot.st_mtime_ns), duration, has_audio)
    for file, _, end, _, _ in clips:
        if end > result[file][1]:
            raise ValueError(f"Cut exceeds the video duration of {file.name}")
    return result


def encode_segment(clip, canvas, audio, destination):
    file, start, end, gain, frames = clip
    width, height, fps = canvas
    samples = round(Fraction(frames * 48000, 1) / fps)
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1",
        "-ss", seconds(start), "-t", seconds(end - start), "-i", str(file),
    ]
    if not audio:
        command += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    command += ["-map", "0:v:0", "-map", "0:a:0" if audio else "1:a:0"]
    video_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2,"
        f"crop={width}:{height},setsar=1,fps={fps},tpad=stop=1:stop_mode=clone,"
        f"trim=end_frame={frames},setpts=PTS-STARTPTS,format=yuv420p"
    )
    audio_filter = (
        f"aresample=48000:async=1:first_pts=0,volume={float(gain):.3f}dB,"
        f"apad,atrim=end_sample={samples},asetpts=N/SR/TB"
    )
    with TemporaryDirectory(dir=destination.parent) as temp:
        pending = Path(temp) / "segment.mov"
        subprocess.run([
            *command, "-vf", video_filter, "-af", audio_filter,
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-threads:v", "2",
            "-c:a", "pcm_s16le", "-ac", "2", "-ar", "48000", str(pending),
        ], check=True)
        if frame_count(video_stream(streams(pending)), fps) != frames:
            raise ValueError(f"Could not read the planned frames from {file.name}")
        pending.replace(destination)


def assemble(plan, directory, output):
    canvas, clips, frames = parse_cut_plan(plan, directory)
    sources = probe_sources(clips)
    output = output.resolve()
    if output.suffix.lower() != ".mp4" or output in sources:
        raise ValueError("Choose a separate MP4 output path")
    output.parent.mkdir(parents=True, exist_ok=True)
    cache = output.parent / f".{output.stem}-segments"
    cache.mkdir(exist_ok=True)

    parts = []
    missing = {}
    for clip in clips:
        file = clip[0]
        snapshot, _, audio = sources[file]
        signature = json.dumps(["v1", snapshot, *map(str, canvas), *map(str, clip)])
        name = sha256(signature.encode()).hexdigest() + ".mov"
        part = cache / name
        parts.append(part)
        if not part.is_file():
            missing[part] = (clip, audio)

    with ThreadPoolExecutor(max_workers=min(4, max(1, len(missing)))) as pool:
        jobs = [pool.submit(encode_segment, clip, canvas, audio, part)
                for part, (clip, audio) in missing.items()]
        for job in jobs:
            job.result()

    fps = canvas[2]
    with TemporaryDirectory(dir=cache) as temp:
        work = Path(temp)
        listing = work / "concat.ffconcat"
        listing.write_text("".join(
            f"file ../{part.name}\nduration {seconds(Fraction(clip[-1], 1) / fps)}\n"
            for part, clip in zip(parts, clips)
        ))
        pending = work / "cut.mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
            "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(pending),
        ], check=True)
        if frame_count(video_stream(streams(pending)), fps) != frames:
            raise ValueError("Assembled frame count did not match the cut plan")
        pending.replace(output)
    return {"file": str(output), "duration_seconds": float(frames / fps),
            "encoded_segments": len(missing), "reused_occurrences": sum(part not in missing for part in parts)}


def finish_plan(plan, directory, output):
    cut_name = plan.get("reviewed_cut", "cut.mp4")
    if not isinstance(cut_name, str) or not cut_name.strip() or "://" in cut_name:
        raise ValueError("Set reviewed_cut to the local path of the reviewed MP4")
    cut = directory / cut_name
    if not cut.is_file():
        raise ValueError(f"Could not find the reviewed cut at {cut}; set reviewed_cut to its local MP4 path")
    source_files = {
        media_reference(source["file"], directory, f"sources[{index}].file")
        for index, source in enumerate(plan["sources"])
    }
    if output.resolve() in source_files:
        raise ValueError("Choose an output path separate from every source video")

    ending = plan["flare_ending"]
    graphic_paths = plan.get("graphics", [])
    if not isinstance(graphic_paths, list) or any(not isinstance(path, str) or not path for path in graphic_paths):
        raise ValueError("List PNG paths in graphics")
    graphics = [directory / path for path in graphic_paths]
    overlay = plan.get("hyperframe_overlay")
    if overlay is None:
        return export(cut, output, None, ending, graphics)
    overlay = media_reference(overlay, directory, "hyperframe_overlay")
    return export(cut, output, overlay, ending, graphics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Cut plan JSON. Include flare_ending to export the reviewed cut.")
    parser.add_argument("output", type=Path, nargs="?", help="MP4 path. Omit it to validate the cut plan.")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        directory = args.plan.resolve().parent
        if not isinstance(plan, dict):
            raise ValueError("Use a JSON object for the cut plan")
        if "flare_ending" in plan and type(plan["flare_ending"]) is not bool:
            raise ValueError("Set flare_ending to true or false")
        if args.output is None:
            canvas, clips, frames = parse_cut_plan(plan, directory)
            probe_sources(clips)
            result = {"status": "valid", "clips": len(clips), "duration_seconds": float(frames / canvas[2])}
        elif "flare_ending" in plan:
            result = finish_plan(plan, directory, args.output)
        else:
            result = assemble(plan, directory, args.output)
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, ZeroDivisionError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f"Cut plan: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
