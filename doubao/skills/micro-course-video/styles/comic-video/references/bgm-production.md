# 背景配乐（BGM）生产

旁白始终是全片**唯一的人声**：不生成角色对白、角色配音或对白气泡。BGM 是一条独立的**非人声**背景音乐轨，与旁白人声分离，用于烘托儿童历史故事的氛围，不得出现演唱、歌词或说话声。

## 1. 适用边界

- 标准成品包含一条全局 BGM 音乐轨，与逐镜旁白音频同时存在；BGM 在 Remotion 中以独立 `<Audio>` 渲染，不改变镜头时间轴、字幕、姓名签和总时长。
- 当前版本只支持**单首曲目全局贯穿**（可循环、低音量、首尾淡入淡出）。按场景分段切换多首曲目的多轨配乐不在支持范围内，不得在 props 中写入多个 BGM。
- 逐镜音效（sound effect）不属于标准合成链路：声音服务虽提供音效生成接口，但 Remotion 模板不渲染逐镜音效，默认不启用。

## 2. 按故事风格选曲

以锁定策划包的题材、时代背景、`narrator_direction` 情绪曲线和儿童受众为依据选择曲目，优先使用 RAG 推荐，标签目录用于复核与补查：

```bash
# RAG 按故事描述推荐（主路径）
python3 -B scripts/run_sound_workflow.py bgm-recommend \
  --description "中国春秋历史故事，齐国大夫出使楚国，儿童向手绘漫画，机智从容的朝堂辩论，中式古风民乐" \
  --style-tags 民族国风,古风,Ambient \
  --instrument-tags 古筝,竹笛,琵琶,二胡 \
  --mood-tags 从容,轻松,诙谐 \
  --scene-type 剧情对话 --top-k 5

# 标签/关键词目录复核（辅路径）
python3 -B scripts/run_sound_workflow.py bgm-catalog --keyword 古风 --limit 10
```

选曲硬约束：

1. 必须是纯器乐、无人声、无歌词；乐器或曲目信息含“人声/合唱/演唱/歌词/vocal”且没有明确“无人声/纯音乐/器乐”说明的曲目直接排除。
2. 风格贴合题材与儿童受众，优先民族国风、中式奇幻、Ambient 等克制曲风；避免强工业打击、恐怖压抑、高情绪强度或快节奏盖过人声的曲目。
3. 优先选择 `status == "可用"` 的曲目；返回“待验收”等状态时允许使用，但必须在选曲记录中写明复核依据（来源标签、乐器信息、时长与电平）。
4. RAG 与目录只返回候选，不能替代判断。按阶段 0 风格卡的曲风标签加上述硬约束自动定 1 首，把选定结果与满足硬约束的依据写入 `input/bgm-selection.json`，并写明选择理由；曲目在交付说明中告知用户，需要更换时按返修处理。

选曲文件协议（`HISTORY_COMIC_BGM_SELECTION`，当前版本 `tracks` 只允许 1 首）：

```json
{
  "schema": "HISTORY_COMIC_BGM_SELECTION",
  "tracks": [
    {
      "bgm_id": "bgm_163",
      "name": "茅庐访贤",
      "audio_url": "https://example.com/path/to/instrumental.mp3",
      "status": "可用",
      "scene_type": "剧情对话",
      "mood_tags": ["温暖", "宁静"],
      "style_tags": ["民族国风", "Ambient"],
      "instrument_tags": ["笛子", "古筝", "二胡"],
      "prompt": "纯音乐，禁止任何人声与歌词。",
      "selection_reason": "民族国风纯器乐、无人声，情绪从容，适合儿童历史叙事铺底"
    }
  ],
  "mix": {"volume": 0.18, "loop": true, "fade_in_frames": 30, "fade_out_frames": 45}
}
```

## 3. 下载与质检

```bash
python3 -B scripts/prepare_bgm_asset.py \
  --selection input/bgm-selection.json \
  --base-dir . \
  --output input/bgm-asset.json
```

脚本会：

- 校验选曲 schema，拒绝多轨、缺字段、非 HTTP 音源以及疑似含人声的曲目；
- 下载到 `public/bgm/<bgm_id>.mp3`，输出路径不得逃逸项目目录；
- 用 ffprobe/ffmpeg 全量解码，校验存在音频流、时长为正、非纯静音，并记录时长、均值/峰值电平与编码信息；
- 应用混音参数并输出 `HISTORY_COMIC_BGM_ASSET`。混音取值范围：`volume` 限定 0.05—0.5（默认 0.18，旁白清晰度优先），`fade_in_frames`/`fade_out_frames` 为 0—600 的非负整数（默认 30/45 帧），`loop` 为布尔值。

“待验收”状态、接近满幅峰值等情形会给出 warning 并标记 `requires_manual_acceptance`，必须按来源标签、乐器信息与实测电平逐条复核并记录依据；脚本通过不代表听感合格。

## 4. 接入时间轴与合成

生成生产产物时通过 `--bgm-asset` 传入，BGM 配置会写入 Remotion props 顶层 `bgm` 字段，生产清单同步记录：

```bash
python3 -B scripts/generate_production_artifacts.py \
  --input input/preproduction-package.json \
  --namecard-config input/namecards.json \
  --audio-manifest input/audio-manifest.json \
  --bgm-asset input/bgm-asset.json \
  --retime-to-audio \
  --output-dir temp_data/render-input
```

`prepare_remotion_project.py` 会自动把 props 引用的 BGM 文件复制到工程 `public/`。模板 `Video.tsx` 仅在 `auditMode === 'normal'` 时渲染一条全局 `BgmLayer`：从第 0 帧起按 `loop` 循环，用帧驱动 `volume` 包络实现开头淡入、结尾淡出和恒定低音量；字幕遮罩/背景审查模式不渲染 BGM，因此覆盖层截图不受影响。

不传 `--bgm-asset` 时 props 不含 `bgm` 字段，模板与原有旁白-only 流程完全兼容。

## 5. 验收与变更

- 终片仍运行 `scripts/validate_video.py`：分辨率/帧率、全量解码、时间轴帧数、黑场和音频电平检查对混音后的整片继续有效，确认没有削波、音轨未异常提前结束。
- 确认项分两层：**客观门**由脚本与实测数据判定——曲目来源标注为纯器乐无人声、全量解码成功、非静音、施加 `volume` 后 RMS 至少比旁白 RMS 低 12 dB、混音后峰值不触顶削波、首尾淡入淡出帧数生效；**听感层**（淡入淡出是否自然、留白处是否突兀）无法由执行方确认，写入交付说明的“未覆盖项”，并提示用户可要求复听或换曲。
- BGM 曲目、混音音量或淡入淡出变化属于声音/合成参数变更：重新生成 bgm-asset 与 props、重建 Remotion 工程并重新渲染、重新走成片校验；镜头画面、字幕和旁白文本不受影响时无需重做图像或重新自锁。
- 可选配乐服务默认关闭，只有明确配置授权服务地址与曲目使用范围后才启用，不携带 PPE 调试头。服务不可用时可交付无 BGM 清读版并注明，不使用未知来源音乐。
