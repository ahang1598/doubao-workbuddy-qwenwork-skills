# H3 生成后端 · 云端 ComfyCloud 规格真值（2026-10-18 实测）

> 本机 H3 走的是 **`ComfyCloudMiniMaxH3`**（云端节点），不是本地 W6A8 权重。
> 本文档记录云端后端的实测参数与接线，作为 `SKILL.md §0.5` 的技术支撑。
> **本地 W6A8 后端请回看 SKILL.md §1–§3（显存安全线 / snap17 / 32 倍数）。**

## 1. 节点身份识别

开工前探一次（不要照抄记忆）：

```bash
curl -s --max-time 15 http://127.0.0.1:8189/object_info \
  | python -c "import sys,json;d=json.load(sys.stdin);print([k for k in d if 'H3' in k.upper()])"
```

- 看到 `ComfyCloudMiniMaxH3*` → 云端可用
- 看到本地 `MiniMaxH3*`（导演台链）→ 本地可用
- 两者都在时**问用户选哪个**，默认用探测到的那一个

## 2. 云端节点关键参数（拉自 /object_info schema）

`ComfyCloudMiniMaxH3TextToVideoNode`（T2VA）实测 schema：

| 字段 | 类型 | 取值 / 约束 |
|---|---|---|
| `prompt` | STRING | 提示词正文（同本地五段式骨架） |
| `aspect_ratio` | COMBO | 枚举：`1:1`, `3:4`, `2:3`, `3:2`, `4:3`, **`16:9`**, **`9:16`**, `21:9` |
| `resolution` | COMBO | **仅 `480p` / `720p`**（云端上限，不是 1080p） |
| `duration_seconds` | INT | **5–15**，默认 5；单 clip ≤15s 通常零分段 |
| `seed` | INT | 一致性靠固定 seed + 首帧参考图 |
| 输出 | `VIDEO` | 接 `SaveVideo` 落盘 |

> 🔴 **原生 24fps**：节点 tooltip 明写 "quantises to 17-frame steps at 24fps"。
> 要 30fps 需本地 RIFE 插帧（`comfy_extras/nodes_frame_interpolation.py`，见 §9.8），
> 非 H3 直出。

## 3. 接线（已验证有效）

```
ComfyCloudMiniMaxH3TextToVideoNode  →  (VIDEO)  →  SaveVideo
```

`SaveVideo` 输入 `video: VIDEO`，输出落 ComfyUI `output/` 目录。
I2VA / 首尾帧变体用 `ComfyCloudMiniMaxH3ImageToVideoNode` /
`ComfyCloudMiniMaxH3FirstLastFrameToVideoNode`（同样输出 VIDEO）。

## 4. 云端可用性要求

云端节点要求 ComfyUI 内置 **ComfyCloud** 处于可用状态。可用后重跑同一张 prompt 图即可出片。

## 5. 本地 vs 云端 参数映射速查

| 维度 | 本地 W6A8 | 云端 ComfyCloud |
|---|---|---|
| 资源约束 | 显存安全线 + snap17 + 32 倍数 | 无显存约束 |
| 画幅 | 像素边长 32 倍数任意 | `aspect_ratio` 枚举 |
| 分辨率 | 自由（后 ffmpeg upscale） | 仅 480p / 720p 预设 |
| 时长 | 帧数 `17k+5` 反推 | `duration_seconds` 5–15s |
| 帧率 | 本地采样自由 | 原生 24fps（30 需 RIFE） |
| 运行要求 | 无 | ComfyCloud 可用 |
| 分段 | 超安全线才分段 | 单 clip ≤15s 通常零分段 |
| 一致性 | LoRA + Qwen-Image-Edit | 固定 seed + 首帧参考图 + 云端节点 |

## 6. 切换后端的代价

切换后端 = **重新定整批规格**：prompt 图、`aspect_ratio`/`resolution`/`duration`
与本地 `width/height/frames` 不是同一套参数，不要在一批里混用。
云端试片建议先用最便宜的 `480p / 5s` 验证通路，再升 720p / 拉长时长。
