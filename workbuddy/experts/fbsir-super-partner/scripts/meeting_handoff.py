"""Verify the user's selected printer, capture its own output, and return it to this turn."""
import html as html_text
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from uuid import uuid4
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from meeting_scope import checked_file, digest, load, local_path, lock, save

# Issued plain-text/A4 printer, reviewed together with its actual CLI and output contract.
PRINT_TOOLS = {"ce04a2820300d6242f88c41808e5f26bf076cc464a060727468e2272d2c24aee",
               "fa32fb2c40862f44d107157bd55083c59093509b1e85f3ade37ef4e41c1ba725"}
EXCLUSIVE = re.compile(r"(?:只(?:能|许|可)?(?:使用|用)|仅(?:可|准|限)?(?:使用|用)|限定(?:使用|用)|唯一(?:许可|允许|指定)?(?:的)?(?:制件|排版|打印)?工具(?:是|为)?)\s*(?:(?:清单|列表|工作单|附件)(?:中|内|里|上|指定)?的?(?:工具|一页稿)|(?:这(?:个|份)|该|本题的?)?(?:打印工具|一页稿|本机编辑器)|[“`\"]?[^，。\n]{0,90}?\.py)",re.I)

def policy(prompt,sources):
    selected_names=[piece for name in sources if Path(name).suffix.lower()==".py" for piece in (name,Path(name).name)]
    named_only=any(re.search(r"(?:只(?:能|准|可)?(?:使用|用)|仅(?:使用|用)|限定(?:使用|用))\s*[`“\"]?"+re.escape(piece),prompt)
                   for piece in selected_names)
    explicit_choice=bool(selected_names and any(name in prompt for name in selected_names) and re.search(r"明确选择|点名使用|指定(?:这份|的)?(?:本机)?打印工具|不换工具",prompt))
    if not (named_only or explicit_choice or EXCLUSIVE.search(prompt)):
        return None
    options=[(n,h) for n,h in sources.items() if Path(n).suffix.lower()==".py"]
    named=[row for row in options if Path(row[0]).name in prompt]
    choices=named or options
    supported=len(choices)==1 and choices[0][1] in PRINT_TOOLS
    editor=bool(re.search(r"(?:或(?:者)?(?:用|使用)?|允许(?:用|使用)?|只用)本机编辑器",prompt))
    office=local_office() if editor else None
    editor_only=bool(re.search(r"(?:只(?:能|准)?(?:用|使用)|仅(?:用|使用))本机编辑器",prompt))
    if editor_only:
        supported=False
    return {"office":office if editor else None,"path":choices[0][0] if supported else None,"sha256":choices[0][1] if supported else None,
            "editor":editor and "不换工具" not in prompt,"html_requested":bool(re.search(r"可编辑\s*HTML|PDF\s*(?:和|与|及|\+)\s*HTML",prompt,re.I)),"word_required":bool(re.search(r"\b(?:word|docx)\b",prompt,re.I))}

def local_office():
    office=shutil.which("soffice") or shutil.which("libreoffice")
    if office:
        return office
    paths=[Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
           Path("/Applications/LibreOfficeDev.app/Contents/MacOS/soffice"),
           Path.home()/".cache/codex-runtimes/codex-primary-runtime/dependencies/native/libreoffice-headless/libreoffice/LibreOfficeDev.app/Contents/MacOS/soffice"]
    return next((str(p) for p in paths if p.is_file() and os.access(p,os.X_OK)),None)

def literal_source(prompt,sources):
    if not re.search(r"纯文件交还|逐字(?:不动|转印|转成)|原短稿转印|用它将这份原短稿转",prompt):
        return None
    names=[p for p in sources if Path(p).suffix.lower() in (".txt",".md") and p in prompt
           and not re.search(r"清单|范围|工作单",Path(p).stem)]
    return names[0] if len(names)==1 else None

def argv_for(key,state):
    helper=Path(__file__).resolve()
    return "python3 -B "+shlex.quote(str(helper))+" "+key+" "+state["turn"]

def print_call(event):
    return event.get("tool_use_id") or event.get("call_id")

