#!/usr/bin/env python3
"""Deliver per-page editable DXF, schematic SVG/PNG and traceable review ledgers."""
import argparse,csv,hashlib,json,math
from pathlib import Path
from xml.etree import ElementTree as E
from geometry import validate,bounds,expanded_entities,number
from coverage_gate import load_frozen,enforce_delivery_claim
from dxf_io import write_dxf

def csv_safe(value):
 if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')):return "'"+value
 return value

def preview_svg(ledger,page,path):
 box=[float(v) for v in bounds(ledger,page)];x0,y0,x1,y1=box;width=max(x1-x0,1);height=max(y1-y0,1);pad=max(width,height)*.05
 root=E.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','viewBox':f'{x0-pad} {-y1-pad} {width+2*pad} {height+2*pad}','width':'1600','height':'1200'});E.SubElement(root,'rect',{'x':str(x0-pad),'y':str(-y1-pad),'width':str(width+2*pad),'height':str(height+2*pad),'fill':'white'})
 for e,pts in sorted(expanded_entities(ledger,page),key=lambda item:item[0]['type']!='HATCH'):
  pts=[(float(p[0]),-float(p[1])) for p in pts];color='#d08000' if e['basis']!='written' else '#152435';stroke=max(width,height)/1300
  attrs={'stroke':color,'stroke-width':str(stroke),'fill':'none','data-entity-id':e['id'],'data-layer':e['layer']}
  if e['type']=='LINE':E.SubElement(root,'line',{**attrs,'x1':str(pts[0][0]),'y1':str(pts[0][1]),'x2':str(pts[1][0]),'y2':str(pts[1][1])})
  elif e['type'] in ('LWPOLYLINE','HATCH'):E.SubElement(root,'polygon' if e.get('closed') or e['type']=='HATCH' else 'polyline',{**attrs,'points':' '.join(f'{p[0]},{p[1]}' for p in pts),'fill':'#dddddd' if e['type']=='HATCH' else 'none'})
  elif e['type']=='CIRCLE':E.SubElement(root,'circle',{**attrs,'cx':str(pts[0][0]),'cy':str(pts[0][1]),'r':str(e['radius'])})
  elif e['type']=='ARC':
   a=float(number(e['start_angle']));b=float(number(e['end_angle']));r=float(number(e['radius']));sweep=(b-a)%360;cx,cy=pts[0]
   x=cx+r*math.cos(math.radians(a));y=cy-r*math.sin(math.radians(a));xx=cx+r*math.cos(math.radians(b));yy=cy-r*math.sin(math.radians(b))
   E.SubElement(root,'path',{**attrs,'d':f'M {x} {y} A {r} {r} 0 {int(sweep>180)} 0 {xx} {yy}'})
  elif e['type']=='TEXT':
   text=E.SubElement(root,'text',{'x':str(pts[0][0]),'y':str(pts[0][1]),'fill':color,'font-size':str(e['height']),'font-family':'sans-serif','transform':f'rotate({-float(number(e.get("rotation","0")))} {pts[0][0]} {pts[0][1]})'});text.text=e['text']
 with Path(path).open('xb') as f:f.write(E.tostring(root,encoding='utf-8',xml_declaration=True))

