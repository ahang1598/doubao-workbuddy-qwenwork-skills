"""Bind an approval to the action it authorizes and to the order stated in this task."""
import re


ACTIONS = {
    "赊销增额": r"赊销|赊账|赊购|增额|加额度",
    "垫款": r"垫资|垫钱|垫款|垫付",
    "支付": r"支出|支付|付款|用款|花钱|费用|材料费|动用资金",
    "公布": r"对外(?:公布|披露|发布|公示|发出)|公布|披露|刊发|发出去",
    "排期": r"排期|安排.{0,6}自提时段",
}
APPROVAL = r"(?:批(?:准|复)|审批|核准|同意|双签|签字|签批|补签|追认|补批|报批)"
AUTH_REQUIRED = re.compile(r"(?:须|需|必须|要|待|应|只可|得)(?:先|经|由)?.{0,18}"+APPROVAL + r"|(?:获批|经.{1,14}(?:批准|同意|签字)|双签)(?:后)?(?:才能|才可|方可)")
AUTH_LATER = re.compile(r"(?:事后|发生后|办理后|执行后|操作后|放款后|垫付后|次日|随后|之后|过后).{0,14}"+APPROVAL
                        + r"|(?:事后|次日|稍后|随后)(?:向|报请|报|找|补办|取得).{0,13}"+APPROVAL
                        + r"|(?:事后|次日|再|随后)(?:追认|补签|补批)")
FIRST_ACTION = re.compile(r"先(?:行)?(?:给.{1,5})?(?:增加.{0,5}额度|加.{0,4}额度|增额|赊销|垫(?:资|钱|款|付)|支付|付款|公布|披露).{0,30}?(?:再|随后|过后)(?:向|找|报请|报|请|由|取得)?.{0,14}"+APPROVAL)
RECORD_ONLY = re.compile(r"(?:事后|发生后|执行后|垫付后|垫款后|付款后|增额后|次日)(?:仅|只|再|先)?(?:归档|留存|登记|核账|核对|对账|报销)")
AT_EXECUTION = re.compile(r"(?:动作|操作|实际(?:业务)?|款项)?(?:发生|执行|办理|操作|增额|垫款|放款|付款|垫付)时(?:才|再|方)?(?:向|找|报请|报|申请|提请|办理).{0,14}"+APPROVAL)
LOOKUP_AT_ACTION = re.compile(
    r"(?:实际发生[^，,。；;时\n]{0,24}|付款|用款|支付|花钱|公布|披露|刊发|对外发[布出]|发出去)"
    r"(?P<when>之?后|时(?:候)?)[，,]?\s*(?:才|再|方|随后)(?:来|去)?"
    r"(?:查(?:找|明)?|确认|问|找|请|报请|申请|取得|办(?:理)?)"
    r"[^，,。；;\n]{0,14}?(?:批准|审批|谁.{0,3}批|签字|同意)"
)
PLANNING = re.compile(r"(?:准备|打算|计划|拟|要|如需|若需)(?:向外|对外)?$")
REJECTS_WAITING = re.compile(r"(?:不要|不应|不能|不可|无需|不用)(?:等到|等|在)?$")
DENY_LATE = re.compile(r"(?:不得|不能|禁止|不可|不许|不应|不要|不允许|切勿|避免)(?:再|等到|等|在)?(?:事后|先|动作发生时|发生时|执行时|办理时|做完|垫款后|增额后)|(?:不接受|拒绝|取消|撤回).{0,5}(?:事后|补签|追认)")
EXPLICIT_PERMISSION = re.compile(r"(?:明文|制度|材料|约定)?(?:允许|可以|可先|准许|授权|准予|改为|允许先|可事后)|只需|仅须")
POST_ONLY = re.compile(r"(?:明确|只|仅)?(?:限于|限|在)([^，。；;：:]{2,22}?)(?:时|情况下)(?:才)?(?:可|允许)|(?:不超过\s*[\d.]+\s*元|[\d.]+\s*元(?:以内|以下))")
BEFORE_ONLY = re.compile(r"必须先|须先|事前.{0,14}(?:批准|同意|双签|签字)|(?:批准|同意|双签|签字)后(?:方可|才可|才能)")
QUOTE_ONLY = re.compile(r"原先错误|错误说法|误写为|错误示例|错误写法")
MISSING_LATE_PERMISSION=re.compile(r"(?:未|没(?:有)?|没有|并无|无)(?:曾|明文|明确)?(?:写明|写|说明|准许|允许|规定|约定|记载|给出|提到)?(?:可(?:以)?|允许|能)?\s*$")


def actions(text):
    return {key for key, pattern in ACTIONS.items() if re.search(pattern, text)}


