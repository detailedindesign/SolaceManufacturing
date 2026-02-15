"""Configuration commands — init wizard, show, set, and SolaceSentry setup."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from solace_manufacturing.core.config import Settings, get_settings
from solace_manufacturing.core.database import init_db, run_migrations

console = Console()
config_app = typer.Typer(help="Manage SolaceManufacturing configuration.")

# ── vertical -> default standard mapping ──────────────────────────────

_VERTICAL_STANDARD_MAP: dict[str, str] = {
    "cnc": "iso9001",
    "metal": "iso9001",
    "injection_molding": "iso9001",
    "electronics": "iso9001",
    "food": "iso9001",
    "automotive": "iatf16949",
    "aerospace": "as9100",
    "general": "iso9001",
}

_VERTICALS = [
    "CNC/Metal",
    "Injection Molding",
    "Electronics",
    "Food",
    "Automotive",
    "Aerospace",
    "General",
]


# ── init ──────────────────────────────────────────────────────────────


@config_app.command("init")
def config_init() -> None:
    """Interactive first-time setup wizard."""
    console.print(
        Panel(
            "[bold cyan]SolaceManufacturing Setup Wizard[/bold cyan]\n\n"
            "This will walk you through configuring your manufacturing QA toolkit.\n"
            "Press [bold]Ctrl+C[/bold] at any time to abort.",
            title="Welcome",
            border_style="cyan",
        )
    )

    # Company name
    company_name = Prompt.ask(
        "[bold]Company name[/bold]",
        default="My Manufacturing Co.",
    )

    # Manufacturing vertical
    console.print("\n[bold]Manufacturing vertical:[/bold]")
    for i, v in enumerate(_VERTICALS, 1):
        console.print(f"  [cyan]{i}[/cyan]. {v}")
    vertical_choice = Prompt.ask(
        "Select vertical",
        choices=[str(i) for i in range(1, len(_VERTICALS) + 1)],
        default="7",
    )
    vertical_label = _VERTICALS[int(vertical_choice) - 1]
    vertical_key = vertical_label.lower().replace("/", "_").replace(" ", "_")
    # Normalise a few keys
    if vertical_key == "cnc_metal":
        vertical_key = "cnc"
    default_standard = _VERTICAL_STANDARD_MAP.get(vertical_key, "iso9001")
    console.print(f"  Default compliance standard: [green]{default_standard}[/green]")

    # Default unit
    default_unit = Prompt.ask(
        "[bold]Default measurement unit[/bold]",
        default="mm",
    )

    # Default inspector
    default_inspector = Prompt.ask(
        "[bold]Default inspector name[/bold]",
        default="",
    )

    # SolaceSentry API key (optional)
    api_key = ""
    if Confirm.ask("[bold]Do you have a SolaceSentry API key?[/bold]", default=False):
        api_key = Prompt.ask("[bold]SolaceSentry API key[/bold]")

    # ── Persist ──────────────────────────────────────────────────────
    settings = Settings()
    settings.manufacturing.company_name = company_name
    settings.manufacturing.vertical = vertical_key
    settings.manufacturing.standard = default_standard
    settings.manufacturing.default_unit = default_unit
    settings.manufacturing.default_inspector = default_inspector

    if api_key:
        settings.sentry.api_key = api_key

    settings.save()

    # Create database tables via Alembic migrations (fall back to create_all)
    try:
        run_migrations()
    except Exception:
        init_db()

    console.print()
    console.print(
        Panel(
            f"[green bold]Configuration saved![/green bold]\n\n"
            f"  Config file : [dim]{settings.config_file}[/dim]\n"
            f"  Database    : [dim]{settings.db_path}[/dim]\n"
            f"  Company     : {company_name}\n"
            f"  Vertical    : {vertical_label}\n"
            f"  Standard    : {default_standard}\n"
            f"  Unit        : {default_unit}\n\n"
            "Run [bold cyan]solace config show[/bold cyan] to review your settings.",
            title="Setup Complete",
            border_style="green",
        )
    )


# ── show ──────────────────────────────────────────────────────────────


@config_app.command("show")
def config_show(
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Display current configuration."""
    try:
        settings = get_settings()
    except Exception as exc:
        console.print(f"[red]Error loading configuration:[/red] {exc}")
        console.print("Run [bold cyan]solace config init[/bold cyan] to create a configuration.")
        raise typer.Exit(1) from None

    if format == "json":
        data = {
            "config_dir": str(settings.config_dir),
            "data_dir": str(settings.data_dir),
            "database_url": settings.database_url,
            "translation_engine": settings.translation_engine,
            "translation_model": settings.translation_model,
            "sentry": {
                "api_key": "***" if settings.sentry.api_key else "(not set)",
                "base_url": settings.sentry.base_url,
                "project_id": settings.sentry.project_id or "(not set)",
            },
            "manufacturing": {
                "company_name": settings.manufacturing.company_name,
                "vertical": settings.manufacturing.vertical,
                "standard": settings.manufacturing.standard,
                "default_unit": settings.manufacturing.default_unit,
                "default_inspector": settings.manufacturing.default_inspector,
            },
        }
        console.print_json(json.dumps(data))
        return

    table = Table(title="SolaceManufacturing Configuration", show_lines=True)
    table.add_column("Setting", style="cyan", no_wrap=True)
    table.add_column("Value", style="white")

    table.add_row("Config directory", str(settings.config_dir))
    table.add_row("Data directory", str(settings.data_dir))
    table.add_row("Database URL", settings.database_url)
    table.add_row("Company name", settings.manufacturing.company_name or "(not set)")
    table.add_row("Vertical", settings.manufacturing.vertical)
    table.add_row("Compliance standard", settings.manufacturing.standard)
    table.add_row("Default unit", settings.manufacturing.default_unit)
    table.add_row("Default inspector", settings.manufacturing.default_inspector or "(not set)")
    table.add_row("Translation engine", settings.translation_engine)
    table.add_row("Translation model", settings.translation_model)
    table.add_row(
        "SolaceSentry API key",
        "[green]configured[/green]" if settings.sentry.api_key else "[dim]not set[/dim]",
    )
    table.add_row("SolaceSentry base URL", settings.sentry.base_url)
    table.add_row("SolaceSentry project ID", settings.sentry.project_id or "(not set)")

    console.print(table)


