#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""probe_env.py — 本机环境探测（只读，不安装、不修改任何东西）。

用途：H3 环境装配的第一步。每次会话先跑这个，拿到真实约束再说方案。
用法：
    python probe_env.py            # 人读报告
    python probe_env.py --json     # 结构化 JSON

设计原则：
- 只读。不装包、不改配置、不写注册表。
- 读不到就标 "unknown"，绝不用常见值填充（宁可让使用者手动补，也不要给假数据）。
- 跨平台：Windows 优先，兼容 Linux / macOS。
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys


def _fix_stdout():
    """Windows 控制台默认 GBK，输出中文/符号可能炸，尽量切 UTF-8。"""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def run(cmd, timeout=12):
    """跑命令并返回 (ok, stdout+stderr)。失败不抛异常。"""
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True,
                           timeout=timeout)
        out = (p.stdout or b"") + (p.stderr or b"")
        return True, out.decode("utf-8", "replace").strip()
    except Exception as e:
        return False, str(e)


# ------------------------------------------------------------------ 基础

def os_info():
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "python_exe": sys.executable,
        "is_64bit": sys.maxsize > 2 ** 32,
    }


def cpu_info():
    info = {"logical_cores": os.cpu_count(), "model": platform.processor() or "unknown"}
    if platform.system() == "Windows":
        ok, out = run(["wmic", "cpu", "get", "name"], timeout=10)
        if ok:
            lines = [x.strip() for x in out.splitlines() if x.strip() and x.strip().lower() != "name"]
            if lines:
                info["model"] = lines[0]
    elif platform.system() == "Linux":
        try:
            with open("/proc/cpuinfo", "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.lower().startswith("model name"):
                        info["model"] = line.split(":", 1)[1].strip()
                        break
        except Exception:
            pass
    return info


def mem_info():
    """返回 {total_gb, available_gb}；读不到给 None。"""
    total = avail = None
    system = platform.system()
    try:
        if system == "Windows":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                total = st.ullTotalPhys / (1024 ** 3)
                avail = st.ullAvailPhys / (1024 ** 3)
        elif system == "Linux":
            with open("/proc/meminfo", "r", encoding="utf-8", errors="replace") as f:
                d = {}
                for line in f:
                    parts = line.split(":")
                    if len(parts) == 2:
                        d[parts[0].strip()] = parts[1].strip()
            total = int(d["MemTotal"].split()[0]) / (1024 ** 2)
            avail = int(d["MemAvailable"].split()[0]) / (1024 ** 2)
        elif system == "Darwin":
            ok, out = run(["sysctl", "-n", "hw.memsize"], timeout=8)
            if ok and out.isdigit():
                total = int(out) / (1024 ** 3)
    except Exception:
        pass
    return {
        "total_gb": round(total, 1) if total else None,
        "available_gb": round(avail, 1) if avail else None,
    }


def disk_info(paths=None):
    """返回各挂载点/盘符剩余空间。"""
    out = []
    if paths is None:
        if platform.system() == "Windows":
            paths = ["%s:\\" % c for c in "CDEFGH" if os.path.exists("%s:\\" % c)]
        else:
            paths = ["/"]
    for p in paths:
        try:
            u = shutil.disk_usage(p)
            out.append({"path": p, "total_gb": round(u.total / 1024 ** 3, 1),
                        "free_gb": round(u.free / 1024 ** 3, 1)})
        except Exception:
            continue
    return out


# ------------------------------------------------------------------ GPU

def gpu_info():
    """nvidia-smi 优先；读不到返回空列表 + 原因。"""
    result = {"gpus": [], "source": "nvidia-smi", "error": None}
    query = "name,memory.total,memory.free,driver_version,temperature.gpu,utilization.gpu"
    ok, out = run(["nvidia-smi", "--query-gpu=" + query, "--format=csv,noheader,nounits"], timeout=15)
    if not ok or not out:
        result["error"] = out if out else "nvidia-smi 不可用（可能无 NVIDIA 显卡或驱动未装）"
        return result
    for line in out.splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 6:
            continue
        name = parts[0]
        try:
            total = float(parts[1]) / 1024.0
            free = float(parts[2]) / 1024.0
        except Exception:
            continue
        laptop = bool(re.search(r"laptop|max-q|mobile", name, re.I))
        result["gpus"].append({
            "name": name,
            "vram_total_gb": round(total, 1),
            "vram_free_gb": round(free, 1),
            "driver": parts[3],
            "temp_c": parts[4],
            "util_pct": parts[5],
            "laptop": laptop,
        })
    # CUDA 版本（nvidia-smi 头部）。新驱动把 "CUDA Version" 改叫 "CUDA UMD Version"，
    # 两种都要兼容，否则新版驱动上会读成 None。
    ok2, out2 = run(["nvidia-smi"], timeout=12)
    if ok2:
        m = (re.search(r"CUDA UMD Version:\s*([\d.]+)", out2)
             or re.search(r"CUDA Version:\s*([\d.]+)", out2))
        result["cuda_version"] = m.group(1) if m else None
    return result


# ------------------------------------------------------------------ 运行时

def torch_info():
    info = {"installed": False, "version": None, "cuda_available": None,
            "cuda_version": None, "device_count": None}
    try:
        import torch  # noqa
        info["installed"] = True
        info["version"] = getattr(torch, "__version__", None)
        try:
            info["cuda_available"] = bool(torch.cuda.is_available())
            info["cuda_version"] = getattr(torch.version, "cuda", None)
            info["device_count"] = torch.cuda.device_count() if info["cuda_available"] else 0
        except Exception:
            pass
    except Exception:
        pass
    return info


# ------------------------------------------------------------------ ComfyUI

COMFY_HINTS = [
    r"D:\ComfyUI\ComfyUI", r"D:\ComfyUI", r"C:\ComfyUI",
    os.path.expanduser("~/ComfyUI"), os.path.expanduser("~/comfyui"),
]


def find_comfyui():
    found = []
    for p in COMFY_HINTS:
        if p and os.path.isdir(p) and os.path.isfile(os.path.join(p, "main.py")):
            found.append(os.path.abspath(p))
    # 父目录里找一层（ComfyUI 目录下再套一层 ComfyUI 的常见情况）。
    # 跳过 `_` 开头的目录：那是探测残留/临时副本（如 _probe_comfy），不是真装的那份。
    for p in list(COMFY_HINTS):
        if p and os.path.isdir(p):
            try:
                for name in os.listdir(p):
                    if name.startswith("_") or name.startswith("."):
                        continue
                    cand = os.path.join(p, name)
                    if os.path.isfile(os.path.join(cand, "main.py")):
                        found.append(os.path.abspath(cand))
            except Exception:
                pass
    # 去重
    seen, uniq = set(), []
    for f in found:
        k = f.lower()
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def embedded_python_torch(comfy_path):
    """真正跑推理的 torch 在 ComfyUI 用的那个 venv 里，不是系统 Python。

    实测坑：ComfyUI 装在 ComfyUI 根目录，但 venv 在 **上一级** venv。
    所以包内和上一级都要找，否则会误报「torch 未安装」。
    只读：调它的 -c 打印版本，不装任何东西。
    """
    subs = ("python_embeded/python.exe", "python_embeded/bin/python",
            "venv/Scripts/python.exe", "venv/bin/python", ".venv/Scripts/python.exe")
    bases = [comfy_path, os.path.dirname(comfy_path.rstrip("\\/"))]
    cands = []
    for base in bases:
        for sub in subs:
            p = os.path.join(base, sub)
            if os.path.isfile(p) and p not in cands:
                cands.append(p)
    for py in cands:
        code = ("import torch,sys;"
                "print(torch.__version__,'|',torch.cuda.is_available(),'|',"
                "getattr(torch.version,'cuda',None),'|',"
                "(torch.cuda.device_count() if torch.cuda.is_available() else 0))")
        ok, out = run([py, "-c", code], timeout=90)
        if ok and "|" in out:
            parts = [x.strip() for x in out.splitlines()[-1].split("|")]
            return {"python": py, "version": parts[0],
                    "cuda_available": parts[1], "cuda_version": parts[2],
                    "device_count": parts[3]}
    return None


def scan_comfyui(path):
    info = {"path": path, "custom_nodes": [], "models": {}, "version": None}
    cn = os.path.join(path, "custom_nodes")
    if os.path.isdir(cn):
        for n in sorted(os.listdir(cn)):
            full = os.path.join(cn, n)
            if os.path.isdir(full) and not n.startswith("."):
                info["custom_nodes"].append(n)
    models_dir = os.path.join(path, "models")
    if os.path.isdir(models_dir):
        for sub in sorted(os.listdir(models_dir)):
            sd = os.path.join(models_dir, sub)
            if not os.path.isdir(sd):
                continue
            files, size = 0, 0
            for dp, dns, fns in os.walk(sd):
                for f in fns:
                    files += 1
                    try:
                        size += os.path.getsize(os.path.join(dp, f))
                    except Exception:
                        pass
            if files:
                info["models"][sub] = {"files": files, "size_gb": round(size / 1024 ** 3, 2)}
    # 版本：读 comfyui_version.py 或 pyproject
    for cand in ("comfyui_version.py", "pyproject.toml"):
        p = os.path.join(path, cand)
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    t = f.read()
                m = re.search(r'__version__\s*=\s*["\']([^"\']+)', t) or \
                    re.search(r'version\s*=\s*["\']([^"\']+)', t)
                if m:
                    info["version"] = m.group(1)
                    break
            except Exception:
                pass
    info["embedded_torch"] = embedded_python_torch(path)
    return info


def port_probe(port=8189):
    """端口是否 listen + HTTP 状态码（listen 不等于服务可用）。"""
    import socket
    res = {"port": port, "listening": False, "http_status": None}
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=2):
            res["listening"] = True
    except Exception:
        return res
    if res["listening"]:
        try:
            import urllib.request
            with urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=5) as r:
                res["http_status"] = r.status
        except Exception as e:
            res["http_status"] = "error: %s" % type(e).__name__
    return res


