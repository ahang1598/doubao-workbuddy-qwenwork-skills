"""无序、带道路名称的围面实验。输入为 Overpass JSON；输出候选和推断补线。

道路分组 -> 候选邻接 -> 多起点 2-opt 闭环 -> 道路内部最短路径 -> 围面评分。
这是启发式候选生成器；道路覆盖和几何有效性不等同于法定边界正确。
"""
import heapq
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import LineString, MultiPoint, Polygon, mapping
from shapely.ops import nearest_points, polygonize, transform, unary_union


def canonical_cycle(order):
    start = order.index(min(order))
    rotated = order[start:] + order[:start]
    reversed_order = [rotated[0], *reversed(rotated[1:])]
    return tuple(min(rotated, reversed_order))


def candidate_cycles(costs):
    """固定随机种子、多起点搜索；只用空间代价推断道路顺序。"""
    count = len(costs)
    rng = random.Random(42)
    seeds = []
    for start in range(count):
        order = [start]
        remaining = set(range(count)) - {start}
        while remaining:
            nxt = min(remaining, key=lambda j: (costs[order[-1]][j], j))
            order.append(nxt)
            remaining.remove(nxt)
        seeds.append(order)
    for _ in range(60):
        order = list(range(count))
        rng.shuffle(order)
        seeds.append(order)
    results = set()
    for order in seeds:
        for _ in range(100):
            best = None
            for i in range(count - 2):
                for j in range(i + 2, count):
                    a, b = order[i], order[(i + 1) % count]
                    c, d = order[j], order[(j + 1) % count]
                    delta = costs[a][c] + costs[b][d] - costs[a][b] - costs[c][d]
                    if delta < -1e-7 and (best is None or delta < best[0]):
                        best = delta, i, j
            if best is None:
                break
            _, i, j = best
            order[i + 1:j + 1] = reversed(order[i + 1:j + 1])
        results.add(canonical_cycle(order))
    return sorted(results)


def components(graph):
    unseen = set(graph)
    result = []
    while unseen:
        first = min(unseen)
        unseen.remove(first)
        stack, part = [first], [first]
        while stack:
            for point in graph[stack.pop()]:
                if point in unseen:
                    unseen.remove(point)
                    part.append(point)
                    stack.append(point)
        result.append(sorted(part))
    return result


def nearest_vertices(first, second):
    a, b = nearest_points(MultiPoint(first), MultiPoint(second))
    return tuple(a.coords[0]), tuple(b.coords[0])


def make_graph(lines, max_gap):
    graph = defaultdict(dict)
    for line in lines:
        for a, b in zip(line.coords, list(line.coords)[1:]):
            if a != b:
                graph[a][b] = graph[b][a] = math.dist(a, b)
    parts = components(graph)
    synthetic = set()
    for i, first in enumerate(parts):
        for second in parts[i + 1:]:
            a, b = nearest_vertices(first, second)
            distance = math.dist(a, b)
            if distance <= max_gap:
                graph[a][b] = graph[b][a] = distance + 5000
                synthetic.update(((a, b), (b, a)))
    return graph, synthetic


def shortest_path(graph, start, end):
    queue, costs, previous = [(0, start)], {start: 0}, {}
    while queue:
        distance, point = heapq.heappop(queue)
        if distance != costs[point]:
            continue
        if point == end:
            route = [end]
            while route[-1] != start:
                route.append(previous[route[-1]])
            return list(reversed(route))
        for other, weight in sorted(graph[point].items()):
            score = distance + weight
            if score < costs.get(other, float('inf')):
                costs[other], previous[other] = score, point
                heapq.heappush(queue, (score, other))
    return None


