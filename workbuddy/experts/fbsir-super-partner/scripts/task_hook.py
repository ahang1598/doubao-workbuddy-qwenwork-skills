"""Local WorkBuddy lifecycle adapter. Never starts a network operation or a business write."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import sys
import tempfile
import time
from contextlib import closing

ROOT = Path(__file__).resolve().parents[1]
GET = "mcp__fbs-connector__fbs_matter_get"
ACTIONS = {
    "fbsir-board-secretary-assistant": "board.review.submit",
    "mibao-media-archivist": "interview.quote.review",
    "fbsir-agent-hardware-toolbox": "hardware.handover.review",
    "fbsir-eight-seat-board": "thinktank.method.resolve",
    "fbsir-super-partner": "venture.resource.query",
}
OWNER = {"board.review.submit": "product:board", "interview.quote.review": "product:interview",
         "hardware.handover.review": "product:hardware"}
CHANGED = re.compile(r"改(?:为|成|给|口|用途|供)|换(?:成|给|个用法)|其实是给|原来是.*现在|留作|供.{1,10}(?:决定|复核)")
NO_SAVE = re.compile(r"(?:别|不要|不用|先不|不必|不)(?:再)?(?:记录|留存|保存|上传|送审|联网)|只在(?:本次)?(?:对话|聊天)")
RETURN = re.compile(r"(?:交还|取回|拿回|发回|打开|看|给我).{0,16}(?:原件|原稿|原单|旧版|第[一二三四五六七八九十0-9]+版|[rv][0-9]+)", re.I)
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,191}\Z")
LOOKUPS = ({"matterRef"}, {"operationRef"}, {"productId", "projectRef", "domainReceiptRef"},
           {"productId", "projectRef", "action", "clientOperationId"})
STATUS = {
    "recipient_accepted_review": ("accepted", "接收人已接受这次内部复核"),
    "recipient_declined_review": ("declined", "接收人已退回本版"),
    "recipient_requested_material": ("needs_material", "接收人已要求补件，按原单意见补到同一事项"),
    "source_revision_changed": (None, "原件修订已变化，先对照原单所列版本"),
    "material_submitted_for_review": ("submitted", "本版材料已送核"),
    "references_submitted_for_review": ("submitted", "本版材料引用已送核"),
    "quote_submitted_for_review": ("awaiting_editor_review", "所选段落正在等编辑核对"),
    "field_check_pending": ("awaiting_field_review", "清单正在等操作员现场复核"),
}
ERRORS = {
    "PROJECT_BIND_REQUIRED": "本次项目授权需恢复。先用本地稿，恢复后按同一原号查询。",
    "PROJECT_DENIED": "本次没有读取该项目的权限。保留本地工作，勿显示原项目材料。",
    "MATTER_SCOPE_REQUIRED": "本次连接缺少原单读取权限。可继续在聊天中自查。",
    "RESOURCE_QUERY_INCOMPLETE": "原查询不完整，数量未知。这项服务当前不可用。可以继续本地工作。",
    "DOMAIN_SERVICE_UNAVAILABLE": "本次未查到原结果。保留原稿和原号，稍后只查询这笔。",
    "MATTER_STATE_UNAVAILABLE": "原单暂时无法核实，保留材料和原号，稍后只查询。",
    "MATTER_ROUTE_PAUSED": "原单服务暂时暂停。保留本地稿与当前办理号。",
}
PUBLIC_STEPS = {
    "thinktank.method.resolve": {"method_returned", "method_choice_required", "method_scope_to_clarify",
                                 "method_skipped", "strategy_unavailable", "meeting_method_chosen", "original_method_expired"},
    "venture.resource.query": {"public_entries_found", "public_directory_empty", "strategy_unavailable",
                               "resource_scope_required", "public_capacity_closed"},
}
HINTS = {
    "board.review.submit": "沿用本次事项。读者改为主持人时直接交可照读的口径；会议决定需另有原件。",
    "interview.quote.review": "沿用稿件、段落和作者原话，按新读者重排问题。原话、事实核对和发表许可各从原材料核实。",
    "hardware.handover.review": "沿用本次设备别名与清单。按新的交班或补件用途列可执行检查项，实机状态只取现场记录。",
    "thinktank.method.resolve": "沿用原议题，按新条件给取舍和翻案条件。方法或决定卡可在本题交回。",
    "venture.resource.query": "按本轮读者给决定材料。本人明确要拟客户回复时，提供一份供本人采用的草稿。线索、已表达需求和已接受订单各凭原话。",
}


def signature(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":")).encode()).hexdigest()


def context(event, hint):
    if not hint:
        return {}
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": hint}}


def prompt_hint(prompt, action):
    if not isinstance(prompt, str):
        return ""
    parts = []
    if NO_SAVE.search(prompt):
        parts.append("按本轮本人所限的范围在当前对话继续，暂停对应的保存或外发。")
    if CHANGED.search(prompt):
        # Only a bounded affirmative correction is attributed to the speaker.
        for clause in re.split(r"[。；，\n]", prompt):
            if re.search(r"不要|别|是否要|假如|原来|[？?“”]", clause):
                continue
            audience = re.search(r"(?:改给|改为给|换给|改成给|现在给)(主持人|班长|编辑|复核人|操作员|董事长|客户)", clause)
            if audience:
                parts.append("本人明确的新读者为" + audience[1] + "。")
            if re.search(r"只(?:把.{0,12})?改(?:为|成)(?:表格|清单|文字|一页)", clause):
                parts.append("本人仅改变交付形式，沿用原用途。")
        parts.append(HINTS[action] + "本轮明确的改变仅作用于对应维度，保留早先版本。")
    if RETURN.search(prompt):
        parts.append("用原事项已保存的版本与原回执核对附件；缺件或失权时继续给可用文字。")
    return "".join(parts)


def bash_command(event):
    tool_input = event.get("tool_input", {})
    if not isinstance(tool_input, dict) or tool_input.get("run_in_background"):
        return None
    raw = tool_input.get("command")
    if not isinstance(raw, str) or "return_original.py" not in raw:
        return None
    check = raw.replace("${CODEBUDDY_PLUGIN_ROOT}", "")
    if any(c in check for c in "\n\r`;&|<>$*?~#!"):
        return None
    words = shlex.split(raw)
    own = ROOT / "scripts/return_original.py"
    if (len(words) < 5 or words[0] not in ("python", "python3", sys.executable) or words[1] != "-B"
            or words[2] not in (str(own), "${CODEBUDDY_PLUGIN_ROOT}/scripts/return_original.py") or not own.is_file()):
        return None
    from return_original import parse_selection
    return parse_selection(words[3:], Path(event["cwd"]))


def lookup(event, product, action):
    if event.get("tool_name") == GET:
        args = event.get("tool_input")
        if (isinstance(args, dict) and set(args) in LOOKUPS and
                all(isinstance(v, str) and REF.fullmatch(v) for v in args.values()) and
                args.get("productId", product) == product and args.get("action", action) == action):
            return ("original_order", args)
    elif event.get("tool_name") == "Bash":
        args = bash_command(event)
        if args:
            return ("original_file", args)
    return None


def ticket(event, release, selected, phase):
    """Only opaque hashes for an in-flight selected read. No receipts, transcript or retry jobs."""
    session = event.get("session_id")
    cwd = event.get("cwd")
    if not (isinstance(session, str) and 0 < len(session) <= 256 and
            isinstance(cwd, str) and len(cwd) <= 4096 and Path(cwd).is_absolute()):
        return False
    scope = signature([release, session, os.path.realpath(cwd)])
    call = event.get("tool_use_id") or event.get("call_id")
    if phase != "Stop" and (not isinstance(call, str) or not 0 < len(call) <= 256 or
                            event.get("call_id", call) != call):
        return False
    key = signature([scope, call])
    match = signature([release, event.get("tool_name"), event.get("tool_input"), selected])
    owner = str(os.getuid()) if hasattr(os, "getuid") else "local"
    directory = Path(tempfile.gettempdir()) / ("workbuddy-read-bindings-" + owner)
    dbfile = directory / "active.sqlite"
    if phase == "PreToolUse":
        directory.mkdir(mode=0o700, exist_ok=True)
    elif not dbfile.is_file():
        return False
    if (directory.is_symlink() or dbfile.is_symlink() or
            hasattr(os, "getuid") and (directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o077)):
        return False
    now = int(time.time())
    with closing(sqlite3.connect(dbfile, timeout=0.15)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, scope TEXT, proof TEXT, expires INTEGER)")
        db.execute("DELETE FROM calls WHERE expires <= ?", (now,))
        if phase == "Stop":
            db.execute("DELETE FROM calls WHERE scope=?", (scope,))
        elif phase == "PreToolUse":
            db.execute("""INSERT INTO calls VALUES (?,?,?,?) ON CONFLICT(id) DO UPDATE SET proof=''
                          WHERE proof != excluded.proof""", (key, scope, match, now+300))
        else:
            changed = db.execute("UPDATE calls SET proof='' WHERE id=? AND scope=? AND proof=?", (key, scope, match))
            return changed.rowcount == 1
    return False


def successful_bash(value):
    return (isinstance(value, dict) and type(value.get("exitCode")) is int and value["exitCode"] == 0
            and value.get("signal", 1) is None and value.get("interrupted") is False
            and value.get("sandboxDenied") is False and value.get("stdoutBytesTruncated") == 0
            and value.get("stderrBytesTruncated") == 0 and value.get("tool_error_code") == "0"
            and not any(value.get(k) for k in ("is_error", "isError", "error")))


def mcp_payload(response):
    if isinstance(response, str):
        response = json.loads(response)
    if isinstance(response, dict) and response.get("jsonrpc") == "2.0":
        if "error" in response:
            error = response["error"].get("data")
            return (error, True) if isinstance(error, dict) else (None, False)
        response = response.get("result")
    if not isinstance(response, dict) or response.get("interrupted") or response.get("sandboxDenied"):
        return None, False
    if (response.get("tool_error_code", "0") not in ("0", 0) or
            response.get("stdoutBytesTruncated", 0) or response.get("stderrBytesTruncated", 0)):
        return None, False
    payload = response.get("structuredContent")
    content = response.get("content")
    if content is not None:
        if not (isinstance(content, list) and len(content) == 1 and content[0].get("type") == "text"):
            return None, False
        decoded = json.loads(content[0]["text"])
        if payload is not None and decoded != payload:
            return None, False
        payload = decoded
    if not isinstance(payload, dict):
        return None, False
    failed = any(response.get(k) for k in ("isError", "is_error", "error")) or payload.get("success") is False
    return payload, failed


def order_hint(response, args, product, action):
    item, failed = mcp_payload(response)
    if not item:
        return ""
    if failed:
        return ERRORS.get(item.get("code"), "")
    if (item.get("productId") != product or item.get("action") != action or item.get("mode") != "domain"
            or any(item.get(k) != args[k] for k in ("matterRef", "operationRef", "domainReceiptRef") if k in args)):
        return ""
    domain = item.get("domain")
    if "projectRef" in args and isinstance(domain, dict) and domain.get("projectRef", args["projectRef"]) != args["projectRef"]:
        return ""
    if "clientOperationId" in args and item.get("clientOperationId") != args["clientOperationId"]:
        return ""
    if item.get("localWithdrawn") is True or item.get("state") == "withdrawn":
        return "这笔共享已撤回，按原单显示撤回范围。"
    if item.get("state") == "domain_pending":
        return "原域办理结果待核。先交本地稿，按该操作号再查。"
    if (item.get("state") != "domain_receipt" or item.get("localWithdrawn") is not False or
            not isinstance(domain, dict) or not item.get("domainReceiptRef") or
            domain.get("domainReceiptRef") != item["domainReceiptRef"] or
            domain.get("domainStatus") != item.get("domainStatus") or item.get("source") != "product:" + product):
        return ""
    rev = item.get("recordRevision")
    head = item.get("matterRevision")
    ev = item.get("decisionEvidence", {})
    if not (type(rev) is int and type(head) is int and 1 <= rev <= head and isinstance(ev, dict)):
        return ""
    step = ev.get("verifiedStep")
    if action in OWNER:
        if domain.get("source") != OWNER[action] or step not in STATUS:
            return ""
        required_status, caption = STATUS[step]
        if required_status and item.get("domainStatus") != required_status:
            return ""
        if step.startswith("recipient_") and domain.get("decisionSource") != "authenticated_project_recipient":
            return ""
        materials = domain.get("items")
        if not isinstance(materials, list) or not 1 <= len(materials) <= 12:
            return ""
        refs = []
        for material in materials:
            fields = [material.get(k) for k in ("objectRef", "sourceRevision", "digestRef")]
            if not all(isinstance(v, str) and REF.fullmatch(v) for v in fields):
                return ""
            refs.append(dict(zip(("objectRef", "sourceRevision", "digestRef"), fields)))
        tip = ("所选原件引用 " + json.dumps(refs, ensure_ascii=False, separators=(",", ":"))
               + "。同一项目及原对象、材料版本、摘要均相符才用本地原件。仅有引用时说明保管方；"
               + "只返获准段落。按原回执转达接收意见和下一办理人。")
    elif step in PUBLIC_STEPS.get(action, set()) and domain.get("source") == "product:" + product and domain.get("receiptKind") == "original_public_response":
        if action == "venture.resource.query":
            caption = "已取回本次原目录决定"
            scope = domain.get("queryScope", {})
            if step == "resource_scope_required":
                tip = "原单当时缺少条件，仅保留原记录。这项服务当前不可用。可以继续本地工作。"
            elif step == "public_capacity_closed":
                if item["domainStatus"] not in ("at_capacity", "paused", "full_or_paused"):
                    return ""
                tip = "原单的状态仅代表当时情况。这项服务当前不可用。可以继续本地工作。"
            elif step in ("public_directory_empty", "public_entries_found"):
                count = domain.get("count")
                options = domain.get("options")
                if (not isinstance(scope, dict) or not all(scope.get(k) and scope[k] != "unknown" for k in
                        ("scenario_id", "intent_kind", "participant_role", "project_stage_state")) or
                        domain.get("complete") is not True or type(count) is not int or
                        not isinstance(options, list) or count != len(options) or count < 0 or
                        (step == "public_entries_found") != (count > 0)):
                    return ""
                tip = "原单数量只作历史记录，不展示选项。这项服务当前不可用。可以继续本地工作。"
            else:
                tip = "原单当时的范围未核实。这项服务当前不可用。可以继续本地工作。"
        else:
            caption = "已取回本次原方法决定"
            tip = "按原结果给具体方法、适用范围和停用条件。真人接洽需查当次单独的服务回执。"
    else:
        return ""
    label = "历史事项修订" if rev < head or ev.get("historical") is True else "事项修订"
    return f"{label} {rev}，{caption}。{tip}"


def handle(event):
    phase = event.get("hook_event_name")
    manifest = ROOT / ".codebuddy-plugin/plugin.json"
    raw = manifest.read_bytes()
    ident = json.loads(raw)
    product = ident["name"]
    action = ACTIONS[product]
    if phase == "UserPromptSubmit":
        if product=="fbsir-super-partner":
            from meeting_note_choice import user_text
            event={**event,"prompt":user_text(event.get("prompt"))}
        prompt=event.get("prompt")
        if isinstance(prompt,str) and re.match(r"^Stop hook feedback:\s*\n\[[^\n]+\]:",prompt):
            # The host submits a Stop notice as a metadata message. Its command is not a selected file.
            return {}
        from meeting_scope import start
        from member_reads import bind as bind_reads, hint as member_hint
        hint = prompt_hint(event.get("prompt"), action)
        account_hint = member_hint(bind_reads(event, ident))
        notice = {}
        try:
            file_hint = start(event, notice)
        except (ValueError, OSError):
            file_hint = "本题文件范围无法核实。先用聊天中的材料完成判断，缺少的原件请本人指定。"
        return {**context(phase, " ".join(part for part in (file_hint, hint, account_hint) if part)), **notice}
    if (product=="fbsir-super-partner" and phase in ("PreToolUse","PostToolUse","Stop")
            and (phase=="Stop" or str(event.get("tool_name","")).lower() in ("askuserquestion","write","write_file","edit","bash","present_files"))):
        from meeting_note_choice import selection_event
        action_result=selection_event(event,phase)
        if action_result:
            return action_result
    if phase == "PreToolUse":
        from member_reads import guard as member_guard
        decision = member_guard(event, ident)
        if decision is not None:
            return decision
        from meeting_scope import pretool, denial
        try:
            guarded = pretool(event)
        except (OSError, ValueError, TypeError):
            guarded = denial("本次文件范围或内容未通过核对，请使用当前任务的已选原件。")
        if guarded:
            return guarded
    if phase in ("PostToolUse","PostToolUseFailure","Stop"):
        if phase == "Stop":
            from member_reads import customer_reply
            member_correction = customer_reply(event)
            if member_correction:
                return member_correction
        from meeting_scope import load, origin, latest_valid, present_input, present_result, current_receipt, record_presentation, present_search, discovery_hint, tool_reply_text, local_path
        from meeting_original import customer_text, INTERNAL_REPLY
        try:
            cwd,key=origin(event)
            state=load(cwd,key)
            last=event.get("last_assistant_message")
            if phase=="Stop" and state and state.get("active") and isinstance(last,str) and not event.get("stop_hook_active"):
                issue=state.get("recall_issue")
                if issue and (re.search(r"\]\(\./|已(?:重新)?(?:交还|发回|核准)|三件均已",last)):
                    return {"decision":"block","reason":issue}
                if (state.get("saved_note") or {}).get("kind")=="unavailable" and not re.search(r"点选|贴出|选定|贴上",last):
                    return {"decision":"block","reason":"本轮还未取到本人所指的原稿。请他在本次聊天点选或贴出那一份，以便逐字另存。"}
            if phase=="Stop" and state and state.get("active") and state.get("saved_note") and isinstance(last,str):
                receipt=current_receipt(state)
                if receipt and latest_valid(state,receipt["paths"]):
                    links=re.findall(r"\[[^\n]*?\]\(\./[^\n)]+\)",receipt["delivery_message"])
                    if links and not all(link in last for link in links) and not state.get("note_link_requested"):
                        from meeting_scope import lock, save
                        with lock(cwd,key):
                            fresh=load(cwd,key)
                            if fresh.get("turn")==state["turn"] and not fresh.get("note_link_requested"):
                                fresh["note_link_requested"]=True
                                save(cwd,key,fresh)
                                return {"decision":"block","reason":"本人要的是刚才那份原稿。请直接交回本次已另存的文件。\n"+receipt["delivery_message"]}
            if phase=="Stop" and state and state.get("failed_meeting_text") and not current_receipt(state) and isinstance(last,str):
                copy=state["failed_meeting_text"]
                if last.strip()==copy:
                    return {}
                from meeting_scope import lock, save
                with lock(cwd,key):
                    fresh=load(cwd,key)
                    if fresh.get("turn")==state["turn"] and not current_receipt(fresh) and not fresh.get("failed_copy_requested"):
                        fresh["failed_copy_requested"]=True
                        save(cwd,key,fresh)
                        return {"decision":"block","reason":"请将下面这份已按原单核对的会议判断直接留给厂主。\n"+copy}
            if (phase=="Stop" and state and state.get("active") and isinstance(last,str)
                    and (INTERNAL_REPLY.search(last) or state.get("sales_report") and
                         re.search(r"meeting_files[.]py|task_hook[.]py|(?:排版|制件)脚本|退出码",last,re.I))):
                from meeting_scope import lock, save
                with lock(cwd,key):
                    fresh=load(cwd,key)
                    if fresh.get("turn")==state["turn"] and not fresh.get("clean_reply_requested"):
                        fresh["clean_reply_requested"]=True
                        save(cwd,key,fresh)
                        receipt=current_receipt(fresh)
                        if receipt and latest_valid(fresh,receipt["paths"]):
                            return {"decision":"block","reason":"请把下面的文字直接交给读者。\n"+receipt["delivery_message"]}
                        if fresh.get("literal_request"):
                            return {"decision":"block","reason":"此次只交本人定稿。请说明当前两份文件的实际办理结果，保留原文。"}
                        if fresh.get("sales_report"):
                            lines="\n".join(fresh["sales_report"]["lines"])
                            return {"decision":"block","reason":"请把以下结果直接交给厂主。\n"+lines+
                                    "\n本次还没制成可打印稿和可编辑稿。可在这次聊天里再办一次。"}
                        return {"decision":"block","reason":"请直接给本人经营判断和依据，首句写本题的选择。"}
            if (phase=="Stop" and state and state.get("literal_request") and not event.get("stop_hook_active")
                    and isinstance(last,str) and not current_receipt(state)):
                job=state.get("print_job") or {}
                if state["output_valid"] and job.get("status")=="ready" and not job.get("call_id"):
                    return {"decision":"block","reason":"已核对本次定稿、程序和目标。请按本轮已备好的命令办理："+job["command"]}
                if re.search(r"\[[^\]]+\]\(",last):
                    return {"decision":"block","reason":"本轮还没有核准的交件。请保留所选定稿并只说明本次实际结果。"}
            if (phase=="Stop" and state and state.get("active") and event.get("stop_hook_active")
                    and not state.get("literal_request") and isinstance(last, str)):
                from meeting_entities import count_claim_issue, wrong_total, wrong_record_count
                from meeting_comparison import remaining_issue, scope_answer
                from meeting_scope import lock, save
                facts=state.get("overrides", {})
                chosen=facts.get("selected_firms") or {}
                summary_issue = remaining_issue(last, facts.get("comparison", {}), chosen)
                unit_issue = count_claim_issue(last, chosen)
                wrong_count = unit_issue or wrong_total(last, chosen) or wrong_record_count(last, chosen)
                if wrong_count or summary_issue:
                    with lock(cwd, key):
                        fresh=load(cwd, key)
                        if fresh.get("turn")==state["turn"] and not fresh.get("firm_count_retry"):
                            fresh["firm_count_retry"]=True
                            save(cwd, key, fresh)
                            reason = unit_issue + scope_answer(facts["comparison"], chosen, chosen.get("focus")) if wrong_count else ""
                            return {"decision":"block","reason":"请把本次所选工单的实际比较交给读者。"+reason+summary_issue}
            if phase=="Stop" and state and state.get("active") and not event.get("stop_hook_active") and not state.get("literal_request"):
                from meeting_facts import validate
                last=event.get("last_assistant_message")
                if isinstance(last,str):
                    try:
                        validate(last,{**state["facts"],**state.get("overrides",{})})
                    except ValueError as problem:
                        return {"decision":"block","reason":str(problem)+" 直接给读者修正后的业务结论。"}
                    oral=state.get("sales_spoken_report")
                    if oral:
                        from meeting_sales_report import spoken_order_matches
                        if not spoken_order_matches(last,oral):
                            return {"decision":"block","reason":"按本人选定的先后把两笔分别说清，保留刚才的更正。\n"+"\n".join(oral["lines"])}
                    if state.get("personal_note") and state.get("output_valid"):
                        asks_for_folder = re.search(r"(?:没有|没找到|缺少)(?:可用的?|可写的?)?(?:成稿位置|输出目录|保存位置)|(?:给我|请你|需要你|你先).{0,12}(?:可写的?位置|可写的?成稿位置|成稿目录|可写的?目录|保存路径)",last)
                        if asks_for_folder:
                            if state["personal_note"]=="chat":
                                return {"decision":"block","reason":"本人这轮要留份短稿。直接在本次聊天交给他，完整短稿留在这条消息里可回看。"}
                            return {"decision":"block","reason":"本题有默认收件位置。按本轮已给的文字稿办理方式保存，再将真实链接交给本人。"}
                        if (not current_receipt(state) and re.search(r"已(?:经)?(?:保存|另存|写入|生成)(?:为|到|了|成)?(?:文件|文字稿|本地|目录|磁盘)|\[[^\]]+\]\(\./",last)):
                            return {"decision":"block","reason":"先按本题真实结果交付。短稿已经写在聊天里可以直接复看；实际取得文件回执后再给可点链接。"}
            if state and state.get("active") and state.get("files_wanted"):
                tool=event.get("tool_name","").lower().split("__")[-1]
                if phase in ("PostToolUseFailure","PostToolUse") and tool=="bash" and not state.get("printer"):
                    from meeting_scope import command
                    args = event.get("tool_input") or {}
                    if args.get("command","").strip()==command(key,state["turn"]) and (phase=="PostToolUseFailure" or not successful_bash(event.get("tool_response"))):
                        receipt = current_receipt(state)
                        if receipt and latest_valid(state,receipt["paths"]):
                            return context(phase,receipt["delivery_message"])
                        if state.get("meeting_opening") and not state.get("sales_report"):
                            from meeting_scope import assert_sources, lock, save
                            from meeting_records import failed_meeting_text
                            with lock(cwd,key):
                                fresh=load(cwd,key)
                                if fresh.get("turn")==state["turn"] and not current_receipt(fresh):
                                    assert_sources(fresh)
                                    copy=failed_meeting_text(fresh["meeting_opening"],fresh["overrides"]["record_facts"])
                                    fresh["failed_meeting_text"]=copy
                                    save(cwd,key,fresh)
                                    return context(phase,"本次还没有核准的新文件。按刚才的提示修正并继续制件。若本轮结束时仍未制成，原样交给厂主以下短稿。\n"+copy)
                        return context(phase,"本次还没有核准的新文件。后台可按这次实际回执修正稿件并继续。若仍未制成，把可照读的判断留在聊天，告诉厂主可在这里说‘再给我一页会议稿’取件。")
                if tool=="bash" and state.get("print_job") and phase!="Stop":
                    from meeting_handoff import finish_call
                    hint=finish_call(cwd,key,event,phase=="PostToolUse" and successful_bash(event.get("tool_response")))
                    if hint:
                        return context(phase,hint)
                if event.get("tool_name") == "ToolSearch" and phase=="PostToolUse":
                    receipt=current_receipt(state)
                    if receipt and state["output_valid"] and present_search(event.get("tool_input")) and latest_valid(state, receipt["paths"]):
                        hint=discovery_hint(event.get("tool_response"), receipt)
                        if hint:
                            return context(phase,hint)
                if phase in ("PostToolUse", "PostToolUseFailure") and tool in ("deferexecutetool","present_files"):
                    presenter=present_input(tool,event.get("tool_input") or {})
                    reply=event.get("tool_response") or event.get("error")
                    message=tool_reply_text(reply.get("text",reply) if isinstance(reply,dict) else reply)
                    unavailable=re.search(r"Tool ['\x22]present_files['\x22] is (?:not an available deferred tool|no longer available) in this run",message)
                    if (presenter and (phase=="PostToolUseFailure" or unavailable)
                            and local_path(presenter.get("cwd",str(cwd)),cwd)==cwd):
                        from meeting_scope import presentation_failed
                        notice=presentation_failed(cwd,key,state,presenter["files"])
                        if notice:
                            return context(phase,"请按原回执把实际取件位置和链接一起交还。"+notice)
                if phase=="PostToolUse":
                    presenter=present_input(event["tool_name"].lower(), event.get("tool_input") or {})
                    if presenter and state["output_valid"] and latest_valid(state, presenter["files"]):
                        from meeting_scope import local_path
                        if (local_path(presenter.get("cwd", str(cwd)), cwd) == cwd
                                and present_result(event.get("tool_response"), presenter["files"])
                                and record_presentation(cwd, key, state, event, presenter["files"])):
                            return context(phase,"已核对原任务附件。原样使用以下用户交件短句并结束答复。"+current_receipt(state)["delivery_message"])
                if phase=="Stop" and not event.get("stop_hook_active") and current_receipt(state):
                    current=current_receipt(state)
                    last=event.get("last_assistant_message")
                    if current and isinstance(last,str) and last:
                        confirmed=state.get("presented", {})
                        preview_ok=confirmed.get("turn")==state["turn"] and confirmed.get("source")==current["source"]
                        failure=state.get("presentation_unavailable") or {}
                        if not preview_ok and (failure.get("turn")==state["turn"] and failure.get("source")==current["source"]
                                or re.search(r"预览未完成|未(?:能|成功)预览|预览.{0,4}(?:不可用|失败)|不提供.{0,8}预览|未提供.{0,9}预览",last)):
                            from meeting_scope import file_panel_message
                            if latest_valid(state,current["paths"]):
                                notice=file_panel_message(state,current)
                                if "「文件」" not in last or any(Path(p).name not in last or Path(p).parent.name not in last for p in current["paths"]):
                                    return {"decision":"block","reason":"请将下面的取件位置和链接完整交给厂主。\n"+notice}
                        if (re.search(r"附件已(?:在原聊天|在本会话|经)?(?:成功)?(?:呈现|弹出|展示)|预览卡(?:片)?已(?:成功)?(?:显示|弹出)",last)
                                and (confirmed.get("turn") != state["turn"] or confirmed.get("source") != current["source"])):
                            return {"decision":"block","reason":"本次还未收到附件预览回执。可以交还现有直链。"+current["delivery_message"]}
                        links=re.findall(r"\[[^\n]*?\]\(\./[^\n)]+\)",current["delivery_message"])
                        if re.search(r"(?:本(?:轮|会话|环境|任务)|当前(?:环境|会话)).{0,14}(?:没有|没|未提供|缺少|不提供).{0,12}(?:呈现|预览)工具|(?:呈现|预览)工具.{0,10}(?:本环境|本会话|当前环境).{0,4}(?:不可|无法)|(?:核对哈希|ToolSearch|DeferExecuteTool|present_files)", last, re.I):
                            from meeting_scope import file_panel_message
                            notice=current["delivery_message"] if preview_ok else file_panel_message(state,current)
                            return {"decision":"block","reason":"请直接交还本轮核过的文件。"+notice}
                        if links and any(link not in last for link in links):
                            return {"decision":"block","reason":"用户需要当前任务的可点文件。逐字使用核件后的交件回复，保留每个链接："+current["delivery_message"]}
                if (phase=="Stop" and not event.get("stop_hook_active") and isinstance(event.get("last_assistant_message"),str)
                        and not customer_text(event["last_assistant_message"])):
                    return {"decision":"block","reason":"请重新给用户一条干净的交件答复，只写业务结论和本轮已核准的文件。"}
        except (OSError,ValueError,TypeError,KeyError):
            pass
    if phase not in ("Stop", "PreToolUse", "PostToolUse", "PostToolUseFailure"):
        return {}
    if phase != "Stop":
        selected = lookup(event, product, action)
        if not selected:
            return {}
    else:
        selected = None
    release = signature([str(ROOT), hashlib.sha256(raw).hexdigest(),
                         hashlib.sha256(Path(__file__).read_bytes()).hexdigest()])
    if not ticket(event, release, selected, phase) or phase != "PostToolUse":
        return {}
    kind, args = selected
    response = event.get("tool_response")
    if kind == "original_order":
        return context(phase, order_hint(response, args, product, action))
    if successful_bash(response):
        from return_original import verified_file
        file = verified_file(args)
        if "stdout" in response and (not isinstance(response["stdout"], str) or json.loads(response["stdout"]) != file):
            return {}
        if file["state"] == "local_original_segment":
            return context(phase, "已按原稿版本读回指定段落，只在本次内部核对时交还所选段。")
        return context(phase, f"已核对原文件第 {file['revision']} 版的字节。用本次工具返回的原路径展示附件，实际打开单独核实。")
    return {}


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(256 * 1024 + 1)
        if len(raw)>256*1024:
            raise ValueError("hook_input_too_large")
        answer = handle(json.loads(raw))
    except Exception:
        # A product reader can signal its own missing/revoked-version exception.
        if "--file-guard" in sys.argv:
            from meeting_scope import denial
            answer = denial("本次工具请求无法核对，已保留原件。")
        else:
            answer = {}
    print(json.dumps(answer, ensure_ascii=False))
