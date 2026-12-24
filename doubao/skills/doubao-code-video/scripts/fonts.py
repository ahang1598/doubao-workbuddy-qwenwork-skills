#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fonts tools. Commands are explicit and execute only on request."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
# --- font_resources ---
import json as resource_json, unicodedata as resource_unicodedata
from pathlib import Path as resource_Path
resource_ROOT = resource_Path(__file__).resolve().parents[1]

RESOURCE_FILES = {'curatedPool': 'font-curated-pool.json', 'webManifest': 'web-font-manifest.json', 'catalogRecords': 'catalog-records.json', 'cdnManifest': 'font-cdn-manifest.json'}

from functools import lru_cache as resource_cache

@resource_cache(maxsize=16)
def resource_read_json(path, modified_ns, size):
    return resource_json.loads(path.read_text(encoding='utf-8'))

def resource_catalog(root=resource_ROOT, section=None):
    """Load only the font data used by the current operation."""
    if section is None:
        return {key:resource_catalog(root, key) for key in RESOURCE_FILES}
    path = (resource_Path(root) / 'assets/fonts' / RESOURCE_FILES[section]).resolve()
    stat = path.stat()
    return resource_read_json(path, stat.st_mtime_ns, stat.st_size)

def resource_load(root=resource_ROOT):
    return resource_catalog(root, 'curatedPool'), resource_catalog(root, 'webManifest'), resource_catalog(root, 'catalogRecords')['records']


def resource_normalize(value):
    return ''.join(resource_unicodedata.normalize('NFKC', str(value)).casefold().split())

def resource_identities(font, record=None):
    return [font['key'], font['display_name'], font.get('catalog_id', ''), *(font.get('aliases') or []), *font.get('platform_families', []), (record or {}).get('name', '')]

def resource_blocked(query, pool):
    return resource_normalize(query) in {resource_normalize(x) for x in pool['blocked_names']}

def resource_language_matches(group, language):
    lane = str(language).lower().replace('_', '-')
    if lane in ('zh', '中文', 'cn', 'zh-cn', 'zh-hans'):
        return group == 'zh-Hans'
    if lane in ('zh-hant', 'zh-tw', 'zh-hk', '繁体'):
        return group == 'zh-Hant'
    if lane in ('en', 'english', '英文'):
        return group == 'latin'
    if lane in ('ja', 'jp', '日文', '日语'):
        return group == 'ja'
    if lane in ('ko', 'kr', '韩文', '韩语'):
        return group == 'ko'
    return False

def resource_matching_faces(family, weight=None, style=None):
    if weight is not None and (type(weight) is not int or not 1 <= weight <= 1000):
        raise ValueError('weight must be an integer from 1 to 1000')
    if style is not None and style not in ('normal', 'italic', 'oblique'):
        raise ValueError('style must be normal/italic/oblique')
    out = []
    for f in family['faces']:
        if f.get('verified') is not True or (style is not None and f['style'] != style):
            continue
        axis = f.get('weight_range')
        if weight is not None and (not (f['weight'] == weight or (axis and axis['min'] <= weight <= axis['max']))):
            continue
        out.append(f)
    return out

def resource_bindings_for(font, pool, manifest, records):
    """Use explicit identities only; never fuzzy-match a similar family or synthesize URLs."""
    record = records.get(font.get('catalog_id'), {})
    tiers = [('platform_family', font.get('platform_families', [])), ('exact_alias', [*font.get('aliases', []), font['display_name']]), ('catalog_name', [record.get('name', '')])]
    found = []
    for family in manifest['families']:
        if resource_blocked(family['label'], pool) or resource_blocked(family['css_family'], pool):
            continue
        target = {resource_normalize(family[k]) for k in ('id', 'css_family', 'label')}
        basis = next((basis for (basis, names) in tiers if {resource_normalize(x) for x in names} - {''} & target), None)
        if not basis:
            continue
        variant_gap = 'VF' in record.get('name', '').upper() and (not any((f.get('weight_range') for f in family['faces'])))
        if variant_gap and basis != 'platform_family':
            continue
        found.append((family, basis))
    return found

def resource_resolve_family(query, root=resource_ROOT):
    (pool, manifest, rows) = resource_load(root)
    records = {r['id']: r for r in rows}
    if resource_blocked(query, pool):
        raise ValueError('Font is excluded by the supplied user preference: ' + query)
    q = resource_normalize(query)
    fonts = [f for f in pool['fonts'] if q in {resource_normalize(x) for x in resource_identities(f, records.get(f.get('catalog_id')))}]
    exact_key = [f for f in fonts if f['key'] == query]
    if exact_key:
        fonts = exact_key
    if fonts:
        matches = {a['id']: a for f in fonts for (a, basis) in resource_bindings_for(f, pool, manifest, records)}
    else:
        matches = {f['id']: f for f in manifest['families'] if q in {resource_normalize(f[k]) for k in ('id', 'label', 'css_family')}}
    if len(matches) != 1:
        raise ValueError('CDN family missing or ambiguous; use an exact manifest id. Candidates: ' + ', '.join(sorted(matches)))
    family = next(iter(matches.values()))
    if any((resource_blocked(x, pool) for x in (family['id'], family['label'], family['css_family']))):
        raise ValueError('Excluded font')
    related = [f for f in pool['fonts'] if any((a['id'] == family['id'] for (a, basis) in resource_bindings_for(f, pool, manifest, records)))]
    return (family, [records[f['catalog_id']] for f in related if f.get('catalog_id') in records])

