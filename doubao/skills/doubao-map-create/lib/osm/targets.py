"""Target paths and bounded, distinct alternatives on the real walking graph."""
import copy
from places import normalize_osm_id
from routing import WalkingNetwork, connect, route_spec, validate_via
from results import namespace


def validate_targets(targets, bbox, max_snap):
    if not isinstance(targets, list) or not 1 <= len(targets) <= 12:
        raise ValueError('--routes 须为 1–12 条目标线路的 JSON 数组')
    for index, target in enumerate(targets):
        if (not isinstance(target, dict) or set(target) - {'name', 'via', 'relation_id'}
                or not isinstance(target.get('name'), str) or not target['name'].strip()
                or ('via' in target) == ('relation_id' in target)):
            raise ValueError('每条线路须含 name，以及 via 或 relation_id 二选一')
        if 'via' in target:
            try:
                validate_via(target['via'], bbox, max_snap)
            except ValueError as error:
                raise ValueError(f'routes[{index}].{error}') from error
        else:
            target['relation_id'] = normalize_osm_id(target['relation_id'], 'relation_id')


def alternatives(network, via, max_snap, report, edges):
    """At most three paths; no manufactured gaps or dropped stops in alternatives."""
    found = [(report, edges)]
    if report['routeQuality'] != 'complete':
        return found
    constraints = [network.resolve(item, max_snap)[0] for item in via]
    if not all(constraints):
        return found
    penalties = {}
    def edge_lengths(path):
        return {(min(a, b), max(a, b), way): length for a, b, way, length in path}
    base = sum(e[3] for e in edges)
    seen = {tuple((a, b, w) for a, b, w, _ in edges)}
    latest = edges
    for _ in range(6):
        for a, b, way, _length in latest:
            for key in ((a, b, way), (b, a, way)):
                penalties[key] = penalties.get(key, 1) * 2
        solution = network.shortest(constraints[0]['node'], constraints[-1]['node'], constraints[1:-1], penalties=penalties)
        if solution is None:
            break
        length, latest = solution
        signature = tuple((a, b, w) for a, b, w, _ in latest)
        if signature in seen:
            continue
        seen.add(signature)
        # Avoid long detours and repeated-node loops (except explicitly required visits).
        if length > base * 1.8 or length <= 0:
            continue
        nodes = [latest[0][0]] + [e[1] for e in latest]
        base_nodes = [edges[0][0]] + [e[1] for e in edges]
        if len(nodes) - len(set(nodes)) > len(base_nodes) - len(set(base_nodes)):
            continue
        candidate_edges = edge_lengths(latest)
        if any(sum(n for k, n in candidate_edges.items() if k in edge_lengths(path)) /
               min(length, sum(e[3] for e in path)) > .85 for _, path in found):
            continue
        candidate = copy.deepcopy(report)
        coords = [list(network.coordinates[latest[0][0]])] + [list(network.coordinates[e[1]]) for e in latest]
        candidate.update(length_m=round(length, 1), realLengthMeters=round(length, 1),
                         way_ids=sorted({e[2] for e in latest}), edge_count=len(latest),
                         parts=[{'coordinates': coords, 'status': 'resolved'}])
        found.append((candidate, latest))
        if len(found) == 3:
            break
    return sorted(found, key=lambda result: result[0]['realLengthMeters'])


