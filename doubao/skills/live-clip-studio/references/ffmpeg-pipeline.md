# ffmpeg 渲染管线实现细节与排障

`render_clip.py` 的完整处理链。改脚本前先读本文。

## 一、处理链总览

```
plan.json + clip_config.json
  └─ 每个素材输入单独渲染为统一参数中间片 in_XX.mp4（此阶段不烧字幕）
       ├─ 视频子切片：trim → setpts(/1.2 变速) → scale+pad(竖屏适配) → drawbox(马赛克)
       └─ 封面/封底：静帧 loop + 静音轨
  └─ 链式 xfade(video) + acrossfade(audio) 拼接，offset 累计推进 → 无字幕底版
  └─ 字幕：全部字幕先换算到成片全局时间轴 → 防重叠排程 → 一个全局 ASS 在底版上一次烧录
  └─ BGM（可选）：stream_loop + volume + amix(duration=first)
  └─ H.264/AAC + faststart 输出
```

> 字幕为什么不在每个子切片里单独烧：xfade/acrossfade 会让相邻子切片在成片里**重叠 0.2s**。
> 若各段独立排字幕，前一条字幕的显示窗口（持续到段末）会和后一条字幕（从段初出现）在这
> 0.2s 转场窗口内同时出现，表现为"前一句没消失、后一句已弹出"。所以必须先拼成底版、再按
> 全局时间轴统一烧一个 ASS。

## 二、关键滤镜参数

### 变速（人声不变调、音画对齐）

- 视频：`setpts=(PTS-STARTPTS)/1.2`
- 音频：`atempo=1.2`（0.5~2.0 范围内只变速不变调；超出范围需级联多个 atempo）
- 视频和音频用同一个系数，时长一致，不需要额外对齐

### 竖屏适配

`scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2`：等比缩放后黑边补齐，不拉伸变形。横屏素材会出现上下黑边，属预期；需要裁剪铺满时改用 `crop`，但会丢画面，先与用户确认。

### 转场

- 视频：`xfade=transition=fade:duration=0.2:offset=<累计时长-0.2>`
- 音频：`acrossfade=d=0.2:c1=tri:c2=tri`（三角淡入淡出，避免接缝爆音）
- 链式：第 i 段的 offset = 前 i 段拼接后的累计时长 − 0.2。xfade 会让两段重叠 0.2 秒，所以成片总时长 = Σ各段时长 − 0.2×(n−1)

### 字幕（libass）

- 文本来源：默认读 `plan.transcript`（原始转写）；若 plan 提供 `transcript_corrected`（AI 语义层
  勘误后的逐字稿，商品名/面料名/价格数字的同音错别字已修正），**优先用勘误稿**，字幕不烧原始错字。
- 时间轴：逐字稿是原始素材时间，先 `(词时间 − 段起点)/1.2` 换算到加速后的局部时间，
  再加上该子切片在**成片中的全局起始偏移**（已计入封面时长与前面每段的 xfade 重叠）。
- 全局偏移：第 i 段偏移 = 前面所有素材时长之和 − 0.2 × 前面已发生的转场数；封面占 0.5s
  也要计入。脚本在渲染中间片时同步记录每个讲段的 `seg_global_offset`。
- **防重叠排程（resolve_overlaps）**：收集完全部字幕后，按 start 排序，相邻两条若时间重叠
  （典型就是跨 xfade 的那 0.2s），把重叠区间**各让一半**——前一条 end 减、后一条 start 加；
  排程后显示时长 <0.2s 的条目直接丢弃。保证任意时刻屏幕上最多一条字幕。
- 最后生成**一个** `subtitles_global.ass`，在拼接好的无字幕底版上一次性 `subtitles=` 烧录。
- 样式在 ASS header 中定义：底部居中 Alignment=2、MarginV 约 230（1920×12%）、字号 80
- 关键词高亮用行内 override：`{\c&H0000F0FF\fs92\b1}关键词{\r}`；`\r` 回到默认样式
- ASS 颜色为 BGR 序（`&H00BBGGRR`，alpha 在前），黄色 = `&H0000F0FF`
- `subtitles=` 滤镜路径转义坑多：脚本 chdir 到 workdir 后只传裸文件名，字体目录传 `/usr/share/fonts`
- 长句按标点拆多条 Dialogue，时间在词段内均分，保证每行不超过约 18 字
- 注意：macOS 上若 ffmpeg 未编译 libass（`ffmpeg -filters | grep subtitles` 为空），整条
  「全局时间轴 + 防重叠排程」的逻辑不变，只把最后的 ASS 烧录替换为 Pillow 生成字幕 PNG +
  `overlay=enable='between(t,a,b)'`（参考本次落地的 render_local.py）。

### 马赛克

`drawbox=...:color=black@1:t=fill:enable='between(t,a,b)'`。时间同样从原始轴换算到局部加速轴。多区域叠加多个 drawbox。脚本只实现纯色遮挡框；若客户要求像素化马赛克，替换为 `crop+pixelize+overlay` 写法。

### BGM 混音

`-stream_loop -1 -i bgm` 循环铺底 → `volume=0.15` → `amix=inputs=2:duration=first`（以人声轨长度为准，不延长成片）。

## 三、时长硬拦截

渲染前预算：Σ中间片时长 − 0.2×(n−1) > `total_max_seconds` 直接退出码 3，不产出废片。
渲染后再用 ffprobe 复核实际时长，超限打 WARN。

## 四、排障速查

| 现象 | 原因 / 处理 |
|------|------|
| `xfade Only 1 input` 类报错 | 中间片数为 1，无需拼接；检查 plan.segments 是否为空 |
| 字幕乱码或方块 | 缺中文字体，`apt install fonts-noto-cjk` 或改 config.font 为已装中文字体 |
| 字幕关键词没高亮 | 逐字稿原文与关键词用字不一致（如"到手價"繁体、被标点隔开）；在 config 补变体词 |
| 音画不同步 | 确认视频 setpts 与音频 atempo 系数一致；不要对中间片再做二次变速 |
| 转场处爆音 | 检查中间片音频是否统一 48k/stereo（脚本用 aformat+aresample 归一） |
| 转场处两条字幕叠在一起 | 字幕被按子切片局部时间轴独立烧录，没走成片全局时间轴；改为先拼底版、再对全部字幕做 resolve_overlaps 后一次烧全局 ASS（见「字幕」节） |
| `cover.jpg: No such file` | plan 相对路径基于 plan 文件目录解析；确认图片与 plan.json 的相对位置 |
| 渲染极慢 | CPU 编码正常现象；可在 config 把 crf 调到 23，或加 `-preset veryfast`（需改脚本） |
| 成片体积过大 | 调大 crf（20→23）；12 秒 1080p 正常约 3~8MB |
| ffmpeg 版本 < 4.3 | 无 xfade；升级 ffmpeg，企业内网源优先 |

## 五、环境安装顺序（企业网络）

1. 企业内网软件源（如有本地 ffmpeg/whisper-model 共享目录，优先使用）
2. 国内镜像：ffmpeg 用系统源或清华镜像；pip 加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`
3. 最后才走 GitHub / PyPI 官方源

faster-whisper 首次运行会下载模型（small 约 460MB）；离线环境提前把模型放到 `~/.cache/huggingface/hub` 或内网模型目录。
