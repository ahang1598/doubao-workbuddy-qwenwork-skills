"""Resolve a user's choice between actual published messages in the same private-draft turn."""
import json
import re

from meeting_original import customer_text, file_record, own_session, transcript_path
from meeting_scope import checked_file, digest

PART = re.compile(r"(?:仅|只)(?:做|改|换|写|修正|替换|交还).{0,12}(?:段|节|句|部分)|(?:替换|改写|重写|更正|修正|改正|补充).{0,12}(?:第[一二三四五六七八九十\d]+[节段条]|末段|结尾|这一段)|(?:其余|其他)各?[节段].{0,15}(?:沿用|照旧|不变|照原稿)")
FULL = re.compile(r"原(?:来(?:的)?)?(?:完整(?:的)?(?:首稿|短稿|稿|全文)|首稿|底稿)|第一(?:份|版|轮那份)|最初(?:的)?(?:全文|稿|版本)|原(?:来(?:的)?)?(?:那份)?全文")
SAVE = re.compile(r"另存|存成|保存|存下|留存|带回")
COMPOSE = re.compile(r"合并|拼成|其余.{0,13}(?:照|沿用).{0,30}(?:换成|替换)|把.{0,10}(?:换成|合到)")
SECTION = re.compile(r"(?:只|单独)(?:要|存|保存|选|留).{0,10}(?:修订|修正|改后|更正|那节|那段)|(?:修正|更正|修改|修订)(?:稿|文字|原文|那条|那段)")
ASK = "要另存哪一条原稿？"
REVISED = re.compile(r"修正(?:后|稿|版)|修订(?:后|稿|版)|更正(?:后|稿|版)|修改(?:后|稿|版)")
FIRST_EDITION = re.compile(r"原始稿|最初(?:的)?(?:一)?(?:版|稿)|第[一1](?:版|份|条)")
LATEST_EDITION = re.compile(r"(?:最近|最新|最后|末)(?:的)?(?:一)?(?:版|份|条|稿)")
PART_CHOSEN = re.compile(r"只(?:要|留|存)|单独|那(?:一)?(?:段|节)|修正(?:段落|文字)")

def user_text(text):
    if not isinstance(text,str):
        return ""
    stripped=text.strip()
    if stripped.startswith(("<system-reminder", "<user_query>")) and stripped.endswith("</user_query>") and "<user_query>" in stripped:
        return stripped.rsplit("<user_query>",1)[1][:-len("</user_query>")].strip()
    return stripped

def public_text(item, kind):
    parts=item.get("content")
    if not isinstance(parts,list):
        return ""
    blocks=[b.get("text") for b in parts if isinstance(b,dict) and b.get("type")==kind and isinstance(b.get("text"),str)]
    if kind=="output_text":
        return blocks[0] if len(parts)==len(blocks)==1 else ""
    return user_text(blocks[-1]) if blocks else ""

def records(cwd,event):
    path=transcript_path(cwd,event)
    if not path:
        return
    sid=event.get("session_id")
    for line in checked_file(path,16*1024*1024).splitlines():
        try:
            item=json.loads(line)
        except ValueError:
            continue
        if isinstance(item,dict) and own_session(item,cwd,sid):
            yield item

def prior_note_question(cwd,event,request):
    from meeting_scope import personal_note_mode, selected_paths
    previous=""
    current=""
    for item in records(cwd,event):
        meta=item.get("providerData") or {}
        if (item.get("type")!="message" or item.get("role")!="user"
                or meta.get("isMeta") or not meta.get("startsNewUserRequest")):
            continue
        previous,current=current,public_text(item,"input_text")
    spoken=previous
    for filename in selected_paths(previous):
        spoken=spoken.replace(filename,"")
    return previous if current==request and personal_note_mode(spoken,False)=="chat" else ""