# ------------------------------------------------------------------ 汇总

def tier_hint(gpus, mem):
    """只给「档位建议」，不是门槛。

    定档用 **total**（物理显存），不是 free：
    free 是瞬时值，ComfyUI 在跑时会掉到 3GB，按它定档会把 24GB 卡误判成 S 档。
    free 只用于提示「当前还有多少可立即调度」，并单独告警是否被占用。
    """
    if not gpus:
        return {"tier": "S", "reason": "未检测到 NVIDIA GPU，建议本地只做资产、出片走云端"}
    g = gpus[0]
    vram = g["vram_total_gb"]
    free = g.get("vram_free_gb") or 0
    laptop_note = "（笔记本版，注意温度墙/功耗墙）" if g["laptop"] else ""
    busy_note = ""
    if vram and free / vram < 0.5:
        busy_note = ("；当前仅剩 %.1f/%.1f GB 空闲，可能有任务在跑"
                     "（定档按物理显存，不看瞬时占用）" % (free, vram))
    if vram < 8:
        tier, note = "S", "本地做资产/极短低分辨率，出片优先云端"
    elif vram < 12:
        tier, note = "M", "480p 短片段，量化权重 + 短时长"
    elif vram < 16:
        tier, note = "L", "480p/720p 中短片段，分段拼接"
    elif vram < 24:
        tier, note = "XL", "720p 常规片段，控峰值与并发"
    else:
        tier, note = "XXL", "720p 长片段、可批量"
    return {"tier": tier,
            "basis_vram_gb": round(vram, 1),
            "vram_free_gb": round(free, 1),
            "note": note + laptop_note + busy_note}


