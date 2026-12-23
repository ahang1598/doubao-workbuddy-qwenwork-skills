"""Bind installed GenUI modules to a new inline Visualize fragment."""

# The system python3 on some Macs is 3.9. Defer union annotations.
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from runpy import run_path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
LIMIT = 1_000_000
SPECIFIER = "visualize:plot"
_VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}(?:-alpha\.[1-9][0-9]*)?"
CONTROLS = "visualize:controls"
DASHBOARD = "visualize:dashboard"


def local_header(payload: str) -> str:
    # The iOS frame permits inline scripts but blocks data: and blob: script
    # URLs. Decompress once, then run the packaged script in the same frame.
    # Keep this on line one so a saved edit can copy the exact runtime.
    return (
        '<script>globalThis["visualize:plot"]=(async()=>{'
        f'const bytes=Uint8Array.from(atob("{payload}"),c=>c.charCodeAt(0));'
        'const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));'
        'const script=document.createElement("script");'
        "script.textContent=await new Response(stream).text();"
        "document.head.append(script);script.remove();return __visualizePlot"
        '})().catch(error=>{const note=document.createElement("p");'
        'note.textContent="The chart could not load. Try reopening it in an updated viewer.";'
        "document.body.prepend(note);throw error})</script>\n"
    )


# Bind only the documented leading namespace and named imports. Keep the
# import() fallback so line two onward also works if re-saved with a CDN map.
_COMMENT = r"//[^\r\n\u2028\u2029]*|/\*[\s\S]*?\*/"
_TRIVIA = rf"(?:\s|{_COMMENT})*"
_IMPORT = re.compile(
    rf"""(?P<leading>{_TRIVIA})import\s*(?:\*\s+as\s+(?P<name>[\w$]+)|"""
    r"""\{(?P<named>[\w$,\s]*)\})\s*from\s*["']visualize:plot["'][ \t]*;?"""
)
_NAMESPACE = '(globalThis["visualize:plot"] ?? import("visualize:plot"))'

# Only rewrite the documented leading imports. For other literal imports, give
# migration guidance without touching quoted chart data or the hosted fallback.
_QUOTED = "|".join(rf"{q}(?:\\[\s\S]|[^{q}\\])*{q}" for q in ("'", '"'))
# In expression position a slash can open a regular expression. Skip its
# escaped characters and character classes so their quotes stay inert.
_REGEXP = (
    rf"(?:\A|(?<=[(,=:;!?&|{{\[])|\b(?:return|throw|case|yield|await)\b|(?<==>)){_TRIVIA}"
    r"/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\r\n])*\]|[^/\\[\r\n])+/[a-z]*"
)
_SCRIPT = re.compile(
    rf"{re.escape(_NAMESPACE)}|{_COMMENT}|{_QUOTED}|{_REGEXP}|"
    rf"""(?P<reference>(?<![\w$.])(?:from|import(?:{_TRIVIA}\()?){_TRIVIA}["'`]visualize:plot["'`])"""
    r"|[`{}]"
)
_TEMPLATE = re.compile(r"\\[\s\S]|\$\{|`")


def check_remaining_imports(source: str) -> None:
    if SPECIFIER not in source:
        return
    offset = 0
    # Template text can show example code. Its ${...} expressions run, and
    # can contain nested templates or object literals.
    closing: list[str] = []
    while True:
        in_text = closing and closing[-1] == "`"
        match = (_TEMPLATE if in_text else _SCRIPT).search(source, offset)
        if not match:
            return
        offset = match.end()
        if match.lastgroup == "reference":
            raise ValueError(
                "Put namespace or named Plot imports first in each module script. "
                'Replace dynamic Plot imports with import * as Plot from "visualize:plot"'
            )
        token = match[0]
        if closing and token == closing[-1]:
            closing.pop()
        elif token == "`":
            closing.append("`")
        elif token == "${" or (closing and token == "{"):
            closing.append("}")


class PlotFragment(HTMLParser):
    """Collect executable source before any local import substitutions."""

    def __init__(self, fragment: str, embedded: bool):
        super().__init__()
        self.fragment = fragment
        self.embedded = embedded
        self.scripts: list[dict[str, str]] = []
        self.templates = 0
        self.has_legacy_chart = False
        self.lines = [0, *(m.end() for m in re.finditer("\n", fragment))]
        self.script_type: str | None = None
        self.edits: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("noscript", "title", "textarea"):
            self.set_cdata_mode(tag)
        elif tag == "template":
            self.templates += 1
        if not self.templates:
            names = dict(attrs)
            self.has_legacy_chart |= (
                "data-viz-container" in names and "data-viz-plot" not in names
            ) or (tag == "script" and "data-viz-chart" in names)
        if tag == "script":
            attrs = dict(reversed(attrs))
            self.script_type = None if "src" in attrs else (attrs.get("type") or "").strip().lower()

    def handle_endtag(self, tag):
        if tag == "template":
            self.templates = max(0, self.templates - 1)
        elif tag == "script":
            self.script_type = None

    def handle_data(self, data):
        if self.script_type not in ("", "module", "text/javascript", "application/javascript"):
            return
        if not self.templates:
            kind = "module" if self.script_type == "module" else "script"
            self.scripts.append({"type": kind, "source": data})
        if not self.embedded or SPECIFIER not in data:
            return
        line, column = self.getpos()
        start = self.lines[line - 1] + column
        offset = 0
        if self.script_type == "module":
            while match := _IMPORT.match(data, offset):
                name = match["name"]
                if name is None:
                    name = "{" + re.sub(r"\s+as\s+", ":", match["named"]) + "}"
                binding = f"{match['leading']}const {name} = await {_NAMESPACE};"
                self.edits.append((start + offset, start + match.end(), binding))
                offset = match.end()
        check_remaining_imports(data[offset:])

    def bind(self) -> str:
        self.feed(self.fragment)
        self.close()
        result = self.fragment
        for start, end, binding in reversed(self.edits):
            result = result[:start] + binding + result[end:]
        return result


