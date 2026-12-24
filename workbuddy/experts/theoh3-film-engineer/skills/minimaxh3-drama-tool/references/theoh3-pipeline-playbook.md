# theoH3 端到端生产规约（2026-10-18 实测固化）

> 本章是**实测固化**的产物，不是理论推导。每条都标注了证据来源与验证方式。
> 与其他 reference 的关系：本章管「本机 theoH3 栈怎么跑通」，`h3-specs.md` 管「H3 官方规格」，
> `qwen21-consistency.md` 管「出图一致性」。三者互补，不要混引。

---

## 0. 为什么有这一章

2026-10-18 在 `项目目录` 上把「文章 → 成片」整条链路打通并实测，
过程中纠正了**四个会导致静默失败或整链崩掉的错误认知**。
这些不是文档能查到的，是踩坑换来的：

| # | 曾经的错误认知 | 实测真相 | 后果 |
|---|---|---|---|
| 1 | H3 的 LoRA 用 `CreateHookLora`（HOOKS 机制） | 必须走 **`LoraLoaderModelOnly`（MODEL 链）** | sampler 崩：`'Linear' object has no attribute 'weight_scale'` |
| 2 | `SaveAudio` 落盘的 `.flac` 是音景 | 那是**空轨**（0.000023s），真音景在 **MP4 里** | 混流主轨取错，产出无声成片 |
| 3 | `poll()` 返回 `{"output": filename}` | 返回 ComfyUI **原始条目 dict** | 归档/音轨合并永远拿不到路径 |
| 4 | 显存阈值可以写死 15.9/15.2/15.6 | 换卡就崩 | 24GB 卡浪费 8GB；12GB 卡保护失效 |

---

## 1. LoRA：走 MODEL 链，不是 HOOKS/CLIP 链

### 正确接法

```
UNETLoader → LoraLoaderModelOnly(90010) → LoraLoaderModelOnly(90012) → BasicScheduler / CFGGuider / SamplerCustomAdvanced
```

`LoraLoaderModelOnly(model, lora_name, strength_model) → MODEL`

### 为什么不能走 HOOKS

`CreateHookLora` 输出 **HOOKS**，`SetClipHooks` 只能把 HOOKS 接到 **CLIP**。
**object_info 全量核对确认：没有任何节点能把 HOOKS 接到 MODEL。**
这条路只污染文本编码，不改扩散权重 —— 而 H3 的 LoRA 要改的是 UNET。

实测报错：
```
node=17 SamplerCustomAdvanced: 'Linear' object has no attribute 'weight_scale'
```

### ⚠️ `render_spec.py` 里的 LoraLoader 是幌子

```python
MODEL_CATS = [("loras", "LoraLoader", "LoRA", ""), ...]   # ← 只是能力面板的枚举清单
```
这行**只用于给 UI 列出可用 LoRA 文件名**，`MODEL_CATS` 唯一的消费点在枚举函数里。
渲染链路里本来没有 `LoraLoader` 节点，**首次注入必须新增节点**。

### 10 个生产模板全部不含 LoRA 节点

`h3_ref2va.json` / `h3_ref2va_lowvram.json` / 5 个导演台 API 格式 JSON /
`MiniMaxH3全功能合一完全体` / `原生Loop有限分段示例` / `时间规划_Prompt提示词生成`
—— 全部 0 个 Lora/Hook 节点。

### 权重原则

- 角色类 **0.6~0.8**，场景类 **0.3~0.5**（场景权重过高压角色一致性）
- 每镜最多 3 个（护栏）
- **越界 reject 不截断** —— 截断会静默产生预期外风格
- LoRA 权重直接影响显存 → **改完必走 probe 单镜**

---

## 2. 音轨：真音景在 MP4 里，`.flac` 是空轨

### ffprobe 实测（本机 ComfyUI 0.38.0 / H3 w6a8）

```
shot-026/ep01_00001_.mp4
  video: 5.166667s
  audio: 5.167000s   AAC 32000Hz 立体声   ← 时长与视频完全对齐，这就是音景

shot-026/ep01_audio_00001.flac
  duration = 0.000023s   ← 空轨！
```

