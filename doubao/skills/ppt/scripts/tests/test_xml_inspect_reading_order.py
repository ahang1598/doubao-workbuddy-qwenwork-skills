"""The reading views can reorder a slide. Its editable XML must keep the drawing order."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xml_inspect


def shape(name, x, y, width, height, text="", kind="text", size=20):
    body = (
        f'<content fontSize="{size}"><p>{text}</p></content>'
        if text
        else '<fill><fillColor color="rgb(230,230,230)"/></fill>'
    )
    return (
        f'<shape id="{name}" type="{kind}" topLeftX="{x}" topLeftY="{y}" width="{width}" height="{height}">'
        f"{body}</shape>"
    )


def cards(footer="页脚"):
    # Numbers straddle the top edges. The four titles are drawn in a separate pass.
    blocks = [
        shape("footer", 280, 480, 400, 30, footer, size=14),
        shape("corner", 780, 30, 150, 24, "右上角", size=14),
    ]
    titles = []
    for i in (2, 1, 4, 3):
        x, y = 60 + 215 * (i - 1), 150 if i % 2 else 175
        blocks.append(shape(f"box{i}", x, y, 195, 240, kind="round-rect"))
        blocks.append(shape(f"num{i}", x + 65, y - 24, 64, 64, f"{i:02}", "ellipse", 28))
        blocks.append(shape(f"part{i}", x + 45, y + 177, 105, 28, "PART"))
        titles.append(shape(f"title{i}", x + 15, y + 85, 165, 50, f"主题{i}"))
    return "".join(blocks + titles + [shape("heading", 300, 20, 360, 60, "目录", size=38)])


class XmlInspectReadingOrderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "deck.xml"

    def read(self, blocks):
        self.path.write_text(
            '<presentation xmlns="https://www.larkoffice.com/sml/2.0" width="960" height="540">'
            f'<slide id="page"><data>{blocks}</data></slide></presentation>',
            encoding="utf-8",
        )
        summary = xml_inspect.build_summary(self.path, *xml_inspect.parse_document(self.path))
        content, _, _ = xml_inspect.build_content(self.path, ["page"])
        return summary["slides"][0]["text_preview"], re.findall(r'^[^#\n]+ "([^"]+)"$', content, re.MULTILINE)

    def test_staggered_cards_are_read_column_by_column_in_both_views(self):
        preview, content = self.read(cards())
        expected = ["目录", "右上角"]
        for i in range(1, 5):
            expected.extend([f"{i:02}", f"主题{i}", "PART"])
        expected.append("页脚")
        self.assertEqual(content, expected)
        self.assertEqual(
            preview, "目录 | 右上角 | 01 主题1 PART | 02 主题2 PART | 03 主题3 PART | 04 主题4 PART | 页脚"
        )

    def test_badges_just_above_the_top_edge_stay_with_their_cards(self):
        # Lift badges 01 and 03 by 10 px. Their centers now sit 2 px above the frames.
        raised = cards().replace('topLeftY="126"', 'topLeftY="116"')
        self.assertEqual(self.read(raised), self.read(cards()))

    def test_single_column_starts_with_its_small_top_label(self):
        blocks = (
            shape("subtitle", 180, 250, 600, 44, "副标题")
            + shape("heading", 180, 150, 600, 72, "大标题", size=44)
            + shape("footer", 180, 440, 600, 30, "页脚", size=14)
            + shape("label", 20, 50, 120, 24, "章节标签", size=14)
        )
        preview, content = self.read(blocks)
        self.assertEqual(content, ["章节标签", "大标题", "副标题", "页脚"])
        self.assertEqual(preview, " | ".join(content))

    def test_single_row_under_a_title_reads_left_to_right(self):
        blocks = (
            shape("right", 530, 200, 300, 44, "右侧")
            + shape("left", 130, 200, 300, 44, "左侧")
            + shape("heading", 130, 50, 700, 72, "标题", size=38)
        )
        preview, content = self.read(blocks)
        self.assertEqual(content, ["标题", "左侧", "右侧"])
        self.assertEqual(preview.replace(" | ", " "), " ".join(content))

    def test_header_equation_interleaves_words_and_larger_operators(self):
        terms = ["观察", "+", "记录", "=", "证据"]
        blocks = cards()
        for i in reversed(range(len(terms))):
            blocks += shape(f"term{i}", 200 + i * 110, 86, 90, 32, terms[i], size=24 if i % 2 else 22)
        preview, content = self.read(blocks)
        self.assertEqual([word for word in content if word in terms], terms)
        self.assertLess(content.index("证据"), content.index("01"))
        self.assertIn(" ".join(terms), preview.replace(" | ", " "))

    def test_clipping_preserves_fractions_in_an_equation(self):
        terms = ["1/2", "+", "1/4", "=", "3/4"]
        blocks = cards("资料来源" * 80) + "".join(
            shape(f"term{i}", 200 + i * 110, 86, 90, 32, word, size=24 if i % 2 else 22) for i, word in enumerate(terms)
        )
        preview, _ = self.read(blocks)
        self.assertIn(" | ".join(terms), preview)

    def test_small_fraction_below_the_heading_is_content(self):
        blocks = cards("资料来源" * 80) + shape("fraction", 150, 90, 60, 24, "1/2", size=14)
        self.assertIn(" | 1/2 | ", self.read(blocks)[0])

    def test_left_page_counter_never_displaces_the_heading_when_clipped(self):
        blocks = cards().replace("右上角", "05 / 26").replace("目录", "今日课程安排")
        blocks = blocks.replace('topLeftX="780" topLeftY="30"', 'topLeftX="45" topLeftY="38"')
        for i in range(1, 5):
            blocks = blocks.replace(f"主题{i}", f"主题{i}" + "甲" * 28)
        preview, content = self.read(blocks)
        self.assertEqual(content[:2], ["05 / 26", "今日课程安排"])
        self.assertTrue(preview.startswith("今日课程安排 | "))
        for i in range(1, 5):
            self.assertIn(f"0{i} 主题{i}" + "甲" * 28, preview)

    def test_prominent_cover_title_precedes_two_rows_of_metadata(self):
        blocks = (
            shape("author", 120, 300, 320, 40, "授课教师", "rect")
            + shape("school", 120, 360, 320, 40, "学校", "rect")
            + shape("grade", 520, 300, 320, 40, "年级", "rect")
            + shape("date", 520, 360, 320, 40, "日期", "rect")
            + shape("heading", 80, 80, 800, 90, "公开课：观察身边的声音", "rect", 46)
        )
        preview, content = self.read(blocks)
        self.assertEqual(content[0], "公开课：观察身边的声音")
        self.assertTrue(preview.startswith(content[0]))
        self.assertEqual(content[1:], ["授课教师", "学校", "年级", "日期"])

    def test_unfilled_rectangles_follow_the_text_stack_but_filled_shapes_do_not(self):
        blocks = shape("body", 120, 240, 700, 50, "正文", "round-rect") + shape(
            "title", 120, 80, 400, 70, "标题", "rect", 32
        )
        self.assertEqual(self.read(blocks), ("标题 | 正文", ["标题", "正文"]))
        filled = blocks.replace("<content ", '<fill><fillColor color="red"/></fill><content ', 1)
        self.assertEqual(self.read(filled), ("正文 | 标题", ["正文", "标题"]))

    def test_large_faded_overlay_follows_foreground_without_losing_runs(self):
        gradient = "linear-gradient(90deg, rgba(40, 60, 90, 0.45) 0%, rgba(40, 60, 90, 0) 100%)"
        blocks = (
            shape("byline", 100, 340, 500, 30, "汇报人", size=14)
            + shape("accent", 150, 100, 400, 90, "<span>装饰</span>", size=70).replace(
                "<content ", f'<content color="{gradient}" '
            )
            + shape("title", 100, 150, 500, 90, "主标题", size=42)
            + shape("subtitle", 100, 235, 500, 40, "副标题")
        )
        preview, content = self.read(blocks)
        self.assertEqual(content, ["主标题", "副标题", "汇报人", "装饰"])
        self.assertEqual(preview, " | ".join(content))
        radial = blocks.replace("linear-gradient(90deg", "radial-gradient(circle at 50% 50%")
        self.assertEqual(self.read(radial), (preview, content))
        # A readable run or opaque gradient stop invalidates the background inference.
        for normal in (blocks.replace("<span>", '<span color="black">'), blocks.replace("0.45", "1")):
            self.assertEqual(self.read(normal)[1], ["汇报人", "装饰", "主标题", "副标题"])
        # Faded lettering with its own line remains at its actual position.
        self.assertEqual(
            self.read(blocks.replace('topLeftY="100"', 'topLeftY="12"'))[1], ["装饰", "主标题", "副标题", "汇报人"]
        )

    def test_effect_color_does_not_replace_foreground_color(self):
        for effect in ("shadow", "outline"):
            blocks = (
                shape("byline", 100, 340, 500, 30, "汇报人", size=14)
                + shape(
                    "heading", 150, 100, 400, 90, f'<{effect} color="rgba(40,60,90,0.25)">主标题</{effect}>', size=42
                )
                + shape("other", 100, 150, 500, 90, "另一段", size=20)
            )
            # These overlap with no evidence that the title itself is faint.
            self.assertEqual(self.read(blocks)[1], ["汇报人", "主标题", "另一段"])

    def test_short_and_long_card_titles_share_the_preview_before_body_text(self):
        blocks = shape("header", 40, 20, 800, 50, "三个步骤")
        titles = ["初步准备", "开展调查", "较长的标题" * 12]
        for i, title in enumerate(titles, 1):
            x = 30 + (i - 1) * 300
            blocks += (
                shape(f"frame{i}", x, 100, 275, 320, kind="rect")
                + shape(f"badge{i}", x + 20, 110, 100, 28, f"0{i}")
                + shape(f"title{i}", x + 20, 150, 235, 90, title)
                + shape(f"body{i}", x + 20, 250, 235, 155, "正文" * 120)
            )
        preview, content = self.read(blocks)
        self.assertLessEqual(len(preview), 160)
        self.assertEqual(preview, "三个步骤" + "".join(f" | 0{i} {title}…" for i, title in enumerate(titles, 1)))
        self.assertEqual(content.count("正文" * 120), 3)
        page = xml_inspect.build_summary(self.path, *xml_inspect.parse_document(self.path))["slides"][0]
        self.assertTrue(page["text_preview_truncated"])

    def test_unbalanced_text_does_not_consume_other_columns_or_cut_to_bare_numbers(self):
        blocks = cards().replace("主题1", "甲" * 300).replace("主题3", "乙" * 300)
        preview, content = self.read(blocks)
        self.assertLessEqual(len(preview), 160)
        for part in ["01 甲甲", "02 主题2 PART", "03 乙乙", "04 主题4 PART", "页脚"]:
            self.assertIn(part, preview)
        self.assertEqual(preview.count("…"), 2)
        self.assertIn("甲" * 300, content)
        self.assertIn("乙" * 300, content)

    def test_footer_notes_cannot_crowd_out_the_heading_or_numbered_titles(self):
        heading = "从日常观察到证据推理的三个课堂探究环节"
        blocks = shape("heading", 40, 20, 880, 60, heading, size=34)
        titles = ["提出可验证的关键问题", "整理不同场景的观察记录", "比较各组实验结果并归纳共同结论"]
        for i, title in enumerate(titles):
            x = 30 + i * 300
            blocks += (
                shape(f"frame{i}", x, 110, 280, 250, kind="rect")
                + shape(f"number{i}", x + 15, 125, 60, 35, f"0{i + 1}")
                + shape(f"title{i}", x + 15, 175, 250, 60, title)
                + shape(f"body{i}", x + 15, 250, 250, 80, "按小组分工完成任务并交流")
            )
        for i in range(5):
            note = f"资料来源{i + 1}：课堂实践活动观察记录与小组学习档案"
            blocks += shape(f"note{i}", 40, 380 + 25 * i, 830, 22, note, size=12)
        blocks += shape("page", 880, 500, 40, 22, "12", size=12)
        preview, content = self.read(blocks)
        self.assertLessEqual(len(preview), 160)
        self.assertIn(heading, preview)
        for i, title in enumerate(titles, 1):
            self.assertIn(f"0{i} {title}", preview)
        self.assertEqual(sum(text.startswith("资料来源") for text in content), 5)
        self.assertIn("12", content)

    def test_summary_truncates_after_ordering(self):
        footer = "末" * 300
        preview, content = self.read(cards(footer))
        self.assertEqual(content[0], "目录")
        self.assertEqual(content[-1], footer)
        full = "目录 | 右上角 | 01 主题1 PART | 02 主题2 PART | 03 主题3 PART | 04 主题4 PART | " + footer
        self.assertEqual(preview, full[:159] + "…")

    def test_clipped_cards_skip_page_counter_and_tiny_footer_fragment(self):
        blocks = cards("较长的课堂练习说明文字" * 5).replace("右上角", "05 / 26")
        blocks = blocks.replace('fontSize="14"><p>05 / 26', 'fontSize="21"><p>05 / 26')
        for i in range(1, 5):
            blocks = blocks.replace(f"主题{i}", f"主题{i}" + "甲" * 24)
        preview, content = self.read(blocks)
        self.assertEqual(preview, "目录" + "".join(f" | 0{i} 主题{i}" + "甲" * 24 + " PART" for i in range(1, 5)))
        self.assertIn("05 / 26", content)
        self.assertTrue(content[-1].startswith("较长的课堂练习"))
        self.assertTrue(self.read(cards().replace("右上角", "05 / 26"))[0].startswith("目录 | 05 / 26"))

    def test_raw_keeps_all_objects_in_drawing_order(self):
        blocks = cards()
        self.read(blocks)
        raw = xml_inspect.build_raw_slides_lxml(self.path, ["page"])["slides"][0]["raw_xml"]
        ids = [node.get("id") for node in ET.fromstring(raw).find("{*}data")]
        self.assertEqual(ids, re.findall(r'<shape id="([^"]+)"', blocks))

    def test_ambiguous_layouts_keep_the_xml_order(self):
        examples = {
            "overlap": shape("back", 200, 150, 300, 60, "底层") + shape("front", 170, 140, 300, 60, "前景"),
            "overlapping titles": shape("subtitle", 220, 300, 520, 36, "副标题")
            + shape("header", 220, 55, 520, 34, "章节")
            + shape("accent", 250, 130, 460, 96, "背景字")
            + shape("title", 180, 178, 600, 96, "前景标题"),
            "unframed columns": shape("a1", 60, 100, 340, 48, "左上")
            + shape("a2", 60, 250, 340, 48, "左下")
            + shape("b1", 500, 120, 340, 48, "右上")
            + shape("b2", 500, 270, 340, 48, "右下"),
            "aligned columns without a dominant title": shape("left1", 60, 150, 340, 50, "甲方案", "rect")
            + shape("left2", 60, 225, 340, 50, "甲说明", "rect")
            + shape("right1", 520, 150, 340, 50, "乙方案", "rect")
            + shape("right2", 520, 225, 340, 50, "乙说明", "rect")
            + shape("caption", 60, 50, 800, 50, "背景说明", "rect"),
            "missing position": shape("right", 600, 200, 220, 30, "右")
            + '<shape id="other" type="text"><content><p>未知</p></content></shape>'
            + shape("left", 50, 80, 220, 30, "左"),
            "crossing columns": cards()
            + shape("wide1", 80, 225, 800, 30, "跨栏甲")
            + shape("wide2", 80, 290, 800, 30, "跨栏乙"),
            "crossing with center inside card": cards() + shape("wide3", 200, 225, 260, 30, "跨栏丙"),
            "non-finite position": cards().replace('topLeftX="280"', 'topLeftX="NaN"'),
            "missing position on card": cards().replace('topLeftX="280"', ""),
            "overlapping frames": cards().replace('width="195"', 'width="225"'),
            "rotated text": cards().replace('id="num3"', 'id="num3" rotation="90"'),
        }
        for case, blocks in examples.items():
            with self.subTest(case=case):
                preview, content = self.read(blocks)
                source = re.findall(r"<p>([^<]+)</p>", blocks)
                self.assertEqual(content, source)
                self.assertEqual(preview, " | ".join(source))


if __name__ == "__main__":
    unittest.main()
