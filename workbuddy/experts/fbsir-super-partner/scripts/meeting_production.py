"""Bind a meeting page's production figures to the selected business records."""
from decimal import Decimal
import re


NUMBER = r"\d+(?:\.\d+)?"
UNIT = r"千克|公斤|批|件|套|箱|台|吨|米"
VALUE = re.compile(r"(" + NUMBER + r")\s*(" + UNIT + r")")
CONTEXT = re.compile(r"报产|产量|产出|班次|两班|[甲乙丙丁早晚]班|[甲乙丙丁]组")
READ = re.compile(r"(?:完成(?:了)?|报产(?:为)?|产出(?:了)?|记录为|生产了?|报了|产量(?:分别)?[为是]|实产|一张(?:记了|写了)?|另(?:一张|一条)(?:记了|写了)?)\s*(" + NUMBER + r")\s*(" + UNIT + r")")
PAIR = re.compile(r"(?:产量|产出|报产数|单上|两张[^，。\n]{0,5}单)(?:分别)?(?:写着|记着|记了|为|是)?\s*(" + NUMBER
                  + r")\s*(" + UNIT + r")?\s*(?:、|和|与)\s*(" + NUMBER + r")\s*(" + UNIT + r")")
SHIFT = re.compile(r"[甲乙丙丁AB一二三四](?:班|组)|早班|中班|晚班|夜班")
DELTA = re.compile(r"(?:相差|差额(?:为|是)?|产量差(?:为|是)?|差了)\s*(" + NUMBER + r")\s*(" + UNIT + r")")
NON_ACTUAL = re.compile(r"假[设如]|如果|要是|(?:计[划画]|预计|估计|预期|打算|拟定|目标|要求|建议|争取|希望|约定|准备|下次|下轮|下一轮|下周|明天|预计|订单要)|还没|未曾|并没|没有(?:完成|产出)?$|是否|能否|不确定")
QUANTITATIVE = re.compile(r"报产|产量|产出|读数|数值|数字|条数|张数|差额|差值|相差|数差|记录数|相减|减去|差.{0,3}(?:批|件|箱)")
OTHER_SUBJECT = re.compile(r"规格|日期|人员|用时|时长|跨日|效率|绩效|成本|报价|进价|预算|领料|库存|订单|客户|销售|回访|付款|验收|签单|批准|费用|回查")
ORIGINAL_LOCATION = re.compile(r"附[件回上]|随稿|逐字|原样|原处|可(?:供)?查阅|供.{0,6}核对|原稿《")
DELIBERATION = re.compile(r"建议|主张|担(?:忧|心)|顾虑|反对|倾向|选择|选项|要选|方向|能否|是否|解释|提议|宁可|不妨|愿意|拍板|决定|等一等|暂缓|小试|试一小次|试做|下轮|下一轮|计划|意[见向]|如果|即使|哪怕|拿不准")
PARTS = re.compile(r"[^。！？；;!?]+[。！？；;!?]*|[。！？；;!?]+")
RECORD_HEADER = re.compile(r"^\s*(?:[一二三四五六\d]+[、.．]\s*)?(?:已知|据原单|报产读数|产量事实|已核事实|事实摘要)(?:[（(][^）)]*[）)])?[：:]\s*")
RECAP = re.compile(r"^(?:因此|所以|可见|据此|上面|上述|其余|其他|别的|此外|除此|分开记|不混为|各(?:记|是)(?:一|另)|这(?:一项|一点|项|个|些|就是)|目前|现有|原单|账上|能.{0,2}核|有凭据|有依据)")
# A bare layout instruction may be grammatically attached to a removed numeric
# statement. An instruction that names its own subject remains in the body.
RECAP_LAYOUT = re.compile(r"(?:请|应|要|需)?(?:(?:另行|单独|分别|分开)(?:列出|列示|列明|列记|记载|记录)|(?:单列|另列))(?:出来|即可)?$")
MEASUREMENT = re.compile(r"条数|张数|记录数|各条产量|数值|数字|相减|减去|差额|差值|数差|(?:记录|报产单)(?:共|另有|有|计)|[两二三四五六七八九十0-9]+[条张笔](?:报产)?记录|(?:报产单|报产记录)[两二三四五六七八九十0-9]+[条张笔]")
OPEN_POINT = re.compile(r"待核|未核|没核|需核|再核|还要查|还要看|依赖|参考|追溯")
CLAUSE_BREAK = re.compile(r"，|(?<!\d),|,(?!\d)")
COUNT_WORDS = {1:"一", 2:"两", 3:"三", 4:"四", 5:"五", 6:"六", 7:"七", 8:"八", 9:"九", 10:"十"}
CARDINAL = r"[0-9零〇一二两三四五六七八九十百千万]+"
RECORD_NOUN = r"(?:(?:生产|产量|报产)(?:记录|读数)|报产单|记录)"
COUNTED_RECORD = re.compile(
    rf"(?P<before>{CARDINAL})\s*(?P<front_unit>[条张份笔])\s*(?P<noun>{RECORD_NOUN})"
    rf"|(?P<subject>{RECORD_NOUN})(?:的)?(?:总数|条数|张数|数目)?(?:[为是]|共计|总共|一共|合计|共有|有|共|计)?"
    rf"\s*(?P<after>{CARDINAL})\s*(?P<back_unit>[条张份笔])")
