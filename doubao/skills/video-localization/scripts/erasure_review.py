"""Bind Router crop reviews and any repair request to the submitted targets."""
from bisect import bisect_left
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import time

from decide_erasure import run_requests
from erase_plan import OCR_PADDING_SECONDS, clip_segment, compile_plan, frame_times
from erasure_queue import interval_request
from prepare_input import read_result
from prepare_media import save_json
from review_erasure import (ERASURE_REVIEW_PROMPT, LEGACY_ERASURE_REVIEW_PROMPT, PRE_SHARED_ERASURE_REVIEW_PROMPT,
                            PREVIOUS_FIRST_PASS_REVIEW_PROMPT, REVIEW_PANEL_TOP, cached_original,
                            cropped_review_prompt, probe, write_previews)
from recheck_ocr import map_board_bbox

PREVIOUS_REVIEW_PROMPT_SHA256 = '666d45a9f56fdb90e559ae62fef2e0d0deeb4b9aa5919720f8830eac44b62a90'
LEGACY_REVIEW_PROMPT_SHA256 = hashlib.sha256(LEGACY_ERASURE_REVIEW_PROMPT.encode()).hexdigest()
SAVED_REVIEW_PROMPTS = {
    PREVIOUS_REVIEW_PROMPT_SHA256: LEGACY_ERASURE_REVIEW_PROMPT,
    LEGACY_REVIEW_PROMPT_SHA256: LEGACY_ERASURE_REVIEW_PROMPT,
    hashlib.sha256(PRE_SHARED_ERASURE_REVIEW_PROMPT.encode()).hexdigest(): PRE_SHARED_ERASURE_REVIEW_PROMPT,
    hashlib.sha256(PREVIOUS_FIRST_PASS_REVIEW_PROMPT.encode()).hexdigest(): PREVIOUS_FIRST_PASS_REVIEW_PROMPT,
}


def first_pass_review_progress(directory):
    if (directory / 'context-v4').is_dir():
        directory /= 'context-v4'
    try:
        draft = json.loads((directory / 'preview-progress.json').read_bytes())
        progress = {key: draft[key] for key in ('pages_prepared', 'pages_total')}
    except (OSError, ValueError, TypeError, KeyError):
        return None
    progress['phase'] = 'preview'
    if (directory / 'input.json').is_file():
        progress['phase'] = 'router'
        progress['router_pages_completed'] = len({file.name.split('-')[1]
                                                  for file in directory.glob('review-*-result.json')})
    return progress


def submitted_regions(media, targets, binding):
    version = binding.get('plan_version', 2)
    plan, _ = compile_plan(media, targets, default_padding=version in (3, 4),
                           padding_seconds=OCR_PADDING_SECONDS if version >= 4 else None)
    regions = []
    for index, (part, request) in enumerate(zip(binding['parts'], binding['requests'], strict=True)):
        projected = []
        parent = binding['original_parts'][part['parent_index']] if 'parent_index' in part else part
        for target in plan:
            local = clip_segment(target['segment'], parent)
            if local is None:
                continue
            if 'parent_index' in part:
                segments = interval_request({'segments': [local]}, part['trim_start'], part['trim_end'])['segments']
            else:
                segments = [local]
            projected.extend((target, segment) for segment in segments)
        for (target, expected), segment in zip(projected, request['segments'], strict=True):
            if segment != expected:
                raise ValueError('擦除验收目标与实际提交的范围不匹配')
            if segment['start_time'] < segment['end_time']:
                regions.append((index, target, segment))
    return regions


def legacy_submitted_samples(media, regions, parts):
    rate = Fraction(media['video']['avg_frame_rate'])
    if rate <= 0:
        raise ValueError('擦除验收需要有效的源片帧率')
    samples = []
    for index, target, segment in regions:
        offset = parts[index]['start_time']
        start = segment['start_time'] + offset
        stop = min(parts[index]['end_time'], segment['end_time'] + offset)
        if stop <= start:
            continue
        left, right = max(start, target['start']), min(stop, target['end'])
        # Padding-only intersections do not provide evidence of the original glyph.
        visible = left < right or target['start'] == target['end'] and start <= left < stop
        if not visible:
            left, right = start, stop
        positions = (1 / 6, .5, 5 / 6) if visible and right - left > 2 * OCR_PADDING_SECONDS else (.5,)
        first, last = math.ceil(round(start * rate, 4)), math.ceil(round(stop * rate, 4)) - 1
        if last < first:
            continue  # No source frame in this submitted segment.
        frames = {min(last, max(first, round((left + position * (right - left)) * rate)))
                  for position in positions}
        for frame in sorted(frames):
            samples.append({'target_id': target['id'], 'text': target.get('text'),
                            'bbox': target['clipped_bbox'], 'time': round(float(frame / rate), 6),
                            'part': index, 'segment': {'start_time': round(start, 6),
                                                      'end_time': round(stop, 6)},
                            'submitted_segment': segment, 'ocr_overlap': visible})
    covered = {sample['target_id'] for sample in samples if sample['ocr_overlap']}
    return [sample for sample in samples if sample['ocr_overlap'] or sample['target_id'] not in covered]


