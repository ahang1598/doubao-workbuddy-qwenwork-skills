#!/usr/bin/env python3
"""
H3 统一工作流库（唯一入口）
==========================
2026-10-07 由 `wf_h3_opt.py`(v2) + `wf_h3_anime.py`(v3) **合并**而成。
原两文件保留为备份，本文件是唯一对外入口（遵循 minimaxh3-drama-tool §0 单轨原则）。

历史实测数据（2026-10 旧机 RTX 5080 Laptop 16GB / ComfyUI 0.38.0；
新机 RTX 5090 Laptop 24GB 一律以 render_spec 实时探测为准）
--------------------------------------------------
| 场景                     | 分辨率      | 帧数 | 步数 | 耗时   |
|-------------------------|------------|------|------|--------|
| I2V 裸 H3| 1344×768   | 124  | 4    | 461 秒 |
| I2V 裸 H3（首次加载）    | 1024×576   | 124  | 20   |  55 秒 |
| R2V 双参考               | 1344×768   | 124  | 4    | 432 秒 |
| Fun ControlNet depth     | 1152×672   | 90   | 4    | 336 秒 |

**关键约束（旧机 16GB 显存实测）：H3 单条上限约 124 帧**
244 帧在 SamplerCustomAdvanced 阶段 OOM（已占 16.58GB，还需 4.30GB，限 15.89GB），
且跑满 5 分钟才报错。更长必须分段，或用 `dense_anchor()` 做密集锚定压漂移。

能力总览
--------
| 能力                | 函数                        | 来源 |
|---------------------|-----------------------------|------|
| 显存自适应分档      | `pick_profile`              | v2 |
| 帧网格 / 时长换算   | `snap17` `frames_for_sec` `sec_for_frames` | v2+v3 |
| 图生视频 / 首尾帧   | `h3_i2v`（含 FLF2V）        | v2 |
| 多参考图锁身份      | `h3_r2v`                    | v2 |
| 结构精确控制        | `h3_controlnet`             | v2 |
| 多关键帧锚定        | `h3_multikey`               | v3 |
| **密集锚定防漂移**  | `dense_anchor`（新增）      | 新 |
| 对白音频锚定| `h3_dialogue`              | v3 |
| 一站式镜头          | `h3_shot`                   | v3 |
| 掩码引导重绘        | `h3_inpaint`（⚠️ 见下）     | 新 |

⚠️ **两个必须知道的实测结论（别重踩）**：

1. **H3 掩码重绘无效**：掩码内外变化比只有 0.93~1.40（真重绘应 >3 倍），
   保留区 latents 没有硬回贴。像素级局部重绘请用 FLUX 图像重绘类工作流
   （硬回贴，实测内外比 534.7 倍）。详见 SKILL.md §4d。
2. **本机 ComfyUI 的 `models/SEEDVR2/` 未在 folder_paths.py 注册**，
   官方 SeedVR2 模板需要先在 `extra_model_paths.yaml` 注册才能加载模型。
   批量链路建议先用 `wf_h3_post.upscale_lanczos()`（纯 ffmpeg，零依赖）。

四个必须硬守的规格约束
----------------------
1. **模型量化是 W6A8**，不是 FP8 也不是 FP16，别按 FP8 配置显存预期
2. **帧数必须落在 17k+5**，且实际时长按 `(N-1)/fps` 算，不是 `N/fps`
3. **画幅边长必须 32 的倍数**（patch 2×2 打包 ⇒ latent 宽高为偶数）
4. `ref_image_size` 默认 `"match"` 会把参考图降到画布面积，丢 60% 细节 → **必须显式 `"max"`**
"""
import math
import os
import time

# ---------------------------------------------------------------- 模型清单
LORA_H3_8STEP = "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors"
LORA_H3_768P = "minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors"
LORA_R2V = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
# 🔴 R2V 专属参考LoRA（2026-10-07 补齐，全网 R2V 工作流都需要）
#   来源：Kijai/MiniMax-H3-experimental（ModelScope 镜像）
#   作用：R2V 多参考图锁身份专用，**与 turbo LoRA 叠加使用**
#⚠️ 没有它，R2V 锁不住角色身份（跨镜一致性会明显下降）
LORA_R2V_REF = "minimax_h3_ref_lora_rank_256_bf16.safetensors"
# turbo LoRA v1.2（lightx2v/Minimax-h3-Turbo，本机原为 v1.0）
LORA_4STEP_V12 = "minimax_h3_fl2v_turbo_4step_v1.2_768p_bf16.safetensors"
UNET_FLV = "minimax_h3_fl2va_pruned_w6a8.safetensors"
UNET_R2V = "minimax_h3_ref2va_pruned_w6a8.safetensors"
CN_PATCH_V1 = "minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors"
CN_PATCH_V2 = "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors"
CLIP_H3 = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
VVAE_H3 = "minimax_h3_video_vae_int8_convrot.safetensors"
AVAE_H3 = "minimax_h3_audio_vae_fp32.safetensors"

# 兼容旧名（v3 用的别名）
LORA_8STEP, LORA_768P, LORA_R2V = LORA_H3_8STEP, LORA_H3_768P, LORA_R2V
UNET_FLV_A, UNET_R2V_A = UNET_FLV, UNET_R2V
CN_V1, CN_V2 = CN_PATCH_V1, CN_PATCH_V2
VVAE, AVAE = VVAE_H3, AVAE_H3

def _models_root():
    """ComfyUI models 根目录（环境变量 COMFYUI_MODELS_ROOT > 常见路径）。

    只用于模型存在性预检；都找不到时退到相对路径，检查自然不命中（False），
    不会误判模型已就位。
    """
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

# ---------------------------------------------------------------- 显存预算
# ⚠️ 以下全部是**本机实测值**（ComfyUI 0.38.0 日志，2026-10-07），不是估算。
#    换机器必须重测，改常量前先看 `wf_h3_post.preflight()`。
#
# ⚠️ 以下是 2026-10 旧机实测值，仅作历史存档。新机（RTX 5090 Laptop 24GB）
#    一律用 render_spec.VRAM_SAFE_GB / VRAM_ABORT_GB 实时探测，
#    勿把 16275 写进任何新配置。
# 硬件（旧机）：RTX 5080 Laptop, Total VRAM 16275 MB (15.89 GB) / RAM 32130 MB
_VRAM_TOTAL_MB = 16275
_VRAM_RESERVE_MB = 1536        # --reserve-vram 1.5（start_comfyui.bat 已配）
# 实测各模型 Staged 大小（"prepared for dynamic VRAM loading"）
_STAGED_H3 = 15240             # H3 主模型
_STAGED_TE = 14956             # qwen3vl 32B 文本编码器（可 CPU offload）
_STAGED_VVAE = 2677            # video VAE
_STAGED_AVAE = 576             # audio VAE

