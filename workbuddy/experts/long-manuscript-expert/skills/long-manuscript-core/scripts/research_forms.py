"""Render role-specific working files from the same reviewed evidence selection."""
import csv
from decimal import Decimal
from html import escape
from io import BytesIO, StringIO
from urllib.parse import quote
import re
import research_signoff
from research_numbers import price_boundary

FORMS = {
    "investment": ("自选股跟踪卡", "披露对照表", ["披露期间或原文位置", "指标与口径", "前次判断或当前预期", "什么情况会改判", "下次查哪项披露"], "本期实际披露"),
    "feasibility": ("技术可研决策单", "可复跑试验单", ["用例与候选方案", "输入与前提", "复跑动作", "通过条件", "停止或回退条件"], "实际结果与版本"),
    "fieldwork": ("用户调研走访包", "分组访谈记录", ["目标用户及分组", "竞争解释", "中性首问", "观察行为或索取原件", "什么观察会推翻解释"], "原话、观察与后续"),
}
TRACK_GUIDANCE = {
    "investment": "分列签约额、扣退订后的本期情景及确认收入，按同口径比较。单批验收延后只证实该批的时间变化；整体需求是否放缓作为待证假设，留待多批订单、出货与验收披露验证。普通自选股跟踪只写会改变判断的披露与验证条件。需要仓位讨论时由读者另提。",
    "feasibility": "选出原件中的事实、计划和明确决定。只写拟请会场决定是否试样时，试样仍待决定。给试验、验收、放行和采购分别核权限。各项按表中项目名续填，责任人、日期、未有依据的库存与阈值留待补。试验开裂率用本组开裂袋数除以本组实际检验袋数。历史退回率用同期同批退回袋数除以同期同批发货袋数。两组分开填，缺哪组分母就只列该组袋数。开裂比较须用相同取样与检验口径。",
    "fieldwork": "同一观察窗里先分未尝试、已尝试、收到完成提示；收到提示者是否实际取得并使用文件还要问。群昵称没与账号对上时，各组是否有人留言均待核。一般性好评保留原话。直接交自愿参加的邀请和中性问题；回访后才记结果。",
}
STYLE = """
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;background:#f4f4ed;color:#142b2b;font:16px/1.65 'PingFang SC','Microsoft YaHei',sans-serif}
main{max-width:1040px;margin:auto;padding:3rem clamp(18px,5vw,62px)}header{border-top:6px solid #14746c;padding:1.4rem 0}
small{color:#326c68;font-weight:bold}h1{font-size:clamp(1.9rem,4vw,3rem);line-height:1.2;margin:.4em 0}h2{font-size:1.25rem;margin:1.6em 0 .6em}
.lead{font-size:1.24rem;border-left:4px solid #14746c;padding:.35em 1em;background:white}section,details{margin-bottom:1rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:.8rem}article{background:white;padding:1rem;border:1px solid #cfdbd6;border-radius:6px;overflow-wrap:anywhere}
h3{font-size:1.1rem;margin:0 0 .75rem}dl,dd{margin:0}dt{font-size:.83rem;color:#3f6861;font-weight:bold}dd{margin-bottom:.6rem}a{color:#105e64}li{margin:.5em 0}blockquote{margin:.2em 0;color:#334b49}input{font:inherit;width:6em}output{font-weight:bold}
@media print{body{background:white;font-size:11pt}main{padding:0}article{break-inside:avoid}details>*{display:block}@page{size:A4;margin:18mm}}
"""


def refs(ids):
    return " ".join('<a href="#s' + str(i) + '">〔' + str(i) + '〕</a>' for i in ids)


def source_label(source):
    label = source.get("label") or source.get("file") or source.get("url")
    kind = source.get("source_kind")
    if kind in {"unconfirmed_summary", "previous_summary"}:
        return label + "（整理说明，用户原话待核）"
    if kind == "user_sentences":
        return label + "（已与本轮用户原句核对）"
    return label