def saved_header(line: str) -> str:
    # Dashboard validates existing hosted import maps before saving a Page.
    match = re.fullmatch(r'<script type="importmap">([^<>]+)</script>\n', line)
    if match:
        data = json.loads(match[1])
        if DASHBOARD in data["imports"]:
            run_path(str(Path(__file__).with_name("dashboard_check.py")))["dashboard_map"](match[1])
            return line
        url = data["imports"][SPECIFIER]
        expected = {"imports": {SPECIFIER: url}}
        if re.fullmatch(
            r"https://persistent\.oaistatic\.com/plugins/visualize/charts/(?:[a-f0-9]{64}|"
            + _VERSION
            + r")/plot\.js",
            url,
        ):
            integrity = data["integrity"][url]
            if not re.fullmatch(r"sha256-[A-Za-z0-9+/]{43}=", integrity):
                raise ValueError("Missing saved Plot integrity")
            expected["integrity"] = {url: integrity}
        else:
            raise ValueError("Unknown saved Plot import")
        if json.dumps(expected, separators=(",", ":")) == match[1]:
            return line
    raise ValueError("Expected a saved Plot fragment with its original first line")


def bind(fragment: str) -> tuple[str, list[dict[str, str]] | None]:
    if not fragment.strip() or re.search(r"<(?:!doctype|html|head|body)\b", fragment, re.I):
        raise ValueError("Supply an HTML fragment on stdin")
    if re.search(r"\{\{(?:PLOT|PREVIEW|CHART|WIDGET)_", fragment):
        raise ValueError("Unresolved chart placeholder")
    plot = SPECIFIER in fragment
    dashboard = DASHBOARD in fragment
    controls = CONTROLS in fragment
    if not plot and not dashboard and not controls:
        return fragment, None  # Requested libraries and existing saved renderers.
    if re.search(r"""<script\b[^>]*\btype\s*=\s*['"]?importmap\b""", fragment, re.I):
        raise ValueError("Supply the authored fragment without a second import map")
    header = installed_header(plot=plot, dashboard=dashboard, controls=controls)
    prefix = ""
    if dashboard and fragment.startswith("<!-- vis-bindings"):
        end = fragment.find("\n-->\n")
        if end < 0:
            raise ValueError("Keep the original leading vis-bindings header.")
        end += len("\n-->\n")
        prefix, fragment = fragment[:end], fragment[end:]
    parsed = PlotFragment(fragment, header.startswith("<script>"))
    return prefix + header + parsed.bind(), parsed.scripts


def installed_header(*, plot: bool = True, dashboard: bool = False, controls: bool = False) -> str:
    manifest = json.loads((ASSETS / "manifest.json").read_text())
    if controls and dashboard:
        raise ValueError("Dashboard already registers shared controls. Remove the controls import.")
    if not (plot or dashboard or controls):
        raise ValueError("Choose Plot, Dashboard or both")
    if dashboard and "hostedRelease" not in manifest:
        raise ValueError("Dashboard requires a verified hosted release")
    if controls and (
        "hostedRelease" not in manifest or "controls.js" not in manifest.get("files", {})
    ):
        raise ValueError(
            "Shared controls require a coordinated hosted release. Use a native select."
        )
    if "hostedRelease" not in manifest:
        code = (ASSETS / "plot.js").read_bytes()
        digest = hashlib.sha256(code).hexdigest()
        if (
            manifest["entry"] != "plot.js"
            or digest != manifest["release"]
            or digest != manifest["files"]["plot.js"]
        ):
            raise ValueError("Installed Plot module does not match its build")
        packed = (ASSETS / "plot.inline.js.gz").read_bytes()
        if hashlib.sha256(packed).hexdigest() != manifest["files"]["plot.inline.js.gz"]:
            raise ValueError("Installed inline Plot script does not match its build")
        return local_header(base64.b64encode(packed).decode("ascii"))
    release = manifest["hostedRelease"]
    digest = manifest["release"]
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Expected a Plot module digest")
    if not re.fullmatch(r"[a-f0-9]{64}", release):
        raise ValueError("Expected an immutable Visualize release hash")
    if "chartVersion" in manifest:
        release = manifest["chartVersion"]
        if not re.fullmatch(_VERSION, release):
            raise ValueError("Expected a pinned GenUI version")
    modules = {SPECIFIER: digest} if plot else {}
    if controls:
        modules[CONTROLS] = manifest["files"]["controls.js"]
    if dashboard:
        files = manifest.get("files")
        if not isinstance(files, dict) or set(files) not in (
            {"dashboard.js"},
            {"controls.js", "dashboard.js"},
        ):
            raise ValueError("Install a verified Visualize Dashboard release")
        modules[DASHBOARD] = files["dashboard.js"]
    data = {"imports": {}, "integrity": {}}
    for name, sha in modules.items():
        if not isinstance(sha, str) or not re.fullmatch(r"[a-f0-9]{64}", sha):
            raise ValueError(f"Expected a module digest for {name}")
        filename = name.split(":")[1] + ".js"
        url = f"https://persistent.oaistatic.com/plugins/visualize/charts/{release}/{filename}"
        data["imports"][name] = url
        data["integrity"][url] = "sha256-" + base64.b64encode(bytes.fromhex(sha)).decode("ascii")
    mapping = json.dumps(data, separators=(",", ":"))
    return f'<script type="importmap">{mapping}</script>\n'


