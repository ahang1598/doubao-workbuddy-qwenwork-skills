"""查询结果文件与确定性合并；模型只传结果路径和可选视图名。"""
import copy
import json
import re
from pathlib import Path
from coordinates import prepare_amap
from display import normalize_display, select_target_routes
from descriptions import BuildInputError, apply_descriptions, combine

FORMAT = 'map-create-osm-result'
VERSION = 1
REFERENCE_LISTS = {'sourceRefs', 'placeIds', 'routeIds', 'regionIds', 'groupIds', 'memberIds',
                   'evidenceRefs', 'objectIds'}
REFERENCE_VALUES = {'placeId', 'routeId', 'regionId', 'groupId', 'centerPlaceId', 'orderEvidenceRef'}


def make_result(spec, status, diagnostics):
    return {'format': FORMAT, 'version': VERSION, 'status': status,
            'data': spec, 'diagnostics': diagnostics}


def load_result(path):
    result = json.loads(Path(path).read_text(encoding='utf-8'))
    if (not isinstance(result, dict) or result.get('format') != FORMAT or result.get('version') != VERSION
            or result.get('status') not in {'ok', 'partial'}):
        raise ValueError(f'{path}: 不是可绘图的 OSM 查询结果，请重新执行查询')
    spec = result.get('data')
    if (not isinstance(spec, dict) or spec.get('contractRevision') != 3
            or spec.get('coordinateSystem') not in {'WGS84', 'GCJ-02'}
            or not isinstance(spec.get('entities'), dict) or len(spec.get('views', [])) != 1):
        raise ValueError(f'{path}: OSM 结果结构或坐标系无效')
    return result


