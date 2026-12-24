# -*- coding: utf-8 -*-
import math, os, sys
from io import BytesIO
from xml.sax.saxutils import escape, quoteattr
import numpy as np
import fitz
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import parse_xml, OxmlElement
from docx.opc.packuri import PackURI
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.parts.image import ImagePart

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

class Fig:
    """在数据坐标系里画图，输出为一张静态 SVG。"""
    def __init__(self, xmin, xmax, ymin, ymax, scale, pad=0.16):
        self.d = (xmin, xmax, ymin, ymax)
        self.s = scale
        self.pad = pad
        self.W = (xmax - xmin) * scale + 2 * pad
        self.H = (ymax - ymin) * scale + 2 * pad
        self.parts = []

    def X(self, x): return self.pad + (x - self.d[0]) * self.s
    def Y(self, y): return self.pad + (self.d[3] - y) * self.s

    # ---------- 基本元素 ----------
    def poly(self, pts, closed=False, fill=None, w=1.75, dash=False, head=None, tail=None):
        points = [(self.X(x), self.Y(y)) for x, y in pts]
        if dash:
            if fill:
                outline = 'M ' + ' L '.join('%.5f %.5f' % p for p in points) + ' Z'
                self.parts.append('<path d=%s fill="#%s" stroke="none"/>' % (quoteattr(outline), fill))
            segments = []
            line_points = points + [points[0]] if closed else points
            for start, end in zip(line_points, line_points[1:]):
                length = math.dist(start, end)
                for n in range(math.ceil(length / 0.25)):
                    position = n * 0.25
                    stop = min(position + 0.15, length)
                    a = tuple(start[i] + (end[i] - start[i]) * position / length for i in (0, 1))
                    b = tuple(start[i] + (end[i] - start[i]) * stop / length for i in (0, 1))
                    segments.append('M %.5f %.5f L %.5f %.5f' % (*a, *b))
            path = ' '.join(segments)
        else:
            path = 'M ' + ' L '.join('%.5f %.5f' % p for p in points)
            if closed:
                path += ' Z'
        attrs = ['d=%s' % quoteattr(path), 'fill="#%s"' % fill if fill and not dash else 'fill="none"',
                 'stroke="black"', 'stroke-width="%.5f"' % (w / 28.3465),
                 'stroke-linejoin="round"', 'stroke-linecap="round"']
        self.parts.append('<path %s/>' % ' '.join(attrs))
        for tip, neighbor in ((points[0], points[1]) if head else (None, None),
                              (points[-1], points[-2]) if tail else (None, None)):
            if tip is None:
                continue
            dx, dy = tip[0] - neighbor[0], tip[1] - neighbor[1]
            length = math.hypot(dx, dy)
            if not length:
                continue
            dx, dy = dx / length, dy / length
            base = (tip[0] - 0.19 * dx, tip[1] - 0.19 * dy)
            left = (base[0] - 0.07 * dy, base[1] + 0.07 * dx)
            right = (base[0] + 0.07 * dy, base[1] - 0.07 * dx)
            self.parts.append('<path d="M %.5f %.5f L %.5f %.5f L %.5f %.5f Z" fill="black"/>' %
                              (*tip, *left, *right))

    def dot(self, pt, r=0.055):
        self.parts.append('<circle cx="%.5f" cy="%.5f" r="%.5f" fill="black"/>' %
                          (self.X(pt[0]), self.Y(pt[1]), r))

    def text(self, pt, s, size=10.5, rot=0, align='ctr', wcm=None):
        x, y = self.X(pt[0]), self.Y(pt[1])
        if align != 'ctr':
            x -= (wcm or max(0.9, 0.42 * len(s) + 0.4)) / 2
        rotation = ' transform="rotate(%.5f %.5f %.5f)"' % (rot, x, y) if rot else ''
        self.parts.append('<text x="%.5f" y="%.5f" text-anchor="%s" dominant-baseline="central"'
                          ' font-family="Times New Roman, Songti SC, serif" font-size="%.5f" fill="black"%s>%s</text>' %
                          (x, y, 'middle' if align == 'ctr' else 'start', size / 28.3465,
                           rotation, escape(str(s))))

    def svg(self):
        return (('<svg xmlns="http://www.w3.org/2000/svg" width="%.5fcm" height="%.5fcm" '
                 'viewBox="0 0 %.5f %.5f">'
                 '%s</svg>') % (self.W, self.H, self.W, self.H, ''.join(self.parts))).encode('utf-8')

    def png(self, svg):
        with fitz.open(stream=svg, filetype='svg') as image:
            return image[0].get_pixmap(matrix=fitz.Matrix(3, 3), alpha=False).tobytes('png')


