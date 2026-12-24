"""Read comparable measurements under the business name printed on each record."""
import re
from collections import Counter, defaultdict
from decimal import Decimal


SUFFIX = r"门店|分店|工坊|工厂|公司|仓库|实验室|车间|厂|站"
HEADING = re.compile(r"(?:^|[。；;！？\n，,：:])\s*[*#]*(?:另据|根据|据|其中)?"
                     r"([\u4e00-\u9fffA-Za-z]{2,9}?(?:" + SUFFIX + r"))"
                     r"(?=的|[（(：:]|原工单|记录|台账|两组|[两一二三四五六七八九十\d]+(?:个?班(?:次)?|(?:张|份|条)(?:生产|班次|交班|报产)?(?:工单|订单|记录|报产单|单据)))")
GENERIC = re.compile(r"^(?:两家|这家|那家|一家|某家|另一家|匿名|两座|各家|上述|该|本题|双方|两班|只用|另有|另附)")
FIELD_PATTERNS = {
    "规格": re.compile(r"(?<![A-Za-z0-9])([A-Za-z]+[-.]?\d+(?:[-.]\d+)*)\s*(?:规格|型号)?", re.I),
    "人员配置": re.compile(r"(\d+(?:\.\d+)?)\s*(?:名(?:工人|人员|员工)|人)"),
    "时长": re.compile(r"(\d+(?:\.\d+)?)\s*(小时|分钟)"),
}
MISSING_PEOPLE = re.compile(r"(?:实到人数|人员配置|人员配备|配员|人数|人手).{0,7}(?:没有记录|未记录|无记录|缺失|不详)")
GROUP = re.compile(r"(甲|乙|丙|丁|A|B|一|二)(?:班|组)(?!次)", re.I)
SHARED = re.compile(r"两(?:个)?(?:班次|班|组)(?:均|都|同)(?:是|为|用|按|有)|两(?:班|组)(?:的)?(?:规格|人数|人员|时长)(?:均|都|同)(?:是|为)")
HYPOTHETICAL = re.compile(r"假如|假设|如果|是[否不]|可能|若|未必|例如|举例")
FIRM_NUMBER = r"(?:[1-9]\d{0,2}|[一二两三四五六七八九十]{1,3})"
SELECTED_COUNT = re.compile(r"(?:只|仅|就)(?:看|用|核对|比较|对照|分析|按)(?:这|那|上述|所选的?)?\s*("
                            + FIRM_NUMBER + r")\s*家(?:企业|工厂|公司|门店)?的?(?:原?工单|报产单|材料|原件|记录)")
FIRM_COUNT = re.compile(r"(" + FIRM_NUMBER + r")\s*家")
TOTAL_BEFORE = re.compile(r"(?:本题|本次|这回|所选|上述|以上|这些|这)(?:比较|对比|涉及|一共|合计|共|的|有|了|是|只|仅|\s){0,10}$")
TOTAL_AFTER = re.compile(r"(?:企业|工厂|公司|门店)?的?(?:口径|原件都|工单[均都]|合计|一起比较|放在一起比较)")
PAPER = r"工单|报产单|交班记录|报产记录|单据|记录"
RECORD_QUANTITY = re.compile(r"(?P<n>" + FIRM_NUMBER + r")\s*(?:[张份条]\s*(?P<paper>" + PAPER
                             + r")|(?:个)?(?P<shift>班次|班)(?!组长))|(?P<label>" + PAPER
                             + r")(?:共计|共有|共|有|为|合计|[:：])?\s*(?P<total>" + FIRM_NUMBER + r")\s*[张份条]")
UNCONFIRMED = re.compile(r"假设|假如|如果|下次|打算|准备另|举例|是否|是不是|并非|不等于|不能推|"
                         r"不能说|不能按|未写|未说明|没(?:有)?说|没写|未证|无法确定|不代表|不是说")


def number(token):
    if token.isdecimal():
        return int(token)
    digits = "零一二三四五六七八九"
    token = token.replace("两", "二")
    if len(token) == 1 and token in digits:
        return digits.index(token)
    tens, separator, ones = token.partition("十")
    if separator and (not tens or len(tens) == 1 and tens in digits) and (not ones or len(ones) == 1 and ones in digits):
        return (digits.index(tens) if tens else 1) * 10 + (digits.index(ones) if ones else 0)


