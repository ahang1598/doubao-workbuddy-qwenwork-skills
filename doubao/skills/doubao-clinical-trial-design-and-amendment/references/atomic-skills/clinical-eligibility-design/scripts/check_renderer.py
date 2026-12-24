#!/usr/bin/env python3
"""Check generated HTML and response fences without repairing or executing them."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

VOID = set('area base br col embed hr img input link meta param source track wbr'.split())
OPTIONAL = set('p li dt dd thead tbody tfoot tr td th option optgroup'.split())
BLOCK = set('address article aside blockquote div dl fieldset footer form h1 h2 h3 h4 h5 h6 header hr menu nav ol p pre section table ul'.split())
CONTROL = re.compile(r'<\s*/?\s*(?:[｜|]{1,2}\s*(?:DSML\s*[｜|]{1,2}\s*)?(?:parameter|invoke|calls)\b|\|(?:im_end|im_start|eot_id|endoftext)\|)', re.I)
OPEN = '```html type="renderer"'


class Structure(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errors, self.scripts = [], [], []
        self.html_seen = self.html_closed = self.title_seen = self.visible = False
        self.title_text, self.visible_text = [], []
        self.current_script = None

    def error(self, code, detail):
        self.errors.append({'code': code, 'detail': detail, 'line': self.getpos()[0]})

    def implied(self, tag):
        # Accept common HTML5 optional end tags; SVG and ordinary containers
        # still need matching closes. Never rewrite the submitted source.
        group = {'li': {'li'}, 'dt': {'dt', 'dd'}, 'dd': {'dt', 'dd'},
                 'tr': {'tr', 'td', 'th'}, 'td': {'td', 'th'}, 'th': {'td', 'th'},
                 'option': {'option'}, 'optgroup': {'option', 'optgroup'},
                 'thead': {'thead', 'tbody', 'tfoot', 'tr', 'td', 'th'},
                 'tbody': {'thead', 'tbody', 'tfoot', 'tr', 'td', 'th'},
                 'tfoot': {'thead', 'tbody', 'tfoot', 'tr', 'td', 'th'}}.get(tag, set())
        while self.stack and self.stack[-1] in group:
            self.stack.pop()
        if tag in BLOCK and self.stack and self.stack[-1] == 'p':
            self.stack.pop()

    def handle_starttag(self, tag, attrs):
        self.implied(tag)
        if tag == 'html':
            if self.html_seen:
                self.error('duplicate_html', 'Multiple HTML roots in one block')
            self.html_seen = True
        if tag == 'title':
            self.title_seen = True
        if tag in {'path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line', 'img', 'canvas'}:
            self.visible = True
        if tag == 'script':
            a = dict(attrs)
            self.current_script = {'type': a.get('type', ''), 'src': a.get('src'), 'text': ''}
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        # SVG shapes/defs commonly use XML self-closing syntax. In HTML,
        # <div/> and <script/> do NOT close those elements.
        svg = tag == 'svg' or ('svg' in self.stack and ('foreignobject' not in self.stack or self.stack[::-1].index('svg') < self.stack[::-1].index('foreignobject')))
        if tag in VOID:
            self.handle_starttag(tag, attrs)
        elif svg:
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)
        else:
            self.error('html_self_closing', 'Non-void HTML element cannot self-close: ' + tag)
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in VOID:
            self.error('void_end_tag', 'Void HTML element has an end tag: ' + tag)
            return
        while self.stack and self.stack[-1] != tag and self.stack[-1] in OPTIONAL:
            self.stack.pop()
        if not self.stack or self.stack[-1] != tag:
            self.error('unmatched_close', 'Unexpected closing tag: ' + tag)
            return
        self.stack.pop()
        if tag == 'html':
            self.html_closed = True
        if tag == 'script' and self.current_script is not None:
            self.scripts.append(self.current_script)
            self.current_script = None

    def handle_data(self, data):
        if self.current_script is not None:
            self.current_script['text'] += data
        if 'title' in self.stack:
            self.title_text.append(data)
        if not any(tag in self.stack for tag in ('head', 'title', 'script', 'style')):
            self.visible_text.append(data)
            if data.strip() and not data.lstrip().startswith('<'):
                self.visible = True
            if re.search(r'<(?:!--|/?[A-Za-z][\w:-]*(?:\s|$))[^>]*$', data):
                self.error('unfinished_markup', 'Unfinished tag/comment in source')

    def finish(self):
        self.close()
        remaining = [tag for tag in self.stack if tag not in OPTIONAL]
        if remaining:
            self.error('unclosed_tags', 'Unclosed elements: ' + ', '.join(remaining))


def check_html(source, require_root=True, require_title=True, renderer=False, check_js=True):
    parser = Structure()
    parser.feed(source)
    parser.finish()
    errors, warnings = list(parser.errors), []
    def fail(code, detail):
        errors.append({'code': code, 'detail': detail})
    if CONTROL.search(source):
        fail('protocol_marker', 'Internal tool/role control marker leaked into HTML')
    if require_root and not (parser.html_seen and parser.html_closed):
        fail('html_root', 'The first document/block needs an explicit complete HTML root')
    if require_title and not (parser.title_seen and ''.join(parser.title_text).strip()):
        fail('document_title', 'Missing nonempty document title')
    if not parser.visible:
        fail('empty_visual', 'Only metadata/title or empty containers; no visible content')
    if renderer and (re.search(r'<!doctype\b|</?(?:head|body)\b', source, re.I) or re.search(r'</?TEXT\b', source)):
        fail('renderer_host_format', 'Renderer host disallows doctype/head/body/TEXT wrappers')
    js_checked = 0
    for script in parser.scripts:
        kind = script['type'].lower()
        if script['src']:
            warnings.append('External script availability and behavior were not checked')
            continue
        if kind in ('application/json', 'application/ld+json', 'importmap'):
            try:
                json.loads(script['text'])
            except ValueError:
                fail('script_json', 'Invalid JSON script content')
            continue
        if kind not in ('', 'module', 'text/javascript', 'application/javascript'):
            continue
        node = shutil.which('node') if check_js else None
        if not node:
            fail('javascript_unverified', 'JavaScript syntax needs an existing Node runtime; use static HTML if unavailable')
            continue
        args = [node, '--input-type=module', '--check'] if kind == 'module' else [node, '-e',
            "let s='';process.stdin.setEncoding('utf8');process.stdin.on('data',v=>s+=v);process.stdin.on('end',()=>{try{new(require('node:vm').Script)(s);}catch{process.exitCode=1;}});"]
        try:
            result = subprocess.run(args, input=script['text'], capture_output=True, text=True, timeout=30)
            if result.returncode:
                fail('javascript_syntax', 'Inline JavaScript did not parse; no script was executed')
            else:
                js_checked += 1
        except (OSError, subprocess.TimeoutExpired):
            fail('javascript_unverified', 'JavaScript parser unavailable or timed out')
    return {'errors': errors, 'warnings': warnings, 'javascript_syntax_checked': js_checked,
            'visible_text': ''.join(parser.visible_text)}


def validate_text(text, mode='auto', required_texts=()):
    """Validate raw HTML or a complete final chat response. Never silently repair."""
    errors, warnings, blocks = [], [], []
    if mode == 'auto':
        mode = 'chat' if '```' in text else 'html'
    if not text.strip():
        errors.append({'code': 'empty_source', 'detail': 'Source is empty'})
    if mode == 'html':
        blocks = [text]
    else:
        opened = None
        for line in text.splitlines(keepends=True):
            clean = line.rstrip('\r\n')
            if opened is None and clean == OPEN:
                opened = []
            elif opened is not None and re.fullmatch(r'```[ \t]*', clean):
                blocks.append(''.join(opened))
                opened = None
            elif opened is not None:
                opened.append(line)
            elif re.match(r'^\s*```html\b', clean, re.I):
                errors.append({'code': 'renderer_fence_format', 'detail': 'HTML renderer opening fence is not the host format'})
        if opened is not None:
            errors.append({'code': 'unclosed_renderer_fence', 'detail': 'Renderer code fence has no closing line'})
            blocks.append(''.join(opened))
        if mode == 'renderer' and not blocks:
            errors.append({'code': 'missing_renderer', 'detail': 'No HTML renderer block found'})
    total_js = 0
    visible = []
    for index, source in enumerate(blocks):
        result = check_html(source, require_root=index == 0, require_title=index == 0,
                            renderer=mode != 'html')
        errors.extend(dict(e, block=index + 1) for e in result['errors'])
        warnings.extend(result['warnings'])
        total_js += result['javascript_syntax_checked']
        visible.append(result['visible_text'])
    # The full response is checked too: a protocol marker after a fence is still a leak.
    if blocks and CONTROL.search(text) and not any(e['code'] == 'protocol_marker' for e in errors):
        errors.append({'code': 'protocol_marker', 'detail': 'Internal control marker leaked outside the renderer block'})
    for value in required_texts:
        if value not in ''.join(visible):
            errors.append({'code': 'required_text_missing', 'detail': 'Missing requested visible label: ' + value})
    return {'valid': not errors, 'errors': errors, 'warnings': warnings, 'renderer_count': len(blocks),
            'javascript_syntax_checked': total_js, 'bytes': len(text.encode('utf-8')),
            'source_sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
            'limitations': 'Checks source structure, fences and available inline JS syntax only; does not prove visual rendering, interaction, domain correctness or unchanged transport.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--format', choices=['auto', 'html', 'chat', 'renderer'], default='auto')
    parser.add_argument('--require-text', action='append', default=[])
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        parser.error('Check a single response/document smaller than 2 MiB')
    result = validate_text(raw.decode('utf-8'), args.format, args.require_text)
    if args.report:
        if args.report.resolve() == args.source.resolve():
            parser.error('Report must not overwrite source')
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result['valid'] else 1

if __name__ == '__main__':
    sys.exit(main())
