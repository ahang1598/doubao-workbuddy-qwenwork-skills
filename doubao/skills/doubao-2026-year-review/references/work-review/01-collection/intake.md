# 目录交接与核算

## 按回执交接

目录只来自本轮已授权的 `im_list_conversations`。宿主保留原始结构化返回，正常情况连续翻页后整批交接。需要分批时传多页，最后一批不足一组也正常提交。禁止逐页落盘、手抄标题、拼造请求或补写结束标识。

### 自动交接

启动回执的 `source=system/trajectory.jsonl` 表示可用本轮自动记录搬运结果。直接执行 `batchCommand`。脚本只读取启动点后的列表调用，按真实编号配对，后续仅处理新增部分。不要自行打开、复制、创建或修复宿主轨迹。

```text
python3 -S scripts/runner.py scripts/pages.py --request WORK/request.json --catalog WORK/catalog.json --from-trajectory --brief
```

### 直接交接工具返回

没有自动记录、自动交接缺页或宿主能直接提供原件时，使用启动回执的 `directInput`，保留 `runId`、`scope` 和 `tool`。把本轮工具返回的原始目录对象按实际调用顺序放进 `pages` 数组，每项是一个完整响应。也兼容已配对的 `request`、`response` 和可选真实 `call_id`。没有请求记录或调用编号时无需补造。不要传裸标题数组、聊天正文、预览、附件、其他用户或其他任务数据。

- `directCommand` 从标准输入接收整批 JSON。输入完毕结束输入流，不把数据写进命令行参数。
- 标准输入不可用时，将同一批一次写入私有 `WORK/directory-input.json`，执行 `directFileCommand`。脚本接收成功后清理该暂存文件。

```text
python3 -S scripts/runner.py scripts/pages.py --request WORK/request.json --catalog WORK/catalog.json --direct --brief
python3 -S scripts/runner.py scripts/pages.py --request WORK/request.json --catalog WORK/catalog.json --direct-file --brief
```

选一种即可。已切到直接交接后不再读取轨迹。新结果也走直接交接，通常只传未交接部分。发现之前的自动批次缺页时，可直接提供从首页起的本轮完整原件，不重取。已有页只恢复，不重复计数。

## 空页与异常页

分页和统计分别处理。保留完整目录返回中的排序、分页和错误状态。明确拒绝访问优先停止。无关字段忽略，坏标题按无标题处理，错误页不当真实零条。能从其他记录核实的日期和编号照常计入。非本人、系统记录和当前会话不用于报告。

## 判断末页

1. 核实年界时按[年度边界](discovery.md#年度边界)处理。排序证据不可靠时不根据旧年份提前结束。
2. 未过可靠年界，过滤空值、已用游标和无效候选。数字 2 与字符串 “2” 可判为同一游标，“002” 仍是独立值。存在唯一新游标就继续。多个真实候选只用已经发生的后续调用消除歧义。
3. 没有新游标时，明确结束、可靠总数或无矛盾的成功短页可以结束。满 50 条且没有结束证据、明确标注还有页却没有游标、确认缺页或只剩循环游标时，按本轮可核实的范围生成简报。不能为探测结束标记再发请求。

## 核算

`WORK/catalog.json` 同时保存本轮目录与进度。完成后自动生成核算结果 `stats.json` 和仅供写作的时间、标题对 `directory.jsonl`。不依赖专用轨迹、逐页存档或单独的恢复文件。仅工具已明确无时区记录为北京时间时，才附加 `--beijing-local`。

收到 `compose` 时按[选材与写作](../../work-review.md#取齐目录再分析)继续，`render_statistics` 走[统计页](../02-analysis/statistics.md#单独统计页)。其余按[回执](interruptions.md)处理。
