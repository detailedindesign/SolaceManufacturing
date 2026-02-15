"""Traceability service — CRUD operations for material lots."""

from __future__ import annotations

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Lot
from solace_manufacturing.traceability.schemas import LotDetail


def _lot_to_detail(lot: Lot) -> LotDetail:
    """Convert a Lot ORM instance to a LotDetail schema."""
    return LotDetail(
        id=lot.id,
        lot_number=lot.lot_number,
        part_number=lot.part_number,
        quantity=lot.quantity,
        unit=lot.unit,
        supplier_id=lot.supplier_id,
        received_at=lot.received_at,
        status=lot.status,
    )


class TraceabilityService:
    """High-level service for managing material lots.

    All database access goes through ``get_session()`` so callers never
    interact with SQLAlchemy directly.
    """

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_lot(
        self,
        lot_number: str,
        part_number: str,
        quantity: float,
        unit: str = "pcs",
        supplier_id: str | None = None,
    ) -> LotDetail:
        """Create and persist a new material lot.

        Parameters
        ----------
        lot_number:
            Unique human-readable lot identifier (e.g. ``"LOT-2026-0001"``).
        part_number:
            The part number this lot contains.
        quantity:
            Quantity of material in this lot.
        unit:
            Unit of measure (default ``"pcs"``).
        supplier_id:
            Optional foreign key to the supplier who provided the lot.

        Returns
        -------
        LotDetail
            The newly created lot as a Pydantic schema.

        Raises
        ------
        ValueError
            If a lot with the same ``lot_number`` already exists.
        """
        with get_session() as session:
            existing = session.query(Lot).filter(Lot.lot_number == lot_number).first()
            if existing is not None:
                raise ValueError(f"Lot with lot_number '{lot_number}' already exists.")

            lot = Lot(
                lot_number=lot_number,
                part_number=part_number,
                quantity=quantity,
                unit=unit,
                supplier_id=supplier_id,
            )
            session.add(lot)
            session.flush()
            detail = _lot_to_detail(lot)

        return detail

    # ------------------------------------------------------------------
    # Retrieve by ID
    # ------------------------------------------------------------------

    def get_lot(self, lot_id: str) -> LotDetail:
        """Fetch a single lot by its primary key.

        Raises
        ------
        ValueError
            If the lot does not exist.
        """
        with get_session() as session:
            lot = session.get(Lot, lot_id)
            if lot is None:
                raise ValueError(f"Lot '{lot_id}' not found.")
            detail = _lot_to_detail(lot)

        return detail

    # ------------------------------------------------------------------
    # Retrieve by lot_number
    # ------------------------------------------------------------------

    def get_lot_by_number(self, lot_number: str) -> LotDetail:
        """Fetch a single lot by its unique lot number.

        Raises
        ------
        ValueError
            If no lot with the given lot_number exists.
        """
        with get_session() as session:
            lot = session.query(Lot).filter(Lot.lot_number == lot_number).first()
            if lot is None:
                raise ValueError(f"Lot with lot_number '{lot_number}' not found.")
            detail = _lot_to_detail(lot)

        return detail

    # ------------------------------------------------------------------
    # List / search
    # ------------------------------------------------------------------

    def list_lots(
        self,
        status_filter: str | None = None,
        part_number_filter: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[LotDetail]:
        """Return a paginated list of lots with optional filters.

        Parameters
        ----------
        status_filter:
            If provided, only return lots with this status
            (e.g. ``"received"``, ``"in_process"``, ``"quarantined"``).
        part_number_filter:
            If provided, only return lots for this part number.
        limit:
            Maximum number of records to return (default 50).
        offset:
            Number of records to skip (for pagination).

        Returns
        -------
        list[LotDetail]
            The matching lots ordered by ``received_at`` descending.
        """
        with get_session() as session:
            query = session.query(Lot)

            if status_filter is not None:
                query = query.filter(Lot.status == status_filter)
            if part_number_filter is not None:
                query = query.filter(Lot.part_number == part_number_filter)

            query = query.order_by(Lot.received_at.desc())
            lots = query.offset(offset).limit(limit).all()
            details = [_lot_to_detail(lot) for lot in lots]

        return details

    # ------------------------------------------------------------------
    # Update status
    # ------------------------------------------------------------------

    def update_lot_status(self, lot_id: str, status: str) -> LotDetail:
        """Update the status of an existing lot.

        Parameters
        ----------
        lot_id:
            Primary key of the lot to update.
        status:
            New status value.  Must be one of the values defined in the
            ``lot_status`` enum (``"received"``, ``"in_process"``,
            ``"finished"``, ``"shipped"``, ``"quarantined"``).

        Returns
        -------
        LotDetail
            The updated lot.

        Raises
        ------
        ValueError
            If the lot does not exist or the status value is invalid.
        """
        valid_statuses = {"received", "in_process", "finished", "shipped", "quarantined"}
        if status not in valid_statuses:
            raise ValueError(f"Invalid status '{status}'. Must be one of: {sorted(valid_statuses)}")

        with get_session() as session:
            lot = session.get(Lot, lot_id)
            if lot is None:
                raise ValueError(f"Lot '{lot_id}' not found.")

            lot.status = status
            session.flush()
            detail = _lot_to_detail(lot)

        return detail
