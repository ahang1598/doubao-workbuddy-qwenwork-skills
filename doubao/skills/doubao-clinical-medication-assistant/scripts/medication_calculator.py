#!/usr/bin/env python3
"""Offline, source-driven medication arithmetic; never selects a regimen.

Read one JSON object from stdin and write one JSON object to stdout. Decimal
inputs become exact fractions for arithmetic and limit comparisons. A displayed
decimal is not a clinically rounded dose. See references/calculations.md.
"""

from __future__ import annotations

import json
import re
import sys
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from typing import Any


SCHEMA_VERSION = "1.0"
DISPLAY_PRECISION = 40
MAX_INPUT_BYTES = 65536
PLAIN_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")


class InputError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.code, self.message, self.field = code, message, field


def fields(data: Any, required: set[str], optional: set[str] | None = None) -> None:
    if not isinstance(data, dict):
        raise InputError("INVALID_OBJECT", "Expected a JSON object.")
    missing = required - data.keys()
    unknown = data.keys() - required - (optional or set())
    if missing:
        name = sorted(missing)[0]
        raise InputError("MISSING_FIELD", "A required value is missing; do not infer it.", name)
    if unknown:
        name = sorted(unknown)[0]
        raise InputError("UNKNOWN_FIELD", "Unknown field; check spelling, operation and units.", name)


def number(data: dict, key: str, *, zero_allowed: bool = False) -> Fraction:
    value = data[key]
    if isinstance(value, bool) or value is None:
        raise InputError("INVALID_NUMBER", "Boolean/null cannot be used as a number.", key)
    if isinstance(value, str):
        if len(value) > 100 or PLAIN_DECIMAL.fullmatch(value) is None:
            raise InputError("INVALID_NUMBER", "Use a plain decimal with no unit suffix or comma.", key)
    elif not isinstance(value, (int, float, Decimal)):
        raise InputError("INVALID_NUMBER", "Expected a decimal number.", key)
    try:
        decimal = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise InputError("INVALID_NUMBER", "Cannot parse decimal number.", key) from None
    if not decimal.is_finite():
        raise InputError("NONFINITE_NUMBER", "NaN and Infinity are not valid clinical inputs.", key)
    if decimal < 0 or (decimal == 0 and not zero_allowed):
        raise InputError("OUT_OF_RANGE", "Value must be positive." if not zero_allowed else "Value cannot be negative.", key)
    if len(decimal.as_tuple().digits) > 50 or decimal.adjusted() > 30 or decimal.as_tuple().exponent < -30:
        raise InputError("NUMERIC_RANGE", "Input exceeds this calculator's decimal representation limits.", key)
    return Fraction(decimal)


def text_field(data: dict, key: str) -> str:
    value = data[key]
    if not isinstance(value, str) or not value.strip() or len(value) > 4096:
        raise InputError("INVALID_TEXT", "Supply a nonempty text value of at most 4096 characters.", key)
    return value.strip()


def choice(data: dict, key: str, allowed: set[str]) -> str:
    value = text_field(data, key)
    if value not in allowed:
        raise InputError("INVALID_CHOICE", "Use one of: " + ", ".join(sorted(allowed)), key)
    return value


def require_flag(data: dict, key: str, expected: bool) -> None:
    if type(data[key]) is not bool:
        raise InputError("INVALID_FLAG", "A confirmed true/false value is required; unknown is not false.", key)
    if data[key] is not expected:
        raise InputError("INAPPLICABLE_INPUT", "This operation is not applicable to the stated input; do not extrapolate.", key)


def decimal_string(value: Decimal) -> str:
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def quantity(value: Fraction, unit: str) -> dict:
    with localcontext() as context:
        context.prec = DISPLAY_PRECISION
        displayed = Decimal(value.numerator) / Decimal(value.denominator)
    return {
        "value": decimal_string(displayed),
        "unit": unit,
        "exact_fraction": str(value),
        "display_exact": Fraction(displayed) == value,
    }


