"""shared/exceptions.py — Custom DRF exception handler for consistent error responses."""

import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        # Normalise all DRF errors to {"error": "...", "detail": ...}
        error_data = {
            "error": True,
            "status_code": response.status_code,
        }

        if isinstance(response.data, dict):
            if "detail" in response.data:
                error_data["message"] = str(response.data["detail"])
            else:
                error_data["message"] = "Validation error"
                error_data["fields"] = response.data
        elif isinstance(response.data, list):
            error_data["message"] = str(response.data[0]) if response.data else "Error"
        else:
            error_data["message"] = str(response.data)

        response.data = error_data

    else:
        # Unhandled exception — log it and return 500
        logger.exception(f"Unhandled exception in {context.get('view')}: {exc}")
        response = Response(
            {"error": True, "status_code": 500, "message": "An internal error occurred."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response
