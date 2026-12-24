#!/usr/bin/env python3
"""Check or normalize citation numbering in one saved UTF-8 HTML report.

Python 3.9+, standard library only. No network or HTML/JavaScript execution.
Source identities and citation targets stay stable; unreferenced entries stay
in the file and require review. Exit 0: structural pass; 1: review required;
2: unsupported/ambiguous markup or I/O error. This does not verify evidence.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from html import escape, unescape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import unquote


VOID = set("area base br col embed hr img input link meta param source track wbr".split())
SOURCE_CLASSES = {"sources", "references", "source-list", "reference-list"}
GROUP_CLASSES = {"ref", "citation", "citations"}
NUMBER = re.compile(r"\[\s*(\d+)\s*\]")
SEPARATOR = re.compile(r"[\s,，、;；]*")


class MarkupError(ValueError):
    pass


@dataclass(eq=False)
class Node:
    tag: str
    attrs: dict
    start: int
    open_end: int
    parent: Node | None
    children: list = field(default_factory=list)
    close_start: int | None = None
    end: int | None = None


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.offsets = [0] + [m.end() for m in re.finditer("\n", text)]
        self.nodes = []
        self.stack = []
        self.attribute_errors = []
        self.feed(text)
        self.close()

    def absolute_position(self):
        line, col = self.getpos()
        return self.offsets[line - 1] + col

    def handle_starttag(self, tag, attrs):
        start = self.absolute_position()
        parent = self.stack[-1] if self.stack else None
        node = Node(tag, dict(attrs), start, start + len(self.get_starttag_text()), parent)
        if len(attrs) != len(node.attrs):
            self.attribute_errors.append(start)
        self.nodes.append(node)
        if parent:
            parent.children.append(node)
        if tag in VOID:
            node.close_start = node.end = node.open_end
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            node = self.stack.pop()
            node.close_start = node.end = node.open_end

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                node = self.stack[i]
                node.close_start = self.absolute_position()
                node.end = self.text.index(">", node.close_start) + 1
                del self.stack[i:]
                return


def classes(node):
    return set((node.attrs.get("class") or "").split())


def ancestors(node):
    while node.parent:
        node = node.parent
        yield node


def inside(node, container):
    return any(parent is container for parent in ancestors(node))


def closed(node):
    if node.end is None or node.close_start is None:
        raise MarkupError("Citation/source elements need explicit closing tags.")


def plain_content(doc, node):
    closed(node)
    raw = doc.text[node.open_end:node.close_start]
    if node.children or "<" in raw:
        raise MarkupError("Citation links must contain plain labels, with styling on their parent.")
    return unescape(raw).strip()


def analyze(text, sources_id=None):
    doc = Document(text)
    if doc.attribute_errors:
        raise MarkupError("Duplicate HTML attributes are ambiguous; fix them before numbering.")
    ids = [n.attrs["id"] for n in doc.nodes if "id" in n.attrs]
    duplicates = [key for key, count in Counter(ids).items() if count > 1]
    if duplicates:
        raise MarkupError("Duplicate HTML IDs: " + ", ".join(map(str, duplicates)))
    lists = []
    for node in doc.nodes:
        if node.tag != "ol":
            continue
        if sources_id:
            selected = node.attrs.get("id") == sources_id
        else:
            selected = (
                "data-citation-sources" in node.attrs
                or node.attrs.get("id") in SOURCE_CLASSES
                or bool(classes(node) & SOURCE_CLASSES)
                or any(classes(a) & SOURCE_CLASSES for a in ancestors(node))
            )
        if selected:
            lists.append(node)
    if len(lists) != 1:
        raise MarkupError("Identify exactly one <ol data-citation-sources>, or use --sources-id.")
    source_list = lists[0]
    closed(source_list)
    entries = source_list.children
    if not entries or any(n.tag != "li" for n in entries):
        raise MarkupError("The source list must contain direct <li id=...> entries only.")
    cursor = source_list.open_end
    separators = []
    for entry in entries:
        closed(entry)
        key = entry.attrs.get("id")
        if not key or re.search(r"\s", key):
            raise MarkupError("Every source entry needs a unique ID without whitespace.")
        entry_text = re.sub(r"<[^>]*>", "", text[entry.open_end:entry.close_start])
        if re.match(r"\s*(?:\[\d+\]|\d+[.、]\s)", unescape(entry_text)):
            raise MarkupError("Use automatic <ol> numbering; remove manually prefixed source numbers.")
        gap = text[cursor:entry.start]
        if gap.strip():
            raise MarkupError("Keep source-list notes outside the <ol>; gaps must be whitespace.")
        separators.append(gap)
        cursor = entry.end
    suffix = text[cursor:source_list.close_start]
    if suffix.strip():
        raise MarkupError("Keep source-list notes outside the <ol>.")
    by_id = {n.attrs["id"]: n for n in entries}
    refs = []
    for node in doc.nodes:
        if node.tag != "a" or inside(node, source_list):
            continue
        href = node.attrs.get("href") or ""
        target = unquote(href[1:]) if href.startswith("#") else None
        marked = "data-cite" in node.attrs or any(classes(a) & GROUP_CLASSES for a in ancestors(node))
        # Also recognize unmarked numeric links so broken legacy citations fail.
        raw_label = text[node.open_end:node.close_start] if node.close_start is not None else ""
        numeric_link = NUMBER.fullmatch(unescape(raw_label).strip())
        if not (marked or target in by_id or numeric_link):
            continue
        if any(a.tag in {"script", "style", "template"} for a in ancestors(node)):
            raise MarkupError("Citations must be in the report DOM, not in scripts or templates.")
        if target not in by_id:
            raise MarkupError("Citation does not target a source entry: " + href)
        label = plain_content(doc, node)
        match = NUMBER.fullmatch(label)
        if not match and "data-cite" not in node.attrs:
            raise MarkupError("Unmarked citations need numeric labels; use data-cite for draft labels.")
        refs.append({"node": node, "target": target, "number": int(match[1]) if match else None})
    if not refs:
        raise MarkupError("No inline citations found; numbering cannot establish source coverage.")
    # Plain numbers in an explicitly marked citation group are not clickable.
    for group in doc.nodes:
        if group.tag != "a" and classes(group) & GROUP_CLASSES:
            closed(group)
            remaining = text[group.open_end:group.close_start]
            for ref in reversed(refs):
                node = ref["node"]
                if inside(node, group):
                    left, right = node.start - group.open_end, node.end - group.open_end
                    remaining = remaining[:left] + remaining[right:]
            if NUMBER.search(remaining):
                raise MarkupError("A citation group contains an unlinked numeric marker.")
    order = list(dict.fromkeys(ref["target"] for ref in refs))
    mapping = {key: i + 1 for i, key in enumerate(order)}
    unused = [key for key in by_id if key not in mapping]
    groups = []
    for ref in refs:
        node = ref["node"]
        if groups:
            previous = groups[-1][-1]["node"]
            gap = text[previous.end:node.start]
            if previous.parent is node.parent and SEPARATOR.fullmatch(unescape(gap)):
                groups[-1].append(ref)
                continue
        groups.append([ref])
    issues = []
    incorrect = sum(ref["number"] != mapping[ref["target"]] for ref in refs)
    if incorrect:
        issues.append({"code": "numbering", "occurrences": incorrect})
    unsorted = sum(
        [mapping[r["target"]] for r in group] != sorted(mapping[r["target"]] for r in group)
        for group in groups
    )
    if unsorted:
        issues.append({"code": "citation_group_order", "groups": unsorted})
    desired = order + unused
    if list(by_id) != desired:
        issues.append({"code": "source_list_order"})
    if source_list.attrs.get("start", "1") != "1" or "reversed" in source_list.attrs:
        issues.append({"code": "source_list_counter"})
    for i, entry in enumerate(entries, 1):
        if "value" in entry.attrs and entry.attrs["value"] != str(i):
            issues.append({"code": "source_item_counter", "id": entry.attrs["id"]})
    if unused:
        issues.append({"code": "unreferenced_sources", "ids": unused,
                       "action": "Review missing citations versus genuinely unused sources; neither is changed automatically."})
    return {"doc": doc, "list": source_list, "entries": by_id, "refs": refs,
            "mapping": mapping, "unused": unused, "groups": groups,
            "separators": separators, "suffix": suffix, "issues": issues}


def opening_tag(node, replacements):
    attrs = dict(node.attrs)
    for key, value in replacements.items():
        if value is None:
            attrs.pop(key, None)
        else:
            attrs[key] = value
    return "<" + node.tag + "".join(
        " " + key + ("" if value is None else '="' + escape(value, quote=True) + '"')
        for key, value in attrs.items()
    ) + ">"


def normalize(text, audit):
    patches = []
    for group in audit["groups"]:
        chunks = []
        for ref in sorted(group, key=lambda r: audit["mapping"][r["target"]]):
            node = ref["node"]
            chunks.append(text[node.start:node.open_end] + "[" + str(audit["mapping"][ref["target"]]) + "]"
                          + text[node.close_start:node.end])
        gaps = [text[a["node"].end:b["node"].start] for a, b in zip(group, group[1:])]
        replacement = chunks[0] + "".join(gap + chunk for gap, chunk in zip(gaps, chunks[1:]))
        patches.append((group[0]["node"].start, group[-1]["node"].end, replacement))
    source_list = audit["list"]
    ordered = list(audit["mapping"]) + audit["unused"]
    pieces = []
    for i, key in enumerate(ordered, 1):
        entry = audit["entries"][key]
        chunk = text[entry.start:entry.end]
        if "value" in entry.attrs:
            chunk = opening_tag(entry, {"value": str(i)}) + text[entry.open_end:entry.end]
        pieces.append(audit["separators"][i - 1] + chunk)
    patches.append((source_list.open_end, source_list.close_start, "".join(pieces) + audit["suffix"]))
    if "start" in source_list.attrs or "reversed" in source_list.attrs:
        patches.append((source_list.start, source_list.open_end,
                        opening_tag(source_list, {"start": "1", "reversed": None})))
    previous_end = -1
    for start, end, _ in sorted(patches):
        if start < previous_end:
            raise MarkupError("Overlapping citation edits; no file was written.")
        previous_end = end
    for start, end, replacement in sorted(patches, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def verify_preservation(before, after):
    if Counter(r["target"] for r in before["refs"]) != Counter(r["target"] for r in after["refs"]):
        raise MarkupError("Citation targets changed unexpectedly; no file was written.")
    if set(before["entries"]) != set(after["entries"]):
        raise MarkupError("Source identities changed unexpectedly; no file was written.")
    for key, entry in before["entries"].items():
        other = after["entries"][key]
        if (before["doc"].text[entry.open_end:entry.close_start]
                != after["doc"].text[other.open_end:other.close_start]):
            raise MarkupError("Source content changed unexpectedly; no file was written.")


def write_atomic(path, original, updated):
    if path.read_bytes() != original:
        raise OSError("File changed since reading; refusing to overwrite concurrent edits.")
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".citation-", suffix=".tmp", delete=False) as f:
            name = f.name
            f.write(updated)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(name, path.stat().st_mode)
        if path.read_bytes() != original:
            raise OSError("File changed during normalization; refusing to overwrite concurrent edits.")
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", help="Saved UTF-8 HTML file")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Read-only check (default)")
    mode.add_argument("--fix", action="store_true", help="Normalize safe numbering edits in the same file")
    parser.add_argument("--sources-id", help="ID of a nonstandard source <ol>")
    args = parser.parse_args(argv)
    try:
        path = Path(args.html).resolve()
        original = path.read_bytes()
        bom = b"\xef\xbb\xbf" if original.startswith(b"\xef\xbb\xbf") else b""
        text = original[len(bom):].decode("utf-8")
        before = analyze(text, args.sources_id)
        after = before
        changed = False
        if args.fix:
            updated = normalize(text, before)
            after = analyze(updated, args.sources_id)
            verify_preservation(before, after)
            if any(issue["code"] != "unreferenced_sources" for issue in after["issues"]):
                raise MarkupError("Normalization could not resolve structural issues; no file was written.")
            changed = updated != text
            if changed:
                write_atomic(path, original, bom + updated.encode("utf-8"))
            # Check the saved result, not just the in-memory candidate.
            after = analyze(path.read_bytes()[len(bom):].decode("utf-8"), args.sources_id)
        result = {"status": "needs_review" if after["issues"] else "pass",
                  "scope": "citation_numbering_and_internal_targets_only",
                  "file": str(path), "changed": changed,
                  "citations": len(after["refs"]), "cited_sources": len(after["mapping"]),
                  "source_entries": len(after["entries"]),
                  "first_use_numbers": [next(r["number"] for r in after["refs"] if r["target"] == key)
                                        for key in after["mapping"]],
                  "source_number_map": after["mapping"],
                  "issues_before": before["issues"], "issues": after["issues"],
                  "evidence_support_verified": False, "external_links_checked": False}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if after["issues"] else 0
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "error", "message": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
