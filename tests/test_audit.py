"""Tests for the audit logging system (Phase 4)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from solace_manufacturing.audit.context import (
    RequestContext,
    get_request_context,
    set_request_context,
)
from solace_manufacturing.audit.decorators import audited
from solace_manufacturing.audit.models import AuditLog
from solace_manufacturing.audit.service import AuditService
from solace_manufacturing.core.database import get_session, init_db

# =====================================================================
# AuditLog model
# =====================================================================


class TestAuditLogModel:
    """Verify ORM model creation with all fields."""

    def test_create_audit_log_with_all_fields(self, tmp_config):
        init_db()
        with get_session() as session:
            entry = AuditLog(
                user_id="u123",
                user_name="alice",
                action="create",
                entity_type="inspection",
                entity_id="e456",
                old_values=json.dumps({"status": "open"}),
                new_values=json.dumps({"status": "submitted"}),
                ip_address="192.168.1.1",
                user_agent="Mozilla/5.0",
            )
            session.add(entry)
            session.flush()

            assert entry.id is not None
            assert len(entry.id) == 32
            assert entry.user_id == "u123"
            assert entry.user_name == "alice"
            assert entry.action == "create"
            assert entry.entity_type == "inspection"
            assert entry.entity_id == "e456"
            assert entry.old_values == json.dumps({"status": "open"})
            assert entry.new_values == json.dumps({"status": "submitted"})
            assert entry.ip_address == "192.168.1.1"
            assert entry.user_agent == "Mozilla/5.0"

    def test_audit_log_defaults(self, tmp_config):
        init_db()
        with get_session() as session:
            entry = AuditLog(
                action="update",
                entity_type="supplier",
                entity_id="s789",
            )
            session.add(entry)
            session.flush()

            assert entry.user_id is None
            assert entry.user_name == "system"
            assert entry.old_values is None
            assert entry.new_values is None
            assert entry.ip_address is None
            assert entry.user_agent is None

    def test_audit_log_has_correct_timestamp(self, tmp_config):
        """Audit log entries have correct timestamps (UTC-aware)."""
        init_db()
        before = datetime.now(timezone.utc)
        with get_session() as session:
            entry = AuditLog(
                action="delete",
                entity_type="lot",
                entity_id="l001",
            )
            session.add(entry)
            session.flush()
            ts = entry.timestamp
        after = datetime.now(timezone.utc)

        assert ts is not None
        # Ensure the timestamp is timezone-aware
        assert ts.tzinfo is not None
        # Ensure it falls within the expected window
        assert before <= ts <= after


# =====================================================================
# AuditService.log_action
# =====================================================================


class TestAuditServiceLogAction:
    """Verify log_action() creates entries in the database."""

    def test_log_action_creates_entry(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(
            action="create",
            entity_type="inspection",
            entity_id="insp001",
            new_values={"status": "open", "part_number": "PN-100"},
        )

        with get_session() as session:
            entry = session.query(AuditLog).one()
            assert entry.action == "create"
            assert entry.entity_type == "inspection"
            assert entry.entity_id == "insp001"
            assert entry.new_values is not None
            parsed = json.loads(entry.new_values)
            assert parsed["status"] == "open"
            assert parsed["part_number"] == "PN-100"

    def test_log_action_uses_request_context(self, tmp_config):
        init_db()
        ctx = RequestContext(
            user_id="user42",
            user_name="bob",
            ip_address="10.0.0.1",
            user_agent="TestAgent/1.0",
        )
        token = set_request_context(ctx)
        try:
            svc = AuditService()
            svc.log_action(
                action="update",
                entity_type="supplier",
                entity_id="sup001",
            )
        finally:
            from solace_manufacturing.audit.context import _request_context

            _request_context.reset(token)

        with get_session() as session:
            entry = session.query(AuditLog).one()
            assert entry.user_id == "user42"
            assert entry.user_name == "bob"
            assert entry.ip_address == "10.0.0.1"
            assert entry.user_agent == "TestAgent/1.0"

    def test_log_action_with_old_and_new_values(self, tmp_config):
        """Old/new values are stored as JSON and parsed back correctly."""
        init_db()
        old = {"status": "open", "score": 85.5}
        new = {"status": "submitted", "score": 92.0}

        svc = AuditService()
        svc.log_action(
            action="update",
            entity_type="inspection",
            entity_id="insp002",
            old_values=old,
            new_values=new,
        )

        with get_session() as session:
            entry = session.query(AuditLog).one()
            assert json.loads(entry.old_values) == old
            assert json.loads(entry.new_values) == new


# =====================================================================
# AuditService.get_entity_history
# =====================================================================


class TestGetEntityHistory:
    """Verify get_entity_history() returns correct entries."""

    def test_returns_entries_for_entity(self, tmp_config):
        init_db()
        svc = AuditService()

        # Log multiple actions for the same entity
        svc.log_action(action="create", entity_type="lot", entity_id="lot01")
        svc.log_action(
            action="update",
            entity_type="lot",
            entity_id="lot01",
            new_values={"status": "in_process"},
        )
        # Log action for a different entity
        svc.log_action(action="create", entity_type="lot", entity_id="lot02")

        history = svc.get_entity_history("lot", "lot01")
        assert len(history) == 2
        # Most recent first
        assert history[0]["action"] == "update"
        assert history[1]["action"] == "create"
        # All belong to the correct entity
        for entry in history:
            assert entry["entity_type"] == "lot"
            assert entry["entity_id"] == "lot01"

    def test_returns_empty_for_unknown_entity(self, tmp_config):
        init_db()
        svc = AuditService()
        history = svc.get_entity_history("nonexistent", "xyz")
        assert history == []

    def test_returns_parsed_json_values(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(
            action="update",
            entity_type="supplier",
            entity_id="sup01",
            old_values={"name": "Old Corp"},
            new_values={"name": "New Corp"},
        )

        history = svc.get_entity_history("supplier", "sup01")
        assert len(history) == 1
        assert history[0]["old_values"] == {"name": "Old Corp"}
        assert history[0]["new_values"] == {"name": "New Corp"}


# =====================================================================
# AuditService.get_user_activity
# =====================================================================


class TestGetUserActivity:
    """Verify get_user_activity() returns user's actions."""

    def test_returns_user_actions(self, tmp_config):
        init_db()
        ctx = RequestContext(user_id="user01", user_name="charlie")
        token = set_request_context(ctx)
        try:
            svc = AuditService()
            svc.log_action(action="create", entity_type="inspection", entity_id="i1")
            svc.log_action(action="submit", entity_type="inspection", entity_id="i1")
        finally:
            from solace_manufacturing.audit.context import _request_context

            _request_context.reset(token)

        # Also log with a different user
        svc.log_action(action="create", entity_type="lot", entity_id="l1")

        activity = svc.get_user_activity("user01")
        assert len(activity) == 2
        for entry in activity:
            assert entry["user_id"] == "user01"

    def test_respects_limit(self, tmp_config):
        init_db()
        ctx = RequestContext(user_id="user02", user_name="diana")
        token = set_request_context(ctx)
        try:
            svc = AuditService()
            for i in range(5):
                svc.log_action(
                    action="update",
                    entity_type="lot",
                    entity_id=f"l{i}",
                )
        finally:
            from solace_manufacturing.audit.context import _request_context

            _request_context.reset(token)

        activity = svc.get_user_activity("user02", limit=3)
        assert len(activity) == 3

    def test_returns_empty_for_unknown_user(self, tmp_config):
        init_db()
        svc = AuditService()
        activity = svc.get_user_activity("nonexistent_user")
        assert activity == []


