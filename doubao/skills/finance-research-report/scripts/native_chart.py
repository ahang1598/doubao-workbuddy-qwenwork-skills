# -*- coding: utf-8 -*-
"""
原生可编辑 Word 图表（行业惯例：券商研报里的数据图是 Word/Excel 图表对象，读者能双击编辑数据与样式，不是贴图）。
样式照卖方深度报告里常见的图表对象逐项复刻：主色红 BC131B、深灰 4D4D4F、橙 ED7D31，
图例在上方无边框，无网格线，坐标轴细黑线，坐标轴 7pt、图例 8pt、数据标签 6.5pt，字体 Tahoma + 楷体_GB2312，
图内不写标题（标题与来源在图表框里），数据随图嵌一份 Excel（c:externalData），Word 里右键「编辑数据」可改。

用法（配合 deep_report.DeepReport）：
    from native_chart import NativeChart
    ch = NativeChart("bar_line", x=["2022", "2023", "2024", "2025"],
                     series={"营业收入（亿元）": [314, 395, 401, 418]},
                     line_series={"YOY": [0.12, 0.26, 0.02, 0.04]})   # 折线走右轴，自动按百分比显示
    r.figure("营业收入及增速", source="公司公告", chart=ch)              # 单栏
    r.figure_pair(("标题A", "来源A", chA), ("标题B", "来源B", chB))      # 双栏并排

kind 取值：
    bar        簇状柱（多系列并排）
    bar_line   柱 + 折线（折线走右轴，典型：收入+增速、利润+利润率）
    line       折线
    stack      堆叠柱（结构占比类）
    hbar       条形图（排名、份额）
    pie        饼图（显示百分比标签）
参数：number_format 值轴/柱标签格式（默认按数据：整数 "#,##0"、小数 "0.0"、比例 "0.0%"）；
      pct=True 把 series 当比例数据（0–1）用百分比显示；labels=False 关掉数据标签；colors 自定义色序。
限制：时间轴/结构图/流程图/热力表等非数据图仍用 charts.py 出 PNG。
"""
import io
import re
from xml.sax.saxutils import escape

