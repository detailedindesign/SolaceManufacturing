"""SPC chart routes -- interactive control chart views.

Renders SPC charts using inline SVG generated from the chart engine
data. HTMX controls allow switching chart type, rule set, and
entering new data points.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse

from solace_manufacturing.core.database import get_session
from solace_manufacturing.core.models import SPCDatapoint, SPCDataset
from solace_manufacturing.spc.charts import IMRChart, XBarRChart

logger = logging.getLogger(__name__)

router = APIRouter(tags=["spc"])

# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------


@router.get("/spc", response_class=HTMLResponse)
async def spc_page(request: Request) -> HTMLResponse:
    """Full page: SPC chart browser with dataset selector."""
    templates = request.app.state.templates

    datasets: list[dict[str, Any]] = []
    try:
        with get_session() as session:
            rows = session.query(SPCDataset).order_by(SPCDataset.updated_at.desc()).limit(50).all()
            for row in rows:
                datasets.append(
                    {
                        "id": row.id,
                        "name": row.name,
                        "part_number": row.part_number,
                        "characteristic": row.characteristic,
                        "chart_type": row.chart_type,
                        "datapoint_count": len(row.datapoints),
                    }
                )
    except Exception:
        datasets = []

    response: HTMLResponse = templates.TemplateResponse(
        "spc.html",
        {"request": request, "datasets": datasets},
    )
    return response


# ---------------------------------------------------------------------------
# HTMX API routes
# ---------------------------------------------------------------------------


@router.get("/api/spc/chart", response_class=HTMLResponse)
async def spc_chart_fragment(
    request: Request,
    dataset_id: str = Query(""),
    chart_type: str = Query("imr"),
    rules: str = Query("western_electric"),
) -> HTMLResponse:
    """Return an SPC chart HTML fragment for HTMX swap.

    If ``dataset_id`` is provided, data is loaded from the database.
    Otherwise a demo dataset is used.
    """
    templates = request.app.state.templates

    data_points: list[float] = []
    dataset_name = "Demo Dataset"
    characteristic = "Diameter"
    part_number = "DEMO-001"

    if dataset_id:
        try:
            with get_session() as session:
                ds = session.get(SPCDataset, dataset_id)
                if ds is not None:
                    dataset_name = ds.name
                    characteristic = ds.characteristic
                    part_number = ds.part_number
                    chart_type = ds.chart_type.lower()
                    sorted_pairs = sorted(
                        [(dp.timestamp, dp.value) for dp in ds.datapoints],
                        key=lambda x: x[0],
                    )
                    data_points = [v for _, v in sorted_pairs]
        except Exception as exc:
            logger.warning("Failed to load SPC dataset %s: %s", dataset_id, exc)

    # Fall back to demo data if no real data available
    if not data_points:
        data_points = [
            25.02,
            25.01,
            24.98,
            25.03,
            25.00,
            24.97,
            25.04,
            25.01,
            24.99,
            25.02,
            25.00,
            24.96,
            25.05,
            25.01,
            24.98,
            25.03,
            25.00,
            24.99,
            25.02,
            25.01,
            24.97,
            25.04,
            25.00,
            24.98,
            25.03,
        ]

    # Compute chart
    chart_data: dict[str, Any] = {}
    violations: list[dict[str, Any]] = []

    try:
        if chart_type == "xbar_r" and len(data_points) >= 4:
            # Reshape into subgroups of size 5 (or whatever fits)
            subgroup_size = 5
            n_complete = (len(data_points) // subgroup_size) * subgroup_size
            if n_complete >= subgroup_size * 2:
                import numpy as np

                arr = np.array(data_points[:n_complete]).reshape(-1, subgroup_size)
                chart: Any = XBarRChart().fit(arr)
                chart_data = chart.to_dict()
                rule_violations = chart.evaluate_rules(rules)
                violations = [v.model_dump() for v in rule_violations]
        else:
            # Default to IMR
            chart = IMRChart().fit(data_points)
            chart_data = chart.to_dict()
            rule_violations = chart.evaluate_rules(rules)
            violations = [v.model_dump() for v in rule_violations]
    except Exception as exc:
        logger.warning("SPC chart computation failed: %s", exc)
        chart_data = {}

    response: HTMLResponse = templates.TemplateResponse(
        "partials/spc_chart.html",
        {
            "request": request,
            "chart_data": chart_data,
            "chart_data_json": json.dumps(chart_data),
            "violations": violations,
            "dataset_id": dataset_id,
            "dataset_name": dataset_name,
            "characteristic": characteristic,
            "part_number": part_number,
            "chart_type": chart_type,
            "rules": rules,
        },
    )
    return response


@router.post("/api/spc/add-point", response_class=HTMLResponse)
async def add_data_point(
    request: Request,
    dataset_id: str = Form(...),
    value: float = Form(...),
) -> HTMLResponse:
    """Add a new data point to an SPC dataset and return the updated chart."""
    try:
        with get_session() as session:
            ds = session.get(SPCDataset, dataset_id)
            if ds is None:
                return HTMLResponse(
                    '<div class="text-red-400 p-3">Dataset not found.</div>',
                    status_code=404,
                )
            dp = SPCDatapoint(dataset_id=dataset_id, value=value)
            session.add(dp)
            session.flush()
    except Exception as exc:
        return HTMLResponse(
            f'<div class="text-red-400 p-3">Error: {exc}</div>',
            status_code=500,
        )

    # Return a redirect-style trigger to reload the chart
    return HTMLResponse(
        '<div class="text-green-400 p-2 text-sm">Point added successfully.</div>',
        headers={"HX-Trigger": "spc-data-updated"},
    )
