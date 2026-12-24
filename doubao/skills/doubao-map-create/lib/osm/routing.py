#!/usr/bin/env python3
"""按有序地点/道路约束连接 OSM 步行路网，输出 GeoJSON 与降级报告。"""
import heapq
import json
import math
from route_gaps import GapPlanner, MAX_ACCESS_METERS, assemble_parts
from places import (element_names as names, match_place, place_position, validate_bbox,
                    validate_place, candidates as place_candidates, candidate_summary)

WALKABLE = {'path', 'footway', 'steps', 'pedestrian', 'service', 'residential',
            'living_street', 'track', 'unclassified', 'tertiary', 'secondary',
            'primary', 'tertiary_link', 'secondary_link', 'primary_link'}


def distance(a, b):
    lat = math.radians((a[1] + b[1]) / 2)
    return math.hypot((a[0] - b[0]) * math.cos(lat), a[1] - b[1]) * 111320


class WalkingNetwork:
    def __init__(self, elements):
        self.elements = elements
        self.coordinates = {}
        self.adjacency = {}
        self.ways = {}
        self.blocked_nodes = set()
        for element in elements:
            tags = element.get('tags', {})
            allowed = tags.get('foot') in {'yes', 'designated', 'permissive'}
            denied = tags.get('foot') in {'no', 'private'} or (
                tags.get('access') in {'no', 'private'} and not allowed)
            if element['type'] == 'node' and denied:
                self.blocked_nodes.add(element['id'])
            if element['type'] != 'way' or tags.get('highway') not in WALKABLE:
                continue
            if denied or tags.get('area') == 'yes':
                continue
            nodes, points = element.get('nodes', []), element.get('geometry', [])
            if len(nodes) != len(points):
                continue
            self.ways[element['id']] = element
            for node, point in zip(nodes, points):
                if point and 'lon' in point and 'lat' in point:
                    self.coordinates[node] = (point['lon'], point['lat'])
            direction = tags.get('oneway:foot', 'no')
            for a, b in zip(nodes, nodes[1:]):
                if a not in self.coordinates or b not in self.coordinates or a == b:
                    continue
                length = distance(self.coordinates[a], self.coordinates[b])
                if direction != '-1':
                    self.adjacency.setdefault(a, []).append((b, length, element['id']))
                if direction not in {'yes', '1', 'true'}:
                    self.adjacency.setdefault(b, []).append((a, length, element['id']))
        for a in list(self.adjacency):
            self.adjacency[a] = [edge for edge in self.adjacency[a]
                                 if a not in self.blocked_nodes and edge[0] not in self.blocked_nodes]
        self.nodes = set(a for a, edges in self.adjacency.items() if edges)
        self.nodes.update(v for edges in self.adjacency.values() for v, _, _ in edges)

    def resolve(self, item, max_snap):
        """按精确名称或显式 OSM ID 匹配；重名不擅自选取。"""
        external = item.get('_resolved_external')
        if external:
            if not self.nodes:
                return None, 'point_geometry_missing'
            original = external['position']
            offset, node = min((distance(original, self.coordinates[n]), n) for n in self.nodes)
            if offset > max(max_snap, MAX_ACCESS_METERS):
                return None, 'point_too_far_from_network'
            return {'kind': 'point', 'node': node, 'name': external['name'],
                    'coordinate': self.coordinates[node], 'original_coordinate': original,
                    'external': external, 'snap_distance_m': round(offset, 1),
                    'access_gap': offset > max_snap}, None
        requested_names = {item.get('name', ''), *item.get('aliases', [])} - {''}
        kind = item.get('kind', 'point')
        if kind not in {'point', 'road'}:
            raise ValueError('kind 必须为 point 或 road')
        pool = self.ways.values() if kind == 'road' else self.elements
        if 'osm_id' in item:
            osm_type = item.get('osm_type', 'way' if kind == 'road' else 'node')
            candidates = [e for e in pool if e['id'] == item['osm_id'] and e['type'] == osm_type]
        else:
            candidates = [e for e in pool if names(e) & requested_names]
        if kind == 'road':
            ids = {e['id'] for e in candidates}
            if not ids:
                return None, 'road_not_found'
            return {'kind': 'road', 'ways': ids, 'name': item.get('name', '')}, None
        element, reason = match_place(self.elements, item)
        if reason:
            return None, reason
        tags = element.get('tags', {})
        if tags.get('foot') in {'no', 'private'} or (tags.get('access') in {'no', 'private'} and tags.get('foot') not in {'yes', 'designated', 'permissive'}):
            return None, 'point_access_restricted'
        try:
            original = place_position(element, self.elements)
        except ValueError:
            return None, 'point_geometry_missing'
        if not self.nodes:
            return None, 'point_geometry_missing'
        # 使用真实道路节点作为吸附点，不把投影交叉处自动接成路口。
        offset, node = min((distance(original, self.coordinates[n]), n) for n in self.nodes)
        if offset > max(max_snap, MAX_ACCESS_METERS):
            return None, 'point_too_far_from_network'
        return {'kind': 'point', 'node': node, 'name': item.get('name', ''),
                'coordinate': self.coordinates[node], 'original_coordinate': original,
                'osm_type': element['type'], 'osm_id': element['id'],
                'snap_distance_m': round(offset, 1), 'access_gap': offset > max_snap}, None

    def shortest(self, start, end, constraints, extra=None, penalties=None):
        """以(路网节点, 已满足约束数)为状态，保证有序路段确实被走过。"""
        def advance(node, stage):
            while stage < len(constraints) and constraints[stage]['kind'] == 'point' and constraints[stage]['node'] == node:
                stage += 1
            return stage
        first = (start, advance(start, 0))
        costs, previous = {first: 0.0}, {}
        queue = [(0.0, first)]
        while queue:
            cost, state = heapq.heappop(queue)
            if cost != costs[state]:
                continue
            node, stage = state
            if node == end and stage == len(constraints):
                edges = []
                while state != first:
                    before, way, length = previous[state]
                    edges.append((before[0], state[0], way, length))
                    state = before
                return sum(edge[3] for edge in edges), list(reversed(edges))
            for target, length, way in [*self.adjacency.get(node, []), *(extra or {}).get(node, [])]:
                next_stage = stage
                if stage < len(constraints) and constraints[stage]['kind'] == 'road' and way in constraints[stage]['ways']:
                    next_stage += 1
                next_state = (target, advance(target, next_stage))
                new_cost = cost + (length * (penalties or {}).get((node, target, way), 1) if way is not None else 1000 + 100 * length)
                if new_cost < costs.get(next_state, math.inf):
                    costs[next_state] = new_cost
                    previous[next_state] = (state, way, length)
                    heapq.heappush(queue, (new_cost, next_state))
        return None


