"""Select one research request, query once and carry the original receipt with its working paper."""
from hashlib import sha256
import json
import os
from pathlib import Path
from method_intent import requests_method_lookup
import meeting_task_choice as choices
import tempfile
from uuid import UUID

import draft_head
import file_methods
import refund_reconciliation
import project_card as pc
import strategy_client as base
import strategy_client_v2 as v2
import strategy_client_0200 as api


SELECTED = "strategy/selected-method.json"
LABEL = {
    "selected": "这笔查询选到了可以参考的研究方法。",
    "no_match": "这次没有匹配到适用的研究方法，可以按本地底稿继续。",
    "skipped": "服务已受理这笔查询，按本次材料和可用能力没有选出可以直接采用的方法。可以先按本地底稿继续。",
    "needs_selection": "有多个研究方向可选，需先确认本次要采用的方向。",
    "unknown": "这笔查询的结果尚未核实。请保留原号，手头的底稿可以继续使用。",
}

PLAN_CHECKS = {
    "subject_period": "写清对象、起止期间和比较范围。",
    "denominator_metric": "逐项核对指标的分子、分母和单位。",
    "independence": "查明不同证据是否来自独立来源。",
    "counterevidence": "找出会推翻当前判断的原始记录。",
    "applicability": "核实方法的适用条件是否满足。",
    "source_freshness": "核对原始资料的日期和版本。",
    "conflict_alignment": "把互相冲突的出处并排列出。",
    "author_protection": "保留作者已确认的表达与手工修改。",
    "claim_to_section": "把每项判断对应到原件的具体位置。",
    "alternative_explanation": "列出另一种解释及可区分两者的证据。",
}


def number(value):
    try:
        parsed = str(UUID(value))
    except (TypeError, ValueError, AttributeError):
        raise ValueError("请使用原回执上的完整查询单号。") from None
    if parsed != value:
        raise ValueError("请使用原回执上的完整查询单号。")
    return parsed


def selected(root):
    pointer = pc._confined(Path(root).resolve(), SELECTED)
    if not pointer.exists():
        return None
    return number(json.loads(pointer.read_bytes())["request_id"])


def choice_bytes(op):
    return api.canonical_bytes({"schema": "paper.desk-method-selection.v1", "request_id": number(op)})


def select(root, op):
    path = pc._confined(root, SELECTED)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(choice_bytes(op))
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def open_client(root, op, online=False, transport=None):
    client = api.Client0200(root, remote_enabled=online and not REMOTE_PAUSED, transport=transport or api.bounded_https_transport)
    if not client.restore(number(op)).get("restored"):
        raise ValueError("在这份项目里找不到与所选单号相符的原记录，请带上原项目或完整交接包。")
    return client


def describe(root, op, method, receipt_state, *, origin, confirmed=False, applicability=None, local_method=None):
    status = method.get("status", "unknown")
    validity = {
        "expired": "服务已核回当时的决定。该单已过期，原号仅供查证。",
        "catalog_changed": "服务已核回当时的决定。方法目录已更新，原决定仅供查证。",
        "recorded": "本次线上查询已经返回并核对了原决定。" if origin == "live_query" else "服务已核回当时的决定。本次复读只用于对账。",
        "unknown": "服务侧尚不能确认这笔原单。当前显示本机留存情况。",
        "unavailable": "这次没有取得服务回执。当前显示本机留存情况。",
        "local_only": "目前展示随项目保存的历史记录。",
    }
    answer = {"original": op, "outcome": status, "message": validity[receipt_state] + LABEL.get(status, LABEL["unknown"]),
              "decision_id": method.get("decision_id"), "online_confirmed": confirmed,
              "receipt_state": receipt_state, "historical_confirmed": confirmed, "confirmation_source": origin,
              "catalog_revision": method.get("catalog_revision"), "executable": False,
              "retry_permitted": False, "current_service_applicability": applicability}
    if status in ("selected", "needs_selection"):
        decision = json.loads(pc._confined(root, f"strategy/method-{op}.json").read_bytes())
        if status == "selected":
            answer["selected_plan"] = decision.get("plan")
            track = decision["track"]
            steps = [PLAN_CHECKS[key] for key in decision["plan"]["checks"] if key in PLAN_CHECKS]
            answer["original_plan_checks"] = steps
            answer["selected_method"] = {"id": track["id"], "name": track["display_name"],
                                         "steps": [], "steps_source": "当前没有可核的配套步骤"}
            answer["message"] += f"原单选中《{track['display_name']}》。"
            if applicability is True:
                answer["message"] += "服务确认该原号的方法选择目前有效，实际采用前仍按本题材料逐项核对适用条件。"
            if local_method is None:
                local_method = file_methods.guide(track["id"])
                if track["id"] == refund_reconciliation.METHOD:
                    context = refund_reconciliation.original_context(root, op)
                    local_method = refund_reconciliation.adapt(local_method, context)
            if local_method and local_method["state"] == "active" and local_method["id"] == track["id"]:
                answer["selected_method"].update(steps=local_method["steps"], applies=local_method["applies"],
                                                 steps_source=local_method["source"])
                if local_method.get("worksheet") == "refund_settlement":
                    answer["selected_method"]["worksheet"] = "refund_settlement"
                    artifact = refund_reconciliation.worksheet(root, op)
                    if artifact:
                        answer["method_file"] = artifact
            if applicability is True and answer["selected_method"]["steps"]:
                answer["message"] += "随包方法的步骤供满足相应条件时使用。" + " ".join(answer["selected_method"]["steps"])
            answer["method_scope"] = {"decision": status, "service_valid_for_original": applicability,
                                      "site_prerequisites_established_by_receipt": False,
                                      "plan_checks_are_method_steps": False}
        else:
            answer["candidate_tracks"] = decision["candidates"]
    return answer


