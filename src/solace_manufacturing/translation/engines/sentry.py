"""SolaceSentry-backed translation engine.

Leverages the SolaceSentry platform's inference and interpretation
endpoints to perform domain-aware translation.  The workflow is:

1. Create an observation containing the source text and translation
   metadata.
2. Run inference on the observation to process it through the
   platform's quality pipeline.
3. Use the ``/interpret`` endpoint to extract the translated text from
   the inference result.

This approach benefits from SolaceSentry's domain-specific knowledge
and quality guardrails.
"""

from __future__ import annotations

import logging
from typing import Any

from solace_manufacturing.translation.engine import (
    TranslationContext,
    TranslationResult,
)

logger = logging.getLogger(__name__)


class SolaceSentryClient:
    """Minimal duck-typed stand-in for the SolaceSentry SDK client.

    This class documents the interface that :class:`SentryTranslationEngine`
    expects.  In production, callers should pass the real SDK client
    (which exposes the same methods via its endpoint objects).
    """

    # This class is here purely for documentation / type-checking
    # purposes.  The real client lives in ``solace_manufacturing.sdk``.


class SentryTranslationEngine:
    """Translation engine backed by the SolaceSentry platform.

    Parameters
    ----------
    client:
        An authenticated SolaceSentry SDK client instance that exposes
        ``observations``, ``infer``, and ``interpret`` endpoint objects
        (or equivalent methods).
    project_id:
        The SolaceSentry project ID under which observations and
        inference runs are created.
    """

    def __init__(self, client: Any, project_id: str) -> None:
        self._client = client
        self._project_id = project_id
        self._validate_client()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_client(self) -> None:
        """Verify that the client object looks usable."""
        if self._client is None:
            raise ValueError(
                "SolaceSentry client is not configured. Provide an "
                "authenticated client instance to use the Sentry "
                "translation engine."
            )

    def _create_observation(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        context: TranslationContext | None,
    ) -> str:
        """Submit a translation observation and return its ID.

        The observation payload carries the source text alongside
        metadata about the requested translation direction and context.
        """
        payload: dict[str, Any] = {
            "source_text": text,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "task": "translation",
        }
        if context is not None:
            payload["domain"] = context.domain
            payload["document_type"] = context.document_type
            payload["formality"] = context.formality
            if context.glossary_terms:
                payload["glossary_terms"] = context.glossary_terms

        try:
            from solace_manufacturing.sdk.models import ObservationCreate

            obs_create = ObservationCreate(
                payload=payload,
                source_type="translation_engine",
                source_id=f"translation_{source_lang}_{target_lang}",
                observation_type="translation_request",
            )

            # Use the client's observation creation endpoint.
            response = self._client.observations.create(
                project_id=self._project_id,
                **obs_create.model_dump(by_alias=True),
            )
            return str(response.id if hasattr(response, "id") else response["id"])

        except Exception as exc:
            logger.error("Failed to create translation observation: %s", exc)
            raise RuntimeError(f"Failed to create translation observation: {exc}") from exc

    def _run_inference(self, observation_id: str) -> str:
        """Run inference on the observation and return the record ID."""
        try:
            from solace_manufacturing.sdk.models import InferRequest

            infer_req = InferRequest(observation_ids=[observation_id])
            response = self._client.infer(
                project_id=self._project_id,
                **infer_req.model_dump(exclude_none=True, by_alias=True),
            )
            return str(
                response.record_id if hasattr(response, "record_id") else response["record_id"]
            )

        except Exception as exc:
            logger.error("Inference failed for observation %s: %s", observation_id, exc)
            raise RuntimeError(f"Inference failed for observation {observation_id}: {exc}") from exc

    def _interpret_translation(
        self,
        record_id: str,
        source_lang: str,
        target_lang: str,
    ) -> str:
        """Use the interpret endpoint to extract the translated text."""
        try:
            from solace_manufacturing.sdk.models import InterpretRequest

            interpret_req = InterpretRequest(
                question=(
                    f"Provide the translation of the source text from "
                    f"{source_lang} to {target_lang}. Return only the "
                    f"translated text with no additional commentary."
                ),
                record_id=record_id,
            )
            response = self._client.interpret(
                project_id=self._project_id,
                **interpret_req.model_dump(exclude_none=True, by_alias=True),
            )
            return str(response.answer if hasattr(response, "answer") else response["answer"])

        except Exception as exc:
            logger.error("Interpret failed for record %s: %s", record_id, exc)
            raise RuntimeError(f"Interpret failed for record {record_id}: {exc}") from exc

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
        """Translate *text* via SolaceSentry inference + interpret.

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
        observation_id = self._create_observation(text, source_lang, target_lang, context)
        record_id = self._run_inference(observation_id)
        translated = self._interpret_translation(record_id, source_lang, target_lang)

        return TranslationResult(
            source_text=text,
            translated_text=translated,
            source_lang=source_lang,
            target_lang=target_lang,
            engine=self.engine_name,
            confidence=None,
        )

    def supported_languages(self) -> list[str]:
        """Return supported language codes.

        The SolaceSentry platform supports the same broad set of
        languages as the underlying LLM powering its interpret endpoint.

        Returns
        -------
        list[str]
        """
        return [
            "ar",
            "cs",
            "de",
            "en",
            "es",
            "fr",
            "hi",
            "it",
            "ja",
            "ko",
            "nl",
            "pl",
            "pt",
            "ro",
            "ru",
            "sv",
            "th",
            "tr",
            "vi",
            "zh",
        ]

    @property
    def engine_name(self) -> str:
        """Return the canonical engine identifier."""
        return "sentry"
