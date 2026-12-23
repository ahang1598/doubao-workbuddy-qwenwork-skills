"""Only reject inside native bar values whose text and bar use the same opaque RGB."""

import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import native_quantitative_chart_gate as gate


def solid(rgb):
    return f'<a:solidFill><a:srgbClr val="{rgb}"/></a:solidFill>'


def ink(paint):
    return f'<c:txPr><a:p><a:pPr><a:defRPr>{paint}</a:defRPr></a:pPr></a:p></c:txPr>'


def check(bar, label, point_paint="", point_label="", position="ctr", amount=8, series_options=""):
    point = f'<c:dPt><c:idx val="0"/><c:spPr>{point_paint}</c:spPr></c:dPt>' if point_paint else ""
    override = f'<c:dLbl><c:idx val="0"/>{point_label}</c:dLbl>' if point_label else ""
    plot = ET.fromstring(f'''<c:plotArea xmlns:c="{gate.NS["c"]}" xmlns:a="{gate.NS["a"]}" xmlns:c14="{gate.NS["c14"]}">
      <c:barChart><c:ser><c:spPr>{bar}</c:spPr>{point}
      <c:dLbls>{override}{ink(label)}<c:dLblPos val="{position}"/><c:showVal val="1"/></c:dLbls>
      <c:val><c:numLit><c:ptCount val="1"/><c:pt idx="0"><c:v>{amount}</c:v></c:pt></c:numLit></c:val>
      {series_options}</c:ser></c:barChart></c:plotArea>''')
    gate._check_native_label_components(plot)


class InsideBarLabelTests(unittest.TestCase):
    dark = solid("142F46")
    light = solid("FFFFFF")

    def test_matching_paints_include_point_overrides(self):
        for properties in ({}, {"point_label": '<c:txPr><a:p><a:pPr><a:defRPr sz="1250"/></a:pPr></a:p></c:txPr>'},
                           {"point_paint": self.light, "point_label": ink(self.light)}):
            with self.subTest(properties=properties), self.assertRaisesRegex(gate.ChartGateError, "inside value text"):
                check(self.dark, self.dark, **properties)

    def test_legible_or_uncertain(self):
        check(self.dark, self.light)
        for properties in ({"point_paint": self.light}, {"point_label": ink(self.light)},
                           {"point_label": '<c:spPr>' + self.light + '</c:spPr>'},
                           {"point_label": '<c:delete val="1"/>'}, {"position": "outEnd"}, {"amount": 0}):
            with self.subTest(properties=properties):
                check(self.dark, self.dark, **properties)
        for unknown in ("<a:gradFill/>", '<a:solidFill><a:schemeClr val="accent1"/></a:solidFill>',
                        '<a:solidFill><a:srgbClr val="142F46"><a:alpha val="40000"/></a:srgbClr></a:solidFill>'):
            check(self.dark, self.dark, point_paint=unknown)
            check(self.dark, self.dark, point_label=ink(unknown))

    def test_negative_bar_uses_the_same_contrast_check(self):
        with self.assertRaisesRegex(gate.ChartGateError, "inside value text"):
            check(self.dark, self.dark, amount=-8)
        check(self.dark, self.light, amount=-8)

    def test_negative_bar_with_an_inverted_fill(self):
        check(self.dark, self.dark, amount=-8, series_options='<c:invertIfNegative val="1"/>')
        override = ('<c:extLst><c:ext><c14:invertSolidFillFmt><c14:spPr>' + self.light
                    + '</c14:spPr></c14:invertSolidFillFmt></c:ext></c:extLst>')
        check(self.dark, self.dark, amount=-8, series_options=override)
        with self.assertRaisesRegex(gate.ChartGateError, "inside value text"):
            check(self.dark, self.light, amount=-8, series_options=override)


if __name__ == "__main__":
    unittest.main()
