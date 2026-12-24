"""From reviewed source excerpts to an editable, portable research decision and field sheet."""
import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlparse

import project_card as pc
import research_signoff
from research_inventory import inventory
from task_files import chat_base, confirmed_files


def required(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("缺少可读内容：" + key)
    return value.strip()


def evidence_ids(row, count):
    refs = row.get("refs")
    if not isinstance(refs, list) or not refs or any(type(i) is not int or not 1 <= i <= count for i in refs):
        raise ValueError("每项判断和操作行都须引用现有原件编号（从 1 开始）。")
    return refs


def check_investment_comparisons(data):
    """Require comparable source text before asserting net-order growth or a disjoint cohort."""
    quotes = [source["quote"] for source in data["sources"]]
    if not any("订单" in quote or "签约" in quote for quote in quotes):
        return
    prior = r"(?:去年同期|上年同期|上期|上季|前期|上季度)"
    net = r"(?:净签约额|净订单额?|订单净额|签约净额|扣除退订后的(?:订单|签约)(?:金额|额)?)"
    amount = r"(?:为|是|约|达到|合计|人民币|\s)*[\d一二三四五六七八九十百千万亿]"
    def prior_amount(metric):
        pattern = prior + r"[^。；，\n]{0,14}" + metric + amount
        return any(re.search(pattern, quote) for quote in quotes)
    comparable_net = prior_amount(net) or (prior_amount(r"(?:新签(?:订单|合同)(?:金额|额)?|签约额)")
                                            and prior_amount(r"(?:实际退订(?:金额|额)|已退订(?:金额|额)|退订金额)"))
    separate_batches = any(re.search(r"分别来自不同批|分属不同批|不是同一批|并非同一批", quote) and
                           not re.search(r"无法|未披露|尚未|待核|未说明|不能确认|是否", quote) for quote in quotes)
    sections = [data["summary"]["text"], data["limit"], data["next"],
                *(cell for row in data["rows"] for cell in row["cells"])]
    for row in data["rows"]:
        cells = " ".join(row["cells"])
        if re.search(r"(?:退订(?:为零|为?\s*0)|零退订|未退订)", cells) and re.search(r"全部转(?:为)?(?:了)?正式", cells):
            linked = any(re.search(r"(?:未退订|零退订|退订为零).{0,22}全部转(?:为)?正式", q) for q in quotes)
            qualified = re.search(r"(?:另行假设|同时假设|另假设|不能(?:说明|证明|推定)?|不代表|不等于|尚待确认是否).{0,16}(?:全部|均)转", cells)
            if not linked and not qualified:
                raise ValueError("请分别列示退订与转正。零退订本身不能证明试用订单全部转正。")
        if re.search(r"比值|收签比|收订比", cells) and not any(re.search(r"积压|逐单勾稽|订单兑现率", q) for q in quotes):
            if re.search(r"(?:说明|表明|证明)\s*(?:订单(?:开始|已经)?兑现|积压(?:继续)?扩大)", cells):
                if not re.search(r"(?:不能|不足以|尚无法|无法)(?:单独)?(?:说明|表明|证明)", cells):
                    raise ValueError("收入与当季签约额的比值可列作观察项。判断积压或订单兑现还要逐单或在手订单的证据。")
    for section in sections:
        for sentence in re.split(r"[。！？；;!?\n]", section):
            if (not separate_batches and re.search(r"(?:不是|并非|不属(?:于)?)同一批(?:货|设备|订单|次)", sentence)
                    and not re.search(r"不能(?:认定|断言|说)|无法(?:确认|认定)|是否|未证实", sentence)):
                raise ValueError("材料没有证明两批必然不同。请写明签约与收入的批次对应关系待核。")
            comparison = re.search(net + r".{0,40}" + prior + r".{0,12}(?:持平|同比增长|同比下降|相同|不变)", sentence)
            numeric_growth = re.search(net + r"[^。；;]{0,35}?(?<!毛额)同比\s*(?:[+＋−–-]|增长|下降|增加|减少|为)?\s*\d+(?:\.\d+)?\s*[%％]", sentence)
            if not comparable_net and numeric_growth and not re.search(r"(?:不能|无法|未能|不应|不可).{0,8}(?:说|算|判断|认定|写|视为)", sentence):
                if not re.search(r"(?:签约毛额|签约额毛额|毛额|签约总额|毛签约额).{0,10}同比", sentence[numeric_growth.start():]):
                    raise ValueError("请把本期假设净额与两期毛额同比拆开；计算净额同比需有上年同口径净额。")
            if comparison and not comparable_net:
                if not re.search(r"无法|不能|未披露|待核|不能判断|不可比|才可|仅数值", sentence):
                    raise ValueError("这项净额同比还缺同期同口径的原文。请补入上期净额的披露，或将本期退订情景单列。")


def check_feedback_scope(data):
    """A generic quoted opinion needs the speaker's confirmation before assigning it to a step."""
    from research_forms import confirmed_step, GENERIC_COMMENT, quoted_feedback
    unscoped = [v for v in quoted_feedback(data) if GENERIC_COMMENT.fullmatch(v)]
    if not unscoped:
        return
    narrative = [data["summary"]["text"], data["limit"], data["next"], *(v for r in data["rows"] for v in r["cells"])]
    for section in narrative:
        for sentence in re.split(r"[。！？；\n]", section):
            claim = re.search(r"(?:[两二几多]句|留言|好评|群评|原话).{0,75}(?:都(?:是|说的?是|在说|指向)|只(?:是说|说|讲|谈|覆盖|评价|能说明))(?:的?是|了|到|的是关于|这个|的是在)?[「“\"]?(预览|导出|下载|支付|注册|登录|下单)", sentence)
            if not claim or re.search(r"不能(?:说|认定)|无法(?:确认|断定)|并非|是否", sentence):
                continue
            for comment in unscoped:
                if not confirmed_step(comment, claim[1], data):
                    raise ValueError("有一句一般性评价没有点名具体操作。请分别引用两句，待发言人确认指的是哪一步。")


def check_unmatched_cohort(data):
    """A missing identity join cannot establish that an activity cohort gave no feedback."""
    from research_forms import channel_boundary
    if not channel_boundary(data):
        return
    group = (r"(?:只(?:看过|看了|看|做了)?预览|(?:没(?:有)?|未)(?:点(?:击|过)?|尝试|使用|收到|完成|进入)"
             r"(?:过)?(?:导出|下载|提示|注册|付款|支付)|(?:收到|点过|完成)(?:完成提示|导出|下载|注册|支付))")
    no_feedback = (r"(?:没有(?:任何)?|暂无(?:任何)?|无(?:任何)?|均未|都没(?:有)?|无人|没人|未有任何)"
                   r"(?:人|一人|一条)?(?:在群里|在群中)?(?:留言|发言|接话|评论|反馈)")
    claim = re.compile(r"(?P<group>" + group + r")[^。！？\n]{0,45}?" + no_feedback)
    uncertain = re.compile(r"是否|待核|尚待|不能断定|无法判断|不能判断|不能说明|不能据此|可能|假如|如果|若")
    sources = [s["quote"] for s in data["sources"]]
    texts = [data["summary"]["text"], data["limit"], data["next"],
             *(value for row in data["rows"] for value in row["cells"])]
    for text in texts:
        for match in claim.finditer(text):
            start = max(text.rfind(char, 0, match.start()) for char in "。！？；\n") + 1
            if uncertain.search(text[start:match.end()]):
                continue
            supported = any(observed["group"] == match["group"] and
                            not uncertain.search(source[max(0, observed.start()-12):observed.end()])
                            for source in sources for observed in claim.finditer(source))
            if not supported:
                raise ValueError("群昵称与后台账号尚未核对。缺少可对到该组的逐人记录，不能写这组无人留言；请将各组是否留言留待核实。")


def check_purchase_authority(data):
    purchase = r"(?:换机|换设备|采购|购置|更换设备)"
    roles = r"(?:[\u4e00-\u9fff]{0,3}(?:主任|经理|主管|厂长|组长)|采购部|质检部|包装班)"
    claim = re.compile(r"由(" + roles + r")[^，。；]{0,20}?(?:定|决定|拍板|批准|确定)[^，。；]{0,10}?" + purchase)
    sources = [source["quote"] for source in data["sources"]]
    for text in [data["summary"]["text"], data["next"], *(v for r in data["rows"] for v in r["cells"])]:
        for sentence in re.split(r"[。！？；\n]", text):
            match = claim.search(sentence)
            if not match or re.search(r"建议|拟请|待确认|尚未|是否", sentence):
                continue
            person = re.escape(match[1])
            authority = person + r"[^。；]{0,25}(?:负责|获授权|决定|批准|拍板|确定)[^。；]{0,12}" + purchase
            if not any(re.search(authority, quote) for quote in sources):
                raise ValueError("试样许可和购置决定分属不同事项。请补该角色可决定购置或验收门槛的原话，或将其列为待共同商定。")


def verified_sources(data, workspace, archived):
    binaries = {}
    paths = {}
    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("至少需要一条已看过原件的定位。")
    for src in sources:
        loc, quote = required(src, "at"), required(src, "quote")
        rel = required(src, "file")
        if data["audience"] == "client" and src.get("share") not in {"public", "approved"}:
            raise ValueError("对外选件只接受公开原件或本人明确选定的可分享摘录。")
        if data["audience"] == "client":
            required(src, "label")
        path = pc._confined(workspace, rel)
        if not path.exists() and rel in archived and not path.is_symlink():
            path = archived[rel]
        if path.is_symlink() or not path.is_file():
            raise ValueError("找不到选定的原件：" + rel)
        if src.get("url"):
            parsed = urlparse(src["url"])
            if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError("公开来源需要有效的原文网址。")
        if rel not in binaries:
            binaries[rel] = path.read_bytes()
            paths[rel] = path
        raw = binaries[rel]
        if path.suffix.lower() in {".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".log"}:
            lines = raw.decode("utf-8-sig").splitlines()
            match = re.search(r"(?<![A-Za-z0-9])L(\d+)(?:[-–—]L?(\d+))?(?![\dA-Za-z])", loc)
            if not match:
                raise ValueError("文本摘录须写明 L起行 或 L起行-L末行：" + rel)
            first, last = int(match[1]), int(match[2] or match[1])
            if first < 1 or last < first or last > len(lines) or quote not in "\n".join(lines[first-1:last]):
                raise ValueError("摘录与所列原文行不符：" + rel)
        else:
            ext = path.suffix.lower()
            patterns = {".pdf": r"(第?\s*\d+\s*页|[pP]\.?\s*\d+|页\s*\d+)",
                        ".xlsx": r"[A-Za-z]{1,3}[1-9]\d*", ".xls": r"[A-Za-z]{1,3}[1-9]\d*",
                        ".pptx": r"(\d+|[一二三四五六七八九十]+)\s*[页张]|[Ss]lide\s*\d+"}
            if ext in {".mp4", ".mov", ".wav", ".aif", ".aiff", ".mp3", ".m4a", ".webm"}:
                patterns[ext] = r"\d{1,2}[:：]\d{2}"
            if ext in patterns and not re.search(patterns[ext], loc):
                raise ValueError("请补上能回看的页、单元格或时间点：" + rel)
    return binaries, paths


def check_spec(data, workspace, archived):
    import research_forms as forms
    import research_numbers
    if data.get("track") not in forms.FORMS or data.get("audience") not in {"internal", "client"}:
        raise ValueError("请选择研究用途与本次接收人范围。")
    for key in ("title", "limit", "next"):
        required(data, key)
    if "outreach" in data:
        outreach = data["outreach"]
        if data["track"] != "fieldwork" or not isinstance(outreach, dict):
            raise ValueError("在线访谈邀请和提问随用户调研底稿交付。")
        required(outreach, "invitation")
        questions = outreach.get("questions")
        if not isinstance(questions, list) or not questions or any(
                not isinstance(item, str) or not item.strip() for item in questions):
            raise ValueError("请填写可直接发给受访者的具体问题。")
    binaries, paths = verified_sources(data, workspace, archived)
    count = len(data["sources"])
    required(data["summary"], "text")
    evidence_ids(data["summary"], count)
    if not isinstance(data.get("rows"), list) or not data["rows"]:
        raise ValueError("至少给出一条可实际使用的记录。")
    for row in data["rows"]:
        if not isinstance(row.get("cells"), list) or len(row["cells"]) != 5 or any(
                not isinstance(v, str) or not v.strip() for v in row["cells"]):
            raise ValueError("操作单每行填写该用途的五栏。")
        evidence_ids(row, count)
        observed = row.get("observations", [])
        if not isinstance(observed, list) or any(type(i) is not int or i not in row["refs"] for i in observed):
            raise ValueError("实际观察须绑定到本行已引用的原件。")
    if data["track"] == "investment":
        check_investment_comparisons(data)
    elif data["track"] == "feasibility":
        from feasibility_evidence import needs_trial_sheet
        if not needs_trial_sheet(data):
            check_purchase_authority(data)
            forms.check_trial_rates(data)
    elif data["track"] == "fieldwork":
        check_feedback_scope(data)
        check_unmatched_cohort(data)
    if data.get("scenario"):
        if data["audience"] != "internal":
            raise ValueError("整批内部成本限内部试算。")
        m = data["scenario"]
        evidence_ids(m, count)
        required(m, "currency")
        for k in ("price", "units", "cost"):
            try:
                n = Decimal(str(m[k]))
            except (KeyError, InvalidOperation):
                raise ValueError("试算缺少有效的数：" + k)
            if not n.is_finite() or n < 0 or n > Decimal("1e15"):
                raise ValueError("试算数值超出有效范围：" + k)
        research_numbers.validate(m, data["sources"], binaries)
        research_numbers.verify_price_language(data)
    return binaries, paths


def save_member(root, rel, raw):
    path = pc._confined(root, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError("已有文件内容不同，请从现有项目重开。")
        return
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".research-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def deliver(root, task, workspace=None):
    import research_forms as forms
    import research_numbers
    import research_working as working
    from table_project import open_project
    card = open_project(root)
    desk = card.get("research_desk")
    if not desk:
        raise ValueError("该项目请从原底稿入口重开。")
    files = [pc._confined(root, rel) for rel in desk["files"]]
    changed = False
    if desk.get("working"):
        current = working.checked_copy(root, desk)
        changed = current != pc._confined(root, desk["template"]).read_bytes()
    selection = json.loads(pc._confined(root, desk["selection"]).read_bytes())
    spec = selection["spec"]
    receipt = confirmed_files(task, files, chat_root=chat_base(task, workspace))
    reply = [spec["summary"]["text"], spec["limit"], forms.reader_next_action(spec)]
    site_assessment = None
    if spec.get("trial_record", {}).get("schema") == "paper.file-trial.v1":
        import research_method
        from feasibility_evidence import evidence_contexts, trial_source_basis
        from method_field_facts import field_reading
        original = research_method.selected(root)
        paths = {name: pc._confined(root, rel) for name, rel in selection["archived_sources"].items()}
        binaries = {name: path.read_bytes() for name, path in paths.items()}
        inherited = trial_source_basis(root, paths, binaries, original, selection.get("source_provenance"))
        sources = [{**source, "source_kind": inherited[source["file"]]["kind"]} for source in spec["sources"]]
        evidence = evidence_contexts(sources, binaries)
        site_assessment = field_reading("\n".join(s for _, exact, statements in evidence if exact for s in statements))
        if site_assessment:
            reply = [site_assessment["message"], spec["limit"], forms.reader_next_action(spec)]
        elif any(source["source_kind"] in {"unconfirmed_summary", "previous_summary"} for source in sources):
            reply = ["交接包保留当时的整理说明与表格。这些文字尚缺用户原话或独立原件依据。",
                     "先登记待核事项、责任人及补填日期。试验、判定及放行各按有权限者已确认的范围办理。"]
        if original:
            known = research_method.read(root, original)
            chosen = known.get("selected_method", {})
            if known.get("saved_verified_result") and chosen:
                method_text = f"原单 {original} 当时线上选中《{chosen['name']}》，现场取样仍按已核的材料和权限安排。"
                if chosen["steps"]:
                    steps = "\n".join(f"{i}. {step}" for i, step in enumerate(chosen["steps"], 1))
                    method_text += "\n随包方法步骤（仅在对应条件已核准的范围内采用）\n" + steps
                reply.insert(0, method_text)
    if note := forms.feedback_note(spec):
        reply.insert(0, note)
    if outreach := spec.get("outreach"):
        reply.extend(["可直接发出的邀请\n" + outreach["invitation"],
                      "可以接着问\n" + "\n".join(f"{i}. {v}" for i, v in enumerate(outreach["questions"], 1))])
    receipt["final_reply"] = "\n\n".join([*reply, receipt["delivery_message"]])
    signoff = selection.get("signoff")
    if signoff and spec["track"] == "feasibility" and spec["audience"] == "internal":
        detail = research_signoff.summary(signoff["records"], signoff["runs"], signoff["tasksWithRuns"])
        receipt["signoff_summary"] = detail
        judgment = research_signoff.receipt_checked_judgment(spec["summary"]["text"], signoff["records"])
        if judgment != spec["summary"]["text"]:
            judgment += "\n旧版决策单保留了交付时的判断，本轮已按签收原件核正。"
        links = receipt["delivery_message"]
        receipt["delivery_message"] = "\n\n".join((detail, judgment, links))
        receipt["present_files"]["explanation"] = receipt["delivery_message"]
        actions = research_signoff.handoff_lines(signoff["records"])
        if len(actions) > 12:
            actions = actions[:12] + ["其余任务逐项见决策单和签收明细。"]
        receipt["final_reply"] = "\n\n".join((
            detail, "下一班按任务号处理\n" + "\n".join(actions),
            "复跑时，在试验单末栏写下样本、版本和实际看到的结果。由接收方确认后更新签收记录。", links,
        ))
    boundary = research_numbers.price_boundary(spec["scenario"]) if spec.get("scenario") else None
    return {**receipt, "revision": card["revisions"]["draft_revision"],
            "price_boundary": boundary,
            **({"site_assessment": site_assessment} if site_assessment else {}),
            "working_sheet_modified": changed,
            "head": desk["head"], "track": desk["track"], "audience": desk["audience"],
            "source_selection": str(pc._confined(root, desk["selection"])), "preference": desk.get("preference")}


def build(root, workspace, task, spec, expected=None):
    import draft_head
    import research_forms as forms
    import research_working as working
    from table_project import open_project
    schema_bytes = json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    spec = {key: value for key, value in spec.items() if key != "trial_record"}
    root.resolve().relative_to(task.resolve())
    root.mkdir(parents=True, exist_ok=True)
    with draft_head.locked(root):
        card_file = root / "project-card.json"
        preimage = card_file.read_bytes() if card_file.exists() else None
        old = None
        archived = {}
        prior_basis = {}
        if preimage is not None:
            card = open_project(root)
            old = card.get("research_desk", {})
            if old.get("track") != spec.get("track") or old.get("audience") != spec.get("audience"):
                raise ValueError("接收人范围或研究用途变化，请建立独立项目。")
            old_selection = json.loads(pc._confined(root, old["selection"]).read_bytes())
            prior = old_selection["archived_sources"]
            prior_basis = old_selection.get("source_provenance", {})
            archived = {name: pc._confined(root, rel) for name, rel in prior.items()}
        binaries, paths = check_spec(spec, workspace, archived)
        if spec["track"] == "fieldwork":
            from fieldwork_invitation import voluntary_instructions
            spec = voluntary_instructions(spec)
        signoff = research_signoff.from_sources(spec, binaries)
        basis = {}
        if spec["track"] == "feasibility":
            from feasibility_evidence import make_trial_sheet, needs_trial_sheet, trial_source_basis
            if needs_trial_sheet(spec):
                if not signoff:
                    import research_method
                    basis = trial_source_basis(root, paths, binaries, research_method.selected(root), prior_basis)
                    spec = {**spec, "sources": [{**source, "source_kind": basis[source["file"]]["kind"]}
                                                for source in spec["sources"]]}
                    spec = make_trial_sheet(spec, binaries)
                # Signed task receipts keep their own, independently verified scopes.
                check_purchase_authority(spec)
                forms.check_trial_rates(spec)
        key = sha256(schema_bytes)
        for name, raw in sorted(binaries.items()):
            key.update(name.encode() + b"\0" + sha256(raw).digest())
        fingerprint = key.hexdigest()
        if preimage is None:
            if expected:
                raise ValueError("未找到要接续的项目。")
            card = pc.create_card(topic=spec["title"], reader=spec["audience"], decision=forms.reader_next_action(spec),
                                  scope={"track": spec["track"]})
        else:
            if old["head"] == fingerprint:
                return deliver(root, task, workspace)
            if old["head"] != expected:
                raise ValueError("已有更新，请先重开并在当前版本上修订。")
            pc.bump(card, "draft_revision", reason="据本次选定材料更新研究成果")
        revision = card["revisions"]["draft_revision"]
        folder = f"drafts/{revision:03d}-{fingerprint[:10]}"
        row_aliases, defer_old_sheet = {}, False
        if spec.get("trial_record"):
            row_aliases, defer_old_sheet = working.trial_carry_plan(root, old, spec)
        known = {r["path"] for r in card["material_coverage"]["actually_read"]}
        closure = {}
        bindings = {}
        for name, raw in binaries.items():
            digest = sha256(raw).hexdigest()
            # Short, content-addressed copies preserve portable paths even for deep workspaces.
            suffix = Path(name).suffix.lower()
            rel = f"inputs/{digest}{suffix}"
            save_member(root, rel, raw)
            bindings[name] = rel
            closure[str(paths[name])] = digest
            closure[str(pc._confined(root, rel))] = digest
            if rel not in known:
                pc.bind_material(card, path=rel, data=raw, category="read")
                known.add(rel)
        selection = folder + "/研究依据.json"
        evidence = {"spec": spec, "archived_sources": bindings}
        if basis:
            evidence["source_provenance"] = basis
        if signoff:
            evidence["signoff"] = signoff
            judgment = research_signoff.receipt_checked_judgment(spec["summary"]["text"], signoff["records"])
            if judgment != spec["summary"]["text"]:
                evidence["submitted_summary_text"] = spec["summary"]["text"]
                spec = {**spec, "summary": {**spec["summary"], "text": judgment}}
                evidence["spec"] = spec
        assets = {selection: json.dumps(evidence, ensure_ascii=False,
                                        indent=2).encode()}
        kind, sheet = forms.FORMS[spec["track"]][:2]
        main = folder + "/" + kind + ".html"
        try:
            sheet_raw = forms.workbook(spec, signoff)
            companion = folder + "/" + sheet + ".xlsx"
        except ImportError:
            sheet_raw = forms.csv_working_sheet(spec, signoff)
            companion = folder + "/" + sheet + ".csv"
        assets[main] = forms.render_html(spec, bindings, signoff, Path(companion).name)
        template = folder + "/首次交付/" + Path(companion).name
        assets[template] = sheet_raw
        for rel, raw in assets.items():
            # A retry after interruption can reuse the staged workbook, whose ZIP timestamps vary.
            file = pc._confined(root, rel)
            if rel == template and file.exists() and companion.endswith(".xlsx"):
                from workbook_support import excel
                load_workbook = excel().load_workbook
                from io import BytesIO
                def values(content):
                    book = load_workbook(BytesIO(content), read_only=True, data_only=False)
                    try:
                        return [(s.title, list(s.values)) for s in book]
                    finally:
                        book.close()
                prior = file.read_bytes()
                if values(prior) != values(raw):
                    raise ValueError("暂存的工作表与本次内容不同。")
                raw = prior
            save_member(root, rel, raw)
            pc.add_deliverable(card, path=rel, kind="editable_draft" if rel == main else
                               ("data_table" if rel == template else "source_selection"), data=raw, readback=True)
            closure[str(file)] = sha256(raw).hexdigest()
        base_sheet = pc._confined(root, template).read_bytes()
        working_file = pc._confined(root, companion)
        if old and old.get("working"):
            prior_working = pc._confined(root, old["working"])
            closure[str(prior_working)] = pc._sha(prior_working.read_bytes())
        cited_fieldwork = spec["track"] == "fieldwork" and spec["audience"] == "internal"
        copied = working.carry_answers(root, None if defer_old_sheet else old, base_sheet, working_file.suffix,
                                       preserve_source_order=cited_fieldwork, row_aliases=row_aliases)
        if working_file.exists() and working_file.suffix == ".xlsx":
            if working.sheet_values(working_file.read_bytes(), ".xlsx") != working.sheet_values(copied, ".xlsx"):
                raise ValueError("存在尚未确认的手填工作表，请先保留该文件。")
        else:
            save_member(root, companion, copied)
        closure[str(working_file)] = pc._sha(working_file.read_bytes())
        card.setdefault("working_sheets", []).append(companion)
        card["research_desk"] = {"head": fingerprint, "track": spec["track"], "audience": spec["audience"],
                                 "files": [main, companion], "working": companion, "template": template, "selection": selection,
                                 "preference": spec.get("preference", card.get("research_desk", {}).get("preference"))}
        draft_head.publish(card, root, preimage, closure)
        return deliver(root, task, workspace)


def record_observation(root, workspace, task, row_name, source, location, quote):
    from table_project import open_project
    card = open_project(root)
    desk = card.get("research_desk", {})
    if desk.get("audience") != "internal":
        raise ValueError("请从可接收该原话或观察的内部研究项目补录。")
    spec = json.loads(pc._confined(root, desk["selection"]).read_bytes())["spec"]
    rows = [row for row in spec["rows"] if row["cells"][0] == row_name]
    if len(rows) != 1:
        raise ValueError("请按当前表格首列选择唯一需要补录的一行。")
    item = {"file": source, "at": location, "quote": quote, "share": "internal"}
    if item not in spec["sources"]:
        spec["sources"].append(item)
    index = spec["sources"].index(item) + 1
    row = rows[0]
    if index in row.get("observations", []):
        return deliver(root, task, workspace)
    if index not in row["refs"]:
        row["refs"].append(index)
    if index not in row.setdefault("observations", []):
        row["observations"].append(index)
    spec["observation_update"] = {"source": index, "row": row_name, "previous_judgment": spec["summary"]["text"],
                                  "previous_limit": spec["limit"], "previous_next": spec["next"]}
    return build(root, workspace, task, spec, desk["head"])


def open_shared_receipt(project, task, workspace, original=None):
    """A receipt-only handover can be reopened without a source-bearing project card."""
    import research_method
    from handover_scope import BLANK_SHEET, HANDOFF_SHEET_USE, SHARE_MANIFEST
    marker = pc._confined(project, SHARE_MANIFEST)
    if (project / "project-card.json").exists() or not marker.is_file():
        return None
    manifest = json.loads(marker.read_bytes())
    if (manifest.get("schema"), manifest.get("scope")) != ("paper.share.v1", "receipt-only"):
        return None
    op = research_method.selected(project)
    if original and original != op or op != manifest.get("original"):
        raise ValueError("所选单号和接班包里的原号不同，请打开该原号的完整交件。")
    method = research_method.read(project, op) if op else None
    receipt = confirmed_files(task, [pc._confined(project, BLANK_SHEET)], chat_root=chat_base(task, workspace))
    note = HANDOFF_SHEET_USE + "所引材料须请原持有人核回。"
    if method:
        note += "原查询单号为 " + op + "。" + method["message"]
    return {**receipt, "share_scope": "receipt-only", "method": method,
            "final_reply": note + "\n" + receipt["delivery_message"]}


def append_handover(result, args):
    import research_method
    from table_project import handover
    root = args.project.resolve()
    original = args.original or research_method.selected(root)
    if not original and args.share_scope == "full":
        return result
    bundle = handover(root, original=original, output_dir=args.task.resolve(), share_scope=args.share_scope,
                      expected_head=result.get("head"))
    item = confirmed_files(args.task, [Path(bundle["handover"])], chat_root=chat_base(args.task, args.workspace))
    note = bundle["disclosure"]
    if original:
        note += f" 查询单号为 {original}。{bundle['method']['message']}"
    if args.share_scope == "receipt-only":
        # Create this outward receipt from scratch. Even diagnostic/output fields in
        # the normal delivery carry quotes, original paths, workbook cells and links.
        result = item
        result["final_reply"] = note + "\n" + item["delivery_message"]
    else:
        result["final_reply"] += "\n\n" + note + "\n" + item["delivery_message"]
        result["delivery_message"] += "\n" + item["delivery_message"]
        result["items"].extend(item["items"])
        result["present_files"]["files"].extend(item["present_files"]["files"])
        result["present_files"]["explanation"] = result["final_reply"]
    result["handover"] = bundle["handover"]
    result["share_manifest"] = bundle["share_manifest"]
    return result


def main():
    from handover_scope import share_scope_args
    from research_forms import FORMS, TRACK_GUIDANCE
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    query = subs.add_parser("method-query", help="按材料使用随包方法，本版不提交查询")
    query.add_argument("--project", type=Path, required=True)
    query.add_argument("--track", choices=FORMS, required=True)
    query.add_argument("--summary", required=True, help="本人同意使用的简短业务摘要")
    query.add_argument("--user-request", help="本次用户明确要求查配套线上方法的原句，仅在本机判断用途")
    query.add_argument("--sector", help="材料中明确的行业，例如制造业")
    query.add_argument("--scenario", help="材料中明确的用途，例如产品可行性")
    query.add_argument("--online", action="store_true", help="兼容旧参数，本版只用本地方法")
    query.add_argument("--use-web", action="store_true", help="兼容旧参数，本入口不检索网页")
    lookup = subs.add_parser("method-read", help="从解压项目按原单号复核当时的结果")
    lookup.add_argument("--project", required=True, type=Path)
    lookup.add_argument("--original", help="需复核的原单号，缺省读取随包所选单号")
    lookup.add_argument("--online", action="store_true", help="兼容旧参数，在线核回暂停，只读已有原件")
    scan = subs.add_parser("inventory", help="盘点所选材料，查看原文位置、研究所需信息和离线方法。", description="盘点所选材料，查看原文位置、研究所需信息和离线方法。")
    scan.add_argument("--workspace", type=Path, required=True)
    scan.add_argument("--offset", type=int, default=0)
    scan.add_argument("--first-look", action="store_true", help="从本页若干原件摘出带定位的文本和表头，供首个判断使用。")
    scan.add_argument("--track", choices=FORMS, help="同时摘读原件并给出所选研究用途的制件字段和命令。")
    create = subs.add_parser("build", help="从原件与核实的选录生成可编辑底稿和工作表。", description="从原件与核实的选录生成可编辑底稿和工作表。")
    create.add_argument("--workspace", type=Path, required=True)
    create.add_argument("--spec", type=Path, required=True)
    create.add_argument("--previous")
    op = subs.add_parser("open", help="从本地项目或解压的交接包打开本次交件。", description="从本地项目或解压的交接包打开本次交件。")
    op.add_argument("--workspace", type=Path, help="当前聊天绑定的工作区，交接包子目录中的文件以它为基准生成可点击地址。")
    record = subs.add_parser("record", help="给指定用例或访谈对象录入有原件的实际结果")
    record.add_argument("--workspace", type=Path, required=True)
    for name in ("row", "source", "at", "quote"):
        record.add_argument("--" + name, required=True)
    pack = subs.add_parser("handover", help="预览分享清单，或导出同事可以独立打开的交接包。", description="预览分享清单，或导出同事可以独立打开的交接包。")
    pack.add_argument("--out", type=Path, help="明确导出的 ZIP 路径；预览时可省略。")
    pack.add_argument("--preview", action="store_true", help="只读回本次所选原单、分享范围、材料名与文件清单。")
    for action in (create, op, pack, record):
        share_scope_args(action)
    record.add_argument("--original", help="如果本次接班要带一笔历史原单，请给出其单号。")
    pack.add_argument("--original", help="只带所选的研究原单")
    for p in (create, op, record, pack):
        p.add_argument("--project", type=Path, required=True)
        p.add_argument("--task", type=Path, default=Path.cwd())
    for action in (create, op):
        action.add_argument("--reply", action="store_true", help="只打印可直接发到聊天里的已核实交付正文。")
        action.add_argument("--original", help="这次底稿及交接包所选的研究单号，默认沿用本项目选择")
    args = cli.parse_args()
    try:
        if args.command == "method-query":
            import research_method
            result = research_method.query(args.project, args.summary, args.track, args.online,
                                           user_request=args.user_request, sector=args.sector, scenario=args.scenario, use_web=args.use_web)
        elif args.command == "method-read":
            import research_method
            root = args.project.resolve(strict=True)
            result = research_method.read(root, args.original or research_method.selected(root), args.online, include_workbook=True)
        elif args.command == "inventory":
            result = inventory(args.workspace, offset=args.offset)
            if args.first_look or args.track:
                from research_preview import first_look
                result["first_look"] = first_look(args.workspace, result["files"], result["identical_files"])
                signoff_summary = research_signoff.preview_summary(args.workspace, result["first_look"])
                if signoff_summary:
                    result["signoff_summary"] = signoff_summary
                result["scope"] = "已盘点目录。first_look 只覆盖列出的原文位置，表格样行不能作为整批统计。"
                if args.track:
                    import file_methods
                    result["local_method"] = file_methods.guide(args.track)
                    result["share_options"] = "完整交接会带引用的原件或摘要、阅读稿、工作表和所选原单。若本人要剔除材料，选择 --exclude-summary，仅交原单和空白表。"
                    result["selection_guide"] = {
                        "instruction": "先用提问者的语言说出已读原件支持的一条判断及出处。下列字段说明用于填写选录；将字段说明换成本题事实。",
                        "decision": TRACK_GUIDANCE[args.track],
                        "spec": {
                            "track": args.track, "audience": "internal",
                            "title": "给本次读者的题名",
                            "summary": {"text": "本题已核判断", "refs": [1]},
                            "limit": "仍欠哪份证据", "next": "读者可执行的下一步",
                            "sources": [{"file": "原件相对路径", "at": "原件行号、页或单元格",
                                         "quote": "该处原话", "label": "出处名称", "share": "internal"}],
                            "rows": [{"cells": FORMS[args.track][2], "refs": [1]}],
                        },
                        "build": "build --workspace 原件目录 --spec 选录.json --project 项目目录 --task 当前任务目录 --reply",
                        "delivery": "将已核判断和输出中的两条链接放在最后一条答复。对外交件按已获准公开的摘录和接收范围另选。",
                    }
                    if args.track == "fieldwork":
                        from research_forms import feedback_note
                        excerpts = [{"quote": part["text"]} for item in result["first_look"]
                                    for part in item.get("excerpts", [])]
                        note = feedback_note({"track": args.track, "sources": excerpts})
                        if note:
                            result["selection_guide"]["source_readback"] = note
                        result["selection_guide"]["online_interview"] = {
                            "instruction": "用户要可发的邀请及问题时，将下面的 outreach 填入 spec。选已获准的渠道，由本人发出。",
                            "outreach": {"invitation": "面向本次对象、允许拒绝的简短邀请",
                                         "questions": ["请对方回忆最近一次实际使用的开放问题"]},
                        }
                if result["counts"].get("音视频", 0):
                    result["media_review"] = (
                        "音视频文件已经登记，内容待核。本轮先用可读原件完成交付。"
                        "用户明确选择转写后才申请在线或计费转写。"
                    )
        elif args.command == "build":
            result = build(args.project.resolve(), args.workspace.resolve(), args.task.resolve(),
                           json.loads(args.spec.read_text(encoding="utf-8-sig")), args.previous)
        elif args.command == "open":
            result = open_shared_receipt(args.project.resolve(), args.task, args.workspace, args.original)
            if result is None:
                result = deliver(args.project.resolve(), args.task.resolve(), args.workspace)
        elif args.command == "record":
            result = record_observation(args.project.resolve(), args.workspace.resolve(), args.task.resolve(),
                                        args.row, args.source, args.at, args.quote)
        else:
            from table_project import handover
            if not args.preview and not args.out:
                cli.error("导出请指定 --out，预览可用 --preview。")
            if args.out:
                args.out.resolve().relative_to(args.task.resolve(strict=True))
            result = handover(args.project.resolve(), args.out, original=args.original,
                              preview=args.preview, share_scope=args.share_scope)
            if not args.preview:
                result.update(confirmed_files(args.task, [args.out], chat_root=chat_base(args.task)))
                result["final_reply"] = result["disclosure"] + "\n" + result["delivery_message"]
        if args.command in ("build", "open", "record") and "share_scope" not in result:
            result = append_handover(result, args)
        if getattr(args, "reply", False):
            print(result.get("final_reply", result["delivery_message"]))
        else:
            print(json.dumps(result, ensure_ascii=False))
    except (KeyError, OSError, ValueError, TypeError, pc.CardError) as exc:
        cli.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    main()

