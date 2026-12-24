"""按明确分组或已有路线身份组织 OSM 总览与详情，保留完整几何。"""
import copy
from shapely.geometry import shape
from descriptions import combine


def organize_views(spec, automatic, diagnostics, overview_description=None):
    routes = {r['id']: r for r in spec['entities']['routes']}
    places = {p['id']: p for p in spec['entities']['places']}
    regions = {r['id']: r for r in spec['entities']['regions']}
    original_groups = list(spec['groups'])
    scopes = []
    for scope in spec['views']:
        # relation 的成员分段属于同一路线；原始道路网络不逐 way 拆图。
        families = {}
        for rid in scope['routeIds']:
            props = routes[rid].get('properties', {})
            if props.get('osmDisplayRole') == 'context':
                continue
            family = props.get('routeFamily')
            if family or props.get('tags', {}).get('type') == 'route':
                families.setdefault(family or rid, []).append(rid)
        if scope['id'] not in automatic or len(families) < 2:
            if scope['id'] in automatic and len(families) == 1:
                text = combine(*(routes[rid].get('properties', {}).get('description')
                                 for ids in families.values() for rid in ids))
                if text:
                    scope['summary'] = {'description': text}
            scopes.append(scope)
            continue
        independent = {rid for ids in families.values() for rid in ids}
        background = [rid for rid in scope['routeIds']
                      if routes[rid].get('properties', {}).get('osmDisplayRole') == 'context']
        used_places = set()
        for ids in families.values():
            group_places = {m['placeId'] for g in original_groups if set(ids) & set(g['routeIds']) for m in g['members']}
            selected = [pid for pid in scope['placeIds'] if pid in group_places]
            used_places.update(selected)
            route = routes[ids[0]]
            detail = {**copy.deepcopy(scope), 'id': f"{scope['id']}-route-{len(scopes)+1}",
                      'title': route.get('properties', {}).get('targetName') or route['name'],
                      'routeIds': [*ids, *background], 'placeIds': selected, 'regionIds': [], 'groupIds': []}
            detail.pop('summary', None)
            text = combine(*(routes[rid].get('properties', {}).get('description') for rid in ids))
            if text:
                detail['summary'] = {'description': text}
            scopes.append(detail)
        rest = {**copy.deepcopy(scope), 'title': scope['title'] + ' · 周边要素',
                'routeIds': [rid for rid in scope['routeIds'] if rid not in independent and rid not in background],
                'placeIds': [pid for pid in scope['placeIds'] if pid not in used_places
                             and not places[pid].get('properties', {}).get('geometryEndpoint')], 'groupIds': []}
        rest.pop('summary', None)
        if rest['routeIds'] or rest['placeIds'] or rest['regionIds']:
            scopes.append(rest)
    if len(scopes) == 1:
        scopes[0]['kind'] = 'overview'
        if overview_description and scopes[0]['id'] in automatic:
            scopes[0]['summary'] = {'description': overview_description}
        spec['views'] = scopes
        return

    used_positions = set()
    groups = []
    for index, scope in enumerate(scopes, 1):
        gid = f'osm-view-group-{index}'
        existing = next((g for g in original_groups if scope['groupIds'] == [g['id']]
                         and g['kind'] == 'route' and g['routeIds'] == scope['routeIds']), None)
        # 只聚合明确属于该阅读范围的业务地点，不从邻近距离猜测线路归属。
        visible = [pid for pid in scope['placeIds'] if not places[pid].get('properties', {}).get('geometryEndpoint')]
        anchors = [m['placeId'] for m in existing['members']] if existing else list(visible)
        for rid in scope['routeIds']:
            anchors.extend(m['placeId'] for g in original_groups if rid in g['routeIds'] for m in g['members'])
        anchor = next((pid for pid in anchors if tuple(places[pid]['position']) not in used_positions), None)
        if anchor is None:
            # 自然地理线和面没有成员地点时，使用真实几何上的代表位置作为显示锚点。
            objects = [routes[rid] for rid in scope['routeIds']] + [regions[rid] for rid in scope['regionIds']]
            for entity in objects:
                point = list(shape({k: entity['geometry'][k] for k in ('type', 'coordinates')}).representative_point().coords[0])
                if tuple(point) in used_positions:
                    continue
                anchor = gid + '-anchor'
                place = {'id': anchor, 'name': scope['title'], 'position': point,
                         'sourceRefs': entity.get('sourceRefs', []), 'properties': {'geometryEndpoint': True}}
                spec['entities']['places'].append(place)
                places[anchor] = place
                break
        if anchor is None:
            raise ValueError('分组缺少可区分的真实代表位置，请调整 --item.view 合并同址分组；不编造卡片坐标')
        used_positions.add(tuple(places[anchor]['position']))
        if places[anchor].get('properties', {}).get('geometryEndpoint'):
            original = places[anchor]
            anchor = gid + '-representative'
            places[anchor] = {**copy.deepcopy(original), 'id': anchor, 'name': scope['title']}
            spec['entities']['places'].append(places[anchor])
        members = list(dict.fromkeys([*visible, anchor]))
        if existing:
            # 有序途经成员及其证据引用保持原身份，不能复制成一套无序地点。
            gid = existing['id']
        group = {'id': gid, 'kind': 'collection', 'title': scope['title'],
                 'members': [{'id': f'{gid}-member-{i}', 'placeId': pid, 'role': 'poi', 'routeIds': [],
                              **({'roleLabel': 'reference'} if places[pid].get('properties', {}).get('geometryEndpoint') else {})}
                             for i, pid in enumerate(members)],
                 'routeIds': scope['routeIds'], 'regionIds': scope['regionIds'],
                 'representative': {'placeId': anchor, 'evidenceRef': gid + '-position'},
                 'summary': scope.get('summary', {})}
        if existing:
            group = {**group, 'kind': existing['kind'], 'members': existing['members']}
            existing.update(group)
        spec['task']['evidence'].append({'id': gid + '-position', 'origin': 'adopted-data',
                                       'reference': '使用本组已有真实地点或几何上的位置作为展示入口，不表示访问起点',
                                       'supports': ['representative-position'], 'objectIds': [gid]})
        groups.append(group)
        scope.update(kind='group-detail', groupId=gid, groupIds=[gid])
    spec['groups'].extend(g for g in groups if not any(old['id'] == g['id'] for old in original_groups))
    overview = {'id': 'osm-overview', 'kind': 'overview', 'title': spec['title'],
                'placeIds': [], 'routeIds': [], 'regionIds': [], 'groupIds': [g['id'] for g in groups]}
    if overview_description:
        overview['summary'] = {'description': overview_description}
    spec['views'] = [overview, *scopes]
    spec['task']['evidence'].append({'id': 'view-selection', 'origin': 'adopted-data',
                                   'reference': 'build_osm_map.py --views', 'supports': ['view-split'],
                                   'objectIds': [v['id'] for v in spec['views']]})
    for item in diagnostics:
        source = item['view']
        item['views'] = [v['id'] for v in scopes if v['id'] == source or v['id'].startswith(source + '-route-')]
        item['view'] = overview['id']