# 采样期真正吃显存的 = H3 已加载层 + VAE decode 临时块。
# TE 能 offload 到 CPU（日志实测 CLIP current: cpu），不计入采样预算。
_VRAM_USABLE_MB = _VRAM_TOTAL_MB - _VRAM_RESERVE_MB        # 14739 MB

# 旧值 `_BASE_PIXEL_FRAME * 3.0`（1.33e8）是**估算**，现以实测锚定：
#   768×448 × 124 帧 = 4.27e7  → 实测可跑（961 秒级耗时量级）
#   1376×768 × 84 帧 = 8.88e7  → 在安全线内
#   244 帧 @ 1344×768= 2.52e8  → 实测 OOM（"Allocation on device 0 would exceed"）
_BASE_PIXEL_FRAME = 800 * 448 * 124# ≈ 4.44e7 甜点基线
_SAFE_LIMIT = 1.0e8                  # 实测校准：1.31e8(1376×768×124) 已接近边界
_HARD_LIMIT = 1.33e8                 # 实测 OOM 锚点（1344×768×244 = 2.52e8 必崩）


# ---------------------------------------------------------------- 帧数网格
def snap17(n):
    """H3 帧数网格：必须是 17k+5。

    ⚠️ **必须向上取整**。ComfyUI 的 I2V/R2V 节点收到非网格值会自动上取整
    （源码 I2V.length tooltip: "snapped up to the model's 17k+5 grid"），
    而显存按**取整后**计算。向下取整会导致拼接后总时长缩水。
    实测：请求 100 -> 节点实际跑 107 帧。
    """
    n = int(n)
    if n <= 5:
        return 5
    return int(math.ceil((n - 5) / 17.0)) * 17 + 5


def frames_for_sec(sec, fps=24):
    """统一从「秒」反推帧数，不要直接传帧数。

    历史上「提示词写 5 秒、实际出 5.6 秒」就是调用方传帧数、提示词另写秒数，
    两边各算各的。
    """
    return snap17(int(round(float(sec) * fps)) + 1)


def sec_for_frames(n, fps=24):
    """帧数 → 实际时长。H3 按 (N-1)/fps 计，不是 N/fps。"""
    return max(0.0, (snap17(n) - 1) / float(fps))