def main():
    _fix_stdout()
    ap = argparse.ArgumentParser(description="H3 环境探测（只读）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--port", type=int, default=8189, help="ComfyUI 端口，默认 8189")
    args = ap.parse_args()

    gpus = gpu_info()
    mem = mem_info()
    disks = disk_info()
    comfy_dirs = find_comfyui()
    comfy = [scan_comfyui(d) for d in comfy_dirs[:3]]
    probe = {
        "os": os_info(),
        "cpu": cpu_info(),
        "memory": mem,
        "disks": disks,
        "gpu": gpus,
        "torch": torch_info(),
        "comfyui": comfy,
        "service": port_probe(args.port),
        "tier": tier_hint(gpus["gpus"], mem),
    }

    if args.json:
        print(json.dumps(probe, ensure_ascii=False, indent=2))
        return 0

    # ---- 人读报告
    o = probe["os"]
    print("=" * 62)
    print("H3 环境探测报告")
    print("=" * 62)
    print("系统   : %s %s (%s, 64bit=%s)" % (o["system"], o["release"], o["machine"], o["is_64bit"]))
    print("Python : %s" % o["python"])
    print("CPU    : %s | 逻辑核心 %s" % (probe["cpu"]["model"], probe["cpu"]["logical_cores"]))
    if mem["total_gb"]:
        print("内存   : %.1f GB（可用 %.1f GB）" % (mem["total_gb"], mem["available_gb"] or 0))
    else:
        print("内存   : 未探测到（需要手动提供）")

    print("\n磁盘：")
    for d in disks:
        print("  %-4s 总 %6.1f GB | 剩余 %6.1f GB" % (d["path"], d["total_gb"], d["free_gb"]))
    if not disks:
        print("  未探测到")

    print("\nGPU：")
    if gpus["gpus"]:
        for g in gpus["gpus"]:
            print("  %s" % g["name"])
            print("    显存 %.1f GB（空闲 %.1f GB）%s" % (
                g["vram_total_gb"], g["vram_free_gb"], "  [笔记本版]" if g["laptop"] else ""))
            print("    驱动 %s | CUDA %s | 温度 %s C | 占用 %s%%" % (
                g["driver"], gpus.get("cuda_version"), g["temp_c"], g["util_pct"]))
    else:
        print("  未探测到 —— %s" % gpus.get("error"))

    t = probe["torch"]
    print("\n系统 Python 的 torch：%s" % (
        "未安装（正常 —— ComfyUI 一般用自带 venv，见下）" if not t["installed"] else
        "%s | CUDA 可用=%s | 编译 CUDA=%s" % (
            t["version"], t["cuda_available"], t["cuda_version"])))

    print("\nComfyUI：")
    if comfy:
        for c in comfy:
            print("  路径: %s" % c["path"])
            print("  版本: %s | 自定义节点 %d 个" % (c["version"] or "未探测到", len(c["custom_nodes"])))
            et = c.get("embedded_torch")
            if et:
                print("  自带环境: %s" % et["python"])
                print("    torch %s | CUDA 可用=%s | 编译 CUDA=%s" % (
                    et["version"], et["cuda_available"], et["cuda_version"]))
            if c["custom_nodes"]:
                print("  节点: %s%s" % (", ".join(c["custom_nodes"][:12]),
                                      " ..." if len(c["custom_nodes"]) > 12 else ""))
            if c["models"]:
                print("  模型目录:")
                for k, v in list(c["models"].items())[:10]:
                    print("    models/%-16s %3d 文件  %6.2f GB" % (k, v["files"], v["size_gb"]))
            else:
                print("  模型目录: 空")
    else:
        print("  未找到（常见位置都没命中，需要用户提供安装路径）")

    s = probe["service"]
    print("\n服务 %d：listen=%s | HTTP=%s" % (s["port"], s["listening"], s["http_status"]))

    tr = probe["tier"]
    print("\n" + "-" * 62)
    print("档位建议: %s（按可用显存 %.1f GB）" % (tr["tier"], tr.get("basis_vram_gb", 0)))
    print("说明: %s" % tr["note"])
    print("-" * 62)
    print("下一步: 按 references/tier-matrix.md 定档 → references/community-sources.md 检索当前资产")
    return 0


if __name__ == "__main__":
    sys.exit(main())
