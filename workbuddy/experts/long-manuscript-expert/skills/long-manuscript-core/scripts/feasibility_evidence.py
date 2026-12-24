"""Build a field trial sheet from locatable evidence, with decisions scoped to each action."""
from io import BytesIO
from hashlib import sha256
from pathlib import Path
import re


TRIAL = re.compile(r"试样|试运行|试产|试制|小试|试机|试验|试行|试点|试一班|开机")
STOCK = re.compile(r"库存|仓里|仓存|待发|待出货|有货|当天.{0,5}[发出]货|出货计划")
ACCEPTANCE = re.compile(r"合格[线标条判]|通过[线条件口径]|验收[标准口径条件线]|抽检比例|允收|零缺陷|零开裂")
RELEASE = re.compile(r"放行|准予发货|交付使用|投入使用|批准上线|批准投产|批量投产")
PURCHASE = re.compile(r"采购|购置|换设备|购买|换机")
ROW_NUMBER = re.compile(r"第\s*[0-9零一二三四五六七八九十百]+(?:\s*[、及和至—-]\s*[0-9零一二三四五六七八九十百]+)*\s*[行项]")
DECISION = re.compile(r"已(?:经)?(?:批[准复]|获批|获准|同意|确认|批准)|批准|核准|同意|签准|允许|准予|授权|获准|签发|批准令")
UNCERTAIN = re.compile(r"是否|有无|未(?:予|曾|经|获|能)?(?:批|准|确|签|定)|待(?:批|核|确认|签|定)|"
                       r"尚无|没有.{0,8}(?:批|同意|授权)|没(?:有)?定|不同意|禁止|不得|不准|无权|不予|"
                       r"拟|提议|提请|准备|建议|计划|假设|如果|倘若|一旦|若|等.{0,12}(?:批准|确认)|申请|撤回|撤销|作废")
NEGATIVE = re.compile(r"暂缓|收回|驳回|不批准|不允许|取消|不再|不适用|不能|不许|未经|未签|没有|并非|"
                      r"未得|未收到|未取得|未提|未.{0,6}(?:同意|批准|许可)|拒绝|否决|暂不|从未|无法|"
                      r"不代表|不意味着|不等于|不清楚|不明确|听说|据说|传闻|以为|猜测|可能|自称|希望|请问")
REVOKED_REFERENCE = re.compile(r"(?:上述|此前|该|这项|原)(?:决定|批准|授权|同意|许可).{0,9}(?:撤销|撤回|作废|失效|取消)")
ISSUER = re.compile(r"主管|负责人|所有者|有权|受权|评审会|委员会|(?:厂|院|校|科|处|站|店|组|部|班)长|主任|经理|质量|品控|安监|"
                    r"授权人|批准人|审批人|项目方|仓管|台账|规程|批准单|签发|已获批|已获准|获准|获批")
TRIAL_NAME = "试验范围与许可"
STOCK_NAME = "库存与待发安排"
ACCEPT_NAME = "验收口径与判定"
RELEASE_NAME = "交付与放行"
PURCHASE_NAME = "采购或更换决定"
OBSERVE_NAME = "分组观察记录"
RETURN_NAME = "同期同批退回记录"
FACT_NAME = "材料已证事实与原话"
WAIT = "待核前提。责任人 ______　补填日期 ______。"
DECIDER = "须由对本事项有权限的负责人确认。责任人 ______　补填日期 ______。"


def needs_trial_sheet(spec):
    if spec.get("track") != "feasibility":
        return False
    parts = [spec["title"], spec["summary"]["text"], spec["next"], spec["limit"]]
    parts.extend(source["quote"] for source in spec["sources"])
    parts.extend(cell for row in spec["rows"] for cell in row["cells"])
    context = "\n".join(parts)
    return bool(TRIAL.search(context) or RELEASE.search(context) or ACCEPTANCE.search(context) and
                re.search(r"试验|试用|试点|设备|样机|产线|班组|试装", context))


def author_text(spec):
    return "\n".join([spec["summary"]["text"], spec["limit"], spec["next"],
                      *(v for row in spec["rows"] for v in row["cells"])])


