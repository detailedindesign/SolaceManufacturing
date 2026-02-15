"""FastAPI middleware to populate request context for audit logging."""

from __future__ import annotations

from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from solace_manufacturing.audit.context import (
    RequestContext,
    _request_context,
    set_request_context,
)

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.responses import Response


class AuditContextMiddleware(BaseHTTPMiddleware):
    """Extract user / request metadata and store in context var."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Extract user info from request state (set by auth middleware)
        user_id: str | None = None
        user_name: str = "anonymous"
        if hasattr(request.state, "user") and request.state.user:
            user_id = request.state.user.id
            user_name = request.state.user.username

        ctx = RequestContext(
            user_id=user_id,
            user_name=user_name,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        token = set_request_context(ctx)
        try:
            response: Response = await call_next(request)
            return response
        finally:
            _request_context.reset(token)
