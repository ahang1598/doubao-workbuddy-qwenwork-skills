#!/usr/bin/env python3
"""UTF-8 AC1024 DXF native entity writer and strict subset reader."""
import hashlib,json
from pathlib import Path
from decimal import Decimal
from geometry import validate,number,textnum,UNITS,entity_points

def ascii_text(s):
 result=[]
 for c in str(s):
  if 32<=ord(c)<127:result.append(c)
  elif ord(c)<=0xffff:result.append('\\U+'+format(ord(c),'04X'))
  else:
   cp=ord(c)-0x10000;result.extend(['\\U+'+format(0xd800+(cp>>10),'04X'),'\\U+'+format(0xdc00+(cp&1023),'04X')])
 return ''.join(result)

def write_dxf(ledger,path,page=None):
 """Use a maintained DXF implementation for ownership, tables and native classes."""
 import ezdxf
 audit=validate(ledger);path=Path(path)
 if path.suffix.lower()!='.dxf':raise ValueError('DXF output must use .dxf; DWG renaming forbidden')
 if path.exists():raise FileExistsError(path)
 doc=ezdxf.new('R2010');doc.units=UNITS[ledger['model_units']]
 doc.linetypes.new('DASHED',dxfattribs={'description':'Dash','pattern':[9,6,-3]})
 doc.linetypes.new('CENTER',dxfattribs={'description':'Center','pattern':[18,12,-3,0,-3]})
 doc.header['$LUPREC']=6
 for layer,spec in ledger['layers'].items():
  attrs={'color':spec['color'],'linetype':spec.get('linetype','CONTINUOUS'),'lineweight':spec.get('lineweight',25)}
  if layer in doc.layers:doc.layers.get(layer).update_dxf_attribs(attrs)
  else:doc.layers.new(layer,dxfattribs=attrs)
 if ledger.get('font_file'):doc.styles.get('Standard').dxf.font=ledger['font_file']
 def entity(e,space):
  pts=[tuple(float(v) for v in p) for p in entity_points(ledger,e)]
  attrs={'layer':e['layer'],'linetype':ledger['layers'][e['layer']].get('linetype','CONTINUOUS'),'lineweight':ledger['layers'][e['layer']].get('lineweight',25)}
  kind=e['type']
  if kind=='LINE':space.add_line(pts[0],pts[1],dxfattribs=attrs)
  elif kind=='LWPOLYLINE':space.add_lwpolyline(pts,close=e['closed'],dxfattribs=attrs)
  elif kind=='TEXT':space.add_text(e['text'],dxfattribs={**attrs,'insert':pts[0],'height':float(number(e['height'])),'rotation':float(number(e.get('rotation','0')))})
  elif kind=='CIRCLE':space.add_circle(pts[0],float(number(e['radius'])),dxfattribs=attrs)
  elif kind=='ARC':space.add_arc(pts[0],float(number(e['radius'])),float(number(e['start_angle'])),float(number(e['end_angle'])),dxfattribs=attrs)
  elif kind=='INSERT':space.add_blockref(e['block'],pts[0],dxfattribs=attrs)
  elif kind=='HATCH':
   hatch=space.add_hatch(dxfattribs=attrs)
   if e['pattern']=='SOLID':hatch.set_solid_fill(color=256)
   else:hatch.set_pattern_fill('ANSI31',color=256,scale=1,definition=[[45,(0,0),(0,float(number(e.get('spacing','1')))),[]]])
   hatch.paths.add_polyline_path(pts,is_closed=True)
 for name,children in ledger.get('blocks',{}).items():
  block=doc.blocks.new(name)
  for e in sorted(children,key=lambda e:e['type']!='HATCH'):entity(e,block)
 expected=[e for e in sorted(ledger['entities'],key=lambda e:e['type']!='HATCH') if page is None or e['page']==page]
 for e in expected:entity(e,doc.modelspace())
 # Layout is opt-in: model geometry stays 1:1 regardless of plotting scale.
 for p in ledger['pages']:
  cfg=p.get('paper_layout')
  if cfg and (page is None or page==p['id']):
   layout=doc.layouts.new(p['id']);width,height=map(float,cfg['paper_size_mm']);cx,cy=map(float,cfg['view_center']);den=float(number(p['plot_scale_denominator']))
   layout.page_setup(size=(width,height),margins=(0,0,0,0),units='mm')
   for vp in list(layout.query('VIEWPORT')):
    layout.delete_entity(vp)
   layout.add_viewport(center=(width/2,height/2),size=(width,height),view_center_point=(cx,cy),view_height=height*den,dxfattribs={'status':2})
 with path.open('x',encoding='utf-8',newline='\n') as stream:doc.write(stream)
 loaded=ezdxf.readfile(path);external_audit=loaded.audit()
 if external_audit.has_errors or external_audit.has_fixes:raise ValueError('DXF library reports invalid native object graph')
 read=read_dxf(path);verify_native(ledger,read,expected)
 block_expected=[e for block in ledger.get('blocks',{}).values() for e in sorted(block,key=lambda e:e['type']!='HATCH')]
 if block_expected:
  block_read={**read,'entities':[{'type':rec[0][1],'pairs':rec} for rec in read['blocks'] if rec[0][1] in ('LINE','LWPOLYLINE','TEXT','CIRCLE','ARC','INSERT','HATCH')]}
  verify_native(ledger,block_read,block_expected)
 return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'size':path.stat().st_size,'entities':len(expected),'reader':'ezdxf native writer and independent bundled primitive readback; CAD GUI not run','audit':audit}