def connect(network, itinerary, max_snap=150):
    """缺失/不可达的中间约束可放宽，起终点必须保留。"""
    if len(itinerary) < 2 or any(itinerary[i].get('kind', 'point') != 'point' for i in (0, -1)):
        raise ValueError('至少提供两个地点，首尾必须为 point')
    planner = GapPlanner(network, distance)
    resolved, dropped = [], []
    for index, item in enumerate(itinerary):
        constraint, reason = network.resolve(item, max_snap)
        if constraint:
            constraint['input_index'] = index
            if constraint['kind'] == 'point' and planner.blocked(constraint['original_coordinate'], constraint['coordinate']):
                constraint['access_gap'] = True
        resolved.append(constraint)
        if reason:
            diagnostic = {'index': index, 'name': item.get('name'), 'reason': reason}
            if reason == 'point_ambiguous':
                found = place_candidates(network.elements, item)
                diagnostic['candidates'] = [candidate_summary(e, network.elements) for e in found[:5]]
                diagnostic['candidate_count'] = len(found)
            dropped.append(diagnostic)
    if not resolved[0] or not resolved[-1]:
        return {'status': 'unconnected', 'reason': 'endpoint_unresolved', 'dropped': dropped}, []
    start, end = resolved[0]['node'], resolved[-1]['node']
    solve = planner.solve
    # 逐项加入约束；每次确认仍可到达终点，无法满足的约束明确记录。
    accepted = []
    for constraint in filter(None, resolved[1:-1]):
        candidate = accepted + [constraint]
        if solve(start, end, candidate) is not None:
            accepted = candidate
        else:
            dropped.append({'index': constraint['input_index'], 'name': constraint['name'],
                            'reason': 'constraint_unreachable'})
    solution = solve(start, end, accepted)
    display_legs = None
    if solution is None:
        # 保留逐段可达的真实几何，不以虚构连续轨迹替代未知的大缺口。
        accepted = [c for c in resolved[1:-1] if c and c['kind'] == 'point']
        dropped = [d for d in dropped if d['reason'] != 'constraint_unreachable']
        for c in resolved[1:-1]:
            if c and c['kind'] == 'road':
                dropped.append({'index': c['input_index'], 'name': c['name'], 'reason': 'constraint_unreachable'})
        stops = [resolved[0], *accepted, resolved[-1]]
        edges = []
        display_legs = []
        for a, b in zip(stops, stops[1:]):
            segment = solve(a['node'], b['node'], [])
            leg = segment[1] if segment else planner.fragments(a['node'], b['node'])
            display_legs.append(leg)
            edges.extend(leg)
        length = sum(e[3] for e in edges if e[2] is not None)
    else:
        length, edges = solution
    if not any(edge[2] is not None for edge in edges):
        return {'status': 'unconnected', 'reason': 'zero_length_route', 'dropped': dropped}, []
    report = {'status': 'ok', 'length_m': round(length, 1),
              'dropped': dropped, 'matched': [c for c in [resolved[0], *accepted, resolved[-1]] if c['kind'] == 'point'],
              'accepted_indices': [0] + [c['input_index'] for c in accepted] + [len(itinerary) - 1],
              'way_ids': sorted({edge[2] for edge in edges if edge[2] is not None}),
              'edge_count': len(edges)}
    parts, gaps = assemble_parts(network, edges, report['matched'], planner, distance, legs=display_legs)
    report.update(parts=parts, gaps=gaps, routeQuality='partial' if gaps or dropped else 'complete',
                  gapCount=len(gaps), gapDistanceMeters=round(sum(g['distanceMeters'] for g in gaps), 1),
                  realLengthMeters=round(sum(e[3] for e in edges if e[2] is not None), 1))
    return report, edges



