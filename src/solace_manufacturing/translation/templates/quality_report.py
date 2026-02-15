"""Quality Report document template with bilingual rendering.

Defines the :class:`QualityReport` Pydantic model and a
:func:`render_bilingual` function that produces a side-by-side
bilingual quality inspection report.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from solace_manufacturing.translation.service import TranslationService


class InspectionResult(BaseModel):
    """A single inspection measurement or check result.

    Attributes
    ----------
    characteristic:
        The quality characteristic measured (e.g. ``Outer Diameter``).
    specification:
        The specification requirement (e.g. ``25.00 +/- 0.05 mm``).
    actual_value:
        The measured / observed value.
    verdict:
        Pass or fail determination (e.g. ``PASS``, ``FAIL``).
    """

    characteristic: str
    specification: str
    actual_value: str
    verdict: str


class QualityReport(BaseModel):
    """Complete quality inspection report.

    Attributes
    ----------
    report_number:
        Unique report identifier.
    part_number:
        Part number that was inspected.
    lot_id:
        Lot or batch identifier.
    inspection_results:
        List of individual inspection results.
    findings:
        Summary of inspection findings in narrative form.
    disposition:
        Disposition decision (e.g. ``Accept``, ``Reject``,
        ``Rework``, ``Use-As-Is``).
    inspector:
        Name of the inspector who performed the inspection.
    """

    report_number: str
    part_number: str
    lot_id: str
    inspection_results: list[InspectionResult]
    findings: str
    disposition: str
    inspector: str


def render_bilingual(
    report: QualityReport,
    translation_service: TranslationService,
    source_lang: str,
    target_lang: str,
) -> str:
    """Render a bilingual quality inspection report.

    Parameters
    ----------
    report:
        The quality report to render.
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
            text, source_lang, target_lang, document_type="quality_report"
        )
        return result.translated_text

    separator = "=" * 72
    thin_sep = "-" * 72

    lines: list[str] = []

    # Header
    lines.append(separator)
    lines.append(f"QUALITY INSPECTION REPORT / {_t('QUALITY INSPECTION REPORT')}")
    lines.append(separator)
    lines.append("")

    # Metadata
    lines.append(f"Report Number / {_t('Report Number')}: {report.report_number}")
    lines.append(f"Part Number / {_t('Part Number')}: {report.part_number}")
    lines.append(f"Lot ID / {_t('Lot ID')}: {report.lot_id}")
    lines.append(f"Inspector / {_t('Inspector')}: {report.inspector}")
    lines.append("")

    # Inspection Results
    lines.append(thin_sep)
    lines.append(f"INSPECTION RESULTS / {_t('INSPECTION RESULTS')}")
    lines.append(thin_sep)

    for idx, result in enumerate(report.inspection_results, start=1):
        lines.append(f"  {idx}. {result.characteristic} / {_t(result.characteristic)}")
        lines.append(f"     Specification / {_t('Specification')}: {result.specification}")
        lines.append(f"     Actual Value / {_t('Actual Value')}: {result.actual_value}")
        lines.append(f"     Verdict / {_t('Verdict')}: {result.verdict} / {_t(result.verdict)}")
        lines.append("")

    # Findings
    lines.append(thin_sep)
    lines.append(f"FINDINGS / {_t('FINDINGS')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {report.findings}")
    lines.append(f"  [{target_lang.upper()}] {_t(report.findings)}")
    lines.append("")

    # Disposition
    lines.append(thin_sep)
    lines.append(f"DISPOSITION / {_t('DISPOSITION')}")
    lines.append(thin_sep)
    lines.append(f"  [{source_lang.upper()}] {report.disposition}")
    lines.append(f"  [{target_lang.upper()}] {_t(report.disposition)}")
    lines.append("")

    lines.append(separator)

    return "\n".join(lines)
