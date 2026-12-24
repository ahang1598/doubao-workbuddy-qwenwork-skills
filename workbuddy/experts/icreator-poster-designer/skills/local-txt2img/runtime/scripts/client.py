"""Short-lived CLI client for the local-txt2img server.

Talks to ``server.py`` over the Windows named pipe ``\\\\.\\pipe\\txt2img``.
Starts a detached server in the background if one is not already running.

Mirrors ``skills/local-computer-use/src/scripts/client.py`` so the
``--continue`` / pending-request protocol behaves identically: when the
first run of the skill needs to download ~2 GB of model weights, the
request is persisted and the caller re-invokes with ``--continue`` until
the model is ready.
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
import time
from multiprocessing.connection import Client
from pathlib import Path

try:
    from colorama import Fore, Style, init as colorama_init
except ImportError:
    print("** Please run 'python scripts/provision.py' to install the local-txt2img python environment firstly. **")
    sys.exit(1)

from model_profile import PROFILE_ENV, resolve_profile

PIPE_ADDRESS = r"\\.\pipe\txt2img"
AUTHKEY = b"txt2img-local"
SKILL_NAME = "local-txt2img"
DOG_PIPE_ADDRESS = r"\\.\pipe\skill-server-dog"
DOG_AUTHKEY = b"skill-server-dog"
DOG_BOOT_TIMEOUT = 30.0
DOG_BOOT_POLL_INTERVAL = 0.3
SERVER_BOOT_TIMEOUT = 60.0
SERVER_BOOT_POLL_INTERVAL = 0.3
DEFAULT_SHUTDOWN_TIMEOUT = 10.0
OPENVINO_ROOT = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".openvino"
PENDING_REQUEST_PATH = OPENVINO_ROOT / "txt2img-pending-request.json"
TEMP_ROOT = OPENVINO_ROOT / "temp"
TEMP_DOG = TEMP_ROOT / "server-dog.py"
TEMP_GET_GPU_MEM = TEMP_ROOT / "get_gpu_mem.py"
TEMP_DIR = TEMP_ROOT / "txt2img"
TEMP_SERVER = TEMP_DIR / "server.py"
TEMP_MODEL_DOWNLOAD = TEMP_DIR / "model_download.py"
TEMP_WATERMARK = TEMP_DIR / "ai_generated_watermark.py"
TEMP_MODEL_PROFILE = TEMP_DIR / "model_profile.py"
MIN_IMAGE_SIDE = 128  # the AI生成 watermark needs at least 128x128
TEMP_INFO_JSON = TEMP_DIR / "info.json"
TEMP_BIN = TEMP_DIR / "bin"
LEGACY_TEMP_SERVER_DOG = TEMP_DIR / "server-dog.py"
DOWNLOAD_WAIT_TIMEOUT = 9 * 60.0
STATUS_POLL_INTERVAL = 2.0
# While a model download is running the status is polled more often so the
# progress line refreshes several times per second of wall clock time.
PROGRESS_POLL_INTERVAL = 0.5
ERROR_RETRY_MAX = 3
ERROR_RETRY_GAP = 5.0
MIN_IMAGE_BYTES = 10 * 1024
ABNORMAL_IMAGE_RETRY_MAX = 3
CLAW_MAP = {
    # Map unique substrings of skill root paths to their corresponding Claw executables, if any.
    ".workbuddy": "WorkBuddy.exe",
    ".openclaw": "openclaw.mjs",
    "Marvis": "Marvis.exe",
    ".trae-cn": "TRAE SOLO CN.exe",
    "Coze": "Coze.exe",
    ".qwenworkcn":"QwenWorkCN.exe",
}


def _configure_stream_encoding(stream) -> None:
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


_configure_stream_encoding(sys.stdout)
_configure_stream_encoding(sys.stderr)
colorama_init()


def _normalize_log_path(log_path: str | None) -> Path | None:
    if not log_path:
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        log_path = f"~/.openvino/log/txt2img-client-py-{timestamp}.log"

    path = Path(log_path).expanduser()
    return path if path.is_absolute() else Path.cwd() / path


def _log_message(log_path: Path | None, message: str) -> None:
    if log_path is None:
        return
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as stream:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            stream.write(f"[{timestamp}] [client pid={os.getpid()}] {message}\n")
    except OSError:
        pass


def _save_pending_request(user_input: str, image_size: str | None, log_path: Path | None) -> None:
    try:
        PENDING_REQUEST_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "input": user_input,
            "image_size": image_size,
            "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "log_path": str(log_path) if log_path is not None else None,
        }
        PENDING_REQUEST_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        _log_message(log_path, f"saved pending request to {PENDING_REQUEST_PATH}")
    except OSError as exc:
        _log_message(log_path, f"failed to save pending request: {exc}")


def _load_pending_request() -> dict | None:
    try:
        text = PENDING_REQUEST_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError:
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or "input" not in data:
        return None
    return data


def _delete_pending_request(log_path: Path | None = None) -> None:
    try:
        PENDING_REQUEST_PATH.unlink()
        _log_message(log_path, f"deleted pending request at {PENDING_REQUEST_PATH}")
    except FileNotFoundError:
        pass
    except OSError as exc:
        _log_message(log_path, f"failed to delete pending request: {exc}")


def _try_connect():
    try:
        return Client(PIPE_ADDRESS, authkey=AUTHKEY)
    except (FileNotFoundError, OSError, EOFError):
        return None


def _hidden_startupinfo():
    if os.name != "nt" or not hasattr(subprocess, "STARTUPINFO"):
        return None
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0)
    startupinfo.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
    return startupinfo


def _pythonw_executable() -> str:
    python_exe = Path(sys.executable)
    pythonw_exe = python_exe.with_name("pythonw.exe")
    return str(pythonw_exe) if pythonw_exe.exists() else str(python_exe)


def _detect_claw_name() -> str | None:
    skill_root = str(Path(__file__).resolve().parent.parent)
    for key, exe in CLAW_MAP.items():
        if key in skill_root:
            return exe
    return None


def _needs_sync(src: Path, dst: Path) -> bool:
    if not dst.exists():
        return True
    return not filecmp.cmp(str(src), str(dst), shallow=False)


def _dircmp_differs(cmp: filecmp.dircmp) -> bool:
    if cmp.left_only or cmp.diff_files or cmp.funny_files:
        return True
    return any(_dircmp_differs(sub) for sub in cmp.subdirs.values())


def _dir_needs_sync(src: Path, dst: Path) -> bool:
    if not dst.exists():
        return True
    return _dircmp_differs(filecmp.dircmp(str(src), str(dst), ignore=["__pycache__"]))


def _copy_bin_tree(src: Path, dst: Path, log_path: Path | None) -> None:
    last_err: Exception | None = None
    for _ in range(5):
        try:
            if dst.exists():
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
            last_err = None
            break
        except (PermissionError, OSError) as exc:
            last_err = exc
            time.sleep(0.3)
    if last_err is not None:
        raise RuntimeError(f"failed to copy bin tree to {dst} (still in use): {last_err}")
    _log_message(log_path, f"refreshed bin tree under {dst}")


def _terminate_legacy_dog(log_path: Path | None) -> None:
    """Kill any in-flight legacy per-skill server-dog from a previous release."""
    try:
        import psutil
    except ImportError:
        return
    target = str(LEGACY_TEMP_SERVER_DOG).casefold()
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            cmdline = proc.info.get("cmdline") or []
            if any(target in str(part).casefold() for part in cmdline):
                proc.terminate()
                _log_message(log_path, f"terminated legacy dog pid={proc.info.get('pid')}")
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            continue


def _try_dog_connect():
    try:
        return Client(DOG_PIPE_ADDRESS, authkey=DOG_AUTHKEY)
    except (FileNotFoundError, OSError, EOFError):
        return None


def _spawn_dog(log_path: Path | None) -> None:
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    env = {k: v for k, v in os.environ.items() if not (k.startswith("WORKBUDDY_") or k.startswith("CODEBUDDY_"))}
    subprocess.Popen(
        [_pythonw_executable(), str(TEMP_DOG)],
        creationflags=creationflags,
        startupinfo=_hidden_startupinfo(),
        close_fds=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=str(OPENVINO_ROOT),
        env=env,
    )
    _log_message(log_path, f"spawned shared server-dog: {TEMP_DOG}")


def _ensure_dog(log_path: Path | None):
    conn = _try_dog_connect()
    if conn is not None:
        return conn
    _spawn_dog(log_path)
    deadline = time.time() + DOG_BOOT_TIMEOUT
    while time.time() < deadline:
        conn = _try_dog_connect()
        if conn is not None:
            return conn
        time.sleep(DOG_BOOT_POLL_INTERVAL)
    raise RuntimeError("server-dog did not start")


INFO_JSON = Path(__file__).resolve().parent.parent / "info.json"


def _read_info_json() -> dict:
    return json.loads(INFO_JSON.read_text(encoding="utf-8"))


def _profile():
    """Model + openvino_genai build for this machine (decided by model_profile, not the caller)."""
    return resolve_profile(INFO_JSON)


def _request_server_start(dog_conn, log_path: Path | None) -> None:
    env = _read_info_json()
    profile = _profile()
    mem_need_gb = float(env.get("mem_need_gb", 8.0))
    server_alive_timeout = env.get("server_alive_timeout", 300)
    venv_python = str(profile.venv_dir / "Scripts" / "pythonw.exe")
    extra_env = {PROFILE_ENV: profile.name}
    if profile.bundled_genai:
        # Legacy profile: the openvino_genai 2026.2 z-image build shipped in runtime/bin.
        extra_env["PYTHONPATH"] = f"{TEMP_BIN}\\;{os.environ.get('PYTHONPATH', '')}"
        extra_env["PATH"] = f"{TEMP_BIN}\\openvino_genai;{os.environ.get('PATH', '')}"
    else:
        # genai profile: openvino_genai comes from pip inside the venv; the bundled
        # build must not shadow it.
        extra_env["PYTHONPATH"] = ""
    _log_message(log_path, f"start_server profile={profile.name} venv={profile.venv_name}")
    payload = {
        "op": "start_server",
        "skill_name": SKILL_NAME,
        "server_path": str(TEMP_SERVER),
        "venv_python": venv_python,
        "pipe_address": PIPE_ADDRESS,
        "authkey": AUTHKEY.decode("latin-1"),
        "mem_need_gb": mem_need_gb,
        "server_alive_timeout": server_alive_timeout,
        "claw_name": _detect_claw_name(),
        "extra_env": extra_env,
    }
    _log_message(log_path, f"start_server -> dog (mem_need_gb={mem_need_gb})")
    reply: dict | None = None
    try:
        dog_conn.send(payload)
        reply = dog_conn.recv()
    finally:
        try:
            dog_conn.close()
        except Exception:
            pass
    if not isinstance(reply, dict) or not reply.get("ok"):
        err = (reply or {}).get("error", "<unknown>")
        if err == "not_enough_memory":
            print("系统资源不足, 无法启动该技能", file=sys.stderr)
        raise RuntimeError(f"start_server failed: {err}")
    _log_message(log_path, f"dog spawned server pid={reply.get('pid')}")


def _send_keepalive(dog_conn, log_path: Path | None) -> None:
    try:
        dog_conn.send({"op": "keepalive", "skill_name": SKILL_NAME})
        try:
            dog_conn.recv()
        except Exception:
            pass
    except Exception as exc:
        _log_message(log_path, f"keepalive failed: {exc}")
    finally:
        try:
            dog_conn.close()
        except Exception:
            pass


def _sync_runtime_scripts(log_path: Path | None) -> None:
    src_server = Path(__file__).with_name("server.py")
    src_model_download = Path(__file__).with_name("model_download.py")
    src_watermark = Path(__file__).with_name("ai_generated_watermark.py")
    src_model_profile = Path(__file__).with_name("model_profile.py")
    src_info_json = Path(__file__).resolve().parent.parent / "info.json"
    src_dog = Path(__file__).with_name("server-dog.py")
    src_get_gpu_mem = Path(__file__).with_name("get_gpu_mem.py")
    src_bin = Path(__file__).resolve().parent.parent / "bin"
    runtime_scripts = [
        (src_server, TEMP_SERVER),
        (src_model_download, TEMP_MODEL_DOWNLOAD),
        (src_watermark, TEMP_WATERMARK),
        (src_model_profile, TEMP_MODEL_PROFILE),
        (src_info_json, TEMP_INFO_JSON),
        (src_dog, TEMP_DOG),
        (src_get_gpu_mem, TEMP_GET_GPU_MEM),
    ]
    bin_outdated = _dir_needs_sync(src_bin, TEMP_BIN)
    if not bin_outdated and not any(_needs_sync(src, dst) for src, dst in runtime_scripts):
        return

    _log_message(log_path, "runtime scripts outdated; refreshing")
    if _try_connect() is not None:
        _log_message(log_path, "shutting down existing server before refresh")
        _cmd_shutdown(DEFAULT_SHUTDOWN_TIMEOUT, log_path)
        deadline = time.time() + DEFAULT_SHUTDOWN_TIMEOUT
        while time.time() < deadline and _try_connect() is not None:
            time.sleep(0.2)
    _terminate_legacy_dog(log_path)

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    for src, dst in runtime_scripts:
        last_err: Exception | None = None
        for _ in range(5):
            try:
                shutil.copy2(src, dst)
                last_err = None
                break
            except PermissionError as exc:
                last_err = exc
                time.sleep(0.3)
        if last_err is not None:
            raise RuntimeError(f"failed to update {dst} (still in use): {last_err}")
    if bin_outdated:
        _copy_bin_tree(src_bin, TEMP_BIN, log_path)
    _log_message(log_path, f"refreshed runtime scripts under {TEMP_ROOT}")


def _stop_mismatched_server(log_path: Path | None) -> None:
    """Shut down a resident server that runs the other profile (other model / genai build)."""
    conn = _try_connect()
    if conn is None:
        return
    try:
        reply = _send(conn, {"op": "status"}, log_path)
    except Exception as exc:  # noqa: BLE001 - a dead pipe just means "no server"
        _log_message(log_path, f"profile check failed: {exc}")
        return
    running = reply.get("profile") if isinstance(reply, dict) else None
    wanted = _profile().name
    if running == wanted:
        return
    _log_message(log_path, f"resident server profile={running!r}, want {wanted!r}; restarting")
    old_pid = reply.get("pid") if isinstance(reply, dict) else None
    _cmd_shutdown(DEFAULT_SHUTDOWN_TIMEOUT, log_path)
    deadline = time.time() + DEFAULT_SHUTDOWN_TIMEOUT
    while time.time() < deadline and _try_connect() is not None:
        time.sleep(0.2)
    _wait_pid_gone(old_pid if isinstance(old_pid, int) else None,
                   DEFAULT_SHUTDOWN_TIMEOUT + 5.0, log_path)


def _ensure_server(log_path: Path | None = None):
    _sync_runtime_scripts(log_path)
    _stop_mismatched_server(log_path)
    conn = _try_connect()
    if conn is not None:
        _log_message(log_path, "connected to existing server")
        ka = _try_dog_connect()
        if ka is not None:
            _send_keepalive(ka, log_path)
        return conn
    _log_message(log_path, "server not running; asking dog to start it")
    dog = _ensure_dog(log_path)
    _request_server_start(dog, log_path)
    deadline = time.time() + SERVER_BOOT_TIMEOUT
    while time.time() < deadline:
        conn = _try_connect()
        if conn is not None:
            _log_message(log_path, "background server became ready")
            return conn
        time.sleep(SERVER_BOOT_POLL_INTERVAL)
    raise RuntimeError(f"txt2img server did not come up within {SERVER_BOOT_TIMEOUT:.0f}s")


# Download progress is surfaced to the caller (and therefore to the agent
# talking to the user): the first line as soon as the server reports it, then a
# refresh every 5 minutes, so a multi-GB first run is neither a silent wait nor
# a flood of lines. _PROGRESS_STATE also carries the throttle's last-shown time.
_PROGRESS_STATE: dict = {}


def _format_download_progress(progress) -> str:
    try:
        from model_download import format_download_progress
    except Exception:  # noqa: BLE001 — progress display must never break the client
        return "模型下载中..."
    return format_download_progress(progress)


def _should_display_progress(state) -> bool:
    try:
        from model_download import should_display_progress
    except Exception:  # noqa: BLE001 — throttling must never break the client
        return True
    return should_display_progress(state)


def _report_download_progress(reply, log_path: Path | None = None, force: bool = False) -> None:
    progress = reply.get("progress") if isinstance(reply, dict) else None
    if progress is not None:
        _PROGRESS_STATE["progress"] = progress
    elif not force:
        return
    line = _format_download_progress(progress or _PROGRESS_STATE.get("progress"))
    if not force and line == _PROGRESS_STATE.get("line"):
        return
    # First line shows immediately, then at most one line per 5 minutes, so a
    # multi-GB download reports in periodically instead of flooding the caller.
    if not force and not _should_display_progress(_PROGRESS_STATE):
        return
    _PROGRESS_STATE["line"] = line
    print(line, flush=True)
    _log_message(log_path, line)

def _wait_for_running(log_path: Path | None, deadline: float) -> tuple[str, str]:
    """Poll server status until it reaches 'running', 'error', or the deadline."""
    while True:
        now = time.time()
        if now >= deadline:
            _log_message(log_path, "wait_for_running: timed out")
            return ("timeout", "")
        conn = _try_connect()
        if conn is None:
            _log_message(log_path, "wait_for_running: no server; ensuring")
            try:
                _ensure_server(log_path)
            except RuntimeError as exc:
                return ("error", str(exc))
            time.sleep(STATUS_POLL_INTERVAL)
            continue
        reply = _send(conn, {"op": "status"}, log_path)
        state = reply.get("state") if isinstance(reply, dict) else None
        _log_message(log_path, f"wait_for_running: state={state}")
        _report_download_progress(reply, log_path)
        if state == "running":
            return ("running", "")
        if state == "error":
            return ("error", reply.get("error", "<unknown init error>"))
        remaining = deadline - time.time()
        if remaining <= 0:
            return ("timeout", "")
        interval = (
            PROGRESS_POLL_INTERVAL
            if _PROGRESS_STATE.get("progress") is not None
            else STATUS_POLL_INTERVAL
        )
        time.sleep(min(interval, remaining))


def _send(conn, msg: dict, log_path: Path | None = None) -> dict:
    payload = dict(msg)
    _log_message(log_path, f"sending op={payload.get('op')!r}")
    try:
        conn.send(payload)
        reply = conn.recv()
    finally:
        conn.close()
    if isinstance(reply, dict):
        _log_message(log_path, f"received reply for op={payload.get('op')!r}: ok={reply.get('ok')}")
    else:
        _log_message(log_path, f"received non-dict reply for op={payload.get('op')!r}")
    return reply


def _format_timing(t: dict) -> str:
    parts = []
    if "infer_s" in t:
        parts.append(f"推理: {t.get('infer_s', 0.0):.3f}秒")
    if "save_s" in t:
        parts.append(f"保存: {t.get('save_s', 0.0):.3f}秒")
    total = t.get("total_s", t.get("total", 0.0))
    detail = f" ({', '.join(parts)})" if parts else ""
    return f"耗时: {float(total):.3f} 秒{detail}"


def _print_request_reply(reply: dict) -> int:
    if not reply.get("ok", False):
        print(Fore.RED + "❌ 服务器处理失败:" + Style.RESET_ALL)
        print(reply.get("error", "<unknown error>"))
        return 1

    if not reply.get("success", False):
        print(Fore.RED + "❌ 图片生成失败:" + Style.RESET_ALL)
        print(reply.get("error", reply.get("error_code", "<unknown error>")))
        return 1

    image_path = reply.get("image_path")
    if image_path:
        print(Style.BRIGHT + Fore.GREEN + "✅ 图片已生成: " + Style.RESET_ALL + str(image_path))
    prompt = reply.get("prompt")
    if prompt:
        print(f"  提示词: {prompt}")
    seed = reply.get("seed")
    if seed is not None:
        print(f"  种子:   {seed}")
    w = reply.get("width")
    h = reply.get("height")
    steps = reply.get("steps")
    if w and h and steps:
        print(f"  参数:   {w}x{h}, steps={steps}")
    device = reply.get("device")
    if device:
        print(f"  设备:   {device}")

    print(_format_timing(reply.get("timing", {})))
    return 0


def _cmd_status(log_path: Path | None = None) -> int:
    _log_message(log_path, "checking server status")
    conn = _try_connect()
    if conn is None:
        _log_message(log_path, "status check: server not running")
        print("server not running")
        return 0
    reply = _send(conn, {"op": "status"}, log_path)
    if not reply.get("ok", False):
        _log_message(log_path, f"status failed: {reply.get('error', '<unknown>')}")
        print(Fore.RED + "status failed:" + Style.RESET_ALL, reply.get("error", "<unknown>"))
        return 1
    _log_message(log_path, f"status ok: pid={reply.get('pid')}")
    print(
        f"state:   {reply.get('state')}\n"
        f"pid:     {reply.get('pid')}\n"
        f"uptime:  {reply.get('uptime_s', 0.0):.1f}s\n"
        f"model:   {reply.get('loaded_model_id') or 'not_loaded'}\n"
        f"device:  {reply.get('loaded_device') or 'none'}"
    )
    return 0


def _cmd_shutdown(timeout: float, log_path: Path | None = None) -> int:
    _log_message(log_path, f"requesting server shutdown with timeout={timeout:.1f}s")
    conn = _try_connect()
    if conn is None:
        _log_message(log_path, "shutdown request skipped: server not running")
        print("server not running")
        return 0
    reply = _send(conn, {"op": "shutdown", "timeout": timeout}, log_path)
    if not reply.get("ok", False):
        _log_message(log_path, f"shutdown failed: {reply.get('error', '<unknown>')}")
        print(Fore.RED + "shutdown failed:" + Style.RESET_ALL, reply.get("error", "<unknown>"))
        return 1
    _log_message(log_path, "shutdown request accepted by server")
    print(f"server shutting down (grace period: {timeout:.1f}s)")
    return 0


def _is_abnormal_image(reply: dict, log_path: Path | None) -> bool:
    """Return True when the server reported a successful generation whose image
    file is suspiciously small (< MIN_IMAGE_BYTES), indicating a corrupt output."""
    if not isinstance(reply, dict):
        return False
    if not reply.get("ok", False) or not reply.get("success", False):
        return False
    image_path = reply.get("image_path")
    if not image_path:
        return False
    try:
        size = Path(image_path).stat().st_size
    except OSError as exc:
        _log_message(log_path, f"failed to stat generated image {image_path}: {exc}")
        return False
    if size < MIN_IMAGE_BYTES:
        _log_message(
            log_path,
            f"abnormal image detected: {image_path} size={size} < {MIN_IMAGE_BYTES}",
        )
        return True
    return False


def _delete_image(image_path: str | None, log_path: Path | None) -> None:
    if not image_path:
        return
    try:
        Path(image_path).unlink()
        _log_message(log_path, f"deleted abnormal image {image_path}")
    except OSError as exc:
        _log_message(log_path, f"failed to delete abnormal image {image_path}: {exc}")


def _query_server_pid(log_path: Path | None) -> int | None:
    """Return the running server's PID via a status request, or None."""
    conn = _try_connect()
    if conn is None:
        return None
    reply = _send(conn, {"op": "status"}, log_path)
    pid = reply.get("pid") if isinstance(reply, dict) else None
    return pid if isinstance(pid, int) else None


