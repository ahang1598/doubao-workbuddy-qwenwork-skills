#!/usr/bin/env python3
"""Decimal arithmetic audit; validates claims, never authorizes a release."""
import argparse
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_UP, ROUND_HALF_EVEN
import json
from pathlib import Path
import sys

ROUNDING = {'ROUND_HALF_UP': ROUND_HALF_UP, 'ROUND_HALF_EVEN': ROUND_HALF_EVEN}
OPERANDS = {'bytes_to_mib': ('value',), 'excess_percent': ('actual', 'threshold'),
            'ratio_percent': ('numerator', 'denominator'), 'difference': ('actual', 'baseline')}


def number(value):
    if isinstance(value, bool) or len(str(value)) > 120:
        raise ValueError('invalid numeric input')
    result = Decimal(str(value))
    if not result.is_finite() or abs(result.adjusted()) > 100:
        raise ValueError('non-finite or out-of-range input')
    return result


def calculate(item):
    if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id']:
        raise ValueError('metric ID required')
    op = item.get('op')
    if op not in OPERANDS:
        raise ValueError('unsupported operation')
    places = item.get('places', 2)
    if isinstance(places, bool) or not isinstance(places, int) or not 0 <= places <= 12:
        raise ValueError('invalid places')
    rounding = ROUNDING.get(item.get('rounding', 'ROUND_HALF_UP'))
    if rounding is None:
        raise ValueError('invalid rounding')
    row = {'id': item['id'], 'op': op, 'display_value': None, 'value': None,
           'claim_status': 'NOT_PROVIDED'}
    fields = OPERANDS[op]
    # Validate every supplied operand even if a different operand is unknown.
    parsed = {field: number(item[field]) for field in fields if item.get(field) is not None}
    if len(parsed) != len(fields):
        row['status'] = 'UNKNOWN'
    else:
        values = [parsed[field] for field in fields]
        with localcontext() as ctx:
            ctx.prec = 256
            if op in {'excess_percent', 'ratio_percent'} and values[1] == 0:
                row['status'] = 'UNDEFINED'
            else:
                if op == 'bytes_to_mib':
                    value = values[0] / Decimal(2 ** 20)
                elif op == 'excess_percent':
                    value = (values[0] - values[1]) / values[1] * 100
                elif op == 'ratio_percent':
                    value = values[0] / values[1] * 100
                else:
                    value = values[0] - values[1]
                displayed = value.quantize(Decimal(1).scaleb(-places), rounding=rounding)
                row.update(status='COMPUTED', value=str(value), display_value=str(displayed))
    if 'claimed' in item:
        claimed = item['claimed']
        if row['status'] == 'COMPUTED':
            agrees = claimed is not None and number(claimed) == Decimal(row['display_value'])
        else:
            agrees = claimed is None
        row['claim_status'] = 'MATCH' if agrees else 'MISMATCH'
    return row


def audit(payload):
    items = payload.get('metrics') if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError('nonempty metrics list required')
    rows, seen = [], set()
    for item in items:
        try:
            row = calculate(item)
            if row['id'] in seen:
                raise ValueError('duplicate metric ID')
            seen.add(row['id'])
        except (ValueError, InvalidOperation, TypeError) as exc:
            row = {'id': item.get('id') if isinstance(item, dict) else None,
                   'status': 'ERROR', 'error_type': type(exc).__name__}
        rows.append(row)
    ok = all(row['status'] != 'ERROR' and row.get('claim_status') != 'MISMATCH' for row in rows)
    return {'scope': 'arithmetic_and_supplied_claims_only', 'checks_passed': ok,
            'all_values_computed': all(row['status'] == 'COMPUTED' for row in rows),
            'metrics': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True)
    args = parser.parse_args()
    try:
        result = audit(json.loads(Path(args.input).read_text(encoding='utf-8-sig')))
    except (OSError, ValueError) as exc:
        print(json.dumps({'checks_passed': False, 'error_type': type(exc).__name__}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['checks_passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
