"""Translation API routes for v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from solace_manufacturing.translation.glossary import ManufacturingGlossary

router = APIRouter(prefix="/translate", tags=["translations"])


# -----------------------------------------------------------------------
# Request / response schemas
# -----------------------------------------------------------------------


class TranslateRequest(BaseModel):
    """Request body for text translation."""

    text: str
    source_lang: str
    target_lang: str
    document_type: str = "general"


class TranslateResponse(BaseModel):
    """Response for text translation."""

    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    engine: str
    glossary_terms_applied: list[str] = []
    confidence: float | None = None


class GlossaryInfo(BaseModel):
    """Information about an available glossary."""

    source_lang: str
    target_lang: str
    term_count: int


# -----------------------------------------------------------------------
# POST /translate — Translate text
# -----------------------------------------------------------------------


@router.post("", response_model=TranslateResponse)
def translate_text(body: TranslateRequest) -> TranslateResponse:
    """Translate text from source to target language."""
    try:
        from solace_manufacturing.translation.service import TranslationService

        # Build a glossary if available
        glossary = ManufacturingGlossary(body.source_lang, body.target_lang)
        svc = TranslationService(glossary=glossary)

        result = svc.translate(
            text=body.text,
            source_lang=body.source_lang,
            target_lang=body.target_lang,
            document_type=body.document_type,
        )

        return TranslateResponse(
            source_text=result.source_text,
            translated_text=result.translated_text,
            source_lang=result.source_lang,
            target_lang=result.target_lang,
            engine=result.engine,
            glossary_terms_applied=result.glossary_terms_applied,
            confidence=result.confidence,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# -----------------------------------------------------------------------
# GET /translate/glossaries — List available glossary language pairs
# -----------------------------------------------------------------------


@router.get("/glossaries")
def list_glossaries() -> dict[str, Any]:
    """List available glossary language pairs.

    Scans the data/glossaries directory for JSON glossary files and
    returns information about each available language pair.
    """
    from pathlib import Path

    glossary_dir = (
        Path(__file__).resolve().parent.parent.parent.parent.parent / "data" / "glossaries"
    )

    pairs: list[dict[str, Any]] = []

    if glossary_dir.is_dir():
        for path in glossary_dir.glob("*.json"):
            name = path.stem
            # Try to extract language pair from filename
            # Expected formats: "manufacturing_en_zh.json" or "en_zh.json"
            parts = name.split("_")
            if len(parts) >= 2:
                # Take last two parts as source and target language
                source_lang = parts[-2]
                target_lang = parts[-1]
                try:
                    glossary = ManufacturingGlossary(source_lang, target_lang)
                    terms = glossary.list_terms()
                    pairs.append(
                        {
                            "source_lang": source_lang,
                            "target_lang": target_lang,
                            "term_count": len(terms),
                        }
                    )
                except Exception:
                    pass

    return {"glossaries": pairs}
