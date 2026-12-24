"""Deterministic arithmetic/structure checks; no clinical design certification."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from decimal import Decimal, ROUND_CEILING
from pathlib import Path


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{name}: must be numeric')
    if not math.isfinite(value):
        raise ValueError(f'{name}: must be finite')
    return value


def integer(value, name):
    number(value, name)
    if value <= 0 or int(value) != value:
        raise ValueError(f'{name}: must be a positive integer')
    return int(value)


def check(spec):
    allowed = {'sample_size', 'anova', 'window', 'noninferiority', 'pk_sampling'}
    if not isinstance(spec, dict) or not spec or set(spec) - allowed:
        raise ValueError('Provide one or more supported sections; unknown sections rejected')
    result = []

    def add(section, ok, observed, expected, note):
        result.append(dict(section=section, status='PASS' if ok else 'FAIL',
                           observed=observed, expected=expected, note=note))

    if 'sample_size' in spec:
        v = spec['sample_size']
        n = integer(v['analyzable_per_arm'], 'analyzable_per_arm')
        arms = integer(v['arms'], 'arms')
        loss = number(v['dropout_fraction'], 'dropout_fraction')
        if not 0 <= loss < 1:
            raise ValueError('dropout_fraction must be in [0,1)')
        planned = integer(v['planned_total'], 'planned_total')
        per = int((Decimal(n)/(Decimal(1)-Decimal(str(loss)))).to_integral_value(rounding=ROUND_CEILING))
        add('sample_size', planned >= per*arms and planned % arms == 0,
            planned, dict(minimum_per_arm=per, minimum_total=per*arms),
            'Equal allocation, common dropout only. Does not verify the starting n or power; no block constraints.')

    if 'anova' in spec:
        v = spec['anova']
        means = [number(x, 'mean') for x in v['means']]
        sd = number(v['common_sd'], 'common_sd')
        reported = number(v['reported_f'], 'reported_f')
        if len(means) < 2 or sd <= 0 or reported < 0:
            raise ValueError('Need at least two means, positive SD and nonnegative f')
        average = sum(means)/len(means)
        expected = math.sqrt(sum((x-average)**2 for x in means)/len(means))/sd
        add('anova', math.isclose(expected, reported, abs_tol=0.0005, rel_tol=0),
            reported, expected, 'Equal group weights/common SD; arithmetic only, not sample size or power.')

    if 'window' in spec:
        v = spec['window']
        days = [number(x, 'interval_days') for x in v['interval_days']]
        threshold = number(v['minimum_days'], 'minimum_days')
        claimed = v['claimed_indices']
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 or x >= len(days) for x in claimed):
            raise ValueError('claimed_indices must contain valid zero-based integer indices')
        expected = [i for i, x in enumerate(days) if x >= threshold]
        add('window', sorted(claimed) == expected, claimed, expected,
            'Only tests the explicitly specified interval >= minimum rule; does not validate the scientific window.')

    if 'pk_sampling' in spec:
        v = spec['pk_sampling']
        half = number(v['half_life_days'], 'half_life_days')
        multiples = number(v['claimed_minimum_multiples'], 'claimed_minimum_multiples')
        duration = number(v['sampling_days'], 'sampling_days')
        if half <= 0 or multiples <= 0 or duration < 0:
            raise ValueError('Positive half-life/multiple and nonnegative duration required')
        add('pk_sampling', duration >= half*multiples, duration, half*multiples,
            'Checks a claimed duration relationship only; does not recommend sampling duration.')

    if 'noninferiority' in spec:
        v = spec['noninferiority']
        ci = v['ci']
        claim = v['claim_established']
        if not isinstance(claim, bool):
            raise ValueError('claim_established must be boolean')
        margin = number(v['margin'], 'margin')
        direction = v['direction']
        if direction not in ('lower_above', 'upper_below'):
            raise ValueError('direction must be lower_above or upper_below')
        if ci is None:
            add('noninferiority', not claim, claim, 'No established claim without CI',
                'CI absent; cannot determine noninferiority.')
        else:
            if not isinstance(ci, list) or len(ci) != 2:
                raise ValueError('ci must be null or [lower,upper]')
            lo, hi = (number(x, 'ci bound') for x in ci)
            if lo > hi:
                raise ValueError('CI bounds are reversed')
            meets = lo > margin if direction == 'lower_above' else hi < margin
            add('noninferiority', not claim or meets, claim, dict(numeric_bound_met=meets),
                'Strict inequality; CI method/level, margin provenance and analysis set require separate review. PASS is not certification.')
    return dict(checks=result, failed=sum(x['status']=='FAIL' for x in result),
                scope='Only supplied checks were evaluated. Missing sections were not checked.')


def profile(path, encoding):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            digest.update(block)
    with path.open(encoding=encoding, newline='') as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if not header:
            raise ValueError('CSV header is missing')
        blank = [0]*len(header)
        count = 0
        malformed = 0
        for row in reader:
            count += 1
            if len(row) != len(header):
                malformed += 1
                continue
            blank = [b+int(not x.strip()) for b, x in zip(blank, row)]
    return dict(file=path.name, sha256=digest.hexdigest(), rows=count,
                columns=len(header), headers=header,
                duplicate_headers=[x for x, n in Counter(header).items() if n > 1],
                malformed_rows=malformed,
                blank_counts_by_column_index=blank,
                note='No patient values emitted. Blank counts exclude malformed rows; no cleaning performed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    cp = sub.add_parser('check'); cp.add_argument('input')
    pp = sub.add_parser('profile'); pp.add_argument('input'); pp.add_argument('--encoding', default='utf-8-sig')
    args = parser.parse_args()
    try:
        if args.command == 'check':
            report = check(json.loads(Path(args.input).read_text(encoding='utf-8')))
            code = 1 if report['failed'] else 0
        else:
            report = profile(args.input, args.encoding)
            code = 1 if report['malformed_rows'] or report['duplicate_headers'] else 0
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return code
    except (ValueError, KeyError, TypeError, OSError, csv.Error) as error:
        print(json.dumps(dict(error=str(error), status='INVALID_INPUT'), ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
