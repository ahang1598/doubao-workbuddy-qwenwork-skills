"""Business chart semantics at the direct SVG and slide-fragment entry points."""

import ast
import xml.etree.ElementTree as ET

import pytest

from scripts import gen_svg_charts as charts
from svg_lib import chart_split


@pytest.fixture(params=["direct", "slide"])
def render(request, monkeypatch):
    def draw(slug, **data):
        if request.param == "direct":
            svg = getattr(charts, "make_" + slug)(width=1000, height=600, **data)
        else:
            # Inspect the exact SVG passed to the normal editable-fragment conversion.
            rendered = []
            split = chart_split.split_chart_svg

            def capture(svg, **box):
                rendered.append(svg)
                return split(svg, **box)

            with monkeypatch.context() as m:
                m.setattr(chart_split, "split_chart_svg", capture)
                fragment = charts.chart_slide(slug, 0, 0, 1000, 600, **data)
                assert "<shape" in fragment
            (svg,) = rendered
        return ET.fromstring(svg)

    return draw


def marks(root, role):
    return root.findall(f'.//*[@data-role="{role}"]')


def test_close_scores_keep_precision_and_explain_local_domain(render):
    values = [0.7606, 0.8040, 0.8051, 0.8475]
    labels = ["规则基线", "轻量模型 A", "轻量模型 B", "全尺寸模型"]
    data = dict(categories=labels, series=[("ROC-AUC", values)], orientation="horizontal", show_values=True)
    expected = ["0.7606", "0.8040", "0.8051", "0.8475"]
    bars = render("grouped_bar", **data)
    assert [node.text for node in marks(bars, "bar-value")] == expected
    assert all(float(bar.get("data-start")) == 0 for bar in marks(bars, "bar"))
    with pytest.raises(ValueError, match="zero baseline.*coef_plot"):
        render("grouped_bar", **data, value_domain=(0.74, 0.86))
    points = render(
        "coef_plot", rows=[{"label": label, "estimate": v} for label, v in zip(labels, values)],
        value_min=0.74, value_max=0.86, reference=None, value_format=".4f", show_values=True,
    )
    assert [node.text for node in marks(points, "row-value")] == expected


def test_segment_growth_uses_actual_percentage_point_distances(render):
    values = [35, 19, 9, 3, 8]
    root = render(
        "grouped_bar",
        categories=["云服务(板块内)", "营销服务", "金融科技及企业服务", "增值服务", "总收入"],
        series=[{"name": "3Q26 同比增速", "values": values}],
        y_title="同比 %",
        y_unit="%",
    )
    (axis,) = marks(root, "categorical-chart")
    assert axis.get("data-orientation") == "vertical"
    assert ast.literal_eval(axis.get("data-domain"))[0] == 0
    bars = marks(root, "bar")
    assert [float(b.get("data-value")) for b in bars] == values
    for bar, value in zip(bars, values):
        assert float(bar.get("data-start")) == 0
        assert float(bar.get("height")) / float(bars[0].get("height")) == pytest.approx(value / 35, abs=1e-4)
    assert [t for t in root.itertext() if "同比" in t] == ["同比 %"]


@pytest.mark.parametrize("values", [[1, 2, 10], [1, 2, 11], [1, 2, 30], [1, 2, 31], [85, 94, 100], [91, 94, 96]])
def test_scale_thresholds_do_not_change_columns_or_period_order(render, values):
    labels = ["2025年", "2023年", "2024年"]
    root = render("grouped_bar", categories=labels, series=[("收入", values)], x_title="财年", x_unit="年")
    assert "财年 (年)" in root.itertext()
    bars = marks(root, "bar")
    assert [b.get("data-row-id") for b in bars] == labels
    assert [float(b.get("x")) for b in bars] == sorted(float(b.get("x")) for b in bars)
    assert all(float(b.get("data-start")) == 0 for b in bars)


@pytest.mark.parametrize("values", [[15, 20, 24], [0.15, 0.2, 0.24], [1.15, 1.2, 1.24]])
def test_ratio_label_does_not_supply_target(render, values):
    root = render("grouped_bar", categories=["1月", "2月", "12月"], series=[("Conversion ratio", values)])
    assert len(marks(root, "bar")) == 3 and not marks(root, "reference-line")


def test_two_series_keep_target_range_and_unit(render):
    root = render(
        "grouped_bar",
        categories=["A", "B", "C"],
        series=[("Revenue", [90, 65, 15]), ("Cost", [75, 40, 25])],
        value_domain=(0, 100),
        reference_lines=[{"value": 50, "label": "TARGET50"}],
        y_unit="亿元",
    )
    (axis,) = marks(root, "categorical-chart")
    assert ast.literal_eval(axis.get("data-domain")) == (0, 100)
    assert len(marks(root, "reference-line")) == 1 and len(marks(root, "bar")) == 6
    text = " ".join(root.itertext())
    assert all(label in text for label in ("TARGET50", "亿元", "Cost", "Revenue"))


