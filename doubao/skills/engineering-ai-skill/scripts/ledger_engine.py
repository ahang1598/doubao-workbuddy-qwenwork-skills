#!/usr/bin/env python3
"""Typed evidence ledger, restricted arithmetic DAG, scope controls. Offline only."""
from __future__ import annotations
import ast
import copy
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_UP
import hashlib
import json
import re
from typing import Any

STATES=('Confirmed','Estimate','Unknown','Conflict')
RANK={s:i for i,s in enumerate(STATES)}
# SI factor and (length, mass) dimensional exponents. Counts are dimensionless;
# their semantic purpose remains explicit in extent/quantity_kind and row rules.
UNITS={'1':('1',(0,0)),'count':('1',(0,0)),'m':('1',(1,0)),
 'mm':('0.001',(1,0)),'cm':('0.01',(1,0)),'m2':('1',(2,0)),
 'mm2':('0.000001',(2,0)),'m3':('1',(3,0)),'mm3':('0.000000001',(3,0)),
 'kg':('1',(0,1)),'t':('1000',(0,1))}
IDENT=re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,63}$')
SHA=re.compile(r'^[0-9a-f]{64}$')
SEMANTIC_FIELDS={'axis','frame','extent','component_id','revision','quantity_kind','role'}
AXES={'x','y','z','radial','path','none'}
FRAMES={'inner','outer','centerline','none'}
EXTENTS={'clear','gross','exposed','embedded','total','not_applicable'}

class LedgerError(ValueError):
    pass

def require(ok,msg):
    if not ok:raise LedgerError(msg)

def decimal(value):
    require(type(value) in (str,int,float,Decimal),'numeric input must be decimal text/number, not bool')
    try:d=Decimal(str(value))
    except InvalidOperation as e:raise LedgerError('invalid decimal input') from e
    require(d.is_finite() and len(d.as_tuple().digits)<=40 and abs(d.adjusted())<=40,'nonfinite or excessive decimal')
    return d

def num(v):
    if v is None:return None
    if v==0:return '0'
    # format(...,'f') is context-independent; Decimal.normalize() can round at
    # the caller's precision and must not canonicalize source lexemes.
    rendered=format(v,'f')
    return rendered.rstrip('0').rstrip('.') if '.' in rendered else rendered

def unit(name):
    require(name in UNITS,'unsupported unit: '+str(name))
    f,d=UNITS[name];return Decimal(f),d

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def parse_expression(value):
    require(isinstance(value,str) and 0<len(value)<=1200,'expression must be bounded string')
    try:t=ast.parse(value,mode='eval')
    except (SyntaxError,ValueError) as e:raise LedgerError('invalid arithmetic expression') from e
    require(len(list(ast.walk(t)))<=300,'expression too large')
    def check(n):
        if isinstance(n,ast.Expression):check(n.body)
        elif isinstance(n,ast.Name):require(bool(IDENT.fullmatch(n.id)),'invalid identifier')
        elif isinstance(n,ast.Constant):
            require(type(n.value) in (int,float),'only numeric literals allowed')
            decimal(ast.get_source_segment(value,n))
        elif isinstance(n,ast.BinOp):
            require(isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)),'unsupported arithmetic operator')
            check(n.left);check(n.right)
        elif isinstance(n,ast.UnaryOp):
            require(isinstance(n.op,(ast.UAdd,ast.USub)),'unsupported unary operator');check(n.operand)
        else:raise LedgerError('unsafe expression node: '+type(n).__name__)
    check(t)
    names=sorted({n.id for n in ast.walk(t) if isinstance(n,ast.Name)})
    require(bool(names),'calculation node must reference ledger parameters, not only constants')
    return t,names

def canonical_tree(tree,expression):
    """Typed AST signature with exact Decimal lexemes, never binary float repr."""
    def render(n):
        if isinstance(n,ast.Expression):return render(n.body)
        if isinstance(n,ast.Constant):return ('decimal',num(decimal(ast.get_source_segment(expression,n))))
        if isinstance(n,ast.Name):return ('reference',n.id)
        if isinstance(n,ast.UnaryOp):return (type(n.op).__name__,render(n.operand))
        return (type(n.op).__name__,render(n.left),render(n.right))
    return render(tree)

