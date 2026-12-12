"Safely parses required numeric query parameters and reports invalid input as API validation errors."

"""Shared query parameter parsing helpers."""

from rest_framework.exceptions import ValidationError


def parse_int_param(request, name: str) -> int:
    raw = request.query_params.get(name)
    if raw is None or not str(raw).strip():
        raise ValidationError({name: f"{name} query parameter is required"})
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError({name: f"{name} must be an integer"}) from exc


def parse_float_param(request, name: str) -> float:
    raw = request.query_params.get(name)
    if raw is None or not str(raw).strip():
        raise ValidationError({name: f"{name} query parameter is required"})
    try:
        return float(raw)
    except ValueError as exc:
        raise ValidationError({name: f"{name} must be a number"}) from exc
