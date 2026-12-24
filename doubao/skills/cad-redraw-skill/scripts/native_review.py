"""Read-only general text-DXF inventory and handle-reference comparison; no repairs."""
import argparse
import hashlib
import json
import math
import re
from itertools import zip_longest
from pathlib import Path

def inventory(path):
    p=Path(path);raw=p.read_bytes()
    if raw.startswith(b'AutoCAD Binary DXF'):raise ValueError('Binary DXF needs a verified native reader')
    try:text=raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        match=re.search(rb'ANSI_(\d+)',raw[:10000]);encoding='cp'+match.group(1).decode() if match else 'cp1252'
        try:text=raw.decode(encoding)
        except (UnicodeDecodeError,LookupError):raise ValueError('Source encoding cannot be read faithfully; native reader required')
    lines=text.splitlines()
    if len(lines)%2:raise ValueError('Incomplete group-code pairs')
    pairs=[(int(lines[i].strip()),lines[i+1]) for i in range(0,len(lines),2)]
    if not pairs or pairs[-1]!=(0,'EOF'):raise ValueError('Missing EOF')
    records=[];section=None;current=None;pending=False;header=[]
    for code,value in pairs:
        if (code,value)==(0,'SECTION'):pending=True;current=None;continue
        if pending and code==2:section=value;pending=False;continue
        if section=='HEADER' and (code,value)!=(0,'ENDSEC'):header.append((code,value));continue
        if (code,value)==(0,'ENDSEC'):
            if current:records.append({'section':section,'type':current[0][1],'pairs':current})
            current=None;section=None;continue
        if code==0:
            if current:records.append({'section':section,'type':current[0][1],'pairs':current})
            current=[(code,value)]
        elif current is not None:current.append((code,value))
    handles={};refs=[]
    for i,r in enumerate(records):
        # Group 5 belongs to a DIMENSION style name in some contexts; 105 is DIMSTYLE's handle.
        hs=[v.upper() for c,v in r['pairs'] if c==(105 if r['type']=='DIMSTYLE' else 5)]
        r['handle']=hs[0] if hs else None
        if hs:
            if hs[0] in handles:raise ValueError('Duplicate object handle')
            handles[hs[0]]=i
        for c,v in r['pairs']:
            if 320<=c<=369 or c in (390,480,481,1005):
                refs.append({'source_handle':r['handle'],'source_type':r['type'],'group_code':c,'target_handle':v.upper()})
    dangling=[r for r in refs if r['target_handle']!='0' and r['target_handle'] not in handles]
    result={'path':str(p),'sha256':hashlib.sha256(raw).hexdigest(),'records':records,'header_pairs':header,'references':refs,'dangling_references':dangling,'limitations':['Group-code inventory does not determine design intent, render dimensions or authenticate vendor-specific objects.','Layout, viewport, XRECORD and unknown records retained without normalization or repair.']}
    result['review_summary']=review_summary(result)
    return result

def group_values(record, code, subclass=None):
    pairs = record['pairs']
    if subclass is not None:
        selected = []; active = False
        for c, v in pairs:
            if c == 100: active = v == subclass
            elif active: selected.append((c, v))
        pairs = selected
    return [v for c, v in pairs if c == code]

def _one(record, code, subclass=None):
    values = group_values(record, code, subclass)
    # Strip numeric/handle padding in summaries only; original pairs stay untouched.
    if code in (5,105) or 10<=code<=99 or 110<=code<=179 or 210<=code<=239 or 270<=code<=499 or 1060<=code<=1071:
        values = [v.strip() for v in values]
    return values[0] if len(values) == 1 else values or None

def _point(record, code, subclass=None):
    return [_one(record, code + delta, subclass) for delta in (0, 10, 20)]

