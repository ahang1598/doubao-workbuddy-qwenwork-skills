"""检查生成稿有没有把待核事件写成事实，或把其他事项一概列为试行门槛。"""
import re


EVENTS=('回访','签单','签约','付款','付费','下单','成交','退货','复购','验收','交付','故障')
TENTATIVE=r'(?:可能(?:有|发生|存在|出现)?|或许(?:有)?|疑有|尚待核实的)'
TRIAL=r'(?:小试|试点|试行|试制|试验)'
ALL_GATES=re.compile(r'(?:补齐|取得|完成|满足|确认).{0,16}(?:上述|上述各项|以上|全部|所有|各项).{0,20}'
                     r'(?:凭据|凭证|条件|批准|证据|待办|手续).{0,14}(?:后|才|再|方).{0,12}'+TRIAL)
EXPLICIT_GATE=re.compile(TRIAL+r'.{0,10}(?:须|必须|需先|以).{0,30}(?:全部|所有|各项|上述|以上).{0,12}(?:凭据|凭证|条件|批准|证据|待办|手续)')
START_WITH_MULTIPLE_GATES=re.compile(r'(?:先|须|需要|待).{1,100}(?:后再|后才|后方可|方可)(?:开工|启动|开始试行|开始小试)')
DOMAINS=(r'规格|人手|工时|人员|口径',r'销售|签单|回访|付费|订单',r'支出|采购|用款|费用',r'对外|公布|披露')
APPROVAL_GATE=re.compile(r'(?:支出|用款|费用|采购|公布|披露|对外).{0,22}(?:未获批准|未批准|未批|待批).{0,12}(?:启动|开工|开始小试).{0,12}(?:越权|违规|不可|禁止)')
SALES_GATE=re.compile(r'(?:回访|签单|验收|付费|销售|订单).{0,42}(?:凭据|凭证|记录).{0,10}(?:未到位|未齐|不全|未有|不足).{0,12}(?:不支出|不对外|不能用款|不得公布)')
PENDING_DECISION = r'(?:尚|仍|还)?(?:没(?:有)?(?:获)?批(?:准)?|未(?:获)?批(?:准)?|待(?:批(?:准)?|审批))'
OTHER_ACTIONS = r'(?:[、及和与/／\s]+(?:新增|对外|公开)?(?:支出|采购|费用|发布|公布|披露))'
COLLECTIVE_PENDING = re.compile(TRIAL + r'(?:本身|启动|方案)?' + OTHER_ACTIONS + r'{1,5}(?:目前)?(?:都|均|全部|一概|皆)?' + PENDING_DECISION)
TRIAL_DECISION = re.compile(TRIAL + r'(?:本身|的启动|启动|方案)?(?:目前|本次|仍然)?' + PENDING_DECISION
                            + r'|' + PENDING_DECISION + r'(?:启动|开展|进行|实施)?(?:这次|此次|本次)?' + TRIAL)
DECISION_UNCERTAIN = re.compile(r'是否|有无|能否|未说明|未交代|未写明|未知|不能.{0,3}(?:说|断定|认定)|无法.{0,3}(?:判断|断定)|不代表|不等于|如果|假如|倘若|假设|尚无.{0,5}(?:记录|依据)')
PROPOSAL = re.compile(r'(?:有权|可以|可|能)(?:向.{1,9})?(?:提出|提议|建议)(?:开展|启动|进行)?(?:一项|一次)?(?:内部)?' + TRIAL)
DECISION_WORD = re.compile(r'批准|获批|待批|同意|否决|通过|核准|拍板|撤回|决定|暂缓|驳回|准许|放行')