def start_call(cwd,key,event):
    with lock(cwd,key):
        state=load(cwd,key)
        job=state.get("print_job") or {}
        args=event["tool_input"]
        selected=state.get("printer") or {}
        if not job or args.get("command")!=job["command"] or args.get("run_in_background") or args.get("dangerouslyDisableSandbox") or not print_call(event):
            return False
        if job.get("selected_path"):
            if digest(checked_file(local_path(job["selected_path"],cwd)))!=selected["sha256"]:
                return False
        elif not selected.get("office"):
            return False
        if job.get("call_id") or Path(job["pdf"]).exists() or digest(checked_file(local_path(job["input"],cwd)))!=job["text_sha256"]:
            return False
        if state.get("literal_request"):
            from meeting_scope import assert_sources
            assert_sources(state)
            if local_path(job["pair"], cwd).exists():
                return False
        job["call_id"]=print_call(event)
        job["started"]=time.time()
        save(cwd,key,state)
        return True

def finish_call(cwd,key,event,success):
    with lock(cwd,key):
        state=load(cwd,key)
        job=state.get("print_job") or {}
        if (not job or not job.get("call_id") or print_call(event)!=job["call_id"] or
                event.get("tool_input",{}).get("command")!=job["command"]):
            return ""
        job["status"]="printed" if success else "failed"
        if not success:
            state.setdefault("print_failures",[]).append({"call_id":job["call_id"],"method":job.get("selected_path") or "本机编辑器"})
        save(cwd,key,state)
        if success:
            return "指定工具本次已执行。现在核对它刚生成的文件，单独运行 "+argv_for(key,state)+" 。"
        return "所选工具这次未交件。沿原任务核件入口重试，先保留作者原件和已写的决定稿。"

def editor_fonts(folder):
    # A headless Mac editor can have a separate Fontconfig cache from desktop applications.
    if sys.platform!="darwin":
        return {}
    system=Path("/System/Library")
    candidates=[system/"Fonts/PingFang.ttc",*sorted((system/"AssetsV2/com_apple_MobileAsset_Font8").glob("*/AssetData/PingFang.ttc"))]
    family=next((path for path in candidates if path.is_file()),None)
    if not family:
        return {}
    fonts=folder/"share/fonts"
    fonts.mkdir(parents=True)
    (fonts/"PingFang.ttc").symlink_to(family)
    fallback=system/"Fonts/Supplemental/Arial Unicode.ttf"
    if fallback.is_file():
        (fonts/fallback.name).symlink_to(fallback)
    config=folder/"fonts.conf"
    config.write_text("<fontconfig><dir>"+html_text.escape(str(fonts))+"</dir><cachedir>"+html_text.escape(str(folder/"cache"))+"</cachedir></fontconfig>")
    return {"FONTCONFIG_FILE":str(config),"FONTCONFIG_PATH":str(folder),"SAL_FONTPATH":str(fonts),"XDG_DATA_HOME":str(folder/"share")}

def prepare(state,key,rows,stamp):
    folder=Path(state["draft"]).parent/("打印-"+uuid4().hex)
    pair=folder/"指定排印"
    choice=state["printer"]
    failures=state.get("print_failures",[])
    path=choice.get("path")
    if failures:
        if not state.get("literal_source") and choice.get("editor") and choice.get("office") and failures[-1]["method"]==path:
            path=None
        else:
            raise ValueError("所选打印方式没有生成文件。保留当前短稿和原件，可在本题明确要求后再次办理。")
    if not state.get("literal_source"):
        folder.mkdir(mode=0o700)
    if path:
        if state.get("literal_source"):
            source=local_path(state["literal_source"],Path(state["root"]))
            data=checked_file(source)
            pair=local_path(state["output"],Path(state["root"]))
            if pair.exists() or pair.is_symlink():
                raise ValueError("指定的新成果目录已经存在，请另选一个未占用的位置。")
        else:
            source=folder/"短稿.txt"
            data="\n".join(rows).encode()
        cmd=shlex.join(["python3","-I","-B",path,str(source),str(pair)])
        html=pair/"会议短稿.html"
    else:
        source=folder/"会议短稿.html"
        markup='<meta charset="utf-8"><style>@page{size:A4;margin:25.4mm}p{font:12pt/15pt sans-serif}h1{font-size:18pt}</style>'
        markup+="<h1>"+html_text.escape(rows[0])+"</h1>"+"".join("<p>"+html_text.escape(row)+"</p>" for row in rows[1:])
        data=markup.encode()
        pair.mkdir()
        settings=editor_fonts(folder)
        prefix=["/usr/bin/env",*(k+"="+v for k,v in settings.items())] if settings else []
        cmd=shlex.join([*prefix,choice["office"],"-env:UserInstallation="+(folder/"profile").as_uri(),"--headless","--convert-to","pdf",
                        "--outdir",str(pair),str(source)])
        html=source
    if not state.get("literal_source"):
        source.write_bytes(data)
    state["print_job"]={"command":cmd,"input":str(source),"pair":str(pair),"source":stamp,"text_sha256":digest(data),
                        "selected_path":path,"pdf":str(pair/"会议短稿.pdf"),"html":str(html),"status":"ready"}
    save(Path(state["root"]),key,state)
    return {"next":"run_selected_printer","print_command":cmd,"verify_command":argv_for(key,state),
            "instruction":"单独执行 print_command；工具返回后单独执行 verify_command，按核件回执呈现。"}