def stated_quantities(text):
    def clean_clause(match):
        clause = match[0]
        def keep(quantity):
            before, after = clause[:quantity.start()], clause[quantity.end():]
            # “不套用上一份报产单” refers to a different original. 一份 is not a
            # count of the currently selected firm's papers.
            if re.search(r"(?:不套用|不沿用|不引用|不搬用|别套用|别引用|别把).{0,12}(?:上|前)$", before):
                return ""
            if UNCONFIRMED.search(before) or re.match(r"(?:这一说法|的说法)?(?:待核|未证实|没有依据)", after):
                return ""
            return quantity[0]
        return RECORD_QUANTITY.sub(keep, clause)
    return re.sub(r"[^。！？?；;，,\n]+", clean_clause, text)


def quantities(text):
    for clause in re.split(r"[。！？?；;，,\n]", text):
        for match in RECORD_QUANTITY.finditer(clause):
            unit = match["paper"] or match["label"] or "班次"
            count = number(match["n"] or match["total"])
            if count:
                yield unit, count, clause


SHIFT_TIMING = {"班次日期":r"日期|哪天|同日|同一天|\d{1,2}月\d{1,2}[日号]",
               "用时":r"用时|耗时|时长|工时|小时|分钟", "是否跨日":r"跨[日天]|当[天日](?:完成|完工|收工)"}
SHIFT_NAMES = re.compile(r"(?:甲|乙|早|晚|A|B|一|二)(?:班|组)")
SHIFT_BOTH = re.compile(r"两(?:个)?(?:班次|班|组)|各(?:自的)?班|两边|双方")


def shift_timing(account, prior=None):
    reported={field:set((prior or {}).get(field, ())) for field in SHIFT_TIMING}
    for sentence in re.split(r"[。；;！？!?\n]",account):
        subjects=set()
        if re.search(r"假如|假设|如果|例如|举例|打算|计划|下一轮|下周",sentence):
            continue
        fragments=re.split(r"[，,]|(?=(?:甲|乙|早|晚|A|B)(?:班|组))",sentence)
        for part in fragments:
            individual=SHIFT_NAMES.search(part)
            if SHIFT_BOTH.search(part):
                subjects={"first","second"}
            elif individual:
                subjects={"first" if individual[0][0] in "甲早A一" else "second"}
            if not subjects:
                continue
            unknown=re.search(r"还[要需得]|还没|没(?:有)?(?:核|记|写|给)|未(?:核|记|写|给|知)|不清楚|待(?:查|核)",part)
            confirmed=re.search(r"已(?:经)?(?:核[实清准]|查[实清]|确认|记录)|同日|同一天|日期(?:相同|不同)|(?:均|都)?[不未]跨[日天]|当[天日](?:完成|完工|收工)|[0-9一二三四五六七八九十]+\s*(?:小时|分钟|月|日)",part)
            for field,pattern in SHIFT_TIMING.items():
                if re.search(pattern,part):
                    if unknown:
                        reported[field].difference_update(subjects)
                    elif confirmed and (not re.search(r"是否|能否",part) or re.search(r"已(?:经)?(?:核实|确认)",part)):
                        reported[field].update(subjects)
    return {field:sorted(subjects) for field,subjects in reported.items()}


def update_shift_timing(scope, text):
    timing=dict(scope.get("shift_timing",{}))
    for owner,body in sections(text,scope["names"],scope["aliases"]):
        if owner in timing:
            timing[owner]=shift_timing(body,timing[owner])
    return {**scope,"shift_timing":timing}