**原因**：`MiniMaxH3TimelineDirector` 的独立音轨输出是「时间线参考素材的合并音轨」，
没上传参考素材时它就是空的。真正的音景由 TimelineDirector **直接封装进 MP4**。

### 结论

- ✅ **主轨从 MP4 提取**（`ffmpeg -vn -acodec pcm_s16le`）
- ❌ **不要读 `.flac`**
- ⚠️ **i2v / lowvram 路径没有音轨**，混流要显式跳过而不是静默产出无声视频

### 分层混流参数（实测达标）

```
主轨 A = H3 音景，-15dB 当床
副轨 B = 角色配音（cache/voice_tmp/*.wav），按 ffprobe 实测镜长对轴
sidechaincompress: threshold=0.03 ratio=8 attack=20 release=300
```

**验收实测值**：LUFS **-16.05**（目标 -16.0）/ TP **-3.02**（上限 -1.5）/ 画质 480×832 原样。

### ★ 响度必须两遍法

`linear=true` 在本机素材上**拉不满**（输入 -31 LUFS → 输出仍 -27.43，静默退化）。
而且**不能拿源文件的响度当 measured 值**（那是混流前的数，不收敛）。

正确做法：
```
pass1  只混流不归一化 → 得到中间 mp4
       ↓ ffprobe loudness 测真实值
pass2  用实测值做 loudnorm 精确归一化
```

### ffmpeg 坑

- `amix` 的 `weights=1 1` 报 `No option name near '1 1'` → 用 `normalize=0` 不写 weights
- **必须 `-c:v copy`** —— 重编码会掉画质（违反不改原始清晰度的铁律）

---

## 3. poll() 返回值：原始条目 dict，不是 `{"output":...}`

```python
# poll() 成功时返回的是 ComfyUI history 的原始条目：
{"filename": "gen_00002_.mp4", "subfolder": "shots/shot-026", "type": "output", ...}
```

老代码写 `res.get("output")` / `res.get("filename")`：
- `res.get("filename")` 恰好对
- `res.get("output")` **一直是 None** —— 音轨合并与归档都拿不到路径（静默失败）

**正确还原**：
```python
rel = "%s/%s" % (entry.get("subfolder","").strip("/\\"), entry["filename"])
# ComfyUI 命名规律：视频 gen_00002_.mp4 → 音频 gen_audio_00002.flac
```

---

## 4. 显存阈值：必须硬件自适应

```python
# 旧（错）：三个魔数，换卡就崩
VRAM_TOTAL_GB = 15.9; VRAM_SAFE_GB = 15.2; VRAM_ABORT_GB = 15.6

# 新：实时探测 + 边距推导
优先级：env > preflight.comfy_vram() > nvidia-smi > fallback
VRAM_SAFE_GB  = 总量 - 0.7
VRAM_ABORT_GB = 总量 - 0.3
```

覆盖：`THEOH3_VRAM_TOTAL` / `THEOH3_VRAM_SAFE_MARGIN` / `THEOH3_VRAM_ABORT_MARGIN`

### 显存规律（勿推翻）

| 规律 | 含义 |
|---|---|
| 显存 ≈ **像素数线性增长**（采样阶段） | 瓶颈在分辨率不是帧数 |
| **帧数翻倍显存反而降**（H3 按块调度） | 「加长时长」几乎免费 |
| 带音轨 14.6GB vs 无音轨 5.1GB | **音频 VAE 才是大头** |
| 两条音频路径不可同时开 | 否则显存事故 |

### ★ 静默失效是最危险的形态

```python
# 曾经：调不存在的函数，except 静默吞错
return PF.vram_used_gb(), 0     # 函数不存在
except Exception: return 0.0, 0  # → poll 里 0.0 > 15.6 永远为假
```
**结果：OOM 保护从未生效过**，批量渲染真爆显存时只会等 ComfyUI 自己崩。

正确：`comfy_vram()` → 回退 `nvidia-smi` → 全失败返回 `None` 并告警，
poll 里遇 `None` 用 `abort-1GB` 保守判定（宁可误中断也不静默跳过保护）。

