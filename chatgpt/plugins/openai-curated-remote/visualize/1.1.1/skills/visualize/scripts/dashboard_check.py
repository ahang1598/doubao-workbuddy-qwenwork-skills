"""Validate the portable Dashboard runtime import without executing authored code."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from html.parser import HTMLParser
from typing import NamedTuple

_DASHBOARD_MAJOR_ENTRY = "https://persistent.oaistatic.com/plugins/visualize/charts/v1/dashboard.js"
# Check only releases whose public exports have been verified. Historical
# hashes, the moving v1 entry and other saved versions retain their own API.
_PAGE_EXPORTS = {
    "DashboardPage",
    "bindView",
    "choices",
    "derive",
    "offerPlotCopy",
    "onData",
    "selectedRows",
    "selection",
    "table",
}
_RELEASE_EXPORTS = {"1.11.0": _PAGE_EXPORTS | {"mountChart"}, "1.11.1-alpha.5": _PAGE_EXPORTS}
_HTML_SPACE = " \t\n\f\r"
_DASHBOARD_ENTRY = re.compile(
    r"https://persistent\.oaistatic\.com/plugins/visualize/charts/"
    r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})"
    r"(?:-alpha\.[1-9][0-9]*)?/dashboard\.js"
)
_JS_TOKENS = re.compile(
    r"""//[^\r\n\u2028\u2029]*|/\*.*?(?:\*/|$)|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|[\w$]+|\+\+|--|[^\s]""",
    re.DOTALL,
)
_REGEXP_LITERAL = re.compile(r"/(?:\\[^\r\n]|\[(?:\\.|[^\]\\\r\n])*\]|[^/\[\\\r\n])+/[a-z]*")
_REGEXP_PREFIXES = frozenset("( [ { = , : ; ! ~ ? & | + - * > return throw case yield".split())
_IDENTIFIER = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_LINE_TERMINATOR = re.compile(r"[\r\n\u2028\u2029]")
_RESERVED = frozenset(
    "await break case catch class const continue debugger default delete do else enum export extends false finally "
    "for function if import in instanceof let new null return static super switch this throw true try typeof var "
    "void while with yield implements interface package private protected public".split()
)


class _Token(NamedTuple):
    text: str
    start: int
    end: int


_DASHBOARD = "visualize:dashboard"


def dashboard_map(source: str) -> str:
    """Accept only the writer's exact one-release, integrity-bound Dashboard map."""
    try:
        data = json.loads(source)
        imports = data["imports"]
        entry = imports[_DASHBOARD]
        if not _supported_entry(entry):
            raise ValueError
        expected = {}
        if "visualize:plot" in imports:
            expected["visualize:plot"] = entry.removesuffix("dashboard.js") + "plot.js"
        expected[_DASHBOARD] = entry
        integrity = {url: data["integrity"][url] for url in expected.values()}
        if not all(re.fullmatch(r"sha256-[A-Za-z0-9+/]{43}=", sha) for sha in integrity.values()):
            raise ValueError
        canonical = json.dumps({"imports": expected, "integrity": integrity}, separators=(",", ":"))
        if canonical == source:
            return entry
    except (KeyError, TypeError, ValueError, RecursionError):
        pass
    raise ValueError("Keep the original Dashboard import map and integrity metadata intact.")


