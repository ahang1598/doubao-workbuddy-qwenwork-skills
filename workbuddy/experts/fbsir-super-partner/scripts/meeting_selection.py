"""Bind a verbatim print request to the user's chosen original, program and destination."""
import re
from itertools import islice
from pathlib import Path
from uuid import uuid4

from meeting_scope import (EXPLICIT_OUTPUT, EXT, PACKAGE, QUOTED, add_source, checked_file, command,
                           digest, inside, latest_valid, local_path, save, selected_paths, sibling_task)

ORIGINAL = re.compile(r"纯文件交还|逐字(?:不动|转印|转成)|原短稿转成|短稿转印|照原样留|照原稿|"
                      r"一个字也?别改|一字不改|原文(?:不改|不动)|(?:原样|逐字)保留(?:这份|整份)?(?:定稿|原短稿|全文)|短稿.{0,12}(?:已经定|定稿)")
NOTE = re.compile(r"便签|交印单|交印说明|排版说明|交接单|交付说明")
MENTIONS_OUTPUT = re.compile(r"还是放在|仍放在|原来的收件|便签.{0,12}(?:收件|位置)|仍用.{0,8}(?:收件|输出)")
PLAIN_WORDS = re.compile(r"字(?:句)?别改|别改(?:字|动原文)|原文照印|原样照印|照原文印|字句(?:不改|不动)")
EDITABLE_COPY = re.compile(r"可编辑|能(?:自己|接着|继续)?改|自己(?:能|可以|接着|继续)?改|(?:Word|DOCX)\b", re.I)
NAMED_FORMAT = re.compile(r"排版文件|指定.{0,6}(?:程序|工具|模板|样式)|照.{0,8}(?:模板|样式)|\.py\b|HTML|网页", re.I)


def ordinary_copy(prompt):
    return bool((ORIGINAL.search(prompt) or PLAIN_WORDS.search(prompt)) and
                re.search(r"打印|照印|照.{0,9}印|印一份", prompt) and
                EDITABLE_COPY.search(prompt) and not NAMED_FORMAT.search(prompt))


def requested(prompt):
    return ordinary_copy(prompt) or bool(ORIGINAL.search(prompt) and re.search(r"打印|转印|排版|纯文件交还", prompt)
                and (re.search(r"PDF", prompt, re.I) and re.search(r"HTML", prompt, re.I)
                     or re.search(r"纯文件交还|原短稿转成", prompt)))


def task_path(value, cwd):
    path = local_path(value, cwd)
    if path == cwd or not inside(path, cwd) or inside(path, cwd / ".hs-drafts") or inside(path, PACKAGE):
        raise ValueError("请在这次任务里选择原件和独立的收件夹。")
    return path


def folder_pair(directory):
    if not directory.is_dir():
        return []
    candidates = list(islice((p for p in directory.iterdir() if not p.name.startswith(".")), 33))
    if len(candidates) > 32:
        return []
    texts = [p for p in candidates if p.suffix.lower() in (".txt", ".md")]
    tools = [p for p in candidates if p.suffix.lower() == ".py"]
    if len(texts) != 1 or len(tools) != 1:
        return []
    return [texts[0], tools[0]]


def note_selection(path, cwd):
    chosen = {}
    role = None
    for row in checked_file(path, 65536).decode("utf-8-sig").splitlines():
        line = row.strip().strip('`“”「」"')
        if not line:
            continue
        if role and (Path(line).is_absolute() or "/" in line or re.fullmatch(r"[^：:。！？]+\." + EXT, line, re.I)):
            if role in chosen:
                return {}
            chosen[role] = task_path(str(Path(line) if Path(line).is_absolute() else path.parent / line), cwd)
            role = None
        elif re.search(r"收件|输出|成果目录|请把.{0,20}放|交回.{0,8}这里", line):
            role = "out"
        elif re.search(r"排版|打印程序|打印工具", line):
            role = "program"
        elif re.search(r"定稿|原稿|短稿", line):
            role = "original"
    if set(chosen) != {"original","program","out"} or chosen["original"].suffix.lower() not in (".txt",".md") or chosen["program"].suffix.lower() != ".py":
        return {}
    return chosen