def read_dxf(path):
 p=Path(path)
 if p.suffix.lower()!='.dxf':raise ValueError('File extension is not .dxf')
 data=p.read_bytes()
 try:lines=data.decode('utf-8-sig').splitlines()
 except UnicodeDecodeError:raise ValueError('Expected text DXF, not binary DWG or arbitrary bytes')
 if len(lines)%2:raise ValueError('Odd DXF group-code lines')
 pairs=[]
 for i in range(0,len(lines),2):
  try:code=int(lines[i])
  except ValueError:raise ValueError('Non-numeric DXF group code')
  value=lines[i+1]
  if code==1:value=ascii_text(value)
  if code in (10,20,11,21):
   d=Decimal(value);value=str(int(d)) if d.is_finite() and d==d.to_integral_value() else format(d,'f')
  pairs.append((code,value))
 if not pairs or pairs[-1]!=(0,'EOF'):raise ValueError('DXF EOF missing')
 sections=[];section=None;records=[];current=None;entities=[];blocks=[];layers=[];headers={};variable=None
 for code,value in pairs:
  if (code,value)==(0,'SECTION'):section='PENDING';current=None;continue
  if section=='PENDING' and code==2:section=value;sections.append(value);continue
  if (code,value)==(0,'ENDSEC'):
   if current is not None:records.append((section,current));current=None
   section=None;continue
  if section=='HEADER':
   if code==9:variable=value
   elif variable:headers[variable]=value;variable=None
   continue
  if code==0:
   if current is not None:records.append((section,current))
   current=[(code,value)]
  elif current is not None:current.append((code,value))
 for sec,rec in records:
  kind=rec[0][1]
  if sec=='ENTITIES':
   if kind=='VIEWPORT':continue # paper-space viewport is not model redraw geometry
   if kind not in ('LINE','LWPOLYLINE','TEXT','CIRCLE','ARC','INSERT','HATCH'):raise ValueError('Unsupported or image-only native entity')
   entities.append({'type':kind,'pairs':rec})
  if sec=='BLOCKS':blocks.append(rec)
  if sec=='TABLES' and kind=='LAYER':layers.append(next(v for c,v in rec if c==2))
 if headers.get('$ACADVER')!='AC1024' or headers.get('$INSUNITS') not in ('4','6'):raise ValueError('DXF version/units mismatch')
 if not {'HEADER','TABLES','BLOCKS','ENTITIES','OBJECTS'}<=set(sections):raise ValueError('DXF required sections missing')
 if not entities:raise ValueError('No native editable entities')
 handles=[v for c,v in pairs if c==5]
 if len(handles)!=len(set(handles)):raise ValueError('Duplicate native handles')
 return {'version':headers['$ACADVER'],'units':int(headers['$INSUNITS']),'entities':entities,'blocks':blocks,'layers':layers,'sections':sections}

def values(e,code):return [v for c,v in e['pairs'] if c==code]

def verify_native(ledger,read,expected=None):
 expected=expected or sorted(ledger['entities'],key=lambda e:e['type']!='HATCH')
 if read['units']!=UNITS[ledger['model_units']]:raise ValueError('Native model units changed')
 if len(read['entities'])!=len(expected):raise ValueError('Native entity coverage count differs')
 for original,actual in zip(expected,read['entities']):
  if original['type']!=actual['type'] or values(actual,8)!=[original['layer']]:raise ValueError('Native type/layer readback mismatch')
  pts=entity_points(ledger,original);kind=original['type']
  if kind=='LINE':coords=[(10,pts[0][0]),(20,pts[0][1]),(11,pts[1][0]),(21,pts[1][1])]
  elif kind in ('LWPOLYLINE','HATCH'):
   x=values(actual,10);y=values(actual,20)
   if kind=='HATCH':x=x[1:];y=y[1:]
   if [number(v) for v in x]!=[p[0] for p in pts] or [number(v) for v in y]!=[p[1] for p in pts]:raise ValueError('Native polygon vertices differ')
   coords=[]
  else:coords=[(10,pts[0][0]),(20,pts[0][1])]
  for code,value in coords:
   if not values(actual,code) or abs(number(values(actual,code)[0])-value)>max(Decimal('0.000000001'),abs(value)*Decimal('0.000000000000001')):raise ValueError('Native coordinate mismatch')
  if kind=='TEXT':
   if values(actual,1)!=[ascii_text(original['text'])]:raise ValueError('Native TEXT not preserved')
   if number(values(actual,40)[0])!=number(original['height']) or number((values(actual,50) or ['0'])[0])!=number(original.get('rotation','0')):raise ValueError('Native text size/rotation changed')
  if kind=='LWPOLYLINE' and (values(actual,70)!=['1' if original.get('closed') else '0'] or int(values(actual,90)[0])!=len(pts)):raise ValueError('Polyline closure/vertex count changed')
  if kind=='HATCH' and values(actual,2)!=[original['pattern']]:raise ValueError('Native hatch pattern changed')
  if kind in ('CIRCLE','ARC') and number(values(actual,40)[0])!=number(original['radius']):raise ValueError('Native circle/arc radius differs')
  if kind=='ARC' and any(number(values(actual,code)[0])!=number(original[key]) for code,key in ((50,'start_angle'),(51,'end_angle'))):raise ValueError('Native arc sweep differs')
  if kind=='INSERT' and values(actual,2)!=[original['block']]:raise ValueError('Native block reference differs')
 return {'status':'NATIVE_SUBSET_READBACK_MATCH','entities':len(expected),'independent_CAD_GUI':'NOT_RUN'}
