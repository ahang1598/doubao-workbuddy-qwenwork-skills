"""Bind the selected sources and output pair to the original WorkBuddy file task."""
import hashlib
import json
import os
from pathlib import Path
import re
from contextlib import contextmanager
import stat
import shlex
import subprocess
import sys
import tempfile
from uuid import uuid4

from meeting_facts import corrected, evidence, merged
from meeting_context import approval_bindings, reader, trial_requirements, discussion_terms, slot_payment_rule, scheduled_authority, named_trial_decider, scheduling_conditions
import meeting_comparison
import meeting_entities
import meeting_dates
import meeting_approval
import meeting_records
import meeting_sales
import meeting_sales_report
import meeting_production
import meeting_start
import meeting_slots

PACKAGE = Path(__file__).resolve().parents[1]
RENDER = PACKAGE / "scripts/meeting_files.py"
FILE_INTENT = re.compile(r"经营判断|一页|可编辑|PDF|Word|DOCX|决定材料|选择卡|选择的卡|作者手改|工作单|原底稿|本题原件|短稿|原聊天.{0,12}文件|(?:附件|材料).{0,7}(?:交还|预览)|(?:交还|交回|重发|再发|打开).{0,10}(?:稿|附件|文件)", re.I)
NO_FILE = re.compile(r"(?:只(?:要|在|用)|就在).{0,3}(?:微信|聊天|对话)(?:正文|里|中|内)?|(?:不要|不必|不用|不需要|别)(?:再)?(?:生成|保存|创建|做)?(?:附件|文件)")
REOPEN = re.compile(r"再发|重发|原样交还|已有文件|再次打开|重新(?:发|打开)")
LOCAL_ONLY = re.compile(r"只在本地|只用本地|只(?:在本题内|做本地|看.*本地)|仅在本题|原件范围|不(?:用|查|找|转交|发送|要替我发送)|先别动|先自己办|请勿查看其他任务|先让我看|只.{0,10}预览|仅.{0,8}预览|(?:不要|勿|不必|暂不|先不)(?:实际)?(?:查询|发送|联网|联系|登记)")
EXPLICIT_OUTPUT = re.compile(r"(?:交回|保存到|输出到|写入|放到|成果目录)\s*(?:(?:指定的?|新的?|以下)?(?:目录|文件夹))?\s*[：:]?\s*[`“\"]?((?:/|[A-Za-z]:[\\/])[^\r\n，。；、“”`\"]+?)(?=\s+(?:并|且|然后|and)|[\r\n，。；、”`\"]|$)", re.I)
EXT = r"(?:md|txt|csv|tsv|json|pdf|docx|xlsx|html?|png|jpe?g|py)"
PATH_LITERAL = re.compile(r"((?:[A-Za-z]:[\\/]|/)[^\n\r\t`“”\"<>，。；、]{1,900}?\."+EXT+r")(?=$|[\s`“”\"'<>，。；、）)\]])", re.I)
QUOTED = re.compile(r'「([^」\n]+)」|“([^”\n]+)”|`([^`\n]+)`|"([^"\n]+)"')
SESSION_FOLDER = re.compile(r"\d{4}-\d{2}-\d{2}[-_ ]\d{2}[-:]\d{2}[-:]\d{2}(?:[-_].+)?$")
READERS = {"read", "read_file", "readfile", "view_image"}
WRITERS = {"write", "write_file", "edit", "multiedit", "edit_file"}
MISSING = "请使用本任务中已选定的确切原件。缺件时交付已有判断，请本人指定所缺文件。"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def key_for(cwd, session):
    return digest(json.dumps([str(PACKAGE), str(cwd), session], ensure_ascii=False).encode())


def state_path(cwd, key, *, create=False):
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise ValueError("本任务文件凭据无效。")
    # The host Hook and its Bash tool can have separate system temp directories.
    # The selected task's existing draft workspace is visible to both.
    drafts = cwd / ".hs-drafts"
    private = drafts / ".meeting-state"
    for directory, unsafe_bits in ((drafts, 0o022), (private, 0o077)):
        if create:
            directory.mkdir(mode=0o700, exist_ok=True)
        try:
            info = directory.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISDIR(info.st_mode) or (hasattr(os, "getuid") and
                (info.st_uid != os.getuid() or info.st_mode & unsafe_bits)):
            raise ValueError("原任务的文件记录目录不可用。请保留原件，在本任务核实该位置后重试。")
    return private / (key + ".json")


def private_file(info):
    return (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
            (not hasattr(os, "getuid") or (info.st_uid == os.getuid() and not info.st_mode & 0o077)))


@contextmanager
def lock(cwd, key, *, create=False):
    state = state_path(cwd, key, create=create)
    if not create and not state.is_file():
        raise ValueError("当前工作目录没有这次文件任务。请在原会话原目录交还。")
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    if create:
        flags |= os.O_CREAT
    name = state.with_suffix(".lock")
    if name.is_symlink():
        raise ValueError("原任务文件锁无法核实。")
    with os.fdopen(os.open(name, flags, 0o600), "r+b") as stream:
        if not private_file(os.fstat(stream.fileno())):
            raise ValueError("原任务文件锁无法核实。")
        if os.name == "nt":
            import msvcrt
            if not os.fstat(stream.fileno()).st_size:
                stream.write(b"x")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def load(cwd, key):
    name = state_path(cwd, key)
    if name.is_symlink():
        raise ValueError("原任务的文件记录已改变。")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, flags)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        if not private_file(os.fstat(fd)):
            raise ValueError("原任务的文件记录已改变。")
        state = json.load(stream)
    if not isinstance(state, dict) or state.get("root") != str(cwd) or state.get("binding_key") != key:
        raise ValueError("这份文件记录不属于当前会话和工作目录。")
    return state