def review_summary(data):
    """Expose distinct evidence planes; never equate storage section with model space."""
    records = data['records']; by_handle = {r['handle']:r for r in records if r['handle']}
    block_names = {r['handle']:_one(r,2) for r in records if r['type']=='BLOCK_RECORD'}
    layout_names = {_one(r,330,'AcDbLayout'):_one(r,1,'AcDbLayout') for r in records if r['type']=='LAYOUT'}
    memberships = {}; block = None
    for i,r in enumerate(records):
        if r['section']=='BLOCKS' and r['type']=='BLOCK': block=_one(r,2)
        memberships[i] = block if r['section']=='BLOCKS' else None
        if r['type']=='ENDBLK': block=None
    # Named dictionary edges establish application-record ownership without parsing its semantics.
    edges = {}; parents = {}
    for r in records:
        if r['type'] not in ('DICTIONARY','ACDBDICTIONARYWDFLT'):continue
        key=None
        for c,v in r['pairs']:
            if c==3:key=v
            elif c in (350,360) and key is not None:
                edges[(r['handle'],v.upper())]=key;parents.setdefault(v.upper(),[]).append(r['handle']);key=None
    def paths(handle, seen=()):
        if not handle or handle in seen:return [['UNRESOLVED_OR_CYCLIC_OWNER']]
        ps=parents.get(handle,[])
        if not ps:return [[]]
        return [prefix+[edges[(owner,handle)]] for owner in ps for prefix in paths(owner,seen+(handle,))]
    def space(i,r):
        owner=_one(r,330,'AcDbEntity') or _one(r,330)
        block_name=memberships[i] or block_names.get(str(owner).upper())
        layout=_one(r,410,'AcDbEntity') or _one(r,410) or layout_names.get(str(owner).upper())
        flag=_one(r,67,'AcDbEntity') or _one(r,67)
        if block_name and not block_name.startswith('*Model_Space') and not block_name.startswith('*Paper_Space'):
            plane='BLOCK_DEFINITION'
        elif flag=='1' or (isinstance(layout,str) and layout!='Model') or (block_name and block_name.startswith('*Paper_Space')):plane='PAPER_SPACE'
        elif flag in (None,'0') and (r['section']=='ENTITIES' or block_name=='*Model_Space'):plane='MODEL_SPACE'
        else:plane='UNRESOLVED'
        return {'plane':plane,'layout_name':layout,'block_name':block_name,'owner_handle':owner,'group67':flag,'section':r['section']}
    summary={'layouts':[],'viewports':[],'dimensions':[],'application_records':[],'block_references':[],'xdata':[]}
    for i,r in enumerate(records):
        base={'handle':r['handle'],'record_index':i,'source_section':r['section']}
        app=None;payload=[]
        def save_xdata():
            if app is not None:
                summary['xdata'].append({**base,'source_type':r['type'],'application':app,'source_name':_one(r,2) if r['type']=='BLOCK_RECORD' else None,'dictionary_paths':paths(r['handle']), 'space':space(i,r),'payload_pairs':list(payload)})
        for code,value in r['pairs']:
            if code==1001:
                save_xdata();app=value;payload=[]
            elif app is not None and code>=1000:payload.append((code,value))
        save_xdata()
        if r['type']=='LAYOUT':
            summary['layouts'].append({**base,'name':_one(r,1,'AcDbLayout'),'tab_order':_one(r,71,'AcDbLayout'),
                'plot_settings':{name:_one(r,code,'AcDbPlotSettings') for name,code in [('device',2),('paper_name',4),('units',72),('rotation',73),('plot_type',74),('scale_numerator',142),('scale_denominator',143),('standard_scale',147),('flags',70)]},
                'paper_size':[_one(r,44,'AcDbPlotSettings'),_one(r,45,'AcDbPlotSettings')],
                'margins':[_one(r,c,'AcDbPlotSettings') for c in (40,41,42,43)],
                'plot_origin':[_one(r,c,'AcDbPlotSettings') for c in (46,47)],'owner_handle':_one(r,330),
                'raw_subclasses_present':group_values(r,100)})
        elif r['type']=='VIEWPORT':
            summary['viewports'].append({**base,'space':space(i,r),'viewport_id':_one(r,69),
                'paper_center':_point(r,10),'paper_size':[_one(r,40),_one(r,41)],
                'model_view_center':_point(r,12),'model_view_target':_point(r,17),'view_direction':_point(r,16),
                'model_view_height':_one(r,45),'twist_angle':_one(r,51),'status':_one(r,68),
                'flags':_one(r,90),'frozen_layer_handles':group_values(r,331),'clip_boundary_handle':_one(r,340)})
        elif r['type']=='DIMENSION':
            block_name=_one(r,2);cache=_one(r,42)
            try:cache_valid=math.isfinite(float(cache)) and float(cache)>=0 if cache is not None else False
            except (TypeError,ValueError):cache_valid=False
            summary['dimensions'].append({**base,'space':space(i,r),'dimension_type':_one(r,70),'text_override':_one(r,1),
                'definition_points':{str(c):_point(r,c) for c in (10,13,14,15,16)},'text_location':_point(r,11),
                'angle':_one(r,50),'measurement_cache':cache,'measurement_cache_valid':cache_valid,
                'render_block':block_name,'render_block_present':bool(block_name and block_name in block_names.values()),
                'notice':'Definition points, text override, cache and render block are separate; no automatic dimension or compliance verdict.'})
        elif r['type']=='XRECORD':
            summary['application_records'].append({**base,'dictionary_paths':paths(r['handle']),
                'owner_handle':_one(r,330),'payload_pairs':r['pairs'],
                'notice':'Preserve all application values; dictionary keys are locators, not authenticated semantics.'})
        elif r['type']=='INSERT':
            summary['block_references'].append({**base,'name':_one(r,2),'space':space(i,r),
                'insert_point':_point(r,10),'scale':[_one(r,c) for c in (41,42,43)],'rotation':_one(r,50)})
    return summary

