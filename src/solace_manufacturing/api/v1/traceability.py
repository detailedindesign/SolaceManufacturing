"""Traceability (Lots) API routes for v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from solace_manufacturing.api.v1.schemas import PaginatedResponse
from solace_manufacturing.core.schemas import (
    LotCreate,  # noqa: TC001 - needed at runtime by FastAPI
)
from solace_manufacturing.traceability.genealogy import LotGenealogy
from solace_manufacturing.traceability.recall import simulate_recall
from solace_manufacturing.traceability.schemas import LotDetail, TransformationDetail
from solace_manufacturing.traceability.service import TraceabilityService

router = APIRouter(prefix="/lots", tags=["traceability"])


def _get_service() -> TraceabilityService:
    return TraceabilityService()


def _get_genealogy() -> LotGenealogy:
    return LotGenealogy()


# -----------------------------------------------------------------------
# Request schemas
# -----------------------------------------------------------------------


class StatusUpdateRequest(BaseModel):
    """Request body for updating a lot's status."""

    status: str


class TransformationRequest(BaseModel):
    """Request body for recording a lot transformation."""

    input_lot_ids: list[str]
    output_lot_id: str
    process_name: str
    operator: str = ""


# -----------------------------------------------------------------------
# GET /lots — List lots
# -----------------------------------------------------------------------


@router.get("", response_model=PaginatedResponse[LotDetail])
def list_lots(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    status: str | None = Query(None),
    part_number: str | None = Query(None),
) -> PaginatedResponse[LotDetail]:
    """List lots with optional filters and pagination."""
    svc = _get_service()
    offset = (page - 1) * per_page
    try:
        items = svc.list_lots(
            status_filter=status,
            part_number_filter=part_number,
            limit=per_page,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Total count
    try:
        all_items = svc.list_lots(
            status_filter=status,
            part_number_filter=part_number,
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
# POST /lots — Create lot
# -----------------------------------------------------------------------


@router.post("", response_model=LotDetail, status_code=201)
def create_lot(body: LotCreate) -> LotDetail:
    """Create a new material lot."""
    svc = _get_service()
    try:
        detail = svc.create_lot(
            lot_number=body.lot_number,
            part_number=body.part_number,
            quantity=body.quantity,
            unit=body.unit,
            supplier_id=body.supplier_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return detail


# -----------------------------------------------------------------------
# GET /lots/{lot_id} — Get lot detail
# -----------------------------------------------------------------------


@router.get("/{lot_id}", response_model=LotDetail)
def get_lot(lot_id: str) -> LotDetail:
    """Retrieve a single lot by ID."""
    svc = _get_service()
    try:
        detail = svc.get_lot(lot_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return detail


# -----------------------------------------------------------------------
# PUT /lots/{lot_id}/status — Update lot status
# -----------------------------------------------------------------------


@router.put("/{lot_id}/status", response_model=LotDetail)
def update_lot_status(lot_id: str, body: StatusUpdateRequest) -> LotDetail:
    """Update the status of an existing lot."""
    svc = _get_service()
    try:
        detail = svc.update_lot_status(lot_id, body.status)
    except ValueError as exc:
        error_msg = str(exc)
        if "not found" in error_msg:
            raise HTTPException(status_code=404, detail=error_msg) from exc
        raise HTTPException(status_code=422, detail=error_msg) from exc
    return detail


# -----------------------------------------------------------------------
# POST /lots/transformations — Record transformation
# -----------------------------------------------------------------------


@router.post("/transformations", response_model=TransformationDetail, status_code=201)
def record_transformation(body: TransformationRequest) -> TransformationDetail:
    """Record a lot transformation (inputs consumed to produce an output)."""
    genealogy = _get_genealogy()
    try:
        detail = genealogy.record_transformation(
            input_lot_ids=body.input_lot_ids,
            output_lot_id=body.output_lot_id,
            process_name=body.process_name,
            operator=body.operator,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return detail


# -----------------------------------------------------------------------
# GET /lots/{lot_id}/trace — Trace lot
# -----------------------------------------------------------------------


@router.get("/{lot_id}/trace")
def trace_lot(
    lot_id: str,
    direction: str = Query("forward", pattern="^(forward|backward)$"),
    max_depth: int = Query(10, ge=1, le=50),
) -> dict[str, Any]:
    """Trace lot lineage in the specified direction."""
    genealogy = _get_genealogy()
    try:
        if direction == "forward":
            result = genealogy.trace_forward(lot_id, max_depth=max_depth)
        else:
            result = genealogy.trace_backward(lot_id, max_depth=max_depth)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return result.model_dump()


# -----------------------------------------------------------------------
# POST /lots/{lot_id}/recall-simulation — Simulate recall
# -----------------------------------------------------------------------


@router.post("/{lot_id}/recall-simulation")
def recall_simulation(lot_id: str) -> dict[str, Any]:
    """Simulate a product recall starting from a suspect lot."""
    try:
        report = simulate_recall(lot_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return report.model_dump()