def add_svg(paragraph, fig, no):
    svg = fig.svg()
    png = fig.png(svg)
    scale = min(1.0, 11.5 / fig.W, getattr(fig, 'max_h', 5.8) / fig.H)
    run = paragraph.add_run()
    shape = run.add_picture(BytesIO(png), width=Cm(fig.W * scale), height=Cm(fig.H * scale))
    svg_part = ImagePart(PackURI('/word/media/figure%d.svg' % no), 'image/svg+xml', svg)
    rel_id = doc.part.relate_to(svg_part, RT.IMAGE)
    blip = shape._inline.xpath('.//a:blip')[0]
    blip.append(parse_xml(
        '<a:extLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main">'
        '<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
        '<asvg:svgBlip r:embed="%s"/></a:ext></a:extLst>' % rel_id))
    return svg, png


# ================= 图 1-8 =================
def fig1():
    f = Fig(-2.6, 17.4, -11.4, 1.8, 0.50)
    f.poly([(0, 0), (16, 0), (0, -9.5)], closed=True, fill='CFE8D2')
    f.poly([(0, -0.85), (0.85, -0.85), (0.85, 0)], w=1.0)
    f.text((8, 0.55), '16 m')
    f.text((-1.15, -4.75), '9.5 m')
    return f

def fig2():
    f = Fig(-34, 348, -26, 118, 0.0345)
    f.poly([(0, 0), (330, 0), (200, 100), (0, 100)], closed=True, fill='DFE9F5')
    f.text((100, 108), '200 m')
    f.text((165, -10), '330 m')
    f.text((-10, 50), '100 m', rot=-90)
    return f

def fig3():
    f = Fig(-0.7, 6.3, -1.5, 4.7, 1.55)
    cx, cy, R = 0.5167603, 0.03352061, 4.0

    def ao(t):
        return (cx + R * math.cos(t), cy + R * math.sin(t))

    t1 = math.atan2(2.0 - cy, 4.0 - cx)
    t2 = math.atan2(4.0 - cy, 0.0 - cx)
    outer = [ao(t) for t in np.linspace(t2, t1, 70)]
    th = np.linspace(0, math.pi / 2, 70)
    inner = [(4 * math.cos(t), 4 * math.sin(t)) for t in th[::-1]]
    f.poly(outer + [(4.0, 0.0)] + inner[::-1], closed=True, fill='BFD3E6')

    f.poly([(0, 0), (4, 0), (4, 4), (0, 4)], closed=True, w=1.25)
    f.poly([(4.95, 0), (4.95, 2.0)], w=1.0, head='triangle', tail='triangle')
    f.text((5.45, 1.0), '2')
    for k in range(5):
        f.poly([(k, -0.13), (k, 0.13)], w=1.0)
    f.text((2, -0.55), 'cm')
    return f

def fig4():
    f = Fig(-10.0, 6.8, -2.4, 9.8, 0.50)
    p = complex(1, 0); t = complex(0, 1); radii = [1, 1, 2, 3, 5, 8]
    placed = []
    for i, rr in enumerate(radii):
        left = complex(-t.imag, t.real)
        cc = p + rr * left
        a0 = math.atan2((p - cc).imag, (p - cc).real)
        th = np.linspace(a0, a0 + math.pi / 2, 48)
        xs = cc.real + rr * np.cos(th); ys = cc.imag + rr * np.sin(th)
        f.poly([(x, y) for x, y in zip(xs, ys)], w=1.75)
        pend = complex(xs[-1], ys[-1])
        f.dot((pend.real, pend.imag), 0.05)
        if i >= 1:
            am = a0 + 0.45 * (math.pi / 2)
            ux, uy = math.cos(am), math.sin(am)
            rx, ry = cc.real + (rr + 1.5) * ux, cc.imag + (rr + 1.5) * uy
            if rr == 3:
                rx, ry = 5.6, -1.1
            for _try in range(6):
                if all(abs(rx - px) > 2.6 or abs(ry - py) > 1.1 for px, py in placed):
                    break
                rx += 1.3 * ux
                ry += 1.3 * uy
            rx = max(f.d[0] + 1.4, min(f.d[1] - 1.4, rx))
            ry = max(f.d[2] + 0.9, min(f.d[3] - 0.9, ry))
            placed.append((rx, ry))
            f.text((rx, ry), 'r=%d' % rr, size=9.5)
        p, t = pend, complex(-t.imag, t.real)
    return f

