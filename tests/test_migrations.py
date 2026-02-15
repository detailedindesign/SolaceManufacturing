"""Tests for Alembic database migrations."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

# All 15 tables that the initial migration should create.
EXPECTED_TABLES = sorted(
    [
        "inspections",
        "measurements",
        "spc_datasets",
        "spc_datapoints",
        "suppliers",
        "supplier_scores",
        "scars",
        "scar_steps",
        "lots",
        "lot_transformations",
        "lot_transformation_inputs",
        "compliance_audits",
        "compliance_findings",
        "translations",
        "sentry_sync_log",
    ]
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _make_config(db_url: str) -> Config:
    """Create an Alembic Config pointing at an in-memory SQLite database."""
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    # Tell env.py to skip the get_settings() lookup so our test URL is used.
    cfg.attributes["skip_settings_lookup"] = True
    return cfg


def _get_tables(db_url: str) -> list[str]:
    """Return sorted list of table names in the database."""
    engine = create_engine(db_url)
    inspector = inspect(engine)
    tables = sorted(inspector.get_table_names())
    engine.dispose()
    return tables


class TestMigrations:
    """Suite of migration lifecycle tests using in-memory SQLite."""

    def test_upgrade_to_head_creates_all_tables(self, tmp_path: Path) -> None:
        """Upgrading from empty to head should create all 15 tables."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        cfg = _make_config(db_url)

        command.upgrade(cfg, "head")

        tables = _get_tables(db_url)
        # Alembic also creates its own 'alembic_version' table.
        app_tables = sorted(t for t in tables if t != "alembic_version")
        assert app_tables == EXPECTED_TABLES

    def test_downgrade_to_base_drops_all_tables(self, tmp_path: Path) -> None:
        """Downgrading from head to base should remove all application tables."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        cfg = _make_config(db_url)

        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")

        tables = _get_tables(db_url)
        app_tables = [t for t in tables if t != "alembic_version"]
        assert app_tables == []

    def test_upgrade_downgrade_roundtrip(self, tmp_path: Path) -> None:
        """Upgrade then downgrade then upgrade again should succeed cleanly."""
        db_path = tmp_path / "test.db"
        db_url = f"sqlite:///{db_path}"
        cfg = _make_config(db_url)

        # First round-trip
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")

        # Second upgrade should succeed without errors
        command.upgrade(cfg, "head")

        tables = _get_tables(db_url)
        app_tables = sorted(t for t in tables if t != "alembic_version")
        assert app_tables == EXPECTED_TABLES