# =====================================================================
# AuditService.search_logs
# =====================================================================


class TestSearchLogs:
    """Verify search_logs() with filters."""

    def test_search_by_entity_type(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="inspection", entity_id="i1")
        svc.log_action(action="create", entity_type="supplier", entity_id="s1")
        svc.log_action(action="update", entity_type="inspection", entity_id="i1")

        results = svc.search_logs(entity_type="inspection")
        assert len(results) == 2
        for r in results:
            assert r["entity_type"] == "inspection"

    def test_search_by_action(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="lot", entity_id="l1")
        svc.log_action(action="delete", entity_type="lot", entity_id="l1")
        svc.log_action(action="create", entity_type="lot", entity_id="l2")

        results = svc.search_logs(action="create")
        assert len(results) == 2
        for r in results:
            assert r["action"] == "create"

    def test_search_by_user_name(self, tmp_config):
        init_db()
        ctx = RequestContext(user_id="u1", user_name="eve")
        token = set_request_context(ctx)
        try:
            svc = AuditService()
            svc.log_action(action="create", entity_type="lot", entity_id="l1")
        finally:
            from solace_manufacturing.audit.context import _request_context

            _request_context.reset(token)

        svc.log_action(action="create", entity_type="lot", entity_id="l2")

        results = svc.search_logs(user_name="eve")
        assert len(results) == 1
        assert results[0]["user_name"] == "eve"

    def test_search_with_multiple_filters(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="inspection", entity_id="i1")
        svc.log_action(action="update", entity_type="inspection", entity_id="i1")
        svc.log_action(action="create", entity_type="supplier", entity_id="s1")

        results = svc.search_logs(entity_type="inspection", action="create")
        assert len(results) == 1
        assert results[0]["action"] == "create"
        assert results[0]["entity_type"] == "inspection"

    def test_search_with_limit_and_offset(self, tmp_config):
        init_db()
        svc = AuditService()
        for i in range(10):
            svc.log_action(action="create", entity_type="lot", entity_id=f"l{i}")

        results = svc.search_logs(limit=3, offset=0)
        assert len(results) == 3

        results_offset = svc.search_logs(limit=3, offset=3)
        assert len(results_offset) == 3
        # Ensure no overlap
        ids_first = {r["entity_id"] for r in results}
        ids_second = {r["entity_id"] for r in results_offset}
        assert ids_first.isdisjoint(ids_second)

    def test_search_no_filters_returns_all(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="lot", entity_id="l1")
        svc.log_action(action="update", entity_type="supplier", entity_id="s1")

        results = svc.search_logs()
        assert len(results) == 2


