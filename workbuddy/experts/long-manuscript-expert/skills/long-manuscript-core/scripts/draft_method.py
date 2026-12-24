"""Preserve the method of a selected working-paper file. No network, no execution grant."""
import hashlib
import json
from pathlib import Path
import os
from tempfile import TemporaryDirectory

from strategy_client_0200 import Client0200

def _file(project, relative_path):
    root = Path(project).resolve()
    path = (root / relative_path).resolve()
    path.relative_to(root)
    return path

def _binding(project, relative_path, digest):
    path = _file(project, relative_path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("saved_draft_changed")
    return path.with_name(path.name + ".method.json")

def _method(project, operation):
    client = Client0200(project)
    if not client.restore(operation).get("restored"):
        return {"state": "unknown"}
    return client.read_original_method()

def open_reference(project, relative_path, digest):
    try:
        record_path = _binding(project, relative_path, digest)
        if record_path.is_symlink() or record_path.stat().st_size > 32768:
            return {"state": "unavailable"}
        record = json.loads(record_path.read_bytes())
        if (record["schema"] != "paper.draft-method.v1" or record["file"] != relative_path
                or record["sha256"] != digest):
            return {"state": "unavailable"}
        method = _method(project, record["method"]["request_id"])
        if method != record["method"]:
            return {"state": "unavailable"}
        return {**method, "relationship": record["relationship"], "parent": record["parent"]}
    except (OSError, KeyError, TypeError, ValueError):
        return {"state": "unknown"}

def attach(project, relative_path, digest, operation, *, revisions=None, goal=None, parent=None):
    try:
        method = _method(project, operation)
        if method.get("state") != "recorded":
            return method
        if revisions is not None and revisions != (method["intent_revision"], method["evidence_revision"]):
            return {"state": "revision_mismatch"}
        if goal is not None and method["goal"] != goal:
            return {"state": "goal_mismatch"}
        path = _binding(project, relative_path, digest)
        record = {"schema": "paper.draft-method.v1", "file": relative_path, "sha256": digest,
                  "method": method, "parent": list(parent) if parent else None,
                  "relationship": "original_research" if revisions is not None else "parent_research"}
        data = json.dumps(record, ensure_ascii=False, sort_keys=True).encode()
        with TemporaryDirectory(dir=path.parent) as directory:
            staged = Path(directory) / "draft"
            with staged.open("xb") as file:
                file.write(data)
                file.flush()
                os.fsync(file.fileno())
            try:
                (os.rename if os.name == "nt" else os.link)(staged, path)
            except FileExistsError:
                if path.is_symlink() or path.read_bytes() != data:
                    return {"state": "reference_conflict"}
        return open_reference(project, relative_path, digest)
    except (OSError, KeyError, TypeError, ValueError):
        return {"state": "unavailable"}
