#!/usr/bin/env python3
"""Offline regression tests. All data and Feishu readbacks here are synthetic."""
import base64
import copy
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from validate_report import ReportParser, Result, validate_data, validate_feishu, validate_html, visual_snapshot

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l9sAAAAASUVORK5CYII=")


def fixture(base):
    (base / "chart.png").write_bytes(PNG)
    sources = [{"id": "S01", "number": 1, "title": "Synthetic source", "publisher": "Fixture",
                "date": "2026-10-30", "accessed_at": "2026-10-30", "url": "https://example.com/evidence",
                "status": "synthetic", "access_status": "opened"}]
    evidence = [{"id": f"E{i}", "type": "data", "object_id": f"O{i}", "level": "brand",
                 "label": f"Brand {i}", "metric": "Synthetic share", "unit": "%", "value": value,
                 "period": "2026-10", "scope": "Synthetic common scope", "status": "synthetic",
                 "source_ids": ["S01"]} for i, value in [(1, 40), (2, 60)]]
    return {
        "report": {"schema_version": 2, "title": "Synthetic comparison", "level": "brand",
                   "region": "Test", "window": "2026-10", "research_depth": "professional",
                   "response_depth": "decision_support", "format_confirmed": True,
                   "format_basis": "User selected both", "delivery_formats": ["standalone_html", "feishu_doc"],
                   "content_version": "fixture.a"},
        "queries": [{"id": "Q01", "ask": "Compare", "required": True, "answer_ids": ["I01"]}],
        "objects": [{"id": f"O{i}", "name": f"Brand {i}", "level": "brand", "region": "Test",
                     "role": "competitor", "identity_status": "verified", "source_ids": ["S01"]} for i in [1, 2]],
        "sources": sources, "evidence": evidence,
        "coverage": [{"id": f"C{i}", "object_id": f"O{i}", "dimension": "Content",
                      "importance": "critical", "status": "covered", "evidence_ids": [f"E{i}"]} for i in [1, 2]],
        "insights": [{"id": "I01", "query_ids": ["Q01"], "headline": "Fixture difference",
                      "facts": "Observed in synthetic data", "mechanism": "Synthetic mechanism",
                      "marketing_lens": ["content"], "competitive_impact": "Test impact",
                      "evidence_ids": ["E1", "E2"], "source_ids": ["S01"], "claim_type": "inference"}],
        "visuals": [{"id": "V01", "kind": "bar", "question": "Synthetic difference",
                     "insight_ids": ["I01"], "evidence_ids": ["E1", "E2"], "source_ids": ["S01"],
                     "asset": "chart.png", "sha256": hashlib.sha256(PNG).hexdigest(),
                     "alt": "Synthetic fixture image", "caption": "Fixture only", "date": "2026-10-30",
                     "comparison": True,
                     "points": [{"label": "A", "evidence_id": "E1"}, {"label": "B", "evidence_id": "E2"}]}],
        "output": {"summary_ids": ["I01"],
                   "sections": [{"id": "SEC01", "title": "Findings", "query_ids": ["Q01"], "insight_ids": ["I01"]}],
                   "blocks": [{"id": "B01", "section_id": "SEC01", "kind": "paragraph",
                               "text": "Synthetic difference: 40 versus 60. [1]", "source_ids": ["S01"]},
                              {"id": "B02", "section_id": "SEC01", "kind": "visual", "visual_id": "V01",
                               "text": "Fixture image, not real research. [1]", "source_ids": ["S01"]}]}}


def render_fixture(data):
    cite = '<a href="https://example.com/evidence">[1]</a>'
    image = '<img data-visual-id="V01" data-source-id="S01" alt="Fixture" src="data:image/png;base64,' + base64.b64encode(PNG).decode() + '">'
    parts = ['<!doctype html><html><head><meta charset="utf-8"><meta name="report-content-version" content="fixture.a"></head><body>',
             '<h1>' + html.escape(data["report"]["title"]) + '</h1>',
             '<h2 data-section-id="SEC01">Findings</h2>']
    for block in data["output"]["blocks"]:
        text = html.escape(block["text"]).replace("[1]", cite)
        parts.append(f'<div data-block-id="{block["id"]}">' + (image if block["kind"] == "visual" else "") + text + "</div>")
    return "".join(parts) + "</body></html>"


def fake_readback(data):
    # Explicitly a fixture, never an actual Feishu readback.
    return {"title": data["report"]["title"], "content_version": data["report"]["content_version"],
            "section_titles": [s["title"] for s in data["output"]["sections"]],
            "blocks": [{"id": b["id"], "text": b["text"],
                        "citations": [{"number": 1, "url": "https://example.com/evidence"}]}
                       for b in data["output"]["blocks"]],
            "visuals": [{"id": "V01", "present": True, "verification": "byte_match", "downloaded_asset": "chart.png"}]}


def svg_fixture(base, both=False):
    data = fixture(base)
    data["report"].update(schema_version=3, html_navigation="top_sticky",
                          delivery_formats=["standalone_html", "feishu_doc"] if both else ["standalone_html"])
    visual = data["visuals"][0]
    visual.pop("asset")
    visual.pop("sha256")
    visual["render_spec"] = {"title": "Synthetic difference",
                             "object_colors": {"O1": "#31594b", "O2": "#ad6948"},
                             "semantic_colors": {"risk": "#9b4935"}, "annotations": ["Fixture only"]}
    evidence = {e["id"]: e for e in data["evidence"]}
    snapshot = visual_snapshot(visual, evidence, data["report"])
    visual["content_sha256"] = snapshot
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 160" role="img" '
           f'aria-labelledby="V01-title V01-desc" data-visual-id="V01" data-source-ids="S01" '
           f'data-content-sha256="{snapshot}"><title id="V01-title">Synthetic difference</title>'
           '<desc id="V01-desc">Fixture only: A 40%, B 60%.</desc>'
           '<rect x="100" y="30" width="160" height="30" fill="#31594b"/>'
           '<rect x="100" y="80" width="240" height="30" fill="#ad6948"/>'
           '<text x="10" y="50" font-size="16">A 40%</text>'
           '<text x="10" y="100" font-size="16">B 60%</text></svg>')
    (base / "chart.svg").write_text(svg, encoding="utf-8")
    visual["assets"] = {"standalone_html": {"asset": "chart.svg", "format": "svg",
        "sha256": hashlib.sha256(svg.encode()).hexdigest(), "content_sha256": snapshot}}
    if both:
        visual["assets"]["feishu_doc"] = {"asset": "chart.png", "format": "png",
            "sha256": hashlib.sha256(PNG).hexdigest(), "content_sha256": snapshot}
    else:
        (base / "chart.png").unlink()
    return data, svg


