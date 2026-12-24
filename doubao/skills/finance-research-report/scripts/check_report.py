#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付前检查器：对生成的深度报告 .docx（和可选的研究底稿 .xlsx）逐项体检，输出 PASS / WARN / FAIL 清单。

用法：
    python3 scripts/check_report.py <报告.docx> [底稿.xlsx] [--charts charts/]

检查项（与 SKILL.md「交付前 checker」一一对应）：
  1  模板占位符清干净（证券名称/副标题/具体事件/正文内容/风险提示必填/xxxx/分析师姓名 S0XXX…）
  2  字体 eastAsia hint 存在（引号中文渲染）
  3  封面摘要篇幅：合计 550–900 字（放满第一页；过短第一页留白，过长会把财务报表挤到第 3 页）
  4  封面「财务指标」表无空格；附录三大报表+主要财务比率无空格
  5  封面「股票信息」已填（无 xx.xx/xxxxx）；「股价走势」是本公司股价（不是模板样例），没数据则整块删除
  6  标题都是观点句：一二级标题 ≥ 8 字且含「：」或判断词，功能性标题（盈利预测与估值/风险提示/投资逻辑）豁免
  7  图表框：每个图表框有标题与「资料来源：…研究所」收尾；半栏图不单放；图表密度（图表数 / 正文字数）
  8  风险提示 ≥ 3 条且每条含传导机制（含「若」「将」「影响」之一）
  9  底稿（可选）：目录条数 = 图表N + 文字N sheet 数；网站来源行有 URL；无「待补」
 10  图型多样性（可选 --charts 目录）：PNG 文件名里出现的图型 ≥ 6 种、半栏图成对
 12  去 AI 感：套话计数、无数字的段与形容词判断、「我们…」开头句（不限段落长度与并列条数，篇幅只看页数）
 21  AI 腔二：骨架问句进标题、黑字第一句复读红字、「一是二是」排比、作者自白/元话语、句末「这说明」
