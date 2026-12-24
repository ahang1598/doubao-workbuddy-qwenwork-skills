# H3 工作流选择矩阵（视频 / 图片 / 音频 / 配音）

> 出片不是「全局一个后端开关」，而是**四类资源各自选工作流**。
> 本表是本机（ASUS 游戏本 / ComfyUI :8189 + 导演台 :8099 + H3Skills :8899）实测可用的
> 工作流全集，并预填了**本机当前工作流（用户确认）作为推荐默认**。
> ⚠️ 编排层已由 H3Mise(:4789) 换成导演台(:8099)：**4789 已于 2026-10-30 卸载**，
> 下文凡出现 4789 的均为历史记录，不要再照做。
> 换机 / 换项目必须重新探查，不要照抄本表当真理。

## 0. 总原则

1. **四类各自独立**：视频、图片、音频、配音各选一个工作流，可混搭
   （如视频=本地 H3、配音=FishAudio），但**每一类在一次批次里锁定一个**，不混用。
2. **推荐列 = 本机当前工作流**：用户已确认，专家默认用它；其他工作流仍可用，让用户按需选。
3. **切换工作流 = 重新定规格/接线**：不同工作流的参数名、节点、接入方式、输出格式都不同，
   不要在一批里中途换。
4. **开工前先探查**：节点/服务是否真在，别凭记忆。

## 1. 工作流矩阵

| 资源类 | 可用工作流（本机实测） | ★ 本机推荐（用户当前） | 关键节点 / 入口 |
|---|---|---|---|
| **视频** | 本地 MiniMax H3 (W6A8) ★<br>本地 theoH3 导演台 (:8099)<br>云端 ComfyCloud H3 | **本地 MiniMax H3 (W6A8)** | `MiniMaxH3ImageToVideo` 等 / 导演台 `/api` / `ComfyCloudMiniMaxH3*` |
| **图片** | Qwen-Image 2.1 本地 ★<br>Qwen-Image API<br>Seedream (字节) | **Qwen-Image 2.1 本地** | `QwenImage21*` / `QwenImageTextToImageApi` / `ByteDanceSeedreamNode*` |
| **音频** | YuE2 ★<br>ACE-Step 1.5<br>MiniMax Music 3<br>Sonilo | **YuE2** | `YuE2GenerateMusic` / `AceStep1.5*` / `ComfyCloudMiniMaxMusic3*` / `Sonilo*` |
| **配音** | FishAudio ★<br>ElevenLabs | **FishAudio** | `FishAudioVoiceSelector` / `ElevenLabsVoiceSelector` |

★ = 本机当前工作流（用户确认），设为专家推荐默认。

## 2. 探查命令（开工前跑一次）

```bash
# A. ComfyUI 生成引擎：看四类节点是否齐全（端口以实际为准）
curl -s --max-time 15 http://127.0.0.1:8189/object_info | python -c "
import sys,json
d=json.load(sys.stdin)
def show(t): return [k for k in d if t.lower() in k.lower()]
print('VIDEO :', show('minimaxh3')[:6])      # 本地 H3 或 ComfyCloudMiniMaxH3*
print('IMAGE :', show('qwenimage')[:6] + show('seedream')[:3])
print('AUDIO :', show('ace')[:4] + show('yue')[:2] + show('music')[:3])
print('VOICE :', show('elevenlabs') + show('fishaudio'))
"

# B. theoH3 导演台（编排层，独立服务，8099）
curl -s -o /dev/null -w "导演台 /api/health -> %{http_code}\n" --max-time 8 http://127.0.0.1:8099/api/health
#   返回 200 即导演台在线；它有 /api /workflows /docs，是驱动 ComfyUI 的编排入口
#   （旧 H3Mise:4789 已于 2026-10-30 卸载，不要再探 4789）

# C. H3Skills（技能/参考前端，8899）
curl -s -o /dev/null -w "H3Skills /docs -> %{http_code}\n" --max-time 8 http://127.0.0.1:8899/docs
```

## 3. 各工作流要点

