#!/usr/bin/env python3
"""Build a linked quantity workbook; verify formula structure and independent Decimal results.

Requires only openpyxl and the bundled ledger_engine.py. Does not run Office,
access the network, parse native DWG, or treat absent formula caches as wrong math.
"""
from __future__ import annotations
import argparse
import ast
import posixpath
import zipfile
import xml.etree.ElementTree as ET
from decimal import Decimal
import json
from pathlib import Path
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.workbook.properties import CalcProperties
from ledger_engine import evaluate, public_result, decimal, num, unit, excel_expression, require, LedgerError, significant_digits


def literal(ws,row,col,value):
    c=ws.cell(row,col)
    if isinstance(value,str):c.value=value;c.data_type='s' # never turn source text into executable formula
    else:c.value=value
    return c

def quoted(s):return '"'+str(s).replace('"','""')+'"'

def state_formula(deps,value_refs,state_refs):
    conflict=','.join(f'{state_refs[d]}="Conflict"' for d in deps)
    unknown=','.join(f'{state_refs[d]}="Unknown"' for d in deps)
    estimate=','.join(f'{state_refs[d]}="Estimate"' for d in deps)
    numeric=','.join(value_refs[d] for d in deps)
    return f'=IF(OR({conflict}),"Conflict",IF(OR({unknown},COUNT({numeric})<{len(deps)}),"Unknown",IF(OR({estimate}),"Estimate","Confirmed")))'


