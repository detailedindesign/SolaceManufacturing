"""Compliance routes -- audit list, gap analysis, and checklist views.

Page routes return full pages; ``/api/`` routes return HTML fragments
for HTMX partial updates.
"""

from __future__ import annotations

import logging
from typing import Any, cast

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, Response

from solace_manufacturing.compliance.audit import AuditRunner
from solace_manufacturing.compliance.gap_analysis import run_gap_analysis
from solace_manufacturing.compliance.service import ComplianceService
from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import ComplianceAudit

logger = logging.getLogger(__name__)

router = APIRouter(tags=["compliance"])

# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------


@router.get("/compliance", response_class=HTMLResponse)
async def compliance_page(request: Request) -> Response:
    """Full page: compliance overview with audits and standards."""
    templates = request.app.state.templates
    svc = ComplianceService()

    standards = svc.list_standards()

    audits: list[dict[str, Any]] = []
    try:
        with get_session() as session:
            rows = (
                session.query(ComplianceAudit)
                .order_by(ComplianceAudit.created_at.desc())
                .limit(20)
                .all()
            )
            for row in rows:
                audits.append(
                    {
                        "id": row.id,
                        "standard": row.standard.upper(),
                        "auditor": row.auditor,
                        "status": row.status,
                        "created_at": row.created_at.strftime("%Y-%m-%d %H:%M"),
                        "completed_at": (
                            row.completed_at.strftime("%Y-%m-%d %H:%M") if row.completed_at else "-"
                        ),
                        "finding_count": len(row.findings),
                    }
                )
    except Exception:
        audits = []

    return cast(
        "Response",
        templates.TemplateResponse(
            "compliance.html",
            {
                "request": request,
                "standards": standards,
                "audits": audits,
            },
        ),
    )


# ---------------------------------------------------------------------------
# HTMX API routes
# ---------------------------------------------------------------------------


@router.get("/api/compliance/checklist", response_class=HTMLResponse)
async def compliance_checklist_fragment(
    request: Request,
    standard: str = Query("iso9001"),
    scope: str = Query(""),
) -> HTMLResponse:
    """Return a compliance checklist HTML fragment for HTMX swap."""
    svc = ComplianceService()

    scope_list = [s.strip() for s in scope.split(",") if s.strip()] or None

    try:
        checklist = svc.get_checklist(standard, scope=scope_list)
    except ValueError as exc:
        return HTMLResponse(
            f'<div class="text-red-400 p-3">{exc}</div>',
            status_code=400,
        )

    rows_html = ""
    for item in checklist:
        reqs_html = "".join(
            f'<li class="text-gray-400 text-xs">{r}</li>' for r in item.requirements[:3]
        )
        evidence_html = "".join(
            f'<span class="inline-block bg-gray-700 text-gray-300 text-xs '
            f'px-2 py-0.5 rounded mr-1 mb-1">{e}</span>'
            for e in item.evidence_types[:4]
        )

        rows_html += (
            f'<tr class="border-b border-gray-700 hover:bg-gray-750">'
            f'<td class="py-3 px-3 font-mono text-sm text-cyan-400">'
            f"{item.clause_number}</td>"
            f'<td class="py-3 px-3 font-medium text-gray-200">{item.title}</td>'
            f'<td class="py-3 px-3"><ul class="list-disc list-inside">'
            f"{reqs_html}</ul></td>"
            f'<td class="py-3 px-3">{evidence_html}</td>'
            f"</tr>"
        )

    return HTMLResponse(
        f'<div class="bg-gray-800 rounded-lg p-4">'
        f'<h3 class="text-lg font-semibold text-gray-200 mb-3">'
        f"{standard.upper()} Checklist</h3>"
        f'<div class="overflow-x-auto">'
        f'<table class="w-full text-sm text-gray-300">'
        f"<thead>"
        f'<tr class="border-b border-gray-600 text-gray-400">'
        f'<th class="py-2 px-3 text-left">Clause</th>'
        f'<th class="py-2 px-3 text-left">Title</th>'
        f'<th class="py-2 px-3 text-left">Key Requirements</th>'
        f'<th class="py-2 px-3 text-left">Evidence Types</th>'
        f"</tr>"
        f"</thead>"
        f"<tbody>{rows_html}</tbody>"
        f"</table>"
        f"</div></div>"
    )


