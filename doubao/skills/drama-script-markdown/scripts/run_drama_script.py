#!/usr/bin/env python3
"""Submit and follow a batch, allowing one new task after a confirmed deadline."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from poll_drama_script import ROUND_SECONDS, agent_receipt, poll_round, write_status
from submit_drama_script import MAX_VIDEO_COUNT, VideoCountExceeded, build_command, read_submission, submit


NANOSECONDS = 1_000_000_000
MAX_BATCH_SECONDS = 300 * 60
RTF = 5
LEGACY_RTF = 3


def probe_json(command):
    try:
        process = subprocess.run(
            command,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=8, check=True,
        )
        result = json.loads(process.stdout, parse_float=Decimal)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}
    return result if isinstance(result, dict) else {}


def metadata_duration(container, video_stream):
    if not isinstance(video_stream, dict):
        return None
    durations = []
    for stream in (container, video_stream):
        value = stream.get("duration") if isinstance(stream, dict) else None
        if type(value) not in (int, Decimal, str):
            continue
        try:
            seconds = Decimal(value)
        except InvalidOperation:
            continue
        if seconds.is_finite() and seconds > 0:
            durations.append(seconds)
    # Media with streams of unequal length must get at least the container's window.
    return max(durations, default=None)


def probe_duration(url):
    metadata = probe_json(
        ["mediakit-cli", "--local", "video", "probe-video-metadata", f"--video-url={url}"]
    )
    payload = metadata.get("result", metadata)
    if isinstance(payload, dict):
        duration = metadata_duration(payload.get("format_meta"), payload.get("video_stream_meta"))
        if duration is not None:
            return duration
    metadata = probe_json([
        "ffprobe", "-v", "error", "-protocol_whitelist", "http,https,tcp,tls,crypto",
        "-show_entries", "format=duration:stream=codec_type,duration", "-of", "json", "-i", url,
    ])
    streams = metadata.get("streams")
    if not isinstance(streams, list):
        return None
    videos = [stream for stream in streams if isinstance(stream, dict) and stream.get("codec_type") == "video"]
    durations = [metadata_duration(metadata.get("format"), stream) for stream in videos]
    return max((duration for duration in durations if duration is not None), default=None)


def probe_durations(urls):
    # Keep the worst-case probe time bounded even for 100 inputs.
    with ThreadPoolExecutor(max_workers=8) as workers:
        return list(workers.map(probe_duration, urls))


def add_progress(receipt, accepted_at_ns, duration_seconds, budget, failed_probes):
    elapsed_ns = max(0, time.time_ns() - accepted_at_ns)
    submitted_at = datetime.fromtimestamp(accepted_at_ns / NANOSECONDS, timezone.utc)
    progress = None
    if receipt["next_action"] == "completed":
        progress = 100
    elif receipt["next_action"] == "continue" and budget is not None:
        progress = min(99, elapsed_ns * 100 // budget)
    receipt.update(
        submitted_at=submitted_at.isoformat(timespec="milliseconds"),
        input_total_duration_seconds=duration_seconds,
        estimated_processing_seconds=budget / NANOSECONDS if budget is not None else None,
        elapsed_seconds=elapsed_ns // NANOSECONDS,
        estimated_progress_percent=progress,
    )
    if failed_probes:
        receipt["duration_probe_failed_count"] = failed_probes
    return receipt


def run_round(request, directory, round_seconds):
    build_command(request)
    request_hash = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
    state_path = directory / "task-budget.json"
    first_submit = directory / "submit.json"
    retry_submit = directory / "retry-submit.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or state.get("request_hash") != request_hash:
            raise ValueError("该工作目录已绑定原提交参数，请按原 request.json 续查")
        budget = state["wait_ns"]
        if budget is not None and (type(budget) is not int or budget <= 0):
            raise ValueError("任务等待预算无效，请保留原回执并核查状态")
        if "input_total_duration_seconds" not in state:
            # Legacy state stored only ceil(3 × input seconds × NANOSECONDS).
            duration_seconds = budget / (LEGACY_RTF * NANOSECONDS) if budget is not None else None
            if budget is not None:
                budget = (budget * RTF + LEGACY_RTF - 1) // LEGACY_RTF
            state.update(wait_ns=budget, input_total_duration_seconds=duration_seconds)
            write_status(state_path, state)
        else:
            duration_seconds = state["input_total_duration_seconds"]
        failed_probes = state.get("duration_probe_failed_count")
    else:
        if first_submit.exists() or retry_submit.exists():
            raise ValueError("已有提交回执，请读取原任务 ID 续查")
        durations = probe_durations(request["video_urls"])
        failed_probes = durations.count(None)
        known_seconds = sum(duration for duration in durations if duration is not None)
        if known_seconds > MAX_BATCH_SECONDS:
            return {
                "next_action": "split_required",
                "video_durations_seconds": [str(value) if value is not None else None for value in durations],
            }
        budget = None
        duration_seconds = None
        if not failed_probes:
            budget = int((RTF * known_seconds * NANOSECONDS).to_integral_value(rounding=ROUND_CEILING))
            duration_seconds = float(known_seconds)
        write_status(state_path, {
            "request_hash": request_hash, "wait_ns": budget,
            "input_total_duration_seconds": duration_seconds,
            "duration_probe_failed_count": failed_probes,
        })

    if not first_submit.exists():
        if retry_submit.exists():
            raise ValueError("缺少原任务提交回执，请恢复工作目录并核查状态")
        task_id = submit(request, first_submit, echo=False)["task_id"]
        receipt = {"next_action": "continue", "task_id": task_id, "status": "submitted", "wait_ns": budget}
        return add_progress(receipt, first_submit.stat().st_mtime_ns, duration_seconds, budget, failed_probes)

    original_id = read_submission(first_submit)["task_id"]
    retrying = retry_submit.exists()
    if retrying:
        try:
            task_id = read_submission(retry_submit)["task_id"]
        except (OSError, ValueError) as error:
            return {"next_action": "blocked", "task_id": original_id, "retry_attempted": True,
                    "detail": f"新任务受理状态未确认。{error}"}
        if task_id == original_id:
            return {"next_action": "blocked", "task_id": original_id, "retry_attempted": True,
                    "detail": "MediaKit 返回了原任务 ID，未确认创建新任务"}
    else:
        task_id = original_id

    accepted_receipt = retry_submit if retrying else first_submit
    # The CLI writes a valid task ID only after the server accepts the task.
    accepted_at_ns = accepted_receipt.stat().st_mtime_ns
    expires_at_ns = accepted_at_ns + budget if budget is not None else None
    poll_path = directory / ("retry-poll.json" if retrying else "poll.json")
    receipt = poll_round(task_id, poll_path, round_seconds=round_seconds, expires_at_ns=expires_at_ns)
    if retrying:
        receipt["original_task_id"] = original_id
        if receipt["next_action"] == "deadline":
            receipt["next_action"] = "expired"
        return add_progress(receipt, accepted_at_ns, duration_seconds, budget, failed_probes)
    if receipt["next_action"] != "deadline":
        return add_progress(receipt, accepted_at_ns, duration_seconds, budget, failed_probes)

    # A new job has a distinct key. The same original task always gives the same retry key.
    token = hashlib.sha256(f"drama-script-deadline:{original_id}".encode()).hexdigest()
    if token == request.get("client_token"):
        token = hashlib.sha256(f"drama-script-deadline:retry:{original_id}".encode()).hexdigest()
    try:
        new_id = submit({**request, "client_token": token}, retry_submit, echo=False)["task_id"]
    except (OSError, ValueError) as error:
        return {"next_action": "blocked", "task_id": original_id, "status": receipt["status"],
                "retry_attempted": True, "detail": str(error)}
    if new_id == original_id:
        return {"next_action": "blocked", "task_id": original_id, "status": receipt["status"],
                "retry_attempted": True, "detail": "MediaKit 返回了原任务 ID，未确认创建新任务"}
    return add_progress({
        "next_action": "continue", "task_id": new_id, "original_task_id": original_id,
        "status": "submitted", "wait_ns": budget,
    }, retry_submit.stat().st_mtime_ns, duration_seconds, budget, failed_probes)


def main():
    parser = argparse.ArgumentParser(description="按固定工作目录续查剧本还原任务")
    parser.add_argument("request", type=Path)
    parser.add_argument("--round-seconds", type=float, default=ROUND_SECONDS)
    args = parser.parse_args()
    if not 0 < args.round_seconds <= ROUND_SECONDS:
        parser.error(f"round-seconds 必须大于 0 且不超过 {ROUND_SECONDS}")
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        request_path = args.request.resolve(strict=True)
        request = json.loads(request_path.read_text(encoding="utf-8-sig"))
        with (request_path.parent / ".drama-script.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                result = {"next_action": "busy"}
            else:
                result = run_round(request, request_path.parent, args.round_seconds)
    except VideoCountExceeded as error:
        result = {"next_action": "blocked", "detail": str(error), "max_video_count": MAX_VIDEO_COUNT}
    except (OSError, ValueError, KeyError) as error:
        result = {"next_action": "blocked", "detail": str(error)}
    print(json.dumps(agent_receipt(result), ensure_ascii=False))
    return int(result["next_action"] in {"failed", "blocked", "expired", "split_required"})


if __name__ == "__main__":
    sys.exit(main())
