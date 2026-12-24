"""Small, offline SVG charts. Standard library only."""
import html
import textwrap
from chart_extensions import EXTRA_TYPES, extra_svg
from combo_charts import combo_svg, combo_legend, ticks
from chart_views import choose_view, plot_for_view

PALETTE = ['#315f7d','#438f98','#ae6571','#7e8c9d']


def esc(value):
    return html.escape(str(value), quote=True)


def fmt(v):
    result=f'{v:,.2f}'.rstrip('0').rstrip('.')
    return '0' if result=='-0' else result


def difference(a,b):
    if a is None or b is None:return None
    value=fmt(b-a)
    return ('+' if b>a and value!='0' else '')+value


def percentage_unit(unit):
    return unit.strip() in ('%','％','百分比')


def lines(label, size=9):
    return textwrap.wrap(str(label),size,break_long_words=True,break_on_hyphens=False) or ['']


def compact_bridge(c):
    """Large totals dwarf small deltas: show zero-based delta bars, keep exact bridge data."""
    if c['type']!='waterfall': return False
    values=c['series'][0]['values']
    scale=max(abs(values[0]),abs(values[-1]))
    return scale>0 and max(abs(v) for v in values[1:-1])<=scale*.15


def consolidate_trends(c):
    """Use one axis for related trends with identical units; preserve raw input."""
    if c.get('type')=='aligned_trends':
        series=c.get('series',[])
        units=[s.get('unit') for s in series]
        if len(series)>=2 and isinstance(units[0],str) and units[0].strip() and all(u==units[0] for u in units):
            # Panel-specific focus ranges cannot carry over to a shared scale.
            result=dict(c,type='line',unit=units[0],axis_mode='zero')
            if c.get('view')=='aligned_trends':result['view']='fixed'
            return result
    return c


