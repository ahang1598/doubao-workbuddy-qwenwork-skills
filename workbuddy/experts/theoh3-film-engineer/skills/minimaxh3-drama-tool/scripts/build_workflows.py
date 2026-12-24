#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
构建 H3 全能力集成工作流（API Format），供 H3Mise 导入为 Provider。

设计依据（全部来自本机一手证据）：
  1. tiled_sampler.py L216/L228：TiledSampler 自带 comfy.sample.sample()，
     不需要 BasicGuider/BasicScheduler/RandomNoise/KSamplerSelect；
     画布 <= tile 时走单块整幅采样，无额外开销。
  2. official example「MiniMax_H3时间规划+Prompt提示词生成.json」：
     TimelinePlanner -> TimelineEncoder -> (positive, LATENT) -> SamplerCustomAdvanced
     且 VAEDecodeAudio 从同一 latent 取第二个张量，CreateVideo.audio 接它。
  3.本机object_info 签名：width/height step=32、length step=17（17k+5 网格）。

产出：
  wf_timeline_api.md      时间规划 + 音频完整链（T2V/长片段）
  wf_tiled_api.md         TiledSampler 大画幅（768x1344 以上）
  wf_tiled_lora_api.md    TiledSampler + 角色一致性 LoRA
  wf_i2va_audio_api.md    I2VA 首帧 + 尾帧引导 + 音频（当前主力链补全）