def completed_versions(cwd,event,source,request):
    """Scope to the matching last real question before this request. Only committed public replies count."""
    sid=event.get("session_id")
    source=user_text(source); request=user_text(request)
    active=False
    messages={}
    reviewed=set()
    versions=[]
    original_request=""
    conversation_request=None
    for item in records(cwd,event):
        typ=item.get("type"); meta=item.get("providerData") or {}
        if typ=="message" and item.get("role")=="user":
            query=public_text(item,"input_text")
            if meta.get("isMeta") and not meta.get("startsNewUserRequest"):
                if (active and (not conversation_request or meta.get("conversationRequestId")==conversation_request)
                        and query.startswith("Stop hook feedback:") and item.get("parentId") in messages):
                    reviewed.add(item["parentId"])
                continue
            if query==request and request!=source:
                continue
            active=bool(source and query and (source==query or len(source)==512 and query.startswith(source)))
            messages={};reviewed=set();versions=[]
            conversation_request=meta.get("conversationRequestId") if active else None
            original_request=(conversation_request or item.get("id")) if active else ""
        if not active:
            continue
        if conversation_request:
            if typ=="message" and meta.get("conversationRequestId")!=conversation_request:
                continue
            if typ=="acp-terminal-state" and any(v and v!=conversation_request for v in (item.get("requestId"),item.get("rootRequestId"))):
                continue
        if (typ=="message" and item.get("role")=="assistant" and item.get("sessionId")==sid
                and item.get("status","completed")=="completed" and isinstance(item.get("id"),str)):
            content=public_text(item,"output_text")
            if content and customer_text(content) and len(content.encode("utf-8"))<=128*1024:
                messages[item["id"]]=content
        if typ=="acp-terminal-state" and item.get("stopReason")=="end_turn" and item.get("parentId") in messages:
            finish=item["parentId"]
            for mid,text in messages.items():
                if mid!=finish and mid not in reviewed:
                    continue
                title=next((s.strip().strip("#* ").strip() for s in text.splitlines() if s.strip()),"")
                ending=re.sub(r"[（(][^()（）\n]{1,120}[）)]","",text[-400:])
                partial=bool(PART.search(title) or re.search(r"(?:其余|其他)各?[节段].{0,14}不变.{0,15}(?:上一版|原稿)",ending))
                value=file_record("自用短稿.md",text.encode(),"same_chat")
                if any(row["sha256"]==value["sha256"] for row in versions):
                    continue
                versions.append({**value,"text":text,"messageId":mid,"requestId":original_request,"title":title[:48],"partial":partial})
            active=False
    return versions

def plain_option(v):
    return "第"+str(v["number"])+"条 · "+v["title"][:28]

def choice_state(versions,source,request):
    return {"kind":"choose_chat","sourceQuestion":source,"saveQuestion":request,
            "options":[{"number":n,**{k:v[k] for k in ("messageId","requestId","sha256","title","partial")}}
                       for n,v in enumerate(versions,1)]}

def choose_note(cwd,event,source,request):
    versions=completed_versions(cwd,event,source,request)
    if not versions:
        return None
    if len(versions)==1:
        return versions[0]
    # A complete revised draft is the current original. A paragraph-only
    # correction cannot silently replace a complete personal draft.
    if positive_reference(FULL,request):
        matches=[v for v in versions if not v["partial"]]
        if len(matches)==1:
            return matches[0]
    pending=choice_state(versions,source,request)
    explicit=target_for(pending,{"label":request,"description":""})
    if explicit:
        return next(v for v in versions if v["messageId"]==explicit["messageId"])
    if all(not v["partial"] for v in versions) and any(REVISED.search(v["title"]) for v in versions[1:]):
        return pending
    same_titles=len({v["title"] for v in versions})!=len(versions)
    if same_titles or versions[-1]["partial"] or re.search(r"哪(?:一)?(?:版|份)|两(?:版|份).{0,5}(?:选|挑)",request):
        return choice_state(versions,source,request)
    return versions[-1]

