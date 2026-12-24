# ============================================================
# COPYRIGHT NOTICE · 版权声明
# © 2026 靠谱AI工坊 · 作品标识 CB-20261204-84B7F2D4
# 本作品受著作权法保护。未经书面授权，不得复制、改编、再分发或用于商业用途。
# CB-HARDEN:v1
# ============================================================
# ‍‌‌‌‌​​​​‌‌‌‌​​​​​‌​​​​‌‌​‌​​​​‌​​​‌​‌‌​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​​‌​​​‌‌​‌‌​​​‌‌​​​‌​​‌‌​​‌​​​‌‌​​​​​​‌‌​‌​​​​‌​‌‌​‌​​‌‌‌​​​​​‌‌​‌​​​‌​​​​‌​​​‌‌​‌‌‌​‌​​​‌‌​​​‌‌​​‌​​‌​​​‌​​​​‌‌​‌​​‌‌‌‌​​​​‌‌‌‌​​​​‍

# -*- coding: utf-8 -*-
"""章成排版工具 · 统一命令行入口（原创实现）

子命令：
    export   把 Markdown / TXT / JSON 导出为符合 GB/T 9704-2012 的 .docx
    audit    读回 .docx，核对版心与白边，抽查字体与行距
    pdf      把 .docx 转 .pdf（依赖本机 LibreOffice，缺则如实提示）
    env      探测可用 Python 解释器与依赖

说明：
    本工具只做"排版"，不改公文内容。国标尺寸来自 GB/T 9704-2012 技术要求，
    标题字体以仿宋替代未安装的正版小标宋，正式发文请由单位办公室用正版字库最终排版。
    未实现项（信函双线 / 命令格式 / 纪要出席名单 / 附件另面 / 红头与发文字号 / 抄送 / 印章）
    一律不谎称已排，调用方须在交付说明中如实告知。
    主送机关顶格与落款右空（§7.3.3 / §7.3.5.2）自 v2.3.6 起由本工具自动识别并排布。
    份号 / 密级 / 紧急程度自 v2.3.7 起由 export 一并接收并校验（原 check 子命令已并入），
    校验不通过直接中止、不生成文件；这三项只校验不渲染，版头仍须人工补。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import shutil
import subprocess

# 国标参数统一引用自 gb9704.py
try:
    import gb9704 as G
except ImportError:  # 允许从任意目录调用
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gb9704 as G

from docx import Document
from docx.shared import Pt, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

MM_TO_EMU = 36000  # 1 毫米 = 36000 EMU
INDENT_CHARS = 2   # 公文正文与层次标题一律首行缩进 2 字
LIST_MARKERS = ("- ", "* ", "+ ", "· ", "• ")


# ---------------------------------------------------------------------------
# 通用：字体 / 间距辅助
# ---------------------------------------------------------------------------
def set_run_fonts(run, cn: str, en: str = "Times New Roman"):
    """给一个 run 设置中西文分离字体（中文走 eastAsia，西文走 ascii/hAnsi）。"""
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:cs"), en)


def set_first_line_indent(paragraph, chars: int = INDENT_CHARS):
    """首行缩进 N 字符（按字符数，字号变化时自动跟随）。"""
    ppr = paragraph._element.get_or_add_pPr()
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    ind.set(qn("w:firstLineChars"), str(chars * 100))
    ind.set(qn("w:firstLine"), "0")


def set_exact_line_spacing(paragraph, pt: int = G.LINE_SPACING_PT):
    """固定值行距（磅）。"""
    pf = paragraph.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(pt)


def _build_page_number(footer, align, indent_pt: float):
    """在指定页脚写一条"一字线 + PAGE 域 + 一字线"。"""
    p = footer.paragraphs[0]
    p.alignment = align
    p.text = ""
    if align == WD_ALIGN_PARAGRAPH.RIGHT:
        p.paragraph_format.right_indent = Pt(indent_pt)   # 单页码居右空一字
    else:
        p.paragraph_format.left_indent = Pt(indent_pt)    # 双页码居左空一字

    r_left = p.add_run("— ")
    set_run_fonts(r_left, G.PAGE_NUMBER["font_cn"])
    r_left.font.size = Pt(G.PAGE_NUMBER["size_pt"])

    # 页码域（手工构造 w:fldSimple，并补齐字号与字体，否则 Word 按默认 10.5 磅显示）
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_in = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = OxmlElement("w:rFonts")
    # §7.5：页码用 4 号半角「宋体」阿拉伯数字——数字也走宋体，不得落成 Times New Roman
    rfonts.set(qn("w:ascii"), G.PAGE_NUMBER["font_cn"])
    rfonts.set(qn("w:hAnsi"), G.PAGE_NUMBER["font_cn"])
    rfonts.set(qn("w:eastAsia"), G.PAGE_NUMBER["font_cn"])
    rpr.append(rfonts)
    for tag in ("w:sz", "w:szCs"):
        el = OxmlElement(tag)
        el.set(qn("w:val"), str(G.PAGE_NUMBER["size_pt"] * 2))
        rpr.append(el)
    run_in.append(rpr)
    fld.append(run_in)
    p._p.append(fld)

    r_right = p.add_run(" —")
    set_run_fonts(r_right, G.PAGE_NUMBER["font_cn"])
    r_right.font.size = Pt(G.PAGE_NUMBER["size_pt"])


def add_page_number_footer(doc, section):
    """版记页码：4 号宋体 + PAGE 域，奇偶页分列（§7.5）。

    标准：单页码居右空一字、双页码居左空一字，一字线上距版心下边缘 7mm。
    """
    section.footer_distance = Emu(G.PAGE_NUMBER["footer_distance_mm"] * MM_TO_EMU)
    doc.settings.odd_and_even_pages_header_footer = True
    _build_page_number(section.footer, WD_ALIGN_PARAGRAPH.RIGHT, G.PAGE_NUMBER["size_pt"])
    _build_page_number(section.even_page_footer, WD_ALIGN_PARAGRAPH.LEFT, G.PAGE_NUMBER["size_pt"])


# ---------------------------------------------------------------------------
# 文本识别：层次标题 / 标题行 / 行内标记
# ---------------------------------------------------------------------------
# 公文层次序数按"形态"判断，不按 Markdown 的 # 层级（标准 §7.3.3）
HEADING_RULES = (
    (re.compile(r"^[一二三四五六七八九十百]+、"), "h1_cn"),      # 一、
    (re.compile(r"^（[一二三四五六七八九十百]+）"), "h2_cn"),    # （一）
    (re.compile(r"^\d+[.．](?!\d)"), "h3_cn"),                  # 1.
    (re.compile(r"^（\d+）"), "h3_cn"),                         # （1）
)


def detect_heading_level(text: str):
    """返回层次标题应使用的字体键（h1_cn / h2_cn / h3_cn），非标题返回 None。"""
    t = text.strip()
    for pattern, kind in HEADING_RULES:
        if pattern.match(t):
            return kind
    return None


def is_list_item(text: str) -> bool:
    return text.strip().startswith(LIST_MARKERS)


def strip_inline_marks(text: str) -> str:
    """剥离行内 Markdown 标记。公文正文不用粗体，故直接去标记、不设粗体。"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    s = re.sub(r"__(.+?)__", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s


