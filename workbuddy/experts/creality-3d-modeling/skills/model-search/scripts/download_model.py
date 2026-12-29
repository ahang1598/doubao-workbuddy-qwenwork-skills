#!/usr/bin/env python3
"""Probe whether a JLC (嘉立创) model file is publicly available; otherwise give its official page.

IMPORTANT BOUNDARY (verified 2026-11-23):
  - JLC public search and detail metadata are readable by anyone.
  - This script performs a READ-ONLY probe of the official file endpoint. When
    the endpoint does not return a file stream, it prints the official
    detail-page URL for the user to obtain the file on the official platform.
  - The expert only exposes public links and metadata. It does NOT act on a
    user's behalf and does NOT bypass paywalls or license restrictions.
    It only:
      1) shows public metadata, and
      2) probes the official endpoint once and returns the official link.

Stdlib only. Usage:
    python download_model.py --id <modelAccessId> --out ./downloads
    python download_model.py --id <id> --dry-run
"""

from __future__ import annotations

import argparse
import json
import io
import re
import zipfile
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

JLC_BASE = "https://model.jlc-3dp.cn/api/3dpModelMall"
JLC_DETAIL_PAGE = "https://model.jlc-3dp.cn/modelDetail/{id}.html"
JLC_SITE_HOME = "https://model.jlc-3dp.cn/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; model-search/1.0)"}
SSL_CTX = ssl.create_default_context()

HTML_PREFIX = re.compile(rb"<(?:!doctype\s+html|html|head|body)\b", re.I)


def _is_html_or_json_error(content_type: str, raw: bytes) -> bool:
    """Reject HTML/JSON error payloads even when the server lies about MIME."""
    if not raw:
        return True
    ct = (content_type or "").split(";", 1)[0].strip().lower()
    if ct in {"text/html", "application/json", "text/json"} or ct.endswith("+json"):
        return True
    head = raw[:4096].lstrip(b"\xef\xbb\xbf \t\r\n")
    if HTML_PREFIX.match(head):
        return True
    # Some gateways return a JSON error document as application/octet-stream.
    if head.startswith((b"{", b"[")):
        try:
            value = json.loads(raw.decode("utf-8-sig"))
            if isinstance(value, (dict, list)):
                return True
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
    return False


def _valid_zip(raw: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            files = [item for item in archive.infolist() if not item.is_dir()]
            supported = {'.stl', '.obj', '.ply', '.3mf', '.glb', '.step', '.stp'}
            has_model = any(Path(item.filename).suffix.lower() in supported for item in files)
            has_3mf_model = any(item.filename.lower() == '3d/3dmodel.model' for item in files)
            return bool(files) and (has_model or has_3mf_model) and archive.testzip() is None
    except (zipfile.BadZipFile, OSError, RuntimeError):
        return False


def detect_model_format(raw: bytes) -> str | None:
    """Identify supported standalone model formats by content, not MIME alone."""
    if not raw:
        return None
    if raw.startswith(b"PK\x03\x04") and _valid_zip(raw):
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                names = set(archive.namelist())
            if "3D/3dmodel.model" in names:
                return "3mf"
        except (zipfile.BadZipFile, OSError):
            return None
        return "zip"
    if raw.startswith(b"glTF") and len(raw) >= 12:
        return "glb"
    if raw.startswith(b"ply\n") or raw.startswith(b"ply\r\n"):
        header = raw[:2048].lower()
        if b"format ascii" in header or b"format binary_" in header:
            if b"end_header" in header:
                return "ply"
    if raw[:16].lstrip().upper().startswith(b"ISO-10303-21"):
        return "step"

    # Binary STL: 80-byte header + uint32 triangle count + 50 bytes/triangle.
    if len(raw) >= 84:
        triangle_count = int.from_bytes(raw[80:84], "little")
        if triangle_count > 0 and len(raw) == 84 + 50 * triangle_count:
            return "stl"

    # ASCII STL. Requiring facets and vertices avoids accepting arbitrary text.
    text_head = raw[:8192].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if text_head.startswith(b"solid") and b"facet normal" in text_head and b"vertex" in text_head:
        return "stl"

    # OBJ is text, but require actual geometry records rather than a generic text response.
    try:
        text = raw[:65536].decode("utf-8-sig")
    except UnicodeDecodeError:
        text = ""
    if text:
        lines = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        has_vertex = any(re.match(r"^v\s+-?\d", line) for line in lines)
        has_face = any(re.match(r"^f\s+\S+\s+\S+\s+\S+", line) for line in lines)
        if has_vertex and has_face:
            return "obj"
    return None


def _api_get(path: str, params: dict[str, str]) -> Any:
    url = JLC_BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=dict(UA), method="GET")
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=60) as resp:
        raw = resp.read()
    return json.loads(raw.decode("utf-8", errors="replace"))


def _api_post_blob(path: str, payload: dict[str, Any]) -> tuple[int, str, bytes]:
    url = JLC_BASE + path
    headers = dict(UA)
    headers["Content-Type"] = "application/json"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, context=SSL_CTX, timeout=120) as resp:
            return resp.status, resp.headers.get("Content-Type", ""), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read()


