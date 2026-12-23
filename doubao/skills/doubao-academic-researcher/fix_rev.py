import json
d={"stage":"review-writing","read_gate":"pass","self_gate":"pass","draft_shape_checked":"pass","ready_for_final":"yes","paragraph_count":6,"word_count":1670,"draft_path":".workflow/review_draft_agents.md"}
json.dump(d,open(".workflow/review_handoff.json","w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("ok")