def fig5():
    f = Fig(-4.6, 20.4, -1.2, 6.8, 0.60)
    f.poly([(0, 0), (8, 0), (8, 4), (0, 4)], closed=True, w=1.5)
    f.poly([(11, 0), (18, 0), (18, 5), (11, 5)], closed=True, w=1.5)
    f.text((4, 2), 'S1')
    f.text((14.5, 2.5), 'S2')
    f.text((4, 4.55), 'm+5')
    f.text((-0.6, 2), 'm+1')
    f.text((14.5, 5.55), 'm+4')
    f.text((12.8, 2.5), 'm+2')
    return f

def fig6():
    f = Fig(-0.7, 7.0, -3.2, 7.6, 0.60, pad=0.45)
    f.max_h = 7.8
    x = np.linspace(-0.5, 6.8, 400)
    for fn in (lambda v: v ** 2 - 5 * v + 4, lambda v: -(v ** 2) + 7 * v - 5):
        seg = []
        for v in x:
            yv = fn(v)
            if -3.05 <= yv <= 7.45:
                seg.append((v, yv))
            elif seg:
                if len(seg) > 1:
                    f.poly(seg, w=1.6)
                seg = []
        if len(seg) > 1:
            f.poly(seg, w=1.6)
    f.poly([(-0.5, 0), (6.85, 0)], w=1.0, tail='triangle')
    f.poly([(0, -3.05), (0, 7.45)], w=1.0, tail='triangle')
    A, B, C, P = (0, 4), (4, 0), (1, 0), (5, 5)
    f.poly([A, P, B, A], w=0.9, dash=True)
    for pt, name, off, al in [(A, 'A', (-0.30, 0.12), 'r'), (B, 'B', (0.42, -1.25), 'l'),
                              (C, 'C', (0.48, -1.45), 'l'), (P, 'P', (-0.62, 0.32), 'r')]:
        f.dot(pt); f.text((pt[0] + off[0], pt[1] + off[1]), name, align=al)
    f.text((-0.72, -0.70), 'O')
    f.text((6.98, -0.60), 'x')
    f.text((-0.38, 7.18), 'y')
    return f

def fig7():
    f = Fig(-1.0, 7.9, -1.3, 6.7, 0.72)
    A, B, C = (3, 6), (0, 0), (7, 0)
    D = (3, 0); E = ((A[0] + C[0]) / 2, (A[1] + C[1]) / 2)
    f.poly([A, B, C], closed=True, w=1.6)
    f.poly([D, A], w=1.3)
    f.poly([D, E], w=1.3)
    f.poly([(D[0] - 0.42, 0), (D[0] - 0.42, 0.42), (D[0], 0.42)], w=1.0)
    for pt, name, off, al in [(A, 'A', (0, 0.42), 'ctr'), (B, 'B', (-0.30, -0.36), 'r'),
                              (C, 'C', (0.34, -0.36), 'l'), (D, 'D', (0, -0.52), 'ctr'),
                              (E, 'E', (0.98, 0.04), 'l')]:
        f.dot(pt); f.text((pt[0] + off[0], pt[1] + off[1]), name, align=al)
    return f

def fig8():
    f = Fig(-2.8, 3.1, -1.55, 2.0, 1.45)
    th = np.linspace(0, 2 * math.pi, 120)
    f.poly([(2 * math.cos(t), math.sin(t)) for t in th], w=1.6)
    f.poly([(-2.5, 0), (2.85, 0)], w=1.0, tail='triangle')
    f.poly([(0, -1.1), (0, 1.9)], w=1.0, tail='triangle')
    for fx, name in [(-math.sqrt(3), 'F₁'), (math.sqrt(3), 'F₂')]:
        f.dot((fx, 0))
        f.text((fx, -0.85), name, size=9.5)
    f.dot((0, 1.5)); f.text((0.46, 1.60), 'Q')
    f.text((2.98, -0.30), 'x')
    f.text((-0.36, 1.62), 'y')
    f.text((-0.34, -0.34), 'O')
    return f

