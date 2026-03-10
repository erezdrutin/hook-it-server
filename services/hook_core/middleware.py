from __future__ import annotations

import json
import uuid

from fastapi import Header
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from common.supabase_client import AuthContext, AuthenticationError, SupabaseClient
from services.hook_core.settings import settings

# Initialize Supabase client
supabase_client = SupabaseClient(url=settings.supabase_url, key=settings.supabase_secret_key)


async def swagger_tenant_headers(
    x_organization_id: str = Header(..., description="Tenant organization identifier"),
) -> None:
    """No-op dependency that exposes tenant headers in the OpenAPI schema.

    The actual extraction and validation is handled by
    :class:`TenantHeaderMiddleware`.  This dependency exists solely so that
    Swagger UI renders input fields for the headers.
    """


_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# Paths served by FastAPI/Swagger that must bypass tenant header checks.
_EXCLUDED_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})


class TenantHeaderMiddleware(BaseHTTPMiddleware):
    """Extract tenant and actor identity from HTTP headers for every request.

    Validates API key, organization ID, and JWT token.

    Populates:
        request.state.auth: AuthContext (organization_id, claims with user_id)

    Returns a 400/401 JSON response if a required header is missing or invalid.
    Requests to built-in documentation paths (``/docs``, ``/redoc``,
    ``/openapi.json``) are passed through without validation.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in _EXCLUDED_PATHS:
            return await call_next(request)

        # Check if route is whitelisted
        is_whitelisted = any(request.url.path.startswith(route) for route in settings.whitelisted_routes)

        # Validate API key
        api_key = request.headers.get("x-api-key")
        if api_key is None:
            return Response(
                content=json.dumps({"error": "Missing required header: X-API-Key", "error_code": "MISSING_HEADER"}),
                status_code=401,
                media_type="application/json",
            )

        if api_key not in settings.valid_api_keys:
            return Response(
                content=json.dumps({"error": "Invalid API key", "error_code": "INVALID_API_KEY"}),
                status_code=401,
                media_type="application/json",
            )

        # Validate organization ID
        organization_id_str = request.headers.get("x-organization-id")
        if organization_id_str is None and not is_whitelisted:
            return Response(
                content=json.dumps(
                    {"error": "Missing required header: X-Organization-Id", "error_code": "MISSING_HEADER"}
                ),
                status_code=400,
                media_type="application/json",
            )

        try:
            organization_id = uuid.UUID(organization_id_str) if organization_id_str else None
        except ValueError:
            return Response(
                content=json.dumps(
                    {"error": "Invalid X-Organization-Id format (must be UUID)", "error_code": "INVALID_HEADER"}
                ),
                status_code=400,
                media_type="application/json",
            )

        # Validate JWT token
        auth_header = request.headers.get("authorization")
        if auth_header is None:
            return Response(
                content=json.dumps({"error": "Missing required header: Authorization", "error_code": "MISSING_HEADER"}),
                status_code=401,
                media_type="application/json",
            )

        if not auth_header.startswith("Bearer "):
            return Response(
                content=json.dumps(
                    {
                        "error": "Invalid Authorization header format (must be 'Bearer <token>')",
                        "error_code": "INVALID_HEADER",
                    }
                ),
                status_code=401,
                media_type="application/json",
            )

        token = auth_header[7:]  # Remove "Bearer " prefix

        try:
            claims = await supabase_client.verify_token(token)
        except AuthenticationError as e:
            return Response(
                content=json.dumps({"error": str(e), "error_code": "AUTHENTICATION_ERROR"}),
                status_code=401,
                media_type="application/json",
            )

        request.state.auth = AuthContext(organization_id=organization_id, claims=claims)

        return await call_next(request)