def plot_fragment(source: str) -> str:
    if not source.strip() or re.search(r"</?script\b|<!--", source, re.I):
        raise ValueError("Supply module code and escape < in embedded data")
    return (
        '<div id="plot"></div>\n<script type="module">\n'
        'import * as Plot from "visualize:plot"\n'
        'const host = document.getElementById("plot");\n'
        f"{source}\n</script>"
    )


def check_scripts(scripts: list[dict[str, str]], *, wrapped: bool, required: bool = False) -> None:
    # Send source as data once. Never run the fragment or the saved runtime.
    if not scripts:
        print("Static check unavailable: no executable inline scripts.", file=sys.stderr)
        return
    # Report user line numbers even when --plot inserted a three-line prefix.
    payload = [{**scripts[0], "offset": 3}] if wrapped else scripts
    try:
        checked = subprocess.run(
            ["node", "--max-old-space-size=96", Path(__file__).with_name("check.mjs")],
            input=json.dumps(payload).encode(),
            env={k: v for k, v in os.environ.items() if k not in {"NODE_OPTIONS", "NODE_PATH"}},
            capture_output=True,
            check=True,
            timeout=4,
        )
        issues = json.loads(checked.stdout)
        if not isinstance(issues, list) or any(
            issue["severity"] not in ("warning", "error") or not isinstance(issue["message"], str)
            for issue in issues
        ):
            raise ValueError("Invalid report")
    except FileNotFoundError as error:
        if required:
            raise ValueError("Static check requires Node.js.") from error
        print("Static check unavailable: Node.js is missing.", file=sys.stderr)
        return
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as error:
        if required:
            raise ValueError("The installed script checker did not finish.") from error
        print("Static check unavailable: the script checker did not finish.", file=sys.stderr)
        return
    if not issues:
        print("Static check passed.", file=sys.stderr)
    for issue in sorted(issues, key=lambda i: i["severity"])[:5]:
        # Labels and parser messages can contain untrusted control characters.
        message = " ".join(issue["message"].split())[:220]
        message = "".join(c if c.isprintable() else "?" for c in message)
        print(f"Static {issue['severity']}: {message}", file=sys.stderr)
    if any(issue["severity"] == "error" for issue in issues):
        raise ValueError("Fix the script and retry. No file was written.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--wide", action="store_true")
    parser.add_argument(
        "--plot",
        action="store_true",
        help="Wrap a module body with a host and the installed Plot import",
    )
    args = parser.parse_args()
    path = args.path
    # Match codex-apps/protocol/src/visualization-content-reference.ts.
    # A valid HTML file with an unsupported name appears as plain text in chat.
    if (
        not path.is_absolute()
        or ".." in path.parts
        or re.search(r'["\\\n\r]', path.as_posix())
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.html", path.name)
    ):
        parser.error(
            "Chat needs a fresh absolute path without .., quotes or line breaks. "
            "Use lowercase letters, digits and single hyphens in the filename, e.g. chart-1.html."
        )
    try:
        source = sys.stdin.read()
        bound, scripts = bind(plot_fragment(source) if args.plot else source)
        content = bound.encode()
        if len(content) > LIMIT:
            raise ValueError(
                f"Fragment is {len(content)} bytes after binding. Reduce the data to fit {LIMIT} bytes."
            )
        if scripts is not None:
            check_scripts(scripts, wrapped=args.plot)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(content)
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as error:
        parser.error(str(error))
    if sys.platform == "darwin" and os.environ.get("CODEX_SANDBOX") == "seatbelt":
        print(
            "Saved. For visual checks use only the Codex in-app browser. "
            "Do not launch or retry a browser from this sandbox, including via Playwright.",
            file=sys.stderr,
        )
    reference = {"path": str(path)}
    if args.wide:
        reference["mode"] = "wide"
    print("visualize" + json.dumps(reference, separators=(",", ":")) + "")


if __name__ == "__main__":
    main()