def nearest_frame(times, time, first, last):
    right = bisect_left(times, time, first, last + 1)
    return min((max(first, right - 1), min(last, right)), key=lambda i: abs(times[i] - time))


def submitted_samples(regions, parts, times):
    windows = []
    for index, target, segment in regions:
        offset = parts[index]['start_time']
        start = round(segment['start_time'] + offset, 6)
        stop = round(min(parts[index]['end_time'], segment['end_time'] + offset), 6)
        observed_start, observed_end = round(target['start'], 6), round(target['end'], 6)
        if observed_start == observed_end and start <= observed_start < stop:
            first = last = nearest_frame(times, observed_start, 0, len(times) - 1)
            if not start <= times[first] < stop:
                continue
        else:
            first = bisect_left(times, max(start, observed_start))
            last = bisect_left(times, min(stop, observed_end)) - 1
            if first > last:
                continue
        entry = {'target_id': target['id'], 'text': target.get('text'), 'bbox': target['clipped_bbox'],
                 'part': index, 'segment': {'start_time': start, 'end_time': stop},
                 'submitted_segment': segment, 'ocr_overlap': True}
        windows.append((first, last, entry))

    # The earliest ending window fixes the right edge of its group. All windows
    # containing that frame can share one sample without increasing the count.
    groups = []
    for window in sorted(windows, key=lambda window: window[1]):
        if not groups or window[0] > groups[-1][0][1]:
            groups.append([])
        groups[-1].append(window)
    samples = []
    for group in groups:
        first = max(window[0] for window in group)
        last = group[0][1]
        middle = (times[first] + times[last]) / 2
        time = times[nearest_frame(times, middle, first, last)]
        samples.extend(dict(entry, time=time) for _, _, entry in group)
    return samples


def parse_page(result, entries, *, legacy_damage=False):
    expected = {(f"R{entry['row']:02d}", entry['box'], entry['target_id']): entry for entry in entries}
    seen = {}
    try:
        for content in read_result(Path(result['result_file']))['contents']:
            content = content.strip()
            if content.startswith('```') and content.endswith('```'):
                content = '\n'.join(content.splitlines()[1:-1])
            rows = json.loads(content)
            if not isinstance(rows, list):
                raise ValueError('review array expected')
            for row in rows:
                key = (row['row'], row['box'], row['target_id'])
                if (key not in expected or key in seen
                        or row['decision'] not in ('clean', 'residue', 'uncertain')
                        or not isinstance(row['evidence'], str) or not row['evidence'].strip()):
                    raise ValueError('invalid review row')
                entry = {**expected[key], 'decision': row['decision'], 'evidence': row['evidence']}
                if 'context_bbox' in entry:
                    attachment = row['outside_attachment']
                    status = attachment['decision']
                    evidence = attachment['evidence']
                    bounds = attachment['bbox']
                    if (status not in ('none', 'present', 'uncertain') or not isinstance(evidence, str)
                            or status != 'none' and not evidence.strip()):
                        raise ValueError('invalid attachment finding')
                    finding = {'decision': status, 'evidence': evidence}
                    if status == 'present':
                        mapped = map_board_bbox(bounds, entry['review_board_size'],
                                                entry['review_panel_bbox'], entry['context_bbox'])
                        x1, y1, x2, y2 = entry['bbox']
                        if x1 <= mapped[0] and y1 <= mapped[1] and mapped[2] <= x2 and mapped[3] <= y2:
                            raise ValueError('attachment is inside submitted box')
                        finding['bbox'] = mapped
                        finding['visible_bbox'] = [min(x1, finding['bbox'][0]), min(y1, finding['bbox'][1]),
                                                   max(x2, finding['bbox'][2]), max(y2, finding['bbox'][3])]
                    elif bounds is not None:
                        raise ValueError('unexpected attachment bounds')
                    entry['outside_attachment'] = finding
                if legacy_damage:
                    damaged = row['damaged']
                    damage_evidence = row.get('damage_evidence')
                    if (damaged is not None and type(damaged) is not bool
                            or damaged is True and (not isinstance(damage_evidence, str)
                                                   or not damage_evidence.strip())):
                        raise ValueError('invalid legacy damage evidence')
                    entry.update(damaged=damaged, damage_evidence=damage_evidence)
                seen[key] = entry
        if len(seen) != len(expected):
            raise ValueError('missing review rows')
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return [{**entry, 'decision': 'uncertain', 'issue': 'invalid_router_response'}
                for entry in entries]
    return [seen[key] for key in expected]


