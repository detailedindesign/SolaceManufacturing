"""Bridge between supplier domain events and SolaceSentry observations.

Converts supplier scores and SCAR records into the standardised observation
payload format consumed by SolaceSentry for unified manufacturing monitoring.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from solace_manufacturing.core.schemas import SupplierScoreResult
    from solace_manufacturing.supplier.schemas import SCARDetail

# ---------------------------------------------------------------------------
# Severity mappings
# ---------------------------------------------------------------------------

# Map supplier score grades to SolaceSentry severity levels
_GRADE_SEVERITY: dict[str, str] = {
    "A": "info",
    "B": "info",
    "C": "warning",
    "D": "error",
    "F": "critical",
}

# Map SCAR severity to SolaceSentry severity levels
_SCAR_SEVERITY: dict[str, str] = {
    "minor": "warning",
    "major": "error",
    "critical": "critical",
}

# Map SCAR status to an urgency indicator
_SCAR_STATUS_URGENCY: dict[str, str] = {
    "initiated": "high",
    "team_formed": "high",
    "containment": "medium",
    "root_cause": "medium",
    "corrective_action": "medium",
    "verification": "low",
    "preventive_action": "low",
    "closed": "none",
}


def supplier_score_to_observation(score_result: SupplierScoreResult) -> dict[str, Any]:
    """Convert a supplier score result into a SolaceSentry observation payload.

    The observation includes the overall score, individual dimension scores,
    the letter grade, and a severity level derived from the grade.

    Parameters
    ----------
    score_result:
        The computed supplier scorecard result.

    Returns
    -------
    dict[str, Any]
        A dict[str, Any]ionary conforming to the SolaceSentry observation format.
    """
    severity = _GRADE_SEVERITY.get(score_result.grade, "warning")

    return {
        "source": "solace_manufacturing",
        "source_module": "supplier.scoring",
        "data_type": "supplier_score",
        "severity": severity,
        "data": {
            "supplier_id": score_result.supplier_id,
            "supplier_name": score_result.supplier_name,
            "period": score_result.period,
            "quality_score": score_result.quality_score,
            "delivery_score": score_result.delivery_score,
            "cost_score": score_result.cost_score,
            "responsiveness_score": score_result.responsiveness_score,
            "overall_score": score_result.overall_score,
            "grade": score_result.grade,
        },
        "metadata": {
            "observation_type": "supplier_scorecard",
            "requires_action": score_result.grade in ("D", "F"),
            "auto_escalate": score_result.grade == "F",
        },
    }


def scar_to_observation(scar_detail: SCARDetail) -> dict[str, Any]:
    """Convert a SCAR detail into a SolaceSentry observation payload.

    The observation captures the SCAR's current state, severity, and
    whether it is overdue.

    Parameters
    ----------
    scar_detail:
        The SCAR record to convert.

    Returns
    -------
    dict[str, Any]
        A dict[str, Any]ionary conforming to the SolaceSentry observation format.
    """
    severity = _SCAR_SEVERITY.get(scar_detail.severity, "warning")
    urgency = _SCAR_STATUS_URGENCY.get(scar_detail.status, "medium")

    # Determine if the SCAR is overdue
    is_overdue = False
    if scar_detail.due_date is not None and scar_detail.closed_at is None:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        # Handle timezone-naive due_date by treating it as UTC
        due = scar_detail.due_date
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        is_overdue = now > due

    # Escalate severity if overdue
    if is_overdue and severity != "critical":
        severity = "critical" if scar_detail.severity == "major" else "error"

    return {
        "source": "solace_manufacturing",
        "source_module": "supplier.scar",
        "data_type": "scar",
        "severity": severity,
        "data": {
            "scar_id": scar_detail.id,
            "supplier_id": scar_detail.supplier_id,
            "title": scar_detail.title,
            "description": scar_detail.description,
            "severity": scar_detail.severity,
            "status": scar_detail.status,
            "initiated_by": scar_detail.initiated_by,
            "created_at": scar_detail.created_at.isoformat(),
            "due_date": scar_detail.due_date.isoformat() if scar_detail.due_date else None,
            "closed_at": scar_detail.closed_at.isoformat() if scar_detail.closed_at else None,
            "is_overdue": is_overdue,
        },
        "metadata": {
            "observation_type": "scar_event",
            "urgency": urgency,
            "requires_action": scar_detail.status != "closed",
            "auto_escalate": is_overdue or scar_detail.severity == "critical",
            "workflow_step": scar_detail.status,
        },
    }
