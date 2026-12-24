#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ModelScope 模型下载器（本机 HF 不通时的首选）
==============================================
2026-10-07 实测发现：本机 **`huggingface.co` 与 `hf-mirror.com` 全部不通**，
但 **`modelscope.cn`（魔搭）速度 6 MB/s 且支持 206 断点续传**。

所以另开这个脚本，不动既有的 `dl_model.py`（那个专门解决
hf-mirror 不支持 Range 导致文件损坏的问题，仍保留）。

本机实测连通性（2026-10-07）
----------------------------
| 源 | 状态 | 速度 |
|---|---|---|
| `huggingface.co` | ❌ 不通 | — |
| `hf-mirror.com` | ❌ 不通 | — |
| **`modelscope.cn`** | ✅ **首选** | **6 MB/s，支援 206 续传** |
| `gh-proxy.com` | ✅ | 1.07 MB/s |
| `codeload.github.com` | ✅ | 可用但不支援 Range |
| `api.github.com` | ✅ | ⚠️ 限流 60 次/小时 |

ModelScope 的 Comfy-Org 仓库命名规律：与 HF 的 `org/repo` **同名**，
例如 `Comfy-Org/Krea-2` → `https://modelscope.cn/models/Comfy-Org/Krea-2`

用法
----
    # 列出仓库文件
    python dl_modelscope.py --list Comfy-Org/Krea-2

    # 下载单文件（自动落位到正确的模型目录）
    python dl_modelscope.py Comfy-Org/Krea-2 \
        diffusion_models/krea2_turbo_nvfp4.safetensors
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

# 仓库内前缀 → 本机模型子目录
DEST_RULES = [
    ("diffusion_models/",     "diffusion_models"),
    ("text_encoders/",   "text_encoders"),
    ("unet/",                 "diffusion_models"),   # 老布局
    ("vae/",             "vae"),
    ("loras/",             "loras"),
    ("embeddings/",          "embeddings"),
    ("model_patches/", "model_patches"),
    ("upscale_models/",       "upscale_models"),
    ("SEEDVR2/",             "SEEDVR2"),
    ("frame_interpolation/",  "frame_interpolation"),
    ("style_models/",      "style_models"),
    ("clip_vision/",         "clip_vision"),
    ("controlnet/",           "controlnet"),
    ("checkpoints/",          "checkpoints"),
    ("latent_upscale_models/", "latent_upscale_models"),
]
def _models_root():
    """ComfyUI models 根目录。优先级：环境变量 COMFYUI_MODELS_ROOT > 常见路径。

    下载目标不允许瞎猜：都找不到就返回 None，由调用方报错退出。
    """
    env = os.environ.get("COMFYUI_MODELS_ROOT")
    if env and os.path.isdir(env):
        return env
    for base in (r"D:\ComfyUI\ComfyUI\models", r"C:\ComfyUI\ComfyUI\models",
                 os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "..", "ComfyUI", "models")):
        if os.path.isdir(base):
            return base
    return None


MODELS_ROOT = _models_root()
API = "https://modelscope.cn/api/v1/models/%s/repo"
FILES = "https://modelscope.cn/api/v1/models/%s/repo/files?Revision=master"


def _opener():
    """本机代理会劫持所有 http 请求，必须清空再建 opener。"""
    for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY",
              "all_proxy", "ALL_PROXY"):
        os.environ.pop(k, None)
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    op.addheaders = [("User-Agent", "Mozilla/5.0")]
    return op


def _get_json(url, timeout=30):
    return json.loads(_opener().open(url, timeout=timeout).read().decode())


