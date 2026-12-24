#!/usr/bin/env python3
"""Audit the executing release and one backend; no installs, renders or full-tree scan."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

from backend_catalog import BACKENDS, CAPABILITIES
from release_manifest import ASSET_SUFFIXES, COMMON_REQUIRED, FONT_FILES, MANIFEST_NAME, RELEASE_ID, SKILL_NAME, entry_release, entry_skill_name, required_files, sha_file


class AuditError(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


def fail(code: str, message: str) -> None:
    raise AuditError(code, message)


def safe_file(root: Path, relative: str) -> Path:
    if (not isinstance(relative, str) or not relative or "\\" in relative
            or any(ord(char) < 32 for char in relative) or PurePosixPath(relative).is_absolute()
            or any(part in ("", ".", "..") for part in relative.split("/"))):
        fail("MANIFEST_INVALID", "A selected manifest path is not a safe relative path")
    file = root / relative
    ancestors = [parent for parent in file.parents if parent != root and root in parent.parents]
    if file.is_symlink() or any(parent.is_symlink() for parent in ancestors) or root not in file.resolve().parents:
        fail("BUNDLE_PATH_MISMATCH", f"Selected resource escapes or links outside its release: {relative}")
    return file


def audit(root: Path, backend: str, expected_release: str = RELEASE_ID, *, capability: str | None = None) -> dict:
    root = Path(root).resolve()
    if backend not in BACKENDS:
        fail("BACKEND_UNKNOWN", "Select a backend declared by this release")
    if capability is not None:
        if capability not in CAPABILITIES:
            fail('CAPABILITY_UNKNOWN', 'Select a capability declared by this release')
        if CAPABILITIES[capability]['backend'] != backend:
            fail('CAPABILITY_BACKEND_MISMATCH', 'The selected capability requires its declared backend')
    if not root.is_dir():
        fail("BUNDLE_ROOT_MISSING", "The actual skill root does not exist")
    manifest_file = root / MANIFEST_NAME
    if not manifest_file.is_file():
        fail("RELEASE_MANIFEST_MISSING", "The actual root is an old or incomplete deployment; restore the matching release, do not change renderer")
    if manifest_file.is_symlink():
        fail("BUNDLE_PATH_MISMATCH", "The release manifest must belong to the actual root")
    try:
        manifest_bytes = manifest_file.read_bytes()
        manifest = json.loads(manifest_bytes)
    except (OSError, UnicodeError, ValueError):
        fail("MANIFEST_INVALID", "Cannot read a valid release manifest")
    if (not isinstance(manifest, dict) or type(manifest.get("schemaVersion")) is not int or manifest.get("schemaVersion") != 1
            or manifest.get("skillName") != SKILL_NAME or manifest.get("entrypoint") != "SKILL.md"
            or not isinstance(manifest.get("files"), dict) or not isinstance(manifest.get("groups"), dict)):
        fail("MANIFEST_INVALID", "Unsupported or incomplete release manifest")
    if manifest.get("releaseId") != expected_release:
        fail("RELEASE_MISMATCH", "Embedded instructions and actual releaseId disagree; restore the intended release")
    names = ["common", "fonts", f"backend:{backend}"]
    if "runtime" in BACKENDS[backend]:
        names.append("browser")
    if capability is not None:
        names.append(f'capability:{capability}')
    selected = set()
    for name in names:
        entries = manifest["groups"].get(name)
        if not isinstance(entries, list) or not entries or not all(isinstance(p, str) for p in entries):
            fail("MANIFEST_INVALID", f"Missing or invalid selected group: {name}")
        for relative in entries:
            if name == "common":
                allowed = relative in COMMON_REQUIRED or (relative.startswith("scripts/") and relative.count("/") == 1 and relative.endswith(".py"))
            elif name == "fonts":
                allowed = relative in FONT_FILES
            elif name == "browser":
                allowed = relative.startswith("assets/browser-runtime/")
            elif name.startswith('capability:'):
                item = CAPABILITIES[capability]
                allowed = relative == item['reference'] or relative.startswith(item['template'] + '/')
            else:
                item = BACKENDS[backend]
                allowed = (relative == item["reference"] or relative.startswith(item["template"] + "/")
                           or (backend == "three" and relative == "references/code-video-three-layout.md"))
            if not allowed:
                fail("MANIFEST_INVALID", "A selected group contains files belonging to another scope")
        selected.update(entries)
    required = required_files(backend, capability)
    if not required <= selected:
        fail("MANIFEST_INVALID", "Selected groups omit required release files")
    checked_files, checked_assets = [], []
    entry_sha = None
    for relative in sorted(selected):
        file = safe_file(root, relative)
        record = manifest["files"].get(relative)
        if (not isinstance(record, dict) or type(record.get("bytes")) is not int or record["bytes"] < 0
                or not isinstance(record.get("sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", record["sha256"])
                or record.get("kind") not in ("asset", "text")):
            fail("MANIFEST_INVALID", f"No valid inventory record for selected file: {relative}")
        if not file.is_file() or file.stat().st_size == 0:
            fail("SELECTED_FILES_MISSING", f"Required resource is missing or empty: {relative}; repair deployment rather than downgrade renderer")
        is_asset = file.suffix.lower() in ASSET_SUFFIXES
        if record["kind"] != ("asset" if is_asset else "text"):
            fail("MANIFEST_INVALID", f"Selected file classification is inconsistent: {relative}")
        if is_asset:
            if file.stat().st_size != record["bytes"]:
                fail("ASSET_SIZE_MISMATCH", f"Selected asset size differs from the release: {relative}")
            checked_assets.append({"path": relative, "bytes": record["bytes"], "verification": "presence-and-size"})
            continue
        if sha_file(file) != record["sha256"]:
            fail("BUNDLE_DIGEST_MISMATCH", f"Selected code or instructions differ from the release: {relative}")
        checked_files.append(relative)
        if relative == "SKILL.md":
            entry_sha = record["sha256"]
            if entry_release(file.read_text(encoding="utf-8")) != expected_release:
                fail("ENTRY_RELEASE_MISMATCH", "The actual SKILL.md releaseId disagrees with the expected release")
            if entry_skill_name(file.read_text(encoding="utf-8")) != SKILL_NAME:
                fail("ENTRY_NAME_MISMATCH", "The actual skill name disagrees with the release")
    return {"schemaVersion": 1, "status": "selected-audit-passed", "skillName": SKILL_NAME, "releaseId": manifest["releaseId"],
            "backend": backend, "capability": capability, "sourceRoot": str(root), "entrySha256": entry_sha,
            "manifestSha256": hashlib.sha256(manifest_bytes).hexdigest(), "checkedFiles": checked_files,
            "checkedAssets": checked_assets, "scope": "selected-backend-capability-and-common-files" if capability else "selected-backend-and-common-files",
            "fullBundleVerified": False, "dependenciesInstalled": False, "rendered": False}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", required=True, choices=tuple(BACKENDS))
    parser.add_argument('--capability', choices=tuple(CAPABILITIES))
    parser.add_argument("--expected-release", default=RELEASE_ID)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        report = audit(root, args.backend, args.expected_release, capability=args.capability)
    except AuditError as error:
        report = {"status": "failed", "sourceRoot": str(root), "backend": args.backend, 'capability': args.capability,
                  "error": {"code": error.code, "message": error.message}, "rendered": False}
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    except (OSError, UnicodeError, RuntimeError):
        print(json.dumps({"status": "failed", "sourceRoot": str(root),
                          "error": {"code": "AUDIT_IO_ERROR", "message": "Unable to inspect the selected release files"}}))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
