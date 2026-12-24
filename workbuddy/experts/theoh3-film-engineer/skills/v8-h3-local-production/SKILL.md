---
name: v8-h3-local-production
version: "1.1.0"
display_name: H3本地短片生产v8实战
display_name_en: H3 Local Short-Film Production v8
description: "本地 MiniMax-H3 影视级短片生产 v8 实战沉淀：一句话铁律（首帧决定 I2V）、环境基线（ComfyUI 0.45/torch 2.11+cu130/896×512/5+17n/20 步/CFG 1.0 无负面/显存 SAFE/ABORT 阈值）、模型清单（nvfp4 FL2VA/Ref2VA + H3-Image w4a8 + 专用 PE 编码器 + 24ch VAE + FunControl 2.0）、五条生成路线（I2VA/FL2VA/AddGuide/FunControl 124帧/plate冻结法）、生产流水线、验收硬指标（接缝≤8/伪字=0/-16 LUFS/史实卡+下集钩子）、16 条血泪坑、组件版本坑（Studio/Latent-Relay/audio-T8/tela/SageAttention）、决策记录（v3.1→v8）、附录 F 全本地生产链（H3-Image 33B 官方链 / i2v 镜 / 本地 TTS / 装配验收 / 工作台 / tela）、附录 H 后期链路（SeedVR2 超分 / RIFE 补帧 / acceptance_gate 10 项 / 30 维 rubric v3 / 静帧→i2v 微动根治 PPT 感 / 10 条新坑）。当用户要求 H3 本地出片/环境基线/生成路线/踩坑排查/超分补帧/成片验收/治 PPT 感时使用。"
description_zh: "本地 MiniMax-H3 影视级短片生产 v8 实战：铁律、环境基线、模型清单、五条生成路线、生产流水线、验收硬指标、16 条血泪坑、组件版本坑、决策记录、全本地生产链（图像/视频/音频/装配/工作台/tela）、后期链路（SeedVR2/RIFE/10 项闸门/30 维评分/微动治 PPT 感）与 10 条新坑。"
description_en: "v8 production playbook for local MiniMax-H3 short-film generation: iron rules, environment baseline, model inventory, five generation routes, production pipeline, acceptance metrics, 16 pitfalls, component-version traps, decision log, full local chain (image/video/audio/assembly/workbench/tela), post pipeline (SeedVR2 upscale, RIFE interpolation, 10-item acceptance gate, 30-dimension rubric v3, still-to-i2v motion to kill the slideshow feel) and 10 new pitfalls."
author: theoH3
agent_created: true
category: "video"
allowed-tools: "Bash,Read,Write,Glob,Grep"
user-invocable: true
---

# SKILL：本地 MiniMax-H3 影视级短片生产（v8 实战沉淀）

> 适用：RTX 5080 16GB / ComfyUI / 纯本地。目标：把"一次抽卡 3–4 分"的直出，稳定做到 8 分档可看短片。
> 本文件是 2026-12 全程实战（某历史短剧项目v3.1→v8）的操作、方法与踩坑总结。

## 0. 一句话铁律

**首帧决定 I2V 的一切；提示词改不动首帧；能出图先出图、能合成不硬抽；没跑通的不算"可用"；未过 8 不开机成片。**

## 1. 环境基线（已验证）

- ComfyUI 0.45.x，:8189；torch 2.11.0+cu130；Python 3.13（venv `ComfyUI目录\venv`）
- 启动参数：`--reserve-vram 1.5 --bf16-unet --disable-comfy-compiler --disable-pinned-memory --disable-smart-memory --vram-headroom 0.5`
- 分辨率：生产 **896×512**，24fps，帧数 **5+17n**（124/141/158），20 步；960×544 只给关键镜（+100% 耗时）
- 采样：res_multistep/simple、shift_video 12 / shift_audio 3、CFG 1.0（无负面通道）
- 显存：peak 14.6–15.1GB@124f；SAFE 14.31GB；ABORT 14.95GB
- 草稿档：Turbo LoRA 4 步（144s/条；v1.2 已验证），正式 20 步
- 加速：`H3SparseAttention(video_budget=0.85)` + `H3MemoryOptimization(chunk_rows=2)`；SageAttention 在 cp313 无预编译 wheel（Windows 需源码 + VS BuildTools 提权）

## 2. 模型清单（谁真能跑）

