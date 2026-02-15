"""Tests for the Supplier API endpoints (v1)."""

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
# POST /api/v1/suppliers — Create supplier
# =====================================================================


class TestCreateSupplier:
    """Test creating suppliers via the API."""

    def test_creates_supplier(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/suppliers",
            json={
                "name": "Acme Corp",
                "code": "SUP-001",
                "contact_name": "John Smith",
                "contact_email": "john@acme.com",
                "category": "raw_materials",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Acme Corp"
        assert data["code"] == "SUP-001"
        assert data["contact_name"] == "John Smith"
        assert data["contact_email"] == "john@acme.com"
        assert data["category"] == "raw_materials"
        assert data["status"] == "active"
        assert data["id"] is not None

    def test_creates_supplier_minimal(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Basic Supplier", "code": "SUP-MIN"},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Basic Supplier"


# =====================================================================
# GET /api/v1/suppliers — List suppliers
# =====================================================================


class TestListSuppliers:
    """Test listing suppliers."""

    def test_returns_empty_list(self, client: TestClient) -> None:
        resp = client.get("/api/v1/suppliers")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_returns_created_suppliers(self, client: TestClient) -> None:
        client.post(
            "/api/v1/suppliers",
            json={"name": "Supplier A", "code": "SUP-A"},
        )
        client.post(
            "/api/v1/suppliers",
            json={"name": "Supplier B", "code": "SUP-B"},
        )
        resp = client.get("/api/v1/suppliers")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_pagination(self, client: TestClient) -> None:
        for i in range(5):
            client.post(
                "/api/v1/suppliers",
                json={"name": f"Supplier {i}", "code": f"SUP-{i:03d}"},
            )
        resp = client.get("/api/v1/suppliers", params={"page": 1, "per_page": 2})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["per_page"] == 2


# =====================================================================
# GET /api/v1/suppliers/{id} — Get supplier
# =====================================================================


class TestGetSupplier:
    """Test retrieving a single supplier."""

    def test_get_by_id(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        resp = client.get(f"/api/v1/suppliers/{supplier_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == supplier_id
        assert data["name"] == "Acme Corp"

    def test_not_found_returns_404(self, client: TestClient) -> None:
        resp = client.get("/api/v1/suppliers/nonexistent-id")
        assert resp.status_code == 404


# =====================================================================
# PUT /api/v1/suppliers/{id}/status — Update status
# =====================================================================


class TestUpdateSupplierStatus:
    """Test updating supplier status."""

    def test_updates_status(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        resp = client.put(
            f"/api/v1/suppliers/{supplier_id}/status",
            json={"status": "probation"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "probation"

    def test_invalid_status_returns_422(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        resp = client.put(
            f"/api/v1/suppliers/{supplier_id}/status",
            json={"status": "bogus_status"},
        )
        assert resp.status_code == 422


# =====================================================================
# POST /api/v1/suppliers/{id}/scars — Create SCAR
# =====================================================================


class TestCreateSCAR:
    """Test creating SCARs for suppliers."""

    def test_creates_scar(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        resp = client.post(
            f"/api/v1/suppliers/{supplier_id}/scars",
            json={
                "supplier_id": supplier_id,
                "title": "Defective parts received",
                "description": "Batch 42 had 15% defect rate",
                "severity": "major",
                "initiated_by": "QA Team",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "Defective parts received"
        assert data["severity"] == "major"
        assert data["status"] == "initiated"
        assert data["supplier_id"] == supplier_id

    def test_scar_not_found_supplier_returns_404(self, client: TestClient) -> None:
        resp = client.post(
            "/api/v1/suppliers/nonexistent-id/scars",
            json={
                "supplier_id": "nonexistent-id",
                "title": "Test SCAR",
                "severity": "minor",
            },
        )
        assert resp.status_code == 404


# =====================================================================
# GET /api/v1/suppliers/{id}/scars — List SCARs
# =====================================================================


class TestListSCARs:
    """Test listing SCARs for a supplier."""

    def test_lists_scars(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        # Create two SCARs
        client.post(
            f"/api/v1/suppliers/{supplier_id}/scars",
            json={
                "supplier_id": supplier_id,
                "title": "SCAR 1",
                "severity": "minor",
            },
        )
        client.post(
            f"/api/v1/suppliers/{supplier_id}/scars",
            json={
                "supplier_id": supplier_id,
                "title": "SCAR 2",
                "severity": "major",
            },
        )

        resp = client.get(f"/api/v1/suppliers/{supplier_id}/scars")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    def test_empty_scars_list(self, client: TestClient) -> None:
        create_resp = client.post(
            "/api/v1/suppliers",
            json={"name": "Acme Corp", "code": "SUP-001"},
        )
        supplier_id = create_resp.json()["id"]

        resp = client.get(f"/api/v1/suppliers/{supplier_id}/scars")
        assert resp.status_code == 200
        data = resp.json()
        assert data == []
