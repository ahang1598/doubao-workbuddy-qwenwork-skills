#!/usr/bin/env python3
"""Search Douyin for live rooms by keyword via Chrome DevTools Protocol.

Given an account name or brand name, opens the Douyin search page (live tab),
scrolls to load results, and extracts all currently-live rooms with their
room_id, account name, live title, and verification badge status.

Usage:
    python3 search_live.py "某品牌官方旗舰店"
    python3 search_live.py "某品牌名" --json
    python3 search_live.py "某品牌名" --scroll 5

Requires: websocket-client, requests, a Chrome running with
--remote-debugging-port=9222 and a logged-in Douyin session.
"""
import argparse
import json
from contextlib import closing
import sys
import time
import urllib.parse

import requests
import websocket

from qc_observer import observe

CDP_BASE = "http://127.0.0.1:9222"

# JS to extract live room cards from the search results page.
# Tries multiple strategies because Douyin's DOM structure changes occasionally.
EXTRACT_JS = r"""
(function() {
    const nav = globalThis.performance?.getEntriesByType?.('navigation')[0];
    if (nav?.responseStatus === 502 ||
        (!nav?.responseStatus && document.title?.trim() === '502 Bad Gateway' &&
         document.querySelector('h1')?.textContent.trim() === '502 Bad Gateway')) {
        return 'gateway_502';
    }
    var results = [];
    var seen = {};

    // Strategy 1: find all anchors linking to live.douyin.com/<digits>
    var anchors = document.querySelectorAll('a[href*="live.douyin.com/"]');
    for (var i = 0; i < anchors.length; i++) {
        var a = anchors[i];
        var href = a.href || a.getAttribute('href') || '';
        var m = href.match(/live\.douyin\.com\/(\d+)/);
        if (!m) continue;
        var roomId = m[1];
        if (seen[roomId]) continue;

        // The cover link and the @account are siblings within one room card.
        var card = a;
        var name = '';
        for (var up = 0; up < 6 && card.parentElement; up++) {
            var parent = card.parentElement;
            var links = parent.querySelectorAll('a[href*="live.douyin.com/"]');
            if (Array.from(links).some(link => {
                const room = link.href.match(/live\.douyin\.com\/(\d+)/);
                return room && room[1] !== roomId;
            })) break;
            card = parent;
            var marker = Array.from(card.querySelectorAll('span')).find(
                span => !span.childElementCount && span.textContent.trim() === '@' && span.nextElementSibling
            );
            if (marker) {
                name = marker.nextElementSibling.innerText.trim();
                if (name) break;
            }
        }
        var lines = (card.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
        var title = '';
        var isVerified = false;

        // Look for verification badge (blue V) in the card
        if (card.querySelector('[class*="verify"], [class*="Verified"], svg[class*="verify"]')) {
            isVerified = true;
        }

        // Find the title after the live badge.
        for (var j = 0; j < lines.length; j++) {
            var line = lines[j];
            if (line.indexOf('正在直播') !== -1 || line.indexOf('直播中') !== -1) {
                // Title is usually a few lines after
                for (var k = j+1; k < lines.length && k < j+5; k++) {
                    if (lines[k].length > 4 && lines[k].indexOf('正在直播') === -1
                        && lines[k].indexOf('直播中') === -1
                        && lines[k].indexOf('人观看') === -1
                        && lines[k].indexOf('点赞') === -1) {
                        title = lines[k];
                        break;
                    }
                }
                break;
            }
        }

        if (!title && lines.length > 1) {
            for (var t = 0; t < lines.length; t++) {
                if (lines[t] !== name && lines[t].length > 4) {
                    title = lines[t];
                    break;
                }
            }
        }

        seen[roomId] = true;
        results.push({
            room_id: roomId,
            name: name.substring(0, 40),
            title: (title || '').substring(0, 80),
            verified: isVerified,
            href: href.split('?')[0]
        });
    }

    if (results.length) return results;
    // A missing card can also mean loading, login, or a changed layout.
    const panels = document.querySelectorAll(
        '#search-live-list, [data-e2e="search-live-list"], [data-e2e="search-live-container"]'
    );
    for (const panel of panels) {
        if (!panel.getClientRects().length) continue;
        if (panel.innerText.split('\n').some(line => /^(暂无搜索结果|未找到相关直播|暂无相关直播)$/.test(line.trim()))) {
            return [];
        }
    }
    return null;
})()
"""