- 视频：`MiniMax_H3_FL2VA_pruned_nvfp4`（12.53GB）、`MiniMax_H3_Ref2VA_pruned_nvfp4`（12.53GB）；w6a8 更大不优先
- 图像：`minimax_h3_image_pruned_w4a8.safetensors`（12.55GB）+ **24 通道** `minimax_h3_image_vae_fp16`（1.17GB，`post_quant_conv` 24→24 已验证）
- TE：视频用 `qwen3vl_32b_minimax_h3_nvfp4_awq`；**H3-Image 必须用专用 `qwen3.8_27b_minimax_h3_image_pe_w4a8_gptq`（17.29GB）**
- FunControl：`minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot`（4.32GB）
- 草稿 LoRA：fl2v_turbo_4step v1.2（v1.3 下载损坏需重下校验）；ref2v_turbo_4step v0.1；Fusion v1.0（待验）
- GGUF：`minimax_h3_image_pruned-Q4_K_M.gguf`（12.72GB，需架构补丁，见 §7）

## 3. 五条生成路线（按镜型选）

| 路线 | 用法 | 已验证 |
|---|---|---|
| A I2VA | `MiniMaxH3ImageToVideo(first_frame=plate)` | ✅ 主力 |
| B FL2VA | 首尾帧、同机位、只改一个可达状态、写连续中间路径 | ✅（/7 两态） |
| C AddGuide | 任意帧钉锚（frame_idx + image + vae） | ✅ A@0/B@82 命中 |
| D FunControl | RepeatImageBatch 生成 124 帧控制视频 + ApplyT8Advanced（strength 0.85） | ✅ 正反打双人 |
| E plate+2.5D/冻结法 | 静物/人群镜；人群冻结、只留 1 人动、雾层漂移 | ✅ 已验 |

弃用：MotionBridge latent 桥接（H3 复合 latent 不接受普通 VAEEncode；接缝 43.58 失败）；单图当控制视频（会把 canny 线框烧进画面）。

## 4. 生产流水线

1. **plate/首帧**：MOSS t2i（正向约束：blank unmarked / no text / 无现代物）→ 质检（伪字=0、双人可辨、数量可数）
2. **生成**：按 §3 选路；**per-shot 独立 seed**，禁止全片同 seed
3. **后处理**：后处理脚本裁前 2 帧（首帧叠影）+ 保留 H3 原生音轨 + faststart
4. **衔接**：I2V 末帧续接（接缝实测 3.23/亮度 1.9，阈值 ≤8）；LRA 30s 安全批准点
5. **声音**：H3 原生声 → Qwen3TTS VO → SRT 字幕 → BGM/主题歌 → loudnorm -16 LUFS（VO 不能被雨声压过；实测被压 7–18dB 必须重混）
6. **装配**：45s 主题歌字幕片头 + 正片 + PIL 卡（宋/楷、单行≤14 字、背景铺满）
7. **验收**：16 项门槛 + 五组专家复评 ≥8 才开机

## 5. 验收硬指标

- 双人镜：双人可辨、脸不入焦、halo<2px
- 数量镜：可数（5+3 / ≥7 / 3 箭）
- 接缝：#A 末帧 vs #B 首帧色差/亮度差 **≤8/255**
- 伪字：可辨字命中必须 0（否则纯色无字/重出）
- 音频：-16 LUFS ±1，VO 不被环境压过；无重叠
- 节奏：特写 ≤25%、有 ≤2.5s 短镜、镜长差 ≥1.2、主角占比 ≤35%
- 结尾：片尾史实卡 + 下集钩子都入片

## 6. 下载与依赖（国内可达）

- `HF_ENDPOINT=https://hf-mirror.com`；GitHub 走 `https://gh-proxy.com/https://github.com/...`；模型也可从 ModelScope（如 `Wuli-art/MiniMax-H3-Turbo`）
- **大文件用多连接 Range 并行下载器**（6–12 路、16–32MB 块、每块重试），单连接会 1–2GB/h 卡死
- 每次下载后**必须校验**：字节数对 HEAD Content-Length；safetensors 用 header 可解析；LoRA 加载报 "extends past end of file" = 文件不完整
- 不要同时跑两条大下载（互相抢带宽导致双停滞）

## 7. 踩坑清单（按血泪程度）

