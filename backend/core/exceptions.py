"Converts known API/domain failures into consistent client-facing error responses."

"""Global domain exceptions and DRF exception handler matching Spring Boot."""

from typing import Any
from rest_framework.exceptions import ParseError, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.responses import build_response_payload


class ApiDomainError(Exception):
    """Domain error mapped directly to ResponseStructure JSON."""

    def __init__(self, status_code: int, message: str, data: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.data = data


def _flatten_validation_errors(detail: Any, prefix: str = "") -> dict[str, str]:
    """Flatten DRF nested ValidationError dict into Spring-style field->message map."""
    errors: dict[str, str] = {}
    if isinstance(detail, dict):
        for field, value in detail.items():
            key = f"{prefix}.{field}" if prefix else str(field)
            if isinstance(value, dict):
                errors.update(_flatten_validation_errors(value, key))
            elif isinstance(value, list):
                if value and isinstance(value[0], dict):
                    errors.update(_flatten_validation_errors(value[0], key))
                elif value:
                    errors[key] = str(value[0])
            else:
                errors[key] = str(value)
    elif isinstance(detail, list) and detail:
        errors[prefix or "detail"] = str(detail[0])
    else:
        errors[prefix or "detail"] = str(detail)
    return errors


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Translate ValidationError and ApiDomainError to Spring-compatible envelopes."""
    request = context.get("request")
    path = getattr(request, "path", "") or ""
    camel_case = path.startswith("/rider/")

    if isinstance(exc, ApiDomainError):
        return Response(
            build_response_payload(
                exc.status_code,
                exc.message,
                exc.data,
                camel_case=camel_case,
            ),
            status=200,
        )

    if isinstance(exc, ValidationError):
        error_map = _flatten_validation_errors(exc.detail)
        return Response(
            build_response_payload(
                406,
                "INVALID DATA",
                error_map,
                camel_case=camel_case,
            ),
            status=200,
        )

    if isinstance(exc, ParseError):
        return Response(
            build_response_payload(
                406,
                "INVALID DATA",
                {"body": str(exc.detail)},
                camel_case=camel_case,
            ),
            status=200,
        )

    return exception_handler(exc, context)
