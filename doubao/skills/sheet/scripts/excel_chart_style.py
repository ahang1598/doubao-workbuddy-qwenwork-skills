"""Explicit native-chart text/layout settings for use in an openpyxl builder.

Call after configuring titles, legends and all combined-chart axes, before save.
This edits the in-memory chart only; it never opens or rewrites a workbook.
"""

from copy import deepcopy
import math

from openpyxl.chart import LineChart, ScatterChart, PieChart, PieChart3D, DoughnutChart
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.legend import Legend
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.drawing.line import LineProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.text import (
    CharacterProperties, Font, Paragraph, ParagraphProperties, RichTextProperties,
)


EMU_PER_PIXEL = 9525.0
DEFAULT_COLUMN_WIDTH_PIXELS = 64.0
MIN_RESERVED_PADDING_PX = 4.0
MAX_RESERVED_PADDING_PX = 24.0


def _column_width_pixels(width):
    try:
        return max(1.0, float(width) * 7.0 + 5.0)
    except (TypeError, ValueError):
        return DEFAULT_COLUMN_WIDTH_PIXELS


def _reserved_padding_valid(padding, chart_width_px):
    def tight(value):
        return MIN_RESERVED_PADDING_PX - 0.01 <= value <= MAX_RESERVED_PADDING_PX + 0.01
    if all(tight(value) for value in padding.values()):
        return True
    return (padding["left"] >= MIN_RESERVED_PADDING_PX - 0.01
            and padding["right"] >= MIN_RESERVED_PADDING_PX - 0.01
            and abs(padding["left"] - padding["right"]) <= 1
            and tight(padding["top"]) and tight(padding["bottom"]))


def _clean_hex(value, fallback):
    if isinstance(value, str):
        cleaned = value.strip().lstrip("#").upper()
        if len(cleaned) == 6:
            return cleaned
    return fallback


def _chart_surface_colors(colors):
    if not isinstance(colors, dict):
        return "FFFFFF", "E5E7EB", "E5E7EB", None
    paper = _clean_hex(colors.get("paper"), "FFFFFF")
    if paper == "FFFFFF":
        return "FFFFFF", "E5E7EB", "E5E7EB", None
    border = _clean_hex(colors.get("line"), _clean_hex(colors.get("table_line"), "3B434F"))
    grid = _clean_hex(colors.get("table_line"), border)
    ink = _clean_hex(colors.get("ink"), "E5E8ED")
    return paper, border, grid, ink


def _text_properties(size, latin_font, cjk_font, color=None):
    props = CharacterProperties(
        sz=int(size * 100), latin=Font(typeface=latin_font), ea=Font(typeface=cjk_font),
    )
    if color is not None:
        props.solidFill = color
    return props


def _rich_text(properties):
    return RichText(bodyPr=RichTextProperties(), p=[
        Paragraph(pPr=ParagraphProperties(defRPr=deepcopy(properties))),
    ])


def _style_title(title, properties):
    if title is None:
        return
    title.overlay = False
    title.txPr = _rich_text(properties)
    rich = getattr(getattr(title, "tx", None), "rich", None)
    if rich is None:
        return
    for paragraph in rich.p:
        if paragraph.pPr is None:
            paragraph.pPr = ParagraphProperties()
        targets = [paragraph.pPr.defRPr, paragraph.endParaRPr]
        targets += [run.rPr for run in paragraph.r]
        for target in targets:
            if target is not None:
                target.sz = properties.sz
                target.latin = deepcopy(properties.latin)
                target.ea = deepcopy(properties.ea)
                if properties.solidFill is not None:
                    target.solidFill = deepcopy(properties.solidFill)
        if paragraph.pPr.defRPr is None:
            paragraph.pPr.defRPr = deepcopy(properties)


def _style_axis(axis, body, primary_axes, grid_color):
    if axis.delete is None:
        axis.delete = False
    axis.txPr = _rich_text(body)
    _style_title(axis.title, body)
    axis.minorGridlines = None
    if axis.axId not in primary_axes or axis.delete:
        axis.majorGridlines = None
        return
    if axis.majorGridlines is not None:
        axis.majorGridlines.spPr = GraphicalProperties(
            ln=LineProperties(solidFill=grid_color, w=6350, prstDash="solid")
        )


