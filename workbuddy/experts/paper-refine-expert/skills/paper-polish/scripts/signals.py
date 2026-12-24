"""Bilingual descriptive statistics, not AI detection or a quality score."""
import argparse
import re
import statistics
from document_model import load, save, body_records

LEXICONS = {
    'summary': {'zh': ['综上所述', '总的来说', '由此可见'],
                'en': ['taken together', 'in conclusion', 'overall', 'these findings']},
    'opening': {'zh': ['近年来', '随着人工智能的发展', '随着深度学习的发展'],
                'en': ['in this paper', 'in this work', 'recently']},
    'evaluation': {'zh': ['具有重要意义', '填补空白', '全面领先', '重大突破'],
                   'en': ['groundbreaking', 'of great importance', 'highly significant', 'powerful']},
    'qualification': {'zh': ['可能', '或许', '也许', '在一定程度上', '某种程度上'],
                      'en': ['may', 'might', 'could', 'perhaps', 'potentially', 'to some extent']},
}
LABELS = {
    'summary': ('总结表达频率', '描述总结性表达出现频率；是否重复需结合上下文判断。'),
    'opening': ('铺垫表达频率', '描述引入背景的表达频率；必要背景不属于冗余。'),
    'evaluation': ('评价用语频率', '描述强调价值的表达频率；有证据的评价可以保留。'),
    'qualification': ('限定表达频率', '描述不确定性或范围表达频率；下降不一定代表改善。'),
}


def matches(text, words, language):
    if not words:
        return 0
    # One union, longest first: overlapping phrases are counted once per position.
    choices = '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    pattern = f'(?<![A-Za-z])(?:{choices})(?![A-Za-z])' if language == 'en' else f'(?:{choices})'
    return len(list(re.finditer(pattern, text, re.I if language == 'en' else 0)))


def cv(values):
    return round(statistics.pstdev(values) / statistics.mean(values), 3) if values and statistics.mean(values) else None


def compute(model):
    records = body_records(model)
    text = '\n'.join(p['text'] for p in records)
    denominators = {'zh': len(re.findall(r'[\u3400-\u9fff]', text)),
                    'en': len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", text))}
    metrics = {}
    for key, vocabulary in LEXICONS.items():
        metrics[key] = {}
        for language in ('zh', 'en'):
            count = matches(text, vocabulary[language], language)
            denominator = denominators[language]
            metrics[key][language] = {'count': count, 'per_1000': round(count / denominator * 1000, 2) if denominator else None}
    lengths = {}
    for language, rx in [('zh', r'[\u3400-\u9fff]'), ('en', r"[A-Za-z]+(?:['’-][A-Za-z]+)*")]:
        paragraphs = [len(re.findall(rx, p['text'])) for p in records]
        sentences = [len(re.findall(rx, s)) for s in re.split(r'(?<=[。！？])|(?<=[.!?])\s+', text)]
        lengths[language] = {'sentence_cv': cv([n for n in sentences if n]),
                             'paragraph_cv': cv([n for n in paragraphs if n])}
    return {'scope': '正文；排除已识别标题、参考文献、表格和图表说明',
            'denominators': denominators, 'metrics': metrics, 'rhythm': lengths,
            'note': '描述统计不计质量分、不判断作者身份；纯文本分区需人工复核。'}


def main():
    ap = argparse.ArgumentParser(description='中文按千汉字、英文按千英文词分别统计。')
    ap.add_argument('model')
    ap.add_argument('output')
    args = ap.parse_args()
    save(args.output, compute(load(args.model)))


if __name__ == '__main__':
    main()
