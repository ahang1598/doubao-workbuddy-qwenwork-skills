#!/usr/bin/env python3
"""Check a market evidence dataset offline; does not verify source contents."""
import argparse
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
from pathlib import Path
from urllib.parse import urlparse

DIMENSIONS = ('technology', 'use', 'region', 'period')
SOURCE_KINDS = {'filing', 'procurement', 'regulator', 'official', 'study', 'market_report', 'internal', 'uploaded', 'news'}


def present(value):
    return isinstance(value, str) and bool(value.strip())


def decimal(value):
    if value is None or isinstance(value, bool):
        raise ValueError('not a number')
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError('not a number') from None
    if not result.is_finite():
        raise ValueError('not finite')
    return result


def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return {'ok': False, 'errors': ['root must be an object'], 'warnings': []}
    scope = data.get('scope')
    if not isinstance(scope, dict):
        return {'ok': False, 'errors': ['scope must be an object'], 'warnings': []}
    segments = scope.get('segments')
    if not isinstance(segments, list) or not segments or any(not present(x) for x in segments):
        errors.append('scope.segments must be a nonempty list of names')
        segments = []
    if len(set(segments)) != len(segments):
        errors.append('scope.segments contains duplicates')
    dimensions = DIMENSIONS + tuple(key for key in ('methodology', 'channel', 'measurement_basis', 'currency') if key in scope)
    for key in dimensions:
        if not present(scope.get(key)):
            errors.append('scope.' + key + ' is required; use all explicitly for comparison')

    def rows(key):
        value = data.get(key, [])
        if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
            errors.append(key + ' must be an array of objects')
            return []
        return value

    sources = {}
    for index, source in enumerate(rows('sources')):
        label = f'sources[{index}]'
        sid = source.get('id')
        if not present(sid):
            errors.append(label + ': id required')
            continue
        if sid in sources:
            errors.append(label + ': duplicate id ' + sid)
        sources[sid] = source
        if not present(source.get('title')):
            errors.append(label + ': title required')
        if source.get('kind') not in SOURCE_KINDS:
            errors.append(label + ': unsupported source kind')
        url, file = source.get('url'), source.get('file')
        if present(url):
            parsed = urlparse(url)
            if parsed.scheme not in ('https', 'http') or not parsed.hostname:
                errors.append(label + ': invalid source URL')
            if parsed.hostname in ('example.org', 'example.com', 'example.net') or (parsed.hostname or '').endswith('.invalid'):
                errors.append(label + ': placeholder source URL cannot support a report')
        elif not present(file):
            errors.append(label + ': actual URL or file reference required')
        if source.get('kind') == 'filing' and not present(url):
            errors.append(label + ': financial filing requires its report URL')
        if not present(source.get('retrieved_at')):
            warnings.append(label + ': retrieval date not recorded')

    def evidence(value, label):
        if not isinstance(value, list) or not value:
            errors.append(label + ': nonempty evidence array required')
            return set()
        kinds = set()
        for item in value:
            if not isinstance(item, dict):
                errors.append(label + ': invalid evidence entry')
                continue
            source = sources.get(item.get('source_id'))
            if source is None:
                errors.append(label + ': unknown source_id')
            else:
                kinds.add(source.get('kind'))
            if not present(item.get('locator')):
                errors.append(label + ': original locator required')
        return kinds

    facts, covered, graph = {}, set(), {}
    fact_rows = rows('facts')
    for index, fact in enumerate(fact_rows):
        label = f'facts[{index}]'
        fid = fact.get('id')
        if not present(fid):
            errors.append(label + ': id required')
            continue
        if fid in facts:
            errors.append(label + ': duplicate fact id ' + fid)
        facts[fid] = fact
        segment = fact.get('segment')
        if segment not in segments:
            errors.append(label + ': segment outside requested scope')
        else:
            covered.add(segment)
        if not present(fact.get('metric')) or not present(fact.get('unit')):
            errors.append(label + ': metric and unit required')
        value = fact.get('value')
        if value is None or isinstance(value, bool) or (isinstance(value, str) and not value.strip()):
            errors.append(label + ': value missing or invalid; unknown must not be fabricated as zero')
        if isinstance(value, (int, float, Decimal)) or (isinstance(value, str) and value.lower() in ('nan', 'infinity', '-infinity', 'inf', '-inf')):
            try:
                decimal(value)
            except ValueError:
                errors.append(label + ': nonfinite numeric fact')
        status = fact.get('status')
        if status not in ('verified', 'estimated'):
            errors.append(label + ': unverified/conflicted facts cannot enter the deliverable facts table')
        fact_scope = fact.get('scope')
        if not isinstance(fact_scope, dict):
            errors.append(label + ': scope required')
            fact_scope = {}
        for key in dimensions:
            if not present(fact_scope.get(key)) or fact_scope.get(key) == 'all':
                errors.append(label + ': concrete scope.' + key + ' required')
            elif scope.get(key) != 'all' and fact_scope.get(key) != scope.get(key):
                errors.append(label + ': scope mismatch in ' + key)
        calculation = fact.get('calculation')
        if calculation is not None:
            if not isinstance(calculation, dict) or not present(calculation.get('formula')):
                errors.append(label + ': calculation needs formula')
                calculation = {}
            inputs = calculation.get('input_fact_ids')
            if not isinstance(inputs, list) or not inputs or any(not present(x) for x in inputs):
                errors.append(label + ': calculation needs input_fact_ids')
                inputs = []
            graph[fid] = inputs
        if status == 'verified' and calculation is None:
            kinds = evidence(fact.get('evidence'), label)
            if fact.get('financial') is True and not kinds.intersection({'filing', 'internal'}):
                errors.append(label + ': financial fact requires a filing or confirmed internal financial source')
        elif status == 'estimated' and calculation is None:
            estimate = fact.get('estimate')
            if not isinstance(estimate, dict) or not present(estimate.get('formula')):
                errors.append(label + ': estimate needs an explicit formula')
                estimate = {}
            parameters = estimate.get('parameters')
            if not isinstance(parameters, list) or not parameters:
                errors.append(label + ': estimate needs parameters')
                parameters = []
            seen_params = set()
            for parameter in parameters:
                if not isinstance(parameter, dict):
                    errors.append(label + ': invalid estimate parameter')
                    continue
                name = parameter.get('name')
                if not present(name) or name in seen_params:
                    errors.append(label + ': missing/duplicate parameter name')
                seen_params.add(name if isinstance(name, str) else '')
                try:
                    decimal(parameter.get('value'))
                except ValueError:
                    errors.append(label + ': parameter must have a finite numeric value')
                if not present(parameter.get('unit')):
                    errors.append(label + ': parameter unit required')
                if parameter.get('basis') == 'source':
                    evidence(parameter.get('evidence'), label + ': parameter ' + str(name))
                elif parameter.get('basis') == 'assumption':
                    if not present(parameter.get('note')):
                        errors.append(label + ': assumption requires explicit note')
                else:
                    errors.append(label + ': parameter basis must be source or assumption')

    for fid, inputs in graph.items():
        for key in inputs:
            if key not in facts:
                errors.append(fid + ': unknown calculation input ' + key)
            elif facts[fid].get('status') == 'verified' and facts[key].get('status') != 'verified':
                errors.append(fid + ': derived verified fact cannot use estimated/unverified input')
    visited, visiting = set(), set()

    def visit(fid):
        if fid in visiting:
            errors.append(fid + ': circular calculation dependency')
            return
        if fid in visited:
            return
        visiting.add(fid)
        for child in graph.get(fid, []):
            if child in facts:
                visit(child)
        visiting.remove(fid)
        visited.add(fid)

    for fid in facts:
        visit(fid)

    for gap in rows('gaps'):
        if gap.get('segment') not in segments or not present(gap.get('reason')):
            errors.append('gap requires an in-scope segment and concrete reason')
        else:
            covered.add(gap['segment'])
    for segment in segments:
        if segment not in covered:
            errors.append('requested segment silently omitted: ' + segment)

    def check_display(point, label):
        if not isinstance(point, dict):
            errors.append(label + ': expected object')
            return
        fact = facts.get(point.get('fact_id'))
        if fact is None:
            errors.append(label + ': unknown fact_id')
            return
        if point.get('unit') != fact.get('unit'):
            errors.append(label + ': display unit differs from fact; create a converted fact explicitly')
        try:
            actual, expected = decimal(point.get('value')), decimal(fact.get('value'))
            if 'rounding_decimals' in point:
                places = point['rounding_decimals']
                if isinstance(places, bool) or not isinstance(places, int) or not 0 <= places <= 12:
                    errors.append(label + ': invalid rounding_decimals')
                    return
                expected = expected.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
            if actual != expected:
                errors.append(label + ': display value differs from fact')
        except (ValueError, InvalidOperation):
            errors.append(label + ': display/fact must be finite numeric values')

    for index, claim in enumerate(rows('claims')):
        check_display(claim, f'claims[{index}]')
    for index, chart in enumerate(rows('charts')):
        points = chart.get('points')
        if not isinstance(points, list) or not points:
            errors.append(f'charts[{index}]: nonempty points required')
            continue
        for pindex, point in enumerate(points):
            check_display(point, f'charts[{index}].points[{pindex}]')
    return {'ok': not errors, 'errors': errors, 'warnings': warnings,
            'counts': {'sources': len(sources), 'facts': len(facts), 'segments': len(segments)},
            'limits': 'Offline structure/consistency check only; no source-content, formula-semantics, completeness-by-metric, or professional validation.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    try:
        result = validate(json.loads(args.file.read_text()))
    except (OSError, ValueError, TypeError) as error:
        result = {'ok': False, 'errors': [str(error)], 'warnings': []}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