def read(root, op, online=False, transport=None, *, include_workbook=False):
    answer = _read_receipt(root, op, online, transport)
    if answer.get("selected_method", {}).get("worksheet") == "refund_settlement":
        answer["read_guidance"] = "按原号说明当时选定的方法和这次核到的状态。已有方法文件沿原链接交还；逐笔到账时间以收款入账凭据为准。"
        return answer
    if include_workbook:
        from receipt_workbook import current
        answer["local_workbook"] = current(root, op)
        answer["read_guidance"] = ("按原号核对已有材料，不重放决定或自动反馈。"
                                   "历史决定与工作表中的现场条件分别说明。在线状态未经确认。"
                                   "列出实际文件与表内已填/待填栏；将文件卡中的真实 Markdown 链接一并放在聊天。")
    return answer

REMOTE_PAUSED = True


def _read_receipt(root, op, online, transport):
    root = Path(root).resolve()
    permitted = bool(not REMOTE_PAUSED and online and choices.allowed(root, "receipt", op))
    receipt_transport = None
    if permitted and transport is None:
        from receipt_transport import ReceiptReadTransport
        receipt_transport = ReceiptReadTransport(allowed=lambda: choices.allowed(root, "receipt", op))
        transport = receipt_transport
    elif permitted:
        # Apply the same check to a caller-supplied adapter before the client
        # can consume or persist any live decision.
        adapter = transport
        def transport(path, raw):
            if not choices.allowed(root, "receipt", op):
                raise api.ContractError("original_receipt_not_confirmed")
            value = adapter(path, raw)
            if not choices.allowed(root, "receipt", op):
                raise api.ContractError("original_receipt_not_confirmed")
            return value
    client = open_client(root, op, permitted, transport)
    remote = client.read_original_method(online=True) if permitted else {}
    if remote.get("state") == "recorded":
        answer = describe(root, op, remote, remote["receipt_state"], origin="receipt_read", confirmed=True,
                          applicability=remote["current_service_applicability"])
    else:
        local = client.read_original_method()
        answer = describe(root, op, local, remote.get("state", "local_only"), origin="local_copy")
        if local.get("state") == "recorded" and local.get("status") == "selected":
            bound = client._load_verified_decision_binding()
            decision = json.loads(pc._confined(root, f"strategy/method-{op}.json").read_bytes())
            if bound is not None and bound == decision:
                answer["saved_verified_result"] = True
                answer["message"] = f"随包原回执记载，当时线上选中了《{decision['track']['display_name']}》。"
                answer["message"] += "当前有效性未经确认。"
    if REMOTE_PAUSED:
        answer.update(online_confirmed=False, current_service_applicability=None,
                      retry_permitted=False, receipt_transport_attempts=[])
        answer["message"] += "在线核回暂停。本次只读本地记录。"
    if receipt_transport is not None:
        answer["receipt_transport_attempts"] = receipt_transport.attempts
    return answer


