# 独立后端与混合成片

非 Remotion 路线制作最终成片，或多个路线组合时读取。SVG/Canvas、p5、Three、Manim和原生Canvas的原生渲染件属于中间画面，`deliveryReady:false`，即使文件名是 `render.mp4` 也需经过最终合成检查。独立 Remotion 工程可以继续使用带交付检查的原生出口，不额外绕一遍合成。路由由执行者按视觉任务选择，合成器只处理实际生成的媒体，不自动创作、启动后端或安装依赖。

## 一份时间与声音计划

使用任务根目录的 composition.json 记录最终尺寸、FPS、按顺序排列的 segments 和全片 audio。各后端项目放在任务根目录下，例如 scenes/math、scenes/diagram。每段的 frames 相加得到总帧数；有效帧从 0 到总帧数减一，段内时间从 0 开始。先按[声音选择](code-video-sound-design.md)区分讲解与音乐驱动：讲解固定使用包内豆包音色并按真实旁白测时，展示按选中音乐的段落、节拍和动作停留安排段长，不把模板48帧直接当用户视频。

各后端按同一 FPS 和相应帧预算生成。已有素材帧率不同而确需纳入时，先显式重采样并核对时长与音画，不通过改变播放速度偷换帧率。需要同步的动作以实际旁白或音乐事件为准，将其换算成该段局部帧。普通 PNG 序列和视频图层没有音轨所有权：合成器舍弃来源视频音轨，统一使用 audio 列表；需要保留同步音效时先取得独立音频并显式安排。

后端可输出 PNG 序列或视频；透明叠层优先使用实际带 alpha 的 PNG。H.264 MP4 不能承载透明底。先检查透明边缘、字体、色彩和遮挡；不要仅在字段写“透明”就认为产物透明。

## 执行入口