def hint(pending):
    labels=[plain_option(v) for v in pending["options"]]
    return ("本人要保存的聊天中有不同版本。请用本轮 AskUserQuestion 给出原消息选项，逐字采用以下选项名，由本人点一下即可。"
            "不要先转写正文。"+ASK+" "+" / ".join(labels))

def questions(args):
    qs=args.get("questions") if isinstance(args,dict) else None
    if not isinstance(qs,list) or len(qs)!=1 or not isinstance(qs[0],dict) or qs[0].get("multiSelect"):
        return None
    q=qs[0]
    if not isinstance(q.get("question"),str) or not SAVE.search(q["question"]):
        return None
    options=q.get("options")
    if not isinstance(options,list) or not (1<=len(options)<=8) or not all(isinstance(o,dict) and isinstance(o.get("label"),str) for o in options):
        return None
    if len({o["label"] for o in options})!=len(options):
        return None
    return q

def positive_reference(pattern,words):
    for clause in re.split(r"[，,。；;！？!?]|而是|改成",words):
        for found in pattern.finditer(clause):
            if not re.search(r"(?:不是|不要|不用|不想|别|不选|不留)(?:再|选|保存|存|用|给我|那份)*$",clause[:found.start()]):
                return True
    return False


def target_for(pending,option):
    label=re.sub(r"\s*[（(]\s*推荐\s*[）)]\s*$","",option["label"]).strip()
    exact=[v for v in pending["options"] if label in (plain_option(v),v["title"],"《"+v["title"]+"》")]
    if len(exact)==1:
        return exact[0]
    if COMPOSE.search(label+" "+str(option.get("description",""))):
        return None
    choices=pending["options"]
    description=str(option.get("description","")).strip()
    if positive_reference(FIRST_EDITION,label):
        return choices[0] if choices else None
    if positive_reference(LATEST_EDITION,label):
        return choices[-1] if choices else None
    if positive_reference(REVISED,label) and not PART_CHOSEN.search(label):
        if LATEST_EDITION.match(description):
            return choices[-1] if choices else None
        revised=[v for v in choices if REVISED.search(v["title"])]
        if len(revised)==1:
            return revised[0]
    if positive_reference(FULL,label) and not positive_reference(SECTION,label):
        choices=[v for v in pending["options"] if not v["partial"]]
    elif positive_reference(SECTION,label) and not positive_reference(FULL,label):
        choices=[v for v in pending["options"] if v["partial"]]
    else:
        choices=[]
    return choices[0] if len(choices)==1 else None

def response_label(result,q):
    if isinstance(result,dict) and isinstance(result.get("answers"),dict):
        value=result["answers"].get(q["question"])
        return value if isinstance(value,str) else None
    if isinstance(result,dict):
        result=result.get("text",result.get("content"))
    if isinstance(result,list) and len(result)==1 and isinstance(result[0],dict):
        result=result[0].get("text")
    if not isinstance(result,str):
        return None
    for line in result.splitlines():
        left,mark,right=line.strip().lstrip("· ").rpartition(" → ")
        if mark and left==q["question"]:
            return right.strip()
    return None

def resolve(cwd,event,pending):
    """Read a completed native selection paired to its call and active save request."""
    sid=event.get("session_id")
    scope=None; calls={};picked=None
    for item in records(cwd,event):
        typ=item.get("type");meta=item.get("providerData") or {}
        if typ=="message" and item.get("role")=="user" and not meta.get("isMeta"):
            scope=(meta.get("conversationRequestId") or item.get("id")) if public_text(item,"input_text")==pending["saveQuestion"] else None
            calls={};picked=None
            continue
        if (not scope or item.get("name")!="AskUserQuestion" or item.get("sessionId")!=sid
                or meta.get("conversationRequestId")!=scope):
            continue
        callid=item.get("callId")
        if typ=="function_call":
            try:q=questions(json.loads(item.get("arguments","")))
            except (TypeError,ValueError):q=None
            if q:
                calls[callid]=(q,item.get("id"))
            continue
        if typ!="function_call_result" or item.get("status")!="completed" or callid not in calls:
            continue
        q,parent=calls.pop(callid)
        if not parent or item.get("parentId")!=parent:
            continue
        label=response_label(item.get("output"),q)
        option=next((v for v in q["options"] if v["label"]==label),None)
        picked=target_for(pending,option) if option else None
    if not picked:
        return None
    versions=completed_versions(cwd,event,pending["sourceQuestion"],pending["saveQuestion"])
    return next((v for v in versions if v["messageId"]==picked["messageId"] and v["requestId"]==picked["requestId"] and v["sha256"]==picked["sha256"]),None)


