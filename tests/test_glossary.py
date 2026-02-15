"""Tests for translation/glossary.py -- Manufacturing term preservation."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from solace_manufacturing.translation.glossary import ManufacturingGlossary

if TYPE_CHECKING:
    from pathlib import Path

# =====================================================================
# Loading glossary files
# =====================================================================


class TestLoadGlossary:
    """Loading term mappings from JSON files."""

    def test_load_from_json_file(self, tmp_path: Path):
        glossary_file = tmp_path / "en_zh.json"
        terms = {"tolerance": "gong cha", "non-conformance": "bu he ge"}
        glossary_file.write_text(json.dumps(terms), encoding="utf-8")

        glossary = ManufacturingGlossary("en", "zh")
        glossary.load_glossary(glossary_file)

        assert glossary.get_term("tolerance") == "gong cha"
        assert glossary.get_term("non-conformance") == "bu he ge"

    def test_load_merges_with_existing(self, tmp_path: Path):
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("bolt", "Schraube")

        glossary_file = tmp_path / "extra.json"
        glossary_file.write_text(json.dumps({"nut": "Mutter"}), encoding="utf-8")
        glossary.load_glossary(glossary_file)

        assert glossary.get_term("bolt") == "Schraube"
        assert glossary.get_term("nut") == "Mutter"

    def test_load_nonexistent_file_raises(self):
        glossary = ManufacturingGlossary("en", "fr")
        with pytest.raises(FileNotFoundError):
            glossary.load_glossary("/nonexistent/path/glossary.json")

    def test_load_invalid_json_raises(self, tmp_path: Path):
        bad_file = tmp_path / "bad.json"
        bad_file.write_text("not valid json {{{", encoding="utf-8")
        glossary = ManufacturingGlossary("en", "fr")
        with pytest.raises(json.JSONDecodeError):
            glossary.load_glossary(bad_file)

    def test_load_non_object_raises(self, tmp_path: Path):
        list_file = tmp_path / "list.json"
        list_file.write_text(json.dumps(["term1", "term2"]), encoding="utf-8")
        glossary = ManufacturingGlossary("en", "fr")
        with pytest.raises(ValueError, match="JSON object"):
            glossary.load_glossary(list_file)

    def test_load_stores_keys_lowercased(self, tmp_path: Path):
        glossary_file = tmp_path / "terms.json"
        glossary_file.write_text(json.dumps({"Tolerance": "tolerancia"}), encoding="utf-8")
        glossary = ManufacturingGlossary("en", "es")
        glossary.load_glossary(glossary_file)

        assert glossary.get_term("tolerance") == "tolerancia"
        assert glossary.get_term("Tolerance") == "tolerancia"

    def test_load_empty_glossary(self, tmp_path: Path):
        empty_file = tmp_path / "empty.json"
        empty_file.write_text(json.dumps({}), encoding="utf-8")
        # Use a language pair with no default glossary to start empty.
        glossary = ManufacturingGlossary("xx", "yy")
        glossary.load_glossary(empty_file)
        assert glossary.list_terms() == {}


# =====================================================================
# Term lookup
# =====================================================================


class TestTermLookup:
    """Looking up individual terms."""

    def test_get_existing_term(self):
        glossary = ManufacturingGlossary("en", "fr")
        glossary.add_term("weld", "soudure")
        assert glossary.get_term("weld") == "soudure"

    def test_get_nonexistent_term_returns_none(self):
        glossary = ManufacturingGlossary("en", "fr")
        assert glossary.get_term("nonexistent") is None

    def test_lookup_is_case_insensitive(self):
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("torque", "Drehmoment")
        assert glossary.get_term("TORQUE") == "Drehmoment"
        assert glossary.get_term("Torque") == "Drehmoment"
        assert glossary.get_term("torque") == "Drehmoment"


# =====================================================================
# Term management
# =====================================================================


class TestTermManagement:
    """Adding, updating, and listing terms."""

    def test_add_term(self):
        glossary = ManufacturingGlossary("en", "ja")
        glossary.add_term("gauge", "geiji")
        assert glossary.get_term("gauge") == "geiji"

    def test_update_existing_term(self):
        glossary = ManufacturingGlossary("en", "ja")
        glossary.add_term("gauge", "old_value")
        glossary.add_term("gauge", "new_value")
        assert glossary.get_term("gauge") == "new_value"

    def test_list_terms_returns_copy(self):
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("rivet", "Niete")
        terms = glossary.list_terms()
        # Modifying the returned dict should not affect the glossary.
        terms["rivet"] = "MODIFIED"
        assert glossary.get_term("rivet") == "Niete"

    def test_list_terms_empty(self):
        glossary = ManufacturingGlossary("en", "xx")
        assert glossary.list_terms() == {}

    def test_add_term_stored_lowercase(self):
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("Surface Roughness", "Rauheit")
        terms = glossary.list_terms()
        assert "surface roughness" in terms
        assert "Surface Roughness" not in terms


# =====================================================================
# Term protection (protect / restore cycle)
# =====================================================================


class TestTermProtection:
    """Protect terms with placeholders and restore after translation."""

    def test_protect_known_term(self):
        glossary = ManufacturingGlossary("en", "zh")
        glossary.add_term("tolerance", "gong cha")

        text = "Check the tolerance of the part."
        modified, placeholder_map = glossary.protect_terms(text)

        assert "tolerance" not in modified.lower()
        assert "__TERM_" in modified
        assert len(placeholder_map) == 1

    def test_restore_terms(self):
        glossary = ManufacturingGlossary("en", "zh")
        glossary.add_term("tolerance", "gong cha")

        text = "Check the tolerance."
        modified, placeholder_map = glossary.protect_terms(text)

        # Simulate translation passing through the placeholder unchanged.
        translated = modified  # placeholder survives translation
        restored = glossary.restore_terms(translated, placeholder_map)

        assert "gong cha" in restored
        assert "__TERM_" not in restored

    def test_protect_multiple_terms(self):
        glossary = ManufacturingGlossary("en", "zh")
        glossary.add_term("tolerance", "gong cha")
        glossary.add_term("hardness", "ying du")

        text = "Measure the tolerance and hardness."
        modified, placeholder_map = glossary.protect_terms(text)

        assert len(placeholder_map) == 2
        assert "tolerance" not in modified.lower()
        assert "hardness" not in modified.lower()

    def test_protect_no_matching_terms(self):
        glossary = ManufacturingGlossary("en", "zh")
        glossary.add_term("tolerance", "gong cha")

        text = "This text has no manufacturing terms."
        modified, placeholder_map = glossary.protect_terms(text)

        assert modified == text
        assert placeholder_map == {}

    def test_protect_empty_glossary(self):
        glossary = ManufacturingGlossary("en", "zh")
        text = "Some text."
        modified, placeholder_map = glossary.protect_terms(text)
        assert modified == text
        assert placeholder_map == {}

    def test_protect_longest_match_first(self):
        glossary = ManufacturingGlossary("en", "zh")
        glossary.add_term("non-conformance report", "bu he ge bao gao")
        glossary.add_term("non-conformance", "bu he ge")

        text = "Submit a non-conformance report immediately."
        modified, placeholder_map = glossary.protect_terms(text)

        # The longer term should match first, so "non-conformance report"
        # should be a single placeholder, not split.
        target_values = list(placeholder_map.values())
        assert "bu he ge bao gao" in target_values

    def test_protect_case_insensitive(self):
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("torque", "Drehmoment")

        text = "Apply the correct TORQUE setting."
        modified, placeholder_map = glossary.protect_terms(text)

        assert "TORQUE" not in modified
        assert len(placeholder_map) == 1

    def test_roundtrip_protect_restore(self):
        """Full protect -> translate -> restore cycle."""
        glossary = ManufacturingGlossary("en", "de")
        glossary.add_term("yield strength", "Streckgrenze")
        glossary.add_term("tensile strength", "Zugfestigkeit")

        source = "The yield strength and tensile strength must be verified."
        modified, pmap = glossary.protect_terms(source)

        # Simulate a translation engine that translates everything except
        # the placeholders.
        fake_translated = (
            modified.replace("The", "Die")
            .replace("and", "und")
            .replace("must be verified", "muss verifiziert werden")
        )

        restored = glossary.restore_terms(fake_translated, pmap)

        assert "Streckgrenze" in restored
        assert "Zugfestigkeit" in restored
        assert "__TERM_" not in restored


# =====================================================================
# Initialization
# =====================================================================


class TestInitialization:
    """Verify constructor behavior."""

    def test_source_and_target_lang_stored(self):
        glossary = ManufacturingGlossary("en", "zh")
        assert glossary.source_lang == "en"
        assert glossary.target_lang == "zh"

    def test_starts_empty_when_no_default_file(self):
        # Use a language pair unlikely to have a default glossary file.
        glossary = ManufacturingGlossary("xx", "yy")
        assert glossary.list_terms() == {}
