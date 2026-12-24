"""Evidence-backed expression assessment, completion rate and descriptive statistics."""
import argparse
from pathlib import Path
from document_model import load
from signals import compute, LABELS
from diff_report import cell

DIMENSIONS = {'boilerplate': '套话与空泛表达', 'redundancy': '冗余与铺垫',
              'naturalness': '句式与表达自然度', 'defensive': '多余防御性表达'}
ISSUE_STATES = {'resolved': '已解决', 'remaining': '仍存在', 'author_review': '待作者确认',
                'necessary': '必要限定，保留', 'new': '改后新发现，未解决'}


def evidence(items, model):
    paragraphs = {p['id']: p['text'] for p in model['paragraphs']}
    if not isinstance(items, list):
        raise ValueError('证据必须为列表。')
    for e in items:
        if not e.get('quote', '').strip() or e.get('paragraph_id') not in paragraphs:
            raise ValueError('证据缺位置或原文。')
        if e['quote'] not in paragraphs[e['paragraph_id']] or not e.get('reason', '').strip():
            raise ValueError('证据未在指定版本的段落出现，或缺少理由。')


def validate_assessment(data, original, target):
    dimensions = data.get('dimensions', {})
    if set(dimensions) != set(DIMENSIONS):
        raise ValueError('必须评估四个维度。')
    for key, versions in dimensions.items():
        if set(versions) != {'before', 'after'}:
            raise ValueError('每个维度必须有改前、改后评估。')
        for version, model in [('before', original), ('after', target)]:
            item = versions[version]
            level = item['level']
            if level != 'pending' and (type(level) is not int or level not in range(4)):
                raise ValueError('等级只能为 0—3 或 pending。')
            if not item.get('reason', '').strip():
                raise ValueError('等级缺少判定理由。')
            evidence(item.get('evidence', []), model)
            if level in (1, 2, 3) and not item.get('evidence'):
                raise ValueError('非零等级必须提供可定位证据。')
    seen = set()
    for issue in data.get('issues', []):
        if not issue.get('id') or issue['id'] in seen:
            raise ValueError('问题 ID 为空或重复；同一问题只归一个主要维度。')
        seen.add(issue['id'])
        if issue['dimension'] not in DIMENSIONS or issue['status'] not in ISSUE_STATES:
            raise ValueError('问题类别或状态无效。')
        if type(issue['actionable']) is not bool or issue['origin'] not in ('original', 'after'):
            raise ValueError('问题须说明来源及是否可处理。')
        if issue['status'] in ('necessary', 'author_review') and issue['actionable']:
            raise ValueError('必要限定和待作者确认项不计入可处理问题。')
        if issue['origin'] == 'original':
            evidence(issue['before_evidence'], original)
            if not issue['before_evidence']:
                raise ValueError('原稿问题缺少证据。')
        if issue['status'] == 'resolved':
            if not issue.get('verification', '').strip() or not issue.get('after_evidence'):
                raise ValueError('解决状态缺成品复核依据。')
            evidence(issue['after_evidence'], target)
        elif issue['status'] in ('remaining', 'necessary', 'new'):
            evidence(issue['after_evidence'], target)
            if not issue['after_evidence']:
                raise ValueError('当前问题或保留限定缺成品证据。')
    issues_by_id = {i['id']: i for i in data.get('issues', [])}
    for round_ in target.get('edit_history', []):
        for review in round_.get('negation_reviews', {}).values():
            issue = issues_by_id.get(review['issue_id'])
            if not issue or issue['dimension'] != 'defensive' or issue['status'] != 'resolved':
                raise ValueError('防御性否定词调整必须关联已复核解决的防御性问题。')
    return data


