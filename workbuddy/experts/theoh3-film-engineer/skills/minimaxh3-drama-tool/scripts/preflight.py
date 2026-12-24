#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
出片前环境预检（preflight）
=============================
在你烧掉 23 分钟显存和硬盘之前，先把会崩的原因查出来。

为什么要单独做这个
------------------
2026-10-07 实测发现两个**会在出片中途才炸**的隐患：

1. **内存吃紧**：H3 的 qwen3vl 文本编码器 **14956MB** + 主模型 **15240MB**
   必须靠 offload 到系统内存协同。若系统内存本就不宽裕，
   再叠加常驻大户（IDE/浏览器常各占数 GB），可用内存会被吃到个位数 GB
   → 加载时直接失败。

2. **显存预留不足**：显存总量 16275MB，H3 主模型就staged 15240MB，
   余量只剩 650MB。不加 `--reserve-vram 1.5` 必然在采样阶段 OOM。

用法
----
    python preflight.py                # 只检查
    python preflight.py --json# 机器可读

修复建议会按严重程度排序输出。**红色项不修就别开片。**
"""
import ctypes
import json
import os
import re
import subprocess
import sys

# ---- 本机实测基准（2026-10-07，ComfyUI 0.38.0日志）----
VRAM_TOTAL_MB = 16275          # Total VRAM
STAGED_H3 = 15240              # H3 主模型
STAGED_TE = 14956              # qwen3vl 文本编码器
STAGED_VVAE = 2677             # video VAE
STAGED_AVAE = 576              # audio VAE
# offload 到 CPU 的总量上界（TE + VAE 可部分常驻）
OFFLOAD_UPPER_MB = STAGED_TE + STAGED_VVAE + STAGED_AVAE

def _find_comfy_bat():
    """定位 ComfyUI 启动脚本（环境变量 COMFYUI_START_BAT > 常见安装路径）。"""
    env = os.environ.get("COMFYUI_START_BAT")
    if env and os.path.isfile(env):
        return env
    for c in (r"D:\ComfyUI\start_comfyui.bat", r"C:\ComfyUI\start_comfyui.bat",
              os.path.join(os.getcwd(), "start_comfyui.bat")):
        if os.path.isfile(c):
            return c
    return None            # 读不到：下方走「读不到启动脚本」警告分支


COMFY_BAT = _find_comfy_bat()


def ram_info():
    """物理内存状态。"""
    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS()
    m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {
        "total_mb": m.ullTotalPhys // (1024 * 1024),
        "avail_mb": m.ullAvailPhys // (1024 * 1024),
        "load_pct": int(m.dwMemoryLoad),
    }


def gpu_info():
    """显存状态 + 是否有计算进程。"""
    out = {"total_mb": VRAM_TOTAL_MB, "used_mb": 0, "free_mb": VRAM_TOTAL_MB,
           "procs": 0}
    try:
        q = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15, errors="ignore")
        if q.returncode == 0 and q.stdout.strip():
            t, u, f = [int(x) for x in q.stdout.strip().splitlines()[0].split(",")]
            out.update(total_mb=t, used_mb=u, free_mb=f)
        c = subprocess.run(
            ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15, errors="ignore")
        if c.returncode == 0:
            out["procs"] = len([l for l in c.stdout.splitlines() if l.strip()])
    except Exception:                                           # noqa
        pass
    return out


def comfy_running():
    """ComfyUI 是否在跑。"""
    try:
        t = subprocess.run(["tasklist"], capture_output=True, text=True,
                           timeout=20, errors="ignore").stdout
        return bool(re.search(r"main\.py", t, re.I))
    except Exception:                                           # noqa
        return False


def top_mem_procs(n=6):
    """内存占用最高的进程。"""
    try:
        o = subprocess.run(["tasklist", "/FO", "CSV", "/NH"],
                           capture_output=True, text=True,
                           timeout=25, errors="ignore").stdout
        rows = []
        for l in o.splitlines():
            p = l.split('\",\"')
            if len(p) < 5:
                continue
            m = re.search(r"([\d,]+)\s*K", p[4])
            if m:
                rows.append((int(m.group(1).replace(",", "")), p[0].strip('"')))
        rows.sort(reverse=True)
        return [{"name": nm, "mb": kb // 1024} for kb, nm in rows[:n] if kb > 300 * 1024]
    except Exception:                                           # noqa
        return []


def bat_params():
    """解析启动脚本实际参数（只取 main.py 那一行，止于行尾/续行符）。"""
    if not COMFY_BAT or not os.path.exists(COMFY_BAT):
        return None
    try:
        raw = open(COMFY_BAT, "rb").read().decode("utf-8", errors="replace")
        # 合并bat 续行（^ 结尾）
        txt = re.sub(r"\^\s*\r?\n", " ", raw)
        # 只匹配 main.py 所在那条逻辑行，遇到 rem/其它命令即止
        m = re.search(r"python\s+main\.py(.*?)(?=%\*|\r?\n\s*(?:echo|pause|rem)\b|\Z)",
                      txt, re.S | re.I)
        return re.sub(r"\s+", " ", m.group(1)) if m else None
    except Exception:                                           # noqa
        return None


def check():
    """跑全部检查，返回 (issues, info)。"""
    issues = []          # (等级, 标题, 详情, 修复建议)
    info = {}

    ram = ram_info()
    gpu = gpu_info()
    info.update(ram=ram, gpu=gpu)
    info["comfy_running"] = comfy_running()

    # ---------- 1) 内存 ----------
    need_mb = OFFLOAD_UPPER_MB          # 最坏情况全offload
    avail = ram["avail_mb"]
    if avail < 4096:
        issues.append((
            "🔴 致命", "可用内存严重不足",
            "当前可用 %.1f GB，而 H3 最坏情况需 offload 约 %.1f GB "
            "(qwen3vl %.1fGB + VideoVAE %.1fGB + AudioVAE %.1fGB)"
            % (avail / 1024, need_mb / 1024, STAGED_TE / 1024,
               STAGED_VVAE / 1024, STAGED_AVAE / 1024),
            "关掉占内存的大户后重试（IDE/浏览器/IM 常驻都能到数 GB）；"
            "另外浏览器/钉钉/游戏都能关。**内存不足会让ComfyUI 加载时直接失败**，"
            "而且往往表现为「加载到一半停住」而非明确报错。"))
    elif avail < need_mb // 2:
        issues.append((
            "🟡 警告", "可用内存偏紧",
            "可用 %.1f GB。H3 通常能跑（TE 会部分 offload），但批量多任务时"
            "容易在 VAE decode 阶段崩。" % (avail / 1024),
            "出片前关掉浏览器；批量跑时每条之间重启 ComfyUI 释放内存碎片。"))

    if ram["load_pct"] >= 90:
        issues.append((
            "🟡 警告", "内存占用率过高",
            "当前 %d%%" % ram["load_pct"],
            "见下方「大户清单」，出片前建议压到 70% 以下。"))

    # ---------- 2) 显存 ----------
    if gpu["procs"] > 0:
        issues.append((
            "🟡 警告", "GPU 上有 %d 个进程" % gpu["procs"],
            "已用 %d MB / 共 %d MB" % (gpu["used_mb"], gpu["total_mb"]),
            "其他进程（如浏览器硬件加速、QQ 游戏模式）会抢显存。"
            "**H3 单模型就要 15.2GB，余量极小**，务必关掉。"))

    margin = gpu["total_mb"] - STAGED_H3
    if margin < 1200:
        issues.append((
            "🟡 警告", "显存余量吃紧",
            "总量 %d MB − H3 主模型 %d MB = 余量仅 %d MB"
            % (gpu["total_mb"], STAGED_H3, margin),
            "必须靠 `--reserve-vram 1.5` + 动态分层加载。"
            "确认启动脚本带了该参数。"))

    # ---------- 3) 启动参数 ----------
    params = bat_params()
    info["launch_params"] = params
    if params is None:
        issues.append(("🟡 警告", "读不到启动脚本",
                       COMFY_BAT or "（未找到，可设 COMFYUI_START_BAT 指定）",
                       "手动确认启动参数含 --reserve-vram 1.5 --cache-none。"))
    else:
        need = ["--reserve-vram", "--cache-none"]
        missing = [p for p in need if p not in params]
        if missing:
            issues.append((
                "🔴 致命", "启动脚本缺关键参数",
                "缺少 %s（当前: main.py%s）" % (" ".join(missing), params.strip()),
                "改用 ComfyUI 目录下的 start_comfyui.bat（已按实测硬件配好）。"
                "缺 --reserve-vram 会在采样阶段 OOM，且**跑满 5 分钟才报错**。"))
        if "0.0.0.0" in params:
            issues.append((
                "🟡 警告", "监听 0.0.0.0 有局域网暴露风险",
                "ComfyUI **默认无访问控制**，绑 0.0.0.0 等于把出片接口开到局域网。",
                "改成 --listen 127.0.0.1。"))
        for bad, why in [("--highvram",
                          "会强制模型常驻显存，H3 单模型 15.2GB 必然 OOM"),
                         ("--lowvram",
                          "动态 VRAM 启用时形同虚设（日志实测 dynamic loading），"
                          "不会带来任何好处")]:
            if bad in params:
                issues.append(("🟡 警告", "启动参数 %s 不合适" % bad, why,
                               "删掉它。默认 NORMAL_VRAM + 动态分层加载才是正解。"))

    # ---------- 4) ComfyUI 状态 ----------
    if info["comfy_running"]:
        issues.append(("ℹ️ 提示", "ComfyUI 正在运行",
                       "preflight 测的内存是运行态的",
                       "如果只是查参数可忽略；真要出片请确保它是用正确参数启动的。"))

    info["top_mem"] = top_mem_procs()
    return issues, info


def main():
    issues, info = check()
    if "--json" in sys.argv:
        print(json.dumps({"issues": [
            {"level": a, "title": b, "detail": c, "fix": d} for a, b, c, d in issues],
            "info": info}, ensure_ascii=False, indent=2))
        return 0

    print("=" * 72)
    print("H3 出片前环境预检")
    print("=" * 72)
    print("显存 %d MB（已用 %d）/ 内存 %d MB（已用 %d%%）/ ComfyUI %s"
          % (info["gpu"]["total_mb"], info["gpu"]["used_mb"],
             info["ram"]["total_mb"], info["ram"]["load_pct"],
             "运行中" if info["comfy_running"] else "未运行"))
    print("启动参数: main.py%s" % (info["launch_params"] or "(读不到)"))
    print()

    if info["top_mem"]:
        print("内存大户 TOP:")
        for p in info["top_mem"]:
            print("   %7.2f GB  %s" % (p["mb"] / 1024, p["name"][:44]))
        print()

    if not issues:
        print("✅ 未发现问题，可以开片。")
        return 0

    order = {"🔴 致命": 0, "🟡 警告": 1, "ℹ️ 提示": 2}
    issues.sort(key=lambda x: order.get(x[0], 9))
    for lv, title, detail, fix in issues:
        print("[%s] %s" % (lv, title))
        print("       %s" % detail)
        print("       → %s" % fix)
        print()
    fatal = sum(1 for i in issues if i[0] == "🔴 致命")
    if fatal:
        print("=" * 72)
        print("结论: %d 个致命问题，先修再开片。" % fatal)
        return 2
    print("=" * 72)
    print("结论: 无致命问题，可开片（注意黄色警告）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