RED, GREY, ORANGE = "BC131B", "4D4D4F", "ED7D31"
PALETTE = [RED, GREY, ORANGE, "A6A6A6", "F4B183", "7F7F7F", "D9D9D9"]
LATIN, CJK = "Tahoma", "楷体_GB2312"
NS = ('xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
CT_CHART = "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"
CT_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
RT_CHART = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart"
RT_PACKAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/package"


def _txpr(sz, bold=False, color="000000", rot=None):
    body = '<a:bodyPr%s spcFirstLastPara="1" vertOverflow="ellipsis" wrap="square" anchor="ctr" anchorCtr="1"/>' % (
        f' rot="{rot}"' if rot is not None else "")
    return (f'<c:txPr>{body}<a:lstStyle/><a:p><a:pPr><a:defRPr sz="{sz}" b="{1 if bold else 0}" i="0" u="none" strike="noStrike" kern="1200" baseline="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="{LATIN}" pitchFamily="34" charset="0"/><a:ea typeface="{CJK}" pitchFamily="49" charset="-122"/><a:cs typeface="+mn-cs"/>'
            f'</a:defRPr></a:pPr><a:endParaRPr lang="zh-CN"/></a:p></c:txPr>')


def _col_letter(i):
    s = ""
    while i:
        i, rem = divmod(i - 1, 26)
        s = chr(65 + rem) + s
    return s


def _fmt_for(vals, pct):
    if pct:
        return "0.0%"
    nums = [v for v in vals if isinstance(v, (int, float))]
    if not nums:
        return "General"
    if all(float(v).is_integer() for v in nums):
        return "#,##0"
    return "0.0" if max(abs(v) for v in nums) >= 10 else "0.00"


class NativeChart:
    def __init__(self, kind, x, series, line_series=None, number_format=None, pct=False, labels=True,
                 colors=None, y_format=None, y2_format=None, gap_width=None, line_width_pt=1.5, smooth=False):
        assert kind in ("bar", "bar_line", "line", "stack", "hbar", "pie"), f"不支持的 kind: {kind}"
        self.kind = kind
        self.x = [str(v) for v in x]
        self.series = {str(k): list(v) for k, v in series.items()}
        self.line_series = {str(k): list(v) for k, v in (line_series or {}).items()}
        for name, vals in list(self.series.items()) + list(self.line_series.items()):
            assert len(vals) == len(self.x), f"系列「{name}」长度 {len(vals)} 与 x 长度 {len(self.x)} 不一致"
        self.pct = pct
        self.labels = labels
        self.warnings = []
        try:
            _mx = max(abs(v) for vs in list(series.values()) for v in vs if v is not None)
            if not pct and _mx >= 100000:
                self.warnings.append(f"数据最大值 {_mx:,.0f}：大数请换成亿（正文、图、底稿三处一致），不要用百万堆零")
                print("[native_chart] " + self.warnings[-1])
        except Exception:
            pass
        self.colors = list(colors) if colors else PALETTE
        allv = [v for vs in self.series.values() for v in vs]
        self.number_format = number_format or _fmt_for(allv, pct)
        self.y_format = y_format or self.number_format
        self.y2_format = y2_format or "0%"
        self.gap_width = gap_width if gap_width is not None else (80 if kind != "stack" else 60)
        self.line_width = int(line_width_pt * 12700)
        self.smooth = smooth
        self._cellrefs = None     # xml_for_cells() 用：把公式引用改指向底稿工作表的单元格

    # ---------- 嵌入的数据簿 ----------
    def workbook_bytes(self):
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Sheet1"
        names = list(self.series) + list(self.line_series)
        for j, n in enumerate(names, 2):
            ws.cell(row=1, column=j, value=n)
        for i, xv in enumerate(self.x, 2):
            ws.cell(row=i, column=1, value=xv)
        for j, n in enumerate(names, 2):
            vals = self.series.get(n, self.line_series.get(n))
            for i, v in enumerate(vals, 2):
                ws.cell(row=i, column=j, value=v)
        bio = io.BytesIO(); wb.save(bio)
        return bio.getvalue()

    # ---------- chart XML ----------
    def _ref(self, col_idx):
        if self._cellrefs:
            return self._cellrefs["cat"] if col_idx == 1 else self._cellrefs["val"][col_idx - 2]
        n = len(self.x) + 1
        return f"Sheet1!${_col_letter(col_idx)}$2:${_col_letter(col_idx)}${n}"

    def _name_ref(self, col_idx):
        if self._cellrefs:
            return self._cellrefs["name"][col_idx - 2]
        return f"Sheet1!${_col_letter(col_idx)}$1"

    def xml_for_cells(self, sheet, cat_range, name_cells, val_ranges):
        """同一张图的 chart XML，但数据引用指向底稿工作表里的单元格（改数即变），且不带 externalData。
        name_cells / val_ranges 按 list(series)+list(line_series) 的顺序给，形如 "'图表1'!$A$13" / "'图表1'!$C$13:$F$13"。
        研报 Word 里的图表与底稿 Excel 里的图表因此是同一份图表定义，样式逐字节一致。"""
        names = list(self.series) + list(self.line_series)
        assert len(name_cells) == len(val_ranges) == len(names), "引用数量与系列数不一致"
        self._cellrefs = {"cat": cat_range, "name": list(name_cells), "val": list(val_ranges)}
        try:
            xml = self.chart_xml(None).decode("utf-8")
        finally:
            self._cellrefs = None
        import re as _re
        return _re.sub(r'<c:externalData r:id="[^"]*"><c:autoUpdate val="0"/></c:externalData>', "", xml).encode("utf-8")

    def _cat(self):
        pts = "".join(f'<c:pt idx="{i}"><c:v>{escape(v)}</c:v></c:pt>' for i, v in enumerate(self.x))
        return f'<c:cat><c:strRef><c:f>{self._ref(1)}</c:f><c:strCache><c:ptCount val="{len(self.x)}"/>{pts}</c:strCache></c:strRef></c:cat>'

    def _val(self, col_idx, vals, fmt):
        pts = "".join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(vals) if isinstance(v, (int, float)))
        return (f'<c:val><c:numRef><c:f>{self._ref(col_idx)}</c:f><c:numCache><c:formatCode>{escape(fmt)}</c:formatCode>'
                f'<c:ptCount val="{len(vals)}"/>{pts}</c:numCache></c:numRef></c:val>')

    def _tx(self, col_idx, name):
        return (f'<c:tx><c:strRef><c:f>{self._name_ref(col_idx)}</c:f><c:strCache><c:ptCount val="1"/>'
                f'<c:pt idx="0"><c:v>{escape(name)}</c:v></c:pt></c:strCache></c:strRef></c:tx>')

    def _dlbls(self, fmt, pos=None, on=True, color="000000"):
        if not on:
            return ('<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/>'
                    '<c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
        p = f'<c:dLblPos val="{pos}"/>' if pos else ""
        return (f'<c:dLbls><c:numFmt formatCode="{escape(fmt)}" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
                f'{_txpr(650, color=color)}{p}<c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/>'
                f'<c:showPercent val="0"/><c:showBubbleSize val="0"/><c:showLeaderLines val="0"/></c:dLbls>')

    @staticmethod
    def _is_light(hex6):
        try:
            r, g, b = int(hex6[0:2], 16), int(hex6[2:4], 16), int(hex6[4:6], 16)
        except Exception:
            return False
        return (0.299 * r + 0.587 * g + 0.114 * b) > 150

    def _bar_ser(self, idx, col_idx, name, vals, color, fmt, label_pos, skip_idx=()):
        inside = label_pos in ("inEnd", "ctr")
        if inside and self._is_light(color):
            lbl_color = "000000"            # 浅色柱上用黑字，白字看不见
        else:
            lbl_color = "FFFFFF" if inside else "000000"
        dl = self._dlbls(fmt, label_pos, self.labels, color=lbl_color)
        if skip_idx and self.labels:
            # 堆叠柱里占比太小的层不标数字，免得糊成一团
            dels = "".join(f'<c:dLbl><c:idx val="{i}"/><c:delete val="1"/></c:dLbl>' for i in skip_idx)
            dl = dl.replace("<c:dLbls>", "<c:dLbls>" + dels, 1)
        return (f'<c:ser><c:idx val="{idx}"/><c:order val="{idx}"/>{self._tx(col_idx, name)}'
                f'<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
                f'<c:invertIfNegative val="0"/>{dl}{self._cat()}{self._val(col_idx, vals, fmt)}</c:ser>')

    def _line_ser(self, idx, col_idx, name, vals, color, fmt):
        return (f'<c:ser><c:idx val="{idx}"/><c:order val="{idx}"/>{self._tx(col_idx, name)}'
                f'<c:spPr><a:ln w="{self.line_width}" cap="rnd"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:round/></a:ln></c:spPr>'
                f'<c:marker><c:symbol val="circle"/><c:size val="4"/><c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr></c:marker>'
                f'{self._dlbls(fmt, "t", self.labels)}{self._cat()}{self._val(col_idx, vals, fmt)}<c:smooth val="{1 if self.smooth else 0}"/></c:ser>')

    def _cat_ax(self, ax_id, cross_id, deleted=False, pos="b", reverse=False):
        return (f'<c:catAx><c:axId val="{ax_id}"/><c:scaling><c:orientation val="{"maxMin" if reverse else "minMax"}"/></c:scaling><c:delete val="{1 if deleted else 0}"/>'
                f'<c:axPos val="{pos}"/><c:numFmt formatCode="General" sourceLinked="1"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/>'
                f'<c:tickLblPos val="low"/><c:spPr><a:noFill/><a:ln w="6350" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:round/></a:ln></c:spPr>'
                f'{_txpr(700)}<c:crossAx val="{cross_id}"/><c:crosses val="autoZero"/><c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>')

    def _val_ax(self, ax_id, cross_id, fmt, pos="l", crosses="autoZero", deleted=False):
        return (f'<c:valAx><c:axId val="{ax_id}"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="{1 if deleted else 0}"/><c:axPos val="{pos}"/>'
                f'<c:numFmt formatCode="{escape(fmt)}" sourceLinked="0"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
                f'<c:spPr><a:noFill/><a:ln w="6350" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:round/></a:ln></c:spPr>'
                f'{_txpr(700)}<c:crossAx val="{cross_id}"/><c:crosses val="{crosses}"/><c:crossBetween val="between"/></c:valAx>')

    def _plot(self):
        k = self.kind
        fmt = self.number_format
        names = list(self.series)
        if k == "pie":
            name = names[0]; vals = self.series[name]
            pts = "".join(f'<c:dPt><c:idx val="{i}"/><c:bubble3D val="0"/><c:spPr><a:solidFill><a:srgbClr val="{self.colors[i % len(self.colors)]}"/></a:solidFill>'
                          f'<a:ln w="9525"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln></c:spPr></c:dPt>' for i in range(len(vals)))
            lbl = (f'<c:dLbls><c:numFmt formatCode="0.0%" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{_txpr(650)}<c:dLblPos val="outEnd"/>'
                   '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="1"/><c:showSerName val="0"/><c:showPercent val="1"/><c:showBubbleSize val="0"/>'
                   '<c:separator>，</c:separator><c:showLeaderLines val="1"/></c:dLbls>')
            ser = (f'<c:ser><c:idx val="0"/><c:order val="0"/>{self._tx(2, name)}{pts}{lbl}{self._cat()}{self._val(2, vals, fmt)}</c:ser>')
            return f'<c:pieChart><c:varyColors val="1"/>{ser}<c:firstSliceAng val="0"/></c:pieChart>', False
        ax1, ax2, ax3, ax4 = 10001, 10002, 10003, 10004
        if k in ("bar", "bar_line", "stack", "hbar"):
            bar_pos = "ctr" if k == "stack" else ("inEnd" if (k == "bar_line" and self.line_series) else "outEnd")
            skips = {}
            if k == "stack" and len(names) > 1:
                tot = [sum(abs(self.series[n][j] or 0) for n in names) for j in range(len(self.x))]
                for n in names:
                    skips[n] = tuple(j for j, v in enumerate(self.series[n]) if tot[j] and abs(v or 0) / tot[j] < 0.06)
            sers = "".join(self._bar_ser(i, i + 2, n, self.series[n], self.colors[i % len(self.colors)], fmt, bar_pos, skip_idx=skips.get(n, ()))
                           for i, n in enumerate(names))
            grouping = "stacked" if k == "stack" else "clustered"
            overlap = '<c:overlap val="100"/>' if k == "stack" else ('<c:overlap val="-10"/>' if len(names) > 1 else "")
            bar = (f'<c:barChart><c:barDir val="{"bar" if k == "hbar" else "col"}"/><c:grouping val="{grouping}"/><c:varyColors val="0"/>{sers}'
                   f'<c:gapWidth val="{self.gap_width}"/>{overlap}<c:axId val="{ax1}"/><c:axId val="{ax2}"/></c:barChart>')
            axes = (self._cat_ax(ax1, ax2, pos="l", reverse=True) + self._val_ax(ax2, ax1, self.y_format, pos="b", crosses="max")) if k == "hbar" else \
                   (self._cat_ax(ax1, ax2) + self._val_ax(ax2, ax1, self.y_format))
            if k == "bar_line" and self.line_series:
                lsers = "".join(self._line_ser(len(names) + i, len(names) + i + 2, n, self.line_series[n], self.colors[(2 + i) % len(self.colors)], self.y2_format)
                                for i, n in enumerate(self.line_series))
                line = f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{lsers}<c:marker val="1"/><c:axId val="{ax3}"/><c:axId val="{ax4}"/></c:lineChart>'
                axes += self._cat_ax(ax3, ax4, deleted=True) + self._val_ax(ax4, ax3, self.y2_format, pos="r", crosses="max")
                return bar + line + axes, True
            return bar + axes, True
        if k == "line":
            sers = "".join(self._line_ser(i, i + 2, n, self.series[n], self.colors[i % len(self.colors)], fmt) for i, n in enumerate(names))
            line = f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{sers}<c:marker val="1"/><c:axId val="{ax1}"/><c:axId val="{ax2}"/></c:lineChart>'
            return line + self._cat_ax(ax1, ax2) + self._val_ax(ax2, ax1, self.y_format), True
        raise ValueError(k)

    def chart_xml(self, xlsx_rid):
        plot, _ = self._plot()
        legend = (f'<c:legend><c:legendPos val="t"/><c:overlay val="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{_txpr(800)}</c:legend>')
        xml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<c:chartSpace {NS}><c:date1904 val="0"/><c:lang val="zh-CN"/><c:roundedCorners val="0"/>'
               f'<c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/>{plot}'
               f'<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr></c:plotArea>{legend}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
               f'<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
               f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr><a:latin typeface="{LATIN}"/><a:ea typeface="{CJK}"/></a:defRPr></a:pPr><a:endParaRPr lang="zh-CN"/></a:p></c:txPr>'
               f'<c:externalData r:id="{xlsx_rid}"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>')
        return xml.encode("utf-8")


