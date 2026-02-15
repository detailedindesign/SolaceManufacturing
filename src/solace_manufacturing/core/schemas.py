"""Shared Pydantic schemas used across domain modules."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - needed at runtime by Pydantic
from typing import Any, Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Inspection schemas
# ---------------------------------------------------------------------------


class MeasurementInput(BaseModel):
    characteristic: str
    nominal: float
    tolerance_upper: float
    tolerance_lower: float
    actual: float
    unit: str = "mm"


class MeasurementResult(BaseModel):
    id: str
    characteristic: str
    nominal: float
    tolerance_upper: float
    tolerance_lower: float
    actual: float
    unit: str
    in_spec: bool
    deviation: float
    deviation_pct: float


class InspectionCreate(BaseModel):
    type: Literal["incoming", "in_process", "final"]
    part_number: str
    lot_id: str | None = None
    inspector: str = ""
    notes: str = ""


class InspectionRecord(BaseModel):
    id: str
    type: str
    part_number: str
    lot_id: str | None
    inspector: str
    status: str
    verdict: str | None
    notes: str
    measurements: list[MeasurementResult]
    created_at: datetime
    completed_at: datetime | None
    sentry_observation_id: str | None

    model_config = {"from_attributes": True}


class InspectionVerdict(BaseModel):
    inspection_id: str
    verdict: Literal["accept", "reject", "conditional"]
    total_measurements: int
    in_spec_count: int
    out_of_spec_count: int
    worst_deviation_pct: float
    worst_characteristic: str


class SamplingPlan(BaseModel):
    lot_size: int
    aql: float
    inspection_level: str
    sample_size_code: str
    sample_size: int
    accept_number: int
    reject_number: int


# ---------------------------------------------------------------------------
# SPC schemas
# ---------------------------------------------------------------------------


class ControlLimits(BaseModel):
    ucl: float  # Upper Control Limit
    cl: float  # Center Line
    lcl: float  # Lower Control Limit
    ucl_r: float | None = None  # For range charts
    cl_r: float | None = None
    lcl_r: float | None = None


class RuleViolation(BaseModel):
    rule_name: str
    rule_description: str
    points: list[int]  # Indices of violating points
    severity: Literal["warn", "violation"]


class CapabilityResult(BaseModel):
    cp: float
    cpk: float
    pp: float | None = None
    ppk: float | None = None
    usl: float
    lsl: float
    mean: float
    std_within: float
    std_overall: float | None = None
    assessment: str  # "capable", "marginal", "not_capable"


# ---------------------------------------------------------------------------
# Supplier schemas
# ---------------------------------------------------------------------------


class SupplierCreate(BaseModel):
    name: str
    code: str
    contact_name: str = ""
    contact_email: str = ""
    category: str = ""


class SupplierScoreResult(BaseModel):
    supplier_id: str
    supplier_name: str
    period: str
    quality_score: float
    delivery_score: float
    cost_score: float
    responsiveness_score: float
    overall_score: float
    grade: Literal["A", "B", "C", "D", "F"]


class SCARCreate(BaseModel):
    supplier_id: str
    title: str
    description: str = ""
    severity: Literal["minor", "major", "critical"] = "major"
    initiated_by: str = ""
    due_date: datetime | None = None


# ---------------------------------------------------------------------------
# Traceability schemas
# ---------------------------------------------------------------------------


class LotCreate(BaseModel):
    lot_number: str
    part_number: str
    quantity: float = 0.0
    unit: str = "pcs"
    supplier_id: str | None = None


class TraceNode(BaseModel):
    lot_id: str
    lot_number: str
    part_number: str
    depth: int
    direction: Literal["forward", "backward"]
    process: str | None = None
    timestamp: datetime | None = None


# ---------------------------------------------------------------------------
# SolaceSentry bridge schemas
# ---------------------------------------------------------------------------


class SentryObservationPayload(BaseModel):
    """Payload format for sending manufacturing data to SolaceSentry."""

    source: str = "solace_manufacturing"
    source_module: str
    data_type: str
    data: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)