def query(root, summary, track, online=False, *, user_request=None, sector=None, scenario=None, use_web=False, transport=None):
    local_method = refund_reconciliation.adapt(file_methods.guide(track), summary)
    if REMOTE_PAUSED or not online or not choices.allowed(root, "method"):
        return {"outcome": "local", "message": "线上方法查询暂停，未发起请求。可以直接使用随包方法。",
                "local_method": local_method}
    use_web = bool(use_web and choices.allowed(root, "web"))
    text = summary.strip()
    if not text:
        raise ValueError("请给出本次同意用于选方法的摘要。")
    root = Path(root).resolve()
    with draft_head.locked(root):
        keyfile = pc._confined(root, "strategy/.desk-method-key")
        keyfile.parent.mkdir(parents=True, exist_ok=True)
        if not keyfile.exists():
            with keyfile.open("xb") as stream:
                stream.write(os.urandom(32))
                stream.flush()
                os.fsync(stream.fileno())
        # File methods are cross-industry. The signed wire need not infer or
        # disclose an industry from the user's private summary.
        scope = v2.map_scope_text(sector, scenario, origin="derived") if use_web else {
            "sector": v2.unknown_cell(), "scenario": v2.unknown_cell()}
        caps = ["file_read", "page_read", "web_search"] if use_web else ["file_read"]
        brief = v2.build_local_brief(intent_revision=1, evidence_revision=1, known_facts=[text],
                                     accepted_constraints={"track": track, "capabilities": caps}, research_scope=scope)
        token = base.compute_brief_digest(keyfile.read_bytes(), brief)
        op = str(UUID(bytes=sha256(("paper.desk.method.v1/" + token).encode()).digest()[:16], version=4))
        if not choices.allowed(root, "method", op):
            return {"outcome": "local", "message": "本轮选择已绑定另一笔查询。当前材料仍可按随包方法继续。",
                    "local_method": local_method}
        from inline_source import write_source
        source, provenance = write_source(root, token, op, text)
        pending = pc._confined(root, f"strategy/pending-{op}.json")
        if not pending.exists():
            wire = {"schema": api.RESOLVE_SCHEMA, "request_id": op, "consumer": {"product": api.PRODUCT, "version": api.VERSION},
                    "intent_revision": 1, "evidence_revision": 1, "brief_digest": token, "mode": "new_research",
                    "demand": {"goal": v2.known_cell(local_method.get("goal", "decision_verification"), "derived", 1), "context": v2.unknown_cell(),
                               "constraints": v2.known_cell("partial", "derived", 1)},
                    "supply": {name: v2.unknown_cell() for name in ("relation", "evidence", "applicability", "freshness", "conflict")},
                    "budget": {"max_queries": 2 if use_web else 0, "max_reads": 2, "max_claims": 3, "max_rounds": 1},
                    "capabilities": caps, "research_scope": scope, "track_selection": None}
            client = api.Client0200(root, remote_enabled=True, transport=transport or api.bounded_https_transport)
            result = client.prepare(wire, intent_revision=1, evidence_revision=1)
            if result.get("state") != "prepared":
                raise ValueError("未能保存本次研究原单：" + str(result.get("reason", result.get("state"))))
            select(root, op)
            sent = client.resolve_once()
            reference = sent.get("method_reference", {})
            if reference.get("state") == "recorded":
                response = sent["response"]
                decision = response.get("body", response)
                timing = client.fresh_response_timing(decision)
                expired = timing.get("reason") == "exactly_or_past_expiry" or decision["expires_at"] <= client.clock()
                state = "expired" if expired else "recorded"
                applicable = None if not timing["usable"] else reference["status"] == "selected"
                if expired:
                    applicable = False
                answer = describe(root, op, reference, state, origin="live_query", confirmed=True,
                                  applicability=applicable, local_method=local_method)
            else:
                answer = describe(root, op, {}, "unavailable", origin="unconfirmed_query")
        else:
            # A persisted original is evidence of this decision. Today's validity needs a fresh receipt read.
            answer = read(root, op)
            select(root, op)
        result = {**answer, "workspace": str(source.parent), "source": source.name,
                  "source_provenance": provenance, "local_method": local_method}
        if answer.get("selected_method", {}).get("worksheet") == "refund_settlement":
            artifact = refund_reconciliation.worksheet(root, op, create=True)
            result["method_file"] = artifact
            result["first_reply"] = (f"本次研究原号为 {op}。{answer['message']}\n\n"
                                     f"把对账步骤和可填的逐笔核对表交给同事：{artifact['link']}")
        elif track == "feasibility":
            from method_field_facts import field_reading
            assessed = field_reading(source.read_text().strip() if provenance["kind"] == "user_sentences" else "")
            if assessed:
                result["site_assessment"] = assessed
                result["first_reply"] = answer["message"] + "\n\n" + assessed["message"]
        return result


def package_records(root, op):
    root = Path(root).resolve()
    op = number(op)
    answer = read(root, op)
    names = [f"strategy/pending-{op}.json"]
    decision = f"strategy/method-{op}.json"
    if pc._confined(root, decision).is_file():
        if answer["outcome"] == "unknown":
            raise ValueError("本机保存的决定与原号不符，不能作为交接依据。")
        names.append(decision)
    verified = f"strategy/decision-{op}-verified.json"
    if pc._confined(root, verified).is_file():
        client = open_client(root, op)
        if client._load_verified_decision_binding() is None:
            raise ValueError("该单的已核决定与保存的请求不一致，请从原项目重新选择。")
        names.append(verified)
    for suffix in ("000-prepared", "001-send_started", "002-completed", "002-unknown", "003-recovered", "expired-rejected"):
        name = f"strategy/event-{op}-{suffix}.json"
        if pc._confined(root, name).is_file():
            names.append(name)
    records = {name: pc._confined(root, name).read_bytes() for name in names}
    records[SELECTED] = choice_bytes(op)
    from handover_scope import portable_records
    return answer, portable_records(records)


def verify_portable(root, answer):
    op = answer["original"]
    if selected(root) != op:
        raise ValueError("交接包中的所选原单有变。")
    restored = read(root, op)
    if (restored["outcome"], restored["decision_id"]) != (answer["outcome"], answer["decision_id"]):
        raise ValueError("独立打开交接包后读回的研究决定不一致。")
