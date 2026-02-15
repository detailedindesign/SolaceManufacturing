"""Inspection commands — start, measure, submit, list, show, sampling-plan."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from solace_manufacturing.core.config import get_settings

console = Console()
inspect_app = typer.Typer(help="Manage quality inspections.")


# ── helpers ───────────────────────────────────────────────────────────


def _verdict_style(verdict: str | None) -> str:
    """Return a Rich markup string for a verdict value."""
    if verdict == "accept":
        return "[bold green]ACCEPT[/bold green]"
    if verdict == "reject":
        return "[bold red]REJECT[/bold red]"
    if verdict == "conditional":
        return "[bold yellow]CONDITIONAL[/bold yellow]"
    return str(verdict or "")


def _bool_style(value: bool) -> str:
    return "[green]PASS[/green]" if value else "[red]FAIL[/red]"


def _status_style(status: str) -> str:
    styles = {
        "open": "[cyan]open[/cyan]",
        "submitted": "[blue]submitted[/blue]",
        "accepted": "[green]accepted[/green]",
        "rejected": "[red]rejected[/red]",
    }
    return styles.get(status, status)


# ── start ─────────────────────────────────────────────────────────────


@inspect_app.command("start")
def inspection_start(
    type: str = typer.Argument(..., help="Inspection type: incoming, in_process, or final"),
    part: str = typer.Option(..., "--part", help="Part number"),
    lot: str | None = typer.Option(None, "--lot", help="Lot/batch identifier"),
    inspector: str | None = typer.Option(None, "--inspector", help="Inspector name"),
    notes: str = typer.Option("", "--notes", help="Free-form notes"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Start a new inspection."""
    from solace_manufacturing.inspection.service import InspectionService

    if type not in ("incoming", "in_process", "final"):
        console.print(
            "[red]Invalid inspection type.[/red] Must be one of: incoming, in_process, final"
        )
        raise typer.Exit(1)

    # Fall back to default inspector from config if not provided
    if inspector is None:
        try:
            settings = get_settings()
            inspector = settings.manufacturing.default_inspector or ""
        except Exception:
            inspector = ""

    svc = InspectionService()
    try:
        record = svc.create_inspection(
            type=type,
            part_number=part,
            lot_id=lot,
            inspector=inspector,
            notes=notes,
        )
    except Exception as exc:
        console.print(f"[red]Error creating inspection:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(record.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]Inspection created[/bold green]\n\n"
            f"  ID        : [cyan]{record.id}[/cyan]\n"
            f"  Type      : {record.type}\n"
            f"  Part      : {record.part_number}\n"
            f"  Lot       : {record.lot_id or '(none)'}\n"
            f"  Inspector : {record.inspector or '(none)'}\n"
            f"  Status    : {_status_style(record.status)}\n\n"
            f"Use [bold]solace inspect measure --id {record.id} ...[/bold] to record measurements.",
            title="New Inspection",
            border_style="green",
        )
    )


# ── measure ───────────────────────────────────────────────────────────


