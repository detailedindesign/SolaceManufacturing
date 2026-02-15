"""Tests for the SPC API endpoints (v1)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from solace_manufacturing.core.database import init_db
from solace_manufacturing.dashboard.app import create_app


@pytest.fixture
def client(tmp_config) -> TestClient:
    """Create a test client with a fresh database."""
    init_db()
    app = create_app()
    return TestClient(app)


# =====================================================================
# POST /api/v1/spc/analyze — IMR analysis
# =====================================================================


class TestSPCAnalyzeIMR:
    """Test the SPC analyze endpoint with IMR chart data."""

    def test_imr_returns_control_limits_and_violations(self, client: TestClient) -> None:
        # Generate some data with a clear out-of-control point
        values = [10.0, 10.1, 9.9, 10.0, 10.2, 9.8, 10.0, 10.1, 9.9, 10.0]

        resp = client.post(
            "/api/v1/spc/analyze",
            json={
                "values": values,
                "chart_type": "imr",
                "rule_set": "western_electric",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["chart_type"] == "imr"
        assert "control_limits" in data
        limits = data["control_limits"]
        assert "ucl" in limits
        assert "cl" in limits
        assert "lcl" in limits
        assert limits["cl"] == pytest.approx(10.0, abs=0.01)
        assert "violations" in data
        assert isinstance(data["violations"], list)

    def test_imr_without_capability(self, client: TestClient) -> None:
        values = [10.0, 10.1, 9.9, 10.0, 10.2, 9.8, 10.0, 10.1, 9.9, 10.0]

        resp = client.post(
            "/api/v1/spc/analyze",
            json={"values": values, "chart_type": "imr"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["capability"] is None

    def test_too_few_values_returns_422(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/spc/analyze",
            json={"values": [10.0], "chart_type": "imr"},
        )
        assert resp.status_code == 422


# =====================================================================
# POST /api/v1/spc/analyze — Capability analysis
# =====================================================================


class TestSPCAnalyzeWithCapability:
    """Test the SPC analyze endpoint with USL/LSL for capability."""

    def test_returns_capability_indices(self, client: TestClient) -> None:
        # Well-behaved process centered around 10.0
        values = [
            10.0,
            10.01,
            9.99,
            10.02,
            9.98,
            10.0,
            10.01,
            9.99,
            10.02,
            9.98,
            10.0,
            10.01,
            9.99,
            10.02,
            9.98,
            10.0,
            10.01,
            9.99,
            10.02,
            9.98,
        ]

        resp = client.post(
            "/api/v1/spc/analyze",
            json={
                "values": values,
                "chart_type": "imr",
                "usl": 10.5,
                "lsl": 9.5,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["capability"] is not None
        cap = data["capability"]
        assert "cp" in cap
        assert "cpk" in cap
        assert "pp" in cap
        assert "ppk" in cap
        assert cap["usl"] == 10.5
        assert cap["lsl"] == 9.5
        assert cap["assessment"] in ("capable", "marginal", "not_capable")
        # This well-centered tight-tolerance process should be capable
        assert cap["cpk"] > 1.0

    def test_capability_with_nelson_rules(self, client: TestClient) -> None:
        values = [10.0, 10.1, 9.9, 10.0, 10.2, 9.8, 10.0, 10.1, 9.9, 10.0]

        resp = client.post(
            "/api/v1/spc/analyze",
            json={
                "values": values,
                "chart_type": "imr",
                "rule_set": "nelson",
                "usl": 11.0,
                "lsl": 9.0,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["capability"] is not None
        assert "violations" in data


# =====================================================================
# POST /api/v1/spc/analyze — Unsupported chart type
# =====================================================================


class TestSPCAnalyzeErrors:
    """Test error handling for the SPC analyze endpoint."""

    def test_unsupported_chart_type_returns_422(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/spc/analyze",
            json={"values": [10.0, 10.1], "chart_type": "invalid"},
        )
        assert resp.status_code == 422

    def test_xbarr_without_subgroup_size_returns_422(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/spc/analyze",
            json={"values": [10.0, 10.1, 9.9, 10.0], "chart_type": "xbarr"},
        )
        assert resp.status_code == 422
