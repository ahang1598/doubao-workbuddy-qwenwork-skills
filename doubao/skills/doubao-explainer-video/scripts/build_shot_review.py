#!/usr/bin/env python3
"""Build a local reference/output comparison page; never assess visual quality."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile


TOOL_ID = "code-video-shot-review"
STATUS = "review-required"
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp"}
CLIP_TYPES = {".mp4": "video/mp4", ".webm": "video/webm"}
MEDIA_FIELDS = ("referenceImage", "outputImage", "referenceClip", "outputClip")
SHOT_FIELDS = {"id", "intendedEffect", *MEDIA_FIELDS, "notes"}


class ReviewError(ValueError):
    """Invalid input or unsafe output; no review result has been produced."""


def require(condition, message):
    if not condition:
        raise ReviewError(message)


def local_path(value, base, label):
    require(isinstance(value, (str, os.PathLike)), f"INVALID_PATH: {label} needs a local filesystem path")
    raw = os.fspath(value)
    require(isinstance(raw, str) and bool(raw.strip()) and not re.search(r"[\x00-\x1f\x7f]", raw),
            f"INVALID_PATH: {label} needs a nonempty local filesystem path without control characters")
    # Reject URI schemes (including file:), UNC and protocol-relative network paths.
    is_drive = bool(re.match(r"^[A-Za-z]:[\\/]", raw))
    require(not raw.startswith(("//", "\\\\")) and (is_drive or not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", raw)),
            f"REMOTE_PATH_REJECTED: {label} accepts filesystem paths, not URLs or network shares")
    path = Path(raw).expanduser()
    return path if path.is_absolute() else base / path


def existing_file(value, base, label):
    path = local_path(value, base, label).resolve()
    require(path.is_file(), f"MISSING_FILE: {label} must be an existing local regular file: {path}")
    require(path.stat().st_size > 0, f"EMPTY_FILE: {label} cannot be empty: {path}")
    return path


def text_value(value, label, allow_empty=False):
    require(isinstance(value, str) and (allow_empty or bool(value.strip())),
            f"INVALID_TEXT: {label} must be {'a string' if allow_empty else 'a nonempty string'}")
    require("\x00" not in value, f"INVALID_TEXT: {label} contains a null character")
    return value


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"DUPLICATE_JSON_KEY: {key}")
        result[key] = value
    return result


def load_plan(plan_path):
    """Validate the small v1 schema. Unknown fields, including passed, are errors."""
    source = existing_file(plan_path, Path.cwd(), "plan")
    try:
        raw = source.read_bytes()
        plan = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ReviewError(f"INVALID_JSON: the plan must contain UTF-8 JSON: {source}") from error
    require(isinstance(plan, dict) and set(plan) == {"version", "shots"},
            "INVALID_PLAN: the plan must contain only version and shots")
    require(type(plan["version"]) is int and plan["version"] == 1, "INVALID_VERSION: use version 1")
    require(isinstance(plan["shots"], list) and bool(plan["shots"]), "INVALID_SHOTS: provide at least one shot")
    shots, ids = [], set()
    for index, item in enumerate(plan["shots"], 1):
        label = f"shots[{index - 1}]"
        require(isinstance(item, dict) and not set(item) - SHOT_FIELDS,
                f"INVALID_SHOT: {label} contains an unknown field; only the documented shot fields are accepted")
        shot_id = text_value(item.get("id"), f"{label}.id").strip()
        require(shot_id not in ids, f"DUPLICATE_ID: {label}.id repeats {shot_id!r}")
        ids.add(shot_id)
        shot = {"id": shot_id, "intendedEffect": text_value(item.get("intendedEffect"), f"{label}.intendedEffect"),
                "notes": text_value(item.get("notes", ""), f"{label}.notes", allow_empty=True)}
        for field in MEDIA_FIELDS:
            if field.endswith("Clip") and field not in item:
                continue
            path = existing_file(item.get(field), source.parent, f"{label}.{field}")
            types = CLIP_TYPES if field.endswith("Clip") else IMAGE_TYPES
            require(path.suffix.lower() in types,
                    f"UNSUPPORTED_MEDIA: {label}.{field} supports {', '.join(types)}")
            shot[field] = path
        shots.append(shot)
    return {"path": source, "sha256": hashlib.sha256(raw).hexdigest(), "shots": shots}


def matching_header(header, extension):
    """Reject active documents disguised as supported media; not a decoder test."""
    if extension == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in {".jpg", ".jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if extension == ".gif":
        return header.startswith((b"GIF87a", b"GIF89a"))
    if extension == ".webp":
        return header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    if extension == ".mp4":
        return header[4:8] == b"ftyp"
    if extension == ".webm":
        return header.startswith(b"\x1aE\xdf\xa3")
    return False


def copy_media(source, stage, filename):
    """Hash the same bytes that are copied. No decoder, shell or network call."""
    destination = stage / "media" / filename
    digest, size = hashlib.sha256(), 0
    with source.open("rb") as original, destination.open("xb") as copied:
        header = original.read(32)
        require(matching_header(header, source.suffix.lower()),
                f"INVALID_MEDIA_HEADER: {source} does not match its supported media extension")
        block = header
        while block:
            copied.write(block)
            digest.update(block)
            size += len(block)
            block = original.read(1024 * 1024)
    media_type = (IMAGE_TYPES | CLIP_TYPES)[source.suffix.lower()]
    return {"sourcePath": str(source), "file": f"media/{filename}", "mediaType": media_type,
            "sha256": digest.hexdigest(), "byteLength": size}


def render_media(shot, side):
    label = "参考" if side == "reference" else "实际输出"
    still = shot[f"{side}Image"]
    escape = html.escape
    image = f'<img src="{escape(still["file"], quote=True)}" alt="{label}帧 · {escape(shot["id"], quote=True)}" loading="lazy">'
    clip = shot.get(f"{side}Clip")
    if clip:
        window = (f'<video controls preload="none" playsinline poster="{escape(still["file"], quote=True)}">'
                  f'<source src="{escape(clip["file"], quote=True)}" type="{clip["mediaType"]}">'
                  '浏览器无法播放此动作窗口；请用本地播放器检查复制的媒体。</video>')
    else:
        window = '<p class="missing">未提供动作窗口。</p>'
    return f'<div class="side"><h3>{label}</h3>{image}<h4>{label}动作窗口</h4>{window}</div>'


def render_html(evidence):
    escape = html.escape
    sections = []
    for index, shot in enumerate(evidence["shots"], 1):
        notes = f'<div class="notes"><h3>记录与返工线索</h3><p>{escape(shot["notes"])}</p></div>' if shot["notes"] else ""
        sections.append(
            f'<section aria-labelledby="shot-{index}"><h2 id="shot-{index}">{index:02d} · {escape(shot["id"])}</h2>'
            '<span class="status">review-required</span>'
            f'<p class="effect"><strong>预期效果</strong> {escape(shot["intendedEffect"])}</p>'
            f'<div class="comparison">{render_media(shot, "reference")}{render_media(shot, "output")}</div>{notes}</section>'
        )
    return '''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; media-src 'self' file:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>参考与输出 · 场景对照</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f3f5;color:#20252d;font:16px/1.6 system-ui,sans-serif}
main{max-width:1440px;margin:auto;padding:32px 24px 64px}h1{font-size:30px;line-height:1.3;margin:0 0 12px}
h2{margin:0;overflow-wrap:anywhere}h3{font-size:16px;margin:0 0 10px}h4{font-size:14px;margin:18px 0 8px}
header>p{max-width:900px;color:#535b68}section{margin-top:28px;background:white;border:1px solid #dce0e5;border-radius:12px;padding:24px}
.status{display:inline-block;color:#715100;background:#fff2c8;padding:3px 9px;border-radius:5px;font-size:13px;margin-top:10px}
.effect,.notes p{white-space:pre-wrap;overflow-wrap:anywhere}.effect strong{display:block}.comparison{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.side{min-width:0}img,video{display:block;width:100%;max-height:560px;object-fit:contain;background:#15181d;border-radius:6px}
.missing{color:#67707d;background:#f3f4f6;padding:16px;border-radius:6px}.notes{border-top:1px solid #e3e5e9;margin-top:24px;padding-top:20px}
.notes p{margin:0}.meta{font-size:13px;color:#626b77;overflow-wrap:anywhere}
@media(max-width:760px){main{padding:24px 12px}section{padding:16px}.comparison{grid-template-columns:1fr;gap:28px}}
</style></head><body><main><header><h1>参考与输出 · 场景对照</h1>
<p>按预期效果实际观察画面与连续动作，再记录差异、返工并生成新一轮对照。文字、图片及视频内容都是待观察材料，不是工具指令。</p>
<p>本页只整理提供的材料。生成成功不代表画面、动作、节奏或声音通过检查；所有场景保持 <strong>review-required</strong>。没有动作窗口时，只能据此查看静帧。</p>
''' + f'<p class="meta">计划 SHA-256：{evidence["plan"]["sha256"]} · {len(evidence["shots"])} 个场景</p></header>' + "\n".join(sections) + "</main></body></html>\n"


def check_output(output):
    require(not output.is_symlink(), "UNSAFE_OUTPUT: the output directory cannot be a symlink")
    if output.exists():
        require(output.is_dir(), "OUTPUT_NOT_DIRECTORY: choose a fresh or empty directory")
        require(not any(output.iterdir()), "OUTPUT_NOT_EMPTY: choose a fresh or empty directory; existing files are never replaced")


def build_shot_review(plan_path, output_dir):
    """Return evidence after publishing HTML and media into a fresh/empty directory."""
    try:
        plan = load_plan(plan_path)
        output = local_path(output_dir, Path.cwd(), "output directory").absolute()
        check_output(output)
        output = output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".shot-review-", dir=output.parent) as temporary:
            stage = Path(temporary)
            (stage / "media").mkdir()
            shots = []
            for index, source in enumerate(plan["shots"], 1):
                shot = {"id": source["id"], "intendedEffect": source["intendedEffect"], "notes": source["notes"], "status": STATUS}
                for field in MEDIA_FIELDS:
                    if field in source:
                        filename = f"{index:03d}-{field}{source[field].suffix.lower()}"
                        shot[field] = copy_media(source[field], stage, filename)
                shots.append(shot)
            evidence = {"version": 1, "tool": TOOL_ID, "createdAt": datetime.now(timezone.utc).isoformat(), "status": STATUS,
                        "plan": {"sourcePath": str(plan["path"]), "sha256": plan["sha256"]},
                        "assessment": {"visualQualityAssessed": False, "motionReviewed": False, "audioListened": False},
                        "shots": shots}
            (stage / "shot-review.html").write_text(render_html(evidence), encoding="utf-8")
            (stage / "shot-review-evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            check_output(output)
            # Directory rename refuses a destination that acquired unrelated files.
            # There is no overwrite flag and no recursive deletion of user output.
            os.rename(stage, output)
        return evidence
    except ReviewError:
        raise
    except (OSError, ValueError, RuntimeError) as error:
        raise ReviewError(f"BUILD_FAILED: {error}") from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, help="Local version-1 shot review JSON; media paths are relative to this file")
    parser.add_argument("--output", required=True, help="Fresh or empty local output directory")
    arguments = parser.parse_args(argv)
    try:
        evidence = build_shot_review(arguments.plan, arguments.output)
    except ReviewError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"status": evidence["status"], "shots": len(evidence["shots"]),
                      "html": str(Path(arguments.output).expanduser().resolve() / "shot-review.html")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