def resource_choose_face(family, weight, style):
    matches = resource_matching_faces(family, weight, style)
    if not matches:
        raise ValueError(f"{family['id']} has no real {weight} {style} face; available: " + ', '.join((f"{f['weight']} {f['style']}" for f in family['faces'])))
    return next((f for f in matches if f['weight'] == weight), matches[0])

# --- select_fonts ---
import argparse as argparse
import json as json
from pathlib import Path as Path
import unicodedata as unicodedata
ROOT = Path(__file__).resolve().parents[1]
ROLES = ('hero', 'sub', 'body', 'meta')
BRUSH_MOODS = {'wild', 'cute', 'fresh'}

class FontBindingError(ValueError):

    def __init__(self, code, combination, detail):
        (self.code, self.combination) = (code, combination)
        super().__init__(f'{code}: {combination}: {detail}')

def combination_profile(root, pool, combination):
    combinations = pool.get('combinations')
    if not isinstance(combinations, dict) or combination not in combinations:
        raise FontBindingError('FONT_BINDING_MISSING', combination, 'pool.combinations requires an explicit mapping')
    profile = combinations[combination]
    if not isinstance(profile, dict) or not isinstance(profile.get('theme'), str) or profile.get('theme') not in pool['themes']:
        raise FontBindingError('FONT_PROFILE_INVALID', combination, 'invalid combination font mapping')
    lanes = profile.get('language_roles')
    if not isinstance(lanes, dict):
        raise FontBindingError('FONT_PROFILE_INVALID', combination, 'language_roles must be an object')
    for language in ('zh', 'en', 'ko', 'ja'):
        roles = lanes.get(language)
        if not isinstance(roles, dict):
            raise FontBindingError('FONT_ROLE_MISSING', combination, language)
        for role in ROLES:
            keys = roles.get(role)
            if not isinstance(keys, list) or not keys or any((not isinstance(key, str) for key in keys)):
                raise FontBindingError('FONT_ROLE_MISSING', combination, f'{combination}/{language}/{role}')
    return profile

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def resource_normalize(value):
    return ''.join(unicodedata.normalize('NFKC', str(value)).casefold().split())

def load_records(root=ROOT):
    return {r['id']: r for r in resource_catalog(root, 'catalogRecords')['records']}

def canonical(value, pool):
    aliases = {resource_normalize(k): resource_normalize(v) for (k, v) in pool['tag_aliases'].items()}
    return aliases.get(resource_normalize(value), resource_normalize(value))

def resource_status(record, cdn_ids, root):
    if any(((Path(root) / p).is_file() for p in record.get('local_paths', []))):
        return 'local_present'
    if record.get('id') in cdn_ids:
        return 'cdn_listed_not_rechecked'
    return 'not_resolved' if record else 'unresolved'

