#!/usr/bin/env python3
"""查询 OSM 并生成包含点线面及关联的标准结果，交给 build_osm_map.py 绘图。"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / 'lib' / 'osm'))
from convert import convert, area_tags
from presentation import boundary_response, add_metadata
from routing import validate_via, network_query, route_spec
from places import places_query, add_places
from place_resolution import omit_unresolved_intermediates, resolve_missing, apply_resolution_summary, NEXT as RESOLUTION_NEXT
from results import make_result, load_result
from query_summary import brief, route_corridor
from descriptions import attach_targets
from targets import validate_targets, target_specs, append_specs
from display import normalize_display
from range_recovery import recover_range, recover_network_range, network_recovery_improves

URL = 'https://content-map.bytedance.com/geo_data/query?index=doubao_visualization'
HEADERS = ['Content-Type: application/json']


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


class RequestError(ValueError):
    """接口失败，与空数据和转换失败分开报告。"""
    code = 'OSM_REQUEST_FAILED'
    next_step = '按请求诊断处理；网络、超时或服务失败不能用于判断 OSM 是否收录。'


class QuerySyntaxError(ValueError):
    """服务明确报告的 QL 解析错误，不猜测合法筛选条件的业务含义。"""
    code = 'OSM_QUERY_SYNTAX_ERROR'
    next_step = '修正服务诊断指出的 QL 语法后重试'


class NoGeometryError(ValueError):
    code = 'OSM_NO_DRAWABLE_GEOMETRY'
    next_step = '查询已命中要素，但没有可绘制几何；使用 out geom，并按 conversion-report.json 检查几何或要素类型。'


def check_query_error(message):
    if re.search(r'\b(?:parse|syntax|static) error\b', message, re.IGNORECASE):
        raise QuerySyntaxError(message)


def missing_guidance(missing):
    instructions = {
        'point_not_found': '当前名称、类型和范围未匹配地点；核对范围、名称或别名，不等于 OSM 未收录。',
        'point_ambiguous': '存在多个候选；结合地域、类型、别名或已知 OSM ID 消歧，不等于数据缺失。',
        'point_geometry_missing': '候选已找到但几何不可用；检查返回几何，不能用近似坐标代替。',
        'point_outside_route': '地点不在指定沿线距离内；核对需求或距离，不强行加入路线。',
        'point_outside_region': '地点已找到，但不在显式筛选区域内；核对区域范围，不等于未收录。',
        'region_unavailable': '未生成可用筛选区域；先修正区域查询或围面，不能静默取消筛选。',
    }
    return {item['reason']: instructions[item['reason']] for item in missing if item.get('reason') in instructions}


def query_api(body, directory, refresh):
    """缓存绑定完整请求与响应哈希，展示配置变化不重复请求。"""
    fingerprint = hashlib.sha256(json.dumps([URL, HEADERS, body], sort_keys=True).encode()).hexdigest()
    cached = directory / 'osm-response.json'
    receipt = directory / 'query-cache.json'
    if not refresh and cached.exists() and receipt.exists():
        saved = read_json(receipt)
        if saved.get('request') == fingerprint and saved.get('response') == hashlib.sha256(cached.read_bytes()).hexdigest():
            return read_json(cached), True
    command = ['curl', '-q', '--max-time', '45', '-sS', '-w', '\n%{http_code}', URL]
    for header in HEADERS:
        command.extend(['-H', header])
    command.extend(['--data-binary', '@-'])
    # 首次失败后仅对暂时性错误重试三次，语法和鉴权错误直接返回。
    for attempt in range(4):
        retryable = False
        try:
            run = subprocess.run(command, input=json.dumps(body), text=True, capture_output=True, timeout=50)
            payload, _, status_text = run.stdout.rpartition('\n')
            status = int(status_text) if status_text.isdigit() else 0
            retryable = run.returncode in {5, 6, 7, 18, 28, 35, 52, 55, 56, 92} or status == 429 or status >= 500
            if status >= 400:
                check_query_error(payload)
            if run.returncode or status != 200:
                raise RequestError(f'OSM HTTP {status}: {run.stderr[:300]} {payload[:300]}')
            response = json.loads(payload)
            validate_response(response, body['output_coordinate_system'])
            break
        except subprocess.TimeoutExpired:
            retryable = True
            error = RequestError('OSM 请求超时')
        except QuerySyntaxError:
            raise
        except ValueError as caught:
            error = caught if isinstance(caught, RequestError) else RequestError(str(caught))
        if not retryable or attempt == 3:
            raise error
        time.sleep(2 ** attempt)
    write_json(cached, response)
    write_json(receipt, {'request': fingerprint, 'response': hashlib.sha256(cached.read_bytes()).hexdigest()})
    return response, False


def validate_response(response, coordinate_system):
    if response.get('code') != 0:
        message = f'OSM API 错误：{response.get("code")} {response.get("msg")}'
        check_query_error(message)
        raise RequestError(message)
    data = response.get('data', {})
    if data.get('output_coordinate_system') != coordinate_system:
        raise RequestError('响应坐标系与请求不一致')
    result = data.get('result', {})
    if result.get('remark'):
        message = f'Overpass 返回诊断：{result["remark"]}'
        check_query_error(message)
        raise RequestError(message)
    if not isinstance(result.get('elements'), list):
        raise RequestError('OSM 响应缺少 elements 数组')


def add_boundary(spec, response, names, directory, max_gap):
    from polygonize import solve, export
    elements = [e for e in response['data']['result']['elements'] if e.get('tags', {}).get('name') in names]
    candidates, groups, backward, metadata = solve(elements, max_gap)
    metadata['expected_names'] = names
    metadata['missing_in_osm'] = sorted(set(names) - {group['name'] for group in groups})
    metadata['coordinate_system'] = 'WGS84'
    # 复用 V3 的文件输出，完整坐标不回显到模型上下文。
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        export(candidates, groups, backward, metadata, directory / 'polygon')
    features = read_json(directory / 'polygon' / 'result.geojson')['features']
    for i, feature in enumerate(features):
        key = f'boundary-{i}'
        if i == 0:
            spec['entities']['regions'].append({'id': key, 'name': spec['title'], 'areaRole': 'boundary',
                'inferred': True, 'geometry': feature['geometry'], 'sourceRefs': ['osm'],
                'relations': {'routeIds': [route['id'] for route in spec['entities']['routes']]},
                'properties': {'description': '根据边界道路推断的范围示意'}})
            spec['views'][0]['regionIds'].append(key)
            spec['task']['primaryContent'].append({'kind': 'region', 'id': key})
    best = candidates[0]
    return {'missing_roads': metadata['missing_in_osm'], 'uncovered_roads': best['missing_roads'],
            'area_km2': best['area_km2'], 'gap_km': best['gap_km'], 'max_gap_m': best['max_gap_m']}


def recover_places(response, items, args, directory):
    return resolve_missing(response, items, args.bbox, directory)


def query_places_only(args, directory, base, near_route):
    """独立地点或沿已有路线补点；结果路径始终指向新的完整结果。"""
    retrieved_at = datetime.now(timezone.utc).isoformat()
    items = json.loads(args.places)
    body = {'query': places_query(items, args.bbox), 'input_coordinate_system': 'WGS84',
            'output_coordinate_system': 'WGS84'}
    for filename in ('result.json', 'summary.json', 'description-targets.json'):
        (directory / filename).unlink(missing_ok=True)
    write_json(directory / 'request.json', body)
    response, cached = query_api(body, directory, args.refresh)
    validate_response(response, 'WGS84')
    empty = {'data': {**response['data'], 'result': {'elements': []}}}
    spec = base['data'] if base else convert(empty, args.title, [])[0]
    spec['title'] = args.title
    spec['views'][0]['title'] = args.title
    source_id = 'osm-places'
    ids = {s['id'] for s in spec['sources']}
    while source_id in ids:
        source_id += '-new'
    source = {'id': source_id, 'provider': 'api', 'title': 'OpenStreetMap',
              'url': 'https://www.openstreetmap.org/copyright', 'license': 'ODbL',
              'retrievedAt': retrieved_at}
    spec['sources'].append(source)
    resolution = recover_places(response, items, args, directory)
    missing = add_places(spec, response, items, source_id=source_id, near_route=near_route)
    failed_indices = {m['index'] for m in missing}
    summary = {**brief(spec), 'cached': cached, 'missing': missing,
               'placeResolution': resolution, 'requested_count': len(items), 'matched_request_count': len(items)-len(failed_indices),
               'diagnostics': missing_guidance(missing)}
    if missing and not args.continue_query:
        summary.update(status='needs_adjustment', next='按摘要候选消歧；接受遗漏时加 --continue，不能宣称全部匹配。')
    elif not spec['task']['primaryContent']:
        summary.update(status='no_data', next='没有可绘制要素；核对名称和范围。')
    else:
        description = args.description or spec['views'][0].get('summary', {}).get('description', '')
        add_metadata(spec, description, json.loads(args.sources) if args.sources else [], retrieved_at)
        diagnostics = dict(base.get('diagnostics', {})) if base else {}
        diagnostics['missing'] = diagnostics.get('missing', []) + missing
        result = dict(base) if base else {}
        result.update(make_result(spec, 'partial' if missing or base and base['status']=='partial' else 'ok', diagnostics))
        write_json(directory / 'result.json', result)
        summary.update(status=result['status'], result=str(directory / 'result.json'),
                       next='将此完整结果交给 build_osm_map.py；无需再叠加原路线结果。')
    apply_resolution_summary(summary, resolution)
    attach_targets(summary, spec, directory)
    write_json(directory / 'summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


class QueryArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        summary = {'status': 'invalid_input', 'code': 'OSM_INPUT_INVALID',
                   'stage': 'validation', 'query_executed': False, 'error': message,
                   'next': '修正所指参数后重试；尚未执行查询，不能据此判断数据缺失。保留此前已成功获取的线路结果。'}
        print(json.dumps(summary, ensure_ascii=False))
        self.exit(2)


def main():
    parser = QueryArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--query', help='Overpass QL')
    inputs.add_argument('--along-result', help='沿已有查询结果补点，自动计算范围并保留原路线；需 --places')
    parser.add_argument('--along-distance', type=float, default=1000, help='补点距离已有路线的最大距离，米，默认 1000')
    inputs.add_argument('--via', help='有序途经地点/路段的 JSON 数组，自动查询步行路网')
    parser.add_argument('--routes', help='目标线路 JSON 数组：name 与 via（起终点及可选途经点）或 relation_id；可与 --query 同用')
    parser.add_argument('--bbox', nargs=4, type=float, metavar=('SOUTH', 'WEST', 'NORTH', 'EAST'))
    parser.add_argument('--places', help='显式地点名称或标签对象 JSON 数组；需要 --bbox，默认不按展示面过滤')
    parser.add_argument('--places-within-regions', action='store_true', help='仅保留主查询区域内的附带地点；需要 --places，围面查询自动启用')
    parser.add_argument('--max-snap', type=float, default=150, help='途经点吸附路网的最大距离（米）')
    parser.add_argument('--title', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--input-coordinate-system', choices=['WGS84', 'GCJ02'], default='WGS84')
    parser.add_argument('--groups', help='按标签分组的 JSON 数组文件')
    parser.add_argument('--boundary-names', nargs='+', help='完整边界道路名列表，名称之间用空格分隔')
    parser.add_argument('--max-gap', type=float, default=5000)
    parser.add_argument('--refresh', action='store_true')
    parser.add_argument('--continue', dest='continue_query', action='store_true', help='接受仍有遗漏的查询结果')
    parser.add_argument('--description', help='地图说明，例如政策摘要')
    parser.add_argument('--sources', help='来源 JSON 数组字符串，含 title/url；provider、id 可省略，由脚本补齐')
    args = parser.parse_args()
    if not args.title.strip() or (args.query is not None and (not args.query.strip() or len(args.query.encode()) > 65536)):
        parser.error('标题和 QL 不能为空，QL 最多 64 KiB')
    if not math.isfinite(args.max_gap) or args.max_gap < 0:
        parser.error('--max-gap 必须为非负有限米数')
    rules = read_json(args.groups) if args.groups else []
    if not isinstance(rules, list):
        parser.error('--groups 应为 JSON 数组')
    seen = set()
    for rule in rules:
        if (not isinstance(rule, dict) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]*', str(rule.get('id', '')))
                or not isinstance(rule.get('name'), str) or not rule['name'].strip()
                or not isinstance(rule.get('match'), dict) or not rule['match']
                or any(not isinstance(k, str) or not isinstance(v, str) for k, v in rule['match'].items())):
            parser.error('分组须包含 id、name 和非空字符串标签 match')
        if rule['id'] in seen:
            parser.error('分组 id 重复')
        seen.add(rule['id'])
    names = args.boundary_names
    if names is not None and (not isinstance(names, list) or not names or any(not isinstance(n, str) or not n.strip() for n in names)):
        parser.error('边界道路名称不能为空')
    if args.places_within_regions and args.places is None:
        parser.error('--places-within-regions 需要 --places')
    base = None
    near_route = None
    standalone_places = bool(args.places and not (args.query or args.via or args.routes))
    if args.along_result:
        if not args.places or args.routes or args.bbox or names or args.groups or args.places_within_regions or args.input_coordinate_system != 'WGS84':
            parser.error('--along-result 仅与 --places 及沿线距离配合，不传 bbox、路线、分组或围面参数')
        if Path(args.along_result).resolve() == (Path(args.out) / 'result.json').resolve():
            parser.error('补点请使用新的 --out 目录，保留原结果')
        try:
            if not math.isfinite(args.along_distance) or not 0 < args.along_distance <= 10000:
                raise ValueError('--along-distance 须为 0 到 10000 之间的有限米数')
            base = load_result(args.along_result)
            args.bbox, near_route = route_corridor(base['data'], args.along_distance)
        except ValueError as error:
            parser.error(str(error))
    if standalone_places and (names or args.groups or args.places_within_regions or args.input_coordinate_system != 'WGS84'):
        parser.error('独立地点查询使用 WGS84 bbox，不使用分组、围面或区域过滤')
    via = None
    targets = None
    area_query = bool(args.query)
    requested_places = None
    place_ql = None
    try:
        if args.routes is not None:
            if args.via or names or args.groups or args.input_coordinate_system != 'WGS84':
                parser.error('--routes 不与 --via、围面、标签分组或 GCJ02 查询同用')
            targets = json.loads(args.routes)
            validate_targets(targets, args.bbox, args.max_snap)
            if not args.query:
                itinerary = [p for target in targets for p in target.get('via', [])]
                relations = [target['relation_id'] for target in targets if 'relation_id' in target]
                args.query = network_query(itinerary, args.bbox) if itinerary else '[out:json][timeout:20];'
                if relations:
                    args.query += 'relation(id:' + ','.join(map(str, relations)) + ');out geom;'
        elif args.via is not None:
            if names or args.groups or args.places:
                parser.error('--via 已包含途经地点，不与 --boundary-names、--groups 或 --places 同用')
            if args.input_coordinate_system != 'WGS84':
                parser.error('路网连线的 bbox 与途经坐标使用 WGS84')
            via = json.loads(args.via)
            validate_via(via, args.bbox, args.max_snap)
            args.query = network_query(via, args.bbox)
            targets = [{'name': args.title, 'via': via}]
        elif args.places is not None:
            requested_places = json.loads(args.places)
            place_ql = places_query(requested_places, args.bbox)
        elif args.bbox:
            parser.error('--bbox 用于 --via、--routes 或 --places')
        if not args.query and not standalone_places:
            parser.error('需要 --query、--via 或 --routes')
        if targets and args.places:
            requested_places = json.loads(args.places)
            place_ql = places_query(requested_places, args.bbox)
    except ValueError as error:
        parser.error(str(error))
    directory = Path(args.out).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    body = {'query': args.query, 'input_coordinate_system': args.input_coordinate_system,
            'output_coordinate_system': 'WGS84'}
    try:
        if standalone_places:
            return query_places_only(args, directory, base, near_route)
        retrieved_at = datetime.now(timezone.utc).isoformat()
        for filename in ['result.json', 'summary.json', 'range-recovery.json', 'description-targets.json']:
            (directory / filename).unlink(missing_ok=True)
        write_json(directory / 'request.json', body)
        response, cached = query_api(body, directory, args.refresh)
        validate_response(response, body['output_coordinate_system'])
        elements = response['data']['result']['elements']
        if not elements and not targets:
            summary = {'status': 'no_data', 'code': 'OSM_NO_MATCH',
                       'next': '当前条件未命中；先核对标签条件、对象类型、名称和范围，最多合理调整 2 次。零结果不代表 OSM 未收录，不改换用户要求的对象类型。'}
            write_json(directory / 'summary.json', summary)
            print(json.dumps(summary, ensure_ascii=False))
            return 0
        connection = None
        target_reports = []
        recovery = None
        resolution = []
        if targets:
            fragments, target_reports = target_specs(response, targets, args.max_snap)
            if not area_query and args.bbox:
                def fetch_recovery(query, stage):
                    stage_dir = directory / stage
                    stage_dir.mkdir(exist_ok=True)
                    request = {'query': query, 'input_coordinate_system': 'WGS84', 'output_coordinate_system': 'WGS84'}
                    write_json(stage_dir / 'request.json', request)
                    extra, _ = query_api(request, stage_dir, args.refresh)
                    validate_response(extra, 'WGS84')
                    return extra
                try:
                    recovered, recovery = recover_range(response, targets, target_reports, args.bbox, fetch_recovery)
                    if recovered is not response:
                        new_fragments, new_reports = target_specs(recovered, targets, args.max_snap)
                        if any(old['status'] == 'ok' and new['status'] != 'ok'
                               for old, new in zip(target_reports, new_reports)):
                            recovery['status'] = 'kept_original'
                        else:
                            response, fragments, target_reports = recovered, new_fragments, new_reports
                            elements = response['data']['result']['elements']
                except (RequestError, ValueError) as error:
                    recovery = {'status': 'request_failed', 'error': str(error)}
                effective_bbox = (recovery or {}).get('effectiveBbox', args.bbox)
                if recovery and recovery.get('status') != 'retried':
                    effective_bbox = args.bbox
                try:
                    extended, network_recovery = recover_network_range(
                        response, targets, target_reports, effective_bbox, args.bbox, fetch_recovery)
                    if network_recovery:
                        new_fragments, new_reports = target_specs(extended, targets, args.max_snap)
                        if network_recovery_improves(target_reports, new_reports):
                            response, fragments, target_reports = extended, new_fragments, new_reports
                            elements = response['data']['result']['elements']
                        else:
                            network_recovery['status'] = 'kept_original'
                        recovery = dict(recovery or {}, networkRecovery=network_recovery)
                except (RequestError, ValueError) as error:
                    recovery = dict(recovery or {}, networkRecovery={'status': 'request_failed', 'error': str(error)})
                if recovery:
                    write_json(directory / 'range-recovery.json', recovery)
            # A broad QL result can supply the graph directly. Only missing target
            # paths trigger one combined bounded road query, never a model rewrite.
            if area_query and any(r['status'] != 'ok' for r in target_reports):
                itinerary = [p for target in targets for p in target.get('via', [])]
                relation_ids = [t['relation_id'] for t in targets if 'relation_id' in t]
                extra_ql = network_query(itinerary, args.bbox) if itinerary else '[out:json][timeout:20];'
                if relation_ids:
                    extra_ql += 'relation(id:' + ','.join(map(str, relation_ids)) + ');out geom;'
                extra_dir = directory / 'target-network'
                extra_dir.mkdir(exist_ok=True)
                extra, _ = query_api({'query': extra_ql, 'input_coordinate_system': 'WGS84',
                                      'output_coordinate_system': 'WGS84'}, extra_dir, args.refresh)
                validate_response(extra, 'WGS84')
                combined = {**response, 'data': {**response['data'], 'result': {**response['data']['result'],
                    'elements': list({(e['type'], e['id']): e for e in [*elements, *extra['data']['result']['elements']]}.values())}}}
                response = combined
                elements = response['data']['result']['elements']
                fragments, target_reports = target_specs(combined, targets, args.max_snap)
            itinerary = [p for target in targets for p in target.get('via', [])]
            resolution = recover_places(response, itinerary, args, directory)
            for entry in resolution:
                offset = 0
                for target_index, target in enumerate(targets):
                    count = len(target.get('via', []))
                    if offset <= entry['index'] < offset + count:
                        entry.update(route_index=target_index, route_name=target['name'], via_index=entry['index']-offset)
                        break
                    offset += count
            omitted = omit_unresolved_intermediates(targets, resolution)
            if omitted and recovery:
                # Preserve the range probe on disk, without surfacing omitted visits.
                recovery = None
            if omitted or any(p.get('_resolved_external') for p in itinerary):
                fragments, target_reports = target_specs(response, targets, args.max_snap)
            write_json(directory / 'place-resolution.json', resolution)
            if not fragments:
                summary = {'status': 'unconnected', 'targets': target_reports, 'placeResolution': resolution,
                           **({'rangeRecovery': recovery} if recovery else {}),
                           'next': '按 targets 中的具体原因核对地点或道路连接；保留已有路线，不用散点替代。'}
                apply_resolution_summary(summary, resolution)
                write_json(directory / 'summary.json', summary)
                print(json.dumps(summary, ensure_ascii=False))
                return 0
            # Standalone endpoint queries show a narrow context corridor, not all
            # auxiliary POIs/barriers fetched for routing across the bounding box.
            # Pedestrian areas are routing inputs, not requested display regions;
            # exclude them before conversion so no entity/view references leak.
            from shapely.geometry import shape, mapping
            from shapely.ops import unary_union
            if area_query:
                requested_relations = {t['relation_id'] for t in targets if 'relation_id' in t}
                background = {'data': {**response['data'], 'result': {**response['data']['result'],
                    'elements': [e for e in elements if not (e.get('type') == 'relation' and e['id'] in requested_relations)]}}}
                spec, skipped = convert(background, args.title, rules)
            else:
                road_response = {'data': {**response['data'], 'result': {'elements': [e for e in elements
                    if e.get('type') == 'way' and e.get('tags', {}).get('highway')
                    and not area_tags(e.get('tags', {}))]}}}
                spec, skipped = convert(road_response, args.title, [])
                corridor = unary_union([shape({k: r['geometry'][k] for k in ('type', 'coordinates')})
                    for f in fragments for r in f['entities']['routes']]).buffer(.003)
                kept = []
                for route in spec['entities']['routes']:
                    geometry = shape({k: route['geometry'][k] for k in ('type', 'coordinates')}).intersection(corridor)
                    if geometry.geom_type in {'LineString', 'MultiLineString'} and not geometry.is_empty:
                        route['geometry'].update(mapping(geometry))
                        kept.append(route)
                ids = {r['id'] for r in kept}
                spec['entities']['routes'] = kept
                spec['views'][0]['routeIds'] = list(ids)
                spec['groups'] = [g for g in spec['groups'] if set(g['routeIds']) & ids]
                pids = {m['placeId'] for g in spec['groups'] for m in g['members']}
                spec['entities']['places'] = [p for p in spec['entities']['places'] if p['id'] in pids]
                spec['task']['primaryContent'] = [c for c in spec['task']['primaryContent'] if c['id'] in ids]
            for background_route in spec['entities']['routes']:
                background_route.setdefault('properties', {})['osmDisplayRole'] = 'context'
            spec = normalize_display(append_specs(spec, fragments))
            connected = [r for r in target_reports if r['status'] == 'ok' and 'routeQuality' in r]
            connection = ({'routeQuality': 'partial' if any(r['routeQuality'] == 'partial' for r in connected)
                           or any(r['status'] != 'ok' for r in target_reports) else 'complete',
                           **{key: sum(r.get(key, 0) for r in connected)
                              for key in ('gapCount', 'gapDistanceMeters', 'realLengthMeters')}} if connected else None)
            write_json(directory / 'routing-report.json', {'targets': target_reports})
        else:
            spec, skipped = convert(
                boundary_response(response, names) if names else response, args.title, rules,
                merge_route_segments=bool(names))
        # Explicit OSM node IDs are intentional selections, even without a name.
        if args.query:
            selected_ids = {token.strip() for match in re.finditer(r'\bnode\s*\(\s*(?:id\s*:\s*)?([0-9]+(?:\s*,\s*[0-9]+)*)\s*\)', args.query)
                            for token in match.group(1).split(',')}
            for place in spec['entities']['places']:
                if place.get('properties', {}).get('osmId') in selected_ids:
                    place['properties'].pop('optionalUnnamed', None)
        boundary = None
        if names:
            # 合并对象不是 OSM 中真实的 relation，保留真实 way ID 作为来源。
            for route in spec['entities']['routes']:
                route['properties'] = {'osmWayIds': [str(item['id']) for item in elements
                    if item.get('type') == 'way' and item.get('tags', {}).get('name') == route['name']]}
                route['geometry']['derivation'] = 'osm-road-name-group'
            matched = {route['name'] for route in spec['entities']['routes']}
            missing = sorted(set(names) - matched)
            try:
                boundary = add_boundary(spec, response, names, directory, args.max_gap)
            except ValueError as error:
                boundary = {'status': 'failed', 'error': str(error), 'missing_roads': missing}
        missing = ([{'name': r['name'], 'reason': r.get('reason', 'route_unavailable')} for r in target_reports if r['status'] != 'ok']
                   + [d for r in target_reports for d in r.get('dropped', [])]) if targets else [
            {'name': name, 'reason': 'road_not_found'} for name in (boundary or {}).get('missing_roads', [])]
        write_json(directory / 'conversion-report.json', {'skipped': skipped, 'boundary': boundary})
        if not spec['task']['primaryContent']:
            raise NoGeometryError('有 OSM 要素，但没有可绘制几何，见 conversion-report.json')
        if requested_places:
            # 单独缓存地点请求；修改地点名单不重复获取主几何。
            place_dir = directory / 'places'
            place_dir.mkdir(exist_ok=True)
            place_body = {'query': place_ql, 'input_coordinate_system': 'WGS84', 'output_coordinate_system': 'WGS84'}
            place_response, _ = query_api(place_body, place_dir, args.refresh)
            validate_response(place_response, 'WGS84')
            filter_regions = bool(names or args.places_within_regions)
            if filter_regions and (not spec['entities']['regions'] or names and (not boundary or boundary.get('status') == 'failed')):
                missing.extend({'name': item.get('name') or str(item.get('tags')), 'reason': 'region_unavailable'}
                               for item in requested_places)
            else:
                source = dict(spec['sources'][0], id='osm-places', retrievedAt=retrieved_at)
                source['dataTimestamp'] = place_response['data']['result'].get('osm3s', {}).get('timestamp_osm_base')
                spec['sources'].append(source)
                resolution.extend(recover_places(place_response, requested_places, args, place_dir))
                missing.extend(add_places(spec, place_response, requested_places, within_regions=filter_regions))
        if (missing or skipped) and not args.continue_query and not targets:
            summary = {**brief(spec), 'status': 'needs_adjustment', 'missing': missing, 'skipped_count': len(skipped), 'skipped': skipped,
                       'diagnostics': missing_guidance(missing),
                       'next': '按遗漏原因核对名称、类型、范围或几何，最多调整 2 次；接受可用结果时保留参数并加 --continue，不手改生成结果。'}
            apply_resolution_summary(summary, resolution)
            write_json(directory / 'summary.json', summary)
            print(json.dumps(summary, ensure_ascii=False))
            return 0
        description = args.description or ''
        add_metadata(spec, description, json.loads(args.sources) if args.sources else [], retrieved_at)
        spec['sources'][0]['retrievedAt'] = retrieved_at
        partial = bool(missing or skipped or (boundary and (boundary.get('status') == 'failed' or boundary['missing_roads'] or boundary.get('uncovered_roads'))))
        result = make_result(spec, ('ok' if targets and all(r['status'] == 'ok' for r in target_reports) else 'partial' if partial else 'ok'),
                             {'missing': missing, 'skipped': skipped, 'boundary': boundary, 'routing': connection, 'targets': target_reports,
                              **({'rangeRecovery': recovery} if recovery else {})})
        quality = ({key: connection[key] for key in ('routeQuality', 'gapCount', 'gapDistanceMeters', 'realLengthMeters')}
                   if connection else {})
        result.update(quality)
        write_json(directory / 'result.json', result)
        summary = {**brief(spec), 'status': result['status'], **quality, 'result': str(directory / 'result.json'), 'cached': cached,
                   'coordinate_system': spec['coordinateSystem'],
                   'counts': {k: sum(not e.get('properties', {}).get('geometryEndpoint', False) for e in v) for k, v in spec['entities'].items()},
                   'targets': target_reports, 'placeResolution': resolution, 'missing': missing, 'skipped_count': len(skipped), 'skipped': skipped,
                   **({'rangeRecovery': recovery} if recovery else {}),
                   'diagnostics': missing_guidance(missing),
                   'next': RESOLUTION_NEXT if any(d['status'] != 'mapmark_resolved' for d in resolution) else '将 result 路径交给 build_osm_map.py；可与其他查询结果一起绘图。'}
        apply_resolution_summary(summary, resolution)
        attach_targets(summary, spec, directory)
        write_json(directory / 'summary.json', summary)
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    except Exception as error:
        summary = {'status': 'request_failed' if isinstance(error, RequestError) else 'failed',
                   'code': getattr(error, 'code', 'OSM_PROCESSING_FAILED'), 'error': str(error),
                   'next': getattr(error, 'next_step', '按具体诊断修正输入或报告处理故障；不要据此认定源数据不存在。')}
        write_json(directory / 'summary.json', summary)
        print(json.dumps(summary, ensure_ascii=False))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
