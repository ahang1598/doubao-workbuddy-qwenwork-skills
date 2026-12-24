#!/usr/bin/env python3
"""Create genuine DOCX/XLSX from audit JSON and read back every report cell."""
import argparse,hashlib,json,zipfile,math
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as E
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from audit_engine import audit,canonical
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS={'w':W};E.register_namespace('w',W)
def w(tag):return '{'+W+'}'+tag
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')) if isinstance(x,(dict,list)) else '' if x is None else str(x)
def location(x):
 if not x:return '待核验'
 return f"{x.get('source_id','?')} / {x.get('block_id','?')}"+(f" / PDF第{x['page']}页" if x.get('page') is not None else ' / 非验证页码')
def p(parent,text,bold=False):
 e=E.SubElement(parent,w('p'));r=E.SubElement(e,w('r'));rp=E.SubElement(r,w('rPr'));E.SubElement(rp,w('rFonts'),{w('ascii'):'Arial',w('eastAsia'):'宋体'});E.SubElement(rp,w('sz'),{w('val'):'20'})
 if bold:E.SubElement(rp,w('b'))
 t=E.SubElement(r,w('t'));t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=compact(text);return e

def docx_write(path,title,paragraphs,tables):
 root=E.Element(w('document'));body=E.SubElement(root,w('body'));p(body,title,True)
 for text in paragraphs:p(body,text)
 for heading,rows in tables:
  p(body,heading,True);table=E.SubElement(body,w('tbl'));pr=E.SubElement(table,w('tblPr'));E.SubElement(pr,w('tblW'),{w('w'):'0',w('type'):'auto'});borders=E.SubElement(pr,w('tblBorders'))
  for side in ('top','left','bottom','right','insideH','insideV'):E.SubElement(borders,w(side),{w('val'):'single',w('sz'):'4',w('color'):'999999'})
  for ri,row in enumerate(rows):
   tr=E.SubElement(table,w('tr'))
   if ri==0:E.SubElement(E.SubElement(tr,w('trPr')),w('tblHeader'))
   for cell in row:p(E.SubElement(tr,w('tc')),cell,ri==0)
 sect=E.SubElement(body,w('sectPr'));E.SubElement(sect,w('pgSz'),{w('w'):'16838',w('h'):'11906',w('orient'):'landscape'});E.SubElement(sect,w('pgMar'),{w('top'):'850',w('right'):'850',w('bottom'):'850',w('left'):'850',w('header'):'400',w('footer'):'400',w('gutter'):'0'})
 content=b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'+E.tostring(root,encoding='utf-8')
 types='<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
 rels='<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
 with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml',types);z.writestr('_rels/.rels',rels);z.writestr('word/document.xml',content)
 return [title,*paragraphs,*[heading for heading,_ in tables]],[[[compact(cell) for cell in row] for row in rows] for _,rows in tables]

def read_docx(path):
 with zipfile.ZipFile(path) as z:
  if z.testzip() is not None:raise ValueError('DOCX CRC invalid')
  for name in ('[Content_Types].xml','_rels/.rels','word/document.xml'):E.fromstring(z.read(name))
  root=E.fromstring(z.read('word/document.xml'));body=root.find('w:body',NS);paragraphs=[];tables=[]
  for el in body:
   if el.tag==w('p'):paragraphs.append(''.join(el.itertext()))
   elif el.tag==w('tbl'):tables.append([[''.join(cell.itertext()) for cell in row.findall('w:tc',NS)] for row in el.findall('w:tr',NS)])
 return paragraphs,tables

def quantity(x):
 if x is None:return None
 try:
  d=Decimal(str(x));f=float(d)
  # Preserve exact high-precision text when Excel's numeric precision would lose it.
  if d.is_finite() and math.isfinite(f) and len(d.as_tuple().digits)<=15:
   return int(d) if d==d.to_integral_value() and abs(d)<10**15 else f
 except (ValueError,ArithmeticError):pass
 return compact(x)

def report_data(r):
 opinions=[['编号','来源','意见原文','回复承诺与位置','正文逐项证据','结论','判断理由','建议']]
 for o in r['opinions']:opinions.append([o['id'],location(o['locator']),o['text'],o['promise']+' / '+location(o.get('promise_locator')),compact(o['body_evidence']),o['status_label'],'; '.join(o['reasons']),o['recommendation']])
 params=[['编号','参数/含义','范围','工况','原值','单位','归一值','状态','出处','理由']]+[[x['id'],x['key']+' / '+x['meaning'],x['scope'],x['condition'],quantity(x['value']),x['unit'],quantity(x['normalized_value']),x['status'],location(x['locator']),x['reason']] for x in r['parameters']]
 standards=[['编号','标准/版本/条款','适用地区','证据位置','官方来源','状态','待核原因']]+[[x['id'],' / '.join(str(x.get(k,'')) for k in ('name','identifier','version','clause')),x.get('jurisdiction',''),location(x.get('locator')),x.get('official_source_url',''),x['status'],'; '.join(x['reasons'])] for x in r['standards']]
 sources=[['编号','文件','角色','版本','当前','读取','SHA256','截至时点可用','身份类别','原始来源','转换方法','限制']]+[[x['id'],x['name'],x['role'],x['version'],x['current'],x['read_status'],x['sha256'],x['available_as_of'],x.get('identity_class','ORIGINAL'),x.get('derived_from_source_id',''),x.get('conversion_method',''),'; '.join(x['limitations'])] for x in r['sources']]
 calculations=[['编号','运算','依赖参数/计算','期望值','单位','计算值/条件值','状态','理由','证据','实际有效值']]+[[x['id'],x['operator'],compact(x.get('operands',x['parameter_ids'])),quantity(x['expected']),x['unit'],quantity(x.get('computed_value')),x['status'],x['reason'],compact(x.get('evidence',[])),quantity(x.get('actual_value',x.get('computed_value') if x['status']=='VERIFIED' else None))] for x in r.get('calculations',[])]
 issues=[['类型','编号','未决问题','需补证据/复核岗位']]+[[x['kind'],x['id'],x['reason'],x['needed']] for x in r['issues']]
 checks=[['编号','主题','范围','工况','证据','状态','判断理由','需补资料']]+[[x['id'],x['topic'],x['scope'],x['condition'],compact(x.get('evidence',[])),x['status'],x.get('reason',''),x.get('needed','')] for x in r['checklist']]
 return {'意见闭环':opinions,'参数核查':params,'算术校核':calculations,'规范依据':standards,'来源清单':sources,'待核问题':issues,'核查清单':checks}

