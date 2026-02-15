"""Traceability commands — lot management, transformations, and trace trees."""

from __future__ import annotations

import json
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.tree import Tree

console = Console()
trace_app = typer.Typer(help="Material traceability and lot genealogy.")


# ── helpers ───────────────────────────────────────────────────────────


def _status_style(status: str) -> str:
    styles = {
        "received": "[cyan]received[/cyan]",
        "in_process": "[yellow]in_process[/yellow]",
        "finished": "[green]finished[/green]",
        "shipped": "[blue]shipped[/blue]",
        "quarantined": "[bold red]quarantined[/bold red]",
    }
    return styles.get(status, status)


def _build_rich_tree(
    parent: Tree,
    nodes: list[Any],
) -> None:
    """Recursively build a Rich Tree from TraceNode objects."""
    for node in nodes:
        label = f"[cyan]{node.lot_number}[/cyan] (PN: {node.part_number})"
        if node.process:
            label += f" via [yellow]{node.process}[/yellow]"
        if node.timestamp:
            label += f" [{node.timestamp.strftime('%Y-%m-%d %H:%M')}]"

        child = parent.add(label)
        if node.children:
            _build_rich_tree(child, node.children)


def _trace_nodes_to_dicts(nodes: list[Any]) -> list[dict[str, Any]]:
    """Recursively convert TraceNode objects to dict[str, Any]s for JSON output."""
    result = []
    for node in nodes:
        d = {
            "lot_id": node.lot_id,
            "lot_number": node.lot_number,
            "part_number": node.part_number,
            "depth": node.depth,
            "direction": node.direction,
            "process": node.process,
            "timestamp": str(node.timestamp) if node.timestamp else None,
        }
        if node.children:
            d["children"] = _trace_nodes_to_dicts(node.children)
        result.append(d)
    return result


# ── add-lot ───────────────────────────────────────────────────────────


