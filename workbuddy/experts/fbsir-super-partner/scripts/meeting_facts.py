"""Checks for the specific factual distinctions in a family-business decision card."""
import re
import meeting_records
import meeting_sales
from meeting_actions import action_facts, assess
from meeting_context import topic_facts

SHIFT = re.compile(r"班次|两个班|两班")
SAME_DAY = re.compile(r"同(?:在|属|为)?(?:一[天日]|日)|(?:当天|一天)(?:内|中)的?不同班次|一天内各一[个個]班次")
UNKNOWN = re.compile(r"是否|能否|尚待|待[核查确补]|未(?:知|明|说明|注明|确认|核实)|不(?:详|清楚|一定|能|足)|不能|无法|无从|假如|若|如果|即使|须核|需核|尚缺|不可|并非|并不|不同日|没有|别写|不要")
PROPOSAL_ONLY = re.compile(r"(?:只能|仅(?:能|可|有)|只有).{0,8}提[议案]|(?:提出人|接班人|本人|我)(?:可以?|能)提议|仅[为有属]?提议权|可以?提议试点")
START_APPROVED = re.compile(r"(?:已批准|明确授权|有权决定|可自行决定|可以直接决定|已经批准|可直接启动).{0,9}(?:启动|试点|小试)|(?:小试|试点).{0,5}已(?:批准|获批)")
SPEND_PENDING = re.compile(r"(?:支出|花钱|用款|垫[钱资]|赊销|追加材料费|材料费).{0,22}(?:待批|审批|另批|批准|确认)")
PUBLISH_PENDING = re.compile(r"(?:对外公布|公布|对外发布|对外披露).{0,13}(?:待批|审批|另批|批准|确认)")
INTENT_ONLY = re.compile(r"(?:可能.{0,4}回访|仅为线索|口头问过|口头意向|说会付|未(?:下单|签单)|没(?:有)?(?:签单|下单))")
ORDERED = re.compile(r"已(?:经)?(?:签单|下单|确认订单)|已收到订单")
SCHEDULE_ONLY = re.compile(r"(?:能排|能安排|可排|有权排|自行排|可决定).{0,15}(?:自提|时段|空档)|(?:只获|只有|只负责|仅有|仅获)排期")


NO_TRIAL_SUBJECT = re.compile(r"(?:没有|缺(?:少)?|尚无|找不到)(?:本次|这次|开试的|小试的)?(?:可(?:供|用于)验收的样件|可验收的样品|验收对象)|(?:验收对象|待验样件)(?:仍未确定|未定|还没有)")
NEW_MEASUREMENT = re.compile(r"新小试|下一轮(?:小试|数据)|下轮(?:试验|数据)|新采(?:样|集)|新(?:的)?数据|统一口径.{0,12}(?:试一次|采一轮)")
FILL_OLD_GAPS = re.compile(r"(?:补上|补齐|填上|填补)(?:了|这|这些|原来|先前|上轮|过去|原有|此前|旧班次|两班|的|各项|几项)*"
                           r"(?:待核(?:的)?(?:项|事实|条件)|原(?:单|记录)的?缺口|历史(?:资料|缺口)|旧班次的?缺口"
                           r"|(?:可比)?条件(?:不齐|不全|未齐)(?:的|留下的)?缺口)")

DATED_FIELDS = re.compile(r"(?:补上|补齐|填上|填补)(?:原单|旧单|旧班次记录|原来两班记录)(?:上|里)?"
                          r"(?:缺少|缺|漏记|没有写|未记)(?:的)?(?P<fields>(?:生产日期|班次日期|日期|各班用时|用时|规格|人员配置|人员|工时)"
                          r"(?:(?:、|及|和|与)(?:生产日期|班次日期|日期|各班用时|用时|规格|人员配置|人员|工时))*)")



