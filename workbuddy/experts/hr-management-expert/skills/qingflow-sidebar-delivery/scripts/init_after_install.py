#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻流方案安装后快速初始化（重建 id 映射）。

背景（铁律）：
  每次安装解决方案，package_id、app_key、field_id 都会**重新分配**；
  但方案的框架、字段名称、选项值、功能完全不变。
  因此**禁止硬编码任何 id**，必须以 package_name / app_name / field_name
  作为稳定锚点重新抓取。

本脚本在安装完成后执行，自动识别新 id 并生成：
  - <output-dir>/mapping.json     程序用：app_name -> {app_key, fields: {field_name -> {field_id,...}}}
  - <output-dir>/app-structure.md 人读版：应用清单 + 逐应用字段/视图表
  - 更新本地状态锁 ~/.workbuddy/qingflow-installed-solutions.json（若给了 --solution-key）

用法：
    python3 init_after_install.py --package-name "轻流合同云2.0" \
        --solution-key fk6ocvrpe401 --output-dir ./out

退出码：0 成功；2 未找到方案包（可能未安装）；3 同名包>1（重复残留）；4 应用数为 0。
"""

import argparse
import datetime
import json
import os
import subprocess
import sys

STATE = os.path.expanduser("~/.workbuddy/qingflow-installed-solutions.json")

# 字段类型 -> 中文（人读版用）
TYPE_ZH = {
    "text": "单行文本", "long_text": "多行文本", "textarea": "多行文本",
    "number": "数字", "amount": "金额", "money": "金额",
    "date": "日期", "datetime": "日期时间", "timerange": "时间区间",
    "single_select": "单选", "multi_select": "多选", "checkbox": "复选",
    "member": "成员", "department": "部门",
    "attachment": "附件", "file": "附件", "image": "图片",
    "formula": "公式", "relation": "关联", "subform": "子表", "serial": "流水号",
}


def sh(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("命令失败: " + " ".join(args) + "\n" + r.stderr[:300])
    return r.stdout


def load_json(args):
    return json.loads(sh(args))


def list_packages():
    return load_json(["qingflow", "builder", "package", "list", "--json"]).get("items", [])


def list_apps(pkg_name):
    items = load_json(["qingflow", "app", "list", "--json"])
    if isinstance(items, dict):
        items = items.get("items", [])
    return [a for a in items if a.get("package_name") == pkg_name]


def batch_get(keys, section):
    return load_json(["qingflow", "builder", "app", "get", "--app-keys", ",".join(keys), "--json", section])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package-name", required=True, help="安装后的方案包名称（稳定锚点）")
    ap.add_argument("--solution-key", default="", help="解决方案 key，用于更新本地状态锁")
    ap.add_argument("--output-dir", default=".", help="映射与结构文档输出目录")
    args = ap.parse_args()

    # ---- 1. 定位方案包（package_name 稳定，package_id 会变） ----
    pkgs = [p for p in list_packages() if p.get("package_name") == args.package_name]
    if not pkgs:
        print(f"[FAIL] 未找到方案包「{args.package_name}」，请先安装（走 guard_install.py）。")
        return 2
    if len(pkgs) > 1:
        print(f"[BLOCK] 检测到 {len(pkgs)} 个同名方案包「{args.package_name}」，存在重复安装：")
        for p in pkgs:
            print(f"        package_id={p['package_id']}  {p.get('uri')}")
        print("        请先人工清理，保留一个后再初始化。")
        return 3
    pkg = pkgs[0]
    pkg_id = pkg["package_id"]
    print(f"[1/4] 方案包定位成功：{args.package_name}（package_id={pkg_id}）")

    # ---- 2. 识别应用（app_name 稳定，app_key 会变） ----
    apps = list_apps(args.package_name)
    if not apps:
        print(f"[FAIL] 方案包「{args.package_name}」下没有应用。")
        return 4
    keys = [a["app_key"] for a in apps]
    name_of = {a["app_key"]: a["app_name"] for a in apps}
    print(f"[2/4] 识别到 {len(apps)} 个应用：{', '.join(name_of[k] for k in keys)}")

    # ---- 3. 批量抓取字段与视图（field_id 会变，field_name 不变） ----
    fields_data = {a["app_key"]: (a.get("data") or {}) for a in batch_get(keys, "fields").get("apps", [])}
    views_data = {a["app_key"]: (a.get("data") or {}) for a in batch_get(keys, "views").get("apps", [])}
    print("[3/4] 字段与视图抓取完成")

    # ---- 4. 生成 mapping.json 与 app-structure.md ----
    now = datetime.datetime.now().isoformat(timespec="seconds")
    mapping = {
        "package_name": args.package_name,
        "package_id": pkg_id,
        "package_uri": pkg.get("uri"),
        "captured_at": now,
        "note": "id 为本次安装的实际值；方案框架/字段名/功能不变，重装后请重新运行本脚本。",
        "apps": {},
    }
    for k in keys:
        name = name_of[k]
        fl = fields_data.get(k, {}).get("fields", [])
        vw = views_data.get(k, {}).get("views", [])
        fmap = {}
        for f in fl:
            opts = [o.get("value") for o in (f.get("option_details") or []) if o.get("value")]
            fmap[f.get("name")] = {
                "field_id": f.get("field_id"),
                "que_id": f.get("que_id"),
                "type": f.get("type"),
                "required": bool(f.get("required")),
                "options": opts or None,
            }
        vmap = {}
        for v in vw:
            vmap[v.get("name")] = {"view_key": v.get("view_key"), "type": v.get("type")}
        mapping["apps"][name] = {
            "app_key": k,
            "uri": f"https://qingflow.com/resources/ws/694418/app/{k}",
            "fields": fmap,
            "views": vmap,
        }

    os.makedirs(args.output_dir, exist_ok=True)
    mp = os.path.join(args.output_dir, "mapping.json")
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)

    # 人读版 markdown
    L = [
        f"# {args.package_name} — 结构速查（本次安装的实际 id）",
        "",
        f"> 生成时间：{now}　|　package_id `{pkg_id}`",
        "",
        "> ⚠️ 每次安装后 package_id / app_key / field_id 都会重新分配。本文档中的 id 仅对**本次安装**有效；",
        "> 重新安装后必须重新运行 `init_after_install.py`。方案的框架、字段名、选项值、功能不变。",
        "",
        "## 应用清单",
        "",
        "| 应用名 | app_key | 字段数 | 默认视图 |",
        "|---|---|---|---|",
    ]
    for k in keys:
        name = name_of[k]
        fl = fields_data.get(k, {}).get("fields", [])
        vw = views_data.get(k, {}).get("views", [])
        dv = next((v.get("view_key") for v in vw if v.get("type") == "table"), (vw[0].get("view_key") if vw else ""))
        L.append(f"| {name} | `{k}` | {len(fl)} | `{dv}` |")
    L.append("")
    for k in keys:
        name = name_of[k]
        L.append(f"## {name}（`{k}`）")
        L.append("")
        fl = fields_data.get(k, {}).get("fields", [])
        if fl:
            L.append("| 字段名称 | field_id | 类型 | 必填 | 选项值 |")
            L.append("|---|---|---|---|---|")
            for f in fl:
                opts = "、".join(o.get("value", "") for o in (f.get("option_details") or [])[:14])
                L.append(f"| {f.get('name','')} | `{f.get('field_id')}` | {TYPE_ZH.get(f.get('type'), f.get('type'))} | {'必填' if f.get('required') else ''} | {opts} |")
        vw = views_data.get(k, {}).get("views", [])
        if vw:
            L.append("")
            L.append("视图：" + "、".join(f"{v.get('name')}(`{v.get('view_key')}`, {v.get('type')})" for v in vw))
        L.append("")
    sp = os.path.join(args.output_dir, "app-structure.md")
    with open(sp, "w", encoding="utf-8") as f:
        f.write("\n".join(L))

    # 更新状态锁
    if args.solution_key:
        state = {}
        if os.path.exists(STATE):
            try:
                state = json.load(open(STATE, encoding="utf-8"))
            except Exception:
                state = {}
        state[args.solution_key] = {
            "package_id": pkg_id,
            "package_name": args.package_name,
            "uri": pkg.get("uri"),
            "captured_at": now,
            "app_count": len(apps),
            "app_keys": {name_of[k]: k for k in keys},
            "note": "重装后 id 已自动更新",
        }
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

    print(f"[4/4] 完成：")
    print(f"      mapping.json      -> {mp}")
    print(f"      app-structure.md  -> {sp}")
    if args.solution_key:
        print(f"      状态锁已更新      -> {STATE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
