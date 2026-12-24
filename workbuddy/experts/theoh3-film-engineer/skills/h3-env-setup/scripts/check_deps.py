#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_deps.py — ComfyUI 自定义节点的 Python 依赖体检（只读）。

为什么需要：节点装上但启动日志里 `IMPORT FAILED`，九成是 requirements.txt 里的包没装，
而 ComfyUI 的启动日志只会告诉你「这个节点加载失败」，不会告诉你缺哪个包。
这个脚本把所有 custom_nodes 的 requirements.txt 汇总，逐个用 ComfyUI 自己的
解释器去 import 检查，直接给出「缺哪些包、属于哪个节点」。

用法：
    python check_deps.py --comfy "<ComfyUI根目录>"
    python check_deps.py --comfy "<ComfyUI根目录>" --json

只读：只做 import 探测，不安装任何包。
"""
import argparse
import json
import os
import re
import subprocess
import sys


def _fix_stdout():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def find_python(comfy_path):
    subs = ("python_embeded/python.exe", "python_embeded/bin/python",
            "venv/Scripts/python.exe", "venv/bin/python", ".venv/Scripts/python.exe")
    bases = [comfy_path, os.path.dirname(comfy_path.rstrip("\\/"))]
    for base in bases:
        for sub in subs:
            p = os.path.join(base, sub)
            if os.path.isfile(p):
                return p
    return sys.executable


def parse_requirements(path):
    """解析 requirements.txt，返回 [(import_name, raw_line)]。
    跳过 -r/-e/注释/git+/http/本地路径/环境标记里的非包行。"""
    out = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return out
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        if "://" in line or line.startswith("git+") or line.startswith("."):
            continue
        # 去掉版本约束与 extras
        name = re.split(r"[<>=!~;\[\s]", line, maxsplit=1)[0].strip()
        if not name or not re.match(r"^[A-Za-z0-9_.\-]+$", name):
            continue
        # 包名 -> import 名（常见映射）
        imp = name.lower().replace("-", "_")
        out.append((imp, line))
    return out


def missing_modules(py, modules):
    """批量 import 探测：一次起一个解释器，传所有模块名。"""
    if not modules:
        return set()
    code = (
        "import importlib,sys\n"
        "mods=sys.argv[1:]\n"
        "bad=[]\n"
        "for m in mods:\n"
        "    try:\n"
        "        importlib.import_module(m)\n"
        "    except Exception:\n"
        "        bad.append(m)\n"
        "print('MISSING:'+','.join(bad))\n"
    )
    try:
        p = subprocess.run([py, "-c", code] + sorted(modules),
                           capture_output=True, timeout=180)
        out = (p.stdout or b"").decode("utf-8", "replace")
        for line in out.splitlines():
            if line.startswith("MISSING:"):
                body = line[len("MISSING:"):].strip()
                return set(x for x in body.split(",") if x)
    except Exception:
        pass
    return set()


# 包名和 import 名不一致的常见情况。
# 不补这张表会大量误报 —— 例如 opencv-python-headless 的 import 名是 cv2，
# 已装也会被报成「缺失」，用户会白装一遍。
ALIAS = {
    "pillow": "PIL",
    "opencv_python": "cv2",
    "opencv_contrib_python": "cv2",
    "opencv_python_headless": "cv2",
    "opencv_contrib_python_headless": "cv2",
    "pyyaml": "yaml",
    "beautifulsoup4": "bs4",
    "scikit_image": "skimage",
    "scikit_learn": "sklearn",
    "python_dateutil": "dateutil",
    "protobuf": "google.protobuf",
    "faiss_cpu": "faiss",
    "faiss_gpu": "faiss",
    # 运行时包名 != 发行包名
    "onnxruntime_gpu": "onnxruntime",
    "onnxruntime_openvino": "onnxruntime",
    "onnxruntime_directml": "onnxruntime",
    "gitpython": "git",
    "pygithub": "github",
    "matrix_nio": "nio",
    "open_clip_torch": "open_clip",
    "albumentationsx": "albumentations",
    "sentence_transformers": "sentence_transformers",
    "python_socketio": "socketio",
    "pynvml": "pynvml",
    "nvidia_ml_py": "pynvml",
    "imageio_ffmpeg": "imageio_ffmpeg",
    "ffmpeg_python": "ffmpeg",
    "pydub": "pydub",
    "soundfile": "soundfile",
    "librosa": "librosa",
}


def main():
    _fix_stdout()
    ap = argparse.ArgumentParser(description="ComfyUI 自定义节点依赖体检（只读）")
    ap.add_argument("--comfy", required=True, help="ComfyUI 根目录（含 main.py 的那层）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    comfy = os.path.abspath(args.comfy)
    cn = os.path.join(comfy, "custom_nodes")
    if not os.path.isdir(cn):
        print("找不到 custom_nodes: %s" % cn)
        return 2

    py = find_python(comfy)
    report = {"comfyui": comfy, "python": py, "nodes": {}, "missing": {}}

    all_mods = {}
    for node in sorted(os.listdir(cn)):
        nd = os.path.join(cn, node)
        if not os.path.isdir(nd) or node.startswith("."):
            continue
        reqs = []
        for cand in ("requirements.txt", "requirement.txt"):
            p = os.path.join(nd, cand)
            if os.path.isfile(p):
                reqs = parse_requirements(p)
                break
        if not reqs:
            continue
        report["nodes"][node] = [raw for _, raw in reqs]
        for imp, raw in reqs:
            mod = ALIAS.get(imp, imp)
            all_mods.setdefault(mod, []).append((node, raw))

    miss = missing_modules(py, all_mods.keys())
    for mod in sorted(miss):
        report["missing"][mod] = [{"node": n, "requirement": r} for n, r in all_mods[mod]]

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    print("=" * 62)
    print("ComfyUI 依赖体检")
    print("=" * 62)
    print("ComfyUI : %s" % comfy)
    print("解释器  : %s" % py)
    print("有依赖声明的节点: %d 个" % len(report["nodes"]))
    print()
    if not report["missing"]:
        print("缺失依赖: 无 —— 所有 requirements.txt 里的包都能 import")
        return 0
    print("缺失依赖 %d 个（按包 → 涉及节点）:" % len(report["missing"]))
    for mod, items in sorted(report["missing"].items()):
        nodes = sorted(set(i["node"] for i in items))
        print("  %-24s <- %s" % (mod, ", ".join(nodes[:4]) + (" ..." if len(nodes) > 4 else "")))
    print()
    print("下一步：只装缺的这些，一次装一个节点，装完重启看日志。")
    print("  例: \"%s\" -m pip install -r \"<节点目录>/requirements.txt\"" % py)
    return 0


if __name__ == "__main__":
    sys.exit(main())
