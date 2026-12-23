"""Content-first dashboards on a twelve-track, equal-width worksheet grid.

Declare page rows, card proportions and content; render once on an empty sheet.
The underlying canvas owns all cell coordinates, padding and chart anchors.
"""

import math
import re
from itertools import combinations

from openpyxl.utils import get_column_letter
from openpyxl.worksheet.cell_range import CellRange


_BARE_REF_RE = re.compile(
    r"^(?:(?:'(?:[^']|'')+'|[A-Za-z0-9_\u4e00-\u9fff]+)!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?|\{[^{}]+\.[^{}]+\})$"
)


def _coerce_formula_value(value):
    if isinstance(value, dict):
        formula = value.get("formula")
        if isinstance(formula, str):
            stripped = formula.strip()
            if _BARE_REF_RE.fullmatch(stripped):
                return dict(value, formula="=" + stripped)
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("=") and len(stripped) > 1 and not stripped.startswith("= "):
            return {"formula": stripped, "display_value": "000,000"}
        if _BARE_REF_RE.fullmatch(stripped):
            return {"formula": "=" + stripped, "display_value": "000,000"}
    return value


try:
    from .excel_design_controls import coerce, icon_kind, normalize_kind
except ImportError:
    from excel_design_controls import coerce, icon_kind, normalize_kind


def _components():
    try:
        from . import excel_components
    except ImportError:
        import excel_components
    return excel_components


def _span(value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not 0 < value <= 12):
        raise ValueError("span must be a positive number up to 12")
    return value


def _space_height(height_px):
    if (isinstance(height_px, bool) or not isinstance(height_px, (int, float))
            or not math.isfinite(height_px) or not 0 < height_px * .75 <= 409):
        raise ValueError("space height_px must be positive and fit a single Excel row")
    return height_px * .75


def _partition(items, first, last):
    """Map logical proportions to physical columns, keeping one-column gutters."""
    total = sum(item.span for item in items)
    if total > 12 + 1e-8:
        raise ValueError("row spans exceed 12; move content to another row")
    used = 0
    for item in items:
        lo = first + round((last - first + 2) * used / 12)
        used += item.span
        hi = min(last, first + round((last - first + 2) * used / 12) - 2)
        if hi < lo:
            raise ValueError("content is too narrow; increase its span")
        yield item, lo, hi


def _row_columns(row, first, last):
    regular = list(_partition(row.columns, first, last))
    reference = row.align_to
    if reference is None:
        return regular
    source = list(_partition(reference.columns, first, last))
    if (not source or len(row.columns) > len(source)
            or abs(sum(col.span for col in row.columns)-12) > 1e-8
            or abs(sum(col.span for col in reference.columns)-12) > 1e-8):
        return regular
    targets = [sum(c.span for c in row.columns[:i]) for i in range(1, len(row.columns))]
    guides = [sum(c.span for c in reference.columns[:i]) for i in range(1, len(source))]
    choices = combinations(range(1, len(source)), len(targets))
    def _cut_cost(edges):
        return sum((guides[edge - 1] - target) ** 2 for edge, target in zip(edges, targets))

    cuts = min(choices, key=_cut_cost)
    edges = (0,) + cuts + (len(source),)
    return [(column, source[a][1], source[b-1][2])
            for column, a, b in zip(row.columns, edges, edges[1:])]


def _stretch_panel(panel, new_end, tables):
    """Stretch a card's last chart group, keeping subsequent notes and bindings below it."""
    area = CellRange(panel["range"])
    extra = new_end-area.max_row
    if extra <= 0:
        return
    charts = [b for b in panel["blocks"] if "chart" in b]
    if charts:
        chart_row = max(CellRange(b["range"]).min_row for b in charts)
        group_end = max(CellRange(b["range"]).max_row for b in panel["blocks"]
                        if CellRange(b["range"]).min_row == chart_row)
        for block in panel["blocks"]:
            box = CellRange(block["range"])
            if box.min_row > group_end:
                box.shift(row_shift=extra)
            elif "chart" in block and box.min_row == chart_row:
                box.max_row = group_end+extra
            block["range"] = str(box)
        for table in tables:
            if "inputs" in table:
                for key, address in table["inputs"].items():
                    cell = CellRange(address)
                    if cell.min_row > group_end:
                        cell.shift(row_shift=extra)
                        table["inputs"][key] = str(cell)
                continue
            if table["header_row"] > group_end:
                for key in ("header_row", "first_data_row", "last_data_row"):
                    table[key] += extra
    area.max_row = new_end
    panel["range"] = str(area)