LOCAL_RECORD = re.compile(r"其中|之一|某一|举例|抽(?:取|查|看)?|先查|再查|逐条|每一|新增|再记|下次|拟|打算|计划|如果|假设|并非|并不是|不(?:是|止|只|仅)|不能说|别说|误写|错写")
SINGLE_SHIFT = re.compile(r"(?:[甲乙丙丁AB一二三四](?:班|组)|早班|中班|晚班|夜班)(?:的|仅|只|共|有|记有|只有|共有|各有)*$")
OTHER_LEDGER = re.compile(r"(?:销售|回访|客户|付款|采购|费用|验收|联系|会议)(?:手记|本|单|账|台账)?(?:上|里|内|的|只|共|已|有|记|下|提到|留下|收到|这)*$")
QUOTED_OR_GROUPED = re.compile(r"“[^”]*”|「[^」]*」|『[^』]*』|\"[^\"\n]*\"")
PAREN = re.compile(r"（[^（）]*）|\([^()]*\)")


def reconcile_record_counts(sentence, selected, paragraph):
    """Resolve counts of the selected series before reasoning and figures are split.

    A count for one shift, a planned sample or another ledger is a different
    quantity. For several firms an unassigned assertion has no unique source.
    """
    quoted = [m.span() for m in QUOTED_OR_GROUPED.finditer(sentence)]
    def replace(match):
        if any(start <= match.start() < end for start, end in quoted):
            return match[0]
        lead = sentence[:match.start()]
        local = re.split(r"[，,、。；;：:】]", lead)[-1]
        if (LOCAL_RECORD.search(local) or SINGLE_SHIFT.search(local) or OTHER_LEDGER.search(local)
                or re.search(r"(?:分别|各(?:有)?|中(?:有)?|每班(?:有)?)$", local)
                or re.match(r"(?:之一|中的|作例)", sentence[match.end():])):
            return match[0]
        number_key = "before" if match["before"] else "after"
        noun = match["noun"] or match["subject"]
        # The readings determine the number of rows, not how many physical
        # sheets they were printed on.
        if (match["front_unit"] or match["back_unit"]) in ("张", "份") or noun == "报产单":
            return match[0]
        if noun == "记录" and not (CONTEXT.search(sentence) or "读数" in sentence
                or re.search(r"共|一共|总计|合计|只(?:是|有)|现有", local) and CONTEXT.search(paragraph)):
            return match[0]
        if len(selected) == 1:
            owner = next(iter(selected))
        else:
            owners = [name for name in selected if name and name in lead]
            if not owners:
                return match[0]
            owner = max(owners, key=lead.rfind)
        rows = selected[owner]["readings"]
        if not rows:
            return match[0]
        number = match[number_key]
        if number.isascii() and number.isdigit():
            correct = str(len(rows))
        else:
            correct = COUNT_WORDS.get(len(rows), str(len(rows)))
            if len(rows) == 2 and number == "二":
                correct = number
        start, end = match.span(number_key)
        return sentence[match.start():start] + correct + sentence[end:match.end()]
    return COUNTED_RECORD.sub(replace, sentence)


