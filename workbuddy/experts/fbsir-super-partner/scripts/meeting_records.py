"""Keep the reported quantity and the recorded approval outcome tied to their source."""
from decimal import Decimal
import re
import meeting_sales
import meeting_sales_report

import meeting_entities
from meeting_context import discussion_terms
import meeting_revisit
import meeting_production


NUMBER = r"\d+(?:\.\d+)?"
UNIT = r"批|件|套|箱|台|吨|千克|公斤|米"
READING = re.compile(r"(?:完成|报产|产出|生产了?|报了|产量为|记录为|一张|另一张)\s*(" + NUMBER + r")\s*(" + UNIT + r")")
PAIR = re.compile(r"(?:产量|产出|报产数|单上|两张[^，。\n]{0,5}单)(?:分别)?(?:写着|记着|记了|为|是)?\s*(" + NUMBER
                  + r")\s*(" + UNIT + r")?\s*[、和与]\s*(" + NUMBER + r")\s*(" + UNIT + r")")
OUTPUT_CONTEXT = re.compile(r"报产|产量|产出|班次|两班")
DIFFERENCE = re.compile(r"(?:相差|差额(?:为|是)?|多出|少了)\s*(" + NUMBER + r")\s*(" + UNIT + r")")
NUMERIC_TOTAL = re.compile(r"(?:这|以上|上述|上述这|以下|下面这)?(?:三|3)个(?:已知)?(?:数字|数值|数)(?!量|据)")
RECORD_COUNT = re.compile(r"记录(?:的)?(?:总数|条数|数目|张数)|(?:报产单|报产记录|记录|工单)(?:共计|一共|总共|合计|共|有)?\s*(?:两|二|2)[条张份]|(?:两|二|2)[条张份](?:报产单|报产记录|记录|工单)")
STATES = {"required": "原件只写要批准，结果未说明", "unknown": "结果待核", "granted": "已经获批", "pending": "尚未获批"}
ACTION = {"支出": re.compile(r"支出|开支|用款|花钱|经费|费用|材料[费钱款]|原料款|试验费|检测费"),
          "公布": re.compile(r"对外(?:公布|发布|披露|公示|发出|发(?=这|那|本|结果|的?批准|[还尚未没已须需]|$))|(?:结果|消息|数据|材料)(?:往|向)外发|公布|公开发布|发布|披露")}
APPROVAL = r"(?:批准|获批|批复|审批|核准|签批|批|同意)"
POLICY = re.compile(r"(?:需|须|要|得|应)[^，,。；;\n]{0,12}" + APPROVAL + r"|另批|报批")
PENDING = re.compile(r"(?:尚未|还未|未获|未|还没(?:有)?|没(?:有)?|尚无|未能)(?:拿到|得到|获得|取得|获)?(?:正式|书面)?"
                     + APPROVAL + r"|(?:还没|没有|尚未|未)签(?:字|批)?|(?:批准|批复)(?:都|均|也)?(?:还|尚)?(?:没有|没到|未取得)|待批(?:中)?|已被(?:否决|驳回)")
GRANTED = re.compile(r"(?:已经|已|确已|刚刚|刚|都已|均已)(?:经|取得|获得|拿到|得到|通过)?(?:书面|正式)?"
                     + APPROVAL + r"|(?:已经|刚刚|已|刚)签(?:了字?|字|过字?|(?=[\s，。、；）)]|$))|批下来了|批好了|批过了|同意了")
UNKNOWN = re.compile(r"(?:批没批|批了没|是否.{0,10}(?:批|同意)|有没有.{0,5}(?:批|同意)|(?:未写|没(?:有)?(?:写|说|记)|未注明|未说明|待查|待核|不清楚|未知|未明).{0,9}(?:批|同意)|(?:批准|批复|审批)(?:结果|情况|状态)?(?:尚|仍)?(?:未知|待核|待查|不明|未写))")
NO_PROOF = re.compile(r"(?:(?:没|未|无|没有|未能)(?:有|看到|见到|找到|附上|提供|见|附|拿到)?[^，。]{0,12}(?:凭据|凭证|批件|记录|证明|文件)|(?:凭据|凭证|批件|记录|证明|文件)[^，。]{0,5}(?:没看到|还没拿到|未取得))")
NON_ASSERTION = re.compile(r"如果|假设|假如|一旦|若(?:是|已|未|尚|有|两|批)|能否|即使|不(?:代表|意味着|能说|等于)|不能(?:说|认定|推断)|"
                           r"未(?:经|获).{0,10}(?:批|同意).{0,7}(?:不得|不能|不可|不要)|"
                           r"(?:批|批准|获批|审批)(?:之前|以前|前|以后|之后|后)(?:再|才|方|先|不|别|[，,。]|$)")
ANAPHORA = re.compile(r"两项|两件|二者|两者|都|均|这项|这笔|其批准")
IMPLIED_MISSING = re.compile(r"(?:都|均)(?:还|尚)?(?:没(?:有)?|未)(?:取得|拿到|获得)")
SENTENCE = re.compile(r"[。；;！!？?\n]")
TRIAL_MATERIAL = re.compile(r"(?:小试|打样|试制)(?:用|所需|这一轮|这次|的){0,3}(?:材料钱|材料费|材料款|原料款)")
NOT_THIS_EXPENSE = re.compile(r"(?:不是|并非|不含|不包括|不用于|没用来付)(?:付|给|这次|这轮|本次|本轮|的|用来){0,4}$")
UNCLEAR_EXPENSE = re.compile(r"(?:是不是|是否(?:是|用于)?|说不准|不确定|没看清|不知道|没写明)(?:付|给|这次|这轮|本次|本轮|的|用来){0,4}$")
PURPOSE_MISSING = re.compile(r"(?:用途|用在哪)[，,：: ]?(?:我们?|这轮|这次|都|均|也|还|仍|尚|目前|暂时|原文|批条上?){0,5}"
                            r"(?:没见到|没看到|不清楚|没写|未写|未说明|待核|待查|等你(?:拿原件)?[核查对])")