1. **custom_nodes 根目录禁止放诊断脚本**：会被当节点 import，联网/阻塞导致 ComfyUI 启动卡死（表现为 `[vram-cap]` 后无 "Starting server"）
2. **ComfyUI-GGUF 的 `IMG_ARCH_LIST` 是 set 不是 dict**：误写 `"arch": "flux"` 直接语法错误、整个节点包消失（节点数 2896→2890 就是信号）
3. **H3-Image 6 步固定配方**：steps=6、cfg=1、euler、simple、denoise=1；KSampler 报张量错多半是 TE/VAE 不配套（必须 PE 编码器 + 24ch VAE）
4. **GGUF 需 pdd_sigmas**：`MiniMaxH3ImageModel.__init__() missing pdd_sigmas` → 从原生 w4a8 metadata 注入 `[1.0,0.9675,0.8875,0.75,0.5328,0.232,0.0]`（已完成补丁）
5. **模板 JSON 两种格式**：UI 格式有 `nodes/links`（含 UUID 子图，不能直接 POST）；API 格式是 `{id:{class_type,inputs}}`，可能有 `_meta` 键要过滤；`h3_i2v.json` 是 API 格式
6. **杀进程别按命令行字符串匹配**：会把执行该命令的 runner 自己杀掉（exit -1）；用动态拼接模式 + 排除自身 PID + 只杀 python.exe
7. **PowerShell `Out-File` 写 Python 脚本带 BOM**：严格解析会报 U+FEFF；用 `utf-8-sig` 读、`utf-8` 无 BOM 写
8. **改分片数会丢进度**：N=6 改 12 时旧分片不匹配，全部重下；改参数前先评估
9. **重复下载会覆盖完整文件**：同一路径被新进程以 "wb" 打开即截断（LoRA 变 0 字节）；启动新下载前先杀旧进程
10. **I2V 里提示词改不动首帧**：首帧有多余蜡烛/人脸，写 "no candles" 无效 → 重出首帧（某过肩镜头的教训）
11. **伪字是文生图老毛病**：旗/纸/门板易长字；"blank unmarked" 只降低概率，必须 OCR 闸或 PIL 叠字
12. **FL2VA 首尾帧机位/尺度差异大必跳**：A/B 要同机位同尺度、只改一个可达状态
13. **VO 被环境声埋**：H3 原生雨声很响，VO 必须单独提电平并降环境（实测 7–18dB 差）
14. **正片忘了烧字幕**：主题歌片头有歌词，正片 0 字幕是评审硬伤（现已烧入）
15. **结尾少下集钩子**：下集钩子卡必须入片，不能只放史实卡
16. **"150s+2K、6GB 显存、+81% 快"这类标题/宣传数字不能当验收依据**：必须本机同场景 A/B

## 8. 组件版本与坑（本机）

- H3Studio alpha.20：仅作首帧辅助，采样链不依赖
- Latent-Relay 已装（H3RelayLatentSave/Load/Upscale），多段链待验证
- audio-T8（1.105.0）口型路线待验证
- tela（C++/CUDA 引擎）：Windows fatbin 支持 sm_120；NVFP4 权重 12.84GB/个；磁盘最小 ~66GB、推荐 ~105GB；无 ComfyUI 节点；音频表现需实测
- SageAttention：cp313 无 wheel；源码需 CUDA Toolkit（已装 13.5）+ VS BuildTools（提权阻塞）；失败回退 Sparse 0.85
- 清理原则：删文件前先确认路径、只删已确认无用；清理后释放空间要记账（本次已清 ~17GB）

## 9. 决策记录（避免重犯）

- v3.1/v2.2/v6/v7 因"某场景镜头无意义/单人无搭档/同一场景 7 镜/伪字/现代物/声画错位"被判废 → v8 改为正反打 + 双人过肩 + 冻结法 + 首帧优先 + 每镜验收
- v7 复评 5.5–5.8：主要扣分在缺失镜、某单人镜、某贴边镜、VO 被压、结尾无下集钩子
- 任何"能力 PASS"必须有产物路径 + 数值指标（时长/显存/接缝/OCR），否则只是"计划"

## 10. 图像资产主路线（2026-12-06 更新）

