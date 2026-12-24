"""Missing OSM names request context before map_mark coordinate recovery."""
import hashlib
import json
import math
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from places import candidates
from coordinates import to_wgs84

NEXT = '向原地点对象补充 fallback.administrative_context（行政区划）和 fallback.description（地点简述），保留 name 后重试。'


def validate_fallback(item):
    f = item['fallback']
    if (not item.get('name') or item.get('kind', 'point') != 'point' or 'osm_id' in item
            or not isinstance(f, dict)
            or set(f) != {'administrative_context', 'description'}):
        raise ValueError('fallback 仅用于名称地点，须含 administrative_context 和 description，不与 osm_id 或 road 同用')
    for field in ('administrative_context', 'description'):
        if not isinstance(f.get(field), str) or not f[field].strip() or len(f[field]) > 2000:
            raise ValueError('fallback.' + field + ' 须为 1–2000 字符的非空文本')


def lookup_mapmark(item, bbox, directory):
    """The bridge persists asynchronous task identity; retries poll that task."""
    directory.mkdir(parents=True, exist_ok=True)
    request = {'name': item['name'], **item['fallback']}
    request_file = directory / 'request.json'
    request_file.write_text(json.dumps(request, ensure_ascii=False), encoding='utf-8')
    bridge = Path(__file__).resolve().parents[1] / 'mapmark-place.mjs'
    run = subprocess.run(['node', str(bridge), str(request_file), str(directory)],
                         capture_output=True, text=True, timeout=55)
    if run.returncode:
        raise ValueError('map_mark 请求失败：' + run.stderr[-500:])
    result = json.loads(run.stdout)
    if result.get('status') != 'completed':
        return None, result
    points = result.get('points', [])
    # One request names one place. Do not choose the first of several matches.
    if len(points) != 1:
        return None, {'status': 'mapmark_ambiguous' if points else 'mapmark_not_found', 'candidates': points}
    point = points[0]
    coord = [point.get('longitude'), point.get('latitude')]
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in coord) or not (-180 <= coord[0] <= 180 and -85 <= coord[1] <= 85):
        return None, {'status': 'mapmark_invalid_coordinates'}
    position = to_wgs84(coord)
    if not (bbox[1] <= position[0] <= bbox[3] and bbox[0] <= position[1] <= bbox[2]):
        return None, {'status': 'mapmark_outside_bbox', 'candidate': point, 'next': '核对行政区划和 bbox，不自动使用范围外同名地点。'}
    return {'position': position, 'name': point['name'], 'provider': 'map_mark',
            'originalCoordinateSystem': 'GCJ-02', 'originalPosition': coord,
            'poiId': point.get('poi_id'), 'address': point.get('address'),
            'category': point.get('amap_type_name') or point.get('type_name'),
            'administrativeContext': item['fallback']['administrative_context'],
            'description': item['fallback']['description']}, {'status': 'mapmark_resolved', 'candidate': point}


def resolve_missing(response, items, bbox, directory, mapmark=lookup_mapmark):
    """Exact ambiguity stays with OSM. Only missing names may use map_mark."""
    if not bbox:
        return []
    elements = response['data']['result']['elements']
    locks = {}
    locks_guard = Lock()
    def resolve_one(pair):
        index, item = pair
        if item.get('kind', 'point') != 'point' or not item.get('name') or candidates(elements, item) or 'osm_id' in item:
            return None
        entry = {'index': index, 'name': item['name'], 'status': 'needs_place_context',
                 'required': ['fallback.administrative_context', 'fallback.description'], 'next': NEXT}
        if item.get('fallback'):
            validate_fallback(item)
            request = {'name': item['name'], **item['fallback']}
            key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()[:20]
            try:
                with locks_guard:
                    request_lock = locks.setdefault(key, Lock())
                with request_lock:
                    external, state = mapmark(item, bbox, directory / ('mapmark-' + key))
                entry = {'index': index, 'name': item['name'], **state}
                if external:
                    item['_resolved_external'] = external
                elif 'next' not in entry:
                    entry['next'] = '核对返回诊断及地点上下文，保留已成功获取的路线。'
            except (ValueError, subprocess.SubprocessError) as error:
                entry.update(status='mapmark_request_failed', error=str(error),
                             next='定位请求失败，使用相同参数和输出目录重试；不代表地点不存在。')
        return entry
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [entry for entry in pool.map(resolve_one, enumerate(items)) if entry is not None]


def apply_resolution_summary(summary, resolution):
    summary['placeResolution'] = resolution
    pending = [d for d in resolution if d['status'] != 'mapmark_resolved']
    if pending:
        summary['status'] = 'needs_place_context' if any(d['status'] == 'needs_place_context' for d in pending) else 'needs_place_resolution'
        summary['next'] = pending[0]['next']
    return summary


def omit_unresolved_intermediates(targets, resolution):
    """Only empty/expired coordinate lookups may omit optional interior visits."""
    ignored = {(e['route_index'], e['via_index']) for e in resolution
               if e.get('status') in {'mapmark_not_found', 'mapmark_timeout'}
               and 0 < e.get('via_index', 0) < len(targets[e['route_index']].get('via', [])) - 1}
    for index, target in enumerate(targets):
        if 'via' in target:
            target['via'] = [p for j, p in enumerate(target['via']) if (index, j) not in ignored]
    resolution[:] = [e for e in resolution if (e.get('route_index'), e.get('via_index')) not in ignored]
    return bool(ignored)
