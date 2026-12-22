"""Exported font-size checks, using only temporary PowerPoint packages."""

import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inspect_presentation_layout_geometry import inspect_presentation


def sample(path, body=18, table=12.5, label=11, extra=False):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    def textbox(name, y, size):
        box = slide.shapes.add_textbox(Inches(.6), Inches(y), Inches(4), Inches(.4))
        box.name = name
        box.text = name
        box.text_frame.paragraphs[0].font.size = Pt(size)
        return box
    textbox("Subtitle", .4, body)  # runs inherit the paragraph size
    if extra:
        textbox("New caption", 3.8, body)
    hidden = textbox("Hidden shape", 4.5, 12.25)
    hidden._element.nvSpPr.cNvPr.set("hidden", "1")
    blank = textbox("Unused typography", 5.2, 13.25)
    blank.text_frame.paragraphs[0].runs[0].text = "  "
    data = CategoryChartData()
    data.categories = ["Q1", "Q2"]
    data.add_series("Actual", (3, 4))
    chart = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(.6), Inches(1),
                                   Inches(4), Inches(2.2), data).chart
    chart.plots[0].has_data_labels = True
    chart.plots[0].data_labels.show_value = True
    chart.plots[0].data_labels.font.size = Pt(label)
    # Actual values are unaffected by hidden tick-label formatting.
    chart.value_axis.tick_labels.font.size = Pt(14.25)
    chart._chartSpace.xpath(".//c:valAx/c:tickLblPos")[0].set("val", "none")
    grid = slide.shapes.add_table(1, 2, Inches(5), Inches(1), Inches(2.5), Inches(1)).table
    grid.cell(0, 0).text = "Bookings"
    grid.cell(0, 0).text_frame.paragraphs[0].runs[0].font.size = Pt(table)
    slide.notes_slide.notes_text_frame.text = "Presenter's notes"
    slide.notes_slide.notes_text_frame.paragraphs[0].runs[0].font.size = Pt(16.25)
    deck.save(path)


class FontSizeGrid(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def findings(self, path, **policy):
        report = inspect_presentation(path, policy={"require_uniform_font_family": True, **policy})
        return [f for f in report["findings"] if f["kind"] == "off_grid_font_size"]

    def test_whole_half_and_invisible_text(self):
        path = self.folder / "valid.pptx"
        sample(path)
        self.assertEqual(self.findings(path), [])

    def test_effective_run_table_and_chart_sizes(self):
        path = self.folder / "invalid.pptx"
        sample(path, body=17.25, table=12.2, label=10.75)
        found = {f["size_pt"]: f["sample_object_ids"] for f in self.findings(path)}
        self.assertEqual(set(found), {17.25, 12.2, 10.75})
        self.assertIn("table-1/r1c1", found[12.2])
        self.assertIn("chart-dLbls", found[10.75])

    def test_source_preserved_only_in_matching_slot(self):
        source, copy = self.folder / "source.pptx", self.folder / "edited.pptx"
        sample(source, body=17.25)
        sample(copy, body=17.25, extra=True)
        for key in ("font_size_original", "subtitle_rule_template"):
            found = self.findings(copy, **{key: source})
            self.assertEqual([(f["size_pt"], f["use_count"]) for f in found], [(17.25, 1)])

    def test_visible_text_inherits_layout_override(self):
        path = self.folder / "inherited.pptx"
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[0])
        title = slide.shapes.title
        title.text = "Title"
        layout_title = next(s for s in slide.slide_layout.placeholders if
                            s.placeholder_format.idx == title.placeholder_format.idx)
        layout_title.text_frame.paragraphs[0].font.size = Pt(28.25)
        # An unused layout placeholder also carries an off-grid size.
        for shape in slide.slide_layout.placeholders:
            if shape.placeholder_format.idx != title.placeholder_format.idx and shape.has_text_frame:
                shape.text_frame.paragraphs[0].font.size = Pt(29.25)
        slide.notes_slide.notes_text_frame.text = "Notes"
        deck.save(path)
        self.assertEqual([f["size_pt"] for f in self.findings(path)], [28.25])


if __name__ == "__main__":
    unittest.main()