def split_review_page(image_path, entries, review_prompt):
    from PIL import Image

    image_path = Path(image_path)
    middle = len(entries) // 2
    split_y = entries[middle]['review_panel_bbox'][1] - REVIEW_PANEL_TOP
    with Image.open(image_path) as board:
        for number, (rows, top, bottom) in enumerate((
                (entries[:middle], 0, split_y), (entries[middle:], split_y, board.height)), 1):
            path = image_path.with_name(f'{image_path.stem}-split-{number}.png')
            if not path.is_file():
                temporary = path.with_suffix('.png.part')
                try:
                    board.crop((0, top, board.width, bottom)).save(temporary, format='PNG')
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
            size = [board.width, bottom - top]
            adjusted = []
            for entry in rows:
                x0, y0, x1, y1 = entry['review_panel_bbox']
                adjusted.append({**entry, 'review_panel_bbox': [x0, y0 - top, x1, y1 - top],
                                 'review_board_size': size})
            yield path.stem, (str(path), cropped_review_prompt(review_prompt, adjusted, size)), adjusted


def review_crops(media, video, regions, parts, output, wait_seconds, *, source_cache):
    directory = Path(output)
    directory.mkdir(exist_ok=True)
    summary_path = directory / 'summary.json'
    manifest_path = directory / 'input.json'
    sample_plan_path = directory / 'sample-plan.json'
    manifest = read_result(manifest_path)
    if manifest and manifest.get('schema_version', 1) < 4:
        # Keep old requests intact; their coordinates used a different convention.
        return review_crops(media, video, regions, parts, directory / 'context-v4', wait_seconds,
                            source_cache=source_cache)
    # Save the exact image/prompt pairing before sending any request, so resuming
    # can only query tasks associated with those files.
    source = media['source']
    local = source.get('path')
    source = local if local and Path(local).is_file() else source['url']
    video = Path(video)
    info = video.stat()
    previous_inputs = manifest['inputs'] if manifest else read_result(sample_plan_path)
    # Old checkpoints already bind their page numbers and, once submitted, their TaskIds.
    legacy = (previous_inputs.get('preview_version') == 4
              or not previous_inputs and (directory / 'preview-progress.json').is_file())
    preview_version = 4 if legacy else previous_inputs.get('preview_version', 6)
    saved_prompt_hash = previous_inputs.get('prompt_sha256')
    if legacy and not previous_inputs:
        saved_prompt_hash = LEGACY_REVIEW_PROMPT_SHA256
    if saved_prompt_hash in SAVED_REVIEW_PROMPTS:
        review_prompt = SAVED_REVIEW_PROMPTS[saved_prompt_hash]
        prompt_hash = saved_prompt_hash
    else:
        review_prompt = ERASURE_REVIEW_PROMPT
        prompt_hash = hashlib.sha256(review_prompt.encode()).hexdigest()
    inputs = {'source': source, 'video': str(video), 'video_bytes': info.st_size,
              'video_mtime_ns': info.st_mtime_ns, 'preview_version': preview_version,
              'prompt_sha256': prompt_hash}
    started = time.monotonic()
    original = None
    if legacy:
        inputs['samples'] = legacy_submitted_samples(media, regions, parts) if regions else []
    else:
        offsets = [(part['start_time'], part['end_time']) for part in parts]
        inputs['regions_sha256'] = hashlib.sha256(json.dumps([regions, offsets], sort_keys=True).encode()).hexdigest()
        if previous_inputs:
            inputs['samples'] = previous_inputs['samples']
        else:
            original = cached_original(media['source'], source_cache)
            inputs['samples'] = submitted_samples(regions, parts, frame_times(original, [])) if regions else []
            save_json(sample_plan_path, inputs)
    if previous_inputs and previous_inputs != inputs:
        raise ValueError('擦除验收输入已变化，不能复用已提交的 Router 任务')
    if not manifest:
        original = original or cached_original(media['source'], source_cache)
        original_info = probe(original, 'original', include_stream_count=True)
        result_info = probe(video, 'erased', include_stream_count=True)
        times = {}
        for sample in inputs['samples']:
            times.setdefault(sample['time'], []).append(sample)
        checkpoint = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        pictures, prompts = write_previews(original, video, sorted(times.items()), original_info, result_info,
                                           directory, cropped=True, checkpoint=checkpoint,
                                           use_first_video_stream=not legacy, review_prompt=review_prompt,
                                           rows_per_page=12 if preview_version >= 6 else 7)
        manifest = {'schema_version': 4, 'inputs': inputs, 'pictures': pictures, 'prompts': prompts,
                    'preview_seconds': time.monotonic() - started}
        save_json(manifest_path, manifest)
        sample_plan_path.unlink(missing_ok=True)
    previous = read_result(summary_path)
    if previous.get('status') == 'completed':
        return previous
    requests = {Path(image).stem: (image, Path(prompt).read_text(encoding='utf-8'))
                for image, prompt in zip(manifest['pictures'], manifest['prompts'], strict=True)}
    deadline = time.monotonic() + wait_seconds if wait_seconds else None
    results = run_requests(directory, requests, deadline, adaptive=True)
    mapping = read_result(directory / 'frame-map.json')['frames']
    def page_rows(result, entries):
        if result['status'] == 'completed':
            return parse_page(result, entries, legacy_damage=manifest.get('schema_version', 1) == 1)
        return [{**entry, 'decision': 'uncertain', 'issue': 'router_' + result['status']} for entry in entries]

    pages, split_pages, split_requests = {}, {}, {}
    for page, (name, (image, _)) in enumerate(requests.items(), 1):
        entries = [entry for entry in mapping if entry['page'] == page]
        pages[page] = page_rows(results[name], entries)
        if len(entries) > 7 and pages[page][0].get('issue') == 'invalid_router_response':
            split_pages[page] = []
            for split_name, request, adjusted in split_review_page(image, entries, review_prompt):
                split_pages[page].append((split_name, adjusted))
                split_requests[split_name] = request
    if split_requests:
        split_results = run_requests(directory, split_requests, deadline, adaptive=True)
        for page, splits in split_pages.items():
            pages[page] = [row for name, entries in splits for row in page_rows(split_results[name], entries)]
        results.update(split_results)
    pending = any(result['status'] == 'waiting' for result in results.values())
    rows = [row for page in pages.values() for row in page]
    summary = {'status': 'waiting' if pending else 'completed', 'rows': rows, 'router': results,
               'frame_count': len({sample['time'] for sample in inputs['samples']}),
               'summary_file': str(summary_path), 'frame_map': str(directory / 'frame-map.json')}
    if 'preview_seconds' in manifest:
        summary['preview_seconds'] = manifest['preview_seconds']
    findings = [{key: row[key] for key in ('target_id', 'time', 'part', 'segment', 'bbox',
                                          'context_bbox', 'outside_attachment') if key in row}
                for row in rows if row.get('outside_attachment', {}).get('decision') == 'present']
    suggestions = directory / 'supplemental-boxes.json'
    save_json(suggestions, findings)
    summary['supplemental_boxes'] = str(suggestions)
    save_json(summary_path, summary)
    return summary


def repair_requests(rows, regions):
    residual_ids = {row['target_id'] for row in rows
                    if row['decision'] == 'residue' and row.get('damaged', False) is False}
    requests = {}
    for part, target, segment in regions:
        if target['id'] in residual_ids:
            requests.setdefault(part, {})[target['id']] = {'mode': 'selected', 'segments': [segment]}
    return requests


def affected_samples(samples, requests, parts):
    segments_by_part = {part: [segment for request in targets.values() for segment in request['segments']]
                        for part, targets in requests.items()}
    affected = []
    for sample in samples:
        part = sample['part']
        if part not in requests:
            continue
        instant = round(sample['time'] - parts[part]['start_time'], 6)
        [box] = sample['submitted_segment']['erase_ratio_location']
        for segment in segments_by_part[part]:
            [repair_box] = segment['erase_ratio_location']
            if (segment['start_time'] <= instant < segment['end_time']
                    and box['top_left_x'] < repair_box['bottom_right_x']
                    and repair_box['top_left_x'] < box['bottom_right_x']
                    and box['top_left_y'] < repair_box['bottom_right_y']
                    and repair_box['top_left_y'] < box['bottom_right_y']):
                affected.append(sample)
                break
    return affected