# =====================================================================
# RequestContext
# =====================================================================


class TestRequestContext:
    """Verify context variable management."""

    def test_defaults(self):
        ctx = RequestContext()
        assert ctx.user_id is None
        assert ctx.user_name == "system"
        assert ctx.ip_address is None
        assert ctx.user_agent is None

    def test_set_and_get_roundtrip(self):
        ctx = RequestContext(
            user_id="u99",
            user_name="frank",
            ip_address="172.16.0.1",
            user_agent="CustomAgent/2.0",
        )
        token = set_request_context(ctx)
        try:
            retrieved = get_request_context()
            assert retrieved.user_id == "u99"
            assert retrieved.user_name == "frank"
            assert retrieved.ip_address == "172.16.0.1"
            assert retrieved.user_agent == "CustomAgent/2.0"
        finally:
            from solace_manufacturing.audit.context import _request_context

            _request_context.reset(token)

    def test_reset_restores_previous(self):
        original = get_request_context()
        ctx = RequestContext(user_id="temporary", user_name="temp")
        token = set_request_context(ctx)

        assert get_request_context().user_id == "temporary"

        from solace_manufacturing.audit.context import _request_context

        _request_context.reset(token)

        restored = get_request_context()
        assert restored.user_id == original.user_id


# =====================================================================
# @audited decorator
# =====================================================================


