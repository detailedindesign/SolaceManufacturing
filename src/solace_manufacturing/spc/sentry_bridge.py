"""Bridge between SPC analysis results and SolaceSentry observations.

Translates control-chart state, rule violations, and capability indices into
the observation payload format expected by SolaceSentry.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from solace_manufacturing.core.schemas import (
        CapabilityResult,
        ControlLimits,
        RuleViolation,
    )
    from solace_manufacturing.spc.charts import ControlChart


def spc_to_observation(
    chart: ControlChart,
    capability: CapabilityResult | None = None,
) -> dict[str, Any]:
    """Convert SPC chart and optional capability results to a SolaceSentry
    observation payload.

    Parameters
    ----------
    chart : ControlChart
        A fitted control chart.
    capability : CapabilityResult | None
        Optional process capability analysis result.

    Returns
    -------
    dict
        A dictionary structured for SolaceSentry ingestion.
    """
    chart_info = chart.to_dict()
    limits: ControlLimits = chart.control_limits()
    violations: list[RuleViolation] = chart.evaluate_rules()

    # ------------------------------------------------------------------
    # Determine overall severity
    # ------------------------------------------------------------------
    severity = _compute_severity(violations, capability)

    # ------------------------------------------------------------------
    # Build payload
    # ------------------------------------------------------------------
    observation: dict[str, Any] = {
        "source": "solace_manufacturing",
        "source_module": "spc",
        "data_type": "spc_analysis",
        "severity": severity,
        "data": {
            "chart_type": chart_info.get("chart_type", "unknown"),
            "control_limits": limits.model_dump(),
            "violations": [v.model_dump() for v in violations],
            "violation_count": sum(len(v.points) for v in violations),
            "summary": _build_summary(chart_info, violations),
        },
        "metadata": {
            "n_points": (
                chart_info.get("n_subgroups")
                or chart_info.get("n_observations")
                or chart_info.get("n_samples")
            ),
        },
    }

    # Add capability data when available
    if capability is not None:
        observation["data"]["capability"] = capability.model_dump()
        observation["metadata"]["capability_assessment"] = capability.assessment

    return observation


def _compute_severity(
    violations: list[RuleViolation],
    capability: CapabilityResult | None,
) -> str:
    """Determine the worst-case severity across violations and capability.

    Mapping
    -------
    * Any point beyond 3-sigma (severity == "violation") -> ``"violation"``
    * Cpk < 1.0 -> ``"violation"``
    * Pattern-based rule triggers (severity == "warn") -> ``"warn"``
    * 1.0 <= Cpk < 1.33 -> ``"warn"``
    * Otherwise -> ``"ok"``
    """
    max_severity = "ok"

    for v in violations:
        if v.severity == "violation":
            return "violation"  # can't get worse
        if v.severity == "warn":
            max_severity = "warn"

    if capability is not None:
        if capability.cpk < 1.0:
            return "violation"
        if capability.cpk < 1.33 and max_severity == "ok":
            max_severity = "warn"

    return max_severity


def _build_summary(
    chart_info: dict[str, Any],
    violations: list[RuleViolation],
) -> str:
    """Create a human-readable one-line summary."""
    chart_type = chart_info.get("chart_type", "Chart")
    n_violations = sum(len(v.points) for v in violations)
    n_rules = len(violations)

    if n_violations == 0:
        return f"{chart_type} chart: process is in statistical control."

    return (
        f"{chart_type} chart: {n_violations} point(s) flagged by "
        f"{n_rules} rule(s). Investigate for assignable causes."
    )
