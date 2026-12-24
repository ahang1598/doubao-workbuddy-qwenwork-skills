# §9.6~§9.13 工程细节归档（原 SKILL.md 正文）

> 本文件是主 SKILL.md §9.6~§9.13 的**完整原文归档**（2026-10 的工程细节与决策记录），
> 目的是让主文件保持精简、按需加载。主 SKILL.md 对应位置只保留索引表。

## 9.6 密集锚定：不用降档也能消接缝感（2026-10-07 新增）

§9.3 记录的分段接缝感，原方案 A 是「降分辨率少分段」（母版变软），
原方案 B 是「尾帧衔接」（每段多传参考图）。现在有**方案 C，且实测更优**：

**把同一张参考图每隔约 1 秒用 AddGuide 锚一次。**

```python
from wf_h3 import dense_anchor, h3_multikey
idx = dense_anchor(6)        # [0, 24, 48, 72, 96, 120, 144, -1]
wf = h3_multikey("描述", [(i, <参考图>) for i in idx], frames=158)
```

原理：漂移在1 秒内被拉回原位，而 1 秒的自由窗口足够完成睁眼这类小动作。
**母版档位不用降**，接缝感却消失了。

⚠️ 三条硬约束：
1. 密集锚定是**同一张图重复锚**，不是放不同的图
2. 别贪多：只用「起始 + 1~2 转场 + 结束」，冲突锚点导致生硬形变（官方警告）
3. 末帧用**负索引 -1**表达，别生成 `total-1`（与前一点只差 3 帧，纯浪费锚点）

## 9.7 单入口与契约校验（2026-10-07）

`wf_h3_opt.py`(v2) 与 `wf_h3_anime.py`(v3) 已合并为 **`wf_h3.py` 唯一入口**
（原文件保留作备份，符合 §0 单轨原则）。两版**能力互补而非重复**：
v2 独有 FLF2V 首尾帧与 `pick_profile`，v3 独有 AddGuide 链式与音频锚定。

**改完工作流必跑契约校验**（静态，不占显存，比等采样器崩快得多）：
```bash
# 用ComfyUI 的 venv 跑，静态节点校验才完整（普通 python 缺 PIL）
ComfyUI目录/venv/Scripts/python.exe scripts/audit_wf_h3.py
```

⚠️ **校验器踩过的坑**：`nodes.NODE_CLASS_MAPPINGS` 里**只有旧式节点**（65 个）。
新版节点走 `ComfyExtension.get_node_list()` **延迟注册**（514 个），
`FrameInterpolate` / `LoadVideo` 全都不在静态映射里——
**KeyError 不代表节点不存在**，别据此误判缺节点。

⚠️ **`auto_profile` 是出片前必过的闸门**。960×544 做 15 秒 = 362 帧，
超显存安全线 **4.25 倍**，必崩。官方单条上限也是 362 帧（15 秒）。

⚠️ **2026-10-18 修过一个静默 bug**：`h3_controlnet` 调用 `_core(..., accel=accel)`
但签名里漏了 `accel=None` 参数 → 一调就 `NameError`。多函数共用内部骨架时，
**新增/复制函数后必须跑一遍 `audit_wf_h3.py`**——17 个入口全绿才算数，
只测在用的那一个会漏掉这种。

## 9.8 补帧与超分：都有内置节点，别装第三方（2026-10-07 实测）

**补帧（24→48fps）零安装**。ComfyUI **已内置** `comfy_extras/nodes_frame_interpolation.py`：
```
FrameInterpolationModelLoader(model_name)  → INTERP_MODEL
FrameInterpolate(interp_model, images, multiplier=2) → images
```
只需把模型放进 `models/frame_interpolation/`（本机原为空目录）。
用 `scripts/wf_h3_post.py` 的 `interp_workflow()` 构图。

🔴 **模型版本必须挑对（实测逐个试了 4 个，只有 1 个能用）**：
内置 `IFNet.__init__` 硬编码 **5 个 block、通道 (192,128,96,64,32)**，
`detect_rife_config` 找的是**旧版**键名 `encode.cnn3.weight`：