@trace_app.command("add-lot")
def trace_add_lot(
    number: str = typer.Option(..., "--number", help="Unique lot number (e.g. LOT-001)"),
    part: str = typer.Option(..., "--part", help="Part number"),
    qty: float = typer.Option(0.0, "--qty", help="Quantity"),
    unit: str = typer.Option("pcs", "--unit", help="Unit of measure"),
    supplier_id: str | None = typer.Option(None, "--supplier-id", help="Supplier ID"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Register a new material lot in the traceability system."""
    from solace_manufacturing.traceability.service import TraceabilityService

    svc = TraceabilityService()
    try:
        detail = svc.create_lot(
            lot_number=number,
            part_number=part,
            quantity=qty,
            unit=unit,
            supplier_id=supplier_id,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]Lot registered[/bold green]\n\n"
            f"  ID          : [cyan]{detail.id}[/cyan]\n"
            f"  Lot number  : {detail.lot_number}\n"
            f"  Part number : {detail.part_number}\n"
            f"  Quantity    : {detail.quantity} {detail.unit}\n"
            f"  Supplier    : {detail.supplier_id or '(none)'}\n"
            f"  Status      : {_status_style(detail.status)}",
            title="New Lot",
            border_style="green",
        )
    )


# ── transform ─────────────────────────────────────────────────────────


@trace_app.command("transform")
def trace_transform(
    inputs: str = typer.Option(
        ...,
        "--inputs",
        help="Comma-separated input lot IDs or lot numbers",
    ),
    output: str = typer.Option(..., "--output", help="Output lot ID or lot number"),
    process: str = typer.Option(..., "--process", help="Process name (e.g. 'CNC Machining')"),
    operator: str = typer.Option("", "--operator", help="Operator name"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Record a transformation from input lots to an output lot."""
    from solace_manufacturing.traceability.genealogy import LotGenealogy
    from solace_manufacturing.traceability.service import TraceabilityService

    svc = TraceabilityService()

    # Resolve lot numbers to IDs if needed
    input_ids: list[str] = []
    for lot_ref in inputs.split(","):
        lot_ref = lot_ref.strip()
        if not lot_ref:
            continue
        try:
            # Try treating it as a lot number first
            lot_detail = svc.get_lot_by_number(lot_ref)
            input_ids.append(lot_detail.id)
        except ValueError:
            # Assume it is already an ID
            input_ids.append(lot_ref)

    # Resolve output
    try:
        output_detail = svc.get_lot_by_number(output)
        output_id = output_detail.id
    except ValueError:
        output_id = output

    genealogy = LotGenealogy()
    try:
        detail = genealogy.record_transformation(
            input_lot_ids=input_ids,
            output_lot_id=output_id,
            process_name=process,
            operator=operator,
        )
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(detail.model_dump_json())
        return

    console.print(
        Panel(
            f"[bold green]Transformation recorded[/bold green]\n\n"
            f"  ID        : [cyan]{detail.id}[/cyan]\n"
            f"  Process   : {detail.process_name}\n"
            f"  Inputs    : {', '.join(detail.input_lot_ids)}\n"
            f"  Output    : {detail.output_lot_id}\n"
            f"  Operator  : {detail.operator or '(none)'}\n"
            f"  Timestamp : {detail.timestamp}",
            title="Transformation",
            border_style="green",
        )
    )


# ── forward ───────────────────────────────────────────────────────────


@trace_app.command("forward")
def trace_forward(
    lot_ref: str = typer.Argument(..., help="Lot ID or lot number to trace forward from"),
    max_depth: int = typer.Option(10, "--max-depth", help="Maximum trace depth"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Forward trace -- show everything produced FROM this lot."""
    from solace_manufacturing.traceability.genealogy import LotGenealogy
    from solace_manufacturing.traceability.service import TraceabilityService

    svc = TraceabilityService()

    # Resolve lot number to ID if needed
    try:
        lot_detail = svc.get_lot_by_number(lot_ref)
        lot_id = lot_detail.id
    except ValueError:
        lot_id = lot_ref

    genealogy = LotGenealogy()
    try:
        result = genealogy.trace_forward(lot_id=lot_id, max_depth=max_depth)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "origin_lot_id": result.origin_lot_id,
            "origin_lot_number": result.origin_lot_number,
            "direction": result.direction,
            "total_lots_affected": result.total_lots_affected,
            "nodes": _trace_nodes_to_dicts(result.nodes),
        }
        console.print_json(json.dumps(data, default=str))
        return

    console.print(
        Panel(
            f"Origin: [cyan]{result.origin_lot_number}[/cyan] ({result.origin_lot_id})\n"
            f"Direction: [green]Forward (downstream)[/green]\n"
            f"Total lots affected: {result.total_lots_affected}",
            title="Forward Trace",
            border_style="green",
        )
    )

    if result.nodes:
        tree = Tree(f"[bold cyan]{result.origin_lot_number}[/bold cyan] (origin)")
        _build_rich_tree(tree, result.nodes)
        console.print(tree)
    else:
        console.print("[dim]No downstream lots found.[/dim]")


# ── backward ──────────────────────────────────────────────────────────


@trace_app.command("backward")
def trace_backward(
    lot_ref: str = typer.Argument(..., help="Lot ID or lot number to trace backward from"),
    max_depth: int = typer.Option(10, "--max-depth", help="Maximum trace depth"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Backward trace -- show all source lots that went INTO this lot."""
    from solace_manufacturing.traceability.genealogy import LotGenealogy
    from solace_manufacturing.traceability.service import TraceabilityService

    svc = TraceabilityService()

    # Resolve lot number to ID if needed
    try:
        lot_detail = svc.get_lot_by_number(lot_ref)
        lot_id = lot_detail.id
    except ValueError:
        lot_id = lot_ref

    genealogy = LotGenealogy()
    try:
        result = genealogy.trace_backward(lot_id=lot_id, max_depth=max_depth)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "origin_lot_id": result.origin_lot_id,
            "origin_lot_number": result.origin_lot_number,
            "direction": result.direction,
            "total_lots_affected": result.total_lots_affected,
            "nodes": _trace_nodes_to_dicts(result.nodes),
        }
        console.print_json(json.dumps(data, default=str))
        return

    console.print(
        Panel(
            f"Origin: [cyan]{result.origin_lot_number}[/cyan] ({result.origin_lot_id})\n"
            f"Direction: [yellow]Backward (upstream)[/yellow]\n"
            f"Total lots affected: {result.total_lots_affected}",
            title="Backward Trace",
            border_style="yellow",
        )
    )

    if result.nodes:
        tree = Tree(f"[bold cyan]{result.origin_lot_number}[/bold cyan] (origin)")
        _build_rich_tree(tree, result.nodes)
        console.print(tree)
    else:
        console.print("[dim]No upstream lots found.[/dim]")


# ── tree ──────────────────────────────────────────────────────────────


@trace_app.command("tree")
def trace_tree(
    lot_ref: str = typer.Argument(..., help="Lot ID or lot number to display genealogy for"),
    max_depth: int = typer.Option(10, "--max-depth", help="Maximum trace depth"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Display the full lot genealogy tree (both upstream and downstream)."""
    from solace_manufacturing.traceability.genealogy import LotGenealogy
    from solace_manufacturing.traceability.service import TraceabilityService

    svc = TraceabilityService()

    # Resolve lot number to ID if needed
    try:
        lot_detail = svc.get_lot_by_number(lot_ref)
        lot_id = lot_detail.id
        lot_number = lot_detail.lot_number
        part_number = lot_detail.part_number
    except ValueError:
        lot_id = lot_ref
        lot_number = lot_ref
        part_number = ""

    genealogy = LotGenealogy()
    try:
        forward_result = genealogy.trace_forward(lot_id=lot_id, max_depth=max_depth)
        backward_result = genealogy.trace_backward(lot_id=lot_id, max_depth=max_depth)
    except ValueError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "lot_id": lot_id,
            "lot_number": lot_number,
            "part_number": part_number,
            "upstream": {
                "total_lots": backward_result.total_lots_affected,
                "nodes": _trace_nodes_to_dicts(backward_result.nodes),
            },
            "downstream": {
                "total_lots": forward_result.total_lots_affected,
                "nodes": _trace_nodes_to_dicts(forward_result.nodes),
            },
        }
        console.print_json(json.dumps(data, default=str))
        return

    # Build combined tree
    tree = Tree(
        f"[bold cyan]{lot_number}[/bold cyan] (PN: {part_number})"
        if part_number
        else f"[bold cyan]{lot_number}[/bold cyan]"
    )

    # Upstream branch
    if backward_result.nodes:
        upstream = tree.add(
            f"[yellow]Upstream ({backward_result.total_lots_affected} lots)[/yellow]"
        )
        _build_rich_tree(upstream, backward_result.nodes)
    else:
        tree.add("[dim]No upstream lots[/dim]")

    # Downstream branch
    if forward_result.nodes:
        downstream = tree.add(
            f"[green]Downstream ({forward_result.total_lots_affected} lots)[/green]"
        )
        _build_rich_tree(downstream, forward_result.nodes)
    else:
        tree.add("[dim]No downstream lots[/dim]")

    console.print(
        Panel(
            f"Lot: [cyan]{lot_number}[/cyan]\n"
            f"Upstream lots : {backward_result.total_lots_affected}\n"
            f"Downstream lots : {forward_result.total_lots_affected}",
            title="Lot Genealogy",
            border_style="cyan",
        )
    )
    console.print(tree)