def render_expression(tree,expression):
    """Readable canonical expression preserving decimal value and AST grouping."""
    def emit(n,parent_precedence=0):
        if isinstance(n,ast.Expression):return emit(n.body)
        if isinstance(n,ast.Constant):return num(decimal(ast.get_source_segment(expression,n)))
        if isinstance(n,ast.Name):return n.id
        if isinstance(n,ast.UnaryOp):
            out=('+' if isinstance(n.op,ast.UAdd) else '-')+emit(n.operand,3)
            return '('+out+')' if 3<parent_precedence else out
        precedence=1 if isinstance(n.op,(ast.Add,ast.Sub)) else 2
        op={ast.Add:' + ',ast.Sub:' - ',ast.Mult:' * ',ast.Div:' / '}[type(n.op)]
        out=emit(n.left,precedence)+op+emit(n.right,precedence+1)
        return '('+out+')' if precedence<parent_precedence else out
    return emit(tree)

def significant_digits(value):
    digits=list(decimal(value).as_tuple().digits)
    while len(digits)>1 and digits[-1]==0:digits.pop()
    return len(digits)

@dataclass
class Result:
    id:str
    value:Decimal|None
    unit:str
    state:str
    semantics:dict
    sources:list[str]
    issues:list[str]=field(default_factory=list)
    assumptions:list[str]=field(default_factory=list)
    expression:str|None=None
    dependencies:list[str]=field(default_factory=list)
    decimals:int|None=None
    @property
    def si(self):return None if self.value is None else self.value*unit(self.unit)[0]
    @property
    def dims(self):return unit(self.unit)[1]
    def public(self):
        displayed=self.value
        if displayed is not None and self.decimals is not None:
            displayed=displayed.quantize(Decimal(1).scaleb(-self.decimals),rounding=ROUND_HALF_UP)
        return {'id':self.id,'value':num(self.value),'display_value':num(displayed),'unit':self.unit,
                'state':self.state,'semantics':self.semantics,'sources':self.sources,'issues':self.issues,
                'assumptions':self.assumptions,'expression':self.expression,'dependencies':self.dependencies,
                'expression_hash':hashlib.sha256(self.expression.encode()).hexdigest() if self.expression else None}


def eval_tree(tree,expression,results):
    """Evaluate typed quantities in SI; unknown operands never become numeric zero."""
    def calc(n):
        if isinstance(n,ast.Expression):return calc(n.body)
        if isinstance(n,ast.Constant):return decimal(ast.get_source_segment(expression,n)),(0,0)
        if isinstance(n,ast.Name):
            r=results[n.id];return r.si,r.dims
        if isinstance(n,ast.UnaryOp):
            v,d=calc(n.operand);return (None if v is None else v if isinstance(n.op,ast.UAdd) else -v),d
        a,da=calc(n.left);b,db=calc(n.right)
        if isinstance(n.op,(ast.Add,ast.Sub)):
            require(da==db,'UNIT_DIMENSION_MISMATCH in addition/subtraction')
            v=None if a is None or b is None else a+b if isinstance(n.op,ast.Add) else a-b
            return v,da
        if isinstance(n.op,ast.Mult):return (None if a is None or b is None else a*b),tuple(x+y for x,y in zip(da,db))
        dims=tuple(x-y for x,y in zip(da,db))
        require(b is None or b!=0,'DIVISION_BY_ZERO')
        return (None if a is None or b is None else a/b),dims
    with localcontext() as c:
        c.prec=40
        return calc(tree)


def validate_semantics(s):
    require(isinstance(s,dict) and SEMANTIC_FIELDS<=set(s),'typed semantics fields required')
    require(s['axis'] in AXES and s['frame'] in FRAMES and s['extent'] in EXTENTS,'invalid axis/frame/extent')
    require(all(isinstance(s[k],str) and bool(s[k].strip()) for k in ('component_id','revision','quantity_kind','role')),
            'component/revision/quantity kind must be explicit')


def validate_physical_type(semantics,unit_name):
    kinds={'length':(1,0),'area':(2,0),'volume':(3,0),'mass':(0,1),'count':(0,0),'ratio':(0,0),'scalar':(0,0)}
    require(semantics['quantity_kind'] in kinds,'unsupported physical quantity kind')
    require(unit(unit_name)[1]==kinds[semantics['quantity_kind']],'PHYSICAL_TYPE_UNIT_MISMATCH')


def evaluate(ledger):
    with localcontext() as context:
        context.prec=40
        return _evaluate(ledger)

