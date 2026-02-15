"""CAPA (Corrective and Preventive Action) tracking.

CAPAs share the database pattern with SCARs but follow a simpler workflow.
They are lightweight records used to track corrective or preventive actions
that may originate from audit findings, customer complaints, or SCAR
resolutions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import SCAR, Supplier

# ---------------------------------------------------------------------------
# CAPA-specific schemas
# ---------------------------------------------------------------------------


class CAPARecord(BaseModel):
    """Representation of a CAPA record.

    CAPAs reuse the SCAR database table with a naming convention that
    distinguishes them: the ``severity`` field stores the CAPA type
    (``"corrective"`` or ``"preventive"``), and the ``title`` is prefixed
    with ``[CAPA]``.
    """

    id: str
    title: str
    description: str
    capa_type: str  # "corrective" or "preventive"
    source: str  # originating source (e.g. "audit", "customer_complaint")
    assigned_to: str
    status: str
    notes: str
    created_at: datetime
    closed_at: datetime | None

    model_config = {"from_attributes": True}


# CAPA statuses (simplified workflow compared to full 8D)
CAPA_STATUSES = {"open", "in_progress", "verification", "closed"}


def _scar_to_capa_record(scar: SCAR) -> CAPARecord:
    """Convert a SCAR ORM row (used as CAPA backing store) to a CAPARecord."""
    # Extract CAPA type from severity field
    capa_type = scar.severity if scar.severity in ("corrective", "preventive") else "corrective"

    return CAPARecord(
        id=scar.id,
        title=scar.title.removeprefix("[CAPA] "),
        description=scar.description,
        capa_type=capa_type,
        source=scar.initiated_by,  # reuse initiated_by for source
        assigned_to=scar.initiated_by,  # assigned_to stored in initiated_by
        status=scar.status,
        notes=scar.description,
        created_at=scar.created_at,
        closed_at=scar.closed_at,
    )


class CAPAManager:
    """Manages Corrective and Preventive Action records.

    CAPAs share the SCAR database table with distinguishing conventions:

    * ``title`` is prefixed with ``[CAPA]``
    * ``severity`` stores the CAPA type (``"corrective"`` / ``"preventive"``)
    * ``initiated_by`` stores the assigned person
    * A simplified status workflow is used: open -> in_progress ->
      verification -> closed
    """

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_capa(
        self,
        title: str,
        description: str = "",
        capa_type: Literal["corrective", "preventive"] = "corrective",
        source: str = "",
        assigned_to: str = "",
        supplier_id: str | None = None,
    ) -> CAPARecord:
        """Create a new CAPA record.

        Parameters
        ----------
        title:
            Short summary of the corrective or preventive action.
        description:
            Detailed description of the action required.
        capa_type:
            ``"corrective"`` for fixing existing issues or ``"preventive"``
            for proactively preventing future issues.
        source:
            Origin of the CAPA (e.g. ``"audit"``, ``"customer_complaint"``,
            ``"scar_resolution"``).
        assigned_to:
            Name or ID of the person responsible for the action.
        supplier_id:
            Optional supplier ID to link the CAPA to a specific supplier.
            If not provided, a system-level placeholder supplier is used.

        Returns
        -------
        CAPARecord
            The newly created CAPA.

        Raises
        ------
        ValueError
            If a ``supplier_id`` is provided but does not exist.
        """
        with get_session() as session:
            # Resolve the supplier_id
            resolved_supplier_id = supplier_id
            if supplier_id is not None:
                supplier = session.get(Supplier, supplier_id)
                if supplier is None:
                    raise ValueError(f"Supplier '{supplier_id}' not found.")
            else:
                # Use the first available supplier or raise an error
                first_supplier = session.query(Supplier).first()
                if first_supplier is None:
                    raise ValueError(
                        "No suppliers exist. Create a supplier before creating a CAPA, "
                        "or provide an explicit supplier_id."
                    )
                resolved_supplier_id = first_supplier.id

            scar = SCAR(
                supplier_id=resolved_supplier_id,
                title=f"[CAPA] {title}",
                description=description,
                severity=capa_type,  # store CAPA type in severity field
                status="initiated",  # maps to "open" conceptually
                initiated_by=assigned_to or source,
            )
            session.add(scar)
            session.flush()

            record = _scar_to_capa_record(scar)

        return record

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update_capa(
        self,
        capa_id: str,
        status: str | None = None,
        notes: str | None = None,
    ) -> CAPARecord:
        """Update an existing CAPA's status and/or notes.

        Parameters
        ----------
        capa_id:
            ID of the CAPA to update.
        status:
            New status.  Must be one of ``"open"``, ``"in_progress"``,
            ``"verification"``, or ``"closed"``.
        notes:
            Additional notes to append or replace.

        Returns
        -------
        CAPARecord
            The updated CAPA record.

        Raises
        ------
        ValueError
            If the CAPA does not exist or the status is invalid.
        """
        # Map CAPA statuses to SCAR statuses for storage
        capa_to_scar_status = {
            "open": "initiated",
            "in_progress": "containment",
            "verification": "verification",
            "closed": "closed",
        }

        with get_session() as session:
            scar = session.get(SCAR, capa_id)
            if scar is None:
                raise ValueError(f"CAPA '{capa_id}' not found.")

            if status is not None:
                if status not in CAPA_STATUSES:
                    raise ValueError(
                        f"Invalid CAPA status '{status}'. Must be one of {sorted(CAPA_STATUSES)}."
                    )
                scar.status = capa_to_scar_status[status]

                if status == "closed":
                    scar.closed_at = datetime.now(timezone.utc)

            if notes is not None:
                scar.description = notes

            session.flush()
            record = _scar_to_capa_record(scar)

        return record

    # ------------------------------------------------------------------
    # List
    # ------------------------------------------------------------------

    def list_capas(
        self,
        status_filter: str | None = None,
        type_filter: Literal["corrective", "preventive"] | None = None,
    ) -> list[CAPARecord]:
        """Return a list of CAPA records with optional filters.

        Parameters
        ----------
        status_filter:
            If provided, only return CAPAs with this status.
        type_filter:
            If provided, only return CAPAs of this type
            (``"corrective"`` or ``"preventive"``).

        Returns
        -------
        list[CAPARecord]
            Matching CAPA records ordered by creation date (newest first).
        """
        # Map CAPA status filter to SCAR status for querying
        capa_to_scar_status = {
            "open": "initiated",
            "in_progress": "containment",
            "verification": "verification",
            "closed": "closed",
        }

        with get_session() as session:
            query = session.query(SCAR).filter(SCAR.title.like("[CAPA]%"))

            if status_filter is not None:
                if status_filter not in CAPA_STATUSES:
                    raise ValueError(
                        f"Invalid CAPA status filter '{status_filter}'. "
                        f"Must be one of {sorted(CAPA_STATUSES)}."
                    )
                scar_status = capa_to_scar_status[status_filter]
                query = query.filter(SCAR.status == scar_status)

            if type_filter is not None:
                query = query.filter(SCAR.severity == type_filter)

            query = query.order_by(SCAR.created_at.desc())
            scars = query.all()
            records = [_scar_to_capa_record(s) for s in scars]

        return records