def editorial_recommend(root=ROOT, theme=None, role='hero', shape=None, tags=None, limit=10, available_only=False, combination=None, exclude=None, language='zh', platform_only=False):
    root = Path(root)
    pool = resource_catalog(root, 'curatedPool')
    records = load_records(root)
    if role not in ROLES or not isinstance(limit, int) or limit < 1:
        raise ValueError('Role must be hero/sub/body/meta and limit must be positive')
    language = pool['language_aliases'].get(language.casefold(), language.casefold())
    if language not in ('zh', 'en', 'ko', 'ja'):
        raise ValueError('No curated language lane: ' + language + '; select a compatible catalog face and lay out the actual text with its measured bounds')
    combo = combination_profile(root, pool, combination) if combination else None
    if combo and theme and (theme != combo['theme']):
        raise ValueError('Explicit theme conflicts with combination font profile')
    resolved = theme or (combo['theme'] if combo else None)
    if resolved and resolved not in pool['themes']:
        raise ValueError('Unknown theme: ' + resolved)
    if not resolved and (not shape) and (not tags):
        raise ValueError('Provide theme, combination or traits')
    fonts = {f['key']: f for f in pool['fonts']}
    if len(fonts) != len(pool['fonts']):
        raise ValueError('Duplicate font key')
    wanted = {canonical(t, pool) for t in ([shape] if shape else []) + (tags or [])}
    muyao_intent = 'cute' in wanted and bool(wanted & {'brush', 'soft-brush'})
    excluded = {resource_normalize(x) for x in (exclude or []) + pool['blocked_names']}
    cdn_ids = {x['catalog_id'] for x in resource_catalog(root, 'cdnManifest')['files'] if x.get('verified') is True}
    platform = {x['family']: x for x in pool['platform_fonts']}
    ordered = []
    if combo:
        for key in combo['language_roles'][language][role]:
            if key not in fonts:
                raise FontBindingError('FONT_REFERENCE_INVALID', combination, 'unknown font key: ' + key)
            font = fonts[key]
            if font.get('catalog_id') and font['catalog_id'] not in records:
                raise FontBindingError('FONT_REFERENCE_INVALID', combination, 'unknown catalog: ' + font['catalog_id'])
            if role not in font['roles'] or language not in font['recommendation_languages']:
                raise FontBindingError('FONT_ROLE_INVALID', combination, key + '/' + language + '/' + role)
        ordered.extend(((key, 'combination_ranked') for key in combo['language_roles'][language][role]))
    if resolved:
        ordered.extend(((key, 'theme_ranked') for key in pool['themes'][resolved]['language_roles'][language][role]))
    if wanted or resolved:
        ordered.extend(((key, 'trait_fallback') for key in fonts))
    ordered.sort(key=lambda item: item[0] == 'muyao')
    candidates = []
    seen = set()
    for (key, source) in ordered:
        if key in seen:
            continue
        seen.add(key)
        f = fonts[key]
        if f.get('recommendation_status') != 'editorial_candidate':
            continue
        if key == 'muyao' and (not muyao_intent):
            continue
        if role not in f['roles'] or language not in f['recommendation_languages']:
            continue
        if not wanted.issubset({canonical(t, pool) for t in [f['shape'], *f.get('tags', [])]}):
            continue
        record = records.get(f['catalog_id'], {})
        if f['catalog_id'] and (not record):
            raise ValueError('Unresolved catalog ID: ' + f['catalog_id'])
        registered = [platform[family] for family in f['platform_families']]
        identities = [key, f['display_name'], f['catalog_id'], record.get('name', ''), *f.get('aliases', []), *f['platform_families']]
        if excluded.intersection((resource_normalize(x) for x in identities)):
            continue
        status = resource_status(record, cdn_ids, root)
        if available_only and status not in ('local_present', 'cdn_listed_not_rechecked'):
            continue
        if platform_only and (not registered):
            continue
        license_name = str(record.get('license', '')).casefold()
        permissive = record.get('open_source') is True and any((x in license_name for x in ('ofl', 'apache', 'ubuntu font license', 'ufl')))
        candidates.append(dict(rank=len(candidates) + 1, selection_source=source, key=key, display_name=f['display_name'], catalog_id=f['catalog_id'], catalog_name=record.get('name'), catalog_resolution=f['catalog_resolution'], shape=f['shape'], tags=f.get('tags', []), roles=f['roles'], recommendation_languages=f['recommendation_languages'], language=record.get('language'), design_note=f['design_note'], resource_status=status, platform_status='listed_not_runtime_verified' if registered else 'not_listed', registered_faces=registered, license_status='catalog_permissive' if permissive else 'review_required', source_platform=record.get('source_platform'), source_url=record.get('source_url'), coverage_status='not_tested', face_status='not_tested'))
        if len(candidates) >= limit:
            break
    known_traits = {canonical(t, pool) for f in fonts.values() for t in [f['shape'], *f.get('tags', [])]} | BRUSH_MOODS
    unknown_traits = sorted(wanted - known_traits)
    pending = []
    moods = wanted & BRUSH_MOODS
    if moods and wanted & {'brush', 'soft-brush', 'brush-script', 'brush-kai'}:
        for f in fonts.values():
            traits = {canonical(t, pool) for t in [f['shape'], *f.get('tags', [])]}
            if 'brush' not in traits or role not in f['roles'] or language not in f['recommendation_languages']:
                continue
            if not (wanted - BRUSH_MOODS).issubset(traits):
                continue
            record = records.get(f['catalog_id'], {})
            identities = [f['key'], f['display_name'], f['catalog_id'], record.get('name', ''), *f.get('aliases', []), *f['platform_families']]
            if excluded.intersection((resource_normalize(x) for x in identities)):
                continue
            unreviewed = sorted(moods - set(f.get('reviewed_brush_moods', [])))
            if unreviewed:
                pending.append({'key': f['key'], 'traits': unreviewed})
    trait_diagnostics = dict(status='unknown_traits' if unknown_traits else 'matches' if candidates else 'no_matches', normalized_traits=sorted(wanted), unknown_traits=unknown_traits, unreviewed_brush_traits=pending, note='Unreviewed brush moods are metadata gaps, not positive matches or available resources. Never remove requested traits to fill a shortfall.')
    return dict(theme=resolved, theme_label=pool['themes'][resolved]['label'] if resolved else None, combination=combination, role=role, language=language, selection_policy={'muyao_cute_brush_intent': muyao_intent, 'deprioritized_fonts': ['muyao'], 'query_role': 'deterministic_query_and_diagnostics', 'visual_review_required': False, 'availability_scope': 'runtime', 'recommendations_are_exhaustive': False}, requested_traits={'shape': shape, 'tags': tags or []}, trait_diagnostics=trait_diagnostics, candidates=candidates, requested_count=limit, shortfall=max(0, limit - len(candidates)), selection_order=pool['selection_order'], note='Recommendation scope is not glyph coverage. Registered styles and resource metadata are not runtime approval. Preserve exact user/recipe constraints; never pad a shortfall with incompatible fonts.', next_step='Select with actual video text and requested traits. Resolve the real CDN face, load it in the chosen engine, and lay out actual text within its motion bounds.')
USES = {'title': 'hero', 'chapter': 'sub', 'subtitle': 'body', 'paragraph': 'body', 'lyric': 'hero', 'number': 'hero', 'label': 'meta', 'code': 'body'}

