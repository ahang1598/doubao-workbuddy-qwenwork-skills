"""Bar/line/point compositions with explicit, defensible axes and exact source data."""
import html
import math
import textwrap

def series_color(ss,i):
    family='bar' if ss[i]['mark']=='bar' else 'overlay'
    rank=sum((s['mark']=='bar')==(family=='bar') for s in ss[:i])
    palette=['#91b1c7','#c2d3df','#718ea3'] if family=='bar' else ['#24556f','#428f92','#806f8d']
    return palette[rank]


def esc(v):return html.escape(str(v),quote=True)
def fmt(v):return f'{v:,.2f}'.rstrip('0').rstrip('.') if v else '0'
def short(v):
    if abs(v)>=10000:return fmt(v/10000)+'万'
    return fmt(v)


def nice_step(span):
    raw=span/5 or 1
    power=10**math.floor(math.log10(raw))
    return next(m*power for m in (1,2,2.5,5,10) if m*power>=raw-1e-12)


def scales(values,mode):
    if mode=='focus':
        lo,hi=min(values),max(values);pad=(hi-lo)*.18 or max(abs(hi)*.05,1)
        lo,hi=lo-pad,hi+pad
    else:
        lo,hi=min([0]+values),max([0]+values);span=hi-lo or 1
        lo=lo-span*.06 if lo<0 else 0
        hi=hi+span*.06 if hi>0 else (1 if lo==0 else 0)
    step=nice_step(hi-lo)
    return math.floor(lo/step)*step,math.ceil(hi/step)*step


def ticks(lo,hi):
    step=nice_step(hi-lo)
    start=math.ceil(lo/step-1e-9);end=math.floor(hi/step+1e-9)
    return [i*step for i in range(start,end+1)]


def combo_meta(c):
    if c.get('x_kind')=='category':return '各列分别标注'
    axes={s['axis']:s['unit'] for s in c['series']}
    if len(axes)==1:return axes['left']
    return '；'.join(('左轴：' if a=='left' else '右轴：')+axes[a] for a in ('left','right') if a in axes)


def combo_legend(c):
    if c.get('x_kind')=='category':return ''
    items=[]
    for i,s in enumerate(c['series']):
        dual=any(item['axis']=='right' for item in c['series'])
        axis='左轴' if s['axis']=='left' else '右轴'
        items.append('<span><i class="combo-symbol '+s['mark']+'" style="--series-color:'+series_color(c['series'],i)+'"></i>'+esc(s['name'])+'<small>'+esc((axis+' · ' if dual else '')+s['unit'])+'</small></span>')
    return '<div class="combo-legend">'+''.join(items)+'</div>'


