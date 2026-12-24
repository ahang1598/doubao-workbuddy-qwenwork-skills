#!/usr/bin/env python3
"""Read actual input/output files; verify bindings, not legal/clinical correctness."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser

PROFILE = 'clinical'
ROLES = {'input', 'reference', 'execution_record', 'decision_record'}
STATES = {'fact', 'proposal', 'unknown', 'completed_action'}
N = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def normalized(text):
    return re.sub(r'\s+', '', text)

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()

def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))

def save(path, value):
    pathlib.Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def require(condition, message):
    if not condition:
        raise ValueError(message)

class HtmlText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.tables, self.table, self.row, self.cell = [], [], None, None, None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style'}:
            self.skip += 1
        if self.skip:
            return
        if tag == 'table' and self.table is None:
            self.table = []
        if tag == 'tr' and self.table is not None:
            self.row = []
        if tag in {'td', 'th'} and self.row is not None:
            self.cell = []
        if tag in {'p', 'br', 'div', 'tr', 'li', 'h1', 'h2', 'h3'}:
            self.text.append('\n')

    def handle_endtag(self, tag):
        if tag in {'script', 'style'}:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in {'td', 'th'} and self.cell is not None:
            self.row.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr' and self.row is not None:
            self.table.append(self.row)
            self.row = None
        if tag == 'table' and self.table is not None:
            self.tables.append(self.table)
            self.table = None

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)
            if self.cell is not None:
                self.cell.append(data)

def markdown_tables(text):
    tables, current = [], []
    for line in text.splitlines() + ['']:
        if line.strip().startswith('|') and line.strip().endswith('|'):
            row = [s.strip().replace('\\|', '|') for s in re.split(r'(?<!\\)\|', line.strip())[1:-1]]
            if not all(re.fullmatch(r':?-{3,}:?', s) for s in row):
                current.append(row)
        elif current:
            tables.append(current)
            current = []
    return tables

def read_document(path):
    path = pathlib.Path(path).resolve()
    raw = path.read_bytes()
    require(len(raw) <= 64 * 1024 * 1024, '文件过大，请按原始页段拆分读取：' + path.name)
    suffix, text, tables, method = path.suffix.lower(), '', [], 'utf8'
    if suffix == '.docx':
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            doc = ET.fromstring(z.read('word/document.xml'))
        text = '\n'.join(''.join(t.text or '' for t in p.findall('.//w:t', N)) for p in doc.findall('.//w:p', N))
        for table in doc.findall('.//w:tbl', N):
            tables.append([[' '.join(t.text or '' for t in cell.findall('.//w:t', N)) for cell in row.findall('w:tc', N)] for row in table.findall('w:tr', N)])
        method = 'docx_xml_text_and_tables'
    elif suffix == '.pdf':
        method = 'pdf_text'
        try:
            from pypdf import PdfReader
            text = '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(raw)).pages)
        except ImportError:
            executable = shutil.which('pdftotext')
            if executable:
                run = subprocess.run([executable, str(path), '-'], capture_output=True, timeout=60)
                if run.returncode == 0:
                    text = run.stdout.decode('utf-8', errors='replace')
        if not text.strip():
            method = 'pdf_requires_ocr_or_visual_read'
    elif suffix in {'.html', '.htm'}:
        parser = HtmlText()
        parser.feed(raw.decode('utf-8-sig'))
        text, tables, method = ''.join(parser.text), parser.tables, 'html_text_and_tables'
    elif suffix == '.csv':
        text = raw.decode('utf-8-sig')
        tables = [list(csv.reader(io.StringIO(text)))]
    elif suffix in {'.txt', '.md', '.json', '.xml', '.tsv'}:
        text = raw.decode('utf-8-sig')
        tables = markdown_tables(text)
    else:
        method = 'format_requires_explicit_text_export'
    return {'path': str(path), 'sha256': digest(raw), 'bytes': len(raw), 'text': text,
            'tables': tables, 'method': method, 'text_available': bool(text.strip())}

def freeze(task_path, plan_path, lock_path):
    plan = load(plan_path)
    task = read_document(task_path)
    require(task['text_available'], '原任务必须可读取')
    require(isinstance(plan.get('requirements'), list) and plan['requirements'], '先从原任务列出必要交付项')
    require(isinstance(plan.get('sources'), list) and plan['sources'], '列出实际输入或参考文件')
    for item in plan['requirements']:
        require(item.get('id') and item.get('task_quote') and normalized(item['task_quote']) in normalized(task['text']), '交付要求必须引用原任务，不接受自造验收要求')
    sources, ids = [], set()
    for item in plan['sources']:
        sid, role = item.get('id'), item.get('role')
        require(sid and sid not in ids and role in ROLES, '来源ID唯一，role为input/reference/execution_record/decision_record')
        ids.add(sid)
        doc = read_document(item['path'])
        record = {k: doc[k] for k in ['path', 'sha256', 'bytes', 'method', 'text_available']}
        record.update({'id': sid, 'role': role})
        if item.get('extracted_path'):
            ext = read_document(item['extracted_path'])
            require(ext['text_available'], '外部提取文本为空')
            record['external_extraction'] = {k: ext[k] for k in ['path', 'sha256', 'method']}
            record['external_extraction']['verification'] = '引文仅与此文本匹配；原件页图和提取完整性仍需另核'
        sources.append(record)
    require(len({q['id'] for q in plan['requirements']}) == len(plan['requirements']), '交付要求ID重复')
    for group in plan.get('comparison_groups', []):
        require(group.get('id') and group.get('members') and len(group['members']) == len(set(group['members'])), '核对组需要ID和不重复的文档成员')
    value = {'schema_version': 1, 'profile': PROFILE, 'created_at': dt.datetime.now(dt.timezone.utc).isoformat(),
             'task': {k: task[k] for k in ['path', 'sha256']}, 'contract': plan, 'sources': sources}
    value['lock_digest'] = digest(canonical(value))
    save(lock_path, value)
    return {'status': 'input_files_read_and_locked', 'profile': PROFILE, 'sources': len(sources),
            'unreadable_sources': [s['id'] for s in sources if not s['text_available'] and not s.get('external_extraction')],
            'limitations': '锁定文件和要求不证明模型已理解资料，也不证明提取或专业判断正确。'}

def check(lock, audit):
    findings, review, evidence_pairs = [], [], []
    def fail(key, message):
        findings.append({'id': key, 'message': message})
    expected = lock.get('lock_digest')
    original = {k: v for k, v in lock.items() if k != 'lock_digest'}
    require(expected == digest(canonical(original)), '输入锁发生变化，不能用修改后的预期值自证通过')
    require(lock['profile'] == PROFILE, '核验器和冻结任务类型不一致')
    task = read_document(lock['task']['path'])
    require(task['sha256'] == lock['task']['sha256'], '原任务已改变，应重新明确任务范围')
    sources, artifacts = {}, {}
    for item in lock['sources']:
        doc = read_document(item['path'])
        if doc['sha256'] != item['sha256']:
            fail(item['id'], '原始来源文件内容已改变')
        doc['role'] = item['role']
        if item.get('external_extraction'):
            ext = read_document(item['external_extraction']['path'])
            if ext['sha256'] != item['external_extraction']['sha256']:
                fail(item['id'], '外部提取文本在冻结后改变')
            doc['text'] = ext['text']
            review.append({'id': item['id'], 'reason': '引用基于外部提取文本，仍须核原件页图及提取完整性'})
        elif not doc['text_available']:
            review.append({'id': item['id'], 'reason': '原始来源未取得可核正文，须说明适用范围和未读取对结论的影响'})
        sources[item['id']] = doc
    require(audit.get('artifacts'), '必须读取实际最终交付物，不接受只检查工作记录')
    for item in audit['artifacts']:
        require(item.get('id') and item['id'] not in artifacts, '最终文件ID缺失或重复')
        doc = read_document(item['path'])
        require(doc['path'] not in [s['path'] for s in sources.values()], '原输入文件不能冒充最终交付物')
        artifacts[item['id']] = doc
        if not doc['text_available']:
            fail(item['id'], '最终文件正文无法读取，不能声明成品核验完成')

    def ref(item, collection, label):
        key = item.get('id')
        require(key in collection and isinstance(item.get('quote'), str) and len(item['quote'].strip()) >= 2, label + '需要已登记ID和完整原文摘录')
        doc = collection[key]
        quote = normalized(item['quote'])
        if quote not in normalized(doc['text']):
            fail(key, label + '摘录不在实际文件中：' + item['quote'][:100])
        return doc

    def outputs(items, key):
        if not items:
            fail(key, '缺少最终交付物对应位置')
        for item in items:
            ref(item, artifacts, '输出')

    required = {r['id']: r for r in lock['contract']['requirements']}
    coverage = {r['id']: r for r in audit.get('coverage', [])}
    require(len(coverage) == len(audit.get('coverage', [])), '交付核对ID重复')
    for key, item in required.items():
        if key not in coverage:
            fail(key, '没有核验原任务要求的交付项：' + item['task_quote'])
        else:
            outputs(coverage[key].get('outputs', []), key)
    claims = audit.get('claims', [])
    require(claims, '至少核验一个影响结论的关键断言，不接受空检查通过')
    require(len({r.get('id') for r in claims}) == len(claims), '断言ID重复')
    for claim in claims:
        key, kind = claim.get('id'), claim.get('kind')
        require(key and kind in STATES, '断言需要ID和fact/proposal/unknown/completed_action类型')
        sr, outs = claim.get('sources', []), claim.get('outputs', [])
        if kind in {'fact', 'completed_action'} and not sr:
            fail(key, '事实或完成状态缺来源')
        docs = [ref(r, sources, '来源') for r in sr]
        outputs(outs, key)
        if kind == 'completed_action' and not any(d['role'] == 'execution_record' for d in docs):
            fail(key, '业务已完成状态必须引用冻结前的实际执行记录；计划、规范和自制表单不能证明已执行')
        if kind == 'completed_action':
            completion = r'已执行|已批准|已发送|已发布|已付款|已建档|已完成|已归档|完成.{0,40}(?:审查|审批|审核|发送|发布|付款|归档|建档|验收)|审批通过|验收通过|\bcompleted\b|\bsucceeded\b|\bsuccess\b'
            not_complete = r'尚未|未完成|未执行|待执行|计划|拟执行|如果|若'
            supported = any(sources[s['id']]['role'] == 'execution_record' and re.search(completion, s['quote'], re.I)
                            and not re.search(not_complete, s['quote']) for s in sr)
            if not supported:
                review.append({'id': key, 'reason': '执行状态的措辞不能由关键词判定；须核实际执行记录是否证明同一动作已完成，未核实前保留待核，不以来源角色或机械通过代替完成证据'})
                if sr and all(re.search(not_complete, s['quote']) for s in sr):
                    fail(key, '支持完成态的摘录均含未完成/计划/条件表述，不能据此宣称已执行；须复核并修改实际成品或引用真实完成记录')
        for out in outs:
            text = out['quote']
            if kind in {'proposal', 'unknown'} and re.search(r'已执行|已批准|已发送|已发布|已付款|已建档|已闭合|已确认|已完成|证实', text):
                if not re.search(r'不得|不能|禁止|尚未|未能|如果|若', text):
                    fail(key, '待确认/建议断言在最终原文中出现确定或完成表述')
        evidence_pairs.append({'id': key, 'kind': kind, 'source_quotes': sr, 'final_quotes': outs})
        review.append({'id': key, 'reason': '对照原句确认主体、适用条件、例外和结论是否一致；摘录存在不代表结论成立'})

    def table(item):
        aid, index = item.get('artifact'), item.get('table_index')
        require(aid in artifacts and type(index) is int and index >= 0, '表格需要最终文件ID和从0起的table_index')
        require(index < len(artifacts[aid]['tables']), '指定表格在最终文件中不存在')
        return artifacts[aid]['tables'][index]

    for shape in audit.get('table_shapes', []):
        t = table(shape)
        require(type(shape.get('columns')) is int and shape['columns'] > 0, '表格需明确列数')
        for i, row in enumerate(t):
            if len(row) != shape['columns']:
                fail(shape['artifact'], f'实际表格第{i + 1}行有{len(row)}列，要求{shape["columns"]}列')

    object_contract = lock['contract'].get('comparison_objects', {})
    object_checks = audit.get('object_comparisons', [])
    if object_contract and not object_checks:
        fail('comparison_objects', '原任务要比较的对象未在实际对照表中核验')
    for item in object_checks:
        t = table(item)
        axis = item.get('axis', 'columns')
        require(axis in {'columns', 'rows'}, '比较对象位置用columns或rows')
        actual = t[0] if axis == 'columns' else [row[0] for row in t if row]
        for oid, aliases in object_contract.items():
            require(isinstance(aliases, list) and aliases, '对象需要名称或别名')
            if not any(normalized(a) in normalized(cell) for a in aliases for cell in actual):
                fail(oid, '实际对照表的比较对象不包含任务指定对象：' + '/'.join(aliases))

    groups = {g['id']: g for g in lock['contract'].get('comparison_groups', [])}
    compared = {g['id']: g for g in audit.get('comparisons', [])}
    for gid, group in groups.items():
        if gid not in compared:
            fail(gid, '缺少冻结范围内的跨文档核对')
            continue
        item = compared[gid]
        obs = {o['member']: o for o in item.get('observations', [])}
        missing = set(group['members']) - set(obs)
        if missing:
            fail(gid, '未核对文档/版本成员：' + ','.join(sorted(missing)))
        for o in obs.values():
            ref(o['source'], sources, '版本来源')
            require(o.get('value') and normalized(o['value']) in normalized(o['source']['quote']), '比较值必须是来源摘录中的原始值，不接受另填预期值')
        outputs(item.get('outputs', []), gid)
        values = {normalized(o['value']) for o in obs.values()}
        state = item.get('status')
        require(state in {'aligned', 'conflict', 'pending', 'difference_explained', 'resolved'}, '跨文档状态无效')
        if len(values) > 1 and state == 'aligned':
            fail(gid, '来源值不同，不能直接标一致；应保留差异及解释/待确认')
        if state == 'difference_explained' and not item.get('explanation'):
            fail(gid, '粒度/版本差异需要具体解释，不以标签代替核对')
        if state == 'resolved':
            decisions = [ref(r, sources, '闭合依据') for r in item.get('resolution_sources', [])]
            if not decisions or not any(d['role'] == 'decision_record' for d in decisions):
                fail(gid, '已闭合必须有实际修订/决定记录，不能只因最后一份文件较新或程序可运行就关闭')
        evidence_pairs.append({'id': gid, 'observations': list(obs.values()), 'final_quotes': item.get('outputs', [])})
        review.append({'id': gid, 'reason': '逐来源核版本、对象、分母、时间窗及差异解释；机械比较不判医学或统计等价'})

    gates = {g['id']: g for g in lock['contract'].get('required_gates', [])}
    observed_gates = {g['id']: g for g in audit.get('decision_gates', [])}
    for gid, expected_gate in gates.items():
        if gid not in observed_gates:
            fail(gid, '最终流程未核验当前任务所需的异常决策出口')
            continue
        branches = {b['outcome']: b for b in observed_gates[gid].get('branches', [])}
        for outcome in expected_gate['outcomes']:
            if outcome not in branches:
                fail(gid, '缺少最终成品中的决策分支：' + outcome)
                continue
            branch = branches[outcome]
            for field in ['trigger', 'owner', 'action', 'exit_condition', 'record']:
                if not branch.get(field):
                    fail(gid, outcome + '分支缺少实际成品依据：' + field)
                else:
                    ref(branch[field], artifacts, '异常分支')
            review.append({'id': gid + ':' + outcome, 'reason': '确认触发、职责、动作、解除条件和留痕确实构成可执行分支；字段齐全不能证明决策合法或充分'})

    for binding in audit.get('bindings', []):
        ref(binding['source'], sources, '参数来源')
        value = binding.get('value')
        require(isinstance(value, str) and value and normalized(value) in normalized(binding['source']['quote']), '参数值必须实际存在于原文摘录')
        outputs(binding.get('outputs', []), binding.get('id', 'binding'))
        for out in binding.get('outputs', []):
            ref(out, artifacts, '参数输出')
            observed = out.get('value')
            require(isinstance(observed, str) and normalized(observed) in normalized(out['quote']), '最终值必须来自实际成品摘录')
            if normalized(observed) != normalized(value):
                fail(binding['id'], '最终文件参数与来源值不一致')

    asof = lock['contract'].get('as_of')
    for law in audit.get('law_statuses', []):
        require(asof, '法规状态核对需要明确本任务基准日期')
        today = dt.date.fromisoformat(asof)
        refs = law.get('sources', [])
        require(refs, '法规日期需要原文依据')
        for r in refs:
            ref(r, sources, '法规日期来源')
        text = ' '.join(r['quote'] for r in refs)
        dates = {dt.date(int(y), int(m), int(d)).isoformat() for y, m, d in re.findall(r'(\d{4})[年/\-](\d{1,2})[月/\-](\d{1,2})日?', text)}
        for key in ['published_on', 'effective_on', 'repealed_on']:
            if law.get(key):
                require(law[key] in dates, '法规日期不在实际来源摘录中：' + key)
        effective = dt.date.fromisoformat(law['effective_on'])
        state = '待生效' if today < effective else '已生效'
        if law.get('repealed_on') and today >= dt.date.fromisoformat(law['repealed_on']):
            state = '已废止'
        if law.get('published_on') and today < dt.date.fromisoformat(law['published_on']):
            state = '尚未公布'
        t = table(law)
        row = law.get('row_index')
        require(type(row) is int and 0 <= row < len(t), '法规状态需要实际整行位置')
        actual = '｜'.join(t[row])
        if state not in actual or any(s in actual for s in {'待生效', '已生效', '已废止', '尚未公布'} - {state}):
            fail(law['id'], '实际状态行与来源日期/基准日矛盾，或同一行出现互斥状态')
        review.append({'id': law['id'], 'reason': '还须核来源权限、废改公告、过渡规则和适用范围，日期检查不证明现行效力'})

    reads = [{'id': k, 'path': v['path'], 'sha256': v['sha256'], 'method': v['method']} for k, v in artifacts.items()]
    source_reads = [{'id': k, 'path': v['path'], 'sha256': v['sha256'], 'method': v['method'], 'role': v['role'], 'text_available': v['text_available']} for k, v in sources.items()]
    return {'status': 'mechanical_issues_found' if findings else 'mechanical_checks_passed', 'profile': PROFILE,
            'findings': findings, 'actual_artifacts_read': reads, 'actual_sources_read': source_reads,
            'evidence_pairs': evidence_pairs, 'semantic_review_required': review,
            'limitations': ['本报告证明脚本实际读取的文件及机械检查结果，不证明模型完整理解、法律适用或医学统计判断正确。',
                            '实际源文件身份、外部提取完整性、断言遗漏和语义解释仍需对照原件；不能用本报告宣称业务已执行或文书已批准。']}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    f = sub.add_parser('freeze')
    f.add_argument('--task', required=True); f.add_argument('--plan', required=True); f.add_argument('--lock', required=True)
    c = sub.add_parser('check')
    c.add_argument('--lock', required=True); c.add_argument('--audit', required=True); c.add_argument('--report', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'freeze':
            result = freeze(args.task, args.plan, args.lock)
        else:
            result = check(load(args.lock), load(args.audit))
            save(args.report, result)
        print(json.dumps({k: v for k, v in result.items() if k not in {'evidence_pairs', 'semantic_review_required'}}, ensure_ascii=False))
        return 1 if result.get('findings') else 0
    except (ValueError, KeyError, TypeError, OSError, ET.ParseError, zipfile.BadZipFile, subprocess.TimeoutExpired) as exc:
        result = {'status': 'invalid_or_unreadable_input', 'error': str(exc)}
        if getattr(args, 'report', None):
            save(args.report, result)
        print(json.dumps(result, ensure_ascii=False))
        return 2

if __name__ == '__main__':
    sys.exit(main())
