---
name: minimaxh3-drama-tool
version: "1.12.21"
display_name: H3短剧批量出片工具包
display_name_en: H3 Short-Drama Batch Production Toolkit
description: "在本地 ComfyUI 上用 MiniMax H3（W6A8 量化）批量生产短剧/漫剧成片的工程化实战：显存安全线与 snap17 帧对齐、五段式提示词与 T2VA/I2VA/L2VA/FL2VA 四模式路由、LoRA 人物一致性、Qwen-Image 2.1 出图、六维程序化审计与逐片验收、单件重跑与音画分层混流。当用户要求「H3 批量出片 / 排分镜表 / 出短剧成片 / 修显存 OOM / 审计成片 / 保持角色一致性 / 复刻本机出片提示词」时使用。"
description_zh: "在 ComfyUI 上用 MiniMax H3 批量出短剧/漫剧成片：显存安全线、snap17 帧对齐、五段式提示词与四模式路由、人物一致性 LoRA、Qwen-Image 2.1 出图、六维审计与逐片验收、单件重跑、音画混流。"
description_en: "Engineering playbook for batch-producing short-drama and comic episodes with MiniMax H3 on ComfyUI: VRAM safety lines, snap17 frame alignment, five-part prompt structure with four-mode routing, character-consistency LoRA, Qwen-Image 2.1 stills, six-dimension auditing, per-take reruns and AV mixing."
examples_zh:
  - "用 H3 把这个 28 镜的分镜表批量出成竖屏短剧，跑完给我逐镜审计报告"
  - "这批成片有换脸和重复帧问题，帮我排查并只重跑有问题的镜头"
  - "显存只有 24GB，帮我按安全线定帧数与画幅，先跑单镜试片再开批量"
examples_en:
  - "Batch-render this 28-shot storyboard into vertical short-drama clips with H3, then audit every take"
  - "Some shots have face swaps and duplicate frames - find them and rerun only the broken ones"
  - "Only 24GB VRAM: pick frame count and aspect per the safety line, run one test shot before batching"
author: theoH3
agent_created: true
category: "video"
allowed-tools: "Bash,Read,Write,Glob,Grep"
user-invocable: true
---

# H3 短剧工具：批量出片工程化

> 定位：**批量生产的工程化层**。提示词结构见 `h3-prompt-structure`，工作流搭建见
> `comfyui-four-workflow-pipeline`，本技能只解决"一次跑几十片不炸、出了能验收"。

## 0. 先读这一条：单轨原则

H3 只维护**一套逻辑**。历史上出现过 `wf_h3_opt.py` 与 `wf_h3_anime.py` 双轨，
参数漂移、bug 修一半，本质是"同一模型两套规格"。**出现第二个 H3 入口文件就是错的**，
把它合并回唯一入口并删除。

## 0.1 开工前置：先探活，再动手（新机 / 沙箱 / 换环境必读）

本技能的操作对象是**本地 ComfyUI（默认 8189）+ theoH3 栈**。目录、端口、显存每台机器都不同，
**不要照抄本文任何具体路径 / 端口 / 显存值**，先探活再决策：

1. **探 ComfyUI**：`curl -s -m 6 http://127.0.0.1:8189/system_stats`
   - 返回 JSON → 环境在，按 §1~§8 正常执行。
   - 连不上 / 超时 → **不要反复重试、不要改环境**，进第 2 步。
2. **环境不可达时的正确行为（重要）**：
   - **不硬跑出片命令**（只会拿到一堆连接错误、白烧上下文）。
   - **先给用户一份环境检查清单**：ComfyUI 是否启动 / 端口是否 8189 / 模型文件是否就位 / 显存多少 / 项目目录在哪。
   - **把可离线完成的部分先做完**：分镜表、五段式提示词、参数建议（帧数 17k+5、画幅 32 倍数）、
     审计方案、重跑清单 —— 这些都不依赖 ComfyUI，先交付。
   - 明确告知：出片 / 审计 / 混流需环境就绪后执行；需要装机时引导走 `h3-env-setup`。
3. **探导演台（可选）**：`curl -s -o /dev/null -w "%{http_code}" -m 6 http://127.0.0.1:8099/`
   - 200 → 编排层在线；非 200 → 只用 ComfyUI 直连，**不要假设导演台存在**。
4. **探显存**：`nvidia-smi --query-gpu=memory.total,memory.free --format=csv`
   - 拿不到 → 按「未知显存」处理：先跑最低档（短时长 / 低分辨率），或直接问用户。

> 底线：**环境是前置条件，不是本技能能替你装的**。环境缺失时交付「能交付的部分 + 检查清单」，
> 而不是报错退出 —— 这是本技能在任意机器上「能跑起来」的最小要求。

## 0.2 ★ 定版（**本机 RTX 5080 / 16GB**，先读这 6 条再开工）

> ⚠️ **2026-12-04 修正文档漂移**：本节原写「24GB / 160W」是旧机（5090 Laptop）残留，
> 本周因此误判 3 次。本机实测 **16303 MiB / 360W / 31.3GB RAM**，
> 硬件参数一律先跑 `scripts/preflight.py` 核对，**不要照抄本节任何 GB 数字**。
> 完整版：`references/lessons-2026-11-19-final896-and-grey-bg.md`（39 次蓝屏换来的边界）。
> 这 6 条与本文后面任何旧数字冲突时，**以本节为准**。

| # | 定版 | 一句话原因 |
|---|---|---|
| 1 | **成片 `final896` = 896×512 / 124 帧 / 20 步 / 带音轨**；抽卡 `t8` = 640×352 / 8 步 | **1280×736 与 1344×768 均已退役**：崩溃点在模型加载/卸载边界，画布越大命中率越高 |
| 2 | 参考图 **≤2 张、长边 ≤768、`ref_image_size=match`**；截断优先 **桥接帧 > 场景 > 角色 > 道具** | 3 张必崩；丢掉场景图 ⇒ 人物站在棚拍灰底里 |
| 3 | **禁止拼版对照图** | H3 会把 2×2 拼版当画面，直接渲出四宫格（连标签都画） |
| 4 | **中近景（M/MCU/CU/ECU）必须走「动作关键帧 → i2v 首帧」** | 角色立绘的棚拍灰底会被 H3 当场景；全片 46% 镜头吃这个亏 |
| 5 | **每开机会话 3 镜**（`--no-lora` 实测 4，第 5 镜崩）；**只有重启系统有效** | 重启 ComfyUI 不重置 GPU，只是多一次装卸 |
| 6 | 交付：**先 1080p（`increase`+`crop`）→ 再混 BGM**；`--disable-dynamic-vram` 不许去掉 | 顺序反了配乐会丢；aimdo 动态显存是 0x133 根因 |

**判读崩溃**：`nvlddmkm` 事件 153（TDR）→ SSD 上 1~2 分钟转 BSOD `0x133 (1, 0x1e00, …, 53c8)`。
**判读"真跑了没"**：看耗时，不看 `status=success`（同名素材会被 workflow 文本缓存静默忽略）。

## 0.5 工作流选择矩阵（开工第一问）

本技能默认按**本地 W6A8**写（§1–§3 的显存安全线 / snap17 / 32 倍数）。
但本机 H3 出片有**三套后端**，且视频/图片/音频/配音**四类资源各自可选工作流**，
参数体系完全不同，**开工前必须先逐类选定**，否则整批规格都会带偏：

| 资源类 | 可选工作流（本机实测） | 推荐（用户当前） |
|---|---|---|
| 视频 | ① 本地 MiniMax H3 (W6A8, ComfyUI:8189) · ② 本地 theoH3 导演台 :8099 · ③ 云端 ComfyCloudMiniMaxH3 | ★ 本地 MiniMax H3 |
| 图片 | ① Qwen-Image 2.1 本地 · ② Qwen-Image API · ③ Seedream | ★ Qwen-Image 2.1 本地 |
| 音频 | ① YuE2 · ② ACE-Step 1.5 · ③ MiniMax Music 3 · ④ Sonilo | ★ YuE2 |
| 配音 | ① FishAudio · ② ElevenLabs | ★ FishAudio |

**探查（开工前跑一次，别照抄记忆）**：
```bash
curl -s --max-time 15 http://127.0.0.1:8189/object_info \
  | python -c "import sys,json;d=json.load(sys.stdin);k=list(d);print('VIDEO',[x for x in k if 'H3' in x.upper()]);print('IMG',[x for x in k if 'QWEN' in x.upper()]);print('AUDIO',[x for x in k if any(t in x.upper() for t in ['YUE','ACE','MUSIC','SONILO'])]);print('VOICE',[x for x in k if any(t in x.upper() for t in ['FISHAUDIO','ELEVEN'])])"
curl -s -o /dev/null -w "%{http_code}" --max-time 6 http://127.0.0.1:8099/   # theoH3 导演台（旧 H3Mise:4789 已于 2026-10-30 卸载）
```
- 出现 `ComfyCloudMiniMaxH3*` → 云端可用；出现本地 `MiniMaxH3*` → 本地可用；两者都在 → **问用户选哪个**。
- 选定后端后，整条规格、prompt 图、验收口径都跟着走对应列。切换后端 = 重新定规格，不要在一批里混用。
- **单轨原则（见 §0）在每类内部依然有效**：同一类别不要同时跑两套入口（如视频既走本地 H3 又走 H3Mise 同一批）。

