# -*- coding: utf-8 -*-
"""示意图的可编辑 PPT 版（时间轴 / 股权结构 / 产业链这类图要能直接改）。

和 charts.py 画的 PNG 同一套配色与排布，但用 PPT 形状（文本框、线、色块）画，每页一张图，
用户在 PowerPoint / WPS 里能直接改文字、挪位置、换颜色。

用法：
    from diagram_pptx import Deck
    deck = Deck(org="XX证券研究所")
    deck.timeline("公司发展历程（三个阶段）", [("起始年", "公司成立"), ...], stages=[("起步期", "起始年", "结束年"), ...], source="公司官网")
    deck.structure("股权结构", center="XX（000000.SZ）", parents=[("实控人", "35%")], children=[("子公司A", "100%")], source="公司公告")
    deck.chain("产业链", [("上游", ["原料A", "原料B"]), ("中游", ["本公司"]), ("下游", ["客户"])], highlight="中游", source="XX证券研究所绘制")
    deck.save("<公司>-示意图-YYYYMMDD.pptx")
"""
import re
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

RED = RGBColor(0xBC, 0x13, 0x1B); DARK = RGBColor(0x26, 0x26, 0x26); GREY = RGBColor(0x4D, 0x4D, 0x4F)
LIGHT = RGBColor(0xA6, 0xA6, 0xA6); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LANES = [RGBColor(0xFB, 0xE4, 0xD5), RGBColor(0xF2, 0xF2, 0xF2), RGBColor(0xFD, 0xF0, 0xE6), RGBColor(0xED, 0xED, 0xED)]
FONT = "微软雅黑"


def _year(v):
    m = re.search(r"\d{4}", str(v)); return int(m.group()) if m else None