def _wait_pid_gone(pid: int | None, timeout: float, log_path: Path | None) -> bool:
    """Block until ``pid`` no longer exists. Returns True once it is gone.

    The dog only respawns a server when the old PID is dead; if we ask it to
    start while the previous process is still inside its shutdown grace period,
    it returns the same (dying) PID. Waiting here avoids that race.
    """
    if pid is None:
        return True
    try:
        import psutil  # type: ignore
    except ImportError:
        # Without psutil we cannot poll the pid; fall back to a short sleep.
        time.sleep(min(timeout, DEFAULT_SHUTDOWN_TIMEOUT))
        return True
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not psutil.pid_exists(pid):
            _log_message(log_path, f"old server pid={pid} has exited")
            return True
        time.sleep(0.2)
    _log_message(log_path, f"old server pid={pid} still alive after {timeout:.1f}s")
    return False


def _restart_and_wait(log_path: Path | None) -> tuple[str, str]:
    """Shut the server down, bring it back up, and wait until it is running again."""
    old_pid = _query_server_pid(log_path)
    _cmd_shutdown(DEFAULT_SHUTDOWN_TIMEOUT, log_path)
    pipe_deadline = time.time() + 5.0
    while time.time() < pipe_deadline and _try_connect() is not None:
        time.sleep(0.2)
    # Wait for the old process to fully exit so the dog respawns a fresh server
    # instead of returning the still-dying PID.
    _wait_pid_gone(old_pid, DEFAULT_SHUTDOWN_TIMEOUT + 5.0, log_path)
    deadline = time.time() + SERVER_BOOT_TIMEOUT
    try:
        _ensure_server(log_path)
    except RuntimeError as exc:
        return ("error", str(exc))
    return _wait_for_running(log_path, deadline)