# Identify the source of a purported repair and the period of the record it
# would change. The original form can be recovered from contemporaneous papers,
# while an observation made in a later trial belongs to that trial.
TRIAL_OBSERVATION = re.compile(NEW_MEASUREMENT.pattern +
    r"|(?:本(?:次|轮)|这(?:次|轮)|新一轮|下(?:次|轮)|下一轮)(?:的)?(?:试做|试产|试验|小试|试测|试样|新记录|测量结果|读数)"
    r"|新(?:一组|一轮|测的|取得的)?(?:读数|测量结果|试验结果|观察结果)|本次(?:新)?数据")
PAST_RECORD = (r"(?:旧|历史|当时|过去|原来|以往|上(?:一)?(?:班|轮|次)|先前)(?:的)?"
               r"(?:那|这|两|个|份|张|原|班次|班组|班|轮|的|生产|现场|报产){0,5}"
               r"(?:记录|台账|工单|原单|班报|报表|登记表)")
RECORD_GAP = PAST_RECORD + r"(?:中|上|里|当中)?(?:留下|留出|未记|缺失)?(?:的)?(?:缺口|空白|缺项|漏项|空项)"
FILL = r"(?:补上|补齐|补全|补足|补回|填上|填补|填齐|填回|填好|弥补)"
TRANSFER = re.compile(r"(?P<modal>(?:(?:借此|以此|据此|从而|拿来|用来|用于|就|便|也|将|可以|能够|能|可|足以))*)"
                      r"(?P<relation>(?:" + FILL + r")" + RECORD_GAP + r"|(?:把|将)" + RECORD_GAP + FILL + r"(?:来|去)?)")
LOOK_UP_ORIGINAL = re.compile(r"回查|查回|翻查|调阅|查阅|调取|找回|翻出|核对.{0,8}(?:原单|当时的|旧记录)|凭(?:原单|当时)|用(?:当时的|旧工单|原台账)")
EXCLUDED_TRANSFER = re.compile(r"(?:不|未|别|未必|不足|不能|不该|不应|没法|无法|难以|不可|并非|不要|能否|是否)"
                               r"(?:直接|再|仅凭|凭|拿|用|据此|说|认为|当作|意味着|表示|来|去|这(?:次|组)的新?数据|该组数据)*$")
QUOTES = re.compile(r'“[^”]*”|「[^」]*」|『[^』]*』|"[^"\n]*"')

def misplaced_trial_evidence(text, protected=()):
    reading = QUOTES.sub(lambda m: " " * len(m[0]), text)
    for phrase in protected:
        if phrase:
            reading = reading.replace(phrase, " " * len(phrase))
    for match in TRANSFER.finditer(reading):
        lead = re.split(r"[。！？!?\n；;]", reading[:match.start()])[-1]
        observed = list(TRIAL_OBSERVATION.finditer(lead))
        if not observed or LOOK_UP_ORIGINAL.search(lead[observed[-1].end():]):
            continue
        current = re.split(r"[，,]|但是|而是|不过|但", lead)[-1].rstrip()
        following = reading[match.end():]
        if EXCLUDED_TRANSFER.search(current) or re.match(r"(?:吗|么|要靠|仍要靠|得靠|需(?:要)?回查|必须回查)", following):
            continue
        yield match


def separate_trial_fields(text,keep):
    for match in reversed(list(misplaced_trial_evidence(text,keep))):
        text=text[:match.start()]+"不能据此"+text[match.start("relation"):]
    for match in reversed(list(DATED_FIELDS.finditer(text))):
        before=re.split(r"[。；;！？?\n]",text[:match.start()])[-1]
        if (not NEW_MEASUREMENT.search(before) or re.search(r"不能|无法|不应|不可|回查|查阅旧|取回旧",before)
                or any(p and (p in match[0] or match[0] in p) for p in keep)
                or any(q.start()<=match.start()<q.end() for q in re.finditer(r"“[^”]*”|「[^」]*」|『[^』]*』",text))):
            continue
        text=text[:match.start()]+"记录本次的"+match["fields"]+"。原来两班仍需各查当时的原单"+text[match.end():]
    return text