def looks_like_title(text: str) -> bool:
    """判断一行是否像公文标题（用于 .txt 或无 # 的输入自动识别首行标题）。

    条件从严：过短过长都不算、带层次序数不算、以句读结尾不算，宁可漏判不误判。
    """
    s = text.strip()
    if not s or len(s) > 50:
        return False
    if s.startswith("#") or is_list_item(s) or s.startswith(("|", "![")):
        return False
    if detect_heading_level(s):
        return False
    return s[-1] not in "。；：，、,;:"


# ---------------------------------------------------------------------------
# 主送机关与落款识别（v2.3.6）
# 真实用户粘贴公文时，落款两行、主送机关与正文之间通常不空行；若只按空行分段，
# 二者会被「合并连续正文行」吞进正文段，且不会触发"未渲染"回显。此处按形态识别、
# 强制单独成段，再按 §7.3.3（顶格）与 §7.3.5.2（右空）排布。
# ---------------------------------------------------------------------------
DATE_LINE_RE = re.compile(r"^\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日$")
RECIPIENT_MAX_CHARS = 30
# 正文引导句高频词：以冒号结尾但属正文，不是主送机关
_RECIPIENT_EXCLUDE = ("如下", "现就", "现将", "特此", "为此", "特作")


def _display_width(text: str) -> float:
    """按全角 = 1 字、半角 = 0.5 字估算显示宽度，用于算落款右空字数。"""
    return sum(1.0 if ord(ch) > 0x2E80 else 0.5 for ch in text)


