"""FastAPI application for the SolaceManufacturing quality dashboard.

Serves an HTMX-driven web UI with views for inspections, SPC charts,
supplier scorecards, traceability, and compliance audits.

Usage from CLI::

    solace dashboard --host 127.0.0.1 --port 8050

Or programmatically::

    import uvicorn
    from solace_manufacturing.dashboard.app import create_app

    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=8050)
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from solace_manufacturing.core.config import get_settings
from solace_manufacturing.inspection.service import InspectionService
from solace_manufacturing.supplier.service import SupplierService

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Path constants
# ---------------------------------------------------------------------------

_THIS_DIR = Path(__file__).resolve().parent
_TEMPLATES_DIR = _THIS_DIR / "templates"
_STATIC_DIR = _THIS_DIR / "static"


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup / shutdown hook for the dashboard application."""
    from solace_manufacturing.observability.logging import setup_logging

    settings = get_settings()
    setup_logging(log_level=settings.log_level, json_format=settings.log_format == "json")
    logger.info(
        "SolaceManufacturing Dashboard starting (standard=%s, vertical=%s)",
        settings.manufacturing.standard,
        settings.manufacturing.vertical,
    )
    yield
    logger.info("SolaceManufacturing Dashboard shutting down")


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance.

    Returns
    -------
    FastAPI
        The fully configured application with all routes mounted.
    """
    app = FastAPI(
        title="SolaceManufacturing Dashboard",
        description="Manufacturing quality management dashboard",
        version="0.2.0",
        lifespan=_lifespan,
    )

    # -- Middleware (outermost first) ------------------------------------------
    from solace_manufacturing.audit.middleware import AuditContextMiddleware
    from solace_manufacturing.middleware import (
        RateLimitMiddleware,
        RequestIDMiddleware,
        SecurityHeadersMiddleware,
        configure_cors,
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    configure_cors(app)
    app.add_middleware(AuditContextMiddleware)

    # -- Static files ---------------------------------------------------------
    _STATIC_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

    # -- Templates ------------------------------------------------------------
    templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))

    # Store templates on app state so route modules can access them.
    app.state.templates = templates

    # -- Health check ---------------------------------------------------------

    @app.get("/health")
    async def health_check() -> dict[str, Any]:
        """Health check endpoint for monitoring and load balancers."""
        from solace_manufacturing.observability.health import get_health_status

        return get_health_status()

    @app.get("/metrics")
    async def metrics_endpoint() -> Response:
        """Prometheus metrics endpoint."""
        from solace_manufacturing.observability.metrics import get_metrics_response

        body, content_type = get_metrics_response()
        return Response(content=body, media_type=content_type)

    # -- Dashboard home -------------------------------------------------------

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request) -> HTMLResponse:
        """Render the main dashboard page with summary cards."""
        settings = get_settings()

        # Gather summary data with graceful fallbacks
        inspection_svc = InspectionService()
        supplier_svc = SupplierService()

        try:
            recent_inspections = inspection_svc.list_inspections(limit=5)
        except Exception:
            recent_inspections = []

        try:
            all_inspections = inspection_svc.list_inspections(limit=1000)
            total_inspections = len(all_inspections)
            open_inspections = sum(1 for i in all_inspections if i.status == "open")
            rejected_inspections = sum(1 for i in all_inspections if i.verdict == "reject")
        except Exception:
            total_inspections = 0
            open_inspections = 0
            rejected_inspections = 0

        try:
            suppliers = supplier_svc.list_suppliers(limit=1000)
            total_suppliers = len(suppliers)
            active_suppliers = sum(1 for s in suppliers if s.status == "active")
        except Exception:
            total_suppliers = 0
            active_suppliers = 0

        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "company_name": settings.manufacturing.company_name or "SolaceManufacturing",
                "standard": settings.manufacturing.standard.upper(),
                "vertical": settings.manufacturing.vertical,
                "total_inspections": total_inspections,
                "open_inspections": open_inspections,
                "rejected_inspections": rejected_inspections,
                "total_suppliers": total_suppliers,
                "active_suppliers": active_suppliers,
                "recent_inspections": recent_inspections,
            },
        )

    # -- Include route modules ------------------------------------------------

    from solace_manufacturing.auth.router import router as auth_router
    from solace_manufacturing.dashboard.routes.compliance import router as compliance_router
    from solace_manufacturing.dashboard.routes.inspections import router as inspections_router
    from solace_manufacturing.dashboard.routes.spc import router as spc_router
    from solace_manufacturing.dashboard.routes.suppliers import router as suppliers_router

    app.include_router(inspections_router)
    app.include_router(spc_router)
    app.include_router(suppliers_router)
    app.include_router(compliance_router)
    app.include_router(auth_router)

    # -- JSON REST API v1 -------------------------------------------------

    from solace_manufacturing.api.v1.router import api_v1_router

    app.include_router(api_v1_router)

    return app