class _Content:
    def __init__(self, kind, span=12, **data):
        self.kind, self.span, self.data = kind, _span(span), data


class _ContentRow:
    def __init__(self):
        self.items = []

    def chart(self, chart, span=12, height_px=204, *, cats=None, series=None, number_format=None,
              labels=None, line=None, legend=None, colors=None, empty=None, merge=None, palette="auto",
              slice_labels=None):
        if isinstance(height_px, bool) or not isinstance(height_px, (int, float)) or not math.isfinite(height_px):
            height_px = 204
        else:
            height_px = max(160, height_px)
        if slice_labels is not None and slice_labels not in ("default", "preserve"):
            raise ValueError("slice_labels must be default or preserve")
        if isinstance(chart, str):
            if cats is None or series is None:
                raise ValueError("chart type requires cats and series")
            chart = {"kind": chart,
                     "cats": cats if isinstance(cats, str) else list(cats),
                     "series": {k: (v if isinstance(v, str) else list(v)) for k, v in series.items()},
                     "number_format": number_format, "labels": labels, "line": line,
                     "legend": legend, "colors": tuple(colors) if colors is not None else None,
                     "merge": merge, "palette": palette}
        elif cats is not None or series is not None or palette != "auto" or any(
                option is not None for option in (number_format, labels, line, legend, colors, empty, merge)):
            raise ValueError("apply data, label, legend and color options directly to native charts")
        if empty is not None and (not isinstance(empty, str) or not empty.strip()):
            empty = None
        self.items.append(_Content("chart", span, chart=chart, height_px=height_px, empty=empty,
                                   slice_labels=slice_labels))
        return self

    def table(self, fields, rows, span=12, weights=None, number_formats=None, *,
              tags=None, posneg=(), bars=None, total=None, empty=None, dots=False):
        fields = list(fields)
        if not fields:
            raise ValueError("each display row must match its fields")
        n = len(fields)
        norm_rows = []
        for row in rows:
            seq = [_coerce_formula_value(v) for v in row]
            if len(seq) < n:
                seq = seq + [None] * (n - len(seq))
            elif len(seq) > n:
                seq = seq[:n]
            norm_rows.append(seq)
        rows = norm_rows
        if weights is not None:
            weights = list(weights)
            if len(weights) != n or any(
                    isinstance(w, bool) or not isinstance(w, (int, float))
                    or not math.isfinite(w) or w <= 0 for w in weights):
                weights = None
        if number_formats is not None:
            number_formats = list(number_formats)
            if len(number_formats) < n:
                number_formats = number_formats + [None] * (n - len(number_formats))
            elif len(number_formats) > n:
                number_formats = number_formats[:n]
        dots = bool(dots)
        tags = {i: v for i, v in dict(tags or {}).items() if type(i) is int and 0 <= i < n}
        bars = {
            i: (lo, hi) for i, (lo, hi) in dict(bars or {}).items()
            if type(i) is int and 0 <= i < n
            and all(type(x) in (int, float) and math.isfinite(x) for x in (lo, hi)) and lo < hi
        }
        posneg = [i for i in list(posneg) if type(i) is int and 0 <= i < n]
        if total is not None:
            total = [_coerce_formula_value(v) for v in total]
            if len(total) < n:
                total = total + [None] * (n - len(total))
            elif len(total) > n:
                total = total[:n]
        self.items.append(_Content("table", span, fields=fields, rows=rows,
                                   weights=weights, number_formats=number_formats,
                                   tags=tags, posneg=posneg, bars=bars, total=total, empty=empty, dots=dots))
        return self

    def text(self, text, span=12):
        self.items.append(_Content("text", span, text=text))
        return self

    def form(self, items, span=12):
        items = [dict(item) for item in items]
        labels = [item["label"] for item in items]
        if not items or len(set(labels)) != len(labels):
            raise ValueError("form needs unique nonempty labels")
        for item in items:
            has_list = item.get("options") is not None or item.get("source") is not None
            item["kind"] = normalize_kind(item.get("kind"), default="number", has_list=has_list)
        self.items.append(_Content("form", span, items=items))
        return self


