#!/usr/bin/env python3
"""Compile confirmed text targets and optionally render a preview in one decode."""
import argparse
from bisect import bisect_left
from decimal import Decimal
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile

from moving_watermarks import load_tracks, track_targets
from prepare_media import save_json


OCR_PADDING_SECONDS = 0.5
PREVIEW_MAX_BYTES = 10 * 1024 * 1024


def ffmpeg_seconds(value):
    return format(Decimal(str(value)), "f")


def run_ffmpeg(command, log_path):
    result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    detail = result.stderr.decode("utf-8", errors="replace")
    for name in ("MEDIAKIT_API_KEY", "MEDIAKIT_STS_AK", "MEDIAKIT_STS_SK",
                 "MEDIAKIT_STS_TOKEN", "X_COOKIE"):
        secret = os.environ.get(name)
        if secret:
            detail = detail.replace(secret, "<redacted>")
    detail = re.sub(r'https?://[^\s\"<>]+', "<url>", detail)
    with log_path.open("w", encoding="utf-8") as log:
        os.fchmod(log.fileno(), 0o600)
        log.write(detail)
    if result.returncode:
        summary = detail.strip()[-4000:] or "FFmpeg 未输出错误详情"
        raise ValueError(f"FFmpeg 执行失败（退出码 {result.returncode}）；"
                         f"日志：{log_path.resolve()}\n{summary}")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("坐标和时间必须为有限数值")
    return value


def box(values):
    if not isinstance(values, list) or len(values) != 4:
        raise ValueError("bbox 必须为 [left, top, right, bottom]")
    x, y, right, bottom = map(number, values)
    if x >= right or y >= bottom:
        raise ValueError("bbox 必须有正宽高")
    return [x, y, right, bottom]


def frame_interval(video):
    for key in ("avg_frame_rate", "r_frame_rate"):
        try:
            rate = float(Fraction(video.get(key)))
        except (TypeError, ValueError, ZeroDivisionError, OverflowError):
            continue
        if math.isfinite(rate) and rate > 0:
            return 1 / rate
    raise ValueError("缺少有效帧率，请检查 media.json 的 avg_frame_rate 或 r_frame_rate")


def frame_times(source, options):
    times, _ = scan_frames(source, options)
    return times


def scan_frames(source, options):
    result = subprocess.run([
        "ffprobe", "-v", "error", *options, "-select_streams", "v:0",
        "-show_frames", "-show_entries", "frame=best_effort_timestamp_time:format=start_time",
        "-of", "json", str(source),
    ], capture_output=True, text=True)
    if result.returncode:
        raise ValueError("无法获取原片帧时间")
    data = json.loads(result.stdout)
    origin = data.get("format", {}).get("start_time", 0)
    origin = 0 if origin == "N/A" else float(origin)
    frames = data.get("frames", [])
    times = sorted({round(float(f["best_effort_timestamp_time"]) - origin, 6)
                    for f in frames if "best_effort_timestamp_time" in f})
    times = [time for time in times if math.isfinite(time) and time >= 0]
    if not times:
        raise ValueError("原片没有可用的帧时间")
    # The timestamp list is deduplicated, so count decoded frame records separately.
    return times, len(frames)


def catalog_frame_times(work, media):
    local = media["source"].get("path")
    if local:
        source = work / "media" / local
        if source.is_file():
            return frame_times(source, [])
    if source := media["source"].get("url"):
        return frame_times(source, ["-rw_timeout", "10000000"])
    raise ValueError("原片文件不可读，素材清单中也没有备用 URL")