### 3.1 视频
- **本地 MiniMax H3 (W6A8)** ★推荐
  - 节点：`MiniMaxH3ImageToVideo` / `MiniMaxH3Director` / `MiniMaxH3ReferenceToVideo` /
    `MiniMaxH3FunControlNetApply` / `MiniMaxH3AddGuide` / `MiniMaxH3SigmaShift` /
    `DaSiWaH3ContinuityAppend` 等。
  - 参数（以 `MiniMaxH3ImageToVideo` 为例）：`clip`、`vae`、`prompt`、`width`、`height`、
    `length`（默认 124）、`first_frame`、`last_frame`。
  - 受**显存安全线 + snap17 + 32 倍数**约束（见 SKILL.md §1–§3）。16GB 笔记本显存吃紧，
    按 §3 安全线选参数，跑 `preflight.py`。
- **本地 theoH3 导演台 (:8099)**
  - 「Director Workstation」REST API（`/api`、`/api/health`、`/workflows`、`/docs`）。
  - 是**编排层**，驱动 ComfyUI 出片；完整接入见 `references/h3mise-integration.md`，
    一键配置见 `scripts/setup_provider.py`，9 条可用工作流见
    references 目录下的 wf_ 系列文档。
  - ⚠️ 旧 H3Mise(:4789) 已于 2026-10-30 卸载，本条端口为 8099。
- **云端 ComfyCloud H3**
  - 节点：`ComfyCloudMiniMaxH3TextToVideoNode` / `…ImageToVideoNode` /
    `…FirstLastFrameToVideoNode`，输出 `VIDEO` 接 `SaveVideo` 落盘（已验证）。
  - `resolution` 仅 480p/720p、`duration` 5–15s、原生 24fps（30 需 RIFE），依赖 ComfyCloud 节点可用。
    完整真值见 `references/h3-backend-cloud.md`。

### 3.2 图片
- **Qwen-Image 2.1 本地** ★推荐
  - 节点：`TextEncodeQwenImage21`、`QwenImage21Cache`、`EmptyQwenImageLayeredLatentImage`、
    `QwenImageDiffsynthControlnet`、`TorchCompileModelQwenImage` 等。生图主力。
- **Qwen-Image API**
  - 节点：`QwenImageTextToImageApi`、`QwenImageEditApi`（走云端 API）。
- **Seedream (字节)**
  - 节点：`ByteDanceSeedreamNode` / `…V2` / `…V3`。

### 3.3 音频（音乐 / 音效）
- **YuE2** ★推荐
  - 节点：`YuE2GenerateMusic`。
- **ACE-Step 1.5**
  - 节点：`EmptyAceStep1.5LatentAudio`、`TextEncodeAceStepAudio1.5`（本地，comfyui-music 技能同代次）。
- **MiniMax Music 3**
  - 节点：`MiniMaxMusic3TextEncode`（本地）/ `ComfyCloudMiniMaxMusic3TextToAudioNode`（云端）。
- **Sonilo**
  - 节点：`SoniloTextToMusic`、`SoniloVideoToMusic`。

### 3.4 配音（TTS）
- **FishAudio** ★推荐
  - 节点：`FishAudioVoiceSelector`、`FishAudioInstantVoiceClone`。
- **ElevenLabs**
  - 节点：`ElevenLabsVoiceSelector`、`ElevenLabsInstantVoiceClone`。

## 4. 决策流（开工第一问）

1. 跑 §2 探查，确认四类节点/服务哪些在线 → 哪些工作流可用。
2. 用户没指定 → 用 §1「★ 推荐」列（本机当前工作流）。
3. 用户指定了 → 用用户选的，并在批次方案里**显式写明**：
   `视频=本地H3 / 图片=Qwen2.1 / 音频=YuE2 / 配音=FishAudio`。
4. 同一批次内每类锁定一个工作流；切换 = 重新定规格/接线，不要一批里混用。
5. 高影响动作（跑批量、覆盖产物）先确认再执行；装机等人工项需使用者在本地完成。
