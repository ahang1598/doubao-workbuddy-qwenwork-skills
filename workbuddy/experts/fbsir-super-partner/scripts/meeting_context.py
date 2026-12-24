"""Bind decision advice to the reader, the action under discussion and its actual prerequisites."""
import re

TOPICS = {
    "credit": r"赊销|赊账|赊购",
    "advance": r"垫资|垫钱|垫款|垫付",
    "publish": r"对外(?:公布|披露|发布|公示)|公布|刊发",
    "pay": r"支出|用款|花钱|经费|费用|材料费|试验费|检测费|付费|付款|预付",
    "equipment": r"双机|两台|单台|并发设备",
    "old_orders": r"老单|旧单|原订单|现有订单",
}
TRIAL = r"(?:开试|开工|启动|开始小试|开始试验|开机|试验|试制|试跑)"
PAYMENT = r"(?:支出|用款|花钱|付费|付款|支付|缴(?:纳|清|费)|预付|付清|费用获批|材料费|检测费|试验费)"
PRIOR_PAYMENT = re.compile(
    TRIAL + r"(?:之)?前.{0,9}(?:须|需|必须|要|先|得).{0,12}" + PAYMENT + r"|" +
    TRIAL + r"(?:须|需|必须|要)先.{0,6}" + PAYMENT + r"|"
    r"(?:先|必须|只有|未|不|没有).{0,7}" + PAYMENT + r".{0,16}(?:才|方可|不得|不能).{0,6}" + TRIAL
)
PRE_PROPOSE = re.compile(r"(?:提议|提请|递交建议|报方案)(?:前|须先|必须先).{0,12}(?:付款|支付|用款|启动批准|费用批准)")
ACTOR_CLAUSE = re.compile(r"(?:未经|须经|需经|须由|需由|要由|由|须|要)([\u4e00-\u9fff·、]{1,24}?)(?:共同|联合|同时)?(?:批准|审批|核准|双签)")
GENERIC = re.compile(r"有权|授权|另行|另办|分别|相关人|批准人|负责人待|某人|待确定|待指定")
PROPOSE = re.compile(r"只(?:能|许|做|到|作|供|负责)?[“「]?(?:提请|提议|准备)|仅(?:供|作|准备与|做|限)?(?:提议|提请|准备)|提请(?:前|须先|必须先)|提议前")
GATE = re.compile(r"启动条件|开试条件|开试前提|(?:启动|开试|小试|试点|准备提请)(?:之前|前须|前需|前必须|前要)|(?:齐备|批准|获批|付款|付清|付费)后.{0,7}(?:才能|才可|方可)?(?:开试|启动|提请)|前提(?:是|为|逐项|[：:])")
LATER = re.compile(r"如需|若需|如发生|若涉及|实际(?:动用|支出|发生|付款|实施)时|费用.{0,7}(?:另批|另核)|届时|不构成.{0,8}前提|无需先")

# These conditions appeared as binding requirements in delivered trial proposals.
# They may be adopted by the meeting, or already required by an identified source.
TRIAL_REQUIREMENTS = {
    "old_orders": r"(?:老单|旧单|原订单|现有订单).{0,4}(?:交期|交付|受保护|不受影响)",
    "approver": r"审批人|批准人|签字人",
    "acceptance": r"验收(?:标准|判据|口径|条件|合格|通过)",
    "calibration": r"(?:口径|规格|人员|配员).{0,9}校准|校准.{0,9}(?:口径|规格|人员|配员)",
    "machine_time": r"可用机时|机器时段|机台时间",
}
BINDING_TRIAL = re.compile(r"(?:开试|开工|启动|开机|试跑|试产)(?:的)?(?:前提|条件|之前须|前必须|前须|前需|前要)|(?:后(?:方可|才能|才可|可|再)?|才能|才可|方可|才)(?:开试|开工|启动|开机|试跑|试产)")
PROPOSED_TERM = re.compile(r"建议.{0,16}(?:会上|约定|考虑|选作|采用|选择)|提议.{0,12}(?:约定|选作|采用)|供(?:本次)?会议(?:讨论|选择)|由(?:经营会|会议|本人)决定是否|拟议门槛|可选条件|待会上(?:选择|决定|确认)")