def proposal_readback(source):
    """Explain the scope of a proposal only when no separate decision was supplied."""
    clauses = [s.strip() for s in re.split(r'[，,。；;！？!?\n]', source) if s.strip()]
    proposals = [s for s in clauses if PROPOSAL.search(s) and not re.search(r'不(?:得|可|能)|无权|如果|假如|是否', s)]
    if len(proposals) != 1:
        return None
    for clause in clauses:
        # A decision in a different sentence can refer back to the trial by pronoun.
        if DECISION_WORD.search(clause) and not (
                re.match(r'(?:新增|所有|相关|这笔|本次)?(?:支出|采购|费用|用款|对外公布|对外披露)', clause)
                and not re.search(TRIAL, clause)):
            return None
    return f'“{proposals[0]}”说明提出人可以把方案交有权人决定。材料没有交代组织是否已对这项试点作出决定。'


def check_organization_decision(statement, material):
    """提出人的角色无法证明组织已作出何种决定。按独立原句核对集体待批结论。"""
    for clause in re.split(r'[，,。；;\n]', statement):
        claim = COLLECTIVE_PENDING.search(clause)
        if not claim and proposal_readback(material):
            claim = TRIAL_DECISION.search(clause)
        if not claim:
            continue
        if DECISION_UNCERTAIN.search(clause) or re.match(r'的?(?:费用|支出|采购|经费|披露|公布)', clause[claim.end():]):
            continue
        for source_clause in re.split(r'[，,。；;\n]', material):
            if DECISION_UNCERTAIN.search(source_clause):
                continue
            original = COLLECTIVE_PENDING.search(source_clause) or TRIAL_DECISION.search(source_clause)
            if original and not re.match(r'的?(?:费用|支出|采购|经费|披露|公布)', source_clause[original.end():]):
                break
        else:
            raise ValueError('请分别核对组织的试点决定、支出和披露。原件只说明谁可提议时，组织是否已经作出决定仍待核。')


REVIEW_ACTION = r"(?:内部(?:核对|复核|验证|复测|核查|试用)|试点|小试|试行|试制|打样)"
REVIEW_SUBJECT = re.compile(r"^(?:本轮|本次|这次|该项|该)?(?P<action>" + REVIEW_ACTION + r")")
GRANT = re.compile(r"(?:已(?:经)?(?:批准|准许|同意|授权)|(?:只|仅)批准|批准(?=用|在|按|开展|进行)|准许(?=用|在|按|开展|进行))")
NEGATED_GRANT = re.compile(r"如果|若|假如|并非|是否|未(?:获|曾|经)?|尚待|尚无人|不代表|不等于|拟|可能|提议|建议|有权|可以批准")
SEPARATE_START = re.compile(r"(?:启动|开工|开始实施).{0,15}(?:另|仍|须|需|待).{0,12}(?:批|准许|同意|决定)|(?:是否启动|能否启动)由.{1,16}(?:决定|批准)")
UNKNOWN_APPROVER = re.compile(r"(?:批准人|审批人|准许人)(?:在)?(?:原件|材料|原文)?(?:尚|仍)?(?:未说明|未写明|未明确|未指定|待定|待确认)")
ROLE_END = re.compile(r"(?:负责人|经理|主任|主管|店主|厂长|董事会|委员会|项目组|班组长|本人|我)$")