def save(cwd, key, state):
    file = state_path(cwd, key)
    if state["root"] != str(cwd):
        raise ValueError("文件记录只能留在发起本次任务的工作目录。")
    # A new selection can replace the working draft. Keep committed receipts available
    # for an explicit request for an earlier set in this same chat and directory.
    prior=load(cwd,key) or {}
    history={r["turn"]:r for r in (*prior.get("delivery_history",[]),*prior.get("receipts",[]),*state.get("receipts",[]))}
    if history:
        state["delivery_history"]=list(history.values())
    fd, name = tempfile.mkstemp(dir=file.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({**state, "binding_key":key}, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, file)
    finally:
        Path(name).unlink(missing_ok=True)


def inside(path, root):
    return path == root or root in path.parents


def local_path(raw, cwd):
    if not isinstance(raw, str) or not raw or "\0" in raw:
        raise ValueError(MISSING)
    candidate = Path(raw)
    if ".." in candidate.parts:
        raise ValueError(MISSING)
    candidate = (cwd / candidate).absolute()
    if candidate.is_symlink() or any(p.is_symlink() for p in candidate.parents if p != cwd and inside(p,cwd)):
        raise ValueError(MISSING)
    return candidate.resolve()


def checked_file(path, limit=2*1024*1024):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > limit:
            raise ValueError(MISSING)
        value = stream.read(limit+1)
        if len(value) > limit:
            raise ValueError(MISSING)
        return value


def sibling_task(path, cwd):
    # A named file may be attached from a shared materials folder. Other native
    # tasks have their own timestamped directories under the same WorkBuddy root.
    for parent in (cwd, *cwd.parents):
        if SESSION_FOLDER.fullmatch(parent.name) and inside(path, parent.parent):
            return not inside(path, parent)
    return False


def add_source(raw, cwd, sources, selected_list=False):
    path = local_path(raw, cwd)
    if sibling_task(path, cwd) or (selected_list and not inside(path, cwd)) or inside(path,cwd/".hs-drafts"):
        return
    if not path.is_file() or path.is_symlink():
        return
    original = checked_file(path)
    sources[str(path)] = digest(original)
    return original


def origin(event):
    root, session = event.get("cwd"), event.get("session_id")
    if not isinstance(root, str) or not Path(root).is_absolute() or not isinstance(session,str) or not 0 < len(session) <= 256:
        raise ValueError("宿主未提供本次任务目录及会话，先用聊天正文交付。")
    cwd = Path(root).resolve(strict=True)
    if not cwd.is_dir():
        raise ValueError(MISSING)
    return cwd, key_for(cwd, session)


def command(key, turn):
    return "python3 -B " + shlex.quote(str(RENDER)) + " " + key + " " + turn


def listed_sources(data, file, cwd, sources):
    text = data.decode("utf-8-sig")
    selected_output = None
    pending_output = False
    for row in text.splitlines():
        value = row.strip().strip("`")
        if not value:
            continue
        if value.rstrip("：:") in ("成果目录", "交付目录", "输出目录"):
            pending_output = True
            continue
        candidate = Path(value)
        if pending_output:
            pending_output = False
            if candidate.is_absolute() or (value and not re.search(r"\s",value)):
                selected_output = local_path(str(candidate if candidate.is_absolute() else file.parent/candidate),cwd)
            continue
        if re.fullmatch(r"[^<>|]+\."+EXT, value, re.I):
            target = candidate if candidate.is_absolute() else file.parent / candidate
            add_source(str(target), cwd, sources, selected_list=True)
    return selected_output


def switches_project(text):
    change=r"(?:换(?:成|到)?(?:了)?(?:另一家|一家|一个新项目)|另一个项目|新的匿名家企|新项目另做|另有一家(?:独立|匿名)?(?:家企|门店|公司|工厂|作坊)|另一家(?:匿名)?(?:家企|公司|工厂|厂|作坊|店|做|经营|要|[\u4e00-\u9fff]{1,6}(?:厂|店|作坊)))"
    chosen_records=(re.search(r"(?:另外还有|另有|换看|换到).{1,48}(?:工单|记录|材料|报产单)",text)
                    and (meeting_entities.SELECTED_COUNT.search(text)
                         or re.search(r"只(?:看|用|按)(?:这|那)(?:几家|家|两张|两份)(?:的)?(?:工单|记录|材料|报产单)",text)))
    return bool(re.search(r"(?:^|[。！？\n][ \t]*)(?:现在|这回|这次|本次)?"+change,text.strip())
                or chosen_records
                or re.search(r"另有.{1,15}(?:记录|材料|工单)",text) and re.search(r"只用我?(?:这次|本次)给的材料",text))


def selected_paths(prompt):
    names = []
    cursor = 0
    for quote in QUOTED.finditer(prompt):
        names.extend(match[1] for match in PATH_LITERAL.finditer(prompt[cursor:quote.start()]))
        name = next(value for value in quote.groups() if value is not None)
        if len(name) <= 1000 and re.search(r"\." + EXT + r"$", name, re.I):
            names.append(name)
        cursor = quote.end()
    names.extend(match[1] for match in PATH_LITERAL.finditer(prompt[cursor:]))
    return list(dict.fromkeys(names))


NOTE = re.compile(r"短稿|自用稿|自查稿|自核稿|文字稿|短文|简短的?笔记|(?:刚才|上面|这|那)(?:写的|说的)?(?:一)?(?:段|份)(?:话|文字|判断|稿子)")
SAVE_NOTE = re.compile(r"保存|另存|存成|存为|存一份|存一下|存下来|存下|存起来|能存|可下载|能下载|下载版|文字文件|文本文件|给我.{0,8}文件|留.{0,7}文件|[.](?:md|txt)\b|Markdown|纯文本", re.I)


def personal_note_mode(words, previous):
    formats = re.sub(r"(?:不要|不用|不必|不需要|别)(?:再)?(?:做|生成|转成)?\s*(?:PDF|Word|DOCX|打印件)(?:(?:[、／/和或， ]+)(?:PDF|Word|DOCX|打印件))*", "", words, flags=re.I)
    if (not NOTE.search(words) and not (previous and SAVE_NOTE.search(words))
            or re.search(r"经营会|会议稿|打印|转印|原样排印|一页|PDF|Word|DOCX|给客户|手改稿", formats, re.I)):
        return None
    no_saved_copy = re.search(r"(?:别|不要|不用|先不|不必|不需要)(?:再|帮我|给我|另)?(?:保存|存成|写入|落盘|(?:做|生成|创建|建)?(?:附件|文件))|只(?:要|留|用|发)(?:聊天|对话)正文", words)
    if no_saved_copy:
        return "chat"
    if SAVE_NOTE.search(words):
        return "txt" if re.search(r"纯文本|文本文件|[.]txt\b", words, re.I) else "md"
    return "chat"


def trial_handoff_requested(prompt):
    if NO_FILE.search(prompt):
        return False
    positive = re.sub(r"(?:不用|不必|不要|不需要|先别|别)(?:再)?(?:做|生成|制作|提供|给我)?\s*(?:Excel|XLSX|核对表|离线包|ZIP)", "", prompt, flags=re.I)
    specific = re.search(r"试单交接(?:底稿|包)|(?:试单|数量|证据)(?:的)?核对表|(?:离线|内部)(?:试单)?交接包", positive)
    order = re.search(r"试单|试装|排产|样单|试做|车间|客户回复", positive)
    register = re.search(r"(?:Excel|XLSX)\s*(?:工作簿|核对表|表格)?|(?:内部|可编辑的?)核对表|离线\s*(?:ZIP|交接包|包)|(?:初稿|原稿|修订版).{0,10}ZIP", positive, re.I)
    return bool(specific or (order and register))


def start(event, opening_notice=None):
    from meeting_selection import requested
    cwd, key = origin(event)
    prompt = event.get("prompt","")
    if not isinstance(prompt,str):
        return ""
    if trial_handoff_requested(prompt):
        if state_path(cwd,key).exists():
            with lock(cwd,key):
                old=load(cwd,key) or {}
                if old.get("active") or old.get("failed_meeting_text"):
                    old["active"]=False
                    old.pop("failed_meeting_text",None)
                    save(cwd,key,old)
        script=(PACKAGE/"skills/opc-core/scripts/trial_handoff.py").as_posix()
        python=Path(sys.executable).as_posix()
        spec=(cwd/("试单工作单-"+digest(prompt.encode("utf8"))[:12]+".json")).as_posix()
        return ("本轮交试单底稿。读取技能的 references/trial-handoff.md，直接用 Write 把 UTF-8 工作单写到 "+spec+"。"
                "来源索引只列本人点名的凭据，商务回话权限写在正文或核对人栏。当前任务目录已由宿主给出，"
                "本人未另选目录时直接运行 "
                f'"{python}" -B -X utf8 "{script}" save --spec "{spec}" --output "{cwd.as_posix()}"。'
                "本人另选收件目录时使用所选位置。修订时加 --prior 和已选初稿 ZIP。"
                "制件程序会核对文件，按回执的 files 呈交本人点名的原件。")
    checking_record = (re.search(r"批条|报产单|用款单|材料(?:钱|费)|支出.{0,5}(?:批|签)", prompt)
                       and re.search(r"对一遍|核一遍|核对|说清楚|对一对|帮我理[理清]|还要对的事", prompt))
    selected_orders = any("工单" in Path(name).stem and "工作单" not in Path(name).stem for name in selected_paths(prompt))
    compare_only = bool(checking_record or meeting_sales.CHECK_BUYERS.search(prompt) or meeting_sales.local_status_report(prompt)
                        or meeting_entities.SELECTED_COUNT.search(prompt)
                        or selected_orders and meeting_comparison.RECORD_QUESTION.search(prompt)
                        or re.search(r"自己核对|先自核|帮我比较|能比较吗|是否可比|可比吗|可否对比", prompt)
                        and meeting_comparison.evidence(prompt))
    slot_choice=meeting_slots.reservation(prompt)
    if not (FILE_INTENT.search(prompt) or NOTE.search(prompt) or requested(prompt) or state_path(cwd,key).exists() or compare_only or slot_choice is True or switches_project(prompt)):
        return ""
    if state_path(cwd,key).exists():
        from meeting_note_choice import user_choice
        chosen=user_choice(cwd,key,event,prompt,opening_notice)
        if chosen:
            return chosen
    with lock(cwd, key, create=True):
        try:
            hint=start_turn(event, cwd, key, compare_only,slot_choice,opening_notice)
            current=(load(cwd,key) or {}) if personal_note_mode(prompt,True) in ("md","txt") else {}
        except (OSError, ValueError, UnicodeError):
            save(cwd, key, {"root":str(cwd),"active":True,"turn":uuid4().hex,"draft":"","sources":{},
                       "facts":evidence(""),"receipts":[],"output":str(cwd/"交付成果"),"output_valid":False,
                       "local_only":True,"files_wanted":False,"keep":[]})
            return "本次选件范围或输出位置无法核实。请从对话已有事实起草，缺件时请本人指定本题原件。"
    result=issue_saved_note(cwd,key,current) if current else None
    if result:
        if opening_notice is not None:
            opening_notice["systemMessage"]=result
        return "本次另存已有核件回执，直接交给厂主，无需另写正文。"+result+" 如需在原任务复核，单独运行 "+command(key,current["turn"])+" 。"
    return hint


def issue_saved_note(cwd,key,state):
    note=state.get("saved_note") or {}
    if not (state.get("active") and state.get("output_valid") and note.get("kind")=="same_chat" and not state.get("resend")):
        return None
    receipt=current_receipt(state)
    if receipt and latest_valid(state,receipt["paths"]):
        return receipt["delivery_message"]
    try:
        proc=subprocess.run([sys.executable,"-B",str(RENDER),key,state["turn"]],cwd=cwd,
                            capture_output=True,text=True,timeout=2)
        if proc.returncode==0:
            data=json.loads(proc.stdout);fresh=load(cwd,key)
            if fresh and fresh["turn"]==state["turn"] and latest_valid(fresh,data["present_files"]["files"]):
                return data["delivery_message"]
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired):
        pass
    return None