def trial_requirements(text):
    terms = {}
    for clause in re.split(r"[。；;！？\n]", text):
        if not BINDING_TRIAL.search(clause) or PROPOSED_TERM.search(clause):
            continue
        # Later corrections can remove the requirement for one action alone.
        mandated = not re.search(r"取消|撤回|不再要求|无需|并非.{0,4}前提|不(?:作为|构成).{0,6}前提", clause)
        for term, expression in TRIAL_REQUIREMENTS.items():
            if re.search(expression, clause):
                terms[term] = mandated
    return terms


DISCUSSION = r"(?:再次讨论|重新讨论|讨论|复议|重议|再议|商议|表决|提请|提议|选择|二选一)"
MEETING_CHOICE = re.compile(r"(?:批准|获批|签字|同意)后(?:再|才|方可)?(?:由|让)?(?:会上|经营会|会议|董事会)(?:先|再)?(?:选定|决定|选择|表决|分工|讨论)")
PROPOSAL_SEQUENCE = re.compile(r"先(?:由|在)?(?:会上|会议|经营会)?.{0,26}(?:选定|确定|划定|定好|校准).{0,25}[，,、 ]*(?:才(?:能|可)?|再|方可)(?:由)?(?:项目)?(?:提出人|提议人|本人)?(?:提请|提议)")
DISCUSSION_GATE = re.compile(DISCUSSION+r".{0,12}(?:取决于|以.{0,4}为前提|之前必须|前必须|前须|前需|前先|须先|必须先|要先)|"
    r"(?:齐备|到位|补齐|明确|完成|批准|获批|审批|核准|同意|通过|确认|签字|反馈|到账)(?:了|以后|后)?[，, ]*(?:才(?:能|可|许)?|方可|方能|再)(?:据本材料|由会上|就此|重新|再次|在会上|进入)?"+DISCUSSION)
RESUBMISSION=re.compile(r"(?:批准|获批|同意|签字|完成|齐备|核准)(?:以后|后)[，, ]*(?:可|可以|才可|才能|方可|再)?(?:再次|重新|再行|再)?(?:提(?:交|请)(?:本次|下次|经营|决策)?会(?:议)?|上会(?:讨论|复议)?)")
DECISION_TERMS = {
    "approval": r"批准|获批|审批|核准|同意|签字|双签",
    "spend": r"支出|用款|付款|用钱",
    "publish": r"公布|披露|对外发布",
    "feedback": r"客户(?:回访|反馈)|回访(?:结果|反馈)|客户.{0,5}答复",
    "calibration": TRIAL_REQUIREMENTS["calibration"]+r"|校准(?:结果|完成)",
    "acceptance": TRIAL_REQUIREMENTS["acceptance"],
    "limit": r"停试(?:边界|条件|点)|停止边界",
}
SALES_EVIDENCE = {
    "复议/签单": r"签单|签约|(?:签订|签好|签下|签了|签回|落实为|转成|拿到|收到)(?:正式|采购|销售)?(?:合同|单子|单|订单)|订单|采购合同",
    "复议/验收": r"验收(?!标准|口径|流程|条件|办法|方式|指标|判据)|验货签收",
    "复议/收付款": r"(?:付|收)(?:了|到|齐|清)?款|回款|到账|到款|支付凭[据证]|银行回单",
    "复议/客户凭据": r"(?:客户|买方|销售|回访|对方).{0,22}(?:凭据|凭证|单据|回执|书面证明)",
}
REOPEN = r"(?:再(?:次)?(?:提(?:请|交)?|谈|议|讨论|上会)|重提|重议|重新(?:上会|讨论)|复议|再定(?=[，,。；;\s]|$))"
EVIDENCE_BEFORE_REOPEN = re.compile(
    r"(?:(?<!何)时|[之以]?后)[，, ]*(?:才(?:能|可|可以)?|方(?:能|可))?" + REOPEN
    + r"|(?:才(?:能|可|可以)?|方(?:能|可))" + r"(?:" + REOPEN + r"|上会|讨论)"
)
WAIT_FOR_REOPEN = re.compile(r"(?:等到|要等|先等|得等|待|等(?=拿|收|签|验|客户|对方|甲方|买方|销售|回访)).{1,65}?" + REOPEN)
CHECK_IF_AVAILABLE = re.compile(r"(?:核[对实]|查[清看明]|确认|了解|看看).{0,5}(?:有无|是否|有没有)")
APPROVAL_WORD = re.compile(r"批准|审批|核准|签字|同意")
APPROVER_PREFIX = re.compile(r"须经|需经|经由|经(?!理|营|费|办|销)|由|先获|获得|获|取得|规定|要求|必须先|须先|待|[：:]")


