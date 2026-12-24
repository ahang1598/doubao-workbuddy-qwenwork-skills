#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H3 出片后处理工具箱：补帧（帧插值）工作流构建 + 纯 ffmpeg 超分 + 环境预检。

被 SKILL.md §9.8（补帧）与 §9.8（超分）引用，也是 wf_h3.py 显存常量注释里的
preflight 入口。三个公开能力：

  preflight()              环境预检：ffmpeg / 补帧模型 / SEEDVR2 / 显存常量提醒
  interp_workflow(src)     构建「补帧」ComfyUI API Format 工作流并落盘
  upscale_lanczos(src)     纯 ffmpeg lanczos 超分（零 Python 依赖、零模型依赖）
  target_size(w, h)        按源片方向推算目标尺寸——竖屏源永远出竖屏

设计约束（来自 SKILL.md 实测记录）：
  - 补帧模型只认 models/frame_interpolation/ 下的 .pth；IFNet 结构不匹配时
    换 rife47/rife48 等（内置 IFNet.__init__ 硬编码 5 block、通道
    (192,128,96,64,32)，detect_rife_config 找旧版键名 encode.cnn3.weight）
  - 超分目标尺寸必须走 target_size()：曾把 480x832 竖屏拉成 1920x1080 横屏
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.normpath(os.path.join(HERE, ".."))

# ---------------------------------------------------------------- 基础工具


def _ffmpeg():
    """定位 ffmpeg：FFMPEG_PATH > imageio_ffmpeg > PATH。找不到返回 None。"""
    env = os.environ.get("FFMPEG_PATH")
    if env and os.path.exists(env):
        return env
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    return shutil.which("ffmpeg")


def _models_root():
    """ComfyUI models 根目录：COMFYUI_MODELS_ROOT > 常见安装路径。探测不到返回 None。"""
    env = os.environ.get("COMFYUI_MODELS_ROOT")
    if env and os.path.isdir(env):
        return env
    for base in (r"D:\ComfyUI\ComfyUI\models", r"C:\ComfyUI\ComfyUI\models"):
        if os.path.isdir(base):
            return base
    return None


def _probe(src):
    """ffprobe 读源片宽高与方向，返回 (w, h)。失败抛 SystemExit。"""
    ff = _ffmpeg()
    if not ff:
        raise SystemExit("找不到 ffmpeg/ffprobe，请设置 FFMPEG_PATH")
    probe = os.path.join(os.path.dirname(ff), "ffprobe")
    if not os.path.exists(probe):
        probe = "ffprobe"
    cmd = [probe, "-v", "error", "-select_streams", "v:0",
           "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", src]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0 or "x" not in out.stdout:
        raise SystemExit("ffprobe 读取失败：%s\n%s" % (src, out.stderr[:300]))
    w, h = out.stdout.strip().split("x")[:2]
    return int(w), int(h)


# ---------------------------------------------------------------- 公开能力


