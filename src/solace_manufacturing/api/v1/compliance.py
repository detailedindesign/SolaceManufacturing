"""Compliance API routes for v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from solace_manufacturing.compliance.audit import AuditError, AuditRunner
from solace_manufacturing.compliance.gap_analysis import run_gap_analysis
from solace_manufacturing.compliance.service import ComplianceService

router = APIRouter(prefix="/compliance", tags=["compliance"])


def _get_service() -> ComplianceService:
    return ComplianceService()


def _get_runner() -> AuditRunner:
    return AuditRunner()


# -----------------------------------------------------------------------
# Request schemas
# -----------------------------------------------------------------------


class StartAuditRequest(BaseModel):
    """Request body for starting a new audit."""

    standard: str
    scope: list[str] | None = None
    auditor: str = ""


class RecordFindingRequest(BaseModel):
    """Request body for recording an audit finding."""

    clause: str
    status: str
    evidence: str = ""
    notes: str = ""


# -----------------------------------------------------------------------
# GET /compliance/standards — List available standards
# -----------------------------------------------------------------------


@router.get("/standards")
def list_standards() -> dict[str, Any]:
    """List all supported compliance standards."""
    svc = _get_service()
    standards = svc.list_standards()
    return {"standards": standards}


# -----------------------------------------------------------------------
# GET /compliance/standards/{standard}/checklist — Get audit checklist
# -----------------------------------------------------------------------


@router.get("/standards/{standard}/checklist")
def get_checklist(
    standard: str,
    scope: str | None = Query(None, description="Comma-separated clause numbers"),
) -> dict[str, Any]:
    """Get the audit checklist for a given standard."""
    svc = _get_service()
    scope_list = [s.strip() for s in scope.split(",")] if scope else None
    try:
        checklist = svc.get_checklist(standard, scope=scope_list)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"standard": standard, "items": [item.to_dict() for item in checklist]}


# -----------------------------------------------------------------------
# POST /compliance/audits — Start new audit
# -----------------------------------------------------------------------


@router.post("/audits", status_code=201)
def start_audit(body: StartAuditRequest) -> dict[str, Any]:
    """Start a new compliance audit."""
    runner = _get_runner()
    try:
        audit_id = runner.start_audit(
            standard=body.standard,
            scope=body.scope,
            auditor=body.auditor,
        )
    except (ValueError, AuditError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"audit_id": audit_id, "status": "in_progress"}


# -----------------------------------------------------------------------
# GET /compliance/audits/{audit_id} — Get audit details with progress
# -----------------------------------------------------------------------


@router.get("/audits/{audit_id}")
def get_audit(audit_id: str) -> dict[str, Any]:
    """Get audit details including progress summary."""
    runner = _get_runner()
    try:
        progress = runner.get_audit_progress(audit_id)
    except AuditError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return progress


# -----------------------------------------------------------------------
# POST /compliance/audits/{audit_id}/findings — Record finding
# -----------------------------------------------------------------------


@router.post("/audits/{audit_id}/findings", status_code=201)
def record_finding(audit_id: str, body: RecordFindingRequest) -> dict[str, Any]:
    """Record an audit finding against a specific clause."""
    runner = _get_runner()
    try:
        finding_id = runner.record_finding(
            audit_id=audit_id,
            clause=body.clause,
            status=body.status,
            evidence=body.evidence,
            notes=body.notes,
        )
    except AuditError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return {"finding_id": finding_id, "audit_id": audit_id}


# -----------------------------------------------------------------------
# POST /compliance/audits/{audit_id}/complete — Complete audit
# -----------------------------------------------------------------------


@router.post("/audits/{audit_id}/complete")
def complete_audit(audit_id: str) -> dict[str, Any]:
    """Mark an audit as completed and return a summary."""
    runner = _get_runner()
    try:
        summary = runner.complete_audit(audit_id)
    except AuditError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return summary


# -----------------------------------------------------------------------
# GET /compliance/audits/{audit_id}/gap-analysis — Run gap analysis
# -----------------------------------------------------------------------


@router.get("/audits/{audit_id}/gap-analysis")
def gap_analysis(audit_id: str) -> dict[str, Any]:
    """Run a gap analysis on a completed audit."""
    try:
        # We need to look up the standard from the audit first
        runner = _get_runner()
        progress = runner.get_audit_progress(audit_id)
        standard = progress["standard"]
        report = run_gap_analysis(standard=standard, audit_id=audit_id)
    except AuditError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return report.to_dict()