def discussion_approvers(sentence):
    for clause in re.split(r"[，,；;]", sentence):
        for action in APPROVAL_WORD.finditer(clause):
            if clause[action.end():].startswith("人"):
                continue
            candidate = re.sub(r"(?:的|审核|审阅|书面|亲自|共同|联合)+$", "", APPROVER_PREFIX.split(clause[:action.start()])[-1].strip())
            if (not re.fullmatch(r"[\u4e00-\u9fff·、]{2,18}", candidate)
                    or re.search(r"讨论|确认|先行|必须|尚未|不用|是否|完成|各项|两项|这项|另行|支出|付款|公布|对外|决定|重新|经营会二选一", candidate)):
                continue
            for person in re.split(r"以及|与|和|及|、", candidate):
                if len(person) >= 2:
                    yield person
NO_GATE = re.compile(r"不(?:必|用|需|须)(?:等|先)|无须(?:等|先)|无需(?:等|先)|取消|撤回|不以.{0,36}为前提")
ALL_EXECUTION = re.compile(r"(?:执行|实施|开试|启动)(?:的)?前提.{0,6}(?:逐项|全部|一并).{0,12}(?:待确认事项|待核事项|各项条件)|(?:全部|所有)待确认事项.{0,12}(?:才可|方可|才能)(?:执行|实施|开试|启动)")
RELEASE = r"(?:释放|保留|解锁|取消暂留|转为确认)(?:该|这个|这一)?(?:自提)?(?:时段|档期|空档)?"
TRANSFER = r"(?:定金|押金|货款|款项|预付款|本周.{0,5}到期款)?(?:到账|回款|收款)(?:记录|凭据)?|(?:收到|收齐)(?:定金|押金|款项)"
SLOT_PAYMENT_RULE = re.compile(r"(?:凭|据|对照|核对|检查|用).{0,24}(?:"+TRANSFER+").{0,26}"+RELEASE+
    r"|"+RELEASE+r".{0,13}(?:要看|凭|依据|用|对照|看|取决于).{0,19}(?:"+TRANSFER+r")|"
    r"(?:若|如|待|在|只有|未|没有).{0,8}(?:"+TRANSFER+r").{0,16}(?:才|即|就|则|后|方可)?"+RELEASE)

def discussion_terms(text):
    result={}
    for sentence in re.split(r"[。；;！？\n]",text):
        # An absent sales document is a limit on what can be claimed. It only
        # gates the next meeting if the source connects that document to a decision.
        if PROPOSED_TERM.search(sentence):
            continue
        conditions = [sentence[:gate.start()] for gate in EVIDENCE_BEFORE_REOPEN.finditer(sentence)]
        if not conditions:
            conditions = [sentence[:gate.end()] for gate in WAIT_FOR_REOPEN.finditer(sentence)]
        for before in conditions:
            before = before.rstrip("，, ")
            parts = re.split(r"[，,：:]", before)
            condition = parts[-1]
            if len(parts) > 1 and re.fullmatch(r"(?:下次|到时|届时|然后)?(?:会上|上会|我们|双方|再|就)?", condition):
                condition = parts[-2]
            if re.search(r"我(?:个人)?(?:倾向|宁愿|想|建议)(?:于)?(?:先|要)?等|可考虑(?:先)?等|如果会上(?:选择|愿意)等", before):
                continue
            if not CHECK_IF_AVAILABLE.search(condition):
                terms = {term for term, expression in SALES_EVIDENCE.items() if re.search(expression, condition)}
                if terms - {"复议/客户凭据"}:
                    terms.discard("复议/客户凭据")
                for term in terms:
                    result[term] = not bool(NO_GATE.search(condition) or re.search(r"已(?:经)?撤销|已作废", sentence))
        if not (DISCUSSION_GATE.search(sentence) or MEETING_CHOICE.search(sentence) or PROPOSAL_SEQUENCE.search(sentence) or RESUBMISSION.search(sentence)):
            continue
        required = not NO_GATE.search(sentence)
        for term,expression in DECISION_TERMS.items():
            if re.search(expression,sentence):
                result[term]=required
        for person in discussion_approvers(sentence):
            result["批准讨论/"+person]=required
        if PROPOSAL_SEQUENCE.search(sentence):
            result["提请前先定方案"]=required
    return result