def _style_data_labels(group, body, text_color):
    if text_color is None:
        return
    is_slice = isinstance(group, (PieChart, PieChart3D, DoughnutChart))
    targets = [group.dataLabels] + [series.dLbls for series in group.series]
    for labels in targets:
        if labels is None or getattr(labels, "delete", False) or labels.txPr is not None:
            continue
        if is_slice and getattr(labels, "dLblPos", None) != "outEnd":
            continue
        labels.txPr = _rich_text(body)


def _outside_slice_labels(labels, inherited=False, inherited_position=None, inherited_leader=None):
    if labels is None or getattr(labels, "delete", False):
        return
    flags = [getattr(labels, key, None) for key in
             ("showVal", "showPercent", "showCatName", "showSerName", "showBubbleSize")]
    enabled = any(flags) if any(value is not None for value in flags) else inherited
    if enabled:
        if labels.dLblPos is None:
            labels.dLblPos = inherited_position or "outEnd"
        if labels.dLblPos == "outEnd" and labels.showLeaderLines is None:
            labels.showLeaderLines = True if inherited_leader is None else inherited_leader
    for point in getattr(labels, "dLbl", []):
        _outside_slice_labels(point, enabled, labels.dLblPos, labels.showLeaderLines)


def apply_explicit_chart_layout(chart, latin_font="Arial", cjk_font="微软雅黑",
                                title_size=12, text_size=9, legend_position="b", smooth=False,
                                plot_padding=None, slice_labels="default", colors=None):
    """Reserve space for every title/legend and write explicit text metrics.

    Size, source data, scale bounds, series colors and axis IDs remain the builder's job.
    New charts retain automatic plot layout; existing manual layouts are preserved
    unless plot_padding=(left, top, right, bottom) is supplied as chart-relative
    fractions. Manual positions use edge, not offsets.
    New-chart defaults are square corners, no frame, and light primary gridlines.
    Apply any user-requested decoration overrides after this helper.
    Slice defaults are percentages inside pies and no labels on doughnuts,
    both with category legends. Use slice_labels="preserve" for custom labels.
"""
    if not latin_font or not cjk_font or not (1 <= text_size <= 100 and 1 <= title_size <= 100):
        raise ValueError("font names and sizes between 1 and 100 pt are required")
    if legend_position not in ("b", "t", "l", "r", "tr"):
        raise ValueError("unsupported legend position")
    if slice_labels not in ("default", "preserve"):
        raise ValueError("slice_labels must be default or preserve")
    if plot_padding is not None:
        if (not isinstance(plot_padding, (tuple, list)) or len(plot_padding) != 4 or
                any(isinstance(v, bool) or not isinstance(v, (int, float)) or
                    not math.isfinite(v) or not 0 <= v < 1 for v in plot_padding)):
            raise ValueError("plot_padding must contain four finite fractions in [0, 1)")
        left, top, right, bottom = plot_padding
        if left + right >= 1 or top + bottom >= 1:
            raise ValueError("plot_padding must leave a positive plotting area")
        chart.layout = Layout(manualLayout=ManualLayout(
            layoutTarget="inner", xMode="edge", yMode="edge", wMode="factor", hMode="factor",
            x=left, y=top, w=1-left-right, h=1-top-bottom,
        ))
    bg_color, border_color, grid_color, text_color = _chart_surface_colors(colors)
    body = _text_properties(text_size, latin_font, cjk_font, color=text_color)
    title = _text_properties(title_size, latin_font, cjk_font, color=text_color)
    chart.roundedCorners = False
    chart.graphical_properties = GraphicalProperties(
        solidFill=bg_color, ln=LineProperties(solidFill=border_color, w=9525, prstDash="solid"))
    chart.plot_area.spPr = GraphicalProperties(solidFill=bg_color, ln=LineProperties(noFill=True))
    primary_axes = {getattr(chart, name).axId for name in ("x_axis", "y_axis", "z_axis")
                    if getattr(chart, name, None) is not None}
    for group in chart._charts:
        if isinstance(group, (PieChart, PieChart3D, DoughnutChart)):
            if slice_labels == "default":
                doughnut = isinstance(group, DoughnutChart)
                group.dataLabels = DataLabelList(
                    delete=doughnut, showPercent=not doughnut, showVal=False,
                    showCatName=False, showSerName=False, showLegendKey=False,
                    showBubbleSize=False, showLeaderLines=False,
                    dLblPos=None if doughnut else "ctr", numFmt="0%",
                )
                for series in group.series:
                    series.dLbls = None
                if group.legend is None:
                    group.legend = Legend()
            else:
                _outside_slice_labels(group.dataLabels)
                for series in group.series:
                    _outside_slice_labels(series.dLbls)
        if isinstance(group, (LineChart, ScatterChart)):
            if hasattr(group, "smooth"):
                group.smooth = smooth
            for series in group.series:
                series.smooth = smooth
        group.txPr = _rich_text(body)
        _style_data_labels(group, body, text_color)
        _style_title(group.title, title)
        if group.legend is not None:
            group.legend.position = legend_position
            group.legend.overlay = False
            group.legend.txPr = _rich_text(body)
        for name in ("x_axis", "y_axis", "z_axis"):
            axis = getattr(group, name, None)
            if axis is not None:
                _style_axis(axis, body, primary_axes, grid_color)
    return chart