def close_reading_group(sentence, selected):
    """Recover a printed breakdown whose closing mark was lost in an older copy."""
    opening = re.search(r"(?:产量|读数|报产)([（(])(?=[^（）()]*$)", sentence)
    if not opening:
        return sentence
    start = opening.end()
    for data in selected.values():
        rows = data["readings"]
        if not rows or not all(label for label, _, _ in rows):
            continue
        parts = [re.escape(label) + r"\s*" + re.escape(value) + r"\s*" + re.escape(unit) for label, value, unit in rows]
        match = re.match(r"\s*" + r"\s*[、，,]\s*".join(parts) + r"(?=\s*[,，]|$)", sentence[start:])
        if match:
            end = start + match.end()
            close = "）" if opening[1] == "（" else ")"
            return sentence[:end] + close + sentence[end:]
    return sentence


def observed(text):
    """Record readings and an explicitly stated difference separately. Never derive an operand from a difference."""
    if not CONTEXT.search(text):
        return None
    rows, reported = [], []
    for clause in re.split(r"[。，,；;！!？?\n]", text):
        if not clause.strip() or NON_ACTUAL.search(clause):
            continue
        for match in READ.finditer(clause):
            labels = SHIFT.findall(clause[:match.start()])
            rows.append([labels[-1] if labels else "", match[1], match[2]])
        reported.extend([m[1], m[2]] for m in DELTA.finditer(clause))
    if len(rows) < 2:
        for clause in re.split(r"[。，,；;！？?\n]", text):
            pair = PAIR.search(clause)
            if pair and not NON_ACTUAL.search(clause):
                rows = [["", pair[1], pair[2] or pair[4]], ["", pair[3], pair[4]]]
                break
    if not rows and not reported:
        return None
    return {"readings":rows, "given_difference":reported[0] if len(reported)==1 else None}


def combine(previous, new, *, correction=False):
    if new is None:
        return previous
    if not previous:
        return new
    if previous.get("conflict") and not correction:
        return previous
    a, b = previous["readings"], new["readings"]
    if not a or not b:
        return {"readings":a or b, "given_difference":new.get("given_difference") or previous.get("given_difference")}
    if [i[1:] for i in a] == [i[1:] for i in b]:
        rows = [[y[0] or x[0], *y[1:]] for x, y in zip(a, b)]
    elif all(row[0] for row in a + b):
        by_label = {row[0]:row for row in a}
        for row in b:
            if not correction and row[0] in by_label and row[1:] != by_label[row[0]][1:]:
                return {"readings":[], "given_difference":None, "conflict":True}
            by_label[row[0]] = row
        rows = list(by_label.values())
    elif correction:
        rows = b
    else:
        return {"readings":[], "given_difference":None, "conflict":True}
    return {"readings":rows, "given_difference":new.get("given_difference")}


def current(records):
    selected = {}
    for owner, facts in records.items():
        data = facts.get("报产事实")
        if data and data.get("conflict"):
            continue
        if not data and facts.get("产量"):
            first, second, unit = facts["产量"]
            data = {"readings":[["", first, unit], ["", second, unit]], "given_difference":None}
        if data and (data.get("readings") or data.get("given_difference")):
            selected[owner] = data
    return selected