def recommend(root=ROOT, theme=None, role='hero', shape=None, tags=None, limit=3, combination=None, exclude=None, language='zh', source='cdn', weight=None, style=None, use=None):
    if type(limit) is not int or not 1 <= limit <= 30:
        raise ValueError('limit must be 1..30')
    if source not in ('cdn', 'any'):
        raise ValueError('source must be cdn or any')
    lane = {'zh-hans': 'zh', 'zh-cn': 'zh', 'zh-hant': 'zh', 'zh-tw': 'zh', 'zh-hk': 'zh', '繁体': 'zh'}.get(language.lower(), language)
    result = editorial_recommend(root, theme, role, shape, tags, 1000, False, combination, exclude, lane, False)
    pool = resource_catalog(root, 'curatedPool')
    manifest = resource_catalog(root, 'webManifest')
    records = load_records(root)
    fonts = {f['key']: f for f in pool['fonts']}
    selected = []
    gaps = []
    for row in result['candidates']:
        bound = resource_bindings_for(fonts[row['key']], pool, manifest, records)
        cdn = []
        for (family, basis) in bound:
            if {resource_normalize(x) for x in exclude or []}.intersection((resource_normalize(family[k]) for k in ('id', 'label', 'css_family'))):
                continue
            if not resource_language_matches(family['language_group'], language):
                continue
            faces = resource_matching_faces(family, weight, style)
            if not faces:
                continue
            distinct = {}
            for face in faces:
                ident = (face['url'], face['style'], json.dumps(face.get('weight_range') or face['weight'], sort_keys=True))
                if ident not in distinct or (weight is None and face['id'] == family.get('default_face_id')):
                    distinct[ident] = {'id': face['id'], 'weight': weight if weight is not None else face['weight'], 'weight_range': face.get('weight_range'), 'style': face['style']}
            cdn.append({'id': family['id'], 'css_family': family['css_family'], 'language_group': family['language_group'], 'identity_basis': basis, 'faces': list(distinct.values())})
        if not cdn:
            gaps.append({'key': row['key'], 'reason': 'no_compatible_manifest_face', 'note': 'Check CDN identity/region/weight/style; no silent constraint relaxation.'})
            if source == 'cdn':
                continue
        compact = {k: row[k] for k in ('key', 'display_name', 'shape', 'tags', 'design_note', 'selection_source', 'license_status')}
        compact.update(classification=fonts[row['key']].get('style_classification', {'status': 'editorial_metadata'}), cdn=cdn, resource_status='cdn_listed_not_rechecked' if cdn else 'not_in_compatible_cdn_manifest', coverage_status='not_checked')
        selected.append(compact)
    selected.sort(key=lambda f: not bool(f['cdn']))
    rows = selected[:limit]
    return {'role': role, 'use': use, 'language': language, 'theme': result['theme'], 'combination': combination, 'requested_traits': result['requested_traits'], 'requested_face': {'weight': weight, 'style': style}, 'source': source, 'selection_order': ['user_constraints', 'language_role_traits_AND', 'compatible_CDN_face', 'combination_then_theme_then_traits'], 'candidates': [{**row, 'rank': i + 1} for (i, row) in enumerate(rows)], 'shortfall': max(0, limit - len(rows)), 'matching_count': len(selected), 'resource_gaps': gaps if len(rows) < limit else [], 'trait_diagnostics': result['trait_diagnostics'], 'cdn_diagnostics': {'status': 'matches' if rows else 'no_compatible_CDN_faces', 'network_checked': False}, 'selection_policy': {'muyao_cute_brush_intent': result['selection_policy']['muyao_cute_brush_intent'], 'registered_unclassified_in_default': False, 'runtime_verified': False}, 'next_step': 'Use fonts.py resolve KEY --weight REAL_WEIGHT --style REAL_STYLE --text-file TEXT --out PROJECT/public/fonts/ID; load in the existing engine and lay out actual text using its measured dimensions and motion bounds. Do not infer CSS family from key.'}

def main():
    p = argparse.ArgumentParser(description='CDN-first video font selection using migrated editorial labels; no network or binaries during selection.')
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--theme')
    p.add_argument('--combination')
    p.add_argument('--role', choices=ROLES)
    p.add_argument('--use', choices=list(USES))
    p.add_argument('--language', default='zh')
    p.add_argument('--shape')
    p.add_argument('--tag', action='append', default=[])
    p.add_argument('--exclude', action='append', default=[])
    p.add_argument('--limit', type=int, default=3)
    p.add_argument('--source', choices=['cdn', 'any'], default='cdn')
    p.add_argument('--weight', type=int)
    p.add_argument('--style', choices=['normal', 'italic', 'oblique'])
    p.add_argument('--list-themes', action='store_true')
    p.add_argument('--list-tags', action='store_true')
    a = p.parse_args()
    try:
        pool = resource_catalog(a.root, 'curatedPool')
        if a.list_themes:
            result = {k: {'label': v['label'], 'keywords': v['keywords']} for (k, v) in pool['themes'].items()}
        elif a.list_tags:
            result = {'aliases': pool['tag_aliases'], 'tags': sorted({t for f in pool['fonts'] if f.get('recommendation_status') == 'editorial_candidate' for t in f.get('tags', [])})}
        else:
            role = a.role or USES.get(a.use)
            if not role:
                p.error('Use --role or --use')
            result = recommend(a.root, a.theme, role, a.shape, a.tag, a.limit, a.combination, a.exclude, a.language, a.source, a.weight, a.style, a.use)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, KeyError, OSError, TypeError) as e:
        p.exit(2, str(e) + '\n')

# --- resolve_font ---
import argparse as resolve_argparse, hashlib as resolve_hashlib, json as resolve_json, os as resolve_os, shutil as resolve_shutil, tempfile as resolve_tempfile, urllib.request as resolve_request
from pathlib import Path as resolve_Path
from urllib.parse import urlsplit as resolve_urlsplit
resolve_MAGIC = (b'\x00\x01\x00\x00', b'OTTO', b'wOFF', b'wOF2')

def resolve_verified_url(url, root=resource_ROOT):
    manifest = resource_catalog(root, 'webManifest')
    u = resolve_urlsplit(url)
    listed = {f['url'] for a in manifest['families'] for f in a['faces'] if f.get('verified') is True}
    if url not in listed or u.scheme != 'https' or u.hostname not in manifest['allowed_hosts']:
        raise ValueError('Use a full allowlisted manifest URL; never infer a CDN path')
    return url

