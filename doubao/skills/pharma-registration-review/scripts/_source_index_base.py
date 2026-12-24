#!/usr/bin/env python3
"""Build a full, local source index; never infer that unread content is absent."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key: ' + key)
        result[key] = value
    return result


def finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('Non-finite JSON number')
    return number


def reject_constant(value):
    raise ValueError('Invalid JSON constant: ' + value)


def json_rows(value, pointer=''):
    if isinstance(value, dict):
        yield {'pointer': pointer, 'type': 'object', 'state': 'empty' if not value else 'present', 'keys': list(value)}
        for key, item in value.items():
            escaped = key.replace('~', '~0').replace('/', '~1')
            yield from json_rows(item, pointer + '/' + escaped)
    elif isinstance(value, list):
        yield {'pointer': pointer, 'type': 'array', 'state': 'empty' if not value else 'present', 'length': len(value)}
        for index, item in enumerate(value):
            yield from json_rows(item, pointer + '/' + str(index))
    else:
        kind = 'null' if value is None else 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string'
        yield {'pointer': pointer, 'type': kind, 'state': 'null' if value is None else 'empty_string' if value == '' else 'present', 'value': value}


def command(args):
    result = subprocess.run(args, capture_output=True, timeout=60, check=False)
    if result.returncode:
        raise ValueError(Path(args[0]).name + ' failed: ' + result.stderr.decode('utf-8', errors='replace')[:300])
    return result.stdout


def inspect(path):
    record = {'source': str(path), 'status': 'unread', 'method': None}
    try:
        raw = path.read_bytes()
        record.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
        extension = path.suffix.lower()
        if extension == '.json':
            value = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object,
                               parse_float=finite_float, parse_constant=reject_constant)
            record.update(status='indexed', method='full-json-tree', rows=list(json_rows(value)))
            record['coverage'] = {'all_branches_traversed': True, 'silently_truncated': False}
        elif extension in {'.txt', '.md'}:
            content = raw.decode('utf-8-sig')
            record.update(status='indexed', method='full-utf8-text', content=content,
                          coverage={'lines': len(content.splitlines()), 'characters': len(content), 'silently_truncated': False})
        elif extension == '.pdf':
            extractor = shutil.which('pdftotext')
            if not extractor:
                raise ValueError('pdftotext unavailable; use an available document reader or OCR and record coverage')
            info_tool = shutil.which('pdfinfo')
            declared = None
            if info_tool:
                info = command([info_tool, str(path)]).decode('utf-8', errors='strict')
                match = re.search(r'^Pages:\s*(\d+)\s*$', info, re.M)
                declared = int(match.group(1)) if match else None
            text = command([extractor, '-layout', str(path), '-']).decode('utf-8', errors='strict')
            pages = text.split('\f')
            if pages and pages[-1] == '':
                pages.pop()
            page_records = [{'physical_page': n + 1, 'content': content,
                             'text_characters': len(content.strip()), 'no_extracted_text': not bool(content.strip())}
                            for n, content in enumerate(pages)]
            matched = declared is not None and declared == len(pages)
            record.update(status='indexed' if matched else 'partial', method='pdftotext-layout', pages=page_records,
                          coverage={'declared_pages': declared, 'extracted_pages': len(pages), 'page_count_matched': matched,
                                    'silently_truncated': False},
                          warnings=['Text extraction does not verify tables, formulas, graphics or signatures; visually inspect relevant original pages.'])
        else:
            raise ValueError('Unsupported format; use an appropriate reader and record the unverified scope')
    except (OSError, ValueError, RecursionError, subprocess.TimeoutExpired) as exc:
        record.update(status='read_failed', error=str(exc))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output and any(args.output.resolve() == path.resolve() for path in args.sources):
        parser.error('Output must not overwrite a source file')
    records = [inspect(path) for path in args.sources]
    result = {'scope': 'Local indexing only; no source absence, scientific correctness or regulatory conclusion is inferred.',
              'files': records}
    serialized = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + '\n', encoding='utf-8')
    else:
        print(serialized)
    return 0 if all(record['status'] == 'indexed' for record in records) else 1


if __name__ == '__main__':
    raise SystemExit(main())
