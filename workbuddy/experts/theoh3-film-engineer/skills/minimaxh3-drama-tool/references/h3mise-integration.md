# H3Mise 导演台接入与ComfyUI API 工作流实战（2026-10-09）

> ⚠️ **服务已卸载**：H3Mise(:4789) 已于 2026-10-30 卸载，编排层现由
> theoH3 导演台(:8099) 承接。下文凡出现 4789 / H3Mise 服务调用的均为
> **历史记录，不要再照做**。
> **仍有效的部分**：ComfyUI API Format 工作流的构建/校验方法、能力「绑定而非申报」
> 的机制认知、AddGuide 接线、TeaCache 冲突等工程结论，与具体编排层实现无关。
>
> 本篇记录把 H3 从「能在 ComfyUI 出片」推进到「能在 H3Mise 导演台批量生产」的全过程。
>   
> 核心结论：**H3Mise 的能力不是"申报"出来的，是"绑定"出来的**。

---

## 一、H3Mise 代码层与上游零差异

`应用目录\h3mise` 的 master 与上游 `bd42e04`（2026-09-22）**零提交差异**。
  
唯一的本地改动是 `web/src/api/client.ts`（+21 行）：

服务端 session 存在内存 Set 里，重启后旧 cookie 失效但浏览器仍在发，导致所有写操作 401。
  
修法是 401 后清除 memoised session 并重试一次：

```ts
function invalidateSession(): void { sessionReady = null; }
// ...
if (res.status === 401 && path !== '/api/session') {
  invalidateSession();
  await ensureSession();
  res = await send();
}
```

**结论**：H3Mise 的能力上限不由代码决定，而由①工作流配置 和 ②上游硬限制决定。

---

## 二、最重要的认知纠正：capabilities 是只读的

这是本轮踩得最深的坑，浪费了大量时间。

`server/src/providers/comfyui-profile.ts` L156：

```ts
const supportedModes = inferComfyUiModes(inputs);
```

`sanitizeComfyUiProfile()` **完全忽略客户端提交的 `capabilities.supportedModes`**，
  
改为从 `inputs` 绑定推断（L114-123）：

```ts
t2va   ← prompt
i2va   ← firstFrame
l2va   ← lastFrame
fl2va  ← firstFrame + lastFrame
ref2va ← refImages[0]
```

**推论**：想让一条工作流支持多种模式，必须把 `firstFrame` / `lastFrame` / `refImages` 都绑上。
  
在 `capabilities` 里写什么都没用。

**排查口诀**：preflight 报「生成服务不支持 X 模式」时，先查 `inputs` 绑定，不是查 capabilities。

---

## 三、单 Profile 限制的破解：AddGuide 等效首尾帧

H3Mise 只保存一份 ComfyUI Profile，后导入覆盖前者 → 一次只能挂一条工作流。

`MiniMaxH3ReferenceToVideo` **没有** `first_frame` / `last_frame` 槽位（只有 `ref_images` /
  
`ref_videos` / `ref_audios`），所以纯 ref2va 链的模式上限只有 2 种。

**破解方法**：`MiniMaxH3AddGuide` 的官方节点描述明确写：

> "Anchor an image, a short clip, audio, or a clip with its soundtrack at any frame of a
>   
> MiniMax H3 video. **Chain several nodes to anchor several frames.**"
>   
> —— `comfy_extras/nodes_minimax_h3.py` L175

于是：

| AddGuide 配置      | 语义等效                        |
| ---------------- | --------------------------- |
| `frame_idx = 0`  | I2VA 的 first_frame          |
| `frame_idx = -1` | L2VA 的 last_frame（负数=从末尾计数） |

把这两个 AddGuide 串进 ref2va 链，`inputs` 里就有了 `firstFrame` / `lastFrame` / `refImages`，
  
服务端随即推断出 **5 种模式**：

```
['t2va', 'i2va', 'l2va', 'fl2va', 'ref2va']
```

**实测**：从 2 种 → 5 种，单 Profile 架构的工作流侧限制被彻底绕开。

---

## 四、多帧锚定的正确接线（读蓝图得到，任何文档都没写）

导演台蓝图 `Video to Video (MiniMax H3 Multiframe Reference).json` 的连线模式：