完整矩阵、各工作流参数要点与一致性接线见 `@references/h3-workflow-matrix.md`；
云端 ComfyCloud 真值（480p/720p、5–15s、24fps）见 `@references/h3-backend-cloud.md`。

## 1. 硬件前提（W6A8，不是 FP8）

### 1.0 参考实测配置（24GB 独显 + 64GB 内存，ComfyUI 0.38.0 日志）

| 项 | 实测值 |
|---|---|
| GPU | RTX 5090 Laptop，**Total VRAM 24463 MB（23.9 GB）** |
| 初始可用显存 | 24GB 显存，实时探测门禁 22.0GB / SAFE 21.51GB |
| RAM | **63.4 GB** |
| CPU | Intel Core Ultra 9 275HX |
| H3 主模型 | `15240MB Staged`（dynamic VRAM loading） |
| qwen3vl 文本编码器 | `14956MB Staged` |
| VideoVAE / AudioVAE | `2677MB` / `576MB` Staged |

**结论：配置适合跑 H3，但有三个必须守住的约束**（详见 §1.1–1.3）。

### 1.0.1 启动参数：缺一个就会 OOM

ComfyUI 启动脚本（如 `start_comfyui.bat`）按以下参数配好：
```bat
set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
python main.py --listen 127.0.0.1 --port 8189 ^
  --reserve-vram 0.8 --bf16-unet --enable-assets --disable-comfy-compiler
```

| 参数 | 为什么必须有 |
|------|-------------|
| `--reserve-vram 0.8` | 2026-10-21 从 1.5 下调。【16GB 旧机算式】H3 主模型 15240MB vs 显存 15890MB 余量仅 650MB（新机 24GB 余量约 8GB），预留过多反而把动态加载逼到 offload。**以本机 `start_comfyui.bat` 实际值为准** |
| ~~`--cache-none`~~ | **已移除**（2026-10-21）。装了 H3-Optimizations 后需要缓存换速度，关掉只会变慢 |
| `--bf16-unet` | H3 权重是 bf16（LoRA 文件名都带 `_bf16`），强制 fp16 掉精度 |
| `--disable-comfy-compiler` | 关掉 comfy-aimdo 的 malloc_graph 预取，否则 LoRA+Cache 叠加会 stack overflow（不可恢复） |
| `--listen 127.0.0.1` | ComfyUI **默认无访问控制**，绑 `0.0.0.0` 会把出片接口暴露到局域网 |

🔴 **故意不指定 vram 模式**（依据 `--help` 原文）：
- `--highvram`："keeps them in GPU memory" → 16GB 旧卡装不下 15.24GB 的 H3，**必然 OOM**（新机 24GB 无此约束）
- `--lowvram`："Doesn't do anything if dynamic vram is enabled"
  → 本机日志明确 `prepared for dynamic VRAM loading`，**形同虚设**
- 默认 `NORMAL_VRAM` + 动态分层加载是 16GB 旧卡跑 80B 模型的正解（新机沿用，余量更充裕）

### 1.0.2 出片前必跑 preflight

```bash
python scripts/preflight.py
```
实测常抓到的两类问题：
- **可用内存不足**（致命）：qwen3vl 14.6GB + VideoVAE 2.6GB + AudioVAE 0.6GB
  最坏要 offload 约 **17.8GB**。内存不足时 ComfyUI 常表现为
  「加载到一半停住」而**不是明确报错**，很难排查。
- **显存余量吃紧（16GB 旧机）**：总量 − H3 主模型 =仅 1063MB（新机 24GB 余量约 8GB），必须靠 reserve-vram + 动态加载。

### 1.1 量化前提

| 项 | 值 | 说明 |
|---|---|---|
| 模型量化 | **W6A8** | 权重 6bit / 激活 8bit。**不是 FP8 也不是 FP16**，别按 FP8 配置显存预期 |
| 规模 | 80B | 决定必须低比特量化 |
| 显卡 | RTX 5090 Laptop 24GB | 单段显存安全线见 §3 |
| 环境变量 | `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` | 跑通高分辨率长片的必要条件 |

### 1.2 显存安全线（实测校准，勿再用旧估算）

> ⚠️ **下表是 2026-10 旧机 16GB 卡的实测基线，偏保守**。
> 新机（RTX 5090 Laptop 24GB）实测：`1248×704 / 192 帧 / 20 步 / 26 镜全通过`，
> 峰值 20.98GB；阈值一律以 `render_spec.VRAM_SAFE_GB=21.51` /
> `VRAM_ABORT_GB=22.47` 实时探测为准（`source=preflight`），
> **勿照抄下表限制新机档位**；换卡后重新 probe 单镜。

| 规格 | 像素积 | 结果 |
|---|---|---|
| 768×448 × 124 帧 | 4.27e7 | ✅ 可跑（甜点档） |
| 1376×768 × 84 帧 | 8.88e7 | ✅ 可跑 |
| 1344×768 × 124 帧 | 1.31e8 | 🟡 超安全线，有OOM 风险 |
| 1344×768 × 244 帧 | 2.52e8 | 🔴 **实测 OOM** |

日志原文：`Allocation on device 0 would exceed allowed memory` + `Got an OOM, unloading all loaded models.`

代码常量（`wf_h3.py`）：`_SAFE_LIMIT = 1.0e8`（安全）/ `_HARD_LIMIT = 1.33e8`（硬线）。
`auto_profile()` 现在会报出具体档位建议、画幅 32 倍数检查、官方 362 帧上限检查。

### 1.3 批量内存管理

- **串行**，不许并行抢显存（每片独占显存：旧机 16GB / 新机 24GB）
- **批量跑时每条之间重启 ComfyUI**，释放内存碎片
- 出片前把内存压到 70% 以下（`preflight.py` 会报大户清单）

### 1.4 插件状态（2026-10-07 恢复后）

ComfyUI 的 `_disabled_custom_nodes`（禁用插件目录）里曾有 **32 个被禁用插件**，
查证后确认**禁用原因早已消失**（历史报错的 `omegaconf`/`numba` 早已装好，
真正原因是当时 HF/GitHub 不通导致装依赖失败）。已恢复 **13 个**对 H3 有价值的：

| 插件 | 用途 |
|---|---|
| `ComfyUI-SeedVR2_VideoUpscaler` | 视频超分（顺带解决 `SEEDVR2` 目录未注册） |
| `comfyui_controlnet_aux` | 姿态/深度/边缘预处理 → 喂 Fun ControlNet |
| `ComfyUI-VideoHelperSuite` | 视频 IO 与合成 |
| `ComfyUI_IPAdapter_plus` | 首帧阶段注入角色特征 |
| `ComfyUI-KJNodes` / `efficiency-nodes` / `ComfyUI-Custom-Scripts` | 帧索引换算、蒙版、批处理 |
| `ComfyUI-Advanced-ControlNet` | ControlNet 高级控制 |
| `rgthree-comfy` / `was-node-suite-comfyui` | 上下文与工具集 |

恢复后实跑：**15 个插件全加载，0 报错**。

⚠️ **故意不恢复**：
- 汉化类 3 个（对出片无用）
- `ComfyUI-AnimateDiff-Evolved`（与 H3 冲突）
- `ComfyUI-WanVideoWrapper` / `ComfyUI-HunyuanVideoWrapper`（另需大量显存）
- `ComfyUI-SUPIR`（`omegaconf` 之外仍有依赖缺失）
- `ComfyUI-Frame-Interpolation` —— **不需要，ComfyUI 已内置**（见 §9.8）

⚠️ 恢复 `was-node-suite` 需补装 `pytz` + `color-matcher`（已装）。
venv 已配清华+阿里镜像，`pip install` 前先 `--dry-run` 确认不动torch。

⚠️ ComfyUI-Manager 启动时会有 5 处 `Traceback`——**是它拉远程 JSON 失败**
（本机 hf/github 不通），**不影响出片**，可忽略。

## 2. 两个必须硬守的规格约束

### 2.1 帧数必须落在 17k+5

H3 的帧数**不是任意整数**。且实际时长按 `(N-1)/fps` 计，不是 `N/fps`。

```python
def snap17(n):
    """必须向上取整（节点内部会自己上取整）"""
    n = int(n)
    if n <= 5: return 5
    return int(math.ceil((n - 5) / 17.0)) * 17 + 5

def frames_for_sec(sec, fps=24):
    return snap17(int(round(float(sec) * fps)) + 1)

def sec_for_frames(n, fps=24):
    return max(0.0, (snap17(n) - 1) / float(fps))
```

**统一从"秒"反推帧数**，不要直接传帧数。历史上"提示词写 5 秒、实际出 5.6 秒"就是
调用方传帧数、提示词另写秒数，两边各算各的。

固有正偏差（snap17 向上取整的代价，**不是 bug**）：
`4s→4.42s`、`7s→7.33s`、`8s→8.26s`、`15s→15.55s`。报告里别把它当异常。

