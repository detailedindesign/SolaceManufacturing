"""Recall support — simulates product recalls and generates containment actions."""

from __future__ import annotations

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Lot
from solace_manufacturing.traceability.genealogy import LotGenealogy
from solace_manufacturing.traceability.schemas import RecallReport, TraceNode


def _collect_part_numbers(nodes: list[TraceNode], result: set[str]) -> None:
    """Recursively collect unique part numbers from a trace tree."""
    for node in nodes:
        result.add(node.part_number)
        if node.children:
            _collect_part_numbers(node.children, result)


def simulate_recall(lot_id: str) -> RecallReport:
    """Simulate a product recall starting from a suspect lot.

    Performs a forward trace from the given lot to identify every
    downstream lot that may be affected.  Returns a comprehensive
    report including the full trace tree and a severity assessment.

    Parameters
    ----------
    lot_id:
        The ID of the suspect lot that triggered the recall.

    Returns
    -------
    RecallReport
        Complete recall simulation results.

    Raises
    ------
    ValueError
        If the lot does not exist.
    """
    genealogy = LotGenealogy()

    # Build the full forward trace tree
    trace = genealogy.trace_forward(lot_id)

    # Collect all affected lot IDs (flat list)
    affected_lot_ids = genealogy.get_affected_lots(lot_id)

    # Collect unique part numbers from the trace tree
    affected_parts: set[str] = set()
    _collect_part_numbers(trace.nodes, affected_parts)

    # Also include the origin lot's part number
    with get_session() as session:
        origin_lot = session.get(Lot, lot_id)
        if origin_lot is not None:
            affected_parts.add(origin_lot.part_number)

    # Determine severity based on the number of downstream lots
    downstream_count = len(affected_lot_ids)
    if downstream_count == 0:
        severity = "low — no downstream lots affected"
    elif downstream_count <= 5:
        severity = f"moderate — limited downstream impact ({downstream_count} lots affected)"
    elif downstream_count <= 20:
        severity = f"high — significant downstream impact ({downstream_count} lots affected)"
    else:
        severity = f"critical — widespread downstream impact ({downstream_count} lots affected)"

    return RecallReport(
        affected_lots=affected_lot_ids,
        affected_part_numbers=sorted(affected_parts),
        trace_tree=trace,
        severity_assessment=severity,
    )


def get_containment_actions(lot_id: str) -> list[str]:
    """Generate recommended containment steps based on the lot's status.

    The recommendations vary depending on the current status of the
    suspect lot and how far downstream the material has travelled.

    Parameters
    ----------
    lot_id:
        The ID of the suspect lot.

    Returns
    -------
    list[str]
        Ordered list of recommended containment actions.

    Raises
    ------
    ValueError
        If the lot does not exist.
    """
    with get_session() as session:
        lot = session.get(Lot, lot_id)
        if lot is None:
            raise ValueError(f"Lot '{lot_id}' not found.")
        lot_status = lot.status
        lot_number = lot.lot_number

    genealogy = LotGenealogy()
    affected = genealogy.get_affected_lots(lot_id)

    actions: list[str] = []

    # Universal first steps
    actions.append(
        f"Immediately quarantine lot {lot_number} (ID: {lot_id}) to prevent "
        f"further use or shipment."
    )
    actions.append("Notify quality engineering and plant management of the suspect material.")

    # Status-specific actions
    if lot_status == "received":
        actions.append(
            "Segregate the lot in the incoming inspection area and mark as 'HOLD — Do Not Use'."
        )
        actions.append(
            "Contact the supplier to report the quality concern and request "
            "a corrective action (SCAR)."
        )

    elif lot_status == "in_process":
        actions.append("Halt all in-progress operations using material from this lot.")
        actions.append(
            "Identify and segregate all work-in-progress (WIP) parts produced from this lot."
        )

    elif lot_status == "finished":
        actions.append("Place a shipping hold on all finished goods produced from this lot.")
        actions.append("Conduct a 100% re-inspection of all finished parts from this lot.")

    elif lot_status == "shipped":
        actions.append(
            "Initiate customer notification for all shipments containing material from this lot."
        )
        actions.append("Coordinate with logistics to arrange product returns or field containment.")
        actions.append(
            "Prepare a formal recall notification in accordance with regulatory requirements."
        )

    elif lot_status == "quarantined":
        actions.append(
            "Verify quarantine is physically enforced — lot must be locked or segregated."
        )
        actions.append("Initiate Material Review Board (MRB) disposition process.")

    # Downstream actions
    if affected:
        actions.append(
            f"Trace and contain {len(affected)} downstream lot(s) that may also be affected."
        )
        actions.append(
            "Perform risk assessment on all downstream lots to determine "
            "if additional recalls are necessary."
        )

    # Universal closing steps
    actions.append(
        "Document all containment actions taken with timestamps and responsible personnel."
    )
    actions.append("Open a formal non-conformance report (NCR) and link it to this lot.")
    actions.append("Schedule a root cause analysis (RCA) within 48 hours of containment.")

    return actions