def resolve_download(url):
    req = resolve_request.Request(url, headers={'User-Agent': 'CodeVideoStudio-Fonts/1', 'Accept': 'font/*,application/octet-stream'})
    with resolve_request.urlopen(req, timeout=30) as response:
        if resolve_urlsplit(response.geturl()).hostname != resolve_urlsplit(url).hostname:
            raise ValueError('CDN redirected to an unlisted host')
        data = response.read(64 * 1024 * 1024 + 1)
    if len(data) > 64 * 1024 * 1024 or data[:4] not in resolve_MAGIC:
        raise ValueError('CDN did not return a supported font file')
    return data


# Cmap/face checks read the acquired binary, not the CDN label or a cached claim.
def coverage_face(raw, weight=None, style='normal'):
    import io
    try:
        from fontTools.ttLib import TTFont
    except ImportError as exc:
        raise ValueError('Glyph validation requires fonttools and brotli: python3 -m pip install fonttools brotli') from exc
    with TTFont(io.BytesIO(raw)) as font:
        cmap = set((font.getBestCmap() or {}).keys())
        axes = {a.axisTag:(a.minValue,a.maxValue) for a in font['fvar'].axes} if 'fvar' in font else {}
        actual = font['OS/2'].usWeightClass if 'OS/2' in font else None
        if weight is not None:
            requested = [int(w) for w in str(weight).split()]
            lo,hi = axes.get('wght',(actual,actual))
            if not requested or lo is None or any(not lo <= w <= hi for w in requested):
                raise ValueError(f'Face weight mismatch: requested {weight}, binary supports {lo}–{hi}; acquire the actual face')
        italic = bool((font['OS/2'].fsSelection & 1) if 'OS/2' in font else False) or bool(font['post'].italicAngle if 'post' in font else 0)
        variable_slant = 'ital' in axes or 'slnt' in axes
        if not variable_slant and italic != (style in ('italic','oblique')):
            raise ValueError(f'Face style mismatch: requested {style}, binary is {"italic" if italic else "normal"}')
        return cmap

def coverage_text(cmap, text):
    import unicodedata
    needed = {ord(c) for c in text if not c.isspace() and unicodedata.category(c) not in ('Cc','Cf') and not 0xFE00 <= ord(c) <= 0xFE0F}
    missing = sorted(needed - cmap)
    if missing:
        chars = ''.join(chr(c) for c in missing[:24])
        raise ValueError(f'Missing glyphs {chars!r} ({", ".join(f"U+{c:04X}" for c in missing[:24])}); reacquire a full/subset face for this text. Candidate families: Noto Sans SC (zh), Noto Sans JP (ja), Noto Sans (latin); use select to confirm the requested character and weight.')
    return {'coverage_status':'verified','codepoints':len(needed)}

def coverage_cdn(data, raw_by_file, text, weights):
    for weight in str(weights).split(';'):
        cmap=set()
        matching=[f for f in data['faces'] if int(str(f['weight']).split()[0]) <= int(weight) <= int(str(f['weight']).split()[-1])]
        if not matching:
            raise ValueError('CDN omitted requested weight ' + weight)
        for f in matching:
            cmap |= coverage_face(raw_by_file(f['file']),weight,f.get('style','normal'))
        coverage_text(cmap,text)
    data['coverage_status']='verified'
    return data

def coverage_main():
    import argparse,json,sys
    from pathlib import Path
    p=argparse.ArgumentParser(description='Offline binary cmap and face validation')
    p.add_argument('--font',type=Path);p.add_argument('--text-file',type=Path)
    p.add_argument('--weight',default='400');p.add_argument('--style',default='normal')
    p.add_argument('--batch-stdin',action='store_true');a=p.parse_args()
    errors=[]
    if a.batch_stdin:
        rows=json.load(sys.stdin)
    else:
        if not a.font or not a.text_file:p.error('--font and --text-file are required')
        rows=[dict(file=str(a.font),text=a.text_file.read_text(),weight=a.weight,style=a.style,field='font')]
    for r in rows:
        try: coverage_text(coverage_face(Path(r['file']).read_bytes(),r.get('weight'),r.get('style','normal')),r['text'])
        except Exception as e: errors.append(dict(field=r.get('field','font'),message=str(e)))
    print(json.dumps(dict(ok=not errors,errors=errors),ensure_ascii=False));return 2 if errors else 0

