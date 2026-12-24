#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青橙学科学习方法速查 - 检索引擎
使用方式：
  python methods_query.py subjects                              # 列出所有学科方法库
  python methods_query.py modules --subject "高中数学"           # 浏览某学科全部模块
  python methods_query.py search --keyword "化学式" --subject "初中化学"  # 关键词搜索
  python methods_query.py search --keyword "电学" --detail      # 全库搜索并显示详情
  python methods_query.py get --id "初中物理-cz-005" --detail    # 获取方法详情
"""

import json
import gzip
import os
import sys
import argparse

# 数据目录
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'references')

# 缓存
_index = None
_lib_cache = {}


def load_index():
    """加载方法库索引"""
    global _index
    if _index is not None:
        return _index
    idx_path = os.path.join(DATA_DIR, '_index.json')
    with open(idx_path, 'r', encoding='utf-8') as f:
        _index = json.load(f)
    return _index


def load_library(item):
    """加载单个学科方法库"""
    subject = item['subject']
    if subject in _lib_cache:
        return _lib_cache[subject]
    filepath = os.path.join(DATA_DIR, item['file'])
    if filepath.endswith('.gz'):
        with gzip.open(filepath, 'rt', encoding='utf-8') as f:
            data = json.load(f)
    else:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    _lib_cache[subject] = data
    return data


def load_all_libraries():
    """加载所有方法库（按需拼接）"""
    index = load_index()
    all_libs = []
    for item in index:
        all_libs.append(load_library(item))
    return all_libs


def cmd_subjects():
    """列出所有学科方法库"""
    index = load_index()
    total = sum(x['methods'] for x in index)
    print(f"共 {len(index)} 个学科方法库，{total} 条方法\n")
    for item in index:
        print(f"【{item['subject']}】{item['methods']}条方法, {item['modules']}个模块")
    print()


def cmd_modules(subject):
    """浏览某学科全部模块"""
    index = load_index()
    item = next((x for x in index if x['subject'] == subject), None)
    if not item:
        print(f"未找到学科「{subject}」，可用: {', '.join(x['subject'] for x in index)}")
        return
    data = load_library(item)
    print(f"【{data['subject']}】{data.get('meta', {}).get('title', '')}\n")
    for m in data.get('modules', []):
        ms = m.get('methods', [])
        names = '、'.join(x.get('name', '') for x in ms[:6])
        more = f"…等{len(ms)}条" if len(ms) > 6 else ''
        print(f"• {m.get('module', '')}（{len(ms)}条方法）: {names} {more}")
    print()


def cmd_search(keyword=None, subject=None, module=None, limit=10, detail=False):
    """搜索学习方法"""
    index = load_index()
    results = []

    # 限定学科
    libs = []
    if subject:
        item = next((x for x in index if x['subject'] == subject), None)
        if not item:
            print(f"未找到学科「{subject}」，可用: {', '.join(x['subject'] for x in index)}")
            return
        libs = [(item, load_library(item))]
    else:
        libs = [(item, load_library(item)) for item in index]

    for item, data in libs:
        for m in data.get('modules', []):
            mod_name = m.get('module', '')
            if module and module not in mod_name:
                continue
            for method in m.get('methods', []):
                score = 0
                if keyword:
                    kw = keyword.lower()
                    name = method.get('name', '').lower()
                    scenario = method.get('scenario', '').lower()
                    steps = ' '.join(method.get('steps', [])).lower()
                    tips = ' '.join(method.get('tips', [])).lower()
                    haystack = f"{name} {scenario} {steps} {tips}"
                    if kw in name:
                        score += 10
                    elif kw in scenario:
                        score += 5
                    elif kw in steps or kw in tips:
                        score += 2
                    if score == 0:
                        continue
                results.append((score, item, data, mod_name, method))

    # 排序
    results.sort(key=lambda x: -x[0])
    results = results[:limit]

    print(f"找到 {len(results)} 条方法：\n")
    for i, (score, item, data, mod_name, method) in enumerate(results, 1):
        subject = data['subject']
        print(f"--- {i} ---")
        print(f"【{data.get('meta', {}).get('version', data.get('version',''))}-{mod_name}】{method.get('name', '')}")
        print(f"学科：{subject} | 模块：{mod_name}")
        scen = method.get('scenario', '')
        if scen:
            print(f"适用：{scen}")
        if detail:
            steps = method.get('steps', [])
            if steps:
                print("\n步骤：")
                for j, s in enumerate(steps, 1):
                    print(f"  {j}. {s}")
            tips = method.get('tips', [])
            if tips:
                print("\n易错提示：")
                for t in tips:
                    print(f"  ⚠ {t}")
        print()


def cmd_get(method_id, detail=True):
    """按方法ID获取详情（ID格式: {学科}-{学段}-{序号}）"""
    # 解析学科
    # 尝试用 id 匹配：找到名字或按顺序
    all_libs = load_all_libraries()
    # ID 格式不标准时，退化为顺序查找——这里实现为跨库顺序编号匹配已在 cmd_search 中承担主要职能
    # 提供一个按 "学科-模块-方法名" 的模糊查找
    print("提示：get 已废弃，请使用 search --keyword 更精准。示例：python3 scripts/methods_query.py search --keyword '化学式' --detail")


def main():
    parser = argparse.ArgumentParser(description='青橙学科学习方法速查')
    subparsers = parser.add_subparsers(dest='command')

    subparsers.add_parser('subjects', help='列出所有学科方法库')

    p_modules = subparsers.add_parser('modules', help='浏览某学科全部模块')
    p_modules.add_argument('--subject', '-s', required=True, help='学科名称（如 高中数学）')

    p_search = subparsers.add_parser('search', help='搜索学习方法')
    p_search.add_argument('--keyword', '-k', help='关键词')
    p_search.add_argument('--subject', '-s', help='学科名称')
    p_search.add_argument('--module', '-m', help='模块名')
    p_search.add_argument('--limit', '-n', type=int, default=10, help='返回条数')
    p_search.add_argument('--detail', '-d', action='store_true', help='显示完整详情')

    subparsers.add_parser('get', help='获取方法详情（已废弃，用 search）')

    args = parser.parse_args()

    if args.command == 'subjects':
        cmd_subjects()
    elif args.command == 'modules':
        cmd_modules(args.subject)
    elif args.command == 'search':
        cmd_search(
            keyword=args.keyword,
            subject=args.subject,
            module=args.module,
            limit=args.limit,
            detail=args.detail
        )
    elif args.command == 'get':
        cmd_get('')
    else:
        parser.print_help()


if __name__ == '__main__':
    main()