"""Local HuggingFace translation engine using Meta's M2M100 model.

This engine runs translation entirely on the local machine using the
``facebook/m2m100_418M`` multilingual model.  The model is lazy-loaded on
first use to avoid unnecessary startup cost.

Requirements (optional dependencies)::

    pip install transformers torch sentencepiece

If the required packages are not installed, importing or instantiating
the engine will raise a clear error message rather than an opaque
traceback.
"""

from __future__ import annotations

import logging
from typing import Any

from solace_manufacturing.translation.engine import (
    TranslationContext,
    TranslationResult,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# ISO 639-1 <-> M2M100 language code mapping
# M2M100 uses its own set of language tokens.  This table covers the most
# commonly needed manufacturing document languages.
# ---------------------------------------------------------------------------

_ISO_TO_M2M100: dict[str, str] = {
    "en": "en",
    "zh": "zh",
    "es": "es",
    "de": "de",
    "ja": "ja",
    "ko": "ko",
    "fr": "fr",
    "pt": "pt",
    "it": "it",
    "ru": "ru",
    "ar": "ar",
    "hi": "hi",
    "nl": "nl",
    "pl": "pl",
    "tr": "tr",
    "vi": "vi",
    "th": "th",
    "cs": "cs",
    "ro": "ro",
    "sv": "sv",
}


def _m2m100_code(iso_code: str) -> str:
    """Convert an ISO 639-1 code to the corresponding M2M100 token.

    Parameters
    ----------
    iso_code:
        Two-letter ISO 639-1 language code.

    Returns
    -------
    str
        The M2M100 language token.

    Raises
    ------
    ValueError
        If the language code is not in the mapping table.
    """
    code = iso_code.lower().strip()
    if code in _ISO_TO_M2M100:
        return _ISO_TO_M2M100[code]
    raise ValueError(
        f"Unsupported language code '{iso_code}'. "
        f"Supported codes: {', '.join(sorted(_ISO_TO_M2M100))}"
    )


class HuggingFaceEngine:
    """Translation engine powered by HuggingFace transformers.

    Uses the ``facebook/m2m100_418M`` multilingual translation model by
    default.  The model and tokenizer are loaded lazily on the first call
    to :meth:`translate` so that the engine can be instantiated cheaply.

    Parameters
    ----------
    model_name:
        HuggingFace model identifier.  Defaults to
        ``facebook/m2m100_418M``.
    device:
        PyTorch device string.  ``"auto"`` (the default) will select CUDA
        if available, otherwise CPU.
    """

    def __init__(
        self,
        model_name: str = "facebook/m2m100_418M",
        device: str = "auto",
    ) -> None:
        self._model_name = model_name
        self._device_preference = device
        self._model: Any = None
        self._tokenizer: Any = None
        self._resolved_device: str | None = None

    # ------------------------------------------------------------------
    # Lazy model loading
    # ------------------------------------------------------------------

    def _ensure_loaded(self) -> None:
        """Load the model and tokenizer on first use."""
        if self._model is not None:
            return

        try:
            import torch
            from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer
        except ImportError as exc:
            raise ImportError(
                "The HuggingFace translation engine requires the 'transformers', "
                "'torch', and 'sentencepiece' packages. Install them with:\n\n"
                "    pip install transformers torch sentencepiece\n"
            ) from exc

        # Resolve device.
        if self._device_preference == "auto":
            self._resolved_device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self._resolved_device = self._device_preference

        logger.info(
            "Loading model %s on device %s ...",
            self._model_name,
            self._resolved_device,
        )

        self._tokenizer = M2M100Tokenizer.from_pretrained(self._model_name)
        self._model = M2M100ForConditionalGeneration.from_pretrained(self._model_name).to(
            self._resolved_device
        )

        logger.info("Model loaded successfully.")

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
        """Translate *text* from *source_lang* to *target_lang*.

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
            Structured translation output.
        """
        self._ensure_loaded()

        src_m2m = _m2m100_code(source_lang)
        tgt_m2m = _m2m100_code(target_lang)

        # Set the source language for the tokenizer.
        self._tokenizer.src_lang = src_m2m

        encoded = self._tokenizer(text, return_tensors="pt").to(self._resolved_device)

        # Generate the translation.
        generated_tokens = self._model.generate(
            **encoded,
            forced_bos_token_id=self._tokenizer.get_lang_id(tgt_m2m),
            max_length=512,
        )

        translated_text: str = self._tokenizer.batch_decode(
            generated_tokens, skip_special_tokens=True
        )[0]

        return TranslationResult(
            source_text=text,
            translated_text=translated_text,
            source_lang=source_lang,
            target_lang=target_lang,
            engine=self.engine_name,
            confidence=None,
        )

    def supported_languages(self) -> list[str]:
        """Return the list of supported ISO 639-1 language codes.

        Returns
        -------
        list[str]
            Sorted list of two-letter language codes.
        """
        return sorted(_ISO_TO_M2M100.keys())

    @property
    def engine_name(self) -> str:
        """Return the canonical engine identifier."""
        return "huggingface"
