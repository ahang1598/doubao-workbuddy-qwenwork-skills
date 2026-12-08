"""Exercise the imported Exhibit library against the current PPT runtime."""

from xml.etree import ElementTree as ET

import pytest

from scripts.svg_lib.exhibit import Exhibit, columns, exhibit_help, frame, pie_of_pie
from scripts.svg_lib.exhibit._palette import roles


@pytest.mark.parametrize("topic", [None, "api", "standalone", "atomize", "columns"])
def test_exhibit_help_is_available(topic):
    assert len(exhibit_help(topic)) > 100


def test_exhibit_composes_a_page_with_native_chart_elements():
    page = frame("Quarterly sales grew", "Sales, USD thousands", source=["Company report"])
    exhibit = Exhibit(w=600, h=300, palette="mckinsey_blue")
    columns(exhibit, exhibit.body, ["Q1", "Q2", "Q3"], [("Sales", [10, 20, 30])], cagr=False)

    result = page.publish(ex=exhibit)

    assert result["ok"], result
    root = ET.fromstring(result["page_xml"])
    assert root.findall(".//{*}shape")
    assert not root.findall(".//{*}embed")
    content = " ".join(root.itertext())
    assert all(label in content for label in ("Quarterly sales grew", "Q1", "Q2", "Q3"))


def test_pie_hatches_survive_current_schema_validation():
    exhibit = Exhibit(w=880, h=330, palette="mckinsey_blue")
    pie_of_pie(exhibit, exhibit.body, [("门店", 46), ("线上", 38), ("批发", 16)],
               "线上", [("天猫", 60), ("京东", 22), ("抖音", 18)])

    fragment = exhibit.to_slide(40, 120)

    assert not exhibit._issues
    root = ET.fromstring(fragment)
    patterns = root.findall(".//{*}fillPattern")
    assert len(patterns) == 4
    assert all(pattern.get("type") == "wd-up-diag" for pattern in patterns)
    assert all(float(border.get("width", "1")) > 0 for border in root.findall(".//{*}border"))


@pytest.mark.parametrize("palette", ["mckinsey_blue", "claret_oxford", "exec_navy", "sage_review"])
def test_exhibit_palette_roles_are_available(palette):
    assert {"main", "accent", "second", "light", "deep", "neg"} <= roles(palette).keys()


