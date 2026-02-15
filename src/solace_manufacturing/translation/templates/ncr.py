"""Non-Conformance Report (NCR) document template with bilingual rendering.

Defines the :class:`NCR` Pydantic model and a :func:`render_bilingual`
function that produces a side-by-side bilingual non-conformance report
for quality management systems (ISO 9001 / AS9100 / IATF 16949).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from solace_manufacturing.translation.service import TranslationService


class NCR(BaseModel):
    """Non-Conformance Report document.

    Attributes
    ----------
    ncr_number:
        Unique NCR identifier (e.g. ``NCR-2026-0042``).
    part_number:
        Affected part number.
    lot_id:
        Lot or batch identifier for the non-conforming material.
    nonconformance_description:
        Detailed description of the non-conformance.
    disposition:
        Disposition decision (e.g. ``Scrap``, ``Rework``,
        ``Use-As-Is``, ``Return to Supplier``).
    root_cause:
        Root cause analysis narrative.
    corrective_action:
        Description of corrective action(s) taken or planned.
    """

    ncr_number: str
    part_number: str
    lot_id: str
    nonconformance_description: str
    disposition: str
    root_cause: str
    corrective_action: str


def render_bilingual(
    ncr: NCR,
    translation_service: TranslationService,
    source_lang: str,
    target_lang: str,
) -> str:
    """Render a bilingual non-conformance report.

    Parameters
    ----------
    ncr:
        The NCR document to render.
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
        result = translation_service.translate(text, source_lang, target_lang, document_type="ncr")
        return result.translated_text

    separator = "=" * 72
    thin_sep = "-" * 72

    lines: list[str] = []

    # Header
    lines.append(separator)
    lines.append(f"NON-CONFORMANCE REPORT / {_t('NON-CONFORMANCE REPORT')}")
    lines.append(separator)
    lines.append("")

    # Metadata
    lines.append(f"NCR Number / {_t('NCR Number')}: {ncr.ncr_number}")
    lines.append(f"Part Number / {_t('Part Number')}: {ncr.part_number}")
    lines.append(f"Lot ID / {_t('Lot ID')}: {ncr.lot_id}")
    lines.append("")

    # Non-Conformance Description
    lines.append(thin_sep)
    lines.append(f"NON-CONFORMANCE DESCRIPTION / {_t('NON-CONFORMANCE DESCRIPTION')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {ncr.nonconformance_description}")
    lines.append(f"  [{target_lang.upper()}] {_t(ncr.nonconformance_description)}")
    lines.append("")

    # Disposition
    lines.append(thin_sep)
    lines.append(f"DISPOSITION / {_t('DISPOSITION')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {ncr.disposition}")
    lines.append(f"  [{target_lang.upper()}] {_t(ncr.disposition)}")
    lines.append("")

    # Root Cause
    lines.append(thin_sep)
    lines.append(f"ROOT CAUSE ANALYSIS / {_t('ROOT CAUSE ANALYSIS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {ncr.root_cause}")
    lines.append(f"  [{target_lang.upper()}] {_t(ncr.root_cause)}")
    lines.append("")

    # Corrective Action
    lines.append(thin_sep)
    lines.append(f"CORRECTIVE ACTION / {_t('CORRECTIVE ACTION')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {ncr.corrective_action}")
    lines.append(f"  [{target_lang.upper()}] {_t(ncr.corrective_action)}")
    lines.append("")

    lines.append(separator)

    return "\n".join(lines)