def selected_text(cwd,event,ref):
    for item in records(cwd,event):
        if (item.get("type")=="message" and item.get("role")=="assistant" and item.get("id")==ref["messageId"]
                and item.get("sessionId")==event.get("session_id")
                and (item.get("providerData") or {}).get("conversationRequestId")==ref["requestId"]):
            text=public_text(item,"output_text")
            if text and customer_text(text) and digest(text.encode())==ref["sha256"]:
                return {**file_record("自用短稿.md",text.encode(),"same_chat"),"text":text,**ref}
    return None


def restore_choice(cwd,key,event,state):
    from meeting_scope import load,lock,save
    note=state.get("saved_note") or {}
    if note.get("kind")!="unavailable" or not state.get("recover_note_output"):
        return state
    request=note.get("saveQuestion")
    if not request:
        return state
    source=prior_note_question(cwd,event,request)
    bound=note.get("sourceQuestion","")
    if not source or (bound and source!=bound and not (len(bound)==512 and source.startswith(bound))):
        return state
    versions=completed_versions(cwd,event,source,request)
    if not versions:
        return state
    with lock(cwd,key):
        fresh=load(cwd,key) or {}
        if fresh.get("turn")!=state["turn"] or not fresh.get("active") or fresh.get("saved_note")!=note:
            return fresh
        fresh["saved_note"]=choice_state(versions,source,request)
        save(cwd,key,fresh)
        return fresh


def bind_selected(state,text):
    state["saved_note"]=text
    state["selected_note"]={k:text[k] for k in ("messageId","requestId","sha256")}
    if state.pop("recover_note_output",False):
        state["output_valid"]=True
    state.pop("note_choice_prompt",None)


def user_choice(cwd,key,event,words,notice):
    from meeting_scope import lock,load,save,issue_saved_note,command
    old=load(cwd,key) or {}
    pending=old.get("saved_note") or {}
    if not old.get("active") or pending.get("kind")!="choose_chat" or words==pending["saveQuestion"]:
        return None
    if re.search(r"^(?:算了[，, ]*)?(?:取消(?:另存|保存)?|(?:暂时|先)?(?:不要|不必|别|不用|不)\s*(?:再)?(?:另存|保存|存(?:了|下)?))[。！!，, ]*$",words):
        with lock(cwd,key):
            fresh=load(cwd,key)
            if fresh and fresh["turn"]==old["turn"]:
                fresh.update(active=False,saved_note=None)
                fresh.pop("note_choice_prompt",None)
                save(cwd,key,fresh)
        return "厂主已取消这次另存。保留已有聊天原文。"
    if (len(words)>115 or re.search(r"另一家|别家|换厂|换家公司|新的?项目|别选|不要选|不选",words)):
        return None
    option={"label":words.strip("。 ！!"),"description":""}
    picked=target_for(pending,option)
    if not picked:
        return None
    text=selected_text(cwd,event,picked)
    if not text:
        return None
    with lock(cwd,key):
        fresh=load(cwd,key)
        if not fresh or fresh["turn"]!=old["turn"]:
            return None
        bind_selected(fresh,text)
        save(cwd,key,fresh)
    delivery=issue_saved_note(cwd,key,fresh)
    if delivery and notice is not None:
        notice["systemMessage"]=delivery
    return delivery or ("本人已选好原稿。单独运行 "+command(key,fresh["turn"])+" 。按本次回执交还。")


