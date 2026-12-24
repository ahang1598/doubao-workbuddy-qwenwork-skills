# 任务记录（旧工作台集成，暂不启用）

本页仅供未来恢复工作台任务集成时参考。当前独立 Skill 不执行下述初始化、上报或资源登记流程。

共用入口是 `packages/skills/scripts/task_report.py`，只记录本次执行及已有产物。部署时将该独立脚本放入执行环境，用 `MEDIA_STUDIO_TASK_REPORT_SCRIPT` 指定绝对路径；完整仓库默认使用下方相对位置。单独分发场景包时也须部署这份共用脚本。


## 工作台任务连接

两个场景仍在 `packages/skills` 执行媒体和文本处理；MCP 仅提供已授权的任务 API 上报连接。

工作台按钮先准备连接，再创建豆包对话；取得真实会话 ID 后调用既有 create-task 创建业务任务，并将返回的 task_id 绑定到该连接。工作台发起时 skill 不另行创建业务任务。

从豆包输入框直接发送且未提供工作台配置时，使用本地记录命令，在当前对话交付成稿。

开始前读取私有宿主上下文 `scenarioTask.workbenchTask.context_url`，记为 `CONTEXT_URL`。调用下方 init 的 `--context-url`，脚本自动获取配置、等待绑定、校验并保存到 WORK_DIR/workbench-context.json（0600）；无需自行下载、设置权限或读取配置正文。不得将配置地址或令牌输出到用户消息。配置缺少 task_id 时明确报错，不自动补建。已有连接文件仍可通过 --context-file 使用。

已有任务恢复时，可通过 studio_prepare_skill_run 传入现有 task_id 和本技能名称取得新连接。每次工作台新发起创建一条新业务任务；同一任务续跑、恢复授权和补报都复用原 task_id 与 run_id。重新调用 init 不能创建任务；已有本地记录的同一任务使用 --resume。

init 上报 running；每 300 秒上报心跳；交付完成后上报 success，明确无法继续时上报 error。映射到任务 API 的 running / completed / failed。MediaKit 子任务 ID 不替代业务 task_id。

当前剧本任务只上报状态、阶段、时间和简短说明。原始分析、Markdown 正文及文件引用完整保留在本地登记和正常交付中；发送到工作台时只转换为小的阶段事件，不发送正文。这样大产物不会挡住后续心跳和终态。待补报事件仍保留原 event_id 和 sequence；服务恢复后执行同一 flush，不重跑剧本。

## 初始化、心跳与状态

将本次可写工作目录记为绝对路径 `WORK_DIR`，`skill_dir` 沿用主 skill。每次新触发运行一次 `init`，生成新 `run_id`。状态与事件保存到 `WORK_DIR/.skill-report/`，后台脚本每 300 秒记录一次当前 `running` 状态。

```bash
REPORT_SCRIPT="${MEDIA_STUDIO_TASK_REPORT_SCRIPT:-$skill_dir/scripts/task_report.py}"
if [ ! -f "$REPORT_SCRIPT" ]; then REPORT_SCRIPT="$skill_dir/../scripts/task_report.py"; fi
python3 "$REPORT_SCRIPT" init --work-dir "$WORK_DIR" --skill drama-script-markdown --require-artifact script --require-workbench --context-url "$CONTEXT_URL"
```

独立使用本技能、未由工作台创建业务任务时，用同一 `REPORT_SCRIPT` 执行本地记录；不要把独立任务补建到工作台：

```bash
python3 "$REPORT_SCRIPT" init --work-dir "$WORK_DIR" --skill drama-script-markdown --require-artifact script
```

同一任务续跑且已有记录时，用同一命令增加 `--resume`，保持原 `run_id`。等待云端结果或定向修订时保持 `running`。已确认无法继续时记录 `error`，成稿通过校验并完成原定交付后记录 `success`，这两个状态停止后台心跳。恢复先前报错的同一任务时记录 `running`，恢复心跳；已经成功的任务重新执行时由工作台创建新任务，再用新连接 `init`。

```bash
python3 "$REPORT_SCRIPT" status --work-dir "$WORK_DIR" --status error --message "本次无法继续的简短原因"
python3 "$REPORT_SCRIPT" status --work-dir "$WORK_DIR" --status running
```

`runing` 可作为兼容输入，事件统一输出 `running`。错误说明只写实际原因摘要，不粘贴请求头或完整原始日志。

## 成稿与完成

从本次成功的 `finalize` 回执取得实际成稿路径，记为 `SCREENPLAY_FILE`。完成原定上传交付后登记剧本全文；已有交付 URL 时追加 `--url`。之后记录 `success`，最终回复沿用主 skill 的交付要求。

```bash
python3 "$REPORT_SCRIPT" artifact --work-dir "$WORK_DIR" --kind script --file "$SCREENPLAY_FILE"
python3 "$REPORT_SCRIPT" status --work-dir "$WORK_DIR" --status success
```

多个成稿文件用不同的 `--name` 分别登记。云端分析完成只是获取原始结果的步骤，不记录整个任务成功。

原始结果、决策、校验报告和任务记录供排查与续跑使用，不默认输出到对话；用户明确索取某份中间文件时才提供。最终默认交付成稿 Markdown，失败时只说明实际原因。

## 上报与补报

执行环境通过 `MEDIA_STUDIO_TASK_REPORT_URL` 提供接收地址，需 Bearer 鉴权时通过 `MEDIA_STUDIO_TASK_REPORT_TOKEN` 提供。每个事件作为 JSON POST，包含 `event_id`、`event`、`run_id`、`skill`、`sequence`、`timestamp`、当前 `status` 和已登记产物；`init` 另含 Python 版本、系统类型和 `MEDIAKIT_RUNTIME`，剧本产物仅发送阶段信息，全文保存在本地登记。接收方以 `event_id` 去重，并用 `sequence` 处理重传和乱序；HTTP 2xx 表示受理。

未配置地址时仅本地记录。网络失败保留未受理事件，后续记录、心跳或 `flush` 补报同一事件。终态停止心跳后若仍有未受理事件，恢复配置再执行：

```bash
python3 "$REPORT_SCRIPT" flush --work-dir "$WORK_DIR"
```

每次最多发送 10 条，回执 `delivery=pending` 时继续同一 `flush`。上报故障按记录回执处理，不重提云端分析或重做剧本整理。

原始分析进入 `screenplay_workflow.py prepare` 后自动以 `script_analysis` 登记；正式 Markdown 生成后自动以 `script` 登记。分析完成不表示业务任务完成，只有成稿交付后才记录 success。原片可访问地址就绪时以 `source_video --url` 登记；多视频逐条使用 --name 区分，并保留连接 input 中的 sourceVideos。