**分段时不要逐段 snap17**：先算总帧数一次对齐，再均分到各段。逐段对齐会让
8 秒膨胀到 9.38 秒（每段都向上取整，误差累加）。

### 2.2 画幅边长必须是 32 的倍数

模型 `pack_video` 做 `reshape(b,c,t,pt,h,ph,w,pw)` 的 patch 2×2 打包，
要求 latent 宽高（像素/16）为偶数 ⇒ **像素边长必须 32 的倍数**。

踩过的坑：`1360×768` → 宽latent **85**（奇数）→ `SamplerCustomAdvanced` 直接崩：

```
shape '[1, 24, 1, 1, 24, 2, 42, 2]' is invalid for input of size 97920
```

官方 768p 档原生值就是 **1376×768**（宽 latent 86 为偶数）。

顺带：`768×448` 宽高比 1.7143，偏离真 16:9 达 3.6%，会改变构图留白；
竖屏 `768×1344` 偏离 9:16 达 1.6%。**用 `fit_aspect` 校正，别手写尺寸。**

```python
def fit_aspect(w, h, multiple=32):
    """保持短边不变，长边按官方比例重算。短边是显存瓶颈，保住它不改变开销档位。"""
```

## 3. 显存安全线与自动分段

```python
_BASE_PIXEL_FRAME = 800 * 448 * 124   # 甜点基线 ≈ 4.44e7
_SAFE_LIMIT     = 3.0 * _BASE_PIXEL_FRAME  # 单段安全上限 ≈ 1.33e8
```

判据：`像素宽 × 像素高 × 帧数 ≤ 1.33e8`。超了就降档或分段。

> ⚠️ 本节安全线**仅适用于本地 W6A8 视频工作流**。改用 H3Mise 导演台或云端 ComfyCloud 时见 §0.5 / `@references/h3-workflow-matrix.md`，约束改为云端 `resolution`/`duration` 上限。

| 档 | 尺寸 | 单段最大帧数 | 用途 |
|---|---|---|---|
| 档1 草稿 | `800×448` | 约 372 帧 | 试错 |
| 档2 均衡 | `960×544` | 约 172 帧(7.1s) | 批量主力 |
| 档3 高清 | `1376×768` | 约 84 帧(3.5s) | 精修，**必分段** |

出片后用 ffmpeg 统一 upscale 到目标分辨率（1920×1080 等）+ `unsharp` 锐化：

```python
vf = "unsharp=5:5:%s:5:5:0.0,scale=%d:%d:flags=lanczos,format=yuv420p" % (sharp, w, h)
# sharp 默认 0.3；preset slow + crf 17，音轨 aac 192k/48kHz
```

**16GB 卡最佳输出是横屏 1920×1080**：显存安全线是按像素×帧数算的，
竖屏同长边下像素数更高（约多 45%），可用帧数更少、段数更多。
要竖屏就降档到 `960×544` 起，并接受更长总时长。

提交前先跑 `auto_profile(w, h, frames)`，它返回 `{ok, cost_ratio, max_frames, advice}`，
超限直接给出可操作建议。别等采样器崩了才反应。

## 4. 步数选择：真源、加速件与 4 步实测

### 4.0 三步搞清「到底几多步」（2026-10-25 实测）

1. **真源是档位，不是模板**。渲染引擎的 `build_workflow()` 用 `render_spec` 档位的
   `steps` **覆盖**模板 `BasicScheduler.steps`（`sp.get("steps", 12)` → `ins["steps"]`）。
   **改模板步数在生产路径上不生效。** 全局临时覆盖：
   ```bash
   set THEOH3_H3_STEPS=4     # 对所有档位生效；unset 回滚
   ```
2. **`Craft.steps` 是死参数**。`providers.Craft` 有这个字段，但除 `is_empty()` 外没人读，
   传了也没用。
3. **加速件按「UNET 族 + 步数」自动归一化**（`normalize_accel_lora` → `accel_pick`）：
   ref2va/ref2v > 4 步 → `h3_community\h3_ref2va_acc_8step`；≤ 4 步 →
   `minimax_h3_ref2v_turbo_4step_v0.1`。判据只看 UNET 文件名里的族名。
   **手工直提 `POST /prompt` 会绕过归一化** —— `_test/shelter_demo.py` 就因此
   一直拿 fl2v 的 8 步件挂在 ref2va 上（不报错，只掉画质）。

| 模式 | steps | 说明 |
|---|---|---|
| T2V / I2V | **8** | 走 turbo LoRA |
| R2V / ref2va | **4** | 4-step 蒸馏件；8-step 是 FL2V 的档位，混用即掉画质 |

`pick_lora(w, steps, r2v)` 按分辨率与步数自动选 LoRA。别手工指定。

**4 步实测（16GB / 1248×704 / 6s / ref2va）**：`simple + res_multistep + 4 步 +
ref2v_turbo_4step` = **398.8s**，对照 8 步 `beta + euler + fl2v_turbo_8step` 的 666.6s，
**−40.9%**，台词 ASR 一字不差。代价：**窄造型特征易丢**（宽檐笠形盔 6 秒内退化成红圆帽），
甲/刀这类大面特征守得住。要保细节 → 回 8 步，或把镜头缩到 4 秒。

> 别把「社区 20 步」当质量基准 —— 那是**无 turbo LoRA 的原生配方**。

### 4.1 参考图必须 `ref_image_size="max"`

R2V 的 `ref_image_size` 默认值是 `"match"`——会把参考图**降到画布面积**再进DiT 条件，
产品细节（皮革纹、logo、字样）损失 60%+。**必须显式写 `"max"`**（短边上限 2048），
官方 1672×941 的参考图才能全分辨率进条件。

>通则：**默认值常常是"省显存"而不是"保质量"**。画质类参数一律显式写，别信默认。

## 4.2 复刻 h3skills 网站 skill 的补指令法

h3skills.com 的 SKILL.md **只给分镜大纲，不给可直接用的打包 prompt**。
照抄大纲出片必然缺东西，必须自己补三类最容易丢的指令：

| 类别 | 补法示例 |
|---|---|
| **产品朝向** | `the filling cap FACES THE CAMERA` |
| **构图比例** | `face occupies one third of the frame, medium shot` |
| **关键音效显式指令** | `AUDIO: the paper bag rustle must be clearly heard` |

不写死这三类，模型就会自己发挥。对白另有一坑：**H3 会吞字**（提示词写「哇」成片听成「呜」），
把对白字写得更明确、**避免弱语气字开头**。

提示词统一三段式，缺段就填 `N/A`：

```
integrated_multimodal_description: ...
overall_soundscape: ...
non_diegetic_music: ...
```

### 4.3 官方旗舰五段式（比三段式更细，优先用这个）

三段式只是**提交给 Comfy 的字段封装**；真正决定质量的是里面写什么。
官方旗舰案例（`@references/anthology-playbook.md` §3）用的是**五段式中文标签结构**：

```
【参考素材说明】@图片3：场景视觉风格（…）；@图片2：文字包装样式（…）；@图片1：人物形象（…）
                只参考指定维度，不直接复制参考图，不出现真实品牌/logo/可识别文字
【核心创意】<时长>，<画幅> <风格定位>。<核心创意与叙事目标>
【画面过程描述】
Shot 1 — <景别> / <场景定位>。场景：… 人物：… 文字：… 律动：… 硬切。
Final — <收束段落>
【整体要求补充】
▍<维度>（贯穿全片）：…
▍禁止项（贯穿全片）：…
▍环境音（贯穿全片）：…
```

**Shot 内四个固定子字段**：`场景`（指向参考图）/ `人物`（动作表演）/ `文字`（及遮挡关系）/
`律动`（如何卡音乐点）。

**两条从官方抄来的硬规则**：
- 同一要求**在每段重复并标注「贯穿全片」**——弱约束失效时的补偿机制（见 §9.2）
- 否定指令**贴在被约束句后面**（`反向——不要平稳广告式构图`），不要全堆到末尾禁止项

完整 49 条官方提示词（10 组）已归档，见配套文件表。

## 5. 批量引擎的四个必守点

### 5.1 Comfy 客户端必须全队列共享一个实例

`Comfy` 是上下文管理器。批处理里每片 `with Comfy()` 会反复加载/卸载，
既慢又吃内存。**整个队列开一个 `Comfy`**，循环内 `c.run(workflow)`。

### 5.2 别用 nohup 托管长任务

`nohup` 父进程退出会连带中断批处理。直接用后台任务，别套 nohup。

### 5.3 断点续跑

配方状态落在**项目侧的配方目录**里（与配方文件同处，不在本技能包内），每片完成即落盘一条：
`{status, secs, duration, wh, segments, mean_db, t}`。重跑时跳过 `status=="ok"` 的项。
42 片量级下这是必需品，不是优化。

### 5.4 规格预检

出片前校验：帧数合法、画幅 32 倍数、`auto_profile` 通过、占位符已清理
（官方模板残留的 `<Picture 1>` 会进 prompt）。

### 5.5 配方文件是**数组**，不是字典

配方 JSON 文件（official / community_a~d，合计 42 份）顶层是 list：

```python
data   = json.load(open(path, encoding="utf-8"))   # list，不是 dict
target = next(x for x in data if x["name"] == "suv-commercial")
```

