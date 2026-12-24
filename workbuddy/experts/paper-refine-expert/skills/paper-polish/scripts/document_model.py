"""Positioned source text. Word is edited through its own XML, never Markdown."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

from lxml import etree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
XML = '{http://www.w3.org/XML/1998/namespace}'
NS = {'w': W[1:-1]}
SCHEMA = 2


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def word_root(path):
    with zipfile.ZipFile(path) as z:
        return ET.fromstring(z.read('word/document.xml'), ET.XMLParser(resolve_entities=False))


def word_paragraphs(root):
    return root.findall('.//' + W + 'body/' + './/' + W + 'p')


def visible_text(p):
    # Objects remain in the XML; their own text is read for context but never patched.
    parts = []
    for node in p.iter():
        if node.tag == W + 't':
            parts.append(node.text or '')
        elif node.tag == W + 'tab':
            parts.append('\t')
        elif node.tag in (W + 'br', W + 'cr'):
            parts.append('\n')
    return ''.join(parts)


def eligible(p):
    # Conservative scope: only ordinary direct runs with rPr and t children.
    # Tables, fields, links, revisions, drawings, notes and math are read-only.
    if any(a.tag in (W + 'tbl', W + 'txbxContent', W + 'sdt', W + 'ins', W + 'del')
           for a in p.iterancestors()):
        return False
    for child in p:
        if child.tag == W + 'pPr':
            continue
        if child.tag != W + 'r':
            return False
        if any(n.tag not in (W + 'rPr', W + 't') for n in child):
            return False
    return bool(p.findall('./' + W + 'r/' + W + 't'))


def style_id(p):
    node = p.find('./' + W + 'pPr/' + W + 'pStyle')
    return node.get(W + 'val', '') if node is not None else ''


def classify(text, style, in_table, section):
    if in_table:
        return 'table'
    if re.match(r'^(references|bibliography|参考文献)\s*$', text.strip(), re.I):
        return 'heading'
    if re.search(r'heading|title|标题', style, re.I):
        return 'heading'
    if section == 'references':
        return 'reference'
    if re.match(r'^(?:Figure|Fig\.|Table|图|表)\s*\d+', text.strip(), re.I):
        return 'caption'
    return 'body'


def extract_word(path):
    records = []
    section = ''
    for i, p in enumerate(word_paragraphs(word_root(path))):
        text, style = visible_text(p), style_id(p)
        in_table = any(a.tag == W + 'tbl' for a in p.iterancestors())
        if re.match(r'^(references|bibliography|参考文献)\s*$', text.strip(), re.I):
            section = 'references'
        elif re.search(r'heading|标题', style, re.I):
            section = text.strip()
        records.append({'id': f'p{i:06d}', 'index': i, 'text': text,
                        'style': style, 'section': section,
                        'role': classify(text, style, in_table, section),
                        'editable': eligible(p) and section != 'references'})
    return records


def extract(path):
    path = Path(path).resolve()
    suffix = path.suffix.lower()
    if suffix == '.docx':
        records = extract_word(path)
        mode = 'word-copy'
    elif suffix in ('.txt', '.md'):
        text = path.read_text(encoding='utf-8-sig')
        blocks = [(None, b) for b in re.split(r'\n\s*\n', text) if b.strip()]
        records = []
        section = ''
        for i, (page, text) in enumerate(blocks):
            text = text.strip()
            heading = re.match(r'^#{1,6}\s+([^\n]+)$', text)
            title = heading[1] if heading else text
            if re.match(r'^(references|bibliography|参考文献)\s*$', title, re.I):
                section = 'references'
            elif heading:
                section = title
            table = any(re.match(r'^\s*\|.*\|\s*$', line) for line in text.splitlines())
            role = classify(title, 'Heading' if heading else '', table, section)
            records.append({'id': f'p{i:06d}', 'index': i, 'text': text, 'page': page,
                            'role': role, 'section': section, 'style': '',
                            'editable': role not in ('reference', 'table', 'heading')})
        mode = 'rebuild'
    else:
        raise ValueError('不支持此输入格式；仅支持 docx、txt、md。PDF 不作为论文原稿输入。')
    if not any(r['text'].strip() for r in records):
        raise ValueError('未提取到正文。')
    return {'schema': SCHEMA, 'source': str(path), 'source_sha256': digest(path),
            'mode': mode, 'paragraphs': records}


def body_records(model):
    return [p for p in model['paragraphs'] if p['role'] == 'body' and p['text'].strip()]


def check_model(model):
    if model.get('schema') != SCHEMA:
        raise ValueError('结构化稿件版本不匹配，请重新 ingest。')
    ids = [p['id'] for p in model['paragraphs']]
    if len(ids) != len(set(ids)):
        raise ValueError('段落 ID 重复。')


def markup_leaks(before, after):
    patterns = [r'^\s*#{1,6}\s', r'\+-{3,}\+', r'\\--',
                r'\$\$?[^\n$]+\$\$?', r'\\(?:lambda|frac|begin|end)\b']
    return [pattern for pattern in patterns
            if re.search(pattern, after, re.M) and not re.search(pattern, before, re.M)]