FIGS = [fig1, fig2, fig3, fig4, fig5, fig6, fig7, fig8]


# ================= OMML 公式 =================
M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
def mr(t, sty='p'):
    return ('<m:r><m:rPr><m:sty m:val="%s"/></m:rPr><w:rPr><w:rFonts w:ascii="Times New Roman" '
            'w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="宋体"/><w:sz w:val="24"/>'
            '<w:szCs w:val="24"/></w:rPr>'
            '<m:t xml:space="preserve">%s</m:t></m:r>' % (sty, esc(t)))

def mfrac(num, den):
    return '<m:f><m:num>%s</m:num><m:den>%s</m:den></m:f>' % (num, den)

def msup(e, s):
    return '<m:sSup><m:e>%s</m:e><m:sup>%s</m:sup></m:sSup>' % (e, s)

def msub(e, s):
    return '<m:sSub><m:e>%s</m:e><m:sub>%s</m:sub></m:sSub>' % (e, s)

def msqrt(e):
    return ('<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr>'
            '<m:deg/><m:e>%s</m:e></m:rad>') % e

def omath(inner):
    return parse_xml('<m:oMath xmlns:m="%s" xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">%s</m:oMath>' % (M, inner))

def qparts(no, lines):
    """把模板题干里的公式示例变成真正的 OMML，避免示例被直接当作成品复用。"""
    if no == 6:
        return ['已知抛物线 ', omath(msub(mr('C'), mr('1')) + mr('： y = ') +
                                  msup(mr('x'), mr('2')) + mr(' − 5x + 4')),
                ' 与 x 轴交于点 C、B（C 在 B 左侧），与 y 轴交于点 A。将 C₁ 沿 x 轴翻折，再向右平移 1 个单位、向上平移 1 个单位，得到抛物线 C₂。(1) 求 C₂ 的解析式；(2) 点 P 是第一象限内 C₂ 上的点，求 △PAB 面积的最大值。']
    if no == 7:
        return ['如图，在 △ABC 中，AD 是 BC 边上的高，E 是 AC 的中点，BC = 14，AD = 12，',
                omath(mr('sin B = ') + mfrac(mr('4'), mr('5'))),
                '。求 DC 的长，并求 tan∠EDC 的值。']
    if no == 8:
        return ['已知椭圆 ',
                omath(mfrac(msup(mr('x'), mr('2')), mr('4')) + mr(' + ') +
                      msup(mr('y'), mr('2')) + mr(' = 1')),
                '，左、右焦点为 F₁、F₂，点 P 是椭圆上的动点，Q(0, ',
                omath(mfrac(mr('3'), mr('2'))),
                ')。(1) 求 |PQ| 的最大值与最小值；(2) 求 |PQ| + |PF₁| 的最小值。']
    return lines


# ================= 文档骨架 =================
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.5)

def set_font(style, cn='宋体', en='Times New Roman', size=12, bold=False):
    style.font.name = en
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.append(rf)
    rf.set(qn('w:ascii'), en); rf.set(qn('w:hAnsi'), en); rf.set(qn('w:eastAsia'), cn)

st = doc.styles
set_font(st['Normal'], '宋体', 'Times New Roman', 12)
st['Normal'].paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
st['Normal'].paragraph_format.line_spacing = 1.5
st['Normal'].paragraph_format.space_before = Pt(0)
st['Normal'].paragraph_format.space_after = Pt(4)
set_font(st['Title'], '黑体', 'Times New Roman', 18, True)
st['Title'].paragraph_format.space_after = Pt(12)
st['Title'].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(st['Heading 1'], '黑体', 'Times New Roman', 14, True)
st['Heading 1'].paragraph_format.space_before = Pt(10)
st['Heading 1'].paragraph_format.space_after = Pt(5)
set_font(st['Heading 2'], '黑体', 'Times New Roman', 12, True)
st['Heading 2'].paragraph_format.space_before = Pt(8)
st['Heading 2'].paragraph_format.space_after = Pt(4)

