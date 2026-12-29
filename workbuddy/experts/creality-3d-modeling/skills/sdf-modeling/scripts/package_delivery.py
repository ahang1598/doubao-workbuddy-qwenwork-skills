#!/usr/bin/env python3
"""Package actual model files and validation evidence, preserving runnable flat sources."""
import argparse
import ast
import json
import hashlib
import os
from pathlib import Path
import tempfile
import zipfile


def collect_source_dependencies(paths):
    """Collect flat sibling modules imported by supplied source files."""
    result = list(paths)
    seen = {p.resolve() for p in result}
    queue = [p for p in result if p.suffix == '.py']
    while queue:
        source = queue.pop(0)
        tree = ast.parse(source.read_text(encoding='utf-8-sig'))
        modules = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.extend(alias.name.split('.')[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.append(node.module.split('.')[0])
        for module in modules:
            sibling = source.parent / (module + '.py')
            if sibling.is_file() and sibling.resolve() not in seen:
                seen.add(sibling.resolve())
                result.append(sibling)
                queue.append(sibling)
    return result


def package(files, out, base=None, validation=None, with_3mf=False):
    paths = [Path(p) for p in files]
    if not paths or any(not p.is_file() for p in paths):
        raise ValueError('All inputs must be existing regular files')
    entry_script = next((p.name for p in paths if p.suffix == '.py'), None)
    paths = collect_source_dependencies(paths)
    if any(p.suffix == '.py' for p in paths) and not any(p.name == 'requirements.txt' for p in paths):
        requirements = Path(__file__).resolve().parents[3] / 'requirements.txt'
        if requirements.is_file():
            paths.append(requirements)
    verified = False
    covered = {}
    reports = [validation] if isinstance(validation, (str, Path)) else (validation or [])
    for validation_path in reports:
        if not Path(validation_path).is_file():
            raise ValueError('Validation report not found: %s' % validation_path)
        report = json.loads(Path(validation_path).read_text(encoding='utf-8'))
        if not isinstance(report.get('checks'), list) or not report['checks']:
            raise ValueError('Malformed validation report')
        if (report.get('delivery_allowed') is not True or report.get('geometry_status') != 'pass'
                or any(c.get('status') not in ('pass', 'unverified') for c in report['checks'])):
            raise ValueError('Validation does not permit delivery')
        if not report.get('artifacts'):
            raise ValueError('Report lacks artifact hashes; rerun validation on final files')
        for name, digest in report['artifacts'].items():
            if name in covered and covered[name] != digest:
                raise ValueError('Conflicting artifact hashes across reports')
            covered[name] = digest
        if Path(validation_path) not in paths:
            paths.append(Path(validation_path))
        verified = True
    if with_3mf and not any(p.suffix.lower() == '.3mf' for p in paths):
        raise ValueError('--with-3mf requires an actual 3MF input')
    names = [p.name for p in paths]
    if len(names) != len(set(names)):
        raise ValueError('Duplicate basenames would overwrite archive entries')
    if verified:
        for path in paths:
            if path.suffix.lower() in ('.stl', '.3mf', '.obj', '.ply'):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if covered.get(path.name) != digest:
                    raise ValueError(f'Missing or stale validation evidence for {path.name}')
    out = Path(out)
    if out.resolve() in [p.resolve() for p in paths]:
        raise ValueError('Output ZIP cannot be one of its inputs')
    base = base or out.stem
    if not base or base in ('.', '..') or '/' in base or '\\' in base:
        raise ValueError('Archive base must be one safe directory name')
    order = {'.stl': 0, '.3mf': 1, '.obj': 2, '.html': 3, '.png': 4, '.py': 5}
    paths.sort(key=lambda p: (order.get(p.suffix.lower(), 9), p.name))
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(suffix='.zip', dir=out.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in paths:
                archive.write(path, f'{base}/{path.name}')
            if any(p.suffix == '.py' for p in paths) and 'REPRODUCE.md' not in names:
                archive.writestr(f'{base}/REPRODUCE.md',
                    '# 重跑说明\n\n在解压目录创建并激活虚拟环境，然后运行\n\n'
                    '```bash\npython -m pip install -r requirements.txt\n'
                    f'python "{entry_script}" --help\n```\n\n'
                    '按随包 spec.json 中的 parameters 还原原始命令参数；'
                    '模型单位按交付说明解释。\n')
        with zipfile.ZipFile(temporary) as archive:
            if archive.testzip():
                raise ValueError('ZIP CRC failure')
        os.replace(temporary, out)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print('Packaged:', out, '| geometry evidence included' if verified else '| NO validation evidence; do not claim checks passed')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files', nargs='+',
                    help='model/preview files to package (NOT validation reports)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--base')
    ap.add_argument('--validation', action='append', metavar='REPORT_JSON',
                    help='validation report with artifact hashes; REPEAT the flag per '
                         'report, e.g. --validation a.json --validation b.json '
                         '(a bare path right after --validation is treated as a normal input file)')
    ap.add_argument('--with-3mf', action='store_true',
                    help='require at least one .3mf file among the packaged inputs')
    args = ap.parse_args()
    misplaced = [f for f in args.files
                 if f.replace('\\', '/').endswith('.validation.json')
                 and f not in (args.validation or [])]
    if misplaced:
        ap.error('%s looks like a validation report but was passed as a normal input file; '
                 'use one --validation flag per report: '
                 '--validation %s --validation <next.json>'
                 % (misplaced[0], misplaced[0]))
    try:
        package(args.files, args.out, args.base, args.validation, args.with_3mf)
    except (ValueError, OSError) as exc:
        ap.error('%s (note: --validation is repeatable — one flag per report, '
                 'e.g. --validation a.json --validation b.json)' % exc)


if __name__ == '__main__':
    main()
