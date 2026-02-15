"""Translation commands — text, document, and glossary management."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()
translate_app = typer.Typer(help="Manufacturing translation tools.")
glossary_sub = typer.Typer(help="Manage manufacturing glossary terms.")
translate_app.add_typer(glossary_sub, name="glossary")


# ── text ──────────────────────────────────────────────────────────────


@translate_app.command("text")
def translate_text(
    text: str = typer.Option(..., "--text", help="Text to translate"),
    from_lang: str = typer.Option("en", "--from", help="Source language code (ISO 639-1)"),
    to_lang: str = typer.Option("zh", "--to", help="Target language code (ISO 639-1)"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Translate manufacturing text between languages."""
    from solace_manufacturing.translation.glossary import ManufacturingGlossary
    from solace_manufacturing.translation.service import TranslationService

    try:
        glossary = ManufacturingGlossary(source_lang=from_lang, target_lang=to_lang)
        svc = TranslationService(glossary=glossary)
        result = svc.translate(
            text=text,
            source_lang=from_lang,
            target_lang=to_lang,
        )
    except Exception as exc:
        console.print(f"[red]Translation error:[/red] {exc}")
        raise typer.Exit(1) from None

    if format == "json":
        console.print_json(result.model_dump_json())
        return

    console.print(
        Panel(
            f"[dim]Source ({result.source_lang}):[/dim]\n"
            f"  {result.source_text}\n\n"
            f"[dim]Translation ({result.target_lang}):[/dim]\n"
            f"  [bold]{result.translated_text}[/bold]\n\n"
            f"[dim]Engine: {result.engine}[/dim]"
            + (
                f"\n[dim]Glossary terms applied: {', '.join(result.glossary_terms_applied)}[/dim]"
                if result.glossary_terms_applied
                else ""
            )
            + (
                f"\n[dim]Confidence: {result.confidence:.2f}[/dim]"
                if result.confidence is not None
                else ""
            ),
            title="Translation",
            border_style="cyan",
        )
    )


# ── document ──────────────────────────────────────────────────────────


