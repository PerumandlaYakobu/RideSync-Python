"Builds the standard JSON response envelope returned by API endpoints."

"""Shared ResponseStructure helpers matching Spring Boot JSON envelopes."""

from typing import Any
from rest_framework.response import Response


def build_response_payload(
    status_code: int,
    message: str,
    data: Any = None,
    *,
    camel_case: bool = False,
) -> dict[str, Any]:
    """Build the ResponseStructure dict with exact statuscode/statusCode casing."""
    key = "statusCode" if camel_case else "statuscode"
    return {
        key: status_code,
        "message": message,
        "data": data,
    }


def api_response(
    status_code: int,
    message: str,
    data: Any = None,
    *,
    camel_case: bool = False,
    http_status: int = 200,
) -> Response:
    """Return a DRF Response matching Spring Boot's ResponseStructure behavior."""
    return Response(
        build_response_payload(
            status_code,
            message,
            data,
            camel_case=camel_case,
        ),
        status=http_status,
    )