def start_turn(event, cwd, key, compare_only=False,slot_choice=None,opening_notice=None):
    prompt = event.get("prompt")
    if not isinstance(prompt,str):
        return ""
    old = load(cwd, key) or {}
    last_selection=old.get("last_print_selection")
    business = prompt.split("【本轮随附工作单】",1)[0]
    from meeting_selection import requested, bind
    if not selected_paths(business) and not event.get("attachments") and not switches_project(business):
        recalled=recall_meeting(cwd,key,old,business,event)
        if recalled:
            return recalled
    if requested(prompt):
        return bind(event,cwd,key,old)
    if re.search(r"(?:只改|局部修订|局改).{0,24}(?:Markdown|段|字)",business,re.I) and not re.search(r"一页|会议|经营会|PDF|Word",business,re.I):
        if old.get("active"):
            old["active"]=False
            save(cwd,key,old)
        return ""
    new_project=switches_project(business)
    if new_project:
        old={"delivery_base":old.get("delivery_base", 0)+len(old.get("receipts", [])),
             "topic_start":business.strip()[:512]}
    prior_facts = old.get("overrides", {})
    prior_scope = prior_facts.get("selected_firms") or {}
    prior_comparison = prior_facts.get("comparison", {})
    spoken = business
    for selected in selected_paths(business):
        spoken = spoken.replace(selected, "")
    report_reorder = bool(old.get("active") and meeting_sales.reorders_report(spoken, prior_facts.get("record_facts", {})))
    if report_reorder:
        compare_only = True
    if old.get("active") and meeting_sales_report.continues_sales(spoken,prior_facts.get("record_facts", {})):
        compare_only = True
    if old.get("active") and re.search(r"更正|刚(?:刚)?(?:核实|确认|收到|查到|拿到)|改口|其实|补充|新确认",spoken):
        named_actions = {field.split("/")[1] for field in meeting_sales.claims(spoken)}
        if any(field.startswith(("销售动作/", "销售凭据/")) and field.split("/")[1] in named_actions
               for data in prior_facts.get("record_facts",{}).values() for field in data):
            compare_only = True
    turn_comparison = meeting_comparison.evidence(spoken, prior_comparison, prior_scope.get("aliases"))
    shift_update = (old.get("active") and prior_scope.get("shift_timing") and
                    (meeting_entities.SHIFT_NAMES.search(spoken) or meeting_entities.SHIFT_BOTH.search(spoken)) and
                    any(re.search(pattern,spoken) for pattern in meeting_entities.SHIFT_TIMING.values()))
    if prior_scope and (meeting_comparison.mentioned_owners(spoken, prior_scope) or
                        meeting_comparison.COLLECTIVE.search(spoken)) and (
                        meeting_comparison.RECORD_QUESTION.search(spoken) or turn_comparison or shift_update):
        compare_only = True
    prior_slot=old.get("overrides",{}).get("pending_visit",False)
    if slot_choice is None:
        slot_choice=prior_slot
    if (old.get("active") and meeting_dates.SHIFT_PAIR.search(business)
            and re.search(r"日期|同日|同一天|分属两天",business)
            and any(field.split("/")[-1]==meeting_dates.FIELD
                    for field in old.get("overrides",{}).get("comparison",{}))):
        compare_only=True
    reopen = bool(old.get("receipts") and REOPEN.search(business))
    note_mode = personal_note_mode(spoken, old.get("active") and old.get("personal_note"))
    is_file_turn = bool(note_mode or FILE_INTENT.search(prompt) or "文件" in prompt and "再" in prompt or reopen)
    followup = old.get("active") and not report_reorder and bool(re.search(r"^(?:好[，。！ ]*)?(?:沿用|继续|改成|换成|按刚才|把刚才|只改|再发|重发|原样|转印|原稿)",prompt.strip()))
    slot_turn=slot_choice and (not prior_slot or meeting_slots.CAPACITY.search(business) or meeting_slots.ONE.search(business))
    if not (is_file_turn or followup or compare_only or new_project or slot_turn):
        if old.get("active"):
            old["active"] = False
            old.pop("sales_spoken_report",None)
            old.get("overrides",{}).pop("pending_visit",None)
            save(cwd,key,old)
        return ""
    sources = dict(old.get("sources",{}))
    missing = []
    if re.search(r"只授权读|只打开|只读这|纯文件交还|只用(?:这次|本次|以下|清单)|本题材料限于",prompt):
        sources = {}
    names = selected_paths(prompt)
    attachments = event.get("attachments", [])
    if isinstance(attachments,list):
        for item in attachments:
            path = item.get("file_path") or item.get("path") if isinstance(item,dict) else item
            if isinstance(path,str) and Path(path).is_absolute():
                names.append(path)
    output = Path(old.get("output",cwd/"交付成果"))
    directly_selected = set()
    for raw in names[:32]:
        original = add_source(raw,cwd,sources)
        if original is None:
            missing.append(Path(raw).name)
        if original is not None:
            file = local_path(raw,cwd)
            directly_selected.add(str(file))
            if inside(file,cwd) and re.search(r"(?:材料范围|材料清单|准读清单|选件清单|附件清单)",file.stem) and file.suffix.lower() in (".md",".txt") and len(original)<=65536:
                output = listed_sources(original,file,cwd,sources) or output
    match = EXPLICIT_OUTPUT.search(prompt)
    if match:
        raw = re.split(r"\s+(?:并|且|然后|and)",match[1].strip(),maxsplit=1)[0]
        output = local_path(raw,cwd)
    if output == cwd:
        output = cwd/"交付成果"
    invalid = (not inside(output,cwd) or inside(output,cwd/".hs-drafts") or inside(output,PACKAGE) or output.is_file() or
               any(inside(Path(name),output) for name in sources) or
               any(Path(name).parent != cwd and inside(output,Path(name).parent)
                   and not re.search(r"范围|清单",Path(name).stem) for name in sources) or
               any(p.name in ("原件","材料","本题原件","工作单","只读材料") for p in (output,*output.relative_to(cwd).parents) if inside(output,cwd)))
    turn = uuid4().hex
    staging = cwd / ".hs-drafts" / key / (turn + ".json")
    files_wanted = not NO_FILE.search(business) and (re.search(r"一页|打印|文件|附件|可编辑|PDF|DOCX|决定材料|选择的卡|选择卡|手改稿",business,re.I) or followup or reopen)
    if note_mode and not reopen:
        files_wanted = note_mode != "chat"
    keep = re.findall(r"(?:逐字保留|原样保留|照录)(?:的)?(?:原句|手改句)?[：:\s]*[“\"]([^”\"\n]{1,500})[”\"]",business)
    if not keep and followup:
        keep=old.get("keep",[])
    if files_wanted and not invalid:
        local_path(str(staging),cwd).parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    selected_query = bool(re.search(r"(?:请|帮我|实际|正式|同时|也要|再帮我)(?:再)?(?:查|查询|找).{0,16}(?:目录|资源|打样|合作)|(?:我选(?:择)?|我同意|确认)(?:现在)?查询",business))
    state = {"root":str(cwd), "turn":turn, "active":True, "draft":str(staging), "sources":sources, "missing":missing,
             "output":str(output), "output_valid":not invalid, "files_wanted":bool(files_wanted), "personal_note":note_mode,
             "local_only":not selected_query or bool(re.search(r"只在本地|只用本地|仅在本题|不(?:要|必|用|需)?(?:实际|向外)?(?:查询|查目录|联网)|只.{0,8}预览",prompt)),
             "overrides":corrected(old.get("overrides",{}),business),
             "delivery_base":old.get("delivery_base",0), "keep":keep, "facts":merged(old.get("facts",{}),evidence(business)), "receipts":old.get("receipts",[]) }
    state["comparison_only"] = ((compare_only or bool(slot_turn)) and not is_file_turn and not followup
                                and not (sources and meeting_entities.SELECTED_COUNT.search(business)))
    state["overrides"]["pending_visit"]=bool(slot_choice)
    state["topic_start"] = old.get("topic_start")
    if last_selection:
        state["last_print_selection"]=last_selection
    state["selected_materials_only"]=bool(re.search(r"只授权读|仅授权读|只打开|只读这|本题材料限于|只用(?:这次|本次|清单)|【本轮随附工作单】",prompt)
                                          or followup and old.get("selected_materials_only"))
    state["turn_comparison"] = turn_comparison
    prior_sources = old.get("comparison_sources", {})
    selected_facts = {}
    for name, fingerprint in sources.items():
        path = Path(name)
        if (path.suffix.lower() in (".md", ".txt")
                and (re.search(r"原始业务记录|业务原件|原始记录|对照记录|实测记录|报产单|交班记录|销售交班本|销售手记|工单", path.stem)
                     or name in prior_sources or meeting_sales.CHECK_BUYERS.search(spoken) and name in directly_selected)
                and not re.search(r"工作单|方法|首答|手改|底稿|备注|模板", path.stem)):
            selected_facts[name] = fingerprint
    state["comparison_sources"] = dict(selected_facts)
    changed_names = [name for name, stamp in selected_facts.items() if prior_sources.get(name) != stamp]
    records_replaced = any(selected_facts.get(name) != stamp for name, stamp in prior_sources.items())
    bounded = meeting_entities.SELECTED_COUNT.search(business)
    source_texts = {}
    if changed_names or records_replaced or bounded:
        for name, stamp in selected_facts.items():
            selected_bytes = checked_file(Path(name))
            if digest(selected_bytes) != stamp:
                raise ValueError("本次选中的工单已变动，请按当前原件重新核对。")
            source_texts[name] = selected_bytes.decode("utf-8-sig")
    new_source_texts = [source_texts[name] for name in changed_names]
    if new_source_texts:
        state["facts"]=merged(state["facts"],*(evidence(text) for text in new_source_texts))
    new_records = [meeting_comparison.evidence(text) for text in new_source_texts]
    prior_records = old.get("overrides", {}).get("record_facts", {})
    record_texts = new_source_texts
    if records_replaced:
        prior_records = {}
        record_texts = source_texts.values()
    facts_prompt = business
    for name in names:
        facts_prompt = facts_prompt.replace(name, "")
    state["overrides"]["record_facts"] = meeting_records.collect(prior_records, record_texts, facts_prompt)
    state["sales_speaking_order"] = meeting_sales_report.speaking_order(
        spoken, old.get("sales_speaking_order", []) if old.get("active") and not records_replaced else [])
    if records_replaced:
        state["overrides"].pop("trial_cash", None)
    for original in [*record_texts, facts_prompt]:
        for amount_status in meeting_start.cash_claims(original):
            state["overrides"]["trial_cash"] = amount_status
    orders = dict(old.get("overrides", {}).get("approval_order", {}))
    signers = dict(old.get("overrides", {}).get("approval_bindings", {}))
    start_gates=dict(old.get("overrides",{}).get("start_action_gates",{}))
    conditions=dict(old.get("overrides",{}).get("scheduling_conditions",{}))
    for source_text in [*new_source_texts, business]:
        orders.update(meeting_approval.timing(source_text))
        signers.update(approval_bindings(source_text))
        start_gates.update(meeting_start.requirements(source_text))
        conditions.update(scheduling_conditions(source_text))
    state["overrides"]["approval_order"] = orders
    state["overrides"]["start_action_gates"] = start_gates
    state["overrides"]["scheduling_conditions"]=conditions
    decider=old.get("overrides",{}).get("trial_decider")
    for record in [*new_source_texts,business]:
        decider=named_trial_decider(record) or decider
    state["overrides"]["trial_decider"]=decider
    state["overrides"]["asked_trial_decider"] = bool(state["facts"].get("proposal_only") and
        (old.get("overrides", {}).get("asked_trial_decider") or re.search(r"(?:须|需|待)确认的?责任人|谁有权决定启动|启动小试由谁", business)))
    state["overrides"]["comparison"] = {**old.get("overrides", {}).get("comparison", {}), **meeting_comparison.from_records(new_records), **state["turn_comparison"]}
    if new_source_texts or new_project or meeting_entities.SELECTED_COUNT.search(facts_prompt):
        owners = meeting_comparison.subjects(state["overrides"]["comparison"])
        explicit_orders = bool(source_texts and "工单" in facts_prompt and meeting_comparison.RECORD_QUESTION.search(facts_prompt))
        if explicit_orders and not meeting_entities.SELECTED_COUNT.search(facts_prompt):
            owners = meeting_comparison.subjects(meeting_comparison.from_records(
                meeting_comparison.evidence(text) for text in source_texts.values()))
        selected = meeting_entities.selected_scope(facts_prompt, owners, source_texts.values(), explicit_orders)
        if selected:
            # The first message can also correct the attached records using the user's short names.
            state["turn_comparison"] = meeting_comparison.evidence(facts_prompt, state["overrides"]["comparison"], selected["aliases"])
            state["overrides"]["comparison"].update(state["turn_comparison"])
        state["overrides"]["selected_firms"] = selected
    selected = state["overrides"].get("selected_firms")
    if selected:
        selected = meeting_entities.update_shift_timing(selected, facts_prompt)
        state["overrides"]["selected_firms"] = meeting_comparison.turn_focus(facts_prompt, selected, state["overrides"]["comparison"])
    state["overrides"]["trial_requirements"] = {**old.get("overrides", {}).get("trial_requirements", {}),
                                                   **trial_requirements(business)}
    state["overrides"]["discussion_terms"] = {**old.get("overrides", {}).get("discussion_terms", {}),
                                                 **discussion_terms(business)}
    state["overrides"]["schedule_grants"] = {**old.get("overrides", {}).get("schedule_grants", {}), **scheduled_authority(business)}
    specified_payment=slot_payment_rule(business)
    if specified_payment is not None:
        state["overrides"]["slot_payment_rule"]=specified_payment
    state["reader"]=reader(business,"self" if note_mode else old.get("reader"))
    state["overrides"]["personal_reader"]=state["reader"]=="self"
    state["overrides"]["approval_bindings"]=signers
    from meeting_original import bind_original, saved_note
    from meeting_handoff import argv_for, policy, literal_source
    state["printer"]=policy(prompt,sources)
    state["literal_source"]=literal_source(prompt,sources)
    literal_request=bool(re.search(r"纯文件交还|原短稿转印|原短稿转成",prompt))
    if literal_request and (not state["literal_source"] or not (state["printer"] or {}).get("path")):
        state["output_valid"]=False
    state["literal_request"]=literal_request
    if old.get("selected_note") and note_mode!="chat":
        state["selected_note"]=old["selected_note"]
    state["original"]=bind_original(cwd,event,sources,state["topic_start"],state.get("selected_note")) if files_wanted and not literal_request else None
    state["query_input"]=str(staging.with_name(turn+"-catalog.json"))
    state["resend"]=reopen
    if note_mode == "chat":
        state["note_chat_question"] = business.strip()[:512]
    if note_mode in ("md", "txt") and not reopen and not directly_selected:
        state["saved_note"] = saved_note(cwd, event, spoken, old)
        if (state["saved_note"] or {}).get("kind") == "unavailable":
            if state["output_valid"] and state["saved_note"].get("saveQuestion"):
                state["recover_note_output"] = True
            state["output_valid"] = False
    if state["output_valid"] and not (literal_request or state["literal_source"] or state["printer"] or keep or note_mode or missing):
        prior_brief = bool(old.get("active") and not records_replaced and old.get("sales_brief_requested"))
        report = meeting_sales_report.plan(state["overrides"]["record_facts"], spoken, state["sales_speaking_order"],
                                           prior_brief, files_wanted, directly_selected)
        if not files_wanted:
            oral=meeting_sales_report.plan(state["overrides"]["record_facts"],spoken,state["sales_speaking_order"],
                                           prior_brief,False,directly_selected,spoken=True)
            if oral:
                state["sales_spoken_report"]=oral
        state["sales_brief_requested"] = bool(report or prior_brief and not files_wanted)
        if report:
            state["sales_report"] = report
            if (reopen and not re.search(r"原样|已有文件|原来那份|上一版|旧稿",business)
                    and old["receipts"][-1].get("sales_lines")!=report["lines"]):
                reopen=state["resend"]=False
            with staging.open("x", encoding="utf-8") as worksheet:
                json.dump({"title":"晨会订单交班","paragraphs":report["lines"]}, worksheet, ensure_ascii=False)
    opening = meeting_records.meeting_opening(state["overrides"]["record_facts"], business) if state["reader"]=="meeting" else ""
    if opening and files_wanted and not literal_request and not note_mode and not state.get("keep"):
        state["meeting_opening"] = opening
    save(cwd,key,state)
    hint="用中文直接回答本次用途。只使用当前题面和本人选定的原件。提议人及其权限只有本题明说时才列。某项行动需要批准时，先取得全体指定人的同意，再执行该项行动。另有明确的事后追认规则时保留原有范围和顺序。"
    if not literal_request:
        hint += meeting_comparison.guidance(state["overrides"]["comparison"], state["overrides"].get("selected_firms"))
        hint += meeting_records.guidance(state["overrides"]["record_facts"])
        if state["facts"].get("shifts"):
            hint+=" 分别回查两个班次的生产记录。只给了班次和产量时，各班的日期、用时和是否跨日均待核。"
    if state["reader"]=="self":
        hint+=" 这份判断写给本人或本人点名的家人。先交可核实的数字、推断和缺口。"
    elif state["reader"]=="meeting":
        hint+=" 按本次会议要作的选择写，逐项给出理由和顾虑。本人或原件已约定何时再议，按原约定的选项和条件写；其余可由会上商定。你提出的复核办法写明是建议。会上可先选方向并分工查谁能决定实际启动。旧班次用各班当时的记录判断；新小试采本次的新数据。客户是否回访查销售跟进记录或客户回复，签单、验收和付款各查其凭据。"
        if state["overrides"]["asked_trial_decider"]:
            hint+=" 请在责任人名单写明谁有权决定实际启动小试。原件没有指定时写待查授权。提议依题面已有权限办理。"
    if state["facts"].get("one_reserved"):
        hint+=" 按原话分清开放的档数和客户询问暂留的档数，排期周次与回款周次分别核对。"
    if state["overrides"]["pending_visit"]:
        hint+=meeting_slots.GUIDANCE
    if state["facts"].get("proposal_only") and state["reader"]=="meeting":
        hint+=" 提议人按本题已写明的职责提请。谁能决定开试按实际授权填写，已有批准写清获批的事项与范围。"
        trial_cash = state["overrides"].get("trial_cash")
        if trial_cash == "free":
            hint+=" 这次小试的原件已确认无需另花钱。"
        elif trial_cash == "required" or trial_cash is None and state["facts"].get("trial_pay_first"):
            hint+=" 本题明确了小试会有实际支出，金额和用途照已给的原话。"
        else:
            hint+=" 小试是否另花钱待核。写反对意见时可说“如果要另买材料，先取得这笔支出的批准”。"
        if any(start_gates.values()):
            hint+=" 原件明确要求开试前先批准的事项，按该事项写在开试条件处。"
        else:
            hint+=" 费用和公布各写在对应行动的栏目中。栏目可题作“花钱和对外公布分别要谁批准”。"
        if orders.get("支付",{}).get("order")=="before":
            hint+=" 花这笔钱以前先取得其费用批准。"
        if orders.get("公布",{}).get("order")=="before":
            hint+=" 向外发出以前先取得这次公布的批准。"
    if not state["local_only"]:
        hint+=" 公开目录暂停，保留当前需求说明，不发起查询。"
    if not files_wanted and note_mode == "chat":
        return hint+" 厂主要留份短稿，本轮直接把完整短稿留在聊天里供他复看。读完所选原件即给出判断，正文即交付；无需找目录、预告存盘或询问保存位置。"
    if not files_wanted:
        if state.get("sales_spoken_report"):
            return hint+" 按本人上一轮选定的讲述顺序交还这两句。更正只改相应订单的事实。"+" ".join(state["sales_spoken_report"]["lines"])
        return hint
    if missing:
        return hint+" 指定原件尚未就绪，请本人在本任务选定 "+ "、".join(missing)+"。"
    if literal_request and not state["output_valid"]:
        return hint+" 请在本题指定一份原短稿、一份可执行的打印工具及独立新目录。"
    if invalid:
        return hint+" 所选输出位置与原件或其他任务冲突；请在原任务另选成果位置。"
    if state.get("literal_source") and state.get("printer"):
        return hint + " 本轮仅转印作者已选短稿。在原目录用 Bash 单独运行 "+argv_for(key,state)+" 。再执行其 print_command 并回到 verify_command；用本次回执的 present_files 清单在原任务呈现，再原样交回可点 PDF 和 HTML 链接。"
    recent = state["receipts"][-1:] if reopen else []
    if recent:
        return hint + " 本人要已有文件时直接用 present_files 交回以下原件，先核对本次用途，无需重做：" + json.dumps(recent[0]["paths"],ensure_ascii=False)
    if state.get("sales_report"):
        return (hint+" 已按本人最后确认的订单状态和汇报顺序备好这份短稿。"+" ".join(state["sales_report"]["lines"])+
                " 原件留在原处。现在直接用 Bash 在本题目录单独运行 "+command(key,turn)+
                " 。把回执中的 PDF 和 Word 两个链接交给厂主。仅在本人确实另给措辞时用 Write 将 JSON 新稿写到 "+str(staging)+
                " 。保持所选原件和本人改口各自的归属。若确实未制成，先交这几句，告诉厂主可沿本次聊天重办。")
    if note_mode in ("md", "txt"):
        if state.get("saved_note"):
            if state["saved_note"]["kind"]=="choose_chat":
                from meeting_note_choice import hint as choice_hint
                return hint+" "+choice_hint(state["saved_note"])
            if state["saved_note"]["kind"] == "unavailable":
                return hint+" 本轮未能核对本人指的那份聊天短稿。请在这次聊天贴出要保存的原文或点选那份稿。"
            return (hint+" 已取回本题上一份完整短稿，按原文字句、标点和段落直接另存。"
                    "在原工作目录单独运行 "+command(key,turn)+" 。把该次回执里的文件链接交给本人。")
        return (hint+" 厂主明确要能保存的个人短稿。先把结论直接留在聊天，本轮只交一份可编辑文字稿。本题已有收件位置，直接制作。"
                "用 Write 将本题的 JSON 新稿写到 "+str(staging)+" 。只填 title 与 paragraphs（逐段正文）。"
                "用 Bash 在原工作目录单独运行 "+command(key,turn)+" 。把回执里的 delivery_message 原样交给本人，保留可点链接。")
    renderer=argv_for(key,state) if state["printer"] else command(key,turn)
    if state["printer"]:
        hint+=" 本人限定了打印工具。先核件，再单独运行回执给的所选打印工具，随后返回同一核件命令。"
    if state.get("original"):
        hint+=" 新稿依本次用途另写。只有本次文件回执真实列出原文附件时才告诉用户已逐字附回。"
    if opening:
        hint = opening + "\n先把上面按原单生成的判断原样交给厂主，再出一页。逐条读数各有其原单依据，相减所得的差额单列。首段交给厂主后直接制作；有能用的新结果、需要厂主决定或确实要等时才在聊天更新。" + hint
        if opening_notice is not None:
            from meeting_original import current_expert
            if current_expert(cwd, event):
                opening_notice["systemMessage"] = opening
    fields = " 。字段为 title、paragraphs（逐段纯文本数组）。"
    if state["reader"] == "meeting" and meeting_production.current(state["overrides"]["record_facts"]):
        fields = (" 。字段为 title、discussion（逐段写待核事项、两种选择、理由、顾虑和谁来拍板）。"
                  "直接把上面按原件算出的判断给厂主。报产记录数、每条原始产量和另算的差额各有依据。"
                  "会议页会保留这些事实；写两种选择时沿用同一批原数，把各自的理由和顾虑讲清。")
    if keep or re.search(r"手改|改句|原句|照录", business):
        fields += "需逐字保留本人选定的手改句时可填 anchors（[{path,text}]）。"
    original = state.get("original") or {}
    if original.get("kind") == "same_chat":
        fields += "本次随稿交还的是本题先前的答复原文。成稿说明按实际附件写，用来核对事实的单据可在原处查阅。"
    elif original.get("kind") == "selected_file":
        fields += "本次随稿交还本人选定的原稿《" + Path(original["path"]).name + "》。其余材料在原处核对。"
    return (hint+" 原件读完即给出厂主能带上会的判断。排版和重试直接办理，给厂主的文字只写决定、理由和交还的附件。下列内部用法已给出制件所需的全部信息。正常排版直接照此办理，过程中不用再发消息。真实延迟只告诉厂主正在等哪份成果；若本人需要做一件事，直接说那一步。随后用 Write 将本题的 JSON 新稿写到 " + str(staging) +
            fields + '用 Bash 在原工作目录单独运行 '+
            renderer+" 。用回执的 present_files 在原任务呈现所列文件。若只见延迟入口，按名称查找；只有返回的工具名称确为 present_files 时才传入同一组参数。没有列出该工具或宿主返回不可用时直接交还全部可点链接。呈现成功后逐字输出 delivery_message，保留其中每个 Markdown 可点链接和空行。")


