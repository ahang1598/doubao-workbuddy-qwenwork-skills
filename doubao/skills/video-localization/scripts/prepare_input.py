#!/usr/bin/env python3
"""Prepare the source video and follow its MediaKit jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import os
import uuid

from prepare_media import digest, media_url, probe_asset, register_extraction, save_json, source_asset
from run_mediakit import REQUEST_ATTEMPTS, error_code, result_field, run, tls_handshake_not_sent
from state_io import StateError, read_json, event


PENDING = {"pending", "queued", "running", "processing"}
TERMINAL_FAILURE = {"failed", "canceled", "cancelled"}
RECOGNITION_LIMITS = {"asr": 10800, "ocr": 600}


def read_result(path):
    return read_json(path, missing_ok=True, object_only=True)


def task_id(data, kind):
    value = data.get("task_id")
    if (isinstance(value, str) and result_field(value)
            and (data.get("task_type") or kind) == kind):
        return value
    return None


def completed(data, kind, identity):
    if (not identity or task_id(data, kind) != identity or data.get("status") != "completed"
            or data.get("success") is False):
        return False
    if kind == "probe-video-metadata":
        payload = data.get("result", data)
        return isinstance(payload, dict) and isinstance(payload.get("video_stream_meta"), dict)
    if kind == "video-understand-router":
        contents = data.get("contents")
        return isinstance(contents, list) and bool(contents) and all(isinstance(item, str) for item in contents)
    if kind == "separate-voice":
        return any(isinstance(data.get(field), str) and data.get(field)
                   for field in ("background_audio_url", "vocals_audio_url", "audio_url"))
    if kind not in ("extract-audio", "trim-video", "erase-video-subtitle-pro", "concat-video"):
        return isinstance(data.get("subtitles"), list)
    url = data.get("audio_url" if kind == "extract-audio" else "video_url")
    if not isinstance(url, str):
        return False
    try:
        media_url(url)
    except ValueError:
        return False
    return True


def normalize_router_result(data, kind):
    contents = data.get("contents")
    if kind != "video-understand-router" or not isinstance(contents, list):
        return data
    return {**data, "contents": [
        json.dumps(item, ensure_ascii=False) if isinstance(item, list) else item
        for item in contents
    ]}


def prepare_task(work, name, kind, command, wait_seconds, deadline, refresh=False, known_task_id=None):
    """Resume an existing task or submit it when a command is provided."""
    submit_path = work / f"{name}-submit.json"
    query_path = work / f"{name}-query.json"
    result_path = work / f"{name}-result.json"
    files = (submit_path, result_path, query_path)
    records, damaged = [], []
    for path in files:
        try:
            records.append(read_result(path))
        except StateError as error:
            damaged.append(error.issue)
            records.append({})
    identity_path = work / f"{name}-task.json"
    try:
        ledger = read_result(identity_path)
    except StateError as error:
        damaged.append(error.issue)
        ledger = {}
    candidates = [*records, ledger, {"task_id": known_task_id}]
    unconfirmed_calls, unsent_submissions = False, 0
    for path in files:
        for raw in sorted((work / (path.stem + '-calls')).glob('call-*/stdout.json')):
            raw_result = {}
            try:
                raw_result = read_result(raw)
                candidates.append(raw_result)
            except StateError:
                pass
            try:
                timing = read_result(raw.parent / 'timing.json')
                invocation = read_result(raw.parent / 'input.json').get('argv', [])
            except StateError:
                timing, invocation = {}, []
            if '--task-id' in invocation:
                position = invocation.index('--task-id') + 1
                if position < len(invocation):
                    candidates.append({'task_id': invocation[position], 'task_type': kind})
            if timing.get('code') != 'cli_unavailable':
                if (path == submit_path
                        and type(timing.get('exit_code')) is int
                        and timing.get('code') != 'cli_timeout' and tls_handshake_not_sent(raw_result)):
                    unsent_submissions += 1
                else:
                    unconfirmed_calls = True
    identities = {value for data in candidates if (value := task_id(data, kind))}
    if len(identities) > 1:
        return {"status": "error", "code": "task_identity_conflict",
                "next_action": "核对同一步骤的任务记录；禁止重新提交。"}
    identity = next(iter(identities), None)
    if identity and not ledger:
        save_json(identity_path, {"task_id": identity, "task_type": kind})
    if damaged and not identity:
        return {"status": "error", "code": "task_state_unreadable", "issues": damaged,
                "next_action": "从原受理回执恢复 TaskId；受理状态不明时禁止重新提交。"}
    if unconfirmed_calls and identity is None:
        return {"status": "error", "code": "submission_unconfirmed",
                "next_action": "历史调用已启动但未恢复 TaskId；核对受理状态，禁止重新提交。"}
    if identity is None and command is None:
        return {"status": "error", "code": "submission_unconfirmed",
                "next_action": "从原任务记录恢复 TaskId；禁止重新提交。"}
    if not unsent_submissions and tls_handshake_not_sent(records[0]):
        unsent_submissions = 1
    safe_tls_retry = (unsent_submissions
                      and not query_path.exists() and not result_path.exists())
    receipt = {}
    if identity is None and (not any(path.exists() for path in files) or safe_tls_retry):
        while True:
            if unsent_submissions >= REQUEST_ATTEMPTS:
                return {**receipt, "status": "error", "code": "submit_tls_retries_exhausted",
                        "attempts": unsent_submissions, "result_file": str(submit_path),
                        "next_action": "该步骤的 TLS 握手已连续失败 3 次；检查网络和诊断记录，保留其他已完成结果。"}
            remaining = deadline - time.monotonic()
            delay = 2 ** (unsent_submissions - 1) if unsent_submissions else 0
            if remaining <= delay:
                return {"status": "waiting", "code": "preparation_window_ended"}
            if delay:
                time.sleep(delay)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return {"status": "waiting", "code": "preparation_window_ended"}
            receipt, _ = run(submit_path, command, timeout=min(45, remaining))
            if receipt.get('status') == 'waiting' and receipt.get('retry_window_ended'):
                return receipt
            if receipt.get("code") == "cli_unavailable":
                # A local launch failure cannot have submitted a cloud task.
                submit_path.unlink(missing_ok=True)
                return receipt
            try:
                submitted = read_result(submit_path)
                identity = task_id(submitted, kind)
            except StateError as error:
                identity = task_id(receipt, kind)
                if not identity:
                    return {**receipt, "status": "error", "code": "submission_unconfirmed",
                            "issue": error.issue, "next_action": "核对原受理回执；禁止重新提交。"}
            if identity:
                save_json(identity_path, {"task_id": identity, "task_type": kind})
                break
            if receipt.get('retry_exhausted'):
                return receipt
            if receipt.get('retry_window_ended') and tls_handshake_not_sent(submitted):
                return {**receipt, 'status': 'waiting', 'code': 'preparation_window_ended'}
            if receipt.get('code') == 'cli_timeout' or not tls_handshake_not_sent(submitted):
                break
            unsent_submissions += 1
    if identity is None:
        return {**receipt, "status": "error", "code": receipt.get("code", "submission_unconfirmed"),
                "result_file": str(submit_path),
                "next_action": "核对原提交的响应和日志，确认任务是否受理。"}

    done = {"status": "completed", "task_id": identity, "result_file": str(result_path)}
    if not refresh and completed(records[1], kind, identity):
        return done

    snapshot = {} if refresh else normalize_router_result(records[2], kind)
    if task_id(snapshot, kind) != identity or snapshot.get("status") not in TERMINAL_FAILURE | {"completed"}:
        snapshot = {}
    if not snapshot or (snapshot.get("status") == "completed" and not completed(snapshot, kind, identity)):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return {"status": "waiting", "task_id": identity, "result_file": str(query_path)}
        query = ["shared", "query-task", "--task-id", identity]
        poll_seconds = min(wait_seconds, max(0, int(remaining - 25)))
        if poll_seconds:
            query.extend(["--poll-complete", "--poll-interval-seconds", str(min(5, poll_seconds)),
                          "--max-poll-timeout-seconds", str(poll_seconds)])
        receipt, _ = run(query_path, query, timeout=min(poll_seconds + 25, remaining))
        try:
            snapshot = normalize_router_result(read_result(query_path), kind)
        except StateError as error:
            return {**receipt, "status": "waiting", "task_id": identity,
                    "code": "query_response_invalid", "issue": error.issue,
                    "next_action": "用原参数续查该 TaskId，禁止重新提交。"}

    if completed(snapshot, kind, identity):
        save_json(result_path, snapshot)
        return done
    status = snapshot.get("status") if task_id(snapshot, kind) == identity else None
    if ((status in PENDING and snapshot.get("success") is not False)
            or receipt.get("code") == "cli_timeout" or receipt.get('retryable') is True
            or receipt.get('retry_window_ended') or tls_handshake_not_sent(snapshot)):
        return {**receipt, "status": "waiting", "task_id": identity, "task_status": status,
                "result_file": str(query_path), "next_action": "续查原 TaskId；不要重新提交。"}
    if status in TERMINAL_FAILURE:
        return {**receipt, "status": "error", "task_id": identity, "task_status": status,
                "code": error_code(snapshot) or "task_" + status,
                "result_file": str(query_path), "next_action": "按已保存的任务结果定位原因。"}
    return {**receipt, "status": "error", "task_id": identity, "result_file": str(query_path),
            "code": receipt.get("code", "invalid_task_result"),
            "next_action": "核对该任务的响应和日志后续查。"}


def cloud_metadata(data):
    payload = data.get("result", data)
    video, audio = payload["video_stream_meta"], payload.get("audio_stream_meta")
    duration = video.get("duration") or (payload.get("format_meta") or {}).get("duration")
    if not video or any(type(video.get(k)) not in (int, float) or video[k] <= 0
                        for k in ("width", "height")):
        raise ValueError("云端探测缺少有效视频尺寸")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("云端探测缺少有效视频时长")
    fps = video.get("fps")
    rate = str(fps) if type(fps) in (int, float) and math.isfinite(fps) and fps > 0 else "0/0"
    has_audio = (isinstance(audio, dict) and bool(audio.get("codec"))
                 and all(type(audio.get(k)) in (int, float) and audio[k] > 0
                         for k in ("sample_rate", "channels")))
    return {"duration": duration, "format": payload.get("format_meta") or {},
            "video": {"width": video["width"], "height": video["height"],
                      "duration": duration, "avg_frame_rate": rate, "r_frame_rate": rate,
                      "codec_name": video.get("codec")},
            "has_audio": has_audio, "audio": audio if has_audio else None}


def probe(work, asset, timeout=30, wait_seconds=0, deadline=None):
    manifest = work / "media/media.json"
    # Once fallback was submitted, resume that task before trying a different route.
    fallback = any((work / f"probe-cloud-{step}.json").exists()
                   for step in ("submit", "query", "result"))
    if manifest.exists() and read_result(manifest).get("source") == asset:
        return {"status": "completed", "result_file": str(manifest)}
    if not fallback:
        try:
            manifest, _ = probe_asset(asset, work / "media", timeout=timeout)
            return {"status": "completed", "method": "ffprobe", "result_file": str(manifest)}
        except (OSError, ValueError, KeyError, TypeError) as error:
            save_json(work / "probe-local-error.json", {"code": "local_probe_failed", "type": type(error).__name__})
    source_input = asset.get("url") or asset.get("path")
    if not source_input:
        return {"status": "error", "code": "probe_failed", "next_action": "检查源片路径或提供可读地址。"}
    receipt = prepare_task(work, "probe-cloud", "probe-video-metadata",
                           ["video", "probe-video-metadata", "--video-url", source_input],
                           wait_seconds, deadline if deadline is not None else time.monotonic() + 45)
    if receipt["status"] != "completed":
        return receipt
    try:
        metadata = cloud_metadata(read_result(Path(receipt["result_file"])))
        manifest.parent.mkdir(parents=True, exist_ok=True)
        save_json(manifest, {"schema_version": 1, "source": asset, "probe_method": "cloud", **metadata})
    except (ValueError, KeyError, TypeError):
        return {"status": "error", "code": "invalid_probe_result", "result_file": receipt["result_file"]}
    return {"status": "completed", "method": "cloud", "result_file": str(manifest)}


def validate_media(media, for_erasure=False):
    video = media["video"]
    width, height = video["width"], video["height"]
    if not all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in (width, height)):
        raise ValueError("无效视频尺寸")
    if min(width, height) < 240 or max(width, height) > 3840 or min(width, height) > 2160:
        raise ValueError("OCR 输入支持 240p 到 4K；先准备合规视频再识别")
    if for_erasure and (max(width, height) > 1920 or min(width, height) > 1080):
        raise ValueError("译制擦除输出最高 1080p；先准备统一尺寸源片再探测和 OCR")
    container = media.get("format", {}).get("container") or media.get("format", {}).get("format_name")
    if container and not set(str(container).lower().split(",")) & {"mp4", "mov", "flv", "ts", "mpegts", "avi", "wmv", "asf", "mkv", "matroska", "webm", "m4a", "3gp", "3g2", "mj2"}:
        raise ValueError("封装不符合 AMK 要求；先转封装后识别")


def combined_status(results):
    statuses = {value["status"] for value in results}
    return "error" if "error" in statuses else "waiting" if "waiting" in statuses else "completed"


def prepare_part(work, part, asset, media, name, kind, command, wait_seconds, deadline):
    directory = work / part["directory"]
    directory.mkdir(parents=True, exist_ok=True)
    source_input = asset.get("url") or asset.get("path")
    trim_command = ["editing", "trim-video", "--video-url", source_input,
                    "--start-time", str(part["start_time"])]
    if part["end_time"] < media["duration"]:
        trim_command.extend(["--end-time", str(part["end_time"])])
    trimmed = prepare_task(directory, "trim", "trim-video", trim_command, wait_seconds, deadline)
    receipt = {**part, "status": trimmed["status"], "trim": trimmed}
    if trimmed["status"] != "completed":
        return receipt

    clip_url = read_result(Path(trimmed["result_file"]))["video_url"]
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return {**receipt, "status": "waiting"}
    clip_probe = probe(directory, {"url": clip_url}, timeout=min(30, remaining), wait_seconds=wait_seconds, deadline=deadline)
    if clip_probe["status"] != "completed":
        return {**receipt, "status": clip_probe["status"], "probe": clip_probe}
    clip = read_result(Path(clip_probe["result_file"]))
    try:
        validate_media(clip)
    except (ValueError, KeyError, TypeError) as error:
        return {**receipt, "status": "error", "code": "unsupported_clip", "message": str(error)}
    actual_duration = clip.get("duration")
    if (type(actual_duration) not in (int, float) or not math.isfinite(actual_duration)
            or not 0 < actual_duration <= RECOGNITION_LIMITS[name]):
        return {**receipt, "status": "error", "code": "clip_duration_invalid",
                "next_action": "切片实际时长不符合识别接口限制，核对切片结果后修正；尚未提交该片识别。"}
    if any(clip.get("video", {}).get(key) != media["video"][key] for key in ("width", "height")):
        return {**receipt, "status": "error", "code": "clip_dimensions_changed",
                "next_action": "切片尺寸已改变，先取得保持原片尺寸的切片，避免 OCR 坐标错位。"}
    if name == "asr" and not clip.get("has_audio", clip.get("audio") is not None):
        return {**receipt, "status": "error", "code": "clip_audio_missing"}
    clip_command = [*command]
    clip_command[clip_command.index("--video-url") + 1] = clip_url
    recognized = prepare_task(directory, name, kind, clip_command, wait_seconds, deadline)
    return {**receipt, "status": recognized["status"], "actual_duration": actual_duration,
            "recognition": recognized}


def merge_parts(work, name, kind, media, parts):
    subtitles, task_ids = [], []
    for index, part in enumerate(parts):
        record = part["recognition"]
        snapshot = read_result(Path(record["result_file"]))
        task_ids.append(record["task_id"])
        for row_index, row in enumerate(snapshot["subtitles"]):
            if not isinstance(row, dict):
                raise ValueError("分片字幕条目无效")
            start, end = row.get("start_time"), row.get("end_time")
            if (any(type(value) not in (int, float) or not math.isfinite(value) for value in (start, end))
                    or start < 0 or end < start or (name != "ocr" and start == end)):
                raise ValueError("分片字幕时间无效")
            mapped_start = round(part["start_time"] + start, 6)
            mapped_end = round(min(part["end_time"], part["start_time"] + end), 6)
            if mapped_start > mapped_end or (mapped_start == mapped_end and start != end):
                raise ValueError("分片字幕时间超出片段")
            mapped = {**row, "start_time": mapped_start, "end_time": mapped_end, "source_part": index, "source_ocr_index": row_index,
                      "source_task_id": record["task_id"]}
            if name == "ocr" and start == end:
                mapped["timing_review_required"] = True
            for key in ("id", "external_id"):
                if key in mapped:
                    mapped[key] = f"{index}:{mapped[key]}"
            if name == "asr" and row.get("speaker") is not None:
                mapped["source_speaker"] = row["speaker"]
                mapped["speaker"] = f"{index}:{row['speaker']}"
            subtitles.append(mapped)
    result_path = work / f"{name}-result.json"
    previous = read_result(result_path)
    if previous.get("task_id"):
        archive = work / "recognition" / name / "original-whole-result.json"
        if not archive.exists():
            save_json(archive, previous)
    save_json(result_path, {"status": "completed", "task_type": kind, "task_ids": task_ids,
                            "duration": media["duration"],
                            "part_boundaries": [part["start_time"] for part in parts[1:]],
                            "subtitles": sorted(subtitles, key=lambda row: (row["start_time"], row["end_time"]))})
    return result_path


def prepare_recognition(work, asset, media, name, kind, command, wait_seconds, deadline):
    limit = RECOGNITION_LIMITS[name]
    if media["duration"] <= limit:
        receipt = prepare_task(work, name, kind, command, wait_seconds, deadline)
        if name == "ocr" and receipt["status"] == "completed":
            result_path = Path(receipt["result_file"])
            snapshot = read_result(result_path)
            changed = False
            for row in snapshot["subtitles"]:
                if not isinstance(row, dict):
                    continue
                start, end = row.get("start_time"), row.get("end_time")
                if (type(start) in (int, float) and math.isfinite(start) and start >= 0
                        and start == end and row.get("timing_review_required") is not True):
                    row["timing_review_required"] = True
                    changed = True
            if changed:
                save_json(result_path, snapshot)
        return receipt
    directory = work / "recognition" / name
    directory.mkdir(parents=True, exist_ok=True)
    parts = [{"start_time": index * limit, "end_time": min((index + 1) * limit, media["duration"]),
              "directory": f"recognition/{name}/{index:04d}"}
             for index in range(math.ceil(media["duration"] / limit))]
    plan_path = directory / "parts.json"
    plan = {"source": asset, "task_type": kind, "duration": media["duration"], "parts": parts}
    if plan_path.exists() and read_result(plan_path) != plan:
        return {"status": "error", "code": "part_plan_mismatch", "result_file": str(plan_path),
                "next_action": "核对原分片计划和输入素材，保留已有任务记录。"}
    if not plan_path.exists():
        save_json(plan_path, plan)
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(prepare_part, work, part, asset, media, name, kind, command,
                                   wait_seconds, deadline) for part in parts]
        results = [future.result() for future in futures]
    status = combined_status(results)
    status_path = directory / "status.json"
    receipt = {"status": status, "parts_total": len(parts),
               "parts_completed": sum(part["status"] == "completed" for part in results),
               "status_file": str(status_path)}
    if status == "completed":
        try:
            receipt["result_file"] = str(merge_parts(work, name, kind, media, results))
        except (KeyError, TypeError, ValueError):
            receipt.update(status="error", code="invalid_part_result",
                           next_action="核对分片识别结果的时间和字段，保留原任务记录。")
    save_json(status_path, {**receipt, "parts": results})
    return receipt


def parse_sar(value):
    """解析 ffprobe 返回的 sample_aspect_ratio，无效或为 0 时返回 None。"""
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or raw.upper() == "N/A" or ":" not in raw:
        return None
    left, _, right = raw.partition(":")
    if not (left.isdigit() and right.isdigit()):
        return None
    num, den = int(left), int(right)
    if num <= 0 or den <= 0:
        return None
    return Fraction(num, den)


def square_pixel_target(video):
    """检测非方形像素（SAR != 1:1）并计算偶数对齐的方形像素目标尺寸。"""
    sar = parse_sar(video.get("sample_aspect_ratio"))
    if sar is None or abs(float(sar) - 1.0) <= 1e-4:
        return None
    width, height = video.get("width"), video.get("height")
    if not all(type(v) in (int, float) and v > 0 for v in (width, height)):
        return None
    if sar > 1:
        target_w = max(2, round(width * float(sar) / 2) * 2)
        target_h = max(2, round(height / 2) * 2)
    else:
        target_w = max(2, round(width / 2) * 2)
        target_h = max(2, round(height / float(sar) / 2) * 2)
    return target_w, target_h


def ensure_square_pixel_source(work, asset, media):
    """
    若原片为非方形像素（SAR != 1:1），在提交 OCR 与擦除前规范化为方形像素源片。
    避免云端擦除展平 SAR 后产生 ±2px 尺寸差异导致交接校验失败。
    """
    target = square_pixel_target(media.get("video") or {})
    if target is None:
        return asset, media, None
    target_w, target_h = target
    source_input = asset.get("path") or asset.get("url")
    if not source_input:
        return asset, media, None
    media_dir = work / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    normalized_mp4 = media_dir / "normalized-source.mp4"
    meta_path = media_dir / "normalized-source.json"
    saved_meta = read_result(meta_path)
    if (
        normalized_mp4.is_file()
        and normalized_mp4.stat().st_size > 0
        and saved_meta.get("original_source") == asset
        and saved_meta.get("target_size") == [target_w, target_h]
        and saved_meta.get("sha256") == digest(normalized_mp4)
    ):
        norm_asset = {"path": str(normalized_mp4), "sha256": saved_meta["sha256"]}
        manifest, _ = probe_asset(norm_asset, media_dir)
        norm_media = read_result(manifest)
        return norm_asset, norm_media, {"status": "reused", "path": str(normalized_mp4), "size": [target_w, target_h]}

    print(
        f"🚧 [PrepareInput-SAR] 检测到非方形像素源片，开始规范化为方形像素 "
        f"sar={media['video'].get('sample_aspect_ratio')} target={target_w}x{target_h}",
        file=sys.stderr,
        flush=True,
    )
    with tempfile.TemporaryDirectory(dir=media_dir) as tmp:
        staged = Path(tmp) / normalized_mp4.name
        command = [
            "ffmpeg", "-y", "-v", "error", "-nostdin",
            "-i", str(source_input),
            "-vf", f"scale={target_w}:{target_h}:flags=lanczos,setsar=1",
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart",
            str(staged),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if result.returncode != 0 or not staged.is_file() or not staged.stat().st_size:
            raise ValueError(f"非方形像素源片规范化失败：{result.stderr.strip()[:240]}")
        staged.replace(normalized_mp4)

    norm_sha = digest(normalized_mp4)
    norm_asset = {"path": str(normalized_mp4), "sha256": norm_sha}
    manifest, _ = probe_asset(norm_asset, media_dir)
    norm_media = read_result(manifest)
    save_json(manifest, {**norm_media, "original_source": asset})
    save_json(meta_path, {
        "original_source": asset,
        "target_size": [target_w, target_h],
        "sha256": norm_sha,
        "path": str(normalized_mp4),
    })
    print(
        f"✅ [PrepareInput-SAR] 方形像素源片规范化完成 path={normalized_mp4.name} size={target_w}x{target_h}",
        file=sys.stderr,
        flush=True,
    )
    return norm_asset, read_result(manifest), {"status": "normalized", "path": str(normalized_mp4), "size": [target_w, target_h]}


def prepare(work, asset, mode, language, wait_seconds, separate_scene="Narrate"):
    deadline = time.monotonic() + wait_seconds + 90
    event(work, "probe_started")
    results = {"probe": probe(work, asset, wait_seconds=wait_seconds, deadline=deadline)}
    event(work, "probe_finished", status=results["probe"]["status"])
    if results["probe"]["status"] != "completed":
        return {"status": results["probe"]["status"], "steps": results}
    media = read_result(Path(results["probe"]["result_file"]))
    duration = media.get("duration")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        return {"status": "error", "code": "invalid_duration", "steps": results,
                "next_action": "确认源素材的实际时长后再提交识别任务。"}
    for_erasure = mode not in ("translation", "subtitles")
    # 完整译制模式先将非方形像素源片规范化为 SAR 1:1，确保 OCR 与擦除坐标系严格一致。
    if for_erasure:
        try:
            asset, media, norm_info = ensure_square_pixel_source(work, asset, media)
            if norm_info:
                results["square_pixel_normalization"] = norm_info
                event(work, "square_pixel_normalized", size="x".join(map(str, norm_info["size"])))
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            return {"status": "error", "code": "square_pixel_normalization_failed",
                    "message": str(error), "steps": results}
    try:
        validate_media(media, for_erasure=for_erasure)
    except (ValueError, KeyError, TypeError) as error:
        return {"status": "error", "code": "unsupported_media", "message": str(error), "steps": results}
    source_input = asset.get("url") or asset.get("path")
    url = ["--video-url", source_input]
    asr = ["video", "asr-subtitles", *url, "--enable-speaker-info", "--enable-confidence"]
    if language:
        asr.extend(["--language", language])
    jobs = {"asr": ("asr-subtitles", asr),
            "ocr": ("video-ocr", ["video", "video-ocr", *url, "--mode", "Detailed"])}
    audio = media.get("audio")
    has_audio = (media.get("has_audio", audio is not None) and isinstance(audio, dict)
                 and all(str(audio.get(k, "")).replace(".", "", 1).isdigit()
                         and float(audio[k]) > 0 for k in ("sample_rate", "channels")))
    if not has_audio:
        return {"status": "error", "code": "no_audio_track", "steps": results,
                "next_action": "源片没有可确认的有效音轨，退出翻译；请提供包含音轨的视频。"}
    # 完整配音模式并发分离人声与背景轨，供 SeedAudio 本地混音复用。
    if mode == "dubbing":
        jobs["separate-voice"] = ("separate-voice", [
            "audio", "separate-voice", *url, "--scene", separate_scene, "--output-format", "wav",
        ])

    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        futures = {}
        for name, (kind, command) in jobs.items():
            if name in RECOGNITION_LIMITS:
                futures[name] = executor.submit(prepare_recognition, work, asset, media, name, kind,
                                                command, wait_seconds, deadline)
            else:
                futures[name] = executor.submit(prepare_task, work, name, kind, command, wait_seconds, deadline)
        for name, future in futures.items():
            try:
                results[name] = future.result()
                event(work, "step_finished", step=name, status=results[name]["status"])
            except OSError:
                results[name] = {"status": "error", "code": "local_task_io_failed",
                                 "next_action": "检查此步骤的文件权限和空间后续跑。"}

    sep = results.get("separate-voice")
    if results["probe"]["status"] == "completed" and sep and sep["status"] == "completed":
        manifest = Path(results["probe"]["result_file"])
        sep_data = read_result(Path(sep["result_file"]))
        expected_sep = {
            "task_id": sep["task_id"],
            "scene": separate_scene,
            "background_audio_url": sep_data.get("background_audio_url") or sep_data.get("audio_url"),
            "vocals_audio_url": sep_data.get("vocals_audio_url"),
        }
        current_manifest = read_result(manifest)
        if current_manifest.get("separated_audio") != expected_sep:
            save_json(manifest, {**current_manifest, "separated_audio": expected_sep})
            event(work, "separated_audio_registered", task_id=sep["task_id"])

    return {"status": combined_status(results.values()), "steps": results}


def _prepare_in_workspace(args):
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    checkpoint = work / "input-preparation.json"
    event(work, "lock_acquired")
    asset = source_asset(args.source, args.source_url)
    event(work, "source_ready")
    if not (asset.get("url") or asset.get("path")):
        return {"status": "error", "code": "source_input_missing",
                "next_action": "请传入有效的本地原片路径或 HTTP(S) URL。"}
    binding = {"source": asset, "mode": args.mode, "asr_language": args.asr_language,
               "separate_scene": args.separate_scene}
    if checkpoint.exists():
        if read_result(checkpoint) != binding:
            return {"status": "error", "code": "input_mismatch", "state_file": str(checkpoint),
                    "next_action": "使用原参数续跑，或为新的输入使用新的工作目录。"}
    else:
        task_dirs = [(work, ("asr", "ocr", "separate-voice", "extract-audio", "probe-cloud"))]
        for name in RECOGNITION_LIMITS:
            task_dirs.extend((part, (name, "trim", "probe-cloud"))
                             for part in (work / "recognition" / name).glob("[0-9][0-9][0-9][0-9]"))
        if any((directory / f"{name}-{step}.json").exists()
               or any(directory.glob(f"{name}-{step}-calls/call-*/stdout.json"))
               for directory, names in task_dirs for name in names
               for step in ("submit", "query", "result", "task")):
            return {"status": "error", "code": "existing_task_records",
                    "next_action": "按原任务记录续查，或为新的运行使用新的工作目录。"}
        save_json(checkpoint, binding)
    receipt = prepare(work, asset, args.mode, args.asr_language, args.wait_seconds,
                      separate_scene=args.separate_scene)
    receipt["state_file"] = str(checkpoint)
    if receipt["status"] == "waiting":
        receipt.setdefault("next_action", "用同一工作目录和原参数续查未完成任务；收齐全部准备结果后再交叉核对 ASR、OCR 并处理内容。")
    return receipt


def prepare_in_workspace(args):
    work = args.work_dir.resolve()
    work.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex
    event(work, "started", run_id=run_id)
    with (work / '.input-preparation.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "waiting", "code": "in_progress", "run_id": run_id,
                    "next_action": "等待当前素材准备进程返回。"}
        try:
            receipt = _prepare_in_workspace(args)
        except StateError as error:
            receipt = {"status": "error", **error.issue,
                       "next_action": "修复该文件或恢复原任务状态；禁止通过清空记录重新提交。"}
        except (OSError, ValueError, KeyError, TypeError) as error:
            receipt = {"status": "error", "code": "local_preparation_failed", "error_type": type(error).__name__,
                       "next_action": "检查本地状态和事件记录后，用原参数续跑。"}
        receipt.update(run_id=run_id, pid=os.getpid())
        run_directory = work / 'preparation-runs' / run_id
        run_directory.mkdir(parents=True)
        receipt_path = run_directory / 'receipt.json'
        receipt['receipt_file'] = str(receipt_path)
        save_json(receipt_path, receipt)
        save_json(work / 'preparation-receipt.json', receipt)
        event(work, "receipt_saved", run_id=run_id, status=receipt['status'], receipt_file=str(receipt_path))
        return receipt


def saved_preparation_receipt(work):
    with (work / '.input-preparation.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "waiting", "code": "in_progress",
                    "next_action": "准备进程仍在运行，先取回原 Shell 会话结果。"}
        path = work / 'preparation-receipt.json'
        try:
            receipt = read_json(path, object_only=True)
        except StateError as original_error:
            if original_error.issue['code'] not in ('json_missing', 'json_invalid', 'json_wrong_type'):
                raise
            receipts = sorted((work / 'preparation-runs').glob('*/receipt.json'),
                              key=lambda candidate: candidate.stat().st_mtime_ns, reverse=True)
            for candidate in receipts:
                try:
                    receipt = read_json(candidate, object_only=True)
                except StateError:
                    continue
                if receipt.get('run_id') == candidate.parent.name and receipt.get('status') in ('completed', 'waiting', 'error'):
                    save_json(path, receipt)
                    break
            else:
                raise original_error
        return {**receipt, "recovered_receipt": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?")
    parser.add_argument("--source-url")
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--mode", choices=("dubbing", "subtitles", "translation"), default="dubbing")
    parser.add_argument("--separate-scene", default="Narrate", help="人声分离场景（如 Narrate 或 Drama）")
    parser.add_argument("--asr-language")
    parser.add_argument("--wait-seconds", type=int, default=120)
    parser.add_argument("--receipt-only", action="store_true", help="Read the saved receipt without submitting or querying tasks")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    if not args.receipt_only and not args.source:
        parser.error("准备素材须提供 source")
    if args.wait_seconds < 0:
        parser.error("--wait-seconds 须为非负秒数")
    try:
        receipt = saved_preparation_receipt(args.work_dir.resolve()) if args.receipt_only else prepare_in_workspace(args)
    except StateError as error:
        receipt = {"status": "error", **error.issue}
    except (OSError, ValueError, KeyError, TypeError):
        receipt = {"status": "error", "code": "local_preparation_failed",
                   "next_action": "检查输入及工作目录后，用原参数续跑。"}
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
    if args.work_dir.is_dir():
        event(args.work_dir, "stdout_written", run_id=receipt.get("run_id"), status=receipt["status"])
    return int(receipt["status"] == "error")


if __name__ == "__main__":
    raise SystemExit(main())