按 skill 名索引要遍历，`d.keys()` 会抛 `AttributeError`。
官方配方字段：
`name / title_cn / mode / needs_first_frame / duration_sec / aspect / style / desc / prompt / beats / qc / source_prompt_in_doc / notes`。

## 6. 音频：削波与浑浊的根因和解法

### 6.1 削波根因

`ffmpeg alimiter` 的 **`level` 默认是 `true`**，会自动把限幅掉的电平"回放"（auto-leveling），
把峰值又推回 0dBFS。实测：`limit=0.95` 默认 → **+1.22dB**（溢出）；`level=false` → **−0.45dB**。

**必须显式 `level=false`。**

### 6.2 limit 为什么是 0.708（−3dB）

**AAC 编码会在编码端二次溢出**。实测：filter 端压到 −1.00dB 的信号，
经 `aac -b:a 192k` 编码后解码回来变成 **+0.44dB**（溢出 1.4dB）。

- 目标 −3dB → 192k 实测 **−0.80dB** ✓
- 128k → −2.08dB（更保守）

**码率越高溢出越多**，192k 按 2dB 余量预留。

### 6.3 最终 EQ 链

H3 音频 VAE 的病灶：**200–500Hz 盒音过重、2–8kHz 清晰度不足** → 听感"浑浊"。

```
highpass=f=80,
equalizer=f=250:t=q:w=3:g=-9,
equalizer=f=400:t=q:w=2:g=-8,
equalizer=f=700:t=q:w=1.5:g=-3,
equalizer=f=3000:t=q:w=2:g=7,
equalizer=f=6000:t=q:w=2:g=8,
equalizer=f=10000:t=q:w=2:g=6,
aexciter=amount=2:drive=6:blend=1:freq=5000:ceil=16000,
alimiter=limit=0.708:level=false:attack=1:release=50
```

`attack=1` 快启：H3 音效瞬态多，慢启会把首个音头削平。
音频最终规格 **AAC 48kHz 立体声**。

## 7. 全量审计（程序化 + 语义）

### 7.1 程序化六维

冻结帧 / 黑帧 / 静音 / 削波 / 频谱浑浊 / 画面动态量。
合格线：削波 0、静音断层 0、冻结 0、黑帧 0、近死画面 0；峰值约 −15.5 ~ −0.6 dB。

**审计脚本自身最容易出假阳性/假阴性**，务必自查：

- `astats` 输出正则要匹配真实格式
- stdout **和** stderr 都要看（ffmpeg 报错常在 stderr）
- ffprobe 路径要绝对路径
- 运动量算法别把短片 snap17 偏差误判为异常
- 码率/体积单位别把 KB 当 MB

### 7.2 语义抽检不可省

程序化全 A ≠ 画面没问题。每件抽 3 帧做多模态语义检查，能抓出：

- **车身文字被车门/车柱遮挡并溢出**（程序化 100% 漏）
- **字幕碎片化不成句、人物前后发色/发型跳变**（跨段身份一致性）

这两类只有看画面才能发现。**42 件全 A 时仍要抽检。**

## 8. 成片交付：清单页 + theater 全屏

### 8.1 交付目录约定

```
产物/h3skills批量/<skill>/<skill>_<画幅>.mp4     成片
产物/h3skills批量/<skill>/seg*_*.mp4             分段原件
产物/h3skills批量/清单/成片清单.html              可播放清单
```

同一目录下并存时，**用审计 JSON 里的 `name` 字段当目录名**，不要靠文件名反推。
误判过一次：把 `9:16` 写成 `9x16` 导致 9 件竖版/方形/4:3 被拉成横版。

### 8.1.1 重跑前必须先留档（`--force` 是原地覆盖）

`--force` **覆盖同名文件，不产生新文件名**。用户按"新产物"去找必然找不到，
而且旧版一旦被覆盖就再也对比不了。**重跑前先复制一份带前缀的副本**：

```
产物/h3skills批量/对比/
  【新版修复后】<skill>_<画幅>.mp4
  【旧版对照】<skill>_<画幅>.mp4      # 有 _v1preCLIP 备份的才拿得到
  以 skill 名开头、以 _新旧对比 结尾的 jpg，4 帧横拼、上下两行
  P1修复前后对比.html# 并排播放器
```

**中文文件名会让 ffmpeg 的 Duration 正则失配**（返回 None 导致抽帧静默失败），
做对比图前先 `cp` 成 ASCII 临时名再处理。

### 8.2 本地 HTTP 服务（必须，不能双击 HTML）

`present_files` 预览会把 HTML **单独复制**到 `/static-html/<hash>/`，
页面里的 `../<skill>/x.mp4` 相对路径全部断裂 → **播放器全黑**。
解法：起本地 HTTP 服务托管整个产物根目录，再把 `http://127.0.0.1:PORT/` 传给 preview。

用 `scripts/serve_range.py`（已内置 Range 支持 + 修好的 fd 管理）。
根目录放 `index.html` 做 meta refresh 跳转。

服务端三个必查项：

- 完整 GET 返回 **200**、中段 Range 返回 **206**、HEAD 返回 200
- 16 并发压测全部 206 才算稳
- **`file://` 双击打不开视频**（浏览器安全策略拦截跨目录引用），必须走 `http://127.0.0.1`

服务实现的三个坑（脚本已修）：

- `os.fdopen(fs,'rb',0)` 后又 `os.close(fs)` → **同一 fd 关两次** →
  `OSError: [Errno 9] Bad file descriptor`。用 `open(path,'rb')` 让文件对象自己关。
- 客户端拖动/切播主动断开 → `ConnectionResetError` 噪声。
  捕获 `ConnectionResetError/BrokenPipeError/socket.timeout` 静默处理。
- 必须 `protocol_version = "HTTP/1.1"`（Range 依赖 keep-alive）、`daemon_threads = True`。

### 8.3 42 个 video 不能同时预加载

`preload="metadata"` × 42 会瞬间打满带宽，结果每个都超时。正确做法见
`@references/h3-specs.md` 的「懒加载」段：`preload="none"` + `data-src` +
`IntersectionObserver`（rootMargin 300px）。

再给每张卡加状态标签 `loadstart→加载中` / `loadedmetadata→就绪 WxH · 时长` /
`error→✗ 加载失败，请确认本地服务是否在运行`，让用户一眼看出是环境问题还是页面坏了。

### 8.4 theater 全屏：绕开 iframe 的 Fullscreen API 限制

**预览面板是 iframe 内嵌**，而 Fullscreen API 在 iframe 中必须由宿主加
`allowfullscreen` 才放行，页面自身 `document.fullscreenEnabled` 为 false →
**点原生全屏按钮必然无效，这是宿主权限问题，页面侧无解。**

解法：自实现 theater 模式，纯 CSS 不调 Fullscreen API，故 iframe 内也生效。
完整 CSS + JS 见 `@references/h3-specs.md` 的「theater 模式」段。要点：

```css
body.theater .card { display:none }              /* 只留 theater-on 那张 */
body.theater .card.theater-on { position:fixed; inset:0; z-index:9999 }
body.theater .card.theater-on video { width:auto; height:100%; max-height:none; object-fit:contain }
body.theater { overflow:hidden }
```

- 入口：右下角 `⤢` 按钮 + **双击画面**；`Esc` 退出
- `wheel` 事件 `stopPropagation` 防滚动穿透
- 顶部加**诊断条**（探测 `requestFullscreen` 系列 + `window.self!==window.top`），
  直接告诉用户"iframe 内嵌，请用 ⤢ 按钮"，而不是让人猜
- 想要原生全屏：把 `http://127.0.0.1:PORT/` 复制到浏览器独立标签页打开

## 9. 单件重跑流程（修 P1 内容问题用）

内容类P1（文字遮挡、字幕碎片、人物跳变）**程序化审计检不出**，发现后要单件重跑：

```bash
# 1. 备份配方（改之前一定备份）
cp <配方文件> /tmp/<备份名>

# 2. 改配方——用精确字符串替换，不要模糊匹配
#    改完立刻回读校验：旧描述是否清除、新描述是否写入

# 3. 单件重跑（--force 覆盖 state 里的 ok 标记）
python <项目侧引擎脚本> --run <skill名> --force

# 4. 抽 3 帧做语义复检 ← 不能省，这一步才是验证修复是否生效
python <项目侧抽帧复检脚本> <镜号>
```

> 上面两个脚本与配方文件都属**项目侧**（跟渲染引擎放一起），**不在本技能包内**；
> 本包只带 `scripts/` 下的工具。看不到它们说明当前项目没装引擎，不是包缺文件。

**必须串行，一件跑完再启下一件**：每片要独占 16GB 显存，且引擎内部会
拉起 ComfyUI 子进程，并行会互相抢显存导致两片都崩。

单片耗时参考：15 秒 / 3 段 / 1024×576 ≈ **23 分钟**（每段约 450s）。

> ⚠️ 重跑会覆盖同名成片。**旧片要先改名备份**（如 `_v1preCLIP`）才能做前后对比。

### 9.1 修P1 的两类手法