| 模型 | 结果 | 原因 |
|---|---|---|
| **`rife426.pth`** | ✅ **可用**（已装+已验证装载） | 158 张量，5 block，键名全匹配 |
| `rife417.pth` | ❌ | 只有 4 block → `expected 5 blocks, found 4` |
| `rife47.pth` | ❌ | 缺 `encode.cnn3.weight`（IFNet v4 新键名） |
| `rife49.pth` | ❌ | 同上，仅 124 张量 |

**别按版本号大小挑——数字大的是新架构，内置节点反而不认。**

⚠️ 补帧只提升**运动丝滑度**，不增加真实细节。慢镜收益明显，快速甩镜会拖影。

⚠️ **本机网络通道实测**（下载极慢时先查这张表）：

| 域名 | 状态 | 实测速度 |
|---|---|---|
| `github.com/releases/download` | ❌ 502 | — |
| `huggingface.co` / `hf-mirror.com` | ❌ 不可达 | — |
| `ghproxy.net` | ⚠️ 可用但极慢 | **49 KB/s**（21MB 卡死） |
| **`gh-proxy.com`** | ✅ **推荐** | **1.07 MB/s**（快 21 倍） |
| `raw.githubusercontent.com` | ✅ | 正常 |
| `api.github.com` / `codeload.github.com` | ✅ | 正常 |

⚠️ **下载完必须验完整性**，断点续传拼接会得到损坏文件（大小看着对也会坏）：
```python
import comfy.utils
sd = comfy.utils.load_torch_file(path, safe_load=True)   # 损坏报 miniz error
```
实测踩到：`curl -C -` 续传后 21.5MB，`torch.load` 报
`PytorchStreamReader failed reading zip archive` → 只能删了重下。

**超分**：本机 `models/SEEDVR2/` 有 `seedvr2_ema_3b_fp8_e4m3fn`，
但该目录**未在 folder_paths.py 注册**，官方 SeedVR2 模板加载不到模型。
批量链路用 `scripts/wf_h3_post.py` 的 `upscale_lanczos()`（纯 ffmpeg，零依赖）。
🔴 **它会自动按源片方向推算目标尺寸**——曾把 480×832 竖屏拉成 1920×1080 横屏，
这是 §8.1 同源坑，必须走 `target_size()`。

## 9.9 导演台 + 潜空间放大（2026-10-07 补齐，API 级校验通过）

### 为什么 140+ 整合包工作流其实只有 2 个节点
审计某整合包「140+ 工作流」清单后发现的真相：
- 「双采样潜空间放大」出现 **20+ 份**，「导演台」**12+ 份** —— 都是同一技术的参数变体
- 技术内核就两个节点：`MiniMaxH3Director` + `DaSiWaH3TiledUpscale`
- **不需要引入 700GB 模型**，本机 20 个插件已覆盖清单 90% 的 H3 需求

### 关键契约（实测推导，不是猜的）
```
MiniMaxH3Director(mode, prompt, width, height, duration, ref_image_size,
                  frame_rate, timeline_data, builder_state, [fl2va_model|ref2va_model])
      │ MINIMAX_H3_DIRECTOR_GUIDE← dict 包装，不是 CONDITIONING！
      ▼
MiniMaxH3DirectorGuide(clip, vae, [audio_vae], guide)
      │ positive / latent / continuity_context
      ▼
DaSiWaH3TiledUpscale(model, conditioning, latent, scale, upscale_model,
                    steps, denoise, seed, [vae, director_guide, start_image])
      ▼ VAEDecode → CreateVideo → SaveVideo
```
🔴 **最易踩的坑**：`MiniMaxH3Director` **不直接出图**，
把它的输出直接接采样器会报类型错误。必须先接 `MiniMaxH3DirectorGuide`。

### 三个默认值来自实测签名，别随手改
| 参数 | 默认 | 依据 |
|---|---|---|
| `up_denoise` | **0.2** | 第二遍是**精修不是重生成**，调高会丢第一遍的运动与身份 |
| `upscale_model` | **`interpolation`** | 零模型依赖。⚠️ 本机 `latent_upscale_models/` 只有 LTX 权重，而插件代码 `exclude "ltx"`，**不能选它** |
| `steps` | 1 | 放大阶段只做精修，别当出片给 8 步 |

代码入口：`scripts/wf_h3_director.py`，5 个函数
（`director_t2va` / `i2va` / `r2va` / `multikey` / `audio_drive`）。

