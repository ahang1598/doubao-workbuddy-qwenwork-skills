#!/usr/bin/env python3
"""Aggregate typed equipment observations; never assign an unread label by balance."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path


def required(value, key):
    v = value.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f'missing {key}')
    return v


def reconcile(data):
    table, drawing = data['schedule'], data['observations']
    if not isinstance(table, list) or not isinstance(drawing, list) or not table:
        raise ValueError('schedule and observations must be lists; schedule cannot be empty')
    def model(row):
        state = row.get('label_state')
        if state not in ('readable', 'obscured', 'missing'):
            raise ValueError('invalid label_state')
        if state == 'readable':
            return required(row, 'model')
        if row.get('model') is not None:
            raise ValueError('unread label must have null model; use a separate candidate link')
        return None
    declared, seen, key_counts = {}, {}, Counter()
    subtotals = defaultdict(Counter)
    unclassified, candidates, unmatched, rows = [], [], [], []
    for r in table:
        rid = required(r, 'id'); group = required(r, 'group'); locator = required(r, 'locator')
        count = r.get('quantity'); label = model(r)
        if rid in declared or type(count) is not int or count < 0:
            raise ValueError('duplicate schedule row or invalid declared quantity')
        declared[rid] = (group, label, count, locator)
        if label is not None: key_counts[(group, label)] += 1
    grouped = defaultdict(list)
    for r in drawing:
        oid = required(r, 'id'); group = required(r, 'group'); floor = required(r, 'floor'); locator = required(r, 'locator')
        label = model(r); kind = r.get('kind')
        if oid in seen or kind not in ('instance','projection','candidate'):
            raise ValueError('duplicate observation ID or invalid kind')
        seen[oid] = r
        record = dict(r)
        if kind == 'instance':
            required(r, 'identity_evidence'); grouped[(group,label)].append(record)
            subtotals[group][floor] += 1
            if label is None: unclassified.append(record)
        elif kind == 'candidate': candidates.append(record)
    for oid,r in seen.items():
        if r['kind'] == 'projection':
            target = seen.get(r.get('instance_id'), {})
            if target.get('kind') != 'instance' or target.get('group') != r['group'] or (r.get('model') is not None and target.get('model') != r.get('model')):
                raise ValueError('projection needs a compatible physical instance reference')
    links = defaultdict(list)
    for link in data.get('candidate_links', []):
        row, obs = link.get('schedule_id'), link.get('observation_id')
        if row not in declared or obs not in seen or seen[obs]['kind'] != 'instance' or seen[obs]['group'] != declared[row][0]:
            raise ValueError('candidate link needs existing same-group row and instance')
        required(link, 'basis'); links[row].append(link)
    complete = set(data.get('comparable_groups', []))
    unresolved_groups={r['group'] for r in unclassified+candidates}
    for rid,(group,label,count,locator) in declared.items():
        observed = grouped.get((group,label), []) if label is not None else []
        n = len(observed) if observed or (group in complete and label is not None) else None
        gap = n-count if group in complete and label is not None and key_counts[(group,label)]==1 else None
        if gap is None: state = 'NotComparable'
        elif gap != 0: state = 'LabelGap' if group in unresolved_groups else 'Difference'
        else: state = 'Match'
        rows.append({'id':rid,'group':group,'model':label,'declared':count,'locator':locator,
                     'drawing_label_count':n,'label_gap':gap,'state':state,
                     'instance_ids':[x['id'] for x in observed],'candidate_links':links[rid]})
    for (group,label), obs in grouped.items():
        if label is not None and (group,label) not in key_counts: unmatched.extend(obs)
    totals = {g:{'schedule_total':sum(n for gr,_,n,_ in declared.values() if gr==g),
                 'drawing_instances':sum(subtotals[g].values()), 'unclassified_count':len(grouped.get((g,None),[])),
                 'by_drawing_floor':dict(subtotals[g]),
                 'all_rows_match':bool([r for r in rows if r['group']==g]) and all(r['state']=='Match' for r in rows if r['group']==g)
                   and not grouped.get((g,None)) and not any(r['group']==g for r in unmatched) and not any(r['group']==g for r in candidates)}
              for g in sorted({g for g,*_ in declared.values()} | set(subtotals))}
    return {'rows':rows,'totals':totals,'unclassified':unclassified,'candidate_symbols':candidates,
            'unmatched_labels':unmatched,'observations':drawing}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    result=json.dumps(reconcile(json.loads(a.input.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2)+'\n'
    if a.output:
        with a.output.open('x',encoding='utf-8') as f:f.write(result)
    else:print(result,end='')


if __name__=='__main__':main()