@router.get("/api/compliance/gap-analysis", response_class=HTMLResponse)
async def gap_analysis_fragment(
    request: Request,
    standard: str = Query("iso9001"),
    audit_id: str = Query(""),
) -> HTMLResponse:
    """Return a gap analysis HTML fragment for HTMX swap."""
    try:
        report = run_gap_analysis(
            standard=standard,
            audit_id=audit_id or None,
        )
    except ValueError as exc:
        return HTMLResponse(
            f'<div class="text-yellow-400 p-4 text-center">{exc}</div>',
            status_code=200,
        )

    # Score color
    if report.overall_score >= 90:
        score_color = "green"
    elif report.overall_score >= 70:
        score_color = "yellow"
    else:
        score_color = "red"

    # Gap rows
    gap_rows = ""
    severity_colors = {
        "Major Non-Conformity": "red",
        "Minor Non-Conformity": "yellow",
        "Observation": "blue",
    }

    for gap in report.gaps:
        color = severity_colors.get(gap.severity_label, "gray")
        gap_rows += (
            f'<tr class="border-b border-gray-700">'
            f'<td class="py-2 px-3 font-mono text-cyan-400">{gap.clause}</td>'
            f'<td class="py-2 px-3">{gap.title}</td>'
            f'<td class="py-2 px-3">'
            f'<span class="px-2 py-1 rounded text-xs bg-{color}-900/50 '
            f'text-{color}-300">{gap.severity_label}</span></td>'
            f'<td class="py-2 px-3 text-xs text-gray-400">'
            f"{gap.notes or gap.evidence or '-'}</td>"
            f"</tr>"
        )

    # Action rows
    action_rows = ""
    for idx, action in enumerate(report.prioritised_actions, 1):
        color = severity_colors.get(action.severity, "gray")
        action_rows += (
            f'<tr class="border-b border-gray-700">'
            f'<td class="py-2 px-3 text-center">{idx}</td>'
            f'<td class="py-2 px-3 font-mono text-cyan-400">{action.clause}</td>'
            f'<td class="py-2 px-3">'
            f'<span class="px-2 py-1 rounded text-xs bg-{color}-900/50 '
            f'text-{color}-300">{action.severity}</span></td>'
            f'<td class="py-2 px-3 text-xs text-gray-300">'
            f"{action.recommendation[:200]}</td>"
            f"</tr>"
        )

    return HTMLResponse(
        f'<div class="space-y-6">'
        # Score card
        f'<div class="bg-gray-800 rounded-lg p-6">'
        f'<div class="flex items-center justify-between">'
        f"<div>"
        f'<h3 class="text-lg font-semibold text-gray-200">Gap Analysis</h3>'
        f'<p class="text-sm text-gray-400">{report.standard.upper()} | '
        f"Auditor: {report.auditor or 'N/A'}</p>"
        f"</div>"
        f'<div class="text-center">'
        f'<div class="text-4xl font-bold text-{score_color}-400">'
        f"{report.overall_score:.0f}%</div>"
        f'<div class="text-xs text-gray-400">Conformance</div>'
        f"</div></div>"
        f'<div class="grid grid-cols-3 gap-4 mt-4">'
        f'<div class="bg-gray-900 rounded p-3 text-center">'
        f'<div class="text-2xl font-bold text-white">{report.total_findings}</div>'
        f'<div class="text-xs text-gray-400">Total Findings</div></div>'
        f'<div class="bg-gray-900 rounded p-3 text-center">'
        f'<div class="text-2xl font-bold text-green-400">{report.conforming_count}</div>'
        f'<div class="text-xs text-gray-400">Conforming</div></div>'
        f'<div class="bg-gray-900 rounded p-3 text-center">'
        f'<div class="text-2xl font-bold text-red-400">{len(report.gaps)}</div>'
        f'<div class="text-xs text-gray-400">Gaps</div></div>'
        f"</div></div>"
        # Gaps table
        f'<div class="bg-gray-800 rounded-lg p-4">'
        f'<h4 class="text-md font-semibold text-gray-200 mb-3">Identified Gaps</h4>'
        + (
            f'<table class="w-full text-sm text-gray-300">'
            f"<thead>"
            f'<tr class="border-b border-gray-600 text-gray-400">'
            f'<th class="py-2 px-3 text-left">Clause</th>'
            f'<th class="py-2 px-3 text-left">Title</th>'
            f'<th class="py-2 px-3 text-left">Severity</th>'
            f'<th class="py-2 px-3 text-left">Notes</th>'
            f"</tr></thead>"
            f"<tbody>{gap_rows}</tbody></table>"
            if report.gaps
            else '<p class="text-green-400 text-center py-4">'
            "No gaps identified. Full conformance achieved.</p>"
        )
        + "</div>"
        # Actions table
        '<div class="bg-gray-800 rounded-lg p-4">'
        '<h4 class="text-md font-semibold text-gray-200 mb-3">'
        "Prioritised Corrective Actions</h4>"
        + (
            f'<table class="w-full text-sm text-gray-300">'
            f"<thead>"
            f'<tr class="border-b border-gray-600 text-gray-400">'
            f'<th class="py-2 px-3 text-center">#</th>'
            f'<th class="py-2 px-3 text-left">Clause</th>'
            f'<th class="py-2 px-3 text-left">Severity</th>'
            f'<th class="py-2 px-3 text-left">Recommendation</th>'
            f"</tr></thead>"
            f"<tbody>{action_rows}</tbody></table>"
            if report.prioritised_actions
            else '<p class="text-gray-500 text-center py-4">No corrective actions required.</p>'
        )
        + "</div></div>"
    )


