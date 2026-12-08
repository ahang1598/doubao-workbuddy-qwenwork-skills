"""统一 API: draw_funnel(data, variant, palette, ...) / make_funnel_classic(...) -> str (SVG)

版式与 exhibit 库漏斗图（exhibit.funnel）对齐：
- 居中水平矩形条（宽度按 0.18 + 0.82 * √(v / max_v) 压缩，保证尾部环节清晰可见）
- 相邻两层之间用浅灰连接梯形承接，最大流失环节连接梯形采用半透明强调色高亮
- 左侧右对齐列出各阶段名称（可选副描述显示在名称下方）
- 数值在条宽足够时白色粗体居中置于条内，条过窄时自动移至条右侧
- 右侧在相邻两层间隙处标注转化率 "→ XX%"，并在最低转化步骤旁高亮标注 "最大流失" / "Biggest drop"
"""

from __future__ import annotations

import math

from .._common import (
    _dispatch_to_svg_lib,
    _estimate_label_width_px,
    _legacy_inks,
    _prepend_bg_if_dark,
    _resolve_font,
    _resolve_palette,
    _rgb_tuple,
    _rgba_with_alpha,
    _variant_is_classic,
    _xesc,
)
from ._shared import (
    has_cjk,
    resolve_palette,
    svg_close,
    svg_open,
    tr,
)

SUPPORTED_VARIANTS = ("default_flat", "rectangle_flat", "bar_lollipop", "nested_arrow", "pyramid_flat")


def _validate_stage_values(values, allow_increase):
    if len(values) < 2 or any(not math.isfinite(v) or v < 0 for v in values) or values[0] <= 0:
        raise ValueError("funnel: need at least two finite nonnegative stage values and a positive first stage")
    if not allow_increase and any(b > a for a, b in zip(values, values[1:])):
        raise ValueError("funnel: stages increase; use allow_increase=True only for documented re-entry or inflow")


def _fmt_value(v: float) -> str:
    v = float(v)
    if v >= 10000:
        return f"{v:,.0f}"
    if v >= 100 or float(int(v)) == v:
        return f"{v:,.0f}"
    return f"{v:g}"


def _tw(text: str, fs: float, bold: bool = False) -> float:
    return _estimate_label_width_px(str(text), fs, 0.0, bold=bold) * 1.08 + fs * 0.25


def _mix_hex_rgba(col_a: str, col_b: str, t: float) -> str:
    ra, ga, ba = _rgb_tuple(col_a)
    rb, gb, bb = _rgb_tuple(col_b)
    r = int(round(ra + (rb - ra) * t))
    g = int(round(ga + (gb - ga) * t))
    b = int(round(ba + (bb - ba) * t))
    return f"rgba({r},{g},{b},1)"


def _resolve_exhibit_colors(pal: dict) -> dict:
    """Map chart-svg palette keys onto exhibit funnel colour roles (main, accent, light2, ink, sub, bg)."""
    ink = pal.get("ink", "rgba(22,40,60,1)")
    accent = pal.get("accent", "rgba(21,128,196,1)")
    bg = pal.get("bg") or "rgba(255,255,255,1)"
    sub = pal.get("muted", _rgba_with_alpha(ink, 0.62))

    bg_r, bg_g, bg_b = _rgb_tuple(bg)
    bg_luma = 0.299 * bg_r + 0.587 * bg_g + 0.114 * bg_b
    dark_bg = bg_luma < 110

    if dark_bg:
        main = pal.get("secondary", _mix_hex_rgba(ink, bg, 0.35))
        light2 = _rgba_with_alpha(ink, 0.14)
        bar_text = "rgba(255,255,255,0.98)"
    else:
        # Consulting / exhibit style: deep main bar colour + crisp accent for focus / biggest drop + soft connector band
        ir, ig, ib = _rgb_tuple(ink)
        sec = pal.get("secondary")
        if sec:
            sr, sg, sb = _rgb_tuple(sec)
            sec_luma = 0.299 * sr + 0.587 * sg + 0.114 * sb
            main = sec if sec_luma < 135 else ink
        else:
            main = ink if (0.299 * ir + 0.587 * ig + 0.114 * ib) < 120 else "rgba(18,52,86,1)"
        light2 = _mix_hex_rgba(main, "rgba(255,255,255,1)", 0.88)
        bar_text = "rgba(255,255,255,1)"

    return {
        "main": main,
        "accent": accent,
        "light2": light2,
        "ink": ink,
        "sub": sub,
        "bg": bg,
        "bar_text": bar_text,
    }


