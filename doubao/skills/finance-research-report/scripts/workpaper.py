# -*- coding: utf-8 -*-
"""
研报工作底稿（Excel）生成库。版式沿用"研究底稿"样式（微软雅黑、红底白字表头、细线、冻结首行、
截图嵌在行内、URL 可点击），内容覆盖券商工作底稿制度的六条要求：

(一) 未加工的公告/官网/网站资料：截图 + 写明具体公告名称或网站名称；网站的要记 URL；
(二) 研报里每张数据图：底稿里保留原始数据、写明来源；数据库取数要体现公式链接或截图取数路径；
(三) 自行测算/推导得出的图表或结论：保留原始数据 + 详细测算过程（Excel 公式活的，不贴死数）；
(四) 其他重要信息给证明资料；同环比/CAGR 等自算数据在底稿保留计算过程；
(五) 按研报使用顺序列示，标注对应图表序号或报告页码（目录 sheet，可点击跳转）；
(六) 引用已外发报告要截图并写明报告名称与外发时间。

产出 sheet：说明 / 目录 / 事实底稿 / 图表1..N / 文字1..N / 假设。
图表/文字 sheet 用左右对照版式：左栏是报告里实际用的图、数据、原文和测算，中间一根红色竖线，
右栏是原始来源、取数路径、输入项与来源截图，左右逐项对照即可 cross check。

用法：
    import sys; sys.path.insert(0, "<skill>/scripts")
    from workpaper import WorkPaper
    wp = WorkPaper("XX公司（000000.SZ）首次覆盖公司深度报告", cutoff="2025-10-15",
                   reports="2024年年度报告、2025年一季报、2025年中报", horizon="2025E–2027E；DCF+可比公司")
    wp.fact("F001", chapter="2.2", desc="2025年9月主要原料均价3.03元/公斤，同比-3.5%",
            value="3.03元/公斤；同比-3.5%", period="2025年9月", source_type="网站",
            source="行业主管机构《XX价格监测》", url="https://...", screenshot="shots/F001.png")
    wp.chart(1, "营业总收入及增速", chapter="1.3 / P8", x=["2021","2022","2023","2024"],
             series={"营业总收入（亿元）": [314, 395, 401, 418]}, derived=["yoy", "cagr"],
             source_type="公告", source="XX公司2021–2024年年度报告（合并利润表）", url="https://...",
             path_note="Wind：F9 → 财务数据 → 利润表；公式 =w.wss(...)", facts=["F220", "F221"],
             screenshot="shots/chart1.png", image="charts/rev.png")
    wp.calc(1, "下游需求测算", chapter="3.1 / P12",
            text="按每单位下游装机对应1万吨材料测算，2024-2025年下游撬动近百万吨需求。",
            inputs=[("2024E下游新增装机（GW）", 80, "行业协会预测75-85GW取中值，F105"),
                    ("材料单位用量（万吨/GW）", 1, "行业经验值，F106")],
            steps=[("下游材料需求（万吨）", "={2024E下游新增装机（GW）}*{材料单位用量（万吨/GW）}", "装机×单耗")],
            source_type="网站", source="行业资讯网站", url="https://...", screenshot="shots/calc1.png")
    wp.assumption("A001", "A 业务收入增速 2025E/2026E/2027E", "1.0%/2.5%/3.0%", "……", "F001,F310")
    wp.save("XX公司-研究底稿-20251015.xlsx")

说明：
- 公式用 {名称} 引用同一 sheet 里 inputs/steps 的"名称"，保存时替换为单元格地址，Excel 里是活公式；
- derived 支持 "yoy"（逐年同比）、"cagr"（首尾复合增速）、"share:<系列名>"（占某系列比例）、
  或自定义 ("行名", "=公式模板")，模板里 {r:系列名} 代表该系列所在行号，{c} 代表当前列字母，{c-1} 上一列；
- 截图、图片路径不存在时不报错，留一行"待补截图"提示（交付前自查会列出来）。
"""
import os
import re
import datetime as _dt

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RED = "BC131B"
FONT = "微软雅黑"
LINK = "0563C1"
GRID = "BFBFBF"
STRIPE = "F7F7F7"

_thin = Side(style="thin", color=GRID)
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
HEAD_FILL = PatternFill("solid", fgColor=RED)
STRIPE_FILL = PatternFill("solid", fgColor=STRIPE)
SECTION_FILL = PatternFill("solid", fgColor="FBE4D5")

GUIDE = [
    "(一) 未经加工的直接通过上市公司公告、公司官网或者其他网站等途径获取的资料信息，需截图保存相关内容并注明具体的公告名称或网站名称。",
    "    1.1 其中来源于网站的，需记录网站名称、注明相应网页超链接地址，截图保存相关内容时需包含网址或者网站名称。",
    "    1.2 来源公司公告的，应具体写明公告名称，不应仅简单表述为来自公告。",
    "(二) 对于研报中特定图片（柱形图、折线图、饼状图等），研究员需在工作底稿中保留原始数据，并写明数据来源。使用行业数据库数据（Wind、同花顺、Mysteel、卓创资讯、百川盈孚等）公式导出或直接下载的数据，应在底稿中体现公式链接或截图说明下载/数据获取路径。",
    "    2.1 直接在底稿中体现公式链接；",
    "    2.2 无法体现公式链接的，截图说明数据获取路径（截图须含使用的最新一期数据）。",
    "(三) 对于研究员根据一定方法得出的图表或者研究结论且研报中未详细说明测算、推导过程的，应在工作底稿中保留原始数据以及详细的测算、推导过程。",
    "(四) 其他在研报中使用的重要信息、依据等也应在工作底稿中给出证明资料。报告正文中同环比、复合增长率等自行计算的数据选取正确的时间区间进行计算，在底稿里保留计算过程。",
    "(五) 上述纳入研报工作底稿的资料，应按信息资料在研报中的使用顺序依次列示在工作底稿中，并标注出对应的图表序号或对应的报告页码。",
    "(六) 已审核外发的研究报告可以作为引用依据放入底稿，但应截图提供原始报告内容情况，并在底稿中写明外发报告的具体名称和外发时间。",
]
BANNED = [
    "(一) 百度百科、维基百科、个人公众号等非权威信息",
    "(二) 知情人士透露、业内人士获悉等无权威来源的信息",
    "(三) 未经证实的市场传闻",
    "(四) 上市公司内幕信息、未公开重大信息，商业机密，军事机密，国家机密",
    "(五) 距离时间过久的行业预测数据",
]
CLASSES = [
    ("事实（fact）", "已发生、可被外部来源核验，用确定语气；对应报告中所有可查证的数字、人名、时间点。编号 F001 起，按片区分段（见编号区间）。"),
    ("假设（assumption）", "对未来参数的设定（增速、毛利率、WACC、永续增长率 g 等），必须写明依据；编号 A001 起（见「假设」sheet）。"),
    ("判断（judgment）", "分析观点，一律用“我们认为/预计/有望”表述，与事实严格分离；正文写作阶段产出，不占用底稿编号。"),
]
METHODS = [
    ("公告/财报类", "从巨潮资讯网、交易所或公司 IR 下载 PDF 原件，把含数据的页面渲染成图片；截图保留表头/表名、口径与页码；底稿写明具体公告名称。"),
    ("网页类", "统计局、部委、行业协会等：打开真实页面、加载完成后截图，截图含网址或网站名称；URL 为取证时真实地址。"),
    ("数据库类", "Wind/同花顺/Mysteel 等：底稿保留取数公式（如 =w.wss(...)）或截图取数路径，截图须含最新一期数据。"),
    ("行情/估值类", "取数后再对公开数据页截图复核，两类证据均留存。"),
    ("外发报告类", "截图原始报告内容，写明报告名称与外发时间。"),
]
SOURCE_TYPES = ("公告", "网站", "数据库", "外发报告", "其他")


def _font(size=10, bold=False, color=None, underline=None):
    return Font(name=FONT, size=size, bold=bold, color=color, underline=underline)


