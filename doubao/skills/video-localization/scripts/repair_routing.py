"""Select the repair method from the original pixels around each repair window."""
import math
from pathlib import Path

from prepare_input import read_result
from prepare_media import save_json
from review_erasure import ReviewError, cached_original


BACKGROUND_BAND = 4
MAX_COLOR_RANGE = 12
MAX_PIXEL_STEP = 5


def local_box(window, stamp):
    bounds = window['bbox']
    if 'motion' not in window:
        return bounds
    rounding = (math.floor, math.floor, math.ceil, math.ceil)
    values = [round_edge(float(f'{slope:.12g}') * stamp + float(f'{offset:.12g}'))
              for (slope, offset), round_edge in zip(window['motion'], rounding, strict=True)]
    left, top, right, bottom = bounds
    return [max(left, min(right, values[0])), max(top, min(bottom, values[1])),
            max(left, min(right, values[2])), max(top, min(bottom, values[3]))]


def has_ocr_anchors(window, target, ocr):
    members = target.get('source_ids', [])
    if not members or any(identity not in ocr for identity in members):
        return False
    # The submitted aggregate covers the whole trajectory. Validate the smaller
    # moving box against the original OCR observations before sampling between them.
    aggregate_left, aggregate_top, aggregate_right, aggregate_bottom = target['bbox']
    anchor_window = {**window, 'bbox': target['bbox']}
    for identity in members:
        _, _, stamp, _, bbox = ocr[identity]
        left, top, right, bottom = local_box(anchor_window, stamp)
        if not (left <= max(aggregate_left, bbox[0]) < min(aggregate_right, bbox[2]) <= right
                and top <= max(aggregate_top, bbox[1]) < min(aggregate_bottom, bbox[3]) <= bottom):
            return False
    return True


def flat_background(frame, bbox, cv2, np):
    height, width = frame.shape[:2]
    left, top, right, bottom = bbox
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        return False
    if sum((left > 0, top > 0, right < width, bottom < height)) < 2:
        return False
    band = BACKGROUND_BAND
    x0, y0 = max(0, left - band), max(0, top - band)
    x1, y1 = min(width, right + band), min(height, bottom + band)
    crop = frame[y0:y1, x0:x1].astype(np.float32)
    ring = np.ones(crop.shape[:2], dtype=bool)
    ring[top-y0:bottom-y0, left-x0:right-x0] = False
    low, high = np.percentile(crop[ring], (5, 95), axis=0)
    if np.max(high - low) > MAX_COLOR_RANGE:
        return False
    smooth = cv2.GaussianBlur(crop, (3, 3), 0.8)
    dx = np.abs(smooth[:, 1:] - smooth[:, :-1])[ring[:, 1:] & ring[:, :-1]]
    dy = np.abs(smooth[1:] - smooth[:-1])[ring[1:] & ring[:-1]]
    return max(dx.max(initial=0), dy.max(initial=0)) <= MAX_PIXEL_STEP


def flat_window(capture, window, size, duration, frame_step, cv2, np):
    start, end = (round(window[key], 6) for key in ('start', 'end'))
    # Seek before the window so a seek that lands after its first frame is detectable.
    if not capture.set(cv2.CAP_PROP_POS_MSEC, max(0, start - 0.5) * 1000):
        return False
    checked, previous = False, -1
    while True:
        ok, frame = capture.read()
        if not ok:
            return checked and abs(duration - previous) <= frame_step + 1e-6
        stamp = round(capture.get(cv2.CAP_PROP_POS_MSEC) / 1000, 6)
        if (not math.isfinite(stamp) or stamp <= previous or (previous == -1 and stamp > start)
                or frame.shape[:2] != size):
            return False
        previous = stamp
        if stamp >= end:
            return checked
        if stamp >= start:
            if not flat_background(frame, local_box(window, stamp), cv2, np):
                return False
            checked = True


def route_repairs(work, media, targets, windows, frame_step):
    work = Path(work)
    path = work / 'erasure-repair-routing.json'
    binding = {'source': media['source'], 'windows': windows}
    saved = read_result(path)
    if saved:
        if saved['input'] != binding:
            raise ValueError('补擦范围或来源已变化，不能复用原补擦路由')
        return saved['methods']

    methods = dict.fromkeys((window['key'] for window in windows), 'mediakit')
    try:
        import cv2
        import numpy as np
        source = cached_original(media['source'], work / 'media')
    except (ImportError, OSError, ReviewError):
        source = None
    if source is not None:
        targets_by_id = {target['id']: target for target in targets}
        ocr = {row[0]: row for row in read_result(work / 'ocr-routing.json').get('router_candidates', [])}
        size = (media['video']['height'], media['video']['width'])
        capture = cv2.VideoCapture(str(source), cv2.CAP_FFMPEG)
        try:
            for window in windows:
                if 'motion' in window and not has_ocr_anchors(window, targets_by_id[window['target_id']], ocr):
                    continue
                try:
                    flat = flat_window(capture, window, size, media['duration'], frame_step, cv2, np)
                except cv2.error:
                    flat = False
                if flat:
                    methods[window['key']] = 'ffmpeg'
        finally:
            capture.release()

    # A target can cross a shard boundary. Route all of its pieces together.
    mediakit_targets = {window['target_id'] for window in windows if methods[window['key']] == 'mediakit'}
    for window in windows:
        if window['target_id'] in mediakit_targets:
            methods[window['key']] = 'mediakit'
    save_json(path, {'input': binding, 'methods': methods})
    return methods
