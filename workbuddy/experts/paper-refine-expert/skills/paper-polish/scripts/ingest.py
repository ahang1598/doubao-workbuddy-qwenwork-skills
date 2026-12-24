"""Extract positioned paragraphs; no Markdown conversion."""
import argparse
from document_model import extract, save


def main():
    ap = argparse.ArgumentParser(description='提取带段落 ID 的原稿 JSON，不转换 Markdown。')
    ap.add_argument('source')
    ap.add_argument('output')
    args = ap.parse_args()
    try:
        model = extract(args.source)
        save(args.output, model)
    except (ValueError, OSError) as exc:
        ap.exit(1, f'输入检查失败：{exc}\n')
    print(f"提取完成：{len(model['paragraphs'])} 段；路径：{model['mode']}")


if __name__ == '__main__':
    main()
