#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青橙知识点速查 - 检索引擎
使用方式：
  python kb_query.py subjects                                 # 查看学科列表
  python kb_query.py search --keyword "光" --subject "小学科学"  # 关键词搜索
  python kb_query.py search --subject "初中数学" --grade "八上"  # 按年级筛选
  python kb_query.py get --id "XX-KX-001" --detail             # 按ID获取详情
  python kb_query.py path --id "XX-KX-001"                     # 学习路径追踪
"""

import json
import gzip
import os
import sys
import argparse

# 数据目录
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'references')

# 缓存
_subject_index = None
_subject_cache = {}


def load_subject_index():
    """加载学科索引"""
    global _subject_index
    if _subject_index is not None:
        return _subject_index
    
    idx_path = os.path.join(DATA_DIR, 'subject_index.json.gz')
    if not os.path.exists(idx_path):
        # 兼容未压缩格式
        idx_path = os.path.join(DATA_DIR, 'subject_index.json')
    
    if idx_path.endswith('.gz'):
        with gzip.open(idx_path, 'rt', encoding='utf-8') as f:
            _subject_index = json.load(f)
    else:
        with open(idx_path, 'r', encoding='utf-8') as f:
            _subject_index = json.load(f)
    return _subject_index


def load_subject(subject_name):
    """加载指定学科的知识点"""
    if subject_name in _subject_cache:
        return _subject_cache[subject_name]
    
    index = load_subject_index()
    subject_info = None
    for s in index:
        if s['subject'] == subject_name:
            subject_info = s
            break
    
    if not subject_info:
        return []
    
    filename = subject_info['file'].replace('.json', '.json.gz')
    filepath = os.path.join(DATA_DIR, filename)
    
    if not os.path.exists(filepath):
        # 尝试未压缩格式
        filepath = os.path.join(DATA_DIR, subject_info['file'])
    
    if filepath.endswith('.gz'):
        with gzip.open(filepath, 'rt', encoding='utf-8') as f:
            data = json.load(f)
    else:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    
    _subject_cache[subject_name] = data
    return data


def load_all_knowledge_points():
    """加载所有知识点（按需拼接）"""
    index = load_subject_index()
    all_kps = []
    for s in index:
        all_kps.extend(load_subject(s['subject']))
    return all_kps


def cmd_subjects():
    """列出所有学科"""
    index = load_subject_index()
    print(f"共 {len(index)} 个学科，{sum(s['count'] for s in index)} 个知识点\n")
    for s in index:
        print(f"【{s['subject']}】{s['count']}条")
        print(f"  学段: {', '.join(s['stages'])}")
        print(f"  教材: {', '.join(s['versions'])}")
        print(f"  年级: {', '.join(s['grades'])}")
        print()


def cmd_search(keyword=None, subject=None, stage=None, grade=None, limit=10, detail=False):
    """搜索知识点"""
    if subject:
        kps = load_subject(subject)
    else:
        kps = load_all_knowledge_points()
    
    results = []
    for kp in kps:
        score = 0
        
        # 关键词匹配（名称高权重）
        if keyword:
            kw = keyword.lower()
            name = kp.get('name', '').lower()
            desc = kp.get('description', '').lower()
            if kw in name:
                score += 10
            if kw in desc:
                score += 3
            # tags 匹配
            for tag in kp.get('tags', []):
                if kw in tag.lower():
                    score += 2
        
        # 学段筛选
        if stage and kp.get('stage') != stage:
            continue
        
        # 年级筛选
        if grade:
            avs = kp.get('applicable_versions', [])
            if isinstance(avs, list):
                found = False
                for av in avs:
                    if isinstance(av, dict):
                        if grade in av.get('grades', []):
                            found = True
                            break
                if not found:
                    continue
        
        if keyword and score == 0:
            continue
        
        results.append((score, kp))
    
    # 按相关度排序
    results.sort(key=lambda x: x[0], reverse=True)
    results = results[:limit]
    
    print(f"找到 {len(results)} 个知识点：\n")
    for i, (score, kp) in enumerate(results, 1):
        name = kp.get('name', '未知')
        kp_id = kp.get('id', '无ID')
        subj = kp.get('subject', '')
        stg = kp.get('stage', '')
        domain = kp.get('domain', '')
        subdomain = kp.get('subdomain', '')
        diff = kp.get('difficulty', '-')
        diff_map = {1: '基础', 2: '简单', 3: '中等', 4: '较难', 5: '困难'}
        diff_text = diff_map.get(diff, str(diff))
        
        print(f"--- {i} ---")
        print(f"【{kp_id}】{name}")
        print(f"学科：{subj} | 学段：{stg}")
        if domain:
            print(f"领域：{domain}" + (f" → {subdomain}" if subdomain else ""))
        print(f"难度：{diff_text}/{diff} | 层级：{kp.get('level', '-')}")
        
        # 适用年级
        avs = kp.get('applicable_versions', [])
        if isinstance(avs, list) and avs:
            parts = []
            for av in avs:
                if isinstance(av, dict):
                    v = av.get('version', '')
                    gs = av.get('grades', [])
                    if gs:
                        parts.append(f"{v}（{'、'.join(gs)}）")
                    else:
                        parts.append(v)
            if parts:
                print(f"适用教材：{'、'.join(parts)}")
        
        if detail:
            desc = kp.get('description', '')
            if desc:
                print(f"\n{desc}\n")
            
            prereqs = kp.get('prerequisites', [])
            if prereqs:
                print(f"前置知识点：{'、'.join(prereqs)}")
            
            tags = kp.get('tags', [])
            if tags:
                print(f"标签：{'、'.join(tags)}")
            
            src = kp.get('source', '')
            if src:
                print(f"数据来源：{src}")
        
        print()


def cmd_get(kp_id, detail=True):
    """按ID获取知识点详情"""
    all_kps = load_all_knowledge_points()
    
    for kp in all_kps:
        if kp.get('id') == kp_id:
            cmd_search(keyword=kp.get('name', ''), subject=kp.get('subject', ''), limit=1, detail=True)
            return
    
    print(f"未找到 ID 为 {kp_id} 的知识点")


def cmd_path(kp_id):
    """追踪学习路径（前置知识链）"""
    all_kps = {kp['id']: kp for kp in load_all_knowledge_points()}
    
    if kp_id not in all_kps:
        print(f"未找到 ID 为 {kp_id} 的知识点")
        return
    
    # 递归收集前置知识（BFS，去重）
    visited = set()
    chain = []
    queue = [(kp_id, 0)]
    
    while queue:
        current_id, depth = queue.pop(0)
        if current_id in visited:
            continue
        visited.add(current_id)
        
        if current_id in all_kps:
            kp = all_kps[current_id]
            chain.append((depth, kp))
            
            for pre_id in kp.get('prerequisites', []):
                if pre_id not in visited:
                    queue.append((pre_id, depth + 1))
    
    # 按深度排序（从最基础到目标）
    chain.sort(key=lambda x: -x[0])
    
    target = all_kps[kp_id]
    print(f"【{kp_id}】{target.get('name', '')} 的学习路径：\n")
    
    for i, (depth, kp) in enumerate(chain):
        indent = "  " * (depth - 1) if depth > 0 else "🎯 "
        prefix = "  → " if depth == 0 else f"  {'  ' * (depth - 1)}├─ "
        print(f"{prefix}【{kp['id']}】{kp.get('name', '')}")
    
    print(f"\n共涉及 {len(chain)} 个知识点")


def main():
    parser = argparse.ArgumentParser(description='青橙知识点速查')
    subparsers = parser.add_subparsers(dest='command')
    
    # subjects
    subparsers.add_parser('subjects', help='列出所有学科')
    
    # search
    p_search = subparsers.add_parser('search', help='搜索知识点')
    p_search.add_argument('--keyword', '-k', help='关键词')
    p_search.add_argument('--subject', '-s', help='学科名称')
    p_search.add_argument('--stage', help='学段（小学/初中/高中）')
    p_search.add_argument('--grade', '-g', help='年级（如 五上、八上）')
    p_search.add_argument('--limit', '-n', type=int, default=10, help='返回数量')
    p_search.add_argument('--detail', '-d', action='store_true', help='显示详情')
    
    # get
    p_get = subparsers.add_parser('get', help='按ID获取知识点')
    p_get.add_argument('--id', required=True, help='知识点ID')
    p_get.add_argument('--detail', action='store_true', default=True)
    
    # path
    p_path = subparsers.add_parser('path', help='追踪学习路径')
    p_path.add_argument('--id', required=True, help='知识点ID')
    
    args = parser.parse_args()
    
    if args.command == 'subjects':
        cmd_subjects()
    elif args.command == 'search':
        cmd_search(
            keyword=args.keyword,
            subject=args.subject,
            stage=args.stage,
            grade=args.grade,
            limit=args.limit,
            detail=args.detail
        )
    elif args.command == 'get':
        cmd_get(args.id, detail=args.detail)
    elif args.command == 'path':
        cmd_path(args.id)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
