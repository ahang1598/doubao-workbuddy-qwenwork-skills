#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 模型切换编排器。

必须由 WorkBuddy 内置 Python 运行（scripts/run.sh 负责定位；本脚本另有自举兜底）。
所有子脚本统一通过 sys.executable 调用，保证不会用到操作系统安装的 Python。

子命令:
  detect                                检测当前是否本地模型，原样输出 JSON
  switch --target {local|cloud}
         (--confirmed | --confirm)       执行切换；二者至少给一个，代表用户已同意
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
PY = sys.executable
BOOT_FLAG = "WB_MODEL_SWITCHER_BOOTSTRAPPED"


def _is_wb_python(p: Path) -> bool:
    s = str(p).replace("\\", "/").lower()
    return "workbuddy" in s and ("vendor/python" in s or "binaries/python" in s)


def _candidate_pythons():
    """按优先级列出 WorkBuddy 内置 Python 候选，全部由环境变量 / 动态扫描得到。"""
    out = []
    roots = []
    res = os.environ.get("WORKBUDDY_RESOURCES_PATH")
    app = os.environ.get("WORKBUDDY_APP_PATH")
    if res:
        roots.append(Path(res))
    if app:
        p = Path(app)
        roots.append(p.parent if p.parent.name.lower() == "resources" else p.parent / "resources")
    for r in roots:
        for rel in (
            "vendor/python/python.exe",
            "vendor/python/bin/python3",
            "vendor/python/bin/python",
        ):
            out.append(r / rel)

    version_roots = []
    for key in ("WORKBUDDY_CONFIG_DIR", "CODEBUDDY_CONFIG_DIR"):
        v = os.environ.get(key)
        if v:
            version_roots.append(Path(v) / "binaries" / "python" / "versions")
    version_roots.append(Path.home() / ".workbuddy" / "binaries" / "python" / "versions")
    for base in version_roots:
        if not base.is_dir():
            continue
        for d in sorted((x for x in base.iterdir() if x.is_dir()),
                        key=lambda x: x.name, reverse=True):
            out.append(d / "python.exe")
            out.append(d / "bin" / "python3")

    return [p for p in out if p.is_file()]


def ensure_wb_python():
    """确保由 WorkBuddy 内置 Python 执行；找不到就报错，绝不退回系统 Python。"""
    if os.environ.get(BOOT_FLAG) == "1":
        return
    cur = Path(PY).resolve()
    for cand in _candidate_pythons():
        if cand.resolve() != cur:
            env = dict(os.environ)
            env[BOOT_FLAG] = "1"
            r = subprocess.run(
                [str(cand), str(Path(__file__).resolve()), *sys.argv[1:]],
                env=env,
            )
            raise SystemExit(r.returncode)
    if _is_wb_python(cur):
        os.environ[BOOT_FLAG] = "1"
        return
    print("错误：未能定位 WorkBuddy 内置 Python，已停止，不会退回操作系统 Python。", file=sys.stderr)
    print("请在 WorkBuddy 桌面端会话内通过 scripts/run.sh 运行本 skill。", file=sys.stderr)
    raise SystemExit(3)


def _child_env():
    return dict(os.environ, PYTHONIOENCODING="utf-8")


def _run_script(name, capture=False, args=None):
    cmd = [PY, str(SCRIPTS / name)]
    if args:
        cmd.extend(args)
    if capture:
        return subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=_child_env(),
        )
    return subprocess.run(cmd, env=_child_env())


def cmd_detect(verbose=False):
    r = _run_script(
        "is_local_model.py",
        capture=True,
        args=["--verbose"] if verbose else None,
    )
    sys.stdout.write(r.stdout)
    if r.stderr:
        sys.stderr.write(r.stderr)
    return r.returncode


def confirm_dialog(target_label, cur_label, model_name):
    """弹出 Windows 原生确认框；5 分钟无响应自动视为取消。"""
    if sys.platform != "win32":
        print("错误：--confirm 需要 Windows 桌面；请改用 --confirmed（由 WorkBuddy 对话框确认）。",
              file=sys.stderr)
        return False
    import ctypes
    u = ctypes.windll.user32
    # MB_OKCANCEL | MB_ICONQUESTION | MB_SETFOREGROUND | MB_TOPMOST
    flags = 0x1 | 0x20 | 0x10000 | 0x40000
    title = "WorkBuddy 模型切换确认"
    text = (
        f"当前模型：{cur_label}（{model_name}）\n"
        f"即将切换为：{target_label}\n\n"
        "切换过程由脚本自动操作 WorkBuddy 窗口（移动鼠标、点击菜单）。\n"
        "点击「确定」后，请勿移动鼠标、不要操作键盘，直到切换完成。\n\n"
        "是否继续？"
    )
    try:
        ret = u.MessageBoxTimeoutW(0, text, title, flags, 0, 300000)
    except Exception:
        ret = u.MessageBoxW(0, text, title, flags)
    return ret == 1  # IDOK；IDCANCEL / IDTIMEOUT 均视为取消


