---
name: byted-mediakit-audio
version: 0.2.2
license: MIT
description: 面向音频文件或视频中的音轨，提供人声片段起止时间定位、音频元信息查询、人声与背景声分离，以及音频转码和编码配置调整。根据用户要定位说话时间、分离音轨、查询媒资属性还是转换音频格式选择工具；语音转文字或字幕应路由到
  video。目标不明确时先澄清。
permissions:
- shell
metadata:
  requires:
    bins:
    - mediakit-cli
  product: mediakit-cli-doubao/skill-experiment4s
  domain: audio
  capability_count: 4
---

# audio MediaKit Skill

## 使用规则

1. 先读取 `../byted-mediakit-shared/SKILL.md`，执行统一前置检查；该 Skill 缺失时停止并报告当前 Skill 包不完整。
2. 只从下表选择 `audio` 域工具；相似能力按各工具“能力描述”和参数边界区分。
3. 执行前按需读取对应 reference；参数与结果说明来自同一份已审核文案，完整机器合同以当前 CLI `--schema` 为准。
4. 缺少必填参数、鉴权环境变量或真实输入资源时，向用户索取；通用可选字段只能透传用户明确提供的值，其他可选字段可由明确意图准确确定，但不得伪造。

第一准则（强制，仅适用于本套 MediaKit 工具）：本域仅支持下方工具列表中的 MediaKit 工具，shared 完整白名单与本域列表必须一致。先选定列表内工具，再读取对应 MediaKit 领域 Skill、完整 reference 和该工具的 help/schema。不得使用 mediakit-cli 的 --domain、--domains、全量帮助或领域帮助发现组外 MediaKit 工具。需要清单外 MediaKit 工具时，停止本套 MediaKit 处理流程并说明边界，不发起组外 MediaKit 调用或无关 MediaKit 探测。MediaKit 域间流程只能组合 shared 白名单内的工具，并读取对应领域 Skill 和完整说明；通过本套 MediaKit 执行的前置探测、修复和重试同样不得越过清单。

## 音视频元数据前置探测

当目标工具的限制或参数选择依赖音频时长、文件大小、封装、编码、码率、采样率或声道，而用户没有提供可信元信息时，先使用 `probe-audio-metadata`。如果输入实际是视频且需要判断视频流或画面属性，同时使用 video 域的 `probe-video-metadata`。将探测结果与目标工具 reference 的限制逐项比较；确认超限或不兼容时停止并要求更换或调整输入，不得盲目调用。探测结果不能替代目标工具的专属约束，也不保证后端一定处理成功。

## 媒体产物直接交付（强制）

工具或 query-task 成功返回仍需交付的视频／图片后，必须立即使用本次 CLI 真实输出链接，按“一句简短完成说明＋对应 RichMediaCard”逐项交付；链接只放在卡片 refs 内，卡片独立成行。不得下载、转存、重新上传、更换资源入口、在卡片外给媒体链接或改用文件交付。多步骤直接复用前一步 CLI 真实链接，最终成片采用最后一步实际结果；取消、去重及展示失败按 shared Skill 的“媒体产物直接交付”细则处理。没有媒体产物的工具结果照常说明。

音频、字幕等其他媒体文件同样使用 CLI 原始结果引用，展示格式按宿主原有规范执行。CLI 的 HTML、画布及其预览截图按原有 CLI 协议执行。

## 澄清与跨域路由

本域仅支持工具列表内的 MediaKit 能力。需求超出清单时，停止本套 MediaKit 处理流程并说明该 Skill 不支持，不调用组外 MediaKit 工具或用列表内工具冒充缺失能力。目标不明确时先澄清。

只提供音频而未说明目标时先澄清。定位有效人声片段及起止时间使用 detect-voice-activity，它不输出听写文本，也不会裁剪音频；分离人声和背景声使用 separate-voice，分轨场景按reference选择；转换音频封装、编码或已明确的音频配置使用 transcode-audio；媒资属性查询使用 probe-audio-metadata。语音转文字或字幕路由到 video；为视频添加已有字幕路由到 editing。当前工具不提供的裁剪、拼接、混音或合流目标不能通过分离、转码或活动检测代替。

## 工具列表

本域的 MediaKit 工具调用仅限下表，并须属于 shared 完整白名单。需要清单外 MediaKit 工具时，停止本套 MediaKit 处理流程并说明该 Skill 的边界，不调用组外 MediaKit 工具。MediaKit 域间流程只允许组合 shared 白名单内的工具，并读取对应领域 Skill 和完整说明。

| 工具 | 说明 | 支持模式 | 命令 | 参考 |
| --- | --- | --- | --- | --- |
| detect-voice-activity | 识别音频或视频中的有效人声片段，定位每段人声的起止时间并返回时间戳列表，可用于为后续语音识别、分析、剪辑或训练筛选更干净的音频输入。 | Cloud | `mediakit-cli audio detect-voice-activity` | [reference/detect-voice-activity.md](reference/detect-voice-activity.md) |
| probe-audio-metadata | 探测输入音频 URL，输出标准化媒资元信息，用于获取音频元信息。 | Cloud | `mediakit-cli audio probe-audio-metadata` | [reference/probe-audio-metadata.md](reference/probe-audio-metadata.md) |
| separate-voice | 从音频或视频中分离人声与其他声音：通用或音乐场景输出人声和背景音两轨，短剧或口播场景可进一步输出人声、音乐和音效三轨，便于剪辑、二次创作、人声优化、语音识别或声音复刻。 | Cloud | `mediakit-cli audio separate-voice` | [reference/separate-voice.md](reference/separate-voice.md) |
| transcode-audio | 将音频转换为另一种封装与编码配置，并可调整采样率、码率、声道和响度，以及保留、新增或覆盖元信息，用于适配播放终端、网络传输和媒资库响度标准化。 | Cloud | `mediakit-cli audio transcode-audio` | [reference/transcode-audio.md](reference/transcode-audio.md) |
