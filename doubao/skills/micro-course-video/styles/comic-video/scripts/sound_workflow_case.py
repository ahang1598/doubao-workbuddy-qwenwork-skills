from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Sequence
from urllib.parse import urlparse


JsonObject = Dict[str, Any]
REFERENCE_FIELDS = ("speaker", "audio_url", "audio_data")


@dataclass(frozen=True)
class SourceLine:
    source_index: int
    role: JsonObject
    line: JsonObject
    item_id: str


class ValidationError(ValueError):
    def __init__(self, errors: Sequence[str]):
        self.errors = list(errors)
        super().__init__("Validation errors:\n  - " + "\n  - ".join(self.errors))


def compact(data: JsonObject) -> JsonObject:
    return {
        key: value
        for key, value in data.items()
        if value not in (None, "", [], {})
    }


class PlanValidator:
    def validate(self, plan: JsonObject) -> None:
        errors: List[str] = []
        roles = plan.get("roles")

        errors.extend(validate_audio(plan.get("audio")))

        if not isinstance(roles, list) or len(roles) != 1:
            raise ValidationError(["history comic audio requires exactly one narrator role; character dialogue is no longer supported"])
        if not isinstance(roles[0], dict) or roles[0].get("role_id") != "narrator":
            raise ValidationError(["the only role_id must be narrator"])
        if has_reference(roles[0]):
            errors.append("narration requires an explicit catalog voice_id, not reference synthesis")
        if not isinstance(roles[0].get("voice_id"), str) or not roles[0]["voice_id"].strip():
            errors.append("narrator voice_id is required; default is zh_female_wenroutaozi_uranus_bigtts")

        for role_index, role in enumerate(roles, start=1):
            if not isinstance(role, dict):
                errors.append(f"role #{role_index} must be an object")
                continue
            self._validate_role(role, role_index, errors)

        errors.extend(validate_unique_item_ids(plan))

        if errors:
            raise ValidationError(errors)

    def _validate_role(self, role: JsonObject, role_index: int, errors: List[str]) -> None:
        role_name = role_label(role, role_index)
        lines = role.get("lines")

        role_id = role.get("role_id")
        if role_id not in (None, "") and not isinstance(role_id, str):
            errors.append(f"{role_name} role_id must be a string")

        if not isinstance(lines, list) or not lines:
            errors.append(f"{role_name} must contain a non-empty lines array")
            lines = []

        errors.extend(validate_references(role, role_name))

        try:
            validate_context_texts(role.get("context_texts"), role_name)
        except ValueError as error:
            errors.append(str(error))

        if role.get("text_prompt") is not None and not isinstance(role.get("text_prompt"), str):
            errors.append(f"{role_name} text_prompt must be a string")

        for field in ("voice_id", "voice"):
            value = role.get(field)
            if value not in (None, "") and not isinstance(value, str):
                errors.append(f"{role_name} {field} must be a string")

        for line_index, line in enumerate(lines, start=1):
            if not isinstance(line, dict):
                errors.append(f"{role_name} line #{line_index} must be an object")
                continue
            self._validate_line(role_name, line, line_index, errors)

    def _validate_line(
        self,
        role_name: str,
        line: JsonObject,
        line_index: int,
        errors: List[str],
    ) -> None:
        if not line.get("text"):
            errors.append(f"{role_name} line #{line_index} has no text")

        line_id = line.get("line_id") or f"#{line_index}"
        if line.get("line_id") not in (None, "") and not isinstance(line.get("line_id"), str):
            errors.append(f"line '{line_id}' in {role_name} line_id must be a string")
        try:
            validate_context_texts(line.get("context_texts"), f"line '{line_id}' in {role_name}")
        except ValueError as error:
            errors.append(str(error))

        if line.get("text_prompt") is not None and not isinstance(line.get("text_prompt"), str):
            errors.append(f"line '{line_id}' in {role_name} text_prompt must be a string")


def role_label(role: JsonObject, role_index: int) -> str:
    value = role.get("role_id") or role.get("name")
    return f"role '{value}'" if value else f"role #{role_index}"


