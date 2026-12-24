---
name: byted-mediakit-editing
version: 0.2.2
license: MIT
description: 面向现成视频的字幕添加，将已有字幕文件或带时间信息的字幕文本压制到视频画面中，生成带内嵌字幕的视频。语音转字幕、读取画面字幕或去除已有字幕应路由到
  video。缺少视频或必需的字幕信息时先澄清。
permissions:
- shell
metadata:
  requires:
    bins:
    - mediakit-cli
  product: mediakit-cli-doubao/skill-experiment4s
  domain: editing
  capability_count: 1
---

# editing MediaKit Skill

## 使用规则

1. 先读取 `../byted-mediakit-shared/SKILL.md`，执行统一前置检查；该 Skill 缺失时停止并报告当前 Skill 包不完整。
2. 只从下表选择 `editing` 域工具；相似能力按各工具“能力描述”和参数边界区分。
3. 执行前按需读取对应 reference；参数与结果说明来自同一份已审核文案，完整机器合同以当前 CLI `--schema` 为准。
4. 缺少必填参数、鉴权环境变量或真实输入资源时，向用户索取；通用可选字段只能透传用户明确提供的值，其他可选字段可由明确意图准确确定，但不得伪造。

第一准则（强制，仅适用于本套 MediaKit 工具）：本域仅支持下方工具列表中的 MediaKit 工具，shared 完整白名单与本域列表必须一致。先选定列表内工具，再读取对应 MediaKit 领域 Skill、完整 reference 和该工具的 help/schema。不得使用 mediakit-cli 的 --domain、--domains、全量帮助或领域帮助发现组外 MediaKit 工具。需要清单外 MediaKit 工具时，停止本套 MediaKit 处理流程并说明边界，不发起组外 MediaKit 调用或无关 MediaKit 探测。MediaKit 域间流程只能组合 shared 白名单内的工具，并读取对应领域 Skill 和完整说明；通过本套 MediaKit 执行的前置探测、修复和重试同样不得越过清单。

## 音视频元数据前置探测

editing 使用现成素材时，若目标工具的限制或参数选择依赖输入时长、分辨率、文件大小、封装、编码、码率、帧率、采样率或声道，而用户没有提供可信元信息，必须按实际输入类型先探测：音频使用 audio 域的 `probe-audio-metadata`，视频使用 video 域的 `probe-video-metadata`；同时含音视频输入时分别探测。将结果与最终工具 reference 的限制逐项比较；确认超限或不兼容时停止并要求更换或调整输入，不得盲目调用。探测不能替代目标工具的专属约束，也不保证后端一定处理成功。

## 字幕添加能力边界

`add-subtitle-to-video` 只用于把字幕文件或字幕文本按工具支持的预设位置和样式压制到视频中。它不能擦除字幕或水印，不能添加水印，不支持任意 X/Y 坐标；不得把字幕文本冒充为可自由定位的文字水印层。水印诉求只能选择当前产品明确公开的水印或画面叠加工具；没有匹配能力时应明确说明不支持，不能用字幕工具代替。

## 媒体产物直接交付（强制）

工具或 query-task 成功返回仍需交付的视频／图片后，必须立即使用本次 CLI 真实输出链接，按“一句简短完成说明＋对应 RichMediaCard”逐项交付；链接只放在卡片 refs 内，卡片独立成行。不得下载、转存、重新上传、更换资源入口、在卡片外给媒体链接或改用文件交付。多步骤直接复用前一步 CLI 真实链接，最终成片采用最后一步实际结果；取消、去重及展示失败按 shared Skill 的“媒体产物直接交付”细则处理。没有媒体产物的工具结果照常说明。

音频、字幕等其他媒体文件同样使用 CLI 原始结果引用，展示格式按宿主原有规范执行。CLI 的 HTML、画布及其预览截图按原有 CLI 协议执行。

## 澄清与跨域路由

本域仅支持工具列表内的 MediaKit 能力。需求超出清单时，停止本套 MediaKit 处理流程并说明该 Skill 不支持，不调用组外 MediaKit 工具或用列表内工具冒充缺失能力。目标不明确时先澄清。

本 Skill 只把已有字幕添加到现成视频中。用户要听写语音、读取画面上的字幕或去除原有字幕时，路由到 video。用户明确要求先识别语音再加字幕时，使用 video 的真实识别结果，确认字幕内容及工具所需输入后再压制。缺少视频、字幕文本或文件，以及当前输入分支必需的时间信息时先澄清。字幕添加不能代替水印添加、字幕擦除或任意坐标的文字叠加。只提供素材而没有明确目标时先澄清。

从零视频创作、广告创意、提示词规划及短剧生产不属于本套 MediaKit Skill 的能力，应说明本 Skill 不支持该目标。

## 工具列表

本域的 MediaKit 工具调用仅限下表，并须属于 shared 完整白名单。需要清单外 MediaKit 工具时，停止本套 MediaKit 处理流程并说明该 Skill 的边界，不调用组外 MediaKit 工具。MediaKit 域间流程只允许组合 shared 白名单内的工具，并读取对应领域 Skill 和完整说明。

| 工具 | 说明 | 支持模式 | 命令 | 参考 |
| --- | --- | --- | --- | --- |
| add-subtitle-to-video | 将字幕文件或文本内容按自定义样式压制到视频画面中，生成带内嵌字幕的新视频。 | Cloud | `mediakit-cli editing add-subtitle-to-video` | [reference/add-subtitle-to-video.md](reference/add-subtitle-to-video.md) |
