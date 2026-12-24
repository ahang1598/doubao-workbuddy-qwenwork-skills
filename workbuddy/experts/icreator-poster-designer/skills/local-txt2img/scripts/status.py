#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""查询后台运行的 provision.py 的进度(获取其进度和结果的唯一方式)。

用法:
    python scripts/status.py [--tool provision] [--wait 8]

只打印一行 JSON: 任务的最新状态, 外加 progress_line(给用户看的一行文字进度)和 ui 提示。
退出码: 0 进行中或成功, 1 出错, 2 参数错误。

何时返回(与上游 status.ps1 一致):
- 一次运行的首次查询(或上一个轮询方已离开, 即超过 wait+30 秒没有返回过): 状态文件一出现就返回。
- 之后的查询: 每 --wait 秒返回一次; 遇到终态或后台进程已退出时立即返回。
- 上一次运行的终态已经报告过时, 视为旧结果, 等新运行写出状态文件, 最多 10 秒。
"""

import argparse
import json
import sys
import time
from datetime import datetime

import task_status as ts

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

TOOLS = ("provision",)
MISSING_SECONDS = 10
READY_TEXT = {"provision": "运行环境和模型已就绪"}


def emit(obj, code):
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(code)


def parse_iso(s):
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="查询 local-txt2img 后台任务进度")
    ap.add_argument("--tool", default="provision")
    ap.add_argument("--wait", type=float, default=8.0)
    args = ap.parse_args()
    tool = args.tool
    if tool not in TOOLS:
        emit({"tool": "status", "status": "error", "message": "用法: python scripts/status.py --tool provision",
              "error": {"code": "INVALID_ARGS", "detail": "unknown tool: %s" % tool}}, 2)

    wait = max(0.0, args.wait)
    poller_gone = wait + 30
    status_path = ts.status_file(tool)
    polled_path = ts.polled_file(tool)
    polled = ts.read_json(polled_path) or {}

    def fresh(state):
        """已报告过终态的那次运行算旧结果: 新运行写出状态文件前的查询要等它。"""
        if not state:
            return False
        rid = ts.run_id(state)
        return not (rid and polled.get("run") == rid and polled.get("terminal_reported"))

    def first_poll(state):
        if polled.get("run") != ts.run_id(state) or not polled.get("last_returned_at"):
            return True
        last = parse_iso(polled["last_returned_at"])
        if last is None:
            return True
        return (datetime.now(last.tzinfo) - last).total_seconds() > poller_gone

    start = time.time()
    deadline = start + wait
    missing_deadline = start + min(wait, MISSING_SECONDS)
    is_first = None
    state = ts.read_json(status_path)
    while time.time() < deadline:
        if fresh(state):
            if state.get("status") != "running" or not ts.pid_alive(state.get("pid")):
                break
            if is_first is None:
                is_first = first_poll(state)
            if is_first:
                break
        elif time.time() > missing_deadline:
            break
        time.sleep(0.5)
        state = ts.read_json(status_path)

    if not fresh(state):
        emit({"tool": tool, "status": "error",
              "message": "没有找到 %s 的运行状态; 确认已以宿主后台任务方式启动 python scripts/provision.py" % tool,
              "error": {"code": "TASK_NOT_FOUND", "detail": str(status_path)}}, 1)

    out = dict(state)
    if out.get("status") == "running" and not ts.pid_alive(state.get("pid")):
        out["status"] = "error"
        out["message"] = "%s 进程意外退出" % tool
        out["error"] = {"code": "TASK_DIED", "detail": "pid %s 已不存在; 重新以后台任务启动 provision.py 会从断点继续" % state.get("pid")}
    terminal = out.get("status") != "running"

    ts.write_json_atomic(polled_path, {"run": ts.run_id(state), "last_returned_at": ts.now_iso(),
                                       "terminal_reported": terminal})

    result = out.get("result") or {}
    already = out.get("status") == "success" and result.get("already_present") and tool in READY_TEXT
    out["progress_line"] = READY_TEXT[tool] if already else ts.format_progress_line(out)
    if out.get("status") == "running":
        instruction = ("Reply with only the progress_line line, wrapped in inline code (`...`), and no other text; "
                       "then call this tool again immediately, until status is no longer running.")
    elif out.get("status") == "success":
        instruction = ("Reply with the progress_line sentence as plain text (not a progress bar, no inline code) and no "
                       "other text, then go straight to the next step." if already else
                       "Reply with the progress_line line wrapped in inline code (`...`) and no other text, "
                       "then go straight to the next step.")
    else:
        instruction = ("Reply with the progress_line line wrapped in inline code (`...`), then report message and "
                       "error.detail / error.next to the user.")
    out["ui"] = {"component": "progress_line", "instruction": instruction}
    emit(out, 1 if out.get("status") == "error" else 0)


if __name__ == "__main__":
    main()
