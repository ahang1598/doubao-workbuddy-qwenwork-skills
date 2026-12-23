"""Runnable dashboard compositions using synthetic data, not business templates.

python3 scripts/excel_dashboard_examples.py --output-dir ./examples
Use the source as a starting point and replace the data, formulas and sections.
"""

import argparse
from datetime import date
from pathlib import Path

try:
    from .excel_book import Book, Col
except ImportError:
    from excel_book import Book, Col


def _apply_sheet_order(book, names):
    """Order workbook tabs immediately so both direct callers and book.save() see the page first."""
    book.order(names)
    source = getattr(book.wb, "_excel_component_chart_source", None)
    ordered = [name for name in names if name in book.wb.sheetnames and book.wb[name] is not source]
    for position, name in enumerate(ordered):
        sheet = book.wb[name]
        book.wb.move_sheet(sheet, offset=position - book.wb.index(sheet))
    if source is not None:
        book.wb.move_sheet(source, offset=len(book.wb.sheetnames) - 1 - book.wb.index(source))
    book.wb.active = next(ws for ws in book.wb if ws.sheet_state == "visible")


def _build_overview():
    """Aligned 8:4 rows share the 3+3 KPI grid; each row stretches its cards."""
    book = Book("financial")
    monthly = book.table(
        "月度记录",
        [Col("月份", key=True), Col("收入", "money"), Col("已收", "money")],
        rows=[
            ["1月", 1860, 1520],
            ["2月", 2100, 1760],
            ["3月", 2240, 1830],
            ["4月", 2442, 1990],
        ],
    )
    region_items = [("华东", 3620), ("华南", 2480), ("华北", 1660), ("西部", 882)]
    regions = book.table(
        "区域记录",
        [Col("区域", key=True), Col("收入", "money")],
        rows=[[label, amount] for label, amount in region_items],
    )

    home = book.page("经营总览", "季度经营总览", "收入与回款 · 金额单位：万元 · 模拟数据")
    kpi_top = home.row()
    kpi_top.card(4, "累计收入").metric(
        {"formula": "=SUM(%s)" % monthly.col("收入"), "display_value": "8,642"}, "#,##0")
    kpi_top.card(4, "已收金额").metric(
        {"formula": "=SUM(%s)" % monthly.col("已收"), "display_value": "7,100"}, "#,##0")
    kpi_top.card(4, "待收金额").metric(
        {
            "formula": "=SUM(%s)-SUM(%s)" % (monthly.col("收入"), monthly.col("已收")),
            "display_value": "1,542",
        },
        "#,##0",
    )

    kpi_sub = home.row(align_to=kpi_top)
    kpi_sub.card(4, "活跃客户").metric(126)
    kpi_sub.card(4, "新增客户").metric(18)
    kpi_sub.card(4, "重点区域").metric(4)

    row = home.row(align_to=kpi_top)
    row.card(8, "月度收入趋势", icon="chart-line").chart(
        "line",
        cats=["1月", "2月", "3月", "4月"],
        series={"收入": ["=" + monthly.cell(i, "收入") for i in range(4)]},
        height_px=204,
        legend=False,
    ).text("每月收入与回款记录共同支撑首页指标；期间和单位在页头集中说明。")

    region_rows = [
        [
            label,
            {"formula": "=" + regions.cell(idx, "收入"), "display_value": format(amount, ",")},
            {
                "formula": "=%s/SUM(%s)" % (regions.cell(idx, "收入"), regions.col("收入")),
                "display_value": format(amount / 8642, ".1%"),
            },
        ]
        for idx, (label, amount) in enumerate(region_items)
    ]
    row.card(4, "区域收入贡献", icon="chart-column").chart(
        "bar",
        cats=[label for label, _ in region_items],
        series={"收入": ["=" + regions.cell(idx, "收入") for idx in range(len(region_items))]},
        height_px=170,
        legend=False,
    ).table(
        ["区域", "收入", "占比"],
        region_rows,
        number_formats=[None, "#,##0", "0.0%"],
    ).text("图表和短表采用相同分类及统计口径。")

    lower = home.row(align_to=kpi_top)
    lower.card(8, "回款跟进", icon="list-checks").table(
        ["账龄", "待收（万元）", "跟进事项"],
        [
            ["30天内", 980, "按账期收款"],
            ["31–60天", 436, "核对付款日"],
            ["60天以上", 126, "优先跟进，记录处理进展"],
        ],
        weights=[2, 2, 5],
        number_formats=[None, "#,##0", None],
    )
    lower.card(4, "查看记录", icon="link").navigation([
        {"label": "查看月度收入与回款记录", "sheet": "月度记录", "cell": "A1"},
        {"label": "查看区域收入统计", "sheet": "区域记录", "cell": "A1"},
    ])
    result = home.render()
    _apply_sheet_order(book, ["经营总览", "月度记录", "区域记录"])
    return book, home.ws, result["next_row"]


