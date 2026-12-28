#!/usr/bin/env python3
"""Reader-facing answers stay natural while key financial safeguards remain."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(path):
    return subprocess.run([sys.executable, str(ROOT / "scripts/lint_direct_response.py"), str(path)], capture_output=True, text=True)


def main():
    config = json.loads((ROOT / "config/runtime.json").read_text(encoding="utf-8"))
    assert "output_hard_template" not in config["search_contract"]
    assert all(not mode["required_sections"] for mode in config["modes"].values())
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "answer.md"
        path.write_text("按你提供的数据，月收入 2 万元、必要支出 1 万元，目前每月可结余约 1 万元。先核对贷款最低还款，再安排这笔结余。", encoding="utf-8")
        assert run(path).returncode == 0
        path.write_text("月收入 2 万元[用户·自述]。", encoding="utf-8")
        assert run(path).returncode != 0
    print("PASS natural wealth-planning output")


if __name__ == "__main__":
    raise SystemExit(main())
