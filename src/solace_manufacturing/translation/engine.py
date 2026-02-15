"""Abstract translation engine protocol and shared data models.

Defines the :class:`TranslationEngine` protocol that all concrete engine
implementations must satisfy, along with :class:`TranslationContext` for
controlling translation behaviour and :class:`TranslationResult` for
returning structured results.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import BaseModel


class TranslationContext(BaseModel):
    """Parameters that influence how a translation is performed.

    Attributes
    ----------
    domain:
        Subject-matter domain (e.g. ``manufacturing``, ``medical``).
    document_type:
        Kind of document being translated (e.g. ``purchase_order``, ``ncr``).
    formality:
        Desired register — ``formal`` or ``informal``.
    glossary_terms:
        Source-term to target-term overrides that the engine should honour.
    """

    domain: str = "manufacturing"
    document_type: str = "general"
    formality: str = "formal"  # formal, informal
    glossary_terms: dict[str, str] = {}  # source_term -> target_term overrides


class TranslationResult(BaseModel):
    """Structured output produced by a :class:`TranslationEngine`.

    Attributes
    ----------
    source_text:
        The original text that was submitted for translation.
    translated_text:
        The translated output.
    source_lang:
        ISO 639-1 language code of the source text.
    target_lang:
        ISO 639-1 language code of the translated text.
    engine:
        Identifier of the engine that performed the translation.
    glossary_terms_applied:
        List of glossary terms that were substituted during post-processing.
    confidence:
        Optional engine-reported confidence score in the range [0, 1].
    """

    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    engine: str
    glossary_terms_applied: list[str] = []
    confidence: float | None = None


@runtime_checkable
class TranslationEngine(Protocol):
    """Protocol that every translation backend must implement.

    Concrete implementations live under ``translation.engines.*`` and are
    selected at runtime by :class:`~translation.service.TranslationService`.
    """

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: TranslationContext | None = None,
    ) -> TranslationResult: ...

    def supported_languages(self) -> list[str]: ...

    @property
    def engine_name(self) -> str: ...