### 节点溯源方法（可复用，遇到未知节点查这个）
Manager 的节点库收录 5683 个扩展的节点映射，用节点名反查归属仓库：
```python
import json
d = json.load(open("custom_nodes/ComfyUI-Manager/node_db/new/extension-node-map.json"))
for url, exts in d.items():
    if '"MiniMaxH3Director"' in json.dumps(exts):
        print(url)   # → darksidewalker/ComfyUI-DaSiWa-Nodes
```

### 🔴 API 级校验才是硬验证（`scripts/audit_wf_api.py`）
```bash
python scripts/audit_wf_api.py --port 8189
```
走 `/object_info` 拿**服务真实注册的** INPUT_TYPES 校验，比静态映射强得多：
- 静态 `NODE_CLASS_MAPPINGS` 只65 个旧节点，服务实际注册 **2131 个**
- 组合型节点的输入是枚举（如 `upscale_model`）静态根本查不到

⚠️ **本机代理会劫持 localhost**，`urllib`/`curl` 访问 127.0.0.1 全返回 502。
脚本已内置绕过：
```python
for k in ("http_proxy","https_proxy","HTTP_PROXY","HTTPS_PROXY"): os.environ.pop(k, None)
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
```

### 插件安装踩坑
- 大压缩包（>20MB）从 codeload 下极慢且**不支持 Range 续传**（`curl: (33)`）
  → 改用 GitHub API `contents/`逐文件下+ base64 解码
- 但 **API 有 60次/小时限流**，超了返回 `403 rate limit exceeded`
  → 文件会下到一半（0 字节文件），**必须检查完整性**否则插件加载直接失败
- 残缺插件要先移出 `custom_nodes/`，不要留着影响启动

## 9.10 付费整合包 vs 开源等价物（2026-10-07 决策记录）

老板拿到的商业整合包广告（闲鱼/淘宝，¥25 起、H3 LoRA 140款打包），
审计后**不采用付费/盗版资源**，改为找官方开源等价物。结论：

| 宣传项 | 商业包做法 | 本机的开源做法 | 状态 |
|---|---|---|---|
| H3 LoRA 140 款 | 付费打包 | **官方 turbo LoRA 3 个**（4step/8step/ref2v）+ 可自训 |✅ 够用 |
| Wan2.2 动作模型 | ¥25 定制 | **WanVideoWrapper（开源）+ 官方 14B 权重** | ✅ 已装 |
| Krea2 训练素材 | 付费素材包 | **Krea2 RAW/Turbo 官方开源权重** | 🔄 下载中 |
| 导演台 | 付费整合 | **MiniMaxH3Director + DaSiWa（开源）** | ✅ 已装 |

### 关键：Krea2 官方开源，且支持"RAW 训练 → Turbo 推理"

- `krea2_raw_*` =未蒸馏底座，**适合 LoRA 训练**
- `krea2_turbo_*` = 8 步蒸馏，**适合快速推理**
- 官方推荐工作流：**在 RAW 上训 LoRA → 在 Turbo 上跑**
- 本机已有 `kohya_ss`（LoRA 训练器）+ torch 2.11 + accelerate 1.14
  → **不需要买素材包，自己训**

⚠️ 选哪个量化变体：16GB 卡优先 `krea2_turbo_nvfp4.safetensors`（**7.3GB**），
比 fp8（12.5GB）小 41%，跑 H3 之外的图生成时能共存。

### 🔴 本机网络：ModelScope 是唯一可用的模型源（重要发现）

| 源 | 状态 | 实测 |
|---|---|---|
| `huggingface.co` | ❌ 不通 | — |
| `hf-mirror.com` | ❌ 不通 | — |
| **`modelscope.cn`** | ✅ **首选** | **6 MB/s，支援 206 断点续传** |
| `gh-proxy.com` | ✅ | 1.07 MB/s |
| `codeload.github.com` | ✅ | 可用但**不支援 Range 续传** |
| `api.github.com` | ✅ | ⚠️ **限流 60 次/小时** |

**ModelScope 的 Comfy-Org 仓库与 HF 同名**（`Comfy-Org/Krea-2` 两边都有），
所以 HF 下不到的模型基本都能在魔搭找到。