def combo_svg(c,index):
    if c.get('x_kind')=='category':return category_svg(c,index)
    ss=c['series'];labels=c['labels'];n=len(labels);dual=any(s['axis']=='right' for s in ss)
    W=1000;L=72;R=80 if dual else 35;T=45;B=62
    step=(W-L-R)/n
    wrap=max(3,min(12,int(step/13)))
    label_lines=[textwrap.wrap(label,wrap,break_long_words=True,break_on_hyphens=False) or [''] for label in labels]
    B=max(B,30+16*max(len(parts) for parts in label_lines));H=250+B
    units={s['axis']:s['unit'] for s in ss};modes=c.get('combo_axes',{})
    domains={axis:scales([v for s in ss if s['axis']==axis for v in s['values'] if v is not None],modes.get(axis,'zero')) for axis in units}
    x=lambda i:L+step*(i+.5)
    def y(v,axis):
        lo,hi=domains[axis];return T+(hi-v)/(hi-lo)*(H-T-B)
    out=[];occupied=[]
    def text(px,py,v,anchor='start',cls='',color=None):
        style=f' style="fill:{color}"' if color else ''
        out.append(f'<text x="{px:.2f}" y="{py:.2f}" text-anchor="{anchor}" class="{cls}"{style}>{esc(v)}</text>')
    def line(x1,y1,x2,y2,color='#e5ecf1',width=1,extra=''):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}" {extra}/>')
    def caption(px,py,value,color,preferred=-11):
        # Keep selected labels inside the plot and avoid other selected labels.
        label=short(value);width=len(label)*6.5+8
        for delta in (preferred,18,-27,33):
            cy=py+delta;box=(px-width/2,cy-11,px+width/2,cy+3)
            if box[0]<L or box[2]>W-R or box[1]<T-4 or box[3]>H-B-3:continue
            if any(not(box[2]<b[0] or box[0]>b[2] or box[3]<b[1] or box[1]>b[3]) for b in occupied):continue
            occupied.append(box);text(px,cy,label,'middle','combo-value','#354f61');break
    # Highlight only explicitly sourced annotation periods; no invented turning points.
    seen=set()
    for a in c.get('annotations',[])[:2]:
        i=a['index']
        if i in seen:continue
        seen.add(i)
        out.append(f'<rect x="{L+step*i:.2f}" y="{T}" width="{step:.2f}" height="{H-T-B}" fill="#f1f5f8"/>')
    for axis in ('left','right'):
        if axis not in units:continue
        lo,hi=domains[axis];color='#637b8b'
        text(L if axis=='left' else W-R,T-18,((('左轴 · ' if axis=='left' else '右轴 · ') if dual else '')+units[axis]), 'start' if axis=='left' else 'end','axis-unit',color)
        for v in ticks(lo,hi):
            cy=y(v,axis)
            if axis=='left':line(L,cy,W-R,cy)
            text(L-11 if axis=='left' else W-R+11,cy+4,short(v),'end' if axis=='left' else 'start','axis-tick',color)
        if lo<=0<=hi:
            line(L,y(0,axis),W-R,y(0,axis),'#9aacb9' if axis=='left' else '#b8c8d1',1,('' if axis=='left' else 'stroke-dasharray="3 4"'))
    for i,parts in enumerate(label_lines):
        for k,p in enumerate(parts):text(x(i),H-B+24+k*16,p,'middle')
    bar_ids=[j for j,s in enumerate(ss) if s['mark']=='bar'];group=min(step*.62,len(bar_ids)*48+6*(len(bar_ids)-1));bw=(group-6*(len(bar_ids)-1))/len(bar_ids)
    def tooltip(i,s,v):return labels[i]+' · '+s['name']+'：'+fmt(v)+' '+s['unit']+('（'+s['basis']+'）' if s.get('basis') else '')
    def selected(s):
        known=[i for i,v in enumerate(s['values']) if v is not None]
        if n<=4:return set(known)
        if s['mark']=='bar':return {known[-1]}|seen
        return {known[-1],min(known,key=lambda i:s['values'][i]),max(known,key=lambda i:s['values'][i])}|seen
    for j in bar_ids:
        s=ss[j];color=series_color(ss,j);choose=selected(s)
        for i,v in enumerate(s['values']):
            if v is None:continue
            px=x(i)-group/2+bar_ids.index(j)*(bw+6);zero=y(0,s['axis']);py=y(v,s['axis']);tip=tooltip(i,s,v)
            out.append(f'<rect class="combo-bar" data-series="{j}" data-index="{i}" x="{px:.2f}" y="{min(py,zero):.2f}" width="{bw:.2f}" height="{abs(py-zero):.2f}" rx="2" fill="{color}" tabindex="0" aria-label="{esc(tip)}"><title>{esc(tip)}</title></rect>')
            if i in choose:caption(px+bw/2,py,v,color,-9 if v>=0 else 18)
    for j,s in enumerate(ss):
        if s['mark']=='bar':continue
        color=series_color(ss,j);previous=None;choose=selected(s)
        for i,v in enumerate(s['values']):
            if v is None:previous=None;continue
            px,py=x(i),y(v,s['axis']);tip=tooltip(i,s,v)
            if s['mark']=='line' and previous is not None:
                line(previous[0],previous[1],px,py,color,2.3,f'class="combo-line" data-series="{j}" stroke-linecap="round"')
            out.append(f'<circle class="combo-point" data-series="{j}" data-index="{i}" cx="{px:.2f}" cy="{py:.2f}" r="3.5" fill="white" stroke="{color}" stroke-width="1.8" tabindex="0" aria-label="{esc(tip)}"><title>{esc(tip)}</title></circle>')
            if i in choose:caption(px,py,v,color)
            previous=(px,py)
    notes=[]
    if dual:notes.append('左右轴分别读取数值，交点与斜率不代表可比幅度或因果')
    for axis,mode in modes.items():
        if mode=='focus':notes.append(('左轴' if axis=='left' else '右轴')+'为局部范围')
    if any(v is None for s in ss for v in s['values']):notes.append('缺失留空，折线不跨缺口连接')
    key='<p class="visual-key">'+'；'.join(notes)+'。</p>' if notes else ''
    return f'<div class="svg-scroll"><svg class="chart-svg combo-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="chart-title-{index} chart-desc-{index}"><title id="chart-title-{index}">{esc(c["title"])}</title><desc id="chart-desc-{index}">{esc(c["insight"])}。{esc(c["axis_reason"])}。精确值与来源见数据表。</desc>'+''.join(out)+'</svg></div>'+key