class Deck:
    W = Inches(13.333); H = Inches(7.5)

    def __init__(self, org="XX证券研究所", font=FONT):
        self.prs = Presentation(); self.prs.slide_width = self.W; self.prs.slide_height = self.H
        self.org = org; self.font = font; self.n = 0

    # ---------- 基础形状 ----------
    def _slide(self, title, source):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        self._text(s, Inches(0.5), Inches(0.3), Inches(12.3), Inches(0.6), f"图表{self.n}：{title}", size=20, bold=True, color=RED, align=PP_ALIGN.LEFT)
        src = str(source)
        if not src.startswith("资料来源"):
            src = f"资料来源：{src}" + ("" if "研究所" in src else f"，{self.org}")
        self._text(s, Inches(0.5), Inches(6.9), Inches(12.3), Inches(0.4), src, size=11, color=GREY, align=PP_ALIGN.LEFT)
        return s

    def _text(self, s, x, y, w, h, txt, size=12, bold=False, color=DARK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
        tb = s.shapes.add_textbox(x, y, w, h); tf = tb.text_frame; tf.word_wrap = True
        tf.vertical_anchor = anchor; tf.margin_left = tf.margin_right = Inches(0.03); tf.margin_top = tf.margin_bottom = Inches(0.02)
        lines = str(txt).split("\n")
        for i, ln in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align; r = p.add_run(); r.text = ln
            r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = self.font
        return tb

    def _box(self, s, x, y, w, h, txt, fill=WHITE, line=RED, color=DARK, size=12, bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
        b = s.shapes.add_shape(shape, x, y, w, h)
        b.fill.solid(); b.fill.fore_color.rgb = fill
        if line is None: b.line.fill.background()
        else: b.line.color.rgb = line; b.line.width = Pt(1)
        b.shadow.inherit = False
        tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.05)
        for i, ln in enumerate(str(txt).split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = self.font
        return b

    def _line(self, s, x1, y1, x2, y2, color=RED, width=1.5, dash=False):
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x1, y1, x2, y2)
        c.line.color.rgb = color; c.line.width = Pt(width)
        if dash:
            from pptx.enum.dml import MSO_LINE
            c.line.dash_style = MSO_LINE.DASH
        return c

    # ---------- 时间轴 ----------
    def timeline(self, title, events, stages=None, source="公司官网"):
        """events: [(年份, 事件), ...]；stages: [(阶段名, 起年, 止年), ...] 画泳道（和正文分阶段一致）。"""
        s = self._slide(title, source)
        n = max(len(events), 1)
        x0, x1 = Inches(0.8), Inches(12.5); y_axis = Inches(3.9)
        slot = (x1 - x0) / n
        years = [_year(y) for y, _ in events]
        if stages:
            top, bot = Inches(1.1), Inches(6.7)
            for si, st in enumerate(stages):
                a, b = _year(st[1]), _year(st[2])
                idx = [i for i, y in enumerate(years) if y is not None and a <= y <= b]
                if not idx: continue
                lx = x0 + int(slot * min(idx)) if si else x0 - Inches(0.3)
                rx = x0 + int(slot * (max(idx) + 1)) if si < len(stages) - 1 else x1 + Inches(0.3)
                band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, lx, top, rx - lx, bot - top)
                band.fill.solid(); band.fill.fore_color.rgb = LANES[si % len(LANES)]; band.line.fill.background(); band.shadow.inherit = False
                self._text(s, lx, top + Inches(0.05), rx - lx, Inches(0.45), f"{st[0]}（{a}–{b}）", size=14, bold=True, color=RED)
                if si: self._line(s, lx, top, lx, bot, color=RED, width=0.75, dash=True)
        self._line(s, x0 - Inches(0.3), y_axis, x1 + Inches(0.3), y_axis, color=RED, width=2)
        for i, (yr, txt) in enumerate(events):
            cx = x0 + int(slot * (i + 0.5)); up = i % 2 == 0
            dot = s.shapes.add_shape(MSO_SHAPE.OVAL, cx - Inches(0.08), y_axis - Inches(0.08), Inches(0.16), Inches(0.16))
            dot.fill.solid(); dot.fill.fore_color.rgb = RED; dot.line.color.rgb = WHITE; dot.shadow.inherit = False
            stem_end = y_axis - Inches(0.35) if up else y_axis + Inches(0.35)
            self._line(s, cx, y_axis, cx, stem_end, color=RED, width=0.75)
            w = int(slot * 1.9); tx = cx - w // 2
            if up:
                self._text(s, tx, stem_end - Inches(0.4), w, Inches(0.4), str(yr), size=12, bold=True, color=RED, anchor=MSO_ANCHOR.BOTTOM)
                self._text(s, tx, stem_end - Inches(1.9), w, Inches(1.5), txt, size=11, color=DARK, anchor=MSO_ANCHOR.BOTTOM)
            else:
                self._text(s, tx, stem_end, w, Inches(0.4), str(yr), size=12, bold=True, color=RED, anchor=MSO_ANCHOR.TOP)
                self._text(s, tx, stem_end + Inches(0.4), w, Inches(1.5), txt, size=11, color=DARK, anchor=MSO_ANCHOR.TOP)
        return s

    # ---------- 股权 / 组织结构 ----------
    def structure(self, title, center, parents=(), children=(), parent_title="控股股东、实际控制人及一致行动人", child_title="主要子公司", source="公司公告"):
        s = self._slide(title, source)
        parents, children = list(parents), list(children)
        cx, cy = self.W // 2, Inches(3.9)
        cw, chh = Inches(3.2), Inches(0.8)
        self._box(s, cx - cw // 2, cy - chh // 2, cw, chh, center, fill=RED, line=None, color=WHITE, size=14, bold=True)
        def row(items, y, label, above):
            if not items: return
            n = len(items); bw = min(Inches(2.3), int((self.W - Inches(1.6)) / n) - Inches(0.2)); gap = Inches(0.2)
            total = n * bw + (n - 1) * gap; x = (self.W - total) // 2
            self._text(s, Inches(0.5), y - Inches(0.55) if above else y - Inches(0.75), Inches(6), Inches(0.35), label, size=11, color=RED, align=PP_ALIGN.LEFT)
            for i, (nm, pct) in enumerate(items):
                bx = x + i * (bw + gap)
                self._box(s, bx, y, bw, Inches(0.75), nm, size=11)
                self._text(s, bx, y + Inches(0.78) if above else y - Inches(0.38), bw, Inches(0.35), str(pct), size=11, bold=True)
                mid = bx + bw // 2
                if above: self._line(s, mid, y + Inches(1.1), mid, cy - chh // 2, color=GREY, width=0.75)
                else: self._line(s, mid, cy + chh // 2, mid, y - Inches(0.05), color=GREY, width=0.75)
        row(parents, Inches(1.5), parent_title, True)
        row(children, Inches(5.2), child_title, False)
        return s

    # ---------- 产业链 ----------
    def chain(self, title, stages, highlight=None, source="XX证券研究所绘制"):
        """stages: [(环节名, [参与方/产品, ...]), ...]，从左到右；highlight 高亮本公司所在环节。"""
        s = self._slide(title, source)
        n = max(len(stages), 1); gap = Inches(0.35)
        col_w = int((self.W - Inches(1.0) - gap * (n - 1)) / n); x = Inches(0.5); top = Inches(1.3)
        for i, (name, items) in enumerate(stages):
            hl = highlight is not None and (highlight == name or highlight in name)
            self._box(s, x, top, col_w, Inches(0.7), name, fill=RED if hl else WHITE, line=RED, color=WHITE if hl else RED, size=14, bold=True, shape=MSO_SHAPE.RECTANGLE)
            y = top + Inches(0.95)
            for it in items:
                self._box(s, x + Inches(0.15), y, col_w - Inches(0.3), Inches(0.6), it, fill=RGBColor(0xFB, 0xE4, 0xD5) if hl else WHITE, line=RED if hl else LIGHT, size=11)
                y += Inches(0.75)
            if i < n - 1:
                ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + col_w + Inches(0.03), top + Inches(0.15), gap - Inches(0.06), Inches(0.4))
                ar.fill.solid(); ar.fill.fore_color.rgb = RED; ar.line.fill.background(); ar.shadow.inherit = False
            x += col_w + gap
        return s

    def save(self, path):
        self.prs.save(path); return path