@translate_app.command("document")
def translate_document(
    input_file: str = typer.Option(..., "--input", help="Path to input JSON document"),
    doc_type: str = typer.Option(
        "general",
        "--type",
        help="Document type: po, ncr, quality_report, scar_letter, general",
    ),
    from_lang: str = typer.Option("en", "--from", help="Source language code"),
    to_lang: str = typer.Option("zh", "--to", help="Target language code"),
    output_file: str | None = typer.Option(
        None,
        "--output",
        help="Output file path (prints to console if omitted)",
    ),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Translate a structured document file."""
    from solace_manufacturing.translation.glossary import ManufacturingGlossary
    from solace_manufacturing.translation.service import TranslationService

    path = Path(input_file)
    if not path.exists():
        console.print(f"[red]Input file not found:[/red] {input_file}")
        raise typer.Exit(1)

    try:
        doc_data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        console.print(f"[red]Invalid JSON in input file:[/red] {exc}")
        raise typer.Exit(1) from None

    # Load the appropriate document template model
    doc_model: Any = None
    try:
        if doc_type == "po":
            from solace_manufacturing.translation.templates.purchase_order import PurchaseOrder

            doc_model = PurchaseOrder(**doc_data)
        elif doc_type == "ncr":
            from solace_manufacturing.translation.templates.ncr import NCR

            doc_model = NCR(**doc_data)
        elif doc_type == "quality_report":
            from solace_manufacturing.translation.templates.quality_report import QualityReport

            doc_model = QualityReport(**doc_data)
        elif doc_type == "scar_letter":
            from solace_manufacturing.translation.templates.scar_letter import SCARLetter

            doc_model = SCARLetter(**doc_data)
    except ImportError:
        console.print(
            f"[yellow]Document template '{doc_type}' not available. "
            f"Falling back to field-by-field translation.[/yellow]"
        )
    except Exception as exc:
        console.print(f"[red]Error loading document:[/red] {exc}")
        raise typer.Exit(1) from None

    try:
        glossary = ManufacturingGlossary(source_lang=from_lang, target_lang=to_lang)
        svc = TranslationService(glossary=glossary)

        if doc_model is not None:
            result = svc.translate_document(
                document=doc_model,
                source_lang=from_lang,
                target_lang=to_lang,
            )
            translated_data: dict[str, Any] = {
                "source_lang": result.source_lang,
                "target_lang": result.target_lang,
                "engine": result.engine,
                "fields": {
                    k: {
                        "source": v.source_text,
                        "translated": v.translated_text,
                    }
                    for k, v in result.translated_fields.items()
                },
            }
        else:
            # Fallback: translate each string field in the JSON
            translated_data = {"source_lang": from_lang, "target_lang": to_lang, "fields": {}}
            for key, value in doc_data.items():
                if isinstance(value, str) and value.strip():
                    tr = svc.translate(
                        text=value,
                        source_lang=from_lang,
                        target_lang=to_lang,
                    )
                    translated_data["fields"][key] = {
                        "source": tr.source_text,
                        "translated": tr.translated_text,
                    }
                    translated_data["engine"] = tr.engine

    except Exception as exc:
        console.print(f"[red]Translation error:[/red] {exc}")
        raise typer.Exit(1) from None

    output_json = json.dumps(translated_data, ensure_ascii=False, indent=2)

    if output_file:
        Path(output_file).write_text(output_json, encoding="utf-8")
        console.print(f"[green]Translated document saved to:[/green] {output_file}")
        return

    if format == "json":
        console.print_json(output_json)
        return

    # Display as a table
    console.print(
        Panel(
            f"[dim]Source language:[/dim] {from_lang}\n"
            f"[dim]Target language:[/dim] {to_lang}\n"
            f"[dim]Document type:[/dim] {doc_type}\n"
            f"[dim]Engine:[/dim] {translated_data.get('engine', 'unknown')}",
            title="Document Translation",
            border_style="cyan",
        )
    )

    if translated_data.get("fields"):
        table = Table(title="Translated Fields", show_lines=True)
        table.add_column("Field", style="cyan")
        table.add_column("Source")
        table.add_column("Translation")

        for field_name, field_data in translated_data["fields"].items():
            source_preview = str(field_data["source"])[:60]
            translated_preview = str(field_data["translated"])[:60]
            table.add_row(field_name, source_preview, translated_preview)

        console.print(table)


# ═══════════════════════════════════════════════════════════════════════
# Glossary sub-commands
# ═══════════════════════════════════════════════════════════════════════


@glossary_sub.command("list")
def glossary_list(
    from_lang: str = typer.Option("en", "--from", help="Source language code"),
    to_lang: str = typer.Option("zh", "--to", help="Target language code"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """List glossary terms for a language pair."""
    from solace_manufacturing.translation.glossary import ManufacturingGlossary

    glossary = ManufacturingGlossary(source_lang=from_lang, target_lang=to_lang)
    terms = glossary.list_terms()

    if format == "json":
        console.print_json(json.dumps(terms, ensure_ascii=False))
        return

    if not terms:
        console.print(
            f"[dim]No glossary terms found for {from_lang} -> {to_lang}.[/dim]\n"
            f"Use [bold]solace translate glossary add[/bold] to add terms."
        )
        return

    table = Table(title=f"Manufacturing Glossary ({from_lang} -> {to_lang})", show_lines=True)
    table.add_column("Source Term", style="cyan")
    table.add_column("Translation")

    for source, target in sorted(terms.items()):
        table.add_row(source, target)

    console.print(table)
    console.print(f"\n[dim]Total terms: {len(terms)}[/dim]")


@glossary_sub.command("add")
def glossary_add(
    from_lang: str = typer.Option("en", "--from", help="Source language code"),
    to_lang: str = typer.Option("zh", "--to", help="Target language code"),
    term: str = typer.Option(..., "--term", help="Source-language term"),
    translation: str = typer.Option(..., "--translation", help="Target-language translation"),
    format: str | None = typer.Option(None, "--format", help="Output format: json"),
) -> None:
    """Add a term to the manufacturing glossary."""
    from solace_manufacturing.translation.glossary import _DATA_DIR, ManufacturingGlossary

    glossary = ManufacturingGlossary(source_lang=from_lang, target_lang=to_lang)
    glossary.add_term(source_term=term, target_term=translation)

    # Persist to file
    glossary_path = _DATA_DIR / f"{from_lang}_{to_lang}.json"
    try:
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        # Load existing, merge, and save
        existing: dict[str, str] = {}
        if glossary_path.exists():
            existing = json.loads(glossary_path.read_text(encoding="utf-8"))
        existing[term.lower()] = translation
        glossary_path.write_text(
            json.dumps(existing, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as exc:
        console.print(f"[yellow]Term added to memory but could not persist to file:[/yellow] {exc}")
        if format != "json":
            return

    if format == "json":
        console.print_json(
            json.dumps(
                {
                    "source_lang": from_lang,
                    "target_lang": to_lang,
                    "term": term,
                    "translation": translation,
                },
                ensure_ascii=False,
            )
        )
        return

    console.print(
        f"[green]Added glossary term:[/green] "
        f"[cyan]{term}[/cyan] -> [bold]{translation}[/bold] "
        f"({from_lang} -> {to_lang})"
    )
