#!/usr/bin/env python3
"""Check review ledger relationships/states/counts and optional actual DOCX markup."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from _source_index_base import unique_object, reject_constant, finite_float

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def check(data):
    errors = []
    warnings = []
    def error(message):
        errors.append(message)
    if not isinstance(data, dict):
        return {'valid': False, 'errors': ['Ledger must be an object'], 'warnings': []}
    maps = {}
    v2 = data.get('schema_version') == 2
    kinds = ['sources', 'evidence', 'findings'] + (['checklist', 'visuals', 'verifications'] if v2 else [])
    for kind in kinds:
        rows = data.get(kind)
        maps[kind] = {}
        if not isinstance(rows, list):
            error(kind + ' must be an array')
            continue
        for item in rows:
            if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id'].strip():
                error(kind + ': each record needs a nonempty string id')
                continue
            if item['id'] in maps[kind]:
                error(kind + ': duplicate id ' + item['id'])
            maps[kind][item['id']] = item
    for item in maps['sources'].values():
        if item.get('read_status') not in {'read', 'partial', 'failed', 'not_attempted'}:
            error(item['id'] + ': invalid read_status')
        for key in ['identity', 'read_scope']:
            if not isinstance(item.get(key), str) or not item[key].strip():
                error(item['id'] + ': missing ' + key)
        if v2:
            if item.get('role') not in {'original', 'supplementary', 'output'}:
                error(item['id'] + ': invalid source role')
            if not isinstance(item.get('version'), str) or not item['version'].strip():
                error(item['id'] + ': record actual version or unknown')
            related = item.get('related_source_id')
            if related is not None and (related == item['id'] or related not in maps['sources']):
                error(item['id'] + ': invalid related source')
    for item in maps['evidence'].values():
        source = maps['sources'].get(item.get('source_id'))
        if source is None:
            error(item['id'] + ': unknown evidence source')
        if item.get('verification_status') not in {'checked', 'not_checked', 'conflict'}:
            error(item['id'] + ': invalid verification_status')
        if item.get('applicability') not in {'applicable', 'unresolved', 'not_applicable'}:
            error(item['id'] + ': invalid applicability')
        for key in ['locator', 'requirement'] + (['quote'] if v2 else []):
            if not isinstance(item.get(key), str) or not item[key].strip():
                error(item['id'] + ': missing ' + key)
        if item.get('verification_status') == 'checked' and source and source.get('read_status') not in {'read', 'partial'}:
            error(item['id'] + ': checked evidence from unread/failed source')
    counts = Counter({'A': 0, 'B': 0, 'C': 0})
    open_defects = 0
    for item in maps['findings'].values():
        ident = item['id']
        if item.get('kind') not in {'defect', 'query', 'recommendation', 'format'}:
            error(ident + ': invalid finding kind')
        source = maps['sources'].get(item.get('source_id'))
        if source is None:
            error(ident + ': unknown target source')
        elif source.get('read_status') not in {'read', 'partial'}:
            error(ident + ': finding anchored in unread/failed source')
        for key in ['locator', 'description', 'action'] + (['quote'] if v2 else []):
            if not isinstance(item.get(key), str) or not item[key].strip():
                error(ident + ': missing ' + key)
        if item.get('closure_status') not in {'open', 'closed'}:
            error(ident + ': invalid closure_status')
        refs = item.get('evidence_ids', [])
        if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
            error(ident + ': evidence_ids must be an array of strings')
            refs = []
        if len(refs) != len(set(refs)):
            error(ident + ': duplicate evidence references')
        for ref in refs:
            if ref not in maps['evidence']:
                error(ident + ': unknown evidence id ' + ref)
        if item.get('kind') == 'defect':
            if not refs:
                error(ident + ': defect needs evidence')
            if item.get('severity') in {'A', 'B', 'C'}:
                counts[item['severity']] += 1
            elif not v2 or item.get('severity') is not None or (isinstance(data.get('summary'), dict) and data['summary'].get('defect_counts') is not None):
                error(ident + ': graded defect counts require internal A/B/C severity')
            if item.get('closure_status') != 'closed':
                open_defects += 1
            for ref in refs:
                ev = maps['evidence'].get(ref, {})
                if ev.get('verification_status') != 'checked' or ev.get('applicability') != 'applicable':
                    error(ident + ': defect relies on unverified/conflicting/inapplicable evidence ' + ref)
    coverage = data.get('coverage', [])
    coverage_incomplete = False
    if not isinstance(coverage, list):
        error('coverage must be an array')
        coverage = []
    for row in coverage:
        if not isinstance(row, dict) or not row.get('dimension') or row.get('status') not in {
                'checked_clear', 'issues_found', 'partial', 'not_reviewed', 'not_applicable'}:
            error('Invalid coverage record')
        elif row['status'] in {'partial', 'not_reviewed'}:
            coverage_incomplete = True
    summary = data.get('summary', {})
    if not isinstance(summary, dict):
        error('summary must be an object')
        summary = {}
    declared = summary.get('defect_counts')
    if declared is not None and (not isinstance(declared, dict) or set(declared) != {'A', 'B', 'C'} or
                                 any(type(v) is not int or v < 0 for v in declared.values()) or dict(counts) != declared):
        error('Declared defect counts differ from actual defect records')
    readiness = summary.get('readiness')
    if readiness is not None and readiness not in {'ready', 'needs_changes', 'limited'}:
        error('Invalid internal readiness')
    if readiness == 'ready' and (open_defects or coverage_incomplete or not coverage):
        error('ready conflicts with open defects or incomplete/absent coverage')
    if readiness == 'ready' and any(i.get('kind') == 'query' and i.get('closure_status') != 'closed' for i in maps['findings'].values()):
        error('ready conflicts with open verification queries; resolve or limit readiness')
    if not coverage:
        warnings.append('No coverage recorded; no completeness assertion can be made')
    task = data.get('task', {})
    if not isinstance(task, dict) or task.get('mode') not in {'review', 'mark', 'revise', 're_review'}:
        error('task.mode must be review, mark, revise or re_review')
    if v2:
        check_v2(data, maps, error)
    return {'valid': not errors, 'errors': errors, 'warnings': warnings, 'defect_counts': dict(counts),
            'open_defects': open_defects, 'scope': 'Structural checks only; source truth, applicability and defect recall are not validated.'}


def check_v2(data, maps, error):
    """Check actual ledger links; no grading of scientific truth or image recognition."""
    task = data.get('task') if isinstance(data.get('task'), dict) else {}
    def refs(item, key, kind):
        value = item.get(key, [])
        if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
            error(str(item.get('id', 'task')) + ': ' + key + ' must be string IDs')
            return []
        if len(value) != len(set(value)):
            error(str(item.get('id', 'task')) + ': duplicate ' + key)
        for ref in value:
            if ref not in maps[kind]:
                error(str(item.get('id', 'task')) + ': unknown ' + key + ' ' + ref)
        return value
    def text(item, keys):
        for key in keys:
            if not isinstance(item.get(key), str) or not item[key].strip():
                error(item['id'] + ': missing ' + key)
    selected = refs(task, 'checklist_ids', 'checklist')
    required = refs(task, 'verification_ids', 'verifications')
    if not selected:
        error('task.checklist_ids must select the actual review scope')
    signatures = set()
    for item in maps['findings'].values():
        signature = tuple(' '.join(str(item.get(k, '')).split()) for k in ['kind', 'source_id', 'locator', 'description'])
        if signature in signatures:
            error(item['id'] + ': duplicate finding; merge before counting')
        signatures.add(signature)
        if item.get('visual_basis_required'):
            vv = refs(item, 'visual_ids', 'visuals')
            if item.get('kind') == 'defect' and (not vv or any(maps['visuals'].get(v, {}).get('view_status') != 'viewed' for v in vv)):
                error(item['id'] + ': visual defect requires actual viewed pixels')
            if any(maps['visuals'].get(v, {}).get('source_id') != item.get('source_id') for v in vv):
                error(item['id'] + ': visual source does not match finding source')
        vr = refs(item, 'verification_ids', 'verifications')
        change = item.get('change_status')
        if change is not None and change not in {'proposed', 'applied', 'verified'}:
            error(item['id'] + ': invalid change_status')
        if change == 'verified' or item.get('closure_status') == 'closed':
            if not vr or any(maps['verifications'].get(v, {}).get('status') != 'passed' or
                             maps['verifications'].get(v, {}).get('finding_id') != item['id'] for v in vr):
                error(item['id'] + ': closed/verified finding needs passed readback tied to this finding')
    for item in maps['checklist'].values():
        text(item, ['requirement', 'note'])
        ev = refs(item, 'evidence_ids', 'evidence')
        ff = refs(item, 'finding_ids', 'findings')
        status = item.get('status')
        if status not in {'checked_clear', 'issues_found', 'partial', 'not_reviewed', 'not_applicable'}:
            error(item['id'] + ': invalid checklist status')
        if status in {'checked_clear', 'issues_found'}:
            if not ev or any(maps['evidence'].get(e, {}).get('verification_status') != 'checked' for e in ev):
                error(item['id'] + ': completed check needs checked source evidence')
        if status == 'issues_found' and not ff:
            error(item['id'] + ': issues_found needs linked findings')
        if status == 'checked_clear' and ff:
            error(item['id'] + ': checked_clear conflicts with linked findings')
    for item in maps['visuals'].values():
        text(item, ['image_path', 'sha256'])
        if item.get('source_id') not in maps['sources'] or type(item.get('page')) is not int or item['page'] < 1:
            error(item['id'] + ': invalid visual source/page')
        if item.get('view_status') not in {'viewed', 'not_viewed', 'failed'}:
            error(item['id'] + ': invalid view_status')
        if item.get('view_status') == 'viewed':
            text(item, ['method', 'observation'])
    for item in maps['verifications'].values():
        text(item, ['locator', 'check'])
        src = maps['sources'].get(item.get('artifact_source_id'), {})
        if src.get('role') != 'output':
            error(item['id'] + ': verification needs actual output source')
        if item.get('finding_id') is not None and item['finding_id'] not in maps['findings']:
            error(item['id'] + ': unknown verification finding')
        if item.get('status') not in {'passed', 'failed', 'not_checked'}:
            error(item['id'] + ': invalid verification status')
        if item.get('status') in {'passed', 'failed'}:
            text(item, ['observed', 'method'])
            if src.get('read_status') not in {'read', 'partial'}:
                error(item['id'] + ': result from unread output')
    summary = data.get('summary') if isinstance(data.get('summary'), dict) else {}
    if summary.get('readiness') == 'ready':
        if any(maps['checklist'].get(c, {}).get('status') in {'not_reviewed', 'partial'} for c in selected):
            error('ready conflicts with incomplete selected checklist')
        if any(maps['verifications'].get(v, {}).get('status') != 'passed' for v in required):
            error('ready conflicts with unfinished required verification')


def inspect_artifact(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
        comments = ET.fromstring(z.read('word/comments.xml')) if 'word/comments.xml' in z.namelist() else None
        counts = {'insertions': len(root.findall('.//' + W + 'ins')),
                  'deletions': len(root.findall('.//' + W + 'del')),
                  'moves_from': len(root.findall('.//' + W + 'moveFrom')),
                  'moves_to': len(root.findall('.//' + W + 'moveTo')),
                  'highlights': len([n for n in root.findall('.//' + W + 'highlight') if n.get(W + 'val') not in {None, 'none'}]),
                  'comments': len(comments.findall(W + 'comment')) if comments is not None else 0,
                  'comment_anchors': len(root.findall('.//' + W + 'commentRangeStart'))}
        return {'path': str(path), **counts, 'scope': 'Markup presence only; no visual, full revision coverage or anchor correctness verification.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    parser.add_argument('--artifact', type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.ledger.read_text(), object_pairs_hook=unique_object,
                          parse_constant=reject_constant, parse_float=finite_float)
        result = check(data)
        if args.artifact:
            result['artifact'] = artifact = inspect_artifact(args.artifact)
            task = data.get('task', {})
            has_changes = any(i.get('kind') == 'defect' for i in data.get('findings', []) if isinstance(i, dict))
            if task.get('mode') == 'mark' and has_changes and not artifact['highlights']:
                result['errors'].append('Mark mode artifact has no highlights')
            if task.get('mode') == 'revise' and has_changes and not any(artifact[k] for k in ['insertions', 'deletions', 'moves_from', 'moves_to']):
                result['errors'].append('Revise mode artifact has no tracked insertions/deletions/moves')
            if task.get('comments_required') and has_changes and not (artifact['comments'] and artifact['comment_anchors']):
                result['errors'].append('Required comments or anchors absent in actual artifact')
            result['valid'] = not result['errors']
    except (OSError, ValueError, KeyError, AttributeError, TypeError, ET.ParseError, zipfile.BadZipFile) as error:
        result = {'valid': False, 'errors': [str(error)], 'scope': 'Input or artifact could not be checked'}
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result['valid'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
