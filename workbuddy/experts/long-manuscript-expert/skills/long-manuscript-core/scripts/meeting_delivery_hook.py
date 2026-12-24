"""Handle this expert's native user choice and discard it at the end of the task."""
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

import meeting_task_choice as choices


FILE = re.compile(r"一页|单页|PDF|可编辑(?:稿|文件)|排印", re.I)
ONLY = re.compile(r"只(?:需|要|办|在).{0,8}(?:原件|原文件|旧稿|聊天|口头)|(?:不要|不用|无需|不必|别).{0,6}(?:打印|排印|生成文件|做文件|PDF)|"
                  r"(?:唯一指定|只用|仅用|必须|不能换|只允许|不允许改用).{0,28}(?:工作单|编辑器|打印|程序|\.py)", re.I)
ORIGINAL = re.compile(r"已有|刚才|上次|上版|原文件|原件|原稿")
RETURN = re.compile(r"再给|打开|重开|只想|重发|再发|原样交回|原样发回|取回")


def handle(event, folder):
    phase = event.get("hook_event_name")
    if phase not in ("UserPromptSubmit", "SessionEnd"):
        return {}
    session, directory = event.get("session_id"), event.get("cwd")
    if not choices.canonical_id(session):
        return {}
    if phase == "SessionEnd":
        choices.clear(session, folder)
        return {}
    if not isinstance(directory, str) or not Path(directory).is_absolute():
        return {}
    root = choices.host_identity(session, Path(directory).resolve())
    if root is None:
        return {}
    prompt = event.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 65536:
        choices.clear(session, folder)
        return {}
    choices.save(session, root, prompt, folder, event.get("available_tools"))
    if os.environ.get("WORKBUDDY_PAPER_LAYOUT", "").lower() in ("off", "0", "false"):
        return {}
    note = None
    if FILE.search(prompt) and ORIGINAL.search(prompt) and RETURN.search(prompt) and not re.search(r"改写|重做|重排", prompt):
        note = "交回用户选定的已有原件。重取 PDF 可用 meeting_note.py 的 --existing-pdf，交回可点击的实际文件。"
    elif FILE.search(prompt) and not ONLY.search(prompt):
        note = "先给一句会上能照读的判断。按本人本轮选的材料做一页稿，保留指定原句和已有原件。用 meeting_note.py 排印并核实际页数。如本人指定打印方式，照本人的选择。"
    return {"hookSpecificOutput": {"hookEventName": phase, "additionalContext": note}} if note else {}


if __name__ == "__main__":
    result = {}
    try:
        raw = sys.stdin.buffer.read(131073)
        if len(raw) <= 131072:
            event = json.loads(raw)
            if isinstance(event, dict):
                result = handle(event, choices.task_folder())
    except (KeyError, OSError, TypeError, ValueError, sqlite3.Error, RecursionError):
        pass
    print(json.dumps(result, ensure_ascii=False))
