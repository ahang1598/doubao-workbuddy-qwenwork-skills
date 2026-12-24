---
name: video-localization
description: 将视频译制为指定语言并重配对白、重建字幕与标题，用于视频翻译、本地化和换语言配音。支持简单底部字幕快车道与复杂画面工程闭环双通道，按需交付 TXT、SRT/ASS 或 MP4。
metadata:
  display_name: 视频翻译
  display_description: 将视频译制为指定语言并重配对白、重建字幕与标题，用于视频翻译、本地化和换语言配音。支持简单底部字幕快车道与复杂画面工程闭环双通道，按需交付 TXT、SRT/ASS 或 MP4。
  privacyPolicyUrl: https://docs.volcengine.com/docs/legal-agreements/volcano-engines-privacy-policy?lang=zh
---

# 视频目标语言字幕与配音

## 概述

结合 MediaKit CLI 原子能力、宿主内置 SeedAudio 与确定性控制脚本，完成视频原声识别、画面文字/水印擦除、翻译校验、目标语配音混音、字幕对齐与 FFmpeg 合成交付。采用**快慢双通道**架构：简单底部硬字幕走简平快通道，复杂画面与长片自动切换工程闭环。

## 使用场景

将已有视频译制为目标语言（重配对白/口播、擦除原文画面字幕与水印并重建目标语言字幕/标题，交付 MP4），或仅需输出目标语言译文 TXT、字幕 SRT/ASS。

## 确定交付范围

- **输出格式用户优先**：明确指定交付格式、语言、载体或范围时，优先遵循指定要求；未另行限定时，默认交付包含目标语言配音和字幕的 MP4。原片和目标语言齐全、未另行限定交付范围时，直接开始素材准备。
- 仅要求译文（或输入 `translation_only: true`）时，仅交付 UTF-8 译文 TXT；明确仅要求字幕时，交付标注语言的 SRT/ASS，跳过配音、擦除与合片。
- 续跑沿用已确定的目标语言、交付范围、音色参考与已完成状态，不重复确认；原片或目标语言缺失时仅询问缺项。

## 擦除双通道路由（按可观察特征自动分流）

完成原片探测、ASR 与 OCR 后，按以下客观条件选择擦除通道（**全部满足走快车道；命中任一复杂条件自动进入工程闭环**）：

| 通道 | 适用条件 | 参考与执行方式 |
| :--- | :--- | :--- |
| **简平快通道（快车道）** | 1. 片长 ≤ 150 秒<br>2. 仅底部或单一固定位置的普通硬字幕，不贴近需保留的 UI、姓名条、资料卡<br>3. 无图形水印/Logo、无移动文字水印、无字幕附属表情/emoji<br>4. 首擦抽检无明显残字、误擦或背景损伤 | 仅阅读 [快车道处理与交付](references/media.md)，直接调 `mediakit-cli video erase-video-subtitle`（或单次 `erase-video-subtitle-pro`）完成擦除，并抽取首/中/尾及换屏帧直接查看核对；**若抽检发现残字、误擦或背景损伤，立即升级至工程闭环通道** |
| **工程闭环通道（复杂兜底）** | 命中以下**任一项**：<br>1. 片长 > 150 秒（需分片并行）<br>2. 字幕靠近保留文字/UI，需精细框与时段隔离<br>3. 存在动态/逐字跳动字幕、移动文字水印或字幕附属表情<br>4. 存在独立图形 Logo 或图文混合水印<br>5. 快车道首擦抽检不通过 | 按需加载 [Router 擦留流程](references/router-erasure.md)、[擦除规则](references/erasure.md)、[图标擦除](references/icon-erasure.md) 与 [局部补修](references/local-repair.md)，运行 `prepare_erasure.py` → 后台分片/并行队列 → Router 裁图验收 → 像素级背景测算补擦 → `delivery-video.json` 强绑定交接 |

## 处理范围与执行约定

