#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read a final artifact and check declared arithmetic; never certify medicine."""
import argparse
import collections
import json
import math
from pathlib import Path
import re
import unicodedata
from check_delivery import read


def normalize(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text).replace('−', '-'))


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def quote_numbers(text):
    return collections.Counter(float(v) for v in re.findall(r'(?<![\d.])-?\d+(?:\.\d+)?(?![\d.])', normalize(text)))


def check(manifest):
    manifest = Path(manifest)
    data = json.loads(manifest.read_text())
    artifact = data['artifact']
    path = Path(artifact['path'])
    path = path if path.is_absolute() else manifest.parent / path
    errors = []
    try:
        loaded = read(path)
    except Exception as error:
        return result([{'code': 'artifact_unreadable', 'errorType': type(error).__name__}], [])
    if loaded['sha256'] != artifact.get('sha256'):
        errors.append({'code': 'final_artifact_changed'})
    if not loaded['textAvailable']:
        errors.append({'code': 'actual_text_unavailable'})
    checks = data.get('checks', [])
    if not isinstance(checks, list) or not checks:
        return result(errors + [{'code': 'no_declared_checks'}], [])
    seen, records = set(), []
    for item in checks:
        if not isinstance(item, dict):
            errors.append({'code': 'invalid_check_record'})
            continue
        cid = item.get('id')
        start = len(errors)

        def fail(code):
            errors.append({'id': cid, 'code': code})

        if not isinstance(cid, str) or not cid or cid in seen:
            fail('missing_or_duplicate_id')
        if isinstance(cid, str):
            seen.add(cid)
        quote = item.get('quote', '')
        if not isinstance(item.get('locator'), str) or not item['locator'].strip():
            fail('missing_final_locator')
        if not isinstance(quote, str) or not quote.strip() or normalize(quote) not in normalize(loaded['text']):
            fail('quote_not_in_final_artifact')
            records.append({'id': cid, 'checked': False})
            continue
        numbers = quote_numbers(quote)

        def bind(values):
            if any(not finite(v) for v in values):
                fail('invalid_number')
                return False
            needed = collections.Counter(float(v) for v in values)
            if any(numbers[v] < count for v, count in needed.items()):
                fail('declared_numbers_not_in_final_quote')
            return True

        kind = item.get('kind')
        if kind == 'estimate_ci':
            values = [item.get(k) for k in ('estimate', 'lower', 'upper')]
            if bind(values):
                value, lower, upper = values
                if lower > upper:
                    fail('confidence_interval_reversed')
                elif not lower <= value <= upper:
                    fail('estimate_outside_its_interval_check_definition')
            roles = ('within_arm', 'between_arms', 'event_rate')
            if item.get('measureType') not in roles or item.get('columnType') not in roles:
                fail('missing_measure_or_column_type')
            elif item['measureType'] != item['columnType']:
                fail('measure_in_wrong_declared_column')
        elif kind == 'result_scope':
            for key in ('sampleText', 'windowText'):
                text = item.get(key)
                if not isinstance(text, str) or not text.strip() or normalize(text) not in normalize(quote):
                    fail(key + '_missing_from_final_result')
        elif kind == 'duration_total':
            minutes, expected = item.get('minutes'), item.get('expectedMinutes')
            if not isinstance(minutes, list) or not minutes or not finite(expected) or expected <= 0:
                fail('invalid_duration_plan')
            elif bind(minutes):
                if any(v < 0 for v in minutes) or not math.isclose(sum(minutes), expected, abs_tol=0.01):
                    fail('duration_total_mismatch')
                if 'claimedDiscussionRatio' in item:
                    discussion = item.get('discussionMinutes')
                    base = item.get('discussionBaseMinutes', sum(minutes))
                    ratio = item['claimedDiscussionRatio']
                    if not all(finite(v) for v in (discussion, base, ratio)) or base <= 0 or not 0 <= discussion <= base or not 0 <= ratio <= 1:
                        fail('invalid_discussion_ratio')
                    elif not math.isclose(discussion / base, ratio, abs_tol=0.01):
                        fail('discussion_ratio_mismatch')
        else:
            fail('unsupported_check_kind')
        records.append({'id': cid, 'checked': len(errors) == start})
    return result(errors, records)


def result(errors, records):
    return {'passed': not errors, 'errors': errors, 'checks': records,
            'allClaimsDiscovered': False, 'medicalAccuracyVerified': False,
            'sourceSupportVerified': False, 'visualReviewCompleted': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    output = check(args.manifest)
    args.report.write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(output, ensure_ascii=False))
    raise SystemExit(0 if output['passed'] else 1)
