"""Resolve a QC room input and observe a fresh, isolated browser tab."""
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from stream_hosts import browser_page, web_url, redirected_page

import requests
import websocket

CDP = "http://127.0.0.1:9222"
ROOMS = {
    "live.douyin.com": ("douyin", r"/([0-9]+)/?"),
    "live.bilibili.com": ("bilibili", r"/([1-9][0-9]*)/?"),
}
SHORT = {"b23.tv": ("bilibili", r"/[A-Za-z0-9]+/?")}



class LiveSourceError(ValueError):
    """A fixed diagnostic safe for chat and logs."""


def room_input(value):
    if re.fullmatch(r"[0-9]+", value):
        return "douyin", value
    u = urlsplit(value)
    if (len(value) > 8192 or re.search(r"[\x00-\x20\\]", value) or u.username is not None
            or u.password is not None or u.port not in (None, 443)):
        raise LiveSourceError("Invalid live room link")
    key = u.hostname
    if not browser_page(value):
        raise LiveSourceError("Invalid live page URL")
    if key not in ROOMS and key not in SHORT:
        match = re.search(r"/([0-9]+)/?$", u.path)
        return "hs", match[1] if match else None
    if u.scheme != "https":
        raise LiveSourceError("Expected an HTTPS live room link")
    if key in ROOMS:
        platform, pattern = ROOMS[key]
        match = re.fullmatch(pattern, u.path)
        if match:
            return platform, match[1]
    if key in SHORT:
        platform, pattern = SHORT[key]
        if re.fullmatch(pattern, u.path):
            return platform, None
    raise LiveSourceError("Unsupported live room link")


def media_candidate(value):
    if not web_url(value):
        return False
    u = urlsplit(value)
    return u.path.lower().endswith(".flv") and not u.fragment and "1" not in parse_qs(u.query).get("only_audio", [])


def observe_room(value, wait=22, codec="auto"):
    platform, expected = room_input(value)
    scripts = {"hs": "stream.js", "bilibili": "bilibili-browser-observation.js"}
    script = scripts.get(platform)
    if script is None:
        raise LiveSourceError("No browser observation script for this room")
    expression = Path(__file__).with_name(script).read_text(encoding="utf-8")
    if platform == "bilibili":
        expression += "(" + json.dumps(codec) + ")"
    response = requests.put(CDP + "/json/new?about:blank", timeout=5)
    response.raise_for_status()
    tab = response.json()
    try:
        ws = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=20, suppress_origin=True)
        try:
            seq = 0
            network_media = {}
            redirects = {}
            deadline = time.monotonic() + max(1, wait)

            def call(method, params):
                nonlocal seq
                seq += 1
                ws.send(json.dumps(dict(id=seq, method=method, params=params)))
                while True:
                    if platform == "hs":
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise LiveSourceError("No live FLV observed before timeout")
                        ws.settimeout(remaining)
                    reply = json.loads(ws.recv())
                    if reply.get("method") == "Network.requestWillBeSent":
                        params = reply['params']
                        previous = params.get('redirectResponse', {}).get('url')
                        if params.get('type') == 'Document' and previous and len(redirects) < 64:
                            redirects[(params.get('frameId'), previous)] = params['request']['url']
                        candidate = reply["params"]["request"]["url"]
                        if media_candidate(candidate):
                            network_media[candidate] = reply["params"].get("documentURL")
                            if len(network_media) > 64:
                                del network_media[next(iter(network_media))]
                    if reply.get("id") == seq:
                        if "error" in reply:
                            raise LiveSourceError("Browser command failed")
                        return reply["result"]

            page = value
            if platform == "hs":
                call("Network.enable", {})
            navigation = call("Page.navigate", {"url": page})
            if navigation.get("errorText"):
                raise LiveSourceError("Live room navigation failed")
            while True:
                result = call("Runtime.evaluate", dict(expression=expression, awaitPromise=True, returnByValue=True))
                data = result.get("result", {}).get("value")
                if isinstance(data, dict):
                    if platform == "hs" and not redirected_page(page, data["page_url"], redirects, navigation.get("frameId")):
                        raise LiveSourceError("Live page navigation mismatch")
                    actual_platform, actual_room = room_input(data["page_url"])
                    if actual_platform != platform or (platform == "bilibili" and (not actual_room or (expected and actual_room != expected))):
                        raise LiveSourceError("Live room identity mismatch")
                    if data.get("status") == "not_live":
                        return data
                    if platform == "hs":
                        urls = [url for url, doc in network_media.items() if doc == data["page_url"]]
                        urls.extend(url for url in data.get("media_urls", []) if media_candidate(url) and url not in urls)
                        if data.get("player_url") in urls:
                            urls = [data["player_url"]]
                        if not data.get("playing") or len(urls) != 1:
                            urls = []
                    else:
                        urls = []
                        for candidate in data.get("media_urls", []):
                            u = urlsplit(candidate)
                            if (u.scheme in ("http", "https") and (u.hostname or "").endswith(".bilivideo.com")
                                    and u.username is None and u.password is None and not u.fragment
                                    and u.port in (None, 80, 443) and u.path.lower().endswith(".flv")):
                                urls.append(candidate)
                    if urls:
                        data["media_urls"] = urls
                        return data
                error = result.get("result", {}).get("description", "")
                if codec != "auto" and "BILI_STREAM_UNAVAILABLE" in error:
                    raise LiveSourceError(f"No {codec} FLV available for this live room")
                if "BILI_REPLAY_UNSUPPORTED" in error:
                    raise LiveSourceError("The room is playing a replay")
                if time.monotonic() >= deadline:
                    raise LiveSourceError("No live FLV observed; check the room and browser login")
                time.sleep(1)
        finally:
            ws.close()
    finally:
        try:
            requests.get(CDP + "/json/close/" + tab["id"], timeout=3)
        except requests.RequestException:
            pass
