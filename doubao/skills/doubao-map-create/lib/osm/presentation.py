"""为 OSM 查询结果附加来源，并按整合后的视图生成展示方案。"""
import copy
from datetime import datetime, timezone
from urllib.parse import urlsplit


def boundary_response(response, names):
    """同名道路合并为一个对象，保留所有原始分段，不补连接线。"""
    result = copy.deepcopy(response)
    grouped = {}
    for element in response['data']['result']['elements']:
        name = element.get('tags', {}).get('name')
        if element.get('type') == 'way' and name in names:
            grouped.setdefault(name, []).append(element)
    result['data']['result']['elements'] = [
        {'type': 'relation', 'id': index + 1, 'tags': {'type': 'route', 'name': name},
         'members': [{'type': 'way', 'ref': part['id'], 'role': '',
                      'geometry': part.get('geometry', [])} for part in parts]}
        for index, (name, parts) in enumerate(sorted(grouped.items()))]
    return result


def normalize_source(source):
    """来源类型由脚本补齐；保留调用者显式指定的合法类型。"""
    source = dict(source)
    provider = source.get('provider')
    if isinstance(provider, str) and provider in {'user', 'file', 'web', 'api', 'connector', 'demo'}:
        return source
    if isinstance(provider, str) and provider.strip():
        source.setdefault('publisher', provider.strip())
        if not source.get('title'):
            source['title'] = provider.strip()
    url = source.get('url', '')
    scheme = urlsplit(url).scheme.lower() if isinstance(url, str) else ''
    if scheme in {'http', 'https'}:
        source['provider'] = 'web'
    elif scheme == 'file':
        source['provider'] = 'file'
    else:
        raise ValueError('来源缺少可识别的 URL，请提供网页链接或显式指定 provider 类型')
    return source


def add_metadata(spec, description=None, sources=None, retrieved_at=None):
    if sources:
        if not isinstance(sources, list) or any(not isinstance(item, dict) for item in sources):
            raise ValueError('--sources 必须是来源对象组成的 JSON 数组')
        # 自动补齐来源 ID，并用同一份结果建立区域来源引用。
        used_ids = {item['id'] for item in spec['sources']}
        reserved_ids = set(used_ids)
        for source in sources:
            source_id = source.get('id')
            if source_id is None:
                continue
            if not isinstance(source_id, str) or not source_id.strip():
                raise ValueError('来源 id 必须是非空字符串，也可以省略由脚本生成')
            if source_id in reserved_ids:
                raise ValueError('来源 id 重复：' + source_id)
            reserved_ids.add(source_id)
        normalized_sources = []
        for index, source in enumerate(sources, 1):
            source = normalize_source(source)
            if source.get('id') is None:
                suffix = index
                source_id = f'source-{suffix}'
                while source_id in reserved_ids:
                    suffix += 1
                    source_id = f'source-{suffix}'
                source['id'] = source_id
                reserved_ids.add(source_id)
            source.setdefault('retrievedAt', retrieved_at or datetime.now(timezone.utc).isoformat())
            normalized_sources.append(source)
        spec['sources'].extend(normalized_sources)
        for region in spec['entities']['regions']:
            region['sourceRefs'].extend(source['id'] for source in normalized_sources)
    if description:
        spec['views'][0]['summary'] = {'description': description}


