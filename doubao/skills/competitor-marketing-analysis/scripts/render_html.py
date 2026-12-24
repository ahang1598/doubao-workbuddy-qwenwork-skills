#!/usr/bin/env python3
"""Render the fixed research-editorial-v1 shell from v4 data; no network, research or SVG rewriting.
CLI: --data report.json --layout layout.json --output report.html [--query TEXT]
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import re
from string import Template
from urllib.parse import quote
from validate_report import ReportParser, normalize, validate_data, validate_html

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets' / 'research-template'
THEME_KEYS = {'primary','primary-deep','primary-soft','primary-tint','accent','accent-ink','accent-soft','accent-tint'}
NUM_RE = re.compile(r'[+-]?(?:\d+(?:\.\d+)?\s*[-~–—至]\s*)?\d+(?:\.\d+)?\s*(?:亿元|万元|万条|万港元|亿|万|港元|元|倍|条|天|%|％)')
PREFIX_RE = re.compile(r'^([一-龥A-Za-z0-9（）/与]{2,16}：)')
ROLES = {'prose','lead','finding','opportunity','hypothesis','verdict','risk'}

def esc(value):
    return html.escape(str(value), quote=True)

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def contrast(a, b):
    def luminance(color):
        rgb = [int(color[i:i+2],16)/255 for i in (1,3,5)]
        rgb = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in rgb]
        return sum(c*w for c,w in zip(rgb,(.2126,.7152,.0722)))
    lo, hi = sorted((luminance(a),luminance(b)))
    return (hi+.05)/(lo+.05)

def select_theme(query, config):
    presets = load(ASSETS/'themes.json')
    chosen = config.get('theme')
    reason = config.get('theme_reason','')
    if not chosen:
        chosen = presets['default']
        for rule in presets['query_rules']:
            if any(term.casefold() in query.casefold() for term in rule['terms']):
                chosen = rule['theme']
                break
        reason = '根据本次 query 的品类关键词选择预设；无匹配时采用中性 slate'
    if chosen not in presets['palettes']:
        raise ValueError('Unknown theme; use a preset plus complete custom_tokens')
    tokens = {**presets['shared'], **presets['palettes'][chosen]}
    overrides = config.get('custom_tokens',{})
    if overrides and not reason:
        raise ValueError('Custom VI colors need theme_reason with their actual basis')
    if not isinstance(overrides,dict) or set(overrides)-set(tokens):
        raise ValueError('Unknown custom color token')
    tokens.update(overrides)
    for key,value in tokens.items():
        if not isinstance(value,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',value):
            raise ValueError(f'Invalid six-digit color: {key}')
    pairs = [('primary','card'),('primary','primary-tint'),('ink','paper'),('ink-soft','card'),
             ('ink-faint','card'),('accent-ink','paper'),('on-dark','primary'),
             ('on-dark','primary-deep'),('on-dark-soft','primary'),('on-dark-soft','primary-deep')]
    for a,b in pairs:
        if contrast(tokens[a],tokens[b]) < 4.5:
            raise ValueError(f'Insufficient text contrast: {a}/{b}')
    return chosen, reason or '用户指定预设色板', tokens

def choose_columns(n):
    for cols in (4,3,2):
        if n >= cols and n % cols != 1: return cols
    return 1

class Renderer:
    def __init__(self,data,layout,base,query=''):
        self.data,self.layout,self.base = data,layout,Path(base).resolve()
        self.report=data['report']
        if self.report.get('schema_version') != 4:
            raise ValueError('New template requires v4')
        if self.report.get('html_navigation') != 'top_sticky' or self.report.get('html_navigation_position') != 'before_cover':
            raise ValueError('Set report.html_navigation=top_sticky and html_navigation_position=before_cover before rendering')
        result,self.ctx = validate_data(data,self.base)
        if result.errors: raise ValueError('\n'.join(result.errors))
        self.blocks=data['output']['blocks']
        self.block_map={b['id']:b for b in self.blocks}
        self.sections=data['output']['sections']
        if not isinstance(layout,dict): raise ValueError('layout must be an object')
        self.cfg=layout.get('blocks',{})
        if not isinstance(self.cfg,dict) or set(self.cfg)-set(self.block_map):
            raise ValueError('layout.blocks references unknown blocks')
        self.hero_ids=layout.get('hero_block_ids',[])
        if not isinstance(self.hero_ids,list) or self.hero_ids != [b['id'] for b in self.blocks[:len(self.hero_ids)]]:
            raise ValueError('Hero metadata must be the canonical leading blocks in exact order')
        if any(self.block_map[bid]['kind'] != 'paragraph' or self.block_map[bid]['section_id'] != self.sections[0]['id'] for bid in self.hero_ids):
            raise ValueError('Hero metadata must be first-section paragraph blocks')
        first=self.sections[0]['id']
        self.brief=layout.get('brief_section_id', first)
        if self.brief != first: raise ValueError('brief_section_id must be the first declared section')
        self.collapsed=layout.get('collapsed_section_ids',[s['id'] for s in self.sections if re.search('来源|附录|方法',s['title'])])
        if not isinstance(self.collapsed,list) or set(self.collapsed)-set(self.ctx['sections']):
            raise ValueError('Unknown collapsed section')
        if self.brief in self.collapsed: raise ValueError('Core findings must not be collapsed')
        if any(b['section_id'] in self.collapsed and self.cfg.get(b['id'],{}).get('role') in {'lead','finding','opportunity','hypothesis','verdict','risk'} for b in self.blocks):
            raise ValueError('Do not collapse core findings, decisions or material limitations')
        self.num_map={s['number']:s for s in data['sources']}
        self.theme,self.reason,self.tokens=select_theme(query or self.report['title']+' '+ ' '.join(q['ask'] for q in data['queries']),layout)
        self.opportunity_index=0

    def inline(self,text,highlight=True):
        parts=[]
        for seg in re.split(r'(\[\d+\])',text):
            cite=re.fullmatch(r'\[(\d+)\]',seg)
            if cite:
                n=int(cite[1]); url=self.num_map[n]['url']
                parts.append(f'<a href="{esc(url)}" rel="noopener noreferrer">[{n}]</a>')
            elif highlight:
                pos=0
                for m in NUM_RE.finditer(seg):
                    parts.append(esc(seg[pos:m.start()]))
                    parts.append(f'<span class="num">{esc(m[0])}</span>')
                    pos=m.end()
                parts.append(esc(seg[pos:]))
            else: parts.append(esc(seg))
        return ''.join(parts)

    def lines(self,text,cfg):
        if 'segments' in cfg:
            segments=cfg['segments']
            if not isinstance(segments,list) or not all(isinstance(x,str) for x in segments) or ''.join(segments)!=text:
                raise ValueError('segments must concatenate to the original text exactly')
            return segments
        split=cfg.get('split','auto')
        if split not in {'auto','sentence','semicolon','none'}: raise ValueError('Unknown split mode')
        if split=='auto': split='semicolon' if '；' in text else 'sentence' if len(text)>180 else 'none'
        separator='；' if split=='semicolon' else '。' if split=='sentence' else None
        if separator is None:return [text]
        return re.findall(r'[^'+separator+r']*'+separator+r'|[^'+separator+r']+$',text)

    def text_body(self,text,cfg):
        if 'segments' in cfg:
            return ''.join('<span class="line">'+self.inline(x)+'</span>' for x in self.lines(text,cfg))
        m=PREFIX_RE.match(text)
        prefix='<span class="tag">'+self.inline(m[1],False)+'</span>' if m else ''
        body=text[m.end():] if m else text
        return prefix+''.join('<span class="line">'+self.inline(x)+'</span>' for x in self.lines(body,cfg))

    def render_block(self,b):
        bid,kind,text=b['id'],b['kind'],b['text']
        cfg=self.cfg.get(bid,{})
        if not isinstance(cfg,dict):raise ValueError(f'Bad layout for {bid}')
        role=cfg.get('role','risk' if kind=='callout' else 'lead' if text.startswith('主发现：') else 'prose')
        if role not in ROLES:raise ValueError(f'Unknown block role {role}')
        binding=f'data-block-id="{esc(bid)}"'
        if kind in {'paragraph','callout'}:
            inner=self.text_body(text,cfg)
            if role=='finding':
                result=f'<div class="vcard"><p {binding}>{self.inline(text)}</p></div>'
            elif role in {'opportunity','hypothesis'}:
                self.opportunity_index+=1
                result=f'<div class="opp'+(' hyp' if role=='hypothesis' else '')+f'"><span class="opp-no" aria-hidden="true">{self.opportunity_index:02d}</span><div class="opp-body" {binding}>{inner}</div></div>'
            else:
                cls={'lead':'lead','verdict':'verdict-bar','risk':'callout risk'}.get(role,'callout' if kind=='callout' else 'prose')
                result=f'<div class="{cls}" {binding}>{inner}</div>'
        elif kind=='list':
            items=cfg.get('items',b.get('items'))
            if not isinstance(items,list) or not items or not all(isinstance(x,str) for x in items):
                raise ValueError(f'{bid}: explicit list items required; do not guess from flattened text')
            if normalize(' '.join(items))!=normalize(text):raise ValueError(f'{bid}: list items differ from text')
            lis=[]
            for item in items:
                m=PREFIX_RE.match(item)
                lis.append('<li>'+('<span class="mt">'+self.inline(m[1],False)+'</span>'+self.inline(item[m.end():]) if m else self.inline(item))+'</li>')
            list_cols=choose_columns(len(items))
            if list_cols==4: list_cols=2 if len(items)%2==0 else 1
            result=f'<div class="card mini-grid" {binding} style="--list-cols:{list_cols};--list-mid-cols:{2 if len(items)%2==0 else 1}"><ul>{"".join(lis)}</ul></div>'
        elif kind=='table':
            rows=cfg.get('rows',b.get('rows'))
            caption=cfg.get('caption',b.get('caption',''))
            if not isinstance(rows,list) or not rows or not all(isinstance(row,list) and row and all(isinstance(c,str) for c in row) for row in rows):
                raise ValueError(f'{bid}: explicit rows required')
            n=len(rows[0])
            if any(len(row)!=n for row in rows):raise ValueError('Ragged table')
            if normalize(' '.join(([caption] if caption else [])+[c for row in rows for c in row]))!=normalize(text):
                raise ValueError(f'{bid}: table cells differ from text')
            cols='<colgroup>'+''.join(f'<col style="width:{100/n:.6f}%">' for _ in range(n))+'</colgroup>'
            header=''.join('<th scope="col">'+self.inline(c,False)+'</th>' for c in rows[0])
            body=''.join('<tr>'+''.join('<td>'+self.inline(c)+'</td>' for c in row)+'</tr>' for row in rows[1:])
            result=f'<div class="tbl-wrap" {binding}>'+('<p class="tbl-cap">'+self.inline(caption)+'</p>' if caption else '')+f'<table>{cols}<thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>'
        elif kind=='visual':
            v=self.ctx['visuals'][b['visual_id']];entry=v['assets']['standalone_html']
            path=(self.base/entry['asset']).resolve()
            if not path.is_relative_to(self.base):raise ValueError('Visual path escapes report directory')
            raw=path.read_bytes()
            if entry['format']=='svg':image=raw.decode('utf-8').strip()
            else:
                mime={'png':'image/png','jpeg':'image/jpeg','webp':'image/webp','gif':'image/gif'}[entry['format']]
                image=f'<img data-visual-id="{esc(v["id"])}" data-source-id="{esc(v["source_ids"][0])}" alt="{esc(v["alt"])}" src="data:{mime};base64,{base64.b64encode(raw).decode()}">'
            result=f'<figure class="chart-box" {binding}><div class="chart-scroll">{image}</div><figcaption>{self.inline(text,False)}</figcaption></figure>'
        elif kind=='references':
            # Retain the actual canonical wording; never synthesize citation/source status text.
            chunks=re.findall(r'\[\d+\][\s\S]*?(?=\[\d+\]|$)',text)
            if normalize(''.join(chunks))!=normalize(text):raise ValueError('References need leading numbered entries')
            result=f'<div class="src-list" {binding}><ol>'+''.join('<li>'+self.inline(chunk,False)+'</li>' for chunk in chunks)+'</ol></div>'
        else:raise ValueError(f'Unknown block kind {kind}')
        parser=ReportParser();parser.feed(result)
        if len(parser.blocks)!=1 or normalize(''.join(parser.blocks[0]['text']))!=normalize(text):
            raise ValueError(f'{bid}: rendered visible text differs from canonical text')
        return result

    def render(self):
        nav_links=[];parts=[]
        for i,s in enumerate(self.sections):
            anchor=s.get('anchor') or 'section-'+s['id']
            if not isinstance(anchor,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',anchor):raise ValueError('Use a safe ASCII anchor')
            nav_links.append(f'<a href="#{esc(anchor)}">{esc(s["title"])}</a>')
            bs=[b for b in self.blocks if b['section_id']==s['id'] and b['id'] not in self.hero_ids]
            brief=s['id']==self.brief
            findings=[b for b in bs if self.cfg.get(b['id'],{}).get('role')=='finding']
            if findings and (not brief or [b['id'] for b in findings] != [b['id'] for b in bs[:len(findings)]]):
                raise ValueError('Findings must form the leading group of the brief section')
            parts.append(f'<section id="{esc(anchor)}"'+(' class="brief"' if brief else '')+'><div class="sec-head"><div class="sec-no" aria-hidden="true">'+f'{i:02d} · '+esc(s.get('label',s['title']))+f'</div><h2 class="'+('brief-title' if brief else 'sec-title')+f'" data-section-id="{esc(s["id"])}">{esc(s["title"])}</h2></div>')
            if s['id'] in self.collapsed:
                parts.append('<details class="report-details" data-print-expand><summary>展开来源与详细方法</summary><div class="details-body">')
            if findings:
                parts.append(f'<div class="verdict" style="--finding-cols:{choose_columns(len(findings))};--finding-mid-cols:{2 if len(findings)%2==0 else 1}">')
                for n,b in enumerate(findings,1):
                    card=self.render_block(b).replace('<div class="vcard">',f'<div class="vcard"><div class="vt" aria-hidden="true">核心发现 {n:02d}</div>',1)
                    parts.append(card)
                parts.append('</div>')
            parts.extend(self.render_block(b) for b in bs[len(findings):])
            if s['id'] in self.collapsed:parts.append('</div></details>')
            parts.append('</section>')
        css=':root{'+''.join(f'--{key}:{value};' for key,value in self.tokens.items())
        r,g,b=[int(self.tokens['accent'][i:i+2],16) for i in (1,3,5)]
        css+=f'--hero-glow:rgba({r},{g},{b},.3);}}\n'+(ASSETS/'report.css').read_text(encoding='utf-8')
        favicon='data:image/svg+xml,'+quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="{self.tokens["primary"]}"/><path d="M20 18h24v28H20zM25 26h14M25 33h14" fill="none" stroke="{self.tokens["on-dark"]}" stroke-width="3"/></svg>',safe='')
        nav='<nav class="topnav report-toc" data-report-toc="top-sticky" aria-label="报告目录"><div class="toc-inner">'+''.join(nav_links)+'</div></nav>'
        script=(ROOT/'assets'/'report-toc.js').read_text(encoding='utf-8')
        if re.search(r'</(?:script|style)',script+css,re.I):raise ValueError('Unsafe closing tag in inline assets')
        return Template((ASSETS/'shell.html').read_text(encoding='utf-8')).substitute(
            lang=esc(self.layout.get('lang','zh-CN')),content_version=esc(self.report['content_version']),
            title=esc(self.report['title']),theme_name=esc(self.theme),favicon=favicon,css=css,
            navigation=nav,kicker=esc(self.layout.get('kicker','营销竞品分析')),
            hero_meta='<div class="meta">'+''.join(self.render_block(self.block_map[bid]) for bid in self.hero_ids)+'</div>' if self.hero_ids else '',
            sections='\n'.join(parts),footer_title=esc(self.report['title']),
            footer_meta=esc('研究快照 '+self.report['content_version']+' · '+str(len(self.data['sources']))+'份公开来源 · 独立离线报告'),script=script)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,required=True);p.add_argument('--layout',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--query',default='')
    args=p.parse_args()
    try:
        renderer=Renderer(load(args.data),load(args.layout),args.data.resolve().parent,args.query)
        output=renderer.render()
        if not args.output.parent.exists():raise ValueError('Output parent directory does not exist')
        args.output.write_text(output,encoding='utf-8',newline='\n')
        result=renderer.ctx
        from validate_report import Result
        checks=Result();validate_html(args.output,result,checks)
        if checks.errors:raise ValueError('\n'.join(checks.errors))
        print(f'RENDER PASS: template=research-editorial-v1; theme={renderer.theme}; '+renderer.reason)
        return 0
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print('ERROR: '+str(exc));return 1

if __name__=='__main__':raise SystemExit(main())
