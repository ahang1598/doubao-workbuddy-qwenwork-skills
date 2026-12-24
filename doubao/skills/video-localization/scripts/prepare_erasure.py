#!/usr/bin/env python3
"""Collect fixed Router observations and validate the Agent's erasure decisions."""
import argparse
from bisect import bisect_left
import fcntl
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

from prepare_input import read_result
from prepare_media import digest, save_json
from state_io import StateError, read_json


PROMPT = Path(__file__).resolve().parents[1] / 'references/router-overview-prompt.txt'


def fingerprint(data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def inputs(work, media):
    from route_ocr import interval, route, subtitles

    ocr = subtitles(work / 'ocr-result.json')
    asr = subtitles(work / 'asr-result.json')
    rows = route(ocr, asr, [{'ocr_index': i, 'asr_indices': []} for i in range(len(ocr))])
    instructions = work / 'erasure-instructions.txt'
    return {
        'media': {key: media[key] for key in ('source', 'duration', 'video')},
        'asr': [[f'asr-{i}', row['subtitle_text'], *interval(row)] for i, row in enumerate(asr)],
        'ocr': rows['router_candidates'],
        'user_instructions': instructions.read_text(encoding='utf-8') if instructions.exists() else '',
        'router_prompt': PROMPT.read_text(encoding='utf-8').strip(),
    }


def render_overview(media, directory):
    from PIL import Image, ImageDraw
    from erase_plan import frame_times

    directory.mkdir(parents=True, exist_ok=True)
    source = media['source'].get('path')
    options = []
    if not source or not Path(source).is_file():
        source = media['source']['url']
        options = ['-rw_timeout', '10000000']
    stamps = frame_times(source, options)
    times = set()
    for i in range(24):
        instant = stamps[-1] * i / 23
        pos = bisect_left(stamps, instant)
        times.add(min(stamps[max(0, pos - 1):pos + 1], key=lambda t: abs(t - instant)))
    times = sorted(times)
    height = max(1, round(640 * media['video']['height'] / media['video']['width']))
    pages = []
    for offset in range(0, len(times), 12):
        batch = times[offset:offset + 12]
        sheet = Image.new('RGB', (640 * 3, (height + 24) * ((len(batch) + 2) // 3)), (22, 22, 22))
        for i, stamp in enumerate(batch):
            frame = directory / 'frame.png'
            result = subprocess.run([
                'ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', '-y', *options,
                '-ss', f'{max(0, stamp - 1e-6):.6f}', '-i', str(source), '-map', '0:v:0',
                '-frames:v', '1', '-update', '1', str(frame),
            ], capture_output=True)
            if result.returncode or not frame.is_file():
                raise ValueError(f'无法抽取原片 {stamp} 秒的首查帧')
            x, y = (i % 3) * 640, (i // 3) * (height + 24)
            with Image.open(frame) as image:
                sheet.paste(image.convert('RGB').resize((640, height), Image.Resampling.LANCZOS), (x, y + 24))
            ImageDraw.Draw(sheet).text((x + 6, y + 4), f'{stamp:.3f}s / context frame', fill='white')
        image = directory / f'overview-{len(pages):02d}.jpg'
        sheet.save(image, quality=90)
        pages.append({'image': str(image), 'sha256': digest(image), 'times': batch})
    (directory / 'frame.png').unlink(missing_ok=True)
    return pages


def observe(work, media, wait_seconds):
    from decide_erasure import run_requests

    binding = inputs(work, media)
    state_path = work / 'erasure-observation.json'
    state = read_result(state_path)
    if state:
        if state.get('input') != binding:
            raise ValueError('首查输入或固定提示词已变更，请使用新工作目录')
    else:
        state = {'input': binding, 'pages': render_overview(media, work / 'erasure-overview')}
        save_json(state_path, state)
    requests = {}
    for i, page in enumerate(state['pages']):
        if digest(page['image']) != page['sha256']:
            raise ValueError('首查雪碧图已变更，请使用新工作目录')
        prompt = binding['router_prompt']
        if binding['user_instructions']:
            prompt += '\n\n用户本次指定的处理范围与例外：\n' + binding['user_instructions']
        prompt += '\n\n图格原片时刻（秒，从左至右、从上至下）：' + json.dumps(page['times'])
        name = f'router-overview-{i:03d}'
        (work / f'{name}-prompt.txt').write_text(prompt, encoding='utf-8')
        requests[name] = (page['image'], prompt)
    steps = run_requests(work, requests, time.monotonic() + wait_seconds if wait_seconds else None)
    receipt = {'status': 'completed', 'steps': steps, 'router_requests': len(requests)}
    if any(s['status'] != 'completed' for s in steps.values()):
        receipt['status'] = 'error' if any(s['status'] == 'error' for s in steps.values()) else 'waiting'
        return receipt
    observations = []
    for i, step in enumerate(steps.values()):
        contents = read_result(Path(step['result_file'])).get('contents')
        if not isinstance(contents, list) or not contents or not all(isinstance(c, str) and c.strip() for c in contents):
            raise ValueError('Router 未返回有效的图片观察文字，沿原任务核对结果')
        observations.append({**state['pages'][i], 'contents': contents})
    evidence = {**binding, 'router_observations': observations}
    evidence['evidence_sha256'] = fingerprint(evidence)
    target = work / 'erasure-evidence.json'
    save_json(target, evidence)
    receipt['evidence_file'] = str(target)
    return receipt


def load_evidence(work, media):
    evidence = read_json(work / 'erasure-evidence.json', object_only=True)
    expected_hash = evidence.pop('evidence_sha256')
    if fingerprint(evidence) != expected_hash or inputs(work, media) != {
            key: evidence[key] for key in ('media', 'asr', 'ocr', 'user_instructions', 'router_prompt')}:
        raise ValueError('擦留证据与本次素材或识别结果不一致，请使用新工作目录')
    return {**evidence, 'evidence_sha256': expected_hash}


def read_evidence(work, media, page=0):
    path = work / 'erasure-evidence.json'
    if not path.exists():
        return {'status': 'waiting', 'next_action': '先等待 observe 返回 completed，再运行 evidence。'}
    evidence = load_evidence(work, media)
    pages = 1 + math.ceil(len(evidence['ocr']) / 25)
    if not 0 <= page < pages:
        raise ValueError(f'证据页码须在 0–{pages - 1} 内')
    if page == 0:
        data = {key: evidence[key] for key in (
            'media', 'asr', 'router_observations', 'user_instructions', 'evidence_sha256')}
    else:
        data = {'evidence_sha256': evidence['evidence_sha256'],
                'ocr': evidence['ocr'][(page - 1) * 25:page * 25]}
    return {'status': 'completed', 'evidence_file': str(path), 'page': page, 'pages': pages,
            'ocr_count': len(evidence['ocr']), 'next_page': page + 1 if page + 1 < pages else None,
            'evidence': data}


def validated_screen_texts(decision, evidence, decisions, duration):
    from build_translation_request import validate_source

    rows = decision.get('screen_texts', [])
    if not isinstance(rows, list):
        raise ValueError('screen_texts 须为数组')
    if rows:
        validate_source({'target_language': 'und', 'screen_texts': rows})
    expected = {row['id'] for row in decisions if row.get('purpose') == 'screen_text'}
    candidates = {identity: (text, start, end) for identity, text, start, end, _ in evidence['ocr']}
    covered = set()
    for row in rows:
        refs = row.get('ocr', [])
        if (not refs or row['end'] > duration or not isinstance(row.get('style'), str)
                or not row['style'].strip()):
            raise ValueError(f"{row['id']} 须包含 OCR 依据、样式和片内显示时段")
        for ref in refs:
            identity = ref['id']
            if identity not in expected or identity in covered:
                raise ValueError(f'{identity} 的独立画面文字关联无效或重复')
            text, start, end = candidates[identity]
            if ((ref['text'], ref['start'], ref['end']) != (text, start, end)
                    or start < row['start'] or start >= row['end'] or end > row['end']):
                raise ValueError(f'{identity} 的原文、时间或显示区间与 OCR 证据不一致')
            covered.add(identity)
    if expected != covered:
        raise ValueError('独立画面文字缺少 screen_texts：' + ', '.join(sorted(expected - covered)))
    return rows


def accept_decisions(work, media):
    artifact = work / 'erasure-agent-decisions.json'
    if not artifact.exists():
        return {'status': 'waiting', 'next_action': '结合 erasure-evidence.json 生成 erasure-agent-decisions.json。'}
    evidence = load_evidence(work, media)
    expected_hash = evidence['evidence_sha256']
    decision = json.loads(artifact.read_text(encoding='utf-8'))
    if not isinstance(decision, dict) or decision.get('evidence_sha256') != expected_hash:
        raise ValueError('Agent 判断未绑定本次 erasure-evidence.json')
    items = decision.get('items')
    if not isinstance(items, list):
        raise ValueError('Agent 判断须包含 items 数组')
    previous = read_json(work / 'erasure-router.json', missing_ok=True, object_only=True)
    legacy = (previous.get('decision_source') == 'agent' and 'screen_texts' not in previous
              and 'screen_texts' not in decision)
    ids = [r[0] for r in evidence['ocr']]
    expected_ids = set(ids)
    by_id = {}
    for row in items:
        if (not isinstance(row, dict) or not isinstance(row.get('id'), str)
                or row['id'] not in expected_ids or row['id'] in by_id
                or row.get('decision') not in ('erase', 'keep', 'uncertain')
                or not isinstance(row.get('reason'), str) or not row['reason'].strip()):
            raise ValueError('Agent 判断含重复/未知 ID、无效动作或非字符串 reason')
        identity = row['id']
        by_id[identity] = {key: row[key] for key in ('id', 'decision', 'reason')}
        if row['decision'] == 'erase' and not legacy:
            if row.get('purpose') not in ('dialogue', 'screen_text', 'remove'):
                raise ValueError(f'{identity} 的 erase 项须声明 purpose')
            by_id[identity]['purpose'] = row['purpose']
    if set(by_id) != expected_ids:
        raise ValueError('Agent 判断未覆盖全部原始 OCR ID')
    ordered = [by_id[i] for i in ids]
    from moving_watermarks import validate_tracks

    tracks_path = work / 'moving-watermarks.json'
    tracks = json.loads(tracks_path.read_text(encoding='utf-8')) if tracks_path.exists() else []
    tracks = validate_tracks(tracks, evidence['ocr'])
    if any(by_id[i]['decision'] != 'erase' for track in tracks for i in track['ocr_ids']):
        raise ValueError('移动水印成员须先由 Agent 全部判为 erase')
    saved = {'decision_source': 'agent', 'evidence_sha256': expected_hash,
             'decisions': ordered, 'automatic_tracks': tracks}
    if not legacy:
        if any(by_id[i]['purpose'] != 'remove' for track in tracks for i in track['ocr_ids']):
            raise ValueError('移动水印成员的 purpose 须为 remove')
        saved['screen_texts'] = validated_screen_texts(decision, evidence, ordered, media['duration'])
    if previous and previous != saved:
        raise ValueError('已保存的擦留结论发生变化，请使用新工作目录')
    save_json(work / 'ocr-routing.json', {'asr_erase': [], 'router_candidates': evidence['ocr']})
    save_json(work / 'erasure-decisions.json', ordered)
    save_json(work / 'erasure-router.json', saved)
    return {'status': 'completed', 'decisions_file': str(artifact),
            'uncertain': [r['id'] for r in ordered if r['decision'] == 'uncertain']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('observe', 'evidence', 'validate'))
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--wait-seconds', type=int, default=600)
    parser.add_argument('--page', type=int, default=0, help='evidence 页码；0 为上下文，后续每页 25 条 OCR')
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__, args.stage)
    if args.wait_seconds < 0:
        parser.error('等待秒数须为非负数')
    if args.page < 0 or args.stage != 'evidence' and args.page != 0:
        parser.error('page 须非负且仅用于 evidence')
    work = args.work_dir.resolve()
    try:
        with (work / '.erasure-observation.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            media = read_result(work / 'media/media.json')
            if args.stage == 'observe':
                result = observe(work, media, args.wait_seconds)
            elif args.stage == 'evidence':
                result = read_evidence(work, media, args.page)
            else:
                result = accept_decisions(work, media)
    except BlockingIOError:
        result = {'status': 'waiting', 'next_action': '等待当前首查进程返回后沿原参数续跑。'}
    except StateError as error:
        result = {'status': 'error', 'issue': error.issue}
    except (OSError, KeyError, TypeError, ValueError) as error:
        result = {'status': 'error', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False))
    return int(result['status'] == 'error')


if __name__ == '__main__':
    raise SystemExit(main())