def selection_event(event,phase):
    from meeting_scope import origin,load,save,lock,issue_saved_note,command,denial
    try:
        cwd,key=origin(event)
        state=load(cwd,key) or {}
    except (OSError,ValueError):
        return None
    if not state.get("active"):
        return None
    tool=str(event.get("tool_name","")).lower()
    if (state.get("saved_note") or {}).get("kind")=="unavailable" and (tool=="askuserquestion" or phase=="Stop" or tool in ("write","write_file","edit","bash")):
        state=restore_choice(cwd,key,event,state)
    pending=state.get("saved_note") or {}
    if pending.get("kind")!="choose_chat":
        if (phase=="PreToolUse" and tool=="askuserquestion" and state.get("selected_note")
                and pending.get("kind")=="same_chat" and questions(event.get("tool_input"))):
            message=issue_saved_note(cwd,key,state)
            return denial("本人已经点选了原消息。"+(message or "请用本轮给出的核件回执交回。"))
        return None
    args=event.get("tool_input") or {}
    q=questions(args) if tool=="askuserquestion" else None
    call=event.get("tool_use_id") or event.get("call_id")
    if not isinstance(call,str) or not (0<len(call)<=256) or event.get("call_id",call)!=call:
        call=None
    info=state.get("note_choice_prompt") or {}
    selected=resolve(cwd,event,pending)
    if phase=="PreToolUse" and q and not selected:
        bindings={opt["label"]:target_for(pending,opt) for opt in q["options"]}
        if not any(bindings.values()):
            return denial(hint(pending))
        if call:
            with lock(cwd,key):
                fresh=load(cwd,key)
                if fresh and fresh["turn"]==state["turn"] and (fresh.get("saved_note") or {}).get("kind")=="choose_chat":
                    fresh["note_choice_prompt"]={"id":call,"question":q}
                    save(cwd,key,fresh)
        return None
    if not selected and phase=="PostToolUse" and q and call and info.get("id")==call and info.get("question")==q:
        label=response_label(event.get("tool_response"),q)
        option=next((row for row in q["options"] if row["label"]==label),None)
        ref=target_for(pending,option) if option else None
        if ref:
            for item in completed_versions(cwd,event,pending["sourceQuestion"],pending["saveQuestion"]):
                if all(item[k]==ref[k] for k in ("messageId","requestId","sha256")):
                    selected=item
                    break
    if not selected:
        if phase=="PreToolUse" and tool in ("write","write_file","edit"):
            return denial(hint(pending))
        if phase=="PostToolUse" and q:
            return {"hookSpecificOutput":{"hookEventName":phase,"additionalContext":hint(pending)}}
        return None
    with lock(cwd,key):
        fresh=load(cwd,key)
        if not fresh or fresh["turn"]!=state["turn"]:
            return None
        existing=fresh.get("saved_note") or {}
        if existing.get("kind")=="choose_chat":
            bind_selected(fresh,selected)
            save(cwd,key,fresh)
        elif existing.get("sha256")!=selected["sha256"]:
            return None
    receipt=issue_saved_note(cwd,key,fresh)
    message=("本人已选中《"+selected["title"]+"》。"+(receipt if receipt else
             "原稿已对上，单独运行 "+command(key,state["turn"])+" 。按本次回执交回可编辑文件。"))
    if phase=="PreToolUse" and tool in ("write","write_file","edit"):
        return denial(message)
    if phase=="Stop":
        if receipt and receipt in str(event.get("last_assistant_message","")):
            return None
        return {"decision":"block","reason":message}
    if phase=="PostToolUse":
        return {"hookSpecificOutput":{"hookEventName":phase,"additionalContext":message},**({"systemMessage":receipt} if receipt else {})}
    return None