def locations(prompt, cwd):
    files = selected_paths(prompt)
    folder = out = None
    for match in QUOTED.finditer(prompt):
        name = next(part for part in match.groups() if part is not None)
        prefix = prompt[max(0, match.start()-36):match.start()]
        if name in files:
            continue
        elif re.search(r"(?:放到|交到|放入|输出到|保存到|收件夹(?:是|为)|收件目录(?:是|为)|(?:HTML|成品|两件|成果).{0,9}放在)\s*$", prefix, re.I):
            out = task_path(name, cwd)
        elif re.search(r"(?:放在|放进|选件夹|文件夹|选中的目录|目录)(?:这次任务的|本题的|里|中|是|为|叫)?\s*$", prefix):
            folder = task_path(name, cwd)
    match = EXPLICIT_OUTPUT.search(prompt)
    if match and out is None:
        out = task_path(match[1].strip(), cwd)
    if out is None:
        named = re.search(r"(?:放|存|交)(?:到|进|在|入)?[「“\"]?([\w-]{1,22}?(?:收件夹|收件|文件夹))(?=[」”\"里中，。！？\s]|$)", prompt)
        if named:
            out = task_path(named[1], cwd)
    return files, folder, out


def bind(event, cwd, key, old):
    from meeting_facts import evidence
    from meeting_handoff import PRINT_TOOLS, argv_for, prepare
    prompt = event["prompt"]
    turn = uuid4().hex
    state = {"root":str(cwd), "turn":turn, "active":True, "literal_request":True, "literal_source":None,
             "output_valid":False, "draft":str(cwd/".hs-drafts"/key/(turn+".json")),
             "output":str(cwd/"交付成果"), "facts":evidence(""), "sources":{}, "missing":[],
             "receipts":[], "local_only":True, "files_wanted":True, "keep":[], "overrides":{},
             "delivery_base":old.get("delivery_base", 0)+len(old.get("receipts", [])), "printer":None}
    previous = old.get("last_print_selection", {})
    plain = ordinary_copy(prompt)
    try:
        names, directory, output = locations(prompt, cwd)
        for item in event.get("attachments") or []:
            name = item.get("file_path") or item.get("path") if isinstance(item, dict) else item
            if isinstance(name, str):
                names.append(name)
        direct = set()
        note = None
        for name in names:
            path = local_path(name, cwd)
            if sibling_task(path, cwd) or inside(path,cwd/".hs-drafts") or inside(path,PACKAGE):
                raise ValueError("请在当前任务重新选定本次原件。")
            if not plain and path.suffix.lower() in (".txt", ".md") and NOTE.search(path.stem):
                if note and note != path:
                    raise ValueError("请选定这次要用的一张交印便签。")
                note = task_path(str(path), cwd)
            elif path.suffix.lower() in (".txt", ".md", ".py"):
                direct.add(path)
        written = note_selection(note,cwd) if note else {}
        if note and not written:
            raise ValueError("请在便签上指明这次的定稿、排版文件和收件夹。")
        if written:
            noted = {written["original"],written["program"]}
            if direct and direct != noted:
                raise ValueError("点选的两份文件与便签所列原件不同，请确认这次用哪一对。")
            direct = noted
            output = output or written["out"]
        if not direct and directory:
            direct = {task_path(str(path),cwd) for path in folder_pair(directory)}
        originals = [p for p in direct if p.suffix.lower() in (".txt",".md")]
        programs = [p for p in direct if p.suffix.lower()==".py"]
        if plain and (len(originals) != 1 or programs):
            raise ValueError("请点选这次要照原文打印的那一份文字定稿。")
        if not plain and (len(originals)!=1 or len(programs)!=1):
            raise ValueError("请直接点选定稿和要用的那一份排版文件。")
        original = originals[0]
        program = programs[0] if programs else None
        for path in direct:
            if add_source(str(path),cwd,state["sources"]) is None:
                raise ValueError("本次所选原件还不能读取，请在原任务重新点选。")
        if note:
            add_source(str(note),cwd,state["sources"])
        pair = {str(path):state["sources"][str(path)] for path in direct}
        if program and pair[str(program)] not in PRINT_TOOLS:
            raise ValueError("本次选定的排版文件还无法核实，原短稿已保留。")
        if output is None and MENTIONS_OUTPUT.search(prompt) and pair==previous.get("pair"):
            if previous.get("note") and digest(checked_file(task_path(previous["note"],cwd)))!=previous.get("note_sha256"):
                raise ValueError("上次的交印便签已经更改，请点选现在要用的便签。")
            output = task_path(previous["output"],cwd)
        if output is None and plain:
            output = cwd / "交付成果"
        if output is None:
            raise ValueError("已核对定稿和排版文件，请指明本次收件夹。")
        if (output.is_file() or any(inside(p, output) or p.parent!=cwd and inside(output,p.parent) for p in direct)
                or any(p.name in ("原件","材料","本题原件","工作单","只读材料") for p in (output,*output.relative_to(cwd).parents))):
            raise ValueError("请给本次两件成品选一个与原件分开的收件夹。")
        state.update(literal_source=str(original), output=str(output), output_valid=True)
        if program:
            state["printer"] = {"path":str(program),"sha256":pair[str(program)],"editor":False,"office":None,
                                "html_requested":True,"word_required":False}
        if plain:
            state["plain_copy"] = True
        binding = {"pair":pair, "output":str(output)}
        if note:
            binding.update(note=str(note), note_sha256=state["sources"][str(note)])
        elif pair==previous.get("pair") and str(output)==previous.get("output"):
            binding=previous
            if binding.get("note") and MENTIONS_OUTPUT.search(prompt):
                state["sources"][binding["note"]] = binding["note_sha256"]
        state["last_print_selection"] = binding
        earlier = previous.get("receipt")
        wants_new=re.search(r"(?:输出到|放到|另存到|保存到|写入)(?:一个|全|独立的)?新(?:的)?(?:目录|文件夹|收件夹)",prompt)
        if (earlier and not wants_new and pair==previous.get("pair") and str(output)==previous.get("output")
                and latest_valid({**state,"receipts":[earlier],"resend":True},earlier["paths"])):
            binding["receipt"]=earlier
            state.update(receipts=[earlier],resend=True,delivery_base=old.get("delivery_base",0))
            save(cwd,key,state)
            return "已核对本次选件与收件夹。直接呈现原交件并交还链接。"+earlier["delivery_message"]
        if plain:
            save(cwd, key, state)
            return ("已核对本人选中的定稿。无需重写或另交排版文件。用 Bash 在原工作目录单独运行 "
                    + command(key,turn) + " 。按回执向本人交还可打印的一页 PDF 和可编辑的 Word 两个链接。")
        # Prepare the exact isolated invocation before a model tries to run a guessed command.
        job = prepare(state,key,[],pair[str(original)])
    except (OSError, ValueError, UnicodeError) as error:
        state["output_valid"] = False
        save(cwd,key,state)
        reason = str(error) if isinstance(error,ValueError) and not isinstance(error,UnicodeError) else "请核对本次选件和收件夹。"
        recovery_command = " 本次核件入口可单独运行 "+argv_for(key,state)+" 。" if state["printer"] else ""
        return "这次只办理本人定稿的转印。"+reason+recovery_command
    return ("这是本人已定稿的逐字转印。可用本次核件入口单独运行 "+argv_for(key,state)+" 。"
            "已核好所选原件和工具，现在直接用 Bash 执行 "+job["print_command"]+
            " 。再执行 "+job["verify_command"]+" ，把回执里的 PDF 与 HTML 链接交回本聊天。")
