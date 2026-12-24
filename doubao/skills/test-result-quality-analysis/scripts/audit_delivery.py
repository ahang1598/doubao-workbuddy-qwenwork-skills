#!/usr/bin/env python3
"""Read-only manifest audit. Does not execute files or validate business semantics."""
import argparse
import ast
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

FORMATS = {'text', 'json', 'jsonl', 'csv', 'python', 'zip', 'binary'}


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError('non-finite JSON value')

    return json.loads(text, object_pairs_hook=pairs, parse_constant=reject_constant)


def safe_path(root, name):
    if not isinstance(name, str) or not name or '\\' in name:
        raise ValueError('invalid relative path')
    rel = Path(name)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('path outside root')
    result = (root / rel).resolve()
    if not result.is_relative_to(root):
        raise ValueError('path outside root')
    return result


def inspect_file(path, fmt):
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError('file exceeds 64 MiB audit limit; use streaming validator')
    raw = path.read_bytes()
    if not raw:
        raise ValueError('empty file')
    result = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    if fmt in {'text', 'json', 'jsonl', 'csv', 'python'}:
        text = raw.decode('utf-8-sig')
        if not text.strip():
            raise ValueError('blank text')
        if fmt == 'json':
            strict_json(text)
        elif fmt == 'jsonl':
            lines = text.splitlines()
            if any(not line.strip() for line in lines):
                raise ValueError('blank JSONL line')
            for line in lines:
                strict_json(line)
            result['records'] = len(lines)
        elif fmt == 'csv':
            rows = list(csv.reader(io.StringIO(text, newline=''), strict=True))
            header = rows[0]
            if not header or any(not h.strip() for h in header) or len(set(header)) != len(header):
                raise ValueError('invalid CSV header')
            if any(len(row) != len(header) for row in rows[1:]):
                raise ValueError('CSV column count mismatch')
            result['records'] = len(rows) - 1
        elif fmt == 'python':
            ast.parse(text, filename='artifact.py')
    elif fmt == 'zip':
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            if not archive.infolist():
                raise ValueError('empty ZIP')
            if sum(i.file_size for i in archive.infolist()) > 128 * 1024 * 1024:
                raise ValueError('ZIP expansion exceeds 128 MiB audit limit')
            for item in archive.infolist():
                safe_path(Path('/audit-root'), item.filename)
                if (item.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError('ZIP symlink')
            if archive.testzip() is not None:
                raise ValueError('ZIP CRC mismatch')
    return result


def audit(root, manifest):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('root is not a directory')
    files = manifest.get('files') if isinstance(manifest, dict) else None
    if not isinstance(files, list) or not files:
        raise ValueError('nonempty files list required')
    results, seen = [], set()
    for item in files:
        name = item.get('path') if isinstance(item, dict) else None
        fmt = item.get('format') if isinstance(item, dict) else None
        row = {'path': name, 'format': fmt}
        try:
            if not isinstance(fmt, str) or fmt not in FORMATS:
                raise ValueError('unsupported format')
            path = safe_path(root, name)
            if path in seen:
                raise ValueError('duplicate manifest path')
            seen.add(path)
            if not path.is_file():
                raise ValueError('file missing')
            row.update(inspect_file(path, fmt))
            row['status'] = 'PASS'
        except (OSError, ValueError, SyntaxError, csv.Error, zipfile.BadZipFile, RuntimeError) as exc:
            # Do not echo parser errors: they can contain artifact contents/secrets.
            row.update(status='FAIL', error_type=type(exc).__name__)
        results.append(row)
    return {'scope': 'manifest_presence_and_basic_parse_only',
            'business_semantics_checked': False,
            'passed': all(row['status'] == 'PASS' for row in results),
            'files': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--manifest', required=True)
    args = parser.parse_args()
    try:
        manifest = strict_json(Path(args.manifest).read_text(encoding='utf-8-sig'))
        result = audit(args.root, manifest)
    except (OSError, ValueError) as exc:
        print(json.dumps({'passed': False, 'error_type': type(exc).__name__}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
