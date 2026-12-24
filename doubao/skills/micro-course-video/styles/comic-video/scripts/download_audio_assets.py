#!/usr/bin/env python3
"""Download history comic audio-manifest assets concurrently."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

AUDIO_SCHEMA = "HISTORY_COMIC_AUDIO_MANIFEST"


BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
BLOCKED_HOST_PREFIXES = ("127.", "10.", "192.168.", "169.254.", "::1")


def assert_public_http_url(url: str, label: str) -> None:
    """Reject non-HTTP(S) schemes and local/intranet hosts before downloading."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"{label} must be an HTTP(S) URL")
    host = (parsed.hostname or "").lower()
    if (
        not host
        or host in BLOCKED_HOSTS
        or host.startswith(BLOCKED_HOST_PREFIXES)
        or host.endswith(".local")
    ):
        raise ValueError(f"{label} must point to a public host, got: {host or '<empty>'}")


def load_assets(path: Path) -> list[dict[str, str]]:
    payload: Any = json.loads(path.read_text(encoding="utf-8"))
    schema = payload.get("schema") if isinstance(payload, dict) else None
    if schema != AUDIO_SCHEMA:
        raise ValueError(f"unsupported audio manifest schema: {schema}")
    assets = payload.get("assets") if isinstance(payload, dict) else None
    if not isinstance(assets, list) or not assets:
        raise ValueError("manifest must contain a non-empty assets list")

    normalized: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    seen_outputs: set[str] = set()
    for index, item in enumerate(assets, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"asset #{index} must be an object")
        if item.get("type") == "timing_only" or item.get("timing_only", False):
            continue
        if item.get("type") != "narration":
            raise ValueError("only narration assets may be downloaded; role dialogue is no longer supported")
        asset_id = str(
            item.get("segment_id")
            or item.get("shot_id")
            or item.get("id")
            or ""
        ).strip()
        url = str(item.get("url", "")).strip()
        output = str(item.get("output") or item.get("path") or "").strip()
        if not asset_id or not url or not output:
            raise ValueError(f"asset #{index} requires segment_id/id, url, and output")
        assert_public_http_url(url, f"asset {asset_id}")
        if asset_id in seen_ids:
            raise ValueError(f"duplicate asset id: {asset_id}")
        if output in seen_outputs:
            raise ValueError(f"duplicate output path: {output}")
        seen_ids.add(asset_id)
        seen_outputs.add(output)
        normalized.append({"id": asset_id, "url": url, "output": output})
    if not normalized:
        raise ValueError("manifest contains no downloadable audio assets")
    return normalized


def download_one(asset: dict[str, str], base_dir: Path, retries: int, timeout: float, min_bytes: int) -> dict[str, Any]:
    destination = Path(asset["output"])
    if not destination.is_absolute():
        destination = base_dir / destination
    destination = destination.resolve()
    try:
        destination.relative_to(base_dir.resolve())
    except ValueError as exc:
        raise ValueError(f"audio output escapes base directory: {asset['output']}") from exc
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_file() and destination.stat().st_size >= min_bytes:
        return {"id": asset["id"], "status": "skipped", "path": str(destination), "size_bytes": destination.stat().st_size, "attempts": 0}
    part = destination.with_name(f"{destination.name}.part")
    last_error = "unknown error"
    for attempt in range(1, retries + 2):
        try:
            request = Request(asset["url"], headers={"User-Agent": "comic-video/1"})
            with urlopen(request, timeout=timeout) as response, part.open("wb") as output_file:
                while chunk := response.read(1024 * 1024):
                    output_file.write(chunk)
            size = part.stat().st_size
            if size < min_bytes:
                raise RuntimeError(f"downloaded only {size} bytes")
            part.replace(destination)
            return {"id": asset["id"], "status": "downloaded", "path": str(destination), "size_bytes": size, "attempts": attempt}
        except (HTTPError, URLError, OSError, RuntimeError) as error:
            last_error = str(error)
            part.unlink(missing_ok=True)
            if attempt <= retries:
                time.sleep(min(2 ** (attempt - 1), 8))
    return {"id": asset["id"], "status": "failed", "path": str(destination), "attempts": retries + 1, "error": last_error}


def main() -> int:
    parser = argparse.ArgumentParser(description="Download audio manifest assets concurrently")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--base-dir", type=Path, default=Path.cwd())
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--min-bytes", type=int, default=128)
    args = parser.parse_args()
    if not 1 <= args.workers <= 16:
        parser.error("--workers must be between 1 and 16")
    if not 0 <= args.retries <= 8:
        parser.error("--retries must be between 0 and 8")
    if args.timeout <= 0 or args.min_bytes <= 0:
        parser.error("--timeout and --min-bytes must be positive")
    if not args.manifest.is_file():
        parser.error(f"manifest does not exist: {args.manifest}")
    try:
        assets = load_assets(args.manifest)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        parser.error(str(error))
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(args.workers, len(assets))) as executor:
        futures = {executor.submit(download_one, asset, args.base_dir.resolve(), args.retries, args.timeout, args.min_bytes): asset["id"] for asset in assets}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                results.append({"id": futures[future], "status": "failed", "error": str(error)})
    order = {asset["id"]: index for index, asset in enumerate(assets)}
    results.sort(key=lambda item: order[item["id"]])
    counts = {status: sum(item["status"] == status for item in results) for status in ("downloaded", "skipped", "failed")}
    print(json.dumps({"total": len(results), **counts, "results": results}, ensure_ascii=False, indent=2))
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