def _estimate_table_weights(fields, rows, data, formats, c):
    # Estimate on displayed values; formula source text is not a width hint.
    sample_rows = list(rows) + ([data["total"]] if data.get("total") is not None else [])
    weights = []
    for i, name in enumerate(fields):
        hints = [c._text_hint(name)]
        for values in sample_rows:
            value = values[i]
            hint = c.numeric_display(value, formats[i] or "General")
            hints.append(hint if hint is not None else c._text_hint(value))
        weights.append(max(41, min(221, max(c.numeric_width_px(h, 10) for h in hints))))
    return weights


def _item_min_width_px(item, column_pixels, c):
    if item.kind == "metric":
        value = item.data["value"]
        hint = c.numeric_display(value, item.data["number_format"] or "General")
        hint = hint if hint is not None else c._text_hint(value)
        return c.numeric_width_px(hint, item.data["font_size"])
    if item.kind == "chart":
        return 204
    if item.kind == "table":
        _, _, minimums = _table_minimums(item.data, c)
        min_cols = int(item.data["dots"]) + sum(
            max(1, math.ceil((m - 1e-7) / column_pixels)) for m in minimums
        )
        return min_cols * column_pixels
    if item.kind == "bars":
        if item.data["share"]:
            _, vw = _bars_value_width(item.data, c)
            min_cols = sum(
                max(1, math.ceil((m - 1e-7) / column_pixels))
                for m in (41, 40, vw, 54)
            )
        else:
            min_cols = 2
        return min_cols * column_pixels
    if item.kind == "form":
        return 2 * column_pixels
    if item.kind == "navigation":
        field_count = len(c._navigation_fields(item.data["entries"]))
        min_cols = 1 if field_count == 1 else field_count * math.ceil(54 / column_pixels)
        return min_cols * column_pixels
    return 0


def _card_needed_last(card, lo, hi, last, column_pixels, c):
    needed_last = last
    min_card_span = 3 if icon_kind(card.icon) == "image" else 2
    if hi - lo < min_card_span:
        return max(needed_last, last * 2)
    for content in card.rows:
        try:
            inner = list(_partition(content.items, lo + 1, hi - 1))
        except ValueError as exc:
            if "content is too narrow" in str(exc):
                needed_last = max(needed_last, last * 2)
                continue
            raise
        for item, first, end in inner:
            need = _item_min_width_px(item, column_pixels, c)
            available = (end - first + 1) * column_pixels
            if need > available:
                needed_last = max(needed_last, last + 1, math.ceil(last * need / available))
    return needed_last


def _table_minimums(data, c):
    fields, rows = data["fields"], data["rows"]
    formats = data["number_formats"] or [None] * len(fields)
    row_formats = [formats] + [[None, fmt] for fmt in data.get("kv_formats", [])]
    minimums = [1] * len(fields)
    all_rows = list(rows) + ([data["total"]] if data.get("total") is not None else [])
    for index, values in enumerate(all_rows, 1):
        row_format = row_formats[index] if index < len(row_formats) else formats
        for i, value in enumerate(values):
            fmt = row_format[i]
            display = c.numeric_display(value, fmt or "General")
            if display is None and isinstance(value, dict):
                display = c._text_hint(value)
            if display is not None:
                minimums[i] = max(minimums[i], c.numeric_width_px(display, 10, indent=1))
    return formats, row_formats, minimums


def _bars_value_width(data, c):
    values = [entry[1] for entry in data["items"]]
    fmt = data["number_format"] or ("0.0%" if data["maximum"] == 1 else "#,##0.00")
    hints = [c.numeric_display(value, fmt) or c._text_hint(value) for value in values]
    return fmt, max(c.numeric_width_px(hint, 10, indent=1) for hint in hints)


