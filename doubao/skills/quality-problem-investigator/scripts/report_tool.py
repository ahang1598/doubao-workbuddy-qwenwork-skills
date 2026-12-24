#!/usr/bin/env python3
"""Validate evidence-linked quality cases; render local MD/HTML. No network or inference."""
import argparse
import html
import json
import re
import sys
from pathlib import Path

TYPES = {'troubleshooting': '现场排查与改善方案', 'rca': '根因回溯报告', '8d': '8D质量改善报告', 'fa': 'FA失效分析记录'}
STAGES = {'draft': '草稿', 'pending_verification': '待验证', 'review_ready': '供质量人员审阅（非批准）'}
CAUSES = {'reported': '来源已有声明', 'hypothesis': '待验证假设', 'verified': '有验证证据', 'rejected': '被证据否定'}
ACTION_STATUS = {'proposed': '建议', 'planned': '计划', 'implemented': '已实施', 'pending_verification': '待验证', 'verified': '有效性有验证证据'}
ACTION_TYPES = {'containment': '临时遏制', 'correction': '当前问题修正', 'corrective': '消除原因', 'preventive': '防止相似问题'}
METHODS = {'five_whys': '5Why', 'fishbone': '鱼骨图', 'hypothesis_checklist': '原因与验证清单', 'existing_only': '只整理已有分析'}
REQUIRED_SECTIONS = {
    'troubleshooting': ['现场问题与影响', '可能原因', '排查顺序与验证方法', '临时处理与改善建议', '待补信息'],
    'rca': ['问题定义与范围', '时间线与事实', '原因分析过程', '证据与当前结论', '改善与验证计划'],
    '8d': ['D0 准备与应急响应', 'D1 团队与职责', 'D2 问题描述与范围', 'D3 临时遏制措施', 'D4 发生及逃逸原因', 'D5 永久纠正措施选择与验证', 'D6 实施与效果确认', 'D7 防止再发与标准化', 'D8 总结与团队认可'],
    'fa': ['样品与失效现象', '背景工况与时间线', '检测与试验记录', '失效机理与候选原因', '验证与排除过程', '当前结论与局限', '行动项与补测计划'],
}


