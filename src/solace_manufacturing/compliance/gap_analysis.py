"""Gap analysis reporting for compliance audits.

Analyses audit findings to produce a structured :class:`GapAnalysisReport`
highlighting non-conforming areas, computing an overall conformance
score, and generating prioritised corrective-action recommendations.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import desc

from solace_manufacturing.compliance.service import ComplianceService
from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import ComplianceAudit, ComplianceFinding

# Severity weights used for prioritisation (higher = more severe).
_SEVERITY_WEIGHT: dict[str, int] = {
    "major_nc": 3,
    "minor_nc": 2,
    "observation": 1,
    "conforming": 0,
}

# Human-friendly labels.
_STATUS_LABELS: dict[str, str] = {
    "major_nc": "Major Non-Conformity",
    "minor_nc": "Minor Non-Conformity",
    "observation": "Observation",
    "conforming": "Conforming",
}


@dataclass
class Gap:
    """A single identified gap from an audit finding."""

    clause: str
    title: str
    status: str
    severity_weight: int
    evidence: str = ""
    notes: str = ""

    @property
    def severity_label(self) -> str:
        return _STATUS_LABELS.get(self.status, self.status)


@dataclass
class PrioritisedAction:
    """An action item derived from a gap, sorted by severity."""

    clause: str
    title: str
    severity: str
    severity_weight: int
    recommendation: str


@dataclass
class GapAnalysisReport:
    """Complete gap analysis report for one audit."""

    audit_id: str
    standard: str
    auditor: str
    audit_date: str
    overall_score: float
    total_findings: int
    conforming_count: int
    gaps: list[Gap] = field(default_factory=list)
    prioritised_actions: list[PrioritisedAction] = field(default_factory=list)
    recommendations: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialise the report to a plain dict[str, Any]ionary."""
        return {
            "audit_id": self.audit_id,
            "standard": self.standard,
            "auditor": self.auditor,
            "audit_date": self.audit_date,
            "overall_score": self.overall_score,
            "total_findings": self.total_findings,
            "conforming_count": self.conforming_count,
            "gaps": [
                {
                    "clause": g.clause,
                    "title": g.title,
                    "status": g.status,
                    "severity_label": g.severity_label,
                    "evidence": g.evidence,
                    "notes": g.notes,
                }
                for g in self.gaps
            ],
            "prioritised_actions": [
                {
                    "clause": a.clause,
                    "title": a.title,
                    "severity": a.severity,
                    "recommendation": a.recommendation,
                }
                for a in self.prioritised_actions
            ],
            "recommendations": self.recommendations,
        }


# ---------------------------------------------------------------------------
# Recommendation templates keyed by top-level clause number.
# ---------------------------------------------------------------------------

_RECOMMENDATION_TEMPLATES: dict[str, str] = {
    "4": (
        "Review and update the organisational context analysis and QMS scope. "
        "Ensure interested-party requirements are documented and the process "
        "interaction map is current."
    ),
    "5": (
        "Strengthen leadership engagement by ensuring the quality policy is "
        "communicated effectively, management reviews include all required "
        "inputs, and roles/responsibilities are clearly documented."
    ),
    "6": (
        "Revisit the risk and opportunity register and ensure quality "
        "objectives are measurable, time-bound, and linked to specific "
        "action plans with assigned owners."
    ),
    "7": (
        "Address resource, competence, or documented-information gaps. "
        "Verify calibration records are current, training matrices are "
        "up to date, and the document control process is effective."
    ),
    "8": (
        "Strengthen operational controls including design verification, "
        "supplier management, production process validation, and "
        "nonconforming-output procedures. Review control plans and "
        "work instructions for completeness."
    ),
    "9": (
        "Improve performance-evaluation practices. Ensure internal audits "
        "cover the full QMS scope, customer-satisfaction data is analysed, "
        "and management reviews produce actionable outputs."
    ),
    "10": (
        "Enhance improvement processes by ensuring root-cause analysis is "
        "performed for all non-conformities, corrective actions are verified "
        "for effectiveness, and continual-improvement projects are tracked."
    ),
}


