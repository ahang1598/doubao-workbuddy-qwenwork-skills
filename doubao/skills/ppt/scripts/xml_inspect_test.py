from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import xml_inspect

NAMESPACE = "https://www.larkoffice.com/sml/2.0"


class XmlInspectCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.input_path = Path(self.temp_dir.name) / "presentation.xml"

    def write_slides(self, slides: str) -> None:
        self.input_path.write_text(
            f'<presentation xmlns="{NAMESPACE}" width="960" height="540">{slides}</presentation>',
            encoding="utf-8",
        )

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(Path(xml_inspect.__file__).resolve()), "--input", str(self.input_path), *args],
            capture_output=True,
            check=False,
            text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )

    def content(self, *args: str) -> str:
        completed = self.run_cli("--mode", "content", *args)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return completed.stdout

    def report(self, mode: str = "summary", *args: str) -> dict:
        completed = self.run_cli("--mode", mode, *args)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return json.loads(completed.stdout)

    def test_output_cannot_overwrite_input_or_an_alias(self) -> None:
        self.write_slides('<slide id="s"><data/></slide>')
        original = self.input_path.read_bytes()
        alias = self.input_path.with_name("alias.xml")
        os.link(self.input_path, alias)
        for mode, path in (("summary", self.input_path), ("content", alias), ("raw", self.input_path)):
            with self.subTest(mode=mode):
                result = self.run_cli("--mode", mode, "--output", str(path))
                self.assertEqual(self.input_path.read_bytes(), original)
                self.assertEqual(result.returncode, 2)
                self.assertIn("--output", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_single_slide_readback_without_namespace_does_not_invent_one(self) -> None:
        self.input_path.write_text(
            '<slide id="s"><data><table id="t"><tr><td><content><p>原文</p></content></td></tr></table>'
            "</data><note><content><p>备注</p></content></note></slide>",
            encoding="utf-8",
        )
        summary = self.report()
        self.assertEqual(summary["presentation"], {"slide_count": 1})
        self.assertEqual(summary["slides"][0]["text_preview"], "原文")
        self.assertTrue(summary["slides"][0]["has_notes"])
        self.assertNotIn("备注", str(summary))
        content = self.content("--slide-id", "s")
        self.assertIn('r1c1: "原文"', content)
        self.assertTrue(content.endswith('[note] "备注"\n'))
        raw = self.report("raw", "--slide-id", "s")
        self.assertEqual(raw["presentation"]["namespace"], "")
        self.assertNotIn("xmlns", raw["slides"][0]["raw_xml"])

    def test_namespace_exception_only_applies_to_bare_single_slide(self) -> None:
        for xml in ("<presentation><slide/></presentation>", '<slide xmlns="urn:other"/>'):
            self.input_path.write_text(xml, encoding="utf-8")
            for mode in ("summary", "content", "raw"):
                with self.subTest(mode=mode, xml=xml):
                    result = self.run_cli("--mode", mode)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("namespace", result.stderr)

    def test_raw_and_summary_use_same_title_and_sml_page_indices(self) -> None:
        self.write_slides(
            '<title>季度 &amp; 年度</title><ext:slide xmlns:ext="urn:other" id="s"/>'
            '<slide id="s"><data/></slide>  \n<slide id="next"><data/></slide>'
        )
        summary = self.report()
        raw = self.report("raw", "--slide-id", "s")
        self.assertEqual(
            summary["presentation"], {"title": "季度 & 年度", "width": "960", "height": "540", "slide_count": 2}
        )
        self.assertEqual(raw["presentation"]["slide_ids"], [s["slide_id"] for s in summary["slides"]])
        self.assertEqual(raw["presentation"]["title"], "季度 & 年度")
        self.assertEqual(raw["presentation"]["slide_ids"], ["s", "next"])
        self.assertEqual(raw["slides"][0]["index"], 1)
        self.assertTrue(raw["slides"][0]["raw_xml"].endswith("</slide>"))
        self.assertIn('## slide 1 id="s"', self.content("--slide-id", "s"))

    def test_unknown_encoding_is_a_cli_error(self) -> None:
        self.input_path.write_bytes(b'<?xml version="1.0" encoding="bogus-encoding"?><slide/>')
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("xml_inspect: error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_content_without_selection_returns_all_pages_in_document_order(self) -> None:
        self.write_slides(
            '<slide id="p2"><data><shape id="b2"><p>Second</p></shape></data></slide>'
            '<slide id="p1"><data><shape id="b1"><p>First</p></shape></data></slide>'
        )
        output = self.content()
        self.assertIn('## slide 1 id="p2"', output)
        self.assertIn('## slide 2 id="p1"', output)
        self.assertLess(output.index('id="p2"'), output.index('id="p1"'))
        self.assertIn("Second", output)
        self.assertIn("First", output)

    def test_selection_follows_requested_order_and_deduplicates_arguments(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape><p>First</p></shape></data></slide>'
            '<slide id="p2"><data><shape><p>Second</p></shape></data></slide>'
            '<slide id="p3"><data><shape><p>Excluded</p></shape></data></slide>'
        )
        output = self.content("--slide-id", "p2", "p1", "--slide-id", "p2")
        self.assertLess(output.index('id="p2"'), output.index('id="p1"'))
        self.assertEqual(output.count('## slide 2 id="p2"'), 1)
        self.assertNotIn("Excluded", output)

    def test_missing_or_ambiguous_selection_fails_without_partial_content(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape><p>First</p></shape></data></slide>'
            '<slide id="dup"><data/></slide><slide id="dup"><data/></slide>'
        )
        for mode in ("content", "raw"):
            for selected in ("missing", "dup"):
                with self.subTest(mode=mode, selected=selected):
                    completed = self.run_cli("--mode", mode, "--slide-id", "p1", selected)
                    self.assertEqual(completed.returncode, 2)
                    self.assertIn(selected, completed.stderr)
                    self.assertEqual(completed.stdout, "")

    def test_content_mode_with_single_slide_root(self) -> None:
        self.input_path.write_text(
            f'<slide xmlns="{NAMESPACE}" id="single"><data><shape id="body"><p>Only page</p></shape></data></slide>',
            encoding="utf-8",
        )
        output = self.content()
        completed = self.run_cli("--mode", "content", "--slide-id", "single")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.stdout, output)
        self.assertIn('## slide 1 id="single"', output)

    def test_long_text_and_separate_speaker_notes_are_complete(self) -> None:
        body = "正文" * 2000 + "正文最后指标40%"
        note = "演讲者备注" * 600 + "讲稿最后指标20%"
        self.write_slides(
            f'<slide id="p1"><data><shape id="body"><p>{body}</p></shape></data><note><p>{note}</p></note></slide>'
        )
        for args in ((), ("--slide-id", "p1")):
            output = self.content(*args)
            page, notes = output.split("\n[note] ")
            self.assertIn(body, page)
            self.assertNotIn("讲稿最后指标20%", page)
            self.assertEqual(json.loads(notes), note)
            self.assertNotIn("…", output)
        raw = self.run_cli("--mode", "raw", "--slide-id", "p1")
        self.assertEqual(raw.returncode, 0, raw.stderr)
        self.assertIn(note, json.loads(raw.stdout)["slides"][0]["raw_xml"])

    def test_mixed_text_and_line_breaks_keep_all_text_in_order(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape id="mixed"><content>'
            "前缀<p>Q1<br/>40% <span>营收</span></p>中间"
            "<p>次段 &quot;引号&quot;</p>后缀"
            "</content></shape></data></slide>"
        )
        output = self.content()
        self.assertIn('[shape id="mixed"]', output)
        ordered = ["前缀", "Q1", "40%", "营收", "中间", "次段", "后缀"]
        positions = [output.index(item) for item in ordered]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("Q140%", output)
        self.assertIn(r"Q1\n40%", output)
        self.assertIn(r"\"引号\"", output)

    def test_table_keeps_empty_cells_merges_and_explicit_colors(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><table id="table1"><tr>'
            '<td id="cell1" colSpan="2" rowSpan="2">'
            '<fill><fillColor color="rgb(10,20,30)"/></fill>'
            '<content color="rgb(200,210,220)"><p>  A  B  </p></content></td>'
            '<td id="empty"><content><p/></content></td></tr>'
            '<tr><td id="cell2"><content><p>40%</p></content></td></tr>'
            "</table></data></slide>"
        )
        output = self.content()
        self.assertIn('[table id="table1"]', output)
        first = next(line for line in output.splitlines() if "r1c1" in line)
        self.assertIn('id="cell1"', first)
        self.assertIn('colSpan="2"', first)
        self.assertIn('rowSpan="2"', first)
        self.assertIn("rgb(10,20,30)", first)
        self.assertIn("rgb(200,210,220)", first)
        self.assertIn("A  B", first)
        empty = next(line for line in output.splitlines() if 'id="empty"' in line)
        self.assertIn('""', empty)
        self.assertIn("40%", output)

    def test_summary_and_content_keep_text_boundaries_and_dynamic_fields(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape><content><p>1<span>2</span><tab/>34<br/><br/>56</p>'
            '<p>78</p><p>第<field type="slidenum"/>页 <field type="datetime"><span>周一</span></field></p>'
            "</content></shape><table><tr><td><content><p>90</p></content></td>"
            "<td><content><p>12</p></content></td></tr></table></data>"
            "<note><content><p>13</p><p>14</p></content></note></slide>"
        )
        page = self.report()["slides"][0]
        self.assertIn("12 34 56 78", page["text_preview"])
        self.assertIn("90 12", page["text_preview"])
        self.assertTrue(page["has_notes"])
        self.assertNotIn("13 14", page["text_preview"])
        self.assertIn(r'[note] "13\n14"', self.content())
        self.assertIn(r"12\t34\n\n56\n78\n第[field:slidenum]页 周一", self.content())

    def test_pretty_print_indentation_does_not_create_extra_breaks(self) -> None:
        self.write_slides(
            """<slide id="s"><data><shape><content>
              <p>
                <span>第一行</span>
                <br/>
                <span>第二行</span> <span>正文</span>
              </p>
              <p><tab/>缩进<br/></p>
            </content></shape></data></slide>"""
        )
        self.assertIn(r'"第一行\n第二行 正文\n\t缩进\n"', self.content())

    def test_chart_preserves_field_names_values_units_and_formats(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><chart id="c1">'
            "<chartTitle>季度营收</chartTitle><chartPlotArea>"
            '<chartPlot type="column"><chartLabels format="0%"/></chartPlot>'
            "</chartPlotArea><chartData><dim1>"
            '<chartField name="季度" valueType="string">Q1,Q2,Q3,Q4</chartField>'
            '</dim1><dim2><chartField name="营收" valueType="number" unit="万元">'
            "52,48,55,68<chartParsedValues>52,48,55,68</chartParsedValues>"
            "</chartField></dim2></chartData></chart></data></slide>"
        )
        output = self.content()
        self.assertIn('[chart id="c1"]', output)
        for expected in ("季度营收", "季度", "Q1,Q2,Q3,Q4", "营收", "52,48,55,68", "万元", "0%"):
            self.assertIn(expected, output)
        self.assertEqual(output.count("52,48,55,68"), 1)
        text = self.report()["slides"][0]["text_preview"]
        self.assertIn("Q1,Q2,Q3,Q4 52,48,55,68", text)
        self.assertEqual(text.count("52,48,55,68"), 1)

    def test_chart_preserves_empty_values_and_stack_semantics(self) -> None:
        self.write_slides(
            '<slide id="s"><data><chart><shadow/><chartPlotArea><chartPlot type="column">'
            '<chartExtra><chartStack percentage="true"/></chartExtra></chartPlot></chartPlotArea>'
            '<chartData><dim1><chartField name="月份">1,2,3</chartField></dim1><dim2>'
            '<chartField name="收入"><chartParsedValues>11</chartParsedValues><chartParsedValues/>'
            "<chartParsedValues>33</chartParsedValues></chartField></dim2></chartData></chart>"
            '<chart><chartPlotArea><chartPlot type="column"><chartExtra><chartStack/></chartExtra>'
            "</chartPlot></chartPlotArea><chartData/></chart></data></slide>"
        )
        output = self.content()
        values = [line.split(": ")[1] for line in output.splitlines() if "/chartParsedValues:" in line]
        self.assertEqual(values, ['"11"', '""', '"33"'])
        self.assertIn('  chartStack percentage="true"\n', output)
        self.assertIn("  chartStack\n", output)
        self.assertNotIn("未完整展开图表", output)

    def test_embedded_svg_and_per_slide_effect_ids_do_not_pollute_summary(self) -> None:
        self.write_slides(
            "".join(
                f'<slide id="p{i}"><data><group id="g{i}"><embed id="e{i}">'
                '<svg xmlns="http://www.w3.org/2000/svg"><defs><text id="legend">hidden</text></defs></svg>'
                '</embed><shape id="repeated"><content><p>正文</p></content></shape></group></data>'
                '<animation><timeline><effect id="fade"/></timeline></animation></slide>'
                for i in (1, 2)
            )
        )
        result = self.report()
        self.assertEqual(result["slides"][0]["text_preview"], "正文")
        warning = next(w for w in result["summary"]["warnings"] if "repeated" in w)
        self.assertNotIn("legend", warning)
        self.assertNotIn("fade", warning)
        output = self.content()
        self.assertNotIn("hidden", output)
        self.assertNotIn("截图", output)

    def test_effect_id_repeated_on_one_page_is_still_reported(self) -> None:
        self.write_slides(
            '<slide id="s"><data><shape refId="label"/></data><animation><timeline>'
            '<effect id="dup" targetRef="label" type="entrance-fade"/>'
            '<effect id="dup" targetRef="label" type="exit-fade"/>'
            "</timeline></animation></slide>"
        )
        self.assertTrue(any("dup" in warning for warning in self.report()["summary"]["warnings"]))

    def test_shared_media_is_indexed_for_the_whole_input_including_groups_and_fills(self) -> None:
        self.write_slides(
            '<slide id="s1"><data><img id="aa" src="first"/>'
            '<img id="logo" src="source-token" width="20"><crop x="1"/></img></data></slide>'
            '<slide id="s2"><data><img src="source-token" width="20" id="logo">\n <crop x="1"/>\n</img>'
            '<group id="g"><shape id="sh" type="ellipse"><fill><fillImg src="photo" alt="照片"/></fill>'
            "<content><p>说明</p></content></shape></group></data></slide>"
            '<slide id="s3"><data><table id="t"><tr><td><fill><fillImg src="photo"/></fill></td></tr></table>'
            "</data></slide>"
        )
        summary = self.report()
        self.assertEqual(summary["summary"]["warnings"], [])
        self.assertEqual(summary["summary"]["images"], 3)
        self.assertEqual(summary["summary"]["image_fills"], 2)
        self.assertEqual(summary["slides"][1]["counts"]["image_fills"], 1)
        self.assertEqual(
            summary["summary"]["media_usage"],
            {
                "unique_sources": 3,
                "shared_assets": {"A2": {"pages": [1, 2], "repeated_image_ids": ["logo"]}, "A3": {"pages": [2, 3]}},
            },
        )
        for out in (self.content(), self.content("--slide-id", "s3", "s2")):
            self.assertIn("logo img @A2 shared", out)
            self.assertIn('  sh ellipse fill=@A3 shared alt="照片" "说明"', out)
            self.assertIn('r1c1 fill=@A3 shared: ""', out)
            self.assertNotIn("source-token", out + str(summary))

    def test_shared_image_exception_preserves_real_duplicate_warnings(self) -> None:
        self.write_slides(
            "".join(
                f'<slide id="s{i}"><data>'
                f'<img id="moved" src="a" topLeftX="{i}"/>'
                f'<img id="crop" src="b"><crop x="{i}"/></img>'
                f'<img id="changed" src="c{i}"/><img id="empty"/>'
                '<img id="twice" src="d"/><img id="twice" src="d"/>'
                '<img id="clash" src="e"/><shape id="clash"><p>T</p></shape>'
                "</data></slide>"
                for i in [1, 2]
            )
        )
        result = self.report()["summary"]
        duplicate = next(w for w in result["warnings"] if "重复 id" in w)
        for key in ("moved", "crop", "changed", "empty", "twice", "clash"):
            self.assertIn(key, duplicate)
        self.assertNotIn("repeated_image_ids", str(result["media_usage"]))

    def test_single_slide_media_and_decorations_with_no_namespace(self) -> None:
        self.input_path.write_text(
            '<slide id="s"><data><img id="i" src="foo"/><shape type="rect" id="r">'
            '<fill><fillImg src="bar"/></fill></shape><shape id="d" type="ellipse"/></data></slide>',
            encoding="utf-8",
        )
        result = self.report()["summary"]
        self.assertEqual(result["image_fills"], 1)
        self.assertEqual(result["media_usage"], {"unique_sources": 2, "shared_assets": {}})
        output = self.content()
        self.assertIn("i img @A1", output)
        self.assertIn("r rect fill=@A2", output)
        self.assertIn("# decorations: ellipse×1 d", output)
        self.assertNotIn("canvas", output)

    def test_theme_background_is_overridden_by_slide_fill(self) -> None:
        self.write_slides(
            '<theme><background><fillImg src="theme"/></background></theme>'
            '<slide id="a"><data/></slide>'
            '<slide id="b"><style><fill><fillColor color="red"/></fill></style><data/></slide>'
            '<slide id="c"><style><fill><fillImg src="local"/></fill></style><data/></slide>'
            '<slide id="d"><data/></slide>'
        )
        summary = self.report()["summary"]
        self.assertEqual(summary["image_fills"], 3)
        self.assertEqual(summary["media_usage"]["shared_assets"], {"A1": {"pages": [1, 4]}})
        self.assertEqual(self.content().count("# background @A1 shared"), 2)
        self.assertNotIn("# background", self.content("--slide-id", "b"))
        self.assertIn("# background @A2", self.content("--slide-id", "c"))

    def test_compact_layout_keeps_applied_sizes_and_distinguishes_arrows(self) -> None:
        self.write_slides(
            '<slide id="s"><data><shape id="label" type="text" topLeftX="-4.2" topLeftY="2.9" width="31" height="48">'
            '<content fontSize="16"><p><span fontSize="32">标题</span></p>'
            '<p><span fontSize="14">副标题<span fontSize="22"><field type="slidenum"/></span></span></p>'
            '</content></shape><shape id="weird" type="text" topLeftX="inf" topLeftY="0" width="42" height="42">'
            '<content fontSize="nan"><p>正文</p></content></shape><line id="arrow"><endArrow type="arrow"/></line>'
            '<shape type="rect" id="one"/><shape type="rect" id="two"/></data></slide>'
        )
        output = self.content()
        self.assertIn("# canvas 960x540", output)
        self.assertIn(r'label text [-4,3,31,48] 32/14/22 "标题\n副标题[field:slidenum]"', output)
        self.assertIn('weird text "正文"', output)
        self.assertIn('[line id="arrow"]', output)
        self.assertIn("# decorations: rect×2 one two", output)

    def test_lists_keep_item_boundaries_and_native_numbering_scopes(self) -> None:
        self.write_slides(
            '<slide id="s"><data><shape type="text"><content autoStartAt="7">'
            '<ul><li><p>A</p></li><li><p list="none">B</p></li><li><p bulletChar="★">C</p></li></ul>'
            '<ol autoStartAt="4"><li><p>D</p></li><li index="9"><p autoStartAt="20">E</p></li><li><p>F</p></li></ol>'
            '<p list="number">G</p><ol><li index="10"><p>H</p></li><li><p>I</p></li></ol></content></shape>'
            '<shape><content list="number" autoStartAt="5"><p>J</p><p level="2">K</p><p level="2">L</p>'
            '<p>M</p><p level="2">N</p></content></shape></data></slide>'
        )
        output = self.content()
        self.assertIn(r'"- A\nB\n★ C\n4. D\n20. E\n4. F\n7. G\n10. H\n11. I"', output)
        self.assertIn(r'"5. J\n[level=2] 5. K\n[level=2] 6. L\n6. M\n[level=2] 5. N"', output)
        self.assertEqual(self.report()["slides"][0]["text_preview"], "A B C D E F G H I | J K L M N")

    def test_nontext_objects_remain_visible_without_svg_path_or_decoration_styles(self) -> None:
        self.write_slides(
            '<slide id="p1"><data>'
            '<embed id="svg1"><svg xmlns="http://www.w3.org/2000/svg">'
            "<style>.hiddenCss{fill:red;}</style><defs><text>hidden legend</text></defs>"
            '<path d="M0 0H48V48H0Z"/></svg></embed>'
            '<undefined id="unknown1" type="chart_refer_host_perm"/>'
            '<img id="image1"/><icon id="icon1"/><line id="line1"/>'
            '<shape id="decor" type="rect" width="123.456" fontSize="22">'
            '<fill><fillColor color="rgb(91,92,93)"/></fill></shape>'
            '<customObject id="custom1"/></data></slide>'
        )
        output = self.content()
        for tag, block_id in (
            ("embed", "svg1"),
            ("undefined", "unknown1"),
            ("icon", "icon1"),
            ("customObject", "custom1"),
        ):
            self.assertRegex(output, rf'\[{tag} id="{block_id}"(?:\s[^\]\n]*)?\]')
        self.assertIn('type="chart_refer_host_perm"', output)
        self.assertIn("image1 img @?", output)
        self.assertIn("# decorations: line×1 line1, rect×1 decor", output)
        self.assertIn("raw", output.lower())
        self.assertNotIn("M0 0H48V48H0Z", output)
        self.assertNotIn("rgb(91,92,93)", output)
        self.assertNotIn("123.456", output)
        self.assertNotIn("hiddenCss", output)
        self.assertNotIn("hidden legend", output)

    def test_unrecognized_table_and_chart_are_not_silently_empty(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><table id="t1"><rows><cell>表格数据40%</cell></rows></table>'
            '<chart id="c1"><data>图表数据20%</data></chart></data></slide>'
        )
        output = self.content()
        for expected in ('[table id="t1"]', '[chart id="c1"]', "表格数据40%", "图表数据20%", "raw XML"):
            self.assertIn(expected, output)

    def test_content_output_saves_text_and_reports_success_json(self) -> None:
        self.write_slides('<slide id="p1"><data><shape><p>保存正文</p></shape></data></slide>')
        output_path = Path(self.temp_dir.name) / "subdir" / "content.txt"
        completed = self.run_cli("--mode", "content", "--output", str(output_path))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        report = json.loads(completed.stdout)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["mode"], "content")
        self.assertEqual(report["output_slide_count"], 1)
        self.assertIn("保存正文", output_path.read_text(encoding="utf-8"))

    def test_summary_keeps_json_interface_and_marks_truncated_previews(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape id="b1"><p>' + "长文" * 300 + "</p></shape>"
            '<embed id="svg1"/><undefined id="u1"/></data><note>' + "备注" * 300 + "</note></slide>"
            '<slide id="p2"><data><shape><p>短文</p></shape></data></slide>'
        )
        completed = self.run_cli()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["mode"], "summary")
        self.assertEqual(result["presentation"]["slide_count"], 2)
        self.assertEqual(result["schema_version"], "2.0")
        self.assertFalse({"selection", "selected_blocks", "usage_hints"} & result.keys())
        self.assertNotIn("slide_ids", result["presentation"])
        page = result["slides"][0]
        self.assertEqual(page["counts"], {"blocks": 3, "text_blocks": 1, "embeds": 1, "undefined": 1})
        self.assertFalse({"tag_counts", "note_preview", "note_preview_truncated"} & page.keys())
        self.assertTrue(page["text_preview_truncated"])
        self.assertTrue(page["has_notes"])
        self.assertFalse(result["slides"][1]["has_notes"])
        self.assertFalse(result["slides"][1]["text_preview_truncated"])
        self.assertEqual(len(page["text_preview"]), 160)
        self.assertIn("--mode content", str(result["summary"]["warnings"]))

    def test_group_members_are_counted_and_expanded(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><group id="g1"><undefined id="u1"/>'
            '<table id="t1"><tr><td><content><p>组内单元格</p></content></td></tr></table>'
            '<shape id="s1"><content><p>组内文字</p></content></shape></group>'
            '<shape id="s2"><content><p>组外文字</p></content></shape></data></slide>'
        )
        completed = self.run_cli()
        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        page = result["slides"][0]
        self.assertEqual(page["counts"]["blocks"], 2)
        self.assertEqual(page["counts"]["undefined"], 1)
        self.assertEqual(page["counts"]["tables"], 1)
        self.assertEqual(result["summary"]["shapes"], 2)
        self.assertEqual(page["counts"]["groups"], 1)
        self.assertTrue(any("<undefined>" in w for w in result["summary"]["warnings"]))

        output = self.content()
        self.assertIn('[group id="g1"]\n  [undefined id="u1"]', output)
        self.assertIn('  [table id="t1"]\n    r1c1: "组内单元格"', output)
        self.assertIn('  [shape id="s1"] "组内文字"', output)
        self.assertIn('[shape id="s2"] "组外文字"', output)

    def test_notes_do_not_leak_into_summary_or_other_pages(self) -> None:
        self.write_slides(
            '<slide id="p1"><data/><note>' + "演讲者备注" * 300 + "</note></slide>"
            '<slide id="p2"><data><shape><p>正文</p></shape></data><note><content><p>  </p></content></note></slide>'
        )
        result = self.report()
        self.assertNotIn("演讲者备注", str(result))
        self.assertEqual([s["has_notes"] for s in result["slides"]], [True, False])
        self.assertIsNone(result["slides"][0]["text_preview"])
        self.assertNotIn("[note]", self.content("--slide-id", "p2"))
        self.assertEqual(self.content().count("[note]"), 1)

    def test_all_modes_support_output_and_only_content_raw_support_selection(self) -> None:
        self.write_slides(
            '<slide id="p1"><data><shape><p>First</p></shape></data></slide>'
            '<slide id="p2"><data><shape><p>Second</p></shape></data></slide>'
            '<slide id="p3"><data><shape><p>Excluded</p></shape><undefined id="u3"/></data></slide>'
        )
        for mode in ("summary", "content", "raw"):
            for select in (False,) if mode == "summary" else (False, True):
                for save in (False, True):
                    with self.subTest(mode=mode, select=select, save=save):
                        args = ["--mode", mode]
                        expected = [(2, "p2"), (1, "p1")] if select else [(1, "p1"), (2, "p2"), (3, "p3")]
                        if select:
                            args += ["--slide-id", "p2", "p1", "--slide-id", "p2"]
                        output_path = Path(self.temp_dir.name) / "saved" / f"{mode}-{select}.out"
                        if save:
                            args += ["--output", str(output_path)]
                        completed = self.run_cli(*args)
                        self.assertEqual(completed.returncode, 0, completed.stderr)
                        output = completed.stdout
                        if save:
                            status = json.loads(output)
                            self.assertEqual(status["mode"], mode)
                            self.assertEqual(status["presentation_slide_count"], 3)
                            self.assertEqual(status["output_slide_count"], len(expected))
                            output = output_path.read_text(encoding="utf-8")
                        if mode == "content":
                            actual = [
                                (int(i), json.loads(sid))
                                for i, sid in re.findall(r"^## slide (\d+) id=(.+)$", output, re.MULTILINE)
                            ]
                        else:
                            report = json.loads(output)
                            self.assertEqual(report["mode"], mode)
                            self.assertEqual(report["presentation"]["slide_count"], 3)
                            actual = [(s["index"], s["slide_id"]) for s in report["slides"]]
                            if mode == "summary":
                                self.assertEqual(report["summary"]["blocks"], 4)
                                self.assertEqual(report["summary"]["undefined"], 1)
                            else:
                                self.assertEqual(report["selection"]["output_slide_count"], len(expected))
                                self.assertTrue(all("<slide" in s["raw_xml"] for s in report["slides"]))
                        self.assertEqual(actual, expected)

    def test_summary_is_default_and_rejects_page_selection(self) -> None:
        self.write_slides('<slide id="p1"><data/></slide><slide id="p2"><data/></slide>')
        default = self.run_cli()
        explicit = self.run_cli("--mode", "summary")
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(default.stdout, explicit.stdout)
        report = json.loads(default.stdout)
        self.assertEqual(report["mode"], "summary")
        self.assertEqual([s["slide_id"] for s in report["slides"]], ["p1", "p2"])
        output_path = Path(self.temp_dir.name) / "rejected.json"
        for mode_args in ((), ("--mode", "summary")):
            with self.subTest(mode_args=mode_args):
                completed = self.run_cli(*mode_args, "--slide-id", "p2", "--output", str(output_path))
                self.assertEqual(completed.returncode, 2)
                self.assertEqual(completed.stdout, "")
                self.assertIn("--slide-id", completed.stderr)
                self.assertIn("--mode content", completed.stderr)
                self.assertIn("--mode raw", completed.stderr)
                self.assertFalse(output_path.exists())

    def test_invalid_modes_and_removed_content_flags_fail_clearly(self) -> None:
        self.write_slides('<slide id="p1"><data/></slide>')
        for args in (("--mode", "invalid"), ("--content",), ("--content-only",)):
            with self.subTest(args=args):
                completed = self.run_cli(*args)
                self.assertEqual(completed.returncode, 2)
                self.assertEqual(completed.stdout, "")
                self.assertIn("--mode", completed.stderr)


class XmlInspectRawXmlTest(unittest.TestCase):
    def test_raw_xml_preserves_embed_inner_svg_namespace(self) -> None:
        script_path = Path(xml_inspect.__file__).resolve()
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "presentation.xml"
            input_path.write_text(
                """
                <presentation xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">
                  <slide id="p01">
                    <data>
                      <embed id="b01" width="48" height="48" topLeftX="10" topLeftY="10">
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">
                          <path d="M0 0H48V48H0Z"/>
                        </svg>
                      </embed>
                    </data>
                  </slide>
                </presentation>
                """,
                encoding="utf-8",
            )

            completed = subprocess.run(
                [sys.executable, str(script_path), "--input", str(input_path), "--mode", "raw", "--slide-id", "p01"],
                capture_output=True,
                check=False,
                text=True,
            )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        raw_xml = result["slides"][0]["raw_xml"]
        self.assertIn('<svg xmlns="http://www.w3.org/2000/svg"', raw_xml)
        self.assertIn("<path ", raw_xml)
        self.assertNotIn("<ns", raw_xml)
        self.assertNotIn(":svg", raw_xml)


if __name__ == "__main__":
    unittest.main()
