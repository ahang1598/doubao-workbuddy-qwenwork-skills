"""Return a verified PDF and editable Word document inside the original task."""
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import quote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from meeting_original import customer_text, retained, check_returned_sources, INTERNAL_REPLY
from meeting_facts import evidence, merged, validate
import meeting_comparison
import meeting_approval
import meeting_records
import meeting_sales_report
import meeting_production
import meeting_start
from meeting_context import approval_bindings, trial_requirements, discussion_terms, slot_payment_rule, scheduled_authority, check_meeting_roles, named_trial_decider, scheduling_conditions
from meeting_scope import PACKAGE, assert_sources, checked_file, digest, inside, key_for, latest_valid, link_caption, load, local_path, lock, save

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MARKED_LINE = re.compile(r"(?:<!--[^\n]*作者手改[^\n]*?-->\s*\n[ \t]*|(?:【作者手改】|作者手改(?:原句)?[：:])[ \t]*)([^\n\r]+)")


def select_python():
    if importlib.util.find_spec("pypdf"):
        return sys.executable
    versions = Path.home()/".workbuddy/binaries/python/versions"
    install = versions/"current"
    if install.is_file():
        version = install.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,3}(?:-[0-9]+)?",version):
            return sys.executable
        install = versions/version
    for local in (install/"bin/python3", install/"python.exe", install/"python/python.exe"):
        if local.is_file():
            return str(local)
    return sys.executable


def editable(paragraphs, destination, *, verbatim=False):
    script = PACKAGE / "skills/opc-core/scripts/opc-docx.cjs"
    node = shutil.which("node")
    if not node:
        raise ValueError("本机未找到生成可编辑 Word 稿所需的 Node。")
    args = [node, str(script)]
    if verbatim:
        args.append("--verbatim")
    result = subprocess.run(args,input=json.dumps(paragraphs,ensure_ascii=False).encode(),
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=True)
    destination.write_bytes(result.stdout)
    with ZipFile(destination) as archive:
        if archive.testzip():
            raise ValueError("Word 文件未能完整读回。")
        body = ET.fromstring(archive.read("word/document.xml")).find(W+"body")
        readback = ["".join(t.text or "" for t in p.iter(W+"t")) for p in body.findall(W+"p")]
        if readback != paragraphs:
            raise ValueError("Word 文件的逐段文字与这次成稿有差异。")


def system_print(paragraphs):
    # An isolated profile keeps a user's open documents and active app untouched.
    root = Path.cwd()
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office and os.name == "nt":
        for folder in ("ProgramFiles","ProgramFiles(x86)"):
            exe = Path(os.environ.get(folder,""))/"LibreOffice/program/soffice.exe"
            if exe.is_file():
                office = str(exe)
                break
    if office:
        subprocess.run([office,"-env:UserInstallation="+(root/"profile").as_uri(),"--headless",
                        "--convert-to","pdf","--outdir",str(root),str(root/"document.docx")],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        return "word_document"
    browser = shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("msedge")
    if os.name == "nt" and not browser:
        for folder in ("ProgramFiles(x86)","ProgramFiles"):
            exe = Path(os.environ.get(folder,""))/"Microsoft/Edge/Application/msedge.exe"
            if exe.is_file():
                browser = str(exe)
                break
    if not browser:
        raise ValueError("本机未找到可用的 PDF 排版程序，可在原任务保留稿件并重试。")
    body = "".join("<p>"+html.escape(p)+"</p>" for p in paragraphs[1:])
    preview = root/"print.html"
    preview.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>@page{size:A4;margin:25.4mm}'
                       'body{margin:0;font:12pt/17pt "Microsoft YaHei","PingFang SC",sans-serif}h1{font-size:18pt}p{margin:0 0 5pt;white-space:pre-wrap}'
                       '</style><h1>'+html.escape(paragraphs[0])+'</h1>'+body+'</html>',encoding="utf-8")
    from meeting_browser_print import wait_for_page
    with TemporaryDirectory(prefix="wb-meeting-print-", ignore_cleanup_errors=True) as profile:
        wait_for_page([browser,"--headless","--disable-gpu","--disable-extensions","--disable-background-networking",
                       "--no-first-run","--no-default-browser-check","--no-pdf-header-footer",
                       "--user-data-dir="+profile,"--print-to-pdf="+str(root/"document.pdf"),preview.as_uri()],
                      root/"document.pdf",paragraphs)
    return "browser_html"


