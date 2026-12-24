"""Read the dates of two production shifts without attributing one shift's date to the other."""
import re
from datetime import date

SHIFT_PAIR=re.compile(r"两(?:个)?(?:班次|班|组)|两组|甲(?:班|组).{0,100}?乙(?:班|组)",re.S)
FIELD="班次日期"
DATE_WORDS=r"同一天|同一日|同日|同日期|同一个日期|当天(?:内|中)的?不同班次|一天内各一[个個]班次"
DIFFERENT=r"(?:不在|不是|并非|非)(?:同一天|同一日|同日)|不同(?:日期|一天|日)|分属两天|(?:两个班次|两班|两组|生产)(?:的)?日期(?:不同|不一致)|隔天(?:生产|完成)|相隔(?:一|\d+)天"
RELATION=re.compile("(?P<different>"+DIFFERENT+")|(?P<same>"+DATE_WORDS+r"|(?:两班|两组|生产)日期(?:相同|一致))")
MISSING=re.compile(r"日期.{0,8}(?:待核|待查|还要去查|仍需查|不明|未(?:写明|说明|给出|记载|知)|没有记录|无记录|缺证)|"
                   r"(?:未注明|未写明|未给出|没有记录).{0,5}日期")
HEDGE=re.compile(r"是否|能否|是不是|无法|无从|未必|可能|不一定|待核|待查|无证|没有证据|"
                 r"不能(?:确认|据此|推定|断定|写成|认定)|不(?:意味着|代表|等于)|不(?:应|可)据此|假设|假如|如果|即使|若.{0,12}(?:同|不同)|"
                 r"建议|拟(?:在|于)|下次|今后|计划|以后|尽量|题目未说明|未注明|未确认|谁也没说")
DATE=re.compile(r"(?:(?P<year>\d{4})\s*[年/-]\s*)?(?P<month>\d{1,2})\s*[月/-]\s*(?P<day>\d{1,2})\s*(?:日|号)?")
GROUP=re.compile(r"(甲|乙|A|B)(?:组|班)(?!次)",re.I)
CLAUSE=re.compile(r"[。；;\n，,！？]|不过|然而|但是|但")
ALTERNATIVE=re.compile(r"(?:同日|同一天|相同|一致|不同日|不同)(?:还是|或是)(?:不同日|不同|不一致|同日|同一天|相同|一致)")


def compared_dates(text):
    stamped={}
    for clause in CLAUSE.split(text):
        if HEDGE.search(clause):
            continue
        groups=list(GROUP.finditer(clause))
        for index,g in enumerate(groups):
            part=clause[g.end():groups[index+1].start() if index+1<len(groups) else len(clause)]
            m=DATE.search(part)
            if not m:
                continue
            year=int(m['year']) if m['year'] else None
            month,day=int(m['month']),int(m['day'])
            try:date(year or 2000,month,day)
            except ValueError:continue
            stamped[g[1].upper()]=(year,month,day)
    if len(stamped)!=2:
        return None
    first,second=stamped.values()
    if first[1:]!=second[1:] or first[0] and second[0] and first[0]!=second[0]:
        return "different"
    if first[0]==second[0]:
        return "same"
    return None


def relations(text):
    # Keep negative qualifications and their quoted claim together.
    text=re.sub(r"[，,：:]\s*(?=(?:这一说法|这个说法)?(?:无(?:凭据|证据)|待核|未证实|题目未说明|材料没写))","",text)
    for part in CLAUSE.split(text):
        if (ALTERNATIVE.search(part) or re.search(r"假如|假设|如果|即使|下次|今后|建议|计划|拟在|以后|若.{0,12}(?:同|不同)",part)
                or re.search(r"到账|合同|签约|付款|发货|开票|提货",part) and not re.search(r"班|甲组|乙组|两组|生产日期",part)):
            continue
        for match in RELATION.finditer(part):
            before = part[:match.start()]
            if re.search(r"(?:不要求|无需|不用|不必|要求|规定|只有|只看|只比较|必须)(?:两(?:个)?(?:班次|班|组))?(?:安排在|生产在|是|在|为)?\s*$", before):
                continue
            if HEDGE.search(part) or MISSING.search(part):
                yield "unknown"
            else:
                yield match.lastgroup
        if MISSING.search(part) and not RELATION.search(part):
            yield "unknown"
    dated=compared_dates(text)
    if dated:yield dated


def evidence(text,existing):
    if existing:
        # Preserve dated evidence in clauses preceding a follow-up question.
        text="，".join(part for part in CLAUSE.split(text)
                       if MISSING.search(part) or not re.search(r"是否|是不是|能否|[吗么]\s*[？?]?$",part))
    states=list(relations(text))
    if states:
        return states[-1]
    if not existing and SHIFT_PAIR.search(text) and re.search(r"(?:完成|做了?|产出|生产|加工)\s*\d+|\d+\s*(?:批|台|件|箱)",text):
        return "unknown"
    return None