# ── set ───────────────────────────────────────────────────────────────

_SETTABLE_KEYS = {
    "company_name",
    "vertical",
    "standard",
    "default_unit",
    "default_inspector",
    "translation_engine",
    "translation_model",
    "sentry.api_key",
    "sentry.base_url",
    "sentry.project_id",
}


@config_app.command("set")
def config_set(
    key: str = typer.Argument(
        ...,
        help="Configuration key. One of: " + ", ".join(sorted(_SETTABLE_KEYS)),
    ),
    value: str = typer.Argument(..., help="New value for the key."),
) -> None:
    """Set a configuration value."""
    if key not in _SETTABLE_KEYS:
        console.print(
            f"[red]Unknown configuration key:[/red] {key}\n"
            f"Valid keys: {', '.join(sorted(_SETTABLE_KEYS))}"
        )
        raise typer.Exit(1)

    try:
        settings = get_settings()
    except Exception:
        settings = Settings()

    # Apply the value
    if key.startswith("sentry."):
        sentry_field = key.split(".", 1)[1]
        setattr(settings.sentry, sentry_field, value)
    elif key in {"translation_engine", "translation_model"}:
        setattr(settings, key, value)
    else:
        setattr(settings.manufacturing, key, value)

    settings.save()
    console.print(f"[green]Set[/green] [cyan]{key}[/cyan] = {value}")


# ── setup-sentry ──────────────────────────────────────────────────────


@config_app.command("setup-sentry")
def setup_sentry(
    api_key: str = typer.Option(..., "--api-key", help="SolaceSentry API key"),
    base_url: str | None = typer.Option(None, "--base-url", help="SolaceSentry API base URL"),
    project_id: str | None = typer.Option(None, "--project-id", help="SolaceSentry project ID"),
) -> None:
    """Configure SolaceSentry API connection."""
    try:
        settings = get_settings()
    except Exception:
        settings = Settings()

    settings.sentry.api_key = api_key
    if base_url is not None:
        settings.sentry.base_url = base_url
    if project_id is not None:
        settings.sentry.project_id = project_id

    settings.save()

    console.print(
        Panel(
            f"[green bold]SolaceSentry API configured![/green bold]\n\n"
            f"  API key    : ***{api_key[-4:] if len(api_key) > 4 else '****'}\n"
            f"  Base URL   : {settings.sentry.base_url}\n"
            f"  Project ID : {settings.sentry.project_id or '(not set)'}",
            title="SolaceSentry Setup",
            border_style="green",
        )
    )