# 页脚页码
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run()
fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'), 'begin')
instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = ' PAGE '
fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'), 'end')
r._r.append(fld1); r._r.append(instr); r._r.append(fld2)
r.font.size = Pt(10.5)

def para(parts, align=None, indent=None, style=None, space_after=None, keep=False):
    p = doc.add_paragraph(style=style)
    if align is not None: p.alignment = align
    if indent is not None: p.paragraph_format.first_line_indent = indent
    if space_after is not None: p.paragraph_format.space_after = Pt(space_after)
    if keep: p.paragraph_format.keep_with_next = True
    for it in parts:
        if isinstance(it, str):
            p.add_run(it)
        else:
            p._p.append(it)
    return p

# 标题
doc.add_paragraph('数学图形题　识别与复原练习卷（8 题）', style='Title')

# 题目数据
QS = [
 (1, '三角形空地铺草坪', '小学',
  ['要在公路中间的一块三角形空地（如图）上种草坪。种 1 m² 草坪需要花 20 元，种这片草坪需要花多少钱？'],
  '图1　三角形空地（底 16 m，高 9.5 m）'),
 (2, '梯形地块收割用时', '小学',
  ['一块地的形状如右图，一台收割机作业宽度是 1.8 m，每小时行 5 km。大约多少小时可以收割完这块地？'],
  '图2　梯形地块（上底 200 m，下底 330 m，高 100 m）'),
 (3, '正方形内阴影面积', '小学',
  ['求阴影部分的面积。（单位：厘米）'],
  '图3　正方形内两弧相切于左上角、右端相距 2 cm（边长 4 cm）'),
 (4, '黄金螺旋线的弧长', '初中',
  ['「黄金螺旋线」可以用大小不同、圆心角是 90° 的扇形弧线画出来（如图），第 1 步扇形半径是 1 cm，第 6 步要画的弧线长是（　　）cm。'],
  '图4　黄金螺旋线（各步半径依次为 1、1、2、3、5、8）'),
 (5, '两个长方形的面积', '初中',
  ['甲、乙两个长方形如图所示（m > 0），面积分别为 S₁、S₂。(1) 用含 m 的式子表示 S₁、S₂；(2) 比较 S₁ 与 S₂ 的大小。'],
  '图5　甲（m+5）×（m+1），乙（m+4）×（m+2）'),
 (6, '抛物线翻折平移', '初中',
  [],
  '图6　抛物线 C₁、C₂ 与△PAB'),
 (7, '三角形中的三角比', '初中',
  [],
  '图7　△ABC（AD⊥BC，E 为 AC 中点）'),
 (8, '椭圆上的动点最值', '高中',
  [],
  '图8　椭圆与焦点 F₁、F₂'),
]

