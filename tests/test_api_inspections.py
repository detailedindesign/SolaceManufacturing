"""Tests for the Inspection API endpoints (v1)."""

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
# GET /api/v1/inspections — List
# =====================================================================


class TestListInspections:
    """Test listing inspections."""

    def test_returns_empty_list(self, client: TestClient) -> None:
        resp = client.get("/api/v1/inspections")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1

    def test_returns_created_inspections(self, client: TestClient) -> None:
        # Create two inspections
        client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        client.post(
            "/api/v1/inspections",
            json={"type": "final", "part_number": "PN-002"},
        )
        resp = client.get("/api/v1/inspections")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_filter_by_type(self, client: TestClient) -> None:
        client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        client.post(
            "/api/v1/inspections",
            json={"type": "final", "part_number": "PN-002"},
        )
        resp = client.get("/api/v1/inspections", params={"type": "incoming"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["type"] == "incoming"

    def test_filter_by_status(self, client: TestClient) -> None:
        client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        resp = client.get("/api/v1/inspections", params={"status": "open"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1


# =====================================================================
# POST /api/v1/inspections — Create
# =====================================================================


class TestCreateInspection:
    """Test creating inspections."""

    def test_creates_inspection(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/inspections",
            json={
                "type": "incoming",
                "part_number": "PN-001",
                "inspector": "Jane Doe",
                "notes": "Test inspection",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["type"] == "incoming"
        assert data["part_number"] == "PN-001"
        assert data["inspector"] == "Jane Doe"
        assert data["status"] == "open"
        assert data["id"] is not None

    def test_invalid_type_returns_422(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/inspections",
            json={"type": "invalid_type", "part_number": "PN-001"},
        )
        assert resp.status_code == 422


# =====================================================================
# GET /api/v1/inspections/{id} — Get single
# =====================================================================


class TestGetInspection:
    """Test retrieving a single inspection."""

    def test_get_by_id(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        inspection_id = create_resp.json()["id"]

        resp = client.get(f"/api/v1/inspections/{inspection_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == inspection_id
        assert data["part_number"] == "PN-001"

    def test_not_found_returns_404(self, client: TestClient) -> None:
        resp = client.get("/api/v1/inspections/nonexistent-id")
        assert resp.status_code == 404


# =====================================================================
# POST /api/v1/inspections/{id}/measurements — Add measurement
# =====================================================================


class TestAddMeasurement:
    """Test adding measurements to inspections."""

    def test_adds_measurement(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        inspection_id = create_resp.json()["id"]

        resp = client.post(
            f"/api/v1/inspections/{inspection_id}/measurements",
            json={
                "characteristic": "OD",
                "nominal": 10.0,
                "tolerance_upper": 10.05,
                "tolerance_lower": 9.95,
                "actual": 10.02,
                "unit": "mm",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["characteristic"] == "OD"
        assert data["in_spec"] is True
        assert data["actual"] == 10.02

    def test_measurement_not_found_returns_404(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/inspections/nonexistent-id/measurements",
            json={
                "characteristic": "OD",
                "nominal": 10.0,
                "tolerance_upper": 10.05,
                "tolerance_lower": 9.95,
                "actual": 10.02,
            },
        )
        assert resp.status_code == 404


# =====================================================================
# POST /api/v1/inspections/{id}/submit — Submit
# =====================================================================


class TestSubmitInspection:
    """Test submitting inspections."""

    def test_submit_with_passing_measurements(self, client: TestClient) -> None:
        # Create and add passing measurement
        create_resp = client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        inspection_id = create_resp.json()["id"]

        client.post(
            f"/api/v1/inspections/{inspection_id}/measurements",
            json={
                "characteristic": "OD",
                "nominal": 10.0,
                "tolerance_upper": 10.05,
                "tolerance_lower": 9.95,
                "actual": 10.02,
            },
        )

        resp = client.post(f"/api/v1/inspections/{inspection_id}/submit")
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "accept"
        assert data["total_measurements"] == 1
        assert data["in_spec_count"] == 1
        assert data["out_of_spec_count"] == 0

    def test_submit_with_failing_measurements(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        inspection_id = create_resp.json()["id"]

        # Add an out-of-spec measurement
        client.post(
            f"/api/v1/inspections/{inspection_id}/measurements",
            json={
                "characteristic": "OD",
                "nominal": 10.0,
                "tolerance_upper": 10.05,
                "tolerance_lower": 9.95,
                "actual": 11.0,
            },
        )

        resp = client.post(f"/api/v1/inspections/{inspection_id}/submit")
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "reject"
        assert data["out_of_spec_count"] == 1

    def test_submit_not_found_returns_404(self, client: TestClient) -> None:
        resp = client.post("/api/v1/inspections/nonexistent-id/submit")
        assert resp.status_code == 404

    def test_submit_no_measurements_returns_conditional(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/inspections",
            json={"type": "incoming", "part_number": "PN-001"},
        )
        inspection_id = create_resp.json()["id"]

        resp = client.post(f"/api/v1/inspections/{inspection_id}/submit")
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "conditional"


# =====================================================================
# GET /api/v1/inspections/sampling-plan — Sampling plan
# =====================================================================


class TestSamplingPlan:
    """Test the AQL sampling plan endpoint."""

    def test_returns_sampling_plan(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/inspections/sampling-plan",
            params={"lot_size": 1000, "aql": 1.0, "level": "II"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["lot_size"] == 1000
        assert data["aql"] == 1.0
        assert data["sample_size_code"] == "J"
        assert data["sample_size"] == 80
        assert data["accept_number"] == 5
        assert data["reject_number"] == 6

    def test_invalid_aql_returns_422(self, client: TestClient) -> None:
        resp = client.get(
            "/api/v1/inspections/sampling-plan",
            params={"lot_size": 1000, "aql": 99.99},
        )
        assert resp.status_code == 422
