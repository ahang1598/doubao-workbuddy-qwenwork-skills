"""Resolve an explicitly supplied *ordinal* risk rule, without assigning axes.

Inputs must refer to one hazard, evaluation time and applicable rule. `levels`
is ordered from least to most severe (labels, not numbers standing for scores).
A floor is a lower bound, not a substitute for a missing matrix cell. A direct
rule is an exact binding grade for this same object; do not pass the overall
project grade as a floor on individual factors. No default matrix or ratings.
"""
from collections.abc import Mapping


def resolve(levels, matrix, likelihood=None, consequence=None, *, floor=None, direct=None):
    """Return {status, matrix_level, floor, level}; never fill missing cells.

    Example (fictional labels): resolve(['L','M','H'], {'often':{'harm':'M'}},
        'often', 'harm', floor='H') returns 'floor_applied' with M and H.
    `status`: direct / matrix / floor_applied / pending_matrix / rule_conflict.
    A missing axis or cell returns level=None even when a floor is known.
    Malformed vocabulary/matrix/configuration raises ValueError.
    """
    if not isinstance(levels, (list, tuple)) or not levels or not all(isinstance(v, str) and v.strip() for v in levels):
        raise ValueError('provide a nonempty ordered list of named levels')
    priority = {name: index for index, name in enumerate(levels)}
    if len(priority) != len(levels):
        raise ValueError('level names must be unique')
    def label(v):
        return isinstance(v, str) and bool(v.strip())
    for v in (floor, direct):
        if v is not None and (not label(v) or v not in priority):
            raise ValueError('unknown rule level')
    for axis in (likelihood, consequence):
        if axis is not None and not label(axis):
            raise ValueError('an axis must be a label or None')
    if not isinstance(matrix, Mapping):
        raise ValueError('matrix must map likelihood to consequence rows; use {} if not supplied')
    for key, row in matrix.items():
        if not label(key) or not isinstance(row, Mapping):
            raise ValueError('invalid likelihood row')
        if any(not label(k) or not label(v) or v not in priority for k, v in row.items()):
            raise ValueError('invalid consequence or matrix grade')
    def result(status, cell=None, level=None):
        return {'status': status, 'matrix_level': cell, 'floor': floor, 'level': level}
    if direct is not None:
        if floor is not None and priority[direct] < priority[floor]:
            return result('rule_conflict')
        return result('direct', level=direct)
    cell = matrix.get(likelihood, {}).get(consequence)
    if cell is None:
        return result('pending_matrix')
    if floor is not None and priority[floor] > priority[cell]:
        return result('floor_applied', cell, floor)
    return result('matrix', cell, cell)
