"""Inspect static composition structure without rendering or executing HTML."""

import json
import sys
from html.parser import HTMLParser


class ChartStructure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.roots = []
        self.ids = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("noscript", "title", "textarea"):
            self.set_cdata_mode(tag)
        attributes = dict(reversed(attrs))
        if "id" in attributes:
            self.ids.append(attributes["id"])
        active = list(self.stack[-1][1]) if self.stack else []
        if "id" in attributes or "data-viz-composition" in attributes:
            root = {"id": attributes.get("id"), "elements": [], "configs": [], "options": []}
            self.roots.append(root)
            active.append(root)
        for root in active:
            root["elements"].append({"tag": tag, "attrs": attributes})
        if tag == "script":
            inert = any(parent == "template" for parent, _ in self.stack)
            script = {"attrs": attributes, "source": "", "inert": inert}
            self.scripts.append(script)
            for root in active:
                if "data-viz-chart" in attributes:
                    root["configs"].append(script)
                if "data-viz-options" in attributes:
                    root["options"].append(script)
        if tag not in {
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        }:
            self.stack.append((tag, active))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "script":
            self.scripts[-1]["source"] += data


if __name__ == "__main__":
    try:
        parser = ChartStructure()
        parser.feed(sys.stdin.read())
        parser.close()
        print(json.dumps({"roots": parser.roots, "ids": parser.ids, "scripts": parser.scripts}))
    except ValueError as error:
        sys.exit(str(error))