def _summary_changes(a,b,category):
    """Use logical names only when unique; unstable handles remain raw evidence."""
    def key(r):
        if category=='layouts':return r['name']
        if category=='viewports':return json.dumps([r['space']['plane'],r['space']['layout_name'] or r['space']['block_name'],r['viewport_id']])
        if category=='application_records':return json.dumps(r['dictionary_paths'])
        if category=='xdata':return json.dumps([r['source_type'],r['source_name'] or r['space']['layout_name'] or r['space']['block_name'] or r['handle'],r['application']])
        return r['handle']
    buckets=[]
    for rows in (a,b):
        groups={}
        for r in rows:groups.setdefault(key(r),[]).append(r)
        buckets.append(groups)
    output=[]
    for k in sorted(set(buckets[0])|set(buckets[1]),key=str):
        left=buckets[0].get(k,[]);right=buckets[1].get(k,[])
        def payload(r):return {n:v for n,v in r.items() if n not in ('handle','record_index','owner_handle','source_section')}
        if len(left)==len(right)==1:
            x,y=payload(left[0]),payload(right[0]);fields=[n for n in sorted(set(x)|set(y)) if x.get(n)!=y.get(n)]
            if fields:output.append({'key':k,'changed_fields':fields,'before':left[0],'after':right[0],'pairing':'UNIQUE_LOGICAL_LOCATOR'})
        elif left!=right:output.append({'key':k,'before_candidates':left,'after_candidates':right,'pairing':'UNRESOLVED_MULTIPLE_OR_MISSING_CANDIDATES'})
    return output

def compare(before,after):
    a,b=inventory(before),inventory(after)
    amap={r['handle']:r for r in a['records'] if r['handle']};bmap={r['handle']:r for r in b['records'] if r['handle']}
    changes=[{'handle':h,'before':amap.get(h),'after':bmap.get(h),'nature':'UNDETERMINED_REQUIRES_GEOMETRY_OR_RECORD_CONTEXT'} for h in sorted(set(amap)|set(bmap)) if amap.get(h)!=bmap.get(h)]
    summaries={'before':a['review_summary'],'after':b['review_summary']}
    focused={k:_summary_changes(summaries['before'][k],summaries['after'][k],k) for k in ('layouts','viewports','application_records','xdata','dimensions')}
    return {'before_sha256':a['sha256'],'after_sha256':b['sha256'],'changes':changes,'review_summaries':summaries,'focused_changes':focused,'header_changed':a['header_pairs']!=b['header_pairs'],'header_before':a['header_pairs'],'header_after':b['header_pairs'],'before_dangling':a['dangling_references'],'after_dangling':b['dangling_references'],'unhandled_records_comparison':[{'before':r,'after':s} for r,s in zip_longest([r for r in a['records'] if not r['handle']],[r for r in b['records'] if not r['handle']]) if r!=s],'record_count_before':len(a['records']),'record_count_after':len(b['records']),'not_a_design_change_verdict':True}

def assert_safe_removal(path,handles):
    data=inventory(path);selected={h.upper() for h in handles}
    available={r['handle'] for r in data['records'] if r['handle']}
    if not selected<=available:raise ValueError('Requested handle is not present; cannot infer removal safety')
    incoming=[r for r in data['references'] if r['target_handle'] in selected and r['source_handle'] not in selected]
    if incoming:raise ValueError('Removal would break object references; preserve objects and review vendor dependencies')
    return {'requested_handles':sorted(selected),'incoming_references':incoming,'removed':False,'notice':'No source modification performed; no incoming registered handle is not proof of redundancy.'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source');ap.add_argument('--compare');ap.add_argument('--out',required=True);a=ap.parse_args()
    result=compare(a.source,a.compare) if a.compare else inventory(a.source)
    with Path(a.out).open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
if __name__=='__main__':main()
