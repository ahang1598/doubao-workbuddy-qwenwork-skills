# -*- coding: utf-8 -*-
"""
券商深度报告生成库：在中性模板 docx 上原位填充，产出完整深度报告。

为什么基于模板而不是从零生成：模板自带封面（标题/评级/股票信息/作者/财务指标）、
目录域、三级标题样式、图表三行表、风险提示必填域、免责声明与评级说明后页、
页眉页脚——这些是合规交付物的一部分，手搓 XML 必然丢失。

用法（典型公司深度）：
    from deep_report import DeepReport
    r = DeepReport(org="XX证券研究所")        # 默认加载 assets/深度报告模板.docx
    r.fill("证券名称（证券代码）", "XX公司（000000.SZ）")
    r.fill("报告副标题", "一句话写出核心判断（例：主业龙头地位稳固，新业务进入放量期）")
    r.fill("投资评级", "买入")
    r.fill("评级变动", "首次覆盖")
    r.fill_date(2026, 7, 22)                  # 页眉与封面日期
    r.set_abstract([
        ("公司是……领域的龙头企业。", "公司前身为……"),
        ("我们认为，……核心投资逻辑在于：", "1）……2）……3）……"),
        ("盈利预测与估值建议：", "我们预计……首次覆盖给予“买入”评级。"),
        ("风险提示：", "宏观经济波动；业务进度不及预期；行业竞争加剧。"),
    ])
    r.h1("1. XX公司：一句话写清公司是做什么的")
    r.h2("1.1 发展历程：一句话写清从哪里起步、现在走到哪一步")
    r.para("正文……", lead="公司在主业上市占率居首，龙头地位显著。")
    r.figure("2017-2025年公司营业收入及增速（单位：亿元，%）",
             source="公司公告", image_path="rev.png")     # 无图先占位
    r.figure_pair(("A 产品销量（万件）", "公司公告"),
                  ("A 产品均价（元/件）", "公司公告"))
    r.data_table("公司管理层主要人员简介",
                 headers=["姓名", "职务", "简介"],
                 rows=[["…", "…", "…"]], source="公司官网", note="截至2026年7月")
    r.set_risks([("宏观经济波动风险", "若宏观消费疲软，……将影响公司……收入。"),
                 ("业务进度不及预期风险", "若……，可能影响……")])
    r.save("out.docx")

排版铁律（与 report_docx.py 一致）：所有新建 run 都补 rFonts
ascii/hAnsi=Tahoma、eastAsia=楷体_GB2312 且 w:hint="eastAsia"——
全角引号“ ”是中西文歧义字符，不带 hint 会被 Word 用 Tahoma 渲染成英文窄引号。
"""
import copy
import os
import re

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Mm

CJK, LATIN = "楷体_GB2312", "Tahoma"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

STYLE_H1 = "【正文】一级标题"
STYLE_H2 = "【正文】二级标题"
STYLE_H3 = "【正文】三级标题"
STYLE_BODY = "【正文】正文内容"

_here = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TEMPLATE = os.path.join(_here, "..", "assets", "深度报告模板.docx")


def _text(el):
    return "".join(t.text or "" for t in el.iter(f"{W}t"))


def _fix_fonts(rpr):
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), LATIN)
    rfonts.set(qn("w:hAnsi"), LATIN)
    rfonts.set(qn("w:eastAsia"), CJK)
    rfonts.set(qn("w:hint"), "eastAsia")


def _mk_run(proto_rpr, text, bold=None):
    """新建 run：rPr 深拷贝自原型（保留字号/字符样式），字体铁律强制补齐。"""
    r = proto_rpr.makeelement(qn("w:r"), {}) if proto_rpr is not None else None
    if r is None:
        from docx.oxml import OxmlElement
        r = OxmlElement("w:r")
    if proto_rpr is not None:
        rpr = copy.deepcopy(proto_rpr)
    else:
        rpr = r.makeelement(qn("w:rPr"), {})
    if bold is True:
        if rpr.find(qn("w:b")) is None:
            rpr.append(rpr.makeelement(qn("w:b"), {}))
    elif bold is False:
        for b in rpr.findall(qn("w:b")):
            rpr.remove(b)
    _fix_fonts(rpr)
    r.append(rpr)
    t = r.makeelement(qn("w:t"), {qn("xml:space"): "preserve"})
    t.text = text
    r.append(t)
    return r


def _clear_para(p_el, keep_ppr=True):
    for child in list(p_el):
        if keep_ppr and child.tag == f"{W}pPr":
            continue
        p_el.remove(child)


def _proto_rpr(p_el):
    """取段落第一个 run 的 rPr 作原型（可能为 None）。"""
    for r in p_el.iter(f"{W}r"):
        rpr = r.find(qn("w:rPr"))
        return copy.deepcopy(rpr) if rpr is not None else None
    return None



# ---------- 财务表数字不换行：按列宽估算文字宽度，放不下就整表缩小字号 ----------
_CHAR_EM = {",": 0.30, ".": 0.30, "-": 0.36, "−": 0.55, "%": 0.90, "x": 0.52, "X": 0.70, " ": 0.30, "(": 0.35, ")": 0.35, "（": 1.0, "）": 1.0}


def _text_em(txt):
    w = 0.0
    for ch in str(txt):
        if ch in _CHAR_EM:
            w += _CHAR_EM[ch]
        elif ch.isdigit():
            w += 0.62                        # Tahoma 数字 0.546em，渲染替代字体更宽，按 0.62 保守估
        elif ch.isascii():
            w += 0.66
        else:
            w += 1.0                         # 汉字
    return w


def _run_size_pt(rpr, default=7.5):
    if rpr is not None:
        sz = rpr.find(qn("w:sz"))
        if sz is not None and (sz.get(qn("w:val")) or "").isdigit():
            return int(sz.get(qn("w:val"))) / 2
    return default


