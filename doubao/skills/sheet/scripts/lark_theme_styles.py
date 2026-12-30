"""默认仅限从零在线直建飞书新表时取组件同款主题色和版式（编辑既有表除非用户明确要求调整样式/版式，否则禁止调用或套用 A 列留白与页头合并）。

    python3 scripts/lark_theme_styles.py --theme 湖蓝珊瑚                 # 颜色角色（带 #）
    python3 scripts/lark_theme_styles.py --primary "#C83E3B"            # 按主色生成主题
    python3 scripts/lark_theme_styles.py --theme 晴空明蓝 --sheet 明细 --table B5:F40 --total \
        --cols "日期:date,类别:list,说明:text:280,金额:money,状态:status"
        # 输出一个 styles 项：页头、表头、数据区、合计行、列宽行高、对齐和数字格式，放进 --styles 的 styles 数组

--table 的首行是表头，其余是数据行（--total 时末行是合计行）。表头在第 5 行时连同第 1–4 行页头
（第 2 行标题、第 3 行副标题）和 A 列页边一起排版，与 Book 生成的明细页一致。
不给 --cols 时只出颜色和行高，列宽、对齐（文本左、数值右、日期和短分类居中）自己按字段类型补。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import excel_component_core as c  # noqa: E402
from excel_design_controls import FORMATS, tone_colors  # noqa: E402
from excel_book import TEXT_MIN_WIDTH, Col, _KIND_ALIASES, _col_align, _sample_width_px  # noqa: E402

VALID_COL_KINDS = set(FORMATS) | set(_KIND_ALIASES)
SUPPORTED_KINDS_TEXT = "date/time/text/note/list/status/check/money/number/int/pct"

TEXT_DEFAULT_PX = {"text": 140, "note": 220, "list": 110}   # 没有数据可量时的文本列起步宽度

FONT = "微软雅黑"
# Book 明细页的行高（pt）换成飞书像素：px = pt × 4/3
PX = {"top": 16, "title": 42, "sub": 24, "gap": 10, "header": 32, "data": 28, "total": 32, "margin_col": 24}


def palette(colors):
    paper = colors["paper"]
    return {
        "theme": colors.get("label"),
        "title_text": c.title_ink(colors),
        "subtitle_text": colors["muted"],
        "header_fill": colors["tint"],
        "header_text": c.head_ink(colors),
        "text": colors["ink"],
        "muted_text": colors["muted"],
        "paper": paper,
        "canvas": colors["stripe"],
        "total_fill": colors.get("surface-sunken", colors["stripe"]),
        "line": colors["line"],
        "row_line": colors["table_line"],
        "vertical_line": c._mix_hex(colors["table_line"], paper, .5),
        "accent": colors["accent"],
        **{tone: dict(zip(("text", "fill"), tone_colors(colors, tone)))
           for tone in ("success", "warning", "danger", "info")},
        "series": list(colors.get("series", []))[:8],
        "font": FONT,
    }


def _col(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _letters(n):
    out = ""
    while n:
        n, r = divmod(n - 1, 26)
        out = chr(65 + r) + out
    return out


def _side(color):
    return {"style": "solid", "weight": "thin", "color": color}


def column_specs(spec, total):
    """"日期:date,说明:text:280,金额:money" → 每列宽度(px)、对齐、数字格式，口径同 book.table。"""
    out = []
    for part in [x for x in spec.split(",") if x.strip()]:
        tokens = [x.strip() for x in part.split(":")]
        name = tokens[0]
        kind = tokens[1] if len(tokens) > 1 and tokens[1] else "text"
        if kind.lower() not in VALID_COL_KINDS:
            raise SystemExit(
                f"--cols 未知列类型：{kind}（支持：{SUPPORTED_KINDS_TEXT}）"
            )
        width_raw = tokens[2] if len(tokens) > 2 else ""
        col = Col(name, kind)
        if total and col.kind in ("money", "number", "int"):
            col = Col(name, col.kind, total="sum")
        align = _col_align(col)
        if width_raw:
            if not width_raw.isdigit() or int(width_raw) <= 0:
                raise SystemExit(f"--cols 宽度必须为正整数 px：{part}")
            px = int(width_raw)
        else:
            px = max(c.numeric_width_px(name, 9) + 16, _sample_width_px(col) + 8,
                     TEXT_MIN_WIDTH.get(col.kind, 0) * 7 + 5, TEXT_DEFAULT_PX.get(col.kind, 0))
        out.append({"name": name, "kind": col.kind, "align": align, "px": round(px),
                    "number_format": None if col.kind in ("text", "note", "list", "status") else col.fmt})
    return out


def table_item(p, sheet, table, total=False, cols=None):
    m = re.fullmatch(r"([A-Z]+)(\d+):([A-Z]+)(\d+)", table.upper())
    if not m:
        raise SystemExit("--table 要写成 B5:H40 这样的 A1 区域")
    col_start, hr, col_end, last = _col(m[1]), int(m[2]), _col(m[3]), int(m[4])
    if hr < 1 or col_start < 1 or col_end > 16384 or col_end < col_start or last < hr + 1 + int(total):
        raise SystemExit("--table 行号须 >= 1、列号须在 A..XFD 范围内，且至少要有表头行和一行数据" + ("（带 --total 时另需合计行）" if total else ""))
    left_col, right_col = m[1].upper(), m[3].upper()

    def rng(row_start, row_end, col_a=left_col, col_b=right_col):
        return f"{col_a}{row_start}:{col_b}{row_end}"

    body_end = last - 1 if total else last
    line, row_line, vline = _side(p["line"]), _side(p["row_line"]), _side(p["vertical_line"])
    text = {"font_family": FONT, "vertical_alignment": "middle"}
    styles = [
        dict(text, range=rng(hr, hr), font_size=9, font_weight="bold", font_color=p["header_text"],
             background_color=p["header_fill"], word_wrap="auto-wrap",
             border_styles={"top": line, "bottom": line, "left": vline, "right": vline}),
        dict(text, range=rng(hr + 1, body_end), font_size=10, font_color=p["text"], background_color=p["paper"],
             border_styles={"bottom": row_line, "left": vline, "right": vline}),
    ]
    if total:
        styles.append(dict(text, range=rng(last, last), font_size=10, font_weight="bold",
                           font_color=p["header_text"], background_color=p["total_fill"],
                           border_styles={"top": line, "bottom": line, "left": vline, "right": vline}))
    else:
        styles.append({"range": rng(last, last), "border_styles": {"bottom": line}})
    # 外框：左右两条边用主线色
    styles.append({"range": rng(hr, last, left_col, left_col), "border_styles": {"left": line}})
    styles.append({"range": rng(hr, last, right_col, right_col), "border_styles": {"right": line}})
    rows = [{"range": f"{hr}:{hr}", "size": PX["header"]},
            {"range": f"{hr + 1}:{body_end}", "size": PX["data"]}]
    if total:
        rows.append({"range": f"{last}:{last}", "size": PX["total"]})
    item = {"name": sheet, "cell_styles": styles, "row_sizes": rows, "freeze": {"rows": hr}}
    col_sizes = []
    if cols:
        if len(cols) != col_end - col_start + 1:
            raise SystemExit(f"--cols 给了 {len(cols)} 列，--table 有 {col_end - col_start + 1} 列")
        col_fmts = []
        for i, spec in enumerate(cols):
            letter = _letters(col_start + i)
            col_sizes.append({"range": f"{letter}:{letter}", "size": spec["px"]})
            fmt = {"horizontal_alignment": spec["align"]}
            if spec["number_format"]:
                fmt["number_format"] = spec["number_format"]
            if spec["kind"] in ("text", "note"):
                fmt["word_wrap"] = "auto-wrap"
            if col_fmts and col_fmts[-1][2] == fmt:
                col_fmts[-1] = (col_fmts[-1][0], i, fmt)
            else:
                col_fmts.append((i, i, fmt))
        for start_i, end_i, fmt in col_fmts:
            styles.append(dict(fmt, range=f"{_letters(col_start + start_i)}{hr}:{_letters(col_start + end_i)}{last}"))
    if hr == 5:
        # 页头：第 2 行标题、第 3 行副标题，整段白底；A 列（当数据从 B 列起）和表格右侧各留 24px 页边
        if col_end > col_start:
            item["cell_merges"] = [{"range": rng(2, 2)}, {"range": rng(3, 3)}]
        styles[:0] = [
            dict(text, range=rng(2, 2), font_size=18, font_weight="bold", font_color=p["title_text"],
                 background_color=p["paper"], horizontal_alignment="left"),
            dict(text, range=rng(3, 3), font_size=9, font_color=p["subtitle_text"],
                 background_color=p["paper"], horizontal_alignment="left"),
        ]
        rows[:0] = [{"range": "1:1", "size": PX["top"]}, {"range": "2:2", "size": PX["title"]},
                    {"range": "3:3", "size": PX["sub"]}, {"range": "4:4", "size": PX["gap"]},
                    {"range": f"{last + 1}:{last + 1}", "size": PX["top"]}]
        if col_start > 1:
            col_sizes.append({"range": "A:A", "size": PX["margin_col"]})
        if col_end < 16384:
            col_sizes.append({"range": f"{_letters(col_end + 1)}:{_letters(col_end + 1)}", "size": PX["margin_col"]})
    if col_sizes:
        item["col_sizes"] = col_sizes
    return item


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--theme", default=c.DEFAULT_REPORT_THEME, help="主题预设名，见 ref-excel-visual-standards「配色与主题」")
    ap.add_argument("--primary", help="按主色生成主题，如 #C83E3B")
    ap.add_argument("--sheet", help="子表名；和 --table 一起给时输出 styles 项")
    ap.add_argument("--table", help="表头行到末行的区域，如 B5:H40")
    ap.add_argument("--total", action="store_true", help="--table 的末行是合计行")
    ap.add_argument(
        "--cols",
        help=(
            f"逐列 名称:类型[:宽度px]，类型同 book.table（{SUPPORTED_KINDS_TEXT}），"
            "给了就同时设列宽、对齐和数字格式"
        ),
    )
    a = ap.parse_args()
    colors = c.load_theme(c.workbook_theme(primary=a.primary) if a.primary else a.theme)
    p = palette(colors)
    if a.table:
        if not a.sheet:
            raise SystemExit("--table 需要同时给 --sheet")
        out = {
            "palette": p,
            "styles_item": table_item(
                p, a.sheet, a.table, a.total,
                column_specs(a.cols, a.total) if a.cols else None,
            ),
            "then": "默认仅用于从零新建表的 --styles {\"styles\":[...]}；新建子表再执行 +sheet-hide-gridline（编辑既有表除非用户明确要求调整样式/版式，否则禁止套用本输出、A 列留白或页头合并）",
        }
    else:
        out = p
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
