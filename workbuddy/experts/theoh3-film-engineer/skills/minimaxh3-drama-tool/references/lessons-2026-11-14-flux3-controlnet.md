# 2026-11-14 实战沉淀：FLUX 3 全链路 + Qwen ControlNet 骨架导航 + 能力 LoRA

> 本次会话（479.2K）从「下不动一个模型」到「把 FLUX 3 接进 THEOH3 生产主链 + 给 Qwen 补上骨架导航/能力 LoRA」的完整工程记录。分四块：① FLUX 3 全链路 ② Qwen ControlNet ③ P1/P2 能力 LoRA ④ 运维/镜像/训练环境。

---

## 一、FLUX 3 Image Klein 全链路

### 1.1 下载源：HF 被墙，ModelScope 是国内唯一顺路

- **HF（huggingface.co）直接打不开**；`hf-mirror.com` 能列文件但下 gated 权重仍受限（匿名 403）。
- **正解：ModelScope（魔搭，阿里国内直连）**。`black-forest-labs/flux-3-image-klein-comfy` 仓库有完整镜像。
- SDK 用法：
  ```python
  from modelscope import snapshot_download
  snapshot_download('black-forest-labs/flux-3-image-klein-comfy',
      allow_patterns=[...], local_dir='ComfyUI目录/ComfyUI/models')
  ```
- **许可**：FLUX Kommunity License v1.0——个人/公司（含关联方）年收入 <500 万美元可免费商用；非商用/科研/自用无限制；**只能卖「生成的图」，不能二次分发权重或微调版**。文本编码器 `Qwen3-VL-4B-Instruct` 单独走 Apache-2.0，与主模型分算。
- **定位**：FLUX 3 = 可商用的备用图片底模（画风/氛围/封面），**替代上一代 FLUX.2 klein 4B（Apache 2.0，已卸载）**，不是 Qwen-Image 2.1 的替代品。

### 1.2 版本选择：int8 是 24GB 卡的唯一正解，BF16 必 OOM

| 版本 | 扩散模型 | 文本编码器 | upsampler | 峰值显存 | 24GB 判定 |
|---|---|---|---|---|---|
| BF16 | 11.1GB | 8.88GB | 6.72GB | ~27GB | ❌ OOM（--reserve-vram 2.0 后可用 ~22GB） |
| **int8** | **5.83GB** | **4.86GB** | **6.72GB** | **~17.75GB** | ✅ 稳 |

- 落盘文件（`ComfyUI目录\ComfyUI\models\`）：
  - `diffusion_models/flux3-image-klein-int8-convrot.safetensors`（5.43 GiB）
  - `text_encoders/qwen3vl_4b_int8_convrot.safetensors`（4.52 GiB）
  - `text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors`（6.26 GiB）
  - `workflows/` 下 3 个官方 int8 模板（t2i / i2i / mi2i）
- `flux2-vae.safetensors` 是 FLUX 3 与 FLUX.2 共用的 VAE（336211292 字节），**FLUX.2 卸载时绝不能删它**。

### 1.3 正确接线（验活实测，照抄别改）

```
UNETLoader(flux3-image-klein-int8-convrot)
  → ModelSamplingFlux(max_shift=2.77259, base_shift=2.77259 = ln16)
  → KSampler(16步, cfg=1.0, euler/simple)
