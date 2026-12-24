#!/usr/bin/env python3
"""Local source indexing. No OCR, network, Word pagination, or external writes."""
import argparse, hashlib, json, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

def sha256(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def index_source(path):
 p=Path(path);base={'path':str(p),'name':p.name,'sha256':None,'read_status':'MISSING','page_count':None,'blocks':[],'limitations':[]}
 if not p.is_file():return base
 base['sha256']=sha256(p);ext=p.suffix.lower()
 try:
  if ext=='.pdf':
   import fitz
   with fitz.open(p) as doc:
    if doc.needs_pass:raise ValueError('encrypted PDF; password not supplied')
    base['page_count']=len(doc);missing=[];image_pages=[]
    for n,page in enumerate(doc,1):
     text=page.get_text('text').strip()
     base['blocks'].append({'id':f'pdf.page.{n}','page':n,'page_basis':'PDF_PHYSICAL_PAGE','text':text})
     if not text:missing.append(n)
     if page.get_images():image_pages.append(n)
    base['read_status']='PARTIAL' if missing or image_pages else 'TEXT_EXTRACTED'
    base['limitations']=['Text extraction does not verify drawings or engineering semantics.']
    if missing:base['limitations'].append('No extracted text on pages: '+','.join(map(str,missing))+'; visual/OCR review required.')
    if image_pages:base['limitations'].append('Embedded images on pages: '+','.join(map(str,image_pages))+'; text-only indexing cannot establish complete body review.')
  elif ext=='.docx':
   with zipfile.ZipFile(p) as z:
    if z.testzip() is not None:raise ValueError('ZIP CRC failure')
    root=ET.fromstring(z.read('word/document.xml'));body=root.find(W+'body');para=table=0
    if body is None:raise ValueError('Missing w:body')
    for el in body:
     if el.tag==W+'p':
      para+=1;base['blocks'].append({'id':f'docx.p.{para}','page':None,'page_basis':'UNPAGINATED_PARAGRAPH','text':''.join(t.text or '' for t in el.iter(W+'t'))})
     elif el.tag==W+'tbl':
      table+=1
      for ri,row in enumerate(el.findall(W+'tr'),1):
       for ci,cell in enumerate(row.findall(W+'tc'),1):
        base['blocks'].append({'id':f'docx.table.{table}.row.{ri}.cell.{ci}','page':None,'page_basis':'UNPAGINATED_TABLE_CELL','text':'\n'.join(''.join(t.text or '' for t in par.iter(W+'t')) for par in cell.iter(W+'p'))})
    ancillary=[n for n in z.namelist() if n.startswith('word/') and n.endswith('.xml') and (Path(n).name.startswith(('header','footer')) or Path(n).name in ('footnotes.xml','endnotes.xml'))]
    for part in ancillary:
     extra=ET.fromstring(z.read(part))
     for n,par in enumerate(extra.iter(W+'p'),1):base['blocks'].append({'id':f'docx.part.{part}.p.{n}','page':None,'page_basis':'UNPAGINATED_ANCILLARY_PARAGRAPH','text':''.join(t.text or '' for t in par.iter(W+'t'))})
    media=[n for n in z.namelist() if n.startswith('word/media/')]
    objects=bool(root.findall('.//'+W+'drawing') or root.findall('.//'+W+'object') or root.findall('.//'+W+'pict'))
    base['read_status']='PARTIAL' if media or objects else 'TEXT_EXTRACTED'
    base['limitations']=['DOCX paragraph/table index is not a verified Word page number. Rendering is required for Word pagination.']
    if media:base['limitations'].append(f'{len(media)} embedded media items not visually interpreted.')
  elif ext=='.xlsx':
   from openpyxl import load_workbook
   book=load_workbook(p,read_only=True,data_only=False)
   try:
    formula_cells=[]
    for si,sheet in enumerate(book.worksheets,1):
     # Stream physical coordinates; stale dimension metadata must not hide rows.
     sheet.reset_dimensions()
     for row in sheet.iter_rows():
      for cell in row:
       if cell.value is None:continue
       value=cell.value.isoformat() if hasattr(cell.value,'isoformat') else str(cell.value)
       base['blocks'].append({'id':f'xlsx.sheet.{si}.cell.{cell.coordinate}','page':None,'page_basis':'WORKSHEET_CELL_NOT_PAGE','sheet':sheet.title,'cell':cell.coordinate,'row':cell.row,'column':cell.column,'cell_type':cell.data_type,'text':value})
       if cell.data_type=='f':formula_cells.append(f'{sheet.title}!{cell.coordinate}')
    with zipfile.ZipFile(p) as z:
     media=any(n.startswith(('xl/media/','xl/drawings/','xl/externalLinks/')) for n in z.namelist())
    base['read_status']='PARTIAL' if formula_cells or media else 'TEXT_EXTRACTED'
    base['limitations']=['Worksheet cells are not document pages; formula text is not a verified calculated value.']
    if formula_cells:base['limitations'].append('Formula cells require independent calculation evidence: '+','.join(formula_cells))
    if media:base['limitations'].append('Embedded drawings or external links not interpreted; no external links are opened.')
   finally:book.close()
  elif ext in ('.txt','.md'):
   text=p.read_text(encoding='utf-8');base['blocks']=[{'id':f'text.line.{i}','page':None,'page_basis':'LINE_NOT_PAGE','text':t} for i,t in enumerate(text.splitlines(),1)];base['read_status']='TEXT_EXTRACTED'
  else:
   base['read_status']='UNSUPPORTED';base['limitations']=[f'{ext or "extensionless"} requires an independently verified reader or visual review; no text is invented.']
 except (ValueError,OSError,zipfile.BadZipFile,KeyError,ET.ParseError,ImportError,RuntimeError) as e:
  base['read_status']='UNREADABLE';base['limitations']=[type(e).__name__+': '+str(e)];base['blocks']=[]
 return base

def main():
 ap=argparse.ArgumentParser();ap.add_argument('input');ap.add_argument('--output',required=True);a=ap.parse_args();result=index_source(a.input)
 with Path(a.output).open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
 print(json.dumps({'status':result['read_status'],'blocks':len(result['blocks']),'sha256':result['sha256']}))
if __name__=='__main__':main()