def make_workbook(ledger,result):
    wb=openpyxl.Workbook();wb.remove(wb.active)
    wb.calculation=CalcProperties(calcMode='auto',fullCalcOnLoad=True,forceFullCalc=True)
    headers={
      'Parameters':['id','input_value','unit','state','axis','frame','extent','component','role','source_refs','issues','assumptions','declared_state'],
      'Calculations':['id','linked_result','unit','linked_state','python_decimal_audit_value','expression_from_AST','dependency_ids','sources','issues'],
      'Sources':['source_id','file_sha256','locator','semantic_read_status','kind'],
      'Items':['item_id','category','name','component','scope','activity','measure_rule','quantity_node','linked_quantity','unit','linked_state','included_in_total','sources','expression','issues','assumptions'],
      'ScopeSummary':['category','activity','unit','confirmed_subtotal','estimated_subtotal','known_subtotal','unresolved_count','state','total_when_resolved','snapshot_unresolved_ids'],
      'Coverage':['category','status','item_ids','exception_reason'],
      'Audit':['topic','details']}
    for name,cols in headers.items():
        ws=wb.create_sheet(name)
        for c,h in enumerate(cols,1):literal(ws,1,c,h)
    refs={};states={};units={};results=result['_results'];param_rows={}
    pmap={p['id']:p for p in ledger['parameters']}
    for r,p in enumerate(ledger['parameters'],2):
        x=results[p['id']];sem=p['semantics'];param_rows[p['id']]=r
        if p.get('value') is not None:
            require(significant_digits(p['value'])<=15,'EXCEL_PRECISION_LIMIT: use compute output or an explicitly justified rounding rule')
        vals=[p['id'],float(x.value) if x.value is not None else None,p['unit'],x.state,
              sem['axis'],sem['frame'],sem['extent'],sem['component_id'],sem['role'],','.join(x.sources),
              '; '.join(x.issues),'; '.join(x.assumptions),x.state]
        for c,v in enumerate(vals,1):literal(wb['Parameters'],r,c,v)
        wb['Parameters'].cell(r,4,f'=IF(M{r}="Conflict","Conflict",IF(OR(M{r}="Unknown",COUNT(B{r})<1),"Unknown",M{r}))')
        refs[p['id']]=f'Parameters!$B${r}';states[p['id']]=f'Parameters!$D${r}';units[p['id']]=p['unit']
    for row,i in enumerate(result['calculation_order'],2):
        refs[i]=f'Calculations!$B${row}';states[i]=f'Calculations!$D${row}';units[i]=results[i].unit
    for row,i in enumerate(result['calculation_order'],2):
        ws=wb['Calculations'];r=results[i];record=result['_records'][i];tree=result['_trees'][i]
        for constant in (x for x in ast.walk(tree) if isinstance(x,ast.Constant)):
            require(significant_digits(ast.get_source_segment(record['expression'],constant))<=15,
                    'EXCEL_PRECISION_LIMIT: expression literal exceeds 15 significant digits; use exact compute or an explicit rounding rule')
        cols=[i,None,r.unit,None,num(r.value),r.expression,
              ','.join(r.dependencies),','.join(r.sources),'; '.join(r.issues)]
        for c,v in enumerate(cols,1):literal(ws,row,c,v)
        # Non-dependency conflicts need explicit resolution and a rebuild, not blind Excel edits.
        if r.issues:literal(ws,row,4,'Conflict')
        else:ws.cell(row,4,state_formula(r.dependencies,refs,states))
        expr=excel_expression(tree,record['expression'],refs,units)
        factor=unit(r.unit)[0]
        expr=f'({expr}/{num(factor)})'
        ws.cell(row,2,f'=IF(OR(D{row}="Unknown",D{row}="Conflict"),"",{expr})')
    for row,s in enumerate(ledger['sources'],2):
        for c,v in enumerate([s['id'],s['file_sha256'],s['locator'],s['read_status'],s.get('kind','')],1):literal(wb['Sources'],row,c,v)
    smap={s['id']:s for s in ledger['sources']}
    for row,item in enumerate(result['items'],2):
        r=results[item['quantity_node']]
        locs='; '.join(f'{i}:{smap[i]["locator"]}' for i in item['source_refs'])
        vals=[item['id'],item['category'],item.get('name',item['id']),item['component_id'],item['scope'],
              item['activity'],item['measure_rule'],item['quantity_node'],None,item['unit'],None,
              'yes' if item['included_in_total'] else 'no',locs,r.expression or 'source parameter',
              '; '.join(item['issues']),'; '.join(r.assumptions)]
        for c,v in enumerate(vals,1):literal(wb['Items'],row,c,v)
        ws=wb['Items']
        row_only_conflict=item['state']=='Conflict' and r.state!='Conflict'
        if row_only_conflict:literal(ws,row,11,'Conflict')
        else:ws.cell(row,11,'='+states[item['quantity_node']])
        ws.cell(row,9,f'=IF(OR(K{row}="Unknown",K{row}="Conflict"),"",{refs[item["quantity_node"]]})')
    end=len(result['items'])+1
    R=lambda col:f'Items!${col}$2:${col}${end}'
    for row,g in enumerate(result['scope_summaries'],2):
        ws=wb['ScopeSummary']
        for c,v in enumerate([g['category'],g['activity'],g['unit']],1):literal(ws,row,c,v)
        criteria=f'{R("B")},{quoted(g["category"])},{R("F")},{quoted(g["activity"])},{R("J")},{quoted(g["unit"])},{R("L")},"yes"'
        ws.cell(row,4,f'=SUMIFS({R("I")},{criteria},{R("K")},"Confirmed")')
        ws.cell(row,5,f'=SUMIFS({R("I")},{criteria},{R("K")},"Estimate")')
        ws.cell(row,6,f'=D{row}+E{row}')
        conflict=f'COUNTIFS({criteria},{R("K")},"Conflict")'
        unknown=f'COUNTIFS({criteria},{R("K")},"Unknown")'
        estimate=f'COUNTIFS({criteria},{R("K")},"Estimate")'
        ws.cell(row,7,f'={conflict}+{unknown}')
        ws.cell(row,8,f'=IF({conflict}>0,"Conflict",IF({unknown}>0,"Unknown",IF({estimate}>0,"Estimate","Confirmed")))')
        ws.cell(row,9,f'=IF(G{row}>0,"",F{row})')
        literal(ws,row,10,','.join(g['unresolved_items']))
    for row,c in enumerate(result['coverage'],2):
        vals=[c['category'],c['status'],','.join(c['rows']),(c.get('exception') or {}).get('reason','')]
        for col,v in enumerate(vals,1):literal(wb['Coverage'],row,col,v)
    audit=[('ledger_sha256',result['ledger_sha256']),
      ('scope','Supplied evidence and rules only; no native DWG geometry has been established by this engine.'),
      ('uncertainty','Unknown/Conflict results are blank with explicit status, never silently zero.'),
      ('calculation','Calculations!B contains real formulas; column E is independent Python Decimal audit output.'),
      ('cache','openpyxl does not execute Excel. Missing cached results are NOT an arithmetic verdict.'),
      ('edit','Parameter edits trigger linked Excel formulas after a real spreadsheet engine recalculates. Update source evidence/state and rerun JSON ledger for an audited revision.'),
      ('semantic constraints','Role/chain/conflict/dedup selection changes require running this script again; static Excel checks do not resolve source conflicts.'),
      ('excluded rows','Alias/exclusive rows remain visible but included_in_total=no; different activities remain distinct.'),
      ('summary','Confirmed and estimated subtotals remain separate. Total blank when unresolved nodes exist; no cross-unit grand total.'),
      ('layout','Machine-readable one-record-per-row; unmerged data; source locators and category values present.'),
      ('issues',json.dumps(result['issues'],ensure_ascii=False))]
    for row,(a,b) in enumerate(audit,2):literal(wb['Audit'],row,1,a);literal(wb['Audit'],row,2,b)
    if result.get('comparisons'):
        ws=wb.create_sheet('Comparisons')
        cols=['comparison_id','measured_node','declared_node','measured_scope','declared_scope','scope_comparable','measured_value','declared_value','difference','unit','state','reason']
        for col,h in enumerate(cols,1):literal(ws,1,col,h)
        for row,c in enumerate(result['comparisons'],2):
            values=[c['id'],c['measured_node'],c['declared_node'],json.dumps(c['measured_scope'],ensure_ascii=False),json.dumps(c['declared_scope'],ensure_ascii=False),c['measured_scope']==c['declared_scope'] and c['state']=='Comparable',None,None,None,c['unit'],c['state'],c['reason']]
            for col,v in enumerate(values,1):literal(ws,row,col,v)
            ws.cell(row,7,'='+refs[c['measured_node']]);ws.cell(row,8,'='+refs[c['declared_node']])
            ws.cell(row,9,f'=IF(AND(F{row}=TRUE,D{row}=E{row},{states[c["measured_node"]]}="Confirmed",{states[c["declared_node"]]}="Confirmed",COUNT(G{row}:H{row})=2),G{row}*{num(unit(units[c["measured_node"]])[0])}/ {num(unit(c["unit"])[0])}-H{row}*{num(unit(units[c["declared_node"]])[0])}/{num(unit(c["unit"])[0])},"")')
    if ledger.get('observations'):
        ws=wb.create_sheet('Observations')
        cols=['observation_id','source_refs','locator','original_mark','interpretation','object_id','identity_evidence','parameter_ids']
        for col,h in enumerate(cols,1):literal(ws,1,col,h)
        for row,o in enumerate(ledger['observations'],2):
            linked=[p['id'] for p in ledger['parameters'] if o['id'] in p.get('observation_ids',[])]
            vals=[o['id'],','.join(o['source_ids']),o['locator'],o['original_mark'],o['interpretation'],
                  o.get('object_id',''),o.get('identity_evidence',''),','.join(linked)]
            for col,v in enumerate(vals,1):literal(ws,row,col,v)
    for ws in wb:
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='25476A')
        for row in ws:
            for c in row:c.alignment=Alignment(vertical='top',wrap_text=True)
        for col in range(1,ws.max_column+1):ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width=22 if col<5 else 34
        ws.sheet_properties.pageSetUpPr.fitToPage=True;ws.page_setup.orientation='landscape';ws.page_setup.fitToWidth=1
    return wb