def validate_dashboard_import(
    html: str,
    expected_base_url: str | None = None,
    *,
    original_html: str | None = None,
    exact: bool = False,
    installed_map: Callable[[bool], str] | None = None,
) -> str | None:
    """Validate the active import and return the required entry for a pinned check or edit."""
    if _DASHBOARD in html or (original_html and _DASHBOARD in original_html):
        current = _mapped_entry(html)
        if original_html is not None:
            if current != _mapped_entry(original_html):
                raise ValueError("Keep the original Dashboard import map on edits.")
        elif expected_base_url is not None:
            if (
                exact
                or not installed_map
                or current[1] != installed_map("visualize:plot" in current[1])
            ):
                raise ValueError("Use the installed Dashboard import map.")
        return current[0]
    expected = (
        None if expected_base_url is None else expected_base_url.rstrip("/") + "/dashboard.js"
    )
    if expected is not None and not _supported_entry(expected):
        raise ValueError("The installed Visualize chart pin must use Charts 1.7.1 or later.")
    allowed = None if expected is None else {expected, _DASHBOARD_MAJOR_ENTRY}
    if original_html is not None:
        saved = _find_entry(original_html, for_edit=True)
        if saved is None:
            raise ValueError(
                "Original Dashboard HTML must have an active supported Dashboard import."
            )
        if _find_entry(html, {saved}, for_edit=True) is None:
            raise ValueError(f"Edited HTML must retain the original Dashboard import: {saved}")
        return saved

    if exact:
        if expected is None or _find_entry(html, {expected}) is None:
            raise ValueError(
                f"Import the selected Dashboard release in an active module: {expected}"
            )
        return expected
    if _find_entry(html, allowed) is not None:
        return None
    if allowed and _find_entry(html):
        raise ValueError(
            "Dashboard runtime differs from the installed chart guide. "
            "For a saved Page, replace --check --dashboard with --check-dashboard-edit ORIGINAL_HTML "
            "to verify the saved import and check payloads against the installed schema. "
            f"For a new Page, import {_DASHBOARD_MAJOR_ENTRY} or {expected}."
        )
    entry = (
        expected
        or "https://persistent.oaistatic.com/plugins/visualize/charts/<version>/dashboard.js"
    )
    raise ValueError(
        f'index.html must import the Dashboard runtime in an active module script: import "{entry}"; '
        "Use Charts 1.7.1 or later."
    )


def _mapped_entry(html: str) -> tuple[str, str]:
    parser = _DashboardImportParser({_DASHBOARD})
    parser.feed(html)
    parser.close()
    if not parser.entry or parser.base_href is not None or not parser.map_source:
        raise ValueError("Use one installed map before a static visualize:dashboard import.")
    entry = dashboard_map(parser.map_source)
    return entry, f'<script type="importmap">{parser.map_source}</script>\n'


def _find_entry(
    html: str, allowed: set[str] | None = None, *, for_edit: bool = False
) -> str | None:
    parser = _DashboardImportParser(allowed)
    parser.feed(html)
    parser.close()
    if for_edit and (parser.has_import_map or parser.base_href):
        feature = "import maps" if parser.has_import_map else "document base URLs"
        raise ValueError(
            f"--check-dashboard-edit cannot resolve {feature}. "
            "Confirm the saved and edited Pages load the same Dashboard module URL in your target browser."
        )
    return parser.entry


def _supported_entry(url: str) -> bool:
    if re.fullmatch(
        r"https://persistent\.oaistatic\.com/plugins/visualize/charts/[0-9a-f]{64}/dashboard\.js",
        url,
    ):
        return True
    match = _DASHBOARD_ENTRY.fullmatch(url)
    return match is not None and tuple(map(int, match.groups())) >= (1, 7, 1)


def _tokens(source: str) -> list[_Token]:
    tokens: list[_Token] = []
    position = 0
    while match := _JS_TOKENS.search(source, position):
        token = match[0]
        position = match.end()
        if token.startswith(("//", "/*")):
            continue
        if token == "/" and (not tokens or tokens[-1].text in _REGEXP_PREFIXES):
            if literal := _REGEXP_LITERAL.match(source, match.start()):
                token = literal[0]
                position = literal.end()
        tokens.append(_Token(token, match.start(), position))
    return tokens


def _specifier(source: str, tokens: list[_Token], start: int) -> tuple[str, set[str]] | None:
    """Recognize a complete static import declaration, without evaluating JavaScript."""

    def at(index: int) -> str:
        return tokens[index].text if index < len(tokens) else ""

    def string(index: int) -> str | None:
        token = at(index)
        return (
            token[1:-1]
            if len(token) >= 2 and token[0] in ("'", '"') and token[-1] == token[0]
            else None
        )

    def identifier(index: int) -> bool:
        token = at(index)
        return _IDENTIFIER.fullmatch(token) is not None and token not in _RESERVED

    imports: set[str] = set()

    def group(index: int) -> int | None:
        if at(index) == "*":
            return index + 3 if at(index + 1) == "as" and identifier(index + 2) else None
        if at(index) != "{":
            return None
        index += 1
        locals_seen: set[str] = set()
        while at(index) != "}":
            name = at(index)
            if not identifier(index):
                return None
            imports.add(name)
            index += 1
            if at(index) == "as":
                if not identifier(index + 1):
                    return None
                name = at(index + 1)
                index += 2
            if name in locals_seen:
                return None
            locals_seen.add(name)
            if at(index) == ",":
                index += 1
            elif at(index) != "}":
                return None
        return index + 1 if locals_seen else None

    index = start
    url = string(index)
    if url is None:
        index = group(index) or -1
        if index < 0 or at(index) != "from":
            return None
        index += 1
        url = string(index)
    if url is None or (
        at(index + 1) not in ("", ";")
        and not _LINE_TERMINATOR.search(source, tokens[index].end, tokens[index + 1].start)
    ):
        return None
    return url, imports


