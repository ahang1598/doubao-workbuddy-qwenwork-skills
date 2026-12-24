"""将 OSM 点线面转换为 revision 3 MapSpec，不推断访问顺序。"""
import math
from display import feature_name, named_label
from shapely.geometry import LineString, Polygon, MultiPolygon, mapping
from shapely.ops import linemerge


def coordinates(points):
    result = []
    for point in points:
        if not isinstance(point, dict):
            raise ValueError('几何坐标不完整，请使用 out geom')
        lon, lat = point.get('lon'), point.get('lat')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (lon, lat)):
            raise ValueError('坐标无效')
        if not (-180 <= lon <= 180 and -85 <= lat <= 85):
            raise ValueError('坐标超出地图范围')
        result.append([lon, lat])
    return result


def area_tags(tags):
    if tags.get('area') == 'no':
        return False
    return (tags.get('area') == 'yes' or tags.get('building', 'no') != 'no'
            or 'landuse' in tags or 'leisure' in tags
            or tags.get('tourism') in {'zoo', 'theme_park', 'museum'}
            or tags.get('amenity') == 'place_of_worship'
            or tags.get('natural') in {'water', 'wood', 'scrub', 'wetland', 'heath', 'beach', 'sand', 'grassland', 'bare_rock', 'glacier'}
            or tags.get('waterway') == 'riverbank')


def member_lines(element, ways):
    lines = []
    for member in element.get('members', []):
        if member.get('type') != 'way':
            if member.get('type') == 'relation':
                raise ValueError('嵌套 relation 尚不支持')
            continue
        source = member if 'geometry' in member else ways.get(member.get('ref'), {})
        coords = coordinates(source.get('geometry', []))
        if len(coords) < 2:
            raise ValueError('relation 成员缺少完整几何')
        lines.append((member.get('role', ''), coords))
    if not lines:
        raise ValueError('relation 没有可用成员线')
    return lines


def polygon_geometry(element, ways):
    """按成员端点拼环并归属内洞，不跨越缺口补造原生面。"""
    rings = {'outer': [], 'inner': []}
    for role, coords in member_lines(element, ways):
        if role not in {'', 'outer', 'inner'}:
            raise ValueError('面成员角色无法识别')
        rings[role or 'outer'].append(LineString(coords))
    polygons = {}
    for role, lines in rings.items():
        merged = linemerge(lines) if lines else None
        parts = [] if merged is None else ([merged] if merged.geom_type == 'LineString' else list(merged.geoms))
        if any(not part.is_ring for part in parts):
            raise ValueError('面成员未闭合')
        polygons[role] = [Polygon(part.coords) for part in parts]
    if not polygons['outer']:
        raise ValueError('面缺少外环')
    holes = [[] for _ in polygons['outer']]
    for inner in polygons['inner']:
        owners = [i for i, outer in enumerate(polygons['outer']) if outer.contains(inner)]
        if not owners:
            raise ValueError('内环不在外环中')
        owner = min(owners, key=lambda i: polygons['outer'][i].area)
        holes[owner].append(list(inner.exterior.coords))
    result = [Polygon(outer.exterior.coords, holes[i]) for i, outer in enumerate(polygons['outer'])]
    geometry = result[0] if len(result) == 1 else MultiPolygon(result)
    if geometry.is_empty or not geometry.is_valid:
        raise ValueError('面几何无效')
    return mapping(geometry)


def merge_connected_lines(lines):
    """仅拼接端点完全重合的线段；分叉和断开的线段保持独立，不补线。"""
    if len(lines) < 2:
        return lines
    merged = linemerge([LineString(line) for line in lines])
    parts = [merged] if merged.geom_type == 'LineString' else list(merged.geoms)
    return [[list(point) for point in part.coords] for part in parts]


