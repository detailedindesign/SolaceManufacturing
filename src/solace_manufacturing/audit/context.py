"""Context variable management for carrying request info to service layer."""

from __future__ import annotations

import contextvars
from dataclasses import dataclass


@dataclass
class RequestContext:
    user_id: str | None = None
    user_name: str = "system"
    ip_address: str | None = None
    user_agent: str | None = None


_request_context: contextvars.ContextVar[RequestContext] = contextvars.ContextVar(
    "request_context",
)


def get_request_context() -> RequestContext:
    return _request_context.get(RequestContext())


def set_request_context(ctx: RequestContext) -> contextvars.Token[RequestContext]:
    return _request_context.set(ctx)
