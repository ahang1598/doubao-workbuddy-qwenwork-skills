"""Actual-output thresholds, conservative compaction and source/output mappings."""

from pathlib import Path
import math
import random
from tempfile import TemporaryDirectory
from unittest.mock import patch
import xml.etree.ElementTree as ET

from ._helpers import SvgTestCase
from ..atomize_svg_to_slide import atomize_svg_to_slide, set_mapping, inspect_svg
from ..atomize_svg_to_slide import _compound
from ..atomize_svg_to_slide._geometry import path_segments
from ..atomize_svg_to_slide._bounds import path_bounds
from ..atomize_svg_to_slide._compound import graphic_count


class CompoundTest(SvgTestCase):
    canvas = (1000, 1000)

    @staticmethod
    def dots(n, *, offset=0, style='fill="#286A70"'):
        return "".join(
            f'<ellipse id="p{i + offset}" cx="{10 + (i + offset) % 50 * 16}" '
            f'cy="{10 + (i + offset) // 50 * 16}" rx="2" ry="1" {style}/>'
            for i in range(n)
        )

    def convert_report(self, body, threshold=None):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "input.svg"
            source.write_text(f'<svg viewBox="0 0 1000 1000">{body}</svg>')
            report = {}
            with patch.object(
                _compound, "GRAPHICS_THRESHOLD", threshold if threshold is not None else _compound.GRAPHICS_THRESHOLD
            ):
                xml = atomize_svg_to_slide(source, diagnostics=report)
                self.assertEqual(atomize_svg_to_slide(source), xml)
            return xml, list(ET.fromstring(xml).find("{*}data")), report

    def test_real_threshold_and_unchanged_bytes(self):
        threshold = 500
        for count in (threshold - 1, threshold, threshold + 1):
            with self.subTest(count=count):
                body = self.dots(count)
                original, _, _ = self.convert_report(body, count + 1)
                xml, nodes, report = self.convert_report(body)
                self.assertEqual(report["graphics"]["before"], count)
                if count <= threshold:
                    self.assertEqual(xml, original)
                    self.assertEqual(len(nodes), count)
                else:
                    group_size = _compound._MAX_GROUP_SIZE
                    self.assertEqual(len(nodes), math.ceil(count / group_size))
                    commands = [
                        command
                        for node in nodes
                        if node.get("type") == "custom"
                        for command in path_segments(node.get("path"))
                    ]
                    remainder = count % group_size
                    independent = 1 if remainder == 1 else 0
                    self.assertEqual(sum(op == "M" for op, _ in commands), count - independent)
                    self.assertEqual(sum(op == "Z" for op, _ in commands), count - independent)
                    self.assertNotIn("A", [op for op, _ in commands])
                    self.assertEqual(report["output_count"], len(nodes))
                    for atom in report["objects"]:
                        output = atom["outputs"][0]
                        self.assertLess(output["index"], len(nodes))
                        self.assertEqual(output.get("shared", False), nodes[output["index"]].get("type") == "custom")

    def test_unrecognized_paints_keep_source_order_across_threshold(self):
        overlapping = (
            '<line x1="5" y1="10" x2="15" y2="10"/>'
            '<rect x="5" y="5" width="10" height="10" fill="rgb(10 20 30)"/>'
        )
        for count in (500, 501):
            with self.subTest(count=count):
                _, nodes, report = self.convert_report(self.dots(count - 2) + overlapping)
                self.assertEqual(report["graphics"]["before"], count)
                line, rect = nodes[-2:]
                self.assertEqual(line.tag.rsplit("}", 1)[-1], "line")
                self.assertEqual(line.find("{*}border").get("color"), "none")
                self.assertEqual(rect.get("type"), "rect")
                self.assertEqual(rect.find("{*}fill/{*}fillColor").get("color"), "rgb(10 20 30)")

    def test_disconnected_lines_stay_open_and_do_not_split_back(self):
        body = "".join(
            f'<line x1="{10 + i * 15}" y1="20" x2="{15 + i * 15}" y2="20" stroke="#123456" stroke-width="0.5"/>'
            for i in range(8)
        )
        xml, nodes, report = self.convert_report(body, 3)
        self.assertEqual(report["graphics"]["before"], 8)
        self.assertEqual(report["graphics"]["after"], 1)
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0].get("type"), "custom")
        self.assertEqual(sum(op == "M" for op, _ in path_segments(nodes[0].get("path"))), 8)
        self.assertNotIn("Z", nodes[0].get("path"))
        self.assertNotIn("<line", xml)
        self.assertEqual(report["objects"][0]["native_count"], 1)

    def test_single_source_narrow_path_counts_actual_line_outputs(self):
        d = "M10 20 " + " ".join(f"L{15 + i * 5} 20" for i in range(8))
        body = f'<path id="segments" d="{d}" fill="none" stroke="#123456"/>'
        original, _, _ = self.convert_report(body, 20)
        xml, nodes, report = self.convert_report(body, 3)
        self.assertEqual(report["graphics"]["before"], 8)
        self.assertTrue(report["graphics"]["attempted"])
        self.assertLess(len(nodes), 8)
        self.assertEqual(report["graphics"]["before"], 8)

    def test_text_embeds_and_images_are_not_graphics(self):
        nodes = [
            ET.fromstring(s)
            for s in (
                '<shape type="text"/>',
                '<shape type="image"/>',
                "<image/>",
                "<embed><svg><line/><rect/></svg></embed>",
                '<shape type="custom"/>',
                "<line/>",
                "<polyline/>",
            )
        ]
        self.assertEqual(graphic_count(nodes), 3)
        body = self.dots(2) + '<text x="10" y="70">label</text><g opacity="0.4"><line x2="50" stroke="red"/></g>'
        _, nodes, report = self.convert_report(body, 2)
        self.assertEqual(len(nodes), 3)
        self.assertEqual([n.get("type", n.tag.rsplit("}", 1)[-1]) for n in nodes], ["custom", "text", "embed"])
        self.assertEqual(report["graphics"]["before"], 2)
        self.assertTrue(report["graphics"]["attempted"])

    def test_mixed_output_triggers_native_merge_before_svg_budget(self):
        body = self.dots(450) + "".join(
            f'<text x="{20 + i % 10 * 70}" y="{300 + i // 10 * 30}">label{i}</text>' for i in range(51)
        )
        _, nodes, report = self.convert_report(body)
        self.assertEqual(report["graphics"]["before"], 450)
        self.assertTrue(report["graphics"]["attempted"])
        self.assertEqual(report["budget"]["before"], 501)
        self.assertEqual(len(nodes), 55)
        self.assertEqual(sum(n.get("type") == "custom" for n in nodes), 4)
        self.assertEqual(sum(n.get("type") == "text" for n in nodes), 51)
        self.assertFalse(report["budget"]["svg_fallback"])

    def test_dense_overlap_lookup_is_bounded_without_losing_content(self):
        count = 1300
        body = "".join(
            f'<circle id="p{i}" cx="50" cy="50" r="3" fill="#286A70" opacity="0.5"/>' for i in range(count)
        )
        with patch.object(_compound, "_overlap", wraps=_compound._overlap) as overlap:
            _, nodes, report = self.convert_report(body)
        # convert_report verifies identical output with and without diagnostics.
        self.assertLessEqual(overlap.call_count, 2 * count * _compound._MAX_SPATIAL_CHECKS)
        self.assertEqual(len(nodes), 1)
        circles = nodes[0].findall(".//{*}circle")
        self.assertEqual([n.get("id") for n in circles], [f"p{i}" for i in range(count)])
        self.assertTrue(all(n.get("opacity") == "0.5" for n in circles))
        self.assertTrue(report["budget"]["svg_fallback"])

    def test_chart_overlap_queries_remain_complete_without_a_limit(self):
        spatial = _compound._SpatialIndex()
        box = (0, 0, 10, 10)
        for i in range(300):
            spatial.add(box, i)
        self.assertEqual(set(spatial.overlaps(box)), set(range(300)))
        self.assertIsNone(spatial.overlaps(box, _compound._MAX_SPATIAL_CHECKS))

    def test_text_style_and_opacity_are_order_boundaries(self):
        body = (
            self.dots(2)
            + '<text id="label" x="10" y="70">label</text>'
            + self.dots(2, offset=2)
            + self.dots(2, offset=4, style='fill="#FF0000"')
            + self.dots(2, offset=6, style='fill="#FF0000" opacity="0.5"')
        )
        _, nodes, report = self.convert_report(body, 2)
        self.assertEqual([n.get("type") for n in nodes], ["custom", "text", "custom", "custom", "custom"])
        self.assertEqual(nodes[-1].get("alpha"), "0.5")
        self.assertEqual(report["output_count"], 5)
        indices = {
            key: [o["index"] for o in atom["outputs"]] for atom in report["objects"] for key in atom["source_ids"]
        }
        self.assertEqual(indices["p0"], [0])
        self.assertEqual(indices["p1"], [0])
        self.assertEqual(indices["label"], [1])
        self.assertEqual(indices["p7"], [4])

    def test_overlapping_single_color_uses_disjoint_batches(self):
        body = "".join(f'<circle cx="{x}" cy="20" r="3" fill="#286A70" opacity="0.5"/>' for x in (10, 60, 10, 90))
        _, nodes, report = self.convert_report(body, 2)
        self.assertEqual(len(nodes), 2)
        self.assertEqual(nodes[0].get("path").count("Z"), 3)
        self.assertEqual(nodes[1].get("type"), "ellipse")
        self.assertTrue(all(n.get("alpha") == "0.5" for n in nodes))
        self.assertEqual(report["graphics"]["after"], 2)

    def test_noncommuting_overlap_keeps_source_order(self):
        body = "".join(
            f'<circle cx="{10 + i * 7}" cy="20" r="2" fill="#286A70" stroke="#000000" stroke-width="4"/>'
            for i in range(5)
        )
        original, _, _ = self.convert_report(body, 20)
        xml, _, report = self.convert_report(body, 2)
        self.assertEqual(xml, original)
        self.assertEqual(report["graphics"]["after"], 5)

    def test_line_caps_and_style_changes_preserved(self):
        for cap in ("butt", "round", "square"):
            with self.subTest(cap=cap):
                body = "".join(
                    f'<line x1="{10 + i * 30}" y1="20" x2="{20 + i * 30}" y2="20" '
                    f'stroke="#123456" stroke-width="2" stroke-linecap="{cap}"/>'
                    for i in range(4)
                )
                _, nodes, _ = self.convert_report(body, 2)
                self.assertEqual(len(nodes), 1)
                self.assertEqual(nodes[0].find("{*}border").get("lineCap"), cap)
                self.assertEqual(nodes[0].get("path").count("M"), 4)

    def test_expanded_marker_clip_and_use_keep_source_boundaries(self):
        special = (
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5">'
            '<path d="M0 0 L10 5 L0 10 Z"/></marker></defs>'
            '<line id="marked" x1="100" y1="100" x2="130" y2="100" stroke="#286A70" marker-end="url(#arrow)"/>',
            '<defs><clipPath id="clip"><rect x="100" y="100" width="20" height="20"/></clipPath></defs>'
            '<rect id="clipped" x="90" y="90" width="50" height="50" fill="#286A70" clip-path="url(#clip)"/>',
            '<defs><circle id="prototype" cx="100" cy="100" r="3" fill="#286A70"/></defs>'
            '<use id="instance" href="#prototype"/>',
        )
        for element in special:
            with self.subTest(element=element):
                body = self.dots(2) + element + self.dots(2, offset=2)
                _, nodes, report = self.convert_report(body, 2)
                self.assertEqual(nodes[0].get("type"), "custom")
                self.assertEqual(nodes[-1].get("type"), "custom")
                self.assertGreaterEqual(len(nodes), 3)
                self.assertNotEqual(
                    report["objects"][0]["outputs"][0]["index"], report["objects"][-1]["outputs"][0]["index"]
                )

    def test_reference_target_and_effect_remain_independent(self):
        body = (
            self.dots(2)
            + '<circle id="target" cx="100" cy="100" r="3" fill="#286A70"/>'
            + '<use href="#target" x="100"/>'
            + self.dots(2, offset=2)
        )
        _, nodes, report = self.convert_report(body, 2)
        target = next(o for o in report["objects"] if "target" in o["source_ids"])
        self.assertEqual(nodes[target["outputs"][0]["index"]].get("type"), "ellipse")
        body = self.dots(2) + '<g opacity="0.4">' + self.dots(2, offset=2) + "</g>" + self.dots(2, offset=4)
        _, nodes, _ = self.convert_report(body, 2)
        self.assertEqual([n.get("type", n.tag.rsplit("}", 1)[-1]) for n in nodes], ["custom", "embed", "custom"])

    def test_transformed_geometry_keeps_mapping(self):
        set_mapping(1000, 1000, 20, 30, 500, 700)
        body = '<g transform="translate(40 60) scale(2)">' + self.dots(4) + "</g>"
        _, original, _ = self.convert_report(body, 20)
        _, nodes, _ = self.convert_report(body, 2)
        self.assertEqual(len(nodes), 1)
        merged = nodes[0]
        # All original ellipse extrema remain inside the compound's mapped selection.
        x, y, w, h = (float(merged.get(k)) for k in ("topLeftX", "topLeftY", "width", "height"))
        for n in original:
            nx, ny, nw, nh = (float(n.get(k)) for k in ("topLeftX", "topLeftY", "width", "height"))
            self.assertLessEqual(x, nx)
            self.assertLessEqual(y, ny)
            self.assertGreaterEqual(x + w, nx + nw)
            self.assertGreaterEqual(y + h, ny + nh)

    def test_no_benefit_and_invalid_input_preserve_behavior(self):
        body = "".join(
            f'<circle cx="{10 + i * 20}" cy="20" r="2" fill="{color}"/>'
            for i, color in enumerate(("#000000", "#FFFFFF", "#FF0000", "#0000FF"))
        )
        original, _, _ = self.convert_report(body, 20)
        xml, _, report = self.convert_report(body, 2)
        self.assertEqual(xml, original)
        self.assertEqual(report["graphics"]["after"], 4)
        for body in ('<path d="M0 0 L"/>', '<circle r="oops"/>', '<use href="#missing"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.convert_report(body, 2)

    def test_read_once_and_inspect_selected_source_mapping(self):
        with TemporaryDirectory() as directory:
            filename = Path(directory) / "input.svg"
            filename.write_text("<svg>" + self.dots(4) + "</svg>")
            read = Path.read_text
            with (
                patch.object(_compound, "GRAPHICS_THRESHOLD", 2),
                patch.object(Path, "read_text", autospec=True, side_effect=read) as reader,
            ):
                report = inspect_svg(filename, object_ids=["p1", "p3"])
            self.assertEqual(sum(c.args[0] == filename for c in reader.call_args_list), 1)
            self.assertEqual(report["output_count"], 1)
            self.assertEqual(report["unmatched_ids"], [])
            self.assertTrue(all(a["outputs"][0]["index"] == 0 for a in report["objects"]))

    def test_chart_branch_keeps_existing_dispatch(self):
        with TemporaryDirectory() as directory:
            filename = Path(directory) / "chart.svg"
            filename.write_text('<svg data-chart-lib="1" viewBox="0 0 1000 1000">' + self.dots(4) + "</svg>")
            from .. import chart_split

            with (
                patch.object(_compound, "GRAPHICS_THRESHOLD", 2),
                patch.object(chart_split, "split_chart_svg", return_value="chart-result") as split,
            ):
                self.assertEqual(atomize_svg_to_slide(filename), "chart-result")
                split.assert_called_once()
                atomize_svg_to_slide(filename, diagnostics={})
                split.assert_called_once()

    def test_drawing_composition_and_relation_share_compaction(self):
        from ..svg_drawing import Drawing
        from ..atomize_svg_to_slide import compose_slide
        from ..atomize_svg_to_slide._compose import _atomize_drawing
        import gen_svg_relations

        drawing = Drawing(1000, 1000)
        for i in range(4):
            drawing.ellipse_at((20 + i * 30, 20), rx=2, ry=1, fill="#286A70", stroke="none")
        with patch.object(_compound, "GRAPHICS_THRESHOLD", 2):
            direct = drawing.to_slide(x=0, y=0, width=1000)
            composed_drawing = _atomize_drawing(drawing.to_svg(), 0, 0, 1000, 1000)
            # Template objects in the page stay intact; only the incoming fragment is compacted.
            page = '<slide xmlns="https://www.larkoffice.com/sml/2.0"><data><shape id="existing" type="rect" topLeftX="0" topLeftY="80" width="20" height="20"/></data></slide>'
            composed = compose_slide(page, composed_drawing)
            svg = '<svg viewBox="0 0 1000 1000">' + self.dots(4) + "</svg>"
            with patch.object(gen_svg_relations, "make_relation", return_value=svg):
                relation = gen_svg_relations.make_relation_atomized(
                    "al_fishbone", slide_x0=0, slide_y0=0, slide_w=1000, slide_h=1000
                )
        for fragment in (direct, composed_drawing, relation):
            nodes = list(ET.fromstring(fragment).find("{*}data"))
            self.assertEqual(len(nodes), 1)
            self.assertEqual(nodes[0].get("type"), "custom")
        nodes = list(ET.fromstring(composed).find("{*}data"))
        self.assertEqual(len(nodes), 2)
        self.assertEqual(nodes[0].get("id"), "existing")
        self.assertEqual(nodes[0].get("type"), "rect")

    def test_bounded_groups_preserve_randomly_ordered_geometry(self):
        locations = [(10 + i % 32 * 25, 10 + i // 32 * 25) for i in range(1025)]
        random.Random(42).shuffle(locations)
        for tag in ("ellipse", "rect", "line", "path"):
            with self.subTest(tag=tag):
                parts = []
                for x, y in locations:
                    if tag == "ellipse":
                        shape = f'<ellipse cx="{x}" cy="{y}" rx="2" ry="1" fill="#286A70"/>'
                    elif tag == "rect":
                        shape = f'<rect x="{x}" y="{y}" width="4" height="2" fill="#286A70"/>'
                    elif tag == "line":
                        shape = f'<line x1="{x}" y1="{y}" x2="{x + 4}" y2="{y + 2}" stroke="#286A70"/>'
                    else:
                        shape = f'<path d="M{x} {y} C{x} {y + 4} {x + 4} {y + 4} {x + 4} {y}" fill="none" stroke="#286A70"/>'
                    parts.append(shape)
                _, nodes, report = self.convert_report("".join(parts))
                self.assertEqual(report["graphics"]["before"], len(locations))
                self.assertEqual(len(nodes), math.ceil(len(locations) / _compound._MAX_GROUP_SIZE))
                starts = []
                for node in nodes:
                    if node.get("type") != "custom":
                        continue
                    commands = path_segments(node.get("path"))
                    self.assertLessEqual(sum(op == "M" for op, _ in commands), _compound._MAX_GROUP_SIZE)
                    dx, dy = float(node.get("topLeftX")), float(node.get("topLeftY"))
                    starts.extend((round(v[0] + dx, 8), round(v[1] + dy, 8)) for op, v in commands if op == "M")
                offset = -2 if tag == "ellipse" else 0
                expected = [(x + offset, y) for x, y in (locations if tag == "path" else locations[:-1])]
                self.assertEqual(len(starts), len(expected))
                for actual, wanted in zip(starts, expected):
                    self.assertEqual(actual, wanted)

    def test_basic_geometry_bounds_and_deferred_paths(self):
        for source in (
            self.dots(4),
            "".join(f'<rect x="{10 + i * 20}" y="20" width="4" height="2" fill="#286A70"/>' for i in range(4)),
            "".join(
                f'<line x1="{10 + i * 20}" y1="20" x2="{14 + i * 20}" y2="22" stroke="#286A70"/>' for i in range(4)
            ),
        ):
            with self.subTest(source=source):
                original, _, _ = self.convert_report(source, 20)
                with patch.object(
                    _compound, "path_bounds", side_effect=AssertionError("basic bounds must use emitted geometry")
                ):
                    _, nodes, _ = self.convert_report(source, 2)
                self.assertEqual(len(nodes), 1)
                # Nonmergeable alternating styles never construct arc paths.
                body = "".join(
                    f'<ellipse cx="{10 + i * 20}" cy="20" rx="2" ry="1" fill="{color}"/>'
                    for i, color in enumerate(("#000000", "#FFFFFF", "#FF0000", "#0000FF"))
                )
                original, _, _ = self.convert_report(body, 20)
                with patch.object(
                    _compound, "arc_to_cubics", side_effect=AssertionError("unmerged ellipses need no paths")
                ):
                    xml, _, _ = self.convert_report(body, 2)
                self.assertEqual(xml, original)

    def test_parsed_curve_bounds_match_text_and_do_not_reparse(self):
        for data in (
            "M10 20 L-10 40 Z",
            "M0 0 Q10 30 20 0",
            "M0 0 C0 30 30 30 30 0",
            "M10 20 A30 50 25 1 0 70 80",
            "M999 999 M0 0 L10 10 M-999 -999",
            "M0 0",
        ):
            with self.subTest(data=data):
                commands = list(path_segments(data))
                expected = path_bounds(data)
                from ..atomize_svg_to_slide import _bounds

                with patch.object(_bounds, "path_segments", side_effect=AssertionError("commands already parsed")):
                    self.assertEqual(path_bounds(commands), expected)
                    self.assertEqual(path_bounds(iter(commands)), expected)

    def test_large_disjoint_svg_has_bounded_intersection_work(self):
        import cProfile
        import pstats

        count = 1025
        profile = cProfile.Profile()
        profile.enable()
        _, nodes, report = self.convert_report(self.dots(count))
        profile.disable()
        calls = sum(values[1] for (_, _, name), values in pstats.Stats(profile).stats.items() if name == "_overlap")
        # Both diagnostics modes are exercised by convert_report; each insertion
        # checks at most the current group's members, regardless of SVG size.
        self.assertLessEqual(calls, count * (_compound._MAX_GROUP_SIZE - 1))
        self.assertEqual(report["graphics"]["after"], len(nodes))
        self.assertEqual(len(nodes), math.ceil(count / _compound._MAX_GROUP_SIZE))

    def test_alternating_disjoint_colors_are_batched(self):
        body = "".join(
            self.dots(1, offset=i, style='fill="' + ("#FF0000" if i % 2 else "#286A70") + '"') for i in range(600)
        )
        _, nodes, report = self.convert_report(body)
        self.assertEqual(report["graphics"]["before"], 600)
        self.assertLessEqual(len(nodes), 6)
        self.assertEqual(sum(n.get("path", "").count("Z") for n in nodes), 600)

    def test_dense_translucent_overlap_keeps_multiple_paint_passes(self):
        body = "".join(
            f'<circle cx="{10 + (i % 30 if i // 30 % 2 == 0 else 29 - i % 30) * 7}" cy="{10 + i // 30 * 7}" r="5" fill="#286A70" opacity="0.5"/>'
            for i in range(600)
        )
        _, nodes, report = self.convert_report(body)
        self.assertLess(len(nodes), 32)
        self.assertTrue(all(n.get("alpha") == "0.5" for n in nodes))
        represented = sum(n.get("path", "").count("Z") if n.get("type") == "custom" else 1 for n in nodes)
        self.assertEqual(represented, 600)

    def test_colored_overlap_retains_paint_dependencies(self):
        body = (
            '<rect id="front" x="10" y="10" width="80" height="80" fill="#FF0000"/>'
            + self.dots(4)
            + '<rect id="cover" x="10" y="10" width="80" height="80" fill="#0000FF"/>'
        )
        _, nodes, report = self.convert_report(body, 2)
        indices = {key: atom["outputs"][0]["index"] for atom in report["objects"] for key in atom["source_ids"]}
        self.assertLess(indices["front"], indices["p0"])
        self.assertLess(indices["p0"], indices["cover"])
        self.assertEqual(nodes[indices["front"]].get("type"), "rect")

    def test_explicit_evenodd_geometry_keeps_svg_fallback(self):
        elements = [
            '<path d="M10 10H80V80H10Z M20 20H70V70H20Z"/>',
            '<polygon points="10,10 80,10 80,80 10,80"/>',
            '<polyline points="10,10 80,10 80,80 10,80 10,10"/>',
            '<rect x="10" y="10" width="70" height="70"/>',
            '<circle cx="45" cy="45" r="35"/>',
            '<ellipse cx="45" cy="45" rx="35" ry="20"/>',
        ]
        for element in elements:
            with self.subTest(element=element):
                body = element.replace('/>', ' fill="#286A70" fill-rule="evenodd"/>')
                _, nodes, _ = self.convert_report(body)
                self.assertEqual(len(nodes), 1)
                self.assertTrue(nodes[0].tag.endswith("}embed"))
                self.assertEqual(len(nodes[0].findall('.//*[@fill-rule="evenodd"]')), 1)