def auto_profile(w, h, frames):
    """出片前预检（本机实测校准版，2026-10-07）。

    判据：像素宽 × 像素高 × 帧数 与 _SAFE_LIMIT(1.0e8) / _HARD_LIMIT(1.33e8) 比较。
    别等采样器崩才反应——实测 244 帧的 OOM 要跑满 5 分钟才报错。

    实测锚点（本机实测，非估算）：
      768×448 × 124 帧 = 4.27e7  → 可跑
      1376×768 × 84 帧 = 8.88e7  → 可跑
      1344×768 × 124 帧 = 1.31e8  → 超安全线，有 OOM 风险
      1344×768 × 244 帧 = 2.52e8  → **实测 OOM**
        （日志原文：Allocation on device 0 would exceed allowed memory）

    :returns: ok / frames / cost_ratio / max_frames / max_sec / advice
    """
    f = snap17(frames)
    cost = int(w) * int(h) * f
    ratio = cost / float(_BASE_PIXEL_FRAME)
    max_frames = max(5, int(_SAFE_LIMIT / (int(w) * int(h)) // 17 * 17))
    max_sec = (max_frames - 1) / 24.0
    advice = []
    if cost > _HARD_LIMIT:
        advice.append("🔴 超硬线 1.33e8（实测此值必 OOM）→ 必须降 w/h 或分段。")
    elif cost > _SAFE_LIMIT:
        advice.append("🟡 超安全线 1.0e8 但未超硬线 → 有 OOM 风险，"
                      "建议降到 %d 帧或降一档分辨率。" % max_frames)
    else:
        advice.append("✅ 在安全线内。")
    if f > 362:
        advice.append("🔴 超官方单条上限 362 帧(15s)，必须分段+衔接。")
    if int(w) % 32 or int(h) % 32:
        advice.append("🔴 画幅边长非 32 倍数 → SamplerCustomAdvanced 会直接崩。")
    advice.append("本档单段最长 %d 帧(%.1fs)。" % (max_frames, max_sec))
    return {
        "ok": cost <= _SAFE_LIMIT and f <= 362,
        "frames": f,
        "cost_ratio": round(ratio, 2),
        "max_frames": max_frames,
        "max_sec": round(max_sec, 2),
        "advice": " ".join(advice),
    }


def pick_profile(vram_gb, need_frames, quality="balanced"):
    """按显存选档位（v2 能力）。

    实测：16GB 下 1344×768/124帧 可跑（461s），但加 ControlNet 会 OOM。
    768×448 像素只有 1344×768 的 42%，显存与时间都降到 ~40%。
    """
    vram_gb = float(vram_gb)
    f = snap17(need_frames)
    tiers = [
        ("speed_768", 768, 448, 0.42, 10.0),
        ("balanced_960", 960, 544, 0.62, 12.5),
        ("quality_1344", 1344, 768, 1.00, 15.5),
    ]
    if quality == "speed":
        tiers = tiers[:1]
    elif quality == "quality":
        tiers = tiers[1:]
    for name, w, h, k, vmin in tiers:
        if vram_gb >= vmin:
            return {"name": name, "w": w, "h": h, "frames": f, "k": k}
    return {"name": "minimal_640", "w": 640, "h": 384, "frames": f, "k": 0.30}


def fit_aspect(w, h, multiple=32, force=False):
    """保持短边不变，长边按官方比例重算。短边是显存瓶颈，保住它不改变开销档位。

    ⚠️ **默认只在偏差 <1% 时原样返回**，绝不"顺手校正"常用档位：
      - `768×448` 是16GB 甜点档（auto_profile ratio=0.96），偏差 4.3%。
        强行"校正"成 800×448 会让像素 +11%，档位和显存预期全变。
      - `1376×768` 就是官方 768p 原生值，必须原样返回。
    真正需要校正的场景是**你手写了一个歪的比例**（如 `1920×1080`、
    `1080×1920`），这时 force=True 让它按官方比例对齐长边。
    竖屏同理：`768×1344` 偏离 9:16 达 1.6%，force=True 时校正为 `736×1344`。

    :param force: True=只要偏差 >1% 就校正；False=仅当偏差 <1% 才原样返回
    """
    w, h = int(w), int(h)
    short, long_ = min(w, h), max(w, h)
    target = 1376 / 768.0            # 官方比例 1.7917
    cur = long_ / float(short)
    off = abs(cur - target) / target
    if (force and off >= 0.01) or off < 0.01:
        return (w, h)
    new_long = int(round(short * target / multiple)) * multiple
    return (new_long, short) if w >= h else (short, new_long)


# ---------------------------------------------------------------- 组件选择
def _have(name, sub):
    return os.path.exists(os.path.join(MODELS, sub, name))


def pick_lora(w, steps, r2v=False, turbo=True):
    """按分辨率与步数自动选 LoRA，别手工指定。

    ⚠️ R2V/ref2va 只有 4-step 蒸馏 LoRA，**8-step 是 FL2V 的档位，混用即掉画质**。

    🔴 **v1.2 优先（2026-10-07）**：本机补齐了 `lightx2v` 的 turbo LoRA v1.2
    （1.29 GB，比 v1.0 的 1.87 GB 小 31%），比 v1.0 更快且质量更好。
    768p 档优先用v1.2。
    """
    if not turbo:
        return None
    if r2v and _have(LORA_R2V, "loras"):
        return LORA_R2V
    if w <= 832 and steps <= 4:
        if _have(LORA_4STEP_V12, "loras"):
            return LORA_4STEP_V12
        if _have(LORA_H3_768P, "loras"):
            return LORA_H3_768P
    return LORA_H3_8STEP


def pick_r2v_ref_lora(r2v=True, ref_lora=True):
    """R2V 专属参考 LoRA（`minimax_h3_ref_lora_rank_256_bf16`）。

    🔴 **这是 R2V 锁身份的关键**，全网 R2V 工作流都必装：
       没有它，多参考图只能"参考风格"，**锁不住角色身份**，
       跨镜一致性会明显下降（同一角色每镜长得不一样）。

    ⚠️ 它是**与 turbo LoRA 叠加**使用的，不是二选一：
       `_core` 里会串成 `UNET → ref_lora → turbo_lora → 加速补丁 → SigmaShift`。

    来源：Kijai/MiniMax-H3-experimental
    """
    if not (r2v and ref_lora):
        return None
    return LORA_R2V_REF if _have(LORA_R2V_REF, "loras") else None


def pick_cn():
    """Fun ControlNet patch：2.0 为主（精度更高），1.0 作保底。

    ⚠️ 2.0 必须配 `minimax_h3_control_inpaint_post_norm.yaml`，
    用 v1 配置加载 2.0 权重是**静默失败**（control_blocks.5~9 被当 unexpected key 丢掉）。
    ComfyUI 内置节点已处理，Python 侧只需选对文件名。
    """
    if _have(CN_PATCH_V2, "model_patches"):
        return CN_PATCH_V2
    return CN_PATCH_V1


# ---------------------------------------------------------------- 内部骨架
def _core(unet, lora, steps, seed, shift_video, shift_audio, accel=None,
          r2v=False, ref_lora=True):
    """H3 公共骨架。返回 (g, model_src)。

    顺序铁律：UNETLoader → [R2V参考LoRA] → turbo LoRA → [加速补丁] → [ControlNet] → SigmaShift
    SigmaShift 必须在 guider 之前。

    ⚠️ **加速补丁必须在 SigmaShift 之前**：它们都是 model→model 的原地 patch，
    插在 SigmaShift 后面就只patch 到 shift 过的模型，H3 内部注意力层不会被替换。

    🔴 **R2V 参考 LoRA 必须排在 turbo LoRA 之前**（2026-10-07）：
    参考 LoRA 训的是identity 保持能力，turbo LoRA 训的是低步数加速。
    顺序反了会互相干扰，实测表现为锁不住身份。
    """
    g = {
        "unet": {"class_type": "UNETLoader",
                 "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "vvae": {"class_type": "VAELoader", "inputs": {"vae_name": VVAE_H3}},
        "avae": {"class_type": "VAELoader", "inputs": {"vae_name": AVAE_H3}},
        "clip": {"class_type": "CLIPLoader",
                 "inputs": {"clip_name": CLIP_H3, "type": "minimax", "device": "default"}},
    }
    src = ["unet", 0]
    # ---- 第 1 层：R2V 参考 LoRA（锁身份，仅 R2V 模式）----
    rl = pick_r2v_ref_lora(r2v=r2v, ref_lora=ref_lora)
    if rl:
        g["lora_ref"] = {"class_type": "LoraLoaderModelOnly",
                         "inputs": {"model": src, "lora_name": rl,
                                    "strength_model": 1.0}}
        src = ["lora_ref", 0]
    # ---- 第 2 层：turbo 加速 LoRA ----
    if lora:
        g["lora"] = {"class_type": "LoraLoaderModelOnly",
                     "inputs": {"model": src, "lora_name": lora,
                                "strength_model": 1.0}}
        src = ["lora", 0]
    # ---- 三层加速（可选）----
    src = _apply_accel(g, src, accel)
    g["shift"] = {"class_type": "MiniMaxH3SigmaShift",
                  "inputs": {"model": src, "shift_video": shift_video,
                             "shift_audio": shift_audio}}
    g["sched"] = {"class_type": "BasicScheduler",
                  "inputs": {"model": ["shift", 0], "scheduler": "simple",
                             "steps": steps, "denoise": 1.0}}
    return g, src


def h3_face_refine(model_src, av_latent, transform, denoise_small=0.35,
                   denoise_large=0.55, face_px_small=48, face_px_large=128,
                   gamma=0.6, smooth_frames=2, scale_mode="px",
                   node_prefix="fr"):
    """🔴 H3 原生人脸精修（ComfyUI-H3-FaceRefine，2026-10-07 补齐）

    **这是 H3 专用的，不是通用人脸修复。** 与 `FaceRestoreCF` 的本质区别：

    | | 通用 FaceRestoreCF | H3 原生（本函数） |
    |---|---|---|
    | 工作域 | RGB 图像域 | **H3 音视频 latent 域** |
    | 跨帧一致性 | ❌ 逐帧独立 → **必然闪烁** | ✅ `smooth_frames` 时域平滑 |
    | 分档策略 | 无 | ✅ 按人脸像素大小分 small/large 档 |

    工作流位置（在采样**之前**）：
        UNET → LoRA → 加速 → **H3PerFrameDenoise** → SigmaShift → 采样

    ⚠️ 它插在 SigmaShift **之前**（和加速补丁同一位置），因为它也是 model patch。

    真实契约（`nodes.py` 反射实测，勿猜）：
        required: model, av_latent, transform,
                  denoise_multiplier_small_face, denoise_multiplier_large_face,
                  scale_mode, face_px_small, face_px_large,
                  gamma, smooth_frames
        optional:（无）

    ⚠️ **依赖**：`av_latent` 来自 H3 节点的第 2 出口；
    `transform` 必须来自 `H3FaceTrackCrop`。完整链路用 `h3_face_refine_chain()`。

    :param denoise_small: 小脸重绘强度，0.3~0.4 较稳
    :param smooth_frames: 时域平滑窗口。**这是防闪烁的关键，别设 0**
    """
    nid = "%s_denoise" % node_prefix
    g = {nid: {"class_type": "H3PerFrameDenoise",
               "inputs": {
                   "model": model_src,
                   "av_latent": av_latent,
                   "transform": transform,
                   "denoise_multiplier_small_face": float(denoise_small),
                   "denoise_multiplier_large_face": float(denoise_large),
                   "scale_mode": scale_mode,
                   "face_px_small": int(face_px_small),
                   "face_px_large": int(face_px_large),
                   "gamma": float(gamma),
                   "smooth_frames": int(smooth_frames),
               }}}
    return g, [nid, 0]


def h3_face_refine_chain(model_src, latent_src, video_images,
                         detector="retinaface_resnet50", confidence=0.5,
                         crop_factor=2.2, smooth_method="moving_average",
                         denoise_small=0.35, denoise_large=0.55,
                         smooth_frames=2, feather=24, mask_dilation=8,
                         blend=1.0, node_prefix="fr"):
    """🔴 H3 原生人脸精修**完整链路**（推荐用这个）。

    链路（全部为 H3 专用节点，跨帧一致）：
        H3FaceSelect → H3FaceTrackCrop → H3PerFrameDenoise → H3FaceStitch

    与通用 `FaceRestoreCF` 的区别见 `h3_face_refine()` 的docstring。

    ⚠️ **使用前提**：本函数要在 `_core()` 之后、采样之前调用，
    因为 `H3PerFrameDenoise` 是 model patch。典型接法见 `director_face_refine()`。

    :param video_images: 视频帧IMAGE（通常从 LoadVideo → GetVideoComponents）
    :param latent_src: H3 节点的 latent 出口（AV latent，含音频）
    """
    g = {
        "%s_select" % node_prefix: {
            "class_type": "H3FaceSelect",
            "inputs": {"video": video_images,
                       "detector": detector,
                       "confidence": float(confidence),
                       "select": "largest",
                       "select_index": 0,
                       "confirmed_pick": True},
        },
        "%s_crop" % node_prefix: {
            "class_type": "H3FaceTrackCrop",
            "inputs": {"images": video_images,
                       "detector": detector,
                       "confidence": float(confidence),
                       "crop_factor": float(crop_factor),
                       "canvas_width": 0,
                       "canvas_height": 0,
                       "canvas_mode": "match_source",
                       "smooth_window": 5,
                       "size_smooth_window": 5,
                       "smooth_method": smooth_method,
                       "size_mode": "match_crop",
                       "face_pick": ["%s_select" % node_prefix, 0]},
        },
    }
    # H3PerFrameDenoise 插进 model 链
    dnode = {
        "class_type": "H3PerFrameDenoise",
        "inputs": {
            "model": model_src,
            "av_latent": latent_src,
            "transform": ["%s_crop" % node_prefix, 1],
            "denoise_multiplier_small_face": float(denoise_small),
            "denoise_multiplier_large_face": float(denoise_large),
            "scale_mode": "px",
            "face_px_small": 48,
            "face_px_large": 128,
            "gamma": 0.6,
            "smooth_frames": int(smooth_frames),
        },
    }
    g["%s_denoise" % node_prefix] = dnode
    g["%s_stitch" % node_prefix] = {
        "class_type": "H3FaceStitch",
        "inputs": {"base_images": video_images,
                   "refined_crops": ["%s_denoise" % node_prefix, 0],
                   "transform": ["%s_crop" % node_prefix, 1],
                   "paste_region": "face",
                   "mask_dilation": int(mask_dilation),
                   "feather": int(feather),
                   "colour_match": "wct",
                   "blend": float(blend),
                   "undetected_frames": "base"},
    }
    return g, ["%s_denoise" % node_prefix, 0], ["%s_stitch" % node_prefix, 0]
ACCEL_PRESETS = {
    "none": [],
    # 第1 层：SageAttention 换注意力实现（降峰值显存 + 提速）
    "sage": [("accel_sage", "MiniMaxH3MemoryEfficientSageAttentionPatch", {})],
    # 第 2 层：FFN 分块（降峰值显存，代价是一点overhead）
    # ⚠️ `seq_threshold` 是**必填**，漏了会被服务端拒绝
    #    （HTTP 400 prompt_outputs_failed_validation —— 这个错不提示缺哪个参数，
    #     实测只能靠 /object_info 逐节点比对才定位到）
    #    官方默认 4096（nodes/minimax_nodes.py）：token 数低于它就不分块，
    #    用于跳过小序列。所以给它 UI 的真实默认值，不要拍脑袋。
    "chunk": [("accel_chunk", "MiniMaxChunkFeedForward",
               {"chunks": 2, "seq_threshold": 4096})],
    # 第 3 层：注意力头分块（显存最省，速度损失最大）
    "lowvram": [("accel_lowvram", "MiniMaxLowVRAMAttention", {"head_chunks": 4})],
    # 组合：sage + FFN 分块（推荐的"加速"档）
    "sage_chunk": [
        ("accel_sage", "MiniMaxH3MemoryEfficientSageAttentionPatch", {}),
        ("accel_chunk", "MiniMaxChunkFeedForward",
         {"chunks": 2, "seq_threshold": 4096}),
    ],
    # 全开：显存优先，慢但能跑更大分辨率
    "max": [
        ("accel_sage", "MiniMaxH3MemoryEfficientSageAttentionPatch", {}),
        ("accel_chunk", "MiniMaxChunkFeedForward",
         {"chunks": 4, "seq_threshold": 4096}),
        ("accel_lowvram", "MiniMaxLowVRAMAttention", {"head_chunks": 8}),
    ],
}


def _apply_accel(g, src, accel):
    """把加速补丁串进 model 链。返回新的 model 源。

    :param accel: None / 预设名(str) / 自定义节点列表
        自定义格式: [("id", "ClassType", {额外输入}), ...]
    """
    if not accel:
        return src
    if isinstance(accel, str):
        accel = ACCEL_PRESETS.get(accel)
        if accel is None:
            raise ValueError("未知加速档位，可用: %s" % list(ACCEL_PRESETS))
    for nid, ct, extra in accel:
        g[nid] = {"class_type": ct, "inputs": dict(model=src, **extra)}
        src = [nid, 0]
    return src


def _tail(g, cond, latent_src, w, h, fps, steps, seed, filename, denoise_mask=None):
    """采样 + 解码 + 合成。

    ⚠️ 两个出口别搞混：
      - `cond`       : conditioning 源（可能被多个 AddGuide 串联）
      - `latent_src` : latent 源，**永远是 I2V/R2V 的第 2 出口**。
        AddGuide 只有 1 个出口（positive），**不能**从它取 latent。

    `denoise_mask`: 传则接采样器 denoise_mask，实现局部重绘（0=保留，1=重生成）。
    """
    g["guider"] = {"class_type": "BasicGuider",
                   "inputs": {"model": ["shift", 0], "conditioning": [cond, 0]}}
    g["noise"] = {"class_type": "RandomNoise",
                  "inputs": {"noise_seed": seed or int(time.time()) % 2147483647}}
    g["ksel"] = {"class_type": "KSamplerSelect",
                 "inputs": {"sampler_name": "res_multistep"}}
    smp_in = {"noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["ksel", 0],
              "sigmas": ["sched", 0], "latent_image": [latent_src, 1]}
    if denoise_mask:
        smp_in["denoise_mask"] = denoise_mask
    g["smp"] = {"class_type": "SamplerCustomAdvanced", "inputs": smp_in}
    g["dec"] = {"class_type": "VAEDecode",
                "inputs": {"samples": ["smp", 0], "vae": ["vvae", 0]}}
    g["adec"] = {"class_type": "VAEDecodeAudio",
                 "inputs": {"samples": ["smp", 0], "vae": ["avae", 0]}}
    g["mk"] = {"class_type": "CreateVideo",
               "inputs": {"images": ["dec", 0], "fps": float(fps), "audio": ["adec", 0]}}
    g["sv"] = {"class_type": "SaveVideo",
               "inputs": {"video": ["mk", 0], "filename_prefix": filename,
                          "format": "auto", "codec": "auto"}}
    return g


def _apply_cn(g, src, control_video, w, h, frames, strength, start_percent, end_percent):
    """把 Fun ControlNet patch 插进骨架，并改写 SigmaShift 的上游。

    契约（源码核实）：
    - 节点是 **model patch**，必须接在 UNETLoader(+LoRA) 之后、SigmaShift 之前
    - control_video 是 IMAGE 帧序列：LoadVideo → GetVideoComponents → images
    - 官方建议 end_percent≈0.6（先锁结构后释放细节）
    ⚠️ ControlNet patch 额外占显存，默认降到 768×448/90 帧
    """
    g["lv"] = {"class_type": "LoadVideo", "inputs": {"file": control_video}}
    g["gvc"] = {"class_type": "GetVideoComponents", "inputs": {"video": ["lv", 0]}}
    g["patch"] = {"class_type": "ModelPatchLoader", "inputs": {"name": pick_cn()}}
    g["cn"] = {"class_type": "MiniMaxH3FunControlNetApply",
               "inputs": {"model": src, "model_patch": ["patch", 0],
                          "vae": ["vvae", 0], "strength": strength,
                          "start_percent": start_percent, "end_percent": end_percent,
                          "control_video": ["gvc", 0]}}
    g["shift"]["inputs"]["model"] = ["cn", 0]
    return g


# ---------------------------------------------------------------- 公开能力
def h3_i2v(prompt, first_frame=None, last_frame=None,
           w=768, h=448, frames=124, fps=24, steps=4, seed=0,
           turbo=True, unet=None, lora=None, ref_image_size="max",
           control_video=None, strength=0.8, start_percent=0.0, end_percent=0.6,
           shift_video=12.0, shift_audio=3.0, accel=None,
           filename="h3/i2v",
           denoise_mask=None, audio=None, audio_at=0):
    """图生视频（支持首尾帧 FLF2V）+ 可选音频锚定 + 可选 ControlNet。音画同生成。

    `last_frame` 给了就是 FLF2V 首尾帧模式（v2 独有能力）。
    `audio` + `audio_at` 给了就把配音锚定到指定帧（v3 能力）。
    """
    f = snap17(frames)
    unet = unet or UNET_FLV
    if lora is None:
        lora = pick_lora(w, steps, turbo=turbo)
    g, src = _core(unet, lora, steps, seed, shift_video, shift_audio, accel=accel)
    g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                 "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0], "prompt": prompt,
                            "width": w, "height": h, "length": f}}
    if first_frame:
        g["ff"] = {"class_type": "LoadImage", "inputs": {"image": first_frame}}
        g["cond"]["inputs"]["first_frame"] = ["ff", 0]
    if last_frame:
        g["lf"] = {"class_type": "LoadImage", "inputs": {"image": last_frame}}
        g["cond"]["inputs"]["last_frame"] = ["lf", 0]
    if control_video:
        _apply_cn(g, src, control_video, w, h, f, strength, start_percent, end_percent)
    cond_src = "cond"
    if audio:
        if audio_at >= f:
            raise ValueError("audio_at(%d) 超出 %d 帧范围" % (audio_at, f))
        g["au"] = {"class_type": "LoadAudio", "inputs": {"audio": audio}}
        g["ag"] = {"class_type": "MiniMaxH3AddGuide",
                   "inputs": {"positive": ["cond", 0], "vae": ["vvae", 0],
                              "audio_vae": ["avae", 0], "latent": ["cond", 1],
                              "audio": ["au", 0], "frame_idx": int(audio_at)}}
        cond_src = "ag"
    return _tail(g, cond_src, "cond", w, h, fps, steps, seed, filename, denoise_mask)


def h3_r2v(prompt, refs, w=768, h=448, frames=124, fps=24, steps=4, seed=0,
           turbo=True, ref_image_size="max", ref_videos=None, ref_audios=None,
           control_video=None, strength=0.8, end_percent=0.6,
           shift_video=12.0, shift_audio=3.0, accel=None, ref_lora=True,
           filename="h3/r2v",
           denoise_mask=None):
    """多参考图生视频（角色一致性最强）。

    ⚠️ LoRA 用 **ref2v 专用 4step**（不是 fl2v 的）——v1 误用了 fl2v LoRA。
    契约：
    - ref_images 是 COMFY_AUTOGROW_V，必须整体传 dict，槽位 **0 起始**（不是 1）
    - 提示词必须用 `<Picture i>` 引用（序号按类型各自 **1-based**）
    - ref_image_size: `"match"`(快) / `"max"`(身份保真最好但慢数倍) → **默认已改 "max"**
    """
    f = snap17(frames)
    refs = [r for r in (refs or []) if r]
    g, src = _core(UNET_R2V, pick_lora(w, steps, r2v=True, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel,
                   r2v=True, ref_lora=ref_lora)
    for i, r in enumerate(refs):
        g["r%d" % i] = {"class_type": "LoadImage", "inputs": {"image": r}}
    grow = {"ref_image_%d" % i: ["r%d" % i, 0] for i in range(len(refs))}
    if ref_videos:
        for i, v in enumerate(ref_videos):
            g["rv%d" % i] = {"class_type": "LoadVideo", "inputs": {"file": v}}
            grow["ref_video_%d" % i] = ["rv%d" % i, 0]
    if ref_audios:
        for i, a in enumerate(ref_audios):
            g["ra%d" % i] = {"class_type": "LoadAudio", "inputs": {"audio": a}}
            grow["ref_audio_%d" % i] = ["ra%d" % i, 0]
    g["cond"] = {"class_type": "MiniMaxH3ReferenceToVideo",
                 "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                            "audio_vae": ["avae", 0], "prompt": prompt,
                            "width": w, "height": h, "length": f,
                            "ref_image_size": ref_image_size}}
    if grow:
        g["cond"]["inputs"].update(grow)
    if control_video:
        _apply_cn(g, src, control_video, w, h, f, strength, 0.0, end_percent)
    return _tail(g, "cond", "cond", w, h, fps, steps, seed, filename, denoise_mask)


def h3_controlnet(prompt, control_video_file, w=768, h=448, frames=90, fps=24,
                  steps=4, seed=0, strength=1.0, start_percent=0.0,
                  end_percent=0.6, first_frame=None, patch_name=None,
                  turbo=True, mask=None, shift_video=12.0, shift_audio=3.0,
                  accel=None,
                  filename="h3/controlnet"):
    """H3 + Fun ControlNet Union：控制视频驱动动作/结构。

    ⚠️ 官方建议 **guidance_scale 保持 1.0**；`strength` 高于 1 只在输出明显偏离控制视频时才加。
    ⚠️ ControlNet patch 额外占显存，默认降到 768×448/90 帧。
    2.0 补丁支持 8 种控制类型（新增 Layout / Scribble）。
    """
    f = snap17(frames)
    g, src = _core(UNET_FLV, pick_lora(w, steps, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel)
    if patch_name:
        g["patch"] = {"class_type": "ModelPatchLoader", "inputs": {"name": patch_name}}
    g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                 "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0], "prompt": prompt,
                            "width": w, "height": h, "length": f}}
    if first_frame:
        g["ff"] = {"class_type": "LoadImage", "inputs": {"image": first_frame}}
        g["cond"]["inputs"]["first_frame"] = ["ff", 0]
    _apply_cn(g, src, control_video_file, w, h, f, strength, start_percent, end_percent)
    if mask:
        g["mask"] = {"class_type": "LoadImage", "inputs": {"image": mask}}
        g["cn"]["inputs"]["mask"] = ["mask", 0]
    return _tail(g, "cond", "cond", w, h, fps, steps, seed, filename)