下载器：`scripts/dl_modelscope.py`
```bash
python scripts/dl_modelscope.py --list Comfy-Org/Krea-2
python scripts/dl_modelscope.py Comfy-Org/Krea-2 diffusion_models/xxx.safetensors
```
它按仓库内前缀**自动落位**到正确的模型目录
（`diffusion_models/` → `models/diffusion_models/`，`loras/` → `models/loras/`…），
中断后重跑会从断点继续。

⚠️ 不动既有的 `dl_model.py` —— 那个专门解决
「hf-mirror 的 Xet 端点不支持 Range，`curl -C -` 会产出字节精确但内容损坏的文件」
（本机 H3 ref2va 下载时踩过），两个脚本各有分工。

### 审计方法：商业整合包广告 → 开源替代

遇到「140+ 工作流」「140 款 LoRA 大合集」这类宣传时，**先拆技术内核**，
再看本机缺什么。2026-10-07 实测的规律：

| 宣传规模 | 真实技术内核 |
|---|---|
| 140+ 工作流 | **2 个节点**（导演台 + 潜空间放大）的参数变体 |
| 140 款 H3 LoRA | 官方 turbo LoRA **3 个** + 可自训 |
| 7 大功能点 | 3~4 个插件覆盖 |

**别按宣传规模焦虑**，按技术内核对照即可。

⚠️ 电商商品页（含「立即购买」「包售后续」「虚拟商品仅限个人自用」）
不要去获取。但**同样需求通常有官方开源源** —— 照需求找就是。
2026-10-07 实测：Krea2 官方开源权重 + 本机 kohya_ss 自训，
完全替代了「140 款 LoRA 素材包」。

## 9.11 H3Mise 导演台接入与 API Format 工作流（2026-10-09）

把 H3 从「能在 ComfyUI 出片」推进到「能在 H3Mise 导演台批量生产」。
**细节与事故全记录见 `@references/h3mise-integration.md`**，本节只留不可替代的结论。

### 9.11.1 最重要的一条：H3Mise 的能力是"绑定"出来的，不是"申报"出来的

`server/src/providers/comfyui-profile.ts` L156：

```ts
const supportedModes = inferComfyUiModes(inputs);
```

**客户端提交的 `capabilities.supportedModes` 会被完全丢弃**，服务端只从 `inputs` 推断：

| 模式 | 需要的绑定 |
|---|---|
| `t2va` | `prompt` |
| `i2va` | `firstFrame` |
| `l2va` | `lastFrame` |
| `fl2va` | `firstFrame` + `lastFrame` |
| `ref2va` | `refImages[0]` |

**推论**：想让一条工作流支持多种模式，必须把 `firstFrame` / `lastFrame` / `refImages` 全绑上。
在 `capabilities` 里写什么都没用。

> preflight 报「生成服务不支持 X 模式」时，**先查 `inputs` 绑定**，不是查 capabilities。

### 9.11.2 破除单 Profile 限制：AddGuide 等效首尾帧

H3Mise 只存一份 ComfyUI Profile（后导入覆盖前者），一次只能挂一条工作流。
而 `MiniMaxH3ReferenceToVideo` **没有** `first_frame`/`last_frame` 槽位，纯 ref2va 链模式上限只有 2 种。

**破解**：`MiniMaxH3AddGuide` 的官方描述明写"Chain several nodes to anchor several frames"。

| AddGuide 配置 | 语义等效 |
|---|---|
| `frame_idx = 0` | I2VA 的 first_frame |
| `frame_idx = -1` | L2VA 的 last_frame（负数=从末尾计数） |

串进 ref2va 链后，`inputs` 里有了三种绑定 → 服务端推断出 **5 种模式**（实测 2 → 5）。

### 9.11.3 多帧锚定接线（读蓝图得到，文档没写）

```
positive 逐级串联：ReferenceToVideo → AddGuide1 → AddGuide2 → AddGuide3
latent始终接**源节点**的 LATENT（AddGuide 只输出 CONDITIONING，没有 LATENT）
frame_idx    由 ComfyMathExpression 动态计算
BasicGuider.conditioning          ← 最后一个 AddGuide
SamplerCustomAdvanced.latent_image ← ReferenceToVideo
```

用途：在参考图之外把关键帧钉到指定时间点，实现「起幅构图 → 中段动作 → 收尾定格」。

### 9.11.4 动态槽命名（API Format 两种形态，写错只报执行期错误）

