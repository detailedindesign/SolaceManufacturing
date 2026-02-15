"""Weighted supplier scorecard -- calculate, persist, and rank supplier scores."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 - used at runtime

from sqlalchemy import desc

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import Supplier, SupplierScore
from solace_manufacturing.core.schemas import SupplierScoreResult
from solace_manufacturing.supplier.schemas import ScorecardWeights

# ---------------------------------------------------------------------------
# Grade mapping
# ---------------------------------------------------------------------------

_GRADE_THRESHOLDS: list[tuple[float, str]] = [
    (90.0, "A"),
    (80.0, "B"),
    (70.0, "C"),
    (60.0, "D"),
]


def _score_to_grade(score: float) -> str:
    """Map a numeric score (0-100) to a letter grade.

    * A  >= 90
    * B  >= 80
    * C  >= 70
    * D  >= 60
    * F  <  60
    """
    for threshold, grade in _GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "F"


def _format_period(period_start: datetime, period_end: datetime) -> str:
    """Return a human-readable period string, e.g. ``'2026-01 to 2026-03'``."""
    return f"{period_start.strftime('%Y-%m-%d')} to {period_end.strftime('%Y-%m-%d')}"


def _score_row_to_result(row: SupplierScore, supplier_name: str) -> SupplierScoreResult:
    """Convert a SupplierScore ORM row into a SupplierScoreResult schema."""
    return SupplierScoreResult(
        supplier_id=row.supplier_id,
        supplier_name=supplier_name,
        period=_format_period(row.period_start, row.period_end),
        quality_score=row.quality_score,
        delivery_score=row.delivery_score,
        cost_score=row.cost_score,
        responsiveness_score=row.responsiveness_score,
        overall_score=row.overall_score,
        grade=_score_to_grade(row.overall_score),  # type: ignore[arg-type]
    )


class SupplierScorecard:
    """Weighted supplier scorecard calculator.

    Default weights:
        * Quality        40 %
        * Delivery       25 %
        * Cost           20 %
        * Responsiveness 15 %

    Weights are configurable per call via a ``ScorecardWeights`` instance.
    """

    # ------------------------------------------------------------------
    # Calculate & persist
    # ------------------------------------------------------------------

    def calculate_score(
        self,
        supplier_id: str,
        quality_score: float,
        delivery_score: float,
        cost_score: float,
        responsiveness_score: float,
        period_start: datetime,
        period_end: datetime,
        weights: ScorecardWeights | None = None,
    ) -> SupplierScoreResult:
        """Calculate the weighted overall score, persist it, and return the result.

        Parameters
        ----------
        supplier_id:
            The supplier to score.
        quality_score:
            Quality dimension score (0--100).
        delivery_score:
            Delivery dimension score (0--100).
        cost_score:
            Cost dimension score (0--100).
        responsiveness_score:
            Responsiveness dimension score (0--100).
        period_start:
            Start of the evaluation period.
        period_end:
            End of the evaluation period.
        weights:
            Optional custom weights. Defaults to the standard 40/25/20/15 split.

        Returns
        -------
        SupplierScoreResult
            The computed score with grade.

        Raises
        ------
        ValueError
            If the supplier does not exist or scores are out of range.
        """
        if weights is None:
            weights = ScorecardWeights()

        # Validate that weights sum to approximately 1.0
        weight_sum = weights.quality + weights.delivery + weights.cost + weights.responsiveness
        if abs(weight_sum - 1.0) > 0.01:
            raise ValueError(f"Scorecard weights must sum to 1.0 (got {weight_sum:.4f}).")

        # Validate score ranges
        for name, value in [
            ("quality_score", quality_score),
            ("delivery_score", delivery_score),
            ("cost_score", cost_score),
            ("responsiveness_score", responsiveness_score),
        ]:
            if not (0.0 <= value <= 100.0):
                raise ValueError(f"{name} must be between 0 and 100 (got {value}).")

        overall = round(
            quality_score * weights.quality
            + delivery_score * weights.delivery
            + cost_score * weights.cost
            + responsiveness_score * weights.responsiveness,
            2,
        )

        with get_session() as session:
            supplier = session.get(Supplier, supplier_id)
            if supplier is None:
                raise ValueError(f"Supplier '{supplier_id}' not found.")

            score_row = SupplierScore(
                supplier_id=supplier_id,
                period_start=period_start,
                period_end=period_end,
                quality_score=quality_score,
                delivery_score=delivery_score,
                cost_score=cost_score,
                responsiveness_score=responsiveness_score,
                overall_score=overall,
            )
            session.add(score_row)
            session.flush()

            result = _score_row_to_result(score_row, supplier.name)

        return result

    # ------------------------------------------------------------------
    # History
    # ------------------------------------------------------------------

    def get_score_history(
        self,
        supplier_id: str,
        periods: int = 12,
    ) -> list[SupplierScoreResult]:
        """Return the most recent score records for a supplier.

        Parameters
        ----------
        supplier_id:
            The supplier whose history to retrieve.
        periods:
            Maximum number of scoring periods to return (default 12).

        Returns
        -------
        list[SupplierScoreResult]
            Scores ordered from most recent to oldest.

        Raises
        ------
        ValueError
            If the supplier does not exist.
        """
        with get_session() as session:
            supplier = session.get(Supplier, supplier_id)
            if supplier is None:
                raise ValueError(f"Supplier '{supplier_id}' not found.")

            rows = (
                session.query(SupplierScore)
                .filter(SupplierScore.supplier_id == supplier_id)
                .order_by(desc(SupplierScore.period_end))
                .limit(periods)
                .all()
            )

            results = [_score_row_to_result(row, supplier.name) for row in rows]

        return results

    # ------------------------------------------------------------------
    # Rank
    # ------------------------------------------------------------------

    def rank_suppliers(
        self,
        category: str | None = None,
    ) -> list[SupplierScoreResult]:
        """Rank suppliers by their most recent overall score.

        For each supplier the most recent ``SupplierScore`` record is used.
        Results are sorted from highest to lowest overall score.

        Parameters
        ----------
        category:
            If provided, only rank suppliers in this category.

        Returns
        -------
        list[SupplierScoreResult]
            Ranked list of supplier scores (highest first).
        """
        with get_session() as session:
            # Build supplier query with optional category filter
            supplier_query = session.query(Supplier)
            if category is not None:
                supplier_query = supplier_query.filter(Supplier.category == category)

            suppliers = supplier_query.all()

            results: list[SupplierScoreResult] = []
            for supplier in suppliers:
                # Get most recent score for each supplier
                latest_score = (
                    session.query(SupplierScore)
                    .filter(SupplierScore.supplier_id == supplier.id)
                    .order_by(desc(SupplierScore.period_end))
                    .first()
                )
                if latest_score is not None:
                    results.append(_score_row_to_result(latest_score, supplier.name))

        # Sort by overall score descending
        results.sort(key=lambda r: r.overall_score, reverse=True)

        return results