def selected_scope(prompt, owners, source_texts=(), explicit_orders=False):
    match = SELECTED_COUNT.search(prompt)
    if (not match and not (explicit_orders and len(owners) >= 2)) or (match and number(match[1]) != len(owners)):
        return {}
    aliases = {}
    for name in owners:
        for length in range(len(name) - 1, 1, -1):
            short = name[:length]
            if (re.search(re.escape(short) + r"(?=[、，,和与及的\s。])", prompt)
                    and sum(other.startswith(short) for other in owners) == 1):
                aliases[short] = name
                break
    counts = {name: {} for name in owners}
    source_texts=list(source_texts)
    for source in source_texts:
        for owner, body in sections(stated_quantities(source), owners, aliases):
            if owner:
                for unit, count, _ in quantities(body):
                    counts[owner].setdefault(unit, set()).add(count)
    # A jointly named attachment does not distribute its total across the firms.
    # An explicit statement by its owner can supply a missing per-firm count.
    spoken = stated_quantities(prompt)
    names_in_question = {**{name: name for name in owners}, **aliases}
    for label, owner in names_in_question.items():
        owned = re.escape(label) + r"(?:这边|手头|本次|一共|单独|另外|确实|自己|原来){0,3}(?:有|交来|交了|拿来|确认有)([^。！？?；;，,\n]{1,28})"
        for statement in re.finditer(owned, spoken):
            for unit, count, _ in quantities(statement[1]):
                counts[owner].setdefault(unit, set()).add(count)
    for statement in re.finditer(r"(?:每家(?:都)?有|两[家厂]各有|各家都有)([^。！？?；;，,\n]{1,24})", spoken):
        for unit, count, _ in quantities(statement[1]):
            for values in counts.values():
                values.setdefault(unit, set()).add(count)
    cross_facts={value for source in [*source_texts,prompt] for value in cross_spec_claims(source)}
    # Keep any missing shift timing with the factory whose shifts appear in the material.
    timing={owner:shift_timing("") for owner,units in counts.items() if any(n>=2 for n in units.get("班次",()))}
    # Numeric or named specifications can establish a relation without an explicit cross-factory sentence.
    labelled=any(re.search(r"(?:型号|料号|规格)\s*(?:是|为|分别为|编号|[:：])?\s*[A-Za-z\dΦφ]",source) for source in source_texts)
    scope={"names": sorted(owners), "aliases": aliases, "cross_spec":next(iter(cross_facts)) if len(cross_facts)==1 else "按原型号核对" if labelled else "未核",
            "counts": {name: {unit: sorted(values) for unit, values in each.items()} for name, each in counts.items()},
            "shift_timing":timing}
    for source in source_texts:
        scope=update_shift_timing(scope,source)
    return scope


def cross_spec_claims(text):
    for sentence in re.split(r"[。；;\n！？?]",text):
        if not re.search(r"跨厂|两厂|两家|两边|各厂之间",sentence):
            continue
        for clause in re.split(r"[，,：:]",sentence):
            if re.search(r"无法确认|未核|还没核|没有证据|不知|不清楚|是否|无从|没写|没给|未给|未列|若|如果|不能说",clause):
                continue
            if re.search(r"(?:没有|并无|不存在)(?:可(?:以)?对齐的)?(?:同类规格|共同(?:的)?型号|共有(?:的)?规格)|(?:规格|型号)(?:完全|均)?(?:不重合|无交集|无重合)",clause):
                yield "无重合"
            elif re.search(r"(?:有|共用)(?:一个|一款|一种)?(?:共同的?型号|共有的?规格)|(?:规格|型号)(?:确实|确有|有)(?:部分)?重合",clause):
                yield "有重合"


COUNT_NOUN = r"记录条数|记录数(?:量)?|单据(?:数目|数量|张数)|工单(?:张数|份数|数(?:量)?)|报产单(?:张数|份数|数(?:量)?)|班次数(?:量)?|条数|张数|份数"
COUNT_KIND = r"交班记录|报产记录|报产单|工单|班次|记录|单据"
PER_FIRM = re.compile(r"(?:各自|分别|各|每[家厂]|两[家厂](?:都|均)|[两各]边(?:都|均))(?:也|就|确实|一共|都|每家|各|均|记了|记有|有|为|是|写了|写着|填了|了|\s)*"
                      r"(?P<n>" + FIRM_NUMBER + r")\s*(?:[张份条个])\s*(?P<kind>" + COUNT_KIND + r")")
COUNT_REL = re.compile(r"(?P<kind>" + COUNT_NOUN + r")[\s（(]*(?:也|都|均|已证|可以|可|能够|能|是|为|也就)*"
                       r"(?P<relation>不相同|不相等|不一样|不一致|不同|相同|相等|一样|一致|同为|都是|均为|对比|比较|并排比|比(?!例))"
                       r"(?:[：:\s]*(?P<n>" + FIRM_NUMBER + r"))?")
CAN_COMPARE = re.compile(r"(?:能比|能对比|能比较|可比(?:较)?|可对比)(?:的|项|有|只有|仅有|包括|是|也有|还包括|就|[：:\s])*"
                         r"(?P<kind>" + COUNT_NOUN + r")")
