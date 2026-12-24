#!/usr/bin/env python3
"""Publish or audit external scene materials; runtime audit never re-signs them."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

PACK_ID = 'doubao-video-scene-materials'
SOURCE_ID = 'effects-lab-v2-approved'
MANIFEST_NAME = 'material-pack.json'
PROFILE_NAME = 'source-profile.json'
REFERENCES = {
    'mojing-v2': {'title': '墨境 · 已认可水墨原稿', 'sourceFiles': ('ink.js', 'ink-fluid.js'),
                  'recipe': 'recipes/mojing-v2.json', 'musicFile': 'music/mojing-v2.wav'},
    'qiju-v1': {'title': '庭院住宅 · 已认可原稿', 'sourceFiles': ('home.js', 'home-scene.js', 'home-materials.js'),
                'recipe': 'recipes/qiju-v1.json', 'musicFile': 'music/qiju-v1.wav'},
}
IGNORED = {'.git', 'node_modules', '__pycache__', '.venv', '__MACOSX'}

class MaterialPackError(ValueError):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(f'{code}: {message}')

def require(condition, code, message):
    if not condition:
        raise MaterialPackError(code, message)

def safe_file(root, relative):
    require(isinstance(relative, str) and relative and '\\' not in relative
            and not PurePosixPath(relative).is_absolute()
            and all(p not in ('', '.', '..') for p in relative.split('/'))
            and not any(ord(c) < 32 for c in relative), 'MATERIAL_PATH_INVALID', 'Use local relative material paths')
    root = Path(root).resolve()
    file = root / relative
    require(root in file.resolve().parents, 'MATERIAL_PATH_INVALID', 'Material path leaves its package')
    for part in [file, *file.parents]:
        if part == root:
            break
        require(not part.is_symlink(), 'MATERIAL_PATH_INVALID', 'Material resources cannot be symlinks')
    return file

def read_json(file, code):
    try:
        data = json.loads(Path(file).read_text(encoding='utf-8'))
    except (OSError, ValueError, UnicodeError) as error:
        raise MaterialPackError(code, f'Cannot read {Path(file).name}') from error
    require(isinstance(data, dict), code, f'{Path(file).name} must contain an object')
    return data

def sha_file(file):
    digest = hashlib.sha256()
    with Path(file).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()

def reference_files(reference):
    require(reference in REFERENCES, 'APPROVED_REFERENCE_UNKNOWN', 'Choose one supported reference')
    item = REFERENCES[reference]
    names = {PROFILE_NAME, item['recipe'], item['musicFile']}
    for folder in ('original', 'renderer'):
        names.update(f'{folder}/{name}' for name in item['sourceFiles'])
    return names

def source_hashes(root, profile, reference):
    require(type(profile.get('schemaVersion')) is int and profile['schemaVersion'] == 1
            and profile.get('sourceId') == SOURCE_ID, 'SOURCE_PROFILE_INVALID', 'The material source identity is invalid')
    result = {}
    for folder in ('original', 'renderer'):
        records = profile.get(folder)
        require(isinstance(records, dict), 'SOURCE_PROFILE_INVALID', f'Missing {folder} source digests')
        result[folder] = {}
        for name in REFERENCES[reference]['sourceFiles']:
            digest = records.get(name)
            require(isinstance(digest, str) and re.fullmatch(r'[a-f0-9]{64}', digest),
                    'SOURCE_PROFILE_INVALID', f'Missing digest for {folder}/{name}')
            file = safe_file(root, f'{folder}/{name}')
            require(file.is_file(), 'MATERIAL_RESOURCE_MISSING', f'Missing {folder}/{name}')
            require(sha_file(file) == digest, 'APPROVED_SOURCE_DIGEST_MISMATCH',
                    f'{folder}/{name} differs from the approved profile; restore it, do not re-sign')
            result[folder][name] = digest
    return result

def generate_material_manifest(root, version='20261112-v1', write=True):
    """Maintenance inventory generation; never changes source-profile.json."""
    root = Path(root).resolve()
    require(root.is_dir(), 'MATERIAL_PACK_MISSING', 'The material directory does not exist')
    require(isinstance(version, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', version),
            'MATERIAL_VERSION_INVALID', 'Use an independent material version identifier')
    profile_file = safe_file(root, PROFILE_NAME)
    profile = read_json(profile_file, 'SOURCE_PROFILE_INVALID')
    for reference in REFERENCES:
        source_hashes(root, profile, reference)
        for relative in reference_files(reference):
            file = safe_file(root, relative)
            require(file.is_file() and file.stat().st_size > 0, 'MATERIAL_RESOURCE_MISSING', f'Missing {relative}')
    files = {}
    for file in sorted(root.rglob('*')):
        relative = file.relative_to(root)
        if any(part in IGNORED for part in relative.parts) or file.name in (MANIFEST_NAME, '.DS_Store') or file.name.startswith('._') or file.suffix == '.pyc':
            continue
        require(not file.is_symlink(), 'MATERIAL_PATH_INVALID', f'Linked resource: {relative}')
        if not file.is_file():
            continue
        safe_file(root, relative.as_posix())
        files[relative.as_posix()] = {'sha256': sha_file(file), 'bytes': file.stat().st_size}
    manifest = {'schemaVersion': 1, 'packId': PACK_ID, 'version': version, 'sourceId': SOURCE_ID,
                'sourceProfileSha256': sha_file(profile_file),
                'references': {key: {**value, 'sourceFiles': list(value['sourceFiles'])} for key, value in REFERENCES.items()},
                'files': files}
    if write:
        safe_file(root, MANIFEST_NAME).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest

def audit_materials(root, reference):
    """Read only the selected reference; material and skill versions are independent."""
    require(root is not None, 'MATERIAL_PACK_REQUIRED', 'Pass --materials with the unpacked scene material directory')
    root = Path(root).resolve()
    require(root.is_dir(), 'MATERIAL_PACK_MISSING', 'The supplied material directory does not exist')
    manifest_file = safe_file(root, MANIFEST_NAME)
    require(manifest_file.is_file(), 'MATERIAL_PACK_MISSING', 'material-pack.json is missing; unpack the complete material ZIP')
    manifest = read_json(manifest_file, 'MATERIAL_MANIFEST_INVALID')
    require(type(manifest.get('schemaVersion')) is int and manifest['schemaVersion'] == 1
            and manifest.get('packId') == PACK_ID and manifest.get('sourceId') == SOURCE_ID
            and isinstance(manifest.get('files'), dict) and isinstance(manifest.get('references'), dict)
            and isinstance(manifest.get('version'), str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', manifest['version']),
            'MATERIAL_MANIFEST_INVALID', 'Unsupported material package contract or identity')
    required = reference_files(reference)
    actual_item = manifest['references'].get(reference)
    expected = REFERENCES[reference]
    # Unsafe authored paths stay a hard failure in the public continuation path.
    if isinstance(actual_item, dict):
        for key in ('recipe', 'musicFile'):
            if key in actual_item:
                safe_file(root, actual_item[key])
        if isinstance(actual_item.get('sourceFiles'), list):
            for name in actual_item['sourceFiles']:
                require(isinstance(name, str), 'MATERIAL_PATH_INVALID', 'Source filenames must be local strings')
                safe_file(root, 'original/' + name)
    require(isinstance(actual_item, dict) and actual_item.get('sourceFiles') == list(expected['sourceFiles'])
            and actual_item.get('recipe') == expected['recipe'] and actual_item.get('musicFile') == expected['musicFile'],
            'MATERIAL_REFERENCE_INVALID', 'Selected reference metadata does not match the supported source contract')
    checked = {}
    for relative in sorted(required):
        record = manifest['files'].get(relative)
        require(isinstance(record, dict) and type(record.get('bytes')) is int and record['bytes'] > 0
                and isinstance(record.get('sha256'), str) and re.fullmatch(r'[a-f0-9]{64}', record['sha256']),
                'MATERIAL_MANIFEST_INVALID', f'Invalid or omitted material digest: {relative}')
        file = safe_file(root, relative)
        require(file.is_file() and file.stat().st_size > 0, 'MATERIAL_RESOURCE_MISSING', f'Missing selected material: {relative}')
        digest = sha_file(file)
        require(file.stat().st_size == record['bytes'] and digest == record['sha256'],
                'MATERIAL_DIGEST_MISMATCH', f'Selected material changed: {relative}')
        checked[relative] = digest
    require(manifest.get('sourceProfileSha256') == checked[PROFILE_NAME], 'MATERIAL_PROFILE_MISMATCH', 'The manifest does not bind the current source profile')
    profile = read_json(root / PROFILE_NAME, 'SOURCE_PROFILE_INVALID')
    hashes = source_hashes(root, profile, reference)
    return {'status': 'selected-material-audit-passed', 'materialRoot': str(root),
            'materialPackId': manifest['packId'], 'materialPackVersion': manifest['version'],
            'materialManifestSha256': sha_file(manifest_file), 'sourceId': profile['sourceId'],
            'sourceProfileSha256': checked[PROFILE_NAME], 'sourceHashes': hashes,
            'checkedFiles': sorted(checked), 'checkedSha256': checked,
            'recipe': expected['recipe'], 'musicFile': expected['musicFile'], 'sourceFiles': expected['sourceFiles']}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    make = sub.add_parser('manifest', help='Maintenance: generate inventory without changing approved source hashes')
    make.add_argument('root', type=Path); make.add_argument('--version', default='20261112-v1')
    check = sub.add_parser('check', help='Read-only audit of one reference')
    check.add_argument('root', type=Path); check.add_argument('--reference', choices=tuple(REFERENCES), required=True)
    args = parser.parse_args(argv)
    try:
        value = generate_material_manifest(args.root, args.version) if args.command == 'manifest' else audit_materials(args.root, args.reference)
        result = {'status': 'material-manifest-written', 'packId': value['packId'], 'version': value['version'], 'files': len(value['files'])} if args.command == 'manifest' else value
        print(json.dumps(result, ensure_ascii=False, indent=2)); return 0
    except (MaterialPackError, OSError, UnicodeError) as error:
        print(str(error), file=sys.stderr); return 1

if __name__ == '__main__':
    raise SystemExit(main())
