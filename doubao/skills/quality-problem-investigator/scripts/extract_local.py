#!/usr/bin/env python3
"""Read local quality evidence without macros/formula execution or network access."""
import argparse
import csv
import io
import json
import sys
import zipfile
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET

MAX_FILE = 50 * 1024 * 1024
MAX_UNPACKED = 150 * 1024 * 1024
MAX_TEXT = 8_000_000
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
S = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
P = '{http://schemas.openxmlformats.org/package/2006/relationships}'


def safe_archive(path):
    z = zipfile.ZipFile(path)
    infos = z.infolist()
    if len(infos) > 10000 or sum(i.file_size for i in infos) > MAX_UNPACKED:
        z.close()
        raise ValueError('压缩文件解包规模过大；请只提供案件相关内容')
    if any(i.file_size > MAX_FILE or (i.compress_size and i.file_size / i.compress_size > 1000) for i in infos):
        z.close()
        raise ValueError('压缩文件单项过大或压缩比异常')
    return z


def xml(z, member):
    raw = z.read(member)
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('不处理带DTD或实体声明的XML')
    return ET.fromstring(raw)


def docx(path):
    with safe_archive(path) as z:
        root = xml(z, 'word/document.xml')
        blocks = []
        for i, para in enumerate(root.iter(W + 'p'), 1):
            text = ''.join(node.text or '' for node in para.iter(W + 't'))
            if text.strip():
                blocks.append({'location': f'正文段落{i}', 'text': text})
    return blocks, ['仅提取正文可见文本及表格段落；不包含图片、批注、页眉页脚和嵌入附件，段落编号不是页码']


def xlsx(path):
    with safe_archive(path) as z:
        names = set(z.namelist())
        shared = []
        if 'xl/sharedStrings.xml' in names:
            for item in xml(z, 'xl/sharedStrings.xml').iter(S + 'si'):
                shared.append(''.join(n.text or '' for n in item.iter(S + 't')))
        workbook = xml(z, 'xl/workbook.xml')
        rels = {e.get('Id'): e for e in xml(z, 'xl/_rels/workbook.xml.rels').iter(P + 'Relationship')}
        blocks = []
        for sheet in workbook.iter(S + 'sheet'):
            rel = rels.get(sheet.get(R + 'id'))
            if rel is None or rel.get('TargetMode') == 'External':
                raise ValueError('工作表关系缺失或指向外部；不自动读取外链')
            target = rel.get('Target', '').replace('\\', '/')
            p = PurePosixPath(target.lstrip('/')) if target.startswith('/') else PurePosixPath('xl') / target
            if '..' in p.parts or str(p) not in names:
                raise ValueError('工作表成员路径异常')
            state = sheet.get('state', 'visible')
            prefix = sheet.get('name', '') + (f'（{state}）' if state != 'visible' else '')
            for row in xml(z, str(p)).iter(S + 'row'):
                parts = []
                for cell in row.findall(S + 'c'):
                    kind = cell.get('t', '')
                    value = cell.findtext(S + 'v', default='')
                    inline = cell.find(S + 'is')
                    if kind == 's' and value:
                        value = shared[int(value)]
                    elif kind == 'inlineStr' and inline is not None:
                        value = ''.join(t.text or '' for t in inline.iter(S + 't'))
                    formula = cell.find(S + 'f')
                    if formula is not None:
                        value = f'[公式未执行：{formula.text or ""}；缓存值不保证最新：{value}]'
                    if value:
                        parts.append(f'{cell.get("r", "未知坐标")}={value}')
                if parts:
                    blocks.append({'location': f'{prefix} / 行{row.get("r", "未知")}', 'text': ' | '.join(parts)})
    return blocks, ['未计算公式、未运行宏；日期/格式化值可能为原始存储值，须依据企业口径核对', '不提取图片、批注、嵌入文件；隐藏工作表会明确标记']


def extract(path):
    p = Path(path)
    if not p.is_file():
        raise ValueError('输入必须是单个用户提供的本地文件')
    if p.stat().st_size > MAX_FILE:
        raise ValueError('文件超过50MB；请提供案件相关摘录')
    ext = p.suffix.lower()
    warnings = []
    if ext == '.docx':
        blocks, warnings = docx(p)
    elif ext == '.xlsx':
        blocks, warnings = xlsx(p)
    elif ext in {'.txt', '.md', '.json', '.csv'}:
        try:
            text = p.read_text(encoding='utf-8-sig')
        except UnicodeDecodeError:
            raise ValueError('文本不是UTF-8；请提供明确编码或转换后的副本，不猜编码')
        if ext == '.json':
            json.loads(text)
        if ext == '.csv':
            reader = csv.reader(io.StringIO(text))
            blocks = [{'location': f'CSV记录{i}（截止物理行{reader.line_num}）', 'text': json.dumps(row, ensure_ascii=False)} for i, row in enumerate(reader, 1)]
            warnings = ['只读取原始字段；不执行公式，不推断分母或统计口径']
        else:
            blocks = [{'location': f'行{i}', 'text': line} for i, line in enumerate(text.splitlines(), 1) if line.strip()]
    else:
        raise ValueError('此脚本支持TXT/MD/JSON/CSV/DOCX/XLSX；其他格式使用宿主读取能力，不自动安装依赖')
    if not blocks or not any(b['text'].strip() for b in blocks):
        raise ValueError('空材料或无可读取文本；请提供包含案件信息的材料，不能据此生成结论')
    if sum(len(b['text']) for b in blocks) > MAX_TEXT:
        raise ValueError('提取文本超过8百万字符；请缩小到案件相关资料，不截断后冒充全量')
    return {'source': p.name, 'source_path': str(p.resolve()), 'format': ext, 'blocks': blocks, 'warnings': warnings, 'scope': '按上述限制提取文件内容；无因果分析'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input')
    parser.add_argument('--output', help='可选新建JSON文件，不覆盖已有文件')
    args = parser.parse_args()
    try:
        result = extract(args.input)
        content = json.dumps(result, ensure_ascii=False, indent=2)
        if args.output:
            p = Path(args.output)
            if p.is_symlink():
                raise ValueError('输出不能是符号链接')
            with p.open('x', encoding='utf-8') as f:
                f.write(content)
            print(json.dumps({'output': str(p.resolve()), 'blocks': len(result['blocks']), 'warnings': result['warnings']}, ensure_ascii=False))
        else:
            print(content)
        return 0
    except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile, ET.ParseError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
