# MediaKit CLI 示例

## 目录

- [加载 MediaKit 鉴权](#加载-mediakit-鉴权)
- [短回执](#短回执)
- [所有 API 的失败恢复](#所有-api-的失败恢复)
- [准备素材与记录地址](#准备素材与记录地址)
- [分轨](#分轨)
- [任务查询](#任务查询)
- [擦除结果下载与对照](#擦除结果下载与对照)
- [ASR](#asr)
- [OCR](#ocr)
- [Router 图片复核](#router-图片复核)
- [擦字](#擦字)
- [图形水印拼图擦除](#图形水印拼图擦除)
- [FFmpeg 复杂滤镜图](#ffmpeg-复杂滤镜图)
- [切片补修与回填](#切片补修与回填)
- [参考音裁剪](#参考音裁剪)

`WORK_DIR` 和 `SKILL_DIR` 见主 skill 的[执行约定](../SKILL.md#处理范围与执行约定)。

## 加载 MediaKit 鉴权

在运行 MediaKit CLI 的 shell 中执行以下加载逻辑。新建 shell 时重新加载。

```bash
set +x
if [ -z "${MEDIAKIT_API_KEY:-}" ] && [ -f "$SKILL_DIR/.env" ]; then
  set -a
  . "$SKILL_DIR/.env"
  set +a
fi
```

用当前步骤的实际请求验证鉴权。缺少 `MEDIAKIT_API_KEY` 时仍按该步骤执行。

鉴权报错时，检查调用环境是否已正确加载或继承凭据，向沙箱发起调用时通过安全环境变量入口传入凭据。修正加载或传递后重试失败步骤；实际调用仍返回鉴权错误时，区分凭据缺失与凭据无效，按[失败恢复规则](#所有-api-的失败恢复)处理。不打印 `.env`、密钥、请求头或完整环境变量，不要求用户在聊天中发送密钥。

## 短回执

调用前[加载鉴权](#加载-mediakit-鉴权)。用 [run_mediakit.py](../scripts/run_mediakit.py) 执行下文的直接 CLI 调用。每次调用的原始 argv、响应、日志和耗时保存在结果文件旁的 `*-calls/call-*` 目录；可解析的响应原子更新状态文件，查询超时或无效输出保留上一份状态。完整响应和同名 `.stderr.log` 落盘，回执返回状态、结果路径和已有的任务 ID。失败时按 `code` 和 `next_action` 定位，按需查看响应或日志。仅在示例未涵盖或参数不兼容时查询相关选项。

## 所有 API 的失败恢复

适用于识别、切片、提音、Router、擦除、翻译、配音、上传和下载。一次工具 `error` 不等于整个视频任务失败：先核对该接口的回执、已有 TaskId 和恢复入口，再执行对应恢复。已完成步骤直接复用。

- **连接建立失败、明确未发送。** 公共入口有限重试，最多 3 次，间隔 1、2 秒，原始调用记录全部保留。CLI 提交的次数跨同一记录路径累计，由公共入口统一控制重试次数。
- **已有任务／项目 ID 的查询失败。** 继续查询同一 ID。公共 CLI 对临时查询错误在当前窗口内最多尝试 3 次；窗口结束返回 `waiting` 后沿原任务续查，不重新创建。服务端已明确失败或取消的任务按该步骤的恢复规则处理。
- **限流。** 服务端明确返回 HTTP 429 限流拒绝时按退避策略有限重试；客户端不能把普通响应超时当作未受理。
- **参数、鉴权或路由。** 按现有参数文档、`--schema` 或鉴权加载入口修正后，再执行失败步骤；不要用同一错误输入反复请求。修正不能改写正式译文或删除已有任务记录。
- **预检字段／ID 不合法。** 按脚本校验报错修正对应字段或 ID 后重跑；正常 `needs_review` 表示需结合证据核对的清单，不属于失败。
- **提交结果不明。** 先用已有任务 ID、请求 ID、日志或该接口的查询入口核实受理状态。已受理则续查；确认未受理才允许重提。无法核实则记录具体阻塞，保留其他产物。

SeedAudio 配音工具调用报错或音频取回失败按[SeedAudio 独立配音](seed-audio.md#2-调用宿主-seedaudio-工具)记录阻塞并保留可复用译稿与字幕。

可用的恢复路径已执行、恢复预算用尽或错误明确不可恢复，且仍无法交付所需产物时，才报告阻塞并说明失败阶段、已做的恢复和可复用结果。按各步骤的回执继续，脚本负责提交重试。

`waiting` 或轮询窗口结束不属于失败终态，仍按原任务入口续查。上传等可能包含多个请求的操作，先核对已上传资源和阶段记录，不能仅凭最后一个子请求的连接错误重跑整个操作。

## 准备素材与记录地址

使用准备脚本探测原片，并按[长视频分片规则](#长视频分片与汇总)自动调用 `trim-video` 准备合规输入。公网原片直接传 URL；本地原片直接传绝对路径即可，仅在需要显式指定云端地址时附加 `--source-url`。

```bash
python3 -B "$SKILL_DIR/scripts/prepare_input.py" "$SOURCE_PATH_OR_URL" --work-dir "$WORK_DIR"
```

仅字幕交付增加 `--mode subtitles`，仅译文交付增加 `--mode translation`（均跳过人声分离）；完整译制默认 `--mode dubbing`，并发执行 `audio separate-voice` 提取背景轨（短剧可加 `--separate-scene Drama`）。已知原声语言时用 `--asr-language` 传入 [ASR 语言码](#asr)，否则由 ASR 自动识别。

脚本先用本地 ffprobe 探测封装、编码、尺寸、视频时长和音轨；仅在本地探测失败时提交云端 `probe-video-metadata`，续跑时优先续查该任务。确认有效采样率与声道信息后，再并发处理原声 ASR、Detailed OCR 和完整混音提取；超限的识别自动切片。默认等待窗口为 120 秒，每 5 秒查询一次；`--wait-seconds 0` 只查询一次。切片和识别共用本轮预算，另预留 90 秒给探测、提交和返回回执，不逐片累加等待窗口。外层工具支持 `wait_ms` 时可设为 `220000`。达到窗口后用同一工作目录和原参数续跑，复用原任务；收齐全部准备结果后再交叉核对和处理内容。

### 长视频分片与汇总

提交前用实际输入文件的时长核对接口限制：

| 识别接口 | 单次输入上限 | 分片原则 |
| --- | --- | --- |
| Detailed OCR | 600 秒 | 超限时分片；保持原片画面尺寸，每片切完后核对实际时长 |
| 原声 ASR | 10,800 秒 | 上限内优先整片，以保持说话人识别连续；超限时再分片 |

- **输入门禁。** OCR 支持 240p 到 4K 及主流视频封装；完整译制还需满足擦除输出最高 1080p，准备阶段先检查这一限制；尺寸或封装不符合要求时先准备合规源片，重新探测后识别。没有音轨、音轨为空或缺少有效采样率/声道信息时，整个翻译流程退出，不提交 ASR、OCR、提音或擦除。音轨存在不代表一定有语音。
- **自动切片。** `prepare_input.py` 按各接口上限调用云端 `trim-video`，使用返回地址识别，无需下载并重新上传原片。提交识别前探测切片，实际时长超限或画面尺寸改变时返回明确错误，避免继续提交错误输入。
- **分片记录。** `recognition/asr`、`recognition/ocr` 下的 `parts.json` 保存原片范围和片段目录，`status.json` 保存各片状态；各片目录保留切片、识别的提交、查询和成功结果。回执返回总片数、完成片数和状态文件路径。已有超限整片任务的记录保留，不能作为分片结果复用；已有合规整片 ASR 和提音结果仍直接复用。
- **准备任务并发。** 探测完成后，ASR、OCR 与完整混音提取并发启动。分片识别每类最多并发处理 3 片；每片切好就识别，不等所有片切完。结果独立落盘，全部 ASR、OCR 与所需音轨准备完成并汇总后，再统一交叉核对，不提前翻译或提交擦除、配音。
- **恢复原片时间。** 脚本给识别输出的 `start_time/end_time` 加该片原片起点，保留文本、标签、置信度和坐标等字段，同时保留来源片号、片内条目索引和真实任务 ID。片内 ID 加片段标识避免冲突；分片 ASR 的 `speaker` 使用“片段索引:片内编号”，同时保留 `source_speaker`。结合原声核实后，在汇总 ASR 和翻译记录中统一同一实际说话人的编号，不直接把不同片的相同编号视为同一个人。
- **OCR 时刻记录。** OCR 可能返回 `start_time=end_time` 的条目，包括逐字出现、移动或切换过程中的文字观测；零时长本身不能确定动画类型。无论是否切片，脚本保留各次观测的时间、文字和坐标，标记 `timing_review_required=true`。准备完成仅表示识别结果收齐，这些条目仍按[动态字幕复核](erasure.md#动态字幕与时刻观测)确认显示区间，不能自动丢弃、延长到下一条或当成单帧目标。
- **核对接缝。** 检查切点两侧的画面文字和对白，补足跨片条目；有重叠区间时，依据原片时间、文本和位置去重。只有文本、位置及时间连续性都匹配时才合并同一条 OCR，不能仅凭文字相同删除条目。裁剪、缩放或补边改变坐标时，先还原为原片像素坐标。
- **保持下游格式。** 某类识别各片全部完成后，脚本将还原到原片时间并排序的 `subtitles` 保存为对应的 `asr-result.json` 或 `ocr-result.json`，标记 `status=completed`，`duration` 使用原片时长，同时保存真实的 `task_ids` 和接缝时间 `part_boundaries`。未完成时只保存片段结果和任务状态，不提前生成完成的整类识别结果。原整片结果被汇总结果替换时，保留到对应识别目录的 `original-whole-result.json`。

素材准备返回 `completed` 后，核对 `media/media.json`、`asr-result.json` 和 `ocr-result.json` 齐全，分片结果已还原到原片时间和坐标，完整译制任务的分离背景轨已就绪。收齐后结合原片交叉核对原文、说话人、发声起止和画面文字，再统一术语、翻译并准备擦除目标。各自输入核实后，画面擦除与整片配音可并行；最后收齐画面、音轨和字幕再合成。

### 素材准备失败后的恢复

先查看回执中的 `code` 和 `next_action`。脚本顶层错误及 `steps.probe` 错误按回执处理。对 `steps.asr`、`steps.ocr` 和 `steps.extract-audio` 的提交或查询错误，查看该步骤的响应和日志，按任务记录决定下一步。仅当回执或日志指出命令或参数不兼容时，才查对应命令的 `--schema`。分片错误的详情见对应 `status_file`，每片分别应用以下恢复规则。

- **已有 `task_id`。** 用同一 `WORK_DIR` 和原参数续查原任务。任务已 `failed`、`canceled` 或 `cancelled` 时，保留失败步骤和错误码。
- **提交前 TLS 握手超时。** CLI 直接返回 `Post "https://…": net/http: TLS handshake timeout`、没有 TaskId／请求 ID 或 HTTP 响应状态时，业务请求尚未发出。ASR、OCR、切片、提音、Router 和擦除等共用同一恢复：仅对失败步骤最多尝试 3 次，失败后分别等待 1、2 秒；次数从已结束调用的原始记录累计，跨续跑不重置。等待窗口不足时返回 `waiting`，用原参数继续剩余次数。保留每次调用记录并复用其他已完成结果。已有 TaskId 的握手失败只续查原任务。
- **无 `task_id`，且已确认未受理。** 以 CLI 启动失败、请求前本地校验拒绝或上游明确拒绝为依据。原进程退出后，确认该步骤没有查询或结果记录。修正原因，将该步骤现存的提交响应及同名日志移入诊断子目录，再用同一 `WORK_DIR` 和原参数续跑。保留其他步骤的记录。
- **无 `task_id`，且受理状态不明。** 保留所有记录，按已有请求 ID 或日志核对受理状态。除上述明确请求前的握手错误外，响应超时、CLI 被超时终止、空回执和无法解析的响应仍按状态不明处理。服务端返回的上游 TLS 错误不等于 CLI 请求前握手失败，不能据此重提。仍无法确认时记录阻塞，禁止通过清空记录或更换目录重提。

### JSON 与顶层回执恢复

准备过程把每步原 TaskId 保存为 `*-task.json`，并保留各次 CLI 原始响应。状态 JSON 损坏时保留 `json-diagnostics/*.raw`，回执区分文件不存在、读取失败、JSON 无效及类型错误，并给出路径和解析位置。能从原任务记录或完整历史响应恢复唯一 TaskId 时，只查询原任务修复状态；TaskId 冲突或受理状态不明时停止，禁止清空记录后重新提交。

顶层回执在释放工作目录锁及打印 stdout 前，先保存到 `preparation-runs/<run_id>/receipt.json`，并更新 `preparation-receipt.json`。Shell 输出丢失后先取回原运行会话，随后读取持久化回执：

```bash
python3 -B "$SKILL_DIR/scripts/prepare_input.py" \
  --work-dir "$WORK_DIR" --receipt-only
```

此命令只读本地回执，不提交或查询业务任务；准备进程持有锁时返回 `in_progress`，不把旧完成回执当作当前完成。最新回执损坏时保留证据并从有效的独立运行回执恢复。回执为 `waiting` 时，再按原输入参数续跑准备脚本，查询原 TaskId。

`preparation-events.jsonl` 记录 PID、时间、探测、步骤结束、混音登记、回执保存和 stdout 写出。`receipt_saved` 表示回执可从磁盘取回，`stdout_written` 仅表示 Python 写出成功；Shell 是否收到及实际进程退出时间仍须结合原会话的 wait/view、退出码和宿主日志判断。不能据此把控制通道问题归为 AMK 任务失败。

### 本地音频（按需）

需要额外的本地混音或单声道 ASR 文件时，`prepare` 在独立目录生成原采样率和声道的 32 位浮点 `full-mix.wav` 及 16 kHz 单声道 `asr.wav`。

```bash
python3 "$SKILL_DIR/scripts/prepare_media.py" prepare "$SOURCE_PATH" "$WORK_DIR/local-audio"
```

需要登记这些本地产物的上传地址时，用 `register-url <media.json> <asset> <url>` 写入独立目录下的清单。脚本按文件校验值核对关联。

## 分轨

需单独执行 MediaKit 分轨时（配置规则见 [分轨与独立混音](separated-audio.md#分轨)），使用以下 CLI：

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$WORK_DIR/separate-voice-result.json" \
  audio separate-voice --video-url "$SOURCE_URL" --scene Narrate --output-format wav
```

## 任务查询

素材准备及其分片任务通过 [`prepare_input.py` 续查](#准备素材与记录地址)。脚本并发续查切片、识别和提音任务，收齐全部准备结果后再进入内容处理。下列直接查询入口用于其他步骤或定位回执指明的任务错误。

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$TASK_RESULT" \
  shared query-task --task-id "$TASK_ID" \
  --poll-complete --poll-interval-seconds 5 --max-poll-timeout-seconds 50
```

`TASK_RESULT` 使用对应任务的结果路径。直接使用 `--poll-complete` 时，`--max-poll-timeout-seconds` 必须大于 0。超时后继续查询同一任务，不重新提交。

## 擦除结果下载与对照

本节用于单独提交的擦除或补修任务。`start` 的结果直接按[擦除结果交接](erasure.md#擦除结果交接)使用。单独提交时，将其 `task_id` 记为 `ERASE_TASK_ID`，在已加载鉴权的 shell 中先运行查询。

```bash
python3 "$SKILL_DIR/scripts/review_erasure.py" --query-only \
  --task-id "$ERASE_TASK_ID" --output "$WORK_DIR/independent-review" --wait-seconds 200
```

复用 `task-result.json` 中同一任务的完成结果，否则由 CLI 每 10 秒查询一次，单轮最多 200 秒。外层工具支持 `wait_ms` 时设为 `230000`。

- `waiting`（退出码 0）表示本轮尚未拿到终态。先推进可并行的工作，或直接用同一条命令开启下一轮。若回执为 `in_progress`，先取回原进程的回执。
- `completed`（退出码 0）表示擦除服务已完成。使用同一任务 ID 和输出目录，另起一次调用下载结果并生成对照图。
- `error`（退出码 2）按 `issues` 定位，详情见 `summary_file`。
- **外层超时。** 先读同一输出目录的 `task-result.json`。任务 ID 一致且状态为 `completed` 时，直接下载并生成对照图。结果仍在等待或文件尚未写入时，沿用同一任务 ID、输出目录和短查询窗口续查。

```bash
python3 "$SKILL_DIR/scripts/review_erasure.py" \
  --task-id "$ERASE_TASK_ID" \
  --media "$WORK_DIR/media/media.json" \
  --times-file "$WORK_DIR/independent-review-times.json" \
  --plan "$WORK_DIR/independent-review-plan.json" \
  --output "$WORK_DIR/independent-review"
```

`--times-file` 是检查时刻的 JSON 数组，例如 `[0, 6, 12, "last_frame"]`。独立复核时使用本次实际提交的框、时段和目标原文生成对应的 `plan.json`。补修结果使用对应任务 ID 和新输出目录。

返回 `needs_visual_review` 时使用回执里的 `previews`。传入 `--plan` 后，每行对应一个擦除区域，左边是原片裁图，右边是结果裁图，每页最多 7 行。`review_prompts` 按相同顺序列出每页的提示词路径，`frame-map.json` 记录页码、行号、框编号、目标 ID、时间和原片坐标。返回 `waiting` 时先完成查询。返回 `error` 时按 `issues` 处理。

擦除查询读取到损坏的 `task-result.json` 时，保留损坏文件证据并查询命令指定的原 TaskId，完整返回通过身份核对后原子修复状态；有效但 TaskId 不匹配的文件仍报错，不能覆盖。各次查询原始输出和日志保存在 `query-response-calls/`。

对照命令复用已下载的视频。下载地址失效时，给查询命令加 `--wait-seconds 0`，刷新原任务的地址后重试对照。视频确认损坏时按回执处理本地 `result.mp4`，再用原任务重跑。不同任务分别使用独立输出目录。

## ASR

按实际音轨语言选择语言码。

| 音轨语言 | ASR 的 `--language` |
| --- | --- |
| 中文（普通话） | `cmn-Hans-CN` |
| 美式英语 | `eng-US` |
| 西班牙语 | `spa-ES` |
| 印尼语 | `ind-ID` |

其他已知语言只核查 `mediakit-cli video asr-subtitles --schema` 的 `language` 枚举。需单独识别音频时使用以下命令。语言未知或没有对应取值时省略 `--language`。

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$WORK_DIR/audio-asr-submit.json" \
  video asr-subtitles --audio-url "$AUDIO_URL" \
  --language "$ASR_LANGUAGE" --enable-speaker-info --enable-confidence
```

识别结果的时间单位为秒。

## OCR

校准译文涉及的原片单帧文字时，用图片 OCR。

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$WORK_DIR/frame-ocr-result.json" \
  image image-ocr --image-url "$FRAME_URL"
```

OCR 坐标为原片像素，换算为擦除接口的比例值见[画面文字与擦除](erasure.md)。

## Router 图片复核

工程闭环通道的图片复核统一使用 `video-understand-router`，依据返回的文字分析判断，不直接打开图片或调用图片查看工具（快车道抽帧核对见 [media.md](media.md#擦除与重建)）。复用本轮已有的预览图、对照图或局部裁图；Router 不可用时保留产物并记录未验收项。固定擦除入口已封装的 Router 调用沿用原入口；其他图片复核使用 [review_images.py](../scripts/review_images.py)，不手工拼接 Router CLI 参数。

```bash
python3 -B "$SKILL_DIR/scripts/review_images.py" \
  --work-dir "$WORK_DIR" --name subtitle-style \
  --image "$PREVIEW_IMAGE" --prompt-file "$WORK_DIR/style-review-prompt.txt"
```

先将本次提示词写入 `--prompt-file`。每次只传一个 `--image`，可用本地 PNG/JPEG 路径或公网 HTTP(S) URL，路径或 URL 不能含逗号。多张图逐张复核，每张图用独立的 `--name`，最后汇总文字结论。脚本保存输入绑定及任务回执。返回 `waiting` 时沿同一命令续查原 TaskId，返回 `completed` 后读取 `result_file` 中的 Router 文字结论。变更图片或提示词时使用新 name。

- **边框修正（按需）**复用已有代表帧的 Router 结论，只按[画面观察](erasure.md#画面观察)记录实际越框的修正。
- **字幕附属表情（按需）**首查已有表情疑点且缺少完整边界时，按[首擦前确认字幕附属表情](router-erasure.md#首擦前确认字幕附属表情)调用 `recheck_ocr.py --caption-attachments`。
- **独立擦除任务验收**将 `previews` 和 `review_prompts` 中的同页提示词原样交给 Router。用 `target_id` 和 `frame-map.json` 核对提交范围。`start` 的裁图验收由脚本提交。
- **字幕样式**提供原片尺寸和图格时刻，要求 Router 返回文字位置、字体类别和字重、字号、行数、颜色、描边及动画的可见依据，按[字幕样式记录](subtitle-layout.md#字幕样式记录)保存。
- **烧字预览**注明哪张图或哪一栏是烧字后的画面。检查新增字幕的可读性、裁切、遮挡和样式。同一段对白在原片有位置切换时，分别提交各位置的原片与烧字同刻画面，按 OCR 区域核对字幕位置。返回排版结论和条目 ID，不复述目标语正文。需要核对动画时送入已有的相邻预览帧。

把无法判断的区域记为待核实。拼图细节不足时，只对可疑区域使用原尺寸帧或局部裁图。图片复核仍无法给出依据时，在复核记录中保留未验收的项目。

## 擦字

按 [Router 观察与擦留判断流程](router-erasure.md)运行固定提示词首查，结合完整 ASR/OCR 交付 `erasure-agent-decisions.json`，并运行 `prepare_erasure.py validate` 校验通过。

### 生成正式计划并提交

已有确认的 `icon-plan.json` 且同片需要图形擦除时，使用下述 [Text 与图形 Logo 并行入口](#text-与图形-logo-并行擦除)；仅有文字目标时使用本节文字入口。

已有明确的边框修正在启动前写入[画面观察](erasure.md#画面观察)。普通目标按[默认时间范围](erasure.md#默认时间范围)沿用 OCR 框并扩展时段；已确认的移动水印交给脚本生成轨迹分段，和其他目标一起提交。

OCR 仍按最多 600 秒准备；擦除以这些切片为基础，按完整业务 body 的序列化大小动态缩短子片，切点对齐帧。每份预算为 50,000 字节，包含长 URL、重试 token 和 4,096 字节转换余量，用于避开 60K body 上限。坐标保留 6 位小数，JSON 紧凑序列化。先在原片时间轴处理已确认边界和 padding，再拆片并换算片内时间，不删除目标或扩大框来压缩请求。单帧同时目标仍超预算时停止，缩短时长不能解决该情况。

同批视频开始时设置一次 `ERASURE_QUEUE_DIR`，使用共同可写工作区内的绝对路径。单视频可设为 `$WORK_DIR/erasure-queue`；多个视频各有独立 `WORK_DIR`，但必须传同一队列目录，不能各用默认工作目录内的队列。此目录协调经本 skill 提交的任务，不修改服务端 `queue_id` 配置。

按下文的[启动与等待规则](#等待后台擦除结果)运行整个命令块。

```bash
nohup python3 -B "$SKILL_DIR/scripts/erase_workflow.py" start \
  --work-dir "$WORK_DIR" --queue-dir "$ERASURE_QUEUE_DIR" --run-id "$ERASURE_RUN_ID" \
  > "$WORK_DIR/erase-$ERASURE_RUN_ID.log" 2>&1 < /dev/null &
printf 'run_id=%s pid=%s\n' "$ERASURE_RUN_ID" "$!"
```

脚本重新校验已交付的擦留判断，生成 `erasure/plan.json`，提交首擦并合并。缺少判断时返回 `stage=agent_decisions` 和 `waiting`，格式或绑定错误时停止。首擦框放在 `time_segment_filter.segments` 内。首擦验收发现残留后，脚本按[背景阈值](erasure.md#擦除验收)为每个补擦时段选择 FFmpeg 或 MediaKit。补擦完成后，在首擦发现残留的同一帧验收残字和新增背景损伤。各个云端阶段默认使用 600 秒轮询窗口。合成前按[擦除结果交接](erasure.md#擦除结果交接)使用回执。

实际帧时间和分片边界能对齐到同一帧率时，脚本把互不重叠的补擦组并行提交。每组用本地 FFmpeg 从首擦结果按帧裁出含少量前后文的短片，由 MediaKit CLI 上传并提交补擦。补擦时段换算到片内时间，时间窗重叠的目标合在同一个请求中，每个 `time_segment_filter.segments` 条目各自保留原来的起止时间和框。超过接口框数或请求体限制时分次提交，框仍写在分段内。补擦完成按帧回填目标区间，沿用首擦音轨。已有补擦任务按原计划续查。

### 等待后台擦除结果

每次启动前用 `python3 -c 'import uuid; print(uuid.uuid4())'` 生成并保存 `ERASURE_RUN_ID`。在已加载鉴权的 Shell 中用一次短前台调用执行对应的 `nohup` 命令块。宿主支持 `mode` 和 `wait_ms` 时指定 `mode="foreground"`、`wait_ms=12000`。命令返回本轮 PID，保留 PID、运行 ID 和 `erase-$ERASURE_RUN_ID.log`，继续准备翻译、配音和字幕。文字擦除进程在首擦、复核或补擦的单轮窗口结束后，沿用同一工作目录、队列和已受理的 TaskId 继续下一轮。运行回执的 `poll_rounds` 记录完成的轮次。PID 只用于定位进程，擦除结果以等待脚本的回执为准。

需要擦除结果时，前台运行对应的等待命令，仅传工作流类型、`--work-dir` 和本轮的 `--run-id`。脚本每 10 秒检查一次本地执行锁和回执，最多等 200 秒。宿主支持 `wait_ms` 时设为 `230000`；如果只返回会话 ID，继续等待该次调用的回执。禁止在等待命令外加 `sleep` 或 Shell 循环。

```bash
python3 -B "$SKILL_DIR/scripts/wait_erasure.py" text --work-dir "$WORK_DIR" --run-id "$ERASURE_RUN_ID"
```

- `waiting/wait_window_ended`：后台仍在运行，直接重跑同一等待命令。
- `waiting/worker_not_started`：当前窗口内未看到本轮回执，检查已记录的 PID 和日志。进程仍在运行时继续用同一运行 ID 等待。
- 其他 `waiting`：执行锁已释放，按回执和本轮日志判断是否需要续跑。续跑时生成新的运行 ID，沿用原工作目录和其余参数，再执行同一 `nohup` 命令块，继续查询原 TaskId。
- `completed`、`needs_review` 或其他 `error`：按工作流回执交接或处理。回执缺失或读写失败时检查本轮日志和保存的任务记录。

只需要即时进度时，可以运行 `erase_workflow.py start --work-dir "$WORK_DIR" --receipt-only`。首擦验收的 `review_progress` 区分 `preview` 制图和 `router` 复核。`pages_prepared`、`pages_total` 表示已制图页数和总页数，`router_pages_completed` 表示已完成的复核页数。

### Text 与图形 Logo 并行擦除

同一视频同时有文字目标和已确认的图形 Logo 计划时，先交付完整 `erasure-agent-decisions.json`、`icon-plan.json` 及遮罩，然后用此入口替代分别启动两路：

```bash
nohup python3 -B "$SKILL_DIR/scripts/parallel_erasure.py" start \
  --work-dir "$WORK_DIR" --queue-dir "$ERASURE_QUEUE_DIR" --run-id "$ERASURE_RUN_ID" \
  > "$WORK_DIR/erase-$ERASURE_RUN_ID.log" 2>&1 < /dev/null &
printf 'run_id=%s pid=%s\n' "$ERASURE_RUN_ID" "$!"
```

脚本先校验输入和目标归属，再让 Text 与 Logo 从同一原片同时开始，各自沿用原来的擦除和验收流程。文字的前后 0.5 秒扩展时段内，如果擦除框实际碰到 Logo 的白色遮罩像素，返回 `stage=overlap`、`needs_review`，修正重复目标归属或遮罩后用新目录执行；只在裁图黑区相交不算冲突。

两路完成后，以 Text 结果为底，按原片时间戳只覆盖 Logo 白色遮罩对应的像素。Logo 分支交付已验收的无损补丁，不额外编码独立 MP4；最终只做一次合成导出并复制 Text 结果的音轨。合并按时间戳对齐，Logo 源片结束后不延长末帧补丁，不要求两路帧数一致。

已经完成的分支校验后直接复用。一路失败或 Logo 验收不通过时保留另一支结果，不重复提交已完成任务，也不交付不完整合成。`completed` 使用总回执 `output`；文字侧原有 `review_status`、`unresolved` 和 `classification_unresolved` 继续交接。无文字目标时跳过文字云端擦除。

需要结果时按[后台等待规则](#等待后台擦除结果)运行：

```bash
python3 -B "$SKILL_DIR/scripts/wait_erasure.py" parallel --work-dir "$WORK_DIR" --run-id "$ERASURE_RUN_ID"
```

### 按 OCR 分片并发擦除与合并

已有分片的 `retry.json` 丢失或损坏时，沿同一工作目录和参数续跑 `start`。能确认唯一 TaskId 时只查询原任务；TaskId 缺失或冲突时记录阻塞。

`erasure-parts/status.json` 保存每片状态，`binding.json` 绑定源片、切片及实际请求。目标变化时保留原目录和记录，为新版本使用独立工作目录，复用准备产物；不能修改绑定后重提原任务。原有整片擦除任务仅按原任务续查，不自动切换为分片重提。

每片使用 v5 / Text，完整 JSON 紧凑序列化为一个 CLI 参数，完整业务请求另存为 `body.json`。body 超预算时调用 `trim-video` 生成更短子片，探测并核对尺寸、帧率和时长后擦除。空目标子片不提交擦除，合并时保留对应区间画面。实际输入清单保存在状态记录的 `input_media`。

- **并发上限。** 最多 10 个已受理且未完成的擦除任务。文件锁和持久化状态管理名额；返回 `waiting` 或进程退出等待窗口时仍占位。队列满时等待；已知任务查询到终态后释放名额。迟到回执只释放对应 TaskId 和占位版本，不能误释放新重试任务的名额。每次修改先原子保存包含完整新占位集合的恢复快照，再替换主快照，并把写入代次、进程及恢复动作追加到 `queue-events.jsonl`；因此已成功取得的名额不会在恢复时丢失。主快照损坏时只恢复经过校验的快照，两份均不可读时停止，不得清空队列后重提。
- **失败重试。** 已确认 `failed` 且可重试，或明确未受理的可重试服务错误，最多 3 次尝试（初次 + 2 次重试），间隔 5、10 秒。业务重试使用新的 `client_token` 和原子片输入；每次响应、TaskId 和日志分别保存，已完成片不重做。
- **V5 等待上限。** 首擦和补擦都按本次提交的视频时长 × RTF × 10 计算每次尝试的上限。视频时长不超过 60 秒使用 RTF 20，超过 60 秒使用 RTF 5。从任务受理回执计时，续跑沿用同一计时。到期查询原任务，已完成直接取结果，已失败按重试规则处理。仍未确认终态时返回 `erasure_rtf_timeout`，保留原 TaskId 和并发名额。首擦回执记录超时分片，补擦使用已完成的备选结果按原流程验收。
- **恢复边界。** 参数错误、明确 `retryable=false`、取消及重试耗尽时停止。修复本地 CLI/文件错误后可原参数续跑。查询超时、断连和损坏响应不等于业务失败，已知 TaskId 只续查；受理不明且没有 TaskId 时保留名额并停止该片，不能通过重提或自动过期释放名额。续跑保持原计划和同一队列目录，已有旧计划任务不自动动态重切。

由 `start` 自动合并。单独运行过 `erase` 时，可用以下命令只做首擦合并：

```bash
python3 -B "$SKILL_DIR/scripts/erase_workflow.py" merge --work-dir "$WORK_DIR"
```

合并会把 `download`、`validate_part`、`ffmpeg_merge`、`validate_output` 和 `completed` 阶段持续写入 `erasure-merge/progress.json`。外层等待窗口结束但未取得顶层回执时，不重跑擦除任务；先取回原进程结果，仍取不到时只读磁盘回执：

```bash
python3 -B "$SKILL_DIR/scripts/erase_workflow.py" merge \
  --work-dir "$WORK_DIR" --receipt-only
```

返回 `in_progress` 表示原合并进程仍持有锁；返回 `waiting` 会标明当前下载、片段校验或 FFmpeg 阶段；返回 `completed` 时核对 `output` 和 `summary_file`。合并入口和回执都包含 `implementation_version`，用于确认真实运行版本。

下载 URL 过期时，在同一条 `start` 命令上加 `--refresh-results --wait-seconds 0`，刷新已有擦除任务地址并续跑当前阶段。已下载的同任务片段继续复用。

脚本下载并复用各片结果，核对尺寸、时长，以及直拼所需的时间基和编码参数，再按视频流时长写入 concat 清单，用 FFmpeg concat + `-c copy` 合并视频，并从原片复制完整音轨，避免分片音频接缝累积。MediaKit 补擦仍按帧定位替换区间并检查时间戳。首擦保存为 `erasure-merge/result.mp4`，MediaKit 候选保存为 `erasure-repair/erasure-merge/result.mp4`，FFmpeg 候选保存为 `erasure-repair-ffmpeg/result.mp4`。下载、合并失败时续跑原任务。

擦除输出最高支持 1080p。更高分辨率应先准备统一尺寸的合规源片，再 OCR 和复核坐标，不在擦除或拼接阶段静默缩放。片段编码参数不一致时不能直接 copy；核对后统一编码，或使用 MediaKit 云端 `editing concat-video`，按片序传各片结果 URL。云端合并可能重新编码，需重新验收画质。磁盘不足应释放空间或采用云端合并，不按网络故障盲目重试；下载和本地拼接耗时分别记录。

首擦验收材料保存于 `erasure-review/`，补擦分流记录保存于 `erasure-repair-routing.json`，补擦验收材料保存于 `erasure-repair-review/`。回执的 `repair_selected` 为 `mediakit`、`ffmpeg`、`mixed` 或 `first_pass`，后续使用脚本选定的 `output`。

坐标归一化到 `[0,1]`，时间为秒。分段擦除框仅支持 `selected`，每个 Segment 最多 20 个框。设置分段擦除框时不传顶层 `--erase-ratio-location`，两者互斥。所有选定时段使用相同框时，也可使用顶层全局框（最多 20 个）配合仅含起止时间的 Segment。`selected` 只擦所列区间；`skip` 跳过所列区间，不支持分段独立框。

### 单独补擦

仅在用户另行要求独立补擦时使用。

`ERASED_VIDEO_URL` 使用已有擦除结果的完整视频地址。一次补擦沿用该目标首擦提交的一个框和完整时段。将已扩展的首擦时段和像素框写入 `repair-erase-targets.json`，用 `padding_window: null` 固定这个区间。下例目标的 OCR 时段为 12.5–13 秒，首擦和补擦均使用 12–13.5 秒：

```json
[
  {
    "id": "repair-01",
    "start": 12,
    "end": 13.5,
    "padding_window": null,
    "ocr_bbox": [81, 345, 224, 539],
    "bbox": [81, 345, 224, 539]
  }
]
```

用补擦输入对应的素材清单生成请求。视频仍沿用原片尺寸和时间轴时使用 `media/media.json`：

```bash
python3 -B "$SKILL_DIR/scripts/erase_plan.py" \
  --media "$WORK_DIR/media/media.json" \
  --targets "$WORK_DIR/repair-erase-targets.json" \
  --output "$WORK_DIR/repair-erase-plan"
```

每次单独补擦只处理一个目标。返回 `submit=true` 后，将该目标的归一化框提到顶层，时间过滤只保留起止时间：

```bash
python3 - "$WORK_DIR/repair-erase-plan" <<'PY'
import json
from pathlib import Path
import sys
directory = Path(sys.argv[1])
request = json.loads((directory / 'time-segment-filter.json').read_text())
[segment] = request['segments']
[location] = segment['erase_ratio_location']
(directory / 'erase-ratio-location.json').write_text(json.dumps([location]))
window = {'mode': 'selected', 'segments': [
    {key: segment[key] for key in ('start_time', 'end_time')}]}
(directory / 'repair-time-filter.json').write_text(json.dumps(window))
PY
```

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$WORK_DIR/repair-erase-submit.json" \
  video erase-video-subtitle-pro --video-url "$ERASED_VIDEO_URL" --model-version v5 --mode Text \
  --erase-ratio-location "$(cat "$WORK_DIR/repair-erase-plan/erase-ratio-location.json")" \
  --time-segment-filter "$(cat "$WORK_DIR/repair-erase-plan/repair-time-filter.json")"
```

受理后保存 TaskId，[查询原任务](#擦除结果下载与对照)至完成，再生成对照图。

## 图形水印拼图擦除

按[指定遮罩拼图批量擦除](icon-erasure.md)准备已确认的输入视频 `ICON_INPUT`、`icon-plan.json` 和黑白遮罩。按[启动与等待规则](#等待后台擦除结果)运行整个命令块。

```bash
nohup python3 -B "$SKILL_DIR/scripts/icon_workflow.py" start \
  --video "$ICON_INPUT" --plan "$WORK_DIR/icon-plan.json" \
  --work-dir "$WORK_DIR/icon-workflow" --run-id "$ERASURE_RUN_ID" \
  > "$WORK_DIR/erase-$ERASURE_RUN_ID.log" 2>&1 < /dev/null &
printf 'run_id=%s pid=%s\n' "$ERASURE_RUN_ID" "$!"
```

脚本自动完成拼图、Router 遮罩检查、首批擦除与同帧验收，明确通过后继续其余批次，再回贴、复核和导出。每页最多 6 个代表项，Router 最多并发 3 个请求。`needs_review` 读取 `stage`、`review` 和 `unresolved`；`completed` 使用 `output`。详见[回执与续跑](icon-erasure.md#3-回执与续跑)。

需要结果时按[后台等待规则](#等待后台擦除结果)运行：

```bash
python3 -B "$SKILL_DIR/scripts/wait_erasure.py" logo \
  --work-dir "$WORK_DIR/icon-workflow" --run-id "$ERASURE_RUN_ID"
```

底层每批只传 `image-url`、`mask-url`、`tool-version=standard`、`standard-scene=selected_area_erase` 和 `output-format=png`，CLI 自动上传本地 PNG。不传 `selected_area`，避免与遮罩取并集扩大范围。同步擦除受理不明时不自动重提；原始响应存在时复用响应恢复下载。新目录可用 `--reuse 旧拼图目录` 复用图片和遮罩校验一致的结果。

## FFmpeg 复杂滤镜图

复杂滤镜图可以保存在 `WORK_DIR` 内，预览、回填和导出时读取文件全文，通过 `-filter_complex` 作为一个参数传入。FFmpeg 9.x 已移除 `-filter_complex_script`。

最终成片调用固定脚本。脚本从擦除最终回执读取视频，烧录工作目录下的 `subtitle.ass`，并合入 `FINAL_AUDIO`。按下节规则在后台运行，收取脚本输出的 `video` 和 `output`。

```bash
python3 -B "$SKILL_DIR/scripts/export_localization.py" --work-dir "$WORK_DIR" \
  export --audio "$FINAL_AUDIO"
```

脚本自动选择帧时间戳参数。手动执行下方示例时，若 `ffmpeg -hide_banner -h full` 未列出 `-fps_mode`，将 `-fps_mode passthrough` 改为 `-vsync 0`，`-fps_mode cfr` 改为 `-vsync 1`。遇到其他 `Unrecognized option` 时，记录 `ffmpeg -version`，核对报错参数并用短片段或单帧验证调整后的命令。

### 后台导出与状态查询

整片编码和分段编码后的最终拼接都使用宿主执行工具的后台模式。支持 `mode` 的宿主设置 `mode="background"`。最终拼接即使用 `-c:v copy`，也要读完全部分段并写出完整 MP4。按编码工作量和读写规模估算耗时，为后台命令本身的执行上限留出余量。

- **原生追踪优先。** 保存宿主实际返回的运行标识，使用只读状态查询、到时返回并保留原运行的等待入口，或完成通知，收取原命令的输出和退出码。单次查询超时后继续追踪同一个运行标识。会终止原命令的超时参数按整次执行预算设置。`-progress pipe:1` 每 5 秒向 stdout 写入进度，包含已处理时间、帧数和速度。stderr 保留错误。
- **仅有启动回执时。** 若宿主只返回 `command started in background`，且没有可用的原生查询入口，在启动前为该次导出准备运行回执：记录 PID 和开始时间，将 stdout/stderr 保存到独立日志，进程退出后原子写入实际退出码。使用这些回执区分运行中、已退出和状态不明。
- **执行上限不足时。** 若当前宿主无法让长命令在调用结束后继续运行，只在预计能于单次调用预算内完成时同步执行。预计超过宿主的命令或沙箱运行上限时，使用可持续运行且能查询完成状态的执行环境。

### 成片生成确认

正常路径直接使用后台任务回执中的结束状态和退出码，无需再查询进程。只有结束状态缺失时，才用宿主运行标识或保存的本次导出 PID 续查；确认未找到进程只表示已不在运行，不能单独判定导出成功或失败。进程查询与输出文件检查分别调用执行工具，避免用 `ps` 的退出码覆盖文件检查结果。

导出命令成功退出后，按[交付终检](../SKILL.md#处理范围与执行约定)确认文件非空、音视频流参数完整并通过全量解码校验后再上传交付：

```bash
test -f "$WORK_DIR/localized.mp4" && test -s "$WORK_DIR/localized.mp4"
ffprobe -v error -show_streams -show_format -of json "$WORK_DIR/localized.mp4"
ffmpeg -v error -xerror -i "$WORK_DIR/localized.mp4" -map 0:v:0 -map 0:a:0 -f null -
```

上述校验全部通过后进入上传交付。命令失败、输出缺失、为空或解码报错时按错误处理；等待超时或结束状态未确认时继续跟踪原运行，不凭 `progress=end` 或文件存在直接宣告成功。确认原进程已退出且需要重导出后，使用独立输出路径启动新一次运行。若失败发生在最终拼接，复用与本次输入匹配且已确认完整的分段和音轨，只重跑拼接。

## 切片补修与回填

本节用于擦除阶段的独立图形处理，或用户单独要求的局部补修。回填验证完成后交接完整画面。

1. **切片。** 从当前最佳完整画面取连续目标帧。已有文字擦除结果时用该结果，否则用原片。记录在完整画面中的起始帧和帧数，帧号从零开始。下例切出第 1127 至 1132 帧，`trim` 的 `end_frame` 不包含在内。

   ```bash
   ffmpeg -v error -nostdin -i "$BASE_VIDEO" -map 0:v:0 -an \
     -vf 'trim=start_frame=1127:end_frame=1133,setpts=PTS-STARTPTS' \
     -fps_mode passthrough -c:v ffv1 "$WORK_DIR/repair-input.nut"
   ```

2. **补修。** 将短片段传给 [repair_regions.py](local-repair.md#输入与执行) 或 [erase_icons.py](#图形水印拼图擦除)。目标坐标保持原像素值，起止时间减去片段首帧在完整画面中的时间，并裁到片段范围内。同一帧上还有其他目标需要补修时，以已通过检查的短片段为输入。
3. **检查。** 核对修好片段的尺寸、像素宽高比、帧数和帧率与切片一致。通过 Router 核对片段和前后相邻帧的画面衔接。弃用未通过的候选。将通过检查的替换区间按帧号排好，同一帧只保留一份结果。
4. **回填。** 用修好片段替换原位置的等量帧，按原帧率重建连续时间戳，生成擦除阶段交接的完整画面。片段在开头或末尾时省略对应空段，多段替换时按时间顺序拼接。

下例将修好的 6 帧替换回 30 fps、BT.709 有限范围、`yuv420p` 的画面。按实际素材填写帧率、像素格式及色彩参数。先进入 `WORK_DIR`，用[固定脚本准备 ASS 字幕和字体](subtitle-layout.md#生成-ass)。`REPAIRED_CLIP` 指向补修脚本输出，`FINAL_AUDIO` 指向完整配音或最终混音。

```bash
cd "$WORK_DIR"
ffmpeg -v error -nostdin -nostats -stats_period 5 -progress pipe:1 \
  -i "$BASE_VIDEO" -i "$REPAIRED_CLIP" \
  -filter_complex "
    [0:v]split=2[before][after];
    [before]trim=end_frame=1127,setpts=PTS-STARTPTS[a];
    [1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setpts=PTS-STARTPTS[b];
    [after]trim=start_frame=1133,setpts=PTS-STARTPTS[c];
    [a][b][c]concat=n=3:v=1:a=0,settb=expr=1/30,setpts=N[v]
  " -map '[v]' -an -r 30 -fps_mode cfr \
  -c:v ffv1 -colorspace bt709 -color_primaries bt709 -color_trc bt709 "$WORK_DIR/repaired-base.nut"
```

## 参考音裁剪

```bash
python3 "$SKILL_DIR/scripts/run_mediakit.py" "$WORK_DIR/trim-audio-submit.json" \
  editing trim-audio --audio-url "$VOICE_URL" --start-time 10.2 --end-time 14.7 --format wav
```

起止时间为秒，最多两位小数；终态结果中的音频 URL 用作配音参考。
