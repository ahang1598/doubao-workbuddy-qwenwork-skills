"""Apply exact, anchored edits to a structured draft, recording both rewrite rounds."""
import argparse
import copy
import hashlib
import json
from collections import Counter
from document_model import check_model, load, save, markup_leaks
from guard import compare_text


def model_hash(model):
    return hashlib.sha256(json.dumps(model['paragraphs'], ensure_ascii=False,
                                    sort_keys=True).encode('utf-8')).hexdigest()


def apply_plan(model, plan):
    check_model(model)
    stage = plan.get('stage')
    if stage not in ('expression', 'defensive'):
        raise ValueError('修改轮次必须是 expression 或 defensive。')
    completed = model.get('completed_stages', [])
    if completed != ([] if stage == 'expression' else ['expression']):
        raise ValueError('必须先执行表达润色，再执行防御性写作专项处理；每轮仅执行一次。')
    if plan.get('base_sha256') != model_hash(model):
        raise ValueError('修改清单依据的稿件已变化。')
    result = copy.deepcopy(model)
    records = {p['id']: p for p in result['paragraphs']}
    grouped, seen = {}, set()
    for edit in plan['edits']:
        eid = edit['id']
        if not isinstance(eid, str) or not eid.strip() or eid in seen:
            raise ValueError('修改 ID 为空或重复。')
        seen.add(eid)
        p = records.get(edit['paragraph_id'])
        if p is None or not p['editable']:
            raise ValueError(f'{eid}：段落不存在或受保护。')
        start, end = edit['start'], edit['end']
        if type(start) is not int or type(end) is not int or not 0 <= start <= end <= len(p['text']):
            raise ValueError(f'{eid}：字符区间无效。')
        if p['text'][start:end] != edit['old']:
            raise ValueError(f'{eid}：指定位置与原文不符。')
        if not edit.get('reason', '').strip() or not edit.get('type', '').strip():
            raise ValueError(f'{eid}：必须填写修改类别和原因。')
        if edit['new'] == edit['old'] or any(c in edit['new'] for c in '\r\n\t'):
            raise ValueError(f'{eid}：无效修改或涉及段落/控制字符。')
        grouped.setdefault(p['id'], []).append(edit)
    corrections = {}
    edit_by_id = {edit['id']: edit for edit in plan['edits']}
    for correction in plan.get('author_corrections', []):
        edit_id = correction.get('edit_id')
        edit = edit_by_id.get(edit_id)
        if edit is None or edit_id in corrections:
            raise ValueError('作者确认更正必须唯一对应本轮中的一项修改。')
        if (correction.get('paragraph_id') != edit['paragraph_id']
                or correction.get('before') != edit['old']
                or correction.get('after') != edit['new']):
            raise ValueError(f'{edit_id}：作者确认记录与实际修改范围不符。')
        if correction.get('author_confirmed') is not True:
            raise ValueError(f'{edit_id}：事实更正必须由作者明确确认。')
        if not all(isinstance(correction.get(k), str) and correction[k].strip()
                   for k in ('confirmation', 'fact_basis')):
            raise ValueError(f'{edit_id}：需记录用户确认内容和更正依据。')
        if not compare_text(edit['old'], edit['new']):
            raise ValueError(f'{edit_id}：修改未触发受保护线索，不应使用事实更正授权。')
        corrections[edit_id] = copy.deepcopy(correction)
    correction_ids = set(corrections)
    negation_reviews = plan.get('negation_reviews', {})
    if set(negation_reviews) - set(grouped):
        raise ValueError('防御性否定复核指向了本轮未修改的段落。')
    for pid, edits in grouped.items():
        p = records[pid]
        original = p['text']
        ordered = sorted(edits, key=lambda e: (e['start'], e['end']))
        for a, b in zip(ordered, ordered[1:]):
            if a['end'] > b['start'] or a['start'] == b['start']:
                raise ValueError(f'{pid}：修改区间重叠或插入位置歧义。')
        for edit in reversed(ordered):
            p['text'] = p['text'][:edit['start']] + edit['new'] + p['text'][edit['end']:]
        if not p['text'].strip():
            raise ValueError(f'{pid}：禁止清空整个段落。')
        if markup_leaks(original, p['text']):
            raise ValueError(f'{pid}：新增 Markdown/公式源码污染。')
        diffs = compare_text(original, p['text'])
        correction_edits = [e for e in ordered if e['id'] in correction_ids]
        correction_only = original
        for edit in reversed(correction_edits):
            correction_only = (correction_only[:edit['start']] + edit['new']
                               + correction_only[edit['end']:])
        authorized = compare_text(original, correction_only)
        residual = subtract_diffs(diffs, authorized)
        if residual is None:
            raise ValueError(f'{pid}：实际线索变化超出作者确认的更正范围。')
        for edit in ordered:
            edit_diffs = compare_text(edit['old'], edit['new'])
            if edit_diffs and edit['id'] not in correction_ids and not negation_only(edit_diffs):
                raise ValueError(f"{edit['id']}：数值、引用、单位、方向或名称变化需要先向用户确认并记录事实更正。")
        if residual and not reviewed_negation(residual, negation_reviews.get(pid), original, p['text']):
            raise ValueError(f'{pid}：已识别令牌变化，需人工核查而非放行：{diffs}')
    result['completed_stages'] = completed + [stage]
    result.setdefault('edit_history', []).append({'stage': stage, 'base_sha256': model_hash(model),
                                                 'edits': copy.deepcopy(plan['edits']),
                                                 'negation_reviews': copy.deepcopy(negation_reviews),
                                                 'author_corrections': copy.deepcopy(list(corrections.values()))})
    return result


