#!/usr/bin/env python3
"""Check submitted analysis invariants; this does not validate the source data.

Usage: python verify_analysis.py checks.json
Exit codes: 0 checked invariants pass; 1 failed invariants; 2 invalid input.
Only Python standard library is required.
"""
import argparse
import json
import math
import sys
from pathlib import Path


class InvalidInput(ValueError):
    pass


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidInput('Expected a numeric value, not a string or boolean')
    if not math.isfinite(value):
        raise InvalidInput('Non-finite numeric value')
    return value


def count(value):
    number(value)
    if not isinstance(value, int) or value < 0:
        raise InvalidInput('Counts must be nonnegative integers')
    return value


def identifiers(value, label):
    if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
        raise InvalidInput(f'{label}: IDs must be nonempty strings in a list')
    if len(set(value)) != len(value):
        raise InvalidInput(f'{label}: duplicate IDs in the supplied list')
    return set(value)


def close(a, b, decimals):
    if isinstance(decimals, bool) or not isinstance(decimals, int) or not 0 <= decimals <= 12:
        raise InvalidInput('decimals must be an integer from 0 to 12')
    return abs(number(a) - number(b)) <= 0.5 * 10 ** (-decimals) + 1e-12


def audit(bundle):
    sections = {'rates', 'paired', 'partitions', 'model_splits', 'holm', 'equalities', 'gates'}
    if not isinstance(bundle, dict) or not bundle or set(bundle) - sections:
        raise InvalidInput('Expected a nonempty object containing only documented sections')
    failures = []
    checked = 0
    seen = set()

    def require(ok, section, name, message):
        if not ok:
            failures.append({'section': section, 'id': name, 'error': message})

    for section, records in bundle.items():
        if not isinstance(records, list):
            raise InvalidInput(f'{section} must be a list')
        for row in records:
            if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id']:
                raise InvalidInput(f'{section}: each item must have a nonempty string id')
            name = row['id']
            if (section, name) in seen:
                raise InvalidInput(f'Duplicate check ID in {section}: {name}')
            seen.add((section, name))
            checked += 1
            if section == 'rates':
                numerator, denominator = count(row['numerator']), count(row['denominator'])
                require(numerator <= denominator, section, name, 'Numerator exceeds denominator')
                unit = row['unit']
                if unit not in ('percent', 'proportion'):
                    raise InvalidInput('Rate unit must be percent or proportion')
                if denominator == 0:
                    require(row['reported'] is None, section, name, 'Zero denominator must be reported as null/N/A')
                else:
                    actual = numerator / denominator * (100 if unit == 'percent' else 1)
                    require(close(row['reported'], actual, row['decimals']), section, name,
                            f'Reported rate differs from recomputed rate {actual}')
            elif section == 'paired':
                n00, n01, n10, n11 = [count(row[k]) for k in ('n00', 'n01', 'n10', 'n11')]
                require(sum((n00, n01, n10, n11)) == count(row['n']), section, name, 'Paired cells do not sum to N')
                require(n10 + n11 == count(row['baseline_correct']), section, name, 'Baseline total/axis mismatch')
                require(n01 + n11 == count(row['candidate_correct']), section, name, 'Candidate total/axis mismatch')
            elif section == 'partitions':
                universe = identifiers(row['universe'], 'universe')
                groups = row['groups']
                if not isinstance(groups, dict) or not groups:
                    raise InvalidInput('Partition groups must be a nonempty object')
                union = set()
                overlap = set()
                for group, values in groups.items():
                    current = identifiers(values, str(group))
                    overlap.update(union & current)
                    union.update(current)
                require(not overlap, section, name, f'{len(overlap)} IDs appear in multiple groups')
                require(union == universe, section, name,
                        f'Partition mismatch: {len(universe-union)} missing, {len(union-universe)} extra IDs')
            elif section == 'model_splits':
                split = {k: identifiers(row[k], k) for k in ('fit_ids', 'calibration_ids', 'evaluation_ids')}
                if any(not s for s in split.values()):
                    raise InvalidInput('A calibrated-model check needs nonempty fit, calibration and evaluation IDs')
                keys = list(split)
                for i, a in enumerate(keys):
                    for b in keys[i+1:]:
                        overlap = split[a] & split[b]
                        require(not overlap, section, name, f'{a} overlaps {b}: {len(overlap)} IDs')
            elif section == 'holm':
                raw, reported = row['raw'], row['adjusted']
                if not isinstance(raw, list) or not raw or not isinstance(reported, list) or len(raw) != len(reported):
                    raise InvalidInput('Holm arrays must be nonempty lists of equal length')
                if any(not 0 <= number(v) <= 1 for v in raw + reported):
                    raise InvalidInput('p values must lie in [0,1]')
                actual = [0] * len(raw)
                previous = 0
                for position, index in enumerate(sorted(range(len(raw)), key=lambda i: raw[i])):
                    previous = max(previous, min(1, raw[index] * (len(raw) - position)))
                    actual[index] = previous
                require(all(close(a, b, row['decimals']) for a, b in zip(actual, reported)),
                        section, name, f'Holm adjusted p mismatch; recomputed {actual}')
            elif section == 'equalities':
                require(close(row['left'], row['right'], row['decimals']), section, name,
                        'Values differ beyond the declared display precision')
            elif section == 'gates':
                required = row['required']
                states = {'pass', 'fail', 'unknown'}
                if not isinstance(required, dict) or not required or any(x not in states for x in required.values()):
                    raise InvalidInput('Required gates must be a nonempty mapping of pass/fail/unknown')
                if row['reported'] not in states:
                    raise InvalidInput('Reported gate status must be pass/fail/unknown')
                actual = 'fail' if 'fail' in required.values() else ('unknown' if 'unknown' in required.values() else 'pass')
                require(row['reported'] == actual, section, name, f'Reported gate status must be {actual}')
    if checked == 0:
        raise InvalidInput('No check items were supplied')
    return {'checked': checked, 'passed': not failures, 'failures': failures,
            'scope': 'Submitted invariants only; not proof of data authenticity or analytical validity'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checks', type=Path)
    args = parser.parse_args()
    try:
        bundle = json.loads(args.checks.read_text(encoding='utf-8'))
        result = audit(bundle)
    except (InvalidInput, KeyError, TypeError, OSError, ValueError, OverflowError) as error:
        print(json.dumps({'input_error': str(error)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
