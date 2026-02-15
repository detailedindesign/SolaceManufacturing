"""Internal audit runner for compliance audits.

Provides an :class:`AuditRunner` that manages the lifecycle of a
compliance audit from start through finding recording, progress
tracking, completion, and report generation.

Persists all data through the :mod:`solace_manufacturing.core.database`
session and the :class:`~solace_manufacturing.core.models.ComplianceAudit`
/ :class:`~solace_manufacturing.core.models.ComplianceFinding` ORM models.
"""

from __future__ import annotations

import json
import textwrap
from datetime import datetime, timezone
from typing import Any

from solace_manufacturing.compliance.service import ComplianceService
from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import ComplianceAudit, ComplianceFinding

# Valid finding statuses (must match the ``finding_status`` enum in the model).
_VALID_STATUSES = frozenset({"conforming", "observation", "minor_nc", "major_nc"})


class AuditError(Exception):
    """Raised when an audit operation fails."""


class AuditRunner:
    """Manages the full lifecycle of an internal compliance audit.

    Usage::

        runner = AuditRunner()
        audit_id = runner.start_audit("iso9001", scope=["7", "8"], auditor="Jane Doe")
        runner.record_finding(audit_id, "7.1", "conforming", evidence="...", notes="...")
        progress = runner.get_audit_progress(audit_id)
        summary = runner.complete_audit(audit_id)
        report = runner.generate_report(audit_id)
    """

    def __init__(self) -> None:
        self._service = ComplianceService()

    # ------------------------------------------------------------------
    # Audit lifecycle
    # ------------------------------------------------------------------

    def start_audit(
        self,
        standard: str,
        scope: list[str] | None = None,
        auditor: str = "",
    ) -> str:
        """Create a new audit and return its identifier.

        Args:
            standard: The standard to audit against (``"iso9001"``,
                ``"as9100"``, ``"iatf16949"``).
            scope: Optional list of top-level clause numbers to limit the
                audit scope.  ``None`` means all clauses are in scope.
            auditor: Name of the lead auditor.

        Returns:
            The unique audit ID (hex string).
        """
        # Validate the standard name by attempting to retrieve it.
        self._service.get_standard(standard)

        scope_str = json.dumps(scope) if scope is not None else ""

        with get_session() as session:
            audit = ComplianceAudit(
                standard=standard.lower(),
                scope=scope_str,
                auditor=auditor,
                status="in_progress",
            )
            session.add(audit)
            session.flush()
            return audit.id

    def record_finding(
        self,
        audit_id: str,
        clause: str,
        status: str,
        evidence: str = "",
        notes: str = "",
    ) -> str:
        """Record an audit finding against a specific clause.

        Args:
            audit_id: The audit to record the finding against.
            clause: The clause number being assessed (e.g. ``"7.2"``).
            status: One of ``"conforming"``, ``"observation"``,
                ``"minor_nc"``, or ``"major_nc"``.
            evidence: Description of objective evidence examined.
            notes: Auditor notes or observations.

        Returns:
            The unique finding ID.

        Raises:
            AuditError: If the audit does not exist, is already completed,
                or *status* is invalid.
        """
        if status not in _VALID_STATUSES:
            raise AuditError(
                f"Invalid finding status '{status}'. "
                f"Must be one of: {', '.join(sorted(_VALID_STATUSES))}"
            )

        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                raise AuditError(f"Audit '{audit_id}' not found.")
            if audit.status == "completed":
                raise AuditError(f"Audit '{audit_id}' is already completed. Cannot add findings.")

            finding = ComplianceFinding(
                audit_id=audit_id,
                clause=clause,
                status=status,
                evidence=evidence,
                notes=notes,
            )
            session.add(finding)
            session.flush()
            return finding.id

    def get_audit_progress(self, audit_id: str) -> dict[str, Any]:
        """Return a progress summary for the given audit.

        The returned dict[str, Any]ionary contains:
        - ``audit_id``: the audit identifier
        - ``standard``: the standard being audited
        - ``status``: current audit status
        - ``total_clauses``: number of clauses in scope
        - ``completed``: number of clauses with recorded findings
        - ``conforming``: count of conforming findings
        - ``observations``: count of observation findings
        - ``minor_nc``: count of minor non-conformity findings
        - ``major_nc``: count of major non-conformity findings

        Raises:
            AuditError: If the audit is not found.
        """
        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                raise AuditError(f"Audit '{audit_id}' not found.")

            # Determine total in-scope clauses.
            scope = json.loads(audit.scope) if audit.scope else None
            checklist = self._service.get_checklist(audit.standard, scope=scope)
            total_clauses = len(checklist)

            # Tally findings.
            findings = audit.findings
            conforming = sum(1 for f in findings if f.status == "conforming")
            observations = sum(1 for f in findings if f.status == "observation")
            minor_nc = sum(1 for f in findings if f.status == "minor_nc")
            major_nc = sum(1 for f in findings if f.status == "major_nc")

            return {
                "audit_id": audit_id,
                "standard": audit.standard,
                "status": audit.status,
                "auditor": audit.auditor,
                "total_clauses": total_clauses,
                "completed": len(findings),
                "conforming": conforming,
                "observations": observations,
                "minor_nc": minor_nc,
                "major_nc": major_nc,
            }

    def complete_audit(self, audit_id: str) -> dict[str, Any]:
        """Mark an audit as completed and return a summary.

        Args:
            audit_id: The audit to complete.

        Returns:
            A summary dict[str, Any]ionary with counts and the completion timestamp.

        Raises:
            AuditError: If the audit does not exist or is already completed.
        """
        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                raise AuditError(f"Audit '{audit_id}' not found.")
            if audit.status == "completed":
                raise AuditError(f"Audit '{audit_id}' is already completed.")

            audit.status = "completed"
            audit.completed_at = datetime.now(timezone.utc)
            session.flush()

        # Build summary after committing the status change.
        progress = self.get_audit_progress(audit_id)
        progress["completed_at"] = audit.completed_at.isoformat()
        return progress

    # ------------------------------------------------------------------
    # Report generation
    # ------------------------------------------------------------------

    def generate_report(self, audit_id: str) -> str:
        """Generate a formatted text report for the audit.

        Args:
            audit_id: The audit to report on.

        Returns:
            A multi-line string containing the formatted audit report.

        Raises:
            AuditError: If the audit is not found.
        """
        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                raise AuditError(f"Audit '{audit_id}' not found.")

            findings = list(audit.findings)
            scope = json.loads(audit.scope) if audit.scope else None

        progress = self.get_audit_progress(audit_id)

        # Gather clause info for better titles in the report.
        clause_info_cache: dict[str, dict[str, Any] | None] = {}
        for f in findings:
            if f.clause not in clause_info_cache:
                clause_info_cache[f.clause] = self._service.get_clause_info(
                    audit.standard, f.clause
                )

        lines: list[str] = []
        separator = "=" * 72

        lines.append(separator)
        lines.append("INTERNAL AUDIT REPORT")
        lines.append(separator)
        lines.append("")
        lines.append(f"  Audit ID   : {audit_id}")
        lines.append(f"  Standard   : {audit.standard.upper()}")
        lines.append(f"  Auditor    : {audit.auditor}")
        lines.append(f"  Status     : {audit.status.upper()}")
        lines.append(f"  Scope      : {scope if scope else 'All clauses'}")
        lines.append(f"  Started    : {audit.created_at.isoformat()}")
        if audit.completed_at:
            lines.append(f"  Completed  : {audit.completed_at.isoformat()}")
        lines.append("")

        # Summary section
        lines.append("-" * 72)
        lines.append("SUMMARY")
        lines.append("-" * 72)
        lines.append(f"  Total clauses in scope : {progress['total_clauses']}")
        lines.append(f"  Findings recorded      : {progress['completed']}")
        lines.append(f"  Conforming             : {progress['conforming']}")
        lines.append(f"  Observations           : {progress['observations']}")
        lines.append(f"  Minor non-conformities : {progress['minor_nc']}")
        lines.append(f"  Major non-conformities : {progress['major_nc']}")
        lines.append("")

        # Conformance percentage
        total_findings = progress["completed"]
        if total_findings > 0:
            pct = (progress["conforming"] / total_findings) * 100
            lines.append(f"  Conformance rate       : {pct:.1f}%")
        else:
            lines.append("  Conformance rate       : N/A (no findings recorded)")
        lines.append("")

        # Findings detail
        lines.append("-" * 72)
        lines.append("FINDINGS DETAIL")
        lines.append("-" * 72)
        lines.append("")

        if not findings:
            lines.append("  No findings recorded.")
        else:
            # Sort: major_nc first, then minor_nc, observations, conforming.
            severity_order = {"major_nc": 0, "minor_nc": 1, "observation": 2, "conforming": 3}
            sorted_findings = sorted(
                findings, key=lambda f: (severity_order.get(f.status, 99), f.clause)
            )

            for finding in sorted_findings:
                info = clause_info_cache.get(finding.clause)
                clause_title = info["title"] if info else "Unknown"
                status_label = finding.status.upper().replace("_", " ")

                lines.append(f"  Clause {finding.clause}: {clause_title}")
                lines.append(f"    Status   : {status_label}")
                if finding.evidence:
                    wrapped = textwrap.fill(
                        finding.evidence,
                        width=64,
                        initial_indent="    Evidence : ",
                        subsequent_indent="               ",
                    )
                    lines.append(wrapped)
                if finding.notes:
                    wrapped = textwrap.fill(
                        finding.notes,
                        width=64,
                        initial_indent="    Notes    : ",
                        subsequent_indent="               ",
                    )
                    lines.append(wrapped)
                lines.append("")

        # Footer
        lines.append(separator)
        lines.append("END OF REPORT")
        lines.append(separator)

        return "\n".join(lines)
