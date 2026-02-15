"""Inspection API routes for v1."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from solace_manufacturing.api.v1.schemas import PaginatedResponse
from solace_manufacturing.core.schemas import (
    InspectionCreate,
    InspectionRecord,
    InspectionVerdict,
    MeasurementInput,
    MeasurementResult,
    SamplingPlan,
)
from solace_manufacturing.inspection.sampling import get_sampling_plan
from solace_manufacturing.inspection.service import InspectionService

router = APIRouter(prefix="/inspections", tags=["inspections"])


def _get_service() -> InspectionService:
    return InspectionService()


# -----------------------------------------------------------------------
# GET /inspections — List inspections
# -----------------------------------------------------------------------


@router.get("", response_model=PaginatedResponse[InspectionRecord])
def list_inspections(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    status: str | None = Query(None),
    type: str | None = Query(None),
) -> PaginatedResponse[InspectionRecord]:
    """List inspections with optional filters and pagination."""
    svc = _get_service()
    offset = (page - 1) * per_page
    try:
        items = svc.list_inspections(
            type_filter=type,
            status_filter=status,
            limit=per_page,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # For total count, we do a separate unpaiginated query
    try:
        all_items = svc.list_inspections(
            type_filter=type,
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
# POST /inspections — Create inspection
# -----------------------------------------------------------------------


@router.post("", response_model=InspectionRecord, status_code=201)
def create_inspection(body: InspectionCreate) -> InspectionRecord:
    """Create a new inspection record."""
    svc = _get_service()
    try:
        record = svc.create_inspection(
            type=body.type,
            part_number=body.part_number,
            lot_id=body.lot_id,
            inspector=body.inspector,
            notes=body.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return record


# -----------------------------------------------------------------------
# GET /inspections/sampling-plan — AQL sampling plan
# -----------------------------------------------------------------------


@router.get("/sampling-plan", response_model=SamplingPlan)
def sampling_plan(
    lot_size: int = Query(..., ge=2),
    aql: float = Query(...),
    level: str = Query("II"),
) -> SamplingPlan:
    """Calculate an AQL sampling plan per ANSI/ASQ Z1.4."""
    try:
        plan = get_sampling_plan(
            lot_size=lot_size,
            aql=aql,
            inspection_level=level,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return plan


# -----------------------------------------------------------------------
# GET /inspections/{inspection_id} — Get single inspection
# -----------------------------------------------------------------------


@router.get("/{inspection_id}", response_model=InspectionRecord)
def get_inspection(inspection_id: str) -> InspectionRecord:
    """Retrieve a single inspection by ID."""
    svc = _get_service()
    try:
        record = svc.get_inspection(inspection_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return record


# -----------------------------------------------------------------------
# POST /inspections/{inspection_id}/measurements — Add measurement
# -----------------------------------------------------------------------


@router.post(
    "/{inspection_id}/measurements",
    response_model=MeasurementResult,
    status_code=201,
)
def add_measurement(
    inspection_id: str,
    body: MeasurementInput,
) -> MeasurementResult:
    """Add a measurement to an open inspection."""
    svc = _get_service()
    try:
        result = svc.record_measurement(
            inspection_id=inspection_id,
            characteristic=body.characteristic,
            nominal=body.nominal,
            tolerance_upper=body.tolerance_upper,
            tolerance_lower=body.tolerance_lower,
            actual=body.actual,
            unit=body.unit,
        )
    except ValueError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return result


# -----------------------------------------------------------------------
# POST /inspections/{inspection_id}/submit — Submit inspection
# -----------------------------------------------------------------------


@router.post("/{inspection_id}/submit", response_model=InspectionVerdict)
def submit_inspection(inspection_id: str) -> InspectionVerdict:
    """Submit an open inspection and compute the verdict."""
    svc = _get_service()
    try:
        verdict = svc.submit_inspection(inspection_id)
    except ValueError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return verdict
