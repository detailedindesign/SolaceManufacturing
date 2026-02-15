"""Inspection service — orchestrates creating, measuring, and submitting inspections."""

from __future__ import annotations

from datetime import datetime, timezone

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Inspection, Measurement
from solace_manufacturing.core.schemas import (
    InspectionCreate,
    InspectionRecord,
    InspectionVerdict,
    MeasurementInput,
    MeasurementResult,
)


def _measurement_to_result(m: Measurement) -> MeasurementResult:
    """Convert a Measurement ORM instance to a MeasurementResult schema."""
    deviation = m.actual - m.nominal
    tolerance_range = m.tolerance_upper - m.tolerance_lower
    deviation_pct = (abs(deviation) / (tolerance_range / 2.0) * 100.0) if tolerance_range else 0.0
    return MeasurementResult(
        id=m.id,
        characteristic=m.characteristic,
        nominal=m.nominal,
        tolerance_upper=m.tolerance_upper,
        tolerance_lower=m.tolerance_lower,
        actual=m.actual,
        unit=m.unit,
        in_spec=m.in_spec,
        deviation=round(deviation, 6),
        deviation_pct=round(deviation_pct, 2),
    )


def _inspection_to_record(insp: Inspection) -> InspectionRecord:
    """Convert an Inspection ORM instance to an InspectionRecord schema."""
    return InspectionRecord(
        id=insp.id,
        type=insp.type,
        part_number=insp.part_number,
        lot_id=insp.lot_id,
        inspector=insp.inspector,
        status=insp.status,
        verdict=insp.verdict,
        notes=insp.notes,
        measurements=[_measurement_to_result(m) for m in insp.measurements],
        created_at=insp.created_at,
        completed_at=insp.completed_at,
        sentry_observation_id=insp.sentry_observation_id,
    )