def preview_png(ledger,page,path):
 from PIL import Image,ImageDraw,ImageFont
 x0,y0,x1,y1=[float(v) for v in bounds(ledger,page)];width=1600;height=1200;pad=65;scale=min((width-2*pad)/max(x1-x0,1),(height-2*pad)/max(y1-y0,1));image=Image.new('RGB',(width,height),'white');draw=ImageDraw.Draw(image)
 def xy(p):return (pad+(float(p[0])-x0)*scale,height-pad-(float(p[1])-y0)*scale)
 # PNG is intentionally a review aid; SVG carries exact text transforms.
 for e,pts in sorted(expanded_entities(ledger,page),key=lambda item:item[0]['type']!='HATCH'):
  points=[xy(p) for p in pts];color='#cc8800' if e['basis']!='written' else '#152435'
  if e['type']=='LINE':draw.line(points,fill=color,width=2)
  elif e['type'] in ('LWPOLYLINE','HATCH'):
   if e['type']=='HATCH':draw.polygon(points,fill='#dddddd',outline=color)
   else:draw.line(points+([points[0]] if e.get('closed') else []),fill=color,width=2)
  elif e['type']=='CIRCLE':r=float(number(e['radius']))*scale;x,y=points[0];draw.ellipse((x-r,y-r,x+r,y+r),outline=color,width=2)
  elif e['type']=='ARC':
   a=float(number(e['start_angle']));b=float(number(e['end_angle']));sweep=(b-a)%360;r=float(number(e['radius']));cx,cy=map(float,pts[0]);n=max(2,int(sweep/3)+1)
   arc_points=[xy((cx+r*math.cos(math.radians(a+sweep*i/n)),cy+r*math.sin(math.radians(a+sweep*i/n)))) for i in range(n+1)]
   draw.line(arc_points,fill=color,width=2)
  elif e['type']=='TEXT':
   fs=max(10,min(100,int(float(number(e['height']))*scale)))
   font=None
   for candidate in ['NotoSansCJK-Regular.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','DejaVuSans.ttf']:
    try:font=ImageFont.truetype(candidate,fs);break
    except OSError:continue
   if font is None:font=ImageFont.load_default()
   draw.text(points[0],e['text'],fill=color,font=font)
 draw.text((15,12),'DERIVED CAD PREVIEW — not a dimensional proof; PNG text rotation/hatch patterns simplified',fill='black')
 with Path(path).open('xb') as f:image.save(f,format='PNG')