def source_context(source, raw):
    """Return the cited lines, page or cell; use only complete statements for a permission."""
    suffix = Path(source["file"]).suffix.lower()
    loc = source["at"]
    if suffix in {".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".log"}:
        line = re.search(r"(?<![A-Za-z0-9])L(\d+)(?:[-–—]L?(\d+))?", loc)
        if line:
            lo, hi = int(line[1]), int(line[2] or line[1])
            return "\n".join(raw.decode("utf-8-sig").splitlines()[lo-1:hi])
    if suffix == ".xlsx":
        from workbook_support import excel
        match = re.fullmatch(r"(?:'?(.*?)'?!)?(\$?[A-Za-z]{1,3}\$?[1-9]\d*)", loc.strip())
        if match:
            book = excel().load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
            try:
                name = match[1] or (book.sheetnames[0] if len(book.sheetnames) == 1 else "")
                if name in book.sheetnames:
                    return str(book[name][match[2].replace("$", "")].value or "")
            finally:
                book.close()
    if suffix == ".pdf":
        from pypdf import PdfReader
        match = re.search(r"(?:第|[pP]\.?\s*|页\s*)(\d+)|(\d+)\s*页", loc)
        if match:
            reader = PdfReader(BytesIO(raw))
            page = int(match[1] or match[2]) - 1
            if not reader.is_encrypted and 0 <= page < len(reader.pages):
                return reader.pages[page].extract_text() or ""
    return ""


def evidence_contexts(sources, binaries):
    records = []
    for i, source in enumerate(sources, 1):
        text = source["quote"].strip()
        if source.get("source_kind") in {"unconfirmed_summary", "previous_summary"} or binaries[source["file"]].startswith(
                "本段为查询时的整理说明，来源原话待核。".encode()):
            records.append((i, False, []))
            continue
        try:
            context = source_context(source, binaries[source["file"]])
        except Exception:
            # A binary can be encrypted, unavailable to a local reader or contain a bad cell.
            # The cited original remains available; no action can be granted by this excerpt.
            context = ""
        verbatim = bool(text and text in context)
        # "批准放行" can also be a substring of "未批准放行" or precede an exception.
        chunks = [s.strip() for s in re.split(r"(?<=[。！？!?])|\n", context) if s.strip()]
        selected = [s for s in chunks if s in text]
        records.append((i, verbatim, selected))
    return records


def trial_source_basis(root, paths, binaries, original, prior=None):
    """Accept original input files, or verified prompt lines. Keep local summaries identified."""
    from inline_source import read_proof
    result = {}
    prior = prior or {}
    for name, path in paths.items():
        raw = binaries[name]
        digest = sha256(raw).hexdigest()
        basis = {"kind":"source_file", "sha256":digest}
        if raw.startswith("本段为查询时的整理说明，来源原话待核。".encode()) or Path(name).name=="查询整理说明.md":
            basis["kind"] = "unconfirmed_summary"
        elif original and (path.is_relative_to(root/"method-inputs") or Path(name).name=="现场摘要.md"):
            original_digest = sha256(original.encode()).hexdigest()
            saved = prior.get(name, {})
            proof = read_proof(root, path, original)
            if proof.get("kind")=="user_sentences" and proof.get("sourceSha256")==digest and proof.get("verifiedLines"):
                basis.update(kind="user_sentences", originalSha256=original_digest, verifiedLines=proof["verifiedLines"])
            elif (saved.get("kind")=="user_sentences" and saved.get("sha256")==digest and
                  saved.get("originalSha256")==original_digest and saved.get("verifiedLines")):
                basis = dict(saved)
            else:
                basis["kind"] = "previous_summary"
        result[name] = basis
    return result


def decision_evidence(records, topic, stock=False):
    affirmative, restricted, revoked = [], [], []
    for index, _, sentences in records:
        for sentence in sentences:
            if REVOKED_REFERENCE.search(sentence):
                revoked.append(index)
            # A decision for one action must not be applied to an action in a separate clause.
            for clause in re.split(r"[，,；;]", sentence):
                if not topic.search(clause):
                    continue
                if UNCERTAIN.search(clause) or NEGATIVE.search(clause):
                    restricted.append(index)
                elif DECISION.search(clause) or stock and re.search(r"经核|仓管.{0,8}确认|台账.{0,8}(显示|列明)", clause):
                    (affirmative if ISSUER.search(clause) else restricted).append(index)
    if revoked and any(i in revoked for i in affirmative):
        return "pending", sorted(set(affirmative + restricted + revoked))
    if restricted:
        return "scoped" if affirmative else "pending", sorted(set(affirmative + restricted))
    if affirmative:
        return "recorded", sorted(set(affirmative))
    return "pending", []


def make_trial_sheet(spec, binaries):
    """Return one projection for the workbook, HTML, chat and archived selection."""
    sources = spec["sources"]
    contexts = evidence_contexts(sources, binaries)
    refs = list(range(1, len(sources) + 1))
    source_text = "\n".join(s["quote"] for s in sources if s.get("source_kind") not in {"unconfirmed_summary", "previous_summary"})
    context = source_text + "\n" + author_text(spec)
    states = {}
    rows = []
    original_rows = {r["cells"][0]: r for r in spec["rows"]}

    def add(name, premise, step, criterion, pause, indices=None):
        row = {"cells": [name, premise, step, criterion, pause], "refs": indices or refs}
        previous = original_rows.get(name)
        if previous and previous.get("observations"):
            row["observations"] = previous["observations"]
            row["refs"] = sorted(set(row["refs"]) | set(row["observations"]))
        rows.append(row)

    def decision(name, topic, pending, action, scope):
        status, cited = decision_evidence(contexts, topic, stock=(name == STOCK_NAME))
        states[name] = status
        if status == "recorded":
            premise = "材料已记载本事项。核对出处" + "、".join(f"〔{i}〕" for i in cited) + "中所列的决定、对象、范围与条件。"
            criterion = "仅原文明确覆盖的对象和范围可按已有决定办理；其他情形待有权限者确认。"
        elif status == "scoped":
            premise = "原件含不同范围或状态的说法，逐项核对出处中的对象、日期及限制。"
            criterion = "有明确决定的范围按该决定办理，冲突或未覆盖部分留待有权限者确认。"
        else:
            premise, criterion = pending, scope
        add(name, premise, action, criterion, "缺少本事项依据时保留待核；已获准的其他事项各按自己的范围办理。", cited)

    add(FACT_NAME, "逐字引文与原件位置见“出处”，其中的计划、问题和假设保持原意。",
        "核对材料记录的对象、批次和日期；将新增凭据及其位置写在末栏。",
        "来源、位置和原话相符后，才把对应事实用于判断。", "有分歧时分别记录来源和差异。")

    decision(TRIAL_NAME, TRIAL, DECIDER + "现有选录尚未核到明确试验许可。",
             "先登记试验对象、范围、条件与现有记录；有待判实物时标识并分开留存。",
             "拟请有权限的一方决定是否试验；确认的范围和条件记在本项后，按该范围实施。")
    if STOCK.search(context):
        decision(STOCK_NAME, STOCK, WAIT + "当日是否有库存或待发批次待核。",
                 "如涉及出货，核对实际库存或待发计划，登记数量、批号及出处。",
                 "核到实际台账后登记有、无或仍待核；这项记录不能授予出货权限。")

    fields = list(dict.fromkeys(k for k in ("温度", "压力", "速度", "误差", "耗时", "振动", "湿度", "产量", "开裂")
                                if k in context))
    supplied = spec.get("observation_fields", [])
    fields.extend(v for v in (supplied[:20] if isinstance(supplied, list) else []) if isinstance(v, str)
                  and re.fullmatch(r"[\w /％%℃°·－-]{1,18}", v) and not re.search(
                      r"准|合格|放行|采购|许可|必须|同意|执行|上线|交付|发货|投产|第.{0,4}[行项]", v))
    measurements = "、".join(dict.fromkeys(fields)) or "本次需要比较的指标与计量单位"
    cracking = bool("开裂" in context and "袋" in context)
    observed = ("本组开裂袋数 ÷ 本组实际检验袋数；分母未记时只写袋数。"
                if cracking else "用相同取样和计量口径比较；分母缺失时只记实测值。")
    add(OBSERVE_NAME, "建议观察。填写对象、组别、样本数、时间、版本和测试条件。",
        "实际试验应在相应许可范围内进行；逐组记录" + measurements + "、实检数、异常数及单位。",
        observed, "异常单列；有待判实物时标识、隔离，交负责人核对。")
    if re.search(r"退回|退货", source_text) and re.search(r"发货|出货|发运", source_text):
        add(RETURN_NAME, "历史记录按同期同批对账。", "分别填同期同批的退回数、实际发货数及两份单据的定位。",
            ("历史退回率 = 同期同批退回袋数 ÷ 同期同批发货袋数。" if cracking else
             "历史退回率 = 同期同批退回数 ÷ 同期同批发货数。") + "分母待补时只记数量。",
            "批次或期间对不上时先留待核；历史分母与本组实检数分开填写。")

    decision(ACCEPT_NAME, ACCEPTANCE, DECIDER + "质量判定口径及任何数量阈值待核。",
             "把拟观察的指标、适用批次、取样方法与有权限者已确认的口径分别登记。",
             "未取得相应确认只记录观察结果、隔离待判；填写依据后才按其范围判定合格。")
    if RELEASE.search(context):
        decision(RELEASE_NAME, RELEASE, DECIDER + "交付或放行许可待核。",
                 "登记拟交付的对象及依据；许可未明确时只记录、标识并隔离待判。",
                 "只在有权限者明确批准的对象、批次和条件内交付或放行。")
    if PURCHASE.search(context):
        decision(PURCHASE_NAME, PURCHASE, DECIDER + "采购或更换权限待核。",
                 "登记方案、所需证据与实际决定者；试验观察与采购决定分开。",
                 "采购或更换须有覆盖该事项的批准；已有授权按原范围办理。")

    known = [(i, s["quote"]) for (i, verified, sentences), s in zip(contexts, sources)
             if verified and sentences and "".join(sentences) == "".join(s["quote"].strip().splitlines())]
    lead = ("材料原话〔" + str(known[0][0]) + "〕“" + known[0][1] + "”" if known else
            "按出处逐条核对选录，原件尚待进一步核准。")
    scope = ("试验许可原件已有记载，按其中的对象、范围、条件办理。" if states[TRIAL_NAME] == "recorded" else
             "试验许可按原件逐项核范围，有冲突的部分待核。" if states[TRIAL_NAME] == "scoped" else
             "当前可先备好观察表、登记与隔离待判；拟请有权限者决定是否试验。另有既有批准时可核回其原件，按其范围办理。")
    notes = ["各事项单独核准，试验许可不能代替验收、采购或放行的决定。"]
    if cracking:
        notes.append("试验开裂率按本组开裂袋数除以本组实际检验袋数；历史退回率按同期同批退回袋数除以同期同批发货袋数。缺分母时只写袋数。")
    if any(name in states and states[name] != "recorded" for name in (ACCEPT_NAME, RELEASE_NAME)):
        notes.append("未获相应确认的事项只作观察或留待判定。")
    approved = [name for name, state in states.items() if name != TRIAL_NAME and state in {"recorded", "scoped"}]
    if approved:
        notes.append("另有来源记录的事项为" + "、".join(approved) + "，按出处注明的适用范围核回。")
    names = "、".join("“" + row["cells"][0] + "”" for row in rows if row["cells"][0] != FACT_NAME)
    title = spec["title"]
    if ROW_NUMBER.search(title) or re.search(r"已(?:获准|批准|合格|放行)|直接放行", title):
        title = "现场试验记录与待核决定"
    return {**spec, "title": title, "rows": rows, "summary": {"text": lead + scope, "refs": refs},
            "limit": "".join(notes), "next": "在试验表按项目名填写" + names +
            "。将责任人、补填日期、实测结果或许可原文位置记入相应末栏。",
            "trial_record": {"schema": "paper.file-trial.v1", "decisions": states}}

