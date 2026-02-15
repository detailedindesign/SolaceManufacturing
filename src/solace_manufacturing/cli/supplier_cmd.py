"""Supplier commands — CRUD, scorecards, and SCAR workflow."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
supplier_app = typer.Typer(help="Supplier management and scorecards.")
scar_sub = typer.Typer(help="Supplier Corrective Action Request (SCAR) management.")
supplier_app.add_typer(scar_sub, name="scar")


# ── helpers ───────────────────────────────────────────────────────────


def _status_style(status: str) -> str:
    styles = {
        "active": "[green]active[/green]",
        "probation": "[yellow]probation[/yellow]",
        "suspended": "[red]suspended[/red]",
        "disqualified": "[bold red]disqualified[/bold red]",
    }
    return styles.get(status, status)


def _severity_style(severity: str) -> str:
    styles = {
        "minor": "[cyan]minor[/cyan]",
        "major": "[yellow]major[/yellow]",
        "critical": "[bold red]critical[/bold red]",
    }
    return styles.get(severity, severity)


def _scar_status_style(status: str) -> str:
    if status == "closed":
        return "[green]closed[/green]"
    if status == "initiated":
        return "[cyan]initiated[/cyan]"
    return f"[yellow]{status}[/yellow]"


def _grade_style(grade: str) -> str:
    styles = {
        "A": "[bold green]A[/bold green]",
        "B": "[green]B[/green]",
        "C": "[yellow]C[/yellow]",
        "D": "[red]D[/red]",
        "F": "[bold red]F[/bold red]",
    }
    return styles.get(grade, grade)


# ── add ───────────────────────────────────────────────────────────────


@supplier_app.command("add")
def supplier_add(
    name: str = typer.Option(..., "--name", help="Supplier name"),
    code: str = typer.Option(..., "--code", help="Unique supplier code"),
    contact_name: str = typer.Option("", "--contact-name", help="Primary contact name"),
    contact_email: str = typer.Option("", "--contact-email", help="Primary contact email"),
    category: str = typer.Option("", "--category", help="Supplier category"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Add a new supplier."""
    from solace_manufacturing.supplier.service import SupplierService

    svc = SupplierService()
    try:
        detail = svc.create_supplier(
            name=name,
            code=code,
            contact_name=contact_name,
            contact_email=contact_email,
            category=category,
        )
    except Exception as exc:
        console.print(f"[red]Error creating supplier:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]Supplier created[/bold green]\n\n"
            f"  ID       : [cyan]{detail.id}[/cyan]\n"
            f"  Name     : {detail.name}\n"
            f"  Code     : {detail.code}\n"
            f"  Contact  : {detail.contact_name} ({detail.contact_email})\n"
            f"  Category : {detail.category or '(none)'}\n"
            f"  Status   : {_status_style(detail.status)}",
            title="New Supplier",
            border_style="green",
        )
    )


# ── list ──────────────────────────────────────────────────────────────


