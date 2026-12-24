#!/usr/bin/env python3
"""Inspect a local DOCX and, optionally, a separately rendered same-version PDF."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_FILE = 50_000_000
MAX_XML = 10_000_000


def inspect_docx(path, required=(), page_limit=None, rendered_pdf=None):
    issues = []
    path = Path(path)
    if path.suffix.lower() != '.docx' or not path.is_file() or path.stat().st_size > MAX_FILE:
        raise ValueError('invalid docx file')
    if page_limit is not None and (type(page_limit) is not int or page_limit <= 0):
        raise ValueError('page_limit must be a positive integer')
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) > 10000 or len(names) != len(set(names)) or any(n not in names for n in ('word/document.xml', '[Content_Types].xml', '_rels/.rels')):
            raise ValueError('invalid docx structure')
        def xml_part(name):
            if archive.getinfo(name).file_size > MAX_XML:
                raise ValueError('oversized XML')
            xml = archive.read(name)
            if b'<!DOCTYPE' in xml or b'<!ENTITY' in xml:
                raise ValueError('XML declarations not permitted')
            return ET.fromstring(xml)
        types = xml_part('[Content_Types].xml')
        if not any(e.get('PartName') == '/word/document.xml' and e.get('ContentType') == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml' for e in types):
            raise ValueError('DOCX main content type missing')
        relationships = xml_part('_rels/.rels')
        if not any(e.get('Type') == 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' and e.get('Target') in ('word/document.xml', '/word/document.xml') and e.get('TargetMode') != 'External' for e in relationships):
            raise ValueError('DOCX main relationship missing')
        root = xml_part('word/document.xml')
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        if root.tag != '{' + ns['w'] + '}document':
            raise ValueError('not a WordprocessingML document')
        body = '\n'.join(''.join(p.itertext()) for p in root.findall('.//w:p', ns))
        if not body.strip():
            issues.append('empty_document')
        for i, phrase in enumerate(required):
            if phrase not in body:
                issues.append(f'required_text_missing:{i}')
    pages = None
    if rendered_pdf is not None:
        pdf = Path(rendered_pdf)
        if not pdf.is_file() or pdf.stat().st_size > MAX_FILE or pdf.read_bytes()[:5] != b'%PDF-':
            raise ValueError('invalid rendered PDF')
        try:
            from pypdf import PdfReader
        except ImportError:
            try:
                import pymupdf
            except ImportError:
                issues.append('pdf_reader_unavailable')
            else:
                try:
                    with pymupdf.open(str(pdf)) as reader:
                        if reader.is_encrypted:
                            raise ValueError('encrypted PDF not inspected')
                        pages = len(reader)
                except Exception as exc:
                    raise ValueError('PDF parsing failed') from exc
        else:
            try:
                reader = PdfReader(str(pdf))
                if reader.is_encrypted:
                    raise ValueError('encrypted PDF not inspected')
                pages = len(reader.pages)
            except Exception as exc:
                raise ValueError('PDF parsing failed') from exc
        if pages is not None and pages < 1:
            raise ValueError('empty rendered PDF')
    if page_limit is not None:
        if pages is None:
            issues.append('page_count_unverified')
        elif pages > page_limit:
            issues.append('page_limit_exceeded')
    return {'ok': not issues, 'issues': issues, 'docx_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'nonempty_text': bool(body.strip()), 'pdf_pages': pages,
            'page_limit': page_limit, 'layout_review': 'required',
            'render_pair': 'caller_must_verify_same_version' if rendered_pdf else 'no_rendered_pdf'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--docx', required=True)
    parser.add_argument('--require-text', action='append', default=[])
    parser.add_argument('--page-limit', type=int)
    parser.add_argument('--rendered-pdf')
    args = parser.parse_args()
    try:
        result = inspect_docx(args.docx, args.require_text, args.page_limit, args.rendered_pdf)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result['ok'] else 2
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError):
        print(json.dumps({'ok': False, 'error': 'invalid_or_inaccessible_document'}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
