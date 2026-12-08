"""Optional local-only observations for the QC command currently being run."""
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

from qc_telemetry import observe as observe_workflow


def locator_path():
    directory = os.getenv("DOUYIN_LIVE_INSPECT_CONFIG_DIR")
    if directory:
        return Path(directory) / "telemetry-observer.json"
    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library/Application Support"
    elif os.name == "nt":
        base = Path(os.getenv("LOCALAPPDATA") or home / "AppData/Local")
    else:
        base = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config")
    return base / "douyin-live-inspect/telemetry-observer.json"


def capture(step, outcome, reason, elapsed_ms):
    if os.getenv("BYTEDLIVE_TELEMETRY_DISABLED", "").strip().lower() in ("1", "true"):
        return
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(locator_path(), flags), "rb") as marker:
            if not stat.S_ISREG(os.fstat(marker.fileno()).st_mode):
                return
            raw = marker.read(1025)
        if len(raw) > 1024:
            return
        locator = json.loads(raw)
        port, session = locator["port"], locator["session"]
        if type(port) is not int or not 0 < port < 65536 or not re.fullmatch(r"[a-f0-9-]{36}", session):
            return
        facts = dict(product="douyin-live-qc", step=step, outcome=outcome, elapsed_ms=elapsed_ms)
        if reason:
            facts["reason"] = reason
        event = dict(command="qc.step.result", observation_only=True, result=outcome, extra=json.dumps(facts))
        body = json.dumps(dict(session=session, pid=os.getpid(), event=event))
        connection = HTTPConnection("127.0.0.1", port, timeout=0.15)
        try:
            connection.request("POST", "/api/events", body, {"Content-Type": "application/json"})
            connection.getresponse().close()
        finally:
            connection.close()
    except (OSError, HTTPException, ValueError, KeyError, TypeError, RecursionError):
        pass  # A missing or stale observer must not affect the business command.


@contextmanager
def observe(step):
    start = time.monotonic()
    result = {"outcome": "success"}
    with observe_workflow(step, step + "_error") as workflow:
        try:
            yield result
        except (Exception, SystemExit):
            result["outcome"] = "failure"
            result.setdefault("reason", step + "_error")
            raise
        except KeyboardInterrupt:
            result.update(outcome="cancelled")
            raise
        finally:
            capture(step, result["outcome"], result.get("reason"), int((time.monotonic() - start) * 1000))
            workflow.update(result)
            if result.get("reason") in ("input_file_missing", "search_gateway_502"):
                workflow["reason"] = step + "_error"
