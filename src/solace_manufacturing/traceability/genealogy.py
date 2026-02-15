"""DAG-based lot genealogy — records transformations and traces lineage."""

from __future__ import annotations

from collections import deque

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Lot, LotTransformation, LotTransformationInput
from solace_manufacturing.traceability.schemas import (
    TraceNode,
    TraceResult,
    TransformationDetail,
)


class LotGenealogy:
    """Manages the directed acyclic graph (DAG) of lot transformations.

    A *transformation* records that one or more input lots were consumed
    or transformed into a single output lot via a named manufacturing
    process.  The resulting graph supports both forward tracing
    (downstream: what was produced *from* a lot) and backward tracing
    (upstream: what source lots went *into* a lot).
    """

    # ------------------------------------------------------------------
    # Record transformation
    # ------------------------------------------------------------------

    def record_transformation(
        self,
        input_lot_ids: list[str],
        output_lot_id: str,
        process_name: str,
        operator: str = "",
    ) -> TransformationDetail:
        """Record that input lots were transformed into an output lot.

        Parameters
        ----------
        input_lot_ids:
            List of lot IDs that were consumed as inputs.
        output_lot_id:
            The lot ID produced by the transformation.
        process_name:
            Human-readable name of the process (e.g. ``"CNC Milling"``).
        operator:
            Name or ID of the operator who performed the transformation.

        Returns
        -------
        TransformationDetail
            The persisted transformation record.

        Raises
        ------
        ValueError
            If any referenced lot does not exist, or if the input list
            is empty.
        """
        if not input_lot_ids:
            raise ValueError("At least one input lot ID is required.")

        with get_session() as session:
            # Validate that the output lot exists
            output_lot = session.get(Lot, output_lot_id)
            if output_lot is None:
                raise ValueError(f"Output lot '{output_lot_id}' not found.")

            # Validate that all input lots exist
            for input_id in input_lot_ids:
                input_lot = session.get(Lot, input_id)
                if input_lot is None:
                    raise ValueError(f"Input lot '{input_id}' not found.")

            # Create the transformation record
            transformation = LotTransformation(
                output_lot_id=output_lot_id,
                process_name=process_name,
                operator=operator,
            )
            session.add(transformation)
            session.flush()  # populate id and timestamp

            # Create the input association records
            for input_id in input_lot_ids:
                assoc = LotTransformationInput(
                    transformation_id=transformation.id,
                    input_lot_id=input_id,
                )
                session.add(assoc)
            session.flush()

            detail = TransformationDetail(
                id=transformation.id,
                output_lot_id=transformation.output_lot_id,
                input_lot_ids=list(input_lot_ids),
                process_name=transformation.process_name,
                operator=transformation.operator,
                timestamp=transformation.timestamp,
            )

        return detail

    # ------------------------------------------------------------------
    # Forward trace (downstream)
    # ------------------------------------------------------------------

    def trace_forward(self, lot_id: str, max_depth: int = 10) -> TraceResult:
        """Trace all lots produced FROM the given lot (downstream).

        Starting from ``lot_id``, performs a breadth-first traversal
        through transformations where this lot appears as an input,
        following the chain of output lots forward.

        Parameters
        ----------
        lot_id:
            The starting lot ID.
        max_depth:
            Maximum number of transformation hops to follow (default 10).

        Returns
        -------
        TraceResult
            Tree of downstream lots with depth tracking.

        Raises
        ------
        ValueError
            If the starting lot does not exist.
        """
        with get_session() as session:
            origin_lot = session.get(Lot, lot_id)
            if origin_lot is None:
                raise ValueError(f"Lot '{lot_id}' not found.")

            origin_lot_number = origin_lot.lot_number

            # BFS state
            root_nodes: list[TraceNode] = []
            visited: set[str] = {lot_id}
            all_affected: set[str] = set()

            # Queue entries: (current_lot_id, depth, parent_children_list)
            queue: deque[tuple[str, int, list[TraceNode]]] = deque()
            queue.append((lot_id, 0, root_nodes))

            while queue:
                current_id, depth, parent_children = queue.popleft()

                if depth >= max_depth:
                    continue

                # Find all transformations where this lot is an input
                transformations = (
                    session.query(LotTransformation)
                    .join(
                        LotTransformationInput,
                        LotTransformation.id == LotTransformationInput.transformation_id,
                    )
                    .filter(LotTransformationInput.input_lot_id == current_id)
                    .all()
                )

                for txn in transformations:
                    output_lot = session.get(Lot, txn.output_lot_id)
                    if output_lot is None:
                        continue

                    if txn.output_lot_id in visited:
                        continue
                    visited.add(txn.output_lot_id)
                    all_affected.add(txn.output_lot_id)

                    node = TraceNode(
                        lot_id=output_lot.id,
                        lot_number=output_lot.lot_number,
                        part_number=output_lot.part_number,
                        depth=depth + 1,
                        direction="forward",
                        process=txn.process_name,
                        timestamp=txn.timestamp,
                        children=[],
                    )
                    parent_children.append(node)
                    queue.append((output_lot.id, depth + 1, node.children))

        return TraceResult(
            origin_lot_id=lot_id,
            origin_lot_number=origin_lot_number,
            direction="forward",
            nodes=root_nodes,
            total_lots_affected=len(all_affected),
        )

    # ------------------------------------------------------------------
    # Backward trace (upstream)
    # ------------------------------------------------------------------

    def trace_backward(self, lot_id: str, max_depth: int = 10) -> TraceResult:
        """Trace all source lots that went INTO the given lot (upstream).

        Starting from ``lot_id``, performs a breadth-first traversal
        through transformations where this lot appears as an output,
        following the chain of input lots backward.

        Parameters
        ----------
        lot_id:
            The starting lot ID.
        max_depth:
            Maximum number of transformation hops to follow (default 10).

        Returns
        -------
        TraceResult
            Tree of upstream lots with depth tracking.

        Raises
        ------
        ValueError
            If the starting lot does not exist.
        """
        with get_session() as session:
            origin_lot = session.get(Lot, lot_id)
            if origin_lot is None:
                raise ValueError(f"Lot '{lot_id}' not found.")

            origin_lot_number = origin_lot.lot_number

            # BFS state
            root_nodes: list[TraceNode] = []
            visited: set[str] = {lot_id}
            all_affected: set[str] = set()

            # Queue entries: (current_lot_id, depth, parent_children_list)
            queue: deque[tuple[str, int, list[TraceNode]]] = deque()
            queue.append((lot_id, 0, root_nodes))

            while queue:
                current_id, depth, parent_children = queue.popleft()

                if depth >= max_depth:
                    continue

                # Find all transformations where this lot is an output
                transformations = (
                    session.query(LotTransformation)
                    .filter(LotTransformation.output_lot_id == current_id)
                    .all()
                )

                for txn in transformations:
                    # Get all input lots for this transformation
                    input_assocs = (
                        session.query(LotTransformationInput)
                        .filter(LotTransformationInput.transformation_id == txn.id)
                        .all()
                    )

                    for assoc in input_assocs:
                        if assoc.input_lot_id in visited:
                            continue
                        visited.add(assoc.input_lot_id)
                        all_affected.add(assoc.input_lot_id)

                        input_lot = session.get(Lot, assoc.input_lot_id)
                        if input_lot is None:
                            continue

                        node = TraceNode(
                            lot_id=input_lot.id,
                            lot_number=input_lot.lot_number,
                            part_number=input_lot.part_number,
                            depth=depth + 1,
                            direction="backward",
                            process=txn.process_name,
                            timestamp=txn.timestamp,
                            children=[],
                        )
                        parent_children.append(node)
                        queue.append((input_lot.id, depth + 1, node.children))

        return TraceResult(
            origin_lot_id=lot_id,
            origin_lot_number=origin_lot_number,
            direction="backward",
            nodes=root_nodes,
            total_lots_affected=len(all_affected),
        )

    # ------------------------------------------------------------------
    # Convenience: flat list of affected lot IDs
    # ------------------------------------------------------------------

    def get_affected_lots(self, lot_id: str) -> list[str]:
        """Return a flat list of all lot IDs in the forward trace.

        This is a convenience wrapper around :meth:`trace_forward` that
        collects every downstream lot ID into a simple list, which is
        useful for recall scenarios and containment actions.

        Parameters
        ----------
        lot_id:
            The starting lot ID.

        Returns
        -------
        list[str]
            All downstream lot IDs (does not include the origin lot).
        """
        trace = self.trace_forward(lot_id)
        affected: list[str] = []
        self._collect_lot_ids(trace.nodes, affected)
        return affected

    @staticmethod
    def _collect_lot_ids(nodes: list[TraceNode], result: list[str]) -> None:
        """Recursively collect lot IDs from a tree of TraceNodes."""
        for node in nodes:
            result.append(node.lot_id)
            if node.children:
                LotGenealogy._collect_lot_ids(node.children, result)
