#!/usr/bin/env python3
"""Run an explicitly approved validation command and emit bound evidence JSON."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

RUNNER_ID = "code-index-lsp-engineering.run-validation/v2"
VALIDATION_SCOPES = {"distribution", "focused", "patch-check"}
ALLOWED_EXECUTABLES = {
    "python", "python3", "pytest", "node", "npm", "pnpm", "yarn",
    "go", "cargo", "mvn", "gradle", "gradlew",
}
TRUSTED_PATH_CANDIDATES = (Path("/usr/local/bin"), Path("/usr/bin"), Path("/bin"), Path(sys.executable).resolve().parent)
SECRET_ARG_RE = re.compile(r"(?:bearer|token|jwt|secret|password|passwd|credential|cookie|session|api[_-]?key|access[_-]?key)", re.IGNORECASE)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid_id_like(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", value))


def _safe_relative(value: str) -> bool:
    if not isinstance(value, str) or not value or any(ord(ch) < 32 for ch in value):
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def _resolve_under_root(root: Path, rel: str, *, directory: bool) -> Path:
    if not _safe_relative(rel):
        raise ValueError("path must be a safe relative path")
    resolved_root = root.resolve(strict=True)
    cursor = root
    for part in PurePosixPath(rel).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ValueError("path must not contain symlinks")
    resolved = (root / rel).resolve(strict=True)
    if not resolved.is_relative_to(resolved_root):
        raise ValueError("path escapes artifact root")
    if directory and not resolved.is_dir():
        raise ValueError("cwd must be a directory")
    if not directory and not resolved.is_file():
        raise ValueError("artifact must be a regular file")
    return resolved


def _validate_command(command_argv: Any, validation_scope: str) -> list[str]:
    if not isinstance(command_argv, list) or not command_argv:
        raise ValueError("command must be a non-empty JSON string array")
    if any(not isinstance(arg, str) or not arg or "\x00" in arg or any(ord(ch) < 32 for ch in arg) for arg in command_argv):
        raise ValueError("command arguments must be non-empty strings without controls")
    if SECRET_ARG_RE.search(" ".join(command_argv)):
        raise ValueError("command arguments must not contain credential-like data")
    if validation_scope not in VALIDATION_SCOPES:
        raise ValueError("invalid validation_scope")
    executable = command_argv[0]
    if "/" in executable or "\\" in executable or executable not in ALLOWED_EXECUTABLES:
        raise ValueError("executable must be an allowed basename without a path")
    args = command_argv[1:]
    if executable in {"npm", "pnpm", "yarn"} and (not args or args[0] != "test"):
        raise ValueError("package managers are limited to the test command")
    if validation_scope == "distribution" and executable in {"npm", "pnpm", "yarn"} and args != ["test"]:
        raise ValueError("distribution validation must run the unfiltered package test command")
    if executable == "go" and (not args or args[0] != "test"):
        raise ValueError("go is limited to go test")
    if executable == "cargo" and (not args or args[0] != "test"):
        raise ValueError("cargo is limited to cargo test")
    if executable in {"mvn", "gradle", "gradlew"} and "test" not in args:
        raise ValueError("build tools are limited to test tasks")
    if executable == "node" and (not args or not _safe_relative(args[0])):
        raise ValueError("node must run a relative test script")
    if executable in {"python", "python3"} and args:
        if args[0] == "-m":
            if len(args) < 2 or args[1] not in {"unittest", "pytest", "compileall"}:
                raise ValueError("python -m is limited to unittest, pytest, or compileall")
        elif not _safe_relative(args[0]):
            raise ValueError("python must run a relative script or approved -m module")
    return command_argv


def _sanitized_path() -> str:
    entries: list[str] = []
    for path in TRUSTED_PATH_CANDIDATES:
        try:
            resolved = path.resolve(strict=True)
            mode = resolved.stat().st_mode
        except OSError:
            continue
        if resolved.is_dir() and not resolved.is_symlink() and mode & 0o022 == 0:
            entries.append(str(resolved))
    if not entries:
        raise ValueError("no trusted executable directories are available")
    return os.pathsep.join(dict.fromkeys(entries))


def _resolve_output(root: Path, rel: str) -> Path:
    if not _safe_relative(rel):
        raise ValueError("output must be a relative path inside artifact root")
    resolved_root = root.resolve(strict=True)
    target = root / rel
    cursor = root
    for part in PurePosixPath(rel).parts[:-1]:
        cursor = cursor / part
        if cursor.exists() and cursor.is_symlink():
            raise ValueError("output path must not contain symlinks")
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved_parent = target.parent.resolve(strict=True)
    if not resolved_parent.is_relative_to(resolved_root) or target.is_symlink():
        raise ValueError("output path escapes artifact root")
    return target


def _read_assertion_report(path: Path) -> tuple[list[str], bool]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return [], False
    items = data.get("assertions") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        return [], False
    ids: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            return [], False
        assertion_id = item.get("assertion_id")
        if not isinstance(assertion_id, str) or not assertion_id or item.get("passed") is not True:
            return [], False
        ids.append(assertion_id)
    return list(dict.fromkeys(ids)), True


def _atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    temp = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(temp, flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def run_validation(
    *,
    validation_id: str,
    validation_scope: str,
    artifact_root: Path,
    cwd: str,
    command_argv: list[str],
    assertion_report_relative: str,
    assertion_report_artifact_id: str,
    artifact_map: dict[str, str],
    timeout_seconds: int,
    approved: bool,
) -> dict[str, Any]:
    if not approved:
        raise ValueError("explicit project-code execution approval is required")
    if artifact_root.is_symlink() or not artifact_root.is_dir():
        raise ValueError("artifact root must be a real directory, not a symlink")
    if not isinstance(validation_id, str) or not validation_id or len(validation_id) > 64:
        raise ValueError("validation_id must be a short string")
    command = _validate_command(command_argv, validation_scope)
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 900:
        raise ValueError("timeout must be an integer from 1 to 900")
    if not _valid_id_like(assertion_report_artifact_id):
        raise ValueError("assertion_report_artifact_id must be a short ID")
    if not isinstance(artifact_map, dict) or not artifact_map:
        raise ValueError("artifact_map must be a non-empty object")

    resolved_root = artifact_root.resolve(strict=True)
    resolved_cwd = _resolve_under_root(artifact_root, cwd, directory=True)
    artifact_hashes: dict[str, str] = {}
    for artifact_id, rel in artifact_map.items():
        if not isinstance(artifact_id, str) or not artifact_id or not isinstance(rel, str):
            raise ValueError("artifact_map must map string IDs to relative paths")
        artifact_hashes[artifact_id] = _sha256_file(_resolve_under_root(artifact_root, rel, directory=False))

    assertion_report_path = _resolve_output(artifact_root, assertion_report_relative)
    if assertion_report_path.exists() or assertion_report_path.is_symlink():
        raise ValueError("assertion report must not pre-exist")

    safe_path = _sanitized_path()
    executable_path = shutil.which(command[0], path=safe_path)
    if executable_path is None:
        raise ValueError("validation executable is unavailable")
    resolved_executable = Path(executable_path).resolve(strict=True)
    executable_hash = _sha256_file(resolved_executable)
    executed_command = [str(resolved_executable), *command[1:]]
    executed_argv_sha256 = _sha256_bytes(
        json.dumps(executed_command, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    started_at = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="lsp-validation-") as temp_dir:
        safe_env = {
            "PATH": safe_path,
            "HOME": temp_dir,
            "TMPDIR": temp_dir,
            "LANG": os.environ.get("LANG", "C.UTF-8"),
            "LC_ALL": os.environ.get("LC_ALL", "C.UTF-8"),
        }
        try:
            completed = subprocess.run(
                executed_command,
                cwd=resolved_cwd,
                shell=False,
                check=False,
                capture_output=True,
                timeout=timeout_seconds,
                env=safe_env,
            )
            exit_code = completed.returncode
            stdout = completed.stdout
            stderr = completed.stderr
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            exit_code = 124
            stdout = exc.stdout or b""
            stderr = exc.stderr or b""
            timed_out = True
    duration_ms = int((time.monotonic() - start) * 1000)
    assertion_ids: list[str] = []
    assertion_report_hash = ""
    if exit_code == 0:
        report_file = _resolve_under_root(artifact_root, assertion_report_relative, directory=False)
        assertion_ids, assertions_ok = _read_assertion_report(report_file)
        if not assertions_ok:
            exit_code = 2
        else:
            assertion_report_hash = _sha256_file(report_file)
            artifact_hashes[assertion_report_artifact_id] = assertion_report_hash
    return {
        "runner_id": RUNNER_ID,
        "validation_id": validation_id,
        "validation_scope": validation_scope,
        "run_id": str(uuid.uuid4()),
        "started_at": started_at,
        "duration_ms": duration_ms,
        "timed_out": timed_out,
        "command_argv": command,
        "cwd": cwd,
        "exit_code": exit_code,
        "assertion_ids": assertion_ids if exit_code == 0 else [],
        "artifact_hashes": artifact_hashes,
        "assertion_report_artifact_id": assertion_report_artifact_id,
        "assertion_report_sha256": assertion_report_hash,
        "stdout_sha256": _sha256_bytes(stdout),
        "stderr_sha256": _sha256_bytes(stderr),
        "runner_script_sha256": _sha256_file(Path(__file__)),
        "executable_name": command[0],
        "executable_sha256": executable_hash,
        "executed_argv_sha256": executed_argv_sha256,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run an approved validation without a shell")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--validation-id", required=True)
    parser.add_argument("--validation-scope", choices=sorted(VALIDATION_SCOPES), required=True)
    parser.add_argument("--cwd", required=True, help="Relative cwd inside artifact root")
    parser.add_argument("--command-json", required=True, help="JSON string array, e.g. '[\"python3\",\"-m\",\"unittest\"]'")
    parser.add_argument("--assertion-report-relative", required=True)
    parser.add_argument("--assertion-report-artifact-id", required=True)
    parser.add_argument("--artifact-map-json", required=True, help="JSON object of artifact_id to relative path")
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--output-relative", required=True, help="Relative log path inside artifact root")
    parser.add_argument("--i-authorize-project-code-execution", action="store_true", required=True)
    args = parser.parse_args()
    try:
        record = run_validation(
            validation_id=args.validation_id,
            validation_scope=args.validation_scope,
            artifact_root=args.artifact_root,
            cwd=args.cwd,
            command_argv=json.loads(args.command_json),
            assertion_report_relative=args.assertion_report_relative,
            assertion_report_artifact_id=args.assertion_report_artifact_id,
            artifact_map=json.loads(args.artifact_map_json),
            timeout_seconds=args.timeout_seconds,
            approved=args.i_authorize_project_code_execution,
        )
        output = _resolve_output(args.artifact_root, args.output_relative)
        _atomic_write_json(output, record)
        print(json.dumps({"ok": record["exit_code"] == 0, "record": args.output_relative}, ensure_ascii=False))
        return 0 if record["exit_code"] == 0 else 1
    except (OSError, ValueError, json.JSONDecodeError):
        print(json.dumps({"ok": False, "error": "validation runner input or execution failed"}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
