"""Small JSON-schema subset validator (type, enum, min/max, required, properties, items).
The same rules are implemented in web/js/validation.js."""
import math

from python_core.config import SCHEMAS, SETTINGS_DEFAULTS, THRESHOLDS

from python_core.sessions.analytics import parse_iso


def _is_type(value, kind) -> bool:
    if kind == "null":
        return value is None
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    if kind == "string":
        return isinstance(value, str)
    if kind == "object":
        return isinstance(value, dict)
    if kind == "array":
        return isinstance(value, list)
    return True


def validate(value, schema, path="$") -> list:
    """Return a list of error strings (empty list = valid)."""
    kinds = schema.get("type")
    if kinds is not None:
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if not any(_is_type(value, k) for k in kinds):
            return [f"{path}: expected {'/'.join(kinds)}"]
    errors = []
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: must be one of {schema['enum']}")
    if _is_type(value, "number"):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: too short")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: too long")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}.{key}: required")
        for key, sub in schema.get("properties", {}).items():
            if key in value:
                errors += validate(value[key], sub, f"{path}.{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errors += validate(item, schema["items"], f"{path}[{i}]")
    return errors


def validate_session(record) -> list:
    errors = validate(record, SCHEMAS["session"])
    if not errors:
        try:
            parse_iso(record["started_at"])
            if record["ended_at"]:
                parse_iso(record["ended_at"])
        except ValueError:
            errors.append("$: started_at / ended_at is not a valid ISO date")
    return errors


def validate_event(record) -> list:
    return validate(record, SCHEMAS["event"])


def sanitize_settings(raw, partial: bool = False) -> dict:
    """Keep only known, valid settings. Invalid or missing values fall back to the defaults
    (partial=True keeps only the valid keys that were present, used when importing)."""
    raw = raw if isinstance(raw, dict) else {}
    props = SCHEMAS["settings"]["properties"]
    out = {}
    for key, default in SETTINGS_DEFAULTS.items():
        if key in raw and not validate(raw[key], props[key]):
            out[key] = raw[key]
        elif not partial:
            out[key] = default
    if out.get("distance_min_cm", 0) >= out.get("distance_max_cm", 1e9):
        out["distance_min_cm"] = SETTINGS_DEFAULTS["distance_min_cm"]
        out["distance_max_cm"] = SETTINGS_DEFAULTS["distance_max_cm"]
    return out


def strip_device_specific(settings: dict) -> dict:
    return {k: v for k, v in settings.items() if k not in THRESHOLDS["device_specific_settings"]}
