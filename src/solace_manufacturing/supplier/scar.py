"""SCAR 8D problem-solving workflow -- state machine for supplier corrective actions."""

from __future__ import annotations

from datetime import datetime, timezone

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import SCAR, SCARStep, Supplier
from solace_manufacturing.core.schemas import SCARCreate
from solace_manufacturing.supplier.schemas import SCARDetail

# ---------------------------------------------------------------------------
# 8D State Machine
# ---------------------------------------------------------------------------

# Ordered sequence of the 8D steps.  Each key maps to the single valid
# next state, forming a strict linear workflow.
_TRANSITIONS: dict[str, str] = {
    "initiated": "team_formed",
    "team_formed": "containment",
    "containment": "root_cause",
    "root_cause": "corrective_action",
    "corrective_action": "verification",
    "verification": "preventive_action",
    "preventive_action": "closed",
}

# All valid SCAR statuses (for reference / validation)
_ALL_STATUSES = set(_TRANSITIONS.keys()) | {"closed"}


def _scar_to_detail(scar: SCAR) -> SCARDetail:
    """Convert a SCAR ORM instance to a SCARDetail schema."""
    return SCARDetail(
        id=scar.id,
        supplier_id=scar.supplier_id,
        title=scar.title,
        description=scar.description,
        severity=scar.severity,
        status=scar.status,
        initiated_by=scar.initiated_by,
        created_at=scar.created_at,
        due_date=scar.due_date,
        closed_at=scar.closed_at,
    )


class SCARWorkflow:
    """Manages the SCAR 8D problem-solving lifecycle.

    The 8D sequence is enforced as a strict linear state machine:

    .. code-block:: text

        initiated -> team_formed -> containment -> root_cause
        -> corrective_action -> verification -> preventive_action -> closed

    Each ``advance_scar`` call moves the SCAR exactly one step forward,
    records a ``SCARStep``, and returns the updated detail.
    """

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_scar(
        self,
        supplier_id: str,
        title: str,
        description: str = "",
        severity: str = "major",
        initiated_by: str = "",
        due_date: datetime | None = None,
    ) -> SCARDetail:
        """Create a new SCAR in the ``initiated`` state.

        Parameters
        ----------
        supplier_id:
            ID of the supplier this SCAR is raised against.
        title:
            Short summary of the non-conformance.
        description:
            Detailed description of the issue.
        severity:
            One of ``"minor"``, ``"major"``, ``"critical"``.
        initiated_by:
            Name or ID of the person initiating the SCAR.
        due_date:
            Optional target completion date.

        Returns
        -------
        SCARDetail
            The newly created SCAR record.

        Raises
        ------
        ValueError
            If the supplier does not exist or the severity is invalid.
        """
        # Validate via shared schema
        create_data = SCARCreate(
            supplier_id=supplier_id,
            title=title,
            description=description,
            severity=severity,  # type: ignore[arg-type]
            initiated_by=initiated_by,
            due_date=due_date,
        )

        with get_session() as session:
            supplier = session.get(Supplier, supplier_id)
            if supplier is None:
                raise ValueError(f"Supplier '{supplier_id}' not found.")

            scar = SCAR(
                supplier_id=create_data.supplier_id,
                title=create_data.title,
                description=create_data.description,
                severity=create_data.severity,
                initiated_by=create_data.initiated_by,
                due_date=create_data.due_date,
            )
            session.add(scar)
            session.flush()
            detail = _scar_to_detail(scar)

        return detail

    # ------------------------------------------------------------------
    # Advance (state transition)
    # ------------------------------------------------------------------

    def advance_scar(
        self,
        scar_id: str,
        step_content: str,
        evidence_path: str | None = None,
        completed_by: str = "",
    ) -> SCARDetail:
        """Advance the SCAR to the next step in the 8D sequence.

        A ``SCARStep`` record is created to capture the work done at the
        current step before advancing.  If the target state is ``"closed"``,
        the ``closed_at`` timestamp is set automatically.

        Parameters
        ----------
        scar_id:
            ID of the SCAR to advance.
        step_content:
            Description of the work completed at the current step.
        evidence_path:
            Optional path to supporting evidence / documentation.
        completed_by:
            Name or ID of the person completing this step.

        Returns
        -------
        SCARDetail
            The SCAR after the state transition.

        Raises
        ------
        ValueError
            If the SCAR does not exist, is already closed, or the
            transition is invalid.
        """
        with get_session() as session:
            scar = session.get(SCAR, scar_id)
            if scar is None:
                raise ValueError(f"SCAR '{scar_id}' not found.")

            current_status = scar.status
            if current_status not in _TRANSITIONS:
                raise ValueError(
                    f"SCAR '{scar_id}' is in status '{current_status}' "
                    f"which has no further transitions (already closed)."
                )

            next_status = _TRANSITIONS[current_status]

            # Record the step for the transition
            now = datetime.now(timezone.utc)
            step = SCARStep(
                scar_id=scar_id,
                step_name=next_status,
                content=step_content,
                evidence_path=evidence_path,
                completed_by=completed_by,
                completed_at=now,
            )
            session.add(step)

            # Advance the state
            scar.status = next_status

            # If closing, set the closed timestamp
            if next_status == "closed":
                scar.closed_at = now

            session.flush()
            detail = _scar_to_detail(scar)

        return detail

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def get_scar(self, scar_id: str) -> SCARDetail:
        """Fetch a single SCAR by its ID.

        Raises
        ------
        ValueError
            If the SCAR does not exist.
        """
        with get_session() as session:
            scar = session.get(SCAR, scar_id)
            if scar is None:
                raise ValueError(f"SCAR '{scar_id}' not found.")
            detail = _scar_to_detail(scar)

        return detail

    # ------------------------------------------------------------------
    # List
    # ------------------------------------------------------------------

    def list_scars(
        self,
        supplier_id: str | None = None,
        status_filter: str | None = None,
    ) -> list[SCARDetail]:
        """Return a list of SCARs with optional filters.

        Parameters
        ----------
        supplier_id:
            If provided, only return SCARs for this supplier.
        status_filter:
            If provided, only return SCARs with this status.
        """
        with get_session() as session:
            query = session.query(SCAR)

            if supplier_id is not None:
                query = query.filter(SCAR.supplier_id == supplier_id)
            if status_filter is not None:
                if status_filter not in _ALL_STATUSES:
                    raise ValueError(
                        f"Invalid status filter '{status_filter}'. "
                        f"Must be one of {sorted(_ALL_STATUSES)}."
                    )
                query = query.filter(SCAR.status == status_filter)

            query = query.order_by(SCAR.created_at.desc())
            scars = query.all()
            details = [_scar_to_detail(s) for s in scars]

        return details

    # ------------------------------------------------------------------
    # Overdue
    # ------------------------------------------------------------------

    def get_overdue_scars(self) -> list[SCARDetail]:
        """Return all open SCARs whose due date has passed.

        Only SCARs that have a ``due_date`` set and are not yet ``"closed"``
        are considered.  Results are ordered by due date (most overdue first).
        """
        now = datetime.now(timezone.utc)

        with get_session() as session:
            scars = (
                session.query(SCAR)
                .filter(
                    SCAR.status != "closed",
                    SCAR.due_date.isnot(None),
                    SCAR.due_date < now,
                )
                .order_by(SCAR.due_date.asc())
                .all()
            )
            details = [_scar_to_detail(s) for s in scars]

        return details
