"""Supplier API routes for v1."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from solace_manufacturing.api.v1.schemas import PaginatedResponse
from solace_manufacturing.core.schemas import SCARCreate, SupplierCreate, SupplierScoreResult
from solace_manufacturing.supplier.scar import SCARWorkflow
from solace_manufacturing.supplier.schemas import SCARDetail, SupplierDetail
from solace_manufacturing.supplier.scoring import SupplierScorecard
from solace_manufacturing.supplier.service import SupplierService

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


def _get_service() -> SupplierService:
    return SupplierService()


def _get_scar_workflow() -> SCARWorkflow:
    return SCARWorkflow()


def _get_scorecard() -> SupplierScorecard:
    return SupplierScorecard()


# -----------------------------------------------------------------------
# Request schemas
# -----------------------------------------------------------------------


class StatusUpdateRequest(BaseModel):
    """Request body for updating a supplier's status."""

    status: str


# -----------------------------------------------------------------------
# GET /suppliers — List suppliers
# -----------------------------------------------------------------------


@router.get("", response_model=PaginatedResponse[SupplierDetail])
def list_suppliers(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    status: str | None = Query(None),
    category: str | None = Query(None),
) -> PaginatedResponse[SupplierDetail]:
    """List suppliers with optional filters and pagination."""
    svc = _get_service()
    offset = (page - 1) * per_page
    try:
        items = svc.list_suppliers(
            status_filter=status,
            limit=per_page,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Total count
    try:
        all_items = svc.list_suppliers(
            status_filter=status,
            limit=10000,
            offset=0,
        )
        total = len(all_items)
    except ValueError:
        total = len(items)

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
    )


# -----------------------------------------------------------------------
# POST /suppliers — Create supplier
# -----------------------------------------------------------------------


@router.post("", response_model=SupplierDetail, status_code=201)
def create_supplier(body: SupplierCreate) -> SupplierDetail:
    """Create a new supplier record."""
    svc = _get_service()
    try:
        detail = svc.create_supplier(
            name=body.name,
            code=body.code,
            contact_name=body.contact_name,
            contact_email=body.contact_email,
            category=body.category,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return detail


# -----------------------------------------------------------------------
# GET /suppliers/{supplier_id} — Get supplier detail
# -----------------------------------------------------------------------


@router.get("/{supplier_id}", response_model=SupplierDetail)
def get_supplier(supplier_id: str) -> SupplierDetail:
    """Retrieve a single supplier by ID."""
    svc = _get_service()
    try:
        detail = svc.get_supplier(supplier_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return detail


# -----------------------------------------------------------------------
# PUT /suppliers/{supplier_id}/status — Update supplier status
# -----------------------------------------------------------------------


@router.put("/{supplier_id}/status", response_model=SupplierDetail)
def update_supplier_status(
    supplier_id: str,
    body: StatusUpdateRequest,
) -> SupplierDetail:
    """Update the status of an existing supplier."""
    svc = _get_service()
    try:
        detail = svc.update_status(supplier_id, body.status)
    except ValueError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return detail


# -----------------------------------------------------------------------
# GET /suppliers/{supplier_id}/scores — Get score history
# -----------------------------------------------------------------------


@router.get(
    "/{supplier_id}/scores",
    response_model=list[SupplierScoreResult],
)
def get_score_history(
    supplier_id: str,
    periods: int = Query(12, ge=1, le=100),
) -> list[SupplierScoreResult]:
    """Get the score history for a supplier."""
    scorecard = _get_scorecard()
    try:
        results = scorecard.get_score_history(supplier_id, periods=periods)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return results


# -----------------------------------------------------------------------
# POST /suppliers/{supplier_id}/scars — Create SCAR
# -----------------------------------------------------------------------


@router.post(
    "/{supplier_id}/scars",
    response_model=SCARDetail,
    status_code=201,
)
def create_scar(supplier_id: str, body: SCARCreate) -> SCARDetail:
    """Create a new SCAR (Supplier Corrective Action Request) for a supplier."""
    workflow = _get_scar_workflow()
    try:
        detail = workflow.create_scar(
            supplier_id=supplier_id,
            title=body.title,
            description=body.description,
            severity=body.severity,
            initiated_by=body.initiated_by,
            due_date=body.due_date,
        )
    except ValueError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return detail


# -----------------------------------------------------------------------
# GET /suppliers/{supplier_id}/scars — List SCARs for supplier
# -----------------------------------------------------------------------


@router.get(
    "/{supplier_id}/scars",
    response_model=list[SCARDetail],
)
def list_scars(supplier_id: str) -> list[SCARDetail]:
    """List all SCARs for a given supplier."""
    workflow = _get_scar_workflow()
    try:
        details = workflow.list_scars(supplier_id=supplier_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return details