def catalog_targets(routing, decisions, observations, times, duration):
    ordered = {}
    for row in routing["asr_erase"]:
        identity = row["id"]
        if identity in ordered:
            raise ValueError(f"重复的 OCR 条目：{identity}")
        ordered[identity] = row
    candidates = {}
    for identity, text, start, end, bounds in routing["router_candidates"]:
        if identity in ordered or identity in candidates:
            raise ValueError(f"重复的 OCR 条目：{identity}")
        candidates[identity] = dict(id=identity, text=text, start=start, end=end, ocr_bbox=bounds)
    seen = set()
    for row in decisions:
        identity, choice = row["id"], row["decision"]
        if identity not in candidates or identity in seen or choice not in ("erase", "keep", "uncertain"):
            raise ValueError(f"擦留结论无效或重复：{identity}")
        seen.add(identity)
        if choice == "erase":
            ordered[identity] = candidates[identity]
    if missing := candidates.keys() - seen:
        raise ValueError(f"缺少擦留结论：{', '.join(sorted(missing))}")
    if unknown := observations.keys() - ordered.keys():
        raise ValueError(f"只接受已判为擦除的目标：{', '.join(sorted(unknown))}")

    targets = []
    for identity, row in ordered.items():
        bounds = box(row["ocr_bbox"])
        target = dict(id=identity, text=row["text"], source_ids=[identity],
                      start=row["start"], end=row["end"], ocr_bbox=bounds, bbox=bounds)
        if identity in observations:
            observed = observations[identity]
            allowed = {"first_frame", "last_frame", "visible_bbox", "reason"}
            if (not isinstance(observed, dict) or observed.keys() - allowed
                    or not isinstance(observed.get("reason"), str) or not observed["reason"].strip()):
                raise ValueError(f"{identity} 的画面观察需使用支持的字段并填写可见依据")
            if "first_frame" in observed or "last_frame" in observed:
                first, last = observed.get("first_frame"), observed.get("last_frame")
                if type(first) is not int or type(last) is not int or not 0 <= first <= last < len(times):
                    raise ValueError(f"{identity} 需填写原片帧表中的首末可见帧，核对相邻画面后重试")
                start = times[first]
                end = min(times[last + 1], duration) if last + 1 < len(times) else duration
                # Never let an observation omit an OCR boundary. Keep the current seconds-based margin.
                if first > bisect_left(times, number(target["start"]) - 0.001):
                    start = max(0, number(target["start"]) - OCR_PADDING_SECONDS)
                if last < bisect_left(times, number(target["end"]) - 0.001):
                    end = min(duration, number(target["end"]) + OCR_PADDING_SECONDS)
                if not start < end:
                    raise ValueError(f"{identity} 的可见帧超出原片时长，回看该处边界后重试")
                target.update(start=start, end=end, padding_window=None)
            if "visible_bbox" in observed:
                visible = box(observed["visible_bbox"])
                target["bbox"] = [min(bounds[0], visible[0]), min(bounds[1], visible[1]),
                                  max(bounds[2], visible[2]), max(bounds[3], visible[3])]
            target["reason"] = observed["reason"].strip()
        targets.append(target)
    return targets


def load_catalog_targets(work, media, times=None):
    def read(filename):
        return json.loads((work / filename).read_text(encoding="utf-8"))

    path = work / "erasure-observations.json"
    observations = read(path.name) if path.exists() else {}
    if not isinstance(observations, dict):
        raise ValueError("erasure-observations.json 必须是按 OCR ID 索引的对象")
    routing = read("ocr-routing.json")
    candidates = routing["router_candidates"]
    tracks = load_tracks(work, candidates)
    decisions = read("erasure-decisions.json")
    if (work / "erasure-router.json").is_file():
        saved = read("erasure-router.json")
        if "decisions" in saved and decisions != saved["decisions"]:
            raise ValueError("擦留结论与已保存的判断不一致，请恢复原判断；已有擦除 TaskId 仅续查")
        saved_input = saved.get("input")
        saved_tracks = saved_input.get("moving_watermarks", []) if isinstance(saved_input, dict) else []
        saved_tracks = saved.get("automatic_tracks", saved_tracks)
        if tracks != saved_tracks:
            raise ValueError("移动文字水印确认与 Router 回执不一致；请在新工作目录中确认后运行 start")
    motion_ids = {identity for track in tracks for identity in track["ocr_ids"]}
    erase_ids = {row["id"] for row in decisions if row["decision"] == "erase"}
    if motion_ids - erase_ids:
        raise ValueError("移动文字水印须在擦留阶段确认后再生成轨迹")
    if times is None and any(isinstance(o, dict) and ({"first_frame", "last_frame"} & o.keys())
                             for o in observations.values()):
        times = catalog_frame_times(work, media)
    duration = media["duration"]
    targets = catalog_targets(routing, decisions, observations, times or [], duration)
    if not tracks:
        return targets
    candidates_by_id = {row[0]: row for row in candidates}
    targets_by_id = {target["id"]: target for target in targets}
    video = media["video"]
    result = [target for target in targets if target["id"] not in motion_ids]
    for track in tracks:
        members = [targets_by_id[identity] for identity in track["ocr_ids"]]
        spans = [segment_times(video, duration, member) for member in members]
        start = min(span[0] for span in spans)
        end = max(span[1] for span in spans)
        result.extend(track_targets(track, candidates_by_id, members, start, end, video["width"], video["height"]))
    return result