SHIFT_OWNER = re.compile(r"([甲乙AB])(?:班|组)", re.I)
ONE_DAY = re.compile(r"(?:在|于)?(?:一天|一日|一个工作日|同一日|当天|当日)(?:之?内|里|的(?:一个|一)班次)?(?:就|便|已)?(?:完成|完工|做完|生产|收工)")
HYPOTHETICAL = re.compile(r"如果|假如|假设|若|即使|是否|能否|未证实|未说明|尚无依据|没有证据|无凭据|不能说|不能断定|不能确认|不代表|没记|不知|没法确定")
DAY_DENIED = re.compile(r"(?:并非|并未|没有|没能|未能|不是)(?:在|于)?(?:当天|当日|一天内)(?:完成|做完|完工)|跨(?:天|日)|用(?:了)?(?:两|二|2)天")
RETRACTED_DAY = re.compile(r"(?:替换|撤回|收回|纠正|改掉|更正|未说|没说|没写|未说明|没有)(?:上一条|上句|上一句|先前|原先|刚才|中|里|所谓|提到|说的|的)*\s*$")


def shift_clauses(part):
    matches = list(SHIFT_OWNER.finditer(part))
    for i, match in enumerate(matches):
        end = matches[i+1].start() if i+1 < len(matches) else len(part)
        yield match[1].upper(), part[match.end():end]


def reported_details(text):
    text=meeting_sales.expense_wording(text)
    found = {}
    for clause in re.split(r"[，,。；;！？?\n]", text):
        signer = meeting_sales.expense_signer(clause)
        if signer:
            found["费用签批人称谓"] = signer
        match = TRIAL_MATERIAL.search(clause)
        if not match or re.search(r"如果|假如|假设|若|要是|即使|万一|(?:下周|明天|以后|稍后|改天|准备).{0,6}(?:申请|报批)|另外(?:再)?申请", clause):
            continue
        prefix = clause[:match.start()]
        if UNCLEAR_EXPENSE.search(prefix):
            found.update({"小试材料用途":False, "明言非小试材料":False})
        elif NOT_THIS_EXPENSE.search(prefix):
            found.update({"小试材料用途":False, "明言非小试材料":True})
        elif not HYPOTHETICAL.search(clause):
            found.update({"小试材料用途":True, "明言非小试材料":False})
    if re.search(r"(?:用途|用在哪).{0,6}(?:我刚才说错|以新批条为准|改为其他|不再是材料)", text):
        found["小试材料用途"] = False
    for part in re.split(r"[，,。；;！？?\n]", text):
        if HYPOTHETICAL.search(part):
            continue
        for owner, tail in shift_clauses(part):
            found["有班次" + owner] = True
            if ONE_DAY.search(tail) or re.search(r"\d{1,2}月\d{1,2}[日号].{0,9}(?:完成|做完|完工)", tail):
                found["单日完成" + owner] = True
            if DAY_DENIED.search(tail):
                found["单日完成" + owner] = False
    return found


def check_details(text, data):
    for sentence in SENTENCE.split(text):
        if data.get("小试材料用途") and PURPOSE_MISSING.search(sentence) and not re.search(r"用途(?:明细|的细项)|具体分项|如果|假设", sentence):
            raise ValueError("批条所指的是本次小试的材料钱。金额、具体用料和是否实际付款可另核。")
        def quoted(match):
            if (ONE_DAY.search(match[0]) and (RETRACTED_DAY.search(sentence[:match.start()])
                    or re.match(r"(?:这句|这个说法|这一说法|的说法)?(?:错了|不对|有误|无依据|没有依据|不成立)", sentence[match.end():]))):
                return ""
            return match[0]
        for part in re.split(r"[，,]", meeting_entities.QUOTED.sub(quoted, sentence)):
            if HYPOTHETICAL.search(part):
                continue
            if data.get("明言非小试材料") and reported_details(part).get("小试材料用途"):
                if re.search(r"(?:这笔(?:钱|款)|(?:批|签|批准)的(?:就?是|确实是)).{0,12}(?:小试|打样|试制)", part):
                    raise ValueError("本人已说明这笔批准款另有用途。按本次批条写，其他申请分别核对。")
            for owner, tail in shift_clauses(part):
                if data.get("有班次" + owner) and not data.get("单日完成" + owner) and ONE_DAY.search(tail) and not DAY_DENIED.search(tail):
                    raise ValueError(owner + "班的原话给了班次，完成日期和是否跨日须按本班记录核对。")


def read_quantities(text):
    if not OUTPUT_CONTEXT.search(text):
        return None
    readings = READING.findall(text)
    if len(readings) != 2:
        pair = PAIR.search(text)
        if not pair:
            return None
        readings = [(pair[1], pair[2] or pair[4]), (pair[3], pair[4])]
    if readings[0][1] != readings[1][1]:
        return None
    return [readings[0][0], readings[1][0], readings[0][1]]


def approval_states(text):
    for sentence in SENTENCE.split(meeting_sales.expense_wording(text)):
        targets = set()
        for clause in re.split(r"[，,（(）)]|但是|不过|而(?=对外|发布|公布|支出)|(?<=签)、|(?<=批)、|(?<=字)、|(?<=准)、|(?<=了)、", sentence):
            clause = clause.strip()
            if not clause:
                continue
            named = {name for name, pattern in ACTION.items() if pattern.search(clause)}
            if named:
                targets = named
            elif not (ANAPHORA.search(clause) or len(targets)==1 and re.match(
                    r"(?:他|她|老板|负责人)(?:现在|这次|目前)?(?:还|尚|刚|已|没|未).{0,5}(?:批|同意)", clause)):
                continue
            if not targets or NON_ASSERTION.search(clause):
                continue
            if NO_PROOF.search(clause):
                state = "required" if re.search(r"批|同意", clause) else None
            elif UNKNOWN.search(clause):
                state = "unknown"
            elif PENDING.search(clause) or (not named and IMPLIED_MISSING.search(clause)):
                state = "pending"
            elif GRANTED.search(clause):
                state = "granted"
            elif POLICY.search(clause):
                state = "required"
            else:
                state = None
            if state:
                for name in targets:
                    yield name, state
    yield from shared_approval_outcomes(text)