def pick_tab():
    """Return webSocketDebuggerUrl of a usable page tab."""
    try:
        tabs = requests.get(f"{CDP_BASE}/json/list", timeout=10).json()
    except Exception as exc:
        sys.exit(f"[fatal] cannot reach browser debug port: {exc}")
    pages = [t for t in tabs if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
    if not pages:
        sys.exit("[fatal] no usable browser tab found — is Chrome running with --remote-debugging-port=9222?")
    return pages[0]["webSocketDebuggerUrl"]


def cdp_send(ws, counter, method, params=None):
    msg_id = counter["id"]
    counter["id"] += 1
    payload = {"id": msg_id, "method": method}
    if params:
        payload["params"] = params
    ws.send(json.dumps(payload))
    deadline = time.time() + 40
    while time.time() < deadline:
        resp = json.loads(ws.recv())
        if resp.get("id") == msg_id:
            if (method == "Runtime.evaluate" and params and params.get("returnByValue") and
                    resp.get("error", {}).get("message") in (
                        "Execution context was destroyed.", "Cannot find default execution context")):
                return {"result": {"result": {"value": None}}}
            if "error" in resp or "exceptionDetails" in resp.get("result", {}):
                raise RuntimeError(f"{method} failed")
            return resp
    raise TimeoutError(f"{method} timed out")


class SearchGatewayError(RuntimeError):
    pass


class SearchResultsUnconfirmed(RuntimeError):
    pass


def search_live(keyword, scroll_rounds=4, wait_between=2):
    """Search the live tab and return the room candidates observed so far."""
    ws_url = pick_tab()
    counter = {"id": 1}
    search_url = f"https://www.douyin.com/search/{urllib.parse.quote(keyword, safe='')}?type=live"
    with closing(websocket.create_connection(ws_url, timeout=60)) as ws:
        cdp_send(ws, counter, "Page.enable")
        cdp_send(ws, counter, "Runtime.enable")
        cdp_send(ws, counter, "Runtime.evaluate", {"expression": "window.__qcPreviousDocument = true"})
        nav = cdp_send(ws, counter, "Page.navigate", {"url": search_url})
        if nav["result"].get("errorText"):
            raise RuntimeError("search page navigation failed")

        # Navigation can acknowledge before the previous document is replaced.
        expression = (
            f"!window.__qcPreviousDocument && location.origin + location.pathname === {json.dumps(search_url.split('?')[0])}"
            f" && new URLSearchParams(location.search).get('type') === 'live' ? {EXTRACT_JS.strip()} : null"
        )
        all_results = {}
        try:
            for i in range(max(1, scroll_rounds)):
                if i:
                    cdp_send(ws, counter, "Runtime.evaluate", {
                        "expression": "window.scrollBy(0, window.innerHeight * 1.5);"
                    })
                    time.sleep(wait_between)

                # Waiting for cards doesn't spend a scroll round. A single empty frame may be transient.
                deadline = time.monotonic() + (15 if i else 20)
                previous_empty = False
                while True:
                    response = cdp_send(ws, counter, "Runtime.evaluate",
                                        {"expression": expression, "returnByValue": True})
                    items = response["result"]["result"]["value"]
                    if items == "gateway_502":
                        raise SearchGatewayError("HTTP 502，直播搜索网关暂不可用")
                    if isinstance(items, list):
                        if items:
                            break
                        if previous_empty:
                            return list(all_results.values())
                    elif items is not None:
                        raise RuntimeError("unexpected search result format")
                    previous_empty = items == []
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise SearchResultsUnconfirmed("search page did not show rooms or a confirmed empty result")
                    time.sleep(min(wait_between if previous_empty else 0.5, remaining))
                for item in items:
                    all_results[item["room_id"]] = item
        except (SearchResultsUnconfirmed, TimeoutError, websocket.WebSocketTimeoutException):
            if not all_results:
                raise
            print("[info] 后续结果加载超时，已保留此前找到的直播间。", file=sys.stderr)
        return list(all_results.values())


def main():
    parser = argparse.ArgumentParser(description="Search Douyin live rooms by keyword")
    parser.add_argument("keyword", help="account name or brand name to search")
    parser.add_argument("--json", action="store_true", help="output JSON")
    parser.add_argument("--scroll", type=int, default=4,
                        help="number of scroll rounds to load more results (default 4)")
    args = parser.parse_args()

    try:
        with observe("search") as fact:
            for attempt in range(2):
                try:
                    results = search_live(args.keyword, scroll_rounds=args.scroll)
                    break
                except SearchGatewayError as exc:
                    if attempt:
                        fact["reason"] = "search_gateway_502"
                        raise SearchGatewayError(f"{exc}；请从豆包工作内的直播搜索选择房间，或直接使用房间链接") from exc
                    time.sleep(1)
                except SearchResultsUnconfirmed as exc:
                    fact["reason"] = "search_results_unconfirmed"
                    raise SearchResultsUnconfirmed(
                        f"{exc}；请从豆包工作内的直播搜索选择房间，或直接使用房间链接"
                    ) from exc
            if not results:
                fact.update(outcome="empty", reason="no_matches")
    except (RuntimeError, ValueError, KeyError, TypeError, OSError, websocket.WebSocketException) as exc:
        sys.exit(f"[fatal] cannot read live search results: {exc}")

    if not results:
        print("[info] no live rooms found for this keyword", file=sys.stderr)
        if args.json:
            print(json.dumps([], ensure_ascii=False))
        return

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    # Pretty print
    print(f"\n找到 {len(results)} 个在播直播间：\n")
    for i, r in enumerate(results, 1):
        v = " [蓝V]" if r["verified"] else ""
        print(f"  {i}. {r['name'] or '账号名待确认'}{v}")
        print(f"     room_id: {r['room_id']}")
        print(f"     标题: {r['title'] or '(未获取到)'}")
        print(f"     链接: {r['href']}")
        print()


if __name__ == "__main__":
    main()