"""
import json
import os

# 输出目录：环境变量 H3_WORKFLOW_OUT > skill 的 references/
OUT_DIR = (os.environ.get("H3_WORKFLOW_OUT")
           or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "references"))
OUT_DIR = os.path.normpath(OUT_DIR)
os.makedirs(OUT_DIR, exist_ok=True)

UNET = "minimax_h3_fl2va_pruned_w6a8.safetensors"
UNET_R2V = "minimax_h3_ref2va_pruned_w6a8.safetensors"
CLIP = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
VAE_V = "minimax_h3_video_vae_int8_convrot.safetensors"
VAE_A = "minimax_h3_audio_vae_fp32.safetensors"

W, H = 768, 1344          # 竖屏 9:16，短边 768 = H3 原生短边，长边 1344 原生
LENGTH = 124# ~5.17s @24fps
SEED = 20261009


def base_models(unet=UNET, tag=""):
    """模型加载段：UNET + CLIP + 双 VAE。"""
    return {
        "1": {"class_type": "UNETLoader",
              "inputs": {"unet_name": unet, "weight_dtype": "default"},
              "_meta": {"title": "H3 UNET Loader" + tag}},
        "2": {"class_type": "CLIPLoader",
              "inputs": {"clip_name": CLIP, "type": "minimax", "device": "default"},
              "_meta": {"title": "H3 CLIP Loader"}},
        "3": {"class_type": "VAELoader",
              "inputs": {"vae_name": VAE_V},
              "_meta": {"title": "H3 Video VAE"}},
        "4": {"class_type": "VAELoader",
              "inputs": {"vae_name": VAE_A},
              "_meta": {"title": "H3 Audio VAE"}},
    }


def aspect_dims():
    """画幅成对切换：width 与 height 由同一个 boolean 开关驱动。

    H3Mise 的 `aspectRatio` 只有**一个** inputName（`comfyui.ts` L120 只调一次
    setInput），无法同时写 width 和 height。若只绑 width，切到横屏就会得到
    1344 x 1344 正方形——像素量比竖屏多 75%，实测耗时从 17 分钟涨到 78 分钟。

    解法：把 Profile 的 `aspectRatio` 改绑到 ComfySwitchNode 的 `switch`
    （BOOLEAN），由 valueMap 把 "9:16" / "16:9" 映射成 true / false：

        switch = true  -> on_true  -> width=768,  height=1344（竖屏 9:16）
        switch = false -> on_false -> width=1344, height=768 （横屏 16:9）

    两分支都是字面量 INT，切换后必然成对，不会再出现正方形。
    节点号 91/92（60 段已被 VAEDecode 占用，JSON 同名 key 会静默覆盖）。
    """
    return {
        "91": {
            "class_type": "ComfySwitchNode",
            "inputs": {"switch": True,
                       "on_true": W,        # 768  竖屏宽
                       "on_false": 1344},   # 1344 横屏宽
            "_meta": {"title": "H3 Aspect Width"},
        },
        "92": {
            "class_type": "ComfySwitchNode",
            "inputs": {"switch": True,
                       "on_true": H,        # 1344 竖屏高
                       "on_false": 768},    # 768  横屏高
            "_meta": {"title": "H3 Aspect Height"},
        },
    }


def speed_chain(model_src="1", tea=True, sage=True):
    """加速链：LoRA -> TeaCache -> SageAttention。返回 (model_node_id, 节点字典)。"""
    nodes = {}
    cur = model_src

    # 40: Topic LoRA（角色/题材一致性）
    nodes["40"] = {
        "class_type": "LoraLoaderModelOnly",
        "inputs": {"model": [cur, 0],
                   "lora_name": "h3_anime_lora-000001.safetensors",
                   "strength_model": 0.8},
        "_meta": {"title": "H3 Topic LoRA"}}
    cur = "40"

    if tea:
        nodes["41"] = {
            "class_type": "MiniMaxH3Cache",
            "inputs": {"model": [cur, 0], "reuse_threshold": 0.3,
                       "start_percent": 0.15, "end_percent": 0.9,
                       "max_steps": 6, "device": "cuda", "verbose": False},
            "_meta": {"title": "H3 TeaCache"}}
        cur = "41"

    if sage:
        nodes["42"] = {
            "class_type": "MiniMaxH3MemoryEfficientSageAttentionPatch",
            "inputs": {"model": [cur, 0]},
            "_meta": {"title": "H3 SageAttention"}}
        cur = "42"

    return cur, nodes


def audio_video_tail(latent_src, model_node, title_prefix="H3"):
    """音频 + 视频双解码 + 合成 + 保存。

    关键：VAEDecode 取 video 张量，VAEDecodeAudio 取 audio 张量，
    两者都从同一个 AV latent 出发，这正是 H3 音画同源的机制。
    """
    return {
        "60": {"class_type": "VAEDecode",
               "inputs": {"samples": [latent_src, 0], "vae": ["3", 0]},
               "_meta": {"title": title_prefix + " Video Decode"}},
        "61": {"class_type": "VAEDecodeAudio",
               "inputs": {"samples": [latent_src, 0], "vae": ["4", 0]},
               "_meta": {"title": title_prefix + " Audio Decode"}},
        "62": {"class_type": "CreateVideo",
               "inputs": {"images": ["60", 0], "audio": ["61", 0],
                          "fps": 24, "bit_depth": "auto"},
               "_meta": {"title": title_prefix + " Create Video"}},
        "63": {"class_type": "SaveVideo",
               "inputs": {"video": ["62", 0],
                          "filename_prefix": "h3mise/timeline",
                          "format": "auto", "codec": "auto"},
               "_meta": {"title": title_prefix + " Video Output"}},
    }


# ---------------------------------------------------------------- 工作流 1
# 时间规划 + 音频完整链
# 官方拓扑：TimelinePlanner -> TimelineEncoder -> SamplerCustomAdvanced
#           -> VAEDecode / VAEDecodeAudio -> CreateVideo -> SaveVideo
def wf_timeline():
    nodes = {}
    nodes.update(base_models(tag=" (T2VA)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    # 时间线规划器：timeline_data 必须是 JSON（segmentConfig.segments）
    # 分段字段：startFrame / endFrame / prompt（17k+5 帧网格）
    # 不接 prompt_index 时，编码器只取 segments[0]，因此单段 endFrame 必须等于总帧数，
    # 否则成片会被截断到该段长度（实测：endFrame=56 -> 输出 2.33s）。
    # 多段迭代需接prompt_index + FiniteSegmentSampler（见 wf_timeline_segmented_*）。
    timeline_data = json.dumps({
        "selection": {"start": 0.0, "duration": 5.0},
        "videoAudioEnabled": True,
        "images": [],
        "audios": [],
        "videoClips": [],
        "segmentConfig": {
            "count": 1,
            "activeIndex": 0,
            "mode": "timeline",
            "segments": [
                {"startFrame": 0, "endFrame": LENGTH,
                 "prompt": "空镜缓推起幅，主体入画后动作连贯，镜头稳定无突变"},
            ],
        },
    }, ensure_ascii=False)

    nodes["50"] = {
        "class_type": "MiniMaxH3TimelinePlanner",
        "inputs": {"width": ["91", 0], "height": ["92", 0],
                   "generation_seconds": 5.0,
                   "timeline_data": timeline_data},
        "_meta": {"title": "H3 Timeline Planner"}}

    # 时间线编码器：产出 positive + 初始 AV latent
    nodes["51"] = {
        "class_type": "MiniMaxH3TimelineEncoder",
        "inputs": {"clip": ["2", 0], "vae": ["3", 0], "audio_vae": ["4", 0],
                   "plan": ["50", 0],
                   "prompt": "cinematic shot, volumetric light, film grain",
                   "ref_image_size": "match"},
        "_meta": {"title": "H3mise Prompt"}}

    model, spd = speed_chain()
    nodes.update(spd)

    # 标准采样段（时间规划链沿用官方 SamplerCustomAdvanced）
    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["51", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "euler"}, "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "simple",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["51", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 Timeline"))
    return nodes


# ---------------------------------------------------------------- 工作流 2
# TiledSampler 大画幅：768x1344 起，支持更大画布而峰值显存绑定 tile
def wf_tiled(with_lora=False):
    nodes = {}
    nodes.update(base_models(tag=" (Tiled)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["6"] = {
        "class_type": "MiniMaxH3ImageToVideo",
        "inputs": {"clip": ["2", 0], "vae": ["3", 0],
                   "prompt": "cinematic shot, volumetric light, film grain",
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH},
        "_meta": {"title": "H3mise Prompt"}}

    model, spd = speed_chain()
    if with_lora:
        # 角色一致性：换用角色/兽类权重，强度略高
        nodes.update(spd)
        nodes["40"]["inputs"]["lora_name"] = "h3_creature_lora-000001.safetensors"
        nodes["40"]["inputs"]["strength_model"] = 0.85
        nodes["40"]["_meta"]["title"] = "H3 Character LoRA"
    else:
        model, spd = speed_chain()
        nodes.update(spd)

    # TiledSampler 替换整组采样节点（自带 sampler/scheduler/seed/steps）
    nodes["70"] = {
        "class_type": "MiniMaxH3TiledSampler",
        "inputs": {"model": [model, 0],
                   "positive": ["6", 0],
                   "negative": ["6", 0],
                   "latent": ["6", 1],
                   "seed": SEED,
                   "steps": 20,
                   "cfg": 8.0,
                   "sampler_name": "euler",
                   "scheduler": "simple",
                   "denoise": 1.0,
                   "tile_width": 1344,
                   "tile_height": 768,
                   "tile_overlap": 192},
        "_meta": {"title": "H3 Tiled Sampler"}}

    nodes.update(audio_video_tail("70", model, "H3 Tiled"))
    return nodes


# ---------------------------------------------------------------- 工作流 3
# I2VA + 尾帧引导 + 音频（当前主力链补全音频与 AddGuide）
def wf_i2va_audio():
    nodes = {}
    nodes.update(base_models(tag=" (I2VA)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["20"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise First Frame"}}
    nodes["21"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Last Frame"}}

    # 官方 docstring 明写 "t2va and fl2va"：ImageToVideo 原生支持
    # first_frame + last_frame，直接接 last_frame 即可实现 fl2va，
    # 不需要绕道 AddGuide（AddGuide 的独有价值是任意帧锚定）。
    nodes["6"] = {
        "class_type": "MiniMaxH3ImageToVideo",
        "inputs": {"clip": ["2", 0], "vae": ["3", 0],
                   "prompt": "cinematic shot, film grain, volumetric light",
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
                   "first_frame": ["20", 0],
                   "last_frame": ["21", 0]},
        "_meta": {"title": "H3mise Prompt"}}

    model, spd = speed_chain()
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["6", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "euler"}, "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "simple",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 I2VA"))
    return nodes


# ---------------------------------------------------------------- 工作流 4
# REF2VA：多参考图 + 角色一致性 + 音频
def wf_ref2va():
    nodes = {}
    nodes.update(base_models(unet=UNET_R2V, tag=" (R2V)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["22"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 1"}}
    nodes["23"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 2"}}
    nodes["24"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 3"}}
    nodes["25"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 4"}}

    nodes["6"] = {
        "class_type": "MiniMaxH3ReferenceToVideo",
        "inputs": {"clip": ["2", 0],
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "prompt": ("<image_1> controls identity, <image_2> controls style. "
                              "cinematic shot, film grain"),
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
                   "ref_image_size": "match",
                   # COMFY_AUTOGROW_V3 动态槽在 API Format 下的真实参数名不是 ref_image_1，
    # 而是「外层输入名 + 点号 + 展开名」。依据 comfy_api/latest/_io.py：
    #   L2044 new_prefix = handle_prefix(curr_prefix, id)   # id = "ref_images"
    #   L1199 expected_id = finalize_prefix(curr_prefix, name)
    #   L1076 ".".join(prefix_list)
    # 展开名由 L1180 生成：f"{prefix}{i}"，prefix 为 "ref_image_"，故为 ref_image_0 / ref_image_1。
    # 写成 ref_image_1 会在执行期报 unexpected keyword argument。
    "ref_images.ref_image_0": ["22", 0],
                   "ref_images.ref_image_1": ["23", 0],
                   "ref_images.ref_image_2": ["24", 0],
                   "ref_images.ref_image_3": ["25", 0]},
        "_meta": {"title": "H3mise Prompt"}}

    model, spd = speed_chain()
    # R2V 官方建议 sampler 用 res_multistep，此处沿用 euler 保持一致基线
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["6", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   # R2V 参考密集场景官方推荐 res_multistep + beta/normal
                   "inputs": {"sampler_name": "res_multistep"},
                   "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "beta",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 R2V"))
    return nodes


# ---------------------------------------------------------------- 工作流 6
# 多帧锚定（整合自导演台蓝图 Video to Video (MiniMax H3 Multiframe Reference)）
#
# 导演台的核心模式（读蓝图连线确认，非猜测）：
#   positive 逐级串联：RefToVideo → AddGuide1 → AddGuide2 → AddGuide3
#   latent始终接**源节点**的 LATENT 输出，不是上游 AddGuide 的输出
#     （AddGuide 只输出 CONDITIONING，没有 LATENT）
#   frame_idx 由 ComfyMathExpression 按 length 动态计算，实现等距锚定
#
# 能力：在参考图之外，再把 3 张关键帧图钉到指定时间点，用于
#      「起幅构图 → 中段动作 → 收尾定格」这类漫剧分镜控制。
def wf_multiframe():
    nodes = {}
    nodes.update(base_models(unet=UNET_R2V, tag=" (Multiframe)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["22"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 1"}}
    nodes["23"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 2"}}
    # 参考图槽位补到 4 个：H3 的 ReferenceToVideo 支持 9 个动态槽，
    # 但本项目镜头有 3~4 张参考图，只挂 2 个会让 preflight 报
    #「N 张参考图超过生成服务上限 2 张」而阻塞提交。
    nodes["24"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 3"}}
    nodes["25"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 4"}}
    nodes["26"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Keyframe A"}}
    nodes["29"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Keyframe B"}}
    nodes["30"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Keyframe C"}}

    nodes["6"] = {
        "class_type": "MiniMaxH3ReferenceToVideo",
        "inputs": {"clip": ["2", 0],
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "prompt": ("<image_1> controls identity, <image_2> controls style. "
                              "cinematic shot, film grain"),
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
                   "ref_image_size": "match",
                   "ref_images.ref_image_0": ["22", 0],
                   "ref_images.ref_image_1": ["23", 0],
                   "ref_images.ref_image_2": ["24", 0],
                   "ref_images.ref_image_3": ["25", 0]},
        "_meta": {"title": "H3mise Prompt"}}

    # 三段等距锚定：1/4、1/2、3/4 处各钉一张关键帧
    # ComfyMathExpression 的签名（object_info 实测）：
    #   expression: STRING（形如 "a / b * c"）
    #   values: COMFY_AUTOGROW_V3，用 names 模板（非 prefix），槽名就是 a/b/c...
    # 因此这里直接用字面量表达式，把 LENGTH 写死为 124（网格合法值）。
    # 若要跟随 duration 变化，可改为接 BasicScheduler 的 sigmas 长度或用
    # PrimitiveInt + providerParams 传入。
    frame_exprs = {
        "31": "31 / 4 * 1",   # ≈ 31 帧（约 1.3s）
        "32": "124 / 2 * 1",  # = 62 帧（约 2.6s）
        "33": "124 / 4 * 3",  # ≈ 93 帧（约 3.9s）
    }
    for nid, expr in frame_exprs.items():
        nodes[nid] = {"class_type": "ComfyMathExpression",
                      # values 是 names 型动态槽，min=1，必须至少给一个。
                      # 表达式只用字面量，故给 a 一个占位值（不会影响结果）。
                      "inputs": {"expression": expr, "values.a": 1},
                      "_meta": {"title": "H3 Frame Index"}}

    # 链式 AddGuide：positive 串联，latent 固定回源节点 6
    # AddGuide 只输出 CONDITIONING（output_name=['positive']），所以：
    #   BasicGuider.conditioning <- 最后一个 AddGuide 的 positive
    #   SamplerCustomAdvanced.latent_image <- 源节点的 LATENT
    # 这与导演台蓝图连线一致（BasicGuider<-AddGuide169，latent_image<-136）。
    # 编号 43/44/45，避开 speed_chain 的 40/41/42（早期用40/41/42 会撞号，
    # 导致 BasicGuider.model 与 .conditioning 双双指向 SageAttention）。
    pos = ["6", 0]
    for gid, img, expr in [("43", "26", "31"), ("44", "29", "32"), ("45", "30", "33")]:
        nodes[gid] = {
            "class_type": "MiniMaxH3AddGuide",
            "inputs": {"positive": pos, "latent": ["6", 1],
                       "frame_idx": [expr, 1],
                       "vae": ["3", 0], "audio_vae": ["4", 0],
                       "image": [img, 0]},
            "_meta": {"title": "H3 Keyframe Guide %s" % gid[-1]}}
        pos = [gid, 0]

    model, spd = speed_chain()
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": pos},
                   "_meta": {"title": "H3 Guider"}}
    # 导演台官方取值：参考密集场景 res_multistep 优于 euler
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "res_multistep"},
                   "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "simple",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 Multiframe"))
    return nodes


# ---------------------------------------------------------------- 工作流 7
# Fun ControlNet 姿态控制（整合自导演台蓝图 Video to Video (MiniMax H3 Fun ControlNet Union)）
#
# 用参考视频的姿态/动作驱动生成，漫剧里适合「让角色按指定动作表演」。
# 模型补丁已在本机：models/model_patches/minimax_h3_fun_controlnet_union{,_2.0}_pruned_int8_convrot.safetensors
def wf_fun_controlnet():
    nodes = {}
    nodes.update(base_models(unet=UNET_R2V, tag=" (FunControlNet)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["50"] = {"class_type": "ModelPatchLoader",
                   "inputs": {"name": "minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors"},
                   "_meta": {"title": "H3 Fun ControlNet Patch"}}
    nodes["51"] = {"class_type": "MiniMaxH3FunControlNetApply",
                   "inputs": {"model": ["1", 0], "model_patch": ["50", 0],
                              "vae": ["3", 0],
                              "control_video": ["53", 0],
                              "strength": 1.0, "start_percent": 0.0, "end_percent": 1.0},
                   "_meta": {"title": "H3 Fun ControlNet Apply"}}
    nodes["52"] = {"class_type": "LoadVideo",
                   "inputs": {"file": "M1_开场_00005_.mp4"},
                   "_meta": {"title": "H3mise Control Video"}}
    nodes["53"] = {"class_type": "GetVideoComponents",
                   "inputs": {"video": ["52", 0]},
                   "_meta": {"title": "H3 Control Video Frames"}}
    # 用参考视频的帧驱动姿态，身份参考图锁定角色形象
    nodes["54"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Identity Ref"}}

    nodes["6"] = {
        "class_type": "MiniMaxH3ReferenceToVideo",
        "inputs": {"clip": ["2", 0],
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "prompt": "cinematic shot, film grain, follow the motion of the reference video",
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
                   "ref_image_size": "match",
                   "ref_images.ref_image_0": ["54", 0]},
        "_meta": {"title": "H3mise Prompt"}}

    # ControlNet 必须排在TeaCache 之前，且此链**禁用 TeaCache**。
    # 原因（实测报错 'layout'，源码为据）：
    #   nodes_minimax_h3.py L509 FunControlNet 的 after_block 强依赖 args["layout"]
    #     （并使用 args["layout"].audio_pos）。
    #   ComfyUI-DaSiWa-Nodes/nodes/nodes_minimax_h3_cache.py L199 构造的 args 只有
    #     img / t_emb / mod_segments / rope_freqs / transformer_options，**没有 layout**。
    #   两者叠加必然 KeyError: 'layout'，属结构性不兼容，不能靠参数规避。
    # 因此本链保留 LoRA + SageAttention，关闭 TeaCache。
    model, spd = speed_chain(model_src="51", tea=False)
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["6", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "res_multistep"},
                   "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "beta",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 FunControlNet"))
    return nodes


# ---------------------------------------------------------------- 工作流 8
# 统一链（Hybrid）：ReferenceToVideo + frame_idx=0 的 AddGuide
#
# 目的：解决 H3Mise 的模式推断限制。
#   comfyui-profile.ts L114-123 inferComfyUiModes(inputs) 完全由 inputs 推断：
#     t2va  <- prompt
#     i2va  <- firstFrame
#     l2va  <- lastFrame
#     fl2va <- firstFrame + lastFrame
#     ref2va<- refImages[0]
#   参考文档「模式 = 绑了哪些输入」，因此想让一条链支持多种模式，
#   就要把 firstFrame / lastFrame 都绑上。
#
# 但 ReferenceToVideo **没有** first_frame / last_frame 槽位，无法直接绑定。
# 解法：用一个 frame_idx=0 的 AddGuide 承担「首帧锚定」。
#   官方节点描述明确写："Anchor an image ... at any frame ... Chain several nodes
#   to anchor several frames."（comfy_extras/nodes_minimax_h3.py L175）
#   frame_idx=0 即锚定第 0 帧，语义等价于 I2VA 的 first_frame。
#
# 这样 inputs 里同时有 firstFrame / lastFrame / refImages，
# 服务端即可推断出 t2va + i2va + l2va + fl2va + ref2va 五种模式。
def wf_hybrid():
    nodes = {}
    nodes.update(base_models(unet=UNET_R2V, tag=" (Hybrid)"))

    nodes.update(aspect_dims())   # width/height 由同一开关成对控制
    nodes["22"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 1"}}
    nodes["23"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 2"}}
    nodes["24"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 3"}}
    nodes["25"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 4"}}
    nodes["29"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise First Frame"}}
    nodes["30"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Last Frame"}}

    nodes["6"] = {
        "class_type": "MiniMaxH3ReferenceToVideo",
        "inputs": {"clip": ["2", 0],
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "prompt": ("<image_1> controls identity, <image_2> controls style. "
                              "cinematic shot, film grain"),
                   "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
                   "ref_image_size": "match",
                   "ref_images.ref_image_0": ["22", 0],
                   "ref_images.ref_image_1": ["23", 0],
                   "ref_images.ref_image_2": ["24", 0],
                   "ref_images.ref_image_3": ["25", 0]},
        "_meta": {"title": "H3mise Prompt"}}

    # 首帧锚定（等价 I2VA first_frame）
    nodes["31"] = {
        "class_type": "MiniMaxH3AddGuide",
        "inputs": {"positive": ["6", 0], "latent": ["6", 1],
                   "frame_idx": 0,
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "image": ["29", 0]},
        "_meta": {"title": "H3 First Frame Guide"}}

    # 尾帧锚定（等价 L2VA last_frame）。frame_idx=-1 = 从末尾计数，
    # 对应 l2va；与首帧同时存在即等价 fl2va。
    nodes["32"] = {
        "class_type": "MiniMaxH3AddGuide",
        "inputs": {"positive": ["31", 0], "latent": ["6", 1],
                   "frame_idx": -1,
                   "vae": ["3", 0], "audio_vae": ["4", 0],
                   "image": ["30", 0]},
        "_meta": {"title": "H3 Last Frame Guide"}}

    model, spd = speed_chain()
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["32", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "res_multistep"},
                   "_meta": {"title": "H3 Sampler Select"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "beta",
                              "steps": 20, "denoise": 1},
                   "_meta": {"title": "H3 Mise Steps"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler"}}

    nodes.update(audio_video_tail("14", model, "H3 Hybrid"))
    return nodes


def wf_ref2va_prod():
    """生产链：ref2va + 2 参考槽 + 无 TeaCache。

    与 wf_ref2va 的差异（依据 job-053 实测）：
      1. 参考槽 4 -> 2：参考图 token 每步参与 attention，是耗时主因
      2. 关闭 TeaCache：多参考图下 threshold=0.3 会造成「16-17 步免费、
         18 步 25 分钟」的补偿式重算，排期不可预测
      3. 保留 SageAttention：真加速，不依赖步数复用

    预期耗时（768x1344 + 2 真实参考图）：20~30 分钟量级
    """
    nodes = {}
    nodes.update(base_models(unet=UNET_R2V, tag=" (R2V Prod)"))
    nodes.update(aspect_dims())

    # 只保留 2 个参考槽：identity（角色）+ environment（场景）
    nodes["22"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 1"}}
    nodes["23"] = {"class_type": "LoadImage",
                   "inputs": {"image": "placeholder.png"},
                   "_meta": {"title": "H3mise Ref Image 2"}}

    nodes["6"] = {
        "class_type": "MiniMaxH3ReferenceToVideo",
        "inputs": {
            "clip": ["2", 0], "vae": ["3", 0],
            "prompt": "cinematic shot, volumetric light, film grain",
            "width": ["91", 0], "height": ["92", 0], "length": LENGTH,
            "ref_image_size": "match",
            "ref_images.ref_image_0": ["22", 0],
            "ref_images.ref_image_1": ["23", 0],
        },
        "_meta": {"title": "H3mise Prompt"}}

    # 加速链：LoRA + Sage（tea=False）
    model, spd = speed_chain(tea=False)
    nodes.update(spd)

    nodes["10"] = {"class_type": "RandomNoise",
                   "inputs": {"noise_seed": SEED}, "_meta": {"title": "H3 Noise"}}
    nodes["11"] = {"class_type": "BasicGuider",
                   "inputs": {"model": [model, 0], "conditioning": ["6", 0]},
                   "_meta": {"title": "H3 Guider"}}
    nodes["12"] = {"class_type": "KSamplerSelect",
                   "inputs": {"sampler_name": "res_multistep"},
                   "_meta": {"title": "H3 Sampler"}}
    nodes["13"] = {"class_type": "BasicScheduler",
                   "inputs": {"model": [model, 0], "scheduler": "beta",
                              "steps": 20, "denoise": 1.0},
                   "_meta": {"title": "H3 Scheduler"}}
    nodes["14"] = {"class_type": "SamplerCustomAdvanced",
                   "inputs": {"noise": ["10", 0], "guider": ["11", 0],
                              "sampler": ["12", 0], "sigmas": ["13", 0],
                              "latent_image": ["6", 1]},
                   "_meta": {"title": "H3 Sampler Exec"}}

    nodes.update(audio_video_tail("14", model, "H3 R2V Prod"))
    return nodes


TARGETS = [
    ("wf_timeline_api.md", wf_timeline),
    ("wf_tiled_api.md", lambda: wf_tiled(with_lora=False)),
    ("wf_tiled_lora_api.md", lambda: wf_tiled(with_lora=True)),
    ("wf_i2va_audio_api.md", wf_i2va_audio),
    ("wf_ref2va_api.md", wf_ref2va),
    ("wf_ref2va_prod_api.md", wf_ref2va_prod),
    ("wf_multiframe_api.md", wf_multiframe),
    ("wf_fun_controlnet_api.md", wf_fun_controlnet),
    ("wf_hybrid_api.md", wf_hybrid),
]



def main():
    written = []
    for fname, fn in TARGETS:
        nodes = fn()
        path = os.path.join(OUT_DIR, fname)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(nodes, f, ensure_ascii=False, indent=2)
        written.append((fname, len(nodes)))
        print("写入 %-28s 节点数=%d" % (fname, len(nodes)))
    return written


if __name__ == "__main__":
    main()
