#!/usr/bin/env python3
"""Offline PDF source-page handoff. Byte checks do not certify clinical meaning."""
import argparse
import hashlib
import json
import posixpath
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def run(args):
    return subprocess.run(args, check=True, capture_output=True, timeout=120)


def pages(spec, total):
    selected = set()
    for part in spec.split(','):
        if not re.fullmatch(r'[1-9][0-9]*(?:-[1-9][0-9]*)?', part):
            raise ValueError('Use positive physical pages, for example 2,4-5')
        bounds = [int(x) for x in part.split('-')]
        start, end = bounds[0], bounds[-1]
        if not 1 <= start <= end <= total or end-start >= 25:
            raise ValueError('Page range outside source or exceeds limit')
        selected.update(range(start, end+1))
    if not 1 <= len(selected) <= 25:
        raise ValueError('Select 1 to 25 pages per collection')
    return sorted(selected)


def collect(args):
    source = Path(args.source).resolve(strict=True)
    if source.suffix.lower() != '.pdf' or not 72 <= args.dpi <= 300:
        raise ValueError('Requires PDF and DPI between 72 and 300')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', args.source_id):
        raise ValueError('source-id must be a short safe identifier')
    digest = sha(source)
    info = run(['pdfinfo', str(source)]).stdout.decode(errors='replace')
    total = int(re.search(r'^Pages:\s+(\d+)', info, re.M)[1])
    selected = pages(args.pages, total)
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    assets = []
    for page in selected:
        aid = f'{args.source_id}-p{page:04d}'
        dest = out / aid
        run(['pdftoppm', '-f', str(page), '-l', str(page), '-singlefile',
             '-r', str(args.dpi), '-png', str(source), str(dest)])
        image = dest.with_suffix('.png')
        with image.open('rb') as stream:
            if stream.read(8) != b'\x89PNG\r\n\x1a\n':
                raise ValueError('Renderer did not produce PNG')
        assets.append({'assetId': aid, 'sourceId': args.source_id,
                       'physicalPage': page, 'path': image.name,
                       'sha256': sha(image), 'bytes': image.stat().st_size,
                       'representation': 'source_page_render',
                       'visualReviewStatus': 'not_checked'})
    if sha(source) != digest:
        raise ValueError('Source changed during collection; outputs are unverified')
    manifest = {'schemaVersion': 1, 'source': {'sourceId': args.source_id,
                'path': str(source), 'sha256': digest, 'pages': total},
                'assets': assets, 'semanticSupportVerified': False}
    (out/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    return {'manifest': str(out/'manifest.json'), 'pagesCollected': len(assets),
            'visualReviewRequired': True}


def referenced_docx_images(path):
    with zipfile.ZipFile(path) as z:
        if sum(f.file_size for f in z.infolist()) > 256*1024*1024:
            raise ValueError('DOCX exceeds 256 MiB expanded limit')
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('Ambiguous DOCX duplicate members')
        rels = ET.fromstring(z.read('word/_rels/document.xml.rels'))
        image_type = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'
        targets = {r.attrib['Id']: posixpath.normpath('word/'+r.attrib['Target'])
                   for r in rels if r.attrib.get('Type') == image_type
                   and r.attrib.get('TargetMode') != 'External'}
        root = ET.fromstring(z.read('word/document.xml'))
        blip = '{http://schemas.openxmlformats.org/drawingml/2006/main}blip'
        embed = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed'
        images = []
        for node in root.iter(blip):
            target = targets.get(node.attrib.get(embed))
            if target and target.startswith('word/media/'):
                images.append({'member': target, 'sha256': hashlib.sha256(z.read(target)).hexdigest()})
        return images


def verify(args):
    mp = Path(args.manifest).resolve(strict=True)
    data = json.loads(mp.read_text())
    source = Path(data['source']['path'])
    if not source.is_absolute():
        source = mp.parent/source
    if sha(source) != data['source']['sha256']:
        raise ValueError('Source SHA mismatch')
    assets = data['assets']
    if not assets or len({a['assetId'] for a in assets}) != len(assets):
        raise ValueError('Empty or ambiguous assets')
    for asset in assets:
        path = mp.parent/asset['path']
        if sha(path) != asset['sha256'] or path.stat().st_size != asset['bytes']:
            raise ValueError('Asset bytes/SHA mismatch: '+asset['assetId'])
    result = {'sourceAndAssetsBytesVerified': True, 'assetsVerified': len(assets),
              'semanticSupportVerified': False, 'visualLayoutVerified': False}
    if args.document:
        if Path(args.document).suffix.lower() != '.docx':
            raise ValueError('Automatic document byte check supports DOCX only')
        selected = [a for a in assets if not args.asset_id or a['assetId'] in args.asset_id]
        if not selected or (args.asset_id and set(args.asset_id) != {a['assetId'] for a in selected}):
            raise ValueError('Unknown asset-id')
        images = referenced_docx_images(args.document)
        missing = [a['assetId'] for a in selected if a['sha256'] not in {i['sha256'] for i in images}]
        if missing:
            raise ValueError('No exact referenced image bytes in DOCX body: '+','.join(missing))
        result.update({'docxBodyReferencedAssetIds': [a['assetId'] for a in selected],
                       'documentSha256': sha(Path(args.document)),
                       'captionAndMeaningVerified': False})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('collect')
    for option in ['source', 'source-id', 'pages', 'out-dir']:
        c.add_argument('--'+option, required=True)
    c.add_argument('--dpi', type=int, default=144)
    v = sub.add_parser('verify')
    v.add_argument('--manifest', required=True)
    v.add_argument('--document')
    v.add_argument('--asset-id', action='append')
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args) if args.command == 'collect' else verify(args), ensure_ascii=False))
    except (ValueError, OSError, subprocess.SubprocessError, KeyError, TypeError,
            zipfile.BadZipFile, ET.ParseError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
