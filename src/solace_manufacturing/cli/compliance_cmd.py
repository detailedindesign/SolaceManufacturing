"""Compliance commands — checklists, audit lifecycle, and gap analysis."""

from __future__ import annotations

import json
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
compliance_app = typer.Typer(help="Compliance management and auditing.")
audit_sub = typer.Typer(help="Audit lifecycle management.")
compliance_app.add_typer(audit_sub, name="audit")


# ── Standard clause checklists ────────────────────────────────────────

_CHECKLISTS: dict[str, dict[str, Any]] = {
    "iso9001": {
        "title": "ISO 9001:2015 Quality Management System",
        "clauses": [
            {"clause": "4.1", "description": "Understanding the organization and its context"},
            {
                "clause": "4.2",
                "description": "Understanding the needs and expectations of interested parties",
            },
            {"clause": "4.3", "description": "Determining the scope of the QMS"},
            {"clause": "4.4", "description": "Quality management system and its processes"},
            {"clause": "5.1", "description": "Leadership and commitment"},
            {"clause": "5.2", "description": "Quality policy"},
            {
                "clause": "5.3",
                "description": "Organizational roles, responsibilities and authorities",
            },
            {"clause": "6.1", "description": "Actions to address risks and opportunities"},
            {"clause": "6.2", "description": "Quality objectives and planning to achieve them"},
            {"clause": "6.3", "description": "Planning of changes"},
            {"clause": "7.1", "description": "Resources"},
            {"clause": "7.2", "description": "Competence"},
            {"clause": "7.3", "description": "Awareness"},
            {"clause": "7.4", "description": "Communication"},
            {"clause": "7.5", "description": "Documented information"},
            {"clause": "8.1", "description": "Operational planning and control"},
            {"clause": "8.2", "description": "Requirements for products and services"},
            {"clause": "8.3", "description": "Design and development of products and services"},
            {
                "clause": "8.4",
                "description": "Control of externally provided processes, products and services",
            },
            {"clause": "8.5", "description": "Production and service provision"},
            {"clause": "8.6", "description": "Release of products and services"},
            {"clause": "8.7", "description": "Control of nonconforming outputs"},
            {"clause": "9.1", "description": "Monitoring, measurement, analysis and evaluation"},
            {"clause": "9.2", "description": "Internal audit"},
            {"clause": "9.3", "description": "Management review"},
            {"clause": "10.1", "description": "General - Improvement"},
            {"clause": "10.2", "description": "Nonconformity and corrective action"},
            {"clause": "10.3", "description": "Continual improvement"},
        ],
    },
    "iatf16949": {
        "title": "IATF 16949:2016 Automotive Quality Management System",
        "clauses": [
            {
                "clause": "4.3.1",
                "description": "Determining the scope - Supplemental (product safety)",
            },
            {"clause": "4.3.2", "description": "Customer-specific requirements"},
            {"clause": "4.4.1.1", "description": "Conformance of products and processes"},
            {"clause": "4.4.1.2", "description": "Product safety"},
            {"clause": "5.1.1.1", "description": "Corporate responsibility"},
            {"clause": "5.1.1.2", "description": "Process effectiveness and efficiency"},
            {"clause": "5.1.1.3", "description": "Process owners"},
            {"clause": "5.3.1", "description": "Organizational roles - supplemental"},
            {
                "clause": "5.3.2",
                "description": "Responsibility and authority for product requirements",
            },
            {"clause": "6.1.2.1", "description": "Risk analysis"},
            {"clause": "6.1.2.2", "description": "Preventive action"},
            {"clause": "6.1.2.3", "description": "Contingency plans"},
            {"clause": "7.1.3.1", "description": "Plant, facility and equipment planning"},
            {"clause": "7.1.4.1", "description": "Cleanliness of premises"},
            {"clause": "7.1.5.1", "description": "Measurement systems analysis (MSA)"},
            {"clause": "7.1.5.1.1", "description": "MSA"},
            {"clause": "7.1.5.2.1", "description": "Calibration/verification records"},
            {"clause": "7.2.1", "description": "Competence - supplemental"},
            {"clause": "7.2.3", "description": "Internal auditor competency"},
            {"clause": "7.2.4", "description": "Second party auditor competency"},
            {"clause": "7.5.1.1", "description": "QMS documentation"},
            {"clause": "7.5.3.2.1", "description": "Record retention"},
            {"clause": "7.5.3.2.2", "description": "Engineering specifications"},
            {"clause": "8.3.2.1", "description": "Design and development planning - supplemental"},
            {"clause": "8.3.3.1", "description": "Product design input"},
            {"clause": "8.3.3.2", "description": "Manufacturing process design input"},
            {"clause": "8.3.3.3", "description": "Special characteristics"},
            {"clause": "8.3.4.4", "description": "Product approval process (PPAP)"},
            {"clause": "8.4.2.1", "description": "Type and extent of control - supplemental"},
            {"clause": "8.5.1.1", "description": "Control plan"},
            {"clause": "8.5.1.2", "description": "Standardized work"},
            {"clause": "8.5.1.5", "description": "Total productive maintenance (TPM)"},
            {"clause": "8.5.6.1", "description": "Control of changes - supplemental"},
            {"clause": "8.7.1.1", "description": "Customer authorization for concession"},
            {
                "clause": "9.1.1.1",
                "description": "Monitoring and measurement of manufacturing processes",
            },
            {"clause": "9.2.2.1", "description": "Internal audit programme"},
            {"clause": "10.2.3", "description": "Problem solving"},
            {"clause": "10.2.4", "description": "Error-proofing"},
            {"clause": "10.2.5", "description": "Warranty management systems"},
            {
                "clause": "10.2.6",
                "description": "Customer complaints and field failure test analysis",
            },
            {"clause": "10.3.1", "description": "Continual improvement - supplemental"},
        ],
    },
    "as9100": {
        "title": "AS9100D Aerospace Quality Management System",
        "clauses": [
            {"clause": "4.4.1", "description": "Configuration management"},
            {"clause": "7.1.6", "description": "Organizational knowledge"},
            {
                "clause": "7.2",
                "description": "Competence (awareness of contribution to product safety)",
            },
            {
                "clause": "7.5.3.2",
                "description": "Control of records (retention per regulatory requirements)",
            },
            {"clause": "8.1.1", "description": "Operational risk management"},
            {"clause": "8.1.2", "description": "Configuration management"},
            {"clause": "8.1.3", "description": "Product safety"},
            {"clause": "8.1.4", "description": "Prevention of counterfeit parts"},
            {
                "clause": "8.2.3.1",
                "description": "Review of requirements - aerospace supplemental",
            },
            {
                "clause": "8.3.4",
                "description": "Design and development controls (verification/validation)",
            },
            {
                "clause": "8.3.5",
                "description": "Design outputs (critical items, key characteristics)",
            },
            {
                "clause": "8.4.1",
                "description": "Control of external providers (approved supplier list)",
            },
            {
                "clause": "8.4.3",
                "description": "Information for external providers (flowdown requirements)",
            },
            {
                "clause": "8.5.1",
                "description": "Control of production (first article inspection, FOD prevention)",
            },
            {"clause": "8.5.2", "description": "Identification and traceability"},
            {"clause": "8.5.4", "description": "Preservation (packaging, handling, storage)"},
            {"clause": "8.5.5", "description": "Post-delivery activities"},
            {"clause": "8.5.6", "description": "Control of changes"},
            {
                "clause": "8.6",
                "description": "Release of products and services (certificate of conformance)",
            },
            {
                "clause": "8.7.1",
                "description": "Control of nonconforming outputs (material review board)",
            },
            {
                "clause": "9.1.1",
                "description": "Monitoring, measurement, analysis (on-time delivery metrics)",
            },
            {"clause": "9.1.2", "description": "Customer satisfaction"},
            {"clause": "9.2", "description": "Internal audit"},
            {
                "clause": "9.3.2",
                "description": "Management review inputs (risk, OTD, quality escapes)",
            },
            {"clause": "10.2", "description": "Nonconformity and corrective action"},
            {
                "clause": "10.3",
                "description": "Continual improvement (process improvement, lessons learned)",
            },
        ],
    },
}


