"""SPC commands — control charts, capability analysis, and detection rules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
spc_app = typer.Typer(help="Statistical Process Control tools.")

# ── chart-type registry ───────────────────────────────────────────────

_CHART_TYPES = {
    "xbar-r": "X-bar and R chart (subgrouped, size 2-10)",
    "xbar-s": "X-bar and S chart (subgrouped, size >= 2)",
    "imr": "Individuals and Moving Range chart",
    "p": "Proportion defective (p) chart",
    "np": "Number of defectives (np) chart",
    "c": "Count of defects (c) chart",
    "u": "Defects per unit (u) chart",
}


# ── data parsing helpers ──────────────────────────────────────────────


def _parse_csv_data(data_str: str) -> list[float]:
    """Parse a comma-separated string of numbers."""
    try:
        return [float(x.strip()) for x in data_str.split(",") if x.strip()]
    except ValueError as exc:
        console.print(f"[red]Error parsing data:[/red] {exc}")
        raise typer.Exit(1) from None


def _load_data_file(filepath: str) -> list[float]:
    """Load numeric data from a file (one value per line, or CSV)."""
    path = Path(filepath)
    if not path.exists():
        console.print(f"[red]File not found:[/red] {filepath}")
        raise typer.Exit(1)

    text = path.read_text().strip()
    # Try JSON array first
    if text.startswith("["):
        try:
            return [float(x) for x in json.loads(text)]
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    # Try CSV or one-per-line
    values: list[float] = []
    for line in text.splitlines():
        for token in line.split(","):
            token = token.strip()
            if token:
                try:
                    values.append(float(token))
                except ValueError:
                    continue
    if not values:
        console.print(f"[red]No numeric data found in:[/red] {filepath}")
        raise typer.Exit(1)
    return values


def _severity_style(severity: str) -> str:
    if severity == "violation":
        return "[bold red]VIOLATION[/bold red]"
    return "[yellow]WARNING[/yellow]"


# ── chart command ─────────────────────────────────────────────────────


@spc_app.command("chart")
def spc_chart(
    chart_type: str = typer.Argument(
        ...,
        help=f"Chart type: {', '.join(_CHART_TYPES)}",
    ),
    data: str | None = typer.Option(None, "--data", help="Comma-separated data values"),
    import_file: str | None = typer.Option(None, "--import", help="Import data from file"),
    subgroup_size: int | None = typer.Option(
        None,
        "--subgroup-size",
        "-n",
        help="Subgroup size (for xbar-r, xbar-s, np)",
    ),
    sample_sizes: str | None = typer.Option(
        None,
        "--sample-sizes",
        help="Comma-separated sample sizes (for p, u charts)",
    ),
    rules: str | None = typer.Option(
        None,
        "--rules",
        help="Detection rules: western_electric or nelson",
    ),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Generate a control chart and evaluate detection rules."""
    import numpy as np

    from solace_manufacturing.spc.charts import (
        CChart,
        IMRChart,
        NPChart,
        PChart,
        UChart,
        XBarRChart,
        XBarSChart,
    )

    chart_type = chart_type.lower().replace("_", "-")
    if chart_type not in _CHART_TYPES:
        console.print(
            f"[red]Unknown chart type:[/red] {chart_type}\n"
            f"Supported types: {', '.join(_CHART_TYPES)}"
        )
        raise typer.Exit(1)

    # Load data
    if data is not None:
        raw_values = _parse_csv_data(data)
    elif import_file is not None:
        raw_values = _load_data_file(import_file)
    else:
        console.print("[red]Provide data via --data or --import.[/red]")
        raise typer.Exit(1)

    # Build and fit chart
    try:
        if chart_type == "xbar-r":
            if subgroup_size is None:
                console.print("[red]--subgroup-size is required for xbar-r charts.[/red]")
                raise typer.Exit(1)
            arr = np.array(raw_values).reshape(-1, subgroup_size)
            chart: Any = XBarRChart()
            chart.fit(arr)

        elif chart_type == "xbar-s":
            if subgroup_size is None:
                console.print("[red]--subgroup-size is required for xbar-s charts.[/red]")
                raise typer.Exit(1)
            arr = np.array(raw_values).reshape(-1, subgroup_size)
            chart = XBarSChart()
            chart.fit(arr)

        elif chart_type == "imr":
            chart = IMRChart()
            chart.fit(raw_values)

        elif chart_type == "p":
            if sample_sizes is None:
                console.print("[red]--sample-sizes is required for p charts.[/red]")
                raise typer.Exit(1)
            parsed_sizes = _parse_csv_data(sample_sizes)
            chart = PChart()
            chart.fit(raw_values, sample_sizes=parsed_sizes)

        elif chart_type == "np":
            if subgroup_size is None:
                console.print("[red]--subgroup-size is required for np charts.[/red]")
                raise typer.Exit(1)
            chart = NPChart()
            chart.fit(raw_values, sample_size=subgroup_size)

        elif chart_type == "c":
            chart = CChart()
            chart.fit(raw_values)

        elif chart_type == "u":
            if sample_sizes is None:
                console.print(
                    "[red]--sample-sizes (inspection units) is required for u charts.[/red]"
                )
                raise typer.Exit(1)
            parsed_units = _parse_csv_data(sample_sizes)
            chart = UChart()
            chart.fit(raw_values, inspection_units=parsed_units)

        else:
            console.print(f"[red]Chart type not implemented:[/red] {chart_type}")
            raise typer.Exit(1)

    except ValueError as exc:
        console.print(f"[red]Error fitting chart:[/red] {exc}")
        raise typer.Exit(1) from None

    # Get results
    limits = chart.control_limits()
    violations = chart.evaluate_rules(rules)
    chart_dict = chart.to_dict()

    if format == "json":
        output = chart_dict.copy()
        output["violations"] = [v.model_dump() for v in violations]
        console.print_json(json.dumps(output, default=str))
        return

    # Display chart type header
    console.print(
        Panel(
            f"[bold]{_CHART_TYPES[chart_type]}[/bold]\nData points: {len(raw_values)}",
            title=f"SPC: {chart_type.upper()}",
            border_style="cyan",
        )
    )

    # Control limits table
    limits_table = Table(title="Control Limits", show_lines=True)
    limits_table.add_column("Limit", style="cyan")
    limits_table.add_column("Value", justify="right")

    limits_table.add_row(
        "UCL (Upper Control Limit)",
        f"[red]{limits.ucl:.6f}[/red]",
    )
    limits_table.add_row(
        "CL  (Center Line)",
        f"[white]{limits.cl:.6f}[/white]",
    )
    limits_table.add_row(
        "LCL (Lower Control Limit)",
        f"[blue]{limits.lcl:.6f}[/blue]",
    )

    if limits.ucl_r is not None:
        limits_table.add_row("", "")
        limits_table.add_row("UCL (Range/S)", f"[red]{limits.ucl_r:.6f}[/red]")
        limits_table.add_row("CL  (Range/S)", f"[white]{limits.cl_r:.6f}[/white]")
        limits_table.add_row("LCL (Range/S)", f"[blue]{limits.lcl_r:.6f}[/blue]")

    console.print(limits_table)

    # Rule violations
    if violations:
        console.print()
        violations_table = Table(title="Rule Violations Detected", show_lines=True)
        violations_table.add_column("Severity")
        violations_table.add_column("Rule")
        violations_table.add_column("Description")
        violations_table.add_column("Points", justify="right")

        for v in violations:
            points_str = ", ".join(str(p) for p in v.points[:10])
            if len(v.points) > 10:
                points_str += f" ... (+{len(v.points) - 10} more)"
            violations_table.add_row(
                _severity_style(v.severity),
                v.rule_name,
                v.rule_description,
                points_str,
            )

        console.print(violations_table)
    else:
        console.print("\n[green]No rule violations detected. Process appears in control.[/green]")