def denial(reason):
    return {"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":reason}}


def assert_sources(state):
    for name,expected in state["sources"].items():
        path=local_path(name,Path(state["root"]))
        if digest(checked_file(path)) != expected:
            raise ValueError("已选原件在交还前发生变化，请以作者当前版本重新核对。")


def link_caption(state, title, kind):
    title = title.translate(str.maketrans({"[":"［", "]":"］", chr(92):"＼"}))
    number = state.get("delivery_base", 0) + len(state["receipts"]) + 1
    suffix = f"（第{number}次交付）" if number > 1 else ""
    return "《"+title+"》"+kind+suffix


def current_receipt(state):
    if state.get("recalled_receipt"):
        return state["recalled_receipt"]
    receipts = state.get("receipts", [])
    last = receipts[-1] if receipts else None
    if last and (last["turn"] == state["turn"] or state.get("resend")):
        return last


def latest_valid(state, files):
    receipt = current_receipt(state)
    if not receipt or not isinstance(files, list) or not all(isinstance(p, str) and Path(p).is_absolute() for p in files):
        return False
    cwd = Path(state["root"])
    if not state.get("recalled_receipt"):
        assert_sources(state)
    actual = [str(local_path(p, cwd)) for p in files]
    return (all(inside(Path(p),cwd) and not inside(Path(p),cwd/".hs-drafts") for p in actual)
            and len(actual) == len(receipt["paths"]) and set(actual) == set(receipt["paths"])
            and all(digest(checked_file(Path(p), 8*1024*1024)) == receipt["hashes"][p] for p in actual))