| 形态 | 例子 | 规则 |
|---|---|---|
| prefix 型 | `ref_images.ref_image_0` | 外层名 + 点号 + 展开名，**索引从 0 开始** |
| names 型 | `values.a` | 外层名 + 点号 + 槽名 |

**最阴的地方**：`/prompt` 对错误写法**也返回 200**，只有执行到该节点才报
`unexpected keyword argument`；`object_info` 静态 schema 也查不到展开后的槽名。

### 9.11.5 object_info 字段陷阱

| 字段 | 含义 | AddGuide 示例 |
|---|---|---|
| `output_name` | **显示名** | `['positive']` |
| `output` | **类型** | `["CONDITIONING"]` |

**校验器必须读 `output`**。读错会产生成片误报，甚至**掩盖真正的接线错误**。

其他：动态槽类型串是 `COMFY_AUTOGROW_V3`；`LoadVideo` 参数名是 `file`（COMBO）；
`ModelPatchLoader` 参数名是 `name`。

### 9.11.6 TeaCache × FunControlNet 结构性冲突

`KeyError: 'layout'`。根因：FunControlNet 的 `after_block` 读 `args["layout"]`，
而 TeaCache 构造的 args 不含该键。**无法调参规避，只能二选一** → 该链禁用 TeaCache。

同样高危的节点：`MiniMaxH3InpaintLatent`、`MiniMaxH3SetGenerationMask`、
`MiniMaxH3TimelineSelfLiftSampler`、`MiniMaxH3FiniteLatentContinuation`。

### 9.11.7 节点编号撞号（JSON 静默覆盖）

模型段与功能段用重叠的节点号 → JSON 同名 key 静默覆盖 →
`BasicGuider.model` 与 `.conditioning` 双双指向错误节点。

**object_info 校验发现不了**（每个节点单独看都合法），必须单独查重复 ID。
**预防**：模型 1-4、加速 40-42、功能 43-45、输出 60-63，号段不重叠。

### 9.11.8 TiledSampler 是"替换"不是"接在后面"

`tiled_sampler.py` L228 内部自调 `comfy.sample.sample()`，
9 个必填项是内置 widget。**正确接法是替换 `SamplerCustomAdvanced + BasicGuider +
BasicScheduler + RandomNoise + KSamplerSelect` 这 5 个节点。**

原生画布（≤768×1344）下 tile 网格为 1 块，走整幅采样无额外开销——
它的设计目的是让**大于** 768×1344 的画布保持原生视野。

### 9.11.9 Provider 配置：导入 ≠ 配置完成

`comfyui.ts` L30-34 要求 `verification.status ∈ {nodes_detected, verified}`。
**只 `PUT /profile` 不够，必须再跑 `POST /verify`。**

另两条：
- `refImages.nodeId` 要指向**持有动态槽的节点**（ReferenceToVideo），不是提供图片的 LoadImage
- **preflight 读 Prompt 的 h3Mode，不是 shot 字段** —— Demo 的 Prompt 按 i2va 编译，
  shot 改成 ref2va 后没重编译，就会报「不支持 I2VA」

模式一致性要看三处：`shot.h3Mode`、`prompt.h3Mode`、`supportedModes`（推断值）。

### 9.11.10 导演台两个此前遗漏的能力

| 蓝图 | 独有能力 |
|---|---|
| **Video to Video (Multiframe Reference)** | `AddGuide ×3` 多帧锚定 |
| **Video to Video (Fun ControlNet Union)** | `MiniMaxH3FunControlNetApply` 姿态控制 |

ControlNet 补丁模型本机已就绪（`minimax_h3_fun_controlnet_union_2.0_...safetensors`）。
蓝图是**界面格式**，H3Mise 要 **API Format**，需在前端「Save (API Format)」导出或按拓扑重建。

### 9.11.11 音频链路

H3 联合 latent 可同时解出画面与声音。**只加载 audio VAE 却不接解码 = 成片静音**：

```
SamplerCustomAdvanced.output
  ├── VAEDecode(vae=video_vae)──> images ──┐
  └── VAEDecodeAudio(vae=audio_vae)─> audio ─┤
                                            CreateVideo ─> SaveVideo
```