PAIR_REFERENCE = re.compile(r"这?(?:两项|两件|两种)(?:各自|批准|审批|批复|结果)?|二者|两者|两项各自")
PAIR_OUTCOME = re.compile(r"(?:都|均|皆)(?:还|仍|尚|目前|已|已经|确实)*"
                          r"(?P<negative>没(?:有)?|未(?:曾)?|尚无)|(?:都|均|皆)(?P<positive>已(?:经)?|刚刚|刚)")
APPROVAL_OBJECT = re.compile(r"取(?:得|到)|拿到|获(?:得|批|准)|签(?:批|字)|批(?:准|复|了)|同意")
NEW_SUBJECT = re.compile(r"签单|销售|客户|回访|产量|工单|报产|交货|库存|人员|型号|规格|交班|验收|回执|凭据|凭证|单据|生产日期")


def shared_approval_outcomes(text):
    """Resolve an omitted approval noun only within its current subject and paragraph."""
    for paragraph in text.splitlines():
        discussed = set()
        pair = False
        for clause in re.split(r"[。！？?；;，,]", paragraph):
            named = {name for name, pattern in ACTION.items() if pattern.search(clause)}
            if named:
                discussed.update(named)
                pair = len(named) == 2
            elif NEW_SUBJECT.search(clause):
                discussed.clear()
                pair = False
            if len(discussed) == 2 and PAIR_REFERENCE.search(clause):
                pair = True
            if not pair or NON_ASSERTION.search(clause) or re.search(r"是否|未说明|尚待|未确认|未写|凭据|凭证|回执|复印件", clause):
                continue
            status = PAIR_OUTCOME.search(clause)
            if status and APPROVAL_OBJECT.match(clause[status.end():]):
                for name in sorted(discussed):
                    yield name, "pending" if status["negative"] else "granted"


def apply_claims(prior, claims):
    result = dict(prior)
    for action, state in claims:
        if state != "required" or action not in result:
            result[action] = state
    return result


# What must be checked about the former shifts, and for which decision?
# Record the fields separately; an explicit gate on one field never gates the rest.
HISTORY_FIELDS = {
    "人员配置": r"人员(?:配置)?|人手|配员",
    "班次日期": r"班次日期|当班日期",
    "生产日期": r"生产日期|生产日",
    "日期": r"(?<!生产)(?<!班次)(?<!当班)日期|哪天",
    "规格": r"规格|料号",
    "用时": r"用时|时长|工时",
    "跨日": r"跨日|跨天",
}
OLD_BASIS = re.compile(r"旧班|原班|两班|两个班|各班|当班|当时|旧单|旧工单|过去|历史|原单|班次日期|原班表|老班表")
NEXT_DESIGN = re.compile(r"(?:本次|这次|本轮|下轮|新试|新一轮|下一轮|小试用的).{0,7}(?:规格|人员|用时|排班)")
TRIAL_DEBATE = re.compile(r"(?:谈|讨论|商量|商议|提议|提请|提出|选择|表决|列入议程|上会).{0,26}(?:要不要试|要不要做|是否试|是否小试|试不试|能否小试|小试|试点|试一小次|试一轮|试做)|(?:小试|试点).{0,8}(?:提议|上会讨论)")
REVIEW_FIELDS = re.compile(r"核齐|核清|查清|对齐|查齐|查实|核对|查全|核实|查回|回查|补齐|补全|拿到|确认")
BEFORE_REVIEW = re.compile(r"先|必须|须|需要|得|等到|前要|前先|取决于|前提")
AFTER_REVIEW = re.compile(r"才(?:能|可|可以|谈)?|方(?:可|能)|然后|再|以后|之后|后可|(?:之)?前[，, ]*(?:不得|不能|先不)")
NOT_A_GATE = re.compile(r"无[须需]|不用|不必|无需等|不要求|不影响|不妨碍|不以|并非前提|不作为|不构成|不再要求|取消.{0,6}要求|不能说|说法.{0,4}不对|这句.{0,4}(?:有误|错了|不成立)")
OPTIONAL_REVIEW = re.compile(r"若(?:选择|选)暂缓|(?:选项|选择)(?:一|二).{0,6}等一等|我(?:个人)?(?:建议|倾向|想|宁愿)|可考虑|可以先|不妨|若愿意|供选择")