def fit_table_numbers(tbl, min_pt=5.5, skip_rows=1):
    """表格里数字格（含千分位/负号/百分号）一律不换行；按列宽估算，放不下就把整张表（标题行除外）的字号等比缩小，
    最小 min_pt。返回 (缩到的字号或 None, 仍放不下的格数)。"""
    import re as _re
    grid = tbl.find(f"{W}tblGrid")
    cols = [int(c.get(qn("w:w")) or 0) / 20 for c in grid.findall(f"{W}gridCol")] if grid is not None else []
    tblpr = tbl.find(f"{W}tblPr")
    mar = 5.76 * 2
    if tblpr is not None and tblpr.find(qn("w:tblCellMar")) is not None:
        m = tblpr.find(qn("w:tblCellMar")); mar = 0
        for side in ("left", "right"):
            e = m.find(qn(f"w:{side}"))
            mar += (int(e.get(qn("w:w")) or 0) / 20) if e is not None else 5.76
    scale = 1.0; base = None
    trs = tbl.findall(f"{W}tr")
    for tr in trs[skip_rows:]:
        ci = 0
        for tc in tr.findall(f"{W}tc"):
            tcpr = tc.find(qn("w:tcPr"))
            span = 1
            if tcpr is not None and tcpr.find(qn("w:gridSpan")) is not None:
                span = int(tcpr.find(qn("w:gridSpan")).get(qn("w:val")) or 1)
            width = sum(cols[ci:ci + span]) if cols else 0
            cmar = mar
            if tcpr is not None and tcpr.find(qn("w:tcMar")) is not None:
                tm = tcpr.find(qn("w:tcMar")); cmar = 0
                for side in ("left", "right"):
                    e = tm.find(qn(f"w:{side}"))
                    cmar += (int(e.get(qn("w:w")) or 0) / 20) if e is not None else 5.76
            ci += span
            txt = "".join(t.text or "" for t in tc.iter(f"{W}t")).strip()
            if not txt or not _re.fullmatch(r"[-−+]?[\d,]+(\.\d+)?%?[xX倍]?", txt) or width <= 0:
                continue
            p0 = tc.find(f"{W}p"); rpr = _proto_rpr(p0) if p0 is not None else None
            size = _run_size_pt(rpr); base = base or size
            need = _text_em(txt) * size + 1.0
            avail = max(width - cmar, 1.0) * 0.95
            if need > avail:
                scale = min(scale, avail / need)
    if scale >= 1.0 or base is None:
        return None, 0
    new_pt = max(min_pt, int(base * scale * 2) / 2)
    for tr in trs[skip_rows:]:
        for r in tr.iter(f"{W}r"):
            rpr = r.find(qn("w:rPr"))
            if rpr is None:
                rpr = r.makeelement(qn("w:rPr"), {}); r.insert(0, rpr)
            cur = _run_size_pt(rpr)
            tgt = max(min_pt, int(cur * (new_pt / base) * 2) / 2)
            for tag in ("w:sz", "w:szCs"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = rpr.makeelement(qn(tag), {}); rpr.append(el)
                el.set(qn("w:val"), str(int(tgt * 2)))
    still = 1 if (base * scale < min_pt - 1e-6) else 0     # 缩到下限仍放不下才提示
    return new_pt, still



_META_RE = re.compile(r"(先讲清楚|先说清楚|先讲是什么|需要说明的是|需要说明证据|需要强调|需要区分|需要指出|证据边界|本节不|本章|本报告(?:不|只|将|用|替|中)|报告只能|报告不写|只能作参考|示意结构|非权威|这一估值最依赖|综上所述|下面(?:我们|将|分别)|以下几点|首先要说明)")

def _similar(a, b):
    """两句话的相似度：字符级 SequenceMatcher，用于识别黑字复读红字。"""
    import difflib
    a = re.sub(r"[\s，。；：、（）()\d.%,]", "", str(a)); b = re.sub(r"[\s，。；：、（）()\d.%,]", "", str(b))
    if not a or not b: return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()

class DeepReport:
    def __init__(self, template=DEFAULT_TEMPLATE, org="XX证券研究所", compact=False):
        """org：研究机构名，用于图表来源行收尾，并替换模板里的“XX证券研究所”占位。
        默认字号行距 = 卖方深度报告常用值，也就是模板原值：
        正文 10.5pt / 行距固定 14pt、标题 15 / 12 / 10.5pt、封面摘要 10pt / 行距固定 14pt，字间距 0，正文两端对齐。
        compact=True：紧凑一档（正文 10pt / 13pt，标题 14/11.5/10.5，摘要 9.5pt / 12pt），只在封面放不下时用。
        也可以事后调用 set_typography() 自定义。"""
        self.org = org
        self.workpaper = None        # bind_workpaper(wp) 后，每张图/数据表自动在底稿里占同号 sheet
        self._chapter = ""           # 最近一个标题，自动写进底稿「对应章节/页码」
        self.doc = Document(template)
        self.body = self.doc.element.body
        self._harvest()
        self._purge_sample()
        self._enable_update_fields()
        if org != "XX证券研究所":
            self.fill("XX证券研究所", org)
        if compact:
            self.set_typography(**self.COMPACT, line_rule="atLeast")

    # ---------- 字号与行距 ----------
    COMPACT = dict(body_pt=10, body_line_pt=13, h1_pt=14, h2_pt=11.5, h3_pt=10.5, abstract_pt=9.5, abstract_line_pt=12)

    def set_typography(self, body_pt=10.5, body_line_pt=14, h1_pt=15, h2_pt=12, h3_pt=10.5, abstract_pt=10,
                       abstract_line_pt=14, line_rule="exact"):
        """改模板样式里的字号与行距（单位 pt）。只动样式定义，不动每个 run，所以全篇一致。
        默认值 = 卖方深度报告常用值（正文 10.5pt、行距固定 14pt；一级 15、二级 12、三级 10.5；摘要 10pt / 固定 14pt）。
        line_rule：exact（固定值，卖方报告常规用法）或 atLeast（最小值，行里有大图标时不裁切）。"""
        def _set(style_name, size_pt=None, line_pt=None):
            try:
                st = self.doc.styles[style_name].element
            except KeyError:
                return
            if size_pt is not None:
                rpr = st.find(qn("w:rPr"))
                if rpr is None:
                    rpr = st.makeelement(qn("w:rPr"), {}); st.append(rpr)
                for tag in ("w:sz", "w:szCs"):
                    el = rpr.find(qn(tag))
                    if el is None:
                        el = rpr.makeelement(qn(tag), {}); rpr.append(el)
                    el.set(qn("w:val"), str(int(round(size_pt * 2))))
            if line_pt is not None:
                ppr = st.find(qn("w:pPr"))
                if ppr is None:
                    ppr = st.makeelement(qn("w:pPr"), {}); st.insert(0, ppr)
                sp = ppr.find(qn("w:spacing"))
                if sp is None:
                    sp = ppr.makeelement(qn("w:spacing"), {}); ppr.append(sp)
                sp.set(qn("w:line"), str(int(round(line_pt * 20)))); sp.set(qn("w:lineRule"), line_rule)
        _set(STYLE_BODY, body_pt, body_line_pt)
        _set(STYLE_H1, h1_pt); _set(STYLE_H2, h2_pt); _set(STYLE_H3, h3_pt)
        _set("【摘要】摘要标题", abstract_pt); _set("【摘要】摘要正文", abstract_pt)
        # 摘要段落的行距写在段落里（封面单元格内），样式上没有段落行距，直接改封面摘要格的段落
        for p in self.body.iter(f"{W}p"):
            ps = p.find(f"{W}pPr/{W}pStyle")
            if ps is not None and ps.get(qn("w:val")) in ("摘要摘要正文", "摘要摘要标题"):
                pass
        self._abstract_line_pt = abstract_line_pt
        self._abstract_line_rule = line_rule
        return self

    # ---------- 初始化 ----------
    def _paras(self):
        from docx.text.paragraph import Paragraph
        for el in self.body.iter(f"{W}p"):
            yield Paragraph(el, self.doc)

    def _style_name(self, p_el):
        ps = p_el.find(f"{W}pPr/{W}pStyle")
        if ps is None:
            return ""
        sid = ps.get(qn("w:val"))
        try:
            return self.doc.styles.get_style_id and self._sid2name.get(sid, sid)
        except Exception:
            return sid

    #: 用户自带模板时的样式名候选（按顺序找，找到第一个存在的）
    STYLE_CANDIDATES = {
        STYLE_H1: [STYLE_H1, "Heading 1", "标题 1", "heading 1", "一级标题"],
        STYLE_H2: [STYLE_H2, "Heading 2", "标题 2", "heading 2", "二级标题"],
        STYLE_H3: [STYLE_H3, "Heading 3", "标题 3", "heading 3", "三级标题"],
        STYLE_BODY: [STYLE_BODY, "正文", "Normal", "Body Text", "正文文本"],
    }

    def _resolve_styles(self):
        """把四个逻辑样式名映射到模板里真实存在的样式名；内置模板原样，用户模板按候选表匹配。"""
        names = {st.name for st in self.doc.styles}
        self.S = {}
        for logical, cands in self.STYLE_CANDIDATES.items():
            self.S[logical] = next((c for c in cands if c in names), None)
        self.warnings = []
        self._company_name = None
        for logical, real in self.S.items():
            if real is None:
                self.warnings.append(f"模板缺少样式 {logical}，将用正文样式代替")
                self.S[logical] = self.S.get(STYLE_BODY) or "Normal"

    def _harvest(self):
        """收集样例段落/图表表格作为原型。内置模板有示例段落可做原型；用户模板没有示例时，按样式新建最小原型。"""
        self._resolve_styles()
        self._sid2name = {s.style_id: s.name for s in self.doc.styles}
        self.proto = {}
        real2logical = {v: k for k, v in self.S.items()}
        for p in self._paras():
            name = p.style.name if p.style else ""
            logical = real2logical.get(name)
            if logical and logical not in self.proto:
                self.proto[logical] = copy.deepcopy(p._element)
        for logical in (STYLE_H1, STYLE_H2, STYLE_H3, STYLE_BODY):
            if logical not in self.proto:
                para = self.doc.add_paragraph(style=self.S[logical]); el = para._element
                el.getparent().remove(el); self.proto[logical] = el
        # 图表表格原型：按“此处录入标题”出现次数 + 列数区分
        self.tbl_single = self.tbl_pair = self.tbl_data = None
        for tbl in self.body.iter(f"{W}tbl"):
            txt = _text(tbl)
            if "此处录入标题" not in txt or "内容目录" in txt:
                continue
            first_tr = tbl.find(f"{W}tr")
            ncols = len(first_tr.findall(f"{W}tc"))
            nrows = len(tbl.findall(f"{W}tr"))
            if ncols == 1 and nrows == 3 and self.tbl_single is None:
                self.tbl_single = copy.deepcopy(tbl)
            elif ncols == 3 and self.tbl_pair is None:
                self.tbl_pair = copy.deepcopy(tbl)
            elif nrows >= 4 and self.tbl_data is None:
                self.tbl_data = copy.deepcopy(tbl)
        if self.tbl_single is None:
            self.tbl_single = self._fallback_fig_table(1); self.warnings.append("模板无图表框样例，单栏图表框用内置简版")
        if self.tbl_pair is None:
            self.tbl_pair = self._fallback_fig_table(3); self.warnings.append("模板无双图表框样例，双图表框用内置简版")

    def _fallback_fig_table(self, ncols):
        """用户模板没有图表三行表时，现做一个：标题行 / 内容行 / 来源行（双图时中间留一空列）。"""
        t = self.doc.add_table(rows=3, cols=ncols)
        for r, label in enumerate(("此处录入标题", "", "资料来源：XX证券研究所")):
            for c in range(ncols):
                cell = t.cell(r, c)
                if c == 1 and ncols == 3:
                    continue
                cell.text = label if r != 1 else ""
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.font.size = __import__("docx.shared", fromlist=["Pt"]).Pt(8)
                        _fix_fonts(run._element.get_or_add_rPr())
        el = t._tbl; el.getparent().remove(el)
        return el

    def _purge_sample(self):
        """删除模板正文示例（从第一个正文一级标题到“风险提示”标题之前）。"""
        start = end = None
        for p in self._paras():
            name = p.style.name if p.style else ""
            if name == self.S[STYLE_H1]:
                if start is None and p.text.strip() != "风险提示":
                    start = p._element
                if p.text.strip() == "风险提示":
                    end = p._element
                    break
        if end is None:
            # 用户模板没有「风险提示」标题：正文追加到文末（sectPr 之前），风险提示由 set_risks 自己建
            self._risk_h1 = None
            self.warnings.append("模板无「风险提示」标题，正文追加到文末")
            return
        if start is None:
            self._risk_h1 = end
            return
        self._risk_h1 = end
        # start..end 之间（含 start，不含 end）的顶层元素全部删除
        node = start
        # 上溯到 body 的直接子元素
        def top(el):
            while el.getparent() is not None and el.getparent() is not self.body:
                el = el.getparent()
            return el
        node, stop = top(start), top(end)
        while node is not None and node is not stop:
            nxt = node.getnext()
            self.body.remove(node)
            node = nxt

    def _enable_update_fields(self):
        """让 Word 打开时刷新目录/图表目录域。"""
        settings = self.doc.settings.element
        if settings.find(qn("w:updateFields")) is None:
            uf = settings.makeelement(qn("w:updateFields"), {qn("w:val"): "true"})
            settings.insert(0, uf)

    # ---------- 封面与全局 ----------
    def fill(self, placeholder, new_text):
        """整篇查找替换占位文本（跨 run 不支持，模板占位符都在单 run 内）。"""
        if placeholder == "证券名称（证券代码）" and new_text:
            self._company_name = str(new_text).split("（")[0].split("(")[0].strip()
        n = 0
        for t in self.doc.element.iter(f"{W}t"):
            if t.text and placeholder in t.text:
                t.text = t.text.replace(placeholder, new_text)
                n += 1
        for section in self.doc.sections:
            for part in (section.header, section.footer, section.first_page_header,
                         section.first_page_footer, section.even_page_header,
                         section.even_page_footer):
                if part is None:
                    continue
                for t in part._element.iter(f"{W}t"):
                    if t.text and placeholder in t.text:
                        t.text = t.text.replace(placeholder, new_text)
                        n += 1
        if n == 0:
            n = self._fill_split(placeholder, new_text)
        return n

    def _fill_split(self, placeholder, new_text):
        """占位文本被拆在多个 run 里（如封面标题“证券名称|（|证券代码|）”）时，
        在段落级合并替换：结果写进第一个 run，其余 run 清空，保留首 run 的字符格式。"""
        n = 0
        roots = [self.doc.element]
        for section in self.doc.sections:
            for part in (section.header, section.footer):
                if part is not None:
                    roots.append(part._element)
        for root in roots:
            for p in root.iter(f"{W}p"):
                ts = [t for t in p.iter(f"{W}t")]
                full = "".join(t.text or "" for t in ts)
                if placeholder not in full:
                    continue
                ts[0].text = full.replace(placeholder, new_text)
                for t in ts[1:]:
                    t.text = ""
                n += 1
        return n

    def fill_date(self, y, m, d):
        """把 xxxx年xx月xx日 形式的日期占位（页眉、封面注）替换为实际日期。
        只在包含 年/月/日 的段落内替换，避免误伤其他 xxxx/xx 占位。"""
        n = 0
        roots = [self.doc.element.body]
        for section in self.doc.sections:
            for part in (section.header, section.footer, section.first_page_header,
                         section.first_page_footer, section.even_page_header,
                         section.even_page_footer):
                if part is not None:
                    roots.append(part._element)
        for root in roots:
            for p in root.iter(f"{W}p"):
                full = _text(p)
                if not re.search(r"x{2,4}\s*年|x{2}\s*月|x{2}\s*日", full):
                    continue
                vals = [f"{m:02d}", f"{d:02d}"]
                for t in p.iter(f"{W}t"):
                    if not t.text:
                        continue
                    if "xxxx" in t.text:
                        t.text = t.text.replace("xxxx", f"{y:04d}")
                        n += 1
                    t.text = re.sub(r"xx(?=月)", f"{m:02d}", t.text)
                    t.text = re.sub(r"xx(?=日)", f"{d:02d}", t.text)
                    while t.text.strip() == "xx" and vals:
                        t.text = t.text.replace("xx", vals.pop(0))
                        n += 1
        return n

    def set_abstract(self, blocks):
        """封面摘要。blocks: [(红色加粗导语, 正文) 或 纯字符串, ...]。
        导语沿用模板字符样式【摘要】摘要标题（加粗红），正文用【摘要】摘要正文。"""
        anchor_p = None
        for p in self.body.iter(f"{W}p"):
            if _text(p).startswith("具体事件"):
                anchor_p = p
                break
        if anchor_p is None:
            self.warnings.append("模板无封面摘要占位（“具体事件”），set_abstract 跳过")
            return
        tc = anchor_p.getparent()
        # 原型：导语 run（摘要标题字符样式）、正文 run（摘要正文字符样式）、段落 pPr
        lead_rpr = body_rpr = None
        for r in anchor_p.iter(f"{W}r"):
            rpr = r.find(qn("w:rPr"))
            if rpr is None:
                continue
            rs = rpr.find(qn("w:rStyle"))
            if lead_rpr is None:
                lead_rpr = copy.deepcopy(rpr)
            elif body_rpr is None and (rs is None or
                                       rs.get(qn("w:val")) != lead_rpr.find(qn("w:rStyle")).get(qn("w:val"))
                                       if lead_rpr.find(qn("w:rStyle")) is not None else True):
                body_rpr = copy.deepcopy(rpr)
        if body_rpr is None:
            body_rpr = copy.deepcopy(lead_rpr)
        proto_p = copy.deepcopy(anchor_p)
        _clear_para(proto_p)
        # 清空该单元格里的全部段落，按 blocks 重建（块间留一个空段作视觉间隔）
        first_pos = list(tc).index(anchor_p)
        for p in tc.findall(f"{W}p"):
            tc.remove(p)
        pos = first_pos
        for i, blk in enumerate(blocks):
            lead, rest = blk if isinstance(blk, tuple) else (None, blk)
            p = copy.deepcopy(proto_p)
            lp = getattr(self, "_abstract_line_pt", None)
            if lp:
                ppr = p.find(qn("w:pPr"))
                if ppr is None:
                    ppr = p.makeelement(qn("w:pPr"), {}); p.insert(0, ppr)
                sp = ppr.find(qn("w:spacing"))
                if sp is None:
                    sp = ppr.makeelement(qn("w:spacing"), {}); ppr.append(sp)
                sp.set(qn("w:line"), str(int(round(lp * 20)))); sp.set(qn("w:lineRule"), getattr(self, "_abstract_line_rule", "exact"))
            if lead:
                p.append(_mk_run(lead_rpr, lead))
            if rest:
                p.append(_mk_run(body_rpr, rest))
            tc.insert(pos, p)
            pos += 1
            if i < len(blocks) - 1:
                gap = copy.deepcopy(proto_p)
                tc.insert(pos, gap)
                pos += 1

    # ---------- 正文 ----------
    def _insert(self, el):
        if self._risk_h1 is None:
            sect = self.body.find(qn("w:sectPr"))
            (sect.addprevious(el) if sect is not None else self.body.append(el))
        else:
            self._risk_h1.addprevious(el)
        return el

    def _new_para(self, style_key, text=None, lead=None):
        p = copy.deepcopy(self.proto[style_key])
        rpr = _proto_rpr(p)
        _clear_para(p)
        if lead:
            p.append(_mk_run(rpr, lead, bold=True))
        if text:
            p.append(_mk_run(rpr, text))
        return p

    # 骨架里的问句标签（"公司是做什么的""未来看点在哪里"）是给自己看的提纲，不能照抄成标题；标题必须是判断句
    _SKELETON_Q = re.compile(r"(做什么|是什么|卖什么|是谁|怎么赚钱|如何|为什么|在哪里|看什么|有哪些)的?[：:？?]")

    def _check_heading(self, text):
        t = str(text).strip()
        m = self._SKELETON_Q.search(t.split("：")[0] + "：") if "：" in t or ":" in t else self._SKELETON_Q.search(t + "：")
        if m:
            self.warnings.append(f"标题照抄了骨架里的问句「{t[:30]}」：骨架的问题是提纲，标题要写成回答它的判断句（例：「A 业务占收入九成，公司卖的是整套方案而不是单件产品」）")

    def h1(self, text):
        if str(text).strip() == "风险提示" and getattr(self, "_risk_h1", None) is not None:
            self.warnings.append("模板已有「风险提示」一级标题，不要再 h1(\"风险提示\")；风险内容用 set_risks() 填进去（已跳过这次插入）")
            return None
        self._check_heading(text)
        self._chapter = text
        return self._insert(self._new_para(STYLE_H1, text))

    def h2(self, text):
        self._check_heading(text)
        self._chapter = text
        return self._insert(self._new_para(STYLE_H2, text))

    def h3(self, text):
        self._chapter = text
        return self._insert(self._new_para(STYLE_H3, text))

    # ---------- 底稿联动：报告里第 N 个图表框 = 底稿「图表N」 ----------
    def bind_workpaper(self, wp):
        """把研究底稿绑到报告上。之后 figure / figure_pair / data_table 每占一个编号，底稿就自动登记同号的
        「图表N」（标题、章节、成图数据、图型、来源名都从报告带过去），示意图和数据表也占号。
        模型只需再用 wp.chart(N, source=…, url=…, facts=…, screenshot=…) 补右栏参考资料，不用自己数号、不用重抄数据。
        已经在底稿里登记过的编号会按标题核对，对不上会写进 wp.check() 和 r.warnings。"""
        self.workpaper = wp
        wp._report = self
        for no, t in enumerate(getattr(self, "figure_titles", []), 1):     # 绑定前已放的图也补登记（无数据）
            wp._from_report(no, t, chapter=self._chapter, source=None)
        return self

    def _register_wp(self, no, title, source, chart=None, image=None, table=None, note=None):
        if self.workpaper is None:
            return
        msg = self.workpaper._from_report(no, title, chapter=self._chapter, source=source, chart=chart,
                                          image=image, table=table, note=note, org=self.org)
        if msg:
            self.warnings.append(msg)

    _JUDGE = ("认为", "预计", "有望", "并不", "不贵", "便宜", "空间", "领先", "最", "将", "已", "仍", "或", "可能", "说明", "意味", "显示", "因", "所以", "但", "好于", "差于", "高于", "低于", "快于", "慢于", "足够", "不足", "过高", "过低", "合理")

    def para(self, text="", lead=None):
        """正文段。lead 为段首加粗导语句：一句话的完整结论，整段唯一的粗体。
        数字清单 / 可比公司列举 / 分号并列属于黑字，放 text 不放 lead。"""
        if lead:
            L = str(lead).strip()
            nums = len(re.findall(r"\d+(?:[.,]\d+)?", L))
            if len(L) > 60:
                self.warnings.append(f"导语过长（{len(L)} 字）：加粗只放一句结论，解释放 text——「{L[:30]}…」")
            if (nums >= 4 or "；" in L or L.count("、") >= 3) and not any(j in L for j in self._JUDGE):
                self.warnings.append(f"导语像数据清单不像结论（{nums} 个数字）：把结论句提到最前面放 lead，数字放 text——「{L[:30]}…」")
            if not text:
                self.warnings.append(f"整段只有加粗导语没有黑字解释：「{L[:30]}…」")
            if text:
                first = re.split(r"[。！？；]", str(text).strip(), 1)[0]
                if len(first) >= 10 and _similar(L, first) >= 0.55:
                    self.warnings.append(f"黑字第一句在复读红字（AI 腔）：「{first[:30]}…」——删掉它，黑字直接从证据或数字开始")
                elif len(first) >= 12 and not re.search(r"\d", first) and not re.search(r"\d", L):
                    self.warnings.append(f"黑字第一句是没有数字的结论句，疑似换个说法复读红字：「{first[:30]}…」——黑字第一句应是证据（数字、事实、时间）")
        if text:
            T = str(text)
            m = _META_RE.search(T)
            if m:
                self.warnings.append(f"段里有作者自白 / 元话语「{m.group(0)}」：删掉，直接写事实或结论（例：不写「先讲清楚公司卖什么」，直接写「公司卖四类东西：A 产品…」）")
            if len(re.findall(r"(?:^|[。；，：])\s*[一二三四五六]是", T)) >= 3:
                self.warnings.append(f"段里用「一是…二是…三是…」编号排比（AI 腔）：改成自然的句子，各自成句或用分号并列，不编号——「{T[:30]}…」")
        return self._insert(self._new_para(STYLE_BODY, text, lead=lead))

    def spacer(self):
        return self._insert(self._new_para(STYLE_BODY, ""))

    # ---------- 图表 ----------
    def _fill_chart_cell(self, tbl, title=None, source=None, image_path=None,
                         note=None, which=0, chart=None):
        """填充图表三行表的第 which 列（0 左 / 2 右；单图表恒为 0）。"""
        trs = tbl.findall(f"{W}tr")
        def cell(tr):
            tcs = tr.findall(f"{W}tc")
            return tcs[which if which < len(tcs) else 0]
        # 标题行
        if title is not None:
            for p in cell(trs[0]).findall(f"{W}p"):
                rpr = _proto_rpr(p)
                _clear_para(p)
                p.append(_mk_run(rpr, title))
                break
        # 内容行
        body_tc = cell(trs[1])
        p0 = body_tc.find(f"{W}p")
        rpr = _proto_rpr(p0)
        _clear_para(p0)
        pair = len(trs[0].findall(f"{W}tc")) > 1
        # 图不许超出图表框：按内容格的实际宽度（tcW，扣 4mm 边距）封顶，模板是 186mm / 92mm，用户模版可能更窄
        tcw = body_tc.find(f"{W}tcPr/{W}tcW")
        cell_mm = (int(tcw.get(qn("w:w"))) / 20 / 72 * 25.4) if (tcw is not None and (tcw.get(qn("w:w")) or "").isdigit()) else (92 if pair else 186)
        width_mm = min(75 if pair else 150, cell_mm - 4)
        if chart is not None:
            from native_chart import add_chart
            # 单栏 150×62mm、双栏 75×52mm：与样例里图表对象的长宽比一致
            add_chart(self.doc, p0, chart, width_mm, width_mm * (52 / 75 if pair else 62 / 150), name=title)
        elif image_path:
            from docx.text.paragraph import Paragraph
            para = Paragraph(p0, self.doc)
            run = para.add_run()
            run.add_picture(image_path, width=Mm(width_mm))
        else:
            p0.append(_mk_run(rpr, "【此处插入图表】"))
        # 来源行
        if source is not None:
            src = source if source.startswith("资料来源") else \
                f"资料来源：{source}，{self.org}"
            if note:
                src += f"。注：{note}"
            for p in cell(trs[2]).findall(f"{W}p"):
                rpr = _proto_rpr(p)
                _clear_para(p)
                p.append(_mk_run(rpr, src))
                break

    # ---------- 封面股票信息 / 财务指标 / 附录三大报表 ----------
    def _tbl_rows(self, tbl):
        return [tr.findall(f"{W}tc") for tr in tbl.findall(f"{W}tr")]

    def _tc_text(self, tc):
        return "".join(t.text or "" for t in tc.iter(f"{W}t")).strip()

    def _set_tc(self, tc, text, bold=None):
        """把单元格文本整体替换为 text，沿用该格第一个 run 的字符格式（没有 run 就借同行标签格的）。
        数值（含千分位/负号/百分号/小数）一律右对齐并设 noWrap，保证财务表里的数字不折行。"""
        import re as _re
        txt = "" if text is None else str(text)
        if _re.fullmatch(r"[-+]?[\d,]+(\.\d+)?%?[xX倍]?", txt.strip() or "x"):
            tcpr = tc.find(qn("w:tcPr"))
            if tcpr is None:
                tcpr = tc.makeelement(qn("w:tcPr"), {}); tc.insert(0, tcpr)
            if tcpr.find(qn("w:noWrap")) is None:
                tcpr.append(tcpr.makeelement(qn("w:noWrap"), {}))
            p0 = tc.find(f"{W}p")
            if p0 is not None:
                ppr = p0.find(qn("w:pPr"))
                if ppr is None:
                    ppr = p0.makeelement(qn("w:pPr"), {}); p0.insert(0, ppr)
                jc = ppr.find(qn("w:jc"))
                if jc is None:
                    jc = ppr.makeelement(qn("w:jc"), {}); ppr.append(jc)
                jc.set(qn("w:val"), "right")
        p = tc.find(f"{W}p")
        if p is None:
            p = tc.makeelement(qn("w:p"), {})
            tc.append(p)
        rpr = _proto_rpr(p)
        if rpr is None:
            tr = tc.getparent()
            for other in tr.findall(f"{W}tc"):
                rpr = _proto_rpr(other.find(f"{W}p")) if other.find(f"{W}p") is not None else None
                if rpr is not None:
                    break
        _clear_para(p)
        p.append(_mk_run(rpr, "" if text is None else str(text), bold=bold))

    def _find_table(self, must_have):
        for tbl in self.body.iter(f"{W}tbl"):
            texts = {self._tc_text(tc) for tr in tbl.findall(f"{W}tr") for tc in tr.findall(f"{W}tc")}
            if all(any(k == t or k in t for t in texts) for k in must_have):
                if len(list(tbl.iter(f"{W}tbl"))) == 1:   # 不要外层容器表
                    return tbl
        raise KeyError(f"模板里找不到包含 {must_have} 的表")

    @staticmethod
    def _fmt_fin(label, v):
        """按行标签的量纲格式化：百万元/亿元取整千分位，%/倍/比率一位小数，EPS/每股两位小数；字符串原样。"""
        if v is None:
            return ""
        if isinstance(v, str):
            return v
        if any(k in label for k in ("EPS", "每股", "元/股", "P/B", "流动比率", "速动比率")):
            return f"{v:,.2f}"
        if any(k in label for k in ("%", "倍", "比率", "P/E", "EV/EBITDA", "周转", "ROE", "ROIC", "增长率")):
            return f"{v:,.1f}"
        if abs(v) >= 1_000_000:
            return f"{v:.0f}"           # 7 位以上去千分位，33pt 宽的列才放得下
        return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.1f}"

    def set_stock_info(self, industry=None, close_price=None, price_date=None, market_cap=None, total_shares=None,
                       float_pct=None, avg_volume_30d=None):
        """封面「股票信息」栏：行业/二级行业、收盘价（元）、总市值（百万元）、总股本（百万股）、自由流通股（%）、30日日均成交量（百万股）。
        price_date 形如 "10月15日"，会把标签“xx月xx日收盘价(元)”里的日期一起换掉。"""
        try:
            tbl = self._find_table(["总市值(百万元)", "总股本(百万股)"])
        except KeyError:
            self.warnings.append("模板无「股票信息」表，set_stock_info 跳过"); return self
        rows = self._tbl_rows(tbl)
        vals = {"收盘价": close_price, "总市值": market_cap, "总股本": total_shares, "自由流通股": float_pct, "30日日均成交量": avg_volume_30d}
        for tcs in rows:
            if len(tcs) < 2:
                continue
            label = self._tc_text(tcs[0])
            if label == "行业" and industry:
                self._set_tc(tcs[0], industry if isinstance(industry, str) else industry[0])
                if not isinstance(industry, str) and len(industry) > 1:
                    self._set_tc(tcs[1], industry[1])
                continue
            for k, v in vals.items():
                if k in label and v is not None:
                    self._set_tc(tcs[1], v if isinstance(v, str) else (f"{v:,.2f}" if k in ("收盘价", "30日日均成交量") else f"{v:,.0f}" if k == "总市值" else f"{v:,.2f}"))
                    if k == "收盘价" and price_date:
                        self._set_tc(tcs[0], f"{price_date}收盘价(元)")
        return self

    def set_fin_indicators(self, years, data, price_note=None):
        """封面「财务指标」表（合规必填）。years: 5 个表头如 ["2024A","2025E","2026E","2027E","2028E"]；
        data: {行标签: [5 个值]}，行标签须与模板一致：营业收入（百万元）、增长率yoy（%）(两行，按出现顺序分别对应营收和归母净利润)、
        归母净利润（百万元）、EPS最新摊薄（元/股）、净资产收益率（%）、P/E（倍）、P/B（倍）。
        也可直接给 data={"营业收入": [...], "营收增速": [...], "归母净利润": [...], "净利润增速": [...], "EPS": [...], "ROE": [...], "PE": [...], "PB": [...]}。
        price_note: 如 "2026年10月15日"，替换注里的股价日期。"""
        alias = {"营业收入": "营业收入（百万元）", "归母净利润": "归母净利润（百万元）", "EPS": "EPS最新摊薄（元/股）",
                 "ROE": "净资产收益率（%）", "PE": "P/E（倍）", "PB": "P/B（倍）"}
        d = {alias.get(k, k): v for k, v in data.items() if k not in ("营收增速", "净利润增速")}
        growth = [data.get("营收增速"), data.get("净利润增速")]
        try:
            tbl = self._find_table(["财务指标", "P/E（倍）"])
        except KeyError:
            self.warnings.append("模板无封面「财务指标」表，set_fin_indicators 跳过"); return self
        rows = self._tbl_rows(tbl)
        for j, y in enumerate(years[:5]):
            self._set_tc(rows[0][j + 1], y)
        gi = 0
        for tcs in rows[1:]:
            label = self._tc_text(tcs[0])
            vals = d.get(label)
            if label.startswith("增长率") and vals is None:
                vals = growth[gi] if gi < 2 else None
                gi += 1
            if vals is None:
                continue
            for j, v in enumerate(list(vals)[:5]):
                self._set_tc(tcs[j + 1], self._fmt_fin(label, v))
        if price_note:
            self._set_price_note(price_note)
        fitted, still = fit_table_numbers(tbl)
        if fitted:
            self.warnings.append(f"「封面财务指标」数字超列宽，整表字号缩到 {fitted}pt 保证不换行" + ("（仍有格放不下，考虑改单位为亿元或去掉小数）" if still else ""))

        return self

    def set_fin_statements(self, years, balance=None, income=None, cashflow=None, ratios=None, price_note=None):
        """附录「财务报表和主要财务比率」（合规必填，四张表一次填完）。years 同上；
        balance / income / cashflow / ratios 各为 {行标签: [5 个值]}，行标签须与模板行名一致（如 "营业收入"、"归属母公司净利润"、
        "经营活动现金流"、"毛利率(%)"、"P/E"）。没给的行留空。同名行（净利润、财务费用、短期借款、长期借款、长期投资）按所在报表分别填。"""
        try:
            tbl = self._find_table(["财务报表和主要财务比率", "资产负债表（百万元）", "现金流量表（百万元）"])
        except KeyError:
            self.warnings.append("模板无「财务报表和主要财务比率」表，set_fin_statements 跳过"); return 0
        rows = self._tbl_rows(tbl)
        # 左块 col0-5：资产负债表 → 现金流量表；右块 col7-12：利润表 → 主要财务比率
        sections = {"资产负债表": balance or {}, "现金流量表": cashflow or {}, "利润表": income or {}, "主要财务比率": ratios or {}}
        cur = {0: None, 7: None}
        filled = 0
        for tcs in rows:
            for base in (0, 7):
                if len(tcs) <= base:
                    continue
                label = self._tc_text(tcs[base])
                for name in sections:
                    if label.startswith(name):
                        cur[base] = name
                if label == "会计年度":
                    for j, y in enumerate(years[:5]):
                        if base + 1 + j < len(tcs):
                            self._set_tc(tcs[base + 1 + j], y)
                    continue
                sec = cur[base]
                if not sec or not label:
                    continue
                vals = sections[sec].get(label)
                if vals is None:
                    continue
                for j, v in enumerate(list(vals)[:5]):
                    if base + 1 + j < len(tcs):
                        self._set_tc(tcs[base + 1 + j], self._fmt_fin(label, v))
                filled += 1
        if price_note:
            self._set_price_note(price_note)
        fitted, still = fit_table_numbers(tbl)
        if fitted:
            self.warnings.append(f"「财务报表和主要财务比率」数字超列宽，整表字号缩到 {fitted}pt 保证不换行" + ("（仍有格放不下，考虑改单位为亿元或去掉小数）" if still else ""))

        return filled

    def _set_price_note(self, date_text):
        """把“注：股价为xxxx年xx月xx日收盘价”里的日期换成 date_text（无论占位符是否已被 fill_date 改过）。"""
        import re as _re
        pat = _re.compile(r"(xxxx年xx月xx日|\d{4}年\d{1,2}月\d{1,2}日)")
        for p in self.body.iter(f"{W}p"):
            ts = list(p.iter(f"{W}t"))
            full = "".join(t.text or "" for t in ts)
            if "股价为" in full and pat.search(full):
                ts[0].text = pat.sub(date_text, full)
                for t in ts[1:]:
                    t.text = ""

    def fin_check(self):
        """交付前自查：封面财务指标表与附录三大报表是否仍有空格；返回 (封面空格数, 附录空格数)。"""
        def empties(tbl, skip_first_col=True):
            n = 0
            for tcs in self._tbl_rows(tbl):
                for i, tc in enumerate(tcs):
                    if i == 0 and skip_first_col:
                        continue
                    if not self._tc_text(tc) and self._tc_text(tcs[0]) and i <= 5:
                        n += 1
            return n
        cover = empties(self._find_table(["财务指标", "P/E（倍）"]))
        app_tbl = self._find_table(["财务报表和主要财务比率", "资产负债表（百万元）"])
        app = 0
        for tcs in self._tbl_rows(app_tbl):
            for base in (0, 7):
                if len(tcs) > base + 5 and self._tc_text(tcs[base]) and self._tc_text(tcs[base]) not in ("会计年度",) \
                        and not any(self._tc_text(tcs[base]).startswith(k) for k in ("资产负债表", "利润表", "现金流量表", "主要财务比率", "成长能力", "获利能力", "偿债能力", "营运能力", "每股指标", "估值比率")):
                    app += sum(1 for j in range(1, 6) if not self._tc_text(tcs[base + j]))
        return cover, app

    def _text_column(self):
        """正文栏（正文那一节）的左缩进与宽度，单位 twips：(相对图表框表格原位置的缩进, 宽度)。
        模板正文节左边距 3232 twips（57mm），图表框表格用 tblInd -2552 伸进左边距变成通栏 186mm；
        与正文同宽 = 页宽 − 左 − 右边距 = 7994 twips（141mm），缩进 0。"""
        best = None
        for sect in self.body.iter(f"{W}sectPr"):
            mar = sect.find(qn("w:pgMar")); sz = sect.find(qn("w:pgSz"))
            if mar is None or sz is None:
                continue
            left = int(mar.get(qn("w:left")) or 0); right = int(mar.get(qn("w:right")) or 0); pw = int(sz.get(qn("w:w")) or 11906)
            if best is None or left > best[0]:
                best = (left, pw - left - right)
        return (0, best[1]) if best else (0, 7994)

    def figure(self, title, source=None, image_path=None, note=None, chart=None, width=None, pptx=None):
        """单栏图表框。chart=NativeChart(...) 放原生可编辑图表（默认做法，行业惯例）；image_path 放 PNG（时间轴/结构图等非数据图）。
        width="text"：图表框与正文同宽、同左边（141mm，「半页」格式）；width="full"：通栏 186mm。
        不传时第一张图用 text、其余 full。
        source 只写来源名即可，自动补“，<机构名>”。
        半栏尺寸的图（charts.py size="half"，1080px 宽）不允许单放通栏——会被拉大、和别的图大小不一；请用 figure_pair 成对放，或用 size="full" 重画。
        自绘/测算图请直接传完整串，如 source="资料来源：XX证券研究所绘制"。"""
        if image_path and chart is None:
            try:
                from PIL import Image as _PI
                w, h = _PI.open(image_path).size
                if w < 1500 and w / max(h, 1) < 1.9:
                    raise ValueError(f"{image_path} 是半栏图（{w}x{h}），不能单放通栏：用 figure_pair 成对放，或 charts 里 size='full' 重画")
            except ImportError:
                pass
        if source is None:
            source = "资料来源：" + self.org
        tbl = copy.deepcopy(self.tbl_single)
        n_fig = getattr(self, "_n_figures", 0)
        if width is None:
            width = "text" if n_fig == 0 else "full"
        if width == "text":
            ind, w_tw = self._text_column()
            tblpr = tbl.find(f"{W}tblPr")
            ti = tblpr.find(qn("w:tblInd"))
            if ti is None:
                ti = tblpr.makeelement(qn("w:tblInd"), {}); tblpr.append(ti)
            ti.set(qn("w:w"), str(ind)); ti.set(qn("w:type"), "dxa")
            tw = tblpr.find(qn("w:tblW"))
            if tw is not None:
                tw.set(qn("w:w"), str(w_tw)); tw.set(qn("w:type"), "dxa")
            grid = tbl.find(f"{W}tblGrid")
            if grid is not None:
                for gc in grid.findall(f"{W}gridCol"):
                    gc.set(qn("w:w"), str(w_tw))
            for tc in tbl.iter(f"{W}tc"):
                tcw = tc.find(f"{W}tcPr/{W}tcW")
                if tcw is not None:
                    tcw.set(qn("w:w"), str(w_tw)); tcw.set(qn("w:type"), "dxa")
        self._fill_chart_cell(tbl, title, source, image_path, note, chart=chart)
        self._insert(tbl)
        self.spacer()
        self._n_figures = n_fig + 1
        self.figure_titles = getattr(self, "figure_titles", []) + [title]
        self._register_wp(n_fig + 1, title, source, chart=chart, image=image_path, note=note)
        if pptx and chart is not None:
            from native_chart import chart_to_pptx
            src = source if source.startswith("资料来源") else f"资料来源：{source}，{self.org}"
            chart_to_pptx(chart, pptx, title, src, self.org)
        return n_fig + 1          # 这张图在报告里的编号，底稿 wp.chart(no=...) 直接用

    def figure_pair(self, left, right):
        """双图并排。left/right: (标题, 来源, 图) —— 第三项是 NativeChart（原生可编辑图表）或 PNG 路径。"""
        tbl = copy.deepcopy(self.tbl_pair)
        for which, spec in ((0, left), (2, right)):
            spec = list(spec) + [None] * (3 - len(spec))
            third = spec[2]
            is_chart = third is not None and not isinstance(third, (str, bytes))
            if isinstance(third, str):
                try:
                    from PIL import Image as _PI
                    w, h = _PI.open(third).size
                    if w >= 1500:
                        raise ValueError(f"{third} 是通栏图（{w}px 宽），不能放进半栏图表框：超过 6 期的数据图请用 figure 单放，或减少期数后用 size='half' 重画")
                except ImportError:
                    pass
            self._fill_chart_cell(tbl, spec[0], spec[1], None if is_chart else third, which=which, chart=third if is_chart else None)
        n0 = getattr(self, "_n_figures", 0)
        self._n_figures = n0 + 2
        self.figure_titles = getattr(self, "figure_titles", []) + [left[0], right[0]]
        for k, spec in ((1, left), (2, right)):
            spec = list(spec) + [None] * (3 - len(spec))
            third = spec[2]
            is_chart = third is not None and not isinstance(third, (str, bytes))
            self._register_wp(n0 + k, spec[0], spec[1], chart=third if is_chart else None,
                              image=third if isinstance(third, str) else None)
        self._insert(tbl)
        self.spacer()
        return (n0 + 1, n0 + 2)    # 左、右两张图在报告里的编号

    def data_table(self, title, headers, rows, source=None, note=None,
                   bold_first_col=False):
        """数据表：标题行 + 表头 + 数据行 + 来源行，复用模板表格样式。"""
        if source is None:
            source = "资料来源：" + self.org
        if self.tbl_data is None:
            # 用户模板没有数据表样例：标题段 + 简版表格 + 来源段
            from docx.shared import Pt as _Pt
            self._insert(self._new_para(STYLE_BODY, lead=title))
            t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
            try:
                t.style = self.doc.styles["Table Grid"]
            except KeyError:
                pass
            for j, h in enumerate(headers):
                cell = t.cell(0, j); cell.text = str(h)
                for para in cell.paragraphs:
                    for run in para.runs:
                        run.font.bold = True; run.font.size = _Pt(8); _fix_fonts(run._element.get_or_add_rPr())
            for i, row in enumerate(rows, 1):
                for j, v in enumerate(row):
                    cell = t.cell(i, j); cell.text = str(v)
                    for para in cell.paragraphs:
                        for run in para.runs:
                            run.font.size = _Pt(8); _fix_fonts(run._element.get_or_add_rPr())
                            if bold_first_col and j == 0:
                                run.font.bold = True
            el = t._tbl; el.getparent().remove(el); self._insert(el)
            src = source if source.startswith("资料来源") else f"资料来源：{source}，{self.org}"
            if note:
                src += f"。注：{note}"
            self._insert(self._new_para(STYLE_BODY, src))
            return
        tbl = copy.deepcopy(self.tbl_data)
        trs = tbl.findall(f"{W}tr")
        title_tr, head_tr, data_tr, src_tr = trs[0], trs[1], trs[2], trs[-1]
        for tr in trs:
            if tr not in (title_tr, head_tr, data_tr, src_tr):
                tbl.remove(tr)
        ncols = len(headers)
        # 重建列网格并均分列宽，避免列数变化后版式错乱
        grid = tbl.find(f"{W}tblGrid")
        if grid is not None:
            cols = grid.findall(f"{W}gridCol")
            total = sum(int(c.get(qn("w:w")) or 0) for c in cols) or 9800
            for c in cols:
                grid.remove(c)
            wid = total // ncols
            for _ in range(ncols):
                gc = grid.makeelement(qn("w:gridCol"), {qn("w:w"): str(wid)})
                grid.append(gc)
            self._cell_w = wid
        else:
            self._cell_w = None

        def fit_row(tr, texts, bold_row=False):
            tcs = tr.findall(f"{W}tc")
            while len(tcs) > ncols:
                tr.remove(tcs.pop())
            while len(tcs) < ncols:
                tc = copy.deepcopy(tcs[-1])
                tr.append(tc)
                tcs.append(tc)
            for i, (tc, txt) in enumerate(zip(tcs, texts)):
                if self._cell_w:
                    tcpr = tc.find(f"{W}tcPr")
                    if tcpr is not None:
                        tcw = tcpr.find(qn("w:tcW"))
                        if tcw is not None:
                            tcw.set(qn("w:w"), str(self._cell_w))
                p = tc.find(f"{W}p")
                rpr = _proto_rpr(p)
                _clear_para(p)
                bold = bold_row or (bold_first_col and i == 0)
                p.append(_mk_run(rpr, str(txt), bold=bold or None))

        # 标题行/来源行是跨列合并单元格，只填文本
        for p in title_tr.iter(f"{W}p"):
            rpr = _proto_rpr(p)
            _clear_para(p)
            p.append(_mk_run(rpr, title))
            break
        # 调整 gridSpan 以匹配列数
        for tr in (title_tr, src_tr):
            tcs = tr.findall(f"{W}tc")
            if len(tcs) == 1:
                tcpr = tcs[0].find(f"{W}tcPr")
                if tcpr is not None:
                    gs = tcpr.find(qn("w:gridSpan"))
                    if gs is not None:
                        gs.set(qn("w:val"), str(ncols))
            else:
                fit_row(tr, [""] * ncols)
        fit_row(head_tr, headers, bold_row=True)
        data_proto = copy.deepcopy(data_tr)
        fit_row(data_tr, rows[0] if rows else [""] * ncols)
        anchor = data_tr
        for row in rows[1:]:
            tr = copy.deepcopy(data_proto)
            fit_row(tr, row)
            anchor.addnext(tr)
            anchor = tr
        src = source if source.startswith("资料来源") else \
            f"资料来源：{source}，{self.org}"
        if note:
            src += f"。注：{note}"
        src_tcs = src_tr.findall(f"{W}tc")
        for extra in src_tcs[1:]:
            src_tr.remove(extra)
        tcpr = src_tcs[0].find(f"{W}tcPr")
        if tcpr is not None:
            gs = tcpr.find(qn("w:gridSpan"))
            if gs is None:
                gs = tcpr.makeelement(qn("w:gridSpan"), {})
                tcpr.append(gs)
            gs.set(qn("w:val"), str(ncols))
        for p in src_tcs[0].iter(f"{W}p"):
            rpr = _proto_rpr(p)
            _clear_para(p)
            p.append(_mk_run(rpr, src))
            break
        n0 = getattr(self, "_n_figures", 0); self._n_figures = n0 + 1
        self.figure_titles = getattr(self, "figure_titles", []) + [title]
        self._register_wp(n0 + 1, title, source, table=(list(headers), [list(r) for r in rows]), note=note)
        self._insert(tbl)
        self.spacer()
        return n0 + 1          # 数据表也占图表编号

    # ---------- 风险提示 ----------
    def set_risks(self, risks):
        """risks: [(风险名, 1-3 句传导机制展开), ...]。空正文是合规硬伤，必填。
        只认“风险提示”一级标题之后 body 顶层的域，避免误中封面摘要里的占位。"""
        target = None
        node = self._risk_h1.getnext()
        while node is not None:
            if node.tag == f"{W}sdt" and "风险提示" in _text(node):
                target = node
                break
            if node.tag == f"{W}p" and self._sid2name.get(
                    (node.find(f"{W}pPr/{W}pStyle").get(qn("w:val"))
                     if node.find(f"{W}pPr/{W}pStyle") is not None else ""), "") == STYLE_H1:
                break
            node = node.getnext()
        if target is not None:
            sdtpr = target.find(f"{W}sdtPr")
            if sdtpr is not None:
                for plc in sdtpr.findall(qn("w:showingPlcHdr")):
                    sdtpr.remove(plc)
        content = target.find(f"{W}sdtContent") if target is not None else None
        if content is None:
            # 域缺失：退化为在风险提示标题后直接插段落
            anchor = self._risk_h1
            for name, body in risks:
                p = self._new_para(STYLE_BODY, body, lead=f"{name}：")
                anchor.addnext(p)
                anchor = p
            return
        # 占位段落可能藏在 sdtContent 内的表格单元格里：定位第一个段落所在容器
        first_p = None
        for p in content.iter(f"{W}p"):
            if _text(p).strip():
                first_p = p
                break
        if first_p is None:
            first_p = next(content.iter(f"{W}p"), None)
        container = first_p.getparent() if first_p is not None else content
        proto = copy.deepcopy(first_p) if first_p is not None \
            else copy.deepcopy(self.proto[STYLE_BODY])
        rpr = _proto_rpr(proto)
        _clear_para(proto)
        pos = list(container).index(first_p) if first_p is not None else len(list(container))
        for p in container.findall(f"{W}p"):
            container.remove(p)
        for name, body in risks:
            p = copy.deepcopy(proto)
            p.append(_mk_run(rpr, f"{name}：", bold=True))
            p.append(_mk_run(rpr, body, bold=False))
            container.insert(pos, p)
            pos += 1

    # ---------- 封面「股价走势」 ----------
    def _cover_price_rows(self):
        """返回封面表里「股价走势」标签行与其下含 Indicator_Chart 内容控件的行；找不到返回 (None, None)。"""
        for tbl in self.body.iter(f"{W}tbl"):
            trs = tbl.findall(f"{W}tr")
            for i, tr in enumerate(trs):
                if self._tc_text(tr).strip() == "股价走势" and i + 1 < len(trs):
                    nxt = trs[i + 1]
                    if any(t.get(qn("w:val")) == "Indicator_Chart" for t in nxt.iter(f"{W}tag")) or nxt.find(f".//{W}drawing") is not None:
                        return tr, nxt
        return None, None

    def set_price_chart(self, dates, company, index=None, names=None, relative=True):
        """封面「股价走势」换成本公司的股价：dates 为 'YYYY-MM-DD' 列表，company / index 为同长度收盘价（或点位）。
        names=("XX公司", "所在市场基准指数")，默认用公司名占位与「沪深300」。relative=True 画相对首日涨跌幅（研报惯例）。
        没有股价数据就不要调用本方法，save() 会自动把「股价走势」块整个删掉。"""
        from native_chart import PriceChart, RT_PACKAGE
        label_tr, chart_tr = self._cover_price_rows()
        if chart_tr is None:
            self.warnings.append("模板封面没有「股价走势」块，股价图未放"); return self
        cel = chart_tr.find(f".//{W}drawing")
        if cel is None:
            self.warnings.append("「股价走势」块里没有图表对象，股价图未放"); return self
        ch = cel.find(".//{http://schemas.openxmlformats.org/drawingml/2006/chart}chart")
        rid = ch.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        chart_part = self.doc.part.rels[rid].target_part
        xlsx_rel = next((r for r in chart_part.rels.values() if r.reltype == RT_PACKAGE), None)
        nm = list(names) if names else ([self._company_name or "本公司"] + (["沪深300"] if index is not None else []))
        series = {nm[0]: list(company)}
        if index is not None:
            series[nm[1] if len(nm) > 1 else "沪深300"] = list(index)
        pc = PriceChart(dates, series, relative=relative)
        if xlsx_rel is None:
            from docx.opc.part import Part
            from native_chart import CT_XLSX
            xp = Part(self.doc.part.package.next_partname("/word/embeddings/Microsoft_Excel_Worksheet%d.xlsx"), CT_XLSX, pc.workbook_bytes(), self.doc.part.package)
            xrid = chart_part.relate_to(xp, RT_PACKAGE)
        else:
            xlsx_rel.target_part._blob = pc.workbook_bytes(); xrid = xlsx_rel.rId
        chart_part._blob = pc.chart_xml(xrid)
        self._price_done = True
        return self

    def remove_price_chart(self):
        """没有股价数据：把封面「股价走势」标签行和图表行整块删掉（不能留模板样例的别家股价）。"""
        label_tr, chart_tr = self._cover_price_rows()
        for tr in (label_tr, chart_tr):
            if tr is not None:
                tr.getparent().remove(tr)
        self._price_done = True
        return self

    def save(self, path):
        if not getattr(self, "_price_done", False):
            label_tr, chart_tr = self._cover_price_rows()
            if chart_tr is not None:
                self.remove_price_chart()
                self.warnings.append("未提供股价数据，封面「股价走势」块已删除（有数据请调用 set_price_chart）")
        self.doc.save(path)
        return path