def category_svg(c,index):
    """Aligned category rows: visible scale guides, compact panels, direct exact labels."""
    ss=c['series'];labels=c['labels'];n=len(labels);W=1000;L=180;R=20;gap=26
    panel=(W-L-R-gap*(len(ss)-1))/len(ss)
    heading_lines=[textwrap.wrap(s['name'],max(5,int(panel/13)),break_long_words=True,break_on_hyphens=False) for s in ss]
    row_lines=[textwrap.wrap(label,11,break_long_words=True,break_on_hyphens=False) for label in labels]
    T=max(76,48+15*max(map(len,heading_lines)));row=max(50,16*max(map(len,row_lines))+14);H=T+n*row+44
    modes=c.get('combo_axes',{})
    domains={a:scales([v for s in ss if s['axis']==a for v in s['values'] if v is not None],modes.get(a,'zero')) for a in {s['axis'] for s in ss}}
    out=[]
    def text(x,y,value,anchor='start',cls=''):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" class="{cls}">{esc(value)}</text>')
    for i,label in enumerate(labels):
        cy=T+row*(i+.5)
        if i%2==0:out.append(f'<rect x="0" y="{T+i*row}" width="{W}" height="{row}" fill="#f4f7f9" rx="3"/>')
        parts=row_lines[i]
        for k,part in enumerate(parts):text(12,cy+4+(k-(len(parts)-1)/2)*15,part)
    for j,s in enumerate(ss):
        start=L+j*(panel+gap);end=start+panel-48;lo,hi=domains[s['axis']]
        x=lambda v:start+(v-lo)/(hi-lo)*(end-start)
        name_lines=heading_lines[j]
        for k,part in enumerate(name_lines):text(start,20+k*15,part,cls='axis-unit')
        text(start,20+len(name_lines)*15,s['unit']+(' · 局部范围' if modes.get(s['axis'])=='focus' else ''),cls='axis-tick')
        for v in ticks(lo,hi):
            px=x(v)
            out.append(f'<line x1="{px:.2f}" y1="{T-6}" x2="{px:.2f}" y2="{H-38}" stroke="#c8d5df" stroke-width="{1 if v==0 else .6}"/>')
            text(px,H-18,short(v),'middle','axis-tick')
        color=series_color(ss,j)
        for i,v in enumerate(s['values']):
            cy=T+row*(i+.5)
            if v is None:text(start+panel,cy+4,'—','end','combo-value');continue
            tip=labels[i]+' · '+s['name']+'：'+fmt(v)+' '+s['unit']+'（'+s['basis']+'）'
            px=x(v)
            if s['mark']=='bar':
                zero=x(0)
                out.append(f'<rect class="combo-bar" data-series="{j}" data-index="{i}" x="{min(px,zero):.2f}" y="{cy-7:.2f}" width="{abs(px-zero):.2f}" height="14" rx="2" fill="{color}" tabindex="0" aria-label="{esc(tip)}"><title>{esc(tip)}</title></rect>')
            else:
                if lo<=0<=hi:out.append(f'<line x1="{x(0):.2f}" y1="{cy:.2f}" x2="{px:.2f}" y2="{cy:.2f}" stroke="{color}" stroke-width="3" opacity=".65"/>')
                out.append(f'<circle class="combo-point" data-series="{j}" data-index="{i}" cx="{px:.2f}" cy="{cy:.2f}" r="3.5" fill="white" stroke="{color}" stroke-width="1.8" tabindex="0" aria-label="{esc(tip)}"><title>{esc(tip)}</title></circle>')
            text(start+panel,cy+4,fmt(v),'end','combo-value')
    return f'<div class="svg-scroll"><svg class="chart-svg combo-svg category-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="chart-title-{index} chart-desc-{index}"><title id="chart-title-{index}">{esc(c["title"])}</title><desc id="chart-desc-{index}">{esc(c["insight"])}。分类按行对齐，各列独立标单位，同轴指标共用刻度；精确数据和来源见数据表。</desc>'+''.join(out)+'</svg></div>'