def reader_next_action(data):
    action = data["next"]
    if data["track"] != "fieldwork" or data["audience"] != "internal":
        return action

    # Only rewrite the desk's own operation in an authored instruction. Research
    # about a tool, and quoted evidence from an interview, stay verbatim.
    def describe_entry(match):
        if any(match.group().strip() in source.get("quote", "") for source in data.get("sources", ())):
            return match.group()
        if match.group("binding") or match.group("arguments") or not re.match(
                r"(?:逐字|如实|把|将|在|为|按|填|写|记|补录|登记|留存)", action[match.end():]):
            return "把原话填进表中对应行"
        return ""

    operator = r"(?:使用|调用|运行|执行|通过|借助|用)"
    qualified = r"(?:research_desk(?:\.py)?[ \t]+record)(?![a-zA-Z0-9_])"
    bare = r"record(?=`?[ \t]*(?:子?命令|绑定|逐字|如实|填|写|记入|补录|登记|把|将|在|--))"
    command = (rf"(?:{operator}[ \t]*)?`?{qualified}|(?:{operator}[ \t]*`?{bare})")
    return re.sub(
        rf"(?:{command})`?[ \t]*(?:子?命令[ \t]*)?"
        r"(?P<binding>绑定(?:到|至)?(?:表中)?(?:对应|相应)行)?"
        r"(?P<arguments>--[a-z-]+[^，。；！？\n]*)?",
        describe_entry, action,
    )


def check_trial_rates(data):
    """Check authored trial instructions while keeping the supplied evidence verbatim."""
    instructions = [data["next"], *(cell for row in data["rows"] for cell in row["cells"])]
    for instruction in instructions:
        for sentence in re.split(r"[。！？；;\n]", instruction):
            if not (re.search(r"实检|受检|实际检验|抽检", sentence) and re.search(r"发货|出货|退回", sentence)):
                continue
            merge = re.search(r"(?:合并|相加|加总|合计|混用).{0,12}(?:比例|分母|退回率|开裂率|不良率|发生率)", sentence)
            if merge and not re.search(r"(?:不|勿|禁止|避免|切忌|分开|分别|\bno\b)[^，,。；;]{0,12}$", sentence[:merge.start()]):
                raise ValueError("请分别计算试验开裂率和历史退回率。本组开裂袋数除以本组实检袋数，历史退回袋数除以同期同批发货袋数。")


def receipt_rows(signoff):
    for row in signoff["records"]:
        for evidence in row["evidence"]:
            yield (row["item"], row["status"], evidence["quote"], evidence["file"] + " " + evidence["at"])


def outreach_rows(outreach):
    return [["邀请", outreach["invitation"]], *[
        [f"问题 {i}", question] for i, question in enumerate(outreach["questions"], 1)]]


GENERIC_COMMENT = re.compile(r"(?:感觉|看着|用着|用起来|总体|整体|还算|还)?[挺蛮很比较还真太]*(?:顺手|好用|方便|不错|满意|流畅)[啊呀吧的多了！!。]*")
RESEARCH_STEPS = re.compile(r"预览|导出|下载|支付|注册|登录|下单")


def quoted_feedback(data):
    return list(dict.fromkeys(v.strip() for s in data["sources"]
                             for v in re.findall(r'[“「"]([^”」"\n]+)[”」"]', s["quote"])))


def confirmed_step(comment, step, data):
    link = re.escape(comment) + r"[”」\"]?[，,：:\s]*(?:当时)?(?:指的是|说的是|是指|指的就是|专指)“?" + re.escape(step)
    return any(re.search(link, source["quote"]) for source in data["sources"])


