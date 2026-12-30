"""将飞书消息 JSON 转为 UTF-8 文本，每条一行，无需联网或安装第三方库。

以下示例使用 python3（Windows 可用 py -3 或解释器完整路径）：
python3 scripts/im_messages_to_text.py messages.json -o today_msgs.txt
lark-cli im +chat-messages-list --chat-id oc_xxx --format json | python3 scripts/im_messages_to_text.py

输入为完整 JSON 或 NDJSON（文件或标准输入）。可直接传入带 Exit code 0、
citation 或 reactions 已知告警的完整 Bash_*.txt。勿传截断预览、表格、
Markdown 或 -o 生成的逐行文本。

默认按北京时间升序，保留同一时间的输入顺序。正文保留 CLI 已渲染的标签，
换行合并为空格。仅解析输入中已有的消息，不追查下一页、联系人或附件。
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys

TZ = dt.timezone(dt.timedelta(hours=8))
BREAKS = re.compile(r"(?:[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]+[ \t]*)+")
AT_KEY = re.compile(r"@_user_\d+|@_all\b")
TOOL_WARNINGS = {
    "warning: citation meta report failed": "引用元数据上报失败，请核对原响应中的 citations。",
    "warning: reactions_partial_failed": "部分消息的表情获取失败，表情数据可能不完整。",
}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def line(value):
    return BREAKS.sub(" ", str(value)).strip()


def timestamp(value):
    s = str(value).strip()
    if s.isdigit():
        n = int(s)
        return dt.datetime.fromtimestamp(n / 1000 if n >= 10**11 else n, TZ)
    stamp = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return stamp.astimezone(TZ) if stamp.tzinfo else stamp.replace(tzinfo=TZ)


def sender(m):
    who = m.get("sender") or {}
    if isinstance(who, str):
        return who
    names = who.get("sender_i18n_names") or {}
    if not isinstance(names, dict):
        names = {}
    return (who.get("name") or who.get("sender_name") or m.get("sender_name")
            or names.get("zh_cn") or names.get("zh_cn_name") or names.get("en_us")
            or who.get("id") or who.get("open_id") or m.get("sender_id")
            or ("系统" if m.get("msg_type") == "system" else "未知发送者"))


def part(node, people):
    """把原生 post 节点转成文本，保留链接、提及和媒体标记。"""
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return compact(node)
    tag = node.get("tag")
    if tag == "at":
        key = node.get("user_id", "")
        name = node.get("user_name") or people.get(key) or ("所有人" if key == "all" else key)
        return "@" + str(name).lstrip("@")
    if tag == "a":
        url, text = node.get("href", ""), node.get("text", "")
        return f"[{text}]({url})" if text and url and text != url else str(text or url)
    if tag == "img":
        return f"![Image]({node.get('image_key', '')})"
    if tag == "emotion":
        return f"[{node.get('emoji_type', '表情')}]"
    if tag == "hr":
        return "---"
    if node.get("file_key"):
        return media(tag or "file", node)
    for field in ("text", "content"):
        if isinstance(node.get(field), str):
            return node[field]
    return compact(node)


def media(kind, obj):
    key = obj.get("image_key") if kind == "image" else obj.get("file_key")
    if kind == "image" and key:
        return f"[Image: {key}]"
    label = obj.get("file_name") or obj.get("name")
    if label or key:
        return "[" + ": ".join(str(v) for v in (kind, label, key) if v) + "]"
    return compact(obj)


def raw_content(kind, obj, people):
    if isinstance(obj, str):
        return obj
    if not isinstance(obj, dict):
        return compact(obj)
    if kind == "post":
        if "content" not in obj:
            langs = [v for v in obj.values() if isinstance(v, dict) and "content" in v]
            obj = obj.get("zh_cn") or (langs[0] if langs else obj)
        if isinstance(obj, dict) and isinstance(obj.get("content"), list):
            parts = [str(obj.get("title") or "")]
            for row in obj["content"]:
                nodes = row if isinstance(row, list) else [row]
                parts.append("".join(part(node, people) for node in nodes))
            parts.extend(part(f, people) for f in obj.get("files") or [])
            return " ".join(filter(None, parts))
    if isinstance(obj.get("text"), str):
        return obj["text"]
    if kind == "sticker":
        return "[Sticker]"
    if kind == "image" or obj.get("file_key"):
        return media(kind, obj)
    # 未知结构用紧凑 JSON 保留，避免丢掉消息里的字段。
    return compact(obj)


def content(m):
    if m.get("deleted") in (True, "true"):
        return "[已撤回]"
    kind = m.get("msg_type") or m.get("message_type") or "消息"
    people = {k: item["name"] for item in m.get("mentions") or []
              if isinstance(item, dict) and item.get("name")
              for k in (item.get("key"), item.get("id")) if isinstance(k, str)}
    value = m.get("content")
    if value is None:
        body = m.get("body") or {}
        value = body.get("content") if isinstance(body, dict) else body
        # 只有原生 body.content 是序列化的消息体。CLI 的 content 可以是用户粘贴的 JSON 原文。
        if isinstance(value, str) and value.lstrip().startswith(("{", "[")):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                pass
    if value is None:
        return f"[{kind}]"
    text = raw_content(kind, value, people)
    if people:
        def mention(match):
            key = match.group()
            return "@" + str(people[key]).lstrip("@") if key in people else key
        text = AT_KEY.sub(mention, text)
    return line(text) or f"[{kind}]"


def unpack(obj, warnings):
    """接受 CLI、原生接口、单条消息、消息数组或分页结果数组。"""
    if isinstance(obj, list):
        for item in obj:
            yield from unpack(item, warnings)
        return
    if not isinstance(obj, dict):
        raise ValueError("消息或响应必须是 JSON 对象")
    if "create_time" in obj and any(k in obj for k in ("content", "body", "msg_type", "deleted")):
        yield obj
        return
    if obj.get("ok") is False or obj.get("code") not in (None, 0, "0"):
        raise ValueError("上游接口返回错误，请先检查原始响应（code=%s）" % obj.get("code", "unknown"))
    meta = obj.get("meta") or {}
    if obj.get("has_more") or (meta.get("pagination") or {}).get("complete") is False:
        warnings.add("输入标记仍有后续分页，请检查是否已取全。")
    for key in ("messages", "items", "data"):
        if key in obj:
            value = obj[key]
            if value is None and key != "data" and obj.get("total") == 0:
                return
            yield from unpack(value, warnings)
            return
    raise ValueError("无法识别消息结构，请提供含 create_time 的消息或 messages / items 列表")


def unwrap_output(text, warnings):
    """只移除首尾的已知独立行。告警本身可能带 JSON，不能按第一个花括号切割。"""
    def is_wrapper(raw):
        value = raw.strip(" \t\r\ufeff")
        if not value:
            return True
        status = re.fullmatch(r"Exit code (-?[0-9]+)", value)
        if status:
            if status[1] != "0":
                raise ValueError(f"上游命令失败（{value}），请检查 stderr")
            return True
        for label, notice in TOOL_WARNINGS.items():
            if value == label or value.startswith(label + ":"):
                warnings.add(notice)
                return True
        return False

    # 只检查边界行，避免把 --page-all 的整个响应拆成行。
    start, end = 0, len(text)
    while start < end:
        stop = text.find("\n", start)
        if stop < 0:
            stop = end
        if not is_wrapper(text[start:stop]):
            break
        start = stop + 1
    while start < end:
        last = text.rfind("\n", start, end)
        if last < 0 or not is_wrapper(text[last + 1:end]):
            break
        end = last
    if start >= end:
        raise ValueError("未找到消息 JSON，请检查上游命令是否成功")
    return text[start:end].strip("\ufeff \t\r")


def records(text, warnings):
    text = unwrap_output(text, warnings)
    if not text.startswith(("{", "[")):
        raise ValueError(
            "输入含未知前缀或不是消息 JSON。请用 `lark-cli ... --format json > messages.json` "
            "保存完整 stdout，勿传表格、Markdown 预览或已转换的逐行文本。"
        )
    try:
        doc = json.loads(text)
    except json.JSONDecodeError as exc:
        if exc.msg != "Extra data":
            raise ValueError(
                "JSON 解析失败（%s，位置 %s），常见原因是混入未知日志、"
                "未转义控制字符或内容被截断。请重新用 `--format json > messages.json` "
                "生成完整 JSON，不要把逐行文本或截断预览作为输入。" % (exc.msg, exc.pos)
            ) from exc
        for n, raw in enumerate(text.split("\n"), 1):
            if raw.strip():
                try:
                    yield from unpack(json.loads(raw), warnings)
                except ValueError as err:
                    raise ValueError(f"第 {n} 行：{err}") from err
    else:
        yield from unpack(doc, warnings)


def with_replies(messages, warnings):
    ids = {m.get("message_id") for m in messages}
    for message in messages:
        yield message
        if message.get("thread_has_more") or message.get("thread_replies_error"):
            warnings.add("部分话题回复不完整，请检查原始消息。")
        for reply in unpack(message.get("thread_replies") or [], warnings):
            mid = reply.get("message_id")
            if mid and mid in ids:
                continue
            ids.add(mid)
            yield reply


def render(text, order="asc", include_replies=False, with_id=False):
    warnings = set()
    messages = records(text, warnings)
    if include_replies:
        messages = with_replies(list(messages), warnings)
    rows = []
    for i, msg in enumerate(messages, 1):
        try:
            stamp = timestamp(msg["create_time"])
            name = line(sender(msg))
            body = content(msg)
        except (AttributeError, KeyError, ValueError, TypeError, OverflowError, OSError) as exc:
            raise ValueError(f"第 {i} 条消息的时间、发送者或正文格式异常") from exc
        mid = msg.get("message_id")
        prefix = f" [{line(mid)}]" if with_id and mid else ""
        rows.append((stamp, f"[{stamp:%Y-%m-%d %H:%M}]{prefix} {name}: {body}\n"))
    if order != "input":
        rows.sort(key=lambda row: row[0], reverse=order == "desc")
    return "".join(row[1] for row in rows), warnings


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input", type=Path, nargs="?", help="JSON 或 NDJSON 文件，默认从标准输入读取")
    p.add_argument("-o", "--output", type=Path, help="写入 UTF-8 文本文件，默认写到标准输出")
    p.add_argument("--order", choices=("asc", "desc", "input"), default="asc", help="升序（默认）、降序或保持输入顺序")
    p.add_argument("--include-replies", action="store_true", help="包含已有的 thread_replies，并按 ID 排除重复回复")
    p.add_argument("--with-id", action="store_true", help="时间后标注消息 ID，方便回查原始 JSON")
    args = p.parse_args()
    src = None if args.input == Path("-") else args.input
    dst = None if args.output == Path("-") else args.output
    try:
        if src and dst and dst.exists() and src.samefile(dst):
            raise ValueError("输出路径不能与输入文件相同")
        data = src.read_bytes() if src else sys.stdin.buffer.read()
        result, warnings = render(data.decode("utf-8"), args.order, args.include_replies, args.with_id)
        result = result.encode("utf-8")
        if dst:
            dst.write_bytes(result)
        else:
            sys.stdout.buffer.write(result)
        for warning in sorted(warnings):
            print("提示：" + warning, file=sys.stderr)
    except (OSError, ValueError, RecursionError, AttributeError, TypeError) as exc:
        p.exit(2, f"转换失败：{exc}\n")


if __name__ == "__main__":
    main()
