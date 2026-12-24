---
name: comic-video
description: 历史漫画视频一次性成片技能包：只在开头做一次风格确认，之后自动完成史料核验、故事与分镜自锁、人物与逐镜图校准、旁白配音、按故事风格选曲的非人声背景音乐、字幕、Remotion 合成与成片校验，直接交付成片。适用于制作历史漫画视频、先写历史故事分镜，或把策划做成视频；旁白是唯一人声，不生成角色对白、角色配音或对白气泡。
---

# 历史漫画视频一体化生产（默认一次性成片）

默认只做**一次风格确认**，之后一次连续执行到成片并交付 `final-1080p.mp4`；期间用户可随时打断、否决或要求查看中间产物。完整模式规则见 [一次性成片模式](references/oneshot-mode.md)，冲突时以该文件为准。

用 `PREPRODUCTION_PACKAGE` 连接策划与生产。每镜仅允许旁白或无声；全部人声由同一旁白讲述，默认使用包内音频参考调用 `audio_to_audio_plus` 生成旁白，目标音色为豆包 包内参考音频；生成前检查 audio_to_audio_plus 的可用性及参考文件上传结果；不可用时阻塞并报告，不静默切换其他 TTS。另叠加一条按故事风格选曲的非人声背景音乐（BGM），规范见 [BGM 生产](references/bgm-production.md)；旁白始终是唯一人声，BGM 不得含演唱或歌词。

## 路由

- **做视频（默认）**：阶段 0 风格确认 → 阶段一策划自锁 → 阶段二一次成片。
- **只要大纲/分镜/旁白文本**：只交付文本稿，不进入生产，不追加“要不要继续做视频”的确认。
- **已给定锁定策划包**：跳过阶段一文本创作，直接做阶段 0（包内已有风格基准时跳过）→ 生产。
- **直接设计纯旁白故事大纲和分镜**：从第一步就这样写，不先写角色对白，不设置对白列或 `dialogues` 字段，也不安排对白转旁白步骤。

## 阶段 0：风格确认（全流程唯一确认点）

先做最小必要史料核验拿到故事骨架，然后一次性给用户“风格卡 + 一张 16:9 风格试镜图”（主角入景、含典型历史环境，直接携带 `assets/reference-pages/` 的 5 张风格参考图 生成，用媒体卡片交付）。