def dense_anchor(seconds, w=768, h=448, fps=24, tail_gap=8):
    """生成「每约 1 秒锚一次」的密集锚定帧号列表（新增能力）。

    官方与社区实测一致的做法：把同一张参考图每隔约 1 秒锚定一次
    （141 帧任务锚 24/47/70/94/117 帧），**手部漂移不足 1 秒即被拉回原位**，
    而睁眼这类动作在每个约 1 秒的自由窗口内仍能完成。

    这解决了「分段拼接有顿点」的固有代价，且**不必降分辨率少分段**。

    ⚠️ 锚点别贪多：只用「一个起始 + 1~2 个转场 + 一个结束」。
    相互冲突的锚点会导致生硬形变（官方明确警告）。

    :param tail_gap: 末尾锚点与前一个锚点的最小间隔。末帧锚定靠 AddGuide 的
        **负数索引**（-1= 末帧）表达，不要额外生成 `total-1` 这种与前一点
        几乎重合的帧号（141 帧时会是120 与 123，间隔 3 帧，纯属浪费一个锚点）。
    """
    total = snap17(frames_for_sec(seconds, fps))
    step = int(round(fps))          # 1 秒 = 24 帧
    idx = list(range(0, total, step))
    # 末帧锚定用负索引表达，不占正向帧号
    if total > step and (total - 1) - idx[-1] < tail_gap:
        idx.append(-1)
    else:
        idx.append(total - 1)
    return idx