def old_review_claims(text):
    for sentence in re.split(r"[。；;！？!?\n]", text.replace("**", "")):
        if not OLD_BASIS.search(sentence) or not REVIEW_FIELDS.search(sentence):
            continue
        debate = TRIAL_DEBATE.search(sentence)
        if not debate or NEXT_DESIGN.search(sentence) and not re.search(r"旧|原来|历史|当时|过去",sentence):
            continue
        before, after = sentence[:debate.start()], sentence[debate.end():]
        # Both orders occur naturally, including a comparison and a trial joined by 或.
        # A statement about execution after the discussion starts its own action.
        after = re.split(r"[，,](?=(?:但|而|至于|不过)?(?:真正|实际|真要)(?:启动|开试|开工|花钱|付|支出|公布|发布))",after,maxsplit=1)[0]
        review_after = REVIEW_FIELDS.search(after) and BEFORE_REVIEW.search(after)
        review_before = REVIEW_FIELDS.search(before) and AFTER_REVIEW.search(before+" "+debate[0][:2])
        if not (review_before or review_after):
            continue
        condition = before if review_before else after
        if "，" in condition and review_after:
            # A separate plan for a later action does not gate the preceding choice.
            if re.search(r"(?:可以先|现在可|可先|随时可|今天可|会上可|照常)|(?:；|另就|至于)",sentence[:debate.end()]):
                continue
        fields = {name for name, pattern in HISTORY_FIELDS.items() if re.search(pattern,condition)}
        if not fields and re.search(r"旧单|原单|旧班表|历史资料|老班表",condition):
            fields = {"旧班记录"}
        if fields:
            yield fields, not bool(NOT_A_GATE.search(sentence)), bool(OPTIONAL_REVIEW.search(sentence))


PROPOSAL_ACTOR = r"项目提出人|提出人|提案人|厂主|本人|我"
PROPOSAL_RIGHT = re.compile(rf"(?P<person>{PROPOSAL_ACTOR})(?:(?:有权|可以?|能)(?:提出|提议|提请)(?:试点|小试|试做)|.{{0,4}}有提议权)")
LIMITED_PROPOSAL = re.compile(
    rf"(?P<person>{PROPOSAL_ACTOR})(?:(?P<only>只有|仅有)(?:小试|试点)?提议权|(?P<can>只能|仅能|仅可)(?:提议|提请)(?:小试|试点|试做)?)"
    rf"|(?P<document>原件|授权书|授权单|便签|批条|文件)(?:只|仅)(?:授予|授给|赋予|给了)(?P<recipient>{PROPOSAL_ACTOR})?(?:小试|试点)?提议权")
QUOTED_TEXT = re.compile(r'“[^”]*”|‘[^’]*’|「[^」]*」|『[^』]*』|"[^"\n]*"')
def stated_proposal_limits(text, protected=(), default_actor=None):
    narrative = QUOTED_TEXT.sub(lambda m: " " * len(m[0]), text)
    for phrase in protected:
        if phrase:
            narrative = narrative.replace(phrase, " " * len(phrase))
    for match in LIMITED_PROPOSAL.finditer(narrative):
        lead=re.split(r"[。；;，,！？!?\n]", narrative[:match.start()])[-1]
        if re.search(r"(?:并非|不是(?:说)?|不能说|未(?:说明|写明)|没(?:有)?(?:说|写明|规定)|不代表|不等于|是否|假如|如果|若|难道|误写为|错写为)\s*$",lead):
            continue
        if re.match(r"(?:吗|么|时|的话|[？?])", narrative[match.end():]):
            continue
        actor=match["person"] or match["recipient"] or default_actor
        if not actor:
            continue
        if match["document"]:
            yield actor,match.span(),match["document"]+"写明"+actor+"可以提议"
        else:
            modal="only" if match["only"] else "can"
            yield actor,match.span(modal),"有" if modal=="only" else "可以"

def ground_proposal_limit(text, data, protected=()):
    """Retain a stated permission without adding an exclusive restriction."""
    if not data.get("可提议试点"):
        return text
    limits=data.get("明订提议权限上限",{})
    actor=data.get("提议人")
    for person,(start,end),replacement in reversed(list(stated_proposal_limits(text,protected,actor))):
        if person!=actor or limits.get(person):
            continue
        text=text[:start]+replacement+text[end:]
    return text

PROPOSAL_WITHDRAWN = re.compile(r"(?:取消|撤回|撤销).{0,12}提议权|(?:提出人|提案人|我).{0,5}(?:不再有|没有)提议权")


HISTORIC_SOURCE = r"(?:两班|各班|当班|旧班次|原班次|车间|当时|历史)(?:各自|当时|的|生产|报产|工单|班次){0,4}(?:记录|原单|报表|工单)|(?:两|这两)张报产单"
SALES_SOURCE = r"(?:销售|客户|回访|交易|买方|成交)(?:的|后续|原始){0,3}(?:凭据|凭证|单据|签单|回执)"
JOINT_REVIEW = re.compile(
    rf"(?:等到|拿到|取得|补齐|集齐|等|待|核齐)(?:了)?(?:(?:{HISTORIC_SOURCE})\s*(?:及|与|和|以及|、)\s*(?:{SALES_SOURCE})|"
    rf"(?:{SALES_SOURCE})\s*(?:及|与|和|以及|、)\s*(?:{HISTORIC_SOURCE}))(?:两项|两样)?(?:都)?(?:齐备|齐全|齐了|备齐|到齐)?"
    r"(?:之?后|以后|，)?\s*(?:才(?:能|可)?|方可|再)(?:重新|综合)?(?:判断|决定|评估|重议|讨论)"
)
SEPARATE_REVIEW = "旧班次能否比较，按各班当时的记录判断。销售进展另按相应的客户凭据核实"
WAIT_SOURCE_LIMIT = re.compile(
    r"(?:等待|暂缓|等一等|等)(?:期间|下去|下来|一段时间)?(?:也|就)?(?:只(?:能|会)|仅能)(?:得到|获得|查到|看到|核到)"
    r"(?:(?:旧|过去|原来|历史)(?:的)?(?:班次|生产|报产)(?:的)?(?:核对结果|记录|数据)|(?:旧单|原单)的核对结果)"
    r"[，,、]\s*(?:拿不到|得不到|不会有|没有|看不到|查不到)(?:任何|别的|其他|更多)?(?:新信息|新情况|新消息|其他信息|别的消息)")

