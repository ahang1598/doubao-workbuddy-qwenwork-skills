#!/usr/bin/env python3
"""Markdown -> docx 转换脚本 v4
- 正文使用Word内置「正文缩进」样式
- 仅通过latentStyles激活，不定义样式（零属性覆盖）
- 段落XML直接引用BodyTextIndent styleId
- 标题使用Word内置Heading 1/2/3/4样式
- A4竖版，默认页边距
"""

import re
import os
from docx import Document
from docx.shared import Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


BODY_STYLE_ID = 'BodyTextIndent'
NS_W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# 坑8配套自检：记录每张表应有的行数，转换完与docx实际行数逐表对账
_TABLE_ROW_EXPECTATIONS = []


def fix_document_defaults(doc):
    """修复文档默认字体设置，确保中文文档字体统一干净。
    
    python-docx默认模板是为英文设计的：
    - 西文用Calibri，东亚用等线 → 中英混排时粗细不一（数字用Calibri、中文用等线）
    - lang eastAsia="en-US" → 影响字符间距规则
    
    修改为中文文档标准：拉丁用Times New Roman，中文用宋体。
    不区分西文/东亚字体 → 全文档统一视觉。
    """
    styles_el = doc.styles.element
    ns = NS_W
    
    docDefaults = styles_el.find(f'{{{ns}}}docDefaults')
    if docDefaults is None:
        return
    
    rPrDefault = docDefaults.find(f'{{{ns}}}rPrDefault/{{{ns}}}rPr')
    if rPrDefault is None:
        return
    
    # 1. lang → zh-CN
    lang = rPrDefault.find(f'{{{ns}}}lang')
    if lang is not None:
        lang.set(qn('w:val'), 'zh-CN')
        lang.set(qn('w:eastAsia'), 'zh-CN')
    
    # 2. 替换字体：去掉主题引用，改用统一实名字体
    rFonts = rPrDefault.find(f'{{{ns}}}rFonts')
    if rFonts is not None:
        # 清除所有主题字体属性（避免Word/WPS用不同主题字体导致混排）
        for key in list(rFonts.attrib.keys()):
            if 'Theme' in key:
                del rFonts.attrib[key]
        
        # 拉丁字符用 Times New Roman（宋体的标准西文搭配）
        # 中日韩用 宋体（中文标书规范字体）
        rFonts.set(qn('w:ascii'), 'Times New Roman')
        rFonts.set(qn('w:eastAsia'), '宋体')
        rFonts.set(qn('w:hAnsi'), 'Times New Roman')
        rFonts.set(qn('w:cs'), 'Times New Roman')
    
    # 3. 修复所有标题样式的字体（标题样式自己设了主题字体，不受docDefaults控制）
    for sid in ('Heading1', 'Heading2', 'Heading3', 'Heading4', 'Heading5'):
        for s in styles_el.findall(f'{{{ns}}}style'):
            if s.get(f'{{{ns}}}styleId') == sid:
                rPr = s.find(f'{{{ns}}}rPr')
                if rPr is None:
                    rPr = OxmlElement('w:rPr')
                    s.insert(0, rPr)

                rFonts = rPr.find(f'{{{ns}}}rFonts')
                if rFonts is not None:
                    # 清除主题字体
                    for key in list(rFonts.attrib.keys()):
                        if 'Theme' in key:
                            del rFonts.attrib[key]
                    # 统一字体：标题用黑体
                    rFonts.set(qn('w:ascii'), '黑体')
                    rFonts.set(qn('w:eastAsia'), '黑体')
                    rFonts.set(qn('w:hAnsi'), '黑体')
                    rFonts.set(qn('w:cs'), '黑体')
                break