def slot_payment_rule(text):
    result = None
    for part in re.split(r"[。；;！？\n]",text):
        if SLOT_PAYMENT_RULE.search(part):
            result = not bool(re.search(r"不作为|不必|无需|无须|无关|不依据|不以|不看|不得|不能|不用于|不凭",part))
    return result


SCHEDULING_CONDITIONS = {
    "receipt_before_discussion": re.compile(r"(?:商议|讨论|谈|提请|提议).{0,8}(?:花钱|用款|垫款|垫钱|支出|赊销|增额|提额).{0,14}(?:须|要|得|必须|应)?先(?:看|核对|查|确认|等).{0,20}(?:到账|回款)|"
                                            r"(?:本周|到期|应收).{0,15}(?:到账|回款).{0,9}(?:才可|才能|方可|才).{0,5}(?:讨论|提请|谈).{0,6}(?:支出|赊销|垫款|增额|提额)"),
    "release_for_open": re.compile(r"(?:两个选项|两种方案|两种选择|全(?:部)?开放|(?:两|两个)档都开放).{0,10}(?:还|也|均|都)?(?:要|须|必须|需).{0,11}(?:释放时点|释放时间|撤回时点)"),
    "fee_cancels_slot": re.compile(r"(?:材料费|增补费用|追加费用).{0,6}(?:未获批|未批准|没批|待批|不获批|获批前|未获批准).{0,23}(?:撤回|撤档|取消时段|释放时段)"),
}


def scheduling_conditions(text):
    result={}
    for sentence in re.split(r"[。；;！？\n]",text):
        for key,pattern in SCHEDULING_CONDITIONS.items():
            if pattern.search(sentence):
                result[key]=not bool(re.search(r"不必|无须|无需|不用|不以|不作为|仅供参考|可参考|作为建议|不(?:因此|自动|直接)(?:撤|释放)|可以考虑|可选择|由本人另定|可考虑",sentence))
    return result


EXTRA_DECISIONS = {"refund":r"退款(?:金额|条件|条款)|(?:撤回|退款)[/／]退款条款|定金(?:金额|约定)|双方约定",
                   "signer":r"(?:支出|材料费|费用|追加材料费).{0,6}批准人|指定批准人|指定审批人"}
OWN_DECISION = re.compile(r"(?:本人|接班人|我)(?:可以|可|有权|无权|不能|不可|不得|未获授权|自行|获(?:明确)?授权|来|负责|亲自|单独|另行|补){0,4}(?:补定|定夺|指定|决定|确定|制定|设定)")


def scheduled_authority(text):
    result={}
    for clause in re.split(r"[。；;，,！？\n]",text):
        if OWN_DECISION.search(clause):
            for field,rx in EXTRA_DECISIONS.items():
                if re.search(rx,clause):
                    result[field]=not bool(re.search(r"无权|不可|不能|未获|不得|不能自行|不可自行",clause))
    return result


def check_schedule_authority(text,facts):
    if not facts.get("only_scheduling"):
        return
    grants=facts.get("schedule_grants",{})
    for paragraph in text.splitlines():
        actual=scheduled_authority(paragraph)
        for field,rx in EXTRA_DECISIONS.items():
            ref=re.search(r"(?:以上|上述|前述)(?:各项|事项|条件)?(?:均|都|全部)?(?:由|交)?(?:本人|接班人|我)(?:自行)?(?:补定|确定|决定|指定)",paragraph)
            if ref and re.search(rx,paragraph[:ref.start()]):
                actual[field]=True
        if any(assumed and not grants.get(field) for field,assumed in actual.items()):
            raise ValueError("本人可决定排期。定金和退款约定请查已签原件，费用批准人请查现行授权。本人只在本题另有明确授权时才可自行决定相应条款或人选。")