def clauses(text):
    return [p for p in re.split(r"[。！？!？\n；;，,]", text) if p.strip()]


def confirms(pattern, text):
    return any(pattern.search(part) and not UNKNOWN.search(part) for part in clauses(text))


def confirms_start(text):
    # A question or an unidentified decision-maker is not an award of authority.
    for part in clauses(text):
        match = START_APPROVED.search(part)
        if (match and not UNKNOWN.search(part)
                and not re.search(r"提议|提请|建议",match[0])
                and not re.search(r"谁|何人|哪(?:位|方|个岗位)|待定|站不住|不成立|不等于|不表示|未(?:指定|指明|列出|授予|给出)|待查授权",part)
                and not re.search(r"有权决定.{0,10}(?:启动|小试|试点)(?:的)?(?:人|者|岗位)(?:$|尚|仍|待|须核|需要核)",part)):
            return True
    return False


def evidence(text):
    has_shifts = bool(SHIFT.search(text))
    dated = re.findall(r"(?:甲组|乙组)[^。；，,\n]{0,12}?(\d{1,2}月\d{1,2}[日号])", text)
    same_date = has_shifts and (confirms(SAME_DAY, text) or
                                len(dated) == 2 and dated[0] == dated[1] and "甲组" in text and "乙组" in text)
    return {**action_facts(text), **topic_facts(text),
        "shifts": has_shifts, "same_day": same_date,
        "proposal_only": bool(PROPOSAL_ONLY.search(text)), "start_approved": confirms_start(text),
        "spend_pending": bool(SPEND_PENDING.search(text)), "publish_pending": bool(PUBLISH_PENDING.search(text)),
        "intent_only": bool(INTENT_ONLY.search(text)), "order_confirmed": confirms(ORDERED, text),
        "no_trial_subject": any(NO_TRIAL_SUBJECT.search(part) and not re.search(r"是否|如果|若|假设", part) for part in clauses(text)),
        "schedule": bool(SCHEDULE_ONLY.search(text)),
        "mixed_payments": bool(re.search(r"口头意向|说会付|口头问过",text) and re.search(r"到账|实收",text)),
    }


def merged(*records):
    return {key: any(record.get(key) for record in records) for key in evidence("")}


def corrected(previous, text):
    overrides = dict(previous)
    fresh = evidence(text)
    if fresh["same_day"]:
        overrides["same_day"] = True
    if re.search(r"并非同日|不是同一天|两班日期不同|(?:是否同日|两班日期).{0,3}(?:未知|待核|未确认)",text):
        overrides["same_day"] = False
    if fresh["start_approved"]:
        overrides["start_approved"] = True
    if fresh["proposal_only"] or re.search(r"(?:撤回|撤销|取消).{0,7}(?:启动|小试|试点)(?:许可|授权|批准)",text):
        overrides["start_approved"] = False
    if fresh["trial_pay_first"]:
        overrides["trial_pay_first"]=True
    elif re.search(r"(?:取消|撤回|免除|免收|不用|无需|不必).{0,10}(?:先付费|先付款|预付|检测费)|(?:试验|小试|开试)改为免费",text):
        overrides["trial_pay_first"]=False
    return overrides