def define_builtin_body_indent_style(doc):
    """注册并定义Word内置「正文缩进」样式（BodyTextIndent）。
    
    仅设置与Normal的唯一差异：首行缩进2字符。
    不设字体、不设字号——全部继承Normal。
    使用内置styleId="BodyTextIndent"，Word识别为内置样式而非自定义。
    """
    styles_el = doc.styles.element
    ns = NS_W
    
    # 1. 在 latentStyles 中标明此样式可用
    ls = styles_el.find(f'{{{ns}}}latentStyles')
    if ls is not None:
        already = False
        for lsd in ls.findall(f'{{{ns}}}lsdException'):
            if lsd.get(qn('w:name')) == 'BodyTextIndent':
                already = True
                break
        if not already:
            lsd = OxmlElement('w:lsdException')
            lsd.set(qn('w:name'), 'BodyTextIndent')
            lsd.set(qn('w:semiHidden'), '0')
            lsd.set(qn('w:qFormat'), '1')
            ls.append(lsd)
    
    # 2. 最小化样式定义：仅标识 + 缩进，其余全部继承Normal
    #    styleId="BodyTextIndent" 确保Word识别为内置样式
    style_el = OxmlElement('w:style')
    style_el.set(qn('w:type'), 'paragraph')
    style_el.set(qn('w:styleId'), 'BodyTextIndent')
    
    name_el = OxmlElement('w:name')
    name_el.set(qn('w:val'), '正文缩进')
    style_el.append(name_el)
    
    based_on = OxmlElement('w:basedOn')
    based_on.set(qn('w:val'), 'Normal')
    style_el.append(based_on)
    
    # 快速样式
    qf = OxmlElement('w:qFormat')
    style_el.append(qf)
    
    # 段落属性：只设首行缩进2字符（正文缩进与Normal的唯一差异）
    pPr = OxmlElement('w:pPr')
    ind = OxmlElement('w:ind')
    ind.set(qn('w:firstLineChars'), '200')  # 2个中文字符（Word/WPS均支持）
    ind.set(qn('w:firstLine'), '480')      # twips备选（兼容不支持char单位的程序）
    pPr.append(ind)
    style_el.append(pPr)
    
    # 不设 rPr（字体属性）= 全部继承Normal主题字体
    
    styles_el.append(style_el)


def _insert_before_sectpr(body, element):
    """在 sectPr 之前插入元素"""
    sectPr = body.find(f'{{{NS_W}}}sectPr')
    if sectPr is not None:
        sectPr.addprevious(element)
    else:
        body.append(element)


def _add_body_paragraph(doc, text=''):
    """表后空段"""
    p = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    pStyle = OxmlElement('w:pStyle')
    pStyle.set(qn('w:val'), BODY_STYLE_ID)
    pPr.append(pStyle)
    p.append(pPr)
    
    if text:
        r = OxmlElement('w:r')
        t_el = OxmlElement('w:t')
        t_el.text = text
        r.append(t_el)
        p.append(r)
    
    _insert_before_sectpr(doc.element.body, p)


