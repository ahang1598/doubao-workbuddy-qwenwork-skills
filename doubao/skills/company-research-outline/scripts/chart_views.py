"""Choose only equivalent, eligible views. A saved seed makes every rerun reproducible."""
import hashlib
import json


def default_view(c):
    return 'category_rows' if c.get('type')=='combo' and c.get('x_kind')=='category' else c.get('type')


def candidate_views(c):
    kind=c.get('type');n=len(c.get('labels',[]));ss=c.get('series',[])
    short_labels=all(len(str(label))<=14 for label in c.get('labels',[]))
    if kind=='combo' and c.get('x_kind')=='category':
        views=['category_rows']
        # Grouped bars preserve levels, not arbitrary differences or inferred growth.
        same_unit=len({s.get('unit') for s in ss})==1
        zero=all(mode=='zero' for mode in c.get('combo_axes',{}).values())
        if same_unit and zero:
            views.append('horizontal_bar')
            if c.get('comparison_mode')=='paired' and len(ss)==2:views.append('dumbbell')
            if n<=6 and len(ss)<=3 and short_labels:views.append('bar')
        if c.get('comparison_mode')=='association' and len(ss)==2 and zero and sum(all(s['values'][i] is not None for s in ss) for i in range(n))>=5:views.append('scatter')
        return views
    if kind in ('bar','horizontal_bar','dumbbell'):
        views=[kind]
        if kind!='horizontal_bar':views.append('horizontal_bar')
        if kind!='dumbbell' and c.get('comparison_mode')=='paired' and len(ss)==2:views.append('dumbbell')
        if kind!='bar' and n<=6 and len(ss)<=3 and short_labels:views.append('bar')
        return views
    # Do not randomize away continuity, additive decomposition, position, range or matrix semantics.
    return [kind]


def choose_view(c,seed=None,index=0,used_views=()):
    view=c.get('view','auto')
    if view=='category_panels':view='fixed'
    if view=='fixed' or (view=='auto' and seed is None):return default_view(c)
    if view!='auto':
        if view not in candidate_views(c):raise ValueError('Ineligible chart view')
        return view
    payload=[seed,index,c.get('type'),c.get('labels'),[(s.get('name'),s.get('unit'),s.get('values')) for s in c.get('series',[])]]
    digest=hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')).digest()
    candidates=candidate_views(c)
    views=[v for v in candidates if v not in used_views] or candidates
    return views[int.from_bytes(digest[:8],'big')%len(views)]


def plot_for_view(c,view):
    if view not in candidate_views(c):raise ValueError('Ineligible chart view')
    if view=='category_rows':
        return dict(c,_category_view=view)
    if view==c.get('type'):return c
    result=dict(c,type=view)
    if c.get('type')=='combo':result['unit']='各坐标轴分别标注' if view=='scatter' else c['series'][0]['unit']
    return result
