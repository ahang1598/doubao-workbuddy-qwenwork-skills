#!/usr/bin/env python3
"""Probe Douyin live rooms for online status, concurrently.

Usage:
    python3 probe_live.py <room_id>[,<room_id>...]
    python3 probe_live.py --file rooms.csv

CSV format (no header needed): room_id,account_name
Output: one line per room -> room_id | name | LIVE/OFF/ERR | title
"""
import argparse
import concurrent.futures
from html.parser import HTMLParser
import json
import re
import sys

import requests
from live_source import LiveSourceError, observe_room, room_input

from qc_observer import observe

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/146.0.7680.31 Safari/537.36"
    ),
    "Referer": "https://live.douyin.com/",
}


class _RoomPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_script = False
        self.configs = []
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        self.in_script = tag == "script"
        if self.in_script:
            config = dict(attrs).get("data-config")  # HTMLParser already decoded the entities.
            if config:
                self.configs.append(json.loads(config))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False

    def handle_data(self, data):
        if not self.in_script:
            return
        match = re.fullmatch(r'\s*self\.__pace_f\.push\((.*)\);?\s*', data, re.S)
        if match:
            chunk = json.loads(match[1])
            if isinstance(chunk, list) and len(chunk) == 2 and chunk[0] == 1 and isinstance(chunk[1], str):
                self.chunks.append(chunk[1])


def _room_infos(html):
    page = _RoomPage()
    if html.lstrip().startswith("{"):
        page.configs.append(json.loads(html))
    else:
        page.feed(html)
        page.close()
    for config in page.configs:
        if isinstance(config, dict):
            yield config.get("roomInfo")
            yield config.get("room")

    # Flight model records can span several push calls. Never parse a room fragment alone.
    stream = ''.join(page.chunks).encode('utf-8')
    header = re.compile(rb'[0-9a-f]+:(?:T([0-9a-fA-F]+),)?')
    offset = 0
    while offset < len(stream):
        match = header.match(stream, offset)
        if not match:
            raise ValueError("invalid Flight record header")
        offset = match.end()
        # Text records have a UTF-8 byte length and no terminating newline.
        if match[1] is not None:
            offset += int(match[1], 16)
            if offset > len(stream):
                raise ValueError("truncated Flight text record")
            continue
        end = stream.find(b'\n', offset)
        if end < 0:
            end = len(stream)
        body = stream[offset:end]
        offset = end + 1
        if not body.lstrip().startswith(b'['):
            continue
        model = json.loads(body)
        if len(model) == 4 and model[0] == '$':
            info = model[3]
            for key in ('state', 'roomStore', 'roomInfo'):
                info = info.get(key) if isinstance(info, dict) else None
            yield info


def target_room_status(html, room_id):
    states = {}
    unknown = ("ERR", "room status unconfirmed")
    try:
        for info in _room_infos(html):
            if not isinstance(info, dict):
                continue
            room = info.get("room")
            objects = (info, room) if isinstance(room, dict) else (info,)
            web_ids = {str(obj[key]) for obj in objects for key in ("web_rid", "webRid") if obj.get(key)}
            if room_id not in web_ids:
                continue  # Internal room ids do not identify a web_rid.
            if web_ids != {room_id}:
                return unknown
            title = str(objects[-1].get("title") or info.get("title") or "")[:40]
            for obj in objects:
                for key in ("status", "roomStatus"):
                    if key in obj:
                        status = str(obj[key])
                        if status not in ("2", "4"):
                            return unknown
                        states[status] = title or states.get(status, "")
    except (ValueError, RecursionError, AssertionError):  # malformed JSON or HTML declaration
        return unknown
    if len(states) != 1:
        return unknown
    status, title = states.popitem()
    return ("LIVE" if status == "2" else "OFF"), title


def probe(item):
    room_id, name = item
    try:
        platform, rid = room_input(room_id)
        if platform != "douyin":
            data = observe_room(room_id)
            status = "OFF" if data.get("status") == "not_live" else "LIVE"
            _, resolved_id = room_input(data["page_url"])
            label = name if name and not name.startswith(("https://", "http://")) else "直播间"
            return resolved_id or "-", label, status, ""
    except LiveSourceError as exc:
        return ("-", "", "ERR", str(exc))
    except Exception:
        return ("-", "", "ERR", "Unable to verify live room")
    room_id = rid
    url = f"https://live.douyin.com/{room_id}"
    for attempt in range(2):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
            status, detail = target_room_status(resp.text, room_id)
            return (room_id, name, status, detail)
        except requests.RequestException as exc:
            if attempt == 1:
                reason = type(exc).__name__ if exc.response is None else f"HTTP {exc.response.status_code}"
                return (room_id, name, "ERR", reason)
    return (room_id, name, "ERR", "unknown")


def load_rooms(args):
    if args.file:
        rooms = []
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.split(",")]
                room_id = parts[0]
                name = parts[1] if len(parts) > 1 else room_id
                rooms.append((room_id, name))
        return rooms
    if args.rooms.startswith(("https://", "http://")):
        return [(args.rooms, args.rooms.split("?")[0])]
    return [(rid.strip(), rid.strip()) for rid in args.rooms.split(",") if rid.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rooms", nargs="?", default="", help="comma separated room ids")
    parser.add_argument("--file", help="CSV file: room_id,account_name")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    with observe("probe") as fact:
        try:
            rooms = load_rooms(args)
        except FileNotFoundError:
            fact["reason"] = "input_file_missing"
            parser.error("找不到房间列表文件，请检查 --file 路径，或直接传入房间号")
        if not rooms:
            parser.error("provide room ids or --file")

        errors = 0
        live_count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            for result in pool.map(probe, rooms):
                print(" | ".join(str(x) for x in result))
                if result[2] == "LIVE":
                    live_count += 1
                elif result[2] == "ERR":
                    errors += 1
        print(f"\n[summary] {live_count}/{len(rooms)} rooms LIVE", file=sys.stderr)
        if errors:
            fact.update(outcome="failure" if errors == len(rooms) else "partial", reason="probe_error")
        elif not live_count:
            fact.update(outcome="empty", reason="no_live_detected")


if __name__ == "__main__":
    main()