def segment_times(video, duration, target, *, default_padding=True, padding_seconds=OCR_PADDING_SECONDS):
    identity = target["id"]
    start, end = number(target["start"]), number(target["end"])
    window = target.get("padding_window", [0, duration] if default_padding else None)
    if window is not None:
        end = min(end, duration)
    if not (0 <= start <= end <= duration) or (start == duration and window is None):
        raise ValueError(f"目标 {identity} 的出现区间超出原片或起止倒序")

    if window is None:
        if start == end:
            end = min(duration, start + frame_interval(video))
        return start, end

    if not isinstance(window, list) or len(window) != 2:
        raise ValueError(f"目标 {identity} 的 padding_window 必须为 [最早可擦时间, 最晚可擦时间]")
    earliest, latest = map(number, window)
    if not (0 <= earliest <= start <= end <= latest <= duration and earliest < latest):
        raise ValueError(
            f"目标 {identity} 的时间字段不一致：start={start}, end={end}, "
            f"padding_window=[{earliest}, {latest}]。修改 start/end 后必须同步更新 "
            "padding_window；逐帧确认了精确范围时改为 null，保护边界仍有效时重新核对目标时间"
        )
    # None replays the six-frame padding of an already saved pre-v4 plan.
    padding = 6 * frame_interval(video) if padding_seconds is None else padding_seconds
    return max(earliest, start - padding), min(latest, end + padding)


def compile_plan(media, targets, *, default_padding=True, padding_seconds=OCR_PADDING_SECONDS):
    video = media["video"]
    width, height = video["width"], video["height"]
    duration = number(media["duration"])
    if width <= 0 or height <= 0 or duration <= 0:
        raise ValueError("无效的视频尺寸或时长")
    if not isinstance(targets, list):
        raise ValueError("targets.json 必须是已确认文字目标的数组")
    plan, segments, seen = [], [], set()
    for index, target in enumerate(targets):
        if not isinstance(target, dict):
            raise ValueError(f"第 {index + 1} 条目标必须为对象")
        missing = [key for key in ("id", "start", "end", "ocr_bbox", "bbox") if key not in target]
        if missing:
            raise ValueError(f"第 {index + 1} 条目标缺少必填字段：{', '.join(missing)}")
        identity = target["id"]
        if not isinstance(identity, str) or not identity or identity in seen:
            raise ValueError("每个目标必须有唯一的非空字符串 id")
        seen.add(identity)
        start, end = segment_times(video, duration, target, default_padding=default_padding,
                                   padding_seconds=padding_seconds)
        original, final = box(target["ocr_bbox"]), box(target["bbox"])
        ocr = [max(0, original[0]), max(0, original[1]),
               min(width, original[2]), min(height, original[3])]
        if ocr[0] >= ocr[2] or ocr[1] >= ocr[3]:
            raise ValueError(f"目标 {identity} 的 OCR 框与画面无有效交集")
        if not (final[0] <= ocr[0] and final[1] <= ocr[1]
                and final[2] >= ocr[2] and final[3] >= ocr[3]):
            raise ValueError(f"目标 {identity} 的最终框不得收窄画面内的 OCR 框")
        clipped = [max(0, final[0]), max(0, final[1]),
                   min(width, final[2]), min(height, final[3])]
        segment = {
            "start_time": start,
            "end_time": end,
            "erase_ratio_location": [{
                "top_left_x": clipped[0] / width,
                "top_left_y": clipped[1] / height,
                "bottom_right_x": clipped[2] / width,
                "bottom_right_y": clipped[3] / height,
            }],
        }
        plan.append({**target, "raw_ocr_bbox": target.get("raw_ocr_bbox", original),
                     "ocr_bbox": ocr, "clipped_bbox": clipped, "segment": segment})
        segments.append(segment)
    return plan, {"mode": "selected", "segments": segments}


def clip_segment(segment, part):
    offset = part['start_time']
    start = max(offset, segment['start_time'])
    end = min(part['end_time'], segment['end_time'])
    if start < end:
        return {**segment, 'start_time': round(start - offset, 6), 'end_time': round(end - offset, 6)}
    return None