def deliver(ledger,out,source_inventory=None):
 audit=validate(ledger,source_inventory);enforce_delivery_claim(audit['completion_gate']);out=Path(out);out.mkdir(parents=True,exist_ok=True);files=[];page_reports=[]
 with (out/'completion-gate.json').open('x',encoding='utf-8') as f:json.dump(audit['completion_gate'],f,ensure_ascii=False,indent=2)
 files.append('completion-gate.json')
 if source_inventory is not None:
  with (out/'source-inventory.frozen.json').open('x',encoding='utf-8') as f:json.dump(source_inventory,f,ensure_ascii=False,indent=2)
  files.append('source-inventory.frozen.json')
 for page in ledger['pages']:
  pid=page['id']
  if not any(e['page']==pid for e in ledger['entities']):continue
  base=ledger.get('project_code','Derived')+'-'+pid+'-'+ledger.get('version','v1')
  if '/' in base or '\\' in base or '..' in base:raise ValueError('Unsafe output filename')
  report=write_dxf(ledger,out/(base+'.dxf'),pid);page_reports.append({'page':pid,'source_page':page['source_page'],'dxf':base+'.dxf','model_units':ledger['model_units'],'model_scale':1,'plot_scale_denominator':page.get('plot_scale_denominator'),'native_geometry_bounds':bounds(ledger,pid),'readback':report})
  preview_svg(ledger,pid,out/(base+'.svg'));preview_png(ledger,pid,out/(base+'.png'))
  files += [base+ext for ext in ('.dxf','.svg','.png')]
 with (out/'source-feature-coverage.csv').open('x',newline='',encoding='utf-8-sig') as f:
  writer=csv.writer(f);writer.writerow(['feature_id','page','kind','source_location','status','entity_ids'])
  for c in audit['coverage']:writer.writerow([csv_safe(v) for v in [c['id'],c['page'],c['kind'],c.get('source_location',''),c['status'],';'.join(c['entity_ids'])]])
 for filename,records,fields in [('annotations.csv',ledger.get('annotations',[]),['id','page','source_location','original_text','value','basis','notes']),('cross-page-checks.csv',ledger.get('cross_page_checks',[]),['id','left','right','status','reason','impact','recommended_action'])]:
  with (out/filename).open('x',newline='',encoding='utf-8-sig') as f:
   writer=csv.writer(f);writer.writerow(fields)
   for record in records:writer.writerow([csv_safe(json.dumps(record.get(key,''),ensure_ascii=False) if isinstance(record.get(key),(dict,list)) else record.get(key,'')) for key in fields])
  files.append(filename)
 with (out/'geometry-audit.json').open('x',encoding='utf-8') as f:json.dump({'audit':audit,'page_reports':page_reports,'annotations_original':ledger.get('annotations',[]),'cross_page_checks_original':ledger.get('cross_page_checks',[]),'csv_formula_safety':'Potential formula prefixes escaped with apostrophe in CSV; originals retained in this JSON','source_files_modified':False,'preview_boundaries':{'SVG':'Precise primitive positions; solid display for hatch; no typography or CAD GUI certification','PNG':'Schematic review; text rotation/pattern simplified; font glyph availability not proven'}},f,ensure_ascii=False,indent=2)
 files+=['source-feature-coverage.csv','geometry-audit.json']
 gate=audit['completion_gate'];lines=['# CAD派生复绘交付说明','',f"状态：{audit['status']}",f"交付声明：{gate['claim_status']}",f"冻结来源库存绑定：{gate['inventory_bound']}；加权覆盖率：{gate['weighted_coverage_ratio']}",f"模型单位：{ledger['model_units']}；模型1:1，按每页paper_layout配置建立纸空间；未配置页的出图比例仅作元信息。",'格式：文本DXF R2010 (AC1024)，原生LINE/LWPOLYLINE/TEXT/CIRCLE/ARC/HATCH/BLOCK/INSERT；没有光栅IMAGE实体。','尺寸图形可由LINE/TEXT构成；不声称存在关联DIMENSION。','未提供DWG：本脚本没有经过验证的DWG转换器，不能改扩展名伪造。','原件未改；产物是派生底稿，非原生历史CAD，未证明与原图所有语义完全一致。','只有FULL_REDRAW_GATE_PASSED才允许声称来源库存范围内的完整复绘；PARTIAL_REDRAW/EVIDENCE_ONLY不得使用完整复绘完成表述。','已完成内置子集结构读回；未在AutoCAD/中望等独立CAD应用实开，仍需用户验收。','预览只作外观辅助，不证明尺寸。PNG字体/旋转/填充图案可能简化；SVG和DXF为主要核对依据。','','## 逐页映射']
 for p in page_reports:lines.append(f"- {p['page']} → 原物理页 {p['source_page']} → {p['dxf']}；纸面比例分母={p['plot_scale_denominator']}")
 lines+=['','## 未决范围',json.dumps({'missing_pages':audit['missing_pages'],'unresolved_features':[c for c in audit['coverage'] if c['status']!='COVERED'],'dimension_conflicts':[a for a in audit['anchors']+audit['dimension_chains'] if a['status']!='MATCH']},ensure_ascii=False,indent=2)]
 with (out/'DELIVERY.md').open('x',encoding='utf-8') as f:f.write('\n'.join(lines)+'\n')
 files.append('DELIVERY.md');manifest={'status':audit['status'],'claim_status':gate['claim_status'],'full_redraw_gate_passed':gate['full_redraw_gate_passed'],'weighted_coverage_ratio':gate['weighted_coverage_ratio'],'ledger_sha256':audit['ledger_sha256'],'source_inventory_sha256':gate.get('source_inventory_sha256'),'files':[{'name':n,'size':(out/n).stat().st_size,'sha256':hashlib.sha256((out/n).read_bytes()).hexdigest()} for n in files],'model_evaluation':'NOT_RUN','score':None}
 with (out/'output_manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2)
 return manifest

def main():
 ap=argparse.ArgumentParser();ap.add_argument('ledger');ap.add_argument('--inventory');ap.add_argument('--out',required=True);a=ap.parse_args();x=json.loads(Path(a.ledger).read_text());inventory=load_frozen(a.inventory) if a.inventory else None;print(json.dumps(deliver(x,a.out,inventory),ensure_ascii=False))
if __name__=='__main__':main()