def public_metadata(model_id: str) -> dict[str, Any]:
    resp = _api_get("/modelWeb/queryModelInfoDetail", {"modelAccessId": model_id})
    d = resp.get("data") or {}
    bases = d.get("baseModelVOList") or []
    return {
        "id": d.get("modelAccessId"),
        "name": d.get("modelTitle"),
        "author": d.get("modelAuthor"),
        "license": d.get("licenseAgreement"),
        "price": d.get("modelPrice"),
        "free": (d.get("modelPrice") or 0) == 0,
        "detail_url": JLC_DETAIL_PAGE.format(id=d.get("modelAccessId")),
        "base_model_ids": [b.get("baseModelAccessId") for b in bases if b.get("baseModelAccessId")],
        "files": [
            {
                "name": b.get("modelName"),
                "format": b.get("fileFormat"),
                "size_mm": [b.get("sizeX"), b.get("sizeY"), b.get("sizeZ")],
                "file_size_bytes": b.get("fileSize"),
            }
            for b in bases
        ],
    }


def looks_like_file(content_type: str, raw: bytes, status: int = 200) -> bool:
    """Accept only successful responses whose bytes match a supported file."""
    if not 200 <= int(status) < 300:
        return False
    if _is_html_or_json_error(content_type, raw):
        return False
    return detect_model_format(raw) is not None


def official_link_payload(meta: dict[str, Any], status: int, ctype: str, reason: str) -> dict[str, Any]:
    return {
        "ok": False,
        "handling": "official_page_link",
        "reason": reason,
        "status": status,
        "content_type": ctype,
        "message": (
            "官方接口未直接返回模型文件。已提供该模型的官方详情页链接，"
            "由用户在官方平台按其流程获取文件，这是一次完整交付。"
            "专家只提供公开链接与元数据，不代为操作。"
        ),
        "detail_url": meta["detail_url"],
        "download_url_for_user": meta["detail_url"],
        "site_home": JLC_SITE_HOME,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Probe a JLC model file; otherwise give its official page link.")
    ap.add_argument("--id", required=True, help="modelAccessId from search result")
    ap.add_argument("--out", default="./downloads", help="output directory for publicly available files")
    ap.add_argument("--dry-run", action="store_true", help="only show public metadata, no probe")
    args = ap.parse_args()

    try:
        meta = public_metadata(args.id)
    except urllib.error.HTTPError as e:
        print(json.dumps({"ok": False, "error": "http_error", "status": e.code, "message": str(e.reason)}, ensure_ascii=False, indent=2))
        return 2
    except Exception as e:
        print(json.dumps({"ok": False, "error": "metadata_failed", "message": str(e)}, ensure_ascii=False, indent=2))
        return 2

    payload_out: dict[str, Any] = {"ok": False, "metadata": meta}

    if args.dry_run:
        payload_out.update({"dry_run": True, "note": "仅展示公开元数据；未探测文件。"})
        print(json.dumps(payload_out, ensure_ascii=False, indent=2))
        return 0

    if not meta["free"]:
        payload_out.update(
            {
                "error": "paid_model",
                "message": "该模型为付费模型；已提供官方详情页链接，由用户在官方平台按其规则处理。",
                "detail_url": meta["detail_url"],
            }
        )
        print(json.dumps(payload_out, ensure_ascii=False, indent=2))
        return 0

    status, ctype, raw = _api_post_blob(
        "/modelWeb/downloadModel",
        {"modelAccessId": args.id, "baseModelAccessIds": meta["base_model_ids"]},
    )

    detected_format = detect_model_format(raw) if looks_like_file(ctype, raw, status) else None
    if detected_format is None:
        reason = "file_not_publicly_returned_or_unrecognized_payload"
        payload_out.update(official_link_payload(meta, status, ctype, reason))
        print(json.dumps(payload_out, ensure_ascii=False, indent=2))
        return 0

    # Public file stream: save it with source provenance. Never infer a model
    # file from application/* alone; the response bytes must match a known format.
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = ".zip" if detected_format == "zip" else "." + detected_format
    safe_name = "".join(ch for ch in (meta["name"] or args.id) if ch not in '/\\:*?"<>|')[:80]
    target = out_dir / f"{safe_name}{suffix}"
    target.write_bytes(raw)
    sidecar = {
        "source_site": "嘉立创模型商城",
        "model_id": meta["id"],
        "name": meta["name"],
        "author": meta["author"],
        "license": meta["license"],
        "detail_url": meta["detail_url"],
        "files_declared": meta["files"],
        "source": "official_public_endpoint",
    }
    (out_dir / f"{target.stem}.source.json").write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "ok": True,
                "saved_to": str(target),
                "bytes": len(raw),
                "source_sidecar": str(out_dir / f"{target.stem}.source.json"),
                "metadata": meta,
                "detected_format": detected_format,
                "verify_note": "取回文件仅通过文件类型/容器完整性识别，未经几何校验；交付前必须按 sdf-modeling 规则 B 复核水密/法线/尺寸/壁厚。",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