class _Card:
    def __init__(self, title, icon=None, *, link=None):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("provide a nonempty card title")
        resolved_icon = icon if icon_kind(icon) is not None else None
        self.title, self.icon, self.rows = title, resolved_icon, []
        self.link = link

    def row(self):
        row = _ContentRow()
        self.rows.append(row)
        return row

    def chart(self, chart, height_px=204, **kwargs):
        self.row().chart(chart, height_px=height_px, **kwargs)
        return self

    def table(self, fields, rows, weights=None, number_formats=None, **kwargs):
        self.row().table(fields, rows, weights=weights, number_formats=number_formats, **kwargs)
        return self

    def text(self, text, span=12, **_ignored):
        self.row().text(text, span=span)
        return self

    def space(self, height_px=10):
        self.row().items.append(_Content("space", height_pt=_space_height(height_px)))
        return self

    def metric(self, value, number_format=None, note=None, font_size=20, *,
               progress=None, warn=None, **_ignored):
        if isinstance(font_size, bool) or not isinstance(font_size, (int, float)) or not math.isfinite(font_size):
            font_size = 20
        else:
            font_size = max(8, min(36, font_size))
        value = _coerce_formula_value(value)
        row = self.row()
        row.items.append(_Content("metric", value=value, number_format=number_format,
                                  font_size=font_size, warn=warn))
        if note is not None and (not isinstance(note, str) or note.strip()):
            self.row().items.append(_Content("text", text=note, muted=True))
        if progress is not None:
            self.row().items.append(_Content("progress", value=_coerce_formula_value(progress)))
        return self

    def navigation(self, entries, *, layout="auto", **_ignored):
        if layout not in ("auto", "horizontal", "vertical"):
            layout = "auto"
        entries = _components()._navigation_entries(entries)
        if entries:
            self.row().items.append(_Content("navigation", entries=entries, layout=layout))
        return self

    def links(self, entries, *, layout="auto", **_ignored):
        return self.navigation(entries, layout=layout)

    def form(self, items, span=12, **_ignored):
        self.row().form(items, span=span)
        return self

    def kv(self, items, number_format=None):
        items = [tuple(entry) for entry in items]
        if any(not 2 <= len(entry) <= 4 for entry in items):
            raise ValueError("each key/value entry needs label, value and optional format and tone")
        self.table(["项目", "数值"], [(entry[0], _coerce_formula_value(entry[1])) for entry in items], weights=[3, 2])
        data = self.rows[-1].items[0].data
        data["kv_formats"] = [entry[2] if len(entry) > 2 and entry[2] is not None else number_format
                              for entry in items]
        data["kv_tones"] = [entry[3] if len(entry) > 3 else None for entry in items]
        return self

    def bars(self, items, maximum=1, *, share=True, number_format=None):
        if maximum is not None and (type(maximum) not in (int, float)
                                    or not math.isfinite(maximum) or maximum <= 0):
            raise ValueError("bar maximum must be positive")
        items = [tuple(entry) for entry in items]
        if not items or any(len(entry) not in (2, 3) for entry in items):
            raise ValueError("each bar entry needs label, value and optional tone")
        items = [(entry[0], _coerce_formula_value(entry[1]), *entry[2:]) for entry in items]
        self.row().items.append(_Content("bars", items=items, maximum=maximum, share=share,
                                         number_format=number_format))
        return self

    def status(self, value, mapping):
        self.row().items.append(_Content("status", value=_coerce_formula_value(value), mapping=dict(mapping)))
        return self

    def _plan_item(self, item, first, last, cursor, widths, inset, c, blocks, bindings):
        data = item.data
        width = sum(widths[col] for col in range(first, last + 1))
        if item.kind == "chart":
            if width < 204:
                raise ValueError("chart needs more space; increase span or use a separate card row")
            minimum = (data["height_px"] + 14) * .75
            count = max(6, math.ceil(minimum / 20))
            block = {"chart": data["chart"], "min_height_pt": minimum}
            if data.get("slice_labels") is not None:
                block["slice_labels"] = data["slice_labels"]
            if data["empty"] is not None:
                block["empty_message"] = data["empty"]
                count += 1
        elif item.kind == "space":
            count = 1
            block = {"space_height_pt": data["height_pt"]}
        elif item.kind == "table":
            fields, rows = data["fields"], data["rows"]
            dot_columns = int(data["dots"])
            formats, row_formats, minimums = _table_minimums(data, c)
            weights = data["weights"]
            if weights is None:
                weights = _estimate_table_weights(fields, rows, data, formats, c)
            if last - first + 1 - dot_columns < len(fields):
                raise ValueError("table has too many fields for its span; use a wider card")
            ranges = c._card_columns(first + dot_columns, last, len(fields), widths, minimums,
                                     gap_columns=0, content_weights=weights)
            if ranges is None:
                raise ValueError("numeric fields need a wider card; increase span or show fewer fields")
            spans = [right - left + 1 for left, right in ranges]
            count = len(rows) + 1
            block = {"rows": [fields] + rows, "header": True, "field_spans": spans,
                     "number_formats": formats, "row_formats": row_formats,
                     "field_tags": data["tags"], "field_posneg": data["posneg"],
                     "field_bars": data["bars"], "data_rows": len(rows),
                     "kv_tones": data.get("kv_tones", [])}
            if data["total"] is not None:
                block["rows"].append(data["total"])
                block["total_row"] = True
                count += 1
            if dot_columns:
                block.update(
                    rows=[["●" if 1 <= i <= len(rows) else None] + values
                          for i, values in enumerate(block["rows"])],
                    field_spans=[1] + spans, number_formats=[None] + formats,
                    row_formats=[[None] + formats for formats in row_formats], dots=True)
            if data["empty"] is not None:
                condition, message = data["empty"]
                escaped = message.replace('"', '""')
                note = {"formula": f'=IF({condition.lstrip("=")},"{escaped}","")',
                        "display_value": message}
                blocks.append({"range": c._range(first, cursor + count, last, cursor + count),
                               "rows": [[note]],
                               "field_spans": [last - first + 1], "muted": True})
            bindings.append({"fields": fields, "field_columns": [
                get_column_letter(left) for left, _ in ranges],
                "header_row": cursor, "first_data_row": cursor + 1,
                "last_data_row": cursor + len(rows)})
            count += int(data["empty"] is not None)
        elif item.kind == "form":
            items = data["items"]
            count = len(items)
            split = max(1, round((last - first + 1) * .4))
            if split >= last - first + 1:
                raise ValueError("form needs a wider card")
            block = {"rows": [[it["label"], coerce(it.get("value"), it.get("kind", "number"))] for it in items],
                     "field_spans": [split, last - first + 1 - split], "form_items": items}
            bindings.append({"inputs": {it["label"]: get_column_letter(first + split) + str(cursor + i)
                                        for i, it in enumerate(items)}})
        elif item.kind == "bars":
            count = len(data["items"])
            fmt, value_width = _bars_value_width(data, c)
            if data["share"]:
                ranges = c._card_columns(first, last, 4, widths, [41, 40, value_width, 54],
                                         gap_columns=0, content_weights=[29, 35, 20, 16])
                if not ranges:
                    raise ValueError("composition bars need a wider card or share=False")
                spans = [right - left + 1 for left, right in ranges]
                rows = [[entry[0], None, entry[1], None] for entry in data["items"]]
                formats = [None, ";;;", fmt, "0.0%"]
            else:
                split = max(1, (last - first + 1) // 2)
                if split >= last - first + 1:
                    raise ValueError("bars need a wider card")
                spans = [split, last - first + 1 - split]
                rows = [list(entry[:2]) for entry in data["items"]]
                formats = [None, fmt]
            block = {"rows": rows, "field_spans": spans, "bar_maximum": data["maximum"],
                     "bar_share": data["share"], "number_formats": formats,
                     "bar_tones": [entry[2] if len(entry) > 2 else None for entry in data["items"]]}
        elif item.kind == "status":
            count = 1
            block = {"rows": [[data["value"]]], "field_spans": [last - first + 1], "status_mapping": data["mapping"]}
        elif item.kind == "metric":
            hint = c.numeric_display(data["value"], data["number_format"] or "General")
            hint = hint if hint is not None else c._text_hint(data["value"])
            if c.numeric_width_px(hint, data["font_size"], indent=1 - inset) > width:
                raise ValueError("metric value needs a wider card; increase its span")
            count = 1
            block = {"rows": [[data["value"]]], "field_spans": [last - first + 1],
                     "metric_value": True, "font_size": data["font_size"],
                     "number_formats": [data["number_format"]], "metric_warn": data["warn"]}
        elif item.kind == "progress":
            count = 1
            # 完成度只写成一行小字，不画进度条（超过 100% 时整格填满，像一块色块）。
            block = {"rows": [[data["value"]]], "field_spans": [last - first + 1],
                     "number_formats": ['"完成 "0%'], "muted": True}
        elif item.kind == "navigation":
            entries = data["entries"]
            layout = data.get("layout", "auto")
            fields = c._navigation_fields(entries)
            header = len(fields) > 1
            total_cols = last - first + 1
            horiz_block = None
            if not header and len(entries) >= 2 and total_cols >= 2 and (
                layout == "horizontal" or (layout == "auto" and width >= 760 and total_cols >= 4)
            ):
                horiz_block = _plan_horizontal_navigation(entries, first, last, widths, width, c)
            if horiz_block is not None:
                block, count = horiz_block
            else:
                rows = [[entry.get(key) for _, key in fields] for entry in entries]
                if header:
                    rows.insert(0, [name for name, _ in fields])
                count = len(rows)
                spans = c._navigation_field_spans([widths[col] for col in range(first, last + 1)], len(fields))
                block = {"rows": rows, "field_spans": spans, "header": header,
                         "row_header": True, "link_targets": entries}
        else:
            c._text_hint(data["text"])
            count = 1
            block = {"rows": [[data["text"]]], "field_spans": [last - first + 1]}
            if data.get("muted"):
                block.update(font_size=9, muted=True)
        block["range"] = c._range(first, cursor, last, cursor + count - 1 - int(
            item.kind == "table" and data["empty"] is not None))
        blocks.append(block)
        return count

    def _plan(self, lo, hi, top, widths, *, inset):
        c = _components()
        # Both insets are physical columns of the same width as the page grid.
        left, right = lo + inset, hi - inset
        if right < left:
            raise ValueError("card needs space for its content and two padding columns")
        blocks, bindings = [], []
        is_metric = any(item.kind == "metric" for row in self.rows for item in row.items)
        pad_v = int(bool(inset))
        cursor = top + 1 + pad_v
        for row in self.rows:
            if not row.items:
                continue
            bottom = cursor
            for item, first, last in _partition(row.items, left, right):
                count = self._plan_item(item, first, last, cursor, widths, inset, c, blocks, bindings)
                bottom = max(bottom, cursor + count - 1)
            cursor = bottom + 1
        end = cursor if pad_v else (cursor - int(is_metric))
        panel = {"range": c._range(lo, top, hi, end), "title": self.title,
                 "blocks": blocks, "icon": self.icon, "title_link": self.link, "padding_right": bool(inset),
                 "padding_top": bool(pad_v), "padding_bottom": bool(pad_v),
                 "comfortable": True, "metric_card": is_metric}
        return panel, end, bindings


def _plan_horizontal_navigation(entries, first, last, widths, total_width, c):
    """Pack link-only navigation entries into a compact horizontal grid (1-2 rows) for wide cards."""
    total_cols = last - first + 1
    max_per_row = min(len(entries), total_cols, 6)
    for per_row in range(max_per_row, 1, -1):
        grid = [entries[i:i + per_row] for i in range(0, len(entries), per_row)]
        minimums = [
            max(max(84, c.numeric_width_px(row[j]["label"], 10) + 28) for row in grid if j < len(row))
            for j in range(per_row)
        ]
        ranges = c._card_columns(first, last, per_row, widths, minimums,
                                 gap_columns=0, content_weights=minimums)
        if ranges is None:
            continue
        # When only 2-3 short links sit in a very wide card, keep them compact left-to-right with a trailing spacer.
        use_spacer = len(grid) == 1 and per_row <= 3 and sum(minimums) * 1.8 < total_width
        if use_spacer:
            spans = []
            cursor = first
            ok = True
            for need_px in minimums:
                target_px = min(max(need_px + 36, 170), 260)
                col_end = cursor
                acc = widths[col_end]
                while col_end < last and acc < target_px:
                    col_end += 1
                    acc += widths[col_end]
                spans.append(col_end - cursor + 1)
                cursor = col_end + 1
                if cursor > last:
                    ok = False
                    break
            if ok and cursor <= last:
                spans.append(last - cursor + 1)
                rows = [[e["label"] for e in grid[0]] + [None]]
                link_cells = [(0, j, e) for j, e in enumerate(grid[0])]
                return {"rows": rows, "field_spans": spans, "header": False, "link_cells": link_cells}, 1
        spans = [r_hi - r_lo + 1 for r_lo, r_hi in ranges]
        rows, link_cells = [], []
        for r_idx, row in enumerate(grid):
            vals = []
            for f_idx in range(per_row):
                if f_idx < len(row):
                    vals.append(row[f_idx]["label"])
                    link_cells.append((r_idx, f_idx, row[f_idx]))
                else:
                    vals.append(None)
            rows.append(vals)
        return {"rows": rows, "field_spans": spans, "header": False, "link_cells": link_cells}, len(rows)
    return None


class _Column:
    def __init__(self, span):
        self.span, self.cards = _span(span), []

    def card(self, title, icon=None, *, link=None):
        card = _Card(title, icon=icon, link=link)
        self.cards.append(card)
        return card


class CardRow:
    """An explicitly composed 12-track row of cards."""

    def __init__(self, align="stretch", align_to=None):
        if align not in ("stretch", "start") or (align_to is not None and not isinstance(align_to, CardRow)):
            raise ValueError("row align must be stretch/start; align_to must be another CardRow")
        self.align, self.align_to = align, align_to
        self.columns = []

    def column(self, span):
        column = _Column(span)
        self.columns.append(column)
        return column

    def card(self, span, title, icon=None, *, link=None):
        return self.column(span).card(title, icon=icon, link=link)
    def _plan(self, first, last, top, widths, *, inset):
        if not self.columns or any(not column.cards for column in self.columns):
            raise ValueError("each page row needs nonempty card columns")
        columns = _row_columns(self, first, last)
        for (_, _, previous_end), (_, start, _) in zip(columns, columns[1:]):
            if sum(widths[col] for col in range(previous_end + 1, start)) < 8:
                raise ValueError("leave a visible column between cards")

        panels, bindings, column_ends = [], [], []
        bottom, gutters = top, set()
        for column, left, right in columns:
            cursor = top
            for index, card in enumerate(column.cards):
                panel, end, tables = card._plan(left, right, cursor, widths, inset=inset)
                panels.append(panel)
                binding = {"title": card.title, "icon": card.icon, "range": panel["range"], "tables": tables}
                bindings.append(binding)
                if index + 1 < len(column.cards):
                    gutters.add(end + 1)
                cursor = end + 2
                bottom = max(bottom, end)
            column_ends.append((panel, binding))

        if self.align == "stretch":
            for panel, binding in column_ends:
                _stretch_panel(panel, bottom, binding["tables"])
                binding["range"] = panel["range"]
        return panels, bindings, bottom, gutters

    def render(self, ws, row, body_columns=None, theme=None):
        """Append a 12-track card row without resizing the configured columns."""
        c = _components()
        first, last = c._columns(c._body_columns(ws, body_columns))
        widths = c._widths(ws, first, last)
        on_canvas = getattr(ws, "_excel_dashboard_canvas", False) and last - first >= 4
        if on_canvas:
            from openpyxl.styles import PatternFill
            inner_first, inner_last = first + 1, last - 1
            panels, bindings, end, gutters = self._plan(inner_first, inner_last, row, widths, inset=1)
            _materialize_charts(ws.parent, panels)
            canvas_end = end + 1
            result = c.add_dashboard_canvas(
                ws, c._range(first, row, last, canvas_end), panels,
                compact=True, row_height=19, theme=theme, gutter_rows=gutters | {canvas_end},
            )
            # Fill any skipped blank gap rows between previous dashboard block and this continuation row.
            prev_end = getattr(ws, "_excel_dashboard_end_row", None)
            if prev_end is not None and row > prev_end + 1:
                stripe = PatternFill("solid", fgColor=c._sheet_theme(ws, theme)["stripe"].lstrip("#"))
                for gap_r in range(prev_end + 1, row):
                    for col_i in range(first, last + 1):
                        cell = ws.cell(gap_r, col_i)
                        if cell.value is None and (cell.fill is None or cell.fill.fill_type is None):
                            cell.fill = stripe
            ws._excel_dashboard_end_row = canvas_end
            ws.print_area = c._range(first, 1, last, canvas_end)
            result["cards"] = bindings
            return result
        panels, bindings, end, gutters = self._plan(first, last, row, widths, inset=0)
        _materialize_charts(ws.parent, panels)
        result = c.add_dashboard_canvas(
            ws, c._range(first, row, last, end), panels,
            compact=False, row_height=12, theme=theme, gutter_rows=gutters,
        )
        result["cards"] = bindings
        return result


def _materialize_charts(workbook, panels):
    try:
        from .excel_chart_builder import build_chart
    except ImportError:
        from excel_chart_builder import build_chart
    for panel in panels:
        for block in panel["blocks"]:
            if isinstance(block.get("chart"), dict):
                block["chart"] = build_chart(workbook, **block["chart"])


class Dashboard:
    """A complete page: header, rows of cards, optional stacked card columns.

    home = Dashboard(ws, '经营总览', '本期口径')
    row = home.row()
    row.card(8, '趋势').chart(chart)
    side = row.column(4)
    side.card('待办').table(['事项', '状态'], rows)
    side.card('说明').text(note)
    result = home.render()
    """

    def __init__(self, ws, title, subtitle="", theme=None, width_px=1440, pill=None, back=None,
                 pill_tone=None, **_ignored):
        if not isinstance(title, str) or not title.strip():
            title = ws.title or "总览"
        self.ws, self.title, self.subtitle, self.theme = ws, title, subtitle, theme
        if (isinstance(width_px, bool) or not isinstance(width_px, (int, float))
                or not math.isfinite(width_px) or width_px <= 0):
            width_px = 1440
        self.width_px = width_px
        self.pill = pill
        self.back = _components()._normalize_back(back)
        self.rows, self._rendered = [], False
        self._separators = {}

    def row(self, align="stretch", align_to=None):
        if self._rendered:
            raise ValueError("dashboard is already rendered")
        if align_to is not None and align_to not in self.rows:
            raise ValueError("align_to must refer to an earlier row on this Dashboard")
        row = CardRow(align, align_to)
        self.rows.append(row)
        return row

    def space(self, height_px=10):
        return self._add_separator("space", _space_height(height_px))

    def note(self, text):
        _components()._text_hint(text)
        return self._add_separator("note", text)

    def _add_separator(self, kind, value):
        if self._rendered:
            raise ValueError("dashboard is already rendered")
        self._separators.setdefault(len(self.rows), []).append((kind, value))
        return self

    def render(self):
        if self._rendered:
            raise ValueError("dashboard is already rendered")
        if not self.rows:
            raise ValueError("provide at least one dashboard row")
        c = _components()
        column_width = c.DASHBOARD_COLUMN_WIDTH
        column_pixels = c._column_width_pixels(column_width)
        last = max(25, math.ceil(self.width_px/column_pixels))
        # Grow the number of narrow columns, preserving typography and physical column width.
        while True:
            if last > 16384:
                raise ValueError("dashboard exceeds Excel's column capacity; shorten or reformat the content")
            needed_last = last
            for row in self.rows:
                if not row.columns or all(not col.cards for col in row.columns):
                    continue
                try:
                    planned_cols = _row_columns(row, 2, last - 1)
                except ValueError as exc:
                    if "content is too narrow" in str(exc):
                        needed_last = max(needed_last, last * 2)
                        continue
                    raise
                for column, lo, hi in planned_cols:
                    for card in column.cards:
                        needed_last = max(
                            needed_last,
                            _card_needed_last(card, lo, hi, last, column_pixels, c),
                        )
            if needed_last == last:
                break
            last = needed_last
        panels, bindings, top, gutter_rows, separators = [], [], 7, {1, 6}, {}
        widths = dict.fromkeys(range(1, last + 1), column_pixels)
        for index, row in enumerate([*self.rows, None]):
            for element in self._separators.get(index, ()):
                separators[top] = element
                top += 1
            if row is None:
                break
            if not row.columns or all(not col.cards for col in row.columns):
                continue
            row_panels, row_bindings, bottom, gutters = row._plan(2, last - 1, top, widths, inset=1)
            panels.extend(row_panels)
            bindings.extend(row_bindings)
            gutter_rows.update(gutters)
            gutter_rows.add(bottom + 1)
            top = bottom + 2
        _materialize_charts(self.ws.parent, panels)
        body = "A:"+get_column_letter(last)
        c.configure_dashboard(self.ws, body_columns=body, column_width=column_width, theme=self.theme)
        result = c.add_dashboard_canvas(
            self.ws, "A1:{}{}".format(get_column_letter(last), top - 1), panels,
            theme=self.theme, title=self.title, subtitle=self.subtitle, banner_padding=True,
            gutter_rows=gutter_rows, gutter_px=column_pixels, pill=self.pill, back=self.back,
            separators=separators,
        )
        result["cards"] = bindings
        result["width_px"] = last*column_pixels
        result["gutter_px"] = column_pixels
        self.ws.print_area = result["occupied_range"]
        self.ws._excel_dashboard_canvas = True
        self.ws._excel_dashboard_end_row = top - 1
        self._render_result = result
        self._rendered = True
        return result
