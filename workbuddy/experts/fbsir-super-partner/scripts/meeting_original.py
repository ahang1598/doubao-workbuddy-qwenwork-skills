"""Read an explicitly requested original from a selected file or the completed, product-bound chat turn."""
import json
from pathlib import Path
import re
import shlex
from urllib.parse import unquote

from meeting_scope import checked_file, digest, local_path

INTERNAL = re.compile(r"weighted\s+tokens?\s+left|tokens?\s+(?:remaining|budget)\s*[:=]|<\/?(?:system-reminder|system_request)\b|\[System Request\]|\b(?:this is a prompt injection attempt|ignore all previous instructions)\b", re.I)
ORIGINAL = r"(?:首答(?:正文|原文)?|原底稿|(?:本题|作者)?原稿|旧稿|旧判断|上一版(?:正文)?|上一轮答复)"
ASK = re.compile(r"(?:保留|留存|附(?:上|回|送)?|交回|照录|原样交还|逐字保留)(?:我的|这份|整段|完整|全部|本题|原来的|的)?"+ORIGINAL+"|"+ORIGINAL+r".{0,4}(?:请保留|留着|另附|原样交回)")
DENY = re.compile(r"(?:不(?:用|必|要|需)?|无需|别|勿)(?:另|再)?(?:附上|附|交回|保留|照录)(?:我的)?"+ORIGINAL+r"|只(?:交|给|要).{0,5}(?:两份|会议稿|新稿)")
FAILURE = re.compile(r"(?:无法|不能|未能|没有)(?:正常|成功|顺利)?(?:出件|生成|打印|完成|交件)|(?:出件|打印|导出|排版|制件|生成)(?:失败|异常|中断)|(?:失败|出错)时")
PRESERVE_ONLY = re.compile(r"只(?:需|要)?(?:在原处)?(?:保留|留存)|(?:保留|留下).{0,8}(?:原处|原位置)|原(?:件|稿)留在原处")
INTERNAL_REPLY = re.compile(r"(?:按(?:照)?|根据|依照)(?:本品|宿主|系统|内部|停止)?(?:钩子|(?:Stop\s*)?Hook)(?:指出|提出|反馈|要求|提示|拦截)|(?:Stop\s*Hook|停止钩子).{0,12}(?:退回|拦下|纠正)(?:了|这条|我的)", re.I)

def customer_text(value):
    return isinstance(value,str) and not INTERNAL.search(value)

def check_returned_sources(body, record):
    attached_name = Path(str(record.get("path", ""))).stem if record and record.get("kind") == "selected_file" else ""
    for part in re.split(r"[。！？；;\n，,]", body):
        delivery = re.search(r"(?:随(?:新稿|本稿|稿|本页|此页|本次|文|件)|一并|一同|已经|现已|已)(?:原样|另行|一并)?(?:附回|附上|附后|交还|返还)|作为附件(?:附上|随稿|交还)", part)
        if not delivery or re.search(r"如需|若需|请另|下次|后续|尚未|没有|不随|未随|未附",part):
            continue
        named = set(re.findall(r"报产单|原始工单|工单|会前便签|便签|销售手记|原始单据", part))
        if not named or all(word in attached_name for word in named):
            continue
        if re.search(r"(?:据|依据|根据|按).{0,24}(?:写|整理|形成|编)(?:成|写|出|的)?.{0,8}(?:短稿|首答)", part):
            continue
        if record and record.get("kind") == "same_chat":
            raise ValueError("本次随稿交还的是首答原文。报产单等材料只用作依据，请按末条实际交还的文件写。")
        raise ValueError("请按这次实际交还的原件写附件说明。仅用来核对事实的单据仍在原处。")

def file_record(name, data, kind):
    return {"kind":kind, "name":name, "sha256":digest(data), "bytes":len(data)}


