"""SQLAlchemy database engine and session management."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from solace_manufacturing.core.config import get_settings

if TYPE_CHECKING:
    from collections.abc import Generator

    from sqlalchemy.engine import Engine

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _enable_wal(dbapi_conn: object, _connection_record: object) -> None:
    """Enable WAL mode for SQLite for better concurrent read performance."""
    cursor = getattr(dbapi_conn, "cursor", None)
    if cursor:
        c = cursor()
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA foreign_keys=ON")
        c.close()


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = get_settings()
        settings.ensure_dirs()
        kwargs: dict[str, object] = {
            "echo": False,
            "pool_pre_ping": True,
        }
        if settings.database_url.startswith("postgresql"):
            kwargs["pool_size"] = 5
            kwargs["max_overflow"] = 10
        _engine = create_engine(settings.database_url, **kwargs)
        if settings.database_url.startswith("sqlite"):
            event.listen(_engine, "connect", _enable_wal)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), expire_on_commit=False)
    return _session_factory


@contextmanager
def get_session() -> Generator[Session, None, None]:
    factory = get_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Create all tables. Called during 'solace config init'."""
    from solace_manufacturing.core.models import Base  # noqa: F811

    engine = get_engine()
    Base.metadata.create_all(engine)


def run_migrations() -> None:
    """Run Alembic migrations to bring database to latest schema."""
    from alembic import command
    from alembic.config import Config

    alembic_cfg = Config(str(Path(__file__).resolve().parents[3] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", get_settings().database_url)
    alembic_cfg.attributes["skip_settings_lookup"] = True
    command.upgrade(alembic_cfg, "head")


def reset_engine() -> None:
    """Reset engine and session factory. Used in tests."""
    global _engine, _session_factory
    _engine = None
    _session_factory = None
