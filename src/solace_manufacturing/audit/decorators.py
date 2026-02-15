"""Decorator for automatically audit-logging service method calls."""

from __future__ import annotations

import contextlib
import functools
from collections.abc import Callable
from typing import Any, TypeVar

from solace_manufacturing.audit.service import AuditService

_audit_svc = AuditService()

F = TypeVar("F", bound=Callable[..., Any])


def audited(action: str, entity_type: str) -> Callable[[F], F]:
    """Decorator that logs before/after state for service methods.

    The decorated method must return an object with an ``id`` attribute
    (or a dict with ``id`` key) to identify the entity.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)
            # Extract entity_id from result
            if hasattr(result, "id"):
                eid = result.id
            elif isinstance(result, dict) and "id" in result:
                eid = result["id"]
            else:
                eid = "unknown"

            # Build new_values from result
            new_values: dict[str, Any] | None = None
            if hasattr(result, "model_dump"):
                new_values = result.model_dump(mode="json")
            elif isinstance(result, dict):
                new_values = result

            with contextlib.suppress(Exception):
                # Never let audit logging break business logic
                _audit_svc.log_action(
                    action=action,
                    entity_type=entity_type,
                    entity_id=str(eid),
                    new_values=new_values,
                )

            return result

        return wrapper  # type: ignore[return-value]

    return decorator