def _build_recommendation(clause: str, status: str) -> str:
    """Generate a recommendation string for a given clause and finding status."""
    top_clause = clause.split(".")[0]
    base = _RECOMMENDATION_TEMPLATES.get(
        top_clause,
        "Review the requirements for this clause and implement corrective actions.",
    )

    if status == "major_nc":
        prefix = f"MAJOR NC at clause {clause} -- Immediate corrective action required. "
    elif status == "minor_nc":
        prefix = (
            f"Minor NC at clause {clause} -- Corrective action required within "
            "the defined timeline. "
        )
    else:
        prefix = f"Observation at clause {clause} -- Consider as an opportunity for improvement. "

    return prefix + base


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def run_gap_analysis(
    standard: str,
    audit_id: str | None = None,
) -> GapAnalysisReport:
    """Run a gap analysis for the given standard and return a structured report.

    If *audit_id* is provided, that specific audit is analysed.
    Otherwise, the most recent completed audit for the standard is used.

    Args:
        standard: The standard name (``"iso9001"``, ``"as9100"``,
            ``"iatf16949"``).
        audit_id: Optional specific audit ID to analyse.

    Returns:
        A :class:`GapAnalysisReport` instance.

    Raises:
        ValueError: If no audit can be found for the standard.
    """
    service = ComplianceService()

    # Validate that the standard is known.
    service.get_standard(standard)

    standard_lower = standard.lower()

    with get_session() as session:
        if audit_id is not None:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                raise ValueError(f"Audit '{audit_id}' not found.")
        else:
            audit = (
                session.query(ComplianceAudit)
                .filter(ComplianceAudit.standard == standard_lower)
                .order_by(desc(ComplianceAudit.created_at))
                .first()
            )
            if audit is None:
                raise ValueError(
                    f"No audits found for standard '{standard}'. "
                    "Run an audit first or provide a specific audit_id."
                )

        findings: list[ComplianceFinding] = list(audit.findings)
        audit_id_resolved = audit.id
        auditor = audit.auditor
        audit_date = audit.created_at.isoformat()

    # Build clause-info cache for titles.
    clause_info_cache: dict[str, dict[str, Any] | None] = {}
    for f in findings:
        if f.clause not in clause_info_cache:
            clause_info_cache[f.clause] = service.get_clause_info(standard, f.clause)

    # Calculate overall score.
    total = len(findings)
    conforming_count = sum(1 for f in findings if f.status == "conforming")
    overall_score = (conforming_count / total * 100) if total > 0 else 0.0

    # Identify gaps (non-conforming findings).
    gaps: list[Gap] = []
    for f in findings:
        if f.status == "conforming":
            continue
        info = clause_info_cache.get(f.clause)
        title = info["title"] if info else "Unknown"
        gaps.append(
            Gap(
                clause=f.clause,
                title=title,
                status=f.status,
                severity_weight=_SEVERITY_WEIGHT.get(f.status, 0),
                evidence=f.evidence,
                notes=f.notes,
            )
        )

    # Sort gaps by severity (most severe first), then clause number.
    gaps.sort(key=lambda g: (-g.severity_weight, list(map(int, g.clause.split(".")))))

    # Build prioritised actions.
    prioritised_actions: list[PrioritisedAction] = []
    recommendations: dict[str, str] = {}

    for gap in gaps:
        rec = _build_recommendation(gap.clause, gap.status)
        recommendations[gap.clause] = rec
        prioritised_actions.append(
            PrioritisedAction(
                clause=gap.clause,
                title=gap.title,
                severity=gap.severity_label,
                severity_weight=gap.severity_weight,
                recommendation=rec,
            )
        )

    return GapAnalysisReport(
        audit_id=audit_id_resolved,
        standard=standard_lower,
        auditor=auditor,
        audit_date=audit_date,
        overall_score=round(overall_score, 1),
        total_findings=total,
        conforming_count=conforming_count,
        gaps=gaps,
        prioritised_actions=prioritised_actions,
        recommendations=recommendations,
    )


def format_report(report: GapAnalysisReport) -> str:
    """Format a :class:`GapAnalysisReport` as a human-readable text string.

    Args:
        report: The gap analysis report to format.

    Returns:
        A multi-line string suitable for printing or saving to a file.
    """
    lines: list[str] = []
    sep = "=" * 72
    thin_sep = "-" * 72

    lines.append(sep)
    lines.append("GAP ANALYSIS REPORT")
    lines.append(sep)
    lines.append("")
    lines.append(f"  Audit ID   : {report.audit_id}")
    lines.append(f"  Standard   : {report.standard.upper()}")
    lines.append(f"  Auditor    : {report.auditor}")
    lines.append(f"  Audit Date : {report.audit_date}")
    lines.append("")

    # Score overview
    lines.append(thin_sep)
    lines.append("OVERALL CONFORMANCE")
    lines.append(thin_sep)
    lines.append(f"  Score             : {report.overall_score:.1f}%")
    lines.append(f"  Total findings    : {report.total_findings}")
    lines.append(f"  Conforming        : {report.conforming_count}")
    lines.append(f"  Gaps identified   : {len(report.gaps)}")
    lines.append("")

    # Gap summary
    if report.gaps:
        major = sum(1 for g in report.gaps if g.status == "major_nc")
        minor = sum(1 for g in report.gaps if g.status == "minor_nc")
        obs = sum(1 for g in report.gaps if g.status == "observation")

        lines.append(thin_sep)
        lines.append("GAP SUMMARY BY SEVERITY")
        lines.append(thin_sep)
        lines.append(f"  Major non-conformities : {major}")
        lines.append(f"  Minor non-conformities : {minor}")
        lines.append(f"  Observations           : {obs}")
        lines.append("")

    # Gaps detail
    lines.append(thin_sep)
    lines.append("IDENTIFIED GAPS")
    lines.append(thin_sep)
    lines.append("")

    if not report.gaps:
        lines.append("  No gaps identified. Full conformance achieved.")
        lines.append("")
    else:
        for gap in report.gaps:
            lines.append(f"  Clause {gap.clause}: {gap.title}")
            lines.append(f"    Severity : {gap.severity_label}")
            if gap.evidence:
                wrapped = textwrap.fill(
                    gap.evidence,
                    width=64,
                    initial_indent="    Evidence : ",
                    subsequent_indent="               ",
                )
                lines.append(wrapped)
            if gap.notes:
                wrapped = textwrap.fill(
                    gap.notes,
                    width=64,
                    initial_indent="    Notes    : ",
                    subsequent_indent="               ",
                )
                lines.append(wrapped)
            lines.append("")

    # Prioritised actions
    lines.append(thin_sep)
    lines.append("PRIORITISED CORRECTIVE ACTIONS")
    lines.append(thin_sep)
    lines.append("")

    if not report.prioritised_actions:
        lines.append("  No corrective actions required.")
        lines.append("")
    else:
        for idx, action in enumerate(report.prioritised_actions, 1):
            lines.append(f"  {idx}. [{action.severity}] Clause {action.clause}: {action.title}")
            wrapped = textwrap.fill(
                action.recommendation,
                width=66,
                initial_indent="     ",
                subsequent_indent="     ",
            )
            lines.append(wrapped)
            lines.append("")

    # Footer
    lines.append(sep)
    lines.append("END OF GAP ANALYSIS REPORT")
    lines.append(sep)

    return "\n".join(lines)
