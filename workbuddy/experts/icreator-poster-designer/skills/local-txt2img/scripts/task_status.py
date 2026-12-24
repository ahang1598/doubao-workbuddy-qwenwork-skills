# -*- coding: utf-8 -*-
"""后台任务的状态文件: provision.py 写, status.py 读并渲染成一行进度。

与上游 1.0.23 的 progress-status.ps1 / status.ps1 同一套约定, 改为纯标准库 Python:
  状态文件  %USERPROFILE%\\.openvino\\tasks\\local-txt2img\\<tool>.json
  轮询记录  同目录 <tool>.polled (只有 status.py 写, 后台任务从不碰它)

后台任务只写原始进度数据(step/steps/step_name/step_elapsed_s, 或
done_bytes/total_bytes/speed_bps/eta_s), 进度行统一在 format_progress_line 里渲染:
   40%|████████░░░░░░░░░░░░| 2/5 [Install dependencies... 95 s elapsed]
   42%|████████░░░░░░░░░░░░| 1.2G/2.8G [Download model 3.5MB/s, 7:30 left]
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

SKILL_NAME = "local-txt2img"
HOME = Path(os.environ.get("USERPROFILE") or Path.home())
TASK_DIR = HOME / ".openvino" / "tasks" / SKILL_NAME
BAR_WIDTH = 20


def status_file(tool):
    return TASK_DIR / ("%s.json" % tool)


def polled_file(tool):
    return TASK_DIR / ("%s.polled" % tool)


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def write_json_atomic(path, data):
    """写临时文件再替换; 读方此刻可能正开着文件, Windows 上替换会失败, 短暂重试。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("%s.%d.tmp" % (path.name, os.getpid()))
    text = json.dumps(data, ensure_ascii=False)
    for _ in range(20):
        try:
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, path)
            return True
        except OSError:
            time.sleep(0.05)
    try:
        tmp.unlink()
    except OSError:
        pass
    return False


class StatusWriter:
    """后台任务一侧: 把字段合并进状态文件, 每次都盖上 updated_at。"""

    def __init__(self, tool):
        self.tool = tool
        self.path = status_file(tool)
        self.state = {}

    def start(self, **fields):
        self.state = {"tool": self.tool, "status": "running", "pid": os.getpid(),
                      "started_at": now_iso()}
        self.update(**fields)

    def update(self, **fields):
        self.state.update(fields)
        if self.state.get("status") == "success":
            self.state["progress"] = 100
        self.state["updated_at"] = now_iso()
        write_json_atomic(self.path, self.state)


def run_id(state):
    if not state or not state.get("pid"):
        return None
    return "%s|%s" % (state.get("pid"), state.get("started_at"))


def pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            # 拒绝访问说明进程在(属于别的用户/更高权限); 其余视为不存在
            return ctypes.get_last_error() == 5
        try:
            code = wintypes.DWORD()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def running_elsewhere(tool):
    """同一工具已有一个仍在运行的后台实例时返回它的状态, 否则 None。"""
    state = read_json(status_file(tool))
    if (state and state.get("status") == "running" and state.get("pid") != os.getpid()
            and pid_alive(state.get("pid"))):
        return state
    return None


# ------------------------------------------------------------------ 渲染进度行
def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def short_bytes(n):
    n = float(n or 0)
    for unit, size in (("G", 1024 ** 3), ("M", 1024 ** 2), ("K", 1024)):
        if n >= size:
            return ("%.1f" % (n / size)).rstrip("0").rstrip(".") + unit
    return "%dB" % int(n)


def clock(seconds):
    total = int(round(float(seconds or 0)))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return "%d:%02d:%02d" % (hours, minutes, secs)
    return "%d:%02d" % (minutes, secs)


def _limit(text, n=48):
    return text if len(text) <= n else text[:n - 1] + "…"


def format_progress_line(o):
    """一行 tqdm 风格的文字进度; 运行中永远不显示 100%。"""
    status = o.get("status")
    parts = []

    p = None
    if status == "success":
        p = 100.0
    elif _num(o.get("progress")):
        p = max(0.0, min(100.0, float(o["progress"])))
    if p is not None:
        if status == "success":
            shown, filled = 100, BAR_WIDTH
        else:
            shown = min(99, int(p)) if status == "running" else int(p)
            filled = int(BAR_WIDTH * p / 100.0)
        # 空白部分用浅色块而不是空格: markdown 会合并连续空格, 比例就看错了
        parts.append("%3d%%|%s%s|" % (shown, "█" * filled, "░" * (BAR_WIDTH - filled)))

    if _num(o.get("total_bytes")) and o["total_bytes"] > 0:
        done = o["total_bytes"] if status == "success" else (o.get("done_bytes") if _num(o.get("done_bytes")) else 0)
        parts.append("%s/%s" % (short_bytes(done), short_bytes(o["total_bytes"])))
    elif _num(o.get("done_bytes")):
        parts.append("%s downloaded" % short_bytes(o["done_bytes"]))
    elif _num(o.get("steps")) and o["steps"] > 0:
        step = o["steps"] if status == "success" else (o.get("step") if _num(o.get("step")) else 0)
        parts.append("%d/%d" % (step, o["steps"]))

    if status == "success":
        label = str(o.get("step_name") or o.get("message") or "Done")
    elif status == "error":
        label = "Failed: " + str(o.get("message") or "")
    else:
        name = str(o.get("step_name") or o.get("message") or "")
        extras = []
        if _num(o.get("speed_bps")) and o["speed_bps"] > 0:
            extras.append("%sB/s" % short_bytes(o["speed_bps"]))
        if _num(o.get("eta_s")):
            extras.append("%s left" % clock(o["eta_s"]))
        if extras:
            label = name + " " + ", ".join(extras)
        else:
            label = name + "..."
            if _num(o.get("step_elapsed_s")):
                label += " %d s elapsed" % int(o["step_elapsed_s"])
    parts.append("[%s]" % _limit(label))
    return " ".join(parts)