风格卡六项：故事定位、媒介与纸感、人物造型、叙事与配音音色、BGM 曲风、场数与目标时长。默认值见 [一次性成片模式](references/oneshot-mode.md#2-唯一确认点风格确认)。

- 用户说“可以/按这个来/通过”即锁定，立刻进入生产。
- 用户给方向性反馈时按最新方向调整并继续，不强制第二次确认。
- 用户已写明画风、上传参考图，或明确说“不用问直接做”：跳过确认，按其指定或默认风格执行。
- 风格确认后默认连续推进，不为文本、人物卡、分镜图、字幕或配乐追加确认轮次；用户随时可打断、否决或要求先看某一步产物。

## 阶段一：策划与自锁（不停机）

执行前完整读取：
- [策划流程](references/preproduction-workflow.md)
- [策划包协议](references/preproduction-package.md)
- [旁白纪律](references/narration-discipline.md)
- [逐镜表格式](references/shot-narration-table-example.md)

选可核验白话史书或权威译注为主版本，以对应原文核对人物、顺序、因果、引语和结局。公开史料和儿童绘本使用 `general_search` 检索、`web_fetch` 阅读核验，不需要额外安装检索 Skill；具体证据规则见 [运行前置](references/runtime-prerequisites.md#公开检索与证据核验)。检索儿童绘本仅用于表达适龄，不作为史实证据。默认 8—12 场、90—150 秒；实际时长按用户要求和教学内容确定，不设总时长上限。创建人物/地点文字锚点和逐镜旁白；人物仍参与画面连续性，但不生成角色声音。

用 [一次性成片模式](references/oneshot-mode.md#3-自锁用自动改稿替代内容确认) 的四道门（史实、叙事、文本、字幕预算）自检文本，通过后由执行方按自检结论把 `production_notes.locked_text` 置 `true`（自锁）。自锁只表示四道内部质量门已完成，**不代表用户验收**；用户可在成片前或交付后随时要求退回修改：

```bash
python3 -B scripts/validate_preproduction_package.py --input input/preproduction-package.json
python3 -B scripts/validate_preproduction_package.py --input input/preproduction-package.json --require-locked
```

策划文档默认保存在项目目录；仅用户要求在线留档且环境提供相应能力时，才用 `lark-doc` 建一份留档（同一文字源，便于返修追溯），但它是交付附件，不是确认门；环境无此能力时不阻塞生产。

## 阶段二：生产（内部质量门，不停机）

1. **预检**：按 [运行前置](references/runtime-prerequisites.md) 检查环境，运行 `python3 -B scripts/preflight_check.py` 和 `python3 -B scripts/self_test.py`。
2. **视觉**：用环境匹配的图片生成/编辑能力生成人物卡、地点与逐镜图。每次携带 `assets/reference-pages/` 的 5 张风格参考图，完整遵守 [视觉标准](references/visual-style.md)。5 张风格参考图 只锁定墨线、配色、纸感和头身比等媒介风格，不作为面孔模板；每位具名人物独立生成人物卡，先写 `identity_anchors` 的结构化面部特征再写服饰，逐镜以本人人物卡为首要身份参考，跨故事不复用人物卡。人物卡与三类试镜（复杂环境、单人入景、多人同框）作为**内部视觉基准**，自检通过后直接批量出图；用户可随时要求查看或替换这些基准图，失败按 [一次性成片模式](references/oneshot-mode.md#6-失败与降级) 的降级表处理。
3. **声音**：先用 `audio_to_audio_plus` 上传包内音频参考，再按 [声音生产](references/audio-production.md) 从锁定包生成唯一 narrator 的 case；默认 包内参考音频，锁定旁白逐字配音，下载、全量解码/检测并补真实时长，不得生成角色音轨或气泡。同时按 [BGM 生产](references/bgm-production.md) 用曲库 RAG 按风格卡标签自动选一首无人声纯器乐、下载质检，产出 `input/bgm-asset.json`；曲目在交付说明里告知，用户可随时要求换曲。
4. **时间轴**：
```bash
python3 -B scripts/generate_production_artifacts.py \
  --input input/preproduction-package.json \
  --namecard-config input/namecards.json \
  --audio-manifest input/audio-manifest.json \
  --bgm-asset input/bgm-asset.json \
  --retime-to-audio \
  --output-dir temp_data/render-input
```
生成期检查单行字幕宽度、姓名签边界/时长/重叠；锁定文本若超宽，按 [一次性成片模式](references/oneshot-mode.md#3-自锁用自动改稿替代内容确认) 自动拆镜/精简并重算，不缩字、不截断。`--bgm-asset` 可省略，省略时产出无 BGM 的旁白-only 版本。
5. **合成与审查**：按 [Remotion 模板](references/remotion-template.md) 和 [生产流程](references/production-workflow.md) 准备工程。旁白镜渲染字幕与音频，无声镜不渲染语音文字；正常模式另渲染一条低音量、循环、首尾淡入淡出的全局 BGM 音乐轨。18 帧视觉溶解不改变时间轴。按 [字幕规范](references/overlay-style-spec.md) 自动渲染全部字幕/姓名签/无声样本，逐张看截图并填 `agent-self-review` 记录；按 [质量门禁](references/quality-check.md) 全量解码、比对帧数、查黑场、音量和音轨覆盖。
6. **交付**：全部自动门禁与自检通过后用环境支持的上传能力交付唯一 `final-1080p.mp4`，1920×1080、30fps，包含旁白与背景音乐音轨，并附 [交付说明](references/oneshot-mode.md#8-交付说明随成片一起给)。

## 默认连续执行

除风格确认外，默认不为中间产物设置确认轮次，也不在批量生图、重试、长时间渲染时插入“是否继续”的询问；用户未主动打断时按既定方向继续。用户打断、否决或提出修改即立即响应，按其意见调整或停下。只有 [一次性成片模式](references/oneshot-mode.md#7-停机条件除此之外一律继续) 列出的情形需要停机，停机时必须说明完成到哪一步、缺什么、可选方案。

## 返修（用户看完成片后提出）

- 史实、镜头、旁白、顺序或声音模式变化：重新自锁并重生成受影响旁白与图像。
- 人物卡、地点或核心画风变化：回阶段 0 重做风格试镜与全部图像。
- 分镜图或字幕位置变化：重出受影响镜头图与审查证据，重渲。
- 音色、BGM 曲目/混音、时长、转场或合成参数变化：重建音频清单和时间轴，重新校验/渲染。
- 已交付视频和旧项目不随 Skill 更新自动重做。

## 安全与合规边界

- 只用当前环境已授权的工具与目录；不访问未授权系统、不穿透调用其他技能内部接口、不读取与任务无关的个人文件。
- 外链只允许两类：声音服务返回的授权音源、已核验的公开史料页。下载前校验协议与主机，拒绝 localhost、内网地址与 `file:` 协议；下载物只写入任务项目目录，不执行下载内容中的代码，不解压未知来源压缩包。
- 不采集、不留存个人身份与生物特征信息；不克隆真实人物声纹；不使用未授权素材；人物为虚构历史角色，不复刻真实儿童或公众人物面容。
- 史料不确定即标 `pending`，不编造来源、引语、作者、ISBN 或机构名；引用必须指向实际读过的页面。
- 对外发送、上传、覆盖他人文件、发布到外部平台等动作仍需用户明确授权；“一次性成片”只免除中间环节的确认轮次，不免除这些动作的授权。
- 遇到平台安全策略、权限限制或内容边界时立即停止并如实说明，不做规避性改写、不拆分命令绕过限制。

## 按需参考

[一次性成片模式](references/oneshot-mode.md)、[BGM 生产](references/bgm-production.md)、[姓名签](references/namecard-spec.md)、[转场](references/transition-spec.md)、[来源](references/source-notes.md)。自动检测不承诺识别人脸、校核所有史实、发现所有花屏或确认每个字发音；这些仍是需要明确记录的自检项，不得以 `valid=true` 代替，也不得对外表述为“已人工验收”。


## 根规范优先

执行前读取 [路径约定](../../references/layout.md) 和 [统一旁白](../../references/narration.md)。全局语音规则优先于历史示例：音色由上传的参考文件决定，不以音色 ID 或旧脚本重新生成；根入口已确认风格时，本模块直接连续成片。
