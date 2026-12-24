#!/usr/bin/env python3
"""Generate one self-contained HTML report. Python standard library only.

Usage: publish_report.py report.json --body body.html --output report.html
See references/publishing.md for the authoring interface.
"""
from __future__ import annotations

import argparse
import ast
from decimal import Decimal, ROUND_HALF_UP, localcontext
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

import render_chart

TOKEN = re.compile(r"\{\{(cite|metric|chart|table):([^{}]+)\}\}")
SIZES = {"compact": (480, 400), "standard": (600, 480), "wide": (960, 720)}


class ReadingFlow(HTMLParser):
    """Let text wrap around a figure in an explicitly authored figure/text unit."""
    VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.offsets = [0]
        for match in re.finditer('\n', source):
            self.offsets.append(match.end())
        self.root = {"children": []}
        self.stack = [self.root]

    def append(self, value):
        self.stack[-1]['children'].append(value)

    def handle_starttag(self, tag, attrs):
        node = dict(tag=tag, attrs=attrs, opening=self.get_starttag_text(), closing='', children=[])
        self.append(node)
        if tag not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        line, column = self.getpos()
        start = self.offsets[line-1]+column
        closing = self.source[start:self.source.index('>',start)+1]
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i]['tag'] == tag:
                self.stack[i]['closing'] = closing
                del self.stack[i:]
                return
        self.append(closing)

    def handle_data(self, data):
        self.append(data)

    def handle_entityref(self, name):
        self.append('&'+name+';')

    def handle_charref(self, name):
        self.append('&#'+name+';')

    def handle_comment(self, text):
        self.append('<!--'+text+'-->')

    def render(self, node=None):
        node = self.root if node is None else node
        if isinstance(node,str):
            return node
        children = node['children']
        meaningful = [c for c in children if not isinstance(c,str) or c.strip()]
        classes = (dict(node.get('attrs',[])).get('class') or '').split()
        grouped = any(c in classes for c in ('split-reading','section-grid'))
        if grouped and len(meaningful) == 2 and all(isinstance(c,dict) for c in meaningful):
            figures = [c for c in meaningful if c.get('tag') == 'figure']
            copies = [c for c in meaningful if c.get('tag') in {'div','p','ul','ol'}]
            if len(figures) == len(copies) == 1:
                # The author has already associated this copy with this figure.
                side = 'figure-left' if meaningful[0] is figures[0] else 'figure-right'
                attrs = [(k,v) for k,v in node['attrs'] if k != 'class']
                attrs.append(('class',' '.join(classes+['reading-flow',side])))
                opening = '<'+node['tag']+''.join(' '+k+(f'="{escape(v,quote=True)}"' if v is not None else '') for k,v in attrs)+'>'
                prose = self.render(copies[0])
                return opening+self.render(figures[0])+prose+node['closing']
        return node.get('opening','')+''.join(self.render(c) for c in children)+node.get('closing','')


class LayoutSizes(HTMLParser):
    """Read the author's layout containers before drawing their charts."""
    def __init__(self):
        super().__init__()
        self.stack, self.sizes = [], {}

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        inherited = self.stack[-1][1] if self.stack else None
        if any(c in classes for c in ("split-reading", "section-grid", "columns")):
            inherited = "compact"
        if "chart-major" in classes:
            inherited = "standard"
        if "chart-wide" in classes:
            inherited = "wide"
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.stack.append((tag, inherited))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        for index in range(len(self.stack)-1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, text):
        if self.stack and self.stack[-1][1]:
            for kind, key in TOKEN.findall(text):
                if kind == "chart":
                    self.sizes[key] = self.stack[-1][1]


def automatic_size(spec):
    kind = spec["type"]
    if kind == "flow":
        return "wide"
    if kind in {"bar", "dot", "range", "composition"} and len(spec["items"]) <= 5:
        return "compact"
    if kind == "line" and (len(spec["labels"]) > 6 or len(spec["series"]) > 2):
        return "wide"
    if kind == "matrix" and len(spec["column_labels"]) > 4:
        return "wide"
    return "standard"


