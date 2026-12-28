#!/usr/bin/env python3
"""A useful report can use its own structure without boilerplate sections."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    runtime = json.loads((ROOT / 'config/runtime.json').read_text(encoding='utf-8'))
    assert all(not mode['required_sections'] for mode in runtime['modes'].values())
    with tempfile.TemporaryDirectory() as directory:
        directory = Path(directory)
        facts = directory / 'facts.json'
        facts.write_text(json.dumps({'meta': {'mode': '快速初筛'}, 'claims': []}, ensure_ascii=False), encoding='utf-8')
        report = directory / 'report.md'
        report.write_text('# 某公司\n\n先核实客户是否持续付款，再决定是否投入下一轮研究。', encoding='utf-8')
        command = [sys.executable, str(ROOT / 'scripts/lint_report.py'), str(report), str(facts)]
        good = subprocess.run(command, capture_output=True, text=True)
        assert good.returncode == 0, good.stdout + good.stderr
    print('PASS flexible reader-facing report')


if __name__ == '__main__':
    raise SystemExit(main())