def pdf_worker(paragraphs):
    from pypdf import PdfReader
    root = Path.cwd()
    pdf = root/"document.pdf"
    content = "\n".join(paragraphs)
    if sys.platform == "darwin":
        import meeting_macos
        from meeting_pdf_text import restore
        original = root/"typeset.pdf"
        meeting_macos.draw(paragraphs,original)
        count = meeting_macos.printed_pages(original)
        if count != 1:
            raise ValueError(f"普通字号实排 {count} 页。请另拟会议短稿，保留长稿和手改原句。")
        restore(content,original,pdf)
        source = "macos_text"
    else:
        source = system_print(paragraphs)
    reader = PdfReader(pdf)
    if len(reader.pages)!=1:
        raise ValueError(f"普通字号实排 {len(reader.pages)} 页。请精简会议短稿，长稿和原件保留。")
    page = reader.pages[0]
    if abs(float(page.mediabox.width)-595.28)>2 or abs(float(page.mediabox.height)-841.89)>2:
        raise ValueError("实际 PDF 纸张与本次 A4 要求不符。")
    if "".join(page.extract_text().split())!="".join(content.split()):
        raise ValueError("PDF 逐字核对未通过，先在原任务保留稿件。")
    return source


def source_text(path,state):
    label = str(local_path(path,Path(state["root"])))
    expected = state["sources"].get(label)
    if not expected:
        raise ValueError("本题未选定这份原件，无法借用同名文件。")
    data = checked_file(Path(label))
    if digest(data) != expected:
        raise ValueError("原件已有手改，请重新选定当前版再交还。")
    return data.decode("utf-8-sig")