def convert(response, title, group_rules, merge_route_segments=False):
    data = response['data']
    result = data['result']
    elements = result['elements']
    ways = {e['id']: e for e in elements if e.get('type') == 'way'}
    spec = {
        'contractRevision': 3, 'specVersion': '2.0', 'id': 'osm-map', 'title': title,
        'coordinateSystem': {'GCJ02': 'GCJ-02', 'WGS84': 'WGS84'}[data['output_coordinate_system']],
        'sources': [{'id': 'osm', 'provider': 'api', 'title': 'OpenStreetMap',
                     'url': 'https://www.openstreetmap.org/copyright', 'publisher': 'OpenStreetMap contributors',
                     'dataTimestamp': result.get('osm3s', {}).get('timestamp_osm_base'), 'license': 'ODbL'}],
        'entities': {'places': [], 'routes': [], 'regions': []}, 'groups': [],
        'views': [{'id': 'all', 'kind': 'overview', 'title': title, 'placeIds': [], 'routeIds': [], 'regionIds': [], 'groupIds': []}],
        'task': {'purpose': 'thematic', 'evidence': [], 'primaryContent': []},
    }
    skipped, tags_by_id, seen = [], {}, set()
    for element in elements:
        kind, osm_id = element.get('type'), element.get('id')
        key = f'osm-{kind}-{osm_id}'
        if key in seen:
            continue
        seen.add(key)
        tags = element.get('tags', {})
        # 递归返回的无标签节点/成员用于组装，不作为独立展示对象。
        if not tags:
            continue
        common = {'id': key, 'name': feature_name(tags, kind),
                  'sourceRefs': ['osm'], 'properties': {'osmType': kind, 'osmId': str(osm_id), 'tags': tags}}
        try:
            if kind == 'node':
                entity = {**common, 'position': coordinates([element])[0]}
                if not named_label(tags):
                    entity['properties']['optionalUnnamed'] = True
                bucket = 'places'
            elif kind == 'relation' and tags.get('type') in {'multipolygon', 'boundary'}:
                entity = {**common, 'areaRole': 'boundary', 'geometry': polygon_geometry(element, ways)}
                bucket = 'regions'
            elif kind == 'way' and area_tags(tags):
                coords = coordinates(element.get('geometry', []))
                if len(coords) < 4 or coords[0] != coords[-1]:
                    raise ValueError('面 way 缺少闭合几何')
                polygon = Polygon(coords)
                if not polygon.is_valid or polygon.is_empty:
                    raise ValueError('面 way 无效')
                entity = {**common, 'areaRole': 'boundary', 'geometry': mapping(polygon)}
                bucket = 'regions'
            else:
                if kind == 'way':
                    lines = [coordinates(element.get('geometry', []))]
                elif kind == 'relation' and tags.get('type') in {'route', 'waterway'}:
                    lines = [coords for _, coords in member_lines(element, ways)]
                else:
                    raise ValueError('不支持的要素类型')
                if any(len(line) < 2 for line in lines):
                    raise ValueError('线缺少完整几何，请使用 out geom')
                if merge_route_segments:
                    lines = merge_connected_lines(lines)
                entity = {**common, 'mode': 'none', 'relation': 'connection', 'memberIds': [],
                          'geometry': {'type': 'LineString' if len(lines) == 1 else 'MultiLineString',
                                       'coordinates': lines[0] if len(lines) == 1 else lines,
                                       'status': 'supplied', 'derivation': 'osm', 'sourceRefs': ['osm']}}
                feature = ('river' if tags.get('waterway') else 'mountain' if tags.get('natural') in {'ridge', 'arete'}
                           else 'boundary' if tags.get('boundary') else None)
                if feature:
                    entity['geographicFeature'] = feature
                else:
                    # 普通道路按协议关联真实几何端点；端点不代表 POI 或访问顺序。
                    group = {'id': key + '-geometry', 'kind': 'network', 'title': common['name'], 'members': [], 'routeIds': [key]}
                    for i, line in enumerate(lines):
                        for end, position in enumerate([line[0], line[-1]]):
                            pid = f'{key}-endpoint-{i}-{end}'
                            mid = pid + '-member'
                            spec['entities']['places'].append({'id': pid, 'name': f'{common["name"]} 几何端点 {i + 1}-{end + 1}', 'position': position, 'sourceRefs': ['osm'], 'properties': {'geometryEndpoint': True}})
                            group['members'].append({'id': mid, 'placeId': pid, 'role': 'poi', 'roleLabel': 'reference', 'routeIds': [key]})
                            entity['memberIds'].append(mid)
                    spec['groups'].append(group)
                if kind == 'relation':
                    entity['properties']['memberWayIds'] = [str(m['ref']) for m in element.get('members', []) if m.get('type') == 'way']
                bucket = 'routes'
            spec['entities'][bucket].append(entity)
            spec['views'][0][{'places': 'placeIds', 'routes': 'routeIds', 'regions': 'regionIds'}[bucket]].append(key)
            spec['task']['primaryContent'].append({'kind': {'places': 'place', 'routes': 'route', 'regions': 'region'}[bucket], 'id': key})
            tags_by_id[key] = tags
        except (ValueError, TypeError, KeyError) as error:
            skipped.append({'id': key, 'reason': str(error)})
    for rule in group_rules:
        matching = {key for key, tags in tags_by_id.items() if all(tags.get(k) == v for k, v in rule['match'].items())}
        group = {'id': 'tag-' + rule['id'], 'kind': 'collection', 'title': rule['name'], 'members': [], 'routeIds': [], 'regionIds': []}
        for place in spec['entities']['places']:
            if place['id'] in matching:
                group['members'].append({'id': group['id'] + '-' + place['id'], 'placeId': place['id'], 'role': 'poi', 'roleLabel': 'reference', 'routeIds': []})
        group['routeIds'] = [e['id'] for e in spec['entities']['routes'] if e['id'] in matching]
        group['regionIds'] = [e['id'] for e in spec['entities']['regions'] if e['id'] in matching]
        if matching:
            spec['groups'].append(group)
            spec['views'][0]['groupIds'].append(group['id'])
    return spec, skipped
