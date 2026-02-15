"""SQLAlchemy ORM models for all domain entities."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# Inspection models
# ---------------------------------------------------------------------------


class Inspection(Base):
    __tablename__ = "inspections"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    type: Mapped[str] = mapped_column(
        Enum("incoming", "in_process", "final", name="inspection_type"), nullable=False
    )
    part_number: Mapped[str] = mapped_column(String(100), nullable=False)
    lot_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    inspector: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    status: Mapped[str] = mapped_column(
        Enum("open", "submitted", "accepted", "rejected", name="inspection_status"),
        nullable=False,
        default="open",
    )
    verdict: Mapped[str | None] = mapped_column(String(20), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sentry_observation_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    measurements: Mapped[list[Measurement]] = relationship(
        back_populates="inspection", cascade="all, delete-orphan"
    )


class Measurement(Base):
    __tablename__ = "measurements"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    inspection_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("inspections.id"), nullable=False
    )
    characteristic: Mapped[str] = mapped_column(String(200), nullable=False)
    nominal: Mapped[float] = mapped_column(Float, nullable=False)
    tolerance_upper: Mapped[float] = mapped_column(Float, nullable=False)
    tolerance_lower: Mapped[float] = mapped_column(Float, nullable=False)
    actual: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="mm")
    in_spec: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    inspection: Mapped[Inspection] = relationship(back_populates="measurements")


# ---------------------------------------------------------------------------
# SPC models
# ---------------------------------------------------------------------------


class SPCDataset(Base):
    __tablename__ = "spc_datasets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    part_number: Mapped[str] = mapped_column(String(100), nullable=False)
    characteristic: Mapped[str] = mapped_column(String(200), nullable=False)
    chart_type: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    datapoints: Mapped[list[SPCDatapoint]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class SPCDatapoint(Base):
    __tablename__ = "spc_datapoints"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    dataset_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("spc_datasets.id"), nullable=False
    )
    value: Mapped[float] = mapped_column(Float, nullable=False)
    subgroup_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    dataset: Mapped[SPCDataset] = relationship(back_populates="datapoints")


# ---------------------------------------------------------------------------
# Supplier models
# ---------------------------------------------------------------------------


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    contact_email: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    status: Mapped[str] = mapped_column(
        Enum("active", "probation", "suspended", "disqualified", name="supplier_status"),
        nullable=False,
        default="active",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    scores: Mapped[list[SupplierScore]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )
    scars: Mapped[list[SCAR]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
    )


class SupplierScore(Base):
    __tablename__ = "supplier_scores"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    supplier_id: Mapped[str] = mapped_column(String(32), ForeignKey("suppliers.id"), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    delivery_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    cost_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    responsiveness_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    supplier: Mapped[Supplier] = relationship(back_populates="scores")


class SCAR(Base):
    __tablename__ = "scars"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    supplier_id: Mapped[str] = mapped_column(String(32), ForeignKey("suppliers.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    severity: Mapped[str] = mapped_column(
        Enum("minor", "major", "critical", name="scar_severity"),
        nullable=False,
        default="major",
    )
    status: Mapped[str] = mapped_column(
        Enum(
            "initiated",
            "team_formed",
            "containment",
            "root_cause",
            "corrective_action",
            "verification",
            "preventive_action",
            "closed",
            name="scar_status",
        ),
        nullable=False,
        default="initiated",
    )
    initiated_by: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sentry_observation_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    supplier: Mapped[Supplier] = relationship(back_populates="scars")
    steps: Mapped[list[SCARStep]] = relationship(
        back_populates="scar", cascade="all, delete-orphan"
    )


class SCARStep(Base):
    __tablename__ = "scar_steps"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    scar_id: Mapped[str] = mapped_column(String(32), ForeignKey("scars.id"), nullable=False)
    step_name: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    completed_by: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    scar: Mapped[SCAR] = relationship(back_populates="steps")


# ---------------------------------------------------------------------------
# Traceability models
# ---------------------------------------------------------------------------


class Lot(Base):
    __tablename__ = "lots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    lot_number: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    part_number: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="pcs")
    supplier_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("suppliers.id"), nullable=True
    )
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    status: Mapped[str] = mapped_column(
        Enum("received", "in_process", "finished", "shipped", "quarantined", name="lot_status"),
        nullable=False,
        default="received",
    )


class LotTransformation(Base):
    __tablename__ = "lot_transformations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    output_lot_id: Mapped[str] = mapped_column(String(32), ForeignKey("lots.id"), nullable=False)
    process_name: Mapped[str] = mapped_column(String(200), nullable=False)
    operator: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class LotTransformationInput(Base):
    __tablename__ = "lot_transformation_inputs"

    transformation_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("lot_transformations.id"), primary_key=True
    )
    input_lot_id: Mapped[str] = mapped_column(String(32), ForeignKey("lots.id"), primary_key=True)


# ---------------------------------------------------------------------------
# Compliance models
# ---------------------------------------------------------------------------


class ComplianceAudit(Base):
    __tablename__ = "compliance_audits"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    standard: Mapped[str] = mapped_column(String(20), nullable=False)
    scope: Mapped[str] = mapped_column(Text, nullable=False, default="")
    auditor: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("in_progress", "completed", name="audit_status"),
        nullable=False,
        default="in_progress",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    findings: Mapped[list[ComplianceFinding]] = relationship(
        back_populates="audit", cascade="all, delete-orphan"
    )


class ComplianceFinding(Base):
    __tablename__ = "compliance_findings"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    audit_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("compliance_audits.id"), nullable=False
    )
    clause: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("conforming", "observation", "minor_nc", "major_nc", name="finding_status"),
        nullable=False,
    )
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    audit: Mapped[ComplianceAudit] = relationship(back_populates="findings")


# ---------------------------------------------------------------------------
# Translation models
# ---------------------------------------------------------------------------


class Translation(Base):
    __tablename__ = "translations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    target_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_lang: Mapped[str] = mapped_column(String(10), nullable=False)
    target_lang: Mapped[str] = mapped_column(String(10), nullable=False)
    engine_used: Mapped[str] = mapped_column(String(50), nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), nullable=False, default="freeform")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---------------------------------------------------------------------------
# Sentry sync log
# ---------------------------------------------------------------------------


class SentrySyncLog(Base):
    __tablename__ = "sentry_sync_log"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_new_id)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(32), nullable=False)
    sentry_resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    sentry_resource_id: Mapped[str] = mapped_column(String(100), nullable=False)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="synced")