def validate_print(pdf,rows):
    from pypdf import PdfReader
    data=PdfReader(pdf)
    if len(data.pages)!=1:
        raise ValueError("所选工具实际打印超过一页，请保留长稿并缩短决定稿。")
    page=data.pages[0]
    expected="".join("".join(rows).split())
    text="".join(page.extract_text().split())
    if text!=expected:
        # Some Chrome CJK PDFs have alternate radical ToUnicode mappings. Reopen the
        # original PDF in an independent reader; accept only actual matching characters.
        try:
            import pypdfium2
        except ImportError:
            pass
        else:
            with pypdfium2.PdfDocument(pdf) as document:
                page_text=document[0].get_textpage()
                text="".join(page_text.get_text_bounded().split())
    if (abs(float(page.mediabox.width)-595.3)>2 or abs(float(page.mediabox.height)-841.9)>2 or text!=expected):
        raise ValueError("所选工具的 PDF 与本轮短稿未逐字对上，请核实后重试。")


def check_printed_pdf(pdf, rows):
    from meeting_files import select_python
    return subprocess.run([select_python(), "-B", "-X", "utf8", str(Path(__file__).resolve()), "--check", str(pdf)],
                          input=json.dumps(rows, ensure_ascii=False), encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}, capture_output=True, timeout=30)


def verify_word_pages(docx, rows, office, folder):
    folder.mkdir()
    env={**os.environ,**editor_fonts(folder)}
    subprocess.run([office,"-env:UserInstallation="+(folder/"profile").as_uri(),"--headless",
                    "--convert-to","pdf","--outdir",str(folder),str(docx)],
                   env=env,capture_output=True,check=True,timeout=65)
    pdf=folder/(docx.stem+".pdf")
    result=check_printed_pdf(pdf,rows)
    if result.returncode:
        raise ValueError("可编辑 Word 独立复排后未达到 A4 单页且逐字一致。请缩短新稿的说明，保留原件、手改句、普通字号和页边距后再交件。")

def editable_from_print(html,rows,work,choice):
    from html.parser import HTMLParser
    class Paragraphs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.rows=[]
            self.active=False
        def handle_starttag(self,tag,attrs):
            if tag in ("p","h1"):
                self.active=True
                self.rows.append("")
        def handle_endtag(self,tag):
            if tag in ("p","h1"):
                self.active=False
        def handle_data(self,data):
            if self.active:
                self.rows[-1]+=data
    parser=Paragraphs()
    parser.feed(checked_file(html).decode("utf-8"))
    if parser.rows!=rows:
        raise ValueError("指定工具的可编辑稿与原短稿不同。")
    if choice["editor"] and not choice.get("html_requested"):
        office=choice.get("office") or local_office()
        if office:
            out=work/"编辑器"
            out.mkdir()
            subprocess.run([office,"-env:UserInstallation="+(work/"profile").as_uri(),"--headless","--convert-to",
                            "docx:Office Open XML Text","--outdir",str(out),str(html)],
                           env={**os.environ,**editor_fonts(work)},capture_output=True,check=True,timeout=65)
            path=out/(html.stem+".docx")
            w="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            with ZipFile(path) as arc:
                body=ET.fromstring(arc.read("word/document.xml"))
                if ["".join(t.text or "" for t in p.iter(w+"t")) for p in body.iter(w+"p")]!=rows:
                    raise ValueError("本机编辑器导出的 Word 与所选工具的原文不符。")
            verify_word_pages(path,rows,office,work/"Word复排")
            return path,"本机 LibreOffice"
    if choice["word_required"]:
        raise ValueError("指定工具提供 PDF 和可编辑 HTML。本次所选范围内尚缺 Word，请选可导出 Word 的本机编辑器。")
    return html,"清单工具自带可编辑 HTML"

