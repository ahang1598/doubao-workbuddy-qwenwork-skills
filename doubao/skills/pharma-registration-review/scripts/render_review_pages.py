#!/usr/bin/env python3
"""Render selected PDF pages and optional crops; never claim pixels were viewed."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def pages_arg(value):
    pages = set()
    for part in value.split(','):
        if not re.fullmatch(r'[1-9]\d*(?:-[1-9]\d*)?', part):
            raise argparse.ArgumentTypeError('pages must be positive page numbers/ranges, e.g. 1,3-4')
        bounds = list(map(int, part.split('-')))
        start, end = bounds[0], bounds[-1]
        if end < start or end - start > 199:
            raise argparse.ArgumentTypeError('invalid/oversized page range')
        pages.update(range(start, end + 1))
    if len(pages) > 200:
        raise argparse.ArgumentTypeError('select at most 200 pages per call')
    return sorted(pages)


def region_arg(value):
    try:
        r = list(map(float, value.split(',')))
        if len(r) != 4 or not (0 <= r[0] < r[2] <= 1 and 0 <= r[1] < r[3] <= 1):
            raise ValueError()
        return r
    except ValueError:
        raise argparse.ArgumentTypeError('region must be normalized x0,y0,x1,y1 within [0,1]')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf', type=Path)
    p.add_argument('--source-id', required=True)
    p.add_argument('--pages', type=pages_arg, required=True)
    p.add_argument('--out-dir', type=Path, required=True)
    p.add_argument('--region', type=region_arg)
    p.add_argument('--dpi', type=int, default=180)
    a = p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}', a.source_id):
        p.error('source-id must be a safe stable identifier')
    if not 72 <= a.dpi <= 400:
        p.error('dpi must be 72..400')
    src = a.pdf.resolve(strict=True)
    if not shutil.which('pdftoppm') or not shutil.which('pdfinfo'):
        p.error('Poppler pdfinfo and pdftoppm are required; rendering is not a visual review')
    Image = None
    if a.region:
        from PIL import Image
    info = subprocess.run(['pdfinfo', str(src)], capture_output=True, text=True, check=True, timeout=30)
    count = re.search(r'^Pages:\s+(\d+)', info.stdout, re.M)
    if not count or a.pages[-1] > int(count.group(1)):
        p.error('requested page is outside the PDF')
    # Exclusive directory creation prevents accidental overwrite of earlier evidence.
    out = a.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    original_sha = digest(src)
    manifest = {'source_id': a.source_id, 'source_path': str(src), 'source_sha256': original_sha,
                'dpi': a.dpi, 'visuals': [], 'complete': False,
                'notice': 'Rendered only. Pixels must be read through an actual image-capable tool.'}
    def save():
        (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    save()
    try:
        for page in a.pages:
            ident = f'{a.source_id}-p{page:04d}'
            prefix = out / ident
            subprocess.run(['pdftoppm', '-f', str(page), '-l', str(page), '-singlefile',
                            '-r', str(a.dpi), '-png', str(src), str(prefix)],
                           check=True, capture_output=True, timeout=90)
            path = Path(str(prefix) + '.png')
            item = {'id': ident, 'source_id': a.source_id, 'source_sha256': original_sha,
                    'page': page, 'region': 'full_page', 'image_path': str(path), 'sha256': digest(path),
                    'view_status': 'not_viewed', 'method': '', 'observation': ''}
            manifest['visuals'].append(item)
            if a.region:
                crop_path = out / (ident + '-detail.png')
                with Image.open(path) as img:
                    box = tuple(round(x * (img.width if i % 2 == 0 else img.height))
                                for i, x in enumerate(a.region))
                    if box[2] <= box[0] or box[3] <= box[1]:
                        raise ValueError('region is smaller than one rendered pixel')
                    img.crop(box).save(crop_path)
                manifest['visuals'].append({**item, 'id': ident + '-detail', 'derived_from': ident,
                                            'region': a.region, 'image_path': str(crop_path),
                                            'sha256': digest(crop_path)})
            save()
        if digest(src) != original_sha:
            raise ValueError('source changed during rendering')
        manifest['complete'] = True
        save()
    except Exception as e:
        manifest['error'] = str(e)
        save()
        raise
    print(json.dumps({'manifest': str(out / 'manifest.json'), 'images': len(manifest['visuals']),
                      'view_status': 'not_viewed'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as e:
        print(json.dumps({'error': str(e), 'complete': False}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
