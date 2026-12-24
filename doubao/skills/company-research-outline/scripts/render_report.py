#!/usr/bin/env python3
"""Deterministic, single-file HTML renderer for prepared research input.
Standard-library-only; offline assets are inlined.
"""
from __future__ import annotations
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from charts import chart_markup, consolidate_trends
from inline_emphasis import emphasis_spans
from evidence_visuals import evidence_path
from combo_charts import combo_meta
from chart_views import choose_view
from source_citations import SourceCitations


def esc(value):
    return html.escape(str(value), quote=True)


def followup_markup(text, phrases):
    spans=emphasis_spans(text,phrases)
    result=[]; cursor=0
    for start,end in spans:
        result.append(esc(text[cursor:start]))
        result.append('<strong class="follow-emphasis">'+esc(text[start:end])+'</strong>')
        cursor=end
    result.append(esc(text[cursor:]))
    return ''.join(result)


def safe_url(value):
    if not isinstance(value,str): return None
    try:
        parsed=urlsplit(value)
        if parsed.scheme not in ('http','https') or not parsed.netloc or parsed.username: return None
        if any(ord(c)<32 for c in value): return None
        return value
    except ValueError: return None


def reference_links(ids, prefix='fact'):
    return '<span class="refs">' + ' '.join(f'<a href="#{prefix}-{esc(sid)}">[{esc(sid)}]</a>' for sid in ids) + '</span>'


def numeric_cell(value):
    value=re.sub(r'\s*\[(?:F|C)\d+\]\s*','',str(value)).strip().replace('−','-').replace('，',',')
    amount=r'[+\-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
    return bool(re.fullmatch(r'(?:约|超过|低于|≥|≤|>|<|~|≈)?\s*\(?'+amount+r'(?:\s*(?:～|~|至|—|–|-)\s*'+amount+r')?\s*(?:%|％|pp|pct|个百分点|倍|元|万元|亿元|万|亿|家|个|件|台|吨|人|天|月|年)?\)?',value,re.I))


def table_markup(headers, rows, numeric_columns=None):
    count=len(headers)
    if not count: return ''
    widths=[100/count]*count
    if count >= 3:
        widths=[24]+[(76/(count-1))]*(count-1)
    columns=''.join(f'<col style="width:{width:.4f}%">' for width in widths)
    if numeric_columns is None:
        missing={'','—','--','-','未取得','未披露','不适用','N/A'}
        numeric_columns=[]
        for i in range(count):
            if str(headers[i]).strip() in {'期间','年份','年度','日期','季度','分类','期间／分类','期间/分类'}:continue
            values=[str(row[i]).strip() for row in rows if str(row[i]).strip() not in missing]
            if values and all(numeric_cell(value) for value in values):numeric_columns.append(i)
    numeric_columns=set(numeric_columns)
    def cls(i):return ' class="numeric"' if i in numeric_columns else ''
    head=''.join('<th scope="col"'+cls(i)+'>'+esc(cell)+'</th>' for i,cell in enumerate(headers))
    body=''.join('<tr>'+''.join('<td'+cls(i)+'>'+esc(cell)+'</td>' for i,cell in enumerate(row))+'</tr>' for row in rows)
    return f'<div class="table-scroll"><table><colgroup>{columns}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


ASSET_DIR = Path(__file__).resolve().parent.parent / 'assets'
CSS = (ASSET_DIR / 'report.css').read_text(encoding='utf-8')
JS = (ASSET_DIR / 'report.js').read_text(encoding='utf-8')


def metrics_markup(metrics):
    count=len(metrics)
    columns=3 if count>=6 else max(1,count)
    cards=[]
    for m in metrics:
        state=m['value'] in ('未取得','不适用')
        value_class='metric-number metric-state' if state else 'metric-number'
        qualifier=('<span class="metric-qualifier">'+esc(m['qualifier'])+'</span>') if m.get('qualifier') else ''
        unit=('<span class="metric-unit">'+esc(m['unit'])+'</span>') if m['unit'] else ''
        cards.append('<div class="metric"><div class="label">'+esc(m['label'])+'</div><div class="value">'+qualifier+'<span class="'+value_class+'">'+esc(m['value'])+'</span>'+unit+'</div><div class="context">'+esc(m['context'])+reference_links(m['fact_ids'])+'</div></div>')
    return '<div class="metrics" style="--metric-columns:'+str(columns)+'">'+''.join(cards)+'</div>'