UNLINKED_CHANNELS = re.compile(
    r"(?:群昵称|群名片|群成员|群里发言者|留言者|发言者|群聊身份|昵称)"
    r"[^。；，\n]{0,26}(?:还没|尚未|未能|未|没法|没有|无法|不能)[^。；，\n]{0,8}"
    r"(?:对到|对上|对应|映射|关联|匹配|对齐|核对)"
    r"|(?:账号|账户|账户身份)[^。；，\n]{0,14}(?:还没|尚未|未能|无法|没有)"
    r"[^。；，\n]{0,8}(?:与|和|跟)?(?:群昵称|昵称|发言者)[^。；，\n]{0,8}(?:对应|核对|关联|匹配)"
)


def channel_boundary(data):
    if any(UNLINKED_CHANNELS.search(s["quote"]) for s in data["sources"]):
        return "群昵称与行为记录尚未核对，各组是否有人留言须另找依据。可按自愿报名者自述的经历分组。"
    return ""


def feedback_note(data):
    if data["track"] != "fieldwork":
        return ""
    comments = quoted_feedback(data)
    unresolved = [v for v in comments if GENERIC_COMMENT.fullmatch(v) and not any(
        confirmed_step(v, step, data) for source in data["sources"] for step in RESEARCH_STEPS.findall(source["quote"]))]
    boundary = channel_boundary(data)
    if not unresolved:
        return boundary
    named = [v for v in comments if len(set(RESEARCH_STEPS.findall(v))) == 1]
    words = [f"“{v}”没有点名操作环节，须向原发言人确认。" for v in unresolved[:3]]
    words.extend(f"“{v}”明确提到{RESEARCH_STEPS.search(v).group()}。" for v in named[:2])
    return "".join(words) + boundary


def working_headers(data):
    if data.get("trial_record", {}).get("schema") == "paper.file-trial.v1":
        return ["试验项目", "材料状态与待核前提", "记录或核对方法", "判定依据与适用范围", "暂停或待判处理"]
    return FORMS[data["track"]][2]


