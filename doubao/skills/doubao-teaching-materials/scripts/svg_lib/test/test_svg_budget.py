"""Large SVGs keep fidelity when native compaction cannot meet the output budget."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ..atomize_svg_to_slide import _compound, atomize_svg_to_slide, compose_slide, set_mapping
from ..atomize_svg_to_slide._config import _CFG
from ._helpers import SvgTestCase


class SvgBudgetTest(SvgTestCase):
    canvas = (1000, 1000)

    @staticmethod
    def overlaps(count):
        return "".join(
            f'<circle id="p{i}" cx="50" cy="50" r="20" fill="#{i + 1:06x}" opacity="0.5"/>' for i in range(count)
        )

    def convert(self, body, *, attrs='viewBox="0 0 1000 1000"'):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.svg"
            path.write_text(f"<svg {attrs}>{body}</svg>", encoding="utf-8")
            report = {}
            xml = atomize_svg_to_slide(path, diagnostics=report)
            self.assertEqual(atomize_svg_to_slide(path), xml)
        return xml, list(ET.fromstring(xml).find("{*}data")), report

    def test_large_colored_overlap_is_one_shared_svg(self):
        _, nodes, report = self.convert(self.overlaps(600))
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0].tag.rsplit("}", 1)[-1], "embed")
        circles = nodes[0].findall(".//{*}circle")
        self.assertEqual([n.get("id") for n in circles], [f"p{i}" for i in range(600)])
        self.assertTrue(all(n.get("opacity") == "0.5" for n in circles))
        self.assertEqual(report["output_count"], 1)
        self.assertEqual(report["budget"]["before"], 600)
        self.assertEqual(report["budget"]["after_merge"], 600)
        self.assertTrue(report["budget"]["svg_fallback"])
        for atom in report["objects"]:
            self.assertEqual(atom["decision"], "svg")
            self.assertEqual(atom["reason"], "output_budget")
            self.assertEqual(atom["native_count"], 0)
            self.assertEqual(atom["svg_count"], 1)
            self.assertEqual(atom["outputs"][0]["index"], 0)
            self.assertTrue(atom["outputs"][0]["shared"])

    def test_large_evenodd_paths_keep_holes_in_svg_budget(self):
        body = "".join(
            f'<path id="p{i}" d="M{10 + i % 40 * 20} {10 + i // 40 * 20}h12v12h-12Z m3 3h6v6h-6Z" '
            'fill="#286A70" fill-rule="evenodd"/>'
            for i in range(600)
        )
        xml, nodes, report = self.convert(body)
        paths = ET.fromstring(xml).findall('.//{*}path[@fill-rule="evenodd"]')
        self.assertLessEqual(len(nodes), _compound.OUTPUT_BUDGET)
        self.assertTrue(report["budget"]["svg_fallback"])
        self.assertEqual({p.get("id") for p in paths}, {f"p{i}" for i in range(600)})
        self.assertEqual(len(paths), 600)

    def test_small_svg_and_successful_compaction_stay_native(self):
        _, small, report = self.convert(self.overlaps(500))
        self.assertEqual(len(small), 500)
        self.assertFalse(report["budget"]["svg_fallback"])
        body = "".join(f'<circle cx="{10 + i % 40 * 20}" cy="{10 + i // 40 * 20}" r="2"/>' for i in range(600))
        _, compact, report = self.convert(body)
        self.assertEqual(len(compact), 5)
        self.assertTrue(all(n.get("type") == "custom" for n in compact))
        self.assertFalse(report["budget"]["svg_fallback"])

    def test_small_marked_group_keeps_native_output(self):
        body = '<circle cx="20" cy="20" r="2"/><text x="40" y="40">label</text>'
        original, _, _ = self.convert(body)
        grouped, _, _ = self.convert(f'<g data-atom-group="true">{body}</g>')
        self.assertEqual(grouped, original)

    @staticmethod
    def drawing_nodes(count, *, font_size=10):
        from ..svg_drawing import Drawing

        drawing = Drawing(1000, 1000)
        nodes = [
            drawing.box_at(
                (30 + i % 18 * 52, 30 + i // 18 * 70), f"N{i:03}", key=f"node{i}",
                font_size=font_size, padding=(5, 4), fill="white", stroke="black",
            )
            for i in range(count)
        ]
        for left, right in zip(nodes, nodes[1:]):
            drawing.line(left.port("right"), right.port("left"), stroke="black")
        return drawing

    def test_large_drawing_keeps_native_nodes_with_default_font(self):
        drawing = self.drawing_nodes(180)
        xml = self.atomize_body(document=drawing.to_svg())
        nodes = list(ET.fromstring(xml).find("{*}data"))
        native = [n for n in nodes if n.get("type") == "text"]
        self.assertLessEqual(len(nodes), 128)
        self.assertGreater(len(native), 0)
        self.assertLess(len(native), 180)
        labels = [n.text for n in ET.fromstring(xml).findall(".//{*}p") + ET.fromstring(xml).findall(".//{*}text")]
        self.assertCountEqual(labels, [f"N{i:03}" for i in range(180)])
        for node in nodes:
            if not node.tag.endswith("embed"):
                continue
            for group in node.findall(".//{*}g"):
                if re.fullmatch(r"node\d+", group.get("id", "")):
                    self.assertEqual(len(group.findall(".//{*}rect")), 1)
                    self.assertEqual(len(group.findall(".//{*}text")), 1)
        self.assertTrue(all(n.find("{*}content").get("fontFamily") == _CFG["default_font_family"] for n in native))
        self.assertTrue(all(n.get("font-family") == _CFG["default_font_family"] for n in ET.fromstring(xml).findall(".//{*}text")))

    def test_drawing_adjusted_text_falls_back_with_its_node(self):
        drawing = self.drawing_nodes(12, font_size=3)
        with patch.object(_compound, "GRAPHICS_THRESHOLD", 2), patch.object(_compound, "OUTPUT_BUDGET", 10):
            xml = self.atomize_body(document=drawing.to_svg())
        nodes = list(ET.fromstring(xml).find("{*}data"))
        embeds = [n for n in nodes if n.tag.endswith("embed")]
        self.assertLessEqual(len(nodes), 10)
        self.assertGreater(len(embeds), 1)
        self.assertFalse(any(n.get("type") == "text" for n in nodes))
        for node in embeds:
            for group in node.findall(".//{*}g"):
                if re.fullmatch(r"node\d+", group.get("id", "")):
                    self.assertEqual(len(group.findall(".//{*}rect")), 1)
                    self.assertEqual(len(group.findall(".//{*}text")), 1)
        self.assertCountEqual([n.text for n in ET.fromstring(xml).findall(".//{*}text")], [f"N{i:03}" for i in range(12)])
        self.assertTrue(all(n.get("font-size") == "3" for n in ET.fromstring(xml).findall(".//{*}text")))

    def test_many_local_svg_regions_keep_labels_and_native_title(self):
        from ..atomize_svg_to_slide import _budget

        groups = "".join(
            f'<g data-atom-group="true" transform="translate({i % 12 * 75} {i // 12 * 75})">'
            + self.overlaps(4).replace('id="p', f'id="g{i}p')
            + f'<text x="50" y="50" font-size="3">Node {i}</text></g>'
            for i in range(124)
        )
        _, nodes, report = self.convert(groups + '<text x="50" y="950" font-size="20">Title</text>')
        self.assertEqual(report["budget"]["svg_components"], _budget.EMBED_BUDGET)
        self.assertEqual(len(nodes), _budget.EMBED_BUDGET + 1)
        self.assertEqual(nodes[-1].get("type"), "text")
        self.assertEqual("".join(nodes[-1].itertext()), "Title")
        self.assertEqual([t.text for n in nodes for t in n.findall(".//{*}text")], [f"Node {i}" for i in range(124)])
        self.assertEqual(sum(len(n.findall(".//{*}circle")) for n in nodes), 124 * 4)

    def test_external_svg_retains_unmarked_text_fidelity(self):
        source = self.drawing_nodes(180).to_svg().replace(' data-drawing-lib="1"', '')
        xml = self.atomize_body(document=source)
        nodes = list(ET.fromstring(xml).find("{*}data"))
        self.assertFalse(any(n.get("type") == "text" for n in nodes))
        self.assertEqual(len(ET.fromstring(xml).findall(".//{*}text")), 180)

    def test_small_drawing_stays_native(self):
        source = self.drawing_nodes(12).to_svg()
        xml = self.atomize_body(document=source)
        nodes = list(ET.fromstring(xml).find("{*}data"))
        self.assertEqual(len(nodes), 35)
        self.assertEqual(sum(n.get("type") == "text" for n in nodes), 12)
        self.assertFalse(any(n.tag.endswith("embed") for n in nodes))

    def test_adjusted_text_falls_back_only_with_its_marked_group(self):
        left = '<g data-atom-group="true">' + self.overlaps(8) + '<text x="30" y="80" font-size="3">left</text></g>'
        right = '<g data-atom-group="true">' + self.overlaps(8).replace('id="p', 'id="q') + '<text x="30" y="90" font-size="3">right</text></g>'
        with patch.object(_compound, "GRAPHICS_THRESHOLD", 2), patch.object(_compound, "OUTPUT_BUDGET", 10):
            _, nodes, _ = self.convert(left + right)
        self.assertEqual(len(nodes), 2)
        for node, label in zip(nodes, ("left", "right")):
            self.assertEqual(len(node.findall(".//{*}circle")), 8)
            self.assertEqual([n.text for n in node.findall(".//{*}text")], [label])
            self.assertEqual(node.find(".//{*}text").get("font-size"), "3")

    def test_native_merge_does_not_cross_marked_group_boundaries(self):
        def group(start):
            return '<g data-atom-group="true">' + ''.join(
                f'<circle cx="{20 + i * 20}" cy="20" r="2" fill="red"/>' for i in range(start, start + 3)
            ) + '</g>'
        with patch.object(_compound, "GRAPHICS_THRESHOLD", 2):
            _, nodes, _ = self.convert(group(0) + group(3))
        self.assertEqual(len(nodes), 2)
        self.assertTrue(all(n.get("type") == "custom" for n in nodes))
        self.assertTrue(all(n.get("path").count("M") == 3 for n in nodes))

    def test_large_mindmap_stays_native_under_strict_mode(self):
        from gen_svg_relations import make_relation_atomized
        from ..relation.layouts.hub_fanout import HubFanoutParams
        from ..relation.presets.hero_embed_05_MP_mindmap_v2 import build_mp_tree

        hues = ["blue", "cinnamon", "green", "magenta", "olive", "rust", "orange", "gold_p"]
        leaves = [[f"{letter}{i:02}组" for i in range(1, 21)] for letter in "ABCDEFGH"]
        departments = [f"部门{letter}" for letter in "ABCDEFGH"]
        tree = build_mp_tree(
            root_label="示例事业群",
            branches=[(name, hue, "", "", labels) for name, hue, labels in zip(departments, hues, leaves)],
            kicker="", figure_title="", figure_caption="", source="",
            hub_kicker="", hub_stat="", hub_stat_note="", kpis=[],
        )
        for branch in tree.root.children:
            branch.extra["n_leaf_label"] = ""
        params = HubFanoutParams(
            hub_r=84, card_w=210, card_h=78, left_card_x=270, right_card_x=850,
            branch_row_h=600, leaf_w=150, leaf_h=24, leaf_row_h=26,
            leaf_x_offset_left=200, leaf_x_offset_right=200, leaf_card_gap=20, content_top_y=148,
        )

        def text(node):
            return ["".join(n.itertext()) for n in node.findall(".//{*}p") + node.findall(".//{*}text")]

        names = ["示例事业群", *departments, *(name for branch in leaves for name in branch)]

        strict_fragment = make_relation_atomized(
            "mp_mindmap", data=tree, params=params, strict_no_embed=True,
            slide_x0=368.56, slide_y0=20, slide_w=222.89, slide_h=500,
            font_family="PingFang SC, sans-serif",
        )
        strict_nodes = list(ET.fromstring(strict_fragment).find("{*}data"))
        self.assertNotIn("<embed", strict_fragment)
        strict_native_names = [name for node in strict_nodes if node.get("type") == "text" for name in text(node)]
        self.assertCountEqual(strict_native_names, names)

        fallback_fragment = make_relation_atomized(
            "mp_mindmap", data=tree, params=params, strict_no_embed=False,
            slide_x0=368.56, slide_y0=20, slide_w=222.89, slide_h=500,
            font_family="PingFang SC, sans-serif",
        )
        fallback_nodes = list(ET.fromstring(fallback_fragment).find("{*}data"))
        self.assertLessEqual(len(fallback_nodes), _compound.OUTPUT_BUDGET)
        self.assertIn("<embed", fallback_fragment)
        self.assertCountEqual([name for node in fallback_nodes for name in text(node)], names)

    def test_unmergeable_output_trigger_boundary(self):
        for count in (500, 501, 512):
            with self.subTest(count=count):
                _, nodes, report = self.convert(self.overlaps(count))
                self.assertEqual(len(nodes), count if count == 500 else 1)
                self.assertEqual(report["budget"]["svg_fallback"], count > 500)
                if count > 500:
                    self.assertEqual(len(nodes[0].findall(".//{*}circle")), count)

    def test_existing_embeds_count_towards_trigger(self):
        body = "".join(f'<g id="g{i}" opacity="0.5"><circle cx="{i}" cy="20" r="2"/></g>' for i in range(501))
        _, nodes, report = self.convert(body)
        self.assertEqual(len(nodes), 1)
        self.assertEqual(len(nodes[0].findall(".//{*}circle")), 501)
        self.assertEqual(report["graphics"]["before"], 0)
        self.assertTrue(report["budget"]["svg_fallback"])

    def test_existing_embeds_obey_independent_budget(self):
        from ..atomize_svg_to_slide import _budget

        for count in (_budget.EMBED_BUDGET, _budget.EMBED_BUDGET + 1):
            with self.subTest(count=count):
                body = "".join(f'<g opacity="0.5"><circle id="p{i}" cx="{i}" cy="20" r="2"/></g>' for i in range(count))
                _, nodes, report = self.convert(body)
                self.assertEqual(len(nodes), _budget.EMBED_BUDGET)
                self.assertEqual(report["budget"]["svg_fallback"], count > _budget.EMBED_BUDGET)
                ids = [p.get("id") for n in nodes for p in n.findall(".//{*}circle")]
                self.assertEqual(ids, [f"p{i}" for i in range(count)])

    def test_budget_boundary_and_text_content(self):
        with patch.object(_compound, "GRAPHICS_THRESHOLD", 2), patch.object(_compound, "OUTPUT_BUDGET", 3):
            _, nodes, report = self.convert(self.overlaps(3))
            self.assertEqual(len(nodes), 3)
            self.assertFalse(report["budget"]["svg_fallback"])
            _, nodes, report = self.convert(self.overlaps(3) + '<text id="label" x="80" y="80">A &amp; B</text>')
            self.assertEqual(len(nodes), 2)
            self.assertEqual(nodes[1].get("type"), "text")
            self.assertEqual("".join(nodes[1].itertext()), "A & B")
            label = next(a for a in report["objects"] if "label" in a["source_ids"])
            self.assertIn("font_policy", label["outputs"][0])

    def test_real_output_budget_boundary_after_native_merge(self):
        for expected in (127, 128, 129):
            with self.subTest(after_merge=expected):
                # Five disjoint circles per color become one native shape. All
                # inputs exceed 500, so this checks the final budget, not the trigger.
                count = expected * 5
                body = "".join(
                    f'<circle cx="{10 + i % 50 * 18}" cy="{10 + i // 50 * 18}" r="2" fill="#{i // 5 + 1:06x}"/>'
                    for i in range(count)
                )
                _, nodes, report = self.convert(body)
                self.assertEqual(report["budget"]["limit"], 128)
                self.assertEqual(report["budget"]["before"], count)
                self.assertEqual(report["budget"]["after_merge"], expected)
                if expected <= 128:
                    self.assertEqual(len(nodes), expected)
                    self.assertTrue(all(n.get("type") == "custom" for n in nodes))
                    self.assertFalse(report["budget"]["svg_fallback"])
                    self.assertEqual(sum(n.get("path").count("M") for n in nodes), count)
                else:
                    self.assertEqual(len(nodes), 128)
                    self.assertEqual(len(nodes[0].findall(".//{*}circle")), 10)
                    self.assertEqual(sum(n.get("type") == "custom" for n in nodes), 127)
                    self.assertTrue(report["budget"]["svg_fallback"])

    def test_fallback_contains_mergeable_and_unmergeable_content(self):
        mergeable = "".join(
            f'<circle id="dot{i}" cx="{100 + i % 40 * 20}" cy="{100 + i // 40 * 20}" r="2" fill="#286A70"/>'
            for i in range(600)
        )
        xml, nodes, report = self.convert(mergeable + self.overlaps(130))
        self.assertEqual(report["budget"]["after_merge"], 135)
        self.assertEqual(len(nodes), 6)
        self.assertTrue(all(n.get("type") == "custom" for n in nodes[:5]))
        circles = nodes[-1].findall(".//{*}circle")
        self.assertEqual([n.get("id") for n in circles], [f"p{i}" for i in range(130)])
        self.assertFalse(report["budget"]["whole_svg"])
        dot = next(a for a in report["objects"] if "dot0" in a["source_ids"])
        self.assertEqual(dot["decision"], "native")
        page = (
            '<slide xmlns="https://www.larkoffice.com/sml/2.0"><data>'
            '<shape id="existing" type="rect" topLeftX="0" topLeftY="800" width="20" height="20"/>'
            "</data></slide>"
        )
        composed = list(ET.fromstring(compose_slide(page, xml)).find("{*}data"))
        original = ET.fromstring(page).find("{*}data")[0]
        self.assertEqual(len(composed), 7)
        self.assertEqual(ET.tostring(composed[0]), ET.tostring(original))
        self.assertEqual(len(composed[-1].findall(".//{*}circle")), 130)

    def test_interleaved_complex_runs_keep_front_shape(self):
        dots = "".join(
            f'<circle cx="{100 + i % 40 * 20}" cy="{100 + i // 40 * 20}" r="2" fill="#286A70"/>' for i in range(600)
        )
        left = self.overlaps(130).replace('id="p', 'id="x')
        right = self.overlaps(130).replace('id="p', 'id="y')
        body = (
            dots + left + '<rect id="front" x="20" y="20" width="80" height="80" fill="white" stroke="black"/>' + right
        )
        _, nodes, report = self.convert(body)
        self.assertEqual(len(nodes), 8)
        self.assertEqual([n.tag.rsplit("}", 1)[-1] for n in nodes[-3:]], ["embed", "shape", "embed"])
        self.assertEqual(nodes[-2].get("type"), "rect")
        self.assertEqual([n.get("id") for n in nodes[-3].findall(".//{*}circle")], [f"x{i}" for i in range(130)])
        self.assertEqual([n.get("id") for n in nodes[-1].findall(".//{*}circle")], [f"y{i}" for i in range(130)])
        front = next(a for a in report["objects"] if "front" in a["source_ids"])
        self.assertEqual(front["decision"], "native")

    def test_noncontiguous_merge_sources_are_not_split(self):
        dots = "".join(
            f'<circle cx="{10 + i % 40 * 20}" cy="{10 + i // 40 * 20}" r="2" fill="{("red" if i % 2 else "blue")}"/>'
            for i in range(600)
        )
        _, nodes, _ = self.convert(dots + self.overlaps(130))
        self.assertEqual(sum(n.get("type") == "custom" for n in nodes), 6)
        self.assertEqual(len(nodes), 7)
        self.assertEqual(sum(n.get("path", "").count("Z") for n in nodes), 600)
        self.assertEqual(len(nodes[-1].findall(".//{*}circle")), 130)

    def test_wrapped_reference_keeps_its_rendered_target(self):
        body = (
            '<defs><filter id="paint"><feImage href="#target"/></filter></defs>'
            '<rect id="target" x="20" y="20" width="40" height="40" fill="red"/>'
            + "".join(f'<g id="host{i}" filter="url(#paint)"><circle cx="50" cy="50" r="2"/></g>' for i in range(513))
        )
        _, nodes, _ = self.convert(body)
        self.assertEqual(len(nodes), 1)
        self.assertIsNotNone(nodes[0].find('.//{*}rect[@id="target"]'))
        self.assertIsNotNone(nodes[0].find('.//{*}filter[@id="paint"]'))

    def test_wrapped_reference_keeps_ancestor_group_id(self):
        body = (
            '<defs><filter id="paint"><feImage href="#target"/></filter></defs>'
            '<g id="target" transform="translate(10 20)"><rect width="40" height="40" fill="red"/></g>'
            + "".join('<g filter="url(#paint)"><circle cx="50" cy="50" r="2"/></g>' for _ in range(513))
        )
        _, nodes, _ = self.convert(body)
        self.assertEqual(len(nodes), 1)
        target = nodes[0].find('.//{*}g[@id="target"]')
        self.assertIsNotNone(target)
        self.assertEqual(len(target.findall(".//{*}rect")), 1)
        self.assertEqual(len([n for n in nodes[0].iter() if n.get("id") == "target"]), 1)

    def test_many_merged_groups_keep_native_up_to_budget(self):
        body = "".join(
            f'<circle cx="{10 + i % 50 * 18}" cy="{10 + i // 50 * 18}" r="2" fill="#{i // 5 + 1:06x}"/>'
            for i in range(1040)
        )
        _, nodes, report = self.convert(body)
        self.assertEqual(report["budget"]["after_merge"], 208)
        self.assertEqual(len(nodes), 128)
        self.assertEqual(sum(n.get("type") == "custom" for n in nodes), 127)
        self.assertEqual(sum(n.get("path", "").count("Z") for n in nodes) + len(nodes[0].findall(".//{*}circle")), 1040)

    def test_chart_budget_keeps_native_labels_when_styles_match(self):
        from ..chart_split import split_chart_svg

        marks = "".join(f'<circle cx="{i % 30 * 20}" cy="{i // 30 * 10}" r="2"/>' for i in range(600))
        labels = "".join(
            f'<text x="{i % 20 * 40}" y="{400 + i // 20 * 25}" font-family="思源黑体" font-size="12">L{i}</text>'
            for i in range(128)
        )
        nodes = list(
            ET.fromstring(
                split_chart_svg('<svg viewBox="0 0 1000 1000">' + marks + labels + "</svg>", x=0, y=0, width=1000)
            ).find("{*}data")
        )
        self.assertEqual(len(nodes), 128)
        self.assertEqual(sum(n.get("type") == "text" for n in nodes), 126)
        self.assertEqual(sum(n.tag.rsplit("}", 1)[-1] == "embed" for n in nodes), 2)

    def test_budget_renders_only_final_selected_svg(self):
        from ..atomize_svg_to_slide import _budget

        body = "".join(
            f'<circle cx="{100 + i % 40 * 20}" cy="{100 + i // 40 * 20}" r="2" fill="#{i // 5 + 1:06x}"/>'
            for i in range(650)
        ) + self.overlaps(3)
        # Both ordinary and diagnostics conversions are checked by convert().
        with patch.object(_budget, "svg_component", wraps=_budget.svg_component) as render:
            _, nodes, report = self.convert(body)
        self.assertEqual(len(nodes), 128)
        self.assertEqual(report["budget"]["svg_components"], 1)
        self.assertEqual(render.call_count, 2)

    def test_independent_scopes_preserve_text_before_geometry(self):
        from ..atomize_svg_to_slide import _budget

        chunks, original = [], 0
        for _ in range(_budget.EMBED_BUDGET):
            scope = _budget.SvgScope("", [0, 0, 100, 100])
            for _ in range(125):
                node = ET.fromstring('<shape type="custom"/>')
                sources = tuple(_budget.SvgSource(ET.fromstring('<circle r="1"/>')) for _ in range(5))
                chunks.append(
                    _budget.Chunk(
                        '<shape type="custom"/>', [node], sources, tuple((original + i, 0) for i in range(5)), scope, 0
                    )
                )
                original += 5
        scope = _budget.SvgScope("", [0, 0, 100, 100])
        for _ in range(100):
            node = ET.fromstring('<shape type="text"/>')
            chunks.append(
                _budget.Chunk(
                    '<shape type="text"/>',
                    [node],
                    (_budget.SvgSource(ET.fromstring("<text/>")),),
                    ((original, 0),),
                    scope,
                    2,
                )
            )
            original += 1
        result = _budget.fit(chunks, _budget._wrap(chunks))
        self.assertLessEqual(sum(c.weight for c in result), 128)
        self.assertEqual(sum(n.get("type") == "text" for c in result if not c.svg for n in c.nodes), 100)

    def test_rotated_source_keeps_svg_orientation_when_wrapped(self):
        from ..atomize_svg_to_slide._geometry import parse_transform

        body = (
            '<g transform="rotate(35 50 50)">'
            + "".join(f'<ellipse cx="50" cy="50" rx="5" ry="2" fill="#{i + 1:06x}"/>' for i in range(513))
            + "</g>"
        )
        _, nodes, _ = self.convert(body)
        ellipses = [n for node in nodes for n in node.findall(".//{*}ellipse")]
        self.assertTrue(ellipses)
        self.assertTrue(all(abs(parse_transform(n.get("transform", "")).angle - 35) < 1e-6 for n in ellipses))

    def test_chart_uses_whole_svg_when_independent_layers_exceed_embed_budget(self):
        from ..atomize_svg_to_slide import _budget
        from ..chart_split import split_chart_svg

        count = _budget.EMBED_BUDGET + 1
        body = "".join(
            f'<circle id="c{i}" cx="20" cy="20" r="3"/><rect id="r{i}" x="10" y="10" width="20" height="20"/>'
            for i in range(count)
        )
        xml = split_chart_svg(f'<svg viewBox="0 0 100 100">{body}</svg>', x=0, y=0, width=100)
        nodes = list(ET.fromstring(xml).find("{*}data"))
        self.assertEqual(len(nodes), 1)
        self.assertTrue(nodes[0].tag.endswith("embed"))
        ids = [n.get("id") for n in nodes[0].iter() if n.get("id")]
        self.assertEqual(ids, [name for i in range(count) for name in (f"c{i}", f"r{i}")])

    def test_budget_notice_emitted_only_on_embed_compaction(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.convert('<rect x="10" y="10" width="20" height="20" fill="#286A70"/>')
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.convert(self.overlaps(520))
        self.assertEqual(out.getvalue(), "")
        self.assertIn("[svg_budget] 正常收敛：", err.getvalue())
        self.assertIn("（SVG embed 1）", err.getvalue())
        self.assertIn("完整保留在 embed 中（无缺失、无重复）", err.getvalue())
        self.assertIn("无需排查源码、逐项拆解 embed 或调参重试", err.getvalue())

        mergeable = "".join(
            f'<circle id="m{i}" cx="{100 + i % 40 * 20}" cy="{100 + i // 40 * 20}" r="2" fill="#286A70"/>'
            for i in range(600)
        )
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.convert(mergeable + self.overlaps(130))
        self.assertEqual(out.getvalue(), "")
        self.assertIn("原生 5 + SVG embed 1", err.getvalue())
        self.assertIn("互补保留在原生元素与 embed 中（无缺失、无重复）", err.getvalue())

        out, err = io.StringIO(), io.StringIO()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "strict.svg"
            path.write_text(f'<svg viewBox="0 0 1000 1000">{self.overlaps(520)}</svg>', encoding="utf-8")
            with redirect_stdout(out), redirect_stderr(err):
                atomize_svg_to_slide(path, allow_svg_fallback=False)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

    def test_chart_whole_compositing_is_not_split(self):
        from ..atomize_svg_to_slide import _budget
        from ..chart_split import split_chart_svg

        body = "".join(
            '<rect x="10" y="10" width="20" height="20" fill="red"/><circle cx="20" cy="20" r="2" fill="blue"/>'
            for _ in range(270)
        )
        svg = f'<svg viewBox="0 0 100 100" style=" opacity:0.4 ">{body}</svg>'
        with patch.object(_budget, "make_chunks", side_effect=AssertionError("Whole-chart fallback built local chunks")):
            xml = split_chart_svg(svg, x=0, y=0, width=100)
        nodes = list(ET.fromstring(xml).find("{*}data"))
        self.assertEqual(len(nodes), 1)
        self.assertEqual(len(nodes[0].findall(".//{*}rect")), 270)
        self.assertIsNotNone(nodes[0].find('.//{*}svg[@style=" opacity:0.4 "]'))

    def test_chart_text_paint_order_uses_whole_fallback(self):
        from ..chart_split import split_chart_svg

        body = "".join(
            '<text x="0" y="20" font-family="思源黑体" font-size="12">label</text><rect x="0" y="0" width="20" height="20" fill="red"/>'
            for _ in range(300)
        )
        nodes = list(
            ET.fromstring(split_chart_svg('<svg viewBox="0 0 100 100">' + body + "</svg>", x=0, y=0, width=100)).find(
                "{*}data"
            )
        )
        self.assertEqual(len(nodes), 1)
        self.assertEqual(len(nodes[0].findall(".//{*}text")), 300)
        self.assertEqual(len(nodes[0].findall(".//{*}rect")), 300)

    def test_chart_real_output_budget_boundary(self):
        from ..chart_split import split_chart_svg

        marks = "".join(
            f'<circle cx="{10 + i % 40 * 20}" cy="{10 + i // 40 * 20}" r="2" fill="#286A70"/>' for i in range(600)
        )
        for expected in (127, 128, 129):
            with self.subTest(chart_output=expected):
                labels = "".join(
                    f'<text x="{10 + i % 20 * 40}" y="{500 + i // 20 * 30}" font-size="12">label{i}</text>'
                    for i in range(expected - 1)
                )
                svg = '<svg data-chart-lib="1" viewBox="0 0 1000 1000">' + marks + labels + "</svg>"
                fragment = split_chart_svg(svg, x=0, y=0, width=1000)
                nodes = list(ET.fromstring(fragment).find("{*}data"))
                if expected <= 128:
                    self.assertEqual(len(nodes), expected)
                    self.assertEqual(sum(n.get("type") == "text" for n in nodes), expected - 1)
                else:
                    self.assertEqual(len(nodes), 2)
                    self.assertEqual(len(nodes[0].findall(".//{*}circle")), 600)
                    # Unspecified source fonts are mapped for native output. Keep
                    # all affected labels in one SVG rather than mixing fonts.
                    self.assertEqual(len(nodes[1].findall(".//{*}text")), 128)

    def test_fallback_reuses_drop_policies_and_definitions(self):
        _CFG.update(drop_bg=True, drop_text_below=12)
        body = (
            '<defs><linearGradient id="paint"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient></defs>'
            '<rect id="background" width="1000" height="1000" fill="white"/>'
            '<text id="tiny" x="10" y="20" font-size="4">omitted</text>'
            '<rect id="gradient" x="20" y="20" width="10" height="10" fill="url(#paint)"/>' + self.overlaps(600)
        )
        _, nodes, report = self.convert(body)
        self.assertEqual(len(nodes), 2)
        self.assertIn("linear-gradient", nodes[0].find("{*}fill/{*}fillColor").get("color"))
        ids = {n.get("id") for n in nodes[-1].iter()}
        self.assertNotIn("background", ids)
        self.assertNotIn("tiny", ids)
        gradient = next(a for a in report["objects"] if "gradient" in a["source_ids"])
        self.assertEqual(gradient["decision"], "native")
        for key in ("background", "tiny"):
            atom = next(a for a in report["objects"] if key in a["source_ids"])
            self.assertEqual(atom["decision"], "omitted")
            self.assertEqual(atom["outputs"], [])

    def test_wrapped_regions_keep_gradient_definitions(self):
        body = (
            '<defs><radialGradient id="paint"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></radialGradient></defs>'
            + "".join(
                f'<circle id="p{i}" cx="{i % 30 * 20}" cy="{i // 30 * 20}" r="4" fill="url(#paint)"/>'
                for i in range(513)
            )
        )
        _, nodes, _ = self.convert(body)
        self.assertEqual(len(nodes), 1)
        self.assertIsNotNone(nodes[0].find('.//{*}radialGradient[@id="paint"]'))
        self.assertEqual(len(nodes[0].findall(".//{*}circle")), 513)

    def test_mapping_and_library_marker_do_not_reexpand(self):
        set_mapping(1000, 1000, -30, -10, 500, 700)
        xml, nodes, _ = self.convert(
            '<g transform="translate(100 200)">' + self.overlaps(600) + "</g>",
            attrs='viewBox="100 200 1000 1000" data-drawing-lib="1"',
        )
        self.assertEqual(len(nodes), 1)
        composed = compose_slide('<slide xmlns="https://www.larkoffice.com/sml/2.0"><data></data></slide>', xml)
        self.assertEqual(len(ET.fromstring(composed).find("{*}data")), 1)
        self.assertNotIn("data-drawing-lib", composed)
        self.assertIn('data-lark-generated="1"', composed)
        sx, sy = float(nodes[0].get("topLeftX")), float(nodes[0].get("topLeftY"))
        self.assertLessEqual(sx, -30 + 130 * 0.5)
        self.assertLessEqual(sy, -10 + 230 * 0.7)

    def test_relation_strict_contract_is_preserved(self):
        import gen_svg_relations

        # Large pure-native relation skips budget SVG fallback in strict mode while keeping native path merging.
        unmergeable_svg = '<svg viewBox="0 0 1000 1000">' + self.overlaps(600) + "</svg>"
        with patch.object(gen_svg_relations, "make_relation", return_value=unmergeable_svg):
            strict_fragment = gen_svg_relations.make_relation_atomized("al_fishbone", strict_no_embed=True)
            fallback_fragment = gen_svg_relations.make_relation_atomized("al_fishbone", strict_no_embed=False)
        self.assertNotIn("<embed", strict_fragment)
        self.assertEqual(len(ET.fromstring(strict_fragment).find("{*}data")), 600)
        self.assertEqual(len(ET.fromstring(fallback_fragment).find("{*}data")), 1)
        self.assertIn("<embed", fallback_fragment)

        mergeable_svg = '<svg viewBox="0 0 1000 1000">' + "".join(
            f'<circle cx="{10 + i % 30 * 30}" cy="{10 + i // 30 * 30}" r="3" fill="#286A70"/>' for i in range(600)
        ) + "</svg>"
        with patch.object(gen_svg_relations, "make_relation", return_value=mergeable_svg):
            merged_fragment = gen_svg_relations.make_relation_atomized("al_fishbone", strict_no_embed=True)
        merged_nodes = list(ET.fromstring(merged_fragment).find("{*}data"))
        self.assertNotIn("<embed", merged_fragment)
        self.assertLess(len(merged_nodes), _compound.OUTPUT_BUDGET)
        self.assertTrue(all(node.get("type") == "custom" for node in merged_nodes))

        # Genuine fidelity embeds still fail strict_no_embed=True.
        fidelity_svg = (
            '<svg viewBox="0 0 1000 1000">'
            '<path d="M0 0 H100 V100 H0 Z M20 20 H80 V80 H20 Z" fill="#286A70" fill-rule="evenodd"/>'
            "</svg>"
        )
        with patch.object(gen_svg_relations, "make_relation", return_value=fidelity_svg):
            with self.assertRaisesRegex(RuntimeError, "strict_no_embed=False"):
                gen_svg_relations.make_relation_atomized("al_fishbone", strict_no_embed=True)

        # Direct atomizer flag disables budget SVG fallback without affecting diagnostics contract.
        with TemporaryDirectory() as directory:
            path = Path(directory) / "unmergeable.svg"
            path.write_text(unmergeable_svg, encoding="utf-8")
            report = {}
            xml = atomize_svg_to_slide(path, diagnostics=report, allow_svg_fallback=False)
        self.assertNotIn("<embed", xml)
        self.assertEqual(len(ET.fromstring(xml).find("{*}data")), 600)
        self.assertFalse(report["budget"]["svg_fallback"])
        self.assertEqual(report["budget"]["svg_components"], 0)

        # Chart-marked SVGs must also honor allow_svg_fallback=False identically with or without diagnostics,
        # including native-convertible shapes/lines that chart_split would otherwise place in SVG layers.
        chart_cases = [
            (
                "text_501",
                "".join(f'<text x="{i % 30 * 30}" y="{20 + i // 30 * 30}">label{i}</text>' for i in range(501)),
                501,
            ),
            ("circle_1", '<circle cx="50" cy="50" r="10" fill="#286A70"/>', 1),
            ("line_1", '<line x1="10" y1="10" x2="90" y2="90" stroke="#286A70" stroke-width="2"/>', 1),
            ("circle_600", self.overlaps(600), 600),
        ]
        with TemporaryDirectory() as directory:
            for case_name, body, expected_count in chart_cases:
                with self.subTest(chart_strict=case_name):
                    path = Path(directory) / f"chart_strict_{case_name}.svg"
                    path.write_text(f'<svg data-chart-lib="1" viewBox="0 0 1000 1000">{body}</svg>', encoding="utf-8")
                    strict_fast = atomize_svg_to_slide(path, allow_svg_fallback=False)
                    chart_report = {}
                    strict_diag = atomize_svg_to_slide(path, diagnostics=chart_report, allow_svg_fallback=False)
                    self.assertEqual(strict_fast, strict_diag)
                    self.assertNotIn("<embed", strict_fast)
                    nodes = list(ET.fromstring(strict_fast).find("{*}data"))
                    self.assertEqual(len(nodes), expected_count)
                    self.assertFalse(chart_report["budget"]["svg_fallback"])
                    self.assertEqual(chart_report["budget"]["svg_components"], 0)

    def test_chart_entry_applies_budget_without_reexpansion(self):
        from ..chart_split import split_chart_svg

        svg = (
            '<svg data-chart-lib="1" viewBox="0 0 1000 1000">'
            + "".join(f'<text x="{i % 30 * 30}" y="{20 + i // 30 * 30}">label{i}</text>' for i in range(501))
            + "</svg>"
        )
        fragment = split_chart_svg(svg, x=20, y=30, width=500, height=700)
        nodes = list(ET.fromstring(fragment).find("{*}data"))
        self.assertEqual(len(nodes), 1)
        self.assertEqual(len(nodes[0].findall(".//{*}text")), 501)
        self.assertNotIn("data-chart-lib", fragment)
        self.assertEqual(float(nodes[0].get("topLeftX")), 20)
        self.assertEqual(float(nodes[0].get("topLeftY")), 30)

    def test_chart_total_budget_preserves_source_order_and_resources(self):
        from ..chart_split import split_chart_svg

        body = "".join(
            f'<text id="t{i}" x="{i % 30 * 30}" y="{20 + i // 30 * 30}">label{i}</text>'
            f'<rect id="r{i}" x="{i % 30 * 30}" y="{i // 30 * 30}" width="10" height="10" fill="url(#paint)"/>'
            for i in range(300)
        )
        svg = (
            '<svg data-chart-lib="1" viewBox="0 0 1000 1000">'
            "<style>.unused {fill: red;}</style>"
            '<defs><linearGradient id="paint"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient></defs>'
            '<defs><circle id="unused" r="2"/></defs>' + body + "</svg>"
        )
        fragment = split_chart_svg(svg, x=0, y=0, width=1000)
        nodes = list(ET.fromstring(fragment).find("{*}data"))
        self.assertEqual(len(nodes), 1)
        ids = [n.get("id") for n in nodes[0].iter() if n.tag.rsplit("}", 1)[-1] in ("text", "rect")]
        self.assertEqual(ids, [key for i in range(300) for key in (f"t{i}", f"r{i}")])
        self.assertEqual(len(nodes[0].findall(".//{*}linearGradient")), 1)
        self.assertIsNotNone(nodes[0].find(".//{*}style"))

    def test_large_invalid_input_still_fails(self):
        for extra in ('<path d="M0 0 L"/>', '<use href="#missing"/>', "<script>alert(1)</script>"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.convert(self.overlaps(600) + extra)