def resolve_chart_layouts(charts):
    """Half-width is a pairing preference. An unpaired card must span the row."""
    layouts=['wide']*len(charts)
    i=0
    while i<len(charts)-1:
        if all(c.get('layout','wide')=='half' and c.get('type') not in ('aligned_trends','combo') for c in charts[i:i+2]):
            layouts[i]=layouts[i+1]='half';i+=2
        else:i+=1
    return layouts


def evidence_links(item):
    links=' '.join(f'<a class="question-jump" href="#question-{esc(qid)}" aria-label="跳转到问题 {esc(qid)}">{esc(qid)}</a>' for qid in item['question_ids'])
    return '<div class="evidence-links">'+reference_links(item['fact_ids'])+'<span class="refs">'+links+'</span></div>'


# Legacy callers retain metadata only; retired prose is never read.
evidence_reasoning = evidence_links

def agenda_markup(data):
    """Relative meeting timeline; retain every slot and unassigned priority question."""
    qmap={q['id']:q for q in data['questions']}
    priority=data.get('priority_question_ids',[q['id'] for q in data['questions'] if q['priority']=='P0'])
    priority_set=set(priority)
    def question_link(qid):
        q=qmap[qid];important=qid in priority_set
        title=q['title']
        label=esc(qid)+'<span class="agenda-question-title">'+esc(title)+'</span>' if important else esc(qid)
        marker='<span class="agenda-priority-tag">重点</span>' if important else ''
        return '<a class="agenda-question'+(' is-priority' if important else '')+'" href="#question-'+esc(qid)+'" title="'+esc(title)+'" aria-label="'+esc(qid+' · '+title+(' · 重点' if important else ''))+'">'+marker+label+'</a>'
    slots=[];elapsed=0;assigned=set()
    for i,item in enumerate(data['agenda']):
        end=elapsed+item['minutes'];qids=item['question_ids'];assigned.update(qids)
        links=''.join(question_link(qid) for qid in qids)
        questions='<div class="agenda-questions">'+links+'</div>' if links else ''
        slots.append('<li class="agenda-slot"><div class="agenda-time"><span>'+f'{elapsed:02d}–{end:02d}'+'</span><small>分钟</small></div><div class="agenda-slot-body"><div class="agenda-slot-heading"><h4>'+esc(item['label'])+'</h4><span class="agenda-duration">'+str(item['minutes'])+' 分钟</span></div>'+questions+'</div></li>')
        elapsed=end
    unassigned=[qid for qid in priority if qid not in assigned]
    extra='<div class="agenda-unscheduled"><p class="note">未分配时段的重点题 · 现场择要补充</p><div class="agenda-questions">'+''.join(question_link(qid) for qid in unassigned)+'</div></div>' if unassigned else ''
    return '<div class="paper agenda-card"><div class="agenda-overview"><div><p class="agenda-kicker">建议讨论顺序</p><p class="note">'+esc(data['meeting'])+'</p></div><div class="agenda-total"><strong>'+str(data['minutes'])+'</strong><span>分钟</span></div></div><p class="agenda-key">时间为会内相对分钟'+('；带“重点”标记的问题优先讨论。' if priority else '。')+'</p><ol class="agenda-timeline">'+''.join(slots)+'</ol>'+extra+'</div>'


