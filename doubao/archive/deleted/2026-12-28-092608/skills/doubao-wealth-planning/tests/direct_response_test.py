#!/usr/bin/env python3
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def run(path,*extra):return subprocess.run([sys.executable,str(ROOT/"scripts/lint_direct_response.py"),str(path),*extra],capture_output=True,text=True)
def main():
    skill=(ROOT/"SKILL.md").read_text(encoding="utf-8")
    for boundary in ("不保证收益","家庭数据以用户提供","用户授权"):
        assert boundary in skill
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        good=temp/"good.md";good.write_text("按你提供的数据，月收入 2 万元、支出 1 万元，每月结余约 1 万元。",encoding="utf-8")
        assert run(good).returncode==0
        marker=temp/"marker.md";marker.write_text("收入增长 {fact:revenue}。",encoding="utf-8")
        assert run(marker).returncode!=0
        number=temp/"number.md";number.write_text("月收入 2 万元[用户·自述]。",encoding="utf-8")
        assert run(number).returncode!=0
        route=temp/"route.md";route.write_text("## 投资观点\n请买入股票。",encoding="utf-8")
        assert run(route,"--route-only").returncode!=0
    print("PASS wealth-planning-seed-finance direct response");return 0
if __name__=="__main__":raise SystemExit(main())