从[组合示例](../assets/composition-example.json)复制到任务根，按实际媒体修改，同时保留任务根的 `delivery-requirements.json`，格式见[独立交付要求](code-video-audio-delivery.md#独立的交付要求)。组合示例是内部静音结构示例，里面的序列路径需要先渲染；讲解片设置audioMode为narration并接入当前旁白；非讲解片设置sound，由模型选择真实配乐并加入role为music的音轨。明确静音时才用silent并记录用户原因，不能用示例的silent绕过讲解要求。

```sh
python3 /path/to/code-video/scripts/compose_media.py check composition.json
python3 /path/to/code-video/scripts/compose_media.py render composition.json --output out/composed.mp4
```

上例skill路径替换为实际绝对路径，配乐片可直接检查与合成，不运行旁白登记。需要旁白时才执行 `compose_media.py register-audio composition.json --id voice`。register-audio只测量和登记指定旁白，不要求画面或其他音频已经生成；返回的实测时长用于安排画面。完成素材后运行 check 或 render，最终旁白必须完整落在全片内，字幕由相同正文与实测区间生成。正常出口会拒绝缺声音、缺字幕的讲解计划；内部纯画面检查显式使用 `--visual-only`，结果始终不可交付。修改旁白时重新生成音频并登记，修改画面不重做声音。

仅在已选择参考旁白且需要复用配音请求构造器时，先运行 `export_voice_plan.py composition.json --output-directory work/voice-view-r1` 导出派生视图，再把该目录作为 build_voice_request.py 的 --project。视图不是另一份创作源；正文变化后从 composition 重新导出到新工作目录。见[请求构造器](code-video-voice-requests.md)。

## composition.json 字段

仅配乐或明确无声时，可用全片秒数的 `subtitles.events` 添加独立字幕，并在交付要求设置 `captions:true`。含旁白时默认烧录完整字幕，音轨可带 `captions`（text/startSec/endSec/timingSource）。长音轨须按实际声音分句；合成根保留本地字体及许可。可选 `subtitles` 配置与关闭条件见[字幕契约](code-video-captions.md)，不是由各后端自行估时或重复叠加字幕。

| 字段 | 契约 |
| --- | --- |
| schemaVersion | 当前为 1 |
| video | width / height 为偶数；fps 为整数 |
| audioMode | narration：至少一条旁白；sound：仅音乐/音效；silent：没有任何音轨 |
| segments | 按数组顺序播放，段包含唯一 id、正整数 frames、layers |
| layers | 从底向上叠加；每层 type 为 sequence、video 或 image；width、height 必填，x、y 默认 0，opacity 默认 1 |
| sequence | pattern 为相对路径，如 scenes/math/out/frames/frame-%06d.png；startNumber 默认 0；sourceStartFrame 默认 0 |
| video | file 为相对路径，sourceStartFrame 为截取起点；输入必须同 FPS 且帧数足够，不隐式变速 |
| image | file 指向 PNG/JPEG；在该段持续显示，不指定 sourceStartFrame |
| audio | 每项有唯一 id、role、file；role 是 narration、music 或 sfx；startFrame 相对全片，volume 默认 1 |
| 旁白 | 必须包含完整 text；不允许 loop，完整时长必须在全片范围内 |
| 音乐/音效 | fadeInSec、fadeOutSec 默认 0；仅 music 可 loop；播放在全片结尾收束 |

全部素材路径相对 composition.json 所在目录，不能越界或使用 URL。将引用素材放进任务根，不把其他工程的绝对路径直接写进计划。序列名支持一个 %d 或 %0Nd 占位，必须包含所需每一帧且尺寸一致。局部浏览器预览保留原始帧号，要用其实际 startNumber；它不是从 0 开始的完整片段。

音乐驱动片设置audioMode为sound，可添加以下音乐轨（文件必须实际取得，参数按需要调整）：

```json
{"id":"music","role":"music","file":"audio/music.wav","startFrame":0,"volume":0.65,"loop":false,"fadeInSec":0.25,"fadeOutSec":0.8}
```

无需加载voice-profiles或办理旁白登记。存在讲解旁白时使用narration模式，并添加以下旁白轨（按实际id、路径、文案和时间填写）：

```json
{"id":"voice","role":"narration","file":"audio/intro.wav","text":"本次完整旁白。","startFrame":0,"volume":1}
```

composition-audio-registry.json 保存文本/音频 SHA-256 与实测时长。登记只表明这份媒体绑定当前文字，不是自动转写或试听。图层 width/height 会缩放素材，编排时保留原图比例；需要裁切/遮罩/运动时由源后端生成，不用拉伸扭曲准确素材。

## 组合与输出边界

支持同一段多个图层、不同段串联、独立旁白、音乐循环、音效和首尾淡化。基础合成使用完整 FFmpeg 的 overlay、trim、concat 等滤镜与 FFV1/libx264/AAC 编码器；裁剪版 FFmpeg 可能不具备这些能力，预检会明确报错。通过 FFMPEG_PATH / FFPROBE_PATH 指定单个可执行文件。

段落先产生临时无声 FFV1 中间结果，再合成为 H.264/AAC。源音频统一到 48 kHz 双声道；延迟各轨后统一混音、补齐全片静音并按实际时长收束，不用视频帧数终止选项提前截断音频。最终音轨自动两遍响度处理并测量编码后响度与真峰值。自动ducking和语义卡点仍需对应实现；复杂跨镜对象、连续性和动态遮罩由参与后端承担。只有参与后端和公共合成工具需要安装。

`render --dry-run` 输出命令计划而不调用 FFmpeg。它仍检查真实输入：PNG/规范 PCM WAV 可本地读取；视频/JPEG/压缩音频需要 ffprobe。正常默认输出为 `out/composed.mp4`，内部 `--visual-only` 默认输出为独立的 `out/visual-only.mp4`，不能指定覆盖默认成片。已有输出只有显式 --overwrite 才可覆盖，并在新成片技术检查通过后替换。结果旁的 .render-result.json 记录实际帧数、尺寸、FPS、音轨和 `deliveryChecks`；只有按独立要求通过技术检查的完整非preview成片才能 `deliveryReady:true`，不代表已经试听或字幕同步正确。

首次使用新路线或新组合时检查首尾、段边界、透明叠层、字幕位置与音画同步，并观看关键动态、试听对应声音。后续只复查受影响片段。工程交付包含参与后端的源项目、选定锁文件、实际素材、组合计划与登记，不包含依赖缓存。

## 清晰度门槛

合成计划的可选 `renderProfile` 为 `{"mode":"final"}`（缺省）、`{"mode":"preview"}` 或带非空 `reason` 的 `custom`。正式final短边至少1080，常规图层实际源像素不得小于目标尺寸；低清放大会被拒绝。明确像素画图层可用 `"resampling":"pixel-art"` 最近邻放大。preview与dry-run回执不可交付；详见[清晰度约定](code-video-output-quality.md)。