| 病灶 | 正确修法 |
|---|---|
| **文字/物体被遮挡溢出** | 把该元素**移出无负空间的镜头**，而不是加"别被遮挡"这类软约束；同时给排版加**安全边距百分比** |
| **人物跨段跳变** | 换掉**高风险造型**（如侧剃短发在逐段生成时另一侧长度不受控）→ 改成齐肩中分等全段稳定造型，并在每段重申外观锚点 + 禁变声明 |

### 9.2 别把"描述"当"指令"

`fades in, holds, then fades out` 这类**描述性语言H3 不执行**，
实测文字会变成**常驻满屏字幕**。必须写硬性时间锚点：

```
only visible between 0.0s and 1.6s, completely blank before and after
```

同理 `NO text in this shot` 单独写也常常不生效，**要绑定具体时间段**。

### 9.3 质疑"重复播放凑时长"怎么验（结论常与直觉相反）

用户看到分段生成的成片，容易怀疑"几秒片段重复播放凑到 15 秒"。
**别辩解，实测三层证据**（用 `scripts/verify_repeat.py`）：

| 层 | 判据 | 真重复的表现 |
|---|---|---|
| L1 帧级 | `mpdecimate` 丢帧数 | 丢掉约 **2/3** 帧 |
| L2 冻结 | `freezedetect=n=0.001:d=0.8` | 报出 3–4 段长冻结 |
| L3 分段 | 各段视频流 MD5 | 指纹**完全相同** |

实测结论通常是**不成立**：重复帧仅 1（拼接接缝）、冻结 0 段、指纹互异。

**但用户的感知往往是对的**，成因是分段生成的固有代价，不是复制粘贴：

1. 每段末尾有 **1 帧黑场**（低于 0.8s 冻结阈值，但肉眼可见顿点），3 段 = 3 个顿点
2. 段内镜头语言高度相似，段间只有衔接没有真正连续性

要消除这种接缝感必须改工作流，二选一：

| 方案 | 做法 | 代价 |
|---|---|---|
| **A. 少分段** | 降到 `960×544`，15 秒 = 172 帧，落在安全线内**一次生成不分段** | 母版降一档，upscale 到 1080p 稍软 |
| **B. 真接缝** | 上一段**尾帧作为下一段首帧条件**，而非简单 concat | 每段多传参考图，单段耗时增加 |

### 9.4 语义问题的唯一验收手段

程序化审计检不出「文字被遮挡」「人物换人」「字幕碎片」。
**必须抽帧用多模态逐帧看**：`python scripts/extract_frames.py <成片> <输出目录> 3`。
抽帧要抽在 `(i+0.5)/n` 处避开首尾黑场，且**跨段都抽**才能发现跳变。

## 9.5 批量跑完的自检顺序

1. `auto_profile` 全过（无超限）
2. 程序化审计：削波/静音/冻结/黑帧全 0
3. 语义抽检：每件 3 帧
4. 画幅分布确认（别全是横版，竖屏/方形需求要看）
5. 清单页 HTTP 服务起好，42 件并发 206
6. 交付清单页并标注 P1 项

## 9.6~9.13 工程细节（已归档，按需查阅）

> 以下 8 节是 2026-10 的工程细节与决策记录，**完整原文见 `@references/archive-9x-legacy.md`**。
> 主文件只留索引，避免 SKILL.md 过长拖慢加载——需要细节时再读归档文件。

| 节 | 主题 | 一句话要点 |
|---|---|---|
| §9.6 | 密集锚定消接缝 | 不降档消接缝感：加密关键帧锚点，而不是降分辨率 |
| §9.7 | 单入口与契约校验 | 工作流只保留一个入口文件；提交前跑静态节点契约校验 |
| §9.8 | 补帧与超分 | RIFE 补帧 + SeedVR2 超分都有内置节点，**别装第三方** |
| §9.9 | 导演台 + 潜空间放大 | 导演台预览走潜空间放大；API 级校验通过才算接通 |
| §9.10 | 付费整合包 vs 开源 | 2026-10-07 决策：优先开源等价物，付费包只在缺节点时评估 |
| §9.11 | H3Mise 接入与 API Format | **H3Mise(:4789) 已于 2026-10-30 卸载**；API Format 工作流构建/校验方法仍有效，全文见 `@references/h3mise-integration.md` |
| §9.12 | Qwen-Image 2.1 一致性链路 | 20 项 / 10.6GB；LoRA 锁身份 + Edit 锁构图 + denoise 0.85，全文见 `@references/qwen21-consistency.md` |
| §9.13 | 导演台前端与风格注入 | 前端踩坑（全局 img 委托、overflow 裁图）+ 风格库注入，全文见 `@references/director-web-lessons.md` |

## 9.14 CH01 实战沉淀：静默失效与逐镜帧数（2026-10-20）

CH01 首集（54 镜 / 382.30s）生产验证把「**让失败显形**」推到第一原则。完整记录见 **`@references/ch01_production_lessons.md`**。必须背的四条：

### 9.14.1 🔴 静默失效铁律（与显存铁律同级）
- 索引/清单路径**要么全绝对，要么消费方统一相对清单自身目录解析**；**绝不允许「相对路径 + 又拼根」**（CH01 `_dub_index.json` 存 theoh3 根相对路径、消费方又拼根 → 双重前缀 → 109 条 wav 静默缺失，配音/混流看似成功实则缺素材）。
- 任何「文件存在 / 表一致 / 配置已生效」断言必须实查（`PRAGMA table_info` + `os.path.exists`/`glob`），不要凭记忆写审计（曾误报 `no such column: mode`）。
- 写入即校验：`md5` + `assert exists`，缺失立即 raise，**try/except 吞错即事故**。
- 环境变量双保险：同时探测 `THEOH3_PROJECT_DIR` 与 `DIRECTOR_PROJECT_DIR`；写数据脚本开头 `bootstrap_env()` 打印并断言 `info['title']` 含目标项目名（活动项目是全局状态，与工作目录无关）。

### 9.14.2 逐镜帧数（per-shot frames）
- `shots` 必须有 `frames` 列；`_resolve_shot_frames(row, sp, fps, override)` 单一真源，优先级 **override > 列 > 时长 > profile**。
- H3 帧网格 `5+17n`；`h3_nearest_frames(dur,24)` 吸附；`length` 只向上吸附；训练区间 ~124–362，硬上限 3600。
- **一致性守护**：`abs((frames-1)/fps - duration_seconds) > 0.5` 必须抛 `ValueError`，坏数据不进渲染。

### 9.14.3 720P-OOM 纪律（本机 16GB）
- 896×512 无音 ~5.1GB / 带音 ~14.6GB；**720P 带音 ~15.22GB 必 OOM**。
- launcher 默认档必须 896×512（缺 `prod_896_na` 无音档需新增），**禁止默认 720p**；音频 VAE 是大头，关音轨同卡可上高一档分辨率。

### 9.14.4 声线卡 + 交叉验证
- 「里正平直、无起伏、不是放慢」——放慢 ≠ 沉稳，会拖节奏且 CPS 失真；`forbid_completion`/`target_cps` 必须随台词写入 dub 索引。
- 跨表审计：`prompt_versions`(54) / `reference_bindings`(147，0 孤儿) / `media_assets`(9) 三表交叉印证。
- 自动对齐：av_mix 的 `shot_duration` 取渲染成片 ffprobe 实测，逐镜帧数自动对轴，无需改 av_mix。

## 9.15 2026-10-25 实战沉淀：音色参考 / 道具一致性 / 造型考据

全文见 `@references/lessons-2026-10-25.md`。**上手前先记住下面五条**：

1. **参考音必须短于镜头**。8.6s 参考配 5.83s 镜头 → **台词消失**（RMS −44~−49dBFS，
   近似静音）；3.0s 参考 → 台词一字不差。代码里按 `min(3.5, 镜头×0.6)` 收刀。
   另两条硬约束：**必须立体声**（音频 VAE 按 `[B,2,L]`）、**必须 32kHz 且在 `ComfyUI/input` 内**。
2. **素材文件名必须带内容哈希**。ComfyUI 按 **workflow 文本**缓存，同名覆盖换了内容也判同一任务
   —— 实测换音色后 run 只用 **5.0 秒**"成功"返回旧片。判"跑没跑"看**耗时**，不看 `status`。
3. **道具状态要三处对齐**（定妆 / 首帧 / `WORLD`+`motion`）。事故：定妆写"腰间佩刀"、
   首帧写"右手抽刀" ⇒ 模型给**两把刀**。首帧生成**要传 negative**（Qwen cfg=4 有效）；
   H3 是 cfg=1，负向词无效，视频侧只能正向强调 `exactly one blade and one hilt`。
4. **改造型要五处同上**：定妆 prompt + `LOOK`（图片公共前缀）+ `WORLD`（视频世界锚点）+
   六段式 `Subject 1` + **`retention_analysis`**（"必须保持"的唯一强表达，最易漏）。