def validate(case):
    errors, warnings = [], []
    if not isinstance(case, dict):
        return {'valid': False, 'errors': ['案件顶层必须是对象'], 'warnings': [], 'meaning': '仅结构校验，不认证因果'}

    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())

    def array(obj, key, where):
        value = obj.get(key)
        if not isinstance(value, list):
            errors.append(f'{where}.{key}必须是数组')
            return []
        return value

    # Guard enum lookups before dictionary/set membership: malformed JSON must
    # produce validation errors, not unhashable-type exceptions.
    enum_fields = [(case, 'output_type', 'case'), (case, 'stage', 'case')]
    for key in ['causes', 'actions']:
        items = case.get(key, [])
        if isinstance(items, list):
            for i, item in enumerate(items):
                if isinstance(item, dict):
                    for field in (['status', 'basis'] if key == 'causes' else ['status', 'basis', 'type']):
                        enum_fields.append((item, field, f'{key}[{i}]'))
    analysis_input = case.get('analysis', {})
    if isinstance(analysis_input, dict) and isinstance(analysis_input.get('five_whys', []), list):
        for i, step in enumerate(analysis_input.get('five_whys', [])):
            if isinstance(step, dict):
                enum_fields.append((step, 'status', f'Why{i + 1}'))
    for item, key, where in enum_fields:
        if not isinstance(item.get(key), str):
            errors.append(f'{where}.{key}必须是字符串')
    if not isinstance(case.get('summary'), str):
        errors.append('summary必须是字符串')
    if errors:
        return {'valid': False, 'errors': errors, 'warnings': warnings,
                'meaning': '仅结构、引用与阶段校验，不认证根因、有效性或合规'}

    if not nonempty(case.get('title')):
        errors.append('title不能为空')
    if case.get('output_type') not in TYPES:
        errors.append('output_type无效')
    if case.get('stage') not in STAGES:
        errors.append('stage无效')
    methods = array(case, 'methods', 'case')
    if not methods or any(not isinstance(m, str) or m not in METHODS for m in methods):
        errors.append('methods必须为有效方法的非空数组')
    if len([m for m in methods if m == 'existing_only']) and methods != ['existing_only']:
        errors.append('existing_only不能和其他方法组合')
    strict = methods == ['existing_only']
    lists = {key: array(case, key, 'case') for key in ['facts', 'evidence', 'causes', 'actions', 'gaps', 'sections']}
    maps = {}
    for key in ['facts', 'evidence', 'causes', 'actions']:
        maps[key] = {}
        for i, item in enumerate(lists[key]):
            if not isinstance(item, dict):
                errors.append(f'{key}[{i}]必须是对象')
                continue
            ident = item.get('id')
            if not nonempty(ident):
                errors.append(f'{key}[{i}].id不能为空')
            elif ident in maps[key]:
                errors.append(f'{key}中id重复:{ident}')
            else:
                maps[key][ident] = item

    def refs(item, key, target, where, required=False):
        values = item.get(key, [])
        if not isinstance(values, list) or any(not nonempty(v) for v in values):
            errors.append(f'{where}.{key}必须是字符串数组')
            return []
        if required and not values:
            errors.append(f'{where}.{key}缺少引用')
        for ref in values:
            if ref not in maps[target]:
                errors.append(f'{where}.{key}引用不存在:{ref}')
        return values

    def verification(value, where):
        if not isinstance(value, dict):
            errors.append(f'{where}必须包含验证对象')
            return
        for key in ['method', 'result']:
            if not nonempty(value.get(key)):
                errors.append(f'{where}.{key}缺少客观验证记录')
        if value.get('objective') is not True:
            errors.append(f'{where}.objective必须为true；结构校验不能核实其真实性')
        refs(value, 'evidence_ids', 'evidence', where, True)

    for ident, e in maps['evidence'].items():
        for key in ['source', 'location', 'content', 'kind']:
            if not nonempty(e.get(key)):
                errors.append(f'证据{ident}.{key}不能为空')
    for ident, f in maps['facts'].items():
        if not nonempty(f.get('text')):
            errors.append(f'事实{ident}.text不能为空')
        refs(f, 'evidence_ids', 'evidence', ident, True)
    if not maps['facts']:
        warnings.append('尚无可追溯事实，请补充问题与来源')
    for ident, c in maps['causes'].items():
        if not nonempty(c.get('description')):
            errors.append(f'原因{ident}.description不能为空')
        if c.get('status') not in CAUSES:
            errors.append(f'原因{ident}.status无效')
        if c.get('basis') not in {'source', 'inference'}:
            errors.append(f'原因{ident}.basis无效')
        if strict and c.get('basis') != 'source':
            errors.append(f'原因{ident}:只整理已有分析时不得新增推断')
        refs(c, 'phenomenon_ids', 'facts', ident, True)
        refs(c, 'evidence_ids', 'evidence', ident, c.get('status') in {'reported', 'verified', 'rejected'})
        if 'verification' in c:
            if not isinstance(c['verification'], dict):
                errors.append(f'原因{ident}.verification必须是对象')
            else:
                for field in ['method', 'result']:
                    if field in c['verification'] and not isinstance(c['verification'][field], str):
                        errors.append(f'原因{ident}.verification.{field}必须是字符串')
                refs(c['verification'], 'evidence_ids', 'evidence', f'原因{ident}.verification')
        if c.get('status') == 'verified':
            verification(c.get('verification'), f'原因{ident}.verification')
        elif c.get('status') in {'hypothesis', 'reported'}:
            warnings.append(f'原因{ident}尚未被本次证据确认')
        if c.get('status') == 'hypothesis':
            has_recorded_gap = any(
                isinstance(g, dict) and nonempty(g.get('description'))
                and g.get('blocking') is True for g in lists['gaps']
            )
            if not has_recorded_gap:
                errors.append(f'原因{ident}为待验证假设，必须在gaps记录阻塞补证缺口')
    for ident, a in maps['actions'].items():
        if not nonempty(a.get('description')):
            errors.append(f'措施{ident}.description不能为空')
        if a.get('type') not in ACTION_TYPES or a.get('status') not in ACTION_STATUS:
            errors.append(f'措施{ident}类型或状态无效')
        if a.get('basis') not in {'source', 'proposal'}:
            errors.append(f'措施{ident}.basis无效')
        if strict and a.get('basis') != 'source':
            errors.append(f'措施{ident}:只整理已有分析时不得新增建议')
        cause_refs = refs(a, 'cause_ids', 'causes', ident, a.get('type') in {'corrective', 'preventive'})
        fact_refs = refs(a, 'phenomenon_ids', 'facts', ident)
        if not cause_refs and not fact_refs:
            errors.append(f'措施{ident}必须关联原因或现象')
        for key in ['owner', 'due_date', 'success_criteria', 'verification_method']:
            if not nonempty(a.get(key)):
                warnings.append(f'措施{ident}.{key}待补')
        if a.get('status') in {'implemented', 'verified'}:
            refs(a, 'implementation_evidence_ids', 'evidence', ident, True)
        if a.get('status') == 'verified':
            verification(a.get('effectiveness'), f'措施{ident}.effectiveness')
    for i, g in enumerate(lists['gaps']):
        if not isinstance(g, dict) or not nonempty(g.get('description')) or not isinstance(g.get('blocking'), bool):
            errors.append(f'gaps[{i}]需包含description与布尔blocking')
    for i, s in enumerate(lists['sections']):
        if not isinstance(s, dict) or not nonempty(s.get('heading')) or not isinstance(s.get('body'), str):
            errors.append(f'sections[{i}]需包含heading与字符串body')
    analysis = case.get('analysis', {})
    if not isinstance(analysis, dict):
        errors.append('analysis必须是对象')
        analysis = {}
    steps = analysis.get('five_whys', [])
    if not isinstance(steps, list):
        errors.append('analysis.five_whys必须是数组')
        steps = []
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            errors.append(f'Why{i+1}必须是对象')
            continue
        if not nonempty(step.get('question')) or not nonempty(step.get('answer')):
            errors.append(f'Why{i+1}问题或回答为空')
        if step.get('status') not in {'reported', 'hypothesis', 'verified'}:
            errors.append(f'Why{i+1}.status无效')
        if strict and step.get('status') == 'hypothesis':
            errors.append('existing_only不得新增Why假设')
        refs(step, 'evidence_ids', 'evidence', f'Why{i+1}', step.get('status') != 'hypothesis')
    branches = analysis.get('fishbone', [])
    if not isinstance(branches, list):
        errors.append('analysis.fishbone必须是数组')
        branches = []
    for i, branch in enumerate(branches):
        if not isinstance(branch, dict) or not nonempty(branch.get('category')):
            errors.append(f'fishbone[{i}]类别无效')
            continue
        refs(branch, 'causes', 'causes', f'fishbone[{i}]')
    if 'five_whys' in methods and not steps:
        warnings.append('尚无5Why过程；请补证，不自动凑五层')
    if 'fishbone' in methods and not branches:
        warnings.append('尚无鱼骨分支；请补相关材料')
    if case.get('stage') == 'review_ready':
        if 'five_whys' in methods and not steps:
            errors.append('review_ready必须包含所选5Why的分析过程')
        if 'fishbone' in methods and not any(
            isinstance(b, dict) and isinstance(b.get('causes'), list) and b['causes']
            for b in branches
        ):
            errors.append('review_ready必须包含所选鱼骨图的有效原因分支')
        values = list(maps['causes'].values())
        if not any(c.get('status') == 'verified' for c in values):
            errors.append('review_ready至少需要一个有客观验证记录的原因')
        if any(c.get('status') not in {'verified', 'rejected'} for c in values):
            errors.append('review_ready不能包含未验证原因')
        if any(isinstance(g, dict) and g.get('blocking') for g in lists['gaps']):
            errors.append('review_ready不能有阻塞缺口')
        if any(s.get('status') != 'verified' for s in steps if isinstance(s, dict)):
            errors.append('review_ready中的Why链必须有证据确认')
    if any(isinstance(g, dict) and g.get('blocking') for g in lists['gaps']):
        warnings.append('存在阻塞缺口，只能交付明确标记的阶段稿')
    return {'valid': not errors, 'errors': errors, 'warnings': warnings, 'meaning': '仅结构、引用与阶段校验，不认证根因、有效性或合规'}