上游 `audioSupported` 三处硬编码 `false`，已加 `inferComfyUiAudioSupported(workflow)` 修正。
服务用 `tsx src/index.ts` 直跑 TS 源码，**改 `.ts` 后重启即生效，不需要编译**。

### 9.11.12 工具链（本skill 自带）

```bash
# 构建 8 条 API Format 工作流
python scripts/build_workflows.py

# 校验（实时拉 object_info，失败回退本地缓存）
python scripts/validate_workflows.py

# 一键配置 H3Mise Provider（导入 → verify → 确认 configured）
python scripts/setup_provider.py wf_hybrid_api.md

# 真实出片验收（支持多素材：分号或逗号分隔）
python scripts/render_verify.py wf_multiframe_api.md "多帧锚定" "<图1>;<图2>;<图3>"
```

环境变量：`COMFYUI_BASE_URL`（默认 `http://127.0.0.1:8189`）、
`H3_WORKFLOW_DIR`、`H3_WORKFLOW_OUT`、`H3_OBJECT_INFO`。

**校验器七项检查**：节点存在 / 必填齐全（跳过动态槽）/ 连线有效 /
**端口类型（读 output）** / 枚举与数值范围 / **重复节点 ID** / **已知结构性冲突**。

**校验器改完必须做负向测试**——注入已知错误验证它真能拦住，否则只是"看起来在工作"。

## 9.12 Qwen-Image 2.1 一致性链路（2026-10-17 实测，20 项 / 10.6 GB）

前置结论：**能不能靠 LoRA 保持人物/道具/场景一致？该补模型还是补 LoRA？**

- **能，但 LoRA 只解决「同一角色跨图复用身份」**，管不了单图内的构图/光影。
- 本机走 **Qwen-Image-Edit** 通路，不是继续补模型。**Edit 是最高优先级缺口**。
- 已落地 20 项（18 LoRA + 2 ControlNet Union），18/18 命中 ComfyUI 原生命名模式。

> 完整记录（链路图、三接入点、20 项清单、下载坑、未闭环缺口）见
> **`@references/qwen21-consistency.md`**。以下是必须背下来的硬点。

### 9.12.1 一致性四件套（缺一不可）

| # | 手段 | 解决什么 |
|---|------|---------|
| 1 | 角色 LoRA | 跨图复用同一角色身份 |
| 2 | img2img `denoise=0.85` | 单图内构图/光影不漂 |
| 3 | 原生 positive/negative | 负面词真的生效 |
| 4 | Qwen-Image-Edit | 用参考图编辑而非重生成（⚠️ 尚未接线） |

**只用 LoRA**：脸对了但背景/道具/镜头每次都变。
**只用 Edit**：构图锁死，无法批量出变体。
→ 正确做法是 **LoRA 锁身份 + Edit 锁构图 + denoise 调中间值**。

> 补 100 个风格 LoRA 也不能替代一个 Edit 通路。要一致性，**优先接线，不是继续补库**。

### 9.12.2 正确节点链路（照抄，别改）

```
UNETLoader → LoraLoader(可选) → ModelSamplingAuraFlow(shift=3.1) → KSampler
CLIPLoader(type=qwen_image) → CLIPTextEncode ×2 → VAELoader → VAEDecode → SaveImage
```

| 必错点 | 后果 |
|--------|------|
| 用 `ModelSamplingFlux` | 出图糊 / 结构崩 |
| `CLIPLoader.type` 填 `qwen3vl` 或留空 | 文本编码器加载失败 |
| 用 `EmptyLatentImage` | 应为 **`EmptySD3LatentImage`** |

### 9.12.3 🔴 `/prompt` API 契约（踩了三轮）

```python
prompt = {
    "1": {
        "class_type": "UNETLoader",      # 是 class_type，不是 type
        "inputs": {"unet_name": "...", "model": ["2", 0]}   # ★ 引用必须是 str
    }
}
```

| 尝试 | 写法 | 报错 |
|------|------|------|
| ① | prompt 传 **list** | 500 `'list' has no attribute 'items'` |
| ② | dict 但节点用 `type` | 400 `missing_node_type` |
| ③ | `class_type` 对，引用写 `[2,0]`(int) | `KeyError: prompt[2]` |

根因（`comfy/execution.py:943`）：JSON 序列化把顶层 key 统一变成 str，
而 `o_id` 直接取自 `inputs` 里的 `[2, 0]` → 必然 KeyError。

