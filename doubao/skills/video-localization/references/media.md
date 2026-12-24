# 快车道：素材处理与交付（简单底部字幕适用）

本参考适用于满足 [擦除双通道路由](../SKILL.md#擦除双通道路由按可观察特征自动分流) 快车道条件的简单底部字幕场景；命中任一复杂条件或首擦抽检不通过时，立即切换至工程闭环参考（[router-erasure.md](router-erasure.md)、[erasure.md](erasure.md)）。

## CLI 输入和任务回执

运行前查看当前 `--schema`。下面的 `$source`、`$dub` 均填写本地绝对路径或当前命令接受的输入。若元数据工具无法返回所需字段，用 `ffprobe -v error -show_streams -show_format -of json "$source"`。

```bash
mediakit-cli video probe-video-metadata --video-url "$source"
mediakit-cli video asr-subtitles --video-url "$source" --enable-speaker-info
mediakit-cli video video-ocr --video-url "$source" --mode Detailed
mediakit-cli audio separate-voice --video-url "$source" --scene Narrate --output-format wav
mediakit-cli video asr-subtitles --audio-url "$dub"
mediakit-cli shared query-task --task-id "$task_id" --poll-complete --max-poll-timeout-seconds 60
```

按工作范围选择命令。分离场景按内容调整，例如短剧用 `Drama`。语言代码只传当前 ASR schema 支持的值，否则用自动识别。长片超出单次限制时按连续范围切片，保存分段起点并回填到原片时间，核对重叠。收到任务 ID 后持久化原请求和状态；等待窗口结束沿原 ID 续查。下载并探测终态结果中实际可用的文件，区分时间单位并核对结果对应的音轨。

## 擦除与重建

1. 结合 OCR 与画面抽帧写清每个目标的类型、秒级起止、原画面坐标和保留项。对白换屏使用前后帧，区分字幕、水印、角色标签和资料。待定区域缩小范围复核。
2. 对普通硬字幕优先使用 `video erase-video-subtitle`。当字幕或后加标题靠近保留内容、只处理特定时间或矩形时，用 `video erase-video-subtitle-pro` 的 `--mode`、`--erase-ratio-location`、`--time-segment-filter`，按当前 schema 将画面框归一化到 [0,1]。不同框和时段组合有误擦风险时分别限定任务范围，每步保留上个通过复核的画面。文字水印用局部 Text 模式。图形水印仅在有合适、已验证的局部处理能力时处理；固定区域可局部修复，用户接受遮挡时可按明确的框和时段用 `editing gaussian-blur-video`。移动或遮住主体的图形先核对时序和边界，无法可靠处理时报告残留与时间。
3. 抽取原片与擦除结果的头尾、每个区域生效和退出帧及附近原生文字帧，直接查看抽帧对比并核对时长和尺寸。**若抽检发现明显残字、误擦保留文字或复杂背景糊化，立即升级至工程闭环通道（[erasure.md](erasure.md#擦除验收)）执行裁图验收与自动补擦。**需要填充、裁切或者坐标换算时，根据实际输出重新校验字幕位置。将通过复核的画面路径与证据写入任务记录，后续预览和成片沿用同一画面。

## 混音与对齐

- 配音只用 `audio_to_audio_plus`。按[配音规划](seed-audio.md#1-生成配音规划与字幕草稿)用 `--vocals` 传完整分离人声，自动按同一说话人的连续对白和 30 秒上限裁剪参考，换人拆分。仅超出可用窗口时加速干声，默认上限 1.25 倍，保持音乐和音效原速。按 `sync_report.overrun_units` 仅精简并重生成仍超窗的单元。
- 用分离结果中的背景轨与配音混音。保留原 BGM、演唱和音效，遇到分离误删或漏人声时复核并记录。有原片干净 M&E 时直接复用。合片前把目标人声与背景轨对齐到节目零点，按原片有声时间和峰值控制增益；可由 `commit_seed_audio.py` 生成混音母带，也可按 [seed-audio.md](seed-audio.md#3-验收干声对齐与混音) 中的 FFmpeg 混音参数手动合成 `mix.wav`（无背景时单独使用对齐后的配音轨）。

## 本地字幕和导出

使用随包的 ASS 渲染器。依赖 Python 3、Pillow、可用的目标语字体及具备 libass 的 FFmpeg。需要安装时在任务虚拟环境安装 Pillow。先起草这两个 UTF-8 文件，时间使用输出的秒数，`video` 填交付画面显示尺寸。可以为标题、字幕和屏幕注释各设一个样式。

```json
{"video":{"width":720,"height":1280},"subtitles":[{"id":"line-1","kind":"speech","start":0.62,"end":2.41,"style":"speech","text":"I'm on my way."}]}
```

```json
{"speech":{"font_file":"/absolute/path/to/font.ttf","font_size":44,"max_lines":2,"max_width":620,"max_height":130,"margin_v":145,"primary":"#FFFFFF","outline":"#000000","outline_width":2,"alignment":2}}
```

位置可用 `position: [x,y]`，坐标为输出像素，`alignment` 定义对齐锚点。输入画面字幕需要多个位置时建立不同 style。由脚本核对文字是否装得下，读取回执的 `rendered_font_size` 与 `preview_time`；检查复杂字形与实际换行、边缘裁切和字幕避让。

```bash
python3 "$SKILL_DIR/scripts/render_subtitles.py" \
  --subtitles timed-cues.json --styles subtitle-styles.json --output localized.ass
ffmpeg -n -i checked-picture.mp4 -i mix.wav -map 0:v:0 -map 1:a:0 \
  -vf 'ass=localized.ass:fontsdir=fonts' -af apad -t "$picture_seconds" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -movflags +faststart localized.mp4
ffprobe -v error -show_streams -show_format -of json localized.mp4
ffmpeg -v error -xerror -i localized.mp4 -map 0:v:0 -map 0:a:0 -f null -
```

在任务目录运行，`picture_seconds` 用已核对画面的实际时长，合前核对所有目标对白含尾音均落在此范围。用同一滤镜生成局部预览再跑完整输出。超过最终画面范围的对白、错位的屏幕文字或不明背景残留应在提交前定位。