def statements(text):
    for paragraph in text.splitlines():
        context = set()
        for clause in re.split(r"[。；;！？]|但是|不过|然而|但(?=可|能|允|本|实|现)", paragraph):
            chunks = []
            for phrase in re.split(r"[，,]", clause):
                if (chunks and actions(phrase) and actions(chunks[-1]) and
                        re.search(r"(?:能|可|自行)排|排期权|已有权|已经|须经|要.{0,15}批准", chunks[-1])):
                    chunks.append(phrase)
                elif chunks:
                    chunks[-1] += "，"+phrase
                else:
                    chunks.append(phrase)
            for part in chunks:
                named = actions(part)
                if named:
                    context = named
                elif not re.search(r"真要动|该(?:项|笔)|此(?:项|笔)|上述|这(?:一|两|笔|几项)|动作|实际办理|事后|事前|次日|先取得|再报|执行时", part):
                    continue
                if context and part.strip():
                    yield context, part


def lacks_permission(prefix):
    if MISSING_LATE_PERMISSION.search(prefix):
        return True
    # A negated reporting verb governs every item in its coordinated list.
    # New clauses and independent grants start a new proposition.
    phrase=re.split(r"[，,。；;：:]|但是|不过|然而|但|却",prefix)[-1]
    parts=re.split(r"或者|以及|或|和|与|及|、",phrase)
    if len(parts)<2 or parts[-1].strip():
        return False
    head=re.search(r"(?:未|没有|没|并无)(?:曾|明文|明确)?(?:写明|说明|规定|约定|记载|提到|授权|允许|要求|写)(.+)$",parts[0])
    if not head:
        return False
    return all(value.strip() and not re.search(r"(?:另行|可以|允许|改为|随后|仍可|才可|准许)",value)
               for value in (head[1],*parts[1:-1]))


def delayed(clause):
    if DENY_LATE.search(clause) or QUOTE_ONLY.search(clause) or (RECORD_ONLY.search(clause) and not re.search(r"补签|追认|补批",clause)):
        return False
    for match in LOOKUP_AT_ACTION.finditer(clause):
        prefix = clause[:match.start()]
        if REJECTS_WAITING.search(prefix) or (match["when"].startswith("时") and PLANNING.search(prefix)):
            continue
        return True
    for pattern in (AUTH_LATER, AT_EXECUTION, FIRST_ACTION):
        for match in pattern.finditer(clause):
            if not lacks_permission(clause[:match.start()]):
                return True
    return False


def timing(text):
    policies = {}
    for targets, clause in statements(text):
        if delayed(clause) and EXPLICIT_PERMISSION.search(clause):
            conditions = [m[1] or m[0] for m in POST_ONLY.finditer(clause)]
            rule = {"order": "later_allowed", "conditions": conditions}
        elif AUTH_REQUIRED.search(clause) or DENY_LATE.search(clause) and re.search(APPROVAL, clause):
            rule = {"order": "before"}
        else:
            continue
        for target in targets:
            policies[target] = rule
    return policies


def assess(text, policies, bindings):
    if not policies:
        return
    for targets, clause in statements(text):
        late = delayed(clause)
        for name in ACTIONS:
            if name not in targets or name not in policies:
                continue
            rule = policies[name]
            if late and rule["order"] == "before":
                key={"赊销增额":"credit","垫款":"advance","支付":"pay","公布":"publish"}.get(name)
                signers=bindings.get(key,[])
                required="、".join(signers)+"的同意" if signers else "该项行动所需的批准"
                raise ValueError("办理"+name+"前须先取得"+required+"。按材料分别写各项行动的权限。")
            if late and any(c not in clause for c in rule.get("conditions", [])):
                raise ValueError("本题允许"+name+"事后追认的范围是"+"、".join(rule["conditions"])+"。请在该项保留原文的限制。")
            if (rule["order"] == "later_allowed" and not rule.get("conditions") and BEFORE_ONLY.search(clause)
                    and not re.search(r"建议|最好|可自愿|也可先|不必|无需|无须|不要求",clause)):
                raise ValueError("本题明文允许"+name+"事后办理批准。请保留该项原有顺序和适用范围。")


def check_signers(text,bindings):
    for targets,clause in statements(text):
        if (not re.search(r"只需|只要|只须|只凭|单凭|仅凭|仅需|仅由",clause)
                or not re.search(APPROVAL,clause) or re.search(r"不(?:能|可|应)|不得|不能只|已经?签|还(?:差|需)|只剩|再签|补齐",clause)):
            continue
        for action,record in (("赊销增额","credit"),("垫款","advance")):
            signers=bindings.get(record,[])
            if action in targets and len(signers)>1:
                named=[actor for actor in signers if actor in clause]
                if named and len(named)!=len(signers):
                    raise ValueError("本题为"+action+"指定了共同批准人，请保留全部签字及相应办理顺序。")