def _is_focus(focus, idx: int, label: str) -> bool:
    if focus is None:
        return False
    if callable(focus):
        return bool(focus(label))
    if isinstance(focus, int):
        return idx == focus
    if isinstance(focus, str):
        return label == focus
    if isinstance(focus, (list, tuple, set, frozenset)):
        return label in focus or idx in focus
    return False


def _render_exhibit_funnel_body(
    *,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    labels: list[str],
    values: list[float],
    descriptions: list[str] | None,
    colors: dict,
    body_font: str,
    fs: float,
    focus=None,
    targets=None,
    show_conversion: bool = True,
    zh: bool | None = None,
) -> str:
    """Core exhibit-style funnel geometry inside box (x0, y0, x1, y1)."""
    n = len(values)
    top = max(values) or 1.0
    strict_cohort = all(b <= a and a > 0 for a, b in zip(values, values[1:]))
    rates = [(values[i + 1] / values[i]) if values[i] > 0 else 0.0 for i in range(n - 1)]

    worst = None
    if show_conversion and rates and strict_cohort:
        worst = min(range(n - 1), key=lambda i: rates[i])
        if targets is not None:
            if len(targets) != n - 1:
                raise ValueError(f"funnel: targets must have {n - 1} entries, got {len(targets)}")
            gaps = [(rates[i] / targets[i] - 1.0, i) for i in range(n - 1) if targets[i]]
            if gaps:
                worst = min(gaps)[1]

    use_zh = has_cjk(labels + ([d for d in (descriptions or []) if d])) if zh is None else zh
    drop_note = ("最大流失" if use_zh else tr("Biggest drop")) if (worst is not None and n > 2) else ""

    fs_desc = max(10.0, round(fs * 0.82, 1))
    fs_rate = max(11.0, round(fs * 0.96, 1))

    label_w = max(_tw(lb, fs, bold=True) for lb in labels)
    if descriptions:
        desc_w = max((_tw(d, fs_desc, bold=False) for d in descriptions if d), default=0.0)
        label_w = max(label_w, min(desc_w, (x1 - x0) * 0.28))
    lw = label_w + 18.0

    if show_conversion and n >= 2:
        sample_rate = max((f"→ {r:.0%}" for r in rates), key=len, default="→ 100%")
        rw = _tw(f"{sample_rate}  {drop_note}".strip(), fs_rate, bold=True) + 18.0
    else:
        max_val_lbl = max((_tw(_fmt_value(v), fs, bold=True) for v in values), default=40.0)
        rw = max_val_lbl + 16.0

    a = x0 + lw
    b = max(a + 80.0, x1 - rw)
    cx = (a + b) / 2.0
    half = (b - a) / 2.0

    bh = (y1 - y0) / (n + (n - 1) * 0.55)
    gap = bh * 0.55

    parts: list[str] = []

    # Draw connector trapezoids first so sharp bar edges sit cleanly on top
    for i in range(n - 1):
        v1, v2 = values[i], values[i + 1]
        w1 = half * (0.18 + 0.82 * math.sqrt(v1 / top)) if v1 > 0 else 1.5
        w2 = half * (0.18 + 0.82 * math.sqrt(v2 / top)) if v2 > 0 else 1.5
        yt = y0 + i * (bh + gap)
        yb = yt + bh
        yn = yb + gap
        bad = worst is not None and i == worst and n > 2
        conn_fill = colors["accent"] if bad else colors["light2"]
        op_attr = ' fill-opacity="0.32"' if bad else ""
        parts.append(
            f'<path d="M {cx - w1:.1f} {yb:.1f} L {cx + w1:.1f} {yb:.1f} '
            f'L {cx + w2:.1f} {yn:.1f} L {cx - w2:.1f} {yn:.1f} Z" '
            f'fill="{conn_fill}"{op_attr} data-role="funnel-connector"/>'
        )
        if show_conversion:
            lab = f"→ {rates[i]:.0%}"
            ty = yb + gap / 2.0 + fs_rate * 0.36
            r_col = colors["accent"] if bad else colors["sub"]
            r_wt = "700" if bad else "500"
            parts.append(
                f'<text x="{b + 10:.1f}" y="{ty:.1f}" font-family="{_xesc(body_font)}" '
                f'font-size="{fs_rate:.1f}" font-weight="{r_wt}" fill="{r_col}" '
                f'data-role="funnel-rate">{_xesc(lab)}</text>'
            )
            if bad and drop_note:
                nx = b + 18.0 + _tw(lab, fs_rate, bold=True)
                parts.append(
                    f'<text x="{nx:.1f}" y="{ty:.1f}" font-family="{_xesc(body_font)}" '
                    f'font-size="{fs_rate:.1f}" font-weight="700" fill="{colors["accent"]}" '
                    f'data-role="funnel-drop-note">{_xesc(drop_note)}</text>'
                )

    # Draw horizontal bars, left stage labels (+ optional sub-description), and centred/outside values
    for i, (nm, v) in enumerate(zip(labels, values)):
        yt = y0 + i * (bh + gap)
        cy = yt + bh / 2.0
        w = half * (0.18 + 0.82 * math.sqrt(v / top)) if v > 0 else 1.5
        on = _is_focus(focus, i, nm)
        bar_col = colors["accent"] if on else colors["main"]
        parts.append(
            f'<rect x="{cx - w:.1f}" y="{yt:.1f}" width="{2 * w:.1f}" height="{bh:.1f}" '
            f'fill="{bar_col}" data-role="bar" data-stage="{_xesc(nm)}" data-value="{v:g}"/>'
        )

        desc = descriptions[i].strip() if (descriptions and descriptions[i]) else ""
        can_two_line = bool(desc) and (bh + gap * 0.6 >= fs + fs_desc + 6.0)
        if can_two_line:
            lbl_y = cy - fs_desc * 0.45 + fs * 0.32
            desc_y = lbl_y + fs_desc * 1.18 + 2.0
            parts.append(
                f'<text x="{a - 14:.1f}" y="{lbl_y:.1f}" text-anchor="end" '
                f'font-family="{_xesc(body_font)}" font-size="{fs:.1f}" '
                f'font-weight="{"700" if on else "600"}" fill="{colors["ink"]}" '
                f'data-role="stage-label">{_xesc(nm)}</text>'
            )
            max_chars = max(6, int((lw - 18) / max(fs_desc * 0.95, 1.0)))
            shown_desc = desc if _tw(desc, fs_desc) <= lw - 14 else (desc[: max_chars - 1] + "…")
            parts.append(
                f'<text x="{a - 14:.1f}" y="{desc_y:.1f}" text-anchor="end" '
                f'font-family="{_xesc(body_font)}" font-size="{fs_desc:.1f}" '
                f'fill="{colors["sub"]}" data-role="stage-desc">{_xesc(shown_desc)}</text>'
            )
        else:
            parts.append(
                f'<text x="{a - 14:.1f}" y="{cy + fs * 0.36:.1f}" text-anchor="end" '
                f'font-family="{_xesc(body_font)}" font-size="{fs:.1f}" '
                f'font-weight="{"700" if on else "500"}" fill="{colors["ink"]}" '
                f'data-role="stage-label">{_xesc(nm)}</text>'
            )

        val_txt = _fmt_value(v)
        if 2 * w > _tw(val_txt, fs, bold=True) + 14.0 and bh > fs + 4.0:
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + fs * 0.36:.1f}" text-anchor="middle" '
                f'font-family="{_xesc(body_font)}" font-size="{fs:.1f}" font-weight="700" '
                f'fill="{colors["bar_text"]}" data-role="stage-value">{_xesc(val_txt)}</text>'
            )
        else:
            # Place right of bar; if it would collide with the conversion label zone, keep inside Plot b
            vx = cx + w + 8.0
            parts.append(
                f'<text x="{vx:.1f}" y="{cy + fs * 0.36:.1f}" text-anchor="start" '
                f'font-family="{_xesc(body_font)}" font-size="{fs:.1f}" font-weight="700" '
                f'fill="{colors["ink"]}" data-role="stage-value">{_xesc(val_txt)}</text>'
            )

    return "".join(parts)


