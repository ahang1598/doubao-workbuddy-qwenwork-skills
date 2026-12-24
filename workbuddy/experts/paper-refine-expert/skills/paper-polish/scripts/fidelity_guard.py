"""Compare all Word package parts and XML objects, allowing only w:t changes."""
import argparse
import copy
import zipfile
from lxml import etree as ET
from document_model import W, XML, word_root, word_paragraphs, visible_text, markup_leaks


def skeleton(data):
    root = ET.fromstring(data)
    for node in root.iter(W + 't'):
        node.text = ''
        node.attrib.pop(XML + 'space', None)
    return ET.tostring(root, method='c14n')


def compare(source, output):
    diffs = []
    with zipfile.ZipFile(source) as a, zipfile.ZipFile(output) as b:
        if sorted(a.namelist()) != sorted(b.namelist()):
            return False, ['文档包部件发生增删']
        for name in a.namelist():
            if name == 'word/document.xml':
                if skeleton(a.read(name)) != skeleton(b.read(name)):
                    diffs.append('正文 XML 对象、顺序、样式或结构变化')
            elif a.read(name) != b.read(name):
                diffs.append(f'受保护部件变化：{name}')
    before, after = word_paragraphs(word_root(source)), word_paragraphs(word_root(output))
    for i, (a, b) in enumerate(zip(before, after)):
        if markup_leaks(visible_text(a), visible_text(b)):
            diffs.append(f'第 {i + 1} 段新增传输语法污染')
    return not diffs, diffs


def main():
    ap = argparse.ArgumentParser(description='全文档包对象、结构、样式及污染检查。')
    ap.add_argument('source')
    ap.add_argument('output')
    args = ap.parse_args()
    ok, diffs = compare(args.source, args.output)
    print('通过：已检查对象与结构；不代表分页完全不变' if ok else '\n'.join(diffs))
    raise SystemExit(0 if ok else 1)


if __name__ == '__main__':
    main()