def render_html(data, originals=None, signoff=None, working_file=None):
    kind, _, headers, _ = FORMS[data["track"]]
    headers = working_headers(data)
    esc = escape
    summary = data["summary"]
    feedback = feedback_note(data)
    update = data.get("observation_update", {})
    new_fact = ""
    if update and update.get("source") in {i for r in data["rows"] for i in r.get("observations", [])}:
        i = update["source"]
        new_fact = ('<h2>本次补录</h2><p class="lead">' + esc(update["row"]) + ' · ' +
                    esc(data["sources"][i-1]["quote"]) + refs([i]) + '</p>')
    judgment_heading = "补录前的判断" if new_fact and summary["text"] == update.get("previous_judgment") else "当前判断"
    limit_heading = "补录前的边界" if new_fact and data["limit"] == update.get("previous_limit") else "判断的边界"
    action_heading = "补录前的计划" if new_fact and data["next"] == update.get("previous_next") else "下一步"
    receipt_section = ""
    if signoff:
        lead = research_signoff.summary(signoff["records"], signoff["runs"], signoff["tasksWithRuns"])
        receipt_section = ('<section><h2>签收明细</h2><p>' + '<br>'.join(esc(t) for t in lead.splitlines())
                           + '</p><dl>' + ''.join('<dt>' + esc(code) + ' · ' + esc(status) + '</dt><dd>'
                           + esc(line) + '（' + esc(source) + '）</dd>'
                           for code, status, line, source in receipt_rows(signoff)) + '</dl><h2>下一班按任务号处理</h2><ul>'
                           + ''.join('<li>' + esc(line) + '</li>' for line in research_signoff.handoff_lines(signoff["records"]))
                           + '</ul></section>')
    out = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>',
           esc(data["title"]), '</title><style>', STYLE, '</style><main><header><small>', kind, ' · ',
           "对外选件" if data["audience"] == "client" else "内部研究",
           '</small><h1>', esc(data["title"]), '</h1>', receipt_section, new_fact,
           '<h2>' + judgment_heading + '</h2>' if new_fact else '', '<p class="lead">', esc(summary["text"]),
           refs(summary["refs"]), '</p>', '<p>' + esc(feedback) + '</p>' if feedback else '',
           '</header><section><h2>', limit_heading, '</h2><p>', esc(data["limit"]),
           '</p><h2>', action_heading, '</h2><p>', esc(reader_next_action(data)), '</p></section><section><h2>', FORMS[data["track"]][1],
           '</h2><div class="cards">']
    if data.get("trial_record") and working_file:
        out.extend(['<p><a href="', quote(working_file), '">打开本版可填写试验表</a>。按首列项目名记录。已手填的结果请看工作表末栏。</p>'])
    for row in data["rows"]:
        cells = row["cells"]
        out.extend(['<article><h3>', esc(cells[0]), '</h3><dl>'])
        for key, value in zip(headers[1:], cells[1:]):
            out.extend(['<dt>', key, '</dt><dd>', esc(value), '</dd>'])
        for index in row.get("observations", []):
            out.extend(['<dt>', FORMS[data["track"]][3], '</dt><dd>', esc(data["sources"][index-1]["quote"]),
                        refs([index]), '</dd>'])
        out.extend(['</dl>', refs(row["refs"]), '</article>'])
    out.append('</div></section>')
    if outreach := data.get("outreach"):
        out.extend(['<section><h2>在线访谈邀请</h2><p>', esc(outreach["invitation"]), '</p><h2>可以直接发的问题</h2><ol>'])
        out.extend('<li>' + esc(question) + '</li>' for question in outreach["questions"])
        out.append('</ol></section>')
    if data.get("scenario"):
        m = data["scenario"]
        price, units, cost = [Decimal(str(m[k])) for k in ("price", "units", "cost")]
        fmt = lambda v: format(v, "f")
        out.extend(['<section><h2>调单价看本批余额</h2><p>', esc(price_boundary(m)["text"]), '</p><p>按 ', fmt(units), ' 个计量单位 × 单价 − 整批成本 ',
                    fmt(cost), '，单位为', esc(m["currency"]), '。', refs(m["refs"]), '</p><label>单价 <input id="price" type="number" min="0" step="any" value="',
                    fmt(price), '"></label>　余额 <output id="balance">', fmt(units * price - cost), '</output>',
                    '<script>document.getElementById("price").oninput=function(){document.getElementById("balance").textContent=this.value!==""&&this.validity.valid?(this.valueAsNumber*',
                    fmt(units), '-', fmt(cost), ').toLocaleString("zh-CN",{maximumFractionDigits:4}):"请核对输入"}</script></section>'])
    out.append('<section><h2>回到出处</h2><ol>')
    for index, source in enumerate(data["sources"], 1):
        label = esc(source_label(source))
        if source.get("url"):
            label = '<a rel="noreferrer" href="' + esc(source["url"], quote=True) + '">' + label + '</a>'
        elif data["audience"] == "internal" and originals:
            label = '<a href="../../' + quote(originals[source["file"]], safe="/") + '">' + label + '</a>'
        out.extend(['<li id="s', str(index), '">', label, ' · ', esc(source["at"]), '<blockquote>',
                    esc(source["quote"]), '</blockquote></li>'])
    out.append('</ol></section></main></html>')
    return "".join(out).encode()


def field_observations(data, row):
    lines = []
    for index in row.get("observations", []):
        source = data["sources"][index - 1]
        lines.append(source["quote"])
        if data["track"] == "fieldwork" and data["audience"] == "internal":
            lines.append(f"出处〔{index}〕 {source['file']} · {source['at']}")
    return "\n".join(lines)