CLIPLoader(type="flux3", qwen3vl_4b_int8_convrot) → CLIPTextEncode
EmptyFlux2LatentImage(1024²) → KSampler → VAEDecode(flux2-vae) → SaveImage
```

- ComfyUI 需 ≥0.41.3（本机 0.43.0 原生支持）；CLIPLoader 有 `flux3` type。
- 官方 workflow 是 **subgraph（Nodes 2.0）格式**，API 直提需展开，或直接用上面这条简化链。

### 1.4 ⚠️ 中文 prompt 花屏：根因是主 TE 不编码中文

- **根因**：FLUX 3 主 TE（`qwen3vl_4b_int8_convrot`）对**中文直接编码会花屏**。官方链路是「prompt → TextGenerate(qwen3.5_9b upsampler 扩写成英文) → 主 TE」。
- **官方 upsampler 不可用**：qwen3.5_9b 的 TextGenerate 节点在 24GB 卡上 offload 后极慢（实测 6 分钟+/张），max_length 3584→512 没用（是 offload 不是 token 数）。
- **最终方案**：检测 prompt 含中文就用本机 **Ollama Nemotron（4B 激活）** 翻译扩写成英文详细描述再进主 TE；英文 prompt 直接透传（16s）。
- 效果：中文 34.9s（翻译冷启动 ~18s + 出图 16s）无花屏；英文不受影响。

### 1.5 i2i 机制：ReferenceMultiLatent 锁身份不锁动作

- FLUX 3 的 i2i 走 `LoadImage(底图) → ReferenceMultiLatent(images, vae, positive) → KSampler`，是**从空 latent 重画**（参考图当条件），与 Qwen 的 denoise 保形是两码事。
- **单图 i2i 会丢精细动作**（实测「扶剑」丢了，双手空垂）。
- **多参考图锁脸比单图强一档**：喂 3 张定妆图（正/侧/背），`images: [["r0",0],["r1",0],["r2",0]]`，实测锁住造型 + 锁住扶剑动作。
- ReferenceMultiLatent 的 `images` 是 AUTOGROW（prefix "image"，max 100），多图直接传引用数组即可；`resolution: "keep resolution"`（用 "resize" 要带 megapixels 子参数，格式绕）。

### 1.6 LoRA：base 训练 → distilled 加载，LoraLoaderModelOnly

- **社区标准做法**：`train on Base, run on distilled checkpoint`——在 `flux3-image-klein-base` 上训 LoRA（ai-toolkit `arch: flux3`），加载到 distilled（int8）版推理。
- FLUX 3 是单 UNET 无 CLIP，挂 LoRA 用 **`LoraLoaderModelOnly`**（不是 LoraLoader），挂在 Model 链。
- FLUX.2 的 LoRA **不能复用**（架构变了：per-mode early blocks + 不同 text encoder tap），必须 base 版重训。
- 验活：ausboss 的 Consistency LoRA（161MB，rank 32，`diffusion_model.content_mode_blocks` 前缀）挂 distilled 出图成功 → 链路通。
- 训练依赖 ai-toolkit 全套在 `工作区\ai-toolkit-venv`（torch 2.11.0+cu128 已验 GPU）。

---

## 二、Qwen-Image ControlNet 骨架导航（治复杂姿势人体崩坏）

### 2.1 两个本机环境约束（社区通用建议在本机不成立）

1. **`qwen_image_controlnet_union`（InstantX，controlnet 目录）本机用不了**：它是 CONTROL_NET 格式，本机**没有 Qwen 应用节点**（`QwenImageDiffsynthControlnet` 只收 MODEL_PATCH）。→ 改用 **`qwen_image_2.1_fun_controlnet_union_int8_convrot`（Fun union，model_patches，MODEL_PATCH 格式）**。
2. **`DWPreprocessor` 本机跑不了**：缺 DWPose 模型（yolox/dw-ll），HF 被墙下不了。→ 改用 **`OpenposePreprocessor`**（本机有 body_pose_model.pth + hand_pose_model.pth）。

### 2.2 正确接线（参考 gen_real_rz_v7_cnet.py 已验证）

```
LoadImage(参考图)
  → OpenposePreprocessor(提取 17 点骨架)
  → ModelPatchLoader(fun_controlnet_union, MODEL_PATCH)
  → QwenImageDiffsynthControlnet(model, model_patch, vae, image=骨架, strength)
  → ModelSamplingAuraFlow → KSampler
