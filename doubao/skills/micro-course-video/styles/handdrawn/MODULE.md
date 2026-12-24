---
name: handdrawn
display_name: "手绘分镜动画"
description: 用 Canvas 手绘矢量分镜 + 旁白字幕，做 20~60 秒的解释短片，并逐帧确定性渲染成 MP4。视觉语言为马卡龙平涂卡片、深藏青双描边、红色黑体标注、铅笔"正在画"符号、深色字幕条、上一幕缩略图记忆锚点。当用户要求把某个概念/架构/原理做成手绘风讲解短视频，要求"复刻这种手绘动画视频的风格""做一支带旁白的说明动画/样片""用分镜卡片和箭头讲清楚一个流程"，或提到白板动画、rough 手绘感、Excalidraw 风、分镜动画、知识类动画短片时使用。
---

# 手绘分镜动画

做一支"看起来是有人在白纸上边画边讲"的短片：所有卡片、箭头、人物都是代码算出来的手绘线条（不是模板、不是生成式视频），旁白 TTS + 压字字幕，逐帧渲染成 MP4。

**方法来源**：对一支抖音 super-agent 科普动画（340s）做过逆取证——它是 2D 矢量手绘 + 逐元素描边生长（stroke 动画）+ 文字逐字写入 + 图标弹入 + 旁白字幕合成，无生成式模型痕迹。本 Skill 把这套语法固化成可复用资产，`assets/template/index.html` 里已有全部手绘原语和两幕脚手架。

## 环境前提（先验，缺一不可）

```bash
which chromium ffmpeg node          # node ≥ 18（用内置 WebSocket 连 CDP）
fc-list | grep -i "Noto Sans CJK"   # 中文字重需要 600/700/900
```

字体：中文 `Noto Sans CJK SC`，英文手写体已内置 `assets/template/fonts/Caveat.ttf`。不要换字体——换掉就不像了。

## 流程

### 1. 先定旁白，再谈画面

画面跟着旁白走。先写 10~14 句旁白，每句 ≤ 12 字、能一口气念完，总时长 20~60s。写成一行一句的纯文本，**不要**先画分镜。

### 2. 起工程

```bash
cp -r "${MODULE_ROOT}"/assets/template <项目目录>/video
cd <项目目录>/video && mkdir -p audio out
```

`video/` 里有：`index.html`（渲染器）、`fonts/Caveat.ttf`、`tools/capture.mjs`（CDP 逐帧录制）。

### 3. 配音 + 量时间轴

调用 `audio_to_audio_plus`，上传包内 `$SKILL_ROOT/assets/voice-reference/doubao-voice-reference.mp3`，优先一次生成整段旁白（不要一句一个文件）；若服务限制必须分段，按真实时长顺序拼接且段间不重叠，落成 `audio/vo.wav`。先确认音频文件被成功上传并记录生成结果；连续失败则标记阻塞，不改用其他音色。

然后用脚本量句读切点，**不要凭感觉写 CUE 时间**：

```bash
bash "${MODULE_ROOT}"/scripts/vo-timing.sh audio/vo.wav
```

输出每段静音的起止与“建议切点（静音中点）”；切点必须来自最终音频，不能使用预估时长。把切点填进 `index.html` 的 `CUES`（起/止/文案），令 `DUR = 末条 CUE 结束 + 0.3`。字幕与旁白对不齐，观感立刻垮。

### 4. 分镜

只动两处：`const T = {...}`（绝对时间表）与 `drawSceneA / drawSceneB`（两幕正文）。动手前读 `references/storyboard-grammar.md`（镜头类型与配比、时间表模板）。

必须遵守的机械规则：

- 元素位置**不随 t 插值**，只用 `T` 里的时间 + `strokePath/writeText` 的 progress 驱动。否则实时预览与帧渲染会不一致。
- 线条一律 `roughRect/roughCurve/roughLine/roughArc` 生成点集再按弧长累加；抖动幅度 `2.0~2.8`，线宽 `1.6~2.8`。
- 卡片一律"生长 + 铅笔跟随"：`card()` 返回笔尖 `tip`，只在 `0 < progress < 1` 时 `pencil(tip.x, tip.y, tip.a + Math.PI)`。
- 文字一律 `writeText`（裁剪式逐字写入），不要整段 `fillText`。
- 同屏最多 3 个红色标注；红色只给结论句与"禁止/错误"，不做装饰。

### 5. 静帧抽检（必做，别跳过直接渲全片）

```bash
STILLS=1.5,5.5,7.4,12.0,18.5,24.0 node tools/capture.mjs   # 输出 frames/still_*.png
```

抽检点覆盖：每个元素**首次出现后 0.3~0.5s**、每次转场中点、收尾定格。逐张看图，对照 `references/style-guide.md` 末尾的验收清单；出现压字、空画面、箭头指向空处、文字被卡片边裁掉，改版式后重抽。

### 6. 全片渲染 + 合成

```bash
bash "${MODULE_ROOT}"/scripts/build_video.sh . audio/vo.wav out/video.mp4
```

720p/25fps 约 2.5~4 分钟（≈4.5 帧/秒）。脚本自动按帧数算时长、用 `apad` 补静音尾巴、输出 `out/video.mp4` 并打印 ffprobe 结果。

### 7. 交付前验收

```bash
ffmpeg -y -v error -ss 15.5 -i out/video.mp4 -frames:v 1 qa.png   # 抽 2~3 帧复核
ffmpeg -hide_banner -i out/video.mp4 -af volumedetect -f null -   # mean_volume 应在 -18~-10dB
```

核对：字幕与画面在同一条拍子上、末帧不是黑的、音轨不是静音。视频用 `<RichMediaCard>` 交付（本地绝对路径要带当前 env_id），不要用 `present_files` 或 Markdown 图片语法。

## 竖屏 / 其他比例

`DUR` 不动，重排成单列：卡片宽 ≥ 900、字号 ×1.35、字幕条贴底 40px；同时改 `capture.mjs` 的 `WIDTH/HEIGHT`，CDP 视口必须与画布一致。

## 常见翻车

| 症状 | 原因 | 处理 |
|---|---|---|
| 首版只剩文字，线条全丢 | `roughRect` 里 `pts.arc` 未初始化 → 坐标 NaN | 每个点集先 `arc: 0` 再累加 |
| 缩略图偏出边框 | 缩小平移量写死 | 用内容锚点插值：`ax = x0*(1-sp) + 目标x*sp`，再 `translate(ax - x0*s, ay - y0*s)` |
| 画面比旁白早 2s | `T` 按"想要的节奏"排，没跟 CUE 对齐 | 把该元素时间绑到对应 CUE 起点 +0.1~0.2s |
| 箭头指空、或穿过正文 | 终点用了估算坐标 | 终点取目标卡片中心；起点放源卡片底边下方 8px；侧向箭头 `bow ≤ 0.1` 以免扫到栏目标题 |
| 收尾红字被字幕条压住 | 红字 y > 585 | baseline ≤ 588，下划线 ≤ 620 |
| 中途一段几乎空白 | 转场拍子太长 | 占位框/分界线提前 0.5s，或给这一拍补最小动作 |

## 参考

- `references/style-guide.md` — 调色板、描边与图标参数、构图网格、字幕条规格、验收清单
- `references/storyboard-grammar.md` — 六类镜头、镜头配比、时间表模板、旁白写法


## 根规范优先

执行前读取 [路径约定](../../references/layout.md) 和 [统一旁白](../../references/narration.md)。全局语音规则优先于历史示例：音色由上传的参考文件决定，不以音色 ID 或旧脚本重新生成；根入口已确认风格时，本模块直接连续成片。
