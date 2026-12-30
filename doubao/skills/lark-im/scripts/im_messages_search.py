#!/usr/bin/env python
"""封装 lark-cli im +messages-search，捕获输出并在超长时落盘。仅依赖 Python 标准库。

从用户可写任务目录运行：
python "/绝对路径/lark-im/scripts/im_messages_search.py" --chat-id oc_xxx --search-mode semantic --query "关键词"

LIMIT 按 Python 字符数计；>= LIMIT 时将完整原始 stdout 保存至当前工作目录下的相对目录，
并在 stdout 输出单个合法 JSON（与原始 CLI 保持一致的 data.messages / content 结构，顶层附 truncated、raw_output_path 与 note）。
除 --limit、--output-dir 外，其余参数原样透传给 lark-cli im +messages-search。
multi_modal 如果只是外部工具的包装，不会出现在子进程输出中；两种格式均支持。
"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

LIMIT = 12000  # 按实际沙箱限制设定，可按需通过 --limit 覆盖。
CONTENT_LIMIT = 200
STDERR_INLINE_LIMIT = 4000
CLI_ARGS = ["im", "+messages-search"]
WARNING_LINE_RE = re.compile(r"^warning:[^\n]*(?:\n|$)", re.IGNORECASE)

MESSAGE_KEEP_FIELDS = (
    "message_id",
    "msg_type",
    "create_time",
    "update_time",
    "updated",
    "deleted",
    "chat_id",
    "chat_name",
    "chat_type",
    "chat_partner",
    "thread_id",
    "reply_to",
    "message_app_link",
    "_citation",
)
DATA_META_FIELDS = (
    "total",
    "has_more",
    "page_token",
    "notice",
    "partial_error",
    "missing_message_ids",
    "stopped_at_page_limit",
)


class CliNotFoundError(RuntimeError):
    """lark-cli 不在 PATH 中。"""


def execute_cli(passthrough_args):
    cli_path = shutil.which("lark-cli")
    if cli_path is None:
        raise CliNotFoundError("未找到 lark-cli，请确认已安装并加入 PATH。")
    cli_args = [*CLI_ARGS, *passthrough_args]
    # 直接调用可执行程序，并分离 stdout 与 stderr：
    # 1. 避免原始大输出先进入外部工具的显示/截断/挂后台环节；
    # 2. 避免 citation meta warning 等 stderr 日志污染落盘 JSON 文件。
    return subprocess.run(
        [cli_path, *cli_args],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def strip_known_prefixes(text):
    text = text.lstrip("\ufeff \t\r\n")
    if text.startswith("Exit code "):
        _, _, text = text.partition("\n")
        text = text.lstrip()
    while True:
        match = WARNING_LINE_RE.match(text)
        if not match:
            break
        text = text[match.end():].lstrip()
    return text


def decode_json(text):
    text = strip_known_prefixes(text)
    if not text:
        raise ValueError("返回内容为空")
    value, end = json.JSONDecoder().raw_decode(text)
    suffix = text[end:].strip()
    if suffix and not re.fullmatch(r"Exit code -?\d+", suffix):
        raise ValueError("JSON 后存在无法识别的内容")
    if not isinstance(value, dict):
        raise ValueError("返回结果不是 JSON 对象")
    return value


def parse_result(cli_raw_result):
    result = decode_json(cli_raw_result)
    if result.get("type") != "multi_modal":
        return result, False
    candidates = []
    for part in result.get("multi_modal", []):
        try:
            content = part["ContentType"]["Text"]["content"]
            candidate = decode_json(content)
            if "ok" in candidate or "data" in candidate:
                candidates.append(candidate)
        except (KeyError, TypeError, ValueError):
            continue
    if len(candidates) != 1:
        raise ValueError("multi_modal 中未找到唯一的 CLI JSON 结果")
    return candidates[0], True


def summarize_sender(sender):
    if not isinstance(sender, dict):
        return sender
    compact = {
        key: sender[key]
        for key in ("id", "name", "open_bot_id")
        if key in sender
    }
    return compact if compact else sender


def truncate_content(raw_content):
    if isinstance(raw_content, str):
        text = raw_content
    else:
        text = json.dumps(raw_content, ensure_ascii=False)
    truncated = len(text) > CONTENT_LIMIT * 2 + 12
    if truncated:
        return text[:CONTENT_LIMIT] + "...[omit]..." + text[-CONTENT_LIMIT:], True
    return text, False


def summarize(result, limit, save_path, wrapped):
    if result.get("ok") is False:
        raise ValueError("CLI 返回 ok=false，请查看原始文件中的 error")
    if result.get("ok") is not True:
        raise ValueError("返回结果缺少 ok=true，请查看原始文件")
    data = result.get("data")
    if not isinstance(data, dict):
        raise ValueError("缺少 data 对象")
    messages = data.get("messages")
    if not isinstance(messages, list):
        raise ValueError("data 中缺少 messages 数组")

    data_summary = {}
    for field in DATA_META_FIELDS:
        if field in data:
            data_summary[field] = data[field]
    data_summary["message_count"] = len(messages)

    payload = {
        "ok": True,
        "truncated": True,
        "raw_output_path": save_path,
        "note": "",
    }
    if "identity" in result:
        payload["identity"] = result["identity"]
    payload["data"] = data_summary
    if isinstance(result.get("meta"), dict):
        payload["meta"] = result["meta"]
    if isinstance(result.get("citations"), list):
        payload["citations_count"] = len(result["citations"])

    # 为消息预览预留安全上限，避免简略输出自身再次触发外部工具截断。
    msg_budget = max(2500, int(limit * 0.80))
    used_chars = len(json.dumps(payload, ensure_ascii=False, indent=2)) + 300
    shown_messages = []

    for msg in messages:
        if not isinstance(msg, dict):
            raise ValueError("data.messages 中存在非对象元素")
        item = {
            field: msg[field]
            for field in MESSAGE_KEEP_FIELDS
            if field in msg
        }
        if "sender" in msg:
            item["sender"] = summarize_sender(msg["sender"])
        if "content" in msg:
            content_preview, truncated = truncate_content(msg["content"])
            item["content"] = content_preview
            item["content_truncated"] = truncated
        if isinstance(msg.get("context_messages"), list):
            item["context_messages_count"] = len(msg["context_messages"])

        item_size = len(json.dumps(item, ensure_ascii=False, indent=2)) + 4
        if shown_messages and used_chars + item_size > msg_budget:
            break
        shown_messages.append(item)
        used_chars += item_size

    data_summary["messages"] = shown_messages
    omitted = len(messages) - len(shown_messages)
    if omitted > 0:
        data_summary["preview_messages_omitted"] = omitted
    payload["note"] = build_note(save_path, len(shown_messages), len(messages), wrapped)
    return payload


def save_raw_file(raw_bytes, output_dir, suffix):
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = datetime.now().strftime("%Y%m%d_%H%M%S_%f_")
    # 随机后缀防止并发覆盖；不自动删除，以便后续按需读取。
    with tempfile.NamedTemporaryFile(
        mode="wb", dir=output_dir, prefix=prefix, suffix=suffix, delete=False
    ) as file:
        file.write(raw_bytes)
        return Path(os.path.relpath(file.name, Path.cwd())).as_posix()


def build_note(save_path, shown_count, total_count, wrapped):
    omitted = total_count - shown_count
    scope = (
        f"仅展示前 {shown_count}/{total_count} 条（省略 {omitted} 条）"
        if omitted > 0
        else f"共 {total_count} 条"
    )
    note = (
        f"返回内容过大，完整原始输出已保存至 {save_path}；"
        f"当前 data.messages 为简略预览（{scope}，部分正文已裁剪并标有 content_truncated，"
        "context_messages 仅保留条数）。每条保留原始 _citation 与 message_app_link，"
        "如需完整正文、被省略消息、context_messages 或顶层 citations，请直接读取 raw_output_path。"
    )
    if wrapped:
        note += (
            "注意：原始文件保留 multi_modal 外层包装，主体位于 "
            "multi_modal[i].ContentType.Text.content 的 JSON 字符串中。"
        )
    return note


def render_output(raw_bytes, limit, output_dir):
    cli_raw_result = raw_bytes.decode("utf-8", errors="replace")
    if len(cli_raw_result) < limit:
        return raw_bytes  # 不添加换行，不改动原始字节。

    stripped = cli_raw_result.lstrip("\ufeff \t\r\n")
    suffix = ".json" if stripped.startswith("{") else ".txt"
    save_path = save_raw_file(raw_bytes, output_dir, suffix)

    try:
        result, wrapped = parse_result(cli_raw_result)
        payload = summarize(result, limit, save_path, wrapped)
    except (ValueError, TypeError, AttributeError) as exc:
        # 原始内容已经保存，不要把异常或非 JSON 结果误报为空命中。
        err_payload = {
            "ok": False,
            "truncated": True,
            "raw_output_path": save_path,
            "error": f"无法生成简略内容：{exc}",
            "note": "完整原始输出已保存至 raw_output_path，请按需读取原始文件。",
        }
        return (json.dumps(err_payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if len(text) >= limit:
        # 兜底：极端情况下（例如设置了很小的 --limit）只保留元信息，确保摘要不超限。
        total_count = payload["data"].get("message_count", 0)
        payload["data"]["messages"] = []
        payload["data"]["preview_messages_omitted"] = total_count
        payload["note"] = build_note(save_path, 0, total_count, wrapped)
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8")


def emit_stderr(stderr_bytes, output_dir):
    if not stderr_bytes:
        return
    if len(stderr_bytes) <= STDERR_INLINE_LIMIT:
        sys.stderr.buffer.write(stderr_bytes)
        sys.stderr.buffer.flush()
        return
    save_path = save_raw_file(stderr_bytes, output_dir, ".stderr.txt")
    msg = f"lark-cli stderr 过长，已保存至 {save_path}\n"
    sys.stderr.buffer.write(msg.encode("utf-8"))
    sys.stderr.buffer.flush()


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=LIMIT,
        help=f"落盘长度阈值（字符数，默认 {LIMIT}）",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("im_messages_search_tmp"),
        help="相对于运行时当前工作目录的保存目录（默认 im_messages_search_tmp）",
    )
    args, passthrough = parser.parse_known_args()
    if passthrough and passthrough[0] == "--":
        passthrough = passthrough[1:]
    if args.limit <= 0:
        parser.error("--limit 必须大于 0")
    if args.output_dir.is_absolute() or ".." in args.output_dir.parts:
        parser.error("--output-dir 必须为当前工作目录下的相对路径")

    try:
        completed = execute_cli(passthrough)
        output = render_output(completed.stdout, args.limit, args.output_dir)
        sys.stdout.buffer.write(output)
        sys.stdout.buffer.flush()
        emit_stderr(completed.stderr, args.output_dir)
        return completed.returncode  # 保留 CLI 的退出码。
    except CliNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 127
    except (OSError, RuntimeError) as exc:
        print(f"执行或保存失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