def _imported_entry(source: str, matches: Callable[[str], bool]) -> str | None:
    tokens = _tokens(source)
    entry = None
    depth = 0
    for index, current in enumerate(tokens):
        token = current.text
        if token in ("{", "(", "["):
            depth += 1
        elif token in ("}", ")", "]"):
            depth -= 1
        elif token == "import" and depth == 0 and _starts_statement(source, tokens, index):
            specifier = _specifier(source, tokens, index + 1)
            if specifier is None:
                continue
            url, names = specifier
            if url == _DASHBOARD and (names - _PAGE_EXPORTS):
                raise ValueError(
                    f"Dashboard does not export {', '.join(sorted(names - _PAGE_EXPORTS))}."
                )
            if _DASHBOARD_ENTRY.fullmatch(url):
                version = url.split("/")[-2]
                if version in _RELEASE_EXPORTS:
                    missing = sorted(names - _RELEASE_EXPORTS[version])
                    if missing:
                        raise ValueError(
                            f"Dashboard {version} does not export {', '.join(missing)}."
                        )
            if matches(url) and entry is None:
                entry = url
    return entry


def _starts_statement(source: str, tokens: list[_Token], index: int) -> bool:
    if index == 0 or tokens[index - 1].text in (";", "}"):
        return True
    previous = tokens[index - 1]
    if not _LINE_TERMINATOR.search(source, previous.end, tokens[index].start):
        return False
    return (
        previous.text in (")", "]", "++", "--", "true", "false", "null", "this")
        or previous.text[0] in ("'", '"', "`", "/")
        or previous.text[0].isdigit()
        or (_IDENTIFIER.fullmatch(previous.text) is not None and previous.text not in _RESERVED)
    )


class _DashboardImportParser(HTMLParser):
    def __init__(self, allowed: set[str] | None) -> None:
        super().__init__()
        self.allowed = allowed
        self.mapped = allowed == {_DASHBOARD}
        self.map_source = ""
        self.in_map = False
        self.module_seen = False
        self.entry: str | None = None
        self.has_import_map = False
        self.base_href: str | None = None
        self.template_depth = 0
        self.inline_module = False

    def matches(self, url: str) -> bool:
        if self.mapped:
            if url == _DASHBOARD:
                if self.entry:
                    raise ValueError("Import visualize:dashboard exactly once.")
                self.entry = url
                return True
            if _supported_entry(url) or url == _DASHBOARD_MAJOR_ENTRY:
                raise ValueError("Do not mix Dashboard URLs with visualize:dashboard.")
        if self.allowed is not None:
            return url in self.allowed
        return url == _DASHBOARD_MAJOR_ENTRY or _supported_entry(url)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("noscript", "textarea", "title", "iframe", "xmp", "noembed", "noframes"):
            self.set_cdata_mode(tag)
            return
        if tag == "template":
            self.template_depth += 1
        if self.template_depth or tag not in ("base", "script"):
            return
        # HTML uses the first occurrence of a duplicate attribute.
        attributes = dict(reversed(attrs))
        if tag == "base":
            if self.base_href is None and "href" in attributes:
                self.base_href = (attributes["href"] or "").strip(_HTML_SPACE)
            return
        script_type = (attributes.get("type") or "").lower()
        # Firefox processes import maps with surrounding HTML whitespace.
        if self.mapped and script_type.strip(_HTML_SPACE) == "importmap":
            if (
                self.has_import_map
                or self.module_seen
                or self.get_starttag_text() != '<script type="importmap">'
            ):
                raise ValueError("Use one installed Dashboard map before all modules.")
            self.in_map = True
        if script_type.strip(_HTML_SPACE) == "importmap" and "src" not in attributes:
            self.has_import_map = True
        if script_type.strip() != "module":
            return
        self.module_seen = True
        if self.mapped and script_type != "module":
            raise ValueError("Use an active module script.")
        if "src" in attributes:
            url = (attributes["src"] or "").strip()
            if self.mapped and (
                url == _DASHBOARD or _supported_entry(url) or url == _DASHBOARD_MAJOR_ENTRY
            ):
                raise ValueError("Use one static Dashboard import in an inline module.")
            if self.entry is None and self.matches(url):
                self.entry = url
        else:
            self.inline_module = True

    def handle_data(self, data: str) -> None:
        if self.in_map:
            self.map_source += data
        if self.inline_module:
            # Keep the first saved pin while still checking subsequent imports.
            entry = _imported_entry(data, self.matches)
            self.entry = self.entry or entry

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.in_map = False
            self.inline_module = False
        elif tag == "template" and self.template_depth:
            self.template_depth -= 1