@inspect_app.command("measure")
def inspection_measure(
    id: str = typer.Option(..., "--id", help="Inspection ID"),
    characteristic: str = typer.Option(..., "--characteristic", help="Characteristic name"),
    nominal: float = typer.Option(..., "--nominal", help="Nominal / target value"),
    upper: float = typer.Option(..., "--upper", help="Upper specification limit"),
    lower: float = typer.Option(..., "--lower", help="Lower specification limit"),
    actual: float = typer.Option(..., "--actual", help="Measured actual value"),
    unit: str | None = typer.Option(None, "--unit", help="Unit of measure (default from config)"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Record a measurement for an open inspection."""
    from solace_manufacturing.inspection.service import InspectionService

    if unit is None:
        try:
            settings = get_settings()
            unit = settings.manufacturing.default_unit
        except Exception:
            unit = "mm"

    svc = InspectionService()
    try:
        result = svc.record_measurement(
            inspection_id=id,
            characteristic=characteristic,
            nominal=nominal,
            tolerance_upper=upper,
            tolerance_lower=lower,
            actual=actual,
            unit=unit,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(result.model_dump_json())
        return

    spec_str = _bool_style(result.in_spec)
    console.print(
        Panel(
            f"[bold]Measurement recorded[/bold]\n\n"
            f"  Characteristic : {result.characteristic}\n"
            f"  Nominal        : {result.nominal} {result.unit}\n"
            f"  Tolerance      : [{result.tolerance_lower},"
            f" {result.tolerance_upper}] {result.unit}\n"
            f"  Actual         : {result.actual} {result.unit}\n"
            f"  Deviation      : {result.deviation:+.6f} ({result.deviation_pct:.2f}%)\n"
            f"  In spec        : {spec_str}",
            title="Measurement",
            border_style="green" if result.in_spec else "red",
        )
    )


# ── submit ────────────────────────────────────────────────────────────


@inspect_app.command("submit")
def inspection_submit(
    id: str = typer.Option(..., "--id", help="Inspection ID"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Submit an inspection and get the verdict."""
    from solace_manufacturing.inspection.service import InspectionService

    svc = InspectionService()
    try:
        verdict = svc.submit_inspection(id)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(verdict.model_dump_json())
        return

    verdict_str = _verdict_style(verdict.verdict)
    border = (
        "green"
        if verdict.verdict == "accept"
        else "red"
        if verdict.verdict == "reject"
        else "yellow"
    )

    console.print(
        Panel(
            f"[bold]Inspection Verdict[/bold]\n\n"
            f"  Inspection ID        : [cyan]{verdict.inspection_id}[/cyan]\n"
            f"  Verdict              : {verdict_str}\n"
            f"  Total measurements   : {verdict.total_measurements}\n"
            f"  In spec              : [green]{verdict.in_spec_count}[/green]\n"
            f"  Out of spec          : [red]{verdict.out_of_spec_count}[/red]\n"
            f"  Worst deviation      : {verdict.worst_deviation_pct:.2f}%\n"
            f"  Worst characteristic : {verdict.worst_characteristic or '(none)'}",
            title="Submission Result",
            border_style=border,
        )
    )


# ── list ──────────────────────────────────────────────────────────────


@inspect_app.command("list")
def inspection_list(
    type: str | None = typer.Option(None, "--type", help="Filter by type"),
    status: str | None = typer.Option(None, "--status", help="Filter by status"),
    limit: int = typer.Option(50, "--limit", help="Max results"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """List inspections with optional filters."""
    from solace_manufacturing.inspection.service import InspectionService

    svc = InspectionService()
    try:
        records = svc.list_inspections(
            type_filter=type,
            status_filter=status,
            limit=limit,
        )
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(json.dumps([r.model_dump(mode="json") for r in records]))
        return

    if not records:
        console.print("[dim]No inspections found.[/dim]")
        return

    table = Table(title="Inspections", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True, max_width=12)
    table.add_column("Type")
    table.add_column("Part Number")
    table.add_column("Lot")
    table.add_column("Inspector")
    table.add_column("Status")
    table.add_column("Verdict")
    table.add_column("Created")

    for r in records:
        table.add_row(
            r.id[:12],
            r.type,
            r.part_number,
            r.lot_id or "",
            r.inspector,
            _status_style(r.status),
            _verdict_style(r.verdict),
            r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
        )

    console.print(table)


# ── show ──────────────────────────────────────────────────────────────


@inspect_app.command("show")
def inspection_show(
    id: str = typer.Option(..., "--id", help="Inspection ID"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Show detailed information about an inspection."""
    from solace_manufacturing.inspection.service import InspectionService

    svc = InspectionService()
    try:
        record = svc.get_inspection(id)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(record.model_dump_json())
        return

    # Header panel
    console.print(
        Panel(
            f"  ID        : [cyan]{record.id}[/cyan]\n"
            f"  Type      : {record.type}\n"
            f"  Part      : {record.part_number}\n"
            f"  Lot       : {record.lot_id or '(none)'}\n"
            f"  Inspector : {record.inspector or '(none)'}\n"
            f"  Status    : {_status_style(record.status)}\n"
            f"  Verdict   : {_verdict_style(record.verdict)}\n"
            f"  Created   : {record.created_at}\n"
            f"  Completed : {record.completed_at or '(pending)'}\n"
            f"  Notes     : {record.notes or '(none)'}",
            title="Inspection Details",
            border_style="cyan",
        )
    )

    # Measurements table
    if record.measurements:
        table = Table(title="Measurements", show_lines=True)
        table.add_column("Characteristic")
        table.add_column("Nominal", justify="right")
        table.add_column("Lower", justify="right")
        table.add_column("Upper", justify="right")
        table.add_column("Actual", justify="right")
        table.add_column("Deviation", justify="right")
        table.add_column("Dev %", justify="right")
        table.add_column("Unit")
        table.add_column("Spec")

        for m in record.measurements:
            table.add_row(
                m.characteristic,
                f"{m.nominal:.4f}",
                f"{m.tolerance_lower:.4f}",
                f"{m.tolerance_upper:.4f}",
                f"{m.actual:.4f}",
                f"{m.deviation:+.6f}",
                f"{m.deviation_pct:.2f}%",
                m.unit,
                _bool_style(m.in_spec),
            )

        console.print(table)
    else:
        console.print("[dim]No measurements recorded yet.[/dim]")


# ── sampling-plan ─────────────────────────────────────────────────────


@inspect_app.command("sampling-plan")
def inspection_sampling_plan(
    lot_size: int = typer.Option(..., "--lot-size", help="Number of units in the lot"),
    aql: float = typer.Option(..., "--aql", help="Acceptable quality level"),
    level: str = typer.Option("II", "--level", help="Inspection level (S-1..S-4, I, II, III)"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Calculate an AQL sampling plan per ANSI/ASQ Z1.4."""
    from solace_manufacturing.inspection.sampling import get_sampling_plan

    try:
        plan = get_sampling_plan(lot_size=lot_size, aql=aql, inspection_level=level)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(plan.model_dump_json())
        return

    table = Table(title="AQL Sampling Plan (ANSI/ASQ Z1.4)", show_lines=True)
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Lot size", str(plan.lot_size))
    table.add_row("AQL", str(plan.aql))
    table.add_row("Inspection level", plan.inspection_level)
    table.add_row("Sample-size code", plan.sample_size_code)
    table.add_row("Sample size", f"[bold]{plan.sample_size}[/bold]")
    table.add_row("Accept number (Ac)", f"[green]{plan.accept_number}[/green]")
    table.add_row("Reject number (Re)", f"[red]{plan.reject_number}[/red]")

    console.print(table)

    console.print(
        f"\n[dim]Inspect [bold]{plan.sample_size}[/bold] units from the lot of "
        f"{plan.lot_size}. Accept if defectives <= {plan.accept_number}; "
        f"reject if defectives >= {plan.reject_number}.[/dim]"
    )
