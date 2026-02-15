"""Manufacturing terminology preservation for machine translation.

The glossary system acts as a pre/post-processing wrapper around any
:class:`~translation.engine.TranslationEngine`:

1. **Pre-process** — identify manufacturing terms in the source text and
   replace them with unique placeholders (e.g. ``__TERM_001__``).
2. **Translate** — send the placeholder-protected text through the engine.
3. **Post-process** — swap placeholders back with the correctly translated
   manufacturing terms from the glossary.

This prevents the translation engine from mistranslating critical
domain-specific vocabulary such as part names, process names, or
standards references.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Default glossary search directory relative to the package data folder.
_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "glossaries"

# Placeholder pattern used to protect glossary terms during translation.
_PLACEHOLDER_TEMPLATE = "__TERM_{index:03d}__"
_PLACEHOLDER_RE = re.compile(r"__TERM_\d{3}__")


class ManufacturingGlossary:
    """Bidirectional manufacturing terminology dictionary.

    Parameters
    ----------
    source_lang:
        ISO 639-1 code for the source language (e.g. ``en``).
    target_lang:
        ISO 639-1 code for the target language (e.g. ``zh``).
    """

    def __init__(self, source_lang: str, target_lang: str) -> None:
        self.source_lang = source_lang
        self.target_lang = target_lang
        self._terms: dict[str, str] = {}

        # Attempt to load a default glossary from the data directory.
        # Try both naming conventions: "{src}_{tgt}.json" and
        # "manufacturing_{src}_{tgt}.json".
        for pattern in [
            f"manufacturing_{source_lang}_{target_lang}.json",
            f"{source_lang}_{target_lang}.json",
        ]:
            default_path = _DATA_DIR / pattern
            if default_path.is_file():
                self.load_glossary(default_path)
                break
        else:
            logger.debug(
                "No default glossary found in %s; starting with empty term list.",
                _DATA_DIR,
            )

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_glossary(self, path: str | Path) -> None:
        """Load term mappings from a JSON file.

        The file must contain a JSON object whose keys are source-language
        terms and whose values are the corresponding target-language terms::

            {
                "tolerance": "公差",
                "non-conformance": "不合格"
            }

        Parameters
        ----------
        path:
            Filesystem path to the JSON glossary file.

        Raises
        ------
        FileNotFoundError
            If *path* does not exist.
        json.JSONDecodeError
            If the file is not valid JSON.
        """
        glossary_path = Path(path)
        with glossary_path.open("r", encoding="utf-8") as fh:
            data: dict[str, Any] = json.load(fh)

        if not isinstance(data, dict):
            raise ValueError(f"Glossary file must contain a JSON object, got {type(data).__name__}")

        # Support both flat format {"term": "translation"} and structured
        # format {"terms": {"term": "translation"}, "source_lang": "en", ...}.
        terms = data.get("terms", data) if isinstance(data.get("terms"), dict) else data
        for src_term, tgt_term in terms.items():
            if isinstance(tgt_term, str):
                self._terms[src_term.lower()] = tgt_term

        logger.info(
            "Loaded %d glossary terms from %s (total: %d)",
            len(data),
            glossary_path,
            len(self._terms),
        )

    # ------------------------------------------------------------------
    # Term lookup
    # ------------------------------------------------------------------

    def get_term(self, source_term: str) -> str | None:
        """Look up the translated form of a manufacturing term.

        Parameters
        ----------
        source_term:
            The source-language term to look up (case-insensitive).

        Returns
        -------
        str | None
            The target-language translation, or ``None`` if the term is
            not in the glossary.
        """
        return self._terms.get(source_term.lower())

    # ------------------------------------------------------------------
    # Protect / Restore cycle
    # ------------------------------------------------------------------

    def protect_terms(self, text: str) -> tuple[str, dict[str, str]]:
        """Replace known manufacturing terms with placeholders.

        Scans *text* for any terms present in the glossary and replaces
        each occurrence with a unique placeholder of the form
        ``__TERM_NNN__``.  The mapping from placeholder to correctly
        translated target term is returned alongside the modified text so
        that :meth:`restore_terms` can reverse the substitution after
        translation.

        Terms are matched longest-first to avoid partial matches (e.g.
        ``non-conformance report`` is matched before ``non-conformance``).

        Parameters
        ----------
        text:
            The source-language text to scan.

        Returns
        -------
        tuple[str, dict[str, str]]
            A 2-tuple of (modified_text, placeholder_map) where
            *placeholder_map* maps each placeholder string to the
            correct target-language term.
        """
        if not self._terms:
            return text, {}

        placeholder_map: dict[str, str] = {}
        modified = text
        counter = 0

        # Sort terms longest-first so multi-word terms match before their
        # sub-components.
        sorted_terms = sorted(self._terms.keys(), key=len, reverse=True)

        for term in sorted_terms:
            # Case-insensitive search for the term in the text.
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            if pattern.search(modified):
                placeholder = _PLACEHOLDER_TEMPLATE.format(index=counter)
                target_term = self._terms[term]
                placeholder_map[placeholder] = target_term
                modified = pattern.sub(placeholder, modified)
                counter += 1

        return modified, placeholder_map

    def restore_terms(self, translated_text: str, placeholder_map: dict[str, str]) -> str:
        """Replace placeholders in translated text with target-language terms.

        Parameters
        ----------
        translated_text:
            The text returned by the translation engine, which may
            contain ``__TERM_NNN__`` placeholders.
        placeholder_map:
            The mapping returned by :meth:`protect_terms`.

        Returns
        -------
        str
            The final translated text with all placeholders replaced by
            their correct target-language terms.
        """
        result = translated_text
        for placeholder, target_term in placeholder_map.items():
            result = result.replace(placeholder, target_term)
        return result

    # ------------------------------------------------------------------
    # Term management
    # ------------------------------------------------------------------

    def add_term(self, source_term: str, target_term: str) -> None:
        """Add or update a term mapping.

        Parameters
        ----------
        source_term:
            The source-language manufacturing term (stored lower-cased).
        target_term:
            The target-language translation.
        """
        self._terms[source_term.lower()] = target_term

    def list_terms(self) -> dict[str, str]:
        """Return a copy of all term mappings.

        Returns
        -------
        dict[str, str]
            Mapping of source terms (lower-cased) to target terms.
        """
        return dict(self._terms)
