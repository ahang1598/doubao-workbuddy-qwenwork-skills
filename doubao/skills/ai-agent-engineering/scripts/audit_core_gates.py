#!/usr/bin/env python3
"""Validate declarative core delivery gates without running the delivered project."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REQUIRED = {'requirement', 'implementation_path', 'entrypoint', 'negative_assertion', 'status'}
ALLOWED = {'PASS', 'PARTIAL', 'FAIL', 'NOT_PROVEN', 'NOT_RUN'}


def load_json(path: Path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('non-finite JSON')))


def safe_relative(root: Path, name: str) -> Path:
    candidate = Path(name)
    if not name or candidate.is_absolute() or '..' in candidate.parts:
        raise ValueError('unsafe relative path')
    out = (root / candidate).resolve()
    if not out.is_relative_to(root):
        raise ValueError('path escapes root')
    return out


def audit(root: Path, manifest: dict):
    gates = manifest.get('gates') if isinstance(manifest, dict) else None
    if not isinstance(gates, list) or not gates:
        raise ValueError('nonempty gates list required')
    rows=[]; seen=set()
    for item in gates:
        row={'requirement': item.get('requirement') if isinstance(item,dict) else None}
        try:
            if not isinstance(item, dict) or set(item) - REQUIRED:
                raise ValueError('invalid gate fields')
            if not REQUIRED <= set(item):
                raise ValueError('missing gate field')
            requirement=item['requirement']
            if not isinstance(requirement,str) or not requirement or requirement in seen:
                raise ValueError('invalid or duplicate requirement')
            seen.add(requirement)
            if not isinstance(item['status'],str) or item['status'] not in ALLOWED:
                raise ValueError('invalid status')
            for field in ['implementation_path','entrypoint','negative_assertion']:
                value=item[field]
                if not isinstance(value,str) or not value.strip():
                    raise ValueError('missing evidence field')
            impl=safe_relative(root,item['implementation_path'])
            if not impl.is_file():
                raise ValueError('implementation file missing')
            # PASS asserts an actual completed gate, not merely a path name.
            if item['status']=='PASS' and not item['entrypoint'].strip():
                raise ValueError('PASS needs entrypoint')
            row.update(status=item['status'], implementation_path=item['implementation_path'],
                       entrypoint=item['entrypoint'], negative_assertion=item['negative_assertion'],
                       sha256=hashlib.sha256(impl.read_bytes()).hexdigest())
        except (ValueError,OSError,TypeError) as exc:
            row.update(status='ERROR',error_type=type(exc).__name__)
        rows.append(row)
    passed=all(r['status'] not in {'ERROR'} for r in rows)
    core_pass=all(r['status']=='PASS' for r in rows)
    return {'scope':'manifest completeness and referenced-file existence only; does not run project',
            'manifest_valid':passed,'core_all_pass':core_pass,'gates':rows}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',required=True);ap.add_argument('--manifest',required=True)
    args=ap.parse_args()
    try:
        result=audit(Path(args.root).resolve(),load_json(Path(args.manifest)))
    except (OSError,ValueError) as exc:
        print(json.dumps({'manifest_valid':False,'error_type':type(exc).__name__}));return 2
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result['manifest_valid'] else 1
if __name__=='__main__':
    sys.exit(main())
