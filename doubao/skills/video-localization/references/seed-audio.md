# SeedAudio 独立配音与本地混音

目标语人声通过宿主内置 SeedAudio 工具生成独立干声音轨，再由固定脚本完成解码校验、时间对齐与背景轨混音，画面保留本地交由 FFmpeg 合成。

## 1. 生成配音规划与字幕草稿

准备正式译稿 `translation-record.json`、`subtitle-styles.json` 和与原片同起点的分离人声。快车道取分轨结果中的人声，工程闭环下载 `media.json` 的 `separated_audio.vocals_audio_url`，Bandit 取 `speech.wav`。

```bash
python3 -B "$SKILL_DIR/scripts/prepare_seed_audio.py" \
  --work-dir "$WORK_DIR" --vocals "$WORK_DIR/vocals.wav"
```

- 连续同一说话人的多句合并朗读，换人或停顿 ≥0.65 秒时切开，保留无对白区间。超过 30 秒在阈值内最后一个完整对白边界拆分。单条对白已超过 30 秒时先在自然断点拆分并核实译文和时间；时间重叠先核实人声边界。
- 每个单元由脚本单独裁出对应原声到 `seed-references/unit-XX.wav`。不足 2 秒追加该角色其他完整对白以满足参考长度，保留原对白时间窗。核对 `reference_spans` 与实际人声，确保清晰无串音。若该角色独白不足，需补充同一人的清晰参考，禁止借用其他人物的声音。
- 用户指定音色时用 `--audio-ref "说话人=地址"` 覆盖该角色的自动裁剪。仅明确共用音色时传全局地址。每条参考须为 2–30 秒、≤15 MB，按顺序对应 `@音频1` 等标记。
- 规划成功后输出 `seed-audio-plan.json` 与 `subtitles-draft.json`。按原始字幕分屏保留各句时间与 ID，生成时每个单元只写一次参考说明，合并译文，提示匹配音色、情绪、自然语速和停顿。不要在 `prompt` 中指定时长。

## 2. 调用宿主 SeedAudio 工具

只用 `audio_to_audio_plus`，严格按计划中的 `request` 传 `prompt` 和 `audio_reference_url_list`。将其中的本地文件通过宿主内置上传能力换成可访问 URL 后调用。不要传独立的 duration、speed 或 language。续跑时若旧计划的提示词指定了时长、包含多角色混读、使用了其他工具或缺少参考音，先重新规划。

- 工具受理后按实际回执取回本地音频文件。仅复用工具、参考音及译稿均与当前计划匹配且合格的音轨。
- 若宿主缺少对应音频入口、调用报错或音频取回失败，记录具体阻塞步骤，并保留已生成的译稿与按原声定时的字幕作为部分交付。

## 3. 验收干声、对齐与混音

取回本地干声文件后，通过固定脚本完成解码校验、非破坏性偏移对齐与背景轨混音：

```bash
# 单轨干声 + 分离出的背景轨混音
python3 -B "$SKILL_DIR/scripts/commit_seed_audio.py" \
  --work-dir "$WORK_DIR" \
  --audio "$WORK_DIR/seed-unit-01.wav" \
  --background "$WORK_DIR/background.wav" \
  --offset 0.0
```

多单元场景逐单元传入：

```bash
python3 -B "$SKILL_DIR/scripts/commit_seed_audio.py" \
  --work-dir "$WORK_DIR" \
  --unit-audio "unit-01=$WORK_DIR/seed-unit-01.wav" \
  --unit-audio "unit-02=$WORK_DIR/seed-unit-02.wav" \
  --background "$WORK_DIR/background.wav"
```

脚本执行以下确定性控制：
- 使用 `ffprobe` 与 `ffmpeg -v error -xerror -f null -` 校验每个干声与背景轨的有效流、时长与完整解码。
- 混音前逐单元裁剪多余首尾静音（保留 40ms 安全缓冲，可用 `--no-trim` 关闭）。干声超过可用窗口 80ms 以上时才用 FFmpeg `atempo` 加速，默认上限为 `--max-atempo 1.25`。偏短时保持原速，背景音乐和音效保持原速。
- 检查 `sync_report.overrun_units`。若加速后仍超窗，按原翻译流程只精简对应译文，更新正式译稿并重新规划，仅重生成受影响单元，复用其余合格音频。确认 `sync_report.status` 为 `aligned` 后再交付。
- 使用 `amix=inputs=2:duration=longest:normalize=0` 和 `alimiter` 合成混音母带 `dubbing-result/final-mix.wav`（无背景轨时直接复用对齐干声）。脚本优先使用原生 `latency=1`，旧版 FFmpeg 自动补齐限幅器尾部并裁掉开头延迟，无需修改命令或 PATH。
- 原子写入 `dubbing-result/dubbed-audio.wav`、`dubbing-result/target-transcript.json` 与含 `sync_report` 的 `project.json`，供 `finish_dubbing_subtitles.py` 和 `export_localization.py` 直接读取。
- 混音前需确认背景轨无明显原对白泄漏且歌曲演唱保留完整。