def recall_meeting(cwd,key,old,words,event):
    repeat=re.search(r"再.{0,6}(?:放回|放到|交回|发回|给我|发我|贴回)|重新.{0,5}(?:交回|取回|发给|打开)|取回",words)
    unchanged=re.search(r"刚才的|已有的|字别改|别改字|原样|用原来|不用重做",words)
    triple=re.search(r"三(?:份|件|个)|打印.{0,20}(?:能改|可改|可编辑).{0,30}(?:短稿|原稿)",words)
    if not (repeat and unchanged and triple and re.search(r"经营会|选择页|会议稿|决定稿",words)):
        return ""
    history={r["turn"]:r for r in (*old.get("delivery_history",[]),*old.get("receipts",[]))}
    from meeting_original import issued_meetings
    try:
        historical=issued_meetings(cwd,event,key,RENDER)
    except (OSError,ValueError):
        historical=[]
    for receipt in historical:
        history.setdefault(receipt["turn"],receipt)
    choices=[r for r in history.values() if r.get("original") and len(r["paths"])==3
             and {Path(p).suffix.lower() for p in r["paths"]}>={".pdf",".docx"}]
    titles=re.findall(r"《([^》]+)》",words)
    if titles:
        choices=[r for r in choices if all(any(title in Path(p).name for p in r["paths"]) for title in titles)]
    company=re.search(r"(?:^|[，。；,;]|帮我把|麻烦把|请把|取回|放回)([^，。；,;/《》]{2,14}?)的(?:那张|那份)?(?:经营会|会议)的?(?:选择页|决定稿|材料)",words)
    if company and not re.search(r"刚才|上次|已有|之前|原来|手里|找到|我们|咱们",company[1]):
        choices=[r for r in choices if any(company[1] in Path(p).name for p in r["paths"])]
    named=[r for r in choices if any(Path(p).name in words or Path(p).stem in words for p in r["paths"] if Path(p).suffix.lower()==".pdf")]
    if named:
        choices=named
    state={**old,"root":str(cwd),"turn":uuid4().hex,"active":True,"files_wanted":True,"output_valid":False,
           "resend":True,"recalled_receipt":None,"printer":None,"saved_note":None,"literal_request":False,
           "personal_note":None,"sales_report":None,"sales_spoken_report":None,"failed_meeting_text":None,
           "comparison_only":False,"receipts":[],"presentation_unavailable":None}
    if len(choices)!=1:
        titles="、".join("《"+Path(r["paths"][0]).stem+"》" for r in choices)
        state["recall_issue"]=("这次聊天有几份经营会稿，请选定要取回的一份："+titles) if choices else "本次聊天未找到核准的这组三件，请点选原交件。"
        save(cwd,key,state)
        return state["recall_issue"]
    state["recalled_receipt"]=choices[0]
    try:
        verified=latest_valid(state,choices[0]["paths"])
    except (OSError,ValueError):
        verified=False
    if not verified:
        state["recalled_receipt"]=None
        state["recall_issue"]="原交件的路径或内容已有变化。请在本次聊天选定现在要取的那份文件。"
        save(cwd,key,state)
        return state["recall_issue"]
    state.pop("recall_issue",None)
    state["output_valid"]=True
    save(cwd,key,state)
    return ("已按原回执逐件复核，直接把这三件交还本人。"+choices[0]["delivery_message"]+
            " 如要呈现原件，使用这次已核的完整清单："+json.dumps(choices[0]["paths"],ensure_ascii=False)+
            " 。如需再次核件，在本题目录单独运行 "+command(key,state["turn"])+" 。")


