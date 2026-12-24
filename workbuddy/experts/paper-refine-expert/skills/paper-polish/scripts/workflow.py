"""Initialize runs and gate delivery on final-file checks plus model acceptance receipts."""
import argparse
from pathlib import Path
from document_model import extract, load, save, digest, word_root, word_paragraphs, visible_text
from edits import model_hash
from reassemble import validate_target
from fidelity_guard import compare as fidelity_compare
from signals import compute
from logic_check import check
from audit import DIMENSIONS, evidence, render, validate_assessment
from diff_report import build_report, cell


def initialize(source, run):
    run = Path(run).resolve()
    if run.exists():
        raise ValueError('运行目录已存在，避免覆盖旧报告。')
    model = extract(source)
    work = run / '_work'
    work.mkdir(parents=True)
    save(work / 'config.json', {'source': model['source'], 'schema': 2})
    save(work / 'source.json', model)
    save(work / 'signals_before.json', compute(model))
    save(work / 'logic_before.json', check(model))
    save(work / 'expression_plan.json', {'stage': 'expression', 'base_sha256': model_hash(model), 'edits': []})
    save(work / 'assessment.json', {'dimensions': {key: {
        v: {'level': 'pending', 'reason': '待逐段检查', 'evidence': []} for v in ('before', 'after')}
        for key in DIMENSIONS}, 'issues': []})
    return run


def refresh(run):
    work = Path(run) / '_work'
    target = load(work / 'defensive.json')
    validate_target(load(work / 'source.json'), target)
    save(work / 'logic_after.json', check(target))
    save(work / 'signals_after.json', compute(target))


def validate_receipt(receipt, verification, original, target, output):
    if receipt.get('output_sha256') != digest(output) or verification['output_sha256'] != digest(output):
        raise ValueError('验收记录与当前成品不对应。')
    if receipt.get('semantic_status') != 'PASS' or not receipt.get('caveat_review', '').strip():
        raise ValueError('缺少语义/必要限定复核。')
    changed = {a['id'] for a, b in zip(original['paragraphs'], target['paragraphs']) if a['text'] != b['text']}
    reviews = receipt.get('paragraph_reviews', [])
    if {r['paragraph_id'] for r in reviews} != changed or len(reviews) != len(changed):
        raise ValueError('必须逐一复核全部已改段落，禁止仅抽查。')
    for item in reviews:
        if item.get('status') != 'PASS' or not item.get('evidence', '').strip():
            raise ValueError('改动段落缺少语义验收依据。')
    visual = receipt.get('visual_review', {})
    if visual.get('status') != 'PASS' or not visual.get('notes', '').strip():
        raise ValueError('缺少成品视觉验收。')
    if not visual.get('renderer', '').strip() or not visual.get('method', '').strip():
        raise ValueError('视觉验收须记录实际使用的文档查看器和检查方式。')
    pages = visual.get('pages', [])
    if type(visual.get('page_count')) is not int or visual['page_count'] < 1 or len(pages) != visual['page_count']:
        raise ValueError('视觉记录必须覆盖全部渲染页。')
    if len({p['path'] for p in pages}) != len(pages):
        raise ValueError('视觉验收页重复。')
    for page in pages:
        if page.get('status') != 'PASS' or not page.get('notes', '').strip():
            raise ValueError('存在未验收页面。')
        image = Path(page['path'])
        if not image.is_file() or digest(image) != page['sha256']:
            raise ValueError('渲染页面不存在或已变化。')


