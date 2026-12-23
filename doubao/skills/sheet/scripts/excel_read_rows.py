"""Read selected columns once into a new NDJSON file, without changing the workbook."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', help='Source .xlsx workbook')
    parser.add_argument('--sheet', required=True, help='Exact worksheet name')
    parser.add_argument('--columns', required=True, help='Explicit column span, for example A:F')
    parser.add_argument('--start-row', type=int, default=1)
    parser.add_argument('--end-row', type=int, help='Inclusive last row; omit to read through stored rows')
    parser.add_argument('--data-only', action='store_true', help='Read existing caches; does not calculate formulas')
    parser.add_argument('--output-path', required=True, help='New NDJSON file; never overwrites existing files')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z]{1,3}(?::[A-Za-z]{1,3})?', args.columns):
        parser.error('--columns requires a column or bounded span such as A or A:F')
    if not 1 <= args.start_row <= 1048576:
        parser.error('invalid row selection')
    if args.end_row is not None and not args.start_row <= args.end_row <= 1048576:
        parser.error('invalid row selection')
    try:
        from openpyxl.utils.cell import column_index_from_string, get_column_letter
        from _excel_ranges import iter_workbook_rows, load_range_workbook
    except ModuleNotFoundError as exc:
        if exc.name != 'openpyxl' and not (exc.name or '').startswith('openpyxl.'):
            print(json.dumps(dict(status='dependency_missing', module=exc.name,
                                  action='Restore the missing skill helper or dependency; read did not start.')))
            return 1
        print(json.dumps(dict(status='dependency_missing', module=exc.name,
                              action='Install openpyxl in this interpreter, then retry the original read.')))
        print('Use the same interpreter: {} -m pip install openpyxl'.format(sys.executable), file=sys.stderr)
        return 1
    parts = args.columns.split(':')
    first = column_index_from_string(parts[0])
    last = column_index_from_string(parts[-1])
    if not 1 <= first <= last <= 16384:
        parser.error('column selection is reversed or exceeds Excel bounds')
    destination = Path(args.output_path)
    if destination.exists() or destination.is_symlink():
        parser.error('--output-path must be a new file, not the source or an existing result')
    temporary = None
    workbook = None
    iterator = None
    rows_read = 0
    last_read = None
    try:
        workbook = load_range_workbook(args.path, data_only=args.data_only)
        iterator = iter_workbook_rows(workbook, args.sheet, first, last, args.start_row, args.end_row)
        destination.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(prefix='.excel-rows-', suffix='.ndjson', dir=destination.parent)
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as stream:
            for row_number, values in iterator:
                stream.write(json.dumps(dict(row=row_number, values=values), ensure_ascii=True, allow_nan=False) + '\n')
                rows_read += 1
                last_read = row_number
                if rows_read % 1000 == 0:
                    print('Read {} rows from {}; last row {}'.format(rows_read, args.sheet, row_number),
                          file=sys.stderr, flush=True)
        os.link(temporary, destination)
    except Exception as exc:
        print(json.dumps(dict(status='read_failed', error=str(exc),
                              action='Read did not finish; fix the reported path, range or input error before retrying.'),
                         ensure_ascii=True))
        return 3
    finally:
        if iterator is not None:
            iterator.close()
        if workbook is not None:
            workbook.close()
        if temporary is not None:
            os.unlink(temporary)
    print(json.dumps(dict(status='read', sheet=args.sheet,
                          columns=[get_column_letter(column) for column in range(first, last + 1)],
                          first_row=args.start_row, last_row=last_read, row_count=rows_read,
                          value_mode='existing_caches' if args.data_only else 'stored_values_and_formulas',
                          output_path=str(destination.resolve())), ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
