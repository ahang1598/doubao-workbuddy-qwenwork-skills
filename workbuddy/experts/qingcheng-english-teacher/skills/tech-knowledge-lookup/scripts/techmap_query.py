#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
科技智识速查 - 智识地图检索引擎
基于青橙自研科技智识地图知识点数据（初阶版97条 + 高阶版268条）

使用方式：
  python scripts/techmap_query.py search --keyword "量子"          # 关键词搜索
  python scripts/techmap_query.py search --category "物理学"        # 按学科搜索
  python scripts/techmap_query.py search --keyword "光" --detail   # 显示详情
  python scripts/techmap_query.py categories                       # 列出学科分类
  python scripts/techmap_query.py stats                            # 统计信息
"""

import json, os, sys, argparse

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'references')

_cache = {}

def load_data():
    if 'all' in _cache:
        return _cache['all']
    all_kps = []
    for name in ['techmap-basic.json', 'techmap-advanced.json']:
        path = os.path.join(DATA_DIR, name)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            for kp in data:
                kp['_source'] = '初阶版' if 'basic' in name else '高阶版'
            all_kps.extend(data)
    _cache['all'] = all_kps
    return all_kps


def cmd_categories():
    data = load_data()
    cats = {}
    for kp in data:
        c = kp.get('category', '未分类')
        cats[c] = cats.get(c, 0) + 1
    print(f"科技智识地图学科分类（共 {len(data)} 个知识点）:\n")
    for c, n in sorted(cats.items()):
        print(f"  ├ {c}: {n} 条")
    print(f"\n覆盖领域：基础科学、前沿技术、工程应用三大方向")


def cmd_stats():
    data = load_data()
    basic = [d for d in data if d.get('_source') == '初阶版']
    adv = [d for d in data if d.get('_source') == '高阶版']
    print(f"科技智识地图数据统计:\n")
    print(f"  ├ 初阶版: {len(basic)} 条")
    print(f"  ├ 高阶版: {len(adv)} 条")
    print(f"  ├ 合计: {len(data)} 条")
    
    # Keywords count
    total_kw = sum(len(kp.get('keywords', [])) for kp in data)
    print(f"  ├ 关键词: ~{total_kw}+")
    print(f"  └ 学科: {len(set(kp.get('category','') for kp in data))}")


def cmd_search(keyword=None, category=None, limit=10, detail=False):
    data = load_data()
    results = []
    
    for kp in data:
        score = 0
        kw = keyword.lower() if keyword else ''
        
        # Title match (highest weight)
        if kw and kw in kp.get('title', '').lower():
            score += 20
        # Description match
        if kw and kw in kp.get('description', '').lower():
            score += 10
        # detailedInfo match
        if kw and kw in kp.get('detailedInfo', '').lower():
            score += 5
        # Keywords match
        for keyw in kp.get('keywords', []):
            if kw and kw in keyw.lower():
                score += 8
        # Category filter
        if category and kp.get('category', '') != category:
            continue
            
        if keyword and score == 0:
            continue
        if not keyword and not category:
            score = 1
            
        results.append((score, kp))
    
    results.sort(key=lambda x: -x[0])
    results = results[:limit]
    
    if not results:
        print(f"未找到匹配结果")
        return
    
    print(f"找到 {len(results)} 个相关知识点:\n")
    for i, (score, kp) in enumerate(results, 1):
        print(f"--- {i} ---")
        print(f"📌 {kp['title']}")
        print(f"  学科: {kp.get('category','')} | 来源: {kp.get('_source','')}")
        print(f"  简介: {kp.get('description','')}")
        
        # Spatial/temporal tags
        spatial = kp.get('spatialScale', 0)
        temporal = kp.get('temporalScale', 0)
        s_labels = {-3:'微观', -2:'分子', -1:'细胞', 0:'人体', 1:'建筑', 2:'区域', 3:'宇宙'}
        t_labels = {-3:'远古', -2:'古代', -1:'近代', 0:'当代', 1:'近期', 2:'未来', 3:'前沿'}
        print(f"  维度: {s_labels.get(spatial,'')} × {t_labels.get(temporal,'')}")
        
        if detail:
            di = kp.get('detailedInfo', '')
            if di:
                print(f"\n  📖 {di[:500]}")
            
        print()


def main():
    parser = argparse.ArgumentParser(description='科技智识速查 - 智识地图检索')
    subparsers = parser.add_subparsers(dest='command')
    
    p_search = subparsers.add_parser('search', help='搜索知识点')
    p_search.add_argument('--keyword', '-k', help='关键词')
    p_search.add_argument('--category', '-c', help='学科分类')
    p_search.add_argument('--limit', '-n', type=int, default=10, help='返回数量')
    p_search.add_argument('--detail', '-d', action='store_true', help='显示详情')
    
    subparsers.add_parser('categories', help='列出学科分类')
    subparsers.add_parser('stats', help='数据统计')
    
    args = parser.parse_args()
    
    if args.command == 'categories':
        cmd_categories()
    elif args.command == 'stats':
        cmd_stats()
    elif args.command == 'search':
        cmd_search(keyword=args.keyword, category=args.category, limit=args.limit, detail=args.detail)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()