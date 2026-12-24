# -*- coding: utf-8 -*-
"""
研报正文 Word 生成库。封装券商研报正文的版式与字体铁律：

- 中文 楷体_GB2312 + 西文 Tahoma，rFonts 带 w:hint="eastAsia"
  （关键：引号“ ”、破折号等中西文歧义标点必须按中文字体渲染，
   不加 hint 时 Word 会用 Tahoma 渲染成英文窄引号，正文必须是中文引号）
- 标题 14pt 加粗 主题红 BC131B（改 RED 常量即可换成你们机构的主色）
- 正文 10.5pt（五号），1.4 倍行距，两端对齐，首行缩进 2 字符，段后 6pt
- 段首导语（如“第一轮：……”）加粗红色
- 资料来源逐条附链接，格式“来源：[链接]”，9pt 灰色

用法：
    from report_docx import Report
    r = Report()
    r.title("……")
    r.para("……")
    r.para("正文……", lead="第一轮：……。")
    r.sources([("Google 月处理 Token 数据", "https://…"), ...])
    r.save("out.docx")
"""
from docx import Document
from docx.shared import Pt, RGBColor, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

CJK, LATIN = "楷体_GB2312", "Tahoma"
RED, BODY_GREY, MUTED = "BC131B", "000000", "7F7F7F"


def set_font(run, size, bold=False, color=None):
    """统一字体。w:hint='eastAsia' 是铁律，保证全角引号按中文渲染。"""
    run.font.name = LATIN
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)
    rfonts.set(qn("w:eastAsia"), CJK)
    rfonts.set(qn("w:hint"), "eastAsia")


class Report:
    def __init__(self):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Mm(210), Mm(297)  # A4

    def title(self, text, size=14):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(10)
        set_font(p.add_run(text), size, True, RED)
        return p

    def heading(self, text, size=12):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(6)
        set_font(p.add_run(text), size, True, RED)
        return p

    def para(self, text, size=10.5, bold=False, color=None,
             indent=True, lead=None, lead_color=RED):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.space_after = Pt(6)
        pf.line_spacing = 1.4
        if indent:
            pf.first_line_indent = Pt(21)  # 2 字符
        if lead:
            set_font(p.add_run(lead), size, True, lead_color)
        set_font(p.add_run(text), size, bold, color)
        return p

    def sources(self, items):
        """items: [(说明, 链接或 None), ...]。逐条输出“来源：[链接]”。"""
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        set_font(p.add_run("资料来源："), 9, True, MUTED)
        for desc, url in items:
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(2)
            text = "· " + desc + ("（来源：" + url + "）" if url else "")
            set_font(p.add_run(text), 9, False, MUTED)

    def save(self, path):
        self.doc.save(path)
        return path
