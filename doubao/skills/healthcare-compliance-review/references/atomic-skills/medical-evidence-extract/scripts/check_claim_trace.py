#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read back declared source/claim excerpts; never certify semantic support."""
import argparse,hashlib,json,re,subprocess,shutil,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
class Visible(HTMLParser):
    def __init__(self):super().__init__();self.skip=0;self.parts=[]
    def handle_starttag(self,t,a):
        if t in ('script','style'):self.skip+=1
    def handle_endtag(self,t):
        if t in ('script','style'):self.skip=max(0,self.skip-1)
    def handle_data(self,t):
        if not self.skip:self.parts.append(t)
def read(p):
    b=p.read_bytes()
    if len(b)>64*1024*1024:raise ValueError('file too large')
    ext=p.suffix.lower()
    if ext in ('.pptx','.docx'):
        with zipfile.ZipFile(p) as z:
            if sum(i.file_size for i in z.infolist())>200*1024*1024:raise ValueError('archive too large')
            names=[n for n in z.namelist() if re.match(r'^(word/(document|footnotes|endnotes)|ppt/(slides/slide|notesSlides/notesSlide)).*\.xml$',n)]
            t='\n'.join(' '.join(x.text for x in ET.fromstring(z.read(n)).iter() if x.text and x.text.strip()) for n in names)
    elif ext=='.pdf':
        tool=shutil.which('pdftotext')
        if not tool:raise ValueError('PDF text extraction unavailable; extract an honest source transcript or use visual review')
        t=subprocess.run([tool,'-layout',str(p),'-'],check=True,capture_output=True,timeout=60).stdout.decode('utf-8')
    elif ext in ('.html','.htm'):
        v=Visible();v.feed(b.decode('utf-8-sig'));t=' '.join(v.parts)
    elif ext in ('.md','.txt','.json','.csv','.xml'):t=b.decode('utf-8-sig')
    else:raise ValueError('unsupported text format; actual image/scan needs visual review')
    return {'sha256':hashlib.sha256(b).hexdigest(),'text':t}
def check(path):
    base=path.parent;m=json.loads(path.read_text());errs=[];loaded={};records=[];seen=set();norm=lambda t:re.sub(r'\s+','',t)
    def load(ref,role,cid):
        for key in ['path','quote','locator','sha256']:
            if not isinstance(ref.get(key),str) or not ref[key].strip():errs.append({'id':cid,'role':role,'error':'missing_'+key})
        if not ref.get('path'):return
        p=Path(ref['path']);p=p if p.is_absolute() else base/p;p=p.resolve()
        try:
            if str(p) not in loaded:loaded[str(p)]=read(p)
            d=loaded[str(p)]
            if ref.get('sha256')!=d['sha256']:errs.append({'id':cid,'role':role,'error':'file_changed_or_sha_missing'})
            if not ref.get('quote') or norm(ref['quote']) not in norm(d['text']):errs.append({'id':cid,'role':role,'error':'quote_not_in_actual_file'})
        except (OSError,ValueError,zipfile.BadZipFile,ET.ParseError,subprocess.SubprocessError) as ex:errs.append({'id':cid,'role':role,'error':'unreadable','detail':str(ex)[:180]})
    claims=m.get('claims',[])
    if not claims:errs.append({'error':'no_declared_claims'})
    for c in claims:
        cid=c.get('id')
        if not isinstance(cid,str) or not cid.strip() or cid in seen:errs.append({'id':cid,'error':'missing_or_duplicate_id'})
        seen.add(cid);before=len(errs);load(c.get('output',{}),'output',cid)
        refs=c.get('sources',[])
        if not refs:errs.append({'id':cid,'error':'no_source_records'})
        for ref in refs:
            for k in ['title','authorOrOrganization','versionOrDate','readScope']:
                if not isinstance(ref.get(k),str) or not ref[k].strip():errs.append({'id':cid,'error':'missing_source_'+k})
            load(ref,'source',cid)
        r=c.get('review',{})
        if r.get('decision') not in ('retain','narrow','rewrite','pending'):errs.append({'id':cid,'error':'missing_support_review_decision'})
        if not isinstance(r.get('reason'),str) or not r['reason'].strip():errs.append({'id':cid,'error':'missing_support_review_reason'})
        if not isinstance(r.get('limits'),str) or not r['limits'].strip():errs.append({'id':cid,'error':'missing_support_limits'})
        if r.get('decision') in ('narrow','rewrite'):errs.append({'id':cid,'error':'revision_still_required'})
        if r.get('decision')=='pending' and not r.get('visibleLimitationQuote'):errs.append({'id':cid,'error':'pending_without_output_limitation'})
        if r.get('visibleLimitationQuote'):
            output=c.get('output',{});p=Path(output.get('path',''));p=p if p.is_absolute() else base/p;d=loaded.get(str(p.resolve()))
            if not d or norm(r['visibleLimitationQuote']) not in norm(d['text']):errs.append({'id':cid,'error':'limitation_not_in_actual_output'})
        records.append({'id':cid,'declaredRecordsReadBack':len(errs)==before,'declaredSupportDecision':r.get('decision')})
    for p,d in loaded.items():
        try:
            if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=d['sha256']:errs.append({'path':p,'error':'changed_during_check'})
        except OSError:errs.append({'path':p,'error':'unavailable_after_check'})
    return {'status':'needs_attention' if errs else 'declared_records_read_back','claims':records,'errors':errs,'fileFingerprints':{p:d['sha256'] for p,d in loaded.items()},'semanticSupportVerified':False,'allClaimsDiscovered':False,'sourceAuthenticityVerified':False,'evaluationAdmissionGate':False,'limitations':'Checks only declared metadata and excerpts in actual files, not clinical correctness, completeness, external version freshness, or whether the declared support decision is right.'}
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--manifest',required=True);a.add_argument('--report',required=True);p=a.parse_args();r=check(Path(p.manifest));Path(p.report).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps({'status':r['status'],'claims':len(r['claims']),'errors':r['errors']},ensure_ascii=False));raise SystemExit(bool(r['errors']))
