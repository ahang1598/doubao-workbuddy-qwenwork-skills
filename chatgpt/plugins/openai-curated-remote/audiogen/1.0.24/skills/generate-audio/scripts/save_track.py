"""Save one completed Sound resource link supplied on stdin."""

from __future__ import annotations

import json
import os
import re
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener  # noqa: TID251


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args: object, **kwargs: object) -> None:
        raise ValueError("Unexpected redirect")


def read_request() -> bytes:
    # Terminal input can be logged even with echo disabled.
    if sys.stdin.isatty():
        raise ValueError("Sound requires nonterminal input")
    return sys.stdin.buffer.readline(65536)


def save_track(raw: bytes) -> Path:
    link = json.loads(raw)
    suffix_pattern, max_bytes = {
        "audio/wav": ("wav", 116_000_000),
        "application/octet-stream": ("(?:dat|latents)", 10 * 1024 * 1024),
    }[link["mimeType"]]
    size = link["size"]
    if (
        link["type"] != "resource_link"
        or not link["uri"].startswith("sediment://")
        or type(size) is not int
        or not 0 < size <= max_bytes
    ):
        raise ValueError("Invalid audio metadata")

    url = link["_meta"]["openai/downloadUrl"]
    if not isinstance(url, str):
        raise ValueError("Missing download URL")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not re.fullmatch(
        r"sdmnt[a-z0-9]+\.oaiusercontent\.com", parsed.netloc
    ):
        raise ValueError("Expected a public Sediment shard")

    name = link.get("name", "")
    if not re.fullmatch(
        rf"(?:sound|music)-[0-9]{{1,3}}(?:\.[0-9]{{1,2}})?s-[0-9a-f]{{12}}\.{suffix_pattern}",
        name,
    ):
        raise ValueError("Invalid clip filename")

    with build_opener(NoRedirects()).open(url, timeout=60) as response:
        if response.status != 200:
            raise ValueError("Incomplete response")
        path = Path.cwd() / name
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "wb") as output:
                while size:
                    chunk = response.read(min(size, 65536))
                    if not chunk:
                        raise ValueError("Incomplete track")
                    size -= len(chunk)
                    output.write(chunk)
                if response.read(1):
                    raise ValueError("Oversized track")
        except BaseException:
            path.unlink()
            raise
    return path


if __name__ == "__main__":
    try:
        print(save_track(read_request()))
    except (HTTPException, LookupError, OSError, TypeError, ValueError):
        # Network and validation exceptions may include the signed URL.
        sys.exit("Sound could not save the complete track.")
