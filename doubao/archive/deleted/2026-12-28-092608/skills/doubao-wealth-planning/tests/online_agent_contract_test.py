#!/usr/bin/env python3
"""Current rules are sourced without a fixed search or audit pipeline."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    source = (ROOT / "references/source-policy.md").read_text(encoding="utf-8")
    config = json.loads((ROOT / "config/runtime.json").read_text(encoding="utf-8"))
    assert "官方材料" in skill and "家庭数据以用户提供" in skill
    assert "授权" in skill
    assert "发布机关或发行方原文" in source
    assert config["search_contract"]["fixed_call_budget"] is False
    assert config["search_contract"]["mandatory_claim_ledger"] is False
    assert config["search_contract"]["seed_may_replace_household_inputs"] is False
    print("PASS wealth-planning source and authorization rules")


if __name__ == "__main__":
    raise SystemExit(main())
