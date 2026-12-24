#!/usr/bin/env python3
"""Read-only byte/structure inventory. Never claims native drawing geometry was read."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile
import xml.etree.ElementTree as ET

MAX_MEMBERS=5000
MAX_MEMBER_BYTES=256*1024*1024
MAX_TOTAL_BYTES=1024*1024*1024

def stream_hash(f):
    h=hashlib.sha256()
    for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def inventory(path):
    p=Path(path)
    if not p.is_file():raise ValueError('input is not a regular file')
    with p.open('rb') as f:h=stream_hash(f)
    row={'path':str(p.resolve()),'name':p.name,'size_bytes':p.stat().st_size,'sha256':h,
         'geometry_read':'NOT_VERIFIED','semantic_values_verified':False}
    ext=p.suffix.lower()
    if ext in ('.zip','.xlsx','.docx'):
        with zipfile.ZipFile(p) as z:
            infos=z.infolist()
            if len(infos)>MAX_MEMBERS or sum(x.file_size for x in infos)>MAX_TOTAL_BYTES:raise ValueError('archive exceeds bounded inspection budget')
            members=[]
            for x in infos:
                n=PurePosixPath(x.filename.replace('\\','/'))
                if n.is_absolute() or '..' in n.parts or stat.S_ISLNK(x.external_attr>>16):raise ValueError('unsafe archive member path/type')
                if x.file_size>MAX_MEMBER_BYTES or x.flag_bits&1:raise ValueError('oversized or encrypted archive member')
                with z.open(x) as f:mh=stream_hash(f)
                members.append({'name':x.filename,'size_bytes':x.file_size,'sha256':mh,'directory':x.is_dir(),
                                'semantic_read':'NOT_VERIFIED'})
            row['members']=members;row['member_count']=len(members);row['structural_read']='ZIP_CONTENT_BYTES_READ'
        if ext=='.xlsx':
            import openpyxl
            w=openpyxl.load_workbook(p,read_only=True,data_only=False)
            row['sheets']=[{'name':s.title,'rows':s.max_row,'columns':s.max_column} for s in w];w.close()
        elif ext=='.docx':
            with zipfile.ZipFile(p) as z:
                r=ET.fromstring(z.read('word/document.xml'))
                ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                row['paragraphs']=[{'paragraph_index':i+1,'text':''.join(t.text or '' for t in par.findall('.//w:t',ns))}
                                   for i,par in enumerate(r.findall('.//w:p',ns))]
                row['pagination']='NOT_VERIFIED; XML paragraph index is not rendered page number'
    elif ext=='.dwg':
        with p.open('rb') as f:row['format_header']=f.read(6).decode('ascii',errors='replace')
        row['structural_read']='HEADER_ONLY_NOT_GEOMETRY'
    elif ext=='.pdf':
        row['structural_read']='BYTES_HASHED_ONLY'
        row['next_action']='Use an available trusted PDF renderer/text extractor and inspect relevant pages; do not infer dimensions from uncalibrated pixels.'
    elif ext=='.rar':
        row['structural_read']='NO_RAR_DECODER_BUNDLED'
        row['next_action']='Use an authorized, validated archive reader if available; do not silently rename or repackage inputs.'
    else:row['structural_read']='BYTES_HASHED_ONLY'
    return row

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('paths',nargs='+',type=Path);ap.add_argument('--output',type=Path);a=ap.parse_args()
    data={'schema_version':1,'inputs':[inventory(p) for p in a.paths],'no_source_mutation':True,
          'member_coverage_is_not_semantic_coverage':True}
    content=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(content)
    else:print(content,end='')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,zipfile.BadZipFile) as e:print('FAILED: '+str(e),file=sys.stderr);sys.exit(2)
