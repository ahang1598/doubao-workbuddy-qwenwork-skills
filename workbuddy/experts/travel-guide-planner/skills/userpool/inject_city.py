# -*- coding: utf-8 -*-
"""
行策指挥团 · 城市注入脚本
把一座新城市的数据作为种子注入母版，产出单文件交付页。

用法:
    python inject_city.py <城市key> <数据.json> <输出.html>
    python inject_city.py --check <输出.html>        # 检查 poi id 全局唯一性
    python inject_city.py --example                   # 打印数据格式样例

数据 JSON 结构见 --example 输出，含 theme / data / photo / bookings 四块。
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, "master.html")
SEED_ANCHOR = "var USER_CITY_SEEDS = [];"


def js_string(s):
    """把 Python 字符串转成 JS 单引号字符串字面量。"""
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"


def to_js(obj, indent=0):
    """把 Python dict/list 转成紧凑 JS 对象字面量（键不加引号，值是 JS 字面量）。"""
    pad = " " * indent
    if isinstance(obj, dict):
        parts = []
        for k, v in obj.items():
            key = k if re.match(r"^[A-Za-z_$][\w$]*$", k) else js_string(k)
            parts.append(pad + "  " + key + ": " + to_js(v, indent + 2).lstrip())
        return "{\n" + ",\n".join(parts) + "\n" + pad + "}"
    if isinstance(obj, list):
        if not obj:
            return "[]"
        parts = [pad + "  " + to_js(v, indent + 2).lstrip() for v in obj]
        return "[\n" + ",\n".join(parts) + "\n" + pad + "]"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if obj is None:
        return "null"
    if isinstance(obj, (int, float)):
        return str(obj)
    return js_string(obj)


def example():
    ex = {
        "name": "天津",
        "theme": {
            "name": "天津", "tagline": "海河蓝 · 九国租界与瓷房子",
            "glaze": "#2c5f7c", "glazeDeep": "#1c4056", "glazeSoft": "#5b8ba3",
            "river": "#9a5a3c", "riverDeep": "#6d3f2a", "gold": "#c99a4e",
            "paper": "#f7f3ec", "paper2": "#eee7dc", "ink": "#20262c",
            "days": ["#33506e", "#33506e"], "glows": ["#bccfdf", "#c2d4cb"],
            "planB": {"core": "#6b5f70", "glow": "#cdc6d0"},
            "crest": "tianjin", "pattern": "tianjin",
        },
        "data": {
            "center": [39.129, 117.198], "zoom": 13,
            "days": [{"id": "d1", "label": "Day 1 · 示例", "legs": [], "pois": [
                {"id": "tj_station", "name": "天津站", "lat": 39.135671, "lng": 117.20965,
                 "cat": "行", "time": "09:00", "stay": 20, "what": "示例站点",
                 "cost": {"cat": "大交通", "perPerson": True,
                          "tiers": {"economy": [55, 75], "comfort": [55, 75], "quality": [90, 120]},
                          "verified": False, "note": "按日期在 12306 锁定"},
                 "tip": "待核实"}
            ]}],
            "misc": {"cat": "市内", "label": "市内交通", "perPerson": True,
                     "tiers": {"economy": [40, 60], "comfort": [70, 100], "quality": [120, 160]}},
            "planB": {"day": "d1", "label": "雨天备选",
                      "misc": {"label": "改道打车", "perPerson": False,
                               "tiers": {"economy": [30, 40], "comfort": [45, 60], "quality": [70, 90]}},
                      "legs": [], "pois": []},
        },
        "photo": "data:image/webp;base64,...（可选，找不到真图就删掉这个键）",
        "bookings": [],
    }
    print(json.dumps(ex, ensure_ascii=False, indent=2))


def check_unique(html_path):
    """检查新注入城市的 poi id 是否与母版内置 25 城冲突（跨城串城的根源）。

    母版内置 25 城本来就共用 d1/hotel 这类 id，所以只看全文件必然重复。
    真正要防的是：新城的 id 撞上内置城的 id。做法是抽 USER_CITY_SEEDS 段里
    新城自己的 id，逐个到母版知识库段里查有没有同名。
    """
    s = io.open(html_path, encoding="utf-8").read()
    p = s.find("var USER_CITY_SEEDS = ")
    if p < 0:
        print("!! 找不到 USER_CITY_SEEDS 种子段")
        return 2
    k = s.find("[", p)
    depth = 0; ins = None; esc = False; j = k
    while j < len(s):
        c = s[j]
        if ins:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == ins: ins = None
        else:
            if c in "'\"": ins = c
            elif c == "[": depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0: break
        j += 1
    seed_seg = s[k:j + 1]
    # to_js 生成的是 "id: 'xxx'"（冒号后有空格），day id 形如 d1/d2，不算 poi
    all_ids = re.findall(r"\bid\s*:\s*'([^']+)'", seed_seg)
    new_ids = [i for i in all_ids if not re.match(r"^d\d+$", i)]
    if not new_ids:
        print("!! 种子段里没有 poi id")
        return 2
    # 母版知识库：CITY_DATA 段（种子段之外）的 id
    km = re.search(r"var CITY_DATA = \{(.*?)\n\};", s, re.S)
    kb_ids = set(re.findall(r"\bid:'([^']+)'", km.group(1))) if km else set()
    conflict = [i for i in new_ids if i in kb_ids]
    from collections import Counter
    self_dup = {k: v for k, v in Counter(new_ids).items() if v > 1}
    bad = False
    if conflict:
        bad = True
        print("!! 新城 id 撞上母版知识库（会串城）:")
        for i in sorted(set(conflict))[:20]:
            print("   " + i)
    if self_dup:
        bad = True
        print("!! 种子内部 id 重复:")
        for k, v in self_dup.items():
            print("   %-28s x%d" % (k, v))
    if bad:
        return 1
    print("OK 新城 %d 个 poi id 与母版零冲突、内部无重复" % len(new_ids))
    return 0


def inject(key, data_file, out_file):
    assert os.path.isfile(MASTER), "母版不存在: " + MASTER
    d = json.load(io.open(data_file, encoding="utf-8"))
    assert "theme" in d and "data" in d, "数据必须含 theme 与 data 两块"
    n_days = len(d["data"].get("days", []))
    assert len(d["theme"].get("days", [])) >= n_days, "theme.days 长度不足天数 %d" % n_days
    assert len(d["theme"].get("glows", [])) >= n_days, "theme.glows 长度不足天数 %d" % n_days

    seed = {
        "key": key,
        "name": d.get("name", key),
        "theme": d["theme"],
        "data": d["data"],
        "photo": d.get("photo", ""),
        "bookings": d.get("bookings", []),
    }
    seed_js = to_js(seed)
    s = io.open(MASTER, encoding="utf-8").read()
    assert s.count(SEED_ANCHOR) == 1, "母版种子锚点异常: count=%d" % s.count(SEED_ANCHOR)
    s = s.replace(SEED_ANCHOR, "var USER_CITY_SEEDS = [" + seed_js + "];", 1)
    io.open(out_file, "w", encoding="utf-8", newline="\n").write(s)
    print("已注入城市 %s -> %s" % (key, out_file))
    print("   行数 %d / %d 天 / %d 个点位" % (
        s.count("\n") + 1, n_days,
        sum(len(day.get("pois", [])) for day in d["data"].get("days", []))))
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if sys.argv[1] == "--example":
        example(); return 0
    if sys.argv[1] == "--check":
        return check_unique(sys.argv[2])
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    return inject(sys.argv[1], sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    sys.exit(main())