def dest_for(path):
    """按仓库内路径推断本机目标文件位置。

    ⚠️ **坑（2026-10-07 实测）**：有些仓库（如 `lightx2v/Minimax-h3-Turbo`）
    的 LoRA **直接放在根目录、没有 `loras/` 前缀**，此时必须靠文件名判断，
    否则会误落到 `diffusion_models/`（ComfyUI 加载时找不到 → 报「模型不存在」）。
    """
    if not MODELS_ROOT:
        raise SystemExit(
            "[错误] 找不到 ComfyUI models 目录。请设环境变量 "
            "COMFYUI_MODELS_ROOT 指向你的 models 目录后重试。")
    for pre, sub in DEST_RULES:
        if path.startswith(pre):
            return os.path.join(MODELS_ROOT, sub, os.path.basename(path))
    # 无前缀 → 按文件名特征判断（扩展关键词表）
    name = os.path.basename(path).lower()
    if "vae" in name:
        sub = "vae"
    elif any(k in name for k in ("lora", "turbo", "acc_", "4step", "8step",
                                 "2step", "lightx2v", "dmad", "pdmd", "elm_")):
        sub = "loras"
    elif "clip" in name or "qwen" in name or "t5" in name:
        sub = "text_encoders"
    elif "controlnet" in name:
        sub = "controlnet"
    elif "upscale" in name or "seedvr" in name:
        sub = "upscale_models"
    else:
        sub = "diffusion_models"
    return os.path.join(MODELS_ROOT, sub, os.path.basename(path))


def list_files(repo, prefix="", depth=0):
    """递归列出仓库文件（ModelScope 的files API 支持 Root 参数）。"""
    out = []
    url = FILES % repo + ("&Root=" + prefix if prefix else "")
    try:
        d = _get_json(url)
    except Exception as e:                                          # noqa
        print("  [warn] 列目录失败 %s: %s" % (prefix or "/", str(e)[:60]))
        return out
    for f in d.get("Data", {}).get("Files", []):
        name = f.get("Name") or ""
        path = f.get("Path") or (prefix + name)
        typ = f.get("Type")
        if typ == "tree" or (not (f.get("Size")) and "." not in name):
            if depth < 2:
                out += list_files(repo, path + "/", depth + 1)
        else:
            out.append((path, (f.get("Size") or 0) / 1024 / 1024))
    return out


def download(repo, path, retries=6):
    """下载单文件，支持断点续传。"""
    dest = dest_for(path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    url = (API % repo) + "?Revision=master&FilePath=" + path
    print("源: ModelScope")
    print("仓库: %s" % repo)
    print("文件: %s" % path)
    print("目标: %s" % dest)
    for i in range(retries):
        p = subprocess.run(
            ["curl", "-sSL", "--max-time", "1800", "-C", "-", "-o", dest,
             "-w", "%{speed_download}", url],
            capture_output=True, text=True, errors="ignore")
        try:
            spd = float(p.stdout.strip() or 0)
        except ValueError:
            spd = 0.0
        sz = os.path.getsize(dest) if os.path.exists(dest) else 0
        print("    轮次%d: %.1f MB  (%.1f MB/s)"
              % (i + 1, sz / 1024 / 1024, spd / 1024 / 1024))
        if p.returncode == 0 and sz > 0:
            print("  ✓ 完成 %.1f MB" % (sz / 1024 / 1024))
            return 0
        time.sleep(2)
    print("  ✗ 下载未完成（可重跑本命令，会从断点继续）")
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", help="如 Comfy-Org/Krea-2")
    ap.add_argument("path", nargs="?", help="仓库内文件路径")
    ap.add_argument("--list", dest="listrepo", help="列出仓库文件")
    a = ap.parse_args()

    if a.listrepo:
        print("=== %s（ModelScope）===" % a.listrepo)
        fs = list_files(a.listrepo)
        total = sum(s for _, s in fs)
        for n, sz in sorted(fs):
            print("  %-56s %7.1f MB" % (n, sz))
        print("  共 %d 个文件，合计 %.1f GB" % (len(fs), total / 1024))
        return 0

    if not a.repo or not a.path:
        ap.print_help()
        return 1
    return download(a.repo, a.path)


if __name__ == "__main__":
    sys.exit(main())
