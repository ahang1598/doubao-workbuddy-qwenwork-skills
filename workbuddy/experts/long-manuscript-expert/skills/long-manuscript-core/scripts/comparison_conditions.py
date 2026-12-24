"""核对两条班次记录的条件。每一项结论都保留给出该条件的原话。"""
from decimal import Decimal
import re


# A new named record starts a fresh comparison, including when both appear on one line.
OWNER = re.compile(r"(?:^|(?<=[。；;！？\n，,]))\s*(?:另据|据|根据)?"
                   r"(?P<name>[\u4e00-\u9fffA-Za-z0-9·]{2,12}?(?:厂|公司|门店|车间|工坊|仓库))"
                   r"(?=的.{0,14}?(?:记录|工单|台账)|[：:])")
FIELD = {
    "规格": re.compile(r"(?:(?:规格|型号)\s*(?:为|是|为型号)?\s*([A-Za-z]+[-.]?\d+[A-Za-z0-9.-]*)"
                       r"|([A-Za-z]+[-.]?\d+[A-Za-z0-9.-]*)\s*(?:规格|型号))", re.I),
    "人数": re.compile(r"(\d+(?:\.\d+)?)\s*(?:人(?!次)|名员工|名工人|名人员)"),
    "时长": re.compile(r"(\d+(?:\.\d+)?)\s*(小时|分钟)"),
}
LABELS = {"规格": "规格|型号", "人数": "人数|人员配置|配员|人手", "时长": "时长|工时"}
GROUP = re.compile(r"(甲|乙|丙|丁|[A-D])(?:组|班)(?!次)", re.I)
BOTH = re.compile(r"(?:两(?:个)?(?:班次|班|组)|两个时段)(?:都|均|同)(?:为|是|用|有|按)")
UNVERIFIED = re.compile(r"(?:尚未|未曾|没有|还没|未)(?:进行|完成|经过)?(?:校准|核对口径)|(?:同异|是否(?:一致|相同|不同))(?:仍|尚)?(?:未知|待核|待查)")
CONDITION = re.compile(r"口径|规格|型号|人手|人员|人数|时长|工时|配置")
HYPOTHETICAL = re.compile(r"如果|假设|假如|假定|可能为|疑似|拟改为|计划改为|预计|比如|例如|(?:规格|型号)可能|是否(?:为|同|相同|不同)")
UNCERTAIN_VALUE = re.compile(r"至少|至多|不超过|不足|大约|约\s*\d|\d\s*(?:至|到|[-~～])\s*\d|或者|或为")


def fact_groups(source):
    """Yield named records separately. Text before an explicit owner has no inferred owner."""
    owners = list(OWNER.finditer(source))
    if not owners:
        yield "", source
        return
    if source[:owners[0].start()].strip():
        yield "", source[:owners[0].start()]
    for idx, owner in enumerate(owners):
        end = owners[idx + 1].start() if idx + 1 < len(owners) else len(source)
        yield owner["name"], source[owner.start():end]


def one_reading(field, text):
    if UNCERTAIN_VALUE.search(text):
        return None
    values = set()
    for hit in FIELD[field].finditer(text):
        if field == "规格":
            value = (hit[1] or hit[2]).upper()
        else:
            value = Decimal(hit[1])
            if field == "时长" and hit[2] == "小时":
                value *= 60
        values.add(value)
    return values.pop() if len(values) == 1 else None


def stated_relation(field, sentence):
    pattern = re.compile(r"(?:" + LABELS[field] + r")(?:已经|已核实|已核|确认|均|都|明确|经核对)?(?:为)?(不一致|不同|相同|一致)")
    relations = set()
    for clause in re.split(r"[，,；;]", sentence):
        if re.search(r"是否|可能|待核|无法|不能|尚未|并非|未证实|若|假设|如果|据说|没有证据", clause):
            continue
        for match in pattern.finditer(clause):
            relations.add("同" if match[1] in ("一致", "相同") else "异")
    return relations


def evidence(source):
    out = []
    for owner, record in fact_groups(source):
        prefix = (owner + "　") if owner else ""
        for sentence in re.split(r"[。！？!?\n]", record):
            sentence = sentence.strip()
            if not sentence:
                continue
            for clause in re.split(r"[；;，,]", sentence):
                if CONDITION.search(clause) and UNVERIFIED.search(clause):
                    out.append(prefix + "该条只说明尚待核对。仅凭这条原话，各组相关条件是否相同仍待核。依据“" + clause.strip() + "”。")
            if HYPOTHETICAL.search(sentence) or re.search(r"并非|并不都是|不是|不一定|尚不能确认", sentence):
                continue
            shared = BOTH.search(sentence)
            groups = list(GROUP.finditer(sentence))
            explicit = {field: stated_relation(field, sentence) for field in FIELD}
            if not shared and len(groups) != 2 and not any(explicit.values()):
                continue
            portion = ""
            if shared:
                # Only the part grammatically covered by 都/均 is a shared reading.
                portion = re.split(r"[，,；;]|分别|其中|但|而|除外", sentence[shared.end():], maxsplit=1)[0]
            pair = []
            if len(groups) == 2 and groups[0][1].upper() != groups[1][1].upper():
                pair = [sentence[groups[0].end():groups[1].start()], sentence[groups[1].end():]]
            checks = []
            for field in FIELD:
                common = one_reading(field, portion)
                a, b = (one_reading(field, part) for part in pair) if pair else (None, None)
                if common is not None:
                    if any(v is not None and v != common for v in (a, b)):
                        checks.append(field + "的共同说法与逐班记录冲突，待核")
                        continue
                    a, b = common, common
                states = explicit[field]
                if len(states) > 1 or (a is not None and b is not None and states and ("同" if a == b else "异") not in states):
                    checks.append(field + "的原文与读数冲突，待核")
                    continue
                if (a is None or b is None) and states:
                    checks.append(field + ("相同" if "同" in states else "不同") + "（工单明写）")
                    continue
                if a is None or b is None:
                    checks.append(field + "未从这条记录取齐两班数值，待核")
                    continue
                unit = {"规格": "", "人数": "人", "时长": "分钟"}[field]
                checks.append(f"{field}{'相同' if a == b else '不同'}（{a}{unit}、{b}{unit}）")
            if any("（" in check or "冲突" in check for check in checks):
                out.append(prefix + "班次条件　" + "，".join(checks) + "。依据“" + sentence + "”。")
    return list(dict.fromkeys(out))
