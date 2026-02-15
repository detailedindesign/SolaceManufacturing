"""Supplier routes -- scorecard, SCAR list, and supplier management.

Page routes return full pages; ``/api/`` routes return HTML fragments
for HTMX partial updates.
"""

from __future__ import annotations

from typing import cast

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, Response

from solace_manufacturing.supplier.scar import SCARWorkflow
from solace_manufacturing.supplier.scoring import SupplierScorecard
from solace_manufacturing.supplier.service import SupplierService

router = APIRouter(tags=["suppliers"])

# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------


@router.get("/suppliers", response_class=HTMLResponse)
async def suppliers_page(request: Request) -> Response:
    """Full page: supplier list with status filter."""
    templates = request.app.state.templates
    svc = SupplierService()

    try:
        suppliers = svc.list_suppliers(limit=100)
    except Exception:
        suppliers = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "suppliers.html",
            {"request": request, "suppliers": suppliers},
        ),
    )


@router.get("/suppliers/{supplier_id}", response_class=HTMLResponse)
async def supplier_detail_page(
    request: Request,
    supplier_id: str,
) -> Response:
    """Full page: single supplier detail with scorecard and SCARs."""
    templates = request.app.state.templates
    svc = SupplierService()
    scorecard = SupplierScorecard()
    scar_wf = SCARWorkflow()

    try:
        supplier = svc.get_supplier(supplier_id)
    except ValueError:
        return cast(
            "Response",
            templates.TemplateResponse(
                "error.html",
                {"request": request, "message": f"Supplier '{supplier_id}' not found."},
                status_code=404,
            ),
        )

    try:
        scores = scorecard.get_score_history(supplier_id, periods=6)
    except Exception:
        scores = []

    try:
        scars = scar_wf.list_scars(supplier_id=supplier_id)
    except Exception:
        scars = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "supplier_detail.html",
            {
                "request": request,
                "supplier": supplier,
                "scores": scores,
                "scars": scars,
            },
        ),
    )


# ---------------------------------------------------------------------------
# HTMX API routes
# ---------------------------------------------------------------------------


@router.get("/api/suppliers/list", response_class=HTMLResponse)
async def suppliers_list_fragment(
    request: Request,
    status: str = Query(""),
) -> Response:
    """Return a supplier list HTML fragment for HTMX swap."""
    templates = request.app.state.templates
    svc = SupplierService()

    try:
        suppliers = svc.list_suppliers(
            status_filter=status or None,
            limit=100,
        )
    except Exception:
        suppliers = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "partials/supplier_list.html",
            {"request": request, "suppliers": suppliers},
        ),
    )


@router.get("/api/suppliers/{supplier_id}/scorecard", response_class=HTMLResponse)
async def supplier_scorecard_fragment(
    request: Request,
    supplier_id: str,
) -> HTMLResponse:
    """Return a supplier scorecard HTML fragment for HTMX swap."""
    scorecard = SupplierScorecard()

    try:
        scores = scorecard.get_score_history(supplier_id, periods=6)
    except Exception:
        scores = []

    if not scores:
        return HTMLResponse(
            '<div class="text-gray-500 p-4 text-center">'
            "No scorecard data available for this supplier."
            "</div>"
        )

    latest = scores[0]
    grade_colors = {
        "A": "green",
        "B": "blue",
        "C": "yellow",
        "D": "orange",
        "F": "red",
    }
    color = grade_colors.get(latest.grade, "gray")

    rows_html = ""
    for score in scores:
        rows_html += (
            f'<tr class="border-b border-gray-700">'
            f'<td class="py-2 px-3">{score.period}</td>'
            f'<td class="py-2 px-3 text-center">{score.quality_score:.0f}</td>'
            f'<td class="py-2 px-3 text-center">{score.delivery_score:.0f}</td>'
            f'<td class="py-2 px-3 text-center">{score.cost_score:.0f}</td>'
            f'<td class="py-2 px-3 text-center">{score.responsiveness_score:.0f}</td>'
            f'<td class="py-2 px-3 text-center font-bold">{score.overall_score:.0f}</td>'
            f'<td class="py-2 px-3 text-center font-bold">{score.grade}</td>'
            f"</tr>"
        )

    return HTMLResponse(
        f'<div class="bg-gray-800 rounded-lg p-4">'
        f'<div class="flex items-center justify-between mb-4">'
        f'<h3 class="text-lg font-semibold text-gray-200">Scorecard History</h3>'
        f'<span class="text-3xl font-bold text-{color}-400">{latest.grade}</span>'
        f"</div>"
        f'<div class="mb-3">'
        f'<div class="text-sm text-gray-400">Overall Score</div>'
        f'<div class="text-2xl font-bold text-white">{latest.overall_score:.1f}</div>'
        f"</div>"
        f'<table class="w-full text-sm text-gray-300">'
        f"<thead>"
        f'<tr class="border-b border-gray-600 text-gray-400">'
        f'<th class="py-2 px-3 text-left">Period</th>'
        f'<th class="py-2 px-3 text-center">Quality</th>'
        f'<th class="py-2 px-3 text-center">Delivery</th>'
        f'<th class="py-2 px-3 text-center">Cost</th>'
        f'<th class="py-2 px-3 text-center">Response</th>'
        f'<th class="py-2 px-3 text-center">Overall</th>'
        f'<th class="py-2 px-3 text-center">Grade</th>'
        f"</tr>"
        f"</thead>"
        f"<tbody>{rows_html}</tbody>"
        f"</table>"
        f"</div>"
    )