def render_svg_fixture(data, svg):
    text = render_fixture(data)
    start, end = text.index("<img "), text.index(">", text.index("<img ")) + 1
    text = text[:start] + svg + text[end:]
    text = text.replace("<h1>", '<header class="report-header"><h1>').replace("</h1>", "</h1></header>")
    text = text.replace('<h2 data-section-id="SEC01">', '<nav data-report-toc="top-sticky" aria-label="报告目录">'
                        '<a href="#findings">Findings</a></nav><h2 id="findings" data-section-id="SEC01">')
    return text


def render_responsive_fixture(data, svg):
    text = render_svg_fixture(data, svg)
    old_nav = '<nav data-report-toc="top-sticky" aria-label="报告目录"><a href="#findings">Findings</a></nav>'
    nav = old_nav.replace("top-sticky", "responsive-sidebar")
    text = text.replace(old_nav, "")
    return text.replace('<header class="report-header">', nav + '<header class="report-header">')


class SvgContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data, self.svg = svg_fixture(self.base)

    def result(self, text=None):
        r, ctx = validate_data(self.data, self.base)
        if text is not None and not r.errors:
            path = self.base / "report.html"
            path.write_text(text, encoding="utf-8")
            validate_html(path, ctx, r)
        return r

    def test_html_svg_without_png_passes(self):
        self.assertFalse((self.base / "chart.png").exists())
        r = self.result(render_svg_fixture(self.data, self.svg))
        self.assertFalse(r.errors, r.errors)

    def test_dual_representations_have_separate_byte_hashes(self):
        self.data, self.svg = svg_fixture(self.base, both=True)
        r, ctx = validate_data(self.data, self.base)
        validate_feishu(fake_readback(self.data), self.base, ctx, r)
        self.assertFalse(r.errors, r.errors)
        assets = self.data["visuals"][0]["assets"]
        self.assertNotEqual(assets["standalone_html"]["sha256"], assets["feishu_doc"]["sha256"])

    def test_feishu_checks_png_hash_not_svg_hash(self):
        self.data, self.svg = svg_fixture(self.base, both=True)
        r, ctx = validate_data(self.data, self.base)
        (self.base / "download.png").write_bytes(PNG + b"wrong")
        doc = fake_readback(self.data)
        doc["visuals"][0]["downloaded_asset"] = "download.png"
        validate_feishu(doc, self.base, ctx, r)
        self.assertTrue(any("Feishu asset hash differs" in e for e in r.errors))

    def test_case_png_remains_valid_in_v3(self):
        self.data, self.svg = svg_fixture(self.base, both=True)
        self.data["report"]["delivery_formats"] = ["standalone_html"]
        visual = self.data["visuals"][0]
        visual.update(kind="case", qualitative_rule="Synthetic case only")
        visual["points"] = []
        snapshot = visual_snapshot(visual, {e["id"]: e for e in self.data["evidence"]}, self.data["report"])
        visual["content_sha256"] = snapshot
        visual["assets"] = {"standalone_html": dict(visual["assets"]["feishu_doc"], content_sha256=snapshot)}
        self.assertFalse(self.result().errors)

    def test_snapshot_changes_with_labels_annotations_and_version(self):
        original = visual_snapshot(self.data["visuals"][0], {e["id"]: e for e in self.data["evidence"]}, self.data["report"])
        for field in ["label", "annotations", "version"]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                if field == "label":
                    data["visuals"][0]["points"][0]["label"] = "Changed"
                elif field == "annotations":
                    data["visuals"][0]["render_spec"]["annotations"] = ["Changed"]
                else:
                    data["report"]["content_version"] = "changed.b"
                updated = visual_snapshot(data["visuals"][0], {e["id"]: e for e in data["evidence"]}, data["report"])
                self.assertNotEqual(original, updated)

    def test_feishu_only_does_not_require_svg(self):
        self.data, self.svg = svg_fixture(self.base, both=True)
        self.data["report"]["delivery_formats"] = ["feishu_doc"]
        del self.data["visuals"][0]["assets"]["standalone_html"]
        (self.base / "chart.svg").unlink()
        self.assertFalse(self.result().errors)

    def test_missing_feishu_png_rejected(self):
        self.data["report"]["delivery_formats"].append("feishu_doc")
        self.assertTrue(any("missing asset path" in e for e in self.result().errors))

    def test_snapshot_changes_with_evidence(self):
        self.data["evidence"][0]["value"] = 42
        self.assertTrue(any("content snapshot hash mismatch" in e for e in self.result().errors))

    def test_representation_snapshot_drift(self):
        self.data["visuals"][0]["assets"]["standalone_html"]["content_sha256"] = "wrong"
        self.assertTrue(any("representation content snapshot" in e for e in self.result().errors))

    def test_inline_svg_tampering(self):
        text = render_svg_fixture(self.data, self.svg.replace("A 40%", "A 99%"))
        self.assertTrue(any("SVG asset hash mismatch" in e for e in self.result(text).errors))

    def change_svg(self, svg):
        (self.base / "chart.svg").write_text(svg, encoding="utf-8")
        self.data["visuals"][0]["assets"]["standalone_html"]["sha256"] = hashlib.sha256(svg.encode()).hexdigest()

    def test_malformed_svg(self):
        self.change_svg(self.svg.replace("</svg>", ""))
        self.assertTrue(any("invalid SVG" in e for e in self.result().errors))

    def test_svg_remote_dependency_and_script_rejected(self):
        for element in ['<image href="https://example.com/remote.png"/>',
                        '<script>alert(1)</script>', '<rect onclick="alert(1)"/>',
                        '<style>.bar{fill:url(https://example.com/color)}</style>']:
            with self.subTest(element=element):
                self.change_svg(self.svg.replace("</svg>", element + "</svg>"))
                self.assertTrue(self.result().errors)

    def test_accessibility_and_live_text_required(self):
        for replacement in [self.svg.replace('role="img"', ''),
                            self.svg.replace('<desc id="V01-desc">', '<desc>'),
                            self.svg.replace('<text', '<path').replace('</text>', '</path>')]:
            with self.subTest(svg=replacement):
                self.change_svg(replacement)
                self.assertTrue(self.result().errors)

    def test_svg_wrong_evidence_binding(self):
        self.change_svg(self.svg.replace('data-source-ids="S01"', 'data-source-ids="S99"'))
        self.assertTrue(any("source binding" in e for e in self.result().errors))

    def test_navigation_bad_target_or_duplicate_id(self):
        original = render_svg_fixture(self.data, self.svg)
        for text in [original.replace('href="#findings"', 'href="#missing"'),
                     original.replace('<body>', '<body><div id="findings"></div>'),
                     original.replace('<a href="#findings">Findings</a>', '')]:
            with self.subTest(text=text):
                self.assertTrue(self.result(text).errors)

    def test_navigation_before_cover_rejected(self):
        text = render_svg_fixture(self.data, self.svg)
        nav = '<nav data-report-toc="top-sticky" aria-label="报告目录"><a href="#findings">Findings</a></nav>'
        text = text.replace(nav, "").replace("<body>", "<body>" + nav)
        self.assertTrue(any("follow the cover" in e for e in self.result(text).errors))

    def test_object_color_drift_across_charts(self):
        second = copy.deepcopy(self.data["visuals"][0])
        second.update(id="V02")
        second["render_spec"]["object_colors"]["O1"] = "#000000"
        self.data["visuals"].append(second)
        self.assertTrue(any("color changes across" in e for e in self.result().errors))

    def test_native_table_needs_no_visual_asset(self):
        self.data["visuals"] = []
        self.data["output"]["blocks"][1].update(kind="table")
        self.data["output"]["blocks"][1].pop("visual_id")
        self.assertFalse(self.result().errors)

    def test_offline_optional_script_with_static_svg(self):
        text = render_svg_fixture(self.data, self.svg).replace("</body>", '<script>document.title=document.title;</script></body>')
        self.assertFalse(self.result(text).errors)

    def test_cli_svg_single_format_passes(self):
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        report = self.base / "report.html"
        report.write_text(render_svg_fixture(self.data, self.svg), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path), "--report", str(report)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