def render(data):
    sections=[]
    baseline_title=data.get('baseline_title','关键观察与调研线索')
    if baseline_title in ('关键证据与分析','经营数据与关键观察'):
        baseline_title='关键观察与调研线索'
    sections.append(metrics_markup(data['metrics']))
    has_visuals=bool(data['charts'] or data['tables'] or data.get('evidence_notes'))
    nav=[('judgment','核心判断与假设'),('baseline',baseline_title),('questions','问题清单'),('meeting-plan','时间分配'),('takeaways','会后数据'),('sources','口径与来源')]
    if not has_visuals: nav=[item for item in nav if item[0]!='baseline']
    sections.append('<nav aria-label="报告目录">'+''.join(f'<a href="#{sid}">{esc(title)}</a>' for sid,title in nav)+'</nav>')
    sections.append('<section id="judgment"><h2>核心判断与假设</h2><div class="paper"><p class="lead">'+esc(data['thesis'])+reference_links(data['thesis_facts'])+'</p>')
    for hyp in data['hypotheses']:
        impact_refs=reference_links(hyp['impact_analysis']['fact_ids'])
        sections.append(f'<article class="hyp"><h4>{esc(hyp["id"])}　{esc(hyp["claim"])}</h4><p>{esc(hyp["evidence"])}{reference_links(hyp["fact_ids"])}</p><p class="hyp-impact"><strong>若不成立：</strong>{esc(hyp["impact"])}{impact_refs}</p><p class="note">对应问题：'+', '.join(esc(q) for q in hyp['question_ids'])+'</p></article>')
    sections.append('</div></section>')
    baseline_start=len(sections)
    sections.append('<section id="baseline"><h2>'+esc(baseline_title)+'</h2>')
    sections.append('<div class="chart-grid">')
    layouts=resolve_chart_layouts(data['charts'])
    used_views=set()
    for index,chart in enumerate(data['charts']):
        layout=layouts[index]
        chart=consolidate_trends(dict(chart,layout=layout))
        variant=choose_view(chart,data.get('visual_seed'),index,used_views)
        used_views.add(variant)
        if chart['type']=='combo':chart=dict(chart,unit=chart['series'][0]['unit'] if variant in ('bar','horizontal_bar','dumbbell') else ('各坐标轴分别标注' if variant=='scatter' else combo_meta(chart)))
        reading='<figcaption class="caption chart-foot">'+esc(chart['note'])+'</figcaption>'+evidence_links(chart)
        sections.append('<figure class="paper chart-card '+layout+'" style="margin:0"><h4>'+esc(chart['title'])+'</h4><p class="chart-insight">'+esc(chart['insight'])+'</p><p class="evidence-meta">'+esc(chart['period'])+' · 单位：'+esc(chart['unit'])+'</p>'+chart_markup(chart,index,before_data=reading,variant=variant)+'</figure>')
    sections.append('</div><div class="baseline-tables">')
    for item in data['tables']:
        table=table_markup(item['headers'],item['rows'],item.get('numeric_columns'))
        sections.append('<div class="paper"><h4>'+esc(item['title'])+'</h4>'+table+'<p class="caption">'+esc(item['caption'])+'</p>'+evidence_links(item)+'</div>')
    for item in data.get('evidence_notes',[]):
        sections.append('<article class="paper evidence-note"><h4>'+esc(item['title'])+'</h4><p class="evidence-observation">'+esc(item['observation'])+'</p>'+evidence_path(item)+evidence_links(item)+'</article>')
    sections.append('</div>')
    sections.append('</section>')
    if not has_visuals: del sections[baseline_start:]
    sections.append('<section id="questions"><h2>问题清单</h2><p class="note">P0 必问 · P1 重要 · P2 补充；对象为建议提问对象。共 '+str(len(data['questions']))+' 个主问题，追问不另计。</p><div class="tools"><input id="question-search" aria-label="搜索问题" placeholder="搜索主题、问题或要问清楚的信息"><button data-filter="all" aria-pressed="true">全部</button><button data-filter="P0" aria-pressed="false">P0 必问</button><button data-filter="P1" aria-pressed="false">P1 重要</button><button data-filter="P2" aria-pressed="false">P2 补充</button><span id="question-count" class="count" aria-live="polite"></span></div>')
    groups=list(dict.fromkeys(q['group'] for q in data['questions']))
    group_intros={item['group']:item for item in data.get('question_groups', [])}
    for group in groups:
        sections.append('<div class="qgroup"><h3>'+esc(group)+'</h3>')
        intro=group_intros.get(group)
        if intro:
            sections.append('<p class="group-intro">'+esc(intro['intro'])+reference_links(intro['fact_ids'])+'</p>')
        for q in data['questions']:
            if q['group']!=group: continue
            sections.append(f'<article id="question-{esc(q["id"])}" class="question" data-priority="{esc(q["priority"])}"><div class="qhead"><span class="qid">{esc(q["id"])}</span><span class="badge">{esc(q["priority"])}</span><h4>{esc(q["title"])}</h4><span class="audience">{esc(q["audience"])}</span></div><p class="ask">{esc(q["ask"])}{reference_links(q["fact_ids"])}</p>')
            followups=q.get('followups',[])
            if followups:
                emphasis=q.get('followup_emphasis',[[] for _ in followups])
                sections.append('<div class="follow-row"><span class="follow-label">追问</span><ul class="followups">'+''.join('<li>'+followup_markup(f,emphasis[i])+'</li>' for i,f in enumerate(followups))+'</ul></div>')
            sections.append('<div class="clarify"><div class="clarify-label">要问清楚什么</div><div><p class="purpose">'+esc(q['purpose'])+'</p></div></div>')
            sections.append('</article>')
        sections.append('</div>')
    sections.append('</section><section id="meeting-plan"><h2>讨论重点与时间安排</h2>'+agenda_markup(data)+'</section>')
    sections.append('<section id="takeaways"><h2>会后须取得的数据</h2>'+table_markup(['数据项／问题','口径','用途'],[[item['item']+'（'+', '.join(item['question_ids'])+'）',item['caliber'],item['use']] for item in data['takeaways']])+'</section>')
    citations=SourceCitations(data)
    body=citations.rewrite(''.join(sections))
    limits=citations.rewrite('<section id="sources"><h2>口径、材料缺口与来源</h2><ul>'+''.join('<li>'+esc(item)+'</li>' for item in data['limitations'])+'</ul>')
    body+=limits+citations.source_list()+'</section><footer><p>本文件用于会前内部研究与管理层交流，不构成投资建议。事实以所列原始材料为准，计算与假设不等于公司指引。</p><button id="print-report" class="print-button">浏览器打印</button></footer>'
    favicon='data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"%3E%3Crect width="32" height="32" rx="4" fill="%2314304c"/%3E%3Cpath d="M8 9h16M8 16h12M8 23h16" stroke="white" stroke-width="2"/%3E%3C/svg%3E'
    return ('<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+esc(data['company'])+'调研问题清单</title><link rel="icon" href="'+esc(favicon)+'"><style>'+CSS+'</style></head><body><header class="mast"><div class="mast-inner"><div class="company">'+esc(data['company'])+'　'+esc(data['code'])+'</div><h1>'+esc(data['title'])+'</h1><div class="meta"><span>生成日期：'+esc(data['compiled_on'])+'</span><span>信息截止：'+esc(data['cutoff'])+'</span><span>'+esc(data['basis'])+'</span><span>'+esc(data['unit'])+'</span></div></div></header><main class="wrap">'+body+'</main><script>'+JS+'</script></body></html>')


def main():
    if len(sys.argv)!=3:
        print('Usage: python render_report.py <research.json> <report.html>'); return 2
    source,target=Path(sys.argv[1]),Path(sys.argv[2])
    if source.suffix.lower()!='.json' or target.suffix.lower()!='.html':
        print('Input must be JSON, final output must be HTML'); return 2
    if target.exists():
        print('Output already exists: retain the previous version instead of silent overwrite'); return 2
    if not target.parent.is_dir():
        print('Output parent directory does not exist'); return 2
    try:
        data=json.loads(source.read_text(encoding='utf-8-sig'))
        result=render(data)
        with target.open('x',encoding='utf-8-sig') as f:
            f.write(result)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(f'Render failed: {exc}'); return 1
    print('Created one HTML:',target)
    return 0

if __name__=='__main__':
    sys.exit(main())