def draw_funnel(
    data: dict,
    variant: str = "default_flat",
    palette: str | dict = "archive_ink",
    width: float = 900,
    height: float = 540,
    title: str | None = None,
    subtitle: str | None = None,
    multi_mode: str = "auto",
) -> str:
    """Unified exhibit-style funnel renderer for svg_lib."""
    del multi_mode  # Conversion rates and biggest-drop highlight are integrated directly into the exhibit layout
    if variant not in SUPPORTED_VARIANTS:
        raise ValueError(f"unknown variant {variant!r}. Supported: {', '.join(SUPPORTED_VARIANTS)}")

    stages = data.get("stages") or []
    if not stages or len(stages) < 2:
        raise ValueError("draw_funnel: data['stages'] needs at least 2 entries")

    labels = [str(s[0]) for s in stages]
    values = [float(s[1]) for s in stages]
    _validate_stage_values(values, data.get("allow_increase", False))

    descs = data.get("descriptions")
    if descs is not None and len(descs) != len(stages):
        raise ValueError("draw_funnel: descriptions must match stages length")

    pal = resolve_palette(palette) if isinstance(palette, str) else _resolve_palette(palette)
    colors = _resolve_exhibit_colors(pal)
    body_font, head_font = _resolve_font(data.get("font_family"))

    W, H = float(width), float(height)
    ml = mr = max(24.0, round(W * 0.045))
    fs_base = max(13.0, min(18.0, min(W, H) * 0.028))
    if len(stages) >= 7:
        fs_base = max(11.5, fs_base * 0.86)

    parts: list[str] = []
    y_cursor = 24.0
    if title:
        fs_title = round(fs_base * 1.45, 1)
        parts.append(
            f'<text x="{ml:.1f}" y="{y_cursor + fs_title * 0.85:.1f}" '
            f'font-family="{_xesc(head_font)}" font-size="{fs_title:.1f}" '
            f'font-weight="700" fill="{colors["ink"]}">{_xesc(title)}</text>'
        )
        y_cursor += fs_title * 1.25 + 4.0
    if subtitle:
        fs_sub = round(fs_base * 0.92, 1)
        parts.append(
            f'<text x="{ml:.1f}" y="{y_cursor + fs_sub * 0.85:.1f}" '
            f'font-family="{_xesc(body_font)}" font-size="{fs_sub:.1f}" '
            f'fill="{colors["sub"]}">{_xesc(subtitle)}</text>'
        )
        y_cursor += fs_sub * 1.3 + 6.0
    if title or subtitle:
        parts.append(
            f'<line x1="{ml:.1f}" y1="{y_cursor:.1f}" x2="{W - mr:.1f}" y2="{y_cursor:.1f}" '
            f'stroke="{colors["ink"]}" stroke-opacity="0.18" stroke-width="0.8"/>'
        )
        y_cursor += 16.0

    y_bot = H - 24.0
    parts.append(
        _render_exhibit_funnel_body(
            x0=ml,
            y0=y_cursor,
            x1=W - mr,
            y1=y_bot,
            labels=labels,
            values=values,
            descriptions=descs,
            colors=colors,
            body_font=body_font,
            fs=fs_base,
            focus=data.get("focus"),
            targets=data.get("targets"),
            show_conversion=data.get("show_conversion", True),
        )
    )
    return svg_open(0, 0, W, H, bg=colors["bg"]) + "".join(parts) + svg_close()


