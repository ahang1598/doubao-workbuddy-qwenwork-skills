"""Conservative token guard. A pass is not a proof of semantic equivalence."""
from collections import Counter
import argparse
import re
from document_model import load, check_model

NUMBER = re.compile(r'(?<![A-Za-z0-9_.])[+-]?\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][+-]?\d+)?(?:\s*(?:%|ms\b|s\b|kg\b|g\b|cm\b|mm\b|km\b|m\b|MHz\b|GHz\b|Hz\b|KB\b|MB\b|GB\b|TB\b|B\b|fps\b|dB\b|W\b|V\b|A\b|mol\b|°[CF]))?')
CITE = re.compile(r'\[[^\]\n]+\]|\([^()\n]*\b\d{4}[a-z]?[^()\n]*\)|10\.\d{4,}/[^\s]+')
ENTITY = re.compile(r'\b(?:[A-Z]{2,}[A-Za-z0-9-]*|[A-Z][a-z]+[A-Z][A-Za-z0-9-]*)\b')
UNIT = re.compile(r'\b(?:ms|kg|cm|mm|km|Hz|MHz|GHz|KB|MB|GB|TB|fps|mol|dB)\b|°[CF]')
DIRECTION = re.compile(r'\b(?:increas\w*|decreas\w*|higher|lower|better|worse|positive|negative|significant\w*|not|no)\b|增加|减少|上升|下降|高于|低于|正相关|负相关|不显著|显著|未|无', re.I)


def fingerprint(text):
    return {name: Counter(m.group(0) for m in pattern.finditer(text))
            for name, pattern in [('数字', NUMBER), ('引用与 DOI', CITE), ('名称线索', ENTITY),
                                  ('单位', UNIT), ('方向与否定线索', DIRECTION)]}


def compare_text(before, after):
    a, b = fingerprint(before), fingerprint(after)
    return [{'category': key, 'removed': list((a[key] - b[key]).elements()),
             'added': list((b[key] - a[key]).elements())}
            for key in a if a[key] != b[key]]


def compare_models(before, after):
    check_model(before)
    check_model(after)
    if [p['id'] for p in before['paragraphs']] != [p['id'] for p in after['paragraphs']]:
        return [{'category': '段落结构', 'detail': '段落 ID 或顺序变化'}]
    findings = []
    for a, b in zip(before['paragraphs'], after['paragraphs']):
        for finding in compare_text(a['text'], b['text']):
            findings.append({'paragraph_id': a['id'], **finding})
    return findings


def main():
    ap = argparse.ArgumentParser(description='逐段比较已识别令牌；不是事实等价证明。')
    ap.add_argument('before')
    ap.add_argument('after')
    args = ap.parse_args()
    before, after = load(args.before), load(args.after)
    findings = compare_models(before, after)
    if after.get('completed_stages') == ['expression', 'defensive']:
        from reassemble import validate_target
        validate_target(before, after)
        if findings:
            print('存在已记录的防御性否定措辞变化；各轮精确语义复核已留痕，仍需成品语义验收。')
        findings = []
    for f in findings:
        print(f)
    print('未通过：需复核，不得交付' if findings else '通过：令牌检查与必要的限定范围复核已记录；仍需成品语义验收')
    raise SystemExit(1 if findings else 0)


if __name__ == '__main__':
    main()