def concentration(data: dict) -> tuple[Fraction, str]:
    component = text_field(data, "dose_component")
    if component != text_field(data, "concentration_component"):
        raise InputError("COMPONENT_MISMATCH", "Dose and concentration must refer to exactly the same active component/mass basis.", "concentration_component")
    text_field(data, "concentration_source")
    require_flag(data, "concentration_is_final", True)
    return number(data, "concentration_mg") / number(data, "concentration_volume_ml"), component


def weight_dose(data: dict) -> dict:
    fields(data, {"weight_kg", "dose", "dose_unit", "doses_per_day", "basis_component", "regimen_source"},
           {"max_single_mg", "max_daily_mg", "maxima_source"})
    weight, dose = number(data, "weight_kg"), number(data, "dose")
    frequency = number(data, "doses_per_day")
    if frequency.denominator != 1:
        raise InputError("UNSUPPORTED_FREQUENCY", "Only explicit positive integer equal doses per day are supported; preserve PRN/long intervals separately.", "doses_per_day")
    unit = choice(data, "dose_unit", {"mg/kg/day", "mg/kg/dose"})
    component = text_field(data, "basis_component")
    text_field(data, "regimen_source")
    if unit == "mg/kg/day":
        daily = dose * weight
        single = daily / frequency
    else:
        single = dose * weight
        daily = single * frequency
    has_maximum = "max_single_mg" in data or "max_daily_mg" in data
    if has_maximum and "maxima_source" not in data:
        raise InputError("MISSING_FIELD", "Given maxima require an explicit source for this component, route, age and indication.", "maxima_source")
    if "maxima_source" in data:
        text_field(data, "maxima_source")
        if not has_maximum:
            raise InputError("ORPHAN_FIELD", "maxima_source requires at least one explicit maximum.", "maxima_source")
    checks, warnings = {}, []
    for key, actual in (("max_single_mg", single), ("max_daily_mg", daily)):
        if key not in data:
            checks[key] = {"status": "not_checked", "reason": "No maximum was supplied; this is not evidence of no maximum."}
        else:
            limit = number(data, key)
            exceeded = actual > limit
            checks[key] = {"status": "exceeded" if exceeded else "within_supplied_limit", "limit_mg": quantity(limit, "mg"), "basis_component": component}
            if exceeded:
                warnings.append(f"{key} exceeded: raw arithmetic is retained; clinician/pharmacist must resolve the regimen. No automatic cap applied.")
    warnings.append("Does not validate weight choice, indication, age range, route, frequency, duration, all combination ingredients or the supplied maxima. No dosage-form rounding applied.")
    return {"results": {"mg_per_dose": quantity(single, "mg/dose"), "mg_per_day": quantity(daily, "mg/day")},
            "checks": checks, "warnings": warnings,
            "formula": "mg/kg/day: dose*weight/doses_per_day; mg/kg/dose: dose*weight; daily total=single*doses_per_day"}


CONCENTRATION_FIELDS = {"dose_component", "concentration_component", "concentration_mg", "concentration_volume_ml", "concentration_source", "concentration_is_final"}


def dose_volume(data: dict) -> dict:
    fields(data, {"dose_mg"} | CONCENTRATION_FIELDS)
    mg_ml, _ = concentration(data)
    volume = number(data, "dose_mg") / mg_ml
    return {"results": {"concentration": quantity(mg_ml, "mg/mL"), "volume": quantity(volume, "mL")},
            "formula": "dose_mg/(concentration_mg/concentration_volume_ml)",
            "warnings": ["Final prepared concentration and matching component must be independently verified. No device increment, tablet splitting, dispensing or administration instruction is selected."]}


