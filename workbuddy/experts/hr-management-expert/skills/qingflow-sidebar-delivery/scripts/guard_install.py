#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻流 solution install 幂等守卫。

背景：`qingflow builder solution install` 没有幂等保护，重复执行会生成两套同名应用，
且 CLI 无回滚/无 package 删除能力，只能逐个 `app delete` 手工清理。
本脚本在安装前加三层拦截，确保「只能执行一次」。

用法：
    # 只检查，不安装（默认，安全）
    python3 guard_install.py --solution-key fk6ocvrpe401 --package-name "轻流合同云2.0"

    # 确认无误后真正安装（不可逆，仅允许执行一次）
    python3 guard_install.py --solution-key fk6ocvrpe401 --package-name "轻流合同云2.0" --confirm

退出码：
    0 = 已安装（本次未执行安装）或安装成功且校验通过
    2 = 检测到重复包，需人工清理
    3 = 未安装，且未加 --confirm（dry-run 正常退出）
    4 = 安装后校验失败（数量异常）
    5 = 环境错误（CLI 未登录 / package-name 未提供）
"""

import argparse
import json
import os
import subprocess
import sys

STATE_PATH = os.path.expanduser("~/.workbuddy/qingflow-installed-solutions.json")


def sh(args):
    return subprocess.run(args, capture_output=True, text=True)


def load_state():
    if not os.path.exists(STATE_PATH):
        return {}
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def list_packages():
    r = sh(["qingflow", "builder", "package", "list", "--json"])
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError("package list 失败，请确认 qingflow CLI 已登录：" + r.stderr.strip()[:200])
    return json.loads(r.stdout).get("items", [])


def list_apps(package_name):
    r = sh(["qingflow", "app", "list", "--json"])
    if r.returncode != 0 or not r.stdout.strip():
        return []
    items = json.loads(r.stdout)
    if isinstance(items, dict):
        items = items.get("items", [])
    return [a for a in items if a.get("package_name") == package_name]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solution-key", required=True, help="解决方案 key，如 fk6ocvrpe401")
    ap.add_argument("--package-name", default="", help="安装后的方案包名称，用于幂等判定。首装探测（未知包名）时可省略，仅靠状态锁防护。")
    ap.add_argument("--confirm", action="store_true", help="真正执行安装；缺省仅检查")
    args = ap.parse_args()

    key = args.solution_key
    pkg_name = args.package_name

    # ---- 拦截层 1：本地状态锁（无论是否提供 package-name，都以此为准） ----
    state = load_state()
    if key in state:
        rec = state[key]
        print(f"[SKIP] 解决方案 {key} 已安装过（本地记录 package_id={rec.get('package_id')}，"
              f"安装于 {rec.get('installed_at') or rec.get('captured_at', '未知')}）。不再重复安装。")
        print(f"      稳定入口：{rec.get('uri', 'N/A')}")
        print(f"      若确认线上已被删除，请手动移除 {STATE_PATH} 中的 '{key}' 条目后重试。")
        return 0

    # ---- 拦截层 2：线上同名包检查（仅在已知包名时执行） ----
    if pkg_name:
        pkgs = list_packages()
        matched = [p for p in pkgs if p.get("package_name") == pkg_name]
        if len(matched) > 1:
            print(f"[BLOCK] 检测到 {len(matched)} 个同名方案包「{pkg_name}」，存在重复安装残留：")
            for p in matched:
                print(f"        package_id={p['package_id']}  {p.get('uri')}")
            print("        请先清理多余的空包/重复应用，再重试。清理后把保留的 package_id 写回本地状态文件。")
            return 2
        if len(matched) == 1:
            p = matched[0]
            state[key] = {"package_id": p["package_id"], "package_name": pkg_name, "uri": p.get("uri"), "installed_at": "unknown(pre-existing)"}
            save_state(state)
            apps = list_apps(pkg_name)
            print(f"[OK] 方案包「{pkg_name}」已存在（package_id={p['package_id']}，{len(apps)} 个应用）。未执行安装。")
            print(f"     {p.get('uri')}")
            return 0
    else:
        print(f"[NOTE] 未提供 package-name（首装探测模式）：仅按状态锁判断，跳过线上同名包检查。")

    # ---- 未安装 ----
    if not args.confirm:
        print(f"[DRY-RUN] 状态锁中无 {key} 记录，线上也未检出同名包。")
        print(f"          确认要安装请追加 --confirm。注意：install 无幂等保护，只能执行一次。")
        return 3

    # ---- 拦截层 3：安装后校验 ----
    print(f"[INSTALL] 开始安装 {key} …（不可逆，仅此一次）")
    r = sh(["qingflow", "builder", "solution", "install", "--solution-key", key, "--json"])
    if r.returncode != 0:
        print("[FAIL] 安装命令返回非零：", r.stderr.strip()[:300])
        return 4
    try:
        data = json.loads(r.stdout)
    except Exception:
        print("[FAIL] 无法解析安装结果，请人工核对线上是否已生成应用：", r.stdout[:300])
        return 4

    pkg_res = [x for x in data.get("resources", []) if x.get("resource_type") == "package"]
    app_res = [x for x in data.get("resources", []) if x.get("resource_type") == "app"]
    if not pkg_res:
        print("[FAIL] 安装结果中无 package 资源。")
        return 4
    pid = pkg_res[0].get("id")
    uri = pkg_res[0].get("uri")
    # 安装后若此前未提供包名，用返回的真实包名
    if not pkg_name:
        pkg_name = pkg_res[0].get("name", "")

    # 写状态锁（先写，防止后续重试重复安装）
    state[key] = {"package_id": pid, "package_name": pkg_name, "uri": uri, "installed_at": "just-now"}
    save_state(state)

    # 复核：同名包数量必须恰好为 1（有包名才做）
    if pkg_name:
        pkgs2 = list_packages()
        matched2 = [p for p in pkgs2 if p.get("package_name") == pkg_name]
        if len(matched2) != 1:
            print(f"[WARN] 安装后检测到 {len(matched2)} 个同名包「{pkg_name}」，疑似重复：")
            for p in matched2:
                print(f"       package_id={p['package_id']}  {p.get('uri')}")
            print("       请人工清理多余包（CLI 无 package 删除命令，需在轻流后台操作）。")
            return 4

    print(f"[DONE] 安装成功：{pkg_name}（package_id={pid}），新增 {len(app_res)} 个应用。")
    print(f"       {uri}")
    print(f"       [NEXT] 请立即运行 init_after_install.py 重建 id 映射：")
    print(f"              python3 init_after_install.py --package-name \"{pkg_name}\" --solution-key {key} --output-dir <输出目录>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
