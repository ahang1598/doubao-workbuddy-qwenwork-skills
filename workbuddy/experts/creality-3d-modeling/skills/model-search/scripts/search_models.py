#!/usr/bin/env python3
"""Search ready-made 3D print models across community sites.

Only the JLC (嘉立创) model mall exposes a machine-readable search endpoint that
works without login (verified 2026-11-23). Other community sites are listed as
manual-search links because their result pages are rendered by JavaScript and/or
require an account; this script never claims to have searched them.

Read-only: performs keyword search and public metadata lookup only. It does NOT
download model files, does NOT log in, and does NOT bypass paywalls.

Stdlib only. Usage:
    python search_models.py "phone stand"
    python search_models.py --query "手机支架" --limit 10 --json
    python search_models.py --sites
    python search_models.py --detail <modelAccessId>
"""

from __future__ import annotations

import argparse
import json
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

JLC_BASE = "https://model.jlc-3dp.cn/api/3dpModelMall"
JLC_DETAIL_PAGE = "https://model.jlc-3dp.cn/modelDetail/{id}.html"
UA = {"User-Agent": "Mozilla/5.0 (compatible; model-search/1.0)"}
SSL_CTX = ssl.create_default_context()
try:  # allow environments with custom CA only when verification fails
    SSL_CTX.verify_mode = ssl.CERT_REQUIRED
except Exception:
    pass

# Sites that failed programmatic search in the 2026-11-23 live test. Kept as
# manual links so the expert can offer them without overstating capability.
MANUAL_SITES = [
    {
        "name": "Printables",
        "url_template": "https://www.printables.com/search/models?q={q}",
        "note": "搜索页可用（WebFetch 实测返回真实模型），但结果不进结构化 API，许可需逐个点开详情核对。",
    },
    {
        "name": "MakerWorld",
        "url_template": "https://makerworld.com/en/search/models?keyword={q}",
        "note": "搜索页可用，多色/打印配置丰富；许可逐模型核对。",
    },
    {
        "name": "Cults3D",
        "url_template": "https://cults3d.com/en/search?q={q}",
        "note": "搜索页可用且标注 Free / 价格；免费档许可各异，逐模型核对。",
    },
    {
        "name": "NASA 3D Resources (GitHub 镜像)",
        "url_template": "https://github.com/nasa/NASA-3D-Resources",
        "note": "README 声明 free and without copyright；以科普/航天模型为主，多为公共领域。",
    },
]

LICENSE_NOTE = (
    "许可字段来自站点原始数据，可能不规范（如 CCO 实为 CC0）。CC BY-NC 不得商用，"
    "CC BY-ND 不得改件，CC BY-SA 衍生需同许可；无明确许可不要用于转售。免费下载 ≠ 可商用。"
)


def _post(url: str, payload: dict[str, Any], timeout: int = 60) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    headers = dict(UA)
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _get(url: str, timeout: int = 60) -> dict[str, Any]:
    req = urllib.request.Request(url, headers=UA, method="GET")
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def jlc_search(query: str, limit: int) -> dict[str, Any]:
    resp = _post(
        JLC_BASE + "/modelWeb/queryPageModelInfo",
        {"modelTitle": query, "pageNum": 1, "pageSize": limit},
    )
    data = resp.get("data") or {}
    recs = data.get("modelInfoExtVOList") or []
    results = []
    for r in recs:
        cover = r.get("modelCoverImage") or {}
        results.append(
            {
                "site": "嘉立创模型商城",
                "id": r.get("modelAccessId"),
                "name": r.get("modelTitle"),
                "author": r.get("modelAuthor"),
                "license": r.get("licenseAgreement"),
                "price": r.get("modelPrice"),
                "free": (r.get("modelPrice") or 0) == 0,
                "downloads": r.get("downloadCount"),
                "description": (r.get("modelDescribe") or "")[:300],
                "cover_url": cover.get("fileDownloadUrl"),
                "detail_url": JLC_DETAIL_PAGE.format(id=r.get("modelAccessId")),
            }
        )
    return {
        "site": "嘉立创模型商城",
        "query": query,
        "total": data.get("totalRows"),
        "returned": len(results),
        "results": results,
        "download_note": (
            "嘉立创搜索与详情元数据为公开信息；模型文件由用户在官方平台获取。"
            "选中后由 download_model.py 探测，若官方接口不直接返回文件则给出官方详情页链接。"
            "专家只提供公开链接。"
        ),
        "license_note": LICENSE_NOTE,
    }


