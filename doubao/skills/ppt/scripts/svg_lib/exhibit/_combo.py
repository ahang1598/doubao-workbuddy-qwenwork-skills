"""Composite text–chart layouts for strategy pages (all fed to f.publish(*xml, frags=frags, ...)).

  period_notes   time series + short period takeaways above the matching years (no leader lines)
  panel_heads    2–3 panels side by side, each topped by a numbered one-line takeaway (key figure in accent)
  shared_time    two metrics stacked on ONE time axis (columns on top, lines below), one band through both
  (shared rows   = row_table with several data columns — see exhibit_help('shared_rows'))
"""

from __future__ import annotations

from html import escape

from ._frame import _box, _c
from ._palette import roles
from ._text import tw, wrap


def _rich(text, hl, C):
    t = escape(text)
    for h in ([hl] if isinstance(hl, str) else (hl or [])):
        t = t.replace(escape(h), f'<span color="{_c(C["accent"])}">{escape(h)}</span>')
    return t


def _panel_head(x, y, w, n, takeaway, chart_title, hl, C, font, numbered=True, note=None):
    """Numbered dot + bold takeaway (16pt, ≤2 lines) + optional ≤2-line explanation + grey chart title + rule.
    Returns (xml, bottom_y)."""
    tx = x + (34 if numbered else 0)
    lines = wrap(takeaway, 16, w - (tx - x) - 4, bold=True)
    if len(lines) > 2:
        raise ValueError(f"面板结论太长（{len(lines)} 行）：{takeaway!r} 缩到约 {int((w - 40) / 16 * 2)} 字以内，细节放图上标注")
    th = 24 * len(lines)
    out = []
    if numbered:
        out.append(f'<shape type="ellipse" topLeftX="{x:.0f}" topLeftY="{y:.0f}" width="24" height="24">'
                   f'<fill><fillColor color="{_c(C["main"])}"/></fill></shape>')
        out.append(_box(x, y, 24, 24, f"<p>{n}</p>", 12, "#FFFFFF", font, bold=True, align="center", valign="middle"))
    out.append(_box(tx, y - 1, w - (tx - x), th + 2, f'<p lineSpacing="multiple:1.15">{_rich(takeaway, hl, C)}</p>', 16,
                    C["ink"], font, bold=True))
    y2 = y + max(th, 24) + 6
    if note:
        from ._page import check_panel_note
        check_panel_note(takeaway, note, "panel_heads 诠释")
        nl = wrap(note, 13, w - (tx - x) - 4)
        if len(nl) > 2:
            raise ValueError(f"panel_heads 诠释 {note!r} 超过两行：缩到约 {int((w - 40) / 13 * 2)} 字")
        out.append(_box(tx, y2 - 2, w - (tx - x), 18 * len(nl) + 2, f'<p lineSpacing="multiple:1.2">{escape(note)}</p>', 13,
                        C["text"], font))
        y2 += 18 * len(nl) + 4
    if chart_title:
        y2 = max(y2, y + 24 * 2 + 6 + (18 * 2 + 4 if note else 0))   # fixed head height: charts start level
        out.append(_box(x, y2, w, 18, f"<p>{escape(chart_title)}</p>", 12, C["sub"], font))
        y2 += 20
    out.append(f'<line startX="{x:.0f}" startY="{y2 + 2:.0f}" endX="{x + w:.0f}" endY="{y2 + 2:.0f}">'
               f'<border color="{_c(C["grid"])}" width="1"/></line>')
    return "".join(out), y2 + 10


