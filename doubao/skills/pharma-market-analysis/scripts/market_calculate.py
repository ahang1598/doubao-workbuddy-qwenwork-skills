#!/usr/bin/env python3
"""Auditable arithmetic for explicitly scoped market inputs. No retrieval or eval."""
from decimal import Decimal, InvalidOperation, localcontext
import json
import sys


def number(value, name):
    if isinstance(value, bool) or value is None:
        raise ValueError(f'{name}: expected a finite decimal number')
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f'{name}: invalid decimal') from None
    if not result.is_finite():
        raise ValueError(f'{name}: expected a finite decimal number')
    return result


def text_value(value):
    return format(value.normalize(), 'f') if isinstance(value, Decimal) else value


def require_text(request, key):
    if not isinstance(request.get(key), str) or not request[key].strip():
        raise ValueError(f'{key}: nonempty text is required')


def calculate(request):
    if not isinstance(request, dict):
        raise ValueError('request must be an object')
    require_text(request, 'scope')
    operation = request.get('operation')
    out = {'operation': operation, 'scope': request['scope'], 'inputs': request}
    if operation == 'capacity':
        require_text(request, 'base_unit')
        total = number(request.get('base'), 'base')
        if total < 0:
            raise ValueError('base must be nonnegative')
        steps = [{'name': 'base', 'quantity': total}]
        seen = set()
        factors = request.get('factors', [])
        if not isinstance(factors, list):
            raise ValueError('factors must be an array')
        for factor in factors:
            if not isinstance(factor, dict):
                raise ValueError('each factor must be an object')
            require_text(factor, 'name')
            if factor['name'] in seen:
                raise ValueError('duplicate factor name')
            seen.add(factor['name'])
            if ('rate' in factor) == ('multiplier' in factor):
                raise ValueError('a factor must have exactly one rate or multiplier')
            key = 'rate' if 'rate' in factor else 'multiplier'
            value = number(factor[key], key)
            if value < 0 or (key == 'rate' and value > 1):
                raise ValueError('rate must be in [0,1]; multiplier must be nonnegative')
            total *= value
            steps.append({'name': factor['name'], key: value, 'quantity': total})
        out.update(quantity=total, quantity_unit=request['base_unit'], steps=steps,
                   formula='base * each conditional rate/multiplier')
        if 'revenue_per_unit' in request:
            require_text(request, 'currency')
            require_text(request, 'period')
            price = number(request['revenue_per_unit'], 'revenue_per_unit')
            if price < 0:
                raise ValueError('revenue_per_unit must be nonnegative')
            out.update(revenue=total * price, currency=request['currency'], period=request['period'],
                       revenue_formula='final_quantity * revenue_per_unit')
    elif operation == 'share':
        require_text(request, 'unit')
        numerator = number(request.get('numerator'), 'numerator')
        denominator = number(request.get('denominator'), 'denominator')
        if denominator <= 0 or numerator < 0 or numerator > denominator:
            raise ValueError('share requires 0 <= numerator <= positive denominator')
        out.update(share=numerator / denominator, share_percent=numerator / denominator * 100,
                   formula='numerator / denominator')
    elif operation == 'growth':
        require_text(request, 'unit')
        previous = number(request.get('previous'), 'previous')
        current = number(request.get('current'), 'current')
        periods = number(request.get('periods'), 'periods')
        if periods <= 0:
            raise ValueError('periods must be positive')
        out['delta'] = current - previous
        out['formula'] = '(current - previous) / previous; (current / previous) ** (1 / periods) - 1'
        if previous <= 0 or current < 0:
            out.update(growth_rate=None, cagr=None, note='Nonpositive baseline or negative current value: ordinary growth/CAGR not applicable.')
        else:
            out['growth_rate'] = (current - previous) / previous
            out['cagr'] = (current / previous) ** (Decimal(1) / periods) - 1 if current else Decimal(-1)
    elif operation == 'contribution':
        require_text(request, 'unit')
        rows = request.get('rows')
        if not isinstance(rows, list) or not rows:
            raise ValueError('rows must be a nonempty array')
        result, seen = [], set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError('each row must be an object')
            require_text(row, 'key')
            if row['key'] in seen:
                raise ValueError('duplicate row key')
            seen.add(row['key'])
            previous = number(row.get('previous'), 'previous')
            current = number(row.get('current'), 'current')
            result.append({'key': row['key'], 'previous': previous, 'current': current, 'delta': current - previous})
        previous = sum((r['previous'] for r in result), Decimal(0))
        current = sum((r['current'] for r in result), Decimal(0))
        delta = current - previous
        for row in result:
            row['net_change_contribution'] = row['delta'] / delta if delta else None
        out.update(rows=result, total_previous=previous, total_current=current, total_delta=delta,
                   formula='row_delta = current - previous; contribution = row_delta / total_delta')
        if not delta:
            out['note'] = 'Zero net change: contribution ratios are undefined; row deltas remain meaningful.'
    else:
        raise ValueError('operation must be capacity, share, growth, or contribution')
    return out


def main():
    try:
        request = json.load(sys.stdin, parse_float=Decimal, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON number')))
        with localcontext() as context:
            context.prec = 32
            result = calculate(request)
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=False, indent=2, default=text_value))
        return 0
    except (ValueError, TypeError, KeyError, InvalidOperation) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
