#!/usr/bin/env python3
"""Locate existing atomic skills. Read-only; never installs or executes them."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

SKILL_DIR = Path(__file__).resolve().parents[1]
TASKS = ('capacity', 'competition', 'procurement', 'priority', 'operating', 'update', 'delivery', 'visualization', 'positioning', 'roadmap')


def roots(explicit):
    candidates = [Path(x).expanduser() for x in explicit]
    env = os.environ.get('MEDICAL_ATOMIC_SKILLS_DIR')
    if env:
        candidates.append(Path(env).expanduser())
    candidates.append(SKILL_DIR / 'references/atomic-skills')
    candidates.extend([SKILL_DIR.parent, Path.home() / '.codex/skills', Path.home() / '.agents/skills'])
    # The user-provided atomic library may be adjacent to the project checkout.
    for parent in list(SKILL_DIR.parents)[:5]:
        candidates.append(parent / 'skills 原子能力/子skills拆分-20261104/skills')
        candidates.append(parent / '子skills拆分-20261104/skills')
    result = []
    for root in candidates:
        for candidate in (root, root / 'skills'):
            candidate = candidate.resolve()
            if candidate.is_dir() and candidate not in result:
                result.append(candidate)
    return result


def resolve(manifest, search_roots, task=None):
    result = []
    for item in manifest['skills']:
        if task and task not in item['tasks']:
            continue
        found = []
        invalid = []
        for root in search_roots:
            entry = root / item['slug'] / 'SKILL.md'
            if not entry.is_file():
                continue
            raw = entry.read_bytes()
            content = raw.decode('utf-8')
            match = re.search(r'^name:\s*[\"\']?([a-z0-9-]+)[\"\']?\s*$', content, re.M)
            if not match or match.group(1) != item['slug']:
                invalid.append(str(entry))
                continue
            digest = hashlib.sha256(raw).hexdigest()
            found.append({'entry': str(entry), 'sha256': digest,
                          'version_match': digest == item['entry_sha256']})
        row = {'id': item['id'], 'slug': item['slug'], 'tasks': item['tasks'],
               'status': 'available_local' if found else 'missing_local', 'matches': found}
        if found:
            row['selected_entry'] = found[0]['entry']
            row['needs_version_review'] = not found[0]['version_match']
        if invalid:
            row['invalid_entries'] = invalid
        result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', action='append', default=[], help='Atomic skills directory or package root; repeatable')
    parser.add_argument('--task', choices=TASKS)
    parser.add_argument('--require-all', action='store_true', help='Exit 1 if any selected local dependency is missing')
    args = parser.parse_args()
    manifest = json.loads((SKILL_DIR / 'references/subskills.json').read_text())
    search_roots = roots(args.root)
    results = resolve(manifest, search_roots, args.task)
    output = {'task': args.task or 'all', 'searched_roots': [str(p) for p in search_roots],
              'note': 'Local files only. Read the selected SKILL.md before use; MCP/network status is not assessed.',
              'skills': results, 'available': sum(x['status'] == 'available_local' for x in results),
              'missing': sum(x['status'] == 'missing_local' for x in results)}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 1 if args.require_all and output['missing'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