```
positive 逐级串联：ReferenceToVideo → AddGuide1 → AddGuide2 → AddGuide3
latent始终接**源节点**的 LATENT，不是上游 AddGuide 的输出
frame_idx    由 ComfyMathExpression 动态计算
BasicGuider.conditioning          ← 最后一个 AddGuide
SamplerCustomAdvanced.latent_image ← ReferenceToVideo
```

**为什么 latent 要回源节点**：`AddGuide` 的 `output_name` 只有 `['positive']`，
  
它根本不输出 LATENT。若误接上游 AddGuide 会报类型不匹配。

**踩过的坑**：我最初把 AddGuide 的输出当 latent 用，校验器直接报
  
`conditioning 期望 CONDITIONING 实得 MODEL`。

### ComfyMathExpression 的输出顺序

`[FLOAT, INT, BOOL]` —— 接`frame_idx` 必须用**索引 1（INT）**，用 0（FLOAT）会类型不匹配。

### 它的动态槽是 names 型

`values` 是 `names` 模板（不是 prefix），API Format 下槽名是 `values.a`（**带点号**）。

---

## 五、TeaCache 与 FunControlNet 结构性冲突

首次渲染 FunControlNet 链报 `KeyError: 'layout'`。

| 位置                                                                       | 事实                                                                                                 |
| ------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| `comfy_extras/nodes_minimax_h3.py` L509                                  | FunControlNet 的 `after_block` 读 `args["layout"]`，并用 `args["layout"].audio_pos`                     |
| `custom_nodes/ComfyUI-DaSiWa-Nodes/nodes/nodes_minimax_h3_cache.py` L199 | TeaCache 构造的 args 只有 `img / t_emb / mod_segments / rope_freqs / transformer_options`，**没有 layout** |

两者叠加必然 KeyError，**无法调参规避，只能二选一**。

**处理**：FunControlNet 链禁用 TeaCache（保留 LoRA + SageAttention）。

**连带排查**：以下节点都依赖 `args["layout"]`，同属高危：

```
MiniMaxH3FunControlNetApply / MiniMaxH3InpaintLatent / MiniMaxH3SetGenerationMask
MiniMaxH3TimelineSelfLiftSampler / MiniMaxH3FiniteLatentContinuation
```

---

## 六、动态槽在 API Format 下的命名（两种形态）

`COMFY_AUTOGROW_V3` 有两种展开方式，**写错只会报 unexpected keyword argument**：

| 形态           | 生成规则           | 例子                       | 源码依据                                                                       |
| ------------ | -------------- | ------------------------ | -------------------------------------------------------------------------- |
| **prefix 型** | 外层名 + 点号 + 展开名 | `ref_images.ref_image_0` | `_io.py` L2044 `handle_prefix` + L1076 `".".join` + L1180 `f"{prefix}{i}"` |
| **names 型**  | 外层名 + 点号 + 槽名  | `values.a`               | `_io.py` L1180 走 `is_names` 分支                                             |

**索引从 0 开始**（`ref_image_0`，不是 `ref_image_1`）。

**最阴的地方**：`/prompt` 对裸名和正确写法**都返回 200**，只有真正执行到该节点才暴露；
  
`object_info` 静态 schema 里也查不到展开后的槽名。必须靠负向测试验证校验器能拦住。

错误写法（能过 schema，执行期报错）：

```
MiniMaxH3ReferenceToVideo.execute() got an unexpected keyword argument 'ref_image_1'
```

---

## 七、object_info 的字段陷阱

| 字段            | 含义      | 例子（AddGuide）       |
| ------------- | ------- | ------------------ |
| `output_name` | **显示名** | `['positive']`     |
| `output`      | **类型**  | `["CONDITIONING"]` |

**校验器必须读 `output`**。读 `output_name` 会把显示名当类型比对，产生成片误报，
  
甚至**掩盖真正的接线错误**（本轮就出现过误报盖住了撞号 bug）。

其他字段要点：

- 枚举校验读 `input.required[name][1].options`
- 动态槽类型字符串是 `COMFY_AUTOGROW_V3`
- `LoadVideo` 的参数名是 `file`（COMBO，非连线），不是 `video`
- `ModelPatchLoader` 的参数名是 `name`