- **处理范围**：翻译口播/对白并重配；替换承载口播的画面字幕、后期标题与讲解短注释；擦除叠加水印、署名与账号标识；保留场景文字、功能 UI、角色姓名标签、封面/海报/资料卡及原音乐（含演唱）与音效，除非明确要求本地化。
- **工作目录与鉴权**：每次任务在可写工作区创建独立 `WORK_DIR`，所有状态与中间产物均写入 `WORK_DIR`；`SKILL_DIR` 为当前 `SKILL.md` 所在目录绝对路径。鉴权优先读取环境变量（如 `MEDIAKIT_API_KEY`），未设置时回退读取 `$SKILL_DIR/.env`；禁止打印凭据或 `.env` 原文。仅处理提供或已授权的媒体素材，不在最终回复暴露内部日志。
- **调用约定**：本地素材以绝对路径直传 MediaKit CLI，仅在工具明确要求 URL 时使用宿主内置上传能力。调用 `mediakit-cli` 时不执行 `--help` / `--help-full`，工程闭环通道统一走[短回执入口](references/commands.md#短回执)与[失败恢复规则](references/commands.md#所有-api-的失败恢复)。
- **文件完整性检查（全链路硬门禁）**：
  - **输入与下载文件**：开始处理前核验原片及参考音存在、字节数非空，`ffprobe` 探测封装、视频流尺寸/时长与有效音轨（完整译制必需）正常；损坏、截断、空文件或无有效音轨时立即中止并报告原因。
  - **中间产物交接**：擦除画面、分离背景轨、SeedAudio 干声、混音母带及中间 JSON/字幕在进入下一步前须确认存在、非空且无截断；音视频中间文件须通过 `ffprobe` 与 `ffmpeg -v error -xerror -f null -` 全量解码校验，JSON/字幕须为合法 UTF-8 且可解析。
  - **交付终检**：MP4 成片交付/上传前须确认非空、音视频双流齐全、分辨率与总时长无异常截断，且通过全量解码无报错；TXT/SRT/ASS 交付前须确认非空、合法 UTF-8 且无截断乱码。未通过完整性校验严禁交付，须先重新封装/导出或按失败兜底说明阻塞。

## 工具与脚本分工

运行本地脚本前确认 Node.js ≥20 可用。

| 阶段 | 核心脚本 / 工具 | 适用通道与参考入口 |
| :--- | :--- | :--- |
| 素材探测与识别 | 快车道：直接调 `mediakit-cli` / `ffprobe`<br>工程闭环：`scripts/prepare_input.py`、`scripts/run_mediakit.py` | 快车道见 [media.md](references/media.md)；长片自动分片与并发续查见 [commands.md](references/commands.md#准备素材与记录地址) |
| 画面文字/水印擦除 | 快车道：`mediakit-cli video erase-video-subtitle(-pro)`<br>工程闭环：`scripts/prepare_erasure.py`、`scripts/erase_workflow.py`、`scripts/icon_workflow.py`、`scripts/parallel_erasure.py`、`scripts/wait_erasure.py`、`scripts/review_erasure.py` | 快车道见 [media.md](references/media.md#擦除与重建)；工程闭环见 [router-erasure.md](references/router-erasure.md) 与 [icon-erasure.md](references/icon-erasure.md) |
| 翻译与内容校验 | 简单短片可直出冻结译稿；复杂/长片用 `scripts/translate.py`（`prepare` / `commit-review` / `commit`） | 见 [translation.md](references/translation.md) 与 [translation-api.md](references/translation-api.md) |
| 防偏移配音与混音 | `scripts/prepare_seed_audio.py`、`scripts/commit_seed_audio.py`、宿主 `audio_to_audio_plus` | 按说话人和 30 秒上限裁剪原声参考，仅超窗时加速，默认上限 1.25 倍；见 [seed-audio.md](references/seed-audio.md) 与 [separated-audio.md](references/separated-audio.md) |
| 字幕对齐、渲染与导出 | `scripts/finish_dubbing_subtitles.py`、`scripts/render_subtitles.py`、`scripts/export_localization.py` | 分段 ASR 估算对齐、`sync_metrics` 与导出同步门禁；见 [dubbing.md](references/dubbing.md)、[subtitle-layout.md](references/subtitle-layout.md) 与 [subtitles-delivery.md](references/subtitles-delivery.md) |

## 核心流程

### 1. 准备输入素材

- **快车道**（短片 ≤ 150s）：按 [media.md](references/media.md#cli-输入和任务回执) 探测原片并获取 ASR、OCR 与背景轨。
- **工程闭环**（长片或复杂素材）：加载鉴权后运行 [`prepare_input.py`](references/commands.md#准备素材与记录地址)（仅译文用 `--mode translation`，仅字幕用 `--mode subtitles`），自动完成长片分片、并发提交与原片时间还原。无有效音轨时停止。

### 2. 确认需替换的人声与擦除通道

1. 结合完整 ASR、OCR 与原片核对原声文本、发声起止和说话人（详细规范见[人声识别](references/voice-identification.md)）。
2. 按「擦除双通道路由」分流：
   - **快车道**：按 [media.md](references/media.md#擦除与重建) 直接擦除底部硬字幕并抽帧核对；抽检发现残字、误擦或背景损伤时转入工程闭环。
   - **工程闭环**：按 [Router 擦留流程](references/router-erasure.md)完成首查与全量 OCR 判断 → `prepare_erasure.py validate` 校验 → `nohup` 启动后台擦除（纯文字走[文字擦除](references/commands.md#生成正式计划并提交)，图文共存走 [并行擦除](references/commands.md#text-与图形-logo-并行擦除)，纯图形走[图形擦除](references/icon-erasure.md#2-统一执行入口)），擦除后台运行期间并行推进翻译与配音，最终按[擦除结果交接](references/erasure.md#擦除结果交接)取用验收画面。

### 3. 翻译与内容校验

1. 按[原文核对和术语规则](references/translation.md#执行顺序)建立术语表并核对原文、数字、否定与语气。
2. 复杂或长片走[本地翻译控制协议](references/translation-api.md)三段式脚本（`translate.py prepare` → `commit-review` → `commit`）落盘不可篡改的 `translation-record.json`。
3. 仅译文任务在此按[仅译文交付](references/translation-api.md#仅译文交付)导出 TXT 并结束；仅字幕任务直接按核实原声时间导出 SRT/ASS 并结束。

### 4. 生成防偏移目标语配音与混音

按 [SeedAudio 独立配音](references/seed-audio.md) 与 [分轨与独立混音](references/separated-audio.md)（明确指定 Bandit 时按 [Bandit 四轨本地分轨](references/bandit-four-stem.md)）执行：

1. 按[配音规划](references/seed-audio.md#1-生成配音规划与字幕草稿)准备完整分离人声文件，传给 `prepare_seed_audio.py --vocals`。连续同一人多句合并，换人或停顿 ≥0.65 秒时拆分，最长 30 秒。每个单元截取自己的原声，短于 2 秒只用同一人独白补足。仅用户指定音色时用 `--audio-ref` 覆盖。
2. 按 `seed-audio-plan.json` 逐单元调用宿主 `audio_to_audio_plus`，将本地参考音通过宿主上传换成 URL。只传 `prompt` 和 `audio_reference_url_list`。每次只生成一个角色。
3. 运行 `commit_seed_audio.py` 完成干声解码校验、首尾静音裁剪、时间窗温和调速对齐（超窗单元处理见 [seed-audio.md](references/seed-audio.md#3-验收干声对齐与混音)）及背景轨混音，生成 `dubbing-result/dubbed-audio.wav`、`dubbing-result/final-mix.wav` 与 `project.json`。

### 5. 字幕对齐、同步门禁与交付

1. 准备 `subtitle-styles.json`（工程闭环见 [Router 原片观察](references/subtitle-layout.md#router-返回渲染参数)，快车道见 [media.md](references/media.md#本地字幕和导出)）。
2. 运行 [`finish_dubbing_subtitles.py`](references/dubbing.md#字幕与合成) 对齐目标语干声发声时间并输出同步指标，由 [`render_subtitles.py`](references/subtitle-layout.md#生成-ass) 生成 ASS 并抽帧预览。
3. 导出成片与完整性终检：工程闭环使用 [`export_localization.py`](references/subtitles-delivery.md#导出与验证) 完成同步门禁核查（详见 [dubbing.md](references/dubbing.md#字幕与合成)），绑定擦除画面、烧录字幕并合入 `final-mix.wav` 导出 `localized.mp4`；快车道核对配音与字幕同步后按 [media.md](references/media.md#本地字幕和导出) 导出。最终交付或上传前，必须完成流、分辨率、时长核对及 `ffmpeg -v error -xerror -f null -` 全量解码完整性校验（TXT/SRT/ASS 校验非空与 UTF-8 完整可解析）。

## 参考文件索引

- **快车道参考（简单底部字幕优先只读此文件）**：[media.md](references/media.md)
- **工程闭环 CLI、鉴权与失败恢复**：[commands.md](references/commands.md)
- **工程闭环人声与画面擦除**：[voice-identification.md](references/voice-identification.md)、[router-erasure.md](references/router-erasure.md)、[erasure.md](references/erasure.md)、[icon-erasure.md](references/icon-erasure.md)、[local-repair.md](references/local-repair.md)
- **工程闭环 Router 与擦除决策提示词**：[router-overview-prompt.txt](references/router-overview-prompt.txt)、[router-ocr-recheck-prompt.txt](references/router-ocr-recheck-prompt.txt)、[router-caption-attachments-prompt.txt](references/router-caption-attachments-prompt.txt)、[agent-erasure-prompt.txt](references/agent-erasure-prompt.txt)
- **翻译与防偏移配音混音**：[translation.md](references/translation.md)、[translation-api.md](references/translation-api.md)、[seed-audio.md](references/seed-audio.md)、[separated-audio.md](references/separated-audio.md)、[bandit-four-stem.md](references/bandit-four-stem.md)、[dubbing.md](references/dubbing.md)
- **字幕排版与成片交付**：[subtitle-layout.md](references/subtitle-layout.md)、[subtitles-delivery.md](references/subtitles-delivery.md)