def target_specs(response, targets, max_snap):
    network = None
    specs, reports = [], []
    for index, target in enumerate(targets, 1):
        title = target['name']
        if 'relation_id' in target:
            from convert import convert
            elements = response['data']['result']['elements']
            relation = next((e for e in elements if e.get('type') == 'relation' and e['id'] == target['relation_id']
                             and e.get('tags', {}).get('type') == 'route'), None)
            if relation is None:
                reports.append({'name': title, 'status': 'unconnected', 'reason': 'route_relation_not_found'})
                continue
            # Include geometry members, then remove duplicate ways during display normalization.
            selected = [relation] + [e for e in elements if e.get('type') == 'way'
                        and e['id'] in {m['ref'] for m in relation.get('members', []) if m.get('type') == 'way'}]
            spec, skipped = convert({'data': {**response['data'], 'result': {'elements': selected}}}, title, [], True)
            route = next((r for r in spec['entities']['routes'] if r['properties'].get('osmType') == 'relation'), None)
            if route is None:
                reports.append({'name': title, 'status': 'unconnected', 'reason': 'route_geometry_missing', 'skipped': skipped})
                continue
            route['name'] = title
            specs.append(namespace(spec, f'target-{index}-'))
            reports.append({'name': title, 'status': 'ok', 'candidateCount': 1})
            continue
        if network is None:
            network = WalkingNetwork(response['data']['result']['elements'])
        report, edges = connect(network, target['via'], max_snap)
        if not edges:
            reports.append({'name': title, **report})
            continue
        candidates = alternatives(network, target['via'], max_snap, report, edges)
        reports.append({'name': title, **{k: v for k, v in report.items() if k not in {'parts', 'matched'}},
                        'candidateCount': len(candidates),
                        'candidates': [{'name': f'走法 {j}', 'distanceMeters': r['realLengthMeters']} for j, (r, _) in enumerate(candidates, 1)]})
        combined = None
        for j, solution in enumerate(candidates, 1):
            name = title + (f' · 走法 {j}' if len(candidates) > 1 else '')
            spec, _ = route_spec(response, name, target['via'], max_snap, solution)
            for route in spec['entities']['routes']:
                route['properties'].update(routeFamily=f'target-{index}', candidateIndex=j,
                                           targetName=title, candidateCount=len(candidates))
            if combined is None:
                combined = spec
            else:
                route = spec['entities']['routes'][0]
                route['id'] += f'-candidate-{j}'
                route['memberIds'] = list(combined['entities']['routes'][0]['memberIds'])
                combined['entities']['routes'].append(route)
                combined['views'][0]['routeIds'].append(route['id'])
                combined['task']['primaryContent'].append({'kind': 'route', 'id': route['id']})
                for group in combined['groups']:
                    group['routeIds'].append(route['id'])
                    for member in group['members']:
                        member['routeIds'].append(route['id'])
        specs.append(namespace(combined, f'target-{index}-'))
    return specs, reports


def append_specs(base, fragments):
    for fragment in fragments:
        base['sources'].extend(fragment['sources'])
        base['groups'].extend(fragment['groups'])
        for bucket in base['entities']:
            base['entities'][bucket].extend(fragment['entities'][bucket])
        for key in ('evidence', 'primaryContent'):
            base['task'][key].extend(fragment['task'][key])
        for key in ('placeIds', 'routeIds', 'regionIds', 'groupIds'):
            base['views'][0].setdefault(key, []).extend(fragment['views'][0].get(key, []))
    # Area POIs and target waypoints can refer to the same OSM object. Keep one
    # identity on the map while preserving all group/route references.
    waypoints = {(p['properties'].get('osmType'), p['properties'].get('osmId')): p
                 for p in base['entities']['places'] if p.get('properties', {}).get('routeWaypoint')
                 and p['properties'].get('osmType') and p['properties'].get('osmId')}
    remap = {}
    kept = []
    for place in base['entities']['places']:
        props = place.get('properties', {})
        waypoint = waypoints.get((props.get('osmType'), props.get('osmId')))
        if waypoint and waypoint['id'] != place['id'] and not props.get('routeWaypoint'):
            remap[place['id']] = waypoint['id']
        else:
            kept.append(place)
    base['entities']['places'] = kept
    for group in base['groups']:
        for member in group['members']:
            member['placeId'] = remap.get(member['placeId'], member['placeId'])
    for view in base['views']:
        view['placeIds'] = list(dict.fromkeys(remap.get(p, p) for p in view.get('placeIds', [])))
    for item in base['task']['primaryContent']:
        if item['kind'] == 'place':
            item['id'] = remap.get(item['id'], item['id'])
    base['task']['primaryContent'] = list({(p['kind'], p['id']): p for p in base['task']['primaryContent']}.values())
    return base
