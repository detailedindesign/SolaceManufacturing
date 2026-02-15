"""Translation module — multi-language supply chain document translation."""

from solace_manufacturing.translation.glossary import ManufacturingGlossary
from solace_manufacturing.translation.service import TranslationService

__all__ = ["TranslationService", "ManufacturingGlossary"]