**通用铁律：任何守护逻辑都不许 `except: return 默认安全值`。**

---

## 5. 分级配置矩阵：8/12/16/24/32GB

| 显存 | 音轨 | 最佳模型 | 工作流 | 状态 |
|---|---|---|---|---|
| 8GB | ✗ | `wan2.2_ti2v_5B_fp16` | 本机无模板需新建 | 推导 |
| 12GB | ✗ | `minimax_h3_fl2va_pruned_w6a8` | `h3_ref2va_lowvram.json` | 推导 |
| **16GB** | ✓ | `minimax_h3_fl2va_pruned_w6a8` | `h3_ref2va.json` | **✅ 实测** |
| 24GB | ✓ | 同上 | 参数上调 | 推导 |
| 32GB | ✓ | 同上 | 参数全开 | 推导 |

**硬事实**：H3 w6a8 权重 **15.2GB** → 8G/12G 必须靠 `MiniMaxLowVRAMAttention`
（`head_chunks`，分块注意力）加载；**8G 连分块都不够，必须换 Wan2.2 5B**。

**低显存官方手段**（object_info 实测存在）：
- `MiniMaxLowVRAMAttention(model, head_chunks)` —— 分块注意力
- `WASH3LowVRAM(model)` —— "The MiniMax H3 model, after any LoRA"
- `CLIPLoader.device = cpu` —— 文本编码器卸载
- 关音轨（省 ~9.5GB）

**实锤**：`templates/h3_ref2va_lowvram.json` 就是「head_chunks=8 + 关音轨」。

### 降显存优先级（先不掉质量的）

```
1. 关音轨                → 省 ~9.5GB
2. MiniMaxLowVRAMAttention → 省 2~4GB（变慢，不掉质量）
3. CLIPLoader.device=cpu → 省 ~1-2GB
4. 降分辨率               → 画质直接掉
5. 换小模型               → 换赛道
```

### 承诺纪律

**只有 16GB 是本机实测**，其余是线性外推。给客户报 8/12/24/32GB 方案
必须标注「推导值，落地前需 probe 验证」。
**不可承诺**：8G 跑 H3、24GB 带音轨 1080p（余量仅 0.2GB）。

---

## 6. 基线以 ffprobe 为准（文档会过时）

```
ffprobe -v error -show_entries stream=width,height,duration -of csv=p=0 <file>
```

2026-10-18 实测：EP1 成片是 **896×512 / 7.29s**，`render_spec.PROD` 也是 896×512。
**文档里曾写的「480×832 / 14.6GB」已过时** —— 显存推算一律按 896×512（459k px）做基线。

`render_spec` 现有档位全是**横屏**（896×512 / 1024×576 / 768×432 / 640×368），
漫剧要 9:16 竖屏 → 选档需横竖双阶梯，按同像素总量换算。

---

## 7. 资产溯源：Take 三铁律（照抄 director_features.py）

1. **Take 永不覆盖** —— Shot 是计划，Take 是结果，每次生成新增一行
2. **选中唯一** —— 一个 Shot 最多一个 `status='selected'`，旧 selected 自动退回 candidate
3. **连续性必须引用 selected take** —— 避免「记录的」和「用户看到的」不一致

配套：`manifest.jsonl` **追加式** + `runs/<run_id>/` 分桶，重跑不覆盖历史。
**记录失败绝不阻断渲染**（旁路，出错只告警）。

---

## 8. 五阶段总控与断点续跑

```
storyboard → preflight → render → av → deliver
```

保护闸（每条都实测生效）：
- 分镜校验不过（时长/画幅/模式/五幕齐备）→ **拒绝启动渲染**
- 显存阈值来源 `fallback` → 拒绝（阈值不可信）
- VRAM 守护探测失败 → 拒绝（OOM 保护不可用）
- prod 档不给 `--yes` → 拦住并告知预计耗时

失败时记 `error` + 打印重入命令 `--resume`，**不从头重跑**。

---

## 9. 本机栈速查（2026-11-17 实测更正）

