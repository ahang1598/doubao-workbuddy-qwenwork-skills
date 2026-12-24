"""Located leads, never unconditional conclusions about different experiments."""
import argparse
import re
from collections import defaultdict
from document_model import load, save


def check(model):
    quantities, definitions, uses = defaultdict(list), defaultdict(list), defaultdict(list)
    for p in model['paragraphs']:
        if p['role'] in ('reference', 'heading'):
            continue
        text = p['text']
        for m in re.finditer(r'\b([nNpP])\s*(=|<=|>=|<|>)\s*(\d[\d,]*(?:\.\d+)?)', text):
            quantities[m[1]].append({'paragraph_id': p['id'], 'quote': m[0], 'operator': m[2], 'value': m[3]})
        for m in re.finditer(r'([A-Za-z][A-Za-z -]{2,}?)\s*\(([A-Z]{2,8})\)', text):
            definitions[m[2]].append({'paragraph_id': p['id'], 'quote': m[0], 'definition': m[1].strip()})
        for m in re.finditer(r'\b[A-Z]{2,8}\b', text):
            uses[m[0]].append({'paragraph_id': p['id'], 'quote': m[0]})
    leads = []
    for name, occurrences in quantities.items():
        if len({(x['operator'], x['value']) for x in occurrences}) > 1:
            leads.append({'type': 'L4', 'severity': '待复核', 'detail': f'{name} 存在不同取值或比较条件；不同实验可能合理，需核对口径。', 'evidence': occurrences})
    for name, occurrences in definitions.items():
        if len({x['definition'] for x in occurrences}) > 1:
            leads.append({'type': 'L3', 'severity': '待复核', 'detail': f'{name} 出现不同全称线索，需核对句法和定义。', 'evidence': occurrences})
    allow = {'AI', 'ML', 'NLP', 'GPU', 'CPU', 'API', 'DOI', 'URL', 'PDF', 'SOTA', 'BERT', 'GPT', 'LLM'}
    for name, occurrences in uses.items():
        if len(occurrences) >= 2 and name not in definitions and name not in allow:
            leads.append({'type': 'L3', 'severity': '待复核', 'detail': f'{name} 多次出现，未检出定义；可能为标准缩写。', 'evidence': occurrences})
    for i, item in enumerate(leads, 1):
        item['id'] = f'lead-{i:03d}'
    return {'leads': leads, 'note': '只提供定位线索；逻辑断裂、证据缺口和同一口径判断由模型复核。'}


def main():
    ap = argparse.ArgumentParser(description='结构化稿件的逻辑一致性线索。')
    ap.add_argument('model')
    ap.add_argument('output')
    args = ap.parse_args()
    save(args.output, check(load(args.model)))


if __name__ == '__main__':
    main()
