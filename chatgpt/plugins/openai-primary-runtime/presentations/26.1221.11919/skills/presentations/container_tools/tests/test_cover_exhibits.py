"""Regression tests for cover exhibits in the bundled Python/Node runtimes."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from inspect_presentation_layout_geometry import inspect_presentation


def make_deck(path, *slides):
    deck = Presentation()
    for number, exhibits in enumerate(slides, 1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        title = slide.shapes.add_textbox(Inches(1), Inches(.4), Inches(6), Inches(.5))
        title.text = f"Page {number}"
        slide.notes_slide.notes_text_frame.text = "Discussion notes."
        for index, exhibit in enumerate(exhibits):
            position = (Inches(1 + 3 * index), Inches(2), Inches(2.8), Inches(2))
            if exhibit == "chart":
                data = CategoryChartData()
                data.categories = ["Jan", "Feb"]
                data.add_series("Orders", (3, 4))
                chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, *position, data).chart
                # python-pptx's stock axes use signed IDs; OOXML axis references are unsigned.
                for axis_id in chart._chartSpace.xpath(".//c:axId | .//c:crossAx"):
                    axis_id.set("val", str(int(axis_id.get("val")) % (1 << 32)))
            elif exhibit == "table":
                frame = slide.shapes.add_table(1, 2, *position)
                frame.table.cell(0, 0).text = "January"
                frame.table.cell(0, 1).text = "Three orders"
            elif exhibit == "locator":
                slide.shapes.add_shape(MSO_SHAPE.OVAL, *position)
            else:
                raise AssertionError(exhibit)
    deck.save(path)
    return path


class CoverExhibits(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name).resolve()

    def findings(self, candidate, **policy):
        report = inspect_presentation(candidate, policy={"cover_role": "auto", **policy})
        return [item["kind"] for item in report["findings"] if "cover" in item["kind"]]

    def test_new_cover_and_exempt_content(self):
        for name, slides, role, expected in (
            ("new", [["table", "chart"], [], []], "auto", ["unapproved_cover_table", "unapproved_cover_chart"]),
            ("body", [["locator"], ["chart", "table"], []], "auto", []),
            ("single", [["chart", "table"]], "auto", []),
            ("two", [["chart", "table"], []], "auto", []),
            ("coverless", [["chart", "table"], [], []], "none", []),
        ):
            with self.subTest(name=name):
                deck = make_deck(self.workspace / f"{name}.pptx", *slides)
                self.assertEqual(self.findings(deck, cover_role=role), expected)

    def test_exception_matches_exhibit_and_actual_template_cover(self):
        deck = make_deck(self.workspace / "draft.pptx", ["chart", "table"], [])
        template = make_deck(self.workspace / "template.pptx", ["table"], ["chart"])
        role = {"cover_role": "explicit_hybrid", "allow_cover_table": True}
        self.assertEqual(self.findings(deck, **role), ["unapproved_cover_chart"])
        self.assertEqual(self.findings(deck, **role, allow_cover_chart=True), [])
        self.assertEqual(self.findings(deck, **role, allow_cover_chart=True,
                                       cover_exhibit_source=template), ["unapproved_cover_chart"])

    def test_unrelated_edit_can_preserve_only_existing_cover_exhibits(self):
        original = make_deck(self.workspace / "original.pptx", ["chart"], [])
        preserved = make_deck(self.workspace / "preserved.pptx", ["chart"], ["table"])
        new_exhibit = make_deck(self.workspace / "extra.pptx", ["chart", "chart"], [])
        policy = {"cover_role": "preserve", "cover_exhibit_source": original}
        self.assertEqual(self.findings(preserved, **policy), [])
        self.assertEqual(self.findings(new_exhibit, **policy), ["unapproved_cover_chart"])
        with self.assertRaises(ValueError):
            self.findings(original, **policy)

    def assert_finalization(self, candidate, requirements, expected=None):
        workspace = Path(tempfile.mkdtemp(dir=self.workspace))
        draft = workspace / "draft.pptx"
        shutil.copyfile(candidate, draft)
        delivery = workspace / "delivery"
        delivery.mkdir()
        options = dict(workspaceDir=str(workspace), candidatePath=str(draft),
                       finalPath=str(delivery / "final.pptx"), pythonExecutable=sys.executable,
                       integrityValidatorPath=str(TOOLS / "inspect_presentation_package_integrity.py"),
                       layoutValidatorPath=str(TOOLS / "inspect_presentation_layout_geometry.py"))
        script = """const {finalizePresentation} = await import(process.argv[1]);
        try { await finalizePresentation(JSON.parse(process.argv[2])); }
        catch (error) { console.log(JSON.stringify(error.report?.findings ?? error.message)); }"""
        command = [shutil.which("node") or "node", "--input-type=module", "-e", script,
                   (TOOLS / "artifact_tool_utils.mjs").as_uri(), json.dumps({**options, **requirements})]
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        if expected:
            self.assertIn(expected, result.stdout)
        self.assertEqual((delivery / "final.pptx").exists(), expected is None, result.stdout)

    def test_finalizer_defaults_and_requested_table_exception(self):
        candidate = make_deck(self.workspace / "staged.pptx", ["table"], [], [])
        for extra, expected in (
            ({}, "unapproved_cover_table"),
            ({"layoutArgs": ["--cover-role", "explicit_hybrid", "--allow-cover-table"]}, "Required hybrid cover template"),
            ({"layoutArgs": ["--cover-role", "explicit_hybrid", "--allow-cover-table"],
              "coverExhibitRequestQuote": "Include the January order table on the cover."}, None),
        ):
            with self.subTest(extra=extra):
                self.assert_finalization(candidate, extra, expected)

    def test_finalization_enforces_exported_font_size(self):
        candidate = make_deck(self.workspace / "staged.pptx", [])
        for point_size, expected in ((17.25, "off_grid_font_size"), (18.5, None)):
            deck = Presentation(candidate)
            deck.slides[0].shapes[0].text_frame.paragraphs[0].font.size = Pt(point_size)
            deck.save(candidate)
            with self.subTest(point_size=point_size):
                self.assert_finalization(candidate, {}, expected)

    def test_requested_count_precedence_in_final_delivery(self):
        for name, size, exhibits, requirements, expected in (
            ("one", 1, ["table"], {"requestedSlideCount": 1}, None),
            ("two", 2, ["chart"], {"requestedSlideCount": 2}, None),
            ("oversized short deck", 3, [], {"requestedSlideCount": 2}, "requested_slide_count_changed"),
            ("one plus cover", 2, ["table"], {"requestedContentSlideCount": 1}, "unapproved_cover_table"),
            ("two plus cover", 3, [], {"requestedContentSlideCount": 2}, None),
            ("two including cover", 2, ["table"], {"explicitTotalSlideCount": 2,
             "layoutArgs": ["--cover-role", "cover"]}, "unapproved_cover_table"),
            ("five", 6, [], {"requestedSlideCount": 5}, None),
            ("omitted extra cover", 5, [], {"requestedSlideCount": 5}, "requested_slide_count_changed"),
            ("fixed total", 5, [], {"requestedSlideCount": 5, "explicitTotalSlideCount": 5}, None),
            ("fixed template", 5, [], {"requestedSlideCount": 5, "approvedFixedTemplateSlideCount": 5}, None),
            ("explicit no cover", 5, ["table"], {"requestedSlideCount": 5, "layoutArgs": ["--cover-role", "none"],
             "coverOmissionRequestQuote": "Go straight to the financial results."}, None),
            ("outline with ten topics", 11, [], {"requestedContentSlideCount": 10}, None),
            ("outline with six topics", 7, [], {"requestedContentSlideCount": 6}, None),
            ("content outline expressly omits cover", 6, ["chart"], {"requestedContentSlideCount": 6,
             "layoutArgs": ["--cover-role", "none"], "coverOmissionRequestQuote": "Skip the title page."}, None),
            ("ten topics passed as coverless total", 10, [], {"explicitTotalSlideCount": 10,
             "layoutArgs": ["--cover-role", "none"]}, "coverOmissionRequestQuote"),
            ("six topics passed as coverless total", 6, [], {"explicitTotalSlideCount": 6,
             "layoutArgs": ["--cover-role", "none"]}, "coverOmissionRequestQuote"),
            ("fixed total includes a cover", 5, ["table"], {"explicitTotalSlideCount": 5}, "unapproved_cover_table"),
            ("automatic count includes a cover", 6, [], {"requestedSlideCount": 5,
             "layoutArgs": ["--cover-role", "auto"]}, None),
            ("short output without short request", 2, ["table"], {}, "unapproved_cover_table"),
            ("cap overrides default extra", 5, [], {"requestedSlideCount": 5, "maxTotalSlideCount": 5}, None),
            ("below cap", 3, [], {"maxTotalSlideCount": 5}, None),
            ("above cap", 6, [], {"maxTotalSlideCount": 5}, "maximum_slide_count_exceeded"),
        ):
            with self.subTest(case=name):
                deck = make_deck(self.workspace / "original.pptx", exhibits, *([[]] * (size - 1)))
                self.assert_finalization(deck, requirements, expected)

    def test_unrelated_edit_preserves_source_page_count_unless_a_new_count_was_requested(self):
        source = make_deck(self.workspace / "source.pptx", ["table"], [], [], [], [])
        edited = make_deck(self.workspace / "edited.pptx", ["table"], [], [], [], [])
        longer = make_deck(self.workspace / "long.pptx", ["table"], [], [], [], [], [])
        preserve = {"layoutArgs": ["--cover-role", "preserve"], "sourcePresentationPath": str(source)}
        self.assert_finalization(edited, preserve)
        self.assert_finalization(longer, preserve, "original_slide_count_changed")
        self.assert_finalization(longer, {**preserve, "explicitTotalSlideCount": 6})


if __name__ == "__main__":
    unittest.main()
