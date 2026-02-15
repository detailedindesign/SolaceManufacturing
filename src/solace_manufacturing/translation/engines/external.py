"""OpenAI-compatible external translation engine.

Sends translation requests as chat completions to any API endpoint that
implements the OpenAI chat completions interface (e.g. OpenAI, Azure
OpenAI, Ollama, vLLM, LiteLLM).

The engine constructs a system prompt that instructs the model to act as
a professional manufacturing translator, then sends the source text as
the user message and parses the assistant reply as the translation.
"""

from __future__ import annotations

import logging
from typing import Any

from solace_manufacturing.translation.engine import (
    TranslationContext,
    TranslationResult,
)

logger = logging.getLogger(__name__)

# Language names for building human-readable prompts.
_LANGUAGE_NAMES: dict[str, str] = {
    "ar": "Arabic",
    "cs": "Czech",
    "de": "German",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "hi": "Hindi",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "nl": "Dutch",
    "pl": "Polish",
    "pt": "Portuguese",
    "ro": "Romanian",
    "ru": "Russian",
    "sv": "Swedish",
    "th": "Thai",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "zh": "Chinese",
}


def _lang_display(code: str) -> str:
    """Return a human-readable language name for prompts."""
    return _LANGUAGE_NAMES.get(code.lower(), code.upper())


class ExternalEngine:
    """Translation engine using an OpenAI-compatible chat completions API.

    Parameters
    ----------
    api_key:
        Bearer token / API key for the external service.
    base_url:
        Base URL of the OpenAI-compatible API (e.g.
        ``https://api.openai.com/v1``).
    model:
        Model identifier to use for the chat completion request
        (e.g. ``gpt-4o``, ``gpt-3.5-turbo``).
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o",
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client: Any = None

    # ------------------------------------------------------------------
    # Lazy httpx client
    # ------------------------------------------------------------------

    def _get_client(self) -> Any:
        """Return (and lazily create) a shared httpx client."""
        if self._client is None:
            try:
                import httpx
            except ImportError as exc:
                raise ImportError(
                    "The external translation engine requires the 'httpx' "
                    "package. Install it with:\n\n"
                    "    pip install httpx\n"
                ) from exc

            self._client = httpx.Client(
                base_url=self._base_url,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                timeout=60.0,
            )
        return self._client

    # ------------------------------------------------------------------
    # Resource cleanup
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client and release resources."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> ExternalEngine:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def __del__(self) -> None:
        self.close()

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    @staticmethod
    def _build_system_prompt(
        source_lang: str,
        target_lang: str,
        context: TranslationContext | None,
    ) -> str:
        """Build the system instruction for the chat completion."""
        src_name = _lang_display(source_lang)
        tgt_name = _lang_display(target_lang)

        domain = "manufacturing"
        formality = "formal"
        doc_type = "general"

        if context is not None:
            domain = context.domain
            formality = context.formality
            doc_type = context.document_type

        lines = [
            f"You are a professional {domain} translator.",
            f"Translate the following text from {src_name} to {tgt_name}.",
            f"Use a {formality} register appropriate for {doc_type} documents.",
            "Preserve all numbers, units, part numbers, "
            "and technical codes exactly as they appear.",
            "Return ONLY the translated text. Do not include "
            "explanations, notes, or the original text.",
        ]

        if context and context.glossary_terms:
            lines.append("\nUse these exact translations for the following terms:")
            for src_term, tgt_term in context.glossary_terms.items():
                lines.append(f'  - "{src_term}" -> "{tgt_term}"')

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # TranslationEngine protocol
    # ------------------------------------------------------------------

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: TranslationContext | None = None,
    ) -> TranslationResult:
        """Translate *text* via an OpenAI-compatible chat completion.

        Parameters
        ----------
        text:
            Source text to translate.
        source_lang:
            ISO 639-1 code of the source language.
        target_lang:
            ISO 639-1 code of the target language.
        context:
            Optional :class:`TranslationContext` with domain hints.

        Returns
        -------
        TranslationResult
        """
        client = self._get_client()
        system_prompt = self._build_system_prompt(source_lang, target_lang, context)

        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            "temperature": 0.1,
        }

        response = client.post("/chat/completions", json=payload)
        response.raise_for_status()

        data = response.json()
        translated_text = data["choices"][0]["message"]["content"].strip()

        return TranslationResult(
            source_text=text,
            translated_text=translated_text,
            source_lang=source_lang,
            target_lang=target_lang,
            engine=self.engine_name,
            confidence=None,
        )

    def supported_languages(self) -> list[str]:
        """Return supported language codes.

        Since the external engine relies on a general-purpose LLM, it
        can handle virtually any language.  This list covers the most
        common manufacturing document languages.

        Returns
        -------
        list[str]
        """
        return sorted(_LANGUAGE_NAMES.keys())

    @property
    def engine_name(self) -> str:
        """Return the canonical engine identifier."""
        return "external"