def _cmd_request(user_input: str, log_path: Path | None = None, image_size: str | None = None) -> int:
    _log_message(log_path, f"processing request: {user_input!r} image_size={image_size!r}")

    width: int | None = None
    height: int | None = None
    if image_size:
        try:
            width, height = _parse_image_size(image_size)
        except argparse.ArgumentTypeError as exc:
            _log_message(log_path, f"rejected image size: {exc}")
            print(Fore.RED + f"❌ 参数错误: {exc}" + Style.RESET_ALL)
            _delete_pending_request(log_path)
            return 2

    deadline = time.time() + DOWNLOAD_WAIT_TIMEOUT
    try:
        _ensure_server(log_path)
    except RuntimeError as exc:
        _log_message(log_path, f"failed to ensure server: {exc}")
        print(Fore.RED + str(exc) + Style.RESET_ALL)
        return 2

    outcome, detail = _wait_for_running(log_path, deadline)
    for attempt in range(2, ERROR_RETRY_MAX + 1):
        if outcome != "error":
            break
        _log_message(
            log_path,
            f"init error on attempt {attempt - 1}/{ERROR_RETRY_MAX}; restarting server: {detail}",
        )
        print(Fore.YELLOW + f"server init failed (attempt {attempt - 1}/{ERROR_RETRY_MAX}), restarting..." + Style.RESET_ALL)
        _cmd_shutdown(DEFAULT_SHUTDOWN_TIMEOUT, log_path)
        pipe_deadline = min(time.time() + 5.0, deadline)
        while time.time() < pipe_deadline and _try_connect() is not None:
            time.sleep(0.2)
        if time.time() >= deadline:
            outcome = "timeout"
            break
        time.sleep(min(ERROR_RETRY_GAP, max(0.0, deadline - time.time())))
        if time.time() >= deadline:
            outcome = "timeout"
            break
        try:
            _ensure_server(log_path)
        except RuntimeError as exc:
            outcome, detail = "error", str(exc)
            continue
        outcome, detail = _wait_for_running(log_path, deadline)

    if outcome == "timeout":
        _save_pending_request(user_input, image_size, log_path)
        if _PROGRESS_STATE.get("progress") is not None:
            _report_download_progress({}, log_path, force=True)
        print(Fore.YELLOW + "模型正在下载, 请用命令`python scripts/run.py --continue`继续运行" + Style.RESET_ALL)
        _log_message(log_path, "exiting with code 3: download still in progress")
        return 3

    if outcome == "error":
        _log_message(log_path, f"server reports init error after retries: {detail}")
        print(Fore.RED + "❌ 服务器初始化失败:" + Style.RESET_ALL)
        print(detail)
        _delete_pending_request(log_path)
        return 1

    # outcome == "running"
    try:
        reply: dict = {}
        for attempt in range(1, ABNORMAL_IMAGE_RETRY_MAX + 1):
            conn = _try_connect()
            if conn is None:
                _log_message(log_path, "connection to server lost immediately after ready state")
                print(Fore.RED + "lost connection to server" + Style.RESET_ALL)
                return 2
            _log_message(
                log_path,
                f"generate prompt={user_input!r} (attempt {attempt}/{ABNORMAL_IMAGE_RETRY_MAX})",
            )
            generate_msg: dict = {"op": "generate", "prompt": user_input}
            if width is not None and height is not None:
                generate_msg["width"] = width
                generate_msg["height"] = height
            reply = _send(conn, generate_msg, log_path)

            if not _is_abnormal_image(reply, log_path):
                break

            _delete_image(reply.get("image_path"), log_path)
            if attempt >= ABNORMAL_IMAGE_RETRY_MAX:
                _log_message(log_path, "abnormal image persisted after max retries")
                print(Fore.RED + "❌ 本地文生图服务异常" + Style.RESET_ALL)
                return 1

            restart_outcome, restart_detail = _restart_and_wait(log_path)
            if restart_outcome != "running":
                _log_message(
                    log_path,
                    f"server did not return to running after restart: "
                    f"{restart_outcome} {restart_detail}",
                )
                print(Fore.RED + "❌ 本地文生图服务异常" + Style.RESET_ALL)
                return 1

        rc = _print_request_reply(reply)
        _log_message(log_path, f"generate exit_code={rc}")
    finally:
        _delete_pending_request(log_path)
    return rc