def build(ledger,out):
    out=Path(out);require(not out.exists(),'output directory already exists; use a new revision directory')
    result=evaluate(ledger);wb=make_workbook(ledger,result)
    out.mkdir(parents=True,exist_ok=False)
    (out/'ledger.snapshot.json').write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
    (out/'computed.json').write_text(json.dumps(public_result(result),ensure_ascii=False,indent=2)+'\n')
    wb.save(out/'quantities.xlsx');wb.close()
    verification=verify(ledger,out/'quantities.xlsx')
    (out/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
    return public_result(result),verification


def formula_cache_expectations(ledger,result,workbook):
    """Independent ledger expectations for every generated formula cell."""
    values={}
    def add(sheet,row,col,value):
        cell=workbook[sheet].cell(row,col)
        if cell.data_type=='f':values[(sheet,cell.coordinate)]=value
    for row,p in enumerate(ledger['parameters'],2):
        add('Parameters',row,4,result['_results'][p['id']].state)
    for row,i in enumerate(result['calculation_order'],2):
        r=result['_results'][i]
        add('Calculations',row,2,r.value);add('Calculations',row,4,r.state)
    for row,item in enumerate(result['items'],2):
        quantity=None if item['state'] in ('Unknown','Conflict') else Decimal(item['value'])
        add('Items',row,9,quantity);add('Items',row,11,item['state'])
    for row,g in enumerate(result['scope_summaries'],2):
        expected={4:Decimal(g['confirmed_subtotal']),5:Decimal(g['estimated_subtotal']),
                  6:Decimal(g['known_subtotal']),7:Decimal(len(g['unresolved_items'])),
                  8:g['state'],9:None if g['total'] is None else Decimal(g['total'])}
        for col,value in expected.items():add('ScopeSummary',row,col,value)
    for row,c in enumerate(result.get('comparisons',[]),2):
        add('Comparisons',row,7,result['_results'][c['measured_node']].value)
        add('Comparisons',row,8,result['_results'][c['declared_node']].value)
        add('Comparisons',row,9,None if c['difference'] is None else Decimal(c['difference']))
    formula_keys={(ws.title,c.coordinate) for ws in workbook for line in ws for c in line if c.data_type=='f'}
    require(set(values)==formula_keys,'INTERNAL_CACHE_COVERAGE_GAP: each formula must have an independent expectation')
    return values


def formula_cache_presence(path):
    """Distinguish absent caches from explicitly cached empty string using OOXML."""
    main='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rid='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    presence={}
    with zipfile.ZipFile(path) as z:
        workbook=ET.fromstring(z.read('xl/workbook.xml'))
        rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        targets={r.attrib['Id']:(r.attrib['Target'],r.attrib.get('TargetMode')) for r in rels}
        for sheet in workbook.findall('{'+main+'}sheets/{'+main+'}sheet'):
            target,mode=targets[sheet.attrib['{'+rid+'}id']]
            require(mode!='External','external worksheet relationship is not supported')
            member=posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join('xl',target))
            require(member.startswith('xl/') and '..' not in member.split('/'),'unsafe worksheet relationship')
            xml=ET.fromstring(z.read(member))
            for cell in xml.iter('{'+main+'}c'):
                if cell.find('{'+main+'}f') is None:continue
                cached=cell.find('{'+main+'}v');kind=cell.attrib.get('t','n')
                present=cached is not None and (cached.text is not None or kind=='str')
                presence[(sheet.attrib['name'],cell.attrib['r'])]={'present':present,'cache_type':kind,
                    'empty_string':bool(present and kind=='str' and cached.text in (None,''))}
    return presence


