"""Audit logging service for recording and querying audit events."""

from __future__ import annotations

import json
from datetime import datetime  # noqa: TC003 - used at runtime
from typing import Any

from sqlalchemy import select

from solace_manufacturing.audit.context import get_request_context
from solace_manufacturing.audit.models import AuditLog
from solace_manufacturing.core.database import get_session


def _safe_json_loads(raw: str | None) -> Any:
    """Deserialise a JSON string, returning ``None`` on missing or corrupt data."""
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return raw


class AuditService:
    """Service for recording and querying audit log entries."""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_dict(entry: AuditLog) -> dict[str, Any]:
        """Convert an AuditLog ORM instance to a plain dictionary."""
        ts: datetime | None = entry.timestamp
        return {
            "id": entry.id,
            "timestamp": ts.isoformat() if ts else None,
            "user_id": entry.user_id,
            "user_name": entry.user_name,
            "action": entry.action,
            "entity_type": entry.entity_type,
            "entity_id": entry.entity_id,
            "old_values": _safe_json_loads(entry.old_values),
            "new_values": _safe_json_loads(entry.new_values),
            "ip_address": entry.ip_address,
            "user_agent": entry.user_agent,
        }

    # ------------------------------------------------------------------
    # Commands
    # ------------------------------------------------------------------

    def log_action(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
    ) -> None:
        """Record an audit log entry."""
        ctx = get_request_context()
        with get_session() as session:
            entry = AuditLog(
                user_id=ctx.user_id,
                user_name=ctx.user_name,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                old_values=json.dumps(old_values) if old_values else None,
                new_values=json.dumps(new_values) if new_values else None,
                ip_address=ctx.ip_address,
                user_agent=ctx.user_agent,
            )
            session.add(entry)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def get_entity_history(self, entity_type: str, entity_id: str) -> list[dict[str, Any]]:
        """Get all audit log entries for a specific entity."""
        with get_session() as session:
            stmt = (
                select(AuditLog)
                .where(
                    AuditLog.entity_type == entity_type,
                    AuditLog.entity_id == entity_id,
                )
                .order_by(AuditLog.timestamp.desc())
            )
            rows = session.execute(stmt).scalars().all()
            return [self._row_to_dict(r) for r in rows]

    def get_user_activity(self, user_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent activity for a specific user."""
        with get_session() as session:
            stmt = (
                select(AuditLog)
                .where(AuditLog.user_id == user_id)
                .order_by(AuditLog.timestamp.desc())
                .limit(limit)
            )
            rows = session.execute(stmt).scalars().all()
            return [self._row_to_dict(r) for r in rows]

    def search_logs(
        self,
        entity_type: str | None = None,
        action: str | None = None,
        user_name: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Search audit logs with filters."""
        with get_session() as session:
            stmt = select(AuditLog)
            if entity_type is not None:
                stmt = stmt.where(AuditLog.entity_type == entity_type)
            if action is not None:
                stmt = stmt.where(AuditLog.action == action)
            if user_name is not None:
                stmt = stmt.where(AuditLog.user_name == user_name)
            stmt = stmt.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit)
            rows = session.execute(stmt).scalars().all()
            return [self._row_to_dict(r) for r in rows]
