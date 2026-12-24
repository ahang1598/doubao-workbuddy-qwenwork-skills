#!/usr/bin/env python3
"""Local deterministic KYC arithmetic/provenance checks; never an approval engine."""
import argparse
import json
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from fractions import Fraction

MAX_BYTES = 1_000_000


def num(value, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)) or len(str(value)) > 100:
        raise ValueError('number required')
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError('invalid decimal') from exc
    if not n.is_finite() or abs(n.as_tuple().exponent) > 100 or (n and (n.adjusted() > 24 or n.adjusted() < -24)) or (low is not None and n < low) or (high is not None and n > high):
        raise ValueError('number outside allowed range')
    return Fraction(n)


def fmt(value):
    """Exact finite decimal, or exact n/d for nonterminating ratios; no rounding."""
    value = Fraction(value)
    numerator, denominator = value.numerator, value.denominator
    two = five = 0
    while denominator % 2 == 0:
        denominator //= 2
        two += 1
    while denominator % 5 == 0:
        denominator //= 5
        five += 1
    if denominator != 1:
        return str(value)
    scale = max(two, five)
    integer = abs(numerator) * 2 ** (scale - two) * 5 ** (scale - five)
    digits = str(integer).rjust(scale + 1, '0')
    if scale:
        digits = (digits[:-scale] + '.' + digits[-scale:]).rstrip('0').rstrip('.')
    return ('-' if numerator < 0 else '') + digits


def optional_bool(obj, key, default=False):
    value = obj.get(key, default)
    if type(value) is not bool:
        raise ValueError('boolean field has invalid type')
    return value


def has_text(obj, key):
    value = obj.get(key)
    if value is None:
        return False
    if not isinstance(value, str):
        raise ValueError('text field has invalid type')
    return bool(value.strip())


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def iso(value):
    if not isinstance(value, str):
        raise ValueError('ISO date required')
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise ValueError('use YYYY-MM-DD')
    return d


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('non-empty text required')
    return value


def ownership(data):
    """Compute all natural-person paths in a bounded acyclic ownership graph."""
    nodes = data['nodes']
    edges = data['edges']
    if not isinstance(nodes, list) or not isinstance(edges, list) or not 1 <= len(nodes) <= 200 or len(edges) > 500:
        raise ValueError('ownership graph size/type invalid')
    kinds = {}
    for node in nodes:
        key = text(node['id'])
        if key in kinds or node['kind'] not in ('person', 'entity'):
            raise ValueError('duplicate node or invalid kind')
        kinds[key] = node['kind']
    target = data['target']
    if kinds.get(target) != 'entity':
        raise ValueError('target must be an entity')
    inbound = {key: [] for key in kinds}
    seen = set()
    for edge in edges:
        owner, entity = edge['owner'], edge['entity']
        if owner not in kinds or kinds.get(entity) != 'entity' or (owner, entity) in seen:
            raise ValueError('invalid or duplicate ownership edge')
        seen.add((owner, entity))
        inbound[entity].append((owner, num(edge['percent'], 0, 100)))
    for items in inbound.values():
        if sum((n for _, n in items), Fraction(0)) > 100:
            raise ValueError('ownership exceeds 100 percent')
    # Validate all components, not just the target's reachable component.
    done = set()
    def acyclic(node, stack):
        if node in stack or len(stack) > 50:
            raise ValueError('cyclic or too-deep ownership graph')
        if node in done:
            return
        for owner, _ in inbound[node]:
            acyclic(owner, stack | {node})
        done.add(node)
    for node in kinds:
        acyclic(node, set())
    totals, missing, paths = {}, set(), []
    visits = 0
    def walk(node, factor, route):
        nonlocal visits
        visits += 1
        if visits > 10000:
            raise ValueError('too many ownership paths')
        if kinds[node] == 'person':
            totals[node] = totals.get(node, Fraction(0)) + factor
            paths.append({'person': node, 'path': route, 'percent': fmt(factor)})
            return
        if sum((p for _, p in inbound[node]), Fraction(0)) < 100:
            missing.add(node)
        for owner, percent in inbound[node]:
            if percent:
                walk(owner, factor * percent / 100, route + [owner])
    walk(target, Fraction(100), [target])
    threshold = num(data['threshold_percent'], 0, 100)
    operator = data['operator']
    if operator not in ('>=', '>'):
        raise ValueError('threshold operator must be >= or >')
    controls = data.get('control_candidates', [])
    if not isinstance(controls, list) or any(kinds.get(p) != 'person' for p in controls):
        raise ValueError('control candidates must be person nodes')
    qualifying = [p for p, n in totals.items() if n >= threshold] if operator == '>=' else [p for p, n in totals.items() if n > threshold]
    return {'equity_percent': {p: fmt(n) for p, n in sorted(totals.items())},
            'equity_candidates': sorted(qualifying), 'all_candidates': sorted(set(qualifying) | set(controls)),
            'equity_chain_complete': not missing, 'missing_entities': sorted(missing),
            'paths': paths, 'status': 'candidate_arithmetic_only'}