def overview():
    book, ws, next_row = _build_overview()
    return book.wb, ws, next_row


def _build_operations():
    """A full-width queue followed by two equal supporting cards."""
    book = Book("晴空明蓝")
    book.table(
        "事项记录",
        [Col("事项", key=True), Col("状态"), Col("负责人")],
        rows=[["核对采购清单", "待处理", "甲组"], ["确认交付时间", "进行中", "乙组"]],
    )
    home = book.page("处理工作台", "处理工作台", "先处理事项，再查看分组信息 · 模拟数据")
    home.row().card(12, "当前待办", icon="clipboard-list").table(
        ["事项", "状态", "负责人", "下一步"],
        [
            ["核对采购清单", "待处理", "甲组", "补齐来源与数量"],
            ["确认交付时间", "进行中", "乙组", "与相关方确认日期并记录"],
        ],
        weights=[4, 2, 2, 5],
    )
    row = home.row()
    row.card(6, "状态说明", icon="circle-check").table(
        ["状态", "含义"],
        [["待处理", "尚未开始处理"], ["进行中", "已安排处理但尚未完成"]],
    )
    row.card(6, "录入入口", icon="link").text("明细一事一行，首页只保留需要关注的字段。").navigation(
        [{"label": "打开事项记录", "sheet": "事项记录"}])
    result = home.render()
    _apply_sheet_order(book, ["处理工作台", "事项记录"])
    return book, home.ws, result["next_row"]


def operations():
    book, ws, next_row = _build_operations()
    return book.wb, ws, next_row


def _build_planner():
    """A compact vertical page, with configurable dates kept in a data sheet."""
    book = Book("焦糖暖棕")
    params = book.table(
        "计划参数",
        [Col("参数", key=True), Col("值", "date")],
        rows=[["目标日期", date(2027, 3, 1)], ["基准日期", date(2027, 1, 1)]],
    )
    home = book.page("计划总览", "计划与时间窗口", "目标与基准日期集中维护 · 模拟数据", width_px=960)
    home.row().card(12, "窗口天数").metric(
        {"formula": "=%s-%s" % (params.cell(0, "值"), params.cell(1, "值")), "display_value": "59 天"},
        '0" 天"',
    )
    home.row().card(12, "阶段安排", icon="clipboard-list").table(
        ["阶段", "交付内容", "完成标志"],
        [
            ["准备", "整理输入与口径", "所需材料齐备"],
            ["执行", "按计划处理并记录", "阶段结果可查看"],
            ["收尾", "整理结果和后续事项", "明确责任与日期"],
        ],
        weights=[2, 5, 5],
    )
    home.row().card(12, "参数与说明", icon="chart-line").text(
        "需要更改时间窗口时修改参数表中的日期；首页计算引用参数格。").navigation(
        [{"label": "修改计划日期参数", "sheet": "计划参数"}])
    result = home.render()
    _apply_sheet_order(book, ["计划总览", "计划参数"])
    return book, home.ws, result["next_row"]


def planner():
    book, ws, next_row = _build_planner()
    return book.wb, ws, next_row


def _build_alignment():
    """Four metrics and a 7:5 request: share grid edges and stretch unequal charts."""
    book = Book("森氧鲜绿")
    records = book.table(
        "业务记录",
        [Col("月份", key=True), Col("数量", "int")],
        rows=[["1月", 80], ["2月", 100], ["3月", 120], ["4月", 150]],
    )
    home = book.page("分区对齐", "共享网格与等高分区", "四张指标卡 · 两张不同高度的图 · 模拟数据", width_px=1440)
    headline = home.row()
    for label, value, fmt in [
        ("累计数量", 450, None),
        ("本期完成", 150, None),
        ("完成率", 0.75, "0%"),
        ("待处理数量", 50, None),
    ]:
        headline.card(3, label).metric(value, fmt)

    cats = ["1月", "2月", "3月", "4月"]
    series = {"数量": ["=" + records.cell(i, "数量") for i in range(4)]}
    row = home.row(align_to=headline)
    row.card(7, "趋势", icon="chart-line").chart(
        "line", cats=cats, series=series, height_px=300, legend=False,
    ).text("这张图的声明高度较大，说明文字也较长；同排卡片的外缘由页面引擎统一对齐。")
    row.card(5, "对比", icon="chart-column").chart(
        "col", cats=cats, series=series, height_px=200, legend=False,
    ).text("这张图会随卡片拉伸，说明保留在图下方。")
    result = home.render()
    _apply_sheet_order(book, ["分区对齐", "业务记录"])
    return book, home.ws, result["next_row"]


def alignment():
    book, ws, next_row = _build_alignment()
    return book.wb, ws, next_row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, builder in (
        ("overview", _build_overview),
        ("operations", _build_operations),
        ("planner", _build_planner),
        ("alignment", _build_alignment),
    ):
        book, _, _ = builder()
        book.save(args.output_dir / (name + ".xlsx"))
    print("Built overview, operations, planner and alignment examples")