def h3_multikey(prompt, keyframes, w=768, h=448, frames=90, fps=24,
                steps=4, seed=0, turbo=True, shift_video=12.0, shift_audio=3.0,
                accel=None, ref_lora=True, filename="h3/multikey",
                refs=None, ref_image_size="max"):
    """多关键帧锚定（漫剧主力）。

    契约要点（源码 comfy_extras/nodes_minimax_h3.py:166 核实）：
    - `MiniMaxH3AddGuide` 的 latent 必须接**H3 节点的第 2 出口**
    - `frame_idx` 支持负数（从结尾倒数），但**越界会直接抛错**：
      单帧 guide 要求 `0 <= idx < frame_count`
    - `image` 传多帧时会被当**片段**（clip），长度自动向下对齐到 17k+5
    - 可**串联多个 AddGuide** 锚定不同帧
    - `audio` 需要同时给 `audio_vae`，超长会自动截断

    给了 `refs` 就切到 **R2V** 锁身份；没给走 I2V。
    用 `dense_anchor()` 生成帧号可做密集锚定防漂移。

    ⚠️ 关键帧索引必须在 snap17(frames) 范围内，否则节点抛
    "frame_idx N is outside the video's M frames"。
    """
    f = snap17(frames)
    # 负索引 = 从末尾倒数（AddGuide 原生支持），不能被 <f 过滤掉。
    # 正索引超出实际帧数才丢弃——节点会抛 "frame_idx N is outside"。
    kf = [(int(i), img) for i, img in keyframes if int(i) < f or int(i) < 0]
    if not kf:
        raise ValueError("关键帧索引都超出 %d 帧范围" % f)
    use_r2v = bool(refs)
    unet = UNET_R2V if use_r2v else UNET_FLV
    g, src = _core(unet, pick_lora(w, steps, r2v=use_r2v, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel,
                   r2v=use_r2v, ref_lora=ref_lora)
    if use_r2v:
        for i, r in enumerate(refs):
            g["r%d" % i] = {"class_type": "LoadImage", "inputs": {"image": r}}
        g["cond"] = {"class_type": "MiniMaxH3ReferenceToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "audio_vae": ["avae", 0], "prompt": prompt,
                                "width": w, "height": h, "length": f,
                                "ref_image_size": ref_image_size}}
        g["cond"]["inputs"].update(
            {"ref_image_%d" % i: ["r%d" % i, 0] for i in range(len(refs))})
    else:
        g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "prompt": prompt, "width": w, "height": h,
                                "length": f}}
    # 首关键帧同时作为首帧（保证起始画面稳定）
    # ⚠️ R2V 节点**没有 first_frame 槽**（只有 ref_images Autogrow），
    #    所以 R2V 下首帧只能靠 ref_images[0] + prompt 声明起始画面。
    #    曾经在这里无条件建k0 再pop，导致 R2V 模式多出一个孤儿
    #    LoadImage 节点（白占一次解码）。
    if not use_r2v:
        g["k0"] = {"class_type": "LoadImage", "inputs": {"image": kf[0][1]}}
        g["cond"]["inputs"]["first_frame"] = ["k0", 0]

    cond = "cond"
    for n, (idx, img) in enumerate(kf):
        gid = "g%d" % n
        g[gid + "_img"] = {"class_type": "LoadImage", "inputs": {"image": img}}
        g[gid] = {"class_type": "MiniMaxH3AddGuide",
                  "inputs": {"positive": [cond, 0], "vae": ["vvae", 0],
                             "latent": ["cond", 1], "image": [gid + "_img", 0],
                             "frame_idx": idx}}
        cond = gid
    return _tail(g, cond, "cond", w, h, fps, steps, seed, filename)


