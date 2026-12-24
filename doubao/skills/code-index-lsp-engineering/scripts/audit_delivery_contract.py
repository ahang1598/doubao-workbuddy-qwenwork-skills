#!/usr/bin/env python3
"""Validate code-index/LSP delivery contracts without executing project code."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Any

REQ_STATUSES = {"PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT_RUN", "NOT_PROVEN"}
DELIVERY_STATUSES = {"PASS", "PARTIAL", "FAIL", "BLOCKED"}
ARTIFACT_ROLES = {
    "implementation", "entrypoint", "dependency", "helper", "test", "readme",
    "validation-log", "assertion-report", "version-evidence", "trace", "benchmark", "patch",
}
CAPABILITY_GATES = {
    "definition": {"version_pinned_facts", "effective_workspace", "document_generation", "semantic_identity", "protocol_uri", "protocol_range"},
    "references": {"version_pinned_facts", "effective_workspace", "document_generation", "semantic_identity", "protocol_uri", "protocol_range"},
    "rename": {"version_pinned_facts", "effective_workspace", "document_generation", "semantic_identity", "protocol_uri", "protocol_range", "workspace_edit_atomicity"},
    "diagnostics": {"version_pinned_facts", "document_generation", "protocol_range"},
    "indexing": {"version_pinned_facts", "effective_workspace", "snapshot_failure_preservation"},
    "lsp-server": {"version_pinned_facts", "effective_workspace", "initialize_capabilities", "executable_entrypoint", "document_generation", "protocol_range"},
}
ALWAYS_GATES = {"artifact_integrity", "fail_closed_verification", "distribution_reproducibility"}
RUNTIME_GATES = {
    "fail_closed_verification", "version_pinned_facts", "effective_workspace", "semantic_identity", "protocol_uri", "protocol_range",
    "workspace_edit_atomicity", "document_generation", "snapshot_failure_preservation",
    "initialize_capabilities", "executable_entrypoint", "distribution_reproducibility", "patch_applicability",
}


RUNNER_ID = "code-index-lsp-engineering.run-validation/v2"
VALIDATION_SCOPES = {"distribution", "focused", "patch-check"}
TRUSTED_PATH_CANDIDATES = (Path("/usr/local/bin"), Path("/usr/bin"), Path("/bin"), Path(sys.executable).resolve().parent)
HEX64_RE = re.compile(r"[0-9a-f]{64}\Z")
CAPABILITY_ARTIFACT_ROLES = {
    "definition": {"implementation", "test", "assertion-report", "version-evidence", "validation-log"},
    "references": {"implementation", "test", "assertion-report", "version-evidence", "validation-log"},
    "rename": {"implementation", "test", "assertion-report", "version-evidence", "validation-log"},
    "diagnostics": {"implementation", "test", "assertion-report", "version-evidence", "validation-log"},
    "indexing": {"implementation", "test", "assertion-report", "version-evidence", "validation-log"},
    "lsp-server": {"entrypoint", "dependency", "readme", "test", "assertion-report", "version-evidence", "validation-log"},
}
GATE_ASSERTIONS = {
    "fail_closed_verification": "ASSERT-FAIL-CLOSED",
    "version_pinned_facts": "ASSERT-VERSION-PINNED-FACTS",
    "effective_workspace": "ASSERT-EFFECTIVE-WORKSPACE",
    "semantic_identity": "ASSERT-SEMANTIC-IDENTITY",
    "protocol_uri": "ASSERT-PROTOCOL-URI",
    "protocol_range": "ASSERT-PROTOCOL-RANGE",
    "workspace_edit_atomicity": "ASSERT-WORKSPACE-EDIT-ATOMIC",
    "document_generation": "ASSERT-DOCUMENT-GENERATION",
    "snapshot_failure_preservation": "ASSERT-SNAPSHOT-FAILURE-PRESERVATION",
    "initialize_capabilities": "ASSERT-INITIALIZE-CAPABILITIES",
    "executable_entrypoint": "ASSERT-ENTRYPOINT-START",
    "distribution_reproducibility": "ASSERT-DISTRIBUTION-COMMAND",
    "patch_applicability": "ASSERT-PATCH-APPLIES",
}


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_id(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", value))


def _enum(value: Any, allowed: set[str]) -> bool:
    return isinstance(value, str) and value in allowed


def _safe_id_list(value: Any, where: str, errors: list[str], *, nonempty: bool = False) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{where} must be an array")
        return []
    result: list[str] = []
    for idx, item in enumerate(value):
        if not _valid_id(item):
            errors.append(f"{where}[{idx}] must be a non-empty string ID")
        else:
            result.append(item)
    if nonempty and not result:
        errors.append(f"{where} must contain at least one valid ID")
    return result


def _safe_relative(path: str) -> bool:
    if not _nonempty(path):
        return False
    pure = PurePosixPath(path)
    return not pure.is_absolute() and ".." not in pure.parts


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid_version_evidence(path: Path) -> bool:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    required = ("component", "observed_version", "source_locator", "coordinate_kind")
    if any(not isinstance(data.get(field), str) or not data[field].strip() for field in required):
        return False
    if data["coordinate_kind"] not in {"source-line", "generated-line", "document-paragraph"}:
        return False
    if data["observed_version"].strip().lower() in {"unknown", "latest", "n/a"}:
        return False
    return True


def _valid_patch(path: Path) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    if "[" in text and "](" in text:
        return False
    lines = text.splitlines()
    if not any(line.startswith("diff --git a/") and " b/" in line for line in lines):
        return False
    if not any(line.startswith("--- a/") for line in lines):
        return False
    if not any(line.startswith("+++ b/") for line in lines):
        return False
    if not any(line.startswith("@@ ") for line in lines):
        return False
    for line in lines:
        if line.startswith(("diff --git ", "--- ", "+++ ")):
            for token in line.split()[1:]:
                if token.startswith(("a/", "b/")):
                    rel = token[2:]
                    pure = PurePosixPath(rel)
                    if pure.is_absolute() or ".." in pure.parts:
                        return False
    return True


def _resolve_artifact(root: Path, rel: str) -> tuple[Path | None, str | None]:
    if not _safe_relative(rel):
        return None, "path must be a safe relative path"
    try:
        resolved_root = root.resolve(strict=True)
    except OSError:
        return None, "artifact root is missing"
    cursor = root
    for part in PurePosixPath(rel).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            return None, "artifact path must not contain symlinks"
    try:
        resolved = (root / rel).resolve(strict=True)
    except OSError:
        return None, "artifact file is missing"
    if not resolved.is_relative_to(resolved_root):
        return None, "artifact resolves outside artifact root"
    if not resolved.is_file():
        return None, "artifact must be a regular file"
    return resolved, None


def _resolve_cwd(root: Path, rel: str) -> tuple[Path | None, str | None]:
    if not _safe_relative(rel):
        return None, "cwd must be a safe relative path"
    try:
        resolved_root = root.resolve(strict=True)
    except OSError:
        return None, "artifact root is missing"
    cursor = root
    for part in PurePosixPath(rel).parts:
        cursor = cursor / part
        if cursor.is_symlink():
            return None, "cwd must not contain symlinks"
    try:
        resolved = (root / rel).resolve(strict=True)
    except OSError:
        return None, "cwd is missing"
    if not resolved.is_relative_to(resolved_root) or not resolved.is_dir():
        return None, "cwd must be a directory inside artifact root"
    return resolved, None


def _valid_command_argv(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(
        isinstance(arg, str) and bool(arg) and "\x00" not in arg for arg in value
    )


def _trusted_executable(name: Any) -> Path | None:
    if not isinstance(name, str) or "/" in name or "\\" in name:
        return None
    entries: list[str] = []
    for path in TRUSTED_PATH_CANDIDATES:
        try:
            resolved = path.resolve(strict=True)
            mode = resolved.stat().st_mode
        except OSError:
            continue
        if resolved.is_dir() and not resolved.is_symlink() and mode & 0o022 == 0:
            entries.append(str(resolved))
    found = shutil.which(name, path=os.pathsep.join(dict.fromkeys(entries))) if entries else None
    if found is None:
        return None
    try:
        return Path(found).resolve(strict=True)
    except OSError:
        return None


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
        if not isinstance(item, dict) or item.get("passed") is not True or not _valid_id(item.get("assertion_id")):
            return [], False
        ids.append(item["assertion_id"])
    return list(dict.fromkeys(ids)), True


def _valid_runtime_record(record: dict[str, Any], runner_script_hash: str) -> bool:
    try:
        uuid.UUID(record.get("run_id", ""))
        datetime.fromisoformat(record.get("started_at", ""))
    except (ValueError, TypeError):
        return False
    executable = _trusted_executable(record.get("executable_name"))
    command_argv = record.get("command_argv")
    if executable is None or not _valid_command_argv(command_argv):
        return False
    actual_executable_hash = _sha256(executable)
    executed_command = [str(executable), *command_argv[1:]]
    actual_argv_hash = hashlib.sha256(
        json.dumps(executed_command, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return (
        record.get("runner_id") == RUNNER_ID
        and record.get("validation_scope") in VALIDATION_SCOPES
        and type(record.get("duration_ms")) is int
        and record["duration_ms"] >= 0
        and type(record.get("timed_out")) is bool
        and HEX64_RE.fullmatch(str(record.get("stdout_sha256", ""))) is not None
        and HEX64_RE.fullmatch(str(record.get("stderr_sha256", ""))) is not None
        and isinstance(record.get("executable_name"), str)
        and record.get("executable_name") in {"python", "python3", "pytest", "node", "npm", "pnpm", "yarn", "go", "cargo", "mvn", "gradle", "gradlew"}
        and record.get("executable_name") == command_argv[0]
        and record.get("executable_sha256") == actual_executable_hash
        and record.get("executed_argv_sha256") == actual_argv_hash
        and HEX64_RE.fullmatch(str(record.get("assertion_report_sha256", ""))) is not None
        and _valid_id(record.get("assertion_report_artifact_id"))
        and record.get("runner_script_sha256") == runner_script_hash
    )


def _load_json_object(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def audit(contract: dict[str, Any], artifact_root: Path) -> list[str]:
    errors: list[str] = []
    try:
        artifact_root.resolve(strict=True)
    except OSError:
        return ["artifact root is missing"]
    if artifact_root.is_symlink() or not artifact_root.is_dir():
        return ["artifact root must be a real directory, not a symlink"]
    runner_script_hash = _sha256(Path(__file__).with_name("run_validation.py"))
    capabilities = contract.get("capabilities")
    requirements = contract.get("requirements")
    artifacts = contract.get("artifacts")
    validations = contract.get("validations")
    gates = contract.get("gates")
    summary = contract.get("summary")

    if not isinstance(capabilities, list):
        return ["capabilities must be an array"]
    valid_capabilities: list[str] = []
    for idx, capability in enumerate(capabilities):
        if not _valid_id(capability):
            errors.append(f"capabilities[{idx}] must be a non-empty string")
        else:
            valid_capabilities.append(capability)
    unknown_capabilities = [c for c in valid_capabilities if c not in CAPABILITY_GATES]
    if unknown_capabilities:
        errors.append("unknown capabilities: " + ", ".join(unknown_capabilities))
    if len(set(valid_capabilities)) != len(valid_capabilities):
        errors.append("capabilities must not contain duplicates")
    for name, value in (("requirements", requirements), ("artifacts", artifacts), ("validations", validations), ("gates", gates)):
        if not isinstance(value, list):
            errors.append(f"{name} must be an array")
    if not isinstance(summary, dict):
        errors.append("summary must be an object")
    if errors:
        return errors

    req_by_id: dict[str, dict[str, Any]] = {}
    for idx, req in enumerate(requirements):
        where = f"requirements[{idx}]"
        if not isinstance(req, dict):
            errors.append(f"{where} must be an object")
            continue
        req_id = req.get("requirement_id")
        if not _valid_id(req_id):
            errors.append(f"{where}.requirement_id must be a valid string ID")
            continue
        if req_id in req_by_id:
            errors.append(f"duplicate requirement_id: {req_id}")
        req_by_id[req_id] = req
        if type(req.get("mandatory")) is not bool:
            errors.append(f"{req_id}: mandatory must be boolean")
        if not _enum(req.get("status"), REQ_STATUSES):
            errors.append(f"{req_id}: invalid status")
        if not _nonempty(req.get("user_request")):
            errors.append(f"{req_id}: user_request is required")
        capability = req.get("capability")
        if not _valid_id(capability) or capability not in valid_capabilities:
            errors.append(f"{req_id}: capability must be a declared string capability")
        if not _nonempty(req.get("expected_behavior")):
            errors.append(f"{req_id}: expected_behavior is required")
        for field in ("implementation_refs", "artifact_ids", "validation_ids"):
            values = _safe_id_list(req.get(field), f"{req_id}.{field}", errors)
            if req.get("status") == "PASS" and not values:
                errors.append(f"{req_id}: PASS requires {field}")

    artifact_by_id: dict[str, dict[str, Any]] = {}
    artifact_paths: dict[str, Path] = {}
    actual_hashes: dict[str, str] = {}
    for idx, artifact in enumerate(artifacts):
        where = f"artifacts[{idx}]"
        if not isinstance(artifact, dict):
            errors.append(f"{where} must be an object")
            continue
        artifact_id = artifact.get("artifact_id")
        if not _valid_id(artifact_id):
            errors.append(f"{where}.artifact_id must be a valid string ID")
            continue
        if artifact_id in artifact_by_id:
            errors.append(f"duplicate artifact_id: {artifact_id}")
        artifact_by_id[artifact_id] = artifact
        if not _enum(artifact.get("role"), ARTIFACT_ROLES):
            errors.append(f"{artifact_id}: invalid role")
        rel = artifact.get("path")
        if not isinstance(rel, str):
            errors.append(f"{artifact_id}: path must be a string")
            continue
        file_path, path_error = _resolve_artifact(artifact_root, rel)
        if path_error:
            errors.append(f"{artifact_id}: {path_error}")
            continue
        assert file_path is not None
        artifact_paths[artifact_id] = file_path
        actual_size = file_path.stat().st_size
        if type(artifact.get("size")) is not int or artifact.get("size") != actual_size:
            errors.append(f"{artifact_id}: size does not match final file")
        if _enum(artifact.get("role"), {"implementation", "entrypoint", "dependency", "helper", "test"}) and actual_size == 0:
            errors.append(f"{artifact_id}: executable/code artifact must not be empty")
        actual_hash = _sha256(file_path)
        actual_hashes[artifact_id] = actual_hash
        if artifact.get("role") == "version-evidence" and not _valid_version_evidence(file_path):
            errors.append(f"{artifact_id}: version-evidence must contain component, observed_version, source_locator and coordinate_kind")
        if artifact.get("role") == "patch" and not _valid_patch(file_path):
            errors.append(f"{artifact_id}: patch artifact is not a valid unified git patch")
        if artifact.get("sha256") != actual_hash:
            errors.append(f"{artifact_id}: sha256 does not match final file")
        req_ids = _safe_id_list(artifact.get("requirement_ids"), f"{artifact_id}.requirement_ids", errors, nonempty=True)
        for req_id in req_ids:
            if req_id not in req_by_id:
                errors.append(f"{artifact_id}: unknown requirement {req_id}")
        _safe_id_list(artifact.get("validation_ids"), f"{artifact_id}.validation_ids", errors)

    validation_by_id: dict[str, dict[str, Any]] = {}
    trusted_pass_validations: set[str] = set()
    for idx, validation in enumerate(validations):
        where = f"validations[{idx}]"
        if not isinstance(validation, dict):
            errors.append(f"{where} must be an object")
            continue
        validation_id = validation.get("validation_id")
        if not _valid_id(validation_id):
            errors.append(f"{where}.validation_id must be a valid string ID")
            continue
        if validation_id in validation_by_id:
            errors.append(f"duplicate validation_id: {validation_id}")
        validation_by_id[validation_id] = validation
        status = validation.get("status")
        if not _enum(status, REQ_STATUSES):
            errors.append(f"{validation_id}: invalid status")
            continue
        validation_requirement_ids = _safe_id_list(
            validation.get("requirement_ids"), f"{validation_id}.requirement_ids", errors, nonempty=True
        )
        record_id = validation.get("record_artifact_id")
        record_artifact = artifact_by_id.get(record_id) if _valid_id(record_id) else None
        record_path = artifact_paths.get(record_id) if _valid_id(record_id) else None
        distribution_source_id = validation.get("distribution_command_source_artifact_id")
        distribution_source_artifact = artifact_by_id.get(distribution_source_id) if _valid_id(distribution_source_id) else None
        assertion_report_id = validation.get("assertion_report_artifact_id")
        assertion_report_artifact = artifact_by_id.get(assertion_report_id) if _valid_id(assertion_report_id) else None
        if status == "PASS":
            before = len(errors)
            if validation.get("executed") is not True:
                errors.append(f"{validation_id}: PASS must be executed")
            if validation.get("runner_id") != RUNNER_ID:
                errors.append(f"{validation_id}: PASS requires the approved validation runner")
            if not _enum(validation.get("validation_scope"), VALIDATION_SCOPES):
                errors.append(f"{validation_id}: PASS requires a valid validation_scope")
            try:
                uuid.UUID(validation.get("run_id", ""))
            except (ValueError, TypeError):
                errors.append(f"{validation_id}: PASS requires a valid run_id")
            if type(validation.get("exit_code")) is not int or validation.get("exit_code") != 0:
                errors.append(f"{validation_id}: PASS requires integer exit_code 0")
            command_argv = validation.get("command_argv")
            if not _valid_command_argv(command_argv):
                errors.append(f"{validation_id}: PASS requires a safe command_argv array")
            cwd = validation.get("cwd")
            if not isinstance(cwd, str):
                errors.append(f"{validation_id}: PASS requires a relative cwd")
            else:
                _, cwd_error = _resolve_cwd(artifact_root, cwd)
                if cwd_error:
                    errors.append(f"{validation_id}: {cwd_error}")
            assertion_ids = _safe_id_list(
                validation.get("assertion_ids"), f"{validation_id}.assertion_ids", errors, nonempty=True
            )
            hashes = validation.get("artifact_hashes")
            if not isinstance(hashes, dict) or not hashes:
                errors.append(f"{validation_id}: PASS requires artifact_hashes")
                hashes = {}
            for artifact_id, observed_hash in hashes.items():
                if not _valid_id(artifact_id):
                    errors.append(f"{validation_id}: artifact hash key must be a valid ID")
                elif artifact_id not in artifact_by_id:
                    errors.append(f"{validation_id}: unknown artifact {artifact_id}")
                elif actual_hashes.get(artifact_id) != observed_hash:
                    errors.append(f"{validation_id}: stale artifact hash for {artifact_id}")
            if validation.get("validation_scope") == "distribution":
                if distribution_source_artifact is None or distribution_source_artifact.get("role") not in {"dependency", "readme"}:
                    errors.append(f"{validation_id}: distribution requires dependency/readme command source artifact")
                else:
                    source_path = artifact_paths.get(distribution_source_id)
                    if command_argv == ["npm", "test"]:
                        try:
                            package = json.loads(source_path.read_text(encoding="utf-8")) if source_path else {}
                        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                            package = {}
                        if not isinstance(package.get("scripts"), dict) or not isinstance(package["scripts"].get("test"), str) or not package["scripts"]["test"].strip():
                            errors.append(f"{validation_id}: npm distribution command needs package test script")
                    else:
                        command_text = " ".join(command_argv)
                        if source_path is None or command_text not in source_path.read_text(encoding="utf-8", errors="ignore"):
                            errors.append(f"{validation_id}: distribution command is not declared by source artifact")
            if assertion_report_artifact is None or assertion_report_artifact.get("role") != "assertion-report":
                errors.append(f"{validation_id}: PASS requires an assertion-report artifact")
            elif hashes.get(assertion_report_id) != actual_hashes.get(assertion_report_id):
                errors.append(f"{validation_id}: assertion report hash is stale or missing")
            else:
                report_path = artifact_paths.get(assertion_report_id)
                report_assertions, report_ok = _read_assertion_report(report_path) if report_path else ([], False)
                if not report_ok or report_assertions != assertion_ids:
                    errors.append(f"{validation_id}: assertion_ids must come from the passed assertion report")
            if record_artifact is None or record_artifact.get("role") != "validation-log" or record_path is None:
                errors.append(f"{validation_id}: PASS requires a validation-log artifact")
            else:
                record = _load_json_object(record_path)
                expected = {
                    "validation_id": validation_id,
                    "runner_id": validation.get("runner_id"),
                    "validation_scope": validation.get("validation_scope"),
                    "run_id": validation.get("run_id"),
                    "command_argv": command_argv,
                    "cwd": cwd,
                    "exit_code": validation.get("exit_code"),
                    "assertion_ids": assertion_ids,
                    "artifact_hashes": hashes,
                    "assertion_report_artifact_id": assertion_report_id,
                }
                if (
                    record is None
                    or not _valid_runtime_record(record, runner_script_hash)
                    or any(record.get(key) != value for key, value in expected.items())
                    or record.get("timed_out") is not False
                    or record.get("assertion_report_sha256") != actual_hashes.get(assertion_report_id)
                ):
                    errors.append(f"{validation_id}: validation-log is not valid runner evidence")
            if len(errors) == before:
                trusted_pass_validations.add(validation_id)
        for req_id in validation_requirement_ids:
            if req_id not in req_by_id:
                errors.append(f"{validation_id}: unknown requirement {req_id}")

    for artifact_id, artifact in artifact_by_id.items():
        requirement_ids = _safe_id_list(artifact.get("requirement_ids"), f"{artifact_id}.requirement_ids", errors)
        for req_id in requirement_ids:
            req = req_by_id.get(req_id)
            if req is not None and artifact_id not in (req.get("artifact_ids") or []):
                errors.append(f"{artifact_id}: requirement {req_id} does not link back to artifact")
        validation_ids = _safe_id_list(artifact.get("validation_ids"), f"{artifact_id}.validation_ids", errors)
        for validation_id in validation_ids:
            validation = validation_by_id.get(validation_id)
            if validation is None:
                errors.append(f"{artifact_id}: unknown validation_id {validation_id}")
            elif artifact_id not in (validation.get("artifact_hashes") or {}) and validation.get("record_artifact_id") != artifact_id:
                errors.append(f"{artifact_id}: validation {validation_id} does not link back to artifact")

    for req_id, req in req_by_id.items():
        req_artifacts = _safe_id_list(req.get("artifact_ids"), f"{req_id}.artifact_ids", errors)
        req_validations = _safe_id_list(req.get("validation_ids"), f"{req_id}.validation_ids", errors)
        for artifact_id in req_artifacts:
            artifact = artifact_by_id.get(artifact_id)
            if artifact is None:
                errors.append(f"{req_id}: unknown artifact_id {artifact_id}")
            elif req_id not in artifact.get("requirement_ids", []):
                errors.append(f"{req_id}: artifact {artifact_id} does not link back to requirement")
        covered_artifacts: set[str] = set()
        for validation_id in req_validations:
            validation = validation_by_id.get(validation_id)
            if validation is None:
                errors.append(f"{req_id}: unknown validation_id {validation_id}")
                continue
            if req_id not in (validation.get("requirement_ids") or []):
                errors.append(f"{req_id}: validation {validation_id} does not link back to requirement")
            if req.get("status") == "PASS" and validation_id not in trusted_pass_validations:
                errors.append(f"{req_id}: PASS lacks trusted validation {validation_id}")
            covered_artifacts.update((validation.get("artifact_hashes") or {}).keys())
        if req.get("status") == "PASS":
            for artifact_id in req_artifacts:
                artifact = artifact_by_id.get(artifact_id, {})
                if artifact.get("role") != "validation-log" and artifact_id not in covered_artifacts:
                    errors.append(f"{req_id}: artifact {artifact_id} is not covered by linked validation")

    for validation_id, validation in validation_by_id.items():
        for req_id in _safe_id_list(validation.get("requirement_ids"), f"{validation_id}.requirement_ids", errors):
            req = req_by_id.get(req_id)
            if req is not None and validation_id not in (req.get("validation_ids") or []):
                errors.append(f"{validation_id}: requirement {req_id} does not link back to validation")
        for artifact_id in (validation.get("artifact_hashes") or {}):
            artifact = artifact_by_id.get(artifact_id)
            if artifact is not None and validation_id not in (artifact.get("validation_ids") or []):
                errors.append(f"{validation_id}: artifact {artifact_id} does not link back to validation")

    gate_by_id: dict[str, dict[str, Any]] = {}
    evidence_ids = set(artifact_by_id) | set(validation_by_id)
    for idx, gate in enumerate(gates):
        where = f"gates[{idx}]"
        if not isinstance(gate, dict):
            errors.append(f"{where} must be an object")
            continue
        gate_id = gate.get("gate_id")
        if not _valid_id(gate_id):
            errors.append(f"{where}.gate_id must be a valid string ID")
            continue
        if gate_id in gate_by_id:
            errors.append(f"duplicate gate_id: {gate_id}")
        gate_by_id[gate_id] = gate
        if not _enum(gate.get("status"), REQ_STATUSES):
            errors.append(f"{gate_id}: invalid status")
        refs = _safe_id_list(gate.get("evidence_ids"), f"{gate_id}.evidence_ids", errors)
        for evidence_id in refs:
            if evidence_id not in evidence_ids:
                errors.append(f"{gate_id}: unknown evidence_id {evidence_id}")
        if gate.get("status") == "PASS":
            if not refs:
                errors.append(f"{gate_id}: PASS requires evidence_ids")
            if gate_id in RUNTIME_GATES:
                trusted_refs = [ref for ref in refs if ref in trusted_pass_validations]
                if not trusted_refs:
                    errors.append(f"{gate_id}: PASS requires trusted runtime validation evidence")
                required_assertion = GATE_ASSERTIONS.get(gate_id)
                if required_assertion and not any(
                    required_assertion in (validation_by_id[ref].get("assertion_ids") or []) for ref in trusted_refs
                ):
                    errors.append(f"{gate_id}: PASS requires assertion {required_assertion}")
            if gate_id == "artifact_integrity" and not any(ref in artifact_by_id for ref in refs):
                errors.append("artifact_integrity: PASS requires artifact evidence")
            if gate_id == "executable_entrypoint" and not any(
                artifact_by_id.get(ref, {}).get("role") == "entrypoint" for ref in refs
            ):
                errors.append("executable_entrypoint: PASS requires entrypoint artifact evidence")

    required_gates = set(ALWAYS_GATES)
    has_patch = any(artifact.get("role") == "patch" for artifact in artifact_by_id.values())
    if has_patch:
        required_gates.add("patch_applicability")
    for capability in valid_capabilities:
        required_gates.update(CAPABILITY_GATES.get(capability, set()))
    delivery_status = summary.get("delivery_status")
    if not _enum(delivery_status, DELIVERY_STATUSES):
        errors.append("summary.delivery_status is invalid")
    for gate_id in sorted(required_gates):
        gate = gate_by_id.get(gate_id)
        if gate is None:
            errors.append(f"missing applicable gate: {gate_id}")
        elif delivery_status == "PASS" and gate.get("status") != "PASS":
            errors.append(f"PASS delivery has non-PASS gate {gate_id}")

    if not req_by_id:
        errors.append("delivery contract requires at least one requirement")
    if delivery_status == "PASS":
        mandatory = [req for req in req_by_id.values() if req.get("mandatory") is True]
        if not mandatory:
            errors.append("PASS delivery requires at least one mandatory requirement")
        if not artifact_by_id:
            errors.append("PASS delivery requires artifacts")
        if not validation_by_id:
            errors.append("PASS delivery requires validations")
        distribution_validations = [
            validation_id for validation_id in trusted_pass_validations
            if validation_by_id[validation_id].get("validation_scope") == "distribution"
            and validation_by_id[validation_id].get("cwd") == "."
            and "ASSERT-DISTRIBUTION-COMMAND" in (validation_by_id[validation_id].get("assertion_ids") or [])
        ]
        if not distribution_validations:
            errors.append("PASS delivery requires trusted distribution validation from artifact root")
        if has_patch:
            patch_ids = {artifact_id for artifact_id, artifact in artifact_by_id.items() if artifact.get("role") == "patch"}
            patch_validations = [
                validation_id for validation_id in trusted_pass_validations
                if validation_by_id[validation_id].get("validation_scope") == "patch-check"
                and "ASSERT-PATCH-APPLIES" in (validation_by_id[validation_id].get("assertion_ids") or [])
                and patch_ids.issubset(set((validation_by_id[validation_id].get("artifact_hashes") or {}).keys()))
            ]
            if not patch_validations:
                errors.append("PASS delivery with patch requires trusted patch-check validation")
        required_roles: set[str] = set()
        for capability in valid_capabilities:
            required_roles.update(CAPABILITY_ARTIFACT_ROLES.get(capability, set()))
        present_roles = {artifact.get("role") for artifact in artifact_by_id.values()}
        for role in sorted(required_roles - present_roles):
            errors.append(f"PASS delivery is missing required artifact role {role}")
        for req_id, req in req_by_id.items():
            if req.get("mandatory") is True and req.get("status") != "PASS":
                errors.append(f"PASS delivery has non-PASS mandatory requirement {req_id}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit code-index/LSP delivery contract")
    parser.add_argument("contract", type=Path, help="Path to contract JSON")
    parser.add_argument("--artifact-root", type=Path, required=True, help="Final artifact root")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()
    try:
        contract = json.loads(args.contract.read_text(encoding="utf-8"))
        if not isinstance(contract, dict):
            raise ValueError("root must be an object")
        errors = audit(contract, args.artifact_root)
    except (OSError, UnicodeDecodeError):
        errors = ["cannot load UTF-8 contract or artifact metadata"]
    except json.JSONDecodeError:
        errors = ["contract must be valid JSON"]
    except (TypeError, ValueError):
        errors = ["contract schema is invalid"]
    result = {"ok": not errors, "errors": errors}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif errors:
        print("FAIL")
        for error in errors:
            print(f"- {error}")
    else:
        print("PASS")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