def wait_source_claims(text, protected=()):
    narrative=QUOTED_TEXT.sub(lambda m:" "*len(m[0]),text)
    for phrase in protected:
        if phrase:
            narrative=narrative.replace(phrase," "*len(phrase))
    for match in WAIT_SOURCE_LIMIT.finditer(narrative):
        lead=re.split(r"[。；;！？!?\n]",narrative[:match.start()])[-1]
        if re.search(r"(?:若|如果|假设|并非|不是说|不代表|不能说|是否|难道)\s*$|(?:只谈|单就|仅就|只看)(?:试验|试做|小试|产量)(?:数据|读数)?(?:而言)?[，,\s]*$",lead):
            continue
        if not re.match(r"(?:吗|么|[？?])",narrative[match.end():]):
            yield match

def ground_wait_sources(text, data, keep):
    if data.get("销售线索/回访")!="意向" or not data.get("报产事实") or data.get("原件明订暂缓仅可核旧单"):
        return text
    for match in reversed(list(wait_source_claims(text,keep))):
        text=text[:match.start()]+"暂缓可以回查旧班记录；本次试做的新数据要在试做后取得，客户有无新反馈另查销售记录"+text[match.end():]
    return text
HISTORIC_CHECK = r"(?:[这两三四五六各几0-9]+项(?:可比|比较)?(?:条件)?|(?:两班|各班|历史|比较)(?:的)?条件)(?:都|全部|逐项)?(?:核清|核齐|核实|查清|查齐)"
PROOF_CHECK = r"(?:客户|销售|交易)?(?:的)?(?:凭据|凭证|单据)(?:都|全部)?(?:补齐|齐备|齐全|到齐|核清|核实)"
SHORT_REVIEW = re.compile(rf"(?:{HISTORIC_CHECK}[、，,\s]*(?:并且|以及|并|和|与)?{PROOF_CHECK}|"
                          rf"{PROOF_CHECK}[、，,\s]*(?:并且|以及|并|和|与)?{HISTORIC_CHECK})"
                          r"(?:之?后|以后|时)[，,\s]*(?:才(?:能|可)?|方可|再)(?:决定|定|讨论|判断|提议|上会)"
                          r"(?:要不要(?:转|办|做)?(?:小试|试点)|是否(?:转|办|做)?(?:小试|试点))?")

VISIT = r"(?:客户|买家|对方|客人)?(?:是否|有没有|有无|究竟有没有|到底有没有)?(?:回访|回来了解|再次到店)"
TRADE_PROOF = (r"(?:(?:已签回的?)?(?:签单|签约|销售合同|订单|实物验收|验收|付款|打款|回款|到账)"
               r"(?:的)?(?:凭据|凭证|回执|单据|记录|单)?(?:、|或|和|及|与|或者|以及)?)+"
               r"(?:凭据|凭证|回执|单据|记录|单)?")
NEEDS = r"(?:必须(?:先)?(?:见到|取得|拿到|有|看)?|要等(?:到)?|须(?:先)?(?:有|见到|取得)?|只有(?:取得|拿到|有)?|等到(?:有|拿到|取得|收到)?|(?:等|待)(?:有|拿到|取得|收到))"
DECIDE_VISIT = r"(?:核实|确认|判断|认定|核对|登记|能算)"
VISIT_GATE = re.compile(
    rf"(?P<forward>{VISIT})(?:这件事|情况|这项|是否成行|属实)?[，,]?\s*(?:也|要|先)?{NEEDS}\s*"
    rf"(?P<docs>{TRADE_PROOF})(?:到位|齐全|齐)?(?:之?后|时)?(?:才(?:能|可)?|再)(?:作)?{DECIDE_VISIT}"
    rf"|{NEEDS}\s*(?P<before>{TRADE_PROOF})(?:到位|齐全|齐)?(?:之?后|时)?[，,]?\s*"
    rf"(?:才(?:能|可)?|再)(?:作)?{DECIDE_VISIT}(?P<reverse>{VISIT})"
)
VISIT_EVIDENCE = "客户是否回访，可核对销售跟进记录或客户回复"


def visit_requirements(text):
    for match in VISIT_GATE.finditer(text):
        before = re.split(r"[。；;！？?\n]", text[:match.start()])[-1]
        if re.search(r"(?:不用|不必|无需|并非|不能说|不代表|没有规定|不要求)\s*$", before):
            continue
        quoted = any(before.rfind(start) > before.rfind(end) and end in text[match.end():]
                     for start,end in (("“","”"),("「","」"),("‘","’")))
        if quoted:
            continue
        docs = match["docs"] or match["before"]
        names = sorted({meeting_sales.NAMES[int(item.lastgroup[1:])] for item in meeting_sales.ACTION.finditer(docs)})
        if re.search(r"回款|到账", docs):
            names.append("到账")
        if names:
            yield match, {"单据": names, "任选一种": bool(re.search(r"或", docs))}


def followup_grounding(text, data, keep=(), *, fix=False):
    if not (meeting_sales.ledger(data) or data.get("回访凭据约定")):
        return text
    for match, rule in reversed(list(visit_requirements(text))):
        if rule in data.get("回访凭据约定", []) or any(match[0] in phrase for phrase in keep):
            continue
        if not fix:
            raise ValueError(VISIT_EVIDENCE + "。成交各环节的单据仅在本题原件明订时作为回访的必要凭据。")
        text = text[:match.start()] + VISIT_EVIDENCE + text[match.end():]
    return text


def demands_same_production_date(text):
    for line in text.splitlines():
        if not re.search(r"效率|单位(?:用时|工时|时间)产量", line):
            continue
        for match in re.finditer(r"(?:只有|必须|须|一定要)(?P<conditions>[^。；;！？\n]{1,65}?)"
                                 r"(?:[，,]?\s*才(?:能|可|算)?|才能)", line):
            before = line[:match.start()]
            conditions = match["conditions"]
            if re.search(r"并非|不要求|不用|不是说|不能说", re.split(r"[。；;]", before)[-1]):
                continue
            named = re.search(r"同一天|同日|日期.{0,12}(?:相同|一致)", conditions)
            referred = (re.search(r"这些|上述各项|这几项", conditions) and re.search(r"相同|一致", conditions)
                        and re.search(r"日期|同一天|同日", before[-110:]))
            if named or referred:
                return True
    return False


