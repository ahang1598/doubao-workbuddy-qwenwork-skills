#!/usr/bin/env python3
"""Check the deterministic local prerequisites of the consolidated skill."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import sys


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    required_files = [
        "MODULE.md",
        ".skillignore",
        "assets/fonts/NotoSansCJKsc-Bold.otf",
        "assets/remotion-template/package.json",
        "assets/remotion-template/src/index.ts",
        "assets/remotion-template/src/Root.tsx",
        "assets/remotion-template/src/types.ts",
        "assets/remotion-template/src/Video.tsx",
        "scripts/validate_preproduction_package.py",
        "scripts/generate_production_artifacts.py",
        "scripts/audio_manifest_adapter.py",
        "scripts/prepare_bgm_asset.py",
        "scripts/prepare_remotion_project.py",
    ]
    for relative in required_files:
        path = ROOT / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"missing required file: {relative}")

    reference_pages = sorted(
        path for path in (ROOT / "assets/reference-pages").glob("style-reference-*")
        if path.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if len(reference_pages) != 5:
        errors.append(f"expected 5 visual reference pages, found {len(reference_pages)}")

    executables = {name: shutil.which(name) for name in ("node", "npm", "ffmpeg", "ffprobe")}
    for name, path in executables.items():
        if not path:
            errors.append(f"required executable not found: {name}")

    modules = {"PIL": importlib.util.find_spec("PIL") is not None}
    for name, available in modules.items():
        if not available:
            errors.append(f"required Python module not found: {name}")

    if sys.version_info < (3, 10):
        errors.append("Python 3.10 or newer is required")

    summary = {
        "ok": not errors,
        "skill_root": str(ROOT),
        "python": sys.version.split()[0],
        "executables": executables,
        "python_modules": modules,
        "visual_reference_count": len(reference_pages),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
