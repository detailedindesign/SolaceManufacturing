"""Configurable inspection checklists for common manufacturing scenarios.

Provides a lightweight, serialisable checklist system that can be attached
to inspections to ensure all required checks are completed before
submission.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

# ------------------------------------------------------------------
# Core data structures
# ------------------------------------------------------------------


class CheckType(str, Enum):
    """The kind of check a checklist item represents."""

    VISUAL = "visual"
    DIMENSIONAL = "dimensional"
    FUNCTIONAL = "functional"


@dataclass
class ChecklistItem:
    """A single item on an inspection checklist.

    Attributes
    ----------
    name:
        Short identifier (e.g. ``"surface_finish"``).
    description:
        Human-readable description of what to check.
    check_type:
        Category of check -- visual, dimensional, or functional.
    required:
        Whether this item *must* be completed before the checklist can
        be considered finished.
    """

    name: str
    description: str
    check_type: Literal["visual", "dimensional", "functional"]
    required: bool = True


@dataclass
class ChecklistEntry:
    """Runtime state of a single checklist item."""

    item: ChecklistItem
    completed: bool = False
    result: str = ""  # "pass", "fail", or free-form note
    completed_by: str = ""
    completed_at: datetime | None = None


@dataclass
class Checklist:
    """A named collection of :class:`ChecklistItem` instances with completion tracking.

    Parameters
    ----------
    name:
        Display name for the checklist.
    description:
        What this checklist covers.
    items:
        The ordered list of items to check.
    """

    name: str
    description: str = ""
    _entries: list[ChecklistEntry] = field(default_factory=list, init=False, repr=False)

    # Populated via ``add_item`` or the ``items`` helper in ``__post_init__``.
    _items: list[ChecklistItem] = field(default_factory=list, init=False, repr=False)

    # Accept items through the constructor for convenience.
    items: list[ChecklistItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Seed from constructor list, then clear the public field so we
        # are the single source of truth through _items / _entries.
        for item in self.items:
            self.add_item(item)
        # Reset the init-only helper so it doesn't confuse callers.
        object.__setattr__(self, "items", [])

    # ------------------------------------------------------------------
    # Mutators
    # ------------------------------------------------------------------

    def add_item(self, item: ChecklistItem) -> None:
        """Append a new item to the checklist."""
        self._items.append(item)
        self._entries.append(ChecklistEntry(item=item))

    def complete_item(
        self,
        name: str,
        result: str,
        completed_by: str = "",
    ) -> None:
        """Mark an item as completed.

        Parameters
        ----------
        name:
            The ``ChecklistItem.name`` to mark.
        result:
            Outcome of the check (e.g. ``"pass"``, ``"fail"``, or a note).
        completed_by:
            Name or ID of the person who performed the check.

        Raises
        ------
        KeyError
            If no item with the given name exists.
        """
        for entry in self._entries:
            if entry.item.name == name:
                entry.completed = True
                entry.result = result
                entry.completed_by = completed_by
                entry.completed_at = datetime.now(timezone.utc)
                return
        raise KeyError(f"No checklist item named '{name}'.")

    def reset_item(self, name: str) -> None:
        """Reset a previously completed item back to incomplete."""
        for entry in self._entries:
            if entry.item.name == name:
                entry.completed = False
                entry.result = ""
                entry.completed_by = ""
                entry.completed_at = None
                return
        raise KeyError(f"No checklist item named '{name}'.")

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    @property
    def all_items(self) -> list[ChecklistItem]:
        """Return a copy of the ordered item list."""
        return list(self._items)

    @property
    def entries(self) -> list[ChecklistEntry]:
        """Return a copy of the ordered entry list."""
        return list(self._entries)

    @property
    def total_count(self) -> int:
        return len(self._entries)

    @property
    def completed_count(self) -> int:
        return sum(1 for e in self._entries if e.completed)

    @property
    def required_count(self) -> int:
        return sum(1 for e in self._entries if e.item.required)

    @property
    def required_completed_count(self) -> int:
        return sum(1 for e in self._entries if e.item.required and e.completed)

    @property
    def is_complete(self) -> bool:
        """True when every *required* item has been completed."""
        return all(entry.completed for entry in self._entries if entry.item.required)

    @property
    def progress_pct(self) -> float:
        """Percentage of *all* items completed (0.0 -- 100.0)."""
        if not self._entries:
            return 100.0
        return round(self.completed_count / self.total_count * 100.0, 1)

    def pending_items(self) -> list[ChecklistItem]:
        """Return items that are not yet completed."""
        return [e.item for e in self._entries if not e.completed]

    def failed_items(self) -> list[ChecklistItem]:
        """Return items whose result is ``"fail"``."""
        return [e.item for e in self._entries if e.completed and e.result.lower() == "fail"]

    def to_dict(self) -> dict[str, Any]:
        """Serialise the checklist state to a plain dict (JSON-friendly)."""
        return {
            "name": self.name,
            "description": self.description,
            "is_complete": self.is_complete,
            "progress_pct": self.progress_pct,
            "entries": [
                {
                    "name": e.item.name,
                    "description": e.item.description,
                    "check_type": e.item.check_type,
                    "required": e.item.required,
                    "completed": e.completed,
                    "result": e.result,
                    "completed_by": e.completed_by,
                    "completed_at": (e.completed_at.isoformat() if e.completed_at else None),
                }
                for e in self._entries
            ],
        }


# ======================================================================
# Pre-built checklists for common incoming inspection scenarios
# ======================================================================


def incoming_raw_material_checklist() -> Checklist:
    """Checklist for incoming raw material / stock inspection."""
    return Checklist(
        name="Incoming Raw Material Inspection",
        description="Standard checks for raw material lots upon receipt.",
        items=[
            ChecklistItem(
                name="packaging_integrity",
                description="Verify packaging is undamaged and sealed.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="labeling",
                description=(
                    "Confirm label matches PO: part number, lot/heat number, "
                    "quantity, supplier name."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="certificate_of_conformance",
                description="Certificate of Conformance (CoC) is present and matches lot.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="material_test_report",
                description=(
                    "Material test report (MTR) is present with chemistry and "
                    "mechanical properties within spec."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="visual_surface",
                description=(
                    "Surface is free of corrosion, cracks, pitting, and "
                    "foreign material contamination."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="dimensional_od",
                description="Measure outside diameter at 3 locations and verify within tolerance.",
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="dimensional_length",
                description="Measure length / thickness and verify within tolerance.",
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="quantity_count",
                description="Verify received quantity matches packing list and PO.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="storage_requirements",
                description=(
                    "Confirm any special storage requirements (temp, humidity) "
                    "are noted and can be met."
                ),
                check_type="visual",
                required=False,
            ),
        ],
    )


def incoming_component_checklist() -> Checklist:
    """Checklist for incoming purchased components / sub-assemblies."""
    return Checklist(
        name="Incoming Component Inspection",
        description="Standard checks for purchased parts and sub-assemblies.",
        items=[
            ChecklistItem(
                name="packaging_condition",
                description="Inspect shipping container for damage; note any concerns.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="part_number_match",
                description="Part number on label matches purchase order and drawing.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="revision_level",
                description="Drawing revision level on CoC matches current released revision.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="visual_workmanship",
                description=(
                    "No burrs, sharp edges, tool marks, discolouration, or "
                    "cosmetic defects beyond acceptable limits."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="critical_dimensions",
                description=(
                    "Measure all critical-to-quality (CTQ) dimensions per "
                    "inspection plan; record actuals."
                ),
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="thread_gage",
                description="Verify threaded features with go/no-go gages.",
                check_type="dimensional",
                required=False,
            ),
            ChecklistItem(
                name="functional_fit",
                description=("Perform fit check with mating part or assembly fixture."),
                check_type="functional",
                required=False,
            ),
            ChecklistItem(
                name="traceability_marking",
                description=(
                    "Part is marked with lot/serial number per traceability requirements."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="quantity_verification",
                description="Count / weigh and confirm quantity against packing list.",
                check_type="visual",
                required=True,
            ),
        ],
    )


def incoming_fastener_checklist() -> Checklist:
    """Checklist for incoming fasteners (bolts, nuts, screws, rivets)."""
    return Checklist(
        name="Incoming Fastener Inspection",
        description="Checks for fastener lots per industry standards.",
        items=[
            ChecklistItem(
                name="packaging_labeling",
                description=(
                    "Bag/box label shows correct part number, lot, grade/class, "
                    "quantity, and supplier."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="coc_present",
                description="Certificate of Conformance accompanies the shipment.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="head_marking",
                description="Head markings (grade, manufacturer) match specification.",
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="plating_coating",
                description=(
                    "Plating or coating is uniform, free of blistering, flaking, or bare spots."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="thread_go_gage",
                description="Go thread gage passes freely through full engagement length.",
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="thread_nogo_gage",
                description="No-go thread gage does not engage more than 2 turns.",
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="grip_length",
                description="Measure grip length / total length; verify within tolerance.",
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="hardness_test",
                description="Perform hardness test on sample per applicable standard.",
                check_type="functional",
                required=False,
            ),
            ChecklistItem(
                name="quantity_check",
                description="Verify quantity by count or weight.",
                check_type="visual",
                required=True,
            ),
        ],
    )


def incoming_electronics_checklist() -> Checklist:
    """Checklist for incoming electronic components (PCBs, ICs, connectors)."""
    return Checklist(
        name="Incoming Electronics Inspection",
        description="Standard checks for electronic components and assemblies.",
        items=[
            ChecklistItem(
                name="esd_packaging",
                description=(
                    "Components are in proper ESD-safe packaging "
                    "(moisture barrier bag, desiccant present if applicable)."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="moisture_indicator",
                description="Humidity indicator card is within acceptable range.",
                check_type="visual",
                required=False,
            ),
            ChecklistItem(
                name="label_verification",
                description=(
                    "Manufacturer part number, date code, lot code, and quantity on label match PO."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="visual_leads_pins",
                description=(
                    "Leads/pins are straight, free of oxidation, and show no "
                    "signs of prior soldering."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="counterfeit_screening",
                description=(
                    "Verify part markings, date codes, and packaging against "
                    "known-good reference; check for signs of remarking or "
                    "resurfacing."
                ),
                check_type="visual",
                required=True,
            ),
            ChecklistItem(
                name="dimensional_check",
                description=(
                    "Compare physical dimensions to datasheet footprint using "
                    "calipers or optical comparator."
                ),
                check_type="dimensional",
                required=True,
            ),
            ChecklistItem(
                name="electrical_test",
                description=(
                    "Perform basic electrical test (continuity, resistance, "
                    "capacitance, or functional test) on sample."
                ),
                check_type="functional",
                required=False,
            ),
            ChecklistItem(
                name="quantity_verification",
                description="Verify reel/tray/bag count matches packing list.",
                check_type="visual",
                required=True,
            ),
        ],
    )