**⚠️ 这个 KeyError 报在下游节点上**：实测「SaveImage 失败、details=9」，
真实错误在 node 9 自己身上。**看 `details=<数字>`，那才是真凶节点 id。**

### 9.12.4 🔴 Qwen LoRA 一转换都不需要（我推翻过自己的结论）

曾判定「本机 Qwen LoRA 是 diffusers 布局、必须转前缀」并写了转换器。
**那个结论是错的，而且转换器产出了坏文件。**

真相（读源码）：
1. `comfy/lora.py:326` QwenImage 分支每条 key 注册**两个别名**（带/不带 `transformer.`）→ diffusers 前缀本就支持；
2. `comfy/weight_adapter/lora.py` 的 `LoRAAdapter.load` 支持 **6 种命名模式** → **实测 18/18 全命中**。

翻车原因：把 `.lora_A.default.weight` 当普通 `.lora_A.weight` 做 `.replace()` →
产出 `.lora_down.default.weight`，而 `.default` 是**第 6 种独立模式**，转换反而把能用的文件改坏。

**两条铁律**：
- **不要对 Qwen LoRA 做前缀转换**（`_compat.safetensors` 一类转换产物已全部删除）。
- **`.alpha` 不能丢**——它是 baked-in 强度系数（实测 8/128/205，不是 1），`lora.py:41` 会读。

判定脚本顺序陷阱：模式 5（`.lora_A` 无 `.weight`）是**子串匹配**会误命中所有 `.lora_A.weight`，
必须排到最后。顺序反了会把 18/18 误判成 0/18。

### 9.12.5 实机 A/B 才算验证（可复用）

**「节点里能选到」≠「LoRA 生效」**。同 seed / 同 steps / 同 prompt，只换 LoRA 槽，
断言两张图 **md5 互不相同**。本轮 5/5 通过，AnimeFlat/Inkling 肉眼确认风格变化明显。

⚠️ md5 不同只证明「像素有变化」，**不证明「变化是想要的」** → A/B 后必须人眼过一遍。

### 9.12.6 强度叠加规则（本轮实机踩出）

角色 LoRA + 风格 LoRA **不要同时拉满**（都是 192–224 rank，叠加会互相拉扯变形）。
**总强度 ≤ 1.2**。另外 turbo LoRA 配套 8 步采样，挂了 turbo 又跑 30 步会过曝。

### 9.12.7 本机脚本

```bash
# 按 comfy 源码规则判定 LoRA 兼容性 + 出注册表（只读，不改模型）
python scripts/qwen21_lora_audit.py
python scripts/qwen21_lora_audit.py <你的ComfyUI目录>/models

# 实机 A/B 出图 + md5 比对（需 ComfyUI 在 8189）
python scripts/qwen21_ab_test.py

# curl 版下载器（断点续传 + safetensors 头校验）
python scripts/qwen21_download.py <你的ComfyUI目录>/models
```

下载两条坑：① `huggingface_hub` 的 lock 清理会触发本机安全钩子（一次删 ≥50 文件强制确认），
跑到第 10 项就停 → 换 curl 直写最终路径；② 文件名含逗号/空格必须 `quote(path, safe='/')`，否则 404。

## 9.13 导演台前端与风格注入（2026-10-17）

单文件应用（`director_web.py`，8099）+ `stylelib` / `prompt_bridge` 的实战坑。
> 完整记录见 **`@references/director-web-lessons.md`**。最高频的四条：

| 坑 | 根因 | 修复 |
|---|------|------|
| 风格列表空（`styles=0`） | 风格库是**活动项目级**数据，代码目录 ≠ 数据目录 | 先 `bootstrap_env()`（模块名就是 `projects`，无前缀） |
| 点镜头弹**静态小图**不是视频 | `boot()` 全局 `img` 委托抢走了 `.sc-thumb` | `if(img.closest('.sc-thumb')) return;` |
| 画廊卡片**相邻行重叠** | grid 子项 `overflow:hidden` 使其成为滚动容器 | `grid-auto-rows:min-content; align-items:start` |
| FL2VA **漏注**风格 | 该模板无 `{visual_block}`；且 `format(mid_block=...)` 会覆盖局部值 | 加独立占位符 `mid_block_final`（**kwarg 同名传两次 = 静默覆盖**） |