def write_workbook(path,data):
 wb=Workbook();wb.remove(wb.active)
 for title,rows in data.items():
  ws=wb.create_sheet(title);ws.freeze_panes='A2'
  for row in rows:
   ws.append([c if c is None or isinstance(c,(int,float,bool)) else compact(c) for c in row])
   for c in ws[ws.max_row]:
    if isinstance(c.value,str):c.data_type='s'
    c.alignment=Alignment(vertical='top',wrap_text=True)
  for c in ws[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='24476A')
  ws.auto_filter.ref=ws.dimensions
  for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=30
 with Path(path).open('xb') as f:wb.save(f)

def verify_outputs(out,r,manifest):
 data=report_data(r);out=Path(out)
 for fname,expected in manifest['docx_expectations'].items():
  actual=read_docx(out/fname)
  if actual!=(expected['paragraphs'],expected['tables']):raise ValueError('DOCX readback mismatch: '+fname)
 if manifest.get('xlsx'):
  wb=load_workbook(out/manifest['xlsx'],data_only=False)
  if wb.sheetnames!=list(data):raise ValueError('Workbook sheet coverage differs')
  for title,rows in data.items():
   actual=[[c.value for c in row] for row in wb[title]]
   expected=[[None if c is None or c=='' else c if isinstance(c,(int,float,bool)) else compact(c) for c in row] for row in rows]
   if actual!=expected:raise ValueError('Workbook readback mismatch: '+title)
   if any(c.data_type=='f' for row in wb[title] for c in row):raise ValueError('Unexpected executable formula')
 for f in manifest['files']:
  if hashlib.sha256((out/f['name']).read_bytes()).hexdigest()!=f['sha256']:raise ValueError('Output hash drift: '+f['name'])
 return {'status':'STRUCTURE_AND_ALL_RENDERED_TEXT_MATCH','office_rendering':'NOT_RUN','word_pagination':'NOT_VERIFIED','engineering_semantics':'REQUIRES_HUMAN_REVIEW','docx_count':len(manifest['docx_expectations']),'xlsx':bool(manifest.get('xlsx'))}

def render(r,out,deliverables=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 if deliverables is None:deliverables=['audit','parameters','expert','supervisor','checklist']
 allowed={'audit','parameters','expert','supervisor','checklist'}
 if not set(deliverables)<=allowed or len(set(deliverables))!=len(deliverables):raise ValueError('Unknown or duplicate deliverable')
 if not deliverables:raise ValueError('No deliverables requested')
 data=report_data(r);manifest={'result_sha256':r['result_sha256'],'docx_expectations':{},'files':[],'xlsx':None};common=[r['project_label']+' / 截至 '+r['as_of'],'仅为建议性技术复核底稿；不替代设计复核、专家论证或监理/建设单位审批。',r['summary']['readiness'],'意见总数 '+str(r['summary']['opinion_total'])+'，已修改 '+str(r['summary']['modified'])+'，未修改 '+str(r['summary']['unmodified'])+'，无法核实 '+str(r['summary']['unverified']),'结果指纹 '+r['result_sha256']]
 specs={'audit':('复核报告.docx','专项方案辅助复核报告',list(data.items())),'parameters':('技术参数核查报告.docx','技术参数与工况一致性核查',[('参数核查',data['参数核查']),('算术校核',data['算术校核']),('规范依据',data['规范依据']),('待核问题',data['待核问题'])])}
 for group,label in [('expert','专家'),('supervisor','监理')]:
  ids={o['id'] for o in r['opinions'] if o['group']==group};rows=[data['意见闭环'][0]]+[row for row in data['意见闭环'][1:] if row[0] in ids];specs[group]=(label+'意见回复.docx',label+'意见逐项核对回复底稿',[(label+'意见闭环',rows)])
 for key in deliverables:
  if key=='checklist':
   fname='核查工作簿.xlsx';write_workbook(out/fname,data);manifest['xlsx']=fname
  else:
   fname,title,tables=specs[key];pars,tabs=docx_write(out/fname,title,common,tables);manifest['docx_expectations'][fname]={'paragraphs':pars,'tables':tabs}
  manifest['files'].append({'name':fname,'size':(out/fname).stat().st_size,'sha256':hashlib.sha256((out/fname).read_bytes()).hexdigest()})
 manifest['verification']=verify_outputs(out,r,manifest)
 return manifest

def main():
 ap=argparse.ArgumentParser();ap.add_argument('ledger');ap.add_argument('--out',required=True);a=ap.parse_args();lp=Path(a.ledger);ledger=json.loads(lp.read_text(encoding='utf-8'));r=audit(ledger,lp.parent);out=Path(a.out)
 manifest=render(r,out,ledger.get('deliverables'))
 for name,x in [('audit_result.json',r),('output_manifest.json',manifest)]:
  with (out/name).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
 print(json.dumps(manifest['verification'],ensure_ascii=False))
if __name__=='__main__':main()
