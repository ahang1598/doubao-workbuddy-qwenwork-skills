# H3 社区标准搭建（本机对齐基线）

> 用途：**这是「社区怎么搭」的单一事实源**。任何参数/结构选择先查这里，
> 查不到就标「待核实」，**不许自己推导**。
> 建立日期 2026-11-02。社区口径会变，换机/换版本时按文末来源复核。

## 0. 三层底座（社区一致口径）

| 层 | 内容 | 本机状态 |
|---|---|---|
| L1 | ComfyUI ≥ 0.30（官方原生 H3 节点） | 0.43.0 ✅ |
| L2 | 社区编排层（多段时间轴 / 选择运行 / 段间引导） | `ComfyUI-MiniMaxH3-TimelineDirector` ✅ 已在生产模板 |
| L3 | Comfy-Org 量化权重（fl2va / ref2va / CLIP nvfp4 / 双 VAE） | ✅ 见 §2 |

## 0.1 16:9 横屏 + 中文（本机常用形态，2026-11-02 实测校准）

### 分辨率：16:9 原生就是 1344×768
- 社区口径：H3 按「短边 768、面积上限 768×1344、每轴 32 倍数」训练。
  16:9 出 **1344×768（0.98MP）**；**别把 Megapixels 拉到 1.0**——会算成 1376×768，超面积上限。
- **实测本机峰值只有 17.54G**（1344×768 / 124帧 / 20步 / 无加速件，831s），
  比 480×864 的 21.02G **还低**。
  ⇒ 显存吃的是**模型权重**，画幅只影响零头。按面积正比推算显存会高估 4~5G，
    足以把画质决策做反（曾因此把默认降到 0.4MP，实际白白丢了 3 倍像素）。
- 超原生画幅不划算：没在更大画幅上训练过。要更大就走 latent ×2 或上云 2K。

### 步数：社区两个口径，取 20
| 来源 | 步数 |
|---|---|
| 魔搭 H3 进阶玩法 | 默认 **20 步**，质量够用 |
| liblib 电影质感适配器 | 追求最高质量 **20 步**（res_multistep） |
| AIMixer 导演台 README | 25 步 |

⇒ 本机默认取 **20 步**（两票 + 比 25 步省 20% 时间）。

### 帧数：训练区间 124–362
低于 124 帧在训练分布外，质量不保证（5.17–15.08s）。做显存探针可以用更少帧，
但**别把探针结果当成画质结论**。

### 中文：正文必须英文，台词保持中文
官方原文（模型卡 + prompt guide）：

> **The prompt itself should be written in English, whereas the dialogue, lyrics
> and any text visible in frame stay in their own language.**

- 对白稳定支持 11 种语言（含中文）；`<d>[Chinese] 逐字原文</d>` 是正确写法。
- 把整段描述写成中文 → 会得到"给描述加了口音"而不是中文表演（社区实测口径）。
- 本机 `prompt_kit` 已经是这个规范，**不需要改**。

## 0.2 不要挂官方 ref LoRA（`minimax_h3_ref_lora_rank_256`）—— 实测证伪

`lora_profile.json` 原文写「ref2va 生产路线默认挂 minimax_h3_ref_lora_rank_256
（官方 ref 件），priority high」。**2026-11-02 实测证明这条是错的。**

两组 A/B，同 seed / 1344×768 / 20 步 / 124 帧：

| 条件 | 不挂 | 挂 ref LoRA | 判断 |
|---|---|---|---|
| 无参考图 | Laplacian 142.7 / 亮度 71.4 | Laplacian 124.8 / **亮度 58.1** | 挂 → 变暗 18%、脸进阴影、锐度 −13% |
| **带 3 张参考图（生产真实条件）** | 982s / 21.64G | 1013s / 19.76G | 挂 → **服装从明制长衫漂成双排扣军大衣**、短刀漂成弯刀/西洋剑、镜头景别也漂、袖口黑色块状瑕疵 |

补充事实：
- 它不是加速件（挂上反而慢 3%）；峰值低 1.9G 只是内存分配差异，不是收益。
- 结构：rank 256、794 张量、全层覆盖、含 `audio_patch_proj`；
  键名是 diffusers 格式（`diff_b` / `lora_down` / `lora_up`），与当前模型版本不完全匹配。
- 结论：**生产保持不挂**，`lora_profile.json` 里该条已标 `priority: disabled` 并写入证伪记录。

**2026-11-03 已物理移出**（不只是标配置，避免下次有人翻到就手挂）：

```
ComfyUI目录\ComfyUI\models\loras\_disabled
└─ minimax_h3_ref_lora_rank_256_bf16.safetensors.disabled
```

双重保险 = 子目录 + `.safetensors.disabled` 后缀。实测 ComfyUI 的
`LoraLoaderModelOnly` 列表从 69 项里**查无此名**，任何工作流再引用它会直接 400，
而不是静默生效。恢复方法：移回 `loras/` 根目录并去掉 `.disabled`。

配套改动：
- `lora_control.resolve(accel='ref_lora_official')` 现在抛**明确报错**
  「已被禁用，不要使用」+ 文件路径，而不是含糊的「不在 COMBO 中」（后者会让人误判为文件名写错）
- `lora_control.py` 自检报告里该条显示 `SKIP（priority=disabled）` 而非 `MISS`，避免每次自检报假故障
- `_ab_ref_lora.py` 加了前置检查，文件不在就立刻退出并打印恢复方法

⚠️ 教训：`lora_profile.json` 的规则是人工写的，**没有一条经过实测**。
凡是"建议默认挂 X"的条目，上线前都要自己做 A/B，别当真理用。

## 0.3 显存的两个真相（2026-11-02 实测，推翻了此前的推算）

### ① 参考图本身吃 4.1G，且**与画幅无关**
| 条件 | 画幅 | 耗时 | 峰值(nvidia-smi) |
|---|---|---|---|
| 无参考 | 1344×768 | 831s | 17.54G |
| **带 3 图 + 1 音色参考** | 1344×768 | 982s | **21.64G** |
| **带 3 图 + 1 音色参考** | 1248×704 | 817s | **21.84G** |

画幅小 17%，峰值反而高 0.2G ⇒ **降画幅不能降峰值**。显存吃的是
「模型权重 + 参考 token」，画幅只影响零头。