@pytest.mark.parametrize("n,series_count", [(8, 3), (5, 5), (12, 2), (13, 2)])
def test_density_keeps_common_axis(render, n, series_count):
    root = render(
        "grouped_bar",
        categories=[f"W{i}" for i in range(n)],
        series=[(f"S{s}", list(range(s, n + s))) for s in range(series_count)],
    )
    assert len(marks(root, "bar")) == n * series_count


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
@pytest.mark.parametrize("stack,last", [("stacked", 120), ("percent", 100)])
def test_stacks_keep_equal_width_and_requested_measure(render, orientation, stack, last):
    root = render(
        "grouped_bar",
        categories=["Q1", "Q2"],
        series=[("A", [20, 80]), ("B", [10, 40])],
        stack=stack,
        orientation=orientation,
        multi_mode="bars",
    )
    bar = marks(root, "bar")
    assert len(bar) == 4 and not marks(root, "marimekko-cell")
    assert float(bar[-1].get("data-value")) == pytest.approx(last)
    assert len({b.get("width" if orientation == "vertical" else "height") for b in bar}) == 1


@pytest.mark.parametrize("n", [1, 2])
def test_signed_growth_and_zero_have_one_baseline(render, n):
    root = render(
        "grouped_bar",
        categories=["Q1", "Q2", "Q3"],
        series=[(f"S{i}", [35, -19, 0]) for i in range(n)],
        show_values=True,
        value_domain=(-25, 40),
    )
    bar = marks(root, "bar")
    assert len(bar) == 3 * n and all(float(b.get("data-start")) == 0 for b in bar)
    pos, neg, zero = bar[:3]
    assert float(pos.get("y")) + float(pos.get("height")) == pytest.approx(float(neg.get("y")), abs=0.002)
    assert float(zero.get("height")) == 0


@pytest.mark.parametrize(
    "mid,title,log", [(2, "Score", False), (1, "Score", False), (0, "Difference", False), (1, "HR", True)]
)
def test_forest_axis_matches_the_effect_measure(render, mid, title, log):
    data = dict(
        midline_value=mid,
        x_title=title,
        rows=[dict(label="A", estimate=1, ci_lo=0.5, ci_hi=2), dict(label="B", estimate=12, ci_lo=8, ci_hi=20)],
    )
    assert ET.tostring(render("forest", **data)) == ET.tostring(render("forest", **data, log_x=log))


@pytest.mark.parametrize(
    "variant", [None, "default_flat", "horizontal", "subtotal_bridge", "stacked_gradient", "cross_axis"]
)
def test_waterfall_reconciles_each_total_and_rejects_flipped_sign(variant):
    steps = [
        ("Start", 100, "total"),
        ("Volume", 20, "pos"),
        ("Subtotal", 120, "total"),
        ("Costs", -10, "neg"),
        ("End", 110, "total"),
    ]
    assert "<svg" in charts.make_waterfall(steps, variant=variant)
    for index, invalid in [(2, ("Subtotal", 130, "total")), (3, ("Costs", -10, "pos")), (4, ("End", 130, "total"))]:
        bad = steps.copy()
        bad[index] = invalid
        with pytest.raises(ValueError, match=invalid[0]):
            charts.make_waterfall(bad, variant=variant)


@pytest.mark.parametrize(
    "variant", [None, "default_flat", "rectangle_flat", "bar_lollipop", "nested_arrow", "pyramid_flat"]
)
def test_funnel_stage_identity_and_reentry(variant):
    for field in ("stage_labels", "stage_descriptions"):
        with pytest.raises(ValueError, match="count"):
            charts.make_funnel_classic([1000, 600, 200], variant=variant, **{field: ["A", "B"]})
    with pytest.raises(ValueError, match="increase"):
        charts.make_funnel_classic([1000, 600, 700], variant=variant)
    svg = charts.make_funnel_classic(
        [1000, 600, 700], ["Leads", "Qualified", "Re-entered"], variant=variant, allow_increase=True
    )
    assert all(label in svg for label in ("Leads", "Qualified", "Re-entered", "700"))

    # Standard cohort funnel uses the exhibit funnel layout: horizontal bars + connectors + "→ XX%" + biggest drop
    cohort_svg = charts.make_funnel_classic(
        [100000, 12000, 4500, 1700, 900],
        ["曝光", "点击", "加购", "下单", "复购"],
        variant=variant,
    )
    root = ET.fromstring(cohort_svg)
    assert len(root.findall('.//*[@data-role="bar"]')) == 5
    assert len(root.findall('.//*[@data-role="funnel-connector"]')) == 4
    text_all = " ".join(root.itertext())
    assert "→ 12%" in text_all and "最大流失" in text_all