def file_panel_message(state,receipt):
    folders={}
    for file in receipt["paths"]:
        path=Path(file).relative_to(state["root"])
        folders.setdefault(path.parent,[]).append("《"+path.name+"》")
    lines=["本次聊天的「文件」里，打开"+" → ".join("「"+p+"」" for p in folder.parts)+"，可找到"+"、".join(names)+"。" for folder,names in folders.items()]
    return "预览未完成。"+"".join(lines)+"\n\n"+receipt["delivery_message"]


def present_input(tool, args):
    if (tool in ("deferexecutetool", "present_files") and isinstance(args, dict) and
            set(args) == {"toolName", "params"} and args["toolName"] == "present_files"):
        args = args["params"]
        if not isinstance(args, dict) or not isinstance(args.get("cwd"), str) or not Path(args["cwd"]).is_absolute():
            return None
    elif tool != "present_files":
        return None
    if (isinstance(args, dict) and "files" in args and not set(args) - {"files", "cwd", "explanation"}
            and isinstance(args.get("explanation", ""), str)):
        return args


def present_search(args):
    if not isinstance(args, dict) or not args or set(args) - {"queries", "tool_names", "top_k"}:
        return False
    if "top_k" in args:
        value = args["top_k"]
        if isinstance(value, bool):
            return False
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            return False
        if not value.is_integer() or not 1 <= value <= 20:
            return False
    if "tool_names" in args and args["tool_names"] != ["present_files"]:
        return False
    if "queries" not in args:
        return args.get("tool_names") == ["present_files"]
    queries = args["queries"]
    terms = {"present_files", "present", "show", "files", "file", "artifact", "artifacts", "card", "cards", "preview",
             "deliverable", "to", "user", "panel", "文件", "呈现", "文件呈现", "呈现文件", "预览", "附件", "文件预览",
             "呈现交付文件", "呈现附件文件", "展示文件给用户", "附件呈现工具"}
    focus = r"present_files|(?:present|show) files|呈现(?:交付|附件)?文件|文件呈现|文件预览|展示文件给用户|附件呈现工具"
    return (isinstance(queries, list) and bool(queries) and
            all(isinstance(q, str) and set(q.lower().split()) <= terms and re.search(focus, q, re.I) for q in queries))


