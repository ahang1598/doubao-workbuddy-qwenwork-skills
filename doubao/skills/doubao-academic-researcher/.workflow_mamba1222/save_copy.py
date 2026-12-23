from pathlib import Path

wf = Path(".workflow_mamba1222")
body = (wf / "report_body.md").read_text(encoding="utf-8")
draft = (wf / "review_draft.md").read_text(encoding="utf-8").strip()
mmd = (wf / "figures" / "logic_graph.mmd").read_text(encoding="utf-8").strip()
fence = chr(96) * 3
body = body.replace("{{REVIEW_DRAFT}}", draft).replace("{{WHITEBOARD}}", fence + "mermaid\n" + mmd + "\n" + fence)
out = Path(r"D:\AI\xiaoyi\hu\compare\doubao\paper-search-1222\Mamba论文与2026突破调研.md")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(body, encoding="utf-8")
print(out, len(body))