def panel_heads(f, panels, gap=36, numbered=True, palette=None, font="思源黑体", rules=True):
    """2–3 equal panels across the body of frame f, each with a numbered one-line takeaway on top.

    panels: [(takeaway, chart_title, highlight)] or [(takeaway, chart_title, highlight, note)] — highlight = the key
    figure(s) in the takeaway to colour accent; note = optional ≤2-line explanation under it (reason / implication, no
    repeated numbers).
    Each takeaway proves one step of the page title; read left → right they ARE the argument (no arrows needed).
    Returns (xml, boxes): boxes = [(x, y, w, h)] slide boxes for each panel's chart — build one Exhibit(w, h) per box
    and pass ex.to_slide(x=x, y=y) in frags. All panels get the same chart top (the tallest header)."""
    C = roles(palette)
    n = len(panels)
    W = f.right - f.left
    pw = (W - gap * (n - 1)) / n
    heads, bottoms = [], []
    from ._layouts import CLAIMS
    for i, p_ in enumerate(panels):
        tk, ct, hl = p_[:3]
        nt = p_[3] if len(p_) > 3 else None
        CLAIMS.append(str(tk))
        px = f.left + i * (pw + gap)
        xml, b = _panel_head(px, f.top, pw, i + 1, tk, ct, hl, C, font, numbered, note=nt)
        heads.append(xml)
        bottoms.append(b)
    top = max(bottoms)
    out = list(heads)
    if rules:
        for i in range(1, n):
            xl = f.left + i * (pw + gap) - gap / 2
            out.append(f'<line startX="{xl:.0f}" startY="{f.top:.0f}" endX="{xl:.0f}" endY="{f.bottom:.0f}">'
                       f'<border color="{_c(C["grid"])}" width="1"/></line>')
    return "".join(out), [(f.left + i * (pw + gap), top, pw, f.bottom - top) for i in range(n)]


def period_notes(f, periods, centers_x, band_w, top=None, focus=None, palette=None, font="思源黑体", height=64):
    """Short period takeaways ABOVE a time-series chart, each sitting over exactly the years it describes, with a
    thin colour bar marking the span — the reader sees "this sentence = these years" without leader lines.

    periods: [(i, j, lead, text)] category index range (inclusive) + bold lead + ≤14-char text. focus: index of the
    period that carries the page's argument (accent). centers_x: slide x of every category centre (see
    period_x(ex, r, x0)); band_w: slide width of one category band. Returns (xml, chart_top) — start the chart at
    chart_top (= top + height)."""
    C = roles(palette)
    top = f.top if top is None else top
    out = []
    for k, (i, j, lead, text) in enumerate(periods):
        xa, xb = centers_x[i] - band_w / 2, centers_x[j] + band_w / 2
        col = C["accent"] if k == focus else C["context"]
        out.append(f'<shape type="rect" topLeftX="{xa + 2:.0f}" topLeftY="{top:.0f}" width="{xb - xa - 4:.0f}" height="3">'
                   f'<fill><fillColor color="{_c(col)}"/></fill></shape>')
        w = xb - xa - 8
        if len(wrap(lead + text, 14, w - 4)) > 3:
            raise ValueError(f"时段说明太长：{lead}{text!r} 放不进 {w:.0f}px 宽（≤3 行），删字或合并时段")
        lc = C["accent"] if k == focus else C["ink"]
        out.append(_box(xa + 4, top + 8, w, height - 12,
                        f'<p lineSpacing="multiple:1.15"><span bold="true" color="{_c(lc)}">{escape(lead)}</span>'
                        f'{escape(text)}</p>', 14, C["text"], font))
    return "".join(out), top + height


def period_x(ex, r, x0):
    """Slide x of each category centre and the slide band width for a columns() result r drawn in ex placed at x0."""
    cs = r["centers"]
    step = (cs[1] - cs[0]) if len(cs) > 1 else r["bands"][0][1]
    return [x0 + c * ex.scale for c in cs], step * ex.scale


