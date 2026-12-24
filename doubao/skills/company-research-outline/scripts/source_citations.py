"""Resolve internal evidence IDs to first-cited, numbered, actually-read sources."""
import html
import re
from urllib.parse import urlsplit, urldefrag


def esc(value):return html.escape(str(value),quote=True)


def origin_key(source):
    if source.get('origin_id'):return ('origin',source['origin_id'])
    url=source.get('url')
    if url:return ('url',urldefrag(url)[0])
    return ('document',source.get('title'),source.get('date'),source.get('period'))


class SourceCitations:
    def __init__(self,data):
        self.facts={f['id']:f for f in data['facts']}
        self.sources={s['id']:s for s in data['sources']}
        self.calculations={c['id']:c for c in data.get('calculations',[])}
        self.entries=[];self.numbers={}

    def sources_for_calculation(self,cid):
        calc=self.calculations[cid];ids=list(calc['source_ids'])
        for item in calc['inputs'].values():ids+=item['source_ids']
        return list(dict.fromkeys(ids))

    def sources_for_fact(self,fid):
        # A calculation can be cited directly; no duplicate fact record is needed.
        if fid not in self.facts:
            return self.sources_for_calculation(fid)
        fact=self.facts[fid];ids=list(fact['source_ids'])
        cid=fact.get('calculation_id')
        if cid in self.calculations:ids+=self.sources_for_calculation(cid)
        return list(dict.fromkeys(ids))

    def cite_sources(self,ids):
        nums=[]
        for sid in ids:
            source=self.sources[sid]
            key=origin_key(source)
            if key not in self.numbers:
                self.numbers[key]=len(self.entries)+1;self.entries.append([source])
            number=self.numbers[key]
            if source not in self.entries[number-1]:self.entries[number-1].append(source)
            if number not in nums:nums.append(number)
        return '<span class="refs">'+' '.join('<a href="#source-'+str(n)+'" title="'+esc(self.entries[n-1][0]['title'])+'">['+str(n)+']</a>' for n in nums)+'</span>'

    def cite_facts(self,ids):
        return self.cite_sources([sid for fid in ids for sid in self.sources_for_fact(fid)])

    def rewrite(self,markup):
        def inline(match):
            key=match[1]
            prefix='fact' if key in self.facts or key in self.calculations else ('source' if key in self.sources else None)
            return '<a href="#'+prefix+'-'+esc(key)+'">['+esc(key)+']</a>' if prefix else match[0]
        # Normalize plain bracketed IDs without nesting links or touching attributes.
        parts=re.split(r'(<[^>]+>)',markup);in_link=False
        for i,part in enumerate(parts):
            if i%2:
                if re.match(r'<a(?:\s|>)',part):in_link=True
                elif part.startswith('</a>'):in_link=False
            elif not in_link:parts[i]=re.sub(r'\[([A-Za-z][A-Za-z0-9_-]*)\]',inline,part)
        markup=''.join(parts)
        anchor=r'<a href="#(?:fact|source)-[^\"]+">[^<]*</a>'
        pattern=r'<span class="refs">(?:\s*'+anchor+r'\s*)+</span>|'+anchor
        def resolve(match):
            ids=[]
            for prefix,value in re.findall(r'href="#(fact|source)-([^\"]+)"',match[0]):
                value=html.unescape(value)
                ids.extend(self.sources_for_fact(value) if prefix=='fact' else [value])
            return self.cite_sources(ids)
        return re.sub(pattern,resolve,markup)

    def source_list(self):
        out=['<h3>实际阅读来源</h3><ol class="source-list">']
        for number,group in enumerate(self.entries,1):
            source=group[0];url=source.get('url');valid=False
            if isinstance(url,str):
                try:
                    parsed=urlsplit(url);valid=parsed.scheme in ('https','http') and bool(parsed.netloc) and not parsed.username and not any(ord(c)<32 for c in url)
                except ValueError:pass
            title=('<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'">'+esc(source['title'])+'</a>') if valid else esc(source['title'])
            locators='；'.join(dict.fromkeys(s['locator'] for s in group))
            out.append('<li id="source-'+str(number)+'">'+title+'<p class="note">'+esc(source['date'])+'；期间：'+esc(source['period'])+'；阅读定位：'+esc(locators)+'</p></li>')
        return ''.join(out)+'</ol>'
