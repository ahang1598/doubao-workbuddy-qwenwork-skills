"""Patch a source copy by paragraph ID; reject silent rebuild and incomplete edits."""
import argparse
import difflib
import os
import tempfile
import zipfile
from pathlib import Path
from lxml import etree as ET
from document_model import (W, XML, load, save, digest, extract, eligible, word_root,
                            word_paragraphs, visible_text, check_model, markup_leaks)
from fidelity_guard import compare as fidelity_compare
from guard import compare_models
from edits import apply_plan


def validate_target(original, target):
    check_model(original)
    check_model(target)
    if target.get('completed_stages') != ['expression', 'defensive']:
        raise ValueError('两轮润色未全部执行。无修改也需提交空清单。')
    for key in ('source', 'source_sha256', 'mode'):
        if target.get(key) != original.get(key):
            raise ValueError('原件身份或模式发生变化。')
    # Replay the ledger; unrecorded text/metadata edits cannot enter the deliverable.
    replay = original
    for plan in target.get('edit_history', []):
        replay = apply_plan(replay, plan)
    if replay != target:
        raise ValueError('目标稿含未记录修改，或修改清单不完整。')
    # Each round is guarded during replay, including exact author-confirmed corrections.


def patch_paragraph(p, before, after):
    if not eligible(p) or visible_text(p) != before:
        raise ValueError('段落受保护或原文已变化。')
    nodes = p.findall('./' + W + 'r/' + W + 't')
    bounds, offset = [], 0
    for node in nodes:
        bounds.append((offset, offset + len(node.text or ''), node))
        offset = bounds[-1][1]
    changes = [op for op in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
               if op[0] != 'equal']
    for _, start, end, j, k in reversed(changes):
        touched = [(a, b, n) for a, b, n in bounds if a < end and b > start]
        if start == end:
            touched = [(a, b, n) for a, b, n in bounds if a <= start < b]
            if not touched and start == len(before):
                touched = [bounds[-1]]
        if not touched:
            raise ValueError('无法在原文字节点定位修改。')
        styles = set()
        for _, _, node in touched:
            rpr = node.getparent().find(W + 'rPr')
            styles.add(ET.tostring(rpr, method='c14n') if rpr is not None else b'')
        if len(styles) > 1:
            raise ValueError('修改跨越不同字符样式，请缩小修改范围。')
        first = touched[0][2]
        for a, b, node in touched:
            lo, hi = max(start - a, 0), min(end - a, b - a)
            text = node.text or ''
            node.text = text[:lo] + (after[j:k] if node is first else '') + text[hi:]
            if node.text and (node.text[0].isspace() or node.text[-1].isspace()):
                node.set(XML + 'space', 'preserve')
    if visible_text(p) != after:
        raise ValueError('段落写入结果与目标全文不一致。')


def reassemble(original, target, output, verification):
    validate_target(original, target)
    source, output, verification = Path(original['source']), Path(output).resolve(), Path(verification).resolve()
    if output == source.resolve() or verification in (source.resolve(), output):
        raise ValueError('禁止覆盖原件或让验收记录覆盖成品。')
    if output.exists():
        raise ValueError('输出已存在，请使用新的运行目录。')
    if digest(source) != original['source_sha256']:
        raise ValueError('原稿已变化，请重新提取。')
    if extract(source) != original:
        raise ValueError('原稿结构基线不匹配。')
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.paper-polish-', suffix='.docx', dir=output.parent)
    os.close(fd)
    temp = Path(temporary)
    try:
        changed = []
        if original['mode'] == 'word-copy':
            if output.suffix.lower() != '.docx':
                raise ValueError('Word 原件仅输出 docx 副本。')
            root = word_root(source)
            paragraphs = word_paragraphs(root)
            for a, b in zip(original['paragraphs'], target['paragraphs']):
                if a['text'] != b['text']:
                    if not a['editable']:
                        raise ValueError(f"{a['id']}：受保护段落发生修改。")
                    patch_paragraph(paragraphs[a['index']], a['text'], b['text'])
                    changed.append(a['id'])
            xml = ET.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
            with zipfile.ZipFile(source) as src, zipfile.ZipFile(temp, 'w') as dst:
                for info in src.infolist():
                    dst.writestr(info, xml if info.filename == 'word/document.xml' else src.read(info.filename))
            ok, diffs = fidelity_compare(source, temp)
            if not ok:
                raise ValueError(f'对象/结构检查失败：{diffs}')
        else:
            if output.suffix.lower() != '.docx':
                raise ValueError('重建路径仅输出 docx。')
            from docx import Document
            doc = Document()
            for p in target['paragraphs']:
                doc.add_paragraph(p['text'])
            doc.save(temp)
            changed = [a['id'] for a, b in zip(original['paragraphs'], target['paragraphs']) if a['text'] != b['text']]
        actual = [visible_text(p) for p in word_paragraphs(word_root(temp))]
        expected = [p['text'] for p in target['paragraphs']]
        if actual != expected:
            raise ValueError('成品逐段全文核对失败；禁止交付。')
        if any(markup_leaks(a['text'], b) for a, b in zip(original['paragraphs'], actual)):
            raise ValueError('成品新增传输语法污染。')
        record = {'status': 'PASS', 'mode': original['mode'], 'source_sha256': digest(source),
                  'output_sha256': digest(temp), 'paragraphs_checked': len(actual),
                  'changed_paragraph_ids': changed, 'full_text_match': True,
                  'object_check': 'PASS' if original['mode'] == 'word-copy' else 'N/A（重建路径）',
                  'semantic_review': 'pending', 'visual_review': 'pending'}
        temp.replace(output)
        save(verification, record)
        return record
    finally:
        if temp.exists():
            temp.unlink()


def main():
    ap = argparse.ArgumentParser(description='逐段修改原稿副本；无静默重建；失败不发布成品。')
    ap.add_argument('original', help='source.json')
    ap.add_argument('target', help='defensive.json')
    ap.add_argument('output', help='final.docx')
    ap.add_argument('--verification', required=True)
    args = ap.parse_args()
    try:
        r = reassemble(load(args.original), load(args.target), args.output, args.verification)
    except (ValueError, KeyError, OSError) as exc:
        ap.exit(1, f'回填失败：{exc}\n')
    print(f"成品全文核对通过：{r['paragraphs_checked']} 段；仍需语义和视觉验收。")


if __name__ == '__main__':
    main()