def content_for(state, payload):
    if state.get("missing"):
        raise ValueError("本次指定的原件尚未就绪，请先确认要用的那一份。")
    spec = json.loads(payload)
    if (not isinstance(spec,dict) or set(spec)-{"title","paragraphs","discussion","anchors","fact_sources"}
            or ("paragraphs" in spec) == ("discussion" in spec)):
        raise ValueError("请填写本题标题与逐段正文。")
    title, paragraphs = spec.get("title"),spec.get("discussion",spec.get("paragraphs"))
    if isinstance(paragraphs,str) and "discussion" in spec:
        paragraphs=[line for line in paragraphs.replace("\r\n","\n").split("\n") if line.strip()]
    if not isinstance(title,str) or not 1<=len(title.strip())<=100 or not isinstance(paragraphs,list) or not 1<=len(paragraphs)<=200:
        raise ValueError("会议稿需要标题和正文。")
    rows = [title,*paragraphs]
    if any(not isinstance(s,str) or not s.strip() or re.search(r"[\x00-\x1f\x7f]",s) for s in rows):
        raise ValueError("每个段落请单列为一项，保留原句。")
    body = "\n".join(rows)
    if not customer_text(body) or INTERNAL_REPLY.search(body):
        raise ValueError("会议稿含有与经营问题无关的运行提示，请只保留给读者的正文。")
    check_returned_sources(body, state.get("original"))
    facts = state["facts"]
    bindings=dict(state.get("overrides",{}).get("approval_bindings",{}))
    given = spec.get("fact_sources",[])
    if not isinstance(given,list) or len(given)>32:
        raise ValueError("请逐份指定本题原始事实材料。")
    comparisons = []
    other_originals = []
    trial_terms = {}
    start_gates = {}
    trial_cash = None
    debate_terms = {}
    approval_order = {}
    record_decider=None
    schedule_grants = {}
    conditions={}
    slot_payment = None
    for selected in given:
        if not isinstance(selected,str) or re.search(r"工作单|方法|首答|手改|旧稿|底稿|模板|范围|清单|说明",Path(selected).stem):
            raise ValueError("请用原始业务记录核事实，手改稿单独核原句。")
        source=source_text(selected,state)
        facts=merged(facts,evidence(source))
        bindings.update(approval_bindings(source))
        trial_terms.update(trial_requirements(source))
        start_gates.update(meeting_start.requirements(source))
        for amount_status in meeting_start.cash_claims(source):
            trial_cash = amount_status
        debate_terms.update(discussion_terms(source))
        approval_order.update(meeting_approval.timing(source))
        record_decider=named_trial_decider(source) or record_decider
        schedule_grants.update(scheduled_authority(source))
        conditions.update(scheduling_conditions(source))
        stated=slot_payment_rule(source)
        if stated is not None:
            slot_payment=stated
        if state.get("comparison_sources", {}).get(selected) != state["sources"].get(selected):
            comparisons.append(meeting_comparison.evidence(source))
            other_originals.append(source)
    comparison = {**state.get("overrides", {}).get("comparison", {}), **meeting_comparison.from_records(comparisons),
                  **state.get("turn_comparison", {})}
    combined={**facts,**state.get("overrides",{}),"approval_bindings":bindings,"comparison":comparison,
                   "schedule_grants":{**schedule_grants, **state.get("overrides", {}).get("schedule_grants", {})},
                   "discussion_terms":{**debate_terms, **state.get("overrides", {}).get("discussion_terms", {})},
                   "approval_order":{**approval_order, **state.get("overrides", {}).get("approval_order", {})},
                   "slot_payment_rule":state.get("overrides", {}).get("slot_payment_rule",slot_payment),
                   "trial_requirements":{**trial_terms, **state.get("overrides", {}).get("trial_requirements", {})}}
    combined["trial_decider"]=state.get("overrides",{}).get("trial_decider") or record_decider
    combined["scheduling_conditions"]={**conditions,**state.get("overrides",{}).get("scheduling_conditions",{})}
    combined["start_action_gates"] = {**start_gates, **state.get("overrides",{}).get("start_action_gates",{})}
    if trial_cash is not None:
        combined.setdefault("trial_cash", trial_cash)
    if other_originals:
        extra = meeting_records.collect({}, other_originals, "")
        for owner, facts_seen in combined.get("record_facts", {}).items():
            extra[owner] = meeting_records.apply_claims(extra.get(owner, {}), facts_seen.items())
        combined["record_facts"] = extra
    report=state.get("sales_report")
    if report and not (spec.get("anchors") or state.get("keep")):
        paragraphs=meeting_sales_report.paragraphs_for(title,paragraphs,report,combined["record_facts"][report["owner"]])
        rows=[title,*paragraphs]
        body="\n".join(rows)
    if state.get("reader")=="meeting":
        preserve = [*state.get("keep",[]), *(a.get("text","") for a in (spec.get("anchors") or []) if isinstance(a,dict))]
        combined["meeting_verbatim"]=preserve
        paragraphs=meeting_records.review_paragraphs(paragraphs,combined.get("record_facts",{}),preserve)
        if combined.get("shifts"):
            from meeting_facts import separate_trial_fields
            paragraphs=[separate_trial_fields(part,preserve) for part in paragraphs]
        rows=[title,*paragraphs]
        body="\n".join(rows)
    validate(body,combined)
    check_meeting_roles(body,combined)
    if re.search(r"(?:原底稿|首答|原稿)(?:正文|全文)?(?:[（(：:\s]*(?:首答|原文|全文))?[：:\s]*逐字保留(?:于|，未改|[）)])",body):
        attached=retained(state)
        if not attached or Path(attached[0]).suffix.lower() not in (".md",".txt") or attached[1].decode("utf-8-sig") not in body:
            raise ValueError("正文中的节选写明是节选，完整首答保存在单独的原文附件。")
    anchors = spec.get("anchors",[])
    if not isinstance(anchors,list) or len(anchors)>48:
        raise ValueError("需保留的引文请逐句选定。")
    for anchor in anchors:
        if not isinstance(anchor,dict) or not isinstance(anchor.get("text"),str) or not anchor["text"].strip():
            raise ValueError("手改原句缺少可核对的文字。")
        if anchor["text"] not in source_text(anchor.get("path"),state) or anchor["text"] not in body:
            raise ValueError("新稿未逐字保留选定手改稿的原句。")
    for phrase in state.get("keep",[]):
        if phrase not in body:
            raise ValueError("新稿缺少本人要求逐字保留的原句。")
    anchor_paths={str(local_path(a["path"],Path(state["root"]))) for a in anchors}
    preserved = [*state.get("keep", []), *(a["text"] for a in anchors)]
    for name in state["sources"]:
        if Path(name).suffix.lower() in (".md",".txt") and "手改" in Path(name).stem:
            marked = MARKED_LINE.findall(source_text(name,state))
            if not marked and name not in anchor_paths:
                raise ValueError("请从已选手改稿核准要保留的原句，并填入 anchors。")
            for phrase in marked:
                if phrase not in body:
                    raise ValueError("原件标出的作者手改句尚未逐字保留。")
            preserved.extend(marked)
    if state.get("reader") == "meeting":
        records = combined.get("record_facts", {})
        rows = [title, *meeting_production.page_paragraphs(paragraphs, records, preserved)]
        printed = "\n".join(rows)
        if any(phrase not in printed for phrase in preserved):
            raise ValueError("请把本人要照录的原句单独列段，再按所选原件排版。")
        validate(printed, combined)
        check_meeting_roles(printed, combined)
    return rows


