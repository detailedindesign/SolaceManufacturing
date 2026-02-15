"""Pydantic v2 models for SolaceSentry REST API request and response payloads.

Every model uses ``model_config = ConfigDict(populate_by_name=True)`` so that
fields can be set by either their Python attribute name **or** the JSON alias
returned by the API.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - needed at runtime by Pydantic
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------


class Project(BaseModel):
    """Represents a SolaceSentry project."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    domain: str
    risk_tier: str = Field(alias="risk_tier")
    mode: str
    created_ts: datetime = Field(alias="created_ts")


class ProjectCreate(BaseModel):
    """Payload for creating a new project."""

    model_config = ConfigDict(populate_by_name=True)

    name: str
    domain: str
    risk_tier: str = Field(alias="risk_tier")
    strictness: str | None = None
    logging_level: str | None = Field(default=None, alias="logging_level")


# ---------------------------------------------------------------------------
# Observations
# ---------------------------------------------------------------------------


class Observation(BaseModel):
    """A single observation ingested by SolaceSentry."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    project_id: str = Field(alias="project_id")
    payload: dict[str, Any]
    source: str
    observed_ts: datetime = Field(alias="observed_ts")
    received_ts: datetime = Field(alias="received_ts")
    digest_hash: str = Field(alias="digest_hash")


class ObservationCreate(BaseModel):
    """Payload for submitting a new observation."""

    model_config = ConfigDict(populate_by_name=True)

    payload: dict[str, Any]
    source_type: str = Field(alias="source_type")
    source_id: str = Field(alias="source_id")
    observation_type: str = Field(alias="observation_type")


# ---------------------------------------------------------------------------
# Expectations
# ---------------------------------------------------------------------------


class Expectation(BaseModel):
    """A quality/compliance expectation attached to a project."""

    model_config = ConfigDict(populate_by_name=True)

    id: str
    project_id: str = Field(alias="project_id")
    name: str
    description: str | None = None
    severity: str
    evaluator_type: str = Field(alias="evaluator_type")
    evaluator_ref: str = Field(alias="evaluator_ref")
    parameters: dict[str, Any] = Field(default_factory=dict)
    protection_level: str = Field(alias="protection_level")
    enabled: bool = True


class ExpectationCreate(BaseModel):
    """Payload for creating a new expectation."""

    model_config = ConfigDict(populate_by_name=True)

    name: str
    severity: str
    evaluator_type: str = Field(alias="evaluator_type")
    evaluator_ref: str = Field(alias="evaluator_ref")
    parameters: dict[str, Any] = Field(default_factory=dict)
    protection_level: str = Field(alias="protection_level")
    observation_types: list[str] = Field(default_factory=list, alias="observation_types")
    domains: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Violations & Tribunal
# ---------------------------------------------------------------------------


class Violation(BaseModel):
    """A single expectation violation detected during inference."""

    model_config = ConfigDict(populate_by_name=True)

    expectation_id: str = Field(alias="expectation_id")
    expectation_name: str = Field(alias="expectation_name")
    severity: str
    violation_magnitude: float = Field(alias="violation_magnitude")
    message: str


class TribunalResult(BaseModel):
    """Outcome of the tribunal adjudication step."""

    model_config = ConfigDict(populate_by_name=True)

    classification: str
    response_mode: str = Field(alias="response_mode")
    verdict: str
    vetoed: bool = False
    reasons: list[str] = Field(default_factory=list)


class EvidenceWeight(BaseModel):
    """Weight assigned to a piece of evidence during inference."""

    model_config = ConfigDict(populate_by_name=True)

    expectation_id: str = Field(alias="expectation_id")
    raw_count: int = Field(alias="raw_count")
    effective_count: int = Field(alias="effective_count")
    weight: float
    staleness_days: float = Field(alias="staleness_days")
    protection_level: str = Field(alias="protection_level")


# ---------------------------------------------------------------------------
# Inference
# ---------------------------------------------------------------------------


class InferRequest(BaseModel):
    """Request payload for the inference endpoint."""

    model_config = ConfigDict(populate_by_name=True)

    observation_ids: list[str] = Field(alias="observation_ids")
    risk_tier_override: str | None = Field(default=None, alias="risk_tier_override")
    courtroom_mode: str | None = Field(default=None, alias="courtroom_mode")


class InferResponse(BaseModel):
    """Response returned by the inference endpoint."""

    model_config = ConfigDict(populate_by_name=True)

    record_id: str = Field(alias="record_id")
    project_id: str = Field(alias="project_id")
    risk_tier: str = Field(alias="risk_tier")
    classification: str
    response_mode: str = Field(alias="response_mode")
    violation_count: int = Field(alias="violation_count")
    violations: list[Violation] = Field(default_factory=list)
    max_violation: Violation | None = Field(default=None, alias="max_violation")
    tribunal: TribunalResult | None = None
    evidence_weights: list[EvidenceWeight] = Field(default_factory=list, alias="evidence_weights")
    narrative: str | None = None
    narrative_grounded: bool | None = Field(default=None, alias="narrative_grounded")
    created_ts: datetime = Field(alias="created_ts")


# ---------------------------------------------------------------------------
# Decision Records
# ---------------------------------------------------------------------------


class DecisionRecord(BaseModel):
    """A persisted decision record produced by an inference run."""

    model_config = ConfigDict(populate_by_name=True)

    record_id: str = Field(alias="record_id")
    record_seq: int = Field(alias="record_seq")
    classification: str
    response_mode: str = Field(alias="response_mode")
    domain_state: dict[str, Any] = Field(default_factory=dict, alias="domain_state")
    expectation_evaluation: dict[str, Any] = Field(
        default_factory=dict, alias="expectation_evaluation"
    )
    tribunal: TribunalResult | None = None
    narrative_validation: dict[str, Any] | None = Field(default=None, alias="narrative_validation")
    created_ts: datetime = Field(alias="created_ts")


# ---------------------------------------------------------------------------
# Interpret (Explainability)
# ---------------------------------------------------------------------------


class InterpretRequest(BaseModel):
    """Request payload for the interpret (explain) endpoint."""

    model_config = ConfigDict(populate_by_name=True)

    question: str
    record_id: str | None = Field(default=None, alias="record_id")
    session_id: str | None = Field(default=None, alias="session_id")
    context_payload: dict[str, Any] | None = Field(default=None, alias="context_payload")
    context_format: str | None = Field(default=None, alias="context_format")


class InterpretResponse(BaseModel):
    """Response returned by the interpret endpoint."""

    model_config = ConfigDict(populate_by_name=True)

    answer: str
    session_id: str = Field(alias="session_id")
    intent: str
    phase: str
    grounded: bool
    references: list[dict[str, Any]] = Field(default_factory=list)
    follow_up_suggestions: list[str] = Field(default_factory=list, alias="follow_up_suggestions")
