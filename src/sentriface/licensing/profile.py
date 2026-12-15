"""Structured Rank/Country policy for the local product API."""

from collections.abc import Mapping

from sentriface.errors import InputValidationError

FIELDS = frozenset({"rank", "country"})
HISTORY_FIELDS = frozenset(f"{prefix}_{field}" for prefix in ("previous", "new") for field in FIELDS)


def require_defence_fields(values: Mapping) -> None:
    if any(not isinstance(values.get(field), str) or not values[field].strip() for field in FIELDS):
        raise InputValidationError("Enter Rank and Country for the new person.", "rank_country_required")


def reject_civilian_input(value) -> None:
    """Validate presence, including explicitly supplied blank or null values."""
    if isinstance(value, dict):
        if FIELDS.intersection(value) or value.get("field_name") in ("rank", "country"):
            raise InputValidationError("Rank and Country are unavailable in this profile.", "rank_country_unavailable")
        for item in value.values():
            reject_civilian_input(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            reject_civilian_input(item)


def preserve_fields(target: dict, retained: dict) -> dict:
    return {**target, **{key: retained[key] for key in FIELDS if key in retained}}


def _restricted_field_row(value) -> bool:
    return isinstance(value, dict) and (
        value.get("field_name") in ("rank", "country")
        or (value.get("item_type") == "PROFILE_FIELD" and value.get("item_id") in ("rank", "country"))
    )


def civilian_projection(value, parent: str = ""):
    """Copy an API result without structured values, derived facets or sort keys."""
    if isinstance(value, dict):
        projected = {}
        for key, item in value.items():
            if key in HISTORY_FIELDS or _restricted_field_row(item):
                continue
            if key in FIELDS:
                if parent in ("effective_filters", "requested_filters", "filters"):
                    # Empty axes preserve the existing normalized graph DTO shape.
                    if isinstance(item, (list, tuple)):
                        projected[key] = []
                elif key == "rank" and parent in ("match", "matches", "suggestions") and type(item) is int:
                    projected[key] = item
                continue
            projected[key] = civilian_projection(item, key)
        return projected
    if isinstance(value, (list, tuple)):
        return [civilian_projection(item, parent) for item in value if not _restricted_field_row(item)]
    return value