def _cell(ws, row, col, value=None, *, bold=False, size=10, color=None, fill=None, align="left", wrap=True,
          border=True, link=None, number_format=None):
    c = ws.cell(row=row, column=col, value=value)
    c.font = _font(size, bold, color)
    c.alignment = Alignment(horizontal=align, vertical="top" if align != "center" else "center", wrap_text=wrap)
    if fill is not None:
        c.fill = fill
    if border:
        c.border = BORDER
    if link:
        c.hyperlink = link
        c.font = _font(size, bold, LINK, "single")
    if number_format:
        c.number_format = number_format
    return c


def _header(ws, row, titles, widths=None):
    for i, t in enumerate(titles, 1):
        _cell(ws, row, i, t, bold=True, size=11, color="FFFFFF", fill=HEAD_FILL, align="center")
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def _title(ws, text, back_link=True):
    _cell(ws, 1, 1, text, bold=True, size=14, color=RED, border=False)
    if back_link:
        c = _cell(ws, 1, 8, "← 返回目录", border=False, link="#'目录'!A1", align="right")
        c.font = _font(9, False, LINK, "single")


def _col(i):
    return get_column_letter(i)


class _Fact:
    __slots__ = ("id", "chapter", "desc", "value", "period", "source_type", "source", "url", "screenshot", "note")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))


