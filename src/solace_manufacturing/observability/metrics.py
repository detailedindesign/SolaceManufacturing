from __future__ import annotations

try:
    from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, Info, generate_latest

    REQUEST_COUNT = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status_code"],
    )
    REQUEST_DURATION = Histogram(
        "http_request_duration_seconds",
        "HTTP request duration in seconds",
        ["method", "endpoint"],
    )
    INSPECTIONS_CREATED = Counter(
        "inspections_created_total",
        "Total inspections created",
    )
    SPC_VIOLATIONS = Counter(
        "spc_violations_total",
        "Total SPC rule violations detected",
        ["rule_set"],
    )
    APP_INFO = Info("solace_manufacturing", "Application info")

    _METRICS_AVAILABLE = True

except ImportError:
    _METRICS_AVAILABLE = False
    REQUEST_COUNT = None  # type: ignore[assignment]
    REQUEST_DURATION = None  # type: ignore[assignment]
    INSPECTIONS_CREATED = None  # type: ignore[assignment]
    SPC_VIOLATIONS = None  # type: ignore[assignment]
    APP_INFO = None  # type: ignore[assignment]


def is_available() -> bool:
    """Check if Prometheus metrics are available."""
    return _METRICS_AVAILABLE


def get_metrics_response() -> tuple[bytes, str]:
    """Generate Prometheus metrics response."""
    if not _METRICS_AVAILABLE:
        return b"# Prometheus client not installed\n", "text/plain"
    return generate_latest(), CONTENT_TYPE_LATEST
