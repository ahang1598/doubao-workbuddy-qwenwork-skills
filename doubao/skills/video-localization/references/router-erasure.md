# Router 观察与擦留判断

素材准备完成后，按本流程处理全部文字候选。原片和拼图只交给 [Router 图片复核](commands.md#router-图片复核)，依据返回的文字结论判断。

## 1. 固定首轮图片理解

首轮提示词固定使用 [router-overview-prompt.txt](router-overview-prompt.txt)：先观察位置、样式、人物/界面/场景关系及跨帧变化，再说明用途、出现时间和擦留建议。执行时由脚本读取文件原文，保持提示词正文不变。

用户明确指定保留或替换的内容，先原样记录到 `WORK_DIR/erasure-instructions.txt`；没有此类要求时无需创建。脚本将其作为单独的任务范围追加，固定提示词正文不变。单条素材的保留例外不写入通用提示词。

加载鉴权后运行：

```bash
python3 -B "$SKILL_DIR/scripts/prepare_erasure.py" observe --work-dir "$WORK_DIR"
```

脚本从原片首帧到末帧均匀选取最多 24 个真实帧时刻，每张全局雪碧图最多 12 格（仅标注时间），按页并发请求 Router，首轮最多两次图片请求。

先取回原进程回执并确认 `observe` 返回 `completed`，再通过固定入口读取原文证据：

```bash
python3 -B "$SKILL_DIR/scripts/prepare_erasure.py" evidence --work-dir "$WORK_DIR"
```

入口只读取本次原文识别证据，核对素材绑定后分页返回 `evidence`。第 0 页包含完整原声 ASR、全部首轮 Router 原始观察（含图格时刻和图片校验值）、素材信息、用户范围及本次 `evidence_sha256`。随后按回执 `next_page` 运行同一命令并追加 `--page <next_page>`，每页返回 25 条原始 OCR（原文、时段和框），直到 `next_page` 为 `null`。收齐上下文和全部 OCR 页后，再一次综合判断全部 ID。所有页保持原顺序和同一证据 hash，不通过截断、筛选或去重缩减判断范围。

直接读取每次命令输出，不重定向再用 `jq` 拆读，不临时编写 Python 解析命令，不用管道接 `head` 截断输出，不另读 `ocr-result.json` 代替证据。未生成或观察进程仍在运行时返回 `waiting`；JSON 损坏时返回结构化 `issue`，保留原文件，不能当作空证据继续判断。OCR ID 为 `ocr-<原始数组下标>`，不排序或重编号；多条 OCR 可能对应同一句，不在此阶段去重。实际逐页提示词保存为 `router-overview-*-prompt.txt`。

`waiting` 时沿同一命令续查原 TaskId，不重新抽帧或提交。输入、识别结果或提示词变化时用新工作目录，保留旧任务记录。

## 2. 综合判断并交付文件

读取 [擦留判断提示词](agent-erasure-prompt.txt)，以 `evidence` 入口返回并已收齐各页的完整原文证据为输入，一次综合全部 OCR。Router 的动作建议不是最终结论，须结合 ASR、文字用途和 OCR 时间/位置纠正图片理解中的误判。

按提示词中的顺序核对语义和文字用途：已确认承载本次 ASR 口播/对白的字幕具有最高擦除优先级，原生来源、短句样式或 Router 保留建议不能推翻该结论；独立姓名、UI 和展示资料须有独立用途依据，不能仅因 ASR 提到同词而擦除。用户指定例外优先，混合文字框和证据不足的目标标为 `uncertain`。所有原始 OCR ID 恰好交付一次。

### 首擦前确认字幕附属表情

用户要求清除字幕附属表情/emoji时，先从首轮观察中找出已看到或疑似带附属图形的字幕（未抽到的字幕不视为已确认没有表情），结合原文、时段及上下文选择对应原始 OCR ID。无表情疑点的普通字幕按常规文字擦除流程处理。

已有 Router 观察明确给出完整图文边界时，直接沿用该证据；否则在首擦前集中运行：

```bash
python3 -B "$SKILL_DIR/scripts/recheck_ocr.py" --work-dir "$WORK_DIR" \
  --caption-attachments --ocr-ids ocr-3 ocr-9 ocr-12
```

脚本读取所选原始记录，在各 OCR 时段中点取最近真实帧，截取上下各带 55 像素、保留完整画宽的字幕横条，画出该 ID 的 OCR 红框。每页最多 7 项、最多并发 3 页，按页调用 [字幕附属图形提示词](router-caption-attachments-prompt.txt)。同一句拆成多个 OCR 项时，Router 看整条字幕的图文关系，每个 ID 仍独立绑定；不按重复文字盲目合并时段。

Router 返回整张拼图归一化坐标；`input.json` 保存每行图像区域、原片裁剪区域和原始 ID。脚本校验 ID、行号、非空依据、有限坐标、所在图行、图文框包含关系及与目标 OCR 的交集，再映射为原片像素框。`observations_file` 中的 `visible_bbox` 是完整图文框与原 OCR 框的并集，只是建议，不自动写入正式计划。缺字段、嵌套框、跨行、未知 ID、边界矛盾等记录为 `uncertain`；不能通过换算猜测坐标或默认补成 `none`。续跑复用同一组 ID 的配图、提示词和 TaskId。

结合完整 ASR/OCR、首查与本次观察确认属于同一后期字幕层后，将有效 `visible_bbox` 原样复制到 `erasure-observations.json` 对应 ID，并写可见依据，首擦使用完整图文框走 Text。原生服饰/场景图案保留。边界或图层关系仍不清时，不采纳可疑扩框，保留复核回执的 `uncertain` 供交接；已确认承载口播的字幕仍按 ASR 优先规则判 `erase`，不能因表情边界不清而改判为姓名或保留。单帧框合法不等于覆盖整个时段，不把代表帧建议推广到已知移动或变化的范围。

首擦后复用现有验收兜底。

### 完成全量擦留判断

按提示词格式写入 `erasure-agent-decisions.json`。证据不足保留 `uncertain` 并说明缺项；需要消除疑点时，只选择证据文件中的原始 OCR ID，调用包内局部复核入口，不手写 ID 与文字、时间、坐标的配对清单或抽帧脚本：

```bash
python3 -B "$SKILL_DIR/scripts/recheck_ocr.py" --work-dir "$WORK_DIR" --ocr-ids ocr-5 ocr-14
```

脚本从本次原始证据直接读取所选记录，在 OCR 时段中点选最近真实帧，按原框上下各带 55 像素、保留整幅画宽生成横条拼图，每页最多 12 项，按页集中请求 Router。`input.json` 保存原始记录与图行映射；`observations_file` 中每项包含原始 ID、文字、时段、坐标、实际抽帧时刻和 Router 建议。直接按这些原始 ID 综合判断，在最终 `reason` 中引用对应观察，不重新编号或手工重建对应关系。`waiting` 时沿同一工作目录与 ID 续查。

```bash
python3 -B "$SKILL_DIR/scripts/prepare_erasure.py" validate --work-dir "$WORK_DIR"
```

脚本校验证据与当前素材和识别结果一致，检查 hash、全量 ID、擦除用途和非空 `reason`。需重建的 OCR ID 必须在同一份判断文件的 `screen_texts` 中各关联一次，且显示时段覆盖关联的原片观测。字段或关联有误时，按回执修正判断文件再校验。

通过后脚本生成后续擦除入口需要的 `ocr-routing.json`、`erasure-decisions.json`，并在 `erasure-router.json` 保存已校验的 `screen_texts`，供翻译脚本直接读取。`uncertain` 保留在 `classification_unresolved` 中交接。

确认连续移动的文字水印时，根据 Router 跨帧观察与 OCR 位置，将同一近似直线轨迹的 `text`、`ocr_ids`、`reason` 写入 `moving-watermarks.json` 数组；每组至少两条不同时刻完整识别的记录，且所有成员最终均为 `erase`。没有确认轨迹时无需创建。脚本校验后按[相邻 OCR 分组](erasure.md#动态字幕与时刻观测)计算轨迹分段，不通过自动轨迹提议改判擦留。独立图形水印沿用[图形擦除流程](icon-erasure.md)。

## 3. 脚本执行擦除、验收与补擦

同片已有确认的 `icon-plan.json` 和遮罩时，走 [Text 与图形 Logo 并行入口](commands.md#text-与图形-logo-并行擦除)；仅有文字目标时走[文字擦除入口](commands.md#生成正式计划并提交)，并行准备译文、配音和字幕样式。入口只读取已确认的擦留判断，不重新运行分类 Router。

普通目标按[默认时间范围](erasure.md#默认时间范围)扩展时段，已确认移动水印用轨迹分段；存在明确越框可见依据时记录[边框修正](erasure.md#画面观察)。脚本按分片队列完成首擦、合并、Router 裁图验收与[补擦分流](erasure.md#擦除验收)。

沿同一工作目录和参数恢复已有 TaskId，不修改已提交的计划或擦留记录。完成后按[擦除结果交接](erasure.md#擦除结果交接)使用脚本选择的 `output`。判断通过不等于擦除画质通过。
