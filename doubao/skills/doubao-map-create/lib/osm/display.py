"""Normalize OSM display identities without inventing named itineraries."""
import copy
import re


def named_label(tags):
    for key in ('name:zh', 'name', 'name:en', 'official_name', 'short_name', 'alt_name', 'ref'):
        value = tags.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for key, value in sorted(tags.items()):
        if key.startswith('name:') and isinstance(value, str) and value.strip():
            return value.strip()
    return None


def feature_name(tags, kind='way'):
    return named_label(tags) or ({'path': '步道', 'footway': '人行步道', 'steps': '台阶步道',
             'track': '山野道路', 'pedestrian': '步行道路'}.get(tags.get('highway'))
            or {'peak': '山峰', 'ridge': '山脊', 'water': '水域'}.get(tags.get('natural'))
            or {'viewpoint': '观景点', 'attraction': '景点', 'camp_site': '营地'}.get(tags.get('tourism'))
            or ('道路' if tags.get('highway') else '河流' if tags.get('waterway')
                else '地点' if kind == 'node' else '地理要素'))


def select_target_routes(spec, selectors):
    """Explicit selections only; a name filter in arbitrary QL is not intent."""
    if selectors is None:
        return spec
    if not isinstance(selectors, list) or not selectors:
        raise ValueError('targetRoutes 应为非空数组，项为 {"name":"道路名"} 或 {"osm_type":"way","osm_id":123}')
    spec = copy.deepcopy(spec)
    for selector in selectors:
        if not isinstance(selector, dict) or not (
            set(selector) == {'name'} and isinstance(selector['name'], str) and selector['name'].strip()
            or set(selector) == {'osm_type', 'osm_id'} and selector['osm_type'] in {'way', 'relation'}
               and str(selector['osm_id']).isdigit() and int(selector['osm_id']) > 0):
            raise ValueError('targetRoutes 项须为名称或 OSM 类型与 ID，不支持模糊匹配')
        matches = []
        for route in spec['entities']['routes']:
            props = route.get('properties', {})
            if props.get('segments'):
                continue  # Already aggregated context cannot safely recover original entity references.
            if ('name' in selector and route['name'] == selector['name'] or
                'osm_id' in selector and props.get('osmType') == selector['osm_type']
                and str(props.get('osmId')) == str(selector['osm_id'])):
                matches.append(route)
        if not matches:
            raise ValueError(f'目标道路未匹配：{selector}；请使用未合并的原始查询结果，核对名称或 OSM ID')
        key = 'name:' + selector['name'] if 'name' in selector else f"{selector['osm_type']}:{selector['osm_id']}"
        for route in matches:
            props = route.setdefault('properties', {})
            if props.get('osmTargetKey') and props['osmTargetKey'] != key:
                raise ValueError('目标道路选择重复，请避免名称和 ID 重叠选择')
            props.update(osmDisplayRole='target', osmTargetKey=key)
    return spec