# ── finding status helpers ────────────────────────────────────────────


def _finding_style(status: str) -> str:
    styles = {
        "conforming": "[green]conforming[/green]",
        "observation": "[cyan]observation[/cyan]",
        "minor_nc": "[yellow]minor NC[/yellow]",
        "major_nc": "[bold red]major NC[/bold red]",
    }
    return styles.get(status, status)


# ── checklist ─────────────────────────────────────────────────────────


@compliance_app.command("checklist")
def compliance_checklist(
    standard: str = typer.Argument(
        ...,
        help="Compliance standard: iso9001, iatf16949, as9100",
    ),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Print the compliance checklist for a standard."""
    standard = standard.lower().replace("-", "").replace(" ", "")
    if standard not in _CHECKLISTS:
        console.print(
            f"[red]Unknown standard:[/red] {standard}\n"
            f"Supported standards: {', '.join(_CHECKLISTS)}"
        )
        raise typer.Exit(1)

    checklist = _CHECKLISTS[standard]

    if format == "json":
        console.print_json(json.dumps(checklist, indent=2))
        return

    table = Table(title=checklist["title"], show_lines=True)
    table.add_column("Clause", style="cyan", no_wrap=True)
    table.add_column("Description")

    for item in checklist["clauses"]:
        table.add_row(item["clause"], item["description"])

    console.print(table)
    console.print(f"\n[dim]Total clauses: {len(checklist['clauses'])}[/dim]")


# ── audit start ───────────────────────────────────────────────────────


@audit_sub.command("start")
def audit_start(
    standard: str = typer.Argument(..., help="Compliance standard to audit against"),
    auditor: str = typer.Option(..., "--auditor", help="Auditor name"),
    scope: str = typer.Option(
        "",
        "--scope",
        help="Comma-separated clause prefixes to audit (e.g. '7,8')",
    ),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Start a new compliance audit."""
    from solace_manufacturing.core.database import get_session
    from solace_manufacturing.core.models import ComplianceAudit

    standard = standard.lower().replace("-", "").replace(" ", "")
    if standard not in _CHECKLISTS:
        console.print(
            f"[red]Unknown standard:[/red] {standard}\n"
            f"Supported standards: {', '.join(_CHECKLISTS)}"
        )
        raise typer.Exit(1)

    try:
        with get_session() as session:
            audit = ComplianceAudit(
                standard=standard,
                auditor=auditor,
                scope=scope,
            )
            session.add(audit)
            session.flush()

            audit_id = audit.id
            created_at = audit.created_at
    except Exception as exc:
        console.print(f"[red]Error creating audit:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "id": audit_id,
            "standard": standard,
            "auditor": auditor,
            "scope": scope,
            "status": "in_progress",
            "created_at": str(created_at),
        }
        console.print_json(json.dumps(data))
        return

    # Determine which clauses are in scope
    checklist = _CHECKLISTS[standard]
    if scope:
        scope_prefixes = [s.strip() for s in scope.split(",")]
        in_scope_clauses = [
            c
            for c in checklist["clauses"]
            if any(c["clause"].startswith(p) for p in scope_prefixes)
        ]
    else:
        in_scope_clauses = checklist["clauses"]

    console.print(
        Panel(
            f"[bold green]Audit started[/bold green]\n\n"
            f"  ID       : [cyan]{audit_id}[/cyan]\n"
            f"  Standard : {checklist['title']}\n"
            f"  Auditor  : {auditor}\n"
            f"  Scope    : {scope or 'All clauses'}\n"
            f"  Clauses  : {len(in_scope_clauses)} clauses in scope\n\n"
            "Use [bold]solace compliance audit record"
            f" --audit-id {audit_id} ...[/bold]"
            " to record findings.",
            title="New Audit",
            border_style="green",
        )
    )


# ── audit record ──────────────────────────────────────────────────────


@audit_sub.command("record")
def audit_record(
    audit_id: str = typer.Option(..., "--audit-id", help="Audit ID"),
    clause: str = typer.Option(..., "--clause", help="Clause number"),
    status: str = typer.Option(
        ...,
        "--status",
        help="Finding status: conforming, observation, minor_nc, major_nc",
    ),
    evidence: str = typer.Option("", "--evidence", help="Evidence reference"),
    notes: str = typer.Option("", "--notes", help="Additional notes"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Record a finding for an audit clause."""
    from solace_manufacturing.core.database import get_session
    from solace_manufacturing.core.models import ComplianceAudit, ComplianceFinding

    valid_statuses = {"conforming", "observation", "minor_nc", "major_nc"}
    if status not in valid_statuses:
        console.print(
            f"[red]Invalid status:[/red] {status}\n"
            f"Valid statuses: {', '.join(sorted(valid_statuses))}"
        )
        raise typer.Exit(1)

    try:
        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                console.print(f"[red]Audit '{audit_id}' not found.[/red]")
                raise typer.Exit(1)

            if audit.status != "in_progress":
                console.print(f"[red]Audit is not in progress (status: {audit.status}).[/red]")
                raise typer.Exit(1)

            finding = ComplianceFinding(
                audit_id=audit_id,
                clause=clause,
                status=status,
                evidence=evidence,
                notes=notes,
            )
            session.add(finding)
            session.flush()

            finding_id = finding.id
    except typer.Exit:
        raise
    except Exception as exc:
        console.print(f"[red]Error recording finding:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "id": finding_id,
            "audit_id": audit_id,
            "clause": clause,
            "status": status,
            "evidence": evidence,
            "notes": notes,
        }
        console.print_json(json.dumps(data))
        return

    console.print(
        Panel(
            f"  Clause   : [cyan]{clause}[/cyan]\n"
            f"  Status   : {_finding_style(status)}\n"
            f"  Evidence : {evidence or '(none)'}\n"
            f"  Notes    : {notes or '(none)'}",
            title="Finding Recorded",
            border_style=(
                "green"
                if status == "conforming"
                else "yellow"
                if status == "observation"
                else "red"
            ),
        )
    )


# ── audit report ──────────────────────────────────────────────────────


@audit_sub.command("report")
def audit_report(
    audit_id: str = typer.Option(..., "--audit-id", help="Audit ID"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Generate an audit report."""
    from solace_manufacturing.core.database import get_session
    from solace_manufacturing.core.models import ComplianceAudit, ComplianceFinding

    try:
        with get_session() as session:
            audit = session.get(ComplianceAudit, audit_id)
            if audit is None:
                console.print(f"[red]Audit '{audit_id}' not found.[/red]")
                raise typer.Exit(1)

            findings = (
                session.query(ComplianceFinding)
                .filter(ComplianceFinding.audit_id == audit_id)
                .order_by(ComplianceFinding.clause)
                .all()
            )

            audit_data = {
                "id": audit.id,
                "standard": audit.standard,
                "auditor": audit.auditor,
                "scope": audit.scope,
                "status": audit.status,
                "created_at": str(audit.created_at),
                "completed_at": str(audit.completed_at) if audit.completed_at else None,
            }

            findings_data = [
                {
                    "id": f.id,
                    "clause": f.clause,
                    "status": f.status,
                    "evidence": f.evidence,
                    "notes": f.notes,
                }
                for f in findings
            ]

    except typer.Exit:
        raise
    except Exception as exc:
        console.print(f"[red]Error generating report:[/red] {exc}")
        raise typer.Exit(1) from None

    # Summary counts
    total = len(findings_data)
    conforming = sum(1 for f in findings_data if f["status"] == "conforming")
    observations = sum(1 for f in findings_data if f["status"] == "observation")
    minor_ncs = sum(1 for f in findings_data if f["status"] == "minor_nc")
    major_ncs = sum(1 for f in findings_data if f["status"] == "major_nc")

    if format == "json":
        report = {
            "audit": audit_data,
            "findings": findings_data,
            "summary": {
                "total": total,
                "conforming": conforming,
                "observations": observations,
                "minor_nc": minor_ncs,
                "major_nc": major_ncs,
            },
        }
        console.print_json(json.dumps(report, default=str))
        return

    # Header
    std_title = _CHECKLISTS.get(
        str(audit_data["standard"]),
        {},
    ).get("title", audit_data["standard"])
    console.print(
        Panel(
            f"  Audit ID  : [cyan]{audit_data['id']}[/cyan]\n"
            f"  Standard  : {std_title}\n"
            f"  Auditor   : {audit_data['auditor']}\n"
            f"  Scope     : {audit_data['scope'] or 'All clauses'}\n"
            f"  Status    : {audit_data['status']}\n"
            f"  Created   : {audit_data['created_at']}",
            title="Audit Report",
            border_style="cyan",
        )
    )

    # Summary panel
    summary_text = (
        f"  [green]Conforming    : {conforming}[/green]\n"
        f"  [cyan]Observations  : {observations}[/cyan]\n"
        f"  [yellow]Minor NCs     : {minor_ncs}[/yellow]\n"
        f"  [red]Major NCs     : {major_ncs}[/red]\n"
        f"  Total findings: {total}"
    )
    console.print(Panel(summary_text, title="Summary", border_style="blue"))

    # Findings table
    if findings_data:
        table = Table(title="Findings", show_lines=True)
        table.add_column("Clause", style="cyan")
        table.add_column("Status")
        table.add_column("Evidence")
        table.add_column("Notes")

        for f in findings_data:
            table.add_row(
                f["clause"],
                _finding_style(f["status"]),
                f["evidence"] or "(none)",
                f["notes"] or "(none)",
            )

        console.print(table)
    else:
        console.print("[dim]No findings recorded yet.[/dim]")


# ── gap-analysis ──────────────────────────────────────────────────────


@compliance_app.command("gap-analysis")
def gap_analysis(
    standard: str = typer.Argument(..., help="Compliance standard"),
    audit_id: str | None = typer.Option(None, "--audit-id", help="Audit ID to compare against"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Perform a gap analysis against a compliance standard."""
    from solace_manufacturing.core.database import get_session
    from solace_manufacturing.core.models import ComplianceAudit, ComplianceFinding

    standard = standard.lower().replace("-", "").replace(" ", "")
    if standard not in _CHECKLISTS:
        console.print(
            f"[red]Unknown standard:[/red] {standard}\n"
            f"Supported standards: {', '.join(_CHECKLISTS)}"
        )
        raise typer.Exit(1)

    checklist = _CHECKLISTS[standard]
    all_clauses = {c["clause"]: c["description"] for c in checklist["clauses"]}

    # Load audit findings if an audit-id was provided
    audited_clauses: dict[str, str] = {}  # clause -> status
    if audit_id is not None:
        try:
            with get_session() as session:
                audit = session.get(ComplianceAudit, audit_id)
                if audit is None:
                    console.print(f"[red]Audit '{audit_id}' not found.[/red]")
                    raise typer.Exit(1)

                findings = (
                    session.query(ComplianceFinding)
                    .filter(ComplianceFinding.audit_id == audit_id)
                    .all()
                )
                for f in findings:
                    audited_clauses[f.clause] = f.status
        except typer.Exit:
            raise
        except Exception as exc:
            console.print(f"[red]Error loading audit:[/red] {exc}")
            raise typer.Exit(1) from None

    # Build gap analysis
    gaps: list[dict[str, str]] = []
    for clause, description in all_clauses.items():
        if clause in audited_clauses:
            finding_status = audited_clauses[clause]
            gaps.append(
                {
                    "clause": clause,
                    "description": description,
                    "audit_status": finding_status,
                    "gap": "no" if finding_status == "conforming" else "yes",
                }
            )
        else:
            gaps.append(
                {
                    "clause": clause,
                    "description": description,
                    "audit_status": "not_audited",
                    "gap": "unknown",
                }
            )

    total = len(gaps)
    conforming_count = sum(1 for g in gaps if g["gap"] == "no")
    gap_count = sum(1 for g in gaps if g["gap"] == "yes")
    unknown_count = sum(1 for g in gaps if g["gap"] == "unknown")

    if format == "json":
        result = {
            "standard": standard,
            "title": checklist["title"],
            "audit_id": audit_id,
            "gaps": gaps,
            "summary": {
                "total_clauses": total,
                "conforming": conforming_count,
                "gaps": gap_count,
                "not_audited": unknown_count,
            },
        }
        console.print_json(json.dumps(result))
        return

    console.print(
        Panel(
            f"Standard: [bold]{checklist['title']}[/bold]\n"
            f"Audit ID: {audit_id or '(none - showing all clauses as not audited)'}",
            title="Gap Analysis",
            border_style="cyan",
        )
    )

    table = Table(title="Clause Gap Analysis", show_lines=True)
    table.add_column("Clause", style="cyan")
    table.add_column("Description")
    table.add_column("Audit Status")
    table.add_column("Gap?")

    for g in gaps:
        gap_display = ""
        if g["gap"] == "no":
            gap_display = "[green]No[/green]"
        elif g["gap"] == "yes":
            gap_display = "[red]Yes[/red]"
        else:
            gap_display = "[dim]Unknown[/dim]"

        table.add_row(
            g["clause"],
            g["description"],
            _finding_style(g["audit_status"])
            if g["audit_status"] != "not_audited"
            else "[dim]not audited[/dim]",
            gap_display,
        )

    console.print(table)

    # Summary
    console.print(
        Panel(
            f"  Total clauses : {total}\n"
            f"  [green]Conforming    : {conforming_count}[/green]\n"
            f"  [red]Gaps          : {gap_count}[/red]\n"
            f"  [dim]Not audited   : {unknown_count}[/dim]",
            title="Gap Analysis Summary",
            border_style="blue",
        )
    )
