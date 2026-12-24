# 配音后字幕对齐与画面布局

通过 [SeedAudio 独立配音](seed-audio.md)完成干声验收与混音并生成 `project.json`、`subtitles-draft.json` 后，使用固定脚本完成目标语发声时间对齐与分屏切分。

## 字幕与合成

确保已加载 [MediaKit 鉴权](commands.md#加载-mediakit-鉴权)，直接运行：

```bash
python3 -B "$SKILL_DIR/scripts/finish_dubbing_subtitles.py" --work-dir "$WORK_DIR"
```

脚本直接将本地验收通过的干声轨 `dubbing-result/dubbed-audio.wav` 传给原生 `mediakit-cli video asr-subtitles`（常见语言自动映射标准语言码，其余语言由 ASR 自动识别），并复用 `shared query-task` 轮询至终态，无需额外转码或上传 VOD。

准备配音时，`prepare_seed_audio.py` 已从 `translation-groups.json` 与 `translation-source.json` 提取原片 `label: "dialogue"` 分屏证据写入 `subtitles-draft.json`。原片决定屏数和换屏参考，目标语干声 ASR 决定每屏实际起止时间：

- **生成 ASS 与同步核查**：将回执中的 `subtitles` 路径直接传给 [render_subtitles.py](subtitle-layout.md#生成-ass)。当目标语 ASR 仅返回分段时间而缺少词级 `words` 时，脚本自动按段内词序估算对齐并标记 `asr_segment_estimated`，同时在 `sync_metrics` 输出对齐覆盖率、相对原片起点偏差 P90 与最差段。`alignment_status=degraded` 表示存在估算边界或拆屏复核项（见 `timing_review_ids`、`split_review_ids`），可先生成预览 ASS；若出现 `sync_gate=needs_review`（全部对白回退原片时间），正式交付前须先补对齐。
- **等待识别**：回执为 `waiting` 时沿同一 `--work-dir` 续跑；`code=in_progress` 时等待占用锁的进程返回。单轮等待上限 180 秒，超时后继续用已有字幕与规划时间生成 ASS，后续续跑仍可复用原 `task_id` 升级时序。
- **异常回退**：ASR 不可用或回执异常时保留配音稿与原片分屏并在 `issues` 记录原因；独立字卡时间无效时跳过该条目并记 `screen_time_invalid`。
- **最终合片与同步门禁**：`export_localization.py` 合入 `dubbing-result/final-mix.wav`，导出前自动核查「配音对原片超窗」与「字幕对最终配音覆盖率」；存在严重未对齐或超窗时默认阻断正式导出，仅在明确需要导出预览版时传入 `--allow-degraded-sync` 并在交付说明中标注偏差。按[交付规则](subtitles-delivery.md#导出与验证)执行。

## 同一配音段的画面布局

同一个配音段涉及不同字幕位置，或自动切点需要按含义复核时，可通过 `WORK_DIR/dialogue-layout.json` 按配音段 ID 覆盖显示区间，每屏记录原片 `start/end`、确认的 `source_text` 和对应 `style`：

```json
{
  "seg-4": [
    {"start": 4.25, "end": 5.6, "style": "transition", "source_text": "也有可能……"},
    {"start": 5.61, "end": 8.2, "style": "quote", "source_text": "是守塔人忘了点亮灯塔。"},
    {"start": 8.21, "end": 11.9, "style": "quote", "source_text": "那样的话，我本该检查那盏灯。"}
  ]
}
```

干声验收后运行只读入口查看可选择的切点与 `input_sha256`：

```bash
python3 -B "$SKILL_DIR/scripts/finish_dubbing_subtitles.py" --work-dir "$WORK_DIR" --inspect-layout
```

按原片字幕顺序与含义选出每次换屏前最后一个译文片段的 `end`，写入 `WORK_DIR/dialogue-layout-cuts.json`（键为配音段 ID，值包含 `input_sha256` 与升序 `cuts` 数组），再重新运行 `finish_dubbing_subtitles.py`。脚本校验哈希与切点后从同一份译文连续切片并保持各屏样式。