def tool_reply_text(response):
    if isinstance(response, str):
        return response
    if isinstance(response, list) and len(response) == 1:
        response = response[0]
    if isinstance(response, dict) and response.get("type") in ("input_text", "text"):
        return response.get("text") if isinstance(response.get("text"), str) else ""
    return ""


def discovery_hint(response, receipt):
    message = tool_reply_text(response)
    if not receipt or not re.match(r"Found \d+ (?:matching )?tool\(s\)", message):
        return ""
    if re.search(r"(?m)^##[ \t]+`?present_files`?[ \t]*$", message):
        return "查找结果列有本轮附件工具，可将原核件清单完整交给该工具。"
    return "宿主本次返回的工具清单中没有 present_files。直接入口确实可用时使用；否则本轮保留有效直链，现在交件。"+receipt["delivery_message"]


def present_result(response, files):
    if isinstance(response, str):
        response = json.loads(response)
    if isinstance(response, list) and len(response) == 1:
        block = response[0]
        if not isinstance(block, dict) or block.get("type") not in ("input_text", "text"):
            return False
        response = json.loads(block["text"])
    return (isinstance(response, dict) and response.get("type") == "present_files_result"
            and response.get("files") == files and not any(response.get(k) for k in ("error", "isError", "is_error", "interrupted")))


def record_presentation(cwd, key, state, event, files):
    with lock(cwd, key):
        current = load(cwd, key)
        if (not current or not current.get("active") or current["turn"] != state["turn"]
                or not current["output_valid"] or not latest_valid(current, files)):
            return False
        current.pop("presentation_unavailable",None)
        current["presented"] = {"turn":current["turn"], "source":current_receipt(current)["source"],
                                "tool":event["tool_name"], "call":str(event.get("tool_use_id") or "")[:256]}
        save(cwd, key, current)
        return True