class WorkPaper:
    def __init__(self, title, cutoff=None, reports=None, horizon=None, org="XX证券研究所", author=None,
                 ranges=None, template=None):
        """title: 报告名；cutoff: 数据截止日；reports: 可用定期报告；horizon: 预测区间与估值方法；
        ranges: 编号区间说明 [(片名, "F001–F199：……"), ...]（可空）。"""
        self.title = title
        self.cutoff = cutoff or _dt.date.today().isoformat()
        self.reports = reports
        self.horizon = horizon
        self.org = org
        self.author = author
        self.ranges = ranges or []
        self.meta_extra = []
        self.facts = []
        self.items = []          # 目录顺序：("chart"/"calc", no, dict)
        self._report = None      # DeepReport.bind_workpaper(wp) 后指向报告：图表编号以报告为准
        self._native_pending = []  # (sheet 名, NativeChart, cat_range, name_cells, val_ranges)：save 后把 Excel 图表换成报告同一份图表 XML
        self.assumptions = []
        self.missing = []        # 待补截图/图片
        self.special = []        # 特殊留痕
        self.template = template  # 用户自带的底稿 xlsx：保留它所有 sheet，同名 sheet 清空重填，其余按标准追加

    # ---------- 登记 ----------
    def meta(self, key, text):
        """说明页追加一行键值（如 可比公司口径、汇率口径）。"""
        self.meta_extra.append((key, text))

    def note(self, text):
        """特殊留痕：如某公告晚于研究时点被禁用的说明。"""
        self.special.append(text)

    def fact(self, fid, chapter, desc, value=None, period=None, source_type="公告", source=None, url=None,
             screenshot=None, note=None):
        """登记一条事实。source 写具体公告名称或网站名称（制度要求），source_type ∈ 公告/网站/数据库/外发报告/其他。"""
        if source_type not in SOURCE_TYPES:
            raise ValueError(f"source_type 必须是 {SOURCE_TYPES}")
        if source_type == "网站" and not url:
            self.missing.append(f"{fid}: 网站来源缺 URL")
        if screenshot and not os.path.exists(screenshot):
            self.missing.append(f"{fid}: 截图文件不存在 {screenshot}")
        self.facts.append(_Fact(id=fid, chapter=chapter, desc=desc, value=value, period=period,
                                source_type=source_type, source=source, url=url, screenshot=screenshot, note=note))

    # ---------- 与报告联动：编号以报告为准 ----------
    @staticmethod
    def _norm_title(t):
        import re as _re
        return _re.sub(r"[（(].*?[)）]|[\s：:，,、/%％]|单位.*$", "", str(t or ""))

    def _same_title(self, a, b):
        a, b = self._norm_title(a), self._norm_title(b)
        return bool(a and b and (a[:6] in b or b[:6] in a or len(set(a) & set(b)) >= max(4, min(len(a), len(b)) * 0.5)))

    def _find(self, kind, no):
        for i, (k, n, d) in enumerate(self.items):
            if k == kind and n == no:
                return i
        return -1

    @staticmethod
    def _split_source(source, org=None):
        """把报告图表框的来源行「资料来源：公司公告，XX证券研究所」拆成底稿的 (来源类型, 来源名)。"""
        src = str(source or "").strip()
        src = src.replace("资料来源：", "").replace("资料来源:", "")
        if org:
            src = src.replace("，" + org, "").replace("," + org, "").replace(org, "")
        src = src.strip("，, ")
        if not src:
            return "其他", None
        low = src.lower()
        if any(k in low for k in ("wind", "bloomberg", "ifind", "choice", "ceic", "fred", "数据库")):
            st = "数据库"
        elif "http" in low:
            st = "网站"
        elif any(k in src for k in ("公告", "年报", "季报", "中报", "招股", "财报", "业绩")):
            st = "公告"
        elif any(k in src for k in ("研究所", "测算", "整理", "绘制")):
            st = "其他"
        else:
            st = "网站"
        return st, src

    def _from_report(self, no, title, chapter="", source=None, chart=None, image=None, table=None, note=None, org=None):
        """由 DeepReport 在放图 / 放数据表时调用：报告第 no 个图表框自动在底稿占「图表no」。
        chart 是 NativeChart（取 x / series / kind / pct），image 是 PNG 路径（示意图），table 是 (headers, rows)。
        返回不一致的提示字符串（没有问题返回 None）。"""
        st, src = self._split_source(source, org)
        d = dict(title=title, chapter=chapter or "", x=[], series={}, derived=[], source_type=st, source=src, url=None,
                 path_note=None, facts=[], screenshot=None, image=None, note=note, number_format=None,
                 kind="bar_line", pct=False, from_report=True, supplemented=False)
        if chart is not None:
            d["x"] = [str(v) for v in chart.x]
            d["series"] = {k: list(v) for k, v in chart.series.items()}
            d["line_series"] = {str(k): list(v) for k, v in dict(getattr(chart, "line_series", None) or {}).items()}
            d["native"] = chart                      # 底稿里的可编辑图表直接用这份图表定义（与 Word 同一份 XML）
            d["kind"] = getattr(chart, "kind", "bar_line")
            d["pct"] = bool(getattr(chart, "pct", False))
            d["number_format"] = getattr(chart, "number_format", None)
            d["derived"] = ["yoy"] if (d["kind"] == "bar_line" and not d["pct"] and not d["line_series"]) else []
        elif table is not None:
            headers, rows = table
            d["kind"] = "table"
            d["x"] = [str(h) for h in headers[1:]]
            d["series"] = {str(r[0]): list(r[1:]) for r in rows if r}
        elif image:
            d["kind"] = "image"; d["image"] = image
        i = self._find("chart", no)
        if i < 0:
            self.items.append(("chart", no, d))
            return None
        # 模型先登记、报告后放图：以报告为准核对标题，补齐成图数据
        old = self.items[i][2]
        msg = None
        if not self._same_title(old["title"], title):
            msg = f"图表{no}: 底稿登记的标题「{old['title']}」与报告第 {no} 个图表框「{title}」对不上，编号以报告为准，请改 wp.chart 的编号"
            self.missing.append(msg)
        if old.get("series") and d["series"] and (old["x"] != d["x"] or old["series"] != d["series"]):
            m2 = f"图表{no}: 底稿手填的数据与报告成图数据不一致，底稿已改用报告数据；核对后删掉手填的 x / series"
            self.missing.append(m2); msg = (msg + "；" if msg else "") + m2
        for k in ("x", "series", "line_series", "native", "kind", "pct", "number_format", "derived"):
            if d.get(k) or k in ("pct",):
                if k == "derived" and old.get("derived"):
                    continue
                old[k] = d[k]
        old["title"] = title
        old["chapter"] = old.get("chapter") or d["chapter"]
        old["source"] = old.get("source") or d["source"]
        if not old.get("source_type") or old.get("source_type") == "公告" and d["source_type"] != "公告" and not old.get("url"):
            old["source_type"] = old.get("source_type") or d["source_type"]
        old["image"] = old.get("image") or d["image"]
        old["from_report"] = True
        return msg

    def chart(self, no=None, title=None, chapter=None, x=None, series=None, derived=None, source_type=None, source=None, url=None,
              path_note=None, facts=(), screenshot=None, image=None, note=None, number_format=None, kind=None, pct=None):
        """登记（或补充）研报里的一张数据图：原始数据 + 派生公式 + 来源 + 取数路径 + 截图。
        **编号以报告为准**：报告 r 已 bind_workpaper(wp) 时，r.figure / figure_pair / data_table 每放一张图就自动在底稿占同号
        sheet，并带入标题、章节、成图数据；这里只需 wp.chart(N, source=…, url=…, facts=…, screenshot=…) 补右栏参考资料，
        x / series / title 可以不传。编号省略时按 title 到报告里找；报告里没有第 N 个图表框会直接报错。
        没绑报告时按老用法完整传 no / title / chapter / x / series。
        底稿里会按 kind 画一张**可编辑的 Excel 图表**，数据直接引用左栏的数据表格（改数即变）：
        kind = bar_line（柱 + 派生 YOY 折线走右轴，默认）/ bar / line / stack / hbar / pie；pct=True 表示 series 是比例（0–1）。
        source / url 不填时，从 facts 里第一条事实的来源与 URL 带入，保证参考资料与事实底稿一致。"""
        rep = self._report
        titles = list(getattr(rep, "figure_titles", [])) if rep is not None else []
        if no is None:
            if rep is None or not title:
                raise ValueError("wp.chart 需要编号 no；或先 r.bind_workpaper(wp) 再按 title 自动找编号")
            hits = [i + 1 for i, t in enumerate(titles) if self._same_title(t, title)]
            if len(hits) != 1:
                raise ValueError(f"按标题「{title}」在报告里找到 {len(hits)} 个图表框，请直接传 no（r.figure 的返回值）")
            no = hits[0]
        if rep is not None and titles:
            if no > len(titles) or no < 1:
                raise ValueError(f"报告里没有第 {no} 个图表框（共 {len(titles)} 个）：编号以报告为准，用 r.figure() 的返回值")
            if title and not self._same_title(titles[no - 1], title):
                raise ValueError(f"图表{no} 在报告里是「{titles[no - 1]}」，不是「{title}」：编号对不上，用 r.figure() 的返回值")
        facts = list(facts)
        i = self._find("chart", no)
        if i >= 0 and self.items[i][2].get("from_report"):
            d = self.items[i][2]
            if x is not None and series is not None and d.get("series") and ([str(v) for v in x] != d["x"] or dict(series) != d["series"]):
                self.missing.append(f"图表{no}: 底稿手填的数据与报告成图数据不一致，底稿已用报告数据；核对后删掉手填的 x / series")
            elif series is not None and not d.get("series"):
                d["x"] = [str(v) for v in (x or [])]; d["series"] = dict(series)
                if kind: d["kind"] = kind
            if derived is not None: d["derived"] = list(derived)
            if pct is not None: d["pct"] = pct
            if number_format is not None: d["number_format"] = number_format
            if kind and not d.get("series"): d["kind"] = kind
            if chapter: d["chapter"] = chapter
            if note: d["note"] = note
            if image: d["image"] = image
            if source_type: d["source_type"] = source_type
            if source: d["source"] = source
            if url: d["url"] = url
            if path_note: d["path_note"] = path_note
            if screenshot: d["screenshot"] = screenshot
            if facts: d["facts"] = facts
            if (not source or not url) and facts:
                f0 = next((f for f in self.facts if f.id == facts[0]), None)
                if f0 is not None:
                    d["source"] = d.get("source") if source else (f0.source or d.get("source"))
                    d["url"] = d.get("url") or f0.url
                    if not source_type and f0.source_type:
                        d["source_type"] = f0.source_type
            d["supplemented"] = True
            for f in (screenshot, image):
                if f and not os.path.exists(f):
                    self.missing.append(f"图表{no}: 文件不存在 {f}")
            return no
        if i >= 0:
            self.missing.append(f"图表{no}: 重复登记（同一编号登记了两次），后一次覆盖前一次")
            self.items.pop(i)
        if x is None or series is None or not title or chapter is None:
            raise ValueError(f"图表{no}: 没绑报告时 wp.chart 需要完整传 title / chapter / x / series")
        derived = ("yoy",) if derived is None else derived
        source_type = source_type or "公告"; kind = kind or "bar_line"; pct = bool(pct)
        try:
            _mx = max(abs(v) for vs in series.values() for v in vs if v is not None)
            if not pct and _mx >= 100000:
                self.missing.append(f"图表{no}: 数据最大值 {_mx:,.0f}，大数请换成亿（正文、图、底稿一致），不要用百万堆零")
        except Exception:
            pass
        if (source is None or url is None) and facts:
            f0 = next((f for f in self.facts if f.id == facts[0]), None)
            if f0 is not None:
                source = source or f0.source
                url = url or f0.url
                if source_type == "公告" and f0.source_type:
                    source_type = f0.source_type
        self.items.append(("chart", no, dict(title=title, chapter=chapter, x=[str(v) for v in x],
                                             series=dict(series), derived=list(derived or []),
                                             source_type=source_type, source=source, url=url,
                                             path_note=path_note, facts=facts, screenshot=screenshot,
                                             image=image, note=note, number_format=number_format, kind=kind, pct=pct,
                                             supplemented=True)))
        for f in (screenshot, image):
            if f and not os.path.exists(f):
                self.missing.append(f"图表{no}: 文件不存在 {f}")
        return no

    def calc(self, no=None, title=None, chapter=None, text=None, inputs=(), steps=(), source_type="公告", source=None, url=None,
             facts=(), screenshot=None, note=None):
        """登记一段自行测算/推导：报告原文 + 输入项（带来源）+ 分步公式（活公式）。
        inputs: [(名称, 值, 来源/F编号)]；steps: [(名称, "={名称A}*{名称B}", 说明)]。
        「文字N」按登记顺序编号，no 不传就自动取下一个号。"""
        if no is None:
            no = max([n for k, n, _ in self.items if k == "calc"] + [0]) + 1
        elif self._find("calc", no) >= 0:
            self.missing.append(f"文字{no}: 重复登记（同一编号登记了两次），后一次覆盖前一次")
            self.items.pop(self._find("calc", no))
        if not title or chapter is None or text is None:
            raise ValueError(f"文字{no}: wp.calc 需要 title / chapter / text")
        self.items.append(("calc", no, dict(title=title, chapter=chapter, text=text, inputs=list(inputs),
                                            steps=list(steps), source_type=source_type, source=source, url=url,
                                            facts=list(facts), screenshot=screenshot, note=note)))
        if screenshot and not os.path.exists(screenshot):
            self.missing.append(f"文字{no}: 截图文件不存在 {screenshot}")
        return no

    def assumption(self, aid, desc, value, basis, refs=None):
        self.assumptions.append((aid, desc, value, basis, refs or ""))

    # ---------- 输出 ----------
    def _reconcile(self):
        """保存前整理：图表按报告编号、文字按登记编号排序；绑了报告就逐号核对（缺号 / 多号 / 标题不符都写进 missing）。"""
        charts = sorted([it for it in self.items if it[0] == "chart"], key=lambda it: it[1])
        calcs = sorted([it for it in self.items if it[0] == "calc"], key=lambda it: it[1])
        self.items = charts + calcs
        rep = self._report
        if rep is None:
            nos = [n for _, n, _ in charts]
            if nos and nos != list(range(1, len(nos) + 1)):
                self.missing.append(f"图表编号不连续：{nos}；报告第 N 个图表框 = 底稿图表N，建议 r.bind_workpaper(wp) 自动对号")
            return
        titles = list(getattr(rep, "figure_titles", []))
        have = {n: d for _, n, d in charts}
        for no, t in enumerate(titles, 1):
            if no not in have:
                self.items.insert(no - 1, ("chart", no, dict(title=t, chapter="", x=[], series={}, derived=[], source_type="其他",
                                                             source=None, url=None, path_note=None, facts=[], screenshot=None, image=None,
                                                             note=None, number_format=None, kind="image", pct=False, from_report=True, supplemented=False)))
                self.missing.append(f"图表{no}: 报告有「{t}」但底稿没有，已补空 sheet，请用 wp.chart({no}, source=…, facts=…, screenshot=…) 补参考资料")
            elif not self._same_title(have[no]["title"], t):
                self.missing.append(f"图表{no}: 底稿「{have[no]['title']}」≠ 报告「{t}」，编号以报告为准")
        for n in sorted(have):
            if n > len(titles):
                self.missing.append(f"图表{n}: 报告里没有第 {n} 个图表框（报告共 {len(titles)} 个），多余的底稿 sheet 请删掉或改号")
        self.missing = list(dict.fromkeys(self.missing))

    def _sheet(self, wb, name):
        """取 sheet：用户模板里已有同名 sheet 就清空内容重填（保留列宽/冻结），没有就新建。"""
        if name in wb.sheetnames:
            ws = wb[name]
            for row in ws.iter_rows():
                for c in row:
                    c.value = None
            for rng in list(ws.merged_cells.ranges):
                ws.unmerge_cells(str(rng))
            ws._images = []
            return ws
        return wb.create_sheet(name)

    def save(self, path):
        if self.template:
            from openpyxl import load_workbook
            wb = load_workbook(self.template)
            # 用户模板的表头样式（第一张有红底/深色表头的 sheet）作为本次表头色
            for ws in wb.worksheets:
                c = ws["A1"]
                if c.fill is not None and c.fill.fill_type == "solid" and c.fill.fgColor and c.fill.fgColor.rgb not in (None, "00000000", "FFFFFFFF"):
                    global HEAD_FILL
                    HEAD_FILL = PatternFill("solid", fgColor=c.fill.fgColor.rgb[-6:])
                    break
        else:
            wb = Workbook()
            wb.remove(wb.active)
        self._sheet_readme(self._sheet(wb, "说明"))
        toc = self._sheet(wb, "目录")
        self._sheet_facts(self._sheet(wb, "事实底稿"))
        self._reconcile()
        sheet_names = []
        for kind, no, d in self.items:
            name = f"{'图表' if kind == 'chart' else '文字'}{no}"
            ws = self._sheet(wb, name)
            (self._sheet_chart if kind == "chart" else self._sheet_calc)(ws, no, d)
            sheet_names.append((kind, no, name, d))
        self._sheet_assumptions(self._sheet(wb, "假设"))
        self._sheet_toc(toc, sheet_names)
        if self.template:
            # 标准六类 sheet 排在前面，用户模板里其它 sheet 原样保留在后面
            std = ["说明", "目录", "事实底稿"] + [n for _, _, n, _ in sheet_names] + ["假设"]
            others = [n for n in wb.sheetnames if n not in std]
            wb._sheets = [wb[n] for n in std if n in wb.sheetnames] + [wb[n] for n in others]
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        wb.save(path)
        if self._native_pending:
            self._swap_native_charts(path)
        return path

    def _swap_native_charts(self, path):
        """把占位图的 chart XML 换成报告里同一张 NativeChart 的 XML（引用改指向本表单元格）。
        定位：workbook.xml 的 sheet 名 → worksheets/sheetN → 其 rels 里的 drawing → drawing 的 rels 里的 chart 部件。"""
        import zipfile, re, shutil, os
        z = zipfile.ZipFile(path); names = z.namelist()
        wbxml = z.read("xl/workbook.xml").decode("utf-8"); wbrels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        rid_target = dict(re.findall(r'<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"', wbrels)) | {b: a for a, b in re.findall(r'<Relationship[^>]*Target="([^"]+)"[^>]*Id="([^"]+)"', wbrels)}
        sheet_file = {}
        for m in re.finditer(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wbxml):
            t = rid_target.get(m.group(2), ""); sheet_file[m.group(1).replace("&amp;", "&")] = ("xl/" + t.lstrip("/").removeprefix("xl/")) if t else None
        replace = {}
        for sheet, nat, cat, ncells, vranges in self._native_pending:
            sf = sheet_file.get(sheet)
            if not sf: continue
            rels_p = sf.replace("worksheets/", "worksheets/_rels/") + ".rels"
            if rels_p not in names: continue
            dm = re.search(r'Target="([^"]*drawing\d+\.xml)"', z.read(rels_p).decode("utf-8"))
            if not dm: continue
            dpath = "xl/drawings/" + dm.group(1).split("/")[-1]; drels = dpath.replace("drawings/", "drawings/_rels/") + ".rels"
            if drels not in names: continue
            cm = re.search(r'Target="([^"]*chart\d+\.xml)"', z.read(drels).decode("utf-8"))
            if not cm: continue
            replace["xl/charts/" + cm.group(1).split("/")[-1]] = nat.xml_for_cells(sheet, cat, ncells, vranges)
        tmp = path + ".tmp"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for n in names:
                out.writestr(n, replace[n] if n in replace else z.read(n))
        z.close(); shutil.move(tmp, path)
        self._native_swapped = len(replace)
        return len(replace)

    # 说明
    def _sheet_readme(self, ws):
        ws.column_dimensions["A"].width = 22
        ws.column_dimensions["B"].width = 100
        _cell(ws, 1, 1, f"{self.title} · 研究底稿", bold=True, size=14, color=RED, border=False)
        ws.merge_cells("A1:B1")
        r = 2
        rows = [("数据截止日", f"{self.cutoff}（研究时点）。仅使用该日前已公开信息。")]
        if self.reports:
            rows.append(("可用定期报告", self.reports))
        if self.horizon:
            rows.append(("预测区间", self.horizon))
        if self.author:
            rows.append(("底稿编制", self.author))
        rows += self.meta_extra
        for k, v in rows:
            _cell(ws, r, 1, k, bold=True, size=11, border=False)
            _cell(ws, r, 2, v, border=False)
            r += 1

        def section(head, pairs):
            nonlocal r
            r += 1
            _cell(ws, r, 1, head, bold=True, size=11, border=False)
            r += 1
            for k, v in pairs:
                if v is None:
                    _cell(ws, r, 1, k, border=False)
                    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
                else:
                    _cell(ws, r, 1, k, bold=True, size=11, border=False)
                    _cell(ws, r, 2, v, border=False)
                r += 1

        section("【三类信息分类规则】", CLASSES)
        section("【取证方法】", METHODS)
        if self.ranges:
            section("【编号区间】", self.ranges)
        if self.special:
            section("【特殊留痕】", [(f"留痕{i + 1}", t) for i, t in enumerate(self.special)])
        section("【工作底稿要求】（每条资料至少满足其对应的一条）", [(g, None) for g in GUIDE])
        section("【不可使用的信息来源】", [(b, None) for b in BANNED])
        section("【sheet 清单】", [
            ("说明", "本页：口径、分类规则、取证方法、底稿要求。"),
            ("目录", "按研报使用顺序列示每张图表/每段测算，标注章节或页码，可点击跳转到对应 sheet。"),
            ("事实底稿", "每条事实一行：编号/章节/描述/数值口径/报告期/来源类型/具体公告名或网站名/可点击 URL/截图（嵌在行内）。"),
            ("图表N", "研报第 N 个图表（编号与报告一致）：原始数据 + 同比/CAGR 公式 + 来源与取数路径 + 截图 + 成图。"),
            ("文字N", "研报里自行测算/推导的结论：报告原文 + 输入项来源 + 分步公式 + 截图。"),
            ("假设", "建模阶段全部预测假设（A001…）及其依据、引用的 F 编号。"),
        ])

    # 目录
    def _sheet_toc(self, ws, sheet_names):
        _title(ws, "目录（按研报使用顺序）", back_link=False)
        _cell(ws, 2, 1, "章节/页码 → 图表或资料名称 → 点击“底稿 sheet”列跳转；事实逐条见「事实底稿」，预测假设见「假设」。",
              border=False, color="7F7F7F", size=9)
        ws.merge_cells("A2:G2")
        _header(ws, 3, ["序号", "章节/页码", "图表或资料名称", "类型", "底稿 sheet", "来源（公告名/网站名/数据库）", "关联事实编号"],
                [6, 14, 48, 10, 12, 40, 20])
        r = 4
        for i, (kind, no, name, d) in enumerate(sheet_names, 1):
            label = f"图表{no}：{d['title']}" if kind == "chart" else f"文字{no}：{d['title']}"
            _cell(ws, r, 1, i, align="center")
            _cell(ws, r, 2, d["chapter"])
            _cell(ws, r, 3, label)
            _cell(ws, r, 4, ({"image": "示意图", "table": "数据表"}.get(d.get("kind"), "数据图") if kind == "chart" else "测算/推导"), align="center")
            _cell(ws, r, 5, name, link=f"#'{name}'!A1", align="center")
            _cell(ws, r, 6, f"[{d.get('source_type') or ''}] {d.get('source') or ''}".strip())
            _cell(ws, r, 7, "、".join(d.get("facts") or []))
            r += 1
        r += 1
        _cell(ws, r, 1, "其他 sheet", bold=True, border=False)
        for name, desc in [("事实底稿", "全部事实条目（含截图与 URL）"), ("假设", "全部预测假设"), ("说明", "口径与底稿要求")]:
            r += 1
            _cell(ws, r, 3, desc, border=False)
            _cell(ws, r, 5, name, link=f"#'{name}'!A1", border=False, align="center")

    # 事实底稿
    def _sheet_facts(self, ws):
        cols = ["Fact编号", "对应报告章节", "事实描述", "数值与口径", "报告期/时间", "来源类型",
                "来源机构 / 具体公告名称或网站名称", "来源URL", "截图", "备注"]
        _header(ws, 1, cols, [10, 12, 52, 36, 14, 10, 30, 40, 58, 24])
        r = 2
        for f in sorted(self.facts, key=lambda x: x.id):
            _cell(ws, r, 1, f.id, align="center")
            _cell(ws, r, 2, f.chapter, align="center")
            _cell(ws, r, 3, f.desc)
            _cell(ws, r, 4, f.value)
            _cell(ws, r, 5, f.period, align="center")
            _cell(ws, r, 6, f.source_type, align="center")
            _cell(ws, r, 7, f.source)
            _cell(ws, r, 8, f.url, link=f.url)
            _cell(ws, r, 10, f.note)
            self._put_image(ws, r, 9, f.screenshot, 420)
            r += 1

    # ---------- 左右对照版式（报告内容放左边，画一根竖线，参考资料放右边，便于 cross check） ----------
    L_LABEL, L_FIRST, L_LAST = 1, 2, 8      # 左栏：A 标签，B–H 数据/图
    DIV = 9                                 # I 列：竖线分隔
    R_LABEL, R_FIRST, R_LAST = 10, 11, 18   # 右栏：J 标签，K–R 资料/截图

    def _layout(self, ncol):
        """按本 sheet 的期数定左栏列数（至少 7 列，期数多就加宽），右栏跟着右移；列宽期数多时收窄。"""
        n = max(7, int(ncol))
        self.L_LABEL, self.L_FIRST = 1, 2
        self.L_LAST = self.L_FIRST + n - 1
        self.DIV = self.L_LAST + 1
        self.R_LABEL = self.DIV + 1
        self.R_FIRST = self.R_LABEL + 1
        self.R_LAST = self.R_FIRST + 7
        self._colw = 12 if n <= 8 else (10 if n <= 12 else 9)

    def _two_panes(self, ws, title):
        """标题行 + 两栏表头 + 列宽；返回起始行号。"""
        _title(ws, title)
        ws.column_dimensions[_col(self.L_LABEL)].width = 22
        for j in range(self.L_FIRST, self.L_LAST + 1):
            ws.column_dimensions[_col(j)].width = getattr(self, "_colw", 12)
        ws.column_dimensions[_col(self.DIV)].width = 2
        ws.column_dimensions[_col(self.R_LABEL)].width = 22
        for j in range(self.R_FIRST, self.R_LAST + 1):
            ws.column_dimensions[_col(j)].width = 12
        _cell(ws, 2, self.L_LABEL, "报告内容（研报里实际用的图、数、字）", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL, align="center")
        ws.merge_cells(start_row=2, start_column=self.L_LABEL, end_row=2, end_column=self.L_LAST)
        _cell(ws, 2, self.R_LABEL, "参考资料（原始来源与取证，与左边逐项对照）", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL, align="center")
        ws.merge_cells(start_row=2, start_column=self.R_LABEL, end_row=2, end_column=self.R_LAST)
        ws.freeze_panes = "A3"
        return 3

    def _divider(self, ws, last_row):
        side = Side(style="medium", color=RED)
        for r in range(2, max(last_row, 3) + 1):
            c = ws.cell(row=r, column=self.DIV)
            c.border = Border(left=side)

    def _kv(self, ws, r, label_col, first, last, label, value, link=None):
        _cell(ws, r, label_col, label, bold=True, fill=SECTION_FILL)
        _cell(ws, r, first, value, link=link)
        ws.merge_cells(start_row=r, start_column=first, end_row=r, end_column=last)
        return r + 1

    def _pane_px(self, ws, first, last):
        """某一栏（first..last 列）的像素宽度；列宽 w 字符 ≈ w*7+5 px。"""
        return sum(((ws.column_dimensions[_col(j)].width or 8.43) * 7 + 5) for j in range(first, last + 1))

    def _pane_image(self, ws, r, label_col, first, label, path, width_px):
        last = self.L_LAST if first == self.L_FIRST else self.R_LAST
        width_px = min(width_px, int(self._pane_px(ws, first, last) * 0.92))   # 不越过中间红线
        _cell(ws, r, label_col, label, bold=True, fill=SECTION_FILL)
        if not path:
            _cell(ws, r, first, "（无）", border=False, color="7F7F7F"); return r + 2
        if not os.path.exists(path):
            _cell(ws, r, first, f"待补：{path}", border=False, color="C00000"); return r + 2
        img = XLImage(path)
        scale = width_px / img.width
        img.width, img.height = int(img.width * scale), int(img.height * scale)
        img.anchor = f"{_col(first)}{r + 1}"
        ws.add_image(img)
        return r + 1 + int(img.height / 20) + 2

    # 图表N：左 = 报告成图 + 成图所用数据（活公式）；右 = 来源、取数路径、来源截图
    def _sheet_chart(self, ws, no, d):
        self._layout(len(d["x"]))
        r0 = self._two_panes(ws, f"图表{no}：{d['title']}")
        L, LF, LL = self.L_LABEL, self.L_FIRST, self.L_LAST
        R, RF, RL = self.R_LABEL, self.R_FIRST, self.R_LAST
        # 左栏
        r = r0
        r = self._kv(ws, r, L, LF, LL, "对应章节/页码", d["chapter"])
        r = self._kv(ws, r, L, LF, LL, "处理说明 / 口径", d["note"])
        r += 1
        if d.get("native") is not None:
            _cell(ws, r, L, "研报成图：即下方的可编辑图表（与报告内图表是同一份图表定义，样式一致；改上表数据即变）", border=False, color="7F7F7F", size=9)
            r += 2
        elif d.get("image"):
            r = self._pane_image(ws, r, L, LF, "研报成图（PNG 版，仅供对照）" if d.get("series") else "研报成图（示意图）", d["image"], 520)
        if not d.get("series"):
            _cell(ws, r, L, "示意图 / 非数据图：左栏放图，节点或阶段数据（如有）见下方说明；来源见右栏", border=False, color="7F7F7F", size=9)
            r += 2
            left_end = r
            r = r0
            r = self._kv(ws, r, R, RF, RL, "来源类型", d["source_type"])
            r = self._kv(ws, r, R, RF, RL, "数据来源（具体公告名称/网站名称/数据库）", d["source"])
            r = self._kv(ws, r, R, RF, RL, "来源URL", d["url"], link=d["url"] or None)
            r = self._kv(ws, r, R, RF, RL, "取数路径 / 公式链接", d["path_note"])
            r = self._kv(ws, r, R, RF, RL, "关联事实编号（见事实底稿）", "、".join(d["facts"]))
            r += 1
            r = self._pane_image(ws, r, R, RF, "来源截图（含来源网址/公告名与最新一期数据）", d["screenshot"], 520)
            self._divider(ws, max(left_end, r))
            return
        _cell(ws, r, L, "成图所用数据" if d.get("kind") != "table" else "报告数据表", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        head_row = r; yoy_rows = {}
        for j, xv in enumerate(d["x"], LF):
            _cell(ws, r, j, xv, bold=True, color="FFFFFF", fill=HEAD_FILL, align="center")
        if len(d["x"]) + LF - 1 > LL:
            self.missing.append(f"图表{no}: 期数 {len(d['x'])} 超过左栏 {LL - LF + 1} 列")
        r += 1
        rows_of = {}
        nf = d.get("number_format")
        for name, vals in d["series"].items():
            _cell(ws, r, L, name, bold=True)
            for j, v in enumerate(vals, LF):
                _cell(ws, r, j, v, align="right", number_format=(nf or ("0.00" if isinstance(v, float) else None)) if isinstance(v, (int, float)) else None)
            rows_of[name] = r
            r += 1
        for name, vals in (d.get("line_series") or {}).items():          # 报告图里走右轴的折线（如 YOY）也是一行数据
            _cell(ws, r, L, name, bold=True)
            for j, v in enumerate(vals, LF):
                _cell(ws, r, j, v, align="right", number_format="0.0%" if isinstance(v, (int, float)) else None)
            rows_of[name] = r
            r += 1
        ncol = len(d["x"]); c_last = _col(ncol + LF - 1)
        for dv in d["derived"]:
            if dv == "yoy":
                for name in d["series"]:
                    _cell(ws, r, L, f"{name} YOY", bold=True)
                    sr = rows_of[name]
                    for j in range(LF + 1, ncol + LF):
                        _cell(ws, r, j, f"={_col(j)}{sr}/{_col(j - 1)}{sr}-1", align="right", number_format="0.0%")
                    yoy_rows[name] = r
                    r += 1
            elif dv == "cagr":
                for name in d["series"]:
                    sr = rows_of[name]
                    _cell(ws, r, L, f"{name} CAGR {d['x'][0]}–{d['x'][-1]}", bold=True)
                    _cell(ws, r, LF, f"=({c_last}{sr}/{_col(LF)}{sr})^(1/{ncol - 1})-1", align="right", number_format="0.0%")
                    r += 1
            elif isinstance(dv, str) and dv.startswith("share:"):
                base = dv.split(":", 1)[1]; br = rows_of[base]
                for name in d["series"]:
                    if name == base:
                        continue
                    _cell(ws, r, L, f"{name} 占 {base} 比例", bold=True)
                    sr = rows_of[name]
                    for j in range(LF, ncol + LF):
                        _cell(ws, r, j, f"={_col(j)}{sr}/{_col(j)}{br}", align="right", number_format="0.0%")
                    r += 1
            elif isinstance(dv, (tuple, list)) and len(dv) == 2:
                label, tmpl = dv
                _cell(ws, r, L, label, bold=True)
                for j in range(LF, ncol + LF):
                    f = tmpl
                    for name, sr in rows_of.items():
                        f = f.replace("{r:" + name + "}", str(sr))
                    f = f.replace("{c-1}", _col(j - 1)).replace("{c}", _col(j))
                    if "{" in f and j == LF and "{c-1}" in tmpl:
                        continue
                    _cell(ws, r, j, f, align="right", number_format="0.00")
                r += 1
        r += 1
        _cell(ws, r, L, "注：YOY、CAGR、占比行为 Excel 公式，改原始数据自动重算；研报正文引用的增速以此为准。", border=False, color="7F7F7F", size=9)
        r += 2
        if d.get("kind") != "table":
            r = self._excel_chart(ws, r, d, head_row, rows_of, yoy_rows)
        left_end = r
        # 右栏
        r = r0
        r = self._kv(ws, r, R, RF, RL, "来源类型", d["source_type"])
        r = self._kv(ws, r, R, RF, RL, "数据来源（具体公告名称/网站名称/数据库）", d["source"])
        r = self._kv(ws, r, R, RF, RL, "来源URL", d["url"], link=d["url"] or None)
        r = self._kv(ws, r, R, RF, RL, "取数路径 / 公式链接", d["path_note"])
        r = self._kv(ws, r, R, RF, RL, "关联事实编号（见事实底稿）", "、".join(d["facts"]))
        r += 1
        r = self._pane_image(ws, r, R, RF, "来源截图（含来源网址/公告名与最新一期数据）", d["screenshot"], 520)
        self._divider(ws, max(left_end, r))

    def _excel_chart(self, ws, r, d, head_row, rows_of, yoy_rows):
        """在左栏 r 行起放一张可编辑的 Excel 图表，系列直接引用上面的数据表（A 列系列名、B.. 列数值、表头行是 x）。
        样式照研报：主色红、图例在上、无网格线、数据标签。返回图表下方的下一可用行。"""
        from openpyxl.chart import BarChart, LineChart, PieChart, Reference
        from openpyxl.chart.label import DataLabelList
        from openpyxl.chart.series import SeriesLabel
        L, LF = self.L_LABEL, self.L_FIRST
        ncol = len(d["x"]); last_col = LF + ncol - 1
        kind = d.get("kind") or "bar_line"
        names = list(d["series"])
        cats = Reference(ws, min_col=LF, min_row=head_row, max_col=last_col, max_row=head_row)
        palette = [RED, "4D4D4F", "ED7D31", "A6A6A6", "F4B183", "7F7F7F"]      # 与 charts.py / native_chart 同一套
        from openpyxl.chart.text import RichText
        from openpyxl.drawing.text import Paragraph, ParagraphProperties, CharacterProperties, Font as _DFont
        def txpr(sz=900, bold=False, color="262626"):
            cp = CharacterProperties(sz=sz, b=bold, latin=_DFont(typeface="微软雅黑"), ea=_DFont(typeface="微软雅黑"))
            cp.solidFill = color
            return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=cp), endParaRPr=cp)])
        _cell(ws, r, L, "可编辑图表（引用上表数据，改数即变）", bold=True, fill=SECTION_FILL)
        r += 1
        pane_cm = self._pane_px(ws, LF, self.L_LAST) * 0.92 / 37.8        # 图表宽度 ≤ 左栏 92%，不越过红线
        def style(ch):
            ch.legend.position = "t"; ch.height = 7.5; ch.width = min(15.5, pane_cm)
            ch.title = None
            ch.legend.txPr = txpr(900)
            for ax in (getattr(ch, "y_axis", None), getattr(ch, "x_axis", None)):
                if ax is not None:
                    ax.majorGridlines = None; ax.delete = False; ax.txPr = txpr(900)
                    try:
                        ax.graphicalProperties.line.solidFill = "BFBFBF"
                    except Exception:
                        pass
            try:
                ch.y_axis.number_format = "0%" if d.get("pct") else (d.get("number_format") or "#,##0")
            except Exception:
                pass
        def series_ref(name):
            sr = rows_of[name]
            return Reference(ws, min_col=L, min_row=sr, max_col=last_col, max_row=sr)
        nat = d.get("native")
        if nat is not None:
            # 与报告同一份图表：先放一个 openpyxl 占位图（让 drawing/锚点存在），保存后把这张图的 XML 换成 NativeChart 生成的、引用本表单元格的 XML
            ch = BarChart(); ch.add_data(series_ref(names[0]), from_rows=True, titles_from_data=True); ch.set_categories(cats)
            ch.height = 7.5; ch.width = min(15.5, pane_cm)
            ws.add_chart(ch, f"{_col(LF)}{r}")
            def cref(c1, r1, c2=None, r2=None):
                return f"'{ws.title}'!${_col(c1)}${r1}" + (f":${_col(c2)}${r2}" if c2 else "")
            order = list(nat.series) + list(nat.line_series)
            self._native_pending.append((ws.title, nat, cref(LF, head_row, last_col, head_row),
                                         [cref(L, rows_of[n]) for n in order], [cref(LF, rows_of[n], last_col, rows_of[n]) for n in order]))
            return r + 16
        if kind == "pie":
            ch = PieChart(); name = names[0]
            ch.add_data(Reference(ws, min_col=LF, min_row=rows_of[name], max_col=last_col, max_row=rows_of[name]), from_rows=True, titles_from_data=False)
            ch.set_categories(cats); ch.series[0].tx = SeriesLabel(v=name)
            from openpyxl.chart.marker import DataPoint
            for i in range(ncol):
                pt = DataPoint(idx=i); pt.graphicalProperties.solidFill = palette[i % len(palette)]; pt.graphicalProperties.line.solidFill = "FFFFFF"
                ch.series[0].dPt.append(pt)
            ch.dataLabels = DataLabelList(); ch.dataLabels.showPercent = True; ch.dataLabels.showCatName = True; ch.dataLabels.txPr = txpr(850)
            ch.dataLabels.showVal = False; ch.dataLabels.showSerName = False; ch.dataLabels.showLegendKey = False
            ch.legend.position = "t"; ch.height = 7.5; ch.width = min(12, pane_cm)
        else:
            if kind == "line":
                ch = LineChart()
            else:
                ch = BarChart(); ch.type = "bar" if kind == "hbar" else "col"
                ch.grouping = "stacked" if kind == "stack" else "clustered"
                if kind == "stack": ch.overlap = 100
                ch.gapWidth = 80
            for i, name in enumerate(names):
                ch.add_data(series_ref(name), from_rows=True, titles_from_data=True)
            ch.set_categories(cats)
            for i, sser in enumerate(ch.series):
                color = palette[i % len(palette)]
                if kind == "line":
                    sser.graphicalProperties.line.solidFill = color; sser.graphicalProperties.line.width = 19050; sser.smooth = False
                    sser.marker.symbol = "circle"; sser.marker.size = 5
                    sser.marker.graphicalProperties.solidFill = color; sser.marker.graphicalProperties.line.solidFill = color
                else:
                    sser.graphicalProperties.solidFill = color; sser.graphicalProperties.line.noFill = True
            ch.dataLabels = DataLabelList(); ch.dataLabels.showVal = True
            ch.dataLabels.showCatName = False; ch.dataLabels.showSerName = False; ch.dataLabels.showLegendKey = False; ch.dataLabels.showPercent = False
            allv = [v for n_ in names for v in d["series"][n_] if isinstance(v, (int, float))]
            ch.dataLabels.numFmt = "0.0%" if d.get("pct") else ("#,##0" if allv and max(abs(v) for v in allv) >= 100 else "0.0")
            inside = kind == "stack" or (kind == "bar_line" and bool(yoy_rows))     # 与 PNG 一致：堆叠柱 / 柱+线时标签写在柱内白字
            if inside and kind != "line":
                ch.dataLabels.position = "ctr"; ch.dataLabels.txPr = txpr(850, color="FFFFFF")
            else:
                ch.dataLabels.txPr = txpr(850)
                if kind != "line": ch.dataLabels.position = "outEnd"
            if kind == "hbar":
                ch.x_axis.scaling.orientation = "maxMin"
            style(ch)
            if kind == "bar_line" and yoy_rows:
                ln = LineChart()
                for i, name in enumerate(names):
                    if name in yoy_rows:
                        yr = yoy_rows[name]
                        ln.add_data(Reference(ws, min_col=L, min_row=yr, max_col=last_col, max_row=yr), from_rows=True, titles_from_data=True)
                ln.set_categories(cats)
                for i, sser in enumerate(ln.series):
                    c = palette[(2 + i) % len(palette)]                       # 增速线用橙色，与 PNG 一致
                    sser.graphicalProperties.line.solidFill = c; sser.graphicalProperties.line.width = 19050; sser.smooth = False
                    sser.marker.symbol = "circle"; sser.marker.size = 5
                    sser.marker.graphicalProperties.solidFill = c; sser.marker.graphicalProperties.line.solidFill = c
                ln.y_axis.axId = 200; ln.y_axis.crosses = "max"; ln.y_axis.number_format = "0%"; ln.y_axis.majorGridlines = None; ln.y_axis.delete = False
                ln.dataLabels = DataLabelList(); ln.dataLabels.showVal = True; ln.dataLabels.position = "t"; ln.dataLabels.txPr = txpr(850, color="ED7D31"); ln.dataLabels.numFmt = "0.0%"
                ln.y_axis.txPr = txpr(900)
                ln.dataLabels.showCatName = False; ln.dataLabels.showSerName = False; ln.dataLabels.showLegendKey = False; ln.dataLabels.showPercent = False
                ch += ln
        ws.add_chart(ch, f"{_col(LF)}{r}")
        return r + 16

    # 文字N：左 = 报告原文 + 测算步骤（活公式）；右 = 输入项来源 + 来源截图
    def _sheet_calc(self, ws, no, d):
        self._layout(7)
        r0 = self._two_panes(ws, f"文字{no}：{d['title']}")
        L, LF, LL = self.L_LABEL, self.L_FIRST, self.L_LAST
        R, RF, RL = self.R_LABEL, self.R_FIRST, self.R_LAST
        # 右栏先写，拿到输入项地址供左栏公式引用
        r = r0
        r = self._kv(ws, r, R, RF, RL, "来源类型", d["source_type"])
        r = self._kv(ws, r, R, RF, RL, "资料来源（具体公告名称/网站名称）", d["source"])
        r = self._kv(ws, r, R, RF, RL, "来源URL", d["url"], link=d["url"] or None)
        r = self._kv(ws, r, R, RF, RL, "关联事实编号（见事实底稿）", "、".join(d["facts"]))
        r += 1
        _cell(ws, r, R, "输入项（原始数据）", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        _cell(ws, r, RF, "取值", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL, align="center")
        _cell(ws, r, RF + 1, "来源 / F编号 / 口径", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        ws.merge_cells(start_row=r, start_column=RF + 1, end_row=r, end_column=RL)
        r += 1
        addr = {}
        for item in d["inputs"]:
            name, val, src = (list(item) + [None, None])[:3]
            _cell(ws, r, R, name, bold=True)
            _cell(ws, r, RF, val, align="right")
            _cell(ws, r, RF + 1, src)
            ws.merge_cells(start_row=r, start_column=RF + 1, end_row=r, end_column=RL)
            addr[name] = f"{_col(RF)}{r}"
            r += 1
        r += 1
        r = self._pane_image(ws, r, R, RF, "来源截图", d["screenshot"], 520)
        right_end = r
        # 左栏
        r = r0
        r = self._kv(ws, r, L, LF, LL, "对应章节/页码", d["chapter"])
        r = self._kv(ws, r, L, LF, LL, "说明", d["note"])
        _cell(ws, r, L, "报告原文", bold=True, fill=SECTION_FILL)
        _cell(ws, r, LF, d["text"])
        ws.merge_cells(start_row=r, start_column=LF, end_row=r, end_column=LL)
        ws.row_dimensions[r].height = max(30, 15 * (len(d["text"]) // 60 + 1))
        r += 2
        _cell(ws, r, L, "测算步骤", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        _cell(ws, r, LF, "结果", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL, align="center")
        _cell(ws, r, LF + 1, "公式（可读，{名称} 指向右栏输入项）", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        ws.merge_cells(start_row=r, start_column=LF + 1, end_row=r, end_column=LL - 2)
        _cell(ws, r, LL - 1, "说明", bold=True, size=11, color="FFFFFF", fill=HEAD_FILL)
        ws.merge_cells(start_row=r, start_column=LL - 1, end_row=r, end_column=LL)
        r += 1
        for item in d["steps"]:
            name, formula, desc = (list(item) + [None, None])[:3]
            f = formula if isinstance(formula, str) else str(formula)
            readable = f[1:] if f.startswith("=") else f        # 可读列不能以 = 开头，否则 Excel 当公式算出 Err
            if f.startswith("="):
                def sub(m):
                    key = m.group(1)
                    if key not in addr:
                        raise KeyError(f"文字{no} 步骤「{name}」引用了未定义的名称 {{{key}}}")
                    return addr[key]
                f = re.sub(r"\{([^{}]+)\}", sub, f)
            _cell(ws, r, L, name, bold=True)
            _cell(ws, r, LF, f, align="right", number_format="0.00")
            _cell(ws, r, LF + 1, readable)
            ws.merge_cells(start_row=r, start_column=LF + 1, end_row=r, end_column=LL - 2)
            _cell(ws, r, LL - 1, desc)
            ws.merge_cells(start_row=r, start_column=LL - 1, end_row=r, end_column=LL)
            addr[name] = f"{_col(LF)}{r}"
            r += 1
        r += 1
        _cell(ws, r, L, "注：结果列为 Excel 公式，改右栏输入项自动重算；“公式（可读）”列用名称写法便于复核。", border=False, color="7F7F7F", size=9)
        self._divider(ws, max(right_end, r))

    # 假设
    def _sheet_assumptions(self, ws):
        _header(ws, 1, ["编号", "假设描述", "取值", "依据", "来源F编号/出处"], [10, 34, 26, 60, 26])
        r = 2
        for a in sorted(self.assumptions, key=lambda x: x[0]):
            for j, v in enumerate(a, 1):
                _cell(ws, r, j, v, align="center" if j in (1, 3) else "left")
            r += 1

    # 图片
    def _put_image(self, ws, row, col, path, width_px):
        if not path:
            return
        if not os.path.exists(path):
            _cell(ws, row, col, f"待补截图：{os.path.basename(path)}", color="C00000")
            return
        img = XLImage(path)
        col_px = (ws.column_dimensions[_col(col)].width or 8.43) * 7 + 5
        width_px = min(width_px, int(col_px * 0.95))                      # 不越过本列右边线
        scale = width_px / img.width
        img.width, img.height = int(img.width * scale), int(img.height * scale)
        img.anchor = f"{_col(col)}{row}"
        ws.add_image(img)
        ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 0, img.height * 0.76 + 6)

    def _image_block(self, ws, r, label, path, width_px):
        _cell(ws, r, 1, label, bold=True, fill=SECTION_FILL)
        if not path:
            _cell(ws, r, 2, "（无）", border=False, color="7F7F7F")
            return r + 2
        if not os.path.exists(path):
            _cell(ws, r, 2, f"待补：{path}", border=False, color="C00000")
            return r + 2
        img = XLImage(path)
        scale = width_px / img.width
        img.width, img.height = int(img.width * scale), int(img.height * scale)
        img.anchor = f"B{r + 1}"
        ws.add_image(img)
        return r + 1 + int(img.height / 20) + 2

    # 自查
    _BAD_SRC = ("公告", "公司公告", "官网", "网站", "数据库", "wind", "Wind", "互联网", "公开资料", "网络")

    def check(self):
        """交付前自查：参考资料必须真实、具体、与事实底稿一致——缺 URL / URL 不是 http 链接或是占位、来源名笼统、
        关联事实编号不存在、关联事实的来源与本图写的来源对不上、缺截图、来源写成“公告”而无具体名称、空章节。"""
        import re as _re
        problems = list(self.missing)
        fact_ids = {f.id for f in self.facts}
        def bad_url(u):
            return bool(u) and (not _re.match(r"https?://[^\s/]+\.[^\s]+", str(u)) or _re.search(r"(\.\.\.|…|xxx|example\.com|占位)", str(u)))
        def bad_src(src):
            return (not src) or str(src).strip() in self._BAD_SRC or len(str(src).strip()) < 4
        for f in self.facts:
            if bad_src(f.source):
                problems.append(f"{f.id}: 来源要写具体公告全名 / 网页名 / 数据库表名，不能是「{f.source}」")
            if f.source_type == "网站" and not f.url:
                problems.append(f"{f.id}: 网站来源缺 URL")
            if bad_url(f.url):
                problems.append(f"{f.id}: URL 不是可访问的 http 链接或仍是占位：{f.url}")
        for kind, no, d in self.items:
            tag = f"{'图表' if kind == 'chart' else '文字'}{no}"
            unknown = [x for x in d.get("facts", []) if x not in fact_ids]
            if unknown:
                problems.append(f"{tag}: 关联事实编号不存在于事实底稿：{'、'.join(unknown)}")
            if bad_src(d.get("source")):
                problems.append(f"{tag}: 来源要写具体名称，不能是「{d.get('source')}」")
            if bad_url(d.get("url")):
                problems.append(f"{tag}: URL 不是可访问的 http 链接或仍是占位：{d.get('url')}")
            if d.get("source_type") == "网站" and not d.get("url"):
                problems.append(f"{tag}: 网站来源缺 URL")
            linked = [f for f in self.facts if f.id in d.get("facts", [])]
            if linked and d.get("url") and all(f.url and f.url != d.get("url") for f in linked):
                problems.append(f"{tag}: 本图 URL 与关联事实的 URL 都不一致，参考资料要和事实底稿对得上")
        for f in self.facts:
            if not f.screenshot:
                problems.append(f"{f.id}: 无截图")
        for kind, no, d in self.items:
            tag = f"{'图表' if kind == 'chart' else '文字'}{no}"
            if kind == "chart" and d.get("from_report") and not d.get("supplemented"):
                problems.append(f"{tag}: 只有报告带过来的成图数据，右栏参考资料未补：wp.chart({no}, source=…, url=…, facts=…, screenshot=…)")
            if not d.get("chapter"):
                problems.append(f"{tag}: 未标注章节/页码")
            if not d.get("screenshot"):
                problems.append(f"{tag}: 缺来源截图（screenshot=）")
            if kind == "chart":
                if not d.get("facts"):
                    problems.append(f"{tag}: 未关联事实编号（facts=）")
            if kind == "chart" and d["source_type"] == "数据库" and not d.get("path_note") and not d.get("screenshot"):
                problems.append(f"图表{no}: 数据库来源需给公式链接或取数路径截图")
        return problems


if __name__ == "__main__":
    wp = WorkPaper("示例公司（000000.SZ）首次覆盖深度报告", cutoff="2026-10-16",
                   reports="2025年年度报告、2026年一季报、2026年中报", horizon="2026E–2028E；PE 可比 + DCF",
                   ranges=[("片A 行业", "F001–F199：需求、供给、价格、政策、竞争格局"),
                           ("片B 公司", "F200–F499：治理、分业务、渠道、产能、财务"),
                           ("片C 市场/可比", "F500–F699：股价市值、估值倍数、可比公司")])
    wp.fact("F001", "2.1", "2026年9月行业产量 100 万吨，同比 +8%", "100万吨；+8%", "2026年9月", "网站",
            "国家统计局《工业生产月度报告》", "https://www.stats.gov.cn/", screenshot="shots/F001.png")
    wp.fact("F220", "1.3", "2025年营业总收入 426 亿元", "426.0亿元", "2025年", "公告",
            "示例公司2025年年度报告（合并利润表，P35）", "https://www.cninfo.com.cn/", screenshot=None)
    wp.chart(1, "营业总收入及增速", "1.3 / P8", ["2021", "2022", "2023", "2024", "2025"],
             {"营业总收入（亿元）": [314, 395, 401, 418, 426]}, derived=["yoy", "cagr"],
             source_type="公告", source="示例公司2021–2025年年度报告（合并利润表）", url="https://www.cninfo.com.cn/",
             path_note="Wind：F9 → 财务数据 → 利润表 → 营业总收入；=w.wss(\"000000.SZ\",\"tot_oper_rev\",\"rptDate=20251231\")",
             facts=["F220"], image="_charts_demo/rev.png")
    wp.calc(1, "下游需求测算", "3.1 / P12", "按每单位下游装机对应 1 万吨材料测算，2026-2027 年下游撬动近百万吨需求。",
            inputs=[("2026E下游新增装机（GW）", 80, "行业协会预测 75-85GW 取中值；F105"),
                    ("材料单位用量（万吨/GW）", 1, "行业经验值；F106")],
            steps=[("下游材料需求（万吨）", "={2026E下游新增装机（GW）}*{材料单位用量（万吨/GW）}", "装机 × 单耗"),
                   ("较 2025 年增量（万吨）", "={下游材料需求（万吨）}-70", "2025 年基数 70 万吨，F107")],
            source_type="网站", source="行业资讯网站", url="https://www.stats.gov.cn/", facts=["F105", "F106", "F107"])
    wp.assumption("A001", "收入增速 2026E/2027E/2028E", "5%/6%/6%", "产能释放 + 价格企稳", "F220,F001")
    out = wp.save("_workpaper_demo/示例公司-研究底稿-20261016.xlsx")
    print("saved", out)
    print("check:", wp.check())
