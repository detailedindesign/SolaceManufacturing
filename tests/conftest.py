"""Shared test fixtures for SolaceManufacturing."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from solace_manufacturing.core.models import Base

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset_engine() -> Generator[None, None, None]:
    """Reset the database engine between tests to use test database."""
    from solace_manufacturing.core import database

    database.reset_engine()
    yield
    database.reset_engine()


@pytest.fixture
def tmp_db(tmp_path: Path) -> str:
    """Create a temporary SQLite database and return its URL."""
    db_path = tmp_path / "test.db"
    return f"sqlite:///{db_path}"


@pytest.fixture
def db_session(tmp_db: str) -> Generator[Session, None, None]:
    """Create a test database session with all tables."""
    engine = create_engine(tmp_db)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def tmp_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create a temporary config directory."""
    config_dir = tmp_path / "config"
    data_dir = tmp_path / "data"
    config_dir.mkdir()
    data_dir.mkdir()

    monkeypatch.setenv("SOLACE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("SOLACE_DATA_DIR", str(data_dir))
    monkeypatch.setenv("SOLACE_DATABASE_URL", f"sqlite:///{data_dir / 'test.db'}")

    return config_dir