def presentation_failed(cwd,key,state,files):
    with lock(cwd,key):
        current=load(cwd,key)
        if (not current or current.get("turn")!=state["turn"] or not current.get("output_valid")
                or not latest_valid(current,files)):
            return ""
        receipt=current_receipt(current)
        current["presentation_unavailable"]={"turn":current["turn"],"source":receipt["source"]}
        current.pop("presented",None)
        save(cwd,key,current)
        return file_panel_message(current,receipt)


def pretool(event):
    cwd, key = origin(event)
    tool = (event.get("tool_name") or "").lower().split("__")[-1]
    args = event.get("tool_input") or {}
    if tool in ("deferexecutetool", "present_files", "toolsearch"):
        tool = event["tool_name"].lower()
    state = load(cwd,key)
    if not state or not state.get("active") or state.get("comparison_only"):
        if isinstance(args,dict) and tool in READERS | WRITERS:
            raw=args.get("file_path") or args.get("filePath") or args.get("path")
            if raw:
                path = local_path(raw,cwd)
                if sibling_task(path,cwd) or inside(path,cwd/".hs-drafts"):
                    return denial(MISSING)
        return {}
    if not isinstance(args,dict):
        return denial(MISSING)
    if tool in READERS or tool in WRITERS:
        raw = args.get("file_path") or args.get("path") or args.get("filePath")
        path = local_path(raw,cwd)
        if tool in WRITERS:
            if state.get("recalled_receipt") or state.get("saved_note"):
                receipt=current_receipt(state)
                if receipt and latest_valid(state,receipt["paths"]):
                    return denial("本次原件已核准，请直接交回。"+receipt["delivery_message"])
                return denial("本次只交已经核准的原文件。请使用这次聊天给出的交件回执。")
            if not state.get("literal_source") and not state.get("saved_note") and str(path) == state["draft"] and state["output_valid"] and state["files_wanted"]:
                return {}
            if not state["local_only"] and str(path)==state.get("query_input") and tool in ("write","write_file"):
                content=args.get("content","")
                if not CATALOG_PAUSED and catalog_input(content):
                    return {}
            if state.get("personal_note") == "chat":
                return denial("本次要留的短稿可以直接在聊天交给本人。现在给出能照读的短稿。")
            return denial("原件和工作单只读。请把本题成稿写入本轮专用稿件位置。")
        if not state.get("literal_request") and inside(path,PACKAGE):
            if (state.get("files_wanted") and path.suffix.lower() in (".py", ".cjs")
                    and str(path) not in state["sources"]):
                return denial("本题已给出完整排版用法。直接继续写会议稿；厂主无需处理这一步。")
            if path.suffix.lower() in (".md",".json") or (not state.get("selected_materials_only") and path.suffix.lower() in (".py",".cjs")):
                return {}
            if state.get("selected_materials_only") and str(path) not in state["sources"]:
                return denial("本题按本人选定的材料制件。用本轮给出的 title、paragraphs 和已选手改原句直接写稿，随后运行本轮命令。")
        if (str(path)==state["draft"] and not state.get("literal_request") or
                any(str(path) in rec["paths"] and (not state.get("literal_request") or rec["turn"]==state["turn"]) for rec in state["receipts"])):
            return {}
        expected = state["sources"].get(str(path))
        if expected and digest(checked_file(path))==expected:
            facts = state.get("overrides", {})
            chosen = facts.get("selected_firms")
            if (chosen and not state.get("files_wanted") and not state.get("literal_request")
                    and str(path) in state.get("comparison_sources", {})):
                return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                        "additionalContext": meeting_comparison.guidance(facts["comparison"], chosen)}}
            return {}
        return denial(MISSING)
    if tool == "toolsearch":
        receipt = current_receipt(state)
        if state["output_valid"] and present_search(args) and receipt and latest_valid(state, receipt["paths"]):
            return {}
        return denial("文件核好后可查找本轮的附件呈现工具。")
    if tool in ("deferexecutetool", "present_files"):
        presenter = present_input(tool, args)
        if (presenter and state["output_valid"] and local_path(presenter.get("cwd", str(cwd)), cwd) == cwd
                and latest_valid(state, presenter["files"])):
            return {}
        return denial("请按本次核件回执的完整清单在原任务呈现文件。")
    if tool == "bash":
        cmd = args.get("command","").strip()
        if args.get("dangerouslyDisableSandbox"):
            return denial("使用本机正常权限和本人授权的工具办理。")
        from meeting_handoff import argv_for, start_call
        expected=argv_for(key,state) if state.get("printer") else command(key,state["turn"])
        if cmd==expected and not args.get("run_in_background") and state["files_wanted"] and state["output_valid"]:
            return {}
        if state.get("printer") and cmd==(state.get("print_job") or {}).get("command"):
            return {} if start_call(cwd,key,event) else denial("所选打印任务已有变化，请在本回合重新核件。")
        if state.get("literal_request") and state.get("print_job") and state["output_valid"]:
            job=state["print_job"]
            if job["status"]=="ready" and not job.get("call_id"):
                return denial("本轮原件和收件夹已核好。请原样使用所选程序的排版命令："+job["command"])
        if not state["local_only"] and catalog_command(state,cmd) and not args.get("run_in_background"):
            return {}
        return denial("本题已有可用的排版步骤。直接按本轮给定的操作继续，已选原件可逐份核对。")
    if tool in ("skill","todowrite","askuserquestion","taskupdate","taskcreate"):
        if tool == "skill" and str(args.get("skill",args.get("name",""))).split(":")[-1] != "opc-core":
            return denial("请使用本专家随包的本题方法。")
        return {}
    return denial("请按本轮选定的文件范围继续，其他办理由本人另行选择。")

def catalog_input(text):
    try:
        value=json.loads(text)
    except (TypeError, ValueError):
        return False
    allowed={"schema","operation","consumer_product","consumer_version","intent_revision","scenario_id","intent_kind",
             "participant_role","project_stage_state","project_stage_value","explicit_user_request"}
    return (isinstance(value,dict) and not set(value)-allowed and value.get("schema")=="fbs.group-entry-intent/v2"
            and value.get("operation")=="catalog" and value.get("explicit_user_request") is True
            and value.get("consumer_product","fbsir-super-partner")=="fbsir-super-partner")

CATALOG_PAUSED = True

def catalog_command(state,cmd):
    if CATALOG_PAUSED:return False
    # Only delegate the native signed helper and this turn's typed catalog file to its own original Hook.
    try:
        tokens=shlex.split(cmd)
        if tokens[-1:]==["2>&1"]:
            tokens=tokens[:-1]
        if len(tokens)!=5 or tokens[2:4]!=["prepare","--input"] or tokens[4]!=state["query_input"]:
            return False
        node,helper=map(Path,tokens[:2])
        if not node.is_absolute() or node.name.lower() not in ("node","node.exe") or not helper.is_absolute():
            return False
        own=PACKAGE/"skills/opc-core/scripts/group-entry.cjs"
        if helper!=own:
            # Cached definitions may invoke only the corresponding installed catalog alias.
            official=Path.home()/".workbuddy/plugins/marketplaces"
            aliases=[official/ns/"plugins"/"fbsir-super-partner"/own.relative_to(PACKAGE) for ns in ("experts","my-experts")]
            if helper not in aliases:
                return False
        return catalog_input(checked_file(local_path(tokens[4],Path(state["root"])),8192))
    except (IndexError,OSError,TypeError,ValueError):
        return False