class TestAuditedDecorator:
    """Verify the @audited decorator logs action after service call."""

    def test_decorator_logs_action_with_dict_result(self, tmp_config):
        init_db()

        @audited(action="create", entity_type="widget")
        def create_widget(name: str) -> dict:
            return {"id": "w001", "name": name, "status": "active"}

        result = create_widget("Sprocket")
        assert result["id"] == "w001"

        svc = AuditService()
        history = svc.get_entity_history("widget", "w001")
        assert len(history) == 1
        assert history[0]["action"] == "create"
        assert history[0]["entity_type"] == "widget"
        assert history[0]["entity_id"] == "w001"
        assert history[0]["new_values"]["name"] == "Sprocket"

    def test_decorator_logs_action_with_object_result(self, tmp_config):
        init_db()

        class FakeEntity:
            def __init__(self, id: str, value: int):
                self.id = id
                self.value = value

        @audited(action="update", entity_type="gadget")
        def update_gadget() -> FakeEntity:
            return FakeEntity(id="g001", value=42)

        result = update_gadget()
        assert result.id == "g001"

        svc = AuditService()
        history = svc.get_entity_history("gadget", "g001")
        assert len(history) == 1
        assert history[0]["action"] == "update"
        # No model_dump, so new_values is None
        assert history[0]["new_values"] is None

    def test_decorator_handles_unknown_entity_id(self, tmp_config):
        init_db()

        @audited(action="process", entity_type="thing")
        def do_something() -> str:
            return "just a string"

        result = do_something()
        assert result == "just a string"

        svc = AuditService()
        logs = svc.search_logs(entity_type="thing")
        assert len(logs) == 1
        assert logs[0]["entity_id"] == "unknown"

    def test_decorator_does_not_break_on_audit_failure(self, tmp_config, monkeypatch):
        """Audit logging failure must not break business logic."""
        init_db()

        # Make log_action raise an exception
        def broken_log(*args, **kwargs):
            raise RuntimeError("Database is down!")

        from solace_manufacturing.audit import decorators

        monkeypatch.setattr(decorators._audit_svc, "log_action", broken_log)

        @audited(action="create", entity_type="widget")
        def create_widget() -> dict:
            return {"id": "w002", "name": "Test"}

        # Should not raise
        result = create_widget()
        assert result["id"] == "w002"


# =====================================================================
# Timestamp verification
# =====================================================================


class TestAuditTimestamps:
    """Verify audit log entries have correct timestamps."""

    def test_timestamp_is_iso_format_in_dict(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="lot", entity_id="l001")

        history = svc.get_entity_history("lot", "l001")
        assert len(history) == 1
        ts_str = history[0]["timestamp"]
        assert ts_str is not None
        # Should be parseable as ISO format
        parsed = datetime.fromisoformat(ts_str)
        assert isinstance(parsed, datetime)

    def test_multiple_entries_have_ordered_timestamps(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(action="create", entity_type="lot", entity_id="l001")
        svc.log_action(action="update", entity_type="lot", entity_id="l001")
        svc.log_action(action="submit", entity_type="lot", entity_id="l001")

        history = svc.get_entity_history("lot", "l001")
        assert len(history) == 3
        # history is ordered desc, so timestamps should be non-increasing
        timestamps = [datetime.fromisoformat(h["timestamp"]) for h in history]
        for i in range(len(timestamps) - 1):
            assert timestamps[i] >= timestamps[i + 1]


# =====================================================================
# JSON roundtrip
# =====================================================================


class TestJsonRoundtrip:
    """Old/new values are stored as JSON and parsed back correctly."""

    def test_nested_dict_roundtrip(self, tmp_config):
        init_db()
        svc = AuditService()
        payload = {
            "measurements": [
                {"char": "diameter", "value": 10.5},
                {"char": "length", "value": 25.0},
            ],
            "metadata": {"source": "sensor_a", "calibrated": True},
        }
        svc.log_action(
            action="create",
            entity_type="inspection",
            entity_id="i001",
            new_values=payload,
        )

        history = svc.get_entity_history("inspection", "i001")
        assert len(history) == 1
        assert history[0]["new_values"] == payload

    def test_none_values_remain_none(self, tmp_config):
        init_db()
        svc = AuditService()
        svc.log_action(
            action="delete",
            entity_type="lot",
            entity_id="l001",
        )

        history = svc.get_entity_history("lot", "l001")
        assert history[0]["old_values"] is None
        assert history[0]["new_values"] is None