def sheet_rows(data, signoff=None):
    _, _, headers, capture = FORMS[data["track"]]
    headers = working_headers(data)
    rows = [[*headers, "依据编号", capture],
            *[[*r["cells"], "、".join(str(i) for i in r["refs"]),
               field_observations(data, r)]
              for r in data["rows"]]]
    if signoff:
        notes = {}
        for code, status, line, source in receipt_rows(signoff):
            notes.setdefault(code, []).append(f"{code} · {status}。{line}（{source}）")
        for row in rows[1:]:
            ids = dict.fromkeys(re.findall(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_]{0,14}-[0-9]{1,9}(?![A-Za-z0-9_])", " ".join(row[:5])))
            evidence = [line for code in ids for line in notes.get(code, ())]
            if evidence:
                row[1] = "\n".join([row[1], *evidence])
    return rows


def csv_working_sheet(data, signoff):
    rows = sheet_rows(data)
    if signoff:
        notes = [" · ".join(record) for record in receipt_rows(signoff)]
        rows[1][1] = "\n".join([rows[1][1], "签收明细", *notes])
    return safe_csv(rows)


def safe_csv(rows):
    buf = StringIO(newline="")
    writer = csv.writer(buf)
    for row in rows:
        writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                         else v for v in row])
    return buf.getvalue().encode("utf-8-sig")


def workbook(data, signoff=None):
    from workbook_support import excel
    Workbook = excel().Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.dimensions import ColumnDimension

    book = Workbook()
    sheet = book.active
    sheet.title = FORMS[data["track"]][1]

    def fill(ws, rows):
        for row in rows:
            ws.append(row)
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
        for cell in ws[1]:
            cell.fill = PatternFill("solid", fgColor="14645E")
            cell.font = Font(bold=True, color="FFFFFF")
            ws.column_dimensions[get_column_letter(cell.column)] = ColumnDimension(ws, width=29)
        ws.row_dimensions[1].height = 32
        for n in range(2, ws.max_row + 1):
            ws.row_dimensions[n].height = 74

    fill(sheet, sheet_rows(data, signoff))
    if outreach := data.get("outreach"):
        draft_lines = [["用途", "拟发文字"], *outreach_rows(outreach)]
        if note := feedback_note(data):
            draft_lines.append(["运营核对留言", note])
        fill(book.create_sheet("在线访谈提纲"), draft_lines)
    if signoff:
        actions = {row["item"]: research_signoff.handoff_action(row) for row in signoff["records"]}
        detail = [[code, status, quote, source, actions[code]]
                  for code, status, quote, source in receipt_rows(signoff)]
        fill(book.create_sheet("签收明细"), [["任务号", "签收结果", "接收方原文与已测范围", "出处", "下一班处理"], *detail])
    sources = book.create_sheet("出处")
    fill(sources, [["编号", "来源", "定位", "原文或观察", "公开原件"],
                   *[[i, source_label(s), s["at"], s["quote"], s.get("url", "")] for i,s in enumerate(data["sources"], 1)]])
    if data.get("scenario"):
        m = data["scenario"]
        scenario = book.create_sheet("改价试算")
        fill(scenario, [["口径", "取值", "单位或算式"], ["可计量数量", float(m["units"]), "个"],
                        ["单价", float(m["price"]), m["currency"]], ["本批总成本", float(m["cost"]), m["currency"]],
                        ["本批余额", "", "可计量数量 × 单价 − 整批成本"],
                        ["依据编号", "、".join(map(str, m["refs"])), "见出处页"],
                        ["报价步长", float(m.get("price_step", "0.01")), m["currency"]],
                        ["最低覆盖单价", "", "按报价步长向上取整"],
                        ["低一档时的余额", "", "以低一档报价核回整批余额"]])
        scenario["B5"] = "=B2*B3-B4"
        scenario["B8"] = '=IF(B2=0,IF(B4=0,0,"无可行单价"),CEILING(B4/B2,B7))'
        scenario["B9"] = '=IF(ISNUMBER(B8),IF(B8>=B7,ROUND(B2*(B8-B7)-B4,10),""),"")'
        scenario["B3"].fill = PatternFill("solid", fgColor="D6ECDC")
    result = BytesIO()
    book.save(result)
    return result.getvalue()