@supplier_app.command("list")
def supplier_list(
    status: str | None = typer.Option(None, "--status", help="Filter by status"),
    limit: int = typer.Option(50, "--limit", help="Max results"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """List suppliers with optional status filter."""
    from solace_manufacturing.supplier.service import SupplierService

    svc = SupplierService()
    try:
        suppliers = svc.list_suppliers(status_filter=status, limit=limit)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(json.dumps([s.model_dump(mode="json") for s in suppliers]))
        return

    if not suppliers:
        console.print("[dim]No suppliers found.[/dim]")
        return

    table = Table(title="Suppliers", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True, max_width=12)
    table.add_column("Code")
    table.add_column("Name")
    table.add_column("Contact")
    table.add_column("Category")
    table.add_column("Status")
    table.add_column("Created")

    for s in suppliers:
        table.add_row(
            s.id[:12],
            s.code,
            s.name,
            s.contact_name,
            s.category,
            _status_style(s.status),
            s.created_at.strftime("%Y-%m-%d") if s.created_at else "",
        )

    console.print(table)


# ── show ──────────────────────────────────────────────────────────────


@supplier_app.command("show")
def supplier_show(
    id: str = typer.Option(..., "--id", help="Supplier ID"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Show detailed information about a supplier."""
    from solace_manufacturing.supplier.service import SupplierService

    svc = SupplierService()
    try:
        detail = svc.get_supplier(id)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"  ID            : [cyan]{detail.id}[/cyan]\n"
            f"  Name          : {detail.name}\n"
            f"  Code          : {detail.code}\n"
            f"  Contact name  : {detail.contact_name or '(not set)'}\n"
            f"  Contact email : {detail.contact_email or '(not set)'}\n"
            f"  Category      : {detail.category or '(not set)'}\n"
            f"  Status        : {_status_style(detail.status)}\n"
            f"  Created       : {detail.created_at}",
            title="Supplier Details",
            border_style="cyan",
        )
    )


# ── scorecard ─────────────────────────────────────────────────────────


@supplier_app.command("scorecard")
def supplier_scorecard(
    id: str = typer.Option(..., "--id", help="Supplier ID"),
    quality: float = typer.Option(..., "--quality", "-q", help="Quality score (0-100)"),
    delivery: float = typer.Option(..., "--delivery", "-d", help="Delivery score (0-100)"),
    cost: float = typer.Option(..., "--cost", "-c", help="Cost score (0-100)"),
    responsiveness: float = typer.Option(
        ...,
        "--responsiveness",
        "-r",
        help="Responsiveness score (0-100)",
    ),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Record a supplier scorecard evaluation."""
    from solace_manufacturing.supplier.scoring import SupplierScorecard

    now = datetime.now(timezone.utc)
    scorecard = SupplierScorecard()

    try:
        result = scorecard.calculate_score(
            supplier_id=id,
            quality_score=quality,
            delivery_score=delivery,
            cost_score=cost,
            responsiveness_score=responsiveness,
            period_start=now,
            period_end=now,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(result.model_dump_json())
        return

    table = Table(title=f"Scorecard: {result.supplier_name}", show_lines=True)
    table.add_column("Dimension", style="cyan")
    table.add_column("Score", justify="right")
    table.add_column("Weight", justify="right")

    table.add_row("Quality", f"{result.quality_score:.1f}", "40%")
    table.add_row("Delivery", f"{result.delivery_score:.1f}", "25%")
    table.add_row("Cost", f"{result.cost_score:.1f}", "20%")
    table.add_row("Responsiveness", f"{result.responsiveness_score:.1f}", "15%")
    table.add_row("", "", "")
    table.add_row("[bold]Overall[/bold]", f"[bold]{result.overall_score:.1f}[/bold]", "")
    table.add_row("[bold]Grade[/bold]", _grade_style(result.grade), "")

    console.print(table)


# ═══════════════════════════════════════════════════════════════════════
# SCAR sub-commands
# ═══════════════════════════════════════════════════════════════════════


@scar_sub.command("create")
def scar_create(
    supplier_id: str = typer.Option(..., "--supplier-id", help="Supplier ID"),
    title: str = typer.Option(..., "--title", help="Short summary of non-conformance"),
    severity: str = typer.Option("major", "--severity", help="Severity: minor, major, critical"),
    description: str = typer.Option("", "--description", help="Detailed description"),
    initiated_by: str = typer.Option("", "--initiated-by", help="Person initiating the SCAR"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Create a new Supplier Corrective Action Request (SCAR)."""
    from solace_manufacturing.supplier.scar import SCARWorkflow

    if severity not in ("minor", "major", "critical"):
        console.print("[red]Invalid severity.[/red] Must be one of: minor, major, critical")
        raise typer.Exit(1)

    workflow = SCARWorkflow()
    try:
        detail = workflow.create_scar(
            supplier_id=supplier_id,
            title=title,
            description=description,
            severity=severity,
            initiated_by=initiated_by,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]SCAR created[/bold green]\n\n"
            f"  ID          : [cyan]{detail.id}[/cyan]\n"
            f"  Supplier    : {detail.supplier_id}\n"
            f"  Title       : {detail.title}\n"
            f"  Severity    : {_severity_style(detail.severity)}\n"
            f"  Status      : {_scar_status_style(detail.status)}\n"
            f"  Initiated by: {detail.initiated_by or '(not set)'}\n\n"
            f"Use [bold]solace supplier scar advance --id {detail.id} ...[/bold] to advance.",
            title="New SCAR",
            border_style="green",
        )
    )


@scar_sub.command("advance")
def scar_advance(
    id: str = typer.Option(..., "--id", help="SCAR ID"),
    content: str = typer.Option(..., "--content", help="Description of work completed"),
    completed_by: str = typer.Option("", "--completed-by", help="Person completing this step"),
    evidence: str | None = typer.Option(None, "--evidence", help="Path to evidence file"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Advance a SCAR to the next step in the 8D workflow."""
    from solace_manufacturing.supplier.scar import SCARWorkflow

    workflow = SCARWorkflow()
    try:
        detail = workflow.advance_scar(
            scar_id=id,
            step_content=content,
            evidence_path=evidence,
            completed_by=completed_by,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]SCAR advanced[/bold green]\n\n"
            f"  ID     : [cyan]{detail.id}[/cyan]\n"
            f"  Status : {_scar_status_style(detail.status)}\n"
            f"  Title  : {detail.title}",
            title="SCAR Transition",
            border_style="green" if detail.status == "closed" else "yellow",
        )
    )


@scar_sub.command("list")
def scar_list(
    supplier_id: str | None = typer.Option(None, "--supplier-id", help="Filter by supplier"),
    status: str | None = typer.Option(None, "--status", help="Filter by status"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """List SCARs with optional filters."""
    from solace_manufacturing.supplier.scar import SCARWorkflow

    workflow = SCARWorkflow()
    try:
        scars = workflow.list_scars(supplier_id=supplier_id, status_filter=status)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(json.dumps([s.model_dump(mode="json") for s in scars]))
        return

    if not scars:
        console.print("[dim]No SCARs found.[/dim]")
        return

    table = Table(title="Supplier Corrective Action Requests", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True, max_width=12)
    table.add_column("Supplier", max_width=12)
    table.add_column("Title", max_width=40)
    table.add_column("Severity")
    table.add_column("Status")
    table.add_column("Created")
    table.add_column("Due")

    for s in scars:
        table.add_row(
            s.id[:12],
            s.supplier_id[:12],
            s.title[:40],
            _severity_style(s.severity),
            _scar_status_style(s.status),
            s.created_at.strftime("%Y-%m-%d") if s.created_at else "",
            s.due_date.strftime("%Y-%m-%d") if s.due_date else "(none)",
        )

    console.print(table)
