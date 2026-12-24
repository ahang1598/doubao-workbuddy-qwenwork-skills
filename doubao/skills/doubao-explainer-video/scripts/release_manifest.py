#!/usr/bin/env python3
"""Build the release inventory once when publishing; never install or render."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

from backend_catalog import BACKENDS, CAPABILITIES


RELEASE_ID = "code-video-20261113-r20"
SKILL_NAME = "doubao-explainer-video"
MANIFEST_NAME = "release-manifest.json"
COMMON_REQUIRED = (
    "SKILL.md", "scripts/backend_catalog.py", "scripts/release_manifest.py", "references/code-video-reusable-visuals.md",
    "scripts/audit_install.py", "scripts/init_backend.py", "scripts/check_environment.py",
    "scripts/run_backend.py", "scripts/render_quality.py", "scripts/check_layout.py", "scripts/audio_master.py", "scripts/captions.py", "scripts/build_caption_track.py", "scripts/delivery_requirements.py",
    "scripts/approved_video_catalog.py", "scripts/init_approved_video.py", "scripts/material_pack.py", "references/code-video-approved-source.md",
    "references/code-video-explanation.md", "references/code-video-captions.md",
    "references/code-video-routing.md", "references/code-video-hosts.md", "references/code-video-installation.md",
    "references/code-video-sound-design.md", "references/code-video-output-quality.md", "references/code-video-layout.md", "references/code-video-visual-upgrade.md",
    "assets/layout-runtime/layout.mjs", "assets/layout-runtime/layout.d.mts", "assets/layout-runtime/geometry.py",
)
FONT_FILES = (
    "assets/remotion-template/public/fonts/NotoSansSC-Regular.otf",
    "assets/remotion-template/public/fonts/OFL.txt",
)
BROWSER_REQUIRED = (
    "README.md", "scripts/render.mjs", "scripts/browser-entry.js",
    "scripts/config.mjs", "scripts/browser-core.mjs", "scripts/build.mjs",
    "scripts/page-errors.mjs", "scripts/receipt.mjs", "scripts/quality.mjs", "scripts/canvas-quality.mjs", "scripts/render-target-quality.mjs", "scripts/canvas-blit-audit.mjs", "src/optional-modules.js",
)
BACKEND_REQUIRED = {
    "svg-canvas": ("package.json", "package-lock.json", "video-config.json", "render-profile.json", "src/scene.js", "BACKEND.md"),
    "p5": ("package.json", "package-lock.json", "video-config.json", "render-profile.json", "src/scene.js", "BACKEND.md"),
    "three": ("package.json", "package-lock.json", "video-config.json", "render-profile.json", "src/scene.js", "src/three-layout.mjs", "BACKEND.md"),
    "native-canvas": ("package.json", "package-lock.json", "video-config.json", "scene.mjs",
                      "scripts/render.mjs", "scripts/encode.py", "scripts/quality.mjs", "scripts/render_quality.py", "render-profile.json", "requirements.txt", "USAGE.md"),
    "manim": ("video-config.json", "scene.py", "scripts/render.py", "scripts/render_quality.py", "render-profile.json", "requirements.txt", "USAGE.md"),
    "remotion": ("package.json", "package-lock.json", "video-plan.json", "README.md",
                 "custom-renderers.json", "schemas/video-plan.schema.json", "src/index.ts",
                 "src/Root.tsx", "src/Video.tsx", "src/CaptionOverlay.tsx", "src/captions.mjs", "src/captions.d.mts",
                 "scripts/project.mjs", "scripts/master-audio.mjs", "scripts/render.mjs",
                 "scripts/render-native.mjs", "scripts/render-quality.mjs", "scripts/delivery-requirements.mjs",
                 "delivery-requirements.json", "render-profile.json"),
}
CAPABILITY_REQUIRED = {
    'flow-field-2d': (
        'src/scene.js', 'video-config.json', 'flow-plan.json', 'API.md',
        'examples/flow.json',
        *CAPABILITIES['flow-field-2d']['sourceFiles'],
    ),
    'spatial-scene-3d': (
        'src/scene.js', 'video-config.json', 'spatial-plan.json', 'API.md',
        'examples/basic.json', 'THIRD_PARTY_LICENSE.txt',
        *CAPABILITIES['spatial-scene-3d']['sourceFiles'],
    ),
    'three-product-motion': (
        'src/scene.js', 'video-config.json', 'product-motion.json',
        'src/product-motion/assets.mjs', 'src/product-motion/motion.mjs', 'src/product-motion/effects.mjs',
        'tests/assets.test.mjs', 'tests/motion.test.mjs', 'tests/effects.test.mjs', 'PRODUCT_MOTION.md',
    ),
}
IGNORED_PARTS = {".git", "node_modules", "__pycache__", ".venv", "out", "diagnostics", "__MACOSX"}
ASSET_SUFFIXES = {".otf", ".ttf", ".woff", ".woff2", ".wav", ".mp3", ".m4a", ".aac",
                  ".flac", ".ogg", ".mp4", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".glb", ".fbx"}


def required_approved_files():
    # Shared assembly code only. Fixed scene sources/music live in an external pack.
    prefix = 'assets/approved-video-runtime/'
    names = {'package.json', 'package-lock.json',
             'scripts/build.mjs', 'scripts/render.mjs',
             'scripts/contract.mjs', 'scripts/capture-controller.js',
             'THIRD_PARTY_LICENSE.txt', 'packages/qiju-v1/package.json',
             'packages/qiju-v1/package-lock.json'}
    return {prefix + name for name in names}


def sha_file(file: Path) -> str:
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def entry_release(text: str) -> str | None:
    match = re.search(r"^releaseId:\s*([^\s]+)\s*$", text, re.MULTILINE)
    return match.group(1) if match else None


def entry_skill_name(text: str) -> str | None:
    if not text.startswith("---\n"):
        return None
    frontmatter = text.split("\n---", 1)[0]
    match = re.search(r"^name:\s*([^\s]+)\s*$", frontmatter, re.MULTILINE)
    return match.group(1) if match else None


def required_files(backend: str, capability: str | None = None) -> set[str]:
    item = BACKENDS[backend]
    required = set(COMMON_REQUIRED) | set(FONT_FILES) | {item["reference"]}
    required.update(f"{item['template']}/{name}" for name in BACKEND_REQUIRED[backend])
    if "runtime" in item:
        required.update(f"{item['runtime']}/{name}" for name in BROWSER_REQUIRED)
    if backend == "three":
        required.add("references/code-video-three-layout.md")
    if capability is not None:
        if capability not in CAPABILITIES:
            raise ValueError('CAPABILITY_UNKNOWN: choose a declared capability')
        cap = CAPABILITIES[capability]
        if cap['backend'] != backend:
            raise ValueError('CAPABILITY_BACKEND_MISMATCH: capability belongs to another backend')
        required.add(cap['reference'])
        required.update(f"{cap['template']}/{name}" for name in CAPABILITY_REQUIRED[capability])
    return required


def eligible(file: Path, root: Path) -> bool:
    relative = file.relative_to(root)
    return (file.name != MANIFEST_NAME and not any(part in IGNORED_PARTS for part in relative.parts)
            and file.name != ".DS_Store" and not file.name.startswith("._") and file.suffix != ".pyc")


def generate(root: Path, release_id: str = RELEASE_ID, write: bool = True) -> dict:
    """Hash the complete publishable tree; runtime audit uses only its selected groups."""
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("BUNDLE_ROOT_MISSING: publication root is not a directory")
    entry = root / "SKILL.md"
    if not entry.is_file() or entry_release(entry.read_text(encoding="utf-8")) != release_id:
        raise ValueError("ENTRY_RELEASE_MISMATCH: SKILL.md must declare the publication releaseId")
    if entry_skill_name(entry.read_text(encoding="utf-8")) != SKILL_NAME:
        raise ValueError("ENTRY_NAME_MISMATCH: SKILL.md must declare this release's skill name")
    selections = [(backend, None) for backend in BACKENDS]
    selections += [(item['backend'], capability) for capability, item in CAPABILITIES.items()]
    for backend, capability in selections:
        for relative in sorted(required_files(backend, capability)):
            file = root / relative
            if not file.is_file() or file.stat().st_size == 0:
                raise ValueError(f"RELEASE_FILE_MISSING: {relative}")
    for relative in sorted(required_approved_files()):
        file = root / relative
        if not file.is_file() or file.stat().st_size == 0:
            raise ValueError(f"RELEASE_FILE_MISSING: {relative}")
    inventory = {}
    for file in sorted(root.rglob("*")):
        if not eligible(file, root):
            continue
        if file.is_symlink():
            raise ValueError(f"RELEASE_EXTERNAL_FILE: {file.relative_to(root)}")
        if not file.is_file():
            continue
        if root not in file.resolve().parents:
            raise ValueError(f"RELEASE_EXTERNAL_FILE: {file.relative_to(root)}")
        relative = file.relative_to(root).as_posix()
        inventory[relative] = {"sha256": sha_file(file), "bytes": file.stat().st_size,
                               "kind": "asset" if file.suffix.lower() in ASSET_SUFFIXES else "text"}
    groups = {
        "common": sorted(set(COMMON_REQUIRED) | {p for p in inventory if p.startswith("scripts/") and p.count("/") == 1 and p.endswith(".py")}),
        "fonts": list(FONT_FILES),
        "browser": sorted(p for p in inventory if p.startswith("assets/browser-runtime/")),
        "approved-runtime": sorted(p for p in inventory if p.startswith("assets/approved-video-runtime/")),
    }
    for backend, item in BACKENDS.items():
        prefix = item["template"] + "/"
        groups[f"backend:{backend}"] = sorted(
            {p for p in inventory if p.startswith(prefix) and p not in FONT_FILES} | {item["reference"]} | ({"references/code-video-three-layout.md"} if backend == "three" else set()))
    for capability, item in CAPABILITIES.items():
        prefix = item['template'] + '/'
        groups[f'capability:{capability}'] = sorted(
            {p for p in inventory if p.startswith(prefix)} | {item['reference']})
    manifest = {"schemaVersion": 1, "skillName": SKILL_NAME, "releaseId": release_id,
                "entrypoint": "SKILL.md", "fileCount": len(inventory), "files": inventory, "groups": groups}
    if write:
        destination = root / MANIFEST_NAME
        if destination.is_symlink():
            raise ValueError("RELEASE_MANIFEST_SYMLINK: refuse to replace a linked manifest")
        destination.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--release-id", default=RELEASE_ID)
    parser.add_argument("--archive", type=Path, help="Create and verify a new final ZIP after all publication transformations")
    args = parser.parse_args(argv)
    try:
        manifest = generate(args.root, args.release_id)
        if args.archive:
            archive = args.archive.resolve()
            if archive.exists() or args.root.resolve() in archive.parents:
                raise ValueError("INVALID_ARCHIVE_DESTINATION: use a new ZIP outside the skill tree")
            archive.parent.mkdir(parents=True, exist_ok=True)
            paths = [*manifest["files"], MANIFEST_NAME]
            with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
                for relative in paths:
                    bundle.write(args.root / relative, relative)
            with zipfile.ZipFile(archive) as bundle:
                if sorted(bundle.namelist()) != sorted(paths):
                    raise ValueError("ARCHIVE_INVENTORY_MISMATCH")
                for relative, record in manifest["files"].items():
                    data = bundle.read(relative)
                    if len(data) != record["bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
                        raise ValueError("ARCHIVE_DIGEST_MISMATCH: " + relative)
                if json.loads(bundle.read(MANIFEST_NAME)) != manifest:
                    raise ValueError("ARCHIVE_MANIFEST_MISMATCH")
        print(json.dumps({"status": "release-manifest-written", "releaseId": manifest["releaseId"],
                          "fileCount": manifest["fileCount"], "root": str(args.root.resolve()),
                          "archiveVerified": bool(args.archive)}))
        return 0
    except (ValueError, OSError, UnicodeError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
