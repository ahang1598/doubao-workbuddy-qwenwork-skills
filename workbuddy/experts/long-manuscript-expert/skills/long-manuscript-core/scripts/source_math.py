"""Recompute explicitly comparable quantities in one source and audit question-selected operands."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
import re

D = Decimal
NUMBER = r"[-+]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
SCALES = {}
for dimension, conversions in {
    "时间": {"毫秒":"0.001", "秒":"1", "分钟":"60", "分":"60", "小时":"3600"},
    "金额": {"元":"1", "千元":"1000", "万元":"10000", "亿元":"100000000"},
    "质量": {"克":"1", "千克":"1000", "公斤":"1000", "吨":"1000000"},
    "长度": {"毫米":"1", "厘米":"10", "米":"1000", "公里":"1000000"},
    "人数": {"人":"1", "万人":"10000"},
    "比例": {"%":"1", "％":"1"},
}.items():
    for unit, factor in conversions.items():
        SCALES[unit] = dimension, D(factor)
for unit in ("件","单","次","条","张","台","批","笔","份","箱","套","辆","户","天","班","人时","工时","百分点",
             "本","册","卷","托","托盘","篮","筐","笼","桶","袋","包","票","枚","宗","盘","封","组","批次","台次","人次"):
    SCALES[unit] = unit, D(1)
UNITS = "|".join(sorted(SCALES, key=len, reverse=True))
VALUE = re.compile(rf"(?P<n>{NUMBER})\s*(?P<u>{UNITS})")
LINK = r"下降至|下降到|降至|降到|降为|上升至|上升到|升至|升到|提高至|提高到|增至|增加到|缩短到|降低到|减少到|变为|变成|→|->|至|到"
PAIR = re.compile(rf"(?:从|由)?\s*(?P<a>{NUMBER})\s*(?P<au>{UNITS})?\s*(?P<link>{LINK})\s*(?P<b>{NUMBER})\s*(?P<bu>{UNITS})")
BEFORE = r"试行前|实施前|改造前|改进前|优化前|调整前|变更前|上线前|启用前|干预前|改前|原方案|旧方案|原流程|旧流程|基线期|基准期|对照期|上期|上月|此前|原先|之前"
AFTER = r"试行后|实施后|改造后|改进后|优化后|调整后|变更后|上线后|启用后|干预后|改后|新方案|现方案|新流程|观察期|试行期|试点期|本期|本月|目前|现在|之后"
PHASE = re.compile(rf"(?P<before>{BEFORE})|(?P<after>{AFTER})")
RATE_ASK = re.compile(r"比例|占比|率|百分点|百分比|分母")
REL_ASK = re.compile(r"相对|增幅|降幅|降了百分之|提高了百分之|变化幅度")
LIST = re.compile(rf"(?P<seq>{NUMBER}(?:\s*(?:[、，]\s*|,\s+){NUMBER})+)\s*(?P<u>{UNITS})")
FRACTION = re.compile(rf"(?<![\d./-])(?P<a>{NUMBER})\s*/\s*(?P<b>{NUMBER})(?![\d./-])")


def value(number):
    result = D(number.replace(",", ""))
    if not result.is_finite() or max(len(result.as_tuple().digits), abs(result.adjusted())) > 24:
        raise ValueError("数值超出可核算范围。")
    return result


def display(number):
    with localcontext() as context:
        context.prec = max(48, len(number.as_tuple().digits) + 4, number.adjusted() + 5)
        text = format(number.quantize(D("0.01")), "f").rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def dimension(unit):
    return SCALES[unit][0] if unit in SCALES else unit


@dataclass(frozen=True)
class Measure:
    n: Decimal
    unit: str

    def to(self, unit):
        if self.unit == unit:
            return self.n
        if self.unit not in SCALES or unit not in SCALES:
            raise ValueError("不同计数单位需要原件给出换算关系。")
        kind, factor = SCALES[self.unit]
        target_kind, target_factor = SCALES[unit]
        if kind != target_kind:
            raise ValueError("输入单位无法直接相减或相加。")
        return self.n * factor / target_factor

    def text(self):
        return display(self.n) + ("%" if self.unit == "％" else self.unit)


def measured(text):
    return [Measure(value(m["n"]), m["u"]) for m in VALUE.finditer(text)]


def comparison(a, b, question, label=""):
    base, end = a.n, b.to(a.unit)
    delta = end - base
    trend = "减少" if delta < 0 else "增加" if delta > 0 else "相差"
    ratio = dimension(a.unit) == "比例"
    requested = re.search(rf"(?:多少|几|按|以|换算为|换算成|折合)\s*({UNITS})", question)
    unit = requested[1] if requested and dimension(requested[1]) == dimension(a.unit) else a.unit
    diff_unit = "个百分点" if ratio else unit
    displayed = abs(Measure(delta, a.unit).to(unit))
    result = f"{label}{a.text()} → {b.text()}，{trend} {display(displayed)} {diff_unit}"
    if base > 0 and (not ratio or REL_ASK.search(question)):
        direction = "下降" if delta < 0 else "上升" if delta > 0 else "变化"
        result += f"，相对起点{direction} {display(abs(delta) * 100 / base)}%"
    elif base == 0 and REL_ASK.search(question):
        result += "。起点为零，相对变化率无定义"
    return result + "。"


def phase_sections(source):
    phases = list(PHASE.finditer(source))
    for earlier, later in zip(phases, phases[1:]):
        if earlier.lastgroup != "before" or later.lastgroup != "after":
            continue
        left = source[earlier.end():later.start()].strip(" \n\t，,：:；;。")
        right = re.split(r"[。\n；;]", source[later.end():], maxsplit=1)[0].strip(" \t，,：:")
        if left and right and len(left) < 220 and len(right) < 220:
            yield earlier.group(), left, later.group(), right


def fraction(text):
    """Return a measured part and total only when the source marks that relationship."""
    m = FRACTION.search(text)
    if m:
        a, b = value(m["a"]), value(m["b"])
        return (a, b) if 0 <= a <= b else None
    if "其中" in text:
        total, part = text.split("其中", 1)
        den, num = measured(total), measured(part)
        if len(den) == len(num) == 1 and den[0].unit == num[0].unit and 0 <= num[0].n <= den[0].n:
            return num[0].n, den[0].n
    return None


def rate_line(label, pair):
    hits, total = pair
    if not total:
        return f"{label} {display(hits)}/{display(total)}，分母为零，比例无定义。", None
    rate = hits * 100 / total
    return f"{label} {display(hits)} ÷ {display(total)} = {display(rate)}%。", Measure(rate, "%")


def table_comparisons(source, question):
    rows = [list(map(str.strip, line.strip().strip("|").split("|"))) for line in source.splitlines()
            if line.strip().startswith("|") and not re.fullmatch(r"[\s|:\-]+", line)]
    if len(rows) < 2:
        return []
    header = rows[0]
    before = [i for i, h in enumerate(header) if re.search(BEFORE, h) or h.strip() in ("前", "原值")]
    after = [i for i, h in enumerate(header) if re.search(AFTER, h) or h.strip() in ("后", "现值")]
    def cell(row, index):
        if index >= len(row):
            return None
        data = measured(row[index])
        if len(data) == 1:
            return data[0]
        if re.fullmatch(NUMBER, row[index]):
            u = re.search(UNITS, header[index]) or re.search(rf"[(（]\s*({UNITS})\s*[)）]", row[0])
            if u:
                return Measure(value(row[index]), u.group(1) if u.lastindex else u.group())
        return None
    result = []
    if len(before) == len(after) == 1 and min(before[0],after[0]) > 0:
        for row in rows[1:]:
            a, b = cell(row, before[0]), cell(row, after[0])
            if a and b and SCALES[a.unit][0] == SCALES[b.unit][0]:
                result.append(comparison(a, b, question, row[0] + "　"))
    if header and before == after == []:
        left = [row for row in rows[1:] if re.fullmatch(BEFORE, row[0])]
        right = [row for row in rows[1:] if re.fullmatch(AFTER, row[0])]
        if len(left) == len(right) == 1:
            for i in range(1,len(header)):
                a, b = cell(left[0], i), cell(right[0], i)
                if a and b and SCALES[a.unit][0] == SCALES[b.unit][0]:
                    result.append(comparison(a, b, question, header[i] + "　"))
    return result


def metric_label(text):
    words = VALUE.sub("", text)
    return re.sub(r"[\s，,：:；;。]|约|为|是|共|计|记录|测得|平均", "", words)


def automatic(source, question, *, group_audit=None, selected_groups=False):
    import source_rates
    import source_intensity
    rate_results = [] if selected_groups else source_rates.from_source(source, question, group_audit)
    results = list(rate_results)
    results.extend(source_intensity.report(source, question, group_audit))
    for m in PAIR.finditer(source):
        if m["link"] in ("到","至") and ("区间" in source[max(0,m.start()-8):m.start()] or
                re.match(r"之间|不等|范围", source[m.end():])):
            continue
        a, b = Measure(value(m["a"]), m["au"] or m["bu"]), Measure(value(m["b"]), m["bu"])
        if SCALES[a.unit][0] != SCALES[b.unit][0]:
            continue
        delta = b.to(a.unit) - a.n
        if (re.search("降|缩短|减少",m["link"]) and delta > 0) or (re.search("升|提高|增",m["link"]) and delta < 0):
            continue
        results.append(comparison(a,b,question))
    for before, left, after, right in phase_sections(source):
        if "\n|" in left or "|" in right:
            continue
        first, last = measured(left), measured(right)
        a, b = fraction(left), fraction(right)
        if a and b and RATE_ASK.search(question) and not rate_results and not selected_groups:
            a_text, a_pct = rate_line(before,a)
            b_text, b_pct = rate_line(after,b)
            results.extend((a_text,b_text))
            if a_pct and b_pct:
                results.append(comparison(a_pct,b_pct,question,"两期比例　"))
        elif (len(first) == len(last) == 1 and SCALES[first[0].unit][0] == SCALES[last[0].unit][0]
              and (not metric_label(left) or not metric_label(right) or metric_label(left) == metric_label(right))):
            results.append(comparison(first[0],last[0],question))
    if not (rate_results and RATE_ASK.search(question)):
        results.extend(table_comparisons(source, question))
    if re.search(r"合计|总计|总量|总数|平均|均值", question):
        for m in LIST.finditer(source):
            values = [value(n) for n in re.split(r"[、，]|,\s+",m["seq"])]
            if len(values) < 2:
                continue
            total = sum(values)
            expression = " + ".join(display(n) for n in values)
            if re.search("合计|总计|总量|总数",question):
                results.append(f"合计　{expression} = {display(total)} {m['u']}。")
            if re.search("平均|均值",question):
                results.append(f"平均　（{expression}）÷ {len(values)} = {display(total/len(values))} {m['u']}。")
    return list(dict.fromkeys(results))


def pinned_operand(field, source, question):
    if not isinstance(field, dict) or not {"quote","value","unit"} <= set(field) <= {"quote","value","unit","from","unitQuote"}:
        raise ValueError("每个操作数需给出原句、原值和单位。")
    content = {"source":source,"question":question}.get(field.get("from","source"))
    quote, number, unit = field["quote"], field["value"], field["unit"]
    if (not isinstance(content,str) or not all(isinstance(x,str) and x for x in (quote,number,unit))
            or quote not in content or not re.fullmatch(NUMBER,number)
            or (unit not in SCALES and not re.fullmatch(r"[一-鿿]{1,6}", unit))):
        raise ValueError("计算操作数须逐项定位到原材料或用户原问。")
    pattern = rf"(?<![0-9.,]){re.escape(number)}(?![0-9.])"
    if not re.search(pattern, quote):
        raise ValueError("引用中无此原值。")
    longer = [name[len(unit):] for name in SCALES if len(name)>len(unit) and name.startswith(unit)]
    suffix_guard = r"(?!" + "|".join(map(re.escape,longer)) + ")" if longer else ""
    if not re.search(pattern + r"\s*" + re.escape(unit) + suffix_guard + r"(?![A-Za-z])", quote):
        unit_quote = field.get("unitQuote")
        if (not isinstance(unit_quote,str) or not unit_quote or unit_quote not in content
                or not re.search(re.escape(unit) + suffix_guard,unit_quote)):
            raise ValueError("需要逐字引用数值的单位或原表头。")
    return Measure(value(number),unit)


def planned(source, question, plan, *, group_audit=None):
    """Evaluate a small data-only plan. Every operand points back to selected material."""
    if not isinstance(plan,list) or not 1 <= len(plan) <= 12:
        raise ValueError("计算清单需含本题的 1 至 12 个计算。")
    result = []
    for task in plan:
        if isinstance(task, dict) and task.get("op") == "group_rates":
            import source_rates
            ask, groups = task.get("ask"),task.get("groups")
            if (set(task) != {"ask","op","groups"} or not isinstance(ask,str) or not ask.strip()
                    or ask not in question or not isinstance(groups,list) or not 1 <= len(groups) <= 100):
                raise ValueError("分组计算须摘出原问，并逐组列明分子与分母。")
            selected = []
            labels = [r["label"] for r in groups if isinstance(r,dict) and isinstance(r.get("label"),str) and r["label"]]
            for row in groups:
                if (not isinstance(row,dict) or set(row) != {"label","part","total"}
                        or not isinstance(row["label"],str) or not row["label"].strip() or row["label"] not in source):
                    raise ValueError("每个分组名均须出现在选中的原件中。")
                part = pinned_operand(row["part"],source,question) if row["part"] is not None else None
                total = pinned_operand(row["total"],source,question) if row["total"] is not None else None
                if any(not source_rates.quoted_in_group(row[k],row["label"],labels,source,question)
                       for k in ("part","total")):
                    raise ValueError("操作数须位于相应组的记录或带组名的表列中。")
                if part is None and total is None:
                    raise ValueError("每组至少列出原文已给出的一个计数。")
                unit = (total or part).unit
                if any(v is not None and (dimension(v.unit) in ("时间","金额","质量","长度","比例") or v.unit=="百分点") for v in (part,total)):
                    raise ValueError("分组计数请使用原文的对象单位。")
                same_dimension=not (part and total) or dimension(part.unit)==dimension(total.unit)
                numerator=part.to(unit) if part and same_dimension else part.n if part else None
                selected.append(source_rates.Group(row["label"],numerator,total.n if total else None,unit,
                                                   part_unit=unit if same_dimension else part.unit))
            if len({g.label for g in selected}) != len(selected):
                raise ValueError("请逐组绑定唯一名称。")
            known_labels = {g.label for g in selected}
            observed = source_rates.table_rows(source, question) or source_rates.text_rows(source, question)
            selected.extend(g for g in observed if g.unobserved and g.label not in known_labels)
            result.extend(source_rates.rate_report(selected, question, source, audit=group_audit))
            continue
        if not isinstance(task,dict) or not {"ask","op","operands"} <= set(task) <= {"ask","op","operands","unit"}:
            raise ValueError("每项需逐字引用用户的计算要求，并给出算式类型与操作数。")
        ask, op, fields = task["ask"],task["op"],task["operands"]
        if not isinstance(ask,str) or not ask.strip() or ask not in question or len(ask)>100:
            raise ValueError("计算要求须摘自用户原话。")
        if not isinstance(fields,list) or not 1 <= len(fields) <= 40:
            raise ValueError("请选择题目实际要求的操作数。")
        inputs = [pinned_operand(x,source,question) for x in fields]
        a = inputs[0]
        unit = task.get("unit",a.unit)
        if not isinstance(unit,str) or (unit not in SCALES and unit != a.unit):
            raise ValueError("需使用明确的显示单位。")
        if op in ("difference","relative","percentage_points"):
            if len(inputs) != 2 or (op == "percentage_points" and dimension(a.unit) != "比例"):
                raise ValueError("变化计算需要两项可比较的原值。")
            b = inputs[1]
            if op == "relative" and a.n <= 0:
                answer = f"{a.text()} → {b.text()}，基数为零或非正，相对变化率无定义。"
            else:
                answer = comparison(Measure(a.to(unit),unit),Measure(b.to(unit),unit),
                                    "相对" if op == "relative" else ask)
        elif op in ("ratio","per_unit"):
            if len(inputs) != 2:
                raise ValueError("比率或单位量需给出分子、分母。")
            b = inputs[1]
            if b.n == 0:
                answer = f"{a.text()} ÷ {b.text()}，分母为零，本项无法计算。"
            elif op == "ratio":
                answer = f"{a.text()} ÷ {b.text()} = {display(100 * a.to(b.unit) / b.n)}%。"
            else:
                answer = f"{a.text()} ÷ {b.text()} = {display(a.to(unit) / b.n)} {unit}/{b.unit}。"
        elif op in ("sum","mean","convert"):
            if op == "convert" and len(inputs) != 1:
                raise ValueError("换算需单独指定一项原值。")
            total = sum(x.to(unit) for x in inputs)
            terms = " + ".join(x.text() for x in inputs)
            answer = (f"（{terms}）÷ {len(inputs)} = {display(total/len(inputs))} {unit}。"
                      if op == "mean" else f"{terms} = {display(total)} {unit}。")
        else:
            raise ValueError("未知算式。可选择 sum、mean、convert、difference、relative、percentage_points、ratio、per_unit。")
        result.append(f"{ask}　{answer}")
    return result