def bound(key,turn):
    cwd = Path.cwd().resolve()
    state=load(cwd,key)
    if not state or not state["active"] or not state["files_wanted"] or not state["output_valid"] or state["turn"]!=turn:
        raise ValueError("请沿用本轮文件任务提供的排版命令。")
    session = os.environ.get("CODEBUDDY_SESSION_ID")
    if session and key_for(cwd,session)!=key:
        raise ValueError("这份稿件属于另一个任务。")
    output = local_path(state["output"],cwd)
    if (not inside(output,cwd) or output==cwd or inside(output,cwd/".hs-drafts") or
            any(inside(Path(source),output) for source in state["sources"])):
        raise ValueError("成果请另存在原任务的独立输出目录。")
    return state


def presentation(state,receipt):
    if not latest_valid({**state,"receipts":[receipt]},receipt["paths"]):
        raise ValueError("交还前文件的路径或内容已变，保留现件并另选版本。")
    notice=receipt["delivery_message"]
    answer = {"present_files":{"cwd":state["root"],"files":receipt["paths"],"explanation":notice},
            "delivery_message":notice, "sha256":receipt["hashes"],"source_unchanged":True,
            "original":receipt.get("original"), "production_method":receipt.get("method"),
            "native_presentation":"awaiting_present_files"}
    if any(Path(path).suffix.lower() == ".pdf" for path in receipt["paths"]):
        answer["pdf_pages"] = 1
    return answer


def recover(key,state,stamp):
    for receipt in reversed(state["receipts"]):
        if receipt["turn"]==state["turn"]:
            if receipt["source"]!=stamp:
                raise ValueError("同一交付版本的成稿已有改动，请另存新版。")
            return presentation(state,receipt)
    pending=state.get("pending")
    if pending and pending["turn"]==state["turn"] and Path(pending["paths"][0]).parent.exists():
        if stamp!=pending["source"]:
            raise ValueError("请先核对中断前的原稿版本。")
        answer=presentation(state,pending)
        state["receipts"].append(pending)
        if state.get("plain_copy"):
            state["last_print_selection"]["receipt"] = pending
        del state["pending"]
        save(Path(state["root"]),key,state)
        return answer
    return None


def deliver(key,turn):
    cwd = Path.cwd().resolve()
    with lock(cwd,key):
        state=bound(key,turn)
        if state.get("recalled_receipt"):
            return presentation(state,state["recalled_receipt"])
        if state.get("printer"):
            raise ValueError("本轮只接受本人指定工具的原件，请用本次核件入口。")
        original_note=state.get("saved_note")
        if original_note:
            draft=None
            if original_note.get("kind")!="same_chat":
                raise ValueError("请在本次聊天贴出要另存的那份短稿。")
            payload=original_note["text"].encode("utf-8")
            if digest(payload)!=original_note["sha256"] or len(payload)!=original_note["bytes"]:
                raise ValueError("请重新选定要另存的那份短稿。")
        else:
            draft=local_path(state["literal_source"] if state.get("plain_copy") else state["draft"], cwd)
            payload=checked_file(draft,128*1024)
        stamp=digest(payload)
        assert_sources(state)
        recovered = recover(key,state,stamp)
        if recovered:
            return recovered
    if original_note:
        rows=["自用短稿"]
    elif state.get("plain_copy"):
        text = payload.decode("utf-8-sig")
        if not text.strip() or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", text):
            raise ValueError("这份定稿没有可打印的完整文字。请点选能打开阅读的文字原稿。")
        rows = text.splitlines()
    else:
        rows=content_for(state,payload)
    output=Path(state["output"])
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".排版-",dir=output) as scratch:
        work=Path(scratch)
        note = state.get("personal_note")
        if note in ("md", "txt"):
            file = work / ("document." + note)
            file.write_bytes(payload if original_note else ("\n\n".join(rows) + "\n").encode("utf-8"))
            return finalize(key,state,draft,stamp,rows,work,[file],{"writer":"personal_note","format":note,"verbatim":bool(original_note)})
        editable(rows,work/"document.docx",verbatim=state.get("plain_copy", False))
        result=subprocess.run([select_python(),"-B","-X","utf8",str(Path(__file__).resolve()),"--typeset"],
                              input=json.dumps(rows,ensure_ascii=False),encoding="utf-8",cwd=work,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=100)
        if result.returncode:
            raise ValueError(result.stderr.strip() or "本机未生成可核对的单页 PDF。")
        source = json.loads(result.stdout)["source"]
        word_pages = None
        if source == "word_document":
            # The worker paginated this exact DOCX and checked the resulting PDF's size and text.
            word_pages = 1
        else:
            from meeting_handoff import local_office, verify_word_pages
            office = local_office()
            if office:
                verify_word_pages(work/"document.docx",rows,office,work/"Word复排")
                word_pages = 1
        return finalize(key,state,draft,stamp,rows,work,[work/"document.pdf",work/"document.docx"],
                        {"printer":"package_default", "pdf_source":source, "word_page_count_verified":word_pages})

