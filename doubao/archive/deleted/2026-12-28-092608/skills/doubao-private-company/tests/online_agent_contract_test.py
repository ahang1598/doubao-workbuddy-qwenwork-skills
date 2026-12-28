#!/usr/bin/env python3
"""The ordinary research path does not require an audit workflow."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from search_router import plan


def main():
    runtime = json.loads((ROOT / 'config/runtime.json').read_text(encoding='utf-8'))
    loading = json.loads((ROOT / 'config/loading-profile.json').read_text(encoding='utf-8'))
    routed = plan({'skill': 'private-market-project-evaluation', 'object_frozen': True, 'needs_current_public_facts': True})
    assert routed['max_calls'] is None
    assert routed['max_calls_is_hard_limit'] is False
    assert routed['repair_calls_reserved_min'] == 0
    assert not any('claim ledger' in item.lower() for item in routed['requirements'])
    assert runtime['search_contract']['mandatory_claim_ledger'] is False
    assert runtime['search_contract']['fixed_call_budget'] is False
    assert all((ROOT / 'references' / ref).is_file() for refs in loading['mode_references'].values() for ref in refs)
    print('PASS research path without audit requirements')


if __name__ == '__main__':
    raise SystemExit(main())