def resolve_resolve(query, weight, style='normal', text=None, out=None, public_prefix=None, root=resource_ROOT):
    (family, records) = resource_resolve_family(query, root)
    face = resource_choose_face(family, weight, style)
    url = resolve_verified_url(face['url'], root)
    axis = face.get('weight_range')
    declared_weight = f"{axis['min']} {axis['max']}" if axis else str(weight)
    result = {'key_or_query': query, 'family_id': family['id'], 'family': family['css_family'], 'face_id': face['id'], 'weight': weight, 'style': style, 'declared_weight': declared_weight, 'source': 'CDN', 'source_url': url, 'resource_status': 'cdn_listed_not_rechecked', 'coverage_status': 'not_checked', 'runtime_status': 'not_checked', 'license_records': records, 'license_status': 'review_metadata_for_this_variant_and_use', 'fontSpec': {'family': family['css_family'], 'src': url, 'weight': declared_weight, 'style': style}, 'usage': {'fontFamily': family['css_family'], 'fontWeight': weight, 'fontStyle': style, 'fontSynthesis': 'none'}}
    if out is None:
        return result
    if not text or not text.strip():
        raise ValueError('Downloading a face requires actual text (--text-file) for glyph validation')
    out = resolve_Path(out)
    cache = out / 'font.json'
    cached = None
    if cache.exists():
        cached = resolve_json.loads(cache.read_text(encoding='utf-8'))
        if cached.get('source_url') != url or cached.get('family_id') != family['id']:
            raise ValueError('Output contains a different font; choose another directory')
    raw = None
    file = None
    if cached and isinstance(cached.get('file'), str):
        file = out / cached['file']
        if file.parent.resolve() != out.resolve():
            raise ValueError('Invalid cached font path')
        if file.is_file():
            candidate = file.read_bytes()
            if resolve_hashlib.sha256(candidate).hexdigest() == cached.get('sha256'):
                raw = candidate
    hit = raw is not None
    if raw is None:
        raw = resolve_download(url)
    if raw[:4] not in resolve_MAGIC:
        raise ValueError('Invalid font signature')
    local_manifest = resource_catalog(root, 'cdnManifest')
    for item in local_manifest['files']:
        if item['cdn_url'] == url and (len(raw) != item['size_bytes'] or resolve_hashlib.md5(raw).hexdigest() != item['md5']):
            raise ValueError('CDN file differs from the pinned size/MD5; review the updated resource')
    verified = coverage_text(coverage_face(raw, weight, style), text)
    ext = {b'OTTO': '.otf', b'wOFF': '.woff', b'wOF2': '.woff2', b'\x00\x01\x00\x00': '.ttf'}[raw[:4]]
    sha = resolve_hashlib.sha256(raw).hexdigest()
    filename = sha[:20] + ext
    parent = out.parent
    parent.mkdir(parents=True, exist_ok=True)
    temp = resolve_Path(resolve_tempfile.mkdtemp(prefix='.font-', dir=parent))
    try:
        target = temp / filename
        target.write_bytes(raw)
        prefix = public_prefix if public_prefix is not None else 'fonts/' + family['id']
        if resolve_Path(prefix).is_absolute() or '..' in resolve_Path(prefix).parts:
            raise ValueError('public prefix must be public-relative')
        result.update(file=filename, sha256=sha, cache_hit=hit, text=''.join(sorted(set(text or ''))), resource_status='downloaded', fontSpec={'family': family['css_family'], 'file': str(resolve_Path(prefix) / filename), 'weight': declared_weight, 'style': style})
        result.update(verified)
        result['runtime_status'] = 'not_checked'
        result['note'] = 'Use this actual face/weight/style in the existing engine; shape actual text and size its layout and motion bounds. For a text-subset source, acquire a suitable file when its characters change.'
        (temp / 'font.json').write_text(resolve_json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        if out.exists():
            resolve_os.replace(target, out / filename)
            resolve_os.replace(temp / 'font.json', out / 'font.json')
        else:
            resolve_os.replace(temp, out)
        return result
    finally:
        if temp.exists():
            resolve_shutil.rmtree(temp)

def resolve_main():
    p = resolve_argparse.ArgumentParser(description=__doc__)
    p.add_argument('query')
    p.add_argument('--weight', type=int, required=True)
    p.add_argument('--style', choices=['normal', 'italic', 'oblique'], default='normal')
    p.add_argument('--text-file', type=resolve_Path)
    p.add_argument('--out', type=resolve_Path)
    p.add_argument('--public-prefix')
    a = p.parse_args()
    try:
        text = a.text_file.read_text(encoding='utf-8') if a.text_file else None
        print(resolve_json.dumps(resolve_resolve(a.query, a.weight, a.style, text, a.out, a.public_prefix), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.exit(2, 'Font resolution failed: ' + str(e) + '\n')

# --- cdn_font ---
import argparse as cdn_argparse, hashlib as cdn_hashlib, json as cdn_json, re as cdn_re, sys as cdn_sys, urllib.parse as cdn_parse, urllib.request as cdn_request
from pathlib import Path as cdn_Path

def cdn_acquire(family, text, out, weights='400;600;800'):
    if not text.strip():
        raise ValueError('Actual text is required')
    if not cdn_re.fullmatch('\\d+(?:;\\d+)*', weights):
        raise ValueError('Use explicit static weights, e.g. 400;600;800')
    chars = ''.join(sorted(set(text)))
    url = 'https://fonts.googleapis.com/css2?family=' + cdn_parse.quote(family) + ':wght@' + weights + '&display=swap&text=' + cdn_parse.quote(chars)
    cache = out / 'font.json'
    if cache.is_file():
        data = cdn_json.loads(cache.read_text())
        if data.get('cssUrl') == url and all(((out / f['file']).is_file() and cdn_hashlib.sha256((out / f['file']).read_bytes()).hexdigest() == f['sha256'] for f in data['faces'])):
            return coverage_cdn(data, lambda file:(out/file).read_bytes(), text, weights)

    def fetch(u):
        return cdn_request.urlopen(cdn_request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
    css = fetch(url).decode()
    faces = []
    pending = {}
    for block in cdn_re.findall('@font-face\\s*\\{([^}]+)\\}', css):
        sources = cdn_re.findall('url\\(([^)]+)\\)', block)
        if not sources:
            continue
        src = sources[0].strip('"\'')
        raw = fetch(src)
        sha = cdn_hashlib.sha256(raw).hexdigest()
        ext = '.woff2' if raw[:4] == b'wOF2' else '.woff' if raw[:4] == b'wOFF' else '.ttf'
        if raw[:4] not in (b'wOF2', b'wOFF', b'\x00\x01\x00\x00', b'OTTO'):
            raise ValueError('CDN response is not a recognized font')

        def prop(name, default):
            m = cdn_re.search(cdn_re.escape(name) + '\\s*:\\s*([^;]+)', block)
            return m.group(1).strip() if m else default
        file = sha[:16] + ext
        pending[file] = raw
        face = dict(file=file, weight=prop('font-weight', '400'), style=prop('font-style', 'normal'), sha256=sha, sourceUrl=src)
        if 'unicode-range' in block:
            face['unicodeRange'] = prop('unicode-range', '')
        faces.append(face)
    if not faces:
        raise ValueError('No downloadable faces in CDN CSS')
    coverage_cdn({'faces':faces},lambda file:pending[file],text,weights)
    out.mkdir(parents=True, exist_ok=True)
    for (file, raw) in pending.items():
        (out / file).write_bytes(raw)
    data = dict(family=family, coverage_status='verified', source='CDN', cssUrl=url, faces=faces, text=chars, notice='Text subset: acquire again for new characters. Check the family license before redistributing font binaries.')
    (out / 'source.css').write_text(css)
    cache.write_text(cdn_json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    return data

def cdn_main():
    p = cdn_argparse.ArgumentParser(description=__doc__)
    p.add_argument('--family', required=True)
    p.add_argument('--text-file', type=cdn_Path, required=True)
    p.add_argument('--out', type=cdn_Path, required=True)
    p.add_argument('--weights', default='400;600;800')
    a = p.parse_args()
    d = cdn_acquire(a.family, a.text_file.read_text(), a.out, a.weights)
    print(cdn_json.dumps({'manifest': str(a.out / 'font.json'), 'faces': len(d['faces']), 'family': d['family']}, ensure_ascii=False))

# --- list-cloud-fonts ---
import argparse as system_argparse, json as system_json, subprocess as system_subprocess, sys as system_sys, shutil as system_shutil
from pathlib import Path as system_Path
from datetime import datetime as system_datetime, timezone as system_timezone
system_FC_FORMAT = '%{file}\x1f%{family}\x1f%{style}\x1f%{weight}\x1f%{slant}\x1f%{lang}\n'
system_FC_TO_CSS = {0: 100, 40: 200, 50: 300, 55: 350, 75: 400, 80: 400, 100: 500, 180: 600, 200: 700, 205: 800, 210: 900, 215: 950}

def system_css_weight(fc_weight):
    try:
        w = int(round(float(fc_weight)))
    except (TypeError, ValueError):
        return 400
    if w in system_FC_TO_CSS:
        return system_FC_TO_CSS[w]
    return system_FC_TO_CSS[min(system_FC_TO_CSS, key=lambda k: abs(k - w))]

def system_first(value):
    return value.split(',')[0].strip()

def system_collect(lang, family_q):
    args = ['fc-list']
    if lang:
        args += [f':lang={lang}']
    args += ['--format', system_FC_FORMAT]
    out = system_subprocess.run(args, check=True, capture_output=True, text=True, timeout=20).stdout
    families = {}
    files = 0
    for line in out.splitlines():
        parts = line.split('\x1f')
        if len(parts) < 6:
            continue
        (file, fam, style, weight, slant, langs) = parts[:6]
        fam = system_first(fam)
        if not fam:
            continue
        if family_q and family_q.lower() not in fam.lower():
            continue
        files += 1
        face = {'style': system_first(style), 'weight': system_css_weight(weight), 'slant': int(float(slant)) if slant.strip() else 0, 'file': file}
        entry = families.setdefault(fam, {'faces': [], 'langs': set()})
        entry['faces'].append(face)
        if langs.strip():
            entry['langs'].update((l.strip() for l in langs.split('|') if l.strip()))
    result = {}
    for (fam, entry) in sorted(families.items()):
        (seen, faces) = (set(), [])
        for f in sorted(entry['faces'], key=lambda x: (x['weight'], x['style'])):
            key = (f['style'], f['weight'], f['slant'])
            if key in seen:
                continue
            seen.add(key)
            faces.append(f)
        result[fam] = {'faces': faces, 'langs': sorted(entry['langs'])}
    return (result, files)

def system_main():
    ap = system_argparse.ArgumentParser(description=__doc__, formatter_class=system_argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lang', help='language tag, e.g. zh / en / ja / ko')
    ap.add_argument('--family', help='case-insensitive substring filter on family')
    ap.add_argument('--out', help='write JSON to this path instead of stdout')
    a = ap.parse_args()
    (families, files, status, reason) = ({}, 0, 'unavailable', 'fc-list not installed; use browser runtime detection')
    if system_shutil.which('fc-list'):
        try:
            (families, files) = system_collect(a.lang, a.family)
            (status, reason) = ('ok', None)
        except (OSError, system_subprocess.SubprocessError) as error:
            reason = str(error)
    payload = {'status': status, 'reason': reason, 'provider': 'fontconfig', 'generated_at': system_datetime.now(system_timezone.utc).isoformat(), 'query': {'lang': a.lang, 'family': a.family}, 'counts': {'files': files, 'families': len(families)}, 'families': families}
    text = system_json.dumps(payload, ensure_ascii=False, indent=2)
    if a.out:
        system_Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        with open(a.out, 'w', encoding='utf-8') as fh:
            fh.write(text)
        print(f'wrote {len(families)} families / {files} faces -> {a.out}', file=system_sys.stderr)
    else:
        print(text)

def batch_main():
    """Batch independent font operations from the existing production config."""
    from concurrent.futures import ThreadPoolExecutor
    p = argparse.ArgumentParser(description='Run independent select/resolve/cdn requests once; preserve each existing operation and actual font constraints.')
    p.add_argument('--spec', type=Path, required=True, help='Existing production JSON with fontRequests, or a request array')
    p.add_argument('--root', type=Path, default=ROOT)
    a = p.parse_args()
    try:
        spec = json.loads(a.spec.read_text(encoding='utf-8'))
        requests = spec.get('fontRequests') if isinstance(spec, dict) else spec
        if not isinstance(requests, list) or not requests:
            raise ValueError('Use a nonempty fontRequests array')
        source_dir = a.spec.resolve().parent
        pending, order, ids, destinations = {}, [], set(), {}
        select_keys = {'theme', 'role', 'use', 'shape', 'tag', 'limit', 'combination', 'exclude', 'language', 'source', 'weight', 'style'}
        keys = {'select': select_keys, 'resolve': {'query', 'weight', 'style', 'text_file', 'out', 'public_prefix'}, 'cdn': {'family', 'text_file', 'out', 'weights'}}
        for item in requests:
            if not isinstance(item, dict):
                raise ValueError('Each font request must be an object')
            request_id, operation = item.get('id'), item.get('operation')
            if not isinstance(request_id, str) or not request_id or request_id in ids:
                raise ValueError('Use unique nonempty font request IDs')
            ids.add(request_id)
            if operation not in keys or set(item) - (keys[operation] | {'id', 'operation'}):
                raise ValueError('Unknown operation or fields for font request ' + request_id)
            params = {k: v for k, v in item.items() if k not in ('id', 'operation')}
            for field in ('text_file', 'out'):
                if field in params:
                    params[field] = str((source_dir / params[field]).resolve())
            if operation == 'select':
                if 'use' in params and params['use'] not in USES:
                    raise ValueError('Unknown font use: ' + request_id)
                role = params.get('role') or USES.get(params.get('use'))
                if role not in ROLES:
                    raise ValueError('Select needs a supported role or use: ' + request_id)
                params['role'] = role
                for field in ('tag', 'exclude'):
                    if field in params and (not isinstance(params[field], list) or not all(isinstance(v, str) for v in params[field])):
                        raise ValueError(field + ' must be an array of strings')
            if params.get('style', 'normal') not in ('normal', 'italic', 'oblique'):
                raise ValueError('Use style normal/italic/oblique: ' + request_id)
            if operation == 'resolve':
                if not isinstance(params.get('query'), str) or type(params.get('weight')) is not int:
                    raise ValueError('Resolve needs query and explicit integer weight: ' + request_id)
            elif operation == 'cdn' and not all(isinstance(params.get(k), str) and params[k] for k in ('family', 'text_file', 'out')):
                raise ValueError('CDN needs family, text_file and out: ' + request_id)
            key = json.dumps([operation, params], sort_keys=True, ensure_ascii=False)
            out = params.get('out')
            if out and out in destinations and destinations[out] != key:
                raise ValueError('Different requests cannot write the same font directory: ' + out)
            if out:
                destinations[out] = key
            pending.setdefault(key, (operation, params))
            order.append((request_id, key))
        # Warm only the catalog sections these operations use; workers reuse them.
        if any(op in ('select', 'resolve') for op, _ in pending.values()):
            resource_load(a.root)
        if any(op == 'resolve' and params.get('out') for op, params in pending.values()):
            resource_catalog(a.root, 'cdnManifest')
        def run(entry):
            operation, params = entry
            text_file = params.get('text_file')
            text = Path(text_file).read_text(encoding='utf-8') if text_file else None
            if operation == 'select':
                return recommend(a.root, params.get('theme'), params['role'], params.get('shape'), params.get('tag', []), params.get('limit', 3), params.get('combination'), params.get('exclude', []), params.get('language', 'zh'), params.get('source', 'cdn'), params.get('weight'), params.get('style'), params.get('use'))
            if operation == 'resolve':
                return resolve_resolve(params['query'], params['weight'], params.get('style', 'normal'), text, params.get('out'), params.get('public_prefix'), a.root)
            return cdn_acquire(params['family'], text, Path(params['out']), params.get('weights', '400;600;800'))
        with ThreadPoolExecutor(max_workers=min(8, len(pending))) as workers:
            results = dict(zip(pending, workers.map(run, pending.values())))
        print(json.dumps({'results': [{'id': request_id, 'result': results[key]} for request_id, key in order], 'executed': len(pending), 'reused': len(order) - len(pending)}, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, KeyError, OSError, TypeError) as e:
        p.exit(2, str(e) + '\n')



if __name__ == '__main__':
    import sys
    routes = {'coverage':'coverage_main', 'select': 'main', 'resolve': 'resolve_main', 'cdn': 'cdn_main', 'system': 'system_main', 'batch': 'batch_main'}
    if len(sys.argv)<2 or sys.argv[1] in ('--help','-h'):
        print('Usage: fonts.py select|resolve|cdn|system|batch|coverage ...\nRun fonts.py COMMAND --help for options.')
        raise SystemExit(0)
    command = sys.argv[1]
    if command in routes:
        del sys.argv[1]
        raise SystemExit(globals()[routes[command]]())
    raise SystemExit('Unknown command: '+command)
