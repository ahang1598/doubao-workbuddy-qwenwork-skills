"""只定位显式请求的 OSM 地点；道路几何不作为同名 POI。"""
import json
import hashlib
import math
import re
from shapely.geometry import Point, Polygon, shape
from convert import area_tags, coordinates, polygon_geometry
from display import named_label


def element_names(element):
    tags = element.get('tags', {})
    return {value.strip() for key in ('name', 'name:zh', 'alt_name', 'short_name', 'official_name')
            for value in tags.get(key, '').split(';') if value.strip()}


def validate_bbox(bbox):
    if (not isinstance(bbox, (list, tuple)) or len(bbox) != 4
            or any(type(v) not in (float, int) or not math.isfinite(v) for v in bbox)
            or not (-85 <= bbox[0] < bbox[2] <= 85 and -180 <= bbox[1] < bbox[3] <= 180)):
        raise ValueError('--bbox 应为有效的 WGS84 南 西 北 东四个坐标')


def normalize_osm_id(value, field='osm_id'):
    if isinstance(value, str) and re.fullmatch(r'[0-9]{1,20}', value):
        value = int(value)
    if type(value) is not int or value <= 0:
        raise ValueError(f'{field} 应为正整数或纯数字字符串，例如 20107054 或 "20107054"；不接受小数、布尔值或 URL')
    return value


def validate_place(item, allow_road=False, allow_tags=False):
    if not isinstance(item, dict):
        raise ValueError('地点须为含 name 或 tags 的对象')
    allowed = {'name', 'aliases', 'osm_id', 'osm_type', 'fallback'}
    if allow_road:
        allowed.add('kind')
    if allow_tags:
        allowed.add('tags')
    if set(item) - allowed:
        raise ValueError('不支持的地点字段：' + ', '.join(sorted(set(item) - allowed)) + '；地点由 OSM 定位，不接受手填坐标')
    if 'fallback' in item:
        from place_resolution import validate_fallback
        validate_fallback(item)
    tags = item.get('tags')
    if tags is not None:
        if (not allow_tags or not isinstance(tags, dict) or not tags
                or any(not isinstance(k, str) or not k.strip() or not isinstance(v, str) or not v.strip()
                       for k, v in tags.items())):
            raise ValueError('tags 应为非空字符串键值对象')
    if 'name' in item and (not isinstance(item['name'], str) or not item['name'].strip()):
        raise ValueError('name 必须为非空字符串')
    if not item.get('name') and not tags:
        raise ValueError('地点须提供 name 或 tags')
    if not isinstance(item.get('aliases', []), list) or any(not isinstance(a, str) or not a.strip() for a in item.get('aliases', [])):
        raise ValueError('aliases 应为非空名称数组')
    if 'aliases' in item and not item.get('name'):
        raise ValueError('aliases 需要 name')
    if 'osm_id' in item:
        item['osm_id'] = normalize_osm_id(item['osm_id'])
    if item.get('osm_type', 'node') not in {'node', 'way', 'relation'}:
        raise ValueError('osm_type 仅支持 node、way 或 relation')
    if item.get('kind', 'point') not in {'point', 'road'}:
        raise ValueError('kind 必须为 point 或 road')


def is_place(element):
    tags = element.get('tags', {})
    return (element.get('type') == 'node' or
            element.get('type') == 'way' and area_tags(tags) or
            element.get('type') == 'relation' and tags.get('type') == 'multipolygon' and area_tags(tags))


def candidates(elements, item):
    wanted = {item.get('name', ''), *item.get('aliases', [])} - {''}
    unique = {(e['type'], e['id']): e for e in elements if is_place(e)}
    result = []
    for e in unique.values():
        if 'osm_id' in item:
            if (e['type'], e['id']) != (item.get('osm_type', 'node'), item['osm_id']):
                continue
        elif wanted and not element_names(e) & wanted:
            continue
        if not all(e.get('tags', {}).get(k) == v for k, v in item.get('tags', {}).items()):
            continue
        result.append(e)
    return result


def match_place(elements, item):
    found = candidates(elements, item)
    if len(found) != 1:
        return None, 'point_ambiguous' if found else 'point_not_found'
    return found[0], None


def place_position(element, elements):
    if element['type'] == 'node':
        return coordinates([element])[0]
    if element['type'] == 'way':
        coords = coordinates(element.get('geometry', []))
        if len(coords) < 4 or coords[0] != coords[-1]:
            raise ValueError('地点面缺少闭合几何')
        area = Polygon(coords)
    else:
        area = shape(polygon_geometry(element, {e['id']: e for e in elements if e['type'] == 'way'}))
    if area.is_empty or not area.is_valid:
        raise ValueError('地点面无效')
    # 面地点保存 OSM 身份，展示锚点由面内代表点确定，不冒充独立 OSM node。
    return list(area.representative_point().coords[0])


def places_query(items, bbox):
    validate_bbox(bbox)
    if not isinstance(items, list) or not items:
        raise ValueError('--places 应为非空地点名称/标签对象数组')
    bounds = '(' + ','.join(str(v) for v in bbox) + ')'
    queries = []
    for item in items:
        validate_place(item, allow_tags=True)
        tags = ''.join('[' + json.dumps(k) + '=' + json.dumps(v, ensure_ascii=False) + ']'
                       for k, v in item.get('tags', {}).items())
        if 'osm_id' in item:
            queries.append(f'{item.get("osm_type", "node")}({item["osm_id"]}){tags}{bounds};')
        elif item.get('name'):
            pattern = json.dumps('(^|;)(' + '|'.join(re.escape(n) for n in [item['name'], *item.get('aliases', [])]) + ')(;|$)', ensure_ascii=False)
            for tag in ('name', 'name:zh', 'alt_name', 'short_name', 'official_name'):
                queries.append(f'nwr["{tag}"~{pattern}]{tags}{bounds};')
        else:
            queries.append(f'nwr{tags}{bounds};')
    return '[out:json][timeout:20];(' + ''.join(queries) + ');out geom;'


