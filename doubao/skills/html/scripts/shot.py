#!/usr/bin/env python3
"""
Fast HTML syntax check, console error inspection, and Playwright interaction testing tool (works in Linux cloud containers and local Mac / Windows).

1. Command-line quick usage:
  1) Syntax & runtime error check (inline JS syntax + HTML tag closure + console errors + broken images):
     python3 <SKILL_DIR>/scripts/shot.py page.html

  2) Evaluate a JS expression or statement after page load:
     python3 <SKILL_DIR>/scripts/shot.py page.html --eval "document.title"

  3) Check and save screenshots (1 path = desktop screenshot, 2 paths = desktop + mobile screenshots):
     python3 <SKILL_DIR>/scripts/shot.py page.html ./desk.png [./mob.png]

2. Python interactive testing usage (for complex interactions / games / multi-state checks, reusing pre-configured Playwright):
  Import this module via PYTHONPATH=<SKILL_DIR>/scripts:
  - Importing `shot` automatically patches Playwright Chromium's `launch()` to locate `/usr/local/bin/chromium`
    in cloud containers and inject `--no-sandbox --disable-gpu` and anti-popup flags, so you do not need to run
    `which` / `find` to probe browser paths.
  - Use the `open_page()` context manager to get a native Playwright `Page` with error collectors attached:

     PYTHONPATH=<SKILL_DIR>/scripts python3 - <<'PY'
     from shot import open_page

     with open_page("page.html", width=1440, height=900) as pg:
         pg.click("#startBtn")
         pg.wait_for_timeout(300)
         print("errors:", pg.errors)      # list[str]: captured pageerror + console.error messages
         # pg.console_errors / pg.page_errors provide list[dict] with line/column numbers
     PY
"""

import argparse
import base64
from contextlib import contextmanager
import glob
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from urllib.parse import unquote, urlparse
import urllib.request

# Configure stdout/stderr with errors='replace' on Windows cp936 to prevent UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(errors="replace")
        except Exception:
            pass

# Disable Chrome first-run, component updates, and system keychain access to prevent:
# 1) macOS Keychain authorization popups
# 2) macOS TCC app-modification popups
# 3) Container crashpad / dbus / shm hangs
_CHROME_QUIET_FLAGS = [
    "--disable-background-networking",
    "--disable-component-update",
    "--no-first-run",
    "--no-default-browser-check",
    "--password-store=basic",
    "--use-mock-keychain",
]

_CONTAINER_SAFE_FLAGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--hide-scrollbars",
    "--allow-file-access-from-files",
    *_CHROME_QUIET_FLAGS,
]


def _system_browser_candidates():
    """Common cross-platform system browser executable paths (ordered by priority)."""
    sysname = platform.system()
    paths = []
    if sysname == "Darwin":
        paths += [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ]
    elif sysname == "Linux":
        paths += [
            "/usr/local/bin/chromium",
            "/usr/local/bin/chromium-browser",
            "/opt/browser/chrome",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/opt/google/chrome/chrome",
            "/snap/bin/chromium",
            "/usr/bin/microsoft-edge",
            "/usr/bin/microsoft-edge-stable",
        ]
    elif sysname == "Windows":
        for pf in (
            os.environ.get("PROGRAMFILES", r"C:\Program Files"),
            os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"),
            os.environ.get("LOCALAPPDATA", ""),
        ):
            if not pf:
                continue
            paths += [
                os.path.join(pf, r"Google\Chrome\Application\chrome.exe"),
                os.path.join(pf, r"Microsoft\Edge\Application\msedge.exe"),
                os.path.join(pf, r"Chromium\Application\chrome.exe"),
            ]
    for name in (
        "chromium",
        "chromium-browser",
        "google-chrome",
        "google-chrome-stable",
        "chrome",
        "microsoft-edge",
        "msedge",
    ):
        w = shutil.which(name)
        if w and w not in paths:
            paths.append(w)
    return paths


def _find_chromium_fallback():
    """Locate an available Chromium binary in preinstalled container paths, Playwright cache, or system paths."""
    candidates = []
    for p in ("/usr/local/bin/chromium", "/usr/local/bin/chromium-browser", "/opt/browser/chrome"):
        if os.path.exists(p) and os.access(p, os.X_OK):
            candidates.append(p)
    for base in (
        "/opt/vm/preinstall/ms-playwright",
        os.path.expanduser("~/.cache/ms-playwright"),
        os.path.expanduser("~/Library/Caches/ms-playwright"),
        os.path.expanduser("~/AppData/Local/ms-playwright"),
    ):
        for pat in (
            "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell",
            "chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell.exe",
            "chromium-*/chrome-linux*/chrome",
            "chromium-*/chrome-linux*/headless_shell",
            "chromium-*/chrome-win*/chrome.exe",
            "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
        ):
            candidates.extend(glob.glob(f"{base}/{pat}"))
    candidates.extend(_system_browser_candidates())
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            return c
    return None


try:
    from playwright.sync_api import sync_playwright  # type: ignore
    from playwright._impl._browser_type import BrowserType as _PWBrowserType  # type: ignore

    HAVE_PLAYWRIGHT = True

    # Patch BrowserType.launch for Chromium only (leaving firefox / webkit untouched):
    # Note that the _impl layer parameter name is camelCase `executablePath`.
    if not getattr(_PWBrowserType, "_shot_patched", False):
        _orig_pw_launch = _PWBrowserType.launch

        async def _patched_pw_launch(self, **kwargs):
            if getattr(self, "name", "") != "chromium":
                return await _orig_pw_launch(self, **kwargs)
            user_args = list(kwargs.get("args") or [])
            merged_args = list(user_args)
            for flag in _CONTAINER_SAFE_FLAGS:
                if flag not in merged_args:
                    merged_args.append(flag)
            kwargs["args"] = merged_args
            try:
                return await _orig_pw_launch(self, **kwargs)
            except Exception:
                # Fall back to system/preinstalled Chromium only when caller did not specify executablePath / channel
                if not kwargs.get("executablePath") and not kwargs.get("channel"):
                    fb = _find_chromium_fallback()
                    if fb:
                        kwargs["executablePath"] = fb
                        return await _orig_pw_launch(self, **kwargs)
                raise

        _PWBrowserType.launch = _patched_pw_launch
        _PWBrowserType._shot_patched = True
except Exception:
    sync_playwright = None  # type: ignore
    HAVE_PLAYWRIGHT = False


def _file_uri_to_local_path_str(uri_or_path: str, *, is_windows: bool = (os.name == "nt")) -> str:
    """Convert a local path or file:// URI to a local filesystem path string (compatible with Windows drive letters and UNC paths)."""
    if not uri_or_path.startswith("file://"):
        return uri_or_path
    u = urlparse(uri_or_path)
    raw_path = unquote(u.path or "")
    if is_windows:
        if u.netloc and u.netloc.lower() != "localhost":
            win_path = "//" + u.netloc + raw_path
            return str(PureWindowsPath(win_path))
        if re.match(r"^/[A-Za-z]:", raw_path):
            raw_path = raw_path[1:]
        return str(PureWindowsPath(raw_path))
    return raw_path