5. **明代武将造型考据（2026-11-08 修正，主将/士兵盔甲分开）**：
   - **主将**（明代名将）：**凤翅盔**（两侧凤翅 + 朱红长簪缨 + 盔顶小旗，是主将视觉签名；
     **笠形盔是普通士兵的，别错安主将头上**）+ 靛青/暗色**布面甲或山文甲**（素色无纹饰，
     朴素实战）+ 佩**腰刀**（真"抗倭长刀"是《纪效新书》双手**1.5米长刀**，配鸟铳手，别挂主将身上）、30 岁。
   - **士兵/群像**：**朱红笠形盔**（宽平环形铁檐 + 长红缨）+ **红战袄 + 布面甲（缀铜钉）**。
   - **配色铁律（2026-11-08 老板逐条点出）**：①人物必须**全身相**（full body, head to toe,
     feet visible，禁半身）；②下装写清（**倭寇小兵 fundoshi 兜裆布别画成纸尿裤**、
     明军长裤+绑腿/行縢+裙甲别画成裸腿，禁只写上衣）；③配色留层次（暗红布面+铜钉+深色缘边+做旧，
     禁全红/全金）；④主角鎏金克制（金盔+银甲/暗甲+红袍三层，威武靠形制不靠堆金）。
   - 存世画像是**中晚年蟒袍官员像**，且无身高脸型记载 —— 只承诺"时代/军种/品级/气质对"。
   详见 `@references/lessons-2026-11-08-asset-realism.md`。

> ControlNet union 权重本机已有（2.30GB），接线 `ModelPatchLoader + LoadVideo→GetVideoComponents
> → MiniMaxH3FunControlNetApply`，**必须插在 LoRA 之后**；已封装 `insert_h3_controlnet()`，
> 结构已验证、端到端未跑。

## 9.16 2026-11-07 资产绑定事故：209 镜全废（开工前必读）

全文见 `@references/lessons-2026-11-07-asset-binding.md`。**四条必须背**：

1. **★ 资产替换三层同步（缺一层即事故）**：① `entities.image_asset_id` ② **`reference_bindings.asset_id`（`prepare_refs()` 真正读的）** ③ 清理软删僵尸引用。本次只改 ① → 209 镜裸渲染、9.8h 算力全废。
2. **★ 第五类静默失效**：`_asset_src()` 找不到参考图会**静默跳过**，渲染照常 `success`、日志无 ERROR。批量开跑前必须断言每镜 `refs>0`，缺一镜即中止；改完校验器要做负向测试。
3. **★ 断点状态是废片轮的**：`.batch_render_state.json` 在**项目目录**（非脚本根），`done=209` 会让 `--yes` 全跳过并假报完成。重跑前清空 `done`，且先 `bootstrap_env()` 断言项目身份。
4. **★ 生效要三层验证**：DB（覆盖=shots 数 / 0 孤儿 / 0 软删）→ 磁盘（以**项目目录**为根逐文件 `isfile`）→ 引擎运行时（单镜试片日志 refs>0 + 抽帧看造型）。前两层过 ≠ 第三层过。

**DB 判活陷阱**：活资产 `deleted_at=''`（**不是 NULL**，`IS NULL` 会误报 0 条）；`tags_json` 不能判新旧（看 `file_name` 里的 `-prod1106`）；动手前先 `PRAGMA table_info`。

**资产引擎**：`--engine prod`（30 步 / CFG 2.5 / shift 3.1 + SeedVR2 超分）才是 theoH3 主出图链；4 步 Turbo 快档质量不合格，禁作出片资产。

**新机事实（旧文档 5080/16GB/4789 已过时）**：RTX 5090 Laptop 24GB / `SAFE 21.51GB` / `ABORT 22.0GB` / 本轮峰值 20.98GB；三服务 8189 →(25s)→ 8099 →(20s)→ 8899 →(18s)，**H3Mise_4789 已于 2026-10-30 卸载**。§9.14.3 的「720P 必 OOM / 红线 15.6GB」是 5080 16GB 旧机实测，仅作历史证据，新机排产先 probe。

## 9.17 2026-11-14 FLUX 3 + ControlNet 骨架 + 能力 LoRA + 明代主将成片实战（新增）

本次会话（479.2K）新增两块大经验，全文分别在两份 references：

**① FLUX 3 全链路 + Qwen ControlNet + 能力 LoRA** → `@references/lessons-2026-11-14-flux3-controlnet.md`