# ---------- 装进 docx ----------
def _next_docpr_id(doc):
    body = doc.element.body
    ids = [int(e.get("id")) for e in body.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr") if (e.get("id") or "").isdigit()]
    return (max(ids) + 1) if ids else 1


def add_chart(doc, paragraph_el, chart, width_mm, height_mm, name=None):
    """在段落元素 paragraph_el 末尾插入一个原生图表 run。返回 chart part。"""
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    from docx.oxml import parse_xml
    pkg = doc.part.package
    chart_part = Part(pkg.next_partname("/word/charts/chart%d.xml"), CT_CHART, b"", pkg)
    xlsx_part = Part(pkg.next_partname("/word/embeddings/Microsoft_Excel_Worksheet%d.xlsx"), CT_XLSX, chart.workbook_bytes(), pkg)
    xlsx_rid = chart_part.relate_to(xlsx_part, RT_PACKAGE)
    chart_part._blob = chart.chart_xml(xlsx_rid)
    rid = doc.part.relate_to(chart_part, RT_CHART)
    cx, cy = int(width_mm * 36000), int(height_mm * 36000)
    did = _next_docpr_id(doc)
    nm = escape(name or f"图表 {did}")
    run_xml = (
        '<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{did}" name="{nm}"/><wp:cNvGraphicFramePr/>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart">'
        f'<c:chart r:id="{rid}"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')
    paragraph_el.append(parse_xml(run_xml))
    return chart_part


# ---------- 封面「股价走势」：公司 vs 指数的相对涨跌幅，日期轴（照模板样例 chart1 的做法） ----------
def _excel_serial(d):
    import datetime as _dt
    if isinstance(d, (_dt.date, _dt.datetime)):
        dd = d if isinstance(d, _dt.date) and not isinstance(d, _dt.datetime) else d.date()
    else:
        dd = _dt.date.fromisoformat(str(d)[:10].replace("/", "-"))
    return (dd - _dt.date(1899, 12, 30)).days


class PriceChart:
    """dates: 'YYYY-MM-DD' 或 date；series: {"XX公司": [收盘价...], "所在市场基准指数": [...]}（第一个是本公司）。
    relative=True 时画相对首日的涨跌幅（研报惯例），值轴 0%。"""

    def __init__(self, dates, series, relative=True):
        self.serials = [_excel_serial(d) for d in dates]
        self.names = list(series)
        self.raw = {k: list(v) for k, v in series.items()}
        for k, v in self.raw.items():
            assert len(v) == len(self.serials), f"{k} 长度与 dates 不一致"
        self.relative = relative
        if relative:
            self.vals = {k: [(x / v[0] - 1) if (v[0] and x is not None) else None for x in v] for k, v in self.raw.items()}
        else:
            self.vals = self.raw

    def workbook_bytes(self):
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Sheet1"
        ws.cell(row=1, column=1, value="日期")
        for j, n in enumerate(self.names, 2):
            ws.cell(row=1, column=j, value=n)
        for i, sv in enumerate(self.serials, 2):
            c = ws.cell(row=i, column=1, value=sv); c.number_format = "yyyy-mm-dd"
            for j, n in enumerate(self.names, 2):
                v = self.vals[n][i - 2]
                cc = ws.cell(row=i, column=j, value=v)
                if self.relative:
                    cc.number_format = "0.0%"
        bio = io.BytesIO(); wb.save(bio)
        return bio.getvalue()

    def chart_xml(self, xlsx_rid):
        n = len(self.serials)
        cat = ("<c:cat><c:numRef><c:f>Sheet1!$A$2:$A$%d</c:f><c:numCache><c:formatCode>yyyy\\-mm</c:formatCode><c:ptCount val=\"%d\"/>%s</c:numCache></c:numRef></c:cat>"
               % (n + 1, n, "".join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(self.serials))))
        fmt = "0%" if self.relative else "General"
        sers = ""
        widths = [19050, 12700, 12700]
        colors = [RED, GREY, ORANGE]
        for j, name in enumerate(self.names):
            col = _col_letter(j + 2)
            vals = self.vals[name]
            pts = "".join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(vals) if v is not None)
            sers += (f'<c:ser><c:idx val="{j}"/><c:order val="{j}"/><c:tx><c:strRef><c:f>Sheet1!${col}$1</c:f><c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>{escape(name)}</c:v></c:pt></c:strCache></c:strRef></c:tx>'
                     f'<c:spPr><a:ln w="{widths[j % 3]}" cap="rnd"><a:solidFill><a:srgbClr val="{colors[j % 3]}"/></a:solidFill><a:round/></a:ln></c:spPr><c:marker><c:symbol val="none"/></c:marker>'
                     f'{cat}<c:val><c:numRef><c:f>Sheet1!${col}$2:${col}${n + 1}</c:f><c:numCache><c:formatCode>{fmt}</c:formatCode><c:ptCount val="{n}"/>{pts}</c:numCache></c:numRef></c:val><c:smooth val="0"/></c:ser>')
        lo, hi = min(self.serials), max(self.serials)
        span = max(hi - lo, 1); major = max(30, int(span / 6))
        plot = (f'<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>{sers}'
                '<c:dLbls><c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>'
                '<c:marker val="1"/><c:smooth val="0"/><c:axId val="20001"/><c:axId val="20002"/></c:lineChart>'
                f'<c:dateAx><c:axId val="20001"/><c:scaling><c:orientation val="minMax"/><c:max val="{hi}"/><c:min val="{lo}"/></c:scaling><c:delete val="0"/><c:axPos val="b"/>'
                '<c:numFmt formatCode="yyyy\\-mm" sourceLinked="0"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/>'
                '<c:spPr><a:noFill/><a:ln w="9525" cap="flat" cmpd="sng" algn="ctr"><a:solidFill><a:srgbClr val="4D4D4F"/></a:solidFill><a:round/></a:ln></c:spPr>'
                f'{_txpr(700)}<c:crossAx val="20002"/><c:crosses val="autoZero"/><c:auto val="0"/><c:lblOffset val="100"/><c:baseTimeUnit val="days"/><c:majorUnit val="{major}"/><c:majorTimeUnit val="days"/></c:dateAx>'
                f'<c:valAx><c:axId val="20002"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="l"/>'
                f'<c:numFmt formatCode="{fmt}" sourceLinked="0"/><c:majorTickMark val="out"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
                '<c:spPr><a:noFill/><a:ln><a:solidFill><a:srgbClr val="4D4D4F"/></a:solidFill></a:ln></c:spPr>'
                f'{_txpr(700)}<c:crossAx val="20001"/><c:crosses val="autoZero"/><c:crossBetween val="between"/></c:valAx>')
        legend = f'<c:legend><c:legendPos val="t"/><c:overlay val="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{_txpr(800)}</c:legend>'
        xml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<c:chartSpace {NS}><c:date1904 val="0"/><c:lang val="zh-CN"/><c:roundedCorners val="0"/>'
               f'<c:chart><c:autoTitleDeleted val="1"/><c:plotArea><c:layout/>{plot}<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr></c:plotArea>{legend}'
               '<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart>'
               '<c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>'
               f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr><a:latin typeface="{LATIN}"/><a:ea typeface="{CJK}"/></a:defRPr></a:pPr><a:endParaRPr lang="zh-CN"/></a:p></c:txPr>'
               f'<c:externalData r:id="{xlsx_rid}"><c:autoUpdate val="0"/></c:externalData></c:chartSpace>')
        return xml.encode("utf-8")


