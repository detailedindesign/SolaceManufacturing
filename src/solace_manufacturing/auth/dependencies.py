"""FastAPI dependency functions for authentication and role-based access."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from solace_manufacturing.auth.jwt import decode_token
from solace_manufacturing.auth.schemas import UserProfile
from solace_manufacturing.auth.service import AuthService
from solace_manufacturing.core.config import get_settings

if TYPE_CHECKING:
    from collections.abc import Callable

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> UserProfile | None:
    """Extract and verify the current user from a JWT or API token.

    Returns ``None`` when authentication is disabled in settings, which
    allows all endpoints to work in open mode during development.

    Raises
    ------
    HTTPException (401)
        If auth is enabled and no valid credentials are provided.
    """
    settings = get_settings()
    if not settings.auth_enabled:
        return None

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    token = credentials.credentials

    # Try JWT first
    try:
        payload = decode_token(token)
        return UserProfile(
            id=payload["sub"],
            username=payload["username"],
            email=payload.get("email", ""),
            role=payload["role"],
            is_active=True,
            created_at=payload.get("created_at", "2000-01-01T00:00:00+00:00"),
        )
    except (JWTError, KeyError):
        pass

    # Try API token
    svc = AuthService()
    user = svc.verify_api_token(token)
    if user is not None:
        return UserProfile(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid token",
    )


def require_role(*roles: str) -> Callable[..., Any]:
    """Dependency factory that checks the current user has one of the given roles.

    Usage::

        @router.get("/admin-only", dependencies=[Depends(require_role("admin"))])
        async def admin_endpoint(): ...

    Returns
    -------
    Callable
        An async dependency function that raises 403 if the user's role
        is not in the allowed set.
    """

    async def checker(
        user: UserProfile | None = Depends(get_current_user),
    ) -> UserProfile | None:
        if user is None:  # auth disabled
            return None
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return checker