---

## 八、节点编号撞号（JSON 静默覆盖）

`speed_chain()` 用 40/41/42（LoRA/TeaCache/Sage），
  
`wf_multiframe` 的 AddGuide 最初也用 40/41/42。

**后果**：JSON 同名 key 被后写入者**静默覆盖**，导致
  
`BasicGuider.model` 与 `.conditioning` **双双指向 SageAttention 节点**。

object_info 校验**无法发现**这类错误（每个节点单独看都合法），必须单独查重复 ID。

**预防**：构建脚本里模型段与功能段用**不重叠的号段**（如模型 1-4、加速 40-42、
  
功能 43-45、输出 60-63）；校验器加重复 ID 检测（读原始文本统计同名 key）。

```python
for m in re.finditer(r'^\s{2}"(\d+)"\s*:\s*\{\s*\n\s*"class_type"', raw, re.M):
    dup[m.group(1)] = dup.get(m.group(1), 0) + 1
```

---

## 九、H3Mise 阻塞「comfyui 尚未配置」的四层根因

界面提示「生成 · 阻塞 comfyui 尚未配置，8 个镜头使用当前生成服务」。

| 层 | 根因                                                                         | 依据                                                                                     |
| - | -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| 1 | 只`PUT /profile` 不够，必须再跑 `POST /verify`                                     | `comfyui.ts` L30-34：`configured` 要求 `verification.status ∈ {nodes_detected, verified}` |
| 2 | `refImages` 的 `nodeId` 要指向**持有动态槽的节点**（ReferenceToVideo），不是提供图片的 LoadImage | `registry.ts` L729-738 用 `hasOwnProperty(node.inputs, inputName)` 校验                   |
| 3 | **preflight 读Prompt 的 h3Mode，不是 shot 字段**                                  | 见下                                                                                     |
| 4 | 参考图上限申报太小                                                                  | 镜头有 3-4 张，Profile 只报 2 个                                                               |

### 第 3 层最容易看错

Demo 的 Prompt 按 `i2va` 编译，后来 shot 改成 `ref2va` 但 Prompt 没重编译，
  
于是报「不支持 I2VA」+「缺 first_frame」。

**模式一致性三处**：`shot.h3Mode`、`prompt.h3Mode`、`Profile.supportedModes`（推断值）。

### 叙事锚点校验的适用范围

`preflight.ts` L158：**仅当 `prompt.source === 'deterministic_compiler'` 时**
  
才校验「提示词是否含镜头标题/用途」。`manual` / `ai_compiler` 来源不受此约束。

校验逻辑是**逐字包含** `shot.title` 或 `shot.purpose`：

```ts
const narrativeFacts = [shot.purpose.trim(), shot.title.trim()].filter(Boolean);
if (narrativeFacts.length > 0 && !narrativeFacts.some((fact) => prompt.text.includes(fact))) { /* error */ }
```

---

## 十、H3 的硬约束（会静默或报错）

### 时长只能向上对齐

`comfy_extras/nodes_minimax_h3.py` L38：

```python
def align_frame_count(n):
    while n % 17 != 5:
        n += 1
```

**无条件向上，调用方无法要求向下**。5.0s 只能落 124 帧（5.17s）。

**17k+5 网格**合法帧数：5, 22, 39, 56, 73, 90, 107, 124, 141, 158, 175, 192, 209,
  
226, 243, 260, 277, 294, 311, 328, 345, **362（训练上限≈15.08s）**

| 秒  | 帧   | 实际秒数  |
| -- | --- | ----- |
| 5  | 124 | 5.17  |
| 6  | 158 | 6.58  |
| 8  | 209 | 8.71  |
| 10 | 243 | 10.12 |
| 12 | 294 | 12.25 |
| 15 | 362 | 15.08 |

### 画幅约束

- 短边 768，长边上限 1344（原生 16:9 = 1344×768）
- **不要用 1.0MP 档**：会解成 1376×768，超出 768×1344 像素面积上限
- 0.98MP 或直接给 1344×768
- 边长必须 32 的倍数；**256p 会失败，最低 384p**

