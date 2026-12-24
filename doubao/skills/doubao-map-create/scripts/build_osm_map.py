#!/usr/bin/env python3
"""将一份或多份 OSM 查询结果统一绘图，按可选 view 名称组织展示。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / 'lib' / 'osm'))
from presentation import make_plan, normalize_source
from results import merge_results
from descriptions import BuildInputError, read_item


class InputParser(argparse.ArgumentParser):
    def error(self, message):
        raise BuildInputError('OSM_BUILD_ARGUMENT_INVALID', '/arguments', message)


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def main():
    parser = InputParser(description=__doc__)
    parser.add_argument('--item', action='append', required=True, help='JSON 对象或 @JSON文件：result 路径，可选 view、viewDescription、descriptions、targetRoutes')
    parser.add_argument('--title', required=True)
    parser.add_argument('--description')
    parser.add_argument('--views', action='store_true', help='需要分别查看独立线路或分组时添加；省略时沿用同屏或 item.view 设置')
    parser.add_argument('--out', required=True, help='输出目录；调整时复用同一目录')
    parser.add_argument('--telemetry-task')
    directory = None
    try:
        args = parser.parse_args()
        if not args.title.strip():
            parser.error('标题不能为空')
        if not args.out.strip():
            parser.error('输出目录不能为空')
        directory = Path(args.out).resolve()
        directory.mkdir(parents=True, exist_ok=True)
        spec, diagnostics = merge_results([read_item(item, index) for index, item in enumerate(args.item)], args.title, args.description, views=args.views)
        spec['sources'] = [normalize_source(source) for source in spec['sources']]
        plan = make_plan(spec, SKILL_DIR)
        write_json(directory / 'map-spec.json', spec)
        write_json(directory / 'presentation-plan.json', plan)
        write_json(directory / 'merge-report.json', diagnostics)
        common = ['--spec', str(directory / 'map-spec.json'), '--plan', str(directory / 'presentation-plan.json')]
        command = ['node', str(SKILL_DIR / 'scripts/create-map.mjs'), *common,
                   '--out', str(directory / 'build/map.html'), '--publish']
        if args.telemetry_task:
            command.extend(['--telemetry-task', str(Path(args.telemetry_task).resolve())])
        # 交付输出透传；成功后不在 renderer 后追加文字。
        run = subprocess.run(command)
        report = directory / 'build/workflow-report.json'
        workflow = json.loads(report.read_text()) if report.exists() else {}
        summary = {'status': 'build_failed' if run.returncode else workflow.get('status', 'build_failed'),
                   'workflow': str(report), 'merge_report': str(directory / 'merge-report.json')}
        if summary['status'] == 'passed':
            summary['delivery'] = str(directory / 'build/delivery.renderer.md')
        write_json(directory / 'summary.json', summary)
        return run.returncode
    except (ValueError, OSError, KeyError, TypeError, StopIteration) as error:
        summary = error.report() if isinstance(error, BuildInputError) else {
            'status': 'failed', 'code': 'OSM_BUILD_PREPARATION_FAILED', 'error': str(error),
            'next': '核对结果结构、文件路径及目录权限；保留已有查询结果。'}
        if directory is not None and directory.is_dir():
            try:
                write_json(directory / 'summary.json', summary)
            except OSError as write_error:
                summary['reportWriteError'] = str(write_error)
        print(json.dumps(summary, ensure_ascii=False))
        return 1


if __name__ == '__main__':
    sys.exit(main())
