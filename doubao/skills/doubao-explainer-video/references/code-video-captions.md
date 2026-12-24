# 字幕生成、同步与完整显示

讲解默认要求真实旁白和完整字幕，要求来自任务根 `delivery-requirements.json`，不随现有素材改变。图内标题、阶段卡和公式标签不能替代完整字幕。音乐展示不自动加旁白；用户要求字幕时可添加独立文字轨。

## 新旁白：按逐句音频构建字幕

先按语义分句，通常每句约12–24个汉字，长句拆成完整语义单元；取得每句最终配音后再按实际声音排时间，不先配整段再按字数均分。读音替换只进入配音请求，字幕保留原文。音色仍遵守[原有声音策略](code-video-audio-delivery.md)，分句不授权换音色。

取得逐句、最终版本的 PCM WAV 后，用随包脚本合并音轨并生成字幕。输入 `sentences.json` 中的路径相对此文件：

```json
{"sentences":[
  {"text":"先观察水面发生的变化。","file":"sentence-01.wav","pauseAfterSec":0.25},
  {"text":"再比较两次实验的结果。","file":"sentence-02.wav"}
]}
```

```bash
python3 "$CODE_VIDEO_SKILL/scripts/build_caption_track.py" sentences.json --output-dir public/audio/voice-v1
```

脚本按 WAV **实际采样数**合并句子和间隔，并从同一时钟写出：

- `narration.wav`：合并后的完整音轨。
- `captions.json`：字幕数组，`timingSource:"sentence-audio"`。
- `narration.json`：完整原文、音频文件名和字幕，可接入现有计划。
- `subtitle-timing.json`：输入音频与文字哈希、采样边界、输出音轨哈希，供复核。

默认句间停顿0.25秒，字幕在该句文件结束时消失。可用 `pauseAfterSec` 或 `--gap-sec` 调整停顿；可选 `initialSilenceSec` 同时偏移声音和字幕。文件内原有留白会保留，必要时根据实际声音先修剪。脚本不识别人声起止、不检查口播内容，不是 ASR 或逐词强制对齐。所有输入须同采样率、声道和位深；可用现有媒体工具先统一为 PCM WAV。

Remotion：将输出 `narration.json` 内容放入 `scene.narration`，把 `audioFile` 改成相对 `public/` 的实际路径，例如 `audio/voice-v1/narration.wav`。删除 `timing.silentSec` 后按原流程登记音频。一个场景可承载多句，不需要一句一个镜头。

公共合成：将完整 `text` 和 `captions` 写入同一个 `role:"narration"` 音轨，`file` 指向合并 WAV，按原流程登记。音轨 `startFrame` 仅在合成时加一次，不要提前加到字幕时点。更换声音、语速或分句后重新构建、登记并保留新回执。

## 已有整段配音

有真实分句时点时，直接导入以下数组。时间相对当前音频起点，区间半开 `[startSec,endSec)`，顺序不重叠且完整位于音轨内：

```json
{"text":"完整口播第一句。第二句。","captions":[
  {"text":"完整口播第一句。","startSec":0.1,"endSec":2.0,"timingSource":"listening"},
  {"text":"第二句。","startSec":2.2,"endSec":3.5,"timingSource":"timestamps"}
]}
```

`listening` 表示实际试听定位；`timestamps` 表示已有可信时间戳；来源声明不会自动验证音轨。短句可省略 captions，由实测完整文件时长生成 `track` 区间。没有可靠时点时，使用当前可用的试听、转录/对齐能力或逐句配音路径，按实际能力规划，不伪造时间戳或转录结果。不为取字幕额外创建云端会议纪要、笔记等文档。

字幕正文只允许显示空白与换行变化，不省字、替换、重复、乱序。42个非空白字符只是单条容量保护，不是推荐句长。渲染器会重新排版异常换行，不把几十个换行照搬进画面。仍超出容量时，在真实词句时点进一步分句，或调整布局后重测；不裁切、省略或无限缩小。

## 配乐／无声视频的独立字幕

用户只要配乐和字幕时，交付要求可以是：

```json
{"schemaVersion":1,"purpose":"showcase","audio":"music","captions":true}
```

讲解任务改成配乐或静音时，仍须按用户明确选择记录 `reason`。字幕与声音要求独立，不能伪造 narration 音轨来开启字幕。

- Remotion：无旁白场景增加 `scene.captions`，时间相对场景内容起点，系统只加一次 `leadFrames`。
- 公共 composition：在 `subtitles.events` 添加字幕，时间是全片秒数；设置 `subtitles.enabled:true`。
- 自主编排使用 `timingSource:"authored"`，表示画面节奏，不宣称同步口播。已有字幕可用 `timestamps` 或 `listening`。
- 有旁白时继续从旁白正文派生，不能同时用独立轨覆盖或冒充口播字幕；其他画面文案用图内组件。

```json
[{"text":"拖动参数，观察轨迹如何变化。","startSec":0.5,"endSec":3.5,"timingSource":"authored"}]
```

## 显示与帧边界

公共 `CaptionOverlay` 在镜头画面之后独立绘制，自定义场景也使用这一层，不重复绘制。公共合成在最终画面用 libass 烧录。两条路线共用明确的分行和字号规则：白字深色描边，横屏至多2行、竖屏至多3行，底部保留6%安全距离。1920×1080横屏默认52px；1080×1920竖屏默认54px，其他尺寸按比例缩放。主体底部须为字幕留出空间。ASS会读取普通TTF/OTF字体的度量信息换算字号，避免相同数值在libass中变小；不支持的字体格式保留原生字号，并在回执 `subtitles.fontMetrics` 标记未换算。实际行距仍可能与浏览器不同，不能承诺逐像素一致。

换行规划保留全部文字，Remotion 还以实际加载字体测量边界；字符预算不是实际字形测量。字幕按采样帧落在半开区间内显示，用 ceil 换算边界，避免四舍五入造成提前出现／提前消失。公共合成对超过100fps的字幕临时使用100Hz时间基准烧录，再恢复原视频时钟，避免ASS厘秒精度使字幕提前；音频时间不变。直接调用 `ass_document` 处理超过100fps时，也须传入 `clock_fps=100` 并使用同样的时间基准转换，优先沿用公共合成器。不提供逐词卡拉OK对齐。

公共 composition 可配置 `subtitles:{"enabled":true,"fontFile":"public/fonts/NotoSansSC-Regular.otf","fontFamily":"Noto Sans CJK SC"}`。字体和许可放在合成根；家族名须匹配字体内部名称，随包字体为 `Noto Sans CJK SC`，不要按文件名猜测。

只有用户明确不要字幕才关闭 `subtitles.enabled`，同步更新交付要求并按需记录原因。已有工程替换 skill 不会自动升级已复制的脚本：合并新版字幕模块及调用入口，或用公共合成器重新烧录；保留原场景与素材。

## 验收实际输出

检查实际绘制内容的完整性和阅读顺序，不能用另一份未参与绘制的完整字符串代替。其他图内必读文字可复用 `assertTextContent` / `assert_text_content` 和已有[布局检查](code-video-layout.md)。

在正式尺寸检查最长字幕、横竖屏、首尾与换句帧，以及镜头运动和转场中的位置。检查所有行、对比度、重要画面遮挡；自定义字体或特殊字符需检查实际字形，缺字不能靠字符数量验证发现。程序只证明接入文字、区间、布局与编码行为，仍须试听核对真实读音和同步。合成测试音只验证工程时间线，不能证明真实口播已经验收。