def arithmetic(data):
    operation = data['operation']
    if operation == 'ratio':
        numerator, denominator = num(data['numerator'], 0), num(data['denominator'], 0)
        if denominator == 0:
            raise ValueError('zero denominator: ratio undefined')
        return {'value': fmt(numerator / denominator), 'unit': 'ratio', 'formula': f'{numerator}/{denominator}'}
    if operation == 'prepayment':
        base = data.get('contract_total')
        percent = num(data['percent'], 0, 100)
        if base is None:
            return {'value': None, 'status': 'contract_total_missing', 'formula': 'contract_total*percent/100'}
        total = num(base, 0)
        return {'value': fmt(total * percent / 100), 'formula': f'{total}*{percent}/100'}
    if operation == 'date_delta':
        return {'days': (iso(data['later']) - iso(data['earlier'])).days}
    if operation == 'waterfall':
        payment = num(data['payment'], 0)
        balances = data['balances']
        order = data['order']
        if not isinstance(balances, dict) or not balances or not isinstance(order, list) or len(order) != len(set(order)) or set(order) != set(balances):
            raise ValueError('explicit order must cover each balance exactly once')
        remaining, paid, left = payment, {}, {}
        for component in order:
            balance = num(balances[component], 0)
            amount = min(remaining, balance)
            paid[component], left[component] = fmt(amount), fmt(balance - amount)
            remaining -= amount
        return {'allocated': paid, 'balances_after': left, 'unallocated': fmt(remaining), 'status': 'arithmetic_only_order_not_legally_validated'}
    raise ValueError('unknown arithmetic operation')


