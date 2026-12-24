#!/usr/bin/env python3
"""Inspect all PDF pages, raw paths and text positions; never treats pixels as dimensions."""
import argparse,hashlib,json
from pathlib import Path

def plain(value):
 if value is None or isinstance(value,(str,bool,int)):return value
 if isinstance(value,float):return str(value)
 if hasattr(value,'x') and hasattr(value,'y'):return [str(value.x),str(value.y)]
 if all(hasattr(value,k) for k in ('x0','y0','x1','y1')):return [str(value.x0),str(value.y0),str(value.x1),str(value.y1)]
 if isinstance(value,(tuple,list)):return [plain(v) for v in value]
 if all(hasattr(value,k) for k in ('ul','ur','ll','lr')):return [plain(value.ul),plain(value.ur),plain(value.ll),plain(value.lr)]
 raise TypeError('Unsupported PDF geometry object: '+type(value).__name__)

def inspect_pdf(path,out,render=False):
 import fitz
 path=Path(path);out=Path(out);out.mkdir(parents=True,exist_ok=True);result={'source_name':path.name,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'coordinate_basis':'PDF_POINTS_NOT_MODEL_LENGTH','dimension_accuracy':'NOT_INFERRED_FROM_PATHS_OR_PREVIEWS','pages':[]}
 with fitz.open(path) as doc:
  if doc.needs_pass:raise ValueError('Encrypted PDF; readable source required')
  result['page_count']=len(doc)
  for n,page in enumerate(doc,1):
   spans=[]
   for block in page.get_text('dict')['blocks']:
    for line in block.get('lines',[]):
     for span in line.get('spans',[]):spans.append({'text':span['text'],'bbox':[str(v) for v in span['bbox']],'size':str(span['size'])})
   paths=[]
   for drawing in page.get_drawings():
    items=[]
    for item in drawing['items']:
     items.append(plain(item))
    paths.append({'type':drawing['type'],'items':items,'width':drawing.get('width'),'closed':drawing.get('closePath'),'stroke_color':drawing.get('color'),'fill_color':drawing.get('fill')})
   row={'physical_page':n,'page_size_pdf_points':[str(page.rect.width),str(page.rect.height)],'text_spans':spans,'raw_vector_paths':paths,'image_count':len(page.get_images()),'requires_visual_review':True,'OCR':'NOT_RUN'}
   if render:
    p=out/f'page-{n:04d}.png'
    if p.exists():raise FileExistsError(p)
    pix=page.get_pixmap(matrix=fitz.Matrix(2,2));p.write_bytes(pix.tobytes('png'));row['preview_name']=p.name;row['preview_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
   result['pages'].append(row)
 with (out/'pdf_inventory.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('pdf');ap.add_argument('--out',required=True);ap.add_argument('--render',action='store_true');a=ap.parse_args();r=inspect_pdf(a.pdf,a.out,a.render);print(json.dumps({'pages':r['page_count'],'sha256':r['source_sha256'],'status':'SOURCE_INVENTORY_NOT_REDRAW'}))
if __name__=='__main__':main()
