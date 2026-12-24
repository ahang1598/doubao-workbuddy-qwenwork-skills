#!/usr/bin/env python3
"""Validate captured CDE browser rows and export JSON/CSV; no network or browser."""
import argparse
import csv
import datetime as dt
import json
import math
from pathlib import Path
import re

ENTRY = 'https://www.cde.org.cn/main/xxgk/listpage/9f9c74c73e0f8f56a8bfbc646055026d'
COLUMNS = ['序号', '受理号', '药品名称', '药品类型', '申请类型', '注册分类', '企业名称', '承办日期']


def normalize(value):
    if not isinstance(value, dict) or value.get('official_url') != ENTRY:
        raise ValueError('Official CDE acceptance-list identity required')
    filters = value.get('filters')
    if not isinstance(filters, dict) or not isinstance(filters.get('year'), str) or not filters['year']:
        raise ValueError('Explicit year or all required')
    if any(not isinstance(item, str) for item in filters.values()):
        raise ValueError('Filter values must be strings')
    execution = value.get('execution')
    if not isinstance(execution, dict) or execution.get('tool') != 'computer_use_tool':
        raise ValueError('Capture must identify the actual computer_use_tool route')
    if execution.get('filter_values_read_back') is not True:
        raise ValueError('Actual rendered filter values must be read back')
    if not isinstance(value.get('queried_at'), str) or not value['queried_at'].strip():
        raise ValueError('Actual query time required')
    size = value.get('page_size')
    if type(size) is not int or not 1 <= size <= 100:
        raise ValueError('page_size must be an integer in 1..100')
    pages = value.get('pages')
    if not isinstance(pages, list) or not pages:
        raise ValueError('At least one actually observed page required')
    seen_pages, seen_ids, records, totals = set(), set(), [], set()
    for item in pages:
        if not isinstance(item, dict):
            raise ValueError('Page must be an object')
        page, total = item.get('page'), item.get('total')
        if type(page) is not int or page < 1 or page in seen_pages:
            raise ValueError('Page numbers must be positive and unique')
        if type(total) is not int or total < 0:
            raise ValueError('Observed total must be a nonnegative integer; blocked is not zero')
        if not item.get('evidence'):
            raise ValueError('Actual page observation or capture reference required')
        seen_pages.add(page)
        totals.add(total)
        rows = item.get('rows')
        if not isinstance(rows, list) or len(rows) > size:
            raise ValueError('rows must be a list no larger than page_size')
        expected = max(0, min(size, total - (page - 1) * size))
        if len(rows) != expected:
            raise ValueError('Captured page row count is inconsistent with total/page_size')
        if page > max(1, math.ceil(total / size)):
            raise ValueError('Captured page is beyond the observed last page')
        for offset, raw in enumerate(rows):
            if isinstance(raw, list) and len(raw) == len(COLUMNS):
                row = dict(zip(COLUMNS, raw))
            elif isinstance(raw, dict) and set(raw) == set(COLUMNS):
                row = dict(raw)
            else:
                raise ValueError('Every row must preserve all eight columns, including blank cells')
            for key, field in row.items():
                if field is None:
                    row[key] = ''
                elif isinstance(field, str):
                    row[key] = field.strip()
                elif key == '序号' and type(field) is int:
                    row[key] = str(field)
                else:
                    raise ValueError('Row fields must be text, integer row number, or null')
            if row['序号'] != str((page - 1) * size + offset + 1):
                raise ValueError('Row sequence does not match its actual page')
            identity = row['受理号']
            if not re.fullmatch(r'[A-Z]+\d+', identity) or identity in seen_ids:
                raise ValueError('Acceptance numbers must be valid and unique across pages')
            seen_ids.add(identity)
            if filters.get('drugname') and filters['drugname'].casefold() not in row['药品名称'].casefold():
                raise ValueError('Drug name does not match the asserted contains filter')
            if filters.get('acceptid') and filters['acceptid'].casefold() not in identity.casefold():
                raise ValueError('Acceptance number does not match the asserted filter')
            if row['承办日期'] and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', row['承办日期']):
                raise ValueError('Undertaking date malformed; check shifted columns')
            records.append({**row, '来源页码': page})
    if len(totals) != 1:
        raise ValueError('Total changed across pages; reconcile before declaring a complete snapshot')
    total = totals.pop()
    records.sort(key=lambda row: int(row['序号']))
    complete = sorted(seen_pages) == list(range(1, max(1, math.ceil(total / size)) + 1)) and len(records) == total
    return {**value, 'status': 'success' if complete else 'partial',
            'source': 'CDE official website', 'third_party_data_used': False,
            'total': total, 'retrieved': len(records), 'pages_read': sorted(seen_pages),
            'coverage_complete': complete, 'records': records,
            'validated_at': dt.datetime.now(dt.timezone.utc).isoformat(),
            'validation_scope': 'Offline structure/coverage validation; browser execution is evidenced separately'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    try:
        result = normalize(json.loads(args.capture.read_text(encoding='utf-8')))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            with args.out.with_suffix('.csv').open('w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=COLUMNS + ['来源页码'])
                writer.writeheader()
                writer.writerows(result['records'])
        print(json.dumps({key: result[key] for key in ('status', 'total', 'retrieved', 'pages_read', 'coverage_complete')}, ensure_ascii=False))
        return 0
    except (ValueError, TypeError, KeyError, OSError) as error:
        print(json.dumps({'status': 'error', 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
