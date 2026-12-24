"""Read which action a stated approval actually gates in a trial decision."""
import re

TRIAL = r"(?:实际启动(?:小试|试点)?|启动(?:小试|试点|试制)?|开试|开工|开机|开跑|试跑|动手|开始(?:小试|试验|试制))"
PRE = re.compile(TRIAL+r"(?:之)?前(?:必须|须|需|要|得|应|先)|"+TRIAL+r"(?:的)?(?:前提|条件|门槛)(?:是|为|包括|[：:])")
POST = re.compile(r"(?:未批|未获批|没批|未经批准|未同意|不同意)(?:以前|之前|前)?(?:就|均|一律|不得|不能|不予|先不|不|暂不|[，, ]*(?:不得|不能|不|暂不))"+TRIAL+
                  r"|(?:获批|批准|同意|签字)(?:后|以后)(?:才(?:能|可)?|方可|再|可)?"+TRIAL)
ACTS = {"pay":r"支出|付款|费用|用款|出资|支付|材料费|试验费|检测费", "publish":r"公布|披露|对外发布|对外公示"}
APPROVAL = re.compile(r"批准|获批|未批|审批|同意|签字|通过")
OPTIONAL = re.compile(r"由会上(?:选择|决定是否)|可选(?:条件|措施|建议)|供会上(?:选择|讨论)|建议(?:会上|会议)(?:考虑|选择)|"
                      r"并非.{0,8}(?:前置|门槛|前提)|不(?:是|作(?:为)?|构成|设为|列为).{0,12}(?:条件|前提|门槛)|无需先|无须等")
ACTION_ONLY = re.compile(r"(?:如|若|只有|等到)(?:需|要|发生|实际发生|涉及)|(?:支出|付款|公布|披露)(?:之)?前(?:另|再|才)|"
                         r"(?:先|在).*?(?:批准|同意|获批)(?:后)?再(?:实际)?(?:支出|付款|公布|披露)")
CONDITIONAL_TRIAL = re.compile(r"(?:有条件小试|小试(?:选项|方案)|试点方案).{0,16}(?:明订|明文|硬性|规定|必须|仅有|仅|要求)?.{0,5}(?:前提|先决条件)")
LIST_HEAD = re.compile(r"(?:逐项满足|满足以下条件|以下前提|具备下列条件)[：:]?$")
LIST_ITEM = re.compile(r"^\s*(?:[-*•]|[（(][一二三四五六七八九\d]+[）)]|[一二三四五六七八九\d]+[、.)．])\s*")
GATE_HEADING = re.compile(r"^(?:#{1,6}\s*)?(?:实际启动小试|启动小试|小试启动|试点启动|开试|开工|开机|试跑)"
                          r"(?:的)?(?:前置条件|先决条件|前提条件|前提|门槛|条件)\s*(?:[（(][^）)\n]{1,18}[）)])?\s*(?:[：:｜|]\s*|$)")
EXEMPT = re.compile(r"无需|无须|不作(?:为)?|不是(?:开试|启动)|并非|未写明|未规定|仅供讨论|另行讨论")

TRIAL_NAME = r"(?:试一小次|试一轮|试做一轮|小试|这(?:次|轮)试制|这(?:次|轮)打样)"
CASH_ACTION = r"(?:花钱|花一笔钱|付费|付款|另付(?:材料费|检测费)|(?:支|缴)?付(?:一笔|[零一二三四五六七八九十百千万\d.]+元)(?:材料费|检测费|试验费)?|新增(?:现金)?支出|产生(?:一笔)?费用)"
CASH_CLAIM = re.compile(TRIAL_NAME + r"(?:本身)?(?:用(?:车间)?(?:现有|现成)(?:的)?(?:余料|材料)[，,]?)?"
    r"(?:(?P<free>(?:免费|免收费|(?:无需|不用|不必|不用再|不额外|不另|不会)" + CASH_ACTION + r"))"
    r"|(?P<required>(?:确实|肯定|一定)?(?:需要|必须|得|要|须|会|已确定要)(?:另行|额外|另外|先)?"+CASH_ACTION+r"))")
