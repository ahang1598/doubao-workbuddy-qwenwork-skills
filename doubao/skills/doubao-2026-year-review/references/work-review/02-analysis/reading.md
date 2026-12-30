# 本轮目录浏览

## 在本地分块核对标题

仅用于已获本人回顾授权的同一轮写作。可以直接遍历本轮私有的 `directory.jsonl`。长目录可以用下列命令逐段查看，不请求任何远端工具。按日期升序处理返回的 `records`，每项只有创建时间和标题。将数字 0 换成实际返回的 `nextOffset` 继续，直到 `complete=true`。跨块核对前一块末条和后一块首条的时间差。若需复核最高日的提问，另从 0 开始加 `--peak-day`，依照返回的偏移继续。结果包含所有并列最高日期的标题，按日期分别核对，不混写。单独统计不能调用此功能。

```text
python3 -S scripts/runner.py scripts/catalog.py --request WORK/request.json --work WORK --window 0
```

读取的是核算后的本地文件。脚本 `scripts/reading.py` 核对范围及摘要，既不连接账号，也不读取任何消息、摘要或附件。验证失败时停止使用这批结果，回到[中断处理](../01-collection/interruptions.md)。
