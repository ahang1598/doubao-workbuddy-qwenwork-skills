"""Bounded routing search with explicit schematic display for remaining via gaps."""
import math
from collections import defaultdict, deque
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

MAX_ACCESS_METERS = 1000
MAX_NETWORK_GAP_METERS = 100
MAX_TOTAL_GAP_METERS = 500
MAX_GAP_RATIO = 0.25


class GapPlanner:
    def __init__(self, network, distance):
        self.network, self.distance = network, distance
        self.extra = None
        self.obstacles = []
        for element in network.elements:
            tags = element.get('tags', {})
            allowed = tags.get('foot') in {'yes', 'designated', 'permissive'}
            denied = tags.get('foot') in {'no', 'private'} or tags.get('access') in {'no', 'private'} and not allowed
            barrier = tags.get('barrier') and not allowed
            if not (denied or barrier or tags.get('waterway') or tags.get('natural') in {'water', 'cliff'}):
                continue
            points = [(p['lon'], p['lat']) for p in element.get('geometry', []) if p and 'lon' in p and 'lat' in p]
            if len(points) > 2 and points[0] == points[-1] and tags.get('natural') == 'water':
                geometry = Polygon(points)
            elif len(points) >= 2:
                geometry = LineString(points)
            elif 'lon' in element and 'lat' in element:
                geometry = Point(element['lon'], element['lat'])
            else:
                continue
            self.obstacles.append(geometry.buffer(0.00002))
        self.obstacle_index = STRtree(self.obstacles)
        self.neighbors = defaultdict(set)
        self.reverse = defaultdict(list)
        for a, edges in network.adjacency.items():
            for b, length, way in edges:
                self.neighbors[a].add(b)
                self.neighbors[b].add(a)
                self.reverse[b].append((a, length, way))
        self.component = {}
        for node in sorted(network.nodes):
            if node in self.component:
                continue
            stack = [node]
            self.component[node] = node
            while stack:
                a = stack.pop()
                for b in self.neighbors[a]:
                    if b not in self.component:
                        self.component[b] = node
                        stack.append(b)

    def blocked(self, a, b):
        if a == b:
            return False
        return bool(len(self.obstacle_index.query(LineString([a, b]), predicate='intersects')))

    def bridges(self):
        if self.extra is not None:
            return self.extra
        self.extra = defaultdict(list)
        n = self.network
        endpoints = sorted(node for node in n.nodes if len(self.neighbors[node]) == 1)
        if not endpoints:
            return self.extra
        points = [Point(n.coordinates[node]) for node in endpoints]
        index = STRtree(points)
        node_ways = defaultdict(list)
        for way in n.ways.values():
            for node in (way['nodes'][0], way['nodes'][-1]):
                node_ways[node].append(way.get('tags', {}))
        def level(node):
            return {(t.get('layer', '0'), t.get('bridge', 'no'), t.get('tunnel', 'no')) for t in node_ways[node]}
        for i, a in enumerate(endpoints):
            lon, lat = n.coordinates[a]
            # A conservative geographic envelope; exact metre distance checked below.
            radius = MAX_NETWORK_GAP_METERS / (111320 * max(0.01, math.cos(math.radians(lat))))
            for j in sorted(index.query(points[i].buffer(radius).envelope)):
                if j <= i:
                    continue
                b = endpoints[j]
                if self.component[a] == self.component[b] or not level(a).intersection(level(b)):
                    continue
                length = self.distance(n.coordinates[a], n.coordinates[b])
                if length > MAX_NETWORK_GAP_METERS or self.blocked(n.coordinates[a], n.coordinates[b]):
                    continue
                self.extra[a].append((b, length, None))
                self.extra[b].append((a, length, None))
        return self.extra

    def solve(self, start, end, constraints):
        exact = self.network.shortest(start, end, constraints)
        if exact is not None:
            return exact
        candidate = self.network.shortest(start, end, constraints, self.bridges())
        if candidate is None:
            return None
        gap = sum(e[3] for e in candidate[1] if e[2] is None)
        real = sum(e[3] for e in candidate[1] if e[2] is not None)
        if gap > MAX_TOTAL_GAP_METERS or gap > real * MAX_GAP_RATIO:
            return None
        return candidate

    @staticmethod
    def reachable(start, adjacency):
        seen, queue = {start}, deque([start])
        while queue:
            for node, _, _ in adjacency.get(queue.popleft(), []):
                if node not in seen:
                    seen.add(node)
                    queue.append(node)
        return seen

    def fragments(self, start, end):
        """Keep real prefixes/suffixes around the nearest reachable frontier.

        No synthetic routing edge is returned; display assembly marks the gap schematic.
        Directed reachability prevents bypassing a one-way or access restriction.
        """
        n = self.network
        left = sorted(self.reachable(start, n.adjacency))
        right = sorted(self.reachable(end, self.reverse))
        if set(left) & set(right):
            return []
        # Project to local metres for nearest-neighbour selection, then measure exactly.
        latitude = (n.coordinates[start][1] + n.coordinates[end][1]) / 2
        scale = math.cos(math.radians(latitude))
        project = lambda node: Point(n.coordinates[node][0] * scale, n.coordinates[node][1])
        tree = STRtree([project(node) for node in right])
        pairs = [(self.distance(n.coordinates[a], n.coordinates[right[int(tree.nearest(project(a)))]]),
                  a, right[int(tree.nearest(project(a)))]) for a in left]
        _, a, b = min(pairs)
        prefix = n.shortest(start, a, [])[1]
        suffix = n.shortest(b, end, [])[1]
        return prefix + suffix


