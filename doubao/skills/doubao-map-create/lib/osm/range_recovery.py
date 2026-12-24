"""一次有界地点补查；仅唯一匹配时扩充自动路网查询范围。"""
import math
from places import candidates, place_position, places_query
from routing import network_query

EXPANSION_METERS = 5000
ROAD_MARGIN_METERS = 500


def padded_bbox(bbox, meters):
    south, west, north, east = bbox
    dy = meters / 111320
    dx = dy / max(.01, math.cos(math.radians(max(abs(south), abs(north)))))
    return [max(-85, south-dy), max(-180, west-dx), min(85, north+dy), min(180, east+dx)]


def combine(original, extra):
    merged = {(e['type'], e['id']): e for response in (original, extra)
              for e in response['data']['result']['elements']}
    return {**original, 'data': {**original['data'], 'result': {
        **original['data']['result'], 'elements': list(merged.values())}}}


def recover_range(response, targets, reports, bbox, fetch):
    """fetch(query, stage) returns validated response. Never expands raw user QL."""
    missing = []
    for target, report in zip(targets, reports):
        for dropped in report.get('dropped', []):
            if dropped.get('reason') != 'point_not_found':
                continue
            item = target['via'][dropped['index']]
            if item.get('kind', 'point') == 'point' and item not in missing:
                missing.append({k: v for k, v in item.items() if k != 'kind'})
    if not missing:
        return response, None
    search = padded_bbox(bbox, EXPANSION_METERS)
    diagnostic = {'status': 'no_match', 'originalBbox': list(bbox), 'searchBbox': search,
                  'maxExpansionMeters': EXPANSION_METERS, 'matched': [], 'unresolved': []}
    probe = fetch(places_query(missing, search), 'range-places')
    elements = combine(response, probe)['data']['result']['elements']
    positions = []
    for item in missing:
        found = candidates(elements, item)
        valid = []
        for element in found:
            try:
                pos = place_position(element, elements)
            except ValueError:
                continue
            if search[1] <= pos[0] <= search[3] and search[0] <= pos[1] <= search[2]:
                valid.append((element, pos))
        # Count all matching objects, including malformed geometry; do not guess.
        if len(found) != 1 or len(valid) != 1:
            diagnostic['unresolved'].append({'name': item['name'], 'reason':
                'point_ambiguous' if len(found) > 1 else 'point_geometry_missing' if found else 'point_not_found'})
            continue
        element, pos = valid[0]
        positions.append(pos)
        diagnostic['matched'].append({'name': item['name'], 'osm_type': element['type'],
                                      'osm_id': element['id'], 'position': pos})
    if not positions:
        # Preserve ambiguous exact candidates so fallback cannot mistake them for absence.
        return combine(response, probe), diagnostic
    south, west, north, east = bbox
    for lon, lat in positions:
        pad = padded_bbox([lat, lon, lat, lon], ROAD_MARGIN_METERS)
        south, west = min(south, pad[0]), min(west, pad[1])
        north, east = max(north, pad[2]), max(east, pad[3])
    expanded = [max(search[0], south), max(search[1], west), min(search[2], north), min(search[3], east)]
    itinerary = [p for t in targets for p in t.get('via', [])]
    roads = fetch(network_query(itinerary, expanded), 'range-network')
    diagnostic.update(status='retried', effectiveBbox=expanded)
    # Keep all probe candidates: unresolved ambiguity must not silently disappear
    # merely because the subsequent, smaller road request omitted one candidate.
    return combine(combine(response, probe), roads), diagnostic


BOUNDARY_MARGIN_METERS = 500


def recover_network_range(response, targets, reports, bbox, original_bbox, fetch):
    """Retry once when an unresolved route reaches the query boundary."""
    affected = [r for r in reports if any(
        g.get('kind') == 'network'
        and g.get('reason') == 'unresolved_network_gap' for g in r.get('gaps', []))]
    if not affected:
        return response, None
    ids = {str(i) for r in affected for i in r.get('way_ids', [])}
    inner = padded_bbox(bbox, -BOUNDARY_MARGIN_METERS)
    touches = any(
        not (inner[1] < p['lon'] < inner[3] and inner[0] < p['lat'] < inner[2])
        for e in response['data']['result']['elements']
        if e.get('type') == 'way' and str(e['id']) in ids
        for p in e.get('geometry', []) if p and 'lon' in p and 'lat' in p)
    if not touches:
        return response, None
    # All retries share the original five-kilometre ceiling; never grow repeatedly.
    expanded = padded_bbox(original_bbox, EXPANSION_METERS)
    if all(abs(a-b) < 1e-9 for a, b in zip(expanded, bbox)):
        return response, None
    itinerary = [p for t in targets for p in t.get('via', [])]
    roads = fetch(network_query(itinerary, expanded), 'boundary-network')
    diagnostic = {'status': 'retried', 'reason': 'unresolved_route_near_boundary',
                  'originalBbox': list(bbox), 'effectiveBbox': expanded,
                  'maxExpansionMeters': EXPANSION_METERS,
                  'boundaryMarginMeters': BOUNDARY_MARGIN_METERS}
    return combine(response, roads), diagnostic


def network_recovery_improves(before, after):
    """Accept only improvement without losing existing matches or route quality."""
    def score(report):
        gaps = report.get('gaps', [])
        return (sum(g.get('distanceMeters', 0) for g in gaps if not g.get('drawn')),
                sum(g.get('distanceMeters', 0) for g in gaps), len(gaps))
    improved = False
    for old, new in zip(before, after):
        if old.get('status') == 'ok' and new.get('status') != 'ok':
            return False
        if not set(old.get('accepted_indices', [])) <= set(new.get('accepted_indices', [])):
            return False
        if score(new) > score(old):
            return False
        improved |= score(new) < score(old)
    return improved