def svg_chart(c, index):
    c=consolidate_trends(c)
    if c['type']=='combo':return combo_svg(c,index)
    if c['type'] in EXTRA_TYPES:return extra_svg(c,index)
    if c['type']=='aligned_trends':
        panels=[]
        for j,s in enumerate(c['series']):
            panel=dict(c,type='line',unit=s['unit'],series=[s],axis_mode=s.get('axis_mode','zero'),_panel=True,_color=j)
            panels.append('<div class="trend-panel"><p class="trend-label">'+esc(s['name'])+' · '+esc(s['unit'])+'</p>'+svg_chart(panel,f'{index}-p{j}')+'</div>')
        return '<div class="aligned-trends">'+''.join(panels)+'</div>'
    if compact_bridge(c):
        s=c['series'][0]; values=s['values'];delta=values[-1]-values[0]
        summary=f'<p class="bridge-summary">{esc(c["labels"][0])} <strong>{fmt(values[0])}</strong> → {esc(c["labels"][-1])} <strong>{fmt(values[-1])}</strong> {esc(c["unit"])}；净变动 <strong>{delta:+.2f}</strong> {esc(c["unit"])}</p>'
        summary+='<p class="note">下图按零基线比较各项增减贡献，不表示累计高度；完整勾稽见精确表。</p>'
        detail=dict(c,type='horizontal_bar',labels=c['labels'][1:-1],series=[dict(s,values=values[1:-1],fact_ids=s['fact_ids'][1:-1])],_contributions=True)
        return summary+svg_chart(detail,index)
    labels,series=c['labels'],c['series']; kind=c['type']; n=len(labels)
    flat=[v for s in series for v in s['values'] if v is not None]
    if not flat:return '<p class="note">本次未取得可绘制的数据，请参阅下方口径与精确表。</p>'
    horizontal=kind in ('horizontal_bar','dumbbell')
    # A half-width card uses a smaller coordinate system so labels stay legible.
    W=560 if c.get('layout')=='half' else 1000
    H=65+n*max(38,19*len(series)+10) if horizontal else 270
    L,R,T,B=(155,65,30,35) if horizontal else (65,25,30,55)
    if kind=='dumbbell': R=140
    # Leave enough vertical room for wrapped category labels, never clip long Chinese text.
    if not horizontal:
        label_size=max(3,min(8,int((W-L-R)/max(1,n)/13)))
        label_lines=max(len(lines(label,label_size)) for label in labels)
        B=max(50,27+15*label_lines);H=(125 if c.get('_panel') else 210)+B
    else:
        H=max(H,65+n*max(38,15*max(len(lines(label,10)) for label in labels)+8))
    pw,ph=W-L-R,H-T-B
    if kind=='stacked_bar': flat=[sum(s['values'][i] for s in series) for i in range(n)]
    if kind=='waterfall':
        vals=series[0]['values']; acc=vals[0];flat=[acc,0]
        for value in vals[1:-1]: acc+=value;flat.append(acc)
        flat.append(vals[-1])
    lo=min([0]+flat);hi=max([0]+flat)
    if hi==lo:hi=lo+1
    span=hi-lo
    if lo<0:lo-=span*.12
    if hi>0:hi+=span*.15
    if kind=='line' and c.get('axis_mode')=='focus':
        lo,hi=min(flat),max(flat)
        padding=(hi-lo)*.18 or max(abs(hi)*.05,1)
        lo-=padding;hi+=padding
    def xx(v):return L+(v-lo)/(hi-lo)*pw
    def yy(v):return T+(hi-v)/(hi-lo)*ph
    out=[]
    def text(x,y,value,anchor='start',cls=''):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" class="{cls}">{esc(value)}</text>')
    def line(x1,y1,x2,y2,color='#dfe7ed',extra=''):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" {extra}/>')
    def point_title(i,j,v): return f'{labels[i]} · {series[j]["name"]}：{fmt(v)} {c["unit"]}'
    def rect(x,y,w,h,color,title):
        out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(0,w):.2f}" height="{max(0,h):.2f}" rx="2" fill="{color}" tabindex="0" aria-label="{esc(title)}"><title>{esc(title)}</title></rect>')
    def dot(x,y,color,title):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{color}" stroke="white" stroke-width="1.5" tabindex="0" aria-label="{esc(title)}"><title>{esc(title)}</title></circle>')
    text(L,T-12,c['unit'],cls='axis-unit')
    if kind=='dumbbell':text(W-12,T-12,'差值②−①','end','axis-unit')
    if kind=='line' and c.get('axis_mode')=='focus':
        text(W-R,T-12,'纵轴局部范围；各面板刻度独立' if c.get('_panel') else '纵轴局部范围', 'end','axis-unit')
    for value in ticks(lo,hi):
        if horizontal:line(xx(value),T,xx(value),H-B);text(xx(value),H-B+22,fmt(value),'middle')
        else:line(L,yy(value),W-R,yy(value));text(L-10,yy(value)+4,fmt(value),'end')
    if horizontal:line(xx(0),T,xx(0),H-B,'#7e91a2')
    elif lo<=0<=hi:line(L,yy(0),W-R,yy(0),'#7e91a2')
    if horizontal:
        step=ph/n
        for i,label in enumerate(labels):
            center=T+step*(i+.5)
            chunks=lines(label,10)
            for k,chunk in enumerate(chunks):text(L-12,center+4+(k-(len(chunks)-1)/2)*15,chunk,'end')
            if kind=='dumbbell':
                a,b=(s['values'][i] for s in series)
                if a is not None and b is not None:line(xx(a),center,xx(b),center,'#a8bbc9','stroke-width="3"')
                for j,v in enumerate((a,b)):
                    if v is None:continue
                    dot(xx(v),center,PALETTE[j],point_title(i,j,v))
                    text(xx(v),center+(-10 if j==0 else 18),fmt(v),'middle','value-label')
                delta=difference(a,b)
                delta='—' if delta is None else delta+(' pp' if percentage_unit(c['unit']) else '')
                text(W-12,center+4,delta,'end','value-label')
            else:
                bh=min(15,step/(len(series)+1))
                for j,s in enumerate(series):
                    v=s['values'][i];yc=center+(j-(len(series)-1)/2)*(bh+3)
                    if v is None:text(xx(0)+5,yc+4,'—');continue
                    color=PALETTE[1 if v>=0 else 2] if c.get('_contributions') else PALETTE[j]
                    rect(min(xx(v),xx(0)),yc-bh/2,abs(xx(v)-xx(0)),bh,color,point_title(i,j,v))
                    label=('+' if c.get('_contributions') and v>0 else '')+fmt(v)
                    text(xx(v)+(5 if v>=0 else -5),yc+4,label,'start' if v>=0 else 'end','value-label')
    else:
        step=pw/n
        def cx(i):return L+step*(i+.5)
        for i,label in enumerate(labels):
            for k,chunk in enumerate(lines(label,label_size)):text(cx(i),H-B+22+k*15,chunk,'middle')
        if kind=='line':
            for j,s in enumerate(series):
                color=PALETTE[c.get('_color',j)]
                previous=None
                for i,v in enumerate(s['values']):
                    if v is None:previous=None;continue
                    if previous is not None:line(previous[0],previous[1],cx(i),yy(v),color,f'stroke-width="2.5" stroke-dasharray="{("none" if j%2==0 else "6 3")}"')
                    dot(cx(i),yy(v),color,point_title(i,j,v));previous=(cx(i),yy(v))
                    if len(series)==1:text(cx(i),yy(v)-10,fmt(v),'middle','value-label')
        elif kind=='waterfall':
            vals=series[0]['values'];acc=vals[0];bw=min(54,step*.58)
            for i,v in enumerate(vals):
                total=i in (0,n-1)
                start=0 if total else acc;end=v if total else acc+v
                rect(cx(i)-bw/2,min(yy(start),yy(end)),bw,abs(yy(start)-yy(end)),PALETTE[0] if total else (PALETTE[1] if v>=0 else PALETTE[2]),point_title(i,0,v))
                text(cx(i),min(yy(start),yy(end))-7,('+' if not total and v>0 else '')+fmt(v),'middle','value-label')
                acc=end
                if i<n-1:line(cx(i)+bw/2,yy(acc),cx(i+1)-bw/2,yy(acc),'#91a4b3','stroke-dasharray="3 3"')
        elif kind=='stacked_bar':
            bw=min(55,step*.62)
            for i in range(n):
                acc=0
                for j,s in enumerate(series):
                    v=s['values'][i];rect(cx(i)-bw/2,yy(acc+v),bw,yy(acc)-yy(acc+v),PALETTE[j],point_title(i,j,v));acc+=v
                text(cx(i),yy(acc)-7,fmt(acc),'middle','value-label')
        else:
            # Occupy a stable fraction of each category slot instead of six hairline bars
            # on a wide canvas. Keep within-category separation and center the whole group.
            gap=min(8,step*.035)
            group_width=min(step*.68,72*len(series)+gap*(len(series)-1))
            bw=(group_width-gap*(len(series)-1))/len(series)
            for i in range(n):
                for j,s in enumerate(series):
                    v=s['values'][i];x=cx(i)-group_width/2+j*(bw+gap)
                    if v is None:text(x+bw/2,yy(0)-7,'—','middle');continue
                    rect(x,min(yy(0),yy(v)),bw,abs(yy(v)-yy(0)),PALETTE[j],point_title(i,j,v))
                    if n*len(series)<=16:text(x+bw/2,yy(v)+(-7 if v>=0 else 15),fmt(v),'middle','value-label')
    return f'<div class="svg-scroll"><svg class="chart-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="chart-title-{index} chart-desc-{index}"><title id="chart-title-{index}">{esc(c["title"])}</title><desc id="chart-desc-{index}">{esc(c["insight"])}。精确值与来源见下方数据表。</desc>'+''.join(out)+'</svg></div>'


