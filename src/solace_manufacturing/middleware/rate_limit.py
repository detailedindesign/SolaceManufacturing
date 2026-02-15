from __future__ import annotations

import time
from collections import defaultdict
from typing import TYPE_CHECKING

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, Response

from solace_manufacturing.core.config import get_settings

if TYPE_CHECKING:
    from starlette.requests import Request
    from starlette.types import ASGIApp


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Token-bucket rate limiter per client IP.

    Limits requests to `rate_limit_per_minute` per IP address.
    Returns HTTP 429 when the limit is exceeded.
    """

    def __init__(self, app: ASGIApp, requests_per_minute: int | None = None) -> None:
        super().__init__(app)
        self._rpm = requests_per_minute or get_settings().rate_limit_per_minute
        self._buckets: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Skip rate limiting for health checks
        if request.url.path in ("/health", "/metrics"):
            response: Response = await call_next(request)
            return response

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = 60.0  # 1 minute window

        # Clean old entries
        bucket = self._buckets[client_ip]
        self._buckets[client_ip] = [t for t in bucket if now - t < window]
        bucket = self._buckets[client_ip]

        if len(bucket) >= self._rpm:
            retry_after = int(window - (now - bucket[0])) + 1
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
                headers={"Retry-After": str(retry_after)},
            )

        bucket.append(now)
        resp: Response = await call_next(request)
        return resp