DENY_COUNT = re.compile(r"(?:不能|不应|不宜|不可|不得|没法|无法)(?:据此|直接|就|再|把|认定|说成|说|推断|推出|认为|判定|当作|看作|认为是|比较|比|对比)*$|"
                        r"(?:不代表|并非|不是(?:说)?|别说成|未说明|没说|无从断定|(?:不(?:能|可)|无法)(?:说|判断|断言|认定|确认|推出)|不等于)[^，。！？；;\n]{0,10}$")
REJECT_QUOTE = r"(?:这个|这种|该|上述|的)?(?:说法|结论|判断|表述|写法)?(?:是|并|并不|并没有|并非)?(?:不对|错误|错了|有误|不成立|不准确|无依据|没有依据|没依据|不能成立|不妥|不属实|应纠正)"
QUOTED = re.compile(r"[“「‘\"]([^”」’\"\n]{1,120})[”」’\"]")


def asserted_counts(text):
    def quote(match):
        before = re.split(r"[。！？；;\n]", text[:match.start()])[-1]
        after = text[match.end():].lstrip(" ，,：:")
        if DENY_COUNT.search(before.rstrip(" ：:")) or re.match(REJECT_QUOTE, after):
            return ""
        return match[0]
    return QUOTED.sub(quote, text)


def count_claim_issue(text, scope):
    """Compare the same measured quantity for each firm in the stated scope."""
    counts = scope.get("counts", {})
    focus = scope.get("focus") or scope.get("names", ())
    if len(focus) < 2 or not any(counts.get(name) for name in focus):
        return ""
    labels = {**{name: name for name in counts}, **scope.get("aliases", {})}
    for sentence in re.split(r"[。！？?；;\n]", asserted_counts(text)):
        if not sentence.strip():
            continue
        named = {owner for label, owner in labels.items() if label in sentence}
        owners = sorted(named) if len(named) >= 2 else focus
        if len(named) == 1 and not re.search(r"[每各两三]家|各厂|双方|两边", sentence):
            continue
        for clause in re.split(r"[，,]|但是|不过|然而|却", sentence):
            for pattern in (PER_FIRM, COUNT_REL, CAN_COMPARE):
                for claim in pattern.finditer(clause):
                    before = clause[:claim.start()].rstrip()
                    if (UNCONFIRMED.search(before) or DENY_COUNT.search(before)
                            or re.match(REJECT_QUOTE, clause[claim.end():].lstrip(" ）)"))
                            or re.search(r"(?:说法|判断|表述)(?:并)?不(?:成立|准确|对)", clause[claim.end():])):
                        continue
                    kind = claim["kind"]
                    unit = next((u for u in ("报产单", "工单", "交班记录", "报产记录", "班次") if kind.startswith(u)), None)
                    shared = set.intersection(*(set(counts.get(name, {})) for name in owners))
                    units = shared & ({unit} if unit else set(PAPER.split("|")))
                    number_text = claim.groupdict().get("n")
                    value = number(number_text) if number_text else None
                    relation = claim.groupdict().get("relation", "")
                    comparing = pattern is CAN_COMPARE or relation in ("对比", "比较", "并排比", "比")
                    unequal = relation in ("不相同", "不相等", "不一样", "不一致", "不同")
                    for candidate in units:
                        amounts = [counts[name][candidate] for name in owners]
                        if all(len(a) == 1 for a in amounts):
                            values = {a[0] for a in amounts}
                            if comparing or (unequal and len(values) > 1) or (not unequal and len(values) == 1 and (value is None or value in values)):
                                break
                    else:
                        return "请分别保留各家原件所数的对象和单位。只有各家都有同类数量依据，才能比较条数；班次数不能换算成单据张数。"
    return ""


def wrong_record_count(text, scope):
    counts = scope.get("counts", {})
    if not counts:
        return False
    def evidence_for(values, unit):
        if unit in ("记录", "单据"):
            return {n for name, figures in values.items() if name != "班次" for n in figures}
        return values.get(unit, ())
    for owner, body in sections(stated_quantities(asserted_counts(text)), set(counts), scope.get("aliases")):
        for unit, count, clause in quantities(body):
            if unit == "班次" and not re.search(r"共|记载|合计|明写|有.{0,3}班|[（(]|[两二三四五六七八九\d]个?班(?:次)?的(?:用时|工时|生产日期|人员配置)", clause):
                continue
            if re.search(r"(?:两家|各家|每家|各厂).{0,7}(?:各有|各记|各是|分别有|都[有是]|均有)|每家.{0,3}[一二两三四五六七八九\d]", clause):
                if any(count not in evidence_for(values, unit) for values in counts.values()):
                    return True
            elif re.search(r"(?:工单|报产单|记录)分属.{0,7}家", clause) and count == len(counts):
                if any(1 not in evidence_for(values, unit) for values in counts.values()):
                    return True
            elif owner:
                stated = evidence_for(counts[owner], unit)
                if count not in stated:
                    subset = re.search(r"其中|抽查|任选|挑出|(?:工单|报产单|记录)(?:对应|所记|中的|里记|上写)", clause)
                    if not (subset and stated and count < min(stated)):
                        return True
    return False