def chart_markup(c,index,before_data='',variant=None):
    c=consolidate_trends(c)
    variant=choose_view(c) if variant is None else variant
    plot=plot_for_view(c,variant)
    kind=c['type']; series=c['series']
    paired=kind=='dumbbell' or c.get('comparison_mode')=='paired'
    if plot['type']=='waterfall': names=[('起点／终点',PALETTE[0]),('增加',PALETTE[1]),('减少',PALETTE[2])]
    else:names=[(('① ' if j==0 else '② ')+s['name'] if plot['type']=='dumbbell' else s['name'],PALETTE[j]) for j,s in enumerate(series)]
    legend='<div class="chart-legend">'+''.join(f'<span><i style="background:{color}"></i>{esc(name)}</span>' for name,color in names)+'</div>'
    if plot['type'] in EXTRA_TYPES or plot['type']=='aligned_trends':legend=''
    if plot['type']=='combo':legend=combo_legend(plot)
    if compact_bridge(c):legend=''
    headers=['期间／分类']+[s['name']+'（'+(s['unit'] if kind in ('aligned_trends','scatter','combo') else c['unit'])+'）'+(' · '+s['basis'] if kind=='combo' else '') for s in series]
    if kind=='waterfall':headers.append('性质')
    if paired:headers.append('差值②−①（'+('百分点' if percentage_unit(c['unit']) else c['unit'])+'）')
    rows=[]
    for i,label in enumerate(c['labels']):
        cells=[esc(label)]
        for s in series:
            v=s['values'][i];value='未取得' if v is None else fmt(v)
            refs=' '.join(f'<a href="#fact-{esc(fid)}">[{esc(fid)}]</a>' for fid in s['fact_ids'][i])
            cells.append(value+f'<span class="refs">{refs}</span>')
        if kind=='waterfall':cells.append('总量' if c['roles'][i]=='total' else '增减贡献')
        if paired:
            a,b=(s['values'][i] for s in series)
            delta=difference(a,b)
            cells.append('未取得' if delta is None else delta)
        numeric_columns=set(range(1,1+len(series)))
        if paired:numeric_columns.add(len(cells)-1)
        rows.append('<tr>'+''.join('<td'+(' class="numeric"' if j in numeric_columns else '')+'>'+cell+'</td>' for j,cell in enumerate(cells))+'</tr>')
    table='<div class="table-scroll"><table><thead><tr>'+''.join('<th scope="col"'+(' class="numeric"' if j in numeric_columns else '')+'>'+esc(h)+'</th>' for j,h in enumerate(headers))+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'
    annotations=''
    for a in c.get('annotations',[]):
        refs=' '.join(f'<a href="#fact-{esc(fid)}">[{esc(fid)}]</a>' for fid in a['fact_ids'])
        annotations+=f'<p class="chart-annotation">{esc(c["labels"][a["index"]])} · {esc(a["text"])} <span class="refs">{refs}</span></p>'
    return legend+svg_chart(plot,index)+annotations+before_data+f'<details class="chart-data" id="chart-data-{index}"><summary>查看精确数据与来源</summary><button data-copy-table="chart-data-{index}">复制表格数据</button><span class="copy-status" role="status"></span>'+table+'</details>'
