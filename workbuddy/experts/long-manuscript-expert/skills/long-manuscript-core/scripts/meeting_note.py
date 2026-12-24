"""Publish a local meeting short note and a checked A4 PDF from the same selected text."""
import argparse
from hashlib import sha256
from html import escape
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp

from task_files import confirmed_files
from meeting_evidence import verify_draft, check_granted_action, check_organization_decision


def reader_python():
    if importlib.util.find_spec("pypdf"):
        return sys.executable
    install = Path.home()/".workbuddy/binaries/python/versions/current"
    if install.is_file():
        version=install.read_text().strip()
        if not re.fullmatch(r"[0-9]+(?:[.][0-9]+){1,3}(?:-[0-9]+)?",version):
            return sys.executable
        install=install.parent/version
    for path in (install/"bin/python3", install/"python.exe", install/"python/python.exe"):
        if path.is_file():
            return str(path)
    return sys.executable


def preview(paragraphs):
    from meeting_public_terms import URL
    from urllib.parse import urlsplit

    def linked_text(text):
        parts = []
        offset = 0
        for match in URL.finditer(text):
            url = match.group().rstrip(".,;")
            if not urlsplit(url).hostname:
                continue
            parts.extend((escape(text[offset:match.start()]),
                          '<a href="' + escape(url, quote=True) + '">' + escape(url) + '</a>'))
            offset = match.start() + len(url)
        parts.append(escape(text[offset:]))
        return "".join(parts)

    body = "".join("<p>" + linked_text(s) + "</p>" for s in paragraphs[1:])
    title=escape(paragraphs[0])
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+title+'</title>'
            '<style>@page{size:A4;margin:25.4mm}body{margin:0;font:12pt/15pt "PingFang SC","Microsoft YaHei",sans-serif}'
            'h1{font-size:18pt;line-height:23pt;margin:0 0 12pt}p{white-space:pre-wrap;margin:0 0 3pt;overflow-wrap:anywhere}'
            '@media screen{body{max-width:159mm;margin:12mm auto;padding:0 4mm}}</style><h1>'+title+"</h1>"+body+"</html>")


def print_document(paragraphs,directory):
    pdf=directory/"阅读稿.pdf"
    check=importlib.util.find_spec("pypdf") is not None
    if sys.platform=="darwin":
        from meeting_macos import draw,printed_pages
        first=directory/"原排版.pdf"
        draw(paragraphs,first)
        pages=printed_pages(first)
        if pages!=1:
            raise ValueError(f"本次正文实排 {pages} 页，请把次要材料移至长稿。")
        if check:
            from meeting_pdf_text import restore
            restore("\n".join(paragraphs),first,pdf)
        else:
            first.rename(pdf)
    else:
        browser=next((exe for name in ("msedge","google-chrome","chromium","chrome") if (exe:=shutil.which(name))),None)
        if not browser and os.name=="nt":
            for env in ("ProgramFiles","ProgramFiles(x86)","LOCALAPPDATA"):
                folder=os.environ.get(env)
                if folder:
                    browser=next((str(Path(folder)/p) for p in ("Microsoft/Edge/Application/msedge.exe",
                                  "Google/Chrome/Application/chrome.exe") if (Path(folder)/p).is_file()),None)
                    if browser:
                        break
        if not (browser and check):
            return {"pages":None,"copyChecked":False,"reason":"已生成可编辑稿。本机尚无可核页数的 PDF 输出。"}
        from meeting_browser_print import wait_for_page
        # Each run owns its profile, including concurrent tasks. Keep the profile out of the material directory.
        with TemporaryDirectory(prefix="wb-print-", ignore_cleanup_errors=True) as profile:
            wait_for_page([browser, "--headless", "--disable-gpu", "--disable-background-networking",
                           "--no-first-run", "--no-pdf-header-footer", "--user-data-dir=" + profile,
                           "--print-to-pdf=" + str(pdf), (directory / "可编辑稿.html").as_uri()], pdf, paragraphs)
    if check and sys.platform == "darwin":
        from meeting_browser_print import check_page
        check_page(pdf.read_bytes(), paragraphs)
    return {"pages":1,"copyChecked":check}


def reopen_pdf(root, selected):
    root = Path(root).resolve(strict=True)
    target = (root / selected).resolve(strict=True)
    target.relative_to(root)
    if target.name != "阅读稿.pdf":
        raise ValueError("请选择本次任务中已交付的阅读稿.pdf。")
    marker = target.parent / "本次交付.json"
    if marker.is_symlink() or not marker.is_file():
        raise ValueError("原 PDF 没有可核对的交付回执。")
    saved = json.loads(marker.read_bytes())
    digests = saved.get("deliveredSha256") if isinstance(saved, dict) else None
    receipt = confirmed_files(root, [target])
    if (not isinstance(digests, list) or len(digests) != 2 or saved.get("pages") != 1
            or receipt["items"][0]["sha256"] != digests[1]):
        raise ValueError("所选 PDF 与已交付的一页原件摘要不符。")
    return {**receipt, "pages": 1, "reopened": True, "deliveredSha256": [digests[1]]}


