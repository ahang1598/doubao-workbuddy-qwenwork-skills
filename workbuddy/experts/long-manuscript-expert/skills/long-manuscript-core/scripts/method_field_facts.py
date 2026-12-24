"""Describe what a selected trial method still needs from the materials on this job."""
import re
from feasibility_evidence import (
    ACCEPTANCE, ACCEPT_NAME, NEGATIVE, PURCHASE, PURCHASE_NAME, RELEASE, RELEASE_NAME,
    TRIAL, TRIAL_NAME, UNCERTAIN, decision_evidence,
)

VALUE = r"[0-9零〇一二两三四五六七八九十百千万.]+"
STATION = re.compile(r"(?:第?[A-Za-z0-9一二三四五六七八九十]+号?(?:产线|生产线|线|工位|试验台)|"
                     r"(?:工位|产线|试验台)[ \t:：]*[A-Za-z0-9][A-Za-z0-9_-]*)")
BATCH = re.compile(r"(?:批号|批次号?|批次编号|生产批号)\s*(?:为|是|[：:])?\s*"
                   r"([A-Za-z0-9][A-Za-z0-9._/-]{0,39})|([甲乙丙丁][批组])(?!准)")
OWNER = re.compile(r"(?:负责人(?:为|是|[：:])|由(?=[^，。；\s]{1,15}负责))"
                   r"([^，。；：:\s]{1,15}?)(?=负责|[，。；\s]|$)")
NOT_IDENTIFIED = re.compile(r"待|未|未知|不清|另|暂无|稍后|再定|再填|明天|明早|之后|以后|____|某人")
RECORD = re.compile(r"(?:退回|退货|退了|实检|检出|实测|下线|产出|出货|发货).{0,6}"+VALUE+
                    r"|"+VALUE+r"(?:个|件|袋|套|批|次|例|台|份|盒|只|包).{0,12}(?:退回|退货|开裂|超差|已检)")
REPRODUCED = re.compile(r"(?:已|能|可稳定|成功|重复).{0,5}复现")
COUNT_GAP = re.compile(r"发货总数|发货数|出货总数|发运总数|发货总袋数|发货总量")
FUTURE_OR_UNKNOWN = re.compile(r"待|未|明天|次日|下周|另补|还没|尚无|拿不到")


def complete_statements(text):
    return [s.strip() for s in re.split(r"(?<=[。！？!?])|\n", text) if s.strip()]


def field_reading(text):
    if not isinstance(text, str) or not text.strip():
        return None
    statements = complete_statements(text)
    documents = [(1, True, statements)]
    stations, batches, owners = [], [], []
    record, reproduced = False, False
    for sentence in statements:
        stations.extend(m[0] for m in STATION.finditer(sentence))
        for clause in re.split(r"[，；,;。]", sentence):
            if not NOT_IDENTIFIED.search(clause):
                batches.extend(m[1] or m[2] for m in BATCH.finditer(clause))
                owners.extend(m[1] for m in OWNER.finditer(clause) if not NOT_IDENTIFIED.search(m[1]))
            if not UNCERTAIN.search(clause) and not NEGATIVE.search(clause):
                record = record or bool(RECORD.search(clause))
                reproduced = reproduced or bool(REPRODUCED.search(clause))
    fields = {"生产或退回记录": record, "批次标识": list(dict.fromkeys(batches)),
              "工位或产线": list(dict.fromkeys(stations)), "负责人": list(dict.fromkeys(owners))}
    missing = [k for k,v in fields.items() if not v]
    accepted = {}
    for name, pattern in ((TRIAL_NAME, TRIAL), (ACCEPT_NAME, ACCEPTANCE), (RELEASE_NAME, RELEASE), (PURCHASE_NAME, PURCHASE)):
        state, refs = decision_evidence(documents, pattern)
        accepted[name] = {"state": state, "source_statements": [s for s in statements if pattern.search(s)] if refs else []}
    trial = accepted[TRIAL_NAME]
    lines = [f"材料原话　“{text.strip()}”"]
    site = "、".join(fields["工位或产线"])
    proposed = list(dict.fromkeys(m[0] for s in statements if re.search(r"准备|计划|拟|建议|打算", s)
                                  for m in STATION.finditer(s)))
    if site:
        wording = "材料提到" + site + "。"
        if proposed:
            wording += "材料提出的候选工位为" + "、".join(proposed) + "，是否开试以该工位的许可原件为准。"
    else:
        wording = "工位或产线待核。"
    if missing:
        wording += "方法所需的" + "、".join(missing) + "仍待核。"
    else:
        wording += "目录列出的资料要素已可逐项定位，实际试验仍须按原件核对许可范围、批次及现场条件。"
    lines.append(wording)
    if trial["state"] == "recorded":
        lines.append("试验许可见原话“" + "”“".join(trial["source_statements"]) +
                     "”。只在该决定明确覆盖的对象、范围和条件内实施。")
    elif trial["state"] == "scoped":
        lines.append("试验各范围的原句为“" + "”“".join(trial["source_statements"]) +
                     "”。逐项核对对象、限制与状态，仅在原件已明确批准的范围内实施。")
    else:
        lines.append("现有材料未确认试验许可。可先备表、登记与隔离待判，拟请有权限者决定是否试验。")
    lines.append("获准的试验、验收、交付放行及采购各自按原件对应的范围办理。")
    for name, decision in accepted.items():
        if name != TRIAL_NAME and decision["state"] in {"recorded", "scoped"}:
            lines.append(name + "另有原句“" + "”“".join(decision["source_statements"]) + "”，仅在该原文确认的范围内办理。")
    if not reproduced:
        lines.append("故障能否在拟试工位复现也待确认。")
    rates = []
    if "开裂" in text and "袋" in text:
        rates.append("试验开裂率＝本组开裂袋数÷本组实检袋数。")
    if re.search("退回|退货",text) and re.search("发货|出货|发运",text):
        rates.append("历史退回率＝同期同批退回数÷同期同批发货数。")
        if any(COUNT_GAP.search(s) and FUTURE_OR_UNKNOWN.search(s) for s in statements):
            rates.append("历史分母待补，只登记已知退回数。")
    if rates:lines.append("".join(rates))
    next_step=("照原件限定的范围登记批次、负责人、条件与实测值；单项许可不外推。" if trial["state"]=="recorded" else
               "先填已知记录、来源、待核事项及责任人/补填日期；待相关许可明确后，按其范围执行。")
    lines.append("下一步　" + next_step)
    return {"scope":"local_selected_material", "source_statements":statements, "catalog_fields":fields, "unverified_fields":missing,
            "catalog_fields_documented":not bool(missing), "site_trial_permission":trial["state"], "decisions":accepted,
            "proposed_stations":proposed,
            "reproducibility_documented":reproduced, "rate_notes":rates, "next_step":next_step, "message":"\n".join(lines)}