### 官方采样器取向

| 场景           | 采样器             | scheduler         |
| ------------ | --------------- | ----------------- |
| 基础 T2VA/I2VA | `euler`         | `simple`          |
| **R2V 参考密集** | `res_multistep` | `beta` / `normal` |

导演台蓝图实测取值：`KSamplerSelect=['res_multistep']`、`BasicScheduler=['simple',20,1]`。

### ref_image_size

`match` = 缩放到生成分辨率（快）；`max` = 2048px 短边（身份保真强，**慢数倍**）。
  
参考 token 每步都带着跑，`max` 会显著变慢。

---

## 十一、音频链路（此前整条缺失）

H3 的联合 latent 含视频张量 + 音频张量，**同一个 latent 可同时解出画面与声音**：

```
SamplerCustomAdvanced.output
    ├── VAEDecode(vae=video_vae)──> images ──┐
    └── VAEDecodeAudio(vae=audio_vae)─> audio ─┤
                                                CreateVideo ─> SaveVideo
```

**只加载 audio VAE 却不接解码 = 成片静音**。这是之前集成工作流的阻塞级缺陷。

ffprobe 验证：

```
旧链: Video h264 768x448, 5.17s            ← 无音频流
新链: Video h264 768x1344 + Audio aac stereo 32000 Hz
```

### audioSupported 硬编码（已打补丁）

上游 `comfyui-profile.ts` 三处写死 `audioSupported: false`，导致工作流实际有音频却不上报。

已加 `inferComfyUiAudioSupported(workflow)`：检测是否有 `VAEDecodeAudio` 类节点，
  
且其输出是否接到某节点的 `audio` 输入。

**改.ts 即生效**：服务用 `tsx src/index.ts` 直跑 TS 源码，不需要编译。
  
`tsc --noEmit` 通过后重启即可。