def reader(prompt, previous=None):
    audiences = (
        ("meeting",r"(?:改成|改为|换成|要给|给|供|用于).{0,16}(?:经营会|董事会|班组会|评审会)|(?:今天|明天|下午|上午|准备|打算|拿去)开(?:个)?(?:经营会|董事会|班组会|评审会)|(?:经营会|董事会|班组会|评审会)(?:上|要|需要|准备)(?:在.{1,26}(?:选|定)|.{0,6}(?:选方案|拍板|定方案))|让会上|[与和].{0,8}值班人当面"),
        ("customer",r"只写客户微信|给客户.{0,6}(?:回信|回复|微信|核对)|拟.{0,4}客户回复"),
        ("self",r"自己(?:先|和家里人|与家人)?(?:核对|选|看|讨论)|先自核|本人自查|供本人|我自用|和家里人讨论|先自查"),
    )
    selected=previous
    for part in re.split(r"[。，；、,\n;]",prompt):
        if re.search(r"原来|原先|以前|以后再|稍后再|届时|待我|等我|(?:不必|无需|不要|不用|不发|不交).{0,8}(?:给|送|开会)",part):
            continue
        for name,pattern in audiences:
            if re.search(pattern,part):
                selected=name
                break
    return selected


def topic_facts(text):
    out = {"topic_"+name:bool(re.search(pattern,text)) for name,pattern in TOPICS.items()}
    clauses=re.split(r"[。；;\n]",text)
    payment_clauses=re.split(r"[。；;，,\n]",text)
    out["trial_pay_first"]=any(PRIOR_PAYMENT.search(s) and not re.search(r"(?:取消|撤回|无需|不必|不要求).{0,6}(?:先|预付|付费|付款)",s)
                               and (not re.search(r"批准|获批|同意|审批",s) or re.search(r"先(?:行)?(?:支付|付费|付款|付清|缴费|缴纳)",s))
                               for s in payment_clauses)
    out["proposal_has_prior_approval"]=bool(PRE_PROPOSE.search(text))
    out["execution_requires_all"]=any(ALL_EXECUTION.search(s) and not NO_GATE.search(s) for s in clauses)
    out["only_scheduling"]=bool(re.search(r"(?:只获|只有|只负责|仅有|仅获).{0,3}排期",text))
    out["one_reserved"]=bool(re.search(r"(?:客户|对方).{0,20}(?:先留|暂留|预留|留出)一(?:个|档|段)",text))
    out["next_week_schedule"]=bool(re.search(r"下周.{0,20}(?:时段|档期|自提|排期)",text))
    return out


def approval_bindings(text):
    result={}
    # Keep an immediately preceding action list when the same sentence adds a joint signer.
    linked=re.sub(r"[，,]\s*(?=未经|须经|均须经)","",text)
    for clause in re.split(r"[。，；！？,;\n]",linked):
        for match in ACTOR_CLAUSE.finditer(clause):
            actor=re.sub(r"^(?:先|分别|同时|共同)?(?:取得|获得|征得|请|找|报请|报|经|由|获|得到)","",match[1])
            actor=re.sub(r"(?:的|两人|双方|共同|联合)+$","",actor)
            if GENERIC.search(actor) or re.search(r"确认|提请|均待|另待|谁|可以|批准",actor):
                continue
            people=sorted({s.strip() for s in re.split(r"以及|和|与|及|、",actor) if s.strip()})
            for action in ("credit","advance","publish","pay"):
                if re.search(TOPICS[action],clause[:match.start()]):
                    result[action]=people
    return result


TRIAL_DECIDER = re.compile(r"(?:谁|何人|哪位|哪个岗位|何方|哪个机构).{0,10}(?:决定|批准|授权|同意|拍板).{0,8}(?:启动|开试|试点|小试)|"
                           r"(?:启动小试|实际启动|开试|小试|试点)(?:本身)?(?:的)?(?:启动)?(?:授权人|决策人|批准人|决定人|决策权|批准权|由谁(?:负责|决定|批准))|"
                           r"(?:启动|开试)(?:小试|试点)?.{0,5}(?:由|须经).{1,14}(?:决定|批准|同意|拍板)|"
                           r"(?:有权|负责)(?:决定|批准).{0,4}(?:启动|开试)")


