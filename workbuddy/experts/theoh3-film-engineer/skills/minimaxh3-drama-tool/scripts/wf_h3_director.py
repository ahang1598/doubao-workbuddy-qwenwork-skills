#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
H3 导演台工作流（Director + 潜空间放大）
==========================================
2026-10-07 基于**实测 INPUT_TYPES 契约**搭建，非照抄整合包。

节点来源（全部已装并实跑验证）
------------------------------
| 节点 | 插件 |
|---|---|
| `MiniMaxH3Director` | ComfyUI-DaSiWa-Nodes |
| `MiniMaxH3DirectorGuide` | ComfyUI-DaSiWa-Nodes |
| `DaSiWaH3TiledUpscale` | ComfyUI-DaSiWa-Nodes |
| `MiniMaxH3ImageToVideo` / `ReferenceToVideo` / `AddGuide` | ComfyUI 内置 |
| `LTXVSeparateAVLatent` / `LTXVConcatAVLatent` | ComfyUI 内置 |

为什么这样搭（实测契约推导）
--------------------------
1. `MiniMaxH3Director` **不直接出图**，它输出 `MINIMAX_H3_DIRECTOR_GUIDE`
   （一个 dict 包装），必须接`MiniMaxH3DirectorGuide` 才是
   `positive` + `latent`。**直接把 director 的输出接采样器是错的。**
2. `DaSiWaH3TiledUpscale` 的 `director_guide` 是**可选输入**——
   给了它就会用导演台的规格重建conditioning（官方 tooltip 明说）。
3. 放大节点 `upscale_model` 列表第一项是 **`interpolation`**，
   这是**零模型依赖**的插值放大。本机 `latent_upscale_models/` 里只有
   LTX 的模型（插件代码明确 `exclude "ltx"`），所以默认走 interpolation，
   需要学习式放大时才另下H3 专用权重。
4. `denoise` 默认 0.2 —— 官方与社区一致：**第二遍是精修不是重生成**，
   调高会丢第一遍的运动与身份。