def normalize_display(spec, entity_map=None):
    """A network is one layer per path type, not hundreds of route recommendations.

    Preserve every segment and provenance. Relation membership is the only reason
    to omit duplicate member ways; geographic proximity never implies membership.
    """
    spec = copy.deepcopy(spec)
    for bucket in spec['entities'].values():
        for entity in bucket:
            props = entity.get('properties', {})
            if re.fullmatch(r'OSM (node|way|relation) .+', entity.get('name', '')):
                entity['name'] = feature_name(props.get('tags', {}), props.get('osmType'))
    routes = spec['entities']['routes']
    if entity_map is not None:
        entity_map.update({r['id']: r['id'] for r in routes})
    covered = {str(w) for r in routes for w in r.get('properties', {}).get('memberWayIds', [])}
    highway = [r for r in routes if r.get('properties', {}).get('osmType') == 'way'
               and r.get('properties', {}).get('tags', {}).get('highway')]
    primary = [r for r in routes if r.get('properties', {}).get('routeFamily')
               or r.get('properties', {}).get('osmDisplayRole') == 'target'
               or r.get('properties', {}).get('tags', {}).get('type') == 'route']
    if len(highway) <= 1 and not primary:
        return prioritize_targets(spec)
    groups, remap, retained = {}, {}, []
    for route in routes:
        if route not in highway:
            retained.append(route)
            continue
        props = route['properties']
        # Exact member-way duplicates belong to the existing relation route.
        if str(props.get('osmId')) in covered:
            owner = next(r for r in routes if str(props['osmId']) in
                         {str(w) for w in r.get('properties', {}).get('memberWayIds', [])})
            remap[route['id']] = owner['id']
            owner['memberIds'] = list(dict.fromkeys(owner['memberIds'] + route['memberIds']))
            continue
        target = props.get('osmDisplayRole') == 'target'
        label = route['name'] if target else feature_name({'highway': props['tags']['highway']})
        group_key = ('target', props['osmTargetKey']) if target else ('context', label)
        if group_key not in groups:
            layer = copy.deepcopy(route)
            layer['name'] = label if target else label + '路网' if label != '道路' else '周边道路'
            layer['memberIds'] = []
            layer['geometry'] = {'type': 'MultiLineString', 'coordinates': [],
                                 'status': 'supplied', 'derivation': 'osm', 'sourceRefs': route.get('sourceRefs', [])}
            layer['properties'] = {'osmDisplayRole': 'target' if target else 'context', 'segments': [],
                **({'osmTargetKey': props['osmTargetKey']} if target else {}),
                **({'description': props['description']} if target and props.get('description') else
                   {} if target else {'description': f'该区域内的{label}和支路，仅供空间参考。'})}
            groups[group_key] = layer
            retained.append(layer)
        layer = groups[group_key]
        remap[route['id']] = layer['id']
        layer['memberIds'].extend(route['memberIds'])
        layer['sourceRefs'] = list(dict.fromkeys(layer['sourceRefs'] + route.get('sourceRefs', [])))
        geometry = route['geometry']
        layer['geometry']['coordinates'].extend([geometry['coordinates']] if geometry['type'] == 'LineString' else geometry['coordinates'])
        layer['properties']['segments'].append({'name': route['name'], **props})
    if not remap:
        return prioritize_targets(spec)
    if entity_map is not None:
        entity_map.update(remap)
    for group in spec['groups']:
        group['routeIds'] = list(dict.fromkeys(remap.get(r, r) for r in group['routeIds']))
        for member in group['members']:
            member['routeIds'] = list(dict.fromkeys(remap.get(r, r) for r in member.get('routeIds', [])))
    for view in spec['views']:
        view['routeIds'] = list(dict.fromkeys(remap.get(r, r) for r in view.get('routeIds', [])))
    for region in spec['entities']['regions']:
        if 'routeIds' in region.get('relations', {}):
            region['relations']['routeIds'] = list(dict.fromkeys(remap.get(r, r) for r in region['relations']['routeIds']))
    content, seen = [], set()
    for item in spec['task']['primaryContent']:
        item = dict(item)
        if item['kind'] == 'route':
            item['id'] = remap.get(item['id'], item['id'])
        key = (item['kind'], item['id'])
        if key not in seen:
            seen.add(key)
            content.append(item)
    spec['task']['primaryContent'] = content
    spec['entities']['routes'] = sorted(retained, key=lambda r: r.get('properties', {}).get('osmDisplayRole') == 'context')
    return prioritize_targets(spec)


def prioritize_targets(spec):
    context = {r['id'] for r in spec['entities']['routes']
               if r.get('properties', {}).get('osmDisplayRole') == 'context'}
    spec['entities']['routes'].sort(key=lambda r: r['id'] in context)
    for scope in [*spec['views'], *spec['groups']]:
        scope['routeIds'].sort(key=lambda rid: rid in context)
    return spec
