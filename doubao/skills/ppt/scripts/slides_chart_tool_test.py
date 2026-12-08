# Copyright (c) 2026 Lark Technologies Pte. Ltd.
# SPDX-License-Identifier: MIT
import json
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from slides_chart_tool import load_slides

SCRIPT = Path(__file__).with_name("slides_chart_tool.py")


def run_tool(*args: str) -> str:
    return subprocess.check_output([sys.executable, str(SCRIPT), *args], text=True)


class SlidesChartToolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.samples = {slide["id"]: slide["xml"] for slide in load_slides()}

    def test_guidance_matches_chart_type_and_preserves_other_settings(self) -> None:
        output = run_tool("get", "radar")
        note, _, xml = output.partition("-->\n")
        self.assertEqual(ET.fromstring(output).tag, "slide")
        self.assertEqual(xml, self.samples["radar"])
        self.assertEqual(note.count("\n- "), 2)
        for phrase in ("圆形网格", "实线", "本次新增或修改", "保留其余配置"):
            self.assertIn(phrase, note)
        for chart in ("line", "area", "combo", "minimal"):
            with self.subTest(chart=chart):
                self.assertIn("两张独立图表", run_tool("get", chart).partition("-->\n")[0])
        for chart in ("pie", "column", "bar", "bubble"):
            with self.subTest(chart=chart):
                self.assertEqual(run_tool("get", chart), self.samples[chart])

    def test_batch_returns_seven_distinct_rules_and_original_samples(self) -> None:
        charts = ("line", "area", "combo", "radar")
        output = run_tool("get", *charts, "line")
        note, _, xml = output.partition("-->\n")
        self.assertEqual(note.count("<!--"), 1)
        self.assertEqual(xml, "\n".join(self.samples[chart] for chart in charts))
        rules = [line for line in note.splitlines() if line.startswith("- ")]
        self.assertEqual(len(rules), 7)
        self.assertEqual(len(set(rules)), 7)
        for phrase in ("阶梯折线", "阶梯面积图", "面积图的虚线", "圆形网格", "两张独立图表", "雷达图的虚线", "sparkline"):
            self.assertIn(phrase, note)

    def test_sparkline_queries_return_an_editable_line_example(self) -> None:
        self.assertNotIn("sparkline", json.loads(run_tool("list")))
        line = run_tool("get", "line")
        for query in ("迷你图", "原生迷你图", "迷你图表", "sparkline"):
            with self.subTest(query=query):
                self.assertEqual(run_tool("get", query), line)


if __name__ == "__main__":
    unittest.main()
