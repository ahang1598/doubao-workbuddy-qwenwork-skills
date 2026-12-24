"""Report actual original-to-final paragraph differences, with both rounds' reasons."""
import argparse
from pathlib import Path
from document_model import load
from reassemble import validate_target


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', '<br>').replace('\r', '')


def build_report(original, target, output):
    validate_target(original, target)
    reasons = {}
    for round_ in target['edit_history']:
        corrections = {item['edit_id']: item for item in round_.get('author_corrections', [])}
        for e in round_['edits']:
            detail = f"{'表达润色' if round_['stage'] == 'expression' else '防御性写作'} / {e['type']}：{e['reason']}"
            correction = corrections.get(e['id'])
            if correction:
                detail += f"；作者确认事实更正：{correction['confirmation']}；依据：{correction['fact_basis']}"
            reasons.setdefault(e['paragraph_id'], []).append(detail)
    lines = ['# 润色前后对比报告', '', '按原稿与已核对成品逐段列出实际变化；不把中间轮次当作最终变化。', '',
             '| 位置 | 原文 | 成品 | 修改类别与原因 |', '|---|---|---|---|']
    for a, b in zip(original['paragraphs'], target['paragraphs']):
        if a['text'] != b['text']:
            lines.append('| ' + ' | '.join(map(cell, [a['id'], a['text'], b['text'], '；'.join(reasons.get(a['id'], []))])) + ' |')
    if not reasons:
        lines += ['', '本次无需修改。']
    lines += ['', '必要科学限定的保留和语义复核见润色审计报告；篇级重构仅给建议，未执行。']
    Path(output).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('original')
    ap.add_argument('target')
    ap.add_argument('output')
    args = ap.parse_args()
    build_report(load(args.original), load(args.target), args.output)


if __name__ == '__main__':
    main()