- **H3 still = FL2VA 单帧**（Fizgig-H3-Still 工作流）：`UNETLoader(FL2VA nvfp4)` + `CLIPLoader(qwen3vl nvfp4, type=minimax)` + `VAELoader(video vae fp16)` + `MiniMaxH3ImageToVideo(prompt)` + `FizgigH3StillLatent(w,h)` + `SamplerCustomAdvanced`(er_sde, simple, 20步) + `FizgigH3StillDecode`；约 18–21s/张，16GB 稳定。
- 文字：短文字（1–6 字）可靠；长正文会伪文 → 留白 + PIL。
- 已停用：MOSS 文生图、Qwen2.1/Qwen-Image、Z-Image（不再参与主流程）。
- 资产批量：≥10 抽/资产，专家合格才入库，上限 100 抽；旧资产归档不删除。


---

# 附录 F：v8 全本地生产链（2026-12-06 实测）

## F1 图像资产（H3-Image 33B 官方链路）
- DiT `minimax_h3_image_pruned_int8_convrot`（20.98GB）/ 主 TE `qwen3vl_32b_minimax_h3_int8_convrot`（27.14GB）/ 扩展器 `qwen3.5_9b_w4a8_gptq`（7.34GB）/ VAE `minimax_h3_image_vae_fp16`（1.17GB）。
- 官方 18 节点图（含 TextGenerateV2 扩展器）；`switch=False` 为官方默认；用实例 widget 注入 prompt。
- Realism 采样：`H3RealismKSampler(mode="spectral + texture 8 (richest detail)")`，1344×756/1536×864（16:9）。
- **动态 combo 写法**：`sampling_mode="on"` + 点号子键 `sampling_mode.temperature` 等（PE 开时）。
- 文字能力：短字（1–6 字）可靠；长正文伪文 → 留白 + PIL。
- 抽卡规则：每资产 ≥10 抽，单资产 <8 分重抽（≤100）；接触表 + `tools/acceptance_gate.py`。

## F2 视频镜（H3 i2v，896×512 / 124f / 24fps）
- 模板 `templates/h3_i2v.json`；首帧 `LoadImage` + `MiniMaxH3ImageToVideo(first_frame)`；**原生带 AAC 音频**（雨声/火声可直接做环境声）。
- 生成约 **208–235s/条**（16GB 串行）；单条 ≤158f（6.58s）。
- 静帧镜用 `zoompan`（d=帧数）做真推镜，避免 PPT 感；`freezedetect` 验收（目标 <10%）。

## F3 音频
- VO 本地合成：`FB_Qwen3TTSCustomVoice`（1.7B，speaker=Uncle_fu，language=Chinese）→ SaveAudio；素材在 `_stage/.../vo`。
- 混音：视频原生音频 + VO `adelay` + `amix` + `loudnorm=I=-16:TP=-1.5`。

## F4 装配与验收
- EDL：`shot_prompts_18_v8.json`（21 单元 104.31s）+ `edl_v8.json`。
- 装配：`tools/ep1_audio_assembly.py`（分段→concat→VO）；调色+字幕：`tools/ep1_grade_subs.py`（黑位 0.015/contrast 1.08/gamma 1.03、白字黑边 22px）；冲击帧：`drawbox ... enable='between(t,x,x+0.08)'`。
- 闸门：`tools/acceptance_gate.py`（时长/画幅/帧率/音轨/峰值/哈希）；连贯：`tools/ep1_continuity.py`（转场亮度跳变）。

## F5 工作台与巡检
- `workbench/rubric.json`（30 维 v3 严谨评分）+ `rubric_baseline.json`（优化前初始分）；
- `tools/wb_rubric.py` 重算总分/门槛（不覆盖分数）；`tools/wb_gen.py` 生成 `index.html`；
- 门槛：总分 ≥8.0 且 关键四维（导演叙事/剧本/考据/H3链路）≥8.5 且 无维 <6 才允许渲染；当前 **7.08**（禁止渲染）。
- 巡检：每 10 分钟（30 维打分 + 工作台刷新 + 串行推进）。

## F6 tela
- `tela doctor` 通过：把 `TELA_MODELS` 指向 junction 目录（ComfyUI 模型库），PATH 注入 ffmpeg；可用 NVFP4 12GB 做 A/B（尚未跑生产）。


---
# 附录 G：Work Buddy 更新索引（2026-12-07）
- 详细总结与技能/专家更新：**见本文件附录 H**（后期链路与验收体系）。同一批内容在 `minimaxh3-drama-tool` 技能里另有一份面向批量出片的落点，两边同源；本包内请以附录 H 为准。
- 三日成果：H3-Image 33B 官方链、三章 5分56秒 1080p、终审 7.90、10 项闸门、30 维工作台、静帧→i2v 微动、RIFE 实测、tela doctor
- 关键坑：子图 widget 层、错章映射、E 路线覆盖、GPU 串行、SeedVR2 batch=1、多次编码、BOM


