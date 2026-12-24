"""Export a reviewed full-screen highlight with its closing effect and graphics."""

import argparse
from fractions import Fraction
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


def export(cut, output, overlay, add_ending):
    cut = cut.resolve()
    output = output.resolve()
    overlay = overlay.resolve() if overlay is not None else None
    if output.suffix.lower() != ".mp4" or output in {cut, overlay}:
        raise ValueError("Choose a separate MP4 output path")

    tracks = streams(cut)
    video = video_stream(tracks)
    width, height = video["width"], video["height"]
    command = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(cut)]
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
        filters.append(f"{picture}[1:v:0]overlay=eof_action=pass:repeatlast=0[finished]")
        picture = "[finished]"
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cut", type=Path, help="Reviewed full-screen MP4 with timed dialogue subtitles")
    parser.add_argument("output", type=Path, help="Final MP4 path")
    parser.add_argument("--overlay", type=Path, help="Transparent graphics WebM matching the output canvas")
    parser.add_argument("--no-ending", action="store_true", help="Omit the ending effect when the user requests it")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        print(json.dumps(export(args.cut, args.output, args.overlay, not args.no_ending), ensure_ascii=False))
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as error:
        print(f"Highlight export: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