def is_date_line(text: str) -> bool:
    """成文日期行：2026年10月28日。"""
    return bool(DATE_LINE_RE.match(text.strip()))


def is_signature_line(text: str) -> bool:
    """发文机关署名行：短、无句读、非层次序数、非日期。"""
    s = text.strip()
    if not (2 <= len(s) <= RECIPIENT_MAX_CHARS):
        return False
    if s[-1] in "。；，、,;":
        return False
    return not (detect_heading_level(s) or is_date_line(s) or is_list_item(s))


def is_recipient_line(text: str) -> bool:
    """主送机关行：以冒号收尾、短、不含句号、不是正文引导句。"""
    s = text.strip()
    if not s.endswith(("：", ":")):
        return False
    if len(s) > RECIPIENT_MAX_CHARS or "。" in s:
        return False
    if any(w in s for w in _RECIPIENT_EXCLUDE):
        return False
    return not detect_heading_level(s)


def _pPr_ind(paragraph):
    """取/建 w:ind 节点（按 schema 顺序插入）。"""
    ppr = paragraph._element.get_or_add_pPr()
    try:
        return ppr.get_or_add_ind()
    except AttributeError:  # 兜底：老版本 python-docx
        ind = ppr.find(qn("w:ind"))
        if ind is None:
            ind = OxmlElement("w:ind")
            ppr.append(ind)
        return ind


def _set_right_chars(paragraph, chars: float):
    """右空 N 字（w:rightChars 以 100 为 1 字）。"""
    ind = _pPr_ind(paragraph)
    ind.set(qn("w:rightChars"), str(int(round(chars * 100))))
    ind.set(qn("w:right"), "0")


def _clear_first_line_indent(paragraph):
    """去掉首行缩进（主送机关须居左顶格；落款与日期靠右空控制位置）。"""
    ppr = paragraph._element.find(qn("w:pPr"))
    if ppr is None:
        return
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        return
    for attr in ("w:firstLineChars", "w:firstLine"):
        if ind.get(qn(attr)) is not None:
            del ind.attrib[qn(attr)]


def _promote_layout(doc, meta: dict, has_title: bool) -> None:
    """把主送机关排成顶格、落款排成右空（§7.3.3 / §7.3.5.2）。

    显式传入 --author / --date 时以参数为准，不改动正文（避免与 _append_signature 重复）。
    """
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]
    if not paragraphs:
        return

    # 主送机关：标题下第一段，居左顶格（无标题时取首段）
    cand = None
    if has_title and len(paragraphs) > 1:
        cand = paragraphs[1]
    elif not has_title:
        cand = paragraphs[0]
    if cand is not None:
        text = cand.text.strip()
        if is_recipient_line(text):
            _clear_first_line_indent(cand)
            if has_title:
                # §7.3.2：主送机关编排于标题下空一行位置
                spacer = cand.insert_paragraph_before("")
                set_exact_line_spacing(spacer)
            print(f"[落位] 主送机关已单独成段、居左顶格（标题下空一行）：{text}")

    # 落款：署名右空二字，成文日期首字比署名首字右移二字；
    # 日期长于署名时按"日期右空二字、相应增加署名右空字数"处理。
    if meta.get("author") or meta.get("date"):
        return
    date_p = next((p for p in reversed(paragraphs[-4:]) if is_date_line(p.text)), None)
    if date_p is None:
        return
    idx = paragraphs.index(date_p)
    if idx == 0:
        return
    sign_p = paragraphs[idx - 1]
    if not is_signature_line(sign_p.text):
        return
    w_sign = _display_width(sign_p.text.strip())
    w_date = _display_width(date_p.text.strip())
    right_date = max(2.0, w_sign - w_date)
    right_sign = right_date + w_date - w_sign + 2
    for p in (sign_p, date_p):
        _clear_first_line_indent(p)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _set_right_chars(sign_p, right_sign)
    _set_right_chars(date_p, right_date)
    # §7.3.5.2：正文（或附件说明）下空一行编排发文机关署名
    spacer = sign_p.insert_paragraph_before("")
    set_exact_line_spacing(spacer)
    print(f"[落位] 落款已按 §7.3.5.2 右空排布：署名右空 {right_sign:g} 字、成文日期右空 {right_date:g} 字")