---

# 附录 H：后期链路与验收体系（2026-12-07 实测）

> 本附录来自 2026-12-05~12-07 三天全片生产（EP1/EP2/EP3）的实测沉淀。
> **与附录 F 冲突时以本附录为准**（F 是 12-06 快照，H 补充并修正了其中 3 处）。

## H0 对附录 F 的三处修正（先读这段）

| # | 附录 F 原写法 | 修正为 | 原因 |
|---|---|---|---|
| 1 | F2「静帧镜用 `zoompan` 做真推镜，避免 PPT 感」 | **zoompan 也会被读作幻灯片**，静帧必须走 i2v 微动（或至少视差 + 快切） | 三天实测：plate+zoompan 全片 24 镜被判「PPT 感」，改 i2v 微动后消除 |
| 2 | F1「`switch=False` 为官方默认」 | **PE 启用时必须 `ComfySwitch=True`**，链路 `TextGenerateV2→JsonExtract→StringReplace→Switch→conditioning.prompt` | 只写 `sampling_mode="on"` 不接 Switch，扩展器输出没进 conditioning |
| 3 | F2「生成约 208–235s/条」 | 按帧数分档：**124f ≈ 200–225s；141f ≈ 255–300s**（16GB 串行） | 141f 比 124f 多 30%，不能套同一个区间 |

## H1 SeedVR2 超分

```bash
upscale_video.py --engine seedvr2 --resolution 1080 --batch-size 1 --overlap 2
```

- 1080p / 5s ≈ **360–410s**。
- **batch>1 必 OOM**（16GB）。这是硬线，不要试图用 `--batch-size 2` 提速。
- `--overlap 2` 是接缝质量的关键，不要省。

## H2 RIFE 补帧

节点链：`VHS_LoadVideoPath → FrameInterpolationModelLoader(rife426) → FrameInterpolate(×2) → VHS_VideoCombine(48fps)`

- 1080p / 5s ≈ **289s**；**整片约 5–6 小时**，只能夜间跑。
- 产出 48fps。**先确认成片确实需要 48fps 再跑**——补帧不提升内容质量，只提升流畅度。
- 与 H1 叠加顺序：先 SeedVR2 超分到 1080p，再 RIFE 补帧。反过来会让超分耗时翻倍。

## H3 acceptance_gate 10 项闸门

`tools/acceptance_gate.py` 逐项硬判，任一不过即拦：

| # | 检查项 | 判据 |
|---|---|---|
| 1 | 时长 | 与 EDL 预期一致 |
| 2 | 画幅 | 目标分辨率精确匹配 |
| 3 | 帧率 | 24fps（或补帧后 48fps） |
| 4 | 音轨 | 存在且非静音 |
| 5 | 峰值 | 无削波 |
| 6 | **真实帧数** | 逐帧解码计数，**不信容器声明值** |
| 7 | LUFS | -16 ±1 |
| 8 | 黑帧 | 无意外黑帧 |
| 9 | 字幕重叠 | VO 与字幕时间轴不冲突 |
| 10 | 哈希 | 产物入哈希台账 |

另有 `tools/ep1_continuity.py`：**20 个转场的亮度跳变**检查（接缝硬指标 ≤8/255 的自动化版本）。

> **第 6 项「真实帧数」是本轮新增的**——容器声明帧数与实际解码帧数可以不一致，
> 只查容器值会放过「少帧但播放器不报错」的成片。

## H4 30 维 rubric v3（工作台评分）

- `workbench/rubric.json`：30 维 v3 严谨评分；`rubric_baseline.json`：优化前初始分（用于对比）。
- `tools/wb_rubric.py` 重算总分与门槛（**不覆盖分数**）；`tools/wb_gen.py` 生成 `index.html`。
- **放行门槛（三条全满足才允许渲染）**：
  1. 总分 ≥ 8.0
  2. 关键四维（导演叙事 / 剧本 / 考据 / H3链路）≥ 8.5
  3. 无任何一维 < 6
- 巡检节奏：**每 10 分钟**（30 维打分 + 工作台刷新 + 串行推进）。

> 门槛不是目标。EP1~EP3 终审五轮：**7.19 → 7.38 → 7.58 → 7.66 → 7.90**，
> 差 0.10 未过线，仍判 REVISE。**未过 8 不开机成片**这条铁律没有被打破过。