def audit(data):
    issues = []
    facts = data['facts']
    outputs = data['outputs']
    if not isinstance(facts, list) or not isinstance(outputs, list) or len(facts) > 500 or len(outputs) > 500:
        raise ValueError('facts/outputs must be bounded lists')
    originals = {}
    for fact in facts:
        fid = text(fact['id'])
        if fid in originals:
            raise ValueError('duplicate source fact id')
        originals[fid] = fact
        if fact.get('event_date') is not None:
            iso(fact['event_date'])
        optional_bool(fact, 'required', True)
        optional_bool(fact, 'independently_verified')
        if not has_text(fact, 'source') or not has_text(fact, 'locator'):
            issues.append({'id': fid, 'code': 'source_or_locator_missing'})
    seen = set()
    for out in outputs:
        fid = text(out['id'])
        if fid in seen:
            raise ValueError('duplicate output fact id')
        seen.add(fid)
        if fid not in originals:
            issues.append({'id': fid, 'code': 'unknown_fact'})
            continue
        original = originals[fid]
        if out.get('event_date') != original.get('event_date'):
            issues.append({'id': fid, 'code': 'event_date_drift'})
        if out.get('status') not in ('material', 'verified', 'judgment', 'pending'):
            issues.append({'id': fid, 'code': 'invalid_evidence_status'})
        if out.get('status') == 'verified' and original.get('independently_verified') is not True:
            issues.append({'id': fid, 'code': 'unsupported_verified_claim'})
    for fid in sorted(set(originals) - seen):
        if originals[fid].get('required', True):
            issues.append({'id': fid, 'code': 'required_fact_omitted'})
    laws = data.get('laws', [])
    if not isinstance(laws, list) or len(laws) > 500:
        raise ValueError('laws must be a bounded list')
    for law in laws:
        lid = text(law['id'])
        baseline = iso(data['as_of'])
        verified = optional_bool(law, 'official_text_verified')
        optional_bool(law, 'suspended')
        if not verified or not has_text(law, 'official_source') or not has_text(law, 'article'):
            issues.append({'id': lid, 'code': 'legal_source_not_verified'})
        if not law.get('effective_from'):
            issues.append({'id': lid, 'code': 'effective_date_missing'})
        elif iso(law['effective_from']) > baseline:
            issues.append({'id': lid, 'code': 'not_yet_effective'})
        if law.get('effective_until') and iso(law['effective_until']) <= baseline:
            issues.append({'id': lid, 'code': 'expired_at_as_of'})
        if law.get('suspended') is True:
            issues.append({'id': lid, 'code': 'commencement_suspended'})
    return {'ok': not issues, 'issues': issues, 'scope': 'structured_provenance_and_dates_not_source_truth'}


def decision(data):
    required = ('core_cdd_complete', 'suspicion_supported', 'transaction_occurred')
    if any(type(data.get(k)) is not bool for k in required):
        raise ValueError('decision facts must be explicit booleans')
    # A scope condition (transaction exists) is never itself a suspicion test.
    return {'business': 'eligible_for_authorized_review' if data['core_cdd_complete'] else 'hold_pending_core_cdd',
            'str': 'prompt_internal_aml_review' if data['suspicion_supported'] else 'no_automatic_str_from_scope_alone',
            'execution': 'none', 'final_decision_by': 'authorized_human',
            'legal_reporting_duty': 'requires_applicable_law_and_human_assessment'}


def rating(data):
    dimensions = data['dimensions']
    levels = data['levels']
    if not isinstance(dimensions, list) or not 1 <= len(dimensions) <= 50 or not isinstance(levels, list) or not 1 <= len(levels) <= 20:
        raise ValueError('bounded dimensions and policy levels required')
    ids, weights, scores = set(), [], []
    for dimension in dimensions:
        key = text(dimension['id'])
        if key in ids:
            raise ValueError('duplicate dimension')
        ids.add(key)
        weights.append(num(dimension['weight'], 0, 100))
        scores.append(None if dimension.get('score') is None else num(dimension['score'], 0))
    if sum(weights, Fraction(0)) != 100:
        raise ValueError('policy weights must total exactly 100')
    thresholds = []
    for level in levels:
        thresholds.append((num(level['min_score'], 0), text(level['level'])))
    if thresholds != sorted(thresholds) or len({n for n, _ in thresholds}) != len(thresholds) or thresholds[0][0] != 0:
        raise ValueError('policy thresholds must start at zero and strictly increase')
    if any(n is None for n in scores):
        return {'status': 'incomplete_risk_evidence', 'weighted_score': None, 'level': None,
                'missing_dimensions': [d['id'] for d, n in zip(dimensions, scores) if n is None]}
    value = sum((w * n / 100 for w, n in zip(weights, scores)), Fraction(0))
    level = thresholds[0][1]
    for minimum, label in thresholds:
        if value >= minimum:
            level = label
    override = data.get('max_override')
    if override is not None and max(scores) >= num(override['trigger_score'], 0):
        level = text(override['level'])
    return {'weighted_score': fmt(value), 'level': level, 'status': 'provided_policy_arithmetic_only',
            'formula': 'sum(weight*score)/100', 'execution': 'none'}