def namespace(spec, prefix):
    """只改协议 ID/引用，不改名称、OSM ID、属性、来源 URL 或说明文本。"""
    spec = copy.deepcopy(spec)
    records = [*spec['sources'], *spec['groups'], *spec['task']['evidence'], *spec['views']]
    records.extend(entity for bucket in spec['entities'].values() for entity in bucket)
    records.extend(member for group in spec['groups'] for member in group['members'])
    ids = [record['id'] for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError('查询结果含重复 ID')
    mapping = {key: prefix + key for key in ids}
    mapping[spec['id']] = 'osm-map'

    def ref(value):
        if value not in mapping:
            raise ValueError('查询结果存在悬空引用：' + str(value))
        return mapping[value]

    def visit(value):
        if isinstance(value, list):
            return [visit(item) for item in value]
        if not isinstance(value, dict):
            return value
        result = {}
        for key, item in value.items():
            if key in {'properties', 'summary'}:
                result[key] = item
            elif key in REFERENCE_LISTS:
                result[key] = [ref(v) for v in item]
            elif key in REFERENCE_VALUES or key == 'id':
                result[key] = ref(item)
            else:
                result[key] = visit(item)
        return result
    return visit(spec)


def omit_generated_osm_sources(spec):
    """Keep provider provenance in query results, not in the displayed source list."""
    omitted = {s['id'] for s in spec['sources']
               if re.fullmatch(r'(?:target-\d+-)*osm(?:-places(?:-new)*)?', s['id'])
               and s.get('provider') == 'api' and s.get('title') == 'OpenStreetMap'}
    spec['sources'] = [s for s in spec['sources'] if s['id'] not in omitted]

    def visit(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == 'sourceRefs' and isinstance(item, list):
                    value[key] = [ref for ref in item if ref not in omitted]
                else:
                    visit(item)
        elif isinstance(value, list):
            for item in value:
                visit(item)
    visit(spec)


def merge_results(items, title, description=None, views=False):
    if not items:
        raise ValueError('至少提供一个 --item')
    merged = {'contractRevision': 3, 'specVersion': '2.0', 'id': 'osm-map', 'title': title,
              'coordinateSystem': 'GCJ-02', 'sources': [],
              'entities': {'places': [], 'routes': [], 'regions': []}, 'groups': [], 'views': [],
              'task': {'purpose': 'thematic', 'evidence': [], 'primaryContent': []}}
    scopes, notes, diagnostics, view_descriptions = {}, {}, [], {}
    for index, item in enumerate(items, 1):
        path = f'/items/{index - 1}'
        if (not isinstance(item, dict) or set(item) - {'result', 'view', 'targetRoutes', 'viewDescription', 'descriptions'}
                or not isinstance(item.get('result'), str) or not item['result'].strip()
                or 'view' in item and (not isinstance(item['view'], str) or not item['view'].strip())):
            raise BuildInputError('OSM_ITEM_INVALID', path, '--item 须含 result 路径和可选的非空 view 名称',
                                  allowedFields=['result', 'view', 'targetRoutes', 'viewDescription', 'descriptions'])
        if 'viewDescription' in item and not isinstance(item['viewDescription'], str):
            raise BuildInputError('OSM_VIEW_DESCRIPTION_INVALID', path + '/viewDescription', 'viewDescription 须为字符串，可留空')
        if item.get('viewDescription', '').strip() and not item.get('view'):
            raise BuildInputError('OSM_VIEW_DESCRIPTION_SCOPE_REQUIRED', path + '/viewDescription',
                                  'viewDescription 需要明确的 view 名称；同屏说明使用 --description，自动拆分视图使用路线说明')
        try:
            result = load_result(item['result'])
        except (ValueError, OSError, TypeError, KeyError) as error:
            raise BuildInputError('OSM_RESULT_INVALID', path + '/result', str(error), result=item['result']) from error
        try:
            selected = select_target_routes(result['data'], item.get('targetRoutes'))
        except (ValueError, TypeError) as error:
            raise BuildInputError('OSM_TARGET_ROUTES_INVALID', path + '/targetRoutes', str(error)) from error
        remap = {}
        normalized = normalize_display(selected, remap) if not result.get('diagnostics', {}).get('boundary') else copy.deepcopy(selected)
        apply_descriptions(result['data'], normalized, item.get('descriptions', []), remap, path + '/descriptions')
        omit_generated_osm_sources(normalized)
        try:
            fragment = namespace(normalized, f'item-{index}-')
        except (ValueError, KeyError, TypeError) as error:
            raise BuildInputError('OSM_RESULT_REFERENCE_INVALID', path + '/result', str(error), result=item['result']) from error
        for route in fragment['entities']['routes']:
            props = route.get('properties', {})
            if props.get('routeFamily'):
                props['routeFamily'] = f'item-{index}-' + props['routeFamily']
        prepare_amap(fragment)
        merged['sources'].extend(fragment['sources'])
        merged['groups'].extend(fragment['groups'])
        for key in merged['entities']:
            merged['entities'][key].extend(fragment['entities'][key])
        for key in ('evidence', 'primaryContent'):
            merged['task'][key].extend(fragment['task'][key])
        # None 单独表示省略 view，不与名为“默认”的显式视图混淆。
        name = item.get('view')
        if views and name is None:
            name = ('result', index)
        view_text = item.get('viewDescription', '').strip()
        if view_text:
            previous = view_descriptions.get(name)
            if previous and previous['text'] != view_text:
                raise BuildInputError('OSM_VIEW_DESCRIPTION_CONFLICT', path + '/viewDescription',
                                      '同名 view 合并为同一视图，说明须一致或仅填写一次',
                                      view=name, previousPath=previous['path'])
            view_descriptions[name] = {'text': view_text, 'path': path + '/viewDescription'}
        if name not in scopes:
            scope = {'id': f'view-{len(scopes) + 1}', 'title': item.get('view') or (fragment['title'] if views else title), 'kind': 'detail',
                     'placeIds': [], 'routeIds': [], 'regionIds': [], 'groupIds': []}
            scopes[name] = scope
            notes[name] = []
            merged['views'].append(scope)
        scope = scopes[name]
        original = fragment['views'][0]
        for key in ('placeIds', 'routeIds', 'regionIds', 'groupIds'):
            scope[key].extend(original.get(key, []))
        # 有序途经点通过 group 关联；显式展示范围同时包含其成员位置。
        for group in fragment['groups']:
            if group['id'] in scope['groupIds']:
                for member in group['members']:
                    place = next(p for p in fragment['entities']['places'] if p['id'] == member['placeId'])
                    if not place.get('properties', {}).get('geometryEndpoint') and place['id'] not in scope['placeIds']:
                        scope['placeIds'].append(place['id'])
        note = original.get('summary', {}).get('description')
        if note:
            notes[name].append(note)
        diagnostics.append({'result': str(Path(item['result']).resolve()), 'view': scope['id'],
                            'status': result['status'], 'diagnostics': result.get('diagnostics', {})})
    for name, scope in scopes.items():
        # Explicit local prose wins; global prose belongs to the overview only.
        text = (view_descriptions.get(name, {}).get('text')
                or (description if len(scopes) == 1 and not views else None)
                or combine(*notes[name]))
        if text:
            scope['summary'] = {'description': text}
    if views:
        from views import organize_views
        automatic = {scope['id'] for name, scope in scopes.items() if isinstance(name, tuple)}
        try:
            organize_views(merged, automatic, diagnostics, description)
        except ValueError as error:
            raise BuildInputError('OSM_VIEW_ORGANIZATION_INVALID', '/items', str(error)) from error
        return merged, diagnostics
    if len(merged['views']) == 1:
        merged['views'][0]['kind'] = 'overview'
    else:
        merged['task']['evidence'].append({'id': 'view-selection', 'origin': 'adopted-data',
            'reference': 'build_osm_map.py --item.view', 'supports': ['view-split'],
            'objectIds': [scope['id'] for scope in merged['views']]})
    return merged, diagnostics