def shared_time(ex, cats, top, bottom, split=0.55, band=None, focus_label=None, gap=16, left=0,
                top_ticks=True, bottom_fmt=lambda v: f"{v:g}", top_fmt=None):
    """Combined dual-axis column + line chart in ONE plot frame on a shared time axis.

    top: (name, values, color?) drawn as columns on the left y-axis.
    bottom: [(name, values, color?)] drawn as lines on the right y-axis (first = protagonist with value labels;
    others context grey). band=(i, j, "label") frames a period across the single plot.
    Extra parameters (split, focus_label, gap) are accepted for backward compatibility.
    Returns dict(top=(y0, y1), bottom=(y0, y1), centers=[...], ax_top=ax_bar, ax_bottom=ax_line, r=r)."""
    import math
    from ._axes import Axes, nice_ticks, tick_fmt
    from ._marks import columns, dashed_box, legend, runs
    from ._page import _ov, _seg_hits_box
    from ._text import fmt

    C = ex.C
    nm, vals, *col = top
    bar_col = col[0] if col else C["main"]
    allv = [v for _, ys, *_ in bottom for v in ys if v is not None]
    lo, hi = (min(allv), max(allv)) if allv else (0.0, 1.0)
    span = (hi - lo) or max(abs(hi), 1.0)
    pad = span * 0.22
    r_ticks = nice_ticks(hi + pad, 4, lo - pad)
    t0, t1 = r_ticks[0], r_ticks[-1]

    right_pad = max((tw(bottom_fmt(t), 10.5) for t in r_ticks), default=24) + 14
    y_top = 24
    x0, x1 = left, max(left + 120, ex.w - right_pad)
    top_fmt_ = top_fmt or fmt

    ex._no_auto = getattr(ex, "_no_auto", 0) + 1   # dual-axis combo is one chart: never split into native parts
    ex._no_auto_combo = 1
    try:
        r = columns(ex, (x0, y_top, x1, ex.h), cats, [(nm, vals, bar_col)], show_grid=bool(top_ticks),
                    value_fmt=top_fmt_, legend_items=False, cagr=False, pad=0.45)
    finally:
        ex._no_auto -= 1
        ex._no_auto_combo = 0

    ax_bar = r["ax"]
    centers, bw = r["centers"], r["bands"][0][1]
    # Secondary y-axis shares the exact same plot rectangle as ax_bar; lines occupy the upper 72% so labels clear bars
    ax_line = Axes(ex, ax_bar.x, ax_bar.y, ax_bar.w, ax_bar.h, t1, ymin=t0, ticks=r_ticks)
    xr = ax_bar.x + ax_bar.w
    for t in r_ticks:
        ex.text(xr + 6, ax_line.sy(t) + 10.5 * 0.35, bottom_fmt(t), size=10.5, fill=C["axis"], anchor="start")

    leg_items = [(nm, bar_col, "square")]
    bar_tops = [r["tops"].get(c, r["tops"].get(str(c), ax_bar.sy(0))) for c in cats]
    bar_rects = [e["box"] for e in ex.reg if e["kind"] == "mark" and e["tag"] == "rect"]

    # Collect all marker positions AND segments across every line first so colliding bar labels stay clear of both
    all_dots = []
    pre_segs = []
    for k, (bn, ys, *bc) in enumerate(bottom):
        ys_ = list(ys) + [None] * (len(centers) - len(ys))
        all_dots.extend((c, ax_line.sy(v)) for c, v in zip(centers, ys_) if v is not None)
        for run in runs(centers, ys_):
            for (c0, v0), (c1, v1) in zip(run, run[1:]):
                pre_segs.append(((c0, ax_line.sy(v0)), (c1, ax_line.sy(v1))))
    r_pt = 3.2
    from ._page import _box_text, _frame_box, _glyph_box
    for e in ex.reg:
        if e["kind"] != "text":
            continue
        old_tag = e["tag"]
        h_box = e["box"][3] - e["box"][1]
        cx_e = (e["box"][0] + e["box"][2]) / 2
        same_col = [b for a, b in all_dots if abs(a - cx_e) < 6]
        if not same_col:
            continue
        cur_y = e["box"][3] - h_box * 0.15
        own_bar = next((rb for rb in bar_rects if rb[0] - 2 <= cx_e <= rb[2] + 2), None)
        # Nudge bar label if it hits a dot/segment OR sits within 18px above a marker (where the line's own value label needs room)
        hits_line = (any(_ov((cx_e - r_pt - 2, b - r_pt - 2, cx_e + r_pt + 2, b + r_pt + 2), e["box"]) for b in same_col)
                     or any(_seg_hits_box(p0, p1, e["box"], pad=1.5) for p0, p1 in pre_segs)
                     or any(0 <= b - cur_y <= 18 for b in same_col))
        if hits_line:
            # Prefer sitting cleanly inside the top of its own dark bar (white bold) when tall enough; else clear of all dots/segments
            inside_top = []
            if own_bar and own_bar[3] - own_bar[1] >= h_box + 14:
                inside_top = [own_bar[1] + h_box + 5, own_bar[1] + h_box + 19, (own_bar[1] + own_bar[3]) / 2 + h_box * 0.35]
            for cand_y in inside_top + [cur_y - 18, min(same_col) - r_pt - 8, cur_y + 20, max(same_col) + r_pt + 15]:
                cand_box = _box_text(cx_e, cand_y, old_tag, 10.5, "middle", 700)
                if cand_y <= 12 or cand_y >= ax_bar.sy(ax_bar.ymin) - 2:
                    continue
                if any(_ov((cx_e - r_pt - 2, b - r_pt - 2, cx_e + r_pt + 2, b + r_pt + 2), cand_box) for b in same_col):
                    continue
                if any(_seg_hits_box(p0, p1, cand_box, pad=1.5) for p0, p1 in pre_segs):
                    continue
                hit_bars = [rb for rb in bar_rects if _ov(cand_box, rb, pad=0.5)]
                in_bar = False
                if hit_bars:
                    if not all(rb[0] + 2 <= cand_box[0] and cand_box[2] <= rb[2] - 2
                               and rb[1] + 2 <= cand_box[1] and cand_box[3] <= rb[3] - 2 for rb in hit_bars):
                        continue
                    in_bar = True
                for i_el, s_el in enumerate(ex.el):
                    if s_el.startswith("<text") and f">{old_tag}</text>" in s_el and f'x="{cx_e:.1f}"' in s_el:
                        import re as _re
                        new_el = _re.sub(r'\by="[\d.]+"', f'y="{cand_y:.1f}"', s_el, count=1)
                        w_used = 700 if in_bar else 400
                        if in_bar:
                            new_el = _re.sub(r'\bfill="[^"]+"', 'fill="#FFFFFF"', new_el, count=1)
                            new_el = _re.sub(r'\bfont-weight="[^"]+"', 'font-weight="700"', new_el, count=1)
                        ex.el[i_el] = new_el
                        e["box"] = _box_text(cx_e, cand_y, old_tag, 10.5, "middle", w_used)
                        e["frame"] = _frame_box(cx_e, cand_y, old_tag, 10.5, "middle", w_used)
                        e["glyph"] = _glyph_box(cx_e, cand_y, old_tag, 10.5, "middle", w_used)
                        if in_bar:
                            e["fill"] = "#FFFFFF"
                        break
                break

    # Draw all series lines & markers so label placement knows every segment to avoid
    protag_pts = None
    for k, (bn, ys, *bc) in enumerate(bottom):
        colr = bc[0] if bc else (C["accent"] if k == 0 else C["context"])
        leg_items.append((bn, colr, "line"))
        ys = list(ys) + [None] * (len(centers) - len(ys))
        pts = [(c, ax_line.sy(v)) for c, v in zip(centers, ys) if v is not None]
        for run in runs(centers, ys):
            for (c0, v0), (c1, v1) in zip(run, run[1:]):
                ex.line(c0, ax_line.sy(v0), c1, ax_line.sy(v1), stroke=colr, width=2.2 if k == 0 else 1.6,
                        tag="series", whole=True)
        for a, b in pts:
            ex.circle(a, b, r_pt, "#FFFFFF", stroke=colr, width=1.5, register=False)
        known = [i for i, v in enumerate(ys) if v is not None]
        for i0, i1 in zip(known, known[1:]):
            if i1 - i0 > 1:
                ex.line(centers[i0], ax_line.sy(ys[i0]), centers[i1], ax_line.sy(ys[i1]),
                        stroke=colr, width=1.4, dash="4,3", tag="gap")
        if k == 0:
            protag_pts = (colr, ys, pts)

    if protag_pts is not None:
        from ._page import frame_w
        colr, ys, pts = protag_pts
        others = [o[1] for o in bottom[1:]]
        idx_ = [i for i, v in enumerate(ys) if v is not None]
        series_segs = [e["box"] for e in ex.reg if e["kind"] == "line" and e["tag"] == "series"]
        text_boxes = [e["box"] for e in ex.reg if e["kind"] == "text"]
        for (a, b), v, idx in zip(pts, [v for v in ys if v is not None], idx_):
            ov = [o[idx] for o in others if idx < len(o) and o[idx] is not None]
            above = not ov or v >= max(ov)
            txt = bottom_fmt(v)
            fw_ = max(tw(txt, 10.5, True), frame_w(txt, 10.5, True))
            # Keep every line label strictly attached to its own marker (within ~22px); never teleport to bar_top
            cands = [b - 10, b + 17, b - 21, b + 27] if above else [b + 17, b - 10, b + 27, b - 21]

            def _score(ly_):
                if ly_ < 12 or ly_ > ax_bar.sy(ax_bar.ymin) - 2:
                    return 1e6
                bx_ = (a - fw_ / 2 - 1.5, ly_ - 9.0, a + fw_ / 2 + 1.5, ly_ + 2.0)
                pen = 0.0
                for tb in text_boxes:
                    if _ov(bx_, tb, pad=1.5):
                        pen += 700
                for p0, p1 in series_segs:
                    if _seg_hits_box(p0, p1, bx_, pad=2.0):
                        pen += 900
                for rb in bar_rects:
                    # Fully inside a wide dark bar is crisp in white; straddling a narrow bar edge is undesirable
                    if _ov(bx_, rb, pad=1.0):
                        fully_in = (rb[0] + 2 <= bx_[0] and bx_[2] <= rb[2] - 2
                                    and rb[1] + 2 <= bx_[1] and bx_[3] <= rb[3] - 2)
                        pen += 35 if fully_in else 950
                return pen + abs(ly_ - b) * 0.4

            ly = min(cands, key=_score)
            bx_chosen = (a - fw_ / 2, ly - 8.5, a + fw_ / 2, ly + 1.0)
            in_bar = any(rb[0] + 1 <= bx_chosen[0] and bx_chosen[2] <= rb[2] - 1
                         and rb[1] + 1 <= bx_chosen[1] and bx_chosen[3] <= rb[3] - 1 for rb in bar_rects)
            straddles_bar = not in_bar and any(_ov(bx_chosen, rb, pad=0.5) for rb in bar_rects)
            if straddles_bar:
                # Narrow bar: place an opaque accent pill wider than the text frame so the label never overflows a container
                pw, ph = fw_ + 8.0, 15.0
                ex.rect(a - pw / 2, ly - 10.8, pw, ph, colr, register=False)
                ex.text(a, ly, txt, size=10.5, fill="#FFFFFF", anchor="middle", weight=700)
            else:
                ex.text(a, ly, txt, size=10.5, fill="#FFFFFF" if in_bar else colr, anchor="middle", weight=700)
            text_boxes.append(ex.reg[-1]["box"])

    legend(ex, ax_bar.x, 12, leg_items, size=10.5)
    if band:
        i, j, lab = band
        bx0 = r["bands"][i][0] - bw * 0.2
        bx1 = r["bands"][j][0] + bw * 1.2
        dashed_box(ex, bx0, max(y_top - 4, 18), min(bx1, xr + 2), ax_bar.sy(ax_bar.ymin) + 20, label=lab)
    ex.notes += 1
    ex.related = True
    plot_span = (ax_bar.y, ax_bar.y + ax_bar.h)
    return dict(top=plot_span, bottom=plot_span, centers=centers, ax_top=ax_bar, ax_bottom=ax_line, r=r)
