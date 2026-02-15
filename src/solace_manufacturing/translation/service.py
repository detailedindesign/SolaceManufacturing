"""Translation service — main entry point for the translation module.

:class:`TranslationService` orchestrates the full translation pipeline:

1. Select (or accept) a translation engine.
2. Optionally pre-process text through the :class:`ManufacturingGlossary`
   to protect domain-specific terms.
3. Delegate to the engine for the actual translation.
4. Post-process to restore glossary terms.
5. Persist the result to the database.

It also provides :meth:`translate_document` for translating structured
document templates (purchase orders, quality reports, etc.) in bulk.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from solace_manufacturing.core.config import get_settings
from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Translation
from solace_manufacturing.translation.engine import (
    TranslationContext,
    TranslationEngine,
    TranslationResult,
)

if TYPE_CHECKING:
    from solace_manufacturing.translation.glossary import ManufacturingGlossary

logger = logging.getLogger(__name__)


class TranslatedDocument(BaseModel):
    """Container for a fully translated structured document.

    Attributes
    ----------
    source_lang:
        ISO 639-1 code of the original document language.
    target_lang:
        ISO 639-1 code of the translated language.
    engine:
        Name of the engine used.
    translated_fields:
        Mapping of field name to its :class:`TranslationResult`.
    """

    source_lang: str
    target_lang: str
    engine: str
    translated_fields: dict[str, TranslationResult]


class TranslationService:
    """High-level translation facade.

    Parameters
    ----------
    engine:
        A concrete :class:`TranslationEngine` implementation.  When
        ``None`` the service auto-selects based on the application
        config (``settings.translation_engine``).
    glossary:
        An optional :class:`ManufacturingGlossary` used to protect
        domain-specific terms during translation.
    """

    def __init__(
        self,
        engine: TranslationEngine | None = None,
        glossary: ManufacturingGlossary | None = None,
    ) -> None:
        self._engine = engine
        self._glossary = glossary

    # ------------------------------------------------------------------
    # Engine resolution
    # ------------------------------------------------------------------

    @staticmethod
    def get_engine() -> TranslationEngine:
        """Factory that builds a :class:`TranslationEngine` from config.

        Reads ``settings.translation_engine`` and instantiates the
        matching backend.

        Returns
        -------
        TranslationEngine
        """
        settings = get_settings()
        engine_name = settings.translation_engine.lower()

        if engine_name == "huggingface":
            from solace_manufacturing.translation.engines.huggingface import (
                HuggingFaceEngine,
            )

            return HuggingFaceEngine(model_name=settings.translation_model)

        if engine_name == "sentry":
            from solace_manufacturing.translation.engines.sentry import (
                SentryTranslationEngine,
            )

            if not settings.sentry.is_configured:
                raise RuntimeError(
                    "SolaceSentry engine selected but the SDK is not "
                    "configured. Set SOLACE__SENTRY__API_KEY and "
                    "SOLACE__SENTRY__PROJECT_ID, or choose a different "
                    "translation engine."
                )

            # Build a minimal httpx-based client for the Sentry API.
            try:
                import httpx
            except ImportError as exc:
                raise ImportError(
                    "The Sentry translation engine requires the 'httpx' "
                    "package. Install it with:\n\n"
                    "    pip install httpx\n"
                ) from exc

            http_client = httpx.Client(
                base_url=settings.sentry.base_url,
                headers={"Authorization": f"Bearer {settings.sentry.api_key}"},
                timeout=settings.sentry.timeout,
            )
            return SentryTranslationEngine(
                client=http_client,
                project_id=settings.sentry.project_id,
            )

        if engine_name == "external":
            # External engine configuration comes from environment
            # variables or the settings object.
            import os

            from solace_manufacturing.translation.engines.external import (
                ExternalEngine,
            )

            api_key = os.environ.get("SOLACE_TRANSLATION_API_KEY", "")
            base_url = os.environ.get("SOLACE_TRANSLATION_BASE_URL", "https://api.openai.com/v1")
            model = os.environ.get("SOLACE_TRANSLATION_MODEL", "gpt-4o")

            if not api_key:
                raise RuntimeError(
                    "External translation engine selected but "
                    "SOLACE_TRANSLATION_API_KEY is not set."
                )

            return ExternalEngine(
                api_key=api_key,
                base_url=base_url,
                model=model,
            )

        raise ValueError(
            f"Unknown translation engine '{engine_name}'. "
            f"Supported engines: huggingface, sentry, external"
        )

    def _resolve_engine(self) -> TranslationEngine:
        """Return the configured engine, creating one if needed."""
        if self._engine is None:
            self._engine = self.get_engine()
        return self._engine

    # ------------------------------------------------------------------
    # Core translation
    # ------------------------------------------------------------------

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        document_type: str = "general",
    ) -> TranslationResult:
        """Translate a single text string.

        When a glossary is available the text is pre-processed to
        protect manufacturing terms, translated, then post-processed
        to restore the correctly translated terms.

        Parameters
        ----------
        text:
            The source text.
        source_lang:
            ISO 639-1 code of the source language.
        target_lang:
            ISO 639-1 code of the target language.
        document_type:
            Document type hint passed through to the engine context.

        Returns
        -------
        TranslationResult
        """
        engine = self._resolve_engine()

        context = TranslationContext(
            domain="manufacturing",
            document_type=document_type,
            formality="formal",
        )

        glossary_terms_applied: list[str] = []
        placeholder_map: dict[str, str] = {}

        # ------ Glossary pre-processing ------
        if self._glossary is not None:
            text_to_translate, placeholder_map = self._glossary.protect_terms(text)
            if placeholder_map:
                glossary_terms_applied = list(placeholder_map.values())
                context.glossary_terms = self._glossary.list_terms()
        else:
            text_to_translate = text

        # ------ Translation ------
        result = engine.translate(
            text_to_translate,
            source_lang,
            target_lang,
            context,
        )

        # ------ Glossary post-processing ------
        if placeholder_map:
            result = TranslationResult(
                source_text=text,  # original, unmodified source
                translated_text=self._glossary.restore_terms(  # type: ignore[union-attr]
                    result.translated_text, placeholder_map
                ),
                source_lang=result.source_lang,
                target_lang=result.target_lang,
                engine=result.engine,
                glossary_terms_applied=glossary_terms_applied,
                confidence=result.confidence,
            )

        # ------ Persist ------
        self._persist(result, document_type)

        return result

    # ------------------------------------------------------------------
    # Document translation
    # ------------------------------------------------------------------

    def translate_document(
        self,
        document: Any,
        source_lang: str,
        target_lang: str,
    ) -> TranslatedDocument:
        """Translate all translatable text fields in a structured document.

        The *document* must be a Pydantic :class:`BaseModel`.  Every
        ``str`` field is translated; non-string fields are skipped.

        Parameters
        ----------
        document:
            A Pydantic model instance representing the document
            (e.g. :class:`PurchaseOrder`, :class:`QualityReport`).
        source_lang:
            ISO 639-1 code of the source language.
        target_lang:
            ISO 639-1 code of the target language.

        Returns
        -------
        TranslatedDocument
        """
        engine = self._resolve_engine()
        translated_fields: dict[str, TranslationResult] = {}

        # Determine the document type from the model class name.
        doc_type = type(document).__name__.lower()

        for field_name, field_value in document:
            if isinstance(field_value, str) and field_value.strip():
                result = self.translate(
                    field_value,
                    source_lang,
                    target_lang,
                    document_type=doc_type,
                )
                translated_fields[field_name] = result

            elif isinstance(field_value, list):
                # Handle list fields that contain Pydantic models (e.g.
                # line items in a purchase order).
                for idx, item in enumerate(field_value):
                    if isinstance(item, BaseModel):
                        for sub_field, sub_value in item:
                            if isinstance(sub_value, str) and sub_value.strip():
                                key = f"{field_name}[{idx}].{sub_field}"
                                result = self.translate(
                                    sub_value,
                                    source_lang,
                                    target_lang,
                                    document_type=doc_type,
                                )
                                translated_fields[key] = result

        return TranslatedDocument(
            source_lang=source_lang,
            target_lang=target_lang,
            engine=engine.engine_name,
            translated_fields=translated_fields,
        )

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    @staticmethod
    def _persist(result: TranslationResult, document_type: str) -> None:
        """Save a translation result to the database."""
        try:
            with get_session() as session:
                record = Translation(
                    source_text=result.source_text,
                    target_text=result.translated_text,
                    source_lang=result.source_lang,
                    target_lang=result.target_lang,
                    engine_used=result.engine,
                    document_type=document_type,
                )
                session.add(record)
        except Exception:
            # Translation persistence is best-effort; do not let a DB
            # error prevent the caller from receiving the result.
            logger.warning(
                "Failed to persist translation record to database.",
                exc_info=True,
            )
