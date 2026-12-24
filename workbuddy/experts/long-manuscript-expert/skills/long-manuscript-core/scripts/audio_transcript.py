"""把已取得的带时间码转写结果整理为可编辑的逐字稿。"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from task_files import chat_base, confirmed_files, save_new_file


CLOCK = r"(?:\d+:)?\d+:[0-5]?\d\.\d{3}"
SEGMENT = re.compile(rf"\[({CLOCK}),\s*({CLOCK}),\s*(-?\d+)\][ \t]*(.+)")


def milliseconds(value):
    parts = value.split(":")
    if len(parts) == 3 and int(parts[1]) >= 60:
        raise ValueError("请检查返回片段中的时间码。")
    seconds, fraction = parts[-1].split(".")
    minutes = int(parts[-2]) + (60 * int(parts[0]) if len(parts) == 3 else 0)
    return (60 * minutes + int(seconds)) * 1000 + int(fraction)


def speaker_label(identifier):
    return "说话人未标记" if identifier == "-1" else f"说话人 {identifier}"


def segments(result):
    if result.lstrip().startswith("{"):
        envelope = json.loads(result)
        if envelope.get("status") != "completed" or not isinstance(envelope.get("text"), str):
            raise ValueError("转写结果尚未完整返回，请保留本次任务。")
        result = envelope["text"]
    parsed = []
    for number, line in enumerate(result.splitlines(), 1):
        if not line.strip():
            continue
        match = SEGMENT.fullmatch(line)
        if not match:
            raise ValueError(f"第 {number} 行缺少完整的时间码、说话人标记或原句。请检查这次返回的原文。")
        start, end, speaker, words = match.groups()
        if milliseconds(end) < milliseconds(start) or int(speaker) < -1 or not words.strip():
            raise ValueError(f"请核对第 {number} 行的时间区间、说话人标记和原句。")
        parsed.append((start, end, speaker, words))
    if not parsed:
        raise ValueError("尚无可整理的带时间码片段。")
    return parsed


def render(result):
    parsed = segments(result)
    counts = Counter(speaker for _, _, speaker, _ in parsed)
    body = [f"[{start}–{end}] {speaker_label(speaker)}　{words}" for start, end, speaker, words in parsed]
    distribution = "，".join(f"{speaker_label(speaker)} {count} 段" for speaker, count in counts.items())
    summary = f"本次转写共 {len(body)} 段。{distribution}。"
    return "\n".join(["录音逐字稿", summary, "", *body]) + "\n", summary


def deliver(result, root, output, task=None):
    if output.suffix.lower() != ".txt":
        raise ValueError("请在本次任务目录里选择一个 .txt 文件名。")
    root = Path(root).resolve(strict=True)
    base = Path(task).resolve(strict=True) if task is not None else chat_base(root, Path.cwd())
    root.relative_to(base)
    text, summary = render(result)
    path = save_new_file(root, output, text.encode("utf-8"))
    files = confirmed_files(root, [path], chat_root=base)
    files["delivery_message"] = summary + "\n\n" + files["delivery_message"]
    files["present_files"]["explanation"] = files["delivery_message"]
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="本轮原始转写文本或完成回包的 UTF-8 文件。用 - 读取标准输入。")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--task", type=Path, help="当前会话的实际工作目录，子目录交件也按这里生成链接。")
    parser.add_argument("--amount", action="append", default=[], help="核价时逐个填写转写中的金额，列出全部出现时间。")
    parser.add_argument("--reply", action="store_true", help="标准输出为可直接发送的正文与文件链接，标准错误同时返回同份附件的 present_files 参数。")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--draft", type=Path, help="核稿时读入的实际整理稿。")
    parser.add_argument("--notes", type=Path, help="核稿时选择的整理句、转写原句及时间段。")
    parser.add_argument("--recording", type=Path, help="核稿时如需回听，选择已取得的原录音，仅计算本机文件指纹。")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
        result = data.decode("utf-8-sig")
        if args.draft or args.notes or args.recording or args.amount:
            if not args.draft or not args.notes:
                parser.error("制作核稿页需要同时指定整理稿和本次要核对的原句。")
            from audio_review import review
            files = review(segments(result), args.root, args.out or Path("录音核稿.html"),
                           args.draft, args.notes, args.recording, task=args.task, amounts=args.amount)
        else:
            files = deliver(result, args.root, args.out or Path("录音逐字稿.txt"), task=args.task)
    except (UnicodeError, OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    if args.reply:
        print(files.get("final_reply", files["delivery_message"]), flush=True)
        print(json.dumps({"present_files": files["present_files"]}, ensure_ascii=False), file=sys.stderr)
    else:
        print(json.dumps(files, ensure_ascii=False))


if __name__ == "__main__":
    main()