def solve(elements, max_gap=5000):
    raw = defaultdict(list)
    for item in elements:
        name = item.get('tags', {}).get('name')
        points = item.get('geometry', [])
        if item.get('type') == 'way' and name and len(points) >= 2:
            raw[name].append(LineString([(p['lon'], p['lat']) for p in points]))
    names = sorted(raw)
    if len(names) < 3:
        raise ValueError('至少需要三个具名道路分组')
    center = unary_union([line for lines in raw.values() for line in lines]).centroid
    zone = max(1, min(60, int((center.x + 180) // 6) + 1))
    epsg = (32600 if center.y >= 0 else 32700) + zone
    forward = Transformer.from_crs(4326, epsg, always_xy=True).transform
    backward = Transformer.from_crs(epsg, 4326, always_xy=True).transform
    groups = []
    for name in names:
        projected = [transform(forward, line) for line in raw[name]]
        # 毫米级归一化，并在线网交点打断，避免输入顺序导致细微差异。
        projected = [LineString([(round(x, 3), round(y, 3)) for x, y in line.coords]).normalize() for line in projected]
        network = unary_union(sorted(projected, key=lambda line: line.wkb_hex))
        lines = [network] if network.geom_type == 'LineString' else list(network.geoms)
        graph, synthetic = make_graph(lines, max_gap)
        groups.append({'name': name, 'lines': lines, 'network': network,
                       'graph': graph, 'synthetic': synthetic, 'vertices': sorted(graph)})
    joins, costs = {}, [[0.0] * len(groups) for _ in groups]
    for i, first in enumerate(groups):
        for j in range(i + 1, len(groups)):
            second = groups[j]
            a, b = nearest_vertices(first['vertices'], second['vertices'])
            joins[i, j], joins[j, i] = (a, b), (b, a)
            distance = math.dist(a, b)
            # 弱中心距离项用于区分交叉/平行道路造成的多个零距离候选。
            cost = distance + 0.15 * first['network'].centroid.distance(second['network'].centroid)
            costs[i][j] = costs[j][i] = cost
    candidates = []
    rejected = 0
    cycles = set(candidate_cycles(costs))
    # 距离最优不等于外圈正确：保留邻近交换候选，交给道路覆盖评分筛选。
    for cycle in list(cycles):
        for position in range(len(cycle)):
            alternative = list(cycle)
            other = (position + 1) % len(cycle)
            alternative[position], alternative[other] = alternative[other], alternative[position]
            cycles.add(canonical_cycle(alternative))
    for order in sorted(cycles):
        routes, gaps, valid = [], [], True
        for position, index in enumerate(order):
            previous_index, next_index = order[position - 1], order[(position + 1) % len(order)]
            start = joins[previous_index, index][1]
            end, following = joins[index, next_index]
            if math.dist(end, following) > max_gap:
                valid = False
                break
            group = groups[index]
            route = shortest_path(group['graph'], start, end)
            if route is None:
                valid = False
                break
            if len(route) >= 2:
                routes.append(LineString(route))
            for a, b in zip(route, route[1:]):
                if (a, b) in group['synthetic']:
                    gaps.append((group['name'], LineString([a, b])))
            if end != following:
                gaps.append((group['name'] + ' → ' + names[next_index], LineString([end, following])))
        if not valid:
            rejected += 1
            continue
        faces = list(polygonize(unary_union(routes + [line for _, line in gaps])))
        if not faces:
            rejected += 1
            continue
        merged = unary_union(faces)
        parts = [merged] if merged.geom_type == 'Polygon' else list(merged.geoms)
        polygon = Polygon(max(parts, key=lambda part: part.area).exterior)
        if not polygon.is_valid:
            rejected += 1
            continue
        corridor = polygon.boundary.buffer(25)
        coverage = {group['name']: group['network'].intersection(corridor).length for group in groups}
        # 至少 50m 或该道路总长的 20% 靠近外圈才算覆盖，避免只在交点擦过。
        covered = [g['name'] for g in groups if coverage[g['name']] >= min(50, g['network'].length * 0.2)]
        gap_length = sum(line.length for _, line in gaps)
        candidates.append({'geometry': polygon, 'routes': routes, 'gaps': gaps,
                           'order': [names[i] for i in order], 'covered_roads': covered,
                           'missing_roads': sorted(set(names) - set(covered)),
                           'coverage_m': coverage, 'area_km2': polygon.area / 1e6,
                           'gap_km': gap_length / 1000,
                           'max_gap_m': max((line.length for _, line in gaps), default=0),
                           'face_count': len(faces)})
    candidates.sort(key=lambda item: (-len(item['covered_roads']), item['gap_km'], -item['area_km2']))
    return candidates, groups, backward, {'road_count': len(names), 'projection': epsg, 'rejected_cycles': rejected}


def export(candidates, groups, backward, metadata, output):
    output.mkdir(parents=True, exist_ok=True)
    summaries = [{key: value for key, value in item.items() if key not in ('geometry', 'routes', 'gaps')}
                 for item in candidates]
    metadata['candidates'] = summaries
    (output / 'report.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    if not candidates:
        raise ValueError('未能围面，详见报告')
    best = candidates[0]
    features = [{'type': 'Feature', 'geometry': mapping(transform(backward, best['geometry'])),
                 'properties': {'role': 'approximate_area', **summaries[0]}}]
    features.extend({'type': 'Feature', 'geometry': mapping(transform(backward, line)),
                     'properties': {'role': 'inferred_connector', 'name': name, 'meters': line.length}}
                    for name, line in best['gaps'])
    (output / 'result.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, ensure_ascii=False))
    print(json.dumps({'road_count': len(groups), 'candidate_count': len(candidates), 'best': summaries[0]}, ensure_ascii=False, indent=2))

