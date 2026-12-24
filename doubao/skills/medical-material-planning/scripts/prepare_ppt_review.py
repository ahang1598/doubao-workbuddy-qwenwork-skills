#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract actual PPT presentation order and slide evidence for human review."""
import argparse,hashlib,json,posixpath,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
P='http://schemas.openxmlformats.org/presentationml/2006/main';A='http://schemas.openxmlformats.org/drawingml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';NS={'p':P,'a':A}
def extract(path):
    b=path.read_bytes()
    if len(b)>64*1024*1024:raise ValueError('PPT too large')
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>200*1024*1024:raise ValueError('PPT archive too large')
        def xml(p):return ET.fromstring(z.read(p))
        def rels(part):
            f=posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels')
            return {x.get('Id'):dict(x.attrib) for x in xml(f)} if f in z.namelist() else {}
        def target(part,rel):
            if rel.get('TargetMode')=='External':return None
            raw=rel['Target'];p=posixpath.normpath(raw.lstrip('/') if raw.startswith('/') else posixpath.join(posixpath.dirname(part),raw))
            if p.startswith('../'):raise ValueError('relationship outside package')
            return p
        root=xml('ppt/presentation.xml');rr=rels('ppt/presentation.xml');slides=[]
        for no,ref in enumerate(root.findall('p:sldIdLst/p:sldId',NS),1):
            part=target('ppt/presentation.xml',rr[ref.get('{'+R+'}id')]);s=xml(part);sr=rels(part);texts=[''.join(x.itertext()) for x in s.findall('.//a:t',NS)]
            title=[]
            for sp in s.findall('.//p:sp',NS):
                ph=sp.find('p:nvSpPr/p:nvPr/p:ph',NS)
                if ph is not None and ph.get('type') in ('title','ctrTitle'):title.extend(x.text or '' for x in sp.findall('.//a:t',NS))
            notes=[];images=[]
            for rel in sr.values():
                tp=target(part,rel)
                if rel.get('Type','').endswith('/notesSlide') and tp and tp in z.namelist():notes.extend(x.text or '' for x in xml(tp).findall('.//a:t',NS))
                if rel.get('Type','').endswith('/image'):images.append({'target':tp or rel.get('Target'),'external':tp is None,'present':tp in z.namelist() if tp else False})
            slides.append({'slideNumber':no,'part':part,'hidden':s.get('show')=='0','title':' '.join(title),'text':'\n'.join(texts),'notes':'\n'.join(notes),'imageRelationships':images})
    return {'path':str(path.resolve()),'sha256':hashlib.sha256(b).hexdigest(),'slideCount':len(slides),'slides':slides,'visualReviewCompleted':False,'medicalReviewCompleted':False,'limitations':'Uses the actual presentation relationship order and reads text/notes/media references. It does not render pictures, inspect graph labels, detect overlaps, verify sources or approve narrative/clinical content.'}
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('pptx');a.add_argument('--output',required=True);x=a.parse_args();r=extract(Path(x.pptx));Path(x.output).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps({'slideCount':r['slideCount'],'sha256':r['sha256'],'visualReviewCompleted':False}))