def cockcroft_gault(data: dict) -> dict:
    fields(data, {"age_years", "weight_kg", "weight_basis", "weight_basis_reason", "sex_coefficient", "sex_coefficient_basis",
                  "scr", "scr_unit", "scr_measured_at", "renal_function_stable", "aki", "dialysis"})
    age = number(data, "age_years")
    if age < 18 or age >= 140:
        raise InputError("AGE_OUT_OF_SCOPE", "Adult CG only: age must be at least 18 and less than the formula's 140-year zero point; no pediatric use.", "age_years")
    require_flag(data, "renal_function_stable", True)
    require_flag(data, "aki", False)
    require_flag(data, "dialysis", False)
    weight = number(data, "weight_kg")
    choice(data, "weight_basis", {"actual", "ideal", "adjusted", "other"})
    text_field(data, "weight_basis_reason")
    text_field(data, "sex_coefficient_basis")
    text_field(data, "scr_measured_at")
    coefficient = number(data, "sex_coefficient")
    if coefficient not in {Fraction(1), Fraction(85, 100)}:
        raise InputError("INVALID_COEFFICIENT", "The traditional CG coefficient must explicitly be 1 or 0.85; do not infer the appropriate coefficient.", "sex_coefficient")
    unit = choice(data, "scr_unit", {"mg/dL", "umol/L", "µmol/L", "μmol/L"})
    scr = number(data, "scr")
    scr_mg_dl = scr if unit == "mg/dL" else scr / Fraction("88.4")
    crcl = (140 - age) * weight * coefficient / (72 * scr_mg_dl)
    return {"results": {"scr_mg_dl": quantity(scr_mg_dl, "mg/dL"), "estimated_crcl": quantity(crcl, "mL/min")},
            "formula": "(140-age_years)*chosen_weight_kg*sex_coefficient/(72*SCr_mg_dL); SCr_mg_dL=SCr_umol_L/88.4",
            "warnings": ["Estimated creatinine clearance (CG), not eGFR or measured GFR. No artificial creatinine floor, body-weight selection or renal-dose table is applied.",
                         "Stable renal function flags are supplied by the caller, not clinically verified. Extreme body size/muscle mass, pregnancy, uncertain coefficient, borderline cutoffs or changed clinical state require appropriate clinical review."]}


def bsa_mosteller(data: dict) -> dict:
    fields(data, {"height_cm", "weight_kg"})
    squared = number(data, "height_cm") * number(data, "weight_kg") / 3600
    with localcontext() as context:
        context.prec = DISPLAY_PRECISION
        value = (Decimal(squared.numerator) / Decimal(squared.denominator)).sqrt()
    return {"results": {"bsa": {"value": decimal_string(value), "unit": "m2", "display_exact": False,
                                "precision": "Mosteller square root, 40 significant-digit decimal approximation"}},
            "formula": "sqrt(height_cm*weight_kg/3600)",
            "warnings": ["BSA is an estimate. No oncology dose, BSA cap, ideal weight or dosing-weight choice is selected."]}


def egfr_deindex(data: dict) -> dict:
    fields(data, {"egfr", "egfr_unit", "egfr_equation", "bsa_m2", "bsa_source"})
    choice(data, "egfr_unit", {"mL/min/1.73m2"})
    text_field(data, "egfr_equation")
    text_field(data, "bsa_source")
    egfr, bsa = number(data, "egfr", zero_allowed=True), number(data, "bsa_m2")
    result = egfr * bsa / Fraction("1.73")
    return {"results": {"absolute_egfr": quantity(result, "mL/min")},
            "formula": "indexed_eGFR_mL_min_1_73m2*BSA_m2/1.73",
            "warnings": ["This removes BSA indexing only: the result remains eGFR from the supplied equation and is not Cockcroft-Gault CrCl or measured GFR.",
                         "Use only when the particular drug's dosing reference calls for an absolute filtration estimate; do not replace a threshold explicitly stated in mL/min/1.73m2 or deindex an already absolute value."]}


