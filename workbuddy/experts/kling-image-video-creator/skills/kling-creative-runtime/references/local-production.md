# 本地项目与后期交付

仅在用户要求实际制作、多镜头版本修改或跨会话续作时使用。纯文案讨论无需建项目。需要 Python 3.11+；后期另需本机 FFmpeg / ffprobe，烧字幕需 subtitles 滤镜。脚本不连接网络、不生成图像/视频，不是新增 MCP。宿主不能执行本地脚本时，交付项目清单和待执行时间线，明确未装配。

## 项目保存与恢复

优先把台账放在宿主当前已授权工作空间内的固定项目子目录，恢复沿用原路径；不为提速关闭宿主文件权限或排他锁。目录已有内容但台账缺失时先恢复，不能用 prepare 重初始化。

简单任务先按入口的最短路径执行，无需逐项读取下面的后期说明。能力、额度与授权核对后可将初始化/恢复、独立输入登记与占位合为一次事务：

```bash
python3 scripts/project.py --project /path/to/project prepare attempt-1 --step work-v1 --tool ACTUAL_TOOL --authorization '当前用户授权范围' --input ref-1 image /path/to/reference.png
python3 scripts/project.py --project /path/to/project receipt attempt-1 --task-id REAL_ID --status submitted
```

无参考时省略 --input；多个独立参考重复 --input ID KIND FILE。已有素材用 --inputs ID，prepare 不清除其验收和依赖，也不替换同ID的不同内容。新版本或依赖关系变化仍显式 add/--depends-on。原 init/add/reserve 命令继续可用，prepare 直接调用原 reserve 的占位规则，不自行提交远端。不能因 prepare 返回未知占位就重跑它。

从本 Skill 的目录运行下列命令（把项目路径换成真实路径，参数独立引用）：

```bash
python3 scripts/project.py --project /path/to/project init
python3 scripts/project.py --project /path/to/project show
python3 scripts/project.py --project /path/to/project add shot-01 /path/to/clip.mp4 --kind video
```

`project.json` 默认保存产物、依赖、真实任务回执和验收，`history/` 保留此前版本，`assets/` 保存内容指纹副本。项目已存在时读取 show，不重新 init。分镜、参考图、音轨、时间线也作为产物登记；后续产物用 `--depends-on` 指向直接依赖。源内容改变后重登记，递归失效下游，不影响无关镜头。历史快照用于比较和恢复信息，不直接覆盖当前提交账本；恢复旧素材应重新 add，保留所有真实远端提交记录。

实际生成前，用 `reserve KEY --step STEP --tool NAME --inputs ID ... --authorization '用户授权范围摘要'` 原子占位。STEP 是当前产物版本的稳定逻辑步骤，恢复会话或换提交键不得更换它。只有占位成功后，才由 Agent 调用当前真实连接器；脚本不会代为调用。收到回执后执行 `receipt KEY --task-id REAL_ID --status submitted|ready|failed`。相同 KEY 或同 STEP 的 unknown、submitted、ready 记录都会阻止重复预留；成功步骤直接复用。

失败重试使用新 KEY、相同 STEP、`--retry-of 最近失败的KEY` 和新的用户授权摘要；原失败记录与任务号保留，不复用此前摘要或旧确认自动重试。已成功结果的明确新变体使用新的产物版本与步骤，不能以改步骤号绕过未知任务或重试授权。旧项目没有 step 字段的记录按原 KEY 识别步骤；旧 reserve 命令须补充 `--step`，否则停止而不提交。

崩溃或响应丢失的预留保持 unknown，先查询已知原任务；没有任务ID时不能凭本地记录认定远端没有扣费，也不能新建项目或换键重放。它是本地防重保护，不是服务端幂等保证，授权摘要的真实性仍由 Agent 对照用户消息核实。

并发写入采用排他锁。锁已存在时停止；只有人工确认无写进程且核对最后完整状态后才能清理残留锁。脚本不自动删除疑似旧锁。

## 输入时间线

先探测真实媒体时长，时间码来自实际素材或已确认的对齐记录，不从脚本估算后声称已完成语音对齐。例：

```json
{
  "width": 720, "height": 1280, "fps": 30,
  "font": "Arial",
  "shots": [
    {"file": "clip-a.mp4", "in": 0, "out": 2, "keep_audio": true},
    {"file": "clip-b.mp4", "in": 1, "out": 3, "keep_audio": true}
  ],
  "audio": [{"file": "user-music.wav", "start": 0, "in": 0, "gain": 0.15}],
  "captions": [{"start": 0.2, "end": 1.8, "text": "用户确认的字幕"}]
}
```

路径相对于时间线文件。只接受真实本地素材，远端结果先通过宿主允许的路径保存；脚本不下载URL。默认保留片段原声，无原声时补静音轨；明确替换原声时才设 keep_audio=false。要求最终无音轨时在时间线顶层设置 `"mute": true`，不得同时配置外加 audio；导出必须验证没有音频流。外加音轨按 start 延迟、in 裁去前端、gain 调整；不自动循环音乐或创建配音。检查字幕字体实际覆盖目标语言；字体缺字、字幕遮挡等必须看抽帧，成功退出不证明文字正确。

```bash
python3 scripts/render_video.py /path/to/timeline.json /path/to/final-v1.mp4
```

当前实现支持硬切、裁剪、按目标画幅等比留边、显式音轨混合、字幕烧入和MP4导出；不承诺自动配音、语音识别、智能踩点、复杂转场或生成式局部编辑。时长向下取整到输出帧边界。输入越界、缺媒体、无字幕滤镜或已有同名输出时拒绝，不覆盖源文件。

## 交付及定向修改

产出 `.mp4`、`.delivery.json` 技术证据和 `.frames/` 抽帧目录。切点记录 cut_times，抽样包含切点前一帧、切点帧与后一帧，核对独立镜头两侧的身份、持物、开合及空间关系；再检查开头、字幕窗口、结尾，播放并听检旁白/音乐及原声。抽帧不能称为逐帧或完整播放验收，单机位的动作阶段不能替代独立镜头衔接验收。自动探测只能证明流、尺寸和时长等技术项；脚本固定标记 rendered_not_creatively_reviewed。

把时间线 add 为 timeline；把输出 add 为 assembly 并依赖时间线及镜头/音轨/字幕等真实输入。对各依赖及最终输出执行 `review ID --result passed|failed --evidence '实际检查结论与时间点'`；没有实际看/听过时不填 passed。`deliver ID` 只允许已接受的assembly及其已接受依赖，没有未决任务或待办。原版本保留，修改字幕只更新字幕/时间线并输出 final-v2，不再提交已完成的远端生成。

用户决定阻塞交付时用 `pending "待决定事项"` 记录，收到明确答复后用 `resolve "待决定事项" --evidence "答复摘要"` 解除；不把等待时间当授权。