@router.get("/api/suppliers/{supplier_id}/scars", response_class=HTMLResponse)
async def supplier_scars_fragment(
    request: Request,
    supplier_id: str,
) -> HTMLResponse:
    """Return a SCAR list HTML fragment for a supplier."""
    scar_wf = SCARWorkflow()

    try:
        scars = scar_wf.list_scars(supplier_id=supplier_id)
    except Exception:
        scars = []

    if not scars:
        return HTMLResponse(
            '<div class="text-gray-500 p-4 text-center">No SCARs found for this supplier.</div>'
        )

    severity_colors = {
        "critical": "red",
        "major": "yellow",
        "minor": "blue",
    }
    status_colors = {
        "initiated": "gray",
        "team_formed": "blue",
        "containment": "yellow",
        "root_cause": "orange",
        "corrective_action": "amber",
        "verification": "cyan",
        "preventive_action": "indigo",
        "closed": "green",
    }

    rows_html = ""
    for scar in scars:
        sev_color = severity_colors.get(scar.severity, "gray")
        stat_color = status_colors.get(scar.status, "gray")
        due_str = scar.due_date.strftime("%Y-%m-%d") if scar.due_date else "-"

        rows_html += (
            f'<tr class="border-b border-gray-700 hover:bg-gray-750">'
            f'<td class="py-2 px-3 font-mono text-xs">{scar.id[:8]}</td>'
            f'<td class="py-2 px-3">{scar.title}</td>'
            f'<td class="py-2 px-3">'
            f'<span class="px-2 py-1 rounded text-xs bg-{sev_color}-900/50 '
            f'text-{sev_color}-300">{scar.severity}</span></td>'
            f'<td class="py-2 px-3">'
            f'<span class="px-2 py-1 rounded text-xs bg-{stat_color}-900/50 '
            f'text-{stat_color}-300">{scar.status.replace("_", " ")}</span></td>'
            f'<td class="py-2 px-3 text-sm">{due_str}</td>'
            f"</tr>"
        )

    return HTMLResponse(
        f'<div class="bg-gray-800 rounded-lg p-4">'
        f'<h3 class="text-lg font-semibold text-gray-200 mb-3">'
        f"Supplier Corrective Action Requests</h3>"
        f'<table class="w-full text-sm text-gray-300">'
        f"<thead>"
        f'<tr class="border-b border-gray-600 text-gray-400">'
        f'<th class="py-2 px-3 text-left">ID</th>'
        f'<th class="py-2 px-3 text-left">Title</th>'
        f'<th class="py-2 px-3 text-left">Severity</th>'
        f'<th class="py-2 px-3 text-left">Status</th>'
        f'<th class="py-2 px-3 text-left">Due Date</th>'
        f"</tr>"
        f"</thead>"
        f"<tbody>{rows_html}</tbody>"
        f"</table>"
        f"</div>"
    )


@router.post("/api/suppliers/create", response_class=HTMLResponse)
async def create_supplier(
    request: Request,
    name: str = Form(...),
    code: str = Form(...),
    contact_name: str = Form(""),
    contact_email: str = Form(""),
    category: str = Form(""),
) -> Response:
    """Create a new supplier and return updated list."""
    templates = request.app.state.templates
    svc = SupplierService()

    try:
        svc.create_supplier(
            name=name,
            code=code,
            contact_name=contact_name,
            contact_email=contact_email,
            category=category,
        )
    except Exception as exc:
        return HTMLResponse(
            f'<div class="bg-red-900/50 border border-red-500 text-red-300 '
            f'p-3 rounded mb-4">{exc}</div>',
            status_code=422,
        )

    try:
        suppliers = svc.list_suppliers(limit=100)
    except Exception:
        suppliers = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "partials/supplier_list.html",
            {"request": request, "suppliers": suppliers},
        ),
    )
