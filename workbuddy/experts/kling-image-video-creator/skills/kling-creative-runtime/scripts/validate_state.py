#!/usr/bin/env python3
"""Validate a Kling creative workflow state without third-party packages."""

from __future__ import annotations

import json
import sys
from pathlib import Path


REQUIRED = {
    "workflow_id",
    "workflow_type",
    "state_version",
    "stage",
    "stage_status",
    "locked_inputs",
    "artifacts",
    "confirmation_receipts",
    "submissions",
    "pending_actions",
    "blocked_reason",
    "allowed_next_actions",
}

STAGES = {"intake", "facts", "concept", "script", "assets", "prompts", "generation", "review", "assembly", "delivery"}
STATUSES = {"draft", "awaiting_confirmation", "confirmed", "submitted", "ready", "blocked", "invalidated", "delivered"}


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_state.py <state.json>", file=sys.stderr)
        return 2
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    errors = []
    missing = sorted(REQUIRED - data.keys())
    if missing:
        errors.append("missing keys: " + ", ".join(missing))
    if data.get("stage") not in STAGES:
        errors.append("invalid stage")
    if data.get("stage_status") not in STATUSES:
        errors.append("invalid stage_status")
    if not isinstance(data.get("state_version"), int) or data.get("state_version", 0) < 1:
        errors.append("state_version must be a positive integer")
    submissions = data.get("submissions", [])
    submitted_keys = [item.get("submission_key") for item in submissions if item.get("status") != "not_submitted"]
    duplicates = sorted({key for key in submitted_keys if key and submitted_keys.count(key) > 1})
    if duplicates:
        errors.append("duplicate submitted keys: " + ", ".join(duplicates))
    if data.get("stage_status") == "delivered":
        if data.get("pending_actions"):
            errors.append("delivered state cannot have pending_actions")
        if data.get("blocked_reason"):
            errors.append("delivered state cannot have blocked_reason")
    if errors:
        print("INVALID")
        print("\n".join(errors))
        return 1
    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