def finalize(key,state,draft,stamp,rows,work,artifacts,method):
    cwd=Path(state["root"])
    turn=state["turn"]
    output=Path(state["output"])
    pair=work/"pair"
    pair.mkdir()
    title = next(row for row in rows if row.strip()) if state.get("plain_copy") else rows[0]
    stem=re.sub(r'[<>:"/\\|?*\x00-\x1f]'," ",title).strip(" .")[:70] or "经营决定稿"
    if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",stem,re.I):
        stem="经营决定稿 "+stem
    folder=output/("成稿-"+turn[:10])
    hashes={}
    for file in artifacts:
        name=stem+file.suffix
        data=checked_file(file,8*1024*1024)
        (pair/name).write_bytes(data)
        hashes[str(folder/name)]=digest(data)
    note = method.get("writer") == "personal_note"
    original = None if note else retained(state)
    description=None
    if note:
        notice = "这份自用短稿已留在本次任务，可以打开、保存或继续改。"
        if method.get("verbatim"):
            notice = "已将刚才那份自用短稿按原文另存，可以打开后接着改。"
        captions = ["文字稿"]
    else:
        label="Word" if artifacts[1].suffix==".docx" else "HTML"
        notice=f"一页决定稿已备好。PDF 供打印，{label} 稿可编辑。"
        captions = ["打印版 PDF", "可编辑 "+label]
        if state.get("sales_report"):
            notice=f"晨会的交班稿已排成一页。可打开 PDF 打印，也可在 {label} 里继续改。"
    if state.get("plain_copy"):
        notice="已照所选定稿排好一页。可直接打印 PDF，也可以打开 Word 修改。"
    if original:
        name,body=original
        (pair/name).write_bytes(body)
        hashes[str(folder/name)]=digest(body)
        description={"file":name,"sha256":digest(body),"bytes":len(body),"source":state["original"]["kind"]}
        notice+=f"《{name}》单独附上，文字和标点与原稿逐字一致。"
        captions.append(original[0])
    elif not note and state.get("original"):
        notice+="会议稿已另存。要附上完整原稿，还需在本题选定原文。"
    labels=[link_caption(state, title, kind) for kind in captions]
    links=["["+name+"](./"+quote(Path(path).relative_to(cwd).as_posix(),safe="/")+")" for name,path in zip(labels,hashes)]
    notice+="\n\n"+"\n\n".join(links)
    receipt={"turn":turn,"source":stamp,"paths":list(hashes),"hashes":hashes,"delivery_message":notice,
             "method":method,"original":description}
    if state.get("sales_report"):
        receipt["sales_lines"]=state["sales_report"]["lines"]
    with lock(cwd,key):
        current=bound(key,turn)
        assert_sources(current)
        checked = current["saved_note"]["text"].encode("utf-8") if draft is None else checked_file(draft,128*1024)
        if digest(checked)!=stamp:
            raise ValueError("排版时成稿发生变化，请重新核对后再交还。")
        existing=recover(key,current,stamp)
        if existing:
            return existing
        if folder.exists() or folder.is_symlink():
            raise ValueError("同名成果已存在，请为本次修订另存新版。")
        current["pending"]=receipt
        save(cwd,key,current)
        pair.rename(folder)
        return recover(key,current,stamp)


def main():
    if sys.argv[1:]==["--typeset"]:
        print(json.dumps({"source": pdf_worker(json.load(sys.stdin))}))
    elif len(sys.argv)==3 and re.fullmatch(r"[a-f0-9]{32}",sys.argv[2]):
        print(json.dumps(deliver(sys.argv[1],sys.argv[2]),ensure_ascii=False))
    else:
        raise ValueError("请使用原任务当轮提示的排版命令。")


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,ImportError,subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