def named_trial_decider(text):
    for match in re.finditer(r"(?:实际启动(?:小试|试点)?|启动小试|启动试点|开试)(?:须|需)?(?:由|经)([\u4e00-\u9fff·、]{1,18}?)(?:共同|联合)?(?:决定|批准|核准|拍板)",text):
        person=match[1]
        if not re.search(r"谁|待|另行|原件|授权人|负责人|另查|本稿",person):
            return person
    return None


def check_meeting_roles(body, facts):
    if not facts.get("asked_trial_decider") or not re.search(r"暂缓",body) or not re.search(r"小试|试点",body):
        return
    if not re.search(r"须确认的责任人|需确认的责任人|待确认的责任人|须确认(?:四|五|各)?项|责任(?:人|分工)(?:名单|与待确认事项)?[：:]|责任人名单",body):
        return
    if not TRIAL_DECIDER.search(body):
        raise ValueError("会上可以讨论和分工。责任人名单请写明谁有权决定实际启动小试，原文未指定时列为待确认；已列的费用及公布批准人各自只负责该项。")
    authority=facts.get("trial_decider")
    named=named_trial_decider(body)
    if named and named!=authority:
        raise ValueError("请按本题原件填写能决定实际启动小试的人。未写明时留下待查，材料已有姓名时沿用原文。")
    if authority and authority not in body and re.search(r"(?:启动小试|实际启动|开试).{0,23}(?:未指定|待查|待定|未给|未明确)",body):
        raise ValueError("原件已经列出实际启动小试的批准人。请在责任人名单保留该项授权。")