def _local_path(src: str):
    """Return a Path if src is a local file (or local file:// URI); return None for http(s) URLs."""
    if src.startswith(("http://", "https://")):
        return None
    return Path(_file_uri_to_local_path_str(src)).expanduser()


def to_url(src: str) -> str:
    if src.startswith(("http://", "https://")):
        return src
    if src.startswith("file://"):
        p = _local_path(src)
        if p is not None and not p.exists():
            raise FileNotFoundError(f"File not found: {src} (resolved: {p})")
        return src
    p = Path(src).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {src} (resolved: {p})")
    return p.as_uri()


def parse_size(s: str):
    m = re.fullmatch(r"(\d+)x(\d+)", s.strip().lower())
    if not m:
        raise ValueError(f"Size format must be WxH (e.g. 1440x900), got: {s}")
    return int(m.group(1)), int(m.group(2))


# ==================== 1. Static Check: HTML Markup Integrity + Inline JS Syntax ====================

class _SourceTags(HTMLParser):
    _RAW = {"script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext"}
    _INERT = {"template", "noscript"}
    _VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, text: str):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.lines = [0] + [m.end() for m in re.finditer("\n", text)]
        self.stack = []
        self.tags = []
        self.feed(text)
        self.close()

    def unknown_decl(self, data):
        pass

    def handle_starttag(self, tag, attrs):
        self._start(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self._start(tag, attrs, "svg" in self.stack or tag == "svg")

    def _start(self, tag, attrs, closed):
        raw = self.get_starttag_text() or ""
        line, column = self.getpos()
        start = self.lines[line - 1] + column
        is_inert = any(t in self._RAW | self._INERT for t in self.stack)
        if not is_inert:
            self.tags.append({
                "tag": tag,
                "attrs": attrs,
                "raw": raw,
                "start": start,
                "end": start + len(raw),
                "line": line,
                "column": column,
                "in_svg": "svg" in self.stack,
            })
        if not closed and tag not in self._VOID:
            self.stack.append(tag)
            if not is_inert and tag in self._RAW:
                self.set_cdata_mode(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            self.stack = self.stack[: len(self.stack) - 1 - self.stack[::-1].index(tag)]


def _codepoint_column(line: str, utf16_column: int) -> int:
    remaining = max(0, utf16_column - 1)
    for index, char in enumerate(line):
        width = 2 if ord(char) > 0xFFFF else 1
        if remaining < width:
            return index + 1
        remaining -= width
    return len(line) + 1


def _mark_token(line: str, col: int):
    i = max(0, min(col - 1, len(line)))
    m = re.compile(r"[\w$]+").match(line, i)
    j = m.end() if m else min(i + 1, len(line))
    token = line[i:j]
    a, b = max(0, i - 80), min(len(line), j + 80)
    snippet = ("..." if a else "") + line[a:i] + "[[" + token + "]]" + line[j:b] + ("..." if b < len(line) else "")
    return token, snippet.strip()


class _MarkupIntegrity(HTMLParser):
    """Detect critical HTML markup errors that browsers silently swallow without throwing console errors."""
    _RAW = {"script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes"}
    _INERT = _SourceTags._INERT
    _VOID = _SourceTags._VOID

    def __init__(self, text: str):
        super().__init__(convert_charrefs=False)
        self.lines = text.split("\n")
        self.stack = []
        self.hits = []
        self.raw_open = None
        self.feed(text)
        self.close()
        if self.cdata_elem and self.raw_open:
            tag, line, col = self.raw_open
            self._hit("unclosedRawText", tag, line, col)

    def unknown_decl(self, data):
        pass

    def _hit(self, kind, tag, line, col):
        if len(self.hits) >= 10:
            return
        _, source = _mark_token(self.lines[line - 1], col + 2)
        self.hits.append({
            "kind": kind,
            "tag": tag,
            "line": line,
            "column": col + 1,
            "loc": f"L{line}:{col + 1}",
            "source": source,
        })

    def _foreign(self):
        for t in reversed(self.stack):
            if t == "foreignobject":
                return False
            if t in ("svg", "math"):
                return True
        return False

    def handle_starttag(self, tag, attrs):
        self._start(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self._start(tag, attrs, True)

    def _start(self, tag, attrs, selfclosing):
        line, col = self.getpos()
        in_inert = any(t in self._INERT for t in self.stack)
        foreign = self._foreign() or tag in ("svg", "math")
        if not in_inert:
            if any(re.search(r'[<"\']', name) for name, _ in attrs):
                self._hit("brokenAttribute", tag, line, col)
            if selfclosing and not foreign and tag not in self._VOID:
                self._hit("selfClosingNonVoid", tag, line, col)
                selfclosing = False
        else:
            if selfclosing and not foreign and tag not in self._VOID:
                selfclosing = False
        if selfclosing or tag in self._VOID:
            return
        self.stack.append(tag)
        if not in_inert and tag in self._RAW and not foreign:
            self.raw_open = (tag, line, col)
            self.set_cdata_mode(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            self.stack = self.stack[: len(self.stack) - 1 - self.stack[::-1].index(tag)]


_SCRIPT_END_START_RE = re.compile(r"</script(?=[ \t\r\n\f/>])", re.IGNORECASE)
_SCRIPT_CLOSE_RE = re.compile(r"""</script(?=[ \t\r\n\f/>])(?:[^>"']|"[^"]*"|'[^']*')*>""", re.IGNORECASE)


def _inline_javascript(text: str):
    scripts = []
    for tag in _SourceTags(text).tags:
        if tag["tag"] != "script" or tag["in_svg"]:
            continue
        attrs = {}
        for name, value in tag["attrs"]:
            attrs.setdefault(name, value)
        kind = (attrs.get("type") or "").strip().lower()
        if "src" in attrs or "nomodule" in attrs:
            continue
        if kind not in ("", "module", "text/javascript", "application/javascript", "text/ecmascript", "application/ecmascript"):
            continue
        closing = _SCRIPT_END_START_RE.search(text, tag["end"])
        end = _SCRIPT_CLOSE_RE.match(text, closing.start()) if closing else None
        if end:
            start_line = text.count("\n", 0, tag["end"]) + 1
            line_start_idx = text.rfind("\n", 0, tag["end"]) + 1
            first_line_utf16_offset = len(text[line_start_idx : tag["end"]].encode("utf-16-le")) // 2
            scripts.append({
                "code": text[tag["end"] : end.start()],
                "base": tag["end"],
                "end": end.start(),
                "startLine": start_line,
                "firstLineUtf16Offset": first_line_utf16_offset,
                "sourceType": "module" if kind == "module" else "script",
            })
    return scripts


_NODE_CHECK_SNIPPET = r"""
const fs = require('fs');
const vm = require('vm');
const { spawnSync } = require('child_process');
const items = JSON.parse(fs.readFileSync(0, 'utf8'));
const errors = [];
for (let i = 0; i < items.length; i++) {
  const it = items[i];
  const startLine = it.startLine || 1;
  if (it.sourceType === 'module') {
    const r = spawnSync(process.execPath, ['--check', '--input-type=module'], {
      input: it.code,
      encoding: 'utf8',
      timeout: 5000
    });
    if (r.status !== 0) {
      const stderr = String(r.stderr || '');
      const m = stderr.match(/:(\d+)\n([^\n]*)\n(\s*\^+)/);
      const relLine = m ? Number(m[1]) : 1;
      const rawCol = m ? (m[3].indexOf('^') + 1) : 1;
      const htmlLine = startLine + relLine - 1;
      const utf16Col = relLine === 1 ? rawCol + (it.firstLineUtf16Offset || 0) : rawCol;
      const msgMatch = stderr.match(/\n([A-Za-z]*SyntaxError:[^\n]+)/);
      errors.push({
        index: i,
        line: htmlLine,
        utf16Column: utf16Col,
        message: msgMatch ? msgMatch[1].replace(/^SyntaxError:\s*/, '') : stderr.trim().split('\n').slice(-1)[0],
        source: m ? m[2].trim().slice(0, 160) : ''
      });
    }
    continue;
  }
  try {
    new vm.Script(it.code, { filename: 'inline.js', lineOffset: startLine - 1 });
  } catch (e) {
    const st = String(e && e.stack || '');
    const m = st.match(/inline\.js:(\d+)\n([^\n]*)\n(\s*\^+)/);
    const htmlLine = m ? Number(m[1]) : startLine;
    const rawCol = m ? (m[3].indexOf('^') + 1) : 1;
    const utf16Col = (htmlLine === startLine) ? rawCol + (it.firstLineUtf16Offset || 0) : rawCol;
    errors.push({
      index: i,
      line: htmlLine,
      utf16Column: utf16Col,
      message: String(e && e.message || e),
      source: m ? m[2].trim().slice(0, 160) : ''
    });
  }
}
process.stdout.write(JSON.stringify({ count: items.length, errors }));
"""


def check_static_source(src_path: str) -> dict:
    """Run static HTML markup integrity checks and inline JS syntax validation on a local HTML file."""
    out = {
        "scriptCount": 0,
        "scriptCheckStatus": "not_applicable",
        "scriptSyntaxErrors": [],
        "markupIntegrity": [],
    }
    p = _local_path(src_path)
    if p is None or not p.is_file():
        return out
    text = p.read_text(encoding="utf-8", errors="replace")
    lines = text.split("\n")

    # 1. HTML markup integrity
    try:
        out["markupIntegrity"] = _MarkupIntegrity(text).hits
    except Exception:
        pass

    # 2. Inline JS syntax
    try:
        scripts = _inline_javascript(text)
    except Exception:
        scripts = []
    out["scriptCount"] = len(scripts)
    if not scripts:
        out["scriptCheckStatus"] = "pass"
        return out

    node = shutil.which("node")
    if not node:
        out["scriptCheckStatus"] = "node_unavailable"
        return out

    try:
        proc = subprocess.run(
            [node, "-e", _NODE_CHECK_SNIPPET],
            input=json.dumps(scripts, ensure_ascii=False),
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=10,
            check=True,
        )
        parsed = json.loads(proc.stdout)
        out["scriptCheckStatus"] = "pass"
        for err in parsed.get("errors") or []:
            ln = err.get("line") or 1
            utf16_col = err.get("utf16Column") or 1
            if 1 <= ln <= len(lines):
                cp_col = _codepoint_column(lines[ln - 1], utf16_col)
                token, snippet = _mark_token(lines[ln - 1], cp_col)
            else:
                cp_col = utf16_col
                token, snippet = "", err.get("source", "")
            out["scriptSyntaxErrors"].append({
                "loc": f"L{ln}:{cp_col}",
                "line": ln,
                "column": cp_col,
                "message": err.get("message", ""),
                "token": token,
                "source": snippet,
            })
        if out["scriptSyntaxErrors"]:
            out["scriptCheckStatus"] = "fail"
    except Exception as e:
        out["scriptCheckStatus"] = f"checker_error: {str(e)[:120]}"
    return out


# ==================== 2. CDP Screenshot & Slicing (zero Pillow dependency, prevents 4000px limit) ====================

def _plan_slices(page_h: int, scale: float, slice_out_h: int):
    step_css = max(1, int(slice_out_h / scale))
    slices = []
    y = 0
    while y < page_h:
        h = min(step_css, page_h - y)
        if h <= 0:
            break
        slices.append((y, h))
        y += h
    return slices


def _capture_with_clip(
    shoot,
    page_w: int,
    page_h: int,
    out_path: Path,
    fmt: str,
    *,
    dsf: float = 1.0,
    max_width: int = 1000,
    slice_over_kb: int = 800,
    slice_over_height: int = 4000,
    slice_height: int = 3200,
):
    scale = float(dsf)
    if max_width and max_width > 0 and page_w * scale > max_width:
        scale = max_width / page_w

    out_w = max(1, round(page_w * scale))
    out_h = max(1, round(page_h * scale))

    # Chromium full-page bitmap hard limit is ~30000px; skip full-page capture and emit slices only when exceeded
    main_ok = False
    main_err = None
    if out_h <= 30000:
        full_clip = {"x": 0, "y": 0, "width": page_w, "height": page_h, "scale": scale}
        try:
            shoot(full_clip, out_path)
            main_ok = out_path.exists() and out_path.stat().st_size > 0
        except Exception as e:
            main_err = e
    else:
        main_err = f"height {out_h}px exceeds 30000px single-bitmap limit"

    size_bytes = out_path.stat().st_size if main_ok else 0
    over_kb = bool(slice_over_kb and slice_over_kb > 0 and size_bytes > slice_over_kb * 1024)
    over_h = bool(slice_over_height and slice_over_height > 0 and out_h > slice_over_height)
    need_slices = (not main_ok) or over_kb or over_h

    result = {
        "path": str(out_path) if main_ok else None,
        "width": out_w,
        "height": out_h,
        "bytes": size_bytes,
        "slices": [],
    }
    if not need_slices:
        return result

    ext = ".jpg" if fmt == "jpg" else ".png"
    stem = out_path.stem
    parent = out_path.parent
    slice_target_h = slice_height if (slice_height and slice_height > 0) else 3200
    plans = _plan_slices(page_h, scale, slice_target_h)
    for idx, (sy, sh) in enumerate(plans, 1):
        sp = parent / f"{stem}_slice{idx}{ext}"
        try:
            shoot({"x": 0, "y": sy, "width": page_w, "height": sh, "scale": scale}, sp)
            if sp.exists() and sp.stat().st_size > 0:
                result["slices"].append(str(sp))
        except Exception as e:
            result["sliceError"] = str(e)
            break

    if not main_ok and not result["slices"]:
        raise RuntimeError(f"Screenshot failed: {main_err}")

    # When full-page height exceeds Read single-side limit (4000px) and slices succeeded,
    # omit the oversized main path so reading slices does not trigger oversized-image errors
    if over_h and result["slices"]:
        result["oversizedFullPath"] = result["path"]
        result["path"] = None
    return result


def _page_content_size(send, evaluate, viewport):
    w, h = viewport
    page_w, page_h = w, h
    try:
        sz = evaluate()
        if isinstance(sz, (list, tuple)) and len(sz) == 2:
            page_w = max(w, int(sz[0] or w))
            page_h = max(h, int(sz[1] or h))
    except Exception:
        pass
    # Preserve full document height here so _plan_slices can slice the entire page
    return page_w, page_h


def _cdp_shooter(send, fmt: str, quality: int, *, device_scale_factor: float = 1.0):
    def shoot(clip, dest: Path):
        params = {
            "format": "jpeg" if fmt == "jpg" else "png",
            "clip": {**clip, "scale": clip["scale"] / device_scale_factor},
            "captureBeyondViewport": True,
            "fromSurface": True,
        }
        if fmt == "jpg":
            params["quality"] = quality
        res = send("Page.captureScreenshot", params)
        data = base64.b64decode(res.get("data", ""))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)

    return shoot


def _capture_playwright_page(
    page,
    viewport,
    out_path: Path,
    *,
    scale: float = 1.0,
    max_width: int = 1000,
    quality: int = 80,
):
    w, h = viewport
    fmt = "png" if out_path.suffix.lower() == ".png" else "jpg"
    cdp = page.context.new_cdp_session(page)
    try:
        cdp.send(
            "Emulation.setDeviceMetricsOverride",
            {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": False},
        )

        def _send(method, params=None):
            return cdp.send(method, params or {})

        page_w, page_h = _page_content_size(
            _send,
            lambda: page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]"),
            (w, h),
        )
        return _capture_with_clip(
            _cdp_shooter(_send, fmt, quality, device_scale_factor=scale),
            page_w,
            page_h,
            out_path,
            fmt,
            dsf=scale,
            max_width=max_width,
        )
    finally:
        try:
            cdp.detach()
        except Exception:
            pass
        try:
            page.set_viewport_size({"width": w, "height": h + 1})
            page.set_viewport_size({"width": w, "height": h})
        except Exception:
            pass


# ==================== 3. In-Page Lightweight Probe (broken images & document dimensions only) ====================

_LIGHT_DOM_PROBE = r"""
() => {
  const de = document.documentElement;
  const vw = window.innerWidth || de.clientWidth || 0;
  const vh = window.innerHeight || de.clientHeight || 0;
  const sw = Math.max(de.scrollWidth || 0, document.body ? document.body.scrollWidth : 0);
  const sh = Math.max(de.scrollHeight || 0, document.body ? document.body.scrollHeight : 0);
  const brokenImages = [];
  for (const img of Array.from(document.querySelectorAll('img'))) {
    const src = (img.getAttribute('src') || '').trim();
    if (!src) {
      brokenImages.push({ src: '(empty)', alt: (img.alt || '').slice(0, 40), reason: 'empty_src' });
      continue;
    }
    if (img.complete && img.naturalWidth === 0) {
      brokenImages.push({ src: src.slice(0, 160), alt: (img.alt || '').slice(0, 40), reason: 'naturalWidth_0' });
    }
  }
  return {
    title: document.title || '',
    readyState: document.readyState || '',
    viewport: { w: vw, h: vh },
    document: { w: sw, h: sh },
    horizontalOverflowPx: Math.max(0, sw - vw),
    brokenImages: brokenImages.slice(0, 20),
  };
}
"""


# ==================== 4. Python Interactive Testing API: with open_page(...) as pg ====================

@contextmanager
def _open_context_page(
    browser,
    url: str,
    *,
    width: int = 1440,
    height: int = 900,
    viewport=None,
    mobile: bool = False,
    scale: float = 1.0,
    device_scale_factor=None,
    wait_ms: int = 600,
    timeout_ms: int = 15000,
    allow_load_timeout: bool = False,
    **context_kwargs,
):
    if isinstance(viewport, dict):
        width = int(viewport.get("width", width))
        height = int(viewport.get("height", height))
    eff_scale = float(device_scale_factor) if device_scale_factor is not None else float(scale)
    ctx_opts = {
        "viewport": {"width": width, "height": height},
        "device_scale_factor": eff_scale,
        "is_mobile": False,
        "has_touch": mobile,
        **context_kwargs,
    }
    ctx = browser.new_context(**ctx_opts)
    try:
        pg = ctx.new_page()
        pg.set_default_timeout(timeout_ms)
        pg.errors = []
        pg.console_errors = []
        pg.page_errors = []
        pg.failed_requests = []
        pg.navigation_error = None
        pg.load_timed_out = False

        def _on_console(msg):
            if msg.type in ("error", "assert"):
                loc = msg.location or {}
                entry = {
                    "type": "console.error",
                    "text": (msg.text or "")[:300],
                    "url": loc.get("url", ""),
                    "line": (loc.get("lineNumber") or 0) + 1 if isinstance(loc.get("lineNumber"), int) else None,
                    "column": (loc.get("columnNumber") or 0) + 1 if isinstance(loc.get("columnNumber"), int) else None,
                }
                pg.console_errors.append(entry)
                pg.errors.append(entry["text"])

        def _on_pageerror(exc):
            text = str(exc)[:300]
            pg.page_errors.append({"type": "pageerror", "text": text})
            pg.errors.append(f"pageerror: {text}")

        def _on_req_fail(req):
            failure = req.failure
            reason = failure if isinstance(failure, str) else (failure.get("errorText") if isinstance(failure, dict) else "failed")
            pg.failed_requests.append({"url": req.url[:200], "resourceType": req.resource_type, "reason": str(reason)})

        pg.on("console", _on_console)
        pg.on("pageerror", _on_pageerror)
        pg.on("requestfailed", _on_req_fail)

        def _shot(out_file: str, *, max_width: int = 1000):
            vp = pg.viewport_size or {"width": width, "height": height}
            return _capture_playwright_page(
                pg,
                (vp["width"], vp["height"]),
                Path(out_file).resolve(),
                scale=eff_scale,
                max_width=max_width,
            )

        pg.shot = _shot  # type: ignore
        nav_timeout = min(timeout_ms, 6000)
        try:
            pg.goto(url, wait_until="load", timeout=nav_timeout)
        except Exception as exc:
            msg = str(exc)
            is_timeout = "Timeout" in type(exc).__name__ or "Timeout" in msg
            if is_timeout and pg.url and pg.url != "about:blank":
                pg.load_timed_out = True
                # Record an explicit error if DOM parsing is blocked by a hanging synchronous <script src>
                try:
                    rs = pg.evaluate("document.readyState")
                except Exception:
                    rs = "loading"
                if rs == "loading":
                    pg.navigation_error = f"Page load timed out ({nav_timeout}ms); blocked by external synchronous resources before inline scripts could run"
                    pg.errors.append(pg.navigation_error)
                    if not allow_load_timeout:
                        raise RuntimeError(pg.navigation_error) from exc
            else:
                pg.navigation_error = f"Navigation failed: {msg.splitlines()[0][:240]}"
                pg.errors.append(pg.navigation_error)
                if not allow_load_timeout:
                    raise
        if wait_ms > 0:
            pg.wait_for_timeout(wait_ms)
        yield pg
    finally:
        try:
            ctx.close()
        except Exception:
            pass


@contextmanager
def open_page(
    src: str,
    *,
    width: int = 1440,
    height: int = 900,
    viewport=None,
    mobile: bool = False,
    scale: float = 1.0,
    device_scale_factor=None,
    wait_ms: int = 600,
    timeout_ms: int = 15000,
    **context_kwargs,
):
    """Open a local HTML file or URL and return a native Playwright Page object (with pg.errors and pg.shot() attached)."""
    if not HAVE_PLAYWRIGHT:
        raise RuntimeError("Python playwright is not installed in this environment; run shot.py in CLI mode (which falls back to system Chrome CDP automatically).")
    url = to_url(src)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            with _open_context_page(
                browser,
                url,
                width=width,
                height=height,
                viewport=viewport,
                mobile=mobile,
                scale=scale,
                device_scale_factor=device_scale_factor,
                wait_ms=wait_ms,
                timeout_ms=timeout_ms,
                allow_load_timeout=False,
                **context_kwargs,
            ) as pg:
                yield pg
        finally:
            try:
                browser.close()
            except Exception:
                pass


# ==================== 5. Standard-Library CDP Fallback (for local Mac / Win without Playwright) ====================

def _pick_free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _cdp_wait_target(port: int, timeout: float = 8.0):
    t0 = time.monotonic()
    last_err = None
    while time.monotonic() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1) as r:
                data = json.loads(r.read().decode("utf-8"))
            for t in data:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    return t["webSocketDebuggerUrl"]
            last_err = "no page target"
        except Exception as e:
            last_err = str(e)
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for Chrome DevTools endpoint ({timeout}s): {last_err}")


class _WSClient:
    """Standard-library WebSocket client (supports fragmented frames, control frames, partial-frame timeout protection, and deadlines)."""

    def __init__(self, url: str):
        self.url = url
        self._msg_id = 0
        self._events = []
        self._buf = b""
        self._partial_frame = None  # (fin, opcode, payload_len, header_len)
        self._frag_opcode = None
        self._frag_chunks = []

    def __enter__(self):
        u = urlparse(self.url)
        host, port = u.hostname, u.port or 80
        path = u.path or "/"
        self.sock = socket.create_connection((host, port), timeout=10)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake disconnected")
            resp += chunk
        self._buf = resp[resp.index(b"\r\n\r\n") + 4 :]
        return self

    def __exit__(self, *a):
        try:
            self.sock.close()
        except Exception:
            pass

    def _send_frame(self, payload: bytes, opcode=0x1):
        header = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = os.urandom(4)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _ensure_bytes(self, n: int, deadline: float):
        """Ensure self._buf has at least n bytes without consuming partial frames on timeout."""
        while len(self._buf) < n:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise socket.timeout("websocket read deadline exceeded")
            self.sock.settimeout(rem)
            chunk = self.sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise RuntimeError("WebSocket read disconnected")
            self._buf += chunk

    def _recv_one_frame(self, deadline: float):
        """Read a single WebSocket frame atomically from _buf."""
        self._ensure_bytes(2, deadline)
        b0, b1 = self._buf[0], self._buf[1]
        fin = (b0 & 0x80) != 0
        opcode = b0 & 0x0F
        masked = (b1 & 0x80) != 0
        payload_len = b1 & 0x7F
        hlen = 2
        if payload_len == 126:
            self._ensure_bytes(4, deadline)
            payload_len = struct.unpack(">H", self._buf[2:4])[0]
            hlen = 4
        elif payload_len == 127:
            self._ensure_bytes(10, deadline)
            payload_len = struct.unpack(">Q", self._buf[2:10])[0]
            hlen = 10
        mask_key = b""
        if masked:
            self._ensure_bytes(hlen + 4, deadline)
            mask_key = self._buf[hlen : hlen + 4]
            hlen += 4
        total_len = hlen + payload_len
        self._ensure_bytes(total_len, deadline)
        payload = self._buf[hlen:total_len]
        self._buf = self._buf[total_len:]
        if masked and mask_key:
            payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        return fin, opcode, payload

    def _recv_message(self, deadline: float) -> bytes:
        """Read a complete WebSocket message (reassembling fragmented continuation frames and handling ping/pong/close)."""
        while True:
            fin, opcode, payload = self._recv_one_frame(deadline)
            if opcode == 0x9:  # ping -> pong
                self._send_frame(payload, opcode=0xA)
                continue
            if opcode == 0xA:  # pong -> ignore
                continue
            if opcode == 0x8:  # close
                raise RuntimeError("WebSocket received close frame")
            if opcode in (0x1, 0x2):
                if fin and not self._frag_chunks:
                    return payload
                self._frag_opcode = opcode
                self._frag_chunks = [payload]
                if fin:
                    out = b"".join(self._frag_chunks)
                    self._frag_chunks = []
                    self._frag_opcode = None
                    return out
            elif opcode == 0x0:  # continuation
                self._frag_chunks.append(payload)
                if fin:
                    out = b"".join(self._frag_chunks)
                    self._frag_chunks = []
                    self._frag_opcode = None
                    return out

    def call(self, method: str, params=None, timeout: float = 20.0):
        self._msg_id += 1
        req_id = self._msg_id
        self._send_frame(json.dumps({"id": req_id, "method": method, "params": params or {}}).encode("utf-8"))
        deadline = time.monotonic() + timeout
        while True:
            data = self._recv_message(deadline)
            try:
                parsed = json.loads(data.decode("utf-8"))
            except Exception:
                continue
            if parsed.get("id") == req_id:
                if "error" in parsed:
                    raise RuntimeError(f"CDP {method} error: {parsed['error']}")
                return parsed
            if "method" in parsed:
                self._events.append(parsed)

    def recv_event(self, timeout: float = 0.5):
        if self._events:
            return self._events.pop(0)
        deadline = time.monotonic() + timeout
        try:
            data = self._recv_message(deadline)
            parsed = json.loads(data.decode("utf-8"))
            if "method" in parsed:
                return parsed
        except socket.timeout:
            return None
        except Exception:
            return None
        return None


def _run_cdp_view(
    exec_path: str,
    url: str,
    viewport,
    out_path,
    eval_code,
    max_width: int,
    quality: int,
    scale: float = 1.0,
):
    w, h = viewport
    port = _pick_free_port()
    user_data_dir = tempfile.mkdtemp(prefix="shot_cdp_")
    # Pre-populate Local State to skip Chromium/Edge 153+ blank-password LogonUser probes on Windows,
    # preventing cumulative 4625 failed-logon events from triggering 4740 account lockouts (crbug.com/541310282)
    try:
        win_epoch_us = str((int(time.time()) + 11644473600 + 86400) * 1_000_000)
        with open(os.path.join(user_data_dir, "Local State"), "w", encoding="utf-8") as f:
            json.dump(
                {
                    "password_manager": {
                        "os_password_blank": False,
                        "os_password_last_changed": win_epoch_us,
                    }
                },
                f,
            )
    except OSError:
        pass
    # Redirect stderr to DEVNULL so verbose browser logs do not fill the pipe buffer
    proc = subprocess.Popen(
        [
            exec_path,
            "--headless=new",
            "--force-device-scale-factor=1",
            *_CONTAINER_SAFE_FLAGS,
            "--disable-features=AutofillAiWalletPrivatePasses",
            f"--window-size={w},{h}",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data_dir}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    console_errors = []
    failed_requests = []
    req_url_map = {}
    navigation_error = None

    def _consume_event(ev):
        nonlocal navigation_error
        if not ev:
            return
        m = ev.get("method")
        p = ev.get("params") or {}
        if m == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
            parts = [str(a.get("value") if a.get("value") is not None else a.get("description") or "") for a in (p.get("args") or [])]
            frames = (p.get("stackTrace") or {}).get("callFrames") or []
            f0 = frames[0] if frames else {}
            console_errors.append({
                "type": "console.error",
                "text": " ".join(parts)[:300],
                "url": f0.get("url", ""),
                "line": (f0.get("lineNumber") or 0) + 1 if isinstance(f0.get("lineNumber"), int) else None,
                "column": (f0.get("columnNumber") or 0) + 1 if isinstance(f0.get("columnNumber"), int) else None,
            })
        elif m == "Runtime.exceptionThrown":
            det = p.get("exceptionDetails") or {}
            exc = det.get("exception") or {}
            desc = exc.get("description") or exc.get("value") or det.get("text") or ""
            console_errors.append({
                "type": "pageerror",
                "text": str(desc).split("\n    at ")[0].strip()[:300],
                "url": det.get("url", ""),
                "line": det["lineNumber"] + 1 if isinstance(det.get("lineNumber"), int) else None,
                "column": (det.get("columnNumber") or 0) + 1 if isinstance(det.get("columnNumber"), int) else None,
            })
        elif m == "Network.requestWillBeSent":
            rid = p.get("requestId")
            if rid:
                req_url_map[rid] = (p.get("request") or {}).get("url", "")
        elif m == "Network.loadingFailed":
            rid = p.get("requestId")
            rtype = p.get("type") or "other"
            reason = p.get("errorText") or "network_error"
            req_url = req_url_map.get(rid, "")[:200]
            failed_requests.append({
                "url": req_url,
                "resourceType": rtype,
                "reason": reason,
            })
            if rtype.lower() == "document":
                navigation_error = f"Main document failed to load: {reason} ({req_url})"

    try:
        ws_url = _cdp_wait_target(port, timeout=8.0)
        with _WSClient(ws_url) as ws:
            ws.call("Page.enable")
            ws.call("Runtime.enable")
            ws.call("Log.enable")
            ws.call("Network.enable")
            if scale != 1.0:
                ws.call(
                    "Emulation.setDeviceMetricsOverride",
                    {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": False},
                )
            nav_res = ws.call("Page.navigate", {"url": url})
            nav_err_text = (nav_res.get("result") or {}).get("errorText")
            if nav_err_text:
                navigation_error = f"Navigation failed: {nav_err_text}"

            deadline = time.monotonic() + 6.0
            got_load = False
            while time.monotonic() < deadline:
                ev = ws.recv_event(timeout=max(0.05, deadline - time.monotonic()))
                if not ev:
                    continue
                _consume_event(ev)
                if ev.get("method") == "Page.loadEventFired":
                    got_load = True
                    break

            time.sleep(0.5)
            # Cap drain phase duration (0.3s) and max events (200) to avoid infinite loops from high-frequency timers
            drain_deadline = time.monotonic() + 0.3
            drained = 0
            while time.monotonic() < drain_deadline and drained < 200:
                ev = ws.recv_event(timeout=min(0.04, max(0.005, drain_deadline - time.monotonic())))
                if not ev:
                    break
                drained += 1
                _consume_event(ev)

            probe_r = ws.call("Runtime.evaluate", {"expression": f"({_LIGHT_DOM_PROBE.strip()})()", "returnByValue": True}, timeout=10.0)
            probe = ((probe_r.get("result") or {}).get("result") or {}).get("value") or {}
            if not got_load and not navigation_error and probe.get("readyState") == "loading":
                navigation_error = "Page load timed out (6000ms); blocked by external synchronous resources before inline scripts could run"

            eval_res = None
            if eval_code:
                try:
                    js_expr = (
                        f"(async (code) => {{ let fn; try {{ fn = new Function('return (async () => (\\n' + code + '\\n))()'); }} "
                        f"catch {{ fn = new Function('return (async () => {{\\n' + code + '\\n}})()'); }} return await fn(); }})({json.dumps(eval_code)})"
                    )
                    r = ws.call("Runtime.evaluate", {"expression": js_expr, "awaitPromise": True, "returnByValue": True}, timeout=10.0)
                    res_obj = (r.get("result") or {}).get("result") or {}
                    if "exceptionDetails" in (r.get("result") or {}):
                        det = r["result"]["exceptionDetails"]
                        exc = (det.get("exception") or {}).get("description") or det.get("text") or str(det)
                        eval_res = {"error": str(exc)[:300]}
                    else:
                        eval_res = {"result": res_obj.get("value")}
                except Exception as e:
                    eval_res = {"error": str(e)[:300]}

            cap = None
            if out_path is not None:
                fmt = "png" if out_path.suffix.lower() == ".png" else "jpg"

                def _send(method, params=None):
                    return ws.call(method, params or {}, timeout=20.0).get("result") or {}

                page_w = max(w, int((probe.get("document") or {}).get("w") or w))
                page_h = max(h, int((probe.get("document") or {}).get("h") or h))
                actual_dsf = scale if scale != 1.0 else 1.0
                cap = _capture_with_clip(
                    _cdp_shooter(_send, fmt, quality, device_scale_factor=actual_dsf),
                    page_w,
                    page_h,
                    out_path,
                    fmt,
                    dsf=scale,
                    max_width=max_width,
                )

            return {
                "viewport": probe.get("viewport") or {"w": w, "h": h},
                "document": probe.get("document") or {"w": w, "h": h},
                "horizontalOverflowPx": probe.get("horizontalOverflowPx", 0),
                "brokenImages": probe.get("brokenImages") or [],
                "consoleErrors": console_errors,
                "failedRequests": failed_requests,
                "navigationError": navigation_error,
                "eval": eval_res,
                "capture": cap,
            }
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=2)
            except Exception:
                pass
        shutil.rmtree(user_data_dir, ignore_errors=True)


# ==================== 6. Main Check Flow (Playwright first + CDP fallback + source line mapping) ====================

def _annotate_console_errors_with_source(console_errors: list, src_path: str, page_url: str):
    p = _local_path(src_path)
    if p is None or not p.is_file():
        return
    lines = p.read_text(encoding="utf-8", errors="replace").split("\n")
    norm_page_url = unquote(page_url.split("#")[0].split("?")[0])
    for e in console_errors:
        ln = e.get("line")
        col = e.get("column") or 1
        err_url = unquote((e.get("url") or "").split("#")[0].split("?")[0])
        if isinstance(ln, int) and 1 <= ln <= len(lines) and (not err_url or err_url == norm_page_url):
            cp_col = _codepoint_column(lines[ln - 1], col)
            e["loc"] = f"L{ln}:{cp_col}"
            e["token"], e["source"] = _mark_token(lines[ln - 1], cp_col)


def check_html(
    src: str,
    *,
    desktop_shot=None,
    mobile_shot=None,
    desktop_size=(1440, 900),
    mobile_size=(390, 844),
    only: str = "both",
    run_mobile: bool = True,
    eval_code=None,
    scale: float = 1.0,
    max_width: int = 1000,
    quality: int = 80,
    wait_ms: int = 600,
) -> dict:
    t0 = time.monotonic()
    url = to_url(src)
    static_rep = check_static_source(src)

    views_spec = []
    if only in ("desktop", "both"):
        views_spec.append(("desktop", desktop_size, desktop_shot, False))
    if only == "mobile" or (only == "both" and run_mobile):
        views_spec.append(("mobile", mobile_size, mobile_shot, True))

    views_out = {}
    engine = "playwright"

    if HAVE_PLAYWRIGHT:
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    for vname, (vw, vh), vshot, is_mob in views_spec:
                        with _open_context_page(
                            browser,
                            url,
                            width=vw,
                            height=vh,
                            mobile=is_mob,
                            scale=scale,
                            wait_ms=wait_ms,
                            allow_load_timeout=True,
                        ) as pg:
                            eval_res = None
                            if eval_code:
                                try:
                                    val = pg.evaluate(
                                        """async (code) => {
                                          let fn;
                                          try { fn = new Function('return (async () => (\\n' + code + '\\n))()'); }
                                          catch { fn = new Function('return (async () => {\\n' + code + '\\n})()'); }
                                          return await fn();
                                        }""",
                                        eval_code,
                                    )
                                    eval_res = {"result": val}
                                except Exception as e:
                                    eval_res = {"error": str(e)[:300]}

                            try:
                                probe = pg.evaluate(_LIGHT_DOM_PROBE)
                            except Exception:
                                probe = {}
                            cap = None
                            if vshot is not None and not pg.navigation_error:
                                cap = _capture_playwright_page(
                                    pg,
                                    (vw, vh),
                                    Path(vshot).resolve(),
                                    scale=scale,
                                    max_width=max_width,
                                    quality=quality,
                                )
                            errs = pg.page_errors + pg.console_errors
                            _annotate_console_errors_with_source(errs, src, url)
                            views_out[vname] = {
                                "viewport": probe.get("viewport") or {"w": vw, "h": vh},
                                "document": probe.get("document") or {"w": vw, "h": vh},
                                "horizontalOverflowPx": probe.get("horizontalOverflowPx", 0),
                                "brokenImages": probe.get("brokenImages") or [],
                                "consoleErrors": errs,
                                "failedRequests": pg.failed_requests,
                                "navigationError": pg.navigation_error,
                                "eval": eval_res,
                                "capture": cap,
                            }
                finally:
                    try:
                        browser.close()
                    except Exception:
                        pass
        except Exception as pw_err:
            engine = "cdp_fallback"
            exec_path = _find_chromium_fallback()
            if not exec_path:
                raise RuntimeError(f"Playwright launch failed and no system Chrome/Chromium was found: {pw_err}")
            for vname, (vw, vh), vshot, _ in views_spec:
                vrep = _run_cdp_view(
                    exec_path,
                    url,
                    (vw, vh),
                    Path(vshot).resolve() if vshot else None,
                    eval_code,
                    max_width,
                    quality,
                    scale=scale,
                )
                _annotate_console_errors_with_source(vrep["consoleErrors"], src, url)
                views_out[vname] = vrep
    else:
        engine = "cdp"
        exec_path = _find_chromium_fallback()
        if not exec_path:
            raise RuntimeError("Neither Playwright nor a system Chrome / Edge / Chromium executable was found")
        for vname, (vw, vh), vshot, _ in views_spec:
            vrep = _run_cdp_view(
                exec_path,
                url,
                (vw, vh),
                Path(vshot).resolve() if vshot else None,
                eval_code,
                max_width,
                quality,
                scale=scale,
            )
            _annotate_console_errors_with_source(vrep["consoleErrors"], src, url)
            views_out[vname] = vrep

    all_console_errors = []
    all_broken_images = []
    navigation_errors = []
    eval_errors = []
    for vname, vrep in views_out.items():
        if vrep.get("navigationError"):
            navigation_errors.append(f"{vname}: {vrep['navigationError']}")
        if isinstance(vrep.get("eval"), dict) and vrep["eval"].get("error"):
            eval_errors.append(f"{vname}: {vrep['eval']['error']}")
        for ce in vrep.get("consoleErrors") or []:
            if ce not in all_console_errors:
                all_console_errors.append(ce)
        for bi in vrep.get("brokenImages") or []:
            if bi not in all_broken_images:
                all_broken_images.append(bi)

    has_error = bool(
        static_rep["scriptSyntaxErrors"]
        or static_rep["markupIntegrity"]
        or all_console_errors
        or all_broken_images
        or navigation_errors
        or eval_errors
    )

    return {
        "ok": not has_error,
        "status": "error" if has_error else "ok",
        "engine": engine,
        "elapsedSec": round(time.monotonic() - t0, 2),
        "src": src,
        "url": url,
        "scriptCount": static_rep["scriptCount"],
        "scriptCheckStatus": static_rep["scriptCheckStatus"],
        "scriptSyntaxErrors": static_rep["scriptSyntaxErrors"],
        "markupIntegrity": static_rep["markupIntegrity"],
        "consoleErrors": all_console_errors,
        "brokenImages": all_broken_images,
        "navigationErrors": navigation_errors,
        "evalErrors": eval_errors,
        "views": views_out,
    }


def _format_summary(rep: dict) -> str:
    lines = []
    status_tag = "OK" if rep.get("ok") else "ERROR"
    lines.append(f"STATUS: {status_tag} ({rep.get('elapsedSec')}s, engine={rep.get('engine')})")

    # 0. Navigation Errors
    nav_errs = rep.get("navigationErrors") or []
    if nav_errs:
        lines.append(f"navigation: FAIL ({len(nav_errs)})")
        for ne in nav_errs:
            lines.append(f"  - {ne}")

    # 1. JS Syntax
    syn_errs = rep.get("scriptSyntaxErrors") or []
    chk_status = rep.get("scriptCheckStatus", "pass")
    if syn_errs:
        lines.append(f"scriptSyntax: FAIL ({len(syn_errs)} error)")
        for e in syn_errs:
            lines.append(f"  - {e.get('loc')}: {e.get('message')}")
            if e.get("source"):
                lines.append(f"    {e['source']}")
    elif chk_status == "pass":
        lines.append(f"scriptSyntax: PASS ({rep.get('scriptCount', 0)} inline script)")
    elif chk_status == "not_applicable":
        lines.append("scriptSyntax: SKIPPED (remote URL)")
    else:
        lines.append(f"scriptSyntax: SKIPPED ({chk_status})")

    # 2. Markup Integrity
    mi = rep.get("markupIntegrity") or []
    if mi:
        lines.append(f"markupIntegrity: FAIL ({len(mi)} issue)")
        for m in mi:
            lines.append(f"  - {m.get('loc')} [{m.get('kind')}] <{m.get('tag')}>: {m.get('source', '')}")
    else:
        lines.append("markupIntegrity: PASS")

    # 3. Console / Runtime Errors
    ce = rep.get("consoleErrors") or []
    if ce:
        lines.append(f"consoleErrors: FAIL ({len(ce)})")
        for e in ce:
            loc = f" ({e['loc']})" if e.get("loc") else ""
            lines.append(f"  - [{e.get('type', 'error')}]{loc}: {e.get('text')}")
            if e.get("source"):
                lines.append(f"    {e['source']}")
    else:
        lines.append("consoleErrors: 0")

    # 4. Broken Images
    bi = rep.get("brokenImages") or []
    if bi:
        lines.append(f"brokenImages: FAIL ({len(bi)})")
        for b in bi:
            lines.append(f"  - {b.get('src')} ({b.get('reason')})")
    else:
        lines.append("brokenImages: 0")

    # 5. Views & Screenshots
    for vname, vrep in (rep.get("views") or {}).items():
        vp = vrep.get("viewport") or {}
        doc = vrep.get("document") or {}
        ovf = vrep.get("horizontalOverflowPx") or 0
        ovf_note = f", horizontalOverflow={ovf}px" if ovf > 4 else ""
        cap = vrep.get("capture")
        if cap:
            slices = cap.get("slices") or []
            main_path = cap.get("path")
            if slices and not main_path:
                lines.append(
                    f"{vname} ({vp.get('w')}x{vp.get('h')} -> doc {doc.get('w')}x{doc.get('h')}{ovf_note}): sliced into {len(slices)} parts: {slices}"
                )
            elif main_path and slices:
                lines.append(
                    f"{vname} ({vp.get('w')}x{vp.get('h')} -> doc {doc.get('w')}x{doc.get('h')}{ovf_note}): {main_path} + {len(slices)} slices: {slices}"
                )
            elif main_path:
                lines.append(
                    f"{vname} ({vp.get('w')}x{vp.get('h')} -> doc {doc.get('w')}x{doc.get('h')}{ovf_note}): {main_path}"
                )
            else:
                lines.append(f"{vname} ({vp.get('w')}x{vp.get('h')} -> doc {doc.get('w')}x{doc.get('h')}{ovf_note})")
        else:
            lines.append(f"{vname} ({vp.get('w')}x{vp.get('h')} -> doc {doc.get('w')}x{doc.get('h')}{ovf_note})")
        if vrep.get("eval") is not None:
            lines.append(f"  eval: {json.dumps(vrep['eval'], ensure_ascii=False)}")

    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("src", help="Local HTML file path or URL")
    ap.add_argument("shots", nargs="*", help=argparse.SUPPRESS)
    ap.add_argument("--eval", dest="eval_code", default=None, help="JS expression or statement to evaluate after page load")
    ap.add_argument("--eval-file", dest="eval_file", default=None, help="Read JS code to evaluate from a file")
    ap.add_argument("--only", choices=["desktop", "mobile", "both"], default=None, help="Viewport to check (desktop / mobile / both)")
    ap.add_argument("--desktop", default="1440x900", help="Desktop viewport size WxH (default: 1440x900)")
    ap.add_argument("--mobile", default="390x844", help="Mobile viewport size WxH (default: 390x844)")
    ap.add_argument("--shot", dest="shot_opt", help=argparse.SUPPRESS)
    ap.add_argument("--mobile-shot", dest="mobile_shot_opt", help=argparse.SUPPRESS)
    ap.add_argument("--outdir", help=argparse.SUPPRESS)
    ap.add_argument("--no-shot", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--scale", type=float, default=1.0, help=argparse.SUPPRESS)
    ap.add_argument("--format", choices=["jpg", "png"], default="jpg", help=argparse.SUPPRESS)
    ap.add_argument("--max-width", type=int, default=1000, help=argparse.SUPPRESS)
    ap.add_argument("--include", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--json", "--format-report", dest="json_out", nargs="?", const="json", default=None, help="Output full JSON report")

    if hasattr(ap, "parse_intermixed_args"):
        args = ap.parse_intermixed_args(argv)
    else:
        args = ap.parse_args(argv)

    eval_code = args.eval_code
    if args.eval_file:
        eval_code = Path(args.eval_file).read_text(encoding="utf-8")

    want_shots = bool(
        args.shots
        or args.shot_opt
        or args.mobile_shot_opt
        or args.outdir
        or (args.include and "screenshots" in args.include)
    )
    no_shot = args.no_shot or not want_shots
    desk_w, desk_h = parse_size(args.desktop)
    mob_w, mob_h = parse_size(args.mobile)

    desk_shot = args.shot_opt
    mob_shot = args.mobile_shot_opt
    only_mode = args.only

    if args.shots:
        if only_mode == "mobile":
            if not mob_shot:
                mob_shot = args.shots[0]
        else:
            if len(args.shots) >= 1 and not desk_shot:
                desk_shot = args.shots[0]
            if len(args.shots) >= 2 and not mob_shot:
                mob_shot = args.shots[1]

    if only_mode is None:
        if no_shot:
            only_mode = "desktop"
        elif args.shots and len(args.shots) == 1 and not args.mobile_shot_opt:
            only_mode = "desktop"
        elif args.shot_opt and not args.mobile_shot_opt and not args.shots:
            only_mode = "desktop"
        elif args.mobile_shot_opt and not args.shot_opt and not args.shots:
            only_mode = "mobile"
        else:
            only_mode = "both"

    run_mobile = only_mode in ("mobile", "both")

    if not no_shot and not desk_shot and not mob_shot:
        local_p = _local_path(args.src)
        base = local_p.resolve().parent if local_p is not None else Path.cwd()
        outdir = Path(args.outdir).resolve() if args.outdir else (base / "_shots")
        outdir.mkdir(parents=True, exist_ok=True)
        stem = re.sub(r"[^a-zA-Z0-9_\u4e00-\u9fa5-]+", "_", Path(urlparse(args.src).path).stem or "page").strip("_") or "page"
        ext = ".png" if args.format == "png" else ".jpg"
        if only_mode in ("desktop", "both"):
            desk_shot = str(outdir / f"{stem}_desktop{ext}")
        if only_mode in ("mobile", "both"):
            mob_shot = str(outdir / f"{stem}_mobile{ext}")

    if no_shot:
        desk_shot = None
        mob_shot = None

    try:
        rep = check_html(
            args.src,
            desktop_shot=desk_shot,
            mobile_shot=mob_shot,
            desktop_size=(desk_w, desk_h),
            mobile_size=(mob_w, mob_h),
            only=only_mode,
            run_mobile=run_mobile,
            eval_code=eval_code,
            scale=args.scale,
            max_width=args.max_width,
        )
    except Exception as e:
        err_payload = {"ok": False, "status": "error", "error": str(e)}
        if args.json_out:
            print(json.dumps(err_payload, ensure_ascii=False, indent=2))
        else:
            print(f"STATUS: ERROR\n{e}")
        return 2

    if args.json_out == "json":
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(_format_summary(rep))
    return 0 if rep.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