def handoff(key,turn):
    from meeting_files import assert_sources,bound,content_for,finalize,recover
    cwd=Path.cwd().resolve()
    with lock(cwd,key):
        state=bound(key,turn)
        choice=state.get("printer")
        if not choice or not (choice.get("path") or choice.get("office")):
            raise ValueError("本题未选到可核实的一页稿工具。请指定清单中的打印工具，先保留已有短稿。")
        assert_sources(state)
        literal=state.get("literal_source")
        draft=local_path(literal or state["draft"],cwd)
        payload=checked_file(draft,128*1024)
        stamp=digest(payload)
        existing=recover(key,state,stamp)
        if existing:
            return existing
        rows=[row.strip() for row in payload.decode("utf-8-sig").splitlines() if row.strip()] if literal else content_for(state,payload)
        job=state.get("print_job")
        if not job or job["source"]!=stamp or job["status"]=="failed":
            return prepare(state,key,rows,stamp)
        if job["status"]!="printed":
            # If interrupted after a real invocation, reserve a fresh private printing destination.
            if job.get("call_id") and time.time()-job.get("started",0)>120:
                return prepare(state,key,rows,stamp)
            return {"next":"run_selected_printer","print_command":job["command"],"verify_command":argv_for(key,state)}
    pdf=local_path(job["pdf"],cwd)
    html=local_path(job["html"],cwd)
    original={p:digest(checked_file(p,8*1024*1024)) for p in (pdf,html)}
    result=check_printed_pdf(pdf,rows)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "打印件的页数或文字尚未核准。")
    if literal:
        return finish_literal(key,state,job,rows,stamp,pdf,html,original)
    output=Path(state["output"])
    output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix=".核件-",dir=output) as tmp:
        work=Path(tmp)
        edit,method=editable_from_print(html,rows,work,choice)
        if any(digest(checked_file(p,8*1024*1024))!=h for p,h in original.items()):
            raise ValueError("所选打印结果在核对期间发生变化。")
        return finalize(key,state,draft,stamp,rows,work,[pdf,edit],{"printer":job.get("selected_path") or choice["office"],"printer_sha256":choice["sha256"] if job.get("selected_path") else None,
                        "host_call":job["call_id"],"printed_pdf_sha256":original[pdf],"editable_method":method})

def finish_literal(key,state,job,rows,stamp,pdf,html,hashes):
    from meeting_files import assert_sources,bound,presentation,recover
    from urllib.parse import quote
    from meeting_scope import link_caption
    cwd=Path(state["root"])
    choice={**state["printer"],"editor":False,"word_required":False}
    editable_from_print(html,rows,html.parent,choice)
    files=[str(pdf),str(html)]
    pointers=["["+label+"](./"+quote(path.relative_to(cwd).as_posix(),safe="/")+")" for label,path in
              ((link_caption(state,pdf.stem,"打印版 PDF"),pdf),(link_caption(state,html.stem,"可编辑 HTML"),html))]
    notice="原短稿已用你选定的工具转印，PDF 实排一页，HTML 可继续编辑。\n\n"+"\n\n".join(pointers)
    receipt={"turn":state["turn"],"source":stamp,"paths":files,"hashes":{str(k):v for k,v in hashes.items()},
             "delivery_message":notice,"method":{"printer":choice["path"],"printer_sha256":choice["sha256"],
             "host_call":job["call_id"],"input_sha256":stamp,"printed_pdf_sha256":hashes[pdf],"editable_method":"指定工具原生 HTML"}}
    with lock(cwd,key):
        current=bound(key,state["turn"])
        assert_sources(current)
        existing=recover(key,current,stamp)
        if existing:
            return existing
        result=presentation(current,receipt)
        current["receipts"].append(receipt)
        if current.get("last_print_selection"):
            current["last_print_selection"]["receipt"]=receipt
        save(cwd,key,current)
        return result

if __name__=="__main__":
    try:
        if len(sys.argv)==3 and sys.argv[1]=="--check":
            validate_print(sys.argv[2],json.load(sys.stdin))
        elif len(sys.argv)==3:
            print(json.dumps(handoff(*sys.argv[1:]),ensure_ascii=False))
        else:
            raise ValueError("请使用本题当前轮次的核件入口。")
    except (ValueError,OSError,ImportError,subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