def assemble_parts(network, edges, matched, planner, distance, legs=None):
    parts, gaps = [], []
    network_gap_length = sum(e[3] for e in edges if e[2] is None)
    real_length = sum(e[3] for e in edges if e[2] is not None)
    draw_network_gaps = network_gap_length <= min(MAX_TOTAL_GAP_METERS, real_length * MAX_GAP_RATIO)
    def add(a, b, status):
        a, b = list(a), list(b)
        if a == b:
            return
        if parts and parts[-1]['status'] == status and parts[-1]['coordinates'][-1] == a:
            parts[-1]['coordinates'].append(b)
        else:
            parts.append({'status': status, 'coordinates': [a, b]})
    def gap(a, b, kind, draw):
        length = distance(a, b)
        if not length:
            return
        gaps.append({'kind': kind, 'distanceMeters': round(length, 1), 'drawn': True,
                     'from': list(a), 'to': list(b), 'status': 'unverified',
                     'reason': 'schematic_connection' if draw else ('known_barrier' if planner.blocked(a, b) else 'unresolved_network_gap')})
        # Display continuity does not change traversability or the original gap reason.
        add(a, b, 'schematic')
    # Preserve ordered visit boundaries, even when a leg has no real prefix/suffix.
    # Successful constrained paths can be partitioned at each accepted visit;
    # fragmented paths must supply their original leg boundaries explicitly.
    if legs is None:
        legs, cursor = [], 0
        current = matched[0]['node']
        for stop in matched[1:-1]:
            begin = cursor
            while current != stop['node'] and cursor < len(edges):
                current = edges[cursor][1]
                cursor += 1
            if current != stop['node']:
                raise ValueError('Accepted waypoint missing from ordered route edges')
            legs.append(edges[begin:cursor])
        legs.append(edges[cursor:])
    if len(legs) != len(matched) - 1:
        raise ValueError('Route leg count does not match accepted waypoints')
    def anchor(item):
        return item['original_coordinate'] if item['access_gap'] else item['coordinate']
    for index, (start, end, leg) in enumerate(zip(matched, matched[1:], legs)):
        previous = anchor(start)
        # At an interior off-network visit with no prefix, connect directly from
        # that visit to the next known fragment instead of retracing its access stub.
        if start['access_gap'] and (index == 0 or leg and leg[0][0] == start['node']):
            gap(previous, start['coordinate'], 'access', not planner.blocked(previous, start['coordinate']))
            previous = start['coordinate']
        for a, b, way, _ in leg:
            a, b = network.coordinates[a], network.coordinates[b]
            gap(previous, a, 'network', False)
            if way is None:
                gap(a, b, 'network', draw_network_gaps)
            else:
                add(a, b, 'resolved')
            previous = b
        # A missing suffix ends at the actual interior visit, not a detached snap.
        if index == len(legs) - 1 or leg and leg[-1][1] == end['node']:
            gap(previous, end['coordinate'], 'network', False)
            previous = end['coordinate']
        gap(previous, anchor(end), 'access' if end['access_gap'] else 'network',
            end['access_gap'] and not planner.blocked(previous, anchor(end)))
    return parts, gaps