# ── capability ────────────────────────────────────────────────────────


@spc_app.command("capability")
def spc_capability(
    data: str | None = typer.Option(None, "--data", help="Comma-separated data values"),
    import_file: str | None = typer.Option(None, "--import", help="Import data from file"),
    usl: float = typer.Option(..., "--usl", help="Upper specification limit"),
    lsl: float = typer.Option(..., "--lsl", help="Lower specification limit"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Calculate process capability indices (Cp/Cpk)."""
    import numpy as np

    # Load data
    if data is not None:
        values = _parse_csv_data(data)
    elif import_file is not None:
        values = _load_data_file(import_file)
    else:
        console.print("[red]Provide data via --data or --import.[/red]")
        raise typer.Exit(1)

    arr = np.array(values, dtype=float)
    if len(arr) < 2:
        console.print("[red]Need at least 2 data points for capability analysis.[/red]")
        raise typer.Exit(1)

    if usl <= lsl:
        console.print("[red]USL must be greater than LSL.[/red]")
        raise typer.Exit(1)

    mean = float(arr.mean())
    std = float(arr.std(ddof=1))

    if std == 0:
        console.print("[red]Standard deviation is zero; cannot compute capability indices.[/red]")
        raise typer.Exit(1)

    cp = (usl - lsl) / (6 * std)
    cpu = (usl - mean) / (3 * std)
    cpl = (mean - lsl) / (3 * std)
    cpk = min(cpu, cpl)

    # Assessment
    if cpk >= 1.33:
        assessment = "capable"
        assessment_display = "[bold green]Capable (Cpk >= 1.33)[/bold green]"
    elif cpk >= 1.00:
        assessment = "marginal"
        assessment_display = "[bold yellow]Marginal (1.00 <= Cpk < 1.33)[/bold yellow]"
    else:
        assessment = "not_capable"
        assessment_display = "[bold red]Not Capable (Cpk < 1.00)[/bold red]"

    result = {
        "cp": round(cp, 4),
        "cpk": round(cpk, 4),
        "cpu": round(cpu, 4),
        "cpl": round(cpl, 4),
        "usl": usl,
        "lsl": lsl,
        "mean": round(mean, 6),
        "std": round(std, 6),
        "n": len(arr),
        "assessment": assessment,
    }

    if format == "json":
        console.print_json(json.dumps(result))
        return

    table = Table(title="Process Capability Analysis", show_lines=True)
    table.add_column("Parameter", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("USL", f"{usl:.4f}")
    table.add_row("LSL", f"{lsl:.4f}")
    table.add_row("Mean", f"{mean:.6f}")
    table.add_row("Std Dev (s)", f"{std:.6f}")
    table.add_row("n", str(len(arr)))
    table.add_row("", "")
    table.add_row("Cp", f"[bold]{cp:.4f}[/bold]")
    table.add_row("Cpk", f"[bold]{cpk:.4f}[/bold]")
    table.add_row("Cpu", f"{cpu:.4f}")
    table.add_row("Cpl", f"{cpl:.4f}")
    table.add_row("", "")
    table.add_row("Assessment", assessment_display)

    console.print(table)


# ── rules ─────────────────────────────────────────────────────────────


@spc_app.command("rules")
def spc_rules(
    list_rules: bool = typer.Option(True, "--list", help="List available detection rules"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """List available SPC detection rules."""
    rules_data: list[dict[str, Any]] = [
        {
            "set": "Western Electric",
            "rules": [
                {
                    "name": "WE Rule 1",
                    "description": "1 point beyond 3-sigma",
                    "severity": "violation",
                },
                {
                    "name": "WE Rule 2",
                    "description": "2 of 3 consecutive points beyond 2-sigma on same side",
                    "severity": "warn",
                },
                {
                    "name": "WE Rule 3",
                    "description": "4 of 5 consecutive points beyond 1-sigma on same side",
                    "severity": "warn",
                },
                {
                    "name": "WE Rule 4",
                    "description": "8 consecutive points on same side of center line",
                    "severity": "warn",
                },
            ],
        },
        {
            "set": "Nelson",
            "rules": [
                {
                    "name": "Nelson Rule 1",
                    "description": "1 point beyond 3-sigma",
                    "severity": "violation",
                },
                {
                    "name": "Nelson Rule 2",
                    "description": "9 points in a row on same side of center",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 3",
                    "description": "6 points in a row steadily increasing or decreasing",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 4",
                    "description": "14 points in a row alternating up and down",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 5",
                    "description": "2 of 3 points beyond 2-sigma on same side",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 6",
                    "description": "4 of 5 points beyond 1-sigma on same side",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 7",
                    "description": "15 consecutive points within 1-sigma of center",
                    "severity": "warn",
                },
                {
                    "name": "Nelson Rule 8",
                    "description": "8 points beyond 1-sigma on either side with none within",
                    "severity": "warn",
                },
            ],
        },
    ]

    if format == "json":
        console.print_json(json.dumps(rules_data))
        return

    for ruleset in rules_data:
        table = Table(title=f"{ruleset['set']} Rules", show_lines=True)
        table.add_column("Rule", style="cyan")
        table.add_column("Description")
        table.add_column("Severity")

        for rule in ruleset["rules"]:
            table.add_row(
                rule["name"],
                rule["description"],
                _severity_style(rule["severity"]),
            )

        console.print(table)
        console.print()
