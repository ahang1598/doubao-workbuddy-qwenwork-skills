#!/usr/bin/env python3
"""Three independent static previews and exact existing-style lookup. Python standard library only."""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'assets/style-previews/catalog.json'
SCHEMA = 'code-video-style-options/2'
CARD_WIDTH, CARD_HEIGHT = 640, 500


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_catalog():
    raw = CATALOG.read_bytes()
    data = json.loads(raw)
    if data.get('imageSize') != [CARD_WIDTH, CARD_HEIGHT]:
        raise ValueError('Unsupported preview dimensions in catalog')
    metadata = json.loads((ROOT / 'assets/templates/style-features.json').read_text(encoding='utf-8'))['styles']
    rows = data['styles']
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate preview style ID')
    expected = {sid for sid, row in metadata.items() if row.get('kind') != 'presentation'}
    if {row['id'] for row in rows} != expected:
        raise ValueError('Preview catalog must cover every existing visual style exactly once')
    for row in rows:
        m = metadata.get(row['id'])
        if not m or m.get('kind') == 'presentation':
            raise ValueError('Preview must map to an existing visual style: ' + row['id'])
        image = (ROOT / row['image']).resolve()
        if not image.is_relative_to((ROOT / 'assets/style-previews').resolve()) or not image.is_file():
            raise ValueError('Invalid preview image: ' + row['id'])
        with image.open('rb') as fh:
            head = fh.read(24)
        if (len(head) != 24 or head[:8] != b'\x89PNG\r\n\x1a\n'
                or head[12:16] != b'IHDR'
                or struct.unpack('!2I', head[16:24]) != (CARD_WIDTH, CARD_HEIGHT)):
            raise ValueError('Preview must be a 640 x 500 PNG: ' + row['id'])
        if row['strategy'] != m['source'] + '#' + m['heading']:
            raise ValueError('Preview strategy mapping is stale: ' + row['id'])
    return rows, digest(raw)


def export_group(styles, out, catalog_hash):
    """Copy three compressed originals unchanged; never decode, stitch or re-encode."""
    if len(styles) != 3 or len({r['id'] for r in styles}) != 3:
        raise ValueError('Select three distinct visual styles')
    out = out.resolve()
    if out.is_relative_to((ROOT / 'assets').resolve()):
        raise ValueError('Write the group to a new directory outside the skill assets')
    if out.exists():
        raise ValueError('Output exists; use a new directory for the next A/B/C group')
    out.mkdir(parents=True)
    choices = []
    for letter, style in zip('ABC', styles):
        source = ROOT / style['image']
        name = f"{letter}-{style['id']}.png"
        target = out / name
        shutil.copyfile(source, target)
        sha = digest(source.read_bytes())
        if digest(target.read_bytes()) != sha:
            raise ValueError('Preview copy failed: ' + style['id'])
        choices.append({'choice': letter, 'styleId': style['id'], 'name': style['name'],
                        'file': name, 'previewSha256': sha})
    payload = {'schema': SCHEMA, 'catalogSha256': catalog_hash, 'options': choices}
    sidecar = out / 'choices.json'
    sidecar.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return {**payload, 'choices': str(sidecar),
            'images': [str(out / r['file']) for r in choices],
            'display': 'Embed the three PNGs separately, each beside its A/B/C letter and style name. Never combine them. Ask the user to choose A/B/C or request another group. Do not choose on their behalf.'}


def pick(file, choice, styles, catalog_hash):
    value = json.loads(file.read_text(encoding='utf-8'))
    if value.get('schema') != SCHEMA or value.get('catalogSha256') != catalog_hash:
        raise ValueError('The displayed group/catalog has changed; present a fresh group')
    options = value.get('options', [])
    if len(options) != 3 or {r.get('choice') for r in options} != set('ABC') or len({r.get('styleId') for r in options}) != 3:
        raise ValueError('Invalid A/B/C mapping')
    row = next(r for r in options if r['choice'] == choice)
    style = next((r for r in styles if r['id'] == row['styleId']), None)
    if not style or digest((ROOT/style['image']).read_bytes()) != row.get('previewSha256'):
        raise ValueError('Selected preview is missing or changed')
    expected_file = f"{choice}-{style['id']}.png"
    if row.get('file') != expected_file:
        raise ValueError('Selected preview filename does not match the A/B/C mapping')
    image = file.resolve().parent / expected_file
    if not image.is_file() or digest(image.read_bytes()) != row['previewSha256']:
        raise ValueError('Displayed preview is missing or changed')
    return {'choice': choice, **style, 'readStrategy': ['python3', 'scripts/studio.py', 'read', style['strategy']], 'application': 'Bind the existing style ID. Carry visualRules and reference palette into the existing design fields and actual drawing code; user-specified colors take precedence. Use the film subject. No example object, story or motion is selected by this image.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list', help='List styles with actual static previews; no automatic style selection')
    p = commands.add_parser('show', help='Export exactly three requested styles as separate unchanged PNGs')
    p.add_argument('--styles', nargs=3, required=True, metavar='ID')
    p.add_argument('--out', type=Path, required=True)
    p = commands.add_parser('pick', help='Resolve the user letter against the exact displayed group')
    p.add_argument('--choices', type=Path, required=True)
    p.add_argument('--choice', choices=list('ABCabc'), required=True)
    args = parser.parse_args()
    try:
        styles, sha = load_catalog()
        by_id = {s['id']: s for s in styles}
        if args.command == 'list':
            result = {'styles': [{k: r[k] for k in ('id','name','family','image','visualRules')} for r in styles]}
        elif args.command == 'show':
            unknown = set(args.styles) - by_id.keys()
            if unknown:
                raise ValueError('No matching bundled preview: ' + ', '.join(sorted(unknown)))
            result = export_group([by_id[k] for k in args.styles], args.out, sha)
        else:
            result = pick(args.choices, args.choice.upper(), styles, sha)
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