class DashboardViews(HTMLParser):
    """Mirror the viewer's opt-in: one visible tab, hidden siblings and explicit sources."""

    _VOID = frozenset(
        "area base br col embed hr img input link meta param source track wbr".split()
    )

    def __init__(self, html: bytes) -> None:
        super().__init__()
        # Tag, hidden subtree, and tab-list subtree for each open element.
        self.parents: list[tuple[str, bool, bool]] = []
        self.template_depth = 0
        self.static_views: set[str] = set()
        self.tabs = False
        self.ambiguous = False
        self.visible: set[str] = set()
        self.hidden: set[str] = set()
        self.sources: dict[str, set[str]] = {}
        self.common: set[str] = set()
        self.feed(html.decode("utf-8-sig"))
        self.close()

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # In HTML a trailing slash does not close a non-void element.
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.template_depth:
            if tag == "template":
                self.template_depth -= 1
            return
        if tag in self._VOID:
            return
        while self.parents:
            parent, hidden, tablist = self.parents.pop()
            if parent == tag:
                return
            if hidden or tablist:
                self.ambiguous = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # querySelectorAll on the viewer's fragment does not enter template.content.
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        attributes = dict(reversed(attrs))
        role = attributes.get("role")
        block = (
            tag in {"dash-block", "experimental-dash-block"} or "data-dashboard-block" in attributes
        )
        tablist = tag in {"dash-tabs", "experimental-dash-tabs"} or role == "tablist"
        self.tabs |= tablist
        _, hidden_parent, in_tabs = self.parents[-1] if self.parents else ("", False, False)
        hidden = hidden_parent or "hidden" in attributes
        if tag not in self._VOID:
            self.parents.append((tag, hidden, in_tabs or tablist))

        view = attributes.get("data-views", attributes.get("data-view"))
        views = (view or "").split()
        if block and "sources" in attributes:
            if hidden_parent and view is not None:
                # The viewer cannot narrow demand through a hidden loading barrier.
                self.ambiguous = True
            names = (attributes["sources"] or "").split()
            if not views:
                self.common.update(names)
            for key in views:
                (self.hidden if hidden else self.visible).add(key)
                self.sources.setdefault(key, set()).update(names)
        elif not hidden:
            if in_tabs and role == "tab" and attributes.get("aria-selected") == "true":
                self.static_views.update(
                    (view if view is not None else attributes.get("value") or "").split()
                )
            elif "sources" not in attributes and (block or tag == "section" or role == "tabpanel"):
                self.static_views.update(views)

    def peak(self, datasets: Mapping[str, tuple[str, int]]) -> int:
        def size(names: set[str]) -> int:
            return sum(dict(datasets[name] for name in names if name in datasets).values())

        visible = self.visible or self.static_views
        if (
            self.ambiguous
            or not self.tabs
            or len(visible) != 1
            or not self.hidden
            or visible & self.hidden
        ):
            return size(set(datasets))
        common = set(datasets).difference(*self.sources.values()) | self.common
        return max(size(names | common) for names in self.sources.values())
