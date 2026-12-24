"""Bounded business summaries; never print route coordinates."""
import math


def positions(value):
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and all(type(n) in (int, float) and math.isfinite(n) for n in value[:2]):
            yield value[:2]
        else:
            for item in value:
                yield from positions(item)


def bounds(spec):
    points = []
    for bucket in spec['entities'].values():
        for e in bucket:
            points.extend(positions(e.get('position', [])))
            points.extend(positions(e.get('geometry', {}).get('coordinates', [])))
    if not points:
        return None
    return [round(min(p[1] for p in points), 6), round(min(p[0] for p in points), 6),
            round(max(p[1] for p in points), 6), round(max(p[0] for p in points), 6)]


def brief(spec, limit=8):
    entities = {}
    for kind, items in spec['entities'].items():
        visible = [e for e in items if not e.get('properties', {}).get('geometryEndpoint')]
        entities[kind] = {'count': len(visible), 'items': [
            {'name': e.get('name'), 'osm_type': e.get('properties', {}).get('osmType'),
             'osm_id': e.get('properties', {}).get('osmId'),
             'geometry_type': e.get('geometry', {}).get('type', 'Point'),
             'geometry_status': e.get('geometry', {}).get('status')}
            for e in visible[:limit]], 'omitted': max(0, len(visible)-limit)}
    return {'bbox': bounds(spec), 'objects': entities}


def route_corridor(spec, meters):
    from pyproj import CRS, Transformer
    from shapely.geometry import shape, Point
    from shapely.ops import transform, unary_union
    if spec['coordinateSystem'] != 'WGS84':
        raise ValueError('--along-result 需要 WGS84 查询结果，不能使用已转换的绘图数据')
    routes = [r for r in spec['entities']['routes']
              if r.get('properties', {}).get('osmDisplayRole') != 'context']
    lines = [shape(r['geometry']) for r in routes
             if r.get('geometry', {}).get('type') in ('LineString', 'MultiLineString')]
    if not lines:
        raise ValueError('--along-result 没有可用的目标线路几何')
    line = unary_union(lines)
    west, south, east, north = line.bounds
    if east-west > 10 or north-south > 10:
        raise ValueError('沿线补点范围过大，请按单条路线分别查询')
    crs = CRS.from_proj4(f'+proj=aeqd +lat_0={(south+north)/2} +lon_0={(west+east)/2} +datum=WGS84 +units=m')
    forward = Transformer.from_crs('EPSG:4326', crs, always_xy=True).transform
    backward = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True).transform
    metric = transform(forward, line)
    w, s, e, n = transform(backward, metric.buffer(meters)).bounds
    return [max(-85, s), max(-180, w), min(85, n), min(180, e)], lambda p: metric.distance(transform(forward, Point(p))) <= meters