def fit_chart_to_range(chart, worksheet, cell_range, padding_px=7):
    """Fit and center a new native chart with small reserved-area padding.

    Set column widths and explicit row heights first. Pixel estimates use the
    same 96-dpi geometry as the component layout helpers.
    """
    from openpyxl.utils.cell import range_boundaries
    if not isinstance(chart.anchor, str):
        raise ValueError("fit a new chart before assigning its drawing anchor; rebuild rather than changing only width/height on a saved anchor")
    first_col, first_row, last_col, last_row = range_boundaries(cell_range)
    if None in (first_col, first_row, last_col, last_row) or not MIN_RESERVED_PADDING_PX <= padding_px <= MAX_RESERVED_PADDING_PX:
        raise ValueError("a bounded cell range and padding between 4 and 24 px are required")
    default_width = _column_width_pixels(worksheet.sheet_format.defaultColWidth)
    widths = {}
    for dimension in worksheet.column_dimensions.values():
        dimension.reindex()
        for column in range(max(first_col, dimension.min), min(last_col, dimension.max) + 1):
            widths[column] = (
                0 if dimension.hidden
                else (default_width if dimension.width is None else _column_width_pixels(dimension.width))
            )
    width = sum(widths.get(column, default_width) for column in range(first_col, last_col + 1))
    heights = {}
    height = 0
    for row in range(first_row, last_row + 1):
        dimension = worksheet.row_dimensions.get(row)
        if dimension is None or dimension.height is None:
            raise ValueError("set every reserved row height explicitly before fitting the chart")
        row_px = 0 if dimension.hidden else dimension.height * 96 / 72
        heights[row] = row_px
        height += row_px
    available_width, available_height = width - 2 * padding_px, height - 2 * padding_px
    if min(available_width, available_height, chart.width, chart.height) <= 0:
        raise ValueError("chart and reserved range must have positive dimensions")
    scale = min(1, available_width / (chart.width * 96 / 2.54),
                available_height / (chart.height * 96 / 2.54))
    width_px, height_px = chart.width * scale * 96 / 2.54, chart.height * scale * 96 / 2.54
    offset_x, offset_y = (width - width_px) / 2, (height - height_px) / 2
    if not _reserved_padding_valid({"left": offset_x, "right": offset_x, "top": offset_y, "bottom": offset_y}, width_px):
        raise ValueError("reserved range is too large: {:.1f}px horizontal and {:.1f}px vertical padding; tighten blank rows/columns to at most 24px per side, then move following sections up and retry".format(offset_x, offset_y))
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
    from openpyxl.drawing.xdr import XDRPositiveSize2D
    chart.width *= scale
    chart.height *= scale
    anchor_column, column_offset = first_col, offset_x
    while anchor_column < last_col and column_offset >= widths.get(anchor_column, default_width):
        column_offset -= widths.get(anchor_column, default_width)
        anchor_column += 1
    anchor_row, row_offset = first_row, offset_y
    while anchor_row < last_row and row_offset >= heights[anchor_row]:
        row_offset -= heights[anchor_row]
        anchor_row += 1
    chart.anchor = OneCellAnchor(
        _from=AnchorMarker(col=anchor_column - 1, row=anchor_row - 1,
                           colOff=int(column_offset * EMU_PER_PIXEL), rowOff=int(row_offset * EMU_PER_PIXEL)),
        ext=XDRPositiveSize2D(cx=int(width_px * EMU_PER_PIXEL), cy=int(height_px * EMU_PER_PIXEL)),
    )
    return chart
