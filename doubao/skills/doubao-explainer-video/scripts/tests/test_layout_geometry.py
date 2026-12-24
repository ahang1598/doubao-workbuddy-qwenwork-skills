"""Geometry and real CLI regression checks; no third-party dependencies."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("layout_geometry", ROOT / "assets/layout-runtime/geometry.py")
geometry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geometry)


def box(box_id, x=10, y=10, width=40, height=40, **extra):
    return dict(id=box_id, x=x, y=y, width=width, height=height, **extra)


def frame(boxes, **relations):
    return dict(viewport=dict(width=1920, height=1080), boxes=boxes, **relations)


class GeometryTests(unittest.TestCase):
    def test_actual_draw_list_detects_last_glyph_and_reading_order(self):
        self.assertTrue(geometry.assert_text_content("完整文字", ["完整", "文字"]))
        for rendered in (["完整", "文"], ["文字", "完整"], ["完整", "文字", "字"]):
            scene = frame([box("text", expectedText="完整文字", renderedText=rendered)])
            self.assertIn("text_content_mismatch", self.codes(scene))

    def codes(self, value):
        return {item["code"] for item in geometry.check_layout_frame(value)["errors"]}

    def test_anchor_center_and_motion(self):
        parent = box("panel", 100, 100, 300, 120)
        child = dict(id="caption", **geometry.anchor_box(parent, {"width": 100, "height": 40}))
        self.assertEqual((child["x"], child["y"]), (200, 140))
        relation = [{"child": "caption", "parent": "panel", "padding": 8}]
        self.assertTrue(geometry.assert_layout_frame(frame([parent, child], containments=relation))["ok"])
        parent["x"] += 500
        self.assertIn("outside_container", self.codes(frame([parent, child], containments=relation)))
        child.update(geometry.anchor_box(parent, {"width": 100, "height": 40}))
        self.assertTrue(geometry.assert_layout_frame(frame([parent, child], containments=relation))["ok"])

    def test_bottom_right_anchor_and_offsets(self):
        self.assertEqual(geometry.anchor_box(box("p", 20, 30, 300, 100), {"width": 90, "height": 20}, "bottom-right", -5, -10),
                         dict(x=225, y=100, width=90, height=20))

    def test_declared_anchor_catches_drift_inside_container(self):
        parent = box("panel", 100, 100, 300, 120)
        child = dict(id="caption", **geometry.anchor_box(parent, {"width": 100, "height": 40}))
        relation = [dict(child="caption", parent="panel")]
        scene = frame([parent, child], anchors=relation, containments=relation)
        self.assertTrue(geometry.assert_layout_frame(scene)["ok"])
        parent["x"] += 5
        self.assertNotIn("outside_container", self.codes(scene))
        with self.assertRaises(geometry.LayoutError) as raised:
            geometry.assert_layout_frame(scene)
        self.assertIn("anchor_mismatch", {item["code"] for item in raised.exception.report["errors"]})
        child.update(geometry.anchor_box(parent, child))
        self.assertTrue(geometry.assert_layout_frame(scene)["ok"])

    def test_declared_anchor_offsets_tolerance_and_outside_flag(self):
        parent = box("panel", 100, 100, 300, 120)
        child = dict(id="caption", **geometry.anchor_box(parent, {"width": 100, "height": 40}, "bottom-right", -12, -8))
        relation = [dict(child="caption", parent="panel", anchor="bottom-right", offsetX=-12, offsetY=-8)]
        scene = frame([parent, child], anchors=relation)
        child["x"] += .5
        self.assertTrue(geometry.assert_layout_frame(scene)["ok"])
        child["x"] += .001
        child.update(allowOutside=True, reason="planned exit")
        self.assertIn("anchor_mismatch", self.codes(scene))

    def test_hidden_anchors_validate_references_and_options(self):
        child, parent = box("child", 20, 20), box("parent", 100, 100, 300, 120)
        relation = dict(child="child", parent="parent")
        for hidden in (child, parent):
            hidden["visible"] = False
            scene = frame([child, parent], anchors=[relation])
            self.assertTrue(geometry.assert_layout_frame(scene)["ok"])
            self.assertIn("missing_reference", self.codes(frame([child, parent], anchors=[dict(relation, parent="missing")])))
            for options in (dict(anchor="invalid"), dict(anchor=[]), dict(offsetX=float("nan")), dict(offsetY=True)):
                self.assertIn("invalid_anchor", self.codes(frame([child, parent], anchors=[dict(relation, **options)])))
            hidden["visible"] = True

    def test_invalid_anchor_collection_and_reference(self):
        self.assertIn("invalid_relations", self.codes(frame([box("a")], anchors={})))
        self.assertIn("invalid_relation", self.codes(frame([box("a")], anchors=[None])))
        self.assertIn("missing_reference", self.codes(frame([box("a")], anchors=[dict(parent="a")])))

    def test_viewport_and_container_overflow(self):
        self.assertIn("outside_viewport", self.codes(frame([box("a", x=-1)])))
        self.assertIn("outside_container", self.codes(frame([box("a"), box("b", width=41)],
                                                              containments=[dict(child="b", parent="a")])))

    def test_tolerance_at_half_pixel(self):
        self.assertTrue(geometry.assert_layout_frame(frame([box("a", x=-.5)]))["ok"])
        self.assertFalse(geometry.check_layout_frame(frame([box("a", x=-.501)]))["ok"])

    def test_overlap_only_on_declared_separation(self):
        boxes = [box("a"), box("b")]
        self.assertTrue(geometry.assert_layout_frame(frame(boxes))["ok"])
        self.assertIn("forbidden_overlap", self.codes(frame(boxes, separations=[dict(a="a", b="b")])))
        boxes[1]["x"] = 50
        self.assertTrue(geometry.assert_layout_frame(frame(boxes, separations=[dict(a="a", b="b")]))["ok"])

    def test_offscreen_entry_requires_reason_and_preserves_parent_constraint(self):
        child = box("a", x=-30, allowOutside=True, reason="entry at frame 0")
        self.assertTrue(geometry.assert_layout_frame(frame([child]))["ok"])
        child["reason"] = " "
        self.assertIn("missing_outside_reason", self.codes(frame([child])))
        child["reason"] = "entry at frame 0"
        self.assertIn("outside_container", self.codes(frame([child, box("p", width=200, height=200)],
                                                              containments=[dict(child="a", parent="p")])))

    def test_hidden_geometry_relations_skip_but_refs_do_not(self):
        hidden = box("hidden", x=-1000, visible=False)
        self.assertTrue(geometry.assert_layout_frame(frame([hidden, box("p")], containments=[dict(child="hidden", parent="p")]))["ok"])
        self.assertIn("missing_reference", self.codes(frame([hidden], containments=[dict(child="hidden", parent="absent")])))
        self.assertIn("missing_reference", self.codes(frame([hidden], separations=[dict(a="hidden", b="absent")])))

    def test_bad_coordinates_ids_flags_and_dimensions(self):
        for field, value in (("x", float("nan")), ("y", float("inf")), ("height", -1), ("width", True)):
            with self.subTest(field=field):
                candidate = box("a")
                candidate[field] = value
                self.assertIn("invalid_bounds", self.codes(frame([candidate])))
        self.assertIn("duplicate_id", self.codes(frame([box("a"), box("a")])))
        self.assertIn("invalid_id", self.codes(frame([box("")])))
        self.assertIn("invalid_flag", self.codes(frame([box("a", visible="false")])))

    def test_assert_raises_structured_failure(self):
        with self.assertRaises(geometry.LayoutError) as raised:
            geometry.assert_layout_frame(frame([box("a", x=-100)]))
        self.assertEqual(raised.exception.report["coverage"], "declared-only")
        self.assertFalse(raised.exception.report["ok"])

    def test_invalid_padding_and_empty_coverage(self):
        self.assertIn("invalid_padding", self.codes(frame([box("a"), box("b")], containments=[dict(child="a", parent="b", padding=-1)])))
        result = geometry.assert_layout_frame(frame([]))
        self.assertTrue(result["ok"])
        self.assertEqual(result["coverage"], "declared-only")
        self.assertEqual(result["checkedIds"], [])

    def test_directional_padding_and_hidden_parent(self):
        boxes = [box("child", 30, 10, 40, 40), box("parent", 0, 0, 100, 100)]
        relation = [dict(child="child", parent="parent", padding=dict(left=30, right=10))]
        self.assertTrue(geometry.assert_layout_frame(frame(boxes, containments=relation))["ok"])
        boxes[0]["x"] = 25
        self.assertIn("outside_container", self.codes(frame(boxes, containments=relation)))
        boxes[1]["visible"] = False
        self.assertTrue(geometry.assert_layout_frame(frame(boxes, containments=relation))["ok"])
        self.assertEqual(geometry.assert_layout_frame(frame(boxes, containments=relation))["checkedIds"], ["child"])

    def test_invalid_anchor_inputs(self):
        for anchor in ("unknown", [], None):
            with self.assertRaises(ValueError):
                geometry.anchor_box(box("p"), dict(width=10, height=10), anchor)
        with self.assertRaises(ValueError):
            geometry.anchor_box(box("p"), dict(width=-1, height=10))


class CliTests(unittest.TestCase):
    def run_cli(self, content, output=False, same=False):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "frames.json"
            source.write_text(content, encoding="utf-8")
            command = [sys.executable, "-B", str(ROOT / "scripts/check_layout.py"), str(source)]
            target = source if same else Path(directory) / "report.json"
            if output or same:
                command += ["--output", str(target)]
            process = subprocess.run(command, capture_output=True, text=True)
            report = target.read_text() if target.exists() else None
            return process, report, source.read_text()

    def test_single_frame_cli_output(self):
        source = json.dumps(frame([box("a")]))
        process, report, after = self.run_cli(source, output=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(report), json.loads(process.stdout))
        self.assertEqual(json.loads(report)["checkedFrameCount"], 1)
        self.assertEqual(source, after)

    def test_multiframe_motion_extremum_is_caught(self):
        frames = [dict(frame=t, **frame([box("moving", x=x)])) for t, x in ((0, 10), (15, 1910), (30, 20))]
        process, _, _ = self.run_cli(json.dumps(dict(frames=frames)))
        self.assertEqual(process.returncode, 1)
        report = json.loads(process.stdout)
        self.assertEqual(report["failedFrames"], [15])
        self.assertEqual(report["checkedFrameCount"], 3)

    def test_no_visible_declared_elements_cannot_pass_cli(self):
        for boxes in ([], [box("hidden", visible=False)]):
            with self.subTest(boxes=boxes):
                process, _, _ = self.run_cli(json.dumps(frame(boxes)))
                self.assertEqual(process.returncode, 1, process.stderr)
                report = json.loads(process.stdout)
                self.assertFalse(report["ok"])
                self.assertEqual(report["checkedElementInstances"], 0)
                self.assertIn("no_layout_coverage", {item["code"] for item in report["frames"][0]["errors"]})

    def test_malformed_empty_input_and_no_overwrite(self):
        for source in ("{", "[]", '{"frames": []}'):
            process, _, _ = self.run_cli(source)
            self.assertEqual(process.returncode, 2)
        source = json.dumps(frame([box("a")]))
        process, _, after = self.run_cli(source, same=True)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(source, after)


if __name__ == "__main__":
    unittest.main()
