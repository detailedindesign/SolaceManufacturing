"""Dashboard command -- launch the FastAPI + HTMX quality dashboard."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.panel import Panel

console = Console()
dashboard_app = typer.Typer(help="Launch the SolaceManufacturing web dashboard.")


@dashboard_app.callback(invoke_without_command=True)
def dashboard(
    host: str = typer.Option("127.0.0.1", "--host", help="Host address to bind to"),
    port: int = typer.Option(8050, "--port", help="Port number to bind to"),
    debug: bool = typer.Option(False, "--debug", help="Enable debug mode"),
) -> None:
    """Start the SolaceManufacturing web dashboard.

    The dashboard provides real-time visibility into inspections,
    SPC charts, supplier scorecards, and compliance status.

    Requires the 'dashboard' extras to be installed:
        pip install solace-manufacturing[dashboard]
    """
    # Check if dashboard dependencies are available
    missing: list[str] = []

    try:
        import fastapi  # noqa: F401
    except ImportError:
        missing.append("fastapi")

    try:
        import uvicorn  # noqa: F401
    except ImportError:
        missing.append("uvicorn[standard]")

    try:
        import jinja2  # noqa: F401
    except ImportError:
        missing.append("jinja2")

    if missing:
        console.print(
            Panel(
                "[bold red]Missing dashboard dependencies[/bold red]\n\n"
                "The following packages are required but not installed:\n"
                + "\n".join(f"  - [cyan]{pkg}[/cyan]" for pkg in missing)
                + "\n\n"
                f"Install them with:\n\n"
                f"  [bold]pip install solace-manufacturing\\[dashboard\\][/bold]\n\n"
                f"Or install individually:\n\n"
                f"  [bold]pip install {' '.join(missing)}[/bold]",
                title="Dashboard Setup Required",
                border_style="red",
            )
        )
        raise typer.Exit(1)

    # Launch the dashboard
    console.print(
        Panel(
            f"[bold green]Starting SolaceManufacturing Dashboard[/bold green]\n\n"
            f"  Host  : [cyan]{host}[/cyan]\n"
            f"  Port  : [cyan]{port}[/cyan]\n"
            f"  Debug : {'enabled' if debug else 'disabled'}\n\n"
            f"  Open [bold]http://{host}:{port}[/bold] in your browser.\n"
            f"  Press [bold]Ctrl+C[/bold] to stop.",
            title="Dashboard",
            border_style="green",
        )
    )

    try:
        import uvicorn

        from solace_manufacturing.dashboard.app import create_app

        app = create_app()
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="debug" if debug else "info",
        )
    except ImportError:
        console.print(
            "[yellow]Dashboard application module not found.[/yellow]\n"
            "The dashboard module is under development.\n\n"
            "Ensure [bold]solace_manufacturing.dashboard.app[/bold] exists with a "
            "[bold]create_app()[/bold] factory function."
        )
        raise typer.Exit(1) from None
    except KeyboardInterrupt:
        console.print("\n[dim]Dashboard stopped.[/dim]")
    except Exception as exc:
        console.print(f"[red]Dashboard error:[/red] {exc}")
        raise typer.Exit(1) from None
