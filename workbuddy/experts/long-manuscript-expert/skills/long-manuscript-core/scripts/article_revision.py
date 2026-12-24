"""对录音整理稿的新增版本做交件检查，保留上一轮已经发出的附件。"""
import argparse
import json
from pathlib import Path
import sys
from article_handoff import contains_access_link
from task_files import confirmed_files, save_new_file


def publish(root, draft, output, previous, include_access_link=False):
    root = root.resolve(strict=True)
    original = (root / previous).resolve(strict=True)
    original.relative_to(root)
    if not original.is_file() or original == (root / output).resolve():
        raise ValueError("请选择上一轮已交的文件，为本轮另外填写一个交件名。")
    if output.suffix.lower() != ".md" or not draft.strip():
        raise ValueError("请提供整理好的正文和新的 .md 文件名。")
    if not include_access_link and contains_access_link(draft):
        raise ValueError("文稿中含带访问参数的分享地址。请在出处保留资料标题、日期或对应时间码后重新交件。")
    saved = save_new_file(root, output, draft.encode("utf-8"))
    return confirmed_files(root, [saved])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--input", required=True, help="新稿 UTF-8 文本文件，或 - 表示标准输入。")
    parser.add_argument("--include-access-link", action="store_true", help="本人已明确选择将可访问的分享链接交给该收件人。")
    args = parser.parse_args()
    try:
        if args.input == "-":
            draft = sys.stdin.buffer.read()
        else:
            source = Path(args.input).resolve(strict=True)
            original = (args.root / args.previous).resolve(strict=True)
            output = (args.root / args.out).resolve()
            if source in (original, output):
                raise ValueError("请使用单独的新稿草稿，保留原版和交件位置。")
            draft = source.read_bytes()
        result = publish(args.root, draft.decode("utf-8-sig"), args.out, args.previous, args.include_access_link)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