def validate_via(via, bbox, max_snap):
    if not isinstance(via, list) or len(via) < 2:
        raise ValueError('--via 应为至少两个途经项的 JSON 数组')
    validate_bbox(bbox)
    if not math.isfinite(max_snap) or max_snap < 0:
        raise ValueError('--max-snap 必须为非负有限米数')
    for index, item in enumerate(via):
        try:
            validate_place(item, allow_road=True)
        except ValueError as error:
            raise ValueError(f'via[{index}]: {error}') from error
    if any(via[i].get('kind', 'point') != 'point' for i in (0, -1)):
        raise ValueError('首尾途经项必须为 point')


def network_query(via, bbox):
    """只查询指定范围的步行路网与途经要素，节点用于保留通行限制。"""
    import re
    bounds = '(' + ','.join(str(v) for v in bbox) + ')'
    road_types = json.dumps('^(' + '|'.join(sorted(WALKABLE)) + ')$')
    queries = [f'way["highway"~{road_types}]{bounds}->.roads;', '(.roads;node(w.roads);',
               f'nwr["barrier"]{bounds};way["waterway"]{bounds};way["natural"~"^(water|cliff)$"]{bounds};']
    requested = sorted({name for item in via for name in [item['name'], *item.get('aliases', [])]})
    pattern = json.dumps('(^|;)(' + '|'.join(re.escape(name) for name in requested) + ')(;|$)', ensure_ascii=False)
    for tag in ('name', 'name:zh', 'alt_name', 'short_name', 'official_name'):
        for kind in ('node', 'way', 'relation'):
            queries.append(f'{kind}["{tag}"~{pattern}]{bounds};')
    for item in via:
        if 'osm_id' in item:
            kind = item.get('osm_type', 'way' if item.get('kind') == 'road' else 'node')
            queries.append(f'{kind}({item["osm_id"]}){bounds};')
    return '[out:json][timeout:20];' + ''.join(queries) + ');out geom;'