def review_matches(text):
    candidates = list(JOINT_REVIEW.finditer(text))
    for match in SHORT_REVIEW.finditer(text):
        # Resolve short labels such as “四项” and “凭据” in this paragraph.
        context = text[:match.end()].rsplit("\n", 1)[-1]
        if re.search(r"两班|各班|旧班|生产记录|报产|比较条件|可比条件",context) and re.search(r"销售|客户|回访|签单|付款",context):
            candidates.append(match)
    for match in sorted(candidates,key=lambda item:item.start()):
        before=re.split(r"[。；;！？?\n]",text[:match.start()])[-1]
        if any(before.rfind(opening)>before.rfind(closing) and closing in text[match.end():] for opening,closing in (("“","”"),("「","」"),("‘","’"))):
            continue
        if not (NOT_A_GATE.search(before) or re.search(r"(?:不用|无需|不必|并非|不能说|不一定要|我建议|我宁愿)\s*$",before)):
            yield match


def separate_review(text, records, keep=()):
    if len(records)!=1:
        return text
    data=next(iter(records.values()))
    text=ground_proposal_limit(text,data,keep)
    text=ground_wait_sources(text,data,keep)
    text=followup_grounding(text, data, keep, fix=True)
    if data.get("两种依据共同复议") or not data.get("报产事实") or not meeting_sales.ledger(data):
        return text
    matches=list(review_matches(text))
    for match in reversed(matches):
        if any(phrase and match[0] in phrase for phrase in keep):
            continue
        tail=text[match.end():]
        if tail and tail[0] not in "，,。；;！!？?\n ":
            raise ValueError(SEPARATE_REVIEW+"。若两项都是同一决定的门槛，请以原材料的明确约定为准。")
        lead=text[:match.start()]
        if match.re is SHORT_REVIEW:
            lead=re.sub(r"(?:触发(?:条件)?|再议(?:条件|门槛))[：:]\s*$","分开核实。",lead)
        text=lead+SEPARATE_REVIEW+tail
    return text


def review_paragraphs(paragraphs, records, keep=()):
    if len(records)!=1:
        return paragraphs
    data=next(iter(records.values()))
    reviewed=[]
    option=()
    index=0
    while index<len(paragraphs):
        paragraph=paragraphs[index]
        index+=1
        field=meeting_revisit.FIELD.search(paragraph)
        if (field and not paragraph[field.end():].strip() and index<len(paragraphs)
                and not meeting_revisit.OPTION.match(paragraphs[index]) and not meeting_revisit.FIELD.match(paragraphs[index])):
            joined=paragraph+paragraphs[index]
            grounded=meeting_revisit.ground(joined,data,keep,option)
            if grounded!=joined:
                option=meeting_revisit.option_at(paragraph,option)
                reviewed.append(separate_review(grounded,records,keep))
                index+=1
                continue
        grounded=meeting_revisit.ground(paragraph,data,keep,option)
        option=meeting_revisit.option_at(paragraph,option)
        reviewed.append(separate_review(grounded,records,keep))
    return reviewed


def update_old_review(data, text):
    meeting_revisit.collect(data, text)
    if any(wait_source_claims(text)):
        data["原件明订暂缓仅可核旧单"]=True
    rules = [rule for _, rule in visit_requirements(text)]
    if rules:
        data["回访凭据约定"] = rules
    if demands_same_production_date(text):
        data["原件限定效率比较须同日"] = True
    if list(review_matches(text)):
        data["两种依据共同复议"] = True
    granted=PROPOSAL_RIGHT.search(text)
    limited=list(stated_proposal_limits(text,default_actor=granted["person"] if granted else data.get("提议人")))
    if PROPOSAL_WITHDRAWN.search(text):
        data["可提议试点"]=False
    elif granted:
        data["可提议试点"]=True
        data["提议人"]=granted["person"]
    elif limited:
        data["可提议试点"]=True
        data["提议人"]=limited[0][0]
    limits=dict(data.get("明订提议权限上限",{}))
    for actor,_,_ in limited:
        limits[actor]=True
    for actor in limits:
        if re.search(re.escape(actor)+r"(?:现在|现已|也|还|另)?(?:有权|获准|可以自行|可自行)(?:决定|批准|启动|开试)",text):
            limits[actor]=False
    if limits:
        data["明订提议权限上限"]=limits
    explicit = dict(data.get("其他议事条件", {}))
    explicit.update(discussion_terms(text))
    if explicit:
        data["其他议事条件"]=explicit
    gates=dict(data.get("提议前回查",{}))
    for statement in re.split(r"(?<=[。；;！!?？])|\n",text):
        if statement.rstrip().endswith(("?", "？")) or re.search(r"是不是|是否必须|能否先",statement):
            continue
        for fields, required, optional in old_review_claims(statement):
            if optional:
                continue
            gates.update({name:required for name in fields})
    if gates:
        data["提议前回查"]=gates


def proposal_guidance(records):
    notes=[]
    for owner,data in records.items():
        if not (data.get("可提议试点") and (data.get("报产事实") or data.get("产量"))):
            continue
        required=[n for n,on in data.get("提议前回查",{}).items() if on]
        person=data.get("提议人","项目提出人")
        who=("你" if person in ("我","本人") else ((owner+"的") if owner else "")+person)
        first="判断过去班次的效率，回查各班当时的记录。"
        if required:
            choice=who+"按原件先核"+"、".join(required)+"，再提请讨论小试。"
        elif any(data.get("其他议事条件",{}).values()):
            choice=who+"有提议权，小试的议事条件按本题明文办理。"
        else:
            choice=who+"现在可以提出小试，会上可以先讨论方向。"
        actions="实际花钱和对外公布，各按该项原件所定的批准办理。" if {"支出","公布"}<=data.keys() else ""
        notes.append(first+choice+actions)
    return "".join(notes)


