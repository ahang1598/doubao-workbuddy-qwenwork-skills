"""按 message_id 拉取某条消息前后 N 条上下文（自动区分主流 / 话题内）。

定位方式（经两轮 review 修正）：
  - 时间参数只用于限定服务端扫描范围，并向宽放宽（秒精度 ±1s、分钟精度 ±60s）；
    不做本地毫秒/秒级大小过滤，锚点一律靠 message_id 定位，避免 end_time 取整
    漏同秒消息、严格不等号丢弃同毫秒消息。
  - 主流用 message_position 做越过判断；快路径无 position 时用“锚点所在分钟”
    做越过判断。before/after 两个方向分别报告 found 状态，一侧失败不会被另一侧
    的 `or` 掩盖。
  - 翻页直到取够或 has_more=false；--max-pages 是保护上限，触顶在 stderr 打印
    truncated、next_page_token 和保留了全部原查询参数的续查命令。
  - 快路径（--chat-id + --anchor-time/--anchor-time-ms）主流正常 2 次 list；
    若缺失侧是因为锚点其实为话题回复，补 1 次 mget 并自动转话题查询。
  - 锚点最终仍取不到时以非零码退出，不构造 unknown 占位、不谎报成功。

数据来源：+chat-messages-list / +messages-mget / +threads-messages-list 均由 CLI
富化 sender.name，且 content 已是可读文本（text/post 均然），直接展示即可，
不要再把“恰好是 JSON 的正文”当消息结构二次解析。带 --no-reactions 关闭 reaction
批量查询。

调用次数：CALLS 只统计本脚本启动的 lark-cli 进程数（每次翻页一个进程）；快捷命令
还可能自动展开话题回复等附加数据，因此它不等于底层 OpenAPI 请求数。

话题群：主流 list 只返回话题根消息（only_thread_root_messages=true）。锚点是话题
回复（message_position=-3 或 thread_message_position>=0）时自动改用
+threads-messages-list。
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import deque

TZ = dt.timezone(dt.timedelta(hours=8))
_TZ_SUFFIX_RE = re.compile(r"(?:Z|[+-]\d{2}:?\d{2})$")

CALLS = 0


def run_cli(args):
    """执行 lark-cli 并返回 data 层（兼容 {"data": ...} 包裹）。每次进程计数 +1。"""
    global CALLS
    CALLS += 1
    try:
        p = subprocess.run(
            ["lark-cli"] + args, capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired as exc:
        print(f"[cli timeout] lark-cli {' '.join(args[:2])} 调用超时（{exc.timeout} 秒）",
              file=sys.stderr)
        sys.exit(2)
    if p.returncode != 0:
        print(f"[cli failed] {' '.join(args)}\n{p.stderr[:1500]}", file=sys.stderr)
        sys.exit(2)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        print(p.stdout[:2000], file=sys.stderr)
        raise
    return d.get("data", d) if isinstance(d, dict) else d


# ---------- 时间工具 ----------

def parse_anchor_time(value):
    """返回 (epoch_second, precision)，precision 为 's' 或 'minute'。

    注意先剥离结尾时区（Z / +08:00 / +0800）再数冒号，否则 +08:00 的冒号会让
    “带时区的分钟时间”（2026-12-16T12:00+08:00）被误判成秒精度。
    CLI shortcut 的 create_time 只到分钟（"YYYY-MM-DD HH:MM"），也必须是 minute。
    """
    s = str(value).strip()
    if s.isdigit():
        n = int(s)
        ms = n if n > 10_000_000_000 else n * 1000  # 13 位毫秒，10 位秒
        return ms // 1000, "s"

    body = _TZ_SUFFIX_RE.sub("", s)
    time_part = re.split(r"[T ]", body)[-1]
    precision = "s" if time_part.count(":") >= 2 else "minute"

    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=TZ)
        return int(d.timestamp()), precision
    except ValueError:
        d = dt.datetime.strptime(body[:16], "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        return int(d.timestamp()), "minute"


def iso(sec):
    return dt.datetime.fromtimestamp(int(sec), TZ).isoformat(timespec="seconds")


def fmt_time(value):
    if value is None:
        return "??-?? ??:??"
    s = str(value)
    if s.isdigit():
        n = int(s)
        if n > 10_000_000_000:
            n //= 1000
        return dt.datetime.fromtimestamp(n, TZ).strftime("%m-%d %H:%M")
    try:
        return dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M").strftime("%m-%d %H:%M")
    except ValueError:
        return s[5:16]


# ---------- 内容渲染 ----------

def snippet(m, limit=100):
    """CLI 已把 text/post 渲染成可读字符串，直接压缩空白后截断。"""
    if m.get("deleted"):
        return "[已删除]"
    t = m.get("msg_type", "?")
    raw = m.get("content")
    if raw is None or raw == "":
        text = f"[{t}]"
    elif isinstance(raw, str):
        text = raw  # 即使内容本身是 {"a":1} 也原样展示
    else:
        text = json.dumps(raw, ensure_ascii=False)
    text = " ".join(str(text).split())
    if not text:
        text = f"[{t}]"
    return text[:limit] + ("…" if len(text) > limit else "")


def sender_name(m):
    s = m.get("sender") or {}
    return s.get("name") or s.get("id") or "?"


def is_thread_reply(m):
    """话题回复: message_position=-3 且/或 thread_message_position>=0。

    话题根消息: message_position 为正, thread_message_position=-1。
    """
    if str(m.get("message_position", "")) == "-3":
        return True
    tp = m.get("thread_message_position")
    if tp is None:
        return False
    return str(tp) not in ("-1", "0", "", "None")


# ---------- 数据拉取 ----------

def mget_anchor(message_id, identity):
    data = run_cli(["im", "+messages-mget", "--message-ids", message_id,
                    "--no-reactions", "--format", "json", "--as", identity])
    msgs = data.get("messages") or data.get("items") or []
    return msgs[0] if msgs else None


def fetch_main_side(chat_id, anchor_id, anchor_sec, precision, anchor_pos,
                    direction, want, identity, max_pages, page_size):
    """主流向旧(before/desc)或向新(after/asc)翻页，定位锚点后收集 want 条。

    返回 items(展示顺序)、anchor、found、truncated、crossed、next_token、
    resume_args（除 page-token 外的完整 CLI 参数，供截断后续查）。
    """
    if direction == "before":
        time_opt = ["--end", iso(anchor_sec + (60 if precision == "minute" else 1))]
        order = "desc"
    else:
        time_opt = ["--start", iso(anchor_sec - (60 if precision == "minute" else 1))]
        order = "asc"

    base_args = ["im", "+chat-messages-list", "--chat-id", chat_id,
                 "--order", order, "--page-size", str(page_size),
                 "--no-reactions", "--format", "json", "--as", identity] + time_opt
    resume_args = ["lark-cli"] + base_args

    token = None
    pages = 0
    found = False
    anchor = None
    collected = []
    next_token = None
    truncated = False
    crossed = False
    anchor_min = (int(anchor_sec) // 60) * 60
    d = {}

    while pages < max_pages:
        args = base_args + (["--page-token", token] if token else [])
        data = run_cli(args)
        d = data.get("data", data) if isinstance(data, dict) else {}
        items = d.get("messages") or d.get("items") or []
        pages += 1

        for m in items:
            mid = m.get("message_id")
            if not found:
                if mid == anchor_id:
                    found = True
                    anchor = m
                    continue
                if anchor_pos is not None:
                    try:
                        pos = int(m.get("message_position"))
                        if direction == "before" and 0 <= pos < anchor_pos:
                            crossed = True
                            break
                        if direction == "after" and pos > anchor_pos:
                            crossed = True
                            break
                    except (TypeError, ValueError):
                        pass
                else:
                    # 无 position（快路径）：扫到严格早于/晚于锚点所在分钟仍未见
                    # ID，即判定锚点不在主流，避免无下界深翻，交由 mget 兜底。
                    try:
                        item_sec, _ = parse_anchor_time(m.get("create_time"))
                        item_min = (item_sec // 60) * 60
                        if direction == "before" and item_min < anchor_min:
                            crossed = True
                            break
                        if direction == "after" and item_min > anchor_min:
                            crossed = True
                            break
                    except (TypeError, ValueError):
                        pass
                continue
            if mid == anchor_id:
                continue
            collected.append(m)
            if len(collected) >= want:
                break

        if crossed or (found and len(collected) >= want):
            break
        if not d.get("has_more"):
            break
        token = d.get("page_token")
        if not token:
            break
    else:
        # pages 达上限且仍未取够（含尚未定位到锚点）
        if not (found and len(collected) >= want):
            truncated = True
            next_token = token

    if direction == "before":
        collected.reverse()  # desc 收集结果反转为时间正序

    return {
        "items": collected, "anchor": anchor, "found": found,
        "truncated": truncated, "crossed": crossed, "pages": pages,
        "next_token": next_token, "resume_args": resume_args,
    }


def fetch_thread(thread_id, anchor_id, before_n, after_n, identity,
                 max_pages, page_size):
    """话题内 asc 翻页；锚点前用定长缓冲，锚点后收集 after_n 条。"""
    base_args = ["im", "+threads-messages-list", "--thread", thread_id,
                 "--order", "asc", "--page-size", str(page_size),
                 "--no-reactions", "--format", "json", "--as", identity]
    resume_args = ["lark-cli"] + base_args

    token = None
    pages = 0
    found = False
    anchor = None
    before_buf = deque(maxlen=max(before_n, 1))
    after_items = []
    next_token = None
    truncated = False
    d = {}

    while pages < max_pages:
        args = base_args + (["--page-token", token] if token else [])
        data = run_cli(args)
        d = data.get("data", data) if isinstance(data, dict) else {}
        items = d.get("messages") or d.get("items") or []
        pages += 1

        for m in items:
            mid = m.get("message_id")
            if not found:
                if mid == anchor_id:
                    found = True
                    anchor = m
                elif before_n > 0:
                    before_buf.append(m)
                continue
            if mid == anchor_id:
                continue
            if len(after_items) < after_n:
                after_items.append(m)

        # 必须先 found 才允许因“after 已够”停止；否则 after_n=0 会在第一页误停，
        # 即使锚点在后面的页。
        if found and len(after_items) >= after_n:
            break
        if not d.get("has_more"):
            break
        token = d.get("page_token")
        if not token:
            break
    else:
        if not (found and len(after_items) >= after_n):
            truncated = True
            next_token = token

    before_list = list(before_buf)[-before_n:] if before_n > 0 else []
    return {
        "before": before_list, "anchor": anchor,
        "after": after_items[:after_n], "found": found,
        "truncated": truncated, "pages": pages, "next_token": next_token,
        "resume_args": resume_args,
    }


# ---------- 输出 ----------

def print_messages(merged, anchor_id):
    for m in merged:
        mark = ">>" if m.get("message_id") == anchor_id else "  "
        print(f"{mark} {fmt_time(m.get('create_time'))} {sender_name(m)[:14]:<14} "
              f"{m.get('msg_type', '?'):<8} {m.get('message_id')}  {snippet(m)}")


def state_label(res, requested):
    if not requested:
        return "n/a"
    if res.get("found"):
        return "true"
    if res.get("truncated"):
        return "truncated"
    return "false"


def warn_truncated(name, res):
    if not res.get("truncated"):
        return
    token = res.get("next_token")
    print(f"# WARNING {name} 结果不完整：达到 --max-pages 保护上限，"
          f"next_page_token={token}", file=sys.stderr)
    if token:
        print("#   续查(保留原 order/时间/分页参数): "
              + " ".join(res.get("resume_args", []))
              + f" --page-token {token}", file=sys.stderr)


def emit_thread(thread_id, anchor_id, res, fallback=False):
    if not res["found"]:
        print(f"话题 {thread_id} 中未定位到 {anchor_id}"
              + ("（翻页达上限）" if res["truncated"] else "（可能已删除）"),
              file=sys.stderr)
        warn_truncated("thread", res)
        sys.exit(3)
    merged = res["before"] + [res["anchor"]] + res["after"]
    print_messages(merged, anchor_id)
    print(f"\n# scope=thread{'(fallback)' if fallback else ''} thread={thread_id} "
          f"before={len(res['before'])} after={len(res['after'])} "
          f"calls={CALLS} anchor_found=true "
          f"truncated={str(res['truncated']).lower()}", file=sys.stderr)
    warn_truncated("thread", res)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--message-id", required=True)
    ap.add_argument("--chat-id", help="快路径：已知 chat_id")
    ap.add_argument("--anchor-time-ms", help="快路径：锚点毫秒/秒时间戳")
    ap.add_argument("--anchor-time",
                    help="快路径：ISO8601（可带时区）或 'YYYY-MM-DD HH:MM'")
    ap.add_argument("--before", type=int, default=25)
    ap.add_argument("--after", type=int, default=25)
    ap.add_argument("--max-pages", type=int, default=20)
    ap.add_argument("--page-size", type=int, default=50)
    ap.add_argument("--no-names", action="store_true",
                    help="已废弃：sender.name 由 CLI 富化，保留仅为兼容")
    ap.add_argument("--as", dest="identity", default="user")
    args = ap.parse_args()

    if args.before < 0 or args.after < 0:
        print("--before/--after 不能为负", file=sys.stderr)
        sys.exit(2)

    chat_id = args.chat_id
    anchor_sec = None
    precision = "minute"
    if args.anchor_time_ms:
        anchor_sec, precision = parse_anchor_time(args.anchor_time_ms)
    elif args.anchor_time:
        anchor_sec, precision = parse_anchor_time(args.anchor_time)

    anchor = None
    anchor_pos = None
    thread_id = None
    scope = None
    fast_path = bool(chat_id and anchor_sec is not None)

    if not fast_path:
        anchor = mget_anchor(args.message_id, args.identity)
        if not anchor:
            print("锚点消息不可见或不存在（mget 无结果），未输出上下文："
                  f" {args.message_id}", file=sys.stderr)
            sys.exit(3)
        chat_id = anchor.get("chat_id") or chat_id
        thread_id = anchor.get("thread_id")
        anchor_sec, precision = parse_anchor_time(anchor["create_time"])
        if is_thread_reply(anchor):
            scope = "thread"
        else:
            scope = "main"
            try:
                anchor_pos = int(anchor.get("message_position"))
            except (TypeError, ValueError):
                anchor_pos = None

    # 只要锚点本身
    if args.before == 0 and args.after == 0:
        if anchor is None:
            anchor = mget_anchor(args.message_id, args.identity)
            if not anchor:
                print("锚点消息不可见或不存在：" + args.message_id, file=sys.stderr)
                sys.exit(3)
            chat_id = anchor.get("chat_id") or chat_id
            thread_id = anchor.get("thread_id")
        print_messages([anchor], args.message_id)
        print(f"\n# scope=anchor chat={chat_id} calls={CALLS} "
              "anchor_found=true", file=sys.stderr)
        return

    if scope == "thread":
        res = fetch_thread(thread_id, args.message_id, args.before, args.after,
                           args.identity, args.max_pages, args.page_size)
        emit_thread(thread_id, args.message_id, res)
        return

    requested_b, requested_a = args.before > 0, args.after > 0

    def pull(sec, prec, pos):
        b = fetch_main_side(chat_id, args.message_id, sec, prec, pos, "before",
                            args.before, args.identity, args.max_pages,
                            args.page_size) if requested_b else {
            "items": [], "anchor": None, "found": False, "truncated": False,
            "crossed": False, "next_token": None, "resume_args": []}
        a = fetch_main_side(chat_id, args.message_id, sec, prec, pos, "after",
                            args.after, args.identity, args.max_pages,
                            args.page_size) if requested_a else {
            "items": [], "anchor": None, "found": False, "truncated": False,
            "crossed": False, "next_token": None, "resume_args": []}
        return b, a

    before_res, after_res = pull(anchor_sec, precision, anchor_pos)

    def missing_sides(b, a):
        out = []
        if requested_b and not b["found"] and not b["truncated"]:
            out.append("before")
        if requested_a and not a["found"] and not a["truncated"]:
            out.append("after")
        return out

    missing = missing_sides(before_res, after_res)
    detail = None

    if missing and fast_path:
        # 快路径出现定位失败侧：用 mget 区分话题回复 / 时间偏差 / 不可见
        detail = mget_anchor(args.message_id, args.identity)
        if not detail:
            print("主流时间窗内未定位到锚点，且 mget 无此消息："
                  f"{args.message_id}（chat={chat_id}）。未构造占位结果。",
                  file=sys.stderr)
            sys.exit(3)
        thread_id = detail.get("thread_id")
        if is_thread_reply(detail):
            tres = fetch_thread(thread_id, args.message_id, args.before,
                                args.after, args.identity, args.max_pages,
                                args.page_size)
            emit_thread(thread_id, args.message_id, tres, fallback=True)
            return

        chat_id = detail.get("chat_id") or chat_id
        sec2, prec2 = parse_anchor_time(detail["create_time"])
        try:
            pos2 = int(detail.get("message_position"))
        except (TypeError, ValueError):
            pos2 = None
        rb, ra = pull(sec2, prec2, pos2)
        # 只采纳原本缺失侧的重试结果，已成功侧保留（避免重复翻页）
        if "before" in missing:
            before_res = rb
        if "after" in missing:
            after_res = ra
        anchor_sec, precision, anchor_pos = sec2, prec2, pos2
        missing = missing_sides(before_res, after_res)
        if missing and not (before_res["found"] or after_res["found"]):
            print("mget 确认是主流消息，但两侧重试后仍无法定位；"
                  f"可用 +chat-messages-list 排查 chat={chat_id} "
                  f"time={detail.get('create_time')}", file=sys.stderr)
            sys.exit(4)
    elif missing and anchor is not None:
        # 默认路径参数本就来自 mget，不重复请求；最终如实告警
        pass

    anchor = (before_res["anchor"] or after_res["anchor"] or anchor or detail)
    b_state = state_label(before_res, requested_b)
    a_state = state_label(after_res, requested_a)
    complete = (not missing
                and not before_res["truncated"]
                and not after_res["truncated"])

    before_items, after_items = before_res["items"], after_res["items"]
    merged, seen = [], set()
    for m in before_items + [anchor] + after_items:
        if not m:
            continue
        mid = m.get("message_id")
        if mid in seen:
            continue
        seen.add(mid)
        merged.append(m)

    print_messages(merged, args.message_id)

    print(f"\n# scope=main chat={chat_id} before={len(before_items)} "
          f"after={len(after_items)} calls={CALLS} "
          f"anchor_found={str(anchor is not None).lower()} "
          f"before_located={b_state} after_located={a_state} "
          f"complete={str(complete).lower()}", file=sys.stderr)
    warn_truncated("before", before_res)
    warn_truncated("after", after_res)
    if missing:
        print(f"# WARNING 未定位侧: {', '.join(missing)}；该侧消息缺失，"
              "并非完整前后文。可用 +messages-mget 核对锚点，或用 "
              "+chat-messages-list 按时间/position 排查。", file=sys.stderr)
    if thread_id and not missing:
        print(f"# 锚点所属话题 thread={thread_id}；若要话题内上下文，"
              f"用 +threads-messages-list --thread {thread_id}", file=sys.stderr)


if __name__ == "__main__":
    main()