def preview(media, plan, times, output):
    duration = media["video"].get("duration", media["duration"])
    if any(not math.isfinite(t) or not 0 <= t < duration for t in times):
        raise ValueError("预览时间必须在视频范围内")
    # First and last frames are always included; the last branch buffers <=1s.
    times = sorted(set([0.0] + times))
    width = 640
    height = max(2, round(media["video"]["height"] * width
                          / media["video"]["width"] / 2) * 2)
    def boxes(start, end):
        filters = []
        for target in plan:
            s = target["segment"]
            if s["start_time"] > end or s["end_time"] <= start:
                continue
            x, y, right, bottom = target["clipped_bbox"]
            filters.append(f"drawbox=x={x}:y={y}:w={right-x}:h={bottom-y}:"
                           f"color=red:t=2:enable='gte(t,{s['start_time']})*lt(t,{s['end_time']})'")
        return filters

    count = len(times) + 1
    labels = "".join(f"[s{i}]" for i in range(count))
    graph = [f"split={count}{labels}"]
    interval = frame_interval(media["video"])
    for i, time in enumerate(times):
        # Keep original timestamps until drawing, but evaluate boxes only on
        # the selected frame rather than on every source frame.
        filters = [f"trim=start={ffmpeg_seconds(time)}", "select='eq(n,0)'",
                   *boxes(time, time + interval), f"scale={width}:{height}", "setpts=PTS-STARTPTS"]
        graph.append(f"[s{i}]" + ",".join(filters) + f"[v{i}]")
    tail_start = max(0, duration-1)
    # Draw before reverse so box enables still see each tail frame's real time.
    filters = [f"trim=start={ffmpeg_seconds(tail_start)}", *boxes(tail_start, duration), "reverse",
               "select='eq(n,0)'", f"scale={width}:{height}", "setpts=PTS-STARTPTS"]
    graph.append(f"[s{count-1}]" + ",".join(filters) + f"[v{count-1}]")
    layout = "|".join(f"{(i%3)*width}_{(i//3)*height}" for i in range(count))
    graph.append("".join(f"[v{i}]" for i in range(count))
                 + f"xstack=inputs={count}:layout={layout}:fill=black[out]")
    graph_text = ";\n".join(graph)
    graph_file = output / "preview.ffgraph"
    graph_file.write_text(graph_text)
    source = media["source"]
    local = source.get("path")
    if local and Path(local).is_file():
        video_input, options = local, []
    elif source.get("url"):
        video_input, options = source["url"], ["-rw_timeout", "10000000"]
    else:
        raise ValueError("原片文件不可读，素材清单中也没有备用 URL")
    ffmpeg = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        original = Path(temporary) / "preview.png"
        preview_log = output / "preview.stderr.log"
        run_ffmpeg([
            *ffmpeg, *options, "-i", video_input, "-filter_complex", graph_text,
            "-map", "[out]", "-frames:v", "1", "-update", "1", str(original),
        ], preview_log)
        if not original.is_file() or not original.stat().st_size:
            raise ValueError(f"未生成预览，请检查视频时长和所选时刻；日志：{preview_log.resolve()}")
        image = original
        columns, rows = min(3, count), (count + 2) // 3
        size = image.stat().st_size
        while size > PREVIEW_MAX_BYTES:
            # Estimate the next tile size from the encoded bytes and verify the result.
            ratio = math.sqrt(0.9 * PREVIEW_MAX_BYTES / size)
            smaller = max(1, int(width * ratio)), max(1, int(height * ratio))
            if smaller == (width, height):
                raise ValueError("预览图超过 10 MiB，请减少预览时刻")
            width, height = smaller
            image = Path(temporary) / "resized.png"
            resize_log = output / "resize.stderr.log"
            run_ffmpeg([
                *ffmpeg, "-i", str(original), "-vf", f"scale={columns * width}:{rows * height}",
                "-pix_fmt", "rgb24", "-frames:v", "1", "-update", "1", str(image),
            ], resize_log)
            if not image.is_file() or not image.stat().st_size:
                raise ValueError(f"未生成缩小后的预览图；日志：{resize_log.resolve()}")
            size = image.stat().st_size
        image.replace(output / "preview.png")
    (output / "preview-times.json").write_text(json.dumps(times + ["last_frame"]))


def write_plan(media, targets, output, preview_times=None):
    plan, request = compile_plan(media, targets)
    output.mkdir(parents=True, exist_ok=True)
    receipt = {"targets": len(plan), "submit": bool(plan), "output": str(output)}
    save_json(output / "plan.json", plan)
    # No empty selected filter: an empty plan must not trigger an erasure job.
    filter_path = output / "time-segment-filter.json"
    if plan:
        filter_path.write_text(json.dumps(request, allow_nan=False))
    elif filter_path.exists():
        filter_path.unlink()
    if preview_times is not None:
        preview(media, plan, preview_times, output)
    return receipt


def write_catalog_plan(work, media, output, preview_times=None):
    targets = load_catalog_targets(work, media)
    receipt = write_plan(media, targets, output, preview_times)
    save_json(output / "targets.json", targets)
    receipt["targets_file"] = str(output / "targets.json")
    return targets, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--work-dir", type=Path)
    source.add_argument("--media", type=Path)
    parser.add_argument("--targets", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--preview-times", help="执行者按预览规则选取的秒数，逗号分隔")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    if bool(args.media) != bool(args.targets):
        parser.error("局部补擦的 --media 与 --targets 须一起提供")
    media_path = args.work_dir / "media/media.json" if args.work_dir else args.media
    media = json.loads(media_path.read_text())
    times = None
    if args.preview_times is not None:
        times = [float(t) for t in args.preview_times.split(",") if t.strip()]
    if args.work_dir:
        _, receipt = write_catalog_plan(args.work_dir, media, args.output, times)
    else:
        targets = json.loads(args.targets.read_text())
        receipt = write_plan(media, targets, args.output, preview_times=times)
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
