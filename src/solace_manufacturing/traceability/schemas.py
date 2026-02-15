"""Pydantic schemas for the traceability module."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - needed at runtime by Pydantic
from typing import Literal

from pydantic import BaseModel


class LotDetail(BaseModel):
    """Schema representing a material lot with its current state."""

    id: str
    lot_number: str
    part_number: str
    quantity: float
    unit: str
    supplier_id: str | None
    received_at: datetime
    status: str
    model_config = {"from_attributes": True}


class TransformationDetail(BaseModel):
    """Schema representing a recorded transformation between lots."""

    id: str
    output_lot_id: str
    input_lot_ids: list[str]
    process_name: str
    operator: str
    timestamp: datetime


class TraceNode(BaseModel):
    """A single node in a traceability tree.

    Each node represents a lot that is connected to the origin lot
    through one or more transformations.  ``children`` allows the
    tree structure to be represented recursively.
    """

    lot_id: str
    lot_number: str
    part_number: str
    depth: int
    direction: Literal["forward", "backward"]
    process: str | None = None
    timestamp: datetime | None = None
    children: list[TraceNode] = []


class TraceResult(BaseModel):
    """Complete result of a forward or backward trace from an origin lot."""

    origin_lot_id: str
    origin_lot_number: str
    direction: Literal["forward", "backward"]
    nodes: list[TraceNode]
    total_lots_affected: int


class RecallReport(BaseModel):
    """Result of a simulated recall starting from a suspect lot."""

    affected_lots: list[str]
    affected_part_numbers: list[str]
    trace_tree: TraceResult
    severity_assessment: str