def render(original, target, assessment, verification, receipt, output):
    validate_assessment(assessment, original, target)
    before, after = compute(original), compute(target)
    lines = ['# 润色审计报告', '',
             '本报告评价学术表达问题和处理情况，不判断文本是否由 AI 生成。分项等级含模型判断，依据列于下方。', '',
             '## 学术表达问题评估', '',
             '等级：0＝未发现明确问题；1＝少量局部问题；2＝多处重复并影响重点或效率；3＝广泛存在并遮蔽主张或证据。待复核项不强行计分。不计算总分。', '',
             '| 维度 | 原稿等级 | 成品等级 | 判定解释与证据 |', '|---|---|---|---|']
    for key, name in DIMENSIONS.items():
        item = assessment['dimensions'][key]
        details = []
        for version, label in [('before', '原稿'), ('after', '成品')]:
            details.append(label + '：' + item[version]['reason'])
            details.extend(f"{e['paragraph_id']}「{e['quote']}」：{e['reason']}" for e in item[version].get('evidence', []))
        levels = [str(item[v]['level']).replace('pending', '待复核') for v in ('before', 'after')]
        lines.append('| ' + ' | '.join(map(cell, [name, *levels, '；'.join(details)])) + ' |')
    issues = assessment.get('issues', [])
    eligible = [i for i in issues if i['origin'] == 'original' and i['actionable']]
    resolved = [i for i in eligible if i['status'] == 'resolved']
    completion = f'{len(resolved) / len(eligible) * 100:.1f}%' if eligible else '无需处理'
    lines += ['', '## 确认问题处理情况', '', f'确认可处理 {len(eligible)} 处，复核解决 {len(resolved)} 处；处理完成率：{completion}。',
              '完成率表示任务完成情况，不是论文质量分。必要限定和待作者确认事项不计入分母；改后新问题单列。', '',
              '| 问题编号 | 类别 | 来源 | 状态 | 位置、依据与复核 |', '|---|---|---|---|---|']
    for i in issues:
        proofs = i.get('after_evidence', []) + i.get('before_evidence', [])
        details = '；'.join(f"{e['paragraph_id']}「{e['quote']}」：{e['reason']}" for e in proofs)
        details += '；' + i.get('verification', '')
        lines.append('| ' + ' | '.join(map(cell, [i['id'], DIMENSIONS[i['dimension']],
                     '原稿' if i['origin'] == 'original' else '改后新发现', ISSUE_STATES[i['status']], details])) + ' |')
    lines += ['', '## 辅助文本统计', '', '中文按每千汉字，英文按每千英文词分别统计；同一位置不重复匹配同类表达。只统计已识别正文。',
             '纯文本的章节分区依赖人工复核。下列变化不直接决定优劣。', '',
              '| 中文指标 | 解释 | 语言与口径 | 原稿 | 成品 |', '|---|---|---|---|---|']
    for key, (name, explanation) in LABELS.items():
        for lang, label in [('zh', '每千汉字'), ('en', '每千英文词')]:
            values = [x['metrics'][key][lang]['per_1000'] for x in (before, after)]
            values = ['不适用' if v is None else v for v in values]
            lines.append('| ' + ' | '.join(map(cell, [name, explanation, label, *values])) + ' |')
    for lang, label in [('zh', '中文'), ('en', '英文')]:
        for key, name in [('sentence_cv', '句长变化程度'), ('paragraph_cv', '段长变化程度')]:
            vals = [x['rhythm'][lang][key] for x in (before, after)]
            lines.append('| ' + ' | '.join(map(cell, [name, '变异系数仅描述节奏，不认为越大越好。', label,
                                                       *['不适用' if v is None else v for v in vals]])) + ' |')
    lines += ['', '## 内容与成品交付检查', '',
              f"- 成品逐段全文核对：{'通过' if verification['full_text_match'] else '未通过'}（{verification['paragraphs_checked']} 段）。",
              f"- 文档对象与结构：{verification['object_check']}。",
              '- 已识别令牌检查：通过；如有防御性否定措辞调整，已按清单逐处记录范围复核；不是全文事实等价证明。',
              '- 实体—指标—数值—条件—方向及必要限定语义复核：通过。',
              '- 成品视觉验收：通过。文字修改可能改变换行和分页，不承诺版式逐像素一致。',
              '- 篇级重构：仅建议，未执行。', '', '### 语义验收依据', '']
    for item in receipt['paragraph_reviews']:
        lines.append(f"- {item['paragraph_id']}：{item['evidence']}")
    lines += ['', '### 必要限定保留复核', '', receipt['caveat_review'], '',
              '### 视觉验收记录', '', receipt['visual_review']['notes'], '',
              '统计和表达评估不能抵消内容错误；任何润色引入的事实错误必须返工。']
    Path(output).write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description='请通过 workflow.py finalize 生成与成品绑定的审计报告。')
    ap.parse_args()
    ap.exit(1, '审计报告只能在最终验收通过后由 workflow.py finalize 生成。\n')


if __name__ == '__main__':
    main()