def wrong_total(text, scope):
    owners = scope.get("names", [])
    if not owners:
        return False
    for clause in re.split(r"[。！？；;，,\n]", text):
        for claim in FIRM_COUNT.finditer(clause):
            before, after = clause[:claim.start()], clause[claim.end():]
            if re.search(r"假如|假设|如果|以后|下次|其中|另外|另找|不是|并非|没有|不含|不包括|第$", before):
                continue
            if re.match(r"供应商|客户|经销商|合作方", after) or not (TOTAL_BEFORE.search(before) or TOTAL_AFTER.match(after)):
                continue
            if number(claim[1]) != len(owners):
                return True
    return False


def names(text, prior=()):
    result = set(prior)
    for match in HEADING.finditer(text):
        name = re.sub(r"^(?:仅|只|现|再|本次|本轮|另外)?(?:更正|更新|修订|补充|核对|核实|复核|确认|来自)", "", match[1])
        if len(name) >= 3 and not GENERIC.search(name):
            result.add(name)
    return result


def sections(text, subjects, selected_aliases=None):
    aliases = {subject: subject for subject in subjects}
    stems = {name: re.sub(r"(?:" + SUFFIX + r")$", "", name) for name in subjects}
    counts = Counter(stems.values())
    aliases.update({stem: name for name, stem in stems.items() if len(stem) >= 2 and counts[stem] == 1 and stem not in aliases})
    aliases.update({short: name for short, name in (selected_aliases or {}).items() if name in subjects})
    # Learn a shorthand from an actual row heading. A shared prefix cannot bind a row to one firm.
    for label in re.findall(r"(?:^|[\n。；;])\s*[-*#\s]*([\u4e00-\u9fffA-Za-z]{2,9})\s*[*]*[：:]", text):
        matches=[name for name, stem in stems.items() if stem.startswith(label)]
        if len(matches)==1:
            aliases[label]=matches[0]
    cursor, subject = 0, None
    if aliases:
        pattern = "|".join(map(re.escape, sorted(aliases, key=len, reverse=True)))
        # “规格不同的是乙厂” attributes the preceding predicate to the following name.
        text=re.sub(r'(["“「]?(?:规格|人数|人员配置)(?:不同|相同|一致|各异)["”」]?)(?:的)?是('+pattern+r')',
                    lambda m:m[2]+"："+m[1],text)
        for match in re.finditer(pattern, text):
            if match.start() > cursor:
                yield subject, text[cursor:match.start()]
            subject, cursor = aliases[match[0]], match.end()
    yield subject, text[cursor:]


def measurements(text):
    observed = defaultdict(dict)
    result = {}
    for clause in re.split(r"[。；;，,！？\n]", text):
        if HYPOTHETICAL.search(clause):
            continue
        if MISSING_PEOPLE.search(clause):
            result["人员配置"] = "unknown"
        shared = SHARED.search(clause)
        groups = list(GROUP.finditer(clause))
        for index, group in enumerate(groups):
            part = clause[group.end():groups[index + 1].start() if index + 1 < len(groups) else len(clause)]
            for field, pattern in FIELD_PATTERNS.items():
                value = pattern.search(part)
                if field == "规格" and not re.search(r"规格|型号", clause) and re.search(r"订单号|合同号|批号|单号|工单号", part):
                    continue
                if value:
                    observed[field][group[1]] = measurement(field, value)
        if shared:
            for field, pattern in FIELD_PATTERNS.items():
                if pattern.search(clause[shared.end():]):
                    result[field] = "same"
    for field, readings in observed.items():
        if len(readings) >= 2:
            result[field] = "same" if len(set(readings.values())) == 1 else "different"
    return result


def measurement(field, match):
    if field == "规格":
        return match[1].upper()
    value = Decimal(match[1])
    return value * 60 if field == "时长" and match[2] == "小时" else value