for no, name, seg, lines, caption in QS:
    doc.add_heading('第 %d 题　%s（%s）' % (no, name, seg), level=2)
    p = para(qparts(no, lines), align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.5
    fig = FIGS[no - 1]()
    fp2 = doc.add_paragraph()
    fp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp2.paragraph_format.space_before = Pt(6)
    fp2.paragraph_format.space_after = Pt(2)
    fp2.paragraph_format.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
    fp2.paragraph_format.line_spacing = Pt(12)
    fp2.paragraph_format.keep_with_next = True
    svg, png = add_svg(fp2, fig, no)
    preview_dir = os.environ.get('PREVIEW_DIR')
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        svg_path = os.path.join(preview_dir, 'fig%d.svg' % no)
        png_path = os.path.join(preview_dir, 'fig%d_preview.png' % no)
        with open(svg_path, 'wb') as image_file:
            image_file.write(svg)
        with open(png_path, 'wb') as image_file:
            image_file.write(png)
        print('preview', os.path.abspath(png_path))
    cap = doc.add_paragraph(caption, style='Normal')
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    cap.paragraph_format.first_line_indent = Cm(0)
    for rr in cap.runs: rr.font.size = Pt(10.5)


# 参考答案
doc.add_page_break()
doc.add_heading('参考答案', level=1)
ANS = [
 ('第 1 题', ['S = ', omath(mfrac(mr('1'), mr('2')) + mr(' × 16 × 9.5 = 76')), '（m²）；20 × 76 = 1520（元）。']),
 ('第 2 题', ['S = ', omath(mfrac(mr('(200 + 330) × 100'), mr('2')) + mr(' = 26500')), '（m²）；每小时收割 ', omath(mr('1.8 × 5000 = 9000')), '（m²）；', omath(mfrac(mr('26500'), mr('9000')) + mr(' ≈ 2.94')), '，约 3 小时。']),
 ('第 3 题', ['阴影为两弧围成的带状区域：左上角两弧相切，右端相距 2 cm。按图形计算 ', omath(mr('S ≈ 1.51 ') + msup(mr('cm'), mr('2'))), '。']),
 ('第 4 题', ['第 6 步半径 8 cm，弧长 = ', omath(mfrac(mr('90'), mr('360')) + mr(' × 2π × 8 = 4π ≈ 12.57')), '（cm）。']),
 ('第 5 题', [omath(msub(mr('S'), mr('1')) + mr(' = (m+5)(m+1) = ') + msup(mr('m'), mr('2')) + mr(' + 6m + 5')), '；', omath(msub(mr('S'), mr('2')) + mr(' = (m+4)(m+2) = ') + msup(mr('m'), mr('2')) + mr(' + 6m + 8')), '；', omath(msub(mr('S'), mr('2')) + mr(' − ') + msub(mr('S'), mr('1')) + mr(' = 3 > 0')), '，故 S₁ < S₂。']),
 ('第 6 题', [omath(msub(mr('C'), mr('2')) + mr('： y = −') + msup(mr('x'), mr('2')) + mr(' + 7x − 5；A(0,4)、B(4,0)，P(t, −') + msup(mr('t'), mr('2')) + mr('+7t−5)，面积 = 2|−') + msup(mr('t'), mr('2')) + mr('+8t−9|，t = 4')), ' 时取最大值 14。']),
 ('第 7 题', [omath(mr('AD ⟂ BC，sin B = ') + mfrac(mr('4'), mr('5')) + mr(' 且 AD = 12，BD = ') + mfrac(mr('12'), mfrac(mr('4'), mr('3'))) + mr(' = 9，DC = 14 − 9 = 5；E 到 DC 的竖直距离 6、水平距离 2.5，tan∠EDC = ') + mfrac(mr('12'), mr('5'))), '。']),
 ('第 8 题', [omath(msup(mr('|PQ|'), mr('2')) + mr(' = −3') + msup(mr('sin'), mr('2')) + mr('θ − 3sinθ + ') + mfrac(mr('25'), mr('4')) + mr('，最小值 ') + mfrac(mr('1'), mr('2')) + mr('，最大值 ') + msqrt(mr('7'))), '。']),
]
for tag, parts in ANS:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run(tag + '：').bold = True
    for part in parts:
        if isinstance(part, str):
            p.add_run(part)
        else:
            p._p.append(part)

def fix_inline_frac(document, ratio=1.45):
    """补偿 WPS 对正文混排分式的脚本级缩小；独占公式段不放大。"""
    m_f, m_r, m_omath = qn('m:f'), qn('m:r'), qn('m:oMath')
    rpr, wsz, wszcs = qn('w:rPr'), qn('w:sz'), qn('w:szCs')
    wt, m_eqarr = qn('w:t'), qn('m:eqArr')
    for p in document.element.body.iter(qn('w:p')):
        plain = ''.join(t.text or '' for t in p.iter(wt)).strip()
        has_eqarr = next(p.iter(m_eqarr), None) is not None
        if not plain and not has_eqarr:
            continue
        for om in p.iter(m_omath):
            for r in om.iter(m_r):
                if not any(a.tag == m_f for a in r.iterancestors()):
                    continue
                rp = r.find(rpr)
                if rp is None:
                    continue
                for tag in (wsz, wszcs):
                    node = rp.find(tag)
                    if node is not None:
                        node.set(qn('w:val'), str(int(round(int(node.get(qn('w:val'))) * ratio))))

fix_inline_frac(doc)

out = os.environ.get('OUT') or (sys.argv[1] if len(sys.argv) > 1 else 'build_shapes_out.docx')
d = os.path.dirname(os.path.abspath(out))
if d:
    os.makedirs(d, exist_ok=True)
doc.save(out)
print('saved', os.path.abspath(out))