```

- 插在 UNET（或 LoRA）之后。**不是标准 SD 的 ControlNetLoader/ControlNetApply**——ControlNetApply 作用在 conditioning 上，本机没有 Qwen 的 CONTROL_NET 应用节点。
- 引擎层：`qwen_image.gen_image(..., pose_image=参考图路径, cnet_strength=1.0)`。
- 验活：明代武将定妆图做骨架 → 出图站姿扶剑无崩坏（242.9s，Qwen 50 步正常耗时）。轻微左右不锁定属可接受范围。

---

## 三、P1/P2 能力 LoRA 接入（多角度 / 角色一致性 / 加速）

### 3.1 能力 LoRA 清单（`qwen_image.py` 的 QWEN_CAPABILITY_LORAS）

| 类别 | LoRA | 用途 |
|---|---|---|
| 多角度 | `qwen21_character/qwen21_multiple_angles_v2` | 角色多角度一致性 |
| 角色一致性 | `Anime_consistency` / `Anything2RealCharacters` | 角色锁脸 |
| 加速 | `qwen21_speed/qwen_image_2.1_turbo_8step` / `turbo_lora_official` | 出图提速 |

### 3.2 ⚠️ 关键坑：ComfyUI lora_name 子目录用反斜杠

- LoraLoader 的 `lora_name` 枚举里**子目录 LoRA 用反斜杠 `\`**（`qwen21_character\xxx.safetensors`），传正斜杠 `/` 会 HTTP 400。
- 修法：`build_t2i`/`build_i2i` 里 `str(lora).replace("/", "\\")`。

### 3.3 加速 LoRA 注意

- turbo_8step 配默认 50 步只是"能用"（轻微加速 ~168s），**理想配 steps=8 才能快到 ~30s**；要真正提速需给 gen_image 加 steps 透传。

---

## 四、运维 / 镜像 / 训练环境（本次新踩的坑）

### 4.1 torch 装 CUDA 版三个坑（ai-toolkit 训练环境）

1. 阿里云 `pytorch-wheels/cu128` **不是标准 simple index**（返回门户页），uv 解析失败会回退装 CPU 版。
2. 必须用官方源 `download.pytorch.org/whl/cu128`（实测国内可达）。
3. 必须加 `--index-strategy unsafe-best-match`，否则 uv 默认"先到先得"只看清华的 CPU torch。
4. 版本锁 `2.11.0+cu128`（与 ComfyUI venv 一致）。验证：`torch.cuda.is_available() == True`。

### 4.2 ai-toolkit 安装两个坑

1. `uv venv` 建的 venv **默认无 pip** → 改全程 `uv pip install`。
2. GitHub tar.gz 解压 symlink 报 `Operation not permitted` → diffusers 改 `git+gh-proxy` 协议直装。
3. 训练依赖里 `pytorch-fid`/`lpips`/`scipy`/`librosa` 是评估/音频包，训练 FLUX 3 图像 LoRA 用不到，numpy 1.26.4 在 Python 3.13 无预编译 wheel 会编译失败——**把它们踢出核心清单**。

### 4.3 本机 LLM：Nemotron 3.5 Bolt e4b 替代 Ollama 27B

- `nemotron-3.5-bolt:e4b`（7.9GB，~10GB 显存）替代旧的 qwen38-27b（16.5GB）+ qwen3-vl:30b（19.3GB），轻一半。
- 冷启动 57s，热启动 0.11s；与 ComfyUI 会抢显存（ComfyUI 满载时只抢到 1.25GB 仍能出字）。
- **纪律**：用完 `ollama stop`，别与出图同时满载。
- 用途：FLUX 3 中文 prompt 翻译 + 写剧本/改分镜提示词/视觉 QC。

### 4.4 小云雀角色库（9081 张参考图）

- `ComfyUI目录\ComfyUI\input\xiaoyunque_roles\` 共 9081 张（立绘 7156/三视图 648/特写 640/表情 637；现代 5382/古代 1512/架空 1023/科幻 620/近代 480）。
- 索引 `项目目录\xiaoyunque_lib.py` + `07_参考库\xiaoyunque_library.json`。
- **实测能直接喂 FLUX 3 多参考锁脸**（战国大名立绘做参考改背景保造型）。PNG 元数据被剥离，无法确认是否 FLUX3 出品，但不影响当参考图。

### 4.5 图片裂开（前端 404）教训

- 各引擎返回给前端的 url 必须是导演台 8099 能服务的端点（`/api/staging_img` / `asset_img` / `media` / `ref_img`），**不能直接透传 ComfyUI 8189 的 `/view` url**（8099 没有 `/view` 端点 → 404 → 裂图）。
- 修法：出图后把产物复制进 `cache/staging/`，返回 `/api/staging_img?file=...`。

### 4.6 全链路核查方法（磁盘资产 vs 生产接线）

- 判"下载了但没接线"：列 `models/**/*.safetensors` 的 basename → grep 生产主链引擎文件（asset_studio/qwen_image/flux3_image/zimage/render_engine/director_web 等）→ 找出只被历史脚本/枚举引用、生产主链未引用的。
- **LoRA 目录是资产池**：代码用 `lora_exists()` 扫目录按参数传名，文件名不进源码是正常的，不能按"零引用"删（会砍光可选资产）。
- 删资产前做 import 闭包 + 活跃模板 + 项目库 + object_info 多源交叉；动态 import 也算活引用。