必须背的要点：
- **FLUX 3 Klein 下载走 ModelScope（HF 被墙）**，许可 Kommunity License（<$5M 免费商用）。int8 版 24GB 卡可跑，BF16 必 OOM。
- **FLUX 3 中文 prompt 花屏**：主 TE（qwen3vl_4b）不编码中文，官方 upsampler 慢到 6 分钟不可用 → 用本机 Ollama Nemotron 翻译成英文再进 TE。
- **FLUX 3 i2i 用 ReferenceMultiLatent**（锁身份不锁动作），**多参考图锁脸比单图强**（3 张定妆图锁住扶剑）。
- **FLUX 3 LoRA 走 LoraLoaderModelOnly**（单 UNET 无 CLIP），「base 训练 → distilled 加载」。
- **Qwen ControlNet 骨架导航**：本机用 `qwen_image_2.1_fun_controlnet_union`（MODEL_PATCH）+ `OpenposePreprocessor`，**不是** InstantX union（CONTROL_NET 格式，本机无应用节点）+ DWPreprocessor（缺模型）。
- **能力 LoRA**（多角度/一致性/加速）：ComfyUI `lora_name` 子目录用**反斜杠 `\`**，传 `/` 会 HTTP 400。

**② 史诗/历史题材成片实战 50 条工程方法论** → `@references/lessons-2026-11-14-epic-production.md`

总纲：**H3 短剧失败从不来自「模型算错」，来自三类静默脱节——配置与执行脱节、意图与能力脱节、约束与出口脱节。铁律要治的是「说的和做的不一样」，不是再调参数。**

P0 必背（详细见 reference 正文）：
- **固定机位镜 = 结构性地渲不出运动**：删三道静止禁令（static camera / no camera movement / comes to rest），改注入持续运动（主体微动作+介质+光线漂移+景深呼吸）。
- **H3 尾部冻结是结构通病**：缩帧数（90→73）或 HOLD 吃尾巴，别堆运镜词。
- **H3 是 guidance-distilled，CFG=1 唯一正确值，无负向提示词**。
- **非台词镜强制声明无人声**（H3 音画一体会自动编人声），台词镜注入 `Only the lines above are spoken`。
- **配音归属用独立 `speaker_character_id`**，与画面主体 `primary_character_id` 分离。
- **音频母带逐镜静态增益**（人声 −20 / 环境 −32 LUFS），不用逐镜 loudnorm。
- **运动度量用「去均值结构变化率」**，scene_score 会误杀缓慢推近。
- **动作靠剪辑造因果**（三镜拼），H3 演不了接触瞬间；**规模去人化 + 数字卡**。

## 9.18 2026-12-04 一周复盘：七版归零的四条根因（**开工前必读，比参数重要**）

全文 → `@references/lessons-2026-12-04-weekly-retrospective.md`

**背景**：11-27→12-04 出 7 个交付版本（v2 / v2.3 / v3.1 / v3.1_full / v6 / v7 / 20261129），
1606 条新 take，最终有效利用率 **7%**，存活版本 **0**。不是渲染废的，是被判成合格的。

### 四条根因（按杠杆排序）

**R1 闸门只测元数据 ⇒ 废片被判 PASS（最高杠杆）**
- 事故：v3.1 闸门硬编码 `PASS if 时长>210s and 有音轨`；v2.2「五票」无一票看画面；
  逐帧审计 61 条中 **55 条扫的是上一版文件**（审错对象）。
- 铁律：**闸门参数必须是画面证据**，不能是"文件存在/时长/有音轨"这类包合规指标。
- 交付闸门 v4 六道硬闸（任一 PENDING 即 BLOCKED）：
  ①被测物=最终母版 ②clips 按 `ord` 排序+CFR ③每镜 OCR 0 命中+冻帧 0 段
  ④台词 100% 有声+BGM≥−18dB ⑤主将造型 ≤1 种/脸 ≤1 张 ⑥连看记录含逐镜时间码结论。

**R2 装配置信：数组序 ≠ 播序**
- 事故：EDL `clips` 数组序与 `ord` 不一致 → **24/65 项错位，最大偏 81.7s**；
  母版 23.87fps（标称 24），9 处缺帧全落在剪辑点。
- 铁律：**装配一律 `ORDER BY ord`**，禁按数组序/文件名/字母序；输出强制 CFR。

**R3 抽卡硬顶模型硬边界**
- 事故：621 条 take 抽检 15 条"最佳"，语义成立 **0 条**。
- 硬边界（抽卡无解）：接触因果 / ≥3 人阵型 / 跨镜认脸（脸余弦 0.06–0.35 vs 要求 0.55）/
  受控口型 / 896×512 画质上限。
- 铁律：**开工前做「能力边界分型」**（可拍 / 需改拍法 / 后期卡），需改拍法的镜
  **不进渲染队列，先改台本**。

**R4 用假设代替勘验**
- 事故：24GB vs 16GB、qwen2512 vs Qwen2.1+MOSS/Z-Image、全局 500 vs 每镜 500、
  重启系统清显存——四处误判全来自"记忆/文档"压过"用户当轮陈述"。
- 铁律：**用户当轮陈述 > 仓库文档 > 我的记忆**。

### 五类具体坑（复现必读）

1. **prompt bleeding（504 处 OCR 实锤）**：H3 把提示词原文烧进画面（"运动贯穿全镜永不停止"、
   台词、画面描述）。解法：`[镜头]` 段压到 **≤20 字** + 全镜正面声明
   `画面内无任何文字、字幕、水印` + 台词走后期（提示词不写 `<d>`）。
2. **桥接是死代码**：`prepare_bridge` 恒 None，60/62 镜日志"本镜不桥接"。
   校验：**"不桥接"比例 >50% 即判功能失效**。
3. **参考图链路衰减**：1024² 灰底立正全身 → 入链压 768² → **脸只剩约 58px**；
   无 3/4 视角；参考位用 2/9；狼筅/藤牌/军旗 0 镜接线。
   解法：多场景定妆 + 入链长边 ≥1024 + 关键道具必绑考据图 + 每镜断言 `refs>0` 并记录用了哪几张。
4. **场景实体 traits_json 全空**：光影段手抄 → SC10「滩涂浅水」写成"灰雨退潮泥滩"。
   解法：`[光影]` 段由场景实体自动生成，禁手写。
5. **提示词机械化 = 碎片化真因**：62/62 镜开头一字不差 → 构图先验不延续；
   43/62（69%）镜头段**无景别** → 主体大小跳变；39/62 镜同 2.83s 三段连排 → 节拍器。
   解法：前缀按幕分配 + **景别必填并由校验器拦截** + 时长按段落设计。

### 开工前三问（不答完不许开渲）

1. **真源是谁**：用户当轮说的是什么？硬件/工作流名用代码核对过吗？
2. **能力边界在哪**：这批镜头哪些是 H3 能演的（静物/空镜/单人静态），
   哪些必须改拍法（接触/多人/认脸/口型）？
3. **预算口径是什么**：抽卡按镜还是按批？超了熔断动作是什么？

## 10. 配套文件

| 文件 | 用途 |
|---|---|
| `scripts/serve_range.py` | 带 Range 的本地静态服务器（修好 fd 与断连） |
| `scripts/audit_batch.py` | 六维程序化审计骨架（支持目录与单文件两种形态） |
| `scripts/make_gallery.py` | 生成可播放成片清单页（懒加载 + theater + 诊断条） |
| `scripts/verify_repeat.py` | 重复性核查三层证据（帧级重复率 / 冻结 / 分段指纹） |
| `scripts/extract_frames.py` | 抽帧复检，语义问题（遮挡/换人/字幕碎片）的唯一验收手段 |
| `@references/anthology-playbook.md` | **官方提示词合辑精读**：5 类模式公式、五段式骨架、指令编辑 12 类、多图职责表 |
| `@references/h3-anthology-dump.md` | 官方 49 条提示词全文（10 组的结构化 dump） |
| `@references/h3-anthology-official.md` | 合辑原始数据文件（`window.AMHS_ANTHOLOGY`，机器可读） |
| `@references/h3-specs.md` | 规格常量、懒加载与 theater 完整代码速查 |
| `@references/h3-accel-lora-modes.md` | **加速 LoRA 的模式配对**：fl2v / ref2v / t2v 前缀不能混用，错配不报错只掉效果；PDD 有 Ref2VA 专用 8 步 |
| `@references/lessons-2026-10.md` | 实战事故与修复对照表（42 条） |
| `@references/lessons-2026-10-25.md` | **2026-10-25 实战沉淀**：4 步配方与加速件归一化、音色参考五条铁律（含「必须短于镜头」+ 内容哈希防缓存）、声线设计 f0 判据、首帧 boundary 注入、道具一致性（双刀）、明代武将造型考据、ControlNet 接线、社区对照 |
| `@references/lessons-2026-11-06.md` | **2026-11-06 资产重生成 + 出片全流程沉淀**：prod 生产档 vs 快档引擎、2512"武将+兵器"先验（负向词压手持刀）、同角色多造型胡子锚点、多角度=/api/gen_views、accept_image 两个入库 bug、软删标记致前端空白、**出片前五项核查、改资产≠改分镜 prompt（造型对齐要改两处）、"道具特写"镜 anchored 主体锚定 bug、断点续跑机制、硬件真值(RTX5090 24GB)** |
| `@references/lessons-2026-11-07-asset-binding.md` | **2026-11-07 血泪：209 镜全废事故**：资产三层同步 / 第五类静默失效 / 断点状态陷阱 / DB 判活 / 参考图三层验证 / 资产生成与考据 / 新机硬件事实 / 开工前 12 项检查清单 |
| `@references/lessons-2026-11-07-render-take-lora.md` | **2026-11-07 渲染入库断点 + LoRA 自动解析误判**：`submit+poll` 绕过 `sync_takes` 产生磁盘孤儿文件 / 收尾入库五步 SOP / `resolve` 读全项目实体 LIMIT 60 + 名称关键词误挂 / **配置错误≠画质事故（参考图主导画风，先 probe 再决定重跑）** / 自定义链参数对齐 / AddGuide 首帧硬锁攻克超纲接触 / A/B probe 不入库纪律 |
| `@references/lessons-2026-11-07-full-cycle-audit.md` | **全周期铁律补遗（10-23~11-07，四态盘点后仅收录 12 条未沉淀项）**：资产内容正确性（三层同步 / 第五类静默失效 / 群像同脸 / 箭矢比例 / 禁并行）、防幻觉与零干扰审计纪律、社区接入断点（`manifests-v2` 布局代差 / 798 节点 / 先接入不先卸载）、社区官方 Ref2VA 三件套与分级 A/B、环境与依赖真值（transformers 降级连带坑 / `/free`+`CLIP_DEVICE=cpu` / 新机 5090 24GB）、§F 明确排除清单 |
| `@references/lessons-2026-11-08-asset-realism.md` | **2026-11-08 资产写实重制 + 审计自省（元教训）**：★t2i 凭空画冷门形制=系统性跑偏（必锚定）、★视觉模型自查=自欺欺人（必拿真实图验收）、img2img 锚定四铁律（参考图要干净/横版全长/denoise 0.5-0.55/线描图只管形制不管质感）、角色生成四铁律（全身相/下装写清/配色留层次/鎏金克制）、考据纠错（抗倭长刀 1.5米仿倭长刀/长枪毛竹杆/镋钯弯月股/主将凤翅盔） |
| `@references/lessons-community-rules.md` | **社区创作软规则（2026-11-08 搜 H3+ComfyUI 社区提炼）**：★情绪靠肌肉（写眼角下垂不写悲伤）、★先锁不变量、★台词保护、★动作安全区、★前3秒钩子、★光写 setup 不写 vibe、★每场景锁调色盘、★音量铁律（人声-6~-3>音效-12~-18>BGM-18~-22dB）、★语速匹配性格、★空镜必配、★角色三层锁（角色卡/ControlNet先锁骨架IP-Adapter再锁身份/机器质检打分拦截漂移）、★硬切为主软过渡为辅、★运镜有理由、★慢动作=插值升帧+曲线变速、★音频优先剪辑、★对口型三参数（嘴微张/语速放慢/漂移剪0.5秒）、连续性 bible |
| `@references/h3mise-integration.md` | **H3Mise 接入 + API Format 工作流全记录**：模式推断机制、动态槽命名、AddGuide 接线、TeaCache 冲突、性能实测、排查口诀 |
| `@references/wf_fun_controlnet_api.md、@references/wf_hybrid_api.md、@references/wf_i2va_audio_api.md、@references/wf_multiframe_api.md、@references/wf_ref2va_api.md、@references/wf_ref2va_prod_api.md、@references/wf_tiled_api.md、@references/wf_tiled_lora_api.md、@references/wf_timeline_api.md` | **9 条可直接用的 API Format 工作流**（见 9.11.12） |
| `scripts/build_workflows.py` | 从零构建 8 条工作流（号段不重叠，避免撞号） |
| `scripts/validate_workflows.py` | 七项校验：节点/必填/连线/端口类型/枚举范围/**重复ID**/**结构冲突** |
| `scripts/setup_provider.py` | 一键配置 H3Mise Provider（导入 → verify → 确认） |
| `scripts/render_verify.py` | 提交渲染 + 识别 execution_error + 多素材替换 |
| `scripts/wf_h3_post.py` | **出片后处理三件套**：`preflight()` 环境预检 / `interp_workflow()` 补帧工作流构建（VHS + FrameInterpolate）/ `upscale_lanczos()` 纯 ffmpeg 超分 + `target_size()` 方向保护（竖屏不拉横） |
| `scripts/qwen21_lora_audit.py` | **Qwen LoRA 兼容性判定 + 注册表生成**（按 comfy 源码 6 种模式，只读不改模型） |
| `scripts/qwen21_ab_test.py` | **Qwen2.1 + LoRA 实机 A/B 出图**，md5 比对 + `/prompt` 正确形态范例 |
| `scripts/qwen21_download.py` | **curl 版模型下载器**（断点续传 + safetensors 头校验，避开 hf_hub 的 lock 坑） |
| `@references/qwen21-consistency.md` | **Qwen-Image 2.1 一致性全记录**：正确链路、一致性四件套、`/prompt` 契约、20 项清单与建议强度、下载坑、未闭环缺口 |
| `@references/director-web-lessons.md` | **导演台前端与风格注入踩坑**：全局委托劫持、CSS Grid 行高塌陷、PIL RGBA、`format()` kwarg 覆盖、验证脚本污染状态 |
| `@references/qwen21_registry.md` | 本机实际注册表（20 项，含命中模式/建议强度/alpha 数） |
| `@references/h3-workflow-matrix.md` | **工作流选择矩阵**：视频/图片/音频/配音各自可选后端（本地 H3 / 导演台 8099 / 云端 ComfyCloud）+ 本机节点与推荐默认 |
| `@references/h3-backend-cloud.md` | **云端 ComfyCloud 后端**实测参数与接线（与本地 W6A8 对照，开工前选后端用） |
| `@references/theoh3-pipeline-playbook.md` | **端到端生产规约（2026-10-18 实测）**：H3 LoRA 走 MODEL 链（不是 CreateHook）、音轨在 MP4 里（.flac 是空轨）、poll 返回 ComfyUI 原始条目 dict、显存阈值必须实时探测、Take 三铁律、音画分层混流命令 |
| `@references/ch01_production_lessons.md` | **CH01 实战沉淀（2026-10-20）**：静默失效四类形态（dub-index 双重前缀 / shots 缺 frames / env 错配 / 显存守护）、逐镜帧数单一真源、720P-OOM 纪律、声线卡与交叉验证纪律、已落地代码改动与待办 |
| `@references/staged_480p_to_768p_workflow.md` | **480P 抽卡 → 768P/720P 终成 分阶段工作流（v1.0）**：适用边界 + 反例清单、显存/时长估算、preview→promotion→终成三阶段、6 类风险应对 |
| `@references/compliance_selfuse_qwen_ofl.md` | **合规立场（2026-10-20）**：Qwen 自用非商用（non_commercial 元数据标签、成品不盖章）、智萌星 OFL 1.1 字体替换、合规检查清单与红线 |
| `@references/lessons-2026-11-14-flux3-controlnet.md` | **2026-11-14 FLUX 3 全链路 + Qwen ControlNet + 能力 LoRA**：ModelScope 下载、int8 接线、中文花屏根因、ReferenceMultiLatent 多参考锁脸、LoraLoaderModelOnly、骨架导航（Fun union+Openpose）、能力 LoRA 反斜杠坑、torch cu128 三坑、Nemotron、小云雀、图片裂开 url |
| `@references/lessons-2026-11-14-epic-production.md` | **2026-11-14 史诗/历史题材成片实战 50 条**：固定机位注入运动、H3 尾部冻结、CFG=1、ref_image_size=match、head_chunks=换take、无人声声明、台词 R1-R5、speaker 分离、逐镜静态增益、运动度量、动作剪辑造因果、规模去人化、静场/节奏/母题递进、资产清理三边界、许可红线、LLM 分镜约束求解 |
| `@references/h3-community-standard-build.md` | **H3 社区标准搭建（本机对齐基线，2026-11-02 起）**：「社区怎么搭」的单一事实源——三层底座、16:9 原生 1344×768（别拉 Megapixels 到 1.0）、20 步定版、124–362 帧训练区间、显存两个真相（参考图吃 4.1G 与画幅无关 / `vram_measured_gb` 与安全线口径不一致）、提示词三件套、24G 卡 GGUF 取舍实测、出图引擎横评。**任何参数/结构选择先查这里，查不到就标「待核实」，不许自己推导** |
| `@references/lessons-2026-12-07-post-pipeline-and-acceptance.md` | **2026-12-07 后期链路与验收体系（EP1–EP3 三天实测）**：★静帧→i2v 微动根治 PPT 感（zoompan 同样被读作幻灯片）/ SeedVR2 超分（batch=1 硬线）/ RIFE 补帧（整片 5–6h，先超分再补帧）/ acceptance_gate 10 项闸门（新增「真实帧数」不信容器声明值）/ 30 维 rubric v3 门槛（总分≥8.0 + 关键四维≥8.5 + 无维<6）/ 装配终编码只一次（3 代损失）/ 本地 TTS 分层混音参数 / 资产按硬伤簇重抽 / 10 条新坑 |
| `@references/lessons-2026-11-16-bluescreen-weapon-assets.md` | **2026-11-16 蓝屏防护（P0）+ 冷门武器形制锚定**：9 次蓝屏踩出的铁律（0x133 DPC_WATCHDOG / p3 偏移 0x53c8 稳定复现 = 驱动同一代码点 / 单批 2 张 + 批间冷却 5 分钟 / 高 denoise i2i 单独对待 / 蓝屏后 CUDA 上下文坏需重启 ComfyUI）、RTX 50 系架构级驱动 bug 社区交叉验证、**实物图锚定 >> 线描图锚定**、狼筅/镋钯/藤牌/长牌/仿倭长刀形制纠错、第六类静默失效（同名覆盖 + 浏览器缓存） |

## 下一步牵引

- **只有一份分镜脚本、想直接出片** → 用 `comic-oneclick-pipeline`（单脚本一键出片）。
  但它只保证流水线不崩，**出片后的质量验收仍然回到本技能**（六维审计 + 语义抽检）

- 跑新批次前：先跑 `auto_profile` 预检，别等采样器崩
- 出片后：程序化审计 + 语义抽检都做完再交付，两步缺一不可
- 清单页黑了：查服务器是否存活 → 查是否走了 `file://` → 查并发是否打满
- 被质疑"重复播放/内容重复"：先跑 `verify_repeat.py` 拿数据，别靠辩解
- 重跑前：先留档副本，`--force` 是原地覆盖
- 写提示词前先读 `@references/anthology-playbook.md`——官方49 条范式在这，
  别自己发明结构。做视频编辑类需求更要看 §4，那12 类批量跑时一条都没覆盖到