def h3_dialogue(prompt, audio, first_frame=None, audio_at=0, w=768, h=448,
                frames=90, fps=24, steps=4, seed=0, turbo=True,
                shift_video=12.0, shift_audio=3.0, accel=None, ref_lora=True,
                filename="h3/dialogue",
                refs=None, ref_image_size="max"):
    """对白镜头：把配音锚定到指定帧，让 H3 生成的口型/发声对齐时间轴。

    漫剧用法：先用 TTS 生成角色台词 wav，再喂到这里。
    这样一镜内角色的说话动作与音频严格同步，不需要后期对口型。

    🔴 `refs` 是跨镜一致性的关键（2026-10-06 实战教训）：
    之前本函数**只能走 I2V**，导致「有台词的镜头」全部退化成独立生成，
    角色卡/参考图完全用不上 —— 实测 4 镜全带台词，于是 4 镜全是 I2V，
    角色毛色/脸型每镜都变。给了 refs 就切到 **R2V**，与 `h3_shot(refs=)`
    走同一套身份锁定逻辑，AddGuide 的音频锚定不受影响。

    ⚠️ `audio_at` 必须 < snap17(frames)。音频超长会被自动截断。
    """
    f = snap17(frames)
    if audio_at >= f:
        raise ValueError("audio_at(%d) 超出 %d 帧范围" % (audio_at, f))
    use_r2v = bool(refs)
    unet = UNET_R2V if use_r2v else UNET_FLV
    g, src = _core(unet, pick_lora(w, steps, r2v=use_r2v, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel,
                   r2v=use_r2v, ref_lora=ref_lora)
    if use_r2v:
        for i, r in enumerate(refs):
            g["r%d" % i] = {"class_type": "LoadImage", "inputs": {"image": r}}
        g["cond"] = {"class_type": "MiniMaxH3ReferenceToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "audio_vae": ["avae", 0], "prompt": prompt,
                                "width": w, "height": h, "length": f,
                                "ref_image_size": ref_image_size}}
        g["cond"]["inputs"].update(
            {"ref_image_%d" % i: ["r%d" % i, 0] for i in range(len(refs))})
    else:
        g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "prompt": prompt, "width": w, "height": h,
                                "length": f}}
        if first_frame:
            g["ff"] = {"class_type": "LoadImage", "inputs": {"image": first_frame}}
            g["cond"]["inputs"]["first_frame"] = ["ff", 0]
    g["au"] = {"class_type": "LoadAudio", "inputs": {"audio": audio}}
    # AddGuide 的 latent 必须来自 I2V/R2V 的第 2 出口（它自己不产生 latent）
    g["ag"] = {"class_type": "MiniMaxH3AddGuide",
               "inputs": {"positive": ["cond", 0], "vae": ["vvae", 0],
                          "audio_vae": ["avae", 0], "latent": ["cond", 1],
                          "audio": ["au", 0], "frame_idx": int(audio_at)}}
    return _tail(g, "ag", "cond", w, h, fps, steps, seed, filename)


