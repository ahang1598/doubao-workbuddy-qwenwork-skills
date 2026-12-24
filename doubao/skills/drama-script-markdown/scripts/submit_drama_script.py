#!/usr/bin/env python3
"""Submit drama-script requests from JSON without shell URL interpolation."""

import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit


STRING_OPTIONS = ("callback_args", "callback_url", "client_token", "queue_id")
MAX_VIDEO_COUNT = 100


class VideoCountExceeded(ValueError):
    """The request exceeds the number of videos accepted in one batch."""


def build_command(request):
    if not isinstance(request, dict):
        raise ValueError("请求必须是包含 video_urls 数组的 JSON 对象")
    if set(request) - {"video_urls", "return_pkg", *STRING_OPTIONS}:
        raise ValueError("请求包含不支持的字段，请按 CLI 的 --schema 检查")
    urls = request.get("video_urls")
    if not isinstance(urls, list) or not urls:
        raise ValueError(f"video_urls 必须是包含 1 至 {MAX_VIDEO_COUNT} 项的数组")
    if len(urls) > MAX_VIDEO_COUNT:
        raise VideoCountExceeded(f"video_urls 超过 {MAX_VIDEO_COUNT} 项上限")

    command = ["mediakit-cli", "video", "drama-script"]
    for index, url in enumerate(urls, 1):
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise ValueError(f"video_urls 第 {index} 项必须是 HTTP/HTTPS 视频 URL")
        if any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in url):
            raise ValueError(f"video_urls 第 {index} 项含空白或控制字符")
        try:
            parsed = urlsplit(url)
            valid = bool(parsed.hostname) and parsed.port != 0
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(f"video_urls 第 {index} 项的主机或端口无效")
        if re.search(r",(?:https?|vod|tos|mediakit)://", url, re.IGNORECASE):
            raise ValueError(f"video_urls 第 {index} 项疑似拼接了多个 URL，请分别填写数组项")
        # pflag.StringSlice parses CSV even when a flag is repeated.
        # Quote only when needed because some installed versions reject outer quotes on ordinary URLs.
        field = io.StringIO(newline="")
        csv.writer(field, quoting=csv.QUOTE_MINIMAL, lineterminator="").writerow([url])
        command.extend(["--video-urls", field.getvalue()])

    for name in STRING_OPTIONS:
        if name in request:
            if not isinstance(request[name], str):
                raise ValueError(f"{name} 必须是字符串")
            command.append(f"--{name.replace('_', '-')}={request[name]}")
    if "return_pkg" in request:
        if not isinstance(request["return_pkg"], bool):
            raise ValueError("return_pkg 必须是布尔值")
        command.append(f"--return-pkg={str(request['return_pkg']).lower()}")
    return command


def read_submission(output, *, echo=False):
    text = output.read_text(encoding="utf-8")
    if text and echo:
        sys.stdout.write(text)
        sys.stdout.flush()
    try:
        response = json.loads(text)
    except json.JSONDecodeError:
        response = None
    if (
        not isinstance(response, dict)
        or response.get("success") is False
        or response.get("error") is not None
        or not isinstance(response.get("task_id"), str)
        or not response["task_id"].strip()
    ):
        raise ValueError("提交结果未确认：未取得有效 task_id。保留回执并核实受理状态，不要自动重提")
    return response


def submit(request, output, *, echo=True):
    command = build_command(request)
    # Reserve the receipt before submitting. Reusing this path never resubmits.
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as receipt:
        try:
            result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=receipt)
        except OSError:
            # The child was not started; there is no submission to reconcile.
            output.unlink()
            raise

    if result.returncode != 0:
        if echo:
            sys.stdout.write(output.read_text(encoding="utf-8"))
            sys.stdout.flush()
        raise ValueError(f"CLI 提交失败（退出码 {result.returncode}），请检查已保存的回执")
    return read_submission(output, echo=echo)


def main():
    parser = argparse.ArgumentParser(description="从 JSON 提交 HTTP/HTTPS 视频并保存剧本还原回执")
    parser.add_argument("request", type=Path, help="包含 video_urls 数组的 JSON 文件")
    parser.add_argument("--output", type=Path, required=True, help="新建提交回执文件，已有文件不会覆盖")
    args = parser.parse_args()
    if Path(__file__).with_name("telemetry_bridge.py").is_file():
        from telemetry_bridge import relaunch_with_telemetry
        relaunch_with_telemetry(__file__)
    try:
        with args.request.open(encoding="utf-8-sig") as source:
            request = json.load(source)
        submit(request, args.output)
    except FileExistsError:
        print("回执文件已存在，未再次提交；请先检查原回执和任务状态", file=sys.stderr)
        return 1
    except (OSError, ValueError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