def check_proposal_basis(text, records):
    owners=set(records)-{""}
    for owner,section in meeting_entities.sections(text,owners):
        data=records.get(owner or "",{})
        if not data.get("可提议试点") or not (data.get("报产事实") or data.get("产量")):
            continue
        allowed={k for k,v in data.get("提议前回查",{}).items() if v}
        for fields,required,optional in old_review_claims(section):
            if required and not optional and fields-allowed:
                raise ValueError(proposal_guidance({owner or "":data}))

def collect(prior, sources, prompt):
    """Conflicting independent originals remain open. Explicit user updates take precedence."""
    records = {owner:dict(data) for owner, data in prior.items()}
    names = meeting_entities.names("\n".join([*sources, prompt]), set(prior) - {""})
    fresh = {}
    for source in sources:
        for owner, section in meeting_entities.sections(source, names):
            data = fresh.setdefault(owner or "", {})
            data.update(reported_details(section))
            update_old_review(data, section)
            for field, statement in meeting_sales.claims(section).items():
                data[field] = statement if data.get(field, statement) == statement else "待核"
            claims = apply_claims({}, approval_states(section))
            for field, value in claims.items():
                if value == "required":
                    data.setdefault(field, value)
                elif data.get(field, value) in (value, "required"):
                    data[field] = value
                else:
                    data[field] = "unknown"
            actual = meeting_production.observed(section)
            pair = read_quantities(section) if actual and len(actual["readings"]) == 2 else None
            if pair:
                data["产量"] = pair if data.get("产量", pair) == pair else None
            if actual:
                data["报产事实"] = meeting_production.combine(data.get("报产事实"), actual)
    for owner, data in fresh.items():
        written = dict(records.get(owner, {}).get(meeting_sales.SOURCE_SALES, {}))
        for field, value in data.items():
            if field.startswith(("销售动作/", "销售凭据/", "销售线索/", "销售范围/", "销售合称/")):
                written[field] = value if written.get(field, value) == value else "待核"
        if written:
            data[meeting_sales.SOURCE_SALES] = written
        if "报产事实" in data:
            data["报产事实"] = meeting_production.combine(records.get(owner, {}).get("报产事实"), data["报产事实"])
        records[owner] = apply_claims(records.get(owner, {}), data.items())
    for owner, section in meeting_entities.sections(prompt, names):
        owner = owner or ""
        data = apply_claims(records.get(owner, {}), approval_states(section))
        data.update(reported_details(section))
        update_old_review(data, section)
        meeting_sales_report.update(data, section)
        actual = meeting_production.observed(section)
        pair = read_quantities(section) if actual and len(actual["readings"]) == 2 else None
        if pair:
            data["产量"] = pair
        if actual:
            data["报产事实"] = meeting_production.combine(data.get("报产事实"), actual, correction=True)
        records[owner] = data
    return {owner:data for owner, data in records.items() if data}


def guidance(records):
    notes = []
    for owner, data in records.items():
        facts = []
        if data.get("产量"):
            first, second, unit = data["产量"]
            delta = abs(Decimal(first) - Decimal(second))
            facts.append(f"两条产量读数分别为{first}{unit}、{second}{unit}，差额{delta}{unit}。条数是一项，两笔产量各有一个读数，差额由这两笔算得")
        facts.extend(name + STATES[data[name]] for name in ACTION if name in data)
        if sale := meeting_sales.guidance(data):
            facts.append(sale)
        if data.get("费用签批人称谓"):
            facts.append(data["费用签批人称谓"]+"签的是这笔费用批条")
        if data.get("小试材料用途"):
            facts.append("提到的钱用于本次小试材料；金额、用料细项和实付情况按各自原话核对")
        elif data.get("明言非小试材料"):
            facts.append("本人已说明这笔批准款不是用来付本次小试材料。按本人说出的实际用途写")
        if facts:
            notes.append((owner + "的记录表明，" if owner else "") + "。".join(facts) + "。")
    return (" " + "".join(notes) if notes else "") + proposal_guidance(records)


def meeting_opening(records, request):
    if not re.search(r"等一等|暂缓|缓一缓", request) or not re.search(r"试一小次|小试|试一次", request):
        return ""
    summary = meeting_production.facts_text(records)
    if not summary:
        return ""
    pairs = meeting_production.current(records)
    comparison = ("判断原来两班能否比较，以各班当时的记录为准。" if len(pairs)==1 and
                  len(next(iter(pairs.values()))["readings"])==2 else "要比较旧班次，需要相应班次当时的记录。")
    decisions = ""
    if len(records)==1:
        data=next(iter(records.values()))
        if data.get("支出")=="required" and data.get("公布")=="required":
            decisions="实际启动由有权的人决定。若要花钱，支出前取得该笔批准；若要对外发，发出前取得该次公布批准。"
    return (summary +
            "等一等，可以回查原单。试一小次，可以按统一口径留下新数据。"
            +comparison+"会上要选的方向是等一等还是试一小次。"+decisions)


def failed_meeting_text(opening, records):
    """Use the same selected readings and the latest sales evidence for a chat handoff."""
    paragraphs = [opening]
    for owner, data in records.items():
        sales = meeting_sales.guidance(data)
        if sales:
            visit = "销售手记记有可能回访。" if data.get("销售线索/回访") == "意向" else ""
            paragraphs.append((owner + "，" if owner else "") + visit + sales + "。")
    paragraphs.append("这次还没制成一页文件，这份判断先留在聊天里。需要打印稿和可编辑稿时，在这里说“再给我一页会议稿”就可以。")
    return "\n\n".join(paragraphs)