> 代价：这是本地二次开发，与上游产生分歧，`git pull` 会冲突。原件已备份到
>   
> `应用目录\h3mise\_local_patch_backup\`。

---

## 十二、导演台两个高级能力（此前完全遗漏）

本机 `blueprints/` 三个 H3 蓝图中，有两个含独有能力：

| 蓝图                                        | 子图节点 | 独有能力                               |
| ----------------------------------------- | ---- | ---------------------------------- |
| Image to Video (MiniMax H3)               | 21   | 基础 I2VA                            |
| **Video to Video (Multiframe Reference)** | 43   | `MiniMaxH3AddGuide ×3` 多帧锚定        |
| **Video to Video (Fun ControlNet Union)** | 41   | `MiniMaxH3FunControlNetApply` 姿态控制 |

所需模型本机已就绪：

```
models/model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors (4.5GB)
models/model_patches/minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors   (2.3GB)
models/loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors
```

### 多帧锚定的价值

在参考图之外把 3 张关键帧图钉到 1/4、1/2、3/4 时间点，实现
  
「起幅构图 → 中段动作 → 收尾定格」的漫剧分镜控制。

**实测验证**（抽帧 0/31/62/93/120，锚点设 31/62/93）：
  
帧 0 与 31 复现第1 张输入图、帧 93 复现第 4 张、帧 120 过渡到第 5 张、中点自然过渡。
  
成片 768×1344 · 5.17s · AAC · 787s。

### 蓝图不能直接给 H3Mise 用

三个蓝图都是**界面格式**（`definitions.subgraphs[]` + 节点 `inputs[].link`），
  
H3Mise 要求 **API Format**（`{nodeId: {class_type, inputs}}` 扁平结构）。
  
需在 ComfyUI 前端「Save (API Format)」导出，或按蓝图拓扑手工构建。

---

## 十三、性能实测（768×1344 竖屏）

| 链                         | 耗时             | 成片码率      |
| ------------------------- | -------------- | --------- |
| 时间规划                      | ~5 min         | —         |
| REF2VA 双参考                | 1010s (17 min) | 2.24 Mbps |
| 多帧锚定                      | 787s (13 min)  | 4.28 Mbps |
| Tiled                     | ~30 min        | 9.46 Mbps |
| FunControlNet（无 TeaCache） | ~30 min        | 7.80 Mbps |
| **统一链（4参考+2首尾帧AddGuide）** | **>2.3 h未完成**  | —         |

### 统一链的显存陷阱（重要负面数据）

统一链与多帧链**配置完全相同**（TeaCache `max_steps=6`/`threshold=0.3`、20 步、768×1344），
  
但耗时超出 4~5倍。差异只在参考图数量（4 vs 2）与 AddGuide 类型。

主因是**显存顶满**：15.82 / 16.30 GB。参考图 token 参与每一步计算，
  
叠加首尾帧条件后触发频繁 offload，权重在显存/内存间反复搬移。

| 显存占用      | 可用做法                      |
| --------- | ------------------------- |
| < 14 GB   | 4 参考图 + 多 AddGuide 可行     |
| ~15 GB    | 降到 2 参考图                  |
| > 15.8 GB | 显著变慢，建议降画幅到 768×768 先验证链路 |

**教训**：不要只看节点数与步数估算耗时。**参考图数量是显存与时间的一阶放大器**，
  
在 16GB 卡上 4 张参考图 + 2 个首尾帧锚定已经超预算。

- 竖屏 latent 像素量是横屏（768×448）的 **3 倍**
- GPU 98-99%、显存 10.2~15.7/16.3GB 属**正常计算**，不是卡死
- 新链码率约为旧链（1.27Mbps）的 **7 倍**
- 多帧锚定显存可达15.7GB，接近上限

### TiledSampler 在原生画布下无额外开销

源码 `tiled_sampler.py` L216：tile 网格只有 1 块时走整幅采样，不加wrapper。
  
`tile_len()` 有 `min(..., total)` 钳制，768×1344 下三种 tile 配置都是 1 块。
  
它的设计目的是让「大于 768×1344 的画布」保持原生视野，只有那种情况才多块。


**接法**：`MiniMaxH3TiledSampler` 是**替换** `SamplerCustomAdvanced + BasicGuider +
BasicScheduler + RandomNoise + KSamplerSelect` 这 5 个节点，不是接在后面
  
（L228 内部自调 `comfy.sample.sample`）。

---

## 十四、工作流构建与校验方法论

### 构建脚本优于手搓 JSON

从零用 Python 生成工作流，节点号段不重叠。手工改 JSON 是撞号 bug 的根源。

### 校验器必须做负向测试

改完校验器**注入已知错误**验证它真能拦住，否则只是「看起来在工作」。
  
本轮三次修正都用这招：注入裸名 `ref_image_1`、注入撞号 `43→40`。

### 校验器六项检查

1. 节点类存在
2. 必填项齐全（**跳过 `COMFY_AUTOGROW_V3`**，它没有裸名）
3. 连线指向存在的节点
4. **端口类型匹配**（读 `output` 不是 `output_name`）
5. 枚举值/数值范围（INT 的 step、最小最大）
6. **重复节点 ID**（读原始文本统计）
7. **已知结构性冲突**（TeaCache × layout 依赖节点）

### 动态槽两种形态都要放行，且要能识别裸名

```
合法：ref_images.ref_image_0 / values.a
错误：ref_image_1（执行期才炸）
```

---

## 十五、渲染验证脚本要点

`render_verify.py` 必须：

1. **识别 `execution_error`**（否则失败会被误报成「完成但无输出」）
2. 支持多素材替换 placeholder（列表 / 逗号 / 分号分隔，按节点序轮填）
3. 等待上限按最慢的链设（FunControlNet 竖屏 >25 分钟，设 60 分钟）
4. **超时后必须区分四种状态**，不能一律报「失败」：
   - 查 `/history/{pid}` 有记录 → `DONE`（可能刚完成）
   - pid 在 `/queue` 的 running 里 → `RUNNING`（**没失败，还在算**）
   - pid 在 pending 里 → `PENDING`（前面还有别的任务）
   - 都不在 → `TIMEOUT`（需人工查）

> 实测教训：FunControlNet 链被脚本判为「超时失败」，实际它跑完了并产出了
>   
> 完整成片（768×1344 · 5.17s · AAC · 7.8Mbps）。**脚本退出码不等于任务成败**，
>   
> 判断必须回查 ComfyUI 的 `/history`。

清ComfyUI 队列里的探针任务：

```
POST /queue  {"delete":["<prompt_id>"]}
```

否则每个探针白跑 6-30 分钟。

---

## 排查口诀

| 症状                                          | 先查                                                        |
| ------------------------------------------- | --------------------------------------------------------- |
| preflight 说「不支持 X 模式」                       | `inputs` 绑定（不是 capabilities）                              |
| unexpected keyword argument                 | 动态槽缺外层前缀（`ref_images.` / `values.`）                       |
| 类型不匹配 CONDITIONING/MODEL                    | `output` vs `output_name` 读错，或节点号撞了                       |
| KeyError: 'layout'                          | TeaCache × ControlNet/Inpaint 冲突                          |
| 成片静音                                        | audio VAE 没接 `VAEDecodeAudio` → `CreateVideo.audio`       |
| 时长略长于请求                                     | H3 只能向上对齐到 17k+5 网格                                       |
| 竖屏变方                                        | aspectRatio 只绑了 width，height 没同步                          |
| 引用了不存在的节点字段                                 | `refImages.nodeId` 指向了 LoadImage 而非 ReferenceToVideo      |
| 改了 Provider 却没生效                            | 只 PUT 没跑 verify；或服务未重启（改 .ts 后）                           |
| 界面「点不开」                                     | 旧页面缓存，Ctrl+Shift+R 硬刷新                                    |
| **`'str' object has no attribute 'shape'`** | **Profile 的 refImages 绑错节点类型**，见下节「动态槽的两种语义」              |
| **模型在磁盘上却报 value not in list**              | **Windows 用反斜杠**：`子目录\模型.safetensors`，见下节「模型路径分隔符」        |
| **切画幅后耗时暴涨 / 画面变正方形**                       | **aspectRatio 只能改 width**，见下节「画幅必须成对」                     |
| **POST /interrupt 返回 200 但任务还在跑**           | TeaCache + SageAttention 加速路径不检查中断标志，**只能重启 ComfyUI**     |
| **脚本说超时，任务却还在跑**                            | **脚本超时 ≠ 任务失败**。必须查 `/history/{prompt_id}` 与 `/queue` 再判断 |
| 校验器「全部通过」但实际有错                              | 校验器可能读的不是你以为的文件（硬编码路径/过期快照）                               |

## 中止运行中任务的正确方式

### 现象

`POST /interrupt` 返回 **200**，但任务继续跑，显存不降（甚至从 15.7GB 升到 15.9GB）。
  
连发 3 次、间隔 8 秒，全部无效。`POST /queue {"delete":[id]}` 也返回 200 但只对
  
**排队中**的任务生效，运行中的无效。

### 原因

ComfyUI 的中断是**协作式**的：设置一个内存标志，采样循环在每步之间检查。
  
本机的加速链 `MiniMaxH3Cache`（TeaCache）+ `MiniMaxH3MemoryEfficientSageAttentionPatch`
  
替换了block 调用路径，**不传递也不检查这个标志**，所以中断永远等不到响应点。

### 结论

本机要中止运行中的任务，**只能重启 ComfyUI 进程**。
  
重启会清空整个队列（含 pending），需要重新提交。

### 预防（更重要）

别让坏配置的任务跑进队列。**提交前先核对画布**：

```python
q = json.load(urlopen(COMFY + "/queue"))
wf = q['queue_running'][0][2]
n = wf['6']['inputs']
print(n['width'], n['height'])   # 两者必须不同，且不能是 1344x1344
```

> 实测教训：一个 1344x1344 正方形的任务占了 **2 小时 10 分** GPU，
>   
> 挡住 12 个正常任务，而这些时间全部白费。

## 多分支节点必须各自独立求值

Profile 只改写了**一个** Switch 节点的 `switch`（绑aspectRatio），
另一个保持默认。核算实际画幅时若复用同一开关，会算出假矛盾。

```python
wi = wf['91']['inputs']; hi = wf['92']['inputs']
w = wi['on_true'] if wi['switch'] else wi['on_false']   # 各读各的
h = hi['on_true'] if hi['switch'] else hi['on_false']
```

> 我曾用节点 91 的 switch 去推节点 92，得出「width=768 但 height=1344」
> 的不可能结论。**多分支节点逐个独立求值，别复用一个开关。**

---

## 参考图数量才是耗时主因（修正此前结论）

### 我此前的归因错了
我曾说「统一链 4 参考图导致 3.2 小时」。实际那次画布也是坏的
（1344×1344 / 1.80MP），**两个因素叠加**，我把账全算在参考图上了。

### 分开测量的结果

| 场景 | 画布 | 参考图 | 耗时 |
|---|---|---|---|
| 基准（ref2va链） | 1.03MP | 4 × `placeholder.png` | **17 分钟** |
| job-053（shot-002） | 1.03MP | 4 × **真实图** | **> 1.5 小时** |
| job-052（已废弃） | 1.80MP | 2 真实 + 2 placeholder | > 2 小时未完 |

**变量不是画布，是参考图是否为真实图片。**
placeholder 是纯色小图，token 极少；真实图每步都参与 attention 计算。

### 逐步耗时实测（job-053 / shot-002，1.03MP + 4 真实参考图）

| 阶段 | 步 | 单步耗时 |
|---|---|---|
| 前段 | 1-15 | ~8 分钟/步 |
| 转折 | 16-17 | **3-4 it/s**（TeaCache 命中，几乎免费） |
| 后段 | 18 | **25 分钟** |
| 末段 | 19 | **18 分钟** |
| 末步 | 20 | 进行中 |

**反直觉结论：TeaCache 在多参考图场景下不是加速，而是先快后巨慢。**
`reuse_threshold=0.3` 让第 16-17 步几乎免费（3-4 it/s），
但紧接着的第 18步暴涨到 25 分钟——补偿式的重算叠加高分辨率 latent。

| 场景 | TeaCache 效果 |
|---|---|
| 少参考图 + 占位图（17 分钟基准） | 正向加速 |
| 4 张真实参考图（本例） | **后期急剧变慢，总耗时超基准 9倍** |

**生产建议：4 参考图场景把 TeaCache 关掉或调高 threshold**，
否则会出现「前面很快、后面卡死」的不可预测排期。

### 本机（16GB）实测基准（更新）
- **日常生产建议：参考图降到 2 张**，其余靠identity 权重
- 4 张真实参考图 + 1.03MP + 20 步 ≈ **1.5 小时以上**，务必纳入排期
- 需要角色一致性时，优先用 2 张最关键的（identity + environment）

## allBindings 是全局的，不是该镜头的

`GET /api/shots/:id` 响应里的 `allBindings`（`routes.ts` L483 调
`assetsMod.listBindings(ctx)`，**第二参数为空**）返回**全项目**绑定。

实测：本项目 `allBindings` 给 25 条，而 shot-002 自己只有 4 条。
用它统计「这个镜头有几张参考图」会严重高估，进而错配槽位数。

**正确做法**：
```python
GET /api/assets/bindings?shotId=shot-002# 实测返回该镜头自己的绑定
```

---

## 减少参考图以适配槽位（ref2va 特有）

`comfyui.ts` L125：ref2va 模式取**全部 image 类素材**喂进 refImages，
不按角色优先级筛选。所以**槽位数必须 >= 该镜头的唯一图数**，
否则 preflight 报「N 张参考图超过上限 M 张」并阻塞。

### 清理绑定时的保留优先级
```
identity > environment > (空roles) > first_frame / last_frame
```

**两个必须避开的坑**：
1. `roles=[]` **不等于角色图**。实测 ref-010「最后一卷胶片」是道具，
   把它当角色图保留会挤掉真正需要的 environment。
2. 但也不能一律删空角色——shot-001 唯一的 MISE 绑定就是空角色
  （`ref-001`），删了会失去角色图。

所以顺序是：identity 先占位 → environment 补足 → 空角色兜底 → 删帧类残留。

### 效果
清理 9 条绑定后，8 个镜头从「4 槽只放行 1个」变成
「2 槽全部放行」，单镜耗时预计从 3h20m 降到 20~30 分钟。

脚本模板：`应用目录//h3mise-workflow//clean_bindings.py`
（预演 + `--apply` 两段式，先看清单再删）

