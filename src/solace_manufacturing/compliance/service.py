"""Compliance service for retrieving standards, checklists, and clause information."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from solace_manufacturing.compliance.standards.as9100 import (
    AS9100_ADDITIONS,
)
from solace_manufacturing.compliance.standards.as9100 import (
    get_full_standard as _as9100_full,
)
from solace_manufacturing.compliance.standards.iatf16949 import (
    IATF16949_ADDITIONS,
)
from solace_manufacturing.compliance.standards.iatf16949 import (
    get_full_standard as _iatf_full,
)
from solace_manufacturing.compliance.standards.iso9001 import (
    ISO9001_CLAUSES,
)

if TYPE_CHECKING:
    from collections.abc import Callable

# Map of supported standard names to their clause data retrieval functions.
_STANDARD_REGISTRY: dict[str, dict[str, Any]] = {
    "iso9001": ISO9001_CLAUSES,
    "as9100": AS9100_ADDITIONS,
    "iatf16949": IATF16949_ADDITIONS,
}

_FULL_STANDARD_BUILDERS: dict[str, Callable[..., dict[str, Any]]] = {
    "iso9001": lambda: ISO9001_CLAUSES,
    "as9100": _as9100_full,
    "iatf16949": _iatf_full,
}


@dataclass
class ChecklistItem:
    """A single checklist item for audit preparation or execution."""

    clause_number: str
    title: str
    requirements: list[str]
    evidence_types: list[str] = field(default_factory=list)
    status: str = "pending"

    def to_dict(self) -> dict[str, Any]:
        """Serialise the checklist item to a plain dictionary."""
        return {
            "clause_number": self.clause_number,
            "title": self.title,
            "requirements": self.requirements,
            "evidence_types": self.evidence_types,
            "status": self.status,
        }


class ComplianceService:
    """High-level service for interacting with compliance standards data.

    Supports three standards:
    - ``iso9001``  -- ISO 9001:2015 base clauses
    - ``as9100``   -- AS9100 Rev D (ISO 9001 + aerospace additions)
    - ``iatf16949`` -- IATF 16949:2016 (ISO 9001 + automotive additions)
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_standard(self, name: str) -> dict[str, Any]:
        """Return the full clause data for the requested standard.

        For ``as9100`` and ``iatf16949`` this returns the merged
        standard (ISO 9001 base + industry additions).

        Args:
            name: One of ``"iso9001"``, ``"as9100"``, ``"iatf16949"``.

        Returns:
            A dictionary keyed by top-level clause number.

        Raises:
            ValueError: If *name* is not a recognised standard.
        """
        name_lower = name.lower().replace("-", "").replace(" ", "").replace(":", "")
        builder = _FULL_STANDARD_BUILDERS.get(name_lower)
        if builder is None:
            supported = ", ".join(sorted(_FULL_STANDARD_BUILDERS))
            raise ValueError(f"Unknown standard '{name}'. Supported standards: {supported}")
        return builder()

    def get_checklist(
        self,
        standard: str,
        scope: list[str] | None = None,
    ) -> list[ChecklistItem]:
        """Generate an audit checklist for the given standard.

        Args:
            standard: One of ``"iso9001"``, ``"as9100"``, ``"iatf16949"``.
            scope: An optional list of top-level clause numbers (e.g.
                ``["7", "8"]``) to restrict the checklist to.  If
                ``None``, all clauses are included.

        Returns:
            A list of :class:`ChecklistItem` instances, one per subclause,
            each with *status* set to ``"pending"``.
        """
        clause_data = self.get_standard(standard)
        items: list[ChecklistItem] = []

        for clause_num in sorted(
            clause_data,
            key=lambda k: [int(p) if p.isdigit() else p for p in k.split(".")],
        ):
            if scope is not None and clause_num not in scope:
                continue

            clause = clause_data[clause_num]
            subclauses = clause.get("subclauses", {})

            if not subclauses:
                # Top-level clause without explicit subclauses (unlikely but safe)
                items.append(
                    ChecklistItem(
                        clause_number=clause_num,
                        title=clause["title"],
                        requirements=clause.get("requirements", []),
                        evidence_types=clause.get("evidence_types", []),
                    )
                )
                continue

            for sub_num in sorted(
                subclauses,
                key=lambda k: [int(p) if p.isdigit() else p for p in k.split(".")],
            ):
                sub = subclauses[sub_num]
                items.append(
                    ChecklistItem(
                        clause_number=sub_num,
                        title=sub["title"],
                        requirements=sub.get("requirements", []),
                        evidence_types=sub.get("evidence_types", []),
                    )
                )

        return items

    def get_clause_info(
        self,
        standard: str,
        clause: str,
    ) -> dict[str, Any] | None:
        """Return detailed information about a specific clause.

        The method looks up the clause within the full (merged) standard
        and returns its title, requirements, and evidence types.

        Args:
            standard: One of ``"iso9001"``, ``"as9100"``, ``"iatf16949"``.
            clause: A clause identifier such as ``"4.1"`` or ``"8.5.1.1"``.

        Returns:
            A dictionary with ``title``, ``requirements``, and
            ``evidence_types`` keys, or ``None`` if the clause is not
            found.
        """
        clause_data = self.get_standard(standard)
        parts = clause.split(".")

        # Find top-level clause
        top = parts[0]
        top_clause = clause_data.get(top)
        if top_clause is None:
            return None

        if len(parts) == 1:
            return {
                "clause_number": top,
                "title": top_clause["title"],
                "subclauses": list(top_clause.get("subclauses", {}).keys()),
            }

        # Look through subclauses for an exact match
        subclauses = top_clause.get("subclauses", {})
        subclause = subclauses.get(clause)
        if subclause is not None:
            return {
                "clause_number": clause,
                "title": subclause["title"],
                "requirements": subclause.get("requirements", []),
                "evidence_types": subclause.get("evidence_types", []),
            }

        return None

    def list_standards(self) -> list[str]:
        """Return the list of supported standard identifiers.

        Returns:
            A sorted list of standard name strings.
        """
        return sorted(_FULL_STANDARD_BUILDERS)