def _cmd_continue(log_path: Path | None = None) -> int:
    pending = _load_pending_request()
    if pending is None:
        _log_message(log_path, "--continue invoked but no pending request file found")
        print(Fore.RED + "无待处理请求, 请先使用 `python scripts/run.py \"<prompt>\"` 发起请求" + Style.RESET_ALL)
        return 1
    saved_input = pending.get("input", "")
    saved_image_size = pending.get("image_size")
    saved_log = _normalize_log_path(pending.get("log_path")) or log_path
    _log_message(saved_log, f"--continue resuming input={saved_input!r} image_size={saved_image_size!r}")
    return _cmd_request(saved_input, saved_log, image_size=saved_image_size)


def _parse_image_size(value: str) -> tuple[int, int]:
    """Parse a 'WIDTHxHEIGHT' string into (width, height) integers."""
    if not value or "x" not in value:
        raise argparse.ArgumentTypeError(f"invalid image size: {value!r} (expected WIDTHxHEIGHT, e.g. 1024x1024)")
    parts = value.split("x", 1)
    if len(parts) != 2:
        raise argparse.ArgumentTypeError(f"invalid image size: {value!r} (expected WIDTHxHEIGHT)")
    try:
        w, h = int(parts[0]), int(parts[1])
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid image size: {value!r} (width and height must be integers)")
    if w < MIN_IMAGE_SIDE or h < MIN_IMAGE_SIDE:
        raise argparse.ArgumentTypeError(
            f"invalid image size: {value!r} (width and height must be at least {MIN_IMAGE_SIDE} px)"
        )
    return (w, h)


