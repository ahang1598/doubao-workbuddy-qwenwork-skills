#!/usr/bin/env python3
import subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def run(path,*extra):return subprocess.run([sys.executable,str(ROOT/"scripts/lint_direct_response.py"),str(path),*extra],capture_output=True,text=True)
def main():
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        good=temp/"good.md";good.write_text("依据公司公告，收入为100亿元（https://example.com/filing）。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(good).returncode==0
        marker=temp/"marker.md";marker.write_text("收入增长 {fact:revenue}。",encoding="utf-8")
        assert run(marker).returncode!=0
        caveat_stack=temp/"caveat-stack.md";caveat_stack.write_text("部署不等于验收，验收不等于回款，论文结果不外推产品。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(caveat_stack).returncode!=0
        number=temp/"number.md";number.write_text("毛利率为35%，没有来源。",encoding="utf-8")
        result = run(number)
        assert result.returncode == 0 and "possible missing source" in result.stdout
        plain_source = temp / "plain-source.md"
        plain_source.write_text("公司披露毛利率为35%。来源：公司年度报告，第12页。", encoding="utf-8")
        assert run(plain_source).returncode == 0
        route=temp/"route.md";route.write_text("当前请求不适用，请使用相邻任务。\n"+"扩写"*500,encoding="utf-8")
        assert run(route,"--route-only").returncode!=0
        blanket=temp/"blanket.md";blanket.write_text("缺少 Term Sheet，因此无法分析该项目。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(blanket).returncode!=0
        meeting=temp/"meeting.md";meeting.write_text("补证全部完成后方可安排管理层初会。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(meeting).returncode!=0
        mechanical=temp/"mechanical.md";mechanical.write_text("满足四项中的两项即可推进。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(mechanical).returncode!=0
        conflated=temp/"conflated.md";conflated.write_text("进入数据室意味着投资推进通过。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(conflated).returncode!=0
        adjacent=temp/"adjacent.md";adjacent.write_text("同类产品的销售证明目标技术已经商业化。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(adjacent).returncode!=0
        focused_meeting=temp/"focused-meeting.md";focused_meeting.write_text("初会先问客户是否已经验收和付款，因为答案会改变是否继续投入尽调资源的决定。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(focused_meeting).returncode==0
        footnote=temp/"footnote.md";footnote.write_text("据客户公告，合同金额为100亿元。[^customer]\n\n[^customer]: https://example.com/contract\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(footnote).returncode==0
        partial=temp/"partial.md";partial.write_text("公开信息支持方向性研究；交易条款缺失只使交易可行性与回报保持 unknown，仍值得用高信息价值问题开展证伪型初会。\n\n本内容仅供研究，不构成投资建议。",encoding="utf-8")
        assert run(partial).returncode==0
    print("PASS private-market-project-evaluation direct response");return 0
if __name__=="__main__":raise SystemExit(main())