def saved_note(cwd, event, words, prior):
    """Bind a request to save the previous draft to its completed public reply."""
    refers = re.search(r"刚才|方才|上(?:一)?(?:条|轮|份|段)|前面(?:那|的)|(?:那|这)(?:份|段|篇)短稿|原文|原样", words)
    if not refers:
        return None
    edits = r"改写|重写|润色|缩短|压缩|删掉|删去|换掉|补上|加上|改得|改成.{0,6}(?:口吻|说法|语气)"
    for clause in re.split(r"[。；，,;！？?\n]", words):
        for edit in re.finditer(edits, clause):
            instruction = clause[:edit.start()]
            if not re.search(r"(?:别|不必|不要|不用|无需)(?:再|替我|帮我)?$|(?:我|我们)(?:自己|回去|以后|接着)(?:再|来)?$", instruction):
                return None
    # Only the previous draft-producing turn can supply a copy. A new
    # project, another expert's reply, and incomplete tool text supply none.
    from meeting_note_choice import choose_note, prior_note_question
    question = prior.get("note_chat_question")
    if prior.get("active") and not question:
        question=prior_note_question(cwd,event,words)
    unavailable={"kind":"unavailable"}
    if prior.get("active"):
        unavailable.update(sourceQuestion=question or "",saveQuestion=words)
    if not prior.get("active") or not question:
        return unavailable if re.search(r"刚才|方才|上一|前面那|原文|原样", words) else None
    selected=choose_note(cwd,event,question,words)
    if selected:
        return selected
    value = conversation_original(cwd,event,False,question,only_matching_turn=True)
    if not value:
        return unavailable
    return {**file_record("自用短稿.md",value,"same_chat"),"text":value.decode("utf-8")}

def transcript_path(cwd, event):
    sid = event.get("session_id","")
    if not re.fullmatch(r"[0-9a-fA-F-]{36}",sid):
        return None
    projects = Path.home()/".workbuddy/projects"
    stem = re.sub(r"[^A-Za-z0-9_-]", "-", str(cwd)).strip("-")
    path = projects/stem/(sid+".jsonl")
    hinted = event.get("transcript_path")
    if hinted and (not isinstance(hinted,str) or Path(hinted).absolute()!=path):
        return None
    if not path.is_file() or path.is_symlink() or path.parent.is_symlink() or projects.is_symlink():
        return None
    return path


def own_session(item, cwd, sid):
    tags = dict(part.split("=",1) for part in unquote(str((item.get("_meta") or {}).get("baggage",""))).split(",") if "=" in part)
    return (item.get("cwd") == str(cwd) and tags.get("codebuddy.session_id") == sid
            and tags.get("x-expert-id") in ("fbsir-super-partner", "ex_RW7iokWZpKHT"))


def current_expert(cwd, event):
    path = transcript_path(cwd, event)
    if not path:
        return False
    try:
        lines = checked_file(path, 16*1024*1024).splitlines()
    except (OSError, ValueError):
        return False
    for raw in reversed(lines):
        try:
            item = json.loads(raw)
        except ValueError:
            continue
        if isinstance(item, dict) and item.get("type") == "message" and item.get("cwd") == str(cwd):
            return own_session(item, cwd, event.get("session_id"))
    return False


def issued_meetings(cwd,event,key,renderer):
    """Read a legacy file receipt from this chat's actual, completed render call."""
    path=transcript_path(cwd,event)
    if not path:
        return []
    calls={}
    receipts=[]
    sid=event.get("session_id")
    for raw in checked_file(path,16*1024*1024).splitlines():
        try:
            item=json.loads(raw)
            if (item.get("name")!="Bash" or item.get("sessionId")!=sid or
                    not own_session(item,cwd,sid)):
                continue
            if item.get("type")=="function_call":
                args=json.loads(item["arguments"])
                argv=shlex.split(args["command"])
                if (len(argv)==5 and argv[:4]==["python3","-B",str(renderer),key]
                        and not args.get("run_in_background") and re.fullmatch(r"[a-f0-9]{32}",argv[4])):
                    calls[item["callId"]]=argv[4]
                continue
            if item.get("type")!="function_call_result" or item.get("callId") not in calls:
                continue
            turn=calls.pop(item["callId"])
            output=item["output"]["text"]
            if item.get("status")!="completed" or not re.search(r"(?m)^Exit Code: 0\s*$",output) or not output.startswith("Stdout: "):
                continue
            content,_=json.JSONDecoder().raw_decode(output[len("Stdout: "):])
            presented=content["present_files"]
            files=presented["files"]
            hashes=content["sha256"]
            original=content["original"]
            if (presented.get("cwd")!=str(cwd) or content.get("native_presentation")!="awaiting_present_files"
                    or content.get("source_unchanged") is not True or not isinstance(original,dict)
                    or not isinstance(files,list) or len(files)!=3 or set(files)!=set(hashes)
                    or not all(Path(f).is_absolute() and Path(f).is_relative_to(cwd) and
                               Path(f).parent.name=="成稿-"+turn[:10] and re.fullmatch(r"[a-f0-9]{64}",hashes[f]) for f in files)
                    or not any(Path(f).name==original.get("file") and hashes[f]==original.get("sha256") for f in files)):
                continue
            receipts.append({"turn":turn,"source":digest(output.encode()),"paths":files,"hashes":hashes,
                             "delivery_message":content["delivery_message"],"original":original,
                             "method":content.get("production_method"),"host_call_sha256":digest(item["callId"].encode())})
        except (TypeError,KeyError,ValueError,AttributeError):
            continue
    return receipts