def report_logic(data, original, target, before_leads, after_leads):
    if data.get('checked_dimensions') != ['L1', 'L2', 'L3', 'L4']:
        raise ValueError('逻辑审查须覆盖四类问题。')
    if not data.get('before_summary', '').strip() or not data.get('after_summary', '').strip():
        raise ValueError('缺少改前或改后逻辑审查说明。')
    for key, leads in [('before_lead_reviews', before_leads), ('after_lead_reviews', after_leads)]:
        reviews = data.get(key, [])
        if {r['id'] for r in reviews} != {r['id'] for r in leads['leads']} or len(reviews) != len(leads['leads']):
            raise ValueError('逻辑脚本线索未逐条复核。')
        if any(r.get('verdict') not in ('confirmed', 'reasonable_difference', 'author_review')
               or not r.get('reason', '').strip() for r in reviews):
            raise ValueError('逻辑线索复核缺少结论或依据。')
    lines = ['# 逻辑审查报告', '', '原稿问题仅诊断，不自动修改数据或补造证据。润色引入的错误必须修复。', '',
             '## 改前审查', '', data['before_summary'], '', '## 改后复核', '', data['after_summary'], '',
             '| 编号 | 类别 | 来源 | 当前状态 | 证据与说明 |', '|---|---|---|---|---|']
    ids = set()
    states = {'remaining': '仍存在', 'resolved': '已解决', 'author_review': '待作者确认', 'introduced_fixed': '润色引入，已修复'}
    for issue in data.get('issues', []):
        if not issue['id'] or issue['id'] in ids or issue['type'] not in ('L1', 'L2', 'L3', 'L4'):
            raise ValueError('逻辑问题编号重复或类别无效。')
        ids.add(issue['id'])
        if issue['origin'] not in ('original', 'introduced') or issue['status'] not in states:
            raise ValueError('逻辑问题来源或状态无效。')
        if issue['origin'] == 'introduced' and issue['status'] != 'introduced_fixed':
            raise ValueError('润色引入的逻辑错误尚未修复，禁止交付。')
        evidence(issue.get('before_evidence', []), original)
        evidence(issue.get('after_evidence', []), target)
        if not issue.get('reason', '').strip():
            raise ValueError('逻辑问题缺少说明。')
        if issue['origin'] == 'original' and not issue.get('before_evidence'):
            raise ValueError('原稿逻辑问题缺少定位证据。')
        if issue['status'] in ('remaining', 'author_review') and not issue.get('after_evidence'):
            raise ValueError('当前逻辑问题缺少成品定位证据。')
        proofs = issue.get('before_evidence', []) + issue.get('after_evidence', [])
        detail = issue['reason'] + '；' + '；'.join(f"{e['paragraph_id']}「{e['quote']}」" for e in proofs)
        lines.append('| ' + ' | '.join(map(cell, [issue['id'], issue['type'], '原稿' if issue['origin'] == 'original' else '润色引入', states[issue['status']], detail])) + ' |')
    lines += ['', '## 脚本线索复核', '']
    for key, label in [('before_lead_reviews', '原稿'), ('after_lead_reviews', '成品')]:
        leads = before_leads if key == 'before_lead_reviews' else after_leads
        by_id = {lead['id']: lead for lead in leads['leads']}
        for r in data[key]:
            if r['verdict'] in ('confirmed', 'author_review'):
                if not r.get('issue_ids') or not set(r['issue_ids']).issubset(ids):
                    raise ValueError('确认或待作者判断的逻辑线索必须关联报告问题编号。')
            verdict = {'confirmed': '确认问题', 'reasonable_difference': '合理差异或误报', 'author_review': '待作者确认'}[r['verdict']]
            location = '；'.join(f"{e['paragraph_id']}「{e['quote']}」" for e in by_id[r['id']]['evidence'])
            lines.append(f"- {label} {r['id']}：{verdict}；{r['reason']}；{location}")
    return '\n'.join(lines) + '\n'