def make_funnel_classic(
    stages,
    stage_labels=None,
    stage_descriptions=None,
    title: str | None = None,
    subtitle: str | None = None,
    figure_label: str | None = None,
    note: str | None = None,
    show_drop_off: bool = True,
    show_cumulative: bool = True,
    show_insights: bool = True,
    width: float = 960,
    height: float | None = None,
    footer: str | None = None,
    primary_rgb=None,
    max_half_w=None,
    min_half_w=None,
    font_family: str | None = None,
    palette=None,
    variant: str | None = None,
    allow_increase: bool = False,
    focus=None,
    targets=None,
) -> str:
    """转化漏斗图（与 exhibit 库 funnel 相同版式：居中 √ 压缩水平条 + 层间梯形连接带 + 右侧相邻转化率与最大流失高亮）。

    保留原有全部参数签名以确保向下兼容。
    """
    del show_cumulative, show_insights, primary_rgb, max_half_w, min_half_w
    if not stages or len(stages) < 2:
        raise ValueError("funnel_classic: need at least 2 stages")
    if stage_labels is None:
        stage_labels = [f"Stage {i + 1}" for i in range(len(stages))]
    if len(stage_labels) != len(stages):
        raise ValueError(f"funnel_classic: labels count {len(stage_labels)} != stages count {len(stages)}")
    if stage_descriptions is not None and len(stage_descriptions) != len(stages):
        raise ValueError(f"funnel_classic: descriptions count {len(stage_descriptions)} != stages count {len(stages)}")

    values = [float(v) for v in stages]
    labels = [str(s) for s in stage_labels]

    if not _variant_is_classic("funnel_classic", variant):
        _data = {
            "stages": list(zip(labels, values)),
            "descriptions": stage_descriptions,
            "allow_increase": allow_increase,
            "font_family": font_family,
            "focus": focus,
            "targets": targets,
            "show_conversion": show_drop_off,
        }
        return _dispatch_to_svg_lib(
            "funnel_classic",
            variant,
            _data,
            title=title,
            subtitle=subtitle,
            figure_label=figure_label,
            palette=palette,
            font_family=font_family,
            width=width,
            height=height,
        )

    _validate_stage_values(values, allow_increase)

    _pal = _resolve_palette(palette)
    body_font, head_font = _resolve_font(font_family)
    _INK, _INK6, _INK4, _, _, _ = _legacy_inks(_pal)
    colors = _resolve_exhibit_colors(_pal)
    c_bg = _pal.get("bg")
    note_text = note or footer

    n = len(values)
    W = float(width)
    if height is None:
        base_row = 58.0 if stage_descriptions else 50.0
        header_est = (56.0 if title else 0.0) + (26.0 if subtitle else 0.0) + (24.0 if figure_label else 0.0)
        footer_est = 46.0 if note_text else 24.0
        H = max(320.0, header_est + n * base_row + (n - 1) * base_row * 0.52 + footer_est + 28.0)
    else:
        H = float(height)

    ml = mr = max(24.0, min(64.0, round(W * 0.045)))
    fs_base = max(13.0, min(18.0, min(W, H) * 0.03))
    if n >= 7:
        fs_base = max(11.5, fs_base * 0.85)

    parts: list[str] = []
    if c_bg:
        parts.append(f'<rect width="{W:g}" height="{H:g}" fill="{colors["bg"]}"/>')

    y_top = 22.0
    if figure_label:
        fs_fig = max(11.0, round(fs_base * 0.78, 1))
        parts.append(
            f'<text x="{ml:.1f}" y="{y_top + fs_fig * 0.85:.1f}" font-family="{_xesc(body_font)}" '
            f'font-size="{fs_fig:.1f}" font-weight="600" fill="{colors["sub"]}" '
            f'letter-spacing=".08em">{_xesc(figure_label)}</text>'
        )
        y_top += fs_fig * 1.35 + 4.0
    if title:
        fs_title = max(18.0, round(fs_base * 1.45, 1))
        parts.append(
            f'<text x="{ml:.1f}" y="{y_top + fs_title * 0.85:.1f}" font-family="{_xesc(head_font)}" '
            f'font-size="{fs_title:.1f}" font-weight="700" fill="{colors["ink"]}">{_xesc(title)}</text>'
        )
        y_top += fs_title * 1.25 + 4.0
    if subtitle:
        fs_sub = max(12.0, round(fs_base * 0.92, 1))
        parts.append(
            f'<text x="{ml:.1f}" y="{y_top + fs_sub * 0.85:.1f}" font-family="{_xesc(body_font)}" '
            f'font-size="{fs_sub:.1f}" fill="{colors["sub"]}">{_xesc(subtitle)}</text>'
        )
        y_top += fs_sub * 1.3 + 6.0
    if title or subtitle or figure_label:
        parts.append(
            f'<line x1="{ml:.1f}" y1="{y_top:.1f}" x2="{W - mr:.1f}" y2="{y_top:.1f}" '
            f'stroke="{_INK4}" stroke-width="0.7"/>'
        )
        y_top += 14.0

    fs_note = max(11.0, round(fs_base * 0.82, 1))
    y_bot = H - (fs_note + 32.0 if note_text else 20.0)
    if (y_bot - y_top) / max(1.0, n + (n - 1) * 0.55) < 14.0:
        raise ValueError("funnel_classic needs a taller canvas for all stages")

    parts.append(
        _render_exhibit_funnel_body(
            x0=ml,
            y0=y_top,
            x1=W - mr,
            y1=y_bot,
            labels=labels,
            values=values,
            descriptions=stage_descriptions,
            colors=colors,
            body_font=body_font,
            fs=fs_base,
            focus=focus,
            targets=targets,
            show_conversion=show_drop_off,
        )
    )

    if note_text:
        foot_y = H - 16.0
        parts.append(
            f'<line x1="{ml:.1f}" y1="{foot_y - fs_note - 6:.1f}" x2="{W - mr:.1f}" y2="{foot_y - fs_note - 6:.1f}" '
            f'stroke="{_INK4}" stroke-width="0.5"/>'
        )
        parts.append(
            f'<text x="{ml:.1f}" y="{foot_y:.1f}" font-family="{_xesc(body_font)}" '
            f'font-size="{fs_note:.1f}" fill="{colors["sub"]}">'
            f'<tspan font-weight="600">{_xesc(tr("Notes."))}</tspan> {_xesc(note_text)}</text>'
        )

    svg_result = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {int(round(W))} {int(round(H))}">{"".join(parts)}</svg>'
    return _prepend_bg_if_dark(svg_result, _pal)