def h3_shot(prompt, first=None, refs=None, w=768, h=448, frames=90, fps=24,
            steps=4, seed=0, turbo=True, ref_image_size="max",
            control_video=None, strength=1.0, end_percent=0.6,
            shift_video=12.0, shift_audio=3.0, accel=None, ref_lora=True,
            filename="h3/shot"):
    """标准镜头 —— 一站式（漫剧主力入口）。

    自动按输入切换模式：
      有 refs                → R2V（多参考锁角色身份，跨镜一致性）
      有 control_video       → + Fun ControlNet（精确控制动作/运镜）
      只有 first             → I2V
      两者都有               → R2V + ControlNet
    """
    refs = [r for r in (refs or []) if r]
    use_r2v = bool(refs)
    g, src = _core(UNET_R2V if use_r2v else UNET_FLV,
                   pick_lora(w, steps, r2v=use_r2v, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel,
                   r2v=use_r2v, ref_lora=ref_lora)
    f = snap17(frames)
    if use_r2v:
        for i, r in enumerate(refs):
            g["r%d" % i] = {"class_type": "LoadImage", "inputs": {"image": r}}
        g["cond"] = {"class_type": "MiniMaxH3ReferenceToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "audio_vae": ["avae", 0], "prompt": prompt,
                                "width": w, "height": h, "length": f,
                                "ref_image_size": ref_image_size}}
        g["cond"]["inputs"].update(
            {"ref_image_%d" % i: ["r%d" % i, 0] for i in range(len(refs))})
    else:
        g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                     "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0],
                                "prompt": prompt, "width": w, "height": h,
                                "length": f}}
        if first:
            g["ff"] = {"class_type": "LoadImage", "inputs": {"image": first}}
            g["cond"]["inputs"]["first_frame"] = ["ff", 0]
    if control_video:
        _apply_cn(g, src, control_video, w, h, f, strength, 0.0, end_percent)
    return _tail(g, "cond", "cond", w, h, fps, steps, seed, filename)


def h3_inpaint(prompt, video_or_image, mask=None, w=768, h=448, frames=90,
               fps=24, steps=4, seed=0, turbo=True, mode="inpaint",
               strength=0.8, end_percent=0.6, control_video=None,
               shift_video=12.0, shift_audio=3.0, accel=None, ref_lora=True,
               filename="h3/inpaint"):
    """⚠️ **H3 掩码重绘：实测无效，别用于像素级局部修补**

    🔴 **本项目已实测过的坑（comfyui-four-workflow-pipeline SKILL.md §4d）**：
    H3 方案跑得通，但**保留区没有硬回贴**，掩码内外变化比只有 **0.93 ~ 1.40**
    （真局部重绘应 >3 倍）：

        | 轮次 | 掩码内变化 | 掩码外变化 | 内外比 |
        |------|-----------|-----------|--------|
        | v1   | 6.36      | 6.84      | 0.93   |
        | v2   | 6.84      | 4.88      | 1.40   |

    根因：H3 的 hint 是 `cat([zeros, visibility_latent, masked_latent])`，
    只是**软引导**；采样器只做 `out.add_(skip, alpha=strength)`，
    **保留区 latents 没有硬回贴**。所以掩码实际是「参考视频 + 风格引导」
    整体重绘，不是局部重绘。

    ✅ **像素级局部重绘请用 FLUX 图像重绘类工作流（硬回贴）**：
    实测内外比 **534.7 倍**，保留区 99.07% 逐像素完全一致。

    那这个函数为什么还留着？
      1. 作为**参考视频 + 风格引导**的整体重绘手段，这是有效的
      2. 保留 mask 接线示例，供对照与二次开发
    调用前请确认你要的是上述语义之一，否则改用 FLUX 方案。

    :param mode: 保留参数，仅作标注用途，实际行为由模型决定
    """
    f = snap17(frames)
    g, src = _core(UNET_FLV, pick_lora(w, steps, turbo=turbo),
                   steps, seed, shift_video, shift_audio, accel=accel)
    g["src"] = {"class_type": "LoadImage", "inputs": {"image": video_or_image}}
    g["cond"] = {"class_type": "MiniMaxH3ImageToVideo",
                 "inputs": {"clip": ["clip", 0], "vae": ["vvae", 0], "prompt": prompt,
                            "width": w, "height": h, "length": f,
                            "first_frame": ["src", 0]}}
    mask_ref = None
    if mask:
        g["mk"] = {"class_type": "LoadImage", "inputs": {"image": mask}}
        mask_ref = ["mk", 0]
    if control_video:
        _apply_cn(g, src, control_video, w, h, f, strength, 0.0, end_percent)
        if mask_ref:
            g["cn"]["inputs"]["mask"] = mask_ref
            mask_ref = None
    return _tail(g, "cond", "cond", w, h, fps, steps, seed, filename, mask_ref)