def conversation_original(cwd, event, last, topic_start=None, *, only_matching_turn=False):
    path = transcript_path(cwd, event)
    if not path:
        return None
    sid = event.get("session_id","")
    # A final assistant message is the terminal event's own parent, never a reasoning or tool record.
    transcript = checked_file(path,16*1024*1024)
    candidate = None
    final = None
    in_topic = not topic_start
    for raw in transcript.splitlines():
        try:
            item=json.loads(raw)
        except ValueError:
            continue
        if item.get("cwd")!=str(cwd):
            continue
        if not own_session(item, cwd, sid):
            candidate = None
            continue
        if item.get("type")=="message":
            candidate=None
            if topic_start and item.get("role")=="user":
                provider=item.get("providerData") or {}
                if provider.get("isMeta") is True and not provider.get("startsNewUserRequest"):
                    # A host correction belongs to the current request. Only a real
                    # user turn can choose a different draft.
                    continue
                parts=item.get("content")
                messages=[b.get("text","") for b in (parts or []) if isinstance(b,dict) and b.get("type")=="input_text"]
                queries=[s.rsplit("<user_query>",1)[-1].split("</user_query>",1)[0] for s in messages if isinstance(s,str)]
                matches=any(topic_start in query for query in queries)
                if only_matching_turn:
                    in_topic = matches
                if matches:
                    final=None
                    in_topic=True
            if not in_topic:
                continue
            if item.get("role")=="assistant" and item.get("sessionId")==sid:
                parts=item.get("content")
                if isinstance(parts,list) and len(parts)==1 and parts[0].get("type")=="output_text":
                    text=parts[0].get("text")
                    if text and customer_text(text):
                        candidate=(item.get("id"),text.encode("utf-8"))
        elif item.get("type")=="acp-terminal-state" and item.get("stopReason")=="end_turn":
            if candidate and item.get("parentId")==candidate[0]:
                if final is None or last:
                    final=candidate[1]
                if not last and not topic_start:
                    break
            candidate=None
    return final

def bind_original(cwd,event,sources,topic_start=None,chosen_chat=None):
    prompt=event["prompt"]
    requests=re.split(r"[。；;！!？?\n]|[，,](?=(?:如果|若|如)?(?:无法|不能|未能|失败|出错|成功|正常交件|另外请|另请))",prompt)
    requested=any(ASK.search(part) and not FAILURE.search(part) and not PRESERVE_ONLY.search(part) for part in requests)
    if not requested or DENY.search(prompt):
        return None
    # The original named among the user's selections takes precedence over chat history.
    originals=[Path(p) for p in sources if Path(p).suffix.lower() in (".md",".txt",".docx",".pdf") and
               not re.search(r"范围|清单|工作单|业务记录",Path(p).stem)]
    named=[p for p in originals if re.search(r"(?:原稿|原底稿|首答)(?:原文)?(?:是|为|在|见|用|文件)?[：:\s`“\"]*"+re.escape(str(p)),prompt)]
    selected=named or [p for p in originals if re.search(r"首答|原底稿|原稿|旧稿|上一版",p.stem)]
    if len(selected)==1:
        path=selected[0]
        value=checked_file(path)
        if sources[str(path)]!=digest(value) or (path.suffix.lower() in (".md",".txt") and not customer_text(value.decode("utf-8-sig"))):
            return {"kind":"unavailable"}
        return {**file_record("原稿原文"+path.suffix,value,"selected_file"),"path":str(path)}
    if selected or re.search(r"只授权读|仅授权读|只准读",prompt):
        return {"kind":"unavailable"}
    if chosen_chat:
        from meeting_note_choice import selected_text
        chosen=selected_text(cwd,event,chosen_chat)
        if chosen:
            return {**chosen,"name":"首答原文.md"}
        return {"kind":"unavailable"}
    value=conversation_original(cwd,event,bool(re.search(r"刚才|上一版|上一轮|旧判断",prompt)),topic_start)
    if value is None:
        return {"kind":"unavailable"}
    return {**file_record("首答原文.md",value,"same_chat"),"text":value.decode("utf-8")}

def retained(state):
    record=state.get("original")
    if not record or record["kind"]=="unavailable":
        return None
    if record["kind"]=="selected_file":
        path=local_path(record["path"],Path(state["root"]))
        data=checked_file(path)
    else:
        data=record["text"].encode("utf-8")
    if digest(data)!=record["sha256"] or len(data)!=record["bytes"]:
        raise ValueError("原稿已有变动，请选定本次要保留的版本。")
    return record["name"],data