# ---------------------------------------------------------------------------
# export：内容 → .docx
# ---------------------------------------------------------------------------
def apply_paragraph_style(p, text: str, kind: str = "body_cn",
                          align=WD_ALIGN_PARAGRAPH.LEFT, indent: bool = True):
    """按 kind 设置字体 / 字号 / 行距 / 缩进。正文与层次标题统一 3 号、28 磅、缩进 2 字。"""
    run = p.add_run(text)
    set_run_fonts(run, G.FONT.get(kind, G.FONT["body_cn"]))
    run.font.size = Pt(G.FONT_SIZE_PT["三号"])
    p.alignment = align
    set_exact_line_spacing(p)
    if indent:
        set_first_line_indent(p)
    return run


def add_title(doc, text: str):
    """公文标题：2 号、居中、黑色（红色属发文机关标志，不得套到标题）。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(strip_inline_marks(text))
    set_run_fonts(run, G.TITLE["font_cn"])
    run.font.size = Pt(G.TITLE["size_pt"])
    set_exact_line_spacing(p)


def _setup_page(doc):
    sec = doc.sections[0]
    sec.page_width = Emu(G.PAGE["width_mm"] * MM_TO_EMU)
    sec.page_height = Emu(G.PAGE["height_mm"] * MM_TO_EMU)
    sec.top_margin = Emu(G.PAGE["margin_top_mm"] * MM_TO_EMU)
    sec.bottom_margin = Emu(G.PAGE["margin_bottom_mm"] * MM_TO_EMU)
    sec.left_margin = Emu(G.PAGE["margin_left_mm"] * MM_TO_EMU)
    sec.right_margin = Emu(G.PAGE["margin_right_mm"] * MM_TO_EMU)
    return sec


def _append_signature(doc, meta: dict):
    """落款与成文日期（若有）：右对齐、右空 2 字、28 磅行距（§7.3.5）。"""
    for key in ("author", "date"):
        if not meta.get(key):
            continue
        ap = doc.add_paragraph()
        ap.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        ar = ap.add_run(str(meta[key]))
        set_run_fonts(ar, G.FONT["body_cn"])
        ar.font.size = Pt(G.FONT_SIZE_PT["三号"])
        set_exact_line_spacing(ap)
        ppr = ap._element.get_or_add_pPr()
        ind = ppr.find(qn("w:ind"))
        if ind is None:
            ind = OxmlElement("w:ind")
            ppr.append(ind)
        ind.set(qn("w:rightChars"), str(INDENT_CHARS * 100))
        ind.set(qn("w:right"), "0")


def _emit_table(doc, rows):
    """生成表格：表头加粗居中，四周与内框加实线（Table Grid）。"""
    data_rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
    if not data_rows:
        return False
    ncol = max(len(r) for r in data_rows)
    table = doc.add_table(rows=len(data_rows), cols=ncol)
    try:
        table.style = "Table Grid"
    except KeyError:
        pass  # 模板缺该样式时退化为无框线，不中断导出
    for ri, row in enumerate(data_rows):
        for ci in range(ncol):
            cell = table.cell(ri, ci)
            txt = strip_inline_marks(row[ci]) if ci < len(row) else ""
            cp = cell.paragraphs[0]
            crun = cp.add_run(txt)
            set_run_fonts(crun, G.FONT["body_cn"])
            crun.font.size = Pt(G.FONT_SIZE_PT["三号"])
            if ri == 0:
                crun.font.bold = True
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return True


def build_docx_from_markdown(text: str, meta: dict,
                             title: str | None = None,
                             auto_title: bool = True):
    """把纯文本（Markdown 子集）排成 docx。

    title 为 None 且 auto_title 为真时，尝试把首个非空行识别为标题；
    显式传入 title 时，若首行本身已是 # 标题，则跳过该行避免排两次。
    """
    doc = Document()
    sec = _setup_page(doc)

    lines = text.splitlines()
    first = next((k for k, ln in enumerate(lines) if ln.strip()), None)
    skip_index = None
    if first is not None:
        head = lines[first].strip()
        if head.startswith("#"):
            if title:
                skip_index = first      # 已显式指定标题：消费该行，避免标题排两次
            elif auto_title:
                title = strip_inline_marks(head.lstrip("#").strip())
                skip_index = first
            # 显式 --no-title：不跳过，交给下面的 # 分支按普通标题段落排版
        elif auto_title and not title and looks_like_title(head):
            title = strip_inline_marks(head)
            skip_index = first

    if title:
        add_title(doc, title)

    # 落款与主送机关先按行定位：这些行必须单独成段，不能被"合并连续正文行"吞掉
    body_lines = [k for k in range(len(lines)) if lines[k].strip() and k != skip_index]
    protected = set()
    if not (meta.get("author") or meta.get("date")):
        for k in reversed(body_lines):
            if is_date_line(lines[k]):
                before = [j for j in body_lines if j < k]
                if before and is_signature_line(lines[before[-1]]):
                    protected.update({k, before[-1]})
                break
    for k in body_lines:
        if is_recipient_line(lines[k]):
            protected.add(k)
        break

    i = 0
    while i < len(lines):
        if i == skip_index:
            i += 1
            continue
        stripped = lines[i].strip()
        if not stripped:
            i += 1
            continue

        # 1) Markdown 标题（# 二级及以下按序数形态判字体）
        if stripped.startswith("#"):
            content = strip_inline_marks(stripped.lstrip("#").strip())
            p = doc.add_paragraph()
            apply_paragraph_style(p, content, detect_heading_level(content) or "body_cn")
            i += 1
            continue

        # 2) 表格
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            _emit_table(doc, rows)
            continue

        # 3) 层次标题（一、/（一）/1./（1））——任何输入格式都要判断，不能只在 # 分支里判
        kind = detect_heading_level(stripped)
        if kind:
            p = doc.add_paragraph()
            apply_paragraph_style(p, strip_inline_marks(stripped), kind)
            i += 1
            continue

        # 4) 无序列表（公文不用项目符号，去掉符号按正文排）
        if is_list_item(stripped):
            p = doc.add_paragraph()
            content = stripped.lstrip("-*+·• ").strip()
            apply_paragraph_style(p, strip_inline_marks(content))
            i += 1
            continue

        # 5) 图片
        m = re.match(r"^!\[(.*)\]\((.+)\)$", stripped)
        if m:
            path = m.group(2)
            if os.path.exists(path):
                try:
                    doc.add_picture(path, width=Emu(100 * MM_TO_EMU))
                    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                except Exception:
                    pass
            i += 1
            continue

        # 6) 普通段落：合并连续正文行，遇到空行 / 标题 / 列表 / 表格 / 图片即断
        #    主送机关与落款行不参与合并（否则会出现"各单位：为落实……"这种粘连）
        if i in protected:
            p = doc.add_paragraph()
            apply_paragraph_style(p, strip_inline_marks(stripped))
            i += 1
            continue

        buf = [strip_inline_marks(stripped)]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (not nxt or i in protected
                    or nxt.startswith(("#", "|", "!["))
                    or is_list_item(nxt) or detect_heading_level(nxt)):
                break
            buf.append(strip_inline_marks(nxt))
            i += 1
        p = doc.add_paragraph()
        apply_paragraph_style(p, "".join(buf))

    _promote_layout(doc, meta, has_title=bool(title))
    _append_signature(doc, meta)
    add_page_number_footer(doc, sec)
    return doc


BLOCK_KIND = {"h1": "h1_cn", "h2": "h2_cn", "h3": "h3_cn", "p": "body_cn"}


def build_docx_from_blocks(blocks: list, meta: dict, title: str | None = None):
    """按结构化块渲染 docx（JSON 输入专用）。

    块类型：h1 / h2 / h3 走层次标题字体，p 走正文，其余类型忽略并如实告知。
    """
    doc = Document()
    sec = _setup_page(doc)
    if title:
        add_title(doc, str(title))

    skipped = set()
    for b in blocks:
        typ = b.get("type", "p")
        text = strip_inline_marks(str(b.get("text", "")))
        if typ not in BLOCK_KIND:
            skipped.add(typ)
            continue
        if not text.strip():
            continue
        p = doc.add_paragraph()
        apply_paragraph_style(p, text, BLOCK_KIND[typ])

    _promote_layout(doc, meta, has_title=bool(title))
    _append_signature(doc, meta)
    add_page_number_footer(doc, sec)
    if skipped:
        print("[提示] 以下块类型本工具不支持，已跳过："
              + "、".join(sorted(skipped)) + "（可用 Markdown 表格替代）")
    return doc


def _read_input(path: str | None) -> str:
    """读输入：给了路径读文件；未给路径则读标准输入。"""
    if path:
        if not os.path.exists(path):
            raise FileNotFoundError(f"输入文件不存在：{path}")
        with open(path, encoding="utf-8") as f:
            return f.read()
    if sys.stdin.isatty():
        raise ValueError("未提供输入文件（-i），且标准输入为空")
    return sys.stdin.read()


def cmd_export(args):
    meta = {}
    if args.meta:
        try:
            meta = json.loads(args.meta)
        except json.JSONDecodeError as e:
            print(f"[错误] --meta 不是合法 JSON：{e}")
            return 2

    # 命令行单项参数优先于 --meta
    for k in ("author", "date", "redhead", "doc_number", "cc",
              "copies", "secret_level", "urgency"):
        if getattr(args, k, None):
            meta[k] = getattr(args, k)

    try:
        text = _read_input(args.input)
    except (FileNotFoundError, ValueError) as e:
        print(f"[错误] {e}")
        return 1

    if not text.strip():
        print("[错误] 输入为空，无内容可排版")
        return 1

    data = None
    if args.input and args.input.lower().endswith(".json"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            print(f"[错误] 输入 JSON 解析失败：{e}")
            return 2
        meta = {**meta, **data.get("meta", {})}

    # 版头参数（份号 / 密级 / 紧急程度）只校验、不渲染；非法值直接中止，
    # 避免"参数错了但文件已生成"（一个带错密级的公文比没有更糟）
    problems = _validate_head_meta(meta)
    if problems:
        for item in problems:
            print(f"[参数不通过] {item}")
        print("[已中止] 未生成文件。请修正参数后重试。")
        return 2

    if data is not None:
        doc = build_docx_from_blocks(
            data.get("blocks", []), meta,
            title=args.title or data.get("title") or None,
        )
    else:
        doc = build_docx_from_markdown(
            text, meta, title=args.title, auto_title=not args.no_title
        )

    out = args.output or "公文.docx"
    doc.save(out)
    print(f"[完成] 已导出：{out}")
    # 字体为运行时探测结果，逐次回显：不同机器装的字库不同，产物字体也会不同
    print(f"       字体：{G.describe_fonts()}")
    if not G.TITLE_FONT_IS_STANDARD:
        print("       提示：本机未装正版方正小标宋，标题已按优先级降级；正式印发建议换装正版字库，")
        print("             或将成品另存为 PDF 后再对外发送（PDF 会把字体嵌入文件，跨机器显示一致）。")

    # 未渲染项如实告知，不静默丢弃
    ignored = [k for k in ("redhead", "doc_number", "cc",
                           "copies", "secret_level", "urgency") if meta.get(k)]
    if ignored:
        names = {"redhead": "--redhead 发文机关标志", "doc_number": "--doc-number 发文字号",
                 "cc": "--cc 抄送机关",
                 "copies": "--copies 份号", "secret_level": "--secret-level 密级",
                 "urgency": "--urgency 紧急程度"}
        print("[未渲染] 以下参数已接收但本工具不渲染："
              + "、".join(names[k] for k in ignored))
        print("         请在交付说明中告知用户手工补充（份号/密级/紧急程度/红头/文号/版记）。")
    return 0


# ---------------------------------------------------------------------------
# 版头参数校验（并入 export；v2.3.7 起不再单独提供 check 子命令）
# ---------------------------------------------------------------------------
SECRET_RE = re.compile(r"^(绝密|机密|秘密)(★(\d+年|长期))?$")


def _validate_head_meta(meta):
    """校验份号 / 密级 / 紧急程度。返回问题列表，空列表即通过。

    这三项与红头、文号一样：本工具只校验、不渲染，由用户在 Word 里补版头。
    """
    problems = []
    copies = str(meta.get("copies") or "").strip()
    secret = str(meta.get("secret_level") or "").strip()
    urgency = str(meta.get("urgency") or "").strip()

    if copies and not re.fullmatch(r"\d{%d}" % G.ALLOWED["copies_digits"], copies):
        problems.append(
            f"份号须为 {G.ALLOWED['copies_digits']} 位阿拉伯数字（收到：{copies}）")
    if secret and not SECRET_RE.match(secret):
        problems.append(
            "密级须为 绝密/机密/秘密，可带保密期限（如 机密★10年 / 秘密★长期）；"
            f"收到：{secret}")
    if urgency and urgency not in G.ALLOWED["urgency"]:
        problems.append(
            "紧急程度须为 " + "/".join(G.ALLOWED["urgency"]) + f"（收到：{urgency}）")
    return problems


# ---------------------------------------------------------------------------
# audit：读回 .docx 核对
# ---------------------------------------------------------------------------
def cmd_audit(args):
    if not os.path.exists(args.input):
        print(f"[错误] 文件不存在：{args.input}")
        return 1
    doc = Document(args.input)
    sec = doc.sections[0]
    width_mm = sec.page_width / MM_TO_EMU
    height_mm = sec.page_height / MM_TO_EMU
    ml, mr = sec.left_margin / MM_TO_EMU, sec.right_margin / MM_TO_EMU
    mt, mb = sec.top_margin / MM_TO_EMU, sec.bottom_margin / MM_TO_EMU
    ta_w = width_mm - ml - mr
    ta_h = height_mm - mt - mb

    checks = [
        ("纸张 A4 210×297", abs(width_mm - 210) < 1 and abs(height_mm - 297) < 1),
        ("版心宽 156mm", abs(ta_w - G.TEXT_AREA["width_mm"]) < 1),
        ("版心高 225mm", abs(ta_h - G.TEXT_AREA["height_mm"]) < 1),
        ("上白边 37mm", abs(mt - G.PAGE["margin_top_mm"]) < 1),
        ("下白边 35mm", abs(mb - G.PAGE["margin_bottom_mm"]) < 1),
        ("左白边 28mm", abs(ml - G.PAGE["margin_left_mm"]) < 1),
        ("右白边 26mm", abs(mr - G.PAGE["margin_right_mm"]) < 1),
    ]
    ok = True
    for name, passed in checks:
        print(f"[{'✓' if passed else '✗'}] {name}")
        ok = ok and passed

    # 字体与行距抽查（信息性，不参与退出码判定）
    paras = [p for p in doc.paragraphs if p.text.strip()]
    allowed_fonts = set(G.FONT.values())
    bad_fonts, bad_spacing = set(), 0
    for p in paras:
        ls = p.paragraph_format.line_spacing
        if not (ls is not None and hasattr(ls, "pt") and abs(ls.pt - G.LINE_SPACING_PT) < 0.5):
            bad_spacing += 1
        for r in p.runs:
            rf = r._element.find(qn("w:rPr"))
            f = rf.find(qn("w:rFonts")) if rf is not None else None
            cn = f.get(qn("w:eastAsia")) if f is not None else None
            if cn and cn not in allowed_fonts:
                bad_fonts.add(cn)

    print(f"[信息] 段落 {len(paras)}，表格 {len(doc.tables)}")
    print(f"[抽查] 字体：{'全部为规范字体' if not bad_fonts else '发现非常用字体 ' + '、'.join(sorted(bad_fonts))}")
    print(f"[抽查] 行距：{len(paras) - bad_spacing}/{len(paras)} 段为固定 {G.LINE_SPACING_PT} 磅")
    print("[结论]", "版心与白边符合 GB/T 9704-2012" if ok else "存在偏差，请核对")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# pdf：docx → pdf（依赖 LibreOffice）
# ---------------------------------------------------------------------------
def find_soffice():
    candidates = [
        "soffice", "libreoffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for c in candidates:
        path = shutil.which(c) or (c if os.path.exists(c) else None)
        if path:
            return path
    return None


def cmd_pdf(args):
    if not os.path.exists(args.input):
        print(f"[错误] 文件不存在：{args.input}")
        return 1
    soffice = find_soffice()
    if not soffice:
        print("[未完成] 本机未检测到 LibreOffice，无法转 PDF。")
        print("          请安装 LibreOffice 后重试，或在 Word 中「另存为 PDF」。")
        return 1
    out_dir = os.path.dirname(os.path.abspath(args.input))
    try:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf",
                        "--outdir", out_dir, args.input], check=True, capture_output=True)
        print(f"[完成] 已转 PDF，输出目录：{out_dir}")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"[失败] 转换出错：{e}")
        return 1


# ---------------------------------------------------------------------------
# env：环境探测
# ---------------------------------------------------------------------------
def cmd_env(args):
    print(f"[Python] {sys.executable}")
    try:
        import docx
        print(f"[依赖] python-docx 已装（{getattr(docx, '__version__', 'ok')}）")
    except ImportError:
        print("[依赖] python-docx 未装 → pip install python-docx")
    print(f"[PDF] LibreOffice: {'可用' if find_soffice() else '未检测到'}")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser():
    p = argparse.ArgumentParser(description="章成排版工具（GB/T 9704-2012）")
    sub = p.add_subparsers(dest="cmd")

    e = sub.add_parser("export", help="Markdown/TXT/JSON → docx（-i 省略则读标准输入）")
    e.add_argument("-i", "--input", help="输入文件；省略则从标准输入读取")
    e.add_argument("-o", "--output")
    e.add_argument("--title", help="显式指定公文标题（不给则取 # 首行或自动识别首行）")
    e.add_argument("--no-title", action="store_true", help="不自动识别标题")
    e.add_argument("--meta", help='JSON 字符串，如 {"author":"...","date":"..."}')
    e.add_argument("--redhead")
    e.add_argument("--doc-number")
    e.add_argument("--author")
    e.add_argument("--date")
    e.add_argument("--cc")
    e.add_argument("--copies", help="份号 6 位（只校验不渲染）")
    e.add_argument("--secret-level", help="密级，如 机密★10年（只校验不渲染）")
    e.add_argument("--urgency", help="紧急程度（只校验不渲染）")
    e.set_defaults(func=cmd_export)

    a = sub.add_parser("audit", help="读回 docx 核对版式")
    a.add_argument("-i", "--input", required=True)
    a.set_defaults(func=cmd_audit)

    pdf = sub.add_parser("pdf", help="docx → pdf（需 LibreOffice）")
    pdf.add_argument("-i", "--input", required=True)
    pdf.set_defaults(func=cmd_pdf)

    sub.add_parser("env", help="环境探测").set_defaults(func=cmd_env)
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "cmd", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