def add_places(spec, response, items, source_id='osm-places', within_regions=False, near_route=None):
    """保留独立点面；显式区域内查询才过滤，包含关系仍按真实几何记录。"""
    elements = response['data']['result']['elements']
    areas = [(region, shape(region['geometry'])) for region in spec['entities']['regions']]
    if within_regions and not areas:
        return [{'index': i, 'name': item.get('name') or json.dumps(item.get('tags'), ensure_ascii=False),
                 'reason': 'region_unavailable'} for i, item in enumerate(items)]
    missing = []
    existing = {place['id']: place for place in spec['entities']['places']}
    for index, item in enumerate(items):
        external = item.get('_resolved_external')
        if external:
            position = external['position']
            owners = [region for region, area in areas if area.covers(Point(position))]
            reason = ('point_outside_route' if near_route and not near_route(position) else
                      'point_outside_region' if within_regions and not owners else None)
            if reason:
                missing.append({'index': index, 'name': item['name'], 'reason': reason})
                continue
            pid = 'mapmark-' + hashlib.sha256(json.dumps([external.get('poiId'), external['name'], position]).encode()).hexdigest()[:16]
            if not any(source['id'] == 'map-mark' for source in spec['sources']):
                spec['sources'].append({'id': 'map-mark', 'provider': 'api', 'title': 'map_mark 地点定位'})
            if pid not in existing:
                place = {'id': pid, 'name': external['name'], 'position': position,
                         'sourceRefs': ['map-mark'], 'properties': {'locationSource': external,
                         'positionDerivation': 'map-mark-gcj02-to-wgs84'}}
                spec['entities']['places'].append(place)
                existing[pid] = place
                spec['views'][0]['placeIds'].append(pid)
                spec['task']['primaryContent'].append({'kind': 'place', 'id': pid})
            for region in owners:
                refs = region.setdefault('relations', {}).setdefault('placeIds', [])
                if pid not in refs:
                    refs.append(pid)
            continue
        found = candidates(elements, item)
        label = item.get('name') or (f"{item.get('osm_type', 'node')}/{item['osm_id']}" if item.get('osm_id')
                                      else json.dumps(item['tags'], ensure_ascii=False, sort_keys=True))
        if near_route and found:
            nearby = []
            invalid = False
            for element in found:
                try:
                    if near_route(place_position(element, elements)):
                        nearby.append(element)
                except ValueError:
                    invalid = True
            if not nearby:
                missing.append({'index': index, 'name': label, 'reason': 'point_geometry_missing' if invalid else 'point_outside_route'})
                continue
            found = nearby
        if not found or (item.get('name') and len(found) > 1):
            diagnostic = {'index': index, 'name': label, 'reason': 'point_ambiguous' if found else 'point_not_found'}
            if found:
                diagnostic['candidates'] = [candidate_summary(e, elements) for e in found[:5]]
                diagnostic['candidate_count'] = len(found)
            missing.append(diagnostic)
            continue
        outside = 0
        for element in found:
            try:
                position = place_position(element, elements)
            except ValueError:
                missing.append({'index': index, 'name': label, 'reason': 'point_geometry_missing'})
                continue
            owners = [region for region, area in areas if area.covers(Point(position))]
            if within_regions and not owners:
                outside += 1
                continue
            prefix = 'osm' if element['type'] == 'node' else 'osm-place'
            pid = f'{prefix}-{element["type"]}-{element["id"]}'
            if pid not in existing:
                tags = element.get('tags', {})
                place = {'id': pid, 'name': tags.get('name') or tags.get('name:zh') or item.get('name') or pid,
                         'position': position, 'sourceRefs': [source_id],
                         'properties': {'osmType': element['type'], 'osmId': str(element['id']), 'tags': tags,
                                        'positionDerivation': 'osm-node' if element['type'] == 'node' else 'osm-area-interior'}}
                spec['entities']['places'].append(place)
                existing[pid] = place
                spec['views'][0]['placeIds'].append(pid)
                spec['task']['primaryContent'].append({'kind': 'place', 'id': pid})
            if item.get('tags') and not named_label(existing[pid]['properties'].get('tags', {})):
                existing[pid]['properties']['optionalUnnamed'] = True
            if item.get('osm_id') or item.get('name'):
                existing[pid]['properties'].pop('optionalUnnamed', None)
            for region in owners:
                refs = region.setdefault('relations', {}).setdefault('placeIds', [])
                if pid not in refs:
                    refs.append(pid)
        if outside == len(found):
            missing.append({'index': index, 'name': label, 'reason': 'point_outside_region'})
    return missing


def candidate_summary(element, elements):
    tags = element.get('tags', {})
    summary = {'name': tags.get('name') or tags.get('name:zh'),
               'osm_type': element['type'], 'osm_id': element['id'],
               'tags': {key: tags[key] for key in ('natural', 'place', 'tourism', 'leisure', 'amenity', 'entrance', 'boundary', 'admin_level') if key in tags}}
    try:
        summary['position'] = place_position(element, elements)
    except ValueError:
        summary['geometry_status'] = 'missing'
    return summary
