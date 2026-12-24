#!/usr/bin/env python3
"""Validate v2-v4 report contracts and supplied artifacts; no network or publishing."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

LEVELS = {"brand", "product_line", "model", "account"}
FORMATS = {"standalone_html", "feishu_doc"}
KINDS = {"bar", "stacked", "trend", "matrix", "timeline", "path", "case"}
IMAGE_MIMES = {"png": "image/png", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}
COMPARISON_FIELDS = {"region", "channel", "specification", "price_basis", "content_basis"}


class Result:
    def __init__(self):
        self.errors, self.warnings, self.pending = [], [], []

    def error(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)

    def wait(self, message):
        self.pending.append(message)


def array(value):
    return value if isinstance(value, list) else []


def string(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def normalize(value):
    return re.sub(r"\s+", " ", str(value)).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def visual_snapshot(visual, evidence, report):
    """Hash shared visual inputs, independently of their delivery representations."""
    keys = ("kind", "question", "alt", "caption", "date", "qualitative_rule", "comparison",
            "mixed_status_note", "exhaustive", "limitations", "render_spec", "points", "source_ids")
    snapshot = {key: visual.get(key) for key in keys}
    if report.get("schema_version") == 4 and visual.get("kind") == "case":
        snapshot["case"] = visual.get("case")
    snapshot["content_version"] = report.get("content_version")
    snapshot["evidence"] = [evidence[eid] for eid in array(visual.get("evidence_ids")) if eid in evidence]
    raw = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def visual_asset(visual, delivery_format):
    assets = visual.get("assets")
    if isinstance(assets, dict):
        entry = assets.get(delivery_format)
        return entry if isinstance(entry, dict) else {}
    return {"asset": visual.get("asset"), "sha256": visual.get("sha256"), "format": "png"}


def check_image(raw, fmt, owner, r):
    if not isinstance(fmt, str):
        r.error(f"{owner}: image format must be text")
        return
    signatures = {
        "png": raw.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpeg": raw.startswith(b"\xff\xd8\xff"),
        "webp": len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP",
        "gif": raw.startswith((b"GIF87a", b"GIF89a")),
    }
    if not signatures.get(fmt, False):
        r.error(f"{owner}: invalid {fmt} image signature")


def check_feishu_policy(report, r):
    """Record rules actually read from the document skill, not an invented platform default."""
    policy = report.get("feishu_policy")
    if not isinstance(policy, dict):
        r.error("report.feishu_policy must record the current document skill requirements")
        return {}
    fields(policy, ("skill", "basis"), "report.feishu_policy", r)
    modes = policy.get("chart_presentations")
    if (not isinstance(modes, list) or not modes or
            any(not isinstance(mode, str) or mode not in {"html5_block", "img"} for mode in modes) or
            len(modes) != len(set(modes))):
        r.error("feishu_policy.chart_presentations must select the modes allowed by the document skill")
    images = policy.get("image_formats")
    if (not isinstance(images, list) or not images or
            any(not isinstance(fmt, str) or fmt not in IMAGE_MIMES for fmt in images)):
        r.error("feishu_policy.image_formats must record allowed original-evidence image formats")
    constraints = policy.get("html_constraints", {})
    if not isinstance(constraints, dict):
        r.error("feishu_policy.html_constraints must be an object")
        constraints = {}
    for key in ("max_bytes", "reference_width_px"):
        if key in constraints and (not number(constraints[key]) or constraints[key] <= 0):
            r.error(f"feishu_policy.html_constraints.{key} must be positive")
    metas = constraints.get("required_meta", {})
    if not isinstance(metas, dict) or not all(string(k) and string(v) for k, v in metas.items()):
        r.error("feishu_policy.html_constraints.required_meta must map names to required values")
    return policy


def svg_bytes(raw):
    # Outside whitespace is not part of the fragment embedded in HTML.
    return raw.strip()


def check_svg(raw, visual, expected_snapshot, r):
    vid = visual["id"]
    try:
        text = raw.decode("utf-8")
        if re.search(r"<!DOCTYPE|<!ENTITY|<\?xml", text, re.I):
            raise ValueError("use a standalone SVG fragment without declarations/entities")
        root = ET.fromstring(text)
        name = lambda tag: tag.rsplit("}", 1)[-1]
        if name(root.tag) != "svg":
            raise ValueError("root must be svg")
        box = [float(x) for x in re.split(r"[,\s]+", root.get("viewBox", "").strip())]
        if len(box) != 4 or not all(math.isfinite(v) for v in box) or box[2] <= 0 or box[3] <= 0:
            raise ValueError("finite positive viewBox is required")
        if root.get("data-visual-id") != vid:
            r.error(f"{vid}: SVG visual binding differs")
        if set(root.get("data-source-ids", "").split()) != set(array(visual.get("source_ids"))):
            r.error(f"{vid}: SVG source binding differs")
        if root.get("data-content-sha256") != expected_snapshot:
            r.error(f"{vid}: SVG content snapshot differs")
        title = [e for e in root if name(e.tag) == "title" and normalize("".join(e.itertext()))]
        desc = [e for e in root if name(e.tag) == "desc" and normalize("".join(e.itertext()))]
        labels = root.get("aria-labelledby", "").split()
        if (root.get("role") != "img" or not title or not desc or
                not title[0].get("id") or not desc[0].get("id") or
                not {title[0].get("id"), desc[0].get("id")}.issubset(set(labels))):
            r.error(f"{vid}: SVG needs role=img and labelled title/desc")
        if not any(name(e.tag) == "text" and normalize("".join(e.itertext())) for e in root.iter()):
            r.error(f"{vid}: SVG must retain readable text elements")
        for elem in root.iter():
            tag = name(elem.tag)
            if tag in {"script", "foreignObject", "iframe", "object", "embed"}:
                r.error(f"{vid}: SVG must be static; forbidden {tag}")
            if elem is not root and tag == "svg":
                r.error(f"{vid}: nested SVG is unsupported")
            for key, value in elem.attrib.items():
                attr = name(key)
                if attr.lower().startswith("on"):
                    r.error(f"{vid}: SVG event handlers are not static")
                if attr in {"href", "src"} and tag != "a" and not value.startswith(("#", "data:")):
                    r.error(f"{vid}: SVG resource is not inline: {value}")
        css = text
        if re.search(r"@import\b", css, re.I):
            r.error(f"{vid}: SVG CSS import is not offline")
        for value in re.findall(r"url\(\s*['\"]?([^)'\"\s]+)", css, re.I):
            if not value.startswith(("data:", "#")):
                r.error(f"{vid}: SVG CSS resource is not inline: {value}")
    except (UnicodeError, ET.ParseError, ValueError) as exc:
        r.error(f"{vid}: invalid SVG: {exc}")


def fields(item, names, owner, result):
    for name in names:
        if not string(item.get(name)):
            result.error(f"{owner}.{name} is required")


def index(items, owner, result):
    if not isinstance(items, list):
        result.error(f"{owner} must be an array")
        return {}
    output = {}
    for pos, item in enumerate(items):
        if not isinstance(item, dict) or not string(item.get("id")):
            result.error(f"{owner}[{pos}] must have a string id")
            continue
        if item["id"] in output:
            result.error(f"{owner}: duplicate id {item['id']}")
        output[item["id"]] = item
    return output


def refs(values, target, owner, result, required=False):
    if not isinstance(values, list):
        result.error(f"{owner} must be an array")
        return []
    if required and not values:
        result.error(f"{owner} must not be empty")
    valid = []
    for value in values:
        if not isinstance(value, str) or value not in target:
            result.error(f"{owner}: unknown reference {value!r}")
        else:
            valid.append(value)
    if len(set(valid)) != len(valid):
        result.error(f"{owner}: duplicate reference")
    return valid


def local_asset(base, value, owner, result):
    if not string(value):
        result.error(f"{owner}: missing asset path")
        return None
    path = Path(value)
    if path.is_absolute():
        result.error(f"{owner}: use a report-relative asset path")
        return None
    path = (base / path).resolve()
    if not path.is_relative_to(base.resolve()):
        result.error(f"{owner}: asset escapes report directory")
        return None
    if not path.is_file():
        result.error(f"{owner}: asset not found: {value}")
        return None
    return path


def validate_data(data, base):
    r = Result()
    if not isinstance(data, dict):
        r.error("root must be an object")
        return r, {}
    report = data.get("report", {})
    if not isinstance(report, dict):
        report = {}
    fields(report, ("title", "region", "window", "content_version", "format_basis"), "report", r)
    if report.get("schema_version") not in {2, 3, 4}:
        r.error("report.schema_version must be 2, 3 or 4; migrate legacy delivery_format")
    if report.get("level") not in LEVELS:
        r.error("report.level is invalid")
    if report.get("response_depth") not in {"analysis_only", "decision_support", "activation_plan"}:
        r.error("report.response_depth is invalid")
    if report.get("research_depth") not in {"professional", "quick"}:
        r.error("report.research_depth is invalid")
    formats = array(report.get("delivery_formats"))
    if not formats or any(not isinstance(f, str) or f not in FORMATS for f in formats):
        r.error("report.delivery_formats must select HTML, Feishu, or both")
    if report.get("format_confirmed") is not True:
        r.error("delivery format is unresolved: clarify before rendering/publishing")
    if len([f for f in formats if isinstance(f, str)]) != len(set(f for f in formats if isinstance(f, str))):
        r.error("duplicate delivery format")
    if report.get("schema_version") in {3, 4} and "standalone_html" in formats:
        if report.get("html_navigation") not in {"top_sticky", "responsive_sidebar"}:
            r.error("report.html_navigation must be responsive_sidebar or top_sticky")
        if "html_navigation_position" in report:
            position = report["html_navigation_position"]
            if position not in {"before_cover", "after_cover"}:
                r.error("report.html_navigation_position must be before_cover or after_cover")
            elif report.get("html_navigation") != "top_sticky":
                r.error("html_navigation_position applies only to top_sticky")
    policy = {}
    if report.get("schema_version") == 4 and "feishu_doc" in formats:
        policy = check_feishu_policy(report, r)
    if report.get("schema_version") in {2, 3}:
        r.warn("legacy contract accepted for historical artifacts; new reports must use schema v4")

    names = ("queries", "objects", "sources", "evidence", "coverage", "insights")
    ctx = {name: index(data.get(name), name, r) for name in names}
    for name in ("suggestions", "visuals"):
        ctx[name] = index(data.get(name, []), name, r)
    ctx["report"], ctx["base"] = report, base
    q, objects, sources, evidence = (ctx[k] for k in ("queries", "objects", "sources", "evidence"))
    insights, visuals = ctx["insights"], ctx["visuals"]
    if len(objects) < 2:
        r.error("at least two comparison objects required")
    for name in ("queries", "sources", "evidence", "insights", "coverage"):
        if not ctx[name]:
            r.error(f"{name} must not be empty")

    source_numbers = {}
    for sid, source in sources.items():
        fields(source, ("title", "publisher", "date", "accessed_at", "url", "status"), sid, r)
        n = source.get("number")
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            r.error(f"{sid}.number must be a positive integer")
        elif n in source_numbers:
            r.error(f"duplicate source number {n}")
        else:
            source_numbers[n] = sid
        url = source.get("url", "")
        parsed = urlparse(url if isinstance(url, str) else "")
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            r.error(f"{sid}.url must be a full http(s) URL")
        if source.get("access_status") not in {"opened", "snippet_only", "inaccessible"}:
            r.error(f"{sid}.access_status is invalid")
    ctx["source_numbers"] = source_numbers

    for oid, obj in objects.items():
        fields(obj, ("name", "region", "role", "identity_status"), oid, r)
        if obj.get("level") != report.get("level"):
            r.error(f"{oid}: primary object level differs from report")
        refs(obj.get("source_ids"), sources, f"{oid}.source_ids", r, True)
        if obj.get("identity_status") not in {"verified", "resolved"}:
            r.error(f"{oid}: unresolved identity must not enter a strong comparison")
        if report.get("level") == "account":
            fields(obj, ("account_url", "platform"), oid, r)
        if report.get("level") == "model":
            fields(obj, ("release_date", "sale_status", "generation", "latest_definition"), oid, r)
            if not isinstance(obj.get("is_latest_under_definition"), bool):
                r.error(f"{oid}.is_latest_under_definition must be boolean")

    for eid, item in evidence.items():
        if item.get("object_id") not in objects:
            r.error(f"{eid}.object_id is invalid")
        if item.get("level") not in LEVELS:
            r.error(f"{eid}.level is invalid")
        fields(item, ("label", "period", "scope", "status"), eid, r)
        refs(item.get("source_ids"), sources, f"{eid}.source_ids", r, True)
        if "anchors" in item:
            anchors = item["anchors"]
            if not isinstance(anchors, list) or not anchors:
                r.error(f"{eid}.anchors must be a non-empty array when supplied")
            else:
                for pos, anchor in enumerate(anchors):
                    owner = f"{eid}.anchors[{pos}]"
                    if not isinstance(anchor, dict):
                        r.error(f"{owner} must be an object")
                        continue
                    fields(anchor, ("source_id", "text"), owner, r)
                    if anchor.get("kind") not in ("excerpt", "observation"):
                        r.error(f"{owner}.kind must be excerpt or observation")
                    if anchor.get("source_id") not in array(item.get("source_ids")):
                        r.error(f"{owner}: anchor source is outside evidence sources")
                    if "locator" in anchor and not string(anchor["locator"]):
                        r.error(f"{owner}.locator must be non-empty text")
        if "comparison_scope" in item:
            scoped = item["comparison_scope"]
            if not isinstance(scoped, dict) or not scoped:
                r.error(f"{eid}.comparison_scope must be a non-empty object when supplied")
            else:
                for key, value in scoped.items():
                    if key not in COMPARISON_FIELDS or not string(value):
                        r.error(f"{eid}.comparison_scope: invalid field/value {key}")
        typ = item.get("type")
        if typ not in {"fact", "data", "event", "price", "sample"}:
            r.error(f"{eid}.type is invalid")
        if typ in {"data", "price"}:
            fields(item, ("metric", "unit"), eid, r)
            if not number(item.get("value")):
                r.error(f"{eid}.value must be a finite number; missing is not zero")
        elif not string(item.get("value")) and not number(item.get("value")):
            r.error(f"{eid}.value is required")
        if typ == "sample":
            sample = item.get("sample", {})
            if not isinstance(sample, dict):
                sample = {}
            fields(sample, ("rule", "dedup", "coverage"), f"{eid}.sample", r)
            n = sample.get("n")
            if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
                r.error(f"{eid}.sample.n must be a positive count")
        if "calculation" in item:
            calc = item["calculation"]
            if not isinstance(calc, dict):
                r.error(f"{eid}.calculation must be an object")
            else:
                fields(calc, ("formula",), f"{eid}.calculation", r)
                ids = refs(calc.get("input_ids"), evidence, f"{eid}.calculation.input_ids", r, True)
                if eid in ids:
                    r.error(f"{eid}: calculation cannot use itself")

    covered_objects = set()
    for cid, cell in ctx["coverage"].items():
        oid, state = cell.get("object_id"), cell.get("status")
        if oid not in objects:
            r.error(f"{cid}.object_id is invalid")
        else:
            covered_objects.add(oid)
        fields(cell, ("dimension",), cid, r)
        if cell.get("importance") not in {"critical", "supporting"}:
            r.error(f"{cid}.importance is invalid")
        if state not in {"covered", "partial", "gap", "not_applicable"}:
            r.error(f"{cid}.status is invalid")
        refs(cell.get("evidence_ids", []), evidence, f"{cid}.evidence_ids", r, state in {"covered", "partial"})
        if state in {"partial", "gap"} and cell.get("importance") == "critical":
            fields(cell, ("impact", "resolution"), cid, r)
            if not array(cell.get("attempts")) or not all(string(x) for x in cell["attempts"]):
                r.error(f"{cid}: critical gap needs attempted public research paths")
        if state == "not_applicable" and not string(cell.get("resolution")):
            r.error(f"{cid}: explain why dimension does not apply")
    for oid in objects.keys() - covered_objects:
        r.error(f"{oid}: missing research coverage")

    for iid, item in insights.items():
        fields(item, ("headline", "facts", "mechanism", "competitive_impact"), iid, r)
        if not array(item.get("marketing_lens")):
            r.error(f"{iid}.marketing_lens is required")
        refs(item.get("query_ids"), q, f"{iid}.query_ids", r, True)
        linked_evidence = refs(item.get("evidence_ids"), evidence, f"{iid}.evidence_ids", r, True)
        ids = refs(item.get("source_ids"), sources, f"{iid}.source_ids", r, True)
        evidence_sources = [sid for eid in linked_evidence for sid in array(evidence[eid].get("source_ids"))]
        if not any(sources[s].get("access_status") == "opened" and s in evidence_sources for s in ids):
            r.error(f"{iid}: core claim has no opened source linked to its evidence")
        if "supports" in item:
            supports = item["supports"]
            if not isinstance(supports, list) or not supports:
                r.error(f"{iid}.supports must be a non-empty array when supplied")
            else:
                for pos, support in enumerate(supports):
                    owner = f"{iid}.supports[{pos}]"
                    if not isinstance(support, dict):
                        r.error(f"{owner} must be an object")
                        continue
                    fields(support, ("evidence_id", "supports", "boundary"), owner, r)
                    if support.get("evidence_id") not in linked_evidence:
                        r.error(f"{owner}: support evidence is outside insight evidence")
        if "reasoning" in item and not string(item["reasoning"]):
            r.error(f"{iid}.reasoning must be non-empty text")
        if item.get("claim_type") not in {"observation", "inference", "hypothesis"}:
            r.error(f"{iid}.claim_type is invalid")
        if item.get("claim_type") == "hypothesis" and not string(item.get("limitations")):
            r.error(f"{iid}: hypothesis needs limitations/validation needs")
    for qid, query in q.items():
        fields(query, ("ask",), qid, r)
        ids = refs(query.get("answer_ids", []), insights, f"{qid}.answer_ids", r, query.get("required", True))
        for iid in ids:
            if qid not in array(insights[iid].get("query_ids")):
                r.error(f"{qid}/{iid}: query-insight links disagree")

    for aid, action in ctx["suggestions"].items():
        refs(action.get("basis_insight_ids"), insights, f"{aid}.basis_insight_ids", r, True)
        fields(action, ("headline", "priority_reason", "min_action", "success_signal", "key_risk",
                        "condition", "stop_condition"), aid, r)
    if report.get("response_depth") == "analysis_only" and ctx["suggestions"]:
        r.warn("analysis_only contains actions: ensure they answer the user's actual question")

    object_colors = {}
    for vid, visual in visuals.items():
        fields(visual, ("question", "alt", "caption", "date"), vid, r)
        refs(visual.get("insight_ids"), insights, f"{vid}.insight_ids", r, True)
        eids = refs(visual.get("evidence_ids"), evidence, f"{vid}.evidence_ids", r, True)
        sids = refs(visual.get("source_ids"), sources, f"{vid}.source_ids", r, True)
        if not any(sources[s].get("access_status") == "opened" for s in sids):
            r.error(f"{vid}: visual has no opened source")
        kind = visual.get("kind")
        if kind not in KINDS:
            r.error(f"{vid}.kind is invalid")
        if report.get("schema_version") in {3, 4}:
            if report.get("schema_version") == 4 and kind == "case":
                case = visual.get("case")
                if not isinstance(case, dict):
                    case = {}
                fields(case, ("object_id", "observed_at", "observation", "limitations"),
                       f"{vid}.case", r)
                if case.get("object_id") not in objects:
                    r.error(f"{vid}: case must identify its actual comparison object")
                refs(case.get("source_ids"), sources, f"{vid}.case.source_ids", r, True)
                if not set(array(case.get("source_ids"))).issubset(set(sids)):
                    r.error(f"{vid}: case sources must be included in visual sources")
            spec = visual.get("render_spec")
            if not isinstance(spec, dict):
                spec = {}
            fields(spec, ("title",), f"{vid}.render_spec", r)
            palette = spec.get("object_colors")
            semantics = spec.get("semantic_colors")
            if not isinstance(palette, dict) or not palette:
                r.error(f"{vid}: object_colors must map object ids to fixed hex colors")
                palette = {}
            if not isinstance(semantics, dict):
                r.error(f"{vid}: semantic_colors must be an object")
                semantics = {}
            if not isinstance(spec.get("annotations"), list) or not all(string(x) for x in spec["annotations"]):
                r.error(f"{vid}: annotations must be an array of text")
            for oid, color in palette.items():
                if oid not in objects or not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                    r.error(f"{vid}: invalid object color binding")
                    continue
                if oid in object_colors and object_colors[oid] != color.lower():
                    r.error(f"{vid}: object color changes across visuals for {oid}")
                object_colors[oid] = color.lower()
            for label, color in semantics.items():
                if not string(label) or not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                    r.error(f"{vid}: invalid semantic color")
                elif color.lower() in {c.lower() for c in palette.values() if isinstance(c, str)}:
                    r.error(f"{vid}: semantic colors must be separate from object colors")
            try:
                snapshot = visual_snapshot(visual, evidence, report)
            except (ValueError, TypeError):
                snapshot = ""
                r.error(f"{vid}: content snapshot cannot be computed")
            if visual.get("content_sha256") != snapshot:
                r.error(f"{vid}: content snapshot hash mismatch")
            assets = visual.get("assets")
            if not isinstance(assets, dict):
                r.error(f"{vid}: assets must contain the selected format representations")
                assets = {}
            if any(f not in FORMATS for f in assets):
                r.error(f"{vid}: unknown asset delivery format")
            for fmt in formats:
                entry = visual_asset(visual, fmt)
                fields(entry, ("asset", "format", "sha256", "content_sha256"), f"{vid}.{fmt}", r)
                if not string(entry.get("format")):
                    # Do not treat malformed JSON fields as hashable enum values.
                    local_asset(base, entry.get("asset"), f"{vid}.{fmt}", r)
                    continue
                if report.get("schema_version") == 4:
                    presentation = entry.get("presentation")
                    if fmt == "feishu_doc":
                        if kind == "case":
                            if presentation != "img" or entry.get("format") not in array(policy.get("image_formats")):
                                r.error(f"{vid}.{fmt}: original evidence must use an allowed image block/format")
                        elif presentation not in array(policy.get("chart_presentations")):
                            r.error(f"{vid}.{fmt}: chart presentation violates the current document skill")
                        if presentation == "html5_block" and entry.get("format") != "html":
                            r.error(f"{vid}.{fmt}: html5_block requires an HTML asset")
                        elif presentation == "img" and entry.get("format") not in IMAGE_MIMES:
                            r.error(f"{vid}.{fmt}: image block requires a supported image format")
                        elif presentation == "img" and entry.get("format") not in array(policy.get("image_formats")):
                            r.error(f"{vid}.{fmt}: image format violates the current document skill")
                    elif kind == "case":
                        if entry.get("format") not in IMAGE_MIMES:
                            r.error(f"{vid}.{fmt}: original evidence requires a supported image format")
                    elif entry.get("format") != "svg":
                        r.error(f"{vid}.{fmt}: expected svg")
                else:
                    expected_format = "png" if fmt == "feishu_doc" or kind == "case" else "svg"
                    if entry.get("format") != expected_format:
                        r.error(f"{vid}.{fmt}: expected {expected_format}")
                if entry.get("content_sha256") != snapshot:
                    r.error(f"{vid}.{fmt}: representation content snapshot differs")
                path = local_asset(base, entry.get("asset"), f"{vid}.{fmt}", r)
                if path:
                    raw = path.read_bytes()
                    if entry.get("format") == "svg":
                        raw = svg_bytes(raw)
                        check_svg(raw, visual, snapshot, r)
                        if path.suffix.lower() != ".svg":
                            r.error(f"{vid}.{fmt}: SVG asset needs .svg suffix")
                    elif report.get("schema_version") == 4 and entry.get("format") == "html":
                        if path.suffix.lower() != ".html":
                            r.error(f"{vid}.{fmt}: HTML block needs .html suffix")
                        check_html_block(raw, visual, snapshot, policy, r)
                    elif report.get("schema_version") == 4:
                        check_image(raw, entry.get("format"), f"{vid}.{fmt}", r)
                    elif path.suffix.lower() != ".png" or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                        r.error(f"{vid}.{fmt}: PNG asset is invalid")
                    if hashlib.sha256(raw).hexdigest() != entry.get("sha256"):
                        r.error(f"{vid}.{fmt}: asset hash mismatch")
        else:
            fields(visual, ("sha256",), vid, r)
            path = local_asset(base, visual.get("asset"), vid, r)
            if path:
                if path.suffix.lower() != ".png" or not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                    r.error(f"{vid}: legacy canonical visual must be PNG")
                if digest(path) != visual.get("sha256"):
                    r.error(f"{vid}: asset hash mismatch")
        points = array(visual.get("points"))
        if kind in {"bar", "stacked", "trend"} and not points:
            r.error(f"{vid}: numeric chart needs evidence-bound points")
        if not points and not string(visual.get("qualitative_rule")):
            r.error(f"{vid}: qualitative visual needs an explicit rule")
        chart_data = []
        groups = {}
        for pos, point in enumerate(points):
            if not isinstance(point, dict):
                r.error(f"{vid}.points[{pos}] must be an object")
                continue
            eid = point.get("evidence_id")
            if not isinstance(eid, str) or eid not in eids:
                r.error(f"{vid}: point references evidence outside visual")
                continue
            item = evidence[eid]
            if not number(item.get("value")):
                r.error(f"{vid}: point {eid} must be numeric")
                continue
            if "value" in point:
                r.error(f"{vid}: do not duplicate point values; read evidence.value")
            chart_data.append(item)
            group = point.get("group", "all")
            if not isinstance(group, str):
                r.error(f"{vid}: group must be text")
            else:
                groups.setdefault(group, []).append(item["value"])
        if visual.get("comparison") is True and chart_data:
            keys = ["metric", "unit", "scope", "level"] + ([] if kind == "trend" else ["period"])
            for key in keys:
                values = {normalize(item.get(key, "")) for item in chart_data}
                if len(values) != 1 or "" in values:
                    r.error(f"{vid}: incomparable {key}")
            scopes = [item.get("comparison_scope", {}) for item in chart_data]
            scopes = [scope if isinstance(scope, dict) else {} for scope in scopes]
            for key in COMPARISON_FIELDS.intersection({key for scope in scopes for key in scope}):
                values = {normalize(scope.get(key, "")) for scope in scopes}
                if len(values) != 1 or "" in values or any(value.lower() == "unknown" for value in values):
                    r.error(f"{vid}: incomparable comparison_scope.{key}")
        if len({item.get("status") for item in chart_data}) > 1 and not string(visual.get("mixed_status_note")):
            r.error(f"{vid}: explain mixed actual/estimated/forecast states")
        if kind == "stacked":
            if not isinstance(visual.get("exhaustive"), bool):
                r.error(f"{vid}.exhaustive must explicitly state full or partial composition")
            if visual.get("exhaustive") is False and not string(visual.get("limitations")):
                r.error(f"{vid}: partial composition needs a limitation")
            if visual.get("exhaustive") is True:
                tolerance = visual.get("rounding_tolerance", 0.5)
                if not number(tolerance) or not 0 <= tolerance <= 1:
                    r.error(f"{vid}: rounding tolerance must be between 0 and 1")
                    tolerance = 0.5
                if any(item.get("unit") != "%" for item in chart_data):
                    r.error(f"{vid}: full composition checker expects percent units")
                for group, values in groups.items():
                    if any(v < 0 or v > 100 for v in values) or abs(sum(values) - 100) > tolerance:
                        r.error(f"{vid}: composition {group!r} does not total 100%")

    output = data.get("output", {})
    if not isinstance(output, dict):
        output = {}
    refs(output.get("summary_ids"), insights, "output.summary_ids", r, True)
    sections = index(output.get("sections"), "output.sections", r)
    blocks = index(output.get("blocks"), "output.blocks", r)
    if not sections or not blocks:
        r.error("output needs sections and complete content blocks")
    ctx["sections"], ctx["blocks"] = sections, blocks
    for secid, section in sections.items():
        fields(section, ("title",), secid, r)
        refs(section.get("query_ids", []), q, f"{secid}.query_ids", r)
        refs(section.get("insight_ids", []), insights, f"{secid}.insight_ids", r)
    block_sections = []
    shown_visuals = set()
    for bid, block in blocks.items():
        secid = block.get("section_id")
        if not isinstance(secid, str) or secid not in sections:
            r.error(f"{bid}.section_id is invalid")
        else:
            if not block_sections or block_sections[-1] != secid:
                block_sections.append(secid)
        fields(block, ("text",), bid, r)
        if block.get("kind") not in {"paragraph", "table", "list", "callout", "visual", "references"}:
            r.error(f"{bid}.kind is invalid")
        ids = refs(block.get("source_ids", []), sources, f"{bid}.source_ids", r)
        actual_nums = {int(n) for n in re.findall(r"\[(\d+)\]", str(block.get("text", "")))}
        expected_nums = {sources[s].get("number") for s in ids}
        if actual_nums != expected_nums:
            r.error(f"{bid}: text citations differ from source_ids")
        if re.search(r"\[(?:S|E|I)\d+\]", str(block.get("text", ""))):
            r.error(f"{bid}: internal id leaked into visible text")
        if block.get("kind") == "visual":
            vid = block.get("visual_id")
            if not isinstance(vid, str) or vid not in visuals:
                r.error(f"{bid}.visual_id is invalid")
            else:
                shown_visuals.add(vid)
    if block_sections != list(sections):
        r.error("content blocks must cover sections in declared order")
    if shown_visuals != set(visuals):
        r.error("visual manifest and displayed visual blocks differ")
    return r, ctx


class ReportParser(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    SPACE = {"p", "li", "div", "td", "th", "tr", "h1", "h2", "h3", "figure", "figcaption", "br"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.blocks, self.sections, self.anchors = [], [], [], []
        self.images, self.dependencies, self.css, self.scripts, self.visible = [], [], [], [], []
        self.titles, self.versions = [], []
        self.ids, self.tocs, self.covers, self.visual_order = [], [], [], []
        self.position = 0
        self.metas, self.visual_bindings, self.tags, self.body_visible = {}, [], [], []

    def active(self, key):
        return [f for f in self.stack if key in f]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.position += 1
        self.tags.append(tag)
        frame = {"tag": tag, "attrs": a}
        if a.get("data-visual-id"):
            self.visual_bindings.append(a)
        if tag == "meta" and a.get("name"):
            self.metas.setdefault(a["name"], []).append(a.get("content", ""))
        if a.get("id"):
            self.ids.append(a["id"])
        if "report-header" in a.get("class", "").split() or "data-report-cover" in a:
            cover = {"start": self.position, "end": None}
            self.covers.append(cover)
            frame["cover"] = cover
        if tag == "nav" and "data-report-toc" in a:
            toc = {"start": self.position, "mode": a.get("data-report-toc"), "links": [],
                   "inside_cover": bool(self.active("cover"))}
            self.tocs.append(toc)
            frame["toc"] = toc
        if tag == "h1":
            record = {"text": []}
            self.titles.append(record)
            frame["title"] = record
        if tag == "meta" and a.get("name") == "report-content-version":
            self.versions.append(a.get("content", ""))
        for attr, key, target in (("data-block-id", "block", self.blocks), ("data-section-id", "section", self.sections)):
            if attr in a:
                record = {"id": a[attr], "text": [], "position": self.position,
                          "targets": [f["attrs"]["id"] for f in self.stack if f["attrs"].get("id")] + [a.get("id")]}
                target.append(record)
                frame[key] = record
        if tag == "a":
            record = {"href": a.get("href", ""), "text": [], "blocks": [f["block"]["id"] for f in self.active("block")]}
            self.anchors.append(record)
            frame["anchor"] = record
            for toc_frame in self.active("toc"):
                toc_frame["toc"]["links"].append(record)
        if tag == "img":
            self.images.append(a)
        if tag in {"img", "svg"}:
            self.visual_order.append((tag, a.get("data-visual-id")))
        if tag in {"script", "link", "img", "source", "video", "audio", "iframe", "embed", "object", "image", "use"}:
            for key in ("src", "href", "xlink:href", "poster", "data"):
                value = a.get(key)
                if value and not value.startswith(("data:", "#")):
                    self.dependencies.append(f"{tag} {key}={value}")
        if a.get("srcset"):
            self.dependencies.append("srcset: use one explicit inline source")
        if a.get("style"):
            self.css.append(a["style"])
        if tag == "br":
            self.handle_data(" ")
        if tag not in self.VOID:
            self.stack.append(frame)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in self.SPACE:
            self.handle_data(" ")
        for pos in range(len(self.stack) - 1, -1, -1):
            if self.stack[pos]["tag"] == tag:
                if "cover" in self.stack[pos]:
                    self.stack[pos]["cover"]["end"] = self.position
                del self.stack[pos:]
                break

    def handle_data(self, data):
        tags = {f["tag"] for f in self.stack}
        if "style" in tags:
            self.css.append(data)
        if "script" in tags:
            self.scripts.append(data)
        if "style" in tags or "script" in tags:
            return
        self.visible.append(data)
        if "body" in tags:
            self.body_visible.append(data)
        # SVG title/labels belong to the visual snapshot, not editable block captions.
        for key in (() if "svg" in tags else ("block", "section", "anchor", "title")):
            for frame in self.active(key):
                frame[key]["text"].append(data)


def check_offline(parser, r, owner="HTML"):
    r.errors.extend(f"{owner} external runtime dependency: {item}" for item in parser.dependencies)
    css = "\n".join(parser.css)
    if re.search(r"@import\b", css, re.I):
        r.error(f"{owner} CSS @import is not offline")
    for value in re.findall(r"url\(\s*['\"]?([^)'\"\s]+)", css, re.I):
        if not value.startswith(("data:", "#")):
            r.error(f"{owner} CSS resource is not inline: {value}")
    script = "\n".join(parser.scripts)
    if re.search(r"\b(?:fetch|import)\s*\(\s*['\"](?:https?:)?//", script):
        r.error(f"{owner} remote script fetch/import is not offline")
    if re.search(r"\b(?:import|export)\b.*?\bfrom\s*['\"](?:https?:)?//", script):
        r.error(f"{owner} remote module is not offline")
    for value in re.findall(r"\b(?:fetch|import)\s*\(\s*['\"]([^'\"]+)['\"]", script):
        if not value.startswith(("data:", "#")):
            r.error(f"{owner} script resource is not inline: {value}")


def check_html_block(raw, visual, snapshot, policy, r):
    """Check the supplied HTML widget using limits read from the current document skill."""
    vid = visual["id"]
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        r.error(f"{vid}: HTML block must be UTF-8")
        return
    parser = ReportParser()
    parser.feed(text)
    if not re.search(r"<!doctype\s+html\s*>", text, re.I) or not {"html", "head", "body"}.issubset(set(parser.tags)):
        r.error(f"{vid}: HTML block needs a complete single-file HTML document")
    check_offline(parser, r, vid)
    constraints = policy.get("html_constraints", {})
    if not isinstance(constraints, dict):
        constraints = {}
    maximum = constraints.get("max_bytes")
    if number(maximum) and len(raw) > maximum:
        r.error(f"{vid}: HTML block exceeds the document skill byte limit")
    required_meta = constraints.get("required_meta", {})
    if isinstance(required_meta, dict):
        for name, value in required_meta.items():
            if parser.metas.get(name) != [value]:
                r.error(f"{vid}: HTML block metadata differs from document skill: {name}")
    expected_sources = set(array(visual.get("source_ids")))
    if not any(a.get("data-visual-id") == vid and
               a.get("data-content-sha256") == snapshot and
               set(a.get("data-source-ids", "").split()) == expected_sources
               for a in parser.visual_bindings):
        r.error(f"{vid}: HTML block visual/source/content binding differs")
    if re.search(r"\[(?:S|E|I)\d+\]", "".join(parser.visible)):
        r.error(f"{vid}: HTML block leaks internal ids in visible text")
    if len(parser.ids) != len(set(parser.ids)):
        r.error(f"{vid}: HTML block has duplicate ids")
    if not normalize("".join(parser.body_visible)):
        r.error(f"{vid}: HTML block needs static readable content")
    # Prevent merely wrapping a generated chart PNG in HTML to evade the document policy.
    if parser.images:
        r.error(f"{vid}: HTML data chart must not substitute a static chart image")
    for fragment in re.findall(r"<svg\b[^>]*>.*?</svg\s*>", text, re.I | re.S):
        check_svg(svg_bytes(fragment.encode("utf-8")), visual, snapshot, r)


def html_fingerprint(raw):
    """Ignore comments/formatting whitespace, retain tags, attributes, text, CSS and JS."""
    class Tokens(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.items, self.raw_text = [], None

        def handle_starttag(self, tag, attrs):
            self.items.append(("start", tag, sorted(attrs)))
            if tag in {"style", "script"}:
                self.raw_text = tag

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in ReportParser.VOID:
                self.handle_endtag(tag)

        def handle_endtag(self, tag):
            if tag not in ReportParser.VOID:
                self.items.append(("end", tag))
            if tag == self.raw_text:
                self.raw_text = None

        def handle_data(self, data):
            text = data.strip() if self.raw_text else normalize(data)
            if text:
                self.items.append(("data", text))

    parser = Tokens()
    parser.feed(raw.decode("utf-8-sig"))
    return hashlib.sha256(json.dumps(parser.items, ensure_ascii=False).encode("utf-8")).hexdigest()


def validate_feishu_visual_v4(vid, item, base, ctx, r):
    visual = ctx["visuals"][vid]
    entry = visual_asset(visual, "feishu_doc")
    presentation = entry.get("presentation")
    if item.get("presentation") != presentation:
        r.error(f"{vid}: Feishu actual presentation differs from the selected document skill representation")
    verification = item.get("verification")
    if presentation == "html5_block":
        if verification != "html_readback":
            r.wait(f"{vid}: actual HTML block content readback is required")
            return
        if not string(item.get("block_id")):
            r.wait(f"{vid}: HTML readback needs the actual block_id")
            return
        resource = item.get("html")
        if string(resource):
            raw = resource.encode("utf-8")
        elif string(item.get("downloaded_asset")):
            actual = local_asset(base, item["downloaded_asset"], vid, r)
            if actual is None:
                return
            raw = actual.read_bytes()
        else:
            r.wait(f"{vid}: read the HTML data/path from the actual document reference map")
            return
        check_html_block(raw, visual, visual.get("content_sha256"), ctx["report"]["feishu_policy"], r)
        canonical = local_asset(ctx["base"], entry.get("asset"), vid, r)
        if canonical:
            try:
                if html_fingerprint(raw) != html_fingerprint(canonical.read_bytes()):
                    r.error(f"{vid}: Feishu HTML content differs from canonical chart")
            except UnicodeError:
                r.error(f"{vid}: Feishu HTML readback is not UTF-8")
    elif presentation == "img":
        if verification == "content_readback":
            if not string(item.get("block_id")):
                r.wait(f"{vid}: image content readback needs the actual block_id")
        elif verification == "byte_match":
            asset = local_asset(base, item.get("downloaded_asset"), vid, r)
            if asset:
                check_image(asset.read_bytes(), entry.get("format"), vid, r)
                if digest(asset) != entry.get("sha256"):
                    r.error(f"Feishu asset hash differs for {vid}; inspect any platform re-encoding")
        elif verification == "visual_readback":
            r.warn(f"{vid}: actual image checked visually; no byte identity claim")
        else:
            r.wait(f"{vid}: actual image insertion needs content readback")
    else:
        r.error(f"{vid}: unsupported Feishu presentation")


def validate_html(path, ctx, r):
    try:
        html = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        r.error(f"HTML cannot be read: {exc}")
        return
    parser = ReportParser()
    parser.feed(html)
    if len(parser.ids) != len(set(parser.ids)):
        r.error("HTML has duplicate anchor/SVG ids")
    if len(parser.titles) != 1 or normalize("".join(parser.titles[0]["text"])) != normalize(ctx["report"]["title"]):
        r.error("HTML report title differs from canonical content")
    if parser.versions != [ctx["report"]["content_version"]]:
        r.error("HTML content version differs or is missing")
    check_offline(parser, r)
    if re.search(r"\[(?:S|E|I)\d+\]", "".join(parser.visible)):
        r.error("visible internal ids in HTML")
    expected = ctx["blocks"]
    if [b["id"] for b in parser.blocks] != list(expected):
        r.error("HTML block order/coverage differs from canonical content")
    for block in parser.blocks:
        if block["id"] in expected and normalize("".join(block["text"])) != normalize(expected[block["id"]]["text"]):
            r.error(f"HTML text differs for {block['id']}")
    if [s["id"] for s in parser.sections] != list(ctx["sections"]):
        r.error("HTML section order differs from canonical content")
    for sec in parser.sections:
        if sec["id"] in ctx["sections"] and normalize("".join(sec["text"])) != normalize(ctx["sections"][sec["id"]]["title"]):
            r.error(f"HTML section title differs for {sec['id']}")
    if ctx["report"].get("schema_version") in {3, 4}:
        if len(parser.tocs) != 1:
            r.error("HTML needs one report navigation")
        else:
            toc = parser.tocs[0]
            mode = ctx["report"].get("html_navigation")
            if toc["mode"] != {"top_sticky": "top-sticky",
                               "responsive_sidebar": "responsive-sidebar"}.get(mode):
                r.error("HTML navigation mode differs from report.html_navigation")
            valid_cover = len(parser.covers) == 1 and parser.covers[0]["end"] is not None
            if mode == "top_sticky":
                position = ctx["report"].get("html_navigation_position", "after_cover")
                precedes_sections = all(toc["start"] < s["position"] for s in parser.sections)
                outside_cover = not toc["inside_cover"]
                if position == "before_cover":
                    if (not valid_cover or not outside_cover or not precedes_sections or
                            toc["start"] >= parser.covers[0]["start"]):
                        r.error("HTML navigation must precede the cover, be outside the cover and precede the report sections")
                elif (not valid_cover or not outside_cover or not precedes_sections or
                      toc["start"] <= parser.covers[0]["end"]):
                    r.error("HTML navigation must follow the cover and precede the report sections")
            elif (not valid_cover or toc["inside_cover"] or
                  any(toc["start"] >= s["position"] for s in parser.sections)):
                r.error("HTML responsive navigation must be outside the cover and precede the report sections")
            links = toc["links"]
            if len(links) != len(parser.sections):
                r.error("HTML navigation must cover all report sections once")
            for link, sec in zip(links, parser.sections):
                target = link["href"][1:] if link["href"].startswith("#") else ""
                if not target or target not in sec["targets"] or target not in parser.ids:
                    r.error("HTML navigation does not point to the corresponding real section")
                if not normalize("".join(link["text"])):
                    r.error("HTML navigation has an empty label")

    anchors = {}
    for anchor in parser.anchors:
        label = normalize("".join(anchor["text"]))
        match = re.fullmatch(r"\[(\d+)\]", label)
        if not match:
            continue
        n = int(match[1])
        sid = ctx["source_numbers"].get(n)
        if not sid or anchor["href"] != ctx["sources"][sid]["url"]:
            r.error(f"HTML citation {label} maps to the wrong URL")
        for bid in anchor["blocks"]:
            anchors.setdefault(bid, set()).add(n)
    for bid, block in expected.items():
        nums = {ctx["sources"][s]["number"] for s in array(block.get("source_ids")) if s in ctx["sources"]}
        if anchors.get(bid, set()) != nums:
            r.error(f"HTML citations missing/extra in {bid}")

    for img in parser.images:
        if not string(img.get("alt")):
            r.error("HTML image missing readable alt")
        vid = img.get("data-visual-id")
        if vid not in ctx["visuals"]:
            r.error("HTML image missing canonical visual binding")
            continue
        visual = ctx["visuals"][vid]
        asset = visual_asset(visual, "standalone_html")
        if asset.get("format") not in IMAGE_MIMES:
            r.error(f"{vid}: HTML representation must be inline SVG")
        if img.get("data-source-id") not in array(visual.get("source_ids")):
            r.error(f"{vid}: HTML image source binding differs")
        src = img.get("src", "")
        try:
            prefix, payload = src.split(",", 1)
            fmt = asset.get("format")
            if prefix != f"data:{IMAGE_MIMES.get(fmt)};base64":
                raise ValueError("expected the selected inline image MIME type")
            raw = base64.b64decode(payload, validate=True)
            check_image(raw, fmt, vid, r)
            if hashlib.sha256(raw).hexdigest() != asset.get("sha256"):
                r.error(f"{vid}: HTML visual is not the canonical asset")
        except (ValueError, TypeError):
            r.error(f"{vid}: invalid inline image")
    for fragment in re.findall(r"<svg\b[^>]*>.*?</svg\s*>", html, re.I | re.S):
        try:
            root = ET.fromstring(fragment)
        except ET.ParseError:
            r.error("HTML contains malformed inline SVG")
            continue
        vid = root.get("data-visual-id")
        if vid not in ctx["visuals"]:
            r.error("HTML SVG missing canonical visual binding")
            continue
        visual = ctx["visuals"][vid]
        asset = visual_asset(visual, "standalone_html")
        if asset.get("format") != "svg":
            r.error(f"{vid}: HTML SVG is not the selected representation")
        check_svg(svg_bytes(fragment.encode("utf-8")), visual, visual.get("content_sha256"), r)
        if hashlib.sha256(svg_bytes(fragment.encode("utf-8"))).hexdigest() != asset.get("sha256"):
            r.error(f"{vid}: HTML SVG asset hash mismatch")
    expected_visuals = [b["visual_id"] for b in expected.values() if b.get("kind") == "visual"]
    if [vid for _, vid in parser.visual_order] != expected_visuals:
        r.error("HTML visual order/coverage differs")


def validate_feishu(readback, base, ctx, r):
    if not isinstance(readback, dict):
        r.error("Feishu readback must be an object")
        return
    for key in ("title", "content_version"):
        if normalize(readback.get(key, "")) != normalize(ctx["report"].get(key, "")):
            r.error(f"Feishu {key} differs")
    titles = [s["title"] for s in ctx["sections"].values()]
    if [normalize(v) for v in array(readback.get("section_titles"))] != [normalize(v) for v in titles]:
        r.error("Feishu section order/titles differ")
    actual = index(readback.get("blocks"), "feishu.blocks", r)
    if list(actual) != list(ctx["blocks"]):
        r.error("Feishu block order/coverage differs")
    for bid, block in actual.items():
        if bid not in ctx["blocks"]:
            continue
        expected = ctx["blocks"][bid]
        if normalize(block.get("text", "")) != normalize(expected["text"]):
            r.error(f"Feishu text differs for {bid}")
        citations = set()
        for c in array(block.get("citations")):
            if not isinstance(c, dict) or not isinstance(c.get("number"), int) or not string(c.get("url")):
                r.error(f"Feishu invalid citation in {bid}")
                continue
            citations.add((c["number"], c["url"]))
        expected_cites = {(ctx["sources"][s]["number"], ctx["sources"][s]["url"])
                          for s in array(expected.get("source_ids")) if s in ctx["sources"]}
        if citations != expected_cites:
            r.error(f"Feishu citation links differ in {bid}")
    actual_visuals = index(readback.get("visuals", []), "feishu.visuals", r)
    if set(actual_visuals) != set(ctx["visuals"]):
        r.error("Feishu visual coverage differs")
    for vid, item in actual_visuals.items():
        if vid not in ctx["visuals"]:
            continue
        if item.get("present") is not True:
            r.error(f"Feishu visual {vid} is missing")
        if ctx["report"].get("schema_version") == 4:
            validate_feishu_visual_v4(vid, item, base, ctx, r)
            continue
        verification = item.get("verification")
        if verification == "content_readback":
            if not string(item.get("block_id")):
                r.wait(f"{vid}: content readback needs the actual image block_id to confirm insertion")
        elif verification == "byte_match":
            asset = local_asset(base, item.get("downloaded_asset"), vid, r)
            if asset and digest(asset) != visual_asset(ctx["visuals"][vid], "feishu_doc").get("sha256"):
                r.error(f"Feishu asset hash differs for {vid}; inspect any platform re-encoding")
        elif verification == "visual_readback":
            r.warn(f"{vid}: image checked visually in Feishu; no byte identity claim")
        else:
            r.wait(f"{vid}: actual Feishu image insertion needs confirmation through content readback")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--feishu-readback", type=Path)
    args = parser.parse_args()
    try:
        r, ctx = validate_data(load_json(args.data), args.data.resolve().parent)
        if not r.errors:
            formats = ctx["report"]["delivery_formats"]
            if args.report:
                validate_html(args.report, ctx, r)
            elif "standalone_html" in formats:
                r.wait("requested HTML has not been checked")
            if args.feishu_readback:
                validate_feishu(load_json(args.feishu_readback), args.feishu_readback.resolve().parent, ctx, r)
            elif "feishu_doc" in formats:
                r.wait("requested Feishu document has no actual readback")
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}")
        return 1
    for label, messages in (("ERROR", r.errors), ("WARNING", r.warnings), ("PENDING", r.pending)):
        for message in messages:
            print(f"{label}: {message}")
    print("Checks cover content/data structure and consistency; source support is assessed during research.")
    if r.errors:
        print(f"FAILED: {len(r.errors)} error(s)")
        return 1
    if r.pending:
        print(f"INCOMPLETE: {len(r.pending)} check(s) pending")
        return 2
    print(f"STRUCTURE PASS: {len(r.warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