class TableContainers(HTMLParser):
    """Add scrolling containers to author-written tables during assembly."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts, self.stack, self.tables = [], [], []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "table":
            wrap = not any("table-scroll" in item[1] for item in self.stack)
            self.tables.append(wrap)
            if wrap:
                self.parts.append('<div class="table-scroll" tabindex="0" role="region" aria-label="数据表">')
        self.parts.append(self.get_starttag_text())
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.stack.append((tag, (attr.get("class") or "").split()))

    def handle_endtag(self, tag):
        self.parts.append(f'</{tag}>')
        if tag == "table" and self.tables and self.tables.pop():
            self.parts.append('</div>')
        for index in range(len(self.stack)-1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f'&{name};')

    def handle_charref(self, name):
        self.parts.append(f'&#{name};')

    def handle_comment(self, data):
        self.parts.append(f'<!--{data}-->')

    def handle_decl(self, decl):
        self.parts.append(f'<!{decl}>')


def decimal(value):
    result = Decimal(str(value))
    if not result.is_finite() or abs(result) > Decimal("1e100"):
        raise ValueError("finite numeric value within 1e100 required")
    return result


def expression(formula, lookup):
    """Evaluate arithmetic with Decimal; names resolve through the metric cache."""
    if not isinstance(formula, str) or len(formula) > 2000:
        raise ValueError("formula must be text of at most 2000 characters")
    tree = ast.parse(formula, mode="eval")
    if len(list(ast.walk(tree))) > 128:
        raise ValueError("formula too large")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Name):
            return lookup(node.id)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return decimal(ast.get_source_segment(formula, node))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
        raise ValueError("formula supports metric IDs, numbers, + - * / and parentheses")

    with localcontext() as ctx:
        ctx.prec = 40
        return decimal(visit(tree))


class Publisher:
    def __init__(self, manifest):
        self.data = manifest
        self.metrics = manifest.get("metrics", {})
        self.sources = manifest.get("sources", {})
        self.values, self.active, self.cited = {}, set(), []
        self.chart_sizes = {}
        self.category_colors = {}

    def value(self, key):
        if key in self.values:
            return self.values[key]
        if key in self.active:
            raise ValueError(f"formula cycle at {key}")
        if key not in self.metrics:
            raise ValueError(f"unknown metric: {key}")
        self.active.add(key)
        try:
            item = self.metrics[key]
            if isinstance(item, dict):
                value = expression(item["formula"], self.value) if "formula" in item else decimal(item["value"])
            else:
                value = decimal(item)
            self.values[key] = value
            return value
        finally:
            self.active.remove(key)

    def metric(self, key, digits=2):
        if type(digits) is not int or not 0 <= digits <= 8:
            raise ValueError("metric digits must be an integer from 0 to 8")
        with localcontext() as context:
            context.prec = 150
            value = self.value(key).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
            if value == 0:
                value = abs(value)
            return format(value, f",.{digits}f")

    def cite(self, keys):
        links = []
        for key in keys:
            if key not in self.sources:
                raise ValueError(f"unknown source: {key}")
            if key not in self.cited:
                self.cited.append(key)
        for key in sorted(set(keys), key=self.cited.index):
            number = self.cited.index(key) + 1
            url = self.sources[key].get("url")
            if url and (urlsplit(url).scheme not in {"http", "https"} or not urlsplit(url).netloc):
                raise ValueError(f"source {key}: HTTP(S) URL required")
            href = url or f"#source-{key}"
            external = ' target="_blank" rel="noopener noreferrer"' if url else ""
            links.append(f'<a role="doc-noteref" href="{escape(href, quote=True)}"{external}>{number}</a>')
        return '<sup class="citation">[' + ", ".join(links) + ']</sup>' if links else ""

    def resolve_chart(self, obj):
        if isinstance(obj, dict):
            return {key: self.resolve_chart(value) for key, value in obj.items()}
        if isinstance(obj, list):
            return [self.resolve_chart(value) for value in obj]
        if isinstance(obj, str) and re.fullmatch(r"@[A-Za-z_][A-Za-z0-9_]*", obj):
            return float(self.value(obj[1:]))
        return obj

    def chart(self, key):
        item = self.data.get("charts", {})[key]
        spec = self.resolve_chart(item["spec"])
        spec["show_header"] = False
        kind = spec["type"]
        is_flow = kind == "flow"
        if kind in {'bar','dot','range','composition'}:
            values = [i['high'] if kind=='range' else i['value'] for i in spec['items']]
            mode = 'category' if kind=='composition' else render_chart.color_mode(spec,values)
            if mode == 'category':
                palette_name = spec.get('palette','editorial')
                colors = render_chart.palette(spec)
                registry = self.category_colors.setdefault(palette_name,{})
                for category in spec['items']:
                    if 'color' in category or 'group' in category:
                        registry[category['label']] = render_chart.item_color(spec,category,0)
                    else:
                        registry.setdefault(category['label'],colors[len(registry)%len(colors)])
                        category['color'] = registry[category['label']]
        size = item.get("size", "auto")
        if size == "auto":
            size = self.chart_sizes.get(key) or automatic_size(spec)
        if size not in SIZES:
            raise ValueError(f"charts.{key}.size: auto, compact, standard or wide required")
        width, minimum = SIZES[size]
        spec["width"] = width
        if is_flow:
            graphic = render_chart.render_flow_html(spec)
        elif kind in {"bar", "dot", "range"}:
            graphic = render_chart.render_bar_html(spec)
        elif kind == "composition":
            graphic = render_chart.render_composition_html(spec)
        elif kind == "matrix":
            graphic = render_chart.render_matrix_html(spec)
        else:
            graphic = render_chart.render(spec)
        caption = escape(spec["scope"])
        if item.get("note"):
            caption += "。" + escape(item["note"])
        citation = self.cite(item.get("sources", []))
        if citation:
            caption += '<div class="chart-sources">资料来源' + citation + '</div>'
        unit = '' if is_flow else '<span class="chart-unit">单位：' + escape(spec['unit']) + '</span>'
        container = {"flow":"flow-diagram", "bar":"bar-diagram", "dot":"bar-diagram", "range":"bar-diagram", "composition":"composition-diagram", "matrix":"matrix-diagram"}.get(kind,"chart-scroll")
        focus = ' tabindex="0" role="region"' if container == "chart-scroll" else ''
        return (f'<figure class="chart-card chart-{size} chart-{kind}" id="figure-{escape(key, quote=True)}" '
                f'style="--chart-width:{width}px;--chart-min-width:{minimum}px">'
                f'<div class="chart-heading"><h3>{escape(spec["title"])}</h3>{unit}</div><div class="{container}"{focus} '
                f'aria-label="{escape(spec["title"], quote=True)}">{graphic}</div>'
                f'<figcaption>{caption}</figcaption></figure>')

    def table(self, key):
        item = self.data["tables"][key]
        columns = item["columns"]
        def plain(cell):
            return str(cell.get("text", "")) if isinstance(cell, dict) else str(cell)
        def numeric(cell):
            return isinstance(cell, dict) and "metric" in cell or bool(re.fullmatch(r'[+-]?[\d,]+(?:\.\d+)?%?', plain(cell)))
        kinds = []
        for index in range(len(columns)):
            cells = [row[index] for row in item["rows"] if len(row) == len(columns)]
            present = [c for c in cells if plain(c) not in {"—", "-", "", "N/A"} or isinstance(c, dict) and "metric" in c]
            if index == 0:
                kinds.append("entity")
            elif present and all(numeric(c) for c in present):
                kinds.append("number")
            elif present and all(re.fullmatch(r'[A-Za-z0-9_.:/-]{1,18}', plain(c)) for c in present):
                kinds.append("compact-cell")
            else:
                kinds.append("text-cell")
        minimum = sum({"entity":110,"number":88,"compact-cell":110,"text-cell":145}[kind] for kind in kinds)
        parts = [f'<div class="table-scroll" tabindex="0" role="region" aria-label="{escape(item["title"], quote=True)}"><table style="min-width:{minimum}px">',
                 f'<caption>{escape(item["title"])}</caption><thead><tr>',
                 ''.join(f'<th scope="col" class="{kinds[i]}">{escape(c)}</th>' for i,c in enumerate(columns)), '</tr></thead><tbody>']
        for row in item["rows"]:
            if len(row) != len(columns):
                raise ValueError(f"tables.{key}: each row needs {len(columns)} cells")
            parts.append('<tr>')
            for index, cell in enumerate(row):
                is_numeric = isinstance(cell, dict) and "metric" in cell
                if is_numeric:
                    value = self.metric(cell["metric"], cell.get("digits", 2)) + escape(cell.get("suffix", ""))
                elif isinstance(cell, dict):
                    value = escape(str(cell["text"]))
                else:
                    value = escape(str(cell))
                if isinstance(cell, dict):
                    value += self.cite(cell.get("sources", []))
                tag = 'th' if index == 0 else 'td'
                scope = ' scope="row"' if index == 0 else ''
                parts.append(f'<{tag}{scope} class="{kinds[index]}">{value}</{tag}>')
            parts.append('</tr>')
        parts.append('</tbody></table></div>')
        if item.get("note") or item.get("sources"):
            parts.append('<p class="note">' + escape(item.get("note") or "来源：") + self.cite(item.get("sources", [])) + '</p>')
        return ''.join(parts)

    def expand(self, body):
        def replace(match):
            kind, value = match.groups()
            if kind == "cite":
                return self.cite([key.strip() for key in value.split(",")])
            if kind == "metric":
                key, _, digits = value.partition(":")
                return self.metric(key, int(digits) if digits else 2)
            return self.chart(value) if kind == "chart" else self.table(value)
        result = TOKEN.sub(replace, body)
        if "{{" in result or "}}" in result:
            raise ValueError("unrecognized publication placeholder")
        return result

    def build(self, body):
        layouts = LayoutSizes()
        layouts.feed(body)
        layouts.close()
        self.chart_sizes = layouts.sizes
        body = self.expand(body)
        reading = ReadingFlow(body)
        reading.feed(body)
        reading.close()
        body = reading.render()
        containers = TableContainers()
        containers.feed(body)
        containers.close()
        body = ''.join(containers.parts)
        sources = []
        for key in self.cited:
            item = self.sources[key]
            text = '<span class="source-title">' + escape(str(item.get('title', ''))) + '</span>'
            text += '<span class="source-meta">' + '；'.join(escape(str(item[field])) for field in ("publisher", "date", "locator", "file") if item.get(field))
            if item.get("url"):
                text += f'；<a href="{escape(item["url"], quote=True)}" target="_blank" rel="noopener noreferrer">原文</a>'
            text += '</span>'
            sources.append(f'<li id="source-{escape(key, quote=True)}" role="doc-biblioentry">{text}</li>')
        css = (Path(__file__).resolve().parents[1] / "assets" / "report-base.css").read_text(encoding="utf-8")
        bibliography = ('\n<section class="sources" aria-label="资料来源"><h2>资料来源</h2><ol>' + ''.join(sources) + '</ol></section>') if sources else ''
        return ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                '<meta name="generator" content="sector-research-studio-publisher">'
                f'<title>{escape(self.data["title"])}</title><style>{css}</style></head>\n'
                f'<body><main class="report"><header><p class="report-label">行业研究</p><h1>{escape(self.data["title"])}</h1>'
                f'<p class="meta">研究截止日：{escape(self.data["date"])} · {escape(self.data["scope"])}</p></header>\n'
                + body + bibliography + '</main></body></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.resolve() in {args.manifest.resolve(), args.body.resolve()}:
            raise ValueError("output must not overwrite an input file")
        publisher = Publisher(json.loads(args.manifest.read_text(encoding="utf-8-sig")))
        html = publisher.build(args.body.read_text(encoding="utf-8-sig"))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html, encoding="utf-8")
        print(json.dumps({"html": str(args.output)}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError, SyntaxError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