class InspectionService:
    """High-level service for managing inspection workflows.

    All database access goes through ``get_session()`` context manager so
    callers never touch SQLAlchemy directly.
    """

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    def create_inspection(
        self,
        type: str,
        part_number: str,
        lot_id: str | None = None,
        inspector: str = "",
        notes: str = "",
    ) -> InspectionRecord:
        """Create a new inspection record and persist it.

        Parameters
        ----------
        type:
            One of ``"incoming"``, ``"in_process"``, or ``"final"``.
        part_number:
            The part number being inspected.
        lot_id:
            Optional lot/batch identifier.
        inspector:
            Name or ID of the inspector.
        notes:
            Free-form notes attached to the inspection.

        Returns
        -------
        InspectionRecord
            The newly created inspection as a Pydantic schema.
        """
        # Validate through Pydantic first so we get clean error messages
        create_data = InspectionCreate(
            type=type,  # type: ignore[arg-type]
            part_number=part_number,
            lot_id=lot_id,
            inspector=inspector,
            notes=notes,
        )

        with get_session() as session:
            inspection = Inspection(
                type=create_data.type,
                part_number=create_data.part_number,
                lot_id=create_data.lot_id,
                inspector=create_data.inspector,
                notes=create_data.notes,
            )
            session.add(inspection)
            session.flush()  # populate defaults (id, created_at, etc.)
            record = _inspection_to_record(inspection)

        return record

    # ------------------------------------------------------------------
    # Record measurement
    # ------------------------------------------------------------------

    def record_measurement(
        self,
        inspection_id: str,
        characteristic: str,
        nominal: float,
        tolerance_upper: float,
        tolerance_lower: float,
        actual: float,
        unit: str = "mm",
    ) -> MeasurementResult:
        """Add a single measurement to an open inspection.

        The ``in_spec`` flag is computed automatically based on whether the
        actual value falls within *[tolerance_lower, tolerance_upper]*.

        Parameters
        ----------
        inspection_id:
            ID of the parent inspection (must have status ``"open"``).
        characteristic:
            Name of the measured characteristic (e.g. ``"OD"``, ``"Length"``).
        nominal:
            Nominal / target value.
        tolerance_upper:
            Upper specification limit.
        tolerance_lower:
            Lower specification limit.
        actual:
            The measured actual value.
        unit:
            Unit of measure (default ``"mm"``).

        Returns
        -------
        MeasurementResult
            The recorded measurement with computed deviation fields.

        Raises
        ------
        ValueError
            If the inspection does not exist or is not in ``"open"`` status.
        """
        # Validate through Pydantic
        MeasurementInput(
            characteristic=characteristic,
            nominal=nominal,
            tolerance_upper=tolerance_upper,
            tolerance_lower=tolerance_lower,
            actual=actual,
            unit=unit,
        )

        with get_session() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None:
                raise ValueError(f"Inspection '{inspection_id}' not found.")
            if inspection.status != "open":
                raise ValueError(
                    f"Inspection '{inspection_id}' has status '{inspection.status}'; "
                    "measurements can only be added while status is 'open'."
                )

            in_spec = tolerance_lower <= actual <= tolerance_upper

            measurement = Measurement(
                inspection_id=inspection_id,
                characteristic=characteristic,
                nominal=nominal,
                tolerance_upper=tolerance_upper,
                tolerance_lower=tolerance_lower,
                actual=actual,
                unit=unit,
                in_spec=in_spec,
            )
            session.add(measurement)
            session.flush()
            result = _measurement_to_result(measurement)

        return result

    # ------------------------------------------------------------------
    # Retrieve single
    # ------------------------------------------------------------------

    def get_inspection(self, inspection_id: str) -> InspectionRecord:
        """Fetch a single inspection by its ID.

        Raises
        ------
        ValueError
            If the inspection does not exist.
        """
        with get_session() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None:
                raise ValueError(f"Inspection '{inspection_id}' not found.")
            record = _inspection_to_record(inspection)
        return record

    # ------------------------------------------------------------------
    # List / search
    # ------------------------------------------------------------------

    def list_inspections(
        self,
        type_filter: str | None = None,
        status_filter: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[InspectionRecord]:
        """Return a paginated list of inspections with optional filters.

        Parameters
        ----------
        type_filter:
            If provided, only return inspections of this type
            (``"incoming"``, ``"in_process"``, ``"final"``).
        status_filter:
            If provided, only return inspections with this status
            (``"open"``, ``"submitted"``, ``"accepted"``, ``"rejected"``).
        limit:
            Maximum number of records to return (default 50).
        offset:
            Number of records to skip (for pagination).
        """
        with get_session() as session:
            query = session.query(Inspection)

            if type_filter is not None:
                query = query.filter(Inspection.type == type_filter)
            if status_filter is not None:
                query = query.filter(Inspection.status == status_filter)

            query = query.order_by(Inspection.created_at.desc())
            inspections = query.offset(offset).limit(limit).all()
            records = [_inspection_to_record(i) for i in inspections]

        return records

    # ------------------------------------------------------------------
    # Submit / verdict
    # ------------------------------------------------------------------

    def submit_inspection(self, inspection_id: str) -> InspectionVerdict:
        """Submit an open inspection, compute the verdict, and persist it.

        The verdict is determined as follows:
        - **accept**: all measurements are in spec.
        - **reject**: any measurement is out of spec.
        - **conditional**: the inspection has *no* measurements (verdict
          cannot be determined automatically).

        Parameters
        ----------
        inspection_id:
            ID of the inspection to submit.

        Returns
        -------
        InspectionVerdict
            Summary of the submission including pass/fail counts.

        Raises
        ------
        ValueError
            If the inspection does not exist or is not in ``"open"`` status.
        """
        with get_session() as session:
            inspection = session.get(Inspection, inspection_id)
            if inspection is None:
                raise ValueError(f"Inspection '{inspection_id}' not found.")
            if inspection.status != "open":
                raise ValueError(
                    f"Inspection '{inspection_id}' has status '{inspection.status}'; "
                    "only 'open' inspections can be submitted."
                )

            measurements = inspection.measurements
            total = len(measurements)
            in_spec_count = sum(1 for m in measurements if m.in_spec)
            out_of_spec_count = total - in_spec_count

            # Find worst deviation
            worst_deviation_pct: float = 0.0
            worst_characteristic: str = ""
            for m in measurements:
                tol_range = m.tolerance_upper - m.tolerance_lower
                half_tol = tol_range / 2.0 if tol_range else 1.0
                dev_pct = abs(m.actual - m.nominal) / half_tol * 100.0
                if dev_pct > worst_deviation_pct:
                    worst_deviation_pct = round(dev_pct, 2)
                    worst_characteristic = m.characteristic

            # Determine verdict
            if total == 0:
                verdict = "conditional"
            elif out_of_spec_count == 0:
                verdict = "accept"
            else:
                verdict = "reject"

            # Persist
            inspection.status = "submitted"
            inspection.verdict = verdict
            inspection.completed_at = datetime.now(timezone.utc)
            session.flush()

        return InspectionVerdict(
            inspection_id=inspection_id,
            verdict=verdict,  # type: ignore[arg-type]
            total_measurements=total,
            in_spec_count=in_spec_count,
            out_of_spec_count=out_of_spec_count,
            worst_deviation_pct=worst_deviation_pct,
            worst_characteristic=worst_characteristic,
        )