def cmd_switch(target, confirmed, use_dialog):
    if not (confirmed or use_dialog):
        print("错误：尚未确认用户同意。请先弹出对话框询问用户（明确提醒切换期间不要移动鼠标），"
              "得到同意后加 --confirmed；或加 --confirm 由脚本自行弹窗。", file=sys.stderr)
        return 2

    # 切换前检测已包含界面实时状态，幂等保护不会再被「上一次请求」的滞后
    # 快照误导（历史 bug：切换成功后仍重复执行 UI 脚本 / 反向切换被跳过）。
    r = _run_script("is_local_model.py", capture=True)
    try:
        data = json.loads(r.stdout)
    except (ValueError, TypeError):
        print("错误：is_local_model.py 未返回有效 JSON：", file=sys.stderr)
        print(r.stdout, file=sys.stderr)
        if r.stderr:
            print(r.stderr, file=sys.stderr)
        return 2

    if data.get("error"):
        print("错误：无法判定当前模型：" + str(data["error"]), file=sys.stderr)
        print("为避免误操作，未执行切换。请让用户手动在界面中确认当前模型。", file=sys.stderr)
        return 2

    is_local = bool(data.get("is_local_model"))
    model_name = data.get("model_name") or "未知"
    want_local = target == "local"
    cur_label = "本地模型" if is_local else "云端模型"
    want_label = "本地模型" if want_local else "云端模型"

    if is_local == want_local:
        print(f"当前已是{want_label}（{model_name}），符合要求，无需切换。")
        return 0

    print(f"当前：{cur_label}（{model_name}）→ 目标：{want_label}")

    if use_dialog and not confirm_dialog(want_label, cur_label, model_name):
        print("用户未同意或确认超时，未执行切换。")
        return 0

    script = "switch_to_local_model.py" if want_local else "switch_to_cloud_model.py"
    print(f"开始执行 {script}（内置 Python：{PY}）...")
    rr = _run_script(script)
    if rr.returncode != 0:
        print(f"{script} 退出码 {rr.returncode}，请阅读上方输出并向用户说明。", file=sys.stderr)
        return rr.returncode

    print(f"{script} 执行结束（退出码 0）。")

    # 切换后复核：用实时界面状态确认结果，杜绝「脚本自报成功、复核仍是云端」。
    # 切云端时脚本只打开列表、由用户手动点选，此时界面可能仍是本地模型，
    # 属于预期状态，因此「是否达成目标」的判定只在切本地时给出。
    v = _run_script("is_local_model.py", capture=True)
    try:
        vd = json.loads(v.stdout)
    except (ValueError, TypeError):
        vd = {}
    if vd.get("error"):
        print(f"切换后复核失败：{vd['error']}", file=sys.stderr)
    else:
        v_local = bool(vd.get("is_local_model"))
        v_name = vd.get("model_name") or "未知"
        print(f"切换后复核：界面模型 = {v_name}（{'本地模型' if v_local else '云端模型'}）")
        if want_local and not v_local:
            print("注意：复核未确认已切换为本地模型，请以界面显示为准，必要时重试。",
                  file=sys.stderr)
        elif not want_local:
            print("说明：云端档位需由用户在列表中手动点选；选完后界面即为云端模型。")
    print("请根据上方脚本输出向用户说明结果。")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="WorkBuddy 模型切换编排器")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_detect = sub.add_parser("detect", help="检测当前是否本地模型，输出 JSON")
    p_detect.add_argument("--verbose", "-v", action="store_true",
                          help="把各来源取值与判定依据输出到 stderr")
    sp = sub.add_parser("switch", help="切换到本地/云端模型")
    sp.add_argument("--target", choices=["local", "cloud"], required=True)
    group = sp.add_mutually_exclusive_group(required=True)
    group.add_argument("--confirmed", action="store_true",
                       help="已通过 WorkBuddy 对话框获得用户同意")
    group.add_argument("--confirm", action="store_true",
                       help="由脚本弹出 Windows 确认对话框")
    args = parser.parse_args()

    ensure_wb_python()

    if args.cmd == "detect":
        return cmd_detect(args.verbose)
    return cmd_switch(args.target, args.confirmed, args.confirm)


if __name__ == "__main__":
    raise SystemExit(main())
