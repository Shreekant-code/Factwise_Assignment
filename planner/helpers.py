"""Input/output helpers shared by the API services."""
import json
from datetime import date, datetime


class ValidationError(ValueError):
    """Raised when an API request is malformed or violates its contract."""


def parse_json(value):
    if isinstance(value, dict):
        return value
    if not isinstance(value, str):
        raise ValidationError("Input must be a JSON object string")
    try:
        data = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValidationError("Input must contain valid JSON") from exc
    if not isinstance(data, dict):
        raise ValidationError("Input JSON must be an object")
    return data


def json_result(value):
    return json.dumps(value, ensure_ascii=False, default=_json_default)


def _json_default(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    raise TypeError(f"{type(value).__name__} is not JSON serializable")


def require_text(data, field, *, required=True, max_length=200):
    value = data.get(field)
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field}' must be a non-empty string")
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(f"'{field}' must be at most {max_length} characters")
    return value