@router.get("/api/compliance/audit/{audit_id}/progress", response_class=HTMLResponse)
async def audit_progress_fragment(
    request: Request,
    audit_id: str,
) -> HTMLResponse:
    """Return audit progress HTML fragment for HTMX swap."""
    runner = AuditRunner()

    try:
        progress = runner.get_audit_progress(audit_id)
    except Exception as exc:
        return HTMLResponse(
            f'<div class="text-red-400 p-3">{exc}</div>',
            status_code=404,
        )

    completed = progress["completed"]
    total = progress["total_clauses"]
    pct = (completed / total * 100) if total > 0 else 0

    return HTMLResponse(
        f'<div class="bg-gray-800 rounded-lg p-4">'
        f'<h4 class="text-md font-semibold text-gray-200 mb-3">Audit Progress</h4>'
        f'<div class="flex justify-between text-sm text-gray-400 mb-1">'
        f"<span>{completed} of {total} clauses</span>"
        f"<span>{pct:.0f}%</span></div>"
        f'<div class="w-full bg-gray-700 rounded-full h-3 mb-4">'
        f'<div class="bg-cyan-500 h-3 rounded-full" style="width: {pct}%"></div></div>'
        f'<div class="grid grid-cols-4 gap-2 text-center text-xs">'
        f'<div class="bg-green-900/30 rounded p-2">'
        f'<div class="text-green-400 font-bold">{progress["conforming"]}</div>'
        f'<div class="text-gray-400">Conforming</div></div>'
        f'<div class="bg-blue-900/30 rounded p-2">'
        f'<div class="text-blue-400 font-bold">{progress["observations"]}</div>'
        f'<div class="text-gray-400">Observations</div></div>'
        f'<div class="bg-yellow-900/30 rounded p-2">'
        f'<div class="text-yellow-400 font-bold">{progress["minor_nc"]}</div>'
        f'<div class="text-gray-400">Minor NC</div></div>'
        f'<div class="bg-red-900/30 rounded p-2">'
        f'<div class="text-red-400 font-bold">{progress["major_nc"]}</div>'
        f'<div class="text-gray-400">Major NC</div></div>'
        f"</div></div>"
    )