def deliver(root,selected,original,keep,material=None,reopen_only=False,public_sources=None):
    root=root.resolve(strict=True)
    def read_selected(name):
        file=(root/name).resolve(strict=True)
        file.relative_to(root)
        if not file.is_file():raise ValueError("请选择本题的正文文件。")
        return file,file.read_bytes()
    source,raw=read_selected(selected)
    source_text=raw.decode("utf-8-sig")
    paragraphs=[p.strip() for p in source_text.splitlines() if p.strip()]
    if len(paragraphs)<2:raise ValueError("请提供本题的标题和正文。")
    if keep and not original:raise ValueError("请选出手改句所在的本题原稿。")
    prior,baseline=read_selected(original) if original else (None,None)
    if any(not sentence or sentence not in source_text or sentence not in baseline.decode("utf-8-sig") for sentence in keep):
        raise ValueError("请核对手改句在原稿与本次正文中均逐字保留。")
    verify_draft(paragraphs,baseline.decode('utf-8-sig') if baseline else '',set(keep))
    if material is not None:
        for paragraph in paragraphs:
            if paragraph not in keep:
                check_organization_decision(paragraph, material)
                check_granted_action(paragraph, material)
    if not reopen_only:
        from meeting_public_terms import verify_public_terms
        verify_public_terms(root, paragraphs, public_sources)
    opening = {"meetingOpening": paragraphs[1]} if material is not None else {}
    code=sha256(raw).hexdigest()
    original_hash=sha256(baseline).hexdigest() if prior else None
    prefix="经营会一页-"+code[:12]+"-"
    for final in sorted(root.glob(prefix+"*")):
        marker=final/"本次交付.json"
        if final.is_symlink() or not marker.is_file() or marker.is_symlink():continue
        try:
            saved=json.loads(marker.read_bytes())
            if saved["sourceSha256"]!=code or saved["originalSha256"]!=original_hash or saved["pages"]!=1:continue
            receipt=confirmed_files(root,[final/"可编辑稿.html",final/"阅读稿.pdf"])
            if [r["sha256"] for r in receipt["items"]]==saved["deliveredSha256"]:
                return {**saved,**receipt,**opening,"preservedQuotes":len(keep),"reopened":True}
        except (OSError,ValueError,KeyError,TypeError):
            continue
    if reopen_only:
        raise ValueError("当前短稿没有页数、原稿和两个交付摘要均相符的既有一页成品。")
    with TemporaryDirectory(dir=root, ignore_cleanup_errors=True) as tmp:
        folder=Path(tmp)
        html=folder/"可编辑稿.html"
        html.write_text(preview(paragraphs),encoding="utf-8")
        # Use the host's own text engine on macOS, without starting a browser.
        try:
            r=subprocess.run([reader_python(),"-B",str(Path(__file__).resolve()),"--print"],
                cwd=folder,input=json.dumps(paragraphs),text=True,encoding="utf-8",env={**os.environ,"PYTHONIOENCODING":"utf-8"},capture_output=True,timeout=40,check=True)
            state=json.loads(r.stdout)
        except (subprocess.SubprocessError,OSError,ValueError) as exc:
            detail=((getattr(exc,"stderr","") or "").strip().splitlines() or ["PDF 未完成，保留可编辑稿。"])[-1]
            state={"pages":None,"copyChecked":False,"reason":detail[:180]}
        if source.read_bytes()!=raw or (prior and prior.read_bytes()!=baseline):
            raise ValueError("生成过程中原稿有更新，请重新选取当前版本。")
        ready=folder/"交付"
        ready.mkdir()
        files=[html]
        if state["pages"]==1:files.append(folder/"阅读稿.pdf")
        meta={**state,"sourceSha256":code,"originalSha256":original_hash,
              "deliveredSha256":[sha256(f.read_bytes()).hexdigest() for f in files]}
        for file in files:
            os.replace(file,ready/file.name)
        (ready/"本次交付.json").write_text(json.dumps(meta,ensure_ascii=False),encoding="utf-8")
        final=Path(mkdtemp(prefix=prefix,dir=root))
        if os.name=="nt":
            # Windows cannot replace an empty directory. This is our unique reservation.
            final.rmdir()
        os.replace(ready,final)
        receipt=confirmed_files(root,[final/f.name for f in files])
        return {**meta,**receipt,**opening,"preservedQuotes":len(keep),"reopened":False}


