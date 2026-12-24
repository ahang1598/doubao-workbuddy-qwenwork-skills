#!/usr/bin/env python3
"""Poll an accepted task in bounded rounds without imposing a task deadline."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


ROUND_SECONDS = 240
PENDING = {"running", "queued"}
FAILED = {"failed", "canceled", "cancelled"}
TERMINAL = {"completed", *FAILED}
AUTH_ERRORS = {"401", "403", "unauthorized", "forbidden", "auth_required",
               "invalid_api_key", "permission_denied"}


class QueryError(Exception):
    def __init__(self, code, *, blocked=False):
        super().__init__(code)
        self.blocked = blocked


def describe_round(receipt):
    action = receipt["next_action"]
    if action == "continue":
        progress = receipt.get("estimated_progress_percent")
        summary = "处理进度暂不可用" if progress is None else f"处理进度 {progress}%"
        return summary + "。请立即用原命令前台续查一轮。"
    if action == "blocked" and "max_video_count" in receipt:
        return f"视频数量超过 {receipt['max_video_count']} 个。请按原顺序拆批，每批使用独立目录。"
    return {
        "completed": "处理进度 100%。请读取结果链接并下载原始结果。",
        "failed": "请报告任务的实际失败或取消状态，以及可用的错误信息。",
        "blocked": "请报告阻塞原因。提交受理不明时，请保留回执并核实受理状态。",
        "expired": "新任务也已达到等待上限。请停止本地轮询，报告两个任务 ID 和最后确认的状态。",
        "split_required": "视频总时长超过 300 分钟。请按原顺序拆批，每批使用独立目录。",
        "busy": "同目录已有调用在执行。请等它结束，再用原命令前台续查。",
    }[action]


def agent_receipt(receipt):
    if receipt["next_action"] == "continue" and receipt.get("status") != "submitted":
        fields = ("next_action", "task_id", "status", "estimated_progress_percent", "query_error")
        output = {field: receipt[field] for field in fields if field in receipt}
    else:
        output = dict(receipt)
    output["message"] = describe_round(receipt)
    return output


def write_status(output, receipt):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent,
                                     prefix=output.name + ".", delete=False) as target:
        temporary = Path(target.name)
        try:
            json.dump(receipt, target, ensure_ascii=False, indent=2)
            target.write("\n")
            target.close()
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


def query_task(task_id, timeout):
    # Single queries only: CLI polling flags must not control the round deadline.
    try:
        process = subprocess.Popen(
            ["mediakit-cli", "shared", "query-task", f"--task-id={task_id}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", start_new_session=os.name == "posix",
            env={**os.environ, "MEDIAKIT_SURFACE": "skill",
                 "MEDIAKIT_RUNTIME": os.environ.get("MEDIAKIT_RUNTIME") or "unknown"},
        )
    except OSError as error:
        raise QueryError("cli_unavailable", blocked=True) from error
    try:
        stdout, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        # The npm CLI wrapper may spawn a binary; stop the entire query group.
        if os.name == "posix":
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            process.kill()
        process.communicate()
        raise QueryError("query_timeout") from error
    try:
        response = json.loads(stdout)
    except json.JSONDecodeError as error:
        raise QueryError("invalid_query_response") from error
    if not isinstance(response, dict):
        raise QueryError("invalid_query_response")
    if response.get("task_id") not in (None, task_id):
        raise QueryError("task_id_mismatch", blocked=True)
    status = response.get("status")
    if isinstance(status, str) and status in TERMINAL:
        return response
    error = response.get("error")
    code = error.get("code") if isinstance(error, dict) else None
    if str(code).lower() in AUTH_ERRORS:
        raise QueryError("query_auth_failed", blocked=True)
    if process.returncode or error is not None or response.get("success") is False:
        raise QueryError("query_failed")
    if not isinstance(status, str) or status not in PENDING:
        raise QueryError("unknown_task_status")
    return response


def poll_round(task_id, output, *, round_seconds=ROUND_SECONDS, interval=10, query_timeout=20,
               expires_at_ns=None):
    deadline = time.monotonic() + round_seconds
    receipt = {"task_id": task_id, "next_action": "continue", "status": None, "attempts": 0}
    if output.exists():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if not isinstance(previous, dict) or previous.get("task_id") != task_id:
            raise ValueError("轮询回执属于其他任务，请使用对应任务的回执路径")
        if previous.get("next_action") in {"completed", "failed"} and previous.get("status") in TERMINAL:
            return previous
        # Keep the last confirmed state if a later query temporarily fails.
        receipt["status"] = previous.get("status")
        if "result" in previous:
            receipt["result"] = previous["result"]
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return receipt
        receipt["attempts"] += 1
        # A request sent before the cutoff can still report a pre-cutoff status.
        past_deadline = expires_at_ns is not None and time.time_ns() >= expires_at_ns
        try:
            result = query_task(task_id, min(query_timeout, remaining))
            receipt.update(status=result["status"], result=result)
            receipt.pop("query_error", None)
            if result["status"] in TERMINAL:
                receipt["next_action"] = "completed" if result["status"] == "completed" else "failed"
            elif past_deadline and result.get("task_id") == task_id:
                receipt["next_action"] = "deadline"
        except QueryError as error:
            receipt["query_error"] = str(error)
            if error.blocked:
                receipt["next_action"] = "blocked"
        write_status(output, receipt)
        if receipt["next_action"] != "continue":
            return receipt
        remaining = deadline - time.monotonic()
        if remaining > 0:
            if expires_at_ns is not None and not past_deadline:
                remaining = min(remaining, max(0, (expires_at_ns - time.time_ns()) / 1e9))
            time.sleep(min(interval, remaining))


def main():
    parser = argparse.ArgumentParser(description="按原任务 ID 持续查询，每轮返回明确的后续动作")
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--output", required=True, type=Path, help="轮询回执；续查沿用同一路径")
    parser.add_argument("--round-seconds", type=float, default=ROUND_SECONDS, help="本轮查询预算，不是任务总时限")
    args = parser.parse_args()
    if not args.task_id.strip() or not 0 < args.round_seconds <= ROUND_SECONDS:
        parser.error(f"task-id 不能为空，round-seconds 必须大于 0 且不超过 {ROUND_SECONDS}")
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        receipt = poll_round(args.task_id, args.output, round_seconds=args.round_seconds)
    except (OSError, ValueError) as error:
        print(f"轮询回执错误：{error}", file=sys.stderr)
        return 1
    print(json.dumps(agent_receipt(receipt), ensure_ascii=False))
    return 1 if receipt["next_action"] in {"failed", "blocked"} else 0


if __name__ == "__main__":
    sys.exit(main())