def report_structure(data, target):
    if data.get('executed') is not False or not data.get('conclusion', '').strip():
        raise ValueError('结构复核必须明确未执行重构，并给出结论。')
    suggestions = data.get('suggestions', [])
    lines = ['# 结构复核与重构建议', '', f'结构结论：建议调整 {len(suggestions)} 处；本次未执行章节或跨段落重构。', '', data['conclusion'], '',
             '| 编号 | 位置与原文 | 当前问题 | 调整建议 | 论证影响 | 作者需确认 | 执行状态 |', '|---|---|---|---|---|---|---|']
    ids = set()
    for s in suggestions:
        if not s['id'] or s['id'] in ids:
            raise ValueError('结构建议 ID 为空或重复。')
        ids.add(s['id'])
        evidence(s['evidence'], target)
        if not s['evidence'] or any(not s.get(k, '').strip() for k in ('problem', 'proposal', 'impact', 'author_action')):
            raise ValueError('结构建议缺原文依据或说明。')
        location = '；'.join(f"{e['paragraph_id']}「{e['quote']}」" for e in s['evidence'])
        lines.append('| ' + ' | '.join(map(cell, [s['id'], location, s['problem'], s['proposal'], s['impact'], s['author_action'], '仅建议，未执行'])) + ' |')
    return '\n'.join(lines) + '\n'


def finalize(run):
    run = Path(run).resolve()
    work, output = run / '_work', run / 'final.docx'
    save(work / 'delivery.json', {'status': 'pending'})
    original, target = load(work / 'source.json'), load(work / 'defensive.json')
    validate_target(original, target)
    if digest(original['source']) != original['source_sha256']:
        raise ValueError('原稿已变化。')
    verification, receipt = load(work / 'verification.json'), load(work / 'acceptance.json')
    if verification.get('status') != 'PASS' or verification.get('source_sha256') != original['source_sha256']:
        raise ValueError('缺少有效回填检查。')
    validate_receipt(receipt, verification, original, target, output)
    if [visible_text(p) for p in word_paragraphs(word_root(output))] != [p['text'] for p in target['paragraphs']]:
        raise ValueError('最终成品已变化，全文核对失败。')
    if original['mode'] == 'word-copy':
        ok, diffs = fidelity_compare(original['source'], output)
        if not ok:
            raise ValueError(f'最终对象检查失败：{diffs}')
    assessment = load(work / 'assessment.json')
    validate_assessment(assessment, original, target)
    if any(v['level'] == 'pending' for d in assessment['dimensions'].values() for v in d.values()):
        raise ValueError('表达评估尚未完成。')
    if any(i['status'] == 'new' for i in assessment['issues']):
        raise ValueError('改后新问题尚未解决，请处理或明确待作者确认。')
    logic = report_logic(load(work / 'logic_review.json'), original, target, check(original), check(target))
    structure = report_structure(load(work / 'structure_review.json'), target)
    names = {'final.docx', 'changes_report.md', 'audit_report.md', 'logic_review.md', 'structure_review.md', '_work'}
    if any(p.name not in names for p in run.iterdir()):
        raise ValueError('交付目录存在非交付文件，请移入内部目录。')
    # All gates passed before publishing reports.
    build_report(original, target, run / 'changes_report.md')
    (run / 'logic_review.md').write_text(logic, encoding='utf-8')
    (run / 'structure_review.md').write_text(structure, encoding='utf-8')
    render(original, target, assessment, verification, receipt, run / 'audit_report.md')
    save(work / 'delivery.json', {'status': 'ready',
                                 'files': {name: digest(run / name) for name in sorted(names - {'_work'})}})
    return sorted(names - {'_work'})


def main():
    ap = argparse.ArgumentParser(description='模型负责诊断与改写，脚本负责定位与交付门禁。')
    sub = ap.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    init.add_argument('source')
    init.add_argument('run')
    for name in ('refresh', 'finalize'):
        p = sub.add_parser(name)
        p.add_argument('run')
    args = ap.parse_args()
    try:
        if args.command == 'init':
            initialize(args.source, args.run)
            print('运行已初始化。请按规则执行两轮诊断与改写。')
        elif args.command == 'refresh':
            refresh(args.run)
            print('改后统计与逻辑线索已更新。')
        else:
            print('交付门禁通过：' + '、'.join(finalize(args.run)))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        ap.exit(1, f'流程停止：{exc}\n')


if __name__ == '__main__':
    main()