其他已沉淀：JS TDZ（状态声明早于函数调用）、PIL RGBA 必须走独立图层 `alpha_composite`
（直接 Draw 是覆盖不是混合）、`inject_style_prompt` 必须幂等、**验证脚本会污染持久 `active_style`
必须先快照后还原**。

### 9.13.1 🔴 环境约定：代码目录 ≠ 数据项目

代码目录 `THEOH3_ROOT` 与数据层 `THEOH3_ROOT\data\` **必须分开看**。
（若你的代码目录还在含中文的工作区里，建议迁到一个**纯 ASCII 路径**——
原因见 §9.13.2：中文路径一旦被 ASCII 重编码，`cd` 必然失败。）

| 项 | 值 |
|---|---|
| **代码目录** | `THEOH3_ROOT`（建议纯 ASCII 路径） |
| **数据目录** | `THEOH3_ROOT\data\`（代码目录下的 `data\` 子目录） |
| 项目容器 | `THEOH3_ROOT\data\projects\<项目名>-<id>.h3studio\` |
| 数据根覆盖 | 环境变量 `THEOH3_PROJECTS_ROOT`（默认走上一条） |
| `director_web.py` | 单文件服务，体量随版本变化，不必记忆行数 |
| 端口 | 导演台默认 8099 / ComfyUI 默认 8189，**以本机实际监听为准** |

**🔴 当前活动项目会漂移**——站在代码目录里跑脚本，
`bootstrap_env()` 返回的可能是完全不同的另一个项目。
活动项目是**全局状态**，与工作目录无关。
在 A 项目目录里改 B 项目数据，会误判成"代码写错了"。

```python
import projects as PRJX
info = PRJX.bootstrap_env()
print('PROJECT =', info['title'], '|', info['dir'])
assert '目标项目名' in info['title'], '先在导演台切换活动项目'
```

**任何写数据的脚本开头都要打印并断言项目身份。**

### 9.13.2 🔴 纯 ASCII 原则适用于「输出文本」，绝不适用「路径」

2026-10-17 排查「8099 开机不自启」时挖出的根因，值得单独记：

安装脚本 `install_autostart.bat` 生成启动器后，为了规避中文控制台乱码，
做了这么一步：

```bat
powershell -Command "[IO.File]::WriteAllText($p,$s,[Text.Encoding]::ASCII)"
```

而生成的内容里含中文目录名 `…\<工作区>\<项目中文目录名>`，
于是路径被写成：

```bat
set "APPDIR=X:\...\<工作区>\?????????????"
cd /d "%APPDIR%"      ← 必然失败
```

`cd` 失败 → python 在错误目录启动 → 找不到 `director_web.py` → **服务从来没自启成功过**。

**三条规则**：

1. **纯 ASCII 只管输出文本**（日志、提示、状态行），**不管路径**。
   路径必须原样保留；要消歧义，靠"运行时探测"而不是"编码转换"。
2. **不要用 `echo` 逐行生成 bat**。`for /d %%D` 得写成 `%%%%D`，
   `|` `>` `^` 全部要转义，错一个字符就是"生成了看起来对但跑不起来的脚本"。
   改为**模板文件 + `copy`**，模板可单独测试。
3. **生成物落盘时用 `encode('ascii')` 让它硬失败**，
   而不是静默把非 ASCII 替换成 `?`。静默替换是最坏的结果——
   文件"存在"、看起来"正常"、但永远跑不通。

现在的做法：启动器模板 `THEOH3_ROOT\launcher_template.bat`（纯 ASCII + CRLF），
主路径固定为你自己的 `THEOH3_ROOT`，旧工作区仅作回退扫描，模板里不出现任何非 ASCII。

**⚠️ 验证含 `start` 的 bat 时**：绝不能用 `subprocess` 的 PIPE 捕获输出。
`start` 拉起的长驻进程会继承管道句柄，父进程会一直等它退出，
表现为"脚本卡死 / 被 SIGTERM"。**重定向到文件**即可（与开机自启场景一致）。

验证：浏览器冒烟 44 条（画廊）+ 25 条（镜头视频），**要求零 console error 且连续两次全绿**。
已知缺口：18 张风格封面仍是程序化占位图，不是真实作品参考图。
