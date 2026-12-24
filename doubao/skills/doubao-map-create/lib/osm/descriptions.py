"""Description-only edits, bound to query identities before namespacing."""
import json
from pathlib import Path

KINDS = {'places': 'place', 'routes': 'route', 'regions': 'region'}


class BuildInputError(ValueError):
    def __init__(self, code, path, message, **details):
        super().__init__(message)
        self.code, self.path, self.details = code, path, details

    def report(self):
        return {'status': 'invalid_input', 'code': self.code, 'stage': 'input',
                'compiled': False, 'path': self.path, 'error': str(self),
                'details': self.details,
                'next': '按 path 和 details 修正输入后重试；复用已有查询结果，无需重新查询。'}


def eligible(entity):
    props = entity.get('properties', {})
    return not props.get('geometryEndpoint') and props.get('osmDisplayRole') != 'context'


def targets(spec):
    return [{'name': e['name'], 'id': e['id'], 'type': kind,
             'description': e.get('properties', {}).get('description', '')}
            for bucket, kind in KINDS.items() for e in spec['entities'].get(bucket, []) if eligible(e)]


def attach_targets(summary, spec, directory, limit=40):
    """Do not replace pending resolution or failure guidance with build guidance."""
    if summary.get('status') not in {'ok', 'partial'} or not summary.get('result'):
        return
    entries = targets(spec)
    summary['descriptionTargets'] = entries[:limit]
    summary['descriptionTargetsCount'] = len(entries)
    if len(entries) > limit:
        path = Path(directory) / 'description-targets.json'
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding='utf-8')
        summary['descriptionTargetsFile'] = str(path.resolve())
        summary['descriptionTargetsOmitted'] = len(entries) - limit
    summary['next'] += ' 为选定对象填写 descriptionTargets 中的 description，保留 name/id/type，作为 build 的 item.descriptions；分视图时填写 viewDescription。'
    if len(entries) > limit:
        summary['next'] += ' 完整描述清单见 descriptionTargetsFile。'


def combine(*texts):
    return '\n'.join(dict.fromkeys(t.strip() for t in texts if isinstance(t, str) and t.strip()))


def apply_descriptions(source, normalized, entries, remap, path):
    if not isinstance(entries, list):
        raise BuildInputError('OSM_DESCRIPTIONS_INVALID', path, 'descriptions 须为数组；可省略或使用空数组')
    originals = {e['id']: (kind, e) for bucket, kind in KINDS.items() for e in source['entities'].get(bucket, [])}
    destinations = {e['id']: e for bucket in KINDS for e in normalized['entities'].get(bucket, [])}
    seen, assigned = set(), {}
    for index, entry in enumerate(entries):
        loc = f'{path}/{index}'
        fields = {'name', 'id', 'type', 'description'}
        if not isinstance(entry, dict) or set(entry) != fields:
            raise BuildInputError('OSM_DESCRIPTION_FIELDS_INVALID', loc,
                                  '描述项须包含 name、id、type、description 四个字段', expectedFields=sorted(fields),
                                  missingFields=sorted(fields - set(entry)) if isinstance(entry, dict) else sorted(fields),
                                  unknownFields=sorted(set(entry) - fields) if isinstance(entry, dict) else [])
        for field in ('name', 'id', 'type', 'description'):
            if not isinstance(entry[field], str) or field != 'description' and not entry[field].strip():
                raise BuildInputError('OSM_DESCRIPTION_FIELD_INVALID', loc + '/' + field,
                                      '字段须为字符串；仅 description 允许留空', field=field)
        eid = entry['id']
        if eid not in originals:
            candidates = [{'name': e['name'], 'id': e['id'], 'type': kind}
                          for kind, e in originals.values() if e['name'] == entry['name'] and kind == entry['type']]
            raise BuildInputError('OSM_DESCRIPTION_TARGET_NOT_FOUND', loc + '/id',
                                  '当前 result 中不存在该 ID；请从此结果的 descriptionTargets 原样复制',
                                  received=eid, candidates=candidates[:8], candidateCount=len(candidates))
        kind, original = originals[eid]
        expected = {'name': original['name'], 'id': eid, 'type': kind}
        if entry['name'] != original['name'] or entry['type'] != kind:
            raise BuildInputError('OSM_DESCRIPTION_TARGET_MISMATCH', loc,
                                  '名称或类型与当前 result 中的 ID 不一致', expected=expected,
                                  received={k: entry[k] for k in expected})
        if eid in seen:
            raise BuildInputError('OSM_DESCRIPTION_DUPLICATE', loc, '同一对象重复填写，请保留一项', target=expected)
        seen.add(eid)
        if not eligible(original):
            raise BuildInputError('OSM_DESCRIPTION_TARGET_INELIGIBLE', loc, '背景路网和辅助端点无需填写说明', target=expected)
        text = entry['description'].strip()
        if not text:
            continue
        dest = destinations.get(remap.get(eid, eid))
        aggregate = dest is not None and dest.get('properties', {}).get('osmDisplayRole') == 'target' and dest.get('properties', {}).get('segments')
        if dest is None or not eligible(dest) or dest['name'] != original['name'] or dest['id'] != eid and not aggregate:
            raise BuildInputError('OSM_DESCRIPTION_TARGET_NOT_DISPLAYED', loc,
                                  '对象将合并为背景路网或其他路线，不能把说明写给合并后的其他对象；指定 targetRoutes 选择目标道路，或为最终展示对象填写说明',
                                  target=expected, normalizedTarget={'id': dest['id'], 'name': dest['name']} if dest else None)
        previous = assigned.get(dest['id'])
        if previous and previous['text'] != text:
            raise BuildInputError('OSM_DESCRIPTION_CONFLICT', loc + '/description',
                                  '这些同名分段合并为一条目标道路，说明须一致或仅填写一段', previousPath=previous['path'], targetId=dest['id'])
        assigned[dest['id']] = {'text': text, 'path': loc}
    for eid, edit in assigned.items():
        entity = destinations[eid]
        props = entity.setdefault('properties', {})
        # Display prose is supplied by the caller; geometry and diagnostics stay intact.
        props['description'] = edit['text']
    # Route group cards and their detail views read the same business descriptions.
    for group in normalized['groups']:
        ids = group.get('routeIds', [])
        if any(rid in assigned for rid in ids):
            descriptions = [destinations[rid].get('properties', {}).get('description', '') for rid in ids]
            group.setdefault('summary', {})['description'] = combine(*descriptions)


def read_item(value, index):
    path = f'/items/{index}'
    if value.startswith('@'):
        try:
            value = Path(value[1:]).read_text(encoding='utf-8')
        except (OSError, UnicodeError) as error:
            raise BuildInputError('OSM_ITEM_FILE_INVALID', path, str(error)) from error
    try:
        return json.loads(value)
    except json.JSONDecodeError as error:
        raise BuildInputError('OSM_ITEM_JSON_INVALID', path, 'item 不是有效 JSON',
                              line=error.lineno, column=error.colno, reason=error.msg) from error