CASH_CONTEXT = re.compile(r"如果|假如|如需|若|假设|可能|担心|恐怕|未必|是否|听说|原以为|原先以为|不能(?:说|断定)|"
                          r"不(?:意味|代表|表示)|(?:未|没(?:有)?)(?:写|说|确定|证实)|不(?:该|应|能)(?:把|当|将)|"
                          r"不(?:知道|确定|清楚)|上次|上一轮")
CASH_UNSET = re.compile(TRIAL_NAME + r"(?:到底)?(?:要不要花钱|是否(?:需要|要)?(?:花钱|付费)|会不会花钱)"
                       r"[，, ]*(?:还|仍|我还)?(?:不知道|不清楚|没(?:有)?定|待核|没查实)")


def cash_claims(text):
    """Read explicit cash obligations for this trial independently of spending approval."""
    for sentence in re.findall(r"[^。！？!?；;\n]+[？！?]?", text):
        if sentence.endswith(("？", "?")):
            continue
        for match in CASH_CLAIM.finditer(sentence):
            before = re.split(r"[：:]", sentence[:match.start()])[-1]
            clause = re.split(r"[，,]", before)[-1]
            conditional = re.search(r"(?:如果|假如|若是|若)[^，,]+[，,]\s*$", before)
            after = sentence[match.end():]
            if (CASH_CONTEXT.search(clause) or conditional or
                    re.match(r"(?:的话|时|前|以后|后|才|要先|[，, ]*(?:仍|还)?(?:待核|未定|不确定|尚未证实))", after)):
                continue
            yield "free" if match["free"] else "required"
        if CASH_UNSET.search(sentence):
            yield "unknown"


def heading_requirements(text):
    under_heading = False
    required = set()
    for paragraph in text.replace("**", "").splitlines():
        line = paragraph.strip()
        head = GATE_HEADING.match(line)
        if head:
            listed = line[head.end():]
            under_heading = not listed
        elif under_heading and line:
            bullet = LIST_ITEM.match(line)
            if not bullet and re.match(r"^(?:#|[^，。：:]{1,15}[：:])", line):
                under_heading = False
                continue
            listed = line[bullet.end():] if bullet else line
            under_heading = bool(bullet)
        else:
            under_heading = False
            continue
        for item in re.split(r"[；;]", re.split(r"[。！？]", listed, maxsplit=1)[0]):
            if APPROVAL.search(item) and not EXEMPT.search(item):
                required.update(key for key, pattern in ACTS.items() if re.search(pattern, item))
    return required


def statements(text):
    heading = ""
    for paragraph in text.splitlines():
        line = paragraph.strip()
        if not line:
            continue
        item = LIST_ITEM.match(line)
        if item and heading:
            line = heading + line[item.end():]
        else:
            heading = line if PRE.search(line) and LIST_HEAD.search(line) else ""
        yield from re.split(r"[。！？；;]", line)


def requirements(text):
    """Return only spending/disclosure approvals explicitly required for starting the trial."""
    result = dict.fromkeys(heading_requirements(text), True)
    for statement in statements(text):
        for sentence in re.split(r"[，,](?=(?:如需|若需|另|至于|实际支出时|对外公布时|但))",statement):
            start = PRE.search(sentence) or CONDITIONAL_TRIAL.search(sentence)
            after = POST.search(sentence)
            if start:
                portion=sentence[start.end():]
            elif after:
                portion=sentence[:after.end()]
            else:
                continue
            if not APPROVAL.search(portion) or ACTION_ONLY.search(portion):
                continue
            for key,pattern in ACTS.items():
                if re.search(pattern,portion):
                    result[key] = not OPTIONAL.search(sentence)
    return result


def check(text, facts):
    expense = facts.get("trial_cash")
    if expense is None and facts.get("trial_pay_first"):
        expense = "required"
    for claim in cash_claims(text):
        if claim != "unknown" and claim != expense:
            raise ValueError("请核对这次小试是否确实要另花钱。只规定付款要批准时，可写“如果要花钱，先办这笔支出的批准”。原件确定收费或免费时照原件写。")
    gates=facts.get("start_action_gates",{})
    for key,needed in requirements(text).items():
        if needed and not gates.get(key):
            label="费用" if key=="pay" else "对外披露"
            raise ValueError("请把"+label+"的批准写在该动作上。小试由有权启动的人决定，开试前也须取得这项批准时，请按原件明文写。")