退出码：有 FAIL 返回 1，否则 0。
"""
import re
import sys
import zipfile
import os

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
RES = []


def rep(level, item, msg):
    RES.append((level, item, msg))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    charts_dir = None
    if "--charts" in sys.argv:
        charts_dir = sys.argv[sys.argv.index("--charts") + 1]
        args = [a for a in args if a != charts_dir]
    if not args:
        print(__doc__); sys.exit(2)
    docx = args[0]; xlsx = args[1] if len(args) > 1 else None
    z = zipfile.ZipFile(docx)
    xml = z.read("word/document.xml").decode("utf8")
    from docx import Document
    doc = Document(docx)
    body = doc.element.body

    def ptext(p):
        return "".join(t.text or "" for t in p.iter(f"{W}t")).strip()

    def tbl_rows(tbl):
        return [[("".join(t.text or "" for t in tc.iter(f"{W}t")).strip()) for tc in tr.findall(f"{W}tc")] for tr in tbl.findall(f"{W}tr")]

    alltxt = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml))

    # 1 占位符
    leftovers = [k for k in ("证券名称（证券代码）", "报告副标题", "具体事件", "正文内容正文内容", "风险提示内容必填", "此处插入图表", "【此处插入图表】")
                 if k in alltxt]
    xx = len(re.findall(r"(?<![A-Za-z])x{4,}(?![A-Za-z])", alltxt))
    rep("FAIL" if leftovers else "PASS", "1 占位符", ("残留：" + "、".join(leftovers)) if leftovers else "模板示例文字已清干净")
    if "S0XXXXXXXXXXX" in alltxt or "分析师姓名" in alltxt:
        rep("WARN", "1 占位符", "封面分析师姓名/执业编号仍是占位（用户没给就保留，交付时说明）")
    if xx:
        rep("WARN", "1 占位符", f"仍有 {xx} 处 xxxx 占位（股票信息/地址/邮编等），用户没给可保留")

    # 2 字体
    hint = xml.count('w:hint="eastAsia"')
    rep("PASS" if hint > 0 else "FAIL", "2 字体", f"eastAsia hint {hint} 处" if hint else "缺 eastAsia hint，引号会渲染成英文窄引号")

    # 3 摘要篇幅
    abs_tc = None
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle")
        if ps is not None and "摘要" in str(ps.get(qn("w:val")) if False else ps.get(W + "val") or ""):
            abs_tc = p.getparent(); break
    if abs_tc is None:
        # 退路：封面第一个大表格里最长的单元格
        first_tbl = next(body.iter(f"{W}tbl"), None)
        if first_tbl is not None:
            cells = list(first_tbl.iter(f"{W}tc")); abs_tc = max(cells, key=lambda c: len("".join(t.text or "" for t in c.iter(f"{W}t")))) if cells else None
    if abs_tc is not None:
        n = len("".join(t.text or "" for t in abs_tc.iter(f"{W}t")))
        lvl = "PASS" if 550 <= n <= 900 else ("WARN" if 450 <= n <= 1050 else "FAIL")
        rep(lvl, "3 封面摘要", f"摘要 {n} 字（目标 550–900：放满第一页又不挤到第二页；第二页应直接是财务报表和主要财务比率）")
    else:
        rep("WARN", "3 封面摘要", "找不到封面摘要格")

    # 4/5 财务表
    tbls = list(body.iter(f"{W}tbl"))
    def find_tbl(keys):
        for t in tbls:
            txt = "".join(x.text or "" for x in t.iter(f"{W}t"))
            if all(k in txt for k in keys) and len(list(t.iter(f"{W}tbl"))) == 1:
                return t
        return None
    cov = find_tbl(["财务指标", "P/E（倍）"])
    if cov is not None:
        rows = tbl_rows(cov); empties = sum(1 for r in rows[1:] for c in r[1:6] if not c)
        rep("PASS" if empties == 0 else "FAIL", "4 封面财务指标表", "已填满" if empties == 0 else f"{empties} 个空格")
    else:
        rep("WARN", "4 封面财务指标表", "找不到表")
    app = find_tbl(["财务报表和主要财务比率", "资产负债表（百万元）"])
    if app is not None:
        rows = tbl_rows(app); empties = 0; total = 0
        heads = ("资产负债表", "利润表", "现金流量表", "主要财务比率", "成长能力", "获利能力", "偿债能力", "营运能力", "每股指标", "估值比率", "会计年度")
        for r in rows:
            for base in (0, 7):
                if len(r) > base + 5 and r[base] and not any(r[base].startswith(h) for h in heads):
                    for j in range(1, 6):
                        total += 1; empties += (not r[base + j])
        lvl = "PASS" if empties == 0 else ("WARN" if empties < total * 0.3 else "FAIL")
        rep(lvl, "4 附录三大报表", f"{total - empties}/{total} 格已填" + ("" if empties == 0 else f"，{empties} 格空着（模板行名要逐行给值）"))
    else:
        rep("WARN", "4 附录三大报表", "找不到表")
    # 5b 封面股价走势：有就必须是本公司的（不能是模板样例「中国建筑 vs 沪深300」），没有数据就应整块删除
    if "股价走势" in alltxt:
        names_in_chart = []
        try:
            cover_tbl = next(t for t in body.iter(f"{W}tbl") if "股价走势" in "".join(x.text or "" for x in t.iter(f"{W}t")))
            for tr in cover_tbl.findall(f"{W}tr"):
                if "".join(x.text or "" for x in tr.iter(f"{W}t")).strip() == "股价走势":
                    nxt = tr.getnext()
                    ch = nxt.find(".//{http://schemas.openxmlformats.org/drawingml/2006/chart}chart") if nxt is not None else None
                    if ch is not None:
                        rid = ch.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                        cx = doc.part.rels[rid].target_part.blob.decode("utf8", "ignore")
                        names_in_chart = re.findall(r"<c:tx>.*?<c:v>([^<]*)</c:v>", cx, re.S)
                    break
        except Exception:
            pass
        if any(n in ("中国建筑", "沪深300") for n in names_in_chart) and not any(n not in ("中国建筑", "沪深300") for n in names_in_chart):
            rep("FAIL", "5 封面股价走势", f"仍是模板样例股价（{'/'.join(names_in_chart)}）：用 set_price_chart 填本公司股价，没有数据就 remove_price_chart")
        elif names_in_chart:
            rep("PASS", "5 封面股价走势", f"已填（{'/'.join(names_in_chart)}）")
        else:
            rep("FAIL", "5 封面股价走势", "有「股价走势」标签但块里没有股价图：有数据用 set_price_chart 填，没有就 remove_price_chart 整块删掉")
    else:
        rep("PASS", "5 封面股价走势", "无股价数据，块已删除")
    stock = find_tbl(["总市值(百万元)", "总股本(百万股)"])
    if stock is not None:
        rows = tbl_rows(stock); ph = sum(1 for r in rows for c in r if re.fullmatch(r"x+(\.x+)?", c or ""))
        rep("PASS" if ph == 0 else "WARN", "5 封面股票信息", "已填" if ph == 0 else f"{ph} 格仍是 xx 占位（用 set_stock_info）")

    # 6 标题观点句
    weak = []
    exempt = ("盈利预测", "估值", "风险提示", "投资逻辑", "投资建议", "股价复盘", "附录", "财务")
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        sty = ""
        try:
            sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception:
            pass
        if "一级标题" in sty or "二级标题" in sty:
            t = ptext(p); core = re.sub(r"^[\d\.、\s]+", "", t)
            if any(e in core for e in exempt):
                continue
            if len(core) < 8 or not (("：" in core) or re.search(r"(有望|将|持续|提升|驱动|领跑|突出|显著|加速|释放|修复|承压|回暖|拐点|第一|龙头|超|增|降|稳|强|高|低|大|新)", core)):
                weak.append(t)
    rep("PASS" if not weak else "WARN", "6 标题观点句", "一二级标题都像判断句" if not weak else "疑似纯标签标题：" + "；".join(weak[:6]))

    # 7 图表框
    fig_tbls = [t for t in tbls if "资料来源" in "".join(x.text or "" for x in t.iter(f"{W}t")) and len(t.findall(f"{W}tr")) == 3]
    # 报告里的「图表N：」编号来自段落样式「图表标题」的自动编号：按正文顺序数这种段，就是 Word 实际显示的编号。
    # 一对半栏图是两段（两个号），数据表的标题也是这种段（占一个号）。底稿「图表N」必须按这个序列对。
    fig_titles = []
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        if "图表标题" in sty:
            t = ptext(p).strip()
            if t and "此处录入标题" not in t:
                fig_titles.append(t)
    bad_src = 0; half_alone = 0; n_imgs = 0
    for t in fig_tbls:
        rows = tbl_rows(t); src = " ".join(rows[2]); title = " ".join(rows[0]).strip()
        if not title or "此处录入标题" in title:
            bad_src += 1
        if not re.search(r"研究所(综合)?(绘制|预测|测算|整理)?(（[^）]*）)?[。]?(注：.*)?$", src.strip()):
            bad_src += 1
        ncell = len(t.findall(f"{W}tr")[1].findall(f"{W}tc"))
        exts = re.findall(r'<wp:extent cx="(\d+)"', xml[xml.find(rows[0][0]) if rows[0][0] else 0:][:200000]) if False else []
    # 半栏/通栏按图表框的内容行格数判断（双格=一对半栏图，单格=通栏）
    half = 0; full = 0; n_imgs = 0
    for t in fig_tbls:
        trs = t.findall(f"{W}tr"); ncell = len(trs[1].findall(f"{W}tc"))
        imgs = len(re.findall(r"<wp:extent ", "".join(__import__("lxml.etree", fromlist=["tostring"]).tostring(trs[1], encoding="unicode").split("\n"))))
        n_imgs += imgs
        if ncell >= 2:
            half += imgs
        else:
            full += imgs
    body_chars = len(alltxt)
    n_native = sum(len(re.findall(r"<c:chart ", __import__("lxml.etree", fromlist=["tostring"]).tostring(t.findall(f"{W}tr")[1], encoding="unicode"))) for t in fig_tbls)
    n_png = n_imgs - n_native
    rep("PASS" if bad_src == 0 else "FAIL", "7 图表框", f"{len(fig_tbls)} 个图表框，{n_imgs} 张图（半栏 {half} / 通栏 {full}；原生可编辑图表 {n_native} / PNG {n_png}）" + ("" if bad_src == 0 else f"；{bad_src} 处标题缺失或来源行未以“研究所”收尾"))
    if n_imgs and n_native < n_png:
        rep("WARN", "7 图表框", f"PNG 图 {n_png} 张多于原生图表 {n_native} 张：数据图应该用 NativeChart（可编辑，行业惯例），PNG 只留给时间轴/结构图/产业链/热力表")
    lone = sum(1 for t in fig_tbls if len(t.findall(f"{W}tr")[1].findall(f"{W}tc")) >= 2 and len(re.findall(r"<wp:extent ", __import__("lxml.etree", fromlist=["tostring"]).tostring(t.findall(f"{W}tr")[1], encoding="unicode"))) == 1)
    if lone:
        rep("WARN", "7 图表框", f"{lone} 个双格图表框只放了一张图（半栏图要成对）")
    density = len(fig_tbls) / max(body_chars / 1600, 1)   # 约 1,600 字 ≈ 1 页
    rep("PASS" if 1.2 <= density <= 3.5 else "WARN", "7 图表密度", f"约 {density:.1f} 个图表/页（目标 1.5–2.5）")

    # 8 风险提示
    # 风险提示正文：取正文里「风险提示」一级标题之后、「免责声明」之前的文字（避开封面摘要与末页声明）
    risk_txt = ""
    paras = list(body.iter(f"{W}p"))
    for i, p in enumerate(paras):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        if "一级标题" in sty and ptext(p).strip().endswith("风险提示"):
            seg = []
            for q in paras[i + 1:]:
                tq = ptext(q)
                if tq.startswith("免责声明") or tq.startswith("分析师声明"): break
                seg.append(tq)
            risk_txt = "\n".join(seg); break
    items = [s for s in re.split(r"[；;]|(?<=。)", risk_txt) if len(s.strip()) > 6]
    mech = sum(1 for s in items if re.search(r"若|将|影响|导致|拖累|承压", s))
    rep("PASS" if len(items) >= 3 and mech >= 3 else "WARN", "8 风险提示", f"约 {len(items)} 条，其中 {mech} 条写了传导机制（目标 ≥3 条且每条写“若…将影响…”）")

    # 9 底稿
    if xlsx:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(xlsx)
            names = wb.sheetnames
            n_sheets = sum(1 for n in names if re.match(r"(图表|文字)\d+$", n))
            toc = wb["目录"] if "目录" in names else None
            n_toc = 0
            if toc:
                for r in toc.iter_rows(min_row=4, values_only=True):
                    if r and r[0] and isinstance(r[0], int): n_toc += 1
            rep("PASS" if n_toc == n_sheets and n_sheets > 0 else "WARN", "9 底稿目录", f"目录 {n_toc} 条 vs 图表/文字 sheet {n_sheets} 个")
            if "事实底稿" in names:
                ws = wb["事实底稿"]; miss = 0; n = 0; daibu = 0
                for r in ws.iter_rows(min_row=2, values_only=True):
                    if not r or not r[0]: continue
                    n += 1
                    if (r[5] == "网站") and not r[7]: miss += 1
                    if any(isinstance(c, str) and "待补" in c for c in r): daibu += 1
                rep("PASS" if miss == 0 and daibu == 0 else "WARN", "9 底稿事实", f"{n} 条事实，网站来源缺 URL {miss} 条，待补截图 {daibu} 条")
            cnt_fig = sum(1 for n in names if n.startswith("图表"))
            rep("PASS" if cnt_fig >= len(fig_titles) else "WARN", "9 底稿覆盖", f"底稿图表 sheet {cnt_fig} 个 vs 报告图表编号 {len(fig_titles)} 个（双图各占一号、数据表和示意图也占号，每个号都要有 sheet）")
            # 图表 sheet 填充密度：来源截图（图片锚在第 30 行以上）、研报成图（30 行以下）、URL、关联事实
            no_shot = no_img = no_url = no_fact = 0
            for n in names:
                if not n.startswith("图表"): continue
                w2 = wb[n]; rows_ = [im.anchor._from.row for im in w2._images]
                native_marker = any(isinstance(c.value, str) and c.value.startswith("研报成图") for row in w2.iter_rows(min_row=1, max_row=14) for c in row)   # 「研报成图：即下方可编辑图表」或「研报成图（示意图）」标签
                if not any(r < 30 for r in rows_): no_shot += 1
                if not native_marker and not any(r >= 30 for r in rows_): no_img += 1     # 报告用原生图表时，底稿里的可编辑图表就是研报成图（同一份 XML），不再要求 PNG
                if (w2["B3"].value == "网站") and not w2["B5"].value: no_url += 1
                if not w2["B7"].value: no_fact += 1
            lvl = "PASS" if (no_shot == 0 and no_img == 0 and no_url == 0) else ("FAIL" if no_shot > cnt_fig * 0.3 else "WARN")
            rep(lvl, "9 底稿图表密度", f"{cnt_fig} 张图表 sheet：缺来源截图 {no_shot}、缺研报成图 {no_img}、网站来源缺 URL {no_url}、未关联事实 {no_fact}（标准见 assets/研究底稿示例.xlsx：全部填满）")
            if "文字" in "".join(names):
                nt = sum(1 for n in names if n.startswith("文字")); nts = sum(1 for n in names if n.startswith("文字") and wb[n]._images)
                rep("PASS" if nts == nt else "WARN", "9 底稿文字", f"{nt} 个测算 sheet，{nts} 个带来源截图")
        except Exception as e:
            rep("WARN", "9 底稿", f"读不了底稿：{e}")

    # 10 图型多样性（按 charts 目录文件名推断）
    if charts_dir and os.path.isdir(charts_dir):
        kinds = {"bar_line": ("rev", "np", "bar", "growth"), "combo": ("combo",), "mix": ("mix", "stack", "struct"), "lines": ("margin", "line", "trend"),
                 "area": ("area",), "hbar": ("share", "rank", "hbar"), "dumbbell": ("dumbbell", "shift"), "pie": ("pie",), "waterfall": ("wf", "waterfall"),
                 "scatter": ("scatter", "val"), "heat": ("heat", "peer"), "timeline": ("timeline", "history"), "structure": ("structure", "equity"), "chain": ("chain",)}
        files = [f.lower() for f in os.listdir(charts_dir) if f.endswith(".png")]
        used = {k for k, keys in kinds.items() if any(any(x in f for x in keys) for f in files)}
        rep("PASS" if len(used) >= 6 else "WARN", "10 图型多样性", f"{len(files)} 张图，按文件名识别出 {len(used)} 种图型：{', '.join(sorted(used))}（目标 ≥6 种，文件名用图型关键词便于识别）")

    # 12 去 AI 感：套话、无数字判断、「我们…」开头句（段落长度、并列条数不做判定，只限页数）
    body_paras = []
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        if "正文内容" in sty:
            t = ptext(p)
            if len(t) > 20: body_paras.append(t)
    cliche = ["综上所述", "值得注意的是", "随着", "的不断发展", "在此背景下", "展望未来", "赋能", "助力", "不难看出", "总的来说", "总而言之", "具有重要意义", "起到关键作用", "有力支撑", "持续优化", "深入推进", "一方面", "另一方面"]
    all_body = "\n".join(body_paras)
    cl_hits = {c: all_body.count(c) for c in cliche if all_body.count(c)}
    n_cl = sum(cl_hits.values())
    long_p = sum(1 for t in body_paras if len(t) > 220)
    avg_len = (sum(len(t) for t in body_paras) / len(body_paras)) if body_paras else 0
    enum_over5 = sum(1 for t in body_paras if re.search(r"[5５][）)]", t) and re.search(r"[6６][）)]", t))
    no_digit = sum(1 for t in body_paras if not re.search(r"\d", t))
    adj = sum(len(re.findall(r"(显著|强劲|持续|广阔|巨大|快速|明显)(?![\d%])", t)) for t in body_paras)
    # 「我们认为/预计/测算…」开头的句子（含摘要）：像 AI 模板，只允许在段落结论句出现一次
    we_re = re.compile(r"(?:^|[。；;！？\n])\s*我们(认为|预计|测算|判断|估计|看好|建议|预期|推算|假设)")
    we_n = sum(len(we_re.findall(t)) for t in body_paras) + (len(we_re.findall("".join(x.text or "" for x in abs_tc.iter(f"{W}t")))) if abs_tc is not None else 0)
    we_dense = sum(1 for t in body_paras if len(we_re.findall(t)) >= 2)
    lvl = "PASS"
    if n_cl >= 8 or (len(body_paras) >= 10 and no_digit / len(body_paras) > 0.5): lvl = "FAIL"
    elif n_cl >= 3 or adj >= 15 or we_n > max(8, len(body_paras) // 3) or we_dense >= 2: lvl = "WARN"
    rep(lvl, "12 去 AI 感", f"正文段 {len(body_paras)} 段，平均 {avg_len:.0f} 字（仅供参考，不判定）；无数字的段 {no_digit} 段；无数字形容词 {adj} 处；套话 {n_cl} 处；「我们认为/预计/测算…」开头句 {we_n} 处（同段两次及以上 {we_dense} 段；上限约每 3 段 1 处）" + (f"（{', '.join(f'{k}×{v}' for k, v in sorted(cl_hits.items(), key=lambda kv: -kv[1])[:6])}）" if cl_hits else ""))

    # 13 观点与论据咬合：红字导语（摘要条 / 正文段加粗导语）不造词；黑字只证明红字；一段不多指标
    JARGON = ["二次加速", "通道", "第二极", "第三极", "第四极", "第五极", "第N极", "军备竞赛", "军备赛", "重估期权", "期权价值", "新范式",
              "奇点", "飞轮", "黄金十年", "风口", "正当时", "开启新篇章", "元年", "拐点已至", "重塑", "颠覆", "赋能", "护航", "破局", "跃迁", "跃进",
              "强者恒强", "星辰大海", "长坡厚雪", "深水区", "护城河",
              "必售", "系统级", "归口", "并行口径", "两套口径", "绝对主体", "跃迁", "增长极", "新边界", "交付单元", "形态升级", "定位演进", "逐级放大", "被低估的占比"]
    COMPARE = ["最快", "最高", "最大", "最低", "第一", "居首", "领先", "快于", "高于", "低于", "超过", "抬升", "提速", "加速", "放缓", "扩大", "收窄",
               "越来越", "变成", "转为", "从可选", "反超", "升至", "降至", "更重要", "更快"]
    METRICS = {"收入": ("收入", "营收", "营业额"), "利润率": ("利润率", "毛利率", "净利率", "EBITA率", "margin"), "利润": ("净利润", "EBITA", "EBITDA", "经营利润"),
               "份额": ("份额", "市占", "占有率"), "估值": ("估值", "PE", "PS", "EV/", "DCF", "SOTP", "目标价", "上行"), "资本开支": ("capex", "资本开支", "投入"),
               "用户": ("用户", "客户数", "订阅"), "价格": ("价格", "定价", "降价", "提价")}
    units = []   # (where, lead, body)
    # 摘要条：以加粗红字开头的段
    if abs_tc is not None:
        for p in abs_tc.iter(f"{W}p"):
            runs = p.findall(f"{W}r"); lead = ""; rest = ""
            for r in runs:
                t = "".join(x.text or "" for x in r.iter(f"{W}t")); rpr = r.find(f"{W}rPr")
                bold = rpr is not None and rpr.find(f"{W}b") is not None
                red = rpr is not None and rpr.find(f"{W}color") is not None and (rpr.find(f"{W}color").get(W + "val") or "").upper() == "BC131B"
                if (bold or red) and not rest: lead += t
                else: rest += t
            if len(lead) >= 6 and len(rest) >= 20: units.append(("摘要", lead.strip("：: "), rest))
    # 正文段：第一个加粗 run 为导语
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        if "正文内容" not in sty: continue
        lead = ""; rest = ""
        for r in p.findall(f"{W}r"):
            t = "".join(x.text or "" for x in r.iter(f"{W}t")); rpr = r.find(f"{W}rPr")
            bold = rpr is not None and rpr.find(f"{W}b") is not None
            if bold and not rest: lead += t
            else: rest += t
        if len(lead) >= 8 and len(rest) >= 40: units.append(("正文", lead.strip("：: "), rest))
    jar = []; nocmp = []; hop = []; nolink = []
    for where, lead, rest in units:
        hit = [j for j in JARGON if j in lead]
        if hit: jar.append(f"{where}「{lead[:18]}…」含 {'/'.join(hit)}")
        if any(c in lead for c in COMPARE):
            pct = len(re.findall(r"[+-]?\d+(?:\.\d+)?%", rest)); nums = len(re.findall(r"\d", rest))
            if pct < 2 and nums < 6: nocmp.append(f"{where}「{lead[:18]}…」有比较词但黑字缺对比数字")
        kinds = {k for k, keys in METRICS.items() if any(x in rest for x in keys)}
        if len(kinds) >= 4: hop.append(f"{where}「{lead[:18]}…」一段讲了 {len(kinds)} 类指标（{'、'.join(sorted(kinds))}）")
        stop = {"我们", "公司", "认为", "预计", "有望", "正在", "已经", "进入", "成为", "业务", "行业", "市场", "一条", "主线", "同时", "但是", "因此", "对于", "通过", "以及", "是指", "可以", "需要"}
        han = re.sub(r"[^\u4e00-\u9fff]", " ", lead)
        bigrams = {w[i:i + 2] for w in han.split() for i in range(len(w) - 1)} - stop
        latin = set(re.findall(r"[A-Za-z]{3,}", lead))
        toks = bigrams | latin
        if toks and not any(t in rest for t in toks): nolink.append(f"{where}「{lead[:18]}…」黑字没有出现红字里的任何关键词")
    n_issue = len(jar) + len(nocmp) + len(hop) + len(nolink)
    lvl = "PASS" if n_issue == 0 else ("FAIL" if (len(jar) >= 2 or len(hop) >= 2 or n_issue >= 5) else "WARN")
    detail = "；".join((jar + nocmp + hop + nolink)[:6])
    rep(lvl, "13 观点与论据咬合", f"检查 {len(units)} 个红字+黑字单元：自造词 {len(jar)}、比较词无对比数字 {len(nocmp)}、一段多指标 {len(hop)}、黑字与红字脱节 {len(nolink)}" + (f"。{detail}" if detail else "。红字是大白话判断，黑字都在证明它"))

    # 14 加粗用量：每段只有段首一句粗体；加粗的是结论不是数据
    JUDGE = ("认为", "预计", "有望", "并不", "不贵", "便宜", "空间", "领先", "最", "将", "已", "仍", "或", "可能", "说明", "意味", "显示", "因", "所以", "但", "好于", "差于", "高于", "低于", "快于", "慢于", "足够", "不足", "过高", "过低", "合理")
    tot_chars = bold_chars = 0; n_body = n_lead = 0; long_lead = []; data_lead = []; all_bold = []; mid_bold = []
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        if "正文内容" not in sty: continue
        segs = []
        for r in p.findall(f"{W}r"):
            t = "".join(x.text or "" for x in r.iter(f"{W}t")); rpr = r.find(f"{W}rPr")
            if t: segs.append((rpr is not None and rpr.find(f"{W}b") is not None, t))
        full = "".join(t for _, t in segs)
        if len(full.strip()) < 20: continue
        n_body += 1; tot_chars += len(full); bc = sum(len(t) for b, t in segs if b); bold_chars += bc
        lead = ""; started = False; mid = 0
        for b, t in segs:
            if b and not started: lead += t
            elif not b: started = True
            elif b and started and t.strip(): mid += 1
        if lead.strip():
            n_lead += 1; L = lead.strip()
            if len(L) > 60: long_lead.append(L[:24] + "…")
            nums = len(re.findall(r"\d+(?:[.,]\d+)?", L))
            if (nums >= 4 or "；" in L or L.count("、") >= 3) and not any(j in L for j in JUDGE): data_lead.append(L[:24] + "…")
        if bc >= len(full) * 0.9: all_bold.append(full[:24] + "…")
        if mid: mid_bold.append(full[:24] + "…")
    ratio = bold_chars / tot_chars if tot_chars else 0
    n_issue = len(long_lead) + len(data_lead) + len(all_bold) + len(mid_bold)
    lvl = "PASS" if n_issue == 0 and ratio <= 0.35 else ("FAIL" if (len(data_lead) >= 2 or len(all_bold) >= 2 or ratio > 0.45) else "WARN")
    detail = "；".join(([f"导语像数据清单：{x}" for x in data_lead] + [f"导语超 60 字：{x}" for x in long_lead] + [f"整段全粗：{x}" for x in all_bold] + [f"段中还有粗体：{x}" for x in mid_bold])[:6])
    rep(lvl, "14 加粗用量", f"正文 {n_body} 段，{n_lead} 段有段首加粗导语，粗体占正文字数 {ratio:.0%}（目标 ≤35%）；导语像数据清单 {len(data_lead)} 段，导语超 60 字 {len(long_lead)} 段，整段全粗 {len(all_bold)} 段，段中还有粗体 {len(mid_bold)} 段" + (f"。{detail}" if detail else "。加粗只在段首一句，且都是结论"))

    # ---------- 15–20：财年说明、发展历程分段、财务四图等六项 ----------
    body_all = "".join(ptext(p) + "\n" for p in body.iter(f"{W}p"))
    # fig_titles 已在第 7 项按「图表标题」样式段落顺序取得（= Word 显示的图表 N 序列）

    # 15 财年说明：正文大量 FY 口径（海外公司）却没有一句财年截止说明
    n_fy = len(re.findall(r"FY\s?20\d\d|FY\d\d", alltxt))
    has_note = bool(re.search(r"财年[^。；\n]{0,20}(截止|截至|止于|结束|为每年|指)|财政年度[^。；\n]{0,20}(截止|截至|止于|结束)", alltxt))
    if n_fy >= 5:
        rep("PASS" if has_note else "WARN", "15 财年说明", f"正文出现 FY 口径 {n_fy} 次，" + ("已有财年截止说明" if has_note else "没有说明财年截止月份：在摘要第一条末尾或封面脚注加一句「注：XX 财年截止于每年 M 月底，FYxxxx 指……」"))
    else:
        rep("PASS", "15 财年说明", "正文未用 FY 口径，按自然年，无需说明")

    # 16 发展历程真分段：说了分 N 个阶段，就要有 N 组起止年份；时间轴图标题带「阶段」
    body_paras_all = [ptext(p) for p in body.iter(f"{W}p")]
    m = None; near = ""
    for pi, pt_ in enumerate(body_paras_all):
        m = re.search(r"(分为|分成|可分|划分为|经历)?\s*([二三四五2-5])\s*(个|大)?阶段", pt_)
        if m:
            near = "\n".join(body_paras_all[pi:pi + 6]); break      # 只看说「分 N 个阶段」的那一段和后面五段
    cn = {"二": 2, "三": 3, "四": 4, "五": 5, "2": 2, "3": 3, "4": 4, "5": 5}
    if m:
        N = cn.get(m.group(2), 3)
        spans = re.findall(r"(19|20)\d{2}\s*[-–—~至]\s*((19|20)\d{2}|今|至今|现在)", near)
        stage_words = len(re.findall(r"第[一二三四五]阶段|[①②③④⑤]|[1-5]）\s*(19|20)\d{2}", near))
        ok = len(spans) >= N or stage_words >= N
        has_tl = any(("历程" in t or "时间轴" in t) for t in fig_titles)
        tl_ok = any(("历程" in t or "时间轴" in t) and "阶段" in t for t in fig_titles)
        lvl = "PASS" if (ok and (tl_ok or not has_tl)) else "WARN"
        rep(lvl, "16 发展历程真分段", f"正文说分 {N} 个阶段，找到 {len(spans)} 组起止年份 / {stage_words} 处阶段编号" + ("" if ok else "：每个阶段要写起止年份、划分依据、关键节点") + ("；时间轴图标题含「阶段」" if tl_ok else "；时间轴图标题未体现分阶段（charts.timeline 用 stages= 画泳道，标题写「发展历程（N 个阶段）」）"))
    else:
        rep("PASS", "16 发展历程真分段", "正文未使用「分 N 个阶段」的说法")

    # 17 财务分析四图：收入及增速 / 毛利率 / 费用率 / 净利率（净利润）
    ft = " | ".join(fig_titles)
    need = {"收入及增速": r"(收入|营收).{0,12}(增速|YOY|同比)", "毛利率": r"毛利率", "费用率": r"费用率|三费|销售费用|研发费用|管理费用", "净利率或净利润": r"净利率|净利润|归母"}
    miss = [k for k, rx in need.items() if not re.search(rx, ft)]
    rep("PASS" if not miss else ("WARN" if len(miss) <= 1 else "FAIL"), "17 财务分析四图", ("收入及增速、毛利率、费用率、净利率四张图都有" if not miss else f"缺 {len(miss)} 张：{'、'.join(miss)}。财务分析节固定四段四图，按利润表自上而下拆"))

    # 18 图表命名通用 + 单位用亿
    bad_names = [t for t in fig_titles if re.search(r"[一二三四五六七八九十\d]大(平台|分部|板块|业务线|产品线|市场)", t)]
    million_titles = [t for t in fig_titles if re.search(r"百万", t)]
    big_in_titles = sum(1 for t in fig_titles if re.search(r"百万", t) and re.search(r"\d{3},\d{3}", body_all))
    issues = []
    if bad_names: issues.append(f"{len(bad_names)} 个标题用了公司自造分类名（改成分业务收入 / 分产品收入等通用名）：" + "；".join(x[:20] for x in bad_names[:3]))
    if million_titles and re.search(r"\d{3},\d{3}", body_all): issues.append(f"{len(million_titles)} 个图用百万口径且正文出现六位以上数字：大数请换成亿，正文 / 图 / 底稿一致")
    rep("PASS" if not issues else "WARN", "18 图表命名与单位", "；".join(issues) if issues else "图表标题用的是通用名，单位合理")

    # 19 底稿图表编号 = 报告图表编号；底稿行名不带「活公式」
    if xlsx:
        try:
            import openpyxl as _ox
            wb2 = _ox.load_workbook(xlsx, read_only=True)
            toc_names = {}
            if "目录" in wb2.sheetnames:
                for r in wb2["目录"].iter_rows(min_row=4, values_only=True):
                    if r and r[2] and isinstance(r[2], str):
                        mm = re.match(r"图表(\d+)[：:]\s*(.+)", r[2].strip())
                        if mm: toc_names[int(mm.group(1))] = mm.group(2).strip()
            def norm(x): return re.sub(r"[（(].*?[)）]|[\s：:，,、/%％]|单位.*$", "", x)
            mism = []
            for no, nm in sorted(toc_names.items()):
                if no <= len(fig_titles):
                    rt = fig_titles[no - 1]
                    a, b = norm(nm), norm(rt)
                    if not (a and b and (a[:6] in b or b[:6] in a or len(set(a) & set(b)) >= max(4, min(len(a), len(b)) * 0.5))):
                        mism.append(f"图表{no}：底稿「{nm[:16]}」≠ 报告「{rt[:16]}」")
                else:
                    mism.append(f"图表{no}：报告里没有第 {no} 个图表编号")
            huo = 0
            for sh in wb2.sheetnames:
                if re.match(r"(图表|文字)\d+$", sh):
                    for r in wb2[sh].iter_rows(min_row=1, max_row=60, values_only=True):
                        huo += sum(1 for c in r if isinstance(c, str) and "活公式" in c and not c.startswith("注"))
            n_diag = sum(1 for t in fig_titles if re.search(r"历程|时间轴|股权|组织|产业链|结构图", t))
            lvl = "PASS" if (not mism and huo == 0) else ("FAIL" if len(mism) >= 3 else "WARN")
            if len(toc_names) < len(fig_titles):
                mism.extend(f"图表{no}：报告有「{fig_titles[no - 1][:16]}」但底稿没有这个 sheet" for no in range(1, len(fig_titles) + 1) if no not in toc_names)
            rep(lvl if not mism else ("FAIL" if len(mism) >= 3 else "WARN"), "19 底稿编号对齐", f"底稿目录 {len(toc_names)} 个图表 vs 报告 {len(fig_titles)} 个图表编号（按「图表标题」样式段数，双图各占一号、数据表与示意图也占号），编号对不上 {len(mism)} 处，行名带「活公式」{huo} 处" + (("。" + "；".join(mism[:4])) if mism else "") + ("" if n_diag == 0 else f"；报告有 {n_diag} 张示意图，它们也要占号并有 sheet"))
        except Exception as e:
            rep("WARN", "19 底稿编号对齐", f"读不了底稿：{e}")

    # 20 投资框架完整性（买方手册一票否决项）
    frame = {
        "一致预期 / 预期差": r"一致预期|市场预期|市场一致|预期差|市场认为",
        "三情景": r"(悲观|乐观).{0,30}(情景|情形|假设)|(bear|bull)\s*case|三种情景|三情景",
        "估值三层（历史区间 + 可比 + DCF/SOTP）": None,
        "股价隐含假设": r"隐含|反向(DCF|估值)|已经反映|price[- ]?in|终局利润|L/E3",
        "催化剂": r"催化",
        "证伪信号 / 推翻条件": r"证伪|推翻|失效|若.{0,20}则(重新|调整|下调)|核心假设",
    }
    missing = []
    for k, rx in frame.items():
        if rx is None:
            hist = bool(re.search(r"历史.{0,6}(区间|分位|中枢|均值)|过去.{0,4}年.{0,8}(PE|估值).{0,10}区间", body_all))
            peer = bool(re.search(r"可比公司|同业.{0,6}(估值|PE|PB)|peer", body_all, re.I))
            fund = bool(re.search(r"DCF|SOTP|分部估值|现金流折现|NAV", body_all))
            if not (hist and peer and fund): missing.append(k + f"（历史{'✓' if hist else '✗'} 可比{'✓' if peer else '✗'} 绝对{'✓' if fund else '✗'}）")
        elif not re.search(rx, body_all, re.I):
            missing.append(k)
    rep("PASS" if not missing else ("FAIL" if len(missing) >= 3 else "WARN"), "20 投资框架完整性", ("一致预期、三情景、估值三层、股价隐含假设、催化剂、证伪信号都有" if not missing else f"缺 {len(missing)} 项：{'；'.join(missing)}（买方手册的一票否决项，见 research-framework.md 第十八节）"))

    # 21 AI 腔二：骨架问句进标题、黑字复读红字、「一是二是」排比、作者自白/元话语、句末「这说明」总结
    import difflib as _dl
    def _sim(a, b):
        a = re.sub(r"[\s，。；：、（）()\d.%,]", "", a); b = re.sub(r"[\s，。；：、（）()\d.%,]", "", b)
        return _dl.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0
    SKQ = re.compile(r"(做什么|是什么|卖什么|是谁|怎么赚钱|如何|为什么|在哪里|看什么|有哪些)的?[：:？?]")
    META = re.compile(r"(先讲清楚|先说清楚|先讲是什么|需要说明的是|需要说明证据|需要强调|需要区分|需要指出|证据边界|本节不|本章|本报告(?:不|只|将|用|替|中)|报告只能|报告不写|只能作参考|示意结构|非权威|这一估值最依赖|综上所述|下面(?:我们|将|分别)|以下几点|首先要说明)")
    TAIL = re.compile(r"(这说明|这意味着|这反映|这正是|这恰恰|本身就是.{0,6}证据|可以看出|不难看出)")
    skq = []; dup = []; nodig = []; enum = []; meta = []; tails = 0; n_para = 0; nth = 0
    for p in body.iter(f"{W}p"):
        ps = p.find(f"{W}pPr/{W}pStyle"); v = ps.get(W + "val") if ps is not None else ""
        try: sty = doc.styles.element.get_by_id(v).name_val if v else ""
        except Exception: sty = ""
        t = ptext(p).strip()
        if ("一级标题" in sty or "二级标题" in sty) and t:
            head = t.split("：")[0] if "：" in t else t
            if SKQ.search(head + "："): skq.append(t[:28])
        if "正文内容" in sty and len(t) > 20:
            n_para += 1
            lead = ""; rest = ""
            for r in p.findall(f"{W}r"):
                x = "".join(y.text or "" for y in r.iter(f"{W}t")); rpr = r.find(f"{W}rPr")
                bold = rpr is not None and rpr.find(f"{W}b") is not None
                if bold and not rest: lead += x
                else: rest += x
            first = re.split(r"[。！？；]", rest.strip(), 1)[0]
            if len(lead) >= 8 and len(first) >= 10 and _sim(lead, first) >= 0.55: dup.append(lead[:22])
            elif len(lead) >= 8 and len(first) >= 12 and not re.search(r"\d", first) and not re.search(r"\d", lead): nodig.append(first[:22])
            if len(re.findall(r"(?:^|[。；，：])\s*[一二三四五六]是", rest)) >= 3: enum.append(rest[:22])
            if re.match(r"第[一二三四五]个?(?:假设|阶段|段|层|条|点)?是", rest.strip()) and lead and re.match(r"第[一二三四五]个?(?:假设|阶段|段|层|条|点)?是", lead.strip()): nth += 1
            m = META.search(rest)
            if m: meta.append(m.group(0))
            tails += len(TAIL.findall(rest))
    tail_ratio = tails / max(n_para, 1)
    lvl = "PASS"
    if skq or len(dup) >= 3 or len(meta) >= 3 or len(enum) >= 3: lvl = "FAIL"
    elif dup or meta or enum or nth or tail_ratio > 0.3 or len(nodig) >= 3: lvl = "WARN"
    rep(lvl, "21 AI 腔二：骨架标签/复读/排比/元话语", f"骨架问句进标题 {len(skq)} 处；黑字第一句复读红字 {len(dup)} 段（另有 {len(nodig)} 段黑字第一句是无数字的结论句，疑似换说法复读）；「一是二是」排比 {len(enum)} 段；「第N个X是」红黑同款 {nth} 段；作者自白/元话语 {len(meta)} 处；句末「这说明/这意味着」{tails} 处（{tail_ratio:.0%} 的段）" + ("。" + "；".join(([f"标题「{x}」" for x in skq[:2]] + [f"复读「{x}…」" for x in dup[:3]] + [f"元话语「{x}」" for x in meta[:3]] + [f"排比「{x}…」" for x in enum[:2]])[:8]) if lvl != "PASS" else "。标题是判断句，黑字直接上证据，没有编号排比与作者自白"))

    order = {"FAIL": 0, "WARN": 1, "PASS": 2}
    print(f"交付前检查：{docx}" + (f" + {xlsx}" if xlsx else ""))
    for lvl, item, msg in sorted(RES, key=lambda r: (order[r[0]], r[1])):
        print(f"  [{lvl}] {item}：{msg}")
    nf = sum(1 for r in RES if r[0] == "FAIL"); nw = sum(1 for r in RES if r[0] == "WARN")
    print(f"结果：FAIL {nf}，WARN {nw}，PASS {len(RES) - nf - nw}。" + ("有 FAIL，不能交付。" if nf else "可以交付（WARN 逐条看一眼）。"))
    sys.exit(1 if nf else 0)


if __name__ == "__main__":
    main()