| 组件 | 位置 | 端口 | 状态 |
|---|---|---|---|
| ComfyUI | `ComfyUI目录\ComfyUI` | 8189 | **v0.45.0 / torch 2.11.0+cu130**（旧文档写的 0.38/cu128 已过时） |
| ~~H3Mise~~ | ~~`应用目录\h3mise-data`~~ | ~~4789~~ | **已退役**：服务无监听、目录已不存在；代码里两个入口已改 fail loud |
| H3Skills | — | 8899 | 进程在跑，但工程代码里 0 处引用（用途待确认） |
| 导演台 | `项目目录\backend\run.py` | 8099 | uvicorn 单进程（不再有 8101 子进程） |
| WanVideoWrapper | `custom_nodes/ComfyUI-WanVideoWrapper` | — | 2026-11-17 恢复，147 节点；wan_t2v 依赖它 |
| 渲染引擎 | `项目目录\render_engine.py` | — | DB + 项目目录驱动，零镜号硬编码 |
| 规格唯一源 | `项目目录\render_spec.py` | — | 全项目唯一参数契约（帧数 5+17n） |
| 模型名唯一源 | `项目目录\models.json` + `models_registry.py` | — | 2026-11-17 起：代码里不许再写字面量文件名 |
| 提交前闸门 | `项目目录\wf_gate.py` | — | 提交前核对节点类/模型名；preflight 也会跑一遍 |
| GPU | RTX 5090 Laptop 24GB | — | 22.0GB 门禁 / RAM 63.4GB |

**启动顺序（2026-11-17 更正）**：`ComfyUI_8189` →(等 ~25s)→ `导演台_8099`。
**H3Mise 4789 已不存在，不要再等它、也不要再按三服务顺序启**（旧文档的
`ComfyUI → H3Mise → H3Skills` 铁律已作废）。
H3Skills 8899 是否要起取决于是否用它，与出片主链无关。

> ⚠️ 稳定性：本机 2026-11-17 出现 9 次蓝屏（8×`0x133` DPC 看门狗 + 1×`0x7E` 内核除零），
> 全部发生在"一次性把 15–19GB 权重灌进显存"时，驱动 `32.0.16.1692` 且 TdrDelay 已是 10s。
> 在换驱动之前，避免连续重载 H3/Wan。

---

## 10. 可执行模块（现成可用）

| 模块 | 用途 |
|---|---|
| `render_engine.py` | 渲染主链（LoRA / manifest / 音画三处挂钩 + VRAM 守护） |
| `render_spec.py` | 唯一规格源 + 显存阈值自适应 |
| `lora_control.py` + `lora_profile.json` | LoRA 声明式调度（MODEL 链注入 + 护栏） |
| `manifest.py` | 资产溯源 + runs 分桶 |
| `hardware_profile.py` + `hardware_tiers.py` | 硬件探测 + 档位推导 + 分级矩阵 |
| `av_mix.py` | 音画分层混流（两遍法响度） |
| `article_to_storyboard.py` | 文章直入分镜（五幕 + 时序词剔除 + 校验器） |
| `produce.py` | 五阶段总控 + 断点续跑 |

环境变量开关：`THEOH3_AV_MIX=1`（混流）/ `THEOH3_AUTO_LORA=0`（关 LoRA）/ `THEOH3_VRAM_TOTAL=24`（覆盖显存）。

---

## 11. 本章沉淀的元教训

1. **静默失效是最坏的 bug**：文件在、看着正常、但永远不工作。
   守护逻辑一律 `fail loud`，不许 `except: return 默认安全值`。
2. **实测 > 文档**：ffprobe 一次胜过翻十遍文档（480×832 vs 896×512）。
3. **改完必须负向测试**：校验器/审计器不做负向测试 = 不知道它有没有在工作。
   本次审计器一度因正则假阳性报 19 个问题，实际 0 问题 —— 修审计器比改内容更费劲。
4. **路径不能做 ASCII 转换**：纯 ASCII 只适用输出文本，路径含中文必须原样保留
   （历史教训：ASCII 强转把中文路径变 `?????????`，开机自启从安装那天起一次都没成功过）。
5. **落盘用 `encode('ascii')` 要硬失败**，别静默把非 ASCII 变 `?`。
