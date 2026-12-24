"""Sourced evidence stages, without numerical completion scores."""
import html


def esc(value):
    return html.escape(str(value),quote=True)


def evidence_path(item):
    steps=item.get('steps',[])
    if not steps:return ''
    cards=[]
    for i,step in enumerate(steps):
        refs=' '.join('<a href="#fact-'+esc(fid)+'">['+esc(fid)+']</a>' for fid in step['fact_ids'])
        cards.append('<li class="evidence-step"><div class="step-heading"><span class="step-index">'+str(i+1).zfill(2)+'</span><h5>'+esc(step['title'])+'</h5></div><p>'+esc(step['evidence'])+' <span class="refs">'+refs+'</span></p></li>')
    return '<ol class="evidence-path">'+''.join(cards)+'</ol><p class="visual-key">顺序表示研究环节；各环节以所列证据为准，不代表已全部完成或具备收入确认条件。</p>'