def jlc_detail(model_id: str) -> dict[str, Any]:
    resp = _get(JLC_BASE + "/modelWeb/queryModelInfoDetail?modelAccessId=" + urllib.parse.quote(model_id))
    d = resp.get("data") or {}
    bases = []
    for b in d.get("baseModelVOList") or []:
        bases.append(
            {
                "base_model_id": b.get("baseModelAccessId"),
                "file_name": b.get("modelName"),
                "format": b.get("fileFormat"),
                "size_mm": [b.get("sizeX"), b.get("sizeY"), b.get("sizeZ")],
                "volume_cm3": b.get("modelVolume"),
                "file_size_bytes": b.get("fileSize"),
            }
        )
    return {
        "site": "嘉立创模型商城",
        "id": d.get("modelAccessId"),
        "name": d.get("modelTitle"),
        "author": d.get("modelAuthor"),
        "license": d.get("licenseAgreement"),
        "price": d.get("modelPrice"),
        "detail_url": JLC_DETAIL_PAGE.format(id=d.get("modelAccessId")),
        "description": (d.get("modelDescribe") or "")[:500],
        "base_models": bases,
        "download_note": "模型文件由用户在官方平台获取；本脚本只返回公开元数据与官方详情页链接。",
    }


def print_human(payload: dict[str, Any]) -> None:
    if "query" in payload:
        print(f"== 嘉立创搜索：{payload['query']} ==")
        print(f"命中 {payload['total']} 条，返回 {payload['returned']} 条\n")
        for i, r in enumerate(payload["results"], 1):
            price = "免费" if r["free"] else f"价格 {r['price']}"
            print(f"[{i}] {r['name']}  ({r['id']})")
            print(f"    作者: {r['author']} | 许可: {r['license']} | {price} | 下载: {r['downloads']}")
            print(f"    封面: {r['cover_url']}")
            print(f"    详情: {r['detail_url']}")
            desc = r["description"]
            if desc:
                print(f"    简介: {desc[:120]}")
            print()
        print("提示：" + payload["download_note"])
        print("许可：" + payload["license_note"])
        print("\n-- 其他站点（需人工打开核对，脚本未检索）--")
        for s in MANUAL_SITES:
            print(f"  {s['name']}: {s['url_template']}")
            print(f"      {s['note']}")
    else:
        print(f"== 嘉立创详情：{payload['name']} ({payload['id']}) ==")
        print(f"作者: {payload['author']} | 许可: {payload['license']} | 详情: {payload['detail_url']}")
        for b in payload["base_models"]:
            print(
                f"  文件: {b['file_name']} | 格式: {b['format']} | 尺寸(mm): {b['size_mm']} "
                f"| 体积(cm³): {b['volume_cm3']} | 字节: {b['file_size_bytes']}"
            )
        print("提示：" + payload["download_note"])


def main() -> int:
    ap = argparse.ArgumentParser(description="Search ready-made 3D print models (JLC machine-readable search).")
    ap.add_argument("query_pos", nargs="?", help="keyword, e.g. 手机支架 / phone stand")
    ap.add_argument("--query", "-q", help="keyword (alternative to positional argument)")
    ap.add_argument("--limit", type=int, default=8, help="max results, default 8")
    ap.add_argument("--detail", metavar="MODEL_ID", help="fetch public metadata for one model")
    ap.add_argument("--sites", action="store_true", help="list candidate sites and their capability")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON output")
    args = ap.parse_args()

    if args.sites:
        payload = {"searchable": ["嘉立创模型商城（公开 API）"], "manual": MANUAL_SITES, "license_note": LICENSE_NOTE}
        print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    try:
        if args.detail:
            payload = jlc_detail(args.detail)
        else:
            query = args.query or args.query_pos
            if not query:
                ap.error("provide a keyword or --detail MODEL_ID")
            payload = jlc_search(query, args.limit)
    except urllib.error.HTTPError as e:
        msg = {"error": "http_error", "status": e.code, "message": str(e.reason)}
        print(json.dumps(msg, ensure_ascii=False, indent=2) if args.json else f"请求失败：HTTP {e.code} {e.reason}", file=sys.stderr)
        return 2
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        msg = {"error": "request_failed", "message": str(e)}
        print(json.dumps(msg, ensure_ascii=False, indent=2) if args.json else f"请求失败：{e}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print_human(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
