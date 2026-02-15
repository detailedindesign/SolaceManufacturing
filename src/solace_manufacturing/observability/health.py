from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text

from solace_manufacturing.core.config import get_settings

_start_time = time.monotonic()


def get_health_status() -> dict[str, Any]:
    """Return comprehensive health status."""
    settings = get_settings()
    uptime_seconds = time.monotonic() - _start_time

    # Check database connectivity
    db_healthy = True
    db_error = None
    try:
        from solace_manufacturing.core.database import get_session

        with get_session() as session:
            session.execute(text("SELECT 1"))
    except Exception as exc:
        db_healthy = False
        db_error = str(exc)

    status = "healthy" if db_healthy else "degraded"

    return {
        "status": status,
        "service": "solace-manufacturing",
        "version": "0.2.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": round(uptime_seconds, 1),
        "checks": {
            "database": {
                "status": "up" if db_healthy else "down",
                "type": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
                "error": db_error,
            },
            "sentry_configured": settings.sentry.is_configured,
        },
        "config": {
            "standard": settings.manufacturing.standard,
            "vertical": settings.manufacturing.vertical,
        },
    }