def publish_note(root, short, original, keep, material=None, return_original=False, reopen_only=False, public_sources=None):
    if return_original and not original:
        raise ValueError('请指定本人要交还的原稿。')
    result = deliver(root, short, original, keep, material, reopen_only, public_sources)
    if return_original:
        selected = [Path(item['path']) for item in result['items']]
        receipt = confirmed_files(root, [*selected, original])
        if receipt['items'][-1]['sha256'] != result['originalSha256']:
            raise ValueError('原稿在交件期间发生变化，请核对本人选定的版本。')
        result.update(receipt)
    if material is not None:
        result['decisionMaterialSHA256'] = sha256(material.encode('utf-8')).hexdigest()
    return result


if __name__=="__main__":
    if sys.argv[1:]==["--print"]:
        try:print(json.dumps(print_document(json.load(sys.stdin),Path.cwd())))
        except (OSError,ValueError,subprocess.SubprocessError) as exc:sys.exit(str(exc))
    else:
        parser=argparse.ArgumentParser(
            description=__doc__,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=(
                '经营会材料可一次完成选项核对和排印。\n'
                '--choice-source 指向本题原话和允许使用的作者引文。\n'
                '--choice-selection 是一个 JSON 对象。标题为会议主题，行动为本题所议动作。\n'
                '试行权可选“仅可提议”“已明确准许”“待确认”。依据、支出依据、公布依据使用原话。\n'
                '需要比较两种方案并保留反方时，加 --compare-options。选择对照内的暂缓、小试各填理由与反方。\n'
                '已知、反对意见、待核与责任人、作者手改、提议明示前提、试行明示前提均为字符串数组。\n'
                '已写好的纯排印短稿只需 --short，指定要保留的原句可重复传入 --keep。'
            ))
        parser.add_argument("--root",type=Path,default=Path.cwd())
        inputs = parser.add_mutually_exclusive_group(required=True)
        inputs.add_argument("--short", type=Path)
        inputs.add_argument("--existing-pdf", type=Path, help="按本次交付.json 验回历史阅读稿，直接返回原 PDF 的聊天链接。")
        parser.add_argument("--public-sources", type=Path, help="核对对外计费语句的本地公开出处与适用条件。")
        parser.add_argument("--original",type=Path)
        parser.add_argument("--return-original",action="store_true",help="将本人选定的原稿连同成品列入本任务交件回执。")
        parser.add_argument("--reopen-only",action="store_true",help="只核回并交还已经排印的同一份一页成品。")
        parser.add_argument("--keep",action="append",default=[])
        parser.add_argument("--choice-source",type=Path)
        parser.add_argument("--choice-selection",type=Path)
        parser.add_argument("--compare-options",action="store_true")
        parser.add_argument("--material",type=Path,help="复核新决定稿所用的本题原始材料，和需要原样交还的作者旧稿分别选取。")
        args=parser.parse_args()
        if args.existing_pdf:
            if any((args.original, args.return_original, args.keep, args.choice_source, args.choice_selection,
                    args.compare_options, args.material, args.public_sources)):
                parser.error("仅重开原 PDF 时只需指定任务目录及已选原 PDF。")
            try:
                print(json.dumps(reopen_pdf(args.root, args.existing_pdf), ensure_ascii=False))
            except (OSError, ValueError, TypeError, KeyError) as exc:
                parser.exit(2, str(exc) + "\n")
            sys.exit(0)
        if bool(args.choice_source) != bool(args.choice_selection):
            parser.error('请同时指定本题原话与据此选择的行动依据。')
        if args.compare_options and not args.choice_selection:
            parser.error('比较方案需要本次所选行动依据。')
        if args.return_original and not args.original:
            parser.error('请用 --original 指定本人要交还的原稿。')
        try:
            material = None
            if args.material:
                root = args.root.resolve(strict=True)
                evidence = (root / args.material).resolve(strict=True)
                evidence.relative_to(root)
                material = evidence.read_text(encoding='utf-8-sig')
            if args.choice_source:
                from meeting_choice import prepare, save_short, within
                root=args.root.resolve(strict=True)
                source=within(root,args.choice_source).read_text(encoding='utf-8-sig')
                if material is None:
                    material = source
                selected=json.loads(within(root,args.choice_selection).read_bytes())
                lines=prepare(source,selected,args.compare_options)
                save_short(within(root,args.short),'\n'.join(lines)+'\n')
            result = publish_note(args.root, args.short, args.original, args.keep, material, args.return_original, args.reopen_only, args.public_sources)
            if args.material and evidence.read_text(encoding='utf-8-sig') != material:
                raise ValueError('本题原材料在制件期间发生了变化，请核对当前版本。')
            print(json.dumps(result,ensure_ascii=False))
        except (OSError,ValueError,TypeError,KeyError) as exc:parser.exit(2,str(exc)+"\n")