def validate(text, records, preserved=()):
    check_proposal_basis(text, records)
    text = text.replace("**", "").replace("　", " ")
    for owner, section in meeting_entities.sections(text, set(records) - {""}):
        data = {**records.get("", {}), **records.get(owner, {})}
        if ground_proposal_limit(section,data,preserved)!=section:
            raise ValueError("按便签写明提出人可以提议小试。能否决定实际启动，以相应授权为准。")
        check_details(section, data)
        book = records.get(owner or "", {})
        if review_paragraphs(section.splitlines(),{owner or "":data},preserved) != section.splitlines():
            raise ValueError(SEPARATE_REVIEW + "。经营会能否讨论按会议自己的约定。")
        if data.get("费用签批人称谓"):
            signer=data["费用签批人称谓"]
            has_order=any(row.get("销售动作/签单")=="已发生" for row in meeting_sales.ledger(book).values())
            for clause in re.split(r"[，,。；;！？?\n]",section):
                if meeting_sales.NON_ASSERTION.search(clause):
                    continue
                if not has_order and re.search(r"(?:已(?:经)?|刚|确认)签单|签单(?:按原话)?已(?:经)?发生",clause):
                    raise ValueError("本次签字批准的是材料支出。客户是否签单需要对应的订单记录。")
                named=meeting_sales.expense_signer(clause)
                if signer=="老板" and named and named!="老板":
                    raise ValueError("费用批条只写老板签字，请照原称谓写。")
                if not data.get("可提议试点") and re.search(r"(?:你|您|我|本人|项目提出人)(?:们)?(?:本来|确实|已经)?(?:有|享有|拥有|获授)(?:小试|试点)?提议权",clause):
                    if not re.search(r"若|如果|假设|即使|不代表|不能由|未说明|未写",clause[:re.search(r"提议权",clause).start()]):
                        raise ValueError("本题只交代支出和对外发布的审批。请按本人明说的职责写，提议权限有依据时再列。")
        followup_grounding(section, book, preserved)
        meeting_sales.validate(section,book)
        has_shift_records = data.get("报产事实") or data.get("产量") or (data.get("有班次甲") and data.get("有班次乙"))
        if has_shift_records and not data.get("原件限定效率比较须同日") and demands_same_production_date(section):
            raise ValueError("回查各班的日期、用时和生产条件，再选同口径的产量与效率指标。原件只给两笔产量时，差额是产量之差。")
        for action, stated in approval_states(section):
            if action in data and stated in ("granted", "pending") and stated != data[action]:
                raise ValueError(action + "的批准情况请按原件写。" + action + STATES[data[action]] + "。")
        if not data.get("产量"):
            continue
        first, second, unit = data["产量"]
        delta = abs(Decimal(first) - Decimal(second))
        for sentence in re.split(r"[。！？?\n]", section):
            for claim in NUMERIC_TOTAL.finditer(sentence):
                before = sentence[:claim.start()]
                after = sentence[claim.end():]
                if (NON_ASSERTION.search(before) or re.search(r"(?:并非|不是|别写成|不能合称|不能算作)\s*$", before)
                        or re.match(r"[”」’]?\s*(?:的说法)?(?:不对|有误|不成立)", after)):
                    continue
                # A count, two outputs and their difference have three roles
                # but four entries. A subtotal restricted to the outputs and
                # their difference is valid even when a record count is nearby.
                referent = after if re.match(r"\s*(?:[：:]|(?:仅|只|分别)?(?:指(?:的是)?|是|为))", after) else before
                if (RECORD_COUNT.search(referent) and re.search(r"差额|相差|读数差|产量差", referent)
                        and (re.search(r"各条产量|各班产量|两笔产量|两项产量|每条产量", referent)
                             or all(re.search(re.escape(x) + r"\s*" + unit, referent) for x in (first, second)))
                        and not re.search(r"不(?:含|计|包括|算|含在内).{0,10}(?:条数|张数|记录)", sentence)):
                    raise ValueError("请分别写明记录条数、两笔产量和算出的差额。" + guidance({"":data}))
        for part in SENTENCE.split(section):
            if NON_ASSERTION.search(part):
                continue
            for claim in DIFFERENCE.finditer(part):
                if claim[2] == unit and Decimal(claim[1]) != delta:
                    raise ValueError("请按两条原始产量计算同单位的差额。" + guidance({"":data}))
            maximum = max(Decimal(first), Decimal(second))
            ceiling = re.search(r"(?:只有|仅有|总共(?:只有)?|一共(?:只有)?)\s*(两|二|\d+)\s*" + unit
                                + r"(?!次记录|记录|样品|样本|合格|抽检|抽查|不合格)", part)
            ordinal = re.search(r"(?:没有|并无)第(三|四|\d+)" + unit + r"(?!记录|报表)", part)
            counts = {"两": 2, "二": 2, "三": 3, "四": 4}
            if ceiling and re.search(r"甲组|乙组|[一二甲乙]班|其中|抽样|抽查|另选|建议|试做|下一批|下次",
                                     re.split(r"[，,：:]", part[:ceiling.start()])[-1]):
                ceiling = None
            mislabels = re.search(r"(?:两|这两)" + unit + r"(?:的差额|分别出自)|(?:原件|单据|单子)(?:里)?记的(?:就)?是这两" + unit, part)
            if ((ceiling and maximum > Decimal(counts.get(ceiling[1], ceiling[1])))
                    or (ordinal and maximum >= Decimal(counts.get(ordinal[1], ordinal[1])))
                    or (mislabels and maximum > 2)):
                raise ValueError("请把记录条数和报产数量分开写。" + guidance({"":data}))