def feishu_html_fixture(base, both=False):
    data, svg = svg_fixture(base)
    data["report"].update(schema_version=4,
                          delivery_formats=["standalone_html", "feishu_doc"] if both else ["feishu_doc"],
                          feishu_policy={
        "skill": "Synthetic document-skill fixture",
        "basis": "Synthetic contract: data charts use HTML blocks, original evidence uses images",
        "chart_presentations": ["html5_block"],
        "image_formats": ["png", "jpeg", "webp", "gif"],
        "html_constraints": {"max_bytes": 15000, "reference_width_px": 760,
                             "required_meta": {"use-iframe": "true", "html-box-height-mode": "auto"}}
    })
    widget = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
              '<meta name="viewport" content="width=device-width,initial-scale=1">'
              '<meta name="use-iframe" content="true"><meta name="html-box-height-mode" content="auto">'
              '<meta name="description" content="Synthetic chart">'
              '<title>Synthetic chart</title><style>body{margin:0}.chart{width:100%;max-width:100%;'
              'box-sizing:border-box}svg{width:100%;height:auto}</style></head>'
              '<body><div class="chart">' + svg + '</div></body></html>')
    (base / "chart.html").write_text(widget, encoding="utf-8")
    visual = data["visuals"][0]
    visual["assets"]["feishu_doc"] = {"presentation": "html5_block", "format": "html",
        "asset": "chart.html", "sha256": hashlib.sha256(widget.encode()).hexdigest(),
        "content_sha256": visual["content_sha256"]}
    if not both:
        del visual["assets"]["standalone_html"]
    return data, svg, widget


def fake_html_readback(data, widget):
    # Synthetic record only. Real runs must fetch the actual document resources.
    doc = fake_readback(data)
    doc["visuals"][0] = {"id": "V01", "present": True, "presentation": "html5_block",
                         "verification": "html_readback", "block_id": "fixture-html-block", "html": widget}
    return doc


class FeishuPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data, self.svg, self.widget = feishu_html_fixture(self.base)

    def check(self):
        return validate_data(self.data, self.base)

    def readback_result(self, doc=None, readback_base=None):
        r, ctx = self.check()
        self.assertFalse(r.errors, r.errors)
        validate_feishu(fake_html_readback(self.data, self.widget) if doc is None else doc,
                        readback_base or self.base, ctx, r)
        return r

    def change_widget(self, text):
        (self.base / "chart.html").write_text(text, encoding="utf-8")
        self.data["visuals"][0]["assets"]["feishu_doc"]["sha256"] = hashlib.sha256(text.encode()).hexdigest()

    def test_feishu_html_no_png_passes(self):
        self.assertFalse((self.base / "chart.png").exists())
        r = self.readback_result()
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(r.pending, r.pending)

    def test_both_formats_share_data_without_matching_asset_bytes(self):
        self.data, self.svg, self.widget = feishu_html_fixture(self.base, both=True)
        r, ctx = self.check()
        report = self.base / "report.html"
        report.write_text(render_svg_fixture(self.data, self.svg), encoding="utf-8")
        validate_html(report, ctx, r)
        validate_feishu(fake_html_readback(self.data, self.widget), self.base, ctx, r)
        self.assertFalse(r.errors, r.errors)
        assets = self.data["visuals"][0]["assets"]
        self.assertNotEqual(assets["feishu_doc"]["sha256"], assets["standalone_html"]["sha256"])
        self.assertEqual(assets["feishu_doc"]["content_sha256"], assets["standalone_html"]["content_sha256"])

    def test_current_document_policy_required(self):
        del self.data["report"]["feishu_policy"]
        self.assertTrue(any("feishu_policy" in e for e in self.check()[0].errors))

    def test_png_chart_rejected_by_html_only_policy(self):
        (self.base / "chart.png").write_bytes(PNG)
        entry = self.data["visuals"][0]["assets"]["feishu_doc"]
        entry.update(presentation="img", format="png", asset="chart.png", sha256=hashlib.sha256(PNG).hexdigest())
        self.assertTrue(any("violates the current document skill" in e for e in self.check()[0].errors))

    def test_image_chart_allowed_only_when_current_policy_allows_it(self):
        (self.base / "chart.png").write_bytes(PNG)
        self.data["report"]["feishu_policy"]["chart_presentations"] = ["img"]
        entry = self.data["visuals"][0]["assets"]["feishu_doc"]
        entry.update(presentation="img", format="png", asset="chart.png", sha256=hashlib.sha256(PNG).hexdigest())
        doc = fake_readback(self.data)
        doc["visuals"][0].update(presentation="img")
        r = self.readback_result(doc)
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(r.pending)

    def test_wrapping_png_in_html_does_not_satisfy_chart_policy(self):
        text = self.widget.replace(self.svg, '<img alt="chart" src="data:image/png;base64,' +
                                   base64.b64encode(PNG).decode() + '">')
        self.change_widget(text)
        self.assertTrue(any("static chart image" in e for e in self.check()[0].errors))

    def test_policy_limits_come_from_fixture_not_fixed_platform_values(self):
        limits = self.data["report"]["feishu_policy"]["html_constraints"]
        limits["max_bytes"] = len(self.widget.encode()) - 1
        self.assertTrue(any("byte limit" in e for e in self.check()[0].errors))
        limits["max_bytes"] = len(self.widget.encode())
        self.assertFalse(self.check()[0].errors)
        del limits["max_bytes"]
        self.assertFalse(self.check()[0].errors)

    def test_policy_meta_values_are_checked(self):
        self.data["report"]["feishu_policy"]["html_constraints"]["required_meta"]["html-box-height-mode"] = "viewport"
        self.assertTrue(any("metadata differs" in e for e in self.check()[0].errors))

    def test_remote_resource_in_html_block_rejected(self):
        self.change_widget(self.widget.replace("</head>", '<script src="https://example.com/chart.js"></script></head>'))
        self.assertTrue(any("external runtime" in e for e in self.check()[0].errors))

    def test_html_block_needs_complete_document_and_content_binding(self):
        self.change_widget(self.svg)
        self.assertTrue(any("complete single-file" in e for e in self.check()[0].errors))
        self.change_widget(self.widget.replace('data-source-ids="S01"', 'data-source-ids="S99"'))
        self.assertTrue(any("binding differs" in e for e in self.check()[0].errors))

    def test_native_html_chart_not_forced_to_svg(self):
        visual = self.data["visuals"][0]
        native = ('<div data-visual-id="V01" data-source-ids="S01" data-content-sha256="' +
                  visual["content_sha256"] + '"><h2>Synthetic difference</h2>'
                  '<div style="width:40%;background:#31594b">A 40%</div>'
                  '<div style="width:60%;background:#ad6948">B 60%</div></div>')
        text = self.widget.replace(self.svg, native)
        self.change_widget(text)
        doc = fake_html_readback(self.data, text)
        self.assertFalse(self.readback_result(doc).errors)

    def test_script_only_block_without_static_content_rejected(self):
        visual = self.data["visuals"][0]
        text = ('<!doctype html><html><head><meta name="use-iframe" content="true">'
                '<meta name="html-box-height-mode" content="auto"></head><body>'
                '<div data-visual-id="V01" data-source-ids="S01" data-content-sha256="' +
                visual["content_sha256"] + '"></div><script>document.body.innerHTML="chart";</script></body></html>')
        self.change_widget(text)
        self.assertTrue(any("static readable content" in e for e in self.check()[0].errors))

    def test_head_title_cannot_substitute_static_body_content(self):
        visual = self.data["visuals"][0]
        blank = '<div data-visual-id="V01" data-source-ids="S01" data-content-sha256="' + visual["content_sha256"] + '"></div>'
        self.change_widget(self.widget.replace(self.svg, blank))
        self.assertTrue(any("static readable content" in e for e in self.check()[0].errors))

    def test_relative_runtime_fetch_is_not_single_file_offline(self):
        self.change_widget(self.widget.replace("</body>", '<script>fetch("./data.json");</script></body>'))
        self.assertTrue(any("script resource is not inline" in e for e in self.check()[0].errors))

    def test_malformed_document_policy_is_reported_without_exception(self):
        for field in ("chart_presentations", "image_formats"):
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                data["report"]["feishu_policy"][field] = [{}]
                r, _ = validate_data(data, self.base)
                self.assertTrue(r.errors)

    def test_widget_asset_hash_tampering_rejected(self):
        (self.base / "chart.html").write_text(self.widget + "<!--changed-->", encoding="utf-8")
        self.assertTrue(any("asset hash mismatch" in e for e in self.check()[0].errors))

    def test_actual_html_text_drift_rejected(self):
        doc = fake_html_readback(self.data, self.widget.replace("A 40%", "A 99%"))
        self.assertTrue(any("HTML content differs" in e for e in self.readback_result(doc).errors))

    def test_actual_html_readback_accepts_formatting_changes(self):
        actual = self.widget.replace("><", ">\n<").replace("<body>", "<body><!--platform comment-->")
        r = self.readback_result(fake_html_readback(self.data, actual))
        self.assertFalse(r.errors, r.errors)

    def test_html_placeholder_or_block_id_only_is_pending(self):
        doc = fake_html_readback(self.data, self.widget)
        del doc["visuals"][0]["html"]
        doc["visuals"][0]["data_ref"] = "html5_1"
        self.assertTrue(any("reference map" in p for p in self.readback_result(doc).pending))

    def test_html_readback_requires_actual_block_id(self):
        doc = fake_html_readback(self.data, self.widget)
        del doc["visuals"][0]["block_id"]
        self.assertTrue(any("actual block_id" in p for p in self.readback_result(doc).pending))

    def test_image_readback_does_not_verify_html_chart(self):
        doc = fake_html_readback(self.data, self.widget)
        doc["visuals"][0]["verification"] = "content_readback"
        self.assertTrue(any("HTML block content" in p for p in self.readback_result(doc).pending))

    def test_actual_presentation_must_match(self):
        doc = fake_html_readback(self.data, self.widget)
        doc["visuals"][0]["presentation"] = "img"
        self.assertTrue(any("actual presentation differs" in e for e in self.readback_result(doc).errors))

    def test_missing_html_block_fails(self):
        doc = fake_html_readback(self.data, self.widget)
        doc["visuals"][0]["present"] = False
        self.assertTrue(any("is missing" in e for e in self.readback_result(doc).errors))

    def test_actual_resource_path_resolves_relative_to_readback_file(self):
        directory = self.base / "readback"
        directory.mkdir()
        (directory / "actual.html").write_text(self.widget, encoding="utf-8")
        doc = fake_html_readback(self.data, self.widget)
        del doc["visuals"][0]["html"]
        doc["visuals"][0]["downloaded_asset"] = "actual.html"
        self.assertFalse(self.readback_result(doc, directory).errors)
        doc["visuals"][0]["downloaded_asset"] = "../chart.html"
        self.assertTrue(any("escapes" in e for e in self.readback_result(doc, directory).errors))

    def case_fixture(self, fmt="jpeg", raw=b"\xff\xd8\xff\xe0SyntheticJPEG"):
        visual = self.data["visuals"][0]
        visual.update(kind="case", points=[], qualitative_rule="Observed product-page evidence",
                      case={"object_id": "O1", "observed_at": "2026-11-03",
                            "observation": "Synthetic product screenshot, original context retained",
                            "source_ids": ["S01"], "limitations": "Appearance evidence only; no sales claim"})
        snapshot = visual_snapshot(visual, {e["id"]: e for e in self.data["evidence"]}, self.data["report"])
        visual["content_sha256"] = snapshot
        path = "evidence." + fmt
        (self.base / path).write_bytes(raw)
        entry = {"presentation": "img", "format": fmt, "asset": path,
                 "sha256": hashlib.sha256(raw).hexdigest(), "content_sha256": snapshot}
        visual["assets"] = {"feishu_doc": entry}
        return path

    def test_original_jpeg_evidence_image_retained(self):
        self.case_fixture()
        doc = fake_readback(self.data)
        doc["visuals"][0] = {"id": "V01", "present": True, "presentation": "img",
                             "verification": "content_readback", "block_id": "actual-evidence-image"}
        r = self.readback_result(doc)
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(r.pending)
        self.assertFalse((self.base / "chart.png").exists())

    def test_original_evidence_respects_current_image_formats(self):
        self.case_fixture()
        self.data["report"]["feishu_policy"]["image_formats"] = ["png"]
        self.assertTrue(any("allowed image block/format" in e for e in self.check()[0].errors))

    def test_evidence_case_cannot_omit_observation_source_or_limitations(self):
        self.case_fixture()
        for key in ("observed_at", "observation", "source_ids", "limitations"):
            with self.subTest(key=key):
                data = copy.deepcopy(self.data)
                del data["visuals"][0]["case"][key]
                r, _ = validate_data(data, self.base)
                self.assertTrue(r.errors)

    def test_original_evidence_image_signature_checked(self):
        self.case_fixture(raw=PNG)
        self.assertTrue(any("invalid jpeg image signature" in e for e in self.check()[0].errors))

    def test_original_png_webp_and_gif_signature_adapters(self):
        for fmt, raw in [("png", PNG), ("webp", b"RIFF\x04\x00\x00\x00WEBP"),
                         ("gif", b"GIF89aSynthetic")]:
            with self.subTest(fmt=fmt):
                self.case_fixture(fmt, raw)
                self.assertFalse(self.check()[0].errors)

    def test_original_evidence_byte_readback_checks_selected_asset(self):
        path = self.case_fixture()
        doc = fake_readback(self.data)
        doc["visuals"][0].update(presentation="img", downloaded_asset=path)
        r = self.readback_result(doc)
        self.assertFalse(r.errors, r.errors)
        (self.base / "wrong.jpeg").write_bytes(b"\xff\xd8\xffWrongJPEG")
        doc["visuals"][0]["downloaded_asset"] = "wrong.jpeg"
        self.assertTrue(any("asset hash differs" in e for e in self.readback_result(doc).errors))

    def test_original_jpeg_in_standalone_html_uses_correct_mime(self):
        raw = b"\xff\xd8\xff\xe0SyntheticJPEG"
        self.case_fixture(raw=raw)
        self.data["report"]["delivery_formats"] = ["standalone_html", "feishu_doc"]
        visual = self.data["visuals"][0]
        visual["assets"]["standalone_html"] = copy.deepcopy(visual["assets"]["feishu_doc"])
        text = render_svg_fixture(self.data, self.svg)
        image = '<img data-visual-id="V01" data-source-id="S01" alt="Evidence" src="data:image/jpeg;base64,' + base64.b64encode(raw).decode() + '">'
        text = text.replace(self.svg, image)
        r, ctx = self.check()
        self.assertFalse(r.errors, r.errors)
        report = self.base / "report.html"
        report.write_text(text, encoding="utf-8")
        validate_html(report, ctx, r)
        self.assertFalse(r.errors, r.errors)

    def test_html_only_v4_needs_no_feishu_policy(self):
        self.data, self.svg = svg_fixture(self.base)
        self.data["report"]["schema_version"] = 4
        self.assertNotIn("feishu_policy", self.data["report"])
        self.assertFalse(self.check()[0].errors)

    def test_cli_v4_html_block_and_actual_readback_pass(self):
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        doc = self.base / "feishu-readback.json"
        doc.write_text(json.dumps(fake_html_readback(self.data, self.widget)), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path), "--feishu-readback", str(doc)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_cli_v4_missing_actual_readback_is_pending(self):
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)


class ResponsiveNavigationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data, self.svg = svg_fixture(self.base)
        self.data["report"].update(schema_version=4, html_navigation="responsive_sidebar")

    def result(self, text=None):
        r, ctx = validate_data(self.data, self.base)
        if text is not None and not r.errors:
            path = self.base / "report.html"
            path.write_text(text, encoding="utf-8")
            validate_html(path, ctx, r)
        return r

    def test_sidebar_before_cover_passes(self):
        r = self.result(render_responsive_fixture(self.data, self.svg))
        self.assertFalse(r.errors, r.errors)

    def test_summary_section_inside_cover_passes(self):
        text = render_responsive_fixture(self.data, self.svg).replace("</h1></header>", "</h1>")
        text = text.replace("</body>", "</header></body>")
        r = self.result(text)
        self.assertFalse(r.errors, r.errors)

    def test_sidebar_inside_cover_fails(self):
        text = render_responsive_fixture(self.data, self.svg)
        nav = re.search(r"<nav.*?</nav>", text).group()
        text = text.replace(nav, "").replace('<header class="report-header">', '<header class="report-header">' + nav)
        self.assertTrue(any("outside the cover" in e for e in self.result(text).errors))

    def test_navigation_mode_must_match_contract(self):
        text = render_responsive_fixture(self.data, self.svg).replace("responsive-sidebar", "top-sticky")
        self.assertTrue(any("mode differs" in e for e in self.result(text).errors))

    def test_unknown_mode_and_duplicate_navigation_fail(self):
        text = render_responsive_fixture(self.data, self.svg)
        nav = re.search(r"<nav.*?</nav>", text).group()
        self.assertTrue(any("mode differs" in e for e in self.result(text.replace("responsive-sidebar", "unknown")).errors))
        self.assertTrue(any("one report navigation" in e for e in self.result(text.replace(nav, nav + nav)).errors))

    def test_sidebar_after_section_fails(self):
        text = render_responsive_fixture(self.data, self.svg)
        nav = re.search(r"<nav.*?</nav>", text).group()
        text = text.replace(nav, "").replace("</body>", nav + "</body>")
        self.assertTrue(any("precede the report sections" in e for e in self.result(text).errors))

    def test_sidebar_missing_real_target_fails(self):
        text = render_responsive_fixture(self.data, self.svg).replace('href="#findings"', 'href="#missing"')
        self.assertTrue(any("real section" in e for e in self.result(text).errors))

    def test_folded_content_keeps_text_and_citation_checks(self):
        text = render_responsive_fixture(self.data, self.svg)
        text = text.replace('<div data-block-id="B01">', '<details><summary>来源与回查</summary><div data-block-id="B01">', 1)
        text = text.replace('</div>', '</div></details>', 1)
        self.assertFalse(self.result(text).errors)
        wrong_url = text.replace('href="https://example.com/evidence"', 'href="https://example.com/wrong"', 1)
        self.assertTrue(any("wrong URL" in e for e in self.result(wrong_url).errors))
        wrong_text = text.replace("Synthetic difference: 40", "Synthetic difference: 50")
        self.assertTrue(any("HTML text differs" in e for e in self.result(wrong_text).errors))

    def test_cli_v4_responsive_html_passes(self):
        data_path, report_path = self.base / "report.json", self.base / "report.html"
        data_path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
        assets = Path(__file__).resolve().parents[1] / "assets"
        text = render_responsive_fixture(self.data, self.svg)
        text = text.replace("</head>", "<style>" + (assets / "report-shell.css").read_text(encoding="utf-8") + "</style></head>")
        text = text.replace("</body>", "<script>" + (assets / "report-toc.js").read_text(encoding="utf-8") + "</script></body>")
        report_path.write_text(text, encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(data_path), "--report", str(report_path)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class ComponentTests(unittest.TestCase):
    def test_demo_uses_current_css_and_script_and_real_targets(self):
        assets = Path(__file__).resolve().parents[1] / "assets"
        demo = (assets / "report-components.html").read_text(encoding="utf-8")
        style = re.search(r"<style>(.*?)</style>", demo, re.S).group(1).strip()
        script = re.search(r"<script>(.*?)</script>", demo, re.S).group(1).strip()
        self.assertEqual(style, (assets / "report-shell.css").read_text(encoding="utf-8").strip())
        self.assertEqual(script, (assets / "report-toc.js").read_text(encoding="utf-8").strip())
        parser = ReportParser()
        parser.feed(demo)
        self.assertFalse(parser.dependencies)
        self.assertEqual(len(parser.tocs), 1)
        self.assertEqual(len(parser.ids), len(set(parser.ids)))
        targets = [a["href"][1:] for a in parser.tocs[0]["links"]]
        self.assertEqual(targets, re.findall(r'<(?:header class="report-header"|section) id="([^"]+)"', demo))
        self.assertTrue(all(target in parser.ids for target in targets))
        for fragment in re.findall(r"<svg\b[^>]*>.*?</svg>", demo, re.S):
            root = ET.fromstring(fragment)
            self.assertEqual(root.get("role"), "img")
            self.assertTrue(root.get("aria-labelledby"))

    @unittest.skipUnless(shutil.which("node"), "Node unavailable: navigation runtime untested")
    def test_navigation_runtime_tracks_scroll_and_height(self):
        script = Path(__file__).resolve().parents[1] / "assets" / "report-toc.js"
        harness = r"""
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const attrs = [{}, {}];
const links = attrs.map((a, i) => ({
  hash: '#s' + i, getAttribute: key => a[key],
  setAttribute: (key, value) => a[key] = value,
  removeAttribute: key => delete a[key],
  getBoundingClientRect: () => ({left: i * 160, right: i * 160 + 140})
}));
let tops = [100, 800], height = 60;
const targets = links.map((_, i) => ({getBoundingClientRect: () => ({top: tops[i]})}));
const scroller = {scrollLeft: 0, getBoundingClientRect: () => ({left: 0, right: 180})};
const toc = {
  getAttribute: () => 'top-sticky',
  querySelectorAll: () => links, querySelector: () => scroller,
  getBoundingClientRect: () => ({height})
};
const properties = {}, listeners = {}, pending = [];
const root = {scrollHeight: 2000, style: {setProperty: (key, value) => properties[key] = value}};
const doc = {querySelector: selector => selector === '.report-main' ? null : toc, documentElement: root,
  getElementById: id => targets[Number(id.slice(1))]};
const win = {scrollY: 0, innerHeight: 600,
  matchMedia: () => ({matches: true}),
  addEventListener: (name, cb) => listeners[name] = cb,
  requestAnimationFrame: cb => {pending.push(cb); return pending.length;}};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {document: doc, window: win});
assert.equal(attrs[0]['aria-current'], 'location');
assert.equal(properties['--toc-height'], '60px');
tops = [-700, 80]; win.scrollY = 900; listeners.scroll(); pending.shift()();
assert.equal(attrs[1]['aria-current'], 'location');
assert.equal(attrs[0]['aria-current'], undefined);
assert(scroller.scrollLeft > 0); assert.equal(win.scrollY, 900);
height = 90; listeners.resize(); pending.shift()();
assert.equal(properties['--toc-height'], '90px');
tops = [100, 800]; win.scrollY = 0; listeners.hashchange(); pending.shift()();
assert.equal(attrs[0]['aria-current'], 'location');
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {
  document: {querySelector: () => null}, window: {addEventListener: () => {}}
});
console.log('Navigation runtime PASS');
"""
        run = subprocess.run([shutil.which("node"), "-e", harness, str(script)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node unavailable: responsive navigation runtime untested")
    def test_responsive_drawer_and_print_restore_runtime(self):
        script = Path(__file__).resolve().parents[1] / "assets" / "report-toc.js"
        harness = r"""
const assert = require('assert'), fs = require('fs'), vm = require('vm');
const windowEvents = {}, mediaEvents = {}, linkEvents = [{}, {}], attrs = [{}, {}], pending = [];
let tops = [100, 800];
const links = attrs.map((a, i) => ({
  hash: '#s' + i, getAttribute: key => a[key],
  setAttribute: (key, value) => a[key] = value, removeAttribute: key => delete a[key],
  addEventListener: (name, cb) => linkEvents[i][name] = cb,
  getBoundingClientRect: () => ({top: i * 300 + 20, bottom: i * 300 + 50})
}));
const targets = links.map((_, i) => ({getBoundingClientRect: () => ({top: tops[i]})}));
const media = {matches: true, addEventListener: (name, cb) => mediaEvents[name] = cb};
const drawer = {open: true, addEventListener: () => {},
  querySelector: () => ({getBoundingClientRect: () => ({height: 44})})};
const sidebar = {scrollTop: 0, getBoundingClientRect: () => ({top: 0, bottom: 200})};
const toc = {getAttribute: () => 'responsive-sidebar', querySelectorAll: () => links,
  querySelector: () => null, closest: selector => selector === '.toc-drawer' ? drawer : sidebar};
const details = [{open: false}, {open: true}], properties = {};
const root = {scrollHeight: 2000, style: {setProperty: (key, value) => properties[key] = value}};
const doc = {documentElement: root, getElementById: id => targets[Number(id.slice(1))],
  querySelector: selector => selector === '.report-main' ? {querySelectorAll: () => details} : toc};
const win = {scrollY: 0, innerHeight: 600, matchMedia: () => media,
  addEventListener: (name, cb) => windowEvents[name] = cb,
  requestAnimationFrame: cb => {pending.push(cb); return pending.length;}};
const flush = () => {while(pending.length) pending.shift()();};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {document: doc, window: win});
assert.equal(drawer.open, true); assert.equal(properties['--toc-height'], '0px');
tops = [-500, 20]; win.scrollY = 800; windowEvents.scroll(); flush();
assert.equal(attrs[1]['aria-current'], 'location'); assert(sidebar.scrollTop > 0); assert.equal(win.scrollY, 800);
media.matches = false; mediaEvents.change(); flush();
assert.equal(drawer.open, false); assert.equal(properties['--toc-height'], '56px');
drawer.open = true; linkEvents[1].click(); flush(); assert.equal(drawer.open, false);
media.matches = true; mediaEvents.change(); flush(); assert.equal(drawer.open, true);
windowEvents.beforeprint(); windowEvents.beforeprint();
assert(details.every(detail => detail.open));
windowEvents.afterprint(); assert.equal(details[0].open, false); assert.equal(details[1].open, true);
console.log('Responsive drawer, current chapter and print restore PASS');
"""
        run = subprocess.run([shutil.which("node"), "-e", harness, str(script)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data = fixture(self.base)

    def check_data(self, data=None):
        return validate_data(self.data if data is None else data, self.base)

    def fails(self, substring):
        result, _ = self.check_data()
        self.assertTrue(any(substring in e for e in result.errors), result.errors)

    def html_result(self, text=None):
        result, ctx = self.check_data()
        self.assertFalse(result.errors, result.errors)
        path = self.base / "report.html"
        path.write_text(text or render_fixture(self.data), encoding="utf-8")
        validate_html(path, ctx, result)
        return result

    def test_valid_shared_content(self):
        r, ctx = self.check_data()
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(self.html_result().errors)
        validate_feishu(fake_readback(self.data), self.base, ctx, r)
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(r.pending)

    def test_format_must_be_confirmed(self):
        self.data["report"]["format_confirmed"] = False
        self.fails("unresolved")

    def test_missing_format_not_defaulted(self):
        self.data["report"]["delivery_formats"] = []
        self.fails("must select")

    def test_more_than_two_suggestions_allowed(self):
        self.data["suggestions"] = [{"id": f"A{i}", "basis_insight_ids": ["I01"], "headline": "Action",
             "priority_reason": "Evidence", "min_action": "Test", "success_signal": "Relative change",
             "key_risk": "Capacity", "condition": "Resources", "stop_condition": "No improvement"} for i in range(5)]
        self.assertFalse(self.check_data()[0].errors)

    def test_critical_gap_requires_research_and_resolution(self):
        self.data["coverage"][0].update(status="gap", evidence_ids=[])
        self.fails("attempted public")
        self.data["coverage"][0].update(attempts=["Official page", "Independent case source"],
                                        impact="Frequency unknown", resolution="Use representative cases only")
        self.assertFalse(self.check_data()[0].errors)

    def test_snippet_only_cannot_support_core_claim(self):
        self.data["sources"][0]["access_status"] = "snippet_only"
        self.fails("no opened source")

    def test_duplicate_source_number(self):
        self.data["sources"].append(dict(self.data["sources"][0], id="S02"))
        self.fails("duplicate source number")

    def test_nonnumeric_and_nan(self):
        for value in [None, True, "40%", float("nan")]:
            self.data["evidence"][0]["value"] = value
            self.fails("finite number")

    def test_chart_period_and_scope_mismatch(self):
        self.data["evidence"][1]["scope"] = "Global paid ads"
        self.fails("incomparable scope")
        self.data["evidence"][1]["scope"] = "Synthetic common scope"
        self.data["evidence"][1]["period"] = "2025-10"
        self.fails("incomparable period")

    def test_trend_allows_different_periods(self):
        self.data["visuals"][0]["kind"] = "trend"
        self.data["evidence"][1]["period"] = "2025-10"
        self.assertFalse(self.check_data()[0].errors)

    def test_complete_and_partial_composition(self):
        self.data["visuals"][0].update(kind="stacked", exhaustive=True)
        self.assertFalse(self.check_data()[0].errors)
        self.data["evidence"][0]["value"] = 20
        self.fails("does not total")
        self.data["visuals"][0].update(exhaustive=False, limitations="Only selected categories")
        self.assertFalse(self.check_data()[0].errors)

    def test_duplicate_point_value_rejected(self):
        self.data["visuals"][0]["points"][0]["value"] = 999
        self.fails("duplicate point values")

    def test_asset_tampering(self):
        (self.base / "chart.png").write_bytes(PNG + b"changed")
        self.fails("hash mismatch")

    def test_html_changed_text(self):
        r = self.html_result(render_fixture(self.data).replace("40 versus 60", "45 versus 60"))
        self.assertTrue(any("text differs" in e for e in r.errors))

    def test_html_title_and_snapshot(self):
        text = render_fixture(self.data).replace("<h1>Synthetic comparison</h1>", "<h1>Wrong title</h1>").replace('content="fixture.a"', 'content="old.version"')
        errors = self.html_result(text).errors
        self.assertTrue(any("title differs" in e for e in errors))
        self.assertTrue(any("content version" in e for e in errors))

    def test_html_wrong_link_even_if_correct_link_elsewhere(self):
        text = render_fixture(self.data).replace('href="https://example.com/evidence"', 'href="https://example.com/wrong"', 1)
        r = self.html_result(text)
        self.assertTrue(any("wrong URL" in e for e in r.errors))

    def test_html_plain_citation_not_clickable(self):
        text = render_fixture(self.data).replace('<a href="https://example.com/evidence">[1]</a>', "[1]")
        self.assertTrue(any("citations missing" in e for e in self.html_result(text).errors))

    def test_html_external_resource(self):
        text = render_fixture(self.data).replace("</head>", '<script src="https://example.com/app.js"></script></head>')
        self.assertTrue(any("external runtime" in e for e in self.html_result(text).errors))

    def test_feishu_content_drift(self):
        r, ctx = self.check_data()
        doc = fake_readback(self.data)
        doc["blocks"][0]["text"] = "Different recommendation [1]"
        validate_feishu(doc, self.base, ctx, r)
        self.assertTrue(any("text differs" in e for e in r.errors))

    def test_feishu_missing_block_and_wrong_link(self):
        r, ctx = self.check_data()
        doc = fake_readback(self.data)
        doc["blocks"].pop()
        doc["blocks"][0]["citations"][0]["url"] = "https://example.com/wrong"
        validate_feishu(doc, self.base, ctx, r)
        self.assertTrue(any("coverage differs" in e for e in r.errors))
        self.assertTrue(any("links differ" in e for e in r.errors))

    def test_feishu_unconfirmed_image_insertion_pending(self):
        r, ctx = self.check_data()
        doc = fake_readback(self.data)
        doc["visuals"][0]["verification"] = "unverified"
        validate_feishu(doc, self.base, ctx, r)
        self.assertTrue(r.pending)

    def test_feishu_content_readback_without_screenshot_passes(self):
        r, ctx = self.check_data()
        initial_warnings = list(r.warnings)
        doc = fake_readback(self.data)
        doc["visuals"][0] = {"id": "V01", "present": True,
                             "verification": "content_readback", "block_id": "fixture-image-block-01"}
        validate_feishu(doc, self.base, ctx, r)
        self.assertFalse(r.errors, r.errors)
        self.assertFalse(r.pending, r.pending)
        self.assertEqual(r.warnings, initial_warnings)

    def test_feishu_content_readback_needs_block_id(self):
        for block_id in [None, "", "   ", 42]:
            with self.subTest(block_id=block_id):
                r, ctx = self.check_data()
                doc = fake_readback(self.data)
                doc["visuals"][0] = {"id": "V01", "present": True,
                                     "verification": "content_readback", "block_id": block_id}
                validate_feishu(doc, self.base, ctx, r)
                self.assertTrue(any("actual image block_id" in p for p in r.pending), r.pending)

    def test_feishu_content_readback_missing_image_fails(self):
        r, ctx = self.check_data()
        doc = fake_readback(self.data)
        doc["visuals"][0] = {"id": "V01", "present": False,
                             "verification": "content_readback", "block_id": "fixture-image-block-01"}
        validate_feishu(doc, self.base, ctx, r)
        self.assertTrue(any("is missing" in e for e in r.errors), r.errors)

    def test_unanswered_query(self):
        self.data["queries"][0]["answer_ids"] = []
        self.fails("must not be empty")

    def test_asset_escape(self):
        self.data["visuals"][0]["asset"] = "../escape.png"
        self.fails("escapes")

    def test_cli_missing_feishu_is_incomplete(self):
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        report = self.base / "report.html"
        report.write_text(render_fixture(self.data), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path), "--report", str(report)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
        self.assertIn("no actual readback", run.stdout)

    def test_cli_single_html_can_pass(self):
        self.data["report"]["delivery_formats"] = ["standalone_html"]
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        report = self.base / "report.html"
        report.write_text(render_fixture(self.data), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path), "--report", str(report)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_cli_both_formats_content_readback_can_pass(self):
        path = self.base / "report.json"
        path.write_text(json.dumps(self.data), encoding="utf-8")
        report = self.base / "report.html"
        report.write_text(render_fixture(self.data), encoding="utf-8")
        doc = fake_readback(self.data)
        doc["visuals"][0] = {"id": "V01", "present": True,
                             "verification": "content_readback", "block_id": "fixture-image-block-01"}
        readback = self.base / "feishu-readback.json"
        readback.write_text(json.dumps(doc), encoding="utf-8")
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("validate_report.py")),
                              "--data", str(path), "--report", str(report),
                              "--feishu-readback", str(readback)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("STRUCTURE PASS", run.stdout)


class EvidenceSupportTests(unittest.TestCase):
    """Optional research metadata must not create false evidence or comparability."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.data = fixture(self.base)
        self.data["report"].update(schema_version=4, response_depth="analysis_only",
                                  html_navigation="top_sticky", delivery_formats=["standalone_html"])
        self.data["visuals"] = []
        self.data["output"]["blocks"] = self.data["output"]["blocks"][:1]

    def result(self):
        return validate_data(self.data, self.base)[0]

    def fails(self, phrase):
        self.assertTrue(any(phrase in error for error in self.result().errors), self.result().errors)

    def enrich(self):
        self.data["evidence"][0]["anchors"] = [
            {"source_id": "S01", "kind": "observation", "text": "Synthetic test sequence", "locator": "Panel 2"}]
        self.data["insights"][0]["supports"] = [
            {"evidence_id": "E1", "supports": "Visible product proof expression",
             "boundary": "Not evidence of customer trust or sales"}]
        self.data["insights"][0]["reasoning"] = "Visible checks may reduce uncertainty; outcome unmeasured."

    def test_analysis_only_v4_needs_no_actions_or_new_metadata(self):
        self.assertNotIn("suggestions", self.data)
        self.assertFalse(self.result().errors, self.result().errors)

    def test_valid_anchors_and_supports_pass(self):
        self.enrich()
        self.assertFalse(self.result().errors, self.result().errors)

    def test_anchor_cannot_use_unrelated_source(self):
        self.enrich()
        self.data["evidence"][0]["anchors"][0]["source_id"] = "S02"
        self.fails("anchor source is outside evidence sources")

    def test_anchor_text_and_kind_required(self):
        self.enrich()
        for field, value in [("text", ""), ("kind", "inference"), ("kind", [])]:
            with self.subTest(field=field, value=value):
                original = copy.deepcopy(self.data["evidence"][0]["anchors"][0])
                self.data["evidence"][0]["anchors"][0][field] = value
                self.fails("anchors[0]")
                self.data["evidence"][0]["anchors"][0] = original

    def test_malformed_anchor_records_return_errors(self):
        for anchors in [[], {}, ["not a record"], [None]]:
            with self.subTest(anchors=anchors):
                self.data["evidence"][0]["anchors"] = anchors
                self.fails("anchors")

    def test_support_cannot_use_unlinked_evidence(self):
        self.enrich()
        self.data["insights"][0]["supports"][0]["evidence_id"] = "E99"
        self.fails("support evidence is outside insight evidence")

    def test_support_needs_actual_support_and_boundary(self):
        self.enrich()
        for field in ["supports", "boundary"]:
            with self.subTest(field=field):
                original = self.data["insights"][0]["supports"][0].pop(field)
                self.fails(f".{field} is required")
                self.data["insights"][0]["supports"][0][field] = original

    def test_malformed_supports_return_errors(self):
        for supports in [[], {}, ["not a record"], [None]]:
            with self.subTest(supports=supports):
                self.data["insights"][0]["supports"] = supports
                self.fails("supports")

    def test_reasoning_must_be_text_when_supplied(self):
        for reasoning in ["", [], None]:
            with self.subTest(reasoning=reasoning):
                self.data["insights"][0]["reasoning"] = reasoning
                self.fails("reasoning must be non-empty text")

    def test_unrelated_opened_source_cannot_rescue_snippet_evidence(self):
        extra = copy.deepcopy(self.data["sources"][0])
        extra.update(id="S02", number=2, url="https://example.com/unrelated")
        self.data["sources"].append(extra)
        self.data["sources"][0]["access_status"] = "snippet_only"
        self.data["insights"][0]["source_ids"] = ["S02"]
        self.fails("no opened source linked to its evidence")

    def test_comparison_scope_field_validation(self):
        for scope in [{}, [], {"region": ""}, {"region": 123}, {"unknown_field": "X"}]:
            with self.subTest(scope=scope):
                self.data["evidence"][0]["comparison_scope"] = scope
                self.fails("comparison_scope")

    def scoped_chart(self):
        # Legacy rendering avoids unrelated SVG snapshot errors in scope tests.
        self.data = fixture(self.base)
        for item in self.data["evidence"]:
            item["comparison_scope"] = {"region": "China", "channel": "Official page",
                                        "content_basis": "Natural content"}

    def test_matching_structured_scope_passes(self):
        self.scoped_chart()
        self.assertFalse(self.result().errors, self.result().errors)

    def test_scope_mismatch_caught_despite_equal_scope_prose(self):
        self.scoped_chart()
        self.data["evidence"][1]["comparison_scope"]["channel"] = "Paid ads"
        self.fails("incomparable comparison_scope.channel")

    def test_one_sided_scope_not_treated_as_known_equality(self):
        self.scoped_chart()
        del self.data["evidence"][1]["comparison_scope"]["channel"]
        self.fails("incomparable comparison_scope.channel")

    def test_equal_unknown_scope_does_not_prove_comparability(self):
        self.scoped_chart()
        for item in self.data["evidence"]:
            item["comparison_scope"]["region"] = "unknown"
        self.fails("incomparable comparison_scope.region")

    def test_evidence_anchor_change_invalidates_visual_snapshot(self):
        self.data, unused_svg = svg_fixture(self.base)
        self.data["evidence"][0]["anchors"] = [
            {"source_id": "S01", "kind": "excerpt", "text": "Changed source context"}]
        self.fails("content snapshot hash mismatch")


if __name__ == "__main__":
    unittest.main(verbosity=2)