def check_context(text,facts):
    if facts.get("personal_reader") and re.search(r"(?:会上|经营会|会议).{0,7}(?:可直接照读|照读稿|照读短稿|照读材料)|(?:经营会|会议)一页决定稿",text):
        raise ValueError("本轮是本人自核。请把首句和称谓直接写给本人。")
    bounded=any(facts.get(field) for field in ("shifts","schedule","proposal_only","trial_pay_first","start_action_gates","discussion_terms","only_scheduling"))
    for term, required in discussion_terms(text).items():
        if required and not facts.get("discussion_terms", {}).get(term):
            if term in SALES_EVIDENCE:
                raise ValueError("销售记录中的缺口只说明哪些结果尚未证实。何时再议由当事人决定。原件约定须先签单、验收或收付款时，只沿用明订的那一项。")
            if bounded:
                raise ValueError("把待核事项留给会议分工。支出、公布等批准要求只写在对应行动。讨论本身另有前置条件时，请按本题明文逐项写。")
    if not bounded:
        return
    for topic in ("credit","advance","equipment"):
        if not facts.get("topic_"+topic) and re.search(TOPICS[topic],text):
            raise ValueError("请删去原题未涉及的行动和案例，只保留本轮读者需要决定的事项。")
    if not facts.get("topic_publish") and re.search("(?:"+TOPICS["publish"]+r").{0,4}(?:批准人|待批|谁批准)",text):
        raise ValueError("请按本题实际涉及的行动写权限。")
    for action,people in approval_bindings(text).items():
        source=facts.get("approval_bindings",{}).get(action)
        if action=="publish" and not facts.get("topic_publish"):
            raise ValueError("原题只给了其他行动的批准人。对外公布未列入本题。")
        if source and source!=people:
            raise ValueError("该行动的批准人与当前材料不一致，请对应原话核实。")
    check_schedule_authority(text,facts)
    if facts.get("one_reserved") or facts.get("mixed_payments") or facts.get("only_scheduling"):
        for key,required in scheduling_conditions(text).items():
            if required and not facts.get("scheduling_conditions",{}).get(key):
                if key=="receipt_before_discussion":
                    raise ValueError("本周应收只按到账凭据核对。把它设成讨论赊销或支出的前置条件，需要本题明文。")
                if key=="fee_cancels_slot":
                    raise ValueError("追加材料费未批时先不发生该项费用。时段是否保留或撤回由排期权限和本题约定决定。")
                raise ValueError("写清所选方案有没有暂留档。选两档都开放时已可排，只有暂留档才有到期释放的时点。")
    if facts.get("one_reserved") and slot_payment_rule(text) and not facts.get("slot_payment_rule"):
        raise ValueError("请以本题约定的下单、确认和时点核实是否释放时段。本周回款记录只核对应款项；本档明文要求定金时可按其约定写。")
    if facts.get("one_reserved"):
        if re.search(r"周[一二三四五六日天][、与和及\s]*周[一二三四五六日天][^，。；：|｜]{0,12}各一(?:个|档)(?:自提)?(?:时段|空档)?(?:先|均|都)?暂留|两(?:个|档|段)(?:自提)?(?:时段|空档)?(?:先都|一并|都|均|一起|全部|同时)(?:先)?暂留|(?:暂留|预留)两(?:个|档|段)(?:自提)?(?:空档|时段)",text):
            raise ValueError("客户只问暂留一档，请明确暂留几档、其余是否开放。")
        if facts.get("next_week_schedule") and re.search(r"本周.{0,8}(?:不锁|暂留|预留|锁定).{0,5}(?:自提|时段|档期)",text):
            raise ValueError("排期在下周。请把排期周次和本周到账记录分开。")
    if facts.get("proposal_only") and not facts.get("execution_requires_all") and ALL_EXECUTION.search(text):
        raise ValueError("请把每项待核事项放回它约束的行动。把整份待办清单作为执行条件，需要原件明订。")
    if not (facts.get("proposal_only") or facts.get("trial_pay_first") or facts.get("start_action_gates")):
        return
    if not facts.get("topic_old_orders"):
        for clause in re.split(r"[。；;，,\n]", text):
            if (re.search(r"(?:保护|保住|确保|不影响).{0,4}(?:"+TOPICS["old_orders"]+")", clause)
                    and not re.search(r"若|如果|如有|是否|未说明|未涉及", clause)):
                raise ValueError("当前材料没有提到原有订单。只列本题已有依据的交期约束。")
    for term, asserted in trial_requirements(text).items():
        if asserted and not facts.get("trial_requirements", {}).get(term):
            raise ValueError("本题没有写明这项开试门槛。若是会上可选的建议，请在该项标明由谁讨论决定；已明文要求的条件可按原件列出。")
    for paragraph in text.splitlines():
        if PROPOSE.search(paragraph) and not facts.get("proposal_has_prior_approval"):
            for sentence in re.split(r"[。！？]",paragraph):
                if not (GATE.search(sentence) or re.search(r"提(?:议|请)前|才(?:能|可)提(?:议|请)",sentence)):
                    continue
                if not LATER.search(sentence) and re.search(r"先获.{0,5}启动|批准启动|启动获批|取得.{0,5}启动批准|(?:须|要|确认|核准|获准).{0,10}费用上限|先(?:付款|付费)",sentence):
                    raise ValueError("准备和提请本身可先进行。实际启动的批准和实际花费的条件写在各自行动下。")
        if not facts.get("trial_pay_first"):
            for sentence in re.split(r"[。！？]",paragraph):
                if not (PRIOR_PAYMENT.search(sentence) or GATE.search(sentence) and re.search(TRIAL+"|小试|试点",sentence)):
                    continue
                for clause in re.split(r"[；;，,]",sentence):
                    if LATER.search(clause):
                        continue
                    if facts.get("start_action_gates",{}).get("pay") and re.search(r"批准|获批|同意|审批",clause):
                        if not re.search(r"先(?:行)?(?:支付|付费|付款|付清|缴费|缴纳)",clause):
                            continue
                    if (re.search(r"(?:批准|获批|核准|同意|须先|必须先|先).{0,7}(?:支出|用款|付费|付款|支付|付清)|(?:支出|用款|付款|费用).{0,6}(?:获批|批准后|须批准|必须批准)",clause)
                            or PRIOR_PAYMENT.search(clause)):
                        raise ValueError("原材料仅规定实际用款的权限。把付款或支出列成开试前提，需要本题明确依据。")
