#!/usr/bin/env python3
"""Review one original or preview image with Router."""
import argparse
import fcntl
import json
from pathlib import Path
import re
import time

from prepare_erasure import fingerprint
from prepare_input import prepare_task, read_result
from prepare_media import digest, media_url, save_json
from state_io import StateError


def review(work, name, images, prompt, wait_seconds):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', name):
        raise ValueError('name 须为 1–80 位英文字母、数字、下划线或连字符')
    if len(images) != 1:
        raise ValueError('每次只传一个 --image。需要查看多张时逐张运行，每张图使用独立的 --name。')
    if not prompt.strip():
        raise ValueError('提示词须为非空文本')
    image, = images
    if ',' in image:
        raise ValueError('图片路径或 URL 不能包含 CLI 列表分隔符逗号')
    if image.startswith(('http://', 'https://')):
        source = media_url(image)
        binding = {'url': source}
    else:
        path = Path(image).resolve(strict=True)
        source = str(path)
        binding = {'path': source, 'sha256': digest(path)}
    signature = {'fingerprint': fingerprint({'images': [binding], 'prompt': prompt})}
    state = work / f'{name}-images.json'
    previous = read_result(state)
    if previous and previous != signature:
        raise ValueError('同名图片或提示词已改变；新复核使用新 name，已有任务沿原参数续查')
    if not previous:
        save_json(state, signature)
    command = ['video', 'video-understand-router', '--video-urls', source,
               '--prefer-models', 'doubao-seed-2-1-pro-260915', '--prompt', prompt]
    return prepare_task(work, name, 'video-understand-router', command, wait_seconds,
                        time.monotonic() + wait_seconds + 90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work-dir', type=Path, required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--image', action='append', required=True)
    parser.add_argument('--prompt-file', type=Path, required=True)
    parser.add_argument('--wait-seconds', type=int, default=120)
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    if args.wait_seconds < 0 or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', args.name):
        parser.error('等待秒数须非负，name 须为 1–80 位英文字母、数字、下划线或连字符')
    work = args.work_dir.resolve()
    try:
        work.mkdir(parents=True, exist_ok=True)
        with (work / f'.{args.name}-images.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = review(work, args.name, args.image,
                            args.prompt_file.read_text(encoding='utf-8'), args.wait_seconds)
    except BlockingIOError:
        result = {'status': 'waiting', 'next_action': '等待本次图片复核进程返回，沿原参数续查。'}
    except StateError as error:
        result = {'status': 'error', 'issue': error.issue}
    except (OSError, ValueError) as error:
        result = {'status': 'error', 'message': str(error)}
    print(json.dumps(result, ensure_ascii=False))
    return int(result['status'] == 'error')


if __name__ == '__main__':
    raise SystemExit(main())
