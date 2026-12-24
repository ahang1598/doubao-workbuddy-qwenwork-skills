#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read actual deliverables and original-task coverage; never approve business content."""
import argparse, hashlib, json, re, shutil, subprocess, zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

class HtmlText(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.skip+=1
        if tag in ('p','div','tr','li','br'):self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)

def read(path):
    path=Path(path);raw=path.read_bytes()
    if len(raw)>64*1024*1024:raise ValueError('file exceeds readback bound')
    suffix=path.suffix.lower();text='';method='not_text_readable'
    if suffix in ('.docx','.pptx','.xlsx'):
        with zipfile.ZipFile(path) as z:
            files=z.infolist()
            if len(files)>20000 or sum(f.file_size for f in files)>200*1024*1024:raise ValueError('Office package exceeds readback bound')
            names=[f.filename for f in files if f.filename.endswith('.xml') and re.match(r'^(word/(document|footnotes|endnotes)|ppt/(slides/slide|notesSlides/notesSlide)|xl/(worksheets/|sharedStrings))',f.filename)]
            parts=[]
            for name in sorted(names):
                root=ET.fromstring(z.read(name));value=' '.join(n.text for n in root.iter() if n.text and n.text.strip())
                parts.append('['+name+']\n'+value)
            text='\n'.join(parts);method='office_xml_text_including_tables_and_notes'
    elif suffix in ('.html','.htm'):
        parser=HtmlText();parser.feed(raw.decode('utf-8-sig'));text=''.join(parser.parts);method='html_visible_text'
    elif suffix=='.pdf' and shutil.which('pdftotext'):
        value=subprocess.run([shutil.which('pdftotext'),'-layout',str(path),'-'],capture_output=True,timeout=60,check=True)
        text=value.stdout.decode('utf-8');method='pdf_text_only'
    elif suffix in ('.md','.txt','.csv','.tsv','.json','.xml'):
        text=raw.decode('utf-8-sig');method='utf8_text'
    return {'path':str(path.resolve()),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'text':text,'method':method,'textAvailable':bool(text.strip())}

def check(task_path,manifest_path):
    task=read(task_path);manifest_path=Path(manifest_path);m=json.loads(manifest_path.read_text());base=manifest_path.parent
    if not task['textAvailable']:raise ValueError('original task is not text readable')
    errors=[];warnings=[];artifacts={};coverage=[]
    norm=lambda s:re.sub(r'\s+','',s)
    for item in m.get('artifacts',[]):
        aid=item.get('id')
        if not aid or aid in artifacts:raise ValueError('artifact IDs must be distinct')
        p=Path(item['path']);p=p if p.is_absolute() else base/p
        try:
            d=read(p);d['role']=item.get('role','main');artifacts[aid]=d
            if p.resolve()==Path(task_path).resolve():errors.append({'id':aid,'code':'original_task_not_deliverable'})
            if item.get('expectedSha256') and item['expectedSha256']!=d['sha256']:errors.append({'id':aid,'code':'artifact_changed'})
            if not d['bytes']:errors.append({'id':aid,'code':'empty_artifact'})
            if not d['textAvailable']:warnings.append({'id':aid,'code':'visual_or_format_readback_required'})
        except (OSError,ValueError,zipfile.BadZipFile,ET.ParseError,subprocess.SubprocessError) as exc:
            errors.append({'id':aid,'code':'artifact_unreadable','detail':str(exc)[:240]})
    requirements=m.get('requirements',[])
    if not requirements:errors.append({'id':'task','code':'no_declared_task_requirements'})
    ids=set()
    for q in requirements:
        qid=q.get('id');quote=q.get('taskQuote','')
        if not qid or qid in ids:raise ValueError('requirement IDs must be distinct')
        ids.add(qid);findings=[];hits=[]
        if not quote.strip() or norm(quote) not in norm(task['text']):findings.append('requirement_not_in_original_task')
        for ref in q.get('outputs',[]):
            d=artifacts.get(ref.get('artifact'));value=ref.get('quote','')
            if not d or not value.strip() or norm(value) not in norm(d['text']):findings.append('output_quote_not_in_actual_artifact')
            else:hits.append({'artifact':ref['artifact'],'role':d['role'],'sha256':d['sha256'],'quote':value})
        if not hits:findings.append('no_actual_output_binding')
        if q.get('needsMainText',True) and not any(x['role']=='main' for x in hits):findings.append('main_answer_replaced_by_visual_or_support')
        if findings:errors.append({'id':qid,'code':'coverage_incomplete','findings':list(dict.fromkeys(findings))})
        coverage.append({'id':qid,'taskQuote':quote,'actualBindings':hits,'structurallyCovered':not findings})
    final=m.get('finalResponse')
    if final:
        if final not in artifacts:errors.append({'id':'finalResponse','code':'final_response_missing'})
        elif Path(artifacts[final]['path']).suffix.lower() not in ('.md','.txt'):errors.append({'id':'finalResponse','code':'final_response_not_chat_text'})
    else:warnings.append({'id':'finalResponse','code':'final_chat_not_registered'})
    roles={d['role'] for d in artifacts.values()}
    if requirements and not any(not q.get('needsMainText',True) for q in requirements) and 'main' not in roles:errors.append({'id':'artifacts','code':'main_deliverable_missing'})
    if read(task_path)['sha256']!=task['sha256']:raise ValueError('original task changed during readback')
    return {'structuralStatus':'needs_attention' if errors else 'declared_bindings_read_back','taskSha256':task['sha256'],
            'declaredRequirements':len(requirements),'coveredRequirements':sum(q['structurallyCovered'] for q in coverage),
            'artifacts':[{k:v for k,v in d.items() if k!='text'} for d in artifacts.values()],
            'coverage':coverage,'errors':errors,'warnings':warnings,
            'semanticReviewRequired':True,'legalMedicalCorrectnessVerified':False,'allTaskRequirementsDiscovered':False,
            'evaluationAdmissionGate':False,'automaticResendAuthorized':False,
            'limitations':'Checks only declared requirements and quotes in real files. Does not discover every requirement, prove semantic support, visual quality, delivery to the user, or business approval. Record failures and continue the frozen platform evaluation; no operator case approval.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--task',required=True);p.add_argument('--manifest',required=True);p.add_argument('--report',required=True);a=p.parse_args()
    result=check(a.task,a.manifest);Path(a.report).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:result[k] for k in ['structuralStatus','declaredRequirements','coveredRequirements','errors','warnings']},ensure_ascii=False))
    raise SystemExit(1 if result['errors'] else 0)
