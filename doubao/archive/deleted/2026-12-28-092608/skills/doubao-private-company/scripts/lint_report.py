#!/usr/bin/env python3
"""Shared V3 mode-aware report linter. Stdlib only."""

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from lint_direct_response import CRITICAL_NUMBER, URL, paragraphs


COMMON_BANNED = [
    r"\bTODO\b",
    r"\bTBD\b",
    r"待补充",
    r"保证收益",
    r"稳赚(?:不赔)?",
    r"必然?(?:上涨|下跌)",
    r"强烈推荐(?:买入|卖出)",
    r"建议(?:立即|马上)?(?:买入|卖出|加仓|减仓)",
    r"目标价\s*[:：]?\s*[￥$¥]?\d",
    r"仓位\s*[:：]?\s*\d+(?:\.\d+)?%",
    r"(?:补证|材料)(?:全部)?(?:完成|齐备)后方可安排(?:管理层)?(?:初会|会议)",
    r"没有完整材料.{0,16}(?:无法|不能)评估(?:该|此)?项目",
    r"(?:满足|达到|收到|提供).{0,12}(?:\d+|[一二三四五六七八九十]+)\s*(?:项|条|类).{0,16}(?:安排|推进|进入|开放)",
]
INVALID_GAP_REFUSAL = re.compile(
    r"(?:缺少|没有|未提供).{0,24}(?:Term\s*Sheet|交易条款|审计财报|合同|cohort|私有财务|mandate)"
    r".{0,40}(?:无法|不能|不再|暂不)(?:评估|分析|回答|安排(?:管理层)?(?:初会|会议))",
    re.I,
)
DATA_ROOM_CONFLATION = re.compile(
    r"(?:进入|开放)数据室.{0,24}(?:等于|意味着|视为|即为).{0,12}(?:投资推进|立项|通过)",
    re.I,
)
ADJACENT_PRODUCT_PROOF = re.compile(
    r"(?:相邻|同类|关联方).{0,12}(?:产品|技术).{0,24}(?:证明|证实|说明).{0,16}(?:目标|该).{0,12}(?:技术|产品).{0,12}(?:商业化|收入)",
    re.I,
)
SENSITIVE = [
    r"\b\d{17}[\dXx]\b",
    r"\b\d{16,19}\b",
    r"\b1[3-9]\d{9}\b",
]
FACT_RE = re.compile(r"\{fact:([A-Za-z0-9_.-]+)\}")
CAVEAT_TERMS = re.compile(r"不等于|不外推|不反推|不据此|未证|不构成|不得据此")


class ReportText(HTMLParser):
    """Expose HTML prose to the same checks used for text reports."""

    blocks = {"article", "br", "div", "h1", "h2", "h3", "li", "p", "section", "td", "th", "tr"}
    hidden_tags = {"head", "script", "style", "template"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self.links = {}
        self.targets = set()
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if self.hidden is not None:
            return
        if tag in self.hidden_tags:
            self.hidden = tag
            return
        if tag in self.blocks:
            self.parts.append("\n\n## " if tag == "h2" else "\n\n")
        attributes = dict(attrs)
        if attributes.get("id"):
            self.targets.add(attributes["id"])
        if tag == "a":
            if attributes.get("name"):
                self.targets.add(attributes["name"])
            if attributes.get("href"):
                self.links[len(self.parts)] = attributes["href"].strip()
                self.parts.append("")

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None
        elif self.hidden is None and tag in self.blocks:
            self.parts.append("\n\n")

    def handle_data(self, data):
        if self.hidden is None:
            self.parts.append(data)


def parse_html(text):
    parser = ReportText()
    parser.feed(text)
    parser.close()
    return parser


def check_html_references(report):
    errors = []
    marked = report.parts.copy()
    # Track links separately from visible prose so the existing content checks see no URLs.
    for index, href in report.links.items():
        if href.startswith("#") and len(href) > 1:
            target = unquote(href[1:])
            if target in report.targets:
                marked[index] = "\0"
            elif target.lower() != "top":
                errors.append(f"broken HTML reference: {href}")
        elif href.startswith(("https://", "http://")) and URL.fullmatch(href):
            marked[index] = "\0"
    blocks = paragraphs("".join(marked))
    warnings = []
    for index, block in enumerate(blocks):
        if not CRITICAL_NUMBER.search(block):
            continue
        nearby = " ".join(blocks[max(0, index - 1):index + 2])
        if "\0" not in nearby and not URL.search(nearby):
            excerpt = " ".join(block.split())[:100]
            warnings.append(f"review possible missing source: {excerpt}")
    return errors, warnings


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("report")
    parser.add_argument("facts", nargs="?", help="fact table, required for Markdown")
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent.parent / "config" / "runtime.json"),
    )
    args = parser.parse_args()
    report = Path(args.report)
    is_html = report.suffix.lower() == ".html"
    if not is_html and args.facts is None:
        parser.error("facts are required for Markdown reports")
    try:
        text = report.read_text(encoding="utf-8")
        facts = load(args.facts) if args.facts is not None else {}
        config = load(args.config)
    except Exception as error:
        print(f"ERROR: cannot load input: {error}")
        return 2

    errors = []
    warnings = []
    if is_html:
        html = parse_html(text)
        errors, warnings = check_html_references(html)
        text = "".join(html.parts)
    mode = facts.get("meta", {}).get("mode")
    if args.facts is not None and mode not in config.get("modes", {}):
        errors.append(f"unsupported or missing mode: {mode}")
    patterns = COMMON_BANNED + config.get("banned_patterns", [])
    for pattern in patterns:
        if re.search(pattern, text, re.I):
            errors.append(f"banned pattern: {pattern}")
    if INVALID_GAP_REFUSAL.search(text):
        errors.append("invalid blanket refusal caused by a slot-scoped data gap")
    if DATA_ROOM_CONFLATION.search(text):
        errors.append("data-room access conflated with investment progression")
    if ADJACENT_PRODUCT_PROOF.search(text):
        errors.append("adjacent product used to prove target commercialization")
    main_text = re.split(r"^##\s+(?:附录|来源账|技术附录|证据附录)", text, maxsplit=1, flags=re.M)[0]
    for index, paragraph in enumerate(re.split(r"\n\s*\n", main_text), 1):
        if len(CAVEAT_TERMS.findall(paragraph)) >= 3:
            errors.append(f"paragraph {index}: repeated caveats obscure the business judgment")
    if config.get("privacy_scan"):
        for pattern in SENSITIVE:
            if re.search(pattern, text):
                errors.append(f"sensitive data pattern: {pattern}")

    refs = set(FACT_RE.findall(text))
    known = {
        claim.get("claim_id")
        for claim in facts.get("claims", [])
        if isinstance(claim, dict) and claim.get("claim_id")
    }
    for ref in sorted(refs - known):
        errors.append(f"unknown fact binding: {ref}")
    for item in warnings:
        print("WARNING:", item)
    for item in errors:
        print("ERROR:", item)
    print(
        f"SUMMARY errors={len(errors)} warnings={len(warnings)} "
        f"mode={mode} fact_bindings={len(refs)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