def paragraphs(case):
    out = []
    def add(h, body):
        out.append((h, str(body or '未提供/待补证')))
    add('摘要', case.get('summary'))
    for expected in REQUIRED_SECTIONS[case['output_type']]:
        match = [s for s in case['sections'] if s['heading'] == expected]
        if case['output_type'] == '8d' and not match:
            code = expected.split()[0]
            match = [s for s in case['sections'] if re.match(r'^' + code + r'(?:\b|\s|[:：])', s['heading'])]
        add(expected, '\n\n'.join(s['body'] for s in match) if match else '未开展/待补证；未生成任何完成声明')
    for section in case['sections']:
        if section['heading'] not in REQUIRED_SECTIONS[case['output_type']] and not (case['output_type'] == '8d' and re.match(r'^D[0-8](?:\b|\s|[:：])', section['heading'])):
            add(section['heading'], section['body'])
    add('事实与来源', '\n'.join(f"[{f['id']}] {f['text']}（证据：{', '.join(f['evidence_ids'])}）" for f in case['facts']))
    analysis = case.get('analysis', {})
    for i, step in enumerate(analysis.get('five_whys', []), 1):
        add(f'Why {i} · {CAUSES[step["status"]]}', f"问：{step['question']}\n答：{step['answer']}\n证据：{', '.join(step.get('evidence_ids', [])) or '待补'}")
    for branch in analysis.get('fishbone', []):
        add('鱼骨分支 · ' + branch['category'], '原因：' + (', '.join(branch.get('causes', [])) or '未提供相关材料'))
    for c in case['causes']:
        v = c.get('verification', {}) or {}
        add(f"原因 {c['id']} · {CAUSES[c['status']]}", f"{c['description']}\n对应现象：{', '.join(c['phenomenon_ids'])}\n证据：{', '.join(c.get('evidence_ids', [])) or '待补'}\n验证方法：{v.get('method') or '待补'}\n验证结果：{v.get('result') or '未验证'}\n验证证据：{', '.join(v.get('evidence_ids', [])) or '待补'}")
    for a in case['actions']:
        effect = a.get('effectiveness') if isinstance(a.get('effectiveness'), dict) else {}
        add(f"措施 {a['id']} · {ACTION_STATUS[a['status']]}", f"{a['description']}\n类型：{ACTION_TYPES[a['type']]}\n关联原因：{', '.join(a.get('cause_ids', [])) or '无/按现象遏制'}\n关联现象：{', '.join(a.get('phenomenon_ids', [])) or '无'}\n负责人：{a.get('owner') or '待指定'}\n目标日期：{a.get('due_date') or '待指定'}\n成功标准：{a.get('success_criteria') or '待补'}\n验证方式：{a.get('verification_method') or '待补'}\n实施证据：{', '.join(a.get('implementation_evidence_ids', [])) or '未提供'}\n有效性验证方法：{effect.get('method') or '未开展/待补证'}\n有效性验证结果：{effect.get('result') or '未验证'}\n有效性验证证据：{', '.join(effect.get('evidence_ids', [])) or '待补'}")
    add('待补信息', '\n'.join(('阻塞：' if g['blocking'] else '补充：') + g['description'] for g in case['gaps']) or '无已记录缺口；不代表已审批')
    for e in case['evidence']:
        add(f"证据 {e['id']} · {e['kind']}", f"来源：{e['source']}\n位置：{e['location']}\n内容：{e['content']}")
    add('使用边界', '本报告基于所列材料生成。结构校验不验证证据真实性，不认证根因、产品放行、合规或案件关闭。所有建议与已验证结果按状态区分，最终由质量人员审核。')
    return out


