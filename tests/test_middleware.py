"""Tests for security middleware."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from solace_manufacturing.middleware.rate_limit import RateLimitMiddleware
from solace_manufacturing.middleware.request_id import RequestIDMiddleware
from solace_manufacturing.middleware.security_headers import SecurityHeadersMiddleware


def _make_app(*middlewares) -> FastAPI:
    """Create a minimal FastAPI app with given middleware."""
    app = FastAPI()

    @app.get("/test")
    async def test_endpoint():
        return {"ok": True}

    @app.get("/health")
    async def health():
        return {"status": "healthy"}

    for mw in reversed(middlewares):
        if isinstance(mw, tuple):
            app.add_middleware(mw[0], **mw[1])
        else:
            app.add_middleware(mw)

    return app


class TestRequestIDMiddleware:
    def test_generates_request_id(self):
        app = _make_app(RequestIDMiddleware)
        client = TestClient(app)
        resp = client.get("/test")
        assert "X-Request-ID" in resp.headers
        assert len(resp.headers["X-Request-ID"]) == 32  # uuid4.hex

    def test_preserves_client_request_id(self):
        app = _make_app(RequestIDMiddleware)
        client = TestClient(app)
        resp = client.get("/test", headers={"X-Request-ID": "my-custom-id"})
        assert resp.headers["X-Request-ID"] == "my-custom-id"


class TestSecurityHeadersMiddleware:
    def test_adds_security_headers(self):
        app = _make_app(SecurityHeadersMiddleware)
        client = TestClient(app)
        resp = client.get("/test")
        assert resp.headers["X-Content-Type-Options"] == "nosniff"
        assert resp.headers["X-Frame-Options"] == "DENY"
        assert resp.headers["X-XSS-Protection"] == "1; mode=block"
        assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Permissions-Policy" in resp.headers

    def test_no_hsts_on_http(self):
        app = _make_app(SecurityHeadersMiddleware)
        client = TestClient(app)
        resp = client.get("/test")
        assert "Strict-Transport-Security" not in resp.headers


class TestRateLimitMiddleware:
    def test_allows_requests_under_limit(self):
        app = _make_app((RateLimitMiddleware, {"requests_per_minute": 10}))
        client = TestClient(app)
        for _ in range(10):
            resp = client.get("/test")
            assert resp.status_code == 200

    def test_blocks_requests_over_limit(self):
        app = _make_app((RateLimitMiddleware, {"requests_per_minute": 5}))
        client = TestClient(app)
        for _ in range(5):
            client.get("/test")
        resp = client.get("/test")
        assert resp.status_code == 429
        assert "Retry-After" in resp.headers

    def test_health_endpoint_exempt(self):
        app = _make_app((RateLimitMiddleware, {"requests_per_minute": 2}))
        client = TestClient(app)
        for _ in range(10):
            resp = client.get("/health")
            assert resp.status_code == 200

    def test_429_response_body(self):
        app = _make_app((RateLimitMiddleware, {"requests_per_minute": 1}))
        client = TestClient(app)
        client.get("/test")
        resp = client.get("/test")
        assert resp.json()["detail"] == "Rate limit exceeded. Try again later."