def _evaluate(ledger):
    require(ledger.get('schema_version')==1,'schema_version must be 1')
    observation_map={}
    for o in ledger.get('observations',[]):
        require(o.get('id') and o['id'] not in observation_map,'duplicate observation')
        require(o.get('interpretation') in ('physical_instance','identifier','floor_label','projection','unresolved'),'unknown observation interpretation')
        require(o.get('source_ids') and o.get('locator') and o.get('original_mark'),'observation source/mark required')
        if o['interpretation']=='physical_instance':require(o.get('identity_evidence') and o.get('object_id'),'physical count needs symbol identity evidence and object identity')
        observation_map[o['id']]=o

    sources=ledger.get('sources',[]);params=ledger.get('parameters',[]);nodes=ledger.get('calculations',[])
    require(isinstance(sources,list) and isinstance(params,list) and isinstance(nodes,list),'source/parameter/calculation lists required')
    require(0<len(params)<=5000 and len(nodes)<=5000,'parameter/node count unsupported')
    source_map={}
    for s in sources:
        require(s.get('id') and s['id'] not in source_map,'duplicate/missing source id')
        require(SHA.fullmatch(s.get('file_sha256','')) and bool(s.get('locator')),'source hash and locator required')
        require(s.get('read_status') in ('verified','partial','unreadable'),'source semantic read_status required')
        source_map[s['id']]=s
    for o in observation_map.values():
        require(isinstance(o['source_ids'],list) and all(s in source_map for s in o['source_ids']),
                'observation references unknown source')
    def refs(row):
        x=row.get('sources',[])
        require(isinstance(x,list) and x and all(i in source_map for i in x),'every parameter needs known source references')
        return sorted(set(x))
    results={};records={};issues=[]
    for p in params:
        i=p.get('id');require(isinstance(i,str) and IDENT.fullmatch(i) and i not in records,'invalid/duplicate parameter id')
        records[i]=p;validate_semantics(p.get('semantics'));unit(p.get('unit'));validate_physical_type(p['semantics'],p['unit'])
        state=p.get('state');require(state in STATES,'invalid parameter state')
        rs=refs(p);assumptions=p.get('assumptions',[])
        require(isinstance(assumptions,list) and all(isinstance(a,str) for a in assumptions),'assumptions must be string list')
        if state in ('Unknown','Conflict'):
            require(p.get('value') is None and bool(p.get('reason')),'Unknown/Conflict must keep null value and explicit reason')
            value=None
        else:
            value=decimal(p.get('value'))
            if p['unit']=='count' or p['semantics']['quantity_kind']=='count':require(value>=0 and value==value.to_integral_value(),'count must be a nonnegative integer')
            if state=='Confirmed':require(all(source_map[s]['read_status']=='verified' for s in rs),'unread source cannot justify Confirmed input')
            else:require(ledger.get('allow_estimates') is True and bool(assumptions),'Estimate requires user permission and assumptions')
        if p.get('observation_ids'):
            require(isinstance(p['observation_ids'],list) and all(o in observation_map for o in p['observation_ids']),'unknown observation identity')
            obs=[observation_map[o] for o in p['observation_ids']]
            require(all(set(o['source_ids'])<=set(source_map) for o in obs),'unknown observation source')
            valid=all(o['interpretation']=='physical_instance' and all(source_map[s]['read_status']=='verified' for s in o['source_ids']) for o in obs)
            if not valid:
                state='Conflict' if state=='Conflict' else 'Unknown';value=None;issues.append({'type':'UNPROVEN_SYMBOL_IDENTITY','id':i})
            elif p['semantics']['quantity_kind']=='count' and value is not None:
                require(value==len({o['object_id'] for o in obs}),'COUNT_DIFFERS_FROM_UNIQUE_PHYSICAL_INSTANCES')
            # Observation evidence is part of the dependency trace even when it
            # downgrades the value. Never hide it behind parameter-only sources.
            rs=sorted(set(rs)|{s for o in obs for s in o['source_ids']})
        results[i]=Result(i,value,p['unit'],state,copy.deepcopy(p['semantics']),rs,
                          [p['reason']] if p.get('reason') else [],assumptions)
    # Conflicting evidence for the exact same typed dimension is retained, not silently preferred.
    typed_groups={}
    for i,r in results.items():
        key=tuple(r.semantics[k] for k in sorted(SEMANTIC_FIELDS))
        typed_groups.setdefault(key,[]).append(i)
    for ids in typed_groups.values():
        vals={results[i].si for i in ids if results[i].value is not None}
        if len(vals)>1:
            for i in ids:results[i].state='Conflict';results[i].value=None;results[i].issues.append('SOURCE_VALUE_CONFLICT: '+','.join(ids))
            issues.append({'type':'SOURCE_VALUE_CONFLICT','ids':ids})
    for constraint in ledger.get('constraints',[]):
        require(constraint.get('kind')=='sum_equals','unsupported constraint')
        target=constraint.get('total');parts=constraint.get('parts',[])
        require(target in results and parts and all(i in results for i in parts),'constraint references must be parameters')
        ids=[target]+parts;expected=constraint.get('semantics',{});bad=[]
        for i in ids:
            if any(results[i].semantics.get(k)!=v for k,v in expected.items()):bad.append('CONSTRAINT_SEMANTIC_MISMATCH')
        if len({results[i].dims for i in ids})>1:bad.append('CONSTRAINT_UNIT_MISMATCH')
        if not bad and any(results[i].value is None for i in ids):
            results[target].state=max((results[i].state for i in ids),key=RANK.get)
            results[target].value=None;results[target].issues.append('INCOMPLETE_DIMENSION_CHAIN')
            continue
        tolerance=decimal(constraint.get('tolerance_si','0'));require(tolerance>=0,'negative tolerance')
        if not bad and abs(sum((results[i].si for i in parts),Decimal('0'))-results[target].si)>tolerance:bad.append('DIMENSION_CHAIN_CONFLICT')
        if bad:
            for i in ids:results[i].state='Conflict';results[i].value=None;results[i].issues.extend(bad)
            issues.append({'type':bad[0],'ids':ids,'constraint_id':constraint.get('id')})
    trees={};dependencies={};order=[];visiting=set();done=set()
    for n in nodes:
        i=n.get('id');require(isinstance(i,str) and IDENT.fullmatch(i) and i not in records,'invalid/duplicate calculation id')
        records[i]=n;unit(n.get('unit'));validate_semantics(n.get('semantics'));validate_physical_type(n['semantics'],n['unit'])
        tree,deps=parse_expression(n.get('expression'));trees[i]=tree;dependencies[i]=deps
        require(n.get('decimals') is None or type(n['decimals']) is int and 0<=n['decimals']<=12,'invalid output precision')
    for i,deps in dependencies.items():require(all(d in records for d in deps),'undefined dependency in '+i)
    def visit(i):
        if i in done:return
        require(i not in visiting,'CYCLIC_DAG at '+i);visiting.add(i)
        for d in dependencies.get(i,[]):
            if d in trees:visit(d)
        visiting.remove(i);done.add(i);order.append(i)
    for i in trees:visit(i)
    for i in order:
        n=records[i];deps=dependencies[i];dep_results=[results[d] for d in deps]
        state=max((r.state for r in dep_results),key=RANK.get);errs=[]
        requirements=n.get('requires',{})
        require(isinstance(requirements,dict) and set(requirements)==set(deps),'DIMENSION_REQUIREMENTS_MISSING: requires must cover every direct dependency')
        for dep,tags in requirements.items():
            require(isinstance(tags,dict) and {'axis','frame','extent','role'}<=set(tags) and set(tags)<=SEMANTIC_FIELDS,'invalid or incomplete semantic requirement')
            if any(results[dep].semantics.get(k)!=v for k,v in tags.items()):errs.append('DIMENSION_ROLE_MISMATCH:'+dep)
        if n.get('repeat_factor_id'):
            repeat=n['repeat_factor_id'];require(repeat in deps and n.get('repeat_evidence') and n.get('repeat_basis') in ('distinct_instances','continuous_object','unknown'),'repeat relationship evidence required')
            if n['repeat_basis']!='distinct_instances':errs.append('REPEAT_NOT_DISTINCT_PHYSICAL_OBJECTS')
        value=None
        try:
            si,dims=eval_tree(trees[i],n['expression'],results)
            require(dims==unit(n['unit'])[1],'OUTPUT_UNIT_MISMATCH')
            value=None if si is None else si/unit(n['unit'])[0]
            if value is not None:
                require(value.is_finite() and abs(value.adjusted())<=40,'CALCULATED_VALUE_OUT_OF_RANGE')
                if n['unit']=='count' or n['semantics']['quantity_kind']=='count':
                    require(value>=0 and value==value.to_integral_value(),'CALCULATED_COUNT_INVALID: count must be a nonnegative integer')
        except (LedgerError,ArithmeticError) as exc:errs.append(str(exc))
        if n.get('stated_expression') is not None:
            other,_=parse_expression(n['stated_expression'])
            if canonical_tree(other,n['stated_expression'])!=canonical_tree(trees[i],n['expression']):errs.append('DISPLAY_EXPRESSION_MISMATCH')
        if n.get('stated_value') is not None and value is not None:
            tolerance=decimal(n.get('tolerance','0'));require(tolerance>=0,'negative tolerance')
            if abs(value-decimal(n['stated_value']))>tolerance:errs.append('STATED_RESULT_MISMATCH')
        if errs:state='Conflict';value=None;issues.append({'type':'CALCULATION_CONFLICT','id':i,'details':errs})
        if state in ('Unknown','Conflict'):value=None
        results[i]=Result(i,value,n['unit'],state,copy.deepcopy(n['semantics']),
           sorted({s for r in dep_results for s in r.sources}),errs,
           sorted({a for r in dep_results for a in r.assumptions}),render_expression(trees[i],n['expression']),deps,n.get('decimals'))
    categories=ledger.get('categories',{})
    require(isinstance(categories,dict) and categories and all(k and isinstance(v,str) and v for k,v in categories.items()),'category dictionary required')
    items=[];by_id={};keys={}
    for row in ledger.get('items',[]):
        i=row.get('id');require(isinstance(i,str) and i and i not in by_id,'missing/duplicate item id')
        require(row.get('category') in categories,'CATEGORY_REQUIRED_OR_UNKNOWN:'+i)
        require(row.get('quantity_node') in results,'unknown quantity_node:'+i)
        for fieldname in ('component_id','scope','activity','measure_rule'):
            require(isinstance(row.get(fieldname),str) and row[fieldname].strip(),'item '+fieldname+' required:'+i)
        sk=row.get('source_key',{});require(sk.get('source_id') in source_map and sk.get('object_id') and sk.get('revision'),'item source key incomplete')
        source=source_map[sk['source_id']];r=results[row['quantity_node']]
        key=(source['file_sha256'],source['locator'],sk['object_id'],sk['revision'],row['component_id'],
             row['scope'],row['activity'],row['measure_rule'],r.unit)
        item={**copy.deepcopy(row),'category_name':categories[row['category']],'value':num(r.value),'unit':r.unit,'state':r.state,
              'issues':list(r.issues),'included_in_total':True,'source_refs':r.sources,'scope_key':list(key)}
        items.append(item);by_id[i]=item;keys[i]=key
    require(items,'at least one item required')
    def item_conflict(i,message):i['state']='Conflict';i['value']=None;i['issues'].append(message)
    for item in items:
        if item.get('alias_of'):
            target=by_id.get(item['alias_of'])
            require(target is not None and not target.get('alias_of') and target['id']!=item['id'],'invalid/chained alias')
            require(keys[item['id']]==keys[target['id']],'alias scope/action/rule differs')
            require(item['value']==target['value'] and item['state']==target['state'],'alias quantities/states differ')
            require(bool(item.get('relationship_reason')),'alias reason required')
            item['included_in_total']=False;item['issues'].append('DISPLAY_ALIAS_EXCLUDED')
    exclusive={}
    for i in items:
        if i.get('exclusive_group'):exclusive.setdefault(i['exclusive_group'],[]).append(i)
    for group,rows in exclusive.items():
        selected=[i for i in rows if i.get('selected') is True]
        if len(selected)!=1:
            for i in rows:item_conflict(i,'EXCLUSIVE_SELECTION_UNRESOLVED:'+group)
        else:
            require(bool(selected[0].get('relationship_reason')),'exclusive selection reason required')
            for i in rows:
                if i is not selected[0]:i['included_in_total']=False;i['issues'].append('EXCLUSIVE_ALTERNATIVE_EXCLUDED')
    active={}
    for i in items:
        if i['included_in_total']:active.setdefault(keys[i['id']],[]).append(i)
    for key,rows in active.items():
        if len(rows)>1:
            for i in rows:item_conflict(i,'DUPLICATE_SCOPE_ACTION_RULE')
            issues.append({'type':'DUPLICATE_SCOPE_ACTION_RULE','ids':[i['id'] for i in rows]})
    required=ledger.get('required_categories',sorted({i['category'] for i in items}));require(set(required)<=set(categories),'invalid required category')
    exceptions={}
    for e in ledger.get('coverage_exceptions',[]):
        require(e.get('category') in categories and e.get('status') in ('not_applicable','insufficient_input') and e.get('reason'),'invalid coverage exception')
        exceptions[e['category']]=e
    coverage=[]
    for c in required:
        rows=[i['id'] for i in items if i['category']==c]
        require(rows or c in exceptions,'REQUIRED_CATEGORY_UNCOVERED:'+c)
        coverage.append({'category':c,'rows':rows,'exception':exceptions.get(c),'status':'covered' if rows else exceptions[c]['status']})
    buckets={}
    for i in items:
        if not i['included_in_total']:continue
        buckets.setdefault((i['category'],i['unit'],i['activity']),[]).append(i)
    summaries=[]
    for (category,u,activity),rows in buckets.items():
        confirmed=sum((decimal(r['value']) for r in rows if r['state']=='Confirmed' and r['value'] is not None),Decimal('0'))
        estimate=sum((decimal(r['value']) for r in rows if r['state']=='Estimate' and r['value'] is not None),Decimal('0'))
        unresolved=[r['id'] for r in rows if r['state'] in ('Unknown','Conflict')]
        state=max((r['state'] for r in rows),key=RANK.get)
        summaries.append({'category':category,'activity':activity,'unit':u,'confirmed_subtotal':num(confirmed),
           'estimated_subtotal':num(estimate),'known_subtotal':num(confirmed+estimate),'unresolved_items':unresolved,
           'total':None if unresolved else num(confirmed+estimate),'state':state,'item_ids':[r['id'] for r in rows]})
    comparisons=[]
    for c in ledger.get('comparisons',[]):
        require(c.get('id') and c.get('measured_node') in results and c.get('declared_node') in results,'comparison references required')
        a,b=results[c['measured_node']],results[c['declared_node']]
        left,right=c.get('measured_scope'),c.get('declared_scope')
        require(isinstance(left,dict) and isinstance(right,dict),'comparison scope objects required')
        keys={'object_set','floor_set','activity','measure_rule','revision'}
        complete=lambda scope: keys<=set(scope) and all(isinstance(scope[k],list) and scope[k] and all(isinstance(v,str) and v.strip() for v in scope[k]) for k in ('object_set','floor_set')) and all(isinstance(scope[k],str) and scope[k].strip() for k in ('activity','measure_rule','revision'))
        comparable=complete(left) and complete(right) and left==right and a.dims==b.dims
        usable=comparable and a.state=='Confirmed' and b.state=='Confirmed' and a.value is not None and b.value is not None
        delta=(a.si-b.si)/unit(a.unit)[0] if usable else None
        comparisons.append({**copy.deepcopy(c),'difference':num(delta),'unit':a.unit,'state':'Comparable' if usable else 'NotComparable','reason':'Same verified measurement scope' if usable else 'Scope, evidence state or physical unit differs; no numeric difference'})
    return {'schema_version':1,'ledger_sha256':canonical_hash(ledger),'comparisons':comparisons,'parameters':[results[p['id']].public() for p in params],
       'calculations':[results[i].public() for i in order],'calculation_order':order,'items':items,'scope_summaries':summaries,
       'coverage':coverage,'issues':issues,'source_inventory':sources,
       'limits':['Engine validates supplied evidence claims; it does not establish drawing truth or parse native DWG geometry.',
                 'Excel formula caches and Office recomputation are separately verified; file generation is not a correctness certification.'],
       '_results':results,'_trees':trees,'_records':records}

def public_result(result):return {k:v for k,v in result.items() if not k.startswith('_')}

def excel_expression(tree,expression,refs,units):
    def render(n):
        if isinstance(n,ast.Expression):return render(n.body)
        if isinstance(n,ast.Constant):return num(decimal(ast.get_source_segment(expression,n)))
        if isinstance(n,ast.Name):
            f,_=unit(units[n.id]);return '('+refs[n.id]+'*'+num(f)+')'
        if isinstance(n,ast.UnaryOp):return '('+('+' if isinstance(n.op,ast.UAdd) else '-')+render(n.operand)+')'
        op={ast.Add:'+',ast.Sub:'-',ast.Mult:'*',ast.Div:'/'}[type(n.op)]
        return '('+render(n.left)+op+render(n.right)+')'
    return render(tree)
