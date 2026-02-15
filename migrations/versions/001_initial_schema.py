"""Initial schema — all 15 tables.

Revision ID: 001
Revises:
Create Date: 2026-02-14

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Inspections ---
    op.create_table(
        "inspections",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "type",
            sa.Enum("incoming", "in_process", "final", name="inspection_type"),
            nullable=False,
        ),
        sa.Column("part_number", sa.String(100), nullable=False),
        sa.Column("lot_id", sa.String(100), nullable=True),
        sa.Column("inspector", sa.String(100), nullable=False, server_default=""),
        sa.Column(
            "status",
            sa.Enum("open", "submitted", "accepted", "rejected", name="inspection_status"),
            nullable=False,
            server_default="open",
        ),
        sa.Column("verdict", sa.String(20), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sentry_observation_id", sa.String(100), nullable=True),
    )

    # --- Measurements ---
    op.create_table(
        "measurements",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("inspection_id", sa.String(32), sa.ForeignKey("inspections.id"), nullable=False),
        sa.Column("characteristic", sa.String(200), nullable=False),
        sa.Column("nominal", sa.Float(), nullable=False),
        sa.Column("tolerance_upper", sa.Float(), nullable=False),
        sa.Column("tolerance_lower", sa.Float(), nullable=False),
        sa.Column("actual", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False, server_default="mm"),
        sa.Column("in_spec", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- SPC Datasets ---
    op.create_table(
        "spc_datasets",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("part_number", sa.String(100), nullable=False),
        sa.Column("characteristic", sa.String(200), nullable=False),
        sa.Column("chart_type", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- SPC Datapoints ---
    op.create_table(
        "spc_datapoints",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("dataset_id", sa.String(32), sa.ForeignKey("spc_datasets.id"), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("subgroup_id", sa.Integer(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Suppliers ---
    op.create_table(
        "suppliers",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("code", sa.String(50), nullable=False, unique=True),
        sa.Column("contact_name", sa.String(200), nullable=False, server_default=""),
        sa.Column("contact_email", sa.String(200), nullable=False, server_default=""),
        sa.Column("category", sa.String(100), nullable=False, server_default=""),
        sa.Column(
            "status",
            sa.Enum("active", "probation", "suspended", "disqualified", name="supplier_status"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Supplier Scores ---
    op.create_table(
        "supplier_scores",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("supplier_id", sa.String(32), sa.ForeignKey("suppliers.id"), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("delivery_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("cost_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column(
            "responsiveness_score", sa.Float(), nullable=False, server_default=sa.text("0.0")
        ),
        sa.Column("overall_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- SCARs ---
    op.create_table(
        "scars",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("supplier_id", sa.String(32), sa.ForeignKey("suppliers.id"), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "severity",
            sa.Enum("minor", "major", "critical", name="scar_severity"),
            nullable=False,
            server_default="major",
        ),
        sa.Column(
            "status",
            sa.Enum(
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
            server_default="initiated",
        ),
        sa.Column("initiated_by", sa.String(100), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sentry_observation_id", sa.String(100), nullable=True),
    )

    # --- SCAR Steps ---
    op.create_table(
        "scar_steps",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("scar_id", sa.String(32), sa.ForeignKey("scars.id"), nullable=False),
        sa.Column("step_name", sa.String(50), nullable=False),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("evidence_path", sa.String(500), nullable=True),
        sa.Column("completed_by", sa.String(100), nullable=False, server_default=""),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Lots ---
    op.create_table(
        "lots",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("lot_number", sa.String(100), nullable=False, unique=True),
        sa.Column("part_number", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("unit", sa.String(20), nullable=False, server_default="pcs"),
        sa.Column("supplier_id", sa.String(32), sa.ForeignKey("suppliers.id"), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "received", "in_process", "finished", "shipped", "quarantined", name="lot_status"
            ),
            nullable=False,
            server_default="received",
        ),
    )

    # --- Lot Transformations ---
    op.create_table(
        "lot_transformations",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("output_lot_id", sa.String(32), sa.ForeignKey("lots.id"), nullable=False),
        sa.Column("process_name", sa.String(200), nullable=False),
        sa.Column("operator", sa.String(100), nullable=False, server_default=""),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Lot Transformation Inputs ---
    op.create_table(
        "lot_transformation_inputs",
        sa.Column(
            "transformation_id",
            sa.String(32),
            sa.ForeignKey("lot_transformations.id"),
            primary_key=True,
        ),
        sa.Column(
            "input_lot_id", sa.String(32), sa.ForeignKey("lots.id"), primary_key=True
        ),
    )

    # --- Compliance Audits ---
    op.create_table(
        "compliance_audits",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("standard", sa.String(20), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False, server_default=""),
        sa.Column("auditor", sa.String(100), nullable=False),
        sa.Column(
            "status",
            sa.Enum("in_progress", "completed", name="audit_status"),
            nullable=False,
            server_default="in_progress",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Compliance Findings ---
    op.create_table(
        "compliance_findings",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column(
            "audit_id", sa.String(32), sa.ForeignKey("compliance_audits.id"), nullable=False
        ),
        sa.Column("clause", sa.String(20), nullable=False),
        sa.Column(
            "status",
            sa.Enum("conforming", "observation", "minor_nc", "major_nc", name="finding_status"),
            nullable=False,
        ),
        sa.Column("evidence", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Translations ---
    op.create_table(
        "translations",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("source_text", sa.Text(), nullable=False),
        sa.Column("target_text", sa.Text(), nullable=False),
        sa.Column("source_lang", sa.String(10), nullable=False),
        sa.Column("target_lang", sa.String(10), nullable=False),
        sa.Column("engine_used", sa.String(50), nullable=False),
        sa.Column("document_type", sa.String(50), nullable=False, server_default="freeform"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )

    # --- Sentry Sync Log ---
    op.create_table(
        "sentry_sync_log",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.String(32), nullable=False),
        sa.Column("sentry_resource_type", sa.String(50), nullable=False),
        sa.Column("sentry_resource_id", sa.String(100), nullable=False),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="synced"),
    )


def downgrade() -> None:
    # Drop in reverse dependency order — children before parents.
    op.drop_table("sentry_sync_log")
    op.drop_table("translations")
    op.drop_table("compliance_findings")
    op.drop_table("compliance_audits")
    op.drop_table("lot_transformation_inputs")
    op.drop_table("lot_transformations")
    op.drop_table("lots")
    op.drop_table("scar_steps")
    op.drop_table("scars")
    op.drop_table("supplier_scores")
    op.drop_table("suppliers")
    op.drop_table("spc_datapoints")
    op.drop_table("spc_datasets")
    op.drop_table("measurements")
    op.drop_table("inspections")