def facts_text(records):
    result = []
    for owner, original in current(records).items():
        rows = original["readings"]
        prefix = owner + "的" if owner else ""
        if rows:
            n = COUNT_WORDS.get(len(rows), str(len(rows)))
            readings = "、".join(label + value + unit for label,value,unit in rows)
            note = f"{prefix}{n}条报产记录" + ("记为" if len(rows)==1 else "分别记为") + readings + "。"
            if len(rows)==2 and rows[0][2]==rows[1][2]:
                diff = abs(Decimal(rows[0][1]) - Decimal(rows[1][1]))
                note += f"用这两笔读数相减，产量相差{diff:f}{rows[0][2]}。"
            elif len(rows)==1:
                note += "单凭这条读数还算不出两次产量的差额。"
            result.append(note)
        given = original.get("given_difference")
        if given and (not rows or len(rows)!=2 or rows[0][2]!=rows[1][2]):
            result.append(f"{prefix}原记录注明产量差额为{given[0]}{given[1]}。")
    return "".join(result)


def page_paragraphs(paragraphs, records, protected=()):
    """Compose a source-owned fact block followed by the author's deliberation.

    Previous clients may put a numeric recap inside a prose paragraph. Consume
    its production statements as a unit, regardless of how they qualify the
    figures. Decisions, independent quantities and attributed quotations stay
    in the narrative. The caller validates both the submitted and printed page.
    """
    selected = current(records)
    summary = facts_text(records)
    if not summary:
        return paragraphs
    source_amounts = {(Decimal(value), unit) for data in selected.values() for _,value,unit in data["readings"]}
    for data in selected.values():
        rows = data["readings"]
        if len(rows)==2 and rows[0][2]==rows[1][2]:
            source_amounts.add((abs(Decimal(rows[0][1])-Decimal(rows[1][1])), rows[0][2]))
        if data.get("given_difference"):
            value, unit = data["given_difference"]
            source_amounts.add((Decimal(value), unit))
    result = [summary]
    for paragraph in paragraphs:
        quotes = {}
        for phrase in sorted(set(protected), key=len, reverse=True):
            if phrase and phrase in paragraph:
                token = f"\ufff0{len(quotes)}\ufff1"
                quotes[token] = phrase
                paragraph = paragraph.replace(phrase, token)
        rest = []
        in_recap = False
        for part in PARTS.findall(paragraph):
            original_sentence = part.rstrip("。！？；;!?")
            sentence = reconcile_record_counts(original_sentence, selected, paragraph)
            sentence = close_reading_group(sentence, selected)
            # A parenthesized breakdown belongs to one assertion. Dropping a
            # comma-separated difference alone used to remove its closing mark.
            grouped = {}
            def keep_group(match):
                token = f"\ufff2{len(grouped)}\ufff3"
                grouped[token] = match[0]
                return token
            def expand(clause):
                return re.sub(r"\ufff2\d+\ufff3", lambda match: grouped[match[0]], clause)
            clauses = [expand(c) for c in CLAUSE_BREAK.split(PAREN.sub(keep_group, sentence))]
            retained = []
            for clause in clauses:
                probe = RECORD_HEADER.sub("", clause).strip()
                amounts = {(Decimal(m[1]),m[2]) for m in VALUE.finditer(probe)}
                # Qualifications belong to their own clause. A sales forecast,
                # price or decision in the next clause cannot license a new
                # interpretation of the historical production figures.
                business = (DELIBERATION.search(probe) or OTHER_SUBJECT.search(probe) or ORIGINAL_LOCATION.search(probe)
                            or any(token in clause for token in quotes))
                mentions_values = QUANTITATIVE.search(probe)
                measurement = MEASUREMENT.search(probe) or mentions_values and amounts
                independent = amounts - source_amounts and not mentions_values
                related = measurement or amounts & source_amounts or in_recap and (RECAP.search(probe) or RECAP_LAYOUT.fullmatch(probe))
                if business or independent or OPEN_POINT.search(probe) and not amounts or not related:
                    retained.append(clause)
                    in_recap = False
                else:
                    in_recap = True
            if len(retained) == len(clauses):
                rest.append(sentence + part[len(original_sentence):])
            elif retained:
                rest.append("，".join(retained) + part[len(original_sentence):])
        if rest:
            rendered = "".join(rest)
            for token, phrase in quotes.items():
                rendered = rendered.replace(token, phrase)
            result.append(rendered)
    return result

