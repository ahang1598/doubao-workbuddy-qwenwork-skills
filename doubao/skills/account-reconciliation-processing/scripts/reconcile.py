"""Offline Decimal arithmetic for declared, same-scope balances. No policy decisions."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import os
from pathlib import Path
import tempfile
import warnings

CENT = Decimal('0.01')
# Currency support is a precision boundary, not a settlement or accounting rule.
SUPPORTED_CURRENCIES = frozenset(('CNY', 'EUR', 'USD', 'GBP', 'HKD', 'SGD', 'AUD', 'CAD', 'CHF'))


def number(value):
    if isinstance(value, (bool, float)) or not isinstance(value, (str, int, Decimal)):
        raise ValueError('Expected decimal string or integer')
    try:
        result = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError('Invalid decimal') from None
    if not result.is_finite() or abs(result) > Decimal('1e18'):
        raise ValueError('Unsupported number')
    return result


def money(value):
    original = number(value)
    rounded = original.quantize(CENT, rounding=ROUND_HALF_UP)
    if rounded != original:
        raise ValueError('Source amount exceeds two-decimal precision')
    return rounded


def required_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Missing text')
    return value


def require_currency(currency):
    if currency not in SUPPORTED_CURRENCIES:
        raise ValueError('Unsupported currency precision')


def balance_bridge(*, side_a, side_b, scope, adjustments=()):
    """Only calculates the signed effect of caller-supplied adjustments."""
    keys = ('entity', 'account', 'period', 'currency', 'comparison_id')
    if not isinstance(scope, dict):
        raise ValueError('Expected comparison scope')
    for key in keys:
        required_text(scope[key])
    require_currency(scope['currency'])
    if not isinstance(adjustments, (list, tuple)):
        raise ValueError('Expected adjustment list')
    if side_a is None or side_b is None:
        if adjustments:
            raise ValueError('Cannot adjust missing balance')
        return {'status': 'not_calculable', 'difference': None, 'residual': None}
    difference = money(side_a) - money(side_b)
    effects, seen = [], set()
    for item in adjustments:
        if not isinstance(item, dict) or not isinstance(item.get('scope'), dict):
            raise ValueError('Expected adjustment with scope')
        item_id = required_text(item['id'])
        if item_id in seen:
            raise ValueError('Duplicate adjustment ID')
        seen.add(item_id)
        if any(item['scope'][key] != scope[key] for key in keys):
            raise ValueError('Cross-scope adjustment')
        required_text(item['evidence'])
        if item['side'] not in ('A', 'B'):
            raise ValueError('Unknown affected side')
        delta = money(item['delta'])
        effects.append(delta if item['side'] == 'A' else -delta)
    effect_total = sum(effects, Decimal(0))
    residual = difference + effect_total
    return {'status': 'calculable', 'difference': difference, 'effects': effects,
            'residual': residual, 'reconstruction': residual - effect_total}


def balance_rollforward(opening, inflows, outflows, reported_closing):
    """Opening plus declared inflows minus declared outflows; no classification."""
    if not isinstance(inflows, (list, tuple)) or not isinstance(outflows, (list, tuple)):
        raise ValueError('Expected flow lists')
    ins, outs = [money(value) for value in inflows], [money(value) for value in outflows]
    if any(value < 0 for value in ins + outs):
        raise ValueError('Separate inflows and outflows must be non-negative')
    expected = money(opening) + sum(ins, Decimal(0)) - sum(outs, Decimal(0))
    return {'expected': expected, 'difference': expected - money(reported_closing)}


def correction(recorded_effect, correct_effect):
    """Subtract actual recorded effect from the independently established correct effect."""
    return money(correct_effect) - money(recorded_effect)


OPERATIONS = {function.__name__: function for function in
              (balance_bridge, balance_rollforward, correction)}


def write_result(text, path):
    """Stage complete UTF-8 output, publish without replacing a caller-owned file."""
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.recon-', suffix='.json', delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(text + '\n')
        os.link(temporary, path)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                warnings.warn('Temporary JSON cleanup failed; publication state is unchanged', RuntimeWarning)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='JSON operation and arguments')
    parser.add_argument('--output', type=Path, help='Optional JSON path; refuses overwrite')
    args = parser.parse_args()
    try:
        if args.input.stat().st_size > 2_000_000:
            raise ValueError('Input exceeds 2 MB')
        request = json.loads(args.input.read_text(encoding='utf-8'))
        if not isinstance(request, dict) or not isinstance(request.get('arguments'), dict):
            raise ValueError('Expected request object and argument object')
        operation = request.get('operation')
        if not isinstance(operation, str) or operation not in OPERATIONS:
            raise ValueError('Unsupported operation; only generic arithmetic is available')
        result = OPERATIONS[operation](**request['arguments'])
        text = json.dumps(result, default=str, ensure_ascii=False, indent=2)
        if args.output:
            write_result(text, args.output)
        else:
            print(text)
    except (ValueError, KeyError, TypeError, OSError, InvalidOperation) as exc:
        parser.error(f'No result produced: {type(exc).__name__}; check documented input and path')


if __name__ == '__main__':
    main()
