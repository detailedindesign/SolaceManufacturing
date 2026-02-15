"""Pydantic schemas specific to the supplier module."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - needed at runtime by Pydantic

from pydantic import BaseModel


class SupplierDetail(BaseModel):
    """Full representation of a supplier record."""

    id: str
    name: str
    code: str
    contact_name: str
    contact_email: str
    category: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SCARDetail(BaseModel):
    """Full representation of a SCAR record."""

    id: str
    supplier_id: str
    title: str
    description: str
    severity: str
    status: str
    initiated_by: str
    created_at: datetime
    due_date: datetime | None
    closed_at: datetime | None

    model_config = {"from_attributes": True}


class SCARTransition(BaseModel):
    """Captures a single state transition within a SCAR workflow."""

    scar_id: str
    from_status: str
    to_status: str
    step_content: str
    evidence_path: str | None = None
    completed_by: str


class ScorecardWeights(BaseModel):
    """Configurable weights for the supplier scorecard dimensions."""

    quality: float = 0.40
    delivery: float = 0.25
    cost: float = 0.20
    responsiveness: float = 0.15