def route_spec(response, title, via, max_snap, solution=None):
    """复用转换器生成合法展示结构，记录推算路线所使用的真实 way ID。"""
    from convert import convert
    network = WalkingNetwork(response['data']['result']['elements'])
    report, edges = solution if solution is not None else connect(network, via, max_snap)
    if not edges:
        return None, report
    points = next(part['coordinates'] for part in report['parts'] if part['status'] == 'resolved')
    element = {'type': 'way', 'id': 'connected-route', 'tags': {'name': title},
               'geometry': [{'lon': p[0], 'lat': p[1]} for p in points]}
    data = {**response['data'], 'result': {**response['data']['result'], 'elements': [element]}}
    spec, skipped = convert({'data': data}, title, [])
    if skipped:
        raise ValueError('连线路径无法转换为地图几何')
    route = spec['entities']['routes'][0]
    route['properties'] = {'osmWayIds': [str(i) for i in report['way_ids']],
                           'routeQuality': report['routeQuality'], 'gaps': report['gaps'],
                           'realLengthMeters': report['realLengthMeters']}
    parts = report['parts']
    route['geometry'] = {'type': 'MultiLineString',
        'coordinates': [part['coordinates'] for part in parts],
        'parts': [{'mode': 'walking', 'status': part['status'],
                   **({'gap': True} if part['status'] == 'schematic' else {})} for part in parts],
        'status': 'schematic' if any(p['status'] == 'schematic' for p in parts) else 'resolved',
        'derivation': 'osm-network-with-explicit-gaps' if report['gaps'] else 'osm-network-shortest-path'}
    route['mode'] = 'walking'
    route['relation'] = 'visit-order'
    # 几何端点不冒充地点；仅最终采用的途经点进入有序成员。
    spec['entities']['places'] = []
    group = {'id': 'via-route', 'kind': 'route', 'title': title, 'members': [], 'routeIds': [route['id']]}
    spec['groups'] = [group]
    route['memberIds'] = []
    spec['views'][0]['groupIds'] = [group['id']]
    for order, matched in enumerate(report['matched'], 1):
        pid = f'via-{matched["input_index"]}'
        mid = pid + '-member'
        spec['entities']['places'].append({
            'id': pid, 'name': matched['name'], 'position': list(matched['original_coordinate'] if matched['access_gap'] else matched['coordinate']), 'sourceRefs': ['osm'],
            'properties': {**({'locationSource': matched['external']} if 'external' in matched else
                              {'osmType': matched['osm_type'], 'osmId': str(matched['osm_id'])}),
                           'routeWaypoint': True, 'originalPosition': matched['original_coordinate'],
                           'originalPositionDerivation': 'map-mark-gcj02-to-wgs84' if 'external' in matched else
                               'osm-node' if matched['osm_type'] == 'node' else 'osm-area-interior',
                           'originalCoordinateSystem': 'WGS84', 'snapDistanceMeters': matched['snap_distance_m']}})
        if 'external' in matched:
            if not any(source['id'] == 'map-mark' for source in spec['sources']):
                spec['sources'].append({'id': 'map-mark', 'provider': 'api', 'title': 'map_mark 地点定位'})
            spec['entities']['places'][-1]['sourceRefs'] = ['map-mark', 'osm']
        group['members'].append({'id': mid, 'placeId': pid, 'role': 'visit', 'order': order,
                                 'orderPurpose': 'visit', 'orderEvidenceRef': 'via-order', 'routeIds': [route['id']]})
        route['memberIds'].append(mid)
    spec['task']['evidence'].append({'id': 'via-order', 'origin': 'adopted-data',
        'reference': 'query_osm.py --via: accepted_indices', 'supports': ['visit-order'], 'objectIds': [group['id']]})
    return spec, report
