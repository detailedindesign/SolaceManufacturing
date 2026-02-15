"""SPC (Statistical Process Control) API routes for v1."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from solace_manufacturing.core.schemas import (  # noqa: TC001 - needed at runtime by Pydantic
    CapabilityResult,
    ControlLimits,
    RuleViolation,
)
from solace_manufacturing.spc.capability import calculate_capability
from solace_manufacturing.spc.charts import IMRChart, XBarRChart, XBarSChart

router = APIRouter(prefix="/spc", tags=["spc"])


# -----------------------------------------------------------------------
# Request / response schemas
# -----------------------------------------------------------------------


class SPCAnalyzeRequest(BaseModel):
    """Request body for the SPC analyze endpoint."""

    values: list[float]
    chart_type: str = "imr"
    subgroup_size: int | None = None
    rule_set: str = "western_electric"
    usl: float | None = None
    lsl: float | None = None


class SPCAnalyzeResponse(BaseModel):
    """Response for the SPC analyze endpoint."""

    chart_type: str
    control_limits: ControlLimits
    violations: list[RuleViolation]
    capability: CapabilityResult | None = None
    chart_data: dict[str, Any] | None = None


# -----------------------------------------------------------------------
# POST /spc/analyze — Analyze data
# -----------------------------------------------------------------------


@router.post("/analyze", response_model=SPCAnalyzeResponse)
def analyze(body: SPCAnalyzeRequest) -> SPCAnalyzeResponse:
    """Analyze SPC data: compute control limits, evaluate rules,
    and optionally calculate capability."""
    chart_type = body.chart_type.lower().replace("-", "").replace("_", "")

    try:
        chart: Any = None
        if chart_type == "imr":
            chart = IMRChart()
            chart.fit(body.values)
        elif chart_type in ("xbarr", "xbar_r", "xbar-r"):
            if body.subgroup_size is None:
                raise ValueError("subgroup_size is required for X-bar/R chart")
            # Reshape flat list into subgroups
            n = body.subgroup_size
            if len(body.values) % n != 0:
                raise ValueError(
                    f"Data length {len(body.values)} is not evenly divisible by subgroup_size={n}"
                )
            import numpy as np

            data_2d = np.array(body.values).reshape(-1, n)
            chart = XBarRChart()
            chart.fit(data_2d)
        elif chart_type in ("xbars", "xbar_s", "xbar-s"):
            if body.subgroup_size is None:
                raise ValueError("subgroup_size is required for X-bar/S chart")
            import numpy as np

            n = body.subgroup_size
            if len(body.values) % n != 0:
                raise ValueError(
                    f"Data length {len(body.values)} is not evenly divisible by subgroup_size={n}"
                )
            data_2d = np.array(body.values).reshape(-1, n)
            chart = XBarSChart()
            chart.fit(data_2d)
        else:
            raise ValueError(
                f"Unsupported chart type '{body.chart_type}'. Supported types: imr, xbarr, xbars"
            )

        limits = chart.control_limits()
        violations = chart.evaluate_rules(body.rule_set)
        chart_data = chart.to_dict()

    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Capability analysis (optional)
    capability = None
    if body.usl is not None and body.lsl is not None:
        try:
            capability = calculate_capability(
                data=body.values,
                usl=body.usl,
                lsl=body.lsl,
                subgroup_size=body.subgroup_size,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return SPCAnalyzeResponse(
        chart_type=body.chart_type,
        control_limits=limits,
        violations=violations,
        capability=capability,
        chart_data=chart_data,
    )
