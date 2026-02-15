"""Supplier Corrective Action Request (SCAR) letter template.

Defines the :class:`SCARLetter` Pydantic model and a
:func:`render_bilingual` function that produces a side-by-side
bilingual SCAR letter for supplier quality communication.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from solace_manufacturing.translation.service import TranslationService


class SCARLetter(BaseModel):
    """Supplier Corrective Action Request letter.

    Attributes
    ----------
    scar_number:
        Unique SCAR identifier (e.g. ``SCAR-2026-0015``).
    supplier_name:
        Name of the supplier being notified.
    issue_description:
        Detailed description of the quality issue prompting the SCAR.
    required_actions:
        Actions required from the supplier (containment, root cause
        analysis, corrective action, etc.).
    due_date:
        Deadline for the supplier's response (ISO 8601 string).
    severity:
        Severity classification (e.g. ``minor``, ``major``,
        ``critical``).
    """

    scar_number: str
    supplier_name: str
    issue_description: str
    required_actions: str
    due_date: str
    severity: str


def render_bilingual(
    scar: SCARLetter,
    translation_service: TranslationService,
    source_lang: str,
    target_lang: str,
) -> str:
    """Render a bilingual SCAR letter.

    Parameters
    ----------
    scar:
        The SCAR letter to render.
    translation_service:
        An initialised :class:`TranslationService` instance.
    source_lang:
        ISO 639-1 code of the source language.
    target_lang:
        ISO 639-1 code of the target language.

    Returns
    -------
    str
        The rendered bilingual document as plain text.
    """

    def _t(text: str) -> str:
        if not text.strip():
            return text
        result = translation_service.translate(
            text, source_lang, target_lang, document_type="scar_letter"
        )
        return result.translated_text

    separator = "=" * 72
    thin_sep = "-" * 72

    lines: list[str] = []

    # Header
    lines.append(separator)
    lines.append(f"SUPPLIER CORRECTIVE ACTION REQUEST / {_t('SUPPLIER CORRECTIVE ACTION REQUEST')}")
    lines.append(separator)
    lines.append("")

    # Metadata
    lines.append(f"SCAR Number / {_t('SCAR Number')}: {scar.scar_number}")
    lines.append(f"Supplier / {_t('Supplier')}: {scar.supplier_name}")
    lines.append(f"Severity / {_t('Severity')}: {scar.severity.upper()}")
    lines.append(f"Due Date / {_t('Due Date')}: {scar.due_date}")
    lines.append("")

    # Issue Description
    lines.append(thin_sep)
    lines.append(f"ISSUE DESCRIPTION / {_t('ISSUE DESCRIPTION')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {scar.issue_description}")
    lines.append(f"  [{target_lang.upper()}] {_t(scar.issue_description)}")
    lines.append("")

    # Required Actions
    lines.append(thin_sep)
    lines.append(f"REQUIRED ACTIONS / {_t('REQUIRED ACTIONS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {scar.required_actions}")
    lines.append(f"  [{target_lang.upper()}] {_t(scar.required_actions)}")
    lines.append("")

    # Response instructions
    lines.append(thin_sep)
    response_instruction = (
        f"Please provide your response by {scar.due_date}. "
        f"Include containment actions, root cause analysis, "
        f"corrective actions, and evidence of implementation."
    )
    lines.append(f"  [{source_lang.upper()}] {response_instruction}")
    lines.append(f"  [{target_lang.upper()}] {_t(response_instruction)}")
    lines.append("")

    lines.append(separator)

    return "\n".join(lines)