def cache_value_matches(expected,value):
    if expected is None:return value is None or value==''
    if isinstance(expected,str):return isinstance(value,str) and value==expected
    if type(value) not in (int,float,Decimal):return False
    measured=Decimal(str(value))
    return measured.is_finite() and abs(measured-expected)<=Decimal('0.000000001')


def verify(ledger,path):
    result=evaluate(ledger);expected=make_workbook(ledger,result)
    expected_caches=formula_cache_expectations(ledger,result,expected)
    actual=openpyxl.load_workbook(path,data_only=False);cached=openpyxl.load_workbook(path,data_only=True)
    differences=[];formula_count=0;cached_differences=[];checks=[]
    if actual.sheetnames!=expected.sheetnames:differences.append('sheet order/names changed')
    for ws in expected:
        if ws.title not in actual:continue
        got=actual[ws.title]
        if (got.max_row,got.max_column)!=(ws.max_row,ws.max_column):differences.append(ws.title+': dimensions changed')
        if list(got.merged_cells.ranges):differences.append(ws.title+': merged data cells not allowed')
        for line in ws:
            for c in line:
                other=got[c.coordinate]
                av=other.value;ev=c.value
                equal=(av==ev or av is None and ev=='')
                if not equal or (c.data_type=='f')!=(other.data_type=='f'):
                    differences.append(ws.title+'!'+c.coordinate+': value/formula differs')
                if c.data_type=='f':formula_count+=1
    if differences:
        expected.close();actual.close();cached.close()
        raise LedgerError('WORKBOOK_MISMATCH: '+'; '.join(differences[:8]))
    presence=formula_cache_presence(path)
    for (sheet,coordinate),expect in expected_caches.items():
        cache=presence.get((sheet,coordinate),{'present':False})
        record={'sheet':sheet,'cell':coordinate,'present':cache['present'],
                'expected_kind':'blank' if expect is None else 'state' if isinstance(expect,str) else 'numeric'}
        if cache['present']:
            value='' if cache.get('empty_string') else cached[sheet][coordinate].value
            matched=cache_value_matches(expect,value);record['matches']=matched
            if not matched:cached_differences.append(sheet+'!'+coordinate+': cached '+record['expected_kind']+' differs from ledger')
        checks.append(record)
    expected.close();actual.close();cached.close()
    require(not cached_differences,'CACHE_RECALC_MISMATCH: '+'; '.join(cached_differences[:12]))
    checked=sum(c['present'] for c in checks);missing=len(checks)-checked
    calc_missing=sum(not c['present'] for c in checks if c['sheet']=='Calculations' and c['cell'].startswith('B'))
    if checked==0:status='STRUCTURE_PASS_CACHE_NOT_AVAILABLE'
    elif missing:status='STRUCTURE_PASS_CACHES_PARTIAL'
    else:status='STRUCTURE_AND_ALL_FORMULA_CACHES_MATCH'
    return {'schema_version':2,'structure_and_formulas':'PASS','formula_cells':formula_count,
       'independent_decimal_calculations':len(result['calculation_order']),
       'formula_cache_expectation_count':len(expected_caches),'excel_cache_values_checked':checked,
       'excel_calculation_caches_missing':calc_missing,'all_formula_caches_missing':missing,
       'cache_check_scope':['Parameters:state','Calculations:quantity,state','Items:quantity,state',
                            'ScopeSummary:confirmed/estimated/known subtotals,unresolved count,state,total'],
       'cache_checks':checks,'numeric_cache_absolute_tolerance':'0.000000001',
       'excel_engine_execution':'NOT_EXECUTED_BY_THIS_SCRIPT','status':status,
       'cache_provenance':'Stored XML values only; matching caches do not prove Office execution or source/drawing correctness.',
       'geometry_and_source_truth':'NOT_VERIFIED_BY_ENGINE','ledger_sha256':result['ledger_sha256']}


def main():
    ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('--ledger',required=True,type=Path);b.add_argument('--out',required=True,type=Path)
    v=sub.add_parser('verify');v.add_argument('--ledger',required=True,type=Path);v.add_argument('--xlsx',required=True,type=Path)
    c=sub.add_parser('compute');c.add_argument('--ledger',required=True,type=Path)
    args=ap.parse_args();ledger=json.loads(args.ledger.read_text(encoding='utf-8'))
    if args.command=='build':_,report=build(ledger,args.out);print(json.dumps(report,ensure_ascii=False,indent=2))
    elif args.command=='verify':print(json.dumps(verify(ledger,args.xlsx),ensure_ascii=False,indent=2))
    else:print(json.dumps(public_result(evaluate(ledger)),ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (LedgerError,ValueError,OSError) as e:print('FAILED: '+str(e),file=sys.stderr);sys.exit(2)