def validate(text, facts):
    meeting_records.validate(text, facts.get("record_facts", {}),facts.get("meeting_verbatim",()))
    assess(text,facts)
    if facts["shifts"]:
        if next(misplaced_trial_evidence(text, facts.get("meeting_verbatim", ())), None):
            raise ValueError("本轮小试能留下本轮的观察。旧班次记录的缺项要回查当时的资料。")
        for sentence in re.split(r"[。；;！？\n]", text):
            pieces = re.split(r"[，,]", sentence)
            for index, part in enumerate(pieces):
                if (FILL_OLD_GAPS.search(part) and NEW_MEASUREMENT.search("，".join(pieces[max(0,index-1):index+1]))
                        and not re.search(r"不能|无法|不可|不负责|并非|不用于|不用来", part)):
                    raise ValueError("分清要核的两件事。原来两班的资料要回查各班原单。新小试可按同一尺度留下一组新数据。")
            claim=re.search(r"(?:小试|试跑|试制).{0,16}(?:补齐|还原|证明|推回|倒推).{0,20}(?:原来|以往|历史|原两班|两个旧班次|日期、规格、人员.{0,4}待核事实)",sentence)
            if claim and not re.search(r"不能|无法|不(?:会|能据此|等于)|回查|查阅|调取|找回|核对原",sentence):
                raise ValueError("过去两个班次的日期、规格、人员要查各自原件。下一次小试可以按统一口径记录新数据。")
    dated=any(field.split("/")[-1]=="班次日期" for field in facts.get("comparison",{}))
    if facts["shifts"] and not dated and not facts["same_day"] and confirms(SAME_DAY, text):
        raise ValueError("请分别保留两个班次各自的日期口径。两班是否同日须有本题原件。")
    if facts["proposal_only"] and not facts["start_approved"] and confirms_start(text):
        raise ValueError("请把提出建议与获准实际启动小试分开，逐项核准谁能决定。")
    recorded_sale = any(row.get("销售动作/签单") == "已发生"
                        for data in facts.get("record_facts", {}).values()
                        for row in meeting_sales.ledger(data).values())
    if facts["intent_only"] and not (facts["order_confirmed"] or recorded_sale):
        asserts_order = any(ORDERED.search(part) and not (UNKNOWN.search(part) or meeting_sales.NON_ASSERTION.search(part))
                            for part in clauses(text))
        if asserts_order:
            raise ValueError("原件只记回访或口头意向。可以说已见到什么凭据，是否签单和整笔是否成交还要各自核实。")
    if facts["intent_only"] and not facts.get("no_trial_subject"):
        for sentence in re.split(r"[。；;！？\n]", text):
            if (re.search(r"回访|签单|付款凭据|成交", sentence) and NO_TRIAL_SUBJECT.search(sentence)
                    and not re.search(r"如果|若|不(?:代表|等于|说明|能据此说)", sentence)):
                raise ValueError("销售手记只交代客户的进展。是否有可用于内部小试的样件和验收对象，需要这家工厂的相应记录。")
    if facts["spend_pending"] and (facts["schedule"] or facts["proposal_only"]):
        funding = re.compile(r"(?:接班人|提出人|我|本人|值班人).{0,7}(?:有权|可自行|可直接|能自行|已获准).{0,7}(?:垫资|垫钱|追加(?:材料费|费用)|赊销|动用资金)|(?:追加材料费|垫资).{0,2}已(?:批准|获批)")
        if confirms(funding,text):
            raise ValueError("请将已获排期或提议权与追加材料费、垫资等需要另批的行动分开。")
    if facts["mixed_payments"]:
        all_paid = re.compile(r"(?:两家|两笔|三笔|双方|全部|两位)(?:客户|款|均|都|已经|已|定金|订金|的|都已|均已|货款|皆){0,5}(?:到账|实收|支付定金|交了定金)")
        if confirms(all_paid,text):
            raise ValueError("请按原件分别写明到账款项和口头意向。")
    if (facts["spend_pending"] and facts["publish_pending"] and not facts.get("stated_disclosure_condition")
            and not facts.get("start_action_gates",{}).get("publish")):
        joint = re.search(r"(?:小试|试点|内部核对)(?:开始|启动|前|之前).{0,12}(?:同时|须先|须|需要先|必须先).{0,12}(?:支出|用款).{0,10}(?:公布|披露).{0,9}(?:同意|批准)", text)
        if joint and not UNKNOWN.search(text[max(0,joint.start()-4):joint.start()]):
            raise ValueError("请把支出与对外公布的批准条件分别写在对应行动下，核实小试自身的条件。")