def check_granted_action(statement, source):
    """An additional approval for the same action must have its own source."""
    for line in re.split(r"[。；;\n]", statement):
        text = line.rsplit("：", 1)[-1].strip()
        subject = REVIEW_SUBJECT.match(text)
        if not subject:
            continue
        action = subject["action"]
        tail = text[subject.end():]
        new_approval = re.match(r"(?:是否|能否)启动(?:仍|将)?由.{1,16}(?:决定|批准)|(?:本身)?(?:尚|仍|还)?(?:待批|待批准|未获批准|须重新报批|需重新报批)", tail)
        unknown = UNKNOWN_APPROVER.match(tail.lstrip("的"))
        if not (new_approval or unknown) or text in source:
            continue
        grants = []
        start_evidence = False
        for passage in re.split(r"[。！？\n]", source):
            if action not in passage:
                continue
            clauses = re.split(r"[，,；;]", passage)
            for clause in clauses:
                pos = clause.find(action)
                permission = GRANT.search(clause)
                if pos < 0 or permission is None or permission.end() > pos or NEGATED_GRANT.search(clause):
                    continue
                grants.append((clause, bool(ROLE_END.search(clause[:permission.start()]))))
            # A second, explicit decision about starting the same action can coexist with permission.
            start_evidence = start_evidence or bool(SEPARATE_START.search(passage))
        grants = list(dict.fromkeys(grants))
        if len(grants) != 1 or start_evidence:
            continue
        quote, named_role = grants[0]
        if new_approval or named_role:
            raise ValueError(f'本题已有“{quote.strip()}”。请保留这项行动已获的授权。在待核与责任人段另列尚缺的执行安排、撤回人或条件，以及其他事项需要的批准。')


def check_action_scope(statement, source):
    for pattern in (APPROVAL_GATE,SALES_GATE):
        if not pattern.search(statement):
            continue
        if re.search(r'涉及(?:新增)?(?:费用|支出|对外)|(?:若|如果|仅当).{0,9}(?:采购|支出|披露|公布)',statement):
            continue
        if any(pattern.search(line) for line in re.split(r'[。；\n]',source)):
            continue
        raise ValueError('这句给其他动作添加了条件。请逐项写明启动由谁同意、如有新增支出由谁批准、如需披露由谁批准；销售凭据只用于核实相关经营事实。')


def verify_draft(paragraphs, original, preserved):
    clauses=re.split('[。；\n]',original)
    explicit_gate=any(EXPLICIT_GATE.search(s) and not re.search('无需|不必|不须|不以|不要求',s) for s in clauses)
    for paragraph in paragraphs:
        if paragraph in preserved:continue
        for statement in re.split('[。；\n]',paragraph):
            if not statement:continue
            check_action_scope(statement,original)
            for event in EVENTS:
                if event not in statement or not re.search(TENTATIVE+event,original+'\n'+statement):
                    continue
                negative=re.escape(event)+r'.{0,8}(?:确定|确认|已经)?(?:没有发生|未发生|从未发生)'
                same=any((re.search(negative,s) or re.search(r'(?:确认|查明|证实)(?:从未|没有|未)(?:发生|有)?'+event,s))
                         and not re.search('可能|未知|是否|尚待|不能断定|未能证实',s) for s in clauses)
                if same:continue
                denial=re.search(negative,statement) or re.search(
                    re.escape(event)+r'.{0,18}[，,]\s*(?:没有发生|未发生|从未发生)(?=[、，,。；\s]|$)',statement)
                if denial and not re.search(r'(?:不能|不可|无法|不足以)(?:说|写成|断定|认定|证明|据此认定).{0,9}(?:未发生|没有发生)',statement):
                    raise ValueError(f'原话将“{event}”列为可能或待核，短稿写成了“未发生”。请保留发生与否未知，仅列需要查的原件。')
            if ALL_GATES.search(statement) and statement not in original and not explicit_gate:
                raise ValueError('这句把一组待核材料一起加到了试行前。请把试行权、比较依据、销售凭据、支出和对外批准分别落到各自动作，并从 meeting_choice.py 生成的行动选项交还。')
            grouped=START_WITH_MULTIPLE_GATES.search(statement)
            if grouped:
                domains=[d for d in DOMAINS if re.search(d,grouped[0])]
                supported=any(START_WITH_MULTIPLE_GATES.search(s) and all(re.search(d,s) for d in domains)
                              and not re.search('不以|无需|不必|不要求',s) for s in clauses)
                if len(domains)>=2 and statement not in original and not (explicit_gate or supported):
                    raise ValueError('开工条件合并了不同事项。请回到本题逐字依据，将已准许的动作、仍待查的事实及各自批准分别写入决定稿。')
