"""Deterministic planning arithmetic; no network, raw-input logging or side effects."""
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext
from functools import wraps

# Bounded inputs make all finite sums/products fit before threshold comparison.
MAX_SIGNIFICANT_DIGITS = 18
MAX_ABS_EXPONENT = 18


def bounded_precision(function):
    @wraps(function)
    def calculate(*args, **kwargs):
        with localcontext() as context:
            context.prec = 60
            return function(*args, **kwargs)
    return calculate


def number(value, name="number", minimum=0, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{name}: expected a finite number")
    try:
        n = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{name}: expected a finite number") from None
    digits = n.as_tuple().digits
    exponent = n.as_tuple().exponent
    if (not n.is_finite() or len(digits) > MAX_SIGNIFICANT_DIGITS
            or abs(exponent) > MAX_ABS_EXPONENT
            or n < Decimal(str(minimum)) or n > Decimal("1e12")):
        raise ValueError(f"{name}: out of range or precision")
    if maximum is not None and n > Decimal(str(maximum)):
        raise ValueError(f"{name}: out of range")
    return n


def whole(value, name="integer", minimum=0):
    n = number(value, name, minimum)
    if n != n.to_integral_value():
        raise ValueError(f"{name}: expected an integer")
    return int(n)


def sequence(value, name, length=None):
    if not isinstance(value, list) or not value or len(value) > 2000:
        raise ValueError(f"{name}: expected a non-empty list of at most 2000 items")
    if length is not None and len(value) != length:
        raise ValueError(f"{name}: expected {length} items")
    return value


def iso(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("date: expected YYYY-MM-DD")
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValueError("date: invalid calendar date") from None
    if d.isoformat() != value:
        raise ValueError("date: expected YYYY-MM-DD")
    return d


@bounded_precision
def language(scores, mean_required, minimum_required):
    s = [number(x, "score", 0, 9) for x in sequence(scores, "scores", 4)]
    avg = number(mean_required, "mean_required", 0, 9)
    low = number(minimum_required, "minimum_required", 0, 9)
    total = sum(s)
    gaps = [max(Decimal(0), low - x) for x in s]
    return {"total": total, "mean": total / 4,
            "total_gap": max(Decimal(0), 4 * avg - total), "single_gaps": gaps,
            "meets_requirement": all(x >= low for x in s) and total >= 4 * avg}


@bounded_precision
def budget(annual_costs, first_year_limit, total_limit, reserve_rate):
    costs = [number(x, "annual_cost") for x in sequence(annual_costs, "annual_costs")]
    first = number(first_year_limit, "first_year_limit")
    cap = number(total_limit, "total_limit")
    rate = number(reserve_rate, "reserve_rate")
    base = sum(costs)
    total = base * (1 + rate)
    return {"base": base, "with_reserve": total, "first_year": costs[0],
            "first_year_pass": costs[0] <= first, "total_pass": total <= cap,
            "budget_pass": costs[0] <= first and total <= cap,
            "base_limit": cap / (1 + rate), "base_headroom": cap / (1 + rate) - base,
            "first_year_headroom": first - costs[0], "total_headroom": cap - total}


@bounded_precision
def weighted(scores, weights, eligible):
    if type(eligible) is not bool:
        raise ValueError("eligible: expected boolean")
    if not eligible:
        raise ValueError("ineligible option must be excluded before scoring")
    s = [number(x, "score", 1, 5) for x in sequence(scores, "scores")]
    w = [number(x, "weight", 0, 1) for x in sequence(weights, "weights", len(s))]
    if sum(w) != 1:
        raise ValueError("weights must sum exactly to 1")
    terms = [a * b for a, b in zip(s, w)]
    return {"terms": terms, "weighted_score": sum(terms)}


@bounded_precision
def weekly(weeks, limit, declared_grand_total=None):
    cap = number(limit, "limit")
    totals = []
    ids = set()
    for row in sequence(weeks, "weeks"):
        if not isinstance(row, dict) or not isinstance(row.get("items"), dict) or not row["items"]:
            raise ValueError("week: non-empty named items required")
        index = whole(row["week"], "week", 1)
        if index in ids:
            raise ValueError("duplicate week")
        ids.add(index)
        total = sum(number(x, "hours") for x in row["items"].values())
        if "declared_total" in row and number(row["declared_total"]) != total:
            raise ValueError(f"week {index}: declared total differs from items")
        totals.append({"week": index, "total": total, "within_limit": total <= cap})
    if ids != set(range(1, len(totals) + 1)):
        raise ValueError("weeks must cover 1..N without gaps")
    grand = sum(x["total"] for x in totals)
    if declared_grand_total is not None and number(declared_grand_total) != grand:
        raise ValueError("declared grand total differs from items")
    return {"weeks": sorted(totals, key=lambda x: x["week"]), "grand_total": grand,
            "within_limit": all(x["within_limit"] for x in totals)}


@bounded_precision
def buffers(exams, projects, buffer_days):
    days = whole(buffer_days, "buffer_days")
    rows = []
    exam_ids, project_ids = set(), set()
    for p in sequence(projects, "projects"):
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p["id"]:
            raise ValueError("project id required")
        if p["id"] in project_ids:
            raise ValueError("duplicate project")
        project_ids.add(p["id"])
        iso(p["deadline"])
    for e in sequence(exams, "exams"):
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not e["id"]:
            raise ValueError("exam id required")
        if e["id"] in exam_ids:
            raise ValueError("duplicate exam")
        exam_ids.add(e["id"])
        result = iso(e["result_date"])
        if result < iso(e["exam_date"]):
            raise ValueError("result date precedes exam")
        for p in projects:
            deadline = iso(p["deadline"])
            gap = (deadline - result).days
            rows.append({"exam": e["id"], "project": p["id"], "days_to_deadline": gap,
                         "latest_result_date": (deadline - timedelta(days=days)).isoformat(),
                         "usable": gap >= days})
    return {"matrix": rows}


@bounded_precision
def attempts(completed, planned, maximum, fee, spent, budget_limit):
    used = whole(completed, "completed")
    future = whole(planned, "planned")
    maximum = whole(maximum, "maximum")
    cost = number(spent, "spent") + future * number(fee, "fee")
    return {"total_attempts": used + future, "total_cost": cost,
            "allowed": used + future <= maximum and cost <= number(budget_limit)}


@bounded_precision
def eligibility(total, subjects, total_minimum, subject_minima):
    if not isinstance(subjects, dict) or not isinstance(subject_minima, dict):
        raise ValueError("subjects and subject_minima must be objects")
    score = number(total, "total")
    for name, val in subjects.items():
        number(val, name)
    missing = set(subject_minima) - set(subjects)
    if missing:
        raise ValueError("required subject score missing")
    gaps = {k: max(Decimal(0), number(v) - number(subjects[k])) for k, v in subject_minima.items()}
    gap = max(Decimal(0), number(total_minimum) - score)
    return {"total_gap": gap, "subject_gaps": gaps,
            "meets_requirement": gap == 0 and all(x == 0 for x in gaps.values())}


@bounded_precision
def proportions(admitted, examined):
    a, e = whole(admitted, "admitted"), whole(examined, "examined", 1)
    if a > e:
        raise ValueError("admitted cannot exceed examined for this same-cohort ratio")
    return {"ratio": Decimal(a) / e, "percent": Decimal(a) / e * 100,
            "interpretation": "historical cohort proportion, not individual probability"}


@bounded_precision
def segments(start, end, ranges):
    """Inclusive planning ranges; end is last preparation day, not exam day."""
    first, last = iso(start), iso(end)
    if last < first:
        raise ValueError("end precedes start")
    cursor, lengths = first, []
    for part in sequence(ranges, "ranges"):
        sequence(part, "range", 2)
        a, b = iso(part[0]), iso(part[1])
        if a != cursor or b < a or b > last:
            raise ValueError("ranges must be ordered, contiguous, nonoverlapping and inside bounds")
        lengths.append((b - a).days + 1)
        cursor = b + timedelta(days=1)
    if cursor != last + timedelta(days=1):
        raise ValueError("ranges do not cover the entire period")
    return {"segment_days": lengths, "total_days": sum(lengths), "endpoint_rule": "both inclusive"}


@bounded_precision
def presentation(pages, limit_seconds, transition_seconds=0, required_labels=None, maximum_pages=None):
    labels, seconds, ids = set(), [], set()
    for p in sequence(pages, "pages"):
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p["id"]:
            raise ValueError("page id required")
        if p["id"] in ids:
            raise ValueError("duplicate page id")
        ids.add(p["id"])
        labels.update(sequence(p["labels"], "labels"))
        seconds.append(number(p["seconds"], "seconds"))
    if required_labels is None:
        required_labels = []
    if not isinstance(required_labels, list) or any(not isinstance(x, str) for x in required_labels):
        raise ValueError("required_labels: expected string list")
    total = sum(seconds) + number(transition_seconds)
    missing = sorted(set(required_labels) - labels)
    page_limit = len(pages) if maximum_pages is None else whole(maximum_pages, "maximum_pages", 1)
    return {"page_count": len(pages), "speech_seconds": sum(seconds), "total_seconds": total,
            "missing_labels": missing,
            "within_contract": total <= number(limit_seconds) and not missing and len(pages) <= page_limit}


@bounded_precision
def rank_consistency(rows):
    groups = {}
    for r in sequence(rows, "rows"):
        fields = ["year", "region", "track", "batch", "rank_kind", "bonus_basis"]
        if not isinstance(r, dict) or any(not r.get(k) for k in fields):
            raise ValueError("rank row requires year, region, track, batch, rank_kind and bonus_basis")
        if r["rank_kind"] != "cumulative":
            raise ValueError("monotonic check supports only cumulative same-score ranks")
        key = tuple(str(r[k]) for k in fields)
        groups.setdefault(key, []).append((number(r["score"]), whole(r["rank"], "rank", 1)))
    conflicts = 0
    for pairs in groups.values():
        for i, (s1, r1) in enumerate(pairs):
            for s2, r2 in pairs[i + 1:]:
                if (s1 > s2 and r1 > r2) or (s1 < s2 and r1 < r2) or (s1 == s2 and r1 != r2):
                    conflicts += 1
    return {"consistent": conflicts == 0, "conflict_pairs": conflicts, "scope_groups": len(groups)}


OPERATIONS = {f.__name__: f for f in [language, budget, weighted, weekly, buffers, attempts,
                                    eligibility, proportions, segments, presentation, rank_consistency]}


def run(payload):
    if not isinstance(payload, dict):
        raise ValueError("input must be an object")
    args = dict(payload)
    operation = args.pop("operation", None)
    if not isinstance(operation, str) or operation not in OPERATIONS:
        raise ValueError("unknown operation")
    try:
        return OPERATIONS[operation](**args)
    except (KeyError, TypeError, OverflowError) as error:
        raise ValueError("missing, unknown or malformed parameter") from error


def encode(value):
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError("unsupported output value")


def main():
    try:
        raw = sys.stdin.read(1000001)
        if len(raw) > 1000000:
            raise ValueError("input exceeds 1 MB limit")
        def reject_constant(_):
            raise ValueError("nonfinite JSON value")
        def unique_object(pairs):
            obj = {}
            for key, value in pairs:
                if key in obj:
                    raise ValueError("duplicate JSON key")
                obj[key] = value
            return obj
        data = json.loads(raw, parse_float=Decimal, parse_constant=reject_constant,
                          object_pairs_hook=unique_object)
        result = run(data)
        print(json.dumps({"ok": True, "result": result}, default=encode, ensure_ascii=False, allow_nan=False))
        return 0
    except (ValueError, RecursionError):
        # Do not echo source inputs, paths or personal information in errors.
        print(json.dumps({"ok": False, "error": "invalid input or inconsistent declared result"}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