def infusion_rate(data: dict) -> dict:
    fields(data, {"dose_rate", "dose_rate_unit", "regimen_source"} | CONCENTRATION_FIELDS, {"weight_kg"})
    unit = choice(data, "dose_rate_unit", {"mcg/kg/min", "mg/kg/h", "mg/h"})
    text_field(data, "regimen_source")
    rate = number(data, "dose_rate")
    mg_ml, _ = concentration(data)
    if unit in {"mcg/kg/min", "mg/kg/h"}:
        if "weight_kg" not in data:
            raise InputError("MISSING_FIELD", "Weight is required for the selected rate unit.", "weight_kg")
        weight = number(data, "weight_kg")
        mg_h = rate * weight * (Fraction(60, 1000) if unit == "mcg/kg/min" else 1)
    else:
        if "weight_kg" in data:
            raise InputError("ORPHAN_FIELD", "mg/h is not weight based; remove weight_kg to avoid ambiguity.", "weight_kg")
        mg_h = rate
    return {"results": {"mass_rate": quantity(mg_h, "mg/h"), "pump_rate": quantity(mg_h / mg_ml, "mL/h")},
            "formula": "mcg/kg/min -> rate*weight*60/1000 mg/h; mg/kg/h -> rate*weight mg/h; mL/h=mg/h/(mg/mL)",
            "warnings": ["Arithmetic only: no drug, concentration, dose rate, line compatibility, maximum infusion rate, pump increment or titration plan is selected or validated."]}


OPERATIONS = {"weight_dose": weight_dose, "dose_volume": dose_volume, "cockcroft_gault": cockcroft_gault,
              "bsa_mosteller": bsa_mosteller, "egfr_deindex": egfr_deindex, "infusion_rate": infusion_rate}


def json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    return value


def calculate(request: Any) -> dict:
    """Return a success envelope or raise InputError. No external side effects."""
    fields(request, {"operation", "inputs"})
    operation = choice(request, "operation", set(OPERATIONS))
    if not isinstance(request["inputs"], dict):
        raise InputError("INVALID_OBJECT", "inputs must be a JSON object.", "inputs")
    result = OPERATIONS[operation](request["inputs"])
    return {"schema_version": SCHEMA_VERSION, "calculation_status": "success", "operation": operation,
            "validated_inputs": json_safe(request["inputs"]), **result,
            "clinical_applicability": {"status": "not_assessed", "message": "Calculation success is not prescription approval or evidence that this regimen is clinically appropriate. The source and patient-specific applicability still require clinician/pharmacist review."},
            "number_format": "Rational results include exact_fraction; decimal display uses at most 40 significant digits. No clinical rounding or automatic maximum-dose cap is applied."}


def no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("DUPLICATE_KEY", "Duplicate JSON key is ambiguous and cannot be overwritten.", key)
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise InputError("NONFINITE_NUMBER", "NaN and Infinity are not accepted JSON input values.")


def parse_decimal_token(value: str) -> Decimal:
    try:
        return Decimal(value)
    except InvalidOperation:
        raise InputError("NUMERIC_RANGE", "JSON number exceeds decimal parser limits.") from None


def main() -> int:
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES:
            raise InputError("INPUT_TOO_LARGE", "JSON input exceeds 65536 bytes.")
        request = json.loads(raw.decode("utf-8"), parse_float=parse_decimal_token, parse_int=parse_decimal_token,
                             parse_constant=reject_constant, object_pairs_hook=no_duplicate_keys)
        response = calculate(request)
        exit_code = 0
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        response = {"schema_version": SCHEMA_VERSION, "calculation_status": "error",
                    "error": {"code": "INVALID_JSON", "message": "Provide one valid UTF-8 JSON object."},
                    "clinical_applicability": {"status": "not_assessed"}}
        exit_code = 2
    except InputError as error:
        response = {"schema_version": SCHEMA_VERSION, "calculation_status": "error",
                    "error": {"code": error.code, "message": error.message, "field": error.field},
                    "clinical_applicability": {"status": "not_assessed"}}
        exit_code = 2
    print(json.dumps(response, ensure_ascii=True, allow_nan=False, separators=(",", ":")))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