# ---------------------------------------------------------------- 自检
if __name__ == "__main__":
    print("=== 帧网格17k+5 ===")
    for n in [1, 5, 60, 90, 100, 124, 125, 200, 244]:
        print("  请求 %3d -> %3d 帧 (%.2fs @24fps)" % (n, snap17(n), sec_for_frames(n)))

    print("\n=== 时长反推（frames_for_sec）===")
    for s in [4, 7, 8, 15]:
        print("  %2ds -> %3d 帧 -> 实际 %.2fs" % (s, frames_for_sec(s), sec_for_frames(frames_for_sec(s))))

    print("\n=== 显存安全线 auto_profile ===")
    for (w, h, fr) in [(768, 448, 124), (960, 544, 172), (1376, 768, 84),
                       (1344, 768, 244), (768, 448, 300)]:
        r = auto_profile(w, h, fr)
        print("  %4dx%-4d %3d帧 ratio=%.2f %s %s" % (
            w, h, r["frames"], r["cost_ratio"], "OK" if r["ok"] else "超限", r["advice"][:40]))

    print("\n=== 显存分档 pick_profile(16GB) ===")
    for q in ["speed", "balanced", "quality"]:
        p = pick_profile(16.0, 124, q)
        print("  %-9s -> %-14s %dx%d %d帧" % (q, p["name"], p["w"], p["h"], p["frames"]))

    print("\n=== 画幅校正 fit_aspect ===")
    for (w, h) in [(768, 448), (768, 1344), (1344, 768), (1376, 768), (1920, 1080)]:
        print("  %4dx%-4d 默认-> %4dx%-4d   force-> %4dx%-4d"
              % (w, h, *fit_aspect(w, h), *fit_aspect(w, h, force=True)))

    print("\n=== 密集锚定 dense_anchor（每 ~1 秒）===")
    for s in [5, 6]:
        idx = dense_anchor(s)
        print("  %ds -> 总 %d 帧，锚点 %s" % (s, snap17(frames_for_sec(s)), idx))

    print("\n=== 组件可用性 ===")
    for nm, sub in [(LORA_H3_8STEP, "loras"), (LORA_H3_768P, "loras"), (LORA_R2V, "loras"),
                    (UNET_FLV, "diffusion_models"), (UNET_R2V, "diffusion_models"),
                    (CLIP_H3, "text_encoders"), (VVAE_H3, "vae"), (AVAE_H3, "vae"),
                    (CN_PATCH_V1, "model_patches"), (CN_PATCH_V2, "model_patches")]:
        print("  %s %s/%s" % ("OK  " if _have(nm, sub) else "缺!!", sub, nm))
    print("  ControlNet 选用:", pick_cn())

    print("\n=== 三层加速档位自检 ===")
    for name in ["none", "sage", "chunk", "lowvram", "sage_chunk", "max"]:
        wf = h3_i2v("t", first_frame="a.png", accel=name)
        # 从 shift 往上游回溯，收集完整链路（去重保序）
        chain, src, seen = [], wf["shift"]["inputs"]["model"], set()
        while isinstance(src, list) and src and isinstance(src[0], str):
            nid = src[0]
            if nid in seen or nid not in wf:
                break
            seen.add(nid)
            chain.append(nid)
            src = (wf[nid].get("inputs") or {}).get("model")
        chain.reverse()          # 现在是 unet → ... → shift 上游
        patches = [c for c in chain if c.startswith("accel_")]
        # 正确顺序：unet 在最前，所有补丁在其后
        ok = True
        if "unet" in chain and patches:
            if chain.index("unet") > chain.index(patches[0]):
                ok = False
        flag = "" if ok else "  ⚠️ 顺序错误"
        print("  %-11s %d 补丁  链路: %s%s"
              % (name, len(patches), " → ".join(chain), flag))

    print("\n=== 构图自检（节点数 / 接线）===")
    print("  i2v            :", len(h3_i2v("t", first_frame="a.png")))
    print("  i2v+首尾帧 FLF2V:", len(h3_i2v("t", first_frame="a.png", last_frame="b.png")))
    print("  i2v+音频锚定   :", len(h3_i2v("t", first_frame="a.png", audio="v.wav", audio_at=12)))
    print("  r2v            :", len(h3_r2v("t", refs=["a.png", "b.png"])))
    print("  controlnet     :", len(h3_controlnet("t", control_video_file="c.mp4")))
    print("  multikey       :", len(h3_multikey("t", [(0, "a.png"), (40, "b.png")])))
    print("  multikey+r2v   :", len(h3_multikey("t", [(0, "a.png")], refs=["r.png"])))
    print("  dialogue       :", len(h3_dialogue("t", "a.wav", "a.png", audio_at=12)))
    print("  dialogue+r2v   :", len(h3_dialogue("t", "a.wav", refs=["r.png"], audio_at=12)))
    print("  shot(i2v)      :", len(h3_shot("t", first="a.png")))
    print("  shot(r2v)      :", len(h3_shot("t", refs=["a.png", "b.png"])))
    wf = h3_shot("t", refs=["a.png"], control_video="c.mp4")
    print("  shot(r2v+cn)   :", len(wf), "| shift.model =", wf["shift"]["inputs"]["model"], "(应经 cn)")
    wf = h3_inpaint("t", "src.png", mask="m.png", control_video="c.mp4")
    print("  inpaint(引导重绘):", len(wf), "| cn.mask =", wf["cn"]["inputs"].get("mask"),
          " ⚠️非像素级局部重绘，详见SKILL.md §4d")