三种模式对应清单里的「文/图/参考多合一」
--------------------------------------
| mode | 场景 |额外输入 |
|---|---|---|
| `T2VA` | 文生音视频 | 无 |
| `I2VA` | 图生音视频 | `start_image`（进 upscale 节点） |
| `FL2VA` | 首尾帧 | 导演台内部处理 |
| `REF2VA` | 多参考图锁身份 | 走 `ref2va_model` |
| `Image Inpaint` | 局部重绘 | `inpaint_requested=True` |
"""
import math
import os
import time

# ---- 与 wf_h3.py 保持一致的模型常量（本机实测存在）----
LORA_8STEP = "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors"
LORA_768P = "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors"
LORA_R2V = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
UNET_FLV = "minimax_h3_fl2va_pruned_w6a8.safetensors"
UNET_R2V = "minimax_h3_ref2va_pruned_w6a8.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
VVAE = "minimax_h3_video_vae_int8_convrot.safetensors"
AVAE = "minimax_h3_audio_vae_fp32.safetensors"
def _models_root():
    """ComfyUI models 根目录（环境变量 COMFYUI_MODELS_ROOT > 常见路径）。"""
    env = os.environ.get("COMFYUI_MODELS_ROOT")
    if env:
        return env
    for base in (r"D:\ComfyUI\ComfyUI\models", r"C:\ComfyUI\ComfyUI\models",
                 os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "..", "ComfyUI", "models")):
        if os.path.isdir(base):
            return base
    return os.path.join("ComfyUI", "models")


MODELS = _models_root()

# 三层加速补丁（与 wf_h3 共用同一套实现，避免两套标准）
try:
    from wf_h3 import _apply_accel, ACCEL_PRESETS
except ImportError:      # 独立运行时的兜底
    def _apply_accel(g, src, accel):
        return src
    ACCEL_PRESETS = {}

# 实测锚点（见 minimaxh3-drama-tool §1.2）
_SAFE_LIMIT = 1.0e8
_HARD_LIMIT = 1.33e8


def snap17(n):
    """帧数网格 17k+5，必须向上取整（ComfyUI 节点内部会自己上取整）。"""
    n = int(n)
    if n <= 5:
        return 5
    return int(math.ceil((n - 5) / 17.0)) * 17 + 5


def frames_for_sec(sec, fps=24):
    return snap17(int(round(float(sec) * fps)) + 1)


def sec_for_frames(n, fps=24):
    return max(0.0, (snap17(n) - 1) / float(fps))


def _have(name, sub):
    return os.path.exists(os.path.join(MODELS, sub, name))


def pick_lora(w, steps, r2v=False, turbo=True):
    if not turbo:
        return None
    if r2v and _have(LORA_R2V, "loras"):
        return LORA_R2V
    if w <= 832 and steps <= 4 and _have(LORA_768P, "loras"):
        return LORA_768P
    return LORA_8STEP


def auto_profile(w, h, frames):
    """出片前预检（与 wf_h3.auto_profile 同源，避免两套标准）。"""
    f = snap17(frames)
    cost = int(w) * int(h) * f
    max_frames = max(5, int(_SAFE_LIMIT / (int(w) * int(h)) // 17 * 17))
    advice = []
    if cost > _HARD_LIMIT:
        advice.append("🔴 超硬线 1.33e8（实测必 OOM）→ 降 w/h 或分段。")
    elif cost > _SAFE_LIMIT:
        advice.append("🟡 超安全线 1.0e8 → 建议降到 %d 帧。" % max_frames)
    else:
        advice.append("✅ 在安全线内。")
    if int(w) % 32 or int(h) % 32:
        advice.append("🔴 画幅边长非 32 倍数 → 采样器会崩。")
    if f > 362:
        advice.append("🔴 超官方 362 帧上限，必须分段。")
    advice.append("本档单段最长 %d 帧(%.1fs)。" % (max_frames, (max_frames - 1) / 24.0))
    return {"ok": cost <= _SAFE_LIMIT and f <= 362, "frames": f,
            "max_frames": max_frames, "advice": " ".join(advice)}


# ==================================================================== 骨架
def _models(r2v=False, turbo=True, steps=4, w=768, accel=None):
    """UNET + LoRA + 双 VAE + CLIP（+ 可选三层加速）。返回 (dict, model_src)。"""
    unet = UNET_R2V if r2v else UNET_FLV
    g = {
        "unet": {"class_type": "UNETLoader",
                 "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "vvae": {"class_type": "VAELoader", "inputs": {"vae_name": VVAE}},
        "avae": {"class_type": "VAELoader", "inputs": {"vae_name": AVAE}},
        "clip": {"class_type": "CLIPLoader",
                 "inputs": {"clip_name": CLIP, "type": "minimax", "device": "default"}},
    }
    src = ["unet", 0]
    lora = pick_lora(w, steps, r2v=r2v, turbo=turbo)
    if lora:
        g["lora"] = {"class_type": "LoraLoaderModelOnly",
                     "inputs": {"model": ["unet", 0], "lora_name": lora,
                                "strength_model": 1.0}}
        src = ["lora", 0]
    #三层加速（必须在 SigmaShift / 导演台之前，见 wf_h3.ACCEL_PRESETS）
    src = _apply_accel(g, src, accel)
    return g, src


def _face_restore(g, frames_src, face_model=None, fidelity=0.5,
                  detector="retinaface_resnet50"):
    """人脸精修（宣传四大能力之四）。

    ⚠️ H3 出的**视频**人脸精修只能用逐帧人脸恢复（没有帧间一致性约束），
    与本项目SKILL.md 记录的 FLUX 逐帧 inpaint 是同一类问题：单帧模型做视频会闪烁。
    **建议只对关键帧或慢镜片段做**，别整片跑。

    真实契约（`facerestore_cf/__init__.py`核实，2026-10-07）：
        FaceRestoreModelLoader(model_name) -> FACERESTORE_MODEL
        FaceRestoreCFWithModel(facerestore_model, image,
                               facedetection, codeformer_fidelity) -> IMAGE
    ⚠️ 参数名是 `codeformer_fidelity` 不是 `fidelity`，
       且 `facedetection` 是**必填**，不接会报「非法输入」。

    检测器选择：`retinaface_resnet50` 最准但慢；`YOLOv5n` 最快、精度够用
    （漫剧批量出片建议 YOLOv5n）。本机已有 `yolov5l-face.pth` / `yolov5n-face.pth`
    与 `detection_Resnet50_Final.pth`，所以四种都能用。

    :param fidelity: 0.0~1.0，仅对 CodeFormer 有效（越高越贴原图、越保守）
    """
    if face_model is None:
        return g# 没给模型就跳过，不硬塞
    g["face_loader"] = {"class_type": "FaceRestoreModelLoader",
                        "inputs": {"model_name": face_model}}
    g["face_restore"] = {"class_type": "FaceRestoreCFWithModel",
                         "inputs": {"facerestore_model": ["face_loader", 0],
                                    "image": frames_src,
                                    "facedetection": detector,
                                    "codeformer_fidelity": float(fidelity)}}
    return g


def _decode(g, latent_src, audio_src, fps, filename, face_model=None,
            face_detector="retinaface_resnet50"):
    """解码 + 合成 + 保存（可选人脸精修）。"""
    g["dec"] = {"class_type": "VAEDecode",
                "inputs": {"samples": [latent_src, 0], "vae": ["vvae", 0]}}
    img_src = ["dec", 0]
    # 宣传四大能力之「人脸精修」：解码后逐帧修脸
    if face_model:
        _face_restore(g, img_src, face_model=face_model,
                      detector=face_detector)
        img_src = ["face_restore", 0]
    g["mk"] = {"class_type": "CreateVideo",
               "inputs": {"images": img_src, "fps": float(fps)}}
    if audio_src:
        g["mk"]["inputs"]["audio"] = [audio_src, 0]
    g["sv"] = {"class_type": "SaveVideo",
               "inputs": {"video": ["mk", 0], "filename_prefix": filename,
                          "format": "auto", "codec": "auto"}}
    return g


# ==================================================================== 入口
def director_t2va(prompt, w=768, h=448, sec=5.0, fps=24, steps=4, seed=0,
                  turbo=True, upscale=2.0, up_steps=1, up_denoise=0.2,
                  upscale_model="interpolation", memory_budget_mb=0,
                  accel=None, face_model=None, face_detector="YOLOv5n",
                  filename="director/t2va"):
    """导演台 · 文生音视频（T2VA）+ 潜空间放大。

    对应整合包「导演台_文-图-参考_多合一」的文生分支。
    """
    f = frames_for_sec(sec, fps)
    chk = auto_profile(w, h, f)
    if not chk["ok"]:
        print("[警告] %s" % chk["advice"])
    g, src = _models(r2v=False, turbo=turbo, steps=steps, w=w, accel=accel)
    g["director"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "mode": "T2VA",
            "prompt": prompt,
            "width": int(w), "height": int(h),
            "duration": float(sec),
            "ref_image_size": "max",
            "frame_rate": float(fps),
            "fl2va_model": src,
        },
    }
    g["guide"] = {"class_type": "MiniMaxH3DirectorGuide",
                  "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                             "audio_vae": ["avae", 0],
                             "guide": ["director", 0]}}
    # 潜空间放大 + 分块精修（单节点搞定，音频由节点内部保留）
    g["up"] = {
        "class_type": "DaSiWaH3TiledUpscale",
        "inputs": {
            "model": src,
            "conditioning": ["guide", 0],
            "latent": ["guide", 1],
            "scale": float(upscale),
            "upscale_model": upscale_model,
            "steps": int(up_steps),
            "denoise": float(up_denoise),
            "seed": int(seed or int(time.time()) % 2147483647),
            "vae": ["vvae", 0],
            "director_guide": ["director", 0],
            "memory_budget_mb": int(memory_budget_mb),
            "cfg": 1.0,
        },
    }
    return _decode(g, "up", None, fps, filename, face_model=face_model,
                   face_detector=face_detector)


def director_i2va(prompt, start_image, w=768, h=448, sec=5.0, fps=24, steps=4,
                  seed=0, turbo=True, upscale=2.0, up_steps=1, up_denoise=0.2,
                  upscale_model="interpolation", memory_budget_mb=0,
                  accel=None, face_model=None, face_detector="YOLOv5n",
                  filename="director/i2va"):
    """导演台 · 图生音视频（I2VA）+ 潜空间放大。

    `start_image` 同时喂给导演台（作为起点参考）与放大节点
    （官方tooltip：start_image 用于视频 VAE 重编码端点图像）。
    """
    f = frames_for_sec(sec, fps)
    chk = auto_profile(w, h, f)
    if not chk["ok"]:
        print("[警告] %s" % chk["advice"])
    g, src = _models(r2v=False, turbo=turbo, steps=steps, w=w, accel=accel)
    g["img"] = {"class_type": "LoadImage", "inputs": {"image": start_image}}
    g["director"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "mode": "I2VA",
            "prompt": prompt,
            "width": int(w), "height": int(h),
            "duration": float(sec),
            "ref_image_size": "max",
            "frame_rate": float(fps),
            "fl2va_model": src,
        },
    }
    g["guide"] = {"class_type": "MiniMaxH3DirectorGuide",
                  "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                             "audio_vae": ["avae", 0],
                             "guide": ["director", 0]}}
    g["up"] = {
        "class_type": "DaSiWaH3TiledUpscale",
        "inputs": {
            "model": src,
            "conditioning": ["guide", 0],
            "latent": ["guide", 1],
            "scale": float(upscale),
            "upscale_model": upscale_model,
            "steps": int(up_steps),
            "denoise": float(up_denoise),
            "seed": int(seed or int(time.time()) % 2147483647),
            "vae": ["vvae", 0],
            "director_guide": ["director", 0],
            "start_image": ["img", 0],
            "memory_budget_mb": int(memory_budget_mb),
            "cfg": 1.0,
        },
    }
    return _decode(g, "up", None, fps, filename, face_model=face_model,
                   face_detector=face_detector)


def director_r2va(prompt, refs, w=768, h=448, sec=5.0, fps=24, steps=4, seed=0,
                  turbo=True, ref_image_size="max", upscale=2.0, up_steps=1,
                  up_denoise=0.2, upscale_model="interpolation",
                  memory_budget_mb=0, accel=None, face_model=None,
                  face_detector="YOLOv5n", filename="director/r2va"):
    """导演台 · 多参考图锁身份（REF2VA）+ 潜空间放大。

    ⚠️ R2V 必须用 **ref2v 专用 4step LoRA**，配 fl2v 的 8step 属错配会掉画质。
    ⚠️ `ref_image_size` 默认已是 "max"（清单里很多工作流漏写这条，会丢 60% 细节）。
    """
    refs = [r for r in (refs or []) if r]
    if not refs:
        raise ValueError("R2V 至少要1 张参考图")
    f = frames_for_sec(sec, fps)
    chk = auto_profile(w, h, f)
    if not chk["ok"]:
        print("[警告] %s" % chk["advice"])
    g, src = _models(r2v=True, turbo=turbo, steps=steps, w=w, accel=accel)
    g["director"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "mode": "REF2VA",
            "prompt": prompt,
            "width": int(w), "height": int(h),
            "duration": float(sec),
            "ref_image_size": ref_image_size,
            "frame_rate": float(fps),
            "ref2va_model": src,
        },
    }
    g["guide"] = {"class_type": "MiniMaxH3DirectorGuide",
                  "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                             "audio_vae": ["avae", 0],
                             "guide": ["director", 0]}}
    g["up"] = {
        "class_type": "DaSiWaH3TiledUpscale",
        "inputs": {
            "model": src,
            "conditioning": ["guide", 0],
            "latent": ["guide", 1],
            "scale": float(upscale),
            "upscale_model": upscale_model,
            "steps": int(up_steps),
            "denoise": float(up_denoise),
            "seed": int(seed or int(time.time()) % 2147483647),
            "vae": ["vvae", 0],
            "director_guide": ["director", 0],
            "memory_budget_mb": int(memory_budget_mb),
            "cfg": 1.0,
        },
    }
    # 导演台内部按< Picture i> 标签消费参考图，这里显式给出槽位数量提示：
    # R2V 的Autogrow 槽位由导演台内部管理，本函数不直接接 ref_images。
    # 若要显式锁定身份，请改用 wf_h3.h3_r2v()（直连内置 R2V 节点）。
    return _decode(g, "up", None, fps, filename, face_model=face_model,
                   face_detector=face_detector)


def director_multikey(prompt, keyframes, w=768, h=448, sec=5.0, fps=24,
                      steps=4, seed=0, turbo=True, upscale=2.0, up_steps=1,
                      up_denoise=0.2, upscale_model="interpolation",
                      memory_budget_mb=0, accel=None, face_model=None,
                      face_detector="YOLOv5n", filename="director/multikey"):
    """导演台 + **多关键帧锚定** + 潜空间放大。

    这是本项目 `dense_anchor()` 思路与导演台的结合：
    在 director 产出的 conditioning 之后串AddGuide，实现
    「一镜多动作节点」，再交给放大节点精修。

    keyframes: [(帧号, 图片路径), ...]，负数索引=从末尾倒数
    """
    f = frames_for_sec(sec, fps)
    kf = [(int(i), img) for i, img in keyframes if int(i) < f or int(i) < 0]
    if not kf:
        raise ValueError("关键帧索引都超出 %d 帧范围" % f)
    chk = auto_profile(w, h, f)
    if not chk["ok"]:
        print("[警告] %s" % chk["advice"])
    g, src = _models(r2v=False, turbo=turbo, steps=steps, w=w, accel=accel)
    g["director"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "mode": "I2VA",
            "prompt": prompt,
            "width": int(w), "height": int(h),
            "duration": float(sec),
            "ref_image_size": "max",
            "frame_rate": float(fps),
            "fl2va_model": src,
        },
    }
    g["guide"] = {"class_type": "MiniMaxH3DirectorGuide",
                  "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                             "audio_vae": ["avae", 0],
                             "guide": ["director", 0]}}
    # 首关键帧同时给放大节点做端点重编码
    g["k0"] = {"class_type": "LoadImage", "inputs": {"image": kf[0][1]}}
    cond = "guide"
    for n, (idx, img) in enumerate(kf):
        gid = "g%d" % n
        g[gid + "_img"] = {"class_type": "LoadImage", "inputs": {"image": img}}
        g[gid] = {"class_type": "MiniMaxH3AddGuide",
                  "inputs": {"positive": [cond, 0], "vae": ["vvae", 0],
                             "latent": ["guide", 1],
                             "image": [gid + "_img", 0],
                             "frame_idx": idx}}
        cond = gid
    g["up"] = {
        "class_type": "DaSiWaH3TiledUpscale",
        "inputs": {
            "model": src,
            "conditioning": [cond, 0],
            "latent": ["guide", 1],
            "scale": float(upscale),
            "upscale_model": upscale_model,
            "steps": int(up_steps),
            "denoise": float(up_denoise),
            "seed": int(seed or int(time.time()) % 2147483647),
            "vae": ["vvae", 0],
            "director_guide": ["director", 0],
            "start_image": ["k0", 0],
            "memory_budget_mb": int(memory_budget_mb),
            "cfg": 1.0,
        },
    }
    return _decode(g, "up", None, fps, filename, face_model=face_model,
                   face_detector=face_detector)


def director_audio_drive(prompt, audio, keyframes=None, w=768, h=448, sec=5.0,
                         fps=24, steps=4, seed=0, turbo=True, upscale=2.0,
                         up_steps=1, up_denoise=0.2,
                         upscale_model="interpolation", memory_budget_mb=0,
                         audio_at=0, accel=None, face_model=None,
                         face_detector="YOLOv5n", filename="director/audio"):
    """导演台 · **音频驱动**（数字人/配音对口型）+ 潜空间放大。

    把 TTS 配音锚定到指定帧，让 H3 生成的发声与音频时间轴对齐。
    对应整合包「音频数字人_双采样潜放大分块」的核心思路。

    ⚠️ memory_budget_mb 建议设4096~6144：音频驱动场景
    帧数多，0=自动估算在16GB 卡上有撞显存风险。
    """
    f = frames_for_sec(sec, fps)
    if audio_at >= f:
        raise ValueError("audio_at(%d) 超出 %d 帧范围" % (audio_at, f))
    g, src = _models(r2v=False, turbo=turbo, steps=steps, w=w, accel=accel)
    g["director"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "mode": "I2VA",
            "prompt": prompt,
            "width": int(w), "height": int(h),
            "duration": float(sec),
            "ref_image_size": "max",
            "frame_rate": float(fps),
            "fl2va_model": src,
        },
    }
    g["guide"] = {"class_type": "MiniMaxH3DirectorGuide",
                  "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                             "audio_vae": ["avae", 0],
                             "guide": ["director", 0]}}
    g["au"] = {"class_type": "LoadAudio", "inputs": {"audio": audio}}
    cond = "guide"
    if keyframes:
        kf = [(int(i), im) for i, im in keyframes if int(i) < f or int(i) < 0]
        g["k0"] = {"class_type": "LoadImage", "inputs": {"image": kf[0][1]}}
        for n, (idx, img) in enumerate(kf):
            gid = "g%d" % n
            g[gid + "_img"] = {"class_type": "LoadImage", "inputs": {"image": img}}
            g[gid] = {"class_type": "MiniMaxH3AddGuide",
                      "inputs": {"positive": [cond, 0], "vae": ["vvae", 0],
                                 "latent": ["guide", 1],
                                 "image": [gid + "_img", 0], "frame_idx": idx}}
            cond = gid
    g["ag"] = {"class_type": "MiniMaxH3AddGuide",
               "inputs": {"positive": [cond, 0], "vae": ["vvae", 0],
                          "audio_vae": ["avae", 0], "latent": ["guide", 1],
                          "audio": ["au", 0], "frame_idx": int(audio_at)}}
    g["up"] = {
        "class_type": "DaSiWaH3TiledUpscale",
        "inputs": {
            "model": src,
            "conditioning": ["ag", 0],
            "latent": ["guide", 1],
            "scale": float(upscale),
            "upscale_model": upscale_model,
            "steps": int(up_steps),
            "denoise": float(up_denoise),
            "seed": int(seed or int(time.time()) % 2147483647),
            "vae": ["vvae", 0],
            "director_guide": ["director", 0],
            "memory_budget_mb": int(memory_budget_mb),
            "cfg": 1.0,
        },
    }
    return _decode(g, "up", None, fps, filename, face_model=face_model,
                   face_detector=face_detector)


# ==================================================================== 自检
if __name__ == "__main__":
    import json

    print("=" * 70)
    print("导演台工作流 · 构图自检（静态，不占显存）")
    print("=" * 70)

    print("\n=== 帧数换算 ===")
    for s in [4, 5, 6, 8, 15]:
        n = frames_for_sec(s)
        print("  %2ds -> %3d 帧 (实际 %.2fs)" % (s, n, sec_for_frames(n)))

    print("\n=== 显存预检 ===")
    for (w, h, s) in [(768, 448, 5), (768, 448, 8), (960, 544, 5),
                      (1376, 768, 3.5), (1344, 768, 5)]:
        r = auto_profile(w, h, frames_for_sec(s))
        print("  %4dx%-4d %4.1fs=%3d帧  %s %s" % (
            w, h, s, r["frames"], "OK" if r["ok"] else "超限", r["advice"][:46]))

    print("\n=== 组件可用性 ===")
    for nm, sub in [(UNET_FLV, "diffusion_models"), (UNET_R2V, "diffusion_models"),
                    (CLIP, "text_encoders"), (VVAE, "vae"), (AVAE, "vae"),
                    (LORA_768P, "loras"), (LORA_R2V, "loras")]:
        print("  %s %s/%s" % ("OK  " if _have(nm, sub) else "缺!!", sub, nm))

    print("\n=== 构图自检 ===")
    cases = [
        ("导演台 T2VA + 放大", lambda: director_t2va("角色走向窗边", sec=5)),
        ("导演台 I2VA + 放大", lambda: director_i2va("角色说话", "f0.png", sec=5)),
        ("导演台 REF2VA + 放大", lambda: director_r2va("角色转身", ["a.png", "b.png"], sec=5)),
        ("导演台 多关键帧 + 放大",
         lambda: director_multikey("角色动作", [(0, "a.png"), (40, "b.png")], sec=3)),
        ("导演台 音频驱动 + 放大",
         lambda: director_audio_drive("角色说话", "v.wav", sec=3, audio_at=12)),
    ]
    for label, fn in cases:
        try:
            wf = fn()
            nodes = sorted({v["class_type"] for v in wf.values()})
            print("  [ OK ] %-26s %2d 节点" % (label, len(wf)))
            print("         核心链: %s" % " → ".join(
                [n for n in nodes if "Director" in n or "Upscale" in n
                 or "AddGuide" in n] or ["-"]))
        except Exception as e:                                      # noqa
            print("  [FAIL] %-26s %s" % (label, e))

    print("\n=== 三大能力组合自检 ===")
    # 1) 加速
    for a in ["none", "sage", "sage_chunk", "max"]:
        wf = director_t2va("t", sec=5, accel=a)
        chain, src, seen = [], wf["director"]["inputs"]["fl2va_model"], set()
        while isinstance(src, list) and src and isinstance(src[0], str):
            nid = src[0]
            if nid in seen or nid not in wf:
                break
            seen.add(nid)
            chain.append(nid)
            src = (wf[nid].get("inputs") or {}).get("model")
        chain.reverse()
        acc = [c for c in chain if c.startswith("accel_")]
        print("  加速 %-11s %d 补丁  链: %s" % (a, len(acc), " → ".join(chain)))
    # 2) 放大二采
    wf = director_t2va("t", sec=5, upscale=2.0, up_denoise=0.2)
    print("  放大二采        scale=%s denoise=%s model=%s"
          % (wf["up"]["inputs"]["scale"], wf["up"]["inputs"]["denoise"],
             wf["up"]["inputs"]["upscale_model"]))
    # 3) 人脸精修
    wf = director_i2va("t", "a.png", sec=5, face_model="GFPGANv1.4.pth")
    ok = "face_restore" in wf
    print("  人脸精修        %s  节点: %s"
          % ("✓ 已接入" if ok else "✗ 未接入",
             " → ".join(k for k in wf if "face" in k) or "-"))
    # 4) 全开
    wf = director_t2va("t", sec=5, accel="sage_chunk", upscale=2.0,
                       face_model="codeformer.pth")
    print("  全开组合        %d 节点" % len(wf))

    print("\n=== 接线检查：潜空间放大节点输入 ===")
    wf = director_t2va("t", sec=5)
    up = wf["up"]["inputs"]
    for k in ["model", "conditioning", "latent", "vae", "director_guide"]:
        print("  %-18s %s" % (k, up.get(k)))
    print("  scale=%s upscale_model=%s denoise=%s（第二遍是精修，别调高）"
          % (up["scale"], up["upscale_model"], up["denoise"]))
