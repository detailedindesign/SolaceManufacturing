"""Inspection routes -- list, detail, and create views.

All page routes return full HTML (extending base.html).
API routes prefixed with ``/api/`` return HTML fragments for HTMX
partial updates.
"""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, Response

from solace_manufacturing.inspection.service import InspectionService

router = APIRouter(tags=["inspections"])

# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------


@router.get("/inspections", response_class=HTMLResponse)
async def inspections_page(request: Request) -> Response:
    """Full page: inspection list with filters and create form."""
    templates = request.app.state.templates
    svc = InspectionService()

    try:
        inspections = svc.list_inspections(limit=50)
    except Exception:
        inspections = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "inspections.html",
            {
                "request": request,
                "inspections": inspections,
                "type_filter": "",
                "status_filter": "",
            },
        ),
    )


@router.get("/inspections/{inspection_id}", response_class=HTMLResponse)
async def inspection_detail_page(
    request: Request,
    inspection_id: str,
) -> Response:
    """Full page: single inspection detail with measurements."""
    templates = request.app.state.templates
    svc = InspectionService()

    try:
        inspection = svc.get_inspection(inspection_id)
    except ValueError:
        return cast(
            "Response",
            templates.TemplateResponse(
                "error.html",
                {"request": request, "message": f"Inspection '{inspection_id}' not found."},
                status_code=404,
            ),
        )

    return cast(
        "Response",
        templates.TemplateResponse(
            "inspection_detail.html",
            {"request": request, "inspection": inspection},
        ),
    )


# ---------------------------------------------------------------------------
# HTMX API routes (return HTML fragments)
# ---------------------------------------------------------------------------


@router.get("/api/inspections/table", response_class=HTMLResponse)
async def inspections_table(
    request: Request,
    type_filter: str = Query("", alias="type"),
    status_filter: str = Query("", alias="status"),
    page: int = Query(1, ge=1),
) -> Response:
    """Return an HTML table fragment of inspections for HTMX swap."""
    templates = request.app.state.templates
    svc = InspectionService()

    limit = 25
    offset = (page - 1) * limit

    try:
        inspections = svc.list_inspections(
            type_filter=type_filter or None,
            status_filter=status_filter or None,
            limit=limit,
            offset=offset,
        )
    except Exception:
        inspections = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "partials/inspection_table.html",
            {
                "request": request,
                "inspections": inspections,
                "page": page,
                "type_filter": type_filter,
                "status_filter": status_filter,
            },
        ),
    )


@router.post("/api/inspections/create", response_class=HTMLResponse)
async def create_inspection(
    request: Request,
    type: str = Form(...),
    part_number: str = Form(...),
    lot_id: str = Form(""),
    inspector: str = Form(""),
    notes: str = Form(""),
) -> Response:
    """Create a new inspection and return an updated table fragment."""
    templates = request.app.state.templates
    svc = InspectionService()

    try:
        svc.create_inspection(
            type=type,
            part_number=part_number,
            lot_id=lot_id or None,
            inspector=inspector,
            notes=notes,
        )
    except Exception as exc:
        return HTMLResponse(
            f'<div class="bg-red-900/50 border border-red-500 text-red-300 '
            f'p-3 rounded mb-4">{exc}</div>',
            status_code=422,
        )

    # Return the refreshed table
    try:
        inspections = svc.list_inspections(limit=25)
    except Exception:
        inspections = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "partials/inspection_table.html",
            {
                "request": request,
                "inspections": inspections,
                "page": 1,
                "type_filter": "",
                "status_filter": "",
            },
        ),
    )


@router.post(
    "/api/inspections/{inspection_id}/submit",
    response_class=HTMLResponse,
)
async def submit_inspection(
    request: Request,
    inspection_id: str,
) -> Response:
    """Submit an inspection and return a verdict summary fragment."""
    svc = InspectionService()

    try:
        verdict = svc.submit_inspection(inspection_id)
    except ValueError as exc:
        return HTMLResponse(
            f'<div class="bg-red-900/50 border border-red-500 text-red-300 '
            f'p-3 rounded">{exc}</div>',
            status_code=422,
        )

    verdict_colors = {
        "accept": "green",
        "reject": "red",
        "conditional": "yellow",
    }
    color = verdict_colors.get(verdict.verdict, "gray")

    return HTMLResponse(
        f'<div class="bg-{color}-900/50 border border-{color}-500 '
        f'text-{color}-300 p-4 rounded">'
        f'<h3 class="font-bold text-lg mb-2">Verdict: {verdict.verdict.upper()}</h3>'
        f"<p>Total measurements: {verdict.total_measurements}</p>"
        f"<p>In spec: {verdict.in_spec_count} | Out of spec: {verdict.out_of_spec_count}</p>"
        f"<p>Worst deviation: {verdict.worst_deviation_pct}% ({verdict.worst_characteristic})</p>"
        f"</div>"
    )
