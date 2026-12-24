#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青橙课程标准对标 - 课标数据检索引擎 v2.2
以官方课程标准原始分块数据为基准，三表一体：
  - curriculum_items  课标条目（内容要求/学业要求，带条号）
  - quality_levels    学业质量水平（学段/水平标准）
  - curriculum_index  学科索引（学科覆盖版本/板块/学段/来源）

使用方式：
  python curriculum_query.py subjects                          # 列出所有学科及条数
  python curriculum_query.py overview --subject "物理"          # 某学科概览（学段/概念/来源分布）
  python curriculum_query.py concepts --subject "物理"          # 某学科全部概念
  python curriculum_query.py search --keyword "浮力" --subject "物理"   # 关键词检索（可省略subject全库搜）
  python curriculum_query.py search --keyword "浮力" --grade "7~9年级"  # 限定学段
  python curriculum_query.py get --subject "物理" --seq "2.2.8" # 按条号获取条目
  python curriculum_query.py quality --subject "物理" [--stage "高中"]  # 查某科学业质量水平
  python curriculum_query.py index [--subject "物理"]           # 查学科索引（全部或某科）
"""

import json
import gzip
import os
import argparse
from collections import Counter

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'references')

_index = None
_lib_cache = {}


def load_index():
    global _index
    if _index is not None:
        return _index
    with open(os.path.join(DATA_DIR, '_index.json'), 'r', encoding='utf-8') as f:
        _index = json.load(f)
    return _index


def load_lib(subject):
    if subject in _lib_cache:
        return _lib_cache[subject]
    idx = load_index()
    item = next((x for x in idx if x['subject'] == subject), None)
    if not item:
        return None
    fp = os.path.join(DATA_DIR, item['file'])
    with gzip.open(fp, 'rt', encoding='utf-8') as f:
        data = json.load(f)
    _lib_cache[subject] = data
    return data


def load_curriculum_index():
    fp = os.path.join(DATA_DIR, '_curriculum_index.json')
    if not os.path.exists(fp):
        return None
    with open(fp, 'r', encoding='utf-8') as f:
        return json.load(f)


def all_items():
    for e in load_index():
        d = load_lib(e['subject'])
        if d:
            yield d['subject'], d


def fmt_entry(it):
    lines = []
    lines.append(f"[{it.get('seq','')}] {it.get('concept','')} · {it.get('grade_range','')} / {it.get('stage','')}")
    lines.append(f"  学段板块: {it.get('learning_content','')}")
    lines.append(f"  要求: {it.get('requirement','')}")
    lines.append(f"  来源: {it.get('source_doc','')} ({it.get('source_note','')})")
    return "\n".join(lines)


def cmd_subjects():
    idx = load_index()
    total = sum(x['items'] for x in idx)
    ql_total = sum(x.get('quality_levels_count', 0) for x in idx)
    print(f"共 {len(idx)} 个学科，{total} 条课标条目，{ql_total} 条学业质量水平\n")
    for item in idx:
        ql = item.get('quality_levels_count', 0)
        print(f"【{item['subject']}】条目{item['items']}条 | 质量水平{ql}条 | 学段: {', '.join(item['stage'])} | 概念{item['concepts']}个")
    print()


def cmd_overview(subject):
    d = load_lib(subject)
    if not d:
        print(f"未找到学科「{subject}」，可用: {', '.join(x['subject'] for x in load_index())}")
        return
    gr = Counter(it.get('grade_range','') for it in d['items'])
    cp = Counter(it.get('concept','') for it in d['items'])
    print(f"学科: {subject} | 共 {len(d['items'])} 条条目")
    ql = d.get('quality_levels', [])
    if ql:
        print(f"学业质量水平: {len(ql)} 条")
    print(f"标准来源: {d.get('source','')}")
    print(f"\n学段分布:")
    for k in sorted(gr): print(f"  {k}: {gr[k]}条")
    if ql:
        print(f"\n质量水平分段:")
        for q in ql:
            print(f"  [{q.get('stage','')}][{q.get('level','')}] {q.get('description','')}")
    print(f"\n概念分布:")
    for k in sorted(cp): print(f"  {k}: {cp[k]}条")


def cmd_concepts(subject):
    d = load_lib(subject)
    if not d:
        print(f"未找到学科「{subject}」")
        return
    cps = sorted(set(it.get('concept','') for it in d['items']))
    print(f"学科「{subject}」概念（{len(cps)}个）:")
    for c in cps: print(f"  · {c}")


def cmd_search(keyword, subject=None, grade=None, detail=False, maxn=20):
    hits = []
    for subj, d in all_items():
        if subject and subj != subject:
            continue
        for it in d['items']:
            if grade and grade not in it.get('grade_range',''):
                continue
            blob = " ".join([it.get('concept',''), it.get('learning_content',''), it.get('requirement',''), it.get('seq','')])
            if keyword in blob:
                hits.append((subj, it))
    print(f"检索「{keyword}」" + (f" in {subject}" if subject else "（全库）") + (f" 学段:{grade}" if grade else "") + f" → 命中 {len(hits)} 条")
    for subj, it in hits[:maxn]:
        print(f"\n◆ {subj}: {fmt_entry(it)}")
    if len(hits) > maxn:
        print(f"\n... 还有 {len(hits)-maxn} 条未显示，可细化关键词或限定学科/学段")


def cmd_get(subject, seq):
    d = load_lib(subject)
    if not d:
        print(f"未找到学科「{subject}」")
        return
    for it in d['items']:
        if it.get('seq','') == seq:
            print(fmt_entry(it))
            return
    print(f"未在「{subject}」找到条号 {seq}，可用条号示例: {', '.join(x.get('seq','') for x in d['items'][:5])} ...")


def cmd_quality(subject, stage=None):
    d = load_lib(subject)
    if not d:
        print(f"未找到学科「{subject}」，可用: {', '.join(x['subject'] for x in load_index())}")
        return
    ql = d.get('quality_levels', [])
    if not ql:
        print(f"「{subject}」暂无学业质量水平数据")
        return
    if stage:
        ql = [q for q in ql if stage in q.get('stage','')]
    print(f"「{subject}」学业质量水平（{len(ql)}条）" + (f"，学段筛选:{stage}" if stage else "") + ":\n")
    for q in ql:
        print(f"◆ [{q.get('stage','')}][{q.get('level','')}]")
        print(f"   {q.get('description','')}")
        print()


def cmd_index(subject=None):
    ci = load_curriculum_index()
    if not ci:
        print("无 curriculum_index 数据")
        return
    items = ci['items']
    if subject:
        items = [i for i in items if i['subject'] == subject]
        if not items:
            print(f"索引中未找到「{subject}」，可用: {', '.join(i['subject'] for i in ci['items'])}")
            return
    print(f"课程标准学科索引（{len(items)}个学科，总条目{ci.get('total_items',0)}）:\n")
    for i in items:
        print(f"◆ 【{i['subject']}】{i.get('grade','')}")
        print(f"   板块: {i.get('blocks','')}")
        print(f"   条目数: {i.get('total_items','')} | 质量水平: {i.get('quality_levels','')}")
        print(f"   义教来源: {i.get('source_primary','')}")
        if i.get('source_high') and i['source_high'] != '—':
            print(f"   高中来源: {i['source_high']}")
        print()


def main():
    p = argparse.ArgumentParser(description='青橙课程标准对标数据检索 v2.2（条目/质量水平/索引三表）')
    sub = p.add_subparsers(dest='cmd')

    sub.add_parser('subjects')
    o = sub.add_parser('overview'); o.add_argument('--subject', required=True)
    c = sub.add_parser('concepts'); c.add_argument('--subject', required=True)
    s = sub.add_parser('search'); s.add_argument('--keyword', required=True); s.add_argument('--subject'); s.add_argument('--grade'); s.add_argument('--detail', action='store_true')
    g = sub.add_parser('get'); g.add_argument('--subject', required=True); g.add_argument('--seq', required=True)
    q = sub.add_parser('quality'); q.add_argument('--subject', required=True); q.add_argument('--stage')
    ix = sub.add_parser('index'); ix.add_argument('--subject')

    args = p.parse_args()
    if args.cmd == 'subjects': cmd_subjects()
    elif args.cmd == 'overview': cmd_overview(args.subject)
    elif args.cmd == 'concepts': cmd_concepts(args.subject)
    elif args.cmd == 'search': cmd_search(args.keyword, args.subject, args.grade, args.detail)
    elif args.cmd == 'get': cmd_get(args.subject, args.seq)
    elif args.cmd == 'quality': cmd_quality(args.subject, args.stage)
    elif args.cmd == 'index': cmd_index(args.subject)
    else: p.print_help()


if __name__ == '__main__':
    main()