def render(case, fmt):
    entries = paragraphs(case)
    if fmt == 'md':
        title = case['title'].replace('\n', ' ')
        lines = [f'# {title}', '', f"结果：{TYPES[case['output_type']]} | 阶段：{STAGES[case['stage']]}", f"方法：{'、'.join(METHODS[m] for m in case['methods'])}", '']
        for heading, body in entries:
            lines.extend(['## ' + heading.replace('\n', ' '), '', body, ''])
        return '\n'.join(lines)
    esc = html.escape
    sections = ''.join('<section><h2>' + esc(h) + '</h2><p>' + esc(b).replace('\n', '<br>') + '</p></section>' for h, b in entries)
    return ('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;unsafe-inline&#39;; img-src data:; base-uri &#39;none&#39;; form-action &#39;none&#39;">'
            '<title>' + esc(case['title']) + '</title><style>body{max-width:1000px;margin:32px auto;padding:0 24px;color:#203346;background:#f5f7f9;font:16px/1.7 system-ui,sans-serif}header,section{background:white;padding:20px 28px;margin:16px 0;border:1px solid #dbe3e9;border-radius:10px}h1{font-size:28px}h2{font-size:19px;color:#146b74}p{overflow-wrap:anywhere}small{color:#566775}@media print{body{background:white;margin:0}section{break-inside:avoid;border-radius:0}}</style>'
            '<header><h1>' + esc(case['title']) + '</h1><p>' + esc(TYPES[case['output_type']] + ' · ' + STAGES[case['stage']]) + '</p><small>' + esc('、'.join(METHODS[m] for m in case['methods'])) + '</small></header>' + sections + '</html>')


def load(path):
    p = Path(path)
    if p.stat().st_size > 10_000_000:
        raise ValueError('案件JSON超过10MB，请保留所需证据摘要而非全部附件')
    return json.loads(p.read_text(encoding='utf-8-sig'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('validate'); check.add_argument('case')
    build = sub.add_parser('render'); build.add_argument('case'); build.add_argument('--format', choices=['md', 'html'], default='md'); build.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        case = load(args.case)
        result = validate(case)
        if not result['valid']:
            print(json.dumps({'error': '案件校验失败', 'validation': result}, ensure_ascii=False, indent=2), file=sys.stderr)
            return 2
        if args.command == 'validate':
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        out = Path(args.output)
        if out.is_symlink():
            raise ValueError('输出路径不得是符号链接')
        with out.open('x', encoding='utf-8') as f:
            f.write(render(case, args.format))
        print(json.dumps({'output': str(out.resolve()), 'format': args.format, 'stage': case['stage'], 'warnings': result['warnings'], 'meaning': result['meaning']}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
