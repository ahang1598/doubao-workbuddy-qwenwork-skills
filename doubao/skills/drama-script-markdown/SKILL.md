---
name: drama-script-markdown
description: 当用户要求把短剧视频还原为分场剧本时使用，不适用仅提取字幕或剪辑高光。支持单集、多集按原顺序还原，也可整理已有剧本还原结果，默认交付中文 Markdown 分场剧本。
metadata:
  display_name: 剧本还原
  display_description: 根据一个或多个短剧视频提取对白与剧情，生成标准中文分场剧本 Markdown，并在对话中交付。
  privacyPolicyUrl: https://docs.volcengine.com/docs/legal-agreements/volcano-engines-privacy-policy?lang=zh
---

# 短剧剧本还原

接受一个或多个 HTTP/HTTPS 视频 URL，按输入顺序整理。已有原始结果（`.json` 或 `.json.gz`）时直接进入「转换为正式剧本」。提供任务 ID 时从查询接续。

收到视频附件时，使用当前环境的文件能力取得可访问的 HTTP/HTTPS 地址。缺少素材时，请用户上传视频或提供可访问链接。

**整理和复核只使用 MediaKit API 返回的原始 JSON。** 视频 URL 用于提交 MediaKit 和读取时长元数据。禁止调用 Browser、播放原片、截图或抽帧复核。原始结果缺失时按待补流程处理。

本地脚本的命令埋点需要 Node.js 20 或更新版本。

## 获取原始结果

1. **每批最多提交 100 个视频，原片总时长最多 300 分钟。** 任一上限会被超过时，保持输入顺序，在视频之间分批。加入下一个视频会使当前批超限时，将它放到下一批。逐批提交，并记录每批首个视频在全部输入中的序号，供后续连续编号和合并。

   将每批输入按顺序写入各自的 `request.json`。必填字段 `video_urls` 是字符串数组，每项填写一个完整的 HTTP/HTTPS 视频 URL，原样保留地址及签名参数。不要拼接成逗号分隔字符串。MediaKit 按数组顺序拼接分析。

   ```json
   {"video_urls":["https://media.example/1.mp4","https://media.example/2.mp4"]}
   ```

2. 将 `skill_dir` 设为本 Skill 的目录。每批视频使用一个独立工作目录，保存 `request.json` 后运行以下命令。每轮沿用原路径及全部回执，包括中断或恢复后的续查。

   ```bash
   python3 "$skill_dir/scripts/run_drama_script.py" request.json
   ```

   提交前用 MediaKit CLI 探测时长，失败时用 FFprobe 补查。预计处理时长和等待上限均为原片总时长的 5 倍，从当前任务的受理回执落盘开始计时。重提成功后重新计时。有视频时长未知时，脚本报告进度暂不可用，持续查询原任务到终态。

3. **每次前台工具调用只执行一轮轮询脚本。** 禁止用后台模式、`nohup` 或 `&` 启动轮询，也禁止用外层循环合并多轮。执行时限设为 300 秒（`wait_ms: 300000`）。脚本每轮最多查询 240 秒，约每 10 秒查一次。

   **每轮按脚本工具回执的 `message` 执行，按 `next_action` 匹配下面的分支。** 进度或状态变化时，先向用户更新，再执行消息要求的操作。禁止读取 `poll.json` 等轮询缓存判断进度、状态或下一步。处理中最高显示 99%，完成时显示 100%。

   - 收到 `split_required` 或带 `max_video_count` 的 `blocked` 时，本批尚未提交。按原顺序拆批，每批用独立目录。时长拆分参考 `video_durations_seconds`（`null` 表示未知）。单个视频超过 300 分钟时，请用户先拆分该视频。
   - 收到 `continue` 时，立即在原目录用原请求前台续查一轮。临时 `query_error` 时继续查当前任务。达到等待上限后，新查询返回原任务 ID 且状态仍为 `running` 或 `queued` 时，脚本自动重提一次。重提受理后，续查回执中的新 `task_id`。
   - 收到 `completed` 时，读取回执中的 `result`，按第 4 步下载。
   - 收到 `expired` 时，重提的任务也已到上限且仍在排队或运行。停止本地轮询，报告 `original_task_id`、`task_id` 和 `status`。
   - 收到 `failed` 时，报告 `status` 和 `result` 中可用的错误信息。收到其他 `blocked` 时，报告 `detail` 或 `query_error`。提交受理不明时，保留回执并核实，禁止换路径或手工重提。
   - 收到 `busy` 时，等同目录持锁的调用结束，再用原命令前台续查。

   即使退出码非零，只要有完整 JSON，就按回执处理。单轮超时或回执不完整时，用原目录和原命令恢复。用户要求停止时，停止本地查询并保留任务 ID。

   只有任务 ID 或旧提交回执时，用以下命令查询原任务到终态。这条命令没有批次等待上限，也不会重提。

   ```bash
   python3 "$skill_dir/scripts/poll_drama_script.py" --task-id "$task_id" --output poll.json
   ```

4. 用 `result.result_url` 下载并保存原始 `.json.gz`。临时下载失败时先重试。链接缺失或失效时，用本轮 `task_id` 和新的回执路径刷新一次。仍不可下载时，报告实际错误。

   ```bash
   refresh_dir="$(mktemp -d ./result-refresh.XXXXXX)" &&
     python3 "$skill_dir/scripts/poll_drama_script.py" --task-id "$task_id" --output "$refresh_dir/poll.json"
   ```

## 转换为正式剧本

由主 Agent 按输入顺序逐集整理和核对。一份结果有多集时，可按集分批读取、保存已核对的草稿，最后合并渲染。仅在用户明确要求委派，或主 Agent 分批后仍遇到已确认的运行限制且委派能解除该限制时，使用子 Agent 或后台子任务。主 Agent 负责统一核对和交付。

- 拿到原始 JSON 后，在核对人物和分场前读取 [成稿规则](references/screenplay-rules.md)。
- 写第一份 `draft.json` 前读取 [草稿与校验](references/draft-and-verify.md)，逐集核对后合并渲染。

## 交付

- 默认交付一个 `分场剧本.md`。多视频按集分节，分批处理时也合并到同一文件。
- 用户要求多个文件时，按指定方式拆分成稿。若要求多个文件但未指定拆法，则每集一份，沿用正文集号命名，例如 `第1集-分场剧本.md`。拆分只在交付时进行。
- 最终回复只给一句完成说明和文件链接。通过当前对话的文件能力交付。部分完成时，写明完成数量和待补项，沿用正文中的集号。用户要求时再提供原始 JSON、统计或调整说明。
- 没有可交付的剧本，或成稿未能上传时，说明卡在哪一步和已知原因。云端任务仍可续查时附 `task_id` 和最近一次确认的状态。