def target_size(w, h, long_edge=1920, multiple=8):
    """按源片方向推算目标尺寸。

    🔴 方向保护：竖屏源的目标永远是竖屏，横屏源永远是横屏——
    历史上直接写死 1920x1080 曾把 480x832 竖屏拉成横屏（§8.1 同源坑）。
    长边对齐 long_edge，短边按比例取 multiple 的倍数。
    """
    w, h = int(w), int(h)
    if w <= 0 or h <= 0:
        raise ValueError("非法源尺寸: %dx%d" % (w, h))
    if w >= h:  # 横屏：宽为长边
        tw = long_edge
        th = round(h * long_edge / w)
    else:      # 竖屏：高为长边
        th = long_edge
        tw = round(w * long_edge / h)
    tw = max(multiple, (tw // multiple) * multiple)
    th = max(multiple, (th // multiple) * multiple)
    return tw, th


def upscale_lanczos(src, dst=None, long_edge=1920, crf=18, preset="slow"):
    """纯 ffmpeg lanczos 超分：零 Python 依赖、零模型依赖，批量链路首选。

    目标尺寸由 target_size() 按源片方向推算（竖屏不拉横）。
    返回输出文件路径。
    """
    if not os.path.exists(src):
        raise SystemExit("源文件不存在: %s" % src)
    ff = _ffmpeg()
    if not ff:
        raise SystemExit("找不到 ffmpeg，请设置 FFMPEG_PATH 或安装 imageio-ffmpeg")
    w, h = _probe(src)
    tw, th = target_size(w, h, long_edge=long_edge)
    if not dst:
        base, ext = os.path.splitext(src)
        dst = "%s_%dx%d%s" % (base, tw, th, ext or ".mp4")
    cmd = [ff, "-y", "-i", src, "-vf",
           "scale=%d:%d:flags=lanczos" % (tw, th),
           "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
           "-c:a", "copy", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("ffmpeg 超分失败:\n%s" % r.stderr[-500:])
    print("[ok] %s (%dx%d) -> %s (%dx%d) crf=%d"
          % (src, w, h, dst, tw, th, crf))
    return dst


def interp_workflow(src_video, multiplier=2.0, out=None, frame_rate=24):
    """构建「补帧」ComfyUI API Format 工作流并落盘，返回工作流 dict。

    链路：VHS_LoadVideo → FrameInterpolationModelLoader → FrameInterpolate
    → VHS_VideoCombine。补帧模型从 models/frame_interpolation/ 自动挑选
    （多个 .pth 时优先 rife48/rife47，IFNet 结构不匹配会在此提示换模型）。
    """
    if not os.path.exists(src_video):
        raise SystemExit("源视频不存在: %s" % src_video)

    # 挑补帧模型
    models = _models_root()
    interp_dir = os.path.join(models, "frame_interpolation") if models else None
    pths = []
    if interp_dir and os.path.isdir(interp_dir):
        pths = sorted(f for f in os.listdir(interp_dir) if f.endswith(".pth"))
    if not pths:
        raise SystemExit(
            "models/frame_interpolation/ 下没有 .pth 模型。\n"
            "  放入后重试；注意 IFNet 结构不匹配（5 block / 通道 "
            "192,128,96,64,32）时换 rife48/rife47。")
    pick = next((p for p in pths if "rife48" in p), None) \
        or next((p for p in pths if "rife47" in p), None) \
        or pths[0]

    video_name = os.path.basename(src_video)
    wf = {
        "1": {"class_type": "VHS_LoadVideo",
              "inputs": {"video": video_name, "force_rate": 0,
                         "force_size": "Disabled", "frame_load_cap": 0,
                         "skip_first_frames": 0, "select_every_nth": 1}},
        "2": {"class_type": "FrameInterpolationModelLoader",
              "inputs": {"model_name": pick}},
        "3": {"class_type": "FrameInterpolate",
              "inputs": {"interp_model": ["2", 0], "images": ["1", 0],
                         "multiplier": float(multiplier)}},
        "4": {"class_type": "VHS_VideoCombine",
              "inputs": {"images": ["3", 0], "frame_rate": frame_rate,
                         "loop_count": 0, "filename_prefix": "H3_interp",
                         "format": "video/h264-mp4", "save_output": True}},
    }
    if not out:
        out = os.path.join(SKILL_ROOT, "references", "wf_h3_post_interp_api.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(wf, f, ensure_ascii=False, indent=2)
    print("[ok] 补帧工作流 -> %s（模型 %s, multiplier=%g）"
          % (out, pick, multiplier))
    return wf


def preflight():
    """环境预检：返回 [(level, msg)]。level: ok / warn / fail。

    改 wf_h3.py 显存常量前必须先看这份报告——那些值是本机实测，
    换机器必须重测，不能照抄。
    """
    report = []

    # 1. ffmpeg
    ff = _ffmpeg()
    if ff:
        report.append(("ok", "ffmpeg: %s" % ff))
    else:
        report.append(("warn", "ffmpeg 未找到（FFMPEG_PATH/imageio_ffmpeg/PATH 均无），"
                               "upscale_lanczos 不可用；补帧工作流构建不受影响"))

    # 2. 补帧模型
    models = _models_root()
    if models:
        interp_dir = os.path.join(models, "frame_interpolation")
        if os.path.isdir(interp_dir):
            pths = [f for f in os.listdir(interp_dir) if f.endswith(".pth")]
            if pths:
                report.append(("ok", "补帧模型 %d 个: %s"
                               % (len(pths), ", ".join(sorted(pths)[:5]))))
            else:
                report.append(("warn", "models/frame_interpolation/ 为空，"
                                       "interp_workflow 需要先放入 .pth"))
        else:
            report.append(("warn", "models/frame_interpolation/ 目录不存在"))
    else:
        report.append(("warn", "未定位 ComfyUI models 目录（可设 "
                               "COMFYUI_MODELS_ROOT），跳过模型检查"))

    # 3. SEEDVR2 注册（官方模板加载不到就用手动 lanczos 兜底）
    if models:
        sv = os.path.join(models, "SEEDVR2")
        if os.path.isdir(sv) and os.listdir(sv):
            report.append(("warn", "models/SEEDVR2/ 有模型但可能未在 "
                                   "folder_paths.py 注册——官方 SeedVR2 模板"
                                   "会加载失败，批量链路用 upscale_lanczos() 兜底"))
        else:
            report.append(("ok", "SEEDVR2 目录空，无注册问题"))

    # 4. 显存常量提醒
    report.append(("warn", "wf_h3.py 的 _VRAM_TOTAL_MB 等常量是 2026-10 旧机实测值，"
                           "新机勿用（当前 RTX 5090 Laptop 24GB）；显存阈值一律以 "
                           "render_spec.VRAM_SAFE_GB / VRAM_ABORT_GB 实时探测为准"))
    return report


def _cli(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("用法: python wf_h3_post.py <命令> [参数]")
        print("  preflight                          环境预检报告")
        print("  target W H [长边] [倍数]           推算目标尺寸")
        print("  upscale <源片> [输出] [长边]        ffmpeg lanczos 超分")
        print("  interp <源视频> [倍率]             构建补帧工作流")
        return 0
    cmd = argv[0]
    if cmd == "preflight":
        bad = 0
        for level, msg in preflight():
            print("[%-4s] %s" % (level, msg))
            if level == "fail":
                bad += 1
        return 1 if bad else 0
    if cmd == "target":
        w, h = int(argv[1]), int(argv[2])
        long_edge = int(argv[3]) if len(argv) > 3 else 1920
        mult = int(argv[4]) if len(argv) > 4 else 8
        print("target_size(%d, %d) = %dx%d" % ((w, h) + target_size(w, h, long_edge, mult)))
        return 0
    if cmd == "upscale":
        dst = argv[2] if len(argv) > 2 else None
        long_edge = int(argv[3]) if len(argv) > 3 else 1920
        upscale_lanczos(argv[1], dst, long_edge)
        return 0
    if cmd == "interp":
        mult = float(argv[2]) if len(argv) > 2 else 2.0
        interp_workflow(argv[1], mult)
        return 0
    print("未知命令: %s" % cmd)
    return 2


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