# ---------- 单页可编辑 PPT：同一张图、同一份数据，做成 16:9 一页（图 1 配一份） ----------
def chart_to_pptx(chart, path, title, source, org="XX证券研究所"):
    """把 NativeChart 做成一页 PPT：标题（红色加粗）+ 可编辑图表（随图嵌 Excel 数据）+ 资料来源行。
    返回 path。图表对象在 PowerPoint 里可以直接改数据、改样式。"""
    from pptx import Presentation
    from pptx.util import Mm, Pt
    from pptx.dml.color import RGBColor
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.oxml import parse_xml
    prs = Presentation(); prs.slide_width = Mm(338.7); prs.slide_height = Mm(190.5)   # 16:9
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    # 标题
    tb = slide.shapes.add_textbox(Mm(14), Mm(10), Mm(310), Mm(16)); tf = tb.text_frame; tf.word_wrap = True
    pr = tf.paragraphs[0]; run = pr.add_run(); run.text = title
    run.font.size = Pt(22); run.font.bold = True; run.font.color.rgb = RGBColor(0xBC, 0x13, 0x1B); run.font.name = LATIN
    try:
        run.font._element.get_or_add_rPr().set("lang", "zh-CN")
        ea = run.font._element.get_or_add_rPr().makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}ea", {"typeface": CJK})
        run.font._element.get_or_add_rPr().append(ea)
    except Exception:
        pass
    # 红色细线
    ln = slide.shapes.add_connector(1, Mm(14), Mm(27), Mm(324), Mm(27)); ln.line.color.rgb = RGBColor(0xBC, 0x13, 0x1B); ln.line.width = Pt(1.2)
    # 先用 python-pptx 建一个占位图表（拿到图表 part 和嵌入的工作簿），再把 XML 与数据簿整体换成我们的
    cd = CategoryChartData(); cd.categories = chart.x
    names = list(chart.series) + list(getattr(chart, "line_series", {}) or {})
    for n in names:
        cd.add_series(n, (chart.series.get(n) or chart.line_series.get(n)))
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Mm(14), Mm(32), Mm(310), Mm(140), cd)
    cpart = gf.chart.part
    xlsx_part = cpart.chart_workbook.xlsx_part
    xrid = next(rid for rid, rel in cpart.rels.items() if rel.target_part is xlsx_part)
    xlsx_part._blob = chart.workbook_bytes()
    cpart._element = parse_xml(chart.chart_xml(xrid))
    # 资料来源
    sb = slide.shapes.add_textbox(Mm(14), Mm(175), Mm(310), Mm(10)); sp = sb.text_frame.paragraphs[0]; r2 = sp.add_run()
    r2.text = source if str(source).startswith("资料来源") else f"资料来源：{source}，{org}"
    r2.font.size = Pt(11); r2.font.color.rgb = RGBColor(0xBC, 0x13, 0x1B); r2.font.name = LATIN
    prs.save(path)
    return path