def negation_only(diffs):
    allowed = {'not', 'no', '未', '无'}
    return bool(diffs) and all(d['category'] == '方向与否定线索'
                               and all(t.lower() in allowed for t in d['removed'] + d['added'])
                               for d in diffs)


def subtract_diffs(actual, authorized):
    """Remove exactly author-confirmed token changes; return unexplained changes."""
    remaining = {d['category']: {'removed': Counter(d['removed']), 'added': Counter(d['added'])}
                 for d in actual}
    for item in authorized:
        current = remaining.setdefault(item['category'], {'removed': Counter(), 'added': Counter()})
        for side in ('removed', 'added'):
            need = Counter(item[side])
            if any(current[side][token] < count for token, count in need.items()):
                return None
            current[side] -= need
            current[side] += Counter()
    return [{'category': category, 'removed': list(values['removed'].elements()),
             'added': list(values['added'].elements())}
            for category, values in remaining.items()
            if values['removed'] or values['added']]


def reviewed_negation(diffs, review, before, after):
    # A non-claim disclaimer may lose 'not'; this is not permission to change results.
    allowed = {'not', 'no', '未', '无'}
    if not review or not diffs:
        return False
    if any(d['category'] != '方向与否定线索' or
           any(t.lower() not in allowed for t in d['removed'] + d['added']) for d in diffs):
        return False
    return (review.get('classification') in ('DEFENSIVE', 'MIXED')
            and review.get('before') == before and review.get('after') == after
            and all(isinstance(review.get(k), str) and review[k].strip()
                    for k in ('reason', 'preserved_scope', 'issue_id')))


def main():
    ap = argparse.ArgumentParser(description='按指定段落与字符位置应用一轮修改，输出 JSON。')
    ap.add_argument('input')
    ap.add_argument('plan')
    ap.add_argument('output')
    args = ap.parse_args()
    try:
        result = apply_plan(load(args.input), load(args.plan))
        save(args.output, result)
    except (ValueError, KeyError, TypeError) as exc:
        ap.exit(1, f'修改未应用：{exc}\n')
    print('修改清单已全部应用到结构化稿件；尚未交付。')


if __name__ == '__main__':
    main()