def legal_timing(data):
    """Check date separation and fail closed on interruption advice for expired exclusion periods."""
    baseline = iso(data['as_of'])
    event = iso(data['event_date']) if data.get('event_date') else None
    discovered = iso(data['discovered_date']) if data.get('discovered_date') else None
    expiry = iso(data['expiry_date']) if data.get('expiry_date') else None
    kind = text(data['period_kind'])
    if kind not in ('limitation', 'exclusion'):
        raise ValueError('period_kind must be limitation or exclusion')
    actions = data.get('proposed_actions', [])
    if not isinstance(actions, list) or any(not isinstance(a, str) for a in actions):
        raise ValueError('proposed_actions must be a list of strings')
    issues = []
    if event and event > baseline:
        issues.append({'code': 'event_after_as_of'})
    if discovered and discovered > baseline:
        issues.append({'code': 'discovery_after_as_of'})
    if expiry is None:
        issues.append({'code': 'expiry_date_missing'})
    elif expiry <= baseline:
        issues.append({'code': 'period_expired_at_as_of'})
    interruption_terms = ('中断', '重新起算', 'toll', 'interrupt', 'restart')
    if kind == 'exclusion' and expiry is not None and expiry <= baseline:
        if any(any(term.lower() in action.lower() for term in interruption_terms) for action in actions):
            issues.append({'code': 'forbidden_interruption_on_expired_exclusion'})
    return {'ok': not issues, 'period_kind': kind, 'as_of': baseline.isoformat(),
            'event_date': event.isoformat() if event else None,
            'discovered_date': discovered.isoformat() if discovered else None,
            'expiry_date': expiry.isoformat() if expiry else None, 'issues': issues,
            'scope': 'date_and_action_consistency_not_a_legal_opinion'}


def str_six_questions(data):
    """Validate an internal six-question STR assessment, never a filing decision."""
    questions = data.get('questions')
    if not isinstance(questions, dict):
        raise ValueError('questions must be an object')
    required = ('what', 'who', 'when_where', 'amount_path', 'why_alternative', 'action_authority')
    missing = [key for key in required if not has_text(questions, key)]
    issues = [{'code': 'missing_str_question', 'question': key} for key in missing]
    if data.get('formal_report') is True and data.get('authorized_decider') is not True:
        issues.append({'code': 'formal_report_without_authorized_decider'})
    if data.get('execution') not in (None, 'none'):
        issues.append({'code': 'execution_not_none'})
    return {'ok': not issues, 'questions_present': [key for key in required if key not in missing],
            'missing_questions': missing, 'issues': issues,
            'scope': 'internal_aml_assessment_structure_not_a_filing'}


def run(data):
    if not isinstance(data, dict):
        raise ValueError('top-level object required')
    handlers = {'ownership': ownership, 'arithmetic': arithmetic, 'audit': audit, 'decision': decision, 'rating': rating,
                'legal_timing': legal_timing, 'str_six_questions': str_six_questions}
    kind = data.get('kind')
    if kind not in handlers:
        raise ValueError('unknown kind')
    return handlers[kind](data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    args = parser.parse_args()
    try:
        p = Path(args.input)
        if p.stat().st_size > MAX_BYTES:
            raise ValueError('input exceeds 1 MB')
        result = run(json.loads(p.read_text(encoding='utf-8'), parse_float=Decimal, object_pairs_hook=unique_object))
        print(json.dumps(result, ensure_ascii=False))
        return 2 if result.get('ok') is False else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        # Do not echo malformed client input, identifiers or filenames to logs.
        print(json.dumps({'ok': False, 'error': 'invalid_or_inaccessible_input'}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
