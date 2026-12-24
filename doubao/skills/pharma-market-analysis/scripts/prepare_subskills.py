#!/usr/bin/env python3
"""Restore original child files from readable folders and shared large datasets."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil

ROOT = Path(__file__).resolve().parents[1]


def checked_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or not path.parts:
        raise ValueError('Invalid dependency path')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', required=True, help='Writable directory for independent child skills')
    args = parser.parse_args()
    destination = Path(args.destination).expanduser().resolve()
    manifest = json.loads((ROOT / 'references/bundled-dependencies.json').read_text())
    plan = []
    for item in manifest['files']:
        path = checked_path(item['path'])
        if path.parts[:2] != ('references', 'atomic-skills'):
            raise ValueError('Invalid child file path')
        source_path = checked_path(item.get('sourcePath', 'references/atomic-files/' + item['sha256']))
        if source_path.parts[:2] not in [('references', 'atomic-skills'), ('references', 'shared-data'), ('references', 'atomic-files')]:
            raise ValueError('Invalid dependency storage path')
        source = ROOT.joinpath(*source_path.parts)
        if not source.resolve().is_relative_to(ROOT):
            raise ValueError('Dependency source escapes through a symlink')
        relative = Path(*path.parts[2:])
        target = destination / relative
        raw = source.read_bytes()
        if len(raw) != item['bytes'] or hashlib.sha256(raw).hexdigest() != item['sha256']:
            raise ValueError('Dependency file hash mismatch: ' + str(relative))
        if not target.resolve().is_relative_to(destination):
            raise ValueError('Destination escapes through a symlink')
        if target.exists() and (not target.is_file() or target.is_symlink() or target.read_bytes() != raw):
            raise ValueError('Destination contains a different file; nothing overwritten: ' + str(relative))
        plan.append((source, target))
    for source, target in plan:
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(json.dumps({'status': 'ready', 'root': str(destination), 'skills': manifest['skillCount'],
                      'verifiedFiles': len(plan), 'networkCalls': 0}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