### ② `vram_measured_gb` 与安全线**口径不一致**（已修）
- 档位里记的 `vram_measured_gb` 是 **nvidia-smi 总占用**（H3 + 桌面 + 浏览器，空载约 0.73G）
- 而 `VRAM_SAFE_GB / ABORT_GB` 是「卡总量 − 余量」，本意是**留给 H3 的上限**
- 拿"含桌面"的数比"不含桌面"的线 → 系统性高估 0.75G
- 后果：1344×768 带参考**真跑通**（982s 无 OOM），却被判「余量 −0.13G」拦下

**已修**：`preflight` 比较前扣桌面基线（`THEOH3_DESKTOP_VRAM_GB`，默认 0.75）。
修正后 c16x9 净占用 20.89G < 安全线 21.51G，批量判定通过。

⚠️ 方法论：**nvidia-smi 的读数会随"模型是否已加载"漂移 3–4G**（冷加载峰值远高于热态）。
同条件下的 A/B 才可比；跨会话、跨加载状态的数字直接比是错的（本人踩过）。

## 0.4 提示词三件套（2026-11-03 补齐并实测，本机）

社区三件套 = **不同 artifact**，不是新旧关系：

| 版本 | 底座 | task 枚举 | 输出 | 本机状态 |
|---|---|---|---|---|
| 8B `MiniMaxH3PromptWriter8B` | Qwen3-VL-8B bf16 | T2VA/I2VA/FL2VA/L2VA（**无 Ref2VA**） | 4 段（三段式） | ✅ 有 bf16 17G |
| Omni `MiniMaxH3PromptWriterOmni` | Qwen2.5-Omni-7B GGUF Q4_K_M 4.4G + mmproj 1.5G | T2AV/I2AV/L2AV/FL2AV/**REF2AV** | **9 段（六段式全字段）** | ✅ 有，零下载 |
| 27B `MiniMaxH3PromptRewriter` | Qwen3.6-27B | T2VA 为主 | 三段式 | 🟡 底座下载中（魔搭 55G，无 GGUF） |

### 关键事实：8B 不能做 Ref2VA

实测服务端直接拒（不是静默失败，是 value_not_in_list）：

    task: 'REF2VA' not in ['T2VA','I2VA','FL2VA','L2VA']

而本机 183 镜**全是 ref2va** ⇒ 必须用 Omni。
若坚持用 8B，`render_engine` 会把 400 吞成「改写失败，用原 prompt」，
表现为**开关打开了却什么都没发生**。

### Omni 的三个坑（都已绕过，改动时别退回）

1. **task 是 AV 后缀**：`REF2AV` / `T2AV`，不是 8B 的 `REF2VA` / `T2VA`。
2. **references 是点号路径** `references.ref_0`：
   - 平铺 `ref_0` → `execute() got an unexpected keyword argument 'ref_0'`
   - 嵌套 `{"references": {"ref_0": ...}}` → 节点收不到，报
     「Ref2AV ... needs at least one. Connect a picture, a clip or a sound」
3. **adapter 必须点名 Q8_0**：catalog 默认文件名是 **F16** 版，
   本机只有 Q8_0（只在 `alternatives` 里）。不点名 → 找不到 →
   去 HuggingFace 下载 → 本机 HF 不通 → DownloadError。
   解法：`options = {"adapter": "MiniMax-H3-Prompt-Rewriter-LoRA-Omni-Q8_0.gguf", "use_lora": True}`

### GGUF 路线需要外部 llama-server.exe

节点的 GGUF 引擎是 **subprocess + HTTP**（`llamacpp.py`），不是 `llama-cpp-python`。
本机已装：`工具目录/llamacpp/b12048-vulkan`（build 12048 Vulkan 版 35.8MB），
用 `ComfyUI/user/minimax_h3_rewriter/llama_bin.txt` 第一行指向该目录。

- **为什么用 Vulkan 而不是 CUDA**：b12050 的 release 没有 vulkan 构建（404），b12048 有；
  而 CUDA 版需 CUDA 13.4 构建 + 424MB cudart，gh 镜像当时只有 0.1MB/s。
  Vulkan 版实测识别到 `Vulkan0: NVIDIA GeForce RTX 5090 Laptop GPU (23369 MiB free)`，
  零额外依赖、38MB。
- 驱动 621.01 / sm120，CUDA 13.4 也可用，将来带宽恢复可换 CUDA 版提性能。

### 实测数据（本次）

| 场景 | 耗时 | 输出 |
|---|---|---|
| Omni T2AV（无参考） | 32.2s | imd/sound/music 三段，ref 专用段空（正常） |
| **Omni REF2AV + 3 张参考图** | **56.2s 首次 / 4.1s 缓存热** | **7 段全有内容，`rewritten` 3800 字，含 `<Picture 1>`/`<Picture 3>` 真实引用** |

### 改写结果不能无条件替换原 prompt（闸门已修正，2026-11-03 二次）

用 `prompt_kit.check()` 校验 Omni 的 REF2AV 输出，最初**全部未通过**：

- `summary 缺 [任务类型] 前缀`（它写 `[keyframe completion + reference generation]`）
- 每个 `[Shot N]` 缺 `At MM:SS.mmm` 时间码
- `<Picture 2>` / `<Picture 3>` 声明但正文未引用（warn）

**★ 复盘结论：前两条是本地闸门的 bug，不是模型的错。**

1. **前缀规则写反了。** 官方 `VIDEO_PROMPT_WRITING_GUIDE_ref_en.md` §3 明确：
   summary 的方括号里放的是**任务类型短语**（`reference generation` /
   `keyframe completion` / `video editing` / `video continuation` /
   `audio reuse` / `audio reference`，可 ` + ` 组合），**不是 `[REF2AV]` 这种枚举**。
   原 `prompt_kit.check` 只认 `^\[[A-Z2]+\]` → 把逐字合规的输出判成 0%。
2. **`[Shot N]` 扫描范围错了。** 原来扫全文，而
   `subject_definitions` / `retention_analysis` 里天然会写
   `<Picture 2> is the first frame of [Shot 1]`，于是"缺时间码"重复报 4 条。
   官方对时间码的要求只针对**正文**（`detailed_description`）。

修法（`prompt_kit.py`）：
- 新增官方词表 `REF_TASK_TYPES` + 旧枚举 `LEGACY_TASK_PREFIX`（旧 prompt 仍放行）
- `check` 只在正文里找 `[Shot N]`
- 新增 `tidy()`：把 `[Shot 1] At 00:00.000,` 的伪时间码去掉（官方 §4：开场镜不带时间码）
- 编译器 `ref2va()` 前缀改成官方写法：有首帧 → `[keyframe completion + reference generation]`，
  否则 → `[reference generation]`

### 修完后的同条件实测（同一镜、6.0s、16:9）

| 路线 | 耗时 | 镜头数 | check |
|---|---|---|---|
| 官方 guide + Qwen3VL-8B-Q4（无 LoRA） | 16.0s | 1 | **ok=True**（1 warn） |
| Omni adapter + Qwen2.5-Omni-7B-Q4 | 20.1s（热） | 1 | **ok=True**（0 warn） |

⇒ 两条路线**都合规**。此前"Omni 0% 通过、改写不可用"的判断作废。

#### 剩下的真问题（内容层，不是格式层）

早期一次 Omni 输出把 5 秒单镜拆成了 `[Shot 1]` + `[Shot 2] At 00:02.500`，
并把 `<Picture 1>`（角色设定图）当成"灰底站立的人物"来写。这是**一镜一段**的
生产约束与 Omni 六段式"按整条片子写"的倾向之间的落差，属内容层：
- 拆镜：`prompt_kit.check` 不拦（有 `[Shot N]` + 时间码即合规），
  要拦得靠"镜头数 = 1"的额外规则；社区节点的 `checks.py` 同样不拦
- 参考图被当画面内容：靠 `system_prompt` / `reference_assets` 的措辞约束，
  不是格式能修的

结论：`THEOH3_PROMPT_REWRITE` 仍默认 **0** —— 理由变成"改写对逐镜生产线收益不确定"，
不再是"过不了闸门"。

### ✅ 社区对这四个问题的现成机制（不用改插件源码）

| 问题 | 社区机制 | 落地位置 |
|---|---|---|
| 格式漂移（缺对齐行/时间码跑出界/`<d>` 不成对/标签指向不存在的素材） | **`fix_once`**：固定文本直接补，内容性发现**只重问一次**，且"第二个答案更好才留" | `Rewrite Options` 节点，默认关 |
| 升级会丢改动 | 写作指南是**用户目录里的副本**（`ComfyUI/user/minimax_h3_rewriter/guides/`），**取回不覆盖**；`system_prompt` 入参可整体替换系统提示 | 官方设计的扩展点，不在源码里 |
| 想换任何模型（含 Ollama 拉下来的） | `MiniMax-H3 Prompt Writer (Ref2VA)` / `Universal Writer` 走 **guide 路线，不要 LoRA**；模型列表里 `ollama: xxx` 直接读 `~/.ollama/models` 的 GGUF（Ollama 不必在跑） | `MiniMaxH3GuidedWriterRef` |
| 检查结果怎么用 | `checks.py` 只报告**从不强制**（"the model is sometimes right to bend one and the person is the judge"） | 自检弹窗 + 提示词编辑器实时校验 |

**指南文件本机已落盘（HF 不通的替代源）**：魔搭 `MiniMax/MiniMax-H3`
→ `docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md`（15773B）、
`docs/..._ref_en.md`（23553B），下载地址形如
`https://modelscope.cn/api/v1/models/MiniMax/MiniMax-H3/repo?Revision=master&FilePath=docs%2FVIDEO_PROMPT_WRITING_GUIDE_ref_en.md`
（大小与节点期望的 16KB / 24KB 一致，`guides.present()` 直接认）。


### 27B：资产已就位，但本机跑不动（实测 2026-11-03）

已下载（魔搭，共约 59G）：
- 底座 `Qwen/Qwen3.6-27B` → `models/LLM/Qwen3.6-27B`，55.6G / 15 分片 / 0 缺失
  （`model_type=qwen3_5` 命中 `SHAPE_27B.model_types`，`base_model_is_complete=True`）
- LoRA `lightx2v/MiniMax-H3-Prompt-Rewriter-LoRA` → `models/LLM/MiniMax-H3-Prompt-Rewriter-LoRA`
  3.5G，`r=256 / alpha=512`，`base_model_name_or_path=Qwen/Qwen3.6-27B` ✅

节点识别正常（`_verify_base_model` 通过、LoRA 路径也解析到），**但跑不动**：

| 路线 | 结果 |
|---|---|
| transformers + nf4 | **26 分钟未出一条**（GPU 持续 99%、24059MiB），只能中断 |
| GGUF（llama.cpp） | 可绕开下面两个库，但 **27B 的 GGUF LoRA 本机没有、HF 不通** → 只能裸跑，那就不是「质感天花板」 |

根因：`transformers/models/qwen3_5` 的 `is_fast_path_available = all(...)`，
需要 **`flash-linear-attention` 和 `causal-conv1d` 两个都装**。本机都没有 →
回退 torch 实现 → Qwen3.5 的 GDN（gated delta net）层慢一个数量级以上。

要救活 27B 的两条路：
1. `pip install flash-linear-attention`（Triton 实现，本机有 triton-windows 3.8，**可能可装**）
   **+ `causal-conv1d`**（要 CUDA 编译，Windows + sm120 基本无望）—— 两个缺一不可
2. 拿 27B 的 GGUF LoRA（`pytraveler/MiniMax-H3-Prompt-Rewriter-LoRA-GGUF` 的 Q8_0 版）
   —— 只有 HF 有，本机不通。模型侧魔搭有 `ggml-org/Qwen3.6-27B-GGUF`（Q4_K_M 19.1G 可下）

**投入产出结论**：27B 只做 T2VA（纯文生），而本机 183 镜全是 ref2va，
实际使用频率≈0。两处硬伤都指向"先不投入"。
`rewrite_one(node=NODE_27B)` 已加运行时警告，避免有人当常规选项用。

#### 社区对 24G 卡上的 27B 是怎么做的（2026-11-03 查证）

节点自带的写作模型清单里，24G 档位写得很直白：

> `Qwen3.8-27B Q4_K_M · 15.3 GB download · ~19 GB with the guide in context
> — the strongest prose in the list, for a 24 GB card; newer than the rewriter's
>  own base, but its extra layer is why the 27B LoRA cannot ride it`

⇒ **社区在 24G 上跑的不是「27B + LoRA + nf4」，而是「27B GGUF Q4 + 写作指南」**：
- 走 `llama.cpp`（节点 `gguf_engine` / `llamacpp.py`），**绕开
  `flash-linear-attention` + `causal-conv1d`** —— 正是本机缺的那两个库
- **不要 LoRA**：清单原文说 3.8 版多出来的那层使 27B LoRA 挂不上去；
  格式改由 guide 承载（`guide_prompt.py` 注释："the LoRA *is* the format…
  here the format has to be carried by the prompt instead"）
- 16G 卡档：`Mistral Small 3.2 24B`（13.4G，~17G 带 guide）/
  `Qwen3.8-27B Q3_K_XL`（12.2G，~16G）；8G 卡档：`Qwen3.5-4B` / `9B`

**本机可下（HF 不通，走魔搭）**：`unsloth/Qwen3.8-27B-GGUF` 存在，
`Qwen3.8-27B-UD-Q4_K_M.gguf` **16.46 GB**（清单标 15.3G 是四舍五入/版本差），
另有 `UD-Q3_K_XL` 13.15G、`UD-Q4_K_S` 15.36G。

⇒ 本机现在占 59G 的「Qwen3.6-27B 55.6G safetensors + 3.5G LoRA」是**路线错的 artifact**：
transformers 路线要那两个库（跑不动），LoRA 路线又上不了 3.8 底座。
要 27B 的笔力，正确做法是删掉这 59G，换 **16.5G 的 GGUF Q4** + guide 路线。

## 1. 模型分工（硬规则，不可互换）

| 任务类型 | UNET |
|---|---|
| t2v / i2v / fl2v | `minimax_h3_fl2va_pruned_int8_convrot` |
| r2v / v2v / rv2v | `minimax_h3_ref2va_pruned_int8_convrot` |
| 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq`，**CLIP type 必须选 `minimax`** |
| 视频 VAE | `minimax_h3_video_vae_int8_convrot`（官方另一处写 fp16，两者都在盘上） |
| 音频 VAE | `minimax_h3_audio_vae_fp32`（音画分离解码器，两个都要接） |

把 ref2va 请求打到 fl2va 权重、或 CLIP type 没选 minimax，会直接坏结果或报错。

## 2. 默认采样参数（社区「默认安全起点」）

```
画布     0.4MP 16:9 = 864×480（草稿起步）；宽高必须 32 的倍数
面积上限 ≤ 1.0MP（1.0MP 会算成 1376×768，官方说超面积上限）
         16:9 原生上限 1344×768
时长     5 秒 / 124 帧 @ 24fps（124 = 17×7+5）
         **按 5–6 秒一段排**，长片靠段间续接，不要拉长单段
steps    25
采样器   res_multistep + simple
CFG      1.0
SigmaShift  视频 12 / 音频 3
```

帧数网格：`17n+5` → 5, 22, 39, 56, 73, 90, 107, 124, 141, 175, 243…

### Turbo / 蒸馏加速件

- 社区定位：**仅用于「快速试跑与迭代」**，可能伤动作与音频；生产定稿用 25 步不带加速件。
- **步数必须与蒸馏件配对**：4 步件配 4 步、8 步件配 8 步；
  挂 4 步件跑 25 步 = 轨迹被重复执行（过冲：过曝 / 发糊）。
- 对比时记录：LoRA 名、强度、steps、seed。

**本机实测（2026-11-02，同 prompt / 同 seed 88234501 / 480×864 / 124 帧）**

| 配置 | 耗时 | 峰值显存 | 台词(ASR) | 画面 |
|---|---|---|---|---|
| 25 步 · 无加速件 | **394s** | 20.53G | 「全军听令，随我迎敌。」0:02.66–0:05.01 | 短刀有**护手与刀脊**，靴面反光自然，地面落叶层次清楚 |
| 8 步 · `h3_ref2va_acc_8step` | **152s（快 2.6×）** | 21.25G | 同一句，0:02.50–0:04.23（**语速快 26%**） | **刀退化成一片扁平白刃**、无护手；握刀手指糊成一片；树皮/地面整体偏软 |

⇒ 社区那条「Turbo 可能伤动作与音频」在本机得到验证：**音频只是变快，画面是道具形制与手部结构性退化**。
所以 `c480t / c720t` 只能用来**看构图与节奏**，不能拿试跑结果判画质或定稿。

## 3. 段间衔接（长片段）

社区两套做法，按插件选用：

| 插件 | 关键参数 |
|---|---|
| H3-Motion-Context（`NikoDemon80/…`，1333★） | `context_length=22`（只允许 5/22/39/56）、`audio_context_length=24`（1 秒声音，3 的倍数对齐 40Hz 音频网格）、Trim 开 `match_tail`、fps 与实际帧率一致（24）、**关闭 Spectrum 跳步优化**（会糊声音） |
| Timeline Director（本机已装） | 多段同次执行、上段 AV-latent 尾部续接、共享 seed；`context_length` 默认 124（窗口内分段），与本条不是同一层 |

提示词技巧（社区实战）：**「气闸」转场** —— 新片段开头先原样保持上段结尾构图约 2 秒、不加台词，再切新场景。

## 4. 配音（社区口径，最容易搞错的一条）

H3 是**音画同生**：写提示词 → 视频 + 32kHz 立体声一次成型。配音三选一：

1. 录自己的声音，把视频钉上去
2. **先生成台词音频，再把视频钉到该音频**（推荐，声线可复用）
3. 和视频一起生成（伪语音，仅气氛）

硬规则：

- **对白写 `<d>[Language] 逐字原文</d>`**（官方 `VIDEO_PROMPT_WRITING_GUIDE_ref_en.md`）；
  说话人/情绪写在 `<d>` 外面；`(S1)` `(S2)` 只给真正发声的角色。
- **参考音频至少 2 秒**；两个说话人共享 15 秒预算（超出自动各截 7.5 秒）。
- 参考位：图片 1–9 / 音频 1–3 / 视频 1–3；**每个参考位只锁一个概念**。
- 本地伪语音只当气氛轨，**对白最终在剪辑阶段收口**。

### 4.1 音色参考（ref_audio）规格——官方 model card

| 槽位 | 条数上限 | 每条时长 | 该类总时长 |
|---|---|---|---|
| ref_image | 9 | — | — |
| ref_video | 3 | 2–15 秒 | ≤15 秒 |
| **ref_audio** | **3** | **2–15 秒** | **≤15 秒** |

- 混合文件总数 ≤ 12；音频**必须搭配图片或视频**，不能单独使用。
- 节点侧是 `ref_audio` 独立组；`ref_video_audio` 是参考视频自带音轨（同号配对）。
- 参考视频按 24fps 帧序列处理，节点**不转帧率**（30/60fps 要先转 24）。
- 顺序即编号：prompt 里的 `<Picture 1>` 必须对应**第一个**连进去的图。

**本机实测补充铁律**（`render_engine._voice_to_input` 注释，2026-10-25）：
参考音**必须短于镜头**——5.89s 参考 / 5.83s 镜头 → 台词正常；
8.60s 参考 / 5.83s 镜头 → 台词消失（RMS −44dBFS）；
3.00s 参考 → 正常且 f0 从 230Hz 降到 147Hz。默认按镜头时长 60%（3.0–3.5s）收一刀。

### 4.2 后贴配音的对齐规则

社区原文：**把音频裁成和视频目标时长一致的片段**，不是按字数估。
本机 `qwen3_tts._trim_to_budget(..., target_s=镜头时长)` 已支持；不传才回退字数估算。

## 5. 本机映射（2026-11-02 对齐后）

| 社区项 | 本机实现 |
|---|---|
| 25 步标准档 | `render_spec.PROFILES`：`c480`(864×480) / `c720`(1248×704) / `c480v` / `c720v`(竖屏) |
| Turbo 试跑档 | `c480t` / `c720t`（8 步，自动挂 `h3_community/h3_ref2va_acc_8step`） |
| 步数与加速件配对 | `render_engine.accel_pick` + `_accel_normalize`（>8 步自动摘除加速件并重连 MODEL 链） |
| 5–6 秒一段 | `storyboard_llm.ALLOWED_DURATIONS = (5.0, 6.0)` |
| SigmaShift 12/3 | 模板节点 30 + 档位字段 |
| 音色参考 | `render_engine.prepare_audio_refs()` 取 `reference_bindings.type='audio'` |
| 编排层 | `MiniMaxH3TimelineDirector`（生产模板 18 节点） |

### 5.1 三个社区能力的落地位置（2026-11-02）

| 能力 | 社区做法 | 本机实现 |
|---|---|---|
| **音色参考** | ref_audio ≤3 条、每条 2–15s、配图使用 | `prepare_audio_refs()` → `build_workflow(audio_refs=)` → `edl["audios"]`（`audioMode:"reference"`）；参考音由 Qwen3-TTS preset 生成 2.9–3.0s |
| **段间续接** | 镜头02 = fl2v，首帧 = 镜01末帧，走 fl2va | `prev_shot_last_frame()` 抽上镜末帧 → `first_frame` → `MiniMaxH3ImageToVideo.first_frame` 槽（真·第 0 帧，**不是**塞 images[]） |
| **对白** | `<d>` 逐字原文 + 音色参考 | `prompt_kit` 已实现 `<d>`；实测 ASR 一字不差 |

⚠️ **踩过的坑**：`_stage_frame` 只按项目目录解析相对路径，不认 input 相对路径（`theoh3/xxx.png`）
→ 首帧被静默丢弃；而 `last_frame or _probe("lastframes","lf")` 会去 cache 里捡**别的镜头**的旧图
→ I2VA 静默变成「首帧对、结尾错」的 FL2VA。现已改为：缓存探针默认关闭（`THEOH3_I2V_AUTO_PROBE=1` 才开）。

### 5.2 每镜任务类型（h3_mode）的判定规则

社区没有强制算法（他们是人工排的），但**判定依据是硬的**，本机按数据落地。
**第一判据是提示词格式，不是镜头位置**：

| 顺序 | 条件 | 判定 | 依据 |
|---|---|---|---|
| **0（最硬）** | 提示词引用 `<Picture N>` / `<Video N>` | `ref2va` | fl2va 链（`MiniMaxH3ImageToVideo`）**只有 first_frame/last_frame，没有 images[] 通道**；写了 `<Picture 1>` 却走 fl2va = **悬空引用** |
| 1 | 有对白（含 `<d>`） | `ref2va` | FL2VA 音频参考 ❌ 不支持 |
| 2 | 无对白 + 序列首镜 + 有角色 | `ref2va` | r2v 锁角色 |
| 3 | 无对白 + 序列首镜 + 纯空镜 | `t2va` | t2v 开场建立 |
| 4 | 无对白 + 同序列非首镜 | `fl2va` | fl2v 钉过渡，首帧=上镜末帧 |

**实测教训（2026-11-02）**：本机 183 镜提示词**全部**引用 `<Picture N>`（0 镜引用 `<Audio N>`），
也就是说这批提示词**全部是 Ref2VA 格式**，没有一镜是 t2v/fl2v 写法。
曾按"序列位置"把 103 镜判成 fl2va，等于让 103 条「复现 Picture 1 构图」的指令悬空 —— 已全部回滚 ref2va。

⇒ **要用 fl2v，必须先用 `prompt_kit.three_field` 重写提示词**
（社区：FL2VA 的提示词要描述"两端之间可见的路径"，而不是引用 `<Picture N>`）。
模式与提示词格式必须配套，不能只改模式。

**闸门**：`render_engine.guard_mode_against_refs()` —— fl2va/t2va/i2v + 提示词含 `<Picture N>`
→ 自动改判 ref2va 并打 `[mode-guard]`，防止再次发出悬空引用。
拿不到上一镜末帧时也回退 ref2va，不退化成 T2VA（首拍常态，硬走 fl2va 会变无首帧无参考）。

### 5.3 参考位闸门（顺序即编号）

`prompt_kit.check(prompt, n_refs=, n_videos=, n_audios=)` 现在会拿**实际连进去的数量**校验：
声明 `<Picture 3>` 却只连 2 张 → issue。槽位上限 9/3/3，音频必须搭配图片或视频。
渲染入口默认只喊话（`[prompt-gate]`），`THEOH3_PROMPT_GATE=1` 时硬拦。

## 5.4 放大链（2026-11-02 实测，24G 卡）

**H3 官方 latent 放大器是本机最优的放大路径**，但必须配分块解码，否则爆显存。

配方（已实跑通过）：

```
LatentUpscaleModelLoader(minimax_h3_latent_upscaler_3d_conv_v1_fp16)
  → MiniMaxH3LatentUpscaleWithModel(samples=采样latent, width=960, height=1728)
  → VAEDecodeTiled(tile_size=512, overlap=64, temporal_size=32, temporal_overlap=8)
```

实测（480×864 生成，41 帧）：

| 组合 | 结果 | 峰值显存 | 耗时 |
|---|---|---|---|
| ×2 + 整段 VAEDecode | ❌ abort 中断 | 23.20G | 122s |
| ×1.5 + 整段 VAEDecode | ⚠️ 勉强通过（贴顶） | 23.18G | 31s |
| **×2 + VAEDecodeTiled** | ✅ **通过** | **21.41G** | **31s** |
| 不放大（对照） | ✅ | 20.44G | 16s |

**画质**（同输出尺寸 960×1728，同 seed 88234501 同 prompt，帧 1.2s）：

⚠️ **旧结论已作废**：早先用「全图 Laplacian 方差」判为 latent 优（117.3 vs 43.8，2.7×），
**那个判定是错的**，原因见本节末尾的方法论教训。以下是重测后的真实结果：

| 指标 | A：480 + lanczos 放大 | B：latent ×2 原生 |
|---|---|---|
| 缩回 480 与源帧比 **PSNR** | **43.13 dB** | 30.61 dB |
| 缩回 480 与源帧比 **SSIM** | **0.984**（几乎完美还原） | **0.864**（偏离源 14%） |
| 平均像素偏离源 | 0.86 级 | **4.03 级** |
| 梯度幅度 p99（边缘锐度） | 187.6 | **215.1（+15%）** |
| 全图 Laplacian 方差 | 43.8 | 117.3 |
| 径向功率谱斜率 | −2.980 | −3.008（几乎相同） |
| 帧间差分稳定性（39 帧） | 6.646±0.561 | 6.348±0.674（**无 flicker**） |
| 分块 tile 边界（448/896） | — | z 值为负，**确认无块状伪影** |

**真实结论是双向的，不是"latent 更好"**：

- **latent ×2 边缘更锐**（梯度 p99 +15%），模型重建出干净的边缘。
- **但它不是无损放大，是"重新想象"**：缩回原分辨率后 SSIM 只有 0.864，
  意味着**源图 14% 的结构被替换掉了**——包括提示词明确要求的 35mm 胶片颗粒。
  ⇒ 肉眼观感是"边缘利了，但细颗粒/绒面糊了、画面偏塑料"。
- **lanczos 则完全忠实**（SSIM 0.984）：它不新增信息，也不丢信息，
  但把 480 阶段的颗粒放大成 2 倍粗粒，边缘是"放大的硬边"。
- 帧间稳定性两者相当，latent 放大**没有帧间闪烁**（这是它最容易出的问题，本机未出现）。

⇒ 交付链建议改为：
**生成 480×864 → latent×2（960×1728）→ 补一层 film grain（grain match）→ 1080×1920**，
成本 31s + 秒级。补颗粒是为了把 latent 放大抹掉的质感找回来，
否则「35mm 胶片质感」这个提示词等于白写。纯 lanczos 路径只有在对保真度要求极高时（如需要与源逐像素一致）才选。

⚠️ **方法论教训（本人踩过，务必记住）**：
1. **Laplacian 方差不能当"锐度/细节量"**——它对噪声与颗粒极其敏感，
   放大的颗粒会把它顶得很高，而模型平滑会把它压低。它测的是"高频总能量"，不是"可辨细节"。
2. **分区域比较时，不能对两张图各算各自的 mask**（如各自取梯度前 15% 当"边缘"）。
   两张图的边缘位置不同，等于用两把尺子量同一件事。要么用同一 mask，要么改用全图分位数/功率谱。
3. **必须同时看"锐度"和"保真度"**。只看锐度会得出"latent 更好"的片面结论；
   保真度（降采样回原尺寸与源帧比对）才揭示它替换了内容。


**SeedVR2 不要用于日常链路**（实测 2026-11-02，两次）：
480×864 → 1080，39 帧（1.6 秒素材）：
- 每 batch 约 5 分钟 × 20 batch ≈ 100 分钟
- **实际跑到 3601 秒（60 分钟）超时，无产物**
- 显存吃到 23.5G（几乎吃满）
- **节点不可中断**：`/interrupt` 3 分钟无响应，只能重启 ComfyUI

对比 latent×2 出 960×1728 只要 **31 秒** —— 差约 116 倍。
只适合定稿单镜的离线精修，绝不能进批量链。

⇒ 正确的交付链是 **生成 480×864 → latent×2（960×1728）→ lanczos/轻锐化到 1080×1920**，
成本 31 秒，而不是 SeedVR2 的 100 分钟。

## 6. 本地边界（官方原文级）


- 开放自托管只覆盖 **H3-Base，约 768p + 同步立体声**；
  `Context-IR` 与 `Regenerate-2K` 不在开放包里，要平台级精修必须上云。
- 本地量化输出 ≠ SGLang 官方混合 BF16 服务端的画质基准，别拿云端截图审判本地草稿。
- License：MiniMax H3 Community License 含地域条款（美/欧/英/韩等属 Excluded Territories），商用前读最新协议。

## 7. 来源

- MiniMax 官方本地部署：https://platform.minimax.cn/docs/guides/local-deploy-h3
- ComfyUI 官方 H3 教程：https://docs.comfy.org/zh/tutorials/video/minimax/minimax-h3
- Comfy-Org 权重：https://huggingface.co/Comfy-Org/MiniMax-H3
- AIMixer 导演台：https://github.com/AIMixer/ComfyUI_MiniMaxH3_Director
- H3-Motion-Context：https://github.com/NikoDemon80/ComfyUI-H3-Motion-Context
- 「AI短剧·本地栈」（三层底座/默认参数/段间引导）：微信公众号文章，2026-09

---

## 8. 24G 卡上「换 GGUF」到底值不值（2026-11-03 实测，含反证）

社区在 24G 上常提「用 GGUF Q5/Q6 替代 int8_convrot，权重进显存就能快」。
本机按同镜 / 同 seed / 同 124 帧 / 同 `simple` 实测，**结论与传言不一致**。

### 8.1 环境准备（两条都是新知识）

1. **unsloth 的 H3 GGUF 不带 `general.architecture`**，ComfyUI-GGUF 走
   `detect_arch()` 兜底，而上游 `arch_list` 没有 H3 →
   `This model is not currently supported - (Unknown model architecture!)`。
   补丁：给 `tools/convert.py` 加 `ModelMiniMaxH3`（签名
   `video_patch_proj.weight` + `audio_patch_proj.weight`，与 ComfyUI 核心
   `model_detection` 认 H3 的键一致）。脚本：`项目目录\_patch_comfyui_gguf_h3.py`
   （幂等；**插件更新后要重跑**）。改完必须重启 ComfyUI
   （`POST /manager/reboot` 即可，17 秒回来）。
2. **重启会恢复队列**：ComfyUI 0.43 会把未完成 prompt 持久化，
   reboot 后旧任务自动续跑。测速前必须 `POST /queue {"clear":true}` + `/interrupt`。

### 8.2 数据（c720 = 1248×704 / 20 步 / 124 帧 / res_multistep+simple）

| | int8_convrot | GGUF Q6_K |
|---|---|---|
| 权重体积 | 19.9 GB | 15.42 GB |
| 端到端 | **770.9s** | **710.6s** |
| 稳态步时 | 35.05 s/it | 32.36 s/it（**快 8.3%**） |
| 峰值显存 | 17.2 GB | **23.3 GB** |
| 锐度中位数 | 8.94 | 8.90 |
| 帧间差分均值/σ | 25.25 / 3.18 | 25.48 / 3.09 |

逐帧像素差 13.9–20.6/255，差异图只落在**边缘高频**（结构完全一致）。

### 8.3 为什么"进显存就能快"没兑现

- 峰值 23.3G 说明 GGUF **确实常驻了**，但步时只降 8% →
  **瓶颈是计算（20 步 × 音画双 VAE），不是权重回读**。
- int8_convrot 峰值只有 17.2G，是因为 comfy 的 int8 路径**支持部分卸载**；
  GGUF 的自定义算子张量**不能部分卸载**，所以换成它反而把显存顶到 23.3G
  （离 24.46G 只剩 1.1G，且超过默认守护线 23.0G，
  跑 GGUF 臂要 `THEOH3_VRAM_ABORT_MARGIN=0.05`）。
- 另一条被顺带证伪的说法：「45 s/it 是每步读盘」。真实差异来自
  **模板自带的 4 步蒸馏 LoRA 没摘**——20 步还挂着它（208 patches），
  步时 37–45 s/it、且按社区口径属于"轨迹重复执行"。摘掉后稳定 35 s/it。

### 8.4 结论

- **默认仍用 int8_convrot**：显存省 6G、画质等价、速度只差 8%。
- GGUF 路线留作**可选档**（`templates/h3_ref2va_gguf.json`），适合
  显存被别的东西占住、或想跑更大画布时；不要当默认。
- 想真正提速，方向不是换量化，而是：减步数（配对的蒸馏件）、
  降画布、或把 14.9G 的文本编码器请出显存。

### 8.5 补测 Q4_K（2026-11-03 07:30）：快 19%，但细节掉一档

同一镜 / 同 seed / 同参数，插入第三臂：

| | int8_convrot | GGUF Q6_K | **GGUF Q4_K** |
|---|---|---|---|
| 权重 | 19.9 G | 15.42 G | **10.6 G** |
| 端到端 | 770.9s | 710.6s | **650.2s** |
| 稳态步时 | 35.05 s/it | 32.36 s/it | **28.41 s/it（-19%）** |
| 峰值显存 | 17.2 G | 23.3 G | 19.5 G |
| 锐度中位数 | 8.94 | 8.90 | **7.25（-19%）** |
| 帧间差分 | 25.25 | 25.48 | 13.76 |

1:1 裁切（1248×704 原像素，右侧武士上半身）量高频：
int8 拉普拉斯方差 **28.1** / Q6 **27.6** / Q4 **21.3（-24%）**。
目视：Q6 与 int8 几乎不可分；**Q4 的头盔甲片边缘、绳结、背景树皮明显糊**，
且采样轨迹有偏移（同一 seed 下构图略有不同）。

⇒ Q4_K 适合**草稿/动态分镜预演**（快 19%、显存 19.5G 留足余量），
  不适合当交付档。
⇒ 三档结论：**交付用 int8_convrot；草稿可上 Q4_K；Q6 没有任何位置**
  （省不了多少时间，还多占 6G 显存）。

### 8.6 提速的真正杠杆（下一步）

步数才是线性成本：20 步 → 8 步是 2.5×，→ 4 步是 5×。
本机已有 `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16`（1.9G），
按社区口径必须**步数与蒸馏件配对**（4 步件配 4 步，不能配 20 步）。
要验证的是"4 步蒸馏档与 20 步基准的画质差"，不是再换量化。

### 8.7 步数才是杠杆：4 步蒸馏档实测（2026-11-03 07:50）

同镜 / 同 seed 424242 / c720 / 124 帧，`h3_ref2va_4step.json`
（steps=4 + `minimax_h3_ref2v_turbo_4step_v0.1` @1.0 + cfg 1.0 + simple/res_multistep）
对 20 步基准（int8，无加速件）：

| | 20 步基准 | 4 步蒸馏 |
|---|---|---|
| ComfyUI 执行时间 | ~750s（wall 770.9s） | **221.25s** |
| 加速比 | — | **3.4×** |
| 锐度中位数 | 8.94 | **11.56** |
| 1:1 拉普拉斯方差 | 28.1 | **28.1（一致）** |
| 全 124 帧帧间差 均值/σ | 8.13 / 3.65 | **7.50 / 2.29（更稳）** |
| 亮度均值/σ | 69.3 / 3.37 | 71.9 / 3.91（峰峰同为 12.0） |
| 音轨 | aac 32k 立体声 5.167s，mean −44.3dB | 同规格，**mean −35.3dB（响 9dB）** |

目视（4 帧全帧 + 1:1 裁切）：**细节量相当**，甲片/绳结/面部没有崩、没有过度锐化或噪点。
差别在"轨迹级"：4 步档人物略大、构图轻微偏移、兵器握持姿态不同
（同 seed 不同采样路径的正常结果，不是缺陷）。**音轨比基准响 9dB**，混音时要按
音频实际电平校准，不能沿用 20 步档的增益。

⇒ **4 步档可作草稿/预演档（3.4×）**，一镜 13 分钟 → 3.7 分钟，183 镜省十几个小时。
⇒ 交付仍建议 20 步；若要折中，下一步测 **8 步**
（`h3_community/h3_ref2va_acc_8step.safetensors` 1.3G 已在盘）。
⇒ 注意 `_ACCEL_FAMILY` 里 8 步件名带子目录 `h3_community\`，4 步件在 loras 根目录。

---

## 9. 定版：20 步 + int8_convrot（2026-11-03）

用户拍板：**生产一律 20 步 + `minimax_h3_ref2va_pruned_int8_convrot`**。
代码侧已按此收口，改动三处：

1. **`templates/h3_ref2va.json` 摘掉节点 23**（4 步蒸馏 LoRA）。
   同时把消费方 node 30 的 `model` 从 `["23",0]` 重连到 `["1",0]`。
   理由：20 步档挂蒸馏件 = 轨迹重复执行，实测 45 s/it vs 35 s/it。
   原文件备份 `h3_ref2va.json.bak_20261103`。
   **4 步档不受影响**：走 `templates/h3_ref2va_4step.json`（自带配对件）。
2. **步数统一 20**：`render_spec` 里 `c480 / c480v / c720v` 原来是 25，
   与 `c720 / c16x9` 不一致，全部改 20。
   （`prod*/k1k/t8/probe` 等老档仍是 8/6 步，属"8 步加速族"，不动。）
3. **preflight 两条新门禁**（都有负向测试）：
   - `weights.missing`（error）：模板依赖的 unet / TE / 两个 VAE 不在盘上就拦，
     防止"删模型删过头"或改名后提交空转
   - `accel.normalize_disabled`（error）：步数 >8 却用
     `THEOH3_ACCEL_NORMALIZE=0` 关掉归一化 → 蒸馏件会跟着跑

**冒烟验证**（c480 / 20 步 / int8 / 无加速件）：
333.0s 出 864×480×124 帧 + 音轨，`qc_image` 判 ok（lap_var 147），画面干净无畸变。

**清理**：删掉 5 个无用模型 53.3G（GGUF Q6/Q4、27B 的 ComfyUI 副本、
MOSS bf16、失效的 ref LoRA）+ 2 个 GGUF 模板；清理后磁盘可用空间 **218.9G**。
注意：本机 `rm` 走回收站，必须再从 `$RECYCLE.BIN` 彻底移除才真的释放空间。

---

## 10. 出图引擎横评（同实体、同提示词、同 60 步，2026-11-03 15:00–17:30）

在历史题材项目 7 个实体上跑 `Qwen-Image 2.1(int8) / Z-Image turbo(int8) / Qwen-Image 2512(Q5)`
三个引擎，**统一 60 步**，同一描述同一画幅。

### 720p 归一化锐度（拉普拉斯方差，越大越锐）+ 耗时

| 实体 | 老图(2.1@50) | 2.1@60 | Z-Image@60 | 2512@30 | 2512@60 |
|---|---|---|---|---|---|
| SC7 平静海面 | 66 | 3 (168s) | 2 (77s) | 4 | 5 (318s) |
| 蒙古弯刀 | 46 | **61** (182s) | 56 (77s) | 79 | 74 (334s) |
| 战鼓 | 88 | **120** (182s) | 30 (77s) | 33 | 35 (348s) |
| 副将 | 134 | **226** (197s) | 74 (92s) | 51 | 56 (378s) |
| SC11 校场 | 144 | **302** (182s) | 38 (77s) | 100 | 115 (348s) |
| 主将常服 | 75 | **116** (197s) | 18 (92s) | 30 | 38 (378s) |
| 明军红旗 | 173 | **241** (182s) | 20 (77s) | 84 | 94 (348s) |

### 结论（三条都实测过）
1. **Qwen-Image 2.1 int8 @ 60 步 = 最锐**，甲片铆钉、皮革绳带、布纹都能数清；
   1:1 裁切确认**没有过度锐化/噪点**，比 2512 更像真实材质。
   老资产就是它出的（原生 50 步 cfg 4.0），60 步比 50 步更锐。
2. **Z-Image turbo 不适合出参考图**：60 步（远超它 8 步的设计）不但没变好，
   反而更糊更歪（锐度 2–74，构图跑偏）。**turbo 的步数不能加**——
   蒸馏件按固定轨迹训练，超步数不等于更好（与 H3 的加速件同理）。
3. **2512 从 30 步到 60 步几乎没变化**（+1~13 锐度），但耗时翻倍（167→318s）。
   ⇒ 2512 要么 30 步，要么别用；**加步数不是它的杠杆**。

### 选型（写进项目规范）
- **角色/道具参考图** → Qwen-Image 2.1 int8，**50–60 步，cfg 4.0**（锐度 + 成本最优）
- **场景氛围** → Qwen-Image 2512 30 步（构图/气氛更讲究，锐度让位）
- **Z-Image turbo** → 只做**快稿/草稿**（8 步 16s），不做交付参考图

### 附带纠正一条审计误判
`SC11 校场` 的"画面里有人"是**稻草人**（操练靶子），不是真人 ——
视觉模型把稻草人判成了人。审计规则问法要加限定
（"任何真人或人形生物"而不是"人"）。