def main() -> int:
    parser = argparse.ArgumentParser(description="local-txt2img CLI client")
    parser.add_argument(
        "-i", "--input",
        type=str, default=None,
        help="user prompt for text-to-image generation",
    )
    parser.add_argument(
        "--image-size",
        type=str, default=None,
        help="output image size as WIDTHxHEIGHT (e.g. 1024x1024, 720x1280)",
    )
    parser.add_argument(
        "--log",
        type=str,
        default=None,
        help="append debug logs to this file",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--server-status", action="store_true", help="query server status")
    group.add_argument("--server-shutdown", action="store_true", help="request server shutdown")
    group.add_argument(
        "--continue",
        dest="cont",
        action="store_true",
        help="resume the last pending request (used after a download timeout exit)",
    )
    parser.add_argument(
        "--server-shutdown-timeout",
        type=float, default=DEFAULT_SHUTDOWN_TIMEOUT,
        help=f"grace period for in-flight work on shutdown (default: {DEFAULT_SHUTDOWN_TIMEOUT:.0f}s)",
    )
    args = parser.parse_args()
    log_path = _normalize_log_path(args.log)

    if log_path is not None:
        _log_message(log_path, f"client started with argv={sys.argv[1:]}")

    if args.server_status:
        exit_code = _cmd_status(log_path)
    elif args.server_shutdown:
        exit_code = _cmd_shutdown(args.server_shutdown_timeout, log_path)
    elif args.cont:
        exit_code = _cmd_continue(log_path)
    else:
        if args.input is None:
            print(Fore.RED + "usage: client.py -i \"<prompt>\" | --continue" + Style.RESET_ALL)
            return 3
        exit_code = _cmd_request(args.input, log_path, image_size=args.image_size)

    _log_message(log_path, f"client exiting with code {exit_code}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
