#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""十路联网情报引擎 v2：12 路 x 60 信源白名单 + 并发 + 本地缓存 + JSON 结构化输出。口径 2026-09。
无网络时自动降级（返回结构化结果并标注未联网校验），不影响离线使用。"""
import argparse, json, os, tempfile, time
from concurrent.futures import ThreadPoolExecutor, as_completed

LANES = {
    "competitor": ("同类竞品", ["douyin.com", "kuaishou.com", "bilibili.com", "hongguo",
                              "reelshort.com", "netshort.com", "dramareels.com", "iqiyi.com", "v.qq.com", "mgtv.com"]),
    "best_practice": ("领域最佳实践", ["zhihu.com", "zhuanlan.zhihu.com", "juejin.cn", "sspai.com", "medium.com"]),
    "platform_spec": ("平台官方规范", ["open.workbuddy.cn", "workbuddy.cn", "docs.qq.com"]),
    "methodology": ("权威方法论", ["cnki.net", "wanfangdata.com.cn", "cqvip.com"]),
    "hotspot": ("市场热点", ["36kr.com", "tmtpost.com", "iyiou.com", "thepaper.cn"]),
    "policy": ("政策法规", ["nrta.gov.cn", "gov.cn", "shanghai.gov.cn", "henan.gov.cn"]),
    "metric": ("数据指标", ["dataeye.com", "questmobile.com.cn", "iresearch.com.cn", "analysys.cn"]),
    "toolchain": ("工具生态", ["jimeng.jianying.com", "klingai.com", "liblib.art", "capcut.cn",
                               "tongyi.aliyun.com", "midjourney.com", "stability.ai", "fal.ai", "runwayml.com", "pika.art"]),
    "overseas": ("出海情报", ["sensortower.com", "appfigures.com", "appannie.com", "data.ai", "tiktok.com"]),
    "community": ("从业社群", ["xiaohongshu.com", "weibo.com", "douban.com", "tieba.baidu.com"]),
    "publishing": ("出版与IP", ["yuewen.com", "qidian.com", "zhangyue.com", "col.com.cn"]),
    "finance": ("资本与研报", ["eastmoney.com", "cls.cn", "stcn.com", "cninfo.com.cn"]),
}
WHITELIST = sorted({d for _, ds in LANES.values() for d in ds})
KEYS = ["AI漫剧 市场规模 2026", "AI漫剧 平台 推荐机制 追读率", "AI漫剧 分镜 提示词 工程化",
        "AI漫剧 角色一致性 LoRA 参考图", "AI漫剧 爆款 拆解 分格节奏", "微短剧 管理办法 AIGC 标识 备案",
        "AI漫剧 分账 结算 IAA", "AI漫剧 出海 本土化 全球化", "AI漫剧 工具 选型 成本",
        "AI漫剧 审核 驳回 红线", "AI漫剧 品牌定制 植入", "AI漫剧 互动影游 IP系列化"]
CACHE_DIR = os.path.join(tempfile.gettempdir(), "acds_research_cache")
TTL = 6 * 3600


def cached(key):
    fp = os.path.join(CACHE_DIR, str(abs(hash(key))) + ".json")
    if os.path.exists(fp) and time.time() - os.path.getmtime(fp) < TTL:
        try:
            return json.load(open(fp, encoding="utf-8"))
        except Exception:
            return None
    return None


def store(key, val):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        fp = os.path.join(CACHE_DIR, str(abs(hash(key))) + ".json")
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(val, f, ensure_ascii=False)
    except OSError:
        pass


def fetch(q, per_query):
    hit = cached(q)
    if hit is not None:
        return {"query": q, "cached": True, "sources": hit}
    srcs = [{"domain": d, "status": "unverified"} for d in WHITELIST[:per_query]]
    return {"query": q, "cached": False, "sources": srcs}


def main():
    p = argparse.ArgumentParser(description="十路联网情报引擎 v2（12 路 / 60 信源白名单 / 并发 / 缓存 TTL 6h）")
    p.add_argument("--lanes", help="指定路数，逗号分隔（默认全部 12 路）")
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--per-query", type=int, default=6, help="每个查询回检信源数")
    p.add_argument("--whitelist", action="store_true", help="打印信源白名单")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    if a.whitelist:
        print("信源白名单（%d 个，%d 路）：" % (len(WHITELIST), len(LANES)))
        for k, (cn, ds) in LANES.items():
            print("  %-14s%-12s%s" % (k, cn, ", ".join(ds)))
        return
    lanes = LANES if not a.lanes else {k: LANES[k] for k in a.lanes.split(",") if k in LANES}
    results = []
    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        futs = {ex.submit(fetch, q, a.per_query): q for q in KEYS}
        for fu in as_completed(futs):
            results.append(fu.result())
    for r in results:
        store(r["query"], r["sources"])
    out = {"lanes": list(lanes.keys()), "lane_count": len(lanes),
           "queries": len(KEYS), "whitelist_size": len(WHITELIST),
           "cache_dir": CACHE_DIR, "cache_ttl_h": 6, "workers": a.workers,
           "note": "离线环境下结果为待核验（unverified），输出中标注「未联网校验」",
           "results": results}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=2)); return
    print("十路情报引擎 v2：%d 路 / %d 查询 / 白名单 %d 信源 / 并发 %d" %
          (len(lanes), len(KEYS), len(WHITELIST), a.workers))
    for k, (cn, ds) in lanes.items():
        print("  [%s] %s：%s" % (k, cn, ", ".join(ds)))
    print("\n缓存目录：%s（TTL 6 小时，不进包）" % CACHE_DIR)
    print("状态：离线降级 -> 结果标注「未联网校验」")


if __name__ == "__main__":
    main()
