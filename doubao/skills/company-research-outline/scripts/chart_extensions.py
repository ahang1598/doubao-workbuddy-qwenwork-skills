"""Relationship, matrix and interval SVGs; no third-party runtime."""
import html
import textwrap

EXTRA_TYPES={'scatter','heatmap','range'}


def esc(v):return html.escape(str(v),quote=True)
def fmt(v):return f'{v:,.2f}'.rstrip('0').rstrip('.') if v else '0'
def chunks(v,width):return textwrap.wrap(str(v),width,break_long_words=True,break_on_hyphens=False) or ['']


def bounds(values):
    low=min([0]+values);high=max([0]+values)
    span=high-low or 1
    return low-span*.08 if low<0 else 0,high+span*.08 if high>0 else (1 if low==0 else 0)


def rgb(a,b,t):
    t=max(0,min(1,t))
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))


def extra_svg(c,index):
    kind=c['type'];ss=c['series'];labels=c['labels']
    W=560 if c.get('layout')=='half' else 1000
    out=[]
    def text(x,y,v,anchor='start',cls='',fill=None):
        style=f' style="fill:{fill}"' if fill else ''
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" class="{cls}"{style}>{esc(v)}</text>')
    def line(x1,y1,x2,y2,color='#dfe7ed',width=1,cls=''):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}" class="{cls}"/>')
    def dot(x,y,r,title,cls=''):
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" class="{cls}" fill="#245478" stroke="white" stroke-width="1.5" tabindex="0" aria-label="{esc(title)}"><title>{esc(title)}</title></circle>')
    if kind=='scatter':
        # Axis units are independent; no second Y axis, fit or causal arrow.
        pairs=[(i,x,y) for i,(x,y) in enumerate(zip(ss[0]['values'],ss[1]['values'])) if x is not None and y is not None]
        if not pairs:return '<p class="note">没有完整坐标对，见精确表。</p>'
        L,R,T,B=76,35,45,64;H=345
        lx,hx=bounds([x for _,x,_ in pairs]);ly,hy=bounds([y for _,_,y in pairs])
        xx=lambda x:L+(x-lx)/(hx-lx)*(W-L-R)
        yy=lambda y:T+(hy-y)/(hy-ly)*(H-T-B)
        for j in range(5):
            x=lx+(hx-lx)*j/4;y=ly+(hy-ly)*j/4
            line(xx(x),T,xx(x),H-B);text(xx(x),H-B+22,fmt(x),'middle')
            line(L,yy(y),W-R,yy(y));text(L-9,yy(y)+4,fmt(y),'end')
        line(xx(0),T,xx(0),H-B,'#849bab');line(L,yy(0),W-R,yy(0),'#849bab')
        text(L,20,ss[1]['name']+'（'+ss[1]['unit']+'）',cls='axis-unit')
        text(W-R,H-10,ss[0]['name']+'（'+ss[0]['unit']+'）','end','axis-unit')
        # Numbered labels keep long object names out of dense coordinates.
        occupied=set()
        for i,x,y in pairs:
            title=f'{labels[i]}；{ss[0]["name"]} {fmt(x)} {ss[0]["unit"]}；{ss[1]["name"]} {fmt(y)} {ss[1]["unit"]}'
            dot(xx(x),yy(y),5,title,'scatter-point')
            cell=(round(xx(x)/20),round(yy(y)/20))
            if cell not in occupied:text(xx(x)+8,yy(y)-8,str(i+1),cls='point-index')
            occupied.add(cell)
        key='<div class="scatter-key">'+''.join('<span><b>'+str(i+1)+'</b> '+esc(label)+'</span>' for i,label in enumerate(labels))+'</div><p class="visual-key">点的位置表示两个指标的对应关系，不连接成时间线；重叠点和不完整坐标请查精确表。</p>'
    elif kind=='heatmap':
        L,R=155,24
        longest=max((len(fmt(v)) for s in ss for v in s['values'] if v is not None),default=1)
        W=max(W,L+R+len(labels)*max(48,longest*8+12))
        cellw=(W-L-R)/len(labels)
        wrap=max(2,min(8,int(cellw/13)))
        T=35+16*max(len(chunks(label,wrap)) for label in labels)
        rh=max(48,15*max(len(chunks(s['name'],9)) for s in ss)+12)
        H=T+len(ss)*rh+64
        values=[v for s in ss for v in s['values'] if v is not None]
        low=min([0]+values);high=max([0]+values);diverging=low<0<high;maximum=max(abs(low),abs(high)) or 1
        light=(239,244,247);blue=(55,111,140);warm=(165,112,56)
        text(L,18,c['unit'],cls='axis-unit')
        for i,label in enumerate(labels):
            for j,p in enumerate(chunks(label,wrap)):text(L+(i+.5)*cellw,38+j*16,p,'middle')
        for j,s in enumerate(ss):
            y=T+j*rh
            parts=chunks(s['name'],9)
            for k,p in enumerate(parts):text(L-10,y+rh/2+4+(k-(len(parts)-1)/2)*15,p,'end')
            for i,v in enumerate(s['values']):
                x=L+i*cellw
                strength=0 if v is None else abs(v)/maximum
                color='#f3f5f7' if v is None else rgb(light,warm if v<0 else blue,strength)
                title=f'{s["name"]} · {labels[i]}：'+('未取得' if v is None else fmt(v)+' '+c['unit'])
                out.append(f'<rect class="heat-cell" x="{x+2:.2f}" y="{y+2:.2f}" width="{cellw-4:.2f}" height="{rh-4:.2f}" rx="4" fill="{color}" tabindex="0" aria-label="{esc(title)}"><title>{esc(title)}</title></rect>')
                text(x+cellw/2,y+rh/2+4,'—' if v is None else fmt(v),'middle','heat-value', '#fff' if strength>.62 else '#29475d')
        # One common legend for the whole matrix. No row-wise normalization.
        a,b=(-maximum,maximum) if diverging else (low,high)
        if a==b:b=a+1
        gx,gw=L,min(280,W-L-R);gy=H-35
        for k in range(40):
            v=a+(b-a)*k/39;color=rgb(light,warm if v<0 else blue,abs(v)/maximum)
            out.append(f'<rect x="{gx+gw*k/40:.2f}" y="{gy}" width="{gw/40+.1:.2f}" height="7" fill="{color}"/>')
        text(gx,gy+23,fmt(a));text(gx+gw,gy+23,fmt(b),'end')
        key='<p class="visual-key">全矩阵使用同一数值色阶；深浅表示数值强度，暖色表示负值，灰底“—”表示缺失，不代表零或好坏评级。</p>'
    else:
        L,R,T,B=160,155,32,42
        label_width=max((len(fmt(a)+' — '+fmt(b))*7+20 for a,b in zip(ss[0]['values'],ss[1]['values']) if a is not None and b is not None),default=155)
        R=max(R,label_width);W=max(W,L+R+260)
        rh=max(44,15*max(len(chunks(label,10)) for label in labels)+12)
        H=T+len(labels)*rh+B
        values=[v for s in ss for v in s['values'] if v is not None]
        low,high=bounds(values);xx=lambda v:L+(v-low)/(high-low)*(W-L-R)
        text(L,17,c['unit'],cls='axis-unit');text(W-12,17,'下界 — 上界','end','axis-unit')
        for j in range(5):
            v=low+(high-low)*j/4;line(xx(v),T,xx(v),H-B);text(xx(v),H-B+23,fmt(v),'middle')
        line(xx(0),T,xx(0),H-B,'#849bab')
        for i,label in enumerate(labels):
            cy=T+(i+.5)*rh
            for k,p in enumerate(chunks(label,10)):text(L-12,cy+4+(k-(len(chunks(label,10))-1)/2)*15,p,'end')
            a,b=ss[0]['values'][i],ss[1]['values'][i]
            if a is None or b is None:text(W-12,cy+4,'未取得','end');continue
            title=f'{label}：{fmt(a)} — {fmt(b)} {c["unit"]}；{c["range_meaning"]}'
            out.append(f'<g class="range-interval" tabindex="0" aria-label="{esc(title)}"><title>{esc(title)}</title>')
            line(xx(a),cy,xx(b),cy,'#79a3b5',7,'range-span')
            line(xx(a),cy-8,xx(a),cy+8,'#426e86',2);line(xx(b),cy-8,xx(b),cy+8,'#426e86',2)
            out.append('</g>')
            text(W-12,cy+4,fmt(a)+' — '+fmt(b),'end','value-label')
            if len(ss)==3 and ss[2]['values'][i] is not None:
                v=ss[2]['values'][i];dot(xx(v),cy,4.5,label+' · '+ss[2]['name']+'：'+fmt(v)+' '+c['unit'],'range-point')
        key='<p class="visual-key">区间含义：'+esc(c['range_meaning'])+('；圆点：'+esc(ss[2]['name']) if len(ss)==3 else '')+'。区间不自动表示置信区间或发生概率。</p>'
    minimum=f' style="min-width:{W}px"' if kind=='heatmap' and W>1000 else ''
    svg=f'<div class="svg-scroll"><svg class="chart-svg chart-{kind}" viewBox="0 0 {W} {H}"{minimum} role="img" aria-labelledby="chart-title-{index} chart-desc-{index}"><title id="chart-title-{index}">{esc(c["title"])}</title><desc id="chart-desc-{index}">{esc(c["insight"])}。精确值与来源见下方数据表。</desc>'+''.join(out)+'</svg></div>'
    return svg+key