def validate_references(role: JsonObject, role_name: str) -> List[str]:
    errors: List[str] = []
    raw_references = role.get("references")

    if raw_references is not None and not isinstance(raw_references, list):
        return [f"{role_name} references must be a list"]

    refs = list(raw_references) if isinstance(raw_references, list) else []
    if "reference" in role:
        refs.append(role["reference"])

    if len(refs) > 3:
        errors.append(f"{role_name} can have at most 3 references")

    for index, reference in enumerate(refs, start=1):
        if not isinstance(reference, dict):
            errors.append(f"{role_name} reference #{index} must be an object")
            continue
        populated = [field for field in REFERENCE_FIELDS if reference.get(field)]
        if len(populated) != 1:
            errors.append(
                f"{role_name} reference #{index} must set exactly one of "
                f"{', '.join(REFERENCE_FIELDS)}"
            )
            continue

        field = populated[0]
        value = reference[field]
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{role_name} reference #{index} {field} must be a non-empty string")
            continue

        if field == "audio_url":
            parsed = urlparse(value.strip())
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                errors.append(
                    f"{role_name} reference #{index} audio_url must be an HTTP(S) URL; "
                    "file:// references are unsupported, use audio_data for local audio"
                )

    return errors


def validate_audio(audio: Any) -> List[str]:
    if audio is None:
        return []
    if not isinstance(audio, dict):
        return ["audio must be an object"]

    errors: List[str] = []
    string_fields = ("format",)
    integer_fields = ("sample_rate",)
    number_fields = ("speech_rate", "pitch")

    for field in string_fields:
        value = audio.get(field)
        if value is not None and not isinstance(value, str):
            errors.append(f"audio.{field} must be a string")

    for field in integer_fields:
        value = audio.get(field)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int)):
            errors.append(f"audio.{field} must be an integer")

    for field in number_fields:
        value = audio.get(field)
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float))):
            errors.append(f"audio.{field} must be a number")

    subtitle = audio.get("enable_subtitle")
    if subtitle is not None and not isinstance(subtitle, bool):
        errors.append("audio.enable_subtitle must be a boolean")

    return errors


def validate_unique_item_ids(plan: JsonObject) -> List[str]:
    errors: List[str] = []
    seen = set()
    for source in flatten_lines(plan):
        item_id = str(source.item_id)
        if item_id in seen:
            errors.append(f"duplicate line item_id '{item_id}'")
        seen.add(item_id)
    return errors


def validate_context_texts(value: Any, label: str) -> None:
    if value is None or isinstance(value, str):
        return
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{label} context_texts must be a string or a list of strings")


def normalized_reference(reference: Any) -> JsonObject:
    if not isinstance(reference, dict):
        return {}
    return compact({field: reference.get(field) for field in REFERENCE_FIELDS})


def role_references(role: JsonObject) -> List[JsonObject]:
    raw_references: List[Any] = []
    if isinstance(role.get("references"), list):
        raw_references.extend(role["references"])
    if role.get("reference"):
        raw_references.append(role["reference"])
    return [item for item in (normalized_reference(ref) for ref in raw_references) if item]


def has_reference(role: JsonObject) -> bool:
    return bool(role_references(role))


def context_texts(role: JsonObject, line: JsonObject) -> Any:
    value = line.get("context_texts") if "context_texts" in line else role.get("context_texts")
    if isinstance(value, str):
        return [value]
    return value


def text_prompt(role: JsonObject, line: JsonObject) -> str:
    return line.get("text_prompt") or role.get("text_prompt") or line["text"]


def chunks(items: Sequence[SourceLine], size: int) -> Iterable[Sequence[SourceLine]]:
    for index in range(0, len(items), size):
        yield items[index:index + size]


def flatten_lines(plan: JsonObject) -> List[SourceLine]:
    out: List[SourceLine] = []
    source_index = 0
    for role in plan.get("roles", []):
        if not isinstance(role, dict):
            continue
        for line_index, line in enumerate(role.get("lines", []), start=1):
            if not isinstance(line, dict):
                continue
            role_key = role.get("role_id") or role.get("name") or "role"
            out.append(
                SourceLine(
                    source_index=source_index,
                    role=role,
                    line=line,
                    item_id=line.get("line_id") or f"{role_key}_{line_index}",
                )
            )
            source_index += 1
    return out