## H5 静帧 → i2v 微动（根治「PPT 感」）

**判据**：任何 plate + zoompan / 静态增益都会被观众读作幻灯片。

**解法**：对静帧 plate 走 i2v，用**具体运动物**写 prompt，而不是写「镜头运动」：

| 有效（写具体运动物） | 无效（写抽象运镜） |
|---|---|
| 火焰跳动 | 缓慢推进 |
| 雨丝斜落 | 镜头缓缓移动 |
| 披风被风掀起 | 轻微晃动 |
| 推轨（配合前景位移） | 呼吸感 |

**冻结检测**：帧差 < 1.0 判为静止。用帧差做量化验收，不要靠肉眼估。

**本轮改造量**：EP1 10 镜、EP3 8 镜、EP2 6 镜；EP2-S01/S09/S16 待补齐。

## H6 坑库（10 条，本轮新增）

1. **模板子图**：官方模板是 subgraph，必须展开 `definitions.subgraphs`，
   **实例的 `widgets_values` 才是用户输入**（prompt / 分辨率 / 开关），内部节点不是。
2. **静帧 = PPT**：见 H5。冻结检测用帧差（<1.0 为静）。
3. **映射补丁失效静默**：脚本里 `"K":r"..."` 与 `"K":find(...)` 两种写法，
   **替换要双模式**；改完必须 grep 验证 + 重建后比对 SHA（**SHA 相同 = 没生效**）。
4. **E 路线覆盖**：`SR_OVERRIDE` 必须对 A 和 E **双路线**生效（`or sid in SR_OVERRIDE`）。
5. **GPU 串行**：同时跑两个生成脚本 → 排队超时（120s/次 error）。**必须单批单脚本**。
6. **ComfyUI 双进程是 launcher + worker**，不是重复实例；**杀进程只杀非监听者**。
7. **SeedVR2 batch=1**（16GB），否则 OOM。
8. **多次编码**：分段 → concat copy → 调色 → 再 concat = **3 代损失**。
   最终只做**一次**终编码（CRF16/20 + grain）。
9. **BOM**：PowerShell 写文件带 U+FEFF 会毁 JSON/脚本。**一律 utf-8 无 BOM**。
10. **终端 GBK**：中文输出乱码不代表文件坏；用 read 工具核验。

## H7 装配 / 调色 / 字幕 / 冲击帧

- EDL 三章各 ~104s（104.31s/章 × 3 章 + 45s 主题歌 ≈ 5 分 56 秒）。
- 装配：分段 1080p → concat → **一次终编码**（CRF16/20 + grain）。
- 调色：黑位 0.015、contrast 1.08、gamma 1.03。
- 字幕：微软雅黑 FontSize 30、白字黑边 3、MarginV 40。
- 冲击帧：`drawbox=...:color=white@0.85:enable='between(t,73.70,73.78)'`。

## H8 本地 TTS + 混音

- VO：`FB_Qwen3TTSCustomVoice`（1.7B，speaker=Uncle_fu，language=Chinese）→ SaveAudio。
- 混音链路：视频原生音频 + VO `adelay` + 雨底循环（0.20）+ 主题垫乐（0.35，淡出）
  + `loudnorm=I=-16:TP=-1.5`。
- **H3 i2v 原生 AAC 音轨可直接当环境声**（雨声/火声），不必另配环境音。

## H9 资产重做与接触表

- 43 类接触表评分：**6 PASS / 37 REDRAW**，按**硬伤簇**重抽
  （灯 / 狼筅 / 长城 / 日式盔 / 现代物）。
- 抽卡规则（与 §10 一致）：每资产 ≥10 抽，单资产 <8 分重抽（≤100）。
- **重抽按簇不按单张**：同一硬伤簇一起重抽，比逐张补效率高。

## H10 下一阶段待办（技术债）

1. V25（EP3 微动真正生效）重建 + 六审，目标 ≥8.0
2. 全片 RIFE 48fps（夜间 5–6h）
3. EP2-S01 / S09 / S16 微动补齐；白昼旗 plate
4. 主角 PI：同一角色所有镜统一同脸（已部分完成）
5. **PE 接入 i2v 生成链**（技术债，尚未闭环）
6. EP2/EP3 各 8 镜第二抽与选片归档
7. 交付包 README / 归档 / 哈希清单最终化
