"""Generate time-aligned text erasure boxes for Router-confirmed moving watermarks."""
from collections import defaultdict
from itertools import combinations
import json
import math
from statistics import median


OCRS_PER_BOX = 2
FIT_SAMPLES = 64
HORIZONTAL_MARGIN = 9
VERTICAL_MARGIN = 14


def load_tracks(work, candidates):
    path = work / 'moving-watermarks.json'
    if not path.exists():
        return []
    return validate_tracks(json.loads(path.read_text(encoding='utf-8')), candidates)


def validate_tracks(tracks, candidates):
    if not isinstance(tracks, list):
        raise ValueError('moving-watermarks.json 须为数组')
    candidates_by_id = {row[0]: row for row in candidates}
    used = set()
    for track in tracks:
        if (not isinstance(track, dict) or set(track) != {'text', 'ocr_ids', 'reason'}
                or not isinstance(track['text'], str) or not track['text'].strip()
                or not isinstance(track['reason'], str) or not track['reason'].strip()
                or not isinstance(track['ocr_ids'], list) or not track['ocr_ids']):
            raise ValueError('移动文字水印须填写 text、ocr_ids 和 Router 的可见依据 reason')
        for identity in track['ocr_ids']:
            if not isinstance(identity, str) or identity not in candidates_by_id or identity in used:
                raise ValueError(f'移动水印的 OCR ID 缺失、重复或属于已对齐的对白：{identity}')
            used.add(identity)
        full_text_times = {candidates_by_id[identity][2] for identity in track['ocr_ids']
                           if candidates_by_id[identity][1].strip() == track['text'].strip()}
        if len(full_text_times) < 2:
            raise ValueError(f'{track["text"]} 需要至少两个不同时间的完整 OCR 框来拟合移动轨迹')
    return tracks


def propose_tracks(candidates):
    by_text = defaultdict(list)
    for row in candidates:
        if row[1].strip():
            by_text[row[1].strip()].append(row)
    by_id = {row[0]: row for row in candidates}
    proposed = []
    assigned = set()
    for text, matches in sorted(by_text.items(), key=lambda item: -len(item[1])):
        anchors = [row for row in matches if row[0] not in assigned]
        stamps = {row[2] for row in anchors}
        if len(stamps) < 3:
            continue
        ids = {row[0] for row in anchors}
        edges = fit_edges({'text': text, 'ocr_ids': sorted(ids)}, by_id)
        duration = max(stamps) - min(stamps)
        if (abs(edges[0][0]) * duration < 2 * HORIZONTAL_MARGIN
                and abs(edges[1][0]) * duration < 2 * VERTICAL_MARGIN):
            continue
        start = min(stamps)
        stop = max(row[3] for row in anchors)
        members = []
        for row in candidates:
            identity, observed, time, _, (left, top, right, bottom) = row
            if identity in assigned or not start <= time <= stop:
                continue
            if identity in ids:
                members.append(row)
                continue
            if not set(observed.strip()) & set(text):
                continue
            l, t, r, b = [slope * time + offset for slope, offset in edges]
            if (l - HORIZONTAL_MARGIN <= (left + right) / 2 <= r + HORIZONTAL_MARGIN
                    and t - VERTICAL_MARGIN <= (top + bottom) / 2 <= b + VERTICAL_MARGIN):
                members.append(row)
        proposed.append({'text': text, 'candidates': members})
        assigned.update(row[0] for row in members)
    return proposed


def fit_edges(track, candidates):
    by_time = defaultdict(list)
    for identity in track['ocr_ids']:
        _, text, time, _, bounds = candidates[identity]
        if text.strip() == track['text'].strip():
            by_time[time].append(bounds)
    anchors = [(time, [median(edge) for edge in zip(*boxes)]) for time, boxes in sorted(by_time.items())]
    if len(anchors) > FIT_SAMPLES:
        last = len(anchors) - 1
        anchors = [anchors[index * last // (FIT_SAMPLES - 1)] for index in range(FIT_SAMPLES)]
    edges = []
    for edge in range(4):
        slope = median((box2[edge] - box1[edge]) / (t2 - t1)
                       for (t1, box1), (t2, box2) in combinations(anchors, 2))
        offset = median(bounds[edge] - slope * time for time, bounds in anchors)
        edges.append((slope, offset))
    return edges


def track_targets(track, candidates, members, start, end, width, height):
    edges = fit_edges(track, candidates)
    ordered = sorted(members, key=lambda row: (row['start'], row['end'], row['id']))
    groups = []
    group_end = 0
    for row in ordered:
        if (not groups or (len(groups[-1]) >= OCRS_PER_BOX and row['start'] >= group_end
                           and row['start'] != groups[-1][-1]['start'])):
            groups.append([])
            group_end = 0
        groups[-1].append(row)
        group_end = max(group_end, row['end'])

    # Keep the continuous track covered through gaps between OCR observations.
    cuts = [start, *((max(row['end'] for row in group) + following[0]['start']) / 2
                     for group, following in zip(groups, groups[1:])), end]
    targets = []
    for group, left_time, right_time in zip(groups, cuts[:-1], cuts[1:], strict=True):
        if not left_time < right_time:
            raise ValueError(f'{track["text"]} 的 OCR 组没有有效擦除时段')
        boxes = [row['bbox'] for row in group]
        boxes.extend([slope * time + offset for slope, offset in edges] for time in (left_time, right_time))
        left, top, right, bottom = zip(*boxes)
        bounds = [
            max(0, math.floor(min(left) - HORIZONTAL_MARGIN)),
            max(0, math.floor(min(top) - VERTICAL_MARGIN)),
            min(width, math.ceil(max(right) + HORIZONTAL_MARGIN)),
            min(height, math.ceil(max(bottom) + VERTICAL_MARGIN)),
        ]
        if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
            raise ValueError(f'{group[0]["id"]} 所在移动水印组没有画面内的擦除框')
        # Expand each fitted edge enough to cover the observed boxes at their timestamps.
        motion = []
        for index, (slope, offset) in enumerate(edges):
            outward = -1 if index < 2 else 1
            margin = (HORIZONTAL_MARGIN, VERTICAL_MARGIN)[index % 2]
            observed_offsets = [row['bbox'][index] - slope * row['start'] for row in group]
            outer_offset = outward * max(outward * value for value in [offset, *observed_offsets])
            motion.append([slope, outer_offset + outward * margin])
        targets.append({'id': f'moving-{group[0]["id"]}', 'text': track['text'],
                        'source_ids': [row['id'] for row in group], 'reason': track['reason'],
                        'start': left_time, 'end': right_time, 'bbox': bounds,
                        'ocr_bbox': bounds, 'padding_window': None, 'motion': motion})
    return targets
