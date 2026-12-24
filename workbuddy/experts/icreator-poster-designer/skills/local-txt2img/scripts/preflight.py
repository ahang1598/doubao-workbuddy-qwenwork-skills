#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""local-txt2img 的前置检查: 平台判定 + 免责声明状态。

用法:
    python scripts/preflight.py                      # 打印一行 JSON
    python scripts/preflight.py --accept-disclaimer  # 用户明确接受后记录

输出字段:
    ok                   true(可以本地绘图) | false(本技能返回失败)
    os                   windows | mac | linux
    cpu                  CPU 厂商(小写): intel | amd | qualcomm | apple | ... | unknown
    is_aipc              true | false | null(无法判定)
    disclaimer_accepted  当前版本的免责声明是否已被接受(仅 ok 为 true 时有意义)
    disclaimer           免责声明文件的绝对路径
    error                仅 ok 为 false 时带: {"code": "not_aipc", "message": "..."}
    next                 下一步提示

退出码: 0 本机可以本地绘图, 1 本技能返回失败(仍会输出上面那一行 JSON)。

本技能只负责本地绘图: 本机不支持时只返回失败, 之后用什么方案由调用方(专家)决定,
这里不做任何云端兜底。

判定口径与 provision.py 一致: 只有明确判定为非 AIPC(或非 Windows)才返回失败;
无法判定时继续, 以免一次检测失败就误拦受支持的机器。

免责声明文件随本机使用的模型自动选择(docs/disclaimer.md 或 docs/disclaimer-legacy.md),
接受记录按该文件的 SHA256 绑定: 声明内容(含模型链接)
一旦变化就需要重新接受。记录放在 %USERPROFILE%\\.openvino 下, 不写技能目录
(技能目录随专家包更新会被整体替换, 也可能只读)。
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("USERPROFILE") or Path.home())
SKILL_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_DIR / "runtime" / "scripts"))
import model_profile  # noqa: E402  纯标准库


def _disclaimer_path():
    """免责声明随本机实际使用的模型而定(模型链接不同), 由脚本自动选择。"""
    try:
        rel = model_profile.resolve_profile(SKILL_DIR / "runtime" / "info.json").disclaimer
    except Exception:
        rel = "docs/disclaimer.md"
    return SKILL_DIR / rel


DISCLAIMER = _disclaimer_path()
PLATFORM_EXE = SKILL_DIR / "bin" / "platform.exe"
AIPC_CACHE = HOME / ".openvino" / "aipc-result"
ACCEPT_FILE = HOME / ".openvino" / "local-txt2img" / "disclaimer-accepted.json"

NOT_AIPC_MESSAGE = "本机不是 Intel AIPC 平台, 不能本地绘图"


def host_os():
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "mac"
    return "linux"


def _platform_exe(*args, timeout=60):
    if host_os() != "windows" or not PLATFORM_EXE.is_file():
        return None
    try:
        r = subprocess.run([str(PLATFORM_EXE), *args], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout,
                           text=True, errors="replace")
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def cpu_vendor():
    out = _platform_exe("--all")
    vendor_id = ""
    if out:
        try:
            vendor_id = (json.loads(out).get("cpu") or {}).get("vendor_id") or ""
        except ValueError:
            vendor_id = ""
    text = (vendor_id or platform.processor() or "").lower()
    for key, name in (("intel", "intel"), ("amd", "amd"), ("qualcomm", "qualcomm"),
                      ("apple", "apple"), ("arm", "arm")):
        if key in text:
            return name
    return text.split()[0] if text.split() else "unknown"


def aipc_verdict():
    """返回 "1"(是 AIPC) / "0"(明确不是) / ""(无法判定)。结果缓存到 aipc-result。"""
    if os.environ.get("LOCAL_TXT2IMG_SKIP_AIPC_CHECK") == "1":
        return "1"
    if host_os() != "windows":
        return "0"
    verdict = ""
    if AIPC_CACHE.is_file():
        verdict = AIPC_CACHE.read_text(encoding="utf-8", errors="replace").strip()
    if verdict in ("0", "1"):
        return verdict
    verdict = (_platform_exe("--is-aipc") or "").strip()
    if verdict in ("0", "1"):
        try:
            AIPC_CACHE.parent.mkdir(parents=True, exist_ok=True)
            AIPC_CACHE.write_text(verdict, encoding="ascii")
        except OSError:
            pass
        return verdict
    return ""


def disclaimer_digest():
    try:
        return hashlib.sha256(DISCLAIMER.read_bytes()).hexdigest()
    except OSError:
        return None


def disclaimer_accepted():
    digest = disclaimer_digest()
    if digest is None:
        return False
    try:
        data = json.loads(ACCEPT_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("sha256") == digest


def accept_disclaimer():
    digest = disclaimer_digest()
    if digest is None:
        raise RuntimeError("免责声明文件缺失: %s" % DISCLAIMER)
    ACCEPT_FILE.parent.mkdir(parents=True, exist_ok=True)
    ACCEPT_FILE.write_text(json.dumps({
        "sha256": digest,
        "accepted_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def report():
    verdict = aipc_verdict()
    supported = verdict != "0"
    accepted = disclaimer_accepted()
    out = {
        "ok": supported,
        "os": host_os(),
        "cpu": cpu_vendor(),
        "is_aipc": {"1": True, "0": False}.get(verdict),
        "disclaimer_accepted": accepted,
        "disclaimer": str(DISCLAIMER),
    }
    if not supported:
        out["error"] = {"code": "not_aipc", "message": NOT_AIPC_MESSAGE}
        out["next"] = ("本技能到此结束并返回失败(not_aipc): 不展示免责声明, 不运行 provision.py / run.py。"
                       "后续方案由调用方决定。")
    elif not accepted:
        out["next"] = "向用户原样展示 disclaimer 全文并请其选择是否接受; 接受后运行 preflight.py --accept-disclaimer。"
    else:
        out["next"] = "以宿主后台任务启动 provision.py, 用 status.py 查询到 success(已装配会很快结束), 然后 run.py 生成图片。"
    return out


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="local-txt2img 前置检查")
    ap.add_argument("--accept-disclaimer", action="store_true",
                    help="记录用户已接受当前版本的免责声明(仅在用户明确接受后使用)")
    args = ap.parse_args()
    if args.accept_disclaimer:
        try:
            accept_disclaimer()
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True, "disclaimer_accepted": True}, ensure_ascii=False))
        return 0
    out = report()
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