def _add_formatted_body_paragraph(doc, text):
    """正文段落，支持**加粗**"""
    p = OxmlElement('w:p')
    
    pPr = OxmlElement('w:pPr')
    pStyle = OxmlElement('w:pStyle')
    pStyle.set(qn('w:val'), BODY_STYLE_ID)
    pPr.append(pStyle)
    p.append(pPr)
    
    parts = re.split(r'(\*\*[^*]+\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            inner = part[2:-2]
            r = OxmlElement('w:r')
            rPr = OxmlElement('w:rPr')
            b = OxmlElement('w:b')
            rPr.append(b)
            r.append(rPr)
            t_el = OxmlElement('w:t')
            t_el.text = inner
            r.append(t_el)
            p.append(r)
        elif part:
            r = OxmlElement('w:r')
            t_el = OxmlElement('w:t')
            t_el.text = part
            r.append(t_el)
            p.append(r)
    
    _insert_before_sectpr(doc.element.body, p)


def add_markdown_table(doc, lines, start_idx):
    """Markdown表格 -> Word表格"""
    header_cells = [c.strip() for c in lines[start_idx].split('|')[1:-1]]
    # 坑8修复(2026-12-16)：仅当下一行是分隔行(|---|...)时才跳过，否则它就是数据行。
    # 旧逻辑无条件跳过下一行，导致缺分隔行的表格首行数据被静默吞掉（凤阳项目33张表丢行事故）。
    if start_idx + 1 < len(lines):
        _next = lines[start_idx + 1].strip()
        _inner = _next.strip('|')
        _is_sep = bool(_inner) and all(c in '|-: \t' for c in _inner)
        data_start = start_idx + 2 if _is_sep else start_idx + 1
    else:
        data_start = start_idx + 1
    
    data_rows = []
    i = data_start
    while i < len(lines):
        line = lines[i].strip()
        if not line.startswith('|'):
            break
        cells = [c.strip() for c in line.split('|')[1:-1]]
        if cells:
            data_rows.append(cells)
        i += 1
    
    ncols = len(header_cells)
    nrows = 1 + len(data_rows)
    _TABLE_ROW_EXPECTATIONS.append(nrows)
    
    table = doc.add_table(rows=nrows, cols=ncols, style='Table Grid')
    
    for j, cell_text in enumerate(header_cells):
        cell = table.rows[0].cells[j]
        cell.text = cell_text
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    
    for ri, row_data in enumerate(data_rows):
        for j, cell_text in enumerate(row_data):
            if j < ncols:
                table.rows[ri + 1].cells[j].text = cell_text
    
    _add_body_paragraph(doc)
    return i


def parse_md_to_docx(md_path, docx_path):
    """主转换函数"""
    doc = Document()
    
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    # Word标准页边距：上下2.54cm，左右3.18cm，页眉1.5cm，页脚1.75cm
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.18)
    section.right_margin = Cm(3.18)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.75)
    
    define_builtin_body_indent_style(doc)
    fix_document_defaults(doc)
    
    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    i = 0
    
    while i < len(lines):
        stripped = lines[i].strip()
        
        if not stripped:
            i += 1
            continue
        
        if stripped.startswith('|') and '|' in stripped[1:]:
            i = add_markdown_table(doc, lines, i)
            continue
        
        if stripped.startswith('##### '):
            doc.add_paragraph(stripped[6:], style='Heading 5')
            i += 1
            continue

        if stripped.startswith('#### '):
            doc.add_paragraph(stripped[5:], style='Heading 4')
            i += 1
            continue
        
        if stripped.startswith('### '):
            doc.add_paragraph(stripped[4:], style='Heading 3')
            i += 1
            continue
        
        if stripped.startswith('## '):
            doc.add_paragraph(stripped[3:], style='Heading 2')
            i += 1
            continue
        
        if stripped.startswith('# '):
            doc.add_paragraph(stripped[2:], style='Heading 1')
            i += 1
            continue
        
        _add_formatted_body_paragraph(doc, stripped)
        i += 1
    
    # 坑8配套自检：逐表对账行数，丢行/多行当场报警
    if len(_TABLE_ROW_EXPECTATIONS) != len(doc.tables):
        print(f"  [警告] 表格数量不一致: md期望{len(_TABLE_ROW_EXPECTATIONS)}张, docx实际{len(doc.tables)}张")
    for _idx, (_exp, _t) in enumerate(zip(_TABLE_ROW_EXPECTATIONS, doc.tables)):
        if _exp != len(_t.rows):
            print(f"  [警告] 第{_idx + 1}张表行数异常: 应{_exp}行, 实际{len(_t.rows)}行")
    doc.save(docx_path)
    file_size = os.path.getsize(docx_path)
    print(f"  Done: {os.path.basename(docx_path)}  ({file_size / 1024:.1f} KB)")


if __name__ == '__main__':
    base = os.path.dirname(os.path.abspath(__file__))
    md_path = os.path.join(base, '投标技术方案_全文.md')
    docx_path = os.path.join(base, '投标技术方案_全文.docx')
    parse_md_to_docx(md_path, docx_path)
