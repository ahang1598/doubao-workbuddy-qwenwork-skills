#!/usr/bin/env python3
"""Check the standalone skill's local links, JSON resources and asset hashes.

Run without arguments for this bundle, or pass a copied skill directory.
This does not install dependencies, call voice services or render video.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def validate(root: Path) -> dict:
    root = root.resolve()
    errors = []
    required = [
        "SKILL.md", "agents/openai.yaml", "scripts/build_voice_request.py",
        "scripts/tests/test_build_voice_request.py",
        "assets/remotion-template/package.json",
        "assets/remotion-template/package-lock.json",
        "assets/remotion-template/README.md",
        "assets/remotion-template/schemas/video-plan.schema.json",
        "assets/remotion-template/video-plan.json",
        "assets/remotion-template/audio-registry.json",
        "assets/remotion-template/custom-renderers.json",
        "assets/remotion-template/public/fonts/OFL.txt",
        "assets/voice-profiles/default/profile.json",
        "scripts/backend_catalog.py", "scripts/init_backend.py", "scripts/check_environment.py",
        "scripts/compose_media.py", "scripts/export_voice_plan.py", "scripts/delivery_requirements.py", "scripts/build_caption_track.py",
        "assets/remotion-template/scripts/delivery-requirements.mjs", "assets/remotion-template/delivery-requirements.json",
        "scripts/release_manifest.py", "scripts/audit_install.py", "scripts/run_backend.py",
        "release-manifest.json", "scripts/render_quality.py", "scripts/check_layout.py", "references/code-video-layout.md", "references/code-video-visual-upgrade.md", "references/code-video-output-quality.md", "references/code-video-installation.md", "references/code-video-sound-design.md",
        "references/code-video-routing.md", "references/code-video-multi-backend.md",
        "references/code-video-hosts.md", "assets/composition-example.json",
        "assets/browser-runtime/scripts/render.mjs", "assets/browser-runtime/scripts/browser-entry.js",
    ]
    from backend_catalog import BACKENDS
    routes = tuple(BACKENDS)
    for route in routes:
        required.append(f"references/backends/{route}.md")
        if route != "remotion":
            required.append(f"assets/backends/{route}/video-config.json")
    for route in ("svg-canvas", "p5", "three", "native-canvas"):
        required += [f"assets/backends/{route}/package.json", f"assets/backends/{route}/package-lock.json"]
    required += ["assets/backends/manim/scene.py", "assets/backends/manim/scripts/render.py",
                 "assets/backends/manim/requirements.txt", "assets/backends/native-canvas/scripts/encode.py"]
    for relative in required:
        if not (root / relative).is_file():
            errors.append(f"Missing file: {relative}")

    links = 0
    files = list(root.rglob("*"))
    for file in files:
        if file.name in {"node_modules", "__pycache__", ".venv", ".DS_Store", "__MACOSX"} or file.name.startswith("._") or file.suffix == '.pyc':
            errors.append(f"Generated or platform-specific content: {file.relative_to(root)}")
        if file.suffix != ".md" or not file.is_file():
            continue
        for target in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", file.read_text(encoding="utf-8")):
            target = target.strip().removeprefix("<").removesuffix(">")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            links += 1
            destination = (file.parent / unquote(parsed.path)).resolve()
            if not destination.is_relative_to(root) or not destination.exists():
                errors.append(f"Invalid local link in {file.relative_to(root)}: {target}")

    documents = {}
    for file in files:
        if file.suffix == ".json" and file.is_file():
            try:
                documents[file.relative_to(root).as_posix()] = json.loads(file.read_text(encoding="utf-8"))
            except (ValueError, UnicodeError) as exc:
                errors.append(f"Invalid JSON: {file.relative_to(root)} ({exc})")

    prefix = "assets/remotion-template/"
    package = documents.get(prefix + "package.json", {})
    locked = documents.get(prefix + "package-lock.json", {}).get("packages", {}).get("", {})
    for section in ("dependencies", "devDependencies"):
        if package.get(section) != locked.get(section):
            errors.append(f"Package and lockfile disagree: {section}")

    for route in ("svg-canvas", "p5", "three", "native-canvas"):
        route_prefix = f"assets/backends/{route}/"
        route_package = documents.get(route_prefix + 'package.json', {})
        route_lock = documents.get(route_prefix + 'package-lock.json', {}).get('packages', {}).get('', {})
        for section in ('dependencies', 'devDependencies'):
            if route_package.get(section) != route_lock.get(section):
                errors.append(f"Package/lock mismatch: {route}/{section}")
        dependencies = route_package.get('dependencies', {})
        forbidden = {'remotion', 'p5.brush', 'gsap'}
        if route != 'p5': forbidden.add('p5')
        if route != 'three': forbidden.add('three')
        if set(dependencies) & forbidden:
            errors.append(f"Unselected route or optional dependency installed by default: {route}")

    plan = documents.get(prefix + "video-plan.json", {})
    font = plan.get("font", {}).get("file")
    if not font or not (root / prefix / "public" / font).is_file():
        errors.append("Template's configured font is missing")

    profile_path = "assets/voice-profiles/default/profile.json"
    profile = documents.get(profile_path, {})
    for reference in profile.get("references", []):
        file = (root / profile_path).parent / reference.get("file", "")
        if not file.resolve().is_relative_to(root) or not file.is_file():
            errors.append(f"Missing or external voice reference: {reference.get('id')}")
        elif hashlib.sha256(file.read_bytes()).hexdigest() != reference.get("sha256"):
            errors.append(f"Voice reference hash mismatch: {reference.get('id')}")

    # Publication validation is deliberately full; normal production uses the
    # selected-backend audit and does not hash unrelated routes or large media.
    try:
        from release_manifest import generate, MANIFEST_NAME
        rebuilt = generate(root, write=False)
        if documents.get(MANIFEST_NAME) != rebuilt:
            errors.append("Release manifest does not match the published file tree; regenerate it after edits")
    except (ValueError, OSError, ImportError) as exc:
        errors.append(f"Release inventory validation failed: {exc}")

    return {"status": "FAIL" if errors else "PASS", "local_links": links,
            "json_files": len(documents), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    result = validate(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