def test_chart_svg_and_exhibit_removed_types_and_updated_contracts():
    import scripts.gen_svg_charts as charts
    import scripts.svg_lib.exhibit as ex_mod
    from scripts.svg_lib.exhibit import (
        Axes,
        Bar,
        Label,
        NAxes,
        bubbles,
        ibcs_bars,
        ibcs_columns,
        layered_area,
        row_table,
        shared_time,
        size_legend,
        waterfall,
    )

    for removed in ("gantt", "parallel_coords", "radar", "umap_cluster"):
        assert not hasattr(charts, f"make_{removed}")
        assert removed not in charts.chart_catalog()

    for removed in (
        "rank_table",
        "focus_panels",
        "tornado",
        "sensitivity",
        "small_multiples",
        "treemap",
        "wbr_trend",
        "pace",
    ):
        assert not hasattr(ex_mod, removed)
        with pytest.raises(KeyError):
            exhibit_help(removed)

    # Waterfall share ovals (ellipses) sit below x-axis category labels
    ex_wf = Exhibit(w=420, h=330, palette="mckinsey_blue", lang="zh")
    steps = [("total", "2024", 100), ("delta", "销量", 30), ("delta", "价格", 10), ("total", "2025", 140)]
    ax_wf = Axes.fit(ex_wf, ex_wf.body, 150, label_rows=3)
    ax_wf.grid()
    bands = ax_wf.bands(len(steps), pad=0.45)
    centers = [b[0] + b[1] / 2 for b in bands]
    waterfall(ax_wf, centers, bands[0][1], steps, share=True)
    ax_wf.xlabels(centers, [s[1] for s in steps])
    assert not ex_wf.check(verbose=False)
    wf_svg = ET.fromstring(ex_wf.tostring())
    ellipses = wf_svg.findall(".//{*}ellipse")
    assert len(ellipses) == 2
    assert all(float(e.get("rx")) > float(e.get("ry")) for e in ellipses)
    cat_y = next(float(t.get("y")) for t in wf_svg.findall(".//{*}text") if t.text == "销量")
    assert all(float(e.get("cy")) > cat_y for e in ellipses)
    assert "75%" in "".join(wf_svg.itertext())
    wf_frag = ex_wf.to_slide(40, 118)
    assert not ex_wf._issues
    wf_shapes = [s for s in ET.fromstring(wf_frag).findall(".//{*}shape") if s.get("type") == "ellipse"]
    assert len(wf_shapes) == 2
    assert all(float(s.get("width")) > float(s.get("height")) for s in wf_shapes)

    # Bubble size_legend uses plain text "圆圈大小代表数字大小" without legend circles
    ex_b = Exhibit(w=600, h=340, palette="mckinsey_blue", lang="zh")
    ax_b = NAxes.fit(ex_b, ex_b.body, (0, 80), (0, 100))
    ax_b.frame(xtitle="份额，%", ytitle="增速，%")
    bubbles(ax_b, [
        dict(x=20, y=30, size=100, label="A"),
        dict(x=45, y=60, size=300, label="B"),
        dict(x=65, y=80, size=50, label="C"),
    ])
    n_circles_before = len(ET.fromstring(ex_b.tostring()).findall(".//{*}circle"))
    size_legend(ex_b, ax=ax_b)
    b_svg = ET.fromstring(ex_b.tostring())
    assert len(b_svg.findall(".//{*}circle")) == n_circles_before
    assert "圆圈大小代表数字大小" in "".join(b_svg.itertext())
    assert not ex_b.check(verbose=False)

    # Bar default track=False (no grey track backdrop in shared_rows / action_plan)
    assert Bar("v").track is False
    ex_tbl = Exhibit(w=700, h=240, palette="mckinsey_blue", lang="zh")
    row_table(
        ex_tbl,
        ex_tbl.body,
        [dict(label="措施A", imp=40), dict(label="措施B", imp=30), dict(label="措施C", imp=20)],
        [Label("label"), Bar("imp", cumulative=True, domain=(0, 100))],
        total=dict(label="合计", imp=90),
    )
    tbl_svg = ex_tbl.tostring()
    assert ex_tbl.C["track"] not in tbl_svg

    # layered_area requires >2 points
    assert "两个点以上" in exhibit_help("layered_area")
    ex_la = Exhibit(w=600, h=300, palette="mckinsey_blue")
    with pytest.raises(ValueError, match="两个点以上"):
        layered_area(ex_la, ex_la.body, [2024, 2025], [("A", [10, 20])])

    # ibcs_columns & ibcs_bars show percentage variance only
    ex_ic = Exhibit(w=800, h=320, palette="mckinsey_blue", lang="zh")
    res_ic = ibcs_columns(ex_ic, ex_ic.body, ["1月", "2月", "3月"], [80, 90, 100], PL=[75, 95, 95], variance="PL")
    assert set(res_ic["panels"]) == {"pct"}

    ex_ib = Exhibit(w=800, h=300, palette="mckinsey_blue", lang="zh")
    res_ib = ibcs_bars(ex_ib, ex_ib.body, ["华东", "华南", "华北"], [120, 90, 70], PL=[100, 100, 65], variance="PL")
    assert len([c for c in res_ib["columns"] if type(c).__name__ == "Variance"]) == 1
    assert [c.pct for c in res_ib["columns"] if type(c).__name__ == "Variance"] == [True]

    # shared_time renders columns + lines in a single shared plot frame and keeps line labels close to their markers
    ex_st = Exhibit(w=880, h=340, palette="mckinsey_blue", lang="zh")
    res_st = shared_time(
        ex_st,
        ["2020", "2021", "2022", "2023", "2024", "2025"],
        ("收入", [24, 28, 33, 38, 44, 49]),
        [("我方毛利率", [24, 23, 21.5, 20, 19, 18]), ("同行均值", [21, 21, 20.5, 20.5, 20, 20])],
        band=(2, 5, "扩张提速期"),
        bottom_fmt=lambda v: f"{v:g}%",
    )
    assert res_st["top"] == res_st["bottom"]
    assert res_st["ax_top"].y == res_st["ax_bottom"].y and res_st["ax_top"].h == res_st["ax_bottom"].h
    for v in (24, 23, 21.5, 20, 19, 18):
        py = res_st["ax_bottom"].sy(v)
        tb = next(e for e in ex_st.reg if e["kind"] == "text" and e["tag"] == f"{v:g}%")
        assert abs((tb["box"][1] + tb["box"][3]) / 2 - py) <= 25
    ex_st.to_slide(40, 118)
    assert not ex_st._issues

    # Dense 4-digit year labels in narrow bands sample every k-th label without NameError
    ex_yr = Exhibit(w=260, h=240, palette="mckinsey_blue", lang="zh")
    ax_yr = Axes.fit(ex_yr, ex_yr.body, 100)
    cats_yr = [str(y) for y in range(2000, 2026)]
    bands_yr = ax_yr.bands(len(cats_yr))
    ax_yr.xlabels([b[0] + b[1] / 2 for b in bands_yr], cats_yr)
    assert any(t.startswith("’") for t in ET.fromstring(ex_yr.tostring()).itertext())

