"""Bridge between the inspection module and SolaceSentry.

Converts :class:`InspectionRecord` instances into observation payloads
that SolaceSentry's tribunal can evaluate against expectations.
"""

from __future__ import annotations

from typing import Any

from solace_manufacturing.core.schemas import InspectionRecord, SentryObservationPayload


def inspection_to_observation(record: InspectionRecord) -> dict[str, Any]:
    """Map an :class:`InspectionRecord` to a SolaceSentry observation payload.

    The returned ``dict`` is ready to be serialised to JSON and sent to
    the SolaceSentry observation ingestion endpoint.  It carries the full
    measurement data so the tribunal has everything it needs to compare
    actuals against expectations.

    Parameters
    ----------
    record:
        A completed (or in-progress) inspection record.

    Returns
    -------
    dict
        A dictionary conforming to the :class:`SentryObservationPayload`
        schema, suitable for ``json.dumps()`` or ``httpx.post(..., json=...)``.

    Examples
    --------
    >>> from solace_manufacturing.inspection.service import InspectionService
    >>> svc = InspectionService()
    >>> rec = svc.get_inspection("abc123")
    >>> payload = inspection_to_observation(rec)
    >>> # payload is now ready to POST to SolaceSentry
    """

    # Build measurement summaries
    measurements_data: list[dict[str, Any]] = []
    out_of_spec_details: list[dict[str, Any]] = []

    for m in record.measurements:
        m_entry = {
            "id": m.id,
            "characteristic": m.characteristic,
            "nominal": m.nominal,
            "tolerance_upper": m.tolerance_upper,
            "tolerance_lower": m.tolerance_lower,
            "actual": m.actual,
            "unit": m.unit,
            "in_spec": m.in_spec,
            "deviation": m.deviation,
            "deviation_pct": m.deviation_pct,
        }
        measurements_data.append(m_entry)

        if not m.in_spec:
            out_of_spec_details.append(
                {
                    "characteristic": m.characteristic,
                    "nominal": m.nominal,
                    "actual": m.actual,
                    "deviation": m.deviation,
                    "deviation_pct": m.deviation_pct,
                    "unit": m.unit,
                }
            )

    total = len(record.measurements)
    in_spec_count = sum(1 for m in record.measurements if m.in_spec)
    out_of_spec_count = total - in_spec_count

    payload = SentryObservationPayload(
        source="solace_manufacturing",
        source_module="inspection",
        data_type="inspection_result",
        data={
            "inspection_id": record.id,
            "type": record.type,
            "part_number": record.part_number,
            "lot_id": record.lot_id,
            "inspector": record.inspector,
            "status": record.status,
            "verdict": record.verdict,
            "notes": record.notes,
            "measurements": measurements_data,
            "summary": {
                "total_measurements": total,
                "in_spec_count": in_spec_count,
                "out_of_spec_count": out_of_spec_count,
                "pass_rate_pct": (round(in_spec_count / total * 100.0, 2) if total else None),
            },
            "out_of_spec_details": out_of_spec_details,
        },
        metadata={
            "created_at": (record.created_at.isoformat() if record.created_at else None),
            "completed_at": (record.completed_at.isoformat() if record.completed_at else None),
            "sentry_observation_id": record.sentry_observation_id,
        },
    )

    return payload.model_dump(mode="json")
