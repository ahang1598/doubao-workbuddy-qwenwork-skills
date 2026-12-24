"""Small auditable balance roll-forward workbook. No cloud writes, no formula execution."""
import argparse
from decimal import Decimal
import json
import os
import tempfile
import warnings
from pathlib import Path
from reconcile import money, required_text, require_currency, balance_rollforward


def safe_text(value):
    value = required_text(value)
    # Keep business text as text; never let a memo become an executable spreadsheet formula.
    return "'"+value if value.lstrip().startswith(('=', '+', '-', '@')) else value


def create(data, path):
    from openpyxl import Workbook
    path = Path(path)
    if path.exists():
        raise ValueError('Refuse overwrite')
    require_currency(data['currency'])
    if not isinstance(data['flows'], list) or not data['flows'] or len(data['flows']) > 10000:
        raise ValueError('Expected 1..10000 flows')
    ids = [required_text(x['id']) for x in data['flows']]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate transaction ID')
    inflows = [money(x['inflow']) for x in data['flows']]
    outflows = [money(x['outflow']) for x in data['flows']]
    if any(value < 0 for value in inflows + outflows):
        raise ValueError('Separate inflows and outflows must be non-negative')
    total_in = sum(inflows, Decimal(0))
    total_out = sum(outflows, Decimal(0))
    # Reuse validated totals; the roll-forward does not traverse the source flows again.
    result = balance_rollforward(data['opening'], [total_in], [total_out], data['closing'])
    # Excel uses ~15 significant digits; conservatively cap to 13 integer digits + cents.
    raw_amounts = [data['opening'], data['closing'], result['expected'], result['difference'],
                   total_in, total_out, money(data['opening']) + total_in]
    raw_amounts += inflows + outflows
    if any(abs(money(x)) >= Decimal('10000000000000') for x in raw_amounts):
        raise ValueError('Amount exceeds reliable Excel cent precision; use Decimal JSON output')
    wb = Workbook()
    inp = wb.active
    inp.title = 'Inputs'
    inp.append(['Scope', safe_text(data['scope'])])
    inp.append(['Opening', money(data['opening'])])
    inp.append(['Reported closing', money(data['closing'])])
    inp.append(['Currency', data['currency']])
    inp.append(['ID', 'Source reference', 'Memo', 'Inflow', 'Outflow'])
    for flow, inflow, outflow in zip(data['flows'], inflows, outflows):
        inp.append([safe_text(flow['id']), safe_text(flow['source']), safe_text(flow['memo']),
                    inflow, outflow])
    end = inp.max_row
    calc = wb.create_sheet('Reconciliation')
    calc.append(['Metric', 'Formula', 'Independent Decimal result'])
    calc.append(['Expected closing', f'=Inputs!B2+SUM(Inputs!D6:D{end})-SUM(Inputs!E6:E{end})', result['expected']])
    calc.append(['Expected minus reported', '=B2-Inputs!B3', result['difference']])
    calc.append(['Meaning', 'Summary balance only; not full transaction matching or certification'])
    calc.append(['Formula cache', 'Not recalculated by spreadsheet engine; independently recomputed in column C'])
    for sheet in wb:
        sheet.freeze_panes = 'A2'
        for col in sheet.columns:
            sheet.column_dimensions[col[0].column_letter].width = 25
        for row in sheet:
            for cell in row:
                if isinstance(cell.value, (Decimal, int, float)):
                    cell.number_format = '#,##0.00;[Red](#,##0.00)'
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.recon-', suffix='.xlsx', delete=False) as handle:
            temporary = Path(handle.name)
        wb.save(temporary)
        # Publish without replacing a caller-owned file; no generated-output audit.
        # Same-filesystem no-overwrite publish: a concurrent destination is not replaced.
        os.link(temporary, path)
        return {'file': str(path.resolve()), 'expected': str(result['expected']),
                'difference': str(result['difference']), 'formula_cells': ['Reconciliation!B2', 'Reconciliation!B3'],
                'formula_cache_verified': False, 'posted': False}
    finally:
        try:
            wb.close()
        except OSError:
            warnings.warn('Workbook resource close failed; publication state is unchanged', RuntimeWarning)
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                warnings.warn('Temporary workbook cleanup failed; publication state is unchanged', RuntimeWarning)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.input.stat().st_size > 2_000_000:
            raise ValueError('Input over 2 MB')
        data = json.loads(args.input.read_text(encoding='utf-8'))
        print(json.dumps(create(data, args.output), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError, ImportError):
        parser.error('No workbook produced; check schema, openpyxl availability and output path')


if __name__ == '__main__':
    main()
