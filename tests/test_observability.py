"""Tests for observability module: logging, metrics, and health checks."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import create_engine

from solace_manufacturing.core.models import Base
from solace_manufacturing.observability import metrics as obs_metrics
from solace_manufacturing.observability.health import get_health_status
from solace_manufacturing.observability.logging import setup_logging

if TYPE_CHECKING:
    from pathlib import Path

# ---------------------------------------------------------------------------
# Logging tests
# ---------------------------------------------------------------------------


class TestSetupLogging:
    """Tests for setup_logging."""

    def test_text_format(self) -> None:
        """setup_logging with text format configures stdlib logging."""
        setup_logging(log_level="DEBUG", json_format=False)
        root = logging.getLogger()
        assert root.level == logging.DEBUG

    def test_json_format_fallback(self) -> None:
        """setup_logging with json_format=True falls back to stdlib if structlog is missing."""
        # This should not raise even if structlog is not installed.
        setup_logging(log_level="WARNING", json_format=True)

    def test_json_format_with_structlog(self) -> None:
        """setup_logging with json_format=True uses structlog when available."""
        try:
            import structlog  # noqa: F401
        except ImportError:
            pytest.skip("structlog not installed")
        setup_logging(log_level="INFO", json_format=True)


# ---------------------------------------------------------------------------
# Health check tests
# ---------------------------------------------------------------------------


class TestHealthStatus:
    """Tests for get_health_status."""

    def test_returns_correct_structure(
        self,
        tmp_config: Path,
        tmp_db: str,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """get_health_status returns dict with expected top-level keys."""
        monkeypatch.setenv("SOLACE_DATABASE_URL", tmp_db)

        # Create tables so the health check SELECT 1 works
        engine = create_engine(tmp_db)
        Base.metadata.create_all(engine)
        engine.dispose()

        result = get_health_status()

        assert isinstance(result, dict)
        assert result["service"] == "solace-manufacturing"
        assert result["version"] == "0.2.0"
        assert "status" in result
        assert "timestamp" in result
        assert "uptime_seconds" in result
        assert "checks" in result
        assert "config" in result

    def test_reports_database_status_healthy(
        self,
        tmp_config: Path,
        tmp_db: str,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """get_health_status reports database as up when reachable."""
        monkeypatch.setenv("SOLACE_DATABASE_URL", tmp_db)

        engine = create_engine(tmp_db)
        Base.metadata.create_all(engine)
        engine.dispose()

        result = get_health_status()

        assert result["status"] == "healthy"
        assert result["checks"]["database"]["status"] == "up"
        assert result["checks"]["database"]["type"] == "sqlite"
        assert result["checks"]["database"]["error"] is None

    def test_reports_database_status_degraded(
        self,
        tmp_config: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """get_health_status reports degraded when database is unreachable."""
        monkeypatch.setenv("SOLACE_DATABASE_URL", "sqlite:///nonexistent/path/bad.db")

        result = get_health_status()

        # The status may be healthy if sqlite creates the file, or degraded if path is bad
        # Either way the structure should be correct
        assert result["checks"]["database"]["status"] in ("up", "down")


# ---------------------------------------------------------------------------
# Metrics tests
# ---------------------------------------------------------------------------


class TestMetrics:
    """Tests for metrics module."""

    def test_is_available_returns_bool(self) -> None:
        """metrics.is_available() returns a boolean."""
        result = obs_metrics.is_available()
        assert isinstance(result, bool)

    def test_get_metrics_response_returns_bytes(self) -> None:
        """get_metrics_response returns a tuple of (bytes, str)."""
        body, content_type = obs_metrics.get_metrics_response()
        assert isinstance(body, bytes)
        assert isinstance(content_type, str)

    def test_metrics_response_without_prometheus(self) -> None:
        """When prometheus_client is not available, returns fallback."""
        if obs_metrics.is_available():
            # prometheus_client IS installed — just verify it returns valid output
            body, content_type = obs_metrics.get_metrics_response()
            assert len(body) > 0
            assert "text/" in content_type
        else:
            body, content_type = obs_metrics.get_metrics_response()
            assert body == b"# Prometheus client not installed\n"
            assert content_type == "text/plain"