- 官网 SKILL.md 只给分镜大纲不给打包 prompt，合辑才给完整原文；
  两者互补：大纲说"要什么"，合辑说"怎么写"
- 改 Provider 的 `capabilities` 之前先读 §9.11.1：**能力是绑定出来的，不是申报出来的**。
  改了 `capabilities` 没生效，八成是`inputs` 没绑对（§9.11 的方法论仍有效，
  但旧 H3Mise Provider 已随 4789 卸载，不要再去找它）
- 提交 ComfyUI 之前**必须先过 `validate_workflows.py`**：
  接错线要到执行期才暴露，而H3 单条竖屏渲染要 5~30 分钟
- H3Mise「界面点不开」先硬刷新（Ctrl+Shift+R）：chunk 哈希变了，
  旧标签页的 SPA 路由会静默失效，不是功能坏了
- 要人物/场景一致性，先读 §9.12：**LoRA 锁身份 + Edit 锁构图 + denoise 0.85**，
  四件套缺一不可。**别再靠补风格 LoRA 解决一致性问题**
- 挂 Qwen LoRA 前先跑 `qwen21_lora_audit.py`。**永远不要做前缀转换**，
  ComfyUI 原生支持 6 种命名模式，转换反而会把能用的文件改坏
- `/prompt` 提交报错先看 `details=<数字>`——那才是真凶节点，报错的节点是下游受害者。
  引用一律写成 `["N", 0]`
- 角色 + 风格 LoRA 强度**总和 ≤ 1.2**，超了脸会变形
- 改导演台前端：新增带 `<img>` 的组件前先问一句「会不会被全局 `img` 委托抢走」；
  grid 子项上别用 `overflow:hidden` 裁图（会让它变成滚动容器导致行高塌陷）
- 跑任何**验证脚本**前先确认它会不会写持久状态（`active_style`）——
  写了就必须先快照后还原，否则污染后续前端冒烟断言
- **2026-11-05 资产产线沉淀**（索引）：全文 `@references/lessons-2026-11-05-asset-pipeline.md` —— 正面描述规范 / `wf_hash` 工作流指纹 / 五道闸门 / 角度配额筛选 / `desc_hash` 并发锁 / 结论标签 / 三处口径冲突消解
- 写资产 prompt 前先读该文 §1，跑筛图前先读 §4；改配方必须升 `WF_CONFIG_VERSION`，**生产档是 `--engine prod`，4 步快档禁作出片资产**
- **要接 FLUX 3 或治复杂姿势人体崩坏** → 读 `@references/lessons-2026-11-14-flux3-controlnet.md`（FLUX 3 全链路 + Qwen 骨架导航 + 能力 LoRA）
- **成片被判「PPT 感」/ 要做超分补帧 / 要建验收闸门** → 先读 `@references/lessons-2026-12-07-post-pipeline-and-acceptance.md`。
  静帧+zoompan 救不了 PPT 感，必须 i2v 微动；SeedVR2 只能 batch=1；终编码只做一次。
- **要出史诗片/历史题材成片** → 先读 `@references/lessons-2026-11-14-epic-production.md`（明代主将 50 条：固定机位注入运动 / 无人声声明 / 逐镜静态增益 / 动作剪辑造因果 / 规模去人化）