def make_plan(spec, skill_dir):
    import json
    plan = json.loads((skill_dir / 'examples/current-region.plan.json').read_text())
    template = plan['views']['all']
    plan['mapSpecId'] = spec['id']
    plan['views'] = {}
    plan['organization'] = {'dimension': 'thematic', 'evidenceRefs': [], 'viewPurposes': {}}
    multi = len(spec['views']) > 1
    overview = next((v for v in spec['views'] if v['id'] == 'osm-overview'), None)
    if multi:
        plan['organization']['evidenceRefs'] = ['view-selection']
        plan['organization']['overview'] = {'mode': 'none', 'reason': '按调用者指定的 view 分别阅读，通过视图导航切换。'}
    if overview:
        plan['organization']['overview'] = {
            'mode': 'collection', 'purpose': 'navigate', 'viewId': overview['id'],
            'reason': '按 --views 提供各独立阅读范围的总览入口。',
            'spatialReason': '各入口使用本组真实地点或几何上的代表位置，坐标互异。'}
    for scope in spec['views']:
        view = copy.deepcopy(template)
        if overview:
            view.pop('ui', None)
        nodes = []
        groups = [g for g in spec['groups'] if g['id'] in scope.get('groupIds', [])]
        if overview and scope['id'] == overview['id']:
            view['componentNodes'] = [
                {'id': 'entry-' + g['id'], 'componentId': 'collection-card',
                 'binding': {'source': 'group', 'groupId': g['id']},
                 'presentation': {'variant': 'bigger'}} for g in groups]
            view['collectionEntries'] = [
                {'groupId': g['id'], 'targetViewId': next(v['id'] for v in spec['views']
                 if v['id'] != scope['id'] and v['groupIds'] == [g['id']])} for g in groups]
            plan['views'][scope['id']] = view
            plan['organization']['viewPurposes'][scope['id']] = {
                'reason': '选择一个独立范围继续阅读。', 'evidenceRefs': ['view-selection']}
            continue
        # 途经顺序用于路径计算；OSM 地点统一用普通点展示。
        visits = {m['placeId'] for g in groups for m in g['members'] if m.get('orderPurpose') == 'visit'}
        for bucket, component in [('regions', 'polygon'), ('routes', 'route'), ('places', 'point-marker')]:
            key = {'regions': 'regionIds', 'routes': 'routeIds', 'places': 'placeIds'}[bucket]
            for entity in spec['entities'][bucket]:
                if entity['id'] not in scope.get(key, []):
                    continue
                if entity.get('properties', {}).get('geometryEndpoint') or bucket == 'places' and entity['id'] in visits:
                    continue
                selected = 'geographic-line' if entity.get('geographicFeature') else component
                nodes.append({'id': scope['id'] + '-display-' + entity['id'], 'componentId': selected,
                              'binding': {'source': bucket, key: [entity['id']]},
                              'actions': [] if selected == 'route' else [{'type': 'select-element', 'target': 'self'}]})
        for group in groups:
            if any(m.get('orderPurpose') == 'visit' for m in group['members']):
                nodes.append({'id': scope['id'] + '-visits-' + group['id'], 'componentId': 'common-marker',
                              'binding': {'source': 'group.members', 'groupId': group['id']},
                              'actions': [{'type': 'select-element', 'target': 'self'}]})
        boundaries = [region for region in spec['entities']['regions'] if region['id'] in scope.get('regionIds', [])
                      and region.get('inferred') and region.get('relations', {}).get('routeIds')]
        for node in nodes:
            route_ids = node['binding'].get('routeIds', [])
            region = next((region for region in boundaries
                           if set(route_ids) & set(region['relations']['routeIds'])), None)
            if region:
                node['presentation'] = {'boundaryRegionId': region['id']}
        if boundaries:
            plan['colorStrategy'] = {'fillOpacity': 0.14}
        # 一个边界且没有其他对象时才聚焦该面，混合结果须完整进入视野。
        if len(boundaries) == 1 and len(scope.get('regionIds', [])) == 1 and not scope.get('placeIds'):
            related = set(boundaries[0]['relations']['routeIds'])
            if set(scope.get('routeIds', [])) <= related:
                view['viewportIntent'] = {'strategy': 'fit-region', 'focusId': boundaries[0]['id']}
        # Alternative paths are peers. A flat route list avoids repeating the
        # same endpoints under every candidate in a relation tree.
        if len(groups) > 1 or any(r.get('properties', {}).get('routeFamily') for r in spec['entities']['routes']
               if r['id'] in scope.get('routeIds', [])):
            view['ui'] = copy.deepcopy(template['ui'])
            view['ui']['sections'][1:2] = [
                {'id': 'routes', 'componentId': 'semi.list', 'binding': {'source': 'view.routes'},
                 'actions': ['select-element'], 'selectedBy': 'model'},
                {'id': 'places', 'componentId': 'semi.list', 'binding': {'source': 'view.stops'},
                 'actions': ['select-element'], 'selectedBy': 'model'}]
        # Inline reading requires a summary for every group in this view.
        # Route/stop lists alone do not expose the grouping and its description.
        if len(groups) > 1:
            view['ui']['sections'].insert(1, {
                'id': 'groups', 'componentId': 'semi.list',
                'binding': {'source': 'view.groups'}, 'actions': [],
                'selectedBy': 'model'})
        view['componentNodes'] = nodes
        plan['views'][scope['id']] = view
        plan['organization']['viewPurposes'][scope['id']] = {
            'reason': '展示该视图内查询得到的点、线、面及其关联。',
            'evidenceRefs': ['view-selection'] if multi else []}
        # 同屏多线路是显式阅读范围，不从线路数量推导额外子视图。
        for group in groups:
            if group.get('kind') == 'route' and not overview:
                plan['organization'].setdefault('readingScopes', {})[group['id']] = {
                    'mode': 'inline', 'viewId': scope['id'], 'reason': '按整合参数在该视图完整展示这条路线。'}
    return plan
