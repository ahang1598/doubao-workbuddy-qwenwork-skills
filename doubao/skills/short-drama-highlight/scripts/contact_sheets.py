"""Sample source frames into a browser gallery and a source-time manifest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from html import escape
from http.client import HTTPException
import json
from math import ceil, isfinite
import os
from pathlib import Path
import re
from shutil import copyfileobj
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen


PTS = re.compile(r"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:([\d.eE+-]+)")
PAGE_STYLE = """
    :root { color-scheme: dark; font: 15px system-ui, sans-serif; }
    body { margin: 16px; background: #171717; color: #f3f3f3; }
    h1 { font-size: 16px; margin: 0 0 8px; }
    a { color: #a7cdff; }
    nav { display: flex; flex-wrap: wrap; gap: 16px; margin-bottom: 10px; }
    figure { display: inline-block; position: relative; margin: 0; }
    figure img { display: block; max-width: calc(100vw - 32px); max-height: calc(100vh - 88px); }
    nav:has(#full-size:checked) + figure img { max-width: none; max-height: none; }
    .labels { position: absolute; inset: 0; display: grid; pointer-events: none; }
    .labels span { border: 1px solid #333; font: 12px system-ui, sans-serif; }
    .labels time { display: inline-block; background: #202020; padding: 1px 5px; }
    .overview img { max-width: min(100%, 260px); max-height: 248px; display: block; }
    .overview { display: flex; flex-wrap: wrap; gap: 16px; }
"""


class SourceReadError(ValueError):
    pass


def page(title, body, extra_style=""):
    return (
        "<!doctype html>\n<html lang=\"en\"><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(title)}</title><style>{PAGE_STYLE}{extra_style}</style>"
        f"<body>{body}</body></html>\n"
    )


def probe_video(source):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-rw_timeout", "30000000", "-select_streams", "v:0",
         "-show_entries", "stream=width,height,duration:stream_side_data=rotation:format=duration",
         "-of", "json", source],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise SourceReadError("Could not probe source video")
    probe = json.loads(result.stdout)
    if not probe.get("streams"):
        raise ValueError("Source has no video stream")
    stream = probe["streams"][0]
    width, height = stream["width"], stream["height"]
    if any(abs(int(item.get("rotation", 0))) % 180 == 90 for item in stream.get("side_data_list", [])):
        width, height = height, width
    for entry in (stream, probe.get("format", {})):
        try:
            duration = float(entry.get("duration", "nan"))
        except (TypeError, ValueError):
            continue
        if isfinite(duration) and duration > 0:
            return duration, width < height
    raise ValueError("Source has no finite video duration")


def sample_frames(source, start, end, every, layout, directory):
    columns, rows, long_edge = layout
    tail = max(start, end - min(every / 2, 0.25))
    bucket = f"floor((t-{start:.9f})/{every:.9f}+0.000001)"
    previous = bucket.replace("(t-", "(prev_selected_t-")
    scale = f"min(1,min({long_edge}/(iw*sar),{long_edge}/ih))"
    filters = (
        f"select='isnan(prev_selected_t)+gt({bucket},{previous})"
        f"+gte(t,{tail:.9f})*lt(prev_selected_t,{tail:.9f})',"
        "showinfo=checksum=0,"
        f"scale=w='max(2,trunc(iw*sar*{scale}/2)*2)':"
        f"h='max(2,trunc(ih*{scale}/2)*2)',setsar=1,"
        "pad=iw:ih+28:0:28:0x202020,"
        f"tile={columns}x{rows}:color=0x202020"
    )
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-loglevel", "info",
         "-rw_timeout", "30000000", "-filter_threads", "1", "-threads", "1",
         "-copyts", "-start_at_zero", "-ss", f"{start:.9f}", "-t", f"{end-start:.9f}",
         "-i", source, "-map", "0:v:0", "-an", "-sn", "-dn", "-vf", filters,
         "-fps_mode", "passthrough", "-c:v", "mjpeg", "-q:v", "3", "-threads", "1",
         str(directory / "sheet-%04d.jpg")],
        capture_output=True, text=True,
    )
    if result.returncode:
        raise SourceReadError("FFmpeg could not extract contact sheets")
    times = [float(value) for value in PTS.findall(result.stderr)]
    images = sorted(directory.glob("sheet-*.jpg"), key=lambda image: int(image.stem.split("-")[1]))
    if not times or len(images) != ceil(len(times) / (columns * rows)):
        raise SourceReadError("Contact sheets could not be matched to decoded frame times")
    return times, images


def source_name(source):
    url = urlsplit(source)
    return Path(unquote(url.path) if url.scheme in {"http", "https"} else source).name or "Video"


def extract(source, start, requested_end, every, directory):
    duration, portrait = probe_video(source)
    end = min(requested_end, duration) if requested_end is not None else duration
    if start >= end:
        raise ValueError("Range begins at or beyond the end of the video")
    if requested_end is None:
        layout = (8, 4, 240) if portrait else (6, 4, 320)
    else:
        layout = (6, 2, 480) if portrait else (4, 3, 480)
    columns, rows, _ = layout
    times, images = sample_frames(source, start, end, every, layout, directory)
    return duration, end, columns, rows, times, images


def generate(source, index, start, requested_end, every, staging):
    entry = {"source_index": index, "name": "Video"}
    folder = f"source-{index:03d}"
    try:
        name = source_name(source)
        entry["name"] = name
        with TemporaryDirectory(dir=staging) as scratch:
            directory = Path(scratch)
            try:
                duration, end, columns, rows, times, images = extract(
                    source, start, requested_end, every, directory,
                )
            except SourceReadError:
                if not source.lower().startswith(("http://", "https://")):
                    raise
                for partial in directory.glob("sheet-*.jpg"):
                    partial.unlink()
                downloaded = directory / "input"
                with urlopen(source, timeout=30) as response, downloaded.open("wb") as target:
                    copyfileobj(response, target)
                duration, end, columns, rows, times, images = extract(
                    str(downloaded), start, requested_end, every, directory,
                )
                downloaded.unlink()
            per_sheet = columns * rows
            sheets = []
            for position, image in enumerate(images):
                sample = times[position * per_sheet:(position + 1) * per_sheet]
                html = image.with_suffix(".html")
                title = f"Source {index} · {name} · Sheet {position + 1}/{len(images)}"
                nav = ['<a href="../index.html">All sheets</a>']
                if position:
                    nav.append(f'<a href="{images[position-1].stem}.html">Previous</a>')
                if position + 1 < len(images):
                    nav.append(f'<a href="{images[position+1].stem}.html">Next</a>')
                nav.append(f'<a href="{image.name}">JPEG</a>')
                nav.append('<label><input type="checkbox" id="full-size"> Full size</label>')
                labels = "".join(f"<span><time>{seconds:.3f}s</time></span>" for seconds in sample)
                body = (
                    f"<h1>{escape(title)}</h1><nav>{''.join(nav)}</nav>"
                    f'<figure><img src="{image.name}" alt="Source frames in timestamp order">'
                    f'<div class="labels">{labels}</div></figure>'
                )
                grid = f".labels {{ grid-template: repeat({rows},1fr) / repeat({columns},1fr); }}"
                html.write_text(page(title, body, grid), encoding="utf-8")
                sheets.append({
                    "image": f"{folder}/{image.name}", "page": f"{folder}/{html.name}",
                    "frame_times_seconds": sample,
                })
            directory.rename(staging / folder)
        return {**entry, "status": "completed", "duration_seconds": duration, "columns": columns, "rows": rows,
                "range_seconds": [start, end], "sheets": sheets}
    except (OSError, ValueError, KeyError, HTTPException) as error:
        return {**entry, "status": "error", "error": str(error)}


def build_gallery(items):
    sections = []
    for item in items:
        label = escape(f'Source {item["source_index"]} · {item["name"]}')
        if item["status"] == "error":
            sections.append(f'<h2>{label}</h2><p>{escape(item["error"])}</p>')
            continue
        links = []
        for index, sheet in enumerate(item["sheets"], 1):
            times = sheet["frame_times_seconds"]
            links.append(
                f'<a href="{sheet["page"]}">'
                f'<img src="{sheet["image"]}" alt="" loading="lazy">'
                f'{index} · {times[0]:.3f}s to {times[-1]:.3f}s</a>'
            )
        sections.append(f'<h2>{label}</h2><div class="overview">{"".join(links)}</div>')
    return page("Source contact sheets", "<h1>Source contact sheets</h1>" + "".join(sections))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", metavar="SOURCE", nargs="*", help="Local video paths or HTTP(S) video URLs")
    parser.add_argument("output_dir", type=Path, help="New directory for the gallery and manifest")
    parser.add_argument("--sources-file", type=Path, help="UTF-8 list with one source per line")
    parser.add_argument("--range", nargs=2, type=float, metavar=("START", "END"),
                        help="Source seconds, for a single video")
    parser.add_argument("--every", type=float, default=2, metavar="SECONDS", help="Sampling interval (default: 2)")
    args = parser.parse_args()
    sources = args.sources
    if args.sources_file:
        if sources:
            parser.error("Pass sources directly or use --sources-file")
        try:
            sources = [line.strip() for line in args.sources_file.read_text(encoding="utf-8-sig").splitlines()
                       if line.strip()]
        except (OSError, ValueError):
            parser.error("Could not read the UTF-8 source list")
    if not sources:
        parser.error("Provide at least one source")
    if not isfinite(args.every) or args.every < 0.01:
        parser.error("--every must be at least 0.01 seconds")
    start, end = args.range if args.range else (0.0, None)
    if end is not None and (len(sources) != 1 or not all(map(isfinite, (start, end))) or not 0 <= start < end):
        parser.error("--range needs one source and 0 <= START < END")

    sources = [source if source.lower().startswith(("http://", "https://")) else str(Path(source).resolve())
               for source in sources]
    output = args.output_dir.resolve()
    if output.exists():
        parser.error("Choose a new output directory")
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as scratch:
            staging = Path(scratch)
            with ThreadPoolExecutor(max_workers=min(len(sources), os.cpu_count() or 1)) as pool:
                jobs = [pool.submit(generate, source, index, start, end, args.every, staging)
                        for index, source in enumerate(sources, 1)]
                items = [job.result() for job in jobs]
            manifest = {"every_seconds": args.every, "items": items}
            (staging / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                                  encoding="utf-8")
            (staging / "index.html").write_text(build_gallery(items), encoding="utf-8")
            staging.rename(output)
    except OSError as error:
        parser.exit(1, f"Contact sheets: {error}\n")
    failed = sum(item["status"] == "error" for item in items)
    print(json.dumps({"manifest": str(output / "manifest.json"), "browser_url": (output / "index.html").as_uri(),
                      "sheets": sum(len(item.get("sheets", [])) for item in items), "failed": failed}))
    return int(failed == len(items))


if __name__ == "__main__":
    raise SystemExit(main())